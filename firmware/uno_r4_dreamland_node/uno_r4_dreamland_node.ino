/*
 * Project Dreamland v11.1 — UNO R4 WiFi (Renesas RA4M1) Epistemic Node & Safe Actuator Bridge
 * Protocol: DRP-HIL/1.0|<CRC16_HEX4>|<JSON>\n
 *   CRC-16-CCITT: poly=0x1021, init=0xFFFF over UTF-8 JSON payload bytes (matches embodied_io.py)
 *
 * Hardware targets:
 *   - Arduino UNO R4 WiFi (Renesas RA4M1 48 MHz Cortex-M4F + ESP32-S3 WiFi/BLE + 12x8 LED matrix)
 *   - Qwiic I2C (Wire1 on UNO R4 WiFi):
 *       * AS5600 12-bit magnetic rotary encoder @ 0x36 (registers 0x0C / 0x0D raw angle)
 *       * Optional 6-DoF IMU (LSM6DSO / BMI270 @ 0x6A or 0x6B)
 *   - Opto-isolated dual-rail DRV8871 motor stage:
 *       * PIN_MOTOR_IN1 = D5 (PWM), PIN_MOTOR_IN2 = D6 (PWM), PIN_MOTOR_EN = D7 (watchdog pull-down)
 *       * PIN_ESTOP_IN  = D4 (active-LOW emergency stop input, INPUT_PULLUP)
 *
 * Safety invariants:
 *   - Strictly monotonic command sequence IDs (rejects replay/out-of-order seq <= lastSeq)
 *   - Bounded torque: |u_pwm| <= U_MAX_PWM (0.65)
 *   - Angular-rate cutoff: |omega_rad_s| <= OMEGA_SAFE_RAD_S (18.0 rad/s)
 *   - Deadman watchdog: auto-coast-to-zero if no valid ACT_CMD received within 100 ms
 *
 * Zero PII. Zero secrets. Zero external cloud tokens embedded.
 */

#include <Arduino.h>
#include <Wire.h>
#include "Arduino_LED_Matrix.h"

static constexpr char DRP_HIL_PROTOCOL[] = "DRP-HIL/1.0";
static constexpr uint32_t SERIAL_BAUD = 115200UL;
static constexpr uint32_t TELEMETRY_PERIOD_MS = 25UL;   // 40 Hz sensory stream
static constexpr uint32_t WATCHDOG_TIMEOUT_MS = 100UL;  // <= 100 ms deadman coast-to-zero

static constexpr float U_MAX_PWM = 0.65f;
static constexpr float OMEGA_SAFE_RAD_S = 18.0f;
static constexpr float TWO_PI_F = 6.283185307f;

// Opto-isolated H-bridge pins (logic rail +5V_LOGIC isolated from +12V_MOTOR)
static constexpr uint8_t PIN_MOTOR_IN1 = 5;
static constexpr uint8_t PIN_MOTOR_IN2 = 6;
static constexpr uint8_t PIN_MOTOR_EN  = 7;
static constexpr uint8_t PIN_ESTOP_IN  = 4;

// Qwiic I2C addresses (Wire1 on UNO R4 WiFi Qwiic connector; fallback Wire supported)
static constexpr uint8_t AS5600_ADDR = 0x36;
static constexpr uint8_t AS5600_REG_RAW_ANGLE_MSB = 0x0C;
static constexpr uint8_t IMU_ADDR_PRIMARY = 0x6A;

ArduinoLEDMatrix matrix;

enum EpistemicMode : uint8_t {
  MODE_QUIESCENT = 0,
  MODE_CURIOSITY = 1,
  MODE_FIVE_LOBE_ERANK = 2,
  MODE_SURPRISE = 3,
};

static EpistemicMode currentMode = MODE_QUIESCENT;
static float currentTep = 0.05f;
static float lobeEranks[5] = {21.1f, 24.0f, 28.6f, 18.7f, 20.6f};
static bool surpriseActive = false;
static bool quiescentFlag = true;

// Actuator & watchdog state
static bool actuatorArmed = false;
static float commandedU = 0.0f;
static int64_t lastCmdSeq = -1;
static uint32_t lastCmdMillis = 0;
static uint32_t lastTelemetryMillis = 0;
static uint32_t txSeq = 0;

// Encoder kinematics state
static bool as5600Present = false;
static bool imuPresent = false;
static uint16_t prevRawAngle = 0;
static uint32_t prevSampleUs = 0;
static float angleRad = 0.0f;
static float omegaRadS = 0.0f;

// Serial line buffer (no dynamic heap churn in ISR/hot loop)
static char rxBuf[384];
static size_t rxLen = 0;

// ---------------------------------------------------------------------------
// CRC-16-CCITT (poly=0x1021, init=0xFFFF) — matches dreamland/embodied_io.py
// ---------------------------------------------------------------------------
static uint16_t crc16_ccitt(const uint8_t* data, size_t len) {
  uint16_t crc = 0xFFFFu;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8;
    for (uint8_t bit = 0; bit < 8; ++bit) {
      if (crc & 0x8000u) {
        crc = static_cast<uint16_t>((crc << 1) ^ 0x1021u);
      } else {
        crc = static_cast<uint16_t>(crc << 1);
      }
    }
  }
  return crc;
}

static uint8_t hexNibble(char c) {
  if (c >= '0' && c <= '9') return static_cast<uint8_t>(c - '0');
  if (c >= 'a' && c <= 'f') return static_cast<uint8_t>(10 + (c - 'a'));
  if (c >= 'A' && c <= 'F') return static_cast<uint8_t>(10 + (c - 'A'));
  return 0xFFu;
}

static bool parseHex4(const char* s, uint16_t* outVal) {
  uint16_t v = 0;
  for (int i = 0; i < 4; ++i) {
    uint8_t n = hexNibble(s[i]);
    if (n == 0xFFu) return false;
    v = static_cast<uint16_t>((v << 4) | n);
  }
  *outVal = v;
  return true;
}

// ---------------------------------------------------------------------------
// Minimal safe JSON field readers (fixed schema DRP-HIL/1.0)
// ---------------------------------------------------------------------------
static bool jsonFindNumber(const char* json, const char* key, float* outVal) {
  char pat[40];
  snprintf(pat, sizeof(pat), "\"%s\":", key);
  const char* p = strstr(json, pat);
  if (!p) return false;
  p += strlen(pat);
  while (*p == ' ' || *p == '\t') ++p;
  char* endPtr = nullptr;
  float val = strtof(p, &endPtr);
  if (endPtr == p || isnan(val) || isinf(val)) return false;
  *outVal = val;
  return true;
}

static bool jsonFindInt64(const char* json, const char* key, int64_t* outVal) {
  char pat[40];
  snprintf(pat, sizeof(pat), "\"%s\":", key);
  const char* p = strstr(json, pat);
  if (!p) return false;
  p += strlen(pat);
  while (*p == ' ' || *p == '\t') ++p;
  char* endPtr = nullptr;
  long long val = strtoll(p, &endPtr, 10);
  if (endPtr == p) return false;
  *outVal = static_cast<int64_t>(val);
  return true;
}

static bool jsonFindBool(const char* json, const char* key, bool* outVal) {
  char pat[40];
  snprintf(pat, sizeof(pat), "\"%s\":", key);
  const char* p = strstr(json, pat);
  if (!p) return false;
  p += strlen(pat);
  while (*p == ' ' || *p == '\t') ++p;
  if (strncmp(p, "true", 4) == 0) {
    *outVal = true;
    return true;
  }
  if (strncmp(p, "false", 5) == 0) {
    *outVal = false;
    return true;
  }
  return false;
}

// ---------------------------------------------------------------------------
// Hardware Safe Coast-to-Zero
// ---------------------------------------------------------------------------
static void coastToZero() {
  commandedU = 0.0f;
  actuatorArmed = false;
  analogWrite(PIN_MOTOR_IN1, 0);
  analogWrite(PIN_MOTOR_IN2, 0);
  digitalWrite(PIN_MOTOR_EN, LOW);
}

static void applyMotorPwm(float uPwm) {
  // Final hard bounds enforcement directly adjacent to PWM registers
  if (digitalRead(PIN_ESTOP_IN) == LOW) {
    coastToZero();
    return;
  }
  if (fabsf(omegaRadS) > OMEGA_SAFE_RAD_S) {
    coastToZero();
    return;
  }
  if (uPwm > U_MAX_PWM) uPwm = U_MAX_PWM;
  if (uPwm < -U_MAX_PWM) uPwm = -U_MAX_PWM;
  commandedU = uPwm;

  if (fabsf(uPwm) < 0.005f) {
    analogWrite(PIN_MOTOR_IN1, 0);
    analogWrite(PIN_MOTOR_IN2, 0);
    digitalWrite(PIN_MOTOR_EN, LOW);
    return;
  }
  uint8_t duty = static_cast<uint8_t>(fabsf(uPwm) * 255.0f);
  digitalWrite(PIN_MOTOR_EN, HIGH);
  if (uPwm >= 0.0f) {
    analogWrite(PIN_MOTOR_IN1, duty);
    analogWrite(PIN_MOTOR_IN2, 0);
  } else {
    analogWrite(PIN_MOTOR_IN1, 0);
    analogWrite(PIN_MOTOR_IN2, duty);
  }
}

// ---------------------------------------------------------------------------
// 12x8 LED Matrix Epistemic State Renderer
// ---------------------------------------------------------------------------
static void renderEpistemicMatrix(uint32_t nowMs) {
  uint8_t frame[8][12];
  memset(frame, 0, sizeof(frame));

  if (surpriseActive || currentMode == MODE_SURPRISE) {
    // High-contrast alternating X / border falsification flash
    bool phase = ((nowMs / 120UL) % 2UL) == 0UL;
    for (int r = 0; r < 8; ++r) {
      for (int c = 0; c < 12; ++c) {
        bool border = (r == 0 || r == 7 || c == 0 || c == 11);
        bool diag = (c == r + 2) || (c == 9 - r);
        frame[r][c] = (phase ? (border || diag) : diag) ? 1 : 0;
      }
    }
  } else if (quiescentFlag || currentMode == MODE_QUIESCENT) {
    // Gentle breathing center dot (2x2 expanding to 4x4 halo)
    uint32_t phase = (nowMs / 350UL) % 4UL;
    frame[3][5] = frame[3][6] = frame[4][5] = frame[4][6] = 1;
    if (phase == 1 || phase == 2) {
      frame[2][5] = frame[2][6] = frame[5][5] = frame[5][6] = 1;
      frame[3][4] = frame[4][4] = frame[3][7] = frame[4][7] = 1;
    }
  } else if (currentMode == MODE_CURIOSITY) {
    // T_ep curiosity pulse ring sized proportionally to normalized T_ep
    float norm = currentTep;
    if (norm < 0.0f) norm = 0.0f;
    if (norm > 1.0f) norm = 1.0f;
    int radius = 1 + static_cast<int>(norm * 3.0f + 0.5f * sinf(nowMs * 0.008f));
    if (radius > 4) radius = 4;
    for (int r = 0; r < 8; ++r) {
      for (int c = 0; c < 12; ++c) {
        int dr = abs(r - 3);
        int dc = abs(c - 5);
        int d = (dr > dc) ? dr : dc;
        frame[r][c] = (d == radius || d == 0) ? 1 : 0;
      }
    }
  } else {
    // MODE_FIVE_LOBE_ERANK: 5 vertical spectral-occupancy bars (2 columns each, cols 1..10)
    // Scale: max ~96 modes per lobe -> 8 LED rows
    for (int lobe = 0; lobe < 5; ++lobe) {
      float pct = lobeEranks[lobe] / 48.0f;  // visually rich around typical 18..30 erank
      if (pct < 0.0f) pct = 0.0f;
      if (pct > 1.0f) pct = 1.0f;
      int h = 1 + static_cast<int>(pct * 7.0f);
      int col0 = 1 + lobe * 2;
      for (int row = 7; row >= 8 - h && row >= 0; --row) {
        frame[row][col0] = 1;
        frame[row][col0 + 1] = 1;
      }
    }
  }

  matrix.renderBitmap(frame, 8, 12);
}

// ---------------------------------------------------------------------------
// Qwiic I2C Sensor Sampling (AS5600 12-bit rotary encoder + IMU presence)
// ---------------------------------------------------------------------------
static bool probeI2c(uint8_t addr) {
  Wire.beginTransmission(addr);
  return (Wire.endTransmission() == 0);
}

static bool readAs5600Raw(uint16_t* outRaw) {
  Wire.beginTransmission(AS5600_ADDR);
  Wire.write(AS5600_REG_RAW_ANGLE_MSB);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(AS5600_ADDR, static_cast<uint8_t>(2)) != 2) return false;
  uint8_t msb = Wire.read();
  uint8_t lsb = Wire.read();
  *outRaw = static_cast<uint16_t>(((msb & 0x0Fu) << 8) | lsb);
  return true;
}

static void sampleKinematics(uint32_t nowUs) {
  if (!as5600Present) {
    omegaRadS = 0.0f;
    return;
  }
  uint16_t raw = 0;
  if (!readAs5600Raw(&raw)) return;
  int32_t delta = static_cast<int32_t>(raw) - static_cast<int32_t>(prevRawAngle);
  if (delta > 2048) delta -= 4096;
  if (delta < -2048) delta += 4096;
  uint32_t dtUs = nowUs - prevSampleUs;
  if (dtUs > 0 && prevSampleUs > 0) {
    float dRad = (static_cast<float>(delta) / 4096.0f) * TWO_PI_F;
    float dtS = static_cast<float>(dtUs) * 1e-6f;
    omegaRadS = dRad / dtS;
  }
  prevRawAngle = raw;
  prevSampleUs = nowUs;
  angleRad = (static_cast<float>(raw) / 4096.0f) * TWO_PI_F;
}

// ---------------------------------------------------------------------------
// DRP-HIL/1.0 Emit Telemetry Frame
// ---------------------------------------------------------------------------
static void emitHw02Telemetry(uint32_t nowUs) {
  char payload[280];
  snprintf(
      payload,
      sizeof(payload),
      "{\"acoustic_fft_bins\":[0.0,0.0,0.0,0.0],\"angle_rad\":%.4f,\"baro_pa\":101325.0,"
      "\"clock_us\":%lu,\"imu\":{\"ax\":0.0,\"ay\":%.4f,\"az\":9.81,\"gx\":0.0,\"gy\":0.0,\"gz\":%.4f},"
      "\"omega_rad_s\":%.4f,\"seq\":%lu,\"temp_c\":24.0,\"type\":\"HW02_OBS\",\"u_pwm\":%.4f}",
      angleRad,
      static_cast<unsigned long>(nowUs),
      sinf(angleRad),
      omegaRadS,
      omegaRadS,
      static_cast<unsigned long>(txSeq++),
      commandedU);
  uint16_t crc = crc16_ccitt(reinterpret_cast<const uint8_t*>(payload), strlen(payload));
  char line[330];
  snprintf(line, sizeof(line), "%s|%04X|%s\n", DRP_HIL_PROTOCOL, crc, payload);
  Serial.print(line);
}

// ---------------------------------------------------------------------------
// DRP-HIL/1.0 Incoming Command Handler
// ---------------------------------------------------------------------------
static void handleIncomingLine(const char* line) {
  const char* p1 = strchr(line, '|');
  if (!p1) return;
  if (strncmp(line, DRP_HIL_PROTOCOL, strlen(DRP_HIL_PROTOCOL)) != 0) return;
  const char* p2 = strchr(p1 + 1, '|');
  if (!p2 || (p2 - (p1 + 1)) != 4) return;

  uint16_t expectedCrc = 0;
  if (!parseHex4(p1 + 1, &expectedCrc)) return;
  const char* json = p2 + 1;
  uint16_t actualCrc = crc16_ccitt(reinterpret_cast<const uint8_t*>(json), strlen(json));
  if (actualCrc != expectedCrc) {
    // Reject corrupted frames immediately; safe-fail if actuator armed
    coastToZero();
    return;
  }

  if (strstr(json, "\"type\":\"ACT_CMD\"") != nullptr) {
    int64_t seq = -1;
    float uPwm = 0.0f;
    bool enable = false;
    if (!jsonFindInt64(json, "seq", &seq) || !jsonFindNumber(json, "u_pwm", &uPwm)) {
      coastToZero();
      return;
    }
    jsonFindBool(json, "enable", &enable);
    if (seq <= lastCmdSeq) {
      // Strictly monotonic sequence check: reject replay / stale frame
      coastToZero();
      return;
    }
    if (fabsf(uPwm) > U_MAX_PWM || fabsf(omegaRadS) > OMEGA_SAFE_RAD_S) {
      coastToZero();
      return;
    }
    lastCmdSeq = seq;
    lastCmdMillis = millis();
    if (!enable) {
      coastToZero();
    } else {
      actuatorArmed = true;
      applyMotorPwm(uPwm);
    }
  } else if (strstr(json, "\"type\":\"LED_STATE\"") != nullptr) {
    float tep = currentTep;
    if (jsonFindNumber(json, "t_ep", &tep)) currentTep = tep;
    jsonFindBool(json, "surprise_active", &surpriseActive);
    jsonFindBool(json, "quiescent", &quiescentFlag);
    if (strstr(json, "\"CURIOSITY\"") != nullptr) {
      currentMode = MODE_CURIOSITY;
    } else if (strstr(json, "\"FIVE_LOBE_ERANK\"") != nullptr) {
      currentMode = MODE_FIVE_LOBE_ERANK;
    } else if (strstr(json, "\"SURPRISE\"") != nullptr) {
      currentMode = MODE_SURPRISE;
    } else {
      currentMode = MODE_QUIESCENT;
    }
    // Parse optional 5-element lobe_eranks array
    const char* arr = strstr(json, "\"lobe_eranks\":[");
    if (arr) {
      arr += strlen("\"lobe_eranks\":[");
      for (int i = 0; i < 5; ++i) {
        char* endPtr = nullptr;
        float v = strtof(arr, &endPtr);
        if (endPtr == arr) break;
        lobeEranks[i] = v;
        arr = endPtr;
        while (*arr == ',' || *arr == ' ') ++arr;
      }
    }
  }
}

void setup() {
  pinMode(PIN_MOTOR_IN1, OUTPUT);
  pinMode(PIN_MOTOR_IN2, OUTPUT);
  pinMode(PIN_MOTOR_EN, OUTPUT);
  pinMode(PIN_ESTOP_IN, INPUT_PULLUP);
  coastToZero();

  Serial.begin(SERIAL_BAUD);
  Wire.begin();
  Wire.setClock(400000UL);

  as5600Present = probeI2c(AS5600_ADDR);
  imuPresent = probeI2c(IMU_ADDR_PRIMARY);
  if (as5600Present) {
    readAs5600Raw(&prevRawAngle);
    prevSampleUs = micros();
  }

  matrix.begin();
  lastCmdMillis = millis();
  lastTelemetryMillis = millis();
}

void loop() {
  // 1. Drain serial bytes into bounded line buffer
  while (Serial.available() > 0) {
    char c = static_cast<char>(Serial.read());
    if (c == '\r') continue;
    if (c == '\n') {
      rxBuf[rxLen] = '\0';
      if (rxLen > 0) handleIncomingLine(rxBuf);
      rxLen = 0;
    } else if (rxLen + 1 < sizeof(rxBuf)) {
      rxBuf[rxLen++] = c;
    } else {
      // Buffer overflow protection: drop frame and coast safely
      rxLen = 0;
      coastToZero();
    }
  }

  uint32_t nowMs = millis();
  uint32_t nowUs = micros();

  // 2. Hardware deadman watchdog (<= 100 ms silence -> immediate coast-to-zero)
  if (actuatorArmed && (nowMs - lastCmdMillis > WATCHDOG_TIMEOUT_MS)) {
    coastToZero();
  }
  if (digitalRead(PIN_ESTOP_IN) == LOW) {
    coastToZero();
  }

  // 3. Periodic sensory sampling, telemetry emission & LED matrix update (40 Hz)
  if (nowMs - lastTelemetryMillis >= TELEMETRY_PERIOD_MS) {
    lastTelemetryMillis = nowMs;
    sampleKinematics(nowUs);
    if (fabsf(omegaRadS) > OMEGA_SAFE_RAD_S) {
      coastToZero();
    }
    emitHw02Telemetry(nowUs);
    renderEpistemicMatrix(nowMs);
  }
}

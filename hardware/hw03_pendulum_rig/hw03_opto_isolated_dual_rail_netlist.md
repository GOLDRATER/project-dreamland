# HW-03 Opto-Isolated Dual-Rail Carrier — Netlist & Safety Spec

**Version:** Project Dreamland v11.1 (`DRP-HIL/1.0`)
**KiCad Netlist:** [`hw03_opto_isolated_dual_rail.net`](./hw03_opto_isolated_dual_rail.net)
**Mechanical CAD:** [`pendulum_reaction_wheel_mount.scad`](./pendulum_reaction_wheel_mount.scad)
**Firmware:** [`uno_r4_dreamland_node.ino`](../../firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino)

---

## 1. Galvanic Isolation & Creepage Rules

| Domain | Rail | Return | Allowed Parts |
| :--- | :--- | :--- | :--- |
| **Logic / Sensory** | `+5V_LOGIC` (3.3 V Qwiic regulator on board) | `GND_LOGIC` | `U1` (UNO R4 WiFi), `U5` (AS5600), `J1` (Qwiic IMU), LED sides of `U2`/`U3`/`U4`, `SW1` (E-stop) |
| **Motor Power** | `+12V_MOTOR` (fused via `F1` PTC 3 A + `D1` SMBJ15CA TVS) | `GND_MOTOR` | `U6` (DRV8871), `C_BULK`, `C_DEC`, `R_ILIM`, `R_WD_PULLDOWN`, collector sides of `U2`/`U3`/`U4`, `J2`, `J3` |

- **Zero shared ground copper** between `GND_LOGIC` and `GND_MOTOR`.
- **Minimum creepage / clearance across isolation barrier:** `>= 3.0 mm` (under `U2`, `U3`, and `U4` DIP-8/DIP-4 bodies, with milled slot optional for PCBWay fabrication).
- **Default fail-safe:** `R_WD_PULLDOWN` (`10 kΩ`) pulls `ISO_EN_SAFE` to `GND_MOTOR` whenever the MCU resets, loses power, or stops refreshing the `<= 100 ms` deadman watchdog — guaranteeing automatic coast-to-zero.

## 2. Key Wiring Table

| From | To | Signal | Notes |
| :--- | :--- | :--- | :--- |
| `U1.D5` | `R_IN1` → `U2.LED+` | `MCU_PWM_IN1` | High-speed 10 MBd `6N137` optocoupler for PWM A |
| `U1.D6` | `R_IN2` → `U3.LED+` | `MCU_PWM_IN2` | High-speed 10 MBd `6N137` optocoupler for PWM B |
| `U1.D7` | `R_EN` → `U4.LED+` | `MCU_MOTOR_EN` | `PC817` enable gate with `R_WD_PULLDOWN` fail-safe |
| `U1.D4` | `SW1` → `GND_LOGIC` | `MCU_ESTOP_SENSE` | Active-LOW hardware E-stop (`INPUT_PULLUP`) |
| `J1` (Qwiic) | `U1.SDA/SCL` + `U5` | `I2C_SDA`, `I2C_SCL` | 400 kHz Fast-Mode I2C; AS5600 at `0x36` |
| `U6.ILIM` | `R_ILIM` (`33 kΩ`) → `GND_MOTOR` | Current limit | Limits stall current (`I_LIM ≈ 64 kV / 33 kΩ ≈ 1.9 A`) |
| `J2` | `F1` → `D1` → `U6.VM` | `+12V_MOTOR` | Polarity-protected, transient-clamped supply |

## 3. Bench Commissioning Checklist

1. Continuity-check isolation: `GND_LOGIC` to `GND_MOTOR` resistance must read `> 10 MΩ` before applying 12 V.
2. Confirm AS5600 diametric magnet sits centered with `1.5 mm` air-gap (valid range `0.5–3.0 mm`).
3. Power logic rail over USB-C only; verify `HW02_OBS` frames pass CRC-16-CCITT (`0x1021`/`0xFFFF`).
4. Verify watchdog cutoff: send one `ACT_CMD`, pause `> 100 ms`, confirm `PIN_MOTOR_EN` drops `LOW` and motor coasts freely.
5. Verify hardware E-stop (`SW1`) drops PWM to `0` independently of software state.

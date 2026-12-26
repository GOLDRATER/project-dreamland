/*
 * Project Dreamland v14.0 — HW-02D RP2350 3-Lane Synchronous 5-Channel PDM & FM-Chirp Bridge
 *
 * Hardware target:
 *   - RP2350 MCU @ 147.456 MHz (exact 48x multiple of 3.072 MHz PDM bit-clock)
 *   - Infineon KIT_IM72D128V01_FLEX (5 phase-matched flex PDM MEMS mics on L=80 mm spider)
 *   - GP2 = PDM_DATA0 (r_1 L-edge, r_2 R-edge)
 *   - GP3 = PDM_DATA1 (r_3 L-edge, r_4 R-edge)
 *   - GP4 = PDM_DATA2 (r_0 centroid L-edge)
 *   - GP5 = PDM_CLK   (shared 3.072 MHz sideset clock, 50.0% duty cycle, 0-cycle skew)
 *   - GP6 = CHIRP_PWM (coaxial 25-40 kHz bounded-amplitude ultrasonic piezo emitter)
 *
 * Wire protocol:
 *   DRP-HIL/1.0|<CRC16_HEX4>|{"type":"HW02D_TETRA_OBS","seq":...,"clock_us":...,"t0_chirp_us":...,"toa_us":[...],"temp_c":...,"snr_db":...}\n
 *   Ingested strictly at TaintLevel = 3 under namespace sensory.raw.hw02d.*
 *
 * Zero PII. Zero secrets. Zero external tokens.
 */

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>

#include "hardware/adc.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/pio.h"
#include "hardware/pwm.h"
#include "pico/stdlib.h"

#include "tetra_cic_chirp_dsp.h"
#include "tetra_pdm_3lane.pio.h"

namespace {

constexpr char DRP_HIL_PROTOCOL[] = "DRP-HIL/1.0";
constexpr uint PIN_PDM_DATA_BASE  = 2u;   /* GP2, GP3, GP4 */
constexpr uint PIN_PDM_CLK        = 5u;   /* GP5 shared clock */
constexpr uint PIN_CHIRP_PWM      = 6u;   /* GP6 coaxial 25-40 kHz chirp */
constexpr uint32_t CHIRP_LEN_PCM  = 96u;  /* 1.0 ms @ 96 kHz */
constexpr uint32_t WINDOW_PCM     = 768u; /* 8.0 ms (~2.75 m round-trip) @ 96 kHz */
constexpr uint32_t WORDS_PER_BURST = (WINDOW_PCM * dreamland::hw02d::CIC_DECIMATION_R) / 5u;

static uint32_t dma_rx_buf_a[WORDS_PER_BURST];
static uint32_t dma_rx_buf_b[WORDS_PER_BURST];
static int16_t  pcm_ring[dreamland::hw02d::NUM_CHANNELS][WINDOW_PCM];
static int16_t  chirp_tpl[CHIRP_LEN_PCM];
static dreamland::hw02d::Cic3Decimator cic[dreamland::hw02d::NUM_CHANNELS];

static bool is_finite_f(float v) {
    return std::isfinite(v) != 0;
}

/* Read RP2350 internal die/ambient temperature sensor (deg C) for c^2(T) calibration telemetry. */
static float read_ambient_temp_c() {
    adc_select_input(4u);
    const uint16_t raw = adc_read();
    const float v = static_cast<float>(raw) * (3.3f / 4096.0f);
    const float temp_c = 27.0f - (v - 0.706f) / 0.001721f;
    return is_finite_f(temp_c) ? temp_c : 20.0f;
}

/* Fire amplitude-bounded 1.0 ms linear 25-40 kHz PWM FM chirp on GP6 and return t0_chirp_us. */
static uint64_t emit_bounded_fm_chirp_us() {
    const uint slice = pwm_gpio_to_slice_num(PIN_CHIRP_PWM);
    const uint chan  = pwm_gpio_to_channel(PIN_CHIRP_PWM);
    const uint64_t t0 = time_us_64();

    /* Step sweep from 25 kHz -> 40 kHz across 16 steps (62.5 us each) at safe 35% duty cap */
    for (uint32_t s = 0; s < 16u; ++s) {
        const uint32_t f_hz = dreamland::hw02d::CHIRP_F_START_HZ
            + ((dreamland::hw02d::CHIRP_F_END_HZ - dreamland::hw02d::CHIRP_F_START_HZ) * s) / 15u;
        const uint32_t wrap = TETRA_PIO_SYS_CLK_HZ / f_hz;
        pwm_set_wrap(slice, static_cast<uint16_t>(wrap));
        pwm_set_chan_level(slice, chan, static_cast<uint16_t>((wrap * 35u) / 100u));
        pwm_set_enabled(slice, true);
        sleep_us(62u);
    }
    pwm_set_chan_level(slice, chan, 0u);
    pwm_set_enabled(slice, false);
    return t0;
}

static void emit_drp_hil_hw02d_frame(
    uint32_t seq,
    uint64_t clock_us,
    uint64_t t0_chirp_us,
    const float toa_us[dreamland::hw02d::NUM_CHANNELS],
    float temp_c,
    float min_snr_db
) {
    for (uint32_t ch = 0; ch < dreamland::hw02d::NUM_CHANNELS; ++ch) {
        if (!is_finite_f(toa_us[ch])) {
            return; /* Never emit NaN/Inf onto strict-JSON DRP-HIL/1.0 wire */
        }
    }
    if (!is_finite_f(temp_c) || !is_finite_f(min_snr_db)) {
        return;
    }

    char json_buf[320];
    const int n = std::snprintf(
        json_buf,
        sizeof(json_buf),
        "{\"clock_us\":%llu,\"edge_mm\":80.0,\"pdm_clk_hz\":3072000,\"seq\":%lu,"
        "\"snr_db\":%.2f,\"t0_chirp_us\":%llu,\"temp_c\":%.2f,"
        "\"toa_us\":[%.3f,%.3f,%.3f,%.3f,%.3f],\"type\":\"HW02D_TETRA_OBS\"}",
        static_cast<unsigned long long>(clock_us),
        static_cast<unsigned long>(seq),
        static_cast<double>(min_snr_db),
        static_cast<unsigned long long>(t0_chirp_us),
        static_cast<double>(temp_c),
        static_cast<double>(toa_us[0]),
        static_cast<double>(toa_us[1]),
        static_cast<double>(toa_us[2]),
        static_cast<double>(toa_us[3]),
        static_cast<double>(toa_us[4])
    );
    if (n <= 0 || static_cast<size_t>(n) >= sizeof(json_buf)) {
        return;
    }
    const uint16_t crc = dreamland::hw02d::crc16_ccitt(
        reinterpret_cast<const uint8_t*>(json_buf),
        static_cast<size_t>(n)
    );
    std::printf("%s|%04X|%s\n", DRP_HIL_PROTOCOL, static_cast<unsigned int>(crc), json_buf);
}

} /* namespace */

int main() {
    set_sys_clock_khz(TETRA_PIO_SYS_CLK_HZ / 1000u, true);
    stdio_init_all();

    adc_init();
    adc_set_temp_sensor_enabled(true);
    gpio_set_function(PIN_CHIRP_PWM, GPIO_FUNC_PWM);

    dreamland::hw02d::generate_fm_chirp_q15(chirp_tpl, CHIRP_LEN_PCM);

    PIO pio = pio0;
    const uint sm = pio_claim_unused_sm(pio, true);
    const uint offset = pio_add_program(pio, &tetra_pdm_3lane_program);
    tetra_pdm_3lane_program_init(pio, sm, offset, PIN_PDM_DATA_BASE, PIN_PDM_CLK, TETRA_PIO_CLKDIV);

    const int dma_ch = dma_claim_unused_channel(true);
    dma_channel_config dcfg = dma_channel_get_default_config(dma_ch);
    channel_config_set_transfer_data_size(&dcfg, DMA_SIZE_32);
    channel_config_set_read_increment(&dcfg, false);
    channel_config_set_write_increment(&dcfg, true);
    channel_config_set_dreq(&dcfg, pio_get_dreq(pio, sm, false));

    uint32_t seq = 1u;
    bool use_buf_a = true;

    while (true) {
        uint32_t* active_buf = use_buf_a ? dma_rx_buf_a : dma_rx_buf_b;
        use_buf_a = !use_buf_a;

        pio_sm_clear_fifos(pio, sm);
        dma_channel_configure(dma_ch, &dcfg, active_buf, &pio->rxf[sm], WORDS_PER_BURST, true);
        const uint64_t t0_chirp_us = emit_bounded_fm_chirp_us();
        dma_channel_wait_for_finish_blocking(dma_ch);
        const uint64_t clock_us = time_us_64();

        for (uint32_t ch = 0; ch < dreamland::hw02d::NUM_CHANNELS; ++ch) {
            cic[ch].reset();
        }

        uint32_t pcm_idx[dreamland::hw02d::NUM_CHANNELS] = {0u, 0u, 0u, 0u, 0u};
        int8_t unpacked[dreamland::hw02d::NUM_CHANNELS][5];
        for (uint32_t w = 0; w < WORDS_PER_BURST; ++w) {
            dreamland::hw02d::deinterleave_30bit_word(active_buf[w], unpacked);
            for (uint32_t clk = 0; clk < 5u; ++clk) {
                for (uint32_t ch = 0; ch < dreamland::hw02d::NUM_CHANNELS; ++ch) {
                    int16_t sample = 0;
                    if (cic[ch].push_bit(unpacked[ch][clk], &sample) && pcm_idx[ch] < WINDOW_PCM) {
                        pcm_ring[ch][pcm_idx[ch]++] = sample;
                    }
                }
            }
        }

        float toa_us[dreamland::hw02d::NUM_CHANNELS] = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f};
        float min_snr_db = 99.0f;
        for (uint32_t ch = 0; ch < dreamland::hw02d::NUM_CHANNELS; ++ch) {
            const auto pk = dreamland::hw02d::matched_filter_toa_us(
                pcm_ring[ch], pcm_idx[ch], chirp_tpl, CHIRP_LEN_PCM
            );
            toa_us[ch] = pk.toa_us;
            if (pk.snr_db < min_snr_db) {
                min_snr_db = pk.snr_db;
            }
        }

        const float temp_c = read_ambient_temp_c();
        emit_drp_hil_hw02d_frame(seq++, clock_us, t0_chirp_us, toa_us, temp_c, min_snr_db);
        sleep_ms(20u);
    }
}

/*
 * Project Dreamland v14.0 — HW-02D Fixed-Point CIC Decimator, 25-40 kHz FM-Chirp Matched Filter
 * & CRC-16-CCITT Framing Helpers for RP2350 3-Lane Synchronous 5-Channel PDM Bridge.
 *
 * Pipeline:
 *   - Input : 30-bit PIO RX FIFO words (5 PDM clocks x 3 data lanes x 2 edges @ 3.072 MHz)
 *   - Stage1: Synchronous 5-channel de-interleaver (r_0 centroid + r_1..r_4 tetrahedral vertices)
 *   - Stage2: 3-stage fixed-point int32_t CIC (sinc^3) decimator, R = 32 -> 96.0 kHz PCM (Nyquist 48.0 kHz)
 *   - Stage3: Coaxial 25-40 kHz linear FM-chirp Q15 matched filter + 3-point parabolic subsample ToA peak
 *   - Stage4: CRC-16-CCITT (poly=0x1021, init=0xFFFF) matching dreamland/embodied_io.py byte-for-byte
 *
 * Zero PII. Zero secrets. Zero external tokens.
 */

#ifndef DREAMLAND_TETRA_CIC_CHIRP_DSP_H
#define DREAMLAND_TETRA_CIC_CHIRP_DSP_H

#include <cmath>
#include <cstddef>
#include <cstdint>

namespace dreamland::hw02d {

static constexpr uint32_t PDM_CLK_HZ        = 3072000u;
static constexpr uint32_t CIC_DECIMATION_R  = 32u;
static constexpr uint32_t PCM_FS_HZ         = PDM_CLK_HZ / CIC_DECIMATION_R; /* 96000 Hz */
static constexpr uint32_t PCM_NYQUIST_HZ    = PCM_FS_HZ / 2u;                /* 48000 Hz */
static constexpr uint32_t CHIRP_F_START_HZ  = 25000u;
static constexpr uint32_t CHIRP_F_END_HZ    = 40000u;
static constexpr uint32_t NUM_CHANNELS      = 5u;
static constexpr float    TETRA_EDGE_LEN_MM = 80.0f;

static_assert(PCM_FS_HZ == 96000u, "CIC decimation R=32 from 3.072 MHz must yield 96.0 kHz PCM");
static_assert(CHIRP_F_END_HZ < PCM_NYQUIST_HZ, "40 kHz chirp upper band must stay strictly below 48 kHz Nyquist");

/*
 * Unpack one 30-bit PIO RX FIFO word (5 PDM clocks, 6 bits/clock MSB-first) into
 * 5 synchronous +1/-1 PDM bit streams:
 *   ch0 = r_0 (Lane 2 L-edge, bit 2 of L-nibble)
 *   ch1 = r_1 (Lane 0 L-edge, bit 0 of L-nibble)
 *   ch2 = r_2 (Lane 0 R-edge, bit 0 of R-nibble)
 *   ch3 = r_3 (Lane 1 L-edge, bit 1 of L-nibble)
 *   ch4 = r_4 (Lane 1 R-edge, bit 1 of R-nibble)
 */
static inline void deinterleave_30bit_word(uint32_t word30, int8_t out_pdm[NUM_CHANNELS][5]) {
    for (uint32_t clk = 0; clk < 5u; ++clk) {
        const uint32_t shift = (4u - clk) * 6u;
        const uint32_t sextet = (word30 >> shift) & 0x3Fu;
        const uint32_t l_lanes = (sextet >> 3u) & 0x07u;
        const uint32_t r_lanes = sextet & 0x07u;

        out_pdm[0][clk] = (l_lanes & 0x04u) ? 1 : -1; /* r_0 centroid (DATA2 L) */
        out_pdm[1][clk] = (l_lanes & 0x01u) ? 1 : -1; /* r_1 vertex   (DATA0 L) */
        out_pdm[2][clk] = (r_lanes & 0x01u) ? 1 : -1; /* r_2 vertex   (DATA0 R) */
        out_pdm[3][clk] = (l_lanes & 0x02u) ? 1 : -1; /* r_3 vertex   (DATA1 L) */
        out_pdm[4][clk] = (r_lanes & 0x02u) ? 1 : -1; /* r_4 vertex   (DATA1 R) */
    }
}

/* 3-stage fixed-point int32_t CIC (sinc^3) decimator, R = 32 (gain = R^3 = 32768 = 2^15). */
struct Cic3Decimator {
    int32_t integ[3] = {0, 0, 0};
    int32_t comb_prev[3] = {0, 0, 0};
    uint32_t phase = 0u;

    inline void reset() {
        for (int i = 0; i < 3; ++i) {
            integ[i] = 0;
            comb_prev[i] = 0;
        }
        phase = 0u;
    }

    inline bool push_bit(int8_t pdm_pm1, int16_t* pcm_out) {
        integ[0] += static_cast<int32_t>(pdm_pm1);
        integ[1] += integ[0];
        integ[2] += integ[1];
        ++phase;
        if (phase < CIC_DECIMATION_R) {
            return false;
        }
        phase = 0u;

        int32_t c0 = integ[2] - comb_prev[0];
        comb_prev[0] = integ[2];
        int32_t c1 = c0 - comb_prev[1];
        comb_prev[1] = c0;
        int32_t c2 = c1 - comb_prev[2];
        comb_prev[2] = c1;

        /* Normalize unity passband gain (R^3 = 32768 -> shift right 1 bit into Q15 range). */
        int32_t scaled = c2 >> 1;
        if (scaled > 32767) scaled = 32767;
        if (scaled < -32768) scaled = -32768;
        *pcm_out = static_cast<int16_t>(scaled);
        return true;
    }
};

/* Generate Q15 25-40 kHz Hann-windowed linear FM-chirp matched-filter template at 96 kHz. */
static inline void generate_fm_chirp_q15(int16_t* tpl, size_t n_samples) {
    constexpr float TWO_PI = 6.28318530718f;
    const float fs = static_cast<float>(PCM_FS_HZ);
    const float f0 = static_cast<float>(CHIRP_F_START_HZ);
    const float f1 = static_cast<float>(CHIRP_F_END_HZ);
    const float duration = static_cast<float>(n_samples) / fs;
    const float k_rate = (f1 - f0) / (duration > 1e-6f ? duration : 1e-6f);

    for (size_t n = 0; n < n_samples; ++n) {
        const float t = static_cast<float>(n) / fs;
        const float hann = 0.5f * (1.0f - std::cos(TWO_PI * static_cast<float>(n) / static_cast<float>(n_samples - 1u)));
        const float phi = TWO_PI * (f0 * t + 0.5f * k_rate * t * t);
        const float val = hann * std::sin(phi) * 30000.0f;
        tpl[n] = static_cast<int16_t>(val);
    }
}

struct MatchedFilterPeak {
    float toa_us;
    float snr_db;
    int32_t peak_index;
};

/* Fixed-point matched-filter cross-correlator + 3-point parabolic subsample ToA peak extractor. */
static inline MatchedFilterPeak matched_filter_toa_us(
    const int16_t* pcm,
    size_t pcm_len,
    const int16_t* tpl,
    size_t tpl_len
) {
    if (pcm_len <= tpl_len + 2u) {
        return {0.0f, 0.0f, 0};
    }
    const size_t n_lags = pcm_len - tpl_len;
    int64_t best_val = -1;
    int64_t prev_val = 0;
    int64_t next_val = 0;
    size_t best_lag = 1u;
    double sum_abs = 0.0;

    int64_t prev_lag_corr = 0;
    for (size_t lag = 0; lag < n_lags; ++lag) {
        int64_t acc = 0;
        for (size_t k = 0; k < tpl_len; ++k) {
            acc += static_cast<int64_t>(pcm[lag + k]) * static_cast<int64_t>(tpl[k]);
        }
        const int64_t mag = acc >= 0 ? acc : -acc;
        sum_abs += static_cast<double>(mag);
        if (lag > 0u && lag + 1u < n_lags && mag > best_val) {
            best_val = mag;
            best_lag = lag;
            prev_val = prev_lag_corr;
        } else if (lag == best_lag + 1u) {
            next_val = mag;
        }
        prev_lag_corr = mag;
    }

    /* 3-point parabolic subsample refinement around best_lag */
    const double denom = static_cast<double>(prev_val - 2 * best_val + next_val);
    double delta = 0.0;
    if (std::fabs(denom) > 1e-6) {
        delta = 0.5 * static_cast<double>(prev_val - next_val) / denom;
        if (delta > 0.5) delta = 0.5;
        if (delta < -0.5) delta = -0.5;
    }
    const double refined_lag = static_cast<double>(best_lag) + delta;
    const float toa_us = static_cast<float>((refined_lag * 1e6) / static_cast<double>(PCM_FS_HZ));
    const double mean_mag = (sum_abs / static_cast<double>(n_lags)) + 1.0;
    const float snr_db = static_cast<float>(20.0 * std::log10((static_cast<double>(best_val) + 1.0) / mean_mag));
    return {toa_us, snr_db, static_cast<int32_t>(best_lag)};
}

/* Exact CRC-16-CCITT (poly=0x1021, init=0xFFFF) over UTF-8 JSON bytes. */
static inline uint16_t crc16_ccitt(const uint8_t* data, size_t len) {
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= static_cast<uint16_t>(data[i]) << 8u;
        for (uint8_t bit = 0; bit < 8u; ++bit) {
            if (crc & 0x8000u) {
                crc = static_cast<uint16_t>((crc << 1u) ^ 0x1021u);
            } else {
                crc = static_cast<uint16_t>(crc << 1u);
            }
        }
    }
    return crc;
}

} /* namespace dreamland::hw02d */

#endif /* DREAMLAND_TETRA_CIC_CHIRP_DSP_H */

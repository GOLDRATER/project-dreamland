/*
 * Project Dreamland v16.4.0 — DRP-STEM/1.0 Q16.16 Top-Down Cortical-to-Brainstem
 * Habituation Downlink Protocol Header (C11 & C++17 compatible).
 *
 * Targets:
 *   - Arduino UNO R4 WiFi (Renesas RA4M1 48 MHz Cortex-M4F)
 *   - Raspberry Pi Pico 2 (RP2350 Cortex-M33 / Hazard3)
 *
 * Wire format: 60-byte naturally aligned little-endian binary frame (<= 256 B ceiling),
 * protected by CRC-16-CCITT (poly=0x1021, init=0xFFFF) over bytes [0..57].
 * Enforces immutable safety hypervisor ceilings:
 *   - taint_level == 0 (proof-certified universal law only)
 *   - |u_max_pwm| <= 0.65 (Q16.16 <= 42598)
 *   - |omega_safe| <= 18.0 rad/s (Q16.16 <= 1179648)
 *   - watchdog_timeout_ms in [1, 100] ms
 *   - channel_mask in [1, 6] (selective habituation; forbids 0 and 0x07 global deafness)
 *   - residual_var_ratio_q16 in [1, 65535] (strictly variance-contracting < 1.0)
 *   - strictly monotonic epoch_generation > last_epoch_generation
 *
 * Zero PII. Zero secrets. Zero external tokens.
 */

#ifndef DREAMLAND_DRP_STEM_V1_H
#define DREAMLAND_DRP_STEM_V1_H

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#ifdef __cplusplus
extern "C" {
#endif

#define DRP_STEM_MAGIC_0 ((uint8_t)'D')
#define DRP_STEM_MAGIC_1 ((uint8_t)'S')
#define DRP_STEM_MAGIC_2 ((uint8_t)'T')
#define DRP_STEM_MAGIC_3 ((uint8_t)'M')

#define DRP_STEM_VERSION          ((uint8_t)1u)
#define DRP_STEM_FRAME_BYTES      ((size_t)60u)
#define DRP_STEM_CRC_OFFSET       ((size_t)58u)
#define DRP_STEM_MAX_FRAME_BYTES  ((size_t)256u)

#define DRP_STEM_Q16_SHIFT        16
#define DRP_STEM_Q16_ONE          ((int32_t)65536)
#define DRP_STEM_Q16_MIN          ((int32_t)INT32_MIN)
#define DRP_STEM_Q16_MAX          ((int32_t)INT32_MAX)

/* Immutable physical safety hypervisor ceilings (never relaxable by habituation). */
#define DRP_STEM_MAX_U_PWM_Q16    ((int32_t)42598)    /* round(0.65 * 65536) */
#define DRP_STEM_MAX_OMEGA_Q16    ((int32_t)1179648)  /* round(18.0 * 65536) */
#define DRP_STEM_MAX_WATCHDOG_MS  ((uint16_t)100u)

/* Selective channel mask bits (mask == 0x07 global deafness is strictly rejected). */
#define DRP_STEM_CH_OPT_ACOUSTIC  ((uint8_t)0x01u)
#define DRP_STEM_CH_TETRA_CURV    ((uint8_t)0x02u)
#define DRP_STEM_CH_PENDULUM_ENC  ((uint8_t)0x04u)
#define DRP_STEM_CH_ALL_MASK      ((uint8_t)0x07u)

typedef enum DrpStemStatus {
    DRP_STEM_OK                = 0,
    DRP_STEM_ERR_SIZE          = 1,
    DRP_STEM_ERR_MAGIC         = 2,
    DRP_STEM_ERR_CRC16         = 3,
    DRP_STEM_ERR_TAINT         = 4,
    DRP_STEM_ERR_STALE_EPOCH   = 5,
    DRP_STEM_ERR_HYPERVISOR    = 6,
    DRP_STEM_ERR_VAR_INFLATE   = 7,
    DRP_STEM_ERR_DEAFNESS_MASK = 8,
    DRP_STEM_ERR_BAD_PARAM     = 9
} DrpStemStatus;

#if defined(__GNUC__) || defined(__clang__)
#define DRP_STEM_PACKED __attribute__((packed))
#else
#define DRP_STEM_PACKED
#endif

typedef struct DRP_STEM_PACKED DrpStemDownlinkFrameV1 {
    uint8_t  magic[4];               /* [0..3]   "DSTM" */
    uint8_t  version;                /* [4]      1 */
    uint8_t  target_organ;           /* [5]      1..4 */
    uint16_t law_id_code;            /* [6..7]   1..115 (e.g. 106 = CONJ-AUTO-106) */
    uint32_t epoch_generation;       /* [8..11]  strictly monotonic >= 1 */
    uint8_t  taint_level;            /* [12]     must equal 0 */
    uint8_t  channel_mask;           /* [13]     selective bitmask in [1..6] */
    uint16_t watchdog_timeout_ms;    /* [14..15] [1..100] */
    int32_t  u_max_pwm_q16;          /* [16..19] [1..42598] */
    int32_t  omega_safe_q16;         /* [20..23] [1..1179648] */
    int32_t  x1_ref_q16;             /* [24..27] reference x1 (Q16.16) */
    int32_t  x2_ref_q16;             /* [28..31] reference x2 (Q16.16) */
    int32_t  beta0_q16;              /* [32..35] constant bias (Q16.16) */
    int32_t  beta1_q16;              /* [36..39] linear x1 coeff (Q16.16) */
    int32_t  beta2_q16;              /* [40..43] linear x2 coeff (Q16.16) */
    int32_t  beta12_q16;             /* [44..47] bilinear x1*x2 coeff (Q16.16) */
    int32_t  clamp_abs_q16;          /* [48..51] output magnitude clamp > 0 (Q16.16) */
    int32_t  residual_var_ratio_q16; /* [52..55] Var_after/Var_before in [1..65535] */
    uint16_t reserved_u16;           /* [56..57] 0 */
    uint16_t crc16_ccitt;            /* [58..59] CRC-16-CCITT over [0..57] */
} DrpStemDownlinkFrameV1;

#if defined(__cplusplus)
static_assert(sizeof(DrpStemDownlinkFrameV1) == 60u, "DrpStemDownlinkFrameV1 must be exactly 60 bytes");
#elif defined(__STDC_VERSION__) && (__STDC_VERSION__ >= 201112L)
_Static_assert(sizeof(DrpStemDownlinkFrameV1) == 60u, "DrpStemDownlinkFrameV1 must be exactly 60 bytes");
#endif

typedef struct DrpStemBrainstemState {
    uint8_t active;
    uint32_t last_epoch_generation;
    uint32_t rejected_frames_count;
    DrpStemDownlinkFrameV1 frame;
} DrpStemBrainstemState;

static inline void drp_stem_state_init(DrpStemBrainstemState* state) {
    if (state == NULL) {
        return;
    }
    memset(state, 0, sizeof(*state));
}

/* CRC-16-CCITT (poly=0x1021, init=0xFFFF) matching dreamland/embodied_io.py byte-for-byte. */
static inline uint16_t drp_stem_crc16_ccitt(const uint8_t* data, size_t len) {
    uint16_t crc = 0xFFFFu;
    size_t i = 0u;
    for (i = 0u; i < len; ++i) {
        uint8_t bit = 0u;
        crc ^= (uint16_t)((uint16_t)data[i] << 8u);
        for (bit = 0u; bit < 8u; ++bit) {
            if ((crc & 0x8000u) != 0u) {
                crc = (uint16_t)((crc << 1u) ^ 0x1021u);
            } else {
                crc = (uint16_t)(crc << 1u);
            }
        }
    }
    return crc;
}

static inline int32_t drp_stem_sat_i32(int64_t v) {
    if (v > (int64_t)DRP_STEM_Q16_MAX) {
        return DRP_STEM_Q16_MAX;
    }
    if (v < (int64_t)DRP_STEM_Q16_MIN) {
        return DRP_STEM_Q16_MIN;
    }
    return (int32_t)v;
}

/* Portable floor-division right-shift by 16 matching Python (a * b) >> 16 bit-for-bit. */
static inline int64_t drp_stem_floor_rshift16(int64_t prod) {
    if (prod >= 0) {
        return prod >> DRP_STEM_Q16_SHIFT;
    }
    return -(((-prod) + (int64_t)65535) >> DRP_STEM_Q16_SHIFT);
}

static inline int32_t drp_stem_mul_q16(int32_t a, int32_t b) {
    int64_t prod = (int64_t)a * (int64_t)b;
    return drp_stem_sat_i32(drp_stem_floor_rshift16(prod));
}

static inline uint16_t drp_stem_read_u16_le(const uint8_t* p) {
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8u));
}

static inline uint32_t drp_stem_read_u32_le(const uint8_t* p) {
    return ((uint32_t)p[0])
         | ((uint32_t)p[1] << 8u)
         | ((uint32_t)p[2] << 16u)
         | ((uint32_t)p[3] << 24u);
}

static inline int32_t drp_stem_read_i32_le(const uint8_t* p) {
    return (int32_t)drp_stem_read_u32_le(p);
}

/* Validate binary DRP-STEM/1.0 frame and install into brainstem state iff all safety gates pass. */
static inline DrpStemStatus drp_stem_validate_and_apply(
    const uint8_t* raw,
    size_t len,
    DrpStemBrainstemState* state
) {
    DrpStemDownlinkFrameV1 cand;
    uint16_t computed_crc = 0u;

    if (raw == NULL || state == NULL) {
        return DRP_STEM_ERR_BAD_PARAM;
    }
    if (len != DRP_STEM_FRAME_BYTES || len > DRP_STEM_MAX_FRAME_BYTES) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_SIZE;
    }

    cand.magic[0] = raw[0];
    cand.magic[1] = raw[1];
    cand.magic[2] = raw[2];
    cand.magic[3] = raw[3];
    cand.version = raw[4];
    cand.target_organ = raw[5];
    cand.law_id_code = drp_stem_read_u16_le(raw + 6u);
    cand.epoch_generation = drp_stem_read_u32_le(raw + 8u);
    cand.taint_level = raw[12];
    cand.channel_mask = raw[13];
    cand.watchdog_timeout_ms = drp_stem_read_u16_le(raw + 14u);
    cand.u_max_pwm_q16 = drp_stem_read_i32_le(raw + 16u);
    cand.omega_safe_q16 = drp_stem_read_i32_le(raw + 20u);
    cand.x1_ref_q16 = drp_stem_read_i32_le(raw + 24u);
    cand.x2_ref_q16 = drp_stem_read_i32_le(raw + 28u);
    cand.beta0_q16 = drp_stem_read_i32_le(raw + 32u);
    cand.beta1_q16 = drp_stem_read_i32_le(raw + 36u);
    cand.beta2_q16 = drp_stem_read_i32_le(raw + 40u);
    cand.beta12_q16 = drp_stem_read_i32_le(raw + 44u);
    cand.clamp_abs_q16 = drp_stem_read_i32_le(raw + 48u);
    cand.residual_var_ratio_q16 = drp_stem_read_i32_le(raw + 52u);
    cand.reserved_u16 = drp_stem_read_u16_le(raw + 56u);
    cand.crc16_ccitt = drp_stem_read_u16_le(raw + 58u);

    if (cand.magic[0] != DRP_STEM_MAGIC_0
        || cand.magic[1] != DRP_STEM_MAGIC_1
        || cand.magic[2] != DRP_STEM_MAGIC_2
        || cand.magic[3] != DRP_STEM_MAGIC_3
        || cand.version != DRP_STEM_VERSION) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_MAGIC;
    }

    computed_crc = drp_stem_crc16_ccitt(raw, DRP_STEM_CRC_OFFSET);
    if (computed_crc != cand.crc16_ccitt) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_CRC16;
    }

    if (cand.taint_level != 0u) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_TAINT;
    }

    if (cand.epoch_generation == 0u || cand.epoch_generation <= state->last_epoch_generation) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_STALE_EPOCH;
    }

    if (cand.u_max_pwm_q16 <= 0
        || cand.u_max_pwm_q16 > DRP_STEM_MAX_U_PWM_Q16
        || cand.omega_safe_q16 <= 0
        || cand.omega_safe_q16 > DRP_STEM_MAX_OMEGA_Q16
        || cand.watchdog_timeout_ms == 0u
        || cand.watchdog_timeout_ms > DRP_STEM_MAX_WATCHDOG_MS) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_HYPERVISOR;
    }

    if (cand.channel_mask == 0u
        || (cand.channel_mask & (uint8_t)(~DRP_STEM_CH_ALL_MASK)) != 0u
        || cand.channel_mask == DRP_STEM_CH_ALL_MASK) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_DEAFNESS_MASK;
    }

    if (cand.residual_var_ratio_q16 <= 0 || cand.residual_var_ratio_q16 >= DRP_STEM_Q16_ONE) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_VAR_INFLATE;
    }

    if (cand.clamp_abs_q16 <= 0 || cand.target_organ == 0u || cand.target_organ > 4u || cand.law_id_code == 0u) {
        state->rejected_frames_count += 1u;
        return DRP_STEM_ERR_BAD_PARAM;
    }

    state->frame = cand;
    state->last_epoch_generation = cand.epoch_generation;
    state->active = 1u;
    return DRP_STEM_OK;
}

/* Evaluate Q16.16 bilinear forward habituation prediction for a selected residual channel. */
static inline int32_t drp_stem_predict_q16(
    const DrpStemBrainstemState* state,
    uint8_t channel_bit,
    int32_t x1_q16,
    int32_t x2_q16
) {
    int32_t dx1 = 0;
    int32_t dx2 = 0;
    int32_t dx12 = 0;
    int64_t acc = 0;
    int32_t clamp_lim = 0;

    if (state == NULL || state->active == 0u) {
        return 0;
    }
    if ((state->frame.channel_mask & channel_bit) == 0u) {
        return 0;
    }

    dx1 = drp_stem_sat_i32((int64_t)x1_q16 - (int64_t)state->frame.x1_ref_q16);
    dx2 = drp_stem_sat_i32((int64_t)x2_q16 - (int64_t)state->frame.x2_ref_q16);
    dx12 = drp_stem_mul_q16(dx1, dx2);

    acc = (int64_t)state->frame.beta0_q16
        + (int64_t)drp_stem_mul_q16(state->frame.beta1_q16, dx1)
        + (int64_t)drp_stem_mul_q16(state->frame.beta2_q16, dx2)
        + (int64_t)drp_stem_mul_q16(state->frame.beta12_q16, dx12);

    clamp_lim = state->frame.clamp_abs_q16;
    if (acc > (int64_t)clamp_lim) {
        return clamp_lim;
    }
    if (acc < -(int64_t)clamp_lim) {
        return -clamp_lim;
    }
    return drp_stem_sat_i32(acc);
}

#ifdef __cplusplus
}
#endif

#endif /* DREAMLAND_DRP_STEM_V1_H */

# Project Dreamland v16.4.0 — `DRP-STEM/1.0` `Q16.16` MCU Habituation Downlink Specification

- **C11/C++17 Firmware Header:** `firmware/include/drp_stem_v1.h`
- **Binary Frame Size:** `60 bytes` (`<= 256 B` ceiling), `CRC-16-CCITT` (`poly=0x1021`, `init=0xFFFF`) over bytes `[0..57]`
- **Compact Wire JSON Frame:** `115 bytes` (`<= 256 B` ceiling)
- **Targets:** Arduino UNO R4 WiFi (`RA4M1` Cortex-M4F) & Raspberry Pi Pico 2 (`RP2350`)
- **Zero `eval()` Guarantee:** Fixed bilinear `Q16.16` accumulator only (`beta0 + beta1*dx1 + beta2*dx2 + beta12*dx1*dx2`, clamped to `[-clamp_abs, +clamp_abs]`).

## 1. 60-Byte Naturally Aligned Binary Frame Layout (`DrpStemDownlinkFrameV1`)

| Offset | Size | C Type | Field | Canonical `CONJ-AUTO-106` Value | Safety Constraint |
| ---: | ---: | :--- | :--- | ---: | :--- |
| `0` | `4` | `uint8_t[4]` | `magic` | `"DSTM"` | Exact ASCII magic |
| `4` | `1` | `uint8_t` | `version` | `1` | Must equal `1` |
| `5` | `1` | `uint8_t` | `target_organ` | `2` (`HW-02D`) | `1..4` |
| `6` | `2` | `uint16_t` | `law_id_code` | `106` | `1..115` |
| `8` | `4` | `uint32_t` | `epoch_generation` | `1` | Strictly `> last_epoch_generation` |
| `12` | `1` | `uint8_t` | `taint_level` | `0` | Must equal `0` (`TaintLevel.TRUSTED_USER`) |
| `13` | `1` | `uint8_t` | `channel_mask` | `0x01` | `1..6` (`0` and `0x07` global deafness rejected) |
| `14` | `2` | `uint16_t` | `watchdog_timeout_ms` | `50` | `1..100 ms` immutable ceiling |
| `16` | `4` | `int32_t` | `u_max_pwm_q16` | `42598` | `1..42598` (`<= 0.65`) |
| `20` | `4` | `int32_t` | `omega_safe_q16` | `1179648` | `1..1179648` (`<= 18.0 rad/s`) |
| `24` | `4` | `int32_t` | `x1_ref_q16` | `1310720` | `Q16.16` (`20.0 C`) |
| `28` | `4` | `int32_t` | `x2_ref_q16` | `0` | `Q16.16` (`0.0 m`) |
| `32` | `4` | `int32_t` | `beta0_q16` | `0` | `Q16.16` constant bias |
| `36` | `4` | `int32_t` | `beta1_q16` | `0` | `Q16.16` linear `dx1` coeff |
| `40` | `4` | `int32_t` | `beta2_q16` | `0` | `Q16.16` linear `dx2` coeff |
| `44` | `4` | `int32_t` | `beta12_q16` | `-112` | `Q16.16` bilinear `-1/586.30` |
| `48` | `4` | `int32_t` | `clamp_abs_q16` | `16384` | `> 0` (`0.25 m`) |
| `52` | `4` | `int32_t` | `residual_var_ratio_q16` | `328` | `1..65535` (strictly `< 1.0`) |
| `56` | `2` | `uint16_t` | `reserved_u16` | `0` | Reserved zero |
| `58` | `2` | `uint16_t` | `crc16_ccitt` | `0x951B` | `CRC-16-CCITT` over `[0..57]` |

## 2. Canonical Sample Vector

- **Binary Hex (`60 B`):** `4453544d01026a00010000000001320066a6000000001200000014000000000000000000000000000000000090ffffff004000004801000000001b95`
- **Wire JSON (`115 B`):** `DRP-STEM/1.0|0FA8|{"e":1,"l":106,"m":1,"o":2,"q":[42598,1179648,1310720,0,0,0,0,-112,16384,328],"t":0,"v":1,"w":50}`

# Saturday Multi-CCT (5000K / 4000K / 3000K) & Trio Dock Active Experiment Card (`v25.0.0`, `PLAN-113`)

> **Epistemic Guard:** `CONJ-AUTO-116` remains strictly **`RESERVED_UNMINTED`** until physical-photon-attested XREAL `#MG62781` captures are verified in `WO-DRM-052`. Synthetic prechecks never mint `CONJ-AUTO-116`.

## 1. Pre-Capture Bench Precheck (`0` PWM Banding, `[15, 230] DN`, `0% >= 240 DN` Glare)

Run before capturing physical frames:

```bash
.venv/bin/python scripts/precheck_multicct_led_cohort.py --self-check --json
.venv/bin/python scripts/precheck_multicct_led_cohort.py --cohort-dir /path/to/cohort_npy --json
```

Pass thresholds:
- **LED PWM Rolling-Shutter Banding:** row-profile FFT `banding_peak_ratio < 0.08` (use DC constant-current or high-frequency `> 20 kHz` LED drivers).
- **Active Histogram Dynamic Range:** `p5 >= 15 DN`, `p95 <= 230 DN` across all three CCT strata (`5000K`, `4000K`, `3000K`).
- **Specular Glare Lock:** `glare_pixel_fraction == 0.0` (`0` saturated pixels `>= 240 DN`).
- **3-Pose `SE(3)` Cellular Sheaf `H^1` Loop Closure:** `>= 3` poses (`0 deg`, `+18 deg`, `-18 deg`), `h1_obstruction_norm < 0.05` (GUM threshold).

## 2. Multi-CCT Radiometry & Active Causal Intervention Schedule (`u*`, `J(u*) > 1`)

Synthesized by `ActiveCausalScientist` (`src/dreamland/active_causal_scientist.py`, `CONJ-AUTO-154..155`) under PMEL safety bounds (`|u_torque| <= 0.65 N*m`, `Z in [700, 950] mm`, `glare < 240 DN`):

| Stop | CCT (`K`) | Range `Z` (`mm`) | Pendulum Torque `u` (`N*m`) | Pose Yaw (`deg`) | Purpose |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | `5000` | `700` | `0.00` | `0` | Daylight-LED baseline & unrectified reference |
| 2 | `4000` | `825` | `0.45` | `+18` | Neutral-LED oblique tilt & `SE(3)` edge `0->1` |
| 3 | `3000` | `950` | `0.60` | `-18` | **`u*` Optimal Active Tie-Breaker (`J(u*) > 1`)** |
| 4 (Holdout) | `4000` | `1350` | `0.00` | `0` | Blind OOF vergence cross-ratio verification |
| 5 (Holdout) | `3000` | `1796` | `0.00` | `0` | Long-range projective cross-ratio holdout |

## 3. Target Physical Invariants for `WO-DRM-052`

1. **von Kries Projective Albedo Cross-Ratio (`CONJ-AUTO-154`):** `(I_AR * I_BB) / (I_AB * I_BR)` invariant across `5000K / 4000K / 3000K` LED strata and shading geometry `g_p`.
2. **Quantized `2x2` Binning Fisher Loss (`CONJ-AUTO-153`):** `Delta_I_4to1 >= 0` across dyadic sensor binning levels, vanishing iff likelihood-ratio sufficiency holds.
3. **`se(3)*` Heavy-Top Helicity (`CONJ-AUTO-152`):** `L . Gamma` conserved while naive free-Euler `||L||^2` is refuted under gravity/magnetic torque `Gamma x r`.
4. **Zero PII / Zero Raw Identifiers:** Strip EXIF/MP4 GPS & serial headers in-memory (`TaintLevel = 3`) prior to SHA-256 + `iroh_blake3_256` hashing via `scripts/ingest_xreal_dropzone.sh`.

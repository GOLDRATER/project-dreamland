# Cloud L4 Real-Clip PIN-01 & 5-Rule Statutory ADA/IBC CEGIS Architecture (`v19.1.0`, `PLAN-96`)

- **Local Pre-Upload PII Scrubber (`scripts/stage_xreal_batch_to_gcs.py`):** Strips ISOBMFF/MP4 `udta`/`meta`/`©xyz`/`free`/`uuid` GPS/serial/owner atoms and JPEG `APP1` EXIF GPS segments in memory BEFORE computing SHA-256 + `iroh_blake3_256` and uploading scrubbed `TaintLevel = 3` objects to `gs://<dreamland-bucket>/dreamland/xreal_dropzone/<batch_id>/`.
- **Zero-Synthetic-Fallback PIN-01 Real-Clip W4 Pipeline (`src/dreamland/l4_gpu_runner.py`):** Runs batched FP32-highest (`jax_default_matmul_precision='highest'`, TF32 banned) 2D-FFT / parabolic-ZNCC stereo matching, `float64` multi-tilt Zhang `f_px` conditioning, handheld co-moving homography rectification, `PhysicalPhotonProvenanceGate`, and blind 50/50 OOF ISO GUM `U_95` evaluation. `CONJ-AUTO-116` remains strictly `RESERVED_UNMINTED` until real physical clips pass all 7 Z3 gates.
- **Z3 Statutory Gate & Mutants:** `9/9` traps (`z3_python_parity_100pct=True`), `8/8` mutants (`ratio=1.0`).

## Five Canonical ADA/IBC Rules (`J * Sigma * J^T`, ASME B89.7.3.1 `w = 1.0`)

| Rule ID | Citation | Margin (mm) | `u_c` Corr (mm) | `u_c` Diag (mm) | `U_95` (mm) | `P(flip)` | Decision | CEGIS `(Z*, b*, K*)` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| `ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12` | 2010 ADA Standards 405.2 / IBC 1012.2 | 40.000 | 31.352 | 25.185 | 61.449 | 0.10101 | `GUARDBAND_INDETERMINATE_RESCAN` | `Z=1800.0, b=50.0, K=16, zhang=True` |
| `ADA_405_3_RAMP_CROSS_SLOPE_1_TO_48` | 2010 ADA Standards 405.3 / IBC 1012.3 | 240.000 | 27.936 | 22.522 | 54.754 | 0.00000 | `COMPLIANT_PASS` | `n/a` |
| `ADA_404_2_3_DOOR_CLEAR_WIDTH_32IN` | 2010 ADA Standards 404.2.3 / IBC 1010.1.1 | 32.200 | 12.298 | 12.279 | 24.103 | 0.00442 | `COMPLIANT_PASS` | `n/a` |
| `ADA_403_5_1_ACCESSIBLE_ROUTE_WIDTH_36IN` | 2010 ADA Standards 403.5.1 / IBC 1104 | 30.600 | 13.769 | 13.743 | 26.988 | 0.01313 | `COMPLIANT_PASS` | `n/a` |
| `ADA_303_2_VERTICAL_THRESHOLD_CHANGE_0P25IN` | 2010 ADA Standards 303.2 | -2.850 | 0.727 | 0.726 | 1.424 | 0.00004 | `NONCOMPLIANT_FAIL` | `n/a` |

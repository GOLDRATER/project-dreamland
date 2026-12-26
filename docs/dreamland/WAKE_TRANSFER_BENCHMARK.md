# Project Dreamland v4.1 — `PLAN-40` Closed-Loop Wake Transfer Benchmark

- **Plan Fulfilled:** `PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK`
- **Unseen Out-of-Sample Episodes:** `8`
- **Volume II Scars Indexed:** `57` (`17` coordinate witnesses extracted)
- **Final Chained Episode Capsule SHA-256:** `6df36fdc8a7d3faf`

## 1. Paired Control Summary

| Metric | `StatelessAmnesiacSolver` | `HippocampusCoupledSolver` | Delta / Ratio |
| :--- | ---: | ---: | ---: |
| **Repeat-Scar / Trap Rate** | `0.8750` (7/8) | **`0.0000`** (0 hits) | Avoidance **`1.0000`** |
| **First-Attempt Pass Rate** | `0.1250` | **`1.0000`** | `+0.8750` |
| **Total Verification Trials** | `22` | **`8`** | **`2.75x`** speedup |
| **Pre-Speech Scar Vetoes** | `0` | **`20`** | `20` trials saved |
| **Final Alpha-Wealth** | `0.080165` | **`0.140000`** | **`+0.059835`** |

## 2. Per-Episode Breakdown

| Episode | Amn. Trials | Amn. Scars | Hip. Trials | Hip. Scars | Vetoes | Selected Law |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `EP-01_UNSEEN_SHIFTED_6X6_HANKEL` | `4` | `3` | `1` | `0` | `3` | `G5_accum_gen4(n + 4)` |
| `EP-02_UNSEEN_TRIVARIATE_TOWER_SHIFT2` | `4` | `3` | `1` | `0` | `3` | `1 if (d == m - 1) else U_simplex(d, n + m - 1)` |
| `EP-03_UNSEEN_3STEP_SYMPLECTIC_INVARIANT` | `1` | `0` | `1` | `0` | `2` | `DYN_hamiltonian(q, p)` |
| `EP-04_UNSEEN_2STEP_LIOUVILLE_AREA` | `3` | `2` | `1` | `0` | `2` | `q1 * p2 - p1 * q2` |
| `EP-05_UNSEEN_CASORATI_GEN5_SHIFT2` | `2` | `1` | `1` | `0` | `3` | `G5_h2_accum(n + 2)` |
| `EP-06_UNSEEN_1STEP_SILICON_PHASE_HORIZON` | `4` | `3` | `1` | `0` | `3` | `1 if ((C_branch_cliff(DYN_hamiltonian(q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(DYN_q_next(q, p))) == 1)) else 0` |
| `EP-07_UNSEEN_SHIFTED_TRICHANNEL_SILICON_MEET` | `2` | `1` | `1` | `0` | `2` | `1 if (n <= 2) else 0` |
| `EP-08_UNSEEN_LIVE_VIBRATION_STREAM_GATE` | `2` | `1` | `1` | `0` | `2` | `ISO_vib_cliff(C_vib_scaling_ns(n))` |

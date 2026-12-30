# Epistemic Hippocampus — Wake Intuition Brief (`v4.0`)

- **Query:** `PLAN-93 v18.4.1 exact-pinned requirements lockfile osv-scanner v2.2.2 green GitHub Actions CI`
- **Journal Merkle Head:** `8298f3a4b1436870`
- **Capsule SHA-256:** `f1ca2805bdf29eda` (prev `d01ad2961f20`)
- **Elapsed Silence Since Calibration:** `0.00` hr
- **SVD Null-Space Core:** `d_in=512`, `813` writes → rank `64` (`-92.9%`, energy `100.0000%`, `core_drift=1.41e-14`, `leak=2.56e-16`)

## 1. Taste-Weighted Structural Analogies

| Theorem | Wake Score | Taste `T(phi)` | `Delta_r_SVD` | Expression |
| :--- | ---: | ---: | ---: | :--- |
| **`CONJ-AUTO-113`** | `0.8663` | `0.8635` | `3.5117` | `DYN_hil_coulomb_visc_num(tau_c, b_visc, omega, r_sh, r_lead, v_gnd) / r_sh == tau_c + (b_visc * omega)` |
| **`CONJ-AUTO-109`** | `0.8532` | `0.8550` | `3.5117` | `DD_bidir_diff(b0, omega, dt) * SO3_cayley_den(wx, wy, wz) == 2 * omega * dt * SO3_cayley_den(wx, wy, wz)` |
| **`CONJ-AUTO-99`** | `0.8495` | `0.8026` | `2.8508` | `DYN_rotary_energy(q1,w1,J,k) == DYN_rotary_energy(q0,w0,J,k) + 2*u*(q1-q0)` |
| **`CONJ-AUTO-117`** | `0.8276` | `0.8494` | `3.5117` | `DYN_noc_v_step_num(alpha_p, n, k0) / DYN_noc_v_full_den(n, k0) == alpha_p / (DYN_noc_v_d1(n, k0) * DYN_noc_v_d2(n, k0))` |
| **`CONJ-AUTO-95`** | `0.8173` | `0.7950` | `2.8505` | `DYN_rotary_energy(q1, w1, J, k) == DYN_rotary_energy(q0, w0, J, k) + 2 * u * (q1 - q0)` |

## 2. Applicable Callable Meta-Operators

- **`MOP_80_DC_MACRO_60F35F`** (`gen=28`, res=`0.9036`): `DC_macro_60f35f(_v0, _v1)`
- **`MOP_78_DC_MACRO_828631`** (`gen=27`, res=`0.8971`): `DC_macro_828631(_v0)`
- **`MOP_68_DC_MACRO_5CCF7F`** (`gen=23`, res=`0.8567`): `DC_macro_5ccf7f(_v0, _v1, _v2)`
- **`MOP_67_DC_MACRO_407B45`** (`gen=22`, res=`0.8549`): `DC_macro_407b45(_v0, _v1, _v2, _v3)`
- **`MOP_65_DC_MACRO_265F71`** (`gen=22`, res=`0.8282`): `DC_macro_265f71(_v0, _v1, _v2, _v3)`

## 3. Volume II Scar-Tissue Traps to Avoid Before Speaking

- **`JRN-0004`** (sim=`0.9598`): Euler's Forty-Step Prime Illusion — witness `n=40`
- **`TASTE_PRUNE_EP2_FIXED_D2_SLICE`** (sim=`0.9321`): Ep 2 Taste-Pruned — TASTE_PRUNE_EP2_FIXED_D2_SLICE — witness `FIXED_SLICE_OF_HIGHER_VARIATE_LAW`
- **`SCAR-FPGA-CDC-LATCH-WRAPAROUND-V183`** (sim=`0.9019`): SCAR-FPGA-CDC-LATCH-WRAPAROUND-V183 — Hardware Safety & Formal RTL Guards — witness `unwrapped 24-bit cnt wraps to 0 at 2^24; 32-bit sum overflows; direct async CDC blocked; TaintLevel=3 rejected`
- **`RES-V163-INTEGER-PIXEL-GUARDBAND-AND-MICROBURST-CALIBRATION`** (sim=`0.8562`): RES-V163-INTEGER-PIXEL-GUARDBAND-AND-MICROBURST-CALIBRATION — Integer-Pixel Stereo Guardband Abstention (Z=1.8m 31.5mm / P(flip)=0.1602) & Fast-Tier Microburst/Sidecar Caching — witness `At Z=1.8m (b=50`
- **`RES-V165-UNFLOORED-HAAR-QUANTIZATION-AND-CLS-6TRAP-AUDIT`** (sim=`0.8360`): RES-V165-UNFLOORED-HAAR-QUANTIZATION-AND-CLS-6TRAP-AUDIT — Unfloored 1/sqrt(N) Multi-Scale Quantization False-Wakes & 7-Trap Fractal CLS Safety Gate Defenses — witness `Across 20480 ticks (17.07h) of stationary sub-floor quantizati`

## 4. Chronos Proper-Time Belief-Decay Uncertainty Intervals

| Belief | `nu` (/hr) | `sigma^2(t_wake)` | `95% CI +-` | Recalibrate? |
| :--- | ---: | ---: | ---: | :---: |
| `BEL-01_DEDUCTIVE_THEOREMS` | `0.000` | `0.0001` | `0.0196` | `False` |
| `BEL-02_SILICON_CLIFF_CALIBRATION` | `0.008` | `0.0075` | `0.1697` | `False` |
| `BEL-03_VOLATILE_HOST_TIMING` | `0.350` | `0.0109` | `0.2046` | `False` |

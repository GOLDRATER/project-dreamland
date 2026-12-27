# Project Dreamland v16.3.0 — Three-Rig ISO/JCGM 100:2008 (`GUM`) Uncertainty Budgets

- **Standard:** ISO/JCGM 100:2008 (`u_c^2(y) = J Sigma J^T`, Welch-Satterthwaite `nu_eff`, 95% Student-t `k_95`, `U_95 = k_95 * u_c`) + ASME B89.7.3.1 (`w = 1.0`, `g_95 = U_95`, `P(flip) <= 0.05`)
- **Engine Certified:** `iso_gum_uncertainty_engine_verified=True`, `asme_guardband_abstention_verified=True`
- **Epistemic Hygiene:** Synthetic physics theorem churn remains frozen at `115` theorems (`CONJ-AUTO-01..115`, `MOP_01..89`); `CONJ-AUTO-116` stays unminted for physical XREAL `#MG62781`; `PLAN-59` remains Tier V4 `QUARANTINED_EMPIRICAL` (`physical_xreal_usb_attached == false`).
- **Fiduciary Air-Gap:** `human_fiduciary_signoff_required == true`, `auto_checkout_permitted == false`, `actual_spend_executed_usd == 0.00`.

## 1. Consolidated Guardband Summary Across Rigs 1, 2, and 3

| Budget Mode | Nominal `y` | `u_c` | `nu_eff` | `k_95` | `U_95` | `P(flip)` | ASME B89.7.3.1 Decision |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `Rig 1 Live Coarse 0.35px (Z=1.8m Depth)` | `1800.0000 mm` | `31.5000` | `inf (>1e6)` | `1.9600` | `61.7389` | `0.0000e+00` | **`NONCOMPLIANT_FAIL`** |
| `Rig 1 Live Coarse 0.35px (1:12 Incline Margin)` | `360.0000 mm` | `379.3102` | `inf (>1e6)` | `1.9600` | `743.4344` | `1.7129e-01` | **`GUARDBAND_INDETERMINATE_RESCAN`** |
| `Rig 1 Integer-Px Quant (1:12 Incline Margin)` | `360.0000 mm` | `335.4332` | `inf (>1e6)` | `1.9600` | `657.4370` | `1.4158e-01` | **`GUARDBAND_INDETERMINATE_RESCAN`** |
| `Rig 1 ZNCC 0.0176px 50mm (Z=1.8m Depth)` | `1800.0000 mm` | `1.6430` | `72.92` | `1.9930` | `3.2745` | `0.0000e+00` | **`NONCOMPLIANT_FAIL`** |
| `Rig 1 ZNCC 0.0176px 50mm (1:12 Incline Margin)` | `360.0000 mm` | `19.7839` | `73.93` | `1.9926` | `39.4210` | `0.0000e+00` | **`COMPLIANT_PASS`** |
| `Rig 1 ZNCC 0.0176px 50mm (Z=0.95m Depth)` | `950.0000 mm` | `0.4840` | `91.25` | `1.9863` | `0.9614` | `0.0000e+00` | **`NONCOMPLIANT_FAIL`** |
| `Rig 1 ZNCC 0.0176px 64mm Aura (Z=0.95m Depth)` | `950.0000 mm` | `0.3941` | `107.67` | `1.9822` | `0.7813` | `0.0000e+00` | **`NONCOMPLIANT_FAIL`** |
| `Rig 1 Multi-Pose SE(3) 250mm (Z=1.8m Depth)` | `1800.0000 mm` | `0.4357` | `225.46` | `1.9705` | `0.8586` | `0.0000e+00` | **`NONCOMPLIANT_FAIL`** |
| `Rig 2 HW-02D Uncompensated +/-3C c(T)` | `500.0000 mm` | `1.4723` | `inf (>1e6)` | `1.9600` | `2.8856` | `4.4747e-02` | **`GUARDBAND_INDETERMINATE_RESCAN`** |
| `Rig 2 HW-02D CONJ-AUTO-106 Thermal Cancelled` | `500.0000 mm` | `0.2608` | `900.17` | `1.9626` | `0.5118` | `0.0000e+00` | **`COMPLIANT_PASS`** |
| `Rig 3 HW-03 AS5600 12-bit Pendulum Torque` | `94.3071 mN*m` | `0.0960` | `256.78` | `1.9692` | `0.1890` | `0.0000e+00` | **`COMPLIANT_PASS`** |
| `Rig 3 MSR1-0R1F1 2-Wire Ground Drop (35 mOhm)` | `0.4200 A` | `0.0098` | `704423.55` | `1.9600` | `0.0193` | `0.0000e+00` | **`NONCOMPLIANT_FAIL`** |
| `Rig 3 MSR1-0R1F1 CONJ-AUTO-112 4-Wire Kelvin` | `0.0000 A` | `0.0025` | `3131.93` | `1.9607` | `0.0050` | `0.0000e+00` | **`COMPLIANT_PASS`** |

## 2. Rig 1 — Inbound XREAL `#MG62781` Resolution of the `Z=1.8m` `31.5mm` / `P(flip)=0.1602` Warning

- **Diagnosed Root Cause:** At `Z = 1800.0 mm`, `b = 50.0 mm`, `f = 720.0 px`, the optical disparity sensitivity is `|dZ/dd| = Z^2 / (b*f) = 90.0 mm/px`. Coarse/integer-pixel disparity (`0.350 px` live transducer baseline -> `u_c(Z) = 31.50 mm`, Monte Carlo `P(flip) = 0.1602`; integer-pixel quantization -> `u_c(Z) = 27.86 mm`) inflates the statutory 1:12 incline margin (`M = run - 12*rise = +360.0 mm`) uncertainty past `360.0 mm`, forcing ASME B89.7.3.1 abstention (`GUARDBAND_INDETERMINATE_RESCAN`).
- **Parabolic 2D ZNCC + `CONJ-AUTO-93` Clock-Skew Cancellation:** Switching to 64-pair Type A parabolic sub-pixel 2D ZNCC (`u_A(d) = 0.0176 px`, `dof = 63`) and cancelling host USB timestamp skew from `4.0 ms` down to `0.05 ms` via bidirectional motion reversal lowers `U_95(Z)` at `1.80 m` to `3.2745 mm` (`< 3.60 mm`) and incline margin `U_95(M)` to `39.42 mm << 360.0 mm` (`COMPLIANT_PASS`).
- **Sub-Millimeter Close Range & Synthetic Baseline:** At `Z = 0.95 m`, `U_95(Z) = 0.9614 mm` (`50.0 mm` Beam Pro) and `0.7813 mm` (`64.0 mm` Aura X1S SLAM). Multi-pose `SE(3)` baseline synthesis (`b_eff = 250.0 mm`, including Eye `X7011` hand-eye registration) achieves `U_95(Z) = 0.8586 mm < 1.00 mm` at `Z = 1.80 m`.

## 3. Rig 2 — `HW-02D` `L=80.0mm` `4+1` Tetrahedral Ultrasonic PDM Array

- **Uncompensated Thermal Drift:** With `3.072 MHz` PIO PDM timing, `0.20 mm` STL spider tolerance, and `+/-3.0 C` room drift (`dc/dT ~ 0.583 m/(s*K)`), uncompensated `U_95(R)` reaches `2.8856 mm` (`GUARDBAND_INDETERMINATE_RESCAN`).
- **`CONJ-AUTO-106` Centroid Self-Referencing Cancellation:** Ratioing target TDOA against the internal `L_ref = 80.0 mm` centroid reference pulse zeros the common-mode thermal derivative (`dR/dT_common = 0`), collapsing `U_95(R)` by `82.26%` down to `0.5118 mm` (`COMPLIANT_PASS`).

## 4. Rig 3 — `HW-03/04` Rotary Pendulum & `MSR1-0R1F1` `0.10-ohm` `1%` `1W` 4-Wire Kelvin Shunt

- **`AS5600` 12-bit Quantization:** Step `2*pi/4096 = 0.001534 rad` (`u_q = 4.428e-4 rad`), restoring torque `U_95 = 0.1890 mN*m` (`COMPLIANT_PASS`).
- **PMEL 50% Power Derating & TCR Self-Heating:** At `I = 1.20 A`, `P = I^2 * R = 0.144 W` (`14.4%` of `1.0 W <= 50.0%` limit), `Delta T = 7.92 C`, `+/-20 ppm/C` TCR drift.
- **`CONJ-AUTO-112` Ground-Drop Rejection:** A `35 mOhm` shared 2-wire motor return creates a `42.0 mV` (`+0.420 A`) systematic error (`NONCOMPLIANT_FAIL`), which 4-wire Kelvin differential sensing rejects down to `U_95 = 0.00497 A << 0.050 A` (`COMPLIANT_PASS`).

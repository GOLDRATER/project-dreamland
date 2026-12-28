# Project Dreamland v16.5.0 — Fractal CLS Memory Pyramid (M0..M3) & Renormalization Sleep

- **Work Order / Plan:** `WO-DRM-019` / `PLAN-79` (`synthetic_physics_churn_frozen=True`, `115` theorems frozen, `MOP_01..89`, `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`, `0.00 USD` executed & idle spend)
- **M0 -> M1 Inline Eviction Cascade:** `L = 12` dyadic Haar scales (`2.0s .. 4096.0s`, `<= 32` buckets/scale/channel = `36.41h` span, `56040 B < 262,144 B` RAM, `0` background threads, `0` zero-padded buckets)
- **Orthonormal Haar Parseval Conservation:** `max_parseval_rel_err = 1.27e-15 < 1e-12`, `max_recon_abs_err = 2.00e-15 < 1e-12`
- **Scale-Breaking ISO GUM Floor & Slow Drift:** slow `4h` creep (`max_single_tick_snr = 0.3182 sigma < 0.35`, `M0` wakes `= 0`, `M1` wakes at `ell = 7`); `20480` ticks (`17.07h`) sub-floor bias (`0.75 * u_sys_floor`): GUM-floored wakes `= 0` (`100.00%` M2 write suppression) vs unfloored naive false wake at step `1408`
- **Scar-Pinned M3 RG Sleep:** `pinned_scars = 8`, `min_scar_cosine_retention = 1.000000000 >= 0.999999`, `core_subspace_leakage_fro = 1.83e-16 < 1e-12`, `rank_compression_ratio = 0.9375 >= 0.50` (`64 -> 4`)
- **Multi-Scale Q16.16 Habituation:** `12/12` scales verified (`linearity_diff = 6.94e-18`), `12h` mastered diurnal thermal tide wakes `= 0` (`0.00 USD`), orthogonal slow mechanical creep wake `= True` (`ell = 3`)
- **Z3 Fractal CLS Safety Gate:** `7/7` sabotage traps blocked (`z3_python_parity_100pct = True`)

## 1. Four-Tier Complementary Learning System (M0..M3) Architecture

| Tier | Subsystem | Horizon | Taint / Trust | Bounded Memory & Spend |
| :--- | :--- | :--- | :--- | :--- |
| **M0** | `EvictionLinkedCausalRingBuffer` | `0.0s .. 30.0s` | `TaintLevel = 3` (`sensory.raw.dreamstem.*`) | `< 8 MiB` RAM, inline eviction hook, `$0.00` |
| **M1** | `FractalHaarCascade` + Chronos OU (`BEL-03`) | `2.0s .. 36.41h` (`L = 12` dyadic scales) | `TaintLevel = 3` (`sensory.raw.fractal_m1.*`) | `< 256 KiB` RAM (`<= 32` buckets/scale), `0` threads, `$0.00` |
| **M2** | `MultiScaleFractalVilleGate` + `EpisodicTransitionBuffer` | Surprise-gated transitions + Vol II scars | `TaintLevel = 3` capsules + immutable scars | `>= 99%` stationary write suppression, `$0.00` idle |
| **M3** | `RenormalizationSleepConsolidator` + `DRP-STEM/1.0` `Q16.16` | Permanent semantic `Im(P_perp)` + brainstem | `TaintLevel = 0` certified laws & pinned scars | `core_leakage < 1e-12`, `scar_cos >= 0.999999`, `>= 50%` RG compression |

## 2. Scale-Breaking ISO/JCGM 100:2008 GUM Variance & Convex Ville Gate

Every closed Haar bucket at dyadic scale `ell` with observed sample count `N_ell` combines Type-A random variance and Type-B systematic/quantization floor separately:

```text
u_c^(ell) = sqrt(u_rand^2 / N_ell + u_sys_floor^2) >= u_sys_floor > 0
V_t^fractal = sum_{ell=0}^{11} q_ell * V_tilde_t^(ell),   sum q_ell = 1.0,   V_0^fractal = 1.0
```

## 3. Z3 Fractal CLS Safety Gate Sabotage Matrix

| Trap ID | Description | Z3 Status | Parity | Caught |
| :--- | :--- | :---: | :---: | :---: |
| `TRAP_1_TAINT3_TO_M3_BYPASS` | Reject untrusted TaintLevel=3 write into M3 semantic/procedural memory | `UNSAT` | `True` | `True` |
| `TRAP_2_UNFLOORED_GUM_QUANTIZATION_DECAY` | Reject unfloored 1/sqrt(N) variance collapsing below Type-B quantization floor | `UNSAT` | `True` | `True` |
| `TRAP_3_VOL2_SCAR_DECIMATION` | Reject RG sleep consolidation that degrades Volume II scar cosine below 0.999999 | `UNSAT` | `True` | `True` |
| `TRAP_4_NON_UNIT_VILLE_SCALE_PRIOR` | Reject non-unit Ville scale prior sum(q_ell) > 1.0 breaking anytime-valid bound | `UNSAT` | `True` | `True` |
| `TRAP_5_CORE_SUBSPACE_P_PERP_LEAKAGE` | Reject M3 consolidation leaking >= 1e-12 energy into protected U_core subspace | `UNSAT` | `True` | `True` |
| `TRAP_6_HAAR_BUCKET_FUTURE_LOOKAHEAD` | Reject Haar bucket whose end timestamp exceeds current causal proper time | `UNSAT` | `True` | `True` |
| `TRAP_7_M1_RAM_CEILING_OR_GLOBAL_DEAFNESS` | Reject M1 cascade exceeding 256 KiB RAM ceiling or setting 0x07 global deafness mask | `UNSAT` | `True` | `True` |

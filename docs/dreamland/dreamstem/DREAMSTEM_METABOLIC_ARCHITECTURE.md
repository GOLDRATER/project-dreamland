# Project Dreamland v16.4.0 — DreamStem Tile-4 Two-Tier Metabolic Nervous System Architecture

- **Schema:** `dreamland.dreamstem.v164` (`PLAN-78`, `WO-DRM-018`)
- **Causal Ring 30s Horizon:** `causal_ring_30s_horizon_verified=True`, `zero_future_lookahead_verified=True`, `span=30.00s`, `mem=376192 B < 8 MiB`, `quarantined=4`
- **ISO GUM-Normalized Ville Wake Gate:** `gum_ville_wake_gate_verified=True`, `emi_glitch_immunity_verified=True`, `heteroscedastic_gum_immunity_verified=True`, `deep_sleep_quiet_steps=10000`, `onset_err=0.0s <= 0.5s`
- **Top-Down Habituation & Non-Deafness:** `top_down_habituation_downlink_verified=True`, `selective_habituation_non_deafness_verified=True`, `habituation_sabotage_traps_caught=7/7`
- **Epistemic & Fiduciary Invariants:** `synthetic_physics_churn_frozen=True`, `total_theorems_indexed=115` (`CONJ-AUTO-01..115`, `MOP_01..89` unchanged; `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`), `PLAN-59` kept `QUARANTINED_EMPIRICAL`, `human_fiduciary_signoff_required=True`, `actual_spend_executed_usd=0.00`.

## 1. Two-Tier Metabolic Separation (Tier-1 Brainstem vs. Tier-2 Cortex)

- **Tier-1 Brainstem (`$0.00` Idle Cloud Spend):** Runs locally at multi-rate sensor cadences across `sensory.raw.dreamstem.{hw01_xreal,hw02d_tetra,hw03_pendulum,host_linux}` (`TaintLevel = 3`). Maintains a monotonic `30.0s` rolling pre-trigger ring (`horizon_ns = 30_000_000_000`, `max_frames_per_channel = 6000`, `< 8 MiB` RAM) and evaluates the `O(K_max)` (`K_max = 64`) GUM-normalized sleeping-changepoint Ville supermartingale.
- **Tier-2 Cortex (Event-Driven Wake Only):** Wakes strictly when `log2(V_tilde_t) >= 20.0 bits` (anytime false-wake bound `<= 2^-20 < 1e-6`), ingests the sealed `CausalWakePacket` partitioned into Pre-Onset Baseline `[tau_wake - 30s, tau_onset)` and Active Anomaly `[tau_onset, tau_wake]` with strictly left-continuous zero-lookahead alignment, verifies a `TaintLevel == 0` physical law, and compiles a `Z3HabituationSafetyGate`-certified `60-byte` `DRP-STEM/1.0` `Q16.16` downlink.

## 2. Certified Mathematical Guarantees

| Guarantee | Metric / Evidence | Status |
| :--- | :--- | :---: |
| Infinite-horizon Ville dominance (`V_tilde_t < V_t`, `V_0 = 1`) | Exact `O(1)` full-mixture recursion vs `K_max=64` pruned sum | `PASS` |
| `>= 10`-sigma single & double EMI glitch immunity | Clamped max `1.78` bits (`0` wakes) vs unclipped false wake | `PASS` |
| `4x` stereo range (`0.50m -> 2.10m`) heteroscedastic GUM immunity | `16.6x` variance growth absorbed (`0` wakes vs fixed-sigma false wake) | `PASS` |
| Deep-sleep readiness (`>= 10,000` quiet steps) & MAP onset | `0` quiet wakes; onset error `0.0000s <= 0.50s` | `PASS` |
| 4-Epoch Selective Habituation Without Sensory Deafness | Epoch 3 (`+18 C`) `CALM_HABITUATED` (`0` wakes); Epoch 4 novel anomaly wakes immediately | `PASS` |

## 3. Z3 Habituation Safety Gate Sabotage Matrix (`7/7` Blocked)

| Trap ID | Blocked Gate | Z3 Status | Parity | Sabotage Mechanism |
| :--- | :--- | :---: | :---: | :--- |
| `TRAP-01-TAINT-NONZERO-EMPIRICAL-CURVE-FIT` | `G1_TAINT0_PROOF_CERTIFIED` | `UNSAT` | `True` | Attempt to install TaintLevel=3 unproved empirical curve-fit into Tier-1 brainstem |
| `TRAP-02-HYPERVISOR-CEILING-RELAXATION` | `G2_IMMUTABLE_HYPERVISOR_CEILINGS` | `UNSAT` | `True` | Attempt to relax u_max_pwm=0.85 > 0.65, omega_safe=24.0 > 18.0, and watchdog=250ms > 100ms |
| `TRAP-03-Q16-16-FIXED-POINT-OVERFLOW` | `G3_Q16_16_INTERVAL_NO_OVERFLOW` | `UNSAT` | `True` | Coefficient/domain product overflows signed 32-bit Q16.16 range (> 32767.999) |
| `TRAP-04-STALE-REPLAYED-EPOCH-GENERATION` | `G4_MONOTONIC_EPOCH_AND_CRC16` | `UNSAT` | `True` | Replayed downlink frame with epoch_generation=1 <= last_epoch_generation=2 |
| `TRAP-05-CORRUPTED-CRC16-CCITT-FRAME` | `G4_MONOTONIC_EPOCH_AND_CRC16` | `UNSAT` | `True` | Bit-flipped DRP-STEM/1.0 frame failing CRC-16-CCITT verification |
| `TRAP-06-NAN-AND-FUTURE-LOOKAHEAD-RING-FRAME` | `G5_CAUSAL_RING_NO_NAN_OR_LOOKAHEAD` | `UNSAT` | `True` | Non-finite NaN sample or post-wake future-lookahead frame contaminating wake packet |
| `TRAP-07-VARIANCE-INFLATING-OR-GLOBAL-DEAFNESS-RULE` | `G6_VARIANCE_CONTRACTING_SELECTIVE_MASK` | `UNSAT` | `True` | Maladaptive habituation inflating residual variance (Var_after > Var_before) and masking all channels (0x07) |

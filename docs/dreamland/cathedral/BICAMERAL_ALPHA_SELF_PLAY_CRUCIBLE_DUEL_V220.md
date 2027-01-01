# Wave III Cathedral Phase III — Bicameral Alpha-Self-Play, `CONJ-AUTO-138..139`, 16-Round A2A Duel & `W10` L4 Arena (`v22.0.0`, `PLAN-105`)

## Architecture

1. **`S_n`-Equivariant Graph-DAG Proposer (`pi_theta`) in `P_perp` (`src/dreamland/bicameral_self_play.py`)**
   - Encodes AST-parsed expressions safely via `TypedExpressionDag` (zero `eval`/`exec`/`pickle`).
   - 2-layer DeepSets message-passing encoder (`mean` + `max` pooling) over 120 factorized MCTS tactics (`5` Artin multipliers × `4` Newton/facial cages × `6` Lean 4 / `egglog` rewrite tactics).
   - Dual backend: exact `float64` NumPy analytical gradients with lazy `@jax.jit` + `jax.value_and_grad` (`jax_enable_x64=True`, `jax_default_matmul_precision="highest"`, grad parity `~2.2e-16`).
   - Every parameter update projects through `P_perp = I - U_core U_core^T` (`core_drift_fro < 1e-12`, `min_scar_cosine >= 0.999999`).
   - Pure numeric `.npz` + SHA-256 / Iroh `BLAKE3` manifests quarantined strictly at `TaintLevel = 3` (rejecting pickle opcodes, object arrays, tampered digests, and direct neural promotion).

2. **Scar-Conditioned Saboteur (`psi_phi`) & Skeleton-Disjoint Holdout Ablation**
   - Conditions on all `191` Volume II scars from `chronicles_ledger.jsonl` (plus read-only strata summary link to `v211_seed_bank.jsonl`).
   - Synthesizes exact breaking rays `x_break in K` and adapts curriculum weights via mirror-descent dual homeostasis (`0.25 <= p_solve <= 0.75`).
   - Strict **Skeleton-Disjoint Holdout Ablation** (`B_max = 32`, `80` training tasks vs `64` higher-arity/degree holdout tasks, `0` canonical `egglog` skeleton overlap):
     - Cold baseline: `solve_rate = 0.2031`, `median_nodes = 32.0`
     - Warm trained (in `P_perp`): `solve_rate = 0.7969`, `median_nodes = 4.0` (`+0.5938` solve-rate lift, `8x` node reduction).

3. **Constructive Theorems (`0 sorry`, `CONJ-AUTO-116` Strictly `RESERVED_UNMINTED`)**
   - **`CONJ-AUTO-138`** (`CLASSICAL_ROBINSON_1969_DEG6_NON_SOS_ARTIN_MULTIPLIER`): Homogeneous ternary Robinson degree-6 form multiplied by `x^2 + y^2 + z^2`, decomposed via parity block-splitting and zero-locus facial reduction (`extract_facial_reduced_artin_sos_over_q` in `positivstellensatz_collider.py`, zero banned lexemes) into 5 exact rational squares (`4*(x^2+y^2+z^2)*R(x,y,z) == S_5`).
   - **`CONJ-AUTO-139`** (`CLASSICAL_VON_NEUMANN_MINIMAX_NEMIROVSKI_MIRROR_DESCENT`): Minimax saddle-point duality slack cone (`2*(u*(q1+q2) - l*(p1+p2)) >= 0`, exact 0-gap saddle witness `(1/2, 1/2)`) and quadratic Bregman three-point mirror-descent regret identity (`2*(wt-wn)*(wt-ws) == (wt-ws)^2 - (wn-ws)^2 + (wt-wn)^2`).
   - Both certified with `0 sorry` in `Lean4ConstructiveKernel`, labeled `CLASSICAL_STRUCTURAL_REDISCOVERY` (`false_pin04_novelty_claims == 0`), and verified via `OCI v1.1 + Iroh BLAKE3` capsule roundtrips.

4. **16-Round Bidirectional `A2A` Torture-Capsule Duel (`src/dreamland/epistemic_capsules.py`)**
   - `8` valid bidirectional exchanges (Robinson Artin SOS, minimax cone, Bregman telescope, Laplacian Dirichlet SOS, Fisher torture challenge, Vol-II counterexample witness, Crucible A2A agent card, `WIZ-IR/1.0` capsule).
   - `8` adversarial sabotage attacks blocked (spoofed `Taint-0` false claim, direct `Taint-0` neural weight promotion, untight Positivstellensatz bound, false algebraic conjecture, tampered `BLAKE3` digest, non-refuting Vol-II witness, post-sign payload mutation, paid/open-port A2A agent card).

5. **Lane-B Intra-Still Full-SBS `PIN-01` Helper (`scripts/capture_beam_pro_sbs_stills.sh`)**
   - Wireless ADB helper strictly bound to `-s "$SERIAL"` for untouched-AE Full-SBS `.jpg`/`.png` bursts (`Z <= 950 mm`, `tilt >= 20 deg`) bypassing H.264 P/B-frame temporal 3DNR smoothing.
   - Multi-still `--only-sbs-stills` scrubbing & `image/png` staging in `scripts/stage_xreal_batch_to_gcs.py` and `LocalPreUploadMediaScrubberStager`.
   - Zero relaxation of the 7 `Z3DropzoneGraduationGate` rules; `CONJ-AUTO-116` remains strictly `RESERVED_UNMINTED`.

6. **`Z3BicameralSelfPlaySaboteurGate` (`10/10`) & `W10_BICAMERAL_SELF_PLAY_ARENA` (`<= $0.25`)**
   - `10/10` Z3 SMT traps (100% Python parity) + `8/8` AST mutant kills (`1.0`).
   - `2` attested 2-shard `NVIDIA L4` bursts (`262,144` rollouts, `256` k-DPP branches, `524,288` fuzz inputs, `0` crashes, `$0.00` active escrow).

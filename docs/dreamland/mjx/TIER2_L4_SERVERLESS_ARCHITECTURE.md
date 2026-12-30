# Project Dreamland v19.0.0 — Tier-2 Serverless NVIDIA L4 Sleep Jobs (PLAN-95)

## Pricing & Two-Phase Atomic Escrow Governor
- Region: `us-central1` (non-zonal L4 `0.0001867 USD/s`, CPU `0.000018 USD/vCPU-s`, Mem `0.000002 USD/GiB-s`).
- Canonical shapes:
  - `cpu-free`: `2 vCPU / 2 GiB / 0 GPU` -> `$0.00/hr` (always-free tier)
  - `l4-4c16g`: `4 vCPU / 16 GiB / 1x nvidia-l4` -> `$1.04652/hr` (`<= $0.26163` per `900s` burst)
  - `l4-8c32g`: `8 vCPU / 32 GiB / 1x nvidia-l4` -> `$1.42092/hr` (`<= $0.35523` per `900s` burst)
- Monthly cap band: default `\$30.00/mo`, configurable `[30.00, 100.00] USD/mo`, hard-blocked `> \$100.00/mo`.
- Z3 sabotage traps caught: `9/9` (mutant kill ratio `1.0`).
- Billing invariants: `60.0s` minimum floor, `0.1s` quantum, `+5.0s` lifecycle buffer, `maxRetries=0`, `minInstances=0`.

## Mixed-Precision Coalesced 4-Workload Runner
- Enforces `jax_default_matmul_precision='highest'` (banning 10-bit TF32 drift) + `jax_enable_x64=True` sufficient-statistic reductions.
- W1: `4,096`-world HW-03 nonlinear rollouts -> `WeakFormSpatiotemporalCollider` + PMEL `U_95` `DeltaCompleteIntervalSMT`.
- W2: Batched Koopman/HNN latent distiller -> 4-sort `TypedEgglogCanonicalizer` + Z3/Lean 4 `Taint 3 -> 0`.
- W3: `64..128`-branch Fermionic DPP-MCTS + sharded `CLOUD_RUN_TASK_INDEX` byte-fuzz & `MAP-Elites`.
- W4: Batched Full-SBS `3840x1080` 2D FFT/parabolic-ZNCC stereo kernel (`CONJ-AUTO-116` strictly unminted on synthetic frames).

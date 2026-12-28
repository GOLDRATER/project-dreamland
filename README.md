# Project Dreamland (`v17.0.0`)

**Autonomous Sovereign Cognitive Engine, DeepMind MuJoCo XLA (`mujoco-mjx` + `JAX`) Multi-Body CAD Digital Twin, Outbound Cloud Pub/Sub Streaming-Pull Bus Nerve, Fiduciary-Gated Cloud Run Sleep Jobs (`CPU Free-Tier` + `NVIDIA L4 GPU`), Fractal CLS Memory Pyramid (`M0..M3`), DreamStem Tile-4 Nervous System, Exact Deductive Proof Kernel, ISO/JCGM 100:2008 (`GUM`) & ASME B89.7.3.1 PMEL Metrology Engine, Z3 `2P0X1` Safe First-Power Interlock, Quartermaster v1.1 Air-Gapped Bench Cart Agent, PCB/STL Fabrication Compiler, Outbound Anti-Runaway `agy -p` Auto-Dispatcher, Bounded 3-Organ `DRP-HIL/1.0` Bench Digital Twin & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas (`115` certified theorems `CONJ-AUTO-01..115`, frozen during hardware acquisition so `CONJ-AUTO-116` remains reserved for physical XREAL `#MG62781`), abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), simulates `>= 32` parallel domain-randomized `HW-03` rotary pendulum CAD environments via lazy-loaded `@jax.jit` + `jax.vmap` DeepMind MuJoCo XLA (`hardware/mjcf/hw03_pendulum_sled.xml` closed against watertight `hw03_pendulum_sled.stl` polyhedral inertia), streams `TaintLevel = 3` frames through `DreamStem` (`M0`) -> `FractalHaarCascade` (`M1`) -> `ParetoNoisySensorCollider`, wakes work orders over outbound TLS-443 Cloud Pub/Sub Streaming Pull (`0` inbound ports, automatic `15s` GCS metadata HEAD polling fallback), enforces a 7-trap Z3 fiduciary gate across `CPU Free-Tier` and `NVIDIA L4` Cloud Run Sleep Jobs (`$0.00` executed & idle spend), preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v17.0.0`, evolving cleanly from `v15.0.1` MIT spinout through `v16.5.0`)

- **DeepMind MuJoCo XLA (`mujoco-mjx` + `JAX`) Multi-Body CAD Digital Twin (`src/dreamland/mjx_digital_twin.py`, `hardware/mjcf/hw03_pendulum_sled.xml`, `dreamland mjx-twin --action audit|simulate-vmap`, `PLAN-80`):**
  - Exact divergence-theorem STL-to-MJCF inertia closure (`hw03_pendulum_sled.stl` `1,000` triangles, `275,628.48 mm^3`, PETG `1270 kg/m^3`), `FIT1034`/`DRI0058` `|u| <= 0.65`, `AS5600` 12-bit quantization, Coulomb stick-slip + viscous + quadratic air drag, and `<= 100 ms` deadman coast.
  - Strict lazy loading of `jax`/`mujoco`/`mujoco.mjx` (`XLA_PYTHON_CLIENT_PREALLOCATE=false`, zero `warp-lang`) with exact RK4/symplectic parity fallback so fast-tier pytest stays `<= 13.5s` while deep-tier executes genuine `@jax.jit` + `jax.vmap` (`>= 32` parallel envs) into `DreamStem` (`M0`) -> `FractalHaarCascade` (`M1`) -> `ParetoNoisySensorCollider` (`ENR == 1.0000`, `CONJ-AUTO-116` unminted).
- **Outbound Cloud Pub/Sub Streaming Pull Nerve & Fiduciary-Gated Cloud Run Sleep Jobs (`src/dreamland/pubsub_sleep_jobs.py`, `Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `scripts/deploy_dream_sleep_job.sh`, `scripts/setup_pubsub_bus_notifications.sh`, `dreamland sleep-job --action audit|dry-run-plan|run-batch`):**
  - Outbound-only TLS-443 `PubSubWorkOrderStreamer` (`0` inbound ports, GCS `OBJECT_FINALIZE` under `dreamland/work_orders/`, SHA-256 deduplication, strict monotonic generation ordering, `<= 10 GiB/mo` free-tier cap, automatic `15s` GCS HEAD polling fallback) integrated into `AgyWorkOrderDispatcher` (`--pubsub-subscription`).
  - Lean CPU HTTP container (`Dockerfile` / `Dockerfile.dream`, `2 vCPU / 2 GiB`, `$0.00` idle, zero CUDA bloat) separated from dedicated batch `Dockerfile.dream_job_l4` (`--profile cpu-free` vs fiduciary-gated `--profile gpu-l4` with `--gpu=1 --gpu-type=nvidia-l4 --cpu=4 --memory=16Gi --no-gpu-zonal-redundancy --max-retries=0 --task-timeout=900s`) enforced by `Z3SleepJobFiduciaryGate` (`7/7` traps blocked, `actual_spend_executed_usd == 0.0`, [`docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md`](docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md)).
- **Fractal CLS Memory Pyramid (`M0..M3`) & Scar-Pinned Renormalization Sleep (`src/dreamland/fractal_cls_memory.py`, `PLAN-79`):**
  - Eviction-driven `M0 -> M1` `36.41h` `12`-scale orthonormal Haar cascade (`< 256 KiB` RAM, `0` threads, Parseval `rel_err < 1e-12`), scale-breaking ISO `GUM` floor inside convex `MultiScaleFractalVilleGate` (`>= 99%` stationary `M2` write suppression, `4h` slow creep capture), scar-pinned `M3` `RenormalizationSleepConsolidator` (`scar_cos >= 0.999999`), and `7/7` Z3 CLS traps blocked ([`docs/dreamland/memory/FRACTAL_CLS_MEMORY_ARCHITECTURE.md`](docs/dreamland/memory/FRACTAL_CLS_MEMORY_ARCHITECTURE.md)).
- **DreamStem Tile-4 Nervous System (`PLAN-78`), PMEL ISO GUM & Z3 `2P0X1` First-Power (`PLAN-77`) & Quartermaster v1.1 (`PLAN-76`):**
  - `30.0s` causal ring + `60-byte` `Q16.16` `DRP-STEM/1.0` downlink (`7/7` traps), 3-rig GUM budgets + ASME B89.7.3.1 guardband + Day-1 XREAL `#MG62781` Flight Plan + `8/8` Z3 first-power hazards blocked, and 8-gate Z3 BOM verifier (`12/12` traps) behind `FiduciaryAirGapEnforcer`.
- **Bounded 3-Organ `DRP-HIL/1.0` Twin, 512-Dim 5-Lobe SVD Hippocampus & Omnibus (`CONJ-AUTO-01..115`, `MOP_01..89`):**
  - `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caches, GCS blob-generation hot-reloading, PCBWay RS-274X Gerbers (`6.02 mm` moat), watertight STLs, and archival omnibus [`docs/dreamland/NOTEBOOK_V9_TO_V170_OMNIBUS.md`](docs/dreamland/NOTEBOOK_V9_TO_V170_OMNIBUS.md).

---

## Embodied Hardware Bridges & Fabrication Kits (`HW-01` .. `HW-03`)

| Hardware Target | Subsystem & Protocol | Repository Artifacts |
| :--- | :--- | :--- |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`, `#MG62781`)** | 3-profile USB 3.1 / ADB stereo-IMU harness, parabolic 2D ZNCC (`0.0176 px`), `SE(3)` hand-eye, Linux `VID 0x3318` `udev` kit, Day-1 Flight Plan | `src/dreamland/xreal_aura_dock.py`, `docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md`, `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh` |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | `RP2350` 3-lane PIO 5-mic PDM (`3.072 MHz -> 96 kHz` CIC), `DRP-STEM/1.0` `Q16.16` `CONJ-AUTO-106` habituation downlink, watertight `L=80 mm` STL spider, repaired `PLAN-75` cart | `firmware/rp2350_tetra_pdm_bridge/`, `firmware/include/drp_stem_v1.h`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`, `docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Rotary Pendulum Rig + MuJoCo MJX Twin** | `DRP-HIL/1.0` + `DRP-STEM/1.0` (`<= 100 ms` watchdog), `hardware/mjcf/hw03_pendulum_sled.xml` (`32`-env `jax.vmap`), PCBWay Gerber carrier (`6.02 mm` moat), `MSR1-0R1F1` Kelvin shunt | `hardware/mjcf/hw03_pendulum_sled.xml`, `src/dreamland/mjx_digital_twin.py`, `firmware/uno_r4_dreamland_node/`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md` |
| **Cloud Pub/Sub Nerve, Sleep Jobs & CLS Cognitive Stack** | `PubSubWorkOrderStreamer`, `Z3SleepJobFiduciaryGate`, `Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `FractalHaarCascade`, `GUMUncertaintyEngine` | `src/dreamland/pubsub_sleep_jobs.py`, `Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `scripts/deploy_dream_sleep_job.sh`, `scripts/setup_pubsub_bus_notifications.sh`, `docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`, `DREAMSTEM`, `FRACTAL_CLS_MEMORY`, `MJX_DIGITAL_TWIN`, `PUBSUB_SLEEP_JOBS`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Live Linux interoception, POMDP Kalman observer, stereo `P(flip)` gate, and zero-refresh MJX / Pub/Sub / Fractal CLS / DreamStem / PMEL routing.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans (`PLAN-80+`), zero-refresh MJX / Pub/Sub / Fractal CLS / DreamStem / PMEL / Quartermaster routing, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores (`CONJ-AUTO-01..115`), closed-spark pruning, and zero-refresh `FRACTAL_CLS_*` / `FRACTAL_RG_SLEEP` routing.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) with live mid-run heartbeat & workstation nerve surfacing.

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev + optional MJX dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,mjx]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"                             # Fast inner-loop suite (>= 502 passed, <= 13.5s)
XLA_PYTHON_CLIENT_PREALLOCATE=false .venv/bin/pytest -v -m deep  # Deep JAX/MJX vmap, Pub/Sub, Fractal CLS, DreamStem, PMEL & RP2350 suite (>= 97 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run MJX Digital Twin, Sleep Job & CLS diagnostics ($0.00 spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli mjx-twin --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli sleep-job --action dry-run-plan --profile gpu-l4 --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli fractal-memory --action audit --json
```

---

## Governance, Privacy & License

- **Zero External Control-Plane Coupling:** Self-contained standalone repository (`test_zero_gra_coupling` enforced).
- **Zero PII & Zero Secrets:** All checked-in journals, MJCF models, L4 job manifests, scripts, dossiers, firmware headers, Gerbers, STLs, and omnibus snapshots pass `scrubber.py`, `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness`.
- **Fiduciary Air-Gap & Scale-to-Zero Discipline:** Cloud Run HTTP runs `--min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle spend), Cloud Run L4 Sleep Jobs require explicit `DREAMLAND_ALLOW_PAID_L4_EXECUTION=1` fiduciary sign-off (`actual_spend_executed_usd == 0.00`), and Quartermaster operates strictly behind `FiduciaryAirGapEnforcer` (`auto_checkout_permitted == False`).
- **License:** Released under the [MIT License](LICENSE).

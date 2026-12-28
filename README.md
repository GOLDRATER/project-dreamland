# Project Dreamland (`v17.1.0`)

**Autonomous Sovereign Cognitive Engine, BigQuery Public Scientific Datasets (`1 TiB/mo` Free-Tier) Taint-3 Observatory, Content-Addressed OCI v1.1 + Iroh `BLAKE3` Epistemic Capsules & Zero-Trust Peer Falsifier, Zero-Server Browser `WebGPU` WGSL Observatory (`GET /observatory`), DeepMind MuJoCo XLA (`mujoco-mjx` + `JAX`) Multi-Body CAD Digital Twin, Outbound Cloud Pub/Sub Streaming-Pull Bus Nerve, Fiduciary-Gated Cloud Run Sleep Jobs (`CPU Free-Tier` + `NVIDIA L4 GPU`), Fractal CLS Memory Pyramid (`M0..M3`), DreamStem Tile-4 Nervous System, Exact Deductive Proof Kernel, ISO/JCGM 100:2008 (`GUM`) & ASME B89.7.3.1 PMEL Metrology Engine, Z3 `2P0X1` Safe First-Power Interlock, Quartermaster v1.1 Air-Gapped Bench Cart Agent, PCB/STL Fabrication Compiler, Outbound Anti-Runaway `agy -p` Auto-Dispatcher, Bounded 3-Organ `DRP-HIL/1.0` Bench Digital Twin & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas (`115` certified theorems `CONJ-AUTO-01..115`, frozen during hardware acquisition so `CONJ-AUTO-116` remains reserved for physical XREAL `#MG62781`), abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), ingests `bigquery-public-data.*` scientific tables strictly at `TaintLevel = 3` behind mandatory `dry_run=True` + `<= 50 MiB/query` + `<= 10 GiB/mo` free-tier guards (`$0.00` spend, blindly recovering `3` public laws with `0` spurious noise laws), packages and zero-trust verifies content-addressed OCI v1.1 + Iroh `BLAKE3` Epistemic Capsules behind a 7-trap `Z3FederationAndBQGate`, renders an offline-capable zero-CDN browser `WebGPU` WGSL observatory (`web/dreamland_webgpu_observatory.html`, `GET /observatory`), simulates `>= 32` parallel domain-randomized `HW-03` rotary pendulum CAD environments via lazy-loaded `@jax.jit` + `jax.vmap` DeepMind MuJoCo XLA, wakes work orders over outbound TLS-443 Cloud Pub/Sub Streaming Pull (`0` inbound ports, `15s` GCS HEAD polling fallback), enforces 7-trap Z3 fiduciary gates across `CPU Free-Tier` and `NVIDIA L4` Cloud Run Sleep Jobs (`$0.00` executed & idle spend), preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v17.1.0`, evolving cleanly from `v15.0.1` MIT spinout through `v17.0.0`)

- **BigQuery Public Scientific Observatory (`1 TiB/mo` Free-Tier, `src/dreamland/bq_public_observatory.py`, `dreamland bq-observatory --action audit|discover`, `PLAN-81`):**
  - Read-only `bigquery-public-data.*` SQL allowlist blocking all private projects, `INFORMATION_SCHEMA`, DML/DDL, and multi-statement queries, with mandatory `QueryJobConfig(dry_run=True, use_query_cache=True)` pre-flight checks, `maximum_bytes_billed <= 52_428_800` (`50 MiB/query`), and a `<= 10 GiB/mo` ledger cap (`actual_spend_executed_usd == 0.0`).
  - SHA-256 verified hermetic snapshots under `data/public_benchmarks/bq_snapshots/` (`bq_public:noaa_gsod_gas_density`, `bq_public:nasa_exoplanet_kepler3`, `bq_public:noaa_buoy_deep_wave`, plus `2` non-stationary decoys) ingested strictly at `TaintLevel = 3` (`sensory.raw.bq_public.*`) with anonymized columns, blindly recovering `3` public laws with `0` spurious noise laws (`ENR == 1.0000`) and wired into `dream_open_collider`.
- **Content-Addressed OCI v1.1 + Iroh `BLAKE3` Epistemic Capsules, `Z3FederationAndBQGate` & Zero-Server Browser `WebGPU` Observatory (`src/dreamland/epistemic_capsules.py`, `web/dreamland_webgpu_observatory.html`, `dreamland capsule --action audit|pack|verify`, `PLAN-81`):**
  - Deterministic OCI v1.1 layouts (`oci-layout`, `index.json`, `blobs/sha256/*`, `org.dreamland.iroh.blake3` + detached signatures) across `CONJECTURE_PROOF`, `FISHER_TORTURE_CHALLENGE`, and `VOL2_COUNTEREXAMPLE_WITNESS` ([`docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md`](docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md)).
  - `ZeroTrustPeerFalsifier` quarantines inbound peer capsules at `TaintLevel = 3` (`sensory.raw.peer_capsule.*`) until `scrubber.py`, local independent Z3 SMT, and single-point AST mutant falsification pass; `Z3FederationAndBQGate` blocks `7/7` sabotage traps with 100% Z3/Python parity.
  - Standalone zero-CDN WGSL `WebGPU` observatory `web/dreamland_webgpu_observatory.html` (`@compute @workgroup_size(64)` + `@vertex`/`@fragment`, WebGL2/Canvas2D fallback, strict `textContent`, Web Crypto SHA-256 + matching JS `blake3Hex` OCI capsule drag-and-drop verifier, 5-lobe 512-dim SVD point cloud, 12-scale `M1` Haar scalogram, and `MJX` `HW-03` viewport) accessible via `file://` and `GET /observatory`.
- **DeepMind MuJoCo XLA (`mujoco-mjx` + `JAX`) Multi-Body CAD Digital Twin & Outbound Pub/Sub / L4 Sleep Jobs (`src/dreamland/mjx_digital_twin.py`, `src/dreamland/pubsub_sleep_jobs.py`, `PLAN-80`):**
  - Exact divergence-theorem STL-to-MJCF inertia closure (`hardware/mjcf/hw03_pendulum_sled.xml` against `hw03_pendulum_sled.stl`), lazy `@jax.jit` + `jax.vmap` (`>= 32` parallel envs) into `DreamStem` (`M0`) -> `FractalHaarCascade` (`M1`) -> `ParetoNoisySensorCollider`, outbound TLS-443 `PubSubWorkOrderStreamer` (`0` inbound ports, `15s` GCS HEAD fallback), and dedicated `Dockerfile.dream_job_l4` + `infra/cloud_run_job_l4.yaml` behind `Z3SleepJobFiduciaryGate` (`7/7` traps blocked, [`docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md`](docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md)).
- **Fractal CLS Memory Pyramid (`PLAN-79`), DreamStem Tile-4 (`PLAN-78`), PMEL ISO GUM & Z3 `2P0X1` First-Power (`PLAN-77`) & Quartermaster v1.1 (`PLAN-76`):**
  - Inline `M0 -> M1` `36.41h` `12`-scale orthonormal Haar cascade (`< 256 KiB` RAM, Parseval `rel_err < 1e-12`), `30.0s` causal ring + `60-byte` `Q16.16` `DRP-STEM/1.0` downlink, 3-rig GUM budgets + ASME B89.7.3.1 guardband + Day-1 XREAL `#MG62781` Flight Plan + `8/8` Z3 first-power hazards blocked, and 8-gate Z3 BOM verifier (`12/12` traps) behind `FiduciaryAirGapEnforcer`.
- **Bounded 3-Organ `DRP-HIL/1.0` Twin, 512-Dim 5-Lobe SVD Hippocampus & Omnibus (`CONJ-AUTO-01..115`, `MOP_01..89`):**
  - `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caches, GCS blob-generation hot-reloading, PCBWay RS-274X Gerbers (`6.02 mm` moat), watertight STLs, and archival omnibus [`docs/dreamland/NOTEBOOK_V9_TO_V171_OMNIBUS.md`](docs/dreamland/NOTEBOOK_V9_TO_V171_OMNIBUS.md).

---

## Embodied Hardware Bridges, Cloud Observatories & Fabrication Kits (`HW-01` .. `HW-03`)

| Target Subsystem | Protocol & Guarantees | Repository Artifacts |
| :--- | :--- | :--- |
| **BigQuery Public Observatory & OCI/Iroh `BLAKE3` Federation** | `bigquery-public-data.*` + `dry_run=True` + `<= 50 MiB/query` (`$0.00`), OCI v1.1 + `BLAKE3` bundles, `TaintLevel = 3` peer quarantine, `7/7` Z3 traps, offline WGSL `WebGPU` observatory | `src/dreamland/bq_public_observatory.py`, `src/dreamland/epistemic_capsules.py`, `web/dreamland_webgpu_observatory.html`, `data/public_benchmarks/bq_snapshots/`, `docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md` |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`, `#MG62781`)** | 3-profile USB 3.1 / ADB stereo-IMU harness, parabolic 2D ZNCC (`0.0176 px`), `SE(3)` hand-eye, Linux `VID 0x3318` `udev` kit, Day-1 Flight Plan | `src/dreamland/xreal_aura_dock.py`, `docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md`, `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh` |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | `RP2350` 3-lane PIO 5-mic PDM (`3.072 MHz -> 96 kHz` CIC), `DRP-STEM/1.0` `Q16.16` `CONJ-AUTO-106` habituation downlink, watertight `L=80 mm` STL spider, repaired `PLAN-75` cart | `firmware/rp2350_tetra_pdm_bridge/`, `firmware/include/drp_stem_v1.h`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`, `docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Rotary Pendulum Rig + MuJoCo MJX Twin** | `DRP-HIL/1.0` + `DRP-STEM/1.0` (`<= 100 ms` watchdog), `hardware/mjcf/hw03_pendulum_sled.xml` (`32`-env `jax.vmap`), PCBWay Gerber carrier (`6.02 mm` moat), `MSR1-0R1F1` Kelvin shunt | `hardware/mjcf/hw03_pendulum_sled.xml`, `src/dreamland/mjx_digital_twin.py`, `firmware/uno_r4_dreamland_node/`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md` |
| **Cloud Pub/Sub Nerve, Sleep Jobs & CLS Cognitive Stack** | `PubSubWorkOrderStreamer`, `Z3SleepJobFiduciaryGate`, `Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `FractalHaarCascade`, `GUMUncertaintyEngine` | `src/dreamland/pubsub_sleep_jobs.py`, `Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `scripts/deploy_dream_sleep_job.sh`, `scripts/setup_pubsub_bus_notifications.sh`, `docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`, `DREAMSTEM`, `FRACTAL_CLS_MEMORY`, `MJX_DIGITAL_TWIN`, `PUBSUB_SLEEP_JOBS`, `BQ_PUBLIC_OBSERVATORY`, `EPISTEMIC_CAPSULES`, `WEBGPU_OBSERVATORY`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine (including `bq_public:*`).
7. `dream_reality_transducer` — Live Linux interoception, POMDP Kalman observer, stereo `P(flip)` gate, and zero-refresh BQ / Capsule / WebGPU / MJX / Pub/Sub / Fractal CLS / DreamStem / PMEL routing.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans (`PLAN-81+`), zero-refresh BQ / Capsule / WebGPU / MJX / Pub/Sub / Fractal CLS / DreamStem / PMEL / Quartermaster routing, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores (`CONJ-AUTO-01..115`), closed-spark pruning, and zero-refresh `FRACTAL_CLS_*` / `FRACTAL_RG_SLEEP` routing.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) with live mid-run heartbeat & workstation nerve surfacing.

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev + optional MJX/BQ dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,mjx]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"                             # Fast inner-loop suite (>= 516 passed, <= 13.5s)
XLA_PYTHON_CLIENT_PREALLOCATE=false .venv/bin/pytest -v -m deep  # Deep BQ/OCI/WebGPU, JAX/MJX vmap, Pub/Sub, CLS, DreamStem & PMEL suite (>= 102 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run BigQuery Observatory, Epistemic Capsule & MJX diagnostics ($0.00 spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli bq-observatory --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli capsule --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli mjx-twin --action audit --json
```

---

## Governance, Privacy & License

- **Zero External Control-Plane Coupling:** Self-contained standalone repository (`test_zero_gra_coupling` enforced).
- **Zero PII & Zero Secrets:** All checked-in journals, BigQuery snapshots, OCI/Iroh specs, browser WebGPU assets, MJCF models, L4 job manifests, scripts, dossiers, firmware headers, Gerbers, STLs, and omnibus snapshots pass `scrubber.py`, `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness`.
- **Fiduciary Air-Gap & Scale-to-Zero Discipline:** Cloud Run HTTP runs `--min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle spend), BigQuery Observatory is strictly locked to `bigquery-public-data.*` with `dry_run=True` and `<= 50 MiB/query` (`$0.00` spend), Cloud Run L4 Sleep Jobs require explicit `DREAMLAND_ALLOW_PAID_L4_EXECUTION=1` fiduciary sign-off (`actual_spend_executed_usd == 0.00`), and Quartermaster operates strictly behind `FiduciaryAirGapEnforcer` (`auto_checkout_permitted == False`).
- **License:** Released under the [MIT License](LICENSE).

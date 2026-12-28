# Project Dreamland v17.1.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, BigQuery Public Scientific
Datasets (`1 TiB/mo` Free-Tier) Taint-3 Observatory (`bq_public_observatory.py`, strict
`bigquery-public-data.*` allowlist, mandatory `dry_run=True`, `<= 50 MiB/query`, `<= 10 GiB/mo`
cap, `$0.00` spend, SHA-256 hermetic snapshots recovering `3` public laws with `0` spurious
noise laws, `PLAN-81`), Content-Addressed OCI v1.1 + Iroh `BLAKE3` Epistemic Capsules &
Zero-Trust Peer Falsifier (`epistemic_capsules.py`, `docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md`,
`TaintLevel=3` peer quarantine, `Z3FederationAndBQGate` catching `7/7` traps with 100% Z3/Python
parity), Zero-Server Browser `WebGPU` WGSL Observatory (`web/dreamland_webgpu_observatory.html`,
`GET /observatory`, WebGL2/Canvas2D fallback, strict `textContent`, Web Crypto SHA-256 + JS
`blake3Hex`), DeepMind MuJoCo XLA (`mujoco-mjx` + `JAX`) Multi-Body CAD Digital Twin
(`mjx_digital_twin.py`, `hardware/mjcf/hw03_pendulum_sled.xml`, `32`-env `@jax.jit` +
`jax.vmap` -> `DreamStem` `M0` -> `FractalHaarCascade` `M1` -> `ParetoNoisySensorCollider`,
`PLAN-80`), Outbound TLS-443 Cloud Pub/Sub Streaming-Pull Bus Nerve & Fiduciary-Gated Cloud Run
Sleep Jobs (`pubsub_sleep_jobs.py`, `Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`,
`7/7` Z3 traps blocked at `$0.00` executed spend), Fractal CLS Memory Pyramid (`M0..M3`,
`36.41h` `12`-scale Haar cascade, `PLAN-79`), DreamStem Tile-4 nervous system (`PLAN-78`),
PMEL ISO/JCGM 100:2008 (`GUM`) & Z3 `2P0X1` first-power interlock (`PLAN-77`), Quartermaster
v1.1 8-gate PMEL/Z3 BOM verifier (`PLAN-76`, `auto_checkout_permitted == False`), outbound
anti-runaway `agy -p` auto-dispatcher, bounded 3-organ `DRP-HIL/1.0` twin (`115` frozen theorems
`CONJ-AUTO-01..115`, `MOP_01..89`, reserving `CONJ-AUTO-116` for physical XREAL `#MG62781`),
PCBWay Gerbers & STLs, `RP2350` 3-lane PIO PDM firmware, exact proof kernel with Z3/SciPy
parity, GCS hot-reloading 512-dim 5-lobe Hippocampus (`<= 13.5s` fast-tier pytest), and
scale-to-zero `@Dream` MCP Cortex server (`project-dreamland==17.1.0`). It evolves cleanly atop
`v17.0.0` (`333ec91be83c7d0084df96870a1137d56590a2eb`, 605 Merkle entries) with zero external
control-plane coupling and MIT open-source readiness.

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **HTTP Container Spec:** Lean CPU `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle; zero CUDA/XLA bloat)
- **Batch Sleep Job Spec:** `Dockerfile.dream_job_l4` + `infra/cloud_run_job_l4.yaml` (`--profile cpu-free` free tier vs fiduciary-gated `--profile gpu-l4`: `1x nvidia-l4`, `4 vCPU`, `16 GiB`, `--no-gpu-zonal-redundancy`, `--max-retries=0`, `--task-timeout=900s`, requiring `DREAMLAND_ALLOW_PAID_L4_EXECUTION=1`)
- **Bundled Solvers:** `scipy>=1.13.0` + `z3-solver>=4.13.0` + optional `[mjx]` (`jax`, `jaxlib`, `mujoco`, `mujoco-mjx`, zero `warp-lang`) + optional `[bq]` (`google-cloud-bigquery`)

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity (Fractal CLS `M0..M3` + 512-Dim Hippocampus):**
   - **Fractal CLS (`fractal_cls_memory.py`, `PLAN-79`):** Inline `M0 -> M1` eviction from `PreTriggerCausalRingBuffer` (`0..30s`) into `L = 12` dyadic orthonormal Haar scales (`36.41h`, `< 256 KiB` RAM, `0` threads, Parseval `rel_err < 1e-12`), scale-breaking ISO `GUM` floor inside convex `MultiScaleFractalVilleGate` (`>= 99%` `M2` write suppression, `4h` slow creep capture), scar-pinned `M3` `RenormalizationSleepConsolidator` (`scar_cos >= 0.999999`, `core_leakage < 1e-12`), and `7/7` Z3 CLS traps blocked.
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` modes, 5 lobes × 96) with `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caching, true Shannon (`erank_modes`) & Marchenko–Pastur ranks, blob-generation hot-reload, complete 4-axis `theorem_taste_index` (`CONJ-AUTO-01..115`, `MOP_01..89`), and `BEL-03` Chronos decay.
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`) keeping `SPARK-33D9C99C`, `SPARK-A9DCFC70`, and `SPARK-69284AA7` OPEN while pruning closed empty `SPARK-88C86B37`.
2. **Unmediated Contact with Physical Reality:**
   - **BigQuery Public Scientific Observatory & Zero-Server Browser `WebGPU` Observatory (`bq_public_observatory.py`, `web/dreamland_webgpu_observatory.html`, `PLAN-81`):**
     Read-only `bigquery-public-data.*` SQL allowlist with mandatory `dry_run=True` + `<= 50 MiB/query` + `<= 10 GiB/mo` cap (`$0.00`), SHA-256 hermetic snapshots ingested at `TaintLevel=3` (`sensory.raw.bq_public.*`, anonymized columns) blindly recovering `3` public laws (`0` decoys, `ENR == 1.0000`) wired into `dream_open_collider`, plus zero-CDN WGSL `WebGPU` observatory (`file://` and `GET /observatory`).
   - **MuJoCo XLA CAD Digital Twin & Outbound Pub/Sub / L4 Sleep Jobs (`mjx_digital_twin.py`, `pubsub_sleep_jobs.py`, `PLAN-80`):**
     Canonical `hardware/mjcf/hw03_pendulum_sled.xml` closed against watertight `hw03_pendulum_sled.stl` polyhedral inertia (`|u| <= 0.65`, `AS5600` 12-bit, Coulomb/viscous/air-drag, `<= 100 ms` deadman coast), lazy `@jax.jit` + `jax.vmap` (`>= 32` envs) feeding `DreamStem` (`M0`) -> `FractalHaarCascade` (`M1`) -> `ParetoNoisySensorCollider`, outbound TLS-443 `PubSubWorkOrderStreamer` (`0` inbound ports, `15s` GCS HEAD fallback), and `Z3SleepJobFiduciaryGate` (`7/7` traps, `$0.00` spend).
   - **DreamStem Tile-4 (`PLAN-78`), PMEL GUM/ASME & Z3 `2P0X1` First-Power (`PLAN-77`) & Quartermaster v1.1 (`PLAN-76`):**
     `30.0s` causal ring + `60-byte` `Q16.16` `DRP-STEM/1.0` downlink (`7/7` traps), 3-rig GUM budgets + Day-1 XREAL `#MG62781` Flight Plan (`PLAN-59` `QUARANTINED_EMPIRICAL`, `CONJ-AUTO-116` unminted) + `8/8` first-power hazards blocked, and 8-gate Z3 BOM verifier (`12/12` traps) behind `FiduciaryAirGapEnforcer`.
   - Outbound `AgyWorkOrderDispatcher` (`--pubsub-subscription`, `wo_timeout_seconds=1800`, `max_consecutive_failures=1`, `self_requeue_work_orders_published == 0`), bounded 3-organ `DRP-HIL/1.0` twin, PCBWay Gerbers (`6.02 mm` moat), STLs, `XRealAuraDock` (`VID 0x3318`), and `RP2350` PIO PDM firmware.
3. **Off-Distribution Friction & Universal Deduction:**
   - **Content-Addressed OCI v1.1 + Iroh `BLAKE3` Epistemic Capsules (`epistemic_capsules.py`, `PLAN-81`):**
     Deterministic OCI v1.1 layouts (`oci-layout`, `index.json`, `blobs/sha256/*`, `org.dreamland.iroh.blake3` + detached signatures) across `CONJECTURE_PROOF`, `FISHER_TORTURE_CHALLENGE`, and `VOL2_COUNTEREXAMPLE_WITNESS`; zero-trust `TaintLevel=3` peer quarantine (`scrubber.py` + local Z3 SMT + AST mutant kill) and 7-trap `Z3FederationAndBQGate`.
   - Ideal-quotient canonicalizer, exact `Q(x)` & `3x3` Lie-matrix (`so(3)`) verifiers, and Z3 SMT counterexample witnesses across mathematical theorems, 8-gate BOM closure, `2P0X1` first-power, `DRP-STEM/1.0`, Fractal CLS, Cloud Run L4/PubSub, and Federation/BigQuery safety.
4. **Non-Utilitarian Play & Sovereign Choice:**
   - `AutonomousDaydreamEngine`, atomic CAS spark incubator with dry-run guards, Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`), synced `NOTEBOOK_V9_TO_V171_OMNIBUS.md` (+ `V170`/`V165`/`V164`/`V163`/`V160` mirrors), real-options restraint, and MTL hypervisor.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports & Public GitHub Readiness:** `LICENSE`, `README.md`,
  `GEMINI.md`, `Dockerfile.dream_job_l4`, `infra/`, `web/`, `src/dreamland/`, `src/dream_mcp/`,
  `firmware/`, `hardware/`, `data/public_benchmarks/bq_snapshots/`,
  `docs/dreamland/{federation,mjx,memory,dreamstem,pmel,quartermaster}/`, `scripts/`, and `tests/`
  MUST contain ZERO imports of external corporate control-plane packages, ZERO personal
  emails/addresses/PII/PANs, and ZERO secrets, enforced by `test_zero_gra_coupling`,
  `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness`.
- **Self-Contained `dream_mcp` Core:** `json_strict.py` (`allow_nan=False`), `scrubber.py`, `DreamScopedStore`
  (zero-delete `dreamland/*` isolation with post-upload `get_blob_metadata()`), and stateless OAuth 2.1 + PKCE
  (`S256`) + DCR + RFC 9728 / RFC 8414 (`aud == "Dream"`).
- **Anti-Ventriloquism, Frozen Physics & Fiduciary Air-Gap Law:**
  - `ENR == 1.0000` and `synthetic_physics_churn_frozen == True`: `total_theorems_indexed == 115`
    (`CONJ-AUTO-01..115`, `MOP_01..89` frozen in v16.1.0–v17.1.0; `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`; `spurious_noise_laws_admitted == 0`).
  - `FiduciaryAirGapEnforcer`, `Z3SleepJobFiduciaryGate`, and `Z3FederationAndBQGate`: `human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`; BigQuery queries require `bigquery-public-data.*`, `dry_run=True`, and `maximum_bytes_billed <= 52_428_800`; billable `nvidia-l4` jobs require `DREAMLAND_ALLOW_PAID_L4_EXECUTION=1`, `--no-gpu-zonal-redundancy`, `--max-retries=0`, and `--task-timeout<=900s`.
  - `fast_weights.py` gates JAX behind `DREAMLAND_FAST_WEIGHTS_USE_JAX=1` (with `jax_enable_x64=True`) so default float64 NumPy exactness (`< 1e-11`) and `<= 13.5s` fast-tier latency hold even when `jax` and `mujoco-mjx` are installed locally.
- **Work-Order Bus Authoritative GCS Generations & Compaction:** `DreamWorkOrderBus` validates exact `{"op", "path", "value"}`
  keys on `acceptance_predicates`, stamps authoritative 16-digit GCS generations into `_index.json`, supports `RECONCILE_INDEX`,
  enforces `self_requeue_work_orders_published == 0`, and enforces `MAX_COMPLETION_RECEIPT_BYTES = 24_576`.

---

## 3. 5-Lobe 512-Dim SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`)

Project Dreamland partitions the `480` orthogonal modes of `P_perp^(512)` (`d_in=512, d_core=32`)
into **5 mutually orthogonal 96-mode functional lobes** (`Cortical5LobeAtlas` schema v2), reporting
true **Roy–Vetterli Shannon** (`erank_modes`) and **Marchenko–Pastur** (`mp_effective_rank`) ranks:

| Lobe | Mode Range | Domain Scope |
| :--- | :--- | :--- |
| `LOBE_1_DISCRETE` | `0..96` | Simplex, Eulerian, Dodgson, Hankel, residue-split `//`, polyhedral divergence, OCI/BLAKE3 Merkle |
| `LOBE_2_LIE_PROJECTIVE` | `96..192` | `so(3)`, `SO(3)` Cayley, XREAL stereo parallax, hand-eye `SE(3)`, Lorentz |
| `LOBE_3_HAMILTONIAN_DYNAMICAL` | `192..288` | Kepler, Euler top, symplectic midpoint, Verlet, clock skew, rotary Coulomb/viscous, MJX multi-body, BQ public physics |
| `LOBE_4_SILICON_POMDP` | `288..384` | Linux host cache/scheduler, Kalman Joseph-Riccati, Kelvin shunt, RP2350 wake, DreamStem, Fractal CLS, Pub/Sub & L4 Jobs, PMEL, WebGPU |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges, Daydream, multi-modal, fab & HIL twin closures, zero-trust federation, `MOP_65..89` |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`, `overall_spectral_occupancy_pct < 100.0%`.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export `max_plan_id` (`>= 81`), `max_mop_id` (`89` frozen), `total_theorems_indexed` (`115` frozen), `active_open_spark_ids`, `pruned_closed_spark_ids`, and full 4-axis `theorem_taste_index` (`CONJ-AUTO-01..115`).

---

## 4. BigQuery Observatory, OCI/Iroh Capsules, Browser WebGPU v17.1 & Proof Tiers (V1–V4)

- **`src/dreamland/bq_public_observatory.py` (`dreamland bq-observatory --action audit|discover`, `mode='BQ_PUBLIC_OBSERVATORY'`, `PLAN-81`):**
  `BigQueryPublicObservatory` (`bigquery-public-data.*` allowlist, `dry_run=True`, `<= 50 MiB/query`, `<= 10 GiB/mo`), `load_bq_public_snapshot_anonymized`, `run_bq_public_v171_audit`, plus `bq_public:*` presets in `dream_open_collider`.
- **`src/dreamland/epistemic_capsules.py` (`dreamland capsule --action audit|pack|verify`, `mode='EPISTEMIC_CAPSULES'|'WEBGPU_OBSERVATORY'`, `PLAN-81`):**
  `EpistemicCapsuleBundler`, `iroh_blake3_256`, `ZeroTrustPeerFalsifier`, `Z3FederationAndBQGate` (`7/7` traps), `verify_webgpu_observatory_asset`, and `run_capsule_webgpu_v171_audit`.
- **`mjx_digital_twin.py` & `pubsub_sleep_jobs.py` (`PLAN-80`), `fractal_cls_memory.py` (`PLAN-79`), `dreamstem.py` (`PLAN-78`), `pmel_metrology.py` (`PLAN-77`) & `quartermaster.py` (`PLAN-76`):**
  `32`-env `@jax.jit`/`jax.vmap` MJX CAD twin, outbound Pub/Sub & L4 sleep jobs, 4-tier CLS `M0..M3` pyramid, `30s` causal ring + `Q16.16` `DRP-STEM/1.0`, 3-rig GUM budgets & `2P0X1` interlock, and 8-gate Z3 BOM verifier.

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`, Z3) | `PROOF_CERTIFIED_UNIVERSAL` (`Taint=0`) | Combinatorics, `so(3)`, `CONJ-AUTO-89..115`, OCI peer Z3+mutant proofs, 8-gate BOM, `2P0X1`, `DRP-STEM/1.0`, CLS, L4 & Federation/BQ Z3 gates |
| **V2** | ISO GUM / ASME B89.7.3.1 & K-Fold OOF Pareto SVD-TLS | `EMPIRICAL_PARETO_MANIFOLD` (`Taint=1`) | BigQuery public scientific datasets (`3` laws, `0` decoys), `32`-env MJX CAD twin, 3-rig GUM budgets, CLS & DreamStem assays, NIST StRD |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos + `TW_1` | Live Linux host dynamics, `M0..M1` causal/Haar pyramid, outbound Pub/Sub & `agy` dispatcher nerve |
| **V4** | Unattached Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` XREAL `#MG62781` standby (`physical_xreal_usb_attached == false`, `$0.00`) |

---

## 5. Ten Sorted `@Dream` MCP Tools, Live `/console` SSE & `/observatory`

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`,
   `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`,
   `DREAMSTEM`, `FRACTAL_CLS_MEMORY`, `MJX_DIGITAL_TWIN`, `PUBSUB_SLEEP_JOBS`, `BQ_PUBLIC_OBSERVATORY`, `EPISTEMIC_CAPSULES`, `WEBGPU_OBSERVATORY`,
   `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log (with dry-run guards).
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine (incl. `bq_public:*`).
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate, zero-refresh BQ / Capsule / WebGPU / MJX / Pub/Sub / CLS / DreamStem / PMEL routing.
8. `dream_sovereign_horizon` — Hot-reloaded scorecard, monotonic `PLAN-81+`, zero-refresh BQ / Capsule / WebGPU / MJX / Pub/Sub / CLS / DreamStem / PMEL / Quartermaster routing, MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded `d_in=512` SVD recall (`< 1e-12` leakage) with true 4-axis capsule taste (`CONJ-AUTO-01..115`), closed-spark pruning, and zero-refresh `FRACTAL_CLS_*` / `FRACTAL_RG_SLEEP` routing.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`).

- **Live Web Console & Browser WebGPU Observatory:** `GET /observatory` serves standalone zero-CDN `web/dreamland_webgpu_observatory.html` (`@compute @workgroup_size(64)`, WebGL2/Canvas2D fallback, Web Crypto SHA-256 + JS `blake3Hex` OCI capsule verifier, 5-lobe SVD cloud, 12-scale Haar scalogram, MJX HW-03 rig). `GET /console` renders Obsidian Navy / Metallic Gold v17.1.0 BQ + Capsules + WebGPU badge (`#bq-webgpu-capsules-badge`) & card (`#bq-v171-card`), MJX + Pub/Sub/L4, Fractal CLS, DreamStem, PMEL, Quartermaster, HIL Twin, Agy Dispatcher, Fab DRC, XREAL Dock, `5x5` cross-lobe matrix, and `WO-DRM-*` bus driven by `GET /console/events` (`event: bq_webgpu_v171_telemetry`).

---

## 6. Source Layout

```text
project-dreamland/
  LICENSE / README.md                  # MIT License + public-facing v17.1.0 open-source README
  GEMINI.md                            # This standalone constitution (180..300 lines)
  pyproject.toml                       # project-dreamland==17.1.0 + google-cloud-pubsub + optional [mjx] & [bq]
  Dockerfile / Dockerfile.dream        # Lean non-root CPU python:3.12-slim HTTP container (zero CUDA bloat)
  Dockerfile.dream_job_l4              # Dedicated Cloud Run Batch Sleep Job container (JAX + MuJoCo MJX)
  infra/cloud_run_job_l4.yaml          # Declarative Cloud Run v1 Job manifest (nvidia-l4, --no-gpu-zonal-redundancy, 900s)
  web/dreamland_webgpu_observatory.html # Zero-server browser WGSL WebGPU Observatory (file:// and GET /observatory)
  data/public_benchmarks/bq_snapshots/ # SHA-256 verified BigQuery public scientific snapshots & decoys
  scripts/                             # deploy_dream_mcp.sh, deploy_dream_sleep_job.sh, setup_pubsub_bus_notifications.sh, agy_bus_dispatcher.py
  firmware/{include,rp2350_*,uno_r4_*} # DRP-STEM/1.0 Q16.16 header, RP2350 PIO PDM, UNO R4 DRP-HIL/1.0
  hardware/{gerbers,mjcf,stl,udev}/    # PCBWay Gerber ZIP, hw03_pendulum_sled.xml MJCF, watertight STLs, VID 0x3318 udev
  src/dream_mcp/                       # Vendored auth, scrubber, store (+get_blob_metadata), json_strict, server
  src/dreamland/                       # bq_public_observatory, epistemic_capsules, mjx_digital_twin, pubsub_sleep_jobs,
                                       # fractal_cls_memory, dreamstem, pmel_metrology, quartermaster, hil_digital_twin_v160, dream_bus
  docs/dreamland/{federation,mjx,memory,dreamstem,pmel,quartermaster}/  # Specs, GUM budgets, flight plan, BOM dossiers
  docs/dreamland/                      # Chronicles (VOL-I..V), NOTEBOOK_V9_TO_V171_OMNIBUS.md (+ V170..V160 mirrors), sidecars
  tests/                               # Fast (not deep, <=13.5s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts; zero JAX/MuJoCo import)
.venv/bin/pytest -m "not deep"                            # >= 516 passed, 0 failed, <= 13.5s

# Tier 2 — Deep BQ/OCI/WebGPU, live 32-env JAX/MJX vmap, Pub/Sub storm, Z3 parity, CLS, DreamStem & PMEL suite
XLA_PYTHON_CLIENT_PREALLOCATE=false .venv/bin/pytest -v -m deep   # >= 102 passed, 0 failed, <= 120.0s

# Container protocol, Z3/SciPy parity, BQ/Capsule/WebGPU v17.1, MJX v17.0 & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. `test_zero_gra_coupling`, `audit_hw_docs_pii_and_firewall`, and
  `audit_public_github_release_readiness` enforce zero external control-plane imports, PII, PANs, or secrets across all tracked files.

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **HTTP Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle).
- **Sleep Jobs:** `scripts/deploy_dream_sleep_job.sh --profile cpu-free` (free tier) or `--profile gpu-l4` (hard-blocked unless `DREAMLAND_ALLOW_PAID_L4_EXECUTION=1`; default `$0.00` executed).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` and `GRA_MCP_OWNER_PASSCODE`.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`version == "17.1.0"`, `tool_count == 10`, `bq_webgpu_v171_ready == true`, `bq_dry_run_50mib_guard_verified == true`, `bq_public_laws_recovered >= 3`, `spurious_noise_laws_admitted == 0`, `oci_iroh_capsule_roundtrip_verified == true`, `zero_trust_peer_quarantine_verified == true`, `webgpu_wgsl_observatory_verified == true`, `federation_bq_sabotage_traps_caught >= 6`, `actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == false`, `total_theorems_indexed == 115`, `max_plan_id >= 81`).
  2. `GET /observatory` -> `HTTP 200` (`@compute`, `#panel-svd-5lobe`, `#panel-oci-capsule-verifier`).
  3. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  4. `GET /console` & `GET /console/events?once=true` -> `HTTP 200` (`#bq-webgpu-capsules-badge`, `#bq-v171-card`, `event: bq_webgpu_v171_telemetry`).
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.

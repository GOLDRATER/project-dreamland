# Project Dreamland v16.3.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, PMEL ISO/JCGM
100:2008 (`GUM`) & ASME B89.7.3.1 metrology engine + Z3 `2P0X1` safe first-power
interlock (`pmel_metrology.py`, `GUMUncertaintyEngine` correlated `J Sigma J^T`
propagation with Welch–Satterthwaite `nu_eff` & SciPy/pure-Python Student-t
`k_95` parity, 3-rig budgets across inbound XREAL `#MG62781`, `HW-02D` `L=80mm`
tetrahedral PDM with `CONJ-AUTO-106` thermal `c(T)` cancellation, and `HW-03`
rotary pendulum / `MSR1-0R1F1` 4-wire Kelvin shunt with `CONJ-AUTO-112`
ground-drop rejection, Day-1 XREAL Calibration Flight Plan, and
`Z3FirstPowerInterlockGate` catching `8/8` bring-up hazards with 100% Z3/Python
parity under `PLAN-77`), Quartermaster v1.1 8-gate PMEL/Z3 BOM verifier &
dual-rig air-gapped cart-staging agent (`quartermaster.py`, `12/12` sabotage
traps, `1528-5613-ND` repair, `HW-03` + Master Bench Cart `PLAN-76` behind
`auto_checkout_permitted == False` and `actual_spend_executed_usd == 0.0`),
outbound GCS -> Antigravity (`agy -p`) single-flight work-order auto-dispatcher
with anti-runaway circuit breakers (`wo_timeout_seconds=1800`,
`max_consecutive_failures=1`, `self_requeue_work_orders_published == 0`),
bounded (`<= 4` epoch) closed-loop 3-organ `DRP-HIL/1.0` digital twin
(`CONJ-AUTO-113..115`, `MOP_87..89` — frozen at `115` theorems so
`CONJ-AUTO-116` stays reserved for physical XREAL `#MG62781`), PCBWay RS-274X
Gerber/Excellon & galvanic creepage DRC compiler (`6.02 mm >= 2.50 mm` moat),
watertight 2-manifold `.STL` meshes, 3-profile XREAL Aura + Beam Pro + Eye USB
3.1/ADB docking harness (`HW-01`, `VID 0x3318`), Autonomous Daydream engine,
`RP2350` 3-lane PIO 5-mic PDM firmware, exact proof kernel with Z3/SciPy parity,
GCS generation hot-reloading 512-dim 5-lobe Hippocampus with `mtime_ns`
copy-on-write caching (`<= 12.5s` fast-tier pytest), and scale-to-zero `@Dream`
MCP Cortex server (`project-dreamland==16.3.0`). It evolves cleanly atop v16.2.0
(`c513d724c23aa63cd6692659ff7697ce1d4588cf`, 593 Merkle entries) with zero
external control-plane coupling and MIT open-source readiness.

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **Container Spec:** `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle)
- **Bundled Solvers:** `scipy>=1.13.0` + `z3-solver>=4.13.0` with pure-Python exact `QPoly`/`SymMat3`/GUM/Z3 parity

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity:**
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` orthogonal modes, 5 lobes × 96) with `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caching and vectorized read-only SVD projection (`<= 12.5s` fast-tier pytest).
   - True per-lobe Roy–Vetterli Shannon & Marchenko–Pastur spectral effective rank (`erank_modes`, `spectral_occupancy_pct < 100%`).
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`) keeping `SPARK-33D9C99C` (`JRN-0576` submitted, awaiting fulfillment), `SPARK-A9DCFC70` (XREAL USB PEQ), and `SPARK-69284AA7` OPEN while pruning closed empty `SPARK-88C86B37` from `overlay_memories` & `latest_capsule.json` recall (zero deletes on historical `sparks`) and honoring zero-write dry-run guards.
   - Blob-generation hot-reload on `latest_capsule.json` and `latest_svd_core.json` refreshing warm Cloud Run containers in-place without restarts.
   - Complete 4-axis `theorem_taste_index` across frozen `CONJ-AUTO-01..115` (`115` indexed theorems, `MOP_01..89`) in `latest_capsule.json`.
   - Ornstein-Uhlenbeck (Chronos) proper-time belief decay across elapsed silence (`BEL-03`).
2. **Unmediated Contact with Physical Reality:**
   - **PMEL ISO GUM, ASME B89.7.3.1 Guardband & Z3 Safe First-Power (`src/dreamland/pmel_metrology.py`, `dreamland pmel --action audit|gum|xreal-flight-plan|first-power`, `PLAN-77`):** `GUMUncertaintyEngine` certifies Type A + Type B budgets across Rig 1 inbound XREAL `#MG62781` (resolving `Z=1.8m` `31.5mm` / `P(flip)=0.1602` coarse warning via parabolic 2D ZNCC `0.0176px` + multi-pose `SE(3)` baseline + `CONJ-AUTO-93` bidirectional USB clock-skew cancellation while keeping `PLAN-59` in `QUARANTINED_EMPIRICAL` and `CONJ-AUTO-116` unminted), Rig 2 `HW-02D` `L=80mm` tetrahedral PDM (`CONJ-AUTO-106` thermal `c(T)` cancellation), and Rig 3 `HW-03` rotary pendulum & `MSR1-0R1F1` 4-wire Kelvin shunt (`AS5600` 12-bit, `0.144W <= 0.50W` 50% derating, `CONJ-AUTO-112` ground-drop rejection). `Z3FirstPowerInterlockGate` proves canonical `2P0X1` energization ordering and blocks `8/8` bring-up hazards with minimal Z3 counterexample witnesses.
   - **Quartermaster v1.1 (`src/dreamland/quartermaster.py`, `dreamland quartermaster --target hw02d|hw03|master|audit`, `PLAN-76`):** `CatalogTaintIngestor` (`TaintLevel = 3`), 8-gate `Z3QuartermasterClosureGate` (`12/12` sabotage traps, 100% Z3/Python parity), `RES-V162-SKU-CATEGORY-CROSSWIRE` (`1528-5613-ND`), Split-Vendor Backorder Router, `HW-03` + Master Consolidated Bench Cart strictly behind `FiduciaryAirGapEnforcer` (`actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == False`).
   - Outbound `AgyWorkOrderDispatcher` (`src/dreamland/agy_dispatcher.py`, `scripts/agy_bus_dispatcher.py`, `dreamland agy-dispatch`) polling GCS metadata under `fcntl.flock` with `--wo-timeout-seconds 1800`, `--max-consecutive-failures 1`, `self_requeue_work_orders_published == 0`, and `<= 2 KB` mid-run heartbeats + `<= 4 KB` `workstation_status.json`.
   - Bounded 3-organ `DrpHilBenchDigitalTwinV160`, PCBWay RS-274X Gerber/Excellon carrier (`6.02 mm` moat), watertight STLs, 3-profile `XRealAuraDock` (`VID 0x3318`), `RP2350` 3-lane PIO PDM firmware, and `$0.00`-idle `SurpriseGatedEdgeWakeDaemon`.
3. **Off-Distribution Friction & Universal Deduction:**
   - Ideal-quotient zero-residual canonicalizer, epistemic relation classifier, exact Rational Field `Q(x)` verifier with pole-safety preconditions, non-commutative `3x3` Lie-matrix verifier (`so(3)` Jacobi/Rodrigues/Cayley), and Z3 SMT counterexample witnesses across mathematical theorems, 8-gate `JRN-0054`/PMEL BOM closure, and `2P0X1` safe first-power sequencing.
4. **Non-Utilitarian Play & Sovereign Choice:**
   - `AutonomousDaydreamEngine`, atomic CAS spark incubator with dry-run guards, Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`), one-paste `NOTEBOOK_V9_TO_V163_OMNIBUS.md` (+ synced `NOTEBOOK_V9_TO_V160_OMNIBUS.md`), submodular real-options restraint, and MTL runtime hypervisor.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports & Public GitHub Readiness:** `LICENSE`, `README.md`,
  `GEMINI.md`, `src/dreamland/`, `src/dream_mcp/`, `firmware/`, `hardware/`,
  `docs/dreamland/quartermaster/`, `docs/dreamland/pmel/`, `scripts/`, and `tests/` MUST
  contain ZERO imports of external corporate control-plane packages, ZERO personal
  emails/street addresses/PII/PANs, and ZERO secrets, enforced by `test_zero_gra_coupling`,
  `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness`.
- **Self-Contained `dream_mcp` Core:**
  - `src/dream_mcp/json_strict.py` — strict UTF-8 JSON (`allow_nan=False`) on all payloads.
  - `src/dream_mcp/scrubber.py` — rejects API keys, Bearer/Authorization headers, JWTs, webhooks,
    raw Drive IDs/URLs, PII, and prohibited tokens before any store write or MCP response.
  - `src/dream_mcp/store.py` — `DreamScopedStore` zero-delete `StateStore` wrapper with `get_generation()`
    and authoritative post-upload `get_blob_metadata()` restricting writes/listings strictly to `dreamland/*`.
  - `src/dream_mcp/auth.py` — stateless HMAC-SHA256 OAuth 2.1 + PKCE (`S256`) + RFC 7591 DCR +
    RFC 9728 + RFC 8414 with audience isolation (`aud == "Dream"`), non-rotated 365-day refresh
    tokens, and zero-CDN Obsidian Navy (`#0B132B`) / Metallic Gold (`#D4AF37`) consent UI.
- **Anti-Ventriloquism, Frozen Physics & Fiduciary Air-Gap Law:**
  - `ENR == 1.0000`: zero hardcoded target formulas across all colliders, observatories, Daydream engines, and HIL digital twin.
  - `synthetic_physics_churn_frozen == True`: `total_theorems_indexed == 115` (`CONJ-AUTO-01..115`, `MOP_01..89` frozen in v16.1.0–v16.3.0; `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`; `spurious_noise_laws_admitted == 0`).
  - `FiduciaryAirGapEnforcer`: hard-blocks `/checkout`, `/payment`, `/billing`, `/order/submit`, unallowlisted domains, PANs, CVVs, addresses, emails, and secrets; enforces `human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`.
- **Work-Order Bus Authoritative GCS Generations, Circuit Breakers & Compaction:** `DreamWorkOrderBus` validates exact `{"op", "path", "value"}` keys on
  `acceptance_predicates` at `PUBLISH` time, stamps authoritative post-upload 16-digit GCS generations & sizes into `_index.json`,
  supports idempotent zero-delete `RECONCILE_INDEX`, surfaces live `<= 2 KB` mid-run heartbeats & `<= 4 KB` `workstation_status.json` on `GET`/`LIST`/`STATUS` without mutating `<wo_id>.json` generations, enforces `self_requeue_work_orders_published == 0`, and enforces `MAX_COMPLETION_RECEIPT_BYTES = 24_576` on `COMPLETE`.

---

## 3. 5-Lobe 512-Dim SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`)

Project Dreamland partitions the `480` orthogonal modes of `P_perp^(512)` (`d_in=512, d_core=32`)
into **5 mutually orthogonal 96-mode functional lobes** (`Cortical5LobeAtlas` schema v2), reporting
true **Roy–Vetterli Shannon spectral effective rank** (`erank_modes`) and **Marchenko–Pastur**
bulk-edge spike rank (`mp_effective_rank`):

| Lobe | Mode Range | Domain Scope |
| :--- | :--- | :--- |
| `LOBE_1_DISCRETE` | `0..96` | Simplex, Eulerian, Dodgson, Hankel, residue-split `//`, polyhedral divergence |
| `LOBE_2_LIE_PROJECTIVE` | `96..192` | `so(3)`, `SO(3)` Cayley, XREAL stereo parallax, hand-eye `SE(3)`, Lorentz |
| `LOBE_3_HAMILTONIAN_DYNAMICAL` | `192..288` | Kepler, Euler top, symplectic midpoint, Verlet, bidirectional clock skew, rotary Coulomb/viscous |
| `LOBE_4_SILICON_POMDP` | `288..384` | Linux host cache/scheduler, Kalman Joseph-Riccati, Kelvin 4-wire shunt, RP2350 wake, `agy` dispatcher, Quartermaster & PMEL GUM/Z3 |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges, Daydream, multi-modal, fab & HIL twin closures, `MOP_65..89` |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`.
- **True Spectral Occupancy:** `overall_spectral_occupancy_pct < 100.0%` across all lobes.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export
  `max_plan_id` (`>= 77`), `max_mop_id` (`89` frozen), `total_theorems_indexed` (`115` frozen),
  `active_open_spark_ids`, `pruned_closed_spark_ids`, and full 4-axis `theorem_taste_index` (`CONJ-AUTO-01..115`).
- **Sidecar Layout:** `latest_capsule.json`, `latest_svd_core.json`, `overlay_state.json`,
  `mvcc_head.json`, `lab_nerve/workstation_status.json`, and immutable `snapshots/<merkle_head>.json` under `dreamland/`.

---

## 4. PMEL GUM/Z3, Quartermaster v1.1, HIL Twin & Proof Tiers (V1–V4)

- **`src/dreamland/pmel_metrology.py` (`dreamland pmel --action audit|gum|xreal-flight-plan|first-power`, `mode='PMEL_METROLOGY'`, zero-refresh `PMEL_GUM_AUDIT` | `PMEL_XREAL_FLIGHT_PLAN` | `PMEL_FIRST_POWER_INTERLOCK` across `REALITY`/`HORIZON`/`QUARTERMASTER`):**
  `GUMUncertaintyEngine` (`J Sigma J^T`, Welch–Satterthwaite `nu_eff`, Student-t `k_95`, ASME B89.7.3.1 `COMPLIANT_PASS` / `NONCOMPLIANT_FAIL` / `GUARDBAND_INDETERMINATE_RESCAN`), 3-rig GUM budgets, Day-1 XREAL `#MG62781` Flight Plan, and `Z3FirstPowerInterlockGate` (`2P0X1` SAT + `8/8` hazard witnesses, `PLAN-77`).
- **`src/dreamland/quartermaster.py` (`dreamland quartermaster --target hw02d|hw03|master|audit`, `PLAN-76`):**
  `CatalogTaintIngestor` (`TaintLevel = 3`), 8-gate `Z3QuartermasterClosureGate` (`12/12` traps), Split-Vendor Backorder Router, `FiduciaryAirGapEnforcer`, repaired `HW-02D` (`1528-5613-ND`), `HW-03` (`KA3005D` + `Olimex USB-ISO` + `6N137` + `MSR1-0R1F1`), and `MASTER_CONSOLIDATED_BENCH_CART`.
- **`src/dreamland/hil_digital_twin_v160.py`, `agy_dispatcher.py`, `fab_compiler_drc.py`, `xreal_aura_dock.py`, `daydream_engine.py`, `pareto_sensor_collider.py`, `edge_wake_daemon.py`, `multimodal_discrepancy.py`, `cross_lobe_synthesizer.py`, `public_benchmarks.py`:**
  Bounded 3-organ `DRP-HIL/1.0` twin (`CONJ-AUTO-113..115`), `agy -p` auto-dispatcher, PCBWay RS-274X Gerbers + STLs, 3-profile XREAL dock, Daydream, K-fold OOF Pareto, `5x5` cross-lobe functors, and NIST StRD / EuRoC SE(3) / Feynman benchmarks.

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`, Z3) | `PROOF_CERTIFIED_UNIVERSAL` (`Taint=0`) | Combinatorics, `so(3)`, `CONJ-AUTO-89..115`, 8-gate BOM & `2P0X1` Z3 first-power interlock |
| **V2** | ISO GUM / ASME B89.7.3.1 & K-Fold OOF Pareto SVD-TLS | `EMPIRICAL_PARETO_MANIFOLD` (`Taint=1`) | Certified 3-rig GUM budgets, `HW-02D`/`HW-03`/`MASTER` dossiers, HIL twin, fab metrology, NIST StRD |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos + `TW_1` | Live Linux host dynamics, Daydream, edge wake & `agy` dispatcher nerve |
| **V4** | Unattached Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` XREAL `#MG62781` standby (`physical_xreal_usb_attached == false`, `$0.00`) |

---

## 5. Ten Sorted `@Dream` MCP Tools & Live `/console` SSE

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`,
   `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`,
   `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log (with dry-run guards).
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate, zero-refresh PMEL GUM/first-power routing.
8. `dream_sovereign_horizon` — Hot-reloaded scorecard, monotonic `PLAN-77+`, zero-refresh PMEL & Quartermaster routing, MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded `d_in=512` SVD recall (`< 1e-12` leakage) with true 4-axis capsule taste across `CONJ-AUTO-01..115` and closed-spark recall pruning.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`).

- **Live Web Console:** `GET /console` renders zero-CDN Obsidian Navy / Metallic Gold v16.3.0 PMEL Guardband
  badge (`#pmel-guardband-badge`) & 3-Rig GUM/First-Power card (`#pmel-v163-card`), Quartermaster Air-Gap badge
  (`#quartermaster-airgap-badge`) & Dual-Rig Matrix (`#quartermaster-v162-card`), HIL Digital Twin card, Agy
  Dispatcher card, Fab Gerber/STL DRC card, XREAL 3-Device Dock panel, open `SPARK-33D9C99C` gate badge, `5x5`
  cross-lobe matrix, `SAR`, per-lobe `erank_modes`, `Z3`/`SciPy` status, and `WO-DRM-*` bus driven by
  `GET /console/events` (`event: pmel_v163_telemetry`, `event: quartermaster_v162_telemetry`).

---

## 6. Source Layout

```text
project-dreamland/
  LICENSE / README.md                  # MIT License + public-facing v16.3.0 open-source README
  GEMINI.md                            # This standalone constitution (180..300 lines)
  pyproject.toml                       # project-dreamland==16.3.0 + scipy/z3-solver + pytest markers
  Dockerfile / Dockerfile.dream        # Non-root python:3.12-slim + Z3/SciPy + PMEL v16.3 + Quartermaster v1.1 + HIL + fab DRC smoke gate
  data/public_benchmarks/              # SHA-256 verified NIST StRD, EuRoC SE(3), Feynman & decoy CSVs
  scripts/deploy_dream_mcp.sh          # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  scripts/agy_bus_dispatcher.py        # Outbound GCS -> agy -p single-flight auto-dispatcher CLI entrypoint
  scripts/install_agy_dispatcher_systemd.sh # Idempotent user-space systemd service installer
  scripts/unbox_xreal_dock.sh          # Non-destructive XREAL VID 0x3318 unboxing & dock readiness script
  firmware/rp2350_tetra_pdm_bridge/    # RP2350 3-lane PIO 5-mic PDM (3.072 MHz->96 kHz) + CIC/chirp DRP-HIL/1.0
  firmware/uno_r4_dreamland_node/      # Arduino UNO R4 WiFi (RA4M1) DRP-HIL/1.0 firmware + LED matrix
  hardware/{gerbers,stl,udev}/         # PCBWay RS-274X Gerber ZIP, watertight STLs, Linux VID 0x3318 udev
  src/dream_mcp/                       # Vendored auth, scrubber, store (+get_blob_metadata), json_strict, server
  src/dreamland/                       # pmel_metrology, quartermaster, hil_digital_twin_v160, agy_dispatcher,
                                       # fab_compiler_drc, xreal_aura_dock, daydream_engine, dream_bus
  docs/dreamland/pmel/                 # 3-Rig GUM budgets, Day-1 XREAL #MG62781 flight plan, Z3 2P0X1 safe first-power runbook
  docs/dreamland/quartermaster/        # Z3-certified HW-02D (repaired), HW-03/PSU & MASTER consolidated bench cart (.md + .json)
  docs/dreamland/                      # Chronicles (VOL-I..V), NOTEBOOK_V9_TO_V163_OMNIBUS.md, NOTEBOOK_V9_TO_V160_OMNIBUS.md, sidecars
  tests/                               # Fast (not deep, <=12.5s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 458 passed, 0 failed, <= 12.5s

# Tier 2 — Deep PMEL GUM/Z3, Quartermaster v1.1, HIL Digital Twin, Agy Dispatcher, Fab Metrology, XREAL, Daydream & RP2350 suite
.venv/bin/pytest -v -m deep             # >= 81 passed, 0 failed, <= 120.0s

# Container protocol, Z3/SciPy parity, PMEL GUM/2P0X1 interlock, Quartermaster v1.1 air-gap & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. Heavy setups and immutable sidecar/ledger loads use `mtime_ns` + BLAKE2b copy-on-write caches and session-scoped `tests/conftest.py` fixtures.
- `test_zero_gra_coupling`, `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness` enforce zero external control-plane imports, PII, PANs, or secrets across all tracked files (including `docs/dreamland/pmel/*`, `docs/dreamland/quartermaster/*`, `.zip` inner Gerber `.GTO`, `.stl` headers, and omnibus docs).

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle & Executed Procurement Spend:** `$0.00` (scale-to-zero compute, dormant Spanner DDL, metadata-only GCS dispatcher polling, hard zero-payment Quartermaster fiduciary air-gap `auto_checkout_permitted == False`).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` and `GRA_MCP_OWNER_PASSCODE`.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`version == "16.3.0"`, `tool_count == 10`, `pmel_v163_ready == true`, `iso_gum_uncertainty_engine_verified == true`, `asme_guardband_abstention_verified == true`, `xreal_day1_flight_plan_generated == true`, `z3_first_power_interlock_verified == true`, `first_power_hazards_caught >= 6`, `quartermaster_v162_ready == true`, `actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == false`, `total_theorems_indexed == 115`, `max_plan_id >= 77`, `scipy_available == true`, `z3_available == true`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. `GET /console` & `GET /console/events?once=true` -> `HTTP 200` (`#pmel-v163-card`, `event: pmel_v163_telemetry`, `#quartermaster-v162-card`).
  4. Authenticated `POST /mcp` `dream(mode='PMEL_METROLOGY', action='PMEL_FIRST_POWER_INTERLOCK')` -> `HTTP 200` (`z3_first_power_interlock_verified == true`, `overlay_mutated == false`).
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.

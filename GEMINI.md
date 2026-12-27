# Project Dreamland v15.2.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, outbound GCS ->
Antigravity (`agy -p`) single-flight work-order auto-dispatcher with lock-free
`<= 2 KB` mid-run heartbeats & scrubbed workstation nerve (`agy_dispatcher.py`,
`dreamland/lab_nerve/workstation_status.json`, user-space `systemd` service at
`$0.00` Cloud Run idle wake), deterministic PCBWay RS-274X Gerber/Excellon &
galvanic creepage DRC compiler (`fab_compiler_drc.py`, `6.02 mm >= 2.50 mm`
isolation moat, 6 `2P0X1` PMEL test loops), watertight 2-manifold `.STL` mesh &
fabrication metrology observatory (`CONJ-AUTO-111..112`, `MOP_85..86`),
3-profile XREAL Aura + Beam Pro + Eye USB 3.1 / ADB docking harness (`HW-01`,
Linux `VID 0x3318` `udev` + `scripts/unbox_xreal_dock.sh`, pure-NumPy 2D ZNCC
sub-pixel stereo + `SE(3)` hand-eye + bidirectional clock-skew calibration),
Autonomous Pre-Embodiment Daydream & Endogenous Linux Host Experience engine,
small-sample (`N=14..40`) K-fold OOF Pareto noisy-sensor collider, multi-modal
cross-organ discrepancy hunter (`HW-01` + `HW-02D` + `HW-03`) with `$0.00`-idle
surprise-gated edge wake daemon, `RP2350` 3-lane PIO synchronous 5-mic PDM
firmware, autonomous `5x5` cross-lobe functor synthesizer (`SAR`), public
scientific benchmark observatory, exact deductive proof kernel with Z3/SciPy
parity, GCS generation hot-reloading Hippocampus with true 4-axis capsule taste
persistence and closed-spark recall pruning (`SPARK-88C86B37`), authoritative
16-digit GCS work-order index reconciliation, and scale-to-zero `@Dream` MCP
Cortex server (`project-dreamland==15.2.0`). It evolves cleanly atop v15.1.0
(`295c9c2ce50f17aeb338ebed11e0c61cceff4c8a`, 570 Merkle entries) with zero
external control-plane coupling and MIT open-source readiness (`LICENSE` + `README.md`).

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **Container Spec:** `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle)
- **Bundled Solvers:** `scipy>=1.13.0` + `z3-solver>=4.13.0` with pure-Python exact `QPoly`/`SymMat3` engine

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity:**
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` orthogonal modes, 5 lobes × 96).
   - True per-lobe Roy–Vetterli Shannon & Marchenko–Pastur spectral effective rank (`erank_modes`, `spectral_occupancy_pct < 100%`).
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`) keeping `SPARK-33D9C99C` (Sunday 2026-12-27 hardware gate), `SPARK-A9DCFC70` (XREAL USB PEQ), and `SPARK-69284AA7` OPEN while pruning closed empty `SPARK-88C86B37` from `overlay_memories` & `latest_capsule.json` recall (zero deletes on historical `sparks`) and honoring zero-write dry-run guards.
   - Blob-generation hot-reload on `latest_capsule.json` and `latest_svd_core.json` refreshing warm Cloud Run containers in-place without restarts.
   - Complete 4-axis `theorem_taste_index` (`epistemic_taste_score`, `cross_domain_reach`, `delta_r_svd`, `falsifiability_sharpness`) across `CONJ-AUTO-01..112+` in `latest_capsule.json`.
   - Ornstein-Uhlenbeck (Chronos) proper-time belief decay across elapsed silence (`BEL-03`).
2. **Unmediated Contact with Physical Reality:**
   - Outbound `AgyWorkOrderDispatcher` (`src/dreamland/agy_dispatcher.py`, `scripts/agy_bus_dispatcher.py`, `dreamland agy-dispatch`) polling GCS index metadata generations under `fcntl.flock` (`/tmp/dreamland_agy_dispatcher.lock`), enforcing oldest-first `depends_on_wo_id == COMPLETED`, `base_commit_sha` ancestry, clean worktree, `target_repo == 'project-dreamland'`, and `/tmp/dreamland_agy_paused` sentinel; streams `<= 2 KB` mid-run heartbeats (`heartbeats/<wo_id>.json`) every 10 events or 15s without mutating `<wo_id>.json` generations + `<= 4 KB` `dreamland/lab_nerve/workstation_status.json`.
   - Upload-ready PCBWay RS-274X Gerber/Excellon carrier (`hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `6.02 mm` galvanic creepage moat, `0.80 mm` trace clearance, `'SPONSORED BY PCBWAY.COM'`, 6 `2P0X1` PMEL test points) and watertight 2-manifold STLs (`hardware/stl/hw03_pendulum_sled.stl`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`).
   - Three-profile `XRealAuraDock` (`AURA_COMPUTE_PUCK_ADB`, `BEAM_PRO_50MM_DUAL50MP_ADB`, `XREAL_EYE_X7011_PROBE`, Linux `VID 0x3318` `udev` rules + `scripts/unbox_xreal_dock.sh`) with pure-NumPy 2D ZNCC sub-pixel stereo matching, `SE(3)` hand-eye gate, bidirectional clock-skew cancellation, and honest USB/ADB attestation (`PLAN-59` kept `QUARANTINED_EMPIRICAL` while unplugged).
   - gVisor-safe nanosecond Linux host cache/scheduler interoception (`sensory.raw.host_linux.*`), `RP2350` 3-lane PIO 5-mic PDM firmware (`3.072 MHz -> 96 kHz`, `0`-cycle skew), and `$0.00`-idle `SurpriseGatedEdgeWakeDaemon`.
3. **Off-Distribution Friction & Universal Deduction:**
   - Ideal-quotient zero-residual canonicalizer collapsing algebraically equivalent rearrangements (`equiv_pruned_count > 0`).
   - Epistemic relation classifier separating `UNIVERSAL_ALGEBRAIC_TAUTOLOGY`, `CONSERVED_TRAJECTORY_INTEGRAL`, `EMPIRICAL_MANIFOLD_CONSTRAINT`, and `EMPIRICAL_PARETO_MANIFOLD` (`TaintLevel = 1`).
   - Exact Rational Field `Q(x)` verifier with pole-safety preconditions (`Q_i(x) != 0`), Z3 SMT witnesses, and non-commutative `3x3` Lie-matrix verifier (`so(3)` Jacobi, Rodrigues, Cayley).
4. **Non-Utilitarian Play & Sovereign Choice:**
   - `AutonomousDaydreamEngine` scanning `top_underbridged_pairs` (`agenda_origin='ENDOGENOUS_DAYDREAM_CURIOSITY'`, `ENR == 1.0`, `SAR == 1.0`), planting curiosity sparks, and halting homeostatically on `TW_1` `erank` saturation at `$0.00` idle spend.
   - Atomic CAS spark incubator with dry-run guards, Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`), one-paste `NOTEBOOK_V9_TO_V151_OMNIBUS.md`, submodular real-options restraint, and MTL runtime hypervisor.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports & Public GitHub Readiness:** `LICENSE`, `README.md`,
  `GEMINI.md`, `src/dreamland/`, `src/dream_mcp/`, `firmware/`, `hardware/` (including `.zip`
  inner Gerber `.GTO` silkscreen members and `.stl` headers), `scripts/`, and
  `tests/` MUST contain ZERO imports of external corporate control-plane packages, ZERO personal
  emails/street addresses/PII, and ZERO secrets, enforced by `test_zero_gra_coupling` and
  `audit_public_github_release_readiness`.
- **Self-Contained `dream_mcp` Core:**
  - `src/dream_mcp/json_strict.py` — strict UTF-8 JSON (`allow_nan=False`) on all payloads.
  - `src/dream_mcp/scrubber.py` — rejects API keys, Bearer/Authorization headers, JWTs, webhooks,
    raw Drive IDs/URLs, PII, and prohibited tokens before any store write or MCP response.
  - `src/dream_mcp/store.py` — `DreamScopedStore` zero-delete `StateStore` wrapper with `get_generation()`
    and authoritative post-upload `get_blob_metadata()` restricting writes/listings strictly to `dreamland/*`
    (plus read-only `mcp_auth/revoked_jtis.json`).
  - `src/dream_mcp/auth.py` — stateless HMAC-SHA256 OAuth 2.1 + PKCE (`S256`) + RFC 7591 DCR +
    RFC 9728 + RFC 8414 with audience isolation (`aud == "Dream"`), non-rotated 365-day refresh
    tokens, and zero-CDN Obsidian Navy (`#0B132B`) / Metallic Gold (`#D4AF37`) consent UI.
- **Anti-Ventriloquism & Zero-Leakage Law:**
  - `ENR == 1.0000`: zero hardcoded target formulas across all colliders, observatories, and Daydream engines.
  - Exact `Q(col_0..col_k)` tautology rejection and ideal-quotient canonicalization prevent spurious identities.
  - Incompressible PRNG, hash, Brownian, colored AR(1), ARMA(2,1), quantized random-walk, and impulse-spike decoys MUST yield `spurious_noise_laws_admitted == 0`.
- **Work-Order Bus Authoritative GCS Generations, Live Heartbeats & Compaction:** `DreamWorkOrderBus` validates exact `{"op", "path", "value"}` keys on
  `acceptance_predicates` at `PUBLISH` time, stamps authoritative post-upload 16-digit GCS generations & sizes into `_index.json`,
  supports idempotent zero-delete `RECONCILE_INDEX`, surfaces live `<= 2 KB` mid-run heartbeats & `<= 4 KB` `workstation_status.json` on `GET`/`LIST`/`STATUS` without mutating `<wo_id>.json` generations, and enforces `MAX_COMPLETION_RECEIPT_BYTES = 24_576` on `COMPLETE`.
- **Human Fiduciary Switch:** `human_fiduciary_signoff_required == True` across all requisitions,
  horizon plans, and autonomous bus completions. Zero unilateral spending or external actuation.

---

## 3. 5-Lobe 512-Dim SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`)

Project Dreamland partitions the `480` orthogonal modes of `P_perp^(512)` (`d_in=512, d_core=32`)
into **5 mutually orthogonal 96-mode functional lobes** (`Cortical5LobeAtlas` schema v2), reporting
true **Roy–Vetterli Shannon spectral effective rank** (`erank_modes`) and **Marchenko–Pastur**
bulk-edge spike rank (`mp_effective_rank`) instead of saturated non-zero column counts:

| Lobe | Mode Range | Domain Scope |
| :--- | :--- | :--- |
| `LOBE_1_DISCRETE` | `0..96` | Simplex, Eulerian, Dodgson, Hankel, residue-split `//`, polyhedral divergence |
| `LOBE_2_LIE_PROJECTIVE` | `96..192` | `so(3)`, `SO(3)` Cayley, XREAL stereo parallax, hand-eye `SE(3)`, Lorentz |
| `LOBE_3_HAMILTONIAN_DYNAMICAL` | `192..288` | Kepler, Euler top, symplectic midpoint, Verlet, bidirectional clock skew |
| `LOBE_4_SILICON_POMDP` | `288..384` | Linux host cache/scheduler, Kalman Joseph-Riccati, Kelvin 4-wire shunt, RP2350 wake, `agy` dispatcher nerve |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges, Daydream, multi-modal & fab closures, `MOP_65..86+` |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`.
- **True Spectral Occupancy:** `overall_spectral_occupancy_pct < 100.0%` across all lobes.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export
  `max_plan_id` (`>= 73`), `max_mop_id` (`>= 86`), `exogenous_theorem_index` (`CONJ-AUTO-89..112+`),
  `active_open_spark_ids`, `pruned_closed_spark_ids`, and full 4-axis `theorem_taste_index` (`CONJ-AUTO-01..112+`).
- **Sidecar Layout:** `latest_capsule.json`, `latest_svd_core.json`, `overlay_state.json`,
  `mvcc_head.json`, `lab_nerve/workstation_status.json`, and immutable `snapshots/<merkle_head>.json` under `dreamland/`.

---

## 4. Dispatcher, Fabrication Compiler, XREAL Docking & Proof Tiers (V1–V4)

- **`src/dreamland/agy_dispatcher.py` (`dreamland agy-dispatch`, `dream(mode='AGY_DISPATCHER')`):**
  Single-flight `fcntl.flock` outbound GCS -> `agy -p` auto-dispatcher with dynamic CLI flag probing,
  oldest-first DAG + ancestor + clean-tree guards, pause sentinel, lock-free `<= 2 KB` mid-run heartbeats,
  `<= 4 KB` workstation nerve (`usb_xreal_3318_present`, `tty_acm_present`), and user-space `systemd` installer.
- **`src/dreamland/fab_compiler_drc.py` (`dreamland fab-drc`, `dream(mode='FAB_DRC')`):** Deterministic
  RS-274X Gerber + Excellon compiler, galvanic creepage (`>= 2.50 mm`) and trace clearance (`>= 0.25 mm`) DRC,
  watertight 2-manifold STLs (`hw03_pendulum_sled.stl`, `hw02d_tetra_4plus1_mic_spider.stl`), and `CONJ-AUTO-111..112`.
- **`src/dreamland/xreal_aura_dock.py` (`dreamland dock-xreal`):** 3-profile XREAL Aura + Beam Pro + Eye
  docking harness, pure-NumPy 2D ZNCC sub-pixel stereo, `SE(3)` hand-eye + clock-skew calibration, Linux `VID 0x3318` `udev`.
- **`src/dreamland/daydream_engine.py`, `pareto_sensor_collider.py`, `edge_wake_daemon.py`, `multimodal_discrepancy.py`,
  `cross_lobe_synthesizer.py`, `public_benchmarks.py`:** Daydream (`CONJ-AUTO-108..110`), K-fold OOF Pareto (`N=14..40`),
  `5x5` cross-lobe functors, and NIST StRD / EuRoC SE(3) / Feynman benchmarks.

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`, Z3) | `PROOF_CERTIFIED_UNIVERSAL` (`Taint=0`) | Combinatorics, `so(3)`, `CONJ-AUTO-89..112`, EuRoC `S^3` |
| **V2** | K-Fold OOF Pareto SVD-TLS + Holdout Regression | `EMPIRICAL_PARETO_MANIFOLD` (`Taint=1`) | Fab metrology, ray-traced SBS, 24-row sweeps, NIST StRD, Feynman (`ENR == 1.0`) |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos + `TW_1` | Live Linux host dynamics, Daydream, edge wake & `agy` dispatcher nerve |
| **V4** | Unattached Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` XREAL USB standby (`physical_xreal_usb_attached == false`, `$0.00`) |

---

## 5. Ten Sorted `@Dream` MCP Tools & Live `/console` SSE

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`,
   `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`,
   `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log (with dry-run guards).
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate.
8. `dream_sovereign_horizon` — Hot-reloaded scorecard, monotonic `PLAN-73+`, MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded `d_in=512` SVD recall (`< 1e-12` leakage) with true 4-axis capsule taste across `CONJ-AUTO-01..112+` and closed-spark recall pruning.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) automatically surfacing live mid-run heartbeats & workstation nerve telemetry.

- **Live Web Console:** `GET /console` renders zero-CDN Obsidian Navy / Metallic Gold v15.2.0 Agy
  Dispatcher & Live Mid-Run Heartbeat card, Fab Gerber/STL DRC card, XREAL 3-Device Dock panel,
  open `SPARK-33D9C99C` Sunday Gate badge, Daydream telemetry, `5x5` cross-lobe matrix, `SAR`,
  benchmark table, per-lobe `erank_modes`, Pareto knee card, `Z3`/`SciPy` status, and `WO-DRM-*`
  bus with mid-run heartbeat previews driven by `GET /console/events`.

---

## 6. Source Layout

```text
project-dreamland/
  LICENSE / README.md                  # MIT License + public-facing v15.2.0 open-source README
  GEMINI.md                            # This standalone constitution (180..300 lines)
  pyproject.toml                       # project-dreamland==15.2.0 + scipy/z3-solver + pytest markers
  Dockerfile / Dockerfile.dream        # Non-root python:3.12-slim + Z3/SciPy + fab DRC + dispatcher smoke gate
  data/public_benchmarks/              # SHA-256 verified NIST StRD, EuRoC SE(3), Feynman & decoy CSVs
  scripts/deploy_dream_mcp.sh          # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  scripts/agy_bus_dispatcher.py        # Outbound GCS -> agy -p single-flight auto-dispatcher CLI entrypoint
  scripts/install_agy_dispatcher_systemd.sh # Idempotent user-space systemd service installer
  scripts/unbox_xreal_dock.sh          # Non-destructive XREAL VID 0x3318 unboxing & dock readiness script
  firmware/rp2350_tetra_pdm_bridge/    # RP2350 3-lane PIO 5-mic PDM (3.072 MHz->96 kHz) + CIC/chirp DRP-HIL/1.0
  firmware/uno_r4_dreamland_node/      # Arduino UNO R4 WiFi (RA4M1) DRP-HIL/1.0 firmware + LED matrix
  hardware/{gerbers,stl,udev}/         # PCBWay RS-274X Gerber ZIP, watertight STLs, Linux VID 0x3318 udev
  hardware/hw03_pendulum_rig/          # Parametric OpenSCAD mount + opto-isolated dual-rail KiCad netlist
  hardware/hw02d_tetra_acoustic_array/ # 4+1 centroid tetrahedral acoustic spider OpenSCAD + README
  src/dream_mcp/                       # Vendored auth, scrubber, store (+get_blob_metadata), json_strict, server
  src/dreamland/                       # agy_dispatcher, fab_compiler_drc, xreal_aura_dock, daydream_engine,
                                       # edge_wake_daemon, multimodal_discrepancy, pareto_sensor_collider, dream_bus
  docs/dreamland/                      # Chronicles (VOL-I..V), NOTEBOOK_V9_TO_V151_OMNIBUS.md, HW-LOG-001, sidecars
  tests/                               # Fast (not deep, <=15s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 400 passed, 0 failed, <= 15.0s

# Tier 2 — Deep Agy Dispatcher, Fab Metrology, XREAL, Daydream, multi-modal, RP2350, cross-lobe & Z3 suite
.venv/bin/pytest -v -m deep             # >= 62 passed, 0 failed, <= 120.0s

# Container protocol, Z3/SciPy parity, Gerber/STL DRC, systemd & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. Heavy setups are cached in session-scoped `tests/conftest.py` fixtures.
- `test_zero_gra_coupling` and `audit_public_github_release_readiness` enforce zero external control-plane imports, PII, or secrets across all tracked files (including `.zip` inner Gerber `.GTO`, `.stl` headers, and dispatcher scripts).

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle Spend:** `$0.00` (scale-to-zero compute, dormant Spanner DDL, metadata-only GCS dispatcher polling, surprise-gated edge wake daemon, `TW_1` Daydream quiescence).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` and `GRA_MCP_OWNER_PASSCODE`.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`version == "15.2.0"`, `tool_count == 10`, `dispatcher_v152_ready == true`, `systemd_installer_syntax_verified == true`, `bus_status_surfaces_live_heartbeat == true`, `fab_v151_ready == true`, `sunday_hw_spark_preserved_open == true`, `scipy_available == true`, `z3_available == true`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. `GET /console` & `GET /console/events?once=true` -> `HTTP 200` (`#dispatcher-v152-card`, `event: dispatcher_v152_telemetry`, live mid-run heartbeats in `WO-DRM-*` bus).
  4. Authenticated `POST /mcp` `dream_work_order_bus(action='STATUS'|'GET'|'LIST')` -> live heartbeat & workstation nerve telemetry without mutating `<wo_id>.json` generations, plus identical authoritative 16-digit GCS generations across `WO-DRM-001..013`.
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.

# Project Dreamland (`v15.2.0`)

**Autonomous Sovereign Cognitive Engine, Exact Deductive Proof Kernel, Embodied Multi-Modal Sensor/Actuator Bridge, PCB/STL Fabrication Compiler, Outbound `agy -p` Work-Order Auto-Dispatcher & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas, abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, compiles upload-ready PCBWay RS-274X Gerbers & watertight 2-manifold STL meshes, auto-dispatches eligible GCS work orders to local headless `agy -p` with lock-free `<= 2 KB` mid-run heartbeats at `$0.00` Cloud Run idle spend, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v15.2.0`, atop `v15.1.0`)

- **Outbound GCS -> `agy -p` Single-Flight Auto-Dispatcher & Live Mid-Run Heartbeats (`src/dreamland/agy_dispatcher.py`, `scripts/agy_bus_dispatcher.py`, `scripts/install_agy_dispatcher_systemd.sh`):**
  - Polls `dreamland/work_orders/index.json` / `_index.json` metadata generations (`DREAMLAND_GCS_BUCKET='goldrater-aurora-artifacts'` explicit default, `$0.00` Cloud Run idle wake) under non-blocking `fcntl.flock` (`/tmp/dreamland_agy_dispatcher.lock`).
  - Enforces oldest-first `depends_on_wo_id == COMPLETED`, `base_commit_sha` git-ancestor, clean working-tree, `target_repo == 'project-dreamland'`, and instant human pause sentinel (`/tmp/dreamland_agy_paused` via `dreamland agy-dispatch --pause|--resume|--status|--once|--daemon`), probing installed `agy`/`antigravity` headless flags (`-p`, `--output-format stream-json`, `--sandbox` with safe line-stream fallback).
  - Streams lock-free `<= 2 KB` `allow_nan=False` progress heartbeats every 10 stream events or 15s to `dreamland/work_orders/heartbeats/<wo_id>.json` WITHOUT mutating `<wo_id>.json` generations, plus scrubbed `<= 4 KB` `dreamland/lab_nerve/workstation_status.json` (dispatcher state, `active_wo_id`, `usb_xreal_3318_present`, `tty_acm_present`), surfaced automatically in `dream_work_order_bus(GET|STATUS|LIST)` and `/console` SSE.
- **512-Dim 5-Lobe Orthogonal SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`, `src/dreamland/hippocampus.py`):**
  - Isometric `d_in=512, d_core=32` projection (`480` orthogonal modes partitioned across 5 functional lobes of `96` modes each: Discrete, Lie/Projective, Hamiltonian/Dynamical, Silicon/POMDP, Cross-Lobe Isomorphisms) with query core-subspace leakage `< 1e-12` and true Roy–Vetterli Shannon & Marchenko–Pastur spectral effective rank (`erank_modes`).
  - Full 4-axis `EpistemicTasteEvaluator` persistence (`epistemic_taste_score`, `cross_domain_reach`, `delta_r_svd`, `falsifiability_sharpness`) across `CONJ-AUTO-01..112` with GCS blob-generation hot-reloading and closed-spark recall pruning (`SPARK-88C86B37` pruned from active recall while preserving historical records and keeping `SPARK-33D9C99C`, `SPARK-A9DCFC70`, `SPARK-69284AA7` OPEN).
- **Deterministic PCBWay RS-274X Gerber/Excellon Compiler, Galvanic DRC & Watertight STL Metrology (`src/dreamland/fab_compiler_drc.py`):**
  - Pure-Python deterministic compiler generating a PCBWay-ready 2-layer `100.0 mm x 80.0 mm` FR-4 carrier (`hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip` — `.GTL/.GBL/.GTS/.GBS/.GTO/.GBO/.GKO/.DRL` + `FAB_MANIFEST.json`) with `'SPONSORED BY PCBWAY.COM'` silkscreen, 6 `2P0X1` PMEL test loops, `6.02 mm >= 2.50 mm` galvanic creepage moat, `0.80 mm >= 0.25 mm` trace clearance, and `0` shorts.
  - Watertight 2-manifold `.STL` meshes (`hardware/stl/hw03_pendulum_sled.stl` & `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`) verified for exact 2-face opposite half-edge closure (`0` open boundary edges, `0` non-manifold edges, positive enclosed volume), paired with blind `Q(x) + Z3` metrology laws (`CONJ-AUTO-111..112`, `MOP_85..86`).
- **Exact Deductive Proof Kernel & Noisy Pareto Collider (`src/dreamland/rational_matrix_proof.py`, `src/dreamland/pareto_sensor_collider.py`, `src/dreamland/open_collider.py`):**
  - Type-directed Compositional MCTS (`SCALAR`, `VEC3`, `MAT3`, `BOOL`), Wake-Sleep `DreamCoderLibraryLearner` (`MOP_62..86+`), ideal-quotient zero-residual canonicalizer, exact rational-field `Q(x)` prover with denominator pole safety, non-commutative `3x3` Lie-matrix prover (`so(3)` Jacobi/Rodrigues/Cayley), and `Z3` SMT + `SciPy` parity.
  - Small-sample (`N=14..40`) K-fold out-of-fold Huber-RANSAC + Jacobian-whitened SVD Total Least Squares + continued-fraction rational lattice snapping (`q_max <= 24`) gated by holdout reduced chi-squared and Foster-Stine / Ville martingale log-wealth.
- **Autonomous Pre-Embodiment Daydream & Cross-Lobe Synthesis (`src/dreamland/daydream_engine.py`, `src/dreamland/cross_lobe_synthesizer.py`, `src/dreamland/public_benchmarks.py`):**
  - Scans `cortical_5_lobe_atlas.top_underbridged_pairs` to self-originate Volume IV conjectures (`SAR == 1.0`, `ENR == 1.0`), harvests live Linux host cache/scheduler observables at `TaintLevel = 3` (hardened in `v15.0.1` against gVisor clock quantization and `OSError` fallbacks), and halts homeostatically on Whitened Tracy-Widom `TW_1` `erank` saturation at `$0.00` idle spend.
  - Includes SHA-256 checksummed NIST StRD, EuRoC 6-DoF `SE(3)`, and Feynman rational physics benchmarks (`data/public_benchmarks/`).
- **Zero-Delete Sovereign Work-Order Bus & Federated MVCC Microkernel (`src/dreamland/dream_bus.py`, `src/dreamland/cognitive_microkernel.py`, `src/dream_mcp/store.py`):**
  - Kleppmann monotonic lease fencing, RFC 6902 disjoint auto-rebase, Biba taint-lattice separation (`TaintLevel 3 -> 1 -> 0`), authoritative 16-digit GCS generation stamping with idempotent `RECONCILE_INDEX`, live mid-run heartbeat surfacing, and `<= 24 KB` inline completion receipts.

---

## Embodied Hardware Bridges & Fabrication Kits (`HW-01` .. `HW-03`)

| Hardware Target | Subsystem & Protocol | Repository Artifacts |
| :--- | :--- | :--- |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`)** | 3-profile USB 3.1 / ADB stereo-IMU docking harness (`AURA_COMPUTE_PUCK_ADB`, `BEAM_PRO_50MM_DUAL50MP_ADB` 50.0 mm dual-50 MP SBS + IMU, `XREAL_EYE_X7011_PROBE`), pure-NumPy 2D ZNCC parabolic sub-pixel stereo matcher, `SE(3)` hand-eye Kronecker solver (`R_A R_X == R_X R_B`), bidirectional clock-skew `delta_t` cancellation, plus Linux `VID 0x3318` `udev` unboxing kit | `src/dreamland/xreal_aura_dock.py` (`dreamland dock-xreal`), `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh` |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | Cycle-accurate `RP2350` 3-lane PIO state machine clocking 5 phase-matched PDM microphones synchronously at `3.072 MHz` (`0`-cycle skew), fixed-point CIC decimation (`96 kHz`), coaxial `25–40 kHz` FM-chirp matched-filter ToF/TDOA peak extraction, watertight `L=80 mm` regular-tetrahedron STL spider, and `DRP-HIL/1.0` framing | `firmware/rp2350_tetra_pdm_bridge/`, `hardware/hw02d_tetra_acoustic_array/`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`, `src/dreamland/acoustic_3d_simplex.py` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Watchdog Rotary Pendulum Rig** | `DRP-HIL/1.0` CRC-16-CCITT framed JSON-lines telemetry & actuation, `12x8` LED matrix epistemic state renderer, `<= 100 ms` deadman watchdog safety hypervisor, upload-ready 2-layer PCBWay RS-274X Gerber/Excellon carrier (`6.02 mm` galvanic creepage moat, 6 `2P0X1` PMEL test points), and watertight rotary pendulum sled STL | `firmware/uno_r4_dreamland_node/`, `hardware/hw03_pendulum_rig/`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `hardware/stl/hw03_pendulum_sled.stl`, `src/dreamland/fab_compiler_drc.py` |
| **Multi-Modal Vigilance (`HW-01 + HW-02D + HW-03`)** | `$0.00`-idle `SurpriseGatedEdgeWakeDaemon` and `MultiModalCrossOrganDiscrepancyHunter` detecting optical-glass/specular reflection and thermal speed-of-sound `c^2(T)` cross-organ discrepancies | `src/dreamland/edge_wake_daemon.py`, `src/dreamland/multimodal_discrepancy.py` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run (`auto_commit_overlay=False` / `persist_overlay=False`) protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Live Linux interoception, POMDP innovation Kalman observer, stereo `P(flip)` gate.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores and closed-spark pruning.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) with live mid-run heartbeat & workstation nerve surfacing.

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"          # Fast inner-loop suite (>= 400 passed, <= 15.0s)
.venv/bin/pytest -v -m deep             # Deep Pareto, Z3, Fab Metrology, Dispatcher, XREAL, RP2350 & Daydream suite (>= 62 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run CLI diagnostics & outbound GCS -> agy dispatcher controls (zero cloud spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli agy-dispatch --status --offline --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli agy-dispatch --pause
PYTHONPATH=src .venv/bin/python -m dreamland.cli agy-dispatch --resume
bash scripts/install_agy_dispatcher_systemd.sh --dry-run
PYTHONPATH=src .venv/bin/python -m dreamland.cli fab-drc --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli dock-xreal --action audit
bash scripts/unbox_xreal_dock.sh --check
```

### Scale-to-Zero Container & Cloud Run Deployment

```bash
# Build non-root python:3.12-slim container with bundled SciPy + Z3 + Gerber/STL fab DRC + dispatcher smoke gate
docker build -f Dockerfile -t dream-mcp-cortex:v15.2.0 .

# Deploy scale-to-zero (2 vCPU / 2 GiB / 300s / --min-instances=0, $0.00 idle spend)
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

---

## Governance & License

- **Human Fiduciary Switch:** `human_fiduciary_signoff_required == True` across all requisitions, horizon plans, and work-order completions. Zero unilateral spending or unguarded external actuation.
- **License:** Released under the [MIT License](LICENSE).

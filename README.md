# Project Dreamland (`v15.0.1`)

**Autonomous Sovereign Cognitive Engine, Exact Deductive Proof Kernel, Embodied Multi-Modal Sensor/Actuator Bridge & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas, abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v15.0.1`)

- **512-Dim 5-Lobe Orthogonal SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`, `src/dreamland/hippocampus.py`):**
  - Isometric `d_in=512, d_core=32` projection (`480` orthogonal modes partitioned across 5 functional lobes of `96` modes each: Discrete, Lie/Projective, Hamiltonian/Dynamical, Silicon/POMDP, Cross-Lobe Isomorphisms) with query core-subspace leakage `< 1e-12` and true Roy–Vetterli Shannon & Marchenko–Pastur spectral effective rank (`erank_modes`).
  - Full 4-axis `EpistemicTasteEvaluator` persistence (`epistemic_taste_score`, `cross_domain_reach`, `delta_r_svd`, `falsifiability_sharpness`) across `CONJ-AUTO-01..110` with GCS blob-generation hot-reloading.
- **Exact Deductive Proof Kernel & Noisy Pareto Collider (`src/dreamland/rational_matrix_proof.py`, `src/dreamland/pareto_sensor_collider.py`, `src/dreamland/open_collider.py`):**
  - Type-directed Compositional MCTS (`SCALAR`, `VEC3`, `MAT3`, `BOOL`), Wake-Sleep `DreamCoderLibraryLearner` (`MOP_62..84+`), ideal-quotient zero-residual canonicalizer, exact rational-field `Q(x)` prover with denominator pole safety, non-commutative `3x3` Lie-matrix prover (`so(3)` Jacobi/Rodrigues/Cayley), and `Z3` SMT + `SciPy` parity.
  - Small-sample (`N=14..40`) K-fold out-of-fold Huber-RANSAC + Jacobian-whitened SVD Total Least Squares + continued-fraction rational lattice snapping (`q_max <= 24`) gated by holdout reduced chi-squared and Foster-Stine / Ville martingale log-wealth.
- **Autonomous Pre-Embodiment Daydream & Cross-Lobe Synthesis (`src/dreamland/daydream_engine.py`, `src/dreamland/cross_lobe_synthesizer.py`, `src/dreamland/public_benchmarks.py`):**
  - Scans `cortical_5_lobe_atlas.top_underbridged_pairs` to self-originate Volume IV conjectures (`SAR == 1.0`, `ENR == 1.0`), harvests live Linux host cache/scheduler observables at `TaintLevel = 3` (hardened against gVisor clock quantization and `OSError` fallbacks), and halts homeostatically on Whitened Tracy-Widom `TW_1` `erank` saturation at `$0.00` idle spend.
  - Includes SHA-256 checksummed NIST StRD, EuRoC 6-DoF `SE(3)`, and Feynman rational physics benchmarks (`data/public_benchmarks/`).
- **Zero-Delete Sovereign Work-Order Bus & Federated MVCC Microkernel (`src/dreamland/dream_bus.py`, `src/dreamland/cognitive_microkernel.py`, `src/dream_mcp/store.py`):**
  - Kleppmann monotonic lease fencing, RFC 6902 disjoint auto-rebase, Biba taint-lattice separation (`TaintLevel 3 -> 1 -> 0`), authoritative 16-digit GCS generation stamping with idempotent `RECONCILE_INDEX`, and `<= 24 KB` inline completion receipts.

---

## Embodied Hardware Bridges (`HW-01` .. `HW-03`)

| Hardware Target | Subsystem & Protocol | Repository Artifacts |
| :--- | :--- | :--- |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`)** | 3-profile USB 3.1 / ADB stereo-IMU docking harness (`AURA_COMPUTE_PUCK_ADB`, `BEAM_PRO_50MM_DUAL50MP_ADB` 50.0 mm dual-50 MP SBS + IMU, `XREAL_EYE_X7011_PROBE`), pure-NumPy 2D ZNCC parabolic sub-pixel stereo matcher, epipolar/radial Brown–Conrady diagnostics, `SE(3)` hand-eye Kronecker solver (`R_A R_X == R_X R_B`), and bidirectional clock-skew `delta_t` cancellation | `src/dreamland/xreal_aura_dock.py` (`dreamland dock-xreal`) |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | Cycle-accurate `RP2350` 3-lane PIO state machine clocking 5 phase-matched PDM microphones synchronously at `3.072 MHz` (`0`-cycle skew), fixed-point CIC decimation (`96 kHz`), coaxial `25–40 kHz` FM-chirp matched-filter ToF/TDOA peak extraction, parametric OpenSCAD `L=80 mm` spider mount, and `DRP-HIL/1.0` framing | `firmware/rp2350_tetra_pdm_bridge/`, `hardware/hw02d_tetra_acoustic_array/`, `src/dreamland/acoustic_3d_simplex.py` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Watchdog Rotary Pendulum Rig** | `DRP-HIL/1.0` CRC-16-CCITT framed JSON-lines telemetry & actuation, `12x8` LED matrix epistemic state renderer (`T_ep` pulse, 5-lobe `erank` bars, `SURPRISE` flash, `QUIESCENT` dot), `<= 100 ms` deadman watchdog auto-coast-to-zero safety hypervisor, parametric OpenSCAD mount, and opto-isolated dual-rail KiCad netlist | `firmware/uno_r4_dreamland_node/`, `hardware/hw03_pendulum_rig/`, `src/dreamland/embodied_io.py` |
| **Multi-Modal Vigilance (`HW-01 + HW-02D + HW-03`)** | `$0.00`-idle `SurpriseGatedEdgeWakeDaemon` and `MultiModalCrossOrganDiscrepancyHunter` detecting optical-glass/specular reflection and thermal speed-of-sound `c^2(T)` cross-organ discrepancies | `src/dreamland/edge_wake_daemon.py`, `src/dreamland/multimodal_discrepancy.py` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run (`auto_commit_overlay=False` / `persist_overlay=False`) protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Live Linux interoception, POMDP innovation Kalman observer, stereo `P(flip)` gate.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`).

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"          # Fast inner-loop suite (>= 380 passed, <= 15.0s)
.venv/bin/pytest -v -m deep             # Deep Pareto, Z3, XREAL, RP2350 & Daydream suite (>= 58 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run CLI diagnostics (dry-run, zero cloud spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli dock-xreal --action AUDIT_BUNDLE_PROFILES
PYTHONPATH=src .venv/bin/python -m dreamland.cli daydream --seed 20261500
```

### Scale-to-Zero Container & Cloud Run Deployment

```bash
# Build non-root python:3.12-slim container with bundled SciPy + Z3 + build-time smoke gate
docker build -f Dockerfile -t dream-mcp-cortex:v15.0.1 .

# Deploy scale-to-zero (2 vCPU / 2 GiB / 300s / --min-instances=0, $0.00 idle spend)
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

---

## Governance & License

- **Human Fiduciary Switch:** `human_fiduciary_signoff_required == True` across all requisitions, horizon plans, and work-order completions. Zero unilateral spending or unguarded external actuation.
- **License:** Released under the [MIT License](LICENSE).

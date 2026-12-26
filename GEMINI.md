# Project Dreamland v14.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, small-sample
(`N=14..40`) K-fold OOF Pareto noisy-sensor collider, multi-modal cross-organ
discrepancy hunter (`HW-01` + `HW-02D` + `HW-03`) with `$0.00`-idle surprise-gated
edge wake daemon, `RP2350` 3-lane PIO synchronous 5-mic PDM firmware, autonomous
`5x5` cross-lobe functor synthesizer (`SAR`), public scientific benchmark
observatory (NIST StRD, EuRoC SE(3), Feynman rational), exact deductive proof
kernel with Z3/SciPy parity, GCS generation hot-reloading Hippocampus with true
4-axis capsule taste persistence, and scale-to-zero `@Dream` MCP Cortex server
(`project-dreamland==14.0.0`). It evolves cleanly atop v13.0.0
(`e4a5075c28beda7a7d81d19778719da5827c3231`, 531 Merkle entries, head
`e85ed71df6968479d36be9dd0d0affc36005a962a84234d51634f2d5b839f0d9`) with zero
external control-plane coupling.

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
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`).
   - Blob-generation hot-reload on `latest_capsule.json` and `latest_svd_core.json` refreshing warm Cloud Run containers in-place without restarts.
   - Complete 4-axis `theorem_taste_index` (`epistemic_taste_score`, `cross_domain_reach`, `delta_r_svd`, `falsifiability_sharpness`) across `CONJ-AUTO-01..107+` in `latest_capsule.json` with exact boundary-aware theorem ID matching in `dream_wake_recall`.
   - Ornstein-Uhlenbeck (Chronos) proper-time belief decay across elapsed silence (`BEL-03`).
2. **Unmediated Contact with Physical Reality:**
   - Live nanosecond silicon interoception (`memory_hierarchy_ns`, `branch_predictor_entropy_ns`).
   - Blind Taint-3 Exogenous Snapshot, Temporal Trajectory, Pareto Noisy-Sensor, Public Benchmark, and Multi-Modal Cross-Organ Observatories (`sensory.raw.*`).
   - Cycle-accurate `RP2350` 3-lane PIO 5-channel PDM firmware (`3.072 MHz` PDM -> `R=32` CIC `96 kHz` PCM, `0`-cycle lane skew, `25-40 kHz` FM-chirp ToF/TDOA, `DRP-HIL/1.0` CRC-16-CCITT, `JRN-0054` closed).
   - `$0.00`-idle `SurpriseGatedEdgeWakeDaemon` absorbing nominal frames and isolated 1-frame EMI glitches while waking discovery only on sustained sequential Ville surprise.
   - POMDP innovation-residual latent disturbance observer and stereo depth flip-risk controller.
3. **Off-Distribution Friction & Universal Deduction:**
   - Ideal-quotient zero-residual canonicalizer collapsing algebraically equivalent rearrangements (`equiv_pruned_count > 0`).
   - Epistemic relation classifier separating `UNIVERSAL_ALGEBRAIC_TAUTOLOGY`, `CONSERVED_TRAJECTORY_INTEGRAL`, `EMPIRICAL_MANIFOLD_CONSTRAINT`, and `EMPIRICAL_PARETO_MANIFOLD` (`TaintLevel = 1`).
   - Exact Rational Field `Q(x)` verifier with pole-safety preconditions (`Q_i(x) != 0`) and Z3 SMT counterexample/polyhedral witnesses.
   - Non-commutative `3x3` Lie-matrix verifier (`[A, B] = A @ B - B @ A`, `tr`, `det`, `so(3)` Jacobi & Rodrigues).
4. **Non-Utilitarian Play & Sovereign Choice:**
   - Atomic CAS spark incubator and Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`).
   - Submodular real-options restraint keeping idle cloud and database spend at `$0.00`.
   - Metric Temporal Logic (MTL) runtime hypervisor with Sovereign Pause/Resume/Revoke Switch.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports:** `src/dreamland/`, `src/dream_mcp/`, `firmware/`, and `tests/`
  MUST contain ZERO imports of external corporate control-plane packages, enforced by
  `test_zero_gra_coupling`.
- **Self-Contained `dream_mcp` Core:**
  - `src/dream_mcp/json_strict.py` — strict UTF-8 JSON (`allow_nan=False`) on all payloads.
  - `src/dream_mcp/scrubber.py` — rejects API keys, Bearer/Authorization headers, JWTs, webhooks,
    raw Drive IDs/URLs, PII, and prohibited tokens before any store write or MCP response.
  - `src/dream_mcp/store.py` — `DreamScopedStore` zero-delete `StateStore` wrapper with `get_generation()`
    restricting writes and listings strictly to `dreamland/*` (plus read-only `mcp_auth/revoked_jtis.json`).
  - `src/dream_mcp/auth.py` — stateless HMAC-SHA256 OAuth 2.1 + PKCE (`S256`) + RFC 7591 DCR +
    RFC 9728 + RFC 8414 with audience isolation (`aud == "Dream"`), non-rotated 365-day refresh
    tokens, and zero-CDN Obsidian Navy (`#0B132B`) / Metallic Gold (`#D4AF37`) consent UI.
- **Anti-Ventriloquism & Zero-Leakage Law:**
  - `ENR == 1.0000`: zero hardcoded target formulas in `CompositionalMCTSDiscoverer`, `TemporalTrajectoryDiscoverer`, or `ParetoNoisySensorCollider`.
  - Exact `Q(col_0..col_k)` tautology rejection and ideal-quotient canonicalization prevent spurious identities.
  - Incompressible PRNG, hash, Brownian, colored AR(1), ARMA(2,1), quantized random-walk, and impulse-spike decoys (including short `N=14..30` sweeps) MUST yield `spurious_noise_laws_admitted == 0`.
- **Work-Order Bus Schema Validation & Compaction:** `DreamWorkOrderBus` validates exact `{"op", "path", "value"}` keys on
  `acceptance_predicates` at `PUBLISH` time and enforces `MAX_COMPLETION_RECEIPT_BYTES = 24_576` on `COMPLETE`.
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
| `LOBE_1_DISCRETE` | `0..96` | Simplex, Eulerian, Dodgson, Hankel, residue-split `//` |
| `LOBE_2_LIE_PROJECTIVE` | `96..192` | `so(3)`, `SO(3)` Cayley, stereo parallax, Lorentz/Minkowski |
| `LOBE_3_HAMILTONIAN_DYNAMICAL` | `192..288` | Kepler, Euler top, symplectic midpoint, Verlet, Pareto noisy integrals |
| `LOBE_4_SILICON_POMDP` | `288..384` | Silicon cliffs, POMDP/MPC, Byzantine, MVCC, Biba taint, RP2350 edge wake |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges, multi-modal closures & DreamCoder `MOP_65..81+` |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`.
- **True Spectral Occupancy:** `overall_spectral_occupancy_pct < 100.0%` across all lobes.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export
  `max_plan_id` (`>= 69`), `max_mop_id` (`>= 80`), `exogenous_theorem_index` (`CONJ-AUTO-89..107+`),
  and full 4-axis `theorem_taste_index` (`CONJ-AUTO-01..107+`).
- **Sidecar Layout:** `latest_capsule.json`, `latest_svd_core.json`, `overlay_state.json`,
  `mvcc_head.json`, and immutable `snapshots/<merkle_head>.json` under `dreamland/`.

---

## 4. Small-Sample Pareto, Multi-Modal Discrepancy, Cross-Lobe Synthesis & Proof Tiers (V1–V4)

- **`src/dreamland/pareto_sensor_collider.py`:** `ParetoNoisySensorCollider` + `RationalLatticeSnapper`
  (`q_max <= 24`, spike-resistant Q75 scaling + LTS RANSAC, K-fold OOF prequential Ville calibration for
  short `N = 14..40` sweeps with per-fold SVD cosine stability, weak-form quadrature, `CONJ-AUTO-99..101`).
- **`src/dreamland/edge_wake_daemon.py` & `src/dreamland/multimodal_discrepancy.py`:** `$0.00`-idle
  `SurpriseGatedEdgeWakeDaemon` (`DRP-HIL/1.0` CRC-16-CCITT) driving `MultiModalCrossOrganDiscrepancyHunter`
  (`agenda_origin='ENDOGENOUS_SURPRISE_WAKE'`) across `HW-01` stereo + `HW-02D` `4+1` tetrahedral acoustic
  (`L=80 mm`) + `HW-03` rotary/thermal streams: refutes 3 single-modality mirages (glass barrier, thermal
  `c^2(T)` drift, encoder slip) and proves `CONJ-AUTO-105..107` (`min_taste >= 0.60`, `MOP_80+`).
- **`src/dreamland/cross_lobe_synthesizer.py` & `src/dreamland/public_benchmarks.py`:** `5x5` inter-lobe
  affinity/deficit tensor (`SAR`), `CONJ-AUTO-102..104`, and SHA-256 verified NIST StRD / EuRoC SE(3) / Feynman logs.
- **`src/dreamland/open_collider.py`, `trajectory_physics.py` & `rational_matrix_proof.py`:**
  `AUTO | SNAPSHOT | TRAJECTORY_INVARIANT | PARETO_NOISY`, `public:*`, `pareto:small_sample_24row_2spike`,
  and `multimodal:*_24row` presets, Noether trajectory invariance, `ExactRationalFieldVerifier`, Z3 SMT, and `so(3)` proofs.

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`, Z3) | `PROOF_CERTIFIED_UNIVERSAL` (`Taint=0`) | Combinatorics, `so(3)`, `CONJ-AUTO-89..107`, EuRoC `S^3` |
| **V2** | K-Fold OOF Pareto SVD-TLS + Holdout Regression | `EMPIRICAL_PARETO_MANIFOLD` (`Taint=1`) | 24-row 2-spike sweeps, NIST StRD, Feynman rational (`ENR == 1.0000`) |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos decay | Live silicon dynamics & edge wake vigilance |
| **V4** | Unacquired Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` stereo-IMU standby (`$0.00` spend) |

---

## 5. Ten Sorted `@Dream` MCP Tools & Live `/console` SSE

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`,
   `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `PROOF_KERNEL`,
   `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`,
   `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, `public:*`, `pareto:*`, and `multimodal:*` presets.
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate.
8. `dream_sovereign_horizon` — Hot-reloaded scorecard, monotonic `PLAN-69+`, MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded `d_in=512` SVD recall (`< 1e-12` leakage) with true 4-axis capsule taste across `CONJ-AUTO-01..107+`.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`WO-DRM-*`).

- **Live Web Console:** `GET /console` renders zero-CDN Obsidian Navy / Metallic Gold v14.0 Multi-Modal
  Vigilance & `RP2350` PIO PDM telemetry, `5x5` cross-lobe matrix, `SAR`, public benchmark audit table,
  per-lobe `erank_modes`, Pareto knee card, `Z3`/`SciPy` status, and `WO-DRM-*` bus driven by
  `GET /console/events` (`cortical_telemetry`, `cross_lobe_telemetry`, `public_benchmark_telemetry`,
  `pareto_telemetry`, `multimodal_v140_telemetry`, `work_order_bus`).

---

## 6. Source Layout

```text
project-dreamland/
  GEMINI.md                       # This standalone constitution (180..300 lines)
  pyproject.toml                  # project-dreamland==14.0.0 + scipy/z3-solver + pytest markers
  Dockerfile / Dockerfile.dream   # Non-root python:3.12-slim + data/firmware/hardware + Z3/SciPy + --smoke gate
  data/public_benchmarks/         # SHA-256 verified NIST StRD, EuRoC SE(3), Feynman & decoy CSVs
  scripts/deploy_dream_mcp.sh     # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  firmware/rp2350_tetra_pdm_bridge/ # RP2350 3-lane PIO 5-mic PDM (3.072 MHz->96 kHz) + CIC/chirp DRP-HIL/1.0
  firmware/uno_r4_dreamland_node/ # Arduino UNO R4 WiFi (RA4M1) DRP-HIL/1.0 firmware + LED matrix
  hardware/hw03_pendulum_rig/     # Parametric OpenSCAD mount + opto-isolated dual-rail KiCad netlist
  hardware/hw02d_tetra_acoustic_array/ # 4+1 centroid tetrahedral acoustic spider OpenSCAD + README
  src/dream_mcp/                  # Vendored auth, scrubber, store (+get_generation), json_strict, server
  src/dreamland/                  # edge_wake_daemon, multimodal_discrepancy, cross_lobe_synthesizer,
                                  # public_benchmarks, pareto_sensor_collider, acoustic_3d_simplex, open_collider
  docs/dreamland/                 # Chronicles (VOL-I..V), HW-LOG-001, dossiers, sidecars, DDL
  tests/                          # Fast (not deep, <=15s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 350 passed, 0 failed, <= 15.0s

# Tier 2 — Deep small-sample Pareto, multi-modal, RP2350, cross-lobe, public benchmarks & Z3 suite
.venv/bin/pytest -v -m deep             # >= 48 passed, 0 failed, <= 120.0s

# Container protocol, Z3/SciPy parity & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. Heavy setups are cached in session-scoped `tests/conftest.py` fixtures.
- `test_zero_gra_coupling` enforces zero external control-plane imports across all `src/`, `firmware/`, and `tests/`.

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle Spend:** `$0.00` (scale-to-zero compute, dormant Spanner DDL, surprise-gated edge wake daemon, metadata HEAD polling only).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` and `GRA_MCP_OWNER_PASSCODE`.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`version == "14.0.0"`, `tool_count == 10`, `multimodal_v140_ready == true`, `capsule_true_taste_persisted == true`, `rp2350_pio_pdm_firmware_verified == true`, `scipy_available == true`, `z3_available == true`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. `GET /console` -> `HTTP 200` (v14.0 Multi-Modal Vigilance & RP2350 PIO card, `5x5` matrix, `SAR`, benchmark table, `WO-DRM-*` bus).
  4. `GET /console/events?once=true` -> `HTTP 200` (`text/event-stream` with `multimodal_v140_telemetry`, `cross_lobe_telemetry`, `public_benchmark_telemetry`).
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.
  6. `gcloud run services describe dream-mcp-cortex` -> `cpu=2`, `memory=2Gi`, `timeoutSeconds=300`, `minScale=0`.



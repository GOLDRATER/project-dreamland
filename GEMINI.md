# Project Dreamland v10.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, compositional scientific
discovery collider, exact deductive proof kernel, and scale-to-zero `@Dream` MCP Cortex
server (`project-dreamland==10.0.0`). It evolves cleanly atop v9.0.0
(`9a8d8eda025dae9e5ebb0ad5eb488f6c5e5299fe`, 469 Merkle entries, head
`c17d70f0b5ba50ff4702966a83a012ffaa50f1f92571a27e455c185ff2fe885b`) with zero external
control-plane coupling.

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **Container Spec:** `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle)

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity:**
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` orthogonal null-space modes, 5 lobes x 96).
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`).
   - Ornstein-Uhlenbeck (Chronos) proper-time belief decay across elapsed silence (`BEL-03`).
   - Whitened Tracy-Widom (`TW_1`) velocity-increment homeostasis against rank collapse.
2. **Unmediated Contact with Physical Reality:**
   - Live nanosecond silicon interoception (`memory_hierarchy_ns`, `branch_predictor_entropy_ns`).
   - Blind Taint-3 Exogenous Scientific Observatory (`sensory.raw.benchmarks.*`) over Kepler, Euler, and Lorentz trajectories.
   - POMDP innovation-residual latent disturbance observer and stereo depth flip-risk controller.
   - Empirical Byzantine fault isolator preserving `>= 0.95` recall under dual-sensor attacks.
3. **Off-Distribution Friction & Universal Deduction:**
   - Six-Gate Clean-Room Bicameral Crucible (Explorer <-> Skeptic <-> Oracle).
   - Exact Rational Field `Q(x)` verifier with pole-safety preconditions (`Q_i(x) != 0`).
   - Non-commutative `3x3` Lie-matrix verifier (`[A, B] = A @ B - B @ A`, `tr`, `det`, `so(3)` Jacobi & Rodrigues).
   - Same-cycle Failure-Residual Alchemy (`0` unmined tombstones across every Volume II refutation).
4. **Non-Utilitarian Play & Sovereign Choice:**
   - Atomic CAS spark incubator and Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`).
   - Submodular real-options restraint keeping idle cloud and database spend at `$0.00`.
   - Metric Temporal Logic (MTL) runtime hypervisor with Sovereign Pause/Resume/Revoke Switch.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports:** `src/dreamland/`, `src/dream_mcp/`, and `tests/`
  MUST contain ZERO imports of external corporate control-plane packages, enforced by
  `test_zero_gra_coupling`.
- **Self-Contained `dream_mcp` Core:**
  - `src/dream_mcp/json_strict.py` — strict UTF-8 JSON (`allow_nan=False`) on all payloads.
  - `src/dream_mcp/scrubber.py` — rejects API keys, Bearer/Authorization headers, JWTs, webhooks,
    raw Drive IDs/URLs, and prohibited tokens before any store write or MCP response.
  - `src/dream_mcp/store.py` — `DreamScopedStore` zero-delete `StateStore` wrapper restricting
    writes and listings strictly to `dreamland/*` (plus read-only `mcp_auth/revoked_jtis.json`).
  - `src/dream_mcp/auth.py` — stateless HMAC-SHA256 OAuth 2.1 + PKCE (`S256`) + RFC 7591 DCR +
    RFC 9728 + RFC 8414 with audience isolation (`aud == "Dream"`), non-rotated 365-day refresh
    tokens, and zero-CDN Obsidian Navy (`#0B132B`) / Metallic Gold (`#D4AF37`) consent UI.
- **Anti-Ventriloquism & Zero-Leakage Law:**
  - `ENR == 1.0000`: zero hardcoded target formulas in `CompositionalMCTSDiscoverer`.
  - Exact `Q(col_0..col_k)` tautology rejection prevents algebraic identities from passing on noise.
  - Incompressible PRNG / hash / chaotic decoys MUST yield `spurious_noise_laws_admitted == 0`.
- **Human Fiduciary Switch:** `human_fiduciary_signoff_required == True` across all requisitions,
  horizon plans, and autonomous bus completions. Zero unilateral spending or external actuation.

---

## 3. 5-Lobe 512-Dim SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`)

Project Dreamland v10.0 partitions the `480` orthogonal modes of `P_perp^(512)` (`d_in=512, d_core=32`)
into **5 mutually orthogonal 96-mode functional lobes** (`Cortical5LobeAtlas`):

| Lobe | Mode Range | Domain Scope |
| :--- | :--- | :--- |
| `LOBE_1_DISCRETE` | `0..96` | Simplex, Eulerian, Dodgson, Hankel, residue-split `//` |
| `LOBE_2_LIE_PROJECTIVE` | `96..192` | `so(3)`, `SO(3)` Cayley, stereo parallax, Lorentz/Minkowski |
| `LOBE_3_HAMILTONIAN_DYNAMICAL` | `192..288` | Kepler orbits, asymmetric Euler top, energy/momentum laws |
| `LOBE_4_SILICON_POMDP` | `288..384` | Silicon cliffs, POMDP/MPC, Byzantine, MVCC, Biba taint |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges & DreamCoder `MOP_65+` macros |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export
  `max_plan_id` (`>= 63`) and `max_mop_id` (`>= 67`) so `dream_sovereign_horizon` increments
  `PLAN-64+` without `PLAN-55` drift.
- **Sidecar Layout:** `latest_capsule.json`, `latest_svd_core.json`, `overlay_state.json`,
  `mvcc_head.json`, and immutable `snapshots/<merkle_head>.json` under `dreamland/`.

---

## 4. Compositional MCTS, Wake-Sleep Learner & Proof Hierarchy (Tiers V1–V4)

- **`src/dreamland/open_collider.py`:** `CompositionalMCTSDiscoverer` performs type-directed
  (`SCALAR`, `VEC3`, `MAT3`, `BOOL`) PUCT search guided by 512-dim SVD eigen-priors, equivalence-
  class pruning, exact `Fraction` RREF null-space solving, and 100% holdout validation.
  `DreamCoderLibraryLearner` crystallizes recurring high-compression subtrees into `MOP_65+`.
- **Monotonic MOP Repair:** Re-indexes colliding v9.0 kinematic `MOP_45..47` operators to
  `MOP_62..64` cleanly while preserving v6.0/v6.1 `MOP_45..47` (`mop_id_monotonicity_repaired == True`).
- **`src/dreamland/rational_matrix_proof.py`:**
  - `ExactRationalFieldVerifier`: proves `P1(x)/Q1(x) == P2(x)/Q2(x)` over `Q(x)` by exact
    cross-multiplication with explicit pole-safety guards `Q_i(x) != 0` and optional `z3` cross-check.
  - `MatrixLieProofVerifier`: exact non-commutative `3x3` matrix ring `M_3(Q[x])` / `M_3(Q(x))`,
    proving universal `so(3)` Jacobi, cubic Rodrigues, commutator closure, and Cayley orthogonality.
- **`src/dreamland/exogenous_observatory.py`:** Anonymous `col_0..col_k` trajectories ingested
  strictly at `TaintLevel = 3` (`sensory.raw.benchmarks.*`). Proves `CONJ-AUTO-89+` (Kepler, Euler,
  Lorentz; `taste_score >= 0.55`, `100%` mutant kill) promoted across Biba gate to `TaintLevel = 0`,
  refutes `>= 3` physical mirages in Volume II, and abstains on all noise decoys (`spurious == 0`).

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`) | `PROOF_CERTIFIED_UNIVERSAL` | Combinatorics, `so(3)`, rational Kepler/Lorentz |
| **V2** | Exact Rational Regression + Holdout | Exact `Fraction` fit + `100%` mutant kill | Blind MCTS discovery (`ENR == 1.0000`) |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos decay | Live silicon dynamics |
| **V4** | Unacquired Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` stereo-IMU standby (`$0.00` spend) |

---

## 5. Ten Sorted `@Dream` MCP Tools & Live `/console` SSE

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`,
   `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `PROOF_KERNEL`,
   `BLIND_ASSAY`, `OPEN_COLLIDER`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log.
6. `dream_open_collider` — Blind Taint-3 compositional MCTS tabular invariant discovery + 5-lobe atlas.
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate.
8. `dream_sovereign_horizon` — Live capsule-hydrated scorecard, monotonic `PLAN-63+`, MTL Pause Switch.
9. `dream_wake_recall` — Read-only `d_in=512` SVD null-space recall (`< 1e-12` leakage) & overlay merge.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`WO-DRM-*`).

- **Live Web Console:** `GET /console` renders zero-CDN Obsidian Navy / Metallic Gold 5-lobe
  occupancy bars and `WO-DRM-*` bus status driven by `GET /console/events` (`text/event-stream`).

---

## 6. Source Layout

```text
project-dreamland/
  GEMINI.md                       # This standalone constitution (180..300 lines)
  pyproject.toml                  # project-dreamland==10.0.0 + two-tier pytest markers
  Dockerfile                      # Non-root python:3.12-slim + 10-tool --smoke gate
  .agent/workflows/work-order.md  # Standardized /work-order lifecycle for WO-DRM-*
  scripts/deploy_dream_mcp.sh     # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  src/dream_mcp/                  # Vendored auth, scrubber, store, json_strict, server + /console
  src/dreamland/                  # open_collider, rational_matrix_proof, exogenous_observatory,
                                  # cortical_512 (5-lobe), spatial_kinematics, dream_bus, autonomy
  docs/dreamland/                 # Chronicles (VOL-I..V), sidecars, provenance manifest, DDL
  tests/                          # Fast (not deep, <=15s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 250 passed, 0 failed, <= 15.0s

# Tier 2 — Deep exogenous Taint-3 dynamical, Q(x) & Lie-matrix stress suite
.venv/bin/pytest -v -m deep             # >= 10 passed, 0 failed, <= 120.0s

# Container protocol & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. Heavy setups are cached in session-scoped `tests/conftest.py` fixtures.
- `test_zero_gra_coupling` enforces zero external control-plane imports across all `src/` and `tests/`.
- Opt-in `< 1 KB` progress heartbeats fire only when `DREAMLAND_ACTIVE_WO_ID` is set.

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle Spend:** `$0.00` (scale-to-zero compute, dormant Spanner DDL, metadata HEAD polling only).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` / `DREAM_MCP_MASTER_KEY` and
  `GRA_MCP_OWNER_PASSCODE` / `DREAM_MCP_OWNER_PASSCODE`. Never commit secrets or `.env` files.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`tool_count == 10`, `lobe_count == 5`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. `GET /console` -> `HTTP 200` (5-lobe occupancy & `WO-DRM-*` bus).
  4. `GET /console/events?once=true` -> `HTTP 200` (`text/event-stream`).
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.
  6. `gcloud run services describe dream-mcp-cortex` -> `cpu=2`, `memory=2Gi`, `timeoutSeconds=300`, `minScale=0`.

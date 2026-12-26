# Project Dreamland v9.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, exact deductive proof kernel,
and scale-to-zero `@Dream` MCP Cortex server (`project-dreamland==9.0.0`). It spins out from
its v8.1 baseline (`5cc945ac1160bac5f8e1221f4c50c00c0ea6a980`, 458 Merkle entries, head
`40790d840917c53a05077a21ae7385b0a5fd5ae4defa3963221fcc5f0b19e92a`) with zero external
control-plane coupling.

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **Container Spec:** `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle)

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity:**
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` orthogonal null-space modes).
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`).
   - Ornstein-Uhlenbeck (Chronos) proper-time belief decay across elapsed silence (`BEL-03`).
   - Whitened Tracy-Widom (`TW_1`) velocity-increment homeostasis against rank collapse.
2. **Unmediated Contact with Physical Reality:**
   - Live nanosecond silicon interoception (`memory_hierarchy_ns`, `branch_predictor_entropy_ns`).
   - Vibration-tolerant physical-function-oracle (PFO) probing and continuous world models.
   - POMDP innovation-residual latent disturbance observer and stereo depth flip-risk controller.
   - Empirical Byzantine fault isolator preserving `>= 0.95` recall under dual-sensor attacks.
3. **Off-Distribution Friction & Universal Deduction:**
   - Six-Gate Clean-Room Bicameral Crucible (Explorer ↔ Skeptic ↔ Oracle):
     - Gate 0: Cave-Wall quarantine and taint isolation
     - Gate 1: Non-vacuity check on precondition domains
     - Gate 2: AST-boundary & piecewise-polyhedral SMT falsifier
     - Gate 3: 100% single-point AST mutant kill (`mutant_kill_ratio == 1.0`)
     - Gate 4: Foster-Stine online martingale MDL governor
     - Gate 5: Spectral Rank-Innovation & Earned Epistemic Taste `T(phi)` hurdle
   - Same-cycle Failure-Residual Alchemy (`0` unmined tombstones across every Volume II refutation).
4. **Non-Utilitarian Play & Sovereign Choice:**
   - Atomic CAS spark incubator (`dreamland/live_overlay/overlay_state.json`).
   - Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`).
   - Submodular real-options restraint keeping idle cloud and database spend at `$0.00`.
   - Metric Temporal Logic (MTL) runtime hypervisor with Sovereign Pause/Resume/Revoke Switch.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports:** `src/dreamland/` and `src/dream_mcp/` (and `tests/`)
  MUST contain ZERO imports of external corporate control-plane packages. Enforced continuously
  by the AST import-firewall test `test_zero_gra_coupling`.
- **Self-Contained `dream_mcp` Core:**
  - `src/dream_mcp/json_strict.py` — strict UTF-8 JSON (`allow_nan=False`) on all payloads.
  - `src/dream_mcp/scrubber.py` — rejects API keys, Bearer/Authorization headers, JWTs, webhooks,
    raw Drive IDs/URLs, and prohibited tokens before any store write or MCP response.
  - `src/dream_mcp/store.py` — `DreamScopedStore` zero-delete `StateStore` wrapper restricting
    writes and listings strictly to `dreamland/*` (plus read-only `mcp_auth/revoked_jtis.json`).
  - `src/dream_mcp/auth.py` — stateless HMAC-SHA256 OAuth 2.1 + PKCE (`S256`) + RFC 7591 DCR +
    RFC 9728 + RFC 8414 with audience isolation (`aud == "Dream"`), non-rotated 365-day refresh
    tokens, and zero-CDN Obsidian Navy (`#0B132B`) / Metallic Gold (`#D4AF37`) consent screen.
- **Anti-Ventriloquism & Zero-Leakage Law:**
  - `ENR == 1.0000` enforced by `AutonomyTelemetryAuditor` (zero AST bigram / token 3-gram
    overlap between task prompt spans and newly admitted theorem ASTs).
  - Frozen-solver locks (`proposer.py`, `collider.py`, `proof_kernel.py`) hash both raw bytes
    and canonical AST dumps; blind exogenous assays must preserve identical hashes.
  - Incompressible PRNG / hash-noise decoys MUST yield `spurious_noise_laws_admitted == 0`.
- **Human Fiduciary Switch:** `human_fiduciary_signoff_required == True` across all requisitions,
  horizon plans, and autonomous bus completions. Zero unilateral spending or external actuation.

---

## 3. Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus

Project Dreamland v9.0 lifts the persisted v8.1 `d_in=128, d_core=12` SVD core isometrically into
`d_in=512, d_core=32` (`480` orthogonal null-space modes) via `IsometricCorticalExpander`
(`src/dreamland/cortical_512.py`):

- **Block-Diagonal Core Embedding:**
  `U_core_512 = diag(U_core_128, U_new_384x20)` satisfying `||U_core_512.T @ U_core_512 - I_32||_F < 1e-13`.
- **Historical Invariance:**
  - `B_512_hist = [B_128; 0_{384 x r}]`, `A_512_hist = [A_128, 0_{r x 384}] @ P_perp_512`.
  - `E_512 = [E_128; 0_{384 x 24}]`.
  - Singular values and waking recall scores for all v1.0..v8.1 entries remain invariant (`< 1e-12`).
- **Orthogonal Plasticity:**
  - New v9.0 3D kinematic modes reside in the orthogonal `364`-mode expansion of `Im(P_perp_512)`.
  - `||W_perp_512 @ U_core_512||_F < 1e-11` (`isometric_embedding_drift_fro < 1e-11`).
  - Query null-space leakage `||U_core_512.T @ q_perp||_2 < 1e-12`.
  - Effective SVD rank progresses from `58` (v8.1) to `>= 60` (`61` at v9.0 spin-out).
- **Sidecar Layout:**
  - `dreamland/hippocampus/latest_capsule.json` — hash-chained `WakeIntuitionCapsule`
  - `dreamland/hippocampus/latest_svd_core.json` — `d_in=512, d_core=32` SVD factors + index
  - `dreamland/live_overlay/overlay_state.json` — live atomic CAS overlay CRDT
  - `dreamland/microkernel/mvcc_head.json` — federated MVCC slot heads & fencing high-water marks
  - `dreamland/snapshots/<merkle_head>.json` — immutable DRP/5.0 full epoch snapshots

---

## 4. Mathematical Proof Hierarchy (Tiers V1–V4) & 3D `so(3)` Grammar

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x_1..x_k]` & Polyhedral SMT) | `PROOF_CERTIFIED_UNIVERSAL`, `diff == 0` over all `Z^k` | Binomial, Eulerian, Dodgson, residue-split `//`, 3D `so(3)` & stereo |
| **V2** | Exact Rational Regression + Out-of-Sample Holdout | Exact `fractions.Fraction` fit + `100%` mutant kill | Endogenous blind discovery (`ENR == 1.0000`, `0` noise admitted) |
| **V3** | Empirical Martingale World Models | Foster-Stine alpha-wealth + `BEL-03` Chronos decay | Live silicon latency/entropy/vibration dynamics (12 empirical laws) |
| **V4** | Unacquired Physical Sensors (`QUARANTINED_EMPIRICAL`) | Strict quarantine until physical burst hardware arrives | `PLAN-59` physical stereo-IMU burst standby (`$0.00` spend) |

### 3D Spatial & Kinematic Proof Primitives (`src/dreamland/spatial_kinematics.py`)

- **Euclidean Vector Algebra:** `VEC3_dot`, `VEC3_norm_sq`, `VEC3_cross_x/y/z` over `Z^3`.
- **Lie Algebra `so(3)` Hat Map:** `SO3_hat_x/y/z` encoding skew-symmetric action `[w]_x v`.
- **Cayley-Rodrigues Rotation Numerators:** `SO3_cayley_den` and `SO3_cayley_num_x/y/z`
  enabling exact polynomial verification of `SO(3)` norm conservation and orthogonality over `Z^k`
  without floating-point drift or small-angle linearization errors.
- **Pinhole Stereo Triangulation:** `STEREO_disp_px`, `STEREO_triang_prod`,
  `STEREO_parallax_diff_num` capturing exact inverse-disparity cross-invariants.
- **Analytical Error Handling:** `dream(mode="PROOF_KERNEL")` returns structured
  `REJECTED_SANDBOX_OR_SYNTAX` payloads on `SandboxViolation` or `ValueError` (zero HTTP 500s).

---

## 5. Federated MVCC Cognitive Microkernel (`src/dreamland/cognitive_microkernel.py`)

- **Optimistic Concurrency:** Atomic GCS `if_generation_match` with zero deletes.
- **RFC 6902 Disjoint Auto-Rebase:** Concurrent non-overlapping JSON patches rebase cleanly;
  overlapping key writes and array-index shifts abort deterministically with `MVCC_CONFLICT`.
- **Kleppmann Monotonic Fencing Tokens:** Stale session leases fail closed with
  `STALE_FENCING_TOKEN` to neutralize zombie writers across distributed surfaces.
- **Biba 4-Level Taint Lattice:** Prevents `UNTRUSTED_WEB` / `EXOGENOUS_BENCHMARK` (Taint-3)
  data from mutating high-integrity `core.*` or `exec.*` namespaces without passing the
  `TAINT_SANITIZATION_GATE` (deductive proof certification).
- **Content-Addressed Offload:** Payloads `> 32 KiB` offload automatically to gzipped SHA-256
  blobs under `dreamland/microkernel/cas/<sha256>.json.gz` (`$0.00` dormant Spanner DDL).
- **Causal Diamond Replay:** Tracks DAG causality across forked cognitive frames for deterministic
  replay and verification.

---

## 6. Nine Sorted `@Dream` MCP Tools & Sovereign Work-Order Bus

`src/dream_mcp/server.py` exposes exactly **9 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`,
   `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `PROOF_KERNEL`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room Explorer-Skeptic-Oracle verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — MVCC leases, fencing tokens, RFC 6902 rebase, taint, and CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log.
6. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate.
7. `dream_sovereign_horizon` — Live capsule-hydrated scorecard, Chronos tension, MTL Pause Switch.
8. `dream_wake_recall` — Read-only `d_in=512` SVD null-space recall (`< 1e-12` leakage) & overlay merge.
9. `dream_work_order_bus` — Sovereign `@Dream` work-order bus confined to `dreamland/work_orders/*`
   (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`; genesis anchor `WO-DRM-001-STANDALONE-CORTEX-V90`).

### Sovereign Bus Rules (`src/dreamland/dream_bus.py`)

- All work orders live strictly under `dreamland/work_orders/<wo_id>.json` with index `_index.json`
  and heartbeats under `dreamland/work_orders/heartbeats/<wo_id>.json`.
- Zero deletes: completions update in-place via atomic `if_generation_match`.
- Every `COMPLETED` transition with `acceptance_predicates` runs RFC 6901 strict-typed
  pre-flight validation (`True != 1`).
- Heartbeat `cycle_id` values always normalize to a single `LEASE-<id>` prefix.

---

## 7. Source Layout

```text
project-dreamland/
  GEMINI.md                       # This standalone constitution (180..300 lines)
  pyproject.toml                  # project-dreamland==9.0.0 + two-tier pytest markers
  Dockerfile                      # Non-root python:3.12-slim + 9-tool --smoke gate
  .agent/workflows/work-order.md  # Standardized /work-order lifecycle for WO-DRM-*
  scripts/deploy_dream_mcp.sh     # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  src/dream_mcp/                  # Vendored auth, scrubber, store, json_strict, server
  src/dreamland/                  # Cognitive engine, cortical_512, spatial_kinematics,
                                  # dream_bus, proof_kernel, blind_assay, microkernel, journals
  docs/dreamland/                 # Chronicles (VOL-I..V), sidecars, provenance manifest, DDL
  tests/                          # Fast (not deep, <=15s) + @pytest.mark.deep (<=120s)
```

---

## 8. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 235 passed, 0 failed, <= 15.0s

# Tier 2 — Deep exogenous Taint-3 dynamical & polyhedral stress suite
.venv/bin/pytest -v -m deep             # >= 3 passed, 0 failed, <= 120.0s

# Container protocol & 9-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. All heavy journal/SVD/assay setups are cached in `tests/conftest.py`.
- Opt-in `< 1 KB` progress heartbeats fire only when `DREAMLAND_ACTIVE_WO_ID` is set.
- `test_zero_gra_coupling` enforces zero external control-plane imports across all `src/` and `tests/`.

---

## 9. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle Spend:** `$0.00` (scale-to-zero compute, dormant Spanner DDL, metadata HEAD polling only).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` / `DREAM_MCP_MASTER_KEY` and
  `GRA_MCP_OWNER_PASSCODE` / `DREAM_MCP_OWNER_PASSCODE`. Never commit secrets or `.env` files.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`tool_count == 9`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. Unauthenticated `POST /mcp` -> `HTTP 401`.
  4. `gcloud run services describe dream-mcp-cortex` -> `cpu=2`, `memory=2Gi`, `timeoutSeconds=300`, `minScale=0`.

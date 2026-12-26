---
description: Standardized /work-order lifecycle for standalone Project Dreamland v9.0 (@Dream MCP Cortex & WO-DRM-*)
---

# `/work-order` Autonomous Execution Workflow (`project-dreamland==9.0.0`)

Standardizes sovereign `WO-DRM-*` work-order hydration, zero-coupling AST firewall verification,
frozen-solver anti-ventriloquism checks, two-tier pytest execution with opt-in heartbeats,
RFC 6901 acceptance pre-flight validation, and scale-to-zero Cloud Run synchronization.

## 1. Hydrate Work Order (`dreamland/work_orders/*`)
- Pull the target order from `DreamWorkOrderBus` (`dream_work_order_bus(action="GET", wo_id="latest_pending")` or explicit `WO-DRM-*`) under `gs://goldrater-aurora-artifacts/dreamland/work_orders/`.
- Record exact `generation`, `target_repo`, `files_in_scope`, and `payload.drp_frame.acceptance_predicates`.
- Verify `DreamScopedStore` enforces zero deletes and confines all writes/listings strictly to `dreamland/`.

## 2. Zero-Coupling, Track Hygiene & Anti-Ventriloquism Pre-Check
- Verify `test_zero_gra_coupling` passes: ZERO external control-plane imports in `src/` or `tests/`, and `GEMINI.md` line count strictly inside `[180, 300]`.
- Confirm strict `allow_nan=False` JSON, `scrub_payload()` compliance, `$0.00` idle Cloud Run / dormant Spanner spend, and `human_fiduciary_signoff_required == True`.
- When running blind or kinematic discovery assays, verify frozen solver hashes and `spurious_noise_laws_admitted == 0` with `ENR == 1.0000`.
- Keep `PLAN-59` physical stereo-IMU standby strictly in Tier V4 `QUARANTINED_EMPIRICAL`.

## 3. Two-Tier Pytest Protocol with Opt-In Heartbeats
- Default inner loop: `.venv/bin/pytest -m "not deep"` MUST pass `>= 235` checks in `<= 15.0s` (`0` failed, `0` skipped).
- Deep stress tier: `.venv/bin/pytest -v -m deep` runs long-horizon exogenous Taint-3 (`sensory.raw.benchmarks.*`) dynamical and polyhedral stress checks in `<= 120.0s`.
- Set `DREAMLAND_ACTIVE_WO_ID=<wo_id>` only when emitting live `< 1 KB` `PYTEST_LOOP` heartbeats to `dreamland/work_orders/heartbeats/<wo_id>.json` (normalized single-prefix `LEASE-<id>` via `normalize_lease_cycle_id`).

## 4. Deterministic Acceptance Predicate Pre-Flight & `d_in=512` Verification
- Run `evaluate_acceptance_predicates(metrics, predicates)` before every `COMPLETE` transition (`True != 1` strict typing).
- Verify isometric `d_in=512, d_core=32` (`480` null-space modes) invariants: `||U_core_512.T @ U_core_512 - I_32||_F < 1e-13`, `||W_perp_512 @ U_core_512||_F < 1e-11`, and waking query leakage `< 1e-12`.
- Confirm `DRP/5.0` inline delta envelopes remain `<= 24,576` bytes with `<= 8,192`-byte `repo_api_manifest`.

## 5. Commit, Tag & Redeploy `dream-mcp-cortex` (`2 vCPU / 2 GiB / 300s / min-instances=0`)
- Run `PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke` (9 sorted tools, `DREAM_RESOURCE_NAME == "Dream"`).
- Sync `dreamland/hippocampus/`, `dreamland/live_overlay/overlay_state.json`, `dreamland/snapshots/`, and `dreamland/work_orders/` to `gs://goldrater-aurora-artifacts`.
- Deploy via `SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh` (`--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --cpu-throttling`).
- Verify `GET /health` (`HTTP 200`, `tool_count == 9`), `GET /.well-known/oauth-protected-resource/mcp` (`HTTP 200`, `resource_name == "Dream"`), and unauthenticated `POST /mcp` (`HTTP 401`).
- Record completion receipt atomically via `dream_work_order_bus(action="COMPLETE", ...)` with exact `expected_generation`.

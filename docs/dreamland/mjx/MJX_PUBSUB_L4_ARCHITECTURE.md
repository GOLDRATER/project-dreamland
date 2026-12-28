# Project Dreamland v17.0.0 — DeepMind MuJoCo XLA (MJX + JAX) CAD Digital Twin, Outbound Cloud Pub/Sub & Fiduciary-Gated Cloud Run Sleep Jobs

- **Work Order / Plan:** `WO-DRM-020` / `PLAN-80` (`synthetic_physics_churn_frozen=True`, `115` theorems frozen, `MOP_01..89`, `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`, `$0.00` executed & idle spend)
- **Manifests Verified:** `True` (`Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `scripts/deploy_dream_sleep_job.sh`, `scripts/setup_pubsub_bus_notifications.sh`)
- **Outbound Pub/Sub Streaming Pull:** `fallback_verified=True`, `inbound_ports_opened=0`, `fallback_poll_interval_s=15.0`
- **Z3 Fiduciary Gate:** `traps_caught=7/7`, `z3_python_parity_100pct=True`, `human_fiduciary_signoff_required=True`, `actual_spend_executed_usd=0.0`

## 1. Two-Tier Container Architecture (Lean HTTP CPU vs Dedicated Batch MJX/L4)

- **HTTP MCP Cortex (`Dockerfile` / `Dockerfile.dream`):** Lean `python:3.12-slim` CPU image (`2 vCPU / 2 GiB / --min-instances=0`, `$0.00` idle spend, zero multi-GB CUDA/XLA bloat) serving all 10 sorted `@Dream` MCP tools plus live `/console` SSE telemetry.
- **Batch Sleep Jobs (`Dockerfile.dream_job_l4` + `infra/cloud_run_job_l4.yaml`):** Isolated batch container setting `XLA_PYTHON_CLIENT_PREALLOCATE=false` and invoking `python3 -m dreamland.cli sleep-job --action run-batch --json` under `--profile cpu-free` (GCP 240,000 vCPU-s / 450,000 GiB-s monthly free tier) or fiduciary-gated `--profile gpu-l4` (`--gpu=1 --gpu-type=nvidia-l4 --cpu=4 --memory=16Gi --no-gpu-zonal-redundancy --max-retries=0 --task-timeout=900s`).

## 2. Outbound NAT-Safe Cloud Pub/Sub Streaming Pull Nerve

- Subscribes outbound over TLS 443 (`0` inbound ports opened) to GCS `OBJECT_FINALIZE` notifications under prefix `dreamland/work_orders/`.
- Enforces deterministic SHA-256 event deduplication, strict monotonic per-object generation ordering (`gen > last_processed_generation`), a `<= 10 GiB/mo` free-tier payload cap, and automatic graceful fallback to `15.0s` GCS metadata HEAD polling when Pub/Sub is absent or offline.

## 3. Z3 Fiduciary Air-Gap & Safety Interlock (7/7 Sabotage Traps Blocked)

| Trap ID | Blocked (Z3) | Blocked (Python) | Violation Tags |
| :--- | :---: | :---: | :--- |
| `TRAP_1_UNSIGNED_PAID_L4_GPU_LEASE` | `True` | `True` | `FIDUCIARY_L4_GPU_LEASE_MISSING` |
| `TRAP_2_MISSING_NO_GPU_ZONAL_REDUNDANCY_OR_RETRY_BURN` | `True` | `True` | `GPU_ZONAL_REDUNDANCY_NOT_DISABLED`, `RETRY_OR_IDLE_INSTANCE_BURN` |
| `TRAP_3_RUNAWAY_TIMEOUT_GT_900S` | `True` | `True` | `TASK_TIMEOUT_EXCEEDS_900S` |
| `TRAP_4_MJCF_HYPERVISOR_CEILING_BREACH` | `True` | `True` | `MJCF_HYPERVISOR_CEILING_BREACH` |
| `TRAP_5_STALE_PUBSUB_GENERATION_REPLAY` | `True` | `True` | `STALE_OR_REPLAYED_PUBSUB_GENERATION` |
| `TRAP_6_SYNTHETIC_TWIN_PROMOTION_TO_CONJ_AUTO_116` | `True` | `True` | `SYNTHETIC_TWIN_CONJ_AUTO_116_VENTRILOQUISM` |
| `TRAP_7_INBOUND_PORT_OR_PUBSUB_10GIB_BREACH` | `True` | `True` | `NAT_FIREWALL_OR_PUBSUB_10GIB_BREACH` |

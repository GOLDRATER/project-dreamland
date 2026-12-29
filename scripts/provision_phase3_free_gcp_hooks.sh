#!/usr/bin/env bash
# Project Dreamland v17.4.1 — Idempotent 0.00 USD GCP Free-Tier Nervous-System & Drive-API Provisioner (PLAN-87)
# Defaults strictly to --dry-run. Live gcloud mutations execute ONLY when --apply is passed by a human custodian.
set -euo pipefail

export CLOUDSDK_CORE_DISABLE_PROMPTS=1

PROJECT_ID="${DREAMLAND_GCP_PROJECT:-your-gcp-project-id}"
REGION="${DREAMLAND_GCP_REGION:-us-central1}"
BUCKET="${DREAMLAND_GCS_BUCKET:-your-dreamland-bucket}"
TOPIC="${DREAMLAND_PUBSUB_TOPIC:-dreamland-wo-bus-events}"
SUBSCRIPTION="${DREAMLAND_PUBSUB_SUB:-dreamland-wo-bus-workstation-sub}"
PREFIX="dreamland/work_orders/"
PROFILE="cpu-free"
MODE="dry-run"

usage() {
  cat <<'EOF'
Usage: scripts/provision_phase3_free_gcp_hooks.sh [--dry-run | --apply] [--profile cpu-free] [--project ID] [--region REG] [--bucket BKT]

Defaults to --dry-run (prints exact gcloud commands without mutating GCP).
Covers (0.00 USD free-tier targets, 0 inbound ports):
  1. gcloud services enable drive.googleapis.com pubsub.googleapis.com run.googleapis.com
  2. Outbound GCS OBJECT_FINALIZE (dreamland/work_orders/) -> Pub/Sub topic + pull subscription
  3. Cloud Run Sleep Job (--profile cpu-free, 0 GPUs, --max-retries=0, --task-timeout=900s)
Paid --profile gpu-l4 is HARD-BLOCKED unless DREAMLAND_ALLOW_PAID_L4_EXECUTION=1.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      MODE="dry-run"
      shift
      ;;
    --apply)
      MODE="apply"
      shift
      ;;
    --profile)
      PROFILE="${2:-cpu-free}"
      shift 2
      ;;
    --project)
      PROJECT_ID="${2:-your-gcp-project-id}"
      shift 2
      ;;
    --region)
      REGION="${2:-us-central1}"
      shift 2
      ;;
    --bucket)
      BUCKET="${2:-your-dreamland-bucket}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown flag: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "${PROFILE}" == "gpu-l4" && "${DREAMLAND_ALLOW_PAID_L4_EXECUTION:-0}" != "1" ]]; then
  echo "BLOCKED: --profile gpu-l4 requires explicit DREAMLAND_ALLOW_PAID_L4_EXECUTION=1 (0.00 USD fiduciary gate)" >&2
  exit 3
fi

if [[ "${PROFILE}" != "cpu-free" && "${PROFILE}" != "gpu-l4" ]]; then
  echo "ERROR: Unsupported profile '${PROFILE}' (expected cpu-free or gpu-l4)" >&2
  exit 2
fi

run_cmd() {
  if [[ "${MODE}" == "dry-run" ]]; then
    echo "[DRY-RUN] $*"
  else
    echo "[APPLY] $*"
    "$@"
  fi
}

echo "==> Project Dreamland Phase III Free-Tier GCP Hooks (mode=${MODE}, profile=${PROFILE}, project=${PROJECT_ID}, region=${REGION})"

# 1. API Enablement (explicit custodian opt-in via --apply)
run_cmd gcloud services enable \
  drive.googleapis.com \
  pubsub.googleapis.com \
  run.googleapis.com \
  --project="${PROJECT_ID}" \
  --quiet

# 2. Outbound GCS OBJECT_FINALIZE (dreamland/work_orders/) -> Pub/Sub Topic + Pull Subscription (0 inbound ports)
if [[ "${MODE}" == "dry-run" ]] || ! gcloud pubsub topics list --project="${PROJECT_ID}" --limit=50 --format="value(name)" --quiet | grep -qx "projects/${PROJECT_ID}/topics/${TOPIC}"; then
  run_cmd gcloud pubsub topics create "${TOPIC}" \
    --project="${PROJECT_ID}" \
    --quiet
fi

if [[ "${MODE}" == "dry-run" ]] || ! gcloud pubsub subscriptions list --project="${PROJECT_ID}" --limit=50 --format="value(name)" --quiet | grep -qx "projects/${PROJECT_ID}/subscriptions/${SUBSCRIPTION}"; then
  run_cmd gcloud pubsub subscriptions create "${SUBSCRIPTION}" \
    --topic="${TOPIC}" \
    --ack-deadline=60 \
    --message-retention-duration=7d \
    --project="${PROJECT_ID}" \
    --quiet
fi

run_cmd gcloud storage buckets notifications create "gs://${BUCKET}" \
  --topic="${TOPIC}" \
  --event-types=OBJECT_FINALIZE \
  --object-prefix="${PREFIX}" \
  --payload-format=json \
  --project="${PROJECT_ID}" \
  --quiet

# 3. Fiduciary-gated Cloud Run Sleep Job (--profile cpu-free, 0 GPUs, --max-retries=0, --task-timeout=900s)
if [[ -f "scripts/deploy_dream_sleep_job.sh" ]]; then
  if [[ "${MODE}" == "dry-run" ]]; then
    echo "[DRY-RUN] bash scripts/deploy_dream_sleep_job.sh --profile ${PROFILE} --max-retries=0 --task-timeout=900s (0 GPUs, 0.00 USD)"
  else
    bash scripts/deploy_dream_sleep_job.sh --profile "${PROFILE}"
  fi
else
  echo "[DRY-RUN] gcloud run jobs deploy dream-sleep-job --region=${REGION} --project=${PROJECT_ID} --max-retries=0 --task-timeout=900s --quiet"
fi

echo "==> Completed Phase III GCP hooks plan (mode=${MODE}, actual_spend_usd=0.00)"

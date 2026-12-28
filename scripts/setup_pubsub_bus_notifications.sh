#!/usr/bin/env bash
# Project Dreamland v17.0.0 — Idempotent GCS OBJECT_FINALIZE -> Cloud Pub/Sub Notification Setup
# Outbound-only Streaming Pull (0 inbound firewall ports opened; <= 10 GiB/mo free tier).
# Defaults to --dry-run unless --apply is explicitly supplied.
set -euo pipefail

export CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF

PROJECT_ID="${DREAMLAND_GCP_PROJECT:-goldrater-web}"
BUCKET_NAME="${DREAMLAND_GCS_BUCKET:-goldrater-aurora-artifacts}"
TOPIC_ID="${DREAMLAND_PUBSUB_TOPIC:-dreamland-work-orders-events}"
SUBSCRIPTION_ID="${DREAMLAND_PUBSUB_SUBSCRIPTION_NAME:-dreamland-work-orders-sub}"
OBJECT_PREFIX="${DREAMLAND_WORK_ORDERS_PREFIX:-dreamland/work_orders/}"
APPLY_CHANGES=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --project)
      PROJECT_ID="$2"
      shift 2
      ;;
    --bucket)
      BUCKET_NAME="$2"
      shift 2
      ;;
    --topic)
      TOPIC_ID="$2"
      shift 2
      ;;
    --subscription)
      SUBSCRIPTION_ID="$2"
      shift 2
      ;;
    --prefix)
      OBJECT_PREFIX="$2"
      shift 2
      ;;
    --apply)
      APPLY_CHANGES=1
      shift
      ;;
    --dry-run)
      APPLY_CHANGES=0
      shift
      ;;
    -h|--help)
      cat <<'USAGE'
Usage: setup_pubsub_bus_notifications.sh [--project ID] [--bucket NAME] [--topic ID] [--subscription ID] [--prefix PREFIX] [--dry-run|--apply]
Defaults to --dry-run (zero GCP mutations). Pass --apply to provision idempotently.
USAGE
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

run_or_preview() {
  if [[ "${APPLY_CHANGES}" -eq 1 ]]; then
    "$@"
  else
    printf '[DRY-RUN] %q' "$1"
    shift
    for arg in "$@"; do
      printf ' %q' "${arg}"
    done
    printf '\n'
  fi
}

echo "Project Dreamland v17.0.0 — Cloud Pub/Sub Outbound Streaming Pull Notification Setup"
echo "  project=${PROJECT_ID} bucket=gs://${BUCKET_NAME} prefix=${OBJECT_PREFIX}"
echo "  topic=${TOPIC_ID} subscription=${SUBSCRIPTION_ID} apply=${APPLY_CHANGES}"

if [[ "${APPLY_CHANGES}" -eq 1 ]]; then
  if ! gcloud pubsub topics describe "${TOPIC_ID}" \
      --project="${PROJECT_ID}" \
      --format="value(name)" \
      --quiet >/dev/null 2>&1; then
    run_or_preview gcloud pubsub topics create "${TOPIC_ID}" \
      --project="${PROJECT_ID}" \
      --message-retention-duration=7d \
      --quiet
  fi

  if ! gcloud pubsub subscriptions describe "${SUBSCRIPTION_ID}" \
      --project="${PROJECT_ID}" \
      --format="value(name)" \
      --quiet >/dev/null 2>&1; then
    run_or_preview gcloud pubsub subscriptions create "${SUBSCRIPTION_ID}" \
      --project="${PROJECT_ID}" \
      --topic="${TOPIC_ID}" \
      --ack-deadline=60 \
      --message-retention-duration=7d \
      --expiration-period=never \
      --quiet
  fi

  EXISTING_NOTIFS="$(gcloud storage buckets notifications list "gs://${BUCKET_NAME}" \
    --project="${PROJECT_ID}" \
    --limit=50 \
    --format="json(topic,object_name_prefix,event_types)" \
    --quiet)"
  if [[ "${EXISTING_NOTIFS}" != *"${TOPIC_ID}"* ]]; then
    run_or_preview gcloud storage buckets notifications create "gs://${BUCKET_NAME}" \
      --project="${PROJECT_ID}" \
      --topic="${TOPIC_ID}" \
      --event-types=OBJECT_FINALIZE \
      --object-prefix="${OBJECT_PREFIX}" \
      --payload-format=json \
      --quiet
  fi
else
  run_or_preview gcloud pubsub topics describe "${TOPIC_ID}" \
    --project="${PROJECT_ID}" \
    --format="value(name)" \
    --quiet
  run_or_preview gcloud pubsub topics create "${TOPIC_ID}" \
    --project="${PROJECT_ID}" \
    --message-retention-duration=7d \
    --quiet
  run_or_preview gcloud pubsub subscriptions describe "${SUBSCRIPTION_ID}" \
    --project="${PROJECT_ID}" \
    --format="value(name)" \
    --quiet
  run_or_preview gcloud pubsub subscriptions create "${SUBSCRIPTION_ID}" \
    --project="${PROJECT_ID}" \
    --topic="${TOPIC_ID}" \
    --ack-deadline=60 \
    --message-retention-duration=7d \
    --expiration-period=never \
    --quiet
  run_or_preview gcloud storage buckets notifications list "gs://${BUCKET_NAME}" \
    --project="${PROJECT_ID}" \
    --limit=50 \
    --format="json(topic,object_name_prefix,event_types)" \
    --quiet
  run_or_preview gcloud storage buckets notifications create "gs://${BUCKET_NAME}" \
    --project="${PROJECT_ID}" \
    --topic="${TOPIC_ID}" \
    --event-types=OBJECT_FINALIZE \
    --object-prefix="${OBJECT_PREFIX}" \
    --payload-format=json \
    --quiet
fi

#!/usr/bin/env bash
# Project Dreamland v17.0.0 — Cloud Run Sleep Job Deploy Helper (CPU Free-Tier + Fiduciary-Gated NVIDIA L4 GPU)
# Hard Fiduciary Air-Gap: --profile gpu-l4 refuses deployment or execution unless
# DREAMLAND_ALLOW_PAID_L4_EXECUTION=1 is explicitly exported by the human custodian.
set -euo pipefail

export CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF

PROJECT_ID="${DREAMLAND_GCP_PROJECT:-goldrater-web}"
REGION="${DREAMLAND_GCP_REGION:-us-central1}"
BUCKET_NAME="${DREAMLAND_GCS_BUCKET:-goldrater-aurora-artifacts}"
SA_EMAIL="${DREAMLAND_SERVICE_ACCOUNT:-gra-ops-mcp-sa@goldrater-web.iam.gserviceaccount.com}"
CPU_IMAGE_URI="${DREAMLAND_CPU_JOB_IMAGE:-us-central1-docker.pkg.dev/${PROJECT_ID}/gra-ops-repo/dream-mjx-sleep-job-cpu:v17.0.0}"
L4_IMAGE_URI="${DREAMLAND_L4_JOB_IMAGE:-us-central1-docker.pkg.dev/${PROJECT_ID}/gra-ops-repo/dream-mjx-sleep-job-l4:v17.0.0}"
PROFILE="cpu-free"
EXECUTE_JOB=0
DRY_RUN=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      PROFILE="$2"
      shift 2
      ;;
    --project)
      PROJECT_ID="$2"
      shift 2
      ;;
    --region)
      REGION="$2"
      shift 2
      ;;
    --execute)
      EXECUTE_JOB=1
      shift
      ;;
    --apply)
      DRY_RUN=0
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      cat <<'USAGE'
Usage: deploy_dream_sleep_job.sh [--profile cpu-free|gpu-l4] [--project ID] [--region REGION] [--dry-run|--apply] [--execute]
Hard Fiduciary Air-Gap: --profile gpu-l4 requires DREAMLAND_ALLOW_PAID_L4_EXECUTION=1 when --apply or --execute is used.
USAGE
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ "${PROFILE}" != "cpu-free" && "${PROFILE}" != "gpu-l4" ]]; then
  echo "ERROR: Invalid --profile '${PROFILE}' (expected cpu-free or gpu-l4)" >&2
  exit 2
fi

if [[ "${PROFILE}" == "gpu-l4" && "${DREAMLAND_ALLOW_PAID_L4_EXECUTION:-0}" != "1" ]]; then
  if [[ "${DRY_RUN}" -eq 0 || "${EXECUTE_JOB}" -eq 1 ]]; then
    echo "FIDUCIARY_AIR_GAP_BLOCK: Refusing paid nvidia-l4 Cloud Run Job deploy/execution without DREAMLAND_ALLOW_PAID_L4_EXECUTION=1 (actual_spend_executed_usd=0.00)." >&2
    exit 2
  fi
fi

run_or_preview() {
  if [[ "${DRY_RUN}" -eq 0 ]]; then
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

if [[ "${PROFILE}" == "cpu-free" ]]; then
  JOB_NAME="dream-mjx-sleep-job-cpu"
  echo "Project Dreamland v17.0.0 — Cloud Run Sleep Job (${PROFILE} | free-tier 240k vCPU-s / 450k GiB-s)"
  run_or_preview gcloud run jobs deploy "${JOB_NAME}" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --image="${CPU_IMAGE_URI}" \
    --service-account="${SA_EMAIL}" \
    --cpu=2 \
    --memory=2Gi \
    --max-retries=0 \
    --task-timeout=900s \
    --tasks=1 \
    --set-env-vars="DREAMLAND_GCS_BUCKET=${BUCKET_NAME},XLA_PYTHON_CLIENT_PREALLOCATE=false" \
    --labels="managed-by=project-dreamland,version=v17-0-0,work-package=wp4,profile=cpu-free" \
    --quiet
else
  JOB_NAME="dream-mjx-sleep-job-l4"
  echo "Project Dreamland v17.0.0 — Cloud Run Sleep Job (${PROFILE} | fiduciary-gated NVIDIA L4 GPU)"
  run_or_preview gcloud run jobs deploy "${JOB_NAME}" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --image="${L4_IMAGE_URI}" \
    --service-account="${SA_EMAIL}" \
    --cpu=4 \
    --memory=16Gi \
    --gpu=1 \
    --gpu-type=nvidia-l4 \
    --no-gpu-zonal-redundancy \
    --max-retries=0 \
    --task-timeout=900s \
    --tasks=1 \
    --set-env-vars="DREAMLAND_GCS_BUCKET=${BUCKET_NAME},XLA_PYTHON_CLIENT_PREALLOCATE=false,MUJOCO_GL=egl" \
    --labels="managed-by=project-dreamland,version=v17-0-0,work-package=wp4,profile=gpu-l4" \
    --quiet
fi

if [[ "${EXECUTE_JOB}" -eq 1 ]]; then
  run_or_preview gcloud run jobs execute "${JOB_NAME}" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --wait \
    --quiet
fi

#!/usr/bin/env bash
# Project Dreamland v19.2.0 — Tier-2 L4 Provisioning, AR Keep-Last-3 Cleanup & Quota Preflight (PLAN-95/96/97)
# Defaults to --dry-run. Pass --apply to enforce AR policy, build images & deploy Cloud Run Jobs.
set -euo pipefail

export CLOUDSDK_CORE_DISABLE_PROMPTS=1
export CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF

PROJECT_ID="${DREAMLAND_GCP_PROJECT:-goldrater-web}"
REGION="${DREAMLAND_GCP_REGION:-us-central1}"
AR_REPO="${DREAMLAND_AR_REPO:-gra-ops-repo}"
BUCKET_NAME="${DREAMLAND_GCS_BUCKET:-goldrater-aurora-artifacts}"
SA_EMAIL="${DREAMLAND_SERVICE_ACCOUNT:-gra-ops-mcp-sa@goldrater-web.iam.gserviceaccount.com}"
VERSION_TAG="${DREAMLAND_VERSION_TAG:-v19.2.0}"
DRY_RUN=1
SKIP_BUILD=0
EXECUTE_MAIDEN=0

BILLING_ARGS=()
if [[ -n "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}" ]]; then
  BILLING_ARGS+=("--billing-project=${PROJECT_ID}")
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) DRY_RUN=0; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --skip-build) SKIP_BUILD=1; shift ;;
    --execute) EXECUTE_MAIDEN=1; shift ;;
    --project) PROJECT_ID="$2"; shift 2 ;;
    --region) REGION="$2"; shift 2 ;;
    --ar-repo) AR_REPO="$2"; shift 2 ;;
    -h|--help)
      cat <<'USAGE'
Usage: provision_tier2_l4_job.sh [--dry-run|--apply] [--skip-build] [--execute] [--project ID] [--region REGION]
Enforces AR keep-last-3 cleanup, preflights us-central1 NVIDIA L4 quota, builds Dockerfile.dream_job_l4,
deploys dream-cpu-sleep-job + dream-l4-sleep-job, and optionally runs one signed maiden burst.
USAGE
      exit 0
      ;;
    *) echo "ERROR: Unknown argument: $1" >&2; exit 2 ;;
  esac
done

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

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

# 1. Artifact Registry keep-last-3 cleanup policy (prevents multi-GB CUDA layer creep)
POLICY_JSON="${TMP_DIR}/ar_keep_last_3.json"
cat > "${POLICY_JSON}" <<'JSON'
[
  {
    "name": "keep-recent-versions",
    "action": { "type": "KEEP" },
    "mostRecentVersions": { "keepCount": 3 }
  },
  {
    "name": "delete-old-untagged-and-stale",
    "action": { "type": "DELETE" },
    "condition": { "olderThan": "1209600s" }
  }
]
JSON

echo "==> [1/4] Artifact Registry keep-last-3 cleanup policy (${AR_REPO} @ ${REGION})"
run_or_preview gcloud artifacts repositories set-cleanup-policies "${AR_REPO}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --location="${REGION}" \
  --policy="${POLICY_JSON}" \
  --quiet

# 2. Preflight us-central1 NVIDIA L4 quota (omit --billing-project on gcloud services surfaces)
echo "==> [2/4] Preflighting us-central1 NVIDIA L4 GPU quota (serviceusage)"
if [[ "${DRY_RUN}" -eq 0 ]]; then
  gcloud alpha services quota list \
    --service="run.googleapis.com" \
    --consumer="projects/${PROJECT_ID}" \
    --project="${PROJECT_ID}" \
    --limit=200 \
    --format="json" \
    --quiet > "${TMP_DIR}/quota.json" || true
else
  run_or_preview gcloud alpha services quota list \
    --service="run.googleapis.com" \
    --consumer="projects/${PROJECT_ID}" \
    --project="${PROJECT_ID}" \
    --limit=200 \
    --format="json" \
    --quiet
fi

CPU_IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/dream-cpu-sleep-job:${VERSION_TAG}"
L4_IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/dream-l4-sleep-job:${VERSION_TAG}"

# 3. Build batch images from Dockerfile.dream_job_l4
if [[ "${SKIP_BUILD}" -eq 0 ]]; then
  echo "==> [3/4] Building batch images from Dockerfile.dream_job_l4"
  CB_CPU="${TMP_DIR}/cloudbuild.cpu.yaml"
  cat > "${CB_CPU}" <<YAML
steps:
  - name: "gcr.io/cloud-builders/docker"
    args: ["build", "-f", "Dockerfile.dream_job_l4", "--build-arg", "JAX_EXTRAS=cpu", "-t", "${CPU_IMAGE}", "."]
images:
  - "${CPU_IMAGE}"
YAML
  run_or_preview gcloud builds submit . \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --region="${REGION}" \
    --default-buckets-behavior=regional-user-owned-bucket \
    --config="${CB_CPU}" \
    --quiet

  CB_L4="${TMP_DIR}/cloudbuild.l4.yaml"
  cat > "${CB_L4}" <<YAML
steps:
  - name: "gcr.io/cloud-builders/docker"
    args: ["build", "-f", "Dockerfile.dream_job_l4", "--build-arg", "JAX_EXTRAS=cuda12", "-t", "${L4_IMAGE}", "."]
images:
  - "${L4_IMAGE}"
YAML
  run_or_preview gcloud builds submit . \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --region="${REGION}" \
    --default-buckets-behavior=regional-user-owned-bucket \
    --config="${CB_L4}" \
    --quiet
fi

# 4. Deploy dream-cpu-sleep-job + dream-l4-sleep-job (no retries, no zonal redundancy)
echo "==> [4/4] Deploying dream-cpu-sleep-job & dream-l4-sleep-job (${REGION})"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_FLAGS=(--project "${PROJECT_ID}" --region "${REGION}")
if [[ "${DRY_RUN}" -eq 0 ]]; then
  DEPLOY_FLAGS+=(--apply)
else
  DEPLOY_FLAGS+=(--dry-run)
fi
if [[ "${EXECUTE_MAIDEN}" -eq 1 ]]; then
  DEPLOY_FLAGS+=(--execute)
fi

DREAMLAND_CPU_JOB_IMAGE="${CPU_IMAGE}" bash "${SCRIPT_DIR}/deploy_dream_sleep_job.sh" --profile cpu-free "${DEPLOY_FLAGS[@]}"
if [[ "${DREAMLAND_ALLOW_PAID_L4_EXECUTION:-0}" == "1" || "${DRY_RUN}" -eq 1 ]]; then
  DREAMLAND_L4_JOB_IMAGE="${L4_IMAGE}" bash "${SCRIPT_DIR}/deploy_dream_sleep_job.sh" --profile gpu-l4 --shape l4-4c16g "${DEPLOY_FLAGS[@]}"
else
  echo "INFO: Skipping live dream-l4-sleep-job deploy because DREAMLAND_ALLOW_PAID_L4_EXECUTION!=1."
fi

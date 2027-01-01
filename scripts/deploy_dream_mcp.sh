#!/usr/bin/env bash
set -euo pipefail

# Non-interactive Cloud Shell / Cloud Run bootstrap & deployment script for Dream MCP Cortex.
# Never echoes or logs secret values. Re-runs preserve existing secrets unless ROTATE_SECRETS=1.
# Bucket-level IAM bindings match legacy ACL config; DreamScopedStore enforces dreamland/ prefix isolation.
export CLOUDSDK_CORE_DISABLE_PROMPTS=1
export CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF

umask 077

PROJECT_ID="${PROJECT_ID:-goldrater-web}"
REGION="${REGION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-dream-mcp-cortex}"
STATE_BUCKET="${STATE_BUCKET:-goldrater-aurora-artifacts}"
ENTERPRISE_WEB_BUCKET="${ENTERPRISE_WEB_BUCKET:-goldrater-io-enterprise-web}"
AR_REPO="${AR_REPO:-gra-ops-repo}"
SA_NAME="${SA_NAME:-gra-ops-mcp-sa}"
SA_EMAIL="${RUNTIME_SA:-${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com}"
ROTATE_SECRETS="${ROTATE_SECRETS:-0}"
SKIP_BOOTSTRAP_IAM="${SKIP_BOOTSTRAP_IAM:-0}"
ALLOW_UNAUTHENTICATED_FLAG="${ALLOW_UNAUTHENTICATED_FLAG:---allow-unauthenticated}"
IMAGE_TAG="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/${SERVICE_NAME}:$(git rev-parse --short=12 HEAD 2>/dev/null || echo v60local)"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

BILLING_ARGS=()
if [[ -n "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}" ]]; then
  BILLING_ARGS=(--billing-project="${PROJECT_ID}")
fi

generate_master_key_file() {
  local out_file="$1"
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32 | tr -d '\r\n' > "${out_file}"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c 'import secrets, sys; sys.stdout.write(secrets.token_hex(32))' > "${out_file}"
  else
    echo "ERROR: Neither openssl nor python3 is available to generate GRA_MCP_MASTER_KEY." >&2
    exit 1
  fi
}

seed_owner_passcode_file() {
  local out_file="$1"
  if [[ -z "${GRA_MCP_OWNER_PASSCODE:-}" ]]; then
    echo "ERROR: GRA_MCP_OWNER_PASSCODE must be set in the environment when creating or rotating the secret." >&2
    exit 1
  fi
  printf '%s' "${GRA_MCP_OWNER_PASSCODE}" > "${out_file}"
}

echo "==> Target project=${PROJECT_ID} region=${REGION} service=${SERVICE_NAME} skip_bootstrap_iam=${SKIP_BOOTSTRAP_IAM}"

if [[ "${SKIP_BOOTSTRAP_IAM}" != "1" ]]; then
  # 0. Enable required GCP APIs in goldrater-web
  echo "==> Enabling required GCP APIs in ${PROJECT_ID}"
  gcloud services enable \
    run.googleapis.com \
    secretmanager.googleapis.com \
    artifactregistry.googleapis.com \
    cloudbuild.googleapis.com \
    iam.googleapis.com \
    storage.googleapis.com \
    --project="${PROJECT_ID}" \
    --quiet

  # 1. Dedicated least-privilege runtime service account
  if ! gcloud iam service-accounts describe "${SA_EMAIL}" --project="${PROJECT_ID}" "${BILLING_ARGS[@]}" --quiet >/dev/null 2>&1; then
    echo "==> Creating service account ${SA_EMAIL}"
    gcloud iam service-accounts create "${SA_NAME}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --display-name="Dream MCP Cortex Runtime SA" \
      --description="Track A WP4 @Dream runtime identity (DreamScopedStore enforces dreamland/ prefix)" \
      --quiet
    echo "==> Waiting 5s for service account IAM propagation"
    sleep 5
  else
    echo "==> Service account ${SA_EMAIL} already exists"
  fi

  # 1b. Remediate Cloud Build staging 403 (WO-014 catch) inside goldrater-web only (zero Track B touch)
  PROJECT_NUM="$(gcloud projects describe "${PROJECT_ID}" --format="value(projectNumber)" --quiet)"
  echo "==> Ensuring Cloud Build staging IAM roles inside ${PROJECT_ID} (projectNumber=${PROJECT_NUM})"
  for BUILD_SA in \
    "${PROJECT_NUM}@cloudbuild.gserviceaccount.com" \
    "${PROJECT_NUM}-compute@developer.gserviceaccount.com"; do
    for ROLE in "roles/storage.admin" "roles/artifactregistry.writer" "roles/logging.logWriter"; do
      gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
        --member="serviceAccount:${BUILD_SA}" \
        --role="${ROLE}" \
        --quiet >/dev/null || true
    done
  done

  # 2. Scope GCS access to gs://goldrater-aurora-artifacts (never enterprise web bucket)
  echo "==> Binding objectUser and legacyBucketReader on gs://${STATE_BUCKET}"
  gcloud storage buckets add-iam-policy-binding "gs://${STATE_BUCKET}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/storage.objectUser" \
    --quiet >/dev/null
  gcloud storage buckets add-iam-policy-binding "gs://${STATE_BUCKET}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/storage.legacyBucketReader" \
    --quiet >/dev/null
else
  echo "==> SKIP_BOOTSTRAP_IAM=1: verifying existing service account ${SA_EMAIL} without API/IAM mutations"
  gcloud iam service-accounts describe "${SA_EMAIL}" --project="${PROJECT_ID}" "${BILLING_ARGS[@]}" --quiet >/dev/null
fi

echo "==> Auditing gs://${ENTERPRISE_WEB_BUCKET} IAM policy to enforce zero write access for ${SA_EMAIL}"
ENT_IAM_JSON="${TMP_DIR}/enterprise_web_iam.json"
gcloud storage buckets get-iam-policy "gs://${ENTERPRISE_WEB_BUCKET}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --format="json" \
  --quiet > "${ENT_IAM_JSON}"

if command -v jq >/dev/null 2>&1; then
  BAD_ROLE="$(jq -r --arg member "serviceAccount:${SA_EMAIL}" '
    .bindings[]?
    | select((.members // []) | index($member))
    | .role // ""
    | select(test("objectAdmin|objectCreator|objectUser|storage\\.admin|legacyBucketWriter|legacyBucketOwner|legacyObjectOwner|roles/editor|roles/owner"))
  ' "${ENT_IAM_JSON}" | head -n 1)"
  if [[ -n "${BAD_ROLE}" ]]; then
    echo "FIREWALL VIOLATION: serviceAccount:${SA_EMAIL} has write role ${BAD_ROLE} on enterprise web bucket!" >&2
    exit 1
  fi
  echo "OK: serviceAccount:${SA_EMAIL} has ZERO write access on enterprise web bucket."
else
  python3 - "${ENT_IAM_JSON}" "${SA_EMAIL}" <<'PY'
import json, sys

policy_path, sa_email = sys.argv[1], sys.argv[2]
member = f"serviceAccount:{sa_email}"
write_markers = (
    "objectAdmin",
    "objectCreator",
    "objectUser",
    "storage.admin",
    "legacyBucketWriter",
    "legacyBucketOwner",
    "legacyObjectOwner",
    "roles/editor",
    "roles/owner",
)
with open(policy_path, "r", encoding="utf-8") as f:
    policy = json.load(f)

for binding in policy.get("bindings", []):
    role = str(binding.get("role", ""))
    members = set(binding.get("members", []))
    if member in members and any(m in role for m in write_markers):
        raise SystemExit(
            f"FIREWALL VIOLATION: {member} has write role {role} on enterprise web bucket!"
        )
print(f"OK: {member} has ZERO write access on enterprise web bucket.")
PY
fi

# 3. Bootstrap Secret Manager secrets idempotently (skip overwrite unless ROTATE_SECRETS=1)
ensure_secret() {
  local secret_name="$1"
  local generator_fn="$2"
  local secret_file="${TMP_DIR}/${secret_name}.secret"

  if ! gcloud secrets describe "${secret_name}" --project="${PROJECT_ID}" "${BILLING_ARGS[@]}" --quiet >/dev/null 2>&1; then
    echo "==> Creating Secret Manager secret ${secret_name}"
    "${generator_fn}" "${secret_file}"
    gcloud secrets create "${secret_name}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --replication-policy="automatic" \
      --data-file="${secret_file}" \
      --quiet >/dev/null
    rm -f "${secret_file}"
  else
    local active_version
    active_version="$(gcloud secrets versions list "${secret_name}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --filter="state=ENABLED" \
      --limit=1 \
      --format="value(name)" \
      --quiet)"
    if [[ -z "${active_version}" || "${ROTATE_SECRETS}" == "1" ]]; then
      echo "==> Adding new enabled version for Secret Manager secret ${secret_name}"
      "${generator_fn}" "${secret_file}"
      gcloud secrets versions add "${secret_name}" \
        --project="${PROJECT_ID}" \
        "${BILLING_ARGS[@]}" \
        --data-file="${secret_file}" \
        --quiet >/dev/null
      rm -f "${secret_file}"
    else
      echo "==> Secret ${secret_name} already has an enabled version; skipping overwrite (set ROTATE_SECRETS=1 to rotate)"
    fi
  fi

  if [[ "${SKIP_BOOTSTRAP_IAM}" != "1" ]]; then
    gcloud secrets add-iam-policy-binding "${secret_name}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --member="serviceAccount:${SA_EMAIL}" \
      --role="roles/secretmanager.secretAccessor" \
      --quiet >/dev/null
  fi
}

ensure_secret "GRA_MCP_MASTER_KEY" generate_master_key_file
ensure_secret "GRA_MCP_OWNER_PASSCODE" seed_owner_passcode_file

# 4. Artifact Registry repository + cleanup policy (keepCount=3, olderThan=1209600s)
if ! gcloud artifacts repositories describe "${AR_REPO}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --location="${REGION}" \
  --quiet >/dev/null 2>&1; then
  echo "==> Creating Artifact Registry repository ${AR_REPO}"
  gcloud artifacts repositories create "${AR_REPO}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --location="${REGION}" \
    --repository-format="docker" \
    --description="GRA Track A Operations MCP container images" \
    --quiet
else
  echo "==> Artifact Registry repository ${AR_REPO} already exists"
fi

if [[ "${SKIP_BOOTSTRAP_IAM}" != "1" ]]; then
  CLEANUP_POLICY_JSON="${TMP_DIR}/cleanup_policy.json"
  cat > "${CLEANUP_POLICY_JSON}" <<'JSON'
[
  {
    "name": "keep-recent-versions",
    "action": {
      "type": "KEEP"
    },
    "mostRecentVersions": {
      "keepCount": 3
    }
  },
  {
    "name": "delete-old-untagged-and-stale",
    "action": {
      "type": "DELETE"
    },
    "condition": {
      "olderThan": "1209600s"
    }
  }
]
JSON

  echo "==> Applying Artifact Registry cleanup policy (keepCount=3, olderThan=1209600s)"
  gcloud artifacts repositories set-cleanup-policies "${AR_REPO}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --location="${REGION}" \
    --policy="${CLEANUP_POLICY_JSON}" \
    --quiet
fi

# 5. Build standalone Dockerfile in Cloud Build and resolve immutable @sha256 digest
CLOUD_BUILD_YAML="${TMP_DIR}/cloudbuild.dream.yaml"
cat > "${CLOUD_BUILD_YAML}" <<YAML
steps:
  - name: "gcr.io/cloud-builders/docker"
    args: ["build", "-f", "Dockerfile", "-t", "${IMAGE_TAG}", "."]
images:
  - "${IMAGE_TAG}"
YAML

echo "==> Submitting async Cloud Build for ${IMAGE_TAG}"
submit_and_wait_cb() {
  local extra_region_flags=("$@")
  local build_id
  build_id="$(gcloud builds submit . \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    "${extra_region_flags[@]}" \
    --config="${CLOUD_BUILD_YAML}" \
    --async \
    --format="value(id)" \
    --quiet)"
  if [[ -z "${build_id}" ]]; then
    echo "ERROR: Cloud Build submit returned empty build id." >&2
    return 1
  fi
  local desc_flags=()
  if [[ $# -gt 0 ]]; then
    desc_flags=("$1")
  fi
  echo "==> Waiting for Cloud Build ${build_id}"
  local st=""
  for _i in $(seq 1 40); do
    st="$(gcloud builds describe "${build_id}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      "${desc_flags[@]}" \
      --format="value(status)" \
      --quiet)"
    if [[ "${st}" == "SUCCESS" ]]; then
      echo "==> Cloud Build ${build_id}: SUCCESS"
      return 0
    fi
    if [[ "${st}" == "FAILURE" || "${st}" == "INTERNAL_ERROR" || "${st}" == "TIMEOUT" || "${st}" == "CANCELLED" ]]; then
      echo "ERROR: Cloud Build ${build_id} ended with status=${st}" >&2
      return 1
    fi
    sleep 15
  done
  echo "ERROR: Cloud Build ${build_id} timed out waiting (last status=${st})" >&2
  return 1
}

if ! submit_and_wait_cb --region="${REGION}" --default-buckets-behavior=regional-user-owned-bucket; then
  echo "==> Regional Cloud Build failed; retrying via global Cloud Build pool" >&2
  submit_and_wait_cb
fi

IMAGE_DIGEST="$(gcloud artifacts docker images describe "${IMAGE_TAG}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --format="value(image_summary.digest)" \
  --quiet)"
IMAGE_REF="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/${SERVICE_NAME}@${IMAGE_DIGEST}"
echo "==> Resolved immutable image digest: ${IMAGE_REF}"

# 6. Deploy scale-to-zero Cloud Run service (2 vCPU / 2 GiB / 300s / min-instances=0, $0.00 idle spend).
# --allow-unauthenticated is required on initial bootstrap so MCP clients can reach
# /.well-known/oauth-protected-resource/mcp, /.well-known/oauth-authorization-server,
# /oauth/*, and the OAuth 2.1 Bearer-protected /mcp endpoint.
ALLOW_UNAUTH_ARGS=()
if [[ "${SKIP_BOOTSTRAP_IAM}" != "1" && -n "${ALLOW_UNAUTHENTICATED_FLAG}" ]]; then
  ALLOW_UNAUTH_ARGS=("${ALLOW_UNAUTHENTICATED_FLAG}")
fi
echo "==> Deploying Cloud Run service ${SERVICE_NAME} (2 vCPU / 2 GiB / 300s / min-instances=0)"
gcloud run deploy "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --region="${REGION}" \
  --image="${IMAGE_REF}" \
  --service-account="${SA_EMAIL}" \
  --min-instances=0 \
  --max-instances=2 \
  --cpu=2 \
  --memory=2Gi \
  --timeout=300 \
  --cpu-throttling \
  --port=8080 \
  --set-env-vars="GRA_STATE_BUCKET=${STATE_BUCKET},DREAMLAND_GCS_BUCKET=${STATE_BUCKET}" \
  --set-secrets="GRA_MCP_MASTER_KEY=GRA_MCP_MASTER_KEY:latest,GRA_MCP_OWNER_PASSCODE=GRA_MCP_OWNER_PASSCODE:latest" \
  "${ALLOW_UNAUTH_ARGS[@]}" \
  --labels="managed-by=project-dreamland,version=v24-0-0,work-package=wp4" \
  --quiet

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --region="${REGION}" \
  --format="value(status.url)" \
  --quiet)"
SERVICE_URL="${SERVICE_URL%/}"
MCP_ENDPOINT_URL="${SERVICE_URL}/mcp"

echo "==> Deployed ${SERVICE_NAME}: ${SERVICE_URL}"
echo "==> MCP Endpoint URL: ${MCP_ENDPOINT_URL}"

# 7. Post-deploy HTTP smoke probes
if [[ "${SKIP_POST_DEPLOY_PROBE:-0}" != "1" ]]; then
  HEALTH_BODY="$(curl -fsS "${SERVICE_URL}/health")"
  echo "==> /health: ${HEALTH_BODY}"
  RFC9728_BODY="$(curl -fsS "${SERVICE_URL}/.well-known/oauth-protected-resource/mcp")"
  echo "==> RFC9728: ${RFC9728_BODY}"
  UNAUTH_STATUS="$(curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"ping"}' "${MCP_ENDPOINT_URL}")"
  echo "==> Unauth POST /mcp HTTP status: ${UNAUTH_STATUS}"
  if [[ "${UNAUTH_STATUS}" != "401" ]]; then
    echo "ERROR: Expected HTTP 401 on unauthenticated POST /mcp, got ${UNAUTH_STATUS}" >&2
    exit 1
  fi
fi

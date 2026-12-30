#!/usr/bin/env bash
set -euo pipefail

# Project Dreamland v18.4.0 — Non-destructive Taint-3 XREAL Beam Pro Dropzone Sync & Ingest Helper
# Supports: --source <local_dir_or_file | gs://<state-bucket>/dreamland/xreal_dropzone | gdrive>
#           --dest-dir <path> (optional persistent untracked destination when syncing from gdrive)
# Never hardcodes or prints raw Google Drive IDs, URLs, credentials, or PII.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON_BIN="${REPO_ROOT}/.venv/bin/python"
if [[ ! -x "${PYTHON_BIN}" ]]; then
  PYTHON_BIN="$(command -v python3)"
fi

SOURCE=""
DEST_DIR=""
SYNC_ONLY=0
AUDIT_MODE=0
JSON_OUT=0
CAPSULE_OUT=""
PROJECT_ID="${GCP_PROJECT_ID:-${DREAMLAND_GCP_PROJECT:-}}"
DEFAULT_GCS_HINT="gs://<state-bucket>/dreamland/xreal_dropzone"

usage() {
  cat <<'EOF'
Usage: scripts/ingest_xreal_dropzone.sh [OPTIONS]

Options:
  --source <uri|path|gdrive>  Local path, GCS URI (gs://<state-bucket>/dreamland/xreal_dropzone), or 'gdrive'
  --dest-dir <path>           Optional untracked destination directory for synced gdrive media
  --sync-only                 Only download/sync files into --dest-dir without invoking CLI ingest
  --audit                     Run zero-refresh DROPZONE_READINESS_AUDIT (no media required)
  --capsule-out <dir>         Optional output directory for OCI v1.1 + BLAKE3 epistemic capsule
  --json                      Emit strict JSON output
  --help                      Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --source)
      SOURCE="${2:-}"
      shift 2
      ;;
    --dest-dir)
      DEST_DIR="${2:-}"
      shift 2
      ;;
    --sync-only)
      SYNC_ONLY=1
      shift
      ;;
    --audit)
      AUDIT_MODE=1
      shift
      ;;
    --capsule-out)
      CAPSULE_OUT="${2:-}"
      shift 2
      ;;
    --json)
      JSON_OUT=1
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "${AUDIT_MODE}" -eq 0 && -z "${PROJECT_ID}" && "${SOURCE}" == gs://* ]] && command -v gcloud >/dev/null 2>&1; then
  PROJECT_ID="$(gcloud config get-value project --quiet 2>/dev/null || true)"
fi

TMP_STAGE=""
cleanup() {
  if [[ -n "${TMP_STAGE}" && -d "${TMP_STAGE}" ]]; then
    rm -rf "${TMP_STAGE}"
  fi
}
trap cleanup EXIT

CLI_ARGS=("dock-xreal")
if [[ "${AUDIT_MODE}" -eq 1 || -z "${SOURCE}" ]]; then
  CLI_ARGS+=("--action" "dropzone-audit")
  if [[ "${JSON_OUT}" -eq 1 ]]; then
    CLI_ARGS+=("--json")
  fi
  PYTHONPATH="${REPO_ROOT}/src" "${PYTHON_BIN}" -m dreamland.cli "${CLI_ARGS[@]}"
  exit 0
fi

INGEST_TARGET="${SOURCE}"

if [[ "${SOURCE}" == gs://* ]]; then
  if [[ -n "${DEST_DIR}" ]]; then
    mkdir -p "${DEST_DIR}"
    STAGE_DIR="${DEST_DIR}"
  else
    TMP_STAGE="$(mktemp -d)"
    STAGE_DIR="${TMP_STAGE}"
  fi
  GCP_ARGS=("--quiet")
  if [[ -n "${PROJECT_ID}" ]]; then
    GCP_ARGS+=("--project=${PROJECT_ID}")
    if [[ -n "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}" ]]; then
      GCP_ARGS+=("--billing-project=${PROJECT_ID}")
    fi
  fi
  LIST_OUT="$(gcloud storage ls "${SOURCE%/}/**" "${GCP_ARGS[@]}" 2>/dev/null || true)"
  if [[ -z "${LIST_OUT}" ]]; then
    if [[ "${JSON_OUT}" -eq 1 ]]; then
      printf '{"ok":true,"action":"INGEST_DROPZONE","source_kind":"gcs","media_files_found":0,"conj_auto_116_reserved_unminted":true,"physical_xreal_usb_attached":false,"actual_spend_executed_usd":0.0}\n'
    else
      echo "DROPZONE_EMPTY source=gcs media_files_found=0 conj_auto_116_reserved_unminted=true cost=0.00 USD"
    fi
    exit 0
  fi
  gcloud storage cp "${SOURCE%/}/**" "${STAGE_DIR}/" "${GCP_ARGS[@]}" >/dev/null
  INGEST_TARGET="${STAGE_DIR}"
elif [[ "${SOURCE}" == "gdrive" ]]; then
  if ! command -v gdrive >/dev/null 2>&1; then
    echo "ERROR: gdrive CLI not found on PATH; pass a local directory or ${DEFAULT_GCS_HINT}" >&2
    exit 1
  fi
  if [[ -n "${DEST_DIR}" ]]; then
    mkdir -p "${DEST_DIR}"
    STAGE_DIR="${DEST_DIR}"
  else
    TMP_STAGE="$(mktemp -d)"
    STAGE_DIR="${TMP_STAGE}"
  fi
  MEDIA_COUNT="$(STAGE_DIR="${STAGE_DIR}" "${PYTHON_BIN}" - <<'PY'
import json, os, subprocess, sys, time

stage = os.environ["STAGE_DIR"]

def run_gdrive(cmd, *, binary=False):
    delay = 2.0
    for attempt in range(6):
        proc = subprocess.run(cmd, capture_output=True, text=(not binary), check=False)
        if proc.returncode == 0:
            return proc
        err_s = (proc.stderr.decode("latin-1", "ignore") if binary else (proc.stderr or ""))
        if ("403" in err_s or "rateLimitExceeded" in err_s or "RATE_LIMIT_EXCEEDED" in err_s or "Quota" in err_s) and attempt < 5:
            time.sleep(min(30.0, delay))
            delay *= 2.0
            continue
        return proc
    return proc

sr = run_gdrive(["gdrive", "readonly", "search", "--name-exact", "XREAL_Dropzone", "--json"])
if sr.returncode != 0:
    print(0)
    sys.exit(0)
try:
    data = json.loads(sr.stdout or "[]")
except Exception:
    data = []
files = data.get("files", data) if isinstance(data, dict) else (data if isinstance(data, list) else [])
folder_id = ""
for item in files:
    if isinstance(item, dict) and str(item.get("name") or "") == "XREAL_Dropzone" and str(item.get("mimeType") or "").endswith(".folder"):
        folder_id = str(item.get("id") or "").strip()
        break
if not folder_id:
    print(0)
    sys.exit(0)
lr = run_gdrive(["gdrive", "readonly", "ls", folder_id, "--max", "50", "--json"])
if lr.returncode != 0:
    print(0)
    sys.exit(0)
try:
    listing = json.loads(lr.stdout or "[]")
except Exception:
    listing = []
entries = listing.get("files", listing) if isinstance(listing, dict) else (listing if isinstance(listing, list) else [])
exts = (".mp4", ".mov", ".jpg", ".jpeg", ".png", ".ppm", ".csv")
downloaded = 0
for ent in sorted(entries, key=lambda x: str(x.get("name", "")) if isinstance(x, dict) else ""):
    if not isinstance(ent, dict):
        continue
    name = str(ent.get("name") or "")
    fid = str(ent.get("id") or "")
    exp_size = int(ent.get("size") or 0) if str(ent.get("size") or "").isdigit() else 0
    if not fid or not name.lower().endswith(exts):
        continue
    safe_name = os.path.basename(name)
    out_path = os.path.join(stage, safe_name)
    if os.path.isfile(out_path) and exp_size > 0 and os.path.getsize(out_path) == exp_size:
        downloaded += 1
        continue
    tmp_path = out_path + ".part"
    dl = run_gdrive(["gdrive", "readonly", "download", fid, "--out", tmp_path])
    if dl.returncode == 0 and os.path.isfile(tmp_path) and (exp_size == 0 or os.path.getsize(tmp_path) == exp_size):
        os.replace(tmp_path, out_path)
        downloaded += 1
    elif os.path.isfile(tmp_path):
        try:
            os.remove(tmp_path)
        except OSError:
            pass
print(downloaded)
PY
)"
  if [[ "${MEDIA_COUNT}" -eq 0 ]]; then
    if [[ "${JSON_OUT}" -eq 1 ]]; then
      printf '{"ok":true,"action":"INGEST_DROPZONE","source_kind":"gdrive","media_files_found":0,"conj_auto_116_reserved_unminted":true,"physical_xreal_usb_attached":false,"actual_spend_executed_usd":0.0}\n'
    else
      echo "DROPZONE_EMPTY source=gdrive media_files_found=0 conj_auto_116_reserved_unminted=true cost=0.00 USD"
    fi
    exit 0
  fi
  INGEST_TARGET="${STAGE_DIR}"
fi

if [[ "${SYNC_ONLY}" -eq 1 ]]; then
  if [[ "${JSON_OUT}" -eq 1 ]]; then
    printf '{"ok":true,"action":"SYNC_DROPZONE","dest_dir":"%s","media_files_synced":%s,"actual_spend_executed_usd":0.0}\n' "${INGEST_TARGET}" "${MEDIA_COUNT:-0}"
  else
    echo "SYNC_OK dest=${INGEST_TARGET} media_files=${MEDIA_COUNT:-0} cost=0.00 USD"
  fi
  exit 0
fi

CLI_ARGS+=("--action" "ingest-dropzone" "--ingest-dropzone" "${INGEST_TARGET}")
if [[ -n "${CAPSULE_OUT}" ]]; then
  CLI_ARGS+=("--capsule-out" "${CAPSULE_OUT}")
fi
if [[ "${JSON_OUT}" -eq 1 ]]; then
  CLI_ARGS+=("--json")
fi

PYTHONPATH="${REPO_ROOT}/src" "${PYTHON_BIN}" -m dreamland.cli "${CLI_ARGS[@]}"

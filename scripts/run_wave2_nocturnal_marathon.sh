#!/usr/bin/env bash
# Project Dreamland v18.5.0 — Single-Flight Bounded Wave-II Nocturnal Marathon Runner (PLAN-94).
# Enforces flock single-flight locking, $0.00 spend, zero paid L4 GPU, zero unattended git pushes,
# and zero idle background daemons upon exit.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
LOCK_FILE="${DREAMLAND_MARATHON_LOCK:-/tmp/dreamland_nocturnal_marathon.lock}"

PROFILE="standard"
MAX_WALL_MINUTES=""
MAX_EPOCHS=""
FUZZ_ITERS=""
PERSIST_GCS=0
SYNC_DRIVE=0
WRITE_DOCS=0
DRY_RUN=0
JSON_OUT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      PROFILE="${2:-standard}"
      shift 2
      ;;
    --max-wall-minutes)
      MAX_WALL_MINUTES="${2:-}"
      shift 2
      ;;
    --max-epochs)
      MAX_EPOCHS="${2:-}"
      shift 2
      ;;
    --fuzz-iterations-per-epoch)
      FUZZ_ITERS="${2:-}"
      shift 2
      ;;
    --persist-gcs)
      PERSIST_GCS=1
      shift
      ;;
    --sync-drive)
      SYNC_DRIVE=1
      shift
      ;;
    --write-docs)
      WRITE_DOCS=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --json)
      JSON_OUT=1
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

case "${PROFILE}" in
  smoke|standard|overnight) ;;
  *)
    echo "Unsupported --profile '${PROFILE}' (expected smoke|standard|overnight)" >&2
    exit 2
    ;;
esac

if [[ -x "${REPO_ROOT}/.venv/bin/python" ]]; then
  PY_BIN="${REPO_ROOT}/.venv/bin/python"
else
  PY_BIN="python3"
fi

# Enforce $0.00 CPU-only execution and deterministic single-thread BLAS headroom
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONPATH="${REPO_ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}"
unset DREAMLAND_ALLOW_PAID_L4_EXECUTION || true

CMD=(
  "${PY_BIN}" -m dreamland.cli nocturnal-marathon
  --action run
  --profile "${PROFILE}"
  --repo-root "${REPO_ROOT}"
)
[[ -n "${MAX_WALL_MINUTES}" ]] && CMD+=(--max-wall-minutes "${MAX_WALL_MINUTES}")
[[ -n "${MAX_EPOCHS}" ]] && CMD+=(--max-epochs "${MAX_EPOCHS}")
[[ -n "${FUZZ_ITERS}" ]] && CMD+=(--fuzz-iterations-per-epoch "${FUZZ_ITERS}")
[[ "${PERSIST_GCS}" -eq 1 ]] && CMD+=(--persist-gcs)
[[ "${WRITE_DOCS}" -eq 1 ]] && CMD+=(--write-docs)
[[ "${JSON_OUT}" -eq 1 ]] && CMD+=(--json)

if [[ "${DRY_RUN}" -eq 1 ]]; then
  echo "DRY_RUN: lock=${LOCK_FILE} cmd=${CMD[*]} sync_drive=${SYNC_DRIVE}"
  exit 0
fi

exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  echo "Another Wave-II nocturnal marathon holds ${LOCK_FILE}; exiting cleanly (0 daemons spawned)." >&2
  exit 0
fi

"${CMD[@]}"

if [[ "${SYNC_DRIVE}" -eq 1 ]]; then
  "${PY_BIN}" "${REPO_ROOT}/scripts/sync_cockpit_drive_feed.py" --repo-root "${REPO_ROOT}" --apply --json >/dev/null || true
fi

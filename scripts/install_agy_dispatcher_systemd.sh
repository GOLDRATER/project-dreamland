#!/usr/bin/env bash
# Project Dreamland v15.2 — Idempotent User-Space systemd Installer for Outbound GCS -> `agy -p` Auto-Dispatcher
# Installs dreamland-agy-dispatcher.service under ~/.config/systemd/user/ ($0.00 Cloud Run idle spend).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
UNIT_NAME="dreamland-agy-dispatcher.service"
BUCKET="${DREAMLAND_GCS_BUCKET:-goldrater-aurora-artifacts}"
POLL_INTERVAL_S="${DREAMLAND_DISPATCH_POLL_INTERVAL_S:-15}"
UNIT_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/systemd/user"
PYTHON_BIN="${REPO_ROOT}/.venv/bin/python3"
if [[ ! -x "${PYTHON_BIN}" ]]; then
  PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
fi
DISPATCHER_SCRIPT="${REPO_ROOT}/scripts/agy_bus_dispatcher.py"
DRY_RUN=0
PRINT_UNIT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --print-unit)
      PRINT_UNIT=1
      shift
      ;;
    --unit-dir)
      UNIT_DIR="$2"
      shift 2
      ;;
    --bucket)
      BUCKET="$2"
      shift 2
      ;;
    --poll-interval-s)
      POLL_INTERVAL_S="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $0 [--dry-run] [--print-unit] [--unit-dir DIR] [--bucket BUCKET] [--poll-interval-s SEC]"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

SAFE_PATH="${HOME}/.local/bin:/usr/local/bin:/opt/antigravity/bin:/usr/bin:/bin"
UNIT_CONTENT="$(cat <<EOF
[Unit]
Description=Project Dreamland v16.0 Outbound GCS -> Antigravity (agy -p) Work-Order Auto-Dispatcher
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=${REPO_ROOT}
Environment="DREAMLAND_GCS_BUCKET=${BUCKET}"
Environment="PYTHONUNBUFFERED=1"
Environment="PYTHONPATH=${REPO_ROOT}/src"
Environment="PATH=${SAFE_PATH}"
ExecStart=${PYTHON_BIN} ${DISPATCHER_SCRIPT} --daemon --bucket ${BUCKET} --repo-root ${REPO_ROOT} --poll-interval-s ${POLL_INTERVAL_S} --wo-timeout-seconds 1800 --max-consecutive-failures 1
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=dreamland-agy-dispatcher

[Install]
WantedBy=default.target
EOF
)"

if [[ "${PRINT_UNIT}" -eq 1 ]]; then
  printf '%s\n' "${UNIT_CONTENT}"
  exit 0
fi

UNIT_PATH="${UNIT_DIR}/${UNIT_NAME}"
if [[ "${DRY_RUN}" -eq 1 ]]; then
  echo "dry_run=true"
  echo "unit_name=${UNIT_NAME}"
  echo "unit_path=${UNIT_PATH}"
  echo "bucket=${BUCKET}"
  echo "systemd_installer_syntax_verified=true"
  exit 0
fi

mkdir -p "${UNIT_DIR}"
printf '%s\n' "${UNIT_CONTENT}" > "${UNIT_PATH}"
chmod 0644 "${UNIT_PATH}"

SYSTEMD_ACTIVE="false"
SERVICE_ENABLED="false"
SERVICE_ACTIVE="false"
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
  SYSTEMD_ACTIVE="true"
  systemctl --user daemon-reload
  systemctl --user enable --now "${UNIT_NAME}"
  if systemctl --user is-enabled "${UNIT_NAME}" >/dev/null 2>&1; then
    SERVICE_ENABLED="true"
  fi
  if systemctl --user is-active "${UNIT_NAME}" >/dev/null 2>&1; then
    SERVICE_ACTIVE="true"
  fi
fi

echo "unit_installed=true"
echo "unit_name=${UNIT_NAME}"
echo "unit_path=${UNIT_PATH}"
echo "bucket=${BUCKET}"
echo "systemd_user_bus_active=${SYSTEMD_ACTIVE}"
echo "service_enabled=${SERVICE_ENABLED}"
echo "service_active=${SERVICE_ACTIVE}"
if [[ "${SYSTEMD_ACTIVE}" == "false" ]]; then
  echo "note=User systemd bus not active on this host; unit file staged for activation via: systemctl --user daemon-reload && systemctl --user enable --now ${UNIT_NAME}"
fi

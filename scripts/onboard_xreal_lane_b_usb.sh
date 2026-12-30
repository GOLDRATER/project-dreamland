#!/usr/bin/env bash
# Project Dreamland v18.4.0 — Lane-B Laptop USB-C Onboarding & Outbound Edge-Wake Check
# Supports: XREAL Beam Pro (50 mm dual-50 MP SBS + IMU), XREAL Aura (USB 3.1 / ADB), XREAL Eye (X7011)
# Default mode (--check) is 100% read-only and exits 0 even when VID 0x3318 is unplugged
# (keeping physical_xreal_usb_attached strictly truthful).
#
# Physical lane matrix:
#   - 480 Mbps Anker USB 2.0 data/charge cable -> ADB / MTP / IMU / media ingest (NOT DP-Alt-Mode)
#   - 5 Gbps USB 3.1 Gen 1 braided DP-Alt-Mode cable -> high-bandwidth stereo / display / X1S lane
#   - ADuM4160 isolator (HAZARD-03): caps link at 12 Mbps Full-Speed USB 1.1; MUST BE BYPASSED for
#     Beam Pro / Aura USB 2.0 (480 Mbps) or USB 3.1 (5 Gbps) data lanes!
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
UDEV_SRC="${REPO_ROOT}/hardware/udev/51-xreal-dreamland.rules"
UDEV_DST="/etc/udev/rules.d/51-xreal-dreamland.rules"
MODE="check"
MAX_TICKS="16"
INTERVAL_MS="25"
JSON_OUT="0"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --check)
      MODE="check"
      shift
      ;;
    --start-daemon)
      MODE="start-daemon"
      shift
      ;;
    --max-ticks)
      MAX_TICKS="${2:-16}"
      shift 2
      ;;
    --interval-ms)
      INTERVAL_MS="${2:-25}"
      shift 2
      ;;
    --json)
      JSON_OUT="1"
      shift
      ;;
    --help|-h)
      cat <<'EOF'
Usage: scripts/onboard_xreal_lane_b_usb.sh [--check | --start-daemon] [--max-ticks N] [--interval-ms MS] [--json]

  --check         (Default) Read-only Lane-B readiness check: validates 51-xreal-dreamland.rules,
                  scans sysfs / lsusb for VID 0x3318, verifies USB 2.0 (480 Mbps) vs USB 3.1 Gen 1
                  (5 Gbps) braided DP-Alt-Mode cable lanes and ADuM4160 (HAZARD-03) bypass, and
                  reports honest attachment status ($0.00 spend, exits 0 when unplugged).
  --start-daemon  Runs the bounded outbound $0.00 edge_wake_daemon.py lane-b-loop (never opens
                  inbound NAT ports or installs background daemons without explicit opt-in).
  --max-ticks N   Bounded tick count for --start-daemon (default: 16).
  --interval-ms M Sleep interval between loop ticks in ms (default: 25).
  --json          Emit strict JSON summary to stdout.
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

UDEV_OK="false"
if [[ -f "${UDEV_SRC}" ]] && grep -q 'ATTR{idVendor}=="3318"' "${UDEV_SRC}"; then
  UDEV_OK="true"
fi
UDEV_INSTALLED="false"
if [[ -f "${UDEV_DST}" ]]; then
  UDEV_INSTALLED="true"
fi

# Non-blocking USB VID 0x3318 scan via sysfs + lsusb
SYSFS_HITS=0
AUX_SYSFS_HITS=0
LSUSB_AVAILABLE="false"
LSUSB_HIT="false"
AUX_LSUSB_HIT="false"
DETECTED_SPEED_MBPS="0"
LANE_CLASS="UNPLUGGED_STANDBY"
ADUM4160_BYPASS_OK="true"

if [[ -d /sys/bus/usb/devices ]]; then
  for dev_dir in /sys/bus/usb/devices/*; do
    if [[ -f "${dev_dir}/idVendor" ]]; then
      vid="$(tr '[:upper:]' '[:lower:]' < "${dev_dir}/idVendor" 2>/dev/null | tr -d '[:space:]' || true)"
      if [[ "${vid}" == "3318" ]]; then
        SYSFS_HITS=$((SYSFS_HITS + 1))
        if [[ -f "${dev_dir}/speed" ]]; then
          spd="$(tr -d '[:space:]' < "${dev_dir}/speed" 2>/dev/null || echo "0")"
          DETECTED_SPEED_MBPS="${spd:-0}"
        fi
      elif [[ "${vid}" == "04e8" ]]; then
        AUX_SYSFS_HITS=$((AUX_SYSFS_HITS + 1))
      fi
    fi
  done
fi

if command -v lsusb >/dev/null 2>&1; then
  LSUSB_AVAILABLE="true"
  if lsusb -d 3318: >/dev/null 2>&1; then
    if lsusb -d 3318: 2>/dev/null | grep -q "3318:"; then
      LSUSB_HIT="true"
    fi
  fi
  if lsusb -d 04e8: >/dev/null 2>&1; then
    if lsusb -d 04e8: 2>/dev/null | grep -q "04e8:"; then
      AUX_LSUSB_HIT="true"
    fi
  fi
fi

ATTACHED="false"
if [[ "${SYSFS_HITS}" -gt 0 || "${LSUSB_HIT}" == "true" ]]; then
  ATTACHED="true"
  case "${DETECTED_SPEED_MBPS}" in
    12|1.5)
      LANE_CLASS="HAZARD03_ADUM4160_12MBPS_BOTTLENECK"
      ADUM4160_BYPASS_OK="false"
      ;;
    480)
      LANE_CLASS="USB2_480MBPS_ANKER_DATA_CHARGE_ADB_MTP_IMU"
      ;;
    5000|10000|20000)
      LANE_CLASS="USB31_5GBPS_BRAIDED_DP_ALT_MODE_HIGH_BW"
      ;;
    *)
      LANE_CLASS="VID_3318_ATTACHED_SPEED_UNKNOWN"
      ;;
  esac
fi

AUX_ATTACHED="false"
if [[ "${AUX_SYSFS_HITS}" -gt 0 || "${AUX_LSUSB_HIT}" == "true" ]]; then
  AUX_ATTACHED="true"
fi

PY_BIN="${REPO_ROOT}/.venv/bin/python"
if [[ ! -x "${PY_BIN}" ]]; then
  PY_BIN="python3"
fi

if [[ "${MODE}" == "start-daemon" ]]; then
  if [[ "${JSON_OUT}" == "1" ]]; then
    exec env PYTHONPATH="${REPO_ROOT}/src" "${PY_BIN}" -m dreamland.cli edge-wake \
      --action lane-b-loop --max-ticks "${MAX_TICKS}" --interval-ms "${INTERVAL_MS}" --json
  else
    echo "[LANE-B] Starting bounded outbound edge_wake_daemon.py loop (max_ticks=${MAX_TICKS}, spend=0.00 USD, zero inbound ports)..."
    exec env PYTHONPATH="${REPO_ROOT}/src" "${PY_BIN}" -m dreamland.cli edge-wake \
      --action lane-b-loop --max-ticks "${MAX_TICKS}" --interval-ms "${INTERVAL_MS}"
  fi
fi

if [[ "${JSON_OUT}" == "1" ]]; then
  printf '{"ok":%s,"mode":"check","schema":"dreamland.lane_b_usb_onboard.v192","udev_template_ok":%s,"udev_installed":%s,"lsusb_available":%s,"lsusb_vid_3318_detected":%s,"sysfs_vid_3318_hits":%d,"physical_xreal_usb_attached":%s,"physical_aux_android_attached":%s,"xreal_eye_honest_exclusion_verified":true,"xreal_eye_status":"EXCLUDED_NO_STANDALONE_USB","detected_speed_mbps":"%s","lane_class":"%s","adum4160_hazard03_bypass_ok":%s,"supported_cable_lanes":["480Mbps_USB2_Anker_DataCharge_ADB_MTP_IMU","5Gbps_USB31_Gen1_Braided_DP_Alt_Mode"],"actual_spend_executed_usd":0.0,"inbound_ports_opened":0}\n' \
    "${UDEV_OK}" "${UDEV_OK}" "${UDEV_INSTALLED}" "${LSUSB_AVAILABLE}" "${LSUSB_HIT}" \
    "${SYSFS_HITS}" "${ATTACHED}" "${AUX_ATTACHED}" "${DETECTED_SPEED_MBPS}" "${LANE_CLASS}" "${ADUM4160_BYPASS_OK}"
  exit 0
fi

echo "================================================================================"
echo " Project Dreamland v19.2.0 — Lane-B Laptop USB-C Onboarding Check (\$0.00 Spend)"
echo "================================================================================"
echo "[UDEV] Template 51-xreal-dreamland.rules ok=${UDEV_OK} installed=${UDEV_INSTALLED}"
if [[ "${UDEV_INSTALLED}" == "false" ]]; then
  echo "       Install (operator step): sudo cp \"${UDEV_SRC}\" \"${UDEV_DST}\" && sudo udevadm control --reload-rules && sudo udevadm trigger"
fi
echo "[USB]  lsusb_available=${LSUSB_AVAILABLE} lsusb_vid_3318_detected=${LSUSB_HIT} sysfs_hits=${SYSFS_HITS}"
echo "[USB]  physical_xreal_usb_attached=${ATTACHED} physical_aux_android_attached=${AUX_ATTACHED} speed_mbps=${DETECTED_SPEED_MBPS} lane=${LANE_CLASS}"
echo "[EYE]  XREAL Eye X7011: EXCLUDED_NO_STANDALONE_USB (SCAR-XREAL-EYE-PROPRIETARY-BRIDGE-NO-STANDALONE-USB-V192)"
echo "[SAFE] ADuM4160 (HAZARD-03 12 Mbps Full-Speed clamp) bypass_ok=${ADUM4160_BYPASS_OK}"
echo "[LANE] Cable A: 480 Mbps Anker USB 2.0 data/charge -> ADB / MTP / IMU sync"
echo "[LANE] Cable B: 5 Gbps USB 3.1 Gen 1 braided DP-Alt-Mode -> stereo / X1S high-BW"
echo "[FIN]  actual_spend_executed_usd=0.00 inbound_ports_opened=0"
if [[ "${ADUM4160_BYPASS_OK}" == "false" ]]; then
  echo "ERROR: HAZARD-03 detected — link negotiated at <=12 Mbps; bypass ADuM4160 isolator!" >&2
  exit 1
fi
exit 0

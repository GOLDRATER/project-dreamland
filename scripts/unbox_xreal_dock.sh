#!/usr/bin/env bash
# Project Dreamland v15.1 — Non-Destructive XREAL HW-01 Linux Unboxing & USB/ADB Dock Check
# Supports: XREAL Aura (USB 3.1 / ADB), XREAL Beam Pro (50 mm SBS + IMU), XREAL Eye (X7011)
# Default mode (--check) is 100% read-only and exits 0 even when hardware is unplugged
# (keeping PLAN-59 honestly in QUARANTINED_EMPIRICAL until physical USB attachment).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
UDEV_SRC="${REPO_ROOT}/hardware/udev/51-xreal-dreamland.rules"
UDEV_DST="/etc/udev/rules.d/51-xreal-dreamland.rules"
MODE="check"

for arg in "$@"; do
  case "${arg}" in
    --check) MODE="check" ;;
    --install-udev) MODE="install-udev" ;;
    --help|-h)
      cat <<'EOF'
Usage: scripts/unbox_xreal_dock.sh [--check | --install-udev]

  --check         (Default) Read-only unboxing check: validates 51-xreal-dreamland.rules,
                  scans /sys/bus/usb/devices for VID 0x3318, checks adb if installed, and
                  runs `dreamland dock-xreal --action audit/probe --json`.
  --install-udev  Prints (or installs when run as root) 51-xreal-dreamland.rules into
                  /etc/udev/rules.d/ and reloads udevadm without touching user data.
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: ${arg}" >&2
      exit 2
      ;;
  esac
done

echo "================================================================================"
echo " Project Dreamland v15.1 — XREAL HW-01 Unboxing & USB 3.1 / ADB Readiness Check"
echo "================================================================================"

if [[ ! -f "${UDEV_SRC}" ]]; then
  echo "ERROR: Missing udev rules file at ${UDEV_SRC}" >&2
  exit 1
fi

if ! grep -q 'ATTR{idVendor}=="3318"' "${UDEV_SRC}"; then
  echo "ERROR: Expected XREAL VID 0x3318 rule missing in ${UDEV_SRC}" >&2
  exit 1
fi
echo "[OK] Verified XREAL VID 0x3318 udev rule template: ${UDEV_SRC}"

if [[ "${MODE}" == "install-udev" ]]; then
  if [[ "${EUID}" -ne 0 ]]; then
    echo "[INFO] Non-root session: run the following explicit commands to install udev rules:"
    echo "  sudo cp \"${UDEV_SRC}\" \"${UDEV_DST}\""
    echo "  sudo udevadm control --reload-rules && sudo udevadm trigger"
  else
    cp "${UDEV_SRC}" "${UDEV_DST}"
    chmod 0644 "${UDEV_DST}"
    if command -v udevadm >/dev/null 2>&1; then
      udevadm control --reload-rules
      udevadm trigger
    fi
    echo "[OK] Installed ${UDEV_DST} and triggered udevadm reload."
  fi
fi

# Non-blocking read-only sysfs USB scan for VID 0x3318
XREAL_SYSFS_HITS=0
if [[ -d /sys/bus/usb/devices ]]; then
  for dev_dir in /sys/bus/usb/devices/*; do
    if [[ -f "${dev_dir}/idVendor" ]]; then
      vid="$(tr '[:upper:]' '[:lower:]' < "${dev_dir}/idVendor" 2>/dev/null | tr -d '[:space:]' || true)"
      if [[ "${vid}" == "3318" ]]; then
        pid="$(cat "${dev_dir}/idProduct" 2>/dev/null | tr -d '[:space:]' || echo "unknown")"
        prod="$(cat "${dev_dir}/product" 2>/dev/null | tr -d '\n' || echo "XREAL USB Device")"
        echo "[DETECTED] Physical XREAL USB device: ${dev_dir} VID=3318 PID=${pid} (${prod})"
        XREAL_SYSFS_HITS=$((XREAL_SYSFS_HITS + 1))
      fi
    fi
  done
fi
if [[ "${XREAL_SYSFS_HITS}" -eq 0 ]]; then
  echo "[STANDBY] No physical XREAL VID 0x3318 USB device attached (PLAN-59 remains QUARANTINED_EMPIRICAL)."
fi

# Non-blocking adb device check (if adb is installed)
if command -v adb >/dev/null 2>&1; then
  echo "[INFO] adb available: $(command -v adb)"
  adb devices -l 2>/dev/null || true
else
  echo "[INFO] adb not installed on this host (optional: sudo apt-get install -y android-tools-adb)."
fi

# Resolve Python interpreter (.venv preferred, fallback to python3)
PY_BIN="${REPO_ROOT}/.venv/bin/python"
if [[ ! -x "${PY_BIN}" ]]; then
  PY_BIN="python3"
fi

echo "[STEP] Auditing 3-profile XREAL bundle registry & probing USB/ADB (fast equivalent of: dreamland dock-xreal --action audit --json)..."
PYTHONPATH="${REPO_ROOT}/src" "${PY_BIN}" -c "import json; from dreamland.xreal_aura_dock import XRealAuraDock; print(json.dumps(XRealAuraDock().dispatch(action='AUDIT_BUNDLE_PROFILES'), indent=2, sort_keys=True))"

echo ""
echo "[CHECKLIST] Post-Unboxing Calibration Sparks (Kept OPEN until physical capture):"
echo "  1. SPARK-A9DCFC70: Run SE(3) hand-eye trace/commutator (R_A @ R_X == R_X @ R_B) & bidirectional clock-skew delta_t sweep."
echo "  2. SPARK-69284AA7: Cross-check Beam Pro 50.0 mm SBS ZNCC disparity vs HW-02D 4+1 tetrahedral acoustic thermal baseline."
echo "  3. SPARK-33D9C99C: Confirm Sunday 2026-12-27 0-USD hardware seeding & PCBWay sponsorship uploads."
echo "[DONE] XREAL HW-01 unboxing readiness check completed."

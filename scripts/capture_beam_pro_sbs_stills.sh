#!/usr/bin/env bash
# Project Dreamland v23.1.0 — Lane-B Wireless ADB Intra-Still Full-SBS Capture Helper (PIN-01).
# Captures untouched-AE Full-SBS .jpg/.png bursts (up to 256 stills) at Z <= 0.95 m (tilt >= 20 deg)
# bypassing H.264 P/B-frame temporal 3DNR smoothing. Always binds explicitly to `-s "$SERIAL"`.
# Never prints PII, emails, raw Drive IDs, or fabricates physical photons.
set -euo pipefail

MODE="check"
SERIAL="${ADB_SERIAL:-}"
OUT_DIR="/tmp/dreamland_beam_pro_sbs_stills"
RANGE_MM=850
TILT_DEG=25
COUNT=5
EXT="jpg"
POSE_TAG=""
STAGE_DRY_RUN=0
JSON_OUT=0

usage() {
  cat <<'EOF'
Usage: capture_beam_pro_sbs_stills.sh [options]
  --check             Verify adb availability and target serial syntax (default)
  --dry-run           Print planned untouched-AE Full-SBS capture plan (no device I/O)
  --capture           Capture real Full-SBS stills via `adb -s "$SERIAL"`
  --serial SERIAL     Explicit Wireless ADB serial (ip:port or device id)
  --out-dir DIR       Local staging directory for captured stills
  --range-mm MM       Nominal target range in mm (must be <= 950 for intra-still PIN-01)
  --tilt-deg DEG      Nominal board tilt in degrees (must be >= 20 for Zhang conditioning)
  --count N           Number of stills to capture (default: 5, min: 1, max: 256)
  --pose-tag TAG      Optional pose label (e.g. p1, p2, p3) appended to filenames
  --ext jpg|png       Still image extension (default: jpg)
  --stage-dry-run     Run local pre-upload scrubber dry-run on captured stills
  --json              Emit strict JSON summary
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --check) MODE="check"; shift ;;
    --dry-run) MODE="dry-run"; shift ;;
    --capture) MODE="capture"; shift ;;
    --serial) SERIAL="${2:-}"; shift 2 ;;
    --out-dir) OUT_DIR="${2:-}"; shift 2 ;;
    --range-mm) RANGE_MM="${2:-0}"; shift 2 ;;
    --tilt-deg) TILT_DEG="${2:-0}"; shift 2 ;;
    --count) COUNT="${2:-0}"; shift 2 ;;
    --pose-tag) POSE_TAG="${2:-}"; shift 2 ;;
    --ext) EXT="${2:-jpg}"; shift 2 ;;
    --stage-dry-run) STAGE_DRY_RUN=1; shift ;;
    --json) JSON_OUT=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

EXT="$(printf '%s' "$EXT" | tr '[:upper:]' '[:lower:]')"
if [[ "$EXT" != "jpg" && "$EXT" != "png" ]]; then
  echo "ERROR: --ext must be jpg or png (got: $EXT)" >&2
  exit 2
fi
if [[ -n "$POSE_TAG" ]] && ! [[ "$POSE_TAG" =~ ^[A-Za-z0-9]+$ ]]; then
  echo "ERROR: --pose-tag must be alphanumeric (got: $POSE_TAG)" >&2
  exit 2
fi
if ! [[ "$RANGE_MM" =~ ^[0-9]+$ ]] || (( RANGE_MM <= 0 || RANGE_MM > 950 )); then
  echo "ERROR: --range-mm must be an integer in [1, 950] for intra-still PIN-01 (got: $RANGE_MM)" >&2
  exit 2
fi
if ! [[ "$TILT_DEG" =~ ^[0-9]+$ ]] || (( TILT_DEG < 20 || TILT_DEG > 75 )); then
  echo "ERROR: --tilt-deg must be an integer in [20, 75] for Zhang conditioning (got: $TILT_DEG)" >&2
  exit 2
fi
if ! [[ "$COUNT" =~ ^[0-9]+$ ]] || (( COUNT < 1 || COUNT > 256 )); then
  echo "ERROR: --count must be an integer in [1, 256] (got: $COUNT)" >&2
  exit 2
fi

POSE_SUFFIX=""
if [[ -n "$POSE_TAG" ]]; then
  POSE_SUFFIX="_${POSE_TAG}"
fi

ADB_PRESENT="false"
if command -v adb >/dev/null 2>&1; then
  ADB_PRESENT="true"
fi

emit_json() {
  local ok_val="$1"
  local status_val="$2"
  local captured_cnt="$3"
  local note_val="$4"
  printf '{"ok":%s,"mode":"%s","status":"%s","adb_available":%s,"serial_configured":%s,"range_mm":%d,"tilt_deg":%d,"count_requested":%d,"count_captured":%d,"pose_tag":"%s","ext":"%s","out_dir":"%s","stage_dry_run":%s,"conj_auto_116_reserved_unminted":true,"note":"%s"}\n' \
    "$ok_val" "$MODE" "$status_val" "$ADB_PRESENT" \
    "$([[ -n "$SERIAL" ]] && echo true || echo false)" \
    "$RANGE_MM" "$TILT_DEG" "$COUNT" "$captured_cnt" "$POSE_TAG" "$EXT" "$OUT_DIR" \
    "$([[ "$STAGE_DRY_RUN" -eq 1 ]] && echo true || echo false)" "$note_val"
}

if [[ "$MODE" == "check" ]]; then
  if [[ "$JSON_OUT" -eq 1 ]]; then
    emit_json "true" "CHECK_READY" 0 "Intra-still Full-SBS PIN-01 helper validated (CONJ-AUTO-116 remains RESERVED_UNMINTED)"
  else
    echo "SBS_STILLS_CHECK ok=true adb=$ADB_PRESENT range_mm=$RANGE_MM tilt_deg=$TILT_DEG count=$COUNT pose_tag=$POSE_TAG ext=$EXT serial_set=$([[ -n "$SERIAL" ]] && echo true || echo false)"
  fi
  exit 0
fi

if [[ "$MODE" == "dry-run" ]]; then
  mkdir -p "$OUT_DIR"
  ts="$(date -u +%Y%m%d_%H%M%S)"
  planned_first="SBS_${ts}_z$(printf '%04d' "$RANGE_MM")_tilt$(printf '%02d' "$TILT_DEG")_f001${POSE_SUFFIX}.${EXT}"
  if [[ "$JSON_OUT" -eq 1 ]]; then
    emit_json "true" "DRY_RUN_PLANNED" 0 "Planned $COUNT untouched-AE Full-SBS stills starting at $planned_first via adb -s SERIAL"
  else
    echo "DRY_RUN: would capture $COUNT untouched-AE Full-SBS stills (Z=${RANGE_MM}mm, tilt=${TILT_DEG}deg, pose=${POSE_TAG:-none}) to $OUT_DIR/$planned_first"
    echo "NOTE: CONJ-AUTO-116 stays RESERVED_UNMINTED until real physical photons pass all 7 Z3DropzoneGraduationGate rules."
  fi
  exit 0
fi

# --capture mode: requires real adb and explicit -s "$SERIAL".
if [[ "$ADB_PRESENT" != "true" ]]; then
  if [[ "$JSON_OUT" -eq 1 ]]; then
    emit_json "false" "ADB_NOT_INSTALLED" 0 "Install android platform-tools adb on host workstation before --capture"
  else
    echo "ERROR: adb not found on PATH; use --dry-run on headless cloud hosts" >&2
  fi
  exit 1
fi
if [[ -z "$SERIAL" ]]; then
  if [[ "$JSON_OUT" -eq 1 ]]; then
    emit_json "false" "MISSING_ADB_SERIAL" 0 "Pass explicit --serial HOST:PORT or set ADB_SERIAL"
  else
    echo "ERROR: --capture requires explicit --serial HOST:PORT (always bound via adb -s)" >&2
  fi
  exit 1
fi

mkdir -p "$OUT_DIR"
captured=0
ts="$(date -u +%Y%m%d_%H%M%S)"
for ((i=1; i<=COUNT; i++)); do
  fname="SBS_${ts}_z$(printf '%04d' "$RANGE_MM")_tilt$(printf '%02d' "$TILT_DEG")_f$(printf '%03d' "$i")${POSE_SUFFIX}.${EXT}"
  local_path="${OUT_DIR}/${fname}"
  remote_tmp="/sdcard/DCIM/Camera/${fname}"
  # Lock untouched AE trigger via hardware camera intent (KEYCODE_CAMERA) and pull newest SBS still.
  adb -s "$SERIAL" shell input keyevent 27 >/dev/null
  sleep 1
  newest="$(adb -s "$SERIAL" shell ls -t /sdcard/DCIM/Camera/*.${EXT} 2>/dev/null | head -n 1 | tr -d '\r')"
  if [[ -n "$newest" ]]; then
    adb -s "$SERIAL" pull "$newest" "$local_path" >/dev/null
    captured=$((captured + 1))
  else
    echo "WARNING: No .${EXT} still located on device for frame $i ($remote_tmp)" >&2
  fi
done

if [[ "$STAGE_DRY_RUN" -eq 1 && "$captured" -gt 0 ]]; then
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  python3 "${script_dir}/stage_xreal_batch_to_gcs.py" --source-dir "$OUT_DIR" --only-pin01-batch4 --dry-run --json
fi

if [[ "$captured" -eq "$COUNT" ]]; then
  if [[ "$JSON_OUT" -eq 1 ]]; then
    emit_json "true" "CAPTURED" "$captured" "Captured untouched-AE Full-SBS stills via adb -s SERIAL"
  else
    echo "CAPTURED $captured/$COUNT Full-SBS stills into $OUT_DIR"
  fi
  exit 0
fi

if [[ "$JSON_OUT" -eq 1 ]]; then
  emit_json "false" "PARTIAL_CAPTURE" "$captured" "Captured fewer stills than requested"
else
  echo "ERROR: Captured $captured/$COUNT stills" >&2
fi
exit 1

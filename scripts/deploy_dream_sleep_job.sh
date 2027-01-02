#!/usr/bin/env bash
# Project Dreamland v25.0.0 — Cloud Run Sleep Job Deploy Helper (CPU Free-Tier + Tier-2 NVIDIA L4 GPU)
# Hard Fiduciary Air-Gap: --profile gpu-l4 refuses deployment or execution unless
# DREAMLAND_ALLOW_PAID_L4_EXECUTION=1 is explicitly exported by the human custodian.
set -euo pipefail

export CLOUDSDK_CORE_DISABLE_PROMPTS=1
export CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF

PROJECT_ID="${DREAMLAND_GCP_PROJECT:-goldrater-web}"
REGION="${DREAMLAND_GCP_REGION:-us-central1}"
BUCKET_NAME="${DREAMLAND_GCS_BUCKET:-goldrater-aurora-artifacts}"
SA_EMAIL="${DREAMLAND_SERVICE_ACCOUNT:-gra-ops-mcp-sa@goldrater-web.iam.gserviceaccount.com}"
CPU_IMAGE_URI="${DREAMLAND_CPU_JOB_IMAGE:-us-central1-docker.pkg.dev/${PROJECT_ID}/gra-ops-repo/dream-cpu-sleep-job:v25.0.0}"
L4_IMAGE_URI="${DREAMLAND_L4_JOB_IMAGE:-us-central1-docker.pkg.dev/${PROJECT_ID}/gra-ops-repo/dream-l4-sleep-job:v25.0.0}"
PROFILE="cpu-free"
SHAPE="cpu-free"
GCS_XREAL_BATCH=""
YEAR_END_SOAK=0
EXO_ASTRO_FLIGHT=0
BLIND_THERMO_FLIGHT=0
OBSTRUCTION_FLIGHT=0
REM_BURST=0
W9_HARVEST=0
W10_SELF_PLAY=0
W11_CATHEDRAL=0
W12_NOCTURNAL=0
W13_EDGES=0
W13_FRP=0
W14_FRP11=0
W15_CONNECTIVITY=0
W16_WAVE5=0
TASKS="1"
TASK_TIMEOUT="900s"
TASK_TIMEOUT_FLAG="--task-timeout=900s"
TIMEOUT_OVERRIDE_NUM=""
RUN_BUDGET_CAP_USD=""
WO_ID=""
PARALLELISM=""
RUN_ID=""
ASYNC_EXEC=0
EXECUTE_JOB=0
DRY_RUN=1
GIT_HEAD_SHA="${DREAMLAND_GIT_HEAD_SHA:-$(git rev-parse HEAD 2>/dev/null || echo "")}"

BILLING_ARGS=()
if [[ -n "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}" ]]; then
  BILLING_ARGS+=("--billing-project=${PROJECT_ID}")
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      PROFILE="$2"
      shift 2
      ;;
    --shape)
      SHAPE="$2"
      shift 2
      ;;
    --gcs-xreal-batch)
      GCS_XREAL_BATCH="$2"
      shift 2
      ;;
    --tasks)
      TASKS="$2"
      shift 2
      ;;
    --task-timeout)
      TASK_TIMEOUT="$2"
      TIMEOUT_OVERRIDE_NUM="${TASK_TIMEOUT%s}"
      if [[ ! "${TIMEOUT_OVERRIDE_NUM}" =~ ^[0-9]+$ || "${TIMEOUT_OVERRIDE_NUM}" -lt 1 || "${TIMEOUT_OVERRIDE_NUM}" -gt 900 ]]; then
        echo "ERROR: Invalid --task-timeout '${TASK_TIMEOUT}' (expected 1s..900s)" >&2
        exit 2
      fi
      TASK_TIMEOUT_FLAG="--task-timeout=${TIMEOUT_OVERRIDE_NUM}s"
      TASK_TIMEOUT="${TIMEOUT_OVERRIDE_NUM}s"
      shift 2
      ;;
    --run-budget-cap-usd)
      RUN_BUDGET_CAP_USD="$2"
      shift 2
      ;;
    --wo-id)
      WO_ID="$2"
      shift 2
      ;;
    --parallelism)
      PARALLELISM="$2"
      shift 2
      ;;
    --run-id)
      RUN_ID="$2"
      shift 2
      ;;
    --year-end-soak)
      YEAR_END_SOAK=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --exo-astro-flight)
      EXO_ASTRO_FLIGHT=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --blind-thermo-flight)
      BLIND_THERMO_FLIGHT=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --obstruction-flight)
      OBSTRUCTION_FLIGHT=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --rem-burst)
      REM_BURST=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w9-harvest)
      W9_HARVEST=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w10-self-play)
      W10_SELF_PLAY=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w11-cathedral)
      W11_CATHEDRAL=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w12-nocturnal)
      W12_NOCTURNAL=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w13-edges)
      W13_EDGES=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w13-frp)
      W13_FRP=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w14-frp11)
      W14_FRP11=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w15-connectivity)
      W15_CONNECTIVITY=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --w16-wave5)
      W16_WAVE5=1
      if [[ "${TASKS}" == "1" ]]; then
        TASKS="2"
      fi
      shift
      ;;
    --async-execute)
      ASYNC_EXEC=1
      shift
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
Usage: deploy_dream_sleep_job.sh [--profile cpu-free|gpu-l4] [--shape cpu-free|l4-4c16g|l4-8c32g] [--year-end-soak|--exo-astro-flight|--blind-thermo-flight|--obstruction-flight|--rem-burst|--w9-harvest|--w10-self-play|--w11-cathedral|--w12-nocturnal|--w13-edges|--w13-frp|--w14-frp11|--w15-connectivity|--w16-wave5] [--tasks N] [--task-timeout 1s..900s] [--run-budget-cap-usd USD] [--wo-id ID] [--parallelism P] [--run-id ID] [--gcs-xreal-batch BATCH_ID] [--project ID] [--region REGION] [--dry-run|--apply] [--execute] [--async-execute]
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

if [[ "${PROFILE}" == "gpu-l4" && "${SHAPE}" == "cpu-free" ]]; then
  SHAPE="l4-4c16g"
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

BATCH_ARG_SUFFIX=""
if [[ -n "${GCS_XREAL_BATCH}" ]]; then
  BATCH_ARG_SUFFIX=",--gcs-xreal-batch=${GCS_XREAL_BATCH}"
fi
RUN_ID_SUFFIX=""
if [[ -n "${RUN_ID}" ]]; then
  RUN_ID_SUFFIX=",--run-id=${RUN_ID}"
fi
EXTRA_ARG_SUFFIX=""
if [[ -n "${TIMEOUT_OVERRIDE_NUM}" ]]; then
  EXTRA_ARG_SUFFIX="${EXTRA_ARG_SUFFIX},--timeout-s=${TIMEOUT_OVERRIDE_NUM}"
fi
if [[ -n "${RUN_BUDGET_CAP_USD}" ]]; then
  EXTRA_ARG_SUFFIX="${EXTRA_ARG_SUFFIX},--run-budget-cap-usd=${RUN_BUDGET_CAP_USD}"
fi
if [[ -n "${WO_ID}" ]]; then
  EXTRA_ARG_SUFFIX="${EXTRA_ARG_SUFFIX},--wo-id=${WO_ID}"
fi
ACTION_NAME="run-tier2-burst"
TASK_COUNT_ARG=""
if [[ "${W16_WAVE5}" -eq 1 ]]; then
  ACTION_NAME="run-w16-wave5-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W15_CONNECTIVITY}" -eq 1 ]]; then
  ACTION_NAME="run-w15-connectivity-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W14_FRP11}" -eq 1 ]]; then
  ACTION_NAME="run-w14-frp11-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W13_FRP}" -eq 1 ]]; then
  ACTION_NAME="run-w13-frp-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W13_EDGES}" -eq 1 ]]; then
  ACTION_NAME="run-w13-edges-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W12_NOCTURNAL}" -eq 1 ]]; then
  ACTION_NAME="run-w12-nocturnal-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W11_CATHEDRAL}" -eq 1 ]]; then
  ACTION_NAME="run-w11-cathedral-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W10_SELF_PLAY}" -eq 1 ]]; then
  ACTION_NAME="run-w10-self-play-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${W9_HARVEST}" -eq 1 ]]; then
  ACTION_NAME="run-w9-harvest-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${REM_BURST}" -eq 1 ]]; then
  ACTION_NAME="run-rem-burst"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${OBSTRUCTION_FLIGHT}" -eq 1 ]]; then
  ACTION_NAME="run-obstruction-flight"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${BLIND_THERMO_FLIGHT}" -eq 1 ]]; then
  ACTION_NAME="run-blind-thermo-flight"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${EXO_ASTRO_FLIGHT}" -eq 1 ]]; then
  ACTION_NAME="run-exo-astro-flight"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
elif [[ "${YEAR_END_SOAK}" -eq 1 ]]; then
  ACTION_NAME="run-year-end-soak"
  TASK_COUNT_ARG=",--task-count=${TASKS}"
fi
PARALLEL_FLAGS=()
if [[ -n "${PARALLELISM}" ]]; then
  PARALLEL_FLAGS+=("--parallelism=${PARALLELISM}")
fi
SHA_ENV=""
if [[ -n "${GIT_HEAD_SHA}" ]]; then
  SHA_ENV=",DREAMLAND_GIT_HEAD_SHA=${GIT_HEAD_SHA}"
fi
RUN_ENV=""
if [[ "${W16_WAVE5}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W16_WAVE5_RUN_ID=${RUN_ID}"
elif [[ "${W15_CONNECTIVITY}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W15_CONNECTIVITY_RUN_ID=${RUN_ID}"
elif [[ "${W14_FRP11}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W14_FRP11_RUN_ID=${RUN_ID}"
elif [[ "${W13_FRP}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W13_FRP_RUN_ID=${RUN_ID}"
elif [[ "${W13_EDGES}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W13_EDGES_RUN_ID=${RUN_ID}"
elif [[ "${W12_NOCTURNAL}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W12_NOCTURNAL_RUN_ID=${RUN_ID}"
elif [[ "${W11_CATHEDRAL}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W11_CATHEDRAL_RUN_ID=${RUN_ID}"
elif [[ "${W10_SELF_PLAY}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W10_SELF_PLAY_RUN_ID=${RUN_ID}"
elif [[ "${W9_HARVEST}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_W9_HARVEST_RUN_ID=${RUN_ID}"
elif [[ "${REM_BURST}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_REM_BURST_RUN_ID=${RUN_ID}"
elif [[ "${OBSTRUCTION_FLIGHT}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_OBSTRUCTION_RUN_ID=${RUN_ID}"
elif [[ "${BLIND_THERMO_FLIGHT}" -eq 1 && -n "${RUN_ID}" ]]; then
  RUN_ENV=",DREAMLAND_BLIND_THERMO_RUN_ID=${RUN_ID}"
fi

if [[ "${PROFILE}" == "cpu-free" ]]; then
  JOB_NAME="dream-cpu-sleep-job"
  echo "Project Dreamland v25.0.0 — Cloud Run Sleep Job (${PROFILE} | free-tier 240k vCPU-s / 450k GiB-s)"
  run_or_preview gcloud run jobs deploy "${JOB_NAME}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --region="${REGION}" \
    --image="${CPU_IMAGE_URI}" \
    --service-account="${SA_EMAIL}" \
    --cpu=2 \
    --memory=2Gi \
    --max-retries=0 \
    "${TASK_TIMEOUT_FLAG}" \
    --tasks="${TASKS}" \
    "${PARALLEL_FLAGS[@]}" \
    --args="--action=${ACTION_NAME},--profile=cpu-free,--shape=cpu-free,--scale=production,--persist-gcs${TASK_COUNT_ARG}${RUN_ID_SUFFIX}${BATCH_ARG_SUFFIX}${EXTRA_ARG_SUFFIX},--json" \
    --set-env-vars="DREAMLAND_GCS_BUCKET=${BUCKET_NAME},XLA_PYTHON_CLIENT_PREALLOCATE=false,JAX_ENABLE_X64=1,JAX_DEFAULT_MATMUL_PRECISION=highest,JAX_COMPILATION_CACHE_DIR=/tmp/dreamland_xla_cache${SHA_ENV}${RUN_ENV}" \
    --labels="managed-by=project-dreamland,version=v25-0-0,work-package=wp4,profile=cpu-free" \
    --quiet
else
  JOB_NAME="dream-l4-sleep-job"
  L4_SHAPE_FLAGS=(--cpu=4 --memory=16Gi)
  if [[ "${SHAPE}" == "l4-8c32g" ]]; then
    L4_SHAPE_FLAGS=(--cpu=8 --memory=32Gi)
  fi
  echo "Project Dreamland v25.0.0 — Cloud Run Sleep Job (${PROFILE} / ${SHAPE} | tasks=${TASKS} | timeout=${TASK_TIMEOUT} | non-zonal NVIDIA L4 GPU)"
  run_or_preview gcloud run jobs deploy "${JOB_NAME}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --region="${REGION}" \
    --image="${L4_IMAGE_URI}" \
    --service-account="${SA_EMAIL}" \
    "${L4_SHAPE_FLAGS[@]}" \
    --gpu=1 \
    --gpu-type=nvidia-l4 \
    --no-gpu-zonal-redundancy \
    --max-retries=0 \
    "${TASK_TIMEOUT_FLAG}" \
    --tasks="${TASKS}" \
    "${PARALLEL_FLAGS[@]}" \
    --args="--action=${ACTION_NAME},--profile=gpu-l4,--shape=${SHAPE},--scale=production,--use-jax-mjx,--persist-gcs${TASK_COUNT_ARG}${RUN_ID_SUFFIX}${BATCH_ARG_SUFFIX}${EXTRA_ARG_SUFFIX},--json" \
    --set-env-vars="DREAMLAND_GCS_BUCKET=${BUCKET_NAME},XLA_PYTHON_CLIENT_PREALLOCATE=false,JAX_ENABLE_X64=1,JAX_DEFAULT_MATMUL_PRECISION=highest,JAX_COMPILATION_CACHE_DIR=/tmp/dreamland_xla_cache,MUJOCO_GL=egl,DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF=true${SHA_ENV}${RUN_ENV}" \
    --labels="managed-by=project-dreamland,version=v25-0-0,work-package=wp4,profile=gpu-l4" \
    --quiet
fi

if [[ "${EXECUTE_JOB}" -eq 1 ]]; then
  EXEC_WAIT_FLAG="--wait"
  if [[ "${ASYNC_EXEC}" -eq 1 ]]; then
    EXEC_WAIT_FLAG="--async"
  fi
  run_or_preview gcloud run jobs execute "${JOB_NAME}" \
    --project="${PROJECT_ID}" \
    "${BILLING_ARGS[@]}" \
    --region="${REGION}" \
    "${EXEC_WAIT_FLAG}" \
    --quiet
fi

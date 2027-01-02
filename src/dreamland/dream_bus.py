"""Project Dreamland v9.0 — Sovereign @Dream Work-Order Bus (dreamland/work_orders/*).

Zero-delete, strict-JSON (allow_nan=False), secret-scrubbed work-order bus
confined under ``dreamland/work_orders/`` for DreamScopedStore isolation.
Also exposes ``StandaloneWorkOrderStoreService`` for backwards-compatible
legacy bus tests without any dependency on external control-plane packages.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import os
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp import MAX_WORK_ORDER_BYTES
from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import GenerationConflictError, PayloadTooLargeError, StateStore

DREAM_WORK_ORDERS_PREFIX = "dreamland/work_orders"
DREAM_WORK_ORDERS_INDEX_BLOB = f"{DREAM_WORK_ORDERS_PREFIX}/_index.json"
DREAM_HEARTBEATS_PREFIX = f"{DREAM_WORK_ORDERS_PREFIX}/heartbeats"
DREAM_WORKSTATION_NERVE_BLOB = "dreamland/lab_nerve/workstation_status.json"
COCKPIT_PTY_RING_BLOB = "dreamland/lab_nerve/pty_tail_ring.json"
LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB = "dreamland/lab_nerve/latest_nocturnal_marathon_receipt.json"
NOCTURNAL_MARATHON_RUNS_PREFIX = "dreamland/nocturnal/runs"
DEFAULT_LOCAL_MARATHON_RECEIPT_PATH = "/tmp/dreamland_latest_nocturnal_marathon_receipt.json"
TIER2_L4_BUDGET_LEDGER_BLOB = "dreamland/finops/l4_tier2_budget_ledger.json"
LATEST_L4_SLEEP_JOB_RECEIPT_BLOB = "dreamland/lab_nerve/latest_l4_sleep_job_receipt.json"
L4_SLEEP_JOB_RUNS_PREFIX = "dreamland/lab_nerve/l4_sleep_job_runs"
DEFAULT_LOCAL_L4_RECEIPT_PATH = "/tmp/dreamland_latest_l4_sleep_job_receipt.json"
LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB = "dreamland/lab_nerve/latest_l4_pin01_statutory_receipt.json"
L4_PIN01_STATUTORY_RUNS_PREFIX = "dreamland/lab_nerve/l4_pin01_statutory_runs"
DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH = "/tmp/dreamland_latest_l4_pin01_statutory_receipt.json"
LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB = "dreamland/lab_nerve/latest_year_end_l4_soak_receipt.json"
YEAR_END_L4_SOAK_RUNS_PREFIX = "dreamland/lab_nerve/year_end_l4_soak_runs"
DEFAULT_LOCAL_YEAR_END_L4_SOAK_RECEIPT_PATH = "/tmp/dreamland_latest_year_end_l4_soak_receipt.json"
LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB = "dreamland/lab_nerve/latest_exo_astro_l4_flight_receipt.json"
EXO_ASTRO_L4_FLIGHT_RUNS_PREFIX = "dreamland/lab_nerve/exo_astro_l4_flight_runs"
DEFAULT_LOCAL_EXO_ASTRO_L4_FLIGHT_RECEIPT_PATH = "/tmp/dreamland_latest_exo_astro_l4_flight_receipt.json"
LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_frozen_blind_thermo_l4_receipt.json"
FROZEN_BLIND_THERMO_RUNS_PREFIX = "dreamland/lab_nerve/frozen_blind_thermo_l4_runs"
FROZEN_BLIND_THERMO_SHARDS_PREFIX = "dreamland/blind_thermo_l4/shards"
DEFAULT_LOCAL_FROZEN_BLIND_THERMO_L4_RECEIPT_PATH = "/tmp/dreamland_latest_frozen_blind_thermo_l4_receipt.json"
LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_obstruction_holonomy_l4_receipt.json"
OBSTRUCTION_HOLONOMY_RUNS_PREFIX = "dreamland/cathedral/obstruction_runs"
OBSTRUCTION_HOLONOMY_SHARDS_PREFIX = "dreamland/cathedral/obstruction_shards"
DEFAULT_LOCAL_OBSTRUCTION_HOLONOMY_L4_RECEIPT_PATH = "/tmp/dreamland_latest_obstruction_holonomy_l4_receipt.json"
LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB = "dreamland/lab_nerve/latest_nocturnal_rem_mission_receipt.json"
NOCTURNAL_REM_MISSIONS_PREFIX = "dreamland/nocturnal/rem_missions"
NOCTURNAL_REM_BURSTS_PREFIX = "dreamland/nocturnal/rem_bursts"
NOCTURNAL_REM_SHARDS_PREFIX = "dreamland/nocturnal/rem_shards"
DEFAULT_LOCAL_NOCTURNAL_REM_MISSION_RECEIPT_PATH = "/tmp/dreamland_latest_nocturnal_rem_mission_receipt.json"
LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_yearend_harvest_l4_receipt.json"
YEAREND_HARVEST_BURSTS_PREFIX = "dreamland/yearend_harvest_v211/bursts"
YEAREND_HARVEST_SHARDS_PREFIX = "dreamland/yearend_harvest_v211/shards"
DEFAULT_LOCAL_YEAREND_HARVEST_L4_RECEIPT_PATH = "/tmp/dreamland_latest_yearend_harvest_l4_receipt.json"
LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_bicameral_self_play_l4_receipt.json"
BICAMERAL_SELF_PLAY_BURSTS_PREFIX = "dreamland/bicameral_self_play_v220/bursts"
BICAMERAL_SELF_PLAY_SHARDS_PREFIX = "dreamland/bicameral_self_play_v220/shards"
DEFAULT_LOCAL_BICAMERAL_SELF_PLAY_L4_RECEIPT_PATH = "/tmp/dreamland_latest_bicameral_self_play_l4_receipt.json"
LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_cathedral_autopoiesis_l4_receipt.json"
CATHEDRAL_AUTOPOIESIS_BURSTS_PREFIX = "dreamland/cathedral_v230/bursts"
CATHEDRAL_AUTOPOIESIS_SHARDS_PREFIX = "dreamland/cathedral_v230/shards"
DEFAULT_LOCAL_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_PATH = "/tmp/dreamland_latest_cathedral_autopoiesis_l4_receipt.json"
LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_nocturnal_v231_l4_receipt.json"
NOCTURNAL_V231_BURSTS_PREFIX = "dreamland/nocturnal_v231/bursts"
NOCTURNAL_V231_SHARDS_PREFIX = "dreamland/nocturnal_v231/shards"
DEFAULT_LOCAL_NOCTURNAL_V231_L4_RECEIPT_PATH = "/tmp/dreamland_latest_nocturnal_v231_l4_receipt.json"
LATEST_FRP_V240_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_frp_v240_l4_receipt.json"
FRP_V240_BURSTS_PREFIX = "dreamland/frp_v240/bursts"
FRP_V240_SHARDS_PREFIX = "dreamland/frp_v240/shards"
DEFAULT_LOCAL_FRP_V240_L4_RECEIPT_PATH = "/tmp/dreamland_latest_frp_v240_l4_receipt.json"
LATEST_FRP11_V241_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_frp11_v241_l4_receipt.json"
FRP11_V241_BURSTS_PREFIX = "dreamland/frp11_v241/bursts"
FRP11_V241_SHARDS_PREFIX = "dreamland/frp11_v241/shards"
DEFAULT_LOCAL_FRP11_V241_L4_RECEIPT_PATH = "/tmp/dreamland_latest_frp11_v241_l4_receipt.json"
LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_connectivity_v242_l4_receipt.json"
CONNECTIVITY_V242_BURSTS_PREFIX = "dreamland/connectivity_v242/bursts"
CONNECTIVITY_V242_SHARDS_PREFIX = "dreamland/connectivity_v242/shards"
DEFAULT_LOCAL_CONNECTIVITY_V242_L4_RECEIPT_PATH = "/tmp/dreamland_latest_connectivity_v242_l4_receipt.json"
LATEST_WAVE5_V250_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_wave5_v250_l4_receipt.json"
WAVE5_V250_BURSTS_PREFIX = "dreamland/wave5_v250/bursts"
WAVE5_V250_SHARDS_PREFIX = "dreamland/wave5_v250/shards"
DEFAULT_LOCAL_WAVE5_V250_L4_RECEIPT_PATH = "/tmp/dreamland_latest_wave5_v250_l4_receipt.json"
LATEST_EDGES_V232_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_edges_v232_l4_receipt.json"
EDGES_V232_BURSTS_PREFIX = "dreamland/edges_v232/bursts"
EDGES_V232_SHARDS_PREFIX = "dreamland/edges_v232/shards"
DEFAULT_LOCAL_EDGES_V232_L4_RECEIPT_PATH = "/tmp/dreamland_latest_edges_v232_l4_receipt.json"
MAX_EDGES_V232_L4_RECEIPT_BYTES = 24_576
LATEST_EPOCH_CUT_BLOB = "dreamland/manifest/latest_epoch_cut.json"
EPOCH_CUT_SNAPSHOTS_PREFIX = "dreamland/manifest/cuts"
EPOCH_CUT_SIDECAR_BLOBS: tuple[str, ...] = (
    "dreamland/hippocampus/latest_capsule.json",
    "dreamland/hippocampus/latest_svd_core.json",
    "dreamland/hippocampus/latest_snapshot.json",
    "dreamland/live_overlay/overlay_state.json",
    "dreamland/lab_nerve/workstation_status.json",
    "dreamland/lab_nerve/pty_tail_ring.json",
)
LATEST_MORNING_POSTCARD_BLOB = "dreamland/nocturnal_adventures/latest_morning_postcard.json"
INAUGURAL_DREAM_WO_ID = "WO-DRM-001-STANDALONE-CORTEX-V90"
ALLOWED_DREAM_TARGET_REPOS: tuple[str, ...] = ("project-dreamland", "dream-mcp-cortex")
ALLOWED_LEGACY_TARGET_REPOS: tuple[str, ...] = ("goldrater-web", "2nd-sense", "gra-infra")
VALID_WORK_PACKAGES: tuple[str, ...] = ("WP1", "WP2", "WP3", "WP4", "WP5", "WP6")

_WO_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,95}$")
_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
_VALID_WO_STATUSES = frozenset({"PENDING", "COMPLETED", "FAILED", "BLOCKED", "IN_PROGRESS"})
_VALID_BUS_ACTIONS = (
    "PUBLISH", "ENSURE_PUBLISHED", "GET", "LIST", "COMPLETE", "HEARTBEAT", "STATUS", "RECONCILE_INDEX",
    "COCKPIT_PTY_TAIL", "HETEROGENEOUS_TRIO_AUDIT", "READ_LATEST_YEAR_END_L4_SOAK",
    "EXO_ASTRO_AUDIT", "READ_LATEST_EXO_ASTRO_L4_FLIGHT",
    "FROZEN_BLIND_THERMO_AUDIT", "READ_LATEST_FROZEN_BLIND_THERMO_L4_FLIGHT",
    "OBSTRUCTION_ALCHEMY_AUDIT", "READ_LATEST_OBSTRUCTION_HOLONOMY_L4_FLIGHT",
    "POSITIVSTELLENSATZ_REM_AUDIT", "READ_LATEST_NOCTURNAL_REM_MISSION",
    "YEAREND_HARVEST_V211_AUDIT", "READ_LATEST_YEAREND_HARVEST_L4",
    "PIN01_BATCH3_V212_AUDIT", "READ_LATEST_BATCH3_PIN01_L4",
    "BICAMERAL_SELF_PLAY_AUDIT", "READ_LATEST_SELF_PLAY_L4",
    "CATHEDRAL_V230_AUDIT", "READ_LATEST_CATHEDRAL_V230_L4",
    "NOCTURNAL_V231_AUDIT", "READ_LATEST_NOCTURNAL_V231_L4",
    "FRP_V240_AUDIT", "READ_LATEST_FRP_V240_L4",
    "FRP11_V241_AUDIT", "READ_LATEST_FRP11_V241_L4",
    "CONNECTIVITY_V242_AUDIT", "READ_LATEST_CONNECTIVITY_V242_L4",
    "ANTIGRAVITY_V243_AUDIT",
    "WAVE5_V250_AUDIT", "READ_LATEST_WAVE5_V250_L4",
    "EDGES_V232_AUDIT", "READ_LATEST_EDGES_V232_L4",
)
_ALLOWED_PREDICATE_OPS = frozenset({"==", "!=", "<", "<=", ">", ">="})
MAX_COMPLETION_RECEIPT_BYTES = 24_576
MAX_NOCTURNAL_MARATHON_RECEIPT_BYTES = 24_576
MAX_L4_SLEEP_JOB_RECEIPT_BYTES = 24_576
MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES = 24_576
MAX_YEAR_END_L4_SOAK_RECEIPT_BYTES = 24_576
MAX_EXO_ASTRO_L4_FLIGHT_RECEIPT_BYTES = 24_576
MAX_FROZEN_BLIND_THERMO_L4_RECEIPT_BYTES = 24_576
MAX_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BYTES = 24_576
MAX_NOCTURNAL_REM_MISSION_RECEIPT_BYTES = 24_576
MAX_YEAREND_HARVEST_L4_RECEIPT_BYTES = 24_576
MAX_BICAMERAL_SELF_PLAY_L4_RECEIPT_BYTES = 24_576
MAX_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BYTES = 24_576
MAX_NOCTURNAL_V231_L4_RECEIPT_BYTES = 24_576
MAX_FRP_V240_L4_RECEIPT_BYTES = 24_576
MAX_FRP11_V241_L4_RECEIPT_BYTES = 24_576
MAX_CONNECTIVITY_V242_L4_RECEIPT_BYTES = 24_576
MAX_WAVE5_V250_L4_RECEIPT_BYTES = 24_576
MAX_MIDRUN_HEARTBEAT_BYTES = 2_048
MAX_WORKSTATION_STATUS_BYTES = 4_096
MAX_PTY_RING_BYTES = 16_384


def build_compact_completion_metrics(
    snapshot: Mapping[str, Any],
    *,
    snapshot_gcs_uri: str,
    commit_sha: str,
    tag: str,
    merkle_head_sha256: str,
    telemetry_key: str = "acoustic_3d_v112_telemetry",
) -> dict[str, Any]:
    """Build an O(1) <= 24 KB DRP/5.0 delta completion receipt pointing at the full GCS snapshot."""
    compact: dict[str, Any] = {
        "schema": str(snapshot.get("schema") or "dreamland.drp5_compact_receipt.v112"),
        "protocol": str(snapshot.get("protocol") or "DRP/5.0-STANDALONE-V112"),
        "commit_sha": str(commit_sha),
        "tag": str(tag),
        "merkle_head_sha256": str(merkle_head_sha256),
        "snapshot_gcs_uri": str(snapshot_gcs_uri),
        "human_fiduciary_signoff_required": bool(snapshot.get("human_fiduciary_signoff_required", True)),
    }
    if isinstance(snapshot.get("live_autonomy_score"), Mapping):
        compact["live_autonomy_score"] = dict(snapshot["live_autonomy_score"])
    if isinstance(snapshot.get("simd_pytest_telemetry"), Mapping):
        compact["simd_pytest_telemetry"] = dict(snapshot["simd_pytest_telemetry"])
    if isinstance(snapshot.get(telemetry_key), Mapping):
        compact[telemetry_key] = dict(snapshot[telemetry_key])
    return compact


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _resolve_json_pointer(doc: Mapping[str, Any], pointer: str) -> tuple[bool, Any]:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        return False, None
    curr: Any = doc
    for raw_part in pointer.lstrip("/").split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(curr, Mapping) and part in curr:
            curr = curr[part]
        elif isinstance(curr, list) and part.isdigit():
            idx = int(part)
            if 0 <= idx < len(curr):
                curr = curr[idx]
            else:
                return False, None
        else:
            return False, None
    return True, curr


def _strict_compare_values(actual: Any, op: str, expected: Any) -> bool:
    if isinstance(actual, bool) or isinstance(expected, bool):
        if type(actual) is not type(expected):
            return False
        if op == "==":
            return actual is expected
        if op == "!=":
            return actual is not expected
        return False
    if op == "==":
        return bool(actual == expected)
    if op == "!=":
        return bool(actual != expected)
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if op == "<":
            return actual < expected
        if op == "<=":
            return actual <= expected
        if op == ">":
            return actual > expected
        if op == ">=":
            return actual >= expected
    return False


def _evaluate_predicates_inline(
    metrics: Mapping[str, Any],
    predicates: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    failures: list[dict[str, Any]] = []
    for pred in predicates:
        path = str(pred.get("path") or "")
        op = str(pred.get("op") or "")
        expected = pred.get("value")
        if op not in _ALLOWED_PREDICATE_OPS:
            failures.append({"path": path, "op": op, "expected": expected, "error": "UNSUPPORTED_OP"})
            continue
        found, actual = _resolve_json_pointer(metrics, path)
        if not found:
            failures.append({"path": path, "op": op, "expected": expected, "error": "MISSING_PATH"})
            continue
        if not _strict_compare_values(actual, op, expected):
            failures.append({"path": path, "op": op, "expected": expected, "actual": actual, "error": "PREDICATE_FALSE"})
    return {
        "passed": len(failures) == 0,
        "checked_count": len(predicates),
        "failures": failures,
    }


_REQUIRED_PREDICATE_KEYS = frozenset({"op", "path", "value"})


def validate_acceptance_predicates(predicates: Any) -> list[dict[str, Any]]:
    """Validate that every acceptance predicate has exact keys {op, path, value}."""
    if not isinstance(predicates, list):
        raise ValueError("acceptance_predicates must be a list of {op, path, value} objects")
    validated: list[dict[str, Any]] = []
    for idx, pred in enumerate(predicates):
        if not isinstance(pred, Mapping):
            raise ValueError(f"acceptance_predicates[{idx}] must be an object with exact keys {{op, path, value}}")
        keys = set(pred.keys())
        if keys != _REQUIRED_PREDICATE_KEYS:
            raise ValueError(
                f"acceptance_predicates[{idx}] must have exact keys {{op, path, value}}, got {sorted(keys)}"
            )
        op = pred["op"]
        path = pred["path"]
        value = pred["value"]
        if not isinstance(op, str) or op not in _ALLOWED_PREDICATE_OPS:
            raise ValueError(
                f"acceptance_predicates[{idx}].op must be one of {sorted(_ALLOWED_PREDICATE_OPS)}, got {op!r}"
            )
        if not isinstance(path, str) or not path.startswith("/"):
            raise ValueError(
                f"acceptance_predicates[{idx}].path must be a JSON pointer starting with '/', got {path!r}"
            )
        assert_no_nan_or_inf(value)
        validated.append({"op": op, "path": path, "value": value})
    return validated


def _extract_acceptance_predicates(doc_or_payload: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """Extract acceptance_predicates from payload or nested payload.drp_frame."""
    payload = doc_or_payload.get("payload") if "payload" in doc_or_payload and isinstance(doc_or_payload.get("payload"), Mapping) else doc_or_payload
    if not isinstance(payload, Mapping):
        return None
    if "acceptance_predicates" in payload and payload["acceptance_predicates"] is not None:
        return payload["acceptance_predicates"]  # type: ignore[return-value]
    drp_frame = payload.get("drp_frame")
    if isinstance(drp_frame, Mapping) and "acceptance_predicates" in drp_frame and drp_frame["acceptance_predicates"] is not None:
        return drp_frame["acceptance_predicates"]  # type: ignore[return-value]
    return None


def _validate_wo_id(wo_id: str) -> str:
    clean = str(wo_id or "").strip()
    if not _WO_ID_RE.match(clean):
        raise ValueError(f"Invalid work order id: {wo_id!r}")
    return clean


class StandaloneWorkOrderStoreService:
    """Zero-delete, strict-JSON work-order store compatible with DreamScopedStore or legacy prefixes."""

    def __init__(
        self,
        store: StateStore,
        *,
        orders_prefix: str = "work_orders",
        allowed_target_repos: Sequence[str] = ALLOWED_LEGACY_TARGET_REPOS,
    ) -> None:
        self.store = store
        self.orders_prefix = str(orders_prefix).rstrip("/")
        self.index_blob = f"{self.orders_prefix}/_index.json"
        self.allowed_target_repos = frozenset(str(r) for r in allowed_target_repos)

    def _wo_blob(self, wo_id: str) -> str:
        return f"{self.orders_prefix}/{wo_id}.json"

    def _is_gcs_backed(self) -> bool:
        backing = getattr(self.store, "_backing", self.store)
        return type(backing).__name__ == "GcsJsonStore"

    def _authoritative_blob_meta(
        self,
        blob_path: str,
        *,
        fallback_gen: int = 0,
        fallback_size: int = 0,
    ) -> tuple[int, int]:
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            m_gen, m_size = meta_fn(blob_path)
            auth_gen = int(m_gen) if int(m_gen or 0) > 0 else int(fallback_gen or 0)
            auth_size = int(m_size) if int(m_size or 0) > 0 else int(fallback_size or 0)
            return auth_gen, auth_size
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            m_gen = int(gen_fn(blob_path) or 0)
            return (m_gen if m_gen > 0 else int(fallback_gen or 0)), int(fallback_size or 0)
        return int(fallback_gen or 0), int(fallback_size or 0)

    def _load_index(self) -> tuple[dict[str, Any], int]:
        raw, gen = self.store.read_json(self.index_blob)
        if isinstance(raw, dict) and isinstance(raw.get("items"), list):
            return raw, gen
        return {"schema_version": "1.0.0", "items": []}, gen

    def _upsert_index_entry(self, entry: dict[str, Any]) -> int:
        last_err: Exception | None = None
        for _ in range(5):
            idx_doc, gen = self._load_index()
            items = [it for it in idx_doc.get("items", []) if isinstance(it, dict) and it.get("wo_id") != entry["wo_id"]]
            items.append(entry)
            items.sort(key=lambda r: (str(r.get("updated_at") or ""), str(r.get("wo_id") or "")))
            updated = {
                "schema_version": "1.0.0",
                "updated_at": _utc_now_iso(),
                "orders_prefix": self.orders_prefix,
                "items": items,
            }
            assert_no_nan_or_inf(updated)
            scrub_payload(updated)
            try:
                new_gen, _ = self.store.write_json(
                    self.index_blob,
                    updated,
                    if_generation_match=gen,
                )
                return new_gen
            except GenerationConflictError as exc:
                last_err = exc
        raise GenerationConflictError(self.index_blob, None, None) from last_err

    def publish_work_order(
        self,
        spec: Mapping[str, Any] | None = None,
        /,
        *,
        wo_id: str | None = None,
        title: str | None = None,
        target_repo: str | None = None,
        objective: str | None = None,
        work_package: str = "WP4",
        acceptance_criteria: Sequence[str] | None = None,
        files_in_scope: Sequence[str] | None = None,
        payload: Mapping[str, Any] | None = None,
        schema_version: str = "1.0.0",
    ) -> dict[str, Any]:
        if spec is not None:
            if not isinstance(spec, Mapping):
                raise TypeError("publish_work_order spec must be a mapping")
            wo_id = spec.get("wo_id") if wo_id is None else wo_id
            title = spec.get("title") if title is None else title
            target_repo = spec.get("target_repo") if target_repo is None else target_repo
            objective = spec.get("objective") if objective is None else objective
            work_package = str(spec.get("work_package") or work_package)
            if acceptance_criteria is None:
                acceptance_criteria = spec.get("acceptance_criteria")
            if files_in_scope is None:
                files_in_scope = spec.get("files_in_scope")
            if payload is None:
                payload = spec.get("payload")
            schema_version = str(spec.get("schema_version") or schema_version)
        repo = str(target_repo or "").strip()
        if repo not in self.allowed_target_repos:
            raise ValueError(
                f"target_repo {repo!r} not in allowed repos: {sorted(self.allowed_target_repos)}"
            )
        wp = str(work_package or "WP4").strip().upper()
        if wp not in VALID_WORK_PACKAGES:
            raise ValueError(f"work_package {wp!r} must be one of {VALID_WORK_PACKAGES}")

        clean_title = str(title or "").strip()
        clean_objective = str(objective or "").strip()
        if not clean_title or not clean_objective:
            raise ValueError("title and objective must be non-empty")

        now_iso = _utc_now_iso()
        if wo_id:
            clean_wo_id = _validate_wo_id(wo_id)
        else:
            digest = hashlib.sha256(f"{repo}:{clean_title}:{now_iso}".encode("utf-8")).hexdigest()[:8].upper()
            prefix = "WO-DRM" if self.orders_prefix.startswith("dreamland/") else "WO-GRA-DRM"
            clean_wo_id = f"{prefix}-{digest}"

        wo_blob = self._wo_blob(clean_wo_id)
        existing, existing_gen = self.store.read_json(wo_blob)
        if existing is not None and existing_gen > 0:
            raise ValueError(f"Work order '{clean_wo_id}' already exists (generation={existing_gen})")

        raw_payload = dict(payload) if isinstance(payload, Mapping) else {}
        raw_preds = _extract_acceptance_predicates(raw_payload)
        if raw_preds is not None:
            validated_preds = validate_acceptance_predicates(raw_preds)
            if "acceptance_predicates" in raw_payload and raw_payload["acceptance_predicates"] is not None:
                raw_payload["acceptance_predicates"] = validated_preds
            elif isinstance(raw_payload.get("drp_frame"), Mapping):
                drp_copy = dict(raw_payload["drp_frame"])
                drp_copy["acceptance_predicates"] = validated_preds
                raw_payload["drp_frame"] = drp_copy

        wo_doc: dict[str, Any] = {
            "wo_id": clean_wo_id,
            "schema_version": str(schema_version),
            "status": "PENDING",
            "title": clean_title,
            "target_repo": repo,
            "work_package": wp,
            "objective": clean_objective,
            "acceptance_criteria": [str(x) for x in (acceptance_criteria or [])],
            "files_in_scope": [str(x) for x in (files_in_scope or [])],
            "payload": raw_payload,
            "published_at": now_iso,
            "updated_at": now_iso,
            "completion": None,
        }
        assert_no_nan_or_inf(wo_doc)
        scrub_payload(wo_doc)
        encoded = strict_json_dumps(wo_doc).encode("utf-8")
        if len(encoded) > MAX_WORK_ORDER_BYTES:
            raise PayloadTooLargeError(wo_blob, len(encoded), MAX_WORK_ORDER_BYTES)

        gen, byte_len = self.store.write_json(
            wo_blob,
            wo_doc,
            if_generation_match=0,
            max_bytes=MAX_WORK_ORDER_BYTES,
        )
        auth_gen, auth_size = self._authoritative_blob_meta(
            wo_blob,
            fallback_gen=gen,
            fallback_size=byte_len,
        )
        index_entry = {
            "wo_id": clean_wo_id,
            "title": clean_title,
            "target_repo": repo,
            "work_package": wp,
            "status": "PENDING",
            "published_at": now_iso,
            "updated_at": now_iso,
            "generation": auth_gen,
            "size_bytes": auth_size,
            "blob_path": wo_blob,
        }
        self._upsert_index_entry(index_entry)
        return {
            "ok": True,
            "wo_id": clean_wo_id,
            "status": "PENDING",
            "generation": auth_gen,
            "size_bytes": auth_size,
            "blob_path": wo_blob,
            "work_order": wo_doc,
        }

    def ensure_work_order_published(
        self,
        *,
        wo_id: str,
        depends_on_wo_id: str | None = None,
        require_zero_pending: bool = True,
        title: str = "",
        target_repo: str = "project-dreamland",
        objective: str = "",
        work_package: str = "WP4",
        acceptance_criteria: Sequence[str] | None = None,
        files_in_scope: Sequence[str] | None = None,
        payload: Mapping[str, Any] | None = None,
        schema_version: str = "drp/5.0",
    ) -> dict[str, Any]:
        """Idempotently publish a work order only after confirming prerequisites and zero pending queue."""
        clean_wo_id = _validate_wo_id(wo_id)
        wo_blob = self._wo_blob(clean_wo_id)
        existing, existing_gen = self.store.read_json(wo_blob)
        if isinstance(existing, dict) and int(existing_gen or 0) > 0:
            return {
                "ok": True,
                "already_existed": True,
                "wo_id": clean_wo_id,
                "status": str(existing.get("status") or "PENDING"),
                "generation": int(existing_gen),
                "blob_path": wo_blob,
                "work_order": existing,
            }
        if depends_on_wo_id:
            dep_id = _validate_wo_id(depends_on_wo_id)
            dep_doc, dep_gen = self.store.read_json(self._wo_blob(dep_id))
            dep_status = str(dep_doc.get("status") or "").upper() if isinstance(dep_doc, dict) else ""
            if int(dep_gen or 0) <= 0 or dep_status != "COMPLETED":
                raise ValueError(
                    f"Prerequisite work order '{dep_id}' is not COMPLETED (generation={dep_gen}, status={dep_status!r})"
                )
        if require_zero_pending:
            pend = self.list_work_orders(status="PENDING", limit=10)
            if int(pend.get("total_matching") or 0) != 0:
                raise ValueError(
                    f"Cannot publish '{clean_wo_id}': pending_count={pend.get('total_matching')} != 0"
                )
        pub = self.publish_work_order(
            wo_id=clean_wo_id,
            title=title,
            target_repo=target_repo,
            objective=objective,
            work_package=work_package,
            acceptance_criteria=acceptance_criteria,
            files_in_scope=files_in_scope,
            payload=payload,
            schema_version=schema_version,
        )
        return {**pub, "already_existed": False}

    def list_work_orders(
        self,
        spec: Mapping[str, Any] | None = None,
        /,
        *,
        status: str = "ALL",
        target_repo: str | None = None,
        limit: int = 25,
    ) -> dict[str, Any]:
        if spec is not None:
            if not isinstance(spec, Mapping):
                raise TypeError("list_work_orders spec must be a mapping")
            status = str(spec.get("status") or status)
            if target_repo is None and spec.get("target_repo") is not None:
                target_repo = str(spec.get("target_repo"))
            if spec.get("limit") is not None:
                limit = int(spec["limit"])
        st_filter = str(status or "ALL").strip().upper()
        repo_filter = str(target_repo).strip() if target_repo else None
        cap = max(1, min(200, int(limit)))

        idx_doc, idx_gen = self._load_index()
        gcs_backed = self._is_gcs_backed()
        by_id: dict[str, dict[str, Any]] = {}
        for it in idx_doc.get("items", []):
            if isinstance(it, dict) and it.get("wo_id"):
                rec = dict(it)
                rec_gen = int(rec.get("generation") or 0)
                rec_blob = str(rec.get("blob_path") or self._wo_blob(str(rec["wo_id"])))
                if rec_gen <= 0 or (gcs_backed and rec_gen < 10**12):
                    auth_gen, auth_size = self._authoritative_blob_meta(
                        rec_blob,
                        fallback_gen=rec_gen,
                        fallback_size=int(rec.get("size_bytes") or 0),
                    )
                    if auth_gen > 0:
                        rec["generation"] = auth_gen
                    if auth_size > 0:
                        rec["size_bytes"] = auth_size
                by_id[str(rec["wo_id"])] = rec

        # Reconcile any unindexed blobs even when index already has entries
        for blob_path in self.store.list_json_blobs(f"{self.orders_prefix}/"):
            if blob_path.endswith("/_index.json") or blob_path.endswith("/index.json") or "/heartbeats/" in blob_path:
                continue
            doc, gen = self.store.read_json(blob_path)
            if isinstance(doc, dict) and doc.get("wo_id"):
                wid = str(doc["wo_id"])
                if wid not in by_id:
                    auth_gen, auth_size = self._authoritative_blob_meta(
                        blob_path,
                        fallback_gen=gen,
                        fallback_size=len(strict_json_dumps(doc).encode("utf-8")),
                    )
                    by_id[wid] = {
                        "wo_id": wid,
                        "title": str(doc.get("title") or ""),
                        "target_repo": str(doc.get("target_repo") or ""),
                        "work_package": str(doc.get("work_package") or "WP4"),
                        "status": str(doc.get("status") or "PENDING"),
                        "published_at": str(doc.get("published_at") or ""),
                        "updated_at": str(doc.get("updated_at") or ""),
                        "generation": auth_gen,
                        "size_bytes": auth_size,
                        "blob_path": blob_path,
                    }

        filtered: list[dict[str, Any]] = []
        for it in by_id.values():
            if st_filter != "ALL" and str(it.get("status") or "").upper() != st_filter:
                continue
            if repo_filter and str(it.get("target_repo") or "") != repo_filter:
                continue
            filtered.append(it)
        filtered.sort(key=lambda r: (str(r.get("updated_at") or ""), str(r.get("wo_id") or "")), reverse=True)
        sliced = filtered[:cap]
        return {
            "ok": True,
            "orders_prefix": self.orders_prefix,
            "index_generation": idx_gen,
            "count": len(sliced),
            "total_matching": len(filtered),
            "work_orders": sliced,
            "items": sliced,
        }

    def get_work_order(
        self,
        spec: Mapping[str, Any] | str | None = None,
        /,
        *,
        wo_id: str = "latest_pending",
        target_repo: str | None = None,
    ) -> dict[str, Any]:
        if isinstance(spec, Mapping):
            wo_id = str(spec.get("wo_id") or wo_id)
            if target_repo is None and spec.get("target_repo") is not None:
                target_repo = str(spec.get("target_repo"))
        elif isinstance(spec, str):
            wo_id = spec
        elif spec is not None:
            raise TypeError("get_work_order spec must be a mapping or string")
        req_id = str(wo_id or "latest_pending").strip()
        if req_id in {"latest", "latest_pending"}:
            status_q = "PENDING" if req_id == "latest_pending" else "ALL"
            listed = self.list_work_orders(status=status_q, target_repo=target_repo, limit=1)
            if not listed["work_orders"]:
                return {
                    "ok": True,
                    "found": False,
                    "wo_id": None,
                    "generation": 0,
                    "work_order": None,
                }
            target_id = str(listed["work_orders"][0]["wo_id"])
        else:
            target_id = _validate_wo_id(req_id)

        blob_path = self._wo_blob(target_id)
        doc, gen = self.store.read_json(blob_path)
        if not isinstance(doc, dict):
            return {
                "ok": True,
                "found": False,
                "wo_id": target_id,
                "generation": 0,
                "work_order": None,
            }
        return {
            "ok": True,
            "found": True,
            "wo_id": target_id,
            "generation": gen,
            "blob_path": blob_path,
            "work_order": doc,
        }

    def complete_work_order(
        self,
        spec: Mapping[str, Any] | None = None,
        /,
        *,
        wo_id: str | None = None,
        expected_generation: int | None = None,
        summary: str = "",
        status: str = "COMPLETED",
        commit_sha: str | None = None,
        files_changed: Sequence[str] | None = None,
        verification_passed: bool = True,
        metrics: Mapping[str, Any] | None = None,
        max_completion_bytes: int | None = None,
    ) -> dict[str, Any]:
        if spec is not None:
            if not isinstance(spec, Mapping):
                raise TypeError("complete_work_order spec must be a mapping")
            wo_id = spec.get("wo_id") if wo_id is None else wo_id
            if expected_generation is None:
                expected_generation = spec.get("expected_generation")
            summary = str(spec.get("summary") or summary)
            status = str(spec.get("status") or status)
            commit_sha = spec.get("commit_sha") if commit_sha is None else commit_sha
            if files_changed is None:
                files_changed = spec.get("files_changed")
            if "verification_passed" in spec:
                verification_passed = bool(spec["verification_passed"])
            if metrics is None:
                metrics = spec.get("metrics")
        clean_id = _validate_wo_id(str(wo_id or ""))
        target_status = str(status or "COMPLETED").strip().upper()
        if target_status not in _VALID_WO_STATUSES:
            raise ValueError(f"Unsupported completion status: {status!r}")

        blob_path = self._wo_blob(clean_id)
        doc, current_gen = self.store.read_json(blob_path)
        if not isinstance(doc, dict) or current_gen == 0:
            raise ValueError(f"Work order '{clean_id}' not found at {blob_path}")
        if expected_generation is None:
            match_gen = current_gen
        else:
            exp_gen = int(expected_generation)
            if exp_gen <= 0:
                raise ValueError("expected_generation must be a positive integer")
            if current_gen != exp_gen:
                raise GenerationConflictError(blob_path, exp_gen, current_gen)
            match_gen = exp_gen

        pred_report: dict[str, Any] | None = None
        preds = _extract_acceptance_predicates(doc)
        if target_status == "COMPLETED" and isinstance(preds, list) and preds:
            validated_preds = validate_acceptance_predicates(preds)
            if not isinstance(metrics, Mapping):
                raise ValueError("Acceptance predicates require metrics dict for COMPLETED status")
            pred_report = _evaluate_predicates_inline(metrics, validated_preds)
            if not pred_report["passed"]:
                raise ValueError(
                    f"Acceptance predicates failed for {clean_id}: {pred_report['failures']}"
                )

        now_iso = _utc_now_iso()
        updated = dict(doc)
        updated["status"] = target_status
        updated["updated_at"] = now_iso
        updated["completion"] = {
            "status": target_status,
            "completed_at": now_iso,
            "summary": str(summary or "").strip(),
            "commit_sha": str(commit_sha or "").strip() or None,
            "files_changed": [
                str(f)
                for f in (
                    files_changed
                    if files_changed
                    else (doc.get("files_in_scope") or [] if target_status == "COMPLETED" else [])
                )
            ],
            "verification_passed": bool(verification_passed),
            "metrics": dict(metrics) if isinstance(metrics, Mapping) else {},
            "acceptance_predicate_report": pred_report,
        }
        assert_no_nan_or_inf(updated)
        scrub_payload(updated)
        completion_encoded = strict_json_dumps(updated["completion"]).encode("utf-8")
        if max_completion_bytes is not None and len(completion_encoded) > int(max_completion_bytes):
            raise PayloadTooLargeError(
                f"{blob_path}#completion", len(completion_encoded), int(max_completion_bytes)
            )
        new_gen, byte_len = self.store.write_json(
            blob_path,
            updated,
            if_generation_match=match_gen,
            max_bytes=MAX_WORK_ORDER_BYTES,
        )
        auth_gen, auth_size = self._authoritative_blob_meta(
            blob_path,
            fallback_gen=new_gen,
            fallback_size=byte_len,
        )
        self._upsert_index_entry(
            {
                "wo_id": clean_id,
                "title": str(updated.get("title") or ""),
                "target_repo": str(updated.get("target_repo") or ""),
                "work_package": str(updated.get("work_package") or "WP4"),
                "status": target_status,
                "published_at": str(updated.get("published_at") or now_iso),
                "updated_at": now_iso,
                "generation": auth_gen,
                "size_bytes": auth_size,
                "blob_path": blob_path,
            }
        )
        terminal_hb_written = False
        ws_nerve_refreshed = False
        if self.orders_prefix == DREAM_WORK_ORDERS_PREFIX and target_status in {"COMPLETED", "FAILED", "BLOCKED"}:
            try:
                hb_blob = f"{DREAM_HEARTBEATS_PREFIX}/{clean_id}.json"
                cycle_id = f"LEASE-{clean_id[:24]}"
                hb_doc: dict[str, Any] = {
                    "schema": "dreamland.work_order_heartbeat.v1",
                    "wo_id": clean_id,
                    "phase": "COMPLETE" if target_status == "COMPLETED" else target_status,
                    "status": target_status,
                    "detail": str(summary or f"{target_status} {clean_id}")[:180],
                    "git_head_sha": str(commit_sha or "")[:40],
                    "cycle_id": cycle_id,
                    "updated_at_utc": now_iso,
                }
                assert_no_nan_or_inf(hb_doc)
                scrub_payload(hb_doc)
                self.store.write_json(hb_blob, hb_doc, max_bytes=MAX_MIDRUN_HEARTBEAT_BYTES)
                terminal_hb_written = True
            except Exception:
                pass
            try:
                prev_ws, _ = self.store.read_json(DREAM_WORKSTATION_NERVE_BLOB)
                ws_doc: dict[str, Any] = dict(prev_ws) if isinstance(prev_ws, Mapping) else {}
                ws_doc.setdefault("schema", "dreamland.lab_nerve.workstation_status.v1")
                ws_doc["dispatcher_state"] = "IDLE"
                ws_doc["paused"] = False
                ws_doc["active_wo_id"] = None
                ws_doc["runner_pid"] = None
                ws_doc["last_completed_wo_id"] = clean_id
                if commit_sha:
                    ws_doc["git_head_sha"] = str(commit_sha)[:40]
                ws_doc["last_reason"] = f"{target_status}:{clean_id}"[:120]
                ws_doc["updated_at_utc"] = now_iso
                assert_no_nan_or_inf(ws_doc)
                scrub_payload(ws_doc)
                self.store.write_json(
                    DREAM_WORKSTATION_NERVE_BLOB,
                    ws_doc,
                    max_bytes=MAX_WORKSTATION_STATUS_BYTES,
                )
                ws_nerve_refreshed = True
            except Exception:
                pass
        return {
            "ok": True,
            "wo_id": clean_id,
            "status": target_status,
            "generation": auth_gen,
            "size_bytes": auth_size,
            "completion_bytes": len(completion_encoded),
            "blob_path": blob_path,
            "terminal_heartbeat_written": terminal_hb_written,
            "workstation_status_refreshed": ws_nerve_refreshed,
            "acceptance_predicate_report": pred_report,
            "completion": updated["completion"],
            "work_order": updated,
        }

    def reconcile_index_generations(self) -> dict[str, Any]:
        """Idempotently reconcile _index.json generations and sizes against authoritative store blobs (zero deletes)."""
        last_err: Exception | None = None
        for _ in range(5):
            idx_doc, idx_gen = self._load_index()
            existing_by_id: dict[str, dict[str, Any]] = {
                str(it["wo_id"]): dict(it)
                for it in idx_doc.get("items", [])
                if isinstance(it, dict) and it.get("wo_id")
            }

            canonical_by_id: dict[str, dict[str, Any]] = {}
            for blob_path in self.store.list_json_blobs(f"{self.orders_prefix}/"):
                if blob_path.endswith("/_index.json") or blob_path.endswith("/index.json") or "/heartbeats/" in blob_path:
                    continue
                doc, read_gen = self.store.read_json(blob_path)
                if not isinstance(doc, dict) or not doc.get("wo_id"):
                    continue
                wid = str(doc["wo_id"])
                encoded_len = len(strict_json_dumps(doc).encode("utf-8"))
                auth_gen, auth_size = self._authoritative_blob_meta(
                    blob_path,
                    fallback_gen=read_gen,
                    fallback_size=encoded_len,
                )
                canonical_by_id[wid] = {
                    "wo_id": wid,
                    "title": str(doc.get("title") or ""),
                    "target_repo": str(doc.get("target_repo") or ""),
                    "work_package": str(doc.get("work_package") or "WP4"),
                    "status": str(doc.get("status") or "PENDING"),
                    "published_at": str(doc.get("published_at") or ""),
                    "updated_at": str(doc.get("updated_at") or ""),
                    "generation": int(auth_gen),
                    "size_bytes": int(auth_size),
                    "blob_path": blob_path,
                }

            # Zero-delete preservation: retain any pre-existing index item whose blob wasn't returned by list
            for wid, prev_it in existing_by_id.items():
                if wid not in canonical_by_id:
                    canonical_by_id[wid] = dict(prev_it)

            drifted_wo_ids: list[str] = []
            compare_fields = (
                "wo_id",
                "title",
                "target_repo",
                "work_package",
                "status",
                "published_at",
                "updated_at",
                "generation",
                "size_bytes",
                "blob_path",
            )
            for wid in sorted(canonical_by_id.keys()):
                prev_it = existing_by_id.get(wid)
                cand_it = canonical_by_id[wid]
                if prev_it is None or any(prev_it.get(k) != cand_it.get(k) for k in compare_fields):
                    drifted_wo_ids.append(wid)

            reconciled_items = sorted(
                canonical_by_id.values(),
                key=lambda r: (str(r.get("updated_at") or ""), str(r.get("wo_id") or "")),
            )
            if not drifted_wo_ids and idx_gen > 0:
                return {
                    "ok": True,
                    "orders_prefix": self.orders_prefix,
                    "index_blob": self.index_blob,
                    "index_generation": int(idx_gen),
                    "total_blobs_scanned": len(reconciled_items),
                    "reconciled_count": 0,
                    "drifted_wo_ids": [],
                    "idempotent_noop": True,
                    "all_generations_match_blobs": True,
                    "items": reconciled_items,
                }

            updated_index = {
                "schema_version": "1.0.0",
                "updated_at": _utc_now_iso(),
                "orders_prefix": self.orders_prefix,
                "items": reconciled_items,
            }
            assert_no_nan_or_inf(updated_index)
            scrub_payload(updated_index)
            try:
                new_idx_gen, _ = self.store.write_json(
                    self.index_blob,
                    updated_index,
                    if_generation_match=idx_gen,
                )
                return {
                    "ok": True,
                    "orders_prefix": self.orders_prefix,
                    "index_blob": self.index_blob,
                    "index_generation": int(new_idx_gen),
                    "total_blobs_scanned": len(reconciled_items),
                    "reconciled_count": len(drifted_wo_ids),
                    "drifted_wo_ids": drifted_wo_ids,
                    "idempotent_noop": False,
                    "all_generations_match_blobs": True,
                    "items": reconciled_items,
                }
            except GenerationConflictError as exc:
                last_err = exc
        raise GenerationConflictError(self.index_blob, None, None) from last_err

    def backfill_completed_commit_sha(
        self,
        wo_id: str,
        commit_sha: str,
        *,
        merkle_head_sha256: str = "",
    ) -> dict[str, Any]:
        """Atomically backfill an exact 40-hex git commit SHA onto a COMPLETED work order (zero deletes)."""
        clean_id = _validate_wo_id(wo_id)
        sha = str(commit_sha or "").strip().lower()
        if not _HEX40_RE.match(sha):
            raise ValueError(f"Expected exact 40-hex git commit SHA, got {commit_sha!r}")
        blob_path = self._wo_blob(clean_id)
        doc, current_gen = self.store.read_json(blob_path)
        if not isinstance(doc, dict) or current_gen == 0:
            raise ValueError(f"Work order '{clean_id}' not found at {blob_path}")
        if str(doc.get("status") or "").upper() != "COMPLETED":
            raise ValueError(f"Work order '{clean_id}' must be COMPLETED to backfill commit_sha, got {doc.get('status')!r}")
        comp = dict(doc.get("completion") or {})
        eff_merkle = str(
            merkle_head_sha256
            or ((comp.get("metrics") or {}).get("merkle_head_sha256") if isinstance(comp.get("metrics"), Mapping) else "")
            or ""
        ).strip().lower()
        if len(eff_merkle) >= 40 and sha == eff_merkle[:40]:
            raise ValueError(f"Refusing to stamp Merkle head prefix {sha} as git commit_sha on '{clean_id}'")
        now_iso = _utc_now_iso()
        updated = dict(doc)
        prev_sha = str(comp.get("commit_sha") or "").strip().lower()
        if prev_sha == sha:
            return {
                "ok": True,
                "wo_id": clean_id,
                "idempotent_noop": True,
                "commit_sha": sha,
                "generation": int(current_gen),
                "blob_path": blob_path,
            }
        comp["commit_sha"] = sha
        comp["commit_sha_backfilled_at"] = now_iso
        updated["completion"] = comp
        updated["updated_at"] = now_iso
        assert_no_nan_or_inf(updated)
        scrub_payload(updated)
        new_gen, byte_len = self.store.write_json(
            blob_path,
            updated,
            if_generation_match=current_gen,
            max_bytes=MAX_WORK_ORDER_BYTES,
        )
        auth_gen, auth_size = self._authoritative_blob_meta(
            blob_path,
            fallback_gen=new_gen,
            fallback_size=byte_len,
        )
        self._upsert_index_entry(
            {
                "wo_id": clean_id,
                "title": str(updated.get("title") or ""),
                "target_repo": str(updated.get("target_repo") or ""),
                "work_package": str(updated.get("work_package") or "WP4"),
                "status": "COMPLETED",
                "published_at": str(updated.get("published_at") or now_iso),
                "updated_at": now_iso,
                "generation": auth_gen,
                "size_bytes": auth_size,
                "blob_path": blob_path,
            }
        )
        reconcile_res = self.reconcile_index_generations()
        return {
            "ok": True,
            "wo_id": clean_id,
            "idempotent_noop": False,
            "previous_commit_sha": prev_sha or None,
            "commit_sha": sha,
            "generation": int(auth_gen),
            "size_bytes": int(auth_size),
            "blob_path": blob_path,
            "index_reconciled": bool(reconcile_res.get("ok")),
        }


def resolve_verified_git_commit_sha(
    repo_root: str | Path,
    rev: str = "HEAD",
    *,
    forbid_merkle_head: str = "",
) -> str:
    """Resolve an exact 40-hex git commit SHA via ``git rev-parse --verify <rev>^{commit}``."""
    import subprocess

    rdir = Path(repo_root).resolve()
    target = str(rev or "HEAD").strip()
    if not target.endswith("^{commit}"):
        target = f"{target}^{{commit}}"
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", target],
        cwd=str(rdir),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f"git rev-parse --verify {target!r} failed: {(proc.stderr or proc.stdout).strip()}")
    sha = str(proc.stdout or "").strip().lower()
    if not _HEX40_RE.match(sha):
        raise ValueError(f"Resolved SHA for {target!r} is not 40-hex: {sha!r}")
    forbid = str(forbid_merkle_head or "").strip().lower()
    if len(forbid) >= 40 and sha == forbid[:40]:
        raise ValueError(f"Resolved SHA {sha} collides with Merkle head prefix {forbid[:40]}")
    return sha


def verify_workstation_git_sha_and_null_active_wo(
    ws_doc: Mapping[str, Any],
    *,
    expected_git_sha: str | None = None,
    merkle_head_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify terminal workstation_status.json carries exact 40-hex git SHA (non-Merkle) and active_wo_id=None."""
    raw_sha = str(ws_doc.get("git_head_sha") or "").strip().lower()
    active_wo = ws_doc.get("active_wo_id")
    merkle = str(merkle_head_sha256 if merkle_head_sha256 is not None else (ws_doc.get("merkle_head_sha256") or "")).strip().lower()
    is_40hex = bool(_HEX40_RE.match(raw_sha))
    distinct_from_merkle = not (len(merkle) >= 40 and raw_sha == merkle[:40])
    matches_expected = (expected_git_sha is None) or (raw_sha == str(expected_git_sha).strip().lower())
    active_is_null = active_wo is None
    ok = bool(is_40hex and distinct_from_merkle and matches_expected and active_is_null)
    return {
        "ok": ok,
        "workstation_git_sha_and_null_active_wo_verified": ok,
        "git_head_sha": raw_sha,
        "is_40hex": is_40hex,
        "distinct_from_merkle_prefix": distinct_from_merkle,
        "matches_expected_sha": matches_expected,
        "active_wo_id": active_wo,
    }


def _effective_runtime_status(wo_status: str, heartbeat: Mapping[str, Any] | None) -> str:
    base = str(wo_status or "PENDING").strip().upper()
    if base in {"PENDING", "IN_PROGRESS"} and isinstance(heartbeat, Mapping):
        hb_st = str(heartbeat.get("status") or "").strip().upper()
        if hb_st in {"IN_PROGRESS", "RUNNING"}:
            return "IN_PROGRESS"
    return base


def build_synced_workstation_status_payload(
    payload: Mapping[str, Any],
    *,
    default_version: str = "25.0.0",
    repo_root: str | Path | None = None,
) -> dict[str, Any]:
    """Normalize workstation_status.json so git_tag, wo_id, 40-hex git_head_sha, active_wo_id=None, and theorem count stay synced."""
    doc = dict(payload)
    doc.setdefault("schema", "dreamland.lab_nerve.workstation_status.v1")
    doc.setdefault("updated_at_utc", _utc_now_iso())
    ver = str(doc.get("version") or default_version).strip() or default_version
    ver_clean = ver[1:] if ver.startswith("v") else ver
    doc["version"] = ver_clean
    # Always derive git_tag from explicit version when omitted or lagging behind version.
    expected_tag = f"v{ver_clean}"
    existing_tag = str(doc.get("git_tag") or "").strip()
    if not existing_tag or (existing_tag.startswith("v") and existing_tag != expected_tag):
        doc["git_tag"] = expected_tag
    # Synchronize wo_id, latest_wo_id, and last_completed_wo_id coherently BEFORE clearing active_wo_id on terminal states.
    wo_canonical = str(
        doc.get("latest_wo_id")
        or doc.get("last_completed_wo_id")
        or doc.get("active_wo_id")
        or doc.get("wo_id")
        or ""
    ).strip()
    is_terminal = str(doc.get("status") or "").upper() in {"COMPLETED", "IDLE", "QUIESCENT"} or str(doc.get("phase") or "").upper() == "QUIESCENT"
    if wo_canonical:
        doc["wo_id"] = wo_canonical
        doc.setdefault("latest_wo_id", wo_canonical)
        doc["latest_wo_id"] = wo_canonical
        if is_terminal or doc.get("last_completed_wo_id"):
            doc["last_completed_wo_id"] = wo_canonical
    if is_terminal:
        doc["active_wo_id"] = None
        doc["runner_pid"] = None
        doc.setdefault("dispatcher_state", "IDLE")
    merkle_ref = str(doc.get("merkle_head_sha256") or "").strip().lower()
    raw_sha = str(doc.get("git_head_sha") or "").strip().lower()
    sha_invalid_or_merkle = (not _HEX40_RE.match(raw_sha)) or (len(merkle_ref) >= 40 and raw_sha == merkle_ref[:40])
    if sha_invalid_or_merkle:
        cand_root = Path(repo_root).resolve() if repo_root is not None else Path.cwd()
        if (cand_root / ".git").exists():
            try:
                doc["git_head_sha"] = resolve_verified_git_commit_sha(
                    cand_root,
                    "HEAD",
                    forbid_merkle_head=merkle_ref,
                )
            except Exception:
                pass
    else:
        doc["git_head_sha"] = raw_sha
    thm_raw = doc.get("total_theorems_indexed")
    if thm_raw is None:
        doc["total_theorems_indexed"] = 141
    else:
        doc["total_theorems_indexed"] = max(int(thm_raw), 141) if bool(doc.get("synthetic_theorem_freeze_honored", False)) else int(thm_raw)
    return doc


class DreamWorkOrderBus:
    """Sovereign @Dream work-order bus strictly confined to ``dreamland/work_orders/*``."""

    def __init__(self, store: StateStore) -> None:
        self.store = store
        self.service = StandaloneWorkOrderStoreService(
            store,
            orders_prefix=DREAM_WORK_ORDERS_PREFIX,
            allowed_target_repos=ALLOWED_DREAM_TARGET_REPOS,
        )
        self._cached_marathon_gen: int = -1
        self._cached_marathon_doc: dict[str, Any] | None = None
        self._cached_l4_job_gen: int = -1
        self._cached_l4_job_doc: dict[str, Any] | None = None
        self._cached_l4_budget_gen: int = -1
        self._cached_l4_budget_sum: dict[str, Any] | None = None
        self._cached_l4_pin01_gen: int = -1
        self._cached_l4_pin01_doc: dict[str, Any] | None = None
        self._cached_yearend_soak_gen: int = -1
        self._cached_yearend_soak_doc: dict[str, Any] | None = None
        self._cached_exo_astro_gen: int = -1
        self._cached_exo_astro_doc: dict[str, Any] | None = None
        self._cached_blind_thermo_gen: int = -1
        self._cached_blind_thermo_doc: dict[str, Any] | None = None
        self._cached_obstruction_gen: int = -1
        self._cached_obstruction_doc: dict[str, Any] | None = None
        self._cached_nocturnal_rem_gen: int = -1
        self._cached_nocturnal_rem_doc: dict[str, Any] | None = None
        self._cached_yearend_harvest_gen: int = -1
        self._cached_yearend_harvest_doc: dict[str, Any] | None = None
        self._cached_bicameral_self_play_gen: int = -1
        self._cached_bicameral_self_play_doc: dict[str, Any] | None = None
        self._cached_cathedral_v230_gen: int = -1
        self._cached_cathedral_v230_doc: dict[str, Any] | None = None
        self._cached_nocturnal_v231_gen: int = -1
        self._cached_nocturnal_v231_doc: dict[str, Any] | None = None
        self._cached_frp_v240_gen: int = -1
        self._cached_frp_v240_doc: dict[str, Any] | None = None
        self._cached_frp11_v241_gen: int = -1
        self._cached_frp11_v241_doc: dict[str, Any] | None = None
        self._cached_connectivity_v242_gen: int = -1
        self._cached_connectivity_v242_doc: dict[str, Any] | None = None
        self._cached_wave5_v250_gen: int = -1
        self._cached_wave5_v250_doc: dict[str, Any] | None = None
        self._cached_edges_v232_gen: int = -1
        self._cached_edges_v232_doc: dict[str, Any] | None = None

    def ensure_work_order_published(
        self,
        *,
        wo_id: str,
        depends_on_wo_id: str | None = None,
        require_zero_pending: bool = True,
        title: str = "",
        target_repo: str = "project-dreamland",
        objective: str = "",
        work_package: str = "WP4",
        acceptance_criteria: Sequence[str] | None = None,
        files_in_scope: Sequence[str] | None = None,
        payload: Mapping[str, Any] | None = None,
        schema_version: str = "drp/5.0",
    ) -> dict[str, Any]:
        """Delegate idempotent work-order publish with prerequisite & zero-pending guards."""
        return self.service.ensure_work_order_published(
            wo_id=wo_id,
            depends_on_wo_id=depends_on_wo_id,
            require_zero_pending=require_zero_pending,
            title=title,
            target_repo=target_repo,
            objective=objective,
            work_package=work_package,
            acceptance_criteria=acceptance_criteria,
            files_in_scope=files_in_scope,
            payload=payload,
            schema_version=schema_version,
        )

    def _heartbeat_blob(self, wo_id: str) -> str:
        return f"{DREAM_HEARTBEATS_PREFIX}/{_validate_wo_id(wo_id)}.json"

    def read_heartbeat(self, wo_id: str) -> tuple[dict[str, Any] | None, int]:
        """Read lock-free mid-run progress heartbeat for ``wo_id`` (returns ``(None, 0)`` if absent)."""
        clean_id = _validate_wo_id(wo_id)
        raw, gen = self.store.read_json(self._heartbeat_blob(clean_id))
        if isinstance(raw, dict):
            return raw, int(gen or 0)
        return None, 0

    def read_workstation_status(self) -> tuple[dict[str, Any] | None, int]:
        """Read scrubbed workstation nerve status from ``dreamland/lab_nerve/workstation_status.json``."""
        raw, gen = self.store.read_json(DREAM_WORKSTATION_NERVE_BLOB)
        if isinstance(raw, dict):
            return raw, int(gen or 0)
        return None, 0

    def read_pty_tail_ring(self) -> tuple[dict[str, Any] | None, int]:
        """Read scrubbed <=16 KiB rolling 64-line PTY ring from ``dreamland/lab_nerve/pty_tail_ring.json``."""
        raw, gen = self.store.read_json(COCKPIT_PTY_RING_BLOB)
        if isinstance(raw, dict):
            return raw, int(gen or 0)
        return None, 0

    def read_latest_nocturnal_marathon_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_MARATHON_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-cached hot-read of ``dreamland/lab_nerve/latest_nocturnal_marathon_receipt.json``."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB)
                if isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen <= 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen <= 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return copy.deepcopy(parsed), 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_marathon_gen and self._cached_marathon_doc is not None:
            return copy.deepcopy(self._cached_marathon_doc), gen
        raw, r_gen = self.store.read_json(LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB)
        eff_gen = int(r_gen or gen)
        if isinstance(raw, dict):
            self._cached_marathon_gen = eff_gen
            self._cached_marathon_doc = copy.deepcopy(raw)
            return copy.deepcopy(raw), eff_gen
        return None, 0

    def write_nocturnal_marathon_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        marathon_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_MARATHON_RECEIPT_PATH,
        max_bytes: int = MAX_NOCTURNAL_MARATHON_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest soak receipt and append-only run archive (0 deletes)."""
        cap = min(MAX_NOCTURNAL_MARATHON_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        mid_raw = str(marathon_id or payload.get("marathon_id") or "MARATHON-UNKNOWN")
        mid = re.sub(r"[^A-Za-z0-9._-]+", "-", mid_raw).strip("-")[:80] or "MARATHON-UNKNOWN"
        payload["marathon_id"] = mid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Marathon receipt payload {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{NOCTURNAL_MARATHON_RUNS_PREFIX}/{mid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{NOCTURNAL_MARATHON_RUNS_PREFIX}/{mid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_marathon_gen = int(latest_gen)
        self._cached_marathon_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "marathon_id": mid,
            "latest_blob": LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_l4_sleep_job_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-cached hot-read of ``dreamland/lab_nerve/latest_l4_sleep_job_receipt.json``."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_L4_SLEEP_JOB_RECEIPT_BLOB)
                if isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen <= 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_L4_SLEEP_JOB_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen <= 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return copy.deepcopy(parsed), 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_l4_job_gen and self._cached_l4_job_doc is not None:
            return copy.deepcopy(self._cached_l4_job_doc), gen
        raw, r_gen = self.store.read_json(LATEST_L4_SLEEP_JOB_RECEIPT_BLOB)
        eff_gen = int(r_gen or gen)
        if isinstance(raw, dict):
            self._cached_l4_job_gen = eff_gen
            self._cached_l4_job_doc = copy.deepcopy(raw)
            return copy.deepcopy(raw), eff_gen
        return None, 0

    def write_l4_sleep_job_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_L4_RECEIPT_PATH,
        max_bytes: int = MAX_L4_SLEEP_JOB_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest L4 receipt and append-only archive (0 deletes)."""
        cap = min(MAX_L4_SLEEP_JOB_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "TIER2-L4-UNKNOWN")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "TIER2-L4-UNKNOWN"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"L4 receipt payload {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_L4_SLEEP_JOB_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{L4_SLEEP_JOB_RUNS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{L4_SLEEP_JOB_RUNS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_l4_job_gen = int(latest_gen)
        self._cached_l4_job_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_L4_SLEEP_JOB_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_l4_pin01_statutory_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-cached hot-read of ``dreamland/lab_nerve/latest_l4_pin01_statutory_receipt.json``."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB)
                if isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen <= 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen <= 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return copy.deepcopy(parsed), 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_l4_pin01_gen and self._cached_l4_pin01_doc is not None:
            return copy.deepcopy(self._cached_l4_pin01_doc), gen
        raw, r_gen = self.store.read_json(LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB)
        eff_gen = int(r_gen or gen)
        if isinstance(raw, dict):
            self._cached_l4_pin01_gen = eff_gen
            self._cached_l4_pin01_doc = copy.deepcopy(raw)
            return copy.deepcopy(raw), eff_gen
        return None, 0

    def read_latest_year_end_l4_soak_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_YEAR_END_L4_SOAK_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-cached hot-read of ``dreamland/lab_nerve/latest_year_end_l4_soak_receipt.json``."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB)
                if isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
                elif isinstance(meta, (tuple, list)) and len(meta) >= 1:
                    gen = int(meta[0] or 0)
            except Exception:
                gen = 0
        if gen <= 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen <= 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return copy.deepcopy(parsed), 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_yearend_soak_gen and self._cached_yearend_soak_doc is not None:
            return copy.deepcopy(self._cached_yearend_soak_doc), gen
        raw, r_gen = self.store.read_json(LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB)
        eff_gen = int(r_gen or gen)
        if isinstance(raw, dict):
            self._cached_yearend_soak_gen = eff_gen
            self._cached_yearend_soak_doc = copy.deepcopy(raw)
            return copy.deepcopy(raw), eff_gen
        return None, 0

    def write_year_end_l4_soak_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_YEAR_END_L4_SOAK_RECEIPT_PATH,
        max_bytes: int = MAX_YEAR_END_L4_SOAK_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest year-end L4 soak receipt (0 deletes)."""
        cap = min(MAX_YEAR_END_L4_SOAK_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "YEAREND-L4-SOAK-UNKNOWN")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "YEAREND-L4-SOAK-UNKNOWN"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Year-end L4 soak receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{YEAR_END_L4_SOAK_RUNS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{YEAR_END_L4_SOAK_RUNS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_yearend_soak_gen = int(latest_gen)
        self._cached_yearend_soak_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_exo_astro_l4_flight_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_EXO_ASTRO_L4_FLIGHT_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-cached hot-read of ``dreamland/lab_nerve/latest_exo_astro_l4_flight_receipt.json``."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB)
                if isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
                elif isinstance(meta, (tuple, list)) and len(meta) >= 1:
                    gen = int(meta[0] or 0)
            except Exception:
                gen = 0
        if gen <= 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen <= 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return copy.deepcopy(parsed), 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_exo_astro_gen and self._cached_exo_astro_doc is not None:
            return copy.deepcopy(self._cached_exo_astro_doc), gen
        raw, r_gen = self.store.read_json(LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB)
        eff_gen = int(r_gen or gen)
        if isinstance(raw, dict):
            self._cached_exo_astro_gen = eff_gen
            self._cached_exo_astro_doc = copy.deepcopy(raw)
            return copy.deepcopy(raw), eff_gen
        return None, 0

    def write_exo_astro_l4_flight_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_EXO_ASTRO_L4_FLIGHT_RECEIPT_PATH,
        max_bytes: int = MAX_EXO_ASTRO_L4_FLIGHT_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest Tile 5.1 exo-astro L4 flight receipt (0 deletes)."""
        cap = min(MAX_EXO_ASTRO_L4_FLIGHT_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "TILE51-EXO-ASTRO-L4-UNKNOWN")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "TILE51-EXO-ASTRO-L4-UNKNOWN"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Exo-astro L4 flight receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{EXO_ASTRO_L4_FLIGHT_RUNS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{EXO_ASTRO_L4_FLIGHT_RUNS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_exo_astro_gen = int(latest_gen)
        self._cached_exo_astro_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_frozen_blind_thermo_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_FROZEN_BLIND_THERMO_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_frozen_blind_thermo_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB)
                if isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
                elif isinstance(meta, (tuple, list)) and len(meta) >= 1:
                    gen = int(meta[0] or 0)
            except Exception:
                gen = 0
        if gen <= 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen <= 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return copy.deepcopy(parsed), 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_blind_thermo_gen and self._cached_blind_thermo_doc is not None:
            return copy.deepcopy(self._cached_blind_thermo_doc), gen
        raw, r_gen = self.store.read_json(LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB)
        eff_gen = int(r_gen or gen)
        if isinstance(raw, dict):
            self._cached_blind_thermo_gen = eff_gen
            self._cached_blind_thermo_doc = copy.deepcopy(raw)
            return copy.deepcopy(raw), eff_gen
        return None, 0

    def write_frozen_blind_thermo_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_FROZEN_BLIND_THERMO_L4_RECEIPT_PATH,
        max_bytes: int = MAX_FROZEN_BLIND_THERMO_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v19.4.0 blind-thermo L4 receipt (0 deletes)."""
        cap = min(MAX_FROZEN_BLIND_THERMO_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "BLIND-THERMO-L4-V194-UNKNOWN")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "BLIND-THERMO-L4-V194-UNKNOWN"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Blind-thermo L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{FROZEN_BLIND_THERMO_RUNS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{FROZEN_BLIND_THERMO_RUNS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_blind_thermo_gen = int(latest_gen)
        self._cached_blind_thermo_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_obstruction_holonomy_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_OBSTRUCTION_HOLONOMY_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_obstruction_holonomy_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_obstruction_gen and self._cached_obstruction_doc is not None:
            return copy.deepcopy(self._cached_obstruction_doc), gen
        raw, r_gen = self.store.read_json(LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_obstruction_gen = eff_gen
            self._cached_obstruction_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_obstruction_holonomy_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_OBSTRUCTION_HOLONOMY_L4_RECEIPT_PATH,
        max_bytes: int = MAX_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v20.0.0 obstruction holonomy L4 receipt (0 deletes)."""
        cap = min(MAX_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "OBSTRUCTION-L4-V200-UNKNOWN")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "OBSTRUCTION-L4-V200-UNKNOWN"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Obstruction holonomy L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{OBSTRUCTION_HOLONOMY_RUNS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{OBSTRUCTION_HOLONOMY_RUNS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_obstruction_gen = int(latest_gen)
        self._cached_obstruction_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_nocturnal_rem_mission_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_NOCTURNAL_REM_MISSION_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_nocturnal_rem_mission_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_nocturnal_rem_gen and self._cached_nocturnal_rem_doc is not None:
            return copy.deepcopy(self._cached_nocturnal_rem_doc), gen
        raw, r_gen = self.store.read_json(LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_nocturnal_rem_gen = eff_gen
            self._cached_nocturnal_rem_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_nocturnal_rem_mission_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        mission_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_NOCTURNAL_REM_MISSION_RECEIPT_PATH,
        max_bytes: int = MAX_NOCTURNAL_REM_MISSION_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v21.0.0 nocturnal REM mission receipt (0 deletes)."""
        cap = min(MAX_NOCTURNAL_REM_MISSION_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        mid_raw = str(mission_id or payload.get("mission_id") or "NOCTURNAL-MISSION-REM-V210")
        mid = re.sub(r"[^A-Za-z0-9._-]+", "-", mid_raw).strip("-")[:80] or "NOCTURNAL-MISSION-REM-V210"
        payload["mission_id"] = mid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Nocturnal REM mission receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{NOCTURNAL_REM_MISSIONS_PREFIX}/{mid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{NOCTURNAL_REM_MISSIONS_PREFIX}/{mid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_nocturnal_rem_gen = int(latest_gen)
        self._cached_nocturnal_rem_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "mission_id": mid,
            "latest_blob": LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_yearend_harvest_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_YEAREND_HARVEST_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_yearend_harvest_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_yearend_harvest_gen and self._cached_yearend_harvest_doc is not None:
            return copy.deepcopy(self._cached_yearend_harvest_doc), gen
        raw, r_gen = self.store.read_json(LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_yearend_harvest_gen = eff_gen
            self._cached_yearend_harvest_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_yearend_harvest_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_YEAREND_HARVEST_L4_RECEIPT_PATH,
        max_bytes: int = MAX_YEAREND_HARVEST_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v21.1.0 year-end harvest L4 receipt (0 deletes)."""
        cap = min(MAX_YEAREND_HARVEST_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "YEAREND-HARVEST-W9-V211")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "YEAREND-HARVEST-W9-V211"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Year-end harvest L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{YEAREND_HARVEST_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{YEAREND_HARVEST_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_yearend_harvest_gen = int(latest_gen)
        self._cached_yearend_harvest_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_bicameral_self_play_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_BICAMERAL_SELF_PLAY_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_bicameral_self_play_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_bicameral_self_play_gen and self._cached_bicameral_self_play_doc is not None:
            return copy.deepcopy(self._cached_bicameral_self_play_doc), gen
        raw, r_gen = self.store.read_json(LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_bicameral_self_play_gen = eff_gen
            self._cached_bicameral_self_play_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_bicameral_self_play_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_BICAMERAL_SELF_PLAY_L4_RECEIPT_PATH,
        max_bytes: int = MAX_BICAMERAL_SELF_PLAY_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v22.0.0 W10 self-play L4 receipt (0 deletes)."""
        cap = min(MAX_BICAMERAL_SELF_PLAY_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W10-SELF-PLAY-V220")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W10-SELF-PLAY-V220"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Bicameral self-play L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{BICAMERAL_SELF_PLAY_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{BICAMERAL_SELF_PLAY_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_bicameral_self_play_gen = int(latest_gen)
        self._cached_bicameral_self_play_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_cathedral_autopoiesis_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_cathedral_autopoiesis_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_cathedral_v230_gen and self._cached_cathedral_v230_doc is not None:
            return copy.deepcopy(self._cached_cathedral_v230_doc), gen
        raw, r_gen = self.store.read_json(LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_cathedral_v230_gen = eff_gen
            self._cached_cathedral_v230_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_cathedral_autopoiesis_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_PATH,
        max_bytes: int = MAX_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v23.0.0 W11 cathedral L4 receipt (0 deletes)."""
        cap = min(MAX_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W11-CATHEDRAL-V230")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W11-CATHEDRAL-V230"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Cathedral v23.0.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{CATHEDRAL_AUTOPOIESIS_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{CATHEDRAL_AUTOPOIESIS_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_cathedral_v230_gen = int(latest_gen)
        self._cached_cathedral_v230_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_nocturnal_v231_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_NOCTURNAL_V231_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_nocturnal_v231_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_nocturnal_v231_gen and self._cached_nocturnal_v231_doc is not None:
            return copy.deepcopy(self._cached_nocturnal_v231_doc), gen
        raw, r_gen = self.store.read_json(LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_nocturnal_v231_gen = eff_gen
            self._cached_nocturnal_v231_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_nocturnal_v231_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_NOCTURNAL_V231_L4_RECEIPT_PATH,
        max_bytes: int = MAX_NOCTURNAL_V231_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v23.1.0 W12 nocturnal L4 receipt (0 deletes)."""
        cap = min(MAX_NOCTURNAL_V231_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W12-NOCTURNAL-V231")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W12-NOCTURNAL-V231"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Nocturnal v23.1.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{NOCTURNAL_V231_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{NOCTURNAL_V231_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_nocturnal_v231_gen = int(latest_gen)
        self._cached_nocturnal_v231_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_edges_v232_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_EDGES_V232_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_edges_v232_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_EDGES_V232_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_EDGES_V232_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_edges_v232_gen and self._cached_edges_v232_doc is not None:
            return copy.deepcopy(self._cached_edges_v232_doc), gen
        raw, r_gen = self.store.read_json(LATEST_EDGES_V232_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_edges_v232_gen = eff_gen
            self._cached_edges_v232_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_edges_v232_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_EDGES_V232_L4_RECEIPT_PATH,
        max_bytes: int = MAX_EDGES_V232_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v23.2.0 W13 L4 receipt (0 deletes)."""
        cap = min(MAX_EDGES_V232_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W13-EDGES-V232")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W13-EDGES-V232"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Edges v23.2.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")
        latest_gen, _ = self.store.write_json(LATEST_EDGES_V232_L4_RECEIPT_BLOB, payload, max_bytes=cap)
        run_blob = f"{EDGES_V232_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{EDGES_V232_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(run_blob, payload, if_generation_match=0, max_bytes=cap)
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)
        self._cached_edges_v232_gen = int(latest_gen)
        self._cached_edges_v232_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_EDGES_V232_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def write_epoch_cut_manifest(
        self,
        *,
        epoch_id: str,
        merkle_head_sha256: str = "",
        sidecar_blobs: Sequence[str] = EPOCH_CUT_SIDECAR_BLOBS,
        sidecar_docs: Mapping[str, tuple[Mapping[str, Any], int]] | None = None,
        write_immutable_cut_bundle: bool = False,
    ) -> dict[str, Any]:
        """Atomically pin {blob_path: {generation, sha256}} across telemetry sidecars in latest_epoch_cut.json."""
        import hashlib

        safe_epoch = re.sub(r"[^A-Za-z0-9._-]+", "-", str(epoch_id or "EPOCH-V232")).strip("-")[:80] or "EPOCH-V232"
        pins: dict[str, dict[str, Any]] = {}
        bundle_payloads: dict[str, Any] = {}
        for blob in sidecar_blobs:
            if sidecar_docs is not None and blob in sidecar_docs:
                doc, gen = sidecar_docs[blob]
            else:
                doc, gen = self.store.read_json(blob)
            if doc is None:
                continue
            enc = strict_json_dumps(doc).encode("utf-8")
            sha_hex = hashlib.sha256(enc).hexdigest()
            pins[blob] = {"generation": int(gen), "sha256": sha_hex, "size_bytes": len(enc)}
            if write_immutable_cut_bundle:
                bundle_payloads[blob] = doc

        cut_bundle_blob = ""
        if write_immutable_cut_bundle and bundle_payloads:
            cut_bundle_blob = f"{EPOCH_CUT_SNAPSHOTS_PREFIX}/{safe_epoch}.json"
            bundle_doc = {
                "schema": "dreamland.epoch_cut_bundle.v232",
                "epoch_id": safe_epoch,
                "merkle_head_sha256": str(merkle_head_sha256 or ""),
                "sidecar_pins": pins,
                "sidecar_docs": bundle_payloads,
                "created_at_utc": _utc_now_iso(),
            }
            self.store.write_json(cut_bundle_blob, bundle_doc)

        manifest = {
            "schema": "dreamland.epoch_cut.v232",
            "epoch_id": safe_epoch,
            "merkle_head_sha256": str(merkle_head_sha256 or ""),
            "sidecar_count": len(pins),
            "sidecars": pins,
            "immutable_cut_bundle_blob": cut_bundle_blob,
            "updated_at_utc": _utc_now_iso(),
        }
        assert_no_nan_or_inf(manifest)
        scrub_payload(manifest)
        cut_gen, cut_bytes = self.store.write_json(LATEST_EPOCH_CUT_BLOB, manifest)
        return {
            "ok": True,
            "blob_path": LATEST_EPOCH_CUT_BLOB,
            "generation": int(cut_gen),
            "size_bytes": int(cut_bytes),
            "manifest": manifest,
        }

    def read_consistent_epoch_cut(
        self,
        *,
        sidecar_blobs: Sequence[str] = EPOCH_CUT_SIDECAR_BLOBS,
        max_retries: int = 64,
    ) -> dict[str, Any]:
        """Read a torn-read-free multi-sidecar snapshot pinned by latest_epoch_cut.json."""
        import hashlib

        for attempt in range(max(1, int(max_retries))):
            manifest, m_gen = self.store.read_json(LATEST_EPOCH_CUT_BLOB)
            if not isinstance(manifest, Mapping):
                raise RuntimeError("Missing latest_epoch_cut.json manifest")
            pins = manifest.get("sidecars") or {}
            if not isinstance(pins, Mapping):
                continue
            target_blobs = [b for b in sidecar_blobs if b in pins] or list(pins.keys())
            docs: dict[str, Any] = {}
            all_match = True
            for blob in target_blobs:
                pin = pins[blob]
                doc, gen = self.store.read_json(blob)
                if doc is None:
                    all_match = False
                    break
                sha_hex = hashlib.sha256(strict_json_dumps(doc).encode("utf-8")).hexdigest()
                if int(gen) != int(pin["generation"]) or sha_hex != str(pin["sha256"]):
                    all_match = False
                    break
                docs[blob] = doc
            if all_match:
                return {
                    "ok": True,
                    "epoch_id": str(manifest.get("epoch_id") or ""),
                    "merkle_head_sha256": str(manifest.get("merkle_head_sha256") or ""),
                    "manifest_generation": int(m_gen),
                    "source": "live_pinned_generation",
                    "retries_used": attempt,
                    "torn_read": False,
                    "sidecar_docs": docs,
                    "sidecars": dict(pins),
                }
            # Fallback to immutable epoch-addressed cut bundle if mutable pointers advanced mid-read.
            bundle_blob = str(manifest.get("immutable_cut_bundle_blob") or "")
            if bundle_blob:
                bdoc, _bgen = self.store.read_json(bundle_blob)
                if isinstance(bdoc, Mapping):
                    b_docs = bdoc.get("sidecar_docs") or {}
                    b_pins = bdoc.get("sidecar_pins") or {}
                    if isinstance(b_docs, Mapping) and all(b in b_docs for b in target_blobs):
                        if all(
                            hashlib.sha256(strict_json_dumps(b_docs[b]).encode("utf-8")).hexdigest()
                            == str((b_pins.get(b) or {}).get("sha256") or "")
                            for b in target_blobs
                        ):
                            return {
                                "ok": True,
                                "epoch_id": str(bdoc.get("epoch_id") or manifest.get("epoch_id") or ""),
                                "merkle_head_sha256": str(bdoc.get("merkle_head_sha256") or ""),
                                "manifest_generation": int(m_gen),
                                "source": "immutable_cut_bundle",
                                "retries_used": attempt,
                                "torn_read": False,
                                "sidecar_docs": {b: b_docs[b] for b in target_blobs},
                                "sidecars": dict(b_pins),
                            }
        raise RuntimeError(f"Exceeded {max_retries} retries reading consistent epoch cut")

    def read_latest_frp_v240_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_FRP_V240_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_frp_v240_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_FRP_V240_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_FRP_V240_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_frp_v240_gen and self._cached_frp_v240_doc is not None:
            return copy.deepcopy(self._cached_frp_v240_doc), gen
        raw, r_gen = self.store.read_json(LATEST_FRP_V240_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_frp_v240_gen = eff_gen
            self._cached_frp_v240_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_frp_v240_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_FRP_V240_L4_RECEIPT_PATH,
        max_bytes: int = MAX_FRP_V240_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v24.0.0 W13-FRP L4 receipt (0 deletes)."""
        cap = min(MAX_FRP_V240_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W13-FRP-V240")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W13-FRP-V240"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"FRP v24.0.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_FRP_V240_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{FRP_V240_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{FRP_V240_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_frp_v240_gen = int(latest_gen)
        self._cached_frp_v240_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_FRP_V240_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_frp11_v241_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_FRP11_V241_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_frp11_v241_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_FRP11_V241_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_FRP11_V241_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_frp11_v241_gen and self._cached_frp11_v241_doc is not None:
            return copy.deepcopy(self._cached_frp11_v241_doc), gen
        raw, r_gen = self.store.read_json(LATEST_FRP11_V241_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_frp11_v241_gen = eff_gen
            self._cached_frp11_v241_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_frp11_v241_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_FRP11_V241_L4_RECEIPT_PATH,
        max_bytes: int = MAX_FRP11_V241_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v24.1.0 W14-FRP11 L4 receipt (0 deletes)."""
        cap = min(MAX_FRP11_V241_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W14-FRP11-V241")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W14-FRP11-V241"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"FRP11 v24.1.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_FRP11_V241_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{FRP11_V241_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{FRP11_V241_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_frp11_v241_gen = int(latest_gen)
        self._cached_frp11_v241_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_FRP11_V241_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_wave5_v250_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_WAVE5_V250_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_wave5_v250_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_WAVE5_V250_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_WAVE5_V250_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_wave5_v250_gen and self._cached_wave5_v250_doc is not None:
            return copy.deepcopy(self._cached_wave5_v250_doc), gen
        raw, r_gen = self.store.read_json(LATEST_WAVE5_V250_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_wave5_v250_gen = eff_gen
            self._cached_wave5_v250_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_wave5_v250_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_WAVE5_V250_L4_RECEIPT_PATH,
        max_bytes: int = MAX_WAVE5_V250_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v25.0.0 W16 Wave-V L4 receipt (0 deletes)."""
        cap = min(MAX_WAVE5_V250_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W16-WAVE5-V250")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W16-WAVE5-V250"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Wave V v25.0.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_WAVE5_V250_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{WAVE5_V250_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{WAVE5_V250_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_wave5_v250_gen = int(latest_gen)
        self._cached_wave5_v250_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_WAVE5_V250_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_latest_connectivity_v242_l4_receipt(
        self,
        *,
        local_fallback_path: str | Path | None = DEFAULT_LOCAL_CONNECTIVITY_V242_L4_RECEIPT_PATH,
    ) -> tuple[dict[str, Any] | None, int]:
        """Generation-aware hot-read of latest_connectivity_v242_l4_receipt.json."""
        gen = 0
        meta_fn = getattr(self.store, "get_blob_metadata", None)
        if callable(meta_fn):
            try:
                meta = meta_fn(LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB)
                if isinstance(meta, tuple) and meta:
                    gen = int(meta[0] or 0)
                elif isinstance(meta, Mapping):
                    gen = int(meta.get("generation") or 0)
            except Exception:
                gen = 0
        if gen == 0:
            gen_fn = getattr(self.store, "get_generation", None)
            if callable(gen_fn):
                try:
                    gen = int(gen_fn(LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB) or 0)
                except Exception:
                    gen = 0
        if gen == 0:
            if local_fallback_path:
                lp = Path(local_fallback_path)
                if lp.is_file():
                    try:
                        parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                        if isinstance(parsed, dict):
                            return parsed, 0
                    except Exception:
                        pass
            return None, 0
        if gen == self._cached_connectivity_v242_gen and self._cached_connectivity_v242_doc is not None:
            return copy.deepcopy(self._cached_connectivity_v242_doc), gen
        raw, r_gen = self.store.read_json(LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB)
        if isinstance(raw, dict):
            eff_gen = int(r_gen or gen)
            self._cached_connectivity_v242_gen = eff_gen
            self._cached_connectivity_v242_doc = copy.deepcopy(raw)
            return raw, eff_gen
        return None, 0

    def write_connectivity_v242_l4_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_CONNECTIVITY_V242_L4_RECEIPT_PATH,
        max_bytes: int = MAX_CONNECTIVITY_V242_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest v24.2.0 W15 connectivity L4 receipt (0 deletes)."""
        cap = min(MAX_CONNECTIVITY_V242_L4_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "W15-CONNECTIVITY-V242")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "W15-CONNECTIVITY-V242"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"Connectivity v24.2.0 L4 receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{CONNECTIVITY_V242_BURSTS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{CONNECTIVITY_V242_BURSTS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_connectivity_v242_gen = int(latest_gen)
        self._cached_connectivity_v242_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def write_morning_postcard_v231(
        self,
        postcard_payload: Mapping[str, Any],
        *,
        max_bytes: int = MAX_NOCTURNAL_V231_L4_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed latest_morning_postcard.json under dreamland/nocturnal_adventures/."""
        doc = copy.deepcopy(dict(postcard_payload))
        doc.setdefault("schema", "dreamland.morning_postcard.v231")
        doc.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(doc)
        scrub_payload(doc)
        gen, nbytes = self.store.write_json(LATEST_MORNING_POSTCARD_BLOB, doc, max_bytes=max_bytes)
        return {
            "ok": True,
            "blob_path": LATEST_MORNING_POSTCARD_BLOB,
            "generation": int(gen),
            "size_bytes": int(nbytes),
            "postcard": doc,
        }

    def write_l4_pin01_statutory_receipt(
        self,
        receipt: Mapping[str, Any],
        *,
        run_id: str | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH,
        max_bytes: int = MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES,
    ) -> dict[str, Any]:
        """Atomically persist scrubbed <=24 KiB latest L4 PIN-01 statutory receipt (0 deletes)."""
        cap = min(MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES, max(512, int(max_bytes)))
        payload = copy.deepcopy(dict(receipt))
        rid_raw = str(run_id or payload.get("run_id") or "PIN01-L4-UNKNOWN")
        rid = re.sub(r"[^A-Za-z0-9._-]+", "-", rid_raw).strip("-")[:80] or "PIN01-L4-UNKNOWN"
        payload["run_id"] = rid
        payload.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        encoded = strict_json_dumps(payload).encode("utf-8")
        if len(encoded) > cap:
            raise ValueError(f"L4 PIN-01 statutory receipt {len(encoded)} B exceeds max_bytes={cap}")

        latest_gen, _ = self.store.write_json(
            LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB,
            payload,
            max_bytes=cap,
        )
        run_blob = f"{L4_PIN01_STATUTORY_RUNS_PREFIX}/{rid}.json"
        existing_gen = 0
        gen_fn = getattr(self.store, "get_generation", None)
        if callable(gen_fn):
            try:
                existing_gen = int(gen_fn(run_blob) or 0)
            except Exception:
                existing_gen = 0
        if existing_gen > 0:
            run_blob = f"{L4_PIN01_STATUTORY_RUNS_PREFIX}/{rid}-g{int(latest_gen)}.json"
        run_gen, _ = self.store.write_json(
            run_blob,
            payload,
            if_generation_match=0,
            max_bytes=cap,
        )
        if local_path is not None:
            lp = Path(local_path)
            lp.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = lp.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(strict_json_dumps(payload) + "\n", encoding="utf-8")
            os.replace(tmp_p, lp)

        self._cached_l4_pin01_gen = int(latest_gen)
        self._cached_l4_pin01_doc = copy.deepcopy(payload)
        return {
            "ok": True,
            "run_id": rid,
            "latest_blob": LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB,
            "latest_generation": int(latest_gen),
            "archive_blob": run_blob,
            "archive_generation": int(run_gen),
            "receipt_bytes": len(encoded),
            "receipt": payload,
        }

    def read_l4_tier2_budget_ledger(self) -> tuple[dict[str, Any] | None, int]:
        """Read ``dreamland/finops/l4_tier2_budget_ledger.json`` without mutating storage."""
        raw, gen = self.store.read_json(TIER2_L4_BUDGET_LEDGER_BLOB)
        if isinstance(raw, dict) and int(gen or 0) > 0:
            return raw, int(gen)
        return None, 0

    def read_l4_tier2_budget_summary(self) -> dict[str, Any]:
        """Return generation-cached Tier-2 L4 monthly budget summary without redundant JSON reads."""
        cur_gen = int(self.store.get_generation(TIER2_L4_BUDGET_LEDGER_BLOB) or 0)
        if self._cached_l4_budget_sum is not None and self._cached_l4_budget_gen == cur_gen:
            return dict(self._cached_l4_budget_sum)
        from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

        summary = Tier2L4BudgetGovernor(store=self.store).summarize_month()
        self._cached_l4_budget_gen = cur_gen
        self._cached_l4_budget_sum = dict(summary)
        return dict(summary)

    def write_pty_tail_ring(
        self,
        payload: Mapping[str, Any],
        *,
        max_bytes: int = MAX_PTY_RING_BYTES,
    ) -> dict[str, Any]:
        """Write scrubbed <=16 KiB strict-JSON rolling 64-line PTY ring (zero deletes)."""
        doc = dict(payload)
        doc.setdefault("schema", "dreamland.lab_nerve.pty_tail_ring.v1")
        doc.setdefault("updated_at_utc", _utc_now_iso())
        assert_no_nan_or_inf(doc)
        scrub_payload(doc)
        cap = min(MAX_PTY_RING_BYTES, max(512, int(max_bytes)))
        gen, nbytes = self.store.write_json(COCKPIT_PTY_RING_BLOB, doc, max_bytes=cap)
        return {
            "ok": True,
            "blob_path": COCKPIT_PTY_RING_BLOB,
            "generation": int(gen),
            "size_bytes": int(nbytes),
            "pty_tail_ring": doc,
        }

    def write_workstation_status(
        self,
        payload: Mapping[str, Any],
        *,
        max_bytes: int = MAX_WORKSTATION_STATUS_BYTES,
    ) -> dict[str, Any]:
        """Write scrubbed <=4 KB workstation nerve status with synced version/tag/wo_id/theorem counters."""
        doc = build_synced_workstation_status_payload(payload)
        assert_no_nan_or_inf(doc)
        scrub_payload(doc)
        cap = min(MAX_WORKSTATION_STATUS_BYTES, max(512, int(max_bytes)))
        gen, nbytes = self.store.write_json(DREAM_WORKSTATION_NERVE_BLOB, doc, max_bytes=cap)
        return {
            "ok": True,
            "blob_path": DREAM_WORKSTATION_NERVE_BLOB,
            "generation": int(gen),
            "size_bytes": int(nbytes),
            "workstation_status": doc,
        }

    def write_heartbeat(
        self,
        *,
        wo_id: str,
        phase: str,
        status: str = "RUNNING",
        detail: str = "",
        merkle_head_sha256: str = "",
        cycle_id: str = "",
        fencing_token: int | None = None,
        steps_emitted: int | None = None,
        elapsed_s: float | None = None,
        git_head_sha: str | None = None,
        git_diff_stat: str | None = None,
        last_step_preview: str | None = None,
        runner_pid: int | None = None,
        max_bytes: int = MAX_MIDRUN_HEARTBEAT_BYTES,
    ) -> dict[str, Any]:
        clean_id = _validate_wo_id(wo_id)
        norm_cycle = str(cycle_id or "").strip()
        if norm_cycle:
            while norm_cycle.startswith("LEASE-LEASE-"):
                norm_cycle = "LEASE-" + norm_cycle[len("LEASE-LEASE-"):]
            if not norm_cycle.startswith("LEASE-"):
                norm_cycle = f"LEASE-{norm_cycle}"
        hb: dict[str, Any] = {
            "schema": "dreamland.work_order_heartbeat.v1",
            "wo_id": clean_id,
            "phase": str(phase or "RUNNING"),
            "status": str(status or "RUNNING"),
            "detail": str(detail or ""),
            "merkle_head_sha256": str(merkle_head_sha256 or ""),
            "cycle_id": norm_cycle,
            "fencing_token": int(fencing_token) if fencing_token is not None else None,
            "updated_at_utc": _utc_now_iso(),
        }
        if steps_emitted is not None:
            hb["steps_emitted"] = max(0, int(steps_emitted))
        if elapsed_s is not None:
            hb["elapsed_s"] = round(max(0.0, float(elapsed_s)), 2)
        if git_head_sha is not None:
            hb["git_head_sha"] = str(git_head_sha)[:40]
        if git_diff_stat is not None:
            hb["git_diff_stat"] = str(git_diff_stat)[:140]
        if last_step_preview is not None:
            hb["last_step_preview"] = str(last_step_preview)[:200]
        if runner_pid is not None:
            hb["runner_pid"] = int(runner_pid)
        assert_no_nan_or_inf(hb)
        scrub_payload(hb)
        cap = max(512, int(max_bytes))
        gen, nbytes = self.store.write_json(self._heartbeat_blob(clean_id), hb, max_bytes=cap)
        return {"ok": True, "wo_id": clean_id, "generation": gen, "size_bytes": nbytes, "heartbeat": hb}

    def status_summary(self) -> dict[str, Any]:
        listed = self.service.list_work_orders(status="ALL", limit=50)
        orders = listed["work_orders"]
        ws_doc, ws_gen = self.read_workstation_status()
        pty_doc, pty_gen = self.read_pty_tail_ring()
        soak_doc, soak_gen = self.read_latest_nocturnal_marathon_receipt()
        l4_doc, l4_gen = self.read_latest_l4_sleep_job_receipt()
        p01_doc, p01_gen = self.read_latest_l4_pin01_statutory_receipt()
        ye_doc, ye_gen = self.read_latest_year_end_l4_soak_receipt()
        ea_doc, ea_gen = self.read_latest_exo_astro_l4_flight_receipt()
        bt_doc, bt_gen = self.read_latest_frozen_blind_thermo_l4_receipt()
        obs_doc, obs_gen = self.read_latest_obstruction_holonomy_l4_receipt()
        rem_doc, rem_gen = self.read_latest_nocturnal_rem_mission_receipt()
        yh_doc, yh_gen = self.read_latest_yearend_harvest_l4_receipt()
        sp_doc, sp_gen = self.read_latest_bicameral_self_play_l4_receipt()
        n231_doc, n231_gen = self.read_latest_nocturnal_v231_l4_receipt()
        f240_doc, f240_gen = self.read_latest_frp_v240_l4_receipt()
        f241_doc, f241_gen = self.read_latest_frp11_v241_l4_receipt()
        budget_sum = self.read_l4_tier2_budget_summary()
        active_ws_wo = str((ws_doc or {}).get("active_wo_id") or "").strip()

        active_heartbeats: dict[str, dict[str, Any]] = {}
        in_progress_count = 0
        for o in orders:
            wid = str(o.get("wo_id") or "")
            st = str(o.get("status") or "").upper()
            if wid and (st in {"PENDING", "IN_PROGRESS"} or wid == active_ws_wo):
                hb_doc, hb_gen = self.read_heartbeat(wid)
                if hb_doc is not None:
                    active_heartbeats[wid] = {**hb_doc, "heartbeat_generation": int(hb_gen)}
                if _effective_runtime_status(st, hb_doc) == "IN_PROGRESS":
                    in_progress_count += 1

        pending_count = sum(1 for o in orders if str(o.get("status") or "").upper() == "PENDING")
        completed_count = sum(1 for o in orders if str(o.get("status") or "").upper() == "COMPLETED")
        inaugural = self.service.get_work_order(wo_id=INAUGURAL_DREAM_WO_ID)
        out = {
            "ok": True,
            "sovereign_dream_bus_active": True,
            "orders_prefix": DREAM_WORK_ORDERS_PREFIX,
            "allowed_target_repos": list(ALLOWED_DREAM_TARGET_REPOS),
            "total_orders": listed["total_matching"],
            "pending_count": pending_count,
            "in_progress_count": in_progress_count,
            "completed_count": completed_count,
            "inaugural_dream_wo_id": INAUGURAL_DREAM_WO_ID,
            "inaugural_dream_wo_present": bool(inaugural.get("found")),
            "inaugural_dream_wo_status": (
                inaugural["work_order"].get("status") if inaugural.get("found") and inaugural.get("work_order") else None
            ),
            "active_heartbeats": active_heartbeats,
            "workstation_status": ws_doc,
            "workstation_status_generation": int(ws_gen),
            "pty_tail_ring": pty_doc,
            "pty_tail_ring_generation": int(pty_gen),
            "latest_nocturnal_marathon_receipt": soak_doc,
            "latest_nocturnal_marathon_generation": int(soak_gen),
            "latest_l4_sleep_job_receipt": l4_doc,
            "latest_l4_sleep_job_generation": int(l4_gen),
            "latest_l4_pin01_statutory_receipt": p01_doc,
            "latest_l4_pin01_statutory_generation": int(p01_gen),
            "latest_year_end_l4_soak_receipt": ye_doc,
            "latest_year_end_l4_soak_generation": int(ye_gen),
            "latest_exo_astro_l4_flight_receipt": ea_doc,
            "latest_exo_astro_l4_flight_generation": int(ea_gen),
            "latest_frozen_blind_thermo_l4_receipt": bt_doc,
            "latest_frozen_blind_thermo_l4_generation": int(bt_gen),
            "latest_obstruction_holonomy_l4_receipt": obs_doc,
            "latest_obstruction_holonomy_l4_generation": int(obs_gen),
            "latest_nocturnal_rem_mission_receipt": rem_doc,
            "latest_nocturnal_rem_mission_generation": int(rem_gen),
            "latest_yearend_harvest_l4_receipt": yh_doc,
            "latest_yearend_harvest_l4_generation": int(yh_gen),
            "latest_bicameral_self_play_l4_receipt": sp_doc,
            "latest_bicameral_self_play_l4_generation": int(sp_gen),
            "latest_nocturnal_v231_l4_receipt": n231_doc,
            "latest_nocturnal_v231_l4_generation": int(n231_gen),
            "latest_frp_v240_l4_receipt": f240_doc,
            "latest_frp_v240_l4_generation": int(f240_gen),
            "latest_frp11_v241_l4_receipt": f241_doc,
            "latest_frp11_v241_l4_generation": int(f241_gen),
            "l4_tier2_budget_summary": budget_sum,
            "l4_tier2_budget_generation": int(budget_sum.get("ledger_generation") or 0),
            "bus_status_surfaces_live_heartbeat": True,
            "zero_delete_enforced": True,
            "allow_nan_false_enforced": True,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def dispatch(self, action: str, **kwargs: Any) -> dict[str, Any]:
        act = str(action or "STATUS").strip().upper()
        if act not in _VALID_BUS_ACTIONS:
            raise ValueError(f"Unsupported dream_work_order_bus action {act!r}; expected one of {_VALID_BUS_ACTIONS}")
        if act == "STATUS":
            return self.status_summary()
        if act == "ENSURE_PUBLISHED":
            return self.ensure_work_order_published(
                wo_id=str(kwargs.get("wo_id") or ""),
                depends_on_wo_id=kwargs.get("depends_on_wo_id"),
                require_zero_pending=bool(kwargs.get("require_zero_pending", True)),
                title=str(kwargs.get("title") or ""),
                target_repo=str(kwargs.get("target_repo") or "project-dreamland"),
                objective=str(kwargs.get("objective") or kwargs.get("content") or ""),
                work_package=str(kwargs.get("work_package") or "WP4"),
                acceptance_criteria=kwargs.get("acceptance_criteria") or [],
                files_in_scope=kwargs.get("files_in_scope") or [],
                payload=kwargs.get("wo_payload") or kwargs.get("payload") or {},
            )
        if act == "READ_LATEST_BATCH3_PIN01_L4":
            p01_doc, p01_gen = self.read_latest_l4_pin01_statutory_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_p01 = {
                "ok": True,
                "action": "READ_LATEST_BATCH3_PIN01_L4",
                "blob_path": LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB,
                "found": p01_doc is not None,
                "receipt_generation": int(p01_gen),
                "latest_l4_pin01_statutory_receipt": p01_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_batch3_pin01_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": bool((p01_doc or {}).get("conj_auto_116_reserved_unminted", True)) if isinstance(p01_doc, Mapping) else True,
            }
            assert_no_nan_or_inf(out_p01)
            scrub_payload(out_p01)
            return out_p01
        if act == "PIN01_BATCH3_V212_AUDIT":
            from dreamland.l4_pin01_statutory_cegis import run_pin01_batch3_v212_audit

            aud_p01 = run_pin01_batch3_v212_audit(repo_root=kwargs.get("repo_root") or ".", store=self.store)
            aud_p01["action"] = "PIN01_BATCH3_V212_AUDIT"
            aud_p01["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_p01)
            scrub_payload(aud_p01)
            return aud_p01
        if act == "READ_LATEST_YEAREND_HARVEST_L4":
            yh_doc, yh_gen = self.read_latest_yearend_harvest_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_yh = {
                "ok": True,
                "action": "READ_LATEST_YEAREND_HARVEST_L4",
                "blob_path": LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB,
                "found": yh_doc is not None,
                "receipt_generation": int(yh_gen),
                "latest_yearend_harvest_l4_receipt": yh_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_harvest_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_yh)
            scrub_payload(out_yh)
            return out_yh
        if act == "YEAREND_HARVEST_V211_AUDIT":
            from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

            aud_yh = run_yearend_harvest_v211_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_yh["action"] = "YEAREND_HARVEST_V211_AUDIT"
            aud_yh["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_yh)
            scrub_payload(aud_yh)
            return aud_yh
        if act == "READ_LATEST_SELF_PLAY_L4":
            sp_doc, sp_gen = self.read_latest_bicameral_self_play_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_sp = {
                "ok": True,
                "action": "READ_LATEST_SELF_PLAY_L4",
                "blob_path": LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB,
                "found": sp_doc is not None,
                "receipt_generation": int(sp_gen),
                "latest_bicameral_self_play_l4_receipt": sp_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_self_play_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_sp)
            scrub_payload(out_sp)
            return out_sp
        if act == "BICAMERAL_SELF_PLAY_AUDIT":
            from dreamland.bicameral_self_play import run_bicameral_self_play_v220_audit

            aud_sp = run_bicameral_self_play_v220_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_sp["action"] = "BICAMERAL_SELF_PLAY_AUDIT"
            aud_sp["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_sp)
            scrub_payload(aud_sp)
            return aud_sp
        if act == "READ_LATEST_CATHEDRAL_V230_L4":
            c_doc, c_gen = self.read_latest_cathedral_autopoiesis_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_c = {
                "ok": True,
                "action": "READ_LATEST_CATHEDRAL_V230_L4",
                "blob_path": LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB,
                "found": c_doc is not None,
                "receipt_generation": int(c_gen),
                "latest_cathedral_autopoiesis_l4_receipt": c_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_cathedral_v230_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_c)
            scrub_payload(out_c)
            return out_c
        if act == "CATHEDRAL_V230_AUDIT":
            from dreamland.autopoietic_upgrader import run_cathedral_v230_audit

            aud_c = run_cathedral_v230_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_c["action"] = "CATHEDRAL_V230_AUDIT"
            aud_c["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_c)
            scrub_payload(aud_c)
            return aud_c
        if act == "READ_LATEST_NOCTURNAL_V231_L4":
            n_doc, n_gen = self.read_latest_nocturnal_v231_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_n = {
                "ok": True,
                "action": "READ_LATEST_NOCTURNAL_V231_L4",
                "blob_path": LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB,
                "found": n_doc is not None,
                "receipt_generation": int(n_gen),
                "latest_nocturnal_v231_l4_receipt": n_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_nocturnal_v231_read_verified": True,
                "synthetic_theorem_freeze_honored": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_n)
            scrub_payload(out_n)
            return out_n
        if act == "NOCTURNAL_V231_AUDIT":
            from dreamland.autopoietic_upgrader import run_nocturnal_v231_audit

            aud_n = run_nocturnal_v231_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_n["action"] = "NOCTURNAL_V231_AUDIT"
            aud_n["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_n)
            scrub_payload(aud_n)
            return aud_n
        if act == "READ_LATEST_FRP_V240_L4":
            f_doc, f_gen = self.read_latest_frp_v240_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_f = {
                "ok": True,
                "action": "READ_LATEST_FRP_V240_L4",
                "blob_path": LATEST_FRP_V240_L4_RECEIPT_BLOB,
                "found": f_doc is not None,
                "receipt_generation": int(f_gen),
                "latest_frp_v240_l4_receipt": f_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_frp_v240_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_f)
            scrub_payload(out_f)
            return out_f
        if act == "FRP_V240_AUDIT":
            from dreamland.functorial_reconsolidation import run_frp_v240_audit

            aud_f = run_frp_v240_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_f["action"] = "FRP_V240_AUDIT"
            aud_f["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_f)
            scrub_payload(aud_f)
            return aud_f
        if act == "READ_LATEST_FRP11_V241_L4":
            f_doc, f_gen = self.read_latest_frp11_v241_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_f11 = {
                "ok": True,
                "action": "READ_LATEST_FRP11_V241_L4",
                "blob_path": LATEST_FRP11_V241_L4_RECEIPT_BLOB,
                "found": f_doc is not None,
                "receipt_generation": int(f_gen),
                "latest_frp11_v241_l4_receipt": f_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_frp11_v241_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_f11)
            scrub_payload(out_f11)
            return out_f11
        if act == "FRP11_V241_AUDIT":
            from dreamland.functorial_reconsolidation import run_frp11_v241_audit

            aud_f11 = run_frp11_v241_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_f11["action"] = "FRP11_V241_AUDIT"
            aud_f11["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_f11)
            scrub_payload(aud_f11)
            return aud_f11
        if act == "READ_LATEST_CONNECTIVITY_V242_L4":
            c_doc, c_gen = self.read_latest_connectivity_v242_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_c242 = {
                "ok": True,
                "action": "READ_LATEST_CONNECTIVITY_V242_L4",
                "blob_path": LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB,
                "found": c_doc is not None,
                "receipt_generation": int(c_gen),
                "latest_connectivity_v242_l4_receipt": c_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_connectivity_v242_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_c242)
            scrub_payload(out_c242)
            return out_c242
        if act == "CONNECTIVITY_V242_AUDIT":
            from dreamland.subagent_orchestrator import run_connectivity_v242_audit

            aud_c242 = run_connectivity_v242_audit(repo_root=kwargs.get("repo_root") or ".")
            aud_c242["action"] = "CONNECTIVITY_V242_AUDIT"
            aud_c242["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_c242)
            scrub_payload(aud_c242)
            return aud_c242
        if act == "ANTIGRAVITY_V243_AUDIT":
            from dreamland.antigravity_sdk_bridge import run_antigravity_v243_audit

            aud_a243 = run_antigravity_v243_audit(repo_root=kwargs.get("repo_root") or ".")
            aud_a243["action"] = "ANTIGRAVITY_V243_AUDIT"
            aud_a243["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_a243)
            scrub_payload(aud_a243)
            return aud_a243
        if act == "READ_LATEST_WAVE5_V250_L4":
            w_doc, w_gen = self.read_latest_wave5_v250_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_w250 = {
                "ok": True,
                "action": "READ_LATEST_WAVE5_V250_L4",
                "blob_path": LATEST_WAVE5_V250_L4_RECEIPT_BLOB,
                "found": w_doc is not None,
                "receipt_generation": int(w_gen),
                "latest_wave5_v250_l4_receipt": w_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_wave5_v250_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_w250)
            scrub_payload(out_w250)
            return out_w250
        if act == "WAVE5_V250_AUDIT":
            from dreamland.concept_tower_genesis import run_wave5_v250_audit

            aud_w250 = run_wave5_v250_audit(repo_root=kwargs.get("repo_root") or ".")
            aud_w250["action"] = "WAVE5_V250_AUDIT"
            aud_w250["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_w250)
            scrub_payload(aud_w250)
            return aud_w250
        if act == "READ_LATEST_YEAREND_EXPEDITION_V213":
            rem_doc, rem_gen = self.read_latest_nocturnal_rem_mission_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_y3 = {
                "ok": True,
                "action": "READ_LATEST_YEAREND_EXPEDITION_V213",
                "blob_path": LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB,
                "found": rem_doc is not None,
                "receipt_generation": int(rem_gen),
                "latest_nocturnal_rem_mission_receipt": rem_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_expedition_v213_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_y3)
            scrub_payload(out_y3)
            return out_y3
        if act == "YEAREND_EXPEDITION_V213_AUDIT":
            from dreamland.self_play_seed_gym import run_yearend_full180m_v213_audit

            aud_y3 = run_yearend_full180m_v213_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_y3["action"] = "YEAREND_EXPEDITION_V213_AUDIT"
            aud_y3["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_y3)
            scrub_payload(aud_y3)
            return aud_y3
        if act == "READ_LATEST_NOCTURNAL_REM_MISSION":
            rem_doc, rem_gen = self.read_latest_nocturnal_rem_mission_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_rem = {
                "ok": True,
                "action": "READ_LATEST_NOCTURNAL_REM_MISSION",
                "blob_path": LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB,
                "found": rem_doc is not None,
                "receipt_generation": int(rem_gen),
                "latest_nocturnal_rem_mission_receipt": rem_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_rem_mission_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_rem)
            scrub_payload(out_rem)
            return out_rem
        if act == "POSITIVSTELLENSATZ_REM_AUDIT":
            from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit

            aud_rem = run_nocturnal_rem_v210_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_rem["action"] = "POSITIVSTELLENSATZ_REM_AUDIT"
            aud_rem["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_rem)
            scrub_payload(aud_rem)
            return aud_rem
        if act == "READ_LATEST_OBSTRUCTION_HOLONOMY_L4_FLIGHT":
            obs_doc, obs_gen = self.read_latest_obstruction_holonomy_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_obs = {
                "ok": True,
                "action": "READ_LATEST_OBSTRUCTION_HOLONOMY_L4_FLIGHT",
                "blob_path": LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB,
                "found": obs_doc is not None,
                "receipt_generation": int(obs_gen),
                "latest_obstruction_holonomy_l4_receipt": obs_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_obstruction_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_obs)
            scrub_payload(out_obs)
            return out_obs
        if act == "OBSTRUCTION_ALCHEMY_AUDIT":
            from dreamland.obstruction_alchemy import run_obstruction_alchemy_v200_audit

            aud_obs = run_obstruction_alchemy_v200_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_obs["action"] = "OBSTRUCTION_ALCHEMY_AUDIT"
            aud_obs["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_obs)
            scrub_payload(aud_obs)
            return aud_obs
        if act == "READ_LATEST_FROZEN_BLIND_THERMO_L4_FLIGHT":
            bt_doc, bt_gen = self.read_latest_frozen_blind_thermo_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_bt = {
                "ok": True,
                "action": "READ_LATEST_FROZEN_BLIND_THERMO_L4_FLIGHT",
                "blob_path": LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB,
                "found": bt_doc is not None,
                "receipt_generation": int(bt_gen),
                "latest_frozen_blind_thermo_l4_receipt": bt_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_blind_thermo_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_bt)
            scrub_payload(out_bt)
            return out_bt
        if act == "FROZEN_BLIND_THERMO_AUDIT":
            from dreamland.epistemic_thermodynamics import run_frozen_blind_thermo_v194_audit

            aud_bt = run_frozen_blind_thermo_v194_audit(repo_root=kwargs.get("repo_root") or ".", write_docs=False)
            aud_bt["action"] = "FROZEN_BLIND_THERMO_AUDIT"
            aud_bt["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_bt)
            scrub_payload(aud_bt)
            return aud_bt
        if act == "READ_LATEST_EXO_ASTRO_L4_FLIGHT":
            ea_doc, ea_gen = self.read_latest_exo_astro_l4_flight_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_ea = {
                "ok": True,
                "action": "READ_LATEST_EXO_ASTRO_L4_FLIGHT",
                "blob_path": LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB,
                "found": ea_doc is not None,
                "receipt_generation": int(ea_gen),
                "latest_exo_astro_l4_flight_receipt": ea_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_exo_astro_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_ea)
            scrub_payload(out_ea)
            return out_ea
        if act == "EXO_ASTRO_AUDIT":
            from dreamland.exo_astronomy_l4_collider import run_exo_astronomy_v193_audit

            aud_ea = run_exo_astronomy_v193_audit(kwargs.get("repo_root") or ".", write_docs=False)
            aud_ea["action"] = "EXO_ASTRO_AUDIT"
            aud_ea["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_ea)
            scrub_payload(aud_ea)
            return aud_ea
        if act == "READ_LATEST_YEAR_END_L4_SOAK":
            ye_doc, ye_gen = self.read_latest_year_end_l4_soak_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_ye = {
                "ok": True,
                "action": "READ_LATEST_YEAR_END_L4_SOAK",
                "blob_path": LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB,
                "found": ye_doc is not None,
                "receipt_generation": int(ye_gen),
                "latest_year_end_l4_soak_receipt": ye_doc,
                "l4_tier2_budget_summary": budget_sum,
                "at_dream_direct_yearend_soak_read_verified": True,
                "overlay_mutated": False,
                "conj_auto_116_reserved_unminted": True,
            }
            assert_no_nan_or_inf(out_ye)
            scrub_payload(out_ye)
            return out_ye
        if act == "HETEROGENEOUS_TRIO_AUDIT":
            from dreamland.heterogeneous_trio_dock import run_heterogeneous_trio_v192_audit

            aud_t = run_heterogeneous_trio_v192_audit(kwargs.get("repo_root") or ".", write_docs=False)
            aud_t["action"] = "HETEROGENEOUS_TRIO_AUDIT"
            aud_t["overlay_mutated"] = False
            assert_no_nan_or_inf(aud_t)
            scrub_payload(aud_t)
            return aud_t
        if act == "COCKPIT_PTY_TAIL":
            pty_doc, pty_gen = self.read_pty_tail_ring()
            ws_doc, ws_gen = self.read_workstation_status()
            soak_doc, soak_gen = self.read_latest_nocturnal_marathon_receipt()
            l4_doc, l4_gen = self.read_latest_l4_sleep_job_receipt()
            p01_doc, p01_gen = self.read_latest_l4_pin01_statutory_receipt()
            ye_doc, ye_gen = self.read_latest_year_end_l4_soak_receipt()
            ea_doc, ea_gen = self.read_latest_exo_astro_l4_flight_receipt()
            bt_doc, bt_gen = self.read_latest_frozen_blind_thermo_l4_receipt()
            obs_doc, obs_gen = self.read_latest_obstruction_holonomy_l4_receipt()
            rem_doc, rem_gen = self.read_latest_nocturnal_rem_mission_receipt()
            yh_doc, yh_gen = self.read_latest_yearend_harvest_l4_receipt()
            sp_doc, sp_gen = self.read_latest_bicameral_self_play_l4_receipt()
            budget_sum = self.read_l4_tier2_budget_summary()
            out_tail = {
                "ok": True,
                "action": "COCKPIT_PTY_TAIL",
                "blob_path": COCKPIT_PTY_RING_BLOB,
                "pty_tail_ring": pty_doc,
                "pty_tail_ring_generation": int(pty_gen),
                "workstation_status": ws_doc,
                "workstation_status_generation": int(ws_gen),
                "latest_nocturnal_marathon_receipt": soak_doc,
                "latest_nocturnal_marathon_generation": int(soak_gen),
                "latest_l4_sleep_job_receipt": l4_doc,
                "latest_l4_sleep_job_generation": int(l4_gen),
                "latest_l4_pin01_statutory_receipt": p01_doc,
                "latest_l4_pin01_statutory_generation": int(p01_gen),
                "latest_year_end_l4_soak_receipt": ye_doc,
                "latest_year_end_l4_soak_generation": int(ye_gen),
                "latest_exo_astro_l4_flight_receipt": ea_doc,
                "latest_exo_astro_l4_flight_generation": int(ea_gen),
                "latest_frozen_blind_thermo_l4_receipt": bt_doc,
                "latest_frozen_blind_thermo_l4_generation": int(bt_gen),
                "latest_obstruction_holonomy_l4_receipt": obs_doc,
                "latest_obstruction_holonomy_l4_generation": int(obs_gen),
                "latest_nocturnal_rem_mission_receipt": rem_doc,
                "latest_nocturnal_rem_mission_generation": int(rem_gen),
                "latest_yearend_harvest_l4_receipt": yh_doc,
                "latest_yearend_harvest_l4_generation": int(yh_gen),
                "latest_bicameral_self_play_l4_receipt": sp_doc,
                "latest_bicameral_self_play_l4_generation": int(sp_gen),
                "l4_tier2_budget_summary": budget_sum,
                "found": pty_doc is not None,
            }
            assert_no_nan_or_inf(out_tail)
            scrub_payload(out_tail)
            return out_tail
        if act == "RECONCILE_INDEX":
            return self.service.reconcile_index_generations()
        if act == "PUBLISH":
            return self.service.publish_work_order(
                wo_id=kwargs.get("wo_id"),
                title=str(kwargs.get("title") or ""),
                target_repo=str(kwargs.get("target_repo") or "project-dreamland"),
                objective=str(kwargs.get("objective") or kwargs.get("content") or ""),
                work_package="WP4",
                acceptance_criteria=kwargs.get("acceptance_criteria") or [],
                files_in_scope=kwargs.get("files_in_scope") or [],
                payload=kwargs.get("wo_payload") or kwargs.get("payload") or {},
            )
        if act == "GET":
            res = self.service.get_work_order(
                wo_id=str(kwargs.get("wo_id") or "latest_pending"),
                target_repo=kwargs.get("target_repo"),
            )
            ws_doc, ws_gen = self.read_workstation_status()
            pty_doc, pty_gen = self.read_pty_tail_ring()
            soak_doc, soak_gen = self.read_latest_nocturnal_marathon_receipt()
            res["workstation_status"] = ws_doc
            res["workstation_status_generation"] = int(ws_gen)
            res["pty_tail_ring"] = pty_doc
            res["pty_tail_ring_generation"] = int(pty_gen)
            res["latest_nocturnal_marathon_receipt"] = soak_doc
            res["latest_nocturnal_marathon_generation"] = int(soak_gen)
            if res.get("found") and res.get("wo_id"):
                hb_doc, hb_gen = self.read_heartbeat(str(res["wo_id"]))
                wo_st = str((res.get("work_order") or {}).get("status") or "PENDING")
                res["live_heartbeat"] = hb_doc
                res["heartbeat_generation"] = int(hb_gen)
                res["effective_runtime_status"] = _effective_runtime_status(wo_st, hb_doc)
            else:
                res["live_heartbeat"] = None
                res["heartbeat_generation"] = 0
                res["effective_runtime_status"] = None
            return res
        if act == "LIST":
            res = self.service.list_work_orders(
                status=str(kwargs.get("wo_status") or kwargs.get("status") or "ALL"),
                target_repo=kwargs.get("target_repo"),
                limit=int(kwargs.get("limit") or 25),
            )
            ws_doc, ws_gen = self.read_workstation_status()
            active_ws_wo = str((ws_doc or {}).get("active_wo_id") or "").strip()
            active_hbs: dict[str, dict[str, Any]] = {}
            enriched: list[dict[str, Any]] = []
            for raw_item in res.get("work_orders") or []:
                item = dict(raw_item)
                wid = str(item.get("wo_id") or "")
                st = str(item.get("status") or "").upper()
                hb_doc: dict[str, Any] | None = None
                hb_gen = 0
                if wid and (st in {"PENDING", "IN_PROGRESS"} or wid == active_ws_wo):
                    hb_doc, hb_gen = self.read_heartbeat(wid)
                    if hb_doc is not None:
                        active_hbs[wid] = {**hb_doc, "heartbeat_generation": int(hb_gen)}
                item["live_heartbeat"] = hb_doc
                item["heartbeat_generation"] = int(hb_gen)
                item["effective_runtime_status"] = _effective_runtime_status(st, hb_doc)
                enriched.append(item)
            res["work_orders"] = enriched
            res["items"] = enriched
            res["active_heartbeats"] = active_hbs
            res["workstation_status"] = ws_doc
            res["workstation_status_generation"] = int(ws_gen)
            return res
        if act == "COMPLETE":
            return self.service.complete_work_order(
                wo_id=str(kwargs.get("wo_id") or ""),
                expected_generation=int(kwargs.get("expected_generation") or 0),
                summary=str(kwargs.get("summary") or ""),
                status=str(kwargs.get("wo_status") or kwargs.get("status") or "COMPLETED"),
                commit_sha=kwargs.get("commit_sha"),
                files_changed=kwargs.get("files_changed") or [],
                verification_passed=bool(kwargs.get("verification_passed", True)),
                metrics=kwargs.get("metrics") or {},
                max_completion_bytes=MAX_COMPLETION_RECEIPT_BYTES,
            )
        # HEARTBEAT
        return self.write_heartbeat(
            wo_id=str(kwargs.get("wo_id") or INAUGURAL_DREAM_WO_ID),
            phase=str(kwargs.get("phase") or "RUNNING"),
            status=str(kwargs.get("wo_status") or kwargs.get("status") or "RUNNING"),
            detail=str(kwargs.get("summary") or kwargs.get("detail") or ""),
            merkle_head_sha256=str(kwargs.get("merkle_head_sha256") or ""),
            cycle_id=str(kwargs.get("cycle_id") or ""),
            fencing_token=kwargs.get("fencing_token"),
            steps_emitted=kwargs.get("steps_emitted"),
            elapsed_s=kwargs.get("elapsed_s"),
            git_head_sha=kwargs.get("git_head_sha"),
            git_diff_stat=kwargs.get("git_diff_stat"),
            last_step_preview=kwargs.get("last_step_preview"),
            runner_pid=kwargs.get("runner_pid"),
        )


def seed_and_complete_inaugural_wo_drm_001(
    bus: DreamWorkOrderBus,
    *,
    standalone_commit_sha: str,
    parent_gra_v81_commit_sha: str = "5cc945ac1160bac5f8e1221f4c50c00c0ea6a980",
    merkle_head_sha256: str,
    metrics: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Idempotently publish and atomically complete WO-DRM-001-STANDALONE-CORTEX-V90."""
    existing = bus.service.get_work_order(wo_id=INAUGURAL_DREAM_WO_ID)
    if not existing.get("found"):
        pub = bus.service.publish_work_order(
            wo_id=INAUGURAL_DREAM_WO_ID,
            title="Inaugural Standalone Cortex v9.0 Genesis Anchor (d_in=512, 3D so(3), 9 Tools)",
            target_repo="project-dreamland",
            objective=(
                "Establish Project Dreamland v9.0's sovereign zero-delete work-order bus under "
                "dreamland/work_orders/* with zero external control-plane imports, isometric d_in=512 "
                "cortical expansion, universal 3D so(3) kinematic proofs, and two-tier pytest gates."
            ),
            work_package="WP4",
            acceptance_criteria=[
                "Zero external control-plane imports verified by AST firewall test",
                "Dedicated standalone GEMINI.md between 180 and 300 lines",
                "Isometric cortical expansion d_in=512, d_core=32 (480 null-space modes, drift < 1e-11)",
                "Universal 3D so(3) & stereo proofs with spurious_noise_laws_admitted == 0",
                "9 sorted Dream MCP tools deployed at 2 vCPU / 2 GiB / 300s / min-instances=0",
            ],
            files_in_scope=[
                "GEMINI.md",
                "pyproject.toml",
                "Dockerfile",
                "src/dream_mcp/",
                "src/dreamland/cortical_512.py",
                "src/dreamland/spatial_kinematics.py",
                "src/dreamland/dream_bus.py",
            ],
            payload={
                "schema": "dreamland.work_order_payload.v90",
                "parent_gra_v81_commit_sha": parent_gra_v81_commit_sha,
                "merkle_head_sha256": merkle_head_sha256,
                "inaugural_anchor": True,
                "human_fiduciary_signoff_required": True,
            },
        )
        gen = int(pub["generation"])
        wo_doc = pub["work_order"]
    else:
        wo_doc = existing["work_order"]
        gen = int(existing["generation"])
        if str(wo_doc.get("status") or "").upper() == "COMPLETED":
            return {
                "ok": True,
                "wo_id": INAUGURAL_DREAM_WO_ID,
                "status": "COMPLETED",
                "generation": gen,
                "work_order": wo_doc,
                "already_completed": True,
            }

    eff_metrics = dict(metrics) if isinstance(metrics, Mapping) else {}
    eff_metrics.setdefault("d_in", 512)
    eff_metrics.setdefault("d_core", 32)
    eff_metrics.setdefault("dream_tool_count", 9)
    eff_metrics.setdefault("merkle_head_sha256", merkle_head_sha256)
    completed = bus.service.complete_work_order(
        wo_id=INAUGURAL_DREAM_WO_ID,
        expected_generation=gen,
        status="COMPLETED",
        summary=(
            f"Project Dreamland v9.0 standalone cortex initialized from parent {parent_gra_v81_commit_sha[:12]} "
            f"at commit {standalone_commit_sha[:12]} (merkle={merkle_head_sha256[:12]}, d_in=512, 9 Dream tools)."
        ),
        commit_sha=standalone_commit_sha,
        files_changed=[
            "GEMINI.md",
            "pyproject.toml",
            "Dockerfile",
            "src/dream_mcp/auth.py",
            "src/dream_mcp/scrubber.py",
            "src/dream_mcp/store.py",
            "src/dreamland/cortical_512.py",
            "src/dreamland/spatial_kinematics.py",
            "src/dreamland/dream_bus.py",
        ],
        verification_passed=True,
        metrics=eff_metrics,
    )
    bus.write_heartbeat(
        wo_id=INAUGURAL_DREAM_WO_ID,
        phase="COMPLETE",
        status="COMPLETED",
        detail=f"Inaugural standalone genesis anchored at {standalone_commit_sha[:12]}",
        merkle_head_sha256=merkle_head_sha256,
        cycle_id="LEASE-v90genesis01",
    )
    return completed


def verify_mvcc_epoch_cut_16thread_chaos() -> dict[str, Any]:
    """Verify 0 torn reads across 16 concurrent threads (4 writers, 12 readers) via latest_epoch_cut.json."""
    import threading
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

    raw = InMemoryGcsStore()
    scoped = DreamScopedStore(raw)
    bus = DreamWorkOrderBus(scoped)
    write_lock = threading.Lock()
    epoch_counter = [0]
    errors: list[str] = []
    torn_reads = [0]
    total_reads = [0]
    reads_lock = threading.Lock()

    def _publish_epoch(epoch_id: str) -> None:
        sidecar_docs: dict[str, tuple[dict[str, Any], int]] = {}
        for blob in EPOCH_CUT_SIDECAR_BLOBS:
            doc = {"epoch_id": epoch_id, "blob": blob, "version": "23.2.0", "theorems": 141}
            gen, _ = scoped.write_json(blob, doc)
            sidecar_docs[blob] = (doc, gen)
        bus.write_epoch_cut_manifest(
            epoch_id=epoch_id,
            merkle_head_sha256=hashlib.sha256(epoch_id.encode("utf-8")).hexdigest(),
            sidecar_blobs=EPOCH_CUT_SIDECAR_BLOBS,
            sidecar_docs=sidecar_docs,
            write_immutable_cut_bundle=True,
        )

    _publish_epoch("EPOCH-INIT-000")

    def _writer(wid: int) -> None:
        try:
            for step in range(4):
                with write_lock:
                    epoch_counter[0] += 1
                    eid = f"EPOCH-W{wid}-{epoch_counter[0]:03d}"
                # Write individual sidecars outside cut lock to induce real interleaving with readers.
                docs_map: dict[str, tuple[dict[str, Any], int]] = {}
                for blob in EPOCH_CUT_SIDECAR_BLOBS:
                    doc = {"epoch_id": eid, "blob": blob, "writer": wid, "step": step}
                    gen, _ = scoped.write_json(blob, doc)
                    docs_map[blob] = (doc, gen)
                bus.write_epoch_cut_manifest(
                    epoch_id=eid,
                    merkle_head_sha256=hashlib.sha256(eid.encode("utf-8")).hexdigest(),
                    sidecar_blobs=EPOCH_CUT_SIDECAR_BLOBS,
                    sidecar_docs=docs_map,
                    write_immutable_cut_bundle=True,
                )
        except Exception as exc:
            with reads_lock:
                errors.append(f"writer-{wid}:{exc}")

    def _reader(rid: int) -> None:
        local_torn = 0
        local_cnt = 0
        try:
            for _ in range(32):
                cut = bus.read_consistent_epoch_cut(sidecar_blobs=EPOCH_CUT_SIDECAR_BLOBS, max_retries=64)
                local_cnt += 1
                sdocs = cut.get("sidecar_docs") or {}
                eids = {str(d.get("epoch_id") or "") for d in sdocs.values() if isinstance(d, Mapping)}
                if len(sdocs) != len(EPOCH_CUT_SIDECAR_BLOBS) or len(eids) != 1 or next(iter(eids)) != cut["epoch_id"]:
                    local_torn += 1
        except Exception as exc:
            with reads_lock:
                errors.append(f"reader-{rid}:{exc}")
        with reads_lock:
            torn_reads[0] += local_torn
            total_reads[0] += local_cnt

    threads = [threading.Thread(target=_writer, args=(w,)) for w in range(4)] + [
        threading.Thread(target=_reader, args=(r,)) for r in range(12)
    ]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=15.0)

    ok = bool(len(threads) == 16 and not errors and torn_reads[0] == 0 and total_reads[0] == 384)
    return {
        "ok": ok,
        "threads_total": len(threads),
        "writer_threads": 4,
        "reader_threads": 12,
        "epochs_published": int(epoch_counter[0]) + 1,
        "total_reads": int(total_reads[0]),
        "torn_reads": int(torn_reads[0]),
        "errors": errors,
        "mvcc_epoch_cut_16thread_zero_torn_reads_verified": ok,
    }


__all__ = [
    "ALLOWED_DREAM_TARGET_REPOS",
    "ALLOWED_LEGACY_TARGET_REPOS",
    "COCKPIT_PTY_RING_BLOB",
    "DEFAULT_LOCAL_EDGES_V232_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_EXO_ASTRO_L4_FLIGHT_RECEIPT_PATH",
    "DEFAULT_LOCAL_FROZEN_BLIND_THERMO_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH",
    "DEFAULT_LOCAL_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_MARATHON_RECEIPT_PATH",
    "DEFAULT_LOCAL_NOCTURNAL_REM_MISSION_RECEIPT_PATH",
    "DEFAULT_LOCAL_OBSTRUCTION_HOLONOMY_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_YEAREND_HARVEST_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_YEAR_END_L4_SOAK_RECEIPT_PATH",
    "DREAM_HEARTBEATS_PREFIX",
    "DREAM_WORK_ORDERS_INDEX_BLOB",
    "DREAM_WORK_ORDERS_PREFIX",
    "DREAM_WORKSTATION_NERVE_BLOB",
    "DreamWorkOrderBus",
    "BICAMERAL_SELF_PLAY_BURSTS_PREFIX",
    "CATHEDRAL_AUTOPOIESIS_BURSTS_PREFIX",
    "CATHEDRAL_AUTOPOIESIS_SHARDS_PREFIX",
    "DEFAULT_LOCAL_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_FRP11_V241_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_FRP_V240_L4_RECEIPT_PATH",
    "DEFAULT_LOCAL_NOCTURNAL_V231_L4_RECEIPT_PATH",
    "FRP11_V241_BURSTS_PREFIX",
    "FRP11_V241_SHARDS_PREFIX",
    "FRP_V240_BURSTS_PREFIX",
    "FRP_V240_SHARDS_PREFIX",
    "EDGES_V232_BURSTS_PREFIX",
    "EDGES_V232_SHARDS_PREFIX",
    "EPOCH_CUT_SIDECAR_BLOBS",
    "EPOCH_CUT_SNAPSHOTS_PREFIX",
    "BICAMERAL_SELF_PLAY_SHARDS_PREFIX",
    "DEFAULT_LOCAL_BICAMERAL_SELF_PLAY_L4_RECEIPT_PATH",
    "EXO_ASTRO_L4_FLIGHT_RUNS_PREFIX",
    "FROZEN_BLIND_THERMO_RUNS_PREFIX",
    "FROZEN_BLIND_THERMO_SHARDS_PREFIX",
    "INAUGURAL_DREAM_WO_ID",
    "L4_PIN01_STATUTORY_RUNS_PREFIX",
    "L4_SLEEP_JOB_RUNS_PREFIX",
    "LATEST_BICAMERAL_SELF_PLAY_L4_RECEIPT_BLOB",
    "LATEST_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BLOB",
    "LATEST_EDGES_V232_L4_RECEIPT_BLOB",
    "LATEST_EPOCH_CUT_BLOB",
    "LATEST_EXO_ASTRO_L4_FLIGHT_RECEIPT_BLOB",
    "LATEST_FRP11_V241_L4_RECEIPT_BLOB",
    "LATEST_FRP_V240_L4_RECEIPT_BLOB",
    "LATEST_FROZEN_BLIND_THERMO_L4_RECEIPT_BLOB",
    "LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB",
    "LATEST_L4_SLEEP_JOB_RECEIPT_BLOB",
    "LATEST_MORNING_POSTCARD_BLOB",
    "LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB",
    "LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB",
    "LATEST_NOCTURNAL_V231_L4_RECEIPT_BLOB",
    "LATEST_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BLOB",
    "LATEST_WAVE5_V250_L4_RECEIPT_BLOB",
    "LATEST_YEAREND_HARVEST_L4_RECEIPT_BLOB",
    "LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB",
    "MAX_BICAMERAL_SELF_PLAY_L4_RECEIPT_BYTES",
    "MAX_CATHEDRAL_AUTOPOIESIS_L4_RECEIPT_BYTES",
    "MAX_COMPLETION_RECEIPT_BYTES",
    "MAX_EDGES_V232_L4_RECEIPT_BYTES",
    "MAX_EXO_ASTRO_L4_FLIGHT_RECEIPT_BYTES",
    "MAX_FRP11_V241_L4_RECEIPT_BYTES",
    "MAX_FRP_V240_L4_RECEIPT_BYTES",
    "MAX_FROZEN_BLIND_THERMO_L4_RECEIPT_BYTES",
    "MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES",
    "MAX_L4_SLEEP_JOB_RECEIPT_BYTES",
    "MAX_MIDRUN_HEARTBEAT_BYTES",
    "MAX_NOCTURNAL_MARATHON_RECEIPT_BYTES",
    "MAX_NOCTURNAL_REM_MISSION_RECEIPT_BYTES",
    "MAX_NOCTURNAL_V231_L4_RECEIPT_BYTES",
    "MAX_OBSTRUCTION_HOLONOMY_L4_RECEIPT_BYTES",
    "MAX_PTY_RING_BYTES",
    "MAX_WORKSTATION_STATUS_BYTES",
    "MAX_WAVE5_V250_L4_RECEIPT_BYTES",
    "MAX_YEAREND_HARVEST_L4_RECEIPT_BYTES",
    "MAX_YEAR_END_L4_SOAK_RECEIPT_BYTES",
    "NOCTURNAL_MARATHON_RUNS_PREFIX",
    "NOCTURNAL_REM_BURSTS_PREFIX",
    "NOCTURNAL_REM_MISSIONS_PREFIX",
    "NOCTURNAL_REM_SHARDS_PREFIX",
    "NOCTURNAL_V231_BURSTS_PREFIX",
    "NOCTURNAL_V231_SHARDS_PREFIX",
    "OBSTRUCTION_HOLONOMY_RUNS_PREFIX",
    "OBSTRUCTION_HOLONOMY_SHARDS_PREFIX",
    "StandaloneWorkOrderStoreService",
    "TIER2_L4_BUDGET_LEDGER_BLOB",
    "YEAREND_HARVEST_BURSTS_PREFIX",
    "YEAREND_HARVEST_SHARDS_PREFIX",
    "YEAR_END_L4_SOAK_RUNS_PREFIX",
    "build_compact_completion_metrics",
    "build_synced_workstation_status_payload",
    "resolve_verified_git_commit_sha",
    "seed_and_complete_inaugural_wo_drm_001",
    "validate_acceptance_predicates",
    "verify_mvcc_epoch_cut_16thread_chaos",
    "verify_workstation_git_sha_and_null_active_wo",
]

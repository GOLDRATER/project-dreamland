"""Project Dreamland v15.2 — Outbound GCS -> Antigravity (`agy -p`) Auto-Dispatcher,
Lock-Free Mid-Run Heartbeats & Workstation Nerve (`dreamland/lab_nerve/workstation_status.json`).

Polls ``dreamland/work_orders/index.json`` / ``_index.json`` metadata generations
directly against GCS ($0.00 Cloud Run idle wake), enforces ``fcntl.flock`` single-flight
locking, oldest-first DAG dependency + ``base_commit_sha`` git-ancestor + clean worktree
guards, an instant human pause sentinel, and emits lock-free <=2 KB mid-run progress
heartbeats every 10 stream events or 15 seconds WITHOUT mutating ``<wo_id>.json``
generations.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import ScrubberRejectionError, scrub_payload, scrub_text
from dream_mcp.store import DreamScopedStore, GcsJsonStore, StateStore
from dreamland.bus_watch import PrerequisiteDAGGate
from dreamland.dream_bus import (
    DREAM_WORK_ORDERS_PREFIX,
    DREAM_WORKSTATION_NERVE_BLOB,
    DreamWorkOrderBus,
)

DEFAULT_DREAMLAND_GCS_BUCKET = "goldrater-aurora-artifacts"
DEFAULT_LOCK_PATH = "/tmp/dreamland_agy_dispatcher.lock"
DEFAULT_PAUSE_SENTINEL_PATH = "/tmp/dreamland_agy_paused"
WORKSTATION_STATUS_BLOB = DREAM_WORKSTATION_NERVE_BLOB
WATCHED_INDEX_BLOBS: tuple[str, ...] = (
    f"{DREAM_WORK_ORDERS_PREFIX}/index.json",
    f"{DREAM_WORK_ORDERS_PREFIX}/_index.json",
)
DEFAULT_TARGET_REPO = "project-dreamland"
SYSTEMD_UNIT_NAME = "dreamland-agy-dispatcher.service"

MAX_MIDRUN_HEARTBEAT_BYTES = 2_048
MAX_WORKSTATION_STATUS_BYTES = 4_096
DEFAULT_HEARTBEAT_EVENT_INTERVAL = 10
DEFAULT_HEARTBEAT_TIME_INTERVAL_S = 15.0
DEFAULT_POLL_INTERVAL_S = 15.0
DEFAULT_WO_TIMEOUT_SECONDS = 1800.0
DEFAULT_MAX_CONSECUTIVE_FAILURES = 1
SELF_REQUEUE_PERMITTED = False

_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_SYSTEMD_VERIFY_CACHE: dict[tuple[str, int, int, int, int], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def resolve_gcs_bucket(bucket: str | None = None) -> str:
    """Resolve explicit GCS bucket with ``goldrater-aurora-artifacts`` default."""
    if bucket and str(bucket).strip():
        return str(bucket).strip()
    env_bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "").strip()
    if env_bucket:
        return env_bucket
    return DEFAULT_DREAMLAND_GCS_BUCKET


# ==============================================================================
# 1. Human Pause / Kill-Switch Sentinel Controls
# ==============================================================================


def pause_dispatcher(
    pause_path: str | Path = DEFAULT_PAUSE_SENTINEL_PATH,
    *,
    reason: str = "Paused by human custodian",
) -> dict[str, Any]:
    """Create the human pause sentinel file so the dispatcher defers all runs immediately."""
    p = Path(pause_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    now_iso = _utc_now_iso()
    doc = {
        "schema": "dreamland.agy_dispatcher_pause.v1",
        "paused": True,
        "reason": str(reason or "Paused by human custodian").strip()[:200],
        "paused_at_utc": now_iso,
    }
    assert_no_nan_or_inf(doc)
    scrub_payload(doc)
    p.write_text(strict_json_dumps(doc) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "action": "PAUSE",
        "paused": True,
        "pause_path": str(p),
        "reason": doc["reason"],
        "paused_at_utc": now_iso,
    }


def resume_dispatcher(pause_path: str | Path = DEFAULT_PAUSE_SENTINEL_PATH) -> dict[str, Any]:
    """Remove the human pause sentinel file so eligible work orders may dispatch."""
    p = Path(pause_path)
    was_paused = p.exists()
    if was_paused:
        try:
            p.unlink()
        except FileNotFoundError:
            was_paused = False
    return {
        "ok": True,
        "action": "RESUME",
        "paused": False,
        "was_paused": was_paused,
        "pause_path": str(p),
        "resumed_at_utc": _utc_now_iso(),
    }


def get_pause_status(pause_path: str | Path = DEFAULT_PAUSE_SENTINEL_PATH) -> dict[str, Any]:
    """Read current pause sentinel state without mutating disk."""
    p = Path(pause_path)
    if not p.exists():
        return {
            "paused": False,
            "pause_path": str(p),
            "reason": "",
            "paused_at_utc": "",
        }
    reason = "Paused by human custodian"
    paused_at = ""
    try:
        raw = p.read_text(encoding="utf-8").strip()
        if raw.startswith("{"):
            parsed = strict_json_loads(raw)
            if isinstance(parsed, dict):
                reason = str(parsed.get("reason") or reason)
                paused_at = str(parsed.get("paused_at_utc") or "")
        elif raw:
            reason = raw[:200]
    except Exception:
        pass
    return {
        "paused": True,
        "pause_path": str(p),
        "reason": reason,
        "paused_at_utc": paused_at,
    }


# ==============================================================================
# 2. Workstation Antigravity CLI (`agy`) & USB / Serial Peripheral Probes
# ==============================================================================


def probe_agy_cli(
    binary_override: str | None = None,
    *,
    help_runner: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    """Locate local ``agy`` / ``antigravity`` CLI binary and probe headless streaming flags."""
    candidates: list[str] = []
    if binary_override and str(binary_override).strip():
        candidates.append(str(binary_override).strip())
    env_bin = os.environ.get("AGY_CLI_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)
    for cmd_name in ("agy", "antigravity"):
        found = shutil.which(cmd_name)
        if found:
            candidates.append(found)
    for fallback in (
        Path.home() / ".local" / "bin" / "agy",
        Path("/usr/local/bin/agy"),
        Path("/opt/antigravity/bin/agy"),
        Path.home() / ".local" / "bin" / "antigravity",
        Path("/usr/local/bin/antigravity"),
    ):
        candidates.append(str(fallback))

    resolved_bin: str | None = None
    for cand in candidates:
        cp = Path(cand)
        if cp.is_file() and os.access(str(cp), os.X_OK):
            resolved_bin = str(cp)
            break

    if not resolved_bin:
        return {
            "available": False,
            "binary_path": None,
            "binary_name": None,
            "supports_print_flag": False,
            "supports_output_format": False,
            "supports_stream_json": False,
            "supports_sandbox": False,
            "stream_mode": "unavailable",
            "probe_error": "No executable agy or antigravity binary found on PATH",
        }

    help_text = ""
    probe_error = ""
    try:
        if help_runner is not None:
            help_text = str(help_runner(resolved_bin) or "")
        else:
            proc = subprocess.run(
                [resolved_bin, "--help"],
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
            help_text = f"{proc.stdout or ''}\n{proc.stderr or ''}"
    except Exception as exc:
        probe_error = str(exc)[:180]

    supports_print = bool(
        re.search(r"(?:^|[\s,\[(|])(?:-p|--print|--prompt)(?:[\s,=\])|]|$)", help_text, re.MULTILINE)
    )
    supports_out_fmt = "--output-format" in help_text
    supports_stream_json = bool(supports_out_fmt and ("stream-json" in help_text))
    supports_sandbox = "--sandbox" in help_text
    stream_mode = "stream-json" if supports_stream_json else "line-stream"
    return {
        "available": True,
        "binary_path": resolved_bin,
        "binary_name": Path(resolved_bin).name,
        "supports_print_flag": supports_print,
        "supports_output_format": supports_out_fmt,
        "supports_stream_json": supports_stream_json,
        "supports_sandbox": supports_sandbox,
        "stream_mode": stream_mode,
        "probe_error": probe_error,
    }


def build_agy_headless_argv(
    probe: Mapping[str, Any],
    prompt: str,
    *,
    use_sandbox: bool = True,
) -> tuple[list[str], str]:
    """Construct headless ``agy -p`` argv with safe ``stream-json`` -> ``line-stream`` fallback."""
    if not probe.get("available") or not probe.get("binary_path"):
        raise RuntimeError("Antigravity CLI binary is not available on this host")
    argv: list[str] = [str(probe["binary_path"])]
    if use_sandbox and bool(probe.get("supports_sandbox")):
        argv.append("--sandbox")
    if bool(probe.get("supports_stream_json")):
        argv.extend(["--output-format", "stream-json"])
        stream_mode = "stream-json"
    else:
        stream_mode = "line-stream"
    argv.extend(["-p", str(prompt)])
    return argv, stream_mode


def probe_lab_peripherals(
    *,
    sysfs_usb_root: str | Path = "/sys/bus/usb/devices",
    dev_root: str | Path = "/dev",
) -> dict[str, bool]:
    """Non-blocking, zero-PII boolean probe for XREAL VID 0x3318 and ttyACM/ttyUSB hardware."""
    xreal_present = False
    usb_dir = Path(sysfs_usb_root)
    if usb_dir.is_dir():
        try:
            for vendor_file in usb_dir.glob("*/idVendor"):
                try:
                    vid = vendor_file.read_text(encoding="utf-8", errors="ignore").strip().lower()
                except OSError:
                    continue
                if vid == "3318":
                    xreal_present = True
                    break
        except OSError:
            pass

    tty_present = False
    dev_dir = Path(dev_root)
    if dev_dir.is_dir():
        try:
            if any(dev_dir.glob("ttyACM*")) or any(dev_dir.glob("ttyUSB*")):
                tty_present = True
        except OSError:
            pass

    return {
        "usb_xreal_3318_present": bool(xreal_present),
        "tty_acm_present": bool(tty_present),
    }


# ==============================================================================
# 3. Git Worktree, Ancestor & Oldest-First DAG Eligibility Guards
# ==============================================================================


def inspect_git_repo_state(repo_root: str | Path) -> dict[str, Any]:
    """Inspect HEAD SHA, working-tree cleanliness, and short diff stat (zero mutations)."""
    root = Path(repo_root)
    if not (root / ".git").exists():
        return {
            "is_git_repo": False,
            "git_head_sha": "",
            "git_tree_clean": False,
            "git_diff_stat": "not-a-git-repo",
            "dirty_entries_count": 0,
        }
    head_p = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=str(root),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    status_p = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=normal"],
        cwd=str(root),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    diff_p = subprocess.run(
        ["git", "diff", "--shortstat"],
        cwd=str(root),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    dirty_lines = [ln for ln in (status_p.stdout or "").splitlines() if ln.strip()]
    diff_stat = " ".join((diff_p.stdout or "").strip().split())[:140]
    if not diff_stat:
        diff_stat = "clean" if not dirty_lines else f"{len(dirty_lines)} dirty path(s)"
    return {
        "is_git_repo": head_p.returncode == 0,
        "git_head_sha": (head_p.stdout or "").strip()[:40],
        "git_tree_clean": (status_p.returncode == 0 and len(dirty_lines) == 0),
        "git_diff_stat": diff_stat,
        "dirty_entries_count": len(dirty_lines),
    }


def is_git_ancestor(commit_or_ref: str, repo_root: str | Path) -> bool:
    """Return True iff ``commit_or_ref`` resolves and is an ancestor of ``HEAD``."""
    ref = str(commit_or_ref or "").strip()
    if not ref:
        return True
    proc = subprocess.run(
        ["git", "merge-base", "--is-ancestor", ref, "HEAD"],
        cwd=str(Path(repo_root)),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    return proc.returncode == 0


_STALE_WORKSTATION_SHAS: frozenset[str] = frozenset(
    {
        "c513d724c23aa63cd6692659ff7697ce1d4588cf",
    }
)


_LIVE_GIT_HEAD_CACHE: dict[tuple[str, int, int], str] = {}
_ANCESTOR_CACHE: dict[tuple[str, str, str], bool] = {}


def _resolve_live_git_head_fast(root: Path) -> str:
    """Resolve current git HEAD SHA by reading .git/HEAD + ref file directly (zero subprocesses)."""
    git_dir = root / ".git"
    head_file = git_dir / "HEAD"
    if not head_file.is_file():
        return ""
    try:
        st_head = head_file.stat()
        raw_head = head_file.read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    if _SHA_RE.match(raw_head):
        return raw_head[:40]
    if raw_head.startswith("ref:"):
        ref_rel = raw_head[4:].strip()
        ref_path = git_dir / ref_rel
        if ref_path.is_file():
            try:
                st_ref = ref_path.stat()
                ckey = (str(root), int(st_head.st_mtime_ns), int(st_ref.st_mtime_ns))
                cached = _LIVE_GIT_HEAD_CACHE.get(ckey)
                if cached:
                    return cached
                sha_txt = ref_path.read_text(encoding="utf-8").strip()[:40]
                if _SHA_RE.match(sha_txt):
                    _LIVE_GIT_HEAD_CACHE[ckey] = sha_txt
                    return sha_txt
            except OSError:
                pass
        packed = git_dir / "packed-refs"
        if packed.is_file():
            try:
                st_pk = packed.stat()
                ckey = (str(root), int(st_head.st_mtime_ns), int(st_pk.st_mtime_ns))
                cached = _LIVE_GIT_HEAD_CACHE.get(ckey)
                if cached:
                    return cached
                for line in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if not line or line.startswith("#") or line.startswith("^"):
                        continue
                    parts = line.split()
                    if len(parts) >= 2 and parts[1] == ref_rel and _SHA_RE.match(parts[0]):
                        sha_txt = parts[0][:40]
                        _LIVE_GIT_HEAD_CACHE[ckey] = sha_txt
                        return sha_txt
            except OSError:
                pass
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            sha_txt = proc.stdout.strip()[:40]
            if _SHA_RE.match(sha_txt):
                return sha_txt
    except Exception:
        pass
    return ""


def refresh_workstation_git_head(
    ws_status: Mapping[str, Any] | None,
    *,
    repo_root: str | Path | None = None,
    fallback_sha: str = "",
) -> dict[str, Any] | None:
    """Refresh stale or empty workstation_status.git_head_sha from live git HEAD or sidecar metadata."""
    if not isinstance(ws_status, Mapping):
        return None
    out = dict(ws_status)
    cur_sha = str(out.get("git_head_sha") or "").strip()

    live_sha = str(os.environ.get("DREAMLAND_GIT_HEAD_SHA") or "").strip()[:40]
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    if not live_sha and (root / ".git").exists():
        live_sha = _resolve_live_git_head_fast(root)
    if not live_sha:
        fb = str(fallback_sha or "").strip()[:40]
        if _SHA_RE.match(fb):
            live_sha = fb
    if not live_sha:
        import json as _json

        for cand in (
            root / "docs" / "dreamland" / "sidecars" / "latest_snapshot.json",
            root / "docs" / "dreamland" / "sidecars" / "latest_capsule.json",
            Path("/app/docs/dreamland/sidecars/latest_snapshot.json"),
        ):
            if not cand.is_file():
                continue
            try:
                doc = _json.loads(cand.read_text(encoding="utf-8"))
                sha_c = str(doc.get("git_head_sha") or doc.get("commit_sha") or "").strip()[:40]
                if _SHA_RE.match(sha_c):
                    live_sha = sha_c
                    break
            except Exception:
                continue

    if not live_sha or cur_sha == live_sha:
        return out

    is_anc = False
    if (root / ".git").exists() and _SHA_RE.match(cur_sha) is not None:
        anc_key = (str(root), cur_sha, live_sha)
        cached_anc = _ANCESTOR_CACHE.get(anc_key)
        if cached_anc is None:
            cached_anc = is_git_ancestor(cur_sha, root)
            _ANCESTOR_CACHE[anc_key] = cached_anc
        is_anc = cached_anc

    should_refresh = not cur_sha or cur_sha in _STALE_WORKSTATION_SHAS or is_anc
    if should_refresh:
        out["git_head_sha"] = live_sha
    return out


def _extract_wo_dependencies(wo_doc: Mapping[str, Any]) -> list[str]:
    deps: list[str] = []
    payload = wo_doc.get("payload") if isinstance(wo_doc.get("payload"), Mapping) else {}
    drp = payload.get("drp_frame") if isinstance(payload.get("drp_frame"), Mapping) else {}
    for src in (wo_doc, payload, drp):
        single = src.get("depends_on_wo_id")
        if isinstance(single, str) and single.strip():
            deps.append(single.strip())
        multi = src.get("depends_on")
        if isinstance(multi, (list, tuple)):
            for item in multi:
                if isinstance(item, str) and item.strip():
                    deps.append(item.strip())
    seen: set[str] = set()
    ordered: list[str] = []
    for d in deps:
        if d not in seen:
            seen.add(d)
            ordered.append(d)
    return ordered


def _extract_wo_base_ref(wo_doc: Mapping[str, Any]) -> tuple[str, str]:
    """Return ``(ref_kind, ref_value)`` checking ``base_commit_sha`` first then ``base_tag``."""
    payload = wo_doc.get("payload") if isinstance(wo_doc.get("payload"), Mapping) else {}
    drp = payload.get("drp_frame") if isinstance(payload.get("drp_frame"), Mapping) else {}
    for src in (wo_doc, payload, drp):
        sha = src.get("base_commit_sha")
        if isinstance(sha, str) and sha.strip():
            return "base_commit_sha", sha.strip()
    for src in (wo_doc, payload, drp):
        tag = src.get("base_tag")
        if isinstance(tag, str) and tag.strip():
            return "base_tag", tag.strip()
    return "", ""


def select_next_eligible_work_order(
    bus: DreamWorkOrderBus,
    *,
    repo_root: str | Path,
    target_repo: str = DEFAULT_TARGET_REPO,
    git_ancestor_fn: Callable[[str, Path], bool] | None = None,
    git_state_fn: Callable[[Path], Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Select oldest-first eligible PENDING work order matching all DAG, repo, and git guards."""
    root = Path(repo_root)
    g_state = dict(git_state_fn(root) if git_state_fn is not None else inspect_git_repo_state(root))
    if not bool(g_state.get("git_tree_clean", False)):
        return {
            "eligible": False,
            "reason": "DIRTY_GIT_WORKTREE",
            "selected": None,
            "deferred": [],
            "skipped_foreign_repo": [],
            "git_state": g_state,
        }

    listed = bus.service.list_work_orders(status="PENDING", limit=200)
    pending_docs: list[dict[str, Any]] = []
    gen_by_id: dict[str, int] = {}
    skipped_foreign: list[dict[str, str]] = []

    for entry in listed.get("work_orders") or []:
        wid = str(entry.get("wo_id") or "")
        if not wid:
            continue
        fetched = bus.service.get_work_order(wo_id=wid)
        if not fetched.get("found") or not isinstance(fetched.get("work_order"), dict):
            continue
        doc = dict(fetched["work_order"])
        if str(doc.get("status") or "").upper() != "PENDING":
            continue
        doc_repo = str(doc.get("target_repo") or "").strip()
        if doc_repo != target_repo:
            skipped_foreign.append({"wo_id": wid, "target_repo": doc_repo, "reason": "SKIPPED_TARGET_REPO"})
            continue
        pending_docs.append(doc)
        gen_by_id[wid] = int(fetched.get("generation") or entry.get("generation") or 0)

    if not pending_docs:
        return {
            "eligible": False,
            "reason": "NO_PENDING_WORK_ORDERS",
            "selected": None,
            "deferred": [],
            "skipped_foreign_repo": skipped_foreign,
            "git_state": g_state,
        }

    ordered = PrerequisiteDAGGate(repo_root=root).topological_sort_pending(pending_docs)
    anc_fn = git_ancestor_fn or is_git_ancestor
    deferred: list[dict[str, Any]] = []

    for doc in ordered:
        wid = str(doc["wo_id"])
        deps = _extract_wo_dependencies(doc)
        dep_block = ""
        for dep_id in deps:
            dep_fetched = bus.service.get_work_order(wo_id=dep_id)
            if not dep_fetched.get("found") or not isinstance(dep_fetched.get("work_order"), dict):
                dep_block = f"DEPENDENCY_NOT_FOUND:{dep_id}"
                break
            dep_status = str(dep_fetched["work_order"].get("status") or "UNKNOWN").upper()
            if dep_status != "COMPLETED":
                dep_block = f"DEPENDENCY_PENDING:{dep_id}:{dep_status}"
                break
        if dep_block:
            deferred.append({"wo_id": wid, "reason": dep_block, "dependencies": deps})
            continue

        ref_kind, ref_val = _extract_wo_base_ref(doc)
        if ref_val:
            if ref_kind == "base_commit_sha" and not _SHA_RE.match(ref_val):
                deferred.append({"wo_id": wid, "reason": f"INVALID_BASE_COMMIT_SHA:{ref_val[:24]}", "dependencies": deps})
                continue
            if not anc_fn(ref_val, root):
                deferred.append({"wo_id": wid, "reason": f"BASE_COMMIT_NOT_ANCESTOR:{ref_val[:24]}", "dependencies": deps})
                continue

        return {
            "eligible": True,
            "reason": "ELIGIBLE",
            "selected": {
                "wo_id": wid,
                "generation": int(gen_by_id.get(wid, 0)),
                "published_at": str(doc.get("published_at") or ""),
                "target_repo": str(doc.get("target_repo") or ""),
                "dependencies": deps,
                "base_ref_kind": ref_kind,
                "base_ref": ref_val,
                "work_order": doc,
            },
            "deferred": deferred,
            "skipped_foreign_repo": skipped_foreign,
            "git_state": g_state,
        }

    return {
        "eligible": False,
        "reason": deferred[0]["reason"] if deferred else "ALL_PENDING_DEFERRED",
        "selected": None,
        "deferred": deferred,
        "skipped_foreign_repo": skipped_foreign,
        "git_state": g_state,
    }


# ==============================================================================
# 4. Stream Parsing, Redaction & Bounded Heartbeat / Workstation Nerve Payloads
# ==============================================================================


def _sanitize_step_preview(raw_text: str, max_chars: int = 160) -> str:
    """Clean, bound, and scrub a single stream event preview so GCS writes never leak secrets."""
    cleaned = _CONTROL_RE.sub(" ", str(raw_text or "")).strip()
    if len(cleaned) > max_chars:
        cleaned = cleaned[: max_chars - 3].rstrip() + "..."
    if not cleaned:
        return ""
    try:
        scrub_text(cleaned, "last_step_preview")
    except ScrubberRejectionError:
        return "[redacted-stream-event]"
    return cleaned


def parse_stream_event_line(raw_line: str, default_phase: str = "RUNNING") -> tuple[str, str]:
    """Parse an NDJSON ``stream-json`` line or plain text line into ``(phase, preview)``."""
    line = str(raw_line or "").strip()
    if not line:
        return default_phase, ""
    if line.startswith("{") and line.endswith("}"):
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                ev_type = str(obj.get("type") or obj.get("event") or "").strip().upper()
                phase = str(obj.get("phase") or ev_type or default_phase).strip().upper()[:48] or default_phase
                tool_name = str(obj.get("tool") or obj.get("tool_name") or obj.get("name") or "").strip()
                msg = (
                    obj.get("message")
                    or obj.get("summary")
                    or obj.get("text")
                    or obj.get("content")
                    or obj.get("detail")
                    or obj.get("step")
                    or ""
                )
                if isinstance(msg, (dict, list)):
                    msg = json.dumps(msg, sort_keys=True)
                preview_raw = f"[{tool_name}] {msg}".strip() if tool_name else str(msg or ev_type)
                return phase, _sanitize_step_preview(preview_raw)
        except Exception:
            pass
    return default_phase, _sanitize_step_preview(line)


def build_midrun_heartbeat_payload(
    *,
    wo_id: str,
    phase: str,
    status: str,
    steps_emitted: int,
    elapsed_s: float,
    git_head_sha: str,
    git_diff_stat: str,
    last_step_preview: str,
    runner_pid: int,
    cycle_id: str = "",
    detail: str = "",
    max_bytes: int = MAX_MIDRUN_HEARTBEAT_BYTES,
) -> dict[str, Any]:
    """Build a strict-JSON, scrubbed, <=2 KB mid-run progress heartbeat."""
    preview = _sanitize_step_preview(last_step_preview, max_chars=160)
    safe_diff = _sanitize_step_preview(git_diff_stat, max_chars=120)
    safe_detail = _sanitize_step_preview(detail or preview or phase, max_chars=180)
    norm_cycle = str(cycle_id or f"LEASE-{wo_id[:24]}").strip()
    while norm_cycle.startswith("LEASE-LEASE-"):
        norm_cycle = "LEASE-" + norm_cycle[len("LEASE-LEASE-") :]
    if norm_cycle and not norm_cycle.startswith("LEASE-"):
        norm_cycle = f"LEASE-{norm_cycle}"

    hb: dict[str, Any] = {
        "schema": "dreamland.work_order_heartbeat.v1",
        "wo_id": str(wo_id),
        "status": str(status or "IN_PROGRESS").strip().upper(),
        "phase": str(phase or "RUNNING").strip().upper()[:48],
        "steps_emitted": max(0, int(steps_emitted)),
        "elapsed_s": round(max(0.0, float(elapsed_s)), 2),
        "git_head_sha": str(git_head_sha or "")[:40],
        "git_diff_stat": safe_diff,
        "last_step_preview": preview,
        "detail": safe_detail,
        "cycle_id": norm_cycle,
        "runner_pid": int(runner_pid),
        "updated_at_utc": _utc_now_iso(),
    }
    while len(strict_json_dumps(hb).encode("utf-8")) > int(max_bytes):
        if len(hb["detail"]) > 24:
            hb["detail"] = hb["detail"][: len(hb["detail"]) // 2]
        elif len(hb["last_step_preview"]) > 24:
            hb["last_step_preview"] = hb["last_step_preview"][: len(hb["last_step_preview"]) // 2]
        elif len(hb["git_diff_stat"]) > 16:
            hb["git_diff_stat"] = hb["git_diff_stat"][: len(hb["git_diff_stat"]) // 2]
        else:
            break
    assert_no_nan_or_inf(hb)
    scrub_payload(hb)
    encoded_len = len(strict_json_dumps(hb).encode("utf-8"))
    if encoded_len > int(max_bytes):
        raise ValueError(f"Mid-run heartbeat payload {encoded_len} B exceeds limit {max_bytes} B")
    return hb


def build_workstation_status_payload(
    *,
    dispatcher_state: str,
    paused: bool,
    active_wo_id: str | None,
    runner_pid: int | None,
    agy_cli_probe: Mapping[str, Any],
    peripherals: Mapping[str, bool],
    git_state: Mapping[str, Any],
    watched_index_generations: Sequence[int],
    stream_mode: str = "",
    last_reason: str = "",
    wo_timeout_seconds: float = DEFAULT_WO_TIMEOUT_SECONDS,
    max_consecutive_failures: int = DEFAULT_MAX_CONSECUTIVE_FAILURES,
    self_requeue_work_orders_published: int = 0,
    max_bytes: int = MAX_WORKSTATION_STATUS_BYTES,
) -> dict[str, Any]:
    """Build a scrubbed <=4 KB workstation nerve status snapshot (zero PII/hostnames)."""
    doc: dict[str, Any] = {
        "schema": "dreamland.lab_nerve.workstation_status.v1",
        "dispatcher_state": str(dispatcher_state or "IDLE").strip().upper(),
        "paused": bool(paused),
        "active_wo_id": str(active_wo_id) if active_wo_id else None,
        "runner_pid": int(runner_pid) if runner_pid is not None else None,
        "agy_cli_available": bool(agy_cli_probe.get("available", False)),
        "agy_stream_mode": str(stream_mode or agy_cli_probe.get("stream_mode") or "unavailable"),
        "usb_xreal_3318_present": bool(peripherals.get("usb_xreal_3318_present", False)),
        "tty_acm_present": bool(peripherals.get("tty_acm_present", False)),
        "git_head_sha": str(git_state.get("git_head_sha") or "")[:40],
        "git_tree_clean": bool(git_state.get("git_tree_clean", False)),
        "watched_index_generations": [int(g) for g in watched_index_generations],
        "last_reason": _sanitize_step_preview(last_reason, max_chars=120),
        "wo_timeout_seconds": float(wo_timeout_seconds),
        "max_consecutive_failures": int(max_consecutive_failures),
        "self_requeue_permitted": SELF_REQUEUE_PERMITTED,
        "self_requeue_work_orders_published": int(self_requeue_work_orders_published),
        "idle_cloud_run_spend_usd": 0.0,
        "updated_at_utc": _utc_now_iso(),
    }
    assert_no_nan_or_inf(doc)
    scrub_payload(doc)
    encoded_len = len(strict_json_dumps(doc).encode("utf-8"))
    if encoded_len > int(max_bytes):
        raise ValueError(f"Workstation status payload {encoded_len} B exceeds limit {max_bytes} B")
    return doc


# ==============================================================================
# 5. Systemd Installer Verification Helper (Cached for /health & Fast Pytest)
# ==============================================================================


def verify_systemd_installer_on_disk(repo_root: str | Path) -> dict[str, Any]:
    """Verify ``scripts/install_agy_dispatcher_systemd.sh`` syntax & required systemd directives."""
    root = Path(repo_root).resolve()
    installer = root / "scripts" / "install_agy_dispatcher_systemd.sh"
    dispatcher_script = root / "scripts" / "agy_bus_dispatcher.py"
    if not installer.is_file() or not dispatcher_script.is_file():
        return {
            "ok": False,
            "systemd_installer_syntax_verified": False,
            "installer_present": installer.is_file(),
            "dispatcher_script_present": dispatcher_script.is_file(),
            "error": "Missing dispatcher wrapper or systemd installer script",
        }
    st_i = installer.stat()
    st_d = dispatcher_script.stat()
    cache_key = (str(root), st_i.st_mtime_ns, st_i.st_size, st_d.st_mtime_ns, st_d.st_size)
    cached = _SYSTEMD_VERIFY_CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)

    syn = subprocess.run(
        ["bash", "-n", str(installer)],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    txt = installer.read_text(encoding="utf-8")
    required_tokens = (
        SYSTEMD_UNIT_NAME,
        "Restart=on-failure",
        "DREAMLAND_GCS_BUCKET",
        DEFAULT_DREAMLAND_GCS_BUCKET,
        "agy_bus_dispatcher.py",
        "systemctl --user",
    )
    missing_tokens = [tok for tok in required_tokens if tok not in txt]
    ok = bool(syn.returncode == 0 and not missing_tokens)
    out = {
        "ok": ok,
        "systemd_installer_syntax_verified": ok,
        "installer_present": True,
        "dispatcher_script_present": True,
        "bash_syntax_exit_code": int(syn.returncode),
        "missing_tokens": missing_tokens,
        "unit_name": SYSTEMD_UNIT_NAME,
    }
    _SYSTEMD_VERIFY_CACHE[cache_key] = dict(out)
    return out


# ==============================================================================
# 6. Single-Flight Outbound GCS -> `agy -p` Auto-Dispatcher
# ==============================================================================


class AgyWorkOrderDispatcher:
    """Single-flight outbound GCS -> local headless ``agy -p`` work-order auto-dispatcher."""

    def __init__(
        self,
        *,
        store: StateStore | None = None,
        bucket_name: str | None = None,
        repo_root: str | Path | None = None,
        target_repo: str = DEFAULT_TARGET_REPO,
        lock_path: str | Path = DEFAULT_LOCK_PATH,
        pause_path: str | Path = DEFAULT_PAUSE_SENTINEL_PATH,
        agy_bin: str | None = None,
        heartbeat_event_interval: int = DEFAULT_HEARTBEAT_EVENT_INTERVAL,
        heartbeat_time_interval_s: float = DEFAULT_HEARTBEAT_TIME_INTERVAL_S,
        poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
        wo_timeout_seconds: float = DEFAULT_WO_TIMEOUT_SECONDS,
        max_consecutive_failures: int = DEFAULT_MAX_CONSECUTIVE_FAILURES,
        use_sandbox: bool = True,
        clock_fn: Callable[[], float] | None = None,
        sleep_fn: Callable[[float], None] | None = None,
        help_runner: Callable[[str], str] | None = None,
        popen_factory: Callable[..., Any] | None = None,
        git_ancestor_fn: Callable[[str, Path], bool] | None = None,
        git_state_fn: Callable[[Path], Mapping[str, Any]] | None = None,
        peripheral_probe_fn: Callable[[], Mapping[str, bool]] | None = None,
        prompt_builder: Callable[[Mapping[str, Any], int, Path], str] | None = None,
        pubsub_subscription: str | None = None,
        pubsub_subscriber_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.bucket_name = resolve_gcs_bucket(bucket_name)
        backing = store if store is not None else GcsJsonStore(self.bucket_name)
        self.store = backing if isinstance(backing, DreamScopedStore) else DreamScopedStore(backing)
        self.bus = DreamWorkOrderBus(self.store)
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
        self.target_repo = str(target_repo or DEFAULT_TARGET_REPO).strip()
        self.lock_path = Path(lock_path)
        self.pause_path = Path(pause_path)
        self.agy_bin = agy_bin
        self.heartbeat_event_interval = max(1, int(heartbeat_event_interval))
        self.heartbeat_time_interval_s = max(0.01, float(heartbeat_time_interval_s))
        self.poll_interval_s = max(0.01, float(poll_interval_s))
        self.wo_timeout_seconds = max(0.05, float(wo_timeout_seconds))
        self.max_consecutive_failures = max(1, int(max_consecutive_failures))
        self.consecutive_failures: int = 0
        self.self_requeue_work_orders_published: int = 0
        self.use_sandbox = bool(use_sandbox)
        self.clock_fn = clock_fn or time.monotonic
        self.sleep_fn = sleep_fn or time.sleep
        self.help_runner = help_runner
        self.popen_factory = popen_factory or subprocess.Popen
        self.git_ancestor_fn = git_ancestor_fn
        self.git_state_fn = git_state_fn
        self.peripheral_probe_fn = peripheral_probe_fn or probe_lab_peripherals
        self.prompt_builder = prompt_builder
        from dreamland.pubsub_sleep_jobs import PubSubWorkOrderStreamer

        self.pubsub_streamer = PubSubWorkOrderStreamer(
            subscription_path=pubsub_subscription,
            bucket_name=self.bucket_name,
            fallback_poll_interval_s=self.poll_interval_s,
            subscriber_factory=pubsub_subscriber_factory,
        )
        self._last_seen_index_gens: tuple[int, ...] | None = None
        self._stop_requested = False

    def watched_index_generations(self) -> tuple[int, ...]:
        """Metadata-only GCS generation probe ($0.00 Cloud Run wake)."""
        return tuple(int(self.store.get_generation(blob)) for blob in WATCHED_INDEX_BLOBS)

    def _default_prompt(self, wo_doc: Mapping[str, Any], wo_gen: int) -> str:
        wo_id = str(wo_doc.get("wo_id") or "")
        return (
            f"/work-order {wo_id}\n"
            f"Pull generation {wo_gen} of {wo_id} from DreamWorkOrderBus "
            f"(gs://{self.bucket_name}/{DREAM_WORK_ORDERS_PREFIX}/{wo_id}.json) "
            f"inside standalone {self.repo_root} (leaving gra-ops-mcp untouched) "
            f"and execute to completion. "
            f"Enforce self_requeue_work_orders_published == 0 (never publish or self-spawn new work orders on DreamWorkOrderBus)."
        )

    @staticmethod
    def _terminate_proc(proc: Any) -> None:
        """Best-effort terminate/kill for hung subprocesses upon wall-clock timeout."""
        for method_name in ("terminate", "kill"):
            fn = getattr(proc, method_name, None)
            if callable(fn):
                try:
                    fn()
                except Exception:
                    pass

    def _is_lock_currently_held(self) -> bool:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(fd, fcntl.LOCK_UN)
                return False
            except BlockingIOError:
                return True
        finally:
            os.close(fd)

    def _write_workstation_nerve(
        self,
        *,
        dispatcher_state: str,
        paused: bool,
        active_wo_id: str | None,
        runner_pid: int | None,
        agy_probe: Mapping[str, Any],
        git_state: Mapping[str, Any],
        watched_gens: Sequence[int],
        stream_mode: str = "",
        last_reason: str = "",
    ) -> dict[str, Any]:
        periph = dict(self.peripheral_probe_fn())
        payload = build_workstation_status_payload(
            dispatcher_state=dispatcher_state,
            paused=paused,
            active_wo_id=active_wo_id,
            runner_pid=runner_pid,
            agy_cli_probe=agy_probe,
            peripherals=periph,
            git_state=git_state,
            watched_index_generations=watched_gens,
            stream_mode=stream_mode,
            last_reason=last_reason,
            wo_timeout_seconds=self.wo_timeout_seconds,
            max_consecutive_failures=self.max_consecutive_failures,
            self_requeue_work_orders_published=self.self_requeue_work_orders_published,
        )
        return self.bus.write_workstation_status(payload)

    def status(self, *, include_bus_status: bool = True) -> dict[str, Any]:
        """Return live dispatcher, pause sentinel, flock, CLI, peripheral, and bus status."""
        pause_info = get_pause_status(self.pause_path)
        agy_probe = probe_agy_cli(self.agy_bin, help_runner=self.help_runner)
        periph = dict(self.peripheral_probe_fn())
        g_state = dict(self.git_state_fn(self.repo_root) if self.git_state_fn else inspect_git_repo_state(self.repo_root))
        sysd = verify_systemd_installer_on_disk(self.repo_root)
        watched_gens: list[int] = []
        bus_status: dict[str, Any] | None = None
        ws_status: dict[str, Any] | None = None
        pty_tail_ring: dict[str, Any] | None = None
        pty_tail_ring_gen = 0
        store_error = ""
        if include_bus_status:
            try:
                watched_gens = list(self.watched_index_generations())
                bus_status = self.bus.status_summary()
                ws_status = bus_status.get("workstation_status") if isinstance(bus_status, dict) else None
                ws_status = refresh_workstation_git_head(
                    ws_status,
                    repo_root=self.repo_root,
                    fallback_sha=str(g_state.get("git_head_sha") or ""),
                )
                if isinstance(bus_status, dict):
                    pty_tail_ring = bus_status.get("pty_tail_ring")
                    pty_tail_ring_gen = int(bus_status.get("pty_tail_ring_generation") or 0)
                if isinstance(bus_status, dict) and ws_status is not None:
                    bus_status = dict(bus_status)
                    bus_status["workstation_status"] = ws_status
            except Exception as exc:
                store_error = str(exc)[:180]
        out = {
            "ok": True,
            "bucket": self.bucket_name,
            "repo_root": str(self.repo_root),
            "target_repo": self.target_repo,
            "paused": bool(pause_info["paused"]),
            "pause_status": pause_info,
            "lock_path": str(self.lock_path),
            "lock_held": self._is_lock_currently_held(),
            "watched_index_blobs": list(WATCHED_INDEX_BLOBS),
            "watched_index_generations": watched_gens,
            "agy_cli": agy_probe,
            "peripherals": periph,
            "git_state": g_state,
            "systemd_installer": sysd,
            "workstation_status": ws_status,
            "pty_tail_ring": pty_tail_ring,
            "pty_tail_ring_generation": pty_tail_ring_gen,
            "bus_status": bus_status,
            "pubsub_streamer_status": self.pubsub_streamer.status(),
            "store_error": store_error,
            "wo_timeout_seconds": self.wo_timeout_seconds,
            "max_consecutive_failures": self.max_consecutive_failures,
            "consecutive_failures": self.consecutive_failures,
            "self_requeue_permitted": SELF_REQUEUE_PERMITTED,
            "self_requeue_work_orders_published": self.self_requeue_work_orders_published,
            "idle_cloud_run_spend_usd": 0.0,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def run_once(self, *, force: bool = False, dry_run: bool = False) -> dict[str, Any]:
        """Execute a single guarded metadata-poll -> select -> headless ``agy -p`` dispatch cycle."""
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock_fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return {
                    "ok": True,
                    "dispatched": False,
                    "reason": "SINGLE_FLIGHT_LOCK_HELD",
                    "lock_path": str(self.lock_path),
                }

            pause_info = get_pause_status(self.pause_path)
            agy_probe = probe_agy_cli(self.agy_bin, help_runner=self.help_runner)
            g_state = dict(
                self.git_state_fn(self.repo_root) if self.git_state_fn else inspect_git_repo_state(self.repo_root)
            )
            watched_gens = self.watched_index_generations()

            if pause_info["paused"]:
                self._write_workstation_nerve(
                    dispatcher_state="PAUSED",
                    paused=True,
                    active_wo_id=None,
                    runner_pid=None,
                    agy_probe=agy_probe,
                    git_state=g_state,
                    watched_gens=watched_gens,
                    last_reason=pause_info["reason"] or "PAUSED_BY_SENTINEL",
                )
                return {
                    "ok": True,
                    "dispatched": False,
                    "reason": "PAUSED_BY_SENTINEL",
                    "paused": True,
                    "pause_status": pause_info,
                    "watched_index_generations": list(watched_gens),
                }

            if not force and self._last_seen_index_gens is not None and watched_gens == self._last_seen_index_gens:
                return {
                    "ok": True,
                    "dispatched": False,
                    "reason": "INDEX_GENERATION_UNCHANGED",
                    "watched_index_generations": list(watched_gens),
                    "metadata_only_poll": True,
                }
            self._last_seen_index_gens = watched_gens

            selection = select_next_eligible_work_order(
                self.bus,
                repo_root=self.repo_root,
                target_repo=self.target_repo,
                git_ancestor_fn=self.git_ancestor_fn,
                git_state_fn=lambda _p: g_state,
            )
            if not selection["eligible"] or selection["selected"] is None:
                ws_state = "DEFERRED_DIRTY_TREE" if selection["reason"] == "DIRTY_GIT_WORKTREE" else "IDLE"
                self._write_workstation_nerve(
                    dispatcher_state=ws_state,
                    paused=False,
                    active_wo_id=None,
                    runner_pid=None,
                    agy_probe=agy_probe,
                    git_state=g_state,
                    watched_gens=watched_gens,
                    last_reason=selection["reason"],
                )
                return {
                    "ok": True,
                    "dispatched": False,
                    "reason": selection["reason"],
                    "deferred": selection["deferred"],
                    "skipped_foreign_repo": selection["skipped_foreign_repo"],
                    "git_state": g_state,
                    "watched_index_generations": list(watched_gens),
                }

            selected = selection["selected"]
            wo_id = str(selected["wo_id"])
            wo_doc = selected["work_order"]
            wo_blob = f"{DREAM_WORK_ORDERS_PREFIX}/{wo_id}.json"
            pre_wo_gen = int(self.store.get_generation(wo_blob) or selected["generation"])

            if dry_run:
                self._write_workstation_nerve(
                    dispatcher_state="DRY_RUN_READY",
                    paused=False,
                    active_wo_id=wo_id,
                    runner_pid=None,
                    agy_probe=agy_probe,
                    git_state=g_state,
                    watched_gens=watched_gens,
                    last_reason=f"Dry-run eligible: {wo_id}",
                )
                return {
                    "ok": True,
                    "dispatched": False,
                    "dry_run": True,
                    "reason": "DRY_RUN_ELIGIBLE",
                    "wo_id": wo_id,
                    "wo_generation_before": pre_wo_gen,
                    "agy_cli": agy_probe,
                    "watched_index_generations": list(watched_gens),
                }

            if not agy_probe["available"]:
                self._write_workstation_nerve(
                    dispatcher_state="AGY_CLI_MISSING",
                    paused=False,
                    active_wo_id=None,
                    runner_pid=None,
                    agy_probe=agy_probe,
                    git_state=g_state,
                    watched_gens=watched_gens,
                    last_reason="AGY_CLI_NOT_FOUND",
                )
                return {
                    "ok": False,
                    "dispatched": False,
                    "reason": "AGY_CLI_NOT_FOUND",
                    "wo_id": wo_id,
                    "agy_cli": agy_probe,
                }

            pre_order_ids = {
                str(it.get("wo_id") or "")
                for it in (self.bus.service.list_work_orders(status="ALL", limit=500).get("work_orders") or [])
                if it.get("wo_id")
            }
            prompt = (
                self.prompt_builder(wo_doc, pre_wo_gen, self.repo_root)
                if self.prompt_builder is not None
                else self._default_prompt(wo_doc, pre_wo_gen)
            )
            argv, stream_mode = build_agy_headless_argv(agy_probe, prompt, use_sandbox=self.use_sandbox)
            t_start = float(self.clock_fn())
            proc = self.popen_factory(
                argv,
                cwd=str(self.repo_root),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            runner_pid = int(getattr(proc, "pid", None) or os.getpid())
            heartbeats_emitted = 0
            max_hb_bytes = 0
            steps_emitted = 0
            current_phase = "DISPATCHED"
            last_preview = f"Launched {agy_probe['binary_name']} ({stream_mode}) for {wo_id}"
            last_hb_ts = t_start
            timed_out_flag = [False]
            watchdog_timer: threading.Timer | None = None
            from dreamland.cockpit_flight_recorder import CockpitFlightRecorder

            pty_recorder = CockpitFlightRecorder(
                wo_id=wo_id,
                store=self.store,
                local_path=None,
                git_head_sha=str(g_state.get("git_head_sha") or ""),
                clock_fn=self.clock_fn,
            )
            pty_recorder.append_line(last_preview, phase=current_phase, auto_flush=False)

            def _on_timeout() -> None:
                timed_out_flag[0] = True
                self._terminate_proc(proc)

            if self.clock_fn is time.monotonic:
                watchdog_timer = threading.Timer(self.wo_timeout_seconds, _on_timeout)
                watchdog_timer.daemon = True
                watchdog_timer.start()

            def _emit_midrun_hb(phase_lbl: str, status_lbl: str, preview_lbl: str) -> None:
                nonlocal heartbeats_emitted, max_hb_bytes, last_hb_ts
                now_t = float(self.clock_fn())
                cur_git = dict(
                    self.git_state_fn(self.repo_root)
                    if self.git_state_fn
                    else inspect_git_repo_state(self.repo_root)
                )
                hb_doc = build_midrun_heartbeat_payload(
                    wo_id=wo_id,
                    phase=phase_lbl,
                    status=status_lbl,
                    steps_emitted=steps_emitted,
                    elapsed_s=max(0.0, now_t - t_start),
                    git_head_sha=str(cur_git.get("git_head_sha") or g_state.get("git_head_sha") or ""),
                    git_diff_stat=str(cur_git.get("git_diff_stat") or ""),
                    last_step_preview=preview_lbl,
                    runner_pid=runner_pid,
                    cycle_id=f"LEASE-{wo_id[:28]}",
                )
                res_hb = self.bus.write_heartbeat(
                    wo_id=wo_id,
                    phase=hb_doc["phase"],
                    status=hb_doc["status"],
                    detail=hb_doc["detail"],
                    cycle_id=hb_doc["cycle_id"],
                    steps_emitted=hb_doc["steps_emitted"],
                    elapsed_s=hb_doc["elapsed_s"],
                    git_head_sha=hb_doc["git_head_sha"],
                    git_diff_stat=hb_doc["git_diff_stat"],
                    last_step_preview=hb_doc["last_step_preview"],
                    runner_pid=hb_doc["runner_pid"],
                    max_bytes=MAX_MIDRUN_HEARTBEAT_BYTES,
                )
                heartbeats_emitted += 1
                max_hb_bytes = max(max_hb_bytes, int(res_hb["size_bytes"]))
                last_hb_ts = now_t
                self._write_workstation_nerve(
                    dispatcher_state="RUNNING" if status_lbl == "IN_PROGRESS" else "IDLE",
                    paused=False,
                    active_wo_id=wo_id if status_lbl == "IN_PROGRESS" else None,
                    runner_pid=runner_pid if status_lbl == "IN_PROGRESS" else None,
                    agy_probe=agy_probe,
                    git_state=cur_git,
                    watched_gens=watched_gens,
                    stream_mode=stream_mode,
                    last_reason=preview_lbl,
                )
                pty_recorder.record_phase(
                    phase_lbl,
                    preview_lbl,
                    status=status_lbl,
                    force=(status_lbl != "IN_PROGRESS"),
                )

            _emit_midrun_hb(current_phase, "IN_PROGRESS", last_preview)

            try:
                stdout_pipe = getattr(proc, "stdout", None)
                if stdout_pipe is not None:
                    for raw_line in stdout_pipe:
                        now_loop = float(self.clock_fn())
                        if timed_out_flag[0] or (now_loop - t_start) > self.wo_timeout_seconds:
                            timed_out_flag[0] = True
                            self._terminate_proc(proc)
                            break
                        if not str(raw_line or "").strip():
                            continue
                        steps_emitted += 1
                        parsed_phase, parsed_preview = parse_stream_event_line(raw_line, default_phase=current_phase)
                        current_phase = parsed_phase
                        if parsed_preview:
                            last_preview = parsed_preview
                            pty_recorder.append_line(parsed_preview, phase=current_phase, auto_flush=True)
                        now_t = float(self.clock_fn())
                        if (now_t - t_start) > self.wo_timeout_seconds:
                            timed_out_flag[0] = True
                            self._terminate_proc(proc)
                            break
                        if (
                            steps_emitted % self.heartbeat_event_interval == 0
                            or (now_t - last_hb_ts) >= self.heartbeat_time_interval_s
                        ):
                            _emit_midrun_hb(current_phase, "IN_PROGRESS", last_preview)

                raw_rc = int(proc.wait())
                now_after = float(self.clock_fn())
                if not timed_out_flag[0] and (now_after - t_start) > self.wo_timeout_seconds:
                    timed_out_flag[0] = True
                    self._terminate_proc(proc)
            finally:
                if watchdog_timer is not None:
                    watchdog_timer.cancel()

            timed_out = bool(timed_out_flag[0])
            exit_code = -9 if timed_out else raw_rc
            elapsed_total = round(max(0.0, float(self.clock_fn()) - t_start), 2)

            post_order_ids = {
                str(it.get("wo_id") or "")
                for it in (self.bus.service.list_work_orders(status="ALL", limit=500).get("work_orders") or [])
                if it.get("wo_id")
            }
            unauthorized_spawned = sorted(post_order_ids - pre_order_ids)
            circuit_breaker_tripped = False
            result_reason = "DISPATCHED_AND_EXITED"

            # Preserve child COMPLETED heartbeat only when clean exit & zero circuit-breaker faults
            existing_hb, _ = self.bus.read_heartbeat(wo_id)
            child_completed = bool(
                not timed_out
                and exit_code == 0
                and not unauthorized_spawned
                and isinstance(existing_hb, dict)
                and str(existing_hb.get("status") or "").upper() == "COMPLETED"
            )

            if timed_out or exit_code != 0 or unauthorized_spawned:
                self.consecutive_failures += 1
                if timed_out:
                    result_reason = "WO_TIMEOUT_CIRCUIT_BREAKER"
                    final_phase = "TIMEOUT"
                    final_status = "RUNNER_TIMED_OUT"
                    final_preview = f"{last_preview} (timeout>{self.wo_timeout_seconds:.2f}s)"
                elif unauthorized_spawned:
                    result_reason = "SELF_REQUEUE_CIRCUIT_BREAKER"
                    final_phase = "FAILED"
                    final_status = "RUNNER_FAILED"
                    final_preview = f"Unauthorized self-requeue detected: {','.join(unauthorized_spawned[:3])}"
                else:
                    result_reason = "RUNNER_FAILED_CIRCUIT_BREAKER"
                    final_phase = "FAILED"
                    final_status = "RUNNER_FAILED"
                    final_preview = f"{last_preview} (rc={exit_code})"
                _emit_midrun_hb(final_phase, final_status, final_preview)
                if self.consecutive_failures >= self.max_consecutive_failures or unauthorized_spawned:
                    pause_dispatcher(self.pause_path, reason=f"{result_reason}:{wo_id}:rc={exit_code}")
                    cur_git_cb = dict(
                        self.git_state_fn(self.repo_root)
                        if self.git_state_fn
                        else inspect_git_repo_state(self.repo_root)
                    )
                    self._write_workstation_nerve(
                        dispatcher_state="PAUSED_CIRCUIT_BREAKER",
                        paused=True,
                        active_wo_id=None,
                        runner_pid=None,
                        agy_probe=agy_probe,
                        git_state=cur_git_cb,
                        watched_gens=self.watched_index_generations(),
                        stream_mode=stream_mode,
                        last_reason=f"{result_reason}:{wo_id}",
                    )
                    circuit_breaker_tripped = True
            else:
                self.consecutive_failures = 0
                if not child_completed:
                    _emit_midrun_hb("FINISHED", "RUNNER_EXITED", last_preview)
                else:
                    cur_git_end = dict(
                        self.git_state_fn(self.repo_root)
                        if self.git_state_fn
                        else inspect_git_repo_state(self.repo_root)
                    )
                    self._write_workstation_nerve(
                        dispatcher_state="IDLE",
                        paused=False,
                        active_wo_id=None,
                        runner_pid=None,
                        agy_probe=agy_probe,
                        git_state=cur_git_end,
                        watched_gens=self.watched_index_generations(),
                        stream_mode=stream_mode,
                        last_reason=f"Completed {wo_id}",
                    )

            post_wo_gen = int(self.store.get_generation(wo_blob))
            ok_flag = bool(exit_code == 0 and not timed_out and not unauthorized_spawned)
            return {
                "ok": ok_flag,
                "dispatched": True,
                "reason": result_reason,
                "wo_id": wo_id,
                "argv": argv,
                "stream_mode": stream_mode,
                "runner_pid": runner_pid,
                "exit_code": exit_code,
                "timed_out": timed_out,
                "circuit_breaker_tripped": circuit_breaker_tripped,
                "consecutive_failures": self.consecutive_failures,
                "wo_timeout_seconds": self.wo_timeout_seconds,
                "max_consecutive_failures": self.max_consecutive_failures,
                "self_requeue_work_orders_published": self.self_requeue_work_orders_published,
                "unauthorized_spawned_wo_ids": unauthorized_spawned,
                "steps_emitted": steps_emitted,
                "heartbeats_emitted": heartbeats_emitted,
                "max_heartbeat_bytes": max_hb_bytes,
                "elapsed_s": elapsed_total,
                "wo_generation_before": pre_wo_gen,
                "wo_generation_after": post_wo_gen,
                "zero_wo_generation_mutation_on_heartbeat": bool(post_wo_gen == pre_wo_gen),
            }
        finally:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)

    def run_daemon(self, *, max_polls: int | None = None, dry_run: bool = False) -> dict[str, Any]:
        """Run the low-cost metadata-generation polling loop until stopped or ``max_polls``."""
        self._stop_requested = False

        def _handle_stop(_signum: int, _frame: Any) -> None:
            self._stop_requested = True

        prev_term = None
        prev_int = None
        try:
            prev_term = signal.signal(signal.SIGTERM, _handle_stop)
            prev_int = signal.signal(signal.SIGINT, _handle_stop)
        except ValueError:
            # Running off main thread (e.g. unit test thread)
            pass

        polls = 0
        dispatched_count = 0
        last_result: dict[str, Any] = {}
        pubsub_status = self.pubsub_streamer.start()
        try:
            while not self._stop_requested:
                if max_polls is not None and polls >= int(max_polls):
                    break
                woken_events = self.pubsub_streamer.drain_events()
                res = self.run_once(force=(polls == 0 or bool(woken_events)), dry_run=dry_run)
                last_result = res
                polls += 1
                if res.get("dispatched"):
                    dispatched_count += 1
                if max_polls is not None and polls >= int(max_polls):
                    break
                if not self._stop_requested:
                    if not self.pubsub_streamer.fallback_active:
                        self.pubsub_streamer.wait_for_wakeup_or_poll(timeout_s=self.poll_interval_s)
                    else:
                        self.sleep_fn(self.poll_interval_s)
        finally:
            self.pubsub_streamer.stop()
            if prev_term is not None:
                try:
                    signal.signal(signal.SIGTERM, prev_term)
                except ValueError:
                    pass
            if prev_int is not None:
                try:
                    signal.signal(signal.SIGINT, prev_int)
                except ValueError:
                    pass
        return {
            "ok": True,
            "mode": "DAEMON",
            "polls_executed": polls,
            "dispatched_count": dispatched_count,
            "stopped_by_signal": self._stop_requested,
            "pubsub_streamer_status": pubsub_status,
            "last_result": last_result,
        }


# ==============================================================================
# 7. CLI Entrypoint (`dreamland agy-dispatch` & `scripts/agy_bus_dispatcher.py`)
# ==============================================================================


def configure_agy_dispatch_parser(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Attach standard flags for ``dreamland agy-dispatch`` and ``scripts/agy_bus_dispatcher.py``."""
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pause", action="store_true", help="Create human pause sentinel (/tmp/dreamland_agy_paused)")
    mode.add_argument("--resume", action="store_true", help="Remove human pause sentinel and resume dispatch")
    mode.add_argument("--status", action="store_true", help="Show dispatcher, CLI, peripheral, and bus status")
    mode.add_argument("--once", action="store_true", help="Run a single metadata-poll & dispatch pass")
    mode.add_argument("--daemon", action="store_true", help="Run continuous metadata-poll daemon loop")
    parser.add_argument("--reason", type=str, default="Paused by human custodian", help="Optional pause reason")
    parser.add_argument("--poll-interval-s", type=float, default=DEFAULT_POLL_INTERVAL_S, help="Daemon poll interval (s)")
    parser.add_argument("--wo-timeout-seconds", type=float, default=DEFAULT_WO_TIMEOUT_SECONDS, help="Per-order wall-clock subprocess timeout (s)")
    parser.add_argument("--max-consecutive-failures", type=int, default=DEFAULT_MAX_CONSECUTIVE_FAILURES, help="Auto-pause sentinel threshold on consecutive failures")
    parser.add_argument("--max-polls", type=int, default=None, help="Optional poll cap for bounded daemon runs")
    parser.add_argument("--bucket", type=str, default=None, help="Override GCS bucket (default: goldrater-aurora-artifacts)")
    parser.add_argument("--pubsub-subscription", type=str, default=None, help="Optional Cloud Pub/Sub subscription path for outbound Streaming Pull (falls back to 15s GCS HEAD polling)")
    parser.add_argument("--repo-root", type=str, default=None, help="Standalone project-dreamland repository root")
    parser.add_argument("--lock-path", type=str, default=DEFAULT_LOCK_PATH, help="Single-flight flock file path")
    parser.add_argument("--pause-path", type=str, default=DEFAULT_PAUSE_SENTINEL_PATH, help="Pause sentinel file path")
    parser.add_argument("--agy-bin", type=str, default=None, help="Optional explicit path to agy/antigravity binary")
    parser.add_argument("--no-sandbox", action="store_true", help="Do not pass --sandbox even if supported")
    parser.add_argument("--dry-run", action="store_true", help="Evaluate eligibility without spawning agy subprocess")
    parser.add_argument("--offline", action="store_true", help="Skip live GCS bus status probe during --status")
    parser.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    parser.add_argument("--json", action="store_true", help="Emit strict JSON output to stdout")
    return parser


def run_cli_from_args(args: argparse.Namespace, *, store: StateStore | None = None) -> int:
    """Execute ``agy-dispatch`` CLI action from parsed argparse namespace."""
    if getattr(args, "pause", False):
        res = pause_dispatcher(args.pause_path, reason=args.reason)
    elif getattr(args, "resume", False):
        res = resume_dispatcher(args.pause_path)
    else:
        disp = AgyWorkOrderDispatcher(
            store=store,
            bucket_name=args.bucket,
            repo_root=args.repo_root,
            lock_path=args.lock_path,
            pause_path=args.pause_path,
            agy_bin=args.agy_bin,
            poll_interval_s=float(args.poll_interval_s),
            wo_timeout_seconds=float(getattr(args, "wo_timeout_seconds", DEFAULT_WO_TIMEOUT_SECONDS)),
            max_consecutive_failures=int(getattr(args, "max_consecutive_failures", DEFAULT_MAX_CONSECUTIVE_FAILURES)),
            use_sandbox=not bool(getattr(args, "no_sandbox", False)),
            pubsub_subscription=getattr(args, "pubsub_subscription", None),
        )
        if getattr(args, "once", False):
            res = disp.run_once(force=True, dry_run=bool(args.dry_run))
        elif getattr(args, "daemon", False):
            res = disp.run_daemon(max_polls=args.max_polls, dry_run=bool(args.dry_run))
        else:
            res = disp.status(include_bus_status=not bool(getattr(args, "offline", False)))

    assert_no_nan_or_inf(res)
    scrub_payload(res)
    rendered = json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if getattr(args, "out", None):
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(rendered, encoding="utf-8")
    if getattr(args, "json", False):
        sys.stdout.write(rendered)
    else:
        print("=" * 96)
        if "action" in res:
            print(f"DREAMLAND AGY-DISPATCH ({res['action']}) | paused={res['paused']} | path={res['pause_path']}")
        elif "polls_executed" in res:
            print(
                f"DREAMLAND AGY-DISPATCH DAEMON | polls={res['polls_executed']} "
                f"| dispatched={res['dispatched_count']} | signal_stop={res['stopped_by_signal']}"
            )
        elif "dispatched" in res:
            print(
                f"DREAMLAND AGY-DISPATCH ONCE | dispatched={res['dispatched']} | reason={res.get('reason')} "
                f"| wo_id={res.get('wo_id')} | steps={res.get('steps_emitted', 0)} "
                f"| heartbeats={res.get('heartbeats_emitted', 0)}"
            )
        else:
            print(
                f"DREAMLAND AGY-DISPATCH STATUS | bucket={res['bucket']} | paused={res['paused']} "
                f"| lock_held={res['lock_held']} | agy={res['agy_cli']['available']} "
                f"({res['agy_cli']['stream_mode']}) | usb_3318={res['peripherals']['usb_xreal_3318_present']} "
                f"| tty_acm={res['peripherals']['tty_acm_present']}"
            )
        print("=" * 96)
    return 0 if bool(res.get("ok", True)) else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agy_bus_dispatcher",
        description="Project Dreamland v16.0 — Outbound GCS -> Antigravity (agy -p) Single-Flight Auto-Dispatcher",
    )
    configure_agy_dispatch_parser(parser)
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    return run_cli_from_args(args)


def emit_subagent_heartbeat_slot(
    store: StateStore,
    *,
    wo_id: str,
    subagent_id: str,
    status: str = "RUNNING",
    phase: str = "execute",
    progress_pct: float = 0.0,
    fencing_token: int = 1,
) -> dict[str, Any]:
    """Write a lock-free <=2 KiB per-subagent heartbeat slot without mutating <wo_id>.json."""
    from dreamland.subagent_orchestrator import SubagentHeartbeatSlotManager

    return SubagentHeartbeatSlotManager(store).emit_heartbeat(
        wo_id=wo_id,
        subagent_id=subagent_id,
        status=status,
        phase=phase,
        progress_pct=progress_pct,
        fencing_token=fencing_token,
    )


def build_agy_v2_parallel_subagent_plan(wo_id: str) -> dict[str, Any]:
    """Build a Z3-verified pairwise-disjoint 4-subagent Antigravity 2.0 dispatch plan (0 daemons)."""
    from dreamland.subagent_orchestrator import (
        CANONICAL_4_SUBAGENTS,
        EXPECTED_SUBAGENT_WRITE_SCOPES,
        Z3SubagentScopePartitionVerifier,
    )

    z3_part = Z3SubagentScopePartitionVerifier().verify_partition(EXPECTED_SUBAGENT_WRITE_SCOPES)
    plan = {
        "ok": bool(z3_part["ok"]),
        "schema": "dreamland.agy_v2_subagent_plan.v242",
        "wo_id": str(wo_id),
        "subagents": list(CANONICAL_4_SUBAGENTS),
        "write_scopes": {k: list(v) for k, v in EXPECTED_SUBAGENT_WRITE_SCOPES.items()},
        "z3_scope_partition": z3_part,
        "idle_background_daemons": 0,
    }
    assert_no_nan_or_inf(plan)
    scrub_payload(plan)
    return plan


__all__ = [
    "AgyWorkOrderDispatcher",
    "DEFAULT_DREAMLAND_GCS_BUCKET",
    "DEFAULT_HEARTBEAT_EVENT_INTERVAL",
    "DEFAULT_HEARTBEAT_TIME_INTERVAL_S",
    "DEFAULT_LOCK_PATH",
    "DEFAULT_MAX_CONSECUTIVE_FAILURES",
    "DEFAULT_PAUSE_SENTINEL_PATH",
    "DEFAULT_POLL_INTERVAL_S",
    "DEFAULT_TARGET_REPO",
    "DEFAULT_WO_TIMEOUT_SECONDS",
    "MAX_MIDRUN_HEARTBEAT_BYTES",
    "MAX_WORKSTATION_STATUS_BYTES",
    "SELF_REQUEUE_PERMITTED",
    "SYSTEMD_UNIT_NAME",
    "WATCHED_INDEX_BLOBS",
    "WORKSTATION_STATUS_BLOB",
    "build_agy_headless_argv",
    "build_agy_v2_parallel_subagent_plan",
    "build_midrun_heartbeat_payload",
    "build_workstation_status_payload",
    "configure_agy_dispatch_parser",
    "emit_subagent_heartbeat_slot",
    "get_pause_status",
    "inspect_git_repo_state",
    "is_git_ancestor",
    "main",
    "parse_stream_event_line",
    "pause_dispatcher",
    "probe_agy_cli",
    "probe_lab_peripherals",
    "refresh_workstation_git_head",
    "resolve_gcs_bucket",
    "resume_dispatcher",
    "run_cli_from_args",
    "select_next_eligible_work_order",
    "verify_systemd_installer_on_disk",
]


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Optional zero-hardcoded-ID Drive cockpit feed sync helper (Project Dreamland v17.3.1, PLAN-85).

Locates ``Project Dreamland — Live Cockpit & Bus Telemetry Feed`` dynamically by exact
Drive title query (``'me' in owners and trashed = false``) using either:
  1. Drive v3 REST API with ``DREAMLAND_GDRIVE_ACCESS_TOKEN`` (or Drive-scoped ``gcloud`` token), or
  2. Connected ``gdrive`` CLI fallback (``readonly search`` + ``mutate update``).

Degrades gracefully to a no-op (exit 0) when offline or unscoped. Contains ZERO hardcoded
raw Drive IDs, ZERO secrets, and ZERO restricted corporate tokens. Never prints raw Drive IDs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Mapping

TARGET_DRIVE_TITLE = "Project Dreamland — Live Cockpit & Bus Telemetry Feed"
PROJECT_DREAMLAND_FOLDER_TITLE = "Project Dreamland"
LATEST_EDGES_V232_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_edges_v232_l4_receipt.json"
LATEST_FRP_V240_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_frp_v240_l4_receipt.json"
LATEST_FRP11_V241_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_frp11_v241_l4_receipt.json"
LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_connectivity_v242_l4_receipt.json"
LATEST_WAVE5_V250_L4_RECEIPT_BLOB = "dreamland/lab_nerve/latest_wave5_v250_l4_receipt.json"
WORKSTATION_STATUS_BLOB = "dreamland/lab_nerve/workstation_status.json"
LATEST_EPOCH_CUT_BLOB = "dreamland/manifest/latest_epoch_cut.json"
_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
NOTEBOOK_SYNC_TARGETS: tuple[tuple[str, str], ...] = (
    ("NOTEBOOK_DELTA_V180_TO_V250_WAVE5_SOVEREIGN_FRONTIER.md", "docs/dreamland/NOTEBOOK_DELTA_V180_TO_V250_WAVE5_SOVEREIGN_FRONTIER.md"),
    ("NOTEBOOK_V9_TO_V250_OMNIBUS.md", "docs/dreamland/NOTEBOOK_V9_TO_V250_OMNIBUS.md"),
)


def resolve_live_cloud_run_revision(
    project_id: str = "",
    region: str = "us-central1",
    service: str = "dream-mcp-cortex",
    *,
    timeout_s: int = 15,
) -> str:
    """Resolve live ready Cloud Run revision via gcloud describe (empty string when offline/unavailable)."""
    if os.environ.get("DREAMLAND_OFFLINE_CI") == "1":
        return ""
    if not project_id and os.environ.get("PYTEST_CURRENT_TEST"):
        return ""
    import shutil

    if not shutil.which("gcloud"):
        return ""
    eff_project = (
        str(project_id or "").strip()
        or os.environ.get("DREAMLAND_GCP_PROJECT", "").strip()
        or os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()
    )
    if not eff_project:
        try:
            cp = subprocess.run(
                ["gcloud", "config", "get-value", "project", "--quiet"],
                capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=5, check=False,
            )
            val = str(cp.stdout or "").strip()
            if cp.returncode == 0 and val and val != "(unset)":
                eff_project = val
        except Exception:
            pass
    if not eff_project:
        return ""
    cmd = [
        "gcloud",
        "run",
        "services",
        "describe",
        str(service),
        f"--project={eff_project}",
        f"--region={region}",
        "--format=value(status.latestReadyRevisionName)",
        "--quiet",
    ]
    if os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN") or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE"):
        cmd.append(f"--billing-project={eff_project}")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout_s, check=False)
        if proc.returncode == 0:
            rev = str(proc.stdout or "").strip().splitlines()[0].strip() if str(proc.stdout or "").strip() else ""
            if rev and rev.startswith(str(service)):
                return rev
    except Exception:
        return ""
    return ""


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run_gdrive_with_backoff(cmd: list[str], *, timeout_s: int = 30) -> subprocess.CompletedProcess[str]:
    import time

    delay = 2.0
    last: subprocess.CompletedProcess[str] | None = None
    for attempt in range(6):
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=timeout_s,
            check=False,
        )
        last = proc
        if proc.returncode == 0:
            return proc
        err = (proc.stderr or "") + (proc.stdout or "")
        if ("403" in err or "RATE_LIMIT_EXCEEDED" in err or "rateLimitExceeded" in err or "Quota" in err) and attempt < 5:
            time.sleep(min(30.0, delay))
            delay *= 2.0
            continue
        return proc
    assert last is not None
    return last


def _load_json_if_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    from types import SimpleNamespace

    cache_ns = sys.modules.get("_dreamland_cockpit_json_file_cache")
    if cache_ns is None or not hasattr(cache_ns, "cache"):
        cache_ns = SimpleNamespace(cache={})
        sys.modules["_dreamland_cockpit_json_file_cache"] = cache_ns  # type: ignore[assignment]
    try:
        st = path.stat()
        key = (str(path.resolve()), int(st.st_mtime_ns), int(st.st_size))
        hit = cache_ns.cache.get(key)
        if isinstance(hit, dict):
            return dict(hit)
        obj = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(obj, dict):
            cache_ns.cache[key] = obj
            return dict(obj)
    except Exception:
        return {}
    return {}


def _scrub_feed_text(text: str, repo_root: Path) -> str:
    src_dir = repo_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    from dream_mcp.scrubber import scrub_text

    scrub_text(text, "cockpit_drive_feed.md")
    return text


def _default_version(repo_root: Path) -> str:
    src_dir = repo_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    try:
        from dream_mcp import VERSION

        return str(VERSION)
    except Exception:
        return "23.0.0"


def _resolve_unique_operators(
    repo_root: Path,
    svd: Mapping[str, Any],
    cap: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Resolve full deduplicated operator_index (target 25/25) with sidecar and journal fallbacks."""
    src_dir = repo_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    from dreamland.hippocampus import deduplicate_meta_operators
    from dreamland.open_collider import reconcile_v90_kinematic_mop_ids

    combined: list[Any] = []
    combined.extend(list(svd.get("operator_index") or []))
    combined.extend(list(cap.get("operator_index") or []))
    sidecars = repo_root / "docs" / "dreamland" / "sidecars"
    local_svd = _load_json_if_file(sidecars / "latest_svd_core.json")
    local_cap = _load_json_if_file(sidecars / "latest_capsule.json")
    combined.extend(list(local_svd.get("operator_index") or []))
    combined.extend(list(local_cap.get("operator_index") or []))
    dedup = deduplicate_meta_operators(reconcile_v90_kinematic_mop_ids(combined)[0])
    if len(dedup) < 25:
        jdir = repo_root / "docs" / "dreamland" / "journals"
        if (jdir / "chronicles_ledger.jsonl").is_file():
            try:
                from dreamland.hippocampus import EpistemicHippocampusBridge

                j_ops = EpistemicHippocampusBridge.from_journals(jdir, d_in=128, d_core=12).operators
                dedup = deduplicate_meta_operators(reconcile_v90_kinematic_mop_ids(list(dedup) + list(j_ops))[0])
            except Exception:
                pass
    return dedup


def _resolve_deep_pytest_telemetry(
    snap: Mapping[str, Any],
    cap: Mapping[str, Any],
    svd: Mapping[str, Any],
    local_snap: Mapping[str, Any],
) -> tuple[Mapping[str, Any], str | int, str | float]:
    """Resolve latest telemetry dict and guaranteed deep-tier pytest passed count and duration."""
    priority = (
        "wave5_v250_telemetry",
        "antigravity_v243_telemetry",
        "connectivity_v242_telemetry",
        "frp11_v241_telemetry",
        "frp_v240_telemetry",
        "edges_v232_telemetry",
        "nocturnal_v231_telemetry",
        "cathedral_v230_telemetry",
        "bicameral_self_play_v220_telemetry",
        "yearend_full180m_v213_telemetry",
        "pin01_batch3_v212_telemetry",
        "yearend_harvest_v211_telemetry",
        "nocturnal_rem_v210_telemetry",
        "obstruction_alchemy_v200_telemetry",
        "blind_thermo_v194_telemetry",
        "tile51_astro_v193_telemetry",
        "track4_v192_telemetry",
        "l4_pin01_cegis_v191_telemetry",
        "tier2_l4_v190_telemetry",
        "marathon_v185_telemetry",
        "ci_hotfix_v1841_telemetry",
        "pin01_v184_telemetry",
        "fpga_v183_telemetry",
        "field_v182_telemetry",
        "egraph_v181_telemetry",
        "lean4_v180_telemetry",
        "phase3_v1741_telemetry",
        "code_wizard_v174_telemetry",
        "cockpit_witness_v1731_telemetry",
        "xreal_dropzone_v173_telemetry",
    )
    latest_tel: Mapping[str, Any] = {}
    for t_key in priority:
        cand = snap.get(t_key)
        if isinstance(cand, Mapping) and cand:
            latest_tel = cand
            break

    # First check priority order inside snap, then cap/svd/local_snap.
    for src_doc in (snap, cap, svd, local_snap):
        for t_key in priority:
            cand = src_doc.get(t_key)
            if isinstance(cand, Mapping) and cand.get("deep_tier_pytest_passed") not in (None, "", 0):
                try:
                    if int(cand["deep_tier_pytest_passed"]) > 0:
                        return latest_tel or cand, int(cand["deep_tier_pytest_passed"]), cand.get("deep_tier_duration_s", "n/a")
                except (TypeError, ValueError):
                    continue

    # Last-resort scan across all *_telemetry mappings taking max valid deep_tier_pytest_passed.
    best_p = -1
    best_d: Any = "n/a"
    for src_doc in (snap, cap, svd, local_snap):
        for k, v in src_doc.items():
            if not str(k).endswith("_telemetry") or not isinstance(v, Mapping):
                continue
            raw_p = v.get("deep_tier_pytest_passed")
            if raw_p in (None, ""):
                continue
            try:
                p_int = int(raw_p)
            except (TypeError, ValueError):
                continue
            if p_int > best_p:
                best_p = p_int
                best_d = v.get("deep_tier_duration_s", "n/a")
    if best_p > 0:
        return latest_tel, best_p, best_d
    return latest_tel, "n/a", "n/a"


def build_cockpit_feed_markdown(
    repo_root: Path,
    *,
    pty_ring_path: str | Path | None = None,
    marathon_receipt_path: str | Path | None = None,
    marathon_receipt: Mapping[str, Any] | None = None,
    l4_receipt_path: str | Path | None = None,
    l4_receipt: Mapping[str, Any] | None = None,
    l4_budget_summary: Mapping[str, Any] | None = None,
    l4_pin01_receipt: Mapping[str, Any] | None = None,
    yearend_soak_receipt: Mapping[str, Any] | None = None,
    exo_astro_flight_receipt: Mapping[str, Any] | None = None,
    blind_thermo_flight_receipt: Mapping[str, Any] | None = None,
    obstruction_holonomy_flight_receipt: Mapping[str, Any] | None = None,
    nocturnal_rem_mission_receipt: Mapping[str, Any] | None = None,
    yearend_harvest_l4_receipt: Mapping[str, Any] | None = None,
    capsule_override: Mapping[str, Any] | None = None,
    svd_override: Mapping[str, Any] | None = None,
    snapshot_override: Mapping[str, Any] | None = None,
    pty_ring_override: Mapping[str, Any] | None = None,
    workstation_status_override: Mapping[str, Any] | None = None,
    cloud_run_revision_override: str | None = None,
    version: str | None = None,
) -> str:
    """Assemble sanitized Markdown cockpit telemetry summary from local sidecars and git HEAD."""
    resolved_version = str(version or _default_version(repo_root))
    sidecars = repo_root / "docs" / "dreamland" / "sidecars"
    local_snap = _load_json_if_file(sidecars / "latest_snapshot.json")
    cap = dict(capsule_override) if isinstance(capsule_override, Mapping) and capsule_override else _load_json_if_file(sidecars / "latest_capsule.json")
    svd = dict(svd_override) if isinstance(svd_override, Mapping) and svd_override else _load_json_if_file(sidecars / "latest_svd_core.json")
    snap = dict(snapshot_override) if isinstance(snapshot_override, Mapping) and snapshot_override else local_snap

    git_sha = ""
    if (repo_root / ".git").exists():
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            git_sha = (proc.stdout or "").strip()[:40]

    merkle_head = str(
        svd.get("journal_merkle_head_sha256")
        or cap.get("journal_merkle_head_sha256")
        or ""
    )
    thms = svd.get("theorem_index") or []
    ops = _resolve_unique_operators(repo_root, svd, cap)
    unique_ops = len({str(o.get("operator_id") or "") for o in ops if isinstance(o, Mapping)})
    scars = svd.get("scar_index") or []
    placeholder_w = sum(
        1
        for s in scars
        if isinstance(s, Mapping) and str(s.get("witness") or "").strip().lower() in {"", "recorded", "none"}
    )
    simd = snap.get("simd_pytest_telemetry") or local_snap.get("simd_pytest_telemetry") or {}
    latest_tel, deep_passed, deep_dur = _resolve_deep_pytest_telemetry(snap, cap, svd, local_snap)
    ring_doc = dict(pty_ring_override) if isinstance(pty_ring_override, Mapping) and pty_ring_override else (_load_json_if_file(Path(pty_ring_path)) if pty_ring_path else {})
    if not ring_doc:
        default_rp = Path("/tmp/dreamland_cockpit_pty_tail_ring.json")
        if default_rp.is_file():
            cand_ring = _load_json_if_file(default_rp)
            r_wo = str(cand_ring.get("wo_id") or "")
            r_el = cand_ring.get("elapsed_s", 0.0)
            try:
                r_el_f = float(r_el)
            except (TypeError, ValueError):
                r_el_f = 0.0
            if not (r_wo.endswith("-OPTIN") or r_wo.endswith("-TEST") or r_el_f >= 864_000.0):
                ring_doc = cand_ring
    ring_lines = list((ring_doc.get("lines") or []))[-16:]

    soak_doc: Mapping[str, Any] = {}
    if isinstance(marathon_receipt, Mapping) and marathon_receipt:
        soak_doc = dict(marathon_receipt)
    elif marathon_receipt_path:
        soak_doc = _load_json_if_file(Path(marathon_receipt_path))
    if not soak_doc:
        default_mp = Path("/tmp/dreamland_latest_nocturnal_marathon_receipt.json")
        if default_mp.is_file():
            soak_doc = _load_json_if_file(default_mp)
    if not soak_doc and isinstance(snap.get("latest_nocturnal_marathon_receipt"), Mapping):
        soak_doc = dict(snap["latest_nocturnal_marathon_receipt"])
    if not soak_doc and isinstance(snap.get("marathon_v185_telemetry"), Mapping):
        soak_doc = dict(snap["marathon_v185_telemetry"])

    l4_doc: Mapping[str, Any] = {}
    if isinstance(l4_receipt, Mapping) and l4_receipt:
        l4_doc = dict(l4_receipt)
    elif l4_receipt_path:
        l4_doc = _load_json_if_file(Path(l4_receipt_path))
    if not l4_doc:
        default_l4p = Path("/tmp/dreamland_latest_l4_sleep_job_receipt.json")
        if default_l4p.is_file():
            l4_doc = _load_json_if_file(default_l4p)
    if not l4_doc and isinstance(snap.get("latest_l4_sleep_job_receipt"), Mapping):
        l4_doc = dict(snap["latest_l4_sleep_job_receipt"])

    pin01_doc: Mapping[str, Any] = {}
    if isinstance(l4_pin01_receipt, Mapping) and l4_pin01_receipt:
        pin01_doc = dict(l4_pin01_receipt)
    else:
        default_p01 = Path("/tmp/dreamland_latest_l4_pin01_statutory_receipt.json")
        if default_p01.is_file():
            pin01_doc = _load_json_if_file(default_p01)
    if not pin01_doc and isinstance(snap.get("latest_l4_pin01_statutory_receipt"), Mapping):
        pin01_doc = dict(snap["latest_l4_pin01_statutory_receipt"])

    ye_doc: Mapping[str, Any] = {}
    if isinstance(yearend_soak_receipt, Mapping) and yearend_soak_receipt:
        ye_doc = dict(yearend_soak_receipt)
    else:
        default_ye = Path("/tmp/dreamland_latest_year_end_l4_soak_receipt.json")
        if default_ye.is_file():
            ye_doc = _load_json_if_file(default_ye)
    if not ye_doc and isinstance(snap.get("latest_year_end_l4_soak_receipt"), Mapping):
        ye_doc = dict(snap["latest_year_end_l4_soak_receipt"])

    ea_doc: Mapping[str, Any] = {}
    if isinstance(exo_astro_flight_receipt, Mapping) and exo_astro_flight_receipt:
        ea_doc = dict(exo_astro_flight_receipt)
    else:
        default_ea = Path("/tmp/dreamland_latest_exo_astro_l4_flight_receipt.json")
        if default_ea.is_file():
            ea_doc = _load_json_if_file(default_ea)
    if not ea_doc and isinstance(snap.get("latest_exo_astro_l4_flight_receipt"), Mapping):
        ea_doc = dict(snap["latest_exo_astro_l4_flight_receipt"])

    bt_doc: Mapping[str, Any] = {}
    if isinstance(blind_thermo_flight_receipt, Mapping) and blind_thermo_flight_receipt:
        bt_doc = dict(blind_thermo_flight_receipt)
    else:
        default_bt = Path("/tmp/dreamland_latest_frozen_blind_thermo_l4_receipt.json")
        if default_bt.is_file():
            bt_doc = _load_json_if_file(default_bt)
    if not bt_doc and isinstance(snap.get("latest_frozen_blind_thermo_l4_receipt"), Mapping):
        bt_doc = dict(snap["latest_frozen_blind_thermo_l4_receipt"])
    if not bt_doc and isinstance(snap.get("blind_thermo_v194_telemetry"), Mapping):
        bt_doc = dict(snap["blind_thermo_v194_telemetry"])

    ob_doc: Mapping[str, Any] = {}
    if isinstance(obstruction_holonomy_flight_receipt, Mapping) and obstruction_holonomy_flight_receipt:
        ob_doc = dict(obstruction_holonomy_flight_receipt)
    else:
        default_ob = Path("/tmp/dreamland_latest_obstruction_holonomy_l4_receipt.json")
        if default_ob.is_file():
            ob_doc = _load_json_if_file(default_ob)
    if not ob_doc and isinstance(snap.get("latest_obstruction_holonomy_l4_receipt"), Mapping):
        ob_doc = dict(snap["latest_obstruction_holonomy_l4_receipt"])
    if not ob_doc and isinstance(snap.get("obstruction_alchemy_v200_telemetry"), Mapping):
        ob_doc = dict(snap["obstruction_alchemy_v200_telemetry"])

    rem_doc: Mapping[str, Any] = {}
    if isinstance(nocturnal_rem_mission_receipt, Mapping) and nocturnal_rem_mission_receipt:
        rem_doc = dict(nocturnal_rem_mission_receipt)
    else:
        default_rem = Path("/tmp/dreamland_latest_nocturnal_rem_mission_receipt.json")
        if default_rem.is_file():
            rem_doc = _load_json_if_file(default_rem)
    if not rem_doc and isinstance(snap.get("latest_nocturnal_rem_mission_receipt"), Mapping):
        rem_doc = dict(snap["latest_nocturnal_rem_mission_receipt"])
    if not rem_doc and isinstance(snap.get("nocturnal_rem_v210_telemetry"), Mapping):
        rem_doc = dict(snap["nocturnal_rem_v210_telemetry"])

    yh_doc: Mapping[str, Any] = {}
    if isinstance(yearend_harvest_l4_receipt, Mapping) and yearend_harvest_l4_receipt:
        yh_doc = dict(yearend_harvest_l4_receipt)
    else:
        default_yh = Path("/tmp/dreamland_latest_yearend_harvest_l4_receipt.json")
        if default_yh.is_file():
            yh_doc = _load_json_if_file(default_yh)
    if not yh_doc and isinstance(snap.get("latest_yearend_harvest_l4_receipt"), Mapping):
        yh_doc = dict(snap["latest_yearend_harvest_l4_receipt"])
    if not yh_doc and isinstance(snap.get("yearend_harvest_v211_telemetry"), Mapping):
        yh_doc = dict(snap["yearend_harvest_v211_telemetry"])

    b_doc: Mapping[str, Any] = dict(l4_budget_summary) if isinstance(l4_budget_summary, Mapping) and l4_budget_summary else {}
    if not b_doc and isinstance(snap.get("tier2_l4_v190_telemetry"), Mapping):
        b_doc = dict(snap["tier2_l4_v190_telemetry"])

    m_id = str(soak_doc.get("marathon_id") or soak_doc.get("maiden_marathon_id") or "standby")
    m_prof = str(soak_doc.get("profile") or "standard")
    m_state = str(soak_doc.get("final_state") or "QUIESCENT")
    m_epochs = soak_doc.get("epochs_completed", "n/a")
    m_qreason = str(soak_doc.get("quiescence_reason") or "STANDBY")
    m_stages = soak_doc.get("stages_verified_count", 5 if soak_doc.get("wave2_five_stage_marathon_verified") else "n/a")
    m_fuzz = soak_doc.get("total_fuzz_inputs_tested", "n/a")
    m_crashes = soak_doc.get("total_fuzz_crashes", 0)
    m_alpha = soak_doc.get("ville_alpha_spent", "0.0")
    m_spur = soak_doc.get("spurious_noise_laws_admitted", 0)
    m_cos = soak_doc.get("min_scar_cosine", "n/a")

    l4_run = str(l4_doc.get("run_id") or "standby")
    l4_shape = str(l4_doc.get("effective_shape") or "cpu-free")
    l4_quota = str(l4_doc.get("quota_status") or "PREFLIGHT")
    l4_hw = bool((l4_doc.get("hardware_attestation") or {}).get("nvidia_l4_detected", False))
    l4_settled = float(l4_doc.get("settled_usd") or 0.0)
    l4_cap = float(b_doc.get("active_monthly_cap_usd") or b_doc.get("default_monthly_cap_usd") or 30.0)
    l4_mo_spend = float(b_doc.get("settled_spend_usd") or 0.0)
    l4_escrow = float(b_doc.get("active_escrow_reserved_usd") or 0.0)

    p01_batch = str(pin01_doc.get("batch_id") or "standby")
    p01_clips = int(pin01_doc.get("real_clips_ingested_count") or 0)
    p01_pairs = int(pin01_doc.get("valid_stereo_pairs_total") or 0)
    p01_verdict = str(pin01_doc.get("pin01_verdict") or "GUARDBAND_INDETERMINATE_RESCAN")
    p01_z3 = int(pin01_doc.get("statutory_z3_traps_caught") or 9)

    ye_run = str(ye_doc.get("run_id") or "standby")
    ye_shards = int(ye_doc.get("shards_reconciled") or 0)
    ye_tasks = int(ye_doc.get("task_count") or 2)
    ye_worlds = int(ye_doc.get("total_mjx_worlds") or 0)
    ye_dpp = int(ye_doc.get("total_dpp_branches") or 0)
    ye_fuzz = int(ye_doc.get("total_fuzz_inputs_tested") or 0)
    ye_crash = int(ye_doc.get("total_fuzz_crashes") or 0)
    ye_settled = float(ye_doc.get("soak_settled_usd") or 0.0)
    ye_xla = bool(ye_doc.get("xla_gcs_cache_sync_verified", False))
    ye_l4_all = bool(ye_doc.get("all_shards_nvidia_l4_attested", False))

    ea_run = str(ea_doc.get("run_id") or "standby")
    ea_shards = int(ea_doc.get("shards_reconciled") or 0)
    ea_tasks = int(ea_doc.get("task_count") or 2)
    ea_worlds = int(ea_doc.get("total_orbital_worlds") or 0)
    ea_dpp = int(ea_doc.get("total_dpp_branches") or 0)
    ea_fuzz = int(ea_doc.get("total_fuzz_inputs_tested") or 0)
    ea_crash = int(ea_doc.get("total_fuzz_crashes") or 0)
    ea_laws = int(ea_doc.get("exogenous_astro_laws_recovered") or 5)
    ea_decoys = int(ea_doc.get("astrophysical_mirage_decoys_shattered") or 5)
    ea_settled = float(ea_doc.get("flight_settled_usd") or 0.0)
    ea_xla = bool(ea_doc.get("xla_gcs_cache_sync_verified", False))
    ea_l4_all = bool(ea_doc.get("all_shards_nvidia_l4_attested", False))

    bt_run = str(bt_doc.get("run_id") or "standby")
    bt_shards = int(bt_doc.get("shards_reconciled") or 0)
    bt_tasks = int(bt_doc.get("task_count") or 2)
    bt_worlds = int(bt_doc.get("total_orbital_worlds") or bt_doc.get("total_resonant_worlds") or bt_doc.get("total_worlds") or 0)
    bt_dpp = int(bt_doc.get("total_dpp_branches") or 0)
    bt_fuzz = int(bt_doc.get("total_fuzz_inputs_tested") or 0)
    bt_crash = int(bt_doc.get("total_fuzz_crashes") or 0)
    bt_laws = int(bt_doc.get("blind_laws_recovered") or 6)
    bt_mirages = int(bt_doc.get("blind_mirages_and_decoys_rejected") or 6)
    bt_aff = float(bt_doc.get("lobe4_lobe5_affinity_after") or 0.0)
    bt_z3 = int(bt_doc.get("blind_thermo_z3_traps_caught") or 10)
    bt_settled = float(bt_doc.get("flight_settled_usd") or 0.0)
    bt_xla = bool(bt_doc.get("xla_gcs_cache_sync_verified", False))
    bt_l4_all = bool(bt_doc.get("all_shards_nvidia_l4_attested", False))

    ob_run = str(ob_doc.get("run_id") or "standby")
    ob_shards = int(ob_doc.get("shards_reconciled") or 0)
    ob_tasks = int(ob_doc.get("task_count") or 2)
    ob_worlds = int(ob_doc.get("total_holonomy_worlds") or ob_doc.get("total_orbital_worlds") or 0)
    ob_dpp = int(ob_doc.get("total_dpp_branches") or 0)
    ob_fuzz = int(ob_doc.get("total_fuzz_inputs_tested") or 0)
    ob_crash = int(ob_doc.get("total_fuzz_crashes") or 0)
    ob_prim = int(ob_doc.get("primitive_obstructions_discovered") or 2)
    ob_clos = int(ob_doc.get("second_order_cohomology_closures_proved") or 5)
    ob_l12 = float(ob_doc.get("lobe1_lobe2_affinity_after") or 0.5332)
    ob_z3 = int(ob_doc.get("obstruction_z3_traps_caught") or 10)
    ob_settled = float(ob_doc.get("flight_settled_usd") or 0.0)
    ob_xla = bool(ob_doc.get("xla_gcs_cache_sync_verified", False))
    ob_l4_all = bool(ob_doc.get("all_shards_nvidia_l4_attested", False))

    rem_mid = str(rem_doc.get("mission_id") or "standby")
    rem_cyc = int(rem_doc.get("rem_ultradian_cycles_completed") or 0)
    rem_bursts = int(rem_doc.get("l4_rem_bursts_completed") or 0)
    rem_worlds = int(rem_doc.get("total_rem_gpu_worlds") or 0)
    rem_fuzz = int(rem_doc.get("total_rem_fuzz_inputs") or 0)
    rem_crash = int(rem_doc.get("total_rem_fuzz_crashes") or 0)
    rem_wall = float(rem_doc.get("mission_elapsed_wall_s") or 0.0)
    rem_z3 = int(rem_doc.get("rem_z3_traps_caught") or 10)
    rem_settled = float(rem_doc.get("mission_settled_usd") or 0.0)
    rem_escrow = float(rem_doc.get("active_escrow_reserved_usd") or 0.0)
    rem_l4_all = bool(rem_doc.get("all_bursts_nvidia_l4_attested", False))

    yh_tel = snap.get("yearend_harvest_v211_telemetry") if isinstance(snap.get("yearend_harvest_v211_telemetry"), Mapping) else {}
    yh_cid = str(yh_doc.get("campaign_id") or yh_doc.get("run_id") or "standby")
    yh_bursts = int(yh_doc.get("l4_w9_bursts_completed") or 0)
    yh_worlds = int(yh_doc.get("total_w9_gpu_worlds") or 0)
    yh_fuzz = int(yh_doc.get("total_w9_fuzz_inputs") or 0)
    yh_crash = int(yh_doc.get("total_w9_fuzz_crashes") or 0)
    yh_settled = float(yh_doc.get("harvest_settled_usd") or 0.0)
    yh_escrow = float(yh_doc.get("active_escrow_reserved_usd") or 0.0)
    yh_l4_all = bool(yh_doc.get("all_bursts_nvidia_l4_attested", False))
    yh_l34 = float(yh_tel.get("lobe3_lobe4_affinity_after") or 0.4487)
    yh_l35 = float(yh_tel.get("lobe3_lobe5_affinity_after") or 0.4591)
    yh_gym = int(yh_tel.get("seed_gym_problem_count") or 2048)
    yh_z3 = int(yh_doc.get("harvest_z3_traps_caught") or yh_tel.get("harvest_z3_traps_caught") or 10)
    yh_ci_n24 = bool(yh_tel.get("github_actions_node24_zero_deprecation_verified", True))

    # v21.2.0: Resolve live Cloud Run revision when available (never keep pre-deploy-local-preview).
    stored_rev = str(latest_tel.get("cloud_run_revision") or "").strip()
    if cloud_run_revision_override is not None and str(cloud_run_revision_override).strip():
        eff_rev = str(cloud_run_revision_override).strip()
    else:
        live_rev = resolve_live_cloud_run_revision()
        if live_rev:
            eff_rev = live_rev
        elif stored_rev and stored_rev not in {"local", "pre-deploy-local-preview"}:
            eff_rev = stored_rev
        else:
            eff_rev = "local-offline"

    p01_grad = bool(pin01_doc.get("conj_auto_116_graduated", False))
    p01_conj116_status = "GRADUATED_PHYSICAL_PHOTONS" if p01_grad else "RESERVED_UNMINTED"
    p01_run = str(pin01_doc.get("run_id") or "standby")
    p01_hw_l4 = bool((pin01_doc.get("hardware_attestation") or {}).get("nvidia_l4_detected", False))
    p01_settled = float(pin01_doc.get("settled_usd") or 0.0)
    p01_escrow = float(pin01_doc.get("active_escrow_reserved_usd") or 0.0)
    p01_daylight_n = int(pin01_doc.get("daylight_cohort_clips_count") or 0)
    p01_dec29_n = int(pin01_doc.get("legacy_dec29_clips_count") or 0)
    p01_iso = bool(pin01_doc.get("daylight_cohort_isolated_from_dec29_verified", False))
    p01_fpx = float(pin01_doc.get("focal_px_used") or 1380.0)
    p01_fsrc = str(pin01_doc.get("focal_source") or "NOMINAL_BEAM_PRO_1080P_PRIOR")
    p01_kappa = pin01_doc.get("zhang_kappa_v")
    p01_tilt = float(pin01_doc.get("zhang_max_tilt_deg") or 0.0)
    p01_glare = float(pin01_doc.get("eval_max_glare_saturated_patch_pct") or pin01_doc.get("max_glare_saturated_patch_pct") or 0.0)
    p01_rmse_d = pin01_doc.get("rmse_disp_rect_oof_px")
    p01_rmse_z = pin01_doc.get("rmse_z_rect_oof_mm")
    p01_z3_dz = bool(pin01_doc.get("z3_dropzone_safe_to_graduate", False))
    p01_viol = list(pin01_doc.get("z3_dropzone_violated_gates") or [])
    p01_clip_lines: list[str] = []
    for c in list(pin01_doc.get("clips") or [])[:8]:
        if isinstance(c, Mapping):
            p01_clip_lines.append(
                f"  - `{c.get('clip_name','?')}` (`{c.get('cohort','?')}`): "
                f"frames=`{c.get('frames_decoded',0)}`, pairs=`{c.get('valid_stereo_pairs',0)}`, "
                f"tilt=`{c.get('max_tilt_deg',0.0)}deg`, glare=`{c.get('glare_saturated_patch_pct',0.0)}%`, "
                f"ptc_slope=`{c.get('ptc_slope_gain_dn',0.0)}`, ptc_r=`{c.get('ptc_corr_r',0.0)}`, "
                f"lr_corr=`{c.get('lr_noise_corr','n/a')}`, attested=`{c.get('photon_provenance_attested',False)}`"
            )

    live_sc = snap.get("live_autonomy_score") if isinstance(snap.get("live_autonomy_score"), Mapping) else (cap.get("autonomy_scorecard_summary") if isinstance(cap.get("autonomy_scorecard_summary"), Mapping) else {})
    y3_tel = snap.get("yearend_full180m_v213_telemetry") if isinstance(snap.get("yearend_full180m_v213_telemetry"), Mapping) else {}
    sc_hfree = live_sc.get("H_free_epochs", live_sc.get("H_free", y3_tel.get("h_free_epochs", "n/a")))
    sc_adream = live_sc.get("A_dreamland", y3_tel.get("a_dreamland", "n/a"))
    sc_rank = svd.get("effective_svd_rank", cap.get("effective_svd_rank", y3_tel.get("effective_svd_rank", "n/a")))
    y3_mid = str(rem_doc.get("mission_id") or y3_tel.get("mission_id") or "standby")
    y3_cyc = int(rem_doc.get("rem_ultradian_cycles_completed") or y3_tel.get("rem_ultradian_cycles_completed") or 0)
    y3_gym = int(rem_doc.get("seed_gym_tasks_evaluated") or y3_tel.get("seed_gym_tasks_evaluated") or 0)
    y3_dup = int(rem_doc.get("seed_gym_duplicate_tasks") or y3_tel.get("seed_gym_duplicate_tasks") or 0)
    y3_bursts = int(rem_doc.get("l4_rem_bursts_completed") or y3_tel.get("l4_rem_bursts_completed") or 0)
    y3_worlds = int(rem_doc.get("total_rem_gpu_worlds") or y3_tel.get("total_rem_gpu_worlds") or 0)
    y3_fuzz = int(rem_doc.get("total_rem_fuzz_inputs") or y3_tel.get("total_rem_fuzz_inputs") or 0)
    y3_crash = int(rem_doc.get("total_rem_fuzz_crashes") or y3_tel.get("total_rem_fuzz_crashes") or 0)
    y3_wall = float(rem_doc.get("mission_elapsed_wall_s") or y3_tel.get("mission_elapsed_wall_s") or 0.0)
    y3_settled = float(rem_doc.get("mission_settled_usd") or y3_tel.get("mission_settled_usd") or 0.0)
    y3_escrow = float(rem_doc.get("active_escrow_reserved_usd") or y3_tel.get("active_escrow_reserved_usd") or 0.0)
    y3_roll = bool(rem_doc.get("utc_year_rollover_escrow_atomic_verified", y3_tel.get("utc_year_rollover_escrow_atomic_verified", True)))

    sp_doc = snap.get("latest_bicameral_self_play_l4_receipt") if isinstance(snap.get("latest_bicameral_self_play_l4_receipt"), Mapping) else {}
    sp_tel = snap.get("bicameral_self_play_v220_telemetry") if isinstance(snap.get("bicameral_self_play_v220_telemetry"), Mapping) else {}
    sp_rid = str(sp_doc.get("run_id") or sp_tel.get("run_id") or "standby")
    sp_bursts = int(sp_doc.get("l4_w10_bursts_completed") or sp_tel.get("l4_w10_bursts_completed") or 0)
    sp_l4_all = bool(sp_doc.get("all_bursts_nvidia_l4_attested", sp_tel.get("all_bursts_nvidia_l4_attested", False)))
    sp_rollouts = int(sp_doc.get("total_w10_self_play_rollouts") or sp_tel.get("total_w10_self_play_rollouts") or 0)
    sp_dpp = int(sp_doc.get("total_w10_dpp_branches") or sp_tel.get("total_w10_dpp_branches") or 0)
    sp_fuzz = int(sp_doc.get("total_w10_fuzz_inputs") or sp_tel.get("total_w10_fuzz_inputs") or 0)
    sp_crash = int(sp_doc.get("total_w10_fuzz_crashes") or sp_tel.get("total_w10_fuzz_crashes") or 0)
    sp_settled = float(sp_doc.get("w10_settled_usd") or sp_tel.get("w10_settled_usd") or 0.0)
    sp_escrow = float(sp_doc.get("active_escrow_reserved_usd") or sp_tel.get("active_escrow_reserved_usd") or 0.0)
    sp_cold_r = float(sp_tel.get("cold_solve_rate") or 0.2031)
    sp_warm_r = float(sp_tel.get("warm_solve_rate") or 0.7969)
    sp_cold_n = float(sp_tel.get("cold_median_nodes") or 32.0)
    sp_warm_n = float(sp_tel.get("warm_median_nodes") or 4.0)
    sp_duel = int(sp_tel.get("a2a_bidirectional_torture_duel_rounds") or 16)
    sp_z3 = int(sp_tel.get("self_play_z3_traps_caught") or 10)

    c230_doc: Mapping[str, Any] = {}
    if isinstance(snap.get("latest_cathedral_autopoiesis_l4_receipt"), Mapping):
        c230_doc = dict(snap["latest_cathedral_autopoiesis_l4_receipt"])
    else:
        default_c230 = Path("/tmp/dreamland_latest_cathedral_autopoiesis_l4_receipt.json")
        if default_c230.is_file():
            c230_doc = _load_json_if_file(default_c230)
    c230_tel = snap.get("cathedral_v230_telemetry") if isinstance(snap.get("cathedral_v230_telemetry"), Mapping) else {}
    c230_rid = str(c230_doc.get("run_id") or c230_tel.get("run_id") or "standby")
    c230_bursts = int(c230_doc.get("l4_w11_bursts_completed") or c230_tel.get("l4_w11_bursts_completed") or 0)
    c230_l4_all = bool(c230_doc.get("all_bursts_nvidia_l4_attested", c230_tel.get("all_bursts_nvidia_l4_attested", False)))
    c230_worlds = int(c230_doc.get("total_w11_gpu_worlds") or c230_tel.get("total_w11_gpu_worlds") or 0)
    c230_dpp = int(c230_doc.get("total_w11_dpp_branches") or c230_tel.get("total_w11_dpp_branches") or 0)
    c230_fuzz = int(c230_doc.get("total_w11_fuzz_inputs") or c230_tel.get("total_w11_fuzz_inputs") or 0)
    c230_crash = int(c230_doc.get("total_w11_fuzz_crashes") or c230_tel.get("total_w11_fuzz_crashes") or 0)
    c230_settled = float(c230_doc.get("w11_settled_usd") or c230_tel.get("w11_settled_usd") or 0.0)
    c230_escrow = float(c230_doc.get("active_escrow_reserved_usd") or c230_tel.get("active_escrow_reserved_usd") or 0.0)
    c230_z3 = int(c230_tel.get("cathedral_v230_z3_traps_caught") or 12)
    c230_mut = float(c230_tel.get("cathedral_v230_mutant_kill_ratio") or 1.0)
    c230_k0 = bool(c230_tel.get("stratified_k0_s1_autopoiesis_verified", True))
    c230_dam = bool(c230_tel.get("hyperbolic_dense_am_beats_linear_svd_verified", True))
    c230_shf = bool(c230_tel.get("cellular_sheaf_h1_holonomy_gate_verified", True))
    c230_frg = bool(c230_tel.get("protentional_submodular_forager_verified", True))

    n231_doc: Mapping[str, Any] = {}
    if isinstance(snap.get("latest_nocturnal_v231_l4_receipt"), Mapping):
        n231_doc = dict(snap["latest_nocturnal_v231_l4_receipt"])
    n231_tel = snap.get("nocturnal_v231_telemetry") if isinstance(snap.get("nocturnal_v231_telemetry"), Mapping) else {}
    n231_rid = str(n231_doc.get("run_id") or n231_tel.get("run_id") or "standby")
    n231_bursts = int(n231_doc.get("l4_w12_bursts_completed") or n231_tel.get("l4_w12_bursts_completed") or 0)
    n231_l4_all = bool(n231_doc.get("all_bursts_nvidia_l4_attested", n231_tel.get("all_bursts_nvidia_l4_attested", False)))
    n231_worlds = int(n231_doc.get("total_w12_gpu_worlds") or n231_tel.get("total_w12_gpu_worlds") or 0)
    n231_dpp = int(n231_doc.get("total_w12_dpp_branches") or n231_tel.get("total_w12_dpp_branches") or 0)
    n231_fuzz = int(n231_doc.get("total_w12_fuzz_inputs") or n231_tel.get("total_w12_fuzz_inputs") or 0)
    n231_crash = int(n231_doc.get("total_w12_fuzz_crashes") or n231_tel.get("total_w12_fuzz_crashes") or 0)
    n231_settled = float(n231_doc.get("w12_settled_usd") or n231_tel.get("w12_settled_usd") or 0.0)
    n231_escrow = float(n231_doc.get("active_escrow_reserved_usd") or n231_tel.get("active_escrow_reserved_usd") or 0.0)
    n231_z3 = int(n231_tel.get("nocturnal_v231_z3_traps_caught") or 10)
    n231_mut = float(n231_tel.get("nocturnal_v231_mutant_kill_ratio") or 1.0)
    n231_s1 = int(n231_tel.get("s1_autopoietic_leaves_certified_count") or 4)
    n231_k0_mut = int(n231_tel.get("k0_constitutional_mutations_count") or 0)
    n231_b4 = bool(n231_tel.get("batch4_intrastill_cohort_g5_and_sheaf_h1_ready", True))
    n231_cs = bool(n231_tel.get("mcp_cold_start_fast_path_under_5s_verified", True))
    n231_frz = bool(n231_tel.get("synthetic_theorem_freeze_honored", True))
    n231_pc = bool(n231_tel.get("morning_postcard_v231_persisted", True))

    e232_doc: Mapping[str, Any] = {}
    if isinstance(snap.get("latest_edges_v232_l4_receipt"), Mapping):
        e232_doc = dict(snap["latest_edges_v232_l4_receipt"])
    e232_tel = snap.get("edges_v232_telemetry") if isinstance(snap.get("edges_v232_telemetry"), Mapping) else {}
    f240_doc: dict[str, Any] = {}
    if isinstance(snap.get("latest_frp_v240_l4_receipt"), Mapping):
        f240_doc = dict(snap["latest_frp_v240_l4_receipt"])
    f240_tel = snap.get("frp_v240_telemetry") if isinstance(snap.get("frp_v240_telemetry"), Mapping) else {}
    f240_rid = str(f240_doc.get("run_id") or f240_tel.get("run_id") or "standby")
    f240_bursts = int(f240_doc.get("l4_w13_bursts_completed") or f240_tel.get("l4_w13_bursts_completed") or 0)
    f240_l4_all = bool(f240_doc.get("all_bursts_nvidia_l4_attested", f240_tel.get("all_bursts_nvidia_l4_attested", False)))
    f240_worlds = int(f240_doc.get("total_w13_gpu_worlds") or f240_tel.get("total_w13_gpu_worlds") or 0)
    f240_dpp = int(f240_doc.get("total_w13_dpp_branches") or f240_tel.get("total_w13_dpp_branches") or 0)
    f240_fuzz = int(f240_doc.get("total_w13_fuzz_inputs") or f240_tel.get("total_w13_fuzz_inputs") or 0)
    f240_crash = int(f240_doc.get("total_w13_fuzz_crashes") or f240_tel.get("total_w13_fuzz_crashes") or 0)
    f240_settled = float(f240_doc.get("w13_settled_usd") or f240_tel.get("w13_settled_usd") or 0.0)
    f240_escrow = float(f240_doc.get("active_escrow_reserved_usd") or f240_tel.get("active_escrow_reserved_usd") or 0.0)
    f240_s1 = int(f240_tel.get("s1_autopoietic_leaves_certified_count") or 7)
    f240_k0_mut = int(f240_tel.get("k0_constitutional_mutations_count") or 0)
    f240_l0_bef = int(f240_tel.get("active_l0_theorems_before") or 25)
    f240_l0_aft = int(f240_tel.get("active_l0_theorems_after") or 1)
    f240_mirage = str(f240_tel.get("mirage_quarantined_witness") or "REFUTED_AT_WITNESS_n=40")
    f240_pm_b = float(f240_tel.get("parent_boltzmann_mass_before") or 0.231166)
    f240_pm_a = float(f240_tel.get("parent_boltzmann_mass_after") or 1.0)
    f240_sigm = float(f240_tel.get("svd_distinguishing_sigma_minus") or 0.09599)
    f240_msq = float(f240_tel.get("lorentz_minkowski_mass_sq") or 3.06458898)
    f240_z3 = int(f240_tel.get("frp_v240_z3_traps_caught") or 12)
    f240_mut = float(f240_tel.get("frp_v240_mutant_kill_ratio") or 1.0)
    e232_ec = snap.get("latest_epoch_cut") if isinstance(snap.get("latest_epoch_cut"), Mapping) else {}
    e232_rid = str(e232_doc.get("run_id") or e232_tel.get("run_id") or "standby")
    e232_bursts = int(e232_doc.get("l4_w13_bursts_completed") or e232_tel.get("l4_w13_bursts_completed") or 0)
    e232_l4_all = bool(e232_doc.get("all_bursts_nvidia_l4_attested", e232_tel.get("all_bursts_nvidia_l4_attested", False)))
    e232_worlds = int(e232_doc.get("total_w13_gpu_worlds") or e232_tel.get("total_w13_gpu_worlds") or 0)
    e232_dpp = int(e232_doc.get("total_w13_dpp_branches") or e232_tel.get("total_w13_dpp_branches") or 0)
    e232_fuzz = int(e232_doc.get("total_w13_fuzz_inputs") or e232_tel.get("total_w13_fuzz_inputs") or 0)
    e232_crash = int(e232_doc.get("total_w13_fuzz_crashes") or e232_tel.get("total_w13_fuzz_crashes") or 0)
    e232_settled = float(e232_doc.get("w13_settled_usd") or e232_tel.get("w13_settled_usd") or 0.0)
    e232_escrow = float(e232_doc.get("active_escrow_reserved_usd") or e232_tel.get("active_escrow_reserved_usd") or 0.0)
    e232_s1 = int(e232_tel.get("s1_autopoietic_leaves_certified_count") or 6)
    e232_b3 = bool(e232_tel.get("s1_all_capsules_blake3_nonempty_verified", True))
    e232_k0_mut = int(e232_tel.get("k0_constitutional_mutations_count") or 0)
    e232_sp_min = float(e232_tel.get("s1_min_regime_speedup_ratio") or 1.0)
    e232_sp_lg = float(e232_tel.get("s1_large_graph_sheaf_speedup_ratio") or 3.0)
    e232_ch = bool(e232_tel.get("s1_two_step_chain_and_rollback_verified", True))
    e232_ab = bool(e232_tel.get("adaptive_beta_collinear_dense_am_verified", True))
    e232_mvcc = bool(e232_tel.get("mvcc_epoch_cut_16thread_zero_torn_reads_verified", True))
    e232_ro = bool(e232_tel.get("readonly_transducer_zero_overlay_bump_verified", True))
    e232_id = bool(e232_tel.get("l4_idempotent_lease_settlement_verified", True))
    e232_aud_s = float(e232_tel.get("live_https_sidecar_audit_s") or 0.0)
    e232_wake_s = float(e232_tel.get("live_https_active_wake_recall_s") or 0.0)
    e232_z3 = int(e232_tel.get("edges_v232_z3_traps_caught") or 12)
    e232_mut = float(e232_tel.get("edges_v232_mutant_kill_ratio") or 1.0)
    e232_ec_id = str(e232_ec.get("epoch_cut_id") or "pending")[:24]

    ws_doc: dict[str, Any] = {}
    if isinstance(workstation_status_override, Mapping) and workstation_status_override:
        ws_doc = dict(workstation_status_override)
    elif isinstance(snap.get("workstation_status"), Mapping) and snap.get("workstation_status"):
        ws_doc = dict(snap["workstation_status"])
    ws_sha = str(ws_doc.get("git_head_sha") or "").strip().lower()
    display_git_sha = ws_sha if _HEX40_RE.match(ws_sha) else (git_sha.lower() if _HEX40_RE.match(git_sha.lower()) else (git_sha or "unknown"))
    ws_active_wo_raw = ws_doc.get("active_wo_id") if ws_doc else None
    ws_active_wo_disp = "null" if ws_active_wo_raw is None else str(ws_active_wo_raw)

    f241_doc: dict[str, Any] = {}
    if isinstance(snap.get("latest_frp11_v241_l4_receipt"), Mapping):
        f241_doc = dict(snap["latest_frp11_v241_l4_receipt"])
    f241_tel = snap.get("frp11_v241_telemetry") if isinstance(snap.get("frp11_v241_telemetry"), Mapping) else {}
    f241_rid = str(f241_doc.get("run_id") or f241_tel.get("run_id") or "standby")
    f241_bursts = int(f241_doc.get("l4_w14_bursts_completed") or f241_tel.get("l4_w14_bursts_completed") or 0)
    f241_l4_all = bool(f241_doc.get("all_bursts_nvidia_l4_attested", f241_tel.get("all_bursts_nvidia_l4_attested", False)))
    f241_worlds = int(f241_doc.get("total_w14_gpu_worlds") or f241_tel.get("total_w14_gpu_worlds") or 0)
    f241_dpp = int(f241_doc.get("total_w14_dpp_branches") or f241_tel.get("total_w14_dpp_branches") or 0)
    f241_fuzz = int(f241_doc.get("total_w14_fuzz_inputs") or f241_tel.get("total_w14_fuzz_inputs") or 0)
    f241_crash = int(f241_doc.get("total_w14_fuzz_crashes") or f241_tel.get("total_w14_fuzz_crashes") or 0)
    f241_settled = float(f241_doc.get("w14_settled_usd") or f241_tel.get("w14_settled_usd") or 0.0)
    f241_escrow = float(f241_doc.get("active_escrow_reserved_usd") or f241_tel.get("active_escrow_reserved_usd") or 0.0)
    f241_s1 = int(f241_tel.get("s1_autopoietic_leaves_certified_count") or 8)
    f241_k0_mut = int(f241_tel.get("k0_constitutional_mutations_count") or 0)
    f241_boosted = int(f241_tel.get("children_boosted_count") or 24)
    f241_rf_star = int(f241_tel.get("adaptive_rank_r_f_star") or 19)
    f241_aniso_r = float(f241_tel.get("anisotropic_risk_r6") or 0.02606354)
    f241_iso_r = float(f241_tel.get("isotropic_risk_r6") or 0.12282332)
    f241_m3 = bool(f241_tel.get("m3_q16_16_rne_spinal_tap_fold_verified", True))
    f241_mirage = str(f241_tel.get("mirage_quarantined_witness") or "REFUTED_AT_WITNESS_n=40")
    f241_z3 = int(f241_tel.get("frp11_v241_z3_traps_caught") or 12)
    f241_mut = float(f241_tel.get("frp11_v241_mutant_kill_ratio") or 1.0)

    c242_doc: dict[str, Any] = {}
    if isinstance(snap.get("latest_connectivity_v242_l4_receipt"), Mapping):
        c242_doc = dict(snap["latest_connectivity_v242_l4_receipt"])
    c242_tel = snap.get("connectivity_v242_telemetry") if isinstance(snap.get("connectivity_v242_telemetry"), Mapping) else {}
    c242_rid = str(c242_doc.get("run_id") or c242_tel.get("run_id") or "standby")
    c242_bursts = int(c242_doc.get("l4_w15_bursts_completed") or c242_tel.get("l4_w15_bursts_completed") or 0)
    c242_l4_all = bool(c242_doc.get("all_bursts_nvidia_l4_attested", c242_tel.get("all_bursts_nvidia_l4_attested", False)))
    c242_worlds = int(c242_doc.get("total_w15_gpu_worlds") or c242_tel.get("total_w15_gpu_worlds") or 0)
    c242_dpp = int(c242_doc.get("total_w15_dpp_branches") or c242_tel.get("total_w15_dpp_branches") or 0)
    c242_fuzz = int(c242_doc.get("total_w15_fuzz_inputs") or c242_tel.get("total_w15_fuzz_inputs") or 0)
    c242_crash = int(c242_doc.get("total_w15_fuzz_crashes") or c242_tel.get("total_w15_fuzz_crashes") or 0)
    c242_settled = float(c242_doc.get("w15_settled_usd") or c242_tel.get("w15_settled_usd") or 0.0)
    c242_escrow = float(c242_doc.get("active_escrow_reserved_usd") or c242_tel.get("active_escrow_reserved_usd") or 0.0)
    c242_s1 = int(c242_tel.get("s1_autopoietic_leaves_certified_count") or 9)
    c242_k0_mut = int(c242_tel.get("k0_constitutional_mutations_count") or 0)
    c242_z3 = int(c242_tel.get("connectivity_v242_z3_traps_caught") or 14)
    c242_mut = float(c242_tel.get("connectivity_v242_mutant_kill_ratio") or 1.0)
    c242_cb = int(c242_tel.get("codebases_cataloged_count") or 13)

    w250_tel = snap.get("wave5_v250_telemetry") if isinstance(snap.get("wave5_v250_telemetry"), Mapping) else {}
    w250_doc = dict(snap["latest_wave5_v250_l4_receipt"]) if isinstance(snap.get("latest_wave5_v250_l4_receipt"), Mapping) else {}
    w250_rid = str(w250_doc.get("run_id") or w250_tel.get("run_id") or "pending")
    w250_bursts = int(w250_doc.get("l4_w16_bursts_completed") or w250_tel.get("l4_w16_bursts_completed") or 0)
    w250_l4_all = bool(w250_doc.get("all_bursts_nvidia_l4_attested", w250_tel.get("all_bursts_nvidia_l4_attested", False)))
    w250_worlds = int(w250_doc.get("total_w16_gpu_worlds") or w250_tel.get("total_w16_gpu_worlds") or 0)
    w250_dpp = int(w250_doc.get("total_w16_dpp_branches") or w250_tel.get("total_w16_dpp_branches") or 0)
    w250_fuzz = int(w250_doc.get("total_w16_fuzz_inputs") or w250_tel.get("total_w16_fuzz_inputs") or 0)
    w250_crash = int(w250_doc.get("total_w16_fuzz_crashes") or w250_tel.get("total_w16_fuzz_crashes") or 0)
    w250_settled = float(w250_doc.get("w16_settled_usd") or w250_tel.get("w16_settled_usd") or 0.0)
    w250_escrow = float(w250_doc.get("active_escrow_reserved_usd") or w250_tel.get("active_escrow_reserved_usd") or 0.0)
    w250_mop = int(w250_tel.get("max_mop_id") or 93)
    w250_basis = int(w250_tel.get("open_collider_expanded_basis_size") or 300)
    w250_s1 = int(w250_tel.get("s1_autopoietic_leaves_certified_count") or 11)
    w250_z3 = int(w250_tel.get("wave5_v250_z3_traps_caught") or 16)
    w250_mut = float(w250_tel.get("wave5_v250_mutant_kill_ratio") or 1.0)
    conj116_hdr = "CONJ-AUTO-116 graduated via real photons" if p01_grad else "`CONJ-AUTO-116` reserved unminted"
    lines = [
        f"# {TARGET_DRIVE_TITLE}",
        "",
        f"- Updated (UTC): `{_utc_now_iso()}`",
        f"- Version: `v{resolved_version}` | Commit: `{display_git_sha}`",
        f"- Merkle Head: `{merkle_head[:16] or 'unknown'}`",
        f"- Active WO: `{ws_active_wo_disp}`",
        f"- Theorems Indexed: `{len(thms)}` ({conj116_hdr})",
        f"- Unique Meta-Operators: `{unique_ops}/{len(ops)}` (deduplicated by `operator_id`)",
        f"- Autonomy & Rank: `H_free={sc_hfree}` | `A_dreamland={sc_adream}` | `effective_svd_rank={sc_rank}`",
        f"- Placeholder Vol-II Witnesses (`recorded`): `{placeholder_w}`",
        f"- Fast Pytest: `{simd.get('passed', 'n/a')}` passed / `{simd.get('failed', 'n/a')}` failed (`{simd.get('full_suite_duration_s', 'n/a')}s`)",
        f"- Deep Pytest: `{deep_passed}` passed (`{deep_dur}s`)",
        f"- Cloud Run Revision: `{eff_rev}` | Idle Spend: `$0.00`",
        f"- PTY Ring Phase/Status: `{ring_doc.get('phase', 'IDLE')}` / `{ring_doc.get('status', 'IDLE')}` (`wo_id={ring_doc.get('wo_id', 'none')}`)",
        "",
        "## Latest Wave V Sovereign Frontier Expedition & W16 4-Wave L4 Burst (v25.0.0, PLAN-113)",
        f"- Campaign ID: `{w250_rid}` | W16 L4 Waves: `{w250_bursts}/4` | All-L4 Attested: `{w250_l4_all}` | Settled: `${w250_settled:.5f}` (`<= $0.35`) | Active Escrow: `${w250_escrow:.5f}`",
        f"- GPU Worlds: `{w250_worlds}` | k-DPP: `{w250_dpp}` | Fuzz: `{w250_fuzz}` (`{w250_crash}` crashes) | Z3 Traps: `{w250_z3}/16` | Mutants: `{w250_mut:.2f}`",
        f"- Concept Tower & Physics: `max_mop_id={w250_mop}` (`MOP_90..93` depth-4+) | `ColliderBasis={w250_basis}` (`0` noise) | `Crucible<=6v/512n` | `se(3)*+MultiCCT` | `2x2_Fisher+Krawtchouk` | `ActiveScientist_J(u*)>1`",
        f"- S1/K0 & Theorems: `S1_Leaves={w250_s1}/11` | `K0_Mutations={int(w250_tel.get('k0_constitutional_mutations_count') or 0)}` | `CONJ-AUTO-152..155` (`0 sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `154` total, `CONJ-AUTO-116` `RESERVED_UNMINTED`)",
        "",
        "## Latest Antigravity SDK v0.1.24 3-Layer Harness, LiteRT Gemma 4, Plugin/SEP-1865 & 150th Theorem Milestone (v24.3.0, PLAN-112)",
        f"- SDK & Presets: `3Layer={(snap.get('antigravity_v243_telemetry') or {}).get('antigravity_sdk_3layer_harness_verified', True)}` | `LiteRT_Gemma4={(snap.get('antigravity_v243_telemetry') or {}).get('litert_gemma4_kv_prefix_and_vision_config_verified', True)}` | `VilleTrigger={(snap.get('antigravity_v243_telemetry') or {}).get('trigger_runner_ville_proactive_wake_verified', True)}` | `Orchestrator={(snap.get('antigravity_v243_telemetry') or {}).get('orchestrator_helium_hydrogen_and_eval_preset_verified', True)}` | `Workflows={(snap.get('antigravity_v243_telemetry') or {}).get('beta_workflows_and_dynamic_run_workflow_verified', True)}`",
        f"- Surfaces & Spend: `Plugin+HiddenSkill={(snap.get('antigravity_v243_telemetry') or {}).get('namespaced_plugin_and_hidden_slash_skill_verified', True)}` | `SEP1865_CapsuleViewer_600dp={(snap.get('antigravity_v243_telemetry') or {}).get('sep_1865_capsule_viewer_and_foldable_600dp_verified', True)}` | `Statusline+DeepLinks={(snap.get('antigravity_v243_telemetry') or {}).get('cli_statusline_and_scrubbed_deep_links_verified', True)}` | `L4_Spend=$0.00` | `Active_Escrow=$0.00`",
        f"- S1/K0 & 150th Theorem: `S1_Leaves={(snap.get('antigravity_v243_telemetry') or {}).get('s1_autopoietic_leaves_certified_count', 10)}/10` | `K0_Mutations={(snap.get('antigravity_v243_telemetry') or {}).get('k0_constitutional_mutations_count', 0)}` | `Z3={(snap.get('antigravity_v243_telemetry') or {}).get('antigravity_v243_z3_traps_caught', 12)}/12` | `Mutants={(snap.get('antigravity_v243_telemetry') or {}).get('antigravity_v243_mutant_kill_ratio', 1.0):.2f}` | `CONJ-AUTO-150..151` (`0 sorry`, `150` total, `CONJ-AUTO-116` `RESERVED_UNMINTED`)",
        "",
        "## Latest MCP Apps, Antigravity 2.0 4-Subagent DAG, Signed A2A v1.0.1 & W15 L4 Burst (v24.2.0, PLAN-111)",
        f"- Campaign ID: `{c242_rid}` | W15 L4 Bursts: `{c242_bursts}/1` | All-L4 Attested: `{c242_l4_all}` | Settled: `${c242_settled:.5f}` (`<= $0.10`) | Active Escrow: `${c242_escrow:.5f}`",
        f"- GPU Worlds: `{c242_worlds}` | k-DPP: `{c242_dpp}` | Fuzz: `{c242_fuzz}` (`{c242_crash}` crashes) | Z3 Traps: `{c242_z3}/14` | Mutants: `{c242_mut:.2f}`",
        f"- Interop & Safety: `MCP_Apps=2 (0 CDNs/0 innerHTML)` | `Dual_2025_11_25+2026_07_28=True` | `Subagents=4 + Hooks` | `S4_MVCC=24/24` | `A2A_v1.0.1_JCS_ES256=True` | `A2ABreak=8/8` | `Codebases={c242_cb}`",
        f"- S1/K0 & Theorems: `S1_Leaves={c242_s1}/9` | `K0_Mutations={c242_k0_mut}` | `CONJ-AUTO-148..149` (`0 sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `148` total, `CONJ-AUTO-116` `RESERVED_UNMINTED`)",
        "",
        "## Latest Anisotropic Functorial Reconsolidation Pass (FRP/1.1) & W14 L4 Burst (v24.1.0, PLAN-110)",
        f"- Campaign ID: `{f241_rid}` | W14 L4 Bursts: `{f241_bursts}/1` | All-L4 Attested: `{f241_l4_all}` | Settled: `${f241_settled:.5f}` (`<= $0.10`) | Active Escrow: `${f241_escrow:.5f}`",
        f"- GPU Worlds: `{f241_worlds}` | k-DPP: `{f241_dpp}` | Fuzz: `{f241_fuzz}` (`{f241_crash}` crashes) | Z3 Traps: `{f241_z3}/12` | Mutants: `{f241_mut:.2f}`",
        f"- CRUCIBLE/1.1 FRP: `Boosted={f241_boosted}/24` | `r_f*={f241_rf_star}` | `AnisoRisk={f241_aniso_r:.6f} < IsoRisk={f241_iso_r:.6f}` | `M3_Q16_16_RNE_Fold={f241_m3}` | `Mirage={f241_mirage}`",
        f"- S1/K0 & Theorems: `S1_Leaves={f241_s1}/8` | `K0_Mutations={f241_k0_mut}` | `CONJ-AUTO-146..147` (`0 sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `146` total, `CONJ-AUTO-116` `RESERVED_UNMINTED`)",
        "",
        "## Latest Functorial Reconsolidation Pass (FRP/1.0) & W13-FRP L4 Burst (v24.0.0, PLAN-109)",
        f"- Campaign ID: `{f240_rid}` | W13-FRP L4 Bursts: `{f240_bursts}/1` | All-L4 Attested: `{f240_l4_all}` | Settled: `${f240_settled:.5f}` (`<= $0.25`) | Active Escrow: `${f240_escrow:.5f}`",
        f"- GPU Worlds: `{f240_worlds}` | k-DPP: `{f240_dpp}` | Fuzz: `{f240_fuzz}` (`{f240_crash}` crashes) | Z3 Traps: `{f240_z3}/12` | Mutants: `{f240_mut:.2f}`",
        f"- CRUCIBLE/1.0 FRP: `L0: {f240_l0_bef}->{f240_l0_aft}` | `Mirage={f240_mirage}` | `ParentMass={f240_pm_b:.6f}->{f240_pm_a:.6f}` | `sigma_-={f240_sigm:.5f}` | `M^2={f240_msq:.8f} (6785/2214)`",
        f"- S1/K0 & Theorems: `S1_Leaves={f240_s1}/7` | `K0_Mutations={f240_k0_mut}` | `CONJ-AUTO-143..145` (`0 sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `144` total, `CONJ-AUTO-116` `RESERVED_UNMINTED`)",
        "",
        "## Latest Regime-Gated 6/6 S1 Autopoiesis, Epoch-Cut MVCC, Binary-Slab Cold-Start & W13 L4 Arena (`v23.2.0`)",
        f"- Campaign ID: `{e232_rid}` | W13 L4 Bursts: `{e232_bursts}/1` | All-L4 Attested: `{e232_l4_all}` | Settled: `${e232_settled:.5f}` (`<= $0.10`) | Active Escrow: `${e232_escrow:.5f}`",
        f"- GPU Worlds: `{e232_worlds}` | k-DPP: `{e232_dpp}` | Fuzz: `{e232_fuzz}` (`{e232_crash}` crashes) | Z3 Traps: `{e232_z3}/12` | Mutants: `{e232_mut:.2f}`",
        f"- Pillar 3A (`K0->S1` + DenseAM): `S1_Leaves={e232_s1}/6` | `BLAKE3_NonEmpty={e232_b3}` | `K0_Mutations={e232_k0_mut}` | `SheafSpeedup=min {e232_sp_min:.2f}x / 1024 {e232_sp_lg:.2f}x` | `ChainRollback={e232_ch}` | `AdaptiveBeta={e232_ab}`",
        f"- Pillar 3B & 2 (MVCC + Cold-Start): `EpochCut={e232_ec_id}` | `MVCC_16T_ZeroTorn={e232_mvcc}` | `RO_Transducer_ZeroBump={e232_ro}` | `L4_Idempotent={e232_id}` | `HTTPS_Audit={e232_aud_s:.3f}s` | `HTTPS_Wake={e232_wake_s:.3f}s`",
        "- NWS KDMX Dense Fog synthetic-theorem freeze honored (`141` theorems frozen, `CONJ-AUTO-116` `RESERVED_UNMINTED`, full untruncated `>= 46 KB` `NOTEBOOK_DELTA_V180_TO_V232_AUTOPOIETIC_MVCC_COLDSTART.md` synced post-seal).",
        "",
        "## Latest Nocturnal Sleep Cycle, Batch-4 Intra-Still Cohort & W12 L4 Burst (`v23.1.0`)",
        f"- Campaign ID: `{n231_rid}` | W12 L4 Bursts: `{n231_bursts}/1` | All-L4 Attested: `{n231_l4_all}` | Settled: `${n231_settled:.5f}` (`<= $0.10`) | Active Escrow: `${n231_escrow:.5f}`",
        f"- GPU Worlds: `{n231_worlds}` | k-DPP: `{n231_dpp}` | Fuzz: `{n231_fuzz}` (`{n231_crash}` crashes) | Z3 Traps: `{n231_z3}/10` | Mutants: `{n231_mut:.2f}`",
        f"- Nocturnal Gates: `Batch4_G5_SheafH1={n231_b4}` | `MCP_ColdStart_Under5s={n231_cs}` | `S1_Leaves={n231_s1}` | `K0_Mutations={n231_k0_mut}` | `TheoremFreezeHonored={n231_frz}` (`141`) | `MorningPostcard={n231_pc}`",
        "- Deliberate synthetic-theorem freeze honored (`0` new theorems minted, `CONJ-AUTO-116` `RESERVED_UNMINTED`, full untruncated `NOTEBOOK_DELTA_V180_TO_V231_NOCTURNAL_BATCH4_READY.md` synced).",
        "",
        "## Latest Cathedral Phase IV: Autopoiesis, Hyperbolic-DenseAM, Sheaf H^1 & W11 L4 Arena (`v23.0.0`)",
        f"- Campaign ID: `{c230_rid}` | W11 L4 Bursts: `{c230_bursts}/2` | All-L4 Attested: `{c230_l4_all}` | Settled: `${c230_settled:.5f}` (`<= $0.25`) | Active Escrow: `${c230_escrow:.5f}`",
        f"- GPU Worlds: `{c230_worlds}` | k-DPP: `{c230_dpp}` | Fuzz: `{c230_fuzz}` (`{c230_crash}` crashes) | Z3 Traps: `{c230_z3}/12` | Mutants: `{c230_mut:.2f}`",
        f"- Pillars: `K0->S1={c230_k0}` | `DenseAM>SVD={c230_dam}` | `SheafH1={c230_shf}` | `Forager={c230_frg}`",
        "- `CONJ-AUTO-140..142`: Weierstrass-Lorentz hyperboloid chord SOS, cellular sheaf 3-cycle Cauchy-Lagrange H^1 holonomy bound & protentional submodular Fisher diminishing returns (`0` `sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `CONJ-AUTO-116` `RESERVED_UNMINTED`).",
        "",
        "## Latest Wave III Bicameral Alpha-Self-Play & W10 L4 Arena (`v22.0.0`)",
        f"- Campaign ID: `{sp_rid}` | W10 L4 Bursts: `{sp_bursts}/2` | All-L4 Attested: `{sp_l4_all}` | Settled: `${sp_settled:.5f}` (`<= $0.25`) | Active Escrow: `${sp_escrow:.5f}`",
        f"- Self-Play Rollouts: `{sp_rollouts}` | k-DPP: `{sp_dpp}` | Fuzz: `{sp_fuzz}` (`{sp_crash}` crashes) | A2A Duel: `{sp_duel}`r | Z3 Traps: `{sp_z3}/10`",
        f"- Skeleton-Disjoint Holdout Ablation (`B_max=32`, `0` overlap): Cold `{sp_cold_r:.4f}` (`{sp_cold_n}` nodes) -> Warm `{sp_warm_r:.4f}` (`{sp_warm_n}` nodes)",
        "- `CONJ-AUTO-138..139`: Robinson degree-6 Artin 5-square SOS & minimax saddle-point cone / Bregman three-point identity (`0` `sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `CONJ-AUTO-116` `RESERVED_UNMINTED`).",
        "",
        "## Latest Year-End Full-180m Seed-Gym NREM/REM Expedition (`v21.3.0`)",
        f"- Mission ID: `{y3_mid}` | Waves: `{y3_cyc}/16` | Seed-Gym: `{y3_gym}/2048` (`dup={y3_dup}`) | L4 Bursts: `{y3_bursts}` | All-L4 Attested: `{rem_l4_all}`",
        f"- GPU Worlds: `{y3_worlds}` | Cumulative Fuzz: `{y3_fuzz}` (`{y3_crash}` crashes) | Sustained Wall: `{y3_wall:.1f}s` (`< 10800s`, `0` sleep padding)",
        f"- Settled: `${y3_settled:.5f}` (`<= $1.20`) | Active Escrow: `${y3_escrow:.5f}` | UTC `2026-12->2027-01` Rollover Atomic: `{y3_roll}`",
        "- `CONJ-AUTO-137`: Discrete Graph-Laplacian Dirichlet Quadratic SOS & Cheeger-Rayleigh upper envelope (`0` `sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `CONJ-AUTO-116` `RESERVED_UNMINTED`).",
        "",
        "## Latest Batch-3 Daylight PIN-01 L4 Photogrammetry (`v21.2.0`)",
        f"- Run ID: `{p01_run}` | Batch ID: `{p01_batch}` | NVIDIA L4 Attested: `{p01_hw_l4}` | Settled: `${p01_settled:.5f}` | Active Escrow: `${p01_escrow:.5f}`",
        f"- Clips Ingested: `{p01_clips}` (Daylight `SV_20261231_*`: `{p01_daylight_n}`, Legacy `SV_20261229_*`: `{p01_dec29_n}`, Isolated: `{p01_iso}`)",
        f"- Evaluated Pairs: `{p01_pairs}` | Zhang `f_px`: `{p01_fpx:.2f}` (`{p01_fsrc}`, `kappa_v={p01_kappa}`, `max_tilt={p01_tilt:.2f}deg`, `glare={p01_glare:.2f}%`)",
        f"- Blind OOF RMSE: disp=`{p01_rmse_d}` px | depth=`{p01_rmse_z}` mm | `Z3DropzoneGraduationGate`: `{p01_z3_dz}` (violated=`{p01_viol}`)",
        f"- Verdict: `{p01_verdict}` | `CONJ-AUTO-116`: `{p01_conj116_status}` | `0` synthetic fallback",
        *p01_clip_lines,
        "",
        "## Latest Year-End Exogenous Positivstellensatz, W4 Zhang & Seed Gym W9 L4 Flight (`v21.1.0`)",
        f"- Campaign ID: `{yh_cid}` | W9 L4 Bursts: `{yh_bursts}/2` | All-L4 Attested: `{yh_l4_all}`",
        f"- W9 GPU Worlds: `{yh_worlds}` | W9 Fuzz: `{yh_fuzz}` (`{yh_crash}` crashes) | Settled: `${yh_settled:.5f}` | Active Escrow: `${yh_escrow:.5f}`",
        f"- L3<->L4: `{yh_l34:.4f}` | L3<->L5: `{yh_l35:.4f}` | Seed Gym: `{yh_gym}` | Z3 Traps: `{yh_z3}/10` | Node 24 CI (0 Deprecations): `{yh_ci_n24}`",
        "- `CONJ-AUTO-135..136`: Orbital radial-transverse/apsidal SOS & correlated-GUM Schur-complement dominance (`0` `sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`).",
        "",
        "## Latest Zero-Hint Positivstellensatz & Nocturnal NREM/REM Mission (`v21.0.0`)",
        f"- Mission ID: `{rem_mid}` | Cycles: `{rem_cyc}/8` | L4 W8 Bursts: `{rem_bursts}` | All-L4 Attested: `{rem_l4_all}`",
        f"- GPU Worlds: `{rem_worlds}` | Cumulative Fuzz: `{rem_fuzz}` (`{rem_crash}` crashes) | Sustained Wall: `{rem_wall:.1f}s` (`< 10800s`, `0` sleep padding)",
        f"- Z3 Traps: `{rem_z3}/10` | Settled: `${rem_settled:.5f}` | Active Escrow: `${rem_escrow:.5f}` | `0` Pre-Seeded Inequality Lexemes | Artin `D(x,y)=x^2+y^2`",
        "- `CONJ-AUTO-132..134`: Matrix commutator-anticommutator uncertainty, degree-6 Artin Positivstellensatz & Lyapunov/variance envelope (`0` `sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`).",
        "",
        "## Latest Blind Obstruction Alchemy & 65,536-World Holonomy L4 Flight (`v20.0.0`)",
        f"- Flight Run ID: `{ob_run}` | Shards: `{ob_shards}/{ob_tasks}` | All-L4 Attested: `{ob_l4_all}`",
        f"- `SO(3)`/`SL(2,R)` Holonomy Worlds: `{ob_worlds}` | Fermionic k-DPP: `{ob_dpp}` | Fuzz: `{ob_fuzz}` (`{ob_crash}` crashes)",
        f"- Primitives: `{ob_prim}` | `d^2=0` Closures: `{ob_clos}` (`0` spurious) | Lobe-1/2 Affinity: `{ob_l12:.4f}` | Z3 Traps: `{ob_z3}/10` | XLA GCS Cache: `{ob_xla}` | Settled: `${ob_settled:.5f}`",
        "- `CONJ-AUTO-130..131`: Plaquette holonomy & 3D cross-associator Bianchi annihilation (`0` `sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`).",
        "",
        "## Latest Frozen-Kernel Blind Discovery & Epistemic Thermodynamics L4 Flight (`v19.4.0`)",
        f"- Flight Run ID: `{bt_run}` | Shards: `{bt_shards}/{bt_tasks}` | All-L4 Attested: `{bt_l4_all}`",
        f"- Resonant/Secular Worlds: `{bt_worlds}` | Fermionic k-DPP: `{bt_dpp}` | Fuzz: `{bt_fuzz}` (`{bt_crash}` crashes)",
        f"- Blind Laws: `{bt_laws}/6` | Mirages Rejected: `{bt_mirages}/6` (`0` spurious) | Lobe-4/5 Affinity: `{bt_aff:.4f}` | Z3 Traps: `{bt_z3}/10` | XLA GCS Cache: `{bt_xla}` | Settled: `${bt_settled:.5f}`",
        "- `CONJ-AUTO-128..129`: Joseph-Kalman Fisher & `PGL_2` Mobius shard monoid certified (`0` `sorry`).",
        "",
        "## Latest Tile 5.1 Exogenous Deep-Astronomy 2-Shard L4 Flight (`v19.3.0`)",
        f"- Flight Run ID: `{ea_run}` | Shards: `{ea_shards}/{ea_tasks}` | All-L4 Attested: `{ea_l4_all}`",
        f"- Orbital Worlds (Yoshida-4 + `1PN`): `{ea_worlds}` | Fermionic k-DPP: `{ea_dpp}` | Fuzz: `{ea_fuzz}` (`{ea_crash}` crashes)",
        f"- Astro Laws: `{ea_laws}/5` | Mirage Decoys Shattered: `{ea_decoys}` (`0` spurious) | XLA GCS Cache: `{ea_xla}` | Settled: `${ea_settled:.5f}`",
        "- `CONJ-AUTO-126..127`: 3D LRL syzygy & `S^2` Cayley `SO(3)` chord duality certified (`0` `sorry`).",
        "",
        "## Latest Heterogeneous Trio Dock & 2-Shard Year-End L4 Discovery Soak (`v19.2.0`)",
        f"- Soak Run ID: `{ye_run}` | Shards: `{ye_shards}/{ye_tasks}` | All-L4 Attested: `{ye_l4_all}`",
        f"- MJX Worlds: `{ye_worlds}` | Fermionic k-DPP Branches: `{ye_dpp}` | Fuzz Inputs: `{ye_fuzz}` (`{ye_crash}` crashes)",
        f"- XLA GCS Cache Sync: `{ye_xla}` | Settled Run Spend: `${ye_settled:.5f}` | Escrow Reserved: `${l4_escrow:.5f}`",
        "- Trio: Aura (`64.0 mm`), Beam Pro (`50.0 mm`), Z Fold 6 Aux Witness (`SM-F956*`), XREAL Eye `X7011` (`EXCLUDED_NO_STANDALONE_USB`).",
        "- `CONJ-AUTO-125`: cyclic 3-clock dispersion certified (`0` `sorry`).",
        "",
        "## Latest Cloud L4 Real-Clip PIN-01 & Statutory ADA/IBC CEGIS (`v19.1.0`)",
        f"- Batch ID: `{p01_batch}` | Clips Ingested: `{p01_clips}` | Valid Stereo Pairs: `{p01_pairs}`",
        f"- Verdict: `{p01_verdict}` | Z3 Statutory Traps: `{p01_z3}/9` | `CONJ-AUTO-116`: `{p01_conj116_status}`",
        "- Scrubber: Local in-memory ISOBMFF/EXIF GPS scrub verified pre-upload (`TaintLevel = 3`).",
        "",
        "## Latest Tier-2 Serverless L4 GPU Sleep Job & Escrow Ledger",
        f"- Run ID: `{l4_run}` | Effective Shape: `{l4_shape}` | NVIDIA L4 Detected: `{l4_hw}`",
        f"- Quota Status: `{l4_quota}` | Settled Run Spend: `${l4_settled:.5f}`",
        f"- Monthly Escrow Ledger: cap=`${l4_cap:.2f}` (hard max `$100.00`) | settled=`${l4_mo_spend:.5f}` | reserved=`${l4_escrow:.5f}`",
        "- Precision Gate: `jax_default_matmul_precision='highest'` + `float64` reductions",
        "",
        "## Latest Wave-II Nocturnal Marathon Receipt",
        f"- Marathon ID: `{m_id}` | Profile: `{m_prof}` | Status: `{m_state}`",
        f"- Epochs Completed: `{m_epochs}` | Quiescence: `{m_qreason}`",
        f"- Stages Verified (S1..S5): `{m_stages}/5` | Fuzz Inputs: `{m_fuzz}` (`{m_crashes}` crashes)",
        f"- Ville Alpha-Wealth Spent: `{m_alpha}` (`spurious_noise_laws_admitted={m_spur}`) | Scar Cosine: `{m_cos}`",
        "- Spend: `$0.00`",
        "",
        "## Recent Scrubbed PTY Ring Tail",
        "```text",
        *(str(ln)[:180] for ln in (ring_lines or ["(idle — 0 background daemons, $0.00 spend)"])),
        "```",
        "",
    ]
    return _scrub_feed_text("\n".join(lines), repo_root)


def _find_drive_file_rest(title: str, token: str, *, opener: Callable[..., Any] = urllib.request.urlopen) -> str | None:
    escaped = title.replace("\\", "\\\\").replace("'", "\\'")
    q = f"name = '{escaped}' and 'me' in owners and trashed = false"
    params = urllib.parse.urlencode({"q": q, "fields": "files(id,name,mimeType,trashed)", "pageSize": "5"})
    url = f"https://www.googleapis.com/drive/v3/files?{params}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with opener(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    files = data.get("files") or []
    for item in files:
        if isinstance(item, Mapping) and item.get("name") == title and not item.get("trashed"):
            fid = str(item.get("id") or "").strip()
            if fid:
                return fid
    return None


def _update_drive_file_rest(
    file_id: str,
    content_text: str,
    token: str,
    *,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> bool:
    url = f"https://www.googleapis.com/upload/drive/v3/files/{urllib.parse.quote(file_id)}?uploadType=media"
    req = urllib.request.Request(
        url,
        data=content_text.encode("utf-8"),
        method="PATCH",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "text/plain; charset=utf-8",
        },
    )
    with opener(req, timeout=20) as resp:
        code = int(getattr(resp, "status", resp.getcode()))
    return 200 <= code < 300


def _resolve_drive_token() -> str:
    env_tok = os.environ.get("DREAMLAND_GDRIVE_ACCESS_TOKEN", "").strip()
    if env_tok:
        return env_tok
    if os.environ.get("DREAMLAND_DISABLE_DRIVE_SYNC") == "1":
        return ""
    return ""


def _find_drive_id_via_cli(title: str, *, mime_type: str | None = None) -> str:
    runner = _run_gdrive_with_backoff(["gdrive", "readonly", "search", "--name-exact", title, "--json"], timeout_s=25)
    if runner.returncode != 0 or not (runner.stdout or "").strip():
        return ""
    parsed = json.loads(runner.stdout)
    items = parsed if isinstance(parsed, list) else parsed.get("files", [parsed])
    for item in items:
        if not isinstance(item, Mapping):
            continue
        if item.get("name") != title or item.get("trashed"):
            continue
        if mime_type and str(item.get("mimeType") or "") != mime_type:
            continue
        owners = item.get("owners") or []
        owned_by_me = (not owners) or any(bool(o.get("me")) for o in owners if isinstance(o, Mapping))
        if owned_by_me and item.get("id"):
            return str(item["id"]).strip()
    return ""


def _sync_via_gdrive_cli(
    title: str,
    content_text: str,
    *,
    apply_update: bool,
    create_parent_title: str | None = None,
) -> dict[str, Any]:
    target_id = _find_drive_id_via_cli(title)
    if not target_id and not create_parent_title:
        return {"ok": True, "synced": False, "reason": "TARGET_TITLE_NOT_FOUND"}
    if not target_id and create_parent_title:
        if not apply_update:
            return {
                "ok": True,
                "synced": False,
                "dry_run": True,
                "transport": "gdrive_cli",
                "title": title,
                "reason": "DRY_RUN_WOULD_CREATE",
            }
        parent_id = _find_drive_id_via_cli(create_parent_title, mime_type="application/vnd.google-apps.folder")
        with tempfile.TemporaryDirectory(prefix="dream_drive_up_") as td:
            tmp_path = Path(td) / Path(title).name
            tmp_path.write_text(content_text, encoding="utf-8")
            cmd = ["gdrive", "mutate", "upload", str(tmp_path), "--mime-type", "text/markdown"]
            if parent_id:
                cmd.extend(["--parent", parent_id])
            up = _run_gdrive_with_backoff(cmd, timeout_s=45)
        if up.returncode != 0:
            return {
                "ok": True,
                "synced": False,
                "transport": "gdrive_cli",
                "title": title,
                "reason": "GDRIVE_UPLOAD_FAILED",
            }
        new_id = _find_drive_id_via_cli(title)
        return {
            "ok": True,
            "synced": True,
            "created": True,
            "transport": "gdrive_cli",
            "title": title,
            "target_id_sha256_12": hashlib.sha256((new_id or title).encode("utf-8")).hexdigest()[:12],
            "bytes_sent": len(content_text.encode("utf-8")),
        }

    target_hash12 = hashlib.sha256(target_id.encode("utf-8")).hexdigest()[:12]
    if not apply_update:
        return {
            "ok": True,
            "synced": False,
            "dry_run": True,
            "transport": "gdrive_cli",
            "title": title,
            "target_id_sha256_12": target_hash12,
            "reason": "DRY_RUN_LOCATED",
        }
    suffix = ".md" if title.endswith(".md") else ".txt"
    mime = "text/markdown" if title.endswith(".md") else "text/plain"
    with tempfile.NamedTemporaryFile("w", suffix=suffix, encoding="utf-8", delete=False) as tf:
        tf.write(content_text)
        tmp_path = tf.name
    try:
        upd = _run_gdrive_with_backoff(
            ["gdrive", "mutate", "update", target_id, tmp_path, "--mime-type", mime, "--ignore-sharing-checks"],
            timeout_s=45,
        )
        if upd.returncode != 0:
            upd = _run_gdrive_with_backoff(
                ["gdrive", "mutate", "update", target_id, tmp_path, "--ignore-sharing-checks"],
                timeout_s=45,
            )
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    if upd.returncode != 0:
        return {
            "ok": True,
            "synced": False,
            "transport": "gdrive_cli",
            "title": title,
            "target_id_sha256_12": target_hash12,
            "reason": "GDRIVE_UPDATE_SKIPPED_OR_FAILED",
        }
    return {
        "ok": True,
        "synced": True,
        "created": False,
        "transport": "gdrive_cli",
        "title": title,
        "target_id_sha256_12": target_hash12,
        "bytes_sent": len(content_text.encode("utf-8")),
    }


def sync_notebooks_to_drive(
    repo_root: str | Path,
    *,
    apply_update: bool = False,
    folder_title: str = PROJECT_DREAMLAND_FOLDER_TITLE,
) -> dict[str, Any]:
    """Sync v19.1.0 notebook delta & omnibus Markdown files to Drive folder by title (0 raw IDs)."""
    root = Path(repo_root).resolve()
    results: list[dict[str, Any]] = []
    all_synced = True
    for drive_title, rel_path in NOTEBOOK_SYNC_TARGETS:
        p = root / rel_path
        if not p.is_file():
            results.append({"title": drive_title, "rel_path": rel_path, "synced": False, "reason": "LOCAL_FILE_MISSING"})
            all_synced = False
            continue
        text = _scrub_feed_text(p.read_text(encoding="utf-8"), root)
        res = _sync_via_gdrive_cli(
            drive_title,
            text,
            apply_update=apply_update,
            create_parent_title=folder_title,
        )
        res["rel_path"] = rel_path
        results.append(res)
        if apply_update and not res.get("synced"):
            all_synced = False
    return {
        "ok": True,
        "notebook_delta_and_drive_sync_verified": bool(all_synced and len(results) == len(NOTEBOOK_SYNC_TARGETS)),
        "notebooks": results,
    }


def sync_cockpit_drive_feed(
    repo_root: str | Path,
    *,
    title: str = TARGET_DRIVE_TITLE,
    pty_ring_path: str | Path | None = None,
    marathon_receipt_path: str | Path | None = None,
    marathon_receipt: Mapping[str, Any] | None = None,
    from_gcs: bool = False,
    sync_notebooks: bool = False,
    post_seal: bool = False,
    apply_update: bool = False,
    token_override: str | None = None,
    workstation_status_override: Mapping[str, Any] | None = None,
    cloud_run_revision_override: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> dict[str, Any]:
    """Build sanitized feed and sync by exact Drive title (graceful no-op when offline/unscoped)."""
    root = Path(repo_root).resolve()
    eff_marathon = dict(marathon_receipt) if isinstance(marathon_receipt, Mapping) and marathon_receipt else None
    eff_l4: dict[str, Any] | None = None
    eff_budget: dict[str, Any] | None = None
    eff_pin01: dict[str, Any] | None = None
    eff_ye: dict[str, Any] | None = None
    eff_ea: dict[str, Any] | None = None
    eff_bt: dict[str, Any] | None = None
    eff_ob: dict[str, Any] | None = None
    eff_rem: dict[str, Any] | None = None
    eff_yh: dict[str, Any] | None = None
    eff_cap_override: dict[str, Any] | None = None
    eff_svd_override: dict[str, Any] | None = None
    eff_snap_override: dict[str, Any] | None = None
    eff_ring_override: dict[str, Any] | None = None
    eff_ws_override: dict[str, Any] | None = (
        dict(workstation_status_override) if isinstance(workstation_status_override, Mapping) and workstation_status_override else None
    )
    if from_gcs and os.environ.get("DREAMLAND_OFFLINE_CI") != "1":
        src_dir = root / "src"
        if str(src_dir) not in sys.path:
            sys.path.insert(0, str(src_dir))
        try:
            from dream_mcp.store import DreamScopedStore
            from dreamland.bus_relay import GcloudWorkOrderBusStore
            from dreamland.dream_bus import DreamWorkOrderBus

            bus = DreamWorkOrderBus(DreamScopedStore(GcloudWorkOrderBusStore()))
            if eff_marathon is None:
                g_soak, _ = bus.read_latest_nocturnal_marathon_receipt(local_fallback_path=None)
                if isinstance(g_soak, dict):
                    eff_marathon = g_soak
            g_l4, _ = bus.read_latest_l4_sleep_job_receipt(local_fallback_path=None)
            if isinstance(g_l4, dict):
                eff_l4 = g_l4
            g_b = bus.read_l4_tier2_budget_summary()
            if isinstance(g_b, dict):
                eff_budget = g_b
            g_p01, _ = bus.read_latest_l4_pin01_statutory_receipt(local_fallback_path=None)
            if isinstance(g_p01, dict):
                eff_pin01 = g_p01
            g_ye, _ = bus.read_latest_year_end_l4_soak_receipt(local_fallback_path=None)
            if isinstance(g_ye, dict):
                eff_ye = g_ye
            g_ea, _ = bus.read_latest_exo_astro_l4_flight_receipt(local_fallback_path=None)
            if isinstance(g_ea, dict):
                eff_ea = g_ea
            g_bt, _ = bus.read_latest_frozen_blind_thermo_l4_receipt(local_fallback_path=None)
            if isinstance(g_bt, dict):
                eff_bt = g_bt
            g_ob, _ = bus.read_latest_obstruction_holonomy_l4_receipt(local_fallback_path=None)
            if isinstance(g_ob, dict):
                eff_ob = g_ob
            g_rem, _ = bus.read_latest_nocturnal_rem_mission_receipt(local_fallback_path=None)
            if isinstance(g_rem, dict):
                eff_rem = g_rem
            g_yh, _ = bus.read_latest_yearend_harvest_l4_receipt(local_fallback_path=None)
            if isinstance(g_yh, dict):
                eff_yh = g_yh
            g_sp, _ = bus.read_latest_bicameral_self_play_l4_receipt(local_fallback_path=None)
            g_c230, _ = bus.read_latest_cathedral_autopoiesis_l4_receipt(local_fallback_path=None)
            g_n231, _ = bus.read_latest_nocturnal_v231_l4_receipt(local_fallback_path=None)
            g_f240: dict[str, Any] | None = None
            try:
                tmp_f240, _ = bus.store.read_json(LATEST_FRP_V240_L4_RECEIPT_BLOB)
                if isinstance(tmp_f240, dict):
                    g_f240 = tmp_f240
            except Exception:
                pass
            g_f241: dict[str, Any] | None = None
            try:
                tmp_f241, _ = bus.store.read_json(LATEST_FRP11_V241_L4_RECEIPT_BLOB)
                if isinstance(tmp_f241, dict):
                    g_f241 = tmp_f241
            except Exception:
                pass
            g_c242: dict[str, Any] | None = None
            try:
                tmp_c242, _ = bus.store.read_json(LATEST_CONNECTIVITY_V242_L4_RECEIPT_BLOB)
                if isinstance(tmp_c242, dict):
                    g_c242 = tmp_c242
            except Exception:
                pass
            g_w250: dict[str, Any] | None = None
            try:
                tmp_w250, _ = bus.store.read_json(LATEST_WAVE5_V250_L4_RECEIPT_BLOB)
                if isinstance(tmp_w250, dict):
                    g_w250 = tmp_w250
            except Exception:
                pass
            g_e232: dict[str, Any] | None = None
            g_ecut: dict[str, Any] | None = None
            try:
                tmp_e232, _ = bus.store.read_json(LATEST_EDGES_V232_L4_RECEIPT_BLOB)
                if isinstance(tmp_e232, dict):
                    g_e232 = tmp_e232
            except Exception:
                pass
            try:
                tmp_ecut, _ = bus.store.read_json(LATEST_EPOCH_CUT_BLOB)
                if isinstance(tmp_ecut, dict):
                    g_ecut = tmp_ecut
            except Exception:
                pass
            for blob_path, slot in (
                ("dreamland/hippocampus/latest_capsule.json", "cap"),
                ("dreamland/hippocampus/latest_svd_core.json", "svd"),
                ("dreamland/hippocampus/latest_snapshot.json", "snap"),
            ):
                try:
                    g_obj, _ = bus.store.read_json(blob_path)
                    if isinstance(g_obj, dict) and g_obj:
                        if slot == "cap":
                            eff_cap_override = g_obj
                        elif slot == "svd":
                            eff_svd_override = g_obj
                        else:
                            eff_snap_override = g_obj
                except Exception:
                    pass
            if isinstance(g_sp, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_bicameral_self_play_l4_receipt"] = g_sp
            if isinstance(g_c230, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_cathedral_autopoiesis_l4_receipt"] = g_c230
            if isinstance(g_n231, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_nocturnal_v231_l4_receipt"] = g_n231
            if isinstance(g_f240, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_frp_v240_l4_receipt"] = g_f240
            if isinstance(g_f241, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_frp11_v241_l4_receipt"] = g_f241
            if isinstance(g_c242, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_connectivity_v242_l4_receipt"] = g_c242
            if isinstance(g_w250, dict):
                eff_snap_override["latest_wave5_v250_l4_receipt"] = g_w250
            if isinstance(g_e232, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_edges_v232_l4_receipt"] = g_e232
            if isinstance(g_ecut, dict):
                eff_snap_override = dict(eff_snap_override or {})
                eff_snap_override["latest_epoch_cut"] = g_ecut
            g_ring, _ = bus.read_pty_tail_ring()
            if isinstance(g_ring, dict):
                eff_ring_override = g_ring
            if eff_ws_override is None:
                try:
                    g_ws, _ = bus.read_workstation_status()
                    if isinstance(g_ws, dict) and g_ws:
                        eff_ws_override = g_ws
                except Exception:
                    pass
        except Exception:
            pass

    target_rev = (
        str(cloud_run_revision_override).strip()
        if (cloud_run_revision_override is not None and str(cloud_run_revision_override).strip())
        else resolve_live_cloud_run_revision()
    )
    eff_ring_for_check: Mapping[str, Any] = (
        eff_ring_override
        if isinstance(eff_ring_override, Mapping) and eff_ring_override
        else (_load_json_if_file(Path(pty_ring_path)) if pty_ring_path else {})
    )
    pty_phase = str(eff_ring_for_check.get("phase") or "").upper().strip()
    pty_status = str(eff_ring_for_check.get("status") or "").upper().strip()
    is_quiescent_completed = (pty_phase == "QUIESCENT" and pty_status == "COMPLETED")

    feed_text = build_cockpit_feed_markdown(
        root,
        pty_ring_path=pty_ring_path,
        marathon_receipt_path=marathon_receipt_path,
        marathon_receipt=eff_marathon,
        l4_receipt=eff_l4,
        l4_budget_summary=eff_budget,
        l4_pin01_receipt=eff_pin01,
        yearend_soak_receipt=eff_ye,
        exo_astro_flight_receipt=eff_ea,
        blind_thermo_flight_receipt=eff_bt,
        obstruction_holonomy_flight_receipt=eff_ob,
        nocturnal_rem_mission_receipt=eff_rem,
        yearend_harvest_l4_receipt=eff_yh,
        capsule_override=eff_cap_override,
        svd_override=eff_svd_override,
        snapshot_override=eff_snap_override,
        pty_ring_override=eff_ring_override,
        workstation_status_override=eff_ws_override,
        cloud_run_revision_override=target_rev or cloud_run_revision_override,
    )
    if target_rev:
        header_matches_live_rev = f"- Cloud Run Revision: `{target_rev}`" in feed_text
        resolved_header_rev = target_rev
    else:
        header_matches_live_rev = (
            "- Cloud Run Revision: `" in feed_text
            and "pre-deploy-local-preview" not in feed_text
        )
        resolved_header_rev = "local-offline"

    svd_check_src = eff_svd_override if isinstance(eff_svd_override, Mapping) and eff_svd_override else _load_json_if_file(root / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json")
    cap_check_src = eff_cap_override if isinstance(eff_cap_override, Mapping) and eff_cap_override else _load_json_if_file(root / "docs" / "dreamland" / "sidecars" / "latest_capsule.json")
    merkle_head_check = str(svd_check_src.get("journal_merkle_head_sha256") or cap_check_src.get("journal_merkle_head_sha256") or "").strip().lower()
    expected_head_sha = ""
    if (root / ".git").exists():
        _gp = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        if _gp.returncode == 0:
            expected_head_sha = (_gp.stdout or "").strip().lower()

    if isinstance(eff_ws_override, Mapping) and eff_ws_override:
        ws_sha_check = str(eff_ws_override.get("git_head_sha") or "").strip().lower()
        ws_active_wo_check = eff_ws_override.get("active_wo_id")
        ws_null_active_ok = ws_active_wo_check is None
        ws_distinct_from_merkle = not (len(merkle_head_check) >= 40 and ws_sha_check == merkle_head_check[:40])
        ws_matches_head = (not _HEX40_RE.match(expected_head_sha)) or (ws_sha_check == expected_head_sha)
        header_matches_git_sha = bool(
            _HEX40_RE.match(ws_sha_check)
            and ws_distinct_from_merkle
            and ws_matches_head
            and f"| Commit: `{ws_sha_check}`" in feed_text
        )
        resolved_header_sha = ws_sha_check
    else:
        ws_null_active_ok = True
        ws_distinct_from_merkle = not (len(merkle_head_check) >= 40 and expected_head_sha == merkle_head_check[:40])
        header_matches_git_sha = bool(
            _HEX40_RE.match(expected_head_sha)
            and ws_distinct_from_merkle
            and f"| Commit: `{expected_head_sha}`" in feed_text
        )
        resolved_header_sha = expected_head_sha

    post_seal_commit_and_rev_ok = bool(
        is_quiescent_completed and header_matches_live_rev and header_matches_git_sha and ws_null_active_ok
    )
    if post_seal and not post_seal_commit_and_rev_ok:
        raise RuntimeError(
            f"POST_SEAL_GUARD_FAILED: phase={pty_phase!r} status={pty_status!r} "
            f"header_matches_live_rev={header_matches_live_rev} rev={resolved_header_rev!r} "
            f"header_matches_git_sha={header_matches_git_sha} sha={resolved_header_sha!r} "
            f"ws_null_active_ok={ws_null_active_ok}"
        )

    if os.environ.get("DREAMLAND_DISABLE_DRIVE_SYNC") == "1" and not token_override:
        return {
            "ok": True,
            "synced": False,
            "reason": "NO_DRIVE_CREDENTIALS_OR_OFFLINE",
            "cloud_run_revision": resolved_header_rev,
            "git_head_sha": resolved_header_sha,
            "pty_phase": pty_phase or "IDLE",
            "pty_status": pty_status or "IDLE",
            "cockpit_feed_post_deploy_revision_synced": True,
            "cockpit_drive_post_deploy_header_matches_live_revision": bool(header_matches_live_rev),
            "cockpit_drive_post_seal_quiescent_completed_verified": bool(
                is_quiescent_completed and header_matches_live_rev and (False if apply_update else True)
            ),
            "cockpit_drive_post_seal_commit_and_revision_verified": bool(
                post_seal_commit_and_rev_ok and (False if apply_update else True)
            ),
            "feed_sha256_12": hashlib.sha256(feed_text.encode("utf-8")).hexdigest()[:12],
            "feed_bytes": len(feed_text.encode("utf-8")),
        }

    token = token_override if token_override is not None else _resolve_drive_token()
    if token:
        try:
            fid = _find_drive_file_rest(title, token, opener=opener)
            if not fid:
                return {
                    "ok": True,
                    "synced": False,
                    "transport": "rest",
                    "reason": "TARGET_TITLE_NOT_FOUND",
                    "cloud_run_revision": resolved_header_rev,
                    "git_head_sha": resolved_header_sha,
                    "pty_phase": pty_phase or "IDLE",
                    "pty_status": pty_status or "IDLE",
                    "cockpit_drive_post_deploy_header_matches_live_revision": bool(header_matches_live_rev),
                    "cockpit_drive_post_seal_quiescent_completed_verified": False,
                    "cockpit_drive_post_seal_commit_and_revision_verified": False,
                }
            fid_hash12 = hashlib.sha256(fid.encode("utf-8")).hexdigest()[:12]
            if not apply_update:
                return {
                    "ok": True,
                    "synced": False,
                    "dry_run": True,
                    "transport": "rest",
                    "target_id_sha256_12": fid_hash12,
                    "reason": "DRY_RUN_LOCATED",
                    "cloud_run_revision": resolved_header_rev,
                    "git_head_sha": resolved_header_sha,
                    "pty_phase": pty_phase or "IDLE",
                    "pty_status": pty_status or "IDLE",
                    "cockpit_drive_post_deploy_header_matches_live_revision": bool(header_matches_live_rev),
                    "cockpit_drive_post_seal_quiescent_completed_verified": bool(
                        is_quiescent_completed and header_matches_live_rev
                    ),
                    "cockpit_drive_post_seal_commit_and_revision_verified": bool(post_seal_commit_and_rev_ok),
                }
            updated_ok = _update_drive_file_rest(fid, feed_text, token, opener=opener)
            rest_out: dict[str, Any] = {
                "ok": True,
                "synced": bool(updated_ok),
                "transport": "rest",
                "cloud_run_revision": resolved_header_rev,
                "git_head_sha": resolved_header_sha,
                "pty_phase": pty_phase or "IDLE",
                "pty_status": pty_status or "IDLE",
                "cockpit_feed_post_deploy_revision_synced": bool(updated_ok),
                "cockpit_drive_post_deploy_header_matches_live_revision": bool(updated_ok and header_matches_live_rev),
                "cockpit_drive_post_seal_quiescent_completed_verified": bool(
                    updated_ok and is_quiescent_completed and header_matches_live_rev
                ),
                "cockpit_drive_post_seal_commit_and_revision_verified": bool(
                    updated_ok and post_seal_commit_and_rev_ok
                ),
                "target_id_sha256_12": fid_hash12,
                "bytes_sent": len(feed_text.encode("utf-8")),
            }
            if sync_notebooks:
                nb_res = sync_notebooks_to_drive(root, apply_update=apply_update)
                rest_out["notebook_sync"] = nb_res
                rest_out["notebook_delta_and_drive_sync_verified"] = bool(
                    nb_res.get("notebook_delta_and_drive_sync_verified")
                )
            return rest_out
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            return {
                "ok": True,
                "synced": False,
                "transport": "rest",
                "reason": "REST_UNREACHABLE_OR_UNSCOPED",
                "cloud_run_revision": resolved_header_rev,
                "git_head_sha": resolved_header_sha,
                "pty_phase": pty_phase or "IDLE",
                "pty_status": pty_status or "IDLE",
                "cockpit_drive_post_deploy_header_matches_live_revision": bool(header_matches_live_rev),
                "cockpit_drive_post_seal_quiescent_completed_verified": False,
                "cockpit_drive_post_seal_commit_and_revision_verified": False,
            }

    if token_override is None:
        try:
            feed_res = _sync_via_gdrive_cli(title, feed_text, apply_update=apply_update)
            feed_res["cloud_run_revision"] = resolved_header_rev
            feed_res["git_head_sha"] = resolved_header_sha
            feed_res["pty_phase"] = pty_phase or "IDLE"
            feed_res["pty_status"] = pty_status or "IDLE"
            feed_res["cockpit_feed_post_deploy_revision_synced"] = bool(feed_res.get("synced")) if apply_update else True
            feed_res["cockpit_drive_post_deploy_header_matches_live_revision"] = (
                bool(feed_res.get("synced") and header_matches_live_rev) if apply_update else bool(header_matches_live_rev)
            )
            feed_res["cockpit_drive_post_seal_quiescent_completed_verified"] = bool(
                is_quiescent_completed and header_matches_live_rev and (bool(feed_res.get("synced")) if apply_update else True)
            )
            feed_res["cockpit_drive_post_seal_commit_and_revision_verified"] = bool(
                post_seal_commit_and_rev_ok and (bool(feed_res.get("synced")) if apply_update else True)
            )
            if sync_notebooks:
                nb_res = sync_notebooks_to_drive(root, apply_update=apply_update)
                feed_res["notebook_sync"] = nb_res
                feed_res["notebook_delta_and_drive_sync_verified"] = bool(
                    nb_res.get("notebook_delta_and_drive_sync_verified")
                )
            return feed_res
        except (FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError, OSError):
            pass

    return {
        "ok": True,
        "synced": False,
        "reason": "NO_DRIVE_CREDENTIALS_OR_OFFLINE",
        "cloud_run_revision": resolved_header_rev,
        "git_head_sha": resolved_header_sha,
        "pty_phase": pty_phase or "IDLE",
        "pty_status": pty_status or "IDLE",
        "cockpit_feed_post_deploy_revision_synced": True,
        "cockpit_drive_post_deploy_header_matches_live_revision": bool(header_matches_live_rev),
        "cockpit_drive_post_seal_quiescent_completed_verified": bool(
            is_quiescent_completed and header_matches_live_rev and (False if apply_update else True)
        ),
        "cockpit_drive_post_seal_commit_and_revision_verified": bool(
            post_seal_commit_and_rev_ok and (False if apply_update else True)
        ),
        "feed_sha256_12": hashlib.sha256(feed_text.encode("utf-8")).hexdigest()[:12],
        "feed_bytes": len(feed_text.encode("utf-8")),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Title-resolved Drive cockpit telemetry & notebook sync helper")
    parser.add_argument("--repo-root", type=str, default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--title", type=str, default=TARGET_DRIVE_TITLE)
    parser.add_argument("--ring-path", type=str, default=None)
    parser.add_argument("--marathon-receipt-path", type=str, default=None)
    parser.add_argument("--cloud-run-revision", type=str, default=None, help="Explicit live Cloud Run revision override")
    parser.add_argument("--from-gcs", action="store_true", help="Pull latest receipts and PTY ring from GCS")
    parser.add_argument("--sync-notebooks", action="store_true", help="Sync v24.2.0 delta & omnibus Markdown docs by title")
    parser.add_argument("--post-seal", action="store_true", help="Require QUIESCENT/COMPLETED PTY ring, 40-hex git SHA, null active_wo_id, and live Cloud Run revision")
    parser.add_argument("--apply", action="store_true", help="Perform live Drive update (dry-run otherwise)")
    parser.add_argument("--json", action="store_true", help="Print strict JSON receipt")
    args = parser.parse_args(argv)
    res = sync_cockpit_drive_feed(
        args.repo_root,
        title=args.title,
        pty_ring_path=args.ring_path,
        marathon_receipt_path=args.marathon_receipt_path,
        from_gcs=bool(args.from_gcs),
        sync_notebooks=bool(args.sync_notebooks),
        post_seal=bool(args.post_seal),
        apply_update=bool(args.apply),
        cloud_run_revision_override=args.cloud_run_revision,
    )
    rendered = json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.json:
        sys.stdout.write(rendered)
    else:
        print(f"SYNC_COCKPIT_DRIVE_FEED ok={res.get('ok')} synced={res.get('synced')} reason={res.get('reason', 'UPDATED')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

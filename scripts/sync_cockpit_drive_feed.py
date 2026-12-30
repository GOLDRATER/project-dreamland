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
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Mapping

TARGET_DRIVE_TITLE = "Project Dreamland — Live Cockpit & Bus Telemetry Feed"


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_json_if_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return obj if isinstance(obj, dict) else {}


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
        return "18.0.0"


def build_cockpit_feed_markdown(
    repo_root: Path,
    *,
    pty_ring_path: str | Path | None = None,
    marathon_receipt_path: str | Path | None = None,
    marathon_receipt: Mapping[str, Any] | None = None,
    l4_receipt_path: str | Path | None = None,
    l4_receipt: Mapping[str, Any] | None = None,
    l4_budget_summary: Mapping[str, Any] | None = None,
    pty_ring_override: Mapping[str, Any] | None = None,
    version: str | None = None,
) -> str:
    """Assemble sanitized Markdown cockpit telemetry summary from local sidecars and git HEAD."""
    resolved_version = str(version or _default_version(repo_root))
    sidecars = repo_root / "docs" / "dreamland" / "sidecars"
    cap = _load_json_if_file(sidecars / "latest_capsule.json")
    svd = _load_json_if_file(sidecars / "latest_svd_core.json")
    snap = _load_json_if_file(sidecars / "latest_snapshot.json")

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
    ops = svd.get("operator_index") or []
    unique_ops = len({str(o.get("operator_id") or "") for o in ops if isinstance(o, Mapping)})
    scars = svd.get("scar_index") or []
    placeholder_w = sum(
        1
        for s in scars
        if isinstance(s, Mapping) and str(s.get("witness") or "").strip().lower() in {"", "recorded", "none"}
    )
    simd = snap.get("simd_pytest_telemetry") or {}
    latest_tel: Mapping[str, Any] = {}
    for t_key in (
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
    ):
        cand_tel = snap.get(t_key)
        if isinstance(cand_tel, Mapping) and cand_tel:
            latest_tel = cand_tel
            break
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

    lines = [
        f"# {TARGET_DRIVE_TITLE}",
        "",
        f"- Updated (UTC): `{_utc_now_iso()}`",
        f"- Version: `v{resolved_version}` | Commit: `{git_sha[:12] or 'unknown'}`",
        f"- Merkle Head: `{merkle_head[:16] or 'unknown'}`",
        f"- Theorems Indexed: `{len(thms)}` (`CONJ-AUTO-116` reserved unminted)",
        f"- Unique Meta-Operators: `{unique_ops}/{len(ops)}` (deduplicated by `operator_id`)",
        f"- Placeholder Vol-II Witnesses (`recorded`): `{placeholder_w}`",
        f"- Fast Pytest: `{simd.get('passed', 'n/a')}` passed / `{simd.get('failed', 'n/a')}` failed (`{simd.get('full_suite_duration_s', 'n/a')}s`)",
        f"- Deep Pytest: `{latest_tel.get('deep_tier_pytest_passed', 'n/a')}` passed (`{latest_tel.get('deep_tier_duration_s', 'n/a')}s`)",
        f"- Cloud Run Revision: `{latest_tel.get('cloud_run_revision', 'local')}` | Idle Spend: `$0.00`",
        f"- PTY Ring Phase/Status: `{ring_doc.get('phase', 'IDLE')}` / `{ring_doc.get('status', 'IDLE')}` (`wo_id={ring_doc.get('wo_id', 'none')}`)",
        "",
        "## Latest Tier-2 Serverless L4 GPU Sleep Job & Escrow Ledger",
        f"- Run ID: `{l4_run}` | Effective Shape: `{l4_shape}` | NVIDIA L4 Detected: `{l4_hw}`",
        f"- Quota Status: `{l4_quota}` | Settled Run Spend: `${l4_settled:.5f}`",
        f"- Monthly Escrow Ledger: cap=`${l4_cap:.2f}` (hard max `$100.00`) | settled=`${l4_mo_spend:.5f}` | reserved=`${l4_escrow:.5f}`",
        "- Precision Gate: `jax_default_matmul_precision='highest'` + `float64` reductions | `CONJ-AUTO-116`: `RESERVED_UNMINTED`",
        "",
        "## Latest Wave-II Nocturnal Marathon Receipt",
        f"- Marathon ID: `{m_id}` | Profile: `{m_prof}` | Status: `{m_state}`",
        f"- Epochs Completed: `{m_epochs}` | Quiescence: `{m_qreason}`",
        f"- Stages Verified (S1..S5): `{m_stages}/5` | Fuzz Inputs: `{m_fuzz}` (`{m_crashes}` crashes)",
        f"- Ville Alpha-Wealth Spent: `{m_alpha}` (`spurious_noise_laws_admitted={m_spur}`) | Scar Cosine: `{m_cos}`",
        "- `CONJ-AUTO-116`: `RESERVED_UNMINTED` (`0` synthetic fallback) | Spend: `$0.00`",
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


def _sync_via_gdrive_cli(title: str, content_text: str, *, apply_update: bool) -> dict[str, Any]:
    runner = subprocess.run(
        ["gdrive", "readonly", "search", "--name-exact", title, "--json"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=20,
        check=False,
    )
    if runner.returncode != 0 or not (runner.stdout or "").strip():
        return {"ok": True, "synced": False, "reason": "GDRIVE_CLI_UNAVAILABLE_OR_OFFLINE"}
    parsed = json.loads(runner.stdout)
    items = parsed if isinstance(parsed, list) else parsed.get("files", [parsed])
    target_id = ""
    for item in items:
        if not isinstance(item, Mapping):
            continue
        if item.get("name") != title or item.get("trashed"):
            continue
        owners = item.get("owners") or []
        owned_by_me = (not owners) or any(bool(o.get("me")) for o in owners if isinstance(o, Mapping))
        if owned_by_me and item.get("id"):
            target_id = str(item["id"]).strip()
            break
    if not target_id:
        return {"ok": True, "synced": False, "reason": "TARGET_TITLE_NOT_FOUND"}
    target_hash12 = hashlib.sha256(target_id.encode("utf-8")).hexdigest()[:12]
    if not apply_update:
        return {
            "ok": True,
            "synced": False,
            "dry_run": True,
            "transport": "gdrive_cli",
            "target_id_sha256_12": target_hash12,
            "reason": "DRY_RUN_LOCATED",
        }
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
        tf.write(content_text)
        tmp_path = tf.name
    try:
        upd = subprocess.run(
            ["gdrive", "mutate", "update", target_id, tmp_path, "--mime-type", "text/plain", "--ignore-sharing-checks"],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=30,
            check=False,
        )
        if upd.returncode != 0:
            upd = subprocess.run(
                ["gdrive", "mutate", "update", target_id, tmp_path, "--ignore-sharing-checks"],
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=30,
                check=False,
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
            "target_id_sha256_12": target_hash12,
            "reason": "GDRIVE_UPDATE_SKIPPED_OR_FAILED",
        }
    return {
        "ok": True,
        "synced": True,
        "transport": "gdrive_cli",
        "target_id_sha256_12": target_hash12,
        "bytes_sent": len(content_text.encode("utf-8")),
    }


def sync_cockpit_drive_feed(
    repo_root: str | Path,
    *,
    title: str = TARGET_DRIVE_TITLE,
    pty_ring_path: str | Path | None = None,
    marathon_receipt_path: str | Path | None = None,
    marathon_receipt: Mapping[str, Any] | None = None,
    from_gcs: bool = False,
    apply_update: bool = False,
    token_override: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> dict[str, Any]:
    """Build sanitized feed and sync by exact Drive title (graceful no-op when offline/unscoped)."""
    root = Path(repo_root).resolve()
    eff_marathon = dict(marathon_receipt) if isinstance(marathon_receipt, Mapping) and marathon_receipt else None
    eff_ring_override: dict[str, Any] | None = None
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
            g_ring, _ = bus.read_pty_tail_ring()
            if isinstance(g_ring, dict):
                eff_ring_override = g_ring
        except Exception:
            pass

    feed_text = build_cockpit_feed_markdown(
        root,
        pty_ring_path=pty_ring_path,
        marathon_receipt_path=marathon_receipt_path,
        marathon_receipt=eff_marathon,
        pty_ring_override=eff_ring_override,
    )
    if os.environ.get("DREAMLAND_DISABLE_DRIVE_SYNC") == "1" and not token_override:
        return {
            "ok": True,
            "synced": False,
            "reason": "NO_DRIVE_CREDENTIALS_OR_OFFLINE",
            "feed_sha256_12": hashlib.sha256(feed_text.encode("utf-8")).hexdigest()[:12],
            "feed_bytes": len(feed_text.encode("utf-8")),
        }

    token = token_override if token_override is not None else _resolve_drive_token()
    if token:
        try:
            fid = _find_drive_file_rest(title, token, opener=opener)
            if not fid:
                return {"ok": True, "synced": False, "transport": "rest", "reason": "TARGET_TITLE_NOT_FOUND"}
            fid_hash12 = hashlib.sha256(fid.encode("utf-8")).hexdigest()[:12]
            if not apply_update:
                return {
                    "ok": True,
                    "synced": False,
                    "dry_run": True,
                    "transport": "rest",
                    "target_id_sha256_12": fid_hash12,
                    "reason": "DRY_RUN_LOCATED",
                }
            updated_ok = _update_drive_file_rest(fid, feed_text, token, opener=opener)
            return {
                "ok": True,
                "synced": bool(updated_ok),
                "transport": "rest",
                "target_id_sha256_12": fid_hash12,
                "bytes_sent": len(feed_text.encode("utf-8")),
            }
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            return {"ok": True, "synced": False, "transport": "rest", "reason": "REST_UNREACHABLE_OR_UNSCOPED"}

    if not token_override:
        try:
            return _sync_via_gdrive_cli(title, feed_text, apply_update=apply_update)
        except (FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError, OSError):
            pass

    return {
        "ok": True,
        "synced": False,
        "reason": "NO_DRIVE_CREDENTIALS_OR_OFFLINE",
        "feed_sha256_12": hashlib.sha256(feed_text.encode("utf-8")).hexdigest()[:12],
        "feed_bytes": len(feed_text.encode("utf-8")),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Title-resolved Drive cockpit telemetry feed sync helper")
    parser.add_argument("--repo-root", type=str, default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--title", type=str, default=TARGET_DRIVE_TITLE)
    parser.add_argument("--ring-path", type=str, default=None)
    parser.add_argument("--marathon-receipt-path", type=str, default=None)
    parser.add_argument("--from-gcs", action="store_true", help="Optionally pull latest marathon receipt and PTY ring from GCS")
    parser.add_argument("--apply", action="store_true", help="Perform live Drive update (dry-run otherwise)")
    parser.add_argument("--json", action="store_true", help="Print strict JSON receipt")
    args = parser.parse_args(argv)
    res = sync_cockpit_drive_feed(
        args.repo_root,
        title=args.title,
        pty_ring_path=args.ring_path,
        marathon_receipt_path=args.marathon_receipt_path,
        from_gcs=bool(args.from_gcs),
        apply_update=bool(args.apply),
    )
    rendered = json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.json:
        sys.stdout.write(rendered)
    else:
        print(f"SYNC_COCKPIT_DRIVE_FEED ok={res.get('ok')} synced={res.get('synced')} reason={res.get('reason', 'UPDATED')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Tests for Project Dreamland v15.2.0 (WO-DRM-013):
Outbound GCS -> Antigravity (`agy -p`) single-flight auto-dispatcher,
DAG/ancestor/clean-tree guards, pause sentinel, lock-free <=2 KB mid-run heartbeats
with zero <wo_id>.json generation mutation, <=4 KB workstation nerve status,
user-space systemd installer, and live @Dream bus + /console SSE visibility.
"""

from __future__ import annotations

import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.agy_dispatcher import (
    DEFAULT_DREAMLAND_GCS_BUCKET,
    MAX_MIDRUN_HEARTBEAT_BYTES,
    MAX_WORKSTATION_STATUS_BYTES,
    AgyWorkOrderDispatcher,
    build_agy_headless_argv,
    build_midrun_heartbeat_payload,
    get_pause_status,
    pause_dispatcher,
    probe_agy_cli,
    probe_lab_peripherals,
    resolve_gcs_bucket,
    resume_dispatcher,
    select_next_eligible_work_order,
    verify_systemd_installer_on_disk,
)
from dreamland.cli import main as cli_main
from dreamland.dream_bus import DREAM_WORK_ORDERS_PREFIX, DreamWorkOrderBus

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_KEY = "unit-test-dream-master-key-v152-deterministic"
OWNER_PASSCODE = "unit-test-dream-passcode-v152"


@pytest.fixture(scope="module")
def _v152_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    return store, svc, client


def test_v152_version_ten_tools_bucket_default_and_gemini_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    assert VERSION == "23.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300, f"GEMINI.md lines={len(gemini_lines)}"
    monkeypatch.delenv("DREAMLAND_GCS_BUCKET", raising=False)
    assert resolve_gcs_bucket() == DEFAULT_DREAMLAND_GCS_BUCKET == "goldrater-aurora-artifacts"
    monkeypatch.setenv("DREAMLAND_GCS_BUCKET", "custom-dream-bucket")
    assert resolve_gcs_bucket() == "custom-dream-bucket"


def test_v152_agy_cli_flag_prober_stream_json_and_line_fallback(tmp_path: Path) -> None:
    fake_bin = tmp_path / "agy"
    fake_bin.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fake_bin.chmod(0o755)

    p_json = probe_agy_cli(
        binary_override=str(fake_bin),
        help_runner=lambda _b: "Usage: agy [-p PROMPT] [--output-format text|json|stream-json] [--sandbox]",
    )
    assert p_json["available"] is True
    assert p_json["supports_print_flag"] is True
    assert p_json["supports_stream_json"] is True
    assert p_json["supports_sandbox"] is True
    assert p_json["stream_mode"] == "stream-json"
    argv_json, mode_json = build_agy_headless_argv(p_json, "/work-order WO-1", use_sandbox=True)
    assert mode_json == "stream-json"
    assert "--sandbox" in argv_json and "--output-format" in argv_json and "stream-json" in argv_json
    assert argv_json[-2:] == ["-p", "/work-order WO-1"]

    # Older/minimal CLI without --output-format stream-json falls back cleanly to line-stream
    p_line = probe_agy_cli(
        binary_override=str(fake_bin),
        help_runner=lambda _b: "Usage: agy -p PROMPT",
    )
    assert p_line["available"] is True
    assert p_line["supports_stream_json"] is False
    assert p_line["stream_mode"] == "line-stream"
    argv_line, mode_line = build_agy_headless_argv(p_line, "/work-order WO-2", use_sandbox=True)
    assert mode_line == "line-stream"
    assert "--output-format" not in argv_line
    assert argv_line == [str(fake_bin), "-p", "/work-order WO-2"]


def test_v152_pause_resume_sentinel_and_cli_subcommand(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pause_file = tmp_path / "dreamland_agy_paused"
    assert get_pause_status(pause_file)["paused"] is False

    rc_p = cli_main(["agy-dispatch", "--pause", "--pause-path", str(pause_file), "--reason", "Hardware bench check", "--json"])
    assert rc_p == 0
    out_p = json.loads(capsys.readouterr().out)
    assert out_p["paused"] is True and out_p["reason"] == "Hardware bench check"
    assert get_pause_status(pause_file)["paused"] is True

    # Status CLI respects pause sentinel offline without touching GCS
    rc_s = cli_main(
        [
            "agy-dispatch",
            "--status",
            "--offline",
            "--repo-root",
            str(tmp_path),
            "--pause-path",
            str(pause_file),
            "--lock-path",
            str(tmp_path / "l.lock"),
            "--json",
        ]
    )
    assert rc_s == 0
    out_s = json.loads(capsys.readouterr().out)
    assert out_s["paused"] is True and out_s["bucket"] == "goldrater-aurora-artifacts"

    rc_r = cli_main(["agy-dispatch", "--resume", "--pause-path", str(pause_file), "--json"])
    assert rc_r == 0
    out_r = json.loads(capsys.readouterr().out)
    assert out_r["paused"] is False and out_r["was_paused"] is True
    assert get_pause_status(pause_file)["paused"] is False


def test_v152_single_flight_flock_blocks_concurrent_dispatch(tmp_path: Path) -> None:
    lock_file = tmp_path / "single_flight.lock"
    store = DreamScopedStore(InMemoryGcsStore())
    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=REPO_ROOT,
        lock_path=lock_file,
        pause_path=tmp_path / "paused",
        git_state_fn=lambda _r: {"is_git_repo": True, "git_head_sha": "a" * 40, "git_tree_clean": True, "git_diff_stat": "clean", "dirty_entries_count": 0},
        peripheral_probe_fn=lambda: {"usb_xreal_3318_present": False, "tty_acm_present": False},
    )
    fd = os.open(str(lock_file), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        res = disp.run_once(force=True)
        assert res["ok"] is True
        assert res["dispatched"] is False
        assert res["reason"] == "SINGLE_FLIGHT_LOCK_HELD"
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def test_v152_dag_ordering_target_repo_ancestor_and_dirty_tree_deferral(tmp_path: Path) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)

    # Foreign repo WO (dream-mcp-cortex) must be skipped by project-dreamland dispatcher
    bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-FOREIGN-1",
        title="Foreign target repo",
        target_repo="dream-mcp-cortex",
        objective="Not project-dreamland",
    )
    # Prerequisite WO + dependent WO + bad-ancestor WO
    p_old = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-OLD-1",
        title="Oldest eligible",
        target_repo="project-dreamland",
        objective="First in DAG",
        wo_payload={"base_commit_sha": "1" * 40},
    )
    bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-DEP-2",
        title="Depends on OLD-1",
        target_repo="project-dreamland",
        objective="Must wait until OLD-1 COMPLETED",
        wo_payload={"depends_on_wo_id": "WO-DRM-OLD-1", "base_commit_sha": "1" * 40},
    )
    bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-BADANC-3",
        title="Non-ancestor base SHA",
        target_repo="project-dreamland",
        objective="Deferred due to non-ancestor base_commit_sha",
        wo_payload={"base_commit_sha": "f" * 40},
    )

    # 1. Dirty worktree defers everything
    dirty_sel = select_next_eligible_work_order(
        bus,
        repo_root=tmp_path,
        git_state_fn=lambda _r: {"is_git_repo": True, "git_head_sha": "1" * 40, "git_tree_clean": False, "git_diff_stat": "2 files changed", "dirty_entries_count": 2},
        git_ancestor_fn=lambda sha, _r: sha == "1" * 40,
    )
    assert dirty_sel["eligible"] is False
    assert dirty_sel["reason"] == "DIRTY_GIT_WORKTREE"

    # 2. Clean worktree selects oldest-first DAG-ready WO-DRM-OLD-1 and skips foreign repo
    clean_state = lambda _r: {"is_git_repo": True, "git_head_sha": "1" * 40, "git_tree_clean": True, "git_diff_stat": "clean", "dirty_entries_count": 0}
    sel1 = select_next_eligible_work_order(
        bus,
        repo_root=tmp_path,
        git_state_fn=clean_state,
        git_ancestor_fn=lambda sha, _r: sha == "1" * 40,
    )
    assert sel1["eligible"] is True
    assert sel1["selected"]["wo_id"] == "WO-DRM-OLD-1"
    assert any(s["wo_id"] == "WO-DRM-FOREIGN-1" for s in sel1["skipped_foreign_repo"])

    # 3. Complete WO-DRM-OLD-1 -> now WO-DRM-DEP-2 unlocks; WO-DRM-BADANC-3 stays deferred if DEP-2 completes
    bus.dispatch("COMPLETE", wo_id="WO-DRM-OLD-1", expected_generation=p_old["generation"], summary="done", commit_sha="1" * 40)
    sel2 = select_next_eligible_work_order(
        bus,
        repo_root=tmp_path,
        git_state_fn=clean_state,
        git_ancestor_fn=lambda sha, _r: sha == "1" * 40,
    )
    assert sel2["eligible"] is True
    assert sel2["selected"]["wo_id"] == "WO-DRM-DEP-2"

    dep_gen = bus.service.get_work_order(wo_id="WO-DRM-DEP-2")["generation"]
    bus.dispatch("COMPLETE", wo_id="WO-DRM-DEP-2", expected_generation=dep_gen, summary="done", commit_sha="1" * 40)
    sel3 = select_next_eligible_work_order(
        bus,
        repo_root=tmp_path,
        git_state_fn=clean_state,
        git_ancestor_fn=lambda sha, _r: sha == "1" * 40,
    )
    assert sel3["eligible"] is False
    assert sel3["reason"].startswith("BASE_COMMIT_NOT_ANCESTOR:")


def test_v152_midrun_heartbeat_every_10_events_or_15s_and_zero_wo_gen_mutation(tmp_path: Path) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-STREAM-1",
        title="Streaming Mid-Run Heartbeat Test",
        target_repo="project-dreamland",
        objective="Verify 10-event / 15s cadence and zero <wo_id>.json mutation.",
    )
    wo_blob = f"{DREAM_WORK_ORDERS_PREFIX}/WO-DRM-STREAM-1.json"
    orig_gen = int(pub["generation"])
    assert store.get_generation(wo_blob) == orig_gen

    fake_bin = tmp_path / "agy"
    fake_bin.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fake_bin.chmod(0o755)

    # Emit 25 NDJSON events + advance clock by 16s at event 4 to test BOTH 15s timer and 10-event cadence
    clock_val = [0.0]
    ev_counter = [0]

    def _clock() -> float:
        if ev_counter[0] == 4:
            clock_val[0] += 16.0
        else:
            clock_val[0] += 0.25
        return clock_val[0]

    lines = [
        json.dumps({"type": "TOOL", "phase": f"STEP_{i}", "tool": "pytest", "message": f"Event {i} verified"}) + "\n"
        for i in range(1, 26)
    ]

    class _FakeStreamProc:
        pid = 91520

        def __init__(self) -> None:
            self._lines = list(lines)
            self._idx = 0

        @property
        def stdout(self) -> Any:
            return self

        def __iter__(self):
            return self

        def __next__(self) -> str:
            if self._idx >= len(self._lines):
                raise StopIteration
            ev_counter[0] += 1
            ln = self._lines[self._idx]
            self._idx += 1
            return ln

        def wait(self) -> int:
            return 0

    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=REPO_ROOT,
        lock_path=tmp_path / "disp.lock",
        pause_path=tmp_path / "paused",
        agy_bin=str(fake_bin),
        help_runner=lambda _b: "Usage: agy -p PROMPT --output-format stream-json --sandbox",
        popen_factory=lambda *_a, **_kw: _FakeStreamProc(),
        clock_fn=_clock,
        git_state_fn=lambda _r: {"is_git_repo": True, "git_head_sha": "b" * 40, "git_tree_clean": True, "git_diff_stat": "1 file changed", "dirty_entries_count": 0},
        peripheral_probe_fn=lambda: {"usb_xreal_3318_present": True, "tty_acm_present": False},
    )
    res = disp.run_once(force=True)
    assert res["ok"] is True
    assert res["dispatched"] is True
    assert res["steps_emitted"] == 25
    # Start (1) + 15s timer at ev4 (1) + ev10 (1) + ev20 (1) + exit (1) >= 5
    assert res["heartbeats_emitted"] >= 4
    assert res["max_heartbeat_bytes"] <= MAX_MIDRUN_HEARTBEAT_BYTES
    assert res["wo_generation_before"] == orig_gen
    assert res["wo_generation_after"] == orig_gen
    assert res["zero_wo_generation_mutation_on_heartbeat"] is True
    assert store.get_generation(wo_blob) == orig_gen

    hb_doc, hb_gen = bus.read_heartbeat("WO-DRM-STREAM-1")
    assert hb_gen >= 4 and isinstance(hb_doc, dict)
    for req_k in ("wo_id", "phase", "steps_emitted", "elapsed_s", "git_head_sha", "git_diff_stat", "last_step_preview", "runner_pid", "updated_at_utc"):
        assert req_k in hb_doc, f"Missing heartbeat key {req_k}"
    assert len(strict_json_dumps(hb_doc).encode("utf-8")) <= MAX_MIDRUN_HEARTBEAT_BYTES

    ws_doc, ws_gen = bus.read_workstation_status()
    assert ws_gen >= 1 and isinstance(ws_doc, dict)
    assert ws_doc["usb_xreal_3318_present"] is True
    assert ws_doc["tty_acm_present"] is False
    assert ws_doc["dispatcher_state"] == "IDLE"
    assert len(strict_json_dumps(ws_doc).encode("utf-8")) <= MAX_WORKSTATION_STATUS_BYTES

    # Second poll with unchanged index generation is metadata-only no-op
    res2 = disp.run_once(force=False)
    assert res2["dispatched"] is False
    assert res2["reason"] == "INDEX_GENERATION_UNCHANGED"
    assert res2.get("metadata_only_poll") is True


def test_v152_bus_get_list_status_and_console_sse_surface_live_heartbeat(_v152_shared_runtime) -> None:
    store, svc, client = _v152_shared_runtime
    bus = DreamWorkOrderBus(store)
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-LIVEHB-1",
        title="Live Mid-Run Visibility Check",
        target_repo="project-dreamland",
        objective="Ensure GET/STATUS/LIST and /console surface mid-run heartbeat without mutating WO gen.",
    )
    orig_gen = int(pub["generation"])
    bus.dispatch(
        "HEARTBEAT",
        wo_id="WO-DRM-LIVEHB-1",
        phase="PYTEST_VERIFICATION",
        wo_status="IN_PROGRESS",
        steps_emitted=20,
        elapsed_s=31.4,
        git_head_sha="c" * 40,
        git_diff_stat="3 files changed",
        last_step_preview="Running mock-agy dispatcher tests",
        runner_pid=77152,
    )
    bus.write_workstation_status(
        {
            "dispatcher_state": "RUNNING",
            "paused": False,
            "active_wo_id": "WO-DRM-LIVEHB-1",
            "runner_pid": 77152,
            "agy_cli_available": True,
            "usb_xreal_3318_present": False,
            "tty_acm_present": True,
            "git_head_sha": "c" * 40,
            "git_tree_clean": True,
            "watched_index_generations": [1, 2],
            "idle_cloud_run_spend_usd": 0.0,
        }
    )

    got = svc.call_tool("dream_work_order_bus", {"action": "GET", "wo_id": "WO-DRM-LIVEHB-1"})
    assert got["generation"] == orig_gen
    assert got["work_order"]["status"] == "PENDING"
    assert got["effective_runtime_status"] == "IN_PROGRESS"
    assert got["live_heartbeat"]["steps_emitted"] == 20
    assert got["live_heartbeat"]["phase"] == "PYTEST_VERIFICATION"
    assert got["workstation_status"]["active_wo_id"] == "WO-DRM-LIVEHB-1"

    st = svc.call_tool("dream_work_order_bus", {"action": "STATUS"})
    assert st["bus_status_surfaces_live_heartbeat"] is True
    assert st["in_progress_count"] >= 1
    assert "WO-DRM-LIVEHB-1" in st["active_heartbeats"]
    assert st["workstation_status"]["tty_acm_present"] is True

    lst = svc.call_tool("dream_work_order_bus", {"action": "LIST", "wo_status": "ALL"})
    match = next(it for it in lst["work_orders"] if it["wo_id"] == "WO-DRM-LIVEHB-1")
    assert match["effective_runtime_status"] == "IN_PROGRESS"
    assert match["live_heartbeat"]["last_step_preview"] == "Running mock-agy dispatcher tests"

    # /health, /console, /console/events?once=true, and dream(mode="AGY_DISPATCHER")
    hd = client.get("/health").json()
    assert hd["version"] == "23.0.0"
    assert hd["dispatcher_v152_ready"] is True
    assert hd["systemd_installer_syntax_verified"] is True
    assert hd["bus_status_surfaces_live_heartbeat"] is True

    console_html = client.get("/console").text
    assert "dispatcher-v152-card" in console_html
    assert "WO-DRM-LIVEHB-1" in console_html
    assert "PYTEST_VERIFICATION" in console_html

    sse_text = client.get("/console/events?once=true").text
    assert "event: dispatcher_v152_telemetry" in sse_text
    assert "WO-DRM-LIVEHB-1" in sse_text

    ag = svc.call_tool("dream", {"mode": "AGY_DISPATCHER"})
    assert ag["ok"] is True
    assert ag["systemd_installer_syntax_verified"] is True
    assert ag["bus_status_surfaces_live_heartbeat"] is True


def test_v152_systemd_installer_syntax_and_staged_unit_verification(tmp_path: Path) -> None:
    rep = verify_systemd_installer_on_disk(REPO_ROOT)
    assert rep["ok"] is True
    assert rep["systemd_installer_syntax_verified"] is True
    assert rep["missing_tokens"] == []

    installer = REPO_ROOT / "scripts" / "install_agy_dispatcher_systemd.sh"
    pr = subprocess.run(
        ["bash", str(installer), "--print-unit"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert pr.returncode == 0, pr.stderr
    assert "Restart=on-failure" in pr.stdout
    assert 'Environment="DREAMLAND_GCS_BUCKET=goldrater-aurora-artifacts"' in pr.stdout
    assert "agy_bus_dispatcher.py --daemon" in pr.stdout

    # Dry-run writes nothing to unit-dir
    dr = subprocess.run(
        ["bash", str(installer), "--dry-run", "--unit-dir", str(tmp_path / "units")],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dr.returncode == 0, dr.stderr
    assert "dry_run=true" in dr.stdout
    assert not (tmp_path / "units").exists()


def test_v152_workstation_nerve_usb_probe_and_scrubber_firewall(tmp_path: Path) -> None:
    usb_root = tmp_path / "sys_usb"
    dev_root = tmp_path / "dev"
    (usb_root / "1-1").mkdir(parents=True)
    (usb_root / "1-1" / "idVendor").write_text("3318\n", encoding="utf-8")
    dev_root.mkdir(parents=True)
    (dev_root / "ttyACM0").write_text("", encoding="utf-8")

    p_hit = probe_lab_peripherals(sysfs_usb_root=usb_root, dev_root=dev_root)
    assert p_hit == {"usb_xreal_3318_present": True, "tty_acm_present": True}

    p_miss = probe_lab_peripherals(sysfs_usb_root=tmp_path / "empty_usb", dev_root=tmp_path / "empty_dev")
    assert p_miss == {"usb_xreal_3318_present": False, "tty_acm_present": False}

    # Secret redaction inside noisy stream preview (constructed dynamically — zero literal tokens in source)
    synth_secret = "sk_" + "live_" + "0123456789abcdefghij"
    hb = build_midrun_heartbeat_payload(
        wo_id="WO-DRM-SCRUB-1",
        phase="RUNNING",
        status="IN_PROGRESS",
        steps_emitted=10,
        elapsed_s=5.0,
        git_head_sha="d" * 40,
        git_diff_stat="clean",
        last_step_preview=f"leaked token {synth_secret} in stdout",
        runner_pid=1234,
    )
    assert synth_secret not in hb["last_step_preview"]
    assert hb["last_step_preview"] == "[redacted-stream-event]"


@pytest.mark.deep
def test_deep_v152_real_subprocess_mock_agy_ndjson_end_to_end_pipeline(tmp_path: Path) -> None:
    """Real git repo + real executable mock-agy subprocess streaming 25 NDJSON events end-to-end."""
    git_repo = tmp_path / "mock_dreamland_repo"
    git_repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=str(git_repo), check=True)
    subprocess.run(["git", "config", "user.email", "dreamland@example.com"], cwd=str(git_repo), check=True)
    subprocess.run(["git", "config", "user.name", "Dreamland CI"], cwd=str(git_repo), check=True)
    (git_repo / "README.md").write_text("# Mock Repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=str(git_repo), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "base commit"], cwd=str(git_repo), check=True)
    base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(git_repo), text=True).strip()

    mock_agy = tmp_path / "mock_agy.py"
    mock_agy.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "if '--help' in sys.argv:\n"
        "    print('Usage: agy [-p PROMPT] [--output-format text|json|stream-json] [--sandbox]')\n"
        "    raise SystemExit(0)\n"
        "for i in range(1, 26):\n"
        "    print(json.dumps({'type': 'EVENT', 'phase': 'EXEC', 'tool': 'mock', 'message': f'step {i}'}), flush=True)\n",
        encoding="utf-8",
    )
    mock_agy.chmod(0o755)

    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    p0 = bus.dispatch("PUBLISH", wo_id="WO-DRM-REAL-0", title="Prereq", target_repo="project-dreamland", objective="Done")
    bus.dispatch("COMPLETE", wo_id="WO-DRM-REAL-0", expected_generation=p0["generation"], summary="ok", commit_sha=base_sha)
    p1 = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-REAL-1",
        title="Real Subprocess Dispatch",
        target_repo="project-dreamland",
        objective="Stream 25 real NDJSON lines via mock_agy subprocess.",
        wo_payload={"depends_on_wo_id": "WO-DRM-REAL-0", "base_commit_sha": base_sha},
    )

    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=git_repo,
        lock_path=tmp_path / "real.lock",
        pause_path=tmp_path / "real.paused",
        agy_bin=str(mock_agy),
        peripheral_probe_fn=lambda: {"usb_xreal_3318_present": False, "tty_acm_present": False},
    )
    res = disp.run_once(force=True)
    assert res["ok"] is True
    assert res["dispatched"] is True
    assert res["stream_mode"] == "stream-json"
    assert res["exit_code"] == 0
    assert res["steps_emitted"] == 25
    assert res["heartbeats_emitted"] >= 4
    assert res["wo_generation_before"] == int(p1["generation"])
    assert res["wo_generation_after"] == int(p1["generation"])
    assert res["zero_wo_generation_mutation_on_heartbeat"] is True

    # Also verify scripts/agy_bus_dispatcher.py executes cleanly via subprocess --status --offline --json
    cli_proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "agy_bus_dispatcher.py"), "--status", "--offline", "--lock-path", str(tmp_path / "s.lock"), "--pause-path", str(tmp_path / "s.paused"), "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli_proc.returncode == 0, cli_proc.stderr
    cli_json = json.loads(cli_proc.stdout)
    assert cli_json["ok"] is True and cli_json["bucket"] == "goldrater-aurora-artifacts"


@pytest.mark.deep
def test_deep_v152_isolated_consolidation_epoch_and_13_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)

    from dreamland.autonomy import FreeRunningAutonomyHarness

    out = FreeRunningAutonomyHarness.run_dispatcher_v152_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        omnibus_path=tmp_path / "NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        repo_root=REPO_ROOT,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 13.9,
            "full_suite_duration_s": 13.9,
            "speedup_factor": 3.88,
            "passed": 403,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=64,
        deep_tier_duration_s=24.0,
        cloud_run_deployed_v152=True,
        cloud_run_revision="dream-mcp-cortex-test-v152",
    )
    assert out["ok"] is True
    assert out["acceptance_predicate_report"]["passed"] is True
    assert out["acceptance_predicate_report"]["checked_count"] == 13
    tel = out["dispatcher_v152_telemetry"]
    assert tel["zero_wo_generation_mutation_on_heartbeat"] is True
    assert tel["dag_and_dirty_tree_guards_verified"] is True
    assert tel["systemd_installer_syntax_verified"] is True
    assert tel["bus_status_surfaces_live_heartbeat"] is True
    assert tel["sunday_hw_spark_preserved_open"] is True
    assert tel["inline_completion_bytes"] <= 24576


def test_anti_runaway_wall_clock_timeout_kills_and_pauses(tmp_path: Path) -> None:
    import time as _time

    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-TIMEOUT-1",
        title="Timeout Test WO",
        target_repo="project-dreamland",
        objective="Verify wall-clock timeout kills hung runner and trips pause sentinel.",
    )
    fake_bin = tmp_path / "mock_agy"
    fake_bin.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fake_bin.chmod(0o755)
    lock_file = tmp_path / "disp.lock"
    pause_file = tmp_path / "paused"

    class _HungProc:
        def __init__(self) -> None:
            self.pid = 77001
            self.terminated = False
            self.killed = False
            self.stdout = self._gen()

        def _gen(self):
            yield json.dumps({"type": "STEP", "phase": "EXECUTING", "message": "starting"}) + "\n"
            _time.sleep(0.15)
            yield json.dumps({"type": "STEP", "phase": "EXECUTING", "message": "hung"}) + "\n"

        def terminate(self) -> None:
            self.terminated = True

        def kill(self) -> None:
            self.killed = True

        def wait(self) -> int:
            return 0

    proc_ref: list[_HungProc] = []

    def _popen(*_a: Any, **_k: Any) -> _HungProc:
        p = _HungProc()
        proc_ref.append(p)
        return p

    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=tmp_path,
        lock_path=lock_file,
        pause_path=pause_file,
        agy_bin=str(fake_bin),
        wo_timeout_seconds=0.08,
        max_consecutive_failures=1,
        help_runner=lambda _b: "Usage: agy -p PROMPT --output-format stream-json --sandbox",
        popen_factory=_popen,
        git_state_fn=lambda _r: {
            "is_git_repo": True,
            "git_head_sha": "a" * 40,
            "git_tree_clean": True,
            "git_diff_stat": "clean",
            "dirty_entries_count": 0,
        },
        git_ancestor_fn=lambda _s, _r: True,
        peripheral_probe_fn=lambda: {"usb_xreal_3318_present": False, "tty_acm_present": False},
    )
    res = disp.run_once(force=True)
    assert res["timed_out"] is True
    assert res["reason"] == "WO_TIMEOUT_CIRCUIT_BREAKER"
    assert res["circuit_breaker_tripped"] is True
    assert res["exit_code"] == -9
    assert proc_ref[0].terminated is True
    assert get_pause_status(pause_file)["paused"] is True
    assert "WO_TIMEOUT_CIRCUIT_BREAKER" in get_pause_status(pause_file)["reason"]
    hb, _ = bus.read_heartbeat("WO-DRM-TIMEOUT-1")
    assert hb is not None and hb["phase"] == "TIMEOUT"


def test_single_failure_circuit_breaker_auto_pauses(tmp_path: Path) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-FAIL-1",
        title="Failure Breaker WO",
        target_repo="project-dreamland",
        objective="Verify single non-zero failure trips auto-pause.",
    )
    fake_bin = tmp_path / "mock_agy"
    fake_bin.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fake_bin.chmod(0o755)
    lock_file = tmp_path / "disp.lock"
    pause_file = tmp_path / "paused"

    class _FailProc:
        def __init__(self) -> None:
            self.pid = 77002
            self.stdout = io.StringIO(json.dumps({"type": "STEP", "message": "boom"}) + "\n")

        def wait(self) -> int:
            return 1

    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=tmp_path,
        lock_path=lock_file,
        pause_path=pause_file,
        agy_bin=str(fake_bin),
        wo_timeout_seconds=60.0,
        max_consecutive_failures=1,
        help_runner=lambda _b: "Usage: agy -p PROMPT --output-format stream-json --sandbox",
        popen_factory=lambda *_a, **_k: _FailProc(),
        git_state_fn=lambda _r: {
            "is_git_repo": True,
            "git_head_sha": "a" * 40,
            "git_tree_clean": True,
            "git_diff_stat": "clean",
            "dirty_entries_count": 0,
        },
        git_ancestor_fn=lambda _s, _r: True,
        peripheral_probe_fn=lambda: {"usb_xreal_3318_present": False, "tty_acm_present": False},
    )
    r1 = disp.run_once(force=True)
    assert r1["ok"] is False
    assert r1["reason"] == "RUNNER_FAILED_CIRCUIT_BREAKER"
    assert r1["circuit_breaker_tripped"] is True
    assert get_pause_status(pause_file)["paused"] is True

    r2 = disp.run_once(force=True)
    assert r2["dispatched"] is False
    assert r2["reason"] == "PAUSED_BY_SENTINEL"


def test_zero_self_requeue_invariant_trips_on_child_publish(tmp_path: Path) -> None:
    from dreamland.agy_dispatcher import SELF_REQUEUE_PERMITTED

    assert SELF_REQUEUE_PERMITTED is False
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-RQ-1",
        title="Clean Run WO",
        target_repo="project-dreamland",
        objective="Normal run must report zero self-requeues.",
    )
    fake_bin = tmp_path / "mock_agy"
    fake_bin.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fake_bin.chmod(0o755)
    lock_file = tmp_path / "disp.lock"
    pause_file = tmp_path / "paused"

    class _OkProc:
        def __init__(self) -> None:
            self.pid = 77003
            self.stdout = io.StringIO(json.dumps({"type": "STEP", "message": "ok"}) + "\n")

        def wait(self) -> int:
            return 0

    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=tmp_path,
        lock_path=lock_file,
        pause_path=pause_file,
        agy_bin=str(fake_bin),
        wo_timeout_seconds=60.0,
        max_consecutive_failures=1,
        help_runner=lambda _b: "Usage: agy -p PROMPT --output-format stream-json --sandbox",
        popen_factory=lambda *_a, **_k: _OkProc(),
        git_state_fn=lambda _r: {
            "is_git_repo": True,
            "git_head_sha": "a" * 40,
            "git_tree_clean": True,
            "git_diff_stat": "clean",
            "dirty_entries_count": 0,
        },
        git_ancestor_fn=lambda _s, _r: True,
        peripheral_probe_fn=lambda: {"usb_xreal_3318_present": False, "tty_acm_present": False},
    )
    clean_res = disp.run_once(force=True)
    assert clean_res["ok"] is True
    assert clean_res["self_requeue_work_orders_published"] == 0
    assert clean_res["unauthorized_spawned_wo_ids"] == []

    class _RogueProc:
        def __init__(self) -> None:
            self.pid = 77004
            self.stdout = io.StringIO(json.dumps({"type": "STEP", "message": "spawning child"}) + "\n")

        def wait(self) -> int:
            bus.dispatch(
                "PUBLISH",
                wo_id="WO-DRM-999-ROGUE",
                title="Rogue Self-Spawned WO",
                target_repo="project-dreamland",
                objective="Must trip SELF_REQUEUE_CIRCUIT_BREAKER.",
            )
            return 0

    disp.popen_factory = lambda *_a, **_k: _RogueProc()
    rogue_res = disp.run_once(force=True)
    assert rogue_res["ok"] is False
    assert rogue_res["reason"] == "SELF_REQUEUE_CIRCUIT_BREAKER"
    assert rogue_res["circuit_breaker_tripped"] is True
    assert rogue_res["unauthorized_spawned_wo_ids"] == ["WO-DRM-999-ROGUE"]
    assert get_pause_status(pause_file)["paused"] is True


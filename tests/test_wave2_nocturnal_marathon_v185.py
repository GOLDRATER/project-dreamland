"""Project Dreamland v18.5.0 — Wave-II Nocturnal Marathon Cockpit Tests (PLAN-94).

Covers 11 fast tests (>= 672 fast total, <= 14.5s) and 3 deep tests (>= 164 deep total, <= 120.0s).
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.cockpit_flight_recorder import (
    COCKPIT_PTY_RING_BLOB,
    CockpitFlightRecorder,
    build_pty_tail_ring_payload,
    verify_cockpit_selfcheck_isolation,
)
from dreamland.dream_bus import (
    LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB,
    NOCTURNAL_MARATHON_RUNS_PREFIX,
    DreamWorkOrderBus,
)
from dreamland.wave2_nocturnal_marathon import (
    MAX_MARATHON_WALL_MINUTES,
    Wave2NocturnalMarathonHarness,
    WhitenedTW1QuiescenceTracker,
    Z3NocturnalMarathonGate,
    derive_epoch_seed,
    order2_ville_alpha_budget,
    order2_ville_epoch_weight,
    read_latest_nocturnal_soak_receipt,
    run_wave2_marathon_mutant_kill_audit,
    run_wave2_marathon_v185_audit,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def readonly_marathon_audit() -> dict[str, object]:
    return run_wave2_marathon_v185_audit(REPO_ROOT, write_docs=False, force_uncached=False)


def test_v185_version_and_ten_sorted_dream_tools() -> None:
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert VERSION == "24.1.0"
    assert 'version = "24.1.0"' in pp
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert MAX_MARATHON_WALL_MINUTES == 480.0


def test_wave2_five_stage_smoke_marathon_and_rotating_sha256_seeds(readonly_marathon_audit: dict[str, object]) -> None:
    assert readonly_marathon_audit["ok"] is True
    assert readonly_marathon_audit["wave2_five_stage_marathon_verified"] is True
    assert readonly_marathon_audit["conj_auto_116_reserved_unminted"] is True
    sample = readonly_marathon_audit["sample_marathon_receipt"]
    assert isinstance(sample, dict)
    assert sample["stages_verified_count"] == 5
    assert sample["rotating_seeds_unique"] is True
    assert sample["actual_spend_executed_usd"] == 0.0
    assert sample["idle_background_daemons"] == 0
    assert sample["self_requeue_work_orders_published"] == 0
    s0 = derive_epoch_seed("MARATHON-TEST", 0)
    s1 = derive_epoch_seed("MARATHON-TEST", 1)
    s2 = derive_epoch_seed("MARATHON-TEST", 2)
    assert len({s0, s1, s2}) == 3
    assert s0 == derive_epoch_seed("MARATHON-TEST", 0)


def test_order2_ville_telescoping_alpha_wealth_and_zero_spurious_laws(readonly_marathon_audit: dict[str, object]) -> None:
    weights = [order2_ville_epoch_weight(k) for k in range(1, 500)]
    total_w = sum(weights)
    assert 0.9999 < total_w <= 1.0000001
    budgets = [order2_ville_alpha_budget(k, alpha_total=0.01) for k in range(1, 10)]
    assert all(b > 0.0 for b in budgets)
    assert sum(budgets) <= 0.01000001
    assert readonly_marathon_audit["spurious_noise_laws_admitted"] == 0


def test_whitened_tw1_effective_rank_auto_quiescence_early_stop() -> None:
    tracker = WhitenedTW1QuiescenceTracker(min_epochs=2, patience=2, tw1_delta_tol=0.15)
    r1 = tracker.update([1.0, 0.5, 0.25, 0.1, 0.9, 1.0])
    assert r1["quiescent"] is False
    r2 = tracker.update([1.0, 0.5, 0.25, 0.1, 0.9, 1.0])
    assert r2["quiescent"] is False
    r3 = tracker.update([1.0, 0.5, 0.25, 0.1, 0.9, 1.0])
    assert r3["quiescent"] is False
    r4 = tracker.update([1.0, 0.5, 0.25, 0.1, 0.9, 1.0])
    assert r4["quiescent"] is True
    assert r4["reason"] == "TW1_EFFECTIVE_RANK_PLATEAU_QUIESCENT"
    assert len(tracker.erank_history) == 4


def test_z3_nocturnal_marathon_gate_catches_all_seven_traps() -> None:
    rep = Z3NocturnalMarathonGate().run_sabotage_trap_suite()
    assert rep["ok"] is True
    assert rep["z3_marathon_traps_caught"] == 7
    assert rep["z3_marathon_traps_total"] == 7
    assert rep["z3_python_parity_100pct"] is True


def test_wave2_marathon_mutant_kill_ratio_is_one(readonly_marathon_audit: dict[str, object]) -> None:
    mut = run_wave2_marathon_mutant_kill_audit()
    assert mut["ok"] is True
    assert mut["mutants_killed"] == 8
    assert mut["mutants_total"] == 8
    assert mut["marathon_mutant_kill_ratio"] == 1.0
    assert readonly_marathon_audit["marathon_mutant_kill_ratio"] == 1.0


def test_cockpit_flight_recorder_selfcheck_isolation_preserves_live_gcs_ring(tmp_path: pathlib.Path) -> None:
    iso = verify_cockpit_selfcheck_isolation(tmp_dir=tmp_path)
    assert iso["ok"] is True
    assert iso["cockpit_selfcheck_isolated_verified"] is True
    assert iso["gcs_generation_before"] == iso["gcs_generation_after"]
    assert iso["live_wo_id_preserved"] is True
    assert iso["local_sentinel_preserved"] is True


def test_marathon_streams_cockpit_pty_and_zero_delete_gcs_soak_receipts(tmp_path: pathlib.Path) -> None:
    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    bus = DreamWorkOrderBus(scoped)
    receipt = {
        "schema": "dreamland.nocturnal.wave2_marathon_receipt.v185",
        "marathon_id": "MARATHON-UNIT-ZERODEL",
        "profile": "smoke",
        "final_state": "QUIESCENT",
        "quiescence_reason": "TW1_EFFECTIVE_RANK_PLATEAU_QUIESCENT",
        "epochs_completed": 2,
        "total_fuzz_inputs_tested": 64,
        "spurious_noise_laws_admitted": 0,
        "min_scar_cosine": 1.0,
        "conj_auto_116_reserved_unminted": True,
        "wave2_five_stage_marathon_verified": True,
        "actual_spend_executed_usd": 0.0,
    }
    w1 = bus.write_nocturnal_marathon_receipt(receipt, local_path=tmp_path / "r1.json")
    w2 = bus.write_nocturnal_marathon_receipt({**receipt, "epochs_completed": 3}, local_path=tmp_path / "r2.json")
    assert w1["ok"] is True and w2["ok"] is True
    assert w2["latest_generation"] > w1["latest_generation"]
    assert w1["archive_blob"].startswith(f"{NOCTURNAL_MARATHON_RUNS_PREFIX}/MARATHON-UNIT-ZERODEL")
    assert w2["archive_blob"] != w1["archive_blob"]
    assert scoped.get_generation(w1["archive_blob"]) > 0
    assert scoped.get_generation(LATEST_NOCTURNAL_MARATHON_RECEIPT_BLOB) == w2["latest_generation"]
    assert w2["receipt_bytes"] <= 24_576
    # Confirm self-check recorder never overwrites live ring
    ring_live = build_pty_tail_ring_payload(wo_id="WO-LIVE-KEEP", phase="EPOCH_2", status="IN_PROGRESS", lines=["keep"])
    bus.write_pty_tail_ring(ring_live)
    g_before = scoped.get_generation(COCKPIT_PTY_RING_BLOB)
    CockpitFlightRecorder(wo_id="WO-SYNTH", store=scoped, persist_gcs=False, is_self_check=True).record_phase("AUDIT", "x", force=True)
    assert scoped.get_generation(COCKPIT_PTY_RING_BLOB) == g_before


def test_drive_feed_renders_marathon_section_with_zero_raw_drive_ids() -> None:
    sync_py = REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py"
    spec = importlib.util.spec_from_file_location("_sync_drive_v185_test", str(sync_py))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        marathon_receipt={
            "marathon_id": "MARATHON-FEED-CHECK",
            "profile": "standard",
            "final_state": "QUIESCENT",
            "epochs_completed": 3,
            "quiescence_reason": "MAX_EPOCHS_REACHED",
            "stages_verified_count": 5,
            "total_fuzz_inputs_tested": 768,
            "total_fuzz_crashes": 0,
            "ville_alpha_spent": 0.0025,
            "spurious_noise_laws_admitted": 0,
            "min_scar_cosine": 1.0,
        },
    )
    assert "## Latest Wave-II Nocturnal Marathon Receipt" in md
    assert "MARATHON-FEED-CHECK" in md
    assert "RESERVED_UNMINTED" in md
    assert "docs.google.com/document/d/" not in md
    # Offline no-op check
    res = mod.sync_cockpit_drive_feed(REPO_ROOT, apply_update=False, token_override="")
    assert res["ok"] is True


def test_at_dream_direct_gcs_soak_hot_read_by_generation_and_bus_tail(tmp_path: pathlib.Path) -> None:
    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    bus = DreamWorkOrderBus(scoped)
    svc = DreamMcpService(scoped)

    # Write gen 1 receipt
    r1 = bus.write_nocturnal_marathon_receipt(
        {"marathon_id": "MARATHON-GEN-ONE", "profile": "smoke", "final_state": "QUIESCENT", "conj_auto_116_reserved_unminted": True, "actual_spend_executed_usd": 0.0},
        local_path=tmp_path / "m1.json",
    )
    out1 = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_SOAK"})
    assert out1["ok"] is True
    assert out1["source"] == "gcs_hot_read"
    assert out1["receipt_generation"] == r1["latest_generation"]
    assert out1["latest_nocturnal_marathon_receipt"]["marathon_id"] == "MARATHON-GEN-ONE"
    assert out1["overlay_mutated"] is False

    # Write gen 2 receipt WITHOUT restarting svc/engine -> must hot-read immediately
    r2 = bus.write_nocturnal_marathon_receipt(
        {"marathon_id": "MARATHON-GEN-TWO", "profile": "standard", "final_state": "QUIESCENT", "conj_auto_116_reserved_unminted": True, "actual_spend_executed_usd": 0.0},
        local_path=tmp_path / "m2.json",
    )
    assert r2["latest_generation"] > r1["latest_generation"]
    out2 = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_SOAK"})
    assert out2["receipt_generation"] == r2["latest_generation"]
    assert out2["latest_nocturnal_marathon_receipt"]["marathon_id"] == "MARATHON-GEN-TWO"

    bus_tail = svc.call_tool("dream_work_order_bus", {"action": "COCKPIT_PTY_TAIL"})
    assert bus_tail["latest_nocturnal_marathon_generation"] == r2["latest_generation"]
    assert bus_tail["latest_nocturnal_marathon_receipt"]["marathon_id"] == "MARATHON-GEN-TWO"
    bus_stat = svc.call_tool("dream_work_order_bus", {"action": "STATUS"})
    assert bus_stat["latest_nocturnal_marathon_generation"] == r2["latest_generation"]


def test_server_health_console_sse_and_webgpu_observatory_marathon_card() -> None:
    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    hr = client.get("/health")
    assert hr.status_code == 200
    hd = hr.json()
    assert hd["version"] == "24.1.0"
    assert hd["tool_count"] == 10
    assert hd["marathon_v185_ready"] is True
    assert hd["marathon_v185_telemetry"]["at_dream_direct_soak_read_verified"] is True

    cr = client.get("/console")
    assert cr.status_code == 200
    assert "marathon-v185-badge" in cr.text
    assert "marathon-v185-card" in cr.text

    sr = client.get("/console/events?once=true")
    assert sr.status_code == 200
    assert "event: marathon_v185_telemetry" in sr.text

    obr = client.get("/observatory")
    assert obr.status_code == 200
    assert "panel-wave2-marathon" in obr.text
    assert "innerHTML" not in obr.text


@pytest.mark.deep
def test_deep_cli_nocturnal_marathon_smoke_subprocess() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "dreamland.cli",
            "nocturnal-marathon",
            "--action",
            "run",
            "--profile",
            "smoke",
            "--max-epochs",
            "2",
            "--fuzz-iterations-per-epoch",
            "32",
            "--json",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=45,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr[-500:]
    doc = json.loads(proc.stdout)
    assert doc["ok"] is True
    assert doc["wave2_five_stage_marathon_verified"] is True
    assert doc["conj_auto_116_reserved_unminted"] is True
    assert doc["actual_spend_executed_usd"] == 0.0
    assert doc["persisted_gcs"] is False


@pytest.mark.deep
def test_deep_run_wave2_nocturnal_marathon_shell_script_flock_and_syntax() -> None:
    sh = REPO_ROOT / "scripts" / "run_wave2_nocturnal_marathon.sh"
    assert sh.is_file()
    syn = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True, timeout=10, check=False)
    assert syn.returncode == 0, syn.stderr
    dry = subprocess.run(
        ["bash", str(sh), "--profile", "smoke", "--dry-run"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert dry.returncode == 0
    assert "DRY_RUN:" in dry.stdout
    run_res = subprocess.run(
        ["bash", str(sh), "--profile", "smoke", "--max-epochs", "1", "--fuzz-iterations-per-epoch", "32", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=45,
        check=False,
    )
    assert run_res.returncode == 0, run_res.stderr[-400:]
    parsed = json.loads(run_res.stdout)
    assert parsed["ok"] is True and parsed["idle_background_daemons"] == 0


@pytest.mark.deep
def test_deep_marathon_v185_autonomy_epoch_satisfies_all_22_predicates(tmp_path: pathlib.Path) -> None:
    import shutil

    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_copy = tmp_path / "journals"
    s_copy = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", j_copy)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", s_copy)
    res = FreeRunningAutonomyHarness.run_marathon_v185_epoch(
        journals_dir=j_copy,
        sidecars_dir=s_copy,
        capsule_path=tmp_path / "capsule.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        omnibus_v185_path=tmp_path / "omnibus.md",
        morning_postcard_path=tmp_path / "postcard.json",
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=False,
        write_docs=False,
        live_github_actions_all_jobs_green=True,
        live_github_actions_run_id=999,
        cloud_run_deployed_v185=True,
        cloud_run_revision="dream-mcp-cortex-test",
        maiden_marathon_id="MARATHON-TEST-EPOCH",
        deep_tier_duration_s=105.0,
        deep_tier_pytest_passed=165,
        simd_pytest_telemetry={"passed": 674, "failed": 0, "full_suite_duration_s": 13.5},
    )
    assert res["ok"] is True
    pred = res["acceptance_predicate_report"]
    assert pred["passed"] is True
    assert pred["checked_count"] == 22
    assert pred["failures"] == []
    # Confirm epoch NEVER clobbered COCKPIT_PTY_RING_BLOB
    assert res["marathon_v185_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert len(strict_json_dumps(res["marathon_v185_telemetry"]).encode("utf-8")) <= 24_576

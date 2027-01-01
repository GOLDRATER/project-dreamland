"""Project Dreamland v19.2.0 — Heterogeneous Trio Dock & Year-End 2-Shard L4 Soak Tests (PLAN-97)."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cockpit_flight_recorder import CockpitFlightRecorder, resolve_git_head_sha
from dreamland.dream_bus import (
    LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB,
    DreamWorkOrderBus,
)
from dreamland.heterogeneous_trio_dock import (
    HETEROGENEOUS_TRIO_PROFILES,
    XREAL_EYE_EXCLUSION_SCAR_ID,
    XREAL_EYE_X7011_BRIDGE_ACCESSORY,
    DualBaselineTrifocalVerifier,
    HeterogeneousSpatialTrioDock,
    MultiSerialAdbRouter,
    ThreeClockCyclicByzantineCalibrator,
    Z3HeterogeneousTrioGate,
    promote_trio_v192_theorem,
    run_heterogeneous_trio_v192_audit,
    run_trio_dock_mutant_kill_audit,
)
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, read_latest_year_end_l4_soak_receipt
from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor
from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms
from dreamland.xreal_aura_dock import XRealAuraDock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_v192_version_and_gemini_line_budget() -> None:
    assert VERSION == "21.3.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "21.3.0"' in pp
    g_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(g_lines) <= 300
    assert len(DREAM_TOOL_NAMES) == 10


def test_xreal_eye_x7011_honest_exclusion_and_scar_id() -> None:
    assert XREAL_EYE_X7011_BRIDGE_ACCESSORY["standalone_usb_port"] is False
    assert XREAL_EYE_X7011_BRIDGE_ACCESSORY["requires_proprietary_glasses_bridge"] is True
    assert XREAL_EYE_X7011_BRIDGE_ACCESSORY["status"] == "EXCLUDED_NO_STANDALONE_USB"
    assert XREAL_EYE_X7011_BRIDGE_ACCESSORY["exclusion_scar_id"] == XREAL_EYE_EXCLUSION_SCAR_ID
    probe = XRealAuraDock().probe_adb_and_usb()
    assert probe["xreal_eye_honest_exclusion_verified"] is True


def test_heterogeneous_trio_profiles_and_zfold6_witness() -> None:
    keys = set(HETEROGENEOUS_TRIO_PROFILES.keys())
    assert "AURA_COMPUTE_PUCK_ADB" in keys
    assert "BEAM_PRO_50MM_DUAL50MP_ADB" in keys
    assert "ANDROID_AUX_ANCHOR_ZFOLD6_ADB" in keys
    staging = HeterogeneousSpatialTrioDock().verify_taint3_trio_staging()
    assert staging["ok"] is True
    assert staging["heterogeneous_trio_zfold6_witness_verified"] is True


def test_multi_serial_adb_router_prunes_ghosts_and_pins_serial() -> None:
    router = MultiSerialAdbRouter()
    sample = (
        "List of devices attached\n"
        "AURA001 device usb:3-1 model:Aura\n"
        "BEAM002 device usb:2-1 model:X4000\n"
        "SMF956U3 device usb:4-2 model:SM-F956U\n"
        "192.168.1.9:5555 offline\n"
    )
    parsed = router.parse_adb_devices_output(sample)
    assert len(parsed["active_serials"]) == 3
    pruned = router.prune_ghost_sockets(parsed, execute_live=False)
    assert pruned["pruned_count"] == 1
    cmd = router.build_routed_adb_cmd("BEAM002", ["shell", "getprop"], active_serials=parsed["active_serials"])
    assert cmd[:3] == ["adb", "-s", "BEAM002"]
    with pytest.raises(ValueError):
        router.build_routed_adb_cmd("", ["shell", "getprop"], active_serials=parsed["active_serials"])


def test_three_clock_cyclic_byzantine_calibrator() -> None:
    res = ThreeClockCyclicByzantineCalibrator().run_self_verification()
    assert res["ok"] is True
    assert res["three_clock_cyclic_byzantine_verified"] is True


def test_dual_baseline_trifocal_specular_glint_rejection() -> None:
    res = DualBaselineTrifocalVerifier().run_self_verification()
    assert res["ok"] is True
    assert res["trifocal_specular_glint_rejected"] is True


def test_z3_heterogeneous_trio_gate_9_traps_and_mutant_kill() -> None:
    z3_rep = Z3HeterogeneousTrioGate().run_sabotage_trap_suite()
    assert z3_rep["ok"] is True
    assert z3_rep["trio_z3_traps_caught"] >= 8
    assert z3_rep["z3_python_parity_100pct"] is True
    mut = run_trio_dock_mutant_kill_audit()
    assert mut["ok"] is True
    assert mut["trio_mutant_kill_ratio"] == 1.0


def test_trio_v192_cached_audit_fast() -> None:
    res = run_heterogeneous_trio_v192_audit(REPO_ROOT, write_docs=False)
    assert res["ok"] is True
    assert res["xreal_eye_honest_exclusion_verified"] is True
    assert res["heterogeneous_trio_zfold6_witness_verified"] is True
    assert res["multi_serial_adb_router_verified"] is True
    assert res["three_clock_cyclic_byzantine_verified"] is True
    assert res["trio_z3_traps_caught"] >= 8
    assert res["trio_mutant_kill_ratio"] == 1.0


def test_cockpit_flight_recorder_terminal_quiescent_seal(tmp_path: pathlib.Path) -> None:
    sha = resolve_git_head_sha(REPO_ROOT)
    assert len(sha) == 40
    ring_path = tmp_path / "pty.json"
    rec = CockpitFlightRecorder(
        wo_id="WO-DRM-035-TEST",
        store=DreamScopedStore(InMemoryGcsStore()),
        local_path=ring_path,
        persist_gcs=True,
        is_self_check=False,
    )
    sealed = rec.seal_terminal_quiescent("soak finished", git_head_sha=sha, exit_code=0, force=True)
    ring = sealed["ring"]
    assert ring["phase"] == "QUIESCENT"
    assert ring["status"] == "COMPLETED"
    assert len(ring["git_head_sha"]) == 40


def test_two_shard_cas_escrow_reserve_join_and_settle() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=store)
    r0 = gov.reserve_or_join_sharded_escrow(
        run_id="SHARD-TEST-1", shard_index=0, task_count=2, shape="l4-4c16g",
        timeout_s=900.0, human_fiduciary_signoff=True,
    )
    r1 = gov.reserve_or_join_sharded_escrow(
        run_id="SHARD-TEST-1", shard_index=1, task_count=2, shape="l4-4c16g",
        timeout_s=900.0, human_fiduciary_signoff=True,
    )
    assert r0["joined_existing"] is False
    assert r1["joined_existing"] is True
    assert r1["escrowed_usd"] == r0["escrowed_usd"]
    assert gov.summarize_month()["active_escrow_reserved_usd"] == pytest.approx(r0["escrowed_usd"])

    s0 = gov.record_shard_and_maybe_settle(run_id="SHARD-TEST-1", shard_index=0, actual_wall_s=40.0, execution_succeeded_on_l4=True)
    assert s0["all_shards_reported"] is False
    s1 = gov.record_shard_and_maybe_settle(run_id="SHARD-TEST-1", shard_index=1, actual_wall_s=50.0, execution_succeeded_on_l4=True)
    assert s1["all_shards_reported"] is True
    assert s1["settled"] is True
    assert s1["settled_usd"] > 0.0
    assert s1["settled_usd"] <= r0["escrowed_usd"]
    assert gov.summarize_month()["active_escrow_reserved_usd"] == 0.0


def test_xla_gcs_cache_sync_merge_roundtrip(tmp_path: pathlib.Path) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=store, governor=Tier2L4BudgetGovernor(store=store))
    c0 = tmp_path / "c0"
    c0.mkdir()
    (c0 / "shard0_kernel.bin").write_bytes(b"kernel_sm89_0")
    p0 = runner.sync_xla_compilation_cache_with_gcs(phase="push", local_cache_dir=c0, persist_gcs=True, write_manifest=False)
    assert p0["ok"] is True and p0["manifest_written"] is False

    c1 = tmp_path / "c1"
    c1.mkdir()
    (c1 / "shard1_kernel.bin").write_bytes(b"kernel_sm89_1")
    p1 = runner.sync_xla_compilation_cache_with_gcs(phase="push", local_cache_dir=c1, persist_gcs=True, write_manifest=True)
    assert p1["ok"] is True and p1["xla_gcs_cache_sync_verified"] is True

    c2 = tmp_path / "c2"
    pulled = runner.sync_xla_compilation_cache_with_gcs(phase="pull", local_cache_dir=c2, persist_gcs=True)
    assert pulled["ok"] is True and pulled["entries_pulled"] >= 1


def test_at_dream_trio_and_yearend_hot_read_routes() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    bus.write_year_end_l4_soak_receipt(
        {
            "run_id": "YEAREND-HOTREAD-1",
            "shards_reconciled": 2,
            "task_count": 2,
            "total_mjx_worlds": 16384,
            "total_dpp_branches": 256,
            "total_fuzz_inputs_tested": 262144,
            "total_fuzz_crashes": 0,
            "soak_settled_usd": 0.08,
            "active_escrow_reserved_usd": 0.0,
            "conj_auto_116_reserved_unminted": True,
        },
        local_path=None,
    )
    svc = DreamMcpService(store=store)
    assert len(svc.list_tools()) == 10
    aud = svc.call_tool("dream", {"mode": "XREAL_AURA_DOCK", "action": "HETEROGENEOUS_TRIO_AUDIT"})
    assert aud["ok"] is True and aud["overlay_mutated"] is False and aud["trio_z3_traps_caught"] >= 8
    rd = svc.call_tool("dream", {"mode": "PUBSUB_SLEEP_JOBS", "action": "READ_LATEST_YEAR_END_L4_SOAK"})
    assert rd["ok"] is True and rd["overlay_mutated"] is False
    assert rd["at_dream_direct_yearend_soak_read_verified"] is True
    assert rd["latest_year_end_l4_soak_receipt"]["run_id"] == "YEAREND-HOTREAD-1"
    bus_rd = bus.dispatch("READ_LATEST_YEAR_END_L4_SOAK")
    assert bus_rd["found"] is True and bus_rd["blob_path"] == LATEST_YEAR_END_L4_SOAK_RECEIPT_BLOB


def test_http_health_console_and_observatory_panel9() -> None:
    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "21.3.0"
    assert hd["tool_count"] == 10
    assert hd["track4_v192_ready"] is True
    assert "track4_v192_telemetry" in hd

    c = client.get("/console")
    assert c.status_code == 200
    assert "track4-v192-badge" in c.text
    assert "track4-v192-card" in c.text
    assert "track4_v192_telemetry" in c.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: track4_v192_telemetry" in sse.text

    obs_html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-trio-dock-yearend-soak" in obs_html
    assert "innerHTML" not in obs_html


def test_deploy_dream_sleep_job_year_end_dry_run() -> None:
    proc = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"), "--profile", "gpu-l4", "--year-end-soak", "--tasks", "2", "--parallelism", "2", "--dry-run"],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0
    assert "dream-l4-sleep-job:v21.3.0" in proc.stdout
    assert "--action=run-year-end-soak" in proc.stdout
    assert "--tasks=2" in proc.stdout
    assert "--parallelism=2" in proc.stdout


def test_import_dreamland_under_250ms_v192() -> None:
    imp = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert imp["ok"] is True
    assert imp["import_ms"] < 250.0


def test_udev_and_onboard_script_include_zfold6_and_x7011_exclusion() -> None:
    udev = (REPO_ROOT / "hardware" / "udev" / "51-xreal-dreamland.rules").read_text(encoding="utf-8")
    assert "04e8" in udev and "3318" in udev
    onb = (REPO_ROOT / "scripts" / "onboard_xreal_lane_b_usb.sh").read_text(encoding="utf-8")
    assert "04e8" in onb and "physical_aux_android_attached" in onb and "ADuM4160" in onb
    assert subprocess.run(["bash", "-n", str(REPO_ROOT / "scripts" / "onboard_xreal_lane_b_usb.sh")], check=False).returncode == 0


@pytest.mark.deep
def test_deep_conj_auto_125_promotion_q_z3_lean4_egraph() -> None:
    from dreamland.daemon import IncubationDaemon

    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    promo = promote_trio_v192_theorem(library=daemon.library, existing_theorems=daemon.endogenous_theorems)
    assert promo["ok"] is True
    assert promo["conj_auto_116_reserved_unminted"] is True
    if not promo["already_promoted"]:
        assert promo["promoted_theorem_ids"] == ["CONJ-AUTO-125"]


@pytest.mark.deep
def test_deep_two_shard_year_end_soak_inmemory_gcs() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=store)
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=store, governor=gov)
    rec = runner.run_year_end_sharded_soak(
        run_id="YEAREND-TEST-DEEP",
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        persist_gcs=True,
        is_self_check=False,
        local_receipt_path=None,
    )
    assert rec["ok"] is True
    assert rec["shards_reconciled"] == 2
    assert rec["total_fuzz_crashes"] == 0
    assert rec["xla_gcs_cache_sync_verified"] is True
    assert rec["pty_ring_terminal_quiescent_sealed"] is True
    assert rec["active_escrow_reserved_usd"] == 0.0
    assert rec["receipt_bytes"] <= 24_576
    assert rec["conj_auto_116_reserved_unminted"] is True
    rd = read_latest_year_end_l4_soak_receipt(store=store, repo_root=REPO_ROOT, local_fallback_path=None)
    assert rd["found"] is True and rd["latest_year_end_l4_soak_receipt"]["run_id"] == "YEAREND-TEST-DEEP"


@pytest.mark.deep
def test_deep_cli_trio_dock_and_yearend_soak_json() -> None:
    p1 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "trio-dock", "--action", "audit", "--json"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
    )
    assert p1.returncode == 0
    d1 = json.loads(p1.stdout)
    assert d1["ok"] is True and d1["trio_z3_traps_caught"] >= 8
    p2 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "l4-year-end-soak", "--action", "audit", "--json"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
    )
    assert p2.returncode == 0
    d2 = json.loads(p2.stdout)
    assert d2["ok"] is True and d2["shards_reconciled"] == 2


@pytest.mark.deep
def test_deep_drive_feed_v192_markdown_scrubbed() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("sync_feed", REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        yearend_soak_receipt={
            "run_id": "YEAREND-FEED-TEST",
            "shards_reconciled": 2,
            "task_count": 2,
            "total_mjx_worlds": 16384,
            "total_dpp_branches": 256,
            "total_fuzz_inputs_tested": 262144,
            "total_fuzz_crashes": 0,
            "soak_settled_usd": 0.09,
            "xla_gcs_cache_sync_verified": True,
            "all_shards_nvidia_l4_attested": True,
        },
    )
    assert "v19.2.0" in md and "YEAREND-FEED-TEST" in md and "X7011" in md and "CONJ-AUTO-125" in md


@pytest.mark.deep
def test_deep_run_track4_v192_epoch_27_predicates_and_idempotence(tmp_path: pathlib.Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_dst = tmp_path / "journals"
    s_dst = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", j_dst)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", s_dst)
    kwargs = dict(
        journals_dir=j_dst,
        sidecars_dir=s_dst,
        capsule_path=tmp_path / "cap.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        delta_v180_v192_path=tmp_path / "delta.md",
        omnibus_v192_path=tmp_path / "omni.md",
        morning_postcard_path=tmp_path / "postcard.json",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        soak_settled_usd=0.08,
        active_escrow_reserved_usd=0.0,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v192=True,
        cloud_run_revision="dream-mcp-cortex-00041-test",
        simd_pytest_telemetry={"passed": 717, "failed": 0, "full_suite_duration_s": 12.1},
        deep_tier_pytest_passed=179,
        deep_tier_duration_s=85.0,
    )
    r1 = FreeRunningAutonomyHarness.run_track4_v192_epoch(**kwargs)
    assert r1["ok"] is True
    assert r1["acceptance_predicate_report"]["checked_count"] == 27
    assert r1["acceptance_predicate_report"]["passed"] is True
    assert r1["track4_v192_telemetry"]["total_theorems_indexed"] >= 124
    assert r1["track4_v192_telemetry"]["conj_auto_116_reserved_unminted"] is True

    r2 = FreeRunningAutonomyHarness.run_track4_v192_epoch(**kwargs)
    assert r2["ok"] is True
    assert r2["journal_manifest"]["total_entries"] == r1["journal_manifest"]["total_entries"]

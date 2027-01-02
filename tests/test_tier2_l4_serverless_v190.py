"""Project Dreamland v19.0.0 — Tier-2 Serverless NVIDIA L4 GPU Sleep Jobs Tests (PLAN-95)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil
import subprocess
from typing import Any

from fastapi.testclient import TestClient
import pytest

from dream_mcp import VERSION
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cli import main as cli_main
from dreamland.dream_bus import (
    LATEST_L4_SLEEP_JOB_RECEIPT_BLOB,
    TIER2_L4_BUDGET_LEDGER_BLOB,
    DreamWorkOrderBus,
)
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    attest_runtime_hardware,
    read_latest_l4_sleep_job_receipt,
    run_tier2_l4_v190_audit,
    verify_tf32_ban_and_mixed_precision_reduction,
)
from dreamland.l4_tier2_governor import (
    DEFAULT_MONTHLY_CAP_USD,
    HARD_MAX_MONTHLY_CAP_USD,
    TIER2_SHAPE_SPECS,
    Tier2L4BudgetGovernor,
    Z3Tier2L4FiduciaryGovernor,
    compute_billed_seconds,
    compute_escrow_usd,
    compute_settled_usd,
    quantize_billing_quantum_s,
    run_tier2_governor_mutant_kill_audit,
    validate_monthly_cap_usd,
)
from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load_drive_feed_mod() -> Any:
    spec = importlib.util.spec_from_file_location(
        "_sync_cockpit_drive_feed_v190_test",
        str(REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py"),
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_v190_version_and_pyproject_parity() -> None:
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert VERSION == "24.1.0"
    assert 'version = "24.1.0"' in pp
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_tier2_exact_us_central1_rates_floor_quantum_and_buffer() -> None:
    assert TIER2_SHAPE_SPECS["cpu-free"]["usd_per_hr"] == 0.0
    assert TIER2_SHAPE_SPECS["l4-4c16g"]["usd_per_s"] == pytest.approx(0.0002907, abs=1e-9)
    assert TIER2_SHAPE_SPECS["l4-4c16g"]["usd_per_hr"] == pytest.approx(1.04652, abs=1e-5)
    assert TIER2_SHAPE_SPECS["l4-4c16g"]["max_900s_burst_usd"] == pytest.approx(0.26163, abs=1e-5)
    assert TIER2_SHAPE_SPECS["l4-8c32g"]["usd_per_s"] == pytest.approx(0.0003947, abs=1e-9)
    assert TIER2_SHAPE_SPECS["l4-8c32g"]["usd_per_hr"] == pytest.approx(1.42092, abs=1e-5)
    assert TIER2_SHAPE_SPECS["l4-8c32g"]["max_900s_burst_usd"] == pytest.approx(0.35523, abs=1e-5)

    assert quantize_billing_quantum_s(12.01) == 12.1
    assert compute_billed_seconds(5.0, 900.0) == 60.0
    assert compute_billed_seconds(62.21, 900.0) == 67.3
    assert compute_billed_seconds(950.0, 900.0) == 900.0
    assert compute_escrow_usd("l4-4c16g", task_count=1, timeout_s=900.0) <= 0.27
    settled_min, billed_s = compute_settled_usd("l4-4c16g", task_count=1, actual_wall_s=5.0, timeout_s=900.0)
    assert billed_s == 60.0
    assert settled_min == pytest.approx(0.0002907 * 60.0, abs=1e-6)


def test_monthly_cap_bounds_and_hard_block_over_100_usd() -> None:
    assert DEFAULT_MONTHLY_CAP_USD == 30.0
    assert HARD_MAX_MONTHLY_CAP_USD == 100.0
    assert validate_monthly_cap_usd(30.0) == 30.0
    assert validate_monthly_cap_usd(65.5) == 65.5
    assert validate_monthly_cap_usd(100.0) == 100.0
    with pytest.raises(ValueError, match="FIDUCIARY_HARD_CAP_BLOCK"):
        validate_monthly_cap_usd(100.01)
    with pytest.raises(ValueError, match="below minimum"):
        validate_monthly_cap_usd(29.99)


def test_two_phase_atomic_escrow_reserve_settle_and_double_settle_block() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=store)
    res_a = gov.reserve_escrow(
        run_id="MAIDEN-TEST-01",
        shape="l4-4c16g",
        task_count=1,
        timeout_s=900.0,
        month_key="2026-12",
        human_fiduciary_signoff=True,
    )
    assert res_a["ok"] is True
    assert res_a["effective_shape"] == "l4-4c16g"
    assert res_a["auto_downgraded_to_cpu_free"] is False
    assert res_a["escrowed_usd"] == pytest.approx(0.26163, abs=1e-5)
    g1 = store.get_generation(TIER2_L4_BUDGET_LEDGER_BLOB)
    assert g1 > 0

    res_b = gov.settle_lease(run_id="MAIDEN-TEST-01", actual_wall_s=12.0, month_key="2026-12")
    assert res_b["ok"] is True
    assert res_b["settled_usd"] == pytest.approx(0.0002907 * 60.0, abs=1e-5)
    assert res_b["released_escrow_usd"] > 0.24
    assert store.get_generation(TIER2_L4_BUDGET_LEDGER_BLOB) > g1

    with pytest.raises(ValueError, match="already settled"):
        gov.settle_lease(run_id="MAIDEN-TEST-01", actual_wall_s=12.0, month_key="2026-12")

    summary = gov.summarize_month("2026-12")
    assert summary["active_escrow_reserved_usd"] == 0.0
    assert summary["settled_spend_usd"] == pytest.approx(res_b["settled_usd"], abs=1e-5)


def test_budget_exhaustion_auto_downgrades_to_cpu_free() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=store)
    # 14 * (8 * 0.26163) = 29.30256 <= 30.00 leaves $0.69744 (< $2.09304 required for next 8-task lease)
    for idx in range(14):
        rid = f"BURN-{idx:03d}"
        gov.reserve_escrow(
            run_id=rid,
            shape="l4-4c16g",
            task_count=8,
            timeout_s=900.0,
            month_key="2026-12",
            human_fiduciary_signoff=True,
        )
        gov.settle_lease(run_id=rid, actual_wall_s=900.0, month_key="2026-12")

    downgraded = gov.reserve_escrow(
        run_id="OVER-CAP-001",
        shape="l4-4c16g",
        task_count=8,
        timeout_s=900.0,
        month_key="2026-12",
        human_fiduciary_signoff=True,
    )
    assert downgraded["effective_shape"] == "cpu-free"
    assert downgraded["auto_downgraded_to_cpu_free"] is True
    assert downgraded["escrowed_usd"] == 0.0
    settled = gov.settle_lease(run_id="OVER-CAP-001", actual_wall_s=10.0, month_key="2026-12")
    assert settled["settled_usd"] == 0.0


def test_z3_tier2_governor_catches_9_traps_and_8_mutants() -> None:
    gate = Z3Tier2L4FiduciaryGovernor()
    trap_res = gate.run_sabotage_trap_suite()
    assert trap_res["ok"] is True
    assert trap_res["tier2_z3_sabotage_traps_caught"] >= 8
    assert trap_res["tier2_z3_sabotage_traps_caught"] == trap_res["tier2_z3_sabotage_traps_total"]
    assert trap_res["z3_python_parity_100pct"] is True

    mut_res = run_tier2_governor_mutant_kill_audit()
    assert mut_res["ok"] is True
    assert mut_res["mutants_killed"] == mut_res["mutants_total"] == 8
    assert mut_res["tier2_mutant_kill_ratio"] == 1.0


def test_tf32_ban_and_fp32_highest_plus_f64_reduction() -> None:
    prec = verify_tf32_ban_and_mixed_precision_reduction(seed=190)
    assert prec["ok"] is True
    assert prec["tf32_simulated_rel_err"] > 1e-4
    assert prec["fp32_highest_f64_rel_err"] < 1e-5
    assert prec["jax_default_matmul_precision_enforced"] == "highest"
    assert prec["jax_enable_x64_enforced"] is True


@pytest.fixture(scope="module")
def _shared_smoke_burst_env(
    dreamland_session_acceleration: pathlib.Path,
) -> tuple[DreamScopedStore, dict[str, Any]]:
    import hashlib
    import os
    from dream_mcp.json_strict import strict_json_loads

    h = hashlib.sha256()
    for rel in ("src/dreamland/l4_gpu_runner.py", "src/dreamland/l4_tier2_governor.py"):
        st = (REPO_ROOT / rel).stat()
        h.update(f"{rel}:{st.st_mtime_ns}:{st.st_size}|".encode("utf-8"))
    slot = dreamland_session_acceleration / f"v190_smoke_burst_{h.hexdigest()[:20]}.json"
    if slot.is_file():
        try:
            doc = strict_json_loads(slot.read_text(encoding="utf-8"))
            raw = InMemoryGcsStore()
            for k, pair in (doc.get("objects") or {}).items():
                raw._objects[str(k)] = (str(pair[0]).encode("utf-8"), int(pair[1]))
            return DreamScopedStore(raw), dict(doc["burst"])
        except Exception:
            pass

    raw = InMemoryGcsStore()
    scoped = DreamScopedStore(raw)
    runner = L4ServerlessSleepRunner(store=scoped)
    burst = runner.run_coalesced_burst(
        run_id="ATDREAM-READ-TEST",
        shape="cpu-free",
        scale="smoke",
        persist_gcs=True,
        is_self_check=True,
    )
    try:
        objs = {k: [v[0].decode("utf-8"), int(v[1])] for k, v in raw._objects.items()}
        tmp_s = slot.with_suffix(f".{os.getpid()}.tmp")
        tmp_s.write_text(strict_json_dumps({"burst": burst, "objects": objs}), encoding="utf-8")
        tmp_s.replace(slot)
    except Exception:
        pass
    return scoped, burst


def test_four_coalesced_gpu_workloads_and_hardware_anti_spoof(
    _shared_smoke_burst_env: tuple[DreamScopedStore, dict[str, Any]],
) -> None:
    store, burst = _shared_smoke_burst_env
    assert burst["ok"] is True
    assert burst["four_coalesced_gpu_workloads_verified"] is True
    assert burst["spurious_noise_laws_admitted"] == 0
    assert burst["conj_auto_116_reserved_unminted"] is True
    assert set(burst["workloads"].keys()) == {
        "w1_mjx_4096",
        "w2_latent_egraph",
        "w3_dpp_fuzz_map_elites",
        "w4_full_sbs_stereo_zncc",
    }
    assert all(w["ok"] is True for w in burst["workloads"].values())
    assert store.get_generation(LATEST_L4_SLEEP_JOB_RECEIPT_BLOB) > 0

    spoof_check = attest_runtime_hardware(claimed_gpu_l4=True)
    assert spoof_check["l4_hardware_truthfulness_verified"] is True
    if not spoof_check["nvidia_l4_detected"]:
        assert spoof_check["spoofed_gpu_claim_detected_and_rejected"] is True


def test_lean_http_dockerfiles_and_import_latency_under_250ms() -> None:
    imp = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert imp["ok"] is True, imp
    for name in ("Dockerfile", "Dockerfile.dream"):
        txt = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "jax[cuda12]" not in txt
        assert "mujoco-mjx" not in txt
    l4_df = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "jax[${JAX_EXTRAS}]" in l4_df
    assert "mujoco-mjx" in l4_df
    assert "XLA_PYTHON_CLIENT_PREALLOCATE=false" in l4_df
    assert "libegl1" in l4_df


def test_tier2_l4_audit_cached_and_scripts_syntax() -> None:
    aud = run_tier2_l4_v190_audit(REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["tier2_z3_sabotage_traps_caught"] >= 8
    assert aud["tier2_mutant_kill_ratio"] == 1.0
    assert aud["tf32_ban_fp32_highest_plus_f64_reduction_verified"] is True
    assert aud["four_coalesced_gpu_workloads_verified"] is True
    assert aud["l4_hardware_truthfulness_verified"] is True
    assert all(aud["scripts_bash_n_checks"].values())

    proc = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "provision_tier2_l4_job.sh"), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "set-cleanup-policies" in proc.stdout
    assert "dream-l4-sleep-job" in proc.stdout


def test_at_dream_zero_refresh_tier2_l4_routes_and_bus_cache(
    _shared_smoke_burst_env: tuple[DreamScopedStore, dict[str, Any]],
) -> None:
    scoped, _burst = _shared_smoke_burst_env
    bus = DreamWorkOrderBus(scoped)
    s1 = bus.read_l4_tier2_budget_summary()
    s2 = bus.read_l4_tier2_budget_summary()
    assert s1 == s2 and s1["default_monthly_cap_usd"] == 30.0

    svc = DreamMcpService(scoped)
    for act in ("TIER2_L4_STATUS", "READ_LATEST_L4_JOB", "TIER2_BUDGET_AUDIT"):
        out = svc.call_tool("dream", {"mode": "PUBSUB_SLEEP_JOBS", "action": act})
        assert out["ok"] is True
        assert out["overlay_mutated"] is False
        assert out["conj_auto_116_reserved_unminted"] is True

    hot = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_L4_JOB"})
    assert hot["ok"] is True
    assert hot["latest_l4_sleep_job_receipt"]["run_id"] == "ATDREAM-READ-TEST"
    assert scoped.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_http_health_console_sse_and_observatory_tier2_l4() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=scoped)
    client = TestClient(app)

    hd = client.get("/health").json()
    assert hd["version"] == "24.1.0"
    assert hd["tool_count"] == 10
    assert hd["tier2_l4_v190_ready"] is True
    assert hd["tier2_l4_v190_telemetry"]["default_monthly_cap_usd"] == 30.0
    assert hd["tier2_l4_v190_telemetry"]["hard_max_monthly_cap_usd"] == 100.0

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="tier2-l4-v190-badge"' in con.text
    assert 'id="tier2-l4-v190-card"' in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: tier2_l4_v190_telemetry" in sse.text

    obs = client.get("/observatory")
    assert obs.status_code == 200
    assert "panel-tier2-l4-jobs" in obs.text
    assert "innerHTML" not in obs.text


def test_drive_feed_renders_tier2_l4_section_without_raw_drive_ids() -> None:
    mod = _load_drive_feed_mod()
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        l4_receipt={
            "run_id": "DRIVE-FEED-T2-01",
            "effective_shape": "cpu-free",
            "quota_status": "L4_QUOTA_ZERO",
            "settled_usd": 0.0,
            "escrowed_usd": 0.0,
            "hardware_attestation": {"nvidia_l4_detected": False},
        },
        l4_budget_summary={
            "active_monthly_cap_usd": 30.0,
            "settled_spend_usd": 0.0,
            "active_escrow_reserved_usd": 0.0,
        },
    )
    assert "Latest Tier-2 Serverless L4" in md
    assert "DRIVE-FEED-T2-01" in md
    assert "drive.google.com/drive/folders/" not in md


def test_cli_sleep_job_tier2_commands(capsys: pytest.CaptureFixture[str]) -> None:
    rc1 = cli_main(["sleep-job", "--action", "tier2-audit", "--repo-root", str(REPO_ROOT), "--json"])
    assert rc1 == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["ok"] is True
    assert out1["tier2_z3_sabotage_traps_caught"] >= 8

    rc2 = cli_main(["sleep-job", "--action", "budget-audit", "--json"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["ok"] is True
    assert out2["default_monthly_cap_usd"] == 30.0


def test_read_latest_l4_receipt_missing_returns_graceful_fallback() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    res = read_latest_l4_sleep_job_receipt(store=scoped, repo_root=REPO_ROOT, local_fallback_path=None)
    assert res["ok"] is True
    assert res["at_dream_direct_l4_receipt_read_verified"] is True


@pytest.mark.deep
def test_deep_tier2_z3_exhaustive_truth_table_parity() -> None:
    gate = Z3Tier2L4FiduciaryGovernor()
    base = {
        "gpu_count": 1,
        "cpu_vcpu": 4,
        "memory_gib": 16,
        "gpu_zonal_redundancy_enabled": False,
        "gpu_rate_usd_per_s": 0.0001867,
        "max_retries": 0,
        "min_instances": 0,
        "task_timeout_s": 900.0,
        "task_count": 1,
        "monthly_cap_usd": 30.0,
        "settled_spend_usd": 0.0,
        "active_escrow_usd": 0.0,
        "required_escrow_usd": 0.26163,
        "human_fiduciary_signoff": True,
        "jax_default_matmul_precision": "highest",
        "jax_enable_x64": True,
        "mint_conj_auto_116_on_synthetic": False,
        "physical_xreal_usb_attached": False,
        "auto_downgrade_to_cpu_free": False,
    }
    res_ok = gate.verify_dispatch_plan(base, use_z3=True)
    assert res_ok["safe"] is True and res_ok["z3_python_parity"] is True
    for bad in (
        {**base, "monthly_cap_usd": 100.01},
        {**base, "gpu_zonal_redundancy_enabled": True},
        {**base, "max_retries": 1},
        {**base, "min_instances": 1},
        {**base, "jax_default_matmul_precision": "default"},
        {**base, "jax_enable_x64": False},
        {**base, "settled_spend_usd": 30.0},
        {**base, "mint_conj_auto_116_on_synthetic": True},
        {**base, "human_fiduciary_signoff": False},
    ):
        r = gate.verify_dispatch_plan(bad, use_z3=True)
        assert r["safe"] is False and r["z3_python_parity"] is True


@pytest.mark.deep
def test_deep_tier2_production_scale_cpu_free_4_workloads() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(store=store)
    burst = runner.run_coalesced_burst(
        run_id="DEEP-PROD-CPU-FREE",
        shape="cpu-free",
        scale="production",
        persist_gcs=True,
        is_self_check=True,
    )
    assert burst["ok"] is True
    assert burst["four_coalesced_gpu_workloads_verified"] is True
    assert burst["workloads"]["w1_mjx_4096"]["num_worlds"] == 4096
    assert burst["workloads"]["w2_latent_egraph"]["spurious_noise_laws_admitted"] == 0
    assert burst["workloads"]["w4_full_sbs_stereo_zncc"]["full_sbs_width"] == 3840
    assert burst["workloads"]["w4_full_sbs_stereo_zncc"]["full_sbs_height"] == 1080


@pytest.mark.deep
def test_deep_tier2_cas_contention_and_month_rollover() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=store)
    for mkey in ("2026-12", "2027-01"):
        r = gov.reserve_escrow(
            run_id=f"ROLL-{mkey}",
            shape="l4-4c16g",
            task_count=1,
            timeout_s=300.0,
            month_key=mkey,
            human_fiduciary_signoff=True,
        )
        assert r["effective_shape"] == "l4-4c16g"
        s = gov.settle_lease(run_id=f"ROLL-{mkey}", actual_wall_s=30.0, month_key=mkey)
        assert s["settled_usd"] > 0.0
    assert gov.summarize_month("2026-12")["settled_spend_usd"] > 0.0
    assert gov.summarize_month("2027-01")["settled_spend_usd"] > 0.0


@pytest.mark.deep
def test_deep_idempotent_v190_epoch_harness_in_temp_sandbox(tmp_path: pathlib.Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
    mem_store = DreamScopedStore(InMemoryGcsStore())

    common_kwargs: dict[str, Any] = {
        "journals_dir": jdir,
        "sidecars_dir": sdir,
        "capsule_path": tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        "brief_path": tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        "scorecard_path": tmp_path / "AUTONOMY_SCORECARD.md",
        "omnibus_v190_path": tmp_path / "NOTEBOOK_V9_TO_V190_OMNIBUS.md",
        "morning_postcard_path": tmp_path / "latest_morning_postcard.json",
        "repo_root": REPO_ROOT,
        "store": mem_store,
        "defer_store_writes": True,
        "write_docs": False,
        "inline_completion_bytes": 2400,
        "deep_tier_duration_s": 100.0,
        "deep_tier_pytest_passed": 170,
        "actual_spend_executed_usd": 0.0,
        "live_github_actions_main_and_tag_green": True,
        "cloud_run_deployed_v190": True,
        "simd_pytest_telemetry": {"full_suite_duration_s": 12.1, "passed": 689, "failed": 0},
    }
    r1 = FreeRunningAutonomyHarness.run_tier2_l4_v190_epoch(**common_kwargs)
    assert r1["ok"] is True
    assert r1["acceptance_predicate_report"]["passed"] is True
    n1 = r1["journal_manifest"]["total_entries"]
    h1 = r1["merkle_head_sha256"]

    r2 = FreeRunningAutonomyHarness.run_tier2_l4_v190_epoch(**common_kwargs)
    assert r2["ok"] is True
    assert r2["journal_manifest"]["total_entries"] == n1
    assert r2["merkle_head_sha256"] == h1
    tel = r2["tier2_l4_v190_telemetry"]
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["tier2_z3_sabotage_traps_caught"] >= 8
    assert tel["tier2_mutant_kill_ratio"] == 1.0
    assert tel["dream_tool_count"] == 10
    assert len(strict_json_dumps(tel).encode("utf-8")) <= 24_576


@pytest.mark.deep
def test_deep_tier2_l4_manifest_flags_and_deploy_airgap(tmp_path: pathlib.Path) -> None:
    proc_block = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--apply",
        ],
        env={"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_block.returncode != 0
    assert "FIDUCIARY_AIR_GAP_BLOCK" in proc_block.stderr

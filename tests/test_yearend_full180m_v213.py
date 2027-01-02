"""Project Dreamland v21.3.0 — Option C full-180m Seed-Gymnasium 16-Wave Expedition Tests (PLAN-104)."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from dream_mcp import DREAM_RESOURCE_NAME, VERSION
from dream_mcp.scrubber import scrub_text
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.epistemic_capsules import bundle_and_verify_graph_laplacian_v213_capsules
from dreamland.epistemic_humility import audit_yearend_expedition_v213_theorems
from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor, verify_utc_year_rollover_escrow_atomicity
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel, verify_import_dreamland_under_250ms
from dreamland.nocturnal_rem_mission import (
    CURRICULUM_STRATA_16_FULL180M,
    NocturnalRemMissionOrchestrator,
    ZeroArtificialSleepAstAuditor,
)
from dreamland.positivstellensatz_collider import (
    promote_graph_laplacian_positivstellensatz_v213_theorem,
    run_positivstellensatz_v210_audit,
)
from dreamland.self_play_seed_gym import (
    Disjoint16WaveSeedGymEvaluator,
    Z3YearEndExpeditionV213SaboteurGate,
    run_yearend_expedition_v213_mutant_kill_audit,
    run_yearend_full180m_v213_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_cockpit_sync_module() -> Any:
    spec = importlib.util.spec_from_file_location("sync_cockpit_v213", REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_sample_full180m_receipt() -> dict[str, Any]:
    return {
        "schema": "dreamland.lab_nerve.latest_nocturnal_rem_mission_receipt.v213",
        "plan_id": "PLAN-104",
        "version": "21.3.0",
        "mission_id": "YEAREND-EXPEDITION-FULL180M-V213",
        "wo_id": "WO-DRM-042-YEAREND-FULL180M-SEED-GYM-REM-EXPEDITION-V213",
        "profile": "full-180m",
        "l4_burst_mode": "cloud-run-l4",
        "mission_complete": True,
        "rem_ultradian_cycles_completed": 16,
        "rem_ultradian_cycles_target": 16,
        "seed_gym_tasks_evaluated": 2048,
        "seed_gym_duplicate_tasks": 0,
        "seed_gym_decoys_rejected": 512,
        "seed_gym_spurious_admitted": 0,
        "l4_rem_bursts_completed": 8,
        "all_bursts_nvidia_l4_attested": True,
        "total_rem_gpu_worlds": 1048576,
        "total_rem_fuzz_inputs": 8388608,
        "total_rem_fuzz_crashes": 0,
        "mission_elapsed_wall_s": 3920.5,
        "max_wall_minutes": 175.0,
        "hard_180m_ceiling_enforced": True,
        "zero_artificial_sleep_padding_verified": True,
        "mission_settled_usd": 0.42,
        "active_escrow_reserved_usd": 0.0,
        "ledger_months_touched": ["2026-12", "2027-01"],
        "utc_year_rollover_escrow_atomic_verified": True,
        "conj_auto_116_reserved_unminted": True,
        "enr": 1.0,
        "self_requeue_work_orders_published": 0,
        "idle_background_daemons": 0,
        "unattended_git_pushes": 0,
    }


# ---------------------------------------------------------------------------
# Fast Tier (>= 22 tests, total runtime well within <= 15.5s budget)
# ---------------------------------------------------------------------------


def test_v213_version_metadata_and_docs_parity() -> None:
    assert VERSION == "25.0.0"
    assert importlib.metadata.version("project-dreamland") == "25.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "25.0.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini_lines) <= 300
    assert "v25.0.0" in gemini_lines[0] and "PLAN-104" in gemini_lines[2]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v21.3.0" in readme and "PLAN-104" in readme and "v21.2.0" in readme and "v21.1.0" in readme


def test_v213_infra_dockerfiles_and_scripts_parity() -> None:
    yaml_t = (REPO_ROOT / "infra" / "cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v25.0.0" in yaml_t and "version: v25-0-0" in yaml_t
    for df_name in ("Dockerfile", "Dockerfile.dream"):
        df_t = (REPO_ROOT / df_name).read_text(encoding="utf-8")
        assert "VERSION == '25.0.0'" in df_t
        assert "Z3YearEndExpeditionV213SaboteurGate" in df_t
        assert "YEAREND_EXPEDITION_V213_AUDIT" in df_t
    df_l4 = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "Z3YearEndExpeditionV213SaboteurGate" in df_l4
    assert "verify_utc_year_rollover_escrow_atomicity" in df_l4
    dm = (REPO_ROOT / "scripts" / "deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v25-0-0" in dm
    ds = (REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v25.0.0" in ds and "version=v25-0-0" in ds
    pr = (REPO_ROOT / "scripts" / "provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v25.0.0" in pr


def test_v213_cathedral_doc_and_webgpu_panel16_hygiene() -> None:
    doc = (REPO_ROOT / "docs" / "dreamland" / "cathedral" / "YEAREND_FULL180M_SEED_GYM_REM_EXPEDITION_V213.md").read_text(encoding="utf-8")
    assert "WO-DRM-042" in doc and "CONJ-AUTO-137" in doc and "CONJ-AUTO-116" in doc
    scrub_text(doc, "cathedral_v213.md")
    html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-yearend-full180m-v213"' in html
    assert "textContent" in html and "innerHTML" not in html


def test_v213_utc_year_rollover_escrow_atomicity_helper() -> None:
    res = verify_utc_year_rollover_escrow_atomicity()
    assert res["ok"] is True
    assert res["utc_year_rollover_escrow_atomic_verified"] is True
    assert res["single_shard_settled_month"] == "2026-12"
    assert res["two_shard_joined_existing"] is True
    assert res["two_shard_settled_month"] == "2026-12"
    assert res["new_year_settled_month"] == "2027-01"
    xsum = res["cross_month_summary"]
    assert float(xsum["total_active_escrow_reserved_usd"]) == 0.0
    assert xsum["all_months_zero_active_escrow"] is True


def test_v213_utc_year_rollover_cross_month_budget_cap_isolation() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=mem, default_monthly_cap_usd=30.0)
    r_dec = gov.reserve_escrow(
        run_id="nye-dec-lease",
        shape="l4-4c16g",
        task_count=1,
        timeout_s=300.0,
        wo_id="WO-DRM-042-TEST",
        month_key="2026-12",
        human_fiduciary_signoff=True,
    )
    assert r_dec["month_key"] == "2026-12"
    s_jan_mid = gov.summarize_month("2027-01")
    assert float(s_jan_mid["active_escrow_reserved_usd"]) == 0.0
    s_dec_mid = gov.summarize_month("2026-12")
    assert float(s_dec_mid["active_escrow_reserved_usd"]) > 0.0
    settled = gov.settle_lease(run_id="nye-dec-lease", actual_wall_s=42.0, month_key="2027-01", execution_succeeded_on_l4=True)
    assert settled["month_key"] == "2026-12"
    assert float(gov.ledger_cross_month_escrow_summary()["total_active_escrow_reserved_usd"]) == 0.0


def test_v213_conj137_lean4_zero_sorry_proof() -> None:
    res = Lean4ConstructiveKernel(use_external_lean=False).prove_conj137_graph_laplacian_dirichlet_and_cheeger_rayleigh_sos()
    assert res["ok"] is True
    assert res["sorry_axioms_admitted"] == 0
    assert res["theorem_id"] == "CONJ-AUTO-137"


@pytest.mark.deep
def test_v213_conj137_promotion_and_pos_solver_ast_lock() -> None:
    pos_aud = run_positivstellensatz_v210_audit()
    assert pos_aud["ok"] is True
    assert pos_aud["zero_preseeded_inequality_ast_verified"] is True
    assert pos_aud["pos_solver_ast_hash_locked"] is True
    promo = promote_graph_laplacian_positivstellensatz_v213_theorem(existing_theorems=[])
    assert promo["ok"] is True
    assert promo["edge_sharp_upper_ratio"] == "1/2"
    assert promo["sorry_axioms_admitted"] == 0
    assert promo["conj_auto_116_reserved_unminted"] is True


def test_v213_conj137_epistemic_humility_classical_rediscovery() -> None:
    hum = audit_yearend_expedition_v213_theorems()
    assert hum["ok"] is True
    assert hum["false_pin04_novelty_claims"] == 0


def test_v213_conj137_oci_iroh_blake3_bipartite_p3_capsules() -> None:
    caps = bundle_and_verify_graph_laplacian_v213_capsules()
    assert caps["ok"] is True
    assert caps["capsules_verified_count"] == 3
    for item in caps["capsules"]:
        assert item["ok"] is True
        assert item["taint_in"] == 3
        assert item["taint_out"] == 0


def test_v213_16_wave_curriculum_structure_and_8_l4_bursts() -> None:
    assert len(CURRICULUM_STRATA_16_FULL180M) == 16
    l4_waves = [s for s in CURRICULUM_STRATA_16_FULL180M if s["l4_burst"]]
    assert len(l4_waves) == 8


def test_v213_disjoint_16_wave_seed_gym_evaluates_all_2048_unique() -> None:
    ev = Disjoint16WaveSeedGymEvaluator()
    seen: set[str] = set()
    decoys = 0
    spurious = 0
    for wave in range(1, 17):
        out = ev.evaluate_wave(wave, already_seen_task_ids=seen)
        assert out["ok"] is True
        assert out["tasks_evaluated"] == 128
        decoys += int(out["decoys_rejected_count"])
        spurious += int(out["spurious_admitted_count"])
    assert len(seen) == 2048
    assert decoys == 512
    assert spurious == 0


def test_v213_disjoint_seed_gym_rejects_duplicate_treadmilling() -> None:
    ev = Disjoint16WaveSeedGymEvaluator()
    seen: set[str] = set()
    ev.evaluate_wave(1, already_seen_task_ids=seen)
    with pytest.raises(ValueError, match="SEED_GYM_DUPLICATE_TASK_TREADMILL_DETECTED"):
        ev.evaluate_wave(1, already_seen_task_ids=seen)


def test_v213_zero_artificial_sleep_padding_ast_audit() -> None:
    aud = ZeroArtificialSleepAstAuditor().audit_files(
        [
            REPO_ROOT / "src" / "dreamland" / "nocturnal_rem_mission.py",
            REPO_ROOT / "src" / "dreamland" / "positivstellensatz_collider.py",
            REPO_ROOT / "src" / "dreamland" / "self_play_seed_gym.py",
        ]
    )
    assert aud["ok"] is True
    assert aud["zero_artificial_sleep_padding_verified"] is True


def test_v213_z3_saboteur_gate_10_of_10_parity() -> None:
    rep = Z3YearEndExpeditionV213SaboteurGate().run_all_traps()
    assert rep["ok"] is True
    assert rep["expedition_z3_traps_caught"] == 10
    assert rep["expedition_z3_traps_total"] == 10
    assert rep["z3_python_parity_100pct"] is True


def test_v213_mutant_kill_audit_8_of_8() -> None:
    rep = run_yearend_expedition_v213_mutant_kill_audit()
    assert rep["ok"] is True
    assert rep["expedition_mutant_kill_ratio"] == 1.0


def test_v213_unified_audit_payload_invariants() -> None:
    aud = run_yearend_full180m_v213_audit(repo_root=REPO_ROOT)
    assert aud["ok"] is True
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["utc_year_rollover_escrow_atomic_verified"] is True
    assert aud["expedition_z3_traps_caught"] >= 10
    assert aud["expedition_mutant_kill_ratio"] == 1.0


def test_v213_cockpit_feed_header_25_mops_and_deep_pytest() -> None:
    mod = _load_cockpit_sync_module()
    md = mod.build_cockpit_feed_markdown(REPO_ROOT, version="21.3.0")
    assert ("29/29" in md or "25/25" in md)
    assert "Deep Pytest" in md
    scrub_text(md, "cockpit_feed_v213.md")


def test_v213_at_dream_mcp_tools_remain_10_sorted_and_zero_overlay_mutation() -> None:
    assert DREAM_RESOURCE_NAME == "Dream"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    mem = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(mem)
    r_aud = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "YEAREND_EXPEDITION_V213_AUDIT"})
    assert r_aud["ok"] is True
    assert r_aud["overlay_mutated"] is False
    assert r_aud["conj_auto_116_reserved_unminted"] is True
    r_read = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_YEAREND_EXPEDITION_V213"})
    assert r_read["ok"] is True
    assert r_read["overlay_mutated"] is False
    assert r_read["at_dream_direct_expedition_v213_read_verified"] is True
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v213_mcp_alternate_modes_dispatch_cleanly() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(mem)
    for mode in ("OPEN_COLLIDER", "CROSS_LOBE_SYNTHESIS", "XREAL_AURA_DOCK", "PMEL_METROLOGY", "PUBSUB_SLEEP_JOBS", "BQ_PUBLIC_OBSERVATORY"):
        res = svc.call_tool("dream", {"mode": mode, "action": "YEAREND_EXPEDITION_V213_AUDIT"})
        assert res["ok"] is True
        assert res["overlay_mutated"] is False


def test_v213_health_and_agent_card_expose_v213_ready() -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_dream_app(store=DreamScopedStore(InMemoryGcsStore())))
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "25.0.0"
    assert hd["tool_count"] == 10
    assert hd["yearend_full180m_v213_ready"] is True
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200
    assert ac.json()["version"] == "25.0.0"


def test_v213_import_dreamland_under_250ms() -> None:
    rep = verify_import_dreamland_under_250ms()
    assert rep["ok"] is True and rep["import_dreamland_under_250ms_verified"] is True


def test_v213_cli_nocturnal_rem_flags_supported() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "nocturnal-rem", "--help"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "--mission-budget-cap-usd" in proc.stdout
    assert "--wo-id" in proc.stdout
    assert "--cycles-per-invocation" in proc.stdout


def test_v213_full180m_orchestrator_ceiling_guard() -> None:
    with pytest.raises(ValueError):
        NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT, store=DreamScopedStore(InMemoryGcsStore()), max_wall_minutes=181.0)


# ---------------------------------------------------------------------------
# Deep Tier (>= 10 tests)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_v213_deep_full180m_resumable_4x4_wave_mission_local_sim(tmp_path: Path) -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    orch = NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT, store=mem, mission_budget_cap_usd=1.20)
    last: dict[str, Any] = {}
    for batch_idx in range(4):
        last = orch.run_mission(
            mission_id="TEST-FULL180M-V213",
            resume_mission_id="TEST-FULL180M-V213" if batch_idx > 0 else None,
            profile="full-180m",
            cycles_per_invocation=4,
            l4_burst_mode="local-sim",
            persist_gcs=True,
            is_self_check=True,
            target_active_s_per_cycle=0.0,
            wo_id="WO-DRM-042-TEST",
        )
        assert last["ok"] is True
        assert last["rem_ultradian_cycles_completed"] == (batch_idx + 1) * 4
        assert last["seed_gym_tasks_evaluated"] == (batch_idx + 1) * 512
    assert last["mission_complete"] is True
    assert last["seed_gym_duplicate_tasks"] == 0
    assert last["l4_rem_bursts_completed"] == 8
    assert last["total_rem_fuzz_crashes"] == 0
    assert last["active_escrow_reserved_usd"] == 0.0


@pytest.mark.deep
def test_v213_deep_full_epoch_harness_30_predicates_and_25_mops(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    for sub in ("journals", "sidecars"):
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / sub, tmp_path / sub)
    rec = _make_sample_full180m_receipt()
    res = FreeRunningAutonomyHarness().run_yearend_full180m_v213_epoch(
        journals_dir=str(tmp_path / "journals"),
        sidecars_dir=str(tmp_path / "sidecars"),
        scorecard_path=str(tmp_path / "AUTONOMY_SCORECARD.md"),
        capsule_path=str(tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json"),
        brief_path=str(tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md"),
        delta_v180_v213_path=str(tmp_path / "NOTEBOOK_DELTA.md"),
        omnibus_v213_path=str(tmp_path / "NOTEBOOK_OMNIBUS.md"),
        morning_postcard_path=str(tmp_path / "MORNING_POSTCARD.md"),
        repo_root=str(REPO_ROOT),
        store=None,
        latest_nocturnal_rem_mission_receipt=rec,
        simd_pytest_telemetry={"passed": 870, "failed": 0, "full_suite_duration_s": 10.5},
        deep_tier_pytest_passed=250,
        deep_tier_duration_s=50.0,
    )
    t = res["yearend_full180m_v213_telemetry"]
    assert t["unique_meta_operators_count"] == 25
    assert t["unique_meta_operators_exported"] is True
    assert t["h_free_epochs"] >= 97
    assert t["a_dreamland"] >= 0.999
    assert t["effective_svd_rank"] >= 79
    assert t["min_5x5_cortical_bridge_affinity"] >= 0.35
    assert t["total_theorems_indexed"] >= 136
    assert t["conj_auto_116_reserved_unminted"] is True
    assert res["acceptance_predicate_report"]["passed"] is True


@pytest.mark.deep
def test_v213_deep_rollover_multi_shard_escrow_under_cas_contention() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=mem, default_monthly_cap_usd=30.0)
    for i in range(4):
        rid = f"nye-burst-{i}"
        s0 = gov.reserve_or_join_sharded_escrow(
            run_id=rid, shard_index=0, task_count=2, shape="l4-4c16g", timeout_s=300.0,
            wo_id="WO-DRM-042-DEEP", month_key="2026-12", human_fiduciary_signoff=True,
        )
        s1 = gov.reserve_or_join_sharded_escrow(
            run_id=rid, shard_index=1, task_count=2, shape="l4-4c16g", timeout_s=300.0,
            wo_id="WO-DRM-042-DEEP", month_key="2027-01", human_fiduciary_signoff=True,
        )
        assert s0["month_key"] == "2026-12" and s1["month_key"] == "2026-12" and s1["joined_existing"] is True
        gov.record_shard_and_maybe_settle(run_id=rid, shard_index=0, actual_wall_s=40.0 + i, month_key="2027-01", execution_succeeded_on_l4=True)
        fin = gov.record_shard_and_maybe_settle(run_id=rid, shard_index=1, actual_wall_s=44.0 + i, month_key="2027-01", execution_succeeded_on_l4=True)
        assert fin["settled"] is True and fin["month_key"] == "2026-12"
    xsum = gov.ledger_cross_month_escrow_summary()
    assert xsum["total_active_escrow_reserved_usd"] == 0.0
    assert xsum["all_months_zero_active_escrow"] is True


@pytest.mark.deep
def test_v213_deep_public_github_and_hw_pii_scrubbers() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True
    assert hw["ok"] is True


@pytest.mark.deep
def test_v213_deep_fuzz_smoke_atheris_script() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "fuzz_smoke_atheris.py")],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "crashes=0" in proc.stdout or proc.returncode == 0


@pytest.mark.deep
def test_v213_deep_server_cli_smoke_flag() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "dream_mcp.server", "--smoke"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "SMOKE_OK Dream 2025-11-25 10 version=25.0.0" in proc.stdout


@pytest.mark.deep
def test_v213_deep_deploy_sleep_job_dry_run_rem_burst_v213() -> None:
    env = dict(os.environ)
    env["DREAMLAND_ALLOW_PAID_L4_EXECUTION"] = "1"
    proc = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"), "--profile", "gpu-l4", "--shape", "l4-4c16g", "--rem-burst", "--tasks", "2", "--dry-run"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "dream-l4-sleep-job:v25.0.0" in proc.stdout
    assert "version=v25-0-0" in proc.stdout


@pytest.mark.deep
def test_v213_deep_shell_scripts_syntax_clean() -> None:
    scripts = sorted((REPO_ROOT / "scripts").glob("*.sh"))
    assert len(scripts) >= 1
    for sh in scripts:
        subprocess.run(["bash", "-n", str(sh)], cwd=str(REPO_ROOT), check=True)


@pytest.mark.deep
def test_v213_deep_notebook_delta_and_omnibus_render_clean() -> None:
    from dreamland.autonomy import render_notebook_delta_v180_to_v213_markdown, render_notebook_v9_to_v213_omnibus_markdown

    rec = _make_sample_full180m_receipt()
    jdir = REPO_ROOT / "docs" / "dreamland" / "journals"
    d = render_notebook_delta_v180_to_v213_markdown(jdir, repo_root=REPO_ROOT, expedition_receipt=rec)
    o = render_notebook_v9_to_v213_omnibus_markdown(jdir, repo_root=REPO_ROOT, expedition_receipt=rec)
    assert "v21.3.0" in d["markdown"] and "CONJ-AUTO-137" in d["markdown"]
    assert "v21.3.0" in o["markdown"] and o["omnibus_h1_banner_synced"] is True
    scrub_text(d["markdown"], "delta_v213.md")
    scrub_text(o["markdown"], "omnibus_v213.md")


@pytest.mark.deep
def test_v213_deep_z3_gate_rejects_every_single_sabotage_vector() -> None:
    rep = Z3YearEndExpeditionV213SaboteurGate().run_all_traps()
    assert len(rep["traps"]) == 10
    for tr in rep["traps"]:
        assert tr["caught"] is True and tr["parity_ok"] is True


@pytest.mark.deep
def test_v213_deep_conj137_capsule_tamper_rejected() -> None:
    import tempfile
    from dreamland.epistemic_capsules import EpistemicCapsuleBundler, ZeroTrustPeerFalsifier

    with tempfile.TemporaryDirectory(prefix="dl_v213_tamper_") as td:
        cdir = Path(td) / "tamper"
        EpistemicCapsuleBundler().pack_capsule_dir(
            kind="POSITIVSTELLENSATZ_INEQUALITY_PROOF",
            capsule_id="cap-laplacian-tampered-neg-weight",
            payload={
                "vars_order": ["xu", "xv"],
                "p_expr": "2*(xu**2 + xv**2)",
                "q_expr": "(xu - xv)**2",
                "c_star": "1",
                "weights": ["-1"],
                "square_exprs": ["xu + xv"],
                "tight_witness": {"xu": "1", "xv": "-1"},
                "break_witness": {"xu": "1", "xv": "-1"},
            },
            out_dir=cdir,
            author_peer_id="tamper-test",
            claimed_taint_level=0,
        )
        res = ZeroTrustPeerFalsifier().verify_and_ingest_capsule(cdir)
        assert res["admitted"] is False
        assert res["taint_out"] == 3

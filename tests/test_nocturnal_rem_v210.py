"""Project Dreamland v21.0.0 — Zero-Hint Positivstellensatz, Artin Multiplier & Nocturnal REM Mission Tests (PLAN-101)."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_sync_mod():
    p = REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py"
    spec = importlib.util.spec_from_file_location("_sync_drive_v210_test", str(p))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# Fast Tier (>= 26 tests reusing memoized audit cache)
# ---------------------------------------------------------------------------


def test_v210_version_metadata_and_docs() -> None:
    from dream_mcp import VERSION

    assert VERSION == "24.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.0.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert "v24.0.0" in gemini_lines[0]
    assert len(gemini_lines) <= 300
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v21.0.0" in readme and "PLAN-101" in readme and "v20.0.0" in readme
    assert (REPO_ROOT / "docs" / "dreamland" / "cathedral" / "POSITIVSTELLENSATZ_AND_NOCTURNAL_REM_V210.md").is_file()


def test_v210_cached_rem_audit_passes() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["plan_id"] == "PLAN-101"
    assert aud["version"] == "21.0.0"
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["dream_tool_count"] == 10
    assert aud["spurious_noise_laws_admitted"] == 0
    assert aud["sorry_axioms_admitted"] == 0


def test_v210_zero_preseeded_inequality_ast_clean() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["zero_preseeded_inequality_ast_verified"] is True
    assert aud["pos_solver_ast_hash_locked"] is True
    assert len(str(aud["pos_solver_ast_sha256"])) == 64


def test_v210_ast_auditor_catches_banned_lexeme() -> None:
    from dreamland.positivstellensatz_collider import ZeroPreseededInequalityAstAuditor

    leak = "bhatia_" + "davis"
    rep = ZeroPreseededInequalityAstAuditor().audit_solver_source(f"def bad_{leak}(v):\n    return v\n")
    assert rep["ok"] is False
    assert rep["violations"]


def test_v210_zero_artificial_sleep_padding_verified() -> None:
    from dreamland.nocturnal_rem_mission import ZeroArtificialSleepAstAuditor, run_nocturnal_rem_v210_audit

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["zero_artificial_sleep_padding_verified"] is True
    bad = ZeroArtificialSleepAstAuditor().audit_source("import time\ndef f():\n    time." + "sleep(1)\n", label="bad")
    assert bad["ok"] is False


def test_v210_artin_deg6_multiplier_and_scar_logged() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit
    from dreamland.positivstellensatz_collider import SCAR_DEG6_NON_SOS_ID

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["artin_rational_multiplier_recovery_verified"] is True
    ar = aud["positivstellensatz_audit"]["artin_proof"]
    assert ar["scar_record"]["scar_id"] == SCAR_DEG6_NON_SOS_ID
    assert ar["direct_sos_infeasible"] is True
    assert ar["multiplier_expr"] == "x**2 + y**2"


def test_v210_dual_tightness_and_loose_trophy_rejection() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit
    from dreamland.positivstellensatz_collider import verify_sos_certificate_exact

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["dual_tightness_witness_verified"] is True
    assert aud["loose_bound_trophies_rejected"] is True
    bad_loose = verify_sos_certificate_exact(
        vars_order=("x", "y"),
        p_expr="x**2 + y**2",
        q_expr="x*y",
        c_star="1",
        weights=["1", "1"],
        square_exprs=["x - y", "0"],
        tight_witness={"x": 1, "y": 1},
        break_witness={"x": 1, "y": 1},
    )
    assert bad_loose["ok"] is False


def test_v210_negative_sos_weight_rejected() -> None:
    from dreamland.positivstellensatz_collider import verify_sos_certificate_exact

    bad = verify_sos_certificate_exact(
        vars_order=("x", "y"),
        p_expr="x**2 + y**2",
        q_expr="x*y",
        c_star="2",
        weights=["-1"],
        square_exprs=["x - y"],
        tight_witness={"x": 1, "y": 1},
        break_witness={"x": 1, "y": 1},
    )
    assert bad["ok"] is False


def test_v210_exact_ldlt_rational_identity() -> None:
    from fractions import Fraction
    from dreamland.positivstellensatz_collider import QPoly, exact_rational_ldlt

    gram = [[Fraction(1), Fraction(-1)], [Fraction(-1), Fraction(1)]]
    res = exact_rational_ldlt(gram)
    assert res["ok"] is True and res["rank"] == 1
    assert all(w >= 0 for w in res["weights"])
    p = QPoly.from_expr("x**2 + y**2 - 2*x*y", ("x", "y"))
    assert (p - QPoly.from_expr("(x - y)**2", ("x", "y"))).is_zero()


def test_v210_lean4_conj132_133_134_zero_sorry() -> None:
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel

    lk = Lean4ConstructiveKernel(use_external_lean=False)
    for fn in (
        lk.prove_conj132_matrix_commutator_uncertainty,
        lk.prove_conj133_artin_deg6_positivstellensatz,
        lk.prove_conj134_lyapunov_and_variance_positivstellensatz,
    ):
        rep = fn()
        assert rep["ok"] is True
        assert int(rep["sorry_axioms_admitted"]) == 0


def test_v210_egraph_sos_identity_canonicalizer() -> None:
    from dreamland.egraph_canonicalizer import ProofProducingEGraph

    eg = ProofProducingEGraph()
    res = eg.canonicalize_positivstellensatz_sos_identity(
        "x**2 + y**2 - 2*x*y",
        "(x - y)**2",
    )
    assert res["ok"] is True


def test_v210_chasm23_and_chasm1_lobe_affinities() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert float(aud["lobe2_lobe4_affinity_after"]) >= 0.35
    assert float(aud["lobe2_lobe5_affinity_after"]) >= 0.35
    assert float(aud["lobe1_lobe2_affinity_after"]) >= 0.50
    assert float(aud["lobe4_lobe5_affinity_after"]) >= 0.50
    assert float(aud["core_drift_fro"]) < 1e-12


def test_v210_epistemic_humility_classical_rediscovery() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["epistemic_humility_audit_verified"] is True
    assert int(aud["false_pin04_novelty_claims"]) == 0
    hum = aud["positivstellensatz_audit"]["humility"]
    assert all(v == "CLASSICAL_STRUCTURAL_REDISCOVERY" for v in hum["theorem_classifications"].values())


def test_v210_oci_blake3_positivstellensatz_capsules_and_spoof_block() -> None:
    from dreamland.epistemic_capsules import bundle_and_verify_positivstellensatz_capsules
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_v210_audit

    aud = run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["oci_iroh_blake3_positivstellensatz_capsules_verified"] is True
    caps = bundle_and_verify_positivstellensatz_capsules()
    assert caps["negative_weight_spoof_blocked"] is True
    assert int(caps["capsules_verified_count"]) >= 4


def test_v210_z3_ten_traps_and_parity() -> None:
    from dreamland.nocturnal_rem_mission import Z3NocturnalRemMissionGate

    rep = Z3NocturnalRemMissionGate().run_all_traps()
    assert rep["ok"] is True
    assert rep["rem_z3_traps_caught"] == 10
    assert rep["z3_python_parity_100pct"] is True


def test_v210_mutant_kill_eight_of_eight() -> None:
    from dreamland.nocturnal_rem_mission import run_nocturnal_rem_mutant_kill_audit

    rep = run_nocturnal_rem_mutant_kill_audit()
    assert rep["ok"] is True
    assert rep["mutants_killed"] == 8
    assert rep["rem_mutant_kill_ratio"] == 1.0


def test_v210_hard_180m_ceiling_enforced() -> None:
    from dreamland.nocturnal_rem_mission import NocturnalRemMissionOrchestrator

    with pytest.raises(ValueError, match="HARD_180M_CEILING_BLOCK"):
        NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT, max_wall_minutes=180.0)
    with pytest.raises(ValueError, match="MISSION_BUDGET_CAP_BLOCK"):
        NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT, mission_budget_cap_usd=2.50)


def test_v210_dream_bus_receipt_hot_read_and_audit() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.dream_bus import DreamWorkOrderBus

    bus = DreamWorkOrderBus(DreamScopedStore(InMemoryGcsStore()))
    wres = bus.write_nocturnal_rem_mission_receipt(
        {"mission_id": "TEST-REM-BUS", "rem_ultradian_cycles_completed": 8, "l4_rem_bursts_completed": 4, "total_rem_gpu_worlds": 524288, "mission_settled_usd": 0.12, "active_escrow_reserved_usd": 0.0},
        local_path=None,
    )
    assert wres["ok"] is True and wres["receipt_bytes"] <= 24_576
    rres = bus.dispatch("READ_LATEST_NOCTURNAL_REM_MISSION")
    assert rres["ok"] is True and rres["found"] is True and rres["overlay_mutated"] is False
    ares = bus.dispatch("POSITIVSTELLENSATZ_REM_AUDIT", repo_root=str(REPO_ROOT))
    assert ares["ok"] is True and ares["overlay_mutated"] is False


def test_v210_mcp_server_ten_tools_and_zero_refresh_routes() -> None:
    from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    st = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(st)
    for mode in ("NOCTURNAL_ODYSSEY", "CROSS_LOBE_SYNTHESIS", "OPEN_COLLIDER", "PUBSUB_SLEEP_JOBS"):
        r1 = svc.call_tool("dream", {"mode": mode, "action": "POSITIVSTELLENSATZ_REM_AUDIT"})
        assert r1["ok"] is True and r1["overlay_mutated"] is False
        r2 = svc.call_tool("dream", {"mode": mode, "action": "READ_LATEST_NOCTURNAL_REM_MISSION"})
        assert r2["ok"] is True and r2["overlay_mutated"] is False
    assert st.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v210_http_health_console_and_agent_card() -> None:
    from fastapi.testclient import TestClient
    from dream_mcp.server import create_dream_app
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    hr = client.get("/health")
    assert hr.status_code == 200
    hd = hr.json()
    assert hd["version"] == "24.0.0"
    assert hd["nocturnal_rem_v210_ready"] is True
    assert hd["tool_count"] == 10
    cr = client.get("/console")
    assert cr.status_code == 200
    assert "nocturnal-rem-v210-badge" in cr.text
    assert "nocturnal-rem-v210-card" in cr.text
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "24.0.0"


def test_v210_webgpu_panel13_strict_text_content() -> None:
    html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-nocturnal-rem-mission" in html
    assert "btn-rem-mission-sample" in html
    assert "btn-rem-mission-fetch" in html
    assert "nocturnal-rem-kv" in html
    assert "renderNocturnalRemMission" in html
    assert "innerHTML" not in html


def test_v210_deploy_script_rem_burst_dry_run_and_fiduciary_block() -> None:
    env_clean = {k: v for k, v in os.environ.items() if k != "DREAMLAND_ALLOW_PAID_L4_EXECUTION"}
    p_dry = subprocess.run(
        ["bash", "scripts/deploy_dream_sleep_job.sh", "--profile", "gpu-l4", "--shape", "l4-4c16g", "--rem-burst", "--tasks", "2", "--dry-run"],
        cwd=str(REPO_ROOT), env=env_clean, capture_output=True, text=True, check=False,
    )
    assert p_dry.returncode == 0, p_dry.stderr
    assert "dream-l4-sleep-job:v24.0.0" in p_dry.stdout
    assert "run-rem-burst" in p_dry.stdout
    assert "version=v24-0-0" in p_dry.stdout
    p_blk = subprocess.run(
        ["bash", "scripts/deploy_dream_sleep_job.sh", "--profile", "gpu-l4", "--rem-burst", "--apply"],
        cwd=str(REPO_ROOT), env=env_clean, capture_output=True, text=True, check=False,
    )
    assert p_blk.returncode != 0
    assert "FIDUCIARY_AIR_GAP_BLOCK" in (p_blk.stderr + p_blk.stdout)


def test_v210_drive_feed_section_ordering_and_targets() -> None:
    mod = _load_sync_mod()
    titles = [t for t, _ in mod.NOTEBOOK_SYNC_TARGETS]
    assert "NOTEBOOK_DELTA_V180_TO_V240_FRP_NULL_SPACE_RECONSOLIDATION.md" in titles
    assert "NOTEBOOK_V9_TO_V240_OMNIBUS.md" in titles
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        nocturnal_rem_mission_receipt={"mission_id": "REM-TEST", "rem_ultradian_cycles_completed": 8, "l4_rem_bursts_completed": 4, "total_rem_gpu_worlds": 524288, "total_rem_fuzz_inputs": 1048576, "mission_elapsed_wall_s": 960.0, "mission_settled_usd": 0.14},
        version="21.0.0",
    )
    i210 = md.index("`v21.0.0`")
    i200 = md.index("`v20.0.0`")
    assert i210 < i200 and "REM-TEST" in md


def test_v210_checked_in_capsule_taste_repaired() -> None:
    from dreamland.hippocampus import verify_matrix_and_positivstellensatz_capsule_taste

    cap_path = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    if not cap_path.is_file():
        pytest.skip("sidecar missing")
    cap = json.loads(cap_path.read_text(encoding="utf-8"))
    if cap.get("nocturnal_rem_v210_telemetry"):
        rep = verify_matrix_and_positivstellensatz_capsule_taste(cap, min_taste=0.45, min_theorem_num=130)
        assert rep["matrix_capsule_taste_repaired"] is True, rep


def test_v210_import_dreamland_fast() -> None:
    from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms

    rep = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert rep["ok"] is True, rep


def test_v210_cli_nocturnal_rem_audit(capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as cli_main

    rc = cli_main(["nocturnal-rem", "--action", "audit", "--json"])
    assert rc == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["ok"] is True and doc["rem_z3_traps_caught"] == 10


# ---------------------------------------------------------------------------
# Deep Tier (>= 12 tests marked @pytest.mark.deep)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_v210_deep_w8_numpy_float64_collider() -> None:
    from dreamland.l4_gpu_runner import L4ServerlessSleepRunner

    r = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=None)
    out = r.run_workload_w8_positivstellensatz_rem_collider(num_worlds=1024, steps=32, use_jax=False, seed=210)
    assert out["ok"] is True
    assert out["max_artin_residual"] < 1e-12
    assert out["max_commutator_uncertainty_residual"] < 1e-12
    assert out["max_lyapunov_identity_err"] < 1e-11
    assert out["max_k4_carre_du_champ_err"] < 1e-12
    assert out["max_k4_spectral_gap_err"] < 1e-11
    assert out["sorry_axioms_admitted"] == 0


@pytest.mark.deep
def test_v210_deep_w8_jax_cpu_parity() -> None:
    from dreamland.l4_gpu_runner import L4ServerlessSleepRunner

    r = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=None)
    a = r.run_workload_w8_positivstellensatz_rem_collider(num_worlds=256, steps=16, use_jax=False, seed=211)
    b = r.run_workload_w8_positivstellensatz_rem_collider(num_worlds=256, steps=16, use_jax=True, seed=211)
    assert a["ok"] is True and b["ok"] is True
    assert abs(a["min_commutator_uncertainty_margin"] - b["min_commutator_uncertainty_margin"]) < 1e-9
    assert abs(a["min_bounded_variance_margin"] - b["min_bounded_variance_margin"]) < 1e-9


@pytest.mark.deep
def test_v210_deep_rem_smoke_full_8_cycles() -> None:
    from dreamland.nocturnal_rem_mission import NocturnalRemMissionOrchestrator

    rep = NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT).run_mission(
        profile="smoke", l4_burst_mode="local-sim", is_self_check=True,
    )
    assert rep["ok"] is True
    assert rep["mission_complete"] is True
    assert rep["rem_ultradian_cycles_completed"] == 8
    assert rep["l4_rem_bursts_completed"] == 4
    assert rep["total_rem_fuzz_crashes"] == 0
    assert rep["receipt_bytes"] <= 24_576


@pytest.mark.deep
def test_v210_deep_rem_resumable_two_wave_checkpoint() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.nocturnal_rem_mission import NocturnalRemMissionOrchestrator

    st = DreamScopedStore(InMemoryGcsStore())
    orch = NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT, store=st)
    w1 = orch.run_mission(
        mission_id="REM-RESUME-TEST", profile="smoke", cycles_per_invocation=4,
        l4_burst_mode="local-sim", persist_gcs=True, is_self_check=True,
    )
    assert w1["rem_ultradian_cycles_completed"] == 4 and w1["mission_complete"] is False
    w2 = orch.run_mission(
        resume_mission_id="REM-RESUME-TEST", profile="smoke", cycles_per_invocation=4,
        l4_burst_mode="local-sim", persist_gcs=True, is_self_check=True,
    )
    assert w2["ok"] is True and w2["rem_ultradian_cycles_completed"] == 8 and w2["mission_complete"] is True


@pytest.mark.deep
def test_v210_deep_sharded_l4_burst_escrow_zero_residual() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
    from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

    st = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=st, governor=Tier2L4BudgetGovernor(store=st))
    rep = runner.run_positivstellensatz_rem_sharded_l4_burst(
        run_id="REM-BURST-DEEP-TEST", shape="cpu-free", scale="smoke",
        task_count=2, simulate_all_shards_locally=True, persist_gcs=True, is_self_check=True,
    )
    assert rep["ok"] is True
    assert rep["shards_reconciled"] == 2
    assert rep["active_escrow_reserved_usd"] == 0.0
    assert rep["total_fuzz_crashes"] == 0


@pytest.mark.deep
def test_v210_deep_cloud_run_l4_burst_fiduciary_block() -> None:
    from dreamland.nocturnal_rem_mission import NocturnalRemMissionOrchestrator

    orig = os.environ.pop("DREAMLAND_ALLOW_PAID_L4_EXECUTION", None)
    try:
        orch = NocturnalRemMissionOrchestrator(repo_root=REPO_ROOT)
        with pytest.raises(RuntimeError, match="FIDUCIARY_AIR_GAP_BLOCK"):
            orch._dispatch_cloud_run_l4_rem_burst(burst_run_id="BLOCK-TEST", burst_seed=1, stratum_id="C2", git_sha="deadbeef")
    finally:
        if orig is not None:
            os.environ["DREAMLAND_ALLOW_PAID_L4_EXECUTION"] = orig


@pytest.mark.deep
def test_v210_deep_z3_gate_rejects_every_single_trap() -> None:
    from dreamland.nocturnal_rem_mission import Z3NocturnalRemMissionGate

    rep = Z3NocturnalRemMissionGate().run_all_traps()
    assert len(rep["traps"]) == 10
    assert all(t["caught"] for t in rep["traps"])


@pytest.mark.deep
def test_v210_deep_artin_multiplier_algebraic_exactness() -> None:
    from dreamland.positivstellensatz_collider import ArtinRationalMultiplierSynthesizer

    ar = ArtinRationalMultiplierSynthesizer().prove_deg6_non_sos_gap_and_synthesize_multiplier()
    assert ar["ok"] is True
    assert ar["artin_rational_multiplier_recovery_verified"] is True
    assert ar["direct_sos_infeasible"] is True
    assert ar["taint_out"] == 0
    assert len(str(ar["certificate_sha256"])) == 64


@pytest.mark.deep
def test_v210_deep_pos_collider_discovers_quadratic_cone() -> None:
    from dreamland.positivstellensatz_collider import PositivstellensatzInequalityCollider

    res = PositivstellensatzInequalityCollider().discover_sharp_inequality(
        problem_id="DEEP-Q1", vars_order=("x", "y"),
        p_expr="x**2 + y**2", q_expr="x*y", monomial_basis_exprs=("x", "y"),
        tight_witness={"x": 1, "y": 1}, break_witness={"x": 1, "y": 1}, seed=77,
    )
    assert res["ok"] is True and res["certificate"]["c_star"] == "2"


@pytest.mark.deep
def test_v210_deep_epoch_runner_scratch_roundtrip(tmp_path: Path) -> None:
    import shutil
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_dst = tmp_path / "journals"
    s_dst = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", j_dst)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", s_dst)
    st = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_nocturnal_rem_v210_epoch(
        journals_dir=j_dst,
        sidecars_dir=s_dst,
        capsule_path=s_dst / "latest_capsule.json",
        brief_path=s_dst / "HIPPOCAMPUS_WAKE_BRIEF.md",
        scorecard_path=tmp_path / "scorecard.md",
        delta_v180_v210_path=tmp_path / "delta.md",
        omnibus_v210_path=tmp_path / "omni.md",
        morning_postcard_path=s_dst / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        store=st,
        defer_store_writes=False,
        write_docs=False,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v210=True,
        mission_settled_usd=0.14,
        active_escrow_reserved_usd=0.0,
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["taste_verification"]["matrix_capsule_taste_repaired"] is True
    assert res["nocturnal_rem_v210_telemetry"]["total_theorems_indexed"] >= 133
    assert res["nocturnal_rem_v210_telemetry"]["conj_auto_116_reserved_unminted"] is True


@pytest.mark.deep
def test_v210_deep_cli_sleep_job_rem_burst_and_status() -> None:
    p1 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "sleep-job", "--action", "run-rem-burst", "--scale", "smoke", "--task-count", "2", "--json"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
    )
    assert p1.returncode == 0, p1.stderr
    d1 = json.loads(p1.stdout)
    assert d1["ok"] is True and d1["shards_reconciled"] == 2
    p2 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "nocturnal-rem", "--action", "status", "--json"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
    )
    assert p2.returncode == 0, p2.stderr
    assert json.loads(p2.stdout)["ok"] is True


@pytest.mark.deep
def test_v210_deep_zero_gra_and_release_hygiene() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True
    assert hw["ok"] is True

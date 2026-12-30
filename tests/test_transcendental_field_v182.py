"""Project Dreamland v18.3.0 — Wave II Phase III Weak-Form PySINDy, U_95 Interval SMT & Tie-Breaker tests (PLAN-90)."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import FreeRunningAutonomyHarness
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cli import main as cli_main
from dreamland.transcendental_field_collider import (
    CounterfactualActiveTieBreaker,
    DeltaCompleteIntervalSMT,
    Interval,
    WeakFormSpatiotemporalCollider,
    iv_cos,
    iv_exp,
    iv_sin,
    run_field_v182_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def _v182_client_bundle():
    from starlette.testclient import TestClient

    old_k, old_p = os.environ.get("GRA_MCP_MASTER_KEY"), os.environ.get("GRA_MCP_OWNER_PASSCODE")
    os.environ["GRA_MCP_MASTER_KEY"] = "test-master-key-v182-0123456789abcdef"
    os.environ["GRA_MCP_OWNER_PASSCODE"] = "test-passcode-v182"
    try:
        mem = DreamScopedStore(InMemoryGcsStore())
        yield TestClient(create_dream_app(store=mem)), mem
    finally:
        if old_k is None:
            os.environ.pop("GRA_MCP_MASTER_KEY", None)
        else:
            os.environ["GRA_MCP_MASTER_KEY"] = old_k
        if old_p is None:
            os.environ.pop("GRA_MCP_OWNER_PASSCODE", None)
        else:
            os.environ["GRA_MCP_OWNER_PASSCODE"] = old_p


def test_v182_version_and_optional_pysindy_not_in_core_deps() -> None:
    assert VERSION == "19.2.0"
    assert len(DREAM_TOOL_NAMES) == 10 and list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "19.2.0"' in pp
    deps_block = pp.split("[project.optional-dependencies]", 1)[0]
    assert "pysindy" not in deps_block
    assert "sindy = [" in pp


def test_v182_weak_form_recovery_and_fd_mirage_refuted(readonly_field_v182_audit: dict[str, object]) -> None:
    r = readonly_field_v182_audit
    assert r["ok"] is True
    assert r["weak_form_nl_recovery_verified"] is True
    assert r["finite_diff_noise_mirage_refuted"] is True
    assert r["spurious_noise_laws_admitted"] == 0
    wf = r["weak_form"]
    assert wf["pendulum"]["gamma_rel_error"] < 0.08
    assert wf["pendulum"]["omega0_sq_rel_error"] < 0.04
    assert wf["pdes_1d"]["diffusion"]["rel_error"] < 0.05
    assert wf["pdes_1d"]["wave"]["rel_error"] < 0.05


def test_v182_delta_locked_to_pmel_u95_and_counterexample_box(readonly_field_v182_audit: dict[str, object]) -> None:
    r = readonly_field_v182_audit
    assert r["delta_locked_to_pmel_u95_verified"] is True
    assert r["interval_counterexample_box_verified"] is True
    ce = r["counterexample"]
    assert isinstance(ce["counterexample_box"], list) and len(ce["counterexample_box"]) == 2
    assert ce["abs_err_enclosure"][0] > ce["delta_u95_rad"]
    assert ce["krawczyk_unique_certified"] is True


def test_v182_active_tiebreaker_j_gt_1_and_safe_bounds(readonly_field_v182_audit: dict[str, object]) -> None:
    tb = readonly_field_v182_audit["tiebreaker"]
    assert tb["active_tiebreaker_j_gt_1_verified"] is True
    assert tb["n_worlds_evaluated"] == 1024
    assert tb["lookahead_ns"] == 0
    assert tb["optimal_intervention"]["amplitude_pwm"] <= 0.65
    assert tb["optimal_intervention"]["j_score"] > 1.0


def test_v182_sabotage_traps_and_mutant_kill(readonly_field_v182_audit: dict[str, object]) -> None:
    assert readonly_field_v182_audit["transcendental_sabotage_traps_caught"] >= 6
    assert readonly_field_v182_audit["transcendental_sabotage_traps_caught"] == 7
    assert readonly_field_v182_audit["transcendental_mutant_kill_ratio"] == 1.0
    assert readonly_field_v182_audit["mutants_killed"] == readonly_field_v182_audit["mutants_total"] == 8


def test_v182_outward_interval_enclosures_rigorous() -> None:
    assert iv_exp(Interval.point(0.5)).contains(math.exp(0.5))
    assert iv_sin(Interval(1.2, 1.9)).hi == 1.0
    assert iv_cos(Interval(2.8, 3.5)).lo == -1.0
    with pytest.raises(ValueError):
        Interval(2.0, 1.0)
    with pytest.raises(ZeroDivisionError):
        _ = Interval(1.0, 2.0) / Interval(-0.5, 0.5)


def test_v182_delta_zero_and_oversized_delta_rejected() -> None:
    smt = DeltaCompleteIntervalSMT()
    assert smt.certify_lyapunov_dissipation(delta=0.0)["ok"] is False
    assert smt.certify_lyapunov_dissipation(delta=smt.pmel_u95_rad * 2.0)["ok"] is False
    assert smt.certify_lyapunov_dissipation(gamma=-0.1)["ok"] is False
    assert smt.certify_lyapunov_dissipation(taint_level=3)["ok"] is False


def test_v182_at_dream_zero_refresh_routing(_v182_client_bundle) -> None:
    _, mem = _v182_client_bundle
    eng = AtDreamSovereignEngine(store=mem, repo_root=str(REPO_ROOT))
    for mode in ("WAKE", "REALITY", "HORIZON", "PROOF_KERNEL", "OPEN_COLLIDER"):
        out = eng.dream(mode, action="TRANSCENDENTAL_FIELD_AUDIT")
        assert out["ok"] is True
        assert out["dream_tool_count"] == 10
        assert out["conj_auto_116_reserved_unminted"] is True
        assert out["overlay_mutated"] is False
    tb = eng.dream("REALITY", action="COUNTERFACTUAL_TIEBREAKER_AUDIT")
    assert tb["active_tiebreaker_j_gt_1_verified"] is True
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v182_http_health_console_and_sse(_v182_client_bundle) -> None:
    client, _ = _v182_client_bundle
    hd = client.get("/health").json()
    assert hd["version"] == "19.2.0" and hd["field_v182_ready"] is True
    assert hd["tool_count"] == 10
    assert hd["weak_form_nl_recovery_verified"] is True
    assert hd["delta_locked_to_pmel_u95_verified"] is True
    assert hd["transcendental_sabotage_traps_caught"] == 7
    html = client.get("/console").text
    assert 'id="field-v182-badge"' in html
    assert 'id="field-v182-card"' in html
    assert "field_v182_telemetry" in html
    sse = client.get("/console/events?once=true")
    assert "event: field_v182_telemetry" in sse.text


def test_v182_conj_auto_116_reserved_and_manifest_budget() -> None:
    cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    assert "CONJ-AUTO-116" not in str(cap.get("theorem_taste_index", {}))
    m = build_repo_api_manifest(REPO_ROOT / "src" / "dreamland")
    assert len(json.dumps(m, separators=(",", ":")).encode("utf-8")) <= 8192


def test_v182_cli_audit_json_inproc(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["field-collider", "--action", "audit", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["transcendental_mutant_kill_ratio"] == 1.0


# ==============================================================================
# Deep-tier verification (lazy pysindy, clean import latency, CLI subprocesses, epoch)
# ==============================================================================


@pytest.mark.deep
def test_v182_deep_lazy_pysindy_weak_pde_library_probe() -> None:
    res = WeakFormSpatiotemporalCollider().recover_large_angle_pendulum(use_pysindy_probe=True)
    assert res["ok"] is True
    assert res["pysindy_probe"]["pysindy_installed"] is True
    assert res["pysindy_probe"]["executed"] is True
    assert res["pysindy_probe"]["library_class"] == "WeakPDELibrary"


@pytest.mark.deep
def test_v182_deep_import_dreamland_under_250ms_no_eager_pysindy() -> None:
    from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms

    res = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert res["ok"] is True
    assert res["import_ms"] < 250.0
    code = (
        "import sys, dreamland, dream_mcp; "
        "bad = [m for m in ('pysindy','egglog','jax','mujoco','yowasp_yosys','yowasp_nextpnr_ice40') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert proc.stdout.strip() == ""


@pytest.mark.deep
def test_v182_deep_cli_subprocesses() -> None:
    for act in ("audit", "discover-weak", "verify-dreal", "tie-break"):
        proc = subprocess.run(
            [sys.executable, "-m", "dreamland.cli", "field-collider", "--action", act, "--json"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        assert data["ok"] is True


@pytest.mark.deep
def test_v182_deep_isolated_epoch_all_21_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    res = FreeRunningAutonomyHarness.run_field_v182_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        omnibus_v182_path=tmp_path / "OMNIBUS_V182.md",
        morning_postcard_path=sdir / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        defer_store_writes=True,
        write_docs=False,
        simd_pytest_telemetry={"full_suite_duration_s": 12.1, "passed": 638, "failed": 0},
    )
    assert res["ok"] is True
    rep = res["acceptance_predicate_report"]
    assert rep["passed"] is True
    assert rep["checked_count"] == 21
    tel = res["field_v182_telemetry"]
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["total_theorems_indexed"] >= 122
    assert "CONJ-AUTO-123" in tel["promoted_theorem_ids"]


@pytest.mark.deep
def test_v182_deep_tiebreaker_repeatability_and_smtlib_export() -> None:
    tb = CounterfactualActiveTieBreaker().select_optimal_intervention(n_worlds=1024)
    assert tb["ok"] is True and tb["optimal_intervention"]["j_score"] > 1.0
    smt_txt = DeltaCompleteIntervalSMT().export_smtlib2_qfnra(0.025)
    assert "(set-logic QF_NRA)" in smt_txt and "(check-sat)" in smt_txt


@pytest.mark.deep
def test_v182_deep_uncached_audit_pure_python_zero_spend() -> None:
    r = run_field_v182_audit(REPO_ROOT, write_docs=False, force_uncached=True, use_pysindy_probe=False)
    assert r["ok"] is True
    assert r["actual_spend_executed_usd"] == 0.0
    assert r["self_requeue_work_orders_published"] == 0
    assert r["overlay_mutated"] is False

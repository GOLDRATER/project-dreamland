"""Tests for Project Dreamland v11.0:
- Ideal-quotient zero-residual canonicalizer & epistemic relation classifier
- DreamWorkOrderBus PUBLISH-time & COMPLETE-time acceptance_predicates validation
- Z3 SMT counterexample witnesses & nonlinear/polyhedral feasibility
- Discrete calculus stencils & Noether step-invariance collider (CONJ-AUTO-92..94)
- dream_open_collider trajectory mode (trajectory_id_col, time_col, discovery_mode)
- CONJ-AUTO-89+ wake-recall capsule indexing
- True per-lobe Shannon & Marchenko-Pastur spectral effective rank (< 100%)
"""

from __future__ import annotations

import pathlib

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.cortical_512 import Cortical5LobeAtlas
from dreamland.daemon import IncubationDaemon
from dreamland.dream_bus import DreamWorkOrderBus, validate_acceptance_predicates
from dreamland.open_collider import (
    CompositionalMCTSDiscoverer,
    deduplicate_equations_by_ideal_quotient,
)
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    canonical_zero_residual_key,
    classify_epistemic_relation,
    get_solver_backend_info,
    verify_polyhedral_feasibility_z3,
)
from dreamland.trajectory_physics import (
    TemporalTrajectoryDiscoverer,
    TemporalTrajectoryObservatory,
    generate_cayley_spin_trajectories,
    generate_stochastic_decoy_trajectories,
    generate_symplectic_oscillator_trajectories,
    generate_verlet_central_force_trajectories,
    normalize_trajectory_table,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


# ==============================================================================
# 1. Ideal-Quotient Canonicalizer & Epistemic Relation Classifier
# ==============================================================================


def test_ideal_quotient_collapses_equivalent_rearrangements() -> None:
    k1, _, py1 = canonical_zero_residual_key("y + (u**2 + v**2 + w**2)", "2*u**2")
    k2, _, py2 = canonical_zero_residual_key("y + v**2 + w**2", "u**2")
    k3, _, _ = canonical_zero_residual_key("2*u**2 - 2*v**2 - 2*w**2", "2*y")
    assert k1 == k2 == k3
    assert py1 == py2
    dedup = deduplicate_equations_by_ideal_quotient(
        [
            "y + (u**2 + v**2 + w**2) == 2*u**2",
            "y + v**2 + w**2 == u**2",
            "2*u**2 - 2*v**2 - 2*w**2 == 2*y",
            "a**2 + b**2 == c**2",
        ]
    )
    assert dedup["input_count"] == 4
    assert dedup["unique_count"] == 2
    assert dedup["equiv_pruned_count"] == 2


def test_ideal_quotient_drops_pure_tautology() -> None:
    key, poly, _ = canonical_zero_residual_key("(x + y)**2", "x**2 + 2*x*y + y**2")
    assert key == "0"
    assert poly.is_zero()


def test_epistemic_relation_classifier_three_classes() -> None:
    taut = classify_epistemic_relation(
        lhs_expr="(x - y) * (x + y)",
        rhs_expr="x**2 - y**2",
        verified_on_data=True,
    )
    assert taut["epistemic_relation_class"] == "UNIVERSAL_ALGEBRAIC_TAUTOLOGY"
    assert taut["free_variable_witness"] is None

    traj = classify_epistemic_relation(
        lhs_expr="2*next_q**2 + next_p**2",
        rhs_expr="2*q**2 + p**2",
        verified_on_data=True,
        is_trajectory_integral=True,
    )
    assert traj["epistemic_relation_class"] == "CONSERVED_TRAJECTORY_INTEGRAL"
    assert traj["epistemic_relation_class"] != "REFUTED_WITH_COUNTEREXAMPLE"

    mfld = classify_epistemic_relation(
        lhs_expr="col_0**2 + col_1**2",
        rhs_expr="col_2**2",
        verified_on_data=True,
        is_trajectory_integral=False,
    )
    assert mfld["epistemic_relation_class"] == "EMPIRICAL_MANIFOLD_CONSTRAINT"
    assert mfld["epistemic_relation_class"] != "REFUTED_WITH_COUNTEREXAMPLE"
    assert mfld["free_variable_witness"] is not None


# ==============================================================================
# 2. DreamWorkOrderBus PUBLISH-time & COMPLETE-time Predicate Validation
# ==============================================================================


def test_validate_acceptance_predicates_rejects_bad_schemas() -> None:
    valid = validate_acceptance_predicates([{"op": "<=", "path": "/a/b", "value": 15}])
    assert len(valid) == 1
    with pytest.raises(ValueError, match="exact keys"):
        validate_acceptance_predicates([{"op": "<=", "path": "/a/b", "expected": 15}])
    with pytest.raises(ValueError, match="exact keys"):
        validate_acceptance_predicates([{"op": "<=", "path": "/a/b", "value": 15, "extra": True}])
    with pytest.raises(ValueError, match="op must be"):
        validate_acceptance_predicates([{"op": "~=", "path": "/a/b", "value": 15}])
    with pytest.raises(ValueError, match="starting with '/'"):
        validate_acceptance_predicates([{"op": "==", "path": "a/b", "value": 1}])


def test_dream_bus_validates_on_publish_and_enforces_on_complete() -> None:
    bus = DreamWorkOrderBus(DreamScopedStore(InMemoryGcsStore()))
    # Reject invalid key schema at PUBLISH time
    with pytest.raises(ValueError, match="exact keys"):
        bus.service.publish_work_order(
            wo_id="WO-DRM-TEST-BAD-01",
            title="Bad predicate keys",
            target_repo="project-dreamland",
            objective="Verify PUBLISH rejects malformed predicates.",
            payload={"acceptance_predicates": [{"operator": "==", "path": "/x", "value": 1}]},
        )
    # Accept valid top-level payload.acceptance_predicates and enforce on COMPLETE
    pub = bus.service.publish_work_order(
        wo_id="WO-DRM-TEST-GOOD-01",
        title="Good predicate schema",
        target_repo="project-dreamland",
        objective="Verify PUBLISH accepts and COMPLETE enforces top-level acceptance_predicates.",
        payload={"acceptance_predicates": [{"op": ">=", "path": "/score/n", "value": 3}]},
    )
    gen = int(pub["generation"])
    with pytest.raises(ValueError, match="Acceptance predicates failed"):
        bus.service.complete_work_order(
            wo_id="WO-DRM-TEST-GOOD-01",
            expected_generation=gen,
            summary="Should fail predicate.",
            metrics={"score": {"n": 2}},
        )
    done = bus.service.complete_work_order(
        wo_id="WO-DRM-TEST-GOOD-01",
        expected_generation=gen,
        summary="Passes predicate.",
        metrics={"score": {"n": 4}},
    )
    assert done["status"] == "COMPLETED"
    rep = done["completion"]["acceptance_predicate_report"]
    assert rep == {"passed": True, "checked_count": 1, "failures": []}


# ==============================================================================
# 3. Z3 SMT Witnesses, SciPy Parity & Polyhedral Feasibility
# ==============================================================================


def test_z3_and_scipy_backends_available_and_polyhedral_check() -> None:
    bi = get_solver_backend_info()
    assert bi["scipy_available"] is True
    assert bi["z3_available"] is True

    sat_res = verify_polyhedral_feasibility_z3(["x >= 1", "y >= 1", "x + y <= 4", "x * y >= 2"], ["x", "y"])
    assert sat_res["backend"] == "z3_smt"
    assert sat_res["feasible"] is True
    assert sat_res["witness"] is not None

    unsat_res = verify_polyhedral_feasibility_z3(["x >= 5", "x <= 2"], ["x"])
    assert unsat_res["backend"] == "z3_smt"
    assert unsat_res["feasible"] is False
    assert unsat_res["witness"] is None


def test_z3_counterexample_witness_in_rational_verifier() -> None:
    cert = ExactRationalFieldVerifier().prove_rational_identity(
        theorem_id="TEST-Z3-REFUTE",
        lhs_expr="(x + 1) / (x - 2)",
        rhs_expr="1",
        use_z3_cross_check=True,
    )
    assert cert.status == "REFUTED_WITH_COUNTEREXAMPLE"
    assert cert.z3_used is True
    assert cert.counterexample_witness is not None
    assert cert.counterexample_witness["x"] != "2"


# ==============================================================================
# 4. Discrete Calculus Stencils & Noether Step-Invariance Discovery
# ==============================================================================


def test_normalize_trajectory_table_computes_stencils() -> None:
    rows = generate_symplectic_oscillator_trajectories(n_trajectories=3, n_steps=5)
    tset = normalize_trajectory_table(rows=rows, trajectory_id_col="traj_id", time_col="step")
    assert tset.trajectory_count if hasattr(tset, "trajectory_count") else len(tset.trajectory_ids) == 3
    assert tset.transition_count == 12
    assert tset.state_columns == ["col_0", "col_1"]
    assert len(tset.d1_cols["col_0"]) == 12
    assert len(tset.mid_cols["col_0"]) == 12
    assert len(tset.d2_cols["col_0"]) == 12


def test_discover_symplectic_oscillator_noether_integral_blindly() -> None:
    rows = generate_symplectic_oscillator_trajectories(n_trajectories=4, n_steps=7)
    res = TemporalTrajectoryDiscoverer().discover_from_trajectories(
        dataset_id="symp_osc",
        rows=rows,
        trajectory_id_col="traj_id",
        time_col="step",
    )
    assert res["ok"] is True
    assert res["abstained"] is False
    assert res["discovery_mode_used"] == "TRAJECTORY_INVARIANT"
    top = res["discovered_candidates"][0]
    assert top["epistemic_relation_class"] == "CONSERVED_TRAJECTORY_INTEGRAL"
    assert top["distinct_level_count"] >= 2
    assert top["holdout_max_abs_err"] == 0.0


def test_discover_cayley_spin_casimir_and_cross_product_transition() -> None:
    rows = generate_cayley_spin_trajectories(n_trajectories=4, n_steps=7)
    res = CompositionalMCTSDiscoverer().discover_from_table(
        dataset_id="spin_cayley",
        rows=rows,
        trajectory_id_col="traj_id",
        time_col="step",
        discovery_mode="AUTO",
    )
    assert res["ok"] is True
    assert res["discovery_mode_used"] == "TRAJECTORY_INVARIANT"
    assert res["abstained"] is False
    assert len(res["spin_cross_transitions"]) >= 1
    assert res["spin_cross_transitions"][0]["transition_kind"] == "SO3_CAYLEY_SPIN_CROSS_PRODUCT"


def test_discover_verlet_angular_momentum_noether_integral() -> None:
    rows = generate_verlet_central_force_trajectories(n_trajectories=4, n_steps=7)
    res = TemporalTrajectoryDiscoverer().discover_from_trajectories(
        dataset_id="verlet_cf",
        rows=rows,
        trajectory_id_col="traj_id",
        time_col="step",
    )
    assert res["ok"] is True
    assert res["abstained"] is False
    top = res["discovered_candidates"][0]
    assert top["epistemic_relation_class"] == "CONSERVED_TRAJECTORY_INTEGRAL"
    assert top["distinct_level_count"] >= 2


@pytest.mark.parametrize("kind", ["brownian", "ar1_drift", "noisy_osc"])
def test_trajectory_collider_abstains_on_stochastic_decoys(kind: str) -> None:
    rows = generate_stochastic_decoy_trajectories(kind, n_trajectories=3, n_steps=7)
    res = TemporalTrajectoryDiscoverer().discover_from_trajectories(
        dataset_id=f"decoy_{kind}",
        rows=rows,
        trajectory_id_col="traj_id",
        time_col="step",
    )
    assert res["ok"] is True
    assert res["abstained"] is True
    assert res["discovered_count"] == 0


# ==============================================================================
# 5. Tool #10 Trajectory Mode, /health Z3/SciPy Parity & Spectral Lobe erank
# ==============================================================================


def test_dream_open_collider_trajectory_mode_and_no_refuted_manifold_label() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    assert len(DREAM_TOOL_NAMES) == 10
    rows = generate_symplectic_oscillator_trajectories(n_trajectories=4, n_steps=7)
    res = svc.call_tool(
        "dream_open_collider",
        {
            "dataset_id": "mcp_symp_osc",
            "rows": rows,
            "trajectory_id_col": "traj_id",
            "time_col": "step",
            "discovery_mode": "TRAJECTORY_INVARIANT",
        },
    )
    assert res["ok"] is True
    assert res["discovery_mode_used"] == "TRAJECTORY_INVARIANT"
    assert res["taint_namespace"] == "sensory.raw.trajectories.mcp_symp_osc"
    assert res["taint_in"] == 3 and res["taint_out"] == 0
    assert res["discovered_candidates"][0]["epistemic_relation_class"] == "CONSERVED_TRAJECTORY_INTEGRAL"
    assert res["discovered_candidates"][0]["symbolic_check_status"] != "REFUTED_WITH_COUNTEREXAMPLE"


def test_cortical_5_lobe_true_shannon_and_mp_spectral_erank() -> None:
    rng = np.random.default_rng(20261100)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)), mode="reduced")
    b_r = rng.standard_normal((512, 64))
    p_perp = np.eye(512) - (u_core @ u_core.T)
    a_r = rng.standard_normal((64, 512)) @ p_perp
    atlas = Cortical5LobeAtlas().compute_atlas(u_core_512=u_core, b_r_512=b_r, a_r_512=a_r)
    assert atlas["schema"] == "dreamland.cortical_5_lobe_atlas.v2"
    assert atlas["spectral_rank_method"] == "shannon_erank_and_marchenko_pastur"
    assert 0.0 < atlas["overall_spectral_occupancy_pct"] < 100.0
    for lobe in atlas["lobes"]:
        assert 0.0 < lobe["erank_modes"] < 96.0
        assert lobe["spectral_occupancy_pct"] < 100.0
        assert "mp_effective_rank" in lobe


def test_health_console_and_sse_report_v11_z3_scipy_and_erank() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    auth = AuthSettings(
        master_key="test-master-key-v11-0123456789",
        owner_passcode="test-passcode-v11",
    )
    app = create_dream_app(store=store, auth_settings=auth)
    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == VERSION == "23.0.0"
    assert hd["scipy_available"] is True
    assert hd["z3_available"] is True
    assert hd["tool_count"] == 10
    assert hd["overall_spectral_occupancy_pct"] < 100.0

    con = client.get("/console")
    assert con.status_code == 200
    assert "Z3: ON" in con.text and "SciPy: ON" in con.text and "erank" in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "text/event-stream" in sse.headers["content-type"]
    assert '"z3_available": true' in sse.text or '"z3_available":true' in sse.text


# ==============================================================================
# 6. Deep Tier Stress Tests (@pytest.mark.deep, >= 4 new tests -> >= 15 total)
# ==============================================================================


@pytest.mark.deep
def test_deep_temporal_trajectory_observatory_full_certification() -> None:
    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    out = TemporalTrajectoryObservatory(seed=20261100).execute_observatory(
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        existing_operator_ids=["MOP_67_DC_MACRO_407B45"],
        epoch=1,
        generation=23,
    )
    assert out["ok"] is True
    assert len(out["theorems"]) == 3
    assert len(out["refutations"]) == 3
    assert out["noise_decoy_streams_abstained_count"] == 3
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["all_taste_above_055"] is True
    assert out["biba_blocked_direct_core_write"] is True
    assert out["so3_matrix_suite_all_proved"] is True
    assert all(r["z3_used"] is True for r in out["refutations"])
    assert all(t.falsifier_probes_checked >= 64 for t in out["theorems"])


@pytest.mark.deep
def test_deep_z3_nonlinear_polyhedral_counterexample_suite() -> None:
    rv = ExactRationalFieldVerifier()
    c1 = rv.prove_rational_identity(
        theorem_id="DEEP-Z3-OSC",
        lhs_expr="2 * ((7*q + 4*p)/9)**2 + ((-8*q + 7*p)/9)**2",
        rhs_expr="2 * q**2 + p**2",
        use_z3_cross_check=True,
    )
    assert c1.status == "PROOF_CERTIFIED_UNIVERSAL" and c1.z3_cross_verified is True

    c2 = rv.prove_rational_identity(
        theorem_id="DEEP-Z3-EXPLICIT-FAIL",
        lhs_expr="2 * (q + p)**2 + (p - 2*q)**2",
        rhs_expr="2 * q**2 + p**2",
        use_z3_cross_check=True,
    )
    assert c2.status == "REFUTED_WITH_COUNTEREXAMPLE" and c2.z3_used is True

    pf_sat = verify_polyhedral_feasibility_z3(["x**2 + y**2 <= 25", "x >= 3", "y >= 4"], ["x", "y"])
    assert pf_sat["backend"] == "z3_smt" and pf_sat["feasible"] is True
    pf_unsat = verify_polyhedral_feasibility_z3(["x**2 + y**2 <= 1", "x >= 2"], ["x", "y"])
    assert pf_unsat["backend"] == "z3_smt" and pf_unsat["feasible"] is False


@pytest.mark.deep
def test_deep_wake_recall_indexes_all_exogenous_conj_auto_89_plus() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    cap_path = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    svd_path = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json"
    ov_path = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "live_overlay_state.json"
    if not (cap_path.is_file() and svd_path.is_file()):
        pytest.skip("Sidecars not yet generated")
    store.write_json("dreamland/hippocampus/latest_capsule.json", __import__("json").loads(cap_path.read_text()))
    store.write_json("dreamland/hippocampus/latest_svd_core.json", __import__("json").loads(svd_path.read_text()))
    store.write_json("dreamland/live_overlay/overlay_state.json", __import__("json").loads(ov_path.read_text()))
    eng = AtDreamSovereignEngine(store=store)
    for target_id in ("CONJ-AUTO-89", "CONJ-AUTO-90", "CONJ-AUTO-91", "CONJ-AUTO-92", "CONJ-AUTO-93", "CONJ-AUTO-94"):
        rec = eng.wake_recall(query=f"Retrieve {target_id} proof law", top_k=5)
        ids = [r["item_id"] for r in rec["hippocampus_recall"]["top_resonances"]]
        assert target_id in ids, f"{target_id} missing from dream_wake_recall top_resonances: {ids}"


@pytest.mark.deep
def test_deep_isolated_v11_consolidation_epoch_and_predicates(tmp_path: pathlib.Path) -> None:
    import shutil

    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_copy = tmp_path / "journals"
    s_copy = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", j_copy)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", s_copy)
    res = FreeRunningAutonomyHarness.run_temporal_physics_v11_epoch(
        journals_dir=j_copy,
        sidecars_dir=s_copy,
        scorecard_path=tmp_path / "SCORECARD.md",
        capsule_path=tmp_path / "CAPSULE.json",
        brief_path=tmp_path / "BRIEF.md",
        simd_pytest_telemetry={"passed": 278, "failed": 0, "full_suite_duration_s": 13.5},
        deep_tier_pytest_passed=15,
        deep_tier_duration_s=12.0,
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 11
    assert res["temporal_physics_v11_telemetry"]["spurious_noise_laws_admitted"] == 0
    assert res["cortical_5_lobe_atlas"]["overall_spectral_occupancy_pct"] < 100.0

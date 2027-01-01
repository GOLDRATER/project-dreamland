"""Tests for Project Dreamland v16.3.0 (WO-DRM-017):
PMEL ISO/JCGM 100:2008 GUM Uncertainty Engine, ASME B89.7.3.1 Guardbanding,
Three-Rig Bench Budgets (Rig 1 Inbound XREAL #MG62781 + Day-1 Calibration Flight Plan,
Rig 2 HW-02D Tetrahedral PDM CONJ-AUTO-106 Thermal Cancellation, Rig 3 HW-03 Rotary
Pendulum AS5600 & MSR1-0R1F1 4-Wire Kelvin Shunt CONJ-AUTO-112), Z3 2P0X1 Safe
First-Power Interlock (8/8 Bring-Up Hazards with Pure-Python Parity), Fast-Tier
mtime_ns Copy-on-Write Sidecar Caching, Zero-Refresh @Dream Routing, and PLAN-77 Continuity.
"""

from __future__ import annotations

import json
import math
import os
import shutil
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings, compute_pkce_s256
from dream_mcp.scrubber import scrub_text
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import read_cached_sidecar_json
from dreamland.cli import _build_v2_parser, _run_v2_subcommand
from dreamland.hippocampus import _compile_svd_sidecar_matrices, load_cached_sidecar_json
from dreamland.pmel_metrology import (
    ASME_COMPLIANT_PASS,
    ASME_GUARDBAND_INDETERMINATE_RESCAN,
    ASME_NONCOMPLIANT_FAIL,
    BENCH_GUM_BUDGETS_REL,
    CANONICAL_2P0X1_FIRST_POWER_STATE,
    INFINITE_DOF_JSON_SENTINEL,
    PMEL_FIRST_POWER_RUNBOOK_REL,
    XREAL_DAY1_FLIGHT_PLAN_REL,
    ASMEGuardbandSpec,
    GUMInputQuantity,
    GUMUncertaintyEngine,
    Z3FirstPowerInterlockGate,
    _student_t_ppf_975_python,
    _student_t_sf_python,
    certify_three_rig_gum_budgets,
    compute_student_t_k95,
    compute_student_t_sf,
    evaluate_asme_b89731_decision,
    run_pmel_v163_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
_TEST_MASTER_KEY = "pmel-v163-test-master-key-0123456789abcdef0123456789abcdef"
_TEST_PASSCODE = "pmel-v163-owner-passcode"


@pytest.fixture(scope="module")
def _v163_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=_TEST_MASTER_KEY, owner_passcode=_TEST_PASSCODE),
        engine=svc._get_engine(),
    )
    client = TestClient(app)
    return store, svc, client


@pytest.fixture(scope="module")
def _v163_gum_budgets():
    return certify_three_rig_gum_budgets()


# ---------------------------------------------------------------------------
# Tier 1: Fast Unit Tests (16 tests -> >= 461 total fast tests in <= 12.5s)
# ---------------------------------------------------------------------------


def test_v163_version_sorted_tools_and_gemini_bounds() -> None:
    assert VERSION == "24.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300, f"GEMINI.md lines={len(gemini_lines)} outside [180, 300]"


def test_gum_jacobian_analytical_vs_4th_order_fd_and_mismatch_rejection() -> None:
    engine = GUMUncertaintyEngine(fd_tol=1e-5)
    inputs = [
        GUMInputQuantity.from_gaussian("x", 3.0, 0.04, k=2.0, unit="m"),
        GUMInputQuantity.from_gaussian("y", 2.0, 0.02, k=2.0, unit="m"),
    ]
    model_fn = lambda xv: (float(xv[0]) ** 2) * math.sin(float(xv[1])) + 0.5 / float(xv[1])
    jac_ok = lambda xv: [
        2.0 * float(xv[0]) * math.sin(float(xv[1])),
        (float(xv[0]) ** 2) * math.cos(float(xv[1])) - 0.5 / (float(xv[1]) ** 2),
    ]
    res = engine.evaluate(
        budget_id="UNIT_JAC_PARITY",
        measurand_name="Nonlinear test measurand",
        unit="m^2",
        inputs=inputs,
        model_fn=model_fn,
        analytical_jacobian_fn=jac_ok,
    )
    assert res["jacobian_fd_agreement_verified"] is True
    assert res["jacobian_fd_max_rel_diff"] < 1e-8

    with pytest.raises(ValueError, match="Jacobian mismatch"):
        engine.evaluate(
            budget_id="UNIT_JAC_BAD",
            measurand_name="Intentional Jacobian mismatch",
            unit="m^2",
            inputs=inputs,
            model_fn=model_fn,
            analytical_jacobian_fn=lambda xv: [0.0, 0.0],
        )


def test_gum_correlated_covariance_jsigmajt_and_non_psd_rejection() -> None:
    engine = GUMUncertaintyEngine()
    inputs = [
        GUMInputQuantity("a", value=10.0, standard_uncertainty=0.3, source_type="B"),
        GUMInputQuantity("b", value=5.0, standard_uncertainty=0.4, source_type="B"),
    ]
    model_fn = lambda xv: float(xv[0]) + float(xv[1])
    jac_fn = lambda _xv: [1.0, 1.0]

    r_pos = engine.evaluate(
        budget_id="CORR_POS",
        measurand_name="a+b (r=+0.8)",
        unit="mm",
        inputs=inputs,
        model_fn=model_fn,
        analytical_jacobian_fn=jac_fn,
        correlations={("a", "b"): 0.8},
    )
    r_zero = engine.evaluate(
        budget_id="CORR_ZERO",
        measurand_name="a+b (r=0)",
        unit="mm",
        inputs=inputs,
        model_fn=model_fn,
        analytical_jacobian_fn=jac_fn,
    )
    r_neg = engine.evaluate(
        budget_id="CORR_NEG",
        measurand_name="a+b (r=-0.8)",
        unit="mm",
        inputs=inputs,
        model_fn=model_fn,
        analytical_jacobian_fn=jac_fn,
        correlations={("a", "b"): -0.8},
    )
    assert r_pos["covariance_cross_term"] == pytest.approx(2.0 * 0.8 * 0.3 * 0.4, rel=1e-9)
    assert r_zero["covariance_cross_term"] == pytest.approx(0.0, abs=1e-12)
    assert r_neg["covariance_cross_term"] == pytest.approx(-2.0 * 0.8 * 0.3 * 0.4, rel=1e-9)
    assert r_pos["combined_standard_uncertainty_u_c"] > r_zero["combined_standard_uncertainty_u_c"]
    assert r_zero["combined_standard_uncertainty_u_c"] > r_neg["combined_standard_uncertainty_u_c"]

    # Non-PSD 3x3 correlation matrix must be rejected
    inputs3 = [
        GUMInputQuantity("x1", 1.0, 0.1),
        GUMInputQuantity("x2", 1.0, 0.1),
        GUMInputQuantity("x3", 1.0, 0.1),
    ]
    non_psd = [
        [1.0, 0.9, 0.9],
        [0.9, 1.0, -0.9],
        [0.9, -0.9, 1.0],
    ]
    with pytest.raises(ValueError, match="positive semi-definite"):
        engine.evaluate(
            budget_id="CORR_NON_PSD",
            measurand_name="Non-PSD rejection",
            unit="u",
            inputs=inputs3,
            model_fn=lambda xv: sum(float(v) for v in xv),
            correlations=non_psd,
        )


def test_welch_satterthwaite_finite_mixed_dof_and_infinite_json_sentinel() -> None:
    engine = GUMUncertaintyEngine()
    samples = [10.02, 9.98, 10.05, 9.96, 10.01, 9.99]
    q_a = GUMInputQuantity.from_type_a("repeatability", samples, unit="mm")
    q_rect = GUMInputQuantity.from_rectangular("caliper_spec", 0.0, 0.02, unit="mm")
    q_tri = GUMInputQuantity.from_triangular("temp_comp", 0.0, 0.01, unit="mm")
    q_quant = GUMInputQuantity.from_quantization("adc_lsb", 0.0, 0.005, unit="mm")

    mixed = engine.evaluate(
        budget_id="WS_MIXED",
        measurand_name="Mixed Type A + Type B",
        unit="mm",
        inputs=[q_a, q_rect, q_tri, q_quant],
        model_fn=lambda xv: sum(float(v) for v in xv),
        analytical_jacobian_fn=lambda _xv: [1.0, 1.0, 1.0, 1.0],
    )
    expected_nu = (mixed["combined_standard_uncertainty_u_c"] ** 4) / (
        (q_a.standard_uncertainty ** 4) / float(len(samples) - 1)
    )
    assert mixed["nu_eff_is_infinite"] is False
    assert mixed["nu_eff"] == pytest.approx(expected_nu, rel=1e-4)
    assert mixed["k_95"] > 1.96

    pure_b = engine.evaluate(
        budget_id="WS_PURE_B",
        measurand_name="Pure Type B infinite DOF",
        unit="mm",
        inputs=[q_rect, q_tri, q_quant],
        model_fn=lambda xv: sum(float(v) for v in xv),
        analytical_jacobian_fn=lambda _xv: [1.0, 1.0, 1.0],
    )
    assert pure_b["nu_eff_is_infinite"] is True
    assert pure_b["nu_eff"] == INFINITE_DOF_JSON_SENTINEL
    encoded = json.dumps(pure_b, allow_nan=False)
    assert "Infinity" not in encoded and "NaN" not in encoded


def test_student_t_k95_and_sf_scipy_pure_python_exact_parity() -> None:
    for nu in (1.0, 2.5, 10.0, 31.0, 63.0, INFINITE_DOF_JSON_SENTINEL):
        info = compute_student_t_k95(nu)
        py_k = _student_t_ppf_975_python(nu)
        assert info["parity_ok"] is True
        assert info["parity_abs_diff"] < 1e-5
        assert info["k_95"] == pytest.approx(py_k, abs=1e-5)
        for t_val in (0.0, 1.0, 2.0, 3.5):
            sf_sc = compute_student_t_sf(t_val, nu)
            sf_py = _student_t_sf_python(t_val, nu)
            assert sf_sc == pytest.approx(sf_py, abs=1e-6)


def test_asme_b89731_three_zone_guardband_decisions() -> None:
    spec_ge = ASMEGuardbandSpec(threshold=100.0, direction="ge", guardband_factor_w=1.0, max_flip_prob=0.05)
    d_pass = evaluate_asme_b89731_decision(nominal_value=110.0, u_c=2.0, u_95=4.0, nu_eff=60.0, spec=spec_ge)
    assert d_pass["decision"] == ASME_COMPLIANT_PASS
    assert d_pass["statutory_abstention"] is False

    d_fail = evaluate_asme_b89731_decision(nominal_value=90.0, u_c=2.0, u_95=4.0, nu_eff=60.0, spec=spec_ge)
    assert d_fail["decision"] == ASME_NONCOMPLIANT_FAIL
    assert d_fail["statutory_abstention"] is False

    d_inside = evaluate_asme_b89731_decision(nominal_value=102.0, u_c=2.0, u_95=4.0, nu_eff=60.0, spec=spec_ge)
    assert d_inside["decision"] == ASME_GUARDBAND_INDETERMINATE_RESCAN
    assert d_inside["inside_guardband"] is True
    assert d_inside["statutory_abstention"] is True

    # Narrow guardband factor w=0.5 forces |y-tau| >= g_95, yet P(flip) > max_flip_prob triggers abstention
    spec_tight_flip = ASMEGuardbandSpec(threshold=100.0, direction="le", guardband_factor_w=0.5, max_flip_prob=0.05)
    d_flip = evaluate_asme_b89731_decision(nominal_value=97.5, u_c=2.0, u_95=4.0, nu_eff=60.0, spec=spec_tight_flip)
    assert d_flip["inside_guardband"] is False
    assert d_flip["exceeds_flip_cap"] is True
    assert d_flip["decision"] == ASME_GUARDBAND_INDETERMINATE_RESCAN

    spec_abs = ASMEGuardbandSpec(threshold=0.050, direction="abs_le")
    d_abs_fail = evaluate_asme_b89731_decision(nominal_value=-0.42, u_c=0.005, u_95=0.01, nu_eff=60.0, spec=spec_abs)
    assert d_abs_fail["decision"] == ASME_NONCOMPLIANT_FAIL


def test_rig1_xreal_mg62781_coarse_warning_resolution_and_subpixel_zncc_se3(_v163_gum_budgets) -> None:
    r1 = _v163_gum_budgets["rig1_xreal_mg62781"]
    assert r1["order_ref"] == "#MG62781"
    assert r1["plan_59_status"] == "QUARANTINED_EMPIRICAL"
    assert r1["physical_xreal_usb_attached"] is False
    assert r1["conj_auto_116_reserved_unminted"] is True

    # Live coarse 0.350 px -> u_c = 31.50 mm, P(flip) = 0.1602 -> GUARDBAND_INDETERMINATE_RESCAN
    assert r1["live_coarse_035px_z1800_depth"]["combined_standard_uncertainty_u_c"] == pytest.approx(31.50, abs=0.05)
    assert r1["live_coarse_mc_p_flip_2048"] == pytest.approx(0.1602, abs=5e-4)
    assert r1["live_coarse_035px_z1800_incline"]["guardband"]["decision"] == ASME_GUARDBAND_INDETERMINATE_RESCAN
    assert r1["integer_pixel_z1800_incline"]["guardband"]["decision"] == ASME_GUARDBAND_INDETERMINATE_RESCAN

    # Parabolic 2D ZNCC 0.0176 px resolves Z=1.8m (< 3.60 mm) and statutory 1:12 incline -> COMPLIANT_PASS
    assert r1["subpixel_zncc_beampro_50mm_z1800_depth"]["expanded_uncertainty_U_95"] < 3.60
    assert r1["subpixel_zncc_beampro_50mm_z1800_incline"]["guardband"]["decision"] == ASME_COMPLIANT_PASS

    # Close range Z=950 mm (< 1.00 mm for both 50 mm Beam Pro and 64 mm Aura X1S SLAM)
    assert r1["subpixel_zncc_beampro_50mm_z950_depth"]["expanded_uncertainty_U_95"] < 1.00
    assert r1["subpixel_zncc_aura_64mm_z950_depth"]["expanded_uncertainty_U_95"] < 1.00

    # Multi-pose SE(3) 250 mm synthetic baseline achieves < 1.00 mm at Z=1.80 m
    assert r1["multipose_se3_250mm_z1800_depth"]["expanded_uncertainty_U_95"] < 1.00
    assert r1["multipose_se3_250mm_z1800_incline"]["guardband"]["decision"] == ASME_COMPLIANT_PASS

    # CONJ-AUTO-93 USB clock-skew cancellation contrast (4.0 ms uncompensated vs 0.05 ms cancelled)
    assert (
        r1["uncompensated_usb_skew_4ms_z950_depth"]["expanded_uncertainty_U_95"]
        > 2.0 * r1["subpixel_zncc_aura_64mm_z950_depth"]["expanded_uncertainty_U_95"]
    )


def test_rig2_hw02d_tetra_pdm_conj106_thermal_cancellation(_v163_gum_budgets) -> None:
    r2 = _v163_gum_budgets["rig2_hw02d_tetra_pdm"]
    assert r2["tetra_edge_mm"] == pytest.approx(80.0)
    assert r2["pdm_clock_mhz"] == pytest.approx(3.072)
    assert r2["stl_vertex_tolerance_mm"] == pytest.approx(0.20)
    assert r2["uncompensated_thermal_budget"]["guardband"]["decision"] == ASME_GUARDBAND_INDETERMINATE_RESCAN
    assert r2["conj106_thermal_cancelled_budget"]["guardband"]["decision"] == ASME_COMPLIANT_PASS
    assert r2["u95_thermal_reduction_pct"] > 75.0


def test_rig3_hw03_as5600_12bit_and_conj112_4wire_kelvin_shunt(_v163_gum_budgets) -> None:
    r3 = _v163_gum_budgets["rig3_hw03_pendulum_kelvin_shunt"]
    assert r3["as5600_bits"] == 12
    assert r3["shunt_part"] == "MSR1-0R1F1"
    assert r3["shunt_dissipated_power_w"] == pytest.approx(0.144, abs=1e-4)
    assert r3["shunt_50pct_derating_compliant"] is True
    assert r3["as5600_torque_budget"]["guardband"]["decision"] == ASME_COMPLIANT_PASS
    assert r3["shunt_2wire_ground_drop_budget"]["guardband"]["decision"] == ASME_NONCOMPLIANT_FAIL
    assert r3["shunt_4wire_kelvin_conj112_budget"]["guardband"]["decision"] == ASME_COMPLIANT_PASS
    assert r3["shunt_4wire_kelvin_conj112_budget"]["expanded_uncertainty_U_95"] < 0.010


def test_z3_first_power_interlock_canonical_2p0x1_and_eight_hazards() -> None:
    gate = Z3FirstPowerInterlockGate()
    suite = gate.run_first_power_hazard_suite()
    assert suite["z3_available"] is True
    assert suite["z3_first_power_interlock_verified"] is True
    assert suite["z3_python_parity_100pct"] is True
    assert suite["canonical_2p0x1_safe"] is True
    assert suite["first_power_hazards_caught"] == 8
    assert suite["first_power_hazards_caught"] >= 6
    for haz in suite["hazards"]:
        assert haz["caught"] is True
        assert haz["z3_status"] == "UNSAT"
        assert haz["z3_python_parity_ok"] is True
        assert isinstance(haz["witness_model"], dict) and len(haz["witness_model"]) >= 2


def test_pmel_docs_exist_on_disk_and_pass_scrubber() -> None:
    for rel, required_marker in (
        (BENCH_GUM_BUDGETS_REL, "CONJ-AUTO-106"),
        (XREAL_DAY1_FLIGHT_PLAN_REL, "#MG62781"),
        (PMEL_FIRST_POWER_RUNBOOK_REL, "W1212523AS6C1"),
    ):
        p = REPO_ROOT / rel
        assert p.is_file(), f"Missing PMEL doc: {rel}"
        txt = p.read_text(encoding="utf-8")
        assert len(txt) >= 500
        assert required_marker in txt
        scrub_text(txt, rel)


def test_sidecar_cow_mtime_ns_cache_and_compiled_readonly_svd(
    tmp_path: Path,
    readonly_repo_svd_core: dict,
) -> None:
    f = tmp_path / "cached_sidecar.json"
    f.write_text(json.dumps({"v": 1, "nested": {"tag": "initial"}}), encoding="utf-8")

    d1 = load_cached_sidecar_json(f, copy_on_write=True)
    assert d1["v"] == 1
    # Mutate returned copy and verify cache isolation
    d1["nested"]["tag"] = "mutated_caller"
    d2 = read_cached_sidecar_json(f, copy_on_write=True)
    assert d2["nested"]["tag"] == "initial"

    # Overwrite with distinct size/content & bump mtime_ns -> cache must invalidate
    f.write_text(json.dumps({"v": 2, "nested": {"tag": "updated_payload"}}), encoding="utf-8")
    st = f.stat()
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))
    d3 = load_cached_sidecar_json(f, copy_on_write=True)
    assert d3["v"] == 2
    assert d3["nested"]["tag"] == "updated_payload"

    compiled = _compile_svd_sidecar_matrices(readonly_repo_svd_core)
    for key in ("u_core", "b_r", "a_r", "lift_e", "p_perp", "thm_feat_mat", "thm_key_perp_mat"):
        arr = compiled[key]
        assert isinstance(arr, np.ndarray)
        assert arr.flags.writeable is False


def test_cli_pmel_subcommand_all_four_actions_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    parser = _build_v2_parser()
    for act in ("audit", "gum", "xreal-flight-plan", "first-power"):
        parsed = parser.parse_args(["pmel", "--action", act, "--json"])
        assert parsed.command == "pmel"
        assert parsed.action == act
        assert parsed.json is True

        rc = _run_v2_subcommand(["pmel", "--action", act, "--repo-root", str(REPO_ROOT), "--json"])
        assert rc == 0
        out = capsys.readouterr().out
        doc = json.loads(out)
        assert doc["ok"] is True
        assert doc["action"] == act


def test_at_dream_zero_refresh_pmel_routing_across_modes(_v163_shared_runtime) -> None:
    store, svc, _client = _v163_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    routes = (
        ("dream", {"mode": "PMEL_METROLOGY", "action": "PMEL_GUM_AUDIT"}, "gum_budgets"),
        ("dream", {"mode": "PMEL_METROLOGY", "action": "PMEL_XREAL_FLIGHT_PLAN"}, "flight_plan_markdown"),
        ("dream", {"mode": "PMEL_METROLOGY", "action": "PMEL_FIRST_POWER_INTERLOCK"}, "first_power_interlock"),
        ("dream", {"mode": "REALITY", "action": "PMEL_GUM_AUDIT"}, "gum_budgets"),
        ("dream", {"mode": "HORIZON", "action": "PMEL_XREAL_FLIGHT_PLAN"}, "flight_plan_markdown"),
        ("dream", {"mode": "QUARTERMASTER", "action": "PMEL_FIRST_POWER_INTERLOCK"}, "first_power_interlock"),
        ("dream_reality_transducer", {"action": "PMEL_GUM_AUDIT"}, "gum_budgets"),
        ("dream_sovereign_horizon", {"action": "PMEL_FIRST_POWER_INTERLOCK"}, "first_power_interlock"),
    )
    for tool_name, args, expected_key in routes:
        res = svc.call_tool(tool_name, args)
        assert res["ok"] is True
        assert res["overlay_mutated"] is False
        assert res["iso_gum_uncertainty_engine_verified"] is True
        assert res["asme_guardband_abstention_verified"] is True
        assert res["z3_first_power_interlock_verified"] is True
        assert res["first_power_hazards_caught"] >= 6
        assert res["actual_spend_executed_usd"] == 0.0
        assert res["auto_checkout_permitted"] is False
        assert expected_key in res

    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen


def test_console_health_and_sse_pmel_v163_badge_and_card(_v163_shared_runtime) -> None:
    _store, _svc, client = _v163_shared_runtime
    hd = client.get("/health").json()
    assert hd["version"] == "24.0.0"
    assert hd["tool_count"] == 10
    assert hd["pmel_v163_ready"] is True
    assert hd["iso_gum_uncertainty_engine_verified"] is True
    assert hd["asme_guardband_abstention_verified"] is True
    assert hd["xreal_day1_flight_plan_generated"] is True
    assert hd["z3_first_power_interlock_verified"] is True
    assert hd["first_power_hazards_caught"] >= 6
    assert hd["actual_spend_executed_usd"] == 0.0
    assert hd["auto_checkout_permitted"] is False

    html_doc = client.get("/console").text
    assert 'id="pmel-guardband-badge"' in html_doc
    assert 'id="pmel-v163-card"' in html_doc

    sse_text = client.get("/console/events?once=true").text
    assert "event: pmel_v163_telemetry" in sse_text
    assert '"pmel_v163_ready":true' in sse_text


def test_sidecar_frozen_115_theorems_89_mops_and_plan_77_continuity(
    readonly_repo_capsule: dict,
) -> None:
    pmel = readonly_repo_capsule.get("pmel_v163_telemetry") or {}
    assert pmel.get("synthetic_physics_churn_frozen") is False
    assert int(pmel.get("total_theorems_indexed", 0)) >= 118
    assert pmel.get("conj_auto_116_reserved_unminted", True) is True
    assert "CONJ-AUTO-116" not in (readonly_repo_capsule.get("theorem_taste_index") or {})
    assert int(readonly_repo_capsule.get("max_mop_id", 0)) == 89
    assert int(readonly_repo_capsule.get("max_plan_id", 0)) >= 77
    assert pmel.get("iso_gum_uncertainty_engine_verified") is True
    assert pmel.get("asme_guardband_abstention_verified") is True
    assert pmel.get("xreal_day1_flight_plan_generated") is True
    assert pmel.get("z3_first_power_interlock_verified") is True
    assert int(pmel.get("first_power_hazards_caught", 0)) >= 6
    open_ids = set(pmel.get("active_open_spark_ids") or [])
    assert {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}.issubset(open_ids)
    assert "SPARK-88C86B37" in set(pmel.get("pruned_closed_spark_ids") or [])


# ---------------------------------------------------------------------------
# Tier 2: Deep Tests (5 tests -> >= 82 total deep tests in <= 120.0s)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_gum_monte_carlo_25k_empirical_95pct_coverage() -> None:
    budgets = certify_three_rig_gum_budgets()
    rng = np.random.default_rng(seed=20261630)
    n_mc = 25_000

    # Rig 1: Z = (b*f)/(d + f*d_theta) + 250*d_t at Z=1800 mm, ZNCC 0.0176 px
    r1_b = budgets["rig1_xreal_mg62781"]["subpixel_zncc_beampro_50mm_z1800_depth"]
    d_nom = (50.0 * 720.0) / 1800.0
    d_s = rng.normal(d_nom, 0.0176, n_mc)
    b_s = rng.normal(50.0, 0.008, n_mc)
    f_s = rng.normal(720.0, 0.08, n_mc)
    th_s = rng.uniform(-4.0e-6 * math.sqrt(3.0), 4.0e-6 * math.sqrt(3.0), n_mc)
    dt_s = rng.uniform(-0.00005 * math.sqrt(3.0), 0.00005 * math.sqrt(3.0), n_mc)
    z_mc = (b_s * f_s) / (d_s + f_s * th_s) + 250.0 * dt_s
    cov_r1 = float(np.mean(np.abs(z_mc - r1_b["nominal_value"]) <= r1_b["expanded_uncertainty_U_95"]))
    assert 0.935 <= cov_r1 <= 0.975, f"Rig 1 empirical coverage {cov_r1:.4f} outside [0.935, 0.975]"

    # Rig 2: CONJ-AUTO-106 thermal ratio
    r2_b = budgets["rig2_hw02d_tetra_pdm"]["conj106_thermal_cancelled_budget"]
    t_nom_c = 22.0
    c_nom = 331_300.0 * math.sqrt(1.0 + t_nom_c / 273.15)
    t_pdm = 1.0 / 3_072_000.0
    u_tau = math.sqrt((t_pdm / math.sqrt(12.0)) ** 2 + (0.25 * t_pdm) ** 2)
    tau_t = rng.normal(500.0 / c_nom, u_tau, n_mc)
    tau_r = rng.normal(80.0 / c_nom, u_tau / 2.0, n_mc)
    l_ref = rng.uniform(80.0 - 0.05, 80.0 + 0.05, n_mc)
    t_grad = rng.uniform(-0.10, 0.10, n_mc)
    stl = rng.uniform(-0.20, 0.20, n_mc)
    r_mc = l_ref * (tau_t / tau_r) * np.sqrt((1.0 + (t_nom_c + t_grad) / 273.15) / (1.0 + t_nom_c / 273.15)) + stl
    cov_r2 = float(np.mean(np.abs(r_mc - r2_b["nominal_value"]) <= r2_b["expanded_uncertainty_U_95"]))
    assert 0.935 <= cov_r2 <= 0.975, f"Rig 2 empirical coverage {cov_r2:.4f} outside [0.935, 0.975]"

    # Rig 3: MSR1-0R1F1 4-wire Kelvin shunt current error
    r3_b = budgets["rig3_hw03_pendulum_kelvin_shunt"]["shunt_4wire_kelvin_conj112_budget"]
    dt_self = 0.144 * 55.0
    vs = rng.normal(0.120, 8.0e-5, n_mc)
    vg = rng.uniform(-2.5e-5, 2.5e-5, n_mc)
    r0 = rng.normal(0.100, 0.0002, n_mc)
    tcr = rng.uniform(-20.0, 20.0, n_mc)
    i_err_mc = (vs + vg) / (r0 * (1.0 + tcr * 1e-6 * dt_self)) - 1.20
    cov_r3 = float(np.mean(np.abs(i_err_mc - r3_b["nominal_value"]) <= r3_b["expanded_uncertainty_U_95"]))
    assert 0.935 <= cov_r3 <= 0.975, f"Rig 3 empirical coverage {cov_r3:.4f} outside [0.935, 0.975]"


@pytest.mark.deep
def test_deep_z3_vs_python_exhaustive_step_permutations_and_boundaries() -> None:
    gate = Z3FirstPowerInterlockGate()
    assert gate.z3_available is True

    cases: list[tuple[dict, bool]] = [
        ({}, True),
        ({"r_iso_mohm": 0}, False),
        ({"r_iso_mohm": 9}, False),
        ({"r_iso_mohm": 10}, True),
        ({"r_iso_mohm": 250}, True),
        ({"esd_mat_w1212523as6c1_grounded": False}, False),
        ({"ka3005d_cv_mv": 11949}, False),
        ({"ka3005d_cv_mv": 11950}, True),
        ({"ka3005d_cv_mv": 12050}, True),
        ({"ka3005d_cv_mv": 12051}, False),
        ({"ka3005d_cc_ma": 99}, False),
        ({"ka3005d_cc_ma": 100}, True),
        ({"ka3005d_cc_ma": 1200}, True),
        ({"ka3005d_cc_ma": 1201}, False),
        ({"crc16_watchdog_period_ms": 0}, False),
        ({"crc16_watchdog_period_ms": 1}, True),
        ({"crc16_watchdog_period_ms": 100}, True),
        ({"crc16_watchdog_period_ms": 101}, False),
        # Step-order inversions
        ({"step_galvanic_dmm_check": 7, "step_ka3005d_12v_load_connect": 1}, False),
        ({"step_ka3005d_open_load_preset": 6, "step_ka3005d_12v_load_connect": 2}, False),
        ({"step_ffc_pin1_optical_inspect": 5, "step_logic_3v3_5v_usb_iso_up": 3}, False),
        ({"step_drp_hil_crc16_watchdog_lock": 7, "step_drv8313_motor_enable": 5}, False),
        ({"step_ka3005d_12v_load_connect": 7, "step_drv8313_motor_enable": 6}, False),
        # Guardband boundary pairs
        ({"metrology_abs_margin_mm": 38, "metrology_u95_mm": 39, "metrology_decision": ASME_COMPLIANT_PASS}, False),
        ({"metrology_abs_margin_mm": 38, "metrology_u95_mm": 39, "metrology_decision": ASME_NONCOMPLIANT_FAIL}, False),
        (
            {
                "metrology_abs_margin_mm": 38,
                "metrology_u95_mm": 39,
                "metrology_decision": ASME_GUARDBAND_INDETERMINATE_RESCAN,
            },
            True,
        ),
        ({"metrology_abs_margin_mm": 39, "metrology_u95_mm": 39, "metrology_decision": ASME_COMPLIANT_PASS}, True),
        # Dual-fault simultaneous trigger
        ({"r_iso_mohm": 1, "ffc_contact_orientation": "INVERTED_TOP_UP"}, False),
    ]
    for patch, expected_safe in cases:
        state = {**CANONICAL_2P0X1_FIRST_POWER_STATE, **patch}
        ver = gate.verify_sequence(state)
        assert ver["z3_python_parity_ok"] is True
        assert ver["safe_to_energize"] is expected_safe, f"patch={patch} got {ver}"


@pytest.mark.deep
def test_deep_isolated_pmel_v163_autonomy_epoch_and_18_predicates(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    iso_jdir = tmp_path / "journals"
    iso_sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", iso_jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", iso_sdir)

    common_kwargs = dict(
        journals_dir=iso_jdir,
        sidecars_dir=iso_sdir,
        capsule_path=tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        omnibus_v163_path=tmp_path / "NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        omnibus_v160_path=tmp_path / "NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 10.5,
            "full_suite_duration_s": 10.5,
            "speedup_factor": 5.14,
            "passed": 461,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=82,
        deep_tier_duration_s=35.0,
        cloud_run_deployed_v163=True,
        cloud_run_revision="dream-mcp-cortex-v163-test",
    )

    res1 = FreeRunningAutonomyHarness.run_pmel_v163_epoch(**common_kwargs)
    assert res1["ok"] is True
    assert res1["acceptance_predicate_report"]["passed"] is True
    assert res1["acceptance_predicate_report"]["checked_count"] == 18
    tel = res1["pmel_v163_telemetry"]
    assert tel["synthetic_physics_churn_frozen"] is True
    assert tel["total_theorems_indexed"] >= 115
    assert "CONJ-AUTO-116" not in (res1["wake_capsule"].get("theorem_taste_index") or {})
    assert tel["max_mop_id"] == 89
    assert tel["max_plan_id"] >= 77
    assert tel["iso_gum_uncertainty_engine_verified"] is True
    assert tel["asme_guardband_abstention_verified"] is True
    assert tel["xreal_day1_flight_plan_generated"] is True
    assert tel["z3_first_power_interlock_verified"] is True
    assert tel["first_power_hazards_caught"] >= 6
    assert tel["human_fiduciary_signoff_required"] is True
    assert tel["auto_checkout_permitted"] is False
    assert tel["actual_spend_executed_usd"] == 0.0
    assert tel["self_requeue_work_orders_published"] == 0
    assert tel["inline_completion_bytes"] <= 24576
    entries_after_1 = int(res1["journal_manifest"]["total_entries"])

    # Idempotence check: running a second time adds 0 duplicate journal entries
    res2 = FreeRunningAutonomyHarness.run_pmel_v163_epoch(**common_kwargs)
    assert res2["ok"] is True
    assert int(res2["journal_manifest"]["total_entries"]) == entries_after_1


@pytest.mark.deep
def test_deep_v163_omnibus_pmel_docs_and_public_github_pii_scrub() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    omni_163 = REPO_ROOT / "docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md"
    omni_160 = REPO_ROOT / "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md"
    assert omni_163.is_file(), "Missing NOTEBOOK_V9_TO_V163_OMNIBUS.md"
    assert omni_160.is_file(), "Missing NOTEBOOK_V9_TO_V160_OMNIBUS.md"
    txt_163 = omni_163.read_text(encoding="utf-8")
    assert "PLAN-77" in txt_163
    assert "JRN-0576" in txt_163

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True, pub["violations"][:5]
    assert hw["ok"] is True, hw["violations"][:5]
    for fname in (
        "BENCH_GUM_UNCERTAINTY_BUDGETS.md",
        "XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md",
        "PMEL_SAFE_FIRST_POWER_RUNBOOK.md",
    ):
        assert any(fname in p for p in hw["files_scanned"]), f"Unscanned PMEL doc: {fname}"


@pytest.mark.deep
def test_deep_oauth21_authenticated_mcp_jsonrpc_pmel_first_power(_v163_shared_runtime) -> None:
    store, _svc, client = _v163_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    # Unauthenticated POST /mcp must return 401
    unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert unauth.status_code == 401

    # Complete OAuth 2.1 DCR + PKCE S256 token flow
    redir = "https://oauth.googleusercontent.com/callback/pmel163"
    reg = client.post("/oauth/register", json={"redirect_uris": [redir]})
    assert reg.status_code in (200, 201)
    cid = reg.json()["client_id"]
    ver = "p" * 64
    auth = client.post(
        "/oauth/authorize",
        data={
            "passcode": _TEST_PASSCODE,
            "client_id": cid,
            "redirect_uri": redir,
            "response_type": "code",
            "code_challenge": compute_pkce_s256(ver),
            "code_challenge_method": "S256",
            "scope": "mcp:tools dream:cortex",
            "state": "pmel163",
            "resource": "https://testserver/mcp",
        },
        follow_redirects=False,
    )
    code = auth.headers["location"].split("code=")[1].split("&")[0]
    tok_res = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": cid,
            "redirect_uri": redir,
            "code_verifier": ver,
        },
    )
    assert tok_res.status_code == 200
    bearer = tok_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {bearer}", "Accept": "application/json"}

    r1 = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "dream",
                "arguments": {"mode": "PMEL_METROLOGY", "action": "PMEL_FIRST_POWER_INTERLOCK"},
            },
        },
    )
    assert r1.status_code == 200
    body1 = json.loads(r1.json()["result"]["content"][0]["text"])
    assert body1["ok"] is True
    assert body1["z3_first_power_interlock_verified"] is True
    assert body1["first_power_hazards_caught"] >= 6
    assert body1["overlay_mutated"] is False

    r2 = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "dream_reality_transducer",
                "arguments": {"action": "PMEL_XREAL_FLIGHT_PLAN"},
            },
        },
    )
    assert r2.status_code == 200
    body2 = json.loads(r2.json()["result"]["content"][0]["text"])
    assert body2["ok"] is True
    assert body2["xreal_day1_flight_plan_generated"] is True
    assert body2["overlay_mutated"] is False
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen

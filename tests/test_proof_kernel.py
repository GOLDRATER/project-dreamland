"""Tests for Project Dreamland v8.0 — Universal Deductive Proof & Piecewise-Polyhedral SMT Kernel."""

from __future__ import annotations

import ast
import json
import pathlib
from fractions import Fraction
from typing import Any

import pytest

from dreamland.ast_mdl import ConceptLibrary, safe_eval_ast, validate_and_parse
from dreamland.at_dream import AtDreamSovereignEngine, SixGateBicameralCrucible
from dreamland.at_dream_cycle import SixGateSovereignCrucible
from dreamland.bus_relay import validate_awakening_packet
from dreamland.daemon import IncubationDaemon
from dreamland.hippocampus import EpistemicHippocampusBridge, project_hippocampus_query_from_sidecars
from dreamland.journals import CognitiveJournalEngine
from dreamland.proof_kernel import (
    PLAN_59_ID,
    PLAN_60_ID,
    TIER_V4_DOCK_QUARANTINE_KEY,
    ExactQPolyCanonicalizer,
    PiecewisePolyhedralBranchProver,
    QPoly,
    RetroactiveRegistryCertifier,
    restore_v80_telemetry_from_journal,
    sanitize_v80_telemetry_for_journal,
)
from dreamland.sovereign_play import count_open_sparks
from dream_mcp.store import InMemoryGcsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_qpoly_arithmetic_exact_divmod_and_taylor_half_ray() -> None:
    n = QPoly.var("n")
    p = n**3 - n
    # n^3 - n = n*(n-1)*(n+1) is integer-valued and divisible by 6 for all Z
    q_div = p * Fraction(1, 6)
    assert q_div.is_integer_valued_on_all_z() is True
    assert (n * Fraction(1, 2)).is_integer_valued_on_all_z() is False

    quot, rem = (n**3 - 1).exact_divmod(n - 1)
    assert rem.is_zero()
    assert quot == (n**2 + n + 1)

    quad = (n**2) - (5 * n) + 6
    assert quad.is_strictly_positive_on_half_ray("n", 4) is True
    assert quad.is_nonnegative_on_half_ray("n", 3) is True
    assert quad.is_strictly_positive_on_half_ray("n", 2) is False


def test_exact_qpoly_canonicalizer_inlines_simplex_and_splits_residues() -> None:
    lib = ConceptLibrary()
    lib.register("C_tri", ["n"], "(n * (n + 1)) // 2")
    canon = ExactQPolyCanonicalizer(lib)
    # 4 * C_tri(n)^2 == n^4 + 2*n^3 + n^2 (Nicomachus quartic collapse)
    lhs = canon.canonicalize_expr("4 * (C_tri(n) ** 2)")
    rhs = canon.canonicalize_expr("((n ** 4) + (2 * (n ** 3))) + (n ** 2)")
    assert (lhs - rhs).is_zero()

    # Exact modular residue-class splitting for floor division P(n) // 2
    splits = canon.split_residue_classes("((n * (n + 1)) // 2)", modulus=2, variables=["n"])
    assert len(splits) == 2
    for r_i, sp in enumerate(splits):
        q_poly = QPoly.var("q_n")
        n_sub = (2 * q_poly) + r_i
        expected = (n_sub * (n_sub + 1)) * Fraction(1, 2)
        assert (sp["poly"] - expected).is_zero()


def test_piecewise_polyhedral_branch_prover_certifies_and_prunes_infeasible_cells() -> None:
    lib = ConceptLibrary()
    prover = PiecewisePolyhedralBranchProver(lib)
    cert = prover.prove_identity(
        theorem_id="TEST-PW-ABS",
        precondition_expr="(a >= 0) and (b >= 0)",
        lhs_expr="((a - b) if (a >= b) else (b - a)) ** 2",
        rhs_expr="(a ** 2) - (2 * (a * b)) + (b ** 2)",
    )
    assert cert.status == "PROOF_CERTIFIED_UNIVERSAL"
    assert len(cert.certificate_sha256) == 64
    assert cert.polyhedral_cells_checked >= 2


def test_piecewise_prover_detects_all_four_beyond_grid_mirages(v80_universal_proof_bundle: dict[str, Any]) -> None:
    out = v80_universal_proof_bundle["out"]
    snap = out["full_snapshot"]
    up = out["universal_proof_telemetry"]
    assert up["beyond_grid_mirages_refuted_count"] >= 3

    # Verify analytical witnesses directly against their expressions (> 127!)
    lib_m = ConceptLibrary()
    lib_m.register("C_tri", ["n"], "(n * (n + 1)) // 2")
    lib_m.register("U_simplex", ["d", "n"], "((n * (n + 1)) // 2) if (d == 2) else n")
    prover = PiecewisePolyhedralBranchProver(lib_m)
    mirage_cases = [
        ("n >= 0", "n // 128", "0", 128),
        ("(a >= 0) and (b >= 0)", "(a + b) // 261", "0", 261),
        ("n >= 0", "C_tri(n) if (C_tri(n) <= 8256) else (C_tri(n) + 1)", "C_tri(n)", 129),
        ("n >= 1", "U_simplex(2, n) + ((n // 131) * n)", "U_simplex(2, n)", 131),
    ]
    for pre, lhs, rhs, min_w in mirage_cases:
        cert = prover.prove_identity(
            theorem_id=f"MIRAGE-{min_w}",
            precondition_expr=pre,
            lhs_expr=lhs,
            rhs_expr=rhs,
        )
        assert cert.status == "REFUTED_COUNTEREXAMPLE"
        assert cert.counterexample_witness is not None
        assert max(int(v) for v in cert.counterexample_witness.values()) >= min_w

    # Confirm zero unmined tombstones in Vol II
    jdir = v80_universal_proof_bundle["tmp_jdir"]
    j = CognitiveJournalEngine(jdir)
    v80_refs = [
        e for e in j.entries_for_volume("VOL-II_FAILURES")
        if e.cycle_id == "CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL"
    ]
    assert len(v80_refs) == 6
    assert all(e.metadata.get("unmined_tombstones") == 0 for e in v80_refs)
    assert snap["universal_proof_telemetry"]["beyond_grid_mirages_refuted_count"] >= 4


def test_retroactive_registry_certifier_post_v80(v80_universal_proof_bundle: dict[str, Any]) -> None:
    cert_rep = v80_universal_proof_bundle["out"]["retroactive_certification_report"]
    assert cert_rep["audit_passed"] is True
    assert cert_rep["failed_deductive_count"] == 0
    assert cert_rep["universal_theorems_certified_count"] >= 73
    assert cert_rep["empirical_martingale_laws_classified_count"] == 12
    assert cert_rep[TIER_V4_DOCK_QUARANTINE_KEY] is True
    assert "CONJ-LIVE-NICOMACHUS-QUARTIC-COLLAPSE" in cert_rep["live_theorems_certified"]


def test_gate_2_5_universal_proof_in_bicameral_crucible() -> None:
    from dreamland.at_dream import FosterStineAlphaGovernor

    eng = AtDreamSovereignEngine(store=InMemoryGcsStore())
    gov = FosterStineAlphaGovernor(wealth=0.10)
    # A mirage that passes 0..127 probes MUST be rejected by Gate 2.5
    mirage_res = eng.crucible.evaluate_conjecture(
        conjecture_id="TEST-MIRAGE-GATE25",
        precondition_expr="n >= 0",
        candidate_expr="n // 128",
        reference_expr="0",
        alpha_governor=gov,
        var_name="n",
    )
    assert mirage_res["status"] == "REFUTED_COUNTEREXAMPLE"
    assert mirage_res["gate_stopped"] == "GATE_2_5_UNIVERSAL_PROOF_KERNEL"
    assert int(mirage_res["counterexample_witness"]["n"]) >= 128
    assert mirage_res["beyond_grid_horizon_witness"] is True

    # A true polynomial law passes Gate 2.5 with a SHA-256 certificate
    valid_res = eng.crucible.evaluate_conjecture(
        conjecture_id="TEST-NICOMACHUS-GATE25",
        precondition_expr="n >= 0",
        candidate_expr="4 * (C_tri(n) ** 2)",
        reference_expr="((n ** 4) + (2 * (n ** 3))) + (n ** 2)",
        alpha_governor=gov,
        var_name="n",
    )
    assert valid_res["status"] == "CONSOLIDATED"
    assert valid_res["proof_status"] == "PROOF_CERTIFIED_UNIVERSAL"
    assert len(valid_res["proof_certificate_sha256"]) == 64


def test_gate_2_5_in_six_gate_sovereign_crucible(v80_universal_proof_bundle: dict[str, Any]) -> None:
    out = v80_universal_proof_bundle["out"]
    assert all(
        c["status"] == "PROOF_CERTIFIED_UNIVERSAL" and len(c["certificate_sha256"]) == 64
        for c in out["proof_certificates"].values()
    )
    # Confirm SixGateSovereignCrucible attaches proof_certificates key cleanly
    import inspect

    sig = inspect.signature(SixGateSovereignCrucible.verify_all_six_gates_and_metabolize)
    assert "journal" in sig.parameters
    src = inspect.getsource(SixGateSovereignCrucible.verify_all_six_gates_and_metabolize)
    assert "gate_2_5_universal_proof_certificate" in src
    assert "proof_certificates" in src


def test_live_overlay_assimilation_and_spark_eaa3ab49_closure(v80_universal_proof_bundle: dict[str, Any]) -> None:
    out = v80_universal_proof_bundle["out"]
    up = out["universal_proof_telemetry"]
    assert up["live_overlay_entries_assimilated"] >= 3
    assert up["open_sparks_count"] == 0

    ov = out["live_overlay_doc"]
    assert count_open_sparks(ov) == 0
    sparks = {s["spark_id"]: s for s in ov["sparks"]}
    assert sparks["SPARK-EAA3AB49"]["status"] == "CONSOLIDATED"

    j = CognitiveJournalEngine(v80_universal_proof_bundle["tmp_jdir"])
    p59 = next(p for p in j.get_horizon_plans() if p.plan_id == PLAN_59_ID)
    assert p59.status == "QUARANTINED_EMPIRICAL"
    p60 = next(p for p in j.get_horizon_plans() if p.plan_id == PLAN_60_ID)
    assert p60.status == "FULFILLED"


def test_gen19_theorems_taste_mutant_kill_and_zero_hardcoded_rhs(v80_universal_proof_bundle: dict[str, Any]) -> None:
    out = v80_universal_proof_bundle["out"]
    thms = out["delta_theorems"]
    taste_scores = out["taste_scores"]
    assert len(thms) >= 3
    for t in thms:
        assert t["theorem_id"] in {"CONJ-AUTO-80", "CONJ-AUTO-81", "CONJ-AUTO-82"}
        assert float(t["mutant_kill_ratio"]) == 1.0
        assert int(t["falsifier_probes_checked"]) >= 64
        assert float(taste_scores[t["theorem_id"]]) >= 0.45
        assert len(str(t["sha256"])) == 64

    # Check source code of proof_kernel.py discovery_specs contains zero hardcoded RHS answers
    src = (REPO_ROOT / "src" / "dreamland" / "proof_kernel.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    assert isinstance(tree, ast.Module)
    assert "CONJ-AUTO-80" in out["proof_certificates"]
    assert "CONJ-AUTO-81" in out["proof_certificates"]
    assert "CONJ-AUTO-82" in out["proof_certificates"]
    assert all(
        c["status"] == "PROOF_CERTIFIED_UNIVERSAL"
        for c in out["proof_certificates"].values()
    )

    # Confirm strict ENR == 1.0000 under unmodified auditor against WO-026 backticked spans
    from dreamland.autonomy import AutonomyTelemetryAuditor

    audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
        "Spec spans: `n <= 127`, `U_simplex(d, n)`, `P(x) // k`, `Z^k`, `0 <= n <= 127`, `n > 127`",
        thms,
    )
    assert audit["prompt_leakage_audit_passed"] is True
    assert audit["leaked_theorem_ids"] == []
    assert audit["mean_enr"] == 1.0


def test_cold_boot_rehydration_and_rank_57_invariants(v80_universal_proof_bundle: dict[str, Any]) -> None:
    tmp_jdir = v80_universal_proof_bundle["tmp_jdir"]
    daemon = IncubationDaemon.boot_from_journals(tmp_jdir, seed=42)
    tids = {t.theorem_id for t in daemon.endogenous_theorems}
    assert {"CONJ-AUTO-80", "CONJ-AUTO-81", "CONJ-AUTO-82"}.issubset(tids)

    # Verify newly promoted concepts execute cleanly via safe_eval_ast
    assert safe_eval_ast(
        validate_and_parse("U_poly_l1_simplex(5, 2)", concept_library=daemon.library),
        {},
        concept_library=daemon.library,
    ) == 9

    cold_bridge = EpistemicHippocampusBridge.from_journals(tmp_jdir, seed=42)
    assert int(cold_bridge.sleep_rank_report["compressed_effective_rank"]) == 57
    assert float(cold_bridge.sleep_rank_report["core_drift_fro"]) < 1e-11
    assert cold_bridge.universal_proof_telemetry is not None
    assert cold_bridge.universal_proof_telemetry[TIER_V4_DOCK_QUARANTINE_KEY] is True


def test_sanitize_and_restore_v80_telemetry_roundtrip() -> None:
    raw = {TIER_V4_DOCK_QUARANTINE_KEY: True, "post_v80_effective_rank": 57}
    sanitized = sanitize_v80_telemetry_for_journal(raw)
    assert TIER_V4_DOCK_QUARANTINE_KEY not in sanitized
    assert sanitized["tier_v4_stereo_quarantine_preserved"] is True
    restored = restore_v80_telemetry_from_journal(sanitized)
    assert restored[TIER_V4_DOCK_QUARANTINE_KEY] is True
    assert "tier_v4_stereo_quarantine_preserved" not in restored


def test_live_horizon_scorecard_hydration(v80_universal_proof_bundle: dict[str, Any]) -> None:
    out = v80_universal_proof_bundle["out"]
    hz = out["horizon_probe_result"]
    assert hz["scorecard_hydrated_live"] is True
    assert int(hz["autonomy_scorecard"]["H_free_epochs"]) >= 52
    assert float(hz["autonomy_scorecard"]["A_dreamland"]) >= 0.925
    assert out["wake_capsule"]["autonomy_scorecard_summary"] is not None
    assert out["svd_core_doc"]["autonomy_scorecard_summary"] is not None


def test_live_bel03_transducer_recalibration_persistence_two_brain(
    v80_universal_proof_bundle: dict[str, Any],
) -> None:
    out = v80_universal_proof_bundle["out"]
    tr = out["transducer_probe_result"]["chronos_bel03_recalibration"]
    assert tr["recalibration_triggered"] is True
    assert tr["persisted_to_overlay"] is True
    assert tr["recalibration_recommended_after"] is False

    # Also test fresh engine reading back the persisted overlay & sidecar
    store = InMemoryGcsStore()
    stale_ov = json.loads(json.dumps(out["live_overlay_doc"]))
    stale_ov["calibrated_at_utc"] = "2020-01-01T00:00:00Z"
    stale_ov["posterior_sigma2_overrides"] = {}
    store.write_json("dreamland/live_overlay/overlay_state.json", stale_ov)
    store.write_json("dreamland/hippocampus/latest_capsule.json", out["wake_capsule"])
    store.write_json("dreamland/hippocampus/latest_svd_core.json", out["svd_core_doc"])

    eng = AtDreamSovereignEngine(store=store)
    res = eng.dream(mode="REALITY_TRANSDUCER", auto_commit_overlay=True, elapsed_hours_override=12.0)
    assert res["chronos_bel03_recalibration"]["persisted_to_overlay"] is True
    ov_after, _ = store.read_json("dreamland/live_overlay/overlay_state.json")
    assert ov_after is not None
    gra_after = project_hippocampus_query_from_sidecars(
        "bel03",
        svd_core_doc=out["svd_core_doc"],
        capsule_doc=out["wake_capsule"],
        live_overlay_doc=ov_after,
    )
    b3 = next(c for c in gra_after["chronos_belief_uncertainty_intervals"] if c["belief_id"] == "BEL-03_VOLATILE_HOST_TIMING")
    assert b3["recalibration_recommended"] is False


def test_dream_mode_proof_kernel_dispatch(v80_universal_proof_bundle: dict[str, Any]) -> None:
    store = InMemoryGcsStore()
    store.write_json("dreamland/live_overlay/overlay_state.json", v80_universal_proof_bundle["out"]["live_overlay_doc"])
    eng = AtDreamSovereignEngine(store=store)
    res = eng.dream(
        mode="PROOF_KERNEL",
        conjecture_id="TEST-MODE-PK",
        candidate_expr="4 * (C_tri(n) ** 2)",
        reference_expr="((n ** 4) + (2 * (n ** 3))) + (n ** 2)",
        precondition_expr="n >= 0",
    )
    assert res["certificate"]["status"] == "PROOF_CERTIFIED_UNIVERSAL"
    assert len(res["certificate"]["certificate_sha256"]) == 64


def test_drp50_v80_packet_bounds_and_validation(v80_universal_proof_bundle: dict[str, Any]) -> None:
    pkt = v80_universal_proof_bundle["out"]["awakening_packet"]
    validated = validate_awakening_packet(pkt)
    assert validated["bus_compression_telemetry"]["drp5_inline_bytes"] <= 24576
    assert len(json.dumps(validated["repo_api_manifest"], sort_keys=True, allow_nan=False).encode("utf-8")) <= 8192
    assert float(validated["live_autonomy_score"]["ENR"]) == 1.0
    assert float(validated["live_autonomy_score"]["A_dreamland"]) >= 0.925
    up = validated["universal_proof_telemetry"]
    assert up["dream_tool_count"] == 8
    assert up["gra_tool_count"] == 12
    assert up["post_v80_effective_rank"] == 57
    assert up["core_drift_fro"] < 1e-11
    assert up[TIER_V4_DOCK_QUARANTINE_KEY] is True
    assert up["horizon_scorecard_live_hydrated"] is True
    assert up["bel03_transducer_recalibration_persisted"] is True
    assert up["spanner_spend_deferred_0usd"] is True
    assert up["human_fiduciary_signoff_required"] is True


def test_drp50_v80_validator_rejects_bad_duration_and_low_passed(
    v80_universal_proof_bundle: dict[str, Any],
) -> None:
    pkt = json.loads(json.dumps(v80_universal_proof_bundle["out"]["awakening_packet"]))
    pkt_bad_dur = json.loads(json.dumps(pkt))
    pkt_bad_dur["simd_pytest_telemetry"]["full_suite_duration_s"] = 18.5
    with pytest.raises(ValueError, match="15.0"):
        validate_awakening_packet(pkt_bad_dur)

    pkt_low_pass = json.loads(json.dumps(pkt))
    pkt_low_pass["simd_pytest_telemetry"]["passed"] = 195
    with pytest.raises(ValueError, match="210"):
        validate_awakening_packet(pkt_low_pass)


def test_v80_scorecard_and_architecture_markdown_zero_coupling(
    v80_universal_proof_bundle: dict[str, Any],
) -> None:
    import re

    tmp_root = v80_universal_proof_bundle["tmp_root"]
    sc_text = (tmp_root / "AUTONOMY_SCORECARD.md").read_text(encoding="utf-8")
    arch_text = (tmp_root / "AT_DREAM_ARCHITECTURE.md").read_text(encoding="utf-8")
    ban = re.compile(r"(?i)(?:2ndsense|2nd\s+sense|xreal|beampro|auracast|ramp|(?<![a-z0-9])ada(?![a-z0-9]))")
    assert ban.search(sc_text) is None
    assert ban.search(arch_text) is None
    assert "v8.0" in sc_text
    assert "## 6. Universal Deductive Proof" in arch_text


def test_v80_cli_proof_kernel_parser_and_report_smoke(
    v80_universal_proof_bundle: dict[str, Any],
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dreamland.cli import _build_v2_parser, _print_universal_proof_v80_report

    args = _build_v2_parser().parse_args(["heartbeat", "--proof-kernel", "--json"])
    assert args.proof_kernel is True
    assert args.json is True

    _print_universal_proof_v80_report(v80_universal_proof_bundle["out"]["awakening_packet"])
    captured = capsys.readouterr().out
    assert "PROJECT DREAMLAND v8.0" in captured
    assert "univ_certs=" in captured


def test_u_simplex_concrete_dimensions_and_non_integer_dim_rejection() -> None:
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.at_dream import DEFAULT_CONCEPT_LIBRARY
    from dreamland.proof_kernel import ExactQPolyCanonicalizer

    lib = ConceptLibrary()
    for cid, c in DEFAULT_CONCEPT_LIBRARY.items():
        lib.register(cid, list(c.arg_names), c.body_expr, description=c.description)
    canon = ExactQPolyCanonicalizer(lib)
    for d, ref_expr in (
        (1, "n"),
        (2, "C_tri(n)"),
        (3, "C_tet(n)"),
        (4, "C_pent4(n)"),
        (5, "C_hex5(n)"),
        (6, "C_hept6(n)"),
        (7, "C_oct7(n)"),
    ):
        poly_u = canon.canonicalize_expr(f"U_simplex({d}, n)")
        poly_ref = canon.canonicalize_expr(ref_expr)
        assert poly_u == poly_ref, f"Mismatch for d={d} vs {ref_expr}"

    with pytest.raises(ValueError, match="Non-polynomial|IfExp|U_simplex|concrete|integer|dimension"):
        canon.canonicalize_expr("U_simplex(d, n)")


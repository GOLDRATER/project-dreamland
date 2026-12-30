"""Comprehensive unit and integration suite for Project Dreamland v1.0 (WO-GRA-DRM-001-PFO-KERNEL)."""

from __future__ import annotations

import ast
import copy
import json
import math
import pathlib
import re
import subprocess
import sys

import numpy as np
import pytest

from dreamland import (
    ALLOWED_CANDIDATE_NODES,
    JOURNAL_VOLUME_SPECS,
    PRIMITIVE_COMBINATORS,
    RECURSIVE_COMBINATORS,
    REQUIRED_DRP21_UPLINK_KEYS,
    REQUIRED_DRP22_UPLINK_KEYS,
    REQUIRED_DRP23_UPLINK_KEYS,
    REQUIRED_DRP24_UPLINK_KEYS,
    REQUIRED_DRP25_UPLINK_KEYS,
    REQUIRED_DRP30_UPLINK_KEYS,
    REQUIRED_DRP31_UPLINK_KEYS,
    REQUIRED_DRP32_UPLINK_KEYS,
    REQUIRED_DRP33_UPLINK_KEYS,
    REQUIRED_DRP40_UPLINK_KEYS,
    REQUIRED_DRP41_UPLINK_KEYS,
    REQUIRED_UPLINK_KEYS,
    FIFTH_GEN_COMBINATORS,
    FOURTH_GEN_COMBINATORS,
    SIXTH_GEN_COMBINATORS,
    THIRD_GEN_COMBINATORS,
    ZERO_INFO_AST_MARKERS,
    AssociativeContextBridge,
    AutonomousOrganogenesisSolver,
    AutonomousProposer,
    AutonomyTelemetryAuditor,
    BiTemporalChronosLedger,
    BicameralDreamEngine,
    ChronosRecalibrationReflex,
    CognitiveJournalEngine,
    ConceptLibrary,
    DRPBusMultiplexer,
    DirectFieldTransducerGate,
    EndogenousSiliconProbe,
    EpistemicHippocampusBridge,
    EpistemicMaturationGovernor,
    EpistemicTasteEvaluator,
    ExplorerHemisphere,
    FailureAlchemist,
    FirstAllowanceSelfAuditor,
    FosterStineAlphaGovernor,
    FreeRunningAutonomyHarness,
    Gen6DynamicalRegimeSynthesizer,
    HippocampusCoupledSolver,
    HippocampusDreamSynthesizer,
    HorizonPlanner,
    IncubationDaemon,
    IsomorphismSynthesizer,
    RefutedPlanMetabolizer,
    ScorecardSelfOptimizer,
    SkepticHemisphere,
    SleepRankConsolidator,
    StatelessAmnesiacSolver,
    VibrationTolerantPFO,
    WakeIntuitionCapsule,
    WakeTransferBenchmark,
    InterfaceBusFalsifier,
    InteroceptiveVector,
    MTLHypervisorViolation,
    MTLRuntimeHypervisor,
    MetaOperatorSynthesizer,
    NullSpaceFastWeightCore,
    ObservationalEquivalenceSynthesizer,
    PFOSandboxEngine,
    RAIL_A,
    RAIL_B,
    RAIL_C,
    RAIL_D,
    ResidualTask,
    SandboxViolation,
    SiliconInteroceptor,
    StatutoryGateViolation,
    StatutoryProcurementGate,
    SurpriseGatedFastWeights,
    TransducerAssimilationHarness,
    default_owned_endogenous_assets,
    encode_capacitive_cdc_frame,
    encode_spad_dtof_frame,
    encode_tmr_mag_frame,
    encode_ultrasonic_iq_frame,
    open_organogenesis_candidate_universe,
    parse_usb_transducer_frame,
    seed_genesis_backfill,
    audit_ast_mutants,
    build_adversarial_probe_grid,
    build_binomial_difference_stencil,
    canonical_ast_sha256,
    compile_reference_spec,
    compute_interoceptive_metabolic_gain,
    compute_mp_effective_rank,
    compute_raw_shannon_erank,
    compute_semantic_mdl_bits,
    compute_structural_signature,
    compute_total_mdl_score,
    compute_whitened_tracy_widom_erank,
    distill_null_space_sleep_lora,
    extract_compare_constants,
    extract_shifted_simplex_weights,
    format_shifted_simplex_comb,
    generate_ast_mutants,
    ou_variance_inflate,
    run_clean_room_falsifier,
    run_dreamland_cycle,
    run_homeostatic_sleep_dynamics,
    safe_eval_ast,
    safe_eval_ast_with_steps,
    solve_exact_rational_linear_system,
    synthesize_eulerian_meta_conjecture,
    synthesize_newton_rational_ast,
    validate_and_parse,
)
from dream_mcp.json_strict import strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text
from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
from dream_mcp.store import InMemoryGcsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 1. AST safety validator, Python 3.12 patches, and symmetric MDL metering
# ---------------------------------------------------------------------------


def test_ast_validator_pow_and_bool_exponent_guards() -> None:
    tree_ok = validate_and_parse("(3 * (n ** 2) - n) // 2")
    assert safe_eval_ast(tree_ok, {"n": 3}) == 12

    tree_zero = validate_and_parse("n ** 0")
    assert safe_eval_ast(tree_zero, {"n": 7}) == 1

    for bad_expr in (
        "n ** 9",
        "n ** -1",
        "n ** True",
        "n ** False",
        "n ** n",
        "__import__('os').system('ls')",
        "[x for x in (1, 2)]",
        "n ** '2'",
    ):
        with pytest.raises(SandboxViolation):
            validate_and_parse(bad_expr)


def test_semantic_mdl_excludes_zero_info_markers_and_scores_op_steps() -> None:
    expr_tree = validate_and_parse("(n * (n + 1) * (2 * n + 1)) // 6")
    raw_node_count = sum(1 for _ in ast.walk(expr_tree))
    semantic_node_count = sum(
        1 for node in ast.walk(expr_tree) if not isinstance(node, ZERO_INFO_AST_MARKERS)
    )
    assert semantic_node_count < raw_node_count
    assert semantic_node_count == 13

    grammar_bits = math.log2(len(ALLOWED_CANDIDATE_NODES))
    mdl_bits = compute_semantic_mdl_bits(expr_tree)
    assert mdl_bits < raw_node_count * grammar_bits

    # Verify symmetric reference spec AST + log2(1 + op_steps) scoring
    ref_spec = compile_reference_spec(
        """
        def pyramidal_odd_sum(n: int, ext_drift: int = 0) -> int:
            total = 0
            for i in range(1, n + 1):
                for j in range(1, i + 1):
                    total = total + (2 * j - 1)
            return total
        """,
        "pyramidal_odd_sum",
    )
    out_ref, ref_steps = ref_spec.eval_with_steps({"n": 10})
    out_cand, cand_steps = safe_eval_ast_with_steps(expr_tree, {"n": 10})
    assert out_ref == out_cand == 385
    assert ref_steps > cand_steps
    base_score = compute_total_mdl_score(ref_spec.ast_bits, ref_steps)
    cand_score = compute_total_mdl_score(mdl_bits, cand_steps)
    assert base_score - cand_score > 100.0


def test_bloated_spline_rejected_at_alpha_mdl_gate() -> None:
    ledger = BiTemporalChronosLedger()
    task = ResidualTask(
        residual_id="RES-103_BLOATED_SPLINE",
        var_names=["n"],
        precondition_expr="n >= 0",
        fn_name="linear_fn",
        reference_source="""
        def linear_fn(n: int, ext_drift: int = 0) -> int:
            return 3 * n + 2
        """,
        wake_anchors=[{"n": i} for i in range(6)],
        forced_candidates=[
            (
                "Bloated Lookup Spline",
                "n >= 0",
                "2 if n == 0 else (5 if n == 1 else (8 if n == 2 else (3 * n + 2)))",
            )
        ],
    )
    outcome = PFOSandboxEngine().run_task(task, ledger)
    assert outcome.status == "PARKED_LOW_COMPRESSION"
    assert outcome.verified_mdl_gain_bits < outcome.hurdle_bits
    assert ledger.tabu_entries[0].failure_mode == "INSUFFICIENT_MDL_GAIN"


# ---------------------------------------------------------------------------
# 2. Unscripted symbolic proposer (zero hardcoded solution strings)
# ---------------------------------------------------------------------------


def test_proposer_source_contains_zero_hardcoded_solution_literals() -> None:
    proposer_src = (REPO_ROOT / "src" / "dreamland" / "proposer.py").read_text(encoding="utf-8")
    for forbidden in ("760", "rise * 12", "(2 * n + 1)", "2 * n + 1", "pyramidal"):
        assert forbidden not in proposer_src, f"Hardcoded token '{forbidden}' found in proposer.py"

    # Also verify no integer literal >= 100 exists in proposer.py AST
    tree = ast.parse(proposer_src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            assert abs(node.value) < 100, f"Suspicious large constant {node.value} in proposer.py"


def test_newton_rational_and_oe_synthesizer_discover_identities() -> None:
    # Pyramidal odd sum: 3 anchors -> pentagonal; 6 anchors -> exact cubic closed form
    def pyramidal(n: int) -> int:
        return sum(2 * j - 1 for i in range(1, n + 1) for j in range(1, i + 1))

    expr_3 = synthesize_newton_rational_ast("n", [(i, pyramidal(i)) for i in range(3)])
    assert expr_3 is not None
    t3 = validate_and_parse(expr_3)
    assert safe_eval_ast(t3, {"n": 2}) == 5
    assert safe_eval_ast(t3, {"n": 3}) != pyramidal(3)

    expr_6 = synthesize_newton_rational_ast("n", [(i, pyramidal(i)) for i in range(6)])
    assert expr_6 is not None
    t6 = validate_and_parse(expr_6)
    for n in range(0, 25):
        assert safe_eval_ast(t6, {"n": n}) == pyramidal(n)

    # Bottom-up observational-equivalence grammar discovers linear 3*n+2
    oe = ObservationalEquivalenceSynthesizer()
    pre = validate_and_parse("n >= 0")
    lin_anchors = [({"n": i}, 3 * i + 2) for i in range(6)]
    lin_hits = oe.synthesize_candidates(["n"], lin_anchors, set(), pre)
    assert lin_hits
    lin_tree = validate_and_parse(lin_hits[0][2])
    assert all(safe_eval_ast(lin_tree, {"n": k}) == 3 * k + 2 for k in range(30))

    # Autonomous proposer synthesizes bounded lattice cone invariant once boundary anchors exist
    cone_anchors = [
        ({"p": 50, "q": 600}, 1),
        ({"p": 100, "q": 1200}, 1),
        ({"p": 105, "q": 1200}, 0),
        ({"p": 760, "q": 9120}, 1),
        ({"p": 761, "q": 9132}, 0),
    ]
    pre_cone = validate_and_parse("(p >= 0) and (q > 0)")
    prop = AutonomousProposer().propose(["p", "q"], cone_anchors, set(), pre_cone)
    assert prop is not None
    _, cone_expr = prop
    cone_tree = validate_and_parse(cone_expr)
    for p_val, q_val in [(0, 100), (760, 9120), (760, 9119), (761, 9132), (1000, 12000), (200, 2400)]:
        expected = 1 if (p_val <= 760 and p_val * 12 <= q_val) else 0
        assert safe_eval_ast(cone_tree, {"p": p_val, "q": q_val}) == expected


# ---------------------------------------------------------------------------
# 3. Clean-room falsifier, AST boundary probes, mutation audit & alpha governor
# ---------------------------------------------------------------------------


def test_clean_room_falsifier_extracts_compare_boundaries_and_euler_n40() -> None:
    cand_off_by_one = validate_and_parse("1 if x < 760 else 0")
    pre = validate_and_parse("x >= 0")
    assert extract_compare_constants(cand_off_by_one) == [760]

    grid = build_adversarial_probe_grid(["x"], pre, cand_off_by_one)
    x_vals = {pt["x"] for pt in grid}
    assert {759, 760, 761}.issubset(x_vals)

    cx = run_clean_room_falsifier(
        ["x"],
        pre,
        cand_off_by_one,
        lambda env, _ext=0: 1 if env["x"] <= 760 else 0,
    )
    assert cx == {"x": 760}

    # Euler n^2 + n + 41 prime indicator breaks at n=40 (41^2 = 1681)
    euler_spec = compile_reference_spec(
        """
        def euler_prime_indicator(n: int, ext_drift: int = 0) -> int:
            val = n * n + n + 41
            d = 2
            while d * d <= val:
                if val % d == 0:
                    return 0
                d = d + 1
            return 1
        """,
        "euler_prime_indicator",
    )
    cx_euler = run_clean_room_falsifier(["n"], validate_and_parse("n >= 0"), validate_and_parse("1"), euler_spec)
    assert cx_euler == {"n": 40}


def test_mutation_audit_and_alpha_investing_governor() -> None:
    tree = validate_and_parse("(n * (n + 1)) // 2")
    mutants = generate_ast_mutants(tree)
    assert len(mutants) >= 4
    eval_envs = [{"n": k} for k in range(0, 12)]
    killed, total, ratio = audit_ast_mutants(
        tree,
        eval_envs,
        lambda env, _ext=0: (env["n"] * (env["n"] + 1)) // 2,
    )
    assert total == len(mutants)
    assert killed == total
    assert ratio == 1.0

    gov = FosterStineAlphaGovernor(initial_wealth=0.08, bet_frac=0.25, payout=0.035)
    alpha1, hurdle1 = gov.next_hurdle(base_kappa_bits=8.0)
    gov.commit(alpha1, consolidated=False)
    wealth_after_reject = gov.wealth
    assert wealth_after_reject < 0.08
    alpha2, hurdle2 = gov.next_hurdle(base_kappa_bits=8.0)
    assert hurdle2 > hurdle1
    gov.commit(alpha2, consolidated=True)
    assert gov.wealth > wealth_after_reject


def test_pfo_cave_wall_quarantine_and_vacuous_precondition() -> None:
    ledger = BiTemporalChronosLedger()
    engine = PFOSandboxEngine()

    drift_task = ResidualTask(
        residual_id="RES-DRIFT",
        var_names=["n"],
        precondition_expr="n >= 0",
        fn_name="drift_fn",
        reference_source="""
        def drift_fn(n: int, ext_drift: int = 0) -> int:
            return n + (10 if ext_drift > 0 else -10)
        """,
        wake_anchors=[{"n": 1}, {"n": 2}],
        is_empirical_expectation=True,
    )
    drift_out = engine.run_task(drift_task, ledger)
    assert drift_out.status == "QUARANTINED_EMPIRICAL"
    assert drift_out.rounds_executed == 0

    vac_task = ResidualTask(
        residual_id="RES-VAC",
        var_names=["n"],
        precondition_expr="n >= 0",
        fn_name="sq_fn",
        reference_source="""
        def sq_fn(n: int, ext_drift: int = 0) -> int:
            total = 0
            for i in range(n):
                total = total + n
            return total
        """,
        wake_anchors=[{"n": 0}, {"n": 1}, {"n": 2}, {"n": 3}, {"n": 4}],
        forced_first_precondition="(n > 10) and (n < 5)",
    )
    vac_out = engine.run_task(vac_task, ledger)
    assert vac_out.status == "CONSOLIDATED"
    assert any(e.failure_mode == "VACUOUS_SPEC_GAMING" for e in ledger.tabu_entries)
    assert all(len(e.canonical_ast_sha256) == 64 for e in ledger.tabu_entries)


# ---------------------------------------------------------------------------
# 4. Marchenko-Pastur homeostatic kernel (resolves Run 1 jitter rebound)
# ---------------------------------------------------------------------------


def test_mp_effective_rank_eliminates_jitter_rebound() -> None:
    rng = np.random.default_rng(123)
    fixed_pt = rng.normal(0.0, 2.5, size=(1, 16))
    collapsed_jitter = fixed_pt + rng.normal(0.0, 0.02, size=(24, 16))

    raw_erank = compute_raw_shannon_erank(collapsed_jitter)
    mp_erank = compute_mp_effective_rank(collapsed_jitter, sigma_floor=0.052)
    assert raw_erank > 10.0  # Documents why un-denoised Shannon erank rebounded
    assert mp_erank == 0.0

    dyn = run_homeostatic_sleep_dynamics(
        verifiable_tensions=[3.4, 2.2, 3.1],
        empirical_tensions=[2.8],
        hours=8.0,
        steps=240,
        seed=42,
    )
    assert dyn["naive_min_mp_erank"] == 0.0
    assert dyn["naive_final_mp_erank"] == 0.0
    assert dyn["final_state"] == "QUIESCENT"
    assert dyn["compute_savings_pct"] >= 60.0


# ---------------------------------------------------------------------------
# 5. Bi-temporal Chronos OU ledger & strict JSON hygiene
# ---------------------------------------------------------------------------


def test_chronos_ou_variance_and_strict_json_persistence(tmp_path: pathlib.Path) -> None:
    assert ou_variance_inflate(0.001, 1.0, 0.0, 8.0) == pytest.approx(0.001)
    inflated = ou_variance_inflate(0.02, 1.0, 0.35, 8.0)
    assert 0.99 < inflated < 1.0

    with pytest.raises(ValueError):
        ou_variance_inflate(0.1, 1.0, -0.01, 8.0)

    ledger = BiTemporalChronosLedger()
    ledger.record_belief_relaxation(
        belief_id="BEL-TEST",
        domain="Deductive Math",
        volatility_nu_per_hr=0.0,
        sigma2_post_wake=0.001,
        sigma2_asymptotic=1.0,
        elapsed_silence_hours=8.0,
    )
    h64 = canonical_ast_sha256(validate_and_parse("n >= 0"), validate_and_parse("n"))
    ledger.record_tabu(
        residual_id="RES-T",
        round_idx=1,
        canonical_ast_sha256=h64,
        precondition_expr="n >= 0",
        rejected_expr="n",
        failure_mode="FALSIFIER_COUNTEREXAMPLE",
        witness="{'n': 2}",
    )
    assert ledger.is_tabu(h64)

    out_path = tmp_path / "chronos_ledger.json"
    ledger.save_json(out_path)
    reloaded = BiTemporalChronosLedger.load_json(out_path)
    assert reloaded.is_tabu(h64)
    assert len(reloaded.beliefs) == 1

    with pytest.raises(ValueError):
        ledger.record_belief_relaxation(
            belief_id="BEL-NAN",
            domain="Invalid",
            volatility_nu_per_hr=float("nan"),
            sigma2_post_wake=0.1,
            sigma2_asymptotic=1.0,
            elapsed_silence_hours=8.0,
        )

    bad_json = tmp_path / "bad_nan.json"
    bad_json.write_text('{"beliefs": [{"x": NaN}]}', encoding="utf-8")
    with pytest.raises(ValueError):
        BiTemporalChronosLedger.load_json(bad_json)


# ---------------------------------------------------------------------------
# 6. Surprise-gated fast weights & right-projected SVD null-space sleep LoRA
# ---------------------------------------------------------------------------


def test_fast_weights_and_nullspace_lora_core_orthogonality() -> None:
    rng = np.random.default_rng(7)
    w0 = rng.normal(0.0, 0.2, size=(16, 16))
    fw = SurpriseGatedFastWeights(16, 16, surprise_threshold=0.5, lr=0.9, w0=w0)

    k = rng.normal(0.0, 1.0, size=16)
    v_familiar = w0 @ k + rng.normal(0.0, 0.01, size=16)
    res_low = fw.observe(k, v_familiar)
    assert res_low["wrote"] is False
    assert np.allclose(fw.fast_matrix, 0.0)

    v_novel = rng.normal(0.0, 2.0, size=16)
    res_high = fw.observe(k, v_novel)
    assert res_high["wrote"] is True
    assert res_high["post_update_error"] < res_high["surprise_norm"]
    k_buf, v_buf = fw.export_episodic_kv()
    assert k_buf.shape == (16, 1) and v_buf.shape == (16, 1)

    lora = distill_null_space_sleep_lora(d_in=32, d_out=32, rank_r=4, seed=7)
    assert lora["post_sleep_dream_error_fro"] < 1e-10
    assert lora["naive_lora_core_forgetting_fro"] > 1.0
    assert lora["nullspace_lora_core_forgetting_fro"] < 1e-10


# ---------------------------------------------------------------------------
# 7. MTL hypervisor, end-to-end CLI, and Track A firewall audit
# ---------------------------------------------------------------------------


def test_full_dreamland_cycle_hypervisor_and_cli(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    receipt_path = tmp_path / "receipt.json"
    ledger_path = tmp_path / "ledger.json"
    receipt = run_dreamland_cycle(
        hours=8.0,
        seed=42,
        receipt_path=receipt_path,
        ledger_path=ledger_path,
    )
    assert receipt["mtl_hypervisor_verified"] is True
    assert receipt["work_package"] == "WP4"
    assert receipt["negative_constraint_tabu_count"] >= 4
    assert receipt["nullspace_sleep_lora"]["nullspace_lora_core_forgetting_fro"] < 1e-10

    by_id = {d["residual_id"]: d for d in receipt["consolidated_discoveries"]}
    assert by_id["RES-101_PYRAMIDAL_ODD_SUM"]["status"] == "CONSOLIDATED"
    assert by_id["RES-102_EULER_PRIME_ILLUSION"]["status"] == "REFUTED_PRUNED"
    assert by_id["RES-104_UNOBSERVED_EXOGENOUS_DRIFT"]["status"] == "QUARANTINED_EMPIRICAL"
    assert by_id["RES-105_BOUNDED_CONE_INVARIANT"]["status"] == "CONSOLIDATED"

    loaded_receipt = strict_json_loads(receipt_path.read_text(encoding="utf-8"))
    assert loaded_receipt["schema"] == "goldrater.dreamland.morning_wake_receipt.v1"
    assert ledger_path.exists()

    # Negative fault-injection tests for MTL-1..MTL-5
    hv = MTLRuntimeHypervisor()

    bad_mtl1 = copy.deepcopy(receipt)
    bad_mtl1["homeostatic_dynamics"]["final_state"] = "CONSOLIDATE"
    with pytest.raises(MTLHypervisorViolation, match="MTL-1"):
        hv.verify_cycle(bad_mtl1)

    bad_mtl2 = copy.deepcopy(receipt)
    bad_mtl2["homeostatic_dynamics"]["naive_min_mp_erank"] = 1.5
    with pytest.raises(MTLHypervisorViolation, match="MTL-2"):
        hv.verify_cycle(bad_mtl2)

    bad_mtl3 = copy.deepcopy(receipt)
    bad_mtl3["consolidated_discoveries"][0]["mutation_kill_ratio"] = 0.5
    with pytest.raises(MTLHypervisorViolation, match="MTL-3"):
        hv.verify_cycle(bad_mtl3)

    bad_mtl4 = copy.deepcopy(receipt)
    bad_mtl4["nullspace_sleep_lora"]["nullspace_lora_core_forgetting_fro"] = 1e-4
    with pytest.raises(MTLHypervisorViolation, match="MTL-4"):
        hv.verify_cycle(bad_mtl4)

    bad_mtl5 = copy.deepcopy(receipt)
    bad_mtl5["verified_net_compression_bits"] = float("nan")
    with pytest.raises(MTLHypervisorViolation, match="MTL-5"):
        hv.verify_cycle(bad_mtl5)

    # In-process CLI --json execution check
    from dreamland.cli import main as cli_main

    cli_receipt = tmp_path / "cli_receipt.json"
    capsys.readouterr()
    rc = cli_main(["--hours", "8.0", "--seed", "42", "--receipt-out", str(cli_receipt), "--json"])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    parsed = json.loads(captured.out)
    assert parsed["mtl_hypervisor_verified"] is True
    assert cli_receipt.exists()


def test_dreamland_sources_and_docs_pass_track_a_scrubber() -> None:
    targets = (
        sorted((REPO_ROOT / "src" / "dreamland").glob("*.py"))
        + sorted((REPO_ROOT / "docs" / "dreamland").glob("*.md"))
        + [REPO_ROOT / "GEMINI.md"]
        + sorted((REPO_ROOT / "docs" / "dreamland" / "organogenesis").glob("*"))
        + sorted((REPO_ROOT / "docs" / "dreamland" / "journals").glob("*.md"))
    )
    for path in targets:
        if path.is_file():
            scrub_text(path.read_text(encoding="utf-8"), str(path.relative_to(REPO_ROOT)))
    gemini_lines = len((REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines())
    assert 180 <= gemini_lines <= 300


# ---------------------------------------------------------------------------
# 8. Project Dreamland v2.0: ConceptLibrary, TW_1, Collider, Daemon & DRP/2.0
# ---------------------------------------------------------------------------


def test_zero_utilitarian_or_product_coupling_in_dreamland() -> None:
    product_re = re.compile(r"(?i)(?:2ndsense|2nd\s+sense|auracast)")
    legacy_statutory_re = re.compile(r"(?i)(?:ramp|(?<![a-z0-9])ada(?![a-z0-9]))")
    statutory_metrology_allowlist = {
        "l4_pin01_statutory_cegis.py",
        "l4_gpu_runner.py",
        "pmel_metrology.py",
        "autonomy.py",
        "at_dream.py",
        "cli.py",
    }
    product_hints = ("2ndsense", "2nd sense", "auracast")
    ada_re = re.compile(r"(?<![a-z0-9])ada(?![a-z0-9])")
    targets = (
        sorted((REPO_ROOT / "src" / "dreamland").glob("*.py"))
        + sorted((REPO_ROOT / "docs" / "dreamland").glob("*.md"))
        + sorted((REPO_ROOT / "docs" / "dreamland" / "organogenesis").glob("*"))
        + sorted((REPO_ROOT / "docs" / "dreamland" / "journals").glob("*.md"))
    )
    for path in targets:
        content = path.read_text(encoding="utf-8")
        low = content.lower()
        if any(s in low for s in product_hints):
            hit_p = product_re.search(content)
            assert hit_p is None, f"Coupled token {hit_p.group(0)!r} found in {path.relative_to(REPO_ROOT)}"
        if path.suffix == ".py" and path.name not in statutory_metrology_allowlist:
            if "ramp" in low or ("ada" in low and ada_re.search(low)):
                hit_s = legacy_statutory_re.search(content)
                assert hit_s is None, f"Coupled token {hit_s.group(0)!r} found in {path.relative_to(REPO_ROOT)}"


def test_concept_library_safe_ast_call_and_compressed_mdl() -> None:
    lib = ConceptLibrary()
    c_tri = lib.register("C_tri", ["n"], "(n * (n + 1)) // 2", description="Triangular basis")
    assert len(lib) == 1
    assert "C_tri" in lib
    assert len(c_tri.canonical_sha256) == 64

    sq_tree = validate_and_parse("C_tri(n) ** 2", concept_library=lib)
    hex_tree = validate_and_parse("1 + 6 * C_tri(n)", concept_library=lib)
    assert [safe_eval_ast(sq_tree, {"n": k}, concept_library=lib) for k in range(5)] == [0, 1, 9, 36, 100]
    assert [safe_eval_ast(hex_tree, {"n": k}, concept_library=lib) for k in range(5)] == [1, 7, 19, 37, 61]

    # Call-site MDL must compress compared to inlined body expansion
    expanded_sq = validate_and_parse("((n * (n + 1)) // 2) ** 2")
    assert compute_semantic_mdl_bits(sq_tree, concept_library=lib) < compute_semantic_mdl_bits(expanded_sq)

    # Disallow builtins, unregistered symbols, attributes, kwargs, wrong arity, and free variables
    for bad_call in (
        "eval(1)",
        "open('x')",
        "__import__('os')",
        "len(n)",
        "C_unknown(n)",
        "C_tri(n, 2)",
        "C_tri(n=1)",
        "n.bit_length()",
    ):
        with pytest.raises(SandboxViolation):
            validate_and_parse(bad_call, concept_library=lib)

    for bad_name in ("eval", "open", "__evil__", "123bad"):
        with pytest.raises(SandboxViolation):
            lib.register(bad_name, ["n"], "n + 1")

    with pytest.raises(SandboxViolation):
        lib.register("C_leaky", ["n"], "n + secret_offset")

    # Round-trip dict rehydration
    rehydrated = ConceptLibrary.from_dict(lib.to_dict())
    assert rehydrated.names() == ["C_tri"]
    assert rehydrated["C_tri"].canonical_sha256 == c_tri.canonical_sha256


def test_whitened_tracy_widom_erank_holds_ar1_jitter_at_zero() -> None:
    rng = np.random.default_rng(42)
    dim, w_len, steps, dt = 16, 24, 240, 0.05
    init_hist = rng.normal(0.0, 1.0, size=(w_len, dim))
    w_self = rng.normal(0.0, 1.0 / math.sqrt(dim), size=(dim, dim))
    u_s, s_s, vt_s = np.linalg.svd(w_self)
    s_s[0] = 2.35
    s_s[1:] *= 0.55
    w_self = (u_s * s_s) @ vt_s

    z_naive = init_hist[-1].copy()
    z_kernel = init_hist[-1].copy()
    hist_naive, hist_kernel = list(init_hist), list(init_hist)
    tensions = [3.4, 2.2, 3.1]
    targets = [rng.normal(0.0, 1.2, size=dim) for _ in tensions]

    naive_tw_samples: list[float] = []
    active_kernel_tw_samples: list[float] = []
    for step in range(1, steps + 1):
        z_naive = 0.72 * z_naive + 0.28 * np.tanh(w_self @ z_naive) + rng.normal(0.0, 0.02, dim)
        hist_naive.append(z_naive.copy())
        hist_naive.pop(0)

        active_u = 0.0
        force = np.zeros(dim)
        for idx, val in enumerate(tensions):
            if val <= 0.05:
                tensions[idx] = 0.0
                continue
            tensions[idx] *= math.exp(-0.42 * dt)
            if tensions[idx] > 0.05:
                active_u += tensions[idx]
                force += 0.45 * tensions[idx] * (targets[idx] - z_kernel)
        if active_u <= 0.08:
            t_ep = 0.015
            z_kernel = z_kernel - 0.15 * z_kernel * dt + math.sqrt(2.0 * t_ep * dt) * rng.normal(0, 1, dim)
            state = "QUIESCENT"
        else:
            t_ep = 0.015 + 0.35 * math.log1p(active_u)
            z_kernel = z_kernel - (0.22 * z_kernel - force) * dt + math.sqrt(2.0 * t_ep * dt) * rng.normal(0, 1, dim)
            state = "CONSOLIDATE"
        hist_kernel.append(z_kernel.copy())
        hist_kernel.pop(0)

        if step % 30 == 0:
            naive_tw_samples.append(compute_whitened_tracy_widom_erank(np.array(hist_naive)))
            if state == "CONSOLIDATE":
                active_kernel_tw_samples.append(compute_whitened_tracy_widom_erank(np.array(hist_kernel)))

    assert len(naive_tw_samples) == 8
    assert all(v == 0.0 for v in naive_tw_samples)
    assert active_kernel_tw_samples and min(active_kernel_tw_samples) > 5.0


def test_cross_idea_collider_and_endogenous_laplacian_conjecture() -> None:
    # Ensure collider.py contains zero hardcoded target solution formula strings
    collider_src = (REPO_ROOT / "src" / "dreamland" / "collider.py").read_text(encoding="utf-8")
    for forbidden in ("** 2", "6 *", "760", "1 + 6", "1 - 2 *"):
        assert forbidden not in collider_src, f"Hardcoded formula fragment '{forbidden}' in collider.py"

    sig_osc = compute_structural_signature([(1, -1), (2, 1), (3, -1), (4, 1)])
    assert sig_osc.sign_oscillating is True and sig_osc.period2_invariant is True
    sig_deg4 = compute_structural_signature([(0, 0), (1, 1), (2, 9), (3, 36), (4, 100)], max_poly_order=3)
    assert sig_deg4.finite_diff_order is None

    daemon = IncubationDaemon(seed=42)
    packet = daemon.run_until_quiescent(max_ticks=8)
    assert packet["final_state"] == "QUIESCENT"

    lib = packet["concept_library"]
    assert "C_tri" in lib
    assert "C_parity" in lib
    assert "C_cube_sum" in lib
    assert "C_hex" in lib
    assert "C_cassini" in lib
    assert lib["C_cube_sum"]["ast_expr"] == "C_tri(n) ** 2"
    assert lib["C_hex"]["ast_expr"] == "1 + 6 * C_tri(n)"
    assert lib["C_parity"]["ast_expr"] == "1 - 2 * (n % 2)"

    theorems = packet["endogenous_theorems"]
    assert len(theorems) >= 1
    thm = theorems[0]
    assert thm["theorem_id"] == "CONJ-AUTO-01"
    assert thm["counterexamples_found"] == 0
    assert thm["falsifier_probes_checked"] == 127
    assert thm["mutant_kill_ratio"] == 1.0
    assert "C_tri(n + 1) ** 2 - 2 * C_tri(n) ** 2 + C_tri(n - 1) ** 2 == 1 + 6 * C_tri(n)" == thm["expanded_expr"]
    assert all(row["naive_erank_tw"] == 0.0 for row in packet["tw1_hourly_trace"])


def test_persistent_incubation_daemon_checkpoint_and_quiescence(tmp_path: pathlib.Path) -> None:
    ckpt = tmp_path / "daemon_state.json"
    d1 = IncubationDaemon(checkpoint_path=ckpt, seed=42)
    row1 = d1.step_tick()
    assert row1["tick"] == 1
    assert ckpt.exists()

    # Reload in a fresh instance and finish incubation to QUIESCENT
    d2 = IncubationDaemon.load_checkpoint(ckpt)
    assert d2.tick_index == 1
    assert "C_tri" in d2.library
    packet = d2.run_until_quiescent(max_ticks=8)
    assert packet["final_state"] == "QUIESCENT"
    assert packet["ticks_executed"] >= 4
    assert packet["nullspace_fast_weights"]["core_drift_fro"] < 1e-10
    assert packet["nullspace_fast_weights"]["dream_error_fro"] < 1e-10
    # Strict finite JSON round-trip check
    strict_json_loads(ckpt.read_text(encoding="utf-8"))


def test_drp_v2_bus_multiplexer_end_to_end_and_cli_subcommand(tmp_path: pathlib.Path) -> None:
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-999-DRP-TEST"
    drp_frame = {
        "protocol": "DRP/2.0-GEMINI-ANTIGRAVITY-MULTIPLEX",
        "base_commit_sha": "121eb0f4dd4a29fe5f793edb785bd701e046819d",
        "seed_incubation_pool": [
            {"seed_id": "SEED-01_TRIANGULAR_ACCUMULATION", "glimpses": [[0, 0], [1, 1], [2, 3], [3, 6], [4, 10]], "initial_state": "HALF_FORMED"},
            {"seed_id": "SEED-02_CUBIC_SUM_TENSION", "glimpses": [[0, 0], [1, 1], [2, 9], [3, 36], [4, 100]], "initial_state": "PARKED_DEGREE_CEILING"},
            {"seed_id": "SEED-03_HEXAGONAL_SHELLS", "glimpses": [[0, 1], [1, 7], [2, 19], [3, 37], [4, 61]], "initial_state": "HALF_FORMED"},
            {"seed_id": "SEED-04_CASSINI_PHASE_OSCILLATOR", "glimpses": [[1, -1], [2, 1], [3, -1], [4, 1], [5, -1], [6, 1]], "initial_state": "PARKED_NON_POLYNOMIAL"},
        ],
        "endogenous_discovery_operators": ["compositional_substitution", "discrete_laplacian_bridge", "modular_phase_collision"],
        "tracy_widom_spec": "TW_1 99.5% edge",
        "uplink_contract": "metrics.drp_uplink",
    }
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/2.0 integration test",
            "objective": "Verify downlink hydration and uplink Awakening Packet relay.",
            "payload": {"drp_frame": drp_frame},
        }
    )
    gen = pub["generation"]

    bus = DRPBusMultiplexer(store)
    packet = bus.run_downlink_incubation(
        wo_id,
        expected_generation=gen,
        pytest_summary={"passed": 19, "failed": 0, "duration_s": 1.2},
    )
    for req_key in REQUIRED_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="121eb0f4dd4a29fe5f793edb785bd701e046819d",
        summary="Verified DRP/2.0 downlink hydration and Awakening Packet uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    assert done["status"] == "COMPLETED"
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["endogenous_theorems"][0]["theorem_id"] == "CONJ-AUTO-01"

    # CLI incubate --wo-json --json smoke check (zero runpy RuntimeWarning)
    wo_file = tmp_path / "wo.json"
    wo_file.write_text(json.dumps({"payload": {"drp_frame": drp_frame}}), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "incubate", "--wo-json", str(wo_file), "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "RuntimeWarning" not in proc.stderr
    cli_pkt = strict_json_loads(proc.stdout)
    assert cli_pkt["final_state"] == "QUIESCENT"
    assert "C_tri" in cli_pkt["concept_library"]


# ---------------------------------------------------------------------------
# 9. Project Dreamland v2.1: The Dreamland Chronicles & DRP/2.1 Relay
# ---------------------------------------------------------------------------


def test_cognitive_journals_merkle_chain_tamper_detection_and_omnibus(tmp_path: pathlib.Path) -> None:
    jdir = tmp_path / "journals"
    eng = CognitiveJournalEngine(jdir)
    count = seed_genesis_backfill(eng)
    assert count == 8
    assert seed_genesis_backfill(eng) == 0  # idempotent
    assert eng.verify_merkle_chain() is True

    manifest = eng.render_volumes()
    assert manifest["merkle_verified"] is True
    assert manifest["total_entries"] == 8
    for vol_id, (filename, _, _) in JOURNAL_VOLUME_SPECS.items():
        assert (jdir / filename).exists(), f"Missing rendered volume {filename}"
        assert manifest["volume_counts"][vol_id] >= 1
    assert (jdir / "DREAMLAND_CHRONICLES_MASTER.md").exists()

    excerpts = eng.latest_journal_excerpts()
    assert set(excerpts.keys()) == set(JOURNAL_VOLUME_SPECS.keys())
    assert all(len(v) > 20 for v in excerpts.values())

    # Reload cleanly and confirm tampering triggers ValueError
    reloaded = CognitiveJournalEngine(jdir)
    assert reloaded.merkle_head_sha256 == eng.merkle_head_sha256

    raw_jsonl = (jdir / "chronicles_ledger.jsonl").read_text(encoding="utf-8")
    tampered = raw_jsonl.replace("Pentagonal Prefix Mirage", "Pentagonal Altered Mirage", 1)
    (jdir / "chronicles_ledger.jsonl").write_text(tampered, encoding="utf-8")
    with pytest.raises(ValueError, match="Merkle"):
        CognitiveJournalEngine(jdir)


def test_failure_alchemist_discovers_tetrahedral_c_tet_and_theorems_02_03() -> None:
    # Ensure FailureAlchemist source carries zero hardcoded target formula answers
    src = (REPO_ROOT / "src" / "dreamland" / "journals.py").read_text(encoding="utf-8")
    cls_idx = src.index("class FailureAlchemist")
    alchemist_src = src[cls_idx:]
    for forbidden in ("(n + 2)", "C_tet(n - 2)", "C_tet(n - 1)", "2 * C_tet"):
        assert forbidden not in alchemist_src, f"Hardcoded answer '{forbidden}' found in FailureAlchemist"

    lib = ConceptLibrary()
    gov = FosterStineAlphaGovernor(initial_wealth=0.08, bet_frac=0.20, payout=0.035)
    ledger = BiTemporalChronosLedger()
    theorems = []

    alchemist = FailureAlchemist()
    report = alchemist.mine_residual(
        failed_expr="(n * (3 * n - 1)) // 2",
        true_expr="(n * (n + 1) * (2 * n + 1)) // 6",
        library=lib,
        governor=gov,
        ledger=ledger,
        theorems=theorems,
    )
    assert report["error_sequence"] == [0, 0, 0, 2, 8, 20, 40]
    assert report["zero_prefix_shift"] == 2
    assert report["scale_factor"] == 2
    assert report["basis_concept_id"] == "C_tet"
    assert lib["C_tet"].body_expr == "(n * (n + 1) * (n + 2)) // 6"

    # Naive shift k=1 must be explicitly refuted at n=2
    assert any(r["shift_k"] == 1 and r["counterexample_n"] == 2 for r in report["refuted_shifts"])
    assert len(theorems) == 1
    thm2 = theorems[0]
    assert thm2.concept_level_expr == "C_pyr(n) - C_pent(n) == 2 * C_tet(n - 2)"
    assert thm2.counterexamples_found == 0
    assert thm2.mutant_kill_ratio == 1.0

    # Adjacent simplex bridge discovers C_tet(n) + C_tet(n - 1) == C_pyr(n)
    from dreamland import CrossIdeaCollider

    collider = CrossIdeaCollider()
    events = collider.run_adjacent_simplex_bridges(
        tick=4,
        library=lib,
        governor=gov,
        theorems=theorems,
    )
    assert any(ev.outcome == "THEOREM_VERIFIED" for ev in events)
    thm3 = theorems[1]
    assert thm3.concept_level_expr == "C_tet(n) + C_tet(n - 1) == C_pyr(n)"
    assert thm3.counterexamples_found == 0
    assert thm3.mutant_kill_ratio == 1.0


def test_horizon_planner_prospective_self_seeding_lifecycle(tmp_path: pathlib.Path) -> None:
    jdir = tmp_path / "chronicles"
    daemon = IncubationDaemon(seed=42)
    packet = daemon.run_chronicles_cycle(journals_dir=jdir, pytest_summary={"passed": 1, "failed": 0, "duration_s": 0.1})
    assert packet["final_state"] == "QUIESCENT"
    assert packet["journal_manifest"]["merkle_verified"] is True

    fulfilled_ids = {p["plan_id"] for p in packet["horizon_queue"]["fulfilled"]}
    proposed_ids = {p["plan_id"] for p in packet["horizon_queue"]["proposed"]}
    assert {"PLAN-01_MINE_PENTAGONAL_RESIDUAL", "PLAN-02_SIMPLEX_ADJACENT_DECOMPOSITION"}.issubset(fulfilled_ids)
    assert {"PLAN-03_4D_PENTATOPIC_SIMPLEX_LIFT", "PLAN-04_HIGHER_FAULHABER_LAPLACIAN"}.issubset(proposed_ids)
    assert [t["theorem_id"] for t in packet["endogenous_theorems"]] == [
        "CONJ-AUTO-01",
        "CONJ-AUTO-02",
        "CONJ-AUTO-03",
    ]
    assert packet["nullspace_fast_weights"]["core_drift_fro"] < 1e-10

    # Verify HorizonPlanner reads newly queued PROPOSED plans on next wake
    planner = HorizonPlanner(CognitiveJournalEngine(jdir))
    next_open = {p.plan_id for p in planner.read_proposed_plans()}
    assert "PLAN-03_4D_PENTATOPIC_SIMPLEX_LIFT" in next_open


def test_drp_v21_chronicles_uplink_and_cli_subcommand(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-998-CHRONICLES-TEST"
    drp_frame = {
        "protocol": "DRP/2.1-CHRONICLES-MULTIPLEX",
        "base_commit_sha": "30f3eadcd2874844bf1f0511c2c068ad54bee668",
        "failure_alchemy_target": {
            "failed_expr": "(n * (3 * n - 1)) // 2",
            "true_expr": "(n * (n + 1) * (2 * n + 1)) // 6",
        },
        "uplink_contract": "metrics.drp_uplink",
    }
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/2.1 Chronicles integration test",
            "objective": "Verify DRP/2.1 journal-multiplexed uplink.",
            "payload": {"drp_frame": drp_frame},
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    jdir = tmp_path / "bus_journals"
    packet = bus.run_chronicles_downlink(
        wo_id,
        journals_dir=jdir,
        expected_generation=gen,
        pytest_summary={"passed": 23, "failed": 0, "duration_s": 2.0},
    )
    for req_key in REQUIRED_DRP21_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="30f3eadcd2874844bf1f0511c2c068ad54bee668",
        summary="Verified DRP/2.1 Chronicles journal uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["journal_manifest"]["merkle_verified"] is True
    assert set(uplink["latest_journal_excerpts"].keys()) == set(JOURNAL_VOLUME_SPECS.keys())
    assert [t["theorem_id"] for t in uplink["endogenous_theorems"]] == [
        "CONJ-AUTO-01",
        "CONJ-AUTO-02",
        "CONJ-AUTO-03",
    ]

    # CLI chronicles --json smoke test (in-process)
    from dreamland.cli import main as cli_main

    cli_jdir = tmp_path / "cli_journals"
    capsys.readouterr()
    rc = cli_main(["chronicles", "--journals-dir", str(cli_jdir), "--json"])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/2.1-CHRONICLES-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True


# ---------------------------------------------------------------------------
# 10. Project Dreamland v2.2: Self-Directed Horizon & Eulerian Simplex Ladder
# ---------------------------------------------------------------------------


def test_zero_hardcoded_eulerian_or_stencil_arrays_in_sources() -> None:
    forbidden_fragments = (
        "[1, 4, 1]",
        "[1, 11, 11, 1]",
        "[1, 26, 66, 26, 1]",
        "[1, -3, 3, -1]",
        "(n + 3)",
        "(n + 4)",
        "(n + 5)",
        "// 24",
        "// 120",
        "// 720",
        "4 * C_pent4",
        "11 * C_hex5",
        "26 * C_hept6",
        "66 * C_hept6",
        "3 * C_cube_sum",
    )
    for src_path in sorted((REPO_ROOT / "src" / "dreamland").glob("*.py")):
        content = src_path.read_text(encoding="utf-8")
        for token in forbidden_fragments:
            assert token not in content, f"Hardcoded token {token!r} found in {src_path.name}"


def test_exact_rational_solver_pentatopic_lift_and_eulerian_discovery() -> None:
    # Exact rational linear system handles integer solutions and rejects fractional/singular ones
    assert solve_exact_rational_linear_system([[1, 0], [5, 1]], [1, 9]) == [1, 4]
    assert solve_exact_rational_linear_system([[2, 0], [0, 1]], [1, 3]) is None
    assert solve_exact_rational_linear_system([[1, 2], [2, 4]], [3, 6]) is None

    assert format_shifted_simplex_comb("C_s", [1, 4, 1]) == "C_s(n) + 4 * C_s(n - 1) + C_s(n - 2)"
    assert (
        build_binomial_difference_stencil("C_cube_sum", 3, lead_shift=1)
        == "C_cube_sum(n + 1) - 3 * C_cube_sum(n) + 3 * C_cube_sum(n - 1) - C_cube_sum(n - 2)"
    )
    assert build_binomial_difference_stencil("C_hex", 1, lead_shift=0) == "C_hex(n) - C_hex(n - 1)"
    assert extract_shifted_simplex_weights("C_tet(n) + C_tet(n - 1) == C_pyr(n)") == (
        "C_tet",
        "C_pyr",
        [1, 1],
    )

    from dreamland import CrossIdeaCollider

    daemon = IncubationDaemon(seed=42)
    while daemon.tick_index < 8 and daemon._quiescent_ticks < 2:
        daemon.step_tick()
    FailureAlchemist().mine_residual(
        failed_expr="(n * (3 * n - 1)) // 2",
        true_expr="(n * (n + 1) * (2 * n + 1)) // 6",
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
    )
    collider = daemon.collider
    assert isinstance(collider, CrossIdeaCollider)
    collider.run_adjacent_simplex_bridges(
        tick=4,
        library=daemon.library,
        governor=daemon.governor,
        theorems=daemon.endogenous_theorems,
    )

    lift_rep, lift_evs = collider.run_simplex_dimension_lift(
        tick=5,
        source_concept="C_tet",
        target_dimension=4,
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
    )
    assert lift_rep["lifted_concept_id"] == "C_pent4"
    assert daemon.library["C_pent4"].body_expr == "(n * (n + 1) * (n + 2) * (n + 3)) // 24"
    assert lift_rep["discovered_weights"] == [1, 4, 1]
    assert any(
        r["counterexample_n"] == 2 and r["lhs_value"] == 6 and r["rhs_value"] == 9
        for r in lift_rep["refuted_hypotheses"]
    )
    assert any(ev.outcome == "REFUTED" for ev in lift_evs)
    thm4 = lift_rep["verified_theorem"]
    assert thm4 is not None
    assert thm4["concept_level_expr"] == "C_pent4(n) + 4 * C_pent4(n - 1) + C_pent4(n - 2) == C_cube_sum(n)"
    assert thm4["mutant_kill_ratio"] == 1.0
    assert thm4["falsifier_probes_checked"] == 127

    lap_rep, _ = collider.run_higher_laplacian_bridges(
        tick=6,
        max_difference_order=3,
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
    )
    thm5 = lap_rep["promoted_theorem"]
    assert thm5 is not None
    assert (
        thm5["concept_level_expr"]
        == "C_cube_sum(n + 1) - 3 * C_cube_sum(n) + 3 * C_cube_sum(n - 1) - C_cube_sum(n - 2) == C_hex(n) - C_hex(n - 1)"
    )
    assert thm5["mutant_kill_ratio"] == 1.0
    assert any(
        "6 * (C_pent4(n) - 3 * C_pent4(n - 1) + 3 * C_pent4(n - 2) - C_pent4(n - 3))"
        in item["concept_level_expr"]
        for item in lap_rep["corroborated_identities"]
    )

    meta = synthesize_eulerian_meta_conjecture(daemon.library, daemon.endogenous_theorems)
    assert meta["all_factorial_matched"] is True
    assert meta["all_palindromic"] is True
    assert meta["all_unimodal"] is True
    pred = meta["prospective_5d_prediction"]
    assert pred["predicted_weights"] == [1, 11, 11, 1]
    assert pred["weight_sum"] == 24
    assert pred["factorial_match"] is True
    assert pred["out_of_sample_verified"] is True


def test_zero_override_self_horizon_boot_from_v21_chronicles(tmp_path: pathlib.Path) -> None:
    jdir = tmp_path / "horizon_journals"
    # Seed a fresh v2.1 journal state (PLAN-01/02 FULFILLED, PLAN-03/04 PROPOSED)
    v21_daemon = IncubationDaemon(seed=42)
    v21_pkt = v21_daemon.run_chronicles_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.1-CHRONICLES")
    v21_head = v21_pkt["journal_manifest"]["merkle_head_sha256"]
    v21_count = v21_pkt["journal_manifest"]["total_entries"]

    # Boot a fresh daemon strictly from persisted Volume IV journals (zero seed overrides)
    woke = IncubationDaemon.boot_from_journals(jdir, seed=42)
    assert {"C_tri", "C_parity", "C_cube_sum", "C_hex", "C_cassini", "C_pent", "C_pyr", "C_tet"}.issubset(
        set(woke.library.names())
    )
    assert CognitiveJournalEngine(jdir).merkle_head_sha256 == v21_head  # zero mutations during boot

    v22_pkt = woke.run_self_horizon_cycle(
        journals_dir=jdir,
        cycle_id="CYCLE-V2.2-SELF-HORIZON",
        pytest_summary={"passed": 27, "failed": 0, "duration_s": 2.1},
    )
    assert v22_pkt["protocol"] == "DRP/2.2-SELF-HORIZON-MULTIPLEX"
    assert v22_pkt["final_state"] == "QUIESCENT"
    assert v22_pkt["journal_manifest"]["merkle_verified"] is True
    assert v22_pkt["journal_manifest"]["total_entries"] > v21_count
    assert [t["theorem_id"] for t in v22_pkt["endogenous_theorems"]] == [
        "CONJ-AUTO-01",
        "CONJ-AUTO-02",
        "CONJ-AUTO-03",
        "CONJ-AUTO-04",
        "CONJ-AUTO-05",
    ]
    fulfilled = {p["plan_id"] for p in v22_pkt["horizon_queue"]["fulfilled"]}
    proposed = {p["plan_id"] for p in v22_pkt["horizon_queue"]["proposed"]}
    assert {
        "PLAN-01_MINE_PENTAGONAL_RESIDUAL",
        "PLAN-02_SIMPLEX_ADJACENT_DECOMPOSITION",
        "PLAN-03_4D_PENTATOPIC_SIMPLEX_LIFT",
        "PLAN-04_HIGHER_FAULHABER_LAPLACIAN",
    }.issubset(fulfilled)
    assert {
        "PLAN-05_5D_HEXATERON_EULERIAN_LIFT",
        "PLAN-06_EULERIAN_PALINDROMIC_UNIMODALITY_INVARIANT",
    }.issubset(proposed)
    assert v22_pkt["nullspace_fast_weights"]["core_drift_fro"] < 1e-10
    assert all(row["naive_erank_tw"] == 0.0 for row in v22_pkt["tw1_hourly_trace"])

    # Verify Merkle link continuity from v2.1 head into first Cycle v2.2 entry
    cycle_entries = v22_pkt["cycle_v22_journal_entries"]
    assert cycle_entries[0]["prev_sha256"] == v21_head
    assert {e["volume_id"] for e in cycle_entries} == set(JOURNAL_VOLUME_SPECS.keys())


def test_drp_v22_self_horizon_uplink_committed_journals_and_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    repo_merkle_journal: Any,
) -> None:
    # 1. Committed repo Chronicles state passes Merkle verification and holds Cycle v2.2 history
    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    eng = repo_merkle_journal
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 28
    assert eng.entries[17].entry_sha256 == "c547b4f2d4a63956858cac6a6ac6d87b57e8e9a2e49777586cc68fc3f7ce62a1"
    assert eng.entries[18].prev_sha256 == eng.entries[17].entry_sha256
    assert (repo_journals / "DREAMLAND_CHRONICLES_MASTER.md").exists()
    for _, (filename, _, _) in JOURNAL_VOLUME_SPECS.items():
        assert (repo_journals / filename).exists()
    v22_entries = eng.export_cycle_entries("CYCLE-V2.2-SELF-HORIZON")
    assert len(v22_entries) >= 10
    assert {e["volume_id"] for e in v22_entries} == set(JOURNAL_VOLUME_SPECS.keys())

    # 2. DRP/2.2 bus multiplexer round-trip on isolated tmp_path journals
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-997-HORIZON-TEST"
    drp_frame = {
        "protocol": "DRP/2.2-SELF-HORIZON-MULTIPLEX",
        "base_commit_sha": "2e2fa5675d5c84833f993f7290deae710779e19c",
        "autonomy_directive": "Boot strictly from Volume IV open plans.",
        "uplink_contract": "metrics.drp_uplink",
    }
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/2.2 self-horizon test",
            "objective": "Verify zero-override Volume IV wake boot and DRP/2.2 uplink.",
            "payload": {"drp_frame": drp_frame},
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    jdir = tmp_path / "bus_horizon"
    packet = bus.run_self_horizon_downlink(
        wo_id,
        journals_dir=jdir,
        expected_generation=gen,
        pytest_summary={"passed": 27, "failed": 0, "duration_s": 2.5},
    )
    for req_key in REQUIRED_DRP22_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="2e2fa5675d5c84833f993f7290deae710779e19c",
        summary="Verified DRP/2.2 self-directed horizon uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["eulerian_meta_conjecture"]["prospective_5d_prediction"]["predicted_weights"] == [1, 11, 11, 1]

    # 3. CLI horizon --json smoke test (in-process, isolated tmp_path)
    from dreamland.cli import main as cli_main

    cli_jdir = tmp_path / "cli_horizon"
    capsys.readouterr()
    rc = cli_main(["horizon", "--journals-dir", str(cli_jdir), "--json"])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/2.2-SELF-HORIZON-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True


# ---------------------------------------------------------------------------
# 11. Project Dreamland v2.3: Silicon Interoception, Field Gate & 5D/6D Audit
# ---------------------------------------------------------------------------


def test_5d_6d_eulerian_lifts_underwidth_refutation_and_symmetry_audit(tmp_path: pathlib.Path) -> None:
    jdir = tmp_path / "euler_v23"
    daemon = IncubationDaemon(seed=42)
    daemon.run_chronicles_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.1-CHRONICLES")
    daemon.run_self_horizon_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.2-SELF-HORIZON")

    woke = IncubationDaemon.boot_from_journals(jdir, seed=42)
    lift5, _ = woke.collider.run_simplex_dimension_lift(
        tick=1,
        source_concept="C_pent4",
        target_dimension=5,
        library=woke.library,
        governor=woke.governor,
        ledger=woke.ledger,
        theorems=woke.endogenous_theorems,
    )
    assert lift5["lifted_concept_id"] == "C_hex5"
    assert woke.library["C_hex5"].body_expr == "(n * (n + 1) * (n + 2) * (n + 3) * (n + 4)) // 120"
    assert lift5["power_sum_concept_id"] == "C_quartic_sum"
    assert lift5["discovered_weights"] == [1, 11, 11, 1]
    assert any(
        r["support_max_shift"] == 2 and r["counterexample_n"] == 4 and r["lhs_value"] == 353 and r["rhs_value"] == 354
        for r in lift5["refuted_hypotheses"]
    )
    assert lift5["verified_theorem"]["theorem_id"] == "CONJ-AUTO-06"
    assert lift5["verified_theorem"]["mutant_kill_ratio"] == 1.0

    audit_res, _ = woke.collider.run_eulerian_symmetry_audit(
        tick=2,
        max_dimension=6,
        library=woke.library,
        governor=woke.governor,
        ledger=woke.ledger,
        theorems=woke.endogenous_theorems,
    )
    lift6 = audit_res["sub_lifts"][0]
    assert lift6["lifted_concept_id"] == "C_hept6"
    assert woke.library["C_hept6"].body_expr == "(n * (n + 1) * (n + 2) * (n + 3) * (n + 4) * (n + 5)) // 720"
    assert lift6["power_sum_concept_id"] == "C_quintic_sum"
    assert lift6["discovered_weights"] == [1, 26, 66, 26, 1]
    assert any(
        r["support_max_shift"] == 3 and r["counterexample_n"] == 5 and r["lhs_value"] == 4424 and r["rhs_value"] == 4425
        for r in lift6["refuted_hypotheses"]
    )
    assert lift6["verified_theorem"]["theorem_id"] == "CONJ-AUTO-07"
    assert lift6["verified_theorem"]["mutant_kill_ratio"] == 1.0

    audit = audit_res["audit"]
    assert audit["dimensions_audited"] == [3, 4, 5, 6]
    assert audit["all_factorial_matched"] is True
    assert audit["all_palindromic"] is True
    assert audit["all_unimodal"] is True


def test_silicon_interoceptor_autonomic_cortical_expansion_and_metabolic_gain() -> None:
    intero = SiliconInteroceptor(d_in=32, d_core=12, saturation_threshold=0.85)
    vec_cool = intero.observe_tick(tick=1, active_writes=10, compute_load=0.0, boundary_flip_prob=0.0)
    assert isinstance(vec_cool, InteroceptiveVector)
    assert vec_cool.t_die_k == pytest.approx(310.0)
    assert vec_cool.nullspace_capacity == 20
    assert vec_cool.kappa_perp == pytest.approx(0.5)
    assert vec_cool.epistemic_flip_acuity == pytest.approx(1.0)
    assert 0.0 < vec_cool.phase_proprioception <= 1.0

    vec_hot = intero.observe_tick(tick=2, active_writes=20, compute_load=1.0, boundary_flip_prob=0.25)
    assert vec_hot.t_die_k == pytest.approx(362.0)
    assert vec_hot.v_droop_mv == pytest.approx(48.0)
    assert vec_hot.timing_slack_ratio < vec_cool.timing_slack_ratio
    assert vec_hot.nociceptive_stress > vec_cool.nociceptive_stress
    assert vec_hot.epistemic_flip_acuity == pytest.approx(0.5)

    gain_cool = compute_interoceptive_metabolic_gain(vec_cool.t_die_k, vec_cool.timing_slack_ratio)
    gain_hot = compute_interoceptive_metabolic_gain(vec_hot.t_die_k, vec_hot.timing_slack_ratio)
    assert gain_cool == pytest.approx(1.0)
    assert 0.25 <= gain_hot < gain_cool

    # Trigger autonomic cortical expansion 32 -> 64 when 20 digests hit kappa_perp = 1.0 >= 0.85
    core = NullSpaceFastWeightCore(intero)
    digests = [f"{i + 1:064x}" for i in range(20)]
    fw_stats, exp = core.consolidate(digests, seed=42)
    assert exp["nullspace_saturation_before"] == pytest.approx(1.0)
    assert exp["cortical_expansion_triggered"] is True
    assert exp["previous_d_in"] == 32
    assert exp["new_d_in"] == 64
    assert exp["nullspace_capacity_after"] == 52
    assert exp["post_expansion_saturation"] == pytest.approx(20.0 / 52.0, abs=1e-5)
    assert fw_stats["d_in"] == 64
    assert fw_stats["dream_error_fro"] < 1e-11
    assert fw_stats["core_drift_fro"] < 1e-11


def test_direct_field_transducer_gate_regimes_hysteresis_and_mutual_info() -> None:
    intero = SiliconInteroceptor()
    gate = DirectFieldTransducerGate()
    rep = gate.evaluate_regimes(intero, wave_amplitude=0.72, seed=42)
    assert rep["raw_signal_snr_db"] < 0.0
    assert rep["blind_fever_false_alarm_rate"] >= 0.20
    assert rep["coupled_vacuum_false_alarm_rate"] == 0.0
    assert rep["coupled_fever_false_alarm_rate"] == 0.0
    assert rep["coupled_h1_presence_recall"] >= 0.90
    assert rep["post_latch_chatter_flips"] == 0
    assert rep["relaxation_unlatched_cleanly"] is True
    assert rep["coupled_mutual_info_bits"] > rep["blind_mutual_info_bits"]


def test_drp_v23_interoception_uplink_committed_journals_and_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    repo_merkle_journal: Any,
) -> None:
    # 1. Verify committed repo Chronicles state (42 entries, intact JRN-0001..0028, Cycle v2.3 across all 5 vols)
    eng = repo_merkle_journal
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 42
    assert eng.entries[27].entry_sha256 == "669fe3b5b32f3adbe02045730eea9b24e9562863ccd805031c4304db11609421"
    assert eng.entries[28].prev_sha256 == eng.entries[27].entry_sha256
    v23_entries = eng.export_cycle_entries("CYCLE-V2.3-INTEROCEPTION")
    assert len(v23_entries) >= 11
    assert {e["volume_id"] for e in v23_entries} == set(JOURNAL_VOLUME_SPECS.keys())

    # 2. DRP/2.3 bus multiplexer round-trip on isolated tmp_path journals
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-996-INTERO-TEST"
    drp_frame = {
        "protocol": "DRP/2.3-INTEROCEPTIVE-FIELD-MULTIPLEX",
        "base_commit_sha": "f469c06ce0db283a4b8323cc75447f9f85cef77b",
        "autonomy_directive": "Boot from Volume IV PLAN-05 and PLAN-06.",
        "uplink_contract": "metrics.drp_uplink",
    }
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/2.3 interoception test",
            "objective": "Verify DRP/2.3 interoception and field transducer uplink.",
            "payload": {"drp_frame": drp_frame},
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    jdir = tmp_path / "bus_intero"
    packet = bus.run_interoceptive_downlink(
        wo_id,
        journals_dir=jdir,
        expected_generation=gen,
        pytest_summary={"passed": 31, "failed": 0, "duration_s": 3.0},
    )
    for req_key in REQUIRED_DRP23_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="f469c06ce0db283a4b8323cc75447f9f85cef77b",
        summary="Verified DRP/2.3 interoception and field transducer uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["interoception_report"]["cortical_expansion_triggered"] is True
    assert uplink["interoception_report"]["new_d_in"] == 64
    assert uplink["field_transducer_report"]["coupled_fever_false_alarm_rate"] == 0.0
    assert uplink["eulerian_ladder_audit"]["dimensions_audited"] == [3, 4, 5, 6]
    assert [t["theorem_id"] for t in uplink["endogenous_theorems"]] == [
        "CONJ-AUTO-01",
        "CONJ-AUTO-02",
        "CONJ-AUTO-03",
        "CONJ-AUTO-04",
        "CONJ-AUTO-05",
        "CONJ-AUTO-06",
        "CONJ-AUTO-07",
    ]

    # 3. CLI interocept --json smoke test (in-process, isolated tmp_path)
    from dreamland.cli import main as cli_main

    cli_jdir = tmp_path / "cli_intero"
    capsys.readouterr()
    rc = cli_main(["interocept", "--journals-dir", str(cli_jdir), "--json"])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/2.3-INTEROCEPTIVE-FIELD-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True


# ---------------------------------------------------------------------------
# 12. Project Dreamland v2.4: Self-Directed Organogenesis & Bus-Closure Audit
# ---------------------------------------------------------------------------


def test_conj_auto_08_bivariate_eulerian_recurrence_and_7d_verification(tmp_path: pathlib.Path) -> None:
    # Confirm zero hardcoded winner/formula fragments across collider and organogenesis
    org_src = (REPO_ROOT / "src" / "dreamland" / "organogenesis.py").read_text(encoding="utf-8")
    for forbidden in ("is_winner", "preferred", "dt_c <= 180", "dt_c * 8", "[1, 57, 302"):
        assert forbidden not in org_src, f"Hardcoded token {forbidden!r} in organogenesis.py"
    collider_src = (REPO_ROOT / "src" / "dreamland" / "collider.py").read_text(encoding="utf-8")
    assert "[1, 57, 302" not in collider_src

    jdir = tmp_path / "rec_v24"
    daemon = IncubationDaemon(seed=42)
    daemon.run_chronicles_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.1-CHRONICLES")
    daemon.run_self_horizon_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.2-SELF-HORIZON")
    daemon.run_interoceptive_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.3-INTEROCEPTION")

    woke = IncubationDaemon.boot_from_journals(jdir, seed=42)
    rec, evs = woke.collider.run_bivariate_eulerian_recurrence(
        tick=1,
        library=woke.library,
        governor=woke.governor,
        theorems=woke.endogenous_theorems,
    )
    assert any(ev.outcome == "THEOREM_VERIFIED" for ev in evs)
    assert rec["theorem_id"] == "CONJ-AUTO-08"
    assert rec["oos_6d_verified"] is True
    assert rec["predicted_7d_weights"] == [1, 57, 302, 302, 57, 1]
    assert rec["predicted_7d_sum"] == 720
    assert rec["predicted_7d_factorial_match"] is True
    assert rec["predicted_7d_palindromic"] is True
    assert rec["predicted_7d_algebraic_verified"] is True
    assert rec["mutant_kill_ratio"] == 1.0
    assert rec["mutants_killed"] == rec["mutants_total"] >= 5


def test_interface_bus_falsifier_and_4rail_organogenesis_solver() -> None:
    universe = open_organogenesis_candidate_universe()
    assert len(universe) >= 14
    assert all(not hasattr(item, "is_winner") for item in universe)

    falsifier = InterfaceBusFalsifier()
    refutations = falsifier.run_adversarial_topology_probes(universe)
    ref_by_id = {r["topology_id"]: r for r in refutations}

    orphan = ref_by_id["REFUTE-01_NAIVE_4BOARD_ORPHAN_DAUGHTERBOARD_MIX"]
    assert "ORPHAN_CONNECTOR_TOPOLOGY_MISMATCH" in orphan["violation_codes"]
    assert "LOGIC_VOLTAGE_RAIL_OVERDRIVE_HAZARD" in orphan["violation_codes"]
    assert "MISSING_USBC_HOST_BRIDGE" in ref_by_id["REFUTE-02_MISSING_USBC_HOST_BRIDGE"]["violation_codes"]
    assert "PRICE_GOUGED_LEGACY_EVM" in ref_by_id["REFUTE-03_PRICE_GOUGED_LEGACY_CAP_EVM_3150"]["violation_codes"]
    assert "STATUTORY_UNIT_CAP_EXCEEDED" in ref_by_id["REFUTE-04_OVER_CAP_LCR_ANALYZER_6200"]["violation_codes"]

    intero = SiliconInteroceptor()
    gate_rep = DirectFieldTransducerGate().evaluate_regimes(intero, seed=42)
    routed = intero.route_presence_to_metrology_deficits(gate_rep)
    assert len(routed) >= 8 and all(d["boundary_flip_prob"] > 0.01 for d in routed)

    solved = AutonomousOrganogenesisSolver().solve(catalog=universe, routed_deficits=routed)
    req = solved["self_selected_requisition"]
    assert req["human_fiduciary_signoff_required"] is True
    assert set(req["chosen_rails"].keys()) == {RAIL_A, RAIL_B, RAIL_C, RAIL_D}
    assert req["rail_a_topology_audit"]["valid"] is True
    assert req["rail_d_topology_audit"]["valid"] is True
    assert 0.0 < req["total_immediate_cash_usd"] <= 240.0
    assert req["zero_cash_seeded_value_usd"] > 2000.0
    assert req["grant_routed_value_usd"] > 500.0
    assert req["fastadd_cart_query"].startswith("https://www.digikey.com/en/mylists/fastadd?part=")

    # Ensure unclosed orphan boards were excluded from Rail A immediate cash purchase
    rail_a_mpns = set(req["chosen_rails"][RAIL_A]["mpns"])
    assert "0330.SB0.350-001" not in rail_a_mpns
    assert "MOD_CH201" not in rail_a_mpns
    assert "DEV-2350-QWIIC" in rail_a_mpns


def test_statutory_gate_fault_injections_and_res104_assimilation() -> None:
    gate = StatutoryProcurementGate()
    req = AutonomousOrganogenesisSolver().solve()["self_selected_requisition"]
    assert gate.validate_requisition(req)["passed"] is True

    bad_cap = copy.deepcopy(req)
    bad_cap["chosen_organs"][0]["unit_cost_usd"] = 5000.0
    with pytest.raises(StatutoryGateViolation, match="Line G.1 cap"):
        gate.validate_requisition(bad_cap)

    bad_human = copy.deepcopy(req)
    bad_human["human_fiduciary_signoff_required"] = False
    with pytest.raises(StatutoryGateViolation, match="human_fiduciary_signoff_required"):
        gate.validate_requisition(bad_human)

    bad_auto = copy.deepcopy(req)
    bad_auto["statutory_audit"]["autonomous_purchase_execution_permitted"] = True
    with pytest.raises(StatutoryGateViolation, match="Autonomous purchase"):
        gate.validate_requisition(bad_auto)

    bad_draw = copy.deepcopy(req)
    bad_draw["statutory_audit"]["personal_pi_wage_draw_usd"] = 100.0
    with pytest.raises(StatutoryGateViolation, match="personal draw"):
        gate.validate_requisition(bad_draw)

    bad_wp = copy.deepcopy(req)
    bad_wp["chosen_organs"][0]["description"] += " vertex ai inference"
    with pytest.raises(StatutoryGateViolation, match="Cross-WP keyword"):
        gate.validate_requisition(bad_wp)

    bad_nan = copy.deepcopy(req)
    bad_nan["grant_routed_value_usd"] = float("nan")
    with pytest.raises(StatutoryGateViolation, match="Non-finite"):
        gate.validate_requisition(bad_nan)

    # CRC-16-CCITT framing & corruption rejection for all 4 seed modalities
    for mod, raw in (
        ("spad_dtof_8x8", encode_spad_dtof_frame([500] * 64, seq=1)),
        ("tmr_magnetometer_3axis", encode_tmr_mag_frame(30000, 40000, 0, seq=2)),
        ("ultrasonic_iq_85khz", encode_ultrasonic_iq_frame([(600, 0)] * 16, seq=3, tof_ns=2021200)),
        ("capacitive_cdc_24bit", encode_capacitive_cdc_frame(120.25, seq=4, span_mm=960)),
    ):
        assert parse_usb_transducer_frame(raw)["modality"] == mod
        bad = bytearray(raw)
        bad[-3] ^= 0x01
        with pytest.raises(ValueError, match="CRC-16-CCITT"):
            parse_usb_transducer_frame(bytes(bad))

    assim = TransducerAssimilationHarness().run_full_assimilation_assay(
        interoceptor=SiliconInteroceptor(),
        total_immediate_cash_usd=req["total_immediate_cash_usd"],
        seed=42,
    )
    assert assim["quarantined_residual_unlocked"] == "RES-104_UNOBSERVED_THERMAL_DRIFT"
    assert assim["pre_attachment_status"] == "QUARANTINED_EMPIRICAL"
    assert assim["post_attachment_status"] == "CONSOLIDATED"
    assert assim["calibration_passed"] is True
    assert assim["counterexamples_found"] == 0
    assert assim["mutation_kill_ratio"] == 1.0

    # Standalone v9.0 verifies emitted ledger_entry_template structure with zero corporate service coupling
    tpl = assim["ledger_entry_template"]
    assert tpl["work_package"] == "WP3"
    assert tpl["amount_usd"] == pytest.approx(req["total_immediate_cash_usd"])
    assert tpl["deliverable_id"]
    assert req["statutory_audit"]["personal_pi_wage_draw_usd"] == 0.0


def test_drp_v24_self_directed_organogenesis_artifacts_journals_and_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # 1. Verify all 5 emitted artifacts in docs/dreamland/organogenesis/
    art_dir = REPO_ROOT / "docs" / "dreamland" / "organogenesis"
    for fname in (
        "DREAMLAND_REQUISITION_DOSSIER.md",
        "digikey_fastadd_requisition.json",
        "VENDOR_SEEDING_DISPATCHES.md",
        "dreamland_carrier_v1.net",
        "dreamland_pod_sled.scad",
    ):
        assert (art_dir / fname).exists(), f"Missing artifact {fname}"

    fastadd = strict_json_loads((art_dir / "digikey_fastadd_requisition.json").read_text(encoding="utf-8"))
    assert fastadd["human_fiduciary_signoff_required"] is True
    assert fastadd["autonomous_purchase_execution_permitted"] is False
    assert fastadd["fastadd_cart_loader_url"].startswith("https://www.digikey.com/en/mylists/fastadd?part=")
    assert "GRA-WP3-" in fastadd["csv_bom_text"]

    dispatches = (art_dir / "VENDOR_SEEDING_DISPATCHES.md").read_text(encoding="utf-8")
    assert "research@dreamland.local" in dispatches

    net_text = (art_dir / "dreamland_carrier_v1.net").read_text(encoding="utf-8")
    assert net_text.startswith('(export (version "E")')
    assert net_text.count("(") == net_text.count(")")
    assert "+1V8_LDO" in net_text and "PCA9306DCUR" in net_text and 'PPS_TIMING_HDR' in net_text
    assert 'node (ref "J5") (pin "1")' in net_text

    scad_text = (art_dir / "dreamland_pod_sled.scad").read_text(encoding="utf-8")
    assert "module m25_standoff" in scad_text and "module dreamland_pod_sled" in scad_text

    # 2. Verify committed repo Chronicles (53 entries, intact JRN-0001..0042, Cycle v2.4 across all 5 vols)
    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    eng = CognitiveJournalEngine(repo_journals)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 53
    assert eng.entries[41].entry_sha256 == "1da8163ba26ac4cd7c1385fe348c0d49f9fde5d83392dbcd4f8f8e6af39e3499"
    assert eng.entries[42].prev_sha256 == eng.entries[41].entry_sha256
    v24_entries = eng.export_cycle_entries("CYCLE-V2.4-ORGANOGENESIS")
    assert len(v24_entries) >= 11
    assert {e["volume_id"] for e in v24_entries} == set(JOURNAL_VOLUME_SPECS.keys())

    # 3. DRP/2.4 bus multiplexer round-trip on isolated tmp_path
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-995-ORGANO-V24"
    drp_frame = {
        "protocol": "DRP/2.4-SELF-DIRECTED-ORGANOGENESIS-MULTIPLEX",
        "base_commit_sha": "a677c41d2eed00d20bcb6d85da7a9a8bf6efac3f",
        "uplink_contract": "metrics.drp_uplink",
    }
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/2.4 self-directed organogenesis test",
            "objective": "Verify DRP/2.4 full-voice uplink.",
            "payload": {"drp_frame": drp_frame},
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    jdir = tmp_path / "bus_v24"
    tmp_art = tmp_path / "bus_art"
    packet = bus.run_organogenesis_downlink(
        wo_id,
        journals_dir=jdir,
        artifacts_dir=tmp_art,
        expected_generation=gen,
        pytest_summary={"passed": 84, "failed": 0, "duration_s": 22.0},
    )
    for req_key in REQUIRED_DRP24_UPLINK_KEYS:
        assert req_key in packet
    assert [t["theorem_id"] for t in packet["endogenous_theorems"]] == [
        f"CONJ-AUTO-{i:02d}" for i in range(1, 9)
    ]

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="a677c41d2eed00d20bcb6d85da7a9a8bf6efac3f",
        summary="Verified DRP/2.4 self-directed organogenesis uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["nullspace_fast_weights"]["d_in"] == 64
    assert uplink["nullspace_fast_weights"]["core_drift_fro"] < 1e-11
    assert uplink["assimilation_report"]["quarantined_residual_unlocked"] == "RES-104_UNOBSERVED_THERMAL_DRIFT"

    # 4. CLI organogenesis --json smoke test (in-process)
    from dreamland.cli import main as cli_main

    cli_jdir = tmp_path / "cli_v24"
    cli_art = tmp_path / "cli_art"
    capsys.readouterr()
    rc = cli_main([
        "organogenesis",
        "--journals-dir",
        str(cli_jdir),
        "--artifacts-dir",
        str(cli_art),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/2.4-SELF-DIRECTED-ORGANOGENESIS-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert (cli_art / "dreamland_carrier_v1.net").exists()


# ---------------------------------------------------------------------------
# 13. Project Dreamland v2.5: Epistemic Maturation, $0 Silicon Probe & DRP/2.5
# ---------------------------------------------------------------------------


def test_first_allowance_self_auditor_catches_all_4_v24_procurement_flaws() -> None:
    fastadd_path = REPO_ROOT / "docs" / "dreamland" / "organogenesis" / "digikey_fastadd_requisition.json"
    owned_modalities = sorted({m for a in default_owned_endogenous_assets() for m in a.modality_info})
    auditor = FirstAllowanceSelfAuditor()
    refutations = auditor.audit_v24_requisition(
        fastadd_path,
        total_v24_portfolio_items=15,
        owned_modalities=owned_modalities,
    )
    codes = [r["code"] for r in refutations]
    assert codes == [
        "BARE_IC_PACKAGING_ILLUSION",
        "UNCLOSED_ACCESSORY_AND_RF_APERTURE_CHAIN",
        "UNVERIFIED_SYNTHETIC_SKU_PLACEHOLDER",
        "ADDITIVE_IMPULSE_OVERBUNDLING",
    ]

    # Closed contingency spec passes; broken variants raise deterministically
    closed_spec = EpistemicMaturationGovernor().build_closed_contingency_spec()
    closure = auditor.validate_contingency_closure(closed_spec)
    assert closure["closed"] is True
    assert closure["bare_ic_count"] == 0
    assert closure["synthetic_sku_count"] == 0
    assert closure["has_interconnect_cable"] is True
    assert closure["has_usbc_data_cable"] is True

    bad_signoff = copy.deepcopy(closed_spec)
    bad_signoff["human_fiduciary_signoff_required"] = False
    with pytest.raises(ValueError, match="human_fiduciary_signoff_required"):
        auditor.validate_contingency_closure(bad_signoff)

    bad_bare = copy.deepcopy(closed_spec)
    bad_bare["items"][0]["distributor_part_number"] = "AD7746ARUZ-RL7-ND"
    with pytest.raises(ValueError, match="bare SMD IC"):
        auditor.validate_contingency_closure(bad_bare)

    bad_cables = copy.deepcopy(closed_spec)
    bad_cables["items"] = [i for i in bad_cables["items"] if "usb-c" not in i["description"].lower()]
    with pytest.raises(ValueError, match="USB-C data cables"):
        auditor.validate_contingency_closure(bad_cables)


def test_endogenous_silicon_probe_live_perf_counter_ns_and_cegis_law() -> None:
    lib = ConceptLibrary()
    report = EndogenousSiliconProbe().run_probe_and_consolidate(
        SiliconInteroceptor(),
        library=lib,
        seed=42,
    )
    assert report["hardware_spend_usd"] == 0.0
    assert report["external_network_io"] is False
    assert report["dram_median_ns"] > report["l1_median_ns"]
    assert report["dram_to_l1_ratio"] > 1.2
    assert report["detected_sram_cliff_kb"] >= 32
    assert report["field_gate_latched"] is True
    assert report["field_gate_summary"]["coupled_fever_false_alarm_rate"] == 0.0
    assert report["field_gate_summary"]["coupled_h1_presence_recall"] >= 0.90
    assert report["host_law_mutant_kill_ratio"] == 1.0
    assert report["registered_concept_id"] == "C_cache_cliff"
    assert "C_cache_cliff" in lib
    assert f"ws_kb <= {report['detected_sram_cliff_kb']}" in report["synthesized_host_law"]


def test_epistemic_maturation_governor_submodular_option_value_and_trigger_flip() -> None:
    gov = EpistemicMaturationGovernor()

    # Baseline low flip probability -> $0.00 immediate spend wins mathematically via V_wait > 0
    base = gov.evaluate(v24_impulse_cash_usd=226.15, observed_gap_flip_prob=0.004)
    assert base["selected_bundle_id"] == "WAIT_AND_HARVEST_ENDOGENOUS_0USD"
    assert base["v25_matured_immediate_cash_usd"] == 0.0
    assert base["option_value_of_waiting_bits"] > 0.0
    cont = base["trigger_gated_contingency_spec"]
    assert cont["total_contingency_usd"] == 68.35
    assert cont["human_fiduciary_signoff_required"] is True
    assert cont["autonomous_purchase_execution_permitted"] is False
    assert cont["outbound_vendor_transmission_permitted"] is False

    # Breached P(flip) > 0.01 -> V_wait collapses to 0.0 and single-gap closed CN0552 wins over v2.4 impulse cart
    triggered = gov.evaluate(v24_impulse_cash_usd=226.15, observed_gap_flip_prob=0.20)
    assert triggered["selected_bundle_id"] == "CONTINGENCY_SINGLE_GAP_CN0552_CLOSED"
    assert triggered["v25_matured_immediate_cash_usd"] == 68.35
    assert triggered["option_value_of_waiting_bits"] == 0.0


def test_7d_octaexon_c_oct7_lift_and_conj_auto_09_verification(tmp_path: pathlib.Path) -> None:
    jdir = tmp_path / "lift7d_j"
    daemon = IncubationDaemon(seed=42)
    daemon.run_chronicles_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.1-CHRONICLES")
    daemon.run_self_horizon_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.2-SELF-HORIZON")
    daemon.run_interoceptive_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.3-INTEROCEPTION")
    daemon.run_organogenesis_cycle(journals_dir=jdir, cycle_id="CYCLE-V2.4-ORGANOGENESIS")

    report, _ = daemon.collider.run_simplex_dimension_lift(
        tick=1,
        source_concept="C_hept6",
        target_dimension=7,
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        target_concept_id="C_oct7",
    )
    assert "C_oct7" in daemon.library
    assert "C_sextic_sum" in daemon.library
    assert report["discovered_weights"] == [1, 57, 302, 302, 57, 1]
    assert sum(report["discovered_weights"]) == math.factorial(6)
    assert [r["support_max_shift"] for r in report["refuted_hypotheses"]] == [1, 2, 3, 4]
    thm = report["verified_theorem"]
    assert thm is not None
    assert thm["theorem_id"] == "CONJ-AUTO-09"
    assert thm["falsifier_probes_checked"] >= 127
    assert thm["counterexamples_found"] == 0
    assert thm["mutant_kill_ratio"] == 1.0


def test_drp_v25_maturation_uplink_committed_journals_and_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # 1. Verify v2.5 audit markdown & annotated v2.4 JSON/dossier on disk
    art_dir = REPO_ROOT / "docs" / "dreamland" / "organogenesis"
    audit_path = art_dir / "DREAMLAND_MATURATION_AUDIT.md"
    assert audit_path.exists()
    audit_md = audit_path.read_text(encoding="utf-8")
    for code in (
        "BARE_IC_PACKAGING_ILLUSION",
        "UNCLOSED_ACCESSORY_AND_RF_APERTURE_CHAIN",
        "UNVERIFIED_SYNTHETIC_SKU_PLACEHOLDER",
        "ADDITIVE_IMPULSE_OVERBUNDLING",
    ):
        assert code in audit_md
    fastadd = strict_json_loads((art_dir / "digikey_fastadd_requisition.json").read_text(encoding="utf-8"))
    assert fastadd["v25_maturation_status"] == "SUPERSEDED_HOLD_ZERO_IMMEDIATE_SPEND"
    assert fastadd["v25_matured_immediate_cash_usd"] == 0.0
    assert len(fastadd["csv_bom_rows"]) == 7

    # 2. Verify committed repo Chronicles (67 entries, intact JRN-0042, Cycle v2.5 across all 5 vols)
    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    eng = CognitiveJournalEngine(repo_journals)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 67
    assert eng.entries[41].entry_sha256 == "1da8163ba26ac4cd7c1385fe348c0d49f9fde5d83392dbcd4f8f8e6af39e3499"
    v25_entries = eng.export_cycle_entries("CYCLE-V2.5-MATURATION")
    assert len(v25_entries) >= 14
    assert {e["volume_id"] for e in v25_entries} == set(JOURNAL_VOLUME_SPECS.keys())
    plans_by_id = {p.plan_id: p.status for p in eng.get_horizon_plans()}
    assert plans_by_id["PLAN-09_RAIL_A_PHYSICAL_ARRIVAL_ASSIMILATION"] == "REFUTED"
    assert plans_by_id["PLAN-10_RAIL_D_DUAL_RAIL_CARRIER_BRINGUP"] == "FULFILLED"
    assert plans_by_id["PLAN-11_ZERO_DOLLAR_ENDOGENOUS_CALIBRATION_EPOCH"] in {"PROPOSED", "FULFILLED"}
    assert plans_by_id["PLAN-12_TRIGGER_GATED_CN0552_CONTINGENCY_WATCH"] in {"PROPOSED", "FULFILLED"}

    # 3. DRP/2.5 bus multiplexer round-trip on isolated tmp_path
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-996-MATURATION-V25"
    drp_frame = {
        "protocol": "DRP/2.5-EPISTEMIC-MATURATION-MULTIPLEX",
        "base_commit_sha": "568edd802986893d989a678ef95325f5c92d0491",
        "uplink_contract": "metrics.drp_uplink",
    }
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/2.5 epistemic maturation test",
            "objective": "Verify DRP/2.5 full-voice uplink.",
            "payload": {"drp_frame": drp_frame},
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_maturation_downlink(
        wo_id,
        journals_dir=tmp_path / "bus_v25",
        artifacts_dir=tmp_path / "bus_v25_art",
        expected_generation=gen,
        pytest_summary={"passed": 89, "failed": 0, "duration_s": 25.0},
    )
    for req_key in REQUIRED_DRP25_UPLINK_KEYS:
        assert req_key in packet
    assert [t["theorem_id"] for t in packet["endogenous_theorems"]] == [
        f"CONJ-AUTO-{i:02d}" for i in range(1, 10)
    ]

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="568edd802986893d989a678ef95325f5c92d0491",
        summary="Verified DRP/2.5 epistemic maturation uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["nullspace_fast_weights"]["d_in"] == 64
    assert uplink["nullspace_fast_weights"]["core_drift_fro"] < 1e-11
    assert uplink["endogenous_silicon_probe_report"]["hardware_spend_usd"] == 0.0
    assert uplink["maturation_decision_report"]["v25_matured_immediate_cash_usd"] == 0.0

    # 4. CLI maturate --json smoke test (in-process)
    from dreamland.cli import main as cli_main

    cli_jdir = tmp_path / "cli_v25"
    cli_art = tmp_path / "cli_v25_art"
    capsys.readouterr()
    rc = cli_main([
        "maturate",
        "--journals-dir",
        str(cli_jdir),
        "--artifacts-dir",
        str(cli_art),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/2.5-EPISTEMIC-MATURATION-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert (cli_art / "DREAMLAND_MATURATION_AUDIT.md").exists()


# ---------------------------------------------------------------------------
# 14. Project Dreamland v3.0: The Umbilical Cut & DRP/3.0
# ---------------------------------------------------------------------------


def test_autonomy_telemetry_auditor_candid_historical_zeros_and_prompt_leakage_trap() -> None:
    auditor = AutonomyTelemetryAuditor()
    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    hist = auditor.grade_historical_cycles(CognitiveJournalEngine(repo_journals))
    assert [r["cycle_label"] for r in hist] == ["v1.0", "v2.0", "v2.1", "v2.2", "v2.3", "v2.4", "v2.5"]
    for row in hist:
        assert row["ogsi"] == 0.0
        assert row["wadr"] == 0.0
        assert row["h_free"] == 1
        assert row["a_dreamland"] == 0.0
        assert row["local_verification_arithmetic_mean"] > 0.0

    # Zero-variance mock telemetry yields PSC == 0.0 -> A_dreamland == 0.0
    const_samples = [
        {"latency_profile": [{"median_ns_per_load": 2.5}, {"median_ns_per_load": 2.5}], "clock_jitter_p95_ns": 20.0},
        {"latency_profile": [{"median_ns_per_load": 2.5}, {"median_ns_per_load": 2.5}], "clock_jitter_p95_ns": 20.0},
    ]
    assert auditor.compute_physical_surprise_coupling_bits(const_samples) == 0.0
    zero_psc = auditor.compute_geometric_autonomy_score(
        enr=1.0, h_free=5, ogsi=1.0, cprr=0.5, wadr=0.9, psc_bits=0.0
    )
    assert zero_psc["a_dreamland"] == 0.0

    # Leakage trap: theorem expression leaked verbatim inside prompt spec must fail audit
    fake_theorems = [
        {"theorem_id": "CONJ-AUTO-10", "concept_level_expr": "M_x(n) == C_a(n) + 1", "expanded_expr": "n + 2 == n + 2"},
        {"theorem_id": "CONJ-AUTO-11", "concept_level_expr": "M_y(n) == C_b(n) - 1", "expanded_expr": "n + 3 == n + 3"},
        {"theorem_id": "CONJ-AUTO-12", "concept_level_expr": "M_z(n) == C_c(n) * 2", "expanded_expr": "n * 4 == n * 4"},
    ]
    clean_audit = auditor.audit_prompt_non_leakage({"objective": "Search open combinators"}, fake_theorems)
    assert clean_audit["prompt_leakage_audit_passed"] is True
    assert clean_audit["leaked_theorem_ids"] == []
    assert clean_audit["mean_enr"] > 0.5

    leaked_audit = auditor.audit_prompt_non_leakage(
        {"objective": "Verify `M_y(n) == C_b(n) - 1` directly"},
        fake_theorems,
    )
    assert leaked_audit["prompt_leakage_audit_passed"] is False
    assert leaked_audit["leaked_theorem_ids"] == ["CONJ-AUTO-11"]
    assert leaked_audit["per_theorem_enr"]["CONJ-AUTO-11"] == 0.0


def test_meta_operator_synthesizer_invents_operators_with_zero_hardcoded_theorems() -> None:
    autonomy_src = (REPO_ROOT / "src" / "dreamland" / "autonomy.py").read_text(encoding="utf-8")
    for forbidden in (
        "M_comp_cliff_tet(n) == (1 if (n <= 10) else 0)",
        "M_turan_tet(n) == C_pent4(n) + C_pent4(n - 1)",
        "M_conv_tri_tet(n) == C_hept6(n - 1)",
        "M_wronsk_tet_tri(n) == M_turan_tet(n)",
        "M_alt_phase_pyr(n) + M_alt_phase_pyr(n - 1)",
        "[1, 4, 1]",
        "[1, 11, 11, 1]",
        "[1, 26, 66, 26, 1]",
        "// 720",
    ):
        assert forbidden not in autonomy_src, f"Hardcoded equation/array {forbidden!r} found in autonomy.py"
    assert len(PRIMITIVE_COMBINATORS) == 7

    # Also verify ConceptLibrary.from_dict reloads alphabetized sort_keys=True dicts cleanly
    lib = ConceptLibrary()
    lib.register("C_parity", ["n"], "1 - 2 * (n % 2)")
    lib.register("C_cassini", ["n"], "C_parity(n)")
    sorted_dict = dict(sorted(lib.to_dict().items()))
    assert list(sorted_dict.keys()) == ["C_cassini", "C_parity"]
    reloaded = ConceptLibrary.from_dict(sorted_dict)
    assert set(reloaded.names()) == {"C_parity", "C_cassini"}

    # Synthesize all 5 families cleanly over a booted ConceptLibrary
    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    base_lib = ConceptLibrary()
    for cid, meta in daemon.library.to_dict().items():
        if not cid.startswith(("M_", "R_", "G3_", "G4_", "G5_", "G6_", "U_", "ISO_", "DYN_", "TET_", "XLOBE_", "MM_", "DC_", "XR_", "DD_", "SO3_", "VEC3_", "STEREO_")):
            base_lib.register(cid, meta["arg_names"], meta["ast_expr"], description=meta["description"])
    base_thms = [t for t in daemon.endogenous_theorems if int(t.theorem_id.split("-")[-1]) <= 9]
    synth = MetaOperatorSynthesizer()
    for ep in range(1, 6):
        fam = synth.next_unexplored_family()
        assert fam is not None
        out = synth.synthesize_family(
            family=fam,
            epoch=ep,
            library=base_lib,
            governor=daemon.governor,
            ledger=daemon.ledger,
            theorems=base_thms,
        )
        assert out["theorem"].mutant_kill_ratio == 1.0
        assert out["theorem"].falsifier_probes_checked == 127
        assert out["operator"].registered_concept_id in base_lib
    assert len(synth.promoted_operators) == 5
    assert [t.theorem_id for t in base_thms[-5:]] == [f"CONJ-AUTO-{i}" for i in range(10, 15)]


def test_free_running_autonomy_harness_5_epoch_umbilical_cut_disk_only(tmp_path: pathlib.Path) -> None:
    jdir = tmp_path / "free_v30"
    sc_path = tmp_path / "AUTONOMY_SCORECARD.md"
    ckpt_dir = tmp_path / "ckpts"
    prompt_spec = {"wo_id": "WO-TEST-CLEAN", "objective": "Run open-ended combinators over live silicon."}
    packet = FreeRunningAutonomyHarness().run_free_epochs(
        journals_dir=jdir,
        epochs=5,
        interval_ms=5.0,
        prompt_spec=prompt_spec,
        scorecard_path=sc_path,
        state_path=ckpt_dir,
        seed=42,
        silicon_batch_loads=4096,
        silicon_trials=2,
    )
    assert packet["protocol"] == "DRP/3.0-UMBILICAL-CUT-AUTONOMY-MULTIPLEX"
    assert (ckpt_dir / "autonomy_daemon_ckpt.json").exists()
    assert (ckpt_dir / "meta_ops_ckpt.json").exists()
    assert sc_path.exists()
    mb = packet["autonomy_scorecard"]["metric_breakdown"]
    assert mb["H_free"] == 5
    assert mb["OGSI"] > 0.0
    assert mb["WADR"] > 0.0
    assert mb["PSC"] > 0.0
    assert mb["CPRR"] > 0.0
    assert mb["A_dreamland"] > 0.0
    assert mb["prompt_leakage_audit_passed"] is True
    assert len(packet["synthesized_meta_operators"]) >= 5
    assert len(packet["multi_epoch_trace"]) == 5
    assert packet["nullspace_fast_weights"]["core_drift_fro"] < 1e-11
    assert packet["journal_manifest"]["merkle_verified"] is True


def test_drp_v30_umbilical_cut_uplink_committed_journals_scorecard_and_heartbeat_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # 1. Verify committed AUTONOMY_SCORECARD.md and Merkle Chronicles (101 entries, Cycle v3.0 across all 5 vols)
    sc_file = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    assert sc_file.exists()
    sc_text = sc_file.read_text(encoding="utf-8")
    assert "A_dreamland" in sc_text and (
        ("CONJ-AUTO-14" in sc_text and "MOP_05_ALTERNATING_PHASE_CONV" in sc_text)
        or ("CONJ-AUTO-20" in sc_text and "MOP_06_DODGSON_3X3_CONDENSATION" in sc_text and "`v3.0`" in sc_text)
    )

    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    eng = CognitiveJournalEngine(repo_journals)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 101
    assert eng.entries[41].entry_sha256 == "1da8163ba26ac4cd7c1385fe348c0d49f9fde5d83392dbcd4f8f8e6af39e3499"
    v30_entries = eng.export_cycle_entries("CYCLE-V3.0-AUTONOMY")
    assert len(v30_entries) >= 34
    assert {e["volume_id"] for e in v30_entries} == set(JOURNAL_VOLUME_SPECS.keys())
    plans = {p.plan_id: p.status for p in eng.get_horizon_plans()}
    assert plans["PLAN-11_ZERO_DOLLAR_ENDOGENOUS_CALIBRATION_EPOCH"] == "FULFILLED"
    assert plans["PLAN-12_TRIGGER_GATED_CN0552_CONTINGENCY_WATCH"] == "FULFILLED"
    assert plans["PLAN-17_SPECULATIVE_HEX_HANKEL_CONSTANCY"] == "REFUTED"
    assert plans["PLAN-18_HIGHER_ORDER_3X3_HANKEL_CATALAN_FRONTIER"] in {"PROPOSED", "FULFILLED"}

    # Rehydrate daemon directly from committed v3.0 journals and confirm CONJ-AUTO-01..14
    rehydrated = IncubationDaemon.boot_from_journals(repo_journals, seed=42)
    assert {t.theorem_id for t in rehydrated.endogenous_theorems} >= {
        f"CONJ-AUTO-{i:02d}" for i in range(1, 15)
    }

    # 2. DRP/3.0 bus multiplexer round-trip on isolated tmp_path
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-997-AUTONOMY-V30"
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/3.0 umbilical cut test",
            "objective": "Verify DRP/3.0 full-voice uplink.",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/3.0-UMBILICAL-CUT-AUTONOMY-MULTIPLEX",
                    "base_commit_sha": "5d11ea3de886bb9a146a59092565f745964b923e",
                    "uplink_contract": "metrics.drp_uplink",
                }
            },
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_autonomy_v3_downlink(
        wo_id,
        journals_dir=tmp_path / "bus_v30",
        epochs=5,
        interval_ms=2.0,
        scorecard_path=tmp_path / "bus_scorecard.md",
        expected_generation=gen,
        pytest_summary={"passed": 93, "failed": 0, "duration_s": 40.0},
    )
    for req_key in REQUIRED_DRP30_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="5d11ea3de886bb9a146a59092565f745964b923e",
        summary="Verified DRP/3.0 umbilical-cut autonomy uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["autonomy_scorecard"]["metric_breakdown"]["A_dreamland"] > 0.0
    assert uplink["autonomy_scorecard"]["metric_breakdown"]["prompt_leakage_audit_passed"] is True
    assert uplink["nullspace_fast_weights"]["core_drift_fro"] < 1e-11

    # 3. CLI heartbeat --json smoke test (in-process)
    from dreamland.cli import main as cli_main

    cli_jdir = tmp_path / "cli_v30"
    cli_sc = tmp_path / "cli_scorecard.md"
    capsys.readouterr()
    rc = cli_main([
        "heartbeat",
        "--epochs",
        "5",
        "--interval-ms",
        "2",
        "--journals-dir",
        str(cli_jdir),
        "--scorecard-out",
        str(cli_sc),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/3.0-UMBILICAL-CUT-AUTONOMY-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert cli_sc.exists()


# ---------------------------------------------------------------------------
# Section 15: Project Dreamland v3.1 (WO-GRA-DRM-009-RECURSIVE-CORTICAL-V31)
# ---------------------------------------------------------------------------


def _copy_v30_prefix_journals(dest_dir: pathlib.Path, count: int = 101) -> pathlib.Path:
    """Materialize the first `count` committed Merkle journal entries (JRN-0001..JRN-0101)."""
    src_ledger = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = src_ledger.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= count
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    eng = CognitiveJournalEngine(dest_dir)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) == count
    return dest_dir


def test_branch_predictor_silicon_probe_live_misprediction_penalty_and_cegis_law() -> None:
    probe = EndogenousSiliconProbe()
    meas = probe.measure_branch_predictor_entropy_ns(num_queries=8192, trials=3, seed=42)
    assert meas["hardware_spend_usd"] == 0.0
    assert meas["external_network_io"] == 0
    assert meas["random_ns_per_branch"] > meas["predictable_ns_per_branch"]
    assert meas["misprediction_penalty_ns"] > 0.0

    lib = ConceptLibrary()
    rep = probe.run_branch_probe_and_consolidate(
        SiliconInteroceptor(d_in=64, d_core=12),
        library=lib,
        seed=42,
    )
    assert rep["hardware_spend_usd"] == 0.0
    assert rep["field_gate_latched"] is True
    assert rep["branch_law_mutant_kill_ratio"] == 1.0
    assert "C_branch_cliff" in lib


def test_second_generation_recursive_meta_operators_dodgson_3x3_and_zero_hardcoding() -> None:
    assert len(PRIMITIVE_COMBINATORS) == 7
    assert "DODGSON_CONDENSE_3X3" in RECURSIVE_COMBINATORS

    autonomy_src = (REPO_ROOT / "src" / "dreamland" / "autonomy.py").read_text(encoding="utf-8")
    for forbidden in (
        "M_dodgson3_tet(n) == C_tet(n)",
        "M_dodgson_raw_alt(n) == M_alt_phase_pyr(n)",
        "M_conv_alt_turan(n) == C_oct7(n - 1) + C_oct7(n - 2)",
        "3 * C_hex5(n) + 6 * C_hex5(n - 1) + C_hex5(n - 2)",
        "M_alt_phase_turan(n) + M_alt_phase_turan(n - 1)",
    ):
        assert forbidden not in autonomy_src, f"Hardcoded gen-2 theorem {forbidden!r} found in autonomy.py"

    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    # Build clean v3.0 ConceptLibrary (base axioms + C_branch_cliff + gen-1 MOP_01..MOP_05 only)
    base_lib = ConceptLibrary()
    for cid, meta in daemon.library.to_dict().items():
        if not cid.startswith(("M_", "R_", "G3_", "G4_", "G5_", "G6_", "U_", "ISO_", "DYN_", "TET_", "XLOBE_", "MM_", "DC_", "XR_", "DD_", "SO3_", "VEC3_", "STEREO_")):
            base_lib.register(cid, meta["arg_names"], meta["ast_expr"], description=meta["description"])
    if "C_branch_cliff" not in base_lib:
        EndogenousSiliconProbe().run_branch_probe_and_consolidate(
            SiliconInteroceptor(d_in=64, d_core=12),
            library=base_lib,
            seed=42,
        )
    base_thms = [t for t in daemon.endogenous_theorems if int(t.theorem_id.split("-")[-1]) <= 9]

    synth_g1 = MetaOperatorSynthesizer()
    for ep in range(1, 6):
        fam_g1 = synth_g1.next_unexplored_family()
        assert fam_g1 is not None
        synth_g1.synthesize_family(
            family=fam_g1,
            epoch=ep,
            library=base_lib,
            governor=daemon.governor,
            ledger=daemon.ledger,
            theorems=base_thms,
        )

    synth_g2 = MetaOperatorSynthesizer()
    for ep in range(1, 7):
        fam_g2 = synth_g2.next_unexplored_recursive_family()
        assert fam_g2 is not None
        out = synth_g2.synthesize_recursive_family(
            family=fam_g2,
            epoch=ep,
            library=base_lib,
            governor=daemon.governor,
            ledger=daemon.ledger,
            theorems=base_thms,
        )
        assert out["operator"].generation == 2
        assert len(out["operator"].parent_operator_ids) >= 1
        assert out["theorem"].mutant_kill_ratio == 1.0
        assert out["theorem"].falsifier_probes_checked == 127
    assert len(synth_g2.promoted_operators) == 6
    assert [t.theorem_id for t in base_thms[-6:]] == [f"CONJ-AUTO-{i}" for i in range(15, 21)]

    spec_ref = synth_g2.run_speculative_dodgson_fixed_point_probe(
        op_cid="M_turan_tet",
        epoch=6,
        library=base_lib,
        governor=daemon.governor,
        ledger=daemon.ledger,
    )
    assert spec_ref["counterexample_n"] == 2
    assert spec_ref["observed_value"] == 26
    assert spec_ref["expected_value"] == 6


def test_second_cortical_expansion_64_to_128_at_45_of_52_writes_and_free_run(
    tmp_path: pathlib.Path,
) -> None:
    jdir = _copy_v30_prefix_journals(tmp_path / "v30_seed_journals", count=101)
    sc_path = tmp_path / "AUTONOMY_SCORECARD_V31.md"
    ckpt_dir = tmp_path / "ckpts_v31"
    clean_wo_spec = {
        "wo_id": "WO-TEST-V31-CLEAN",
        "objective": "Boot from PLAN-18, run recursive combinators over live silicon, and expand 64->128.",
    }
    packet = FreeRunningAutonomyHarness().run_recursive_v31_epochs(
        journals_dir=jdir,
        epochs=6,
        interval_ms=2.0,
        prompt_spec=clean_wo_spec,
        scorecard_path=sc_path,
        state_path=ckpt_dir,
        seed=42,
        silicon_batch_loads=4096,
        silicon_trials=2,
        branch_queries=8192,
        branch_trials=2,
    )
    assert packet["protocol"] == "DRP/3.1-RECURSIVE-CORTICAL-EXPANSION-MULTIPLEX"
    assert sc_path.exists()
    mb = packet["autonomy_scorecard"]["metric_breakdown"]
    assert mb["ENR"] == 1.0
    assert mb["H_free"] == 11
    assert mb["in_cycle_h_free"] == 6
    assert mb["prompt_leakage_audit_passed"] is True
    cg = packet["cortical_growth_report"]
    assert cg["previous_d_in"] == 64
    assert cg["new_d_in"] == 128
    assert cg["writes_at_trigger"] >= 45
    assert cg["core_drift_fro"] < 1e-11
    assert cg["dream_error_fro"] < 1e-11
    assert isinstance(cg.get("pre_and_post_saturation"), dict)
    assert len(packet["second_gen_meta_operators"]) == 6
    assert packet["journal_manifest"]["merkle_verified"] is True


def test_drp_v31_recursive_cortical_uplink_committed_journals_and_heartbeat_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # 1. Verify committed v3.1 AUTONOMY_SCORECARD.md & 138-entry Merkle Chronicles
    sc_file = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    assert sc_file.exists()
    sc_text = sc_file.read_text(encoding="utf-8")
    assert all(tok in sc_text for tok in ("v3.1", "64 -> 128", "CONJ-AUTO-15", "CONJ-AUTO-20"))

    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    eng = CognitiveJournalEngine(repo_journals)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 138
    v31_entries = eng.export_cycle_entries("CYCLE-V3.1-SECOND-EXPANSION")
    assert len(v31_entries) >= 35
    assert {e["volume_id"] for e in v31_entries} == set(JOURNAL_VOLUME_SPECS.keys())
    plans = {p.plan_id: p.status for p in eng.get_horizon_plans()}
    assert plans["PLAN-18_HIGHER_ORDER_3X3_HANKEL_CATALAN_FRONTIER"] == "FULFILLED"
    assert plans["PLAN-23_SPECULATIVE_DODGSON_TURAN_FIXED_POINT"] == "REFUTED"
    assert plans["PLAN-25_FOURTH_ORDER_4X4_HANKEL_HYPERDETERMINANT_FRONTIER"] in {"PROPOSED", "FULFILLED"}

    rehydrated = IncubationDaemon.boot_from_journals(repo_journals, seed=42)
    assert "C_branch_cliff" in rehydrated.library
    assert {t.theorem_id for t in rehydrated.endogenous_theorems} >= {
        f"CONJ-AUTO-{i:02d}" for i in range(1, 21)
    }

    # 2. Verify DRP/3.1 bus multiplexer round-trip on isolated 101-entry v3.0 prefix
    bus_jdir = _copy_v30_prefix_journals(tmp_path / "bus_v31", count=101)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-998-RECURSIVE-V31"
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/3.1 recursive cortical expansion test",
            "objective": "Verify DRP/3.1 uplink contract.",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/3.1-RECURSIVE-CORTICAL-EXPANSION-MULTIPLEX",
                    "base_commit_sha": "6aa29e31648f037b737050199f05425bb2e42d32",
                    "uplink_contract": "metrics.drp_uplink",
                }
            },
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_recursive_v31_downlink(
        wo_id,
        journals_dir=bus_jdir,
        epochs=6,
        interval_ms=2.0,
        scorecard_path=tmp_path / "bus_v31_sc.md",
        expected_generation=gen,
        pytest_summary={"passed": 97, "failed": 0, "duration_s": 50.0},
    )
    for req_key in REQUIRED_DRP31_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="6aa29e31648f037b737050199f05425bb2e42d32",
        summary="Verified DRP/3.1 recursive cortical expansion uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["autonomy_scorecard"]["metric_breakdown"]["ENR"] == 1.0
    assert uplink["cortical_growth_report"]["new_d_in"] == 128

    # 3. Verify CLI heartbeat --recursive --json smoke test (in-process)
    from dreamland.cli import main as cli_main

    cli_jdir = _copy_v30_prefix_journals(tmp_path / "cli_v31", count=101)
    cli_sc = tmp_path / "cli_v31_sc.md"
    capsys.readouterr()
    rc = cli_main([
        "heartbeat",
        "--recursive",
        "--epochs",
        "6",
        "--interval-ms",
        "2",
        "--journals-dir",
        str(cli_jdir),
        "--scorecard-out",
        str(cli_sc),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/3.1-RECURSIVE-CORTICAL-EXPANSION-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert parsed["cortical_growth_report"]["new_d_in"] == 128
    assert cli_sc.exists()


# ---------------------------------------------------------------------------
# Section 16: Project Dreamland v3.2 (WO-GRA-DRM-010-STRUCTURAL-ADHESION-V32)
# ---------------------------------------------------------------------------


def _copy_v31_prefix_journals(dest_dir: pathlib.Path, count: int = 138) -> pathlib.Path:
    """Materialize the first `count` committed Merkle journal entries (JRN-0001..JRN-0138)."""
    src_ledger = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = src_ledger.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= count
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    eng = CognitiveJournalEngine(dest_dir)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) == count
    return dest_dir


def test_vibration_tolerant_pfo_shatters_exact_equality_and_consolidates_huber_martingale_law() -> None:
    lib = ConceptLibrary()
    rep = VibrationTolerantPFO().induce_and_verify_under_vibration(
        total_sweeps=10,
        ops_per_unit=384,
        interoceptor=SiliconInteroceptor(d_in=128, d_core=12),
        library=lib,
        seed=42,
    )
    assert rep["hardware_spend_usd"] == 0.0
    assert rep["external_network_io"] == 0
    assert rep["naive_exact_survival_rate"] == 0.0
    assert rep["overfit_spline_rejected"] is True
    assert rep["static_noise_rejected"] is True
    assert rep["envelope_law_consolidated"] is True
    assert rep["envelope_mutant_kill_ratio"] == 1.0
    assert rep["linear_max_log2_martingale"] < rep["ville_hurdle_log2"]
    assert rep["static_max_log2_martingale"] >= rep["ville_hurdle_log2"]
    assert "C_vib_scaling_ns" in lib


def test_refuted_plan_metabolizer_dynamically_reopens_plan17_and_plan23_with_zero_hardcoding(
    tmp_path: pathlib.Path,
) -> None:
    adhesion_src = (REPO_ROOT / "src" / "dreamland" / "adhesion.py").read_text(encoding="utf-8")
    for forbidden in (
        "6 * C_hex(n) - 42",
        "20 * C_hept6(n - 1) + 20 * C_hept6(n - 2)",
        "[1, 3, 1]",
        "[20, 20]",
    ):
        assert forbidden not in adhesion_src, f"Hardcoded equation/array {forbidden!r} found in adhesion.py"
    assert "DODGSON_CONDENSE_4X4" in THIRD_GEN_COMBINATORS

    jdir = _copy_v31_prefix_journals(tmp_path / "v31_metab", count=138)
    eng = CognitiveJournalEngine(jdir)
    daemon = IncubationDaemon.boot_from_journals(jdir, seed=42)
    mrep = RefutedPlanMetabolizer().metabolize_refuted_plans(
        journal=eng,
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        target_plan_ids=[
            "PLAN-17_SPECULATIVE_HEX_HANKEL_CONSTANCY",
            "PLAN-23_SPECULATIVE_DODGSON_TURAN_FIXED_POINT",
        ],
    )
    assert set(mrep["reopened_plan_ids"]) == {
        "PLAN-17_SPECULATIVE_HEX_HANKEL_CONSTANCY",
        "PLAN-23_SPECULATIVE_DODGSON_TURAN_FIXED_POINT",
    }
    assert len(mrep["synthesized_restorative_theorems"]) == 2
    for thm in mrep["synthesized_restorative_theorems"]:
        assert thm["falsifier_probes_checked"] == 127
        assert thm["mutant_kill_ratio"] == 1.0

    # Ensure ENR == 1.0000 even when prompt spec contains backticked prose badges
    badge_prompt = {
        "objective": "Reopen `PLAN-17` and `PLAN-23`; verify `pred == truth` fails and `ENR == 1.0000`."
    }
    audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
        badge_prompt,
        [*mrep["synthesized_restorative_theorems"], {"theorem_id": "CONJ-AUTO-99", "concept_level_expr": "M_dummy(n) == C_tet(n)", "expanded_expr": "n == n"}],
    )
    assert audit["prompt_leakage_audit_passed"] is True
    assert audit["mean_enr"] == 1.0


def test_associative_context_bridge_rank_r_nullspace_recall_scar_hazards_and_cli_recall(
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    bridge = AssociativeContextBridge.from_journals(repo_journals, d_in=128, d_core=12, seed=42)
    assert bridge.core_drift_fro < 1e-11
    assert bridge.dream_error_fro < 1e-11

    res = bridge.recall("4x4 Hankel Dodgson fixed point PLAN-23", top_k=5, hazard_threshold=0.22)
    assert res["d_in"] == 128
    assert res["core_subspace_leakage_l2"] < 1e-12
    assert len(res["top_resonances"]) == 5
    assert len(res["scar_tissue_hazards"]) >= 1

    from dreamland.cli import main as cli_main

    capsys.readouterr()
    rc = cli_main([
        "recall",
        "--journals-dir",
        str(repo_journals),
        "--query",
        "4x4 Hankel Dodgson fixed point",
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["d_in"] == 128
    assert parsed["core_subspace_leakage_l2"] < 1e-12
    assert len(parsed["scar_tissue_hazards"]) >= 1


def test_drp_v32_structural_adhesion_gen3_hankel4_committed_journals_and_bus_uplink(
    tmp_path: pathlib.Path,
) -> None:
    # 1. Verify committed v3.2 AUTONOMY_SCORECARD.md & 165-entry Merkle Chronicles
    sc_file = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    assert sc_file.exists()
    sc_text = sc_file.read_text(encoding="utf-8")
    assert all(tok in sc_text for tok in ("v3.2", "CONJ-AUTO-21", "MOP_12_DODGSON_4X4_HYPERDETERMINANT"))

    repo_journals = REPO_ROOT / "docs" / "dreamland" / "journals"
    eng = CognitiveJournalEngine(repo_journals)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 165
    v32_entries = eng.export_cycle_entries("CYCLE-V3.2-STRUCTURAL-ADHESION")
    assert len(v32_entries) >= 24
    assert {e["volume_id"] for e in v32_entries} == set(JOURNAL_VOLUME_SPECS.keys())
    plans = {p.plan_id: p.status for p in eng.get_horizon_plans()}
    assert plans["PLAN-17_SPECULATIVE_HEX_HANKEL_CONSTANCY"] == "REFUTED"
    assert plans["PLAN-23_SPECULATIVE_DODGSON_TURAN_FIXED_POINT"] == "REFUTED"
    assert plans["PLAN-25_FOURTH_ORDER_4X4_HANKEL_HYPERDETERMINANT_FRONTIER"] == "FULFILLED"
    assert plans["PLAN-26_METABOLIZE_PLAN17_HEX_DIVERGENCE"] == "FULFILLED"
    assert plans["PLAN-27_METABOLIZE_PLAN23_DODGSON_DIVERGENCE"] == "FULFILLED"
    assert plans["PLAN-30_FIFTH_ORDER_5X5_HANKEL_CROSS_MODAL_ADHESION_FRONTIER"] in {"PROPOSED", "FULFILLED"}

    rehydrated = IncubationDaemon.boot_from_journals(repo_journals, seed=42)
    assert "C_vib_scaling_ns" in rehydrated.library
    assert "M_hankel4_gen3" in rehydrated.library
    assert {t.theorem_id for t in rehydrated.endogenous_theorems} >= {
        f"CONJ-AUTO-{i:02d}" for i in range(1, 26)
    }

    # 2. Verify DRP/3.2 bus multiplexer round-trip on isolated 138-entry v3.1 prefix
    bus_jdir = _copy_v31_prefix_journals(tmp_path / "bus_v32", count=138)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-999-ADHESION-V32"
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/3.2 structural adhesion test",
            "objective": "Verify DRP/3.2 uplink contract with zero equation leakage.",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/3.2-STRUCTURAL-ADHESION-MULTIPLEX",
                    "base_commit_sha": "be900092a8c34e54392e186cef4bc311a93d9ff8",
                    "uplink_contract": "metrics.drp_uplink",
                }
            },
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_structural_adhesion_v32_downlink(
        wo_id,
        journals_dir=bus_jdir,
        epochs=4,
        interval_ms=2.0,
        scorecard_path=tmp_path / "bus_v32_sc.md",
        expected_generation=gen,
        pytest_summary={"passed": 101, "failed": 0, "duration_s": 80.0},
    )
    for req_key in REQUIRED_DRP32_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="be900092a8c34e54392e186cef4bc311a93d9ff8",
        summary="Verified DRP/3.2 structural adhesion uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    assert uplink["autonomy_scorecard"]["metric_breakdown"]["ENR"] == 1.0
    assert uplink["autonomy_scorecard"]["metric_breakdown"]["H_free"] == 15
    assert uplink["vibration_adhesion_report"]["naive_exact_survival_rate"] == 0.0
    assert len(uplink["gen3_operators"]) == 3
    assert uplink["nullspace_fast_weights"]["d_in"] == 128
    assert uplink["nullspace_fast_weights"]["core_drift_fro"] < 1e-11


# ---------------------------------------------------------------------------
# Section 17: Project Dreamland v3.3 (WO-GRA-DRM-011-BICAMERAL-ISOMORPHISM-V33)
# ---------------------------------------------------------------------------


def _copy_v32_prefix_journals(dest_dir: pathlib.Path, count: int = 165) -> pathlib.Path:
    """Materialize the first `count` committed Merkle journal entries (JRN-0001..JRN-0165)."""
    src_ledger = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = src_ledger.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= count
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    eng = CognitiveJournalEngine(dest_dir)
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) == count
    return dest_dir


def test_scorecard_self_optimizer_diagnoses_v32_wadr_dip_and_plans_streaming_micro_bursts(
    tmp_path: pathlib.Path,
) -> None:
    sample_sc = tmp_path / "v32_sc.md"
    sample_sc.write_text(
        "\n".join(
            [
                "| `v3.1` | `1.0000` | `11` | `1.0000` | `0.5385` | `0.9505` | `10.6880` | **`0.8944`** | `0.9148` |",
                "| **`v3.2`** | `1.0000` | `15` | `1.0000` | `0.5455` | `0.7177` | `16.8192` | **`0.8553`** | `0.8772` |",
                "| `1` | `PLAN-25` | `MOP_12` | `CONJ-AUTO-21` | `56 / 128` | `4` | `1402.5` |",
                "| `3` | `PLAN-28` | `MOP_13` | `CONJ-AUTO-24` | `65 / 128` | `3` | `534.0` |",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    opt = ScorecardSelfOptimizer()
    diag = opt.diagnose_persisted_scorecard(sample_sc, None)
    assert diag["wadr_dip_detected"] is True
    assert diag["v31_wadr_baseline"] == 0.9505
    assert diag["v32_wadr_observed"] == 0.7177
    assert diag["epoch1_to_min_ratio_before"] > 2.5
    assert diag["amortization_config"]["cold_boot_inside_epoch1_tick"] is True
    assert len(diag["root_causes"]) >= 2

    healed = opt.build_healing_report(
        diag,
        live_v33_score={"wadr": 0.96, "a_dreamland": 0.93},
        epoch_wall_times_ms=[450.0, 400.0, 390.0, 410.0, 405.0],
        total_streaming_samples=60,
        micro_bursts_count=5,
    )
    assert healed["healed"] is True
    assert healed["metric_formula_unmodified"] is True
    assert healed["wadr_improvement"] > 0.20


def test_sleep_rank_consolidator_compresses_75_plus_colinear_writes_under_1e11_fro_bounds() -> None:
    primaries = [f"{i:012x}" + "a" * 52 for i in range(1, 56)]
    colinears = [(primaries[i % len(primaries)], f"{i + 500:012x}" + "b" * 52) for i in range(36)]
    intero = SiliconInteroceptor(d_in=128, d_core=12, saturation_threshold=0.85)
    core = NullSpaceFastWeightCore(intero)
    fw_stats, exp_info, report = core.consolidate_sleep_rank(
        primaries,
        colinear_family_pairs=colinears,
        principal_subspace_dim=38,
        seed=42,
    )
    assert report["raw_writes_count"] >= 75
    assert report["compressed_effective_rank"] < report["raw_writes_count"]
    assert report["compressed_effective_rank"] <= 38
    assert report["rank_reduction_pct"] > 45.0
    assert report["recall_error_fro"] < 1e-11
    assert report["core_drift_fro"] < 1e-11
    assert fw_stats["d_in"] == 128
    assert exp_info["cortical_expansion_triggered"] is False


def test_bicameral_explorer_skeptic_universal_bivariate_laws_and_zero_hardcoding(
    tmp_path: pathlib.Path,
) -> None:
    bicam_src = (REPO_ROOT / "src" / "dreamland" / "bicameral.py").read_text(encoding="utf-8")
    for forbidden in (
        "M_hankel5_gen4(n) == G4_accum_gen3(n + 2)",
        "U_casorati_dim(d, n) == U_turan2(d, n)",
        "R_biv_shift_div(d, n) == U_simplex(d - 2, n + 1)",
        "(d == 3) or (n == 1)",
        "ISO_tri_silicon_env(n) == (1 if (n <= 3) else 0)",
    ):
        assert forbidden not in bicam_src, f"Hardcoded v3.3 theorem {forbidden!r} found in bicameral.py"
    assert "DODGSON_CONDENSE_5X5" in FOURTH_GEN_COMBINATORS
    assert "BIVARIATE_LATTICE_LIFT" in FOURTH_GEN_COMBINATORS

    jdir = _copy_v32_prefix_journals(tmp_path / "v32_bicam", count=165)
    daemon = IncubationDaemon.boot_from_journals(jdir, seed=42)
    bridge = AssociativeContextBridge.from_journals(
        jdir,
        library=daemon.library,
        tabu_entries=daemon.ledger.tabu_entries,
        d_in=128,
        d_core=12,
        seed=42,
    )
    engine = BicameralDreamEngine()
    assert isinstance(engine.explorer, ExplorerHemisphere)
    assert isinstance(engine.skeptic, SkepticHemisphere)
    assert isinstance(engine.synthesizer, IsomorphismSynthesizer)

    ep1 = engine.execute_epoch(
        epoch=1,
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        bridge=bridge,
    )
    assert ep1["operator"].generation == 4
    assert len(ep1["refutations"]) == 2
    assert ep1["dialogue"]["unmined_tombstones"] == 0
    assert ep1["theorems"][0].mutant_kill_ratio == 1.0

    ep2 = engine.execute_epoch(
        epoch=2,
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        bridge=bridge,
    )
    assert len(ep2["refutations"]) == 2
    assert len(ep2["theorems"]) == 2
    for thm in ep2["theorems"]:
        assert thm.falsifier_probes_checked >= 127
        assert thm.mutant_kill_ratio == 1.0
        assert "d" in thm.precondition_expr

    # Ensure ENR == 1.0000 even when prompt mentions backticked prose tuple `(d, n)`
    audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
        {"objective": "Synthesize universal bivariate `(d, n)` laws with zero equation leakage."},
        [*ep1["theorems"], *ep2["theorems"]],
    )
    assert audit["prompt_leakage_audit_passed"] is True
    assert audit["mean_enr"] == 1.0


def test_drp_v33_bicameral_isomorphism_200_entry_chronicles_wadr_recovery_and_bus_uplink(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    repo_merkle_journal: Any,
    repo_hippocampus_bridge: Any,
) -> None:
    # 1. Verify committed v3.3 AUTONOMY_SCORECARD.md & >=200-entry Merkle Chronicles
    sc_file = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    assert sc_file.exists()
    sc_text = sc_file.read_text(encoding="utf-8")
    assert all(
        tok in sc_text
        for tok in (
            "v3.3",
            "CONJ-AUTO-26",
            "CONJ-AUTO-31",
            "MOP_15_DODGSON_5X5_HYPERDETERMINANT",
            "ISO-ALG-TO-SILICON-01",
        )
    )

    eng = repo_merkle_journal
    assert eng.verify_merkle_chain() is True
    assert len(eng.entries) >= 200
    v33_entries = eng.export_cycle_entries("CYCLE-V3.3-BICAMERAL-ISOMORPHISM")
    assert len(v33_entries) >= 30
    assert {e["volume_id"] for e in v33_entries} == set(JOURNAL_VOLUME_SPECS.keys())
    plans = {p.plan_id: p.status for p in eng.get_horizon_plans()}
    assert plans["PLAN-30_FIFTH_ORDER_5X5_HANKEL_CROSS_MODAL_ADHESION_FRONTIER"] == "FULFILLED"
    assert plans["PLAN-35_SIXTH_ORDER_6X6_MULTIVARIATE_SPECTRAL_FRONTIER"] in {"PROPOSED", "FULFILLED"}

    rehydrated_lib = repo_hippocampus_bridge.library
    rehydrated_thms = repo_hippocampus_bridge.theorems
    assert "U_simplex" in rehydrated_lib
    assert "M_hankel5_gen4" in rehydrated_lib
    assert "ISO_tri_silicon_env" in rehydrated_lib
    assert {t.theorem_id for t in rehydrated_thms} >= {
        f"CONJ-AUTO-{i:02d}" for i in range(1, 32)
    }

    # 2. Verify DRP/3.3 bus multiplexer round-trip on isolated 165-entry v3.2 prefix
    bus_jdir = _copy_v32_prefix_journals(tmp_path / "bus_v33", count=165)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-999-BICAMERAL-V33"
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/3.3 bicameral isomorphism test",
            "objective": "Verify DRP/3.3 uplink contract with universal bivariate (d, n) laws and zero leakage.",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/3.3-BICAMERAL-ISOMORPHISM-MULTIPLEX",
                    "base_commit_sha": "08243665866fffefeb7c229f2a979369e8d33b10",
                    "uplink_contract": "metrics.drp_uplink",
                }
            },
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_bicameral_v33_downlink(
        wo_id,
        journals_dir=bus_jdir,
        epochs=5,
        interval_ms=0.0,
        scorecard_path=tmp_path / "bus_v33_sc.md",
        prior_scorecard_path=sc_file,
        expected_generation=gen,
        pytest_summary={"passed": 105, "failed": 0, "duration_s": 90.0},
    )
    for req_key in REQUIRED_DRP33_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="08243665866fffefeb7c229f2a979369e8d33b10",
        summary="Verified DRP/3.3 bicameral isomorphism uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    mb = uplink["autonomy_scorecard"]["metric_breakdown"]
    assert mb["ENR"] == 1.0
    assert mb["H_free"] == 20
    assert mb["WADR"] >= 0.90
    assert mb["A_dreamland"] >= 0.90
    assert uplink["wadr_healing_report"]["healed"] is True
    assert uplink["cross_modal_isomorphism_report"]["isomorphism_verified"] is True
    assert uplink["sleep_rank_consolidation_report"]["raw_writes_count"] >= 75
    assert uplink["sleep_rank_consolidation_report"]["compressed_effective_rank"] < uplink["sleep_rank_consolidation_report"]["raw_writes_count"]
    assert uplink["sleep_rank_consolidation_report"]["recall_error_fro"] < 1e-11
    assert uplink["sleep_rank_consolidation_report"]["core_drift_fro"] < 1e-11
    assert len(uplink["gen4_operators"]) == 3

    # 3. Verify CLI heartbeat --bicameral --json smoke test (in-process)
    from dreamland.cli import main as cli_main

    cli_jdir = _copy_v32_prefix_journals(tmp_path / "cli_v33", count=165)
    cli_sc = tmp_path / "cli_v33_sc.md"
    capsys.readouterr()
    rc = cli_main([
        "heartbeat",
        "--bicameral",
        "--epochs",
        "5",
        "--interval-ms",
        "0",
        "--journals-dir",
        str(cli_jdir),
        "--scorecard-out",
        str(cli_sc),
        "--prior-scorecard",
        str(sc_file),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/3.3-BICAMERAL-ISOMORPHISM-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert parsed["autonomy_scorecard"]["metric_breakdown"]["WADR"] >= 0.90
    assert parsed["autonomy_scorecard"]["metric_breakdown"]["A_dreamland"] >= 0.90
    assert cli_sc.exists()


# ===========================================================================
# 18. Project Dreamland v4.0 — Epistemic Hippocampus (WO-GRA-DRM-012)
# ===========================================================================


def _copy_v33_prefix_journals(dest_dir: pathlib.Path, count: int = 201) -> pathlib.Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = [ln for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= count
    (dest_dir / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    return dest_dir


def test_epistemic_taste_evaluator_ranks_unifying_laws_above_1d_corollaries_and_prunes_trivialities(
    repo_hippocampus_bridge: Any,
) -> None:
    v33_thms = [t for t in repo_hippocampus_bridge.theorems if int(t.theorem_id.split("-")[-1]) <= 31]
    assert len(v33_thms) == 31

    evaluator = EpistemicTasteEvaluator()
    report = evaluator.build_taste_report(v33_thms, repo_hippocampus_bridge.library, top_n=31, bottom_n=6)
    top_ids = report["retroactive_v33_top_ids"]
    bottom_rows = report["lowest_ranked_corollaries"]

    # Unifying laws (CONJ-AUTO-27/28/29/31) must dominate the top tier above narrow 1D corollaries
    assert set(["CONJ-AUTO-27", "CONJ-AUTO-28", "CONJ-AUTO-29", "CONJ-AUTO-31"]).issubset(set(top_ids[:6]))
    assert report["taste_rank_correlation_with_svd_collapse"]["pearson_r"] > 0.50

    ranked_map = {r["theorem_id"]: r for r in report["top_ranked_theorems"]}
    unifying_mean = sum(ranked_map[tid]["epistemic_taste_score"] for tid in ("CONJ-AUTO-27", "CONJ-AUTO-28", "CONJ-AUTO-29", "CONJ-AUTO-31")) / 4.0
    bottom_mean = sum(r["epistemic_taste_score"] for r in bottom_rows) / len(bottom_rows)
    assert unifying_mean > bottom_mean

    # Low-taste tautology / duplicate candidates get Delta_r_SVD == 0 and are flagged pruned
    pruned_zero = evaluator.evaluate_candidate_for_pruning(
        candidate_id="PROBE_ZERO_ADD",
        concept_level_expr="C_tri(n) + 0 == C_tri(n)",
        mutants_killed=2,
        mutants_total=3,
        falsifier_probes_checked=127,
        library=repo_hippocampus_bridge.library,
        existing_theorems=v33_thms,
    )
    assert pruned_zero["delta_r_svd"] == 0.0
    assert pruned_zero["status"] == "PRUNED_LOW_EPISTEMIC_TASTE"


def test_gen5_6x6_trivariate_order_shift_and_dynamical_phase_flow_zero_hardcoding(tmp_path: pathlib.Path) -> None:
    hippo_src = (REPO_ROOT / "src" / "dreamland" / "hippocampus.py").read_text(encoding="utf-8")
    for forbidden in (
        "M_hankel6_gen5(n) == G5_accum_gen4(n + 3)",
        "U_hankel_order(m, d, n) == (1 if (d == m - 1) else U_simplex(d, n + m - 3))",
        "M_casorati_g5_accum(n) == G5_h2_accum(n)",
        "DYN_flow2_H(q, p) == DYN_hamiltonian(q, p)",
        "DYN_wedge_step(q1, p1, q2, p2) == q1 * p2 - p1 * q2",
        "DYN_phase_gate(q, p) == (1 if ((C_branch_cliff(DYN_hamiltonian(q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0)",
    ):
        assert forbidden not in hippo_src, f"Hardcoded v4.0 theorem {forbidden!r} found in hippocampus.py"

    assert len(FIFTH_GEN_COMBINATORS) >= 4
    jdir = _copy_v33_prefix_journals(tmp_path / "v40_zero_hc", count=201)
    daemon = IncubationDaemon.boot_from_journals(jdir, seed=42)
    synth = HippocampusDreamSynthesizer()
    bridge = AssociativeContextBridge.from_journals(
        jdir,
        library=daemon.library,
        d_in=128,
        d_core=12,
        seed=42,
    )
    probe = EndogenousSiliconProbe()
    mem_meas = probe.measure_memory_hierarchy_ns(batch_loads=4096, trials=2, seed=43)
    br_meas = probe.measure_branch_predictor_entropy_ns(num_queries=8192, trials=2, seed=543)
    vib_burst = VibrationTolerantPFO().sample_vibrating_silicon_stream(
        scales=(1, 2, 4, 8, 12, 16),
        sweeps=2,
        ops_per_unit=256,
        interoceptor=SiliconInteroceptor(d_in=128, d_core=12),
        seed=943,
    )
    silicon_samples = [
        {
            **mem_meas,
            "branch_entropy_profile": br_meas["branch_entropy_profile"],
            "vibration_sweep_ns": list(vib_burst["vibration_sweep_ns"]),
        }
    ]
    kappa_live = max(
        3,
        min(7, int(round(float(mem_meas.get("dram_to_l1_ratio", 2.0)) + float(br_meas.get("random_to_predictable_ratio", 2.0))))),
    )

    all_new_thms = []
    op_ids = []
    for ep in range(1, 6):
        out = synth.execute_epoch(
            epoch=ep,
            library=daemon.library,
            governor=daemon.governor,
            ledger=daemon.ledger,
            theorems=daemon.endogenous_theorems,
            bridge=bridge,
            silicon_samples=silicon_samples,
            kappa_sil=kappa_live,
        )
        op_ids.append(out["operator"].operator_id)
        assert out["operator"].generation == 5
        assert out["dialogue"]["unmined_tombstones"] == 0
        for thm in out["theorems"]:
            assert thm.mutant_kill_ratio == 1.0
            assert thm.falsifier_probes_checked >= 127
            all_new_thms.append(thm)

    assert len(op_ids) == 5
    assert op_ids[0] == "MOP_18_DODGSON_6X6_HYPERDETERMINANT"
    assert len(all_new_thms) == 6
    assert any("U_hankel_order" in t.concept_level_expr for t in all_new_thms)
    assert any("DYN_flow2_H" in t.concept_level_expr for t in all_new_thms)
    assert any("DYN_wedge_step" in t.concept_level_expr for t in all_new_thms)

    # Prompt-non-leakage check against live v4.0 work order JSON when staged locally
    wo_tmp = pathlib.Path("/tmp/wo_gra_drm_012.json")
    if wo_tmp.exists():
        audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
            strict_json_loads(wo_tmp.read_text(encoding="utf-8")),
            [t.to_dict() for t in all_new_thms],
        )
        assert audit["mean_enr"] == 1.0
        assert audit["prompt_leakage_audit_passed"] is True


def test_epistemic_hippocampus_bridge_svd_wake_capsule_chronos_decay_and_wake_brief_cli(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    jdir = REPO_ROOT / "docs" / "dreamland" / "journals"
    bridge = EpistemicHippocampusBridge.from_journals(jdir, d_in=128, d_core=12, principal_subspace_dim=40, seed=42)
    cap_path = tmp_path / "cap.json"
    brf_path = tmp_path / "brief.md"
    cap = bridge.emit_wake_capsule(
        "6x6 multivariate symplectic phase conservation silicon cliffs",
        elapsed_hours=6.0,
        top_k=5,
        capsule_path=cap_path,
        brief_path=brf_path,
    )
    assert isinstance(WakeIntuitionCapsule(**cap), WakeIntuitionCapsule)
    assert cap_path.exists() and brf_path.exists()
    sv = cap["svd_core_telemetry"]
    assert sv["d_in"] == 128
    assert sv["raw_writes_count"] >= 130
    assert sv["rank_reduction_pct"] >= 60.0
    assert sv["recall_error_fro"] < 1e-11
    assert sv["core_drift_fro"] < 1e-11
    assert sv["core_subspace_leakage_l2"] < 1e-12
    assert len(cap["taste_weighted_analogies"]) == 5
    assert len(cap["applicable_meta_operators"]) == 5
    assert len(cap["scar_tissue_traps_to_avoid"]) >= 3

    # Chronos OU variance inflation check: deductive stays flat, volatile inflates over silence
    intervals = {c["belief_id"]: c for c in cap["chronos_belief_uncertainty_intervals"]}
    assert intervals["BEL-01_DEDUCTIVE_THEOREMS"]["sigma2_at_wake"] == intervals["BEL-01_DEDUCTIVE_THEOREMS"]["sigma2_post_calibration"]
    assert intervals["BEL-03_VOLATILE_HOST_TIMING"]["sigma2_at_wake"] > intervals["BEL-02_SILICON_CLIFF_CALIBRATION"]["sigma2_at_wake"]
    assert intervals["BEL-03_VOLATILE_HOST_TIMING"]["recalibration_recommended"] is True

    # CLI smoke test: dreamland.cli wake-brief --json
    from dreamland.cli import main as cli_main

    cli_cap = tmp_path / "cli_cap.json"
    cli_brf = tmp_path / "cli_brf.md"
    capsys.readouterr()
    rc = cli_main([
        "wake-brief",
        "--journals-dir",
        str(jdir),
        "--query",
        "trivariate order hankel dodgson",
        "--elapsed-hours",
        "8.0",
        "--capsule-out",
        str(cli_cap),
        "--brief-out",
        str(cli_brf),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["schema"] == "goldrater.dreamland.wake_intuition_capsule.v1"
    assert len(parsed["capsule_sha256"]) == 64
    assert cli_cap.exists() and cli_brf.exists()


def test_drp_v40_epistemic_hippocampus_225_entry_chronicles_and_bus_uplink(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    repo_merkle_journal: Any,
    repo_hippocampus_bridge: Any,
) -> None:
    # 1. Verify committed Cycle v4.0 artifacts and >= 225-entry Merkle-chained Chronicles
    journal = repo_merkle_journal
    assert journal.verify_merkle_chain() is True
    assert len(journal.entries) >= 225

    t_ids = {t.theorem_id for t in repo_hippocampus_bridge.theorems}
    for k in range(1, 38):
        assert f"CONJ-AUTO-{k:02d}" in t_ids

    plans = {p.plan_id: p.status for p in journal.get_horizon_plans()}
    assert plans["PLAN-35_SIXTH_ORDER_6X6_MULTIVARIATE_SPECTRAL_FRONTIER"] == "FULFILLED"
    assert plans["PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK"] in {"PROPOSED", "FULFILLED"}

    cap_file = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"
    brf_file = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_BRIEF.md"
    sc_file = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    assert cap_file.exists() and brf_file.exists() and sc_file.exists()
    cap_doc = strict_json_loads(cap_file.read_text(encoding="utf-8"))
    assert cap_doc["journal_merkle_head_sha256"] == journal.entries[-1].entry_sha256
    assert cap_doc["svd_core_telemetry"]["raw_writes_count"] >= 130
    assert cap_doc["svd_core_telemetry"]["rank_reduction_pct"] >= 60.0
    assert cap_doc["svd_core_telemetry"]["core_drift_fro"] < 1e-11
    sc_text = sc_file.read_text(encoding="utf-8")
    assert "v4.0" in sc_text

    # 2. Verify DRPBusMultiplexer.run_hippocampus_v40_downlink on isolated 201-entry v3.3 prefix
    bus_jdir = _copy_v33_prefix_journals(tmp_path / "bus_v40", count=201)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-012-TEST"
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/4.0 epistemic hippocampus test",
            "objective": "Verify DRP/4.0 uplink contract with earned taste, Gen-5 6x6 laws, and SVD wake capsule.",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/4.0-EPISTEMIC-HIPPOCAMPUS-MULTIPLEX",
                    "base_commit_sha": "062561bbe82a35868a565173b5dea9abcbf0bf40",
                    "uplink_contract": "metrics.drp_uplink",
                    "cycle_id": "CYCLE-V4.0-TEST",
                    "target_horizon_plan_id": "PLAN-35_SIXTH_ORDER_6X6_MULTIVARIATE_SPECTRAL_FRONTIER",
                }
            },
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_hippocampus_v40_downlink(
        wo_id,
        journals_dir=bus_jdir,
        epochs=5,
        interval_ms=0.0,
        scorecard_path=tmp_path / "bus_v40_sc.md",
        capsule_path=tmp_path / "bus_v40_cap.json",
        brief_path=tmp_path / "bus_v40_brf.md",
        expected_generation=gen,
        pytest_summary={"passed": 109, "failed": 0, "duration_s": 110.0},
    )
    for req_key in REQUIRED_DRP40_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="062561bbe82a35868a565173b5dea9abcbf0bf40",
        summary="Verified DRP/4.0 epistemic hippocampus uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    mb = uplink["autonomy_scorecard"]["metric_breakdown"]
    assert mb["ENR"] == 1.0
    assert mb["H_free"] == 25
    assert mb["WADR"] >= 0.90
    assert mb["A_dreamland"] >= 0.93
    assert len(uplink["gen5_operators"]) == 5
    assert len(uplink["multivariate_and_dynamical_theorems"]) >= 2
    assert uplink["epistemic_taste_report"]["taste_rank_correlation_with_svd_collapse"]["pearson_r"] > 0.50
    sr = uplink["sleep_rank_consolidation_report"]
    assert sr["raw_writes_count"] >= 130
    assert sr["rank_reduction_pct"] >= 60.0
    assert sr["recall_error_fro"] < 1e-11
    assert sr["core_drift_fro"] < 1e-11

    # 3. Verify CLI heartbeat --hippocampus --json smoke test
    from dreamland.cli import main as cli_main

    cli_jdir = _copy_v33_prefix_journals(tmp_path / "cli_v40", count=201)
    cli_sc = tmp_path / "cli_v40_sc.md"
    cli_cap = tmp_path / "cli_v40_cap.json"
    cli_brf = tmp_path / "cli_v40_brf.md"
    capsys.readouterr()
    rc = cli_main([
        "heartbeat",
        "--hippocampus",
        "--epochs",
        "5",
        "--interval-ms",
        "0",
        "--journals-dir",
        str(cli_jdir),
        "--scorecard-out",
        str(cli_sc),
        "--capsule-out",
        str(cli_cap),
        "--brief-out",
        str(cli_brf),
        "--cycle-id",
        "CYCLE-V4.0-TEST",
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/4.0-EPISTEMIC-HIPPOCAMPUS-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert parsed["journal_manifest"]["total_entries"] >= 225
    assert parsed["autonomy_scorecard"]["metric_breakdown"]["A_dreamland"] >= 0.93
    assert cli_sc.exists() and cli_cap.exists() and cli_brf.exists()


# ===========================================================================
# 19. Project Dreamland v4.1 — Closed-Loop Wake Transfer (WO-GRA-DRM-013)
# ===========================================================================


def _copy_v40_prefix_journals(dest_dir: pathlib.Path, count: int = 235) -> pathlib.Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = [ln for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= count
    (dest_dir / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    return dest_dir


def test_chronos_recalibration_reflex_precision_fusion_and_capsule_hash_chain(tmp_path: pathlib.Path) -> None:
    jdir = _copy_v40_prefix_journals(tmp_path / "recal_j", count=235)
    bridge = EpistemicHippocampusBridge.from_journals(jdir, d_in=128, d_core=12, principal_subspace_dim=40, seed=42)
    stale_cap = bridge.emit_wake_capsule(
        "6x6 multivariate symplectic phase conservation silicon cliffs",
        elapsed_hours=6.0,
        top_k=5,
    )
    b3_stale = next(r for r in stale_cap["chronos_belief_uncertainty_intervals"] if r["belief_id"] == "BEL-03_VOLATILE_HOST_TIMING")
    assert b3_stale["recalibration_recommended"] is True
    assert b3_stale["sigma2_at_wake"] > 0.90

    recal = ChronosRecalibrationReflex().recalibrate(prior_capsule=stale_cap, seed=42)
    rep = recal["report"]
    assert rep["recalibration_triggered"] is True
    assert rep["hardware_spend_usd"] == 0.0
    assert "BEL-03_VOLATILE_HOST_TIMING" in rep["triggered_belief_ids"]
    assert rep["bel03_sigma2_after"] < 0.15
    assert rep["bel03_sigma2_after"] < rep["bel03_sigma2_before"]
    assert rep["bel03_recalibration_recommended_after"] is False
    assert 0.0 < rep["kalman_gain"] < 1.0

    chained_cap = bridge.emit_wake_capsule(
        "conservative dissipative Lyapunov wake transfer",
        elapsed_hours=6.0,
        prev_capsule_sha256=rep["prev_capsule_sha256"],
        posterior_sigma2_overrides=recal["posterior_sigma2_overrides"],
    )
    assert chained_cap["prev_capsule_sha256"] == stale_cap["capsule_sha256"]
    assert chained_cap["capsule_sha256"] != stale_cap["capsule_sha256"]
    b3_fresh = next(r for r in chained_cap["chronos_belief_uncertainty_intervals"] if r["belief_id"] == "BEL-03_VOLATILE_HOST_TIMING")
    assert b3_fresh["recalibration_recommended"] is False
    assert b3_fresh["sigma2_at_wake"] == rep["bel03_sigma2_after"]


def test_wake_transfer_benchmark_amnesiac_vs_hippocampus_coupled_plan40(tmp_path: pathlib.Path) -> None:
    jdir = _copy_v40_prefix_journals(tmp_path / "wt_bench_j", count=235)
    daemon = IncubationDaemon.boot_from_journals(jdir, seed=42)
    bridge = EpistemicHippocampusBridge.from_journals(
        jdir,
        library=daemon.library,
        theorems=daemon.endogenous_theorems,
        d_in=128,
        d_core=12,
        principal_subspace_dim=40,
        seed=42,
    )
    recal = ChronosRecalibrationReflex().recalibrate(fallback_bridge=bridge, seed=42)
    bm_out = tmp_path / "WAKE_TRANSFER_BENCHMARK.md"
    report = WakeTransferBenchmark().run_benchmark(
        library=daemon.library,
        bridge=bridge,
        prev_capsule_sha256=recal["report"]["prev_capsule_sha256"],
        posterior_sigma2_overrides=recal["posterior_sigma2_overrides"],
        live_vib_ns=recal["silicon_sample"]["vibration_sweep_ns"],
        benchmark_out=bm_out,
    )
    assert report["episodes_tested"] >= 6
    assert report["amnesiac_trap_rate"] > 0.50
    assert report["hippocampal_repeat_scar_rate"] == 0.0
    assert report["first_attempt_trap_avoidance_rate"] == 1.0
    assert report["trials_speedup_ratio"] > 1.5
    assert report["alpha_wealth_delta"] > 0.0
    assert isinstance(StatelessAmnesiacSolver(), StatelessAmnesiacSolver)
    assert isinstance(HippocampusCoupledSolver(), HippocampusCoupledSolver)
    assert bm_out.exists()
    assert "PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK" in bm_out.read_text(encoding="utf-8")


def test_gen6_conservative_vs_dissipative_phase_dynamics_zero_hardcoding(tmp_path: pathlib.Path) -> None:
    wt_src = (REPO_ROOT / "src" / "dreamland" / "wake_transfer.py").read_text(encoding="utf-8")
    for forbidden in (
        "G6_lyapunov_step1(lam, q, p) == lam * G6_lyapunov_H(lam, q, p)",
        "G6_lyapunov_step2(lam, q, p) == (lam ** 2) * G6_lyapunov_H(lam, q, p)",
        "G6_wedge_flow(lam, q1, p1, q2, p2) == lam * (q1 * p2 - p1 * q2)",
        "G6_regime_class(lam, mu, q, p) == (-1 if (lam < mu) else (0 if (lam == mu) else 1))",
        "G6_lyapunov_drift(lam, q, p) == (lam - 1) * G6_lyapunov_H(lam, q, p)",
    ):
        assert forbidden not in wt_src, f"Hardcoded v4.1 theorem {forbidden!r} found in wake_transfer.py"

    assert len(SIXTH_GEN_COMBINATORS) >= 7
    jdir = _copy_v40_prefix_journals(tmp_path / "g6_zero_hc", count=235)
    daemon = IncubationDaemon.boot_from_journals(jdir, seed=42)
    bridge = AssociativeContextBridge.from_journals(jdir, library=daemon.library, d_in=128, d_core=12, seed=42)
    synth = Gen6DynamicalRegimeSynthesizer()

    all_new_thms = []
    op_ids = []
    for ep in range(1, 6):
        out = synth.execute_epoch(
            epoch=ep,
            library=daemon.library,
            governor=daemon.governor,
            ledger=daemon.ledger,
            theorems=daemon.endogenous_theorems,
            bridge=bridge,
        )
        assert out["operator"].generation == 6
        assert out["dialogue"]["unmined_tombstones"] == 0
        op_ids.append(out["operator"].operator_id)
        for thm in out["theorems"]:
            assert thm.mutant_kill_ratio == 1.0
            assert thm.falsifier_probes_checked >= 127
            all_new_thms.append(thm)

    assert len(op_ids) == 5
    assert len(all_new_thms) == 6
    assert any("G6_regime_class" in t.concept_level_expr for t in all_new_thms)
    assert any("G6_lyapunov_drift" in t.concept_level_expr for t in all_new_thms)

    wo_tmp = pathlib.Path("/tmp/wo_gra_drm_013.json")
    if wo_tmp.exists():
        audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
            strict_json_loads(wo_tmp.read_text(encoding="utf-8")),
            [t.to_dict() for t in all_new_thms],
        )
        assert audit["mean_enr"] == 1.0
        assert audit["prompt_leakage_audit_passed"] is True


def test_drp_v41_closed_loop_wake_transfer_svd_240_writes_and_bus_uplink(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    repo_merkle_journal: Any,
    repo_hippocampus_bridge: Any,
) -> None:
    # 1. Verify committed v4.1 artifacts, chained capsule, and >= 250-entry Merkle Chronicles
    journal = repo_merkle_journal
    assert journal.verify_merkle_chain() is True
    assert len(journal.entries) >= 250

    t_ids = {t.theorem_id for t in repo_hippocampus_bridge.theorems}
    for k in range(1, 44):
        assert f"CONJ-AUTO-{k:02d}" in t_ids

    plans = {p.plan_id: p.status for p in journal.get_horizon_plans()}
    assert plans["PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK"] == "FULFILLED"
    assert plans["PLAN-46_CONTINUOUS_MULTI_SESSION_SLEEP_DAEMON"] in {"PROPOSED", "FULFILLED"}

    cap_file = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"
    brf_file = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_BRIEF.md"
    bm_file = REPO_ROOT / "docs" / "dreamland" / "WAKE_TRANSFER_BENCHMARK.md"
    sc_file = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    assert cap_file.exists() and brf_file.exists() and bm_file.exists() and sc_file.exists()

    cap_doc = strict_json_loads(cap_file.read_text(encoding="utf-8"))
    prev_sha = str(cap_doc["prev_capsule_sha256"])
    assert re.fullmatch(r"[0-9a-f]{64}", prev_sha)
    assert prev_sha != "0" * 64
    assert prev_sha != cap_doc["capsule_sha256"]
    assert cap_doc["journal_merkle_head_sha256"] == journal.entries[-1].entry_sha256
    b3_cap = next(r for r in cap_doc["chronos_belief_uncertainty_intervals"] if r["belief_id"] == "BEL-03_VOLATILE_HOST_TIMING")
    assert b3_cap["recalibration_recommended"] is False
    assert b3_cap["sigma2_at_wake"] < 0.15
    sv = cap_doc["svd_core_telemetry"]
    assert sv["raw_writes_count"] >= 240
    assert sv["compressed_effective_rank"] <= 64
    assert sv["rank_reduction_pct"] >= 78.0
    assert sv["core_drift_fro"] < 1e-11
    assert sv["recall_error_fro"] < 1e-11
    assert "v4.1" in sc_file.read_text(encoding="utf-8")

    # 2. Verify DRPBusMultiplexer.run_wake_transfer_v41_downlink on isolated 235-entry v4.0 prefix
    bus_jdir = _copy_v40_prefix_journals(tmp_path / "bus_v41", count=235)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-013-TEST"
    pub = svc.publish_work_order(
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "title": "DRP/4.1 closed-loop wake transfer test",
            "objective": "Verify DRP/4.1 Chronos recalibration, PLAN-40 benchmark, Gen-6 dynamics, and SVD rank <= 48.",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/4.1-CLOSED-LOOP-WAKE-TRANSFER-MULTIPLEX",
                    "base_commit_sha": "a6e2ecc9589024d16fb7c4f3fd8cf170bdf82be4",
                    "uplink_contract": "metrics.drp_uplink",
                }
            },
        }
    )
    gen = pub["generation"]
    bus = DRPBusMultiplexer(store)
    packet = bus.run_wake_transfer_v41_downlink(
        wo_id,
        journals_dir=bus_jdir,
        epochs=5,
        interval_ms=0.0,
        scorecard_path=tmp_path / "bus_v41_sc.md",
        capsule_path=tmp_path / "bus_v41_cap.json",
        brief_path=tmp_path / "bus_v41_brf.md",
        benchmark_path=tmp_path / "bus_v41_bm.md",
        expected_generation=gen,
        pytest_summary={"passed": 113, "failed": 0, "duration_s": 140.0},
    )
    for req_key in REQUIRED_DRP41_UPLINK_KEYS:
        assert req_key in packet

    done = bus.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="a6e2ecc9589024d16fb7c4f3fd8cf170bdf82be4",
        summary="Verified DRP/4.1 closed-loop wake transfer uplink.",
        awakening_packet=packet,
        expected_generation=gen,
    )
    assert done["ok"] is True
    uplink = done["completion"]["metrics"]["drp_uplink"]
    scrub_payload(uplink)
    mb = uplink["autonomy_scorecard"]["metric_breakdown"]
    assert mb["ENR"] == 1.0
    assert mb["H_free"] == 30
    assert mb["A_dreamland"] >= 0.95
    assert uplink["chronos_recalibration_report"]["bel03_recalibration_recommended_after"] is False
    assert uplink["wake_transfer_benchmark_report"]["hippocampal_repeat_scar_rate"] == 0.0
    assert uplink["wake_transfer_benchmark_report"]["amnesiac_trap_rate"] > 0.50
    assert len(uplink["gen6_operators"]) == 5
    assert len(uplink["dynamical_regime_theorems"]) >= 4
    sr = uplink["sleep_rank_consolidation_report"]
    assert sr["raw_writes_count"] >= 240
    assert sr["compressed_effective_rank"] <= 48
    assert sr["rank_reduction_pct"] >= 78.0
    assert sr["recall_error_fro"] < 1e-11
    assert sr["core_drift_fro"] < 1e-11

    # 3. Verify CLI heartbeat --wake-transfer --json smoke test
    from dreamland.cli import main as cli_main

    cli_jdir = _copy_v40_prefix_journals(tmp_path / "cli_v41", count=235)
    cli_sc = tmp_path / "cli_v41_sc.md"
    cli_cap = tmp_path / "cli_v41_cap.json"
    cli_brf = tmp_path / "cli_v41_brf.md"
    cli_bm = tmp_path / "cli_v41_bm.md"
    capsys.readouterr()
    rc = cli_main([
        "heartbeat",
        "--wake-transfer",
        "--epochs",
        "5",
        "--interval-ms",
        "0",
        "--journals-dir",
        str(cli_jdir),
        "--scorecard-out",
        str(cli_sc),
        "--capsule-out",
        str(cli_cap),
        "--brief-out",
        str(cli_brf),
        "--benchmark-out",
        str(cli_bm),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"] == "DRP/4.1-CLOSED-LOOP-WAKE-TRANSFER-MULTIPLEX"
    assert parsed["journal_manifest"]["merkle_verified"] is True
    assert parsed["journal_manifest"]["total_entries"] >= 250
    assert parsed["autonomy_scorecard"]["metric_breakdown"]["A_dreamland"] >= 0.95
    assert cli_sc.exists() and cli_cap.exists() and cli_brf.exists() and cli_bm.exists()


# ---------------------------------------------------------------------------
# 20. Dreamland v4.2 — SIMD AST Vectorizer, DRP/5.0 Delta Relay & Gen-7 CLI
# ---------------------------------------------------------------------------


def _copy_v41_prefix_journals(dest_dir: pathlib.Path, count: int = 265) -> pathlib.Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = [ln for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= count
    (dest_dir / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    return dest_dir


def test_vectorized_ast_compiler_simd_int64_overflow_fallback_and_parity(
    repo_hippocampus_bridge: Any,
) -> None:
    from dreamland.ast_mdl import generate_ast_mutants, safe_eval_ast, validate_and_parse
    from dreamland.simd_ast import VectorizedASTCompiler

    compiler = VectorizedASTCompiler()
    # 1. Fast np.int64 SIMD path under 2**62
    fast_res = compiler.verify_parity_against_safe_eval(
        "n * (n + 1) // 2",
        [{"n": x} for x in range(0, 64)],
    )
    assert fast_res["mode"] == "simd_int64"
    assert fast_res["overflow_fallback"] is False
    assert fast_res["bit_exact"] is True
    assert fast_res["mismatches"] == 0

    # 2. Automatic arbitrary-precision object_bigint fallback above 2**62
    ovf_res = compiler.verify_parity_against_safe_eval(
        "(n ** 8) * (n ** 8)",
        [{"n": 0}, {"n": 1}, {"n": 16}, {"n": 127}, {"n": 255}],
    )
    assert ovf_res["mode"] == "object_bigint"
    assert ovf_res["overflow_fallback"] is True
    assert ovf_res["bit_exact"] is True
    assert ovf_res["mismatches"] == 0

    # 3. Guarded IfExp div-by-zero parity & unguarded ZeroDivisionError parity
    guarded = compiler.verify_parity_against_safe_eval(
        "100 // n if n != 0 else -7",
        [{"n": 0}, {"n": 1}, {"n": 3}, {"n": -4}],
    )
    assert guarded["bit_exact"] is True
    assert compiler.eval_batch("100 // n if n != 0 else -7", [{"n": 0}, {"n": 5}]) == [-7, 20]
    with pytest.raises(ZeroDivisionError):
        compiler.eval_batch("100 // n", [{"n": 0}, {"n": 2}])

    # 4. Bit-exact parity across committed CONJ-AUTO-01..46 theorems, high-degree concepts, & mutants
    lib = repo_hippocampus_bridge.library

    for cid in ("C_oct7", "M_hankel6_gen5"):
        if cid in lib:
            res_c = compiler.verify_parity_against_safe_eval(
                f"{cid}(n)",
                [{"n": x} for x in (1, 2, 5, 16, 40, 127)],
                concept_library=lib,
            )
            assert res_c["bit_exact"] is True, cid

    thm_by_id = {t.theorem_id: t for t in repo_hippocampus_bridge.theorems}
    for k in range(1, 47):
        tid = f"CONJ-AUTO-{k:02d}"
        assert tid in thm_by_id
        thm = thm_by_id[tid]
        tree = validate_and_parse(thm.concept_level_expr, concept_library=lib)
        free_vars = sorted(
            {
                node.id
                for node in ast.walk(tree)
                if isinstance(node, ast.Name) and node.id not in lib
            }
        )
        # Build small deterministic non-zero env samples covering every free variable
        sample_envs = [{v: val for v in free_vars} for val in (1, 2, 3)]
        pre_tree = validate_and_parse(thm.precondition_expr, concept_library=lib)
        valid_envs = [
            e
            for e in sample_envs
            if safe_eval_ast(pre_tree, e, concept_library=lib) != 0
        ]
        if not valid_envs:
            continue
        p_thm = compiler.verify_parity_against_safe_eval(tree, valid_envs, concept_library=lib)
        assert p_thm["bit_exact"] is True, tid
        for mut in generate_ast_mutants(tree)[:2]:
            try:
                ref_m = [safe_eval_ast(mut, e, concept_library=lib) for e in valid_envs]
            except ZeroDivisionError:
                with pytest.raises(ZeroDivisionError):
                    compiler.eval_batch(mut, valid_envs, concept_library=lib)
            else:
                simd_m = compiler.eval_batch(mut, valid_envs, concept_library=lib)
                assert simd_m == ref_m, tid


def test_drp50_split_plane_delta_envelope_lock_free_heartbeats_and_v42_epoch(
    tmp_path: pathlib.Path,
    repo_merkle_journal: Any,
    repo_hippocampus_bridge: Any,
) -> None:
    import hashlib

    from dreamland.bus_relay import (
        MAX_DRP50_INLINE_BYTES,
        MAX_REPO_API_MANIFEST_BYTES,
        DRPBusMultiplexer,
        validate_awakening_packet,
    )
    from dream_mcp.json_strict import strict_json_dumps
    from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
    from dream_mcp.store import InMemoryGcsStore

    # 1. Verify committed v4.2 Chronicles, chained capsule, and local sidecars mirror
    journal = repo_merkle_journal
    assert journal.verify_merkle_chain() is True
    assert len(journal.entries) >= 276

    t_ids = {t.theorem_id for t in repo_hippocampus_bridge.theorems}
    for k in range(1, 47):
        assert f"CONJ-AUTO-{k:02d}" in t_ids

    plans = {p.plan_id: p.status for p in journal.get_horizon_plans()}
    assert plans["PLAN-46_CONTINUOUS_MULTI_SESSION_SLEEP_DAEMON"] == "FULFILLED"
    assert plans["PLAN-47_CONTINUOUS_CLOUD_HIPPOCAMPUS_RECURRENCE"] in {"PROPOSED", "FULFILLED"}

    sidecars_dir = REPO_ROOT / "docs" / "dreamland" / "sidecars"
    for fname in ("latest_snapshot.json", "latest_capsule.json", "latest_svd_core.json"):
        s_path = sidecars_dir / fname
        assert s_path.exists(), s_path
        doc = strict_json_loads(s_path.read_text(encoding="utf-8"))
        assert isinstance(doc, dict)

    # 2. Run DRP/5.0 split-plane downlink on isolated 265-entry v4.1 prefix with lock-free heartbeats
    bus_jdir = _copy_v41_prefix_journals(tmp_path / "bus_v42", count=265)
    tmp_sidecars = tmp_path / "sidecars_v42"
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-014-TEST"
    wo_spec: dict[str, Any] = {
        "wo_id": wo_id,
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "DRP/5.0 split-plane delta relay test",
        "objective": "Verify <=24 KB inline delta envelope, sidecars, SIMD parity, and lock-free heartbeats.",
        "payload": {
            "drp_frame": {
                "protocol": "DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                "base_commit_sha": "df31c00e2879cafce6c1865cfc66bc6094f8a3b1",
                "uplink_contract": "metrics.drp_uplink",
            }
        },
    }
    wo_file = pathlib.Path("/tmp/wo_gra_drm_014.json")
    if wo_file.exists():
        loaded_wo = strict_json_loads(wo_file.read_text(encoding="utf-8"))
        wo_spec["objective"] = loaded_wo.get("objective", wo_spec["objective"])
        wo_spec["acceptance_criteria"] = loaded_wo.get("acceptance_criteria", [])

    pub = svc.publish_work_order(wo_spec)
    pub_gen = int(pub["generation"])

    mux = DRPBusMultiplexer(store)
    packet = mux.run_drp5_v42_downlink(
        wo_id,
        journals_dir=bus_jdir,
        sidecars_dir=tmp_sidecars,
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD_V42.md",
        prior_capsule_path=REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        capsule_path=tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE_V42.json",
        brief_path=tmp_path / "HIPPOCAMPUS_WAKE_BRIEF_V42.md",
        expected_generation=pub_gen,
        seed=42,
    )
    validated = validate_awakening_packet(packet)
    raw_len = len(strict_json_dumps(validated).encode("utf-8"))
    assert raw_len <= MAX_DRP50_INLINE_BYTES
    bct = validated["bus_compression_telemetry"]
    assert bct["drp5_inline_bytes"] == raw_len
    assert bct["reduction_pct"] >= 85.0
    man_len = len(strict_json_dumps(validated["repo_api_manifest"]).encode("utf-8"))
    assert man_len <= MAX_REPO_API_MANIFEST_BYTES
    assert validated["live_autonomy_score"]["ENR"] == 1.0
    assert validated["live_autonomy_score"]["prompt_leakage_audit_passed"] is True
    assert validated["simd_pytest_telemetry"]["overflow_fallback_verified"] is True
    assert validated["mcp_endpoint_telemetry"]["sample_query_leakage_l2"] < 1e-12

    # Confirm lock-free heartbeat wrote out-of-band WITHOUT mutating work order generation
    hb_doc, _ = store.read_json(f"work_orders/heartbeats/{wo_id}.json")
    assert hb_doc["status"] == "COMPLETED"
    assert hb_doc["sequence"] >= 3
    wo_after, gen_after = store.read_json(f"work_orders/{wo_id}.json")
    assert int(gen_after) == pub_gen
    assert wo_after["status"] == "PENDING"

    # Confirm sidecar SHA-256 digests match persisted objects
    for key in ("snapshot", "latest_capsule", "latest_svd_core"):
        uri = bct["sidecar_uris"][key]
        blob_path = uri.split("/", 3)[3]
        obj, _ = store.read_json(blob_path)
        digest = hashlib.sha256(strict_json_dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()
        assert digest == bct["sidecar_sha256s"][key]

    # Confirm atomic completion succeeds against original pub_gen
    done = mux.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="0" * 40,
        summary="DRP/5.0 offline integration verified",
        awakening_packet=validated,
        expected_generation=pub_gen,
    )
    assert done["status"] == "COMPLETED"


def test_cli_heartbeat_drp5_json_smoke(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dreamland.cli import main as cli_main

    cli_jdir = _copy_v41_prefix_journals(tmp_path / "cli_v42", count=265)
    cli_sidecars = tmp_path / "cli_sidecars"
    capsys.readouterr()
    rc = cli_main([
        "heartbeat",
        "--drp5",
        "--journals-dir",
        str(cli_jdir),
        "--sidecars-dir",
        str(cli_sidecars),
        "--scorecard-out",
        str(tmp_path / "SC_V42.md"),
        "--capsule-out",
        str(tmp_path / "CAP_V42.json"),
        "--brief-out",
        str(tmp_path / "BRF_V42.md"),
        "--prior-capsule",
        str(REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"),
        "--json",
    ])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "RuntimeWarning" not in captured.err
    parsed = strict_json_loads(captured.out)
    assert parsed["protocol"].startswith("DRP/5.0")
    assert parsed["merkle_transition"]["merkle_verified"] is True
    assert parsed["bus_compression_telemetry"]["drp5_inline_bytes"] <= 24576
    assert (cli_sidecars / "latest_svd_core.json").exists()
    assert (cli_sidecars / "latest_heartbeat.json").exists()


# ---------------------------------------------------------------------------
# 21. Project Dreamland v4.3 — Lease-Gated Bus Watcher, Firewall & PLAN-46 Daemon
# ---------------------------------------------------------------------------


def _copy_v42_prefix_journals(dst: pathlib.Path, count: int = 279) -> pathlib.Path:
    dst.mkdir(parents=True, exist_ok=True)
    src_ledger = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    lines = [ln for ln in src_ledger.read_text(encoding="utf-8").splitlines() if ln.strip()]
    (dst / "chronicles_ledger.jsonl").write_text("\n".join(lines[:count]) + "\n", encoding="utf-8")
    return dst


@pytest.mark.deep
def test_v43_lease_watcher_dag_firewall_expiry_revoke_agent_cmd_and_idle_chronos(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dreamland.bus_watch import (
        BEL03_IDLE_RECALIBRATION_THRESHOLD,
        HumanExecutionLease,
        IdleChronosDaemon,
        LeaseGatedBusWatcher,
        LeaseSafetyFirewall,
        revoke_bus_lease,
    )
    from dreamland.hippocampus import EpistemicHippocampusBridge
    from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
    from dream_mcp.store import InMemoryGcsStore

    jdir = _copy_v42_prefix_journals(tmp_path / "j_v43", count=279)
    sdir = tmp_path / "sidecars_v43"
    sdir.mkdir(parents=True, exist_ok=True)
    # Copy committed v4.2 capsule/svd_core to avoid redundant SVD build inside unit test
    for fname in ("latest_capsule.json", "latest_svd_core.json"):
        src_f = REPO_ROOT / "docs" / "dreamland" / "sidecars" / fname
        (sdir / fname).write_text(src_f.read_text(encoding="utf-8"), encoding="utf-8")

    # (a) 2-order DAG chain (child published before parent) + (b) 6 rogue WOs blocked
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    svc.publish_work_order({
        "wo_id": "WO-GRA-DRM-T02-CHILD",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Dependent child order",
        "objective": "Runs strictly after T01.",
        "files_in_scope": ["src/dreamland/bus_watch.py"],
        "payload": {"drp_frame": {"protocol": "DRP/5.0", "depends_on_wo_id": "WO-GRA-DRM-T01-PARENT"}},
    })
    svc.publish_work_order({
        "wo_id": "WO-GRA-DRM-T01-PARENT",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Prerequisite parent order",
        "objective": "Runs first.",
        "files_in_scope": ["src/dreamland/bus_watch.py"],
        "payload": {"drp_frame": {"protocol": "DRP/5.0"}},
    })
    rogue_specs = [
        {"wo_id": "WO-GRA-DRM-BAD-REPO", "target_repo": "goldrater-web", "work_package": "WP4", "title": "bad repo", "objective": "blocked"},
        {"wo_id": "WO-OTHER-123", "target_repo": "gra-infra", "work_package": "WP4", "title": "bad prefix", "objective": "blocked"},
        {"wo_id": "WO-GRA-DRM-BAD-TRAV", "target_repo": "gra-infra", "work_package": "WP4", "title": "bad path", "objective": "blocked", "files_in_scope": ["../.env.prod"]},
        {"wo_id": "WO-GRA-DRM-BAD-CROSS", "target_repo": "gra-infra", "work_package": "WP4", "title": "bad cross", "objective": "blocked", "files_in_scope": ["mlb-gold/pipeline.py"]},
        {"wo_id": "WO-GRA-DRM-BAD-FID", "target_repo": "gra-infra", "work_package": "WP4", "title": "bad fid", "objective": "blocked", "payload": {"human_fiduciary_signoff_required": False}},
        {"wo_id": "WO-GRA-DRM-BAD-SPEND", "target_repo": "gra-infra", "work_package": "WP4", "title": "bad spend", "objective": "blocked", "payload": {"hardware_spend_usd": 49.0}},
    ]
    for spec in rogue_specs:
        svc.publish_work_order(spec)

    fw = LeaseSafetyFirewall()
    assert fw.audit_work_order({"wo_id": "WO-GRA-DRM-TDIU", "target_repo": "gra-infra", "objective": "pay owner draw"})[0] is False

    clock_ns = [1_000_000_000]
    lease = HumanExecutionLease.grant(
        lease_minutes=60.0,
        max_work_orders=3,
        manifest_path=sdir / "active_bus_lease.json",
        revoke_sentinel_path=sdir / "DREAMLAND_LEASE_REVOKE",
        clear_prior_revoke=True,
        monotonic_ns_fn=lambda: clock_ns[0],
    )
    watcher = LeaseGatedBusWatcher(
        store,
        lease,
        journals_dir=jdir,
        sidecars_dir=sdir,
        poll_interval_s=0.0,
        commit_sha_fn=lambda: "b" * 40,
    )
    rep = watcher.run(max_polls=2)
    assert rep["completed_wo_ids"] == ["WO-GRA-DRM-T01-PARENT", "WO-GRA-DRM-T02-CHILD"]
    assert rep["rogue_wo_blocked_count"] == len(rogue_specs)
    for spec in rogue_specs:
        assert svc.get_work_order({"wo_id": spec["wo_id"]})["work_order"]["status"] == "PENDING"
    hb_child, _ = store.read_json("work_orders/heartbeats/WO-GRA-DRM-T02-CHILD.json")
    assert hb_child["status"] == "COMPLETED"

    # (c) Bounded --agent-cmd dispatch + verify_gate_fn check
    store_cmd = InMemoryGcsStore()
    svc_cmd = GraOpsService(store_cmd)
    svc_cmd.publish_work_order({
        "wo_id": "WO-GRA-DRM-CMD-01",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Subprocess hook order",
        "objective": "Verify bounded agent-cmd hook.",
        "files_in_scope": ["src/dreamland/bus_watch.py"],
    })
    marker = tmp_path / "agent_cmd_ran.txt"
    lease_cmd = HumanExecutionLease.grant(
        lease_minutes=15.0,
        max_work_orders=1,
        manifest_path=sdir / "cmd_lease.json",
        revoke_sentinel_path=sdir / "CMD_REVOKE",
        clear_prior_revoke=True,
    )
    watcher_cmd = LeaseGatedBusWatcher(
        store_cmd,
        lease_cmd,
        journals_dir=jdir,
        sidecars_dir=sdir,
        agent_cmd=f'{sys.executable} -c "import os, pathlib; pathlib.Path({str(marker)!r}).write_text(os.environ[\'DREAMLAND_WO_ID\'])"',
        verify_gate_fn=lambda _root: True,
        poll_interval_s=0.0,
        commit_sha_fn=lambda: "c" * 40,
    )
    rep_cmd = watcher_cmd.run(max_polls=2)
    assert rep_cmd["completed_wo_ids"] == ["WO-GRA-DRM-CMD-01"]
    assert rep_cmd["halt_reason"] == "MAX_WORK_ORDERS_REACHED"
    assert marker.read_text(encoding="utf-8") == "WO-GRA-DRM-CMD-01"

    # (d) >240m cap rejection & monotonic expiry
    with pytest.raises(ValueError, match="<= 240"):
        HumanExecutionLease.grant(lease_minutes=241.0, manifest_path=tmp_path / "bad.json", revoke_sentinel_path=tmp_path / "bad_rev")
    exp_clk = [10_000_000_000]
    lease_exp = HumanExecutionLease.grant(
        lease_minutes=1.0,
        max_work_orders=3,
        manifest_path=sdir / "exp_lease.json",
        revoke_sentinel_path=sdir / "EXP_REVOKE",
        clear_prior_revoke=True,
        monotonic_ns_fn=lambda: exp_clk[0],
    )
    exp_clk[0] += 61_000_000_000
    ok_exp, reason_exp = lease_exp.check_can_continue()
    assert not ok_exp and reason_exp == "MONOTONIC_DEADLINE_EXCEEDED"
    assert lease_exp.mode == "MANUAL_STANDBY" and lease_exp.status == "EXPIRED_TIME"

    # (e) Instant revocation via revoke_bus_lease and env sentinel
    sent_r = sdir / "REV_SENT"
    man_r = sdir / "rev_lease.json"
    lease_rev = HumanExecutionLease.grant(lease_minutes=30.0, manifest_path=man_r, revoke_sentinel_path=sent_r, clear_prior_revoke=True)
    revoke_bus_lease(reason="unit test kill-switch", manifest_path=man_r, revoke_sentinel_path=sent_r)
    ok_rev, reason_rev = lease_rev.check_can_continue()
    assert not ok_rev and "SENTINEL_FILE" in reason_rev
    assert lease_rev.mode == "MANUAL_STANDBY" and lease_rev.status == "REVOKED"

    lease_env = HumanExecutionLease.grant(lease_minutes=30.0, manifest_path=sdir / "env_lease.json", revoke_sentinel_path=sdir / "ENV_REV", clear_prior_revoke=True)
    monkeypatch.setenv("DREAMLAND_LEASE_REVOKE", "1")
    ok_env, reason_env = lease_env.check_can_continue()
    assert not ok_env and reason_env == "ENV_DREAMLAND_LEASE_REVOKE"
    monkeypatch.delenv("DREAMLAND_LEASE_REVOKE", raising=False)

    # (f) IdleChronosDaemon PLAN-46 BEL-03 recalibration -> QUIESCENT -> horizon tension trigger
    idle_s = tmp_path / "idle_sidecars"
    idle_s.mkdir(parents=True, exist_ok=True)
    bridge = EpistemicHippocampusBridge.from_journals(jdir, seed=42)
    stale_cap = bridge.emit_wake_capsule("idle bel03 test", elapsed_hours=6.0, top_k=5)
    (idle_s / "latest_capsule.json").write_text(json.dumps(stale_cap, allow_nan=False), encoding="utf-8")
    (idle_s / "latest_svd_core.json").write_text(
        (REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    idle_daemon = IdleChronosDaemon()
    r1 = idle_daemon.run_idle_check(journals_dir=jdir, sidecars_dir=idle_s, store=store, bridge=bridge, seed=42)
    assert r1["recalibrated"] is True
    assert r1["state"] == "RECALIBRATED_BEL03"
    assert r1["bel03_sigma2_before"] >= BEL03_IDLE_RECALIBRATION_THRESHOLD
    assert r1["bel03_sigma2_after"] < BEL03_IDLE_RECALIBRATION_THRESHOLD
    r2 = idle_daemon.run_idle_check(journals_dir=jdir, sidecars_dir=idle_s, store=store, bridge=bridge, seed=42)
    assert r2["recalibrated"] is False and r2["state"] == "QUIESCENT"
    r3 = idle_daemon.run_idle_check(
        journals_dir=jdir,
        sidecars_dir=idle_s,
        store=store,
        horizon_tension_override=0.25,
        bridge=bridge,
        seed=42,
    )
    assert r3["recalibrated"] is True and r3["state"] == "RECALIBRATED_HORIZON_TENSION"


def test_v43_committed_artifacts_gen8_drp5_uplink_and_cli_revoke_smoke(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    repo_merkle_journal: Any,
    repo_hippocampus_bridge: Any,
) -> None:
    from dreamland.bus_relay import (
        MAX_DRP50_INLINE_BYTES,
        DRPBusMultiplexer,
        validate_awakening_packet,
    )
    from dream_mcp.json_strict import strict_json_dumps
    from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
    from dream_mcp.store import InMemoryGcsStore

    journal = repo_merkle_journal
    assert journal.verify_merkle_chain() is True
    assert len(journal.entries) >= 285

    t_ids = {t.theorem_id for t in repo_hippocampus_bridge.theorems}
    for k in range(1, 50):
        assert f"CONJ-AUTO-{k:02d}" in t_ids

    plans = {p.plan_id: p.status for p in journal.get_horizon_plans()}
    assert plans["PLAN-47_CONTINUOUS_CLOUD_HIPPOCAMPUS_RECURRENCE"] == "FULFILLED"
    assert plans["PLAN-48_CROSS_REPO_FEDERATED_WAKE_CAPSULE_READ_PROJECTION"] in {"PROPOSED", "FULFILLED"}

    sc_text = (REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md").read_text(encoding="utf-8")
    assert "v4.3" in sc_text
    assert "MOP_29_TRISESSION_SEMIGROUP_RECURRENCE" in sc_text

    # Isolated DRP/5.0 v4.3 downlink + atomic completion
    bus_jdir = _copy_v42_prefix_journals(tmp_path / "bus_v43", count=279)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    wo_id = "WO-GRA-DRM-015-TEST"
    pub = svc.publish_work_order({
        "wo_id": wo_id,
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "DRP/5.0 v4.3 lease-gated bus watcher test",
        "objective": "Verify Gen-8 tri-session semigroup, lease assays, and <=24 KB delta uplink.",
        "payload": {"drp_frame": {"protocol": "DRP/5.0-LEASE-GATED-BUS-WATCH-V43"}},
    })
    pub_gen = int(pub["generation"])
    mux = DRPBusMultiplexer(store)
    packet = mux.run_lease_bus_watch_v43_downlink(
        wo_id,
        journals_dir=bus_jdir,
        sidecars_dir=tmp_path / "s_v43",
        scorecard_path=tmp_path / "SC_V43.md",
        prior_capsule_path=REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        capsule_path=tmp_path / "CAP_V43.json",
        brief_path=tmp_path / "BRF_V43.md",
        expected_generation=pub_gen,
        seed=42,
    )
    validated = validate_awakening_packet(packet)
    assert validated["protocol"] == "DRP/5.0-LEASE-GATED-BUS-WATCH-V43"
    assert len(strict_json_dumps(validated).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert validated["bus_compression_telemetry"]["reduction_pct"] >= 85.0
    lw = validated["lease_watcher_telemetry"]
    assert lw["dag_chain_verified"] is True
    assert lw["rogue_wo_blocked_count"] >= 3
    assert lw["monotonic_expiry_verified"] is True
    assert lw["instant_revoke_verified"] is True
    assert lw["plan46_idle_recalibration_verified"] is True
    assert validated["live_autonomy_score"]["ENR"] == 1.0
    done = mux.push_uplink_completion(
        wo_id=wo_id,
        commit_sha="0" * 40,
        summary="DRP/5.0 v4.3 verified",
        awakening_packet=validated,
        expected_generation=pub_gen,
    )
    assert done["status"] == "COMPLETED"

    # CLI bus-revoke smoke (in-process for fast suite startup)
    from dreamland.cli import _run_v2_subcommand

    rc = _run_v2_subcommand([
        "bus-revoke",
        "--reason",
        "cli smoke test",
        "--manifest-out",
        str(tmp_path / "cli_lease.json"),
        "--revoke-sentinel",
        str(tmp_path / "CLI_REVOKE"),
        "--json",
    ])
    assert rc == 0
    rev_doc = strict_json_loads(capsys.readouterr().out)
    assert rev_doc["revoked"] is True and rev_doc["mode"] == "MANUAL_STANDBY"


@pytest.mark.deep
def test_v44_bus_watch_legacy_filter_cli_aliases_and_chain_dispatch(tmp_path: pathlib.Path) -> None:
    import shutil
    from dreamland.bus_relay import MAX_DRP50_INLINE_BYTES, validate_awakening_packet
    from dreamland.bus_watch import HumanExecutionLease, LeaseGatedBusWatcher, LeaseSafetyFirewall
    from dreamland.cli import _build_v2_parser
    from dream_mcp.json_strict import strict_json_dumps
    from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
    from dream_mcp.store import InMemoryGcsStore

    # 1. CLI aliases --max-orders / --poll-seconds
    parser = _build_v2_parser()
    ns = parser.parse_args(["bus-watch", "--lease-minutes", "60", "--max-orders", "2", "--poll-seconds", "10"])
    assert ns.lease_minutes == 60.0
    assert ns.max_work_orders == 2
    assert ns.poll_interval_s == 10.0

    # 2. Legacy DRP/3.0 protocol rejected by LeaseSafetyFirewall
    fw = LeaseSafetyFirewall()
    ok_leg, code_leg, _detail_leg = fw.audit_work_order({
        "wo_id": "WO-GRA-DRM-008-SOVEREIGN-DREAMER",
        "target_repo": "gra-infra",
        "payload": {"drp_frame": {"protocol": "DRP/3.0-SOVEREIGN-DREAMER-MULTIPLEX"}},
    })
    assert ok_leg is False and code_leg == "UNSUPPORTED_LEGACY_DRP_PROTOCOL"

    # 3. 2-link autonomous_horizon_cycle DAG chain with legacy WO present & child queued before parent
    jdir = _copy_v42_prefix_journals(tmp_path / "chain_j", count=291)
    sdir = tmp_path / "chain_s"
    sdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json",
        sdir / "latest_capsule.json",
    )
    shutil.copy2(
        REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json",
        sdir / "latest_svd_core.json",
    )

    store = InMemoryGcsStore()
    svc = GraOpsService(store)
    svc.publish_work_order({
        "wo_id": "WO-GRA-DRM-008-LEGACY-TEST",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Legacy draft",
        "objective": "Must be ignored cleanly.",
        "payload": {"drp_frame": {"protocol": "DRP/3.0-SOVEREIGN-DREAMER-MULTIPLEX"}},
    })
    svc.publish_work_order({
        "wo_id": "WO-GRA-DRM-C01-LINK1",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Chain link 1",
        "objective": "Autonomous recursive horizon link 1.",
        "payload": {
            "drp_frame": {
                "protocol": "DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                "execution_mode": "autonomous_horizon_cycle",
                "chain_id": "TEST-CHAIN-01",
                "chain_index": 1,
                "chain_total": 2,
                "human_fiduciary_signoff_required": True,
            }
        },
    })
    svc.publish_work_order({
        "wo_id": "WO-GRA-DRM-C02-LINK2",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Chain link 2",
        "objective": "Autonomous recursive horizon link 2.",
        "payload": {
            "drp_frame": {
                "protocol": "DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                "execution_mode": "autonomous_horizon_cycle",
                "chain_id": "TEST-CHAIN-01",
                "chain_index": 2,
                "chain_total": 2,
                "depends_on_wo_id": "WO-GRA-DRM-C01-LINK1",
                "human_fiduciary_signoff_required": True,
            }
        },
    })

    lease = HumanExecutionLease.resume_or_grant(
        lease_minutes=60.0,
        max_work_orders=2,
        manifest_path=sdir / "active_bus_lease.json",
        revoke_sentinel_path=sdir / "DREAMLAND_LEASE_REVOKE",
        clear_prior_revoke=True,
        force_new_lease=True,
    )
    watcher = LeaseGatedBusWatcher(
        store,
        lease,
        journals_dir=jdir,
        sidecars_dir=sdir,
        scorecard_path=tmp_path / "CHAIN_SC.md",
        capsule_path=tmp_path / "CHAIN_CAP.json",
        brief_path=tmp_path / "CHAIN_BRF.md",
        poll_interval_s=0.0,
        verify_gate_fn=lambda _root: True,
        commit_sha_fn=lambda: "d" * 40,
    )
    rep = watcher.run(max_polls=5)
    assert rep["completed_wo_ids"] == ["WO-GRA-DRM-C01-LINK1", "WO-GRA-DRM-C02-LINK2"]
    assert rep["rogue_wo_blocked_count"] == 1
    assert rep["blocked_orders"][0]["reason_code"] == "UNSUPPORTED_LEGACY_DRP_PROTOCOL"
    assert rep["halt_reason"] == "MAX_WORK_ORDERS_REACHED"
    assert rep["post_chain_idle_state"] == "QUIESCENT"
    assert any(ev["wo_id"] == "WO-GRA-DRM-C02-LINK2" for ev in rep["deferred_dag_events"])

    wo1 = svc.get_work_order({"wo_id": "WO-GRA-DRM-C01-LINK1"})["work_order"]
    wo2 = svc.get_work_order({"wo_id": "WO-GRA-DRM-C02-LINK2"})["work_order"]
    up1 = validate_awakening_packet(wo1["completion"]["metrics"]["drp_uplink"])
    up2 = validate_awakening_packet(wo2["completion"]["metrics"]["drp_uplink"])
    assert len(strict_json_dumps(up1).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert len(strict_json_dumps(up2).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert up1["live_autonomy_score"]["ENR"] == 1.0
    assert up2["live_autonomy_score"]["ENR"] == 1.0
    assert up1["chain_telemetry"]["topological_deferral_verified"] is True
    assert up1["chain_telemetry"]["orders_completed_in_lease"] == 1
    assert up2["chain_telemetry"]["chain_index"] == 2
    assert up2["chain_telemetry"]["orders_completed_in_lease"] == 2
    assert up2["chain_telemetry"]["post_chain_idle_state"] == "QUIESCENT"
    assert len(up1["delta_theorems"]) == 3 and len(up2["delta_theorems"]) == 3
    assert up2["delta_operators"][0]["generation"] == up1["delta_operators"][0]["generation"] + 1
    assert svc.get_work_order({"wo_id": "WO-GRA-DRM-008-LEGACY-TEST"})["work_order"]["status"] == "PENDING"


# ---------------------------------------------------------------------------
# Section 22: Project Dreamland v5.0 — Gradient World-Model & Forensic Fixes
# ---------------------------------------------------------------------------


def test_v50_spectral_innovation_governor_rank42_audit_and_jrn0314_veto(tmp_path: pathlib.Path) -> None:
    from dreamland.hippocampus import EpistemicHippocampusBridge
    from dreamland.journals import CognitiveJournalEngine
    from dreamland.world_model import SpectralInnovationGovernor

    jdir = _copy_v42_prefix_journals(tmp_path / "v45_j", count=315)
    journal = CognitiveJournalEngine(jdir)
    bridge = EpistemicHippocampusBridge.from_journals(
        jdir, d_in=128, d_core=12, principal_subspace_dim=42, orthogonal_novel_modes=0, min_episodic_writes=248, seed=42
    )
    gov = SpectralInnovationGovernor()
    veto = gov.evaluate_plan50_treadmill_veto(
        journal=journal,
        u_core=bridge._u_core,
        a_hipp=bridge._a_r,
        novel_modes_count=4,
        seed=42,
    )
    ra = veto["rank_audit"]
    assert ra["stagnant_rank_detected"] == 42
    assert ra["writes_start"] == 275 and ra["writes_end"] == 342
    assert ra["treadmill_detected"] is True
    assert veto["jrn0314_treadmill_vetoed"] is True
    assert veto["unmined_tombstones"] == 0
    assert veto["core_orthogonality_fro"] < 1e-12
    assert veto["hipp_orthogonality_fro"] < 1e-12
    assert veto["e_innov_gen11"] < veto["tau_innov"] < veto["e_innov_continuous_pivot"]


def test_v50_contrastive_nullspace_encoder_analytical_grads_and_online_ttt(
    v50_silicon_trajectory: dict[str, Any],
    repo_contrastive_encoder_bundle: dict[str, Any],
) -> None:
    import math
    import numpy as np

    from dreamland.world_model import OnlineTTTFastWeights

    u_core = repo_contrastive_encoder_bundle["u_core"]
    x_core = repo_contrastive_encoder_bundle["x_core"]
    assert repo_contrastive_encoder_bundle["fd_rel_err"] < 1e-5
    rep = repo_contrastive_encoder_bundle["report"]
    assert rep["contrastive_recall_at_3_after"] > rep["contrastive_recall_at_3_before"]
    assert rep["core_drift_fro"] < 1e-11
    assert rep["final_loss"] < rep["initial_loss"]

    traj = v50_silicon_trajectory
    s_bw = np.asarray(traj["s_bw"], dtype=np.float64)
    s_ent = np.asarray(traj["s_ent"], dtype=np.float64)
    s_lat = np.asarray(traj["s_lat"], dtype=np.float64)
    u_mem = np.asarray(traj["u_mem"], dtype=np.float64)
    u_br = np.asarray(traj["u_br"], dtype=np.float64)
    feats = np.column_stack([np.ones_like(s_bw[:-1]), s_bw[:-1], s_ent[:-1], s_lat[:-1], u_mem[:-1], u_br[:-1]])
    p_perp = np.eye(128, dtype=np.float64) - (u_core @ u_core.T)
    ttt_lift = p_perp @ np.random.default_rng(5021).normal(0.0, 1.0 / math.sqrt(6.0), size=(128, 6))
    x_seq = (ttt_lift @ feats.T).T
    y_seq = np.column_stack([s_bw[1:], s_ent[1:], s_lat[1:]])
    ttt_rep = OnlineTTTFastWeights(d_in=128, d_out=3, u_core=u_core, seed=42).evaluate_streaming_trajectory(
        x_seq, y_seq, x_core
    )
    assert ttt_rep["online_ttt_mse_reduction_pct"] > 0.0
    assert ttt_rep["core_drift_fro"] < 1e-11
    assert ttt_rep["surprise_writes"] > 0


def test_v50_prequential_world_modeler_live_silicon_white_noise_and_overfit_guards(
    v50_silicon_trajectory: dict[str, Any],
) -> None:
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.pfo_sandbox import FosterStineAlphaGovernor
    from dreamland.world_model import PrequentialWorldModeler

    traj = v50_silicon_trajectory
    assert traj["hardware_spend_usd"] == 0.0
    assert len(traj["s_bw"]) == 108 and len(traj["s_ent"]) == 108 and len(traj["s_lat"]) == 108

    wm = PrequentialWorldModeler()
    noise_guard = wm.evaluate_white_noise_guard(steps=96, seed=77)
    assert noise_guard["spurious_laws_admitted"] == 0
    assert noise_guard["dense_rejected"] is True

    lib = ConceptLibrary()
    gov = FosterStineAlphaGovernor()
    thms: list[Any] = []
    out = wm.discover_world_models(traj, library=lib, governor=gov, theorems=thms, epoch=1, generation=11, warmup=24)
    assert len(out["theorems"]) == 3
    assert len(out["promoted_operators"]) == 3
    assert out["prequential_bits_gained"] > 0.0
    assert all(r["dense_overfit_penalty_bits"] > 0.0 for r in out["world_model_records"])


def test_v50_bus_watch_forensic_fixes_committed_artifacts_and_drp5_uplink(
    tmp_path: pathlib.Path,
    repo_merkle_journal: Any,
    repo_hippocampus_bridge: Any,
) -> None:
    from dreamland.bus_watch import run_bus_watch_v45_forensic_fixes_assay

    fixes = run_bus_watch_v45_forensic_fixes_assay(
        tmp_root=tmp_path / "bw_fixes",
        repo_root=REPO_ROOT,
        bridge=repo_hippocampus_bridge,
        seed=42,
    )
    assert fixes["stale_ancestor_guard_verified"] is True
    assert fixes["multi_order_same_lease_id_verified"] is True
    assert fixes["exact_pytest_count_parsed"] is True
    assert fixes["post_chain_quiescent_finalized"] is True

    reeval_path = REPO_ROOT / "docs" / "dreamland" / "WORLD_MODEL_REEVALUATION.md"
    sc_path = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    cap_path = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"
    assert reeval_path.exists()
    assert sc_path.exists()
    sc_text = sc_path.read_text(encoding="utf-8")
    assert "v5.0" in sc_text and "ENR = 1.0000" in sc_text

    cap = strict_json_loads(cap_path.read_text(encoding="utf-8"))
    rank = int(cap["svd_core_telemetry"]["compressed_effective_rank"])
    assert 42 < rank <= 64

    journal = repo_merkle_journal
    assert journal.verify_merkle_chain() is True
    plans_by_id = {p.plan_id: p.status for p in journal.get_horizon_plans()}
    assert plans_by_id.get("PLAN-50_RECURSIVE_CHAIN6_SEMIGROUP_CLOSURE") == "REFUTED"
    assert plans_by_id.get("PLAN-51_ORTHOGONAL_CONTINUOUS_PREQUENTIAL_WORLD_MODEL") == "FULFILLED"
    vol3_text = "\n".join(e.title for e in journal.entries_for_volume("VOL-III_THEOREMS"))
    for tid in ("CONJ-AUTO-56", "CONJ-AUTO-57", "CONJ-AUTO-58"):
        assert tid in vol3_text


# ---------------------------------------------------------------------------
# Section 23: Project Dreamland v5.1 — Active Fisher-MPC & Mutation Oracle
# ---------------------------------------------------------------------------


def test_v51_active_fisher_mpc_logdet_gain_and_linear_arx_knee_refutation(
    repo_merkle_journal: Any,
    v51_active_mpc_bundle: dict[str, Any],
) -> None:
    from dreamland.active_mpc import PassiveRegimeDiagnostic

    diag = PassiveRegimeDiagnostic().diagnose_v50_linear_collapse(repo_merkle_journal)
    assert diag["linear_collapse_confirmed"] is True
    assert diag["v50_nonlinear_terms_selected"] == 0
    assert set(diag["v50_theorems_inspected"]) == {"CONJ-AUTO-56", "CONJ-AUTO-57", "CONJ-AUTO-58"}

    traj = v51_active_mpc_bundle["traj"]
    wm_out = v51_active_mpc_bundle["wm_out"]
    assert traj["hardware_spend_usd"] == 0.0
    fc = traj["fisher_comparison"]
    assert fc["fisher_logdet_gain_bits_over_passive"] >= 8.0
    assert fc["nonlinear_schur_gain_bits_over_passive"] >= 8.0

    assert wm_out["linear_arx_refuted_on_knee"] is True
    assert wm_out["nonlinear_terms_consolidated_count"] >= 2
    assert wm_out["white_noise_guard"]["spurious_laws_admitted"] == 0
    assert len(wm_out["refutations"]) >= 1
    assert all(r["unmined_tombstones"] == 0 for r in wm_out["refutations"])


def test_v51_continuous_mutation_oracle_64_probes_and_100pct_mutant_kill(
    v51_active_mpc_bundle: dict[str, Any],
) -> None:
    wm_out = v51_active_mpc_bundle["wm_out"]
    assert wm_out["continuous_mutants_killed_ratio"] == 1.0
    assert len(wm_out["theorems"]) == 3
    for thm in wm_out["theorems"]:
        assert thm.falsifier_probes_checked >= 64
        assert thm.mutants_total >= 6
        assert thm.mutants_killed == thm.mutants_total
        assert thm.mutant_kill_ratio == 1.0
        assert len(thm.sha256) == 64


def test_v51_contrastive_mpc_shield_scar_veto_and_multistep_ttt_rollout(
    v51_active_mpc_bundle: dict[str, Any],
) -> None:
    traj = v51_active_mpc_bundle["traj"]
    assert traj["mpc_meta"]["mpc_horizon_steps"] >= 4
    assert traj["mpc_meta"]["scar_shield_vetoes"] >= 2
    assert traj["mpc_meta"]["shield_core_leakage_l2"] < 1e-12

    ttt_roll = v51_active_mpc_bundle["ttt_roll"]
    assert ttt_roll["mpc_horizon_steps"] == 4
    assert ttt_roll["ttt_multistep_mse_reduction_pct"] > 0.0
    assert ttt_roll["ttt_core_drift_fro"] < 1e-11


def test_v51_drp5_non_empty_sha12_idempotency_and_committed_artifacts(
    repo_merkle_journal: Any,
) -> None:
    from dreamland.bus_relay import (
        build_repo_api_manifest,
        pack_drp50_delta_envelope,
        validate_awakening_packet,
    )

    sidecars = REPO_ROOT / "docs" / "dreamland" / "sidecars"
    cap_path = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"
    sc_path = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    reeval_path = REPO_ROOT / "docs" / "dreamland" / "WORLD_MODEL_REEVALUATION.md"

    snap = strict_json_loads((sidecars / "latest_snapshot.json").read_text(encoding="utf-8"))
    cap = strict_json_loads(cap_path.read_text(encoding="utf-8"))
    rank = int(cap["svd_core_telemetry"]["compressed_effective_rank"])
    assert 47 <= rank <= 64

    amt = snap["active_mpc_telemetry"]
    assert amt["fisher_logdet_gain_bits_over_passive"] >= 8.0
    assert amt["linear_arx_refuted_on_knee"] is True
    assert amt["nonlinear_terms_consolidated_count"] >= 2
    assert amt["continuous_mutants_killed_ratio"] == 1.0
    assert amt["zero_empty_sha12_verified"] is True

    # Double-pack idempotency check: repacking compact envelope must NOT wipe sha12/probes/mutants/parents
    pkt1 = pack_drp50_delta_envelope(
        prev_head_sha256="a" * 64,
        merkle_head_sha256="b" * 64,
        merkle_verified=True,
        total_entries=340,
        sidecar_uris={"snapshot": "gs://b/s.json"},
        sidecar_sha256s={"snapshot": "c" * 64},
        simd_pytest_telemetry={
            "passed": 131, "failed": 0, "full_suite_duration_s": 21.0,
            "overflow_fallback_verified": True, "parity_mismatches": 0,
        },
        mcp_endpoint_telemetry={
            "tool_name": "query_dreamland_hippocampus",
            "registered_in_server": True,
            "sample_query_leakage_l2": 1e-16,
        },
        repo_api_manifest=build_repo_api_manifest(),
        live_autonomy_score={"ENR": 1.0, "prompt_leakage_audit_passed": True},
        wake_capsule=cap,
        delta_concepts=snap["delta_concepts"],
        delta_operators=snap["delta_operators"],
        delta_theorems=snap["delta_theorems"],
        delta_journal_entries=snap["cycle_journal_entries"],
        active_mpc_telemetry=amt,
    )
    pkt2 = pack_drp50_delta_envelope(
        prev_head_sha256=pkt1["merkle_transition"]["prev_head_sha256"],
        merkle_head_sha256=pkt1["merkle_transition"]["merkle_head_sha256"],
        merkle_verified=True,
        total_entries=340,
        sidecar_uris=pkt1["bus_compression_telemetry"]["sidecar_uris"],
        sidecar_sha256s=pkt1["bus_compression_telemetry"]["sidecar_sha256s"],
        simd_pytest_telemetry=pkt1["simd_pytest_telemetry"],
        mcp_endpoint_telemetry=pkt1["mcp_endpoint_telemetry"],
        repo_api_manifest=pkt1["repo_api_manifest"],
        live_autonomy_score=pkt1["live_autonomy_score"],
        wake_capsule=cap,
        delta_concepts=pkt1["delta_concepts"],
        delta_operators=pkt1["delta_operators"],
        delta_theorems=pkt1["delta_theorems"],
        delta_journal_entries=pkt1["delta_journal_entries"],
        active_mpc_telemetry=pkt1["active_mpc_telemetry"],
    )
    validate_awakening_packet(pkt2)
    assert all(len(e["entry_sha12"]) == 12 for e in pkt2["delta_journal_entries"])
    assert all(len(t["sha12"]) == 12 and t["probes"] >= 64 and t["kill_ratio"] == 1.0 for t in pkt2["delta_theorems"])
    assert all(op["concept_id"] and op["parents"] for op in pkt2["delta_operators"])

    sc_text = sc_path.read_text(encoding="utf-8")
    assert "v5.1" in sc_text and "v5.0" in sc_text and "ENR = 1.0000" in sc_text
    assert "Active Fisher-MPC" in reeval_path.read_text(encoding="utf-8")

    journal = repo_merkle_journal
    assert journal.verify_merkle_chain() is True
    plans_by_id = {p.plan_id: p.status for p in journal.get_horizon_plans()}
    assert plans_by_id.get("PLAN-52_CLOSED_LOOP_CONTRASTIVE_MPC_ACTIVE_PROBING") == "FULFILLED"
    vol3_text = "\n".join(e.title for e in journal.entries_for_volume("VOL-III_THEOREMS"))
    for tid in ("CONJ-AUTO-59", "CONJ-AUTO-60", "CONJ-AUTO-61"):
        assert tid in vol3_text


# ---------------------------------------------------------------------------
# Section 24: Project Dreamland v5.2 — Dual-Control Regime Transfer (PLAN-53)
# ---------------------------------------------------------------------------


def test_v52_v51_separability_diagnostic_and_additive_frozen_refutations(
    repo_merkle_journal: Any,
    v52_regime_transfer_bundle: dict[str, Any],
) -> None:
    from dreamland.regime_transfer import CrossCoupledRegimeDiagnostic

    diag = CrossCoupledRegimeDiagnostic().diagnose_v51_additive_separability(repo_merkle_journal)
    assert diag["additive_separability_confirmed"] is True
    assert diag["v51_cross_coupled_terms_selected"] == 0
    assert set(diag["v51_theorems_inspected"]) == {"CONJ-AUTO-59", "CONJ-AUTO-60", "CONJ-AUTO-61"}

    traj = v52_regime_transfer_bundle["traj"]
    wm_out = v52_regime_transfer_bundle["wm_out"]
    assert traj["hardware_spend_usd"] == 0.0
    assert wm_out["additive_uncoupled_refuted"] is True
    assert wm_out["frozen_regime_mpc_refuted"] is True
    assert wm_out["white_noise_guard"]["spurious_laws_admitted"] == 0
    assert len(wm_out["refutations"]) >= 5
    assert all(r["unmined_tombstones"] == 0 for r in wm_out["refutations"])


def test_v52_multivariate_cross_coupled_laws_64_probes_and_100pct_mutant_kill(
    v52_regime_transfer_bundle: dict[str, Any],
) -> None:
    wm_out = v52_regime_transfer_bundle["wm_out"]
    assert wm_out["cross_coupled_terms_consolidated"] >= 2
    assert wm_out["continuous_mutants_killed_ratio"] == 1.0
    assert len(wm_out["theorems"]) == 3
    for thm in wm_out["theorems"]:
        assert thm.falsifier_probes_checked >= 64
        assert thm.mutants_total >= 6
        assert thm.mutants_killed == thm.mutants_total
        assert thm.mutant_kill_ratio == 1.0
        assert len(thm.sha256) == 64
    for rec in wm_out["world_model_records"]:
        assert rec["dense_overfit_penalty_bits"] > 0.0


def test_v52_feldbaum_dual_control_mpc_50pct_regret_reduction_and_nullspace_ttt(
    v52_regime_transfer_bundle: dict[str, Any],
) -> None:
    dual = v52_regime_transfer_bundle["dual_report"]
    assert dual["mpc_horizon_steps"] >= 4
    assert dual["dual_control_regret_reduction_pct"] >= 50.0
    assert dual["dual_control_post_shift_regret"] < dual["frozen_v51_post_shift_regret"]
    assert dual["ttt_core_drift_fro"] < 1e-11
    assert dual["ttt_surprise_writes"] > 0
    assert dual["scar_shield_vetoes"] >= 2


def test_v52_drp5_delta_uplink_rank48_cprr_scorecard_and_zero_empty_sha12(
    repo_merkle_journal: Any,
) -> None:
    from dreamland.bus_relay import (
        MAX_DRP50_INLINE_BYTES,
        build_repo_api_manifest,
        pack_drp50_delta_envelope,
        validate_awakening_packet,
    )

    sidecars = REPO_ROOT / "docs" / "dreamland" / "sidecars"
    cap_path = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"
    sc_path = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    reeval_path = REPO_ROOT / "docs" / "dreamland" / "WORLD_MODEL_REEVALUATION.md"

    snap = strict_json_loads((sidecars / "latest_snapshot.json").read_text(encoding="utf-8"))
    cap = strict_json_loads(cap_path.read_text(encoding="utf-8"))
    rank = int(cap["svd_core_telemetry"]["compressed_effective_rank"])
    assert rank >= 48

    rtt = snap["regime_transfer_telemetry"]
    assert rtt["additive_uncoupled_refuted"] is True
    assert rtt["frozen_regime_mpc_refuted"] is True
    assert rtt["cross_coupled_terms_consolidated"] >= 2
    assert rtt["dual_control_regret_reduction_pct"] >= 50.0
    assert rtt["ttt_core_drift_fro"] < 1e-11
    assert rtt["continuous_mutants_killed_ratio"] == 1.0
    assert rtt["post_v52_effective_rank"] >= 48
    assert rtt["zero_empty_sha12_verified"] is True

    mb = snap["autonomy_scorecard"]["metric_breakdown"]
    assert mb["ENR"] == 1.0
    assert mb["CPRR"] >= 0.60
    assert mb["A_dreamland"] >= 0.91

    pkt = pack_drp50_delta_envelope(
        prev_head_sha256="a" * 64,
        merkle_head_sha256="b" * 64,
        merkle_verified=True,
        total_entries=len(repo_merkle_journal.entries),
        sidecar_uris={"snapshot": "gs://b/s.json"},
        sidecar_sha256s={"snapshot": "c" * 64},
        simd_pytest_telemetry=snap["simd_pytest_telemetry"],
        mcp_endpoint_telemetry={
            "tool_name": "query_dreamland_hippocampus",
            "registered_in_server": True,
            "sample_query_leakage_l2": 1e-16,
        },
        repo_api_manifest=build_repo_api_manifest(),
        live_autonomy_score=mb,
        wake_capsule=cap,
        delta_concepts=snap["delta_concepts"],
        delta_operators=snap["delta_operators"],
        delta_theorems=snap["delta_theorems"],
        delta_journal_entries=snap["cycle_journal_entries"],
        regime_transfer_telemetry=rtt,
    )
    validate_awakening_packet(pkt)
    assert len(json.dumps(pkt, allow_nan=False).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert all(len(e["entry_sha12"]) == 12 for e in pkt["delta_journal_entries"])
    assert all(len(t["sha12"]) == 12 and t["probes"] >= 64 and t["kill_ratio"] == 1.0 for t in pkt["delta_theorems"])
    assert all(op["concept_id"] and op["parents"] for op in pkt["delta_operators"])

    sc_text = sc_path.read_text(encoding="utf-8")
    assert all(tok in sc_text for tok in ("v5.2", "v5.1", "v5.0", "ENR = 1.0000"))
    reeval_text = reeval_path.read_text(encoding="utf-8")
    assert "Active Fisher-MPC" in reeval_text and "Dual-Control MPC" in reeval_text

    assert repo_merkle_journal.verify_merkle_chain() is True
    plans_by_id = {p.plan_id: p.status for p in repo_merkle_journal.get_horizon_plans()}
    assert plans_by_id.get("PLAN-53_MULTIVARIATE_COUPLED_MPC_REGIME_TRANSFER") == "FULFILLED"
    vol3_text = "\n".join(e.title for e in repo_merkle_journal.entries_for_volume("VOL-III_THEOREMS"))
    for tid in ("CONJ-AUTO-62", "CONJ-AUTO-63", "CONJ-AUTO-64"):
        assert tid in vol3_text


def test_v52_cli_heartbeat_regime_transfer_json_smoke(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    v52_regime_transfer_bundle: dict[str, Any],
) -> None:
    _ = v52_regime_transfer_bundle
    from dreamland.bus_relay import MAX_DRP50_INLINE_BYTES, validate_awakening_packet
    from dreamland.cli import _run_v2_subcommand
    from dream_mcp.json_strict import strict_json_dumps

    jdir = _copy_v42_prefix_journals(tmp_path / "v52_cli_j", count=340)
    sdir = tmp_path / "v52_cli_s"
    rc = _run_v2_subcommand(
        [
            "heartbeat",
            "--regime-transfer",
            "--journals-dir",
            str(jdir),
            "--sidecars-dir",
            str(sdir),
            "--scorecard-out",
            str(tmp_path / "SC_V52.md"),
            "--reevaluation-out",
            str(tmp_path / "REEVAL_V52.md"),
            "--capsule-out",
            str(tmp_path / "CAP_V52.json"),
            "--brief-out",
            str(tmp_path / "BRF_V52.md"),
            "--prior-capsule",
            str(REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"),
            "--json",
        ]
    )
    assert rc == 0
    pkt = strict_json_loads(capsys.readouterr().out)
    validate_awakening_packet(pkt)
    assert len(strict_json_dumps(pkt).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert pkt["regime_transfer_telemetry"]["post_v52_effective_rank"] == 48
    assert pkt["regime_transfer_telemetry"]["dual_control_regret_reduction_pct"] >= 50.0
    assert pkt["regime_transfer_telemetry"]["zero_empty_sha12_verified"] is True
    assert pkt["live_autonomy_score"]["ENR"] == 1.0
    assert pkt["live_autonomy_score"]["CPRR"] >= 0.60
    assert pkt["live_autonomy_score"]["A_dreamland"] >= 0.91


# ==============================================================================
# Section 25: Project Dreamland v5.3 Hierarchical Multi-Timescale Homeostatic MPC
# ==============================================================================


def test_v53_pomdp_hidden_z_drift_and_kalman_innovation_observer_r2(
    repo_merkle_journal: Any,
    v53_hierarchical_mpc_bundle: dict[str, Any],
) -> None:
    from dreamland.hierarchical_mpc import PrivilegedDriftAuditDiagnostic

    diag = PrivilegedDriftAuditDiagnostic().diagnose_v52_privileged_drift_dependency(
        repo_merkle_journal
    )
    assert diag["privileged_z_drift_exposure_confirmed"] is True
    assert diag["v52_z_drift_dependent_count"] >= 2

    traj = v53_hierarchical_mpc_bundle["traj"]
    hier_report = v53_hierarchical_mpc_bundle["hier_report"]
    assert "z_drift" not in traj
    assert hier_report["privileged_z_drift_hidden"] is True
    assert hier_report["latent_observer_r2"] >= 0.70


def test_v53_latent_blind_and_integrator_windup_refutations_and_pareto_quiescent_mpc(
    v53_hierarchical_mpc_bundle: dict[str, Any],
) -> None:
    hier_report = v53_hierarchical_mpc_bundle["hier_report"]
    assert hier_report["latent_blind_mpc_refuted"] is True
    assert hier_report["hierarchical_pred_mse"] < hier_report["latent_blind_pred_mse"]
    assert hier_report["fixed_setpoint_windup_refuted"] is True
    assert hier_report["windup_saturation_steps"] > 0
    assert hier_report["hierarchical_cost_reduction_pct"] >= 45.0
    assert hier_report["quiescent_convergence_verified"] is True
    assert hier_report["final_homeostatic_state"] == "QUIESCENT"
    assert hier_report["ttt_core_drift_fro"] < 1e-11


def test_v53_two_timescale_hierarchical_laws_64_probes_and_100pct_mutant_kill(
    v53_hierarchical_mpc_bundle: dict[str, Any],
) -> None:
    wm_out = v53_hierarchical_mpc_bundle["wm_out"]
    theorems = wm_out["theorems"]
    assert len(theorems) == 3
    assert wm_out["hierarchical_terms_consolidated"] >= 2
    assert wm_out["continuous_mutants_killed_ratio"] == 1.0
    assert wm_out["latent_blind_mpc_refuted"] is True
    assert wm_out["fixed_setpoint_windup_refuted"] is True
    for thm in theorems:
        assert thm.falsifier_probes_checked >= 64
        assert thm.mutants_total >= 6
        assert thm.mutants_killed == thm.mutants_total
        assert len(thm.sha256) == 64
    assert wm_out["white_noise_guard"]["spurious_laws_admitted"] == 0
    assert all(r["unmined_tombstones"] == 0 for r in wm_out["refutations"])


def test_v53_drp5_repo_api_manifest_6_symbols_rank49_and_zero_empty_sha12(
    repo_merkle_journal: Any,
) -> None:
    from dreamland.bus_relay import (
        MAX_DRP50_INLINE_BYTES,
        MAX_REPO_API_MANIFEST_BYTES,
        build_repo_api_manifest,
        pack_drp50_delta_envelope,
        validate_awakening_packet,
    )
    from dream_mcp.json_strict import strict_json_dumps

    manifest = build_repo_api_manifest()
    assert len(strict_json_dumps(manifest).encode("utf-8")) <= MAX_REPO_API_MANIFEST_BYTES
    modules = manifest["modules"]
    multi_symbol_modules = [
        info for info in modules.values() if len(info["c"]) > 1 or len(info["f"]) > 1
    ]
    assert len(multi_symbol_modules) >= 5
    for info in modules.values():
        assert len(info["c"]) <= 6
        assert len(info["f"]) <= 6

    sidecars = REPO_ROOT / "docs" / "dreamland" / "sidecars"
    cap_path = REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"
    sc_path = REPO_ROOT / "docs" / "dreamland" / "AUTONOMY_SCORECARD.md"
    reeval_path = REPO_ROOT / "docs" / "dreamland" / "WORLD_MODEL_REEVALUATION.md"

    snap = strict_json_loads((sidecars / "latest_snapshot.json").read_text(encoding="utf-8"))
    cap = strict_json_loads(cap_path.read_text(encoding="utf-8"))
    rank = int(cap["svd_core_telemetry"]["compressed_effective_rank"])
    assert rank >= 49

    hmt = snap["hierarchical_mpc_telemetry"]
    assert hmt["privileged_z_drift_hidden"] is True
    assert hmt["latent_observer_r2"] >= 0.70
    assert hmt["latent_blind_mpc_refuted"] is True
    assert hmt["fixed_setpoint_windup_refuted"] is True
    assert hmt["hierarchical_terms_consolidated"] >= 2
    assert hmt["hierarchical_cost_reduction_pct"] >= 45.0
    assert hmt["quiescent_convergence_verified"] is True
    assert hmt["final_homeostatic_state"] == "QUIESCENT"
    assert hmt["ttt_core_drift_fro"] < 1e-11
    assert hmt["continuous_mutants_killed_ratio"] == 1.0
    assert hmt["post_v53_effective_rank"] >= 49
    assert hmt["zero_empty_sha12_verified"] is True

    mb = snap["autonomy_scorecard"]["metric_breakdown"]
    assert mb["ENR"] == 1.0
    assert mb["CPRR"] >= 0.60
    assert mb["A_dreamland"] >= 0.91

    pkt = pack_drp50_delta_envelope(
        prev_head_sha256="a" * 64,
        merkle_head_sha256="b" * 64,
        merkle_verified=True,
        total_entries=len(repo_merkle_journal.entries),
        sidecar_uris={"snapshot": "gs://b/s.json"},
        sidecar_sha256s={"snapshot": "c" * 64},
        simd_pytest_telemetry=snap["simd_pytest_telemetry"],
        mcp_endpoint_telemetry={
            "tool_name": "query_dreamland_hippocampus",
            "registered_in_server": True,
            "sample_query_leakage_l2": 1e-16,
        },
        repo_api_manifest=manifest,
        live_autonomy_score=mb,
        wake_capsule=cap,
        delta_concepts=snap["delta_concepts"],
        delta_operators=snap["delta_operators"],
        delta_theorems=snap["delta_theorems"],
        delta_journal_entries=snap["cycle_journal_entries"],
        hierarchical_mpc_telemetry=hmt,
    )
    validate_awakening_packet(pkt)
    assert len(strict_json_dumps(pkt).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert all(len(e["entry_sha12"]) == 12 for e in pkt["delta_journal_entries"])
    assert all(len(t["sha12"]) == 12 and t["probes"] >= 64 and t["kill_ratio"] == 1.0 for t in pkt["delta_theorems"])
    assert all(op["concept_id"] and op["parents"] for op in pkt["delta_operators"])

    sc_text = sc_path.read_text(encoding="utf-8")
    assert all(tok in sc_text for tok in ("v5.3", "v5.2", "v5.1", "v5.0", "ENR = 1.0000"))
    reeval_text = reeval_path.read_text(encoding="utf-8")
    assert "Active Fisher-MPC" in reeval_text
    assert "Dual-Control MPC" in reeval_text
    assert "Hierarchical" in reeval_text

    assert repo_merkle_journal.verify_merkle_chain() is True
    plans_by_id = {p.plan_id: p.status for p in repo_merkle_journal.get_horizon_plans()}
    assert plans_by_id.get("PLAN-54_HIERARCHICAL_MULTI_TIMESCALE_HOMEOSTATIC_MPC") == "FULFILLED"
    vol3_text = "\n".join(e.title for e in repo_merkle_journal.entries_for_volume("VOL-III_THEOREMS"))
    for tid in ("CONJ-AUTO-65", "CONJ-AUTO-66", "CONJ-AUTO-67"):
        assert tid in vol3_text


def test_v53_cli_heartbeat_hierarchical_mpc_json_smoke(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    v53_hierarchical_mpc_bundle: dict[str, Any],
) -> None:
    _ = v53_hierarchical_mpc_bundle
    from dreamland.bus_relay import MAX_DRP50_INLINE_BYTES, validate_awakening_packet
    from dreamland.cli import _run_v2_subcommand
    from dream_mcp.json_strict import strict_json_dumps

    jdir = _copy_v42_prefix_journals(tmp_path / "v53_cli_j", count=353)
    sdir = tmp_path / "v53_cli_s"
    rc = _run_v2_subcommand(
        [
            "heartbeat",
            "--hierarchical-mpc",
            "--journals-dir",
            str(jdir),
            "--sidecars-dir",
            str(sdir),
            "--scorecard-out",
            str(tmp_path / "SC_V53.md"),
            "--reevaluation-out",
            str(tmp_path / "REEVAL_V53.md"),
            "--capsule-out",
            str(tmp_path / "CAP_V53.json"),
            "--brief-out",
            str(tmp_path / "BRF_V53.md"),
            "--prior-capsule",
            str(REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"),
            "--json",
        ]
    )
    assert rc == 0
    pkt = strict_json_loads(capsys.readouterr().out)
    validate_awakening_packet(pkt)
    assert len(strict_json_dumps(pkt).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    hmt = pkt["hierarchical_mpc_telemetry"]
    assert hmt["post_v53_effective_rank"] == 49
    assert hmt["hierarchical_cost_reduction_pct"] >= 45.0
    assert hmt["latent_observer_r2"] >= 0.70
    assert hmt["zero_empty_sha12_verified"] is True
    assert pkt["live_autonomy_score"]["ENR"] == 1.0
    assert pkt["live_autonomy_score"]["CPRR"] >= 0.60
    assert pkt["live_autonomy_score"]["A_dreamland"] >= 0.91


# ==============================================================================
# Section 26: Project Dreamland v6.0 Sovereign @Dream & MCP Cortex
# ==============================================================================


def test_v60_cli_heartbeat_at_dream_json_smoke(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dreamland.bus_relay import MAX_DRP50_INLINE_BYTES, validate_awakening_packet
    from dreamland.cli import _run_v2_subcommand
    from dream_mcp.json_strict import strict_json_dumps

    jdir = _copy_v42_prefix_journals(tmp_path / "v60_cli_j", count=367)
    sdir = tmp_path / "v60_cli_s"
    rc = _run_v2_subcommand(
        [
            "heartbeat",
            "--at-dream",
            "--journals-dir",
            str(jdir),
            "--sidecars-dir",
            str(sdir),
            "--scorecard-out",
            str(tmp_path / "SC_V60.md"),
            "--capsule-out",
            str(tmp_path / "CAP_V60.json"),
            "--brief-out",
            str(tmp_path / "BRF_V60.md"),
            "--prior-capsule",
            str(REPO_ROOT / "docs" / "dreamland" / "HIPPOCAMPUS_WAKE_CAPSULE.json"),
            "--json",
        ]
    )
    assert rc == 0
    pkt = strict_json_loads(capsys.readouterr().out)
    validate_awakening_packet(pkt)
    assert len(strict_json_dumps(pkt).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    adt = pkt["at_dream_mcp_telemetry"]
    assert adt["mcp_server_name"] == "Dream"
    assert len(adt["tool_names"]) == 7
    assert adt["post_v60_effective_rank"] == 50
    assert adt["overlay_crdt_cas_verified"] is True
    assert adt["qr_svd_merge_core_drift_fro"] < 1e-11
    assert adt["six_gate_crucible_verified"] is True
    assert adt["physical_flip_risk_gate_verified"] is True
    assert adt["mtl_hypervisor_verified"] is True
    assert adt["zero_empty_sha12_verified"] is True
    assert pkt["live_autonomy_score"]["ENR"] == 1.0
    assert pkt["live_autonomy_score"]["A_dreamland"] >= 0.92


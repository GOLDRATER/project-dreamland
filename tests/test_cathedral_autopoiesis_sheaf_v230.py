"""Project Dreamland v23.0.0 — Cathedral Phase IV Autopoiesis, Sheaf H^1, Hyperbolic-DenseAM & Forager Tests (PLAN-106)."""

from __future__ import annotations

from fractions import Fraction
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import re
import shutil

from fastapi.testclient import TestClient
import numpy as np
import pytest

from dream_mcp import DREAM_RESOURCE_NAME, VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autopoietic_upgrader import (
    AutopoieticKernelUpgrader,
    ConstitutionalK0PinVerifier,
    S1_SOLVER_LEAF_REGISTRY,
    Z3CathedralAutopoiesisSaboteurGate,
    ZeroPreseededPin04ForagerAstAuditor,
    promote_cathedral_v230_theorems,
    run_cathedral_v230_audit,
    run_cathedral_v230_mutant_kill_audit,
    verify_inbound_autopoietic_upgrade_payload,
)
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v230_markdown,
    render_notebook_v9_to_v230_omnibus_markdown,
)
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cellular_sheaf_cohomology import (
    CellularSheafCohomologyAuditor,
    CellularSheafComplex,
)
from dreamland.cli import main as cli_main
from dreamland.code_wizard import A2APeerHandshakeVerifier
from dreamland.epistemic_capsules import bundle_and_verify_cathedral_v230_capsules
from dreamland.epistemic_humility import audit_cathedral_v230_theorems
from dreamland.hippocampus import EpistemicHippocampusBridge
from dreamland.hyperbolic_dense_hippocampus import (
    HyperbolicDenseAMHippocampus,
    poincare_to_weierstrass_lorentz_exact,
    weierstrass_lorentz_chord_gap,
)
from dreamland.l4_gpu_runner import (
    execute_live_cathedral_v230_w11_campaign,
    read_latest_cathedral_autopoiesis_l4_receipt,
)
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.protentional_forager import (
    ForagingCandidate,
    ProtentionalSubmodularForager,
    build_default_open_spark_candidates,
    run_blind_three_lab_sweep,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_sync_script():
    spec = importlib.util.spec_from_file_location(
        "sync_cockpit_drive_feed",
        REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ==============================================================================
# Fast In-Process Suite (>= 22 tests, zero subprocess.run calls)
# ==============================================================================


def test_v230_version_pins_and_constitution_surface() -> None:
    assert VERSION == "23.0.0"
    assert importlib.metadata.version("project-dreamland") == "23.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "23.0.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini_lines) <= 300
    assert "v23.0.0" in gemini_lines[0] and "PLAN-106" in gemini_lines[2]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v23.0.0" in readme and "PLAN-106" in readme
    yaml_t = (REPO_ROOT / "infra" / "cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v23.0.0" in yaml_t and "version: v23-0-0" in yaml_t
    for df_name in ("Dockerfile", "Dockerfile.dream"):
        df_t = (REPO_ROOT / df_name).read_text(encoding="utf-8")
        assert "VERSION == '23.0.0'" in df_t
        assert "Z3CathedralAutopoiesisSaboteurGate" in df_t
        assert "capture_beam_pro_sbs_stills.sh" in df_t
    dl4 = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "Z3CathedralAutopoiesisSaboteurGate" in dl4
    dm = (REPO_ROOT / "scripts" / "deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v23-0-0" in dm
    ds = (REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w11-cathedral" in ds and "run-w11-cathedral-burst" in ds
    pr = (REPO_ROOT / "scripts" / "provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v23.0.0" in pr


def test_v230_repo_api_manifest_under_8kb() -> None:
    manifest = build_repo_api_manifest(REPO_ROOT / "src" / "dreamland")
    compact = json.dumps(manifest, separators=(",", ":"), sort_keys=True)
    assert len(compact.encode("utf-8")) <= 8192


def test_v230_k0_pin_verifier_immutable_and_blocks_tamper() -> None:
    verifier = ConstitutionalK0PinVerifier(REPO_ROOT)
    snap = verifier.verify_integrity()
    assert snap["ok"] is True and snap["pinned_k0_module_count"] >= 8 and snap["self_pinned"] is True
    allowed_s1, reason_s1 = verifier.check_target_allowed(
        target_module="src/dreamland/code_wizard.py", target_tier="S1"
    )
    assert allowed_s1 is True and reason_s1 == "S1_LEAF_ALLOWED"
    blocked_k0, reason_k0 = verifier.check_target_allowed(
        target_module="src/dreamland/lean4_proof_kernel.py", target_tier="K0"
    )
    assert blocked_k0 is False and "K0" in reason_k0
    blocked_sneaky, _ = verifier.check_target_allowed(
        target_module="src/dream_mcp/scrubber.py", target_tier="S1"
    )
    assert blocked_sneaky is False


def test_v230_s1_swar_qf_bv_bisimulation_and_bug_catch() -> None:
    assert len(S1_SOLVER_LEAF_REGISTRY) >= 4
    upg = AutopoieticKernelUpgrader(repo_root=REPO_ROOT)
    ok_res = upg.verify_bisimulation_swar_leaf(inject_bug=False)
    assert ok_res["ok"] is True
    assert ok_res["z3_qf_bv_unsat_verified"] is True
    assert ok_res["shift_clamp_unsat_verified"] is True
    assert ok_res["pareto_improved"] is True
    bug_res = upg.verify_bisimulation_swar_leaf(inject_bug=True)
    assert bug_res["ok"] is False and bug_res["bug_caught_as_sat"] is True


def test_v230_s1_conservative_extension_strict_superset_and_regression_block() -> None:
    upg = AutopoieticKernelUpgrader(repo_root=REPO_ROOT)
    ok_res = upg.verify_conservative_extension_ranker(inject_regression=False)
    assert ok_res["ok"] is True
    assert ok_res["regressions_count"] == 0
    assert ok_res["strict_superset"] is True
    reg_res = upg.verify_conservative_extension_ranker(inject_regression=True)
    assert reg_res["ok"] is False and reg_res["regressions_count"] >= 1


def test_v230_inbound_upgrade_quarantine_and_a2a_verifier() -> None:
    valid_payload = {
        "target_tier": "S1",
        "target_module": "src/dreamland/code_wizard.py",
        "mode": "MODE_BISIMULATION",
        "leaf_id": "swar_monomial_degree_dominance_mask",
        "inject_overflow_bug": False,
        "baseline_bit_ops": 112,
        "candidate_bit_ops": 4,
    }
    ok_in = verify_inbound_autopoietic_upgrade_payload(valid_payload)
    assert ok_in["ok"] is True and ok_in["local_z3_proved"] is True
    bad_k0 = verify_inbound_autopoietic_upgrade_payload(
        {**valid_payload, "target_tier": "K0", "target_module": "src/dreamland/lean4_proof_kernel.py"}
    )
    assert bad_k0["ok"] is False
    bad_bug = verify_inbound_autopoietic_upgrade_payload({**valid_payload, "inject_overflow_bug": True})
    assert bad_bug["ok"] is False
    a2a = A2APeerHandshakeVerifier()
    a2a_ok = a2a.verify_oci_autopoietic_upgrade_capsule(
        {**valid_payload, "z3_qf_bv_unsat_verified": True, "pareto_improved": True}
    )
    assert a2a_ok["ok"] is True and a2a_ok["ingress_taint_level"] == 3 and a2a_ok["verified_taint_level"] == 0
    a2a_spoof = a2a.verify_oci_autopoietic_upgrade_capsule(
        {**valid_payload, "claimed_taint_level": 0, "z3_qf_bv_unsat_verified": False}
    )
    assert a2a_spoof["ok"] is False and a2a_spoof["reason"] == "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED"


def test_v230_hyperbolic_dense_am_beats_linear_svd_crowded_bundle() -> None:
    rng = np.random.default_rng(20262300)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)))
    hippo = HyperbolicDenseAMHippocampus(u_core, beta=24.0, seed=2300)
    rep = hippo.run_crowded_bundle_benchmark(num_memories=640, num_clusters=16, num_probes=96, noise_std=0.08, beta=24.0)
    assert rep["ok"] is True
    assert rep["memory_count"] >= 512
    assert rep["hyperbolic_dense_am_beats_linear_svd_verified"] is True
    assert rep["max_core_leakage_l2"] < 1e-14
    assert rep["u_core_drift_fro"] < 1e-12


def test_v230_hippocampus_bridge_recall_hyperbolic_dense_am() -> None:
    bridge = EpistemicHippocampusBridge.from_journals(
        REPO_ROOT / "docs" / "dreamland" / "journals", d_in=128, d_core=12, seed=42
    )
    rng = np.random.default_rng(7)
    pats = rng.standard_normal((128, 32))
    q = pats[:, 5] + 0.05 * rng.standard_normal(128)
    res = bridge.recall_hyperbolic_dense_am(q, pats, beta=24.0)
    assert res["top_index"] == 5
    assert res["max_core_leakage_l2"] < 1e-14
    assert res["u_core_drift_fro"] < 1e-12


def test_v230_weierstrass_lorentz_depth20_nan_free_vs_float32_underflow() -> None:
    rng = np.random.default_rng(2301)
    u_core, _ = np.linalg.qr(rng.standard_normal((64, 8)))
    hippo = HyperbolicDenseAMHippocampus(u_core, seed=2300)
    tree = hippo.audit_weierstrass_lorentz_tree_fiber(depth=20, dim=8, step_rapidity=1.0)
    assert tree["ok"] is True
    assert tree["float64_nan_free"] is True
    assert tree["max_rel_sheet_invariant_err"] < 1e-12
    assert tree["float32_poincare_rim_underflow_detected"] is True
    assert tree["float32_underflow_depth"] is not None and tree["float32_underflow_depth"] <= 20
    assert tree["exact_rational_sheet_verified"] is True
    assert tree["exact_rational_chord_verified"] is True


def test_v230_cellular_sheaf_10_cortical_triangles_and_stealth_loop() -> None:
    aud = CellularSheafCohomologyAuditor()
    full = aud.run_full_audit(repo_root=REPO_ROOT)
    assert full["ok"] is True
    assert full["cellular_sheaf_h1_holonomy_gate_verified"] is True
    assert full["cortical_5lobe_audit"]["triangle_count"] == 10
    assert full["min_5x5_cortical_bridge_affinity"] >= 0.35
    bench = full["bench_triangle_audit"]
    assert bench["pairwise_naive_gate_passed"] is True
    assert bench["h1_contradiction_caught"] is True
    assert bench["h1_cycle_dim"] == 2
    assert bench["h1_harmonic_norm_adv"] > 0.5
    assert bench["face_holonomy_adv_ms"] > bench["u95_ms"]


def test_v230_protentional_submodular_forager_and_zero_daemon() -> None:
    cands = build_default_open_spark_candidates()
    forager = ProtentionalSubmodularForager((1.0, 1.0, 1.0, 1.0))
    rep = forager.verify_submodularity_and_greedy_ratio(cands, budget_k=3, max_cost_usd=0.05)
    assert rep["ok"] is True
    assert rep["submodularity_verified"] is True
    assert rep["idle_background_daemons"] == 0
    assert rep["greedy_to_opt_ratio"] >= rep["theoretical_floor_1_minus_inv_e"]


def test_v230_blind_three_lab_sweep_and_zero_lexeme_ast() -> None:
    ast_aud = ZeroPreseededPin04ForagerAstAuditor().audit_forager_source()
    assert ast_aud["ok"] is True and ast_aud["violations"] == []
    sweep = run_blind_three_lab_sweep()
    assert sweep["ok"] is True
    assert sweep["labs_swept_count"] == 3
    assert sweep["laws_recovered_count"] == 3
    assert sweep["decoys_rejected_count"] == 3
    assert sweep["spurious_noise_laws_admitted"] == 0


def test_v230_conj_auto_140_141_142_lean4_zero_sorry() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    for fn in (
        lk.prove_conj140_weierstrass_lorentz_hyperboloid_chord_positivstellensatz,
        lk.prove_conj141_cellular_sheaf_dirichlet_and_h1_holonomy_sos,
        lk.prove_conj142_protentional_submodular_fisher_diminishing_returns,
    ):
        res = fn()
        assert res["ok"] is True and res["sorry_axioms_admitted"] == 0


def test_v230_promote_theorems_and_conj116_unminted() -> None:
    pr = promote_cathedral_v230_theorems()
    assert pr["ok"] is True
    assert pr["promoted_theorem_ids"] == ["CONJ-AUTO-140", "CONJ-AUTO-141", "CONJ-AUTO-142"]
    assert "CONJ-AUTO-116" not in pr["promoted_theorem_ids"]
    assert pr["conj_auto_116_reserved_unminted"] is True
    assert pr["sorry_axioms_admitted"] == 0
    assert pr["min_taste_score"] >= 0.45


def test_v230_epistemic_humility_and_4_oci_capsules() -> None:
    hum = audit_cathedral_v230_theorems()
    assert hum["ok"] is True
    assert hum["false_pin04_novelty_claims"] == 0
    assert hum["oci_iroh_blake3_v230_capsules_verified"] is True
    for tid in ("CONJ-AUTO-140", "CONJ-AUTO-141", "CONJ-AUTO-142"):
        assert hum["theorem_classifications"][tid] == "CLASSICAL_STRUCTURAL_REDISCOVERY"
    caps = bundle_and_verify_cathedral_v230_capsules()
    assert caps["ok"] is True
    assert caps["capsules_verified_count"] == 4
    assert caps["k0_upgrade_capsule_blocked"] is True


def test_v230_z3_12_trap_saboteur_gate_and_parity() -> None:
    gate = Z3CathedralAutopoiesisSaboteurGate().run_all_traps()
    assert gate["ok"] is True
    assert gate["cathedral_v230_z3_traps_caught"] == 12
    assert gate["z3_python_parity_100pct"] is True


def test_v230_mutant_kill_10_of_10() -> None:
    mut = run_cathedral_v230_mutant_kill_audit(repo_root=REPO_ROOT)
    assert mut["ok"] is True
    assert mut["mutants_killed"] == 10 and mut["mutants_total"] == 10
    assert mut["cathedral_v230_mutant_kill_ratio"] == 1.0


def test_v230_cached_master_audit_ok() -> None:
    aud = run_cathedral_v230_audit(repo_root=REPO_ROOT)
    assert aud["ok"] is True
    assert aud["stratified_k0_s1_autopoiesis_verified"] is True
    assert aud["hyperbolic_dense_am_beats_linear_svd_verified"] is True
    assert aud["cellular_sheaf_h1_holonomy_gate_verified"] is True
    assert aud["protentional_submodular_forager_verified"] is True
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["cathedral_v230_z3_traps_caught"] == 12
    assert aud["cathedral_v230_mutant_kill_ratio"] == 1.0


def test_v230_at_dream_actions_and_exact_10_tools() -> None:
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert DREAM_RESOURCE_NAME == "Dream"
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    aud = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "CATHEDRAL_V230_AUDIT"})
    assert aud["ok"] is True and aud["overlay_mutated"] is False
    assert aud["cathedral_v230_z3_traps_caught"] >= 12
    assert aud["cathedral_v230_mutant_kill_ratio"] == 1.0
    assert aud["conj_auto_116_reserved_unminted"] is True
    rd = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_CATHEDRAL_V230_L4"})
    assert rd["ok"] is True and rd["overlay_mutated"] is False
    assert rd["at_dream_direct_cathedral_v230_read_verified"] is True
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v230_health_endpoint_no_name_error() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=store)
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["version"] == "23.0.0"
    assert body["tool_count"] == 10
    assert body["cathedral_v230_ready"] is True
    assert isinstance(body["cathedral_v230_telemetry"], dict)
    assert body["cathedral_v230_telemetry"]["cathedral_v230_z3_traps_caught"] >= 12


def test_v230_webgpu_panel_17_strict_text_content() -> None:
    html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-cathedral-v230-autopoiesis-sheaf"' in html
    assert 'data-panel-slot="17"' in html
    assert "renderCathedralV230" in html
    assert "innerHTML" not in html


def test_v230_cli_cathedral_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["cathedral-v230", "--action", "audit", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["cathedral_v230_z3_traps_caught"] == 12
    assert payload["cathedral_v230_mutant_kill_ratio"] == 1.0


def test_v230_sync_cockpit_header_matches_live_revision_and_zero_drive_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    from dream_mcp.scrubber import scrub_text

    mod = _load_sync_script()
    monkeypatch.setenv("DREAMLAND_DISABLE_DRIVE_SYNC", "1")
    res = mod.sync_cockpit_drive_feed(
        REPO_ROOT,
        cloud_run_revision_override="dream-mcp-cortex-00051-v23",
        apply_update=False,
    )
    assert res["ok"] is True
    assert res["cloud_run_revision"] == "dream-mcp-cortex-00051-v23"
    assert res["cockpit_drive_post_deploy_header_matches_live_revision"] is True
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        cloud_run_revision_override="dream-mcp-cortex-00051-v23",
        version="23.0.0",
    )
    assert "- Cloud Run Revision: `dream-mcp-cortex-00051-v23`" in md
    assert "Latest Cathedral Phase IV" in md
    assert "NOTEBOOK_V9_TO_V230_OMNIBUS.md" in json.dumps(mod.NOTEBOOK_SYNC_TARGETS)
    # No raw Google Drive IDs or URLs inside script or generated markdown.
    scrub_text(md, "feed.md")
    assert "drive.google.com" not in md
    script_src = (REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py").read_text(encoding="utf-8")
    assert "target_id_sha256_12" in script_src


def test_v230_notebook_delta_and_omnibus_renderers() -> None:
    jdir = REPO_ROOT / "docs" / "dreamland" / "journals"
    d = render_notebook_delta_v180_to_v230_markdown(jdir, REPO_ROOT)
    o = render_notebook_v9_to_v230_omnibus_markdown(jdir, REPO_ROOT, theorems=[])
    assert d["ok"] is True and "v23.0.0" in d["markdown"] and "PLAN-106" in d["markdown"]
    assert o["ok"] is True and o["omnibus_h1_banner_synced"] is True


# ==============================================================================
# Deep-Tier Suite (>= 13 tests, <= 120.0s cumulative)
# ==============================================================================


@pytest.mark.deep
@pytest.mark.parametrize("seed", [2300, 2305, 2311])
def test_v230_deep_dense_am_multi_seed_beats_svd(seed: int) -> None:
    rng = np.random.default_rng(seed)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)))
    hippo = HyperbolicDenseAMHippocampus(u_core, beta=28.0, seed=seed)
    rep = hippo.run_crowded_bundle_benchmark(num_memories=640, num_clusters=16, num_probes=96, noise_std=0.09, beta=28.0)
    assert rep["ok"] is True
    assert rep["hyperbolic_dense_am_beats_linear_svd_verified"] is True
    assert rep["max_core_leakage_l2"] < 1e-14


@pytest.mark.deep
@pytest.mark.parametrize("dim", [4, 8, 16])
def test_v230_deep_weierstrass_lorentz_exact_rational_dims(dim: int) -> None:
    u_q = tuple(Fraction(1, 2 + i) if i < 4 else Fraction(0) for i in range(dim))
    v_q = tuple(Fraction(-1, 3 + i) if i < 4 else Fraction(0) for i in range(dim))
    tu, zu = poincare_to_weierstrass_lorentz_exact(u_q)
    tv, zv = poincare_to_weierstrass_lorentz_exact(v_q)
    assert tu * tu - sum(x * x for x in zu) == Fraction(1)
    assert tv * tv - sum(x * x for x in zv) == Fraction(1)
    su = sum(x * x for x in u_q)
    sv = sum(x * x for x in v_q)
    diff2 = sum((a - b) * (a - b) for a, b in zip(u_q, v_q))
    lhs = (tu * tv - sum(a * b for a, b in zip(zu, zv)) - Fraction(1)) * (Fraction(1) - su) * (Fraction(1) - sv)
    assert lhs == Fraction(2) * diff2
    gap = weierstrass_lorentz_chord_gap(float(tu), np.array([float(x) for x in zu]), float(tv), np.array([float(x) for x in zv]))
    assert gap > 0.0


@pytest.mark.deep
@pytest.mark.parametrize("seed", [11, 29])
def test_v230_deep_cellular_sheaf_random_spd_hodge_exactness(seed: int) -> None:
    rng = np.random.default_rng(seed)
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B"), ("B", "C"), ("C", "A"), ("A", "D"), ("D", "B")]
    faces = [("A", "B", "C")]
    covs = []
    for _ in edges:
        m = rng.normal(0.0, 0.25, size=(3, 3))
        covs.append(m @ m.T + 0.2 * np.eye(3))
    sh = CellularSheafComplex(nodes, edges, faces, stalk_dim=3, edge_covariances=covs)
    assert sh.d1_d0_err < 1e-13
    x = rng.normal(0.0, 1.0, size=12)
    de = sh.dirichlet_energy(x)
    assert de["relative_residual"] < 1e-12 and de["nonnegative"] is True
    an = sh.analyze_one_cochain(sh.delta_0 @ x)
    assert an["max_abs_face_holonomy"] < 1e-12 and an["non_exact_cochain_norm"] < 1e-12


@pytest.mark.deep
@pytest.mark.parametrize("budget_usd", [0.03, 0.06, 0.12])
def test_v230_deep_submodular_forager_budget_sweep(budget_usd: float) -> None:
    cands = build_default_open_spark_candidates()
    forager = ProtentionalSubmodularForager((1.0, 1.0, 1.0, 1.0))
    rep = forager.verify_submodularity_and_greedy_ratio(cands, budget_k=3, max_cost_usd=budget_usd)
    assert rep["ok"] is True
    assert rep["submodularity_verified"] is True
    assert rep["greedy_to_opt_ratio"] >= rep["theoretical_floor_1_minus_inv_e"]


@pytest.mark.deep
def test_v230_deep_w11_local_two_burst_campaign() -> None:
    res = execute_live_cathedral_v230_w11_campaign(
        repo_root=REPO_ROOT,
        l4_burst_mode="local-sim",
        bursts=2,
        budget_cap_usd=0.25,
        persist_gcs=False,
        is_self_check=True,
    )
    assert res["ok"] is True
    assert res["l4_w11_bursts_completed"] == 2
    assert res["total_w11_gpu_worlds"] >= 2048
    assert res["total_w11_dpp_branches"] >= 32
    assert res["total_w11_fuzz_inputs"] >= 4096
    assert res["total_w11_fuzz_crashes"] == 0
    assert res["w11_settled_usd"] <= 0.25
    assert res["active_escrow_reserved_usd"] == 0.0
    assert read_latest_cathedral_autopoiesis_l4_receipt is not None


@pytest.mark.deep
def test_v230_deep_full_cathedral_epoch_end_to_end_36_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
    w11_stub = {
        "run_id": "W11-TEST-LOCAL",
        "l4_w11_bursts_completed": 2,
        "all_bursts_nvidia_l4_attested": True,
        "total_w11_gpu_worlds": 262144,
        "total_w11_dpp_branches": 256,
        "total_w11_fuzz_inputs": 524288,
        "total_w11_fuzz_crashes": 0,
        "w11_settled_usd": 0.05,
        "active_escrow_reserved_usd": 0.0,
    }
    res = FreeRunningAutonomyHarness.run_cathedral_v230_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "WAKE_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        morning_postcard_path=tmp_path / "latest_morning_postcard.json",
        delta_v180_v230_path=tmp_path / "DELTA.md",
        omnibus_v230_path=tmp_path / "OMNIBUS.md",
        live_overlay_path=sdir / "live_overlay_state.json",
        latest_cathedral_autopoiesis_l4_receipt=w11_stub,
        repo_root=REPO_ROOT,
        write_docs=False,
        simd_pytest_telemetry={"passed": 908, "failed": 0, "full_suite_duration_s": 12.0},
        deep_tier_pytest_passed=265,
        deep_tier_duration_s=60.0,
        cockpit_drive_post_deploy_header_matches_live_revision=True,
        cloud_run_deployed_v230=True,
        cloud_run_revision="dream-mcp-cortex-00051-v23",
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 36
    assert not res["acceptance_predicate_report"]["failures"]
    assert res["cathedral_v230_telemetry"]["total_theorems_indexed"] >= 141
    assert res["cathedral_v230_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert res["cathedral_v230_telemetry"]["effective_svd_rank"] >= 80
    assert res["cathedral_v230_telemetry"]["min_5x5_cortical_bridge_affinity"] >= 0.35

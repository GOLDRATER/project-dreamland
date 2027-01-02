"""Project Dreamland v25.0.0 — Wave V Sovereign Frontier Expedition Test Suite (PLAN-113 / WO-DRM-051)."""

from __future__ import annotations

import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.active_causal_scientist import (
    ActiveCausalScientist,
    compute_gram_det_boost_sos,
)
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v250_markdown,
    render_notebook_v9_to_v250_omnibus_markdown,
)
from dreamland.autopoietic_upgrader import AutopoieticKernelUpgrader, S1_SOLVER_LEAF_REGISTRY
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.concept_tower_genesis import (
    WAVE5_MOP_SPECS,
    EndogenousConceptTowerGenesis,
    Z3Wave5FrontierV250SaboteurGate,
    promote_wave5_v250_theorems,
    run_wave5_v250_audit,
    run_wave5_v250_mutant_kill_audit,
    verify_expanded_256_basis_and_noise_abstention,
    verify_monitored_multivar_512node_crucible,
)
from dreamland.discrete_information_geometry import (
    build_krawtchouk_matrix_int,
    fisher_2bin_loss_sedrakyan,
    verify_discrete_information_geometry_suite,
    verify_krawtchouk_involution_and_macwilliams,
    verify_quad_2x2_pixel_binning_fisher_loss,
)
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness
from dreamland.epistemic_capsules import bundle_and_verify_wave5_v250_capsules, verify_webgpu_observatory_asset
from dreamland.epistemic_humility import audit_wave5_v250_theorems
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    execute_live_wave5_v250_w16_campaign,
    read_latest_wave5_v250_l4_receipt,
)
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.lie_poisson_chromatic_frontier import (
    evaluate_multicct_von_kries_cross_ratio,
    refute_free_euler_norm_under_gravity_torque,
    scalar_se3_lie_poisson_helicity_step,
    vectorized_se3_lie_poisson_helicity_step,
    verify_se3_and_multicct_suite,
)
from dreamland.mcp_apps_bridge import render_generative_ui_capsule_widget_html

REPO_ROOT = Path(__file__).resolve().parents[1]
JOURNALS_DIR = REPO_ROOT / "docs" / "dreamland" / "journals"


# ==============================================================================
# Fast-tier unit & contract tests (>= 28)
# ==============================================================================


def test_v250_version_metadata_docs_and_manifest_budget() -> None:
    assert VERSION == "25.0.0"
    assert importlib.metadata.version("project-dreamland") == "25.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "25.0.0"' in pp and "PLAN-113" in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini) <= 300
    assert "v25.0.0" in gemini[0]
    for plan in ("PLAN-113", "PLAN-112", "PLAN-111", "PLAN-110", "PLAN-109"):
        assert plan in gemini[2]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v25.0.0" in readme and "PLAN-113" in readme
    edges = (REPO_ROOT / "docs" / "dreamland" / "ARCHITECTURAL_EDGES_AND_BOUNDS_V232.md").read_text(encoding="utf-8")
    assert "## 7. Wave V Sovereign Frontier" in edges and "v25.0.0" in edges
    manifest = build_repo_api_manifest(REPO_ROOT / "src" / "dreamland")
    raw = json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8")
    assert len(raw) <= 8192, f"API manifest exceeded 8192 B: {len(raw)}"


def test_v250_dockerfiles_yaml_and_deploy_scripts_parity() -> None:
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert df == dfd, "Dockerfile and Dockerfile.dream must remain byte-identical"
    assert "VERSION == '25.0.0'" in df and "Z3Wave5FrontierV250SaboteurGate" in df and "precheck_multicct_led_cohort.py" in df
    df_l4 = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "VERSION == '25.0.0'" in df_l4 and "Z3Wave5FrontierV250SaboteurGate" in df_l4 and "precheck_multicct_led_cohort.py" in df_l4
    yaml_t = (REPO_ROOT / "infra" / "cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v25.0.0" in yaml_t and "version: v25-0-0" in yaml_t
    dm = (REPO_ROOT / "scripts" / "deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v25-0-0" in dm
    ds = (REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w16-wave5" in ds and "run-w16-wave5-burst" in ds and "version=v25-0-0" in ds
    pr = (REPO_ROOT / "scripts" / "provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v25.0.0" in pr and "PLAN-95..113" in pr


def test_v250_sync_script_zero_external_coupling_and_notebook_targets() -> None:
    sync_txt = (REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py").read_text(encoding="utf-8")
    assert "goldrater" not in sync_txt.lower()
    assert "NOTEBOOK_DELTA_V180_TO_V250_WAVE5_SOVEREIGN_FRONTIER.md" in sync_txt
    assert "NOTEBOOK_V9_TO_V250_OMNIBUS.md" in sync_txt
    assert "LATEST_WAVE5_V250_L4_RECEIPT_BLOB" in sync_txt


def test_v250_exact_10_sorted_dream_tools() -> None:
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert "dream_bicameral_crucible" in DREAM_TOOL_NAMES
    assert "dream_open_collider" in DREAM_TOOL_NAMES


def test_v250_concept_tower_mop90_93_and_depth4_composition() -> None:
    ct = EndogenousConceptTowerGenesis()
    mat = ct.materialize_wave5_mop_tower()
    assert mat["ok"] is True
    assert mat["max_mop_id"] >= 93
    assert len(mat["minted_operator_ids"]) == len(WAVE5_MOP_SPECS) == 4
    assert mat["concept_tower_depth4_composition_verified"] is True
    assert mat["depth4_composition"]["cauchy_binet_depth"] >= 4
    assert mat["depth4_composition"]["dual_sedrakyan_depth"] >= 4
    assert mat["depth4_composition"]["mutant_kill_ratio"] == 1.0
    assert all(mat["promotion_guards"].values())


def test_v250_concept_tower_blocks_taint3_unproved_and_conj116_case_insensitive() -> None:
    from dreamland.ast_mdl import ConceptLibrary

    ct = EndogenousConceptTowerGenesis()
    for tid in ("CONJ-AUTO-116", "conj-auto-116"):
        with pytest.raises(ValueError, match="FORBIDDEN_CONJ_AUTO_116"):
            ct.register_operator(
                library=ConceptLibrary(),
                existing_operator_ids=["MOP_89_X"],
                spec={**WAVE5_MOP_SPECS[0], "concept_id": "bad116", "theorem_id": tid},
            )
    with pytest.raises(ValueError, match="FORBIDDEN_TAINT3"):
        ct.register_operator(
            library=ConceptLibrary(),
            existing_operator_ids=["MOP_89_X"],
            spec={**WAVE5_MOP_SPECS[0], "concept_id": "badt3"},
            taint_level=3,
        )
    with pytest.raises(ValueError, match="FORBIDDEN_UNPROVED"):
        ct.register_operator(
            library=ConceptLibrary(),
            existing_operator_ids=["MOP_89_X"],
            spec={**WAVE5_MOP_SPECS[0], "concept_id": "badunp"},
            verified_proof=False,
        )


def test_v250_expanded_256_basis_open_collider_and_noise_abstention() -> None:
    res = verify_expanded_256_basis_and_noise_abstention()
    assert res["ok"] is True
    assert res["open_collider_expanded_basis_size"] >= 256
    assert res["spurious_noise_laws_admitted"] == 0
    assert res["law_recovered_exact"] is True


def test_v250_monitored_multivar_512node_crucible() -> None:
    res = verify_monitored_multivar_512node_crucible()
    assert res["ok"] is True
    assert res["crucible_multivar_512node_monitored_mode_verified"] is True
    assert 128 < res["candidate_ast_node_count"] <= 512
    assert res["default_128_blocked_large_ast"] is True
    assert res["monitored_6var_status"] == "CONSOLIDATED"
    assert res["var7_blocked"] is True
    assert res["over_512_nodes_blocked"] is True
    assert res["false_4var_refuted"] is True


def test_v250_se3_lie_poisson_scalar_vec_parity_and_helicity() -> None:
    rng = np.random.default_rng(25001)
    l0 = rng.standard_normal((32, 3))
    g0 = rng.standard_normal((32, 3))
    ls, gs = scalar_se3_lie_poisson_helicity_step(l0, g0)
    lv, gv = vectorized_se3_lie_poisson_helicity_step(l0, g0)
    assert np.max(np.abs(ls - lv)) < 1e-13
    assert np.max(np.abs(gs - gv)) < 1e-13
    h0 = np.sum(l0 * g0, axis=1)
    h1 = np.sum(lv * gv, axis=1)
    assert np.max(np.abs(h1 - h0)) < 1e-12
    assert np.max(np.abs(np.sum(gv * gv, axis=1) - np.sum(g0 * g0, axis=1))) < 1e-12


def test_v250_se3_free_euler_norm_refuted_under_gravity_torque() -> None:
    scar = refute_free_euler_norm_under_gravity_torque()
    assert scar["ok"] is True
    assert scar["free_euler_norm_refuted"] is True
    assert scar["max_l_norm_sq_drift"] > 1e-2
    assert scar["max_helicity_drift"] < 1e-12


def test_v250_multicct_von_kries_and_se3_suite() -> None:
    vk = evaluate_multicct_von_kries_cross_ratio()
    assert vk["ok"] is True
    suite = verify_se3_and_multicct_suite()
    assert suite["ok"] is True and suite["se3_helicity_and_multicct_chromatic_verified"] is True


def test_v250_discrete_info_geom_sedrakyan_and_negative_prob_guard() -> None:
    r = fisher_2bin_loss_sedrakyan(0.3, 0.7, 1.5, -0.4)
    assert r["nonnegative"] is True and abs(r["sedrakyan_err"]) < 1e-14 and abs(r["closed_form_match_err"]) < 1e-13
    with pytest.raises(ValueError):
        fisher_2bin_loss_sedrakyan(-0.1, 0.5, 0.2, 0.3)
    q = verify_quad_2x2_pixel_binning_fisher_loss()
    assert q["ok"] is True


def test_v250_krawtchouk_involution_and_dig_suite() -> None:
    k3 = np.asarray(build_krawtchouk_matrix_int(3), dtype=np.int64)
    assert k3.shape == (4, 4)
    inv = verify_krawtchouk_involution_and_macwilliams()
    assert inv["ok"] is True
    dig = verify_discrete_information_geometry_suite()
    assert dig["ok"] is True and dig["fisher_binning_loss_and_krawtchouk_duality_verified"] is True


def test_v250_active_causal_scientist_and_gram_det_sos() -> None:
    bad = compute_gram_det_boost_sos((0.4, 0.2), (0.8, 0.4))
    assert bad["strictly_positive"] is False
    good = compute_gram_det_boost_sos((0.4, 0.2), (-0.5, 0.9))
    assert good["strictly_positive"] is True
    acs = ActiveCausalScientist().run_active_scientist_suite()
    assert acs["ok"] is True
    assert acs["optimal_j_snr"] > 1.0
    assert acs["impostors_shattered_count"] >= 3


def test_v250_saturday_multicct_card_and_precheck_script_cli() -> None:
    card = REPO_ROOT / "docs" / "dreamland" / "pmel" / "SATURDAY_MULTICCT_AND_TRIO_EXPERIMENT_CARD_V250.md"
    assert card.is_file() and "3000K" in card.read_text(encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "precheck_multicct_led_cohort.py"), "--self-check", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    doc = json.loads(proc.stdout)
    assert doc["ok"] is True and doc["conj_auto_116_reserved_unminted"] is True
    assert all(v["glare_pixel_fraction"] == 0.0 and v["ok"] is True for v in doc["per_cct"].values())


def test_v250_s1_eleven_leaves_and_fail_closed_inbound_guard() -> None:
    assert len(S1_SOLVER_LEAF_REGISTRY) == 11
    assert S1_SOLVER_LEAF_REGISTRY[-1]["leaf_id"] == "vectorized_se3_lie_poisson_helicity_step"
    from dreamland.autopoietic_upgrader import verify_inbound_autopoietic_upgrade_payload

    # Omitting max_flag_bleed MUST fail closed (not default to 0.0)!
    bad = verify_inbound_autopoietic_upgrade_payload(
        {
            "target_tier": "S1",
            "target_module": "src/dreamland/lie_poisson_chromatic_frontier.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "vectorized_se3_lie_poisson_helicity_step",
            "max_proj_err": 1e-15,
            "max_score_err": 1e-15,
            "speedup_ratio": 3.0,
        }
    )
    assert bad["ok"] is False and bad["reason"] == "SE3_HELICITY_FLAG_BLEED_EXCEEDED"


def test_v250_constructive_theorems_conj152_155_zero_sorry() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    for fn in (
        lk.prove_conj152_se3_heavy_top_helicity_casimir_and_cauchy_binet_sos,
        lk.prove_conj153_quantized_2x2_binning_fisher_loss_sedrakyan_sos,
        lk.prove_conj154_multicct_projective_cross_ratio_and_between_stratum_fisher_sos,
        lk.prove_conj155_active_causal_noncollinear_intervention_gram_det_sos,
    ):
        pr = fn()
        assert pr["ok"] is True
        assert pr["sorry_axioms_admitted"] == 0
        assert "sorry" not in pr["lean4_source"].lower()


def test_v250_promote_theorems_152_155_and_conj116_guard() -> None:
    r = promote_wave5_v250_theorems()
    assert r["ok"] is True
    assert r["promoted_theorem_ids"] == ["CONJ-AUTO-152", "CONJ-AUTO-153", "CONJ-AUTO-154", "CONJ-AUTO-155"]
    assert r["new_theorems_count"] == 4
    assert r["sorry_axioms_admitted"] == 0
    assert r["conj_auto_116_reserved_unminted"] is True

    class _Fake116:
        theorem_id = "CONJ-AUTO-116"

    with pytest.raises(RuntimeError, match="CONJ-AUTO-116"):
        promote_wave5_v250_theorems(existing_theorems=[_Fake116()])


def test_v250_humility_classifier_and_oci_blake3_capsules() -> None:
    aud = audit_wave5_v250_theorems()
    assert aud["ok"] is True
    assert aud["false_pin04_novelty_claims"] == 0
    assert aud["novelty_claims_properly_blocked"] is True
    assert all(v == "CLASSICAL_STRUCTURAL_REDISCOVERY" for v in aud["theorem_classifications"].values())
    assert aud["oci_iroh_blake3_v250_capsules_verified"] is True
    caps = bundle_and_verify_wave5_v250_capsules()
    assert caps["ok"] is True and caps["capsules_verified_count"] == 5 and caps["adversarial_blocked_count"] == 2


def test_v250_z3_16_traps_and_10_mutants() -> None:
    z3r = Z3Wave5FrontierV250SaboteurGate().run_all_traps()
    assert z3r["ok"] is True and z3r["wave5_v250_z3_traps_caught"] == 16 and z3r["z3_python_parity_ok"] is True
    mut = run_wave5_v250_mutant_kill_audit(repo_root=REPO_ROOT)
    assert mut["ok"] is True and mut["mutants_killed"] == 10 and mut["wave5_v250_mutant_kill_ratio"] == 1.0


def test_v250_integrated_wave5_audit_cached() -> None:
    aud = run_wave5_v250_audit(repo_root=REPO_ROOT, force_refresh=False)
    assert aud["ok"] is True
    assert aud["version"] == "25.0.0"
    assert aud["max_mop_id"] >= 93
    assert aud["open_collider_expanded_basis_size"] >= 256
    assert aud["s1_autopoietic_leaves_certified_count"] == 11
    assert aud["k0_constitutional_mutations_count"] == 0
    assert aud["total_theorems_indexed"] == 154
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["wave5_v250_z3_traps_caught"] == 16
    assert aud["wave5_v250_mutant_kill_ratio"] == 1.0


def test_v250_webgpu_panel23_and_mcp_apps_bridge_hygiene() -> None:
    html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-wave5-v250"' in html and 'data-panel-slot="23"' in html
    assert "innerHTML" not in html and "outerHTML" not in html and "insertAdjacentHTML" not in html
    assert "panel-connectivity-v242" in html and "panel-antigravity-v243" in html
    asset = verify_webgpu_observatory_asset(REPO_ROOT)
    assert asset["ok"] is True
    wid = render_generative_ui_capsule_widget_html()
    assert "S1: 11/11" in wid and "CONJ-116: RESERVED" in wid


def test_v250_mcp_server_health_console_and_bus_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    aud = bus.dispatch("WAVE5_V250_AUDIT", repo_root=str(REPO_ROOT))
    assert aud["ok"] is True and aud["overlay_mutated"] is False
    rd = bus.dispatch("READ_LATEST_WAVE5_V250_L4")
    assert rd["ok"] is True and rd["at_dream_direct_wave5_v250_read_verified"] is True

    monkeypatch.setenv("GRA_MCP_MASTER_KEY", "test-master-key-v250-0123456789abcdef")
    monkeypatch.setenv("GRA_MCP_OWNER_PASSCODE", "test-pass-v250")
    app = create_dream_app(store=store)
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "25.0.0" and hd["wave5_v250_ready"] is True
    assert hd["wave5_v250_telemetry"]["s1_autopoietic_leaves_certified_count"] == 11
    c = client.get("/console")
    assert c.status_code == 200 and "wave5-v250-badge" in c.text


def test_v250_mcp_crucible_and_collider_tool_forwarding() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    cruc = svc.call_tool(
        "dream_bicameral_crucible",
        {
            "conjecture_id": "TEST-MCP-6VAR-V250",
            "candidate_expr": "(a + b + c) * (d + e + f)",
            "reference_expr": "a*d + a*e + a*f + b*d + b*e + b*f + c*d + c*e + c*f",
            "var_names": ["a", "b", "c", "d", "e", "f"],
            "monitored_mode": True,
            "auto_commit_overlay": False,
        },
    )
    assert cruc["status"] == "CONSOLIDATED" and cruc["monitored_multivar_mode"] is True

    coll = svc.call_tool(
        "dream_open_collider",
        {
            "dataset_id": "mcp_w5_256",
            "columns": {f"c{i}": [i + k + 1 for k in range(28)] for i in range(6)},
            "expanded_wave5_basis": True,
            "max_basis_features": 280,
            "max_depth": 3,
            "max_nodes": 500,
        },
    )
    assert coll["ok"] is True


def test_v250_w16_local_sim_receipt_and_hot_read() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    rec = execute_live_wave5_v250_w16_campaign(
        repo_root=REPO_ROOT,
        store=store,
        bursts=1,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.35,
        persist_gcs=False,
        is_self_check=True,
    )
    assert rec["ok"] is True and rec["l4_w16_bursts_completed"] == 1 and rec["total_w16_fuzz_crashes"] == 0
    assert rec["w16_settled_usd"] == 0.0 and rec["active_escrow_reserved_usd"] == 0.0
    bus = DreamWorkOrderBus(store)
    wres = bus.write_wave5_v250_l4_receipt(rec, run_id="TEST-W16-READBACK", local_path=None)
    assert wres["ok"] is True
    rd = read_latest_wave5_v250_l4_receipt(store=store, local_fallback_path=None)
    assert rd["found"] is True and rd["latest_wave5_v250_l4_receipt"]["run_id"] == "TEST-W16-READBACK"


def test_v250_w16_cloud_run_l4_air_gap_blocked_without_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DREAMLAND_ALLOW_PAID_L4_EXECUTION", raising=False)
    with pytest.raises(RuntimeError, match="FIDUCIARY_AIR_GAP_BLOCK"):
        execute_live_wave5_v250_w16_campaign(
            repo_root=REPO_ROOT,
            store=DreamScopedStore(InMemoryGcsStore()),
            bursts=4,
            l4_burst_mode="cloud-run-l4",
            persist_gcs=True,
            is_self_check=False,
        )


def test_v250_cli_wave5_z3_gate_and_release_firewall() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "wave5-v250", "--action", "z3-gate", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    out = json.loads(proc.stdout)
    assert out["ok"] is True and out["wave5_v250_z3_traps_caught"] == 16
    assert audit_public_github_release_readiness(REPO_ROOT)["public_github_pii_and_gra_scrub_verified"] is True
    assert audit_hw_docs_pii_and_firewall(REPO_ROOT)["ok"] is True


def test_v250_statusline_and_server_smoke_subprocess() -> None:
    sl = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "agy_dreamland_statusline.py"), "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert sl.returncode == 0
    assert json.loads(sl.stdout)["version"] == "25.0.0"
    sm = subprocess.run(
        [sys.executable, "-m", "dream_mcp.server", "--smoke"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")},
    )
    assert sm.returncode == 0, sm.stderr or sm.stdout
    assert "SMOKE_OK Dream 2025-11-25 10 version=25.0.0" in sm.stdout and "w250_traps=16" in sm.stdout


# ==============================================================================
# Deep-tier integration & epoch-seal tests (>= 12)
# ==============================================================================


@pytest.mark.deep
def test_deep_v250_s1_eleven_leaves_full_certification() -> None:
    upg = AutopoieticKernelUpgrader(repo_root=REPO_ROOT)
    res = upg.certify_all_eleven_s1_leaves()  # type: ignore[attr-defined]
    assert res["ok"] is True
    assert res["s1_autopoietic_leaves_certified_count"] == 11
    assert res["s1_all_capsules_blake3_nonempty_verified"] is True
    assert res["k0_constitutional_mutations_count"] == 0
    assert res["s1_se3_helicity_speedup_ratio"] >= 1.5


@pytest.mark.deep
def test_deep_v250_w16_four_wave_local_sim_campaign() -> None:
    rec = execute_live_wave5_v250_w16_campaign(
        repo_root=REPO_ROOT,
        bursts=4,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.35,
        is_self_check=True,
    )
    assert rec["ok"] is True
    assert rec["l4_w16_bursts_completed"] == 4
    assert rec["total_w16_fuzz_crashes"] == 0
    assert rec["w16_settled_usd"] <= 0.35
    assert rec["active_escrow_reserved_usd"] == 0.0


@pytest.mark.deep
def test_deep_v250_w16_runner_production_shard_count_math() -> None:
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=DreamScopedStore(InMemoryGcsStore()))
    w = runner.run_workload_w16_wave5_frontier_expedition(num_worlds=2048, use_jax=False, seed=2509)
    assert w["ok"] is True
    assert w["max_conj152_cb_err"] < 1e-10
    assert w["max_conj153_sed_err"] < 1e-10
    assert w["max_conj154_anova_err"] < 1e-10
    assert w["max_conj155_gram_err"] < 1e-10


@pytest.mark.deep
def test_deep_v250_se3_long_horizon_helicity_invariance() -> None:
    rng = np.random.default_rng(25042)
    l_cur = rng.standard_normal((16, 3))
    g_cur = rng.standard_normal((16, 3))
    h0 = np.sum(l_cur * g_cur, axis=1)
    gn0 = np.sum(g_cur * g_cur, axis=1)
    for _ in range(200):
        l_cur, g_cur = vectorized_se3_lie_poisson_helicity_step(l_cur, g_cur, dt=0.025)
    assert np.max(np.abs(np.sum(l_cur * g_cur, axis=1) - h0)) < 1e-11
    assert np.max(np.abs(np.sum(g_cur * g_cur, axis=1) - gn0)) < 1e-11


@pytest.mark.deep
def test_deep_v250_krawtchouk_higher_order_involution() -> None:
    for n in (2, 3, 4, 5, 6):
        k = np.asarray(build_krawtchouk_matrix_int(n), dtype=np.int64)
        prod = k @ k
        expected = (2 ** n) * np.eye(n + 1, dtype=np.int64)
        assert np.array_equal(prod, expected)


@pytest.mark.deep
def test_deep_v250_active_causal_scientist_counterfactual_tiebreaker() -> None:
    acs = ActiveCausalScientist()
    opt = acs.synthesize_optimal_intervention()
    assert opt["ok"] is True and opt["optimal_intervention"]["j_snr"] > 1.0
    tb = acs.execute_counterfactual_tiebreaker(u_star=opt["optimal_intervention"])
    assert tb["ok"] is True and tb["impostors_shattered_count"] >= 3


@pytest.mark.deep
def test_deep_v250_monitored_crucible_via_at_dream_engine() -> None:
    eng = AtDreamSovereignEngine(repo_root=REPO_ROOT)
    r = eng.run_bicameral_crucible(
        conjecture_id="DEEP-W5-6VAR-MONITORED",
        candidate_expr="(x1 + x2 + x3)**2 + (x4 + x5 + x6)**2",
        reference_expr="(x1**2 + x2**2 + x3**2 + 2*x1*x2 + 2*x1*x3 + 2*x2*x3) + (x4**2 + x5**2 + x6**2 + 2*x4*x5 + 2*x4*x6 + 2*x5*x6)",
        var_names=["x1", "x2", "x3", "x4", "x5", "x6"],
        monitored_mode=True,
        auto_commit_overlay=False,
    )
    assert r["status"] == "CONSOLIDATED" and r["free_var_count"] == 6


@pytest.mark.deep
def test_deep_v250_notebook_delta_and_omnibus_renderers(tmp_path: Path) -> None:
    dp = tmp_path / "NOTEBOOK_DELTA_V180_TO_V250_WAVE5_SOVEREIGN_FRONTIER.md"
    op = tmp_path / "NOTEBOOK_V9_TO_V250_OMNIBUS.md"
    dr = render_notebook_delta_v180_to_v250_markdown(JOURNALS_DIR, REPO_ROOT, output_path=dp)
    assert dr["ok"] is True and dr["bytes"] >= 32000 and dp.is_file()
    orr = render_notebook_v9_to_v250_omnibus_markdown(JOURNALS_DIR, REPO_ROOT, output_path=op)
    assert orr["ok"] is True and orr["omnibus_h1_banner_synced"] is True and op.is_file()


@pytest.mark.deep
def test_deep_v250_isolated_epoch_seal_drains_jrn0730_0731_and_passes_43_predicates(tmp_path: Path) -> None:
    jcopy = tmp_path / "journals"
    scopy = tmp_path / "sidecars"
    shutil.copytree(JOURNALS_DIR, jcopy)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", scopy)
    fake_overlay = {
        "schema": "dreamland.live_overlay_state.v1",
        "overlay_epoch": 79,
        "base_entry_offset": 729,
        "base_merkle_head_sha256": "7445bafcd02f6283ad3c089206203ac5ea965165743260ae18cd56d648380cf3",
        "chronicle_entries": [
            {
                "entry_id": "JRN-0730",
                "volume_id": "VOL-V_MEDITATIONS",
                "title": "150th-Theorem Commemorative Studio Piece",
                "body_markdown": "The Empty Pedestal at One Hundred Fifty.",
                "entry_sha256": "777ceff281b604d0fe21d42229aee4ddc5089276f055612d7aa266b0b764fb6d",
                "prev_sha256": "7445bafcd02f6283ad3c089206203ac5ea965165743260ae18cd56d648380cf3",
                "created_at_utc": "2027-01-02T03:25:04Z",
            },
            {
                "entry_id": "JRN-0731",
                "volume_id": "VOL-I_NOTIONS",
                "title": "Incubated SPARK-79E96EE6",
                "body_markdown": "Wave V Frontier Seed.",
                "entry_sha256": "2b8379d6ec484a92285fa0046e7df6c04f73545685f76ca6906225f9da62ffc2",
                "prev_sha256": "777ceff281b604d0fe21d42229aee4ddc5089276f055612d7aa266b0b764fb6d",
                "created_at_utc": "2027-01-02T04:50:49Z",
            },
        ],
        "sparks": [
            {"spark_id": "SPARK-33D9C99C", "status": "INCUBATING"},
            {"spark_id": "SPARK-A9DCFC70", "status": "INCUBATING"},
            {"spark_id": "SPARK-69284AA7", "status": "INCUBATING"},
            {"spark_id": "SPARK-79E96EE6", "status": "INCUBATING"},
            {"spark_id": "SPARK-88C86B37", "status": "CLOSED"},
        ],
    }
    fake_w16 = {
        "run_id": "W16-SYNTH-EPOCH-TEST",
        "l4_w16_bursts_completed": 4,
        "all_bursts_nvidia_l4_attested": True,
        "total_w16_gpu_worlds": 524288,
        "total_w16_dpp_branches": 1024,
        "total_w16_fuzz_inputs": 2097152,
        "total_w16_fuzz_crashes": 0,
        "w16_settled_usd": 0.139536,
        "active_escrow_reserved_usd": 0.0,
    }
    res = FreeRunningAutonomyHarness.run_wave5_v250_epoch(  # type: ignore[attr-defined]
        journals_dir=jcopy,
        sidecars_dir=scopy,
        capsule_path=scopy / "latest_capsule.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "SCORECARD.md",
        delta_v180_v250_path=tmp_path / "DELTA.md",
        omnibus_v250_path=tmp_path / "OMNIBUS.md",
        live_overlay_doc=fake_overlay,
        latest_wave5_v250_l4_receipt=fake_w16,
        repo_root=REPO_ROOT,
        defer_store_writes=True,
        simd_pytest_telemetry={"passed": 1060, "failed": 0, "full_suite_duration_s": 12.1},
        deep_tier_pytest_passed=335,
        deep_tier_duration_s=95.0,
        workstation_git_sha_and_null_active_wo_verified=True,
        cockpit_drive_post_seal_commit_and_revision_verified=True,
        cloud_run_deployed_v250=True,
        cloud_run_revision="dream-mcp-cortex-00059-test",
    )
    assert res["ok"] is True
    tel = res["wave5_v250_telemetry"]
    assert tel["total_theorems_indexed"] == 154
    assert tel["max_mop_id"] >= 93
    assert tel["unique_meta_operators_exported"] is True
    assert tel["min_5x5_cortical_bridge_affinity"] >= 0.45
    assert tel["live_overlay_drained_jrn0730_0731_verified"] is True
    assert tel["open_sparks_count"] == 3
    assert "SPARK-79E96EE6" in tel["pruned_closed_spark_ids"]
    assert res["acceptance_predicate_report"]["checked_count"] == 43
    assert res["acceptance_predicate_report"]["passed"] is True, res["acceptance_predicate_report"]
    ov_after = json.loads((scopy / "live_overlay_state.json").read_text(encoding="utf-8"))
    assert ov_after["chronicle_entries"] == []


@pytest.mark.deep
def test_deep_v250_z3_gate_force_refresh_wave5_audit() -> None:
    aud = run_wave5_v250_audit(repo_root=REPO_ROOT, force_refresh=True)
    assert aud["ok"] is True and aud["oci_iroh_blake3_v250_capsules_verified"] is True


@pytest.mark.deep
def test_deep_v250_wave5_expanded_collider_blocks_all_noise_families() -> None:
    res = verify_expanded_256_basis_and_noise_abstention()
    assert res["spurious_noise_laws_admitted"] == 0 and res["open_collider_expanded_basis_size"] >= 256


@pytest.mark.deep
def test_deep_v250_precheck_multicct_script_syntax_and_zero_drive_ids() -> None:
    txt = (REPO_ROOT / "scripts" / "precheck_multicct_led_cohort.py").read_text(encoding="utf-8")
    assert "goldrater" not in txt.lower()
    assert "CONJ-AUTO-116" in txt

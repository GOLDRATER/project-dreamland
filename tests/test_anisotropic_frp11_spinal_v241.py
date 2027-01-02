"""Project Dreamland v24.1.0 — FRP/1.1 Anisotropic Fiber Routing, Gram-Schmidt Tail Awakening & M3 Spinal Tap Tests (PLAN-110)."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from fastapi.testclient import TestClient
import numpy as np
import pytest

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v241_markdown,
    render_notebook_v9_to_v241_omnibus_markdown,
)
from dreamland.autopoietic_upgrader import AutopoieticKernelUpgrader, S1_SOLVER_LEAF_REGISTRY
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cli import main as dream_cli_main
from dreamland.dream_bus import (
    DreamWorkOrderBus,
    resolve_verified_git_commit_sha,
    verify_workstation_git_sha_and_null_active_wo,
)
from dreamland.dreamstem import (
    CollinearSpinalTapSpec,
    DRP_STEM_CH_ALL_MASK,
    DRP_STEM_CH_OPT_ACOUSTIC,
    fold_collinear_q16_16_rne_spinal_taps,
    mul_q16_rne_64,
    verify_q16_16_rne_spinal_tap_fold_z3_qf_bv,
)
from dreamland.epistemic_capsules import bundle_and_verify_frp11_v241_capsules
from dreamland.epistemic_humility import audit_frp11_v241_theorems
from dreamland.fractal_cls_memory import RenormalizationSleepConsolidator
from dreamland.functorial_reconsolidation import (
    CRUCIBLE_FRP11_PROBLEM_ID,
    Z3Frp11SpinalSaboteurGate,
    anisotropic_gram_schmidt_fiber_update_scalar,
    promote_anisotropic_frp11_v241_theorems,
    render_frp11_v241_report_markdown,
    run_frp11_v241_audit,
    run_frp11_v241_mutant_kill_audit,
    run_frp11_v241_verification,
    vectorized_anisotropic_gram_schmidt_fiber_update,
    verify_crucible_frp_payload,
)
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, execute_live_frp11_v241_w14_campaign
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel

REPO_ROOT = Path(__file__).resolve().parents[1]
DRIVE_ID_RE = re.compile(r"(?<![A-Za-z0-9_.])1(?=[A-Za-z0-9_-]*[a-z])[A-Za-z0-9_-]{27,43}\b")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
WO_ID_V240 = "WO-DRM-047-FRP-V240-NULL-SPACE-RECONSOLIDATION"
WO_ID_V241 = "WO-DRM-048-ANISOTROPIC-GRAM-SCHMIDT-FRP-V241"


def _load_script_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_memory_service() -> DreamMcpService:
    return DreamMcpService(DreamScopedStore(InMemoryGcsStore()))


def test_v241_version_metadata_docs_and_deploy_configs() -> None:
    assert VERSION == "25.0.0"
    assert importlib.metadata.version("project-dreamland") == "25.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "25.0.0"' in pp and "PLAN-110" in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini) <= 300
    assert "v25.0.0" in gemini[0]
    for plan in ("PLAN-110", "PLAN-109", "PLAN-108", "PLAN-107", "PLAN-106", "PLAN-105", "PLAN-104"):
        assert plan in gemini[2], f"Missing {plan} in GEMINI.md line 3"
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v25.0.0" in readme and "PLAN-110" in readme and "v24.0.0" in readme and "v23.2.0" in readme
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v25.0.0" in yaml_t and "version: v25-0-0" in yaml_t
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert df == dfd
    assert "VERSION == '25.0.0'" in df and "Z3Frp11SpinalSaboteurGate" in df and "FRP11_V241_AUDIT" in df
    assert "Z3Frp11SpinalSaboteurGate" in (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    dm = (REPO_ROOT / "scripts/deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v25-0-0" in dm and "ALLOW_UNAUTH_ARGS" in dm
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w14-frp11" in ds and "run-w14-frp11-burst" in ds and "v25.0.0" in ds and "version=v25-0-0" in ds
    pr = (REPO_ROOT / "scripts/provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v25.0.0" in pr and ("PLAN-95..113" in pr or "PLAN-95..112" in pr or "PLAN-110" in pr)
    edges = (REPO_ROOT / "docs/dreamland/ARCHITECTURAL_EDGES_AND_BOUNDS_V232.md").read_text(encoding="utf-8")
    assert "KDMX" in edges and "141" in edges and "CONJ-AUTO-116" in edges and "v25.0.0" in edges
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_v241_repo_api_manifest_budget() -> None:
    manifest = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    size_bytes = len(json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8"))
    assert size_bytes <= 8192, f"Manifest size {size_bytes} > 8192"


def test_v241_anisotropic_prior_svd_beats_isotropic_risk() -> None:
    rep = run_frp11_v241_verification()
    assert rep["ok"] is True
    assert rep["problem_id"] == CRUCIBLE_FRP11_PROBLEM_ID
    assert rep["capsule_version"] == "CRUCIBLE/1.1"
    assert rep["anisotropic_prior_svd_beats_isotropic_risk_verified"] is True
    assert float(rep["anisotropic_risk_r6"]) < float(rep["isotropic_risk_r6"])
    assert rep["mirage_quarantined_witness"] == "REFUTED_AT_WITNESS_n=40"


def test_v241_adaptive_rank_and_24_24_gram_schmidt_tail_awakening() -> None:
    rep = run_frp11_v241_verification()
    assert int(rep["adaptive_rank_r_f_star"]) <= 32
    assert int(rep["children_boosted_count"]) == 24
    assert int(rep["final_awakened_rank"]) >= int(rep["adaptive_rank_r_f_star"])
    assert rep["gram_schmidt_tail_awakening_bessel_safe_verified"] is True
    assert float(rep["core_tube_bleed_fro"]) < 1e-14
    assert float(rep["scar_tube_bleed_fro"]) < 1e-14
    assert float(rep["parent_tube_bleed_l2"]) < 1e-14
    assert float(rep["gram_ortho_err_fro"]) < 1e-14
    assert float(rep["max_tubular_score"]) <= 1.0 + 1e-12


def test_v241_scalar_vs_vectorized_anisotropic_gram_schmidt_parity() -> None:
    rng = np.random.default_rng(20270241)
    q_orth, _ = np.linalg.qr(rng.normal(size=(64, 15)))
    xi_p = q_orth[:, 0]
    u_core = q_orth[:, 1:5]
    q_scar = q_orth[:, 5:8]
    u_fp_init = q_orth[:, 8:11]
    candidates = rng.normal(size=(8, 64))
    candidates /= np.linalg.norm(candidates, axis=1, keepdims=True)
    u_s, sc_s = anisotropic_gram_schmidt_fiber_update_scalar(
        candidates, u_core, q_scar, xi_p, u_fp_init, eta_f=0.75
    )
    u_v, sc_v = vectorized_anisotropic_gram_schmidt_fiber_update(
        candidates, u_core, q_scar, xi_p, u_fp_init, eta_f=0.75
    )
    assert np.allclose(u_s, u_v, atol=1e-12, rtol=1e-12)
    assert np.allclose(sc_s, sc_v, atol=1e-12, rtol=1e-12)
    assert np.all(sc_v <= 1.0 + 1e-12)


def test_v241_m3_q16_16_rne_spinal_tap_fold_z3_and_guards() -> None:
    assert mul_q16_rne_64(65536, 65536) == 65536
    assert mul_q16_rne_64(-65537, 32768) == -mul_q16_rne_64(65537, 32768)
    z3_res = verify_q16_16_rne_spinal_tap_fold_z3_qf_bv(k_taps=4)
    assert z3_res["ok"] is True
    assert z3_res["zero_dc_drift_unsat_status"] == "unsat" and z3_res["zero_dc_drift_proved"] is True
    assert z3_res["half_lsb_rounding_unsat_status"] == "unsat" and z3_res["half_lsb_rounding_proved"] is True
    assert z3_res["step_bound_unsat_status"] == "unsat" and z3_res["step_bound_proved"] is True
    assert z3_res["legacy_floor_drift_mutant_sat_status"] == "sat" and z3_res["floor_drift_mutant_caught"] is True

    taps = [
        CollinearSpinalTapSpec("t1", "CONJ-AUTO-146", 0, True, DRP_STEM_CH_OPT_ACOUSTIC, 32768, 49152),
        CollinearSpinalTapSpec("t2", "CONJ-AUTO-146", 0, True, DRP_STEM_CH_OPT_ACOUSTIC, -32768, 49152),
        CollinearSpinalTapSpec("t3", "CONJ-AUTO-147", 0, True, DRP_STEM_CH_OPT_ACOUSTIC, 65536, 16384),
        CollinearSpinalTapSpec("t4", "CONJ-AUTO-147", 0, True, DRP_STEM_CH_OPT_ACOUSTIC, -65536, 16384),
    ]
    folded = fold_collinear_q16_16_rne_spinal_taps(taps, verify_z3=False)
    assert folded["ok"] is True
    assert folded["m3_q16_16_rne_spinal_tap_fold_verified"] is True
    assert folded["folded_dc_drift_lsb"] == 0
    assert folded["max_step_diff_vs_separate_lsb"] <= len(taps) / 2.0

    # Taint-3 tap rejected
    bad_taint = [
        CollinearSpinalTapSpec("t1", "CONJ-AUTO-146", 3, True, DRP_STEM_CH_OPT_ACOUSTIC, 32768, 49152),
        taps[1],
    ]
    with pytest.raises(PermissionError, match="TAINT_OR_UNCERTIFIED_TAP_BLOCKED"):
        fold_collinear_q16_16_rne_spinal_taps(bad_taint, verify_z3=False)

    # Deafening all-channels mask rejected
    bad_mask = [
        CollinearSpinalTapSpec("t1", "CONJ-AUTO-146", 0, True, DRP_STEM_CH_ALL_MASK, 32768, 49152),
        taps[1],
    ]
    with pytest.raises(PermissionError, match="DEAFNESS_OR_INVALID_CHANNEL_MASK"):
        fold_collinear_q16_16_rne_spinal_taps(bad_mask, verify_z3=False)


def test_v241_consolidate_procedural_spinal_taps_cls_stage5() -> None:
    res = RenormalizationSleepConsolidator().consolidate_procedural_spinal_taps(verify_z3=False)
    assert res["ok"] is True
    assert res["m3_q16_16_rne_spinal_tap_fold_verified"] is True
    assert int(res["folded_dc_drift_lsb"]) == 0
    assert bool(res["taint3_tap_blocked"]) is True
    assert bool(res["deafening_mask_tap_blocked"]) is True


def test_v241_lean4_theorems_146_147_humility_and_conj116_unminted() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    r146 = lk.prove_conj146_anisotropic_prior_eckart_young_2x2_excess_risk_sos()
    r147 = lk.prove_conj147_gram_schmidt_fiber_awakening_monotonic_gain_and_bessel_sos()
    assert r146["ok"] is True and r146["sorry_axioms_admitted"] == 0
    assert r147["ok"] is True and r147["sorry_axioms_admitted"] == 0

    promo = promote_anisotropic_frp11_v241_theorems()
    assert promo["ok"] is True
    assert promo["promoted_theorem_ids"] == ["CONJ-AUTO-146", "CONJ-AUTO-147"]
    assert promo["conj_auto_116_reserved_unminted"] is True
    assert promo["sorry_axioms_admitted"] == 0
    assert float(promo["min_taste_score"]) >= 0.45

    hum = audit_frp11_v241_theorems()
    assert hum["ok"] is True
    assert hum["false_pin04_novelty_claims"] == 0
    assert hum["epistemic_humility_audit_verified"] is True
    assert "CONJ-AUTO-116" not in hum["theorem_ids"]


def test_v241_z3_traps_mutants_and_crucible11_verifier() -> None:
    z3_rep = Z3Frp11SpinalSaboteurGate().run_all_traps()
    assert z3_rep["ok"] is True
    assert z3_rep["all_traps_caught"] is True
    assert z3_rep["frp11_v241_z3_traps_caught"] == 12
    assert Z3Frp11SpinalSaboteurGate().evaluate_state({"children_boosted_count": 23})["safe"] is False
    assert Z3Frp11SpinalSaboteurGate().evaluate_state({"s1_leaves_certified": 7})["safe"] is False

    mut = run_frp11_v241_mutant_kill_audit()
    assert mut["ok"] is True
    assert mut["frp11_v241_mutant_kill_ratio"] == 1.0
    assert mut["mutants_killed"] == 10

    good = run_frp11_v241_verification()
    valid_payload = {
        "capsule_version": "CRUCIBLE/1.1",
        "problem_id": CRUCIBLE_FRP11_PROBLEM_ID,
        "active_l0_theorems_before": good["active_l0_theorems_before"],
        "active_l0_theorems_after": good["active_l0_theorems_after"],
        "mirage_folded": False,
        "mirage_quarantined_witness": good["mirage_quarantined_witness"],
        "eta_f": 0.75,
        "core_tube_bleed_fro": good["core_tube_bleed_fro"],
        "scar_tube_bleed_fro": good["scar_tube_bleed_fro"],
        "parent_boltzmann_mass_before": 0.231166,
        "parent_boltzmann_mass_after": 1.0,
        "anisotropic_risk_r6": good["anisotropic_risk_r6"],
        "isotropic_risk_r6": good["isotropic_risk_r6"],
        "children_boosted_count": 24,
        "u_points": [["2/5", "1/5"], ["-1/5", "3/5"], ["1/3", "-2/5"]],
        "weights": ["1/3", "1/3", "1/3"],
    }
    assert verify_crucible_frp_payload(valid_payload)["ok"] is True
    bad_risk = dict(valid_payload, anisotropic_risk_r6=0.25, isotropic_risk_r6=0.12)
    assert verify_crucible_frp_payload(bad_risk)["ok"] is False
    bad_boost = dict(valid_payload, children_boosted_count=23)
    assert verify_crucible_frp_payload(bad_boost)["ok"] is False


def test_v241_s1_eight_leaves_and_oci_iroh_blake3_capsules() -> None:
    assert len(S1_SOLVER_LEAF_REGISTRY) == 11
    assert any(
        entry.get("leaf_id") == "vectorized_anisotropic_gram_schmidt_fiber_update"
        for entry in S1_SOLVER_LEAF_REGISTRY
    )
    audit = run_frp11_v241_audit(REPO_ROOT, write_docs=False)
    assert audit["s1_autopoietic_leaves_certified_count"] == 8
    assert audit["s1_all_capsules_blake3_nonempty_verified"] is True
    assert audit["k0_constitutional_mutations_count"] == 0

    caps = bundle_and_verify_frp11_v241_capsules()
    assert caps["ok"] is True
    assert caps["oci_iroh_blake3_v241_capsules_verified"] is True
    assert caps["capsules_verified_count"] == 4
    assert caps["adversarial_blocked_count"] == 2


def test_v241_git_sha_backfill_and_workstation_null_active_wo() -> None:
    merkle = "5443517333c6aea4a2d3ceaeb6eb12a4ceb945b67ca2b389ab24c39f2ef4ba18"
    exact_sha = resolve_verified_git_commit_sha(REPO_ROOT, rev="HEAD")
    assert HEX40_RE.match(exact_sha)
    assert exact_sha != merkle[:40]

    ok_ws = verify_workstation_git_sha_and_null_active_wo(
        {"git_head_sha": exact_sha, "active_wo_id": None, "merkle_head_sha256": merkle},
        expected_git_sha=exact_sha,
        merkle_head_sha256=merkle,
    )
    assert ok_ws["ok"] is True and ok_ws["workstation_git_sha_and_null_active_wo_verified"] is True

    bad_merkle_ws = verify_workstation_git_sha_and_null_active_wo(
        {"git_head_sha": merkle[:40], "active_wo_id": None, "merkle_head_sha256": merkle},
        merkle_head_sha256=merkle,
    )
    assert bad_merkle_ws["ok"] is False

    bad_active_ws = verify_workstation_git_sha_and_null_active_wo(
        {"git_head_sha": exact_sha, "active_wo_id": WO_ID_V241, "merkle_head_sha256": merkle},
        merkle_head_sha256=merkle,
    )
    assert bad_active_ws["ok"] is False

    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    pub = bus.service.publish_work_order(
        wo_id=WO_ID_V240,
        title="Test WO-DRM-047 backfill",
        target_repo="project-dreamland",
        objective="Verify exact 40-hex git SHA backfill",
    )
    bus.service.complete_work_order(
        wo_id=WO_ID_V240,
        expected_generation=pub["generation"],
        summary="Initial seal with Merkle prefix",
        commit_sha=merkle[:40],
        verification_passed=True,
    )
    bf = bus.service.backfill_completed_commit_sha(WO_ID_V240, exact_sha, merkle_head_sha256=merkle)
    assert bf["ok"] is True and bf["commit_sha"] == exact_sha
    assert bf["index_reconciled"] is True
    with pytest.raises(ValueError):
        bus.service.backfill_completed_commit_sha(WO_ID_V240, merkle[:40], merkle_head_sha256=merkle)


def test_v241_cockpit_sync_post_seal_40hex_sha_and_zero_goldrater(tmp_path: Path) -> None:
    script_txt = (REPO_ROOT / "scripts/sync_cockpit_drive_feed.py").read_text(encoding="utf-8")
    assert "goldrater" not in script_txt.lower()
    smod = _load_script_module("scripts/sync_cockpit_drive_feed.py", "sync_v241_test")
    titles = [t for t, _ in smod.NOTEBOOK_SYNC_TARGETS]
    assert "NOTEBOOK_DELTA_V180_TO_V250_WAVE5_SOVEREIGN_FRONTIER.md" in titles
    assert "NOTEBOOK_V9_TO_V250_OMNIBUS.md" in titles

    exact_sha = resolve_verified_git_commit_sha(REPO_ROOT, rev="HEAD")
    sealed_ring = tmp_path / "ring_ok.json"
    sealed_ring.write_text(json.dumps({"phase": "QUIESCENT", "status": "COMPLETED"}), encoding="utf-8")

    # Non-null active_wo_id MUST trip post-seal guard
    with pytest.raises(RuntimeError, match="POST_SEAL_GUARD_FAILED"):
        smod.sync_cockpit_drive_feed(
            REPO_ROOT,
            pty_ring_path=sealed_ring,
            workstation_status_override={"git_head_sha": exact_sha, "active_wo_id": WO_ID_V241},
            post_seal=True,
            cloud_run_revision_override="dream-mcp-cortex-00056-v241",
            token_override="",
        )

    # Merkle prefix SHA MUST trip post-seal guard
    cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    merkle = str(cap.get("journal_merkle_head_sha256") or "")
    with pytest.raises(RuntimeError, match="POST_SEAL_GUARD_FAILED"):
        smod.sync_cockpit_drive_feed(
            REPO_ROOT,
            pty_ring_path=sealed_ring,
            workstation_status_override={"git_head_sha": merkle[:40], "active_wo_id": None},
            post_seal=True,
            cloud_run_revision_override="dream-mcp-cortex-00056-v241",
            token_override="",
        )

    # Valid terminal state passes
    prev_env = os.environ.get("DREAMLAND_DISABLE_DRIVE_SYNC")
    os.environ["DREAMLAND_DISABLE_DRIVE_SYNC"] = "1"
    try:
        out = smod.sync_cockpit_drive_feed(
            REPO_ROOT,
            pty_ring_path=sealed_ring,
            workstation_status_override={"git_head_sha": exact_sha, "active_wo_id": None},
            post_seal=True,
            cloud_run_revision_override="dream-mcp-cortex-00056-v241",
        )
    finally:
        if prev_env is None:
            os.environ.pop("DREAMLAND_DISABLE_DRIVE_SYNC", None)
        else:
            os.environ["DREAMLAND_DISABLE_DRIVE_SYNC"] = prev_env
    assert out["cockpit_drive_post_seal_commit_and_revision_verified"] is True
    assert out["cockpit_drive_post_seal_quiescent_completed_verified"] is True
    assert out["git_head_sha"] == exact_sha
    md = smod.build_cockpit_feed_markdown(
        REPO_ROOT,
        workstation_status_override={"git_head_sha": exact_sha, "active_wo_id": None},
        cloud_run_revision_override="dream-mcp-cortex-00056-v241",
    )
    assert f"Commit: `{exact_sha}`" in md
    assert "Active WO: `null`" in md
    assert "FRP/1.1" in md
    assert not DRIVE_ID_RE.search(md)


def test_v241_mcp_fast_paths_health_agent_card_and_panel20() -> None:
    svc = _make_memory_service()
    listed = [t["name"] for t in svc.list_tools()]
    assert listed == DREAM_TOOL_NAMES and len(listed) == 10

    r_audit = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "FRP11_V241_AUDIT"})
    assert r_audit["ok"] is True
    assert r_audit["overlay_mutated"] is False
    assert r_audit["conj_auto_116_reserved_unminted"] is True
    assert r_audit["total_theorems_indexed"] == 146
    assert r_audit["children_boosted_count"] == 24
    assert r_audit["frp11_v241_z3_traps_caught"] == 12
    assert r_audit["frp11_v241_mutant_kill_ratio"] == 1.0
    assert r_audit["s1_autopoietic_leaves_certified_count"] == 8
    assert r_audit["k0_constitutional_mutations_count"] == 0

    r_read = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_FRP11_V241_L4"})
    assert r_read["ok"] is True
    assert r_read["overlay_mutated"] is False
    assert r_read["at_dream_direct_frp11_v241_read_verified"] is True

    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "25.0.0"
    assert hd["frp11_v241_ready"] is True
    assert hd["frp_v240_ready"] is True
    assert hd["tool_count"] == 10
    assert "frp11_v241_telemetry" in hd
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "25.0.0"

    html = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-frp-v240-reconsolidation" in html
    assert 'data-panel-slot="20"' in html
    assert "btn-frp-v240-sample" in html and "btn-frp-v240-fetch" in html
    assert "renderFrpV240" in html and "FRP/1.1" in html and "W14" in html
    assert "innerHTML" not in html[html.index("renderNocturnalV231"):]


def test_v241_cli_and_deploy_w14_dry_run(capsys: pytest.CaptureFixture[str]) -> None:
    rc = dream_cli_main(["frp11-v241", "--action", "audit", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True and payload["plan_id"] == "PLAN-110"

    dry = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts/deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--w14-frp11",
            "--dry-run",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    assert "dream-l4-sleep-job:v25.0.0" in dry.stdout
    assert "version=v25-0-0" in dry.stdout
    assert "run-w14-frp11-burst" in dry.stdout


@pytest.mark.deep
def test_v241_w14_local_sim_sharded_burst_and_tf32_guard() -> None:
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT)
    w14 = runner.run_frp11_v241_sharded_l4_burst(
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        use_jax_mjx=False,
        persist_gcs=False,
        is_self_check=True,
    )
    assert w14["ok"] is True
    assert w14["total_fuzz_crashes"] == 0
    assert w14["frp11_v241_z3_traps_caught"] == 12
    assert w14["frp11_v241_mutant_kill_ratio"] == 1.0
    assert w14["active_escrow_reserved_usd"] == 0.0
    assert w14.get("tf32_banned", True) is True


@pytest.mark.deep
def test_v241_w14_campaign_budget_cap_and_escrow_zero() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    camp = execute_live_frp11_v241_w14_campaign(
        repo_root=REPO_ROOT,
        store=scoped,
        bursts=1,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.10,
        persist_gcs=False,
        is_self_check=True,
    )
    assert camp["ok"] is True
    assert camp["l4_w14_bursts_completed"] == 1
    assert camp["total_w14_fuzz_crashes"] == 0
    assert float(camp["w14_settled_usd"]) <= 0.10
    assert float(camp["active_escrow_reserved_usd"]) == 0.0


@pytest.mark.deep
def test_v241_isolated_epoch_36_predicates_and_notebook_delta(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    w14_sim = {
        "ok": True,
        "run_id": "W14-TEST-SIM",
        "l4_w14_bursts_completed": 1,
        "all_bursts_nvidia_l4_attested": True,
        "total_w14_gpu_worlds": 131072,
        "total_w14_dpp_branches": 128,
        "total_w14_fuzz_inputs": 262144,
        "total_w14_fuzz_crashes": 0,
        "w14_settled_usd": 0.038,
        "active_escrow_reserved_usd": 0.0,
    }
    delta_p = tmp_path / "NOTEBOOK_DELTA_V180_TO_V241_ANISOTROPIC_FRP11_SPINAL.md"
    omnibus_p = tmp_path / "NOTEBOOK_V9_TO_V241_OMNIBUS.md"
    rep = FreeRunningAutonomyHarness.run_frp11_v241_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        delta_v180_v241_path=delta_p,
        omnibus_v241_path=omnibus_p,
        live_overlay_path=sdir / "live_overlay_state.json",
        latest_frp11_v241_l4_receipt=w14_sim,
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        wo_id=WO_ID_V241,
        simd_pytest_telemetry={"passed": 990, "failed": 0, "full_suite_duration_s": 13.0},
        deep_tier_pytest_passed=310,
        deep_tier_duration_s=98.0,
        workstation_git_sha_and_null_active_wo_verified=True,
        cockpit_drive_post_seal_commit_and_revision_verified=True,
        cloud_run_deployed_v241=True,
        cloud_run_revision="dream-mcp-cortex-00056-sim",
    )
    assert rep["ok"] is True
    assert rep["frp11_v241_telemetry"]["total_theorems_indexed"] == 146
    assert rep["frp11_v241_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert rep["frp11_v241_telemetry"]["children_boosted_count"] == 24
    pred = rep["acceptance_predicate_report"]
    assert pred["passed"] is True, pred
    assert pred["checked_count"] == 36
    assert pred["failures"] == []
    assert delta_p.stat().st_size >= 32_768
    assert omnibus_p.stat().st_size >= delta_p.stat().st_size
    assert "CONJ-AUTO-146" in delta_p.read_text(encoding="utf-8")
    assert "FRP/1.1" in omnibus_p.read_text(encoding="utf-8")
    assert render_notebook_delta_v180_to_v241_markdown(jdir, sdir)["ok"] is True
    assert render_notebook_v9_to_v241_omnibus_markdown(jdir, sdir)["ok"] is True


@pytest.mark.deep
def test_v241_server_smoke_subprocess() -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    proc = subprocess.run(
        [sys.executable, "-m", "dream_mcp.server", "--smoke"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "SMOKE_OK Dream 2025-11-25 10 version=25.0.0" in proc.stdout
    assert "f240_traps=12" in proc.stdout
    assert "f241_traps=12" in proc.stdout


@pytest.mark.deep
def test_v241_cli_spinal_tap_and_l4_read_actions(capsys: pytest.CaptureFixture[str]) -> None:
    rc1 = dream_cli_main(["frp11-v241", "--action", "spinal-tap", "--json"])
    assert rc1 == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["ok"] is True and out1["m3_q16_16_rne_spinal_tap_fold_verified"] is True

    rc2 = dream_cli_main(["frp11-v241", "--action", "read-latest", "--json"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["ok"] is True


@pytest.mark.deep
def test_v241_audit_uncached_and_report_markdown_integrity() -> None:
    aud = run_frp11_v241_audit(REPO_ROOT, write_docs=False, force_uncached=True)
    assert aud["ok"] is True
    assert aud["s1_autopoietic_leaves_certified_count"] == 8
    assert aud["children_boosted_count"] == 24
    assert aud["total_theorems_indexed"] == 146
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["frp11_v241_z3_traps_caught"] == 12
    assert aud["frp11_v241_mutant_kill_ratio"] == 1.0
    report_txt = render_frp11_v241_report_markdown(aud)
    assert "CRUC-FRP11-V241-ANISOTROPIC-GRAM-SCHMIDT" in report_txt
    assert "CONJ-AUTO-146..147" in report_txt and "8/8" in report_txt and "12/12" in report_txt

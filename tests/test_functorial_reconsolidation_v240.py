"""Project Dreamland v24.0.0 — Functorial Reconsolidation Pass (FRP/1.0) & W13 L4 Tests (PLAN-109)."""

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

from dream_mcp import DREAM_RESOURCE_NAME, VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autopoietic_upgrader import S1_SOLVER_LEAF_REGISTRY
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v240_markdown,
    render_notebook_v9_to_v240_omnibus_markdown,
)
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cli import main as dream_cli_main
from dreamland.epistemic_capsules import bundle_and_verify_frp_v240_capsules
from dreamland.epistemic_humility import audit_frp_v240_theorems
from dreamland.functorial_reconsolidation import (
    CRUCIBLE_FRP_PROBLEM_ID,
    ThreeFlagNullSpaceSplit,
    Z3FunctorialReconsolidationSaboteurGate,
    k0_verify_specialization_morphism,
    promote_functorial_reconsolidation_v240_theorems,
    render_frp_v240_report_markdown,
    run_frp_v240_audit,
    run_frp_v240_mutant_kill_audit,
    run_functorial_reconsolidation_verification,
    verify_crucible_frp_payload,
)
from dreamland.hyperbolic_dense_hippocampus import (
    weierstrass_lorentz_minkowski_barycenter_exact,
    weierstrass_lorentz_minkowski_barycenter_retract,
)
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, execute_live_frp_v240_w13_campaign
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel

REPO_ROOT = Path(__file__).resolve().parents[1]
DRIVE_ID_RE = re.compile(r"(?<![A-Za-z0-9_.])1(?=[A-Za-z0-9_-]*[a-z])[A-Za-z0-9_-]{27,43}\b")
WO_ID_V240 = "WO-DRM-047-FRP-V240-NULL-SPACE-RECONSOLIDATION"


def _load_script_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_memory_service() -> DreamMcpService:
    return DreamMcpService(DreamScopedStore(InMemoryGcsStore()))


def test_v240_version_metadata_docs_and_deploy_configs() -> None:
    assert VERSION == "24.3.0"
    assert importlib.metadata.version("project-dreamland") == "24.3.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.3.0"' in pp and "PLAN-109" in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini) <= 300
    assert "v24.3.0" in gemini[0]
    for plan in ("PLAN-109", "PLAN-108", "PLAN-107", "PLAN-106", "PLAN-105", "PLAN-104"):
        assert plan in gemini[2], f"Missing {plan} in GEMINI.md line 3"
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v24.0.0" in readme and "PLAN-109" in readme and "v23.2.0" in readme
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v24.3.0" in yaml_t and "version: v24-3-0" in yaml_t
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert df == dfd
    assert "VERSION == '24.3.0'" in df and "Z3FunctorialReconsolidationSaboteurGate" in df
    assert "verify_crucible_frp_v240.py" in df
    assert "Z3FunctorialReconsolidationSaboteurGate" in (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    dm = (REPO_ROOT / "scripts/deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v24-3-0" in dm and "ALLOW_UNAUTH_ARGS" in dm
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w13-frp" in ds and "run-w13-frp-burst" in ds and "v24.3.0" in ds
    pr = (REPO_ROOT / "scripts/provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v24.3.0" in pr
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_v240_repo_api_manifest_budget() -> None:
    manifest = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    size_bytes = len(json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8"))
    assert size_bytes <= 8192, f"Manifest size {size_bytes} > 8192"


def test_v240_reference_verifier_script_matches_engine() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/verify_crucible_frp_v240.py")],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    script_rep = json.loads(proc.stdout)
    eng_rep = run_functorial_reconsolidation_verification()
    assert script_rep["problem_id"] == CRUCIBLE_FRP_PROBLEM_ID
    assert script_rep["capsule_sha256"] == eng_rep["capsule_sha256"]
    assert script_rep["active_l0_theorems_before"] == 25
    assert script_rep["active_l0_theorems_after"] == 1
    assert script_rep["mirage_quarantined_witness"] == "REFUTED_AT_WITNESS_n=40"
    assert script_rep["parent_boltzmann_mass_before"] == pytest.approx(0.231166, abs=1e-6)
    assert script_rep["parent_boltzmann_mass_after"] == pytest.approx(1.0, abs=1e-6)
    assert script_rep["svd_distinguishing_sigma_minus"] == pytest.approx(0.09599, abs=1e-5)
    assert script_rep["lorentz_minkowski_mass_sq"] == pytest.approx(6785 / 2214, abs=1e-7)
    assert script_rep["lorentz_tau_mean_to_retracted"] == [1.859079, 1.061968]
    assert script_rep["mutants_killed"] == "8/8"


def test_v240_three_flag_split_and_k0_oracle() -> None:
    split = ThreeFlagNullSpaceSplit()
    u_core, p_perp, q_scar, p_plastic = split.u_core, split.p_perp, split.q_scar, split.p_plastic
    orth = split.orthogonality_metrics()
    assert u_core.shape == (512, 32)
    assert q_scar.shape == (512, 16)
    assert orth["core_scar_fro"] < 1e-14
    assert orth["plastic_core_fro"] < 1e-14
    assert orth["plastic_scar_fro"] < 1e-14
    assert float(np.linalg.norm(p_perp - (q_scar @ q_scar.T + p_plastic))) < 1e-14

    ok, reason = k0_verify_specialization_morphism(1, lambda n: (n + 2) * (n + 1))
    assert ok is True and reason == "CERTIFIED_MORPHISM_d=1"
    bad_ok, bad_reason = k0_verify_specialization_morphism(1, lambda n: (n + 2) * (n + 1) + (n // 40))
    assert bad_ok is False and bad_reason == "REFUTED_AT_WITNESS_n=40"
    vac_ok, vac_reason = k0_verify_specialization_morphism(1, lambda n: (n + 3) * ((n + 3) * (n + 2) // 2))
    assert vac_ok is False and vac_reason.startswith("REFUTED_AT_WITNESS_")


def test_v240_tubular_bessel_ablation_and_exact_minkowski_barycenter() -> None:
    eng_rep = run_functorial_reconsolidation_verification()
    assert eng_rep["parent_mass_if_mirage_unquarantined"] == pytest.approx(0.703239, abs=1e-5)
    assert eng_rep["children_boosted_count"] >= 18
    assert eng_rep["children_boosted_count"] == 23

    from fractions import Fraction

    u_pts = [
        [Fraction(2, 5), Fraction(1, 5)],
        [Fraction(-1, 5), Fraction(3, 5)],
        [Fraction(1, 3), Fraction(-2, 5)],
    ]
    gammas = [Fraction(1, 3), Fraction(1, 3), Fraction(1, 3)]
    exact = weierstrass_lorentz_minkowski_barycenter_exact(u_pts, gammas)
    assert exact["ok"] is True
    assert exact["minkowski_mass_sq_exact"] == "6785/2214"
    assert exact["sos_rhs_matches_exact"] is True
    ret = weierstrass_lorentz_minkowski_barycenter_retract(
        np.asarray([[0.4, 0.2], [-0.2, 0.6], [1.0 / 3.0, -0.4]], dtype=np.float64),
        np.asarray([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0], dtype=np.float64),
    )
    assert ret["ok"] is True and ret["tau_retracted"] < ret["tau_mean"]
    assert ret["minkowski_mass_sq"] == pytest.approx(6785 / 2214, abs=1e-12)


def test_v240_lean4_theorems_humility_and_conj116_unminted() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    for fn in (
        lk.prove_conj143_frp_gram_2x2_determinant_and_discriminant_sos,
        lk.prove_conj144_tubular_bessel_unit_ceiling_positivstellensatz,
        lk.prove_conj145_weierstrass_lorentz_minkowski_barycenter_mass_sos,
    ):
        res = fn()
        assert res["ok"] is True and res["sorry_axioms_admitted"] == 0

    promo = promote_functorial_reconsolidation_v240_theorems()
    assert promo["ok"] is True
    assert promo["promoted_theorem_ids"] == ["CONJ-AUTO-143", "CONJ-AUTO-144", "CONJ-AUTO-145"]
    assert promo["conj_auto_116_reserved_unminted"] is True
    assert promo["sorry_axioms_admitted"] == 0
    assert float(promo["min_taste_score"]) >= 0.45

    hum = audit_frp_v240_theorems()
    assert hum["ok"] is True
    assert hum["false_pin04_novelty_claims"] == 0
    assert hum["epistemic_humility_audit_verified"] is True
    assert "CONJ-AUTO-116" not in hum["theorem_ids"]


def test_v240_z3_traps_mutants_s1_leaves_and_oci_capsules() -> None:
    z3_rep = Z3FunctorialReconsolidationSaboteurGate().run_all_traps()
    assert z3_rep["ok"] is True
    assert z3_rep["all_traps_caught"] is True
    assert z3_rep["frp_v240_z3_traps_caught"] == 12
    assert Z3FunctorialReconsolidationSaboteurGate().evaluate_state({"s1_leaves_certified": 6})["safe"] is False

    mut = run_frp_v240_mutant_kill_audit()
    assert mut["ok"] is True
    assert mut["frp_v240_mutant_kill_ratio"] == 1.0
    assert mut["mutants_killed"] == 10

    assert len(S1_SOLVER_LEAF_REGISTRY) == 10
    assert any(entry.get("leaf_id") == "vectorized_tubular_bessel_score_batch" for entry in S1_SOLVER_LEAF_REGISTRY)

    caps = bundle_and_verify_frp_v240_capsules()
    assert caps["ok"] is True
    assert caps["oci_iroh_blake3_v240_capsules_verified"] is True
    assert caps["capsules_verified_count"] == 4
    assert caps["adversarial_blocked_count"] == 2

    # Direct verifier payload guard checks (zero-trust full capsule schema)
    good = run_functorial_reconsolidation_verification()
    valid_payload = {
        "capsule_version": "CRUCIBLE/1.0",
        "problem_id": CRUCIBLE_FRP_PROBLEM_ID,
        "active_l0_theorems_before": good["active_l0_theorems_before"],
        "active_l0_theorems_after": good["active_l0_theorems_after"],
        "mirage_folded": False,
        "mirage_quarantined_witness": good["mirage_quarantined_witness"],
        "eta_f": 0.75,
        "core_tube_bleed_fro": 4.4e-16,
        "scar_tube_bleed_fro": 3.7e-16,
        "parent_boltzmann_mass_before": good["parent_boltzmann_mass_before"],
        "parent_boltzmann_mass_after": good["parent_boltzmann_mass_after"],
        "u_points": [["2/5", "1/5"], ["-1/5", "3/5"], ["1/3", "-2/5"]],
        "weights": ["1/3", "1/3", "1/3"],
    }
    assert verify_crucible_frp_payload(valid_payload)["ok"] is True
    bad = dict(valid_payload)
    bad["mirage_quarantined_witness"] = "FOLDED_MIRAGE"
    assert verify_crucible_frp_payload(bad)["ok"] is False
    bad_eta = dict(valid_payload)
    bad_eta["eta_f"] = 1.45
    assert verify_crucible_frp_payload(bad_eta)["ok"] is False


def test_v240_mcp_fast_paths_health_and_panel20() -> None:
    svc = _make_memory_service()
    listed = [t["name"] for t in svc.list_tools()]
    assert listed == DREAM_TOOL_NAMES and len(listed) == 10

    r_audit = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "FRP_V240_AUDIT"})
    assert r_audit["ok"] is True
    assert r_audit["overlay_mutated"] is False
    assert r_audit["conj_auto_116_reserved_unminted"] is True
    assert r_audit["total_theorems_indexed"] == 144
    assert r_audit["frp_v240_z3_traps_caught"] == 12
    assert r_audit["frp_v240_mutant_kill_ratio"] == 1.0
    assert r_audit["s1_autopoietic_leaves_certified_count"] == 7
    assert r_audit["k0_constitutional_mutations_count"] == 0

    r_read = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "READ_LATEST_FRP_V240_L4"})
    assert r_read["ok"] is True
    assert r_read["overlay_mutated"] is False
    assert r_read["at_dream_direct_frp_v240_read_verified"] is True

    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.3.0"
    assert hd["frp_v240_ready"] is True
    assert hd["edges_v232_ready"] is True
    assert hd["tool_count"] == 10
    assert "frp_v240_telemetry" in hd
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "24.3.0"

    html = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-frp-v240-reconsolidation" in html
    assert 'data-panel-slot="20"' in html
    assert 'data-panel-slot="19"' in html
    assert "renderFrpV240" in html
    assert "innerHTML" not in html[html.index("renderNocturnalV231"):]

    smod = _load_script_module("scripts/sync_cockpit_drive_feed.py", "sync_v240_test")
    titles = dict(smod.NOTEBOOK_SYNC_TARGETS)
    assert "NOTEBOOK_DELTA_V180_TO_V243_ANTIGRAVITY_SDK_LITERT_PLUGIN.md" in titles
    assert "NOTEBOOK_V9_TO_V243_OMNIBUS.md" in titles
    md = smod.build_cockpit_feed_markdown(REPO_ROOT, snapshot_override={"frp_v240_telemetry": r_audit}, version="24.0.0")
    assert "Functorial Reconsolidation Pass (FRP/1.0) & W13-FRP L4 Burst" in md
    assert not DRIVE_ID_RE.search(md)


def test_v240_w13_smoke_cli_and_deploy_dry_run(capsys: pytest.CaptureFixture[str]) -> None:
    rc = dream_cli_main(["frp-v240", "--action", "audit", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True and payload["plan_id"] == "PLAN-109"

    dry = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts/deploy_dream_sleep_job.sh"), "--profile", "gpu-l4", "--shape", "l4-4c16g", "--w13-frp", "--dry-run"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    assert "dream-l4-sleep-job:v24.3.0" in dry.stdout
    assert "run-w13-frp-burst" in dry.stdout


@pytest.mark.deep
def test_v240_w13_local_sim_burst_and_campaign() -> None:
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT)
    w13 = runner.run_frp_v240_sharded_l4_burst(
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        use_jax_mjx=False,
        persist_gcs=False,
        is_self_check=True,
    )
    assert w13["ok"] is True
    assert w13["total_fuzz_crashes"] == 0
    assert w13["frp_v240_z3_traps_caught"] == 12
    assert w13["frp_v240_mutant_kill_ratio"] == 1.0
    assert w13["active_escrow_reserved_usd"] == 0.0

    camp = execute_live_frp_v240_w13_campaign(
        repo_root=REPO_ROOT,
        bursts=1,
        l4_burst_mode="local-sim",
        persist_gcs=False,
        is_self_check=True,
    )
    assert camp["ok"] is True
    assert camp["l4_w13_bursts_completed"] == 1
    assert camp["total_w13_fuzz_crashes"] == 0


@pytest.mark.deep
def test_v240_isolated_epoch_notebook_delta_and_smoke_subprocess(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    w13_sim = {
        "ok": True,
        "run_id": "W13-TEST-SIM",
        "l4_w13_bursts_completed": 1,
        "all_bursts_nvidia_l4_attested": True,
        "total_w13_gpu_worlds": 131072,
        "total_w13_dpp_branches": 128,
        "total_w13_fuzz_inputs": 262144,
        "total_w13_fuzz_crashes": 0,
        "w13_settled_usd": 0.042,
        "active_escrow_reserved_usd": 0.0,
    }
    delta_p = tmp_path / "NOTEBOOK_DELTA_V180_TO_V240_FRP_NULL_SPACE_RECONSOLIDATION.md"
    omnibus_p = tmp_path / "NOTEBOOK_V9_TO_V240_OMNIBUS.md"
    rep = FreeRunningAutonomyHarness.run_frp_v240_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        delta_v180_v240_path=delta_p,
        omnibus_v240_path=omnibus_p,
        live_overlay_path=sdir / "live_overlay_state.json",
        latest_frp_v240_l4_receipt=w13_sim,
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        wo_id=WO_ID_V240,
        simd_pytest_telemetry={"passed": 940, "failed": 0, "full_suite_duration_s": 12.5},
        deep_tier_pytest_passed=280,
        deep_tier_duration_s=95.0,
        cloud_run_deployed_v240=True,
        cloud_run_revision="dream-mcp-cortex-00055-sim",
    )
    assert rep["ok"] is True
    assert rep["frp_v240_telemetry"]["total_theorems_indexed"] == 144
    assert rep["frp_v240_telemetry"]["conj_auto_116_reserved_unminted"] is True
    pred = rep["acceptance_predicate_report"]
    assert pred["passed"] is True, pred
    assert pred["checked_count"] == 32
    assert pred["failures"] == []
    delta_bytes = delta_p.stat().st_size
    assert delta_bytes >= 32_768, f"Expected >= 32 KB notebook delta, got {delta_bytes}"
    report_txt = render_frp_v240_report_markdown(run_frp_v240_audit(REPO_ROOT, write_docs=False))
    assert "0.703239" in report_txt and "23/24" in report_txt and "2.903898" in report_txt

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
    assert "SMOKE_OK Dream 2025-11-25 10 version=24.3.0" in proc.stdout
    assert "f240_traps=12" in proc.stdout

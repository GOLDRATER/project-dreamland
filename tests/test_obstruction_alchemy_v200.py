"""Project Dreamland v20.0.0 — Centennial Blind Obstruction Alchemy, Defect Cohomology & Holonomy L4 Flight Tests (PLAN-100)."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from starlette.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v200_markdown,
    render_notebook_v9_to_v200_omnibus_markdown,
)
from dreamland.cli import main as cli_main
from dreamland.cortical_512 import Cortical5LobeAtlas, project_lobe1_lobe2_bridge_into_512
from dreamland.ast_mdl import ConceptLibrary
from dreamland.cross_lobe_synthesizer import _register_cross_lobe_concepts
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.egraph_canonicalizer import ProofProducingEGraph
from dreamland.epistemic_capsules import bundle_and_verify_obstruction_cohomology_capsules
from dreamland.epistemic_humility import EpistemicHumilityClassifier, compute_lobe1_lobe2_chasm_lift
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, read_latest_obstruction_holonomy_l4_receipt
from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.nocturnal_odyssey import hydrate_nocturnal_postcard_from_sidecars
from dreamland.obstruction_alchemy import (
    DefectCohomologyCollider,
    ObstructionFunctorSynthesizer,
    Z3ObstructionAlchemySaboteurGate,
    ZeroPreseededBracketAstAuditor,
    promote_obstruction_v200_theorems,
    run_obstruction_alchemy_v200_audit,
    run_obstruction_mutant_kill_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
JOURNALS_DIR = REPO_ROOT / "docs" / "dreamland" / "journals"


def _load_sync_module():
    spec = importlib.util.spec_from_file_location(
        "_sync_drive_v200_test",
        str(REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py"),
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_v200_version_and_docs_alignment() -> None:
    assert VERSION == "24.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.0.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300
    assert "v24.0.0" in gemini_lines[0]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v20.0.0" in readme and "PLAN-100" in readme and "v19.4.0" in readme
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert (REPO_ROOT / "docs" / "dreamland" / "cathedral" / "OBSTRUCTION_ALCHEMY_AND_DEFECT_COHOMOLOGY_V200.md").is_file()


def test_zero_preseeded_bracket_ast_auditor_clean_and_hash_locked() -> None:
    rep = ZeroPreseededBracketAstAuditor().audit_solver_module()
    assert rep["ok"] is True
    assert rep["zero_preseeded_bracket_ast_verified"] is True
    assert rep["lexeme_violations"] == []
    assert rep["solver_auditor_ref_violations"] == []
    assert len(rep["obstruction_solver_ast_sha256"]) == 64


def test_zero_preseeded_bracket_ast_auditor_blocks_sabotage() -> None:
    poisoned_src = "def cheat(a, b):\n    return commutator(a, b)\n"
    rep = ZeroPreseededBracketAstAuditor().audit_solver_source(poisoned_src, allow_auditor_lexeme_table=False)
    assert rep["ok"] is False
    assert rep["zero_preseeded_bracket_ast_verified"] is False
    assert len(rep["lexeme_violations"]) >= 1


def test_zero_preseeded_bracket_ast_auditor_blocks_second_lexeme_family() -> None:
    poisoned_src = "def helper(u, v, w):\n    val = jacobi_residual(u, v, w)\n    return val\n"
    rep = ZeroPreseededBracketAstAuditor().audit_solver_source(poisoned_src, allow_auditor_lexeme_table=False)
    assert rep["ok"] is False
    assert rep["zero_preseeded_bracket_ast_verified"] is False
    assert any("jacobi" in item for item in rep["lexeme_violations"])


def test_obstruction_functor_synthesizer_discovers_obs1_and_obs2() -> None:
    rep = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["synthesis"]
    assert rep["ok"] is True
    assert rep["zero_preseeded_bracket_ast_verified"] is True
    assert rep["obstruction_solver_ast_hash_locked"] is True
    assert rep["vacuous_defect_tautology_rejected"] is True
    assert rep["primitive_obstructions_discovered"] >= 2
    assert rep["spurious_noise_laws_admitted"] == 0
    prim_ids = [rec["operator_id"] for rec in rep["primitive_obstructions"]]
    assert "OBS_1" in prim_ids and "OBS_2" in prim_ids


def test_defect_cohomology_collider_proves_second_order_closures() -> None:
    rep = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["cohomology"]
    assert rep["ok"] is True
    assert rep["second_order_cohomology_closures_proved"] >= 4
    assert all(bool(item["ok"]) and bool(item["mutant_killed"]) for item in rep["closures"])


def test_lean4_conj130_and_conj131_zero_sorry() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    c130 = lk.prove_noncommutative_plaquette_holonomy_and_jacobi_d2_conj130()
    c131 = lk.prove_vec3_cross_associator_and_cyclic_bianchi_conj131()
    assert c130["ok"] is True and int(c130["sorry_axioms_admitted"]) == 0
    assert c131["ok"] is True and int(c131["sorry_axioms_admitted"]) == 0
    assert lk.prove_conj130_plaquette_holonomy_d2()["ok"] is True
    assert lk.prove_conj131_vec3_defect_cyclic()["ok"] is True


def test_egraph_canonicalizer_obstruction_rules() -> None:
    eg = ProofProducingEGraph()
    assert eg.canonicalize_expr("(I+h*A)*(I+h*B) - (I+h*B)*(I+h*A)", "RATIONAL_ALG").canonical_expr == "h^2*(A*B - B*A)"
    assert eg.canonicalize_expr("(u x v) x w - u x (v x w)", "LIE_SO3_SE3").canonical_expr == "(u . v)*w - (v . w)*u"
    assert eg.canonicalize_expr("B*A - A*B", "RATIONAL_ALG").canonical_expr == "A*B - B*A"


def test_cross_lobe_synthesizer_registers_xlobe_obstruction_templates() -> None:
    lib = ConceptLibrary()
    _register_cross_lobe_concepts(lib)
    ids = set(lib._concepts.keys())
    assert "XLOBE_plaquette_holonomy_lhs" in ids
    assert "XLOBE_plaquette_holonomy_rhs" in ids
    assert "XLOBE_vec3_cross_assoc_lhs" in ids
    assert "XLOBE_vec3_cross_assoc_rhs" in ids


def test_chasm1_lobe1_lobe2_lift_and_core_orthogonality() -> None:
    lift = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["lobe1_lobe2_lift"]
    assert lift["ok"] is True
    assert float(lift["lobe1_lobe2_affinity_after"]) >= 0.25
    assert float(lift["lobe4_lobe5_affinity_after"]) >= 0.50
    assert float(lift["core_drift_fro"]) < 1e-12


def test_project_lobe1_lobe2_bridge_helper_preserves_u_core_orthogonality() -> None:
    rng = np.random.default_rng(200)
    raw = rng.normal(size=(512, 32))
    u_core, _ = np.linalg.qr(raw)
    base_b = np.zeros((512, 48), dtype=np.float64)
    base_a = np.zeros((48, 512), dtype=np.float64)
    b_post, a_post, meta = project_lobe1_lobe2_bridge_into_512(
        u_core_512=u_core,
        b_r_512=base_b,
        a_r_512=base_a,
        bridge_blobs=["chasm1_test_plaquette", "chasm1_test_cross_assoc"],
    )
    assert meta["orthogonal_verified"] is True
    assert float(np.linalg.norm(u_core.T @ b_post, ord="fro")) < 1e-12
    assert b_post.shape[0] == 512 and a_post.shape[1] == 512
    assert Cortical5LobeAtlas().compute_atlas(u_core_512=u_core, b_r_512=b_post, a_r_512=a_post)["core_to_atlas_leakage_fro"] < 1e-11


def test_epistemic_humility_classifier_three_gates_and_false_novelty_block() -> None:
    cls = EpistemicHumilityClassifier()
    rep = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["humility"]
    assert rep["ok"] is True
    assert rep["epistemic_humility_audit_verified"] is True
    assert int(rep["false_pin04_novelty_claims"]) == 0
    assert rep["pin04_status"] == "OPEN_HORIZON_UNCLAIMED"
    assert all(val == "CLASSICAL_STRUCTURAL_REDISCOVERY" for val in rep["theorem_classifications"].values())
    spoof = cls.cross_check_registry_and_classical_catalog(
        theorem_id="CONJ-AUTO-130",
        expr="A*B - B*A",
        title="non-commutative plaquette holonomy Jacobi d^2=0 over gl_n",
        claim_pin04_novelty=True,
    )
    assert spoof["blocked_false_novelty_attempt"] is True
    assert spoof["classification"] == "CLASSICAL_STRUCTURAL_REDISCOVERY"


def test_oci_iroh_blake3_obstruction_capsules_roundtrip() -> None:
    rep = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["humility"]["gate3_capsules"]
    assert rep["ok"] is True
    assert rep["oci_iroh_blake3_obstruction_capsules_verified"] is True
    assert int(rep["capsules_verified_count"]) == 3


def test_z3_obstruction_alchemy_saboteur_gate_ten_traps() -> None:
    rep = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["z3_gate"]
    assert rep["ok"] is True
    assert int(rep["obstruction_z3_traps_caught"]) >= 10


def test_obstruction_mutant_kill_audit_perfect_ratio() -> None:
    rep = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)["mutant_audit"]
    assert rep["ok"] is True
    assert float(rep["obstruction_mutant_kill_ratio"]) == 1.0


def test_obstruction_v200_cached_audit_summary() -> None:
    aud = run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["zero_preseeded_bracket_ast_verified"] is True
    assert aud["obstruction_solver_ast_hash_locked"] is True
    assert aud["vacuous_defect_tautology_rejected"] is True
    assert int(aud["primitive_obstructions_discovered"]) >= 2
    assert int(aud["second_order_cohomology_closures_proved"]) >= 4
    assert int(aud["spurious_noise_laws_admitted"]) == 0
    assert float(aud["lobe1_lobe2_affinity_after"]) >= 0.25
    assert int(aud["sorry_axioms_admitted"]) == 0
    assert aud["conj_auto_116_reserved_unminted"] is True


def test_nocturnal_postcard_merkle_parity_hydration() -> None:
    fake_head = "a" * 64
    payload = {
        "merkle_head_sha256": "b" * 64,
        "total_theorems_indexed": 120,
        "morning_postcard": {
            "merkle_head_sha256": "c" * 64,
            "total_theorems_indexed": 120,
            "markdown": "- **Merkle Head Anchor:** `deadbeefdeadbeef`\n- `total_theorems_indexed = 120`\n",
        },
    }
    hydrate_nocturnal_postcard_from_sidecars(
        payload,
        repo_root=str(REPO_ROOT),
        merkle_head_sha256=fake_head,
        total_theorems_indexed=130,
    )
    assert payload["nocturnal_postcard_merkle_parity_verified"] is True
    assert payload["merkle_head_sha256"] == fake_head
    assert payload["morning_postcard"]["merkle_head_sha256"] == fake_head
    assert fake_head in payload["morning_postcard"]["markdown"]
    assert "total_theorems_indexed = 130" in payload["morning_postcard"]["markdown"]


def test_at_dream_obstruction_hot_reads_and_zero_overlay_mutation() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(mem)
    aud_oc = svc.call_tool("dream", {"mode": "OPEN_COLLIDER", "action": "OBSTRUCTION_ALCHEMY_AUDIT"})
    assert aud_oc["ok"] is True and aud_oc["overlay_mutated"] is False
    assert aud_oc["at_dream_direct_obstruction_read_verified"] is True
    read_cl = svc.call_tool("dream", {"mode": "CROSS_LOBE_SYNTHESIS", "action": "READ_LATEST_OBSTRUCTION_HOLONOMY_L4_FLIGHT"})
    assert read_cl["ok"] is True and read_cl["overlay_mutated"] is False
    assert read_cl["at_dream_direct_obstruction_read_verified"] is True
    read_ps = svc.call_tool("dream", {"mode": "PUBSUB_SLEEP_JOBS", "action": "READ_LATEST_OBSTRUCTION_HOLONOMY_L4_FLIGHT"})
    assert read_ps["ok"] is True and read_ps["mode"] == "PUBSUB_SLEEP_JOBS"
    read_hz = svc.call_tool("dream_sovereign_horizon", {"action": "OBSTRUCTION_ALCHEMY_AUDIT"})
    assert read_hz["ok"] is True and read_hz["overlay_mutated"] is False
    pc = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "MORNING_POSTCARD"})
    assert pc["ok"] is True and pc["nocturnal_postcard_merkle_parity_verified"] is True
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_dream_bus_obstruction_receipt_roundtrip_and_status() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(mem)
    sample = {
        "schema": "dreamland.obstruction_holonomy_l4_receipt.v200",
        "version": "20.0.0",
        "run_id": "OBSTRUCTION-UNIT-001",
        "shards_reconciled": 2,
        "task_count": 2,
        "total_holonomy_worlds": 65536,
        "conj_auto_116_reserved_unminted": True,
        "ok": True,
    }
    wres = bus.write_obstruction_holonomy_l4_receipt(sample, run_id="OBSTRUCTION-UNIT-001", local_path=None)
    assert int(wres["latest_generation"]) >= 1
    got, ggen = bus.read_latest_obstruction_holonomy_l4_receipt(local_fallback_path=None)
    assert isinstance(got, dict) and got["run_id"] == "OBSTRUCTION-UNIT-001" and int(ggen) >= 1
    summary = bus.status_summary()
    assert summary["latest_obstruction_holonomy_l4_generation"] == int(ggen)
    assert bus.dispatch("READ_LATEST_OBSTRUCTION_HOLONOMY_L4_FLIGHT")["found"] is True


def test_health_console_sse_and_observatory_panel12() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=mem)
    client = TestClient(app)
    r_health = client.get("/health")
    assert r_health.status_code == 200
    hd = r_health.json()
    assert hd["version"] == "24.0.0"
    assert hd["obstruction_v200_ready"] is True
    assert "obstruction_alchemy_v200_telemetry" in hd
    assert "latest_obstruction_holonomy_l4_receipt" in hd
    assert "latest_obstruction_holonomy_l4_generation" in hd
    r_con = client.get("/console")
    assert r_con.status_code == 200
    assert "obstruction-v200-badge" in r_con.text
    assert "obstruction-v200-card" in r_con.text
    assert "obstruction_alchemy_v200_telemetry" in r_con.text
    r_sse = client.get("/console/events?max_events=1")
    assert r_sse.status_code == 200
    assert "event: obstruction_alchemy_v200_telemetry" in r_sse.text
    obs_html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-obstruction-holonomy-l4-flight" in obs_html
    assert "btn-obstruction-sample" in obs_html
    assert "btn-obstruction-fetch" in obs_html
    assert "obstruction-holonomy-kv" in obs_html
    assert "innerHTML" not in obs_html


def test_deploy_dream_sleep_job_obstruction_flight_dry_run() -> None:
    env = {**os.environ, "DREAMLAND_ALLOW_PAID_L4_EXECUTION": "0"}
    proc = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--obstruction-flight",
            "--tasks",
            "2",
            "--run-id",
            "OB-DRYRUN-01",
            "--dry-run",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "dream-l4-sleep-job:v24.0.0" in proc.stdout
    assert "run-obstruction-flight" in proc.stdout
    assert "DREAMLAND_OBSTRUCTION_RUN_ID=OB-DRYRUN-01" in proc.stdout
    assert "version=v24-0-0" in proc.stdout


def test_sync_cockpit_drive_feed_v200_ordering_and_zero_ids() -> None:
    smod = _load_sync_module()
    md = smod.build_cockpit_feed_markdown(
        REPO_ROOT,
        obstruction_holonomy_flight_receipt={
            "run_id": "OB-FEED-CHECK",
            "shards_reconciled": 2,
            "task_count": 2,
            "total_holonomy_worlds": 65536,
            "lobe1_lobe2_affinity_after": 0.5332,
            "obstruction_z3_traps_caught": 10,
            "flight_settled_usd": 0.04,
        },
        version="20.0.0",
    )
    i200 = md.index("`v20.0.0`")
    i194 = md.index("`v19.4.0`")
    i193 = md.index("`v19.3.0`")
    i192 = md.index("`v19.2.0`")
    assert i200 < i194 < i193 < i192
    assert "OB-FEED-CHECK" in md
    assert "NOTEBOOK_DELTA_V180_TO_V240_FRP_NULL_SPACE_RECONSOLIDATION.md" in dict(smod.NOTEBOOK_SYNC_TARGETS)
    assert "NOTEBOOK_V9_TO_V240_OMNIBUS.md" in dict(smod.NOTEBOOK_SYNC_TARGETS)


def test_w7_obstruction_holonomy_collider_smoke_rollout() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=mem, governor=Tier2L4BudgetGovernor(store=mem))
    w7 = runner.run_workload_w7_obstruction_holonomy_collider(num_worlds=64, steps=8, use_jax=False)
    assert w7["ok"] is True
    assert w7["workload_id"] == "W7_OBSTRUCTION_HOLONOMY_COLLIDER"
    assert float(w7["max_so3_det_err"]) < 1e-12
    assert float(w7["max_sl2_det_err"]) < 1e-12
    assert float(w7["max_bianchi_cube_holonomy_err"]) < 1e-12
    assert float(w7["max_lie_bianchi_err"]) < 1e-12
    assert float(w7["curvature_multiscale_decay_ratio"]) >= 8.0


def test_cli_obstruction_flight_audit_and_z3_json(capsys: pytest.CaptureFixture[str]) -> None:
    rc_a = cli_main(["obstruction-flight", "--action", "audit", "--json"])
    assert rc_a == 0
    out_a = json.loads(capsys.readouterr().out)
    assert out_a["ok"] is True and out_a["zero_preseeded_bracket_ast_verified"] is True
    rc_z = cli_main(["obstruction-flight", "--action", "z3-gate", "--json"])
    assert rc_z == 0
    out_z = json.loads(capsys.readouterr().out)
    assert out_z["ok"] is True and int(out_z["obstruction_z3_traps_caught"]) >= 10


def test_cli_sleep_job_read_latest_obstruction_flight(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["sleep-job", "--action", "read-latest-obstruction-flight", "--json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and out["action"] == "read-latest-obstruction-flight"


@pytest.mark.deep
def test_deep_w7_two_shard_in_memory_gcs_flight() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=mem, governor=Tier2L4BudgetGovernor(store=mem))
    fl = runner.run_obstruction_holonomy_sharded_l4_flight(
        run_id="OB-DEEP-FLIGHT-01",
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        persist_gcs=True,
        is_self_check=True,
    )
    assert fl["ok"] is True
    assert fl["shards_reconciled"] == 2
    assert fl["total_holonomy_worlds"] >= 1024
    assert fl["total_dpp_branches"] >= 64
    assert fl["total_fuzz_crashes"] == 0
    assert float(fl["active_escrow_reserved_usd"]) == 0.0
    hot = read_latest_obstruction_holonomy_l4_receipt(store=mem, repo_root=REPO_ROOT, local_fallback_path=None)
    assert hot["found"] is True and hot["latest_obstruction_holonomy_l4_receipt"]["run_id"] == "OB-DEEP-FLIGHT-01"


@pytest.mark.deep
def test_deep_w7_higher_scale_bianchi_cube_precision() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=mem, governor=Tier2L4BudgetGovernor(store=mem))
    w7 = runner.run_workload_w7_obstruction_holonomy_collider(num_worlds=2048, steps=32, use_jax=False, seed=205)
    assert w7["ok"] is True
    assert float(w7["max_so3_ortho_err"]) < 1e-12
    assert float(w7["euler_vs_cayley_drift_ratio"]) > 1e6
    assert float(w7["max_bianchi_cube_holonomy_err"]) < 1e-12


@pytest.mark.deep
def test_deep_notebook_delta_and_omnibus_v200_render(tmp_path: Path) -> None:
    delta_out = tmp_path / "delta_v200.md"
    omni_out = tmp_path / "omnibus_v200.md"
    d_res = render_notebook_delta_v180_to_v200_markdown(JOURNALS_DIR, REPO_ROOT, output_path=delta_out)
    o_res = render_notebook_v9_to_v200_omnibus_markdown(JOURNALS_DIR, REPO_ROOT, output_path=omni_out)
    assert d_res["entries_count"] >= 1
    assert "v20.0.0" in delta_out.read_text(encoding="utf-8")
    assert o_res["omnibus_h1_banner_synced"] is True
    assert "through v20.0.0 Chronological Notebook Omnibus" in omni_out.read_text(encoding="utf-8")


@pytest.mark.deep
def test_deep_centennial_plan100_epoch_runner_35_predicates(tmp_path: Path) -> None:
    jcopy = tmp_path / "journals"
    scopy = tmp_path / "sidecars"
    shutil.copytree(JOURNALS_DIR, jcopy)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", scopy)
    ep = FreeRunningAutonomyHarness.run_obstruction_alchemy_v200_epoch(
        journals_dir=jcopy,
        sidecars_dir=scopy,
        capsule_path=scopy / "latest_capsule.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        delta_v180_v200_path=tmp_path / "delta.md",
        omnibus_v200_path=tmp_path / "omnibus.md",
        morning_postcard_path=tmp_path / "postcard.json",
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v200=True,
        cloud_run_revision="dream-mcp-cortex-test",
        simd_pytest_telemetry={"passed": 776, "failed": 0, "full_suite_duration_s": 11.2},
    )
    assert ep["ok"] is True
    assert ep["acceptance_predicate_report"]["passed"] is True
    assert ep["acceptance_predicate_report"]["checked_count"] == 35
    tel = ep["obstruction_alchemy_v200_telemetry"]
    assert int(tel["total_theorems_indexed"]) >= 130
    assert float(tel["lobe1_lobe2_affinity_after"]) >= 0.25
    assert float(tel["lobe4_lobe5_affinity_after"]) >= 0.50
    assert float(tel["core_drift_fro"]) < 1e-12
    assert tel["nocturnal_postcard_merkle_parity_verified"] is True
    assert tel["conj_auto_116_reserved_unminted"] is True


@pytest.mark.deep
def test_deep_promote_obstruction_v200_theorems_idempotent() -> None:
    from dreamland.daemon import IncubationDaemon

    daemon = IncubationDaemon.boot_from_journals(JOURNALS_DIR, seed=42)
    first = promote_obstruction_v200_theorems(library=daemon.library, existing_theorems=daemon.endogenous_theorems)
    assert first["ok"] is True and int(first["sorry_axioms_admitted"]) == 0
    combined = list(daemon.endogenous_theorems) + list(first["new_theorems"])
    second = promote_obstruction_v200_theorems(library=daemon.library, existing_theorems=combined)
    assert second["ok"] is True and len(second["new_theorems"]) == 0
    assert second["conj_auto_116_reserved_unminted"] is True


@pytest.mark.deep
def test_deep_ast_auditor_rejects_all_eight_banned_lexemes() -> None:
    aud = ZeroPreseededBracketAstAuditor()
    samples = [
        "commutator",
        "lie_bracket",
        "jacobi",
        "associator",
        "bianchi",
        "bch",
        "grassmann",
        "yang_mills",
    ]
    for tok in samples:
        rep = aud.audit_solver_source(f"def fn_{tok}(x):\n    return x\n", allow_auditor_lexeme_table=False)
        assert rep["ok"] is False, f"Auditor missed banned lexeme {tok}"


@pytest.mark.deep
def test_deep_fresh_subprocess_import_latency_under_250ms() -> None:
    code = (
        "import time; t0=time.perf_counter(); import dreamland; "
        "ms=(time.perf_counter()-t0)*1000.0; print(f'{ms:.2f}'); assert ms < 250.0"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.deep
def test_deep_cli_obstruction_flight_smoke_json(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["obstruction-flight", "--action", "flight", "--scale", "smoke", "--task-count", "2", "--json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and out["shards_reconciled"] == 2 and out["total_fuzz_crashes"] == 0


@pytest.mark.deep
def test_deep_z3_gate_and_mutant_kill_determinism() -> None:
    z1 = Z3ObstructionAlchemySaboteurGate().run_all_traps()
    m1 = run_obstruction_mutant_kill_audit()
    assert z1["ok"] is True and int(z1["obstruction_z3_traps_caught"]) >= 10
    assert m1["ok"] is True and float(m1["obstruction_mutant_kill_ratio"]) == 1.0


@pytest.mark.deep
def test_deep_server_health_after_in_memory_flight() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=mem, governor=Tier2L4BudgetGovernor(store=mem))
    fl = runner.run_obstruction_holonomy_sharded_l4_flight(
        run_id="OB-HEALTH-LIVE",
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        persist_gcs=True,
        is_self_check=True,
    )
    assert fl["ok"] is True
    client = TestClient(create_dream_app(store=mem))
    hd = client.get("/health").json()
    assert hd["version"] == "24.0.0"
    assert hd["latest_obstruction_holonomy_l4_receipt"]["run_id"] == "OB-HEALTH-LIVE"
    assert int(hd["latest_obstruction_holonomy_l4_generation"]) >= 1


@pytest.mark.deep
def test_deep_uncached_oci_iroh_blake3_obstruction_capsules_roundtrip() -> None:
    rep = bundle_and_verify_obstruction_cohomology_capsules()
    assert rep["ok"] is True
    assert rep["oci_iroh_blake3_obstruction_capsules_verified"] is True
    assert int(rep["capsules_verified_count"]) == 3

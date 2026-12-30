"""Tests for Project Dreamland v13.0 — Autonomous Cross-Lobe Functor Synthesis & Public Scientific Benchmarks."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import (
    HIPPOCAMPUS_CAPSULE_OBJECT,
    HIPPOCAMPUS_SVD_CORE_OBJECT,
    AtDreamSovereignEngine,
    AtomicOverlayStore,
)
from dreamland.bus_watch import PrerequisiteDAGGate
from dreamland.cognitive_microkernel import TaintLevel
from dreamland.cortical_512 import Cortical5LobeAtlas, project_items_into_lobe5_orthogonal
from dreamland.cross_lobe_synthesizer import (
    AGENDA_ORIGIN_ENDOGENOUS,
    CROSS_LOBE_COMBINATORS,
    AutonomousCrossLobeSynthesizer,
    extract_ast_operator_skeleton,
)
from dreamland.daemon import IncubationDaemon
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.public_benchmarks import (
    PublicScientificBenchmarkObservatory,
    list_public_benchmark_presets,
    load_public_benchmark_anonymized,
    refute_nist_normal_equation_ols_trap,
    verify_provenance_manifest,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
MASTER_KEY = "test-master-key-dreamland-v13-0000000000"
OWNER_PASSCODE = "dreamland-test-passcode-v13"


# ---------------------------------------------------------------------------
# Fast Tier (16 ultra-fast unit tests, < 0.8s total)
# ---------------------------------------------------------------------------


def test_version_130_and_ten_sorted_tools() -> None:
    assert VERSION == "19.2.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    assert len(CROSS_LOBE_COMBINATORS) >= 3


def test_ast_operator_skeleton_alpha_renaming_invariance() -> None:
    s1 = extract_ast_operator_skeleton("a * a + b * b == c * c")
    s2 = extract_ast_operator_skeleton("x * x + y * y == z * z")
    s3 = extract_ast_operator_skeleton("a * a + b * b * b == c")
    assert s1.skeleton_hash == s2.skeleton_hash
    assert s1.skeleton_expr == s2.skeleton_expr
    assert s1.arity == 3
    assert s1.skeleton_hash != s3.skeleton_hash


def test_ast_operator_skeleton_rejects_empty() -> None:
    with pytest.raises(ValueError):
        extract_ast_operator_skeleton("   ")


def test_5x5_cross_lobe_affinity_and_deficit_tensor_symmetry() -> None:
    rng = np.random.default_rng(20261300)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)), mode="reduced")
    p_perp = np.eye(512) - u_core @ u_core.T
    b_r = rng.standard_normal((512, 48))
    a_r = rng.standard_normal((48, 512)) @ p_perp
    atlas = Cortical5LobeAtlas().compute_atlas(
        u_core_512=u_core,
        b_r_512=b_r,
        a_r_512=a_r,
        items=[
            {"item_id": "T1", "summary": "simplex binomial"},
            {"item_id": "T2", "summary": "so3 cayley"},
            {"item_id": "T3", "summary": "kepler orbit"},
            {"item_id": "T4", "summary": "silicon pomdp"},
            {"item_id": "T5", "summary": "cross_lobe_isomorphism bridge"},
        ],
    )
    aff = atlas["cross_lobe_affinity_5x5"]
    defn = atlas["bridge_deficit_5x5"]
    assert len(aff) == 5 and all(len(r) == 5 for r in aff)
    assert len(defn) == 5 and all(len(r) == 5 for r in defn)
    for i in range(5):
        assert aff[i][i] == 1.0
        assert defn[i][i] == 0.0
        for j in range(5):
            assert aff[i][j] == aff[j][i]
            assert defn[i][j] == defn[j][i]
    assert len(atlas["top_underbridged_pairs"]) == 10


def test_lobe5_orthogonal_projection_grows_erank_zero_drift() -> None:
    rng = np.random.default_rng(13)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)), mode="reduced")
    p_perp = np.eye(512) - u_core @ u_core.T
    b_r = rng.standard_normal((512, 36))
    a_r = rng.standard_normal((36, 512)) @ p_perp
    builder = Cortical5LobeAtlas()
    at0 = builder.compute_atlas(u_core_512=u_core, b_r_512=b_r, a_r_512=a_r)
    b2, a2, ptel = project_items_into_lobe5_orthogonal(
        u_core_512=u_core,
        b_r_512=b_r,
        a_r_512=a_r,
        novel_lobe5_blobs=["xl_102", "xl_103", "xl_104", "xl_m78", "xl_m79"],
    )
    at1 = builder.compute_atlas(u_core_512=u_core, b_r_512=b2, a_r_512=a2)
    assert ptel["orthogonal_verified"] is True
    assert ptel["core_drift_fro"] < 1e-11
    assert ptel["lobes_1_to_4_drift_fro"] < 1e-11
    assert at1["lobes"][4]["erank_modes"] > at0["lobes"][4]["erank_modes"]


def test_cross_lobe_synthesizer_extracts_skeletons_and_5x5_fallback() -> None:
    synth = AutonomousCrossLobeSynthesizer(seed=17)
    theorems = [
        {"theorem_id": "T1", "operator": "simplex", "concept_level_expr": "a*a + b*b == c*c"},
        {"theorem_id": "T2", "operator": "so3", "concept_level_expr": "x*x + y*y == z*z"},
        {"theorem_id": "T3", "operator": "kepler", "concept_level_expr": "p*q == r*s"},
    ]
    skels = synth.extract_source_skeletons(theorems, max_skeletons=5)
    assert len(skels) == 2  # T1 and T2 collapse modulo leaf renaming
    tensor = synth.analyze_5x5_tensor(theorems=theorems)
    assert len(tensor["affinity_5x5"]) == 5


def test_provenance_manifest_sha256_integrity() -> None:
    prov = verify_provenance_manifest()
    assert prov["ok"] is True
    assert prov["file_count"] >= 9
    assert prov["mismatches"] == []


def test_public_benchmark_presets_anonymized_taint3() -> None:
    presets = list_public_benchmark_presets()
    for required in ("public:nist_wampler", "public:euroc_se3_pose", "public:thin_lens_rational"):
        assert required in presets
    loaded = load_public_benchmark_anonymized("public:thin_lens_rational")
    assert loaded["taint_level"] == int(TaintLevel.UNTRUSTED_WEB)
    assert loaded["taint_namespace"] == "sensory.raw.public.thin_lens_rational"
    assert sorted(loaded["columns"].keys()) == ["col_0", "col_1", "col_2"]


def test_public_benchmark_rejects_unknown_preset() -> None:
    with pytest.raises(KeyError):
        load_public_benchmark_anonymized("public:does_not_exist")


def test_nist_normal_equation_ols_conditioning_trap_refuted() -> None:
    ref = refute_nist_normal_equation_ols_trap()
    assert ref["nist_ols_conditioning_trap_refuted"] is True
    assert ref["cond_xtx"] > 1e12
    assert ref["normal_eq_max_coeff_err"] > ref["svd_scaled_max_coeff_err"] * 1e3
    assert ref["status"] == "REFUTED_IN_VOL_II"


@pytest.mark.deep
def test_dream_open_collider_public_preset_thin_lens() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    res = svc.call_tool("dream_open_collider", {"dataset_id": "public:thin_lens_rational"})
    assert res["ok"] is True
    assert res["public_benchmark_preset"] == "public:thin_lens_rational"
    assert res["taint_namespace"] == "sensory.raw.public.thin_lens_rational"
    assert res["taint_in"] == 3
    assert res["abstained"] is False
    assert res["taint_out"] == 1
    assert res["selected_knee"] is not None


@pytest.mark.deep
def test_dream_open_collider_public_preset_nist_wampler() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    res = eng.run_open_collider(dataset_id="public:nist_wampler")
    assert res["ok"] is True
    assert res["public_benchmark_preset"] == "public:nist_wampler"
    assert len(res["provenance_sha256"]) == 64
    assert res["taint_namespace"] == "sensory.raw.public.nist_wampler"


def test_master_dream_mode_cross_lobe_synthesis() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    out = eng.dream(mode="CROSS_LOBE_SYNTHESIS", persist_overlay=True)
    assert out["ok"] is True
    assert out["agenda_origin"] == AGENDA_ORIGIN_ENDOGENOUS
    assert out["self_agenda_ratio"] == 1.0
    assert out["endogenous_cross_lobe_theorems_proved"] == 3
    assert out["naive_functor_mirages_refuted"] == 2
    assert out["persisted_overlay"] is True


def test_health_console_and_sse_expose_5x5_sar_and_public_benchmarks() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    hd = client.get("/health").json()
    assert hd["version"] == "19.2.0"
    assert hd["metaphysical_v130_ready"] is True
    assert hd["public_benchmark_preset_count"] >= 10
    assert "self_agenda_ratio" in hd

    pg = client.get("/console")
    assert pg.status_code == 200
    assert "5x5 Cross-Lobe Functor Affinity Matrix" in pg.text
    assert "Public Scientific Benchmark Audit" in pg.text

    ev = client.get("/console/events?once=true")
    assert ev.status_code == 200
    assert "event: cross_lobe_telemetry" in ev.text
    assert "event: public_benchmark_telemetry" in ev.text


def test_prerequisite_dag_gate_enforces_completed_parent() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    parent = bus.dispatch(
        action="PUBLISH",
        wo_id="WO-DRM-T07-PARENT",
        title="Parent v12",
        target_repo="project-dreamland",
        objective="Parent task",
        acceptance_criteria=["done"],
    )
    child_doc = {
        "wo_id": "WO-DRM-T08-CHILD",
        "payload": {"depends_on_wo_id": "WO-DRM-T07-PARENT"},
    }
    gate = PrerequisiteDAGGate()
    ok1, reason1, _ = gate.check_ready(child_doc, bus.service)
    assert ok1 is False and "DEPENDENCY_PENDING" in reason1

    bus.dispatch(
        action="COMPLETE",
        wo_id="WO-DRM-T07-PARENT",
        expected_generation=int(parent["generation"]),
        commit_sha="a" * 40,
        summary="done",
        verification_passed=True,
    )
    ok2, reason2, deps = gate.check_ready(child_doc, bus.service)
    assert ok2 is True and reason2 == "DAG_READY" and deps == ["WO-DRM-T07-PARENT"]


def test_provenance_manifest_detects_no_path_traversal() -> None:
    prov = verify_provenance_manifest()
    for fname in prov["files_by_name"]:
        assert "/" not in fname and ".." not in fname


# ---------------------------------------------------------------------------
# Deep Tier (7 end-to-end tests -> 35 + 7 == 42 deep total)
# ---------------------------------------------------------------------------


def _write_journal_prefix(dst_jdir: Path, count: int) -> Path:
    dst_jdir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs/dreamland/journals/chronicles_ledger.jsonl"
    lines = src.read_text(encoding="utf-8").splitlines()[:count]
    (dst_jdir / "chronicles_ledger.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dst_jdir


@pytest.mark.deep
def test_deep_autonomous_cross_lobe_synthesizer_conj_auto_102_104(tmp_path: Path) -> None:
    daemon = IncubationDaemon.boot_from_journals(_write_journal_prefix(tmp_path / "j520", 520), seed=42)
    out = AutonomousCrossLobeSynthesizer(seed=20261300).execute_synthesis(
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        existing_operator_ids=["MOP_77_DC_MACRO_097E89"],
    )
    assert out["ok"] is True
    assert out["agenda_origin"] == AGENDA_ORIGIN_ENDOGENOUS
    assert out["self_agenda_ratio"] == 1.0
    assert out["endogenous_cross_lobe_theorem_ids"] == ["CONJ-AUTO-102", "CONJ-AUTO-103", "CONJ-AUTO-104"]
    assert out["naive_functor_mirages_refuted"] >= 2
    assert out["so3_jacobi_bridge_status"] == "PROOF_CERTIFIED_UNIVERSAL"
    assert all(op.operator_id.startswith(("MOP_78", "MOP_79", "MOP_80")) for op in out["promoted_operators"])


@pytest.mark.deep
def test_deep_nist_strd_wampler_norris_hahn1_blind_discovery() -> None:
    from dreamland.public_benchmarks import _discover_public_preset

    for pid in ("public:nist_wampler", "public:nist_norris", "public:nist_hahn1"):
        loaded = load_public_benchmark_anonymized(pid)
        rec = _discover_public_preset(loaded, seed=20261300)
        assert rec["abstained"] is False, f"{pid} abstained: {rec}"
        assert rec["chi2_red_holdout"] <= 4.0


@pytest.mark.deep
def test_deep_euroc_se3_quaternion_and_baseline_invariance() -> None:
    from dreamland.public_benchmarks import _discover_public_preset

    pose = _discover_public_preset(load_public_benchmark_anonymized("public:euroc_se3_pose"), seed=20261303)
    base = _discover_public_preset(load_public_benchmark_anonymized("public:euroc_se3_baseline"), seed=20261304)
    assert pose["abstained"] is False
    assert pose["taint_out"] == 0  # Universal quaternion S^3 proof promoted to Taint=0
    assert pose["universal_backbone_proved"] is True
    assert base["abstained"] is False
    assert "4 * col_0**2" in base["equation_expr"]


@pytest.mark.deep
def test_deep_feynman_thin_lens_and_doppler_rational_laws() -> None:
    from dreamland.public_benchmarks import _discover_public_preset

    lens = _discover_public_preset(load_public_benchmark_anonymized("public:thin_lens_rational"), seed=20261305)
    dopp = _discover_public_preset(load_public_benchmark_anonymized("public:feynman_doppler"), seed=20261306)
    assert lens["abstained"] is False and "col_0*col_1" in lens["equation_expr"]
    assert dopp["abstained"] is False and "col_1*col_3" in dopp["equation_expr"]


@pytest.mark.deep
def test_deep_three_nonstationary_public_decoys_abstain() -> None:
    from dreamland.public_benchmarks import _discover_public_preset

    for idx, pid in enumerate(("public:decoy_arma", "public:decoy_garch", "public:decoy_random_walk")):
        rec = _discover_public_preset(load_public_benchmark_anonymized(pid), seed=20261350 + idx)
        assert rec["abstained"] is True, f"Decoy {pid} failed to abstain: {rec}"
        assert rec["taint_out"] == 3


@pytest.mark.deep
def test_deep_full_public_scientific_benchmark_observatory() -> None:
    obs = PublicScientificBenchmarkObservatory(seed=20261300).execute_observatory()
    assert obs["ok"] is True
    assert obs["provenance_verified"] is True
    assert obs["nist_ols_conditioning_trap_refuted"] is True
    assert obs["public_benchmark_laws_verified"] >= 4
    assert obs["nonstationary_decoys_abstained_count"] == 3
    assert obs["spurious_noise_laws_admitted"] == 0


@pytest.mark.deep
def test_deep_metaphysical_v130_epoch_isolated(tmp_path: Path) -> None:
    dst_docs = tmp_path / "dreamland"
    shutil.copytree(REPO_ROOT / "docs/dreamland", dst_docs)
    _write_journal_prefix(dst_docs / "journals", 520)
    from dreamland.autonomy import FreeRunningAutonomyHarness

    mem_store = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_metaphysical_v130_epoch(
        journals_dir=dst_docs / "journals",
        sidecars_dir=dst_docs / "sidecars",
        scorecard_path=dst_docs / "AUTONOMY_SCORECARD.md",
        capsule_path=dst_docs / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=dst_docs / "HIPPOCAMPUS_WAKE_BRIEF.md",
        store=mem_store,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 12.1,
            "full_suite_duration_s": 12.1,
            "speedup_factor": 4.46,
            "passed": 342,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=42,
        deep_tier_duration_s=28.0,
        cloud_run_deployed_v130=True,
        cloud_run_revision="dream-mcp-cortex-test-v130",
        gcs_sidecar_hot_reload_verified=True,
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    tel = res["metaphysical_v130_telemetry"]
    assert tel["endogenous_cross_lobe_theorems_proved"] == 3
    assert tel["public_benchmark_laws_verified"] >= 4
    assert tel["nist_ols_conditioning_trap_refuted"] is True
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["lobe_5_erank_after"] > tel["lobe_5_erank_before"]
    assert tel["inline_completion_bytes"] <= 24576
    assert tel["max_plan_id"] >= 68
    assert tel["max_mop_id"] >= 78
    assert mem_store.get_generation(HIPPOCAMPUS_CAPSULE_OBJECT) > 0
    assert mem_store.get_generation(HIPPOCAMPUS_SVD_CORE_OBJECT) > 0

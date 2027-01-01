"""Tests for Project Dreamland v15.1.0 (WO-DRM-012):
PCBWay RS-274X Gerber/Excellon compiler + galvanic creepage DRC,
watertight 2-manifold STL meshes + fabrication metrology proofs (CONJ-AUTO-111..112),
XREAL VID 0x3318 udev unboxing kit, closed-spark recall pruning (SPARK-88C86B37),
v9.0->v15.1.0 Notebook Omnibus, and extended .zip/.stl scrubber.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cli import main as cli_main
from dreamland.embodied_io import (
    audit_hw_docs_pii_and_firewall,
    audit_public_github_release_readiness,
)
from dreamland.fab_compiler_drc import (
    REQUIRED_2P0X1_TEST_POINTS,
    REQUIRED_GERBER_EXTENSIONS,
    SPONSOR_SILKSCREEN_TEXT,
    CopperSegment,
    FabricationMetrologyObservatory,
    Rs274xGerberExcellonCompiler,
    _build_carrier_layout,
    compile_hw02d_tetra_spider_stl,
    run_carrier_drc,
    verify_fab_artifacts_on_disk,
    verify_gerber_zip_archive,
    verify_stl_watertight_manifold,
)
from dreamland.hippocampus import (
    EpistemicHippocampusBridge,
    project_hippocampus_query_from_sidecars,
    prune_closed_sparks_from_overlay_memories,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.rational_matrix_proof import ExactRationalFieldVerifier

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_KEY = "unit-test-dream-master-key-v151-deterministic"
OWNER_PASSCODE = "unit-test-dream-passcode-v151"


@pytest.fixture(scope="module")
def _v151_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    return store, svc, client


def test_v151_version_ten_tools_and_gemini_budget() -> None:
    assert VERSION == "22.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300, f"GEMINI.md lines={len(gemini_lines)}"


def test_v151_gerber_zip_deterministic_layers_silkscreen_and_2p0x1_tps(tmp_path: Path) -> None:
    zip_a = tmp_path / "carrier_a.zip"
    zip_b = tmp_path / "carrier_b.zip"
    comp = Rs274xGerberExcellonCompiler()
    rep_a = comp.compile_to_zip(zip_a)
    rep_b = comp.compile_to_zip(zip_b)

    assert rep_a["ok"] is True
    assert rep_a["zip_sha256"] == rep_b["zip_sha256"]
    assert zip_a.read_bytes() == zip_b.read_bytes()

    with zipfile.ZipFile(zip_a, "r") as zf:
        names = set(zf.namelist())
        exts = {Path(n).suffix.upper() for n in names if n != "FAB_MANIFEST.json"}
        assert set(REQUIRED_GERBER_EXTENSIONS).issubset(exts)
        assert "FAB_MANIFEST.json" in names
        gto_name = next(n for n in names if n.upper().endswith(".GTO"))
        gto_text = zf.read(gto_name).decode("utf-8")
        assert SPONSOR_SILKSCREEN_TEXT in gto_text
        for tp in REQUIRED_2P0X1_TEST_POINTS:
            assert tp in gto_text

    checked_in = verify_gerber_zip_archive(
        REPO_ROOT / "hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip"
    )
    assert checked_in["ok"] is True
    assert checked_in["gerber_zip_drc_and_creepage_verified"] is True
    assert checked_in["zip_sha256"] == rep_a["zip_sha256"]


def test_v151_gerber_drc_positive_creepage_and_negative_short_rejection() -> None:
    pads, segs, holes = _build_carrier_layout()
    drc_ok = run_carrier_drc(pads, segs, holes)
    assert drc_ok["drc_passed"] is True
    assert drc_ok["min_galvanic_creepage_mm"] >= 2.50
    assert drc_ok["min_trace_clearance_mm"] >= 0.25
    assert drc_ok["cross_domain_shorts"] == 0
    assert drc_ok["net_shorts"] == 0

    # Inject a copper trace bridging across the isolation moat from LOGIC into MOTOR
    bad_segs = list(segs) + [
        CopperSegment(
            layer="GTL",
            net="SHORT_BRIDGE",
            domain="LOGIC",
            x0_mm=46.0,
            y0_mm=40.0,
            x1_mm=70.0,
            y1_mm=40.0,
            width_mm=0.40,
        )
    ]
    drc_bad = run_carrier_drc(pads, bad_segs, holes)
    assert drc_bad["drc_passed"] is False
    assert drc_bad["cross_domain_shorts"] > 0 or drc_bad["min_galvanic_creepage_mm"] < 2.50


def test_v151_hw03_pendulum_sled_stl_watertight_manifold() -> None:
    stl_path = REPO_ROOT / "hardware/stl/hw03_pendulum_sled.stl"
    assert stl_path.is_file()
    rep = verify_stl_watertight_manifold(stl_path)
    assert rep["ok"] is True
    assert rep["watertight_manifold"] is True
    assert rep["boundary_open_edges"] == 0
    assert rep["non_manifold_edges"] == 0
    assert rep["triangle_count"] >= 200
    assert rep["signed_volume_mm3"] > 1000.0
    assert rep["closed_surface_flux_norm_mm2"] < 1e-8
    assert rep["translation_volume_err_mm3"] < 1e-6


def test_v151_hw02d_tetra_spider_stl_watertight_and_80mm_geometry() -> None:
    stl_path = REPO_ROOT / "hardware/stl/hw02d_tetra_4plus1_mic_spider.stl"
    assert stl_path.is_file()
    rep = verify_stl_watertight_manifold(stl_path)
    assert rep["ok"] is True
    assert rep["watertight_manifold"] is True
    assert rep["boundary_open_edges"] == 0
    assert rep["non_manifold_edges"] == 0
    assert rep["signed_volume_mm3"] > 500.0
    assert rep["closed_surface_flux_norm_mm2"] < 1e-8

    # Re-compiling deterministically confirms L=80.0 mm regular tetrahedron + centroid r_0=(0,0,0)
    _stl_txt, compiled = compile_hw02d_tetra_spider_stl()
    assert compiled["regular_tetrahedron_verified"] is True
    assert compiled["tetra_edge_length_mm"] == pytest.approx(80.0, abs=1e-6)
    assert compiled["centroid_r0_mm"] == [0.0, 0.0, 0.0]


def test_v151_stl_negative_open_hole_mesh_rejected(tmp_path: Path) -> None:
    stl_src = (REPO_ROOT / "hardware/stl/hw02d_tetra_4plus1_mic_spider.stl").read_text(encoding="utf-8")
    # Remove the first facet..endfacet block to puncture a triangular hole in the mesh
    start = stl_src.index("  facet normal")
    end = stl_src.index("  endfacet\n", start) + len("  endfacet\n")
    broken_stl = tmp_path / "broken_spider.stl"
    broken_stl.write_text(stl_src[:start] + stl_src[end:], encoding="utf-8")

    rep = verify_stl_watertight_manifold(broken_stl)
    assert rep["watertight_manifold"] is False
    assert rep["boundary_open_edges"] == 3


def test_v151_xreal_udev_rules_and_non_destructive_unbox_script() -> None:
    rules_path = REPO_ROOT / "hardware/udev/51-xreal-dreamland.rules"
    script_path = REPO_ROOT / "scripts/unbox_xreal_dock.sh"
    assert rules_path.is_file()
    assert script_path.is_file()
    rules_txt = rules_path.read_text(encoding="utf-8")
    assert 'ATTRS{idVendor}=="3318"' in rules_txt
    assert 'TAG+="uaccess"' in rules_txt

    syn = subprocess.run(["bash", "-n", str(script_path)], capture_output=True, text=True, check=False)
    assert syn.returncode == 0, syn.stderr

    chk = subprocess.run(
        ["bash", str(script_path), "--check"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert chk.returncode == 0, chk.stderr
    assert "QUARANTINED_EMPIRICAL" in chk.stdout


def test_v151_closed_spark_88c86b37_pruned_from_overlay_capsule_and_recall() -> None:
    ov = {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "sparks": [
            {"spark_id": "SPARK-33D9C99C", "title": "Sunday 0-USD HW Gate", "status": "INCUBATING"},
            {"spark_id": "SPARK-A9DCFC70", "title": "XREAL USB PEQ", "status": "INCUBATING"},
            {"spark_id": "SPARK-69284AA7", "title": "Cross-Organ Stereo Thermal PEQ", "status": "INCUBATING"},
            {"spark_id": "SPARK-88C86B37", "title": "Untitled Sovereign Spark", "status": "CLOSED"},
        ],
        "overlay_memories": [
            {
                "item_id": "SPARK-33D9C99C",
                "kind": "SPARK",
                "expression": "Sunday 0-USD HW Gate",
                "summary": "Keep OPEN",
                "taste_score": 0.65,
                "modalities": ["epistemic_residual"],
                "sha12": "33d9c99c152f",
            },
            {
                "item_id": "SPARK-88C86B37",
                "kind": "SPARK",
                "expression": "Untitled Sovereign Spark",
                "summary": "",
                "taste_score": 0.45,
                "modalities": ["epistemic_residual"],
                "sha12": "88c86b370000",
            },
        ],
    }
    active_mems, open_ids, closed_ids = prune_closed_sparks_from_overlay_memories(ov)
    assert "SPARK-88C86B37" in closed_ids
    assert "SPARK-88C86B37" not in open_ids
    assert {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}.issubset(set(open_ids))
    assert all(m["item_id"] != "SPARK-88C86B37" for m in active_mems)

    cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    svd = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_svd_core.json").read_text(encoding="utf-8"))
    rec = project_hippocampus_query_from_sidecars(
        "SPARK-88C86B37 Untitled Sovereign Spark",
        svd_core_doc=svd,
        capsule_doc=cap,
        live_overlay_doc=ov,
        top_k=5,
    )
    recalled_ids = {str(a.get("theorem_id") or a.get("item_id") or "") for a in (rec.get("analogies") or [])}
    assert "SPARK-88C86B37" not in recalled_ids


def test_v151_mcp_fab_drc_mode_health_console_and_hermetic_tmp_cwd(
    _v151_shared_runtime,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store, svc, client = _v151_shared_runtime

    # Test from isolated /tmp cwd (mirroring Cloud Run container execution)
    monkeypatch.chdir(tmp_path)
    r_fab = svc.call_tool("dream", {"mode": "FAB_DRC"})
    assert r_fab["ok"] is True
    assert r_fab["gerber_zip_drc_and_creepage_verified"] is True
    assert r_fab["stl_meshes_watertight_manifold_verified"] is True
    assert r_fab["xreal_udev_rules_verified"] is True

    r_dock = svc.call_tool("dream", {"mode": "TRANSDUCER_DOCK", "action": "AUDIT_FAB_PACKAGE"})
    assert r_dock["ok"] is True
    assert r_dock["gerber_zip_drc_and_creepage_verified"] is True

    hd = client.get("/health").json()
    assert hd["version"] == "22.0.0"
    assert hd["fab_v151_ready"] is True
    assert hd["gerber_zip_drc_and_creepage_verified"] is True
    assert hd["stl_meshes_watertight_manifold_verified"] is True
    assert hd["xreal_udev_rules_verified"] is True
    assert hd["closed_spark_88c86b37_pruned_from_recall"] is True

    console_html = client.get("/console").text
    assert "fab-v151-card" in console_html
    assert "fab_v151_telemetry" in console_html

    sse_text = client.get("/console/events?once=true").text
    assert "event: fab_v151_telemetry" in sse_text


def test_v151_cli_fab_drc_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["fab-drc", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["gerber_zip_drc_and_creepage_verified"] is True
    assert payload["stl_meshes_watertight_manifold_verified"] is True


def test_v151_scrubber_scans_gerber_zip_inner_gto_and_stl_positive_and_negative(tmp_path: Path) -> None:
    hw_clean = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert hw_clean["ok"] is True, hw_clean["violations"][:3]
    assert any("dreamland_drp_hil_carrier_revA_gerbers.zip" in f for f in hw_clean["files_scanned"])
    assert any("hw03_pendulum_sled.stl" in f for f in hw_clean["files_scanned"])

    # Negative check: inject a fake personal email inside a .GTO member inside a .zip
    bad_repo = tmp_path / "bad_fab_repo"
    (bad_repo / "hardware/gerbers").mkdir(parents=True)
    (bad_repo / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    (bad_repo / "README.md").write_text("# Project Dreamland\n", encoding="utf-8")
    bad_zip = bad_repo / "hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip"
    fake_email = "alice.personal" + chr(64) + "gmail" + ".com"
    with zipfile.ZipFile(bad_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("carrier.GTO", f"G04 contact {fake_email} *\nM02*\n")

    bad_pub = audit_public_github_release_readiness(bad_repo)
    assert bad_pub["ok"] is False
    assert any("carrier.GTO" in v["file"] and v["category"] == "PERSONAL_EMAIL" for v in bad_pub["violations"])


def test_v151_verify_fab_artifacts_on_disk_end_to_end() -> None:
    rep = verify_fab_artifacts_on_disk(REPO_ROOT)
    assert rep["ok"] is True
    assert rep["gerber_zip_drc_and_creepage_verified"] is True
    assert rep["stl_meshes_watertight_manifold_verified"] is True
    assert rep["xreal_udev_rules_verified"] is True
    assert rep["xreal_unbox_script_verified"] is True


@pytest.mark.deep
def test_deep_v151_fabrication_metrology_observatory_blind_proofs_and_noise_abstention() -> None:
    lib = ConceptLibrary()
    gov = FosterStineAlphaGovernor(initial_wealth=0.10, max_wealth=0.25)
    ledger = BiTemporalChronosLedger()
    out = FabricationMetrologyObservatory(seed=20261510).run_observatory(
        library=lib,
        governor=gov,
        ledger=ledger,
        theorems=[],
        existing_operator_ids=["MOP_84_PREV"],
        epoch=1,
        generation=30,
    )
    assert out["ok"] is True
    assert out["ENR"] == 1.0
    assert out["fab_metrology_theorems_proved"] == 2
    assert out["mirages_refuted_count"] >= 2
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["min_taste_score"] >= 0.62
    op_ids = [op.operator_id for op in out["promoted_operators"]]
    assert op_ids[0].startswith("MOP_85_")
    assert op_ids[1].startswith("MOP_86_")


@pytest.mark.deep
def test_deep_v151_z3_rational_polyhedral_divergence_and_kelvin_4wire_identities() -> None:
    lib = ConceptLibrary()
    gov = FosterStineAlphaGovernor(initial_wealth=0.10, max_wealth=0.25)
    out = FabricationMetrologyObservatory(seed=20261511).run_observatory(
        library=lib,
        governor=gov,
        theorems=[],
        existing_operator_ids=["MOP_84_PREV"],
    )
    verifier = ExactRationalFieldVerifier(library=lib)
    for _tid, cert in out["proof_certificates"].items():
        assert cert["status"] == "PROOF_CERTIFIED_UNIVERSAL"
        assert len(cert["certificate_sha256"]) == 64
    # Verify exact Z3/Q(x) check on both registered fabrication identities
    c1 = verifier.prove_rational_identity(
        theorem_id="TEST-FAB-111",
        lhs_expr="FAB_closed_flux_ratio_num(dx, dy, dz, tx, ty, tz) / (dx + dy + dz)",
        rhs_expr="FAB_box_vol6(dx, dy, dz)",
        extra_pole_guards=["dx + dy + dz != 0"],
        use_z3_cross_check=True,
    )
    assert c1.status == "PROOF_CERTIFIED_UNIVERSAL"
    c2 = verifier.prove_rational_identity(
        theorem_id="TEST-FAB-112",
        lhs_expr="FAB_kelvin_r_est_num(i_load, r_shunt, r_lead_n, v_gnd, r_in) / (i_load * r_in)",
        rhs_expr="r_shunt",
        extra_pole_guards=["i_load != 0", "r_in != 0"],
        use_z3_cross_check=True,
    )
    assert c2.status == "PROOF_CERTIFIED_UNIVERSAL"


@pytest.mark.deep
def test_deep_v151_notebook_v9_to_v151_omnibus_renderer_and_scrub(tmp_path: Path) -> None:
    from dreamland.autonomy import render_notebook_v9_to_v151_omnibus_markdown

    out_md = tmp_path / "NOTEBOOK_V9_TO_V151_OMNIBUS.md"
    rep = render_notebook_v9_to_v151_omnibus_markdown(
        REPO_ROOT / "docs/dreamland/journals",
        REPO_ROOT,
        output_path=out_md,
    )
    assert rep["ok"] is True
    assert rep["first_entry_id"] == "JRN-0459"
    assert rep["entries_included"] >= 100
    txt = out_md.read_text(encoding="utf-8")
    assert "JRN-0459" in txt
    assert "dreamland_drp_hil_carrier_revA_gerbers.zip" in txt
    assert "hw03_pendulum_sled.stl" in txt
    assert "hw02d_tetra_4plus1_mic_spider.stl" in txt
    assert "SPARK-88C86B37" in txt
    assert "SPARK-33D9C99C" in txt


@pytest.mark.deep
def test_deep_v151_fab_epoch_isolated_14_predicates_and_closed_spark_prune(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)

    ov_seed = {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "base_entry_offset": 561,
        "merkle_head_sha256": "0" * 64,
        "chronicle_entries": [],
        "sparks": [
            {"spark_id": "SPARK-33D9C99C", "title": "Sunday 0-USD HW Gate", "status": "INCUBATING", "sha12": "33d9c99c152f"},
            {"spark_id": "SPARK-A9DCFC70", "title": "XREAL USB PEQ", "status": "INCUBATING", "sha12": "a9dcfc70709d"},
            {"spark_id": "SPARK-69284AA7", "title": "Cross-Organ Stereo PEQ", "status": "INCUBATING", "sha12": "69284aa7f75e"},
            {"spark_id": "SPARK-88C86B37", "title": "Untitled Sovereign Spark", "status": "CLOSED", "sha12": "88c86b370000"},
        ],
        "overlay_memories": [
            {
                "item_id": "SPARK-88C86B37",
                "kind": "SPARK",
                "expression": "Untitled Sovereign Spark",
                "summary": "",
                "taste_score": 0.45,
                "taste_axes": None,
                "modalities": ["epistemic_residual"],
                "sha12": "88c86b370000",
            }
        ],
        "horizon_plans": [],
        "drained_entry_shas": [],
    }
    from dreamland.autonomy import FreeRunningAutonomyHarness

    res = FreeRunningAutonomyHarness.run_fab_v151_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "WAKE_INTUITION_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        omnibus_path=tmp_path / "NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        live_overlay_doc=ov_seed,
        repo_root=REPO_ROOT,
        cloud_run_revision="dream-mcp-cortex-v151-test",
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    tel = res["fab_v151_telemetry"]
    assert tel["gerber_zip_drc_and_creepage_verified"] is True
    assert tel["stl_meshes_watertight_manifold_verified"] is True
    assert tel["fab_metrology_theorems_proved"] >= 2
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["closed_spark_88c86b37_pruned_from_recall"] is True
    assert tel["sunday_hw_spark_preserved_open"] is True
    assert tel["inline_completion_bytes"] <= 24576
    assert tel["total_theorems_indexed"] >= 112
    assert tel["max_mop_id"] >= 86
    assert tel["max_plan_id"] >= 72
    assert all(m["item_id"] != "SPARK-88C86B37" for m in (res["live_overlay_doc"].get("overlay_memories") or []))
    assert "SPARK-88C86B37" not in (res["wake_capsule"].get("active_open_spark_ids") or [])

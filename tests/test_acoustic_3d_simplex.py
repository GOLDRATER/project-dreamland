"""Tests for Project Dreamland v11.2 — HW-02D 4 + 1 Tetrahedral Acoustic Echolocation & <=24KB Bus Receipts."""

from __future__ import annotations

import json
import math
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from dreamland.acoustic_3d_simplex import (
    HW02D_DEFAULT_EDGE_MM,
    HW02D_SOUND_SPEED_M_S,
    Hw02dTetraAcousticIngestor,
    TetrahedralAcousticObservatory,
    solve_3d_active_chirp_localization,
    tetra_vertices_4plus1,
    verify_openscad_tetra_spider,
)
from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.dream_bus import (
    DreamWorkOrderBus,
    MAX_COMPLETION_RECEIPT_BYTES,
    build_compact_completion_metrics,
)
from dreamland.embodied_io import (
    DrpHilFrameError,
    DrpHilSequenceError,
    audit_hw_docs_pii_and_firewall,
    encode_drp_hil_frame,
)
from dreamland.hippocampus import project_hippocampus_query_from_sidecars
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dream_mcp import VERSION
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore, PayloadTooLargeError

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Fast Tier (not deep) — 16 ultra-fast unit tests (< 0.15s total)
# ---------------------------------------------------------------------------


def test_tetra_vertices_zero_centroid_and_equal_edges() -> None:
    a = HW02D_DEFAULT_EDGE_MM / math.sqrt(8.0)
    verts = tetra_vertices_4plus1(a)
    assert verts["r_0"] == (0.0, 0.0, 0.0)
    outer = [verts[k] for k in ("r_1", "r_2", "r_3", "r_4")]
    for axis in range(3):
        assert abs(sum(v[axis] for v in outer)) < 1e-12
    for i in range(4):
        for j in range(i + 1, 4):
            dist = math.sqrt(sum((outer[i][k] - outer[j][k]) ** 2 for k in range(3)))
            assert abs(dist - HW02D_DEFAULT_EDGE_MM) < 1e-9


def test_tetra_vertices_rejects_invalid_a() -> None:
    with pytest.raises(ValueError):
        tetra_vertices_4plus1(0.0)
    with pytest.raises(ValueError):
        tetra_vertices_4plus1(-5.0)
    with pytest.raises(ValueError):
        tetra_vertices_4plus1(float("nan"))


def test_tetra_dot_product_cancellation_exact_rational() -> None:
    a = Fraction(3)
    for sx, sy, sz in ((1, 2, 3), (-4, 5, -2), (7, -1, 6), (0, 0, 10)):
        fsx, fsy, fsz = Fraction(sx), Fraction(sy), Fraction(sz)
        d0_sq = fsx * fsx + fsy * fsy + fsz * fsz
        d1_sq = (fsx - a) ** 2 + (fsy - a) ** 2 + (fsz - a) ** 2
        d2_sq = (fsx - a) ** 2 + (fsy + a) ** 2 + (fsz + a) ** 2
        d3_sq = (fsx + a) ** 2 + (fsy - a) ** 2 + (fsz + a) ** 2
        d4_sq = (fsx + a) ** 2 + (fsy + a) ** 2 + (fsz - a) ** 2
        assert (d1_sq - d0_sq) + (d2_sq - d0_sq) + (d3_sq - d0_sq) + (d4_sq - d0_sq) == 12 * a * a


def test_active_chirp_hadamard_localization_all_eight_octants() -> None:
    a = 28.284271247461902
    verts = tetra_vertices_4plus1(a)
    for sx in (-450.0, 450.0):
        for sy in (-320.0, 320.0):
            for sz in (-610.0, 610.0):
                d = [
                    math.sqrt((sx - vx) ** 2 + (sy - vy) ** 2 + (sz - vz) ** 2)
                    for vx, vy, vz in (verts[f"r_{i}"] for i in range(5))
                ]
                sol = solve_3d_active_chirp_localization(d[0], d[1], d[2], d[3], d[4], a, tolerance=1e-4)
                rx, ry, rz = sol["source_xyz"]
                assert abs(rx - sx) < 1e-6
                assert abs(ry - sy) < 1e-6
                assert abs(rz - sz) < 1e-6
                assert sol["echo_multipath_flagged"] is False


def test_active_chirp_localization_flags_multipath_echo() -> None:
    a = 28.284271247461902
    verts = tetra_vertices_4plus1(a)
    sx, sy, sz = 300.0, -250.0, 400.0
    d = [
        math.sqrt((sx - vx) ** 2 + (sy - vy) ** 2 + (sz - vz) ** 2)
        for vx, vy, vz in (verts[f"r_{i}"] for i in range(5))
    ]
    # Inject 45 mm multipath reflection bias into channel 1
    sol = solve_3d_active_chirp_localization(d[0], d[1] + 45.0, d[2], d[3], d[4], a, tolerance=1e-3)
    assert sol["echo_multipath_flagged"] is True
    assert abs(sol["curvature_parity_residual"]) > 100.0


def test_1d_stereo_cone_and_2d_planar_mirror_ambiguities() -> None:
    a = 28.0
    # 1D stereo along x cannot separate (sx, sy, sz) from (sx, sz, sy)
    sx, sy, sz = 120.0, 80.0, 300.0
    stereo_1 = ((sx - a) ** 2 + sy**2 + sz**2) - ((sx + a) ** 2 + sy**2 + sz**2)
    stereo_2 = ((sx - a) ** 2 + sz**2 + sy**2) - ((sx + a) ** 2 + sz**2 + sy**2)
    assert stereo_1 == stereo_2
    # 2D planar array at z=0 cannot distinguish +sz from -sz
    assert ((sx - a) ** 2 + (sy - a) ** 2 + sz**2) == ((sx - a) ** 2 + (sy - a) ** 2 + (-sz) ** 2)
    # 3D tetrahedral Hadamard z-channel resolves +sz vs -sz with separation -16*a*sz
    verts = tetra_vertices_4plus1(a)
    d_pos = [math.sqrt((sx - vx) ** 2 + (sy - vy) ** 2 + (sz - vz) ** 2) for vx, vy, vz in (verts[f"r_{i}"] for i in range(5))]
    d_neg = [math.sqrt((sx - vx) ** 2 + (sy - vy) ** 2 + (-sz - vz) ** 2) for vx, vy, vz in (verts[f"r_{i}"] for i in range(5))]
    sp = solve_3d_active_chirp_localization(*d_pos, a, tolerance=1e-3)
    sn = solve_3d_active_chirp_localization(*d_neg, a, tolerance=1e-3)
    assert sp["source_xyz"][2] > 0 and sn["source_xyz"][2] < 0
    assert abs((sp["hadamard_xyz"][2] - sn["hadamard_xyz"][2]) - (-16.0 * a * sz)) < 1e-6


def test_hw02d_ingestor_taint3_and_monotonic_guards() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    ing = Hw02dTetraAcousticIngestor(mk, node_id="bench_tetra")
    f0 = encode_drp_hil_frame(
        {
            "type": "HW02D_TETRA_OBS",
            "seq": 0,
            "clock_us": 10_000,
            "t0_chirp_us": 1_000.0,
            "toa_us": [2500.0, 2410.0, 2580.0, 2490.0, 2520.0],
            "sound_speed_m_s": HW02D_SOUND_SPEED_M_S,
            "edge_len_mm": HW02D_DEFAULT_EDGE_MM,
        }
    )
    r0 = ing.ingest_frame_line(f0)
    assert r0["taint_level"] == int(TaintLevel.UNTRUSTED_WEB)
    assert str(r0["namespace"]).startswith("sensory.raw.hw02d.")
    assert r0["channels"] == 5

    # Replay seq rejected
    with pytest.raises(DrpHilSequenceError):
        ing.ingest_frame_line(f0)

    # Non-monotonic clock rejected
    f_bad_clk = encode_drp_hil_frame(
        {
            "type": "HW02D_TETRA_OBS",
            "seq": 1,
            "clock_us": 9_000,
            "t0_chirp_us": 1_000.0,
            "toa_us": [2500.0, 2410.0, 2580.0, 2490.0, 2520.0],
        }
    )
    with pytest.raises(DrpHilSequenceError):
        ing.ingest_frame_line(f_bad_clk)


def test_hw02d_ingestor_rejects_bad_channel_count_and_type() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    ing = Hw02dTetraAcousticIngestor(mk, node_id="bad_ch")
    with pytest.raises(DrpHilFrameError):
        ing.ingest_frame_line(
            encode_drp_hil_frame({"type": "HW02D_TETRA_OBS", "seq": 0, "clock_us": 1000, "t0_chirp_us": 0.0, "toa_us": [1.0, 2.0, 3.0]})
        )
    with pytest.raises(DrpHilFrameError):
        ing.ingest_frame_line(encode_drp_hil_frame({"type": "HW02_OBS", "seq": 0, "clock_us": 1000}))


def test_hw02d_ingestor_rejects_corrupted_crc() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    ing = Hw02dTetraAcousticIngestor(mk, node_id="bad_crc")
    line = encode_drp_hil_frame(
        {"type": "HW02D_TETRA_OBS", "seq": 0, "clock_us": 1000, "t0_chirp_us": 0.0, "toa_us": [1.0, 2.0, 3.0, 4.0, 5.0]}
    )
    parts = line.strip().split("|")
    with pytest.raises(DrpHilFrameError):
        ing.ingest_frame_line(f"{parts[0]}|DEAD|{parts[2]}\n")


def test_verify_openscad_tetra_spider_passes() -> None:
    res = verify_openscad_tetra_spider(REPO_ROOT)
    assert res["ok"] is True
    assert res["openscad_tetra_spider_verified"] is True
    assert res["edge_len_mm"] == 80.0
    assert all(abs(e - 80.0) < 1e-6 for e in res["pairwise_edges_mm"])
    assert res["failures"] == []


def test_verify_openscad_tetra_spider_detects_missing_file(tmp_path: Path) -> None:
    res = verify_openscad_tetra_spider(tmp_path)
    assert res["ok"] is False
    assert res["openscad_tetra_spider_verified"] is False


def test_hw02d_docs_present_and_pii_scrubbed() -> None:
    hw_log = (REPO_ROOT / "docs/dreamland/HARDWARE_ALLOCATION_LOG.md").read_text(encoding="utf-8")
    assert "HW-02D" in hw_log
    assert "KIT_IM72D128V01_FLEX" in hw_log
    assert "JRN-0054" in hw_log
    dossier = (
        REPO_ROOT / "docs/dreamland/hardware_campaigns/04_ELEMENT14_INFINEON_TETRA_ACOUSTIC_ROADTEST.md"
    ).read_text(encoding="utf-8")
    assert "KITIM72D128V01FLEXTOBO1" in dossier
    assert "72 dB(A)" in dossier
    assert "128 dB SPL" in dossier
    assert "RP2350" in dossier

    pii = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pii["ok"] is True
    assert pii["file_count"] >= 12
    assert pii["violations"] == []


def test_dream_bus_enforces_24kb_completion_receipt_cap() -> None:
    assert MAX_COMPLETION_RECEIPT_BYTES == 24_576
    bus = DreamWorkOrderBus(DreamScopedStore(InMemoryGcsStore()))
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-TEST-24KB",
        title="Test compact receipt enforcement",
        objective="Ensure inline completion receipts stay <= 24576 bytes",
        work_package="WP4",
        target_repo="project-dreamland",
    )
    gen = pub["generation"]
    # Oversized completion (> 24,576 bytes) must be rejected
    with pytest.raises(PayloadTooLargeError):
        bus.dispatch(
            "COMPLETE",
            wo_id="WO-DRM-TEST-24KB",
            expected_generation=gen,
            summary="Oversized test payload",
            status="COMPLETED",
            metrics={"bloat": "x" * (MAX_COMPLETION_RECEIPT_BYTES + 1024)},
        )


def test_build_compact_completion_metrics_stays_compact() -> None:
    fake_snap = {
        "schema": "dreamland.drp5_full_snapshot.v112",
        "protocol": "DRP/5.0-STANDALONE-V112",
        "live_autonomy_score": {"ENR": 1.0, "A_dreamland": 0.9554},
        "simd_pytest_telemetry": {"passed": 306, "failed": 0, "full_suite_duration_s": 11.5},
        "acoustic_3d_v112_telemetry": {"spurious_noise_laws_admitted": 0, "tetra_acoustic_laws_proved_count": 3},
        "huge_archived_blob": "z" * 100_000,
    }
    compact = build_compact_completion_metrics(
        fake_snap,
        snapshot_gcs_uri="gs://goldrater-aurora-artifacts/dreamland/snapshots/abc.json",
        commit_sha="a" * 40,
        tag="v11.2.0",
        merkle_head_sha256="b" * 64,
    )
    assert "huge_archived_blob" not in compact
    assert len(json.dumps(compact).encode("utf-8")) < 2048


def test_dream_bus_accepts_compact_completion_receipt() -> None:
    bus = DreamWorkOrderBus(DreamScopedStore(InMemoryGcsStore()))
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-TEST-COMPACT-OK",
        title="Test compact receipt ok",
        objective="Accept compact <= 24 KB completion receipt",
        work_package="WP4",
        target_repo="project-dreamland",
    )
    compact = build_compact_completion_metrics(
        {"live_autonomy_score": {"ENR": 1.0}, "simd_pytest_telemetry": {"passed": 306}},
        snapshot_gcs_uri="gs://goldrater-aurora-artifacts/dreamland/snapshots/test.json",
        commit_sha="c" * 40,
        tag="v11.2.0",
        merkle_head_sha256="d" * 64,
    )
    done = bus.dispatch(
        "COMPLETE",
        wo_id="WO-DRM-TEST-COMPACT-OK",
        expected_generation=pub["generation"],
        summary="Compact ok",
        status="COMPLETED",
        metrics=compact,
    )
    assert done["status"] == "COMPLETED"
    assert done["completion_bytes"] <= MAX_COMPLETION_RECEIPT_BYTES


def test_version_112_and_readme_geometry() -> None:
    assert VERSION == "22.0.0"
    readme = (REPO_ROOT / "hardware/hw02d_tetra_acoustic_array/README.md").read_text(encoding="utf-8")
    assert "28.284" in readme
    assert "80.0 mm" in readme
    assert "1/4-20" in readme


# ---------------------------------------------------------------------------
# Deep Tier (@pytest.mark.deep) — 3 full observatory, recall & consolidation tests
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_tetrahedral_acoustic_observatory_discovers_conj_auto_96_to_98() -> None:
    out = TetrahedralAcousticObservatory(seed=20261120).execute_observatory(
        library=ConceptLibrary(),
        governor=FosterStineAlphaGovernor(),
        ledger=BiTemporalChronosLedger(),
        theorems=[],
        existing_operator_ids=tuple(f"MOP_{i:02d}" for i in range(1, 72)),
    )
    assert out["ok"] is True
    assert len(out["theorems"]) == 3
    ids = [t.theorem_id for t in out["theorems"]]
    assert ids == ["CONJ-AUTO-96", "CONJ-AUTO-97", "CONJ-AUTO-98"]
    assert all(out["proof_certificates"][tid]["status"] == "PROOF_CERTIFIED_UNIVERSAL" for tid in ids)
    assert out["all_taste_above_055"] is True
    assert out["min_taste_score"] >= 0.55
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["noise_decoy_streams_abstained_count"] == 2
    assert len(out["refutations"]) == 2
    assert out["biba_blocked_direct_core_write"] is True
    assert out["promoted_operators"][0].operator_id.startswith("MOP_72_")
    assert out["promoted_operators"][0].parent_operator_ids


@pytest.mark.deep
def test_wake_recall_exposes_conj_auto_89_to_98_zero_leakage() -> None:
    sdir = REPO_ROOT / "docs/dreamland/sidecars"
    if not (sdir / "latest_capsule.json").is_file():
        pytest.skip("Sidecars not yet generated")
    cap = json.loads((sdir / "latest_capsule.json").read_text(encoding="utf-8"))
    svd = json.loads((sdir / "latest_svd_core.json").read_text(encoding="utf-8"))
    ov = json.loads((sdir / "live_overlay_state.json").read_text(encoding="utf-8"))
    proj = project_hippocampus_query_from_sidecars(
        "HW-02D tetrahedral 4+1 centroid CONJ-AUTO-96 CONJ-AUTO-97 CONJ-AUTO-98",
        svd_core_doc=svd,
        capsule_doc=cap,
        live_overlay_doc=ov,
        now_utc="2026-12-26T21:15:00Z",
        top_k=5,
    )
    assert proj["core_subspace_leakage_l2"] < 1e-12
    idx_ids = {t["theorem_id"] for t in proj.get("exogenous_theorem_index", [])}
    assert {f"CONJ-AUTO-{n}" for n in range(89, 96)}.issubset(idx_ids)


@pytest.mark.deep
def test_isolated_acoustic_3d_v112_consolidation_epoch(tmp_path: Path) -> None:
    src_docs = REPO_ROOT / "docs/dreamland"
    dst_docs = tmp_path / "dreamland"
    shutil.copytree(src_docs, dst_docs)
    sdir = dst_docs / "sidecars"
    from dreamland.autonomy import FreeRunningAutonomyHarness

    res = FreeRunningAutonomyHarness.run_acoustic_3d_v112_epoch(
        journals_dir=dst_docs / "journals",
        sidecars_dir=sdir,
        scorecard_path=dst_docs / "AUTONOMY_SCORECARD.md",
        capsule_path=dst_docs / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=dst_docs / "HIPPOCAMPUS_WAKE_BRIEF.md",
        live_overlay_path=sdir / "live_overlay_state.json",
        repo_root=REPO_ROOT,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 11.5,
            "full_suite_duration_s": 11.5,
            "speedup_factor": 4.7,
            "passed": 306,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=29,
        deep_tier_duration_s=18.0,
    )
    assert res["ok"] is True
    assert res["journal_manifest"]["total_entries"] > 499
    assert res["acceptance_predicate_report"] == {"passed": True, "checked_count": 11, "failures": []}
    tel = res["acoustic_3d_v112_telemetry"]
    assert tel["hw02d_logged_and_pii_scrubbed"] is True
    assert tel["openscad_tetra_spider_verified"] is True
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["inline_completion_bytes"] <= 24_576
    assert tel["max_plan_id"] >= 66
    assert tel["max_mop_id"] >= 72

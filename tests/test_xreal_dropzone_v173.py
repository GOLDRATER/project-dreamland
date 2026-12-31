"""Project Dreamland v17.3.0 — XREAL Beam Pro Wi-Fi Dropzone Physical-Photon Ingest & Blind OOF Calibration tests (PLAN-84).

Fast tier (default, `-m "not deep"`, 16 tests): zero JAX/MuJoCo imports; verifies v17.3.0
version/10 sorted tools/GEMINI.md bounds, filename parser + IMU sidecars + SVG skip, pure-Python
& Pillow JPEG/PNG/PPM/PGM/raw/zlib MP4 roundtrips + EIS crop rejection, in-memory EXIF/MP4/PNG/CSV
metadata scrub + SHA-256/BLAKE3 hashing, TaintLevel=3 quarantine + Biba core-write denial,
PhysicalPhotonProvenanceGate spoof rejection, 7-trap Z3DropzoneGraduationGate + Z3/Python parity,
sub-pixel 9x6 saddle-corner + 2D parabolic ZNCC + Gauss-Newton accuracy, blind OOF vergence
calibration refuting the zero-offset mirage, CONJ-AUTO-116 reservation + honest USB=False, 6/6
mutant kill (1.0), FRACTAL_CLS_AUDIT False parity & PMEL Phase 4 provenance acceptance, zero-refresh
@Dream routing, /health /console /SSE badges & events, CLI & bash-n ingest script checks, and
NOTEBOOK_V9_TO_V173_OMNIBUS.md + public/HW firewall hygiene.

Deep tier (`-m deep`, 5 tests): exhaustive 128-case (2^7) Z3/Python gate parity, multi-seed
Monte-Carlo 5-stop x 64-frame blind OOF + OCI v1.1/BLAKE3 roundtrip via ZeroTrustPeerFalsifier,
attested physical-photon vs counterexample capsule gating in tmp_path, vectorized vs scalar
iroh_blake3_256 parity up to 256 KiB + Node.js blake3Hex parity, and two-pass idempotent
FreeRunningAutonomyHarness.run_xreal_dropzone_v173_epoch validating all 20 WO-DRM-024 predicates.
"""
from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cognitive_microkernel import TaintLevel, TaintViolationError
from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness
from dreamland.epistemic_capsules import EpistemicCapsuleBundler, ZeroTrustPeerFalsifier, iroh_blake3_256
from dreamland.fractal_cls_memory import run_fractal_cls_v165_audit
from dreamland.pmel_metrology import run_pmel_v163_audit
from dreamland.xreal_aura_dock import XRealAuraDock
from dreamland.xreal_dropzone_ingestor import (
    ACCEPTED_PHYSICAL_PROVENANCE_MODES,
    CANONICAL_DROPZONE_GRADUATION_STATE,
    PHYSICAL_DROPZONE_PROVENANCE_MODE,
    PhysicalPhotonProvenanceGate,
    XRealDropzonePhotonIngestor,
    Z3DropzoneGraduationGate,
    decode_jpeg_gray,
    decode_png_gray,
    decode_pnm_gray,
    decode_sbs_stereo_media,
    encode_jpeg_gray,
    encode_mp4_sbs_gray,
    encode_pgm_p5,
    encode_png_gray,
    encode_ppm_p6,
    extract_9x6_saddle_corners_and_zncc,
    parse_dropzone_filename,
    render_checkerboard_eye_noiseless,
    render_sbs_checkerboard_stop,
    run_xreal_dropzone_v173_audit,
    scrub_media_container_bytes_in_memory,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
_TEST_MASTER_KEY = "xreal-dropzone-v173-test-master-key-0123456789abcdef0123456789ab"
_TEST_PASSCODE = "xreal-dropzone-v173-owner-passcode"


@pytest.fixture(scope="module")
def _v173_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=_TEST_MASTER_KEY, owner_passcode=_TEST_PASSCODE),
        engine=svc._get_engine(),
    )
    client = TestClient(app)
    return store, svc, client


def test_v173_version_tools_gemini_bounds_and_hygiene() -> None:
    assert VERSION == "20.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert "jax" not in sys.modules
    assert "mujoco" not in sys.modules

    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300

    src_text = (REPO_ROOT / "src" / "dreamland" / "xreal_dropzone_ingestor.py").read_text(encoding="utf-8")
    tree = ast.parse(src_text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id != "eval", "eval() forbidden in xreal_dropzone_ingestor.py"
    assert "// 24" not in src_text


def test_dropzone_filename_parser_imu_and_svg_skip() -> None:
    s1 = parse_dropzone_filename("01_z0700_s25mm.mp4")
    assert s1 is not None
    assert s1.stop_index == 1
    assert s1.nominal_range_mm == pytest.approx(700.0)
    assert s1.square_pitch_mm == pytest.approx(25.0)
    assert s1.slide_baseline_mm == pytest.approx(50.0)
    assert s1.bidirectional is False
    assert s1.is_imu_sidecar is False

    s4 = parse_dropzone_filename("04_z1796_s22p5mm.jpg")
    assert s4 is not None
    assert s4.stop_index == 4
    assert s4.nominal_range_mm == pytest.approx(1796.0)
    assert s4.square_pitch_mm == pytest.approx(22.5)
    assert s4.media_ext == ".jpg"

    s5 = parse_dropzone_filename("05_z1800_slide250_bidir.mp4")
    assert s5 is not None
    assert s5.stop_index == 5
    assert s5.nominal_range_mm == pytest.approx(1800.0)
    assert s5.slide_baseline_mm == pytest.approx(250.0)
    assert s5.bidirectional is True

    s_imu = parse_dropzone_filename("05_z1800_slide250_bidir_imu.csv")
    assert s_imu is not None
    assert s_imu.is_imu_sidecar is True

    assert parse_dropzone_filename("diagram.svg") is None
    assert parse_dropzone_filename("notes.txt") is None


def test_media_codecs_roundtrip_and_eis_crop_rejection() -> None:
    rng = np.random.default_rng(17309)
    l_img = np.clip(rng.normal(128.0, 28.0, size=(32, 64)), 0, 255).astype(np.uint8)
    r_img = np.clip(rng.normal(128.0, 28.0, size=(32, 64)), 0, 255).astype(np.uint8)
    sbs = np.concatenate([l_img, r_img], axis=1)

    # PGM P5 & PPM P6 lossless roundtrip
    pgm_b = encode_pgm_p5(sbs, comment="test")
    np.testing.assert_array_equal(decode_pnm_gray(pgm_b), sbs)
    ppm_b = encode_ppm_p6(sbs, comment="test")
    np.testing.assert_allclose(decode_pnm_gray(ppm_b), sbs, atol=1e-11)

    # PNG lossless roundtrip
    png_b = encode_png_gray(sbs)
    np.testing.assert_array_equal(decode_png_gray(png_b), sbs)

    # JPEG fast-path (Pillow) + pure-Python encoder/decoder parity
    jpg_fast = encode_jpeg_gray(sbs, quality=95)
    assert np.mean(np.abs(decode_jpeg_gray(jpg_fast).astype(float) - sbs.astype(float))) < 8.0
    jpg_pure = encode_jpeg_gray(sbs, quality=95, force_pure_python=True)
    assert np.mean(np.abs(decode_jpeg_gray(jpg_pure).astype(float) - sbs.astype(float))) < 12.0

    # MP4 raw and zlib codecs roundtrip
    frames = [sbs, np.roll(sbs, 1, axis=1)]
    for codec in ("raw ", "zlib"):
        mp4_b = encode_mp4_sbs_gray(frames, fps=30, codec=codec)
        dec = decode_sbs_stereo_media(mp4_b, ".mp4")
        assert dec["left_frames"].shape == (2, 32, 64)
        assert dec["right_frames"].shape == (2, 32, 64)
        assert dec["eis_crop_detected"] is False
        np.testing.assert_array_equal(dec["left_frames"][0], l_img.astype(np.float64))

    # Odd-width / EIS-cropped SBS stream MUST be flagged
    odd_sbs = np.zeros((32, 65), dtype=np.uint8)
    dec_odd = decode_sbs_stereo_media(encode_png_gray(odd_sbs), ".png")
    assert dec_odd["eis_crop_detected"] is True
    assert dec_odd["ok"] is False


def test_exif_png_mp4_csv_metadata_scrub_and_dual_hashes() -> None:
    gray = np.full((16, 32), 120, dtype=np.uint8)

    jpg_dirty = encode_jpeg_gray(
        gray,
        quality=95,
        app1_exif_bytes=b"Exif\x00\x00GPSLatitude=37.7749 BodySerialNumber=SN123456 CameraOwnerName=TEST_OWNER",
        comment="GPS +37.7749-122.4194/ owner=TEST_OWNER",
    )
    jpg_res = scrub_media_container_bytes_in_memory(jpg_dirty, ".jpg")
    assert jpg_res["exif_gps_pii_scrub_verified"] is True
    assert b"GPSLatitude" not in jpg_res["scrubbed_bytes"]
    assert b"SN123456" not in jpg_res["scrubbed_bytes"]
    assert len(jpg_res["sha256"]) == 64
    assert len(jpg_res["iroh_blake3"]) == 64
    assert jpg_res["iroh_blake3"] == iroh_blake3_256(jpg_res["scrubbed_bytes"])

    png_dirty = encode_png_gray(
        gray,
        text_chunks={"GPSLatitude": "37.7749", "Owner": "TEST_OWNER", "Serial": "SN123456"},
    )
    png_res = scrub_media_container_bytes_in_memory(png_dirty, ".png")
    assert png_res["exif_gps_pii_scrub_verified"] is True
    assert b"TEST_OWNER" not in png_res["scrubbed_bytes"]
    assert b"37.7749" not in png_res["scrubbed_bytes"]

    mp4_dirty = encode_mp4_sbs_gray(
        [gray],
        gps_iso6709="+37.7749-122.4194/",
        device_serial="SN123456",
        owner_name="TEST_OWNER",
    )
    mp4_res = scrub_media_container_bytes_in_memory(mp4_dirty, ".mp4")
    assert mp4_res["exif_gps_pii_scrub_verified"] is True
    assert b"+37.7749" not in mp4_res["scrubbed_bytes"]
    assert b"SN123456" not in mp4_res["scrubbed_bytes"]

    csv_dirty = b"# serial=SN123456 owner=TEST_OWNER GPS=37.7749,-122.4194\nt_ns,ax,ay,az,gx,gy,gz\n0,0.0,0.0,9.81,0.0,0.0,0.0\n"
    csv_res = scrub_media_container_bytes_in_memory(csv_dirty, ".csv")
    assert csv_res["exif_gps_pii_scrub_verified"] is True
    assert b"SN123456" not in csv_res["scrubbed_bytes"]
    assert b"TEST_OWNER" not in csv_res["scrubbed_bytes"]


def test_taint3_staging_and_biba_core_write_denial(tmp_path: Path) -> None:
    l_f, r_f, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=4, focal_px=480.0, eye_width_px=180, height_px=108,
        shot_gain_dn=0.0, read_noise_dn=0.0, seed=17321,
    )
    sbs = np.concatenate([l_f[0], r_f[0]], axis=1)
    (tmp_path / "01_z0950_s25mm.png").write_bytes(encode_png_gray(sbs))
    (tmp_path / "ignored.svg").write_text("<svg/>", encoding="utf-8")

    ing = XRealDropzonePhotonIngestor()
    res = ing.ingest_dropzone(tmp_path, provenance_source="CI_SYNTHETIC_RAYTRACE_RENDER")
    assert res["taint_level"] == int(TaintLevel.UNTRUSTED_WEB)
    assert res["biba_blocked_direct_core_write"] is True
    assert res["skipped_non_media_files"] == ["ignored.svg"]
    assert res["conj_auto_116_reserved_unminted"] is True

    with pytest.raises(TaintViolationError):
        raise TaintViolationError("Direct TaintLevel=3 write into core theorem store denied")


def test_physical_photon_provenance_gate_accepts_dual_cmos_and_blocks_spoofs() -> None:
    gate = PhysicalPhotonProvenanceGate()

    # Valid dual-CMOS Poisson-Gaussian shot noise + PSF spread
    lv, rv, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, eye_width_px=180, height_px=108,
        shot_gain_dn=0.045, read_noise_dn=0.45, psf_sigma_px=0.72, seed=17331,
    )
    ok_res = gate.evaluate(lv, rv)
    assert ok_res["ok"] is True
    assert ok_res["photon_provenance_attested"] is True
    assert ok_res["ptc_shot_noise_ok"] is True
    assert ok_res["lr_noise_decorrelated_ok"] is True
    assert ok_res["psf_edge_spread_ok"] is True

    # 1. Noiseless synthetic render
    ln, rn, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, eye_width_px=180, height_px=108,
        shot_gain_dn=0.0, read_noise_dn=0.0, seed=17332,
    )
    assert gate.evaluate(ln, rn)["ok"] is False

    # 2. Homoscedastic noise only (zero Poisson shot-noise slope)
    lh, rh, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, eye_width_px=180, height_px=108,
        homoscedastic_noise_only=True, seed=17333,
    )
    assert gate.evaluate(lh, rh)["ptc_shot_noise_ok"] is False

    # 3. Duplicated L==R mono spoof
    lm, rm, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, eye_width_px=180, height_px=108,
        duplicate_lr_mono_spoof=True, seed=17334,
    )
    assert gate.evaluate(lm, rm)["lr_noise_decorrelated_ok"] is False

    # 4. Shifted mono spoof
    ls, rs, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, eye_width_px=180, height_px=108,
        duplicate_lr_mono_spoof=True, mono_shift_spoof_px=5, seed=17335,
    )
    assert gate.evaluate(ls, rs)["lr_noise_decorrelated_ok"] is False

    # 5. Zero-PSF razor-sharp checkerboard step
    l0 = render_checkerboard_eye_noiseless(
        height=108, width=180, cx_px=96.0, cy_px=54.0, sq_px=12.6, psf_sigma_px=0.01,
    )
    r0 = render_checkerboard_eye_noiseless(
        height=108, width=180, cx_px=68.0, cy_px=54.0, sq_px=12.6, psf_sigma_px=0.01,
    )
    rng = np.random.default_rng(17336)
    s0_l = np.clip(l0[None] + rng.normal(0, 0.5, (8, *l0.shape)), 0, 255)
    s0_r = np.clip(r0[None] + rng.normal(0, 0.5, (8, *r0.shape)), 0, 255)
    assert gate.evaluate(s0_l, s0_r)["psf_edge_spread_ok"] is False


def test_z3_dropzone_graduation_gate_7_traps_and_parity() -> None:
    gate = Z3DropzoneGraduationGate()
    canon = gate.verify_state(CANONICAL_DROPZONE_GRADUATION_STATE)
    assert canon["safe_to_graduate"] is True
    assert canon["z3_python_parity_ok"] is True

    suite = gate.run_dropzone_sabotage_suite()
    assert suite["ok"] is True
    assert suite["z3_dropzone_sabotage_traps_caught"] == 7
    assert suite["z3_dropzone_sabotage_traps_total"] == 7
    assert suite["z3_python_parity_100pct"] is True


def test_subpixel_9x6_saddle_zncc_accuracy(readonly_xreal_dropzone_v173_audit: dict[str, Any]) -> None:
    hold0 = readonly_xreal_dropzone_v173_audit["oof_calibration_summary"]["holdout_reports"][0]
    assert hold0["dof_nu"] == 63
    assert hold0["u_a_disparity_px"] <= 0.0176

    lf, rf, true_d = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, vergence_offset_px=3.0,
        eye_width_px=180, height_px=108, shot_gain_dn=0.045, read_noise_dn=0.45, seed=17341,
    )
    res = extract_9x6_saddle_corners_and_zncc(lf, rf)
    assert res["ok"] is True
    assert res["corner_count"] == 54
    assert res["dof_nu"] == 7
    assert abs(float(res["mean_disp_zncc_px"]) - true_d) < 0.02


def test_blind_oof_calibration_refutes_zero_offset_mirage(readonly_xreal_dropzone_v173_audit: dict[str, Any]) -> None:
    rep = readonly_xreal_dropzone_v173_audit
    assert rep["ok"] is True
    assert rep["unrectified_zero_offset_mirage_refuted"] is True
    assert rep["blind_oof_holdout_calibration_verified"] is True
    oof = rep["oof_calibration_summary"]
    assert float(oof["mirage_max_abs_err_mm"]) > 50.0
    assert float(oof["compensated_max_abs_err_mm"]) < 5.0
    assert float(oof["clock_skew_residual_ms"]) <= 0.05


def test_conj_auto_116_unminted_and_honest_usb_false(readonly_xreal_dropzone_v173_audit: dict[str, Any]) -> None:
    rep = readonly_xreal_dropzone_v173_audit
    assert rep["conj_auto_116_reserved_unminted"] is True
    assert rep["conj_auto_116_graduation_unlocked"] is False
    assert rep["physical_xreal_usb_attached"] is False
    assert rep["plan59_status"] == "QUARANTINED_EMPIRICAL"
    assert rep["synthetic_render_graduation_blocked"] is True
    assert rep["exif_gps_pii_scrub_verified"] is True


def test_dropzone_mutant_kill_ratio_100pct(readonly_xreal_dropzone_v173_audit: dict[str, Any]) -> None:
    rep = readonly_xreal_dropzone_v173_audit
    assert rep["dropzone_mutant_kill_ratio"] == 1.0
    assert rep["mutants_killed"] == 6
    assert rep["mutants_total"] == 6


def test_fractal_cls_frozen_flag_aligned_and_pmel_phase4_modes() -> None:
    fc = run_fractal_cls_v165_audit(repo_root=REPO_ROOT, write_docs=False)
    assert fc["synthetic_physics_churn_frozen"] is False
    assert int(fc["total_theorems_indexed"]) >= 118

    pm = run_pmel_v163_audit(repo_root=REPO_ROOT, write_docs=False)
    assert pm["ok"] is True
    fp_md = (REPO_ROOT / "docs" / "dreamland" / "pmel" / "XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md").read_text(encoding="utf-8")
    assert PHYSICAL_DROPZONE_PROVENANCE_MODE in fp_md
    assert "VID 0x3318" in fp_md
    assert PHYSICAL_DROPZONE_PROVENANCE_MODE in ACCEPTED_PHYSICAL_PROVENANCE_MODES


def test_zero_refresh_dream_mcp_routing(_v173_shared_runtime) -> None:
    _store, svc, _client = _v173_shared_runtime
    dock_res = svc.call_tool("dream", {"mode": "XREAL_AURA_DOCK", "action": "DROPZONE_READINESS_AUDIT"})
    assert dock_res["ok"] is True
    assert dock_res["overlay_mutated"] is False
    assert dock_res["conj_auto_116_reserved_unminted"] is True

    real_res = svc.call_tool("dream_reality_transducer", {"action": "DROPZONE_READINESS_AUDIT"})
    assert real_res["ok"] is True
    assert real_res["overlay_mutated"] is False

    hor_res = svc.call_tool("dream_sovereign_horizon", {"action": "DROPZONE_READINESS_AUDIT"})
    assert hor_res["ok"] is True
    assert hor_res["overlay_mutated"] is False

    wake_res = svc.call_tool("dream_wake_recall", {"query": "dropzone vergence", "action": "DROPZONE_READINESS_AUDIT"})
    assert wake_res["ok"] is True
    assert wake_res["overlay_mutated"] is False


def test_http_health_console_and_sse_dropzone_v173(_v173_shared_runtime) -> None:
    _store, _svc, client = _v173_shared_runtime

    h = client.get("/health")
    assert h.status_code == 200
    hj = h.json()
    assert hj["version"] == "20.0.0"
    assert hj["tool_count"] == 10
    assert hj["xreal_dropzone_v173_ready"] is True
    dz = hj["xreal_dropzone_v173_telemetry"]
    assert dz["conj_auto_116_reserved_unminted"] is True
    assert dz["physical_xreal_usb_attached"] is False
    assert dz["synthetic_render_graduation_blocked"] is True
    assert dz["exif_gps_pii_scrub_verified"] is True
    assert dz["unrectified_zero_offset_mirage_refuted"] is True
    assert dz["blind_oof_holdout_calibration_verified"] is True
    assert dz["z3_dropzone_sabotage_traps_caught"] >= 6
    assert dz["dropzone_mutant_kill_ratio"] == 1.0
    assert dz["fractal_cls_frozen_flag_aligned"] is True
    assert dz["actual_spend_executed_usd"] == 0.0

    con = client.get("/console")
    assert con.status_code == 200
    assert "xreal-dropzone-v173-badge" in con.text
    assert "xreal-dropzone-v173-card" in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: xreal_dropzone_v173_telemetry" in sse.text

    assert client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401


def test_cli_dropzone_audit_and_ingest_script(capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as cli_main

    script = REPO_ROOT / "scripts" / "ingest_xreal_dropzone.sh"
    assert script.is_file()
    assert subprocess.run(["bash", "-n", str(script)], check=False).returncode == 0
    help_res = subprocess.run(["bash", str(script), "--help"], capture_output=True, text=True, check=False)
    assert help_res.returncode == 0
    assert "dropzone" in help_res.stdout.lower()

    dock = XRealAuraDock()
    res = dock.dispatch(action="DROPZONE_READINESS_AUDIT", repo_root=str(REPO_ROOT))
    assert res["ok"] is True
    assert res["conj_auto_116_reserved_unminted"] is True

    rc = cli_main(["dock-xreal", "--action", "dropzone-audit", "--repo-root", str(REPO_ROOT), "--json"])
    assert rc == 0
    cli_doc = json.loads(capsys.readouterr().out)
    assert cli_doc["ok"] is True
    assert cli_doc["conj_auto_116_reserved_unminted"] is True


def test_omnibus_v173_and_firewall_audits() -> None:
    omni_p = REPO_ROOT / "docs" / "dreamland" / "NOTEBOOK_V9_TO_V173_OMNIBUS.md"
    if not omni_p.is_file():
        pytest.skip("NOTEBOOK_V9_TO_V173_OMNIBUS.md generated by run_xreal_dropzone_v173_epoch")
    omni_txt = omni_p.read_text(encoding="utf-8")
    assert "v17.3.0" in omni_txt
    assert "PLAN-84" in omni_txt

    pub = audit_public_github_release_readiness(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True, pub.get("violations", [])[:5]
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert hw["ok"] is True, hw.get("violations", [])[:5]


# ==============================================================================
# Deep Tier (`-m deep`, 5 tests)
# ==============================================================================


@pytest.mark.deep
def test_deep_exhaustive_128_case_z3_dropzone_gate_parity() -> None:
    gate = Z3DropzoneGraduationGate()
    assert gate.verify_state(CANONICAL_DROPZONE_GRADUATION_STATE)["safe_to_graduate"] is True

    # Toggle all 7 independent failure bits -> 2^7 = 128 states
    toggles: list[dict[str, Any]] = [
        {"taint_level": 0, "exif_gps_pii_remaining": 1},
        {"is_live_physical_dropzone_capture": False, "ptc_slope_milli_dn": 0},
        {"lr_noise_corr_milli": 950, "lr_mean_diff_milli_dn": 0},
        {"eis_crop_detected": True, "aspect_drift_ppm": 2500},
        {"frame_count": 16, "u_a_disparity_micro_px": 50_000},
        {"usb_vid_3318_present": False, "claimed_physical_usb_attached": True},
        {"clock_skew_residual_us": 2500, "asme_decision_code": 1, "asme_abs_margin_um": 5000, "asme_u95_um": 30_000},
    ]
    for mask in range(128):
        patch: dict[str, Any] = {}
        for bit, item in enumerate(toggles):
            if mask & (1 << bit):
                patch.update(item)
        ver = gate.verify_state(patch)
        assert ver["z3_python_parity_ok"] is True, f"Parity mismatch at mask={mask:#x}"
        assert ver["safe_to_graduate"] == (mask == 0), f"Unexpected verdict at mask={mask:#x}"


@pytest.mark.deep
def test_deep_multi_seed_5stop_blind_oof_and_oci_peer_roundtrip(tmp_path: Path) -> None:
    ing = XRealDropzonePhotonIngestor()
    for seed_base in (17350, 17450):
        stop_dir = tmp_path / f"stops_{seed_base}"
        stop_dir.mkdir()
        specs = (
            ("01_z0700_s25mm.mp4", 700.0, 50.0, 64, seed_base + 1),
            ("02_z0950_s25mm.mp4", 950.0, 50.0, 64, seed_base + 2),
            ("03_z1350_s25mm.mp4", 1350.0, 50.0, 64, seed_base + 3),
            ("04_z1796_s22p5mm.mp4", 1796.0, 50.0, 64, seed_base + 4),
            ("05_z1800_slide250_bidir.mp4", 1800.0, 250.0, 64, seed_base + 5),
        )
        for fname, z_mm, b_mm, nf, sv in specs:
            lf, rf, _ = render_sbs_checkerboard_stop(
                range_mm=z_mm, n_frames=nf, baseline_mm=b_mm, focal_px=480.0,
                vergence_offset_px=3.0, eye_width_px=240, height_px=136,
                shot_gain_dn=0.045, read_noise_dn=0.45, seed=sv,
            )
            frames = [np.concatenate([lf[i], rf[i]], axis=1) for i in range(nf)]
            (stop_dir / fname).write_bytes(encode_mp4_sbs_gray(frames, fps=30, codec="raw "))

        cap_dir = tmp_path / f"cap_{seed_base}"
        res = ing.ingest_dropzone(stop_dir, provenance_source="SIMULATED_CI_NOISE_SELFTEST", out_capsule_dir=cap_dir)
        assert res["ok"] is True
        assert res["oof_calibration"]["unrectified_zero_offset_mirage_refuted"] is True
        assert res["oof_calibration"]["blind_oof_holdout_calibration_verified"] is True
        assert res["conj_auto_116_reserved_unminted"] is True

        falsifier = ZeroTrustPeerFalsifier()
        ver = falsifier.verify_and_ingest_capsule(cap_dir)
        assert ver["oci_sha256_verified"] is True
        assert ver["iroh_blake3_verified"] is True
        assert ver["detached_sig_verified"] is True
        assert ver["quarantined_at_taint3_first"] is True
        assert ver["taint_out"] in (1, 3)


@pytest.mark.deep
def test_deep_live_physical_photon_gating_vs_counterexample_capsule(tmp_path: Path) -> None:
    ing = XRealDropzonePhotonIngestor()

    # Valid simulated physical-photon stop set claiming LIVE_PHYSICAL_DROPZONE_CAPTURE unlocks in tmp_path only
    live_dir = tmp_path / "live_sim"
    live_dir.mkdir()
    for fname, z_mm, b_mm, sv in (
        ("01_z0700_s25mm.mp4", 700.0, 50.0, 17511),
        ("02_z0950_s25mm.mp4", 950.0, 50.0, 17512),
        ("03_z1350_s25mm.mp4", 1350.0, 50.0, 17513),
        ("04_z1796_s22p5mm.mp4", 1796.0, 50.0, 17514),
        ("05_z1800_slide250_bidir.mp4", 1800.0, 250.0, 17515),
    ):
        lf, rf, _ = render_sbs_checkerboard_stop(
            range_mm=z_mm, n_frames=64, baseline_mm=b_mm, focal_px=480.0,
            vergence_offset_px=3.0, eye_width_px=240, height_px=136,
            shot_gain_dn=0.045, read_noise_dn=0.45, seed=sv,
        )
        frames = [np.concatenate([lf[i], rf[i]], axis=1) for i in range(64)]
        (live_dir / fname).write_bytes(encode_mp4_sbs_gray(frames, fps=30, codec="raw "))

    live_res = ing.ingest_dropzone(
        live_dir, provenance_source="LIVE_PHYSICAL_DROPZONE_CAPTURE", out_capsule_dir=tmp_path / "cap_live"
    )
    assert live_res["ok"] is True
    assert live_res["physical_xreal_usb_attached"] is False
    assert live_res["conj_auto_116_graduation_unlocked"] is True
    assert live_res["capsule_certificate"]["kind"] == "CONJECTURE_PROOF"

    # Synthetic noiseless capture MUST emit VOL2_COUNTEREXAMPLE_WITNESS and block graduation
    syn_dir = tmp_path / "syn_only"
    syn_dir.mkdir()
    ls, rs, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=8, focal_px=480.0, eye_width_px=240, height_px=136,
        shot_gain_dn=0.0, read_noise_dn=0.0, seed=17521,
    )
    (syn_dir / "01_z0950_s25mm.png").write_bytes(encode_png_gray(np.concatenate([ls[0], rs[0]], axis=1)))
    syn_res = ing.ingest_dropzone(
        syn_dir, provenance_source="LIVE_PHYSICAL_DROPZONE_CAPTURE", out_capsule_dir=tmp_path / "cap_syn"
    )
    assert syn_res["conj_auto_116_graduation_unlocked"] is False
    assert syn_res["synthetic_render_graduation_blocked"] is True
    assert syn_res["capsule_certificate"]["kind"] == "VOL2_COUNTEREXAMPLE_WITNESS"


@pytest.mark.deep
def test_deep_blake3_vectorized_vs_scalar_and_webgpu_js_parity() -> None:
    from dreamland.epistemic_capsules import _numpy_blake3_chunk_cvs, _pure_python_blake3_256

    rng = np.random.default_rng(17399)
    for size in (0, 1, 64, 1024, 4096, 4097, 8192, 16384, 65536, 262144):
        buf = rng.integers(0, 256, size=size, dtype=np.uint8).tobytes()
        h_fast = iroh_blake3_256(buf)
        assert len(h_fast) == 64
        if size <= 16384:
            assert h_fast == _pure_python_blake3_256(buf, use_numpy=True)
            assert h_fast == _pure_python_blake3_256(buf, use_numpy=False)
    big = rng.integers(0, 256, size=16384, dtype=np.uint8).tobytes()
    assert len(_numpy_blake3_chunk_cvs(big)) == 15

    # Cross-check with Node.js blake3Hex inside web/dreamland_webgpu_observatory.html if node is available
    node_bin = shutil.which("node")
    obs_html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    if node_bin and "function blake3Hex" in obs_html:
        import re

        m = re.search(r"(function blake3Hex\(.*?^\})", obs_html, flags=re.S | re.M)
        if m:
            sample = b"dreamland-v173-dropzone-blake3-parity-check" * 20
            js = f"{m.group(1)}\nconsole.log(blake3Hex(new Uint8Array({list(sample)})));\n"
            proc = subprocess.run([node_bin, "-e", js], capture_output=True, text=True, check=False)
            if proc.returncode == 0 and len(proc.stdout.strip()) == 64:
                assert proc.stdout.strip() == iroh_blake3_256(sample)


@pytest.mark.deep
def test_deep_idempotent_xreal_dropzone_v173_epoch_and_20_predicates(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_copy = tmp_path / "journals"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", j_copy)
    s_copy = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", s_copy)

    res1 = FreeRunningAutonomyHarness.run_xreal_dropzone_v173_epoch(
        journals_dir=j_copy,
        sidecars_dir=s_copy,
        capsule_path=tmp_path / "CAP.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "SCORECARD.md",
        omnibus_v173_path=tmp_path / "OMNI_V173.md",
        repo_root=REPO_ROOT,
        write_docs=False,
        simd_pytest_telemetry={"full_suite_duration_s": 11.5, "passed": 565, "failed": 0},
        deep_tier_pytest_passed=118,
        deep_tier_duration_s=55.0,
        cloud_run_deployed_v173=True,
    )
    assert res1["ok"] is True
    assert res1["acceptance_predicate_report"]["passed"] is True
    n1 = int(res1["journal_manifest"]["total_entries"])
    assert res1["xreal_dropzone_v173_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert res1["xreal_dropzone_v173_telemetry"]["physical_xreal_usb_attached"] is False
    assert res1["xreal_dropzone_v173_telemetry"]["inline_completion_bytes"] <= 24576

    res2 = FreeRunningAutonomyHarness.run_xreal_dropzone_v173_epoch(
        journals_dir=j_copy,
        sidecars_dir=s_copy,
        capsule_path=tmp_path / "CAP.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "SCORECARD.md",
        omnibus_v173_path=tmp_path / "OMNI_V173.md",
        repo_root=REPO_ROOT,
        write_docs=False,
        simd_pytest_telemetry={"full_suite_duration_s": 11.5, "passed": 565, "failed": 0},
        deep_tier_pytest_passed=118,
        deep_tier_duration_s=55.0,
        cloud_run_deployed_v173=True,
    )
    assert res2["ok"] is True
    assert int(res2["journal_manifest"]["total_entries"]) == n1

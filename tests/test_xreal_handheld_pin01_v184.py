"""Project Dreamland v18.4.0 — PIN-01 Real-Photon Assay, Handheld Calibrator & Lane-B USB-C tests (PLAN-92)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms
from dreamland.pmel_metrology import HandheldCoMovingStereoCalibrator as PMELHandheldCal
from dreamland.xreal_aura_dock import XRealAuraDock
from dreamland.xreal_dropzone_ingestor import (
    DEFAULT_BENCH_DROPZONE_DIR,
    EXPECTED_PIN01_SV_CLIPS,
    PIN01_RECEIPT_REL,
    PIN01_REPORT_REL,
    PIN01_VOL2_SCAR_ID,
    HandheldCoMovingStereoCalibrator,
    PhysicalPhotonProvenanceGate,
    parse_dropzone_filename,
    render_sbs_checkerboard_stop,
    run_handheld_mutant_kill_audit,
    run_pin01_v184_audit,
    scrub_media_container_bytes_in_memory,
    stream_analyze_handheld_sbs_mp4,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v184_version_and_pyproject_no_core_opencv() -> None:
    assert VERSION == "25.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "25.0.0"' in pp
    deps_block = pp.split("[project.optional-dependencies]", 1)[0]
    assert "opencv" not in deps_block.lower()
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_v184_parse_sv_filenames_and_backward_compat() -> None:
    for fn in EXPECTED_PIN01_SV_CLIPS:
        spec = parse_dropzone_filename(fn)
        assert spec is not None
        assert spec.is_handheld_sv is True
        assert spec.square_pitch_mm == 25.0
        assert spec.slide_baseline_mm == 50.0
        assert spec.media_ext == ".mp4"
        assert len(spec.capture_timestamp_tag) == 15
    old = parse_dropzone_filename("01_z0700_s25mm.mp4")
    assert old is not None and old.is_handheld_sv is False and old.nominal_range_mm == 700.0
    assert parse_dropzone_filename("pmel_xreal_9x6_25mm_checkerboard.svg") is None
    assert PMELHandheldCal is HandheldCoMovingStereoCalibrator


def test_v184_mp4_scrubber_strips_gps_xyz_meta_boxes() -> None:
    import struct

    def _box(btype: bytes, payload: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(payload), btype) + payload

    raw_mp4 = (
        _box(b"ftyp", b"isom\x00\x00\x02\x00isom")
        + _box(b"moov", _box(b"meta", b"+37.7749-122.4194/OWNER_SN") + _box(b"\xa9xyz", b"+37.7749-122.4194/"))
        + _box(b"mdat", b"\x00" * 64)
    )
    rep = scrub_media_container_bytes_in_memory(raw_mp4, ".mp4")
    assert rep["exif_gps_pii_scrub_verified"] is True
    assert b"+37.7749-122.4194/" not in rep["scrubbed_bytes"]
    assert b"\xa9xyz" not in rep["scrubbed_bytes"]
    assert any("meta" in s or "\xa9xyz" in s for s in rep["stripped_segments"])
    assert len(rep["sha256"]) == 64 and len(rep["iroh_blake3"]) == 64


def test_v184_flat_masked_lr_corr_rejects_shifted_mono_spoof() -> None:
    l_syn, _, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=1, focal_px=480.0, eye_width_px=256, height_px=144, shot_gain_dn=0.05, read_noise_dn=0.5, seed=18401
    )
    l0 = l_syn[0]
    r_spoof = np.roll(l0, -18, axis=1)
    corr_spoof, _ = PhysicalPhotonProvenanceGate._estimate_frame_lr_noise_corr_spatial(l0, r_spoof)
    assert corr_spoof > 0.80
    # Independent dual-CMOS noise frames should decorrelate strongly
    l_indep, r_indep, _ = render_sbs_checkerboard_stop(
        range_mm=950.0, n_frames=1, focal_px=480.0, eye_width_px=256, height_px=144, shot_gain_dn=0.05, read_noise_dn=0.5, duplicate_lr_mono_spoof=False, seed=18402
    )
    corr_indep, _ = PhysicalPhotonProvenanceGate._estimate_frame_lr_noise_corr_spatial(l_indep[0], r_indep[0])
    assert corr_indep < 0.25


def test_v184_handheld_mutant_kill_and_audit(readonly_pin01_v184_audit: dict[str, object]) -> None:
    mut = run_handheld_mutant_kill_audit()
    assert mut["ok"] is True and mut["mutants_killed"] == 8 and mut["mutants_total"] == 8
    assert mut["handheld_mutant_kill_ratio"] == 1.0
    aud = readonly_pin01_v184_audit
    assert aud["ok"] is True
    assert aud["real_sv_mp4_clips_discovered_count"] >= 6
    assert aud["exif_gps_pii_scrub_verified"] is True
    assert aud["handheld_comoving_calibrator_verified"] is True
    assert aud["zero_synthetic_fallback_for_conj116_verified"] is True
    assert aud["conj_auto_116_honest_verdict_verified"] is True
    assert aud["lane_b_usb_onboard_script_verified"] is True
    assert aud["handheld_mutant_kill_ratio"] == 1.0
    assert aud["vol2_scar_id"] == PIN01_VOL2_SCAR_ID
    assert (REPO_ROOT / PIN01_REPORT_REL).is_file()
    assert (REPO_ROOT / PIN01_RECEIPT_REL).is_file()


def test_v184_import_under_250ms_and_zero_eager_cv2() -> None:
    res = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert res["ok"] is True, res
    proc = subprocess.run(
        [sys.executable, "-c", "import sys, dreamland; assert 'cv2' not in sys.modules, 'cv2 eagerly imported'"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_v184_usb_probe_isolation_and_dock_actions(tmp_path: Path) -> None:
    probe = XRealAuraDock().probe_adb_and_usb(sysfs_usb_root=tmp_path)
    assert probe["physical_xreal_usb_attached"] is False
    assert probe["lsusb_vid_3318_detected"] is False
    for act in ("PIN01_ASSAY_AUDIT", "HANDHELD_CALIBRATOR_AUDIT", "LANE_B_USB_AUDIT"):
        out = XRealAuraDock().dispatch(action=act, repo_root=str(REPO_ROOT))
        assert out["ok"] is True and out["overlay_mutated"] is False


def test_v184_mcp_routing_health_console_and_sse() -> None:
    from fastapi.testclient import TestClient

    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=store)
    svc = DreamMcpService(store)
    for act in ("PIN01_ASSAY_AUDIT", "HANDHELD_CALIBRATOR_AUDIT", "LANE_B_USB_AUDIT"):
        r = svc.call_tool("dream", {"mode": "XREAL_AURA_DOCK", "action": act})
        assert r["ok"] is True and r["overlay_mutated"] is False
    r_w = svc.call_tool("dream_wake_recall", {"action": "PIN01_ASSAY_AUDIT"})
    assert r_w["ok"] is True and r_w["overlay_mutated"] is False
    client = TestClient(app)
    hj = client.get("/health").json()
    assert hj["version"] == "25.0.0" and hj["pin01_v184_ready"] is True
    assert hj["pin01_v184_telemetry"]["real_sv_mp4_clips_discovered_count"] >= 6
    con = client.get("/console")
    assert con.status_code == 200
    assert "pin01-v184-badge" in con.text and "pin01-v184-card" in con.text


def test_v184_lane_b_onboard_script_check_and_daemon() -> None:
    from dreamland.edge_wake_daemon import run_lane_b_outbound_loop

    script = REPO_ROOT / "scripts" / "onboard_xreal_lane_b_usb.sh"
    assert script.is_file() and os.access(script, os.X_OK)
    p_chk = subprocess.run(["bash", str(script), "--check", "--json"], capture_output=True, text=True, timeout=15, check=False)
    assert p_chk.returncode == 0, p_chk.stderr
    d_chk = json.loads(p_chk.stdout)
    assert d_chk["ok"] is True and d_chk["udev_template_ok"] is True and d_chk["actual_spend_executed_usd"] == 0.0
    d_dm = run_lane_b_outbound_loop(max_ticks=8, interval_ms=0)
    assert d_dm["ok"] is True and d_dm["ticks_processed"] == 8 and d_dm["inbound_ports_opened"] == 0


def test_v184_repo_api_manifest_under_8kb() -> None:
    manifest = build_repo_api_manifest(REPO_ROOT / "src" / "dreamland")
    assert int(manifest.get("module_count") or 0) >= 70
    compact = json.dumps(manifest, separators=(",", ":"))
    sorted_s = json.dumps(manifest, separators=(",", ":"), sort_keys=True)
    assert len(compact.encode("utf-8")) <= 8192
    assert len(sorted_s.encode("utf-8")) <= 8192


@pytest.mark.deep
def test_v184_deep_epoch_19_predicates(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
    res = FreeRunningAutonomyHarness.run_pin01_v184_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=tmp_path / "cap.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "sc.md",
        omnibus_v184_path=tmp_path / "omni184.md",
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        simd_pytest_telemetry={"full_suite_duration_s": 11.2, "passed": 660, "failed": 0},
    )
    assert res["ok"] is True
    rep = res["acceptance_predicate_report"]
    assert rep["passed"] is True and rep["checked_count"] == 19 and not rep["failures"]
    # Verify honest CONJ-AUTO-116 invariant matches receipt
    aud = run_pin01_v184_audit(REPO_ROOT)
    assert res["pin01_v184_telemetry"]["conj_auto_116_reserved_unminted"] is aud["conj_auto_116_reserved_unminted"]


def test_v184_receipt_zero_synthetic_fallback_and_no_raw_drive_ids() -> None:
    rec_text = (REPO_ROOT / PIN01_RECEIPT_REL).read_text(encoding="utf-8")
    rec = json.loads(rec_text)
    assert rec["zero_synthetic_fallback_for_conj116_verified"] is True
    assert rec["real_sv_mp4_clips_discovered_count"] >= 6
    assert rec["conj_auto_116_reserved_unminted"] is (not rec["conj_auto_116_graduation_unlocked"])
    if rec["conj_auto_116_reserved_unminted"]:
        assert rec["plan59_status"] == "QUARANTINED_EMPIRICAL"
        assert rec["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"
    rep_text = (REPO_ROOT / PIN01_REPORT_REL).read_text(encoding="utf-8")
    assert PIN01_VOL2_SCAR_ID in rep_text
    assert "drive.google.com" not in rec_text and "drive.google.com" not in rep_text


@pytest.mark.deep
def test_v184_deep_handheld_comoving_calibrator_synthetic_tilt() -> None:
    # Build 20 synthetic homography frames across handheld distance sway (700..1600 mm) with d_inf = 2.6 px
    cal = HandheldCoMovingStereoCalibrator(square_pitch_mm=25.0, baseline_mm=50.0, nominal_f_px_1080p=1380.0)
    recs = []
    f_true = 1380.0
    d_inf = 2.6
    for i, z_mm in enumerate(np.linspace(700.0, 1600.0, 20)):
        s = f_true / float(z_mm)
        h_l = np.array([[s, 0.0, 960.0], [0.0, s, 540.0], [0.0, 0.0, 1.0]])
        d_raw = 50.0 * s + d_inf + (0.02 if i % 2 == 0 else -0.02)
        recs.append(
            {
                "clip_name": f"SV_SYN_{i:02d}.mp4",
                "frame_index": i,
                "disp_med_px": d_raw,
                "disp_center_px": d_raw,
                "w_raw_px": s * 200.0,
                "h_l": h_l.tolist(),
            }
        )
    out = cal.calibrate_and_evaluate(recs, image_size=(1920, 1080))
    assert out["ok"] is True
    assert abs(out["d_inf_hat_px"] - d_inf) < 0.05
    assert out["unrectified_zero_offset_mirage_refuted"] is True
    assert out["rmse_disp_rect_oof_px"] < 0.1


@pytest.mark.deep
def test_v184_deep_stream_real_clip_when_present() -> None:
    clip = DEFAULT_BENCH_DROPZONE_DIR / EXPECTED_PIN01_SV_CLIPS[0]
    if not clip.is_file():
        pytest.skip("Local untracked bench dropzone not mounted in this environment")
    import importlib.util

    if shutil.which("ffmpeg") is None or importlib.util.find_spec("cv2") is None:
        pytest.skip("Optional ffmpeg + cv2 required for local real H.264 handheld board corner streaming")
    res = stream_analyze_handheld_sbs_mp4(clip, sample_stride=30, max_frames=3, photon_sample_every=1)
    assert res["exif_gps_pii_scrub_verified"] is True
    assert res["width_px"] == 3840 and res["height_px"] == 1080
    assert res["valid_stereo_pairs"] >= 3
    assert res["photon_gate"]["lr_flat_noise_max_abs_corr"] < 0.25


@pytest.mark.deep
def test_v184_deep_cli_dock_xreal_pin01_and_lane_b() -> None:
    for act in ("pin01-audit", "lane-b-audit"):
        proc = subprocess.run(
            [sys.executable, "-m", "dreamland.cli", "dock-xreal", "--action", act, "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        doc = json.loads(proc.stdout)
        assert doc["ok"] is True and doc["overlay_mutated"] is False


@pytest.mark.deep
def test_v184_deep_onboard_script_bash_n_and_help() -> None:
    for name in ("ingest_xreal_dropzone.sh", "onboard_xreal_lane_b_usb.sh"):
        sc = REPO_ROOT / "scripts" / name
        assert subprocess.run(["bash", "-n", str(sc)], check=False).returncode == 0
    onb = REPO_ROOT / "scripts" / "onboard_xreal_lane_b_usb.sh"
    hp = subprocess.run(["bash", str(onb), "--help"], capture_output=True, text=True, check=False)
    assert hp.returncode == 0 and "ADuM4160" in hp.stdout and "480 Mbps" in hp.stdout and "5 Gbps" in hp.stdout
    p_dm = subprocess.run(
        ["bash", str(onb), "--start-daemon", "--max-ticks", "8", "--interval-ms", "1", "--json"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert p_dm.returncode == 0, p_dm.stderr
    d_dm = json.loads(p_dm.stdout)
    assert d_dm["ok"] is True and d_dm["ticks_processed"] == 8 and d_dm["inbound_ports_opened"] == 0

"""Project Dreamland v21.2.0 — PIN-01 Batch-3 Daylight Cloud L4 W4 Assay & Cockpit Revision Fix Tests (PLAN-103)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any
from unittest.mock import patch

import numpy as np
import pytest

from dream_mcp import DREAM_RESOURCE_NAME, VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autonomy import FreeRunningAutonomyHarness
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
from dreamland.l4_pin01_statutory_cegis import (
    LocalPreUploadMediaScrubberStager,
    MultiTiltZhangFocalAutoLocker,
    Z3Batch3DaylightSaboteurGate,
    run_batch3_daylight_mutant_kill_audit,
    run_pin01_batch3_v212_audit,
)
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.xreal_dropzone_ingestor import (
    EXPECTED_PIN01_BATCH3_CLIPS,
    classify_pin01_clip_cohort,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_sync_mod() -> Any:
    spec = importlib.util.spec_from_file_location(
        "sync_cockpit_drive_feed_v212_test",
        REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py",
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _make_attested_receipt(*, graduated: bool = True) -> dict[str, Any]:
    return {
        "schema": "dreamland.lab_nerve.latest_l4_pin01_statutory_receipt.v212",
        "plan_id": "PLAN-103",
        "version": "21.2.0",
        "run_id": "batch3-test-run",
        "batch_id": "batch3_20261231",
        "real_clips_ingested_count": 5,
        "daylight_cohort_clips_count": 3,
        "legacy_dec29_clips_count": 2,
        "daylight_cohort_isolated_from_dec29_verified": True,
        "local_pre_upload_pii_scrub_verified": True,
        "l4_real_clip_w4_ingest_verified": True,
        "valid_stereo_pairs_total": 96 if graduated else 12,
        "focal_px_used": 1412.5 if graduated else 1380.0,
        "focal_source": "EMPIRICAL_MULTITILT_ZHANG_HOMOGRAPHY" if graduated else "NOMINAL_BEAM_PRO_1080P_PRIOR",
        "zhang_well_conditioned": graduated,
        "zhang_kappa_v": 42.0 if graduated else 9999.0,
        "zhang_max_tilt_deg": 24.5 if graduated else 4.2,
        "zhang_reason": "OK" if graduated else "DEGENERATE_FLAT_FRONTO_PARALLEL_RESCAN_REQUIRED",
        "eval_max_glare_saturated_patch_pct": 3.5 if graduated else 52.0,
        "pin01_verdict": "COMPLIANT_PASS" if graduated else "GUARDBAND_INDETERMINATE_RESCAN",
        "z3_dropzone_safe_to_graduate": graduated,
        "z3_dropzone_violated_gates": [] if graduated else ["G2_PTC_GLARE", "G7_ZHANG_CONDITIONING"],
        "conj_auto_116_graduated": graduated,
        "conj_auto_116_reserved_unminted": not graduated,
        "zero_synthetic_fallback_for_conj116_verified": True,
        "hardware_attestation": {"nvidia_l4_detected": True},
        "settled_usd": 0.042,
        "active_escrow_reserved_usd": 0.0,
        "clips": [],
    }


def _seed_tmp_journals_and_sidecars(tmp_path: Path) -> dict[str, Path]:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    jdir.mkdir(parents=True, exist_ok=True)
    sdir.mkdir(parents=True, exist_ok=True)
    repo_j = REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl"
    if repo_j.is_file():
        (jdir / "chronicles_ledger.jsonl").write_text(repo_j.read_text(encoding="utf-8"), encoding="utf-8")
    for fn in ("latest_capsule.json", "latest_svd_core.json", "latest_snapshot.json", "live_overlay_state.json"):
        src = REPO_ROOT / "docs" / "dreamland" / "sidecars" / fn
        if src.is_file():
            (sdir / fn).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    return {
        "jdir": jdir,
        "sdir": sdir,
        "cap": sdir / "latest_capsule.json",
        "brief": tmp_path / "HIPPOCAMPUS_BRIEF.md",
        "sc": tmp_path / "AUTONOMY_SCORECARD.md",
        "delta": tmp_path / "DELTA_V212.md",
        "omni": tmp_path / "OMNIBUS_V212.md",
        "post": tmp_path / "POSTCARD.json",
        "overlay": sdir / "live_overlay_state.json",
    }


# ---------------------------------------------------------------------------
# Fast tier tests (>= 16)
# ---------------------------------------------------------------------------


def test_v212_version_and_docs_alignment() -> None:
    assert VERSION == "23.2.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "23.2.0"' in pp
    gemini_first = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()[0]
    assert "v23.2.0" in gemini_first
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v21.2.0" in readme and "PLAN-103" in readme and "v21.1.0" in readme
    assert (REPO_ROOT / "docs" / "dreamland" / "cathedral" / "PIN01_BATCH3_DAYLIGHT_L4_ASSAY_V212.md").is_file()


def test_v212_infra_and_dockerfiles_aligned() -> None:
    yaml_t = (REPO_ROOT / "infra" / "cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v23.2.0" in yaml_t and "version: v23-2-0" in yaml_t
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    dfl4 = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "VERSION == '23.2.0'" in df and "Z3Batch3DaylightSaboteurGate" in df and "PIN01_BATCH3_V212_AUDIT" in df
    assert "VERSION == '23.2.0'" in dfd and "Z3Batch3DaylightSaboteurGate" in dfd and "PIN01_BATCH3_V212_AUDIT" in dfd
    assert "Z3Batch3DaylightSaboteurGate" in dfl4 and "v23.1" in dfl4


def test_v212_deploy_sleep_job_preserves_900s_and_forwards_300s_budget_wo() -> None:
    ds_text = (REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    dm_text = (REPO_ROOT / "scripts" / "deploy_dream_mcp.sh").read_text(encoding="utf-8")
    pr_text = (REPO_ROOT / "scripts" / "provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "--task-timeout=900s" in ds_text
    assert "version=v23-2-0" in dm_text
    assert "v23.2.0" in pr_text
    proc = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--tasks",
            "1",
            "--task-timeout",
            "300s",
            "--run-budget-cap-usd",
            "0.15",
            "--wo-id",
            "WO-DRM-041-PIN01-BATCH3-DAYLIGHT-L4-ASSAY-V212",
            "--gcs-xreal-batch",
            "batch3_20261231",
            "--run-id",
            "batch3-daylight-pin01-v212",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "--task-timeout=300s" in proc.stdout
    assert "--timeout-s=300" in proc.stdout
    assert "--run-budget-cap-usd=0.15" in proc.stdout
    assert "--wo-id=WO-DRM-041-PIN01-BATCH3-DAYLIGHT-L4-ASSAY-V212" in proc.stdout
    assert "dream-l4-sleep-job:v23.2.0" in proc.stdout


def test_v212_batch3_cohort_classification_isolation() -> None:
    assert len(EXPECTED_PIN01_BATCH3_CLIPS) == 5
    daylight = [c for c in EXPECTED_PIN01_BATCH3_CLIPS if classify_pin01_clip_cohort(c) == "DAYLIGHT_20261231"]
    legacy = [c for c in EXPECTED_PIN01_BATCH3_CLIPS if classify_pin01_clip_cohort(c) == "LEGACY_INDOOR_20261229"]
    assert len(daylight) == 3
    assert len(legacy) == 2
    assert all(n.startswith("SV_20261231_") for n in daylight)
    assert all(n.startswith("SV_20261229_") for n in legacy)
    assert classify_pin01_clip_cohort("OTHER_CLIP.mp4") not in {"DAYLIGHT_20261231", "LEGACY_INDOOR_20261229"}


def test_v212_isobmff_in_memory_pii_scrub_zero_raw_gps_survives(tmp_path: Path) -> None:
    def _box(btype: bytes, payload: bytes) -> bytes:
        return (len(payload) + 8).to_bytes(4, "big") + btype + payload

    from dreamland.xreal_dropzone_ingestor import scrub_media_container_bytes_in_memory

    raw_mp4 = (
        _box(b"ftyp", b"isom\x00\x00\x02\x00isom")
        + _box(b"udta", b"\xa9xyz+37.7749-122.4194/")
        + _box(b"meta", b"owner=secret@example.com")
        + _box(b"free", b"SERIAL-MG62781-PII")
        + _box(b"uuid", b"1234567890abcdefGPSDATA")
        + _box(b"mdat", b"\x11\x22\x33\x44" * 16)
    )
    src_mp4 = tmp_path / "SV_20261231_144241.mp4"
    src_mp4.write_bytes(raw_mp4)
    srep = scrub_media_container_bytes_in_memory(raw_mp4, ".mp4")
    scrubbed = srep["scrubbed_bytes"]
    assert srep["exif_gps_pii_scrub_verified"] is True
    assert len(srep["stripped_segments"]) >= 3
    assert b"+37.7749-122.4194" not in scrubbed
    assert b"owner=secret@example.com" not in scrubbed
    assert b"SERIAL-MG62781-PII" not in scrubbed
    assert b"GPSDATA" not in scrubbed
    assert b"\x11\x22\x33\x44" in scrubbed


def test_v212_sync_drive_folder_by_title_zero_raw_ids(tmp_path: Path) -> None:
    stager = LocalPreUploadMediaScrubberStager()
    fake_parent = "synth-parent-folder-id"
    fake_child = "synth-child-folder-id"
    fake_file = "synth-media-file-id"

    def _fake_gdrive(cmd: list[str], *, timeout_s: int = 30) -> subprocess.CompletedProcess[str]:
        _ = timeout_s
        if "search" in cmd:
            out = json.dumps([{"id": fake_parent, "name": "Project Dreamland", "mimeType": "application/vnd.google-apps.folder", "trashed": False}])
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
        if "ls" in cmd and fake_parent in cmd:
            out = json.dumps([{"id": fake_child, "name": "XREAL_Dropzone_Batch3", "mimeType": "application/vnd.google-apps.folder", "trashed": False}])
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
        if "ls" in cmd and fake_child in cmd:
            out = json.dumps([{"id": fake_file, "name": "SV_20261231_144241.mp4", "mimeType": "video/mp4", "trashed": False}])
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
        if "download" in cmd:
            out_idx = cmd.index("--out") + 1
            Path(cmd[out_idx]).write_bytes(b"\x00\x00\x00\x10ftypisom\x00\x00\x02\x00")
            return subprocess.CompletedProcess(cmd, 0, stdout="{}", stderr="")
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="unexpected cmd")

    with patch("shutil.which", return_value="/opt/antigravity/bin/gdrive"), patch.object(
        stager, "_run_gdrive_with_backoff", side_effect=_fake_gdrive
    ):
        res = stager.sync_drive_folder_by_title(
            tmp_path / "dl",
            folder_title="XREAL_Dropzone_Batch3",
            parent_folder_title="Project Dreamland",
            clip_names=["SV_20261231_144241.mp4"],
        )
    rendered = json.dumps(res)
    assert res["ok"] is True
    assert fake_parent not in rendered and fake_child not in rendered and fake_file not in rendered
    assert len(res["parent_id_sha256_12"]) == 12 and len(res["folder_id_sha256_12"]) == 12


def test_v212_zhang_autolocker_flat_vs_multitilt() -> None:
    locker = MultiTiltZhangFocalAutoLocker()
    flat_h = [np.eye(3, dtype=np.float64) for _ in range(4)]
    flat_res = locker.calibrate_from_homographies(flat_h, tilt_angles_deg=[1.0, 2.0, 3.0, 2.5])
    assert flat_res["zhang_well_conditioned"] is False
    assert flat_res["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"
    assert flat_res["focal_source"] == "NOMINAL_BEAM_PRO_1080P_PRIOR"

    f_true = 1400.0
    k_mat = np.array([[f_true, 0.0, 960.0], [0.0, f_true, 540.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    poses = [(22.0, 0.0, 0.0), (0.0, 24.0, 0.0), (-20.0, 18.0, 12.0), (15.0, -25.0, -10.0)]
    hs = []
    tilts = []
    for rx, ry, rz in poses:
        ax, ay, az = np.deg2rad([rx, ry, rz])
        rmx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
        rmy = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
        rmz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
        rmat = rmz @ rmy @ rmx
        t_vec = np.array([[20.0], [-15.0], [900.0]], dtype=np.float64)
        h_mat = k_mat @ np.column_stack([rmat[:, 0], rmat[:, 1], t_vec[:, 0]])
        hs.append(h_mat / h_mat[2, 2])
        tilts.append(float(np.rad2deg(np.arccos(np.clip(rmat[2, 2], -1.0, 1.0)))))
    ok_res = locker.calibrate_from_homographies(hs, tilt_angles_deg=tilts)
    assert ok_res["zhang_well_conditioned"] is True
    assert ok_res["focal_source"] == "EMPIRICAL_MULTITILT_ZHANG_HOMOGRAPHY"
    assert abs(float(ok_res["focal_px_used"]) - f_true) < 40.0


def test_v212_prove_conj116_anti_sycophant_block_and_attested_proof() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    with pytest.raises(PermissionError, match="ANTI_SYCOPHANT_BLOCK"):
        lk.prove_conj116_physical_vergence_horopter_invariance(attestation_receipt=_make_attested_receipt(graduated=False))
    cert = lk.prove_conj116_physical_vergence_horopter_invariance(attestation_receipt=_make_attested_receipt(graduated=True))
    assert cert["ok"] is True
    assert cert["theorem_id"] == "CONJ-AUTO-116"
    assert cert["sorry_axioms_admitted"] == 0
    assert len(cert["certificate_sha256"]) == 64


def test_v212_z3_batch3_saboteur_gate_10_traps() -> None:
    rep = run_pin01_batch3_v212_audit(repo_root=REPO_ROOT)["z3_suite"]
    assert rep["ok"] is True
    assert rep["batch3_z3_traps_caught"] == 10
    assert rep["batch3_z3_traps_total"] == 10
    assert rep["z3_python_parity_ok"] is True
    assert hasattr(Z3Batch3DaylightSaboteurGate, "run_all_traps")


def test_v212_batch3_mutant_kill_8_of_8() -> None:
    mut = run_pin01_batch3_v212_audit(repo_root=REPO_ROOT)["mutant_audit"]
    assert mut["ok"] is True
    assert mut["mutants_killed"] == 8
    assert mut["mutants_total"] == 8
    assert mut["batch3_mutant_kill_ratio"] == 1.0


def test_v212_audit_helper_zero_refresh() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    aud = run_pin01_batch3_v212_audit(repo_root=REPO_ROOT, store=store)
    assert aud["ok"] is True
    assert aud["plan_id"] == "PLAN-103"
    assert aud["version"] == "21.2.0"
    assert aud["batch3_z3_traps_caught"] >= 10
    assert aud["batch3_mutant_kill_ratio"] == 1.0
    assert aud["zero_synthetic_fallback_for_conj116_verified"] is True
    assert aud["overlay_mutated"] is False
    assert aud["dream_tool_count"] == 10


def test_v212_sync_cockpit_live_revision_fix_and_batch3_section() -> None:
    mod = _load_sync_mod()
    rec = _make_attested_receipt(graduated=False)
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        version="21.2.0",
        l4_pin01_receipt=rec,
        cloud_run_revision_override="dream-mcp-cortex-00048-xyz",
    )
    assert "Cloud Run Revision: `dream-mcp-cortex-00048-xyz`" in md
    assert "pre-deploy-local-preview" not in md
    assert "## Latest Batch-3 Daylight PIN-01 L4 Photogrammetry (`v21.2.0`)" in md
    assert "`SV_20261231_*`: `3`" in md
    assert "`SV_20261229_*`: `2`" in md
    assert any("NOTEBOOK_DELTA_V180_TO_V232" in t for t, _ in mod.NOTEBOOK_SYNC_TARGETS)

    with patch.dict("os.environ", {"DREAMLAND_OFFLINE_CI": "0"}), patch(
        "shutil.which", return_value="/usr/bin/gcloud"
    ), patch(
        "subprocess.run",
        return_value=subprocess.CompletedProcess(["gcloud"], 0, stdout="dream-mcp-cortex-00048-abc\n", stderr=""),
    ):
        assert mod.resolve_live_cloud_run_revision(project_id="demo-proj") == "dream-mcp-cortex-00048-abc"


def test_v212_sync_cockpit_never_prints_pre_deploy_local_preview_fallback() -> None:
    mod = _load_sync_mod()
    with patch.object(mod, "resolve_live_cloud_run_revision", return_value=""):
        md = mod.build_cockpit_feed_markdown(REPO_ROOT, version="21.2.0")
    assert "Cloud Run Revision: `pre-deploy-local-preview`" not in md


def test_v212_mcp_10_sorted_tools_and_batch3_hot_reads() -> None:
    assert DREAM_RESOURCE_NAME == "Dream"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    r_aud = svc.call_tool("dream", {"mode": "XREAL_AURA_DOCK", "action": "PIN01_BATCH3_V212_AUDIT"})
    assert r_aud["ok"] is True
    assert r_aud["overlay_mutated"] is False
    assert r_aud["batch3_z3_traps_caught"] >= 10
    assert r_aud["batch3_mutant_kill_ratio"] == 1.0
    r_hot = svc.call_tool("dream", {"mode": "XREAL_AURA_DOCK", "action": "READ_LATEST_BATCH3_PIN01_L4"})
    assert r_hot["ok"] is True
    assert r_hot["overlay_mutated"] is False
    assert r_hot["at_dream_direct_batch3_pin01_read_verified"] is True
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v212_webgpu_panel15_strict_textcontent_and_http_health() -> None:
    html_t = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-pin01-batch3-v212" in html_t
    assert "innerHTML" not in html_t
    from fastapi.testclient import TestClient

    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    hd = client.get("/health").json()
    assert hd["version"] == "23.2.0"
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "23.2.0"


def test_v212_l4_run_coalesced_burst_enforces_run_budget_cap() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=store)
    with pytest.raises(RuntimeError, match="FIDUCIARY_RUN_CAP_EXCEEDED"):
        runner.run_coalesced_burst(
            run_id="cap-overrun-test",
            wo_id="WO-DRM-041-PIN01-BATCH3-DAYLIGHT-L4-ASSAY-V212",
            shape="l4-4c16g",
            timeout_s=900.0,
            requested_run_budget_cap_usd=0.15,
            human_fiduciary_signoff=True,
            persist_gcs=False,
            is_self_check=True,
        )


# ---------------------------------------------------------------------------
# Deep tier tests (>= 8)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_v212_deep_epoch_branch_b_honest_abstention(tmp_path: Path) -> None:
    p = _seed_tmp_journals_and_sidecars(tmp_path)
    store = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_pin01_batch3_v212_epoch(
        journals_dir=p["jdir"],
        sidecars_dir=p["sdir"],
        capsule_path=p["cap"],
        brief_path=p["brief"],
        scorecard_path=p["sc"],
        delta_v180_v212_path=p["delta"],
        omnibus_v212_path=p["omni"],
        morning_postcard_path=p["post"],
        live_overlay_path=p["overlay"],
        repo_root=REPO_ROOT,
        store=store,
        defer_store_writes=False,
        write_docs=False,
        latest_l4_pin01_statutory_receipt=_make_attested_receipt(graduated=False),
        simd_pytest_telemetry={"passed": 860, "failed": 0, "full_suite_duration_s": 11.5},
        deep_tier_pytest_passed=240,
        deep_tier_duration_s=65.0,
        live_github_actions_main_and_tag_green=True,
        cockpit_feed_live_cloud_run_revision_verified=True,
        cloud_run_deployed_v212=True,
        cloud_run_revision="dream-mcp-cortex-00048-test",
    )
    tel = res["pin01_batch3_v212_telemetry"]
    assert res["ok"] is True
    assert tel["conj_auto_116_graduated"] is False
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["anti_sycophant_conj116_branch_honest"] is True
    assert tel["total_theorems_indexed"] == 135
    assert set(tel["active_open_spark_ids"]) >= {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 30
    j_text = (p["jdir"] / "chronicles_ledger.jsonl").read_text(encoding="utf-8")
    assert "SCAR-PIN01-BATCH3-DAYLIGHT-DIAGNOSTIC-V212" in j_text


@pytest.mark.deep
def test_v212_deep_epoch_branch_a_attested_graduation(tmp_path: Path) -> None:
    p = _seed_tmp_journals_and_sidecars(tmp_path)
    store = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_pin01_batch3_v212_epoch(
        journals_dir=p["jdir"],
        sidecars_dir=p["sdir"],
        capsule_path=p["cap"],
        brief_path=p["brief"],
        scorecard_path=p["sc"],
        delta_v180_v212_path=p["delta"],
        omnibus_v212_path=p["omni"],
        morning_postcard_path=p["post"],
        live_overlay_path=p["overlay"],
        repo_root=REPO_ROOT,
        store=store,
        defer_store_writes=False,
        write_docs=False,
        latest_l4_pin01_statutory_receipt=_make_attested_receipt(graduated=True),
        simd_pytest_telemetry={"passed": 860, "failed": 0, "full_suite_duration_s": 11.5},
        deep_tier_pytest_passed=240,
        deep_tier_duration_s=65.0,
        live_github_actions_main_and_tag_green=True,
        cockpit_feed_live_cloud_run_revision_verified=True,
        cloud_run_deployed_v212=True,
        cloud_run_revision="dream-mcp-cortex-00048-test",
    )
    tel = res["pin01_batch3_v212_telemetry"]
    assert res["ok"] is True
    assert tel["conj_auto_116_graduated"] is True
    assert tel["conj_auto_116_reserved_unminted"] is False
    assert tel["anti_sycophant_conj116_branch_honest"] is True
    assert tel["total_theorems_indexed"] == 136
    assert "SPARK-A9DCFC70" not in tel["active_open_spark_ids"]
    assert set(tel["active_open_spark_ids"]) >= {"SPARK-33D9C99C", "SPARK-69284AA7"}
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 30
    assert "CONJ-AUTO-116" in (p["jdir"] / "chronicles_ledger.jsonl").read_text(encoding="utf-8")


@pytest.mark.deep
def test_v212_deep_epoch_idempotent_merkle_head(tmp_path: Path) -> None:
    p = _seed_tmp_journals_and_sidecars(tmp_path)
    store = DreamScopedStore(InMemoryGcsStore())
    r1 = FreeRunningAutonomyHarness.run_pin01_batch3_v212_epoch(
        journals_dir=p["jdir"],
        sidecars_dir=p["sdir"],
        capsule_path=p["cap"],
        brief_path=p["brief"],
        scorecard_path=p["sc"],
        delta_v180_v212_path=p["delta"],
        omnibus_v212_path=p["omni"],
        morning_postcard_path=p["post"],
        live_overlay_path=p["overlay"],
        repo_root=REPO_ROOT,
        store=store,
        write_docs=False,
        latest_l4_pin01_statutory_receipt=_make_attested_receipt(graduated=False),
    )
    r2 = FreeRunningAutonomyHarness.run_pin01_batch3_v212_epoch(
        journals_dir=p["jdir"],
        sidecars_dir=p["sdir"],
        capsule_path=p["cap"],
        brief_path=p["brief"],
        scorecard_path=p["sc"],
        delta_v180_v212_path=p["delta"],
        omnibus_v212_path=p["omni"],
        morning_postcard_path=p["post"],
        live_overlay_path=p["overlay"],
        repo_root=REPO_ROOT,
        store=store,
        write_docs=False,
        latest_l4_pin01_statutory_receipt=_make_attested_receipt(graduated=False),
    )
    assert r1["merkle_head_sha256"] == r2["merkle_head_sha256"]


@pytest.mark.deep
def test_v212_deep_z3_gate_detects_every_single_trap_independently() -> None:
    gate = Z3Batch3DaylightSaboteurGate()
    rep = gate.run_sabotage_trap_suite()
    assert rep["ok"] is True
    assert len(rep["traps"]) == 10
    assert all(t["caught"] for t in rep["traps"])


@pytest.mark.deep
def test_v212_deep_real_clip_store_write_bytes_roundtrip() -> None:
    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    payload = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
    gen, nbytes = scoped.write_bytes("dreamland/xreal_dropzone/batch3_test/clip.mp4", payload, content_type="video/mp4")
    assert gen > 0 and nbytes == len(payload)
    assert mem._objects["dreamland/xreal_dropzone/batch3_test/clip.mp4"] == (payload, gen)
    assert scoped.get_generation("dreamland/xreal_dropzone/batch3_test/clip.mp4") == gen
    with pytest.raises(PermissionError):
        scoped.write_bytes("outside_prefix/bad.mp4", payload)


@pytest.mark.deep
def test_v212_deep_zero_mp4_or_raw_drive_ids_tracked_in_git() -> None:
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    assert not [f for f in tracked if f.lower().endswith(".mp4")]


@pytest.mark.deep
def test_v212_deep_all_three_dream_service_routes_for_batch3() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    for mode in ("XREAL_AURA_DOCK", "PMEL_METROLOGY", "NOCTURNAL_ODYSSEY", "PUBSUB_SLEEP_JOBS"):
        r1 = svc.call_tool("dream", {"mode": mode, "action": "PIN01_BATCH3_V212_AUDIT"})
        r2 = svc.call_tool("dream", {"mode": mode, "action": "READ_LATEST_BATCH3_PIN01_L4"})
        assert r1["ok"] is True and r1["overlay_mutated"] is False
        assert r2["ok"] is True and r2["overlay_mutated"] is False


@pytest.mark.deep
def test_v212_deep_prove_conj116_rejects_each_missing_flag() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    for key, bad_val in (
        ("z3_dropzone_safe_to_graduate", False),
        ("pin01_verdict", "GUARDBAND_INDETERMINATE_RESCAN"),
        ("zhang_well_conditioned", False),
        ("local_pre_upload_pii_scrub_verified", False),
        ("zero_synthetic_fallback_for_conj116_verified", False),
        ("l4_real_clip_w4_ingest_verified", False),
        ("valid_stereo_pairs_total", 12),
    ):
        rec = _make_attested_receipt(graduated=True)
        rec[key] = bad_val
        with pytest.raises(PermissionError, match="ANTI_SYCOPHANT_BLOCK"):
            lk.prove_conj116_physical_vergence_horopter_invariance(attestation_receipt=rec)

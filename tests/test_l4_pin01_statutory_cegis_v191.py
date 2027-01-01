"""Project Dreamland v19.1.0 — Cloud L4 Real-Clip PIN-01 & 5-Rule Statutory ADA/IBC CEGIS Tests (PLAN-96)."""

from __future__ import annotations

import importlib.util
import json
import math
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.dream_bus import DreamWorkOrderBus, MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
from dreamland.l4_pin01_statutory_cegis import (
    CANONICAL_STATUTORY_RULES,
    LocalPreUploadMediaScrubberStager,
    StatutoryGeometricCEGISBridge,
    Z3StatutoryPhotogrammetryGate,
    run_statutory_cegis_mutant_kill_audit,
)
from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), btype) + payload


def _make_gps_mp4(gps_ascii: bytes = b"+37.7749-122.4194/SN987654") -> bytes:
    return (
        _make_box(b"ftyp", b"isom\x00\x00\x02\x00isom")
        + _make_box(
            b"moov",
            _make_box(b"meta", gps_ascii)
            + _make_box(b"udta", _make_box(b"\xa9xyz", b"+37.7749-122.4194/")),
        )
        + _make_box(b"mdat", b"\x11\x22\x33\x44" * 16)
    )


def _make_raw_sbs_gps_mp4(
    width: int = 64,
    height: int = 32,
    n_frames: int = 2,
    gps_ascii: bytes = b"+37.7749-122.4194/SN987654",
) -> bytes:
    """Minimal valid ISOBMFF raw-grayscale MP4 with GPS metadata atoms."""
    frame_sz = width * height
    frames_bytes = bytes((i * 37 + j * 13) % 256 for i in range(n_frames) for j in range(frame_sz))
    ftyp = _make_box(b"ftyp", b"isom\x00\x00\x02\x00isom")
    entry = struct.pack(">I4s", 40, b"raw ") + (b"\x00" * 24) + struct.pack(">HH", width, height) + (b"\x00" * 4)
    stsd = _make_box(b"stsd", b"\x00\x00\x00\x00" + struct.pack(">I", 1) + entry)
    stsz = _make_box(b"stsz", b"\x00\x00\x00\x00" + struct.pack(">II", frame_sz, n_frames))

    def _build_moov(offsets: list[int]) -> bytes:
        stco = _make_box(
            b"stco",
            b"\x00\x00\x00\x00" + struct.pack(">I", len(offsets)) + struct.pack(f">{len(offsets)}I", *offsets),
        )
        stbl = _make_box(b"stbl", stsd + stsz + stco)
        trak = _make_box(b"trak", _make_box(b"mdia", _make_box(b"minf", stbl)))
        return _make_box(
            b"moov",
            _make_box(b"meta", gps_ascii)
            + _make_box(b"udta", _make_box(b"\xa9xyz", b"+37.7749-122.4194/"))
            + trak,
        )

    placeholder = _build_moov([0] * n_frames)
    mdat_payload_off = len(ftyp) + len(placeholder) + 8
    moov = _build_moov([mdat_payload_off + i * frame_sz for i in range(n_frames)])
    return ftyp + moov + _make_box(b"mdat", frames_bytes)


def _load_drive_feed_mod() -> Any:
    spec = importlib.util.spec_from_file_location(
        "_sync_cockpit_drive_feed_v191_test",
        str(REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py"),
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_v191_version_pyproject_and_ten_sorted_tools() -> None:
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert VERSION == "22.0.0"
    assert 'version = "22.0.0"' in pp
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert 180 <= len((REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()) <= 300


def test_v191_local_pre_upload_isobmff_exif_gps_scrub_and_hash_roundtrip(tmp_path: Path) -> None:
    src = tmp_path / "src_drop"
    dst = tmp_path / "dst_dl"
    src.mkdir()
    raw_mp4 = _make_gps_mp4()
    (src / "SV_20261229_195818.mp4").write_bytes(raw_mp4)

    mem_store = DreamScopedStore(InMemoryGcsStore())
    stager = LocalPreUploadMediaScrubberStager()
    staged = stager.scrub_and_stage_batch(
        src,
        batch_id="batch_unit_test_v191",
        store=mem_store,
        apply_upload=True,
    )
    assert staged["ok"] is True
    assert staged["clip_count"] == 1
    assert staged["local_pre_upload_pii_scrub_verified"] is True
    clip_entry = staged["clips"][0]
    assert int(clip_entry["stripped_count"]) >= 1
    assert int(clip_entry["scrubbed_size_bytes"]) <= int(clip_entry["raw_size_bytes"])

    # Verify downloaded staged bytes match SHA-256 + BLAKE3 and contain zero GPS markers
    dl = stager.download_staged_gcs_batch("batch_unit_test_v191", dst, store=mem_store)
    assert dl["ok"] is True
    assert dl["clip_count"] == 1
    assert dl["local_pre_upload_pii_scrub_verified"] is True
    dl_bytes = Path(dl["verified_paths"][0]).read_bytes()
    assert b"37.7749" not in dl_bytes
    assert b"\xa9xyz" not in dl_bytes
    assert b"SN987654" not in dl_bytes


def test_v191_five_canonical_ada_ibc_rules_correlated_gum_vs_naive_diagonal(
    readonly_l4_pin01_cegis_v191_audit: dict[str, Any],
) -> None:
    assert readonly_l4_pin01_cegis_v191_audit["ok"] is True
    assert readonly_l4_pin01_cegis_v191_audit["statutory_five_rules_correlated_gum_verified"] is True
    suite = readonly_l4_pin01_cegis_v191_audit["statutory_suite"]
    assert suite["rules_evaluated_count"] == 5
    seen_ids = {r["rule_id"] for r in suite["rules"]}
    assert seen_ids == set(CANONICAL_STATUTORY_RULES.keys())
    by_id = {r["rule_id"]: r for r in suite["rules"]}
    # Correlated covariance J*Sigma*J^T strictly exceeds naive diagonal u_c on coupled slope rule
    r1 = by_id["ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12"]
    assert r1["correlated_covariance_applied"] is True
    assert r1["jacobian_verified"] is True
    assert float(r1["u_c_correlated_mm"]) > float(r1["u_c_naive_diagonal_mm"])


def test_v191_asme_b89731_guardband_abstention_and_cegis_active_rescan() -> None:
    bridge = StatutoryGeometricCEGISBridge()
    ev = bridge.evaluate_rule(
        "ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12",
        primary_mm=1240.0,
        secondary_mm=100.0,
        standoff_z_mm=1550.0,
        baseline_b_eff_mm=50.0,
        k_frames=32,
        sigma_d_frame_px=0.25,
        f_rel_half_width=0.10,
        u_d_inf_px=0.08,
        synthesize_rescan=True,
    )
    assert ev["decision"] == "GUARDBAND_INDETERMINATE_RESCAN"
    rx = ev["cegis_rescan_prescription"]
    assert rx["cegis_verified"] is True
    assert rx["solver_backend"] in {"z3_cegis", "exact_fraction_cegis"}
    assert float(rx["u95_to_margin_ratio"]) <= 0.80
    assert float(rx["verified_p_flip"]) <= 0.01
    assert float(rx["verified_u95_mm"]) < float(ev["u_95_mm"])


def test_v191_z3_statutory_photogrammetry_gate_9_traps_and_100pct_parity() -> None:
    res = Z3StatutoryPhotogrammetryGate().run_sabotage_trap_suite()
    assert res["ok"] is True
    assert int(res["statutory_z3_traps_caught"]) >= 8
    assert int(res["statutory_z3_traps_total"]) == 9
    assert res["z3_python_parity_100pct"] is True


def test_v191_statutory_cegis_mutant_kill_ratio_is_unity() -> None:
    res = run_statutory_cegis_mutant_kill_audit()
    assert res["ok"] is True
    assert int(res["mutants_killed"]) == int(res["mutants_total"]) == 8
    assert float(res["statutory_mutant_kill_ratio"]) == 1.0


def test_v191_pmel_metrology_lazy_reexports() -> None:
    import dreamland.pmel_metrology as pm

    assert len(pm.CANONICAL_STATUTORY_RULES) == 5
    assert pm.StatutoryGeometricCEGISBridge is StatutoryGeometricCEGISBridge
    assert pm.Z3StatutoryPhotogrammetryGate is Z3StatutoryPhotogrammetryGate


def test_v191_dream_bus_pin01_receipt_roundtrip_and_24kb_cap() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    sample = {
        "schema": "dreamland.lab_nerve.latest_l4_pin01_statutory_receipt.v191",
        "run_id": "PIN01-UNIT-001",
        "batch_id": "batch1_20261229",
        "real_clips_ingested_count": 6,
        "valid_stereo_pairs_total": 0,
        "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
        "conj_auto_116_reserved_unminted": True,
        "statutory_z3_traps_caught": 9,
        "statutory_mutant_kill_ratio": 1.0,
    }
    wr = bus.write_l4_pin01_statutory_receipt(sample, local_path=None)
    assert wr["ok"] is True
    assert int(wr["receipt_bytes"]) <= MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES
    doc, gen = bus.read_latest_l4_pin01_statutory_receipt(local_fallback_path=None)
    assert doc is not None and gen > 0
    assert doc["run_id"] == "PIN01-UNIT-001"
    assert doc["conj_auto_116_reserved_unminted"] is True

    # Status summary surfaces the receipt without mutating overlay
    st = bus.status_summary()
    assert st["latest_l4_pin01_statutory_generation"] == gen
    assert st["latest_l4_pin01_statutory_receipt"]["batch_id"] == "batch1_20261229"


def test_v191_at_dream_zero_refresh_routes_across_modes_no_overlay_mutation() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    bus.write_l4_pin01_statutory_receipt(
        {
            "run_id": "PIN01-HOTREAD-01",
            "batch_id": "batch1_20261229",
            "real_clips_ingested_count": 6,
            "valid_stereo_pairs_total": 12,
            "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
            "conj_auto_116_reserved_unminted": True,
        },
        local_path=None,
    )
    svc = DreamMcpService(store)
    for mode, act in (
        ("XREAL_AURA_DOCK", "READ_LATEST_PIN01_L4"),
        ("PUBSUB_SLEEP_JOBS", "READ_LATEST_PIN01_L4"),
        ("PMEL_METROLOGY", "STATUTORY_CEGIS_AUDIT"),
        ("NOCTURNAL_ODYSSEY", "STATUTORY_CEGIS_AUDIT"),
    ):
        res = svc.call_tool("dream", {"mode": mode, "action": act})
        assert res["ok"] is True
        assert res["mode"] == mode
        assert res["overlay_mutated"] is False
        assert res["conj_auto_116_reserved_unminted"] is True
        assert res["dream_tool_count"] == 10
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v191_health_console_and_observatory_panel8_strict_textcontent() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=store)
    client = TestClient(app)
    hr = client.get("/health")
    assert hr.status_code == 200
    hd = hr.json()
    assert hd["version"] == "22.0.0"
    assert hd["l4_pin01_cegis_v191_ready"] is True
    assert hd["l4_pin01_cegis_v191_telemetry"]["plan_id"] == "PLAN-96"
    assert hd["l4_pin01_cegis_v191_telemetry"]["dream_tool_count"] == 10
    assert hd["l4_pin01_cegis_v191_telemetry"]["conj_auto_116_reserved_unminted"] is True

    cr = client.get("/console")
    assert cr.status_code == 200
    assert "l4-pin01-cegis-v191-badge" in cr.text
    assert "l4-pin01-cegis-v191-card" in cr.text

    obs_html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-pin01-statutory-cegis" in obs_html
    assert "pin01-cegis-kv" in obs_html
    assert "innerHTML" not in obs_html


def test_v191_cli_pin01_l4_and_stage_script_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as cli_main

    src = tmp_path / "drop"
    src.mkdir()
    (src / "SV_20261229_195818.mp4").write_bytes(_make_gps_mp4())

    spec = importlib.util.spec_from_file_location(
        "_stage_xreal_batch_v191_test",
        str(REPO_ROOT / "scripts" / "stage_xreal_batch_to_gcs.py"),
    )
    assert spec is not None and spec.loader is not None
    stage_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stage_mod)

    rc1 = stage_mod.main(
        [
            "--source-dir",
            str(src),
            "--batch-id",
            "batch_dryrun_test",
            "--json",
        ]
    )
    out1 = capsys.readouterr().out
    assert rc1 == 0
    d1 = json.loads(out1)
    assert d1["ok"] is True
    assert d1["uploaded_to_gcs"] is False
    assert d1["local_pre_upload_pii_scrub_verified"] is True

    rc2 = cli_main(["pin01-l4", "--action", "statutory-audit", "--json"])
    out2 = capsys.readouterr().out
    assert rc2 == 0
    d2 = json.loads(out2)
    assert d2["ok"] is True
    assert d2["statutory_z3_traps_caught"] == 9


def test_v191_drive_feed_includes_pin01_section_and_zero_raw_ids() -> None:
    mod = _load_drive_feed_mod()
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        l4_pin01_receipt={
            "batch_id": "batch1_20261229",
            "real_clips_ingested_count": 6,
            "valid_stereo_pairs_total": 0,
            "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
            "statutory_z3_traps_caught": 9,
        },
    )
    assert "Latest Cloud L4 Real-Clip PIN-01" in md
    assert "batch1_20261229" in md
    assert "GUARDBAND_INDETERMINATE_RESCAN" in md
    assert "1z" not in md  # sanity against hardcoded Drive ID prefixes


def test_v191_deploy_sleep_job_script_forwards_gcs_xreal_batch() -> None:
    proc = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--gcs-xreal-batch",
            "batch1_20261229",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "--gcs-xreal-batch=batch1_20261229" in proc.stdout
    assert "dream-l4-sleep-job:v22.0.0" in proc.stdout


@pytest.mark.deep
def test_v191_deep_w4_real_clip_pipeline_and_two_phase_escrow_isolation(tmp_path: Path) -> None:
    src = tmp_path / "clips"
    src.mkdir()
    (src / "SV_20261229_195818.mp4").write_bytes(_make_raw_sbs_gps_mp4())
    store = DreamScopedStore(InMemoryGcsStore())
    stager = LocalPreUploadMediaScrubberStager()
    stager.scrub_and_stage_batch(src, batch_id="batch_deep_v191", store=store, apply_upload=True)

    gov = Tier2L4BudgetGovernor(store=store)
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=store, governor=gov)
    burst = runner.run_coalesced_burst(
        run_id="TIER2-DEEP-PIN01-V191",
        wo_id="WO-DRM-034-L4-REAL-CLIP-PIN01-STATUTORY-CEGIS-V191",
        shape="cpu-free",
        scale="smoke",
        gcs_xreal_batch="batch_deep_v191",
        persist_gcs=True,
        is_self_check=True,
        local_receipt_path=None,
        local_pin01_receipt_path=None,
    )
    assert burst["ok"] is True
    assert burst["conj_auto_116_reserved_unminted"] is True
    assert burst["workloads"]["w4_full_sbs_stereo_zncc"]["real_clip_mode"] is True
    assert burst["workloads"]["w4_full_sbs_stereo_zncc"]["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"
    p_doc, p_gen = DreamWorkOrderBus(store).read_latest_l4_pin01_statutory_receipt(local_fallback_path=None)
    assert p_doc is not None and p_gen > 0
    assert int(p_doc["receipt_bytes"]) <= MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES


@pytest.mark.deep
def test_v191_deep_monte_carlo_correlated_jacobian_vs_p_flip() -> None:
    bridge = StatutoryGeometricCEGISBridge()
    ev = bridge.evaluate_rule(
        "ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12",
        primary_mm=1240.0,
        secondary_mm=100.0,
        standoff_z_mm=1550.0,
        baseline_b_eff_mm=50.0,
        k_frames=32,
        rho_ab=0.55,
        synthesize_rescan=False,
    )
    # Correlated covariance strictly inflates uncertainty over naive diagonal on positive rho_ab
    assert float(ev["u_c_correlated_mm"]) > float(ev["u_c_naive_diagonal_mm"])
    u_c = float(ev["u_c_correlated_mm"])
    margin = float(ev["margin_mm"])
    rng = np.random.default_rng(1910)
    draws = rng.normal(loc=margin, scale=u_c, size=20_000)
    mc_p_flip = float(np.mean(draws < 0.0)) if margin >= 0 else float(np.mean(draws > 0.0))
    assert math.isclose(mc_p_flip, float(ev["p_flip"]), abs_tol=0.02)


@pytest.mark.deep
def test_v191_deep_cegis_multi_margin_optimality_sweep() -> None:
    bridge = StatutoryGeometricCEGISBridge()
    for primary_mm in (1228.0, 1240.0, 1265.0):
        rx = bridge.synthesize_cegis_rescan_prescription(
            rule_id="ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12",
            primary_mm=primary_mm,
            secondary_mm=100.0,
        )
        assert rx["cegis_verified"] is True
        assert float(rx["u95_to_margin_ratio"]) <= 0.80
        assert float(rx["verified_p_flip"]) <= 0.01


@pytest.mark.deep
def test_v191_deep_z3_gate_blocks_every_sabotage_variant() -> None:
    gate = Z3StatutoryPhotogrammetryGate()
    base = dict(gate.CANONICAL_SAFE_STATE)
    assert gate.verify_state(base)["safe"] is True
    for mut in (
        {"decision_code": 1, "abs_margin_um": 1000, "u95_um": 5000},
        {"correlated_jacobian_applied": False},
        {"gcs_gps_pii_remaining": 1},
        {"synthetic_pin01_injected": True},
        {"f_px_calibrated": False, "f_type_b_half_width_bp": 50},
        {"tf32_enabled": True},
        {"l4_escrow_reserved": False},
        {"statutory_citation_registered": False},
        {"cegis_needed": True, "cegis_u95_to_margin_bp": 9500},
    ):
        bad = {**base, **mut}
        chk = gate.verify_state(bad)
        assert chk["safe"] is False, mut
        assert chk["z3_python_parity"] is True, mut


@pytest.mark.deep
def test_v191_deep_epoch_23_predicates_and_notebook_delta(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
    delta_p = tmp_path / "delta.md"
    omni_p = tmp_path / "omni.md"
    res = FreeRunningAutonomyHarness.run_l4_pin01_cegis_v191_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=tmp_path / "cap.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "sc.md",
        delta_v180_v191_path=delta_p,
        omnibus_v191_path=omni_p,
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        actual_spend_executed_usd=0.05,
        notebook_delta_and_drive_sync_verified=True,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v191=True,
        l4_real_clip_w4_ingest_verified=True,
        pin01_real_clips_ingested_count=6,
        simd_pytest_telemetry={"full_suite_duration_s": 12.1, "passed": 701, "failed": 0},
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["l4_pin01_cegis_v191_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert delta_p.is_file() and "PLAN-96" in delta_p.read_text(encoding="utf-8")
    assert omni_p.is_file() and "v19.1.0" in omni_p.read_text(encoding="utf-8")

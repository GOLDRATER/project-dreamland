"""Project Dreamland v15.0 — XREAL 3-Profile USB/ADB Dock, ZNCC Stereo & Autonomous Daydream Tests.

Fast tier (19 unit tests, < 0.5s total) + Deep tier (6 @pytest.mark.deep tests).
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import FreeRunningAutonomyHarness
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cli import main as cli_main
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.daydream_engine import (
    AGENDA_ORIGIN_DAYDREAM,
    AutonomousDaydreamEngine,
    refute_daydream_pre_embodiment_mirages,
)
from dreamland.embodied_io import audit_hw_docs_pii_and_firewall
from dreamland.journals import CognitiveJournalEngine
from dreamland.sovereign_play import (
    CLOSED_SPARK_STATUSES,
    assimilate_live_overlay_into_journals,
    drain_and_reanchor_overlay_doc,
)
from dreamland.xreal_aura_dock import (
    SE3HandEyeAndClockSkewCalibrator,
    XRealAuraDock,
    XRealBundleProfileRegistry,
    ZNCCSubpixelStereoMatcher,
    rodrigues_so3,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_KEY = "test-master-key-dreamland-v15-0000000000"
OWNER_PASSCODE = "test-owner-passcode-v15"


def _write_journal_prefix(dst_jdir: Path, count: int) -> Path:
    dst_jdir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs/dreamland/journals/chronicles_ledger.jsonl"
    lines = src.read_text(encoding="utf-8").splitlines()[:count]
    (dst_jdir / "chronicles_ledger.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dst_jdir


def _sample_v150_overlay_seed() -> dict[str, Any]:
    return {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "base_entry_offset": 542,
        "merkle_head_sha256": "8de6f34fdb54443cb735bb43ab559dc0eaf60445a67c0f51928249672cba2b37",
        "chronicle_entries": [
            {
                "entry_id": "JRN-0543",
                "volume_id": "VOL-V_MEDITATIONS",
                "title": "XREAL Aura + Beam Pro + Eye 3-Profile USB 3.1/ADB Optical-Inertial Hardware Readiness",
                "body_markdown": (
                    "Documented three Taint-3 USB/ADB ingress profiles for XREAL Aura compute puck, "
                    "Beam Pro 50.0 mm dual-50 MP SBS stereo + IMU, and XREAL Eye X7011 probe."
                ),
                "entry_sha256": "e18359237e9ce2c1c0c330dc224b5cae62093aceeb34d3497ea039eed1eac7d5",
            },
            {
                "entry_id": "JRN-0544",
                "volume_id": "VOL-I_NOTIONS",
                "title": "SE(3) Hand-Eye Trace/Commutator Co-Motion Gate & Bidirectional Inter-USB Clock-Skew Algebra",
                "body_markdown": (
                    "Derived tr(R_A) == tr(R_B), R_A @ R_X == R_X @ R_B Kronecker hand-eye calibration "
                    "plus bidirectional motion-reversal cancellation of static lever-arm phase bias."
                ),
                "entry_sha256": "faa50a843fb5b5bf853e507fa764e8e4f88e555852bb3fe855b99276c42f41cd",
            },
        ],
        "sparks": [
            {
                "spark_id": "SPARK-33D9C99C",
                "title": "GATE-2026-12-27: Submit 0-USD Hardware Seeding & Evaluation Applications",
                "epistemic_kind": "PENDING_EMPIRICAL_QUERY",
                "content": "Sunday 2026-12-27 0-USD hardware gate — keep OPEN until receipts confirmed.",
                "non_utilitarian_play": False,
                "sha12": "33d9c99c152f",
                "status": "INCUBATING",
            },
            {
                "spark_id": "SPARK-A9DCFC70",
                "title": "PEQ-XREAL-AURA-BEAMPRO-SE3-HANDEYE-AND-CLOCK-SKEW-CALIBRATION",
                "epistemic_kind": "PENDING_EMPIRICAL_QUERY",
                "content": "Pending physical XREAL USB connection for attested SE(3) & clock-skew calibration.",
                "non_utilitarian_play": False,
                "sha12": "a9dcfc70709d",
                "status": "INCUBATING",
            },
        ],
        "horizon_plans": [],
        "overlay_memories": [],
        "drained_entry_shas": [],
    }


@pytest.fixture(scope="module")
def _v150_shared_runtime() -> tuple[DreamScopedStore, AtDreamSovereignEngine, TestClient]:
    mem_store = DreamScopedStore(InMemoryGcsStore())
    mem_store.write_json("dreamland/live_overlay/overlay_state.json", _sample_v150_overlay_seed())
    eng = AtDreamSovereignEngine(store=mem_store, repo_root=REPO_ROOT)
    app = create_dream_app(
        store=mem_store,
        engine=eng,
        auth_settings=AuthSettings(
            master_key=MASTER_KEY,
            owner_passcode=OWNER_PASSCODE,
        ),
    )
    client = TestClient(app)
    return mem_store, eng, client


# ---------------------------------------------------------------------------
# Fast Tier (19 ultra-fast unit tests -> >= 374 fast tests in <= 15.0s)
# ---------------------------------------------------------------------------


def test_v150_version_ten_tools_gemini_budget_and_zero_gra_coupling() -> None:
    assert VERSION == "15.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300
    forbidden = "gra_" + "ops_mcp"
    for p in (
        REPO_ROOT / "src/dreamland/xreal_aura_dock.py",
        REPO_ROOT / "src/dreamland/daydream_engine.py",
    ):
        assert forbidden not in p.read_text(encoding="utf-8")
    man = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    assert len(strict_json_dumps(man).encode("utf-8")) <= 8192


def test_xreal_3profile_registry_taint3_and_biba_isolation() -> None:
    reg = XRealBundleProfileRegistry()
    audit = reg.audit_bundle_profiles()
    assert audit["xreal_3profile_dock_verified"] is True
    assert audit["profile_count"] == 3
    assert audit["all_taint3_enforced"] is True
    assert set(audit["profile_ids"]) == {
        "AURA_COMPUTE_PUCK_ADB",
        "BEAM_PRO_50MM_DUAL50MP_ADB",
        "XREAL_EYE_X7011_PROBE",
    }
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    staged = reg.stage_taint3_frame(
        mk,
        profile_id="AURA_COMPUTE_PUCK_ADB",
        slot_key="unit_vio",
        payload={"vio_qw": 1.0, "mic_4ch_ready": True},
    )
    assert staged["taint_level"] == int(TaintLevel.UNTRUSTED_WEB)
    assert staged["namespace"].startswith("sensory.raw.xreal.aura.")
    assert staged["biba_blocked_direct_core_write"] is True


def test_zncc_2d_parabolic_subpixel_beats_integer_on_raytraced_pairs() -> None:
    matcher = ZNCCSubpixelStereoMatcher(patch_radius=3, max_disparity=36, vertical_search_radius=2)
    rng = np.random.default_rng(20261501)
    int_errs: list[float] = []
    sub_errs: list[float] = []
    for z_m in (1.43, 2.17, 3.31):
        left, right, d_true = matcher.raytrace_synthetic_sbs_pair(
            z_m=z_m,
            baseline_mm=50.0,
            focal_px=640.0,
            noise_std=0.004,
            epipolar_dy_px=0.0,
            rng=rng,
        )
        m = matcher.match_point(left, right, cx=52, cy=9)
        int_errs.append(float(m["disp_int_px"]) - d_true)
        sub_errs.append(float(m["disp_subpixel_px"]) - d_true)
        assert float(m["peak_zncc"]) > 0.95
    int_rmse = math.sqrt(sum(e * e for e in int_errs) / len(int_errs))
    sub_rmse = math.sqrt(sum(e * e for e in sub_errs) / len(sub_errs))
    assert sub_rmse < 0.08
    assert sub_rmse < int_rmse


def test_epipolar_vertical_rectification_audit_pass_and_fail() -> None:
    matcher = ZNCCSubpixelStereoMatcher()
    ok_audit = matcher.audit_epipolar_rectification(
        [{"epipolar_dy_px": 0.0}, {"epipolar_dy_px": 0.25}],
        max_allowed_dy_px=0.5,
    )
    assert ok_audit["epipolar_rectified_ok"] is True
    assert ok_audit["max_abs_epipolar_dy_px"] == 0.25

    bad_audit = matcher.audit_epipolar_rectification(
        [{"epipolar_dy_px": 0.0}, {"epipolar_dy_px": 2.0}],
        max_allowed_dy_px=0.5,
    )
    assert bad_audit["epipolar_rectified_ok"] is False
    assert bad_audit["max_abs_epipolar_dy_px"] == 2.0


def test_radial_brown_conrady_vs_pinhole_diagnostic() -> None:
    matcher = ZNCCSubpixelStereoMatcher()
    r2 = np.linspace(0.05, 0.95, 12)
    u_id = np.linspace(40.0, 260.0, 12)
    rng = np.random.default_rng(20261502)

    clean = matcher.diagnose_radial_distortion_vs_pinhole(r2, u_id, u_id + rng.normal(0.0, 0.05, size=12))
    assert clean["radial_model_preferred"] is False
    assert clean["recommended_model"] == "IDEAL_PINHOLE"

    barrel = matcher.diagnose_radial_distortion_vs_pinhole(
        r2,
        u_id,
        u_id * (1.0 - 0.12 * r2) + rng.normal(0.0, 0.05, size=12),
    )
    assert barrel["radial_model_preferred"] is True
    assert barrel["recommended_model"] == "BROWN_CONRADY_RADIAL"
    assert abs(float(barrel["k1_radial_est"]) + 0.12) < 0.01


def test_se3_hand_eye_kronecker_solver_and_trace_commutator_gate() -> None:
    cal = SE3HandEyeAndClockSkewCalibrator()
    r_x = rodrigues_so3([0.25, -0.70, 0.67], 0.42)
    r_a = [
        rodrigues_so3([1.0, 0.15, -0.20], 0.55),
        rodrigues_so3([-0.20, 1.0, 0.35], 0.78),
        rodrigues_so3([0.30, -0.40, 1.0], 0.63),
    ]
    r_b = [r_x.T @ ra @ r_x for ra in r_a]
    ok = cal.verify_comotion_and_solve_hand_eye(r_a, r_b, r_x_expected=r_x)
    assert ok["hand_eye_verified"] is True
    assert ok["trace_gate_passed"] is True
    assert float(ok["commutator_fro_err"]) < 1e-10
    assert float(ok["r_x_recovery_fro_err"]) < 1e-10

    r_b_bad = [rodrigues_so3([0.0, 0.0, 1.0], 1.45), r_b[1], r_b[2]]
    bad = cal.verify_comotion_and_solve_hand_eye(r_a, r_b_bad)
    assert bad["trace_gate_passed"] is False
    assert bad["hand_eye_verified"] is False


def test_bidirectional_clock_skew_cancels_static_bias_vs_unidirectional() -> None:
    cal = SE3HandEyeAndClockSkewCalibrator()
    rng = np.random.default_rng(20261503)
    true_dt = 0.0125
    static_bias = 0.185
    omegas = np.linspace(0.6, 2.4, 16)
    phi_fwd = static_bias + omegas * true_dt + rng.normal(0.0, 0.0002, size=16)
    phi_rev = static_bias - omegas * true_dt + rng.normal(0.0, 0.0002, size=16)
    out = cal.estimate_bidirectional_clock_skew(
        omega_rad_s=omegas,
        phi_fwd_rad=phi_fwd,
        phi_rev_rad=phi_rev,
        true_delta_t_s=true_dt,
    )
    assert out["bidirectional_beats_unidirectional"] is True
    assert float(out["delta_t_recovery_abs_err_s"]) < 1e-4
    assert abs(float(out["estimated_static_bias_rad"]) - static_bias) < 0.005


def test_beam_pro_sbs_imu_elapsed_realtime_alignment() -> None:
    cal = SE3HandEyeAndClockSkewCalibrator()
    out = cal.align_beam_pro_sbs_and_imu(
        sbs_timestamps_ns=[1_000_000_000 + i * 33_333_333 for i in range(6)],
        imu_timestamps_ns=[1_000_000_000 + i * 5_000_000 for i in range(60)],
        imu_gyro_z_rad_s=[math.sin(0.05 * i) for i in range(60)],
        delta_t_s=0.0125,
    )
    assert out["aligned_frame_count"] == 6
    assert abs(float(out["applied_delta_t_ms"]) - 12.5) < 1e-6
    assert float(out["max_nearest_imu_gap_ms"]) <= 3.0


def test_honest_usb_adb_probe_unplugged_and_synthetic_sysfs(tmp_path: Path) -> None:
    dock = XRealAuraDock()
    empty_usb = tmp_path / "empty_usb"
    empty_usb.mkdir()
    unplugged = dock.probe_adb_and_usb(sysfs_usb_root=empty_usb, adb_timeout_s=0.1)
    assert unplugged["physical_xreal_usb_attached"] is False
    assert unplugged["plan59_status"] == "QUARANTINED_EMPIRICAL"
    assert unplugged["tier_v4_stereo_quarantine_preserved"] is True

    fake_usb = tmp_path / "fake_usb"
    dev = fake_usb / "1-1"
    dev.mkdir(parents=True)
    (dev / "idVendor").write_text("3318\n", encoding="utf-8")
    (dev / "idProduct").write_text("0428\n", encoding="utf-8")
    (dev / "manufacturer").write_text("XREAL\n", encoding="utf-8")
    (dev / "product").write_text("XREAL Aura X7011\n", encoding="utf-8")
    plugged = dock.probe_adb_and_usb(sysfs_usb_root=fake_usb, adb_timeout_s=0.1)
    assert plugged["physical_xreal_usb_attached"] is True
    assert plugged["plan59_status"] == "READY_FOR_ATTESTED_CAPTURE"
    assert "AURA_COMPUTE_PUCK_ADB" in plugged["profiles_detected"]
    assert "XREAL_EYE_X7011_PROBE" in plugged["profiles_detected"]


def test_daydream_select_underbridged_agenda_and_origin() -> None:
    agenda = AutonomousDaydreamEngine(seed=20261500).select_underbridged_agenda()
    assert len(agenda) == 3
    assert all(item["agenda_origin"] == AGENDA_ORIGIN_DAYDREAM for item in agenda)
    assert all(item["enr_zero_leakage_verified"] is True for item in agenda)


def test_daydream_three_mirage_refutations_with_witnesses() -> None:
    refs = refute_daydream_pre_embodiment_mirages()
    assert len(refs) == 3
    ids = {r["residual_id"] for r in refs}
    assert ids == {
        "RES-V150-MIRAGE-AFFINE-DISPARITY-DEPTH",
        "RES-V150-MIRAGE-UNIDIRECTIONAL-CLOCK-SKEW-BIAS",
        "RES-V150-MIRAGE-SE3-DIRECT-ROTATION-EQUALITY",
    }
    assert all(bool(r["witness"]) for r in refs)


def test_daydream_tw1_homeostatic_saturation_halts_at_zero_idle_spend() -> None:
    halt = AutonomousDaydreamEngine(seed=20261500)._run_tw1_homeostatic_saturation()
    assert halt["final_state"] == "QUIESCENT_TW1_SATURATED"
    assert halt["settled_homeostatically"] is True
    assert float(halt["idle_cloud_spend_usd"]) == 0.0
    assert int(halt["ticks_executed"]) >= 4


def test_overlay_drain_preserve_open_spark_ids_keeps_sunday_gate_and_xreal_peq_open() -> None:
    seed_ov = _sample_v150_overlay_seed()
    seed_ov["sparks"].append(
        {
            "spark_id": "SPARK-TEMPCLOSE",
            "title": "Temporary assimilated spark",
            "epistemic_kind": "INTRINSIC_PLAY_SEED",
            "content": "Should close when assimilated.",
            "non_utilitarian_play": True,
            "sha12": "deadbeef0001",
            "status": "INCUBATING",
        }
    )
    reanchored = drain_and_reanchor_overlay_doc(
        seed_ov,
        new_git_merkle_head_sha256="a" * 64,
        new_base_entry_offset=550,
        drained_shas=[
            "e18359237e9ce2c1c0c330dc224b5cae62093aceeb34d3497ea039eed1eac7d5",
            "faa50a843fb5b5bf853e507fa764e8e4f88e555852bb3fe855b99276c42f41cd",
        ],
        assimilated_spark_ids=["SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-TEMPCLOSE"],
        preserve_open_spark_ids=["SPARK-33D9C99C", "SPARK-A9DCFC70"],
    )
    by_id = {s["spark_id"]: s["status"] for s in reanchored["sparks"]}
    assert by_id["SPARK-33D9C99C"] == "INCUBATING"
    assert by_id["SPARK-A9DCFC70"] == "INCUBATING"
    assert by_id["SPARK-TEMPCLOSE"] == "ASSIMILATED"
    assert reanchored["chronicle_entries"] == []


def test_overlay_assimilation_accepts_jrn_0543_and_jrn_0544_xreal_entries(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    j = CognitiveJournalEngine(jdir)
    out = assimilate_live_overlay_into_journals(
        j,
        _sample_v150_overlay_seed(),
        cycle_id="CYCLE-V15.0-UNIT-ASSIM",
    )
    assert out["assimilated_count"] == 2
    assert len(out["drained_shas"]) == 2
    assert out["assimilated_orig_entry_ids"] == ["JRN-0543", "JRN-0544"]
    assert j.verify_merkle_chain() is True


def test_at_dream_cached_transducer_dock_actions_and_legacy_fallback(
    _v150_shared_runtime: tuple[DreamScopedStore, AtDreamSovereignEngine, TestClient],
) -> None:
    _, eng, _ = _v150_shared_runtime
    aud = eng.dream(mode="TRANSDUCER_DOCK", action="AUDIT_BUNDLE_PROFILES")
    assert aud["ok"] is True
    assert aud["mode"] == "XREAL_AURA_DOCK"
    assert aud["xreal_3profile_dock_verified"] is True

    prb = eng.dream(mode="XREAL_AURA_DOCK", action="PROBE_ADB_USB")
    assert prb["ok"] is True
    assert prb["physical_xreal_usb_attached"] is False
    assert prb["plan59_status"] == "QUARANTINED_EMPIRICAL"

    leg = eng.dream(mode="TRANSDUCER_DOCK")
    assert isinstance(leg, dict)
    assert leg.get("ok") is True or "dock_verified" in leg or "status" in leg


def test_at_dream_cached_play_preserves_legacy_spark_incubation(
    _v150_shared_runtime: tuple[DreamScopedStore, AtDreamSovereignEngine, TestClient],
) -> None:
    _, eng, _ = _v150_shared_runtime
    out = eng.dream(
        mode="PLAY",
        title="Unit test play spark",
        content="Simplex parity residual check.",
        non_utilitarian_play=True,
    )
    assert out["mode"] == "INCUBATE_SPARK"
    assert str(out.get("spark_id") or "").startswith("SPARK-")


def test_v150_health_console_and_sse_expose_xreal_readiness_and_sunday_gate(
    _v150_shared_runtime: tuple[DreamScopedStore, AtDreamSovereignEngine, TestClient],
) -> None:
    _, _, client = _v150_shared_runtime
    hd = client.get("/health").json()
    assert hd["version"] == "15.0.0"
    assert hd["tool_count"] == 10
    assert hd["daydream_xreal_v150_ready"] is True
    assert hd["xreal_3profile_dock_verified"] is True
    assert hd["physical_xreal_usb_attached"] is False
    assert hd["sunday_hw_spark_preserved_open"] is True

    pg = client.get("/console")
    assert pg.status_code == 200
    assert "XREAL" in pg.text
    assert "SPARK-33D9C99C" in pg.text
    assert "50 mm SBS" in pg.text

    ev = client.get("/console/events?once=true")
    assert ev.status_code == 200
    assert "event: daydream_xreal_v150_telemetry" in ev.text


def test_cli_dock_xreal_audit_and_probe_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    rc1 = cli_main(["dock-xreal", "--action", "audit", "--json"])
    assert rc1 == 0
    d1 = json.loads(capsys.readouterr().out)
    assert d1["ok"] is True
    assert d1["xreal_3profile_dock_verified"] is True

    rc2 = cli_main(["dock-xreal", "--action", "probe", "--json"])
    assert rc2 == 0
    d2 = json.loads(capsys.readouterr().out)
    assert d2["ok"] is True
    assert d2["physical_xreal_usb_attached"] is False


def test_hw_log_v150_hw01_xreal_bundle_and_zero_pii_firewall() -> None:
    rep = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert rep["ok"] is True
    assert rep["hw_log_pii_scrub_verified"] is True
    assert rep["violations"] == []
    hw_txt = (REPO_ROOT / "docs/dreamland/HARDWARE_ALLOCATION_LOG.md").read_text(encoding="utf-8")
    assert "XREAL Aura" in hw_txt
    assert "Beam Pro" in hw_txt
    assert "X7011" in hw_txt


# ---------------------------------------------------------------------------
# Deep Tier (6 end-to-end tests -> 50 + 6 == 56 deep tests total in <= 120s)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def _v150_epoch_bundle(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, Any], DreamScopedStore]:
    dst_docs = tmp_path_factory.mktemp("v150_epoch") / "dreamland"
    shutil.copytree(REPO_ROOT / "docs/dreamland", dst_docs)
    _write_journal_prefix(dst_docs / "journals", 542)
    mem_store = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_daydream_xreal_v150_epoch(
        journals_dir=dst_docs / "journals",
        sidecars_dir=dst_docs / "sidecars",
        capsule_path=dst_docs / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=dst_docs / "WAKE_INTUITION_BRIEF.md",
        scorecard_path=dst_docs / "AUTONOMY_SCORECARD.md",
        live_overlay_doc=_sample_v150_overlay_seed(),
        store=mem_store,
        repo_root=REPO_ROOT,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 13.6,
            "full_suite_duration_s": 13.6,
            "speedup_factor": 3.97,
            "passed": 374,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=56,
        deep_tier_duration_s=64.0,
        cloud_run_deployed_v150=True,
        cloud_run_revision="dream-mcp-cortex-v150-test",
    )
    return res, mem_store


@pytest.mark.deep
def test_deep_xreal_raytrace_pixel_to_zncc_to_pareto_to_z3_selftest() -> None:
    out = XRealAuraDock().run_synthetic_raytrace_calibration_selftest(seed=20261500)
    assert out["ok"] is True
    assert out["xreal_3profile_dock_verified"] is True
    assert out["xreal_raytrace_selftest_passed"] is True
    assert out["physical_xreal_usb_attached"] is False
    assert out["plan59_status"] == "QUARANTINED_EMPIRICAL"
    assert out["zncc_subpixel_telemetry"]["subpixel_beats_integer"] is True
    assert out["pareto_calibration"]["abstained"] is False
    assert out["pareto_calibration"]["z3_triangulation_status"] in {
        "PROVED_UNIVERSAL",
        "PROOF_CERTIFIED_UNIVERSAL",
    }
    assert out["se3_hand_eye_gate"]["hand_eye_verified"] is True
    assert out["bidirectional_clock_skew"]["bidirectional_beats_unidirectional"] is True
    assert out["downstream_organ_pipe"]["pipe_verified"] is True


@pytest.mark.deep
def test_deep_daydream_engine_proves_conj_auto_108_to_110_and_abstains_decoys() -> None:
    out = AutonomousDaydreamEngine(seed=20261500).run_standalone_episode()
    assert out["ok"] is True
    assert out["agenda_origin"] == AGENDA_ORIGIN_DAYDREAM
    assert out["ENR"] == 1.0
    assert out["SAR"] == 1.0
    assert out["daydream_theorems_proved_count"] == 3
    assert out["daydream_theorem_ids"] == ["CONJ-AUTO-108", "CONJ-AUTO-109", "CONJ-AUTO-110"]
    assert float(out["min_taste_score"]) >= 0.62
    assert out["mirages_refuted_count"] >= 3
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["so3_matrix_suite_all_proved"] is True
    assert out["homeostatic_halt"]["settled_homeostatically"] is True
    assert out["host_linux_observables"]["biba_blocked_direct_core_write"] is True


@pytest.mark.deep
def test_deep_at_dream_play_daydream_episode_and_open_collider_v150_presets() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    dd = svc.call_tool("dream", {"mode": "PLAY", "action": "DAYDREAM_EPISODE", "seed": 20261500})
    assert dd["ok"] is True
    assert dd["daydream_theorems_proved_count"] >= 3
    assert dd["spurious_noise_laws_admitted"] == 0

    col = svc.call_tool("dream_open_collider", {"dataset_id": "xreal:synthetic_sbs_50mm"})
    assert col["ok"] is True
    assert col["abstained"] is False
    assert col["discovered_count"] >= 1
    assert col["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)


@pytest.mark.deep
def test_deep_cli_daydream_and_dock_xreal_selftest_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    rc1 = cli_main(["dock-xreal", "--action", "selftest", "--json"])
    assert rc1 == 0
    d1 = json.loads(capsys.readouterr().out)
    assert d1["ok"] is True
    assert d1["xreal_raytrace_selftest_passed"] is True

    rc2 = cli_main(["daydream", "--json"])
    assert rc2 == 0
    d2 = json.loads(capsys.readouterr().out)
    assert d2["ok"] is True
    assert d2["daydream_theorems_proved_count"] == 3


@pytest.mark.deep
def test_deep_v150_consolidation_epoch_overlay_assimilation_open_sparks_and_14_predicates(
    _v150_epoch_bundle: tuple[dict[str, Any], DreamScopedStore],
) -> None:
    res, _ = _v150_epoch_bundle
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 14
    tel = res["daydream_xreal_v150_telemetry"]
    assert tel["xreal_3profile_dock_verified"] is True
    assert tel["xreal_raytrace_selftest_passed"] is True
    assert tel["physical_xreal_usb_attached"] is False
    assert tel["daydream_theorems_proved_count"] == 3
    assert tel["daydream_theorem_ids"] == ["CONJ-AUTO-108", "CONJ-AUTO-109", "CONJ-AUTO-110"]
    assert tel["total_theorems_indexed"] == 110
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["sunday_hw_spark_preserved_open"] is True
    assert tel["xreal_peq_spark_preserved_open"] is True
    assert tel["inline_completion_bytes"] <= 24576
    assert tel["max_plan_id"] >= 70
    assert tel["max_mop_id"] >= 84
    assert res["assim_out"]["assimilated_orig_entry_ids"] == ["JRN-0543", "JRN-0544"]
    sparks_by_id = {s["spark_id"]: s["status"] for s in res["live_overlay_doc"]["sparks"]}
    assert sparks_by_id["SPARK-33D9C99C"] == "INCUBATING"
    assert sparks_by_id["SPARK-A9DCFC70"] == "INCUBATING"


@pytest.mark.deep
def test_deep_gcs_sidecar_hot_reload_refreshes_v150_theorems_and_4axis_taste(
    _v150_epoch_bundle: tuple[dict[str, Any], DreamScopedStore],
) -> None:
    res, _ = _v150_epoch_bundle
    mem_store = DreamScopedStore(InMemoryGcsStore())
    # Seed v14.0 sidecars from repo first, warm engine, then advance generations with v15.0 sidecars
    v14_cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    v14_svd = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_svd_core.json").read_text(encoding="utf-8"))
    mem_store.write_json("dreamland/hippocampus/latest_capsule.json", v14_cap)
    mem_store.write_json("dreamland/hippocampus/latest_svd_core.json", v14_svd)

    eng = AtDreamSovereignEngine(store=mem_store, repo_root=REPO_ROOT)
    assert eng.maybe_hot_reload_sidecars()["reloaded"] is False

    mem_store.write_json("dreamland/hippocampus/latest_capsule.json", res["wake_capsule"])
    mem_store.write_json("dreamland/hippocampus/latest_svd_core.json", res["svd_core_doc"])

    hr = eng.maybe_hot_reload_sidecars()
    assert hr["reloaded"] is True
    assert int(hr["total_theorems_indexed"]) == 110
    assert hr["capsule_true_taste_persisted"] is True

    rec = eng.wake_recall("Recall CONJ-AUTO-110 Kalman Joseph Riccati Fisher precision", top_k=3)
    assert rec["capsule_true_taste_persisted"] is True
    assert float(rec["hippocampus_recall"]["core_subspace_leakage_l2"]) < 1e-12
    top0 = rec["hippocampus_recall"]["top_resonances"][0]
    assert top0["item_id"] == "CONJ-AUTO-110"
    assert float(top0["taste_score"]) >= 0.62
    assert isinstance(top0["taste_axes"], dict)
    for axis in ("cross_domain_reach", "delta_r_svd", "falsifiability_sharpness"):
        assert axis in top0["taste_axes"]

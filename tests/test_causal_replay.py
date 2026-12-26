"""Focused tests for Project Dreamland v7.1 (`PLAN-58` causal replay, two-brain sync & Cave-Wall dock)."""

from __future__ import annotations

import json
import math
import pathlib

import pytest

from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService
from dreamland.ast_mdl import ConceptLibrary
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.bus_relay import validate_awakening_packet
from dreamland.causal_replay import (
    APERTURE_BASELINES_MM,
    DOCK_SCHEMA_VERIFIED_KEY,
    PLAN_59_EMPIRICAL_STANDBY_ID,
    CausalReplayCurriculum,
    PhysicalTransducerDock,
    XRealStereoImuBurstFrame,
)
from dreamland.cognitive_microkernel import TaintLevel, TaintViolationError
from dreamland.hippocampus import (
    UNIFIED_BEL03_RECALIBRATION_THRESHOLD,
    EpistemicHippocampusBridge,
    project_hippocampus_query_from_sidecars,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.sovereign_play import (
    CLOSED_SPARK_STATUSES,
    count_open_sparks,
    drain_and_reanchor_overlay_doc,
)
from dream_mcp.store import InMemoryGcsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
JOURNALS_DIR = REPO_ROOT / "docs" / "dreamland" / "journals"


def _sample_macro_frame(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "frame_id": "FRAME-MACRO-001",
        "captured_at_utc": "2026-12-26T09:00:00Z",
        "aperture_profile": "beam_pro_macro_50mm",
        "baseline_mm": 50.0,
        "focal_px": 720.0,
        "stereo_disparity_px": 120.0,
        "disparity_sigma_px": 0.35,
        "accel_mps2": [0.01, 0.01, 9.805],
        "gyro_rad_s": [0.0, 0.01, 0.0],
        "temperature_c": 25.0,
        "measurements_mm": {"rise": 756.0, "run": 9200.0},
        "source_taint": "EXTERNAL_AUTH",
        "hardware_attested": False,
    }
    base.update(overrides)
    return base


def test_xreal_stereo_imu_burst_frame_strict_nan_and_aperture_validation() -> None:
    eyewear = XRealStereoImuBurstFrame.from_mapping(
        {
            **_sample_macro_frame(),
            "frame_id": "FRAME-EYEWEAR-001",
            "aperture_profile": "aura_eyewear_110mm",
            "baseline_mm": 110.0,
            "stereo_disparity_px": 30.0,
        }
    )
    assert eyewear.baseline_mm == APERTURE_BASELINES_MM["aura_eyewear_110mm"]
    strict_doc = json.loads(eyewear.to_strict_json())
    assert strict_doc["triangulated_range_z_m"] > 2.5

    # NaN rejected strictly
    with pytest.raises(ValueError, match="NaN|finite"):
        XRealStereoImuBurstFrame.from_mapping(_sample_macro_frame(stereo_disparity_px=float("nan")))

    # Inf rejected strictly
    with pytest.raises(ValueError, match="NaN|finite|Inf"):
        XRealStereoImuBurstFrame.from_mapping(_sample_macro_frame(temperature_c=math.inf))

    # Mismatched baseline for aperture rejected
    with pytest.raises(ValueError, match="baseline_mm"):
        XRealStereoImuBurstFrame.from_mapping(
            _sample_macro_frame(aperture_profile="aura_eyewear_110mm", baseline_mm=50.0)
        )

    # hardware_attested=True requires 64-hex attestation digest
    with pytest.raises(ValueError, match="device_attestation_sha256"):
        XRealStereoImuBurstFrame.from_mapping(
            _sample_macro_frame(hardware_attested=True, device_attestation_sha256="short")
        )


def test_physical_transducer_dock_halts_in_tier_v4_quarantined_empirical_at_0usd() -> None:
    dock = PhysicalTransducerDock()
    empty = dock.enter_tier_v4_empirical_standby(frames=None)
    assert empty["status"] == "QUARANTINED_EMPIRICAL"
    assert empty["standby_state"] == "AWAITING_PHYSICAL_TRANSDUCER_BURST"
    assert empty["epistemic_kind"] == "PENDING_EMPIRICAL_QUERY"
    assert empty["idle_cloud_spend_usd"] == 0.0
    assert empty["synthetic_loop_halted"] is True
    assert empty["human_fiduciary_signoff_required"] is True

    unattested = dock.enter_tier_v4_empirical_standby(frames=[_sample_macro_frame(hardware_attested=False)])
    assert unattested["status"] == "QUARANTINED_EMPIRICAL"
    assert unattested["halt_reason"] == "UNATTESTED_SYNTHETIC_FRAME_HELD_IN_STANDBY"
    assert unattested["idle_cloud_spend_usd"] == 0.0

    attested = dock.enter_tier_v4_empirical_standby(
        frames=[_sample_macro_frame(hardware_attested=True, device_attestation_sha256="a" * 64)]
    )
    assert attested["status"] == "READY_FOR_INGESTION"


def test_physical_transducer_dock_blocks_unverified_taint_escalation() -> None:
    dock = PhysicalTransducerDock()
    # Direct raw ingestion with TRUSTED_USER taint is forbidden at frame construction
    with pytest.raises(ValueError, match="EXTERNAL_AUTH|UNTRUSTED_WEB"):
        XRealStereoImuBurstFrame.from_mapping(_sample_macro_frame(source_taint="TRUSTED_USER"))

    # Quarantined far eyewear frame cannot be forcibly promoted to core.sensory_verified
    far_eyewear = _sample_macro_frame(
        frame_id="FRAME-FAR-KNIFE",
        aperture_profile="aura_eyewear_110mm",
        baseline_mm=110.0,
        stereo_disparity_px=29.88679,
        measurements_mm={"rise": 759.0, "run": 9200.0},
    )
    with pytest.raises(TaintViolationError):
        dock.ingest_and_sanitize_burst(
            "SES-BLOCK",
            far_eyewear,
            force_unverified_promotion=True,
        )


def test_physical_transducer_dock_sanitizes_macro_burst_and_quarantines_byzantine_fault() -> None:
    dock = PhysicalTransducerDock()
    ok = dock.ingest_and_sanitize_burst("SES-CLEAN", _sample_macro_frame())
    assert ok["direct_escalation_blocked"] is True
    assert ok["status"] == "SANITIZED_VERIFIED"
    assert ok["verified_receipt"] is not None
    assert ok["verified_receipt"]["verified_taint_level"] == TaintLevel.VERIFIED_WORKSPACE.name
    assert ok["byzantine_flagged_channels"] == []

    fault = dock.ingest_and_sanitize_burst(
        "SES-FAULT",
        _sample_macro_frame(
            frame_id="FRAME-BYZ-01",
            accel_mps2=[0.0, 0.0, 14.5],
            gyro_rad_s=[2.2, 0.5, 0.1],
            temperature_c=58.0,
            source_taint="UNTRUSTED_WEB",
        ),
    )
    assert fault["direct_escalation_blocked"] is True
    assert fault["status"] == "QUARANTINED_EMPIRICAL"
    assert fault["verified_receipt"] is None
    assert len(fault["byzantine_flagged_channels"]) >= 2


def test_causal_diamond_multi_surface_replay_commutativity_and_conflict_determinism() -> None:
    report = CausalReplayCurriculum().replay_causal_diamond_and_taint_dag()
    assert report["causal_diamond_replay_verified"] is True
    assert report["diamond_rebased_commits_pi1"] >= 2
    assert report["diamond_rebased_commits_pi2"] >= 2
    assert report["stale_fencing_blocked"] is True
    assert report["overlap_conflict_blocked"] is True
    assert report[DOCK_SCHEMA_VERIFIED_KEY] is True
    assert report["cave_wall_quarantined_empirical"] is True
    assert report["spanner_spend_deferred_0usd"] is True


def test_taint_preserving_diff_compaction_blocks_intermediate_taint_laundering() -> None:
    report = CausalReplayCurriculum().replay_causal_diamond_and_taint_dag()
    assert report["taint_sanitization_gate_verified"] is True
    assert report["taint_compaction_effective_level"] == int(TaintLevel.UNTRUSTED_WEB)


def test_two_brain_gra_hippocampus_merges_live_overlay_and_mvcc_head(
    v71_causal_replay_bundle: dict[str, object],
) -> None:
    store = v71_causal_replay_bundle["store"]
    assert isinstance(store, InMemoryGcsStore)
    svd_doc, _ = store.read_json("dreamland/hippocampus/latest_svd_core.json")
    cap_doc, _ = store.read_json("dreamland/hippocampus/latest_capsule.json")
    ov_doc, ov_gen = store.read_json("dreamland/live_overlay/overlay_state.json")
    mv_doc, mv_gen = store.read_json("dreamland/microkernel/mvcc_head.json")
    res = project_hippocampus_query_from_sidecars(
        "causal diamond replay spark closure",
        svd_core_doc=svd_doc,
        capsule_doc=cap_doc,
        live_overlay_doc=ov_doc,
        live_overlay_generation=ov_gen,
        mvcc_head_doc=mv_doc,
        mvcc_head_generation=mv_gen,
        top_k=5,
    )
    assert res["core_subspace_leakage_l2"] < 1e-12
    assert res["live_overlay_telemetry"]["overlay_merged"] is True
    assert res["mvcc_head_telemetry"]["mvcc_merged"] is True
    assert res["open_sparks_count"] == 0
    assert res["live_overlay_telemetry"]["consolidated_sparks_count"] >= 2
    adt = res["at_dream_mcp_telemetry"]
    assert len(adt["tool_names"]) == 8
    assert adt["docker_dream_smoke_status"] == "PASS_DOCKER_BUILD_8_TOOLS"
    assert res["causal_replay_telemetry"]["two_brain_overlay_sync_verified"] is True


def test_chronos_calibrated_at_utc_wall_clock_decay_and_unified_bel03_threshold(
    v71_causal_replay_bundle: dict[str, object],
) -> None:
    out = v71_causal_replay_bundle["out"]
    assert isinstance(out, dict)
    svd_core = out["svd_core_doc"]
    capsule = out["wake_capsule"]
    cal_ts = svd_core["calibrated_at_utc"]
    assert cal_ts and capsule["calibrated_at_utc"] == cal_ts

    # Project 4 hours after calibration -> real wall-clock elapsed_hours == 4.0 and BEL-03 trips >= 0.15
    import datetime as dt

    parsed = dt.datetime.fromisoformat(cal_ts.replace("Z", "+00:00"))
    later = (parsed + dt.timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
    proj = project_hippocampus_query_from_sidecars(
        "chronos wall clock decay",
        svd_core_doc=svd_core,
        capsule_doc=capsule,
        now_utc=later,
    )
    assert proj["bel03_recalibration_threshold"] == UNIFIED_BEL03_RECALIBRATION_THRESHOLD == 0.15
    assert 3.99 <= proj["elapsed_hours_since_calibration"] <= 4.01
    bel03 = next(
        b for b in proj["chronos_belief_uncertainty_intervals"] if b["belief_id"] == "BEL-03_VOLATILE_HOST_TIMING"
    )
    assert bel03["recalibration_threshold"] == 0.15
    assert bel03["recalibration_recommended"] is True


def test_spark_closure_lifecycle_transitions_spark_1d47737b_to_consolidated() -> None:
    # Legacy call without resolution args preserves ASSIMILATED for v6.1 compatibility
    base_doc = {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "sparks": [
            {"spark_id": "SPARK-1D47737B", "status": "INCUBATING", "title": "Byzantine dual fault"},
            {"spark_id": "SPK-75B44AF044", "status": "ASSIMILATED", "title": "Curvature bridge"},
        ],
        "chronicle_entries": [],
        "horizon_plans": [],
        "overlay_memories": [],
        "drained_entry_shas": [],
    }
    legacy = drain_and_reanchor_overlay_doc(
        base_doc,
        new_git_merkle_head_sha256="1" * 64,
        new_base_entry_offset=416,
        drained_shas=(),
    )
    assert all(s["status"] == "ASSIMILATED" for s in legacy["sparks"])
    assert count_open_sparks(legacy) == 2

    # Resolution-aware call transitions resolved sparks to CONSOLIDATED and drops open count to 0
    closed = drain_and_reanchor_overlay_doc(
        base_doc,
        new_git_merkle_head_sha256="2" * 64,
        new_base_entry_offset=428,
        drained_shas=(),
        consolidated_theorems=[{"theorem_id": "CONJ-AUTO-71"}, {"theorem_id": "CONJ-AUTO-73"}],
        calibrated_at_utc="2026-12-26T09:00:00Z",
    )
    assert all(s["status"] in CLOSED_SPARK_STATUSES for s in closed["sparks"])
    assert all(s["status"] == "CONSOLIDATED" for s in closed["sparks"])
    assert count_open_sparks(closed) == 0
    assert closed["calibrated_at_utc"] == "2026-12-26T09:00:00Z"


def test_causal_replay_curriculum_discovers_conj_auto_77_to_79_zero_leakage(
    repo_hippocampus_bridge: EpistemicHippocampusBridge,
) -> None:
    lib = ConceptLibrary()
    gov = FosterStineAlphaGovernor()
    ledger = BiTemporalChronosLedger()
    theorems: list[object] = []
    out = CausalReplayCurriculum().execute_curriculum(
        library=lib,
        governor=gov,
        ledger=ledger,
        theorems=theorems,  # type: ignore[arg-type]
        epoch=1,
        generation=18,
    )
    assert len(out["theorems"]) == 3
    assert len(out["promoted_operators"]) == 3
    assert len(out["refutations"]) == 6
    assert out["mutant_kill_ratio"] == 1.0
    assert out["unmined_tombstones"] == 0
    for thm in out["theorems"]:
        assert thm.falsifier_probes_checked >= 64
        assert thm.mutant_kill_ratio == 1.0
        assert len(thm.sha256) == 64
    assert repo_hippocampus_bridge.d_in == 128


def test_v71_drp50_epoch_rank56_enr1_and_tier_v4_horizon_standby(
    v71_causal_replay_bundle: dict[str, object],
) -> None:
    out = v71_causal_replay_bundle["out"]
    assert isinstance(out, dict)
    packet = out["awakening_packet"]
    validate_awakening_packet(packet)
    assert packet["bus_compression_telemetry"]["drp5_inline_bytes"] <= 24576
    assert packet["live_autonomy_score"]["ENR"] == 1.0
    assert packet["live_autonomy_score"]["A_dreamland"] >= 0.92
    crt = packet["causal_replay_telemetry"]
    assert crt["two_brain_overlay_sync_verified"] is True
    assert crt["chronos_bel03_unified_verified"] is True
    assert crt["spark_lifecycle_closure_verified"] is True
    assert crt["causal_diamond_replay_verified"] is True
    assert crt["taint_sanitization_gate_verified"] is True
    assert crt[DOCK_SCHEMA_VERIFIED_KEY] is True
    assert crt["cave_wall_quarantined_empirical"] is True
    assert crt["post_v71_effective_rank"] == 56
    assert crt["core_drift_fro"] < 1e-11
    assert crt["dream_tool_count"] == 8
    assert crt["gra_tool_count"] == 12
    assert crt["spanner_spend_deferred_0usd"] is True
    assert crt["zero_empty_sha12_verified"] is True
    assert out["journal_manifest"]["merkle_verified"] is True
    q_plans = out["full_snapshot"]["horizon_queue"]["quarantined_empirical"]
    assert any(p["plan_id"] == PLAN_59_EMPIRICAL_STANDBY_ID for p in q_plans)
    assert len(out["full_snapshot"]["horizon_queue"]["proposed"]) == 0

    from dreamland.daemon import IncubationDaemon

    rehydrated = IncubationDaemon.boot_from_journals(v71_causal_replay_bundle["tmp_jdir"], seed=42)
    assert "U_taint_join3" in rehydrated.library and "U_taint_pair_sum3" in rehydrated.library


def test_dream_and_gra_mcp_expose_causal_replay_and_transducer_dock_modes(
    v71_causal_replay_bundle: dict[str, object],
) -> None:
    store = v71_causal_replay_bundle["store"]
    tmp_jdir = v71_causal_replay_bundle["tmp_jdir"]
    tmp_root = v71_causal_replay_bundle["tmp_root"]
    assert isinstance(store, InMemoryGcsStore)
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)

    engine = AtDreamSovereignEngine(
        store=store,
        journals_dir=tmp_jdir,  # type: ignore[arg-type]
        sidecars_dir=tmp_root / "sidecars",  # type: ignore[operator]
    )
    cr_res = engine.dream(mode="CAUSAL_REPLAY", prompt="verify causal diamond")
    assert cr_res["causal_diamond_replay_verified"] is True
    assert cr_res["taint_sanitization_gate_verified"] is True

    dock_res = engine.dream(mode="TRANSDUCER_DOCK", prompt="standby check")
    assert dock_res["status"] == "QUARANTINED_EMPIRICAL"
    assert dock_res["standby_state"] == "AWAITING_PHYSICAL_TRANSDUCER_BURST"

    mcp_svc = DreamMcpService(store=store, engine=engine)  # type: ignore[arg-type]
    tool_resp = mcp_svc.call_tool("dream", {"mode": "TRANSDUCER_DOCK", "prompt": "mcp standby"})
    assert tool_resp["status"] == "QUARANTINED_EMPIRICAL"
    assert tool_resp["standby_state"] == "AWAITING_PHYSICAL_TRANSDUCER_BURST"

"""Project Dreamland v17.3.0 — Saboteur Edge-Wake Hardening & Idempotent Cloud Run Cortex verification suite (PLAN-83).

Fast tier (default, `-m "not deep"`, 14 tests): zero JAX/MuJoCo imports; verifies zero-IQR 12-bit ADC
GUM floor immunity, single-frame year-2255 clock poison quarantine on PreTriggerCausalRingBuffer &
4-channel SurpriseGatedEdgeWakeDaemon, 2-frame corroborated multi-hour gaps, 250-tick +/- plateau
storm compression to 1 wake, pre-quantile NaN/Inf barrier, 0 B retained heap over 10k ticks under
tracemalloc, FencedEdgeWakeSink (TaintLevel=3, Kleppmann fencing, atomic CAS, 16-slot commutative
monoid merge), 6/6 non-vacuous single-point mutant kill, SecondOrderMetaScarCollider Vol-II &
sidecar fallback, Merkle-anchored read-only NOCTURNAL_ODYSSEY_AUDIT / MORNING_POSTCARD idempotency,
unfrozen flag alignment + git HEAD refresh, and zero-refresh @Dream /health /console /SSE wiring.

Deep tier (`-m deep`, 4 tests): 2,500-tick randomized Saboteur multi-organ fuzz campaign, CLI
subprocesses (`edge-wake --action audit|mutant-kill`) + `dream_mcp.server --smoke`, synthetic
`/app` container layout cross-process Vol-II + digest idempotency, and two-pass idempotent
`FreeRunningAutonomyHarness.run_edge_hardening_v1721_epoch` validating all 20 WO-DRM-023 predicates.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.agy_dispatcher import refresh_workstation_git_head
from dreamland.cognitive_microkernel import TaintLevel
from dreamland.dreamstem import DREAMSTEM_CHANNELS, PreTriggerCausalRingBuffer
from dreamland.edge_wake_daemon import (
    EDGE_HIST_BINS,
    HW02D_DEFAULT_EDGE_MM,
    HW02D_SOUND_SPEED_M_S,
    OFFLINE_MERGE_RING_SLOTS,
    FencedEdgeWakeSink,
    HardenedEdgeQuantileVilleDetector,
    SurpriseGatedEdgeWakeDaemon,
    build_multimodal_organ_frame,
    measure_edge_detector_heap_10k_bytes,
    run_edge_mutant_kill_audit,
    run_edge_wake_saboteur_hardening_audit,
)
from dreamland.guardrail_cartographer import (
    _NOCTURNAL_AUDIT_CACHE,
    SecondOrderMetaScarCollider,
    build_morning_adventure_postcard_v172,
    run_nocturnal_odyssey_v172_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
_TEST_MASTER_KEY = "edge-hardening-v1721-test-master-key-0123456789abcdef0123456789ab"
_TEST_PASSCODE = "edge-hardening-v1721-owner-passcode"


def _nominal_hw02d_toa_us() -> list[float]:
    a_m = (HW02D_DEFAULT_EDGE_MM * 1e-3) / math.sqrt(8.0)
    verts = (
        (0.0, 0.0, 0.0),
        (a_m, a_m, a_m),
        (a_m, -a_m, -a_m),
        (-a_m, a_m, -a_m),
        (-a_m, -a_m, a_m),
    )
    return [
        (math.sqrt((0.05 - vx) ** 2 + (-0.04 - vy) ** 2 + (0.60 - vz) ** 2) / HW02D_SOUND_SPEED_M_S) * 1e6
        for vx, vy, vz in verts
    ]


@pytest.fixture(scope="module")
def _v1721_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=_TEST_MASTER_KEY, owner_passcode=_TEST_PASSCODE),
        engine=svc._get_engine(),
    )
    client = TestClient(app)
    return store, svc, client


# ==============================================================================
# Tier 1: Fast Tests (14 tests -> >= 545 total fast tests in <= 13.5s)
# ==============================================================================


def test_v1721_version_ten_sorted_tools_and_conj_auto_116_unminted(
    readonly_repo_capsule: dict,
) -> None:
    assert "jax" not in sys.modules
    assert VERSION == "23.1.0"
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "23.1.0"' in pyproject_text
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    taste = readonly_repo_capsule.get("theorem_taste_index") or {}
    assert "CONJ-AUTO-116" not in taste
    assert len(taste) >= 118
    ew_tel = readonly_repo_capsule.get("edge_hardening_v1721_telemetry") or {}
    assert int(ew_tel.get("total_theorems_indexed", 0)) >= 118
    assert int(readonly_repo_capsule.get("max_mop_id", 0)) == 89


def test_v1721_zero_iqr_12bit_adc_quantization_floor_immunity() -> None:
    lsb = 1.0 / 4096.0
    det = HardenedEdgeQuantileVilleDetector(u_sys=lsb)
    ts = 1_000_000_000_000
    step_ns = 100_000_000
    wakes = 0
    last_obs = None
    for i in range(600):
        val = 2048.0 + (lsb if (i >= 200 and i % 17 == 0) else 0.0)
        if i == 599:
            last_obs = det.observe(val, ts)
            if last_obs["wake_triggered"]:
                wakes += 1
        else:
            if det.observe_tick(val, ts) == 1:
                wakes += 1
        ts += step_ns
    assert wakes == 0
    assert last_obs is not None and last_obs["ok"] is True
    assert float(det.last_s_eff) >= lsb > 0.0


def test_v1721_single_frame_year2255_clock_poison_quarantined_ring_and_daemon() -> None:
    # 1. PreTriggerCausalRingBuffer defaults to 4 * horizon_ns two-frame corroboration
    ring = PreTriggerCausalRingBuffer(horizon_ns=30_000_000_000)
    t0 = 100_000_000_000
    for k in range(8):
        tk = t0 + k * 1_000_000_000
        for ch in DREAMSTEM_CHANNELS:
            ring.append_frame(ch, timestamp_ns=tk, values={"v": 1.0 + 0.01 * k})
    pre_ts = ring.latest_timestamp_ns
    pre_depths = dict(ring.status()["depths"])

    poison_res = ring.append_frame("hw01_xreal", timestamp_ns=9_000_000_000_000_000_000, values={"v": 999.0})
    assert poison_res["quarantined"] is True
    assert ring.latest_timestamp_ns == pre_ts
    assert ring.status()["depths"] == pre_depths
    assert ring.quarantined_clock_frames_count >= 1
    assert all(pre_depths[ch] == 8 for ch in DREAMSTEM_CHANNELS)

    # Normal causal frame still commits cleanly afterward
    ok_res = ring.append_frame("hw01_xreal", timestamp_ns=pre_ts + 1_000_000_000, values={"v": 1.09})
    assert ok_res["ok"] is True
    assert ring.status()["depths"]["hw01_xreal"] == 9

    # 2. 4-channel SurpriseGatedEdgeWakeDaemon must NOT self-corroborate a single poisoned DRP-HIL frame
    daemon = SurpriseGatedEdgeWakeDaemon(stream_id="test_poison_rig0")
    toa_nom = _nominal_hw02d_toa_us()
    for seq in range(1, 7):
        line = build_multimodal_organ_frame(
            seq=seq,
            clock_us=1_000_000 + seq * 100_000,
            z_opt_m=0.60,
            d_ac_m=0.60,
            toa_us=toa_nom,
            r_enc_m=0.60,
            r_opt_m=0.60,
        )
        assert daemon.ingest_frame(line)["ok"] is True
    pre_clock_us = daemon._last_clock_us
    p_line = build_multimodal_organ_frame(
        seq=7,
        clock_us=9_000_000_000_000_000,
        z_opt_m=0.60,
        d_ac_m=0.60,
        toa_us=toa_nom,
        r_enc_m=0.60,
        r_opt_m=0.60,
    )
    d_poison = daemon.ingest_frame(p_line)
    assert d_poison["quarantined"] is True
    assert daemon._last_clock_us == pre_clock_us
    assert daemon.quarantined_clock_frames_count >= 1

    f_line = build_multimodal_organ_frame(
        seq=8,
        clock_us=pre_clock_us + 100_000,
        z_opt_m=0.60,
        d_ac_m=0.60,
        toa_us=toa_nom,
        r_enc_m=0.60,
        r_opt_m=0.60,
    )
    assert daemon.ingest_frame(f_line)["ok"] is True
    d_depths = daemon.pretrigger_ring.status()["depths"]
    assert all(d_depths[ch] == 7 for ch in DREAMSTEM_CHANNELS)


def test_v1721_two_frame_corroborated_multihour_gap_advances_cleanly() -> None:
    # Ring advances cleanly on two consecutive +2h corroborated frames
    ring = PreTriggerCausalRingBuffer(horizon_ns=30_000_000_000)
    t0 = 100_000_000_000
    ring.append_frame("host_linux", timestamp_ns=t0, values={"v": 1.0})
    gap_ts = t0 + 7_200_000_000_000  # +2 hours
    r1 = ring.append_frame("host_linux", timestamp_ns=gap_ts, values={"v": 2.0})
    assert r1["quarantined"] is True
    r2 = ring.append_frame("host_linux", timestamp_ns=gap_ts + 1_000_000_000, values={"v": 2.1})
    assert r2["ok"] is True
    assert ring.corroborated_epoch_jumps == 1
    assert ring.latest_timestamp_ns == gap_ts + 1_000_000_000

    # Detector advances across +2h gap via O(M+K) reset and resumes wake sensitivity
    det = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=16)
    ts = 1_000_000_000_000
    for i in range(40):
        det.observe_tick(50.0 + (0.2 if i % 2 == 0 else -0.2), ts)
        ts += 100_000_000
    jump_ts = ts + 7_200_000_000_000
    assert det.observe_tick(50.0, jump_ts) == -2
    assert det.observe_tick(50.0, jump_ts + 100_000_000) == 0
    assert det.corroborated_epoch_jumps == 1
    assert det.latest_timestamp_ns == jump_ts + 100_000_000

    # Rebuild post-gap baseline and verify anomaly wakes cleanly
    cur_ts = jump_ts + 200_000_000
    for i in range(40):
        det.observe_tick(50.0 + (0.2 if i % 2 == 0 else -0.2), cur_ts)
        cur_ts += 100_000_000
    post_gap_wakes = 0
    for _ in range(120):
        if det.observe_tick(65.0, cur_ts) == 1:
            post_gap_wakes += 1
        cur_ts += 100_000_000
    assert post_gap_wakes == 1

    # Daemon advances on 2 consecutive +2h frames
    daemon = SurpriseGatedEdgeWakeDaemon(stream_id="test_gap_rig0")
    toa_nom = _nominal_hw02d_toa_us()
    base_us = 1_000_000
    assert daemon.ingest_frame(
        build_multimodal_organ_frame(seq=1, clock_us=base_us, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60)
    )["ok"] is True
    gap_us = base_us + 7_200_000_000
    d1 = daemon.ingest_frame(
        build_multimodal_organ_frame(seq=2, clock_us=gap_us, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60)
    )
    assert d1["quarantined"] is True
    d2 = daemon.ingest_frame(
        build_multimodal_organ_frame(seq=3, clock_us=gap_us + 100_000, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60)
    )
    assert d2["ok"] is True
    assert daemon.corroborated_epoch_jumps >= 1
    assert daemon._last_clock_us == gap_us + 100_000


def test_v1721_plateau_shift_storm_compressed_to_single_wake_both_signs() -> None:
    det_pos = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=32)
    det_neg = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=32)
    ts = 1_000_000_000_000
    step_ns = 100_000_000
    for i in range(60):
        v = 100.0 + (0.2 if i % 2 == 0 else -0.2)
        det_pos.observe_tick(v, ts)
        det_neg.observe_tick(v, ts)
        ts += step_ns
    pos_wakes = 0
    neg_wakes = 0
    for _ in range(250):
        if det_pos.observe_tick(115.0, ts) == 1:
            pos_wakes += 1
        if det_neg.observe_tick(85.0, ts) == 1:
            neg_wakes += 1
        ts += step_ns
    assert pos_wakes == 1
    assert neg_wakes == 1


def test_v1721_nan_and_inf_pre_quantile_barrier_quarantine() -> None:
    det = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=16)
    ts = 1_000_000_000_000
    step_ns = 100_000_000
    for i in range(40):
        det.observe_tick(10.0 + (0.1 if i % 2 == 0 else -0.1), ts)
        ts += step_ns
    for bad in (float("nan"), float("inf"), float("-inf")):
        assert det.observe_tick(bad, ts) == -1
        ts += step_ns
    assert det.quarantined_nan_count == 3
    after = det.observe(10.0, ts)
    assert after["ok"] is True
    assert math.isfinite(after["q50"]) and math.isfinite(after["s_eff"])
    assert math.isfinite(det.ville_gate.log2_v_tilde)
    ts += step_ns
    wakes = sum(1 for _ in range(80) if det.observe_tick(25.0, ts := ts + step_ns) == 1)
    assert wakes == 1

    ring = PreTriggerCausalRingBuffer(horizon_ns=30_000_000_000)
    r_nan = ring.append_frame("host_linux", timestamp_ns=ts, values={"x": float("nan")})
    assert r_nan["quarantined"] is True

    daemon = SurpriseGatedEdgeWakeDaemon(stream_id="test_nan_rig0")
    d_nan = daemon.ingest_observation(
        {
            "type": "MULTIMODAL_ORGAN_OBS",
            "seq": 1,
            "clock_us": 1_000_000,
            "z_opt_m": float("nan"),
            "d_ac_m": 0.60,
            "toa_us": _nominal_hw02d_toa_us(),
            "r_enc_m": 0.60,
            "r_opt_m": 0.60,
        }
    )
    assert d_nan["quarantined"] is True
    assert daemon.quarantined_nan_inf_count == 1


def test_v1721_tracemalloc_10k_ticks_zero_net_retained_heap() -> None:
    assert measure_edge_detector_heap_10k_bytes() == 0


def test_v1721_fenced_edge_wake_sink_taint3_kleppmann_and_cas() -> None:
    sink = FencedEdgeWakeSink(stream_id="rig_fence_test")
    valid_cap = {
        "event_id": "WAKE-V1721-001",
        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
        "taint_namespace": "sensory.raw.edge_wake.rig_fence_test",
        "ville_log2_wealth": 23.0,
    }
    ok1 = sink.commit_wake_capsule(valid_cap, fencing_token=10)
    assert ok1["ok"] is True and ok1["high_water_fencing_token"] == 10
    gen1 = int(ok1["generation"])

    # Reject TaintLevel != 3 and wrong namespace
    spoof_taint = {**valid_cap, "taint_level": int(TaintLevel.TRUSTED_USER)}
    r_taint = sink.commit_wake_capsule(spoof_taint, fencing_token=11)
    assert r_taint["blocked"] is True and r_taint["reason"] == "RAW_TAINT0_SPOOF_BLOCKED"

    spoof_ns = {**valid_cap, "taint_namespace": "core.verified.hijack"}
    r_ns = sink.commit_wake_capsule(spoof_ns, fencing_token=11)
    assert r_ns["blocked"] is True and r_ns["reason"] == "INVALID_EDGE_WAKE_TAINT_NAMESPACE"

    # Reject stale equal (10) and stale older (8) fencing tokens
    r_eq = sink.commit_wake_capsule(valid_cap, fencing_token=10)
    r_old = sink.commit_wake_capsule(valid_cap, fencing_token=8)
    assert r_eq["blocked"] is True and r_eq["reason"] == "STALE_FENCING_TOKEN_REJECTED"
    assert r_old["blocked"] is True and r_old["reason"] == "STALE_FENCING_TOKEN_REJECTED"

    # Reject stale expected_generation CAS conflict
    r_cas = sink.commit_wake_capsule(valid_cap, fencing_token=12, expected_generation=0)
    assert r_cas["blocked"] is True and r_cas["reason"] == "CAS_GENERATION_CONFLICT_BLOCKED"

    # Higher fencing token with matching generation commits cleanly
    ok2 = sink.commit_wake_capsule(valid_cap, fencing_token=12, expected_generation=gen1)
    assert ok2["ok"] is True and ok2["high_water_fencing_token"] == 12
    assert ok2["commit_count"] == 2


def test_v1721_offline_16slot_commutative_monoid_merge_parity() -> None:
    sink = FencedEdgeWakeSink(stream_id="offline_monoid_rig")
    v_a = [0] * EDGE_HIST_BINS
    v_b = [0] * EDGE_HIST_BINS
    v_c = [0] * EDGE_HIST_BINS
    v_a[96] = 5
    v_a[102] = 2
    v_b[96] = 3
    v_b[90] = 4
    v_c[102] = 7

    # Ring stays strictly bounded at 16 slots even when > 16 offline epochs arrive
    for ep in range(24):
        res = sink.stage_offline_epoch(ep, v_a)
        assert res["ok"] is True
        assert res["ring_len"] <= OFFLINE_MERGE_RING_SLOTS
    assert len(sink.offline_merge_ring) == OFFLINE_MERGE_RING_SLOTS == 16

    # Same-epoch staging merges in place
    m_res = sink.stage_offline_epoch(23, v_b)
    assert m_res["merged_in_place"] is True

    # Commutative & associative pair merge
    m_abc = sink.merge_epoch_pairs_commutative([(42, v_a), (42, v_b), (42, v_c)])
    m_cba = sink.merge_epoch_pairs_commutative([(42, v_c), (42, v_b), (42, v_a)])
    assert m_abc == m_cba
    assert m_abc[42][96] == 8 and m_abc[42][102] == 9 and m_abc[42][90] == 4

    # Detector circular slab merge commutativity
    det_ab = HardenedEdgeQuantileVilleDetector(u_sys=1.0)
    det_ba = HardenedEdgeQuantileVilleDetector(u_sys=1.0)
    assert det_ab.merge_epoch_histogram(10, v_a) is True
    assert det_ab.merge_epoch_histogram(10, v_b) is True
    assert det_ba.merge_epoch_histogram(10, v_b) is True
    assert det_ba.merge_epoch_histogram(10, v_a) is True
    assert det_ab.export_epoch_histogram(10) == det_ba.export_epoch_histogram(10)


def test_v1721_non_vacuous_single_point_mutant_kill_ratio_one() -> None:
    rep = run_edge_mutant_kill_audit()
    assert rep["ok"] is True
    assert rep["baseline_passed"] is True
    assert rep["mutants_total"] >= 5
    assert rep["mutants_killed"] == rep["mutants_total"]
    assert rep["edge_mutant_kill_ratio"] == 1.0


def test_v1721_meta_scar_collider_vol2_entries_scanned_and_sidecar_fallback(
    tmp_path: Path,
) -> None:
    live_res = SecondOrderMetaScarCollider().mine_meta_scars(None, repo_root=REPO_ROOT)
    assert live_res["ok"] is True
    assert int(live_res["vol2_entries_scanned"]) > 0
    assert int(live_res["meta_scar_classes_discovered"]) >= 2

    # Synthetic container layout with ONLY sidecars/latest_capsule.json (no VOL-II markdown or ledger)
    sidecar_only = tmp_path / "app_sidecar_only"
    sc_dir = sidecar_only / "docs" / "dreamland" / "sidecars"
    sc_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json", sc_dir / "latest_capsule.json")
    fb_res = SecondOrderMetaScarCollider().mine_meta_scars(None, repo_root=sidecar_only)
    assert fb_res["ok"] is True
    assert int(fb_res["vol2_entries_scanned"]) > 0
    assert int(fb_res["meta_scar_classes_discovered"]) >= 2


def test_v1721_readonly_nocturnal_and_postcard_merkle_anchored_idempotency() -> None:
    from dreamland.guardrail_cartographer import _resolve_merkle_anchor

    mh1, utc1 = _resolve_merkle_anchor(REPO_ROOT)
    mh2, utc2 = _resolve_merkle_anchor(REPO_ROOT)
    assert mh1 == mh2 and bool(mh1)
    assert utc1 == utc2 and bool(utc1)

    n1 = run_nocturnal_odyssey_v172_audit(repo_root=REPO_ROOT, num_branches=16, use_jax=False, write_docs=False)
    n2 = run_nocturnal_odyssey_v172_audit(repo_root=REPO_ROOT, num_branches=16, use_jax=False, write_docs=False)
    assert n1["ok"] is True and n2["ok"] is True
    assert n1["generated_at_utc"] == n2["generated_at_utc"] == utc1
    assert n1["morning_postcard_sha256"] == n2["morning_postcard_sha256"]
    assert bool(n1["morning_postcard_sha256"])

    p1 = build_morning_adventure_postcard_v172(n1, repo_root=REPO_ROOT, write_markdown=False)
    p2 = build_morning_adventure_postcard_v172(n2, repo_root=REPO_ROOT, write_markdown=False)
    assert p1["generated_at_utc"] == p2["generated_at_utc"] == utc1
    assert p1["markdown_sha256"] == p2["markdown_sha256"] == n1["morning_postcard_sha256"]


def test_v1721_unfrozen_flag_alignment_and_git_head_refresh(_v1721_shared_runtime) -> None:
    _store, svc, _client = _v1721_shared_runtime
    ds_res = svc.call_tool("dream", {"mode": "DREAMSTEM", "action": "DREAMSTEM_AUDIT"})
    pm_res = svc.call_tool("dream", {"mode": "PMEL_METROLOGY", "action": "PMEL_FIRST_POWER_INTERLOCK"})
    for res in (ds_res, pm_res):
        assert res["ok"] is True
        assert res["synthetic_physics_churn_frozen"] is False
        assert res["conj_auto_116_reserved_unminted"] is True
        assert int(res["total_theorems_indexed"]) >= 118

    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(REPO_ROOT), text=True).strip()
    p_parent = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=str(REPO_ROOT), capture_output=True, text=True, check=False)
    parent_sha = p_parent.stdout.strip() if p_parent.returncode == 0 else "0" * 40
    refreshed = refresh_workstation_git_head({"git_head_sha": parent_sha}, repo_root=REPO_ROOT)
    assert refreshed["git_head_sha"] == head_sha
    assert len(refreshed["git_head_sha"]) == 40
    refreshed_empty = refresh_workstation_git_head({"git_head_sha": ""}, repo_root=REPO_ROOT)
    assert refreshed_empty["git_head_sha"] == head_sha


def test_v1721_dream_zero_refresh_routes_health_console_and_sse(
    _v1721_shared_runtime,
    readonly_repo_capsule: dict,
) -> None:
    store, svc, client = _v1721_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    routes = (
        ("dream", {"mode": "EDGE_WAKE_DAEMON", "action": "EDGE_WAKE_SABOTEUR_HARDENING_AUDIT"}),
        ("dream_reality_transducer", {"action": "EDGE_WAKE_SABOTEUR_HARDENING_AUDIT"}),
        ("dream_sovereign_horizon", {"action": "EDGE_WAKE_SABOTEUR_HARDENING_AUDIT"}),
        ("dream_wake_recall", {"action": "EDGE_WAKE_SABOTEUR_HARDENING_AUDIT"}),
    )
    for tool_name, args in routes:
        res = svc.call_tool(tool_name, args)
        assert res["ok"] is True
        assert res["overlay_mutated"] is False
        assert res["plan_id"] == "PLAN-83"
        assert res["zero_iqr_quantized_crashes"] == 0
        assert res["year2255_clock_poison_defeated"] is True
        assert res["plateau_shift_wakes_emitted"] == 1
        assert res["nan_barrier_quarantined"] is True
        assert res["fenced_cas_and_taint_attacks_blocked"] is True
        assert res["edge_mutant_kill_ratio"] == 1.0
        assert res["net_retained_heap_bytes_10k"] == 0
        assert res["vol2_entries_scanned"] > 0
        assert res["readonly_audit_digest_idempotent"] is True
        assert res["actual_spend_executed_usd"] == 0.0

    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen

    hd = client.get("/health").json()
    assert hd["version"] == "23.1.0"
    assert hd["tool_count"] == 10
    assert hd["edge_hardening_v1721_ready"] is True
    assert hd["zero_iqr_quantized_crashes"] == 0
    assert hd["year2255_clock_poison_defeated"] is True
    assert hd["plateau_shift_wakes_emitted"] == 1
    assert hd["nan_barrier_quarantined"] is True
    assert hd["fenced_cas_and_taint_attacks_blocked"] is True
    assert hd["edge_mutant_kill_ratio"] == 1.0
    assert hd["net_retained_heap_bytes_10k"] == 0
    assert hd["vol2_entries_scanned"] > 0
    assert hd["readonly_audit_digest_idempotent"] is True
    assert hd["conj_auto_116_reserved_unminted"] is True
    assert hd["actual_spend_executed_usd"] == 0.0

    html_doc = client.get("/console").text
    assert 'id="edge-hardening-v1721-badge"' in html_doc
    assert 'id="edge-hardening-v1721-card"' in html_doc

    sse_text = client.get("/console/events?once=true").text
    assert "event: edge_hardening_v1721_telemetry" in sse_text
    assert '"edge_hardening_v1721_ready":true' in sse_text

    ew_cap = readonly_repo_capsule.get("edge_hardening_v1721_telemetry") or {}
    assert int(readonly_repo_capsule.get("max_plan_id", 0)) >= 83
    assert ew_cap.get("conj_auto_116_reserved_unminted") is True
    assert ew_cap.get("year2255_clock_poison_defeated") is True
    assert ew_cap.get("edge_mutant_kill_ratio") == 1.0
    assert ew_cap.get("net_retained_heap_bytes_10k") == 0
    assert int(ew_cap.get("vol2_entries_scanned", 0)) > 0
    open_ids = set(ew_cap.get("active_open_spark_ids") or [])
    assert {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}.issubset(open_ids)


# ==============================================================================
# Tier 2: Deep Tests (`-m deep`, 4 tests -> >= 113 total deep tests in <= 120.0s)
# ==============================================================================


@pytest.mark.deep
def test_v1721_deep_randomized_saboteur_multi_organ_fuzz_campaign() -> None:
    rng = np.random.default_rng(20261721)
    det = HardenedEdgeQuantileVilleDetector(u_sys=1.0, cooldown_ticks=24)
    daemon = SurpriseGatedEdgeWakeDaemon(stream_id="fuzz_multi_organ_rig")
    toa_nom = _nominal_hw02d_toa_us()

    ts_ns = 1_000_000_000_000
    step_ns = 100_000_000
    clock_us = 1_000_000
    seq = 1
    for i in range(2500):
        # Mix resting 12-bit quantized plateaus, single-frame year-2255 jumps, NaN/Inf bursts,
        # 2-frame corroborated gaps, and true step shifts
        if i in (400, 950, 1750):
            # Single-frame year-2255 poison
            assert det.observe_tick(2048.0, 9_000_000_000_000_000_000) == -2
            p_line = build_multimodal_organ_frame(
                seq=seq, clock_us=9_000_000_000_000_000, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60
            )
            seq += 1
            assert daemon.ingest_frame(p_line)["quarantined"] is True
            continue
        if i in (600, 1200, 1900):
            # IEEE-754 NaN / Inf burst
            for bad in (float("nan"), float("inf"), float("-inf")):
                assert det.observe_tick(bad, ts_ns) == -1
            assert daemon.ingest_observation(
                {
                    "type": "MULTIMODAL_ORGAN_OBS",
                    "seq": seq,
                    "clock_us": clock_us,
                    "z_opt_m": float("nan"),
                    "d_ac_m": 0.60,
                    "toa_us": toa_nom,
                    "r_enc_m": 0.60,
                    "r_opt_m": 0.60,
                }
            )["quarantined"] is True
            seq += 1
            continue
        if i == 1400:
            # 2-frame corroborated +2h gap on both detector and multi-organ daemon
            ts_ns += 7_200_000_000_000
            clock_us += 7_200_000_000
            assert det.observe_tick(2048.0, ts_ns) == -2
            ts_ns += step_ns
            assert det.observe_tick(2048.0, ts_ns) >= 0
            g1 = build_multimodal_organ_frame(
                seq=seq, clock_us=clock_us, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60
            )
            seq += 1
            assert daemon.ingest_frame(g1)["quarantined"] is True
            clock_us += 100_000
            g2 = build_multimodal_organ_frame(
                seq=seq, clock_us=clock_us, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60
            )
            seq += 1
            assert daemon.ingest_frame(g2)["ok"] is True
            clock_us += 100_000
            continue

        if 2000 <= i < 2250:
            val = 2075.0 + float(rng.normal(0.0, 0.25))
        elif i < 500:
            val = 2048.0 + (1.0 if i % 19 == 0 else 0.0)
        else:
            val = 2048.0 + float(rng.normal(0.0, 0.3))
        rc = det.observe_tick(val, ts_ns)
        assert rc in (0, 1)
        if i % 10 == 0:
            line = build_multimodal_organ_frame(
                seq=seq, clock_us=clock_us, z_opt_m=0.60, d_ac_m=0.60, toa_us=toa_nom, r_enc_m=0.60, r_opt_m=0.60
            )
            seq += 1
            assert daemon.ingest_frame(line)["ok"] is True
            clock_us += 100_000
        ts_ns += step_ns

    assert det.quarantined_nan_count >= 9
    assert det.quarantined_clock_count >= 3
    assert det.corroborated_epoch_jumps >= 1
    assert det.wakes_emitted >= 1
    assert math.isfinite(det.ville_gate.log2_v_tilde)
    assert daemon.quarantined_clock_frames_count >= 3
    assert daemon.corroborated_epoch_jumps >= 1
    assert daemon.quarantined_nan_inf_count >= 3
    assert measure_edge_detector_heap_10k_bytes(force_uncached=True) == 0


@pytest.mark.deep
def test_v1721_deep_cli_edge_wake_and_mcp_server_smoke() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    for action in ("audit", "mutant-kill"):
        proc = subprocess.run(
            [sys.executable, "-m", "dreamland.cli", "edge-wake", "--action", action, "--repo-root", str(REPO_ROOT), "--json"],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert proc.returncode == 0, proc.stderr
        doc = json.loads(proc.stdout)
        assert doc["ok"] is True
        assert doc["action"] == action
        assert float(doc["edge_mutant_kill_ratio"]) == 1.0

    smoke = subprocess.run(
        [sys.executable, "-m", "dream_mcp.server", "--smoke"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert smoke.returncode == 0, smoke.stderr
    assert "SMOKE_OK Dream 2025-11-25 10 version=23.1.0" in smoke.stdout


@pytest.mark.deep
def test_v1721_deep_synthetic_container_app_vol2_and_cross_process_digest_idempotency(
    tmp_path: Path,
) -> None:
    app_root = tmp_path / "app_root"
    j_dst = app_root / "docs" / "dreamland" / "journals"
    s_dst = app_root / "docs" / "dreamland" / "sidecars"
    j_dst.mkdir(parents=True, exist_ok=True)
    s_dst.mkdir(parents=True, exist_ok=True)
    # Mirror Dockerfile /app layout: chronicles_ledger.jsonl + sidecars (explicitly omitting VOL-II_FAILURES.md)
    shutil.copy2(REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl", j_dst / "chronicles_ledger.jsonl")
    shutil.copy2(REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json", s_dst / "latest_capsule.json")
    shutil.copy2(REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json", s_dst / "latest_svd_core.json")

    script = (
        "import json, sys; from pathlib import Path; "
        "from dreamland.guardrail_cartographer import SecondOrderMetaScarCollider, run_nocturnal_odyssey_v172_audit; "
        "root = Path(sys.argv[1]); "
        "ms = SecondOrderMetaScarCollider().mine_meta_scars(None, repo_root=root); "
        "noc = run_nocturnal_odyssey_v172_audit(repo_root=root, num_branches=16, use_jax=False, write_docs=False); "
        "print(json.dumps({'vol2': ms['vol2_entries_scanned'], 'sha': noc['morning_postcard_sha256'], 'ts': noc['generated_at_utc']}))"
    )
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    out1 = json.loads(
        subprocess.check_output([sys.executable, "-c", script, str(app_root)], cwd=str(app_root), env=env, text=True, timeout=60)
    )
    out2 = json.loads(
        subprocess.check_output([sys.executable, "-c", script, str(app_root)], cwd=str(app_root), env=env, text=True, timeout=60)
    )
    assert int(out1["vol2"]) > 0
    assert int(out1["vol2"]) == int(out2["vol2"])
    assert out1["sha"] == out2["sha"] and bool(out1["sha"])
    assert out1["ts"] == out2["ts"]


@pytest.mark.deep
def test_v1721_deep_two_pass_idempotent_edge_hardening_v1721_epoch_sandbox(
    tmp_path: Path,
) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness
    from dreamland.journals import CognitiveJournalEngine

    jcopy = tmp_path / "journals"
    scopy = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jcopy)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", scopy)
    sc_path = tmp_path / "AUTONOMY_SCORECARD.md"
    omni_dir = tmp_path / "omnibus"
    omni_dir.mkdir(parents=True, exist_ok=True)

    r1 = FreeRunningAutonomyHarness.run_edge_hardening_v1721_epoch(
        journals_dir=jcopy,
        sidecars_dir=scopy,
        capsule_path=scopy / "latest_capsule.json",
        scorecard_path=sc_path,
        omnibus_v172_path=omni_dir / "NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        morning_postcard_path=scopy / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={"passed": 548, "failed": 0, "full_suite_duration_s": 9.8},
        deep_tier_pytest_passed=114,
        deep_tier_duration_s=60.0,
    )
    assert r1["ok"] is True
    tel = r1["edge_hardening_v1721_telemetry"]
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["total_theorems_indexed"] >= 118
    assert tel["zero_iqr_quantized_crashes"] == 0
    assert tel["year2255_clock_poison_defeated"] is True
    assert tel["plateau_shift_wakes_emitted"] == 1
    assert tel["nan_barrier_quarantined"] is True
    assert tel["fenced_cas_and_taint_attacks_blocked"] is True
    assert tel["edge_mutant_kill_ratio"] == 1.0
    assert tel["net_retained_heap_bytes_10k"] == 0
    assert tel["vol2_entries_scanned"] > 0
    assert tel["readonly_audit_digest_idempotent"] is True
    assert tel["inline_completion_bytes"] <= 24576
    assert r1["acceptance_predicate_report"]["passed"] is True
    assert r1["wake_capsule"]["pmel_v163_telemetry"]["synthetic_physics_churn_frozen"] is False
    assert r1["wake_capsule"]["dreamstem_v164_telemetry"]["synthetic_physics_churn_frozen"] is False
    n_entries_1 = len(CognitiveJournalEngine(jcopy).entries)

    # Pass 2 MUST be strictly idempotent (zero duplicate journal entries & identical Merkle head)
    r2 = FreeRunningAutonomyHarness.run_edge_hardening_v1721_epoch(
        journals_dir=jcopy,
        sidecars_dir=scopy,
        capsule_path=scopy / "latest_capsule.json",
        scorecard_path=sc_path,
        omnibus_v172_path=omni_dir / "NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        morning_postcard_path=scopy / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={"passed": 548, "failed": 0, "full_suite_duration_s": 9.8},
        deep_tier_pytest_passed=114,
        deep_tier_duration_s=60.0,
    )
    assert r2["ok"] is True
    n_entries_2 = len(CognitiveJournalEngine(jcopy).entries)
    assert n_entries_2 == n_entries_1
    assert r2["merkle_head_sha256"] == r1["merkle_head_sha256"]

"""Tests for Project Dreamland v16.4.0 (WO-DRM-018):
DreamStem Tile-4 Two-Tier Metabolic Nervous System:
- 30.0s Multi-Rate Pre-Trigger Causal Ring Buffer (< 8 MiB RAM, TaintLevel=3,
  NaN/Inf/backward-clock quarantine, left-continuous zero-lookahead alignment,
  causal_packet_sha256 sealing, refractory cooldown hysteresis),
- ISO GUM-Normalized Sleeping-Changepoint Ville Supermartingale Wake Gate
  (GUMUncertaintyEngine Jacobian parity, Huber c_hub=3.5 >= 10-sigma EMI immunity,
  4x stereo range heteroscedastic immunity, >= 10,000-step deep-sleep readiness,
  <= 0.5s MAP onset localization, strict 0 < V_tilde_t < V_t dominance),
- Top-Down Cortical-to-Brainstem Z3 Habituation Downlink & DRP-STEM/1.0 Q16.16
  60-byte CRC-16-CCITT MCU Binary Protocol (7/7 sabotage traps with 100% Z3/Python
  parity, zero eval(), C11/C++17 bit-exact Q16.16 execution parity, 4-epoch
  Selective Habituation Without Sensory Deafness),
- CLI, zero-refresh @Dream routing, /console Tile-4 SSE badge, and PLAN-78 continuity.
"""

from __future__ import annotations

import ast
import json
import math
import shutil
import struct
import subprocess
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings, compute_pkce_s256
from dream_mcp.scrubber import scrub_text
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cli import _build_v2_parser, _run_v2_subcommand
from dreamland.dreamstem import (
    DEFAULT_COOLDOWN_NS,
    DEFAULT_HORIZON_NS,
    DEFAULT_MAX_FRAMES_PER_CHANNEL,
    DREAMSTEM_ARCH_DOC_REL,
    DREAMSTEM_CHANNELS,
    DRP_STEM_CH_ALL_MASK,
    DRP_STEM_CH_OPT_ACOUSTIC,
    DRP_STEM_CH_PENDULUM_ENC,
    DRP_STEM_FRAME_BYTES,
    DRP_STEM_HEADER_REL,
    DRP_STEM_MAX_FRAME_BYTES,
    DRP_STEM_SPEC_DOC_REL,
    MAX_RING_MEMORY_BYTES,
    BrainstemForwardPredictor,
    CorticalHabituationDownlink,
    GUMNormalizedVilleWakeGate,
    PreTriggerCausalRingBuffer,
    Z3HabituationSafetyGate,
    build_canonical_conj106_habituation_spec,
    float_to_q16,
    q16_to_float,
    run_deep_sleep_onset_assay,
    run_emi_and_heteroscedastic_assays,
    simulate_dreamstem_four_epoch_lifecycle,
    verify_causal_ring_30s_invariants,
    verify_gum_covariance_parity_with_pmel,
)
from dreamland.edge_wake_daemon import run_edge_wake_assay
from dreamland.embodied_io import crc16_ccitt

REPO_ROOT = Path(__file__).resolve().parents[1]
_TEST_MASTER_KEY = "dreamstem-v164-test-master-key-0123456789abcdef0123456789abcdef"
_TEST_PASSCODE = "dreamstem-v164-owner-passcode"


@pytest.fixture(scope="module")
def _v164_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=_TEST_MASTER_KEY, owner_passcode=_TEST_PASSCODE),
        engine=svc._get_engine(),
    )
    client = TestClient(app)
    return store, svc, client


@pytest.fixture(scope="module")
def _v164_lifecycle_report():
    return simulate_dreamstem_four_epoch_lifecycle()


@pytest.fixture(scope="module")
def _v164_emi_het_report():
    return run_emi_and_heteroscedastic_assays()


# ---------------------------------------------------------------------------
# Tier 1: Fast Unit Tests (14 tests -> 475 >= 472 total fast tests in <= 12.5s)
# ---------------------------------------------------------------------------


def test_v164_version_sorted_tools_and_gemini_line_bounds() -> None:
    assert VERSION == "21.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300, f"GEMINI.md lines={len(gemini_lines)} outside [180, 300]"

    # AST check: strictly zero eval() or exec() calls in src/dreamland/dreamstem.py
    tree = ast.parse((REPO_ROOT / "src/dreamland/dreamstem.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in ("eval", "exec"), f"Forbidden {node.func.id}() call in dreamstem.py"


def test_causal_ring_30s_horizon_eviction_and_memory_ceiling() -> None:
    ring = PreTriggerCausalRingBuffer(
        horizon_ns=DEFAULT_HORIZON_NS,
        max_frames_per_channel=DEFAULT_MAX_FRAMES_PER_CHANNEL,
    )
    # Ingest 45 seconds of 20 Hz frames (900 frames) -> oldest 15s must be evicted
    dt_ns = 50_000_000  # 50 ms
    for idx in range(900):
        t_ns = (idx + 1) * dt_ns
        res = ring.append_frame(
            "hw02d_tetra",
            timestamp_ns=t_ns,
            values={"r_acoustic_m": 1.0, "temp_c": 20.0},
        )
        assert res["ok"] is True
        assert res["quarantined"] is False
        assert res["taint_level"] == 3
        assert res["taint_namespace"] == "sensory.raw.dreamstem.hw02d_tetra"

    ring_status = ring.status()
    assert set(ring_status["channels"]) == set(DREAMSTEM_CHANNELS)
    assert ring_status["horizon_ns"] == 30_000_000_000
    assert ring_status["max_frames_per_channel"] == 6000
    assert ring_status["frames_evicted"] > 200
    assert ring_status["spans_ns"]["hw02d_tetra"] <= DEFAULT_HORIZON_NS
    assert ring.estimate_memory_bytes() < MAX_RING_MEMORY_BYTES
    assert ring_status["memory_under_8mib"] is True

    # Unknown channel must be quarantined cleanly without poisoning the ring
    bad_ch = ring.append_frame("unknown_channel", timestamp_ns=50_000_000_000, values={"x": 1.0})
    assert bad_ch["ok"] is False
    assert bad_ch["quarantined"] is True
    assert bad_ch["reason"] == "UNKNOWN_CHANNEL"


def test_causal_ring_quarantines_nan_inf_and_backward_clock_without_poisoning() -> None:
    ring = PreTriggerCausalRingBuffer()
    ok1 = ring.append_frame("hw01_xreal", timestamp_ns=1_000_000_000, values={"z_m": 1.25})
    assert ok1["ok"] is True

    q_nan = ring.append_frame("hw01_xreal", timestamp_ns=2_000_000_000, values={"z_m": float("nan")})
    q_pos_inf = ring.append_frame("hw01_xreal", timestamp_ns=2_100_000_000, values={"z_m": float("inf")})
    q_neg_inf = ring.append_frame("hw01_xreal", timestamp_ns=2_200_000_000, values={"z_m": float("-inf")})
    q_neg_ts = ring.append_frame("hw01_xreal", timestamp_ns=-50, values={"z_m": 1.25})
    q_back_ts = ring.append_frame("hw01_xreal", timestamp_ns=999_999_999, values={"z_m": 1.25})

    for q_res in (q_nan, q_pos_inf, q_neg_inf, q_neg_ts, q_back_ts):
        assert q_res["ok"] is False
        assert q_res["quarantined"] is True

    # Subsequent valid monotonic frame must still succeed without poisoning
    ok2 = ring.append_frame("hw01_xreal", timestamp_ns=3_000_000_000, values={"z_m": 1.30})
    assert ok2["ok"] is True
    st = ring.status()
    assert st["quarantined_frames_count"] == 5
    assert st["depths"]["hw01_xreal"] == 2


def test_causal_wake_packet_split_left_continuous_alignment_and_cooldown_hysteresis() -> None:
    inv = verify_causal_ring_30s_invariants()
    assert inv["causal_ring_30s_horizon_verified"] is True
    assert inv["zero_future_lookahead_verified"] is True
    assert inv["horizon_span_s"] <= 30.0
    assert inv["memory_under_8mib"] is True
    assert inv["quarantined_frames_count"] >= 4
    assert inv["cooldown_suppressed_count"] >= 1
    assert len(inv["causal_packet_sha256"]) == 64

    # Direct left-continuous alignment & cooldown verification
    ring = PreTriggerCausalRingBuffer(cooldown_ns=DEFAULT_COOLDOWN_NS)
    for k in range(1, 21):
        t_ns = k * 1_000_000_000
        ring.append_frame("hw01_xreal", timestamp_ns=t_ns, values={"z_m": 1.0 + 0.01 * k})
        if k % 2 == 0:
            ring.append_frame("host_linux", timestamp_ns=t_ns, values={"temp_c": 22.0})

    pkt, meta = ring.freeze_wake_packet(
        tau_wake_ns=20_000_000_000,
        tau_onset_ns=15_000_000_000,
        ville_log2_wealth=11.5,
    )
    assert pkt is not None and meta["ok"] is True
    assert pkt.zero_future_lookahead_verified is True
    assert len(pkt.causal_packet_sha256) == 64
    assert all(f["timestamp_ns"] < 15_000_000_000 for f in pkt.pre_onset_baseline["hw01_xreal"])
    assert all(15_000_000_000 <= f["timestamp_ns"] <= 20_000_000_000 for f in pkt.active_anomaly["hw01_xreal"])
    for row in pkt.aligned_timeline:
        t_q = row["query_timestamp_ns"]
        for ch_entry in row["channels"].values():
            if ch_entry is not None:
                assert ch_entry["source_timestamp_ns"] <= t_q
                assert ch_entry["age_ns"] >= 0

    # Duplicate wake inside cooldown window must be suppressed
    pkt2, meta2 = ring.freeze_wake_packet(
        tau_wake_ns=21_000_000_000,
        tau_onset_ns=20_500_000_000,
        ville_log2_wealth=12.0,
    )
    assert pkt2 is None
    assert meta2["suppressed_by_cooldown"] is True


def test_edge_wake_daemon_integrates_pretrigger_causal_ring_backward_compatibly() -> None:
    rep = run_edge_wake_assay(seed=20261400)
    assert rep["ok"] is True
    d_st = rep["daemon_status"]
    assert d_st["idle_cloud_spend_usd"] == 0.0
    ring_st = d_st["pretrigger_ring_status"]
    assert ring_st["memory_under_8mib"] is True
    assert ring_st["packets_frozen_count"] >= 1


def test_gum_ville_gate_dominance_v_tilde_lt_v_full_and_gum_jacobian_parity() -> None:
    parity = verify_gum_covariance_parity_with_pmel()
    assert parity["parity_verified"] is True
    assert parity["max_rel_diff"] < 1e-6
    assert parity["var_ratio_far_to_near"] > 15.0

    gate = GUMNormalizedVilleWakeGate()
    assert math.exp(gate.log_v_full) == pytest.approx(1.0)
    rng = np.random.default_rng(20261645)
    for idx in range(120):
        res = gate.step(
            residual=float(rng.normal(0.0, 0.002)),
            u_c=0.002,
            timestamp_ns=(idx + 1) * 50_000_000,
        )
        assert res["dominance_v_tilde_lt_v_full"] is True
        assert 0.0 < math.exp(gate.log_v_tilde) < math.exp(gate.log_v_full)
        assert res["log2_v_tilde"] < res["log2_v_full"]


def test_gum_ville_10sigma_single_and_double_emi_glitch_immunity(_v164_emi_het_report) -> None:
    rep = _v164_emi_het_report
    assert rep["emi_glitch_immunity_verified"] is True
    assert rep["emi_clamped_wakes"] == 0
    assert rep["emi_unclipped_false_wake"] is True

    # Confirm sustained real 4.5-sigma anomaly wakes promptly even with Huber c_hub=3.5
    gate = GUMNormalizedVilleWakeGate()
    woke = False
    for idx in range(80):
        val = 0.0 if idx < 25 else 4.5 * 0.002
        out = gate.step(residual=val, u_c=0.002, timestamp_ns=(idx + 1) * 50_000_000)
        if out["wake_triggered"]:
            woke = True
            break
    assert woke is True


def test_gum_ville_4x_stereo_range_heteroscedastic_immunity_vs_fixed_sigma_false_alarm(_v164_emi_het_report) -> None:
    rep = _v164_emi_het_report
    assert rep["heteroscedastic_gum_immunity_verified"] is True
    assert rep["raw_variance_inflation_ratio"] > 15.0
    assert rep["gum_normalized_wakes"] == 0
    assert rep["fixed_sigma_baseline_false_wake"] is True
    assert rep["fixed_sigma_false_wake_step"] is not None


def test_z3_habituation_safety_gate_catches_all_sabotage_traps_with_python_parity() -> None:
    suite = Z3HabituationSafetyGate().run_habituation_sabotage_suite()
    assert suite["ok"] is True
    assert suite["z3_available"] is True
    assert suite["z3_python_parity_100pct"] is True
    assert suite["habituation_sabotage_traps_caught"] == 7
    assert suite["habituation_sabotage_traps_caught"] >= 6
    for row in suite["traps"]:
        assert row["caught"] is True
        assert row["z3_python_parity_ok"] is True
        if row["trap_id"] != "TRAP_5_NAN_OR_LOOKAHEAD_RING_FRAME":
            assert row["z3_status"] == "UNSAT"


def test_drp_stem_v1_q16_16_binary_frame_crc16_and_zero_eval_predictor() -> None:
    spec = build_canonical_conj106_habituation_spec(epoch_generation=1)
    dl = CorticalHabituationDownlink().compile_downlink(spec, last_epoch_generation=0)
    assert dl["ok"] is True
    assert dl["binary_frame_bytes"] == DRP_STEM_FRAME_BYTES == 60
    assert dl["wire_json_bytes"] <= DRP_STEM_MAX_FRAME_BYTES
    assert dl["within_256b_ceiling"] is True

    raw = bytes.fromhex(dl["binary_frame_hex"])
    pred = BrainstemForwardPredictor()
    res_ok = pred.apply_binary_frame(raw)
    assert res_ok["ok"] is True and res_ok["status"] == "DRP_STEM_OK"

    # Evaluate CONJ-AUTO-106 thermal prediction at T=38 C (+18 C above 20 C), Z=1.2 m
    y_pred = pred.predict_float(DRP_STEM_CH_OPT_ACOUSTIC, 38.0, 1.2)
    expected = -(1.0 / 586.30) * 18.0 * 1.2
    assert y_pred == pytest.approx(expected, abs=5e-4)
    # Orthogonal unmasked channel must remain untouched (0.0 prediction)
    assert pred.predict_float(DRP_STEM_CH_PENDULUM_ENC, 38.0, 1.2) == 0.0

    # Mutated CRC must fail
    bad_crc = bytearray(raw)
    bad_crc[-1] ^= 0xFF
    assert pred.apply_binary_frame(bytes(bad_crc))["status"] == "DRP_STEM_ERR_CRC16"

    # Replaying same epoch_generation=1 must fail as stale
    assert pred.apply_binary_frame(raw)["status"] == "DRP_STEM_ERR_STALE_EPOCH"

    # Re-CRC'd sabotaged frames must be blocked by MCU gate checks
    def _re_crc(buf: bytearray) -> bytes:
        c = crc16_ccitt(bytes(buf[:58]))
        struct.pack_into("<H", buf, 58, c)
        return bytes(buf)

    # Taint != 0 with fresh epoch=2
    bad_taint = bytearray(raw)
    struct.pack_into("<I", bad_taint, 8, 2)
    bad_taint[12] = 3
    assert pred.apply_binary_frame(_re_crc(bad_taint))["status"] == "DRP_STEM_ERR_TAINT"

    # Global sensory deafness mask 0x07 with fresh epoch=3
    bad_deaf = bytearray(raw)
    struct.pack_into("<I", bad_deaf, 8, 3)
    bad_deaf[13] = DRP_STEM_CH_ALL_MASK
    assert pred.apply_binary_frame(_re_crc(bad_deaf))["status"] == "DRP_STEM_ERR_DEAFNESS_MASK"

    # Hypervisor relaxation u_max > 0.65 with fresh epoch=4
    bad_hyp = bytearray(raw)
    struct.pack_into("<I", bad_hyp, 8, 4)
    struct.pack_into("<i", bad_hyp, 16, float_to_q16(0.90))
    assert pred.apply_binary_frame(_re_crc(bad_hyp))["status"] == "DRP_STEM_ERR_HYPERVISOR"

    # Variance-inflating ratio >= 1.0 with fresh epoch=5
    bad_var = bytearray(raw)
    struct.pack_into("<I", bad_var, 8, 5)
    struct.pack_into("<i", bad_var, 52, float_to_q16(1.05))
    assert pred.apply_binary_frame(_re_crc(bad_var))["status"] == "DRP_STEM_ERR_VAR_INFLATE"


def test_four_epoch_selective_habituation_without_sensory_deafness(_v164_lifecycle_report) -> None:
    lc = _v164_lifecycle_report
    assert lc["ok"] is True
    assert lc["top_down_habituation_downlink_verified"] is True
    assert lc["selective_habituation_non_deafness_verified"] is True
    assert lc["actual_spend_executed_usd"] == 0.0
    assert lc["epoch1_calm_baseline"]["wakes"] == 0
    assert lc["epoch2_thermal_draft_wake"]["wake_triggered"] is True
    assert lc["epoch2_thermal_draft_wake"]["zero_future_lookahead_verified"] is True
    assert lc["downlink_installed"]["apply_status"] == "DRP_STEM_OK"
    assert lc["epoch3_larger_weather_front_habituated"]["state"] == "CALM_HABITUATED"
    assert lc["epoch3_larger_weather_front_habituated"]["wakes"] == 0
    assert lc["epoch4_orthogonal_novel_anomaly_wake"]["wake_triggered"] is True
    assert lc["epoch4_orthogonal_novel_anomaly_wake"]["zero_future_lookahead_verified"] is True


def test_cli_dreamstem_all_three_actions_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    parser = _build_v2_parser()
    for act in ("audit", "simulate-lifecycle", "compile-downlink"):
        parsed = parser.parse_args(["dreamstem", "--action", act, "--json"])
        assert parsed.command == "dreamstem"
        assert parsed.action == act
        assert parsed.json is True

        rc = _run_v2_subcommand(["dreamstem", "--action", act, "--repo-root", str(REPO_ROOT), "--json"])
        assert rc == 0
        out = capsys.readouterr().out
        doc = json.loads(out)
        assert doc["ok"] is True
        assert doc["action"] == act


def test_at_dream_zero_refresh_dreamstem_routing_across_modes_and_tools(_v164_shared_runtime) -> None:
    store, svc, _client = _v164_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    routes = (
        ("dream", {"mode": "DREAMSTEM", "action": "DREAMSTEM_AUDIT"}, "habituation_sabotage_audit"),
        ("dream", {"mode": "DREAMSTEM", "action": "DREAMSTEM_SIMULATE_LIFECYCLE"}, "lifecycle"),
        ("dream", {"mode": "DREAMSTEM", "action": "DREAMSTEM_COMPILE_DOWNLINK"}, "downlink"),
        ("dream", {"mode": "EDGE_WAKE_DAEMON", "action": "DREAMSTEM_AUDIT"}, "habituation_sabotage_audit"),
        ("dream", {"mode": "REALITY", "action": "DREAMSTEM_SIMULATE_LIFECYCLE"}, "lifecycle"),
        ("dream", {"mode": "HORIZON", "action": "DREAMSTEM_COMPILE_DOWNLINK"}, "downlink"),
        ("dream_reality_transducer", {"action": "DREAMSTEM_AUDIT"}, "habituation_sabotage_audit"),
        ("dream_sovereign_horizon", {"action": "DREAMSTEM_COMPILE_DOWNLINK"}, "downlink"),
    )
    for tool_name, args, expected_key in routes:
        res = svc.call_tool(tool_name, args)
        assert res["ok"] is True
        assert res["overlay_mutated"] is False
        assert res["causal_ring_30s_horizon_verified"] is True
        assert res["gum_ville_wake_gate_verified"] is True
        assert res["top_down_habituation_downlink_verified"] is True
        assert res["selective_habituation_non_deafness_verified"] is True
        assert res["habituation_sabotage_traps_caught"] >= 6
        assert res["actual_spend_executed_usd"] == 0.0
        assert res["auto_checkout_permitted"] is False
        assert expected_key in res

    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen


def test_console_health_sse_tile4_badge_and_sidecar_plan78_continuity(
    _v164_shared_runtime,
    readonly_repo_capsule: dict,
) -> None:
    _store, _svc, client = _v164_shared_runtime
    hd = client.get("/health").json()
    assert hd["version"] == "21.0.0"
    assert hd["tool_count"] == 10
    assert hd["dreamstem_v164_ready"] is True
    assert hd["causal_ring_30s_horizon_verified"] is True
    assert hd["gum_ville_wake_gate_verified"] is True
    assert hd["emi_glitch_immunity_verified"] is True
    assert hd["heteroscedastic_gum_immunity_verified"] is True
    assert hd["top_down_habituation_downlink_verified"] is True
    assert hd["selective_habituation_non_deafness_verified"] is True
    assert hd["habituation_sabotage_traps_caught"] >= 6
    assert hd["actual_spend_executed_usd"] == 0.0
    assert hd["auto_checkout_permitted"] is False

    html_doc = client.get("/console").text
    assert 'id="dreamstem-tile4-badge"' in html_doc
    assert 'id="dreamstem-v164-card"' in html_doc

    sse_text = client.get("/console/events?once=true").text
    assert "event: dreamstem_v164_telemetry" in sse_text
    assert '"dreamstem_v164_ready":true' in sse_text

    ds_cap = readonly_repo_capsule.get("dreamstem_v164_telemetry") or {}
    assert ds_cap.get("synthetic_physics_churn_frozen") is False
    assert int(ds_cap.get("total_theorems_indexed", 0)) >= 118
    assert ds_cap.get("conj_auto_116_reserved_unminted", True) is True
    assert "CONJ-AUTO-116" not in (readonly_repo_capsule.get("theorem_taste_index") or {})
    assert int(readonly_repo_capsule.get("max_mop_id", 0)) == 89
    assert int(readonly_repo_capsule.get("max_plan_id", 0)) >= 78
    assert ds_cap.get("causal_ring_30s_horizon_verified") is True
    assert ds_cap.get("gum_ville_wake_gate_verified") is True
    assert ds_cap.get("selective_habituation_non_deafness_verified") is True
    assert int(ds_cap.get("habituation_sabotage_traps_caught", 0)) >= 6
    open_ids = set(ds_cap.get("active_open_spark_ids") or [])
    assert {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}.issubset(open_ids)
    assert "SPARK-88C86B37" in set(ds_cap.get("pruned_closed_spark_ids") or [])


# ---------------------------------------------------------------------------
# Tier 2: Deep Tests (5 tests -> 87 >= 85 total deep tests in <= 120.0s)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_10000_quiet_steps_zero_blindness_and_sub_05s_map_onset_localization() -> None:
    rep = run_deep_sleep_onset_assay(quiet_steps=10_000, anomaly_steps=60, seed=20261641)
    assert rep["ok"] is True
    assert rep["quiet_steps"] == 10_000
    assert rep["quiet_false_wakes"] == 0
    assert rep["anomaly_wake_triggered"] is True
    assert rep["onset_localization_error_s"] <= 0.5
    assert rep["dominance_v_tilde_lt_v_full"] is True


@pytest.mark.deep
def test_deep_drp_stem_v1_c_and_cpp_header_compile_and_bit_exact_q16_16_execution(tmp_path: Path) -> None:
    header_dir = REPO_ROOT / "firmware/include"
    assert (header_dir / "drp_stem_v1.h").is_file()

    # 1. Verify strict C11 header syntax & static_assert
    c_src = tmp_path / "check_c11.c"
    c_src.write_text('#include "drp_stem_v1.h"\nint main(void){DrpStemBrainstemState s;drp_stem_state_init(&s);return 0;}\n', encoding="utf-8")
    c_bin = tmp_path / "check_c11"
    r_c = subprocess.run(
        ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", f"-I{header_dir}", str(c_src), "-o", str(c_bin)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r_c.returncode == 0, f"C11 compile failed: {r_c.stderr}"

    # 2. Build C++17 parity executable comparing drp_stem_v1.h bit-for-bit vs Python BrainstemForwardPredictor
    spec = build_canonical_conj106_habituation_spec(epoch_generation=1)
    dl = CorticalHabituationDownlink().compile_downlink(spec, last_epoch_generation=0)
    raw = bytes.fromhex(dl["binary_frame_hex"])

    py_pred = BrainstemForwardPredictor()
    assert py_pred.apply_binary_frame(raw)["status"] == "DRP_STEM_OK"
    test_grid = [
        (DRP_STEM_CH_OPT_ACOUSTIC, float_to_q16(20.0), float_to_q16(1.0)),
        (DRP_STEM_CH_OPT_ACOUSTIC, float_to_q16(38.0), float_to_q16(1.2)),
        (DRP_STEM_CH_OPT_ACOUSTIC, float_to_q16(5.0), float_to_q16(1.8)),
        (DRP_STEM_CH_OPT_ACOUSTIC, float_to_q16(-10.5), float_to_q16(2.1)),
        (DRP_STEM_CH_OPT_ACOUSTIC, float_to_q16(55.25), float_to_q16(2.5)),
        (DRP_STEM_CH_PENDULUM_ENC, float_to_q16(38.0), float_to_q16(1.2)),
    ]
    py_outputs = [py_pred.predict_q16(ch, x1, x2) for ch, x1, x2 in test_grid]

    bad_crc = bytearray(raw)
    bad_crc[-1] ^= 0x5A
    bad_deaf = bytearray(raw)
    struct.pack_into("<I", bad_deaf, 8, 2)
    bad_deaf[13] = DRP_STEM_CH_ALL_MASK
    struct.pack_into("<H", bad_deaf, 58, crc16_ccitt(bytes(bad_deaf[:58])))

    frame_bytes_cpp = ", ".join(str(b) for b in raw)
    bad_crc_cpp = ", ".join(str(b) for b in bad_crc)
    bad_deaf_cpp = ", ".join(str(b) for b in bad_deaf)
    grid_cpp = "\n".join(
        f"    std::cout << drp_stem_predict_q16(&st, {ch}u, {x1}, {x2}) << '\\n';"
        for ch, x1, x2 in test_grid
    )
    cpp_src = tmp_path / "check_cpp17.cpp"
    cpp_src.write_text(
        f"""#include <cstdint>
#include <iostream>
#include "drp_stem_v1.h"

int main() {{
    const uint8_t good_frame[60] = {{{frame_bytes_cpp}}};
    const uint8_t bad_crc[60] = {{{bad_crc_cpp}}};
    const uint8_t bad_deaf[60] = {{{bad_deaf_cpp}}};
    DrpStemBrainstemState st;
    drp_stem_state_init(&st);
    std::cout << static_cast<int>(drp_stem_validate_and_apply(good_frame, 60u, &st)) << '\\n';
    std::cout << static_cast<int>(drp_stem_validate_and_apply(bad_crc, 60u, &st)) << '\\n';
    std::cout << static_cast<int>(drp_stem_validate_and_apply(good_frame, 60u, &st)) << '\\n';
    std::cout << static_cast<int>(drp_stem_validate_and_apply(bad_deaf, 60u, &st)) << '\\n';
{grid_cpp}
    return 0;
}}
""",
        encoding="utf-8",
    )
    cpp_bin = tmp_path / "check_cpp17"
    r_cpp = subprocess.run(
        ["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", f"-I{header_dir}", str(cpp_src), "-o", str(cpp_bin)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r_cpp.returncode == 0, f"C++17 compile failed: {r_cpp.stderr}"

    run_res = subprocess.run([str(cpp_bin)], capture_output=True, text=True, check=True)
    nums = [int(line.strip()) for line in run_res.stdout.strip().splitlines()]
    # Status codes: OK=0, ERR_CRC16=3, ERR_STALE_EPOCH=5, ERR_DEAFNESS_MASK=8
    assert nums[:4] == [0, 3, 5, 8], f"Unexpected MCU status codes: {nums[:4]}"
    assert nums[4:] == py_outputs, f"Bit-exact Q16.16 mismatch: C++={nums[4:]} vs Py={py_outputs}"
    assert math.isfinite(q16_to_float(nums[5]))


@pytest.mark.deep
def test_deep_isolated_dreamstem_v164_autonomy_epoch_20_predicates_and_idempotence(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    iso_jdir = tmp_path / "journals"
    iso_sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", iso_jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", iso_sdir)

    common_kwargs = dict(
        journals_dir=iso_jdir,
        sidecars_dir=iso_sdir,
        capsule_path=tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        omnibus_v164_path=tmp_path / "NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        omnibus_v163_path=tmp_path / "NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        omnibus_v160_path=tmp_path / "NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 10.2,
            "full_suite_duration_s": 10.2,
            "speedup_factor": 5.29,
            "passed": 475,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=87,
        deep_tier_duration_s=35.0,
        cloud_run_deployed_v164=True,
        cloud_run_revision="dream-mcp-cortex-v164-test",
    )

    res1 = FreeRunningAutonomyHarness.run_dreamstem_v164_epoch(**common_kwargs)
    assert res1["ok"] is True
    assert res1["acceptance_predicate_report"]["passed"] is True
    assert res1["acceptance_predicate_report"]["checked_count"] == 20
    tel = res1["dreamstem_v164_telemetry"]
    assert tel["synthetic_physics_churn_frozen"] is True
    assert tel["total_theorems_indexed"] >= 115
    assert "CONJ-AUTO-116" not in (res1["wake_capsule"].get("theorem_taste_index") or {})
    assert tel["max_mop_id"] == 89
    assert tel["max_plan_id"] >= 78
    assert tel["causal_ring_30s_horizon_verified"] is True
    assert tel["gum_ville_wake_gate_verified"] is True
    assert tel["emi_glitch_immunity_verified"] is True
    assert tel["heteroscedastic_gum_immunity_verified"] is True
    assert tel["top_down_habituation_downlink_verified"] is True
    assert tel["selective_habituation_non_deafness_verified"] is True
    assert tel["habituation_sabotage_traps_caught"] >= 6
    assert tel["human_fiduciary_signoff_required"] is True
    assert tel["auto_checkout_permitted"] is False
    assert tel["actual_spend_executed_usd"] == 0.0
    assert tel["self_requeue_work_orders_published"] == 0
    assert tel["inline_completion_bytes"] <= 24576
    entries_after_1 = int(res1["journal_manifest"]["total_entries"])

    # Idempotence check: second run must add 0 duplicate journal entries
    res2 = FreeRunningAutonomyHarness.run_dreamstem_v164_epoch(**common_kwargs)
    assert res2["ok"] is True
    assert int(res2["journal_manifest"]["total_entries"]) == entries_after_1


@pytest.mark.deep
def test_deep_v164_omnibus_dreamstem_docs_header_and_public_github_pii_scrub() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    for rel in (
        "docs/dreamland/NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        DREAMSTEM_ARCH_DOC_REL,
        DRP_STEM_SPEC_DOC_REL,
        DRP_STEM_HEADER_REL,
    ):
        p = REPO_ROOT / rel
        assert p.is_file(), f"Missing v16.4 artifact: {rel}"
        txt = p.read_text(encoding="utf-8")
        assert len(txt) >= 500
        scrub_text(txt, rel)

    txt_164 = (REPO_ROOT / "docs/dreamland/NOTEBOOK_V9_TO_V164_OMNIBUS.md").read_text(encoding="utf-8")
    assert "PLAN-78" in txt_164
    assert "JRN-0576" in txt_164

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True, pub["violations"][:5]
    assert hw["ok"] is True, hw["violations"][:5]
    for fname in (
        "DREAMSTEM_METABOLIC_ARCHITECTURE.md",
        "DRP_STEM_V1_MCU_DOWNLINK_SPEC.md",
        "drp_stem_v1.h",
    ):
        assert any(fname in p for p in hw["files_scanned"]), f"Unscanned DreamStem artifact: {fname}"


@pytest.mark.deep
def test_deep_oauth21_authenticated_mcp_jsonrpc_dreamstem_lifecycle(_v164_shared_runtime) -> None:
    store, _svc, client = _v164_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    # Unauthenticated POST /mcp must return 401
    unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert unauth.status_code == 401

    # Complete OAuth 2.1 DCR + PKCE S256 token flow
    redir = "https://oauth.googleusercontent.com/callback/dreamstem164"
    reg = client.post("/oauth/register", json={"redirect_uris": [redir]})
    assert reg.status_code in (200, 201)
    cid = reg.json()["client_id"]
    ver = "d" * 64
    auth = client.post(
        "/oauth/authorize",
        data={
            "passcode": _TEST_PASSCODE,
            "client_id": cid,
            "redirect_uri": redir,
            "response_type": "code",
            "code_challenge": compute_pkce_s256(ver),
            "code_challenge_method": "S256",
            "scope": "mcp:tools dream:cortex",
            "state": "dreamstem164",
            "resource": "https://testserver/mcp",
        },
        follow_redirects=False,
    )
    code = auth.headers["location"].split("code=")[1].split("&")[0]
    tok_res = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": cid,
            "redirect_uri": redir,
            "code_verifier": ver,
        },
    )
    assert tok_res.status_code == 200
    bearer = tok_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {bearer}", "Accept": "application/json"}

    r1 = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "dream",
                "arguments": {"mode": "DREAMSTEM", "action": "DREAMSTEM_AUDIT"},
            },
        },
    )
    assert r1.status_code == 200
    body1 = json.loads(r1.json()["result"]["content"][0]["text"])
    assert body1["ok"] is True
    assert body1["causal_ring_30s_horizon_verified"] is True
    assert body1["gum_ville_wake_gate_verified"] is True
    assert body1["habituation_sabotage_traps_caught"] >= 6
    assert body1["overlay_mutated"] is False

    r2 = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "dream_reality_transducer",
                "arguments": {"action": "DREAMSTEM_SIMULATE_LIFECYCLE"},
            },
        },
    )
    assert r2.status_code == 200
    body2 = json.loads(r2.json()["result"]["content"][0]["text"])
    assert body2["ok"] is True
    assert body2["top_down_habituation_downlink_verified"] is True
    assert body2["selective_habituation_non_deafness_verified"] is True
    assert body2["overlay_mutated"] is False
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen

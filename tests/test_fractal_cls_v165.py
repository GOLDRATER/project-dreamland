"""Tests for Project Dreamland v16.5.0 (WO-DRM-019):
Fractal Complementary Learning System (CLS) Memory Pyramid (M0..M3) &
Scar-Pinned Renormalization Sleep:
- Eviction-driven M0 -> M1 12-scale dyadic orthonormal Haar cascade
  (2.0s..4096.0s, <= 32 buckets/scale/channel = 36.41h, < 256 KiB RAM,
  0 background threads, Parseval rel_err < 1e-12, gap-safe no zero-padding),
- Scale-breaking ISO GUM variance floor & convex multi-scale Ville wake gate
  (u_c^(ell) = sqrt(u_rand^2/N_ell + u_sys_floor^2) >= u_sys_floor > 0,
  20,480-tick 17.07h sub-floor quantization immunity vs unfloored false-wake,
  >= 99% stationary M2 write suppression, 4h slow sub-noise drift capture),
- Scar-pinned M3 RenormalizationSleepConsolidator (min_scar_cosine >= 0.999999,
  core_subspace_leakage_fro < 1e-12, rank_compression_ratio >= 0.50),
  12-scale linear Q16.16 habituation, and Z3FractalMemorySafetyGate (7/7 traps,
  100% Z3/Python parity),
- CLI, zero-refresh @Dream routing, /console M0..M3 CLS SSE badge, and PLAN-79 continuity.
"""

from __future__ import annotations

import ast
import json
import math
import shutil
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
from dreamland.fractal_cls_memory import (
    CANONICAL_CLS_SAFETY_STATE,
    DEFAULT_HAAR_SCALES_L,
    DEFAULT_LEAF_BUCKET_NS,
    DEFAULT_MAX_BUCKETS_PER_SCALE,
    FRACTAL_CLS_DOC_REL,
    MAX_M1_MEMORY_BYTES,
    ComplementaryLearningSystem,
    EpisodicTransitionBuffer,
    EvictionLinkedCausalRingBuffer,
    FractalHaarCascade,
    MultiScaleFractalVilleGate,
    RenormalizationSleepConsolidator,
    Z3FractalMemorySafetyGate,
    compute_scale_breaking_gum_uc,
    inverse_orthonormal_haar_1d,
    orthonormal_haar_1d,
    run_fractal_cls_v165_audit,
    run_rg_sleep_and_multiscale_habituation_assay,
    run_scale_breaking_gum_and_slow_drift_assays,
    verify_haar_parseval_energy_conservation,
    verify_m0_to_m1_eviction_and_parseval,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
_TEST_MASTER_KEY = "fractal-cls-v165-test-master-key-0123456789abcdef0123456789abcdef"
_TEST_PASSCODE = "fractal-cls-v165-owner-passcode"


@pytest.fixture(scope="module")
def _v165_shared_runtime():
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
def _v165_audit_report():
    return run_fractal_cls_v165_audit(REPO_ROOT, write_docs=False)


# ---------------------------------------------------------------------------
# Tier 1: Fast Unit Tests (14 tests -> 489 >= 486 total fast tests in <= 12.5s)
# ---------------------------------------------------------------------------


def test_v165_version_sorted_tools_gemini_bounds_and_zero_eval() -> None:
    assert VERSION == "23.2.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300, f"GEMINI.md lines={len(gemini_lines)} outside [180, 300]"

    tree = ast.parse((REPO_ROOT / "src/dreamland/fractal_cls_memory.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in ("eval", "exec"), f"Forbidden {node.func.id}() call in fractal_cls_memory.py"


def test_orthonormal_haar_parseval_energy_conservation_and_inverse_reconstruction() -> None:
    rep = verify_haar_parseval_energy_conservation()
    assert rep["haar_parseval_energy_conserved"] is True
    assert rep["max_parseval_rel_err"] < 1e-12
    assert rep["max_recon_abs_err"] < 1e-12

    rng = np.random.default_rng(2026165)
    sig = rng.normal(0.5, 2.0, size=64)
    haar_out = orthonormal_haar_1d(sig)
    assert haar_out["parseval_rel_err"] < 1e-12
    recon = inverse_orthonormal_haar_1d(haar_out["root_scaling"], haar_out["details"])
    assert float(np.max(np.abs(sig - recon))) < 1e-12


def test_m0_to_m1_inline_eviction_cascade_12_scales_36h_span_and_ram_under_256kib(_v165_audit_report) -> None:
    m0m1 = _v165_audit_report["m0_to_m1_audit"]
    assert m0m1["haar_parseval_energy_conserved"] is True
    assert m0m1["m0_to_m1_eviction_cascade_verified"] is True
    assert m0m1["evicted_frames_streamed"] > 0
    assert m0m1["m1_memory_under_256kib"] is True
    assert m0m1["m1_memory_bytes"] < MAX_M1_MEMORY_BYTES
    assert m0m1["full_span_hours"] >= 36.0
    assert m0m1["max_populated_scale"] == DEFAULT_HAAR_SCALES_L - 1
    assert m0m1["background_threads"] == 0
    assert m0m1["idle_cloud_spend_usd"] == 0.0

    # Also test direct EvictionLinkedCausalRingBuffer wiring inline
    ring = EvictionLinkedCausalRingBuffer(
        channels=("hw01_xreal",),
        value_keys_by_channel={"hw01_xreal": "z_mm"},
        horizon_ns=10_000_000_000,
    )
    for idx in range(1, 26):
        ring.append_frame("hw01_xreal", timestamp_ns=idx * 1_000_000_000, values={"z_mm": float(idx)})
    ring_meta = ring.status()
    m1_meta = ring.m1_cascade.status()
    assert ring_meta["eviction_callbacks_emitted"] >= 10
    assert m1_meta["buckets_closed_count"] >= 1


def test_m1_gap_safe_proper_time_alignment_zero_padding_forbidden_and_quarantine() -> None:
    cascade = FractalHaarCascade(channels=("hw01_xreal",))
    # Ingest two samples separated by a 60s sensor dropout gap -> must NOT synthesize zero-padded buckets
    cascade.ingest_sample("hw01_xreal", timestamp_ns=2_000_000_000, value=1.25)
    cascade.ingest_sample("hw01_xreal", timestamp_ns=64_000_000_000, value=1.50)
    # Ingest NaN, Inf, and backward clock -> must quarantine cleanly without poisoning cascade
    q_nan = cascade.ingest_sample("hw01_xreal", timestamp_ns=66_000_000_000, value=float("nan"))
    q_inf = cascade.ingest_sample("hw01_xreal", timestamp_ns=68_000_000_000, value=float("inf"))
    q_back = cascade.ingest_sample("hw01_xreal", timestamp_ns=60_000_000_000, value=1.0)
    assert q_nan["quarantined"] is True
    assert q_inf["quarantined"] is True
    assert q_back["quarantined"] is True

    cascade.flush("hw01_xreal")
    cascade_meta = cascade.status()
    assert cascade_meta["zero_padded_buckets_created"] == 0
    assert cascade_meta["zero_future_lookahead_verified"] is True
    assert cascade_meta["quarantined_frames_count"] == 3
    leaf_buckets = cascade.get_scale_buckets("hw01_xreal", 0)
    assert len(leaf_buckets) == 2
    assert leaf_buckets[0].taint_level == 3
    assert leaf_buckets[0].taint_namespace == "sensory.raw.fractal_m1.hw01_xreal"


def test_scale_breaking_gum_floor_formula_and_subfloor_quantization_bias_immunity(_v165_audit_report) -> None:
    u_rand = 0.08
    u_sys = 0.02
    for n_samples in (1, 2, 16, 256, 4096, 1_000_000):
        uc = compute_scale_breaking_gum_uc(u_rand, u_sys, n_samples)
        expected = math.sqrt((u_rand * u_rand) / float(n_samples) + u_sys * u_sys)
        assert abs(uc - expected) < 1e-15
        assert uc >= u_sys > 0.0

    gum_d = _v165_audit_report["scale_breaking_gum_and_drift_audit"]
    assert gum_d["scale_breaking_gum_floor_verified"] is True
    assert gum_d["gum_floored_wakes"] == 0
    assert gum_d["naive_unfloored_false_wake"] is True
    assert gum_d["naive_unfloored_false_wake_step"] is not None
    assert gum_d["dominance_v_tilde_lt_v_full"] is True


def test_multiscale_convex_ville_gate_prior_validation_and_v0_unit_supermartingale() -> None:
    with pytest.raises(ValueError):
        MultiScaleFractalVilleGate(scale_priors=[0.2] * DEFAULT_HAAR_SCALES_L)
    with pytest.raises(ValueError):
        MultiScaleFractalVilleGate(scale_priors=[-0.1] + [1.1 / 11.0] * 11)

    gate = MultiScaleFractalVilleGate(num_scales=DEFAULT_HAAR_SCALES_L, wake_threshold_bits=10.0)
    assert abs(sum(gate.scale_priors) - 1.0) < 1e-12
    assert gate.log_v_full_fractal == 0.0  # V_0^fractal = exp(0) = 1.0

    cascade = FractalHaarCascade(channels=("hw01_xreal",))
    cascade.ingest_sample("hw01_xreal", timestamp_ns=DEFAULT_LEAF_BUCKET_NS, value=0.01)
    cascade.flush("hw01_xreal")
    emitted = cascade.get_scale_buckets("hw01_xreal", 0)
    assert len(emitted) >= 1
    out = gate.step_bucket(emitted[0], u_rand=0.05, u_sys_floor=0.02)
    assert out["dominance_v_tilde_lt_v_full"] is True
    assert out["wake_triggered"] is False
    assert out["u_c_ell"] >= 0.02


def test_slow_multihour_subnoise_drift_captured_by_m1_while_30s_m0_stays_blind(_v165_audit_report) -> None:
    gum_d = _v165_audit_report["scale_breaking_gum_and_drift_audit"]
    assert gum_d["slow_multihour_drift_captured"] is True
    assert gum_d["slow_drift_single_tick_max_snr"] < 0.35
    assert gum_d["slow_drift_m0_only_wakes"] == 0
    assert gum_d["slow_drift_m1_wake_step"] is not None
    assert gum_d["slow_drift_trigger_scale_ell"] >= 5
    cap = gum_d["slow_drift_capsule"]
    assert cap is not None
    assert cap["m0_fine_frame_count"] > 0
    assert cap["trigger_scale_ell"] == gum_d["slow_drift_trigger_scale_ell"]
    assert len(cap["capsule_sha256"]) == 64


def test_episodic_furnace_suppression_ge_99pct_on_stationary_hours(_v165_audit_report) -> None:
    gum_d = _v165_audit_report["scale_breaking_gum_and_drift_audit"]
    assert gum_d["episodic_furnace_suppression_verified"] is True
    assert gum_d["m2_write_suppression_ratio"] >= 0.99
    assert gum_d["gum_floored_wakes"] == 0

    buf = EpisodicTransitionBuffer()
    buf.observe_tick(10_000)
    assert buf.write_suppression_ratio() == 1.0
    buf.append_immutable_scar("RES-TEST-SCAR", np.ones(8))
    assert len(buf.immutable_scars) == 1


def test_rg_sleep_consolidator_pins_vol2_scars_compresses_rank_and_zero_core_leakage(_v165_audit_report) -> None:
    rg = _v165_audit_report["rg_sleep_and_habituation_audit"]["rg_sleep_report"]
    assert rg["rg_sleep_zero_scar_forgetting_verified"] is True
    assert rg["min_scar_cosine_retention"] >= 0.999999
    assert rg["core_subspace_leakage_fro"] < 1e-12
    assert rg["rank_compression_ratio"] >= 0.50
    assert rg["post_rg_episodic_rank"] < rg["pre_rg_episodic_rank"]


def test_multiscale_linear_q16_habituation_diurnal_quiescence_and_orthogonal_creep_wake(_v165_audit_report) -> None:
    rg_h = _v165_audit_report["rg_sleep_and_habituation_audit"]
    assert rg_h["multiscale_habituation_verified"] is True
    assert rg_h["habituation_scales_verified"] == DEFAULT_HAAR_SCALES_L
    assert rg_h["habituation_linearity_max_abs_diff"] < 1e-12
    assert rg_h["diurnal_12h_habituated_wakes"] == 0
    assert rg_h["diurnal_12h_cloud_spend_usd"] == 0.0
    assert rg_h["orthogonal_slow_creep_woke"] is True
    assert rg_h["orthogonal_creep_trigger_scale_ell"] is not None

    # Confirm non-TaintLevel-0 habituation weights are strictly rejected
    gate = MultiScaleFractalVilleGate()
    with pytest.raises(PermissionError):
        gate.install_habituation_weights("hw02d_tetra", (65536,), taint_level=3)


def test_z3_fractal_memory_safety_gate_catches_all_sabotage_traps_with_python_parity(_v165_audit_report) -> None:
    sab = _v165_audit_report["cls_sabotage_audit"]
    assert sab["ok"] is True
    assert sab["cls_sabotage_traps_caught"] >= 6
    assert sab["cls_sabotage_traps_caught"] == sab["cls_sabotage_traps_total"]
    assert sab["z3_python_parity_100pct"] is True
    for trap in sab["traps"]:
        assert trap["caught"] is True
        assert trap["z3_status"] == "UNSAT"
        assert trap["z3_python_parity_ok"] is True


def test_cli_fractal_memory_all_three_actions_in_process(capsys) -> None:
    parser = _build_v2_parser()
    parsed = parser.parse_args(["fractal-memory", "--action", "audit", "--json"])
    assert parsed.command == "fractal-memory"
    assert parsed.action == "audit"

    for act in ("audit", "simulate-cls", "renormalize-sleep"):
        rc = _run_v2_subcommand(["fractal-memory", "--action", act, "--json"])
        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["ok"] is True
        assert payload["action"] == act
        assert payload["actual_spend_executed_usd"] == 0.0


def test_at_dream_zero_refresh_fractal_cls_routing_across_modes_and_tools(_v165_shared_runtime) -> None:
    store, svc, _client = _v165_shared_runtime
    gen_before = store.get_generation("dreamland/live_overlay/overlay_state.json")

    res_direct = svc.call_tool("dream", {"mode": "FRACTAL_CLS_MEMORY", "action": "FRACTAL_CLS_AUDIT"})
    assert res_direct["ok"] is True
    assert res_direct["mode"] == "FRACTAL_CLS_MEMORY"
    assert res_direct["plan_id"] == "PLAN-79"
    assert res_direct["overlay_mutated"] is False
    assert res_direct["haar_parseval_energy_conserved"] is True
    assert res_direct["cls_sabotage_traps_caught"] >= 6

    res_wake = svc.call_tool("dream_wake_recall", {"action": "FRACTAL_CLS_SIMULATE"})
    assert res_wake["ok"] is True
    assert res_wake["action"] == "FRACTAL_CLS_SIMULATE"
    assert res_wake["scale_breaking_gum_floor_verified"] is True
    assert res_wake["overlay_mutated"] is False

    res_edge = svc.call_tool("dream", {"mode": "EDGE_WAKE_DAEMON", "action": "FRACTAL_RG_SLEEP"})
    assert res_edge["ok"] is True
    assert res_edge["action"] == "FRACTAL_RG_SLEEP"
    assert res_edge["rg_sleep_zero_scar_forgetting_verified"] is True
    assert res_edge["overlay_mutated"] is False

    res_hz = svc.call_tool("dream_sovereign_horizon", {"action": "FRACTAL_CLS_AUDIT"})
    assert res_hz["ok"] is True
    assert res_hz["multiscale_habituation_verified"] is True
    assert res_hz["overlay_mutated"] is False

    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == gen_before


def test_console_health_sse_cls_badge_and_sidecar_plan79_continuity(
    _v165_shared_runtime,
    readonly_repo_capsule,
) -> None:
    _store, _svc, client = _v165_shared_runtime
    hd = client.get("/health").json()
    assert hd["ok"] is True
    assert hd["version"] == "23.2.0"
    assert hd["tool_count"] == 10
    assert hd["fractal_cls_v165_ready"] is True
    assert hd["haar_parseval_energy_conserved"] is True
    assert hd["m0_to_m1_eviction_cascade_verified"] is True
    assert hd["slow_multihour_drift_captured"] is True
    assert hd["scale_breaking_gum_floor_verified"] is True
    assert hd["episodic_furnace_suppression_verified"] is True
    assert hd["rg_sleep_zero_scar_forgetting_verified"] is True
    assert hd["multiscale_habituation_verified"] is True
    assert hd["cls_sabotage_traps_caught"] >= 6
    assert hd["actual_spend_executed_usd"] == 0.0
    assert hd["auto_checkout_permitted"] is False

    html_doc = client.get("/console").text
    assert 'id="fractal-cls-m0m3-badge"' in html_doc
    assert 'id="fractal-cls-v165-card"' in html_doc

    sse_text = client.get("/console/events?once=true").text
    assert "event: fractal_cls_v165_telemetry" in sse_text
    assert '"fractal_cls_v165_ready":true' in sse_text

    fc_cap = readonly_repo_capsule.get("fractal_cls_v165_telemetry") or {}
    assert fc_cap.get("synthetic_physics_churn_frozen") is False
    assert int(fc_cap.get("total_theorems_indexed", 0)) >= 118
    assert "CONJ-AUTO-116" not in (readonly_repo_capsule.get("theorem_taste_index") or {})
    assert int(readonly_repo_capsule.get("max_mop_id", 0)) == 89
    assert int(readonly_repo_capsule.get("max_plan_id", 0)) >= 79
    assert fc_cap.get("haar_parseval_energy_conserved") is True
    assert fc_cap.get("scale_breaking_gum_floor_verified") is True
    assert fc_cap.get("rg_sleep_zero_scar_forgetting_verified") is True
    assert int(fc_cap.get("cls_sabotage_traps_caught", 0)) >= 6
    open_ids = set(fc_cap.get("active_open_spark_ids") or [])
    assert {"SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"}.issubset(open_ids)
    assert "SPARK-88C86B37" in set(fc_cap.get("pruned_closed_spark_ids") or [])


# ---------------------------------------------------------------------------
# Tier 2: Deep Tests (5 tests -> 92 >= 89 total deep tests in <= 120.0s)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_20000_tick_17h_subfloor_quantization_assay_vs_unfloored_false_wake() -> None:
    rep = run_scale_breaking_gum_and_slow_drift_assays(quant_ticks=20_480, seed=20261659)
    assert rep["scale_breaking_gum_floor_verified"] is True
    assert rep["episodic_furnace_suppression_verified"] is True
    assert rep["slow_multihour_drift_captured"] is True
    assert rep["quantization_ticks"] >= 20_000
    assert rep["quantization_hours"] >= 16.0
    assert rep["gum_floored_wakes"] == 0
    assert rep["naive_unfloored_false_wake"] is True
    assert rep["m2_write_suppression_ratio"] >= 0.99
    assert rep["dominance_v_tilde_lt_v_full"] is True


@pytest.mark.deep
def test_deep_z3_vs_python_exhaustive_cls_boundary_and_permutation_parity() -> None:
    gate = Z3FractalMemorySafetyGate()
    base = dict(CANONICAL_CLS_SAFETY_STATE)
    base_res = gate.verify_state(base)
    assert base_res["z3_status"] == "SAT"
    assert base_res["safe"] is True
    assert base_res["z3_python_parity_ok"] is True

    # Boundary mutations across every single invariant field
    mutations = [
        {"taint_level": 1},
        {"taint_level": 3},
        {"u_sys_floor_nm": 0},
        {"u_c_ell_nm": base["u_sys_floor_nm"] - 1},
        {"min_scar_cosine_ppm": 999_998},
        {"min_scar_cosine_ppm": 999_999},
        {"sum_q_ppm": 1_000_002},
        {"sum_q_ppm": 999_998},
        {"min_q_ppm": 0},
        {"core_leakage_frob_femto": 1_000},
        {"core_leakage_frob_femto": 999},
        {"bucket_end_ns": base["current_proper_time_ns"] + 1},
        {"m1_ram_bytes": MAX_M1_MEMORY_BYTES + 1},
        {"m1_ram_bytes": MAX_M1_MEMORY_BYTES},
        {"channel_mask": 0x07},
        {"channel_mask": 0x00},
    ]
    for delta in mutations:
        candidate = dict(base)
        candidate.update(delta)
        verdict = gate.verify_state(candidate)
        assert verdict["z3_python_parity_ok"] is True, f"Parity mismatch for {delta}: {verdict}"


@pytest.mark.deep
def test_deep_isolated_fractal_cls_v165_autonomy_epoch_21_predicates_and_idempotence(tmp_path: Path) -> None:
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
        omnibus_v165_path=tmp_path / "NOTEBOOK_V9_TO_V165_OMNIBUS.md",
        omnibus_v164_path=tmp_path / "NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        omnibus_v163_path=tmp_path / "NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        omnibus_v160_path=tmp_path / "NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 10.5,
            "full_suite_duration_s": 10.5,
            "speedup_factor": 5.14,
            "passed": 489,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=92,
        deep_tier_duration_s=40.0,
        cloud_run_deployed_v165=True,
        cloud_run_revision="dream-mcp-cortex-v165-test",
    )

    res1 = FreeRunningAutonomyHarness.run_fractal_cls_v165_epoch(**common_kwargs)
    assert res1["ok"] is True
    assert res1["acceptance_predicate_report"]["passed"] is True
    assert res1["acceptance_predicate_report"]["checked_count"] == 21
    tel = res1["fractal_cls_v165_telemetry"]
    assert tel["synthetic_physics_churn_frozen"] is True
    assert tel["total_theorems_indexed"] >= 115
    assert "CONJ-AUTO-116" not in (res1["wake_capsule"].get("theorem_taste_index") or {})
    assert tel["max_mop_id"] == 89
    assert tel["max_plan_id"] >= 79
    assert tel["haar_parseval_energy_conserved"] is True
    assert tel["m0_to_m1_eviction_cascade_verified"] is True
    assert tel["slow_multihour_drift_captured"] is True
    assert tel["scale_breaking_gum_floor_verified"] is True
    assert tel["episodic_furnace_suppression_verified"] is True
    assert tel["rg_sleep_zero_scar_forgetting_verified"] is True
    assert tel["multiscale_habituation_verified"] is True
    assert tel["cls_sabotage_traps_caught"] >= 6
    assert tel["human_fiduciary_signoff_required"] is True
    assert tel["auto_checkout_permitted"] is False
    assert tel["actual_spend_executed_usd"] == 0.0
    assert tel["self_requeue_work_orders_published"] == 0
    assert tel["inline_completion_bytes"] <= 24576
    entries_after_1 = int(res1["journal_manifest"]["total_entries"])

    # Idempotence check: second run must add 0 duplicate journal entries
    res2 = FreeRunningAutonomyHarness.run_fractal_cls_v165_epoch(**common_kwargs)
    assert res2["ok"] is True
    assert int(res2["journal_manifest"]["total_entries"]) == entries_after_1


@pytest.mark.deep
def test_deep_v165_omnibus_memory_architecture_doc_and_public_github_pii_scrub() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    for rel in (
        "docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        FRACTAL_CLS_DOC_REL,
    ):
        path_obj = REPO_ROOT / rel
        assert path_obj.is_file(), f"Missing v16.5 artifact: {rel}"
        txt = path_obj.read_text(encoding="utf-8")
        assert len(txt) >= 500
        scrub_text(txt, rel)

    txt_165 = (REPO_ROOT / "docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md").read_text(encoding="utf-8")
    assert "PLAN-79" in txt_165
    assert "JRN-0576" in txt_165

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True, pub["violations"][:5]
    assert hw["ok"] is True, hw["violations"][:5]
    assert any("FRACTAL_CLS_MEMORY_ARCHITECTURE.md" in item for item in hw["files_scanned"])


@pytest.mark.deep
def test_deep_oauth21_authenticated_mcp_jsonrpc_fractal_cls_and_rg_sleep(_v165_shared_runtime) -> None:
    store, _svc, client = _v165_shared_runtime
    before_gen = store.get_generation("dreamland/live_overlay/overlay_state.json")

    unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert unauth.status_code == 401

    redir = "https://oauth.googleusercontent.com/callback/fractalcls165"
    reg = client.post("/oauth/register", json={"redirect_uris": [redir]})
    assert reg.status_code in (200, 201)
    cid = reg.json()["client_id"]
    ver = "f" * 64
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
            "state": "fractalcls165",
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
                "arguments": {"mode": "FRACTAL_CLS_MEMORY", "action": "FRACTAL_CLS_AUDIT"},
            },
        },
    )
    assert r1.status_code == 200
    body1 = json.loads(r1.json()["result"]["content"][0]["text"])
    assert body1["ok"] is True
    assert body1["haar_parseval_energy_conserved"] is True
    assert body1["scale_breaking_gum_floor_verified"] is True
    assert body1["cls_sabotage_traps_caught"] >= 6
    assert body1["overlay_mutated"] is False

    r2 = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "dream_wake_recall",
                "arguments": {"action": "FRACTAL_RG_SLEEP"},
            },
        },
    )
    assert r2.status_code == 200
    body2 = json.loads(r2.json()["result"]["content"][0]["text"])
    assert body2["ok"] is True
    assert body2["rg_sleep_zero_scar_forgetting_verified"] is True
    assert body2["multiscale_habituation_verified"] is True
    assert body2["overlay_mutated"] is False
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == before_gen

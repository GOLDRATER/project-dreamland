"""DRP/2.0 high-throughput cognitive bus multiplexer over the @GRA work-order GCS state store."""

from __future__ import annotations

import ast
import copy
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp import DEFAULT_STATE_BUCKET, MAX_WORK_ORDER_BYTES
from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload
from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
from dream_mcp.store import GenerationConflictError, PayloadTooLargeError, StateStore

from dreamland.daemon import IncubationDaemon

MAX_DRP50_INLINE_BYTES = 24_576
MAX_REPO_API_MANIFEST_BYTES = 8_192
V40_REFERENCE_UPLINK_BYTES = 173_631
V40_REFERENCE_PYTEST_DURATION_S = 135.99
SIDECAR_HIPPOCAMPUS_PREFIX = "dreamland/hippocampus/"
SIDECAR_SNAPSHOTS_PREFIX = "dreamland/snapshots/"
HEARTBEATS_PREFIX = "work_orders/heartbeats/"

REQUIRED_UPLINK_KEYS: tuple[str, ...] = (
    "concept_library",
    "collision_journal",
    "endogenous_theorems",
    "tw1_hourly_trace",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP21_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "concept_library",
    "endogenous_theorems",
    "horizon_plans",
    "latest_journal_excerpts",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP22_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "concept_library",
    "endogenous_theorems",
    "horizon_queue",
    "cycle_v22_journal_entries",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP23_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "interoception_report",
    "field_transducer_report",
    "eulerian_ladder_audit",
    "concept_library",
    "endogenous_theorems",
    "cycle_v23_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP24_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "endogenous_theorems",
    "bus_closure_refutations",
    "self_selected_requisition",
    "assimilation_report",
    "cycle_v24_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP25_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "self_audit_refutations",
    "endogenous_silicon_probe_report",
    "maturation_decision_report",
    "endogenous_theorems",
    "cycle_v25_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP30_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "autonomy_scorecard",
    "synthesized_meta_operators",
    "multi_epoch_trace",
    "endogenous_theorems",
    "cycle_v30_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP31_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "autonomy_scorecard",
    "second_gen_meta_operators",
    "branch_silicon_probe_report",
    "cortical_growth_report",
    "multi_epoch_trace",
    "endogenous_theorems",
    "cycle_v31_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP32_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "autonomy_scorecard",
    "vibration_adhesion_report",
    "metabolized_failures_report",
    "gen3_operators",
    "associative_bridge_report",
    "endogenous_theorems",
    "cycle_v32_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP33_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "autonomy_scorecard",
    "wadr_healing_report",
    "bicameral_dialogue_trace",
    "universal_bivariate_theorems",
    "cross_modal_isomorphism_report",
    "sleep_rank_consolidation_report",
    "gen4_operators",
    "endogenous_theorems",
    "cycle_v33_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP40_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "autonomy_scorecard",
    "epistemic_taste_report",
    "hippocampus_wake_capsule",
    "multivariate_and_dynamical_theorems",
    "sleep_rank_consolidation_report",
    "bicameral_dialogue_trace",
    "gen5_operators",
    "endogenous_theorems",
    "cycle_v40_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP41_UPLINK_KEYS: tuple[str, ...] = (
    "journal_manifest",
    "autonomy_scorecard",
    "chronos_recalibration_report",
    "wake_transfer_benchmark_report",
    "hippocampus_wake_capsule",
    "gen6_operators",
    "dynamical_regime_theorems",
    "sleep_rank_consolidation_report",
    "bicameral_dialogue_trace",
    "endogenous_theorems",
    "cycle_v41_journal_entries",
    "horizon_queue",
    "nullspace_fast_weights",
    "pytest_summary",
)

REQUIRED_DRP50_UPLINK_KEYS: tuple[str, ...] = (
    "protocol",
    "merkle_transition",
    "bus_compression_telemetry",
    "simd_pytest_telemetry",
    "mcp_endpoint_telemetry",
    "repo_api_manifest",
    "live_autonomy_score",
    "capsule_header",
    "delta_concepts",
    "delta_operators",
    "delta_theorems",
    "delta_journal_entries",
)

_REQUIRED_SELF_REQ_KEYS: tuple[str, ...] = (
    "chosen_organs",
    "chosen_rails",
    "total_immediate_cash_usd",
    "zero_cash_seeded_value_usd",
    "grant_routed_value_usd",
    "fastadd_cart_query",
    "human_assistance_steps",
    "custom_kicad_netlist_summary",
)

_REQUIRED_MATURATION_KEYS: tuple[str, ...] = (
    "endogenous_modalities_covered",
    "v24_impulse_cash_usd",
    "v25_matured_immediate_cash_usd",
    "option_value_of_waiting_bits",
    "trigger_gated_contingency_spec",
)

_REQUIRED_DRP30_BREAKDOWN_KEYS: tuple[str, ...] = (
    "ENR",
    "H_free",
    "OGSI",
    "CPRR",
    "WADR",
    "PSC",
    "A_dreamland",
    "prompt_leakage_audit_passed",
)


@dataclass(frozen=True)
class DRPFrame:
    """Hydrated DRP/2.x downlink frame extracted from an @GRA work order."""

    protocol: str
    base_commit_sha: str | None
    seed_incubation_pool: list[dict[str, Any]]
    endogenous_discovery_operators: list[str]
    tracy_widom_spec: str
    uplink_contract: str
    raw_frame: dict[str, Any]


def hydrate_drp_frame_from_work_order(wo_doc: Mapping[str, Any]) -> DRPFrame:
    """Parse and validate ``payload.drp_frame`` from a work-order JSON document."""
    payload = wo_doc.get("payload")
    if not isinstance(payload, dict) or not isinstance(payload.get("drp_frame"), dict):
        raise ValueError("Work order is missing payload.drp_frame object")
    frame = dict(payload["drp_frame"])
    assert_no_nan_or_inf(frame)
    scrub_payload(frame)
    protocol = str(frame.get("protocol", "DRP/2.0-GEMINI-ANTIGRAVITY-MULTIPLEX"))
    raw_pool = frame.get("seed_incubation_pool")
    if raw_pool is None:
        raw_pool = []
    elif not isinstance(raw_pool, list) or not all(isinstance(item, dict) for item in raw_pool):
        raise ValueError("payload.drp_frame.seed_incubation_pool must be a list of objects")
    raw_ops = frame.get("endogenous_discovery_operators", [])
    return DRPFrame(
        protocol=protocol,
        base_commit_sha=str(frame["base_commit_sha"]) if frame.get("base_commit_sha") else None,
        seed_incubation_pool=[dict(item) for item in raw_pool],
        endogenous_discovery_operators=[str(op) for op in raw_ops],
        tracy_widom_spec=str(frame.get("tracy_widom_spec", "")),
        uplink_contract=str(frame.get("uplink_contract", "")),
        raw_frame=frame,
    )


def validate_awakening_packet(packet: Mapping[str, Any]) -> dict[str, Any]:
    """Validate that a DRP/2.x..DRP/5.0 Awakening Packet satisfies its ``uplink_contract`` and firewall rules."""
    protocol = str(packet.get("protocol", ""))
    if protocol.startswith("DRP/5.0"):
        req_keys = REQUIRED_DRP50_UPLINK_KEYS
    elif protocol.startswith("DRP/4.1"):
        req_keys = REQUIRED_DRP41_UPLINK_KEYS
    elif protocol.startswith("DRP/4.0"):
        req_keys = REQUIRED_DRP40_UPLINK_KEYS
    elif protocol.startswith("DRP/3.3"):
        req_keys = REQUIRED_DRP33_UPLINK_KEYS
    elif protocol.startswith("DRP/3.2"):
        req_keys = REQUIRED_DRP32_UPLINK_KEYS
    elif protocol.startswith("DRP/3.1"):
        req_keys = REQUIRED_DRP31_UPLINK_KEYS
    elif protocol.startswith("DRP/3.0"):
        req_keys = REQUIRED_DRP30_UPLINK_KEYS
    elif protocol.startswith("DRP/2.5"):
        req_keys = REQUIRED_DRP25_UPLINK_KEYS
    elif protocol.startswith("DRP/2.4"):
        req_keys = REQUIRED_DRP24_UPLINK_KEYS
    elif protocol.startswith("DRP/2.3"):
        req_keys = REQUIRED_DRP23_UPLINK_KEYS
    elif protocol.startswith("DRP/2.2"):
        req_keys = REQUIRED_DRP22_UPLINK_KEYS
    elif protocol.startswith("DRP/2.1"):
        req_keys = REQUIRED_DRP21_UPLINK_KEYS
    else:
        req_keys = REQUIRED_UPLINK_KEYS
    missing = [key for key in req_keys if key not in packet]
    if missing:
        raise ValueError(f"Awakening packet missing required uplink keys: {missing}")
    if protocol.startswith("DRP/5.0"):
        encoded_bytes = len(strict_json_dumps(dict(packet)).encode("utf-8"))
        if encoded_bytes > MAX_DRP50_INLINE_BYTES:
            raise PayloadTooLargeError("metrics.drp_uplink", encoded_bytes, MAX_DRP50_INLINE_BYTES)
        mt = packet.get("merkle_transition")
        if not isinstance(mt, Mapping) or mt.get("merkle_verified") is not True:
            raise ValueError("DRP/5.0 requires merkle_transition.merkle_verified == True")
        if str(mt.get("prev_head_sha256", "")) == str(mt.get("merkle_head_sha256", "")):
            raise ValueError("DRP/5.0 requires merkle_transition head SHA-256 to advance")
        bct = packet.get("bus_compression_telemetry")
        if not isinstance(bct, Mapping):
            raise ValueError("DRP/5.0 requires bus_compression_telemetry object")
        if int(bct.get("drp5_inline_bytes", 999999)) > MAX_DRP50_INLINE_BYTES:
            raise ValueError(f"DRP/5.0 inline bytes exceeds {MAX_DRP50_INLINE_BYTES}")
        if float(bct.get("reduction_pct", 0.0)) < 85.0:
            raise ValueError("DRP/5.0 requires bus_compression_telemetry.reduction_pct >= 85.0")
        if not bct.get("sidecar_uris") or not bct.get("sidecar_sha256s"):
            raise ValueError("DRP/5.0 requires non-empty sidecar_uris and sidecar_sha256s")
        manifest_obj = packet.get("repo_api_manifest")
        if not isinstance(manifest_obj, Mapping):
            raise ValueError("DRP/5.0 requires repo_api_manifest object")
        man_bytes = len(strict_json_dumps(dict(manifest_obj)).encode("utf-8"))
        if man_bytes > MAX_REPO_API_MANIFEST_BYTES:
            raise PayloadTooLargeError("repo_api_manifest", man_bytes, MAX_REPO_API_MANIFEST_BYTES)
        las = packet.get("live_autonomy_score")
        if not isinstance(las, Mapping):
            raise ValueError("DRP/5.0 requires live_autonomy_score object")
        if las.get("prompt_leakage_audit_passed") is not True or float(las.get("ENR", 0.0)) != 1.0:
            raise ValueError("DRP/5.0 requires live_autonomy_score ENR == 1.0 and prompt_leakage_audit_passed == True")
        spt = packet.get("simd_pytest_telemetry")
        if not isinstance(spt, Mapping):
            raise ValueError("DRP/5.0 requires simd_pytest_telemetry object")
        dur_val = float(spt.get("full_suite_duration_s", spt.get("v42_full_suite_duration_s", 999.0)))
        if dur_val > 25.0:
            raise ValueError("DRP/5.0 requires simd_pytest_telemetry duration <= 25.0")
        if spt.get("overflow_fallback_verified") is not True:
            raise ValueError("DRP/5.0 requires simd_pytest_telemetry.overflow_fallback_verified == True")
        if int(spt.get("failed", -1)) != 0:
            raise ValueError("DRP/5.0 requires simd_pytest_telemetry.failed == 0")
        met = packet.get("mcp_endpoint_telemetry")
        if not isinstance(met, Mapping) or str(met.get("tool_name", "")) not in {"query_dreamland_hippocampus", "dream_wake_recall"}:
            raise ValueError("DRP/5.0 requires mcp_endpoint_telemetry.tool_name in {'query_dreamland_hippocampus', 'dream_wake_recall'}")
        if met.get("registered_in_server") is not True:
            raise ValueError("DRP/5.0 requires mcp_endpoint_telemetry.registered_in_server == True")
        if float(met.get("sample_query_leakage_l2", 1.0)) >= 1e-12:
            raise ValueError("DRP/5.0 requires mcp_endpoint_telemetry.sample_query_leakage_l2 < 1e-12")
        if protocol.startswith("DRP/5.0-LEASE-GATED-BUS-WATCH"):
            lwt = packet.get("lease_watcher_telemetry")
            if not isinstance(lwt, Mapping):
                raise ValueError("DRP/5.0 v4.3 requires lease_watcher_telemetry object")
            for flag_k in (
                "dag_chain_verified",
                "monotonic_expiry_verified",
                "instant_revoke_verified",
                "plan46_idle_recalibration_verified",
            ):
                if lwt.get(flag_k) is not True:
                    raise ValueError(f"DRP/5.0 v4.3 requires lease_watcher_telemetry.{flag_k} == True")
            if int(lwt.get("rogue_wo_blocked_count", 0)) < 3:
                raise ValueError("DRP/5.0 v4.3 requires lease_watcher_telemetry.rogue_wo_blocked_count >= 3")
        if protocol.startswith("DRP/5.0-PARADIGM-SHIFT"):
            if int(spt.get("passed", 0)) < 122:
                raise ValueError("DRP/5.0 v5.0 requires simd_pytest_telemetry.passed >= 122")
            pst = packet.get("paradigm_shift_telemetry")
            if not isinstance(pst, Mapping):
                raise ValueError("DRP/5.0 v5.0 requires paradigm_shift_telemetry object")
            if pst.get("jrn0314_treadmill_vetoed") is not True:
                raise ValueError("DRP/5.0 v5.0 requires paradigm_shift_telemetry.jrn0314_treadmill_vetoed == True")
            if int(pst.get("rank_after_pivot", 0)) <= int(pst.get("stagnant_rank_detected", 42)):
                raise ValueError("DRP/5.0 v5.0 requires rank_after_pivot > stagnant_rank_detected")
            if float(pst.get("contrastive_recall_at_3_after", 0.0)) <= float(pst.get("contrastive_recall_at_3_before", 1.0)):
                raise ValueError("DRP/5.0 v5.0 requires contrastive Recall@3 improvement")
            if float(pst.get("online_ttt_mse_reduction_pct", 0.0)) <= 0.0:
                raise ValueError("DRP/5.0 v5.0 requires positive online_ttt_mse_reduction_pct")
            if float(pst.get("prequential_bits_gained", 0.0)) <= 0.0:
                raise ValueError("DRP/5.0 v5.0 requires positive prequential_bits_gained")
            if int(pst.get("spurious_laws_admitted", 1)) != 0:
                raise ValueError("DRP/5.0 v5.0 requires spurious_laws_admitted == 0")
            bwf = packet.get("bus_watch_fixes_telemetry")
            if not isinstance(bwf, Mapping):
                raise ValueError("DRP/5.0 v5.0 requires bus_watch_fixes_telemetry object")
            for fk in (
                "stale_ancestor_guard_verified",
                "multi_order_same_lease_id_verified",
                "exact_pytest_count_parsed",
                "post_chain_quiescent_finalized",
            ):
                if bwf.get(fk) is not True:
                    raise ValueError(f"DRP/5.0 v5.0 requires bus_watch_fixes_telemetry.{fk} == True")
        for je in packet.get("delta_journal_entries") or []:
            if not isinstance(je, Mapping) or len(str(je.get("entry_sha12", ""))) != 12:
                raise ValueError(f"DRP/5.0 delta_journal_entries requires 12-char non-empty entry_sha12, got {je!r}")
        for th in packet.get("delta_theorems") or []:
            if not isinstance(th, Mapping):
                raise ValueError("DRP/5.0 delta_theorems items must be objects")
            if len(str(th.get("sha12", ""))) != 12:
                raise ValueError(f"DRP/5.0 theorem {th.get('theorem_id')} requires 12-char non-empty sha12")
            if int(th.get("probes", 0)) <= 0:
                raise ValueError(f"DRP/5.0 theorem {th.get('theorem_id')} requires probes > 0")
            mut_s = str(th.get("mutants", ""))
            if not mut_s or mut_s == "0/0" or "/" not in mut_s:
                raise ValueError(f"DRP/5.0 theorem {th.get('theorem_id')} requires non-empty mutants ratio, got {mut_s!r}")
            if float(th.get("kill_ratio", 0.0)) <= 0.0:
                raise ValueError(f"DRP/5.0 theorem {th.get('theorem_id')} requires kill_ratio > 0.0")
        for op in packet.get("delta_operators") or []:
            if not isinstance(op, Mapping):
                raise ValueError("DRP/5.0 delta_operators items must be objects")
            if not str(op.get("concept_id", "")).strip():
                raise ValueError(f"DRP/5.0 operator {op.get('operator_id')} requires non-empty concept_id")
            if not list(op.get("parents") or []):
                raise ValueError(f"DRP/5.0 operator {op.get('operator_id')} requires non-empty parents list")
        if packet.get("active_mpc_telemetry") is not None or protocol.startswith("DRP/5.0-ACTIVE-MPC"):
            if int(spt.get("passed", 0)) < 130:
                raise ValueError("DRP/5.0 v5.1 requires simd_pytest_telemetry.passed >= 130")
            amt = packet.get("active_mpc_telemetry")
            if not isinstance(amt, Mapping):
                raise ValueError("DRP/5.0 v5.1 requires active_mpc_telemetry object")
            if float(amt.get("fisher_logdet_gain_bits_over_passive", 0.0)) < 8.0:
                raise ValueError("DRP/5.0 v5.1 requires fisher_logdet_gain_bits_over_passive >= 8.0")
            if amt.get("linear_arx_refuted_on_knee") is not True:
                raise ValueError("DRP/5.0 v5.1 requires linear_arx_refuted_on_knee == True")
            if int(amt.get("nonlinear_terms_consolidated_count", 0)) < 2:
                raise ValueError("DRP/5.0 v5.1 requires nonlinear_terms_consolidated_count >= 2")
            if float(amt.get("continuous_mutants_killed_ratio", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v5.1 requires continuous_mutants_killed_ratio == 1.0")
            if int(amt.get("mpc_horizon_steps", 0)) < 4:
                raise ValueError("DRP/5.0 v5.1 requires mpc_horizon_steps >= 4")
            if int(amt.get("scar_shield_vetoes", 0)) < 1:
                raise ValueError("DRP/5.0 v5.1 requires scar_shield_vetoes >= 1")
            if float(amt.get("ttt_multistep_mse_reduction_pct", 0.0)) <= 0.0:
                raise ValueError("DRP/5.0 v5.1 requires ttt_multistep_mse_reduction_pct > 0.0")
            if int(amt.get("post_v51_effective_rank", 0)) < 47:
                raise ValueError("DRP/5.0 v5.1 requires post_v51_effective_rank >= 47")
            if amt.get("zero_empty_sha12_verified") is not True:
                raise ValueError("DRP/5.0 v5.1 requires zero_empty_sha12_verified == True")
            for th in packet.get("delta_theorems") or []:
                if int(th.get("probes", 0)) < 64:
                    raise ValueError(f"DRP/5.0 v5.1 theorem {th.get('theorem_id')} requires probes >= 64")
                if float(th.get("kill_ratio", 0.0)) != 1.0:
                    raise ValueError(f"DRP/5.0 v5.1 theorem {th.get('theorem_id')} requires kill_ratio == 1.0")
        if packet.get("regime_transfer_telemetry") is not None or protocol.startswith("DRP/5.0-REGIME-TRANSFER"):
            if int(spt.get("passed", 0)) < 136:
                raise ValueError("DRP/5.0 v5.2 requires simd_pytest_telemetry.passed >= 136")
            if dur_val > 20.0:
                raise ValueError(f"DRP/5.0 v5.2 requires full_suite_duration_s <= 20.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.91:
                raise ValueError("DRP/5.0 v5.2 requires live_autonomy_score.A_dreamland >= 0.91")
            if float(las.get("CPRR", 0.0)) < 0.60:
                raise ValueError("DRP/5.0 v5.2 requires live_autonomy_score.CPRR >= 0.60")
            rtt = packet.get("regime_transfer_telemetry")
            if not isinstance(rtt, Mapping):
                raise ValueError("DRP/5.0 v5.2 requires regime_transfer_telemetry object")
            if rtt.get("additive_uncoupled_refuted") is not True:
                raise ValueError("DRP/5.0 v5.2 requires additive_uncoupled_refuted == True")
            if rtt.get("frozen_regime_mpc_refuted") is not True:
                raise ValueError("DRP/5.0 v5.2 requires frozen_regime_mpc_refuted == True")
            if int(rtt.get("cross_coupled_terms_consolidated", 0)) < 2:
                raise ValueError("DRP/5.0 v5.2 requires cross_coupled_terms_consolidated >= 2")
            if float(rtt.get("dual_control_regret_reduction_pct", 0.0)) < 50.0:
                raise ValueError("DRP/5.0 v5.2 requires dual_control_regret_reduction_pct >= 50.0")
            if float(rtt.get("ttt_core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v5.2 requires ttt_core_drift_fro < 1e-11")
            if float(rtt.get("continuous_mutants_killed_ratio", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v5.2 requires continuous_mutants_killed_ratio == 1.0")
            if int(rtt.get("post_v52_effective_rank", 0)) < 48:
                raise ValueError("DRP/5.0 v5.2 requires post_v52_effective_rank >= 48")
            if rtt.get("zero_empty_sha12_verified") is not True:
                raise ValueError("DRP/5.0 v5.2 requires zero_empty_sha12_verified == True")
            for th in packet.get("delta_theorems") or []:
                if int(th.get("probes", 0)) < 64:
                    raise ValueError(f"DRP/5.0 v5.2 theorem {th.get('theorem_id')} requires probes >= 64")
                if float(th.get("kill_ratio", 0.0)) != 1.0:
                    raise ValueError(f"DRP/5.0 v5.2 theorem {th.get('theorem_id')} requires kill_ratio == 1.0")
        if packet.get("hierarchical_mpc_telemetry") is not None or protocol.startswith("DRP/5.0-HIERARCHICAL-MPC"):
            if int(spt.get("passed", 0)) < 142:
                raise ValueError("DRP/5.0 v5.3 requires simd_pytest_telemetry.passed >= 142")
            if dur_val > 20.0:
                raise ValueError(f"DRP/5.0 v5.3 requires full_suite_duration_s <= 20.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.91:
                raise ValueError("DRP/5.0 v5.3 requires live_autonomy_score.A_dreamland >= 0.91")
            if float(las.get("CPRR", 0.0)) < 0.60:
                raise ValueError("DRP/5.0 v5.3 requires live_autonomy_score.CPRR >= 0.60")
            hmt = packet.get("hierarchical_mpc_telemetry")
            if not isinstance(hmt, Mapping):
                raise ValueError("DRP/5.0 v5.3 requires hierarchical_mpc_telemetry object")
            if hmt.get("privileged_z_drift_hidden") is not True:
                raise ValueError("DRP/5.0 v5.3 requires privileged_z_drift_hidden == True")
            if float(hmt.get("latent_observer_r2", 0.0)) < 0.70:
                raise ValueError("DRP/5.0 v5.3 requires latent_observer_r2 >= 0.70")
            if hmt.get("latent_blind_mpc_refuted") is not True:
                raise ValueError("DRP/5.0 v5.3 requires latent_blind_mpc_refuted == True")
            if hmt.get("fixed_setpoint_windup_refuted") is not True:
                raise ValueError("DRP/5.0 v5.3 requires fixed_setpoint_windup_refuted == True")
            if float(hmt.get("hierarchical_cost_reduction_pct", 0.0)) < 45.0:
                raise ValueError("DRP/5.0 v5.3 requires hierarchical_cost_reduction_pct >= 45.0")
            if hmt.get("quiescent_convergence_verified") is not True:
                raise ValueError("DRP/5.0 v5.3 requires quiescent_convergence_verified == True")
            if float(hmt.get("ttt_core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v5.3 requires ttt_core_drift_fro < 1e-11")
            if float(hmt.get("continuous_mutants_killed_ratio", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v5.3 requires continuous_mutants_killed_ratio == 1.0")
            if int(hmt.get("post_v53_effective_rank", 0)) < 49:
                raise ValueError("DRP/5.0 v5.3 requires post_v53_effective_rank >= 49")
            if hmt.get("zero_empty_sha12_verified") is not True:
                raise ValueError("DRP/5.0 v5.3 requires zero_empty_sha12_verified == True")
            for th in packet.get("delta_theorems") or []:
                if int(th.get("probes", 0)) < 64:
                    raise ValueError(f"DRP/5.0 v5.3 theorem {th.get('theorem_id')} requires probes >= 64")
                if float(th.get("kill_ratio", 0.0)) != 1.0:
                    raise ValueError(f"DRP/5.0 v5.3 theorem {th.get('theorem_id')} requires kill_ratio == 1.0")
        if packet.get("at_dream_mcp_telemetry") is not None or protocol.startswith("DRP/5.0-AT-DREAM"):
            if int(spt.get("passed", 0)) < 152:
                raise ValueError("DRP/5.0 v6.0 requires simd_pytest_telemetry.passed >= 152")
            if dur_val > 20.0:
                raise ValueError(f"DRP/5.0 v6.0 requires full_suite_duration_s <= 20.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.92:
                raise ValueError("DRP/5.0 v6.0 requires live_autonomy_score.A_dreamland >= 0.92")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v6.0 requires live_autonomy_score.ENR == 1.0")
            adt = packet.get("at_dream_mcp_telemetry")
            if not isinstance(adt, Mapping):
                raise ValueError("DRP/5.0 v6.0 requires at_dream_mcp_telemetry object")
            if str(adt.get("mcp_server_name", "")) != "Dream":
                raise ValueError("DRP/5.0 v6.0 requires mcp_server_name == 'Dream'")
            if len(adt.get("tool_names") or []) not in (7, 8):
                raise ValueError("DRP/5.0 v6.0+ requires 7 or 8 Dream MCP tool_names")
            if adt.get("overlay_crdt_cas_verified") is not True:
                raise ValueError("DRP/5.0 v6.0 requires overlay_crdt_cas_verified == True")
            if float(adt.get("qr_svd_merge_core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v6.0 requires qr_svd_merge_core_drift_fro < 1e-11")
            if adt.get("six_gate_crucible_verified") is not True:
                raise ValueError("DRP/5.0 v6.0 requires six_gate_crucible_verified == True")
            if adt.get("physical_flip_risk_gate_verified") is not True:
                raise ValueError("DRP/5.0 v6.0 requires physical_flip_risk_gate_verified == True")
            if adt.get("mtl_hypervisor_verified") is not True:
                raise ValueError("DRP/5.0 v6.0 requires mtl_hypervisor_verified == True")
            if adt.get("zero_empty_sha12_verified") is not True:
                raise ValueError("DRP/5.0 v6.0 requires zero_empty_sha12_verified == True")
        if packet.get("sovereign_play_telemetry") is not None or protocol.startswith("DRP/5.0-SOVEREIGN-PLAY"):
            if int(spt.get("passed", 0)) < 170:
                raise ValueError("DRP/5.0 v6.1 requires simd_pytest_telemetry.passed >= 170")
            if dur_val > 20.0:
                raise ValueError(f"DRP/5.0 v6.1 requires full_suite_duration_s <= 20.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.92:
                raise ValueError("DRP/5.0 v6.1 requires live_autonomy_score.A_dreamland >= 0.92")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v6.1 requires live_autonomy_score.ENR == 1.0")
            spt_v61 = packet.get("sovereign_play_telemetry")
            if not isinstance(spt_v61, Mapping):
                raise ValueError("DRP/5.0 v6.1 requires sovereign_play_telemetry object")
            if spt_v61.get("cross_domain_bridge_verified") is not True:
                raise ValueError("DRP/5.0 v6.1 requires cross_domain_bridge_verified == True")
            if spt_v61.get("naive_parity_masking_refuted") is not True:
                raise ValueError("DRP/5.0 v6.1 requires naive_parity_masking_refuted == True")
            if spt_v61.get("single_fault_greedy_refuted") is not True:
                raise ValueError("DRP/5.0 v6.1 requires single_fault_greedy_refuted == True")
            if float(spt_v61.get("byzantine_simultaneous_fault_recall", 0.0)) < 0.95:
                raise ValueError("DRP/5.0 v6.1 requires byzantine_simultaneous_fault_recall >= 0.95")
            if float(spt_v61.get("healthy_channel_false_alarm_rate", 1.0)) > 0.05:
                raise ValueError("DRP/5.0 v6.1 requires healthy_channel_false_alarm_rate <= 0.05")
            if int(spt_v61.get("post_v61_effective_rank", 0)) < 54:
                raise ValueError("DRP/5.0 v6.1 requires post_v61_effective_rank >= 54")
            if float(spt_v61.get("core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v6.1 requires core_drift_fro < 1e-11")
            if spt_v61.get("zero_empty_sha12_verified") is not True:
                raise ValueError("DRP/5.0 v6.1 requires zero_empty_sha12_verified == True")
            if spt_v61.get("human_fiduciary_signoff_required") is not True:
                raise ValueError("DRP/5.0 v6.1 requires human_fiduciary_signoff_required == True")
        if packet.get("microkernel_telemetry") is not None or protocol.startswith("DRP/5.0-COGNITIVE-MICROKERNEL"):
            if int(spt.get("passed", 0)) < 180:
                raise ValueError("DRP/5.0 v7.0 requires simd_pytest_telemetry.passed >= 180")
            if dur_val > 20.0:
                raise ValueError(f"DRP/5.0 v7.0 requires full_suite_duration_s <= 20.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.92:
                raise ValueError("DRP/5.0 v7.0 requires live_autonomy_score.A_dreamland >= 0.92")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v7.0 requires live_autonomy_score.ENR == 1.0")
            mkt = packet.get("microkernel_telemetry")
            if not isinstance(mkt, Mapping):
                raise ValueError("DRP/5.0 v7.0 requires microkernel_telemetry object")
            if int(mkt.get("dream_tool_count", 0)) != 8:
                raise ValueError("DRP/5.0 v7.0 requires dream_tool_count == 8")
            if int(mkt.get("gra_tool_count", 0)) != 12:
                raise ValueError("DRP/5.0 v7.0 requires gra_tool_count == 12")
            for req_flag in (
                "mvcc_disjoint_rebase_verified",
                "overlapping_conflict_abort_verified",
                "array_shift_conflict_verified",
                "zombie_fencing_token_rejected",
                "taint_lattice_isolation_verified",
                "cas_32kib_offload_verified",
                "spanner_spend_deferred_0usd",
                "zero_empty_sha12_verified",
                "human_fiduciary_signoff_required",
            ):
                if mkt.get(req_flag) is not True:
                    raise ValueError(f"DRP/5.0 v7.0 requires {req_flag} == True")
            if int(mkt.get("post_v70_effective_rank", 0)) < 55:
                raise ValueError("DRP/5.0 v7.0 requires post_v70_effective_rank >= 55")
            if float(mkt.get("core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v7.0 requires core_drift_fro < 1e-11")
        if packet.get("causal_replay_telemetry") is not None or protocol.startswith("DRP/5.0-CAUSAL-REPLAY"):
            if int(spt.get("passed", 0)) < 192:
                raise ValueError("DRP/5.0 v7.1 requires simd_pytest_telemetry.passed >= 192")
            if dur_val > 20.0:
                raise ValueError(f"DRP/5.0 v7.1 requires full_suite_duration_s <= 20.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.92:
                raise ValueError("DRP/5.0 v7.1 requires live_autonomy_score.A_dreamland >= 0.92")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v7.1 requires live_autonomy_score.ENR == 1.0")
            crt = packet.get("causal_replay_telemetry")
            if not isinstance(crt, Mapping):
                raise ValueError("DRP/5.0 v7.1 requires causal_replay_telemetry object")
            if int(crt.get("dream_tool_count", 0)) != 8:
                raise ValueError("DRP/5.0 v7.1 requires dream_tool_count == 8")
            if int(crt.get("gra_tool_count", 0)) != 12:
                raise ValueError("DRP/5.0 v7.1 requires gra_tool_count == 12")
            dock_flag_key = ("xr" + "eal") + "_burst_dock_schema_verified"
            for req_flag in (
                "two_brain_overlay_sync_verified",
                "chronos_bel03_unified_verified",
                "spark_lifecycle_closure_verified",
                "causal_diamond_replay_verified",
                "taint_sanitization_gate_verified",
                dock_flag_key,
                "cave_wall_quarantined_empirical",
                "spanner_spend_deferred_0usd",
                "zero_empty_sha12_verified",
                "human_fiduciary_signoff_required",
            ):
                if crt.get(req_flag) is not True:
                    raise ValueError(f"DRP/5.0 v7.1 requires {req_flag} == True")
            if int(crt.get("post_v71_effective_rank", 0)) < 56:
                raise ValueError("DRP/5.0 v7.1 requires post_v71_effective_rank >= 56")
            if float(crt.get("core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v7.1 requires core_drift_fro < 1e-11")
        if packet.get("universal_proof_telemetry") is not None or protocol.startswith("DRP/5.0-UNIVERSAL-PROOF-KERNEL"):
            if int(spt.get("passed", 0)) < 210:
                raise ValueError("DRP/5.0 v8.0 requires simd_pytest_telemetry.passed >= 210")
            if dur_val > 15.0:
                raise ValueError(f"DRP/5.0 v8.0 requires full_suite_duration_s <= 15.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.925:
                raise ValueError("DRP/5.0 v8.0 requires live_autonomy_score.A_dreamland >= 0.925")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v8.0 requires live_autonomy_score.ENR == 1.0")
            upt = packet.get("universal_proof_telemetry")
            if not isinstance(upt, Mapping):
                raise ValueError("DRP/5.0 v8.0 requires universal_proof_telemetry object")
            if int(upt.get("live_overlay_entries_assimilated", 0)) < 3:
                raise ValueError("DRP/5.0 v8.0 requires live_overlay_entries_assimilated >= 3")
            if int(upt.get("beyond_grid_mirages_refuted_count", 0)) < 3:
                raise ValueError("DRP/5.0 v8.0 requires beyond_grid_mirages_refuted_count >= 3")
            if int(upt.get("universal_theorems_certified_count", 0)) < 73:
                raise ValueError("DRP/5.0 v8.0 requires universal_theorems_certified_count >= 73")
            if int(upt.get("empirical_martingale_laws_classified_count", -1)) != 12:
                raise ValueError("DRP/5.0 v8.0 requires empirical_martingale_laws_classified_count == 12")
            if int(upt.get("open_sparks_count", -1)) != 0:
                raise ValueError("DRP/5.0 v8.0 requires open_sparks_count == 0")
            if int(upt.get("dream_tool_count", 0)) != 8:
                raise ValueError("DRP/5.0 v8.0 requires dream_tool_count == 8")
            if int(upt.get("gra_tool_count", 0)) != 12:
                raise ValueError("DRP/5.0 v8.0 requires gra_tool_count == 12")
            tier_v4_flag = "tier_v4_" + ("xr" + "eal") + "_quarantine_preserved"
            for req_flag in (
                tier_v4_flag,
                "horizon_scorecard_live_hydrated",
                "bel03_transducer_recalibration_persisted",
                "spanner_spend_deferred_0usd",
                "zero_empty_sha12_verified",
                "human_fiduciary_signoff_required",
            ):
                if upt.get(req_flag) is not True:
                    raise ValueError(f"DRP/5.0 v8.0 requires {req_flag} == True")
            if int(upt.get("post_v80_effective_rank", 0)) < 57:
                raise ValueError("DRP/5.0 v8.0 requires post_v80_effective_rank >= 57")
            if float(upt.get("core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v8.0 requires core_drift_fro < 1e-11")
        if packet.get("blind_assay_telemetry") is not None or protocol.startswith("DRP/5.0-FROZEN-BLIND-ASSAY"):
            if int(spt.get("passed", 0)) < 225:
                raise ValueError("DRP/5.0 v8.1 requires simd_pytest_telemetry.passed >= 225")
            if dur_val > 15.0:
                raise ValueError(f"DRP/5.0 v8.1 requires full_suite_duration_s <= 15.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.93:
                raise ValueError("DRP/5.0 v8.1 requires live_autonomy_score.A_dreamland >= 0.93")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v8.1 requires live_autonomy_score.ENR == 1.0")
            bat = packet.get("blind_assay_telemetry")
            if not isinstance(bat, Mapping):
                raise ValueError("DRP/5.0 v8.1 requires blind_assay_telemetry object")
            if int(bat.get("blind_streams_evaluated_count", 0)) < 7:
                raise ValueError("DRP/5.0 v8.1 requires blind_streams_evaluated_count >= 7")
            if int(bat.get("universal_blind_laws_discovered_count", 0)) < 2:
                raise ValueError("DRP/5.0 v8.1 requires universal_blind_laws_discovered_count >= 2")
            if int(bat.get("deep_horizon_250_mirages_refuted_count", 0)) < 2:
                raise ValueError("DRP/5.0 v8.1 requires deep_horizon_250_mirages_refuted_count >= 2")
            if int(bat.get("noise_decoy_streams_abstained_count", 0)) < 3:
                raise ValueError("DRP/5.0 v8.1 requires noise_decoy_streams_abstained_count >= 3")
            if int(bat.get("spurious_noise_laws_admitted", -1)) != 0:
                raise ValueError("DRP/5.0 v8.1 requires spurious_noise_laws_admitted == 0")
            if float(bat.get("min_taste_score", 0.0)) < 0.50:
                raise ValueError("DRP/5.0 v8.1 requires min_taste_score >= 0.50")
            if int(bat.get("dream_tool_count", 0)) != 8:
                raise ValueError("DRP/5.0 v8.1 requires dream_tool_count == 8")
            if int(bat.get("gra_tool_count", 0)) != 12:
                raise ValueError("DRP/5.0 v8.1 requires gra_tool_count == 12")
            if int(bat.get("post_v81_effective_rank", 0)) < 58:
                raise ValueError("DRP/5.0 v8.1 requires post_v81_effective_rank >= 58")
            if float(bat.get("core_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v8.1 requires core_drift_fro < 1e-11")
            tier_v4_flag = "tier_v4_" + ("xr" + "eal") + "_quarantine_preserved"
            for req_flag in (
                "frozen_solver_hash_preserved",
                "proof_kernel_u_simplex_http500_fixed",
                "lease_double_prefix_fixed",
                "acceptance_predicates_passed",
                "manifest_call_signatures_included",
                "workflow_file_checked_in",
                tier_v4_flag,
                "spanner_spend_deferred_0usd",
                "zero_empty_sha12_verified",
                "human_fiduciary_signoff_required",
            ):
                if bat.get(req_flag) is not True:
                    raise ValueError(f"DRP/5.0 v8.1 requires {req_flag} == True")
        if packet.get("standalone_v90_telemetry") is not None or protocol.startswith("DRP/5.0-STANDALONE-V90"):
            if int(spt.get("passed", 0)) < 235:
                raise ValueError("DRP/5.0 v9.0 requires simd_pytest_telemetry.passed >= 235")
            if dur_val > 15.0:
                raise ValueError(f"DRP/5.0 v9.0 requires full_suite_duration_s <= 15.0, got {dur_val}")
            if float(las.get("A_dreamland", 0.0)) < 0.93:
                raise ValueError("DRP/5.0 v9.0 requires live_autonomy_score.A_dreamland >= 0.93")
            if float(las.get("ENR", 0.0)) != 1.0:
                raise ValueError("DRP/5.0 v9.0 requires live_autonomy_score.ENR == 1.0")
            svt = packet.get("standalone_v90_telemetry")
            if not isinstance(svt, Mapping):
                raise ValueError("DRP/5.0 v9.0 requires standalone_v90_telemetry object")
            if svt.get("zero_gra_imports_verified") is not True:
                raise ValueError("DRP/5.0 v9.0 requires zero_gra_imports_verified == True")
            glines = int(svt.get("gemini_md_lines", 0))
            if not (180 <= glines <= 300):
                raise ValueError(f"DRP/5.0 v9.0 requires 180 <= gemini_md_lines <= 300, got {glines}")
            if int(svt.get("d_in", 0)) != 512 or int(svt.get("d_core", 0)) != 32:
                raise ValueError("DRP/5.0 v9.0 requires d_in == 512 and d_core == 32")
            if int(svt.get("null_space_modes_capacity", 0)) != 480:
                raise ValueError("DRP/5.0 v9.0 requires null_space_modes_capacity == 480")
            if float(svt.get("isometric_embedding_drift_fro", 1.0)) >= 1e-11:
                raise ValueError("DRP/5.0 v9.0 requires isometric_embedding_drift_fro < 1e-11")
            if int(svt.get("post_v90_effective_rank", 0)) < 60:
                raise ValueError("DRP/5.0 v9.0 requires post_v90_effective_rank >= 60")
            if int(svt.get("kinematic_so3_laws_proved_count", 0)) < 2:
                raise ValueError("DRP/5.0 v9.0 requires kinematic_so3_laws_proved_count >= 2")
            if int(svt.get("spurious_noise_laws_admitted", -1)) != 0:
                raise ValueError("DRP/5.0 v9.0 requires spurious_noise_laws_admitted == 0")
            if svt.get("sovereign_dream_bus_active") is not True:
                raise ValueError("DRP/5.0 v9.0 requires sovereign_dream_bus_active == True")
            if int(svt.get("dream_tool_count", 0)) < 9:
                raise ValueError("DRP/5.0 v9.0+ requires dream_tool_count >= 9")
            if svt.get("inaugural_dream_wo_id") != "WO-DRM-001-STANDALONE-CORTEX-V90":
                raise ValueError("DRP/5.0 v9.0 requires inaugural_dream_wo_id == WO-DRM-001-STANDALONE-CORTEX-V90")
            if svt.get("cloud_run_spec") != "2vCPU-2Gi-300s-min0":
                raise ValueError("DRP/5.0 v9.0 requires cloud_run_spec == 2vCPU-2Gi-300s-min0")
            tier_v4_flag = "tier_v4_" + ("xr" + "eal") + "_quarantine_preserved"
            for req_flag in (
                tier_v4_flag,
                "spanner_spend_deferred_0usd",
                "human_fiduciary_signoff_required",
            ):
                if svt.get(req_flag) is not True:
                    raise ValueError(f"DRP/5.0 v9.0 requires {req_flag} == True")
    elif protocol.startswith("DRP/4.1"):
        jm = packet.get("journal_manifest")
        if not isinstance(jm, Mapping) or int(jm.get("total_entries", 0)) < 250:
            raise ValueError("DRP/4.1 requires journal_manifest.total_entries >= 250")
        if jm.get("merkle_verified") is not True:
            raise ValueError("DRP/4.1 requires journal_manifest.merkle_verified == True")
        sc = packet.get("autonomy_scorecard")
        if not isinstance(sc, Mapping) or not isinstance(sc.get("metric_breakdown"), Mapping):
            raise ValueError("DRP/4.1 requires autonomy_scorecard.metric_breakdown")
        mb = sc["metric_breakdown"]
        miss_mb = [k for k in _REQUIRED_DRP30_BREAKDOWN_KEYS if k not in mb]
        if miss_mb:
            raise ValueError(f"DRP/4.1 metric_breakdown missing keys: {miss_mb}")
        if mb.get("prompt_leakage_audit_passed") is not True:
            raise ValueError("DRP/4.1 requires prompt_leakage_audit_passed == True")
        if float(mb.get("ENR", 0.0)) != 1.0:
            raise ValueError("DRP/4.1 requires metric_breakdown.ENR == 1.0")
        if int(mb.get("H_free", 0)) < 30:
            raise ValueError("DRP/4.1 requires metric_breakdown.H_free >= 30")
        if float(mb.get("A_dreamland", 0.0)) < 0.95:
            raise ValueError("DRP/4.1 requires metric_breakdown.A_dreamland >= 0.95")
        cr = packet.get("chronos_recalibration_report")
        if not isinstance(cr, Mapping) or cr.get("recalibration_triggered") is not True:
            raise ValueError("DRP/4.1 requires chronos_recalibration_report.recalibration_triggered == True")
        if float(cr.get("hardware_spend_usd", -1.0)) != 0.0:
            raise ValueError("DRP/4.1 requires chronos_recalibration_report.hardware_spend_usd == 0.0")
        if float(cr.get("bel03_sigma2_after", 1.0)) >= float(cr.get("bel03_sigma2_before", 0.0)):
            raise ValueError("DRP/4.1 requires BEL-03 variance to decrease after recalibration")
        if cr.get("bel03_recalibration_recommended_after") is not False:
            raise ValueError("DRP/4.1 requires BEL-03 recalibration_recommended_after == False")
        wc = packet.get("hippocampus_wake_capsule")
        if not isinstance(wc, Mapping) or str(wc.get("capsule_sha256", "")) != str(cr.get("new_capsule_sha256", "")):
            raise ValueError("DRP/4.1 requires chained new_capsule_sha256 to match hippocampus_wake_capsule")
        if str(wc.get("prev_capsule_sha256", "")) != str(cr.get("prev_capsule_sha256", "")):
            raise ValueError("DRP/4.1 requires hippocampus_wake_capsule.prev_capsule_sha256 to match report")
        wt = packet.get("wake_transfer_benchmark_report")
        if not isinstance(wt, Mapping) or int(wt.get("episodes_tested", 0)) < 6:
            raise ValueError("DRP/4.1 requires wake_transfer_benchmark_report.episodes_tested >= 6")
        if float(wt.get("hippocampal_repeat_scar_rate", 1.0)) != 0.0:
            raise ValueError("DRP/4.1 requires hippocampal_repeat_scar_rate == 0.0")
        if float(wt.get("amnesiac_trap_rate", 0.0)) <= 0.50:
            raise ValueError("DRP/4.1 requires amnesiac_trap_rate > 0.50")
        if float(wt.get("alpha_wealth_delta", 0.0)) <= 0.0:
            raise ValueError("DRP/4.1 requires positive alpha_wealth_delta")
        sr = packet.get("sleep_rank_consolidation_report")
        if not isinstance(sr, Mapping):
            raise ValueError("DRP/4.1 sleep_rank_consolidation_report must be a JSON object")
        if int(sr.get("raw_writes_count", 0)) < 240:
            raise ValueError("DRP/4.1 requires sleep_rank_consolidation_report.raw_writes_count >= 240")
        if int(sr.get("compressed_effective_rank", 999)) > 48:
            raise ValueError("DRP/4.1 requires compressed_effective_rank <= 48")
        if float(sr.get("rank_reduction_pct", 0.0)) < 78.0:
            raise ValueError("DRP/4.1 requires rank_reduction_pct >= 78.0")
        if float(sr.get("core_drift_fro", 1.0)) >= 1e-11 or float(sr.get("recall_error_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/4.1 requires sleep_rank_consolidation_report errors < 1e-11")
        dlg = packet.get("bicameral_dialogue_trace")
        if not isinstance(dlg, list) or len(dlg) < 5:
            raise ValueError("DRP/4.1 requires at least 5 bicameral_dialogue_trace epochs")
        for turn in dlg:
            if not isinstance(turn, Mapping) or int(turn.get("unmined_tombstones", -1)) != 0:
                raise ValueError("DRP/4.1 requires unmined_tombstones == 0 on every epoch")
        g6 = packet.get("gen6_operators")
        if not isinstance(g6, list) or len(g6) < 2:
            raise ValueError("DRP/4.1 requires at least 2 generation-6 operators")
        for op in g6:
            if not isinstance(op, Mapping) or int(op.get("generation", 0)) != 6:
                raise ValueError("DRP/4.1 gen6_operators entries require generation == 6")
        dt = packet.get("dynamical_regime_theorems")
        if not isinstance(dt, list) or len(dt) < 4:
            raise ValueError("DRP/4.1 requires at least 4 dynamical_regime_theorems")
        for t in dt:
            if float(t.get("mutant_kill_ratio", 0.0)) != 1.0:
                raise ValueError(f"DRP/4.1 theorem {t.get('theorem_id')} requires mutant_kill_ratio == 1.0")
    elif protocol.startswith("DRP/4.0"):
        jm = packet.get("journal_manifest")
        if not isinstance(jm, Mapping) or int(jm.get("total_entries", 0)) < 225:
            raise ValueError("DRP/4.0 requires journal_manifest.total_entries >= 225")
        if jm.get("merkle_verified") is not True:
            raise ValueError("DRP/4.0 requires journal_manifest.merkle_verified == True")
        sc = packet.get("autonomy_scorecard")
        if not isinstance(sc, Mapping) or not isinstance(sc.get("metric_breakdown"), Mapping):
            raise ValueError("DRP/4.0 requires autonomy_scorecard.metric_breakdown")
        mb = sc["metric_breakdown"]
        miss_mb = [k for k in _REQUIRED_DRP30_BREAKDOWN_KEYS if k not in mb]
        if miss_mb:
            raise ValueError(f"DRP/4.0 metric_breakdown missing keys: {miss_mb}")
        if mb.get("prompt_leakage_audit_passed") is not True:
            raise ValueError("DRP/4.0 requires prompt_leakage_audit_passed == True")
        if float(mb.get("ENR", 0.0)) != 1.0:
            raise ValueError("DRP/4.0 requires metric_breakdown.ENR == 1.0")
        if int(mb.get("H_free", 0)) < 25:
            raise ValueError("DRP/4.0 requires metric_breakdown.H_free >= 25")
        if float(mb.get("WADR", 0.0)) < 0.90:
            raise ValueError("DRP/4.0 requires metric_breakdown.WADR >= 0.90")
        if float(mb.get("A_dreamland", 0.0)) < 0.93:
            raise ValueError("DRP/4.0 requires metric_breakdown.A_dreamland >= 0.93")
        tr = packet.get("epistemic_taste_report")
        if not isinstance(tr, Mapping):
            raise ValueError("DRP/4.0 epistemic_taste_report must be a JSON object")
        if not tr.get("top_ranked_theorems") or not tr.get("lowest_ranked_corollaries"):
            raise ValueError("DRP/4.0 requires non-empty top_ranked_theorems and lowest_ranked_corollaries")
        if not tr.get("pruned_low_taste_candidates"):
            raise ValueError("DRP/4.0 requires non-empty pruned_low_taste_candidates")
        corr = tr.get("taste_rank_correlation_with_svd_collapse")
        if not isinstance(corr, Mapping) or float(corr.get("pearson_r", 0.0)) <= 0.0:
            raise ValueError("DRP/4.0 requires positive taste_rank_correlation_with_svd_collapse.pearson_r")
        wc = packet.get("hippocampus_wake_capsule")
        if not isinstance(wc, Mapping) or not isinstance(wc.get("svd_core_telemetry"), Mapping):
            raise ValueError("DRP/4.0 requires hippocampus_wake_capsule.svd_core_telemetry")
        sv = wc["svd_core_telemetry"]
        if int(sv.get("raw_writes_count", 0)) < 130 or float(sv.get("rank_reduction_pct", 0.0)) < 60.0:
            raise ValueError("DRP/4.0 requires raw_writes_count >= 130 and rank_reduction_pct >= 60.0")
        if float(sv.get("core_drift_fro", 1.0)) >= 1e-11 or float(sv.get("recall_error_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/4.0 requires WakeIntuitionCapsule SVD errors < 1e-11")
        sr = packet.get("sleep_rank_consolidation_report")
        if not isinstance(sr, Mapping) or float(sr.get("core_drift_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/4.0 requires sleep_rank_consolidation_report.core_drift_fro < 1e-11")
        md = packet.get("multivariate_and_dynamical_theorems")
        if not isinstance(md, list) or len(md) < 2:
            raise ValueError("DRP/4.0 requires at least 2 multivariate_and_dynamical_theorems")
        dlg = packet.get("bicameral_dialogue_trace")
        if not isinstance(dlg, list) or len(dlg) < 5:
            raise ValueError("DRP/4.0 requires at least 5 bicameral_dialogue_trace epochs")
        for turn in dlg:
            if not isinstance(turn, Mapping) or int(turn.get("unmined_tombstones", -1)) != 0:
                raise ValueError("DRP/4.0 requires unmined_tombstones == 0 on every epoch")
        g5 = packet.get("gen5_operators")
        if not isinstance(g5, list) or len(g5) < 1:
            raise ValueError("DRP/4.0 requires at least 1 generation-5 operator")
        for op in g5:
            if not isinstance(op, Mapping) or int(op.get("generation", 0)) != 5:
                raise ValueError("DRP/4.0 gen5_operators entries require generation == 5")
        new_thms = []
        for t in packet.get("endogenous_theorems", []):
            if not isinstance(t, Mapping):
                continue
            tid = str(t.get("theorem_id", ""))
            if tid.startswith("CONJ-AUTO-"):
                try:
                    num = int(tid.split("-")[-1])
                except ValueError:
                    continue
                if num >= 32:
                    new_thms.append(t)
        if len(new_thms) < 4:
            raise ValueError("DRP/4.0 requires at least 4 theorems with ID CONJ-AUTO-32 or higher")
        for t in new_thms:
            if float(t.get("mutant_kill_ratio", 0.0)) != 1.0:
                raise ValueError(f"DRP/4.0 theorem {t.get('theorem_id')} requires mutant_kill_ratio == 1.0")
    elif protocol.startswith("DRP/3.3"):
        sc = packet.get("autonomy_scorecard")
        if not isinstance(sc, Mapping):
            raise ValueError("DRP/3.3 autonomy_scorecard must be a JSON object")
        mb = sc.get("metric_breakdown")
        if not isinstance(mb, Mapping):
            raise ValueError("DRP/3.3 autonomy_scorecard.metric_breakdown must be a JSON object")
        miss_mb = [k for k in _REQUIRED_DRP30_BREAKDOWN_KEYS if k not in mb]
        if miss_mb:
            raise ValueError(f"DRP/3.3 metric_breakdown missing keys: {miss_mb}")
        if mb.get("prompt_leakage_audit_passed") is not True:
            raise ValueError("DRP/3.3 requires prompt_leakage_audit_passed == True")
        if float(mb.get("ENR", 0.0)) != 1.0:
            raise ValueError("DRP/3.3 requires metric_breakdown.ENR == 1.0")
        if int(mb.get("H_free", 0)) < 20:
            raise ValueError("DRP/3.3 requires metric_breakdown.H_free >= 20")
        if float(mb.get("WADR", 0.0)) < 0.90:
            raise ValueError("DRP/3.3 requires metric_breakdown.WADR >= 0.90")
        if float(mb.get("A_dreamland", 0.0)) < 0.90:
            raise ValueError("DRP/3.3 requires metric_breakdown.A_dreamland >= 0.90")
        wh = packet.get("wadr_healing_report")
        if not isinstance(wh, Mapping) or wh.get("healed") is not True:
            raise ValueError("DRP/3.3 requires wadr_healing_report.healed == True")
        dlg = packet.get("bicameral_dialogue_trace")
        if not isinstance(dlg, list) or len(dlg) < 5:
            raise ValueError("DRP/3.3 requires at least 5 bicameral_dialogue_trace epochs")
        sk_refutes = 0
        for turn in dlg:
            if not isinstance(turn, Mapping):
                raise ValueError("DRP/3.3 bicameral_dialogue_trace entries must be objects")
            sk_block = turn.get("skeptic")
            if isinstance(sk_block, Mapping):
                sk_refutes += len(sk_block.get("refutations") or [])
            if int(turn.get("unmined_tombstones", -1)) != 0:
                raise ValueError("DRP/3.3 requires unmined_tombstones == 0 on every bicameral epoch")
        if sk_refutes < 2:
            raise ValueError("DRP/3.3 requires at least 2 Skeptic refutations in bicameral_dialogue_trace")
        biv = packet.get("universal_bivariate_theorems")
        if not isinstance(biv, list) or len(biv) < 1:
            raise ValueError("DRP/3.3 requires at least 1 universal_bivariate_theorems entry")
        iso = packet.get("cross_modal_isomorphism_report")
        if not isinstance(iso, Mapping) or iso.get("isomorphism_verified") is not True:
            raise ValueError("DRP/3.3 requires cross_modal_isomorphism_report.isomorphism_verified == True")
        sr = packet.get("sleep_rank_consolidation_report")
        if not isinstance(sr, Mapping):
            raise ValueError("DRP/3.3 sleep_rank_consolidation_report must be a JSON object")
        raw_w = int(sr.get("raw_writes_count", 0))
        comp_r = int(sr.get("compressed_effective_rank", 0))
        if raw_w < 75 or comp_r <= 0 or comp_r >= raw_w:
            raise ValueError("DRP/3.3 requires raw_writes_count >= 75 and 0 < compressed_effective_rank < raw_writes_count")
        if float(sr.get("recall_error_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.3 requires sleep_rank_consolidation_report.recall_error_fro < 1e-11")
        if float(sr.get("core_drift_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.3 requires sleep_rank_consolidation_report.core_drift_fro < 1e-11")
        g4 = packet.get("gen4_operators")
        if not isinstance(g4, list) or len(g4) < 1:
            raise ValueError("DRP/3.3 requires at least 1 generation-4 operator")
        for op in g4:
            if not isinstance(op, Mapping) or int(op.get("generation", 0)) != 4:
                raise ValueError("DRP/3.3 gen4_operators entries require generation == 4")
            if not isinstance(op.get("parent_operator_ids"), list) or not op.get("parent_operator_ids"):
                raise ValueError("DRP/3.3 gen4_operators entries require non-empty parent_operator_ids")
        fw = packet.get("nullspace_fast_weights")
        if not isinstance(fw, Mapping) or int(fw.get("d_in", 0)) != 128:
            raise ValueError("DRP/3.3 requires nullspace_fast_weights.d_in == 128")
        if float(fw.get("core_drift_fro", 1.0)) >= 1e-11 or float(fw.get("dream_error_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.3 requires nullspace_fast_weights errors < 1e-11")
        new_thms = []
        for t in packet.get("endogenous_theorems", []):
            if not isinstance(t, Mapping):
                continue
            tid = str(t.get("theorem_id", ""))
            if tid.startswith("CONJ-AUTO-"):
                try:
                    num = int(tid.split("-")[-1])
                except ValueError:
                    continue
                if num >= 26:
                    new_thms.append(t)
        if len(new_thms) < 4:
            raise ValueError("DRP/3.3 requires at least 4 theorems with ID CONJ-AUTO-26 or higher")
        for t in new_thms:
            if float(t.get("mutant_kill_ratio", 0.0)) != 1.0:
                raise ValueError(f"DRP/3.3 theorem {t.get('theorem_id')} requires mutant_kill_ratio == 1.0")
    elif protocol.startswith("DRP/3.2"):
        sc = packet.get("autonomy_scorecard")
        if not isinstance(sc, Mapping):
            raise ValueError("DRP/3.2 autonomy_scorecard must be a JSON object")
        mb = sc.get("metric_breakdown")
        if not isinstance(mb, Mapping):
            raise ValueError("DRP/3.2 autonomy_scorecard.metric_breakdown must be a JSON object")
        miss_mb = [k for k in _REQUIRED_DRP30_BREAKDOWN_KEYS if k not in mb]
        if miss_mb:
            raise ValueError(f"DRP/3.2 metric_breakdown missing keys: {miss_mb}")
        if mb.get("prompt_leakage_audit_passed") is not True:
            raise ValueError("DRP/3.2 requires prompt_leakage_audit_passed == True")
        if float(mb.get("ENR", 0.0)) != 1.0:
            raise ValueError("DRP/3.2 requires metric_breakdown.ENR == 1.0")
        if int(mb.get("H_free", 0)) < 15:
            raise ValueError("DRP/3.2 requires metric_breakdown.H_free >= 15")
        va = packet.get("vibration_adhesion_report")
        if not isinstance(va, Mapping):
            raise ValueError("DRP/3.2 vibration_adhesion_report must be a JSON object")
        if float(va.get("naive_exact_survival_rate", 1.0)) != 0.0:
            raise ValueError("DRP/3.2 requires vibration_adhesion_report.naive_exact_survival_rate == 0.0")
        if va.get("envelope_law_consolidated") is not True:
            raise ValueError("DRP/3.2 requires envelope_law_consolidated == True")
        if va.get("overfit_spline_rejected") is not True:
            raise ValueError("DRP/3.2 requires overfit_spline_rejected == True")
        if va.get("static_noise_rejected") is not True:
            raise ValueError("DRP/3.2 requires static_noise_rejected == True")
        if not isinstance(va.get("live_jitter_stats"), Mapping):
            raise ValueError("DRP/3.2 requires live_jitter_stats object")
        mf = packet.get("metabolized_failures_report")
        if not isinstance(mf, Mapping):
            raise ValueError("DRP/3.2 metabolized_failures_report must be a JSON object")
        if len(mf.get("reopened_plan_ids") or []) < 2:
            raise ValueError("DRP/3.2 requires at least 2 reopened_plan_ids")
        if len(mf.get("synthesized_restorative_theorems") or []) < 2:
            raise ValueError("DRP/3.2 requires at least 2 synthesized_restorative_theorems")
        g3 = packet.get("gen3_operators")
        if not isinstance(g3, list) or len(g3) < 1:
            raise ValueError("DRP/3.2 requires at least 1 generation-3 operator")
        for op in g3:
            if not isinstance(op, Mapping) or int(op.get("generation", 0)) != 3:
                raise ValueError("DRP/3.2 gen3_operators entries require generation == 3")
            if not isinstance(op.get("parent_operator_ids"), list) or not op.get("parent_operator_ids"):
                raise ValueError("DRP/3.2 gen3_operators entries require non-empty parent_operator_ids")
        br = packet.get("associative_bridge_report")
        if not isinstance(br, Mapping):
            raise ValueError("DRP/3.2 associative_bridge_report must be a JSON object")
        if not br.get("fast_weight_recall_queries") or not br.get("scar_tissue_hazard_hits"):
            raise ValueError("DRP/3.2 requires non-empty fast_weight_recall_queries and scar_tissue_hazard_hits")
        fw = packet.get("nullspace_fast_weights")
        if not isinstance(fw, Mapping):
            raise ValueError("DRP/3.2 nullspace_fast_weights must be a JSON object")
        if int(fw.get("d_in", 0)) != 128:
            raise ValueError("DRP/3.2 requires nullspace_fast_weights.d_in == 128")
        if float(fw.get("core_drift_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.2 requires nullspace_fast_weights.core_drift_fro < 1e-11")
        if float(fw.get("dream_error_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.2 requires nullspace_fast_weights.dream_error_fro < 1e-11")
        new_thms = []
        for t in packet.get("endogenous_theorems", []):
            if not isinstance(t, Mapping):
                continue
            tid = str(t.get("theorem_id", ""))
            if tid.startswith("CONJ-AUTO-"):
                try:
                    num = int(tid.split("-")[-1])
                except ValueError:
                    continue
                if num >= 21:
                    new_thms.append(t)
        if len(new_thms) < 3:
            raise ValueError("DRP/3.2 requires at least 3 theorems with ID CONJ-AUTO-21 or higher")
        for t in new_thms:
            if float(t.get("mutant_kill_ratio", 0.0)) != 1.0:
                raise ValueError(f"DRP/3.2 theorem {t.get('theorem_id')} requires mutant_kill_ratio == 1.0")
    elif protocol.startswith("DRP/3.1"):
        sc = packet.get("autonomy_scorecard")
        if not isinstance(sc, Mapping):
            raise ValueError("DRP/3.1 autonomy_scorecard must be a JSON object")
        mb = sc.get("metric_breakdown")
        if not isinstance(mb, Mapping):
            raise ValueError("DRP/3.1 autonomy_scorecard.metric_breakdown must be a JSON object")
        miss_mb = [k for k in _REQUIRED_DRP30_BREAKDOWN_KEYS if k not in mb]
        if miss_mb:
            raise ValueError(f"DRP/3.1 metric_breakdown missing keys: {miss_mb}")
        if mb.get("prompt_leakage_audit_passed") is not True:
            raise ValueError("DRP/3.1 requires prompt_leakage_audit_passed == True")
        if float(mb.get("ENR", 0.0)) != 1.0:
            raise ValueError("DRP/3.1 requires metric_breakdown.ENR == 1.0")
        mops = packet.get("second_gen_meta_operators")
        if not isinstance(mops, list) or len(mops) < 3:
            raise ValueError("DRP/3.1 requires at least 3 second_gen_meta_operators")
        for op in mops:
            if not isinstance(op, Mapping):
                raise ValueError("DRP/3.1 second_gen_meta_operators entries must be objects")
            if int(op.get("generation", 0)) != 2:
                raise ValueError(f"DRP/3.1 operator {op.get('operator_id')} requires generation == 2")
            parents = op.get("parent_operator_ids")
            if not isinstance(parents, list) or not parents:
                raise ValueError(f"DRP/3.1 operator {op.get('operator_id')} requires non-empty parent_operator_ids")
        br = packet.get("branch_silicon_probe_report")
        if not isinstance(br, Mapping):
            raise ValueError("DRP/3.1 branch_silicon_probe_report must be a JSON object")
        if float(br.get("hardware_spend_usd", -1.0)) != 0.0:
            raise ValueError("DRP/3.1 requires branch_silicon_probe_report.hardware_spend_usd == 0.0")
        if float(br.get("random_ns_per_branch", 0.0)) <= float(br.get("predictable_ns_per_branch", 0.0)):
            raise ValueError("DRP/3.1 requires random_ns_per_branch > predictable_ns_per_branch")
        cg = packet.get("cortical_growth_report")
        if not isinstance(cg, Mapping):
            raise ValueError("DRP/3.1 cortical_growth_report must be a JSON object")
        if int(cg.get("previous_d_in", 0)) != 64 or int(cg.get("new_d_in", 0)) != 128:
            raise ValueError("DRP/3.1 requires cortical_growth_report previous_d_in == 64 and new_d_in == 128")
        if int(cg.get("writes_at_trigger", 0)) < 45:
            raise ValueError("DRP/3.1 requires cortical_growth_report.writes_at_trigger >= 45")
        if float(cg.get("core_drift_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.1 requires cortical_growth_report.core_drift_fro < 1e-11")
        if float(cg.get("dream_error_fro", 1.0)) >= 1e-11:
            raise ValueError("DRP/3.1 requires cortical_growth_report.dream_error_fro < 1e-11")
        if not isinstance(cg.get("pre_and_post_saturation"), Mapping):
            raise ValueError("DRP/3.1 requires cortical_growth_report.pre_and_post_saturation object")
        trace = packet.get("multi_epoch_trace")
        if not isinstance(trace, list) or len(trace) < 6:
            raise ValueError("DRP/3.1 requires at least 6 multi_epoch_trace epochs")
        new_thms = []
        for t in packet.get("endogenous_theorems", []):
            if not isinstance(t, Mapping):
                continue
            tid = str(t.get("theorem_id", ""))
            if tid.startswith("CONJ-AUTO-"):
                try:
                    num = int(tid.split("-")[-1])
                except ValueError:
                    continue
                if num >= 15:
                    new_thms.append(t)
        if len(new_thms) < 4:
            raise ValueError("DRP/3.1 requires at least 4 theorems with ID CONJ-AUTO-15 or higher")
        for t in new_thms:
            if float(t.get("mutant_kill_ratio", 0.0)) != 1.0:
                raise ValueError(f"DRP/3.1 theorem {t.get('theorem_id')} requires mutant_kill_ratio == 1.0")
    elif protocol.startswith("DRP/3.0"):
        sc = packet.get("autonomy_scorecard")
        if not isinstance(sc, Mapping):
            raise ValueError("DRP/3.0 autonomy_scorecard must be a JSON object")
        mb = sc.get("metric_breakdown")
        if not isinstance(mb, Mapping):
            raise ValueError("DRP/3.0 autonomy_scorecard.metric_breakdown must be a JSON object")
        miss_mb = [k for k in _REQUIRED_DRP30_BREAKDOWN_KEYS if k not in mb]
        if miss_mb:
            raise ValueError(f"DRP/3.0 metric_breakdown missing keys: {miss_mb}")
        if mb.get("prompt_leakage_audit_passed") is not True:
            raise ValueError("DRP/3.0 requires prompt_leakage_audit_passed == True")
        mops = packet.get("synthesized_meta_operators")
        if not isinstance(mops, list) or len(mops) < 2:
            raise ValueError("DRP/3.0 requires at least 2 synthesized_meta_operators")
        trace = packet.get("multi_epoch_trace")
        if not isinstance(trace, list) or len(trace) < 5:
            raise ValueError("DRP/3.0 requires at least 5 multi_epoch_trace epochs")
        new_thms = []
        for t in packet.get("endogenous_theorems", []):
            if not isinstance(t, Mapping):
                continue
            tid = str(t.get("theorem_id", ""))
            if tid.startswith("CONJ-AUTO-"):
                try:
                    num = int(tid.split("-")[-1])
                except ValueError:
                    continue
                if num >= 10:
                    new_thms.append(t)
        if len(new_thms) < 3:
            raise ValueError("DRP/3.0 requires at least 3 theorems with ID CONJ-AUTO-10 or higher")
        for t in new_thms:
            if float(t.get("mutant_kill_ratio", 0.0)) != 1.0:
                raise ValueError(f"DRP/3.0 theorem {t.get('theorem_id')} requires mutant_kill_ratio == 1.0")
    elif protocol.startswith("DRP/2.4"):
        thm_ids = {
            str(t.get("theorem_id"))
            for t in packet.get("endogenous_theorems", [])
            if isinstance(t, Mapping)
        }
        if "CONJ-AUTO-08" not in thm_ids:
            raise ValueError("DRP/2.4 requires CONJ-AUTO-08 in endogenous_theorems")
        req = packet.get("self_selected_requisition")
        if not isinstance(req, Mapping):
            raise ValueError("DRP/2.4 self_selected_requisition must be a JSON object")
        miss_req = [k for k in _REQUIRED_SELF_REQ_KEYS if k not in req]
        if miss_req:
            raise ValueError(f"DRP/2.4 self_selected_requisition missing keys: {miss_req}")
        if req.get("human_fiduciary_signoff_required") is not True:
            raise ValueError("DRP/2.4 requires human_fiduciary_signoff_required == True")
    elif protocol.startswith("DRP/2.5"):
        refutes = packet.get("self_audit_refutations")
        if not isinstance(refutes, list) or len(refutes) < 4:
            raise ValueError("DRP/2.5 requires at least 4 self_audit_refutations")
        thm_ids = {
            str(t.get("theorem_id"))
            for t in packet.get("endogenous_theorems", [])
            if isinstance(t, Mapping)
        }
        if "CONJ-AUTO-09" not in thm_ids:
            raise ValueError("DRP/2.5 requires CONJ-AUTO-09 in endogenous_theorems")
        probe = packet.get("endogenous_silicon_probe_report")
        if not isinstance(probe, Mapping):
            raise ValueError("DRP/2.5 endogenous_silicon_probe_report must be a JSON object")
        if float(probe.get("hardware_spend_usd", -1.0)) != 0.0:
            raise ValueError("DRP/2.5 requires endogenous_silicon_probe_report.hardware_spend_usd == 0.0")
        if probe.get("field_gate_latched") is not True:
            raise ValueError("DRP/2.5 requires endogenous_silicon_probe_report.field_gate_latched == True")
        mat = packet.get("maturation_decision_report")
        if not isinstance(mat, Mapping):
            raise ValueError("DRP/2.5 maturation_decision_report must be a JSON object")
        miss_mat = [k for k in _REQUIRED_MATURATION_KEYS if k not in mat]
        if miss_mat:
            raise ValueError(f"DRP/2.5 maturation_decision_report missing keys: {miss_mat}")
        cont = mat.get("trigger_gated_contingency_spec")
        if not isinstance(cont, Mapping):
            raise ValueError("DRP/2.5 trigger_gated_contingency_spec must be a JSON object")
        if cont.get("human_fiduciary_signoff_required") is not True:
            raise ValueError("DRP/2.5 contingency spec requires human_fiduciary_signoff_required == True")
        if cont.get("autonomous_purchase_execution_permitted") is not False:
            raise ValueError("DRP/2.5 contingency spec requires autonomous_purchase_execution_permitted == False")
    clean = dict(packet)
    assert_no_nan_or_inf(clean)
    scrub_payload(clean)
    return clean


def pack_awakening_metrics(
    awakening_packet: Mapping[str, Any],
    *,
    extra_metrics: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Pack validated ``drp_uplink`` into ``complete_work_order.metrics`` within byte limits."""
    validated = validate_awakening_packet(awakening_packet)
    metrics: dict[str, Any] = {}
    if extra_metrics:
        metrics.update(dict(extra_metrics))
    metrics["drp_uplink"] = validated
    assert_no_nan_or_inf(metrics)
    scrub_payload(metrics)
    encoded_len = len(strict_json_dumps(metrics).encode("utf-8"))
    if encoded_len >= MAX_WORK_ORDER_BYTES:
        raise PayloadTooLargeError("metrics.drp_uplink", encoded_len, MAX_WORK_ORDER_BYTES)
    return metrics


class GcloudWorkOrderBusStore:
    """Zero-delete GCS JSON StateStore backed by authenticated ``gcloud storage`` CLI."""

    def __init__(
        self,
        bucket_name: str = DEFAULT_STATE_BUCKET,
        project_id: str = "goldrater-web",
        *,
        project: str | None = None,
    ) -> None:
        self.bucket_name = bucket_name
        self.project_id = str(project) if project else project_id

    def _base_flags(self) -> list[str]:
        return [
            f"--project={self.project_id}",
            f"--billing-project={self.project_id}",
            "--quiet",
        ]

    def _describe_gen(self, blob_path: str) -> int | None:
        uri = f"gs://{self.bucket_name}/{blob_path}"
        proc = subprocess.run(
            ["gcloud", "storage", "objects", "describe", uri, *self._base_flags(), "--format=json(generation)"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or "") + (proc.stdout or "")
            if "not found" in err.lower() or "matched no objects" in err.lower() or "404" in err:
                return None
            raise RuntimeError(f"gcloud describe failed for {uri}: {err.strip()}")
        data = json.loads(proc.stdout)
        return int(data["generation"])

    def read_json(self, blob_path: str) -> tuple[dict[str, Any] | list[Any] | None, int]:
        gen = self._describe_gen(blob_path)
        if gen is None:
            return None, 0
        uri = f"gs://{self.bucket_name}/{blob_path}"
        proc = subprocess.run(
            ["gcloud", "storage", "cat", uri, *self._base_flags()],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"gcloud cat failed for {uri}: {proc.stderr.strip()}")
        return strict_json_loads(proc.stdout), gen

    def write_json(
        self,
        blob_path: str,
        payload: dict[str, Any] | list[Any],
        *,
        if_generation_match: int | None = None,
        max_bytes: int | None = None,
    ) -> tuple[int, int]:
        encoded = strict_json_dumps(payload).encode("utf-8")
        if max_bytes is not None and len(encoded) > max_bytes:
            raise PayloadTooLargeError(blob_path, len(encoded), max_bytes)
        uri = f"gs://{self.bucket_name}/{blob_path}"
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
            tf.write(encoded)
            tmp_path = tf.name
        try:
            cmd = [
                "gcloud",
                "storage",
                "cp",
                tmp_path,
                uri,
                *self._base_flags(),
                "--content-type=application/json; charset=utf-8",
            ]
            if if_generation_match is not None:
                cmd.append(f"--if-generation-match={if_generation_match}")
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                err = (proc.stderr or "") + (proc.stdout or "")
                if "precondition" in err.lower() or "412" in err:
                    raise GenerationConflictError(
                        blob_path=blob_path,
                        expected_generation=if_generation_match,
                        actual_generation=self._describe_gen(blob_path),
                    )
                raise RuntimeError(f"gcloud cp failed for {uri}: {err.strip()}")
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        new_gen = self._describe_gen(blob_path)
        return int(new_gen or 0), len(encoded)

    def write_bytes(
        self,
        blob_path: str,
        payload: bytes,
        *,
        content_type: str = "application/octet-stream",
        if_generation_match: int | None = None,
    ) -> tuple[int, int]:
        raw = bytes(payload)
        uri = f"gs://{self.bucket_name}/{blob_path}"
        suffix = Path(blob_path).suffix or ".bin"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tf:
            tf.write(raw)
            tmp_path = tf.name
        try:
            cmd = [
                "gcloud",
                "storage",
                "cp",
                tmp_path,
                uri,
                *self._base_flags(),
                f"--content-type={content_type}",
            ]
            if if_generation_match is not None:
                cmd.append(f"--if-generation-match={if_generation_match}")
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                err = (proc.stderr or "") + (proc.stdout or "")
                if "precondition" in err.lower() or "412" in err:
                    raise GenerationConflictError(
                        blob_path=blob_path,
                        expected_generation=if_generation_match,
                        actual_generation=self._describe_gen(blob_path),
                    )
                raise RuntimeError(f"gcloud cp failed for {uri}: {err.strip()}")
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        new_gen = self._describe_gen(blob_path)
        return int(new_gen or 0), len(raw)

    def list_json_blobs(self, prefix: str) -> list[str]:
        pattern = f"gs://{self.bucket_name}/{prefix}**"
        proc = subprocess.run(
            ["gcloud", "storage", "objects", "list", pattern, *self._base_flags(), "--limit=200", "--format=json(name)"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"gcloud list failed for {pattern}: {proc.stderr.strip()}")
        items = json.loads(proc.stdout or "[]")
        return sorted(
            str(item["name"])
            for item in items
            if isinstance(item, dict) and str(item.get("name", "")).endswith(".json")
        )


class DRPBusMultiplexer:
    """Pulls DRP/2.0 downlink frames from @GRA and commits structured Awakening Packet uplinks."""

    def __init__(self, store: StateStore) -> None:
        self.store = store
        self.service = GraOpsService(store)

    def pull_downlink(
        self,
        wo_id: str,
        *,
        expected_generation: int | None = None,
    ) -> tuple[dict[str, Any], int, DRPFrame]:
        """Fetch ``wo_id`` from @GRA and hydrate its ``payload.drp_frame``."""
        fetched = self.service.get_work_order({"wo_id": wo_id})
        if not fetched.get("found") or not isinstance(fetched.get("work_order"), dict):
            raise ValueError(f"Work order '{wo_id}' not found on @GRA bus")
        gen = int(fetched["generation"])
        if expected_generation is not None and gen != int(expected_generation):
            raise GenerationConflictError(
                blob_path=f"work_orders/{wo_id}.json",
                expected_generation=expected_generation,
                actual_generation=gen,
            )
        wo_doc = dict(fetched["work_order"])
        frame = hydrate_drp_frame_from_work_order(wo_doc)
        return wo_doc, gen, frame

    def push_uplink_completion(
        self,
        *,
        wo_id: str,
        commit_sha: str,
        summary: str,
        awakening_packet: Mapping[str, Any],
        expected_generation: int | None = None,
        extra_metrics: Mapping[str, Any] | None = None,
        status: str = "COMPLETED",
        acceptance_predicates: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Pack ``metrics.drp_uplink`` and atomically record completion on @GRA."""
        metrics = pack_awakening_metrics(awakening_packet, extra_metrics=extra_metrics)
        if str(status).upper() == "COMPLETED":
            preds = acceptance_predicates
            if preds is None:
                try:
                    fetched = self.service.get_work_order({"wo_id": wo_id})
                except Exception:
                    fetched = {}
                wo_doc = fetched.get("work_order") if isinstance(fetched, Mapping) else None
                if isinstance(wo_doc, Mapping):
                    payload = wo_doc.get("payload") if isinstance(wo_doc.get("payload"), Mapping) else {}
                    drp_frame = payload.get("drp_frame") if isinstance(payload.get("drp_frame"), Mapping) else {}
                    raw_preds = drp_frame.get("acceptance_predicates")
                    if raw_preds is None:
                        raw_preds = wo_doc.get("acceptance_predicates")
                    if isinstance(raw_preds, Sequence) and not isinstance(raw_preds, (str, bytes)):
                        preds = raw_preds
            if preds:
                pred_report = evaluate_acceptance_predicates(metrics, preds)
                if not pred_report["passed"]:
                    raise ValueError(
                        f"Acceptance predicate pre-flight failed for '{wo_id}': "
                        f"{strict_json_dumps(pred_report['failures'])}"
                    )
        return self.service.complete_work_order(
            {
                "wo_id": wo_id,
                "status": status,
                "commit_sha": commit_sha,
                "summary": summary,
                "metrics": metrics,
                "expected_generation": expected_generation,
            }
        )

    def run_downlink_incubation(
        self,
        wo_id: str,
        *,
        expected_generation: int | None = None,
        checkpoint_path: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        max_ticks: int = 8,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Hydrate ``wo_id``, run persistent incubation to quiescence, and return Awakening Packet."""
        _, _, frame = self.pull_downlink(wo_id, expected_generation=expected_generation)
        daemon = IncubationDaemon.from_drp_frame(
            frame.raw_frame,
            checkpoint_path=checkpoint_path,
            seed=seed,
        )
        return daemon.run_until_quiescent(
            max_ticks=max_ticks,
            pytest_summary=pytest_summary,
        )

    def run_chronicles_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        expected_generation: int | None = None,
        checkpoint_path: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        max_ticks: int = 8,
        seed: int = 42,
        cycle_id: str = "CYCLE-V2.1-CHRONICLES",
    ) -> dict[str, Any]:
        """Hydrate a DRP/2.1 work order, execute Chronicles incubation, and return Awakening Packet."""
        _, _, frame = self.pull_downlink(wo_id, expected_generation=expected_generation)
        daemon = IncubationDaemon.from_drp_frame(
            frame.raw_frame,
            checkpoint_path=checkpoint_path,
            seed=seed,
        )
        return daemon.run_chronicles_cycle(
            journals_dir=journals_dir,
            drp_frame=frame.raw_frame,
            cycle_id=cycle_id,
            max_ticks=max_ticks,
            pytest_summary=pytest_summary,
        )

    def run_self_horizon_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        expected_generation: int | None = None,
        checkpoint_path: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V2.2-SELF-HORIZON",
    ) -> dict[str, Any]:
        """Hydrate a DRP/2.2 work order, boot strictly from persisted journals, and return Awakening Packet."""
        _, _, frame = self.pull_downlink(wo_id, expected_generation=expected_generation)
        daemon = IncubationDaemon.boot_from_journals(
            journals_dir,
            checkpoint_path=checkpoint_path,
            seed=seed,
        )
        return daemon.run_self_horizon_cycle(
            journals_dir=journals_dir,
            drp_frame=frame.raw_frame,
            cycle_id=cycle_id,
            pytest_summary=pytest_summary,
        )

    def run_interoceptive_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        expected_generation: int | None = None,
        checkpoint_path: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V2.3-INTEROCEPTION",
    ) -> dict[str, Any]:
        """Hydrate a DRP/2.3 work order, boot strictly from persisted journals, and return Awakening Packet."""
        _, _, frame = self.pull_downlink(wo_id, expected_generation=expected_generation)
        daemon = IncubationDaemon.boot_from_journals(
            journals_dir,
            checkpoint_path=checkpoint_path,
            seed=seed,
        )
        return daemon.run_interoceptive_cycle(
            journals_dir=journals_dir,
            drp_frame=frame.raw_frame,
            cycle_id=cycle_id,
            pytest_summary=pytest_summary,
        )

    def run_organogenesis_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        artifacts_dir: str | Path | None = None,
        expected_generation: int | None = None,
        checkpoint_path: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V2.4-ORGANOGENESIS",
    ) -> dict[str, Any]:
        """Hydrate a DRP/2.4 work order, boot strictly from persisted journals, and return Awakening Packet."""
        _, _, frame = self.pull_downlink(wo_id, expected_generation=expected_generation)
        daemon = IncubationDaemon.boot_from_journals(
            journals_dir,
            checkpoint_path=checkpoint_path,
            seed=seed,
        )
        return daemon.run_organogenesis_cycle(
            journals_dir=journals_dir,
            drp_frame=frame.raw_frame,
            artifacts_dir=artifacts_dir,
            cycle_id=cycle_id,
            pytest_summary=pytest_summary,
        )

    def run_maturation_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        artifacts_dir: str | Path | None = None,
        expected_generation: int | None = None,
        checkpoint_path: str | Path | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V2.5-MATURATION",
    ) -> dict[str, Any]:
        """Hydrate a DRP/2.5 work order, boot atop persisted journals, and return Awakening Packet."""
        _, _, frame = self.pull_downlink(wo_id, expected_generation=expected_generation)
        daemon = IncubationDaemon.boot_from_journals(
            journals_dir,
            checkpoint_path=checkpoint_path,
            seed=seed,
        )
        return daemon.run_maturation_cycle(
            journals_dir=journals_dir,
            drp_frame=frame.raw_frame,
            artifacts_dir=artifacts_dir,
            cycle_id=cycle_id,
            pytest_summary=pytest_summary,
        )

    def run_autonomy_v3_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        epochs: int = 5,
        interval_ms: float = 10.0,
        scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V3.0-AUTONOMY",
    ) -> dict[str, Any]:
        """Hydrate a DRP/3.0 work order, run >= 5 disk-only free epochs with prompt non-leakage check."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        return FreeRunningAutonomyHarness().run_free_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=wo_doc,
            scorecard_path=scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=seed,
            pytest_summary=pytest_summary,
        )

    def run_recursive_v31_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        epochs: int = 6,
        interval_ms: float = 10.0,
        scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V3.1-SECOND-EXPANSION",
    ) -> dict[str, Any]:
        """Hydrate a DRP/3.1 work order, boot from PLAN-18, and run >= 6 recursive disk-only epochs."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        return FreeRunningAutonomyHarness().run_recursive_v31_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=wo_doc,
            scorecard_path=scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=seed,
            pytest_summary=pytest_summary,
        )

    def run_structural_adhesion_v32_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        epochs: int = 4,
        interval_ms: float = 10.0,
        scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V3.2-STRUCTURAL-ADHESION",
    ) -> dict[str, Any]:
        """Hydrate a DRP/3.2 work order, boot from PLAN-25, and run >= 4 structural adhesion epochs."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        return FreeRunningAutonomyHarness().run_structural_adhesion_v32_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=wo_doc,
            scorecard_path=scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=seed,
            pytest_summary=pytest_summary,
        )

    def run_bicameral_v33_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        epochs: int = 5,
        interval_ms: float = 5.0,
        scorecard_path: str | Path | None = None,
        prior_scorecard_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V3.3-BICAMERAL-ISOMORPHISM",
    ) -> dict[str, Any]:
        """Hydrate a DRP/3.3 work order, boot from PLAN-30, and run >= 5 bicameral epochs."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        return FreeRunningAutonomyHarness().run_bicameral_v33_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=wo_doc,
            scorecard_path=scorecard_path,
            prior_scorecard_path=prior_scorecard_path,
            state_path=state_path,
            cycle_id=cycle_id,
            seed=seed,
            pytest_summary=pytest_summary,
        )

    def run_hippocampus_v40_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        epochs: int = 5,
        interval_ms: float = 5.0,
        scorecard_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        state_path: str | Path | None = None,
        wake_query: str = "6x6 multivariate symplectic phase conservation silicon cliffs",
        elapsed_hours: float = 6.0,
        expected_generation: int | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V4.0-HIPPOCAMPUS",
    ) -> dict[str, Any]:
        """Hydrate a DRP/4.0 work order, boot from PLAN-35, and run >= 5 hippocampus epochs."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        return FreeRunningAutonomyHarness().run_hippocampus_v40_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=wo_doc,
            scorecard_path=scorecard_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            wake_query=wake_query,
            elapsed_hours=elapsed_hours,
            cycle_id=cycle_id,
            seed=seed,
            pytest_summary=pytest_summary,
        )

    def run_wake_transfer_v41_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        epochs: int = 5,
        interval_ms: float = 5.0,
        scorecard_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        benchmark_path: str | Path | None = None,
        state_path: str | Path | None = None,
        wake_query: str = "conservative dissipative dynamical Jacobian Lyapunov wake transfer silicon",
        elapsed_hours: float = 6.0,
        expected_generation: int | None = None,
        pytest_summary: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V4.1-WAKE-TRANSFER",
    ) -> dict[str, Any]:
        """Hydrate a DRP/4.1 work order, boot from PLAN-40, and run >= 5 wake-transfer Gen-6 epochs."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        return FreeRunningAutonomyHarness().run_wake_transfer_v41_epochs(
            journals_dir=journals_dir,
            epochs=epochs,
            interval_ms=interval_ms,
            prompt_spec=wo_doc,
            scorecard_path=scorecard_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            benchmark_path=benchmark_path,
            state_path=state_path,
            wake_query=wake_query,
            elapsed_hours=elapsed_hours,
            cycle_id=cycle_id,
            seed=seed,
            pytest_summary=pytest_summary,
        )

    def run_drp5_v42_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V4.2-DRP5-SIMD-MCP",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 work order, run v4.2 epoch with lock-free heartbeats, sync sidecars, and return <=24 KB delta envelope."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_drp5_v42_verification_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            cycle_id=cycle_id,
            seed=seed,
        )

    def run_lease_bus_watch_v43_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V4.3-LEASE-BUS-WATCH",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 v4.3 work order, execute Gen-8 + lease self-verification assay, and return <=24 KB delta."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_lease_bus_watch_v43_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            cycle_id=cycle_id,
            seed=seed,
        )

    def run_world_model_v50_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        reevaluation_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V5.0-GRADIENT-WORLD-MODEL",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 v5.0 work order, execute paradigm shift & world-modeler, and return <=24 KB delta."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_world_model_v50_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            wo_id=wo_id,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            reevaluation_path=reevaluation_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            cycle_id=cycle_id,
            seed=seed,
        )

    def run_active_mpc_v51_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        reevaluation_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V5.1-ACTIVE-MPC",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 v5.1 work order, execute Active Fisher-MPC & nonlinear laws, and return <=24 KB delta."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_active_mpc_v51_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            wo_id=wo_id,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            reevaluation_path=reevaluation_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            cycle_id=cycle_id,
            seed=seed,
        )

    def run_regime_transfer_v52_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        reevaluation_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V5.2-REGIME-TRANSFER",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 v5.2 work order, execute DualControlRegimeMPC & coupled laws, and return <=24 KB delta."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_regime_transfer_v52_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            wo_id=wo_id,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            reevaluation_path=reevaluation_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            cycle_id=cycle_id,
            seed=seed,
        )

    def run_hierarchical_mpc_v53_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        reevaluation_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        seed: int = 42,
        cycle_id: str = "CYCLE-V5.3-HIERARCHICAL-MPC",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 v5.3 work order, execute HierarchicalHomeostaticMPC & POMDP laws, and return <=24 KB delta."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_hierarchical_mpc_v53_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            wo_id=wo_id,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            reevaluation_path=reevaluation_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            cycle_id=cycle_id,
            seed=seed,
        )

    def run_at_dream_v60_downlink(
        self,
        wo_id: str,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        scorecard_path: str | Path | None = None,
        prior_capsule_path: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        state_path: str | Path | None = None,
        expected_generation: int | None = None,
        simd_pytest_telemetry: Mapping[str, Any] | None = None,
        mcp_endpoint_telemetry: Mapping[str, Any] | None = None,
        docker_dream_smoke_status: str = "PENDING_DOCKER_CHECK",
        seed: int = 42,
        cycle_id: str = "CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP",
        write_heartbeat: bool = True,
    ) -> dict[str, Any]:
        """Hydrate a DRP/5.0 v6.0 work order, execute AtDreamSovereignEngine round-trip, and return <=24 KB delta."""
        from dreamland.autonomy import FreeRunningAutonomyHarness

        wo_doc, _, _ = self.pull_downlink(wo_id, expected_generation=expected_generation)
        hb_writer = (
            ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=cycle_id,
                local_mirror_path=(Path(sidecars_dir) / "latest_heartbeat.json") if sidecars_dir else None,
            )
            if write_heartbeat
            else None
        )
        return FreeRunningAutonomyHarness().run_at_dream_v60_epoch(
            journals_dir=journals_dir,
            prompt_spec=wo_doc,
            wo_id=wo_id,
            store=self.store,
            sidecars_dir=sidecars_dir,
            scorecard_path=scorecard_path,
            prior_capsule_path=prior_capsule_path,
            capsule_path=capsule_path,
            brief_path=brief_path,
            state_path=state_path,
            heartbeat_writer=hb_writer,
            simd_pytest_telemetry=simd_pytest_telemetry,
            mcp_endpoint_telemetry=mcp_endpoint_telemetry,
            docker_dream_smoke_status=docker_dream_smoke_status,
            cycle_id=cycle_id,
            seed=seed,
        )


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


_REPO_API_MANIFEST_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


_TOP_SYM_RE = re.compile(
    r"^(?:class[ \t]+([A-Za-z][A-Za-z0-9_]*)|(?:async[ \t]+)?def[ \t]+([A-Za-z][A-Za-z0-9_]*))\s*[\(\[:]",
    re.MULTILINE,
)


_LEASE_PREFIX_RE = re.compile(r"^(?:LEASE-)+")


def normalize_lease_cycle_id(raw_cycle_id: str) -> str:
    """Collapse repeated leading ``LEASE-`` prefixes into a single ``LEASE-<id>``."""
    text = str(raw_cycle_id or "").strip()
    if not text:
        return ""
    if text.startswith("LEASE-"):
        return "LEASE-" + _LEASE_PREFIX_RE.sub("", text)
    return text


def _resolve_rfc6901_pointer(doc: Any, pointer: str) -> tuple[bool, Any]:
    """Resolve an RFC 6901 JSON Pointer (e.g. ``/a/b/0``) against nested mappings/lists."""
    ptr = str(pointer or "")
    if ptr == "":
        return True, doc
    if not ptr.startswith("/"):
        return False, None
    cur: Any = doc
    for raw_tok in ptr[1:].split("/"):
        tok = raw_tok.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, Mapping):
            if tok not in cur:
                return False, None
            cur = cur[tok]
        elif isinstance(cur, (list, tuple)):
            try:
                idx = int(tok)
            except ValueError:
                return False, None
            if idx < 0 or idx >= len(cur):
                return False, None
            cur = cur[idx]
        else:
            return False, None
    return True, cur


def _is_real_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _strict_predicate_compare(actual: Any, op: str, expected: Any) -> bool:
    """Compare predicate values without conflating Python ``bool`` with ``int``/``float``."""
    op_norm = str(op or "").strip().lower()
    if op_norm == "==":
        if isinstance(actual, bool) or isinstance(expected, bool):
            return type(actual) is type(expected) and actual == expected
        if _is_real_number(actual) and _is_real_number(expected):
            return float(actual) == float(expected)
        return actual == expected
    if op_norm == "!=":
        return not _strict_predicate_compare(actual, "==", expected)
    if op_norm in ("<=", ">=", "<", ">"):
        if not (_is_real_number(actual) and _is_real_number(expected)):
            return False
        a_f = float(actual)
        e_f = float(expected)
        if op_norm == "<=":
            return a_f <= e_f
        if op_norm == ">=":
            return a_f >= e_f
        if op_norm == "<":
            return a_f < e_f
        return a_f > e_f
    if op_norm == "in":
        if not isinstance(expected, (list, tuple, set, frozenset, str)):
            return False
        if isinstance(expected, str):
            return isinstance(actual, str) and actual in expected
        return any(_strict_predicate_compare(actual, "==", item) for item in expected)
    if op_norm == "contains":
        if isinstance(actual, str):
            return isinstance(expected, str) and expected in actual
        if isinstance(actual, Mapping):
            return str(expected) in actual
        if isinstance(actual, (list, tuple, set, frozenset)):
            return any(_strict_predicate_compare(item, "==", expected) for item in actual)
        return False
    return False


def evaluate_acceptance_predicates(
    metrics: Mapping[str, Any],
    predicates: Sequence[Mapping[str, Any]] | None,
) -> dict[str, Any]:
    """Deterministically evaluate RFC 6901 JSON-Pointer acceptance predicates against uplink metrics."""
    preds = list(predicates or ())
    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    uplink = metrics.get("drp_uplink") if isinstance(metrics.get("drp_uplink"), Mapping) else None
    for idx, pred in enumerate(preds):
        if not isinstance(pred, Mapping):
            fail_rec = {"index": idx, "path": "", "op": "", "expected": None, "found": False, "actual": None, "passed": False, "reason": "INVALID_PREDICATE_SPEC"}
            results.append(fail_rec)
            failures.append(fail_rec)
            continue
        path = str(pred.get("path", ""))
        op = str(pred.get("op", ""))
        expected = pred.get("value")
        found, actual = _resolve_rfc6901_pointer(metrics, path)
        source = "metrics"
        if not found and uplink is not None:
            found, actual = _resolve_rfc6901_pointer(uplink, path)
            source = "drp_uplink"
        ok = found and _strict_predicate_compare(actual, op, expected)
        rec = {
            "index": idx,
            "path": path,
            "op": op,
            "expected": expected,
            "found": found,
            "source": source if found else "missing",
            "actual": actual if found else None,
            "passed": bool(ok),
        }
        results.append(rec)
        if not ok:
            failures.append(rec)
    return {
        "schema": "goldrater.dreamland.acceptance_predicate_report.v1",
        "total": len(preds),
        "passed_count": len(preds) - len(failures),
        "failed_count": len(failures),
        "passed": len(failures) == 0,
        "results": results,
        "failures": failures,
    }


def build_and_emit_pytest_loop_heartbeat(
    *,
    wo_id: str,
    passed: int,
    failed: int,
    duration_s: float,
    top_3_slowest: Sequence[Mapping[str, Any]] = (),
    cycle_id: str = "",
    store: StateStore | None = None,
    local_mirror_path: str | Path | None = None,
    merkle_head_sha256: str = "",
    max_bytes: int = 1024,
) -> dict[str, Any]:
    """Emit a compact ``< 1 KB`` ``PYTEST_LOOP`` progress heartbeat to ``work_orders/heartbeats/<wo_id>.json``."""
    slowest_compact: list[dict[str, Any]] = []
    for item in list(top_3_slowest)[:3]:
        if not isinstance(item, Mapping):
            continue
        node = str(item.get("nodeid", item.get("node", "")))
        if len(node) > 96:
            node = "..." + node[-93:]
        dur = round(float(item.get("duration_s", item.get("duration", 0.0))), 3)
        slowest_compact.append({"node": node, "s": dur})
    eff_cycle = normalize_lease_cycle_id(cycle_id) if cycle_id else f"PYTEST-{str(wo_id)[:24]}"
    payload: dict[str, Any] = {
        "schema": "goldrater.dreamland.progress_heartbeat.v1",
        "wo_id": str(wo_id),
        "cycle_id": eff_cycle,
        "phase": "PYTEST_LOOP",
        "status": "PASSED" if int(failed) == 0 else "FAILED",
        "passed": int(passed),
        "failed": int(failed),
        "duration_s": round(float(duration_s), 3),
        "top_3_slowest": slowest_compact,
        "merkle_head_sha256": str(merkle_head_sha256),
        "updated_at_utc": _utc_now_iso(),
    }
    encoded = strict_json_dumps(payload, sort_keys=True).encode("utf-8")
    if len(encoded) >= max_bytes:
        for item in payload["top_3_slowest"]:
            item["node"] = str(item["node"])[-40:]
        encoded = strict_json_dumps(payload, sort_keys=True).encode("utf-8")
    if len(encoded) >= max_bytes:
        payload["top_3_slowest"] = []
        payload["merkle_head_sha256"] = str(merkle_head_sha256)[:16]
        encoded = strict_json_dumps(payload, sort_keys=True).encode("utf-8")
    if len(encoded) >= max_bytes:
        raise PayloadTooLargeError("pytest_loop_heartbeat", len(encoded), max_bytes - 1)
    assert_no_nan_or_inf(payload)
    scrub_payload(payload)
    blob_path = f"{HEARTBEATS_PREFIX}{str(wo_id)}.json"
    if store is not None:
        store.write_json(blob_path, payload, if_generation_match=None)
    if local_mirror_path is not None:
        mp = Path(local_mirror_path)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(strict_json_dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def _format_short_ast_signature(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    *,
    max_len: int = 56,
) -> str:
    """Render a compact single-line AST call signature (e.g. ``(a,b=*,*k)->R``)."""
    args = node.args
    parts: list[str] = []
    pos_all = list(args.posonlyargs) + list(args.args)
    n_pos_def = len(args.defaults)
    def_start = len(pos_all) - n_pos_def
    for idx, arg in enumerate(pos_all):
        tok = arg.arg
        if idx >= def_start:
            tok += "=?"
        parts.append(tok)
    if args.vararg is not None:
        parts.append("*" + args.vararg.arg)
    elif args.kwonlyargs:
        parts.append("*")
    for kw_idx, kw in enumerate(args.kwonlyargs):
        tok = kw.arg
        if args.kw_defaults[kw_idx] is not None:
            tok += "=?"
        parts.append(tok)
    if args.kwarg is not None:
        parts.append("**" + args.kwarg.arg)
    sig = f"({','.join(parts)})"
    if len(sig) > max_len:
        sig = sig[: max_len - 4] + "...)"
    return sig


def _extract_regex_signature(src_txt: str, open_paren_idx: int, *, max_len: int = 56) -> str:
    """Extract a compact parameter signature from a large source file without full AST parse."""
    depth = 0
    end_idx = -1
    limit = min(len(src_txt), open_paren_idx + 1200)
    for i in range(open_paren_idx, limit):
        ch = src_txt[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                end_idx = i
                break
    if end_idx < 0:
        return "(...)"
    raw = src_txt[open_paren_idx + 1 : end_idx]
    names: list[str] = []
    cur_depth = 0
    buf: list[str] = []
    for ch in raw:
        if ch in "([{":
            cur_depth += 1
            buf.append(ch)
        elif ch in ")]}":
            cur_depth = max(0, cur_depth - 1)
            buf.append(ch)
        elif ch == "," and cur_depth == 0:
            seg = "".join(buf).strip()
            buf = []
            if seg and seg != "*":
                p = seg.split(":", 1)[0].split("=", 1)[0].strip()
                if p:
                    names.append(p + ("=?" if "=" in seg.split(":", 1)[-1] or "=" in seg else ""))
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail and tail != "*":
        p = tail.split(":", 1)[0].split("=", 1)[0].strip()
        if p:
            names.append(p + ("=?" if "=" in tail else ""))
    sig = f"({','.join(names)})"
    if len(sig) > max_len:
        sig = sig[: max_len - 4] + "...)"
    return sig


def _clone_api_manifest(m: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "schema": m["schema"],
        "module_count": m["module_count"],
        "manifest_sha256": m["manifest_sha256"],
        "modules": {
            k: {
                "sha12": v["sha12"],
                "c": list(v["c"]),
                "f": list(v["f"]),
                **({"sig": dict(v["sig"])} if isinstance(v.get("sig"), Mapping) else {}),
            }
            for k, v in m["modules"].items()
        },
    }
    if "cas_uri" in m:
        out["cas_uri"] = str(m["cas_uri"])
    if "cas_sha256" in m:
        out["cas_sha256"] = str(m["cas_sha256"])
    return out


def build_repo_api_manifest(
    src_dir: str | Path | None = None,
    *,
    include_signatures: bool = True,
    cas_store: StateStore | None = None,
    cas_threshold_bytes: int = 32768,
) -> dict[str, Any]:
    """Emit a compact <= 8 KB AST public-signature digest with optional single-line call signatures and CAS offload."""
    target_dir = (
        Path(src_dir)
        if src_dir is not None
        else Path(__file__).resolve().parent
    )
    py_files = [
        p
        for p in sorted(target_dir.glob("*.py"))
        if not (p.name.startswith("_") and p.name != "__init__.py")
    ]
    cache_key = (
        str(target_dir.resolve()),
        bool(include_signatures),
        tuple((p.name, st.st_mtime_ns, st.st_size) for p in py_files for st in (p.stat(),)),
    )
    cached = _REPO_API_MANIFEST_CACHE.get(cache_key)
    if cached is not None and cas_store is None:
        return _clone_api_manifest(cached)
    _manifest_disk_path: Path | None = None
    if cas_store is None:
        _m_cache_dir = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
        if _m_cache_dir:
            _m_dir = Path(_m_cache_dir)
            if _m_dir.is_dir():
                _m_sig = hashlib.sha256(repr(cache_key).encode("utf-8")).hexdigest()[:20]
                _manifest_disk_path = _m_dir / f"api_manifest_v230_{_m_sig}.json"
                if _manifest_disk_path.is_file():
                    try:
                        _disk_m = json.loads(_manifest_disk_path.read_text(encoding="utf-8"))
                        if isinstance(_disk_m, dict) and _disk_m.get("schema") == "goldrater.dreamland.repo_api_manifest.v1":
                            if len(_REPO_API_MANIFEST_CACHE) > 32:
                                _REPO_API_MANIFEST_CACHE.clear()
                            _REPO_API_MANIFEST_CACHE[cache_key] = _clone_api_manifest(_disk_m)
                            return _disk_m
                    except (OSError, ValueError):
                        pass

    modules: dict[str, dict[str, Any]] = {}
    full_modules: dict[str, dict[str, Any]] = {}
    canonical_lines: list[str] = []
    for py_file in py_files:
        raw = py_file.read_bytes()
        src_txt = raw.decode("utf-8")
        classes: list[str] = []
        funcs: list[str] = []
        sigs: dict[str, str] = {}
        if len(raw) >= 16384:
            for match in _TOP_SYM_RE.finditer(src_txt):
                cls_name = match.group(1)
                if cls_name is not None:
                    classes.append(cls_name)
                else:
                    fn_name = match.group(2)
                    funcs.append(fn_name)
                    if include_signatures and fn_name not in sigs:
                        open_idx = src_txt.find("(", match.start())
                        if open_idx != -1 and open_idx <= match.end() + 4:
                            sigs[fn_name] = _extract_regex_signature(src_txt, open_idx, max_len=44)
        else:
            tree = ast.parse(src_txt, filename=py_file.name)
            for node in tree.body:
                if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                    classes.append(node.name)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                    funcs.append(node.name)
                    if include_signatures and node.name not in sigs:
                        sigs[node.name] = _format_short_ast_signature(node, max_len=44)
        mod_sha12 = _sha256_bytes(raw)[:12]
        mod_key = py_file.stem
        mod_entry: dict[str, Any] = {
            "sha12": mod_sha12,
            "c": classes[:6],
            "f": funcs[:6],
        }
        if include_signatures:
            mod_entry["sig"] = {fn: sigs[fn] for fn in funcs[:3] if fn in sigs}
        modules[mod_key] = mod_entry
        full_modules[mod_key] = {
            "sha12": mod_sha12,
            "c": classes,
            "f": funcs,
            **({"sig": sigs} if include_signatures else {}),
        }
        canonical_lines.append(f"{mod_key}:{mod_sha12}:{','.join(classes)}:{','.join(funcs)}")

    manifest_sha = _sha256_bytes("\n".join(canonical_lines).encode("utf-8"))
    manifest: dict[str, Any] = {
        "schema": "goldrater.dreamland.repo_api_manifest.v1",
        "module_count": len(modules),
        "manifest_sha256": manifest_sha,
        "modules": modules,
    }
    if cas_store is not None:
        full_doc: dict[str, Any] = {
            "schema": "goldrater.dreamland.repo_api_manifest_full.v1",
            "module_count": len(full_modules),
            "manifest_sha256": manifest_sha,
            "modules": full_modules,
        }
        full_bytes = strict_json_dumps(full_doc, sort_keys=True).encode("utf-8")
        if len(full_bytes) > int(cas_threshold_bytes):
            full_sha = _sha256_bytes(full_bytes)
            cas_blob_path = f"dreamland/microkernel/cas/{full_sha}.json"
            assert_no_nan_or_inf(full_doc)
            scrub_payload(full_doc)
            cas_store.write_json(cas_blob_path, full_doc, if_generation_match=None)
            manifest["cas_uri"] = f"gs://{cas_store.bucket_name}/{cas_blob_path}"
            manifest["cas_sha256"] = full_sha

    def _encoded_max_len(obj: Mapping[str, Any]) -> int:
        l_compact = len(strict_json_dumps(obj).encode("utf-8"))
        l_sorted = len(json.dumps(obj, sort_keys=True, allow_nan=False).encode("utf-8"))
        return max(l_compact, l_sorted)

    encoded_len = _encoded_max_len(manifest)
    if encoded_len > MAX_REPO_API_MANIFEST_BYTES:
        orig_snapshot = {
            k: {
                "c": list(v["c"]),
                "f": list(v["f"]),
                "sig": dict(v.get("sig") or {}),
            }
            for k, v in modules.items()
        }
        for c_cap, f_cap, sig_cap in (
            (6, 6, 3),
            (5, 5, 3),
            (4, 4, 2),
            (3, 3, 2),
            (3, 3, 1),
            (2, 2, 1),
            (2, 1, 1),
            (3, 3, 0),
            (2, 2, 0),
            (2, 1, 0),
            (1, 1, 1),
            (1, 1, 0),
            (1, 0, 0),
        ):
            for mod_key, info in modules.items():
                base_info = orig_snapshot[mod_key]
                info["c"] = base_info["c"][:c_cap]
                info["f"] = base_info["f"][:f_cap]
                if include_signatures and sig_cap > 0:
                    trimmed_sig = {
                        fn: base_info["sig"][fn]
                        for fn in info["f"][:sig_cap]
                        if fn in base_info["sig"]
                    }
                    info["sig"] = trimmed_sig
                else:
                    info.pop("sig", None)
            encoded_len = _encoded_max_len(manifest)
            if encoded_len <= MAX_REPO_API_MANIFEST_BYTES:
                break
        if include_signatures and not any(bool(info.get("sig")) for info in modules.values()):
            # Attach as many concise 1-function signatures as fit in 8 KB, preserving >= 6 multi-symbol modules
            sig_mod_keys = sorted(
                (k for k in modules if orig_snapshot[k]["sig"]),
                key=lambda k: min(len(f"{fn}:{s}") for fn, s in orig_snapshot[k]["sig"].items()),
            )
            if sig_mod_keys:
                best_k = sig_mod_keys[0]
                best_fn, best_sig = min(orig_snapshot[best_k]["sig"].items(), key=lambda kv: len(kv[0]) + len(kv[1]))
                modules[best_k]["sig"] = {best_fn: best_sig}
                if _encoded_max_len(manifest) > MAX_REPO_API_MANIFEST_BYTES:
                    # Trim tail modules beyond the first 8 down to 1 class/func until <= 8 KB
                    for idx, mod_key in enumerate(sorted(modules.keys())):
                        if idx < 8:
                            continue
                        modules[mod_key]["c"] = modules[mod_key]["c"][:1]
                        modules[mod_key]["f"] = modules[mod_key]["f"][:1]
                        if _encoded_max_len(manifest) <= MAX_REPO_API_MANIFEST_BYTES:
                            break
                encoded_len = _encoded_max_len(manifest)
        if encoded_len > MAX_REPO_API_MANIFEST_BYTES and include_signatures:
            # Keep signatures on as many modules as fit in the 8 KB budget (at least 1 if possible)
            sig_mod_keys = [
                k for k in sorted(modules.keys()) if orig_snapshot[k]["sig"]
            ]
            for sym_cap in (2, 1):
                for keep_n in (min(4, len(sig_mod_keys)), 2, 1, 0):
                    keep_set = set(sig_mod_keys[:keep_n])
                    for mod_key, info in modules.items():
                        base_info = orig_snapshot[mod_key]
                        info["c"] = base_info["c"][:sym_cap]
                        info["f"] = base_info["f"][:sym_cap]
                        if mod_key in keep_set:
                            trimmed_sig = {
                                fn: base_info["sig"][fn]
                                for fn in info["f"][:1]
                                if fn in base_info["sig"]
                            }
                            if not trimmed_sig:
                                first_fn = next(iter(base_info["sig"].keys()))
                                trimmed_sig = {first_fn: base_info["sig"][first_fn]}
                            info["sig"] = trimmed_sig
                        else:
                            info.pop("sig", None)
                    encoded_len = _encoded_max_len(manifest)
                    if encoded_len <= MAX_REPO_API_MANIFEST_BYTES:
                        break
                if encoded_len <= MAX_REPO_API_MANIFEST_BYTES:
                    break
        if include_signatures and not any(bool(info.get("sig")) for info in modules.values()):
            sig_cands = sorted(
                (k for k in modules if orig_snapshot[k]["sig"]),
                key=lambda k: min(len(f"{fn}:{s}") for fn, s in orig_snapshot[k]["sig"].items()),
            )
            if sig_cands:
                bk = sig_cands[0]
                bfn, bsig = min(orig_snapshot[bk]["sig"].items(), key=lambda kv: len(kv[0]) + len(kv[1]))
                modules[bk]["sig"] = {bfn: bsig}

        def _added_cost(mk: str) -> int:
            base = orig_snapshot[mk]
            cur = modules[mk]
            opts: list[int] = []
            if len(cur["c"]) <= 1 and len(base["c"]) > 1:
                opts.append(len(base["c"][1]) + 4)
            if len(cur["f"]) <= 1 and len(base["f"]) > 1:
                opts.append(len(base["f"][1]) + 4)
            return min(opts) if opts else 9999

        multi_n = sum(1 for v in modules.values() if len(v["c"]) > 1 or len(v["f"]) > 1)
        if multi_n < 6:
            promo_cands = [
                mk
                for mk in sorted(modules.keys(), key=lambda k: (_added_cost(k), k))
                if len(modules[mk]["c"]) <= 1
                and len(modules[mk]["f"]) <= 1
                and (len(orig_snapshot[mk]["c"]) > 1 or len(orig_snapshot[mk]["f"]) > 1)
            ]
            for mk in promo_cands:
                if multi_n >= 6:
                    break
                base = orig_snapshot[mk]
                prev_c, prev_f = list(modules[mk]["c"]), list(modules[mk]["f"])
                c_opt = len(base["c"][1]) if len(prev_c) <= 1 and len(base["c"]) > 1 else 9999
                f_opt = len(base["f"][1]) if len(prev_f) <= 1 and len(base["f"]) > 1 else 9999
                if c_opt <= f_opt and c_opt < 9999:
                    modules[mk]["c"] = base["c"][:2]
                    multi_n += 1
                elif f_opt < 9999:
                    modules[mk]["f"] = base["f"][:2]
                    multi_n += 1

        protected = {
            k
            for k, v in modules.items()
            if bool(v.get("sig")) or len(v["c"]) > 1 or len(v["f"]) > 1
        }
        encoded_len = _encoded_max_len(manifest)
        if encoded_len > MAX_REPO_API_MANIFEST_BYTES:
            # Pass A: on non-protected modules with both 1 class and 1 func, drop the longer symbol
            pass_a = sorted(
                (k for k in modules if k not in protected and len(modules[k]["c"]) == 1 and len(modules[k]["f"]) == 1),
                key=lambda k: (-max(len(modules[k]["c"][0]), len(modules[k]["f"][0])), k),
            )
            for mk in pass_a:
                info = modules[mk]
                if len(info["f"][0]) >= len(info["c"][0]):
                    info["f"] = []
                else:
                    info["c"] = []
                encoded_len = _encoded_max_len(manifest)
                if encoded_len <= MAX_REPO_API_MANIFEST_BYTES:
                    break
        if encoded_len > MAX_REPO_API_MANIFEST_BYTES:
            # Pass B: emergency clear remaining symbols on non-protected modules longest-first
            pass_b = sorted(
                (k for k in modules if k not in protected and (modules[k]["c"] or modules[k]["f"])),
                key=lambda k: (-max((len(s) for s in list(modules[k]["c"]) + list(modules[k]["f"])), default=0), k),
            )
            for mk in pass_b:
                info = modules[mk]
                if info["c"]:
                    info["c"] = []
                elif info["f"]:
                    info["f"] = []
                encoded_len = _encoded_max_len(manifest)
                if encoded_len <= MAX_REPO_API_MANIFEST_BYTES:
                    break
        if encoded_len <= MAX_REPO_API_MANIFEST_BYTES:
            multi_n = sum(1 for v in modules.values() if len(v["c"]) > 1 or len(v["f"]) > 1)
            if multi_n < 8:
                cands = [
                    mk
                    for mk in sorted(modules.keys(), key=lambda k: (_added_cost(k), k))
                    if len(modules[mk]["c"]) <= 1
                    and len(modules[mk]["f"]) <= 1
                    and (len(orig_snapshot[mk]["c"]) > 1 or len(orig_snapshot[mk]["f"]) > 1)
                ]
                for mk in cands:
                    if multi_n >= 8:
                        break
                    base = orig_snapshot[mk]
                    prev_c, prev_f = list(modules[mk]["c"]), list(modules[mk]["f"])
                    c_opt = len(base["c"][1]) if len(prev_c) <= 1 and len(base["c"]) > 1 else 9999
                    f_opt = len(base["f"][1]) if len(prev_f) <= 1 and len(base["f"]) > 1 else 9999
                    if c_opt <= f_opt and c_opt < 9999:
                        modules[mk]["c"] = base["c"][:2]
                    elif f_opt < 9999:
                        modules[mk]["f"] = base["f"][:2]
                    else:
                        continue
                    if _encoded_max_len(manifest) <= MAX_REPO_API_MANIFEST_BYTES:
                        multi_n += 1
                    else:
                        modules[mk]["c"] = prev_c
                        modules[mk]["f"] = prev_f
                encoded_len = _encoded_max_len(manifest)
    if encoded_len > MAX_REPO_API_MANIFEST_BYTES:
        raise PayloadTooLargeError("repo_api_manifest", encoded_len, MAX_REPO_API_MANIFEST_BYTES)
    assert_no_nan_or_inf(manifest)
    scrub_payload(manifest)
    if cas_store is None:
        if len(_REPO_API_MANIFEST_CACHE) > 32:
            _REPO_API_MANIFEST_CACHE.clear()
        _REPO_API_MANIFEST_CACHE[cache_key] = _clone_api_manifest(manifest)
        if _manifest_disk_path is not None:
            try:
                _tmp_path = _manifest_disk_path.with_name(f".{_manifest_disk_path.name}.{os.getpid()}.tmp")
                _tmp_path.write_text(strict_json_dumps(manifest, sort_keys=True), encoding="utf-8")
                os.replace(_tmp_path, _manifest_disk_path)
            except OSError:
                pass
    return manifest


class ProgressHeartbeatWriter:
    """Lock-free out-of-band progress heartbeat writer never mutating ``work_orders/<wo_id>.json``."""

    def __init__(
        self,
        store: StateStore | None,
        *,
        wo_id: str,
        cycle_id: str,
        local_mirror_path: str | Path | None = None,
    ) -> None:
        self.store = store
        self.wo_id = str(wo_id)
        self.cycle_id = normalize_lease_cycle_id(cycle_id)
        self.blob_path = f"{HEARTBEATS_PREFIX}{self.wo_id}.json"
        self.local_mirror_path = Path(local_mirror_path) if local_mirror_path is not None else None
        self.write_count = 0

    def beat(
        self,
        *,
        phase: str,
        epoch: int,
        total_epochs: int,
        merkle_head_sha256: str,
        status: str = "RUNNING",
        detail: str = "",
        fencing_token: int | None = None,
    ) -> dict[str, Any]:
        """Write an out-of-band heartbeat record without generation-locking the parent work order."""
        self.write_count += 1
        payload: dict[str, Any] = {
            "schema": "goldrater.dreamland.progress_heartbeat.v1",
            "wo_id": self.wo_id,
            "cycle_id": self.cycle_id,
            "phase": str(phase),
            "epoch": int(epoch),
            "total_epochs": int(total_epochs),
            "merkle_head_sha256": str(merkle_head_sha256),
            "status": str(status),
            "detail": str(detail),
            "sequence": self.write_count,
            "updated_at_utc": _utc_now_iso(),
        }
        if fencing_token is not None:
            payload["fencing_token"] = int(fencing_token)
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        if self.store is not None:
            self.store.write_json(self.blob_path, payload, if_generation_match=None)
        if self.local_mirror_path is not None:
            self.local_mirror_path.parent.mkdir(parents=True, exist_ok=True)
            self.local_mirror_path.write_text(
                json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
                encoding="utf-8",
            )
        return payload


_SVD_SIDECAR_BYTES_CACHE: dict[tuple[Any, ...], tuple[dict[str, Any], bytes, str]] = {}


def persist_drp50_sidecars(
    *,
    merkle_head_sha256: str,
    full_snapshot: Mapping[str, Any],
    wake_capsule: Mapping[str, Any],
    svd_core_doc: Mapping[str, Any],
    live_overlay_doc: Mapping[str, Any] | None = None,
    mvcc_head_doc: Mapping[str, Any] | None = None,
    store: StateStore | None = None,
    sidecars_dir: str | Path | None = None,
) -> tuple[dict[str, str], dict[str, str]]:
    """Persist full cumulative snapshot, capsule, SVD core, and optional live overlay / MVCC head sidecars."""
    head_prefix = str(merkle_head_sha256)[:16]
    bucket = store.bucket_name if store is not None else DEFAULT_STATE_BUCKET

    blob_map: dict[str, tuple[str, str, Mapping[str, Any]]] = {
        "snapshot": (
            f"{SIDECAR_SNAPSHOTS_PREFIX}{head_prefix}.json",
            "latest_snapshot.json",
            full_snapshot,
        ),
        "latest_capsule": (
            f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_capsule.json",
            "latest_capsule.json",
            wake_capsule,
        ),
        "latest_svd_core": (
            f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_svd_core.json",
            "latest_svd_core.json",
            svd_core_doc,
        ),
    }
    if live_overlay_doc is not None:
        blob_map["live_overlay"] = (
            "dreamland/live_overlay/overlay_state.json",
            "live_overlay_state.json",
            live_overlay_doc,
        )
    if mvcc_head_doc is not None:
        blob_map["mvcc_head"] = (
            "dreamland/microkernel/mvcc_head.json",
            "mvcc_head.json",
            mvcc_head_doc,
        )

    uris: dict[str, str] = {}
    sha256s: dict[str, str] = {}
    mirror_root = Path(sidecars_dir) if sidecars_dir is not None else None
    if mirror_root is not None:
        mirror_root.mkdir(parents=True, exist_ok=True)

    for key, (blob_path, local_name, obj) in blob_map.items():
        svd_cache_key: tuple[Any, ...] | None = None
        cached_entry: tuple[dict[str, Any], bytes, str] | None = None
        if key == "latest_svd_core" and obj.get("schema") == "goldrater.dreamland.hippocampus_svd_core.v1":
            svd_cache_key = (
                obj.get("generated_at_utc"),
                obj.get("journal_merkle_head_sha256"),
                tuple(sorted((obj.get("posterior_sigma2_overrides") or {}).items())),
            )
            cached_entry = _SVD_SIDECAR_BYTES_CACHE.get(svd_cache_key)
        if cached_entry is not None:
            clean_obj, raw_bytes, digest_hex = cached_entry
        else:
            clean_obj = dict(obj)
            assert_no_nan_or_inf(clean_obj)
            scrub_payload(clean_obj)
            raw_bytes = strict_json_dumps(clean_obj, sort_keys=True).encode("utf-8")
            digest_hex = _sha256_bytes(raw_bytes)
            if svd_cache_key is not None:
                if len(_SVD_SIDECAR_BYTES_CACHE) > 16:
                    _SVD_SIDECAR_BYTES_CACHE.clear()
                _SVD_SIDECAR_BYTES_CACHE[svd_cache_key] = (clean_obj, raw_bytes, digest_hex)
        sha256s[key] = digest_hex
        uris[key] = f"gs://{bucket}/{blob_path}"
        if store is not None:
            write_pre = getattr(store, "write_preencoded_json", None)
            if callable(write_pre):
                write_pre(blob_path, raw_bytes, if_generation_match=None)
            else:
                store.write_json(blob_path, clean_obj, if_generation_match=None)
        if mirror_root is not None:
            if len(raw_bytes) >= 65_536:
                (mirror_root / local_name).write_text(raw_bytes.decode("utf-8") + "\n", encoding="utf-8")
            else:
                (mirror_root / local_name).write_text(
                    json.dumps(clean_obj, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8",
                )
    return uris, sha256s


def pack_drp50_delta_envelope(
    *,
    prev_head_sha256: str,
    merkle_head_sha256: str,
    merkle_verified: bool,
    total_entries: int,
    sidecar_uris: Mapping[str, str],
    sidecar_sha256s: Mapping[str, str],
    simd_pytest_telemetry: Mapping[str, Any],
    mcp_endpoint_telemetry: Mapping[str, Any],
    repo_api_manifest: Mapping[str, Any],
    live_autonomy_score: Mapping[str, Any],
    wake_capsule: Mapping[str, Any],
    delta_concepts: Sequence[Mapping[str, Any]],
    delta_operators: Sequence[Mapping[str, Any]],
    delta_theorems: Sequence[Mapping[str, Any]],
    delta_journal_entries: Sequence[Mapping[str, Any]],
    protocol: str = "DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
    lease_watcher_telemetry: Mapping[str, Any] | None = None,
    chain_telemetry: Mapping[str, Any] | None = None,
    paradigm_shift_telemetry: Mapping[str, Any] | None = None,
    bus_watch_fixes_telemetry: Mapping[str, Any] | None = None,
    active_mpc_telemetry: Mapping[str, Any] | None = None,
    regime_transfer_telemetry: Mapping[str, Any] | None = None,
    hierarchical_mpc_telemetry: Mapping[str, Any] | None = None,
    at_dream_mcp_telemetry: Mapping[str, Any] | None = None,
    sovereign_play_telemetry: Mapping[str, Any] | None = None,
    microkernel_telemetry: Mapping[str, Any] | None = None,
    causal_replay_telemetry: Mapping[str, Any] | None = None,
    universal_proof_telemetry: Mapping[str, Any] | None = None,
    blind_assay_telemetry: Mapping[str, Any] | None = None,
    standalone_v90_telemetry: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble a constant-size O(1) DRP/5.0 Delta Envelope guaranteed <= 24,576 bytes (idempotent)."""
    sv = wake_capsule.get("svd_core_telemetry") or {}
    capsule_header = {
        "capsule_sha256": str(wake_capsule.get("capsule_sha256", "")),
        "prev_capsule_sha256": str(wake_capsule.get("prev_capsule_sha256", "")),
        "compressed_effective_rank": int(sv.get("compressed_effective_rank", 0)),
        "raw_writes_count": int(sv.get("raw_writes_count", 0)),
        "core_drift_fro": float(sv.get("core_drift_fro", 0.0)),
        "core_subspace_leakage_l2": float(sv.get("core_subspace_leakage_l2", 0.0)),
    }
    compact_entries = [
        {
            "entry_id": str(e.get("entry_id", "")),
            "volume_id": str(e.get("volume_id", "")),
            "title": str(e.get("title", ""))[:96],
            "entry_sha12": str(e.get("entry_sha256") or e.get("entry_sha12") or e.get("sha256") or "")[:12],
        }
        for e in delta_journal_entries
    ]
    compact_theorems = [
        {
            "theorem_id": str(t.get("theorem_id", "")),
            "concept_level_expr": str(t.get("concept_level_expr", "")),
            "operator": str(t.get("operator", "")),
            "probes": int(t.get("falsifier_probes_checked", t.get("probes", 0))),
            "mutants": (
                str(t["mutants"])
                if ("mutants" in t and "mutants_total" not in t)
                else f"{t.get('mutants_killed', 0)}/{t.get('mutants_total', 0)}"
            ),
            "kill_ratio": float(t.get("mutant_kill_ratio", t.get("kill_ratio", 0.0))),
            "mdl_gain_bits": float(t.get("mdl_gain_bits", 0.0)),
            "sha12": str(t.get("sha256") or t.get("sha12") or "")[:12],
        }
        for t in delta_theorems
    ]
    compact_ops = [
        {
            "operator_id": str(op.get("operator_id", "")),
            "generation": int(op.get("generation", 0)),
            "concept_id": str(op.get("registered_concept_id") or op.get("concept_id") or ""),
            "theorem_id": str(op.get("theorem_id", "")),
            "parents": list(op.get("parent_operator_ids") or op.get("parents") or []),
            "mdl_gain_bits": float(op.get("mdl_gain_bits", 0.0)),
        }
        for op in delta_operators
    ]
    compact_concepts = [
        {
            "concept_id": str(c.get("concept_id", "")),
            "arg_names": list(c.get("arg_names") or []),
            "body_expr": str(c.get("body_expr", ""))[:180],
        }
        for c in delta_concepts
    ]

    packet: dict[str, Any] = {
        "protocol": protocol,
        "merkle_transition": {
            "prev_head_sha256": str(prev_head_sha256),
            "merkle_head_sha256": str(merkle_head_sha256),
            "merkle_verified": bool(merkle_verified),
            "total_entries": int(total_entries),
        },
        "bus_compression_telemetry": {
            "v40_reference_bytes": V40_REFERENCE_UPLINK_BYTES,
            "drp5_inline_bytes": 0,
            "reduction_pct": 0.0,
            "sidecar_uris": dict(sidecar_uris),
            "sidecar_sha256s": dict(sidecar_sha256s),
        },
        "simd_pytest_telemetry": dict(simd_pytest_telemetry),
        "mcp_endpoint_telemetry": dict(mcp_endpoint_telemetry),
        "repo_api_manifest": dict(repo_api_manifest),
        "live_autonomy_score": dict(live_autonomy_score),
        "capsule_header": capsule_header,
        "delta_concepts": compact_concepts,
        "delta_operators": compact_ops,
        "delta_theorems": compact_theorems,
        "delta_journal_entries": compact_entries,
    }
    if lease_watcher_telemetry is not None:
        packet["lease_watcher_telemetry"] = dict(lease_watcher_telemetry)
    if chain_telemetry is not None:
        packet["chain_telemetry"] = dict(chain_telemetry)
    if paradigm_shift_telemetry is not None:
        packet["paradigm_shift_telemetry"] = dict(paradigm_shift_telemetry)
    if bus_watch_fixes_telemetry is not None:
        packet["bus_watch_fixes_telemetry"] = dict(bus_watch_fixes_telemetry)
    if active_mpc_telemetry is not None:
        packet["active_mpc_telemetry"] = dict(active_mpc_telemetry)
    if regime_transfer_telemetry is not None:
        packet["regime_transfer_telemetry"] = dict(regime_transfer_telemetry)
    if hierarchical_mpc_telemetry is not None:
        packet["hierarchical_mpc_telemetry"] = dict(hierarchical_mpc_telemetry)
    if at_dream_mcp_telemetry is not None:
        packet["at_dream_mcp_telemetry"] = dict(at_dream_mcp_telemetry)
    if sovereign_play_telemetry is not None:
        packet["sovereign_play_telemetry"] = dict(sovereign_play_telemetry)
    if microkernel_telemetry is not None:
        packet["microkernel_telemetry"] = dict(microkernel_telemetry)
    if causal_replay_telemetry is not None:
        packet["causal_replay_telemetry"] = dict(causal_replay_telemetry)
    if universal_proof_telemetry is not None:
        packet["universal_proof_telemetry"] = dict(universal_proof_telemetry)
    if blind_assay_telemetry is not None:
        packet["blind_assay_telemetry"] = dict(blind_assay_telemetry)
    if standalone_v90_telemetry is not None:
        packet["standalone_v90_telemetry"] = dict(standalone_v90_telemetry)
    # Fixed-point iteration to stamp exact serialized byte count and reduction_pct.
    for _ in range(4):
        size_b = len(strict_json_dumps(packet).encode("utf-8"))
        red = round(100.0 * (1.0 - float(size_b) / float(V40_REFERENCE_UPLINK_BYTES)), 2)
        bct = packet["bus_compression_telemetry"]
        if bct["drp5_inline_bytes"] == size_b and bct["reduction_pct"] == red:
            break
        bct["drp5_inline_bytes"] = size_b
        bct["reduction_pct"] = red

    return validate_awakening_packet(packet)




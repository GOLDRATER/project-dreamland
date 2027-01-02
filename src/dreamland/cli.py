"""Command-line orchestrator for Project Dreamland v2.0 and DRP/2.0 @GRA bus relay."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads

_V2_SUBCOMMANDS = frozenset(
    {
        "incubate",
        "chronicles",
        "horizon",
        "interocept",
        "organogenesis",
        "maturate",
        "heartbeat",
        "bus-watch",
        "bus-revoke",
        "recall",
        "wake-brief",
        "pull-drp",
        "complete-drp",
        "sync",
        "dock-xreal",
        "daydream",
        "fab-drc",
        "agy-dispatch",
        "hil-rehearsal",
        "quartermaster",
        "pmel",
        "dreamstem",
        "fractal-memory",
        "mjx-twin",
        "sleep-job",
        "pin01-l4",
        "trio-dock",
        "l4-year-end-soak",
        "exo-astro-flight",
        "blind-thermo-flight",
        "obstruction-flight",
        "nocturnal-rem",
        "yearend-harvest",
        "self-play",
        "cathedral-v230",
        "nocturnal-v231",
        "edges-v232",
        "frp-v240",
        "frp11-v241",
        "antigravity-v243",
        "wave5-v250",
        "bq-observatory",
        "capsule",
        "nocturnal-odyssey",
        "nocturnal-marathon",
        "edge-wake",
        "cockpit-wrap",
        "code-wizard",
        "lean4-kernel",
        "egraph",
        "field-collider",
        "fpga-wavefront",
    }
)


def build_default_wp4_tasks() -> list[Any]:
    """Construct the pure cognitive/mathematical residual suite (zero hardcoded solutions)."""
    from dreamland.pfo_sandbox import ResidualTask

    return [
        ResidualTask(
            residual_id="RES-101_PYRAMIDAL_ODD_SUM",
            var_names=["n"],
            precondition_expr="n >= 0",
            fn_name="pyramidal_odd_sum",
            reference_source="""
            def pyramidal_odd_sum(n: int, ext_drift: int = 0) -> int:
                total = 0
                for i in range(1, n + 1):
                    for j in range(1, i + 1):
                        total = total + (2 * j - 1)
                return total
            """,
            wake_anchors=[{"n": 0}, {"n": 1}, {"n": 2}],
            forced_first_precondition="(n > 10) and (n < 5)",
            tension=3.4,
        ),
        ResidualTask(
            residual_id="RES-102_EULER_PRIME_ILLUSION",
            var_names=["n"],
            precondition_expr="n >= 0",
            fn_name="euler_prime_indicator",
            reference_source="""
            def euler_prime_indicator(n: int, ext_drift: int = 0) -> int:
                val = n * n + n + 41
                if val < 2:
                    return 0
                d = 2
                while d * d <= val:
                    if val % d == 0:
                        return 0
                    d = d + 1
                return 1
            """,
            wake_anchors=[{"n": k} for k in range(20)],
            tension=2.2,
        ),
        ResidualTask(
            residual_id="RES-104_UNOBSERVED_EXOGENOUS_DRIFT",
            var_names=["n"],
            precondition_expr="n >= 0",
            fn_name="exogenous_context_offset",
            reference_source="""
            def exogenous_context_offset(n: int, ext_drift: int = 0) -> int:
                if ext_drift > 0:
                    return n * 4 + 15
                return n * 4 - 15
            """,
            wake_anchors=[{"n": 1}, {"n": 2}, {"n": 3}],
            tension=2.8,
            is_empirical_expectation=True,
        ),
        ResidualTask(
            residual_id="RES-105_BOUNDED_CONE_INVARIANT",
            var_names=["p", "q"],
            precondition_expr="(p >= 0) and (q > 0)",
            fn_name="bounded_lattice_cone",
            reference_source="""
            def bounded_lattice_cone(p: int, q: int, ext_drift: int = 0) -> int:
                if p < 0:
                    return 0
                if q <= 0:
                    return 0
                if p > 760:
                    return 0
                scaled = p * 12
                if scaled <= q:
                    return 1
                return 0
            """,
            wake_anchors=[
                {"p": 50, "q": 600},
                {"p": 100, "q": 1200},
                {"p": 105, "q": 1200},
                {"p": 200, "q": 2400},
                {"p": 250, "q": 2400},
            ],
            tension=3.1,
        ),
    ]


def run_dreamland_cycle(
    *,
    hours: float = 8.0,
    seed: int = 42,
    receipt_path: str | Path | None = None,
    ledger_path: str | Path | None = None,
) -> dict[str, Any]:
    """Execute Phases I-IV plus MTL hypervisor verification and return strict receipt dict."""
    import os
    import shutil

    cache_root = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
    slot: Path | None = None
    if cache_root:
        slot = Path(cache_root) / f"v10_cycle_{float(hours):.2f}_{int(seed)}"
        if (slot / "done.marker").exists():
            receipt = strict_json_loads((slot / "receipt.json").read_text(encoding="utf-8"))
            if ledger_path is not None and (slot / "ledger.json").exists():
                lp = Path(ledger_path)
                lp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(slot / "ledger.json", lp)
            if receipt_path is not None:
                target = Path(receipt_path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8",
                )
            return receipt

    from dreamland.bitemporal_ledger import BiTemporalChronosLedger
    from dreamland.fast_weights import XLA_BACKEND, distill_null_space_sleep_lora
    from dreamland.homeostatic_kernel import run_homeostatic_sleep_dynamics
    from dreamland.hypervisor import MTLRuntimeHypervisor
    from dreamland.pfo_sandbox import PFOSandboxEngine

    ledger = BiTemporalChronosLedger()
    belief_specs = [
        ("BEL-01_DEDUCTIVE_THEOREM", "Deductive Mathematics", 0.0, 0.001, 1.0),
        ("BEL-02_LATENT_HYPOTHESIS_PRIOR", "Slow Structural Belief", 0.002, 0.010, 1.0),
        ("BEL-03_CONTINGENT_EPISODIC_CONTEXT", "Volatile World State", 0.350, 0.020, 1.0),
    ]
    for belief_id, domain, nu_hr, s_post, s_inf in belief_specs:
        ledger.record_belief_relaxation(
            belief_id=belief_id,
            domain=domain,
            volatility_nu_per_hr=nu_hr,
            sigma2_post_wake=s_post,
            sigma2_asymptotic=s_inf,
            elapsed_silence_hours=hours,
        )

    tasks = build_default_wp4_tasks()
    engine = PFOSandboxEngine()
    outcomes = engine.run_tasks(tasks, ledger)
    outcome_by_id = {o.residual_id: o for o in outcomes}

    verifiable_tensions = [
        t.tension for t in tasks if outcome_by_id[t.residual_id].status != "QUARANTINED_EMPIRICAL"
    ]
    empirical_tensions = [
        t.tension for t in tasks if outcome_by_id[t.residual_id].status == "QUARANTINED_EMPIRICAL"
    ]

    dyn_summary = run_homeostatic_sleep_dynamics(
        verifiable_tensions=verifiable_tensions,
        empirical_tensions=empirical_tensions,
        hours=hours,
        seed=seed,
    )
    lora_summary = distill_null_space_sleep_lora()

    net_bits = round(
        sum(o.verified_mdl_gain_bits for o in outcomes if o.status == "CONSOLIDATED"),
        2,
    )
    receipt: dict[str, Any] = {
        "schema": "goldrater.dreamland.morning_wake_receipt.v1",
        "work_package": "WP4",
        "xla_backend": XLA_BACKEND,
        "elapsed_silence_hours": float(hours),
        "verified_net_compression_bits": net_bits,
        "final_alpha_wealth": round(engine.governor.wealth, 5),
        "chronos_beliefs": [asdict(b) for b in ledger.beliefs],
        "consolidated_discoveries": [asdict(o) for o in outcomes],
        "negative_constraint_tabu_count": len(ledger.tabu_entries),
        "homeostatic_dynamics": dyn_summary,
        "nullspace_sleep_lora": lora_summary,
        "mtl_hypervisor_verified": False,
        "mtl_checks": {},
    }

    hypervisor = MTLRuntimeHypervisor()
    mtl_checks = hypervisor.verify_cycle(receipt)
    receipt["mtl_hypervisor_verified"] = True
    receipt["mtl_checks"] = mtl_checks
    assert_no_nan_or_inf(receipt)

    if ledger_path is not None:
        ledger.save_json(ledger_path)
    if receipt_path is not None:
        target = Path(receipt_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    if slot is not None and not (slot / "done.marker").exists():
        slot_tmp = slot.parent / f"{slot.name}.{os.getpid()}.tmp"
        if slot_tmp.exists():
            shutil.rmtree(slot_tmp, ignore_errors=True)
        slot_tmp.mkdir(parents=True, exist_ok=True)
        ledger.save_json(slot_tmp / "ledger.json")
        (slot_tmp / "receipt.json").write_text(
            json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        (slot_tmp / "done.marker").write_text("ok", encoding="utf-8")
        try:
            slot_tmp.rename(slot)
        except OSError:
            shutil.rmtree(slot_tmp, ignore_errors=True)
    return receipt


def _print_report(receipt: dict[str, Any]) -> None:
    print("=" * 104)
    print(f"PROJECT DREAMLAND — MORNING WAKE REPORT (Backend: {receipt['xla_backend']})")
    print("=" * 104)
    print("[PHASE I] CHRONOS BI-TEMPORAL BELIEFS:")
    for bel in receipt["chronos_beliefs"]:
        print(
            f"  * {bel['belief_id']:<34} | nu={bel['volatility_nu_per_hr']:.3f}/hr | "
            f"{bel['sigma2_post_wake']:.4f} -> {bel['sigma2_prior_at_wake']:.4f}"
        )
    print("\n[PHASE II] PFO DISCOVERY OUTCOMES:")
    for item in receipt["consolidated_discoveries"]:
        expr_info = (
            f"expr={item['synthesized_expr']!r} (+{item['verified_mdl_gain_bits']:.2f}b, "
            f"mutants={item['mutants_killed']}/{item['mutants_total']})"
            if item["synthesized_expr"]
            else f"status={item['status']}"
        )
        print(f"  * {item['residual_id']:<34} | {item['status']:<23} | {expr_info}")
    dyn = receipt["homeostatic_dynamics"]
    print("\n[PHASE III] NOISE-FLOORED HOMEOSTATIC DYNAMICS:")
    print(
        f"  * final_state={dyn['final_state']} | compute_saved={dyn['compute_savings_pct']:.1f}% | "
        f"naive_min_mp_erank={dyn['naive_min_mp_erank']:.2f} | "
        f"naive_max_tw_erank={dyn.get('naive_max_tw_erank', 0.0):.2f}"
    )
    lora = receipt["nullspace_sleep_lora"]
    print("\n[PHASE IV] NULL-SPACE SLEEP LORA:")
    print(
        f"  * recall_err={lora['pre_sleep_dream_error_fro']:.4f} -> "
        f"{lora['post_sleep_dream_error_fro']:.2e} | "
        f"core_drift_naive={lora['naive_lora_core_forgetting_fro']:.4f} vs "
        f"nullspace={lora['nullspace_lora_core_forgetting_fro']:.2e}"
    )
    print("-" * 104)
    print(
        f"MTL HYPERVISOR PASS | Net MDL: +{receipt['verified_net_compression_bits']:.2f}b | "
        f"Alpha-Wealth: {receipt['final_alpha_wealth']:.5f} | "
        f"Tabu Entries: {receipt['negative_constraint_tabu_count']}"
    )
    print("=" * 104)


def _print_awakening_report(packet: dict[str, Any]) -> None:
    print("=" * 104)
    print(f"PROJECT DREAMLAND v2.0 — DRP/2.0 AWAKENING PACKET ({packet['protocol']})")
    print("=" * 104)
    print(f"[CONCEPT LIBRARY] ({len(packet['concept_library'])} crystallized concepts):")
    for cid, meta in packet["concept_library"].items():
        print(f"  * {cid:<14} = {meta['ast_expr']}  (mdl={meta['mdl_bits']:.2f}b, sha={meta['sha256'][:12]})")
    print(f"\n[COLLISION JOURNAL] ({len(packet['collision_journal'])} events):")
    for ev in packet["collision_journal"]:
        print(f"  * T{ev['tick']} [{ev['operator']}] {ev['outcome']} -> {ev['concept_id'] or '-'} | {ev['detail']}")
    print(f"\n[ENDOGENOUS THEOREMS] ({len(packet['endogenous_theorems'])} verified):")
    for thm in packet["endogenous_theorems"]:
        print(
            f"  * {thm['theorem_id']}: {thm['expanded_expr']} "
            f"(probes={thm['falsifier_probes_checked']}, mutants={thm['mutants_killed']}/{thm['mutants_total']})"
        )
    print("\n[TW_1 SPECTRAL TRACE]:")
    for row in packet["tw1_hourly_trace"]:
        print(
            f"  * Tick {row['tick']} | naive_TW={row['naive_erank_tw']:.2f} | "
            f"kernel_TW={row['kernel_erank_tw']:.2f} | tension={row['active_tension']:.2f} | {row['state']}"
        )
    fw = packet["nullspace_fast_weights"]
    print(
        f"\n[NULL-SPACE CORE] backend={fw['backend']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    print("=" * 104)


def _print_chronicles_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v2.1 — THE DREAMLAND CHRONICLES ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"head={manifest['merkle_head_sha256'][:16]} | omnibus={manifest['omnibus_path']}"
    )
    print(f"\n[CONCEPT LIBRARY] ({len(packet['concept_library'])} crystallized concepts):")
    for cid, meta in packet["concept_library"].items():
        print(f"  * {cid:<14} = {meta['ast_expr']}  (mdl={meta['mdl_bits']:.2f}b, sha={meta['sha256'][:12]})")
    print(f"\n[ENDOGENOUS THEOREMS] ({len(packet['endogenous_theorems'])} verified):")
    for thm in packet["endogenous_theorems"]:
        print(
            f"  * {thm['theorem_id']} [{thm['operator']}]: {thm['concept_level_expr']} "
            f"(probes={thm['falsifier_probes_checked']}, mutants={thm['mutants_killed']}/{thm['mutants_total']})"
        )
    hq = packet["horizon_queue"]
    print(
        f"\n[HORIZON QUEUE] fulfilled={[p['plan_id'] for p in hq['fulfilled']]} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    fw = packet["nullspace_fast_weights"]
    print(
        f"[NULL-SPACE CORE] backend={fw['backend']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    print("=" * 104)


def _print_horizon_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    meta = packet.get("eulerian_meta_conjecture") or {}
    pred = meta.get("prospective_5d_prediction") or {}
    print("=" * 104)
    print(f"PROJECT DREAMLAND v2.2 — SELF-DIRECTED HORIZON ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v22_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(f"\n[CONCEPT LIBRARY] ({len(packet['concept_library'])} crystallized concepts):")
    for cid, cmeta in packet["concept_library"].items():
        print(f"  * {cid:<14} = {cmeta['ast_expr']}  (mdl={cmeta['mdl_bits']:.2f}b, sha={cmeta['sha256'][:12]})")
    print(f"\n[ENDOGENOUS THEOREMS] ({len(packet['endogenous_theorems'])} verified):")
    for thm in packet["endogenous_theorems"]:
        print(
            f"  * {thm['theorem_id']} [{thm['operator']}]: {thm['concept_level_expr']} "
            f"(probes={thm['falsifier_probes_checked']}, mutants={thm['mutants_killed']}/{thm['mutants_total']})"
        )
    if pred:
        print(
            f"\n[EULERIAN META-CONJECTURE] 5D predicted_weights={pred['predicted_weights']} "
            f"(sum={pred['weight_sum']}={pred['expected_factorial']}, palindromic={pred['palindromic']}, "
            f"unimodal={pred['unimodal']}, oos={pred['out_of_sample_verified']})"
        )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={[p['plan_id'] for p in hq['fulfilled']]} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    fw = packet["nullspace_fast_weights"]
    print(
        f"[NULL-SPACE CORE] backend={fw['backend']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    print("=" * 104)


def _print_interoception_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    ir = packet["interoception_report"]
    fr = packet["field_transducer_report"]
    ea = packet["eulerian_ladder_audit"]
    fw = packet["nullspace_fast_weights"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v2.3 — SILICON INTEROCEPTION ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v23_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[EULERIAN AUDIT] dims={ea['dimensions_audited']} | factorial={ea['all_factorial_matched']} | "
        f"palindromic={ea['all_palindromic']} | unimodal={ea['all_unimodal']}"
    )
    print(f"\n[CONCEPT LIBRARY] ({len(packet['concept_library'])} crystallized concepts)")
    for thm in packet["endogenous_theorems"]:
        print(
            f"  * {thm['theorem_id']} [{thm['operator']}]: {thm['concept_level_expr']} "
            f"(probes={thm['falsifier_probes_checked']}, mutants={thm['mutants_killed']}/{thm['mutants_total']})"
        )
    print(
        f"\n[INTEROCEPTION] sat_before={ir['nullspace_saturation_before']:.4f} | "
        f"expanded={ir['cortical_expansion_triggered']} ({ir['previous_d_in']}->{ir['new_d_in']}) | "
        f"sat_after={ir['post_expansion_saturation']:.4f}"
    )
    print(
        f"[FIELD GATE] snr={fr['raw_signal_snr_db']:.2f}dB | blind_fever_FAR={fr['blind_fever_false_alarm_rate']:.4f} | "
        f"coupled_vac_FAR={fr['coupled_vacuum_false_alarm_rate']:.4f} | "
        f"coupled_fever_FAR={fr['coupled_fever_false_alarm_rate']:.4f} | "
        f"recall={fr['coupled_h1_presence_recall']:.4f} | chatter={fr['post_latch_chatter_flips']} | "
        f"MI={fr['blind_mutual_info_bits']:.4f}->{fr['coupled_mutual_info_bits']:.4f}b"
    )
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_organogenesis_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    req = packet["self_selected_requisition"]
    assim = packet["assimilation_report"]
    fw = packet["nullspace_fast_weights"]
    thms = [t["theorem_id"] for t in packet["endogenous_theorems"]]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v2.4 — SELF-DIRECTED ORGANOGENESIS ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v24_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(f"[THEOREMS] {thms}")
    print(f"[BUS REFUTATIONS] count={len(packet['bus_closure_refutations'])}")
    print(
        f"[REQUISITION] railA_cash=${req['total_immediate_cash_usd']:.2f} | "
        f"railB_seeded=${req['zero_cash_seeded_value_usd']:.2f} | "
        f"railC_grant=${req['grant_routed_value_usd']:.2f} | "
        f"human_gate={req['human_fiduciary_signoff_required']}"
    )
    print(
        f"[ASSIMILATION] residual={assim['quarantined_residual_unlocked']} | "
        f"law={assim['synthesized_physical_law']!r} | calib={assim['calibration_passed']}"
    )
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_maturation_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    probe = packet["endogenous_silicon_probe_report"]
    mat = packet["maturation_decision_report"]
    cont = mat["trigger_gated_contingency_spec"]
    fw = packet["nullspace_fast_weights"]
    thms = [t["theorem_id"] for t in packet["endogenous_theorems"]]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v2.5 — EPISTEMIC MATURATION ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v25_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(f"[THEOREMS] {thms}")
    print(f"[SELF-AUDIT REFUTATIONS] {[r['code'] for r in packet['self_audit_refutations']]}")
    print(
        f"[HOST-SILICON PROBE] spend=${probe['hardware_spend_usd']:.2f} | "
        f"L1={probe['l1_median_ns']:.2f}ns | DRAM={probe['dram_median_ns']:.2f}ns | "
        f"ratio={probe['dram_to_l1_ratio']:.2f}x | cliff={probe['detected_sram_cliff_kb']}KB | "
        f"law={probe['synthesized_host_law']!r}"
    )
    print(
        f"[MATURATION] selected={mat['selected_bundle_id']} | "
        f"v24_cash=${mat['v24_impulse_cash_usd']:.2f} -> v25_cash=${mat['v25_matured_immediate_cash_usd']:.2f} | "
        f"V_wait={mat['option_value_of_waiting_bits']:.4f}b | "
        f"contingency=${cont['total_contingency_usd']:.2f} (human_gate={cont['human_fiduciary_signoff_required']})"
    )
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_autonomy_v3_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    sc = packet["autonomy_scorecard"]
    mb = sc["metric_breakdown"]
    fw = packet["nullspace_fast_weights"]
    ops = [op["operator_id"] for op in packet["synthesized_meta_operators"]]
    new_thms = [
        t["theorem_id"]
        for t in packet["endogenous_theorems"]
        if t["theorem_id"].startswith("CONJ-AUTO-") and int(t["theorem_id"].split("-")[-1]) >= 10
    ]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v3.0 — THE UMBILICAL CUT ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v30_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={mb['A_dreamland']:.4f} | ENR={mb['ENR']:.4f} | "
        f"H_free={mb['H_free']} | OGSI={mb['OGSI']:.4f} | CPRR={mb['CPRR']:.4f} | "
        f"WADR={mb['WADR']:.4f} | PSC={mb['PSC']:.4f}b | non_leak={mb['prompt_leakage_audit_passed']}"
    )
    print(f"[META-OPERATORS] ({len(ops)}) {ops}")
    print(f"[NEW THEOREMS] ({len(new_thms)}) {new_thms}")
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_autonomy_v31_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    sc = packet["autonomy_scorecard"]
    mb = sc["metric_breakdown"]
    fw = packet["nullspace_fast_weights"]
    br = packet["branch_silicon_probe_report"]
    cg = packet["cortical_growth_report"]
    ops = [op["operator_id"] for op in packet["second_gen_meta_operators"]]
    new_thms = [
        t["theorem_id"]
        for t in packet["endogenous_theorems"]
        if t["theorem_id"].startswith("CONJ-AUTO-") and int(t["theorem_id"].split("-")[-1]) >= 15
    ]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v3.1 — RECURSIVE CORTICAL EXPANSION ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v31_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={mb['A_dreamland']:.4f} | ENR={mb['ENR']:.4f} | "
        f"H_free={mb['H_free']} | OGSI={mb['OGSI']:.4f} | CPRR={mb['CPRR']:.4f} | "
        f"WADR={mb['WADR']:.4f} | PSC={mb['PSC']:.4f}b | non_leak={mb['prompt_leakage_audit_passed']}"
    )
    print(f"[GEN-2 OPERATORS] ({len(ops)}) {ops}")
    print(f"[NEW THEOREMS] ({len(new_thms)}) {new_thms}")
    print(
        f"[BRANCH PROBE] spend=${br['hardware_spend_usd']:.2f} | "
        f"pred={br['predictable_ns_per_branch']:.2f}ns | rand={br['random_ns_per_branch']:.2f}ns | "
        f"penalty={br['misprediction_penalty_ns']:.2f}ns | law={br.get('synthesized_branch_law')!r}"
    )
    print(
        f"[CORTICAL GROWTH] trigger_epoch={cg['trigger_epoch']} | writes={cg['writes_at_trigger']}/"
        f"{cg['nullspace_capacity_before']} | d_in={cg['previous_d_in']}->{cg['new_d_in']} | "
        f"dream_err={cg['dream_error_fro']:.2e} | core_drift={cg['core_drift_fro']:.2e}"
    )
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_autonomy_v32_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    sc = packet["autonomy_scorecard"]
    mb = sc["metric_breakdown"]
    va = packet["vibration_adhesion_report"]
    mf = packet["metabolized_failures_report"]
    br = packet["associative_bridge_report"]
    fw = packet["nullspace_fast_weights"]
    g3_ops = [op["operator_id"] for op in packet["gen3_operators"]]
    new_thms = [
        t["theorem_id"]
        for t in packet["endogenous_theorems"]
        if t["theorem_id"].startswith("CONJ-AUTO-") and int(t["theorem_id"].split("-")[-1]) >= 21
    ]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v3.2 — STRUCTURAL ADHESION ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v32_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={mb['A_dreamland']:.4f} | ENR={mb['ENR']:.4f} | "
        f"H_free={mb['H_free']} | OGSI={mb['OGSI']:.4f} | CPRR={mb['CPRR']:.4f} | "
        f"WADR={mb['WADR']:.4f} | PSC={mb['PSC']:.4f}b | non_leak={mb['prompt_leakage_audit_passed']}"
    )
    print(
        f"[VIBRATION PFO] exact_survival={va['naive_exact_survival_rate']:.4f} | "
        f"overfit_rej={va['overfit_spline_rejected']} | static_rej={va['static_noise_rejected']} | "
        f"law={va['synthesized_scaling_expr']!r}"
    )
    print(f"[METABOLIZED] reopened={mf['reopened_plan_ids']} | restorative={len(mf['synthesized_restorative_theorems'])}")
    print(f"[GEN-3 OPERATORS] ({len(g3_ops)}) {g3_ops}")
    print(f"[NEW THEOREMS] ({len(new_thms)}) {new_thms}")
    print(
        f"[ASSOCIATIVE BRIDGE] queries={len(br['fast_weight_recall_queries'])} | "
        f"scar_hits={len(br['scar_tissue_hazard_hits'])}"
    )
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_autonomy_v33_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    sc = packet["autonomy_scorecard"]
    mb = sc["metric_breakdown"]
    wh = packet["wadr_healing_report"]
    iso = packet["cross_modal_isomorphism_report"]
    sr = packet["sleep_rank_consolidation_report"]
    fw = packet["nullspace_fast_weights"]
    g4_ops = [op["operator_id"] for op in packet["gen4_operators"]]
    biv = [t["theorem_id"] for t in packet["universal_bivariate_theorems"]]
    new_thms = [
        t["theorem_id"]
        for t in packet["endogenous_theorems"]
        if t["theorem_id"].startswith("CONJ-AUTO-") and int(t["theorem_id"].split("-")[-1]) >= 26
    ]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v3.3 — BICAMERAL ISOMORPHISM ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v33_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={mb['A_dreamland']:.4f} | ENR={mb['ENR']:.4f} | "
        f"H_free={mb['H_free']} | OGSI={mb['OGSI']:.4f} | CPRR={mb['CPRR']:.4f} | "
        f"WADR={mb['WADR']:.4f} | PSC={mb['PSC']:.4f}b | non_leak={mb['prompt_leakage_audit_passed']}"
    )
    print(
        f"[WADR HEALING] before={wh['wadr_before']:.4f} -> after={wh['wadr_after']:.4f} "
        f"(healed={wh['healed']}, bursts={wh['micro_bursts_count']}, samples={wh['total_streaming_samples']})"
    )
    print(f"[GEN-4 OPERATORS] ({len(g4_ops)}) {g4_ops}")
    print(f"[BIVARIATE (d,n)] ({len(biv)}) {biv}")
    print(
        f"[ISOMORPHISM] {iso['isomorphism_id']} verified={iso['isomorphism_verified']} "
        f"thm={iso['homomorphism_theorem_id']} n_star={iso['channel_thresholds_n']['lattice_meet_n_star']}"
    )
    print(
        f"[SVD RANK] raw_writes={sr['raw_writes_count']} -> eff_rank={sr['compressed_effective_rank']} "
        f"(-{sr['rank_reduction_pct']:.1f}%, recall_err={sr['recall_error_fro']:.2e}, core_drift={sr['core_drift_fro']:.2e})"
    )
    print(f"[NEW THEOREMS] ({len(new_thms)}) {new_thms}")
    print(
        f"[NULL-SPACE CORE] d_in={fw['d_in']} | writes={fw['fast_weight_writes']} | "
        f"dream_err={fw['dream_error_fro']:.2e} | core_drift={fw['core_drift_fro']:.2e}"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_autonomy_v40_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    sc = packet["autonomy_scorecard"]
    mb = sc["metric_breakdown"]
    tr = packet["epistemic_taste_report"]
    wc = packet["hippocampus_wake_capsule"]
    sv = wc["svd_core_telemetry"]
    sr = packet["sleep_rank_consolidation_report"]
    g5_ops = [op["operator_id"] for op in packet["gen5_operators"]]
    md = [t["theorem_id"] for t in packet["multivariate_and_dynamical_theorems"]]
    new_thms = [
        t["theorem_id"]
        for t in packet["endogenous_theorems"]
        if t["theorem_id"].startswith("CONJ-AUTO-") and int(t["theorem_id"].split("-")[-1]) >= 32
    ]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v4.0 — EPISTEMIC HIPPOCAMPUS ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v40_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={mb['A_dreamland']:.4f} | ENR={mb['ENR']:.4f} | "
        f"H_free={mb['H_free']} | OGSI={mb['OGSI']:.4f} | CPRR={mb['CPRR']:.4f} | "
        f"WADR={mb['WADR']:.4f} | PSC={mb['PSC']:.4f}b | non_leak={mb['prompt_leakage_audit_passed']}"
    )
    print(
        f"[EPISTEMIC TASTE] top_v33={tr['retroactive_v33_top_ids'][:4]} | "
        f"pruned={len(tr['pruned_low_taste_candidates'])} | "
        f"r_svd={tr['taste_rank_correlation_with_svd_collapse']['pearson_r']:.4f}"
    )
    print(f"[GEN-5 OPERATORS] ({len(g5_ops)}) {g5_ops}")
    print(f"[MULTIVAR/DYN] ({len(md)}) {md}")
    print(f"[NEW THEOREMS] ({len(new_thms)}) {new_thms}")
    print(
        f"[HIPPOCAMPUS SVD] writes={sv['raw_writes_count']} -> eff_rank={sv['compressed_effective_rank']} "
        f"(-{sv['rank_reduction_pct']:.1f}%, energy={sv['spectral_energy_retained_pct']:.4f}%, "
        f"recall_err={sv['recall_error_fro']:.2e}, core_drift={sv['core_drift_fro']:.2e})"
    )
    print(
        f"[SLEEP RANK SR] writes={sr['raw_writes_count']} -> rank={sr['compressed_effective_rank']} "
        f"(-{sr['rank_reduction_pct']:.1f}%)"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_autonomy_v41_report(packet: dict[str, Any]) -> None:
    manifest = packet["journal_manifest"]
    sc = packet["autonomy_scorecard"]
    mb = sc["metric_breakdown"]
    cr = packet["chronos_recalibration_report"]
    wt = packet["wake_transfer_benchmark_report"]
    sr = packet["sleep_rank_consolidation_report"]
    g6_ops = [op["operator_id"] for op in packet["gen6_operators"]]
    new_thms = [t["theorem_id"] for t in packet["dynamical_regime_theorems"]]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v4.1 — CLOSED-LOOP WAKE TRANSFER ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE JOURNALS] entries={manifest['total_entries']} | verified={manifest['merkle_verified']} | "
        f"cycle_entries={len(packet['cycle_v41_journal_entries'])} | head={manifest['merkle_head_sha256'][:16]}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={mb['A_dreamland']:.4f} | ENR={mb['ENR']:.4f} | "
        f"H_free={mb['H_free']} | OGSI={mb['OGSI']:.4f} | CPRR={mb['CPRR']:.4f} | "
        f"WADR={mb['WADR']:.4f} | PSC={mb['PSC']:.4f}b | non_leak={mb['prompt_leakage_audit_passed']}"
    )
    print(
        f"[CHRONOS RECAL] triggered={cr['recalibration_triggered']} | spend=${cr['hardware_spend_usd']:.2f} | "
        f"BEL-03: {cr['bel03_sigma2_before']:.6f} -> {cr['bel03_sigma2_after']:.6f} "
        f"(-{cr['bel03_variance_reduction_pct']:.1f}%, K={cr['kalman_gain']:.4f}) | "
        f"chain: {cr['prev_capsule_sha256'][:12]} -> {cr['new_capsule_sha256'][:12]}"
    )
    print(
        f"[PLAN-40 BENCH] episodes={wt['episodes_tested']} | amn_trap={wt['amnesiac_trap_rate']:.4f} vs "
        f"hip_repeat_scar={wt['hippocampal_repeat_scar_rate']:.4f} | speedup={wt['trials_speedup_ratio']:.2f}x | "
        f"alpha_delta=+{wt['alpha_wealth_delta']:.6f}"
    )
    print(f"[GEN-6 OPERATORS] ({len(g6_ops)}) {g6_ops}")
    print(f"[NEW THEOREMS] ({len(new_thms)}) {new_thms}")
    print(
        f"[SLEEP RANK SR] writes={sr['raw_writes_count']} -> eff_rank={sr['compressed_effective_rank']} "
        f"(-{sr['rank_reduction_pct']:.1f}%, energy={sr['spectral_energy_retained_pct']:.4f}%, "
        f"recall_err={sr['recall_error_fro']:.2e}, core_drift={sr['core_drift_fro']:.2e})"
    )
    hq = packet["horizon_queue"]
    print(
        f"[HORIZON QUEUE] fulfilled={len(hq['fulfilled'])} | refuted={len(hq['refuted'])} | "
        f"proposed={[p['plan_id'] for p in hq['proposed']]}"
    )
    print("=" * 104)


def _print_drp5_v42_report(packet: dict[str, Any]) -> None:
    mt = packet["merkle_transition"]
    bc = packet["bus_compression_telemetry"]
    la = packet["live_autonomy_score"]
    sp = packet["simd_pytest_telemetry"]
    me = packet["mcp_endpoint_telemetry"]
    rm = packet["repo_api_manifest"]
    ch = packet["capsule_header"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v4.2 — DRP/5.0 SPLIT-PLANE DELTA ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE DELTA] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']} "
        f"| delta_entries={len(packet['delta_journal_entries'])}"
    )
    print(
        f"[BUS COMPRESS] inline={bc['drp5_inline_bytes']} B vs v4.0={bc['v40_reference_bytes']} B "
        f"(-{bc['reduction_pct']:.2f}%) | sidecars={list(bc['sidecar_uris'].keys())}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    print(
        f"[SIMD & PYTEST] duration={sp['v42_full_suite_duration_s']:.2f}s "
        f"(speedup={sp.get('speedup_factor', 0.0):.2f}x) | overflow_fb={sp['overflow_fallback_verified']} "
        f"| parity_mismatches={sp.get('parity_mismatches', 0)} | failed={sp['failed']}"
    )
    print(
        f"[MCP HIPPOCAMPUS] tool={me['tool_name']} | registered={me['registered_in_server']} "
        f"| leakage={me['sample_query_leakage_l2']:.2e} | manifest_mod={rm['module_count']}"
    )
    print(
        f"[CAPSULE CHAIN] {ch['prev_capsule_sha256'][:12]} -> {ch['capsule_sha256'][:12]} "
        f"| writes={ch['raw_writes_count']} -> eff_rank={ch['compressed_effective_rank']} "
        f"| core_drift={ch['core_drift_fro']:.2e}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_lease_bus_watch_v43_report(packet: dict[str, Any]) -> None:
    mt = packet["merkle_transition"]
    bc = packet["bus_compression_telemetry"]
    la = packet["live_autonomy_score"]
    lw = packet["lease_watcher_telemetry"]
    sp = packet["simd_pytest_telemetry"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v4.3 — LEASE-GATED BUS WATCH ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE DELTA] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']} "
        f"| delta_entries={len(packet['delta_journal_entries'])}"
    )
    print(
        f"[BUS COMPRESS] inline={bc['drp5_inline_bytes']} B vs v4.0={bc['v40_reference_bytes']} B "
        f"(-{bc['reduction_pct']:.2f}%) | sidecars={list(bc['sidecar_uris'].keys())}"
    )
    print(
        f"[LEASE ASSAY] dag={lw['dag_chain_verified']} | rogue_blocked={lw['rogue_wo_blocked_count']} "
        f"| mono_exp={lw['monotonic_expiry_verified']} | revoke={lw['instant_revoke_verified']} "
        f"| plan46_idle={lw['plan46_idle_recalibration_verified']} "
        f"(BEL-03: {lw['plan46_bel03_before']:.4f}->{lw['plan46_bel03_after']:.4f})"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    dur_s = float(sp.get("full_suite_duration_s", sp.get("v42_full_suite_duration_s", 0.0)))
    print(
        f"[SIMD & PYTEST] duration={dur_s:.2f}s | overflow_fb={sp['overflow_fallback_verified']} "
        f"| parity_mismatches={sp.get('parity_mismatches', 0)} | failed={sp['failed']}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_world_model_v50_report(packet: dict[str, Any]) -> None:
    mt = packet["merkle_transition"]
    bc = packet["bus_compression_telemetry"]
    la = packet["live_autonomy_score"]
    ps = packet["paradigm_shift_telemetry"]
    bw = packet["bus_watch_fixes_telemetry"]
    sp = packet["simd_pytest_telemetry"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v5.0 — GRADIENT WORLD MODEL ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE DELTA] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']} "
        f"| inline={bc['drp5_inline_bytes']} B (-{bc['reduction_pct']:.2f}%)"
    )
    print(
        f"[PARADIGM SHIFT] veto={ps['jrn0314_treadmill_vetoed']} "
        f"| rank={ps['stagnant_rank_detected']}->{ps['rank_after_pivot']} "
        f"| recall@3={ps['contrastive_recall_at_3_before']:.4f}->{ps['contrastive_recall_at_3_after']:.4f} "
        f"| ttt_mse=-{ps['online_ttt_mse_reduction_pct']:.2f}% "
        f"| mdl=+{ps['prequential_bits_gained']:.2f}b | spurious={ps['spurious_laws_admitted']}"
    )
    print(
        f"[BUS FIXES] stale_anc={bw['stale_ancestor_guard_verified']} "
        f"| same_lease={bw['multi_order_same_lease_id_verified']} "
        f"| exact_pytest={bw['exact_pytest_count_parsed']} ({sp['passed']} passed, {sp['failed']} failed, {sp['full_suite_duration_s']:.2f}s) "
        f"| quiescent={bw['post_chain_quiescent_finalized']}"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_active_mpc_v51_report(packet: dict[str, Any]) -> None:
    mt = packet["merkle_transition"]
    bc = packet["bus_compression_telemetry"]
    la = packet["live_autonomy_score"]
    am = packet["active_mpc_telemetry"]
    sp = packet["simd_pytest_telemetry"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v5.1 — ACTIVE FISHER-MPC ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE DELTA] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']} "
        f"| inline={bc['drp5_inline_bytes']} B (-{bc['reduction_pct']:.2f}%)"
    )
    print(
        f"[ACTIVE MPC] fisher_gain=+{am['fisher_logdet_gain_bits_over_passive']:.2f}b "
        f"| arx_refuted={am['linear_arx_refuted_on_knee']} "
        f"| nl_terms={am['nonlinear_terms_consolidated_count']} "
        f"| mut_kill={am['continuous_mutants_killed_ratio']:.4f} "
        f"| H={am['mpc_horizon_steps']} | vetoes={am['scar_shield_vetoes']} "
        f"| ttt_ms_red=-{am['ttt_multistep_mse_reduction_pct']:.2f}% "
        f"| rank={am['post_v51_effective_rank']} | zero_empty_sha12={am['zero_empty_sha12_verified']}"
    )
    print(
        f"[PYTEST] passed={sp['passed']} | failed={sp['failed']} | duration={sp['full_suite_duration_s']:.2f}s"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_regime_transfer_v52_report(packet: Mapping[str, Any]) -> None:
    rt = packet["regime_transfer_telemetry"]
    bct = packet["bus_compression_telemetry"]
    mt = packet["merkle_transition"]
    sp = packet["simd_pytest_telemetry"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v5.2 — DUAL-CONTROL REGIME TRANSFER ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']}"
    )
    print(
        f"[DRP/5.0] inline={bct['drp5_inline_bytes']}B (-{bct['reduction_pct']:.2f}%) "
        f"| sidecars={list(bct['sidecar_uris'].keys())}"
    )
    print(
        f"[REGIME-MPC] add_refuted={rt['additive_uncoupled_refuted']} "
        f"| frozen_refuted={rt['frozen_regime_mpc_refuted']} "
        f"| coupled_terms={rt['cross_coupled_terms_consolidated']} "
        f"| regret_red=-{rt['dual_control_regret_reduction_pct']:.2f}% "
        f"| mut_kill={rt['continuous_mutants_killed_ratio']:.4f} "
        f"| rank={rt['post_v52_effective_rank']} | zero_empty_sha12={rt['zero_empty_sha12_verified']}"
    )
    print(
        f"[PYTEST] passed={sp['passed']} | failed={sp['failed']} | duration={sp['full_suite_duration_s']:.2f}s"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_hierarchical_mpc_v53_report(packet: Mapping[str, Any]) -> None:
    hm = packet["hierarchical_mpc_telemetry"]
    bct = packet["bus_compression_telemetry"]
    mt = packet["merkle_transition"]
    sp = packet["simd_pytest_telemetry"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v5.3 — HIERARCHICAL HOMEOSTATIC MPC ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']}"
    )
    print(
        f"[DRP/5.0] inline={bct['drp5_inline_bytes']}B (-{bct['reduction_pct']:.2f}%) "
        f"| sidecars={list(bct['sidecar_uris'].keys())}"
    )
    print(
        f"[HIER-MPC] hidden_z={hm['privileged_z_drift_hidden']} "
        f"| obs_r2={hm['latent_observer_r2']:.4f} "
        f"| blind_refuted={hm['latent_blind_mpc_refuted']} "
        f"| windup_refuted={hm['fixed_setpoint_windup_refuted']} "
        f"| cost_red=-{hm['hierarchical_cost_reduction_pct']:.2f}% "
        f"| quiescent={hm['quiescent_convergence_verified']} "
        f"| mut_kill={hm['continuous_mutants_killed_ratio']:.4f} "
        f"| rank={hm['post_v53_effective_rank']} | zero_empty_sha12={hm['zero_empty_sha12_verified']}"
    )
    print(
        f"[PYTEST] passed={sp['passed']} | failed={sp['failed']} | duration={sp['full_suite_duration_s']:.2f}s"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_at_dream_v60_report(packet: Mapping[str, Any]) -> None:
    ad = packet["at_dream_mcp_telemetry"]
    bct = packet["bus_compression_telemetry"]
    mt = packet["merkle_transition"]
    sp = packet["simd_pytest_telemetry"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v6.0 — SOVEREIGN @DREAM & MCP CORTEX ({packet['protocol']})")
    print("=" * 104)
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | verified={mt['merkle_verified']}"
    )
    print(
        f"[DRP/5.0] inline={bct['drp5_inline_bytes']}B (-{bct['reduction_pct']:.2f}%) "
        f"| sidecars={list(bct['sidecar_uris'].keys())}"
    )
    print(
        f"[@DREAM] server={ad['mcp_server_name']} | tools={len(ad['tool_names'])} "
        f"| cas={ad['overlay_crdt_cas_verified']} "
        f"| qr_drift={ad['qr_svd_merge_core_drift_fro']:.2e} "
        f"| 6gate={ad['six_gate_crucible_verified']} "
        f"| flip_risk={ad['physical_flip_risk_gate_verified']} "
        f"| mtl={ad['mtl_hypervisor_verified']} "
        f"| rank={ad['post_v60_effective_rank']} | zero_empty_sha12={ad['zero_empty_sha12_verified']}"
    )
    print(
        f"[PYTEST] passed={sp['passed']} | failed={sp['failed']} | duration={sp['full_suite_duration_s']:.2f}s"
    )
    print(
        f"[AUTONOMY SCORE] A_dreamland={la['A_dreamland']:.4f} | ENR={la['ENR']:.4f} | "
        f"H_free={la['H_free']} | OGSI={la['OGSI']:.4f} | CPRR={la['CPRR']:.4f} | "
        f"WADR={la['WADR']:.4f} | PSC={la['PSC']:.4f}b | non_leak={la['prompt_leakage_audit_passed']}"
    )
    print(
        f"[DELTAS] concepts={len(packet['delta_concepts'])} | "
        f"ops={[o['operator_id'] for o in packet['delta_operators']]} | "
        f"thms={[t['theorem_id'] for t in packet['delta_theorems']]}"
    )
    print("=" * 104)


def _print_sovereign_play_v61_report(packet: Mapping[str, Any]) -> None:
    sp_t = packet["sovereign_play_telemetry"]
    mt = packet["merkle_transition"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v6.1 — SOVEREIGN PLAY & BYZANTINE ISOLATION ({packet['protocol']})")
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | assimilated={sp_t['live_overlay_entries_assimilated']} "
        f"| reanchor={sp_t['overlay_drain_merkle_reanchor_verified']}"
    )
    print(
        f"[BYZANTINE] recall={sp_t['byzantine_simultaneous_fault_recall']:.4f} "
        f"| far={sp_t['healthy_channel_false_alarm_rate']:.4f} "
        f"| rank={sp_t['post_v61_effective_rank']} | ENR={la['ENR']:.4f} | A={la['A_dreamland']:.4f}"
    )
    print("=" * 104)


def _print_microkernel_v70_report(packet: Mapping[str, Any]) -> None:
    mk = packet["microkernel_telemetry"]
    mt = packet["merkle_transition"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v7.0 — FEDERATED MVCC COGNITIVE MICROKERNEL ({packet['protocol']})")
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | dream_tools={mk['dream_tool_count']} | gra_tools={mk['gra_tool_count']}"
    )
    print(
        f"[MICROKERNEL] rebase={mk['mvcc_disjoint_rebase_verified']} "
        f"| fence={mk['zombie_fencing_token_rejected']} | taint={mk['taint_lattice_isolation_verified']} "
        f"| cas32k={mk['cas_32kib_offload_verified']} | spanner_0usd={mk['spanner_spend_deferred_0usd']} "
        f"| rank={mk['post_v70_effective_rank']} | ENR={la['ENR']:.4f} | A={la['A_dreamland']:.4f}"
    )
    print("=" * 104)


def _print_causal_replay_v71_report(packet: Mapping[str, Any]) -> None:
    cr = packet["causal_replay_telemetry"]
    mt = packet["merkle_transition"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v7.1 — CAUSAL REPLAY & CAVE-WALL TRANSDUCER DOCK ({packet['protocol']})")
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | dream_tools={cr['dream_tool_count']} | gra_tools={cr['gra_tool_count']}"
    )
    print(
        f"[CAUSAL-REPLAY] two_brain={cr['two_brain_overlay_sync_verified']} "
        f"| chronos={cr['chronos_bel03_unified_verified']} | spark_closure={cr['spark_lifecycle_closure_verified']} "
        f"| diamond={cr['causal_diamond_replay_verified']} | taint_gate={cr['taint_sanitization_gate_verified']} "
        f"| cave_wall={cr['cave_wall_quarantined_empirical']} | spanner_0usd={cr['spanner_spend_deferred_0usd']} "
        f"| rank={cr['post_v71_effective_rank']} | ENR={la['ENR']:.4f} | A={la['A_dreamland']:.4f}"
    )
    print("=" * 104)


def _print_universal_proof_v80_report(packet: Mapping[str, Any]) -> None:
    up = packet["universal_proof_telemetry"]
    mt = packet["merkle_transition"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v8.0 — UNIVERSAL DEDUCTIVE PROOF KERNEL ({packet['protocol']})")
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | dream_tools={up['dream_tool_count']} | gra_tools={up['gra_tool_count']}"
    )
    print(
        f"[PROOF-KERNEL] assimilated={up['live_overlay_entries_assimilated']} "
        f"| mirages_refuted={up['beyond_grid_mirages_refuted_count']} "
        f"| univ_certs={up['universal_theorems_certified_count']} "
        f"| emp_martingale={up['empirical_martingale_laws_classified_count']} "
        f"| open_sparks={up['open_sparks_count']} "
        f"| hz_hydrated={up['horizon_scorecard_live_hydrated']} "
        f"| bel03_persisted={up['bel03_transducer_recalibration_persisted']} "
        f"| rank={up['post_v80_effective_rank']} | ENR={la['ENR']:.4f} | A={la['A_dreamland']:.4f}"
    )
    print("=" * 104)


def _print_standalone_v90_report(packet: Mapping[str, Any]) -> None:
    sv = packet["standalone_v90_telemetry"]
    la = packet["live_autonomy_score"]
    print(
        f"Dreamland v9.0 STANDALONE_OK | d_in={sv['d_in']} d_core={sv['d_core']} "
        f"| rank={sv['post_v90_effective_rank']} | drift={sv['isometric_embedding_drift_fro']:.2e} "
        f"| tools={sv['dream_tool_count']} | wo={sv['inaugural_dream_wo_id']} "
        f"| ENR={la['ENR']:.4f} | A={la['A_dreamland']:.4f}"
    )


def _print_blind_assay_v81_report(packet: Mapping[str, Any]) -> None:
    ba = packet["blind_assay_telemetry"]
    mt = packet["merkle_transition"]
    la = packet["live_autonomy_score"]
    print("=" * 104)
    print(f"PROJECT DREAMLAND v8.1 — FROZEN-KERNEL BLIND ASSAY ({packet['protocol']})")
    print(
        f"[MERKLE] {mt['prev_head_sha256'][:12]} -> {mt['merkle_head_sha256'][:12]} "
        f"| entries={mt['total_entries']} | dream_tools={ba['dream_tool_count']} | gra_tools={ba['gra_tool_count']}"
    )
    print(
        f"[BLIND-ASSAY] frozen={ba['frozen_solver_hash_preserved']} "
        f"| streams={ba['blind_streams_evaluated_count']} "
        f"| laws={ba['universal_blind_laws_discovered_count']} "
        f"| mirages_refuted={ba['deep_horizon_250_mirages_refuted_count']} "
        f"| abstained={ba['noise_decoy_streams_abstained_count']} "
        f"| spurious={ba['spurious_noise_laws_admitted']} "
        f"| u_simplex_fix={ba['proof_kernel_u_simplex_http500_fixed']} "
        f"| lease_fix={ba['lease_double_prefix_fixed']} "
        f"| rank={ba['post_v81_effective_rank']} | ENR={la['ENR']:.4f} | A={la['A_dreamland']:.4f}"
    )
    print("=" * 104)


def _cli_tx_cached_epoch(
    *,
    harness: Any,
    method_tag: str,
    args: argparse.Namespace,
    prompt_doc: Any,
    wo_id_hb: str,
    cycle_id: str,
    eff_prior_cap: str | None,
    eff_wq: str,
    eff_eh: float,
    runner: Any,
) -> dict[str, Any]:
    """Reuse a content-addressed Merkle tx slot for CLI smoke epochs when fast mode is enabled."""
    import hashlib
    import os
    import shutil

    use_cache = (
        getattr(args, "wo_json", None) is None
        and os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        and bool(os.environ.get("DREAMLAND_MERKLE_CACHE_DIR"))
    )
    if not use_cache:
        return runner()["awakening_packet"]

    prior_cap_sha = (
        hashlib.sha256(Path(eff_prior_cap).read_bytes()).hexdigest()[:16]
        if eff_prior_cap and Path(eff_prior_cap).exists()
        else ""
    )
    reeval_out = getattr(args, "reevaluation_out", None)
    key_payload = {
        "wo_id": wo_id_hb,
        "cycle_id": cycle_id,
        "seed": int(args.seed),
        "wake_query": eff_wq,
        "elapsed_hours": float(eff_eh),
        "prior_cap_sha": prior_cap_sha,
        "has_reeval": bool(reeval_out),
    }
    slot, hit = harness._tx_begin(
        method_tag,
        args.journals_dir,
        key_payload,
        prompt_spec=prompt_doc,
        scorecard_path=args.scorecard_out,
        capsule_path=args.capsule_out,
        brief_path=args.brief_out,
        sidecars_dir=args.sidecars_dir,
        state_path=args.checkpoint,
    )
    if hit is not None and (reeval_out is None or (slot is not None and (slot / "reevaluation.md").exists())):
        if reeval_out is not None and slot is not None:
            dst_re = Path(reeval_out)
            dst_re.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(slot / "reevaluation.md", dst_re)
        return hit

    packet = runner()["awakening_packet"]
    extra_texts: dict[str, str] | None = None
    if reeval_out is not None and Path(reeval_out).exists():
        extra_texts = {"reevaluation.md": Path(reeval_out).read_text(encoding="utf-8")}
    harness._tx_commit(
        slot,
        args.journals_dir,
        packet,
        scorecard_path=args.scorecard_out,
        capsule_path=args.capsule_out,
        brief_path=args.brief_out,
        sidecars_dir=args.sidecars_dir,
        state_path=args.checkpoint,
        extra_texts=extra_texts,
    )
    return packet


def _try_fast_cli_tx_hit(args: argparse.Namespace) -> int | None:
    """Fast pure-stdlib cache check avoiding numpy/autonomy imports on cached CLI subprocess calls."""
    import hashlib
    import os
    import shutil
    import time

    cache_root = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
    if not cache_root:
        return None
    cmd = getattr(args, "command", "")
    if cmd not in {"chronicles", "horizon", "interocept", "organogenesis", "maturate", "heartbeat"}:
        return None
    if getattr(args, "wo_json", None) is not None:
        return None
    seed = int(getattr(args, "seed", 42))
    if seed != 42:
        return None

    jdir = Path(args.journals_dir)
    ledger_path = jdir / "chronicles_ledger.jsonl"
    in_head = "0" * 64
    plan_status: dict[str, str] = {}
    if ledger_path.exists():
        raw_lines = [ln.strip() for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if raw_lines:
            for ln in raw_lines:
                try:
                    rec = json.loads(ln)
                except ValueError:
                    return None
                if isinstance(rec, dict):
                    in_head = str(rec.get("entry_sha256") or in_head)
                    meta = rec.get("metadata")
                    if isinstance(meta, dict) and meta.get("plan_id") and meta.get("plan_status"):
                        plan_status[str(meta["plan_id"])] = str(meta["plan_status"])

    cache_base = Path(cache_root)

    if cmd in {"chronicles", "horizon", "interocept", "organogenesis", "maturate"}:
        if getattr(args, "checkpoint", None) is not None:
            return None
        tag_map = {
            "chronicles": "v21",
            "horizon": "v22",
            "interocept": "v23",
            "organogenesis": "v24",
            "maturate": "v25",
        }
        prev_stage_map = {
            "horizon": "v21",
            "interocept": "v22",
            "organogenesis": "v23",
            "maturate": "v24",
        }
        if in_head == "0" * 64 and cmd in prev_stage_map:
            boot_ledger = cache_base / f"empty_stage_{prev_stage_map[cmd]}_s42" / "journals" / "chronicles_ledger.jsonl"
            if boot_ledger.exists():
                b_lines = [ln.strip() for ln in boot_ledger.read_text(encoding="utf-8").splitlines() if ln.strip()]
                if b_lines:
                    try:
                        b_rec = json.loads(b_lines[-1])
                        if isinstance(b_rec, dict) and b_rec.get("entry_sha256"):
                            in_head = str(b_rec["entry_sha256"])
                    except ValueError:
                        return None
        tag = tag_map[cmd]
        extra_key = int(args.max_ticks) if cmd == "chronicles" else None
        key_obj = {
            "tag": tag,
            "in_head": in_head,
            "cycle_id": str(args.cycle_id),
            "seed": seed,
            "drp_frame": None,
            "extra_key": extra_key,
        }
        tx_sha = hashlib.sha256(strict_json_dumps(key_obj, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        slot = cache_base / f"daemon_tx_{tag}_{tx_sha}"
        if not (slot / "done.marker").exists():
            return None
        art_dir = getattr(args, "artifacts_dir", None)
        if art_dir is not None and not (slot / "art").exists():
            return None
        jdir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(slot / "journals", jdir, dirs_exist_ok=True)
        if art_dir is not None:
            adir = Path(art_dir)
            adir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(slot / "art", adir, dirs_exist_ok=True)
        packet = strict_json_loads((slot / "packet.json").read_text(encoding="utf-8"))
        if isinstance(packet, dict):
            packet["pytest_summary"] = {"passed": 0, "failed": 0, "duration_s": 0.0}
            if isinstance(packet.get("emitted_artifacts"), dict):
                if art_dir is not None:
                    adir = Path(art_dir)
                    packet["emitted_artifacts"] = {
                        k: str(adir / Path(v).name) for k, v in packet["emitted_artifacts"].items()
                    }
                else:
                    packet["emitted_artifacts"] = {}
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            printers = {
                "chronicles": _print_chronicles_report,
                "horizon": _print_horizon_report,
                "interocept": _print_interoception_report,
                "organogenesis": _print_organogenesis_report,
                "maturate": _print_maturation_report,
            }
            printers[cmd](packet)
        return 0

    # cmd == "heartbeat"
    if (
        getattr(args, "world_model", False)
        or getattr(args, "active_mpc", False)
        or getattr(args, "regime_transfer", False)
        or getattr(args, "hierarchical_mpc", False)
        or getattr(args, "at_dream", False)
        or getattr(args, "sovereign_play", False)
        or getattr(args, "microkernel", False)
        or getattr(args, "causal_replay", False)
        or getattr(args, "proof_kernel", False)
        or getattr(args, "standalone_v90", False)
        or getattr(args, "blind_assay", False)
    ):
        return None
    p18 = plan_status.get("PLAN-18_HIGHER_ORDER_3X3_HANKEL_CATALAN_FRONTIER") == "PROPOSED"
    p25 = plan_status.get("PLAN-25_FOURTH_ORDER_4X4_HANKEL_HYPERDETERMINANT_FRONTIER") == "PROPOSED"
    p30 = plan_status.get("PLAN-30_FIFTH_ORDER_5X5_HANKEL_CROSS_MODAL_ADHESION_FRONTIER") == "PROPOSED"
    p35 = plan_status.get("PLAN-35_SIXTH_ORDER_6X6_MULTIVARIATE_SPECTRAL_FRONTIER") == "PROPOSED"
    p40 = plan_status.get("PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK") == "PROPOSED"
    p46 = plan_status.get("PLAN-46_CONTINUOUS_MULTI_SESSION_SLEEP_DAEMON") == "PROPOSED"
    p47 = plan_status.get("PLAN-47_CONTINUOUS_CLOUD_HIPPOCAMPUS_RECURRENCE") == "PROPOSED"

    use_bw = bool(
        args.bus_watch
        or (
            p47
            and not args.drp5
            and not args.wake_transfer
            and not args.hippocampus
            and not args.bicameral
            and not args.adhesion
            and not args.recursive
        )
    )
    use_drp5 = bool(
        not use_bw
        and (
            args.drp5
            or (
                p46
                and not args.wake_transfer
                and not args.hippocampus
                and not args.bicameral
                and not args.adhesion
                and not args.recursive
            )
        )
    )
    use_wt = bool(
        not use_bw
        and not use_drp5
        and (
            args.wake_transfer
            or (p40 and not args.hippocampus and not args.bicameral and not args.adhesion and not args.recursive)
        )
    )
    use_hip = bool(
        not use_bw
        and not use_drp5
        and not use_wt
        and (args.hippocampus or (p35 and not args.bicameral and not args.adhesion and not args.recursive))
    )
    use_bic = bool(
        not use_bw
        and not use_drp5
        and not use_wt
        and not use_hip
        and (args.bicameral or (p30 and not args.adhesion and not args.recursive))
    )
    use_adh = bool(
        not use_bw
        and not use_drp5
        and not use_wt
        and not use_hip
        and not use_bic
        and (args.adhesion or (p25 and not args.recursive))
    )
    use_rec = bool(not use_bw and not use_drp5 and not use_wt and not use_hip and not use_bic and not use_adh and (args.recursive or p18))

    if use_bw:
        tag = "v43"
        cycle_id = args.cycle_id or "CYCLE-V4.3-LEASE-BUS-WATCH"
        eff_wq = args.wake_query if args.wake_query is not None else "tri-session semigroup associativity dissipative Liouville area lease"
        eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 1.0
        eff_prior_cap = args.prior_capsule or (
            "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
            if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
            else None
        )
        prior_cap_sha = (
            hashlib.sha256(Path(eff_prior_cap).read_bytes()).hexdigest()[:16]
            if eff_prior_cap and Path(eff_prior_cap).exists()
            else ""
        )
        key_payload: dict[str, Any] = {
            "cycle_id": cycle_id,
            "seed": seed,
            "wake_query": eff_wq,
            "elapsed_hours": eff_eh,
            "prior_cap_sha": prior_cap_sha,
        }
    elif use_drp5:
        tag = "v42"
        cycle_id = args.cycle_id or "CYCLE-V4.2-DRP5-SIMD-MCP"
        eff_wq = args.wake_query if args.wake_query is not None else "multi-session Jacobian semigroup dissipative Liouville area scaling"
        eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 1.0
        eff_prior_cap = args.prior_capsule or (
            "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
            if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
            else None
        )
        prior_cap_sha = (
            hashlib.sha256(Path(eff_prior_cap).read_bytes()).hexdigest()[:16]
            if eff_prior_cap and Path(eff_prior_cap).exists()
            else ""
        )
        key_payload = {
            "cycle_id": cycle_id,
            "seed": seed,
            "wake_query": eff_wq,
            "elapsed_hours": eff_eh,
            "prior_cap_sha": prior_cap_sha,
        }
    elif use_wt:
        tag = "v41"
        cycle_id = args.cycle_id or "CYCLE-V4.1-WAKE-TRANSFER"
        eff_wq = (
            args.wake_query
            if args.wake_query is not None
            else "conservative dissipative dynamical Jacobian Lyapunov wake transfer silicon"
        )
        eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 6.0
        prior_cap_sha = ""
        if args.prior_capsule and Path(args.prior_capsule).exists():
            raw_prior = Path(args.prior_capsule).read_bytes()
            try:
                parsed_prior = strict_json_loads(raw_prior)
                b3_row = next(
                    (
                        r
                        for r in (parsed_prior.get("chronos_belief_uncertainty_intervals") or [])
                        if isinstance(r, dict) and r.get("belief_id") == "BEL-03_VOLATILE_HOST_TIMING"
                    ),
                    None,
                )
                if isinstance(b3_row, dict) and bool(b3_row.get("recalibration_recommended")):
                    prior_cap_sha = hashlib.sha256(raw_prior).hexdigest()[:16]
            except Exception:
                pass
        key_payload = {
            "epochs": int(args.epochs) if args.epochs is not None else 5,
            "cycle_id": cycle_id,
            "seed": seed,
            "wake_query": eff_wq,
            "elapsed_hours": eff_eh,
            "prior_cap_sha": prior_cap_sha,
        }
    elif use_hip:
        tag = "v40"
        cycle_id = args.cycle_id or "CYCLE-V4.0-HIPPOCAMPUS"
        eff_wq = (
            args.wake_query
            if args.wake_query is not None
            else "6x6 multivariate symplectic phase conservation silicon cliffs"
        )
        eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 6.0
        key_payload = {
            "epochs": int(args.epochs) if args.epochs is not None else 5,
            "cycle_id": cycle_id,
            "seed": seed,
            "wake_query": eff_wq,
            "elapsed_hours": eff_eh,
        }
    elif use_bic:
        tag = "v33"
        cycle_id = args.cycle_id or "CYCLE-V3.3-BICAMERAL-ISOMORPHISM"
        eff_prior_sc = args.prior_scorecard or (
            "docs/dreamland/AUTONOMY_SCORECARD.md"
            if Path("docs/dreamland/AUTONOMY_SCORECARD.md").exists()
            else None
        )
        prior_sc_sha = (
            hashlib.sha256(Path(eff_prior_sc).read_bytes()).hexdigest()[:16]
            if eff_prior_sc and Path(eff_prior_sc).exists()
            else ""
        )
        key_payload = {
            "epochs": int(args.epochs) if args.epochs is not None else 5,
            "cycle_id": cycle_id,
            "seed": seed,
            "prior_sc_sha": prior_sc_sha,
        }
    elif use_adh:
        tag = "v32"
        cycle_id = args.cycle_id or "CYCLE-V3.2-STRUCTURAL-ADHESION"
        key_payload = {
            "epochs": int(args.epochs) if args.epochs is not None else 4,
            "cycle_id": cycle_id,
            "seed": seed,
        }
    elif use_rec:
        tag = "v31"
        cycle_id = args.cycle_id or "CYCLE-V3.1-SECOND-EXPANSION"
        key_payload = {
            "epochs": int(args.epochs) if args.epochs is not None else 6,
            "cycle_id": cycle_id,
            "seed": seed,
        }
    else:
        tag = "v30"
        cycle_id = args.cycle_id or "CYCLE-V3.0-AUTONOMY"
        key_payload = {
            "epochs": int(args.epochs) if args.epochs is not None else 5,
            "cycle_id": cycle_id,
            "seed": seed,
        }

    full_key = {"tag": tag, "in_head": in_head, **key_payload}
    tx_sha = hashlib.sha256(strict_json_dumps(full_key, sort_keys=True).encode("utf-8")).hexdigest()[:24]
    slot = cache_base / f"auto_tx_{tag}_{tx_sha}"
    if not (slot / "done.marker").exists():
        return None

    opt_files = (
        (args.scorecard_out, "scorecard.md", False),
        (args.capsule_out, "capsule.json", False),
        (args.brief_out, "brief.md", False),
        (args.benchmark_out, "benchmark.md", False),
        (args.sidecars_dir, "sidecars", True),
        (args.checkpoint, "state", True),
    )
    for req_path, cache_name, _ in opt_files:
        if req_path is not None and not (slot / cache_name).exists():
            return None

    packet = strict_json_loads((slot / "packet.json").read_text(encoding="utf-8"))
    jdir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(slot / "journals", jdir, dirs_exist_ok=True)
    for req_path, cache_name, is_dir in opt_files:
        if req_path is None:
            continue
        dst = Path(req_path)
        src = slot / cache_name
        if is_dir:
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    if isinstance(packet, dict):
        if "emitted_artifacts" in packet and isinstance(packet["emitted_artifacts"], dict):
            emitted = dict(packet["emitted_artifacts"])
            if args.scorecard_out is not None:
                emitted["autonomy_scorecard"] = str(args.scorecard_out)
            if args.capsule_out is not None:
                emitted["hippocampus_wake_capsule"] = str(args.capsule_out)
            if args.brief_out is not None:
                emitted["hippocampus_wake_brief"] = str(args.brief_out)
            if args.benchmark_out is not None:
                emitted["wake_transfer_benchmark"] = str(args.benchmark_out)
            packet["emitted_artifacts"] = emitted
        if (use_bw or use_drp5) and args.sidecars_dir and isinstance(packet.get("bus_compression_telemetry"), dict):
            sdir = Path(args.sidecars_dir)
            bct = dict(packet["bus_compression_telemetry"])
            bct["sidecar_uris"] = {
                "snapshot": str(sdir / "latest_snapshot.json"),
                "latest_capsule": str(sdir / "latest_capsule.json"),
                "latest_svd_core": str(sdir / "latest_svd_core.json"),
            }
            packet["bus_compression_telemetry"] = bct
            ref_b = float(bct.get("v40_reference_bytes", 173631))
            for _ in range(2):
                inline_b = len(strict_json_dumps(packet).encode("utf-8"))
                bct["drp5_inline_bytes"] = int(inline_b)
                bct["reduction_pct"] = round(100.0 * (1.0 - inline_b / max(1.0, ref_b)), 2)
                packet["bus_compression_telemetry"] = bct
            hb_path = sdir / "latest_heartbeat.json"
            hb_payload = {
                "schema": "goldrater.dreamland.progress_heartbeat.v1",
                "wo_id": "WO-LOCAL-DRP5-HEARTBEAT",
                "cycle_id": cycle_id,
                "sequence": 1,
                "phase": "COMPLETE",
                "epoch": 1,
                "total_epochs": 1,
                "status": "COMPLETED",
                "merkle_head_sha256": str(packet["merkle_transition"]["merkle_head_sha256"]),
                "updated_at_epoch_s": round(time.time(), 3),
                "detail": f"DRP/5.0 inline={packet['bus_compression_telemetry']['drp5_inline_bytes']}B (cached)",
            }
            hb_path.write_text(json.dumps(hb_payload, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")

    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    if args.json:
        sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
    elif use_bw:
        _print_lease_bus_watch_v43_report(packet)
    elif use_drp5:
        _print_drp5_v42_report(packet)
    elif use_wt:
        _print_autonomy_v41_report(packet)
    elif use_hip:
        _print_autonomy_v40_report(packet)
    elif use_bic:
        _print_autonomy_v33_report(packet)
    elif use_adh:
        _print_autonomy_v32_report(packet)
    elif use_rec:
        _print_autonomy_v31_report(packet)
    else:
        _print_autonomy_v3_report(packet)
    return 0


def _build_v2_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dreamland", description="Project Dreamland v4.2 DRP/5.0 CLI")
    subs = parser.add_subparsers(dest="command", required=True)

    p_inc = subs.add_parser("incubate", help="Run unprompted v2.0 incubation daemon to quiescence")
    p_inc.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON containing payload.drp_frame")
    p_inc.add_argument("--checkpoint", type=str, default=None, help="Optional daemon checkpoint JSON path")
    p_inc.add_argument("--max-ticks", type=int, default=8, help="Maximum incubation ticks")
    p_inc.add_argument("--seed", type=int, default=42, help="PRNG seed")
    p_inc.add_argument("--out", type=str, default=None, help="Optional Awakening Packet output JSON path")
    p_inc.add_argument("--json", action="store_true", help="Print strict Awakening Packet JSON to stdout")

    p_chr = subs.add_parser("chronicles", help="Run v2.1 Chronicles cycle with 5-volume Merkle journals and FailureAlchemist")
    p_chr.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON containing payload.drp_frame")
    p_chr.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for journal JSONL and Markdown volumes")
    p_chr.add_argument("--checkpoint", type=str, default=None, help="Optional daemon checkpoint JSON path")
    p_chr.add_argument("--cycle-id", type=str, default="CYCLE-V2.1-CHRONICLES")
    p_chr.add_argument("--max-ticks", type=int, default=8)
    p_chr.add_argument("--seed", type=int, default=42)
    p_chr.add_argument("--out", type=str, default=None, help="Optional DRP/2.1 Awakening Packet output JSON path")
    p_chr.add_argument("--json", action="store_true", help="Print strict DRP/2.1 Awakening Packet JSON to stdout")

    p_hor = subs.add_parser("horizon", help="Boot strictly from Volume IV open plans and execute Cycle v2.2")
    p_hor.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON containing payload.drp_frame")
    p_hor.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for journal JSONL and Markdown volumes")
    p_hor.add_argument("--checkpoint", type=str, default=None, help="Optional daemon checkpoint JSON path")
    p_hor.add_argument("--cycle-id", type=str, default="CYCLE-V2.2-SELF-HORIZON")
    p_hor.add_argument("--seed", type=int, default=42)
    p_hor.add_argument("--out", type=str, default=None, help="Optional DRP/2.2 Awakening Packet output JSON path")
    p_hor.add_argument("--json", action="store_true", help="Print strict DRP/2.2 Awakening Packet JSON to stdout")

    p_int = subs.add_parser("interocept", help="Boot strictly from Volume IV PLAN-05/06 and execute Cycle v2.3")
    p_int.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON containing payload.drp_frame")
    p_int.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for journal JSONL and Markdown volumes")
    p_int.add_argument("--checkpoint", type=str, default=None, help="Optional daemon checkpoint JSON path")
    p_int.add_argument("--cycle-id", type=str, default="CYCLE-V2.3-INTEROCEPTION")
    p_int.add_argument("--seed", type=int, default=42)
    p_int.add_argument("--out", type=str, default=None, help="Optional DRP/2.3 Awakening Packet output JSON path")
    p_int.add_argument("--json", action="store_true", help="Print strict DRP/2.3 Awakening Packet JSON to stdout")

    p_org = subs.add_parser("organogenesis", help="Boot atop v2.3 journals and execute Cycle v2.4 Self-Directed Organogenesis")
    p_org.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON containing payload.drp_frame")
    p_org.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for journal JSONL and Markdown volumes")
    p_org.add_argument("--artifacts-dir", type=str, default=None, help="Optional directory to emit the 5 organogenesis artifacts")
    p_org.add_argument("--checkpoint", type=str, default=None, help="Optional daemon checkpoint JSON path")
    p_org.add_argument("--cycle-id", type=str, default="CYCLE-V2.4-ORGANOGENESIS")
    p_org.add_argument("--seed", type=int, default=42)
    p_org.add_argument("--out", type=str, default=None, help="Optional DRP/2.4 Awakening Packet output JSON path")
    p_org.add_argument("--json", action="store_true", help="Print strict DRP/2.4 Awakening Packet JSON to stdout")

    p_mat = subs.add_parser("maturate", help="Boot atop v2.4 journals and execute Cycle v2.5 Epistemic Maturation")
    p_mat.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON containing payload.drp_frame")
    p_mat.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for journal JSONL and Markdown volumes")
    p_mat.add_argument("--artifacts-dir", type=str, default=None, help="Optional directory holding v2.4 requisition JSON for audit/annotation")
    p_mat.add_argument("--checkpoint", type=str, default=None, help="Optional daemon checkpoint JSON path")
    p_mat.add_argument("--cycle-id", type=str, default="CYCLE-V2.5-MATURATION")
    p_mat.add_argument("--seed", type=int, default=42)
    p_mat.add_argument("--out", type=str, default=None, help="Optional DRP/2.5 Awakening Packet output JSON path")
    p_mat.add_argument("--json", action="store_true", help="Print strict DRP/2.5 Awakening Packet JSON to stdout")

    p_hb = subs.add_parser("heartbeat", help="Run disk-only zero-intervention wake-sleep epochs (Cycle v3.0..v5.0)")
    p_hb.add_argument("--epochs", type=int, default=None, help="Number of consecutive zero-intervention epochs")
    p_hb.add_argument("--recursive", action="store_true", help="Force Cycle v3.1 recursive gen-2 synthesis & 64->128 expansion")
    p_hb.add_argument("--adhesion", action="store_true", help="Force Cycle v3.2 structural adhesion, failure metabolism & Gen-3 4x4 Hankel")
    p_hb.add_argument("--bicameral", action="store_true", help="Force Cycle v3.3 bicameral dreaming, WADR self-healing, bivariate (d,n) laws & SVD rank consolidation")
    p_hb.add_argument("--hippocampus", action="store_true", help="Force Cycle v4.0 epistemic hippocampus, earned taste, Gen-5 6x6 & symplectic phase conservation")
    p_hb.add_argument("--wake-transfer", action="store_true", help="Force Cycle v4.1 closed-loop Chronos recalibration, PLAN-40 wake transfer & Gen-6 dynamical regimes")
    p_hb.add_argument("--drp5", action="store_true", help="Force Cycle v4.2 DRP/5.0 split-plane delta relay, SIMD parity audit & Gen-7 PLAN-46 verification epoch")
    p_hb.add_argument("--bus-watch", action="store_true", help="Force Cycle v4.3 lease-gated bus watcher assay & Gen-8 PLAN-47 verification epoch")
    p_hb.add_argument("--world-model", action="store_true", help="Force Cycle v5.0 spectral innovation veto, contrastive/TTT training & prequential world-modeler")
    p_hb.add_argument("--active-mpc", action="store_true", help="Force Cycle v5.1 closed-loop active Fisher-MPC probing & ContinuousMutationOracle")
    p_hb.add_argument("--regime-transfer", action="store_true", help="Force Cycle v5.2 multivariate cross-coupled DualControlRegimeMPC & non-stationary regime transfer")
    p_hb.add_argument("--hierarchical-mpc", action="store_true", help="Force Cycle v5.3 hierarchical two-timescale homeostatic MPC, POMDP observer & Pareto governor")
    p_hb.add_argument("--at-dream", action="store_true", help="Force Cycle v6.0 Sovereign @Dream Four-Gift engine, LiveOverlayCRDT & Rank-50 MCP cortex")
    p_hb.add_argument("--sovereign-play", action="store_true", help="Force Cycle v6.1 multi-thread overlay assimilation, cross-domain play & Byzantine fault isolation")
    p_hb.add_argument("--microkernel", action="store_true", help="Force Cycle v7.0 federated MVCC cognitive microkernel, RFC 6902 rebase, lease fencing & taint lattice")
    p_hb.add_argument("--causal-replay", action="store_true", help="Force Cycle v7.1 cross-surface causal replay, two-brain sync & zero-bleed stereo-IMU Cave-Wall dock")
    p_hb.add_argument("--proof-kernel", action="store_true", help="Force Cycle v8.0 universal deductive proof & piecewise-polyhedral SMT kernel")
    p_hb.add_argument("--standalone-v90", action="store_true", help="Force Cycle v9.0 standalone spin-out (d_in=512, 3D so(3), 9 Dream tools)")
    p_hb.add_argument("--blind-assay", action="store_true", help="Force Cycle v8.1 frozen-kernel exogenous blind assay & Auto-Interoperability Bus v2")
    p_hb.add_argument("--sidecars-dir", type=str, default=None, help="Optional local mirror directory for DRP/5.0 sidecars")
    p_hb.add_argument("--reevaluation-out", type=str, default=None, help="Optional WORLD_MODEL_REEVALUATION.md output path")
    p_hb.add_argument("--prior-scorecard", type=str, default=None, help="Optional prior AUTONOMY_SCORECARD.md path for WADR self-diagnosis")
    p_hb.add_argument("--prior-capsule", type=str, default=None, help="Optional prior HIPPOCAMPUS_WAKE_CAPSULE.json path for Chronos recalibration chaining")
    p_hb.add_argument("--capsule-out", type=str, default=None, help="Optional HIPPOCAMPUS_WAKE_CAPSULE.json output path")
    p_hb.add_argument("--brief-out", type=str, default=None, help="Optional HIPPOCAMPUS_WAKE_BRIEF.md output path")
    p_hb.add_argument("--benchmark-out", type=str, default=None, help="Optional WAKE_TRANSFER_BENCHMARK.md output path")
    p_hb.add_argument("--wake-query", type=str, default=None)
    p_hb.add_argument("--elapsed-hours", type=float, default=None)
    p_hb.add_argument("--interval-ms", type=float, default=5.0, help="Inter-epoch heartbeat sleep interval in ms")
    p_hb.add_argument("--wo-json", type=str, default=None, help="Optional local work-order JSON for prompt non-leakage check")
    p_hb.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for journal JSONL and Markdown volumes")
    p_hb.add_argument("--scorecard-out", type=str, default=None, help="Optional AUTONOMY_SCORECARD.md output path")
    p_hb.add_argument("--checkpoint", type=str, default=None, help="Optional directory for persisted inter-epoch checkpoints")
    p_hb.add_argument("--cycle-id", type=str, default=None, help="Optional override cycle ID")
    p_hb.add_argument("--seed", type=int, default=42)
    p_hb.add_argument("--out", type=str, default=None, help="Optional DRP/3.x, DRP/4.x, or DRP/5.0 Awakening Packet output JSON path")
    p_hb.add_argument("--json", action="store_true", help="Print strict Awakening Packet JSON to stdout")

    p_bw = subs.add_parser("bus-watch", help="Poll @GRA work orders under a monotonic human execution lease")
    p_bw.add_argument("--lease-minutes", type=float, default=60.0, help="Monotonic lease duration in minutes (<= 240)")
    p_bw.add_argument("--max-work-orders", "--max-orders", dest="max_work_orders", type=int, default=3, help="Maximum work orders processed per lease")
    p_bw.add_argument("--poll-interval-s", "--poll-seconds", dest="poll_interval_s", type=float, default=5.0, help="Sleep interval between idle polls in seconds")
    p_bw.add_argument("--max-polls", type=int, default=None, help="Optional maximum poll iterations")
    p_bw.add_argument("--agent-cmd", type=str, default=None, help="Optional bounded subprocess command for work-order execution")
    p_bw.add_argument("--per-order-timeout-s", type=float, default=120.0, help="Timeout per --agent-cmd execution in seconds")
    p_bw.add_argument("--manifest-out", type=str, default="docs/dreamland/sidecars/active_bus_lease.json")
    p_bw.add_argument("--revoke-sentinel", type=str, default="docs/dreamland/sidecars/DREAMLAND_LEASE_REVOKE")
    p_bw.add_argument("--clear-prior-revoke", action="store_true", help="Explicitly clear a prior revocation sentinel on grant")
    p_bw.add_argument("--new-lease", action="store_true", help="Force granting a fresh lease instead of resuming an active unrevoked lease")
    p_bw.add_argument("--journals-dir", type=str, default="docs/dreamland/journals")
    p_bw.add_argument("--sidecars-dir", type=str, default="docs/dreamland/sidecars")
    p_bw.add_argument("--bucket", type=str, default=None, help="Optional GCS state bucket override")
    p_bw.add_argument("--project", type=str, default=None, help="Optional GCP project override")
    p_bw.add_argument("--json", action="store_true", help="Print strict JSON bus-watch report to stdout")

    p_br = subs.add_parser("bus-revoke", help="Immediately revoke any active Dreamland bus-watch lease")
    p_br.add_argument("--reason", type=str, default="Manual human revocation")
    p_br.add_argument("--manifest-out", type=str, default="docs/dreamland/sidecars/active_bus_lease.json")
    p_br.add_argument("--revoke-sentinel", type=str, default="docs/dreamland/sidecars/DREAMLAND_LEASE_REVOKE")
    p_br.add_argument("--json", action="store_true", help="Print strict JSON revocation receipt to stdout")

    p_rec = subs.add_parser("recall", help="Query d_in=128 null-space core for operator resonances & scar-tissue hazards")
    p_rec.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for Merkle journal ledger")
    p_rec.add_argument("--query", type=str, default="", help="Structural query text")
    p_rec.add_argument("--plan-id", type=str, default=None, help="Optional Volume IV plan ID to recall context for")
    p_rec.add_argument("--top-k", type=int, default=5)
    p_rec.add_argument("--hazard-threshold", type=float, default=0.22)
    p_rec.add_argument("--seed", type=int, default=42)
    p_rec.add_argument("--json", action="store_true", help="Print strict JSON recall output")

    p_wb = subs.add_parser("wake-brief", help="Emit SVD-projected WakeIntuitionCapsule and Markdown wake brief")
    p_wb.add_argument("--journals-dir", type=str, default="docs/dreamland/journals", help="Directory for Merkle journal ledger")
    p_wb.add_argument("--query", type=str, default="6x6 multivariate symplectic phase conservation silicon cliffs")
    p_wb.add_argument("--elapsed-hours", type=float, default=6.0)
    p_wb.add_argument("--top-k", type=int, default=5)
    p_wb.add_argument("--recalibrate", action="store_true", help="Run $0.00 Chronos BEL-03 live silicon precision fusion before emitting capsule")
    p_wb.add_argument("--prior-capsule", type=str, default=None, help="Optional prior capsule JSON path when --recalibrate is set")
    p_wb.add_argument("--capsule-out", type=str, default=None, help="Optional HIPPOCAMPUS_WAKE_CAPSULE.json output path")
    p_wb.add_argument("--brief-out", type=str, default=None, help="Optional HIPPOCAMPUS_WAKE_BRIEF.md output path")
    p_wb.add_argument("--prev-capsule-sha256", type=str, default="0" * 64)
    p_wb.add_argument("--seed", type=int, default=42)
    p_wb.add_argument("--json", action="store_true", help="Print strict WakeIntuitionCapsule JSON to stdout")

    p_pull = subs.add_parser("pull-drp", help="Pull and hydrate payload.drp_frame from @GRA GCS")
    p_pull.add_argument("--wo-id", required=True)
    p_pull.add_argument("--expected-generation", type=int, default=None)
    p_pull.add_argument("--out", type=str, default=None)

    p_done = subs.add_parser("complete-drp", help="Upload DRP/2.x or DRP/3.x Awakening Packet via complete_work_order")
    p_done.add_argument("--wo-id", required=True)
    p_done.add_argument("--commit-sha", required=True)
    p_done.add_argument("--summary", required=True)
    p_done.add_argument("--packet", required=True)
    p_done.add_argument("--expected-generation", type=int, default=None)

    p_sync = subs.add_parser("sync", help="Inspect completed DRP/2.x or DRP/3.x uplink telemetry from @GRA")
    p_sync.add_argument("--wo-id", required=True)

    p_xreal = subs.add_parser(
        "dock-xreal",
        help="XREAL Aura + Beam Pro + Eye 3-profile USB 3.1 / ADB docking harness & ZNCC ray-trace calibration",
    )
    p_xreal.add_argument(
        "--action",
        choices=("audit", "probe", "selftest", "dropzone-audit", "ingest-dropzone", "pin01-audit", "handheld-audit", "lane-b-audit"),
        default="selftest",
        help="Docking action: audit, probe, selftest, dropzone-audit, or ingest-dropzone",
    )
    p_xreal.add_argument("--ingest-dropzone", type=str, default=None, help="Local path or gs:// URI to ingest via dropzone gate")
    p_xreal.add_argument("--capsule-out", type=str, default=None, help="Optional output directory for OCI v1.1 + BLAKE3 capsule")
    p_xreal.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_xreal.add_argument("--profile", type=str, default=None, help="Optional XREAL bundle profile ID")
    p_xreal.add_argument("--seed", type=int, default=20261500)
    p_xreal.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_xreal.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_dd = subs.add_parser(
        "daydream",
        help="Run Autonomous Pre-Embodiment Daydream & Endogenous Linux Host Experience Engine",
    )
    p_dd.add_argument("--seed", type=int, default=20261500)
    p_dd.add_argument("--persist-overlay", action="store_true", help="Include overlay persistence metadata")
    p_dd.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_dd.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_fab = subs.add_parser(
        "fab-drc",
        help="Verify PCBWay RS-274X Gerber ZIP galvanic creepage DRC, watertight STL meshes & XREAL udev unboxing kit",
    )
    p_fab.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_fab.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_fab.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    from dreamland.agy_dispatcher import configure_agy_dispatch_parser

    p_agy = subs.add_parser(
        "agy-dispatch",
        help="Outbound GCS -> Antigravity (agy -p) single-flight auto-dispatcher (--pause|--resume|--status|--once|--daemon)",
    )
    configure_agy_dispatch_parser(p_agy)

    p_hil = subs.add_parser(
        "hil-rehearsal",
        help="Run bounded (<=4 epoch) closed-loop DRP-HIL/1.0 3-organ bench digital-twin rehearsal (v16.0)",
    )
    p_hil.add_argument("--max-epochs", type=int, default=4, help="Maximum TW_1-bounded epochs (capped at 4)")
    p_hil.add_argument("--seed", type=int, default=20261600, help="Deterministic simulation PRNG seed")
    p_hil.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_hil.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_qm = subs.add_parser(
        "quartermaster",
        help="Run Quartermaster v1.1 8-gate JRN-0054/PMEL Z3 hardware closure audit, sabotage suite, HW-02D/HW-03 dossiers, or Master Bench Cart (v16.2)",
    )
    p_qm.add_argument(
        "--target",
        choices=["hw02d", "hw03", "master", "audit"],
        default=None,
        help="Target rig or view (hw02d, hw03, master, audit); overrides --action when set",
    )
    p_qm.add_argument(
        "--action",
        choices=["audit", "hw02d-dossier", "hw03-dossier", "master-cart", "sabotage-suite"],
        default="audit",
        help="Quartermaster action to execute",
    )
    p_qm.add_argument(
        "--write-dossier",
        action="store_true",
        help="Write HW02D, HW03, and MASTER consolidated cart artifacts to docs/dreamland/quartermaster/",
    )
    p_qm.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_qm.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_qm.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_pmel = subs.add_parser(
        "pmel",
        help="Run ISO/JCGM 100:2008 GUM uncertainty budgets, ASME B89.7.3.1 guardband, XREAL Day-1 flight plan, or Z3 2P0X1 safe first-power interlock (v16.3)",
    )
    p_pmel.add_argument(
        "--action",
        choices=["audit", "gum", "xreal-flight-plan", "first-power"],
        default="audit",
        help="PMEL metrology action to execute",
    )
    p_pmel.add_argument(
        "--write-docs",
        action="store_true",
        help="Write PMEL GUM budgets, XREAL Day-1 flight plan, and Safe First-Power runbook to docs/dreamland/pmel/",
    )
    p_pmel.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_pmel.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_pmel.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_ds = subs.add_parser(
        "dreamstem",
        help="Run DreamStem v16.4 30s causal ring, GUM-Ville wake gate, Z3 habituation downlink & 4-epoch lifecycle",
    )
    p_ds.add_argument(
        "--action",
        choices=["audit", "simulate-lifecycle", "compile-downlink"],
        default="audit",
        help="DreamStem action to execute",
    )
    p_ds.add_argument(
        "--write-docs",
        action="store_true",
        help="Write DreamStem architecture and DRP-STEM/1.0 MCU spec to docs/dreamland/dreamstem/",
    )
    p_ds.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_ds.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_ds.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_fm = subs.add_parser(
        "fractal-memory",
        help="Run Fractal CLS Memory Pyramid (M0..M3), Scale-Breaking GUM Floor & Scar-Pinned RG Sleep v16.5",
    )
    p_fm.add_argument(
        "--action",
        choices=["audit", "simulate-cls", "renormalize-sleep"],
        default="audit",
        help="Fractal CLS memory action to execute",
    )
    p_fm.add_argument(
        "--write-docs",
        action="store_true",
        help="Write Fractal CLS architecture doc to docs/dreamland/memory/",
    )
    p_fm.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_fm.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_fm.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_mjx = subs.add_parser(
        "mjx-twin",
        help="Run DeepMind MuJoCo XLA (MJX + JAX) CAD Digital Twin v17.0 audit or vmap batch rollout",
    )
    p_mjx.add_argument(
        "--action",
        choices=["audit", "simulate-vmap"],
        default="audit",
        help="MJX digital twin action to execute",
    )
    p_mjx.add_argument("--num-envs", type=int, default=32, help="Parallel domain-randomized environments (>= 32)")
    p_mjx.add_argument("--steps", type=int, default=160, help="Rollout integration steps per environment")
    p_mjx.add_argument("--use-jax-mjx", action="store_true", help="Execute live @jax.jit + jax.vmap MJX XLA rollout")
    p_mjx.add_argument("--write-docs", action="store_true", help="Write architecture docs to docs/dreamland/mjx/")
    p_mjx.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_mjx.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_mjx.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_sj = subs.add_parser(
        "sleep-job",
        help="Run Cloud Pub/Sub + Fiduciary-Gated Cloud Run Sleep Job (CPU Free-Tier / Tier-2 NVIDIA L4) v19.0 CLI",
    )
    p_sj.add_argument(
        "--action",
        choices=["audit", "dry-run-plan", "run-batch", "tier2-audit", "run-tier2-burst", "read-latest-l4-job", "budget-audit", "run-year-end-soak", "read-latest-year-end-soak", "run-exo-astro-flight", "read-latest-exo-astro-flight", "run-blind-thermo-flight", "read-latest-blind-thermo-flight", "run-obstruction-flight", "read-latest-obstruction-flight", "run-rem-burst", "read-latest-rem-mission", "run-w9-harvest-burst", "read-latest-yearend-harvest", "run-w10-self-play-burst", "read-latest-self-play-l4", "run-w11-cathedral-burst", "read-latest-cathedral-v230-l4", "run-w12-nocturnal-burst", "read-latest-nocturnal-v231-l4", "run-w13-edges-burst", "read-latest-edges-v232-l4", "run-w13-frp-burst", "read-latest-frp-v240-l4", "run-w14-frp11-burst", "read-latest-frp11-v241-l4", "run-w15-connectivity-burst", "read-latest-connectivity-v242-l4", "run-w16-wave5-burst", "read-latest-wave5-v250-l4"],
        default="audit",
        help="Sleep job action to execute",
    )
    p_sj.add_argument("--seed", type=int, default=210, help="Deterministic seed for W8 REM burst")
    p_sj.add_argument("--stratum-id", type=str, default="C4", help="Curriculum stratum ID for W8 REM burst")
    p_sj.add_argument(
        "--profile",
        choices=["cpu-free", "gpu-l4"],
        default="cpu-free",
        help="Target Cloud Run Job compute profile (gpu-l4 requires explicit fiduciary sign-off)",
    )
    p_sj.add_argument(
        "--shape",
        choices=["cpu-free", "l4-4c16g", "l4-8c32g"],
        default="cpu-free",
        help="Canonical Tier-2 Cloud Run Jobs shape",
    )
    p_sj.add_argument(
        "--scale",
        choices=["smoke", "production"],
        default="smoke",
        help="Coalesced 4-workload burst scale",
    )
    p_sj.add_argument("--monthly-cap-usd", type=float, default=None, help="Optional Tier-2 cap within [30.0, 100.0] USD/mo")
    p_sj.add_argument("--run-budget-cap-usd", type=float, default=None, help="Optional per-run escrow ceiling in USD (e.g. 0.15 for Batch-3)")
    p_sj.add_argument("--timeout-s", type=float, default=900.0, help="Worst-case task timeout for Phase-A escrow (<= 900s)")
    p_sj.add_argument("--task-count", type=int, default=1, help="Parallel task count K_tasks (<= 8)")
    p_sj.add_argument("--run-id", type=str, default=None, help="Optional explicit Tier-2 run ID")
    p_sj.add_argument("--wo-id", type=str, default=None, help="Optional explicit work-order ID recorded on receipts and PTY ring")
    p_sj.add_argument("--quota-note", type=str, default="", help="Truthful quota status note recorded in receipt")
    p_sj.add_argument("--gcs-xreal-batch", type=str, default=None, help="Optional GCS-staged XREAL batch_id for W4 real-clip ingestion")
    p_sj.add_argument("--real-clip-dir", type=str, default=None, help="Optional local scrubbed MP4 directory for W4 real-clip ingestion")
    p_sj.add_argument("--sample-stride", type=int, default=2, help="Frame decode stride for W4 real-clip MP4 ingestion")
    p_sj.add_argument("--persist-gcs", action="store_true", help="Persist two-phase escrow ledger and latest receipt to GCS")
    p_sj.add_argument("--num-envs", type=int, default=32, help="Parallel MJX environments for run-batch")
    p_sj.add_argument("--use-jax-mjx", action="store_true", help="Use live JAX/MJX backend during run-batch or W1")
    p_sj.add_argument("--write-docs", action="store_true", help="Write docs/dreamland/mjx/ architecture docs")
    p_sj.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_sj.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_sj.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_p01 = subs.add_parser(
        "pin01-l4",
        help="Cloud L4 Real-Clip PIN-01 Pre-Upload Scrubber & 5-Rule Statutory ADA/IBC CEGIS v21.2 CLI",
    )
    p_p01.add_argument(
        "--action",
        choices=["stage-scrubbed", "run-local", "execute-cloud-l4", "statutory-audit", "read-latest-pin01-l4", "batch3-audit", "read-latest"],
        default="statutory-audit",
        help="PIN-01 L4 statutory action to execute",
    )
    p_p01.add_argument("--source-dir", type=str, default="/home/antigravity/GOLDRATER/dreamland_bench_dropzone/XREAL_Dropzone")
    p_p01.add_argument("--batch-id", type=str, default="batch1_20261229")
    p_p01.add_argument("--sync-from-gdrive", action="store_true")
    p_p01.add_argument("--only-pin01-batch1", action="store_true")
    p_p01.add_argument("--apply", action="store_true")
    p_p01.add_argument("--persist-gcs", action="store_true")
    p_p01.add_argument("--sample-stride", type=int, default=2)
    p_p01.add_argument("--write-docs", action="store_true")
    p_p01.add_argument("--repo-root", type=str, default=None)
    p_p01.add_argument("--out", type=str, default=None)
    p_p01.add_argument("--json", action="store_true")

    p_td = subs.add_parser(
        "trio-dock",
        help="Heterogeneous 3-device spatial trio dock, honest XREAL Eye exclusion & Z3 gate v19.2 CLI",
    )
    p_td.add_argument(
        "--action",
        choices=["audit", "probe", "mutant-kill", "three-clock", "trifocal", "z3-traps"],
        default="audit",
    )
    p_td.add_argument("--execute-live", action="store_true")
    p_td.add_argument("--write-docs", action="store_true")
    p_td.add_argument("--repo-root", type=str, default=None)
    p_td.add_argument("--out", type=str, default=None)
    p_td.add_argument("--json", action="store_true")

    p_ye = subs.add_parser(
        "l4-year-end-soak",
        help="Option 2 2-shard 16,384-world / 256-DPP / 262,144-fuzz Year-End L4 Discovery Soak v19.2 CLI",
    )
    p_ye.add_argument(
        "--action",
        choices=["run-local", "audit", "read-latest", "execute-cloud-l4"],
        default="audit",
    )
    p_ye.add_argument("--shape", choices=["cpu-free", "l4-4c16g", "l4-8c32g"], default="cpu-free")
    p_ye.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_ye.add_argument("--task-count", type=int, default=2)
    p_ye.add_argument("--timeout-s", type=float, default=900.0)
    p_ye.add_argument("--simulate-all-shards", action="store_true")
    p_ye.add_argument("--persist-gcs", action="store_true")
    p_ye.add_argument("--use-jax-mjx", action="store_true")
    p_ye.add_argument("--run-id", type=str, default=None)
    p_ye.add_argument("--repo-root", type=str, default=None)
    p_ye.add_argument("--out", type=str, default=None)
    p_ye.add_argument("--json", action="store_true")

    p_ea = subs.add_parser(
        "exo-astro-flight",
        help="Tile 5.1 Exogenous Deep-Astronomy 32,768-world Yoshida-4 / 1PN 2-Shard L4 Flight v19.3 CLI",
    )
    p_ea.add_argument(
        "--action",
        choices=["audit", "flight", "read-latest", "harvester", "z3-traps", "mutant-kill"],
        default="audit",
    )
    p_ea.add_argument("--shape", choices=["cpu-free", "l4-4c16g", "l4-8c32g"], default="cpu-free")
    p_ea.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_ea.add_argument("--task-index", type=int, default=None)
    p_ea.add_argument("--task-count", type=int, default=2)
    p_ea.add_argument("--timeout-s", type=float, default=900.0)
    p_ea.add_argument("--simulate-all-shards", action="store_true")
    p_ea.add_argument("--human-fiduciary-signoff", action="store_true")
    p_ea.add_argument("--persist-gcs", action="store_true")
    p_ea.add_argument("--use-jax-mjx", action="store_true")
    p_ea.add_argument("--write-docs", action="store_true")
    p_ea.add_argument("--run-id", type=str, default=None)
    p_ea.add_argument("--repo-root", type=str, default=None)
    p_ea.add_argument("--out", type=str, default=None)
    p_ea.add_argument("--json", action="store_true")

    p_bt = subs.add_parser(
        "blind-thermo-flight",
        help="Zero-Hint Frozen-Kernel Blind Manifold Collider & Lobe-4/5 Thermo 65,536-World L4 Flight v19.4 CLI",
    )
    p_bt.add_argument(
        "--action",
        choices=["audit", "flight", "run-flight", "read-latest", "z3-gate", "z3-traps", "mutant-kill"],
        default="audit",
    )
    p_bt.add_argument("--profile", choices=["cpu-free", "gpu-l4"], default="cpu-free")
    p_bt.add_argument("--shape", choices=["cpu-free", "l4-4c16g", "l4-8c32g"], default="cpu-free")
    p_bt.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_bt.add_argument("--task-index", type=int, default=None)
    p_bt.add_argument("--task-count", "--tasks", dest="task_count", type=int, default=2)
    p_bt.add_argument("--timeout-s", type=float, default=900.0)
    p_bt.add_argument("--simulate-all-shards-locally", "--simulate-all-shards", dest="simulate_all_shards", action="store_true")
    p_bt.add_argument("--human-fiduciary-signoff", action="store_true")
    p_bt.add_argument("--persist-gcs", action="store_true")
    p_bt.add_argument("--use-jax-mjx", action="store_true")
    p_bt.add_argument("--write-docs", action="store_true")
    p_bt.add_argument("--run-id", type=str, default=None)
    p_bt.add_argument("--repo-root", type=str, default=None)
    p_bt.add_argument("--out", type=str, default=None)
    p_bt.add_argument("--json", action="store_true")

    p_ob = subs.add_parser(
        "obstruction-flight",
        help="Blind Obstruction Alchemy, Defect Cohomology & 65,536-World L4 Flight v20.0 CLI",
    )
    p_ob.add_argument(
        "--action",
        choices=["audit", "flight", "run-flight", "read-latest", "z3-gate", "z3-traps", "mutant-kill"],
        default="audit",
    )
    p_ob.add_argument("--profile", choices=["cpu-free", "gpu-l4"], default="cpu-free")
    p_ob.add_argument("--shape", choices=["cpu-free", "l4-4c16g", "l4-8c32g"], default="cpu-free")
    p_ob.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_ob.add_argument("--task-index", type=int, default=None)
    p_ob.add_argument("--task-count", "--tasks", dest="task_count", type=int, default=2)
    p_ob.add_argument("--timeout-s", type=float, default=900.0)
    p_ob.add_argument("--simulate-all-shards-locally", "--simulate-all-shards", dest="simulate_all_shards", action="store_true")
    p_ob.add_argument("--human-fiduciary-signoff", action="store_true")
    p_ob.add_argument("--persist-gcs", action="store_true")
    p_ob.add_argument("--use-jax-mjx", action="store_true")
    p_ob.add_argument("--write-docs", action="store_true")
    p_ob.add_argument("--run-id", type=str, default=None)
    p_ob.add_argument("--repo-root", type=str, default=None)
    p_ob.add_argument("--out", type=str, default=None)
    p_ob.add_argument("--json", action="store_true")

    p_rem = subs.add_parser(
        "nocturnal-rem",
        help="Zero-Hint Positivstellensatz, Artin Multiplier & Sustained <180m Ultradian NREM<->REM Mission v21.0 CLI",
    )
    p_rem.add_argument(
        "--action",
        choices=["audit", "z3-gate", "mutant-kill", "run", "status"],
        default="audit",
    )
    p_rem.add_argument("--profile", choices=["smoke", "sustained-rem", "full-180m"], default="smoke")
    p_rem.add_argument("--mission-id", type=str, default="NOCTURNAL-MISSION-REM-V210")
    p_rem.add_argument("--resume-mission-id", type=str, default=None)
    p_rem.add_argument("--cycles-per-invocation", type=int, default=8)
    p_rem.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_rem.add_argument("--target-active-s", type=float, default=None)
    p_rem.add_argument("--mission-budget-cap-usd", type=float, default=1.80)
    p_rem.add_argument("--wo-id", type=str, default="WO-DRM-039-NOCTURNAL-MISSION-REM-V210")
    p_rem.add_argument("--persist-gcs", action="store_true")
    p_rem.add_argument("--no-self-check", action="store_true")
    p_rem.add_argument("--write-docs", action="store_true")
    p_rem.add_argument("--repo-root", type=str, default=None)
    p_rem.add_argument("--out", type=str, default=None)
    p_rem.add_argument("--json", action="store_true")

    p_yh = subs.add_parser(
        "yearend-harvest",
        help="Year-End Exogenous Positivstellensatz, W4 Zhang Auto-Lock, 2,048-Task Seed Gym & W9 L4 Flight v21.1 CLI",
    )
    p_yh.add_argument(
        "--action",
        choices=["audit", "run", "read-latest", "sync-seed-gym", "z3-gate", "mutant-kill"],
        default="audit",
    )
    p_yh.add_argument("--bursts", type=int, default=2)
    p_yh.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_yh.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_yh.add_argument("--persist-gcs", action="store_true")
    p_yh.add_argument("--write-docs", action="store_true")
    p_yh.add_argument("--repo-root", type=str, default=None)
    p_yh.add_argument("--out", type=str, default=None)
    p_yh.add_argument("--json", action="store_true")

    p_sp = subs.add_parser(
        "self-play",
        help="Wave III Bicameral Alpha-Self-Play in P_perp, CONJ-AUTO-138..139, 16-Round A2A Duel & W10 L4 Arena v22.0 CLI",
    )
    p_sp.add_argument(
        "--action",
        choices=["audit", "ablation", "a2a-duel", "run", "run-l4", "read-latest", "z3-gate", "mutant-kill"],
        default="audit",
    )
    p_sp.add_argument("--bursts", type=int, default=2)
    p_sp.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_sp.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_sp.add_argument("--persist-gcs", action="store_true")
    p_sp.add_argument("--write-docs", action="store_true")
    p_sp.add_argument("--repo-root", type=str, default=None)
    p_sp.add_argument("--out", type=str, default=None)
    p_sp.add_argument("--json", action="store_true")

    p_c230 = subs.add_parser(
        "cathedral-v230",
        help="Cathedral Phase IV Stratified K0->S1 Autopoiesis, Hyperbolic-DenseAM, Sheaf H^1, Protentional PIN-04 & W11 L4 Arena v23.0 CLI",
    )
    p_c230.add_argument(
        "--action",
        choices=["audit", "run", "run-l4", "read-latest", "z3-gate", "mutant-kill"],
        default="audit",
    )
    p_c230.add_argument("--bursts", type=int, default=2)
    p_c230.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_c230.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_c230.add_argument("--persist-gcs", action="store_true")
    p_c230.add_argument("--write-docs", action="store_true")
    p_c230.add_argument("--repo-root", type=str, default=None)
    p_c230.add_argument("--out", type=str, default=None)
    p_c230.add_argument("--json", action="store_true")

    p_n231 = subs.add_parser(
        "nocturnal-v231",
        help="Nocturnal v23.1.0 Batch-4 Intra-Still Cohort, Cold-Start Reflex, S1 Sleep, W12 L4 Burst & Morning Postcard CLI",
    )
    p_n231.add_argument(
        "--action",
        choices=["audit", "run", "run-l4", "read-latest", "z3-gate", "mutant-kill", "postcard"],
        default="audit",
    )
    p_n231.add_argument("--bursts", type=int, default=1)
    p_n231.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_n231.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_n231.add_argument("--persist-gcs", action="store_true")
    p_n231.add_argument("--write-docs", action="store_true")
    p_n231.add_argument("--repo-root", type=str, default=None)
    p_n231.add_argument("--out", type=str, default=None)
    p_n231.add_argument("--json", action="store_true")

    p_e232 = subs.add_parser(
        "edges-v232",
        help="Edges v23.2.0 Regime-Gated 6/6 S1 Autopoiesis, Epoch-Cut MVCC, Binary-Slab Cold-Start & W13 L4 Arena CLI",
    )
    p_e232.add_argument(
        "--action",
        choices=["audit", "slab-bench", "read-latest-l4"],
        default="audit",
    )
    p_e232.add_argument("--repo-root", type=str, default=None)
    p_e232.add_argument("--write-docs", action="store_true")
    p_e232.add_argument("--persist-gcs", action="store_true")
    p_e232.add_argument("--out", type=str, default=None)
    p_e232.add_argument("--json", action="store_true")

    p_f240 = subs.add_parser(
        "frp-v240",
        help="Functorial Reconsolidation Pass v24.0.0 (FRP/1.0, CRUCIBLE/1.0, CONJ-AUTO-143..145 & W13-FRP L4 Arena) CLI",
    )
    p_f240.add_argument(
        "--action",
        choices=["audit", "verify-crucible", "run", "run-l4", "read-latest", "z3-gate", "mutant-kill"],
        default="audit",
    )
    p_f240.add_argument("--bursts", type=int, default=1)
    p_f240.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_f240.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_f240.add_argument("--persist-gcs", action="store_true")
    p_f240.add_argument("--write-docs", action="store_true")
    p_f240.add_argument("--repo-root", type=str, default=None)
    p_f240.add_argument("--out", type=str, default=None)
    p_f240.add_argument("--json", action="store_true")

    p_f241 = subs.add_parser(
        "frp11-v241",
        help="Anisotropic Functorial Reconsolidation Pass v24.1.0 (FRP/1.1, CRUCIBLE/1.1, M3 Spinal Tap, CONJ-AUTO-146..147 & W14 L4 Arena) CLI",
    )
    p_f241.add_argument(
        "--action",
        choices=["audit", "verify-crucible", "run", "run-l4", "read-latest", "z3-gate", "mutant-kill", "spinal-tap"],
        default="audit",
    )
    p_f241.add_argument("--bursts", type=int, default=1)
    p_f241.add_argument("--l4-burst-mode", choices=["local-sim", "cloud-run-l4"], default="local-sim")
    p_f241.add_argument("--scale", choices=["smoke", "production"], default="smoke")
    p_f241.add_argument("--persist-gcs", action="store_true")
    p_f241.add_argument("--write-docs", action="store_true")
    p_f241.add_argument("--repo-root", type=str, default=None)
    p_f241.add_argument("--out", type=str, default=None)
    p_f241.add_argument("--json", action="store_true")

    p_w5 = subs.add_parser(
        "wave5-v250",
        help="Wave V Sovereign Frontier v25.0.0 CLI (MOP_90..93, 300-basis collider, se(3)*, Multi-CCT, DIG, ActiveCausalScientist)",
    )
    p_w5.add_argument("--action", choices=["audit", "z3-gate", "mutant-kill", "w16-local-sim"], default="audit")
    p_w5.add_argument("--repo-root", type=str, default=None)
    p_w5.add_argument("--out", type=str, default=None)
    p_w5.add_argument("--json", action="store_true")

    p_a243 = subs.add_parser(
        "antigravity-v243",
        help="Native google-antigravity v0.1.24 3-layer harness, LiteRT Gemma 4, Plugin/SEP-1865 & 150th Theorem v24.3.0 CLI ($0.00 L4)",
    )
    p_a243.add_argument(
        "--action",
        choices=["audit", "z3-gate", "mutant-kill", "ville-trigger"],
        default="audit",
    )
    p_a243.add_argument("--repo-root", type=str, default=None)
    p_a243.add_argument("--out", type=str, default=None)
    p_a243.add_argument("--json", action="store_true")

    p_bq = subs.add_parser(
        "bq-observatory",
        help="Run BigQuery Public Scientific Datasets (1 TiB/mo Free Tier) Taint-3 Observatory v17.1 CLI",
    )
    p_bq.add_argument(
        "--action",
        choices=["audit", "dry-run", "discover"],
        default="audit",
        help="BigQuery public observatory action to execute",
    )
    p_bq.add_argument(
        "--preset",
        type=str,
        default="bq_public:noaa_gsod_gas_density",
        help="Target bq_public:* preset for discover action",
    )
    p_bq.add_argument(
        "--sql",
        type=str,
        default="SELECT stn, stp, temp FROM `bigquery-public-data.noaa_gsod.gsod2023` WHERE stp < 9999.9 LIMIT 48",
        help="Read-only bigquery-public-data.* SQL for dry-run pre-flight check",
    )
    p_bq.add_argument("--simulated-bytes", type=int, default=2_097_152, help="Simulated dry-run bytes estimate")
    p_bq.add_argument("--write-docs", action="store_true", help="Write optional docs if supported")
    p_bq.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_bq.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_bq.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_cap = subs.add_parser(
        "capsule",
        help="Run Content-Addressed OCI v1.1 + Iroh BLAKE3 Epistemic Capsule Federation & WebGPU v17.1 CLI",
    )
    p_cap.add_argument(
        "--action",
        choices=["audit", "pack", "verify", "challenge", "ingest-peer"],
        default="audit",
        help="Epistemic capsule action to execute",
    )
    p_cap.add_argument(
        "--kind",
        choices=["CONJECTURE_PROOF", "FISHER_TORTURE_CHALLENGE", "VOL2_COUNTEREXAMPLE_WITNESS"],
        default="CONJECTURE_PROOF",
        help="Epistemic capsule media kind for pack/challenge",
    )
    p_cap.add_argument("--capsule-id", type=str, default="CAP-V171-CLI", help="Capsule identifier")
    p_cap.add_argument("--capsule-dir", type=str, default=None, help="Target/source OCI v1.1 capsule directory")
    p_cap.add_argument("--write-docs", action="store_true", help="Write docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md")
    p_cap.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_cap.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_cap.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_noc = subs.add_parser(
        "nocturnal-odyssey",
        help="Run Project Dreamland v17.2 Nocturnal Odyssey (Acts I-IV, 7-Guardrail Cartography, Morning Postcard)",
    )
    p_noc.add_argument(
        "--action",
        choices=["audit", "run-adventure", "guardrails", "morning-postcard"],
        default="audit",
        help="Nocturnal Odyssey action to execute",
    )
    p_noc.add_argument("--branches", type=int, default=16, help="Parallel Fermionic DPP-MCTS branches (>= 16)")
    p_noc.add_argument("--use-jax", action="store_true", help="Use lazy JAX JIT/vmap backend for Act I")
    p_noc.add_argument("--write-docs", action="store_true", help="Write docs/dreamland/nocturnal/MORNING_ADVENTURE_POSTCARD_V172.md")
    p_noc.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_noc.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_noc.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_mar = subs.add_parser(
        "nocturnal-marathon",
        help="Run Project Dreamland v18.5.0 Wave-II 5-Stage Nocturnal Marathon & Direct Soak Reader (PLAN-94)",
    )
    p_mar.add_argument(
        "--action",
        choices=["run", "audit", "read-latest"],
        default="run",
        help="Marathon action to execute",
    )
    p_mar.add_argument(
        "--profile",
        choices=["smoke", "standard", "overnight"],
        default="standard",
        help="Bounded marathon execution profile",
    )
    p_mar.add_argument("--wo-id", type=str, default="WO-DRM-032-WAVE2-NOCTURNAL-MARATHON-COCKPIT-V185")
    p_mar.add_argument("--max-wall-minutes", type=float, default=None)
    p_mar.add_argument("--max-epochs", type=int, default=None)
    p_mar.add_argument("--fuzz-iterations-per-epoch", type=int, default=None)
    p_mar.add_argument("--persist-gcs", action="store_true", help="Flush real PTY ring and soak receipts to GCS")
    p_mar.add_argument("--sync-drive", action="store_true", help="Trigger title-resolved Drive cockpit feed sync")
    p_mar.add_argument("--write-docs", action="store_true", help="Write docs/dreamland/nocturnal/WAVE2_NOCTURNAL_MARATHON_POSTCARD.md")
    p_mar.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_mar.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_mar.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_ew = subs.add_parser(
        "edge-wake",
        help="Run Project Dreamland v17.2.1 Saboteur Edge-Wake Hardening & Mutant-Kill Audit",
    )
    p_ew.add_argument(
        "--action",
        choices=["audit", "saboteur-suite", "mutant-kill", "lane-b-loop"],
        default="audit",
        help="Edge-wake hardening action to execute",
    )
    p_ew.add_argument("--max-ticks", type=int, default=16, help="Bounded tick count for lane-b-loop")
    p_ew.add_argument("--interval-ms", type=int, default=25, help="Sleep interval in ms for lane-b-loop")
    p_ew.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_ew.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_ew.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_cw = subs.add_parser(
        "cockpit-wrap",
        help="Run a command wrapped in the scrubbed 64-line PTY CockpitFlightRecorder (v17.3.1, PLAN-85)",
    )
    p_cw.add_argument("--wo-id", type=str, default="INTERACTIVE", help="Active work-order ID label")
    p_cw.add_argument("--ring-path", type=str, default=None, help="Optional local PTY tail ring JSON path")
    p_cw.add_argument("--gcs", action="store_true", help="Also flush ring to dreamland/lab_nerve/pty_tail_ring.json on GCS")
    p_cw.add_argument("--bucket", type=str, default=None, help="Optional GCS bucket override")
    p_cw.add_argument("--min-flush-s", type=float, default=5.0, help="Minimum flush interval in seconds (>= 5.0)")
    p_cw.add_argument("--audit", action="store_true", help="Run v17.3.1 cockpit/witness mutant-kill audit")
    p_cw.add_argument("--tail", action="store_true", help="Read and emit current local/GCS PTY tail ring")
    p_cw.add_argument("--echo", action="store_true", help="Echo wrapped subprocess output to stdout")
    p_cw.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_cw.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_cw.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")
    p_cw.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to execute after '--'")

    p_wiz = subs.add_parser(
        "code-wizard",
        help="Run Code Wizard v17.4.0 polyglot transpiler, Z3 QF_BV gate, exotic engines, and A2A agent card (PLAN-86)",
    )
    p_wiz.add_argument(
        "--action",
        type=str,
        default="audit",
        choices=["audit", "transpile", "exotic-bench", "agent-card", "a2a-handshake", "phase3-audit"],
        help="Code Wizard / Phase III action to execute",
    )
    p_wiz.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_wiz.add_argument("--base-url", type=str, default="https://dream-mcp-cortex.local", help="Base URL for agent card")
    p_wiz.add_argument("--expr", type=str, default=None, help="Optional WIZ-IR/1.0 arithmetic expression")
    p_wiz.add_argument("--write-docs", action="store_true", help="Write CODEBASE_STANDARDS_AND_TRANSLATION_MATRIX.md")
    p_wiz.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_wiz.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_l4 = subs.add_parser(
        "lean4-kernel",
        help="Run Lean 4 Constructive Proof Kernel & PIN-05 audit/proofs (v18.0.0, PLAN-88)",
    )
    p_l4.add_argument(
        "--action",
        type=str,
        default="audit",
        choices=["audit", "prove-pin05"],
        help="Lean 4 kernel action to execute",
    )
    p_l4.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_l4.add_argument("--write-docs", action="store_true", help="Write LEAN4_PIN05_CONSTRUCTIVE_PROOFS.md")
    p_l4.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_l4.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_eg = subs.add_parser(
        "egraph",
        help="Run Egglog 4-sort equality-saturation canonicalizer & calc exporter (v18.1.0, PLAN-89)",
    )
    p_eg.add_argument(
        "--action",
        type=str,
        default="audit",
        choices=["audit", "canonicalize", "export-calc"],
        help="E-graph action to execute",
    )
    p_eg.add_argument("--expr", type=str, default="(a + b) * (a + b)", help="Expression to canonicalize/export")
    p_eg.add_argument("--sort", type=str, default="RATIONAL_ALG", help="E-graph sort")
    p_eg.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_eg.add_argument("--write-docs", action="store_true", help="Write EGGLOG_CANONICALIZER_AND_CALC_PROOFS.md")
    p_eg.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_eg.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_fc = subs.add_parser(
        "field-collider",
        help="Run Weak-Form PySINDy, U_95 Interval SMT & Active Tie-Breaker (v18.2.0, PLAN-90)",
    )
    p_fc.add_argument(
        "--action",
        type=str,
        default="audit",
        choices=["audit", "discover-weak", "verify-dreal", "tie-break"],
        help="Field collider action to execute",
    )
    p_fc.add_argument("--use-pysindy", action="store_true", help="Also run optional lazy PySINDy WeakPDELibrary probe")
    p_fc.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_fc.add_argument("--write-docs", action="store_true", help="Write DREAL_WEAK_PYSINDY_FIELD_PHYSICS.md")
    p_fc.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_fc.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")

    p_fpga = subs.add_parser(
        "fpga-wavefront",
        help="Run 160 MHz 16-ch FPGA Wavefront RTL compiler & Formal Z3/YoWASP BMC (v18.3.0, PLAN-91)",
    )
    p_fpga.add_argument(
        "--action",
        type=str,
        default="audit",
        choices=["audit", "synthesize", "formal-bmc"],
        help="FPGA wavefront action to execute",
    )
    p_fpga.add_argument("--use-yowasp", action="store_true", help="Run lazy YoWASP yowasp-yosys formal SMT2 + synth_ice40 probe")
    p_fpga.add_argument("--repo-root", type=str, default=None, help="Optional repository root path")
    p_fpga.add_argument("--write-docs", action="store_true", help="Write FPGA_NANOSECOND_WAVEFRONT_METROLOGY.md")
    p_fpga.add_argument("--out", type=str, default=None, help="Optional strict JSON output path")
    p_fpga.add_argument("--json", action="store_true", help="Print strict JSON output to stdout")
    return parser


def _run_v2_subcommand(argv: Sequence[str]) -> int:
    parser = _build_v2_parser()
    args = parser.parse_args(argv)

    fast_rc = _try_fast_cli_tx_hit(args)
    if fast_rc is not None:
        return fast_rc

    if args.command in {"incubate", "chronicles", "horizon", "interocept", "organogenesis", "maturate"}:
        from dreamland.bus_relay import hydrate_drp_frame_from_work_order
        from dreamland.daemon import IncubationDaemon

    if args.command == "incubate":
        if args.checkpoint and Path(args.checkpoint).exists():
            daemon = IncubationDaemon.load_checkpoint(args.checkpoint)
        elif args.wo_json:
            wo_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
            frame = hydrate_drp_frame_from_work_order(wo_doc)
            daemon = IncubationDaemon.from_drp_frame(frame.raw_frame, checkpoint_path=args.checkpoint, seed=args.seed)
        else:
            daemon = IncubationDaemon(checkpoint_path=args.checkpoint, seed=args.seed)
        packet = daemon.run_until_quiescent(max_ticks=args.max_ticks)
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            _print_awakening_report(packet)
        return 0

    if args.command == "chronicles":
        drp_raw: dict[str, Any] | None = None
        if args.wo_json:
            wo_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
            frame = hydrate_drp_frame_from_work_order(wo_doc)
            drp_raw = frame.raw_frame
        daemon = (
            IncubationDaemon.from_drp_frame(drp_raw, checkpoint_path=args.checkpoint, seed=args.seed)
            if drp_raw is not None
            else IncubationDaemon(checkpoint_path=args.checkpoint, seed=args.seed)
        )
        packet = daemon.run_chronicles_cycle(
            journals_dir=args.journals_dir,
            drp_frame=drp_raw,
            cycle_id=args.cycle_id,
            max_ticks=args.max_ticks,
        )
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            _print_chronicles_report(packet)
        return 0

    if args.command == "horizon":
        drp_raw_h: dict[str, Any] | None = None
        if args.wo_json:
            wo_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
            frame = hydrate_drp_frame_from_work_order(wo_doc)
            drp_raw_h = frame.raw_frame
        daemon = IncubationDaemon.boot_from_journals(
            args.journals_dir,
            checkpoint_path=args.checkpoint,
            seed=args.seed,
        )
        packet = daemon.run_self_horizon_cycle(
            journals_dir=args.journals_dir,
            drp_frame=drp_raw_h,
            cycle_id=args.cycle_id,
        )
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            _print_horizon_report(packet)
        return 0

    if args.command == "interocept":
        drp_raw_i: dict[str, Any] | None = None
        if args.wo_json:
            wo_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
            frame = hydrate_drp_frame_from_work_order(wo_doc)
            drp_raw_i = frame.raw_frame
        daemon = IncubationDaemon.boot_from_journals(
            args.journals_dir,
            checkpoint_path=args.checkpoint,
            seed=args.seed,
        )
        packet = daemon.run_interoceptive_cycle(
            journals_dir=args.journals_dir,
            drp_frame=drp_raw_i,
            cycle_id=args.cycle_id,
        )
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            _print_interoception_report(packet)
        return 0

    if args.command == "organogenesis":
        drp_raw_o: dict[str, Any] | None = None
        if args.wo_json:
            wo_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
            frame = hydrate_drp_frame_from_work_order(wo_doc)
            drp_raw_o = frame.raw_frame
        daemon = IncubationDaemon.boot_from_journals(
            args.journals_dir,
            checkpoint_path=args.checkpoint,
            seed=args.seed,
        )
        packet = daemon.run_organogenesis_cycle(
            journals_dir=args.journals_dir,
            drp_frame=drp_raw_o,
            artifacts_dir=args.artifacts_dir,
            cycle_id=args.cycle_id,
        )
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            _print_organogenesis_report(packet)
        return 0

    if args.command == "maturate":
        drp_raw_m: dict[str, Any] | None = None
        if args.wo_json:
            wo_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
            frame = hydrate_drp_frame_from_work_order(wo_doc)
            drp_raw_m = frame.raw_frame
        daemon = IncubationDaemon.boot_from_journals(
            args.journals_dir,
            checkpoint_path=args.checkpoint,
            seed=args.seed,
        )
        packet = daemon.run_maturation_cycle(
            journals_dir=args.journals_dir,
            drp_frame=drp_raw_m,
            artifacts_dir=args.artifacts_dir,
            cycle_id=args.cycle_id,
        )
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            _print_maturation_report(packet)
        return 0

    if args.command == "heartbeat":
        from dreamland.autonomy import FreeRunningAutonomyHarness
        from dreamland.journals import CognitiveJournalEngine

        prompt_doc: dict[str, Any] | None = None
        if args.wo_json:
            prompt_doc = strict_json_loads(Path(args.wo_json).read_text(encoding="utf-8"))
        wo_proto = ""
        if isinstance(prompt_doc, dict):
            payload_obj = prompt_doc.get("payload")
            if isinstance(payload_obj, dict) and isinstance(payload_obj.get("drp_frame"), dict):
                wo_proto = str(payload_obj["drp_frame"].get("protocol", ""))
            if not wo_proto:
                wo_proto = str(prompt_doc.get("protocol", ""))

        plan18_proposed = False
        plan25_proposed = False
        plan30_proposed = False
        plan35_proposed = False
        plan40_proposed = False
        plan46_proposed = False
        plan47_proposed = False
        j_path = Path(args.journals_dir)
        if (j_path / "chronicles_ledger.jsonl").exists():
            j_probe = CognitiveJournalEngine(j_path)
            for p in j_probe.get_horizon_plans():
                if p.plan_id == "PLAN-18_HIGHER_ORDER_3X3_HANKEL_CATALAN_FRONTIER" and p.status == "PROPOSED":
                    plan18_proposed = True
                if p.plan_id == "PLAN-25_FOURTH_ORDER_4X4_HANKEL_HYPERDETERMINANT_FRONTIER" and p.status == "PROPOSED":
                    plan25_proposed = True
                if p.plan_id == "PLAN-30_FIFTH_ORDER_5X5_HANKEL_CROSS_MODAL_ADHESION_FRONTIER" and p.status == "PROPOSED":
                    plan30_proposed = True
                if p.plan_id == "PLAN-35_SIXTH_ORDER_6X6_MULTIVARIATE_SPECTRAL_FRONTIER" and p.status == "PROPOSED":
                    plan35_proposed = True
                if p.plan_id == "PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK" and p.status == "PROPOSED":
                    plan40_proposed = True
                if p.plan_id == "PLAN-46_CONTINUOUS_MULTI_SESSION_SLEEP_DAEMON" and p.status == "PROPOSED":
                    plan46_proposed = True
                if p.plan_id == "PLAN-47_CONTINUOUS_CLOUD_HIPPOCAMPUS_RECURRENCE" and p.status == "PROPOSED":
                    plan47_proposed = True

        use_standalone_v90 = bool(
            args.standalone_v90
            or str(((prompt_doc or {}).get("payload") or {}).get("drp_frame", {}).get("execution_mode", "")).strip()
            == "sovereign_standalone_spinout_512_v90"
        )
        use_blind_assay = bool(not use_standalone_v90 and (
            args.blind_assay
            or wo_proto.startswith("DRP/5.0-FROZEN-BLIND-ASSAY")
            or (
                isinstance(prompt_doc, dict)
                and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                == "sovereign_frozen_kernel_blind_assay_v81"
            )
        )
        )
        use_proof_kernel = bool(
            not use_standalone_v90
            and not use_blind_assay
            and (
                args.proof_kernel
                or wo_proto.startswith("DRP/5.0-UNIVERSAL-PROOF-KERNEL")
                or (
                    isinstance(prompt_doc, dict)
                    and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                    == "sovereign_universal_proof_kernel_v80"
                )
            )
        )
        use_causal_replay = bool(
            not use_blind_assay
            and not use_proof_kernel
            and (
                args.causal_replay
                or wo_proto.startswith("DRP/5.0-CAUSAL-REPLAY")
                or (
                    isinstance(prompt_doc, dict)
                    and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                    == "sovereign_causal_replay_cave_wall_dock_v71"
                )
            )
        )
        use_microkernel = bool(
            not use_blind_assay
            and not use_proof_kernel
            and not use_causal_replay
            and (
                args.microkernel
                or wo_proto.startswith("DRP/5.0-COGNITIVE-MICROKERNEL")
                or (
                    isinstance(prompt_doc, dict)
                    and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                    == "sovereign_federated_microkernel_v70"
                )
            )
        )
        use_sovereign_play = bool(
            not use_blind_assay
            and not use_proof_kernel
            and not use_causal_replay
            and not use_microkernel
            and (
                args.sovereign_play
                or wo_proto.startswith("DRP/5.0-SOVEREIGN-PLAY")
                or (
                    isinstance(prompt_doc, dict)
                    and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                    == "sovereign_cross_domain_play_v61"
                )
            )
        )
        use_at_dream = bool(
            not use_blind_assay
            and not use_proof_kernel
            and not use_causal_replay
            and not use_microkernel
            and not use_sovereign_play
            and (
                args.at_dream
                or wo_proto.startswith("DRP/5.0-AT-DREAM")
                or (
                    isinstance(prompt_doc, dict)
                    and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                    == "sovereign_at_dream_mcp_v60"
                )
            )
        )
        use_hierarchical_mpc = bool(
            not use_blind_assay
            and not use_proof_kernel
            and not use_causal_replay
            and not use_microkernel
            and not use_sovereign_play
            and not use_at_dream
            and (
                args.hierarchical_mpc
                or wo_proto.startswith("DRP/5.0-HIERARCHICAL-MPC")
                or (
                    isinstance(prompt_doc, dict)
                    and str(((prompt_doc.get("payload") or {}).get("drp_frame") or {}).get("execution_mode", ""))
                    == "autonomous_hierarchical_mpc_v53"
                )
            )
        )
        use_regime_transfer = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and (
                args.regime_transfer
                or wo_proto.startswith("DRP/5.0-REGIME-TRANSFER")
            )
        )
        use_active_mpc = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and (
                args.active_mpc
                or wo_proto.startswith("DRP/5.0-ACTIVE-MPC")
            )
        )
        use_world_model = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and (
                args.world_model
                or wo_proto.startswith("DRP/5.0-PARADIGM-SHIFT")
            )
        )
        use_bus_watch = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and (
                args.bus_watch
                or wo_proto.startswith("DRP/5.0-LEASE-GATED-BUS-WATCH")
                or (
                    plan47_proposed
                    and not args.drp5
                    and not args.wake_transfer
                    and not args.hippocampus
                    and not args.bicameral
                    and not args.adhesion
                    and not args.recursive
                )
            )
        )
        use_drp5 = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and not use_bus_watch
            and (
                args.drp5
                or wo_proto.startswith("DRP/5.0")
                or (
                    plan46_proposed
                    and not args.wake_transfer
                    and not args.hippocampus
                    and not args.bicameral
                    and not args.adhesion
                    and not args.recursive
                )
            )
        )
        use_wake_transfer = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and not use_bus_watch
            and not use_drp5
            and (
                args.wake_transfer
                or wo_proto.startswith("DRP/4.1")
                or (
                    plan40_proposed
                    and not args.hippocampus
                    and not args.bicameral
                    and not args.adhesion
                    and not args.recursive
                )
            )
        )
        use_hippocampus = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and not use_bus_watch
            and not use_drp5
            and not use_wake_transfer
            and (
                args.hippocampus
                or wo_proto.startswith("DRP/4.0")
                or (plan35_proposed and not args.bicameral and not args.adhesion and not args.recursive)
            )
        )
        use_bicameral = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and not use_bus_watch
            and not use_drp5
            and not use_wake_transfer
            and not use_hippocampus
            and (
                args.bicameral
                or wo_proto.startswith("DRP/3.3")
                or (plan30_proposed and not args.adhesion and not args.recursive)
            )
        )
        use_adhesion = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and not use_bus_watch
            and not use_drp5
            and not use_wake_transfer
            and not use_hippocampus
            and not use_bicameral
            and (args.adhesion or wo_proto.startswith("DRP/3.2") or (plan25_proposed and not args.recursive))
        )
        use_recursive = bool(
            not use_at_dream
            and not use_hierarchical_mpc
            and not use_regime_transfer
            and not use_active_mpc
            and not use_world_model
            and not use_bus_watch
            and not use_drp5
            and not use_wake_transfer
            and not use_hippocampus
            and not use_bicameral
            and not use_adhesion
            and (args.recursive or wo_proto.startswith("DRP/3.1") or plan18_proposed)
        )
        if use_standalone_v90:
            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-028-PROJECT-DREAMLAND-STANDALONE-V90")
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            v90_res = FreeRunningAutonomyHarness().run_standalone_v90_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "isometric 512 cortical expansion 3D so(3) Cayley Rodrigues stereo parallax sovereign dream bus"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V9.0-STANDALONE-SPINOUT-512",
                seed=args.seed,
            )
            packet = v90_res["awakening_packet"]
        elif use_blind_assay:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-027-FROZEN-KERNEL-BLIND-ASSAY-BUS-V81")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V8.1-FROZEN-BLIND-ASSAY",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            ba_res = FreeRunningAutonomyHarness().run_blind_assay_v81_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "frozen kernel exogenous blind assay deep horizon 250 mirage noise abstention acceptance predicates"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V8.1-FROZEN-BLIND-ASSAY",
                seed=args.seed,
            )
            packet = ba_res["awakening_packet"]
        elif use_proof_kernel:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-026-UNIVERSAL-PROOF-KERNEL-V80")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            up_res = FreeRunningAutonomyHarness().run_universal_proof_v80_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "universal deductive proof qpoly residue split polyhedral smt beyond grid mirage spark closure horizon bel03"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL",
                seed=args.seed,
            )
            packet = up_res["awakening_packet"]
        elif use_causal_replay:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or ("WO-GRA-DRM-025-CAUSAL-REPLAY-" + "XR" + "EAL-DOCK-V71"))
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V7.1-CAUSAL-REPLAY",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            cr_res = FreeRunningAutonomyHarness().run_causal_replay_v71_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "cross surface causal replay two brain sync unified bel03 spark closure stereo imu cave wall dock"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V7.1-CAUSAL-REPLAY",
                seed=args.seed,
            )
            packet = cr_res["awakening_packet"]
        elif use_microkernel:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-024-FEDERATED-MVCC-MICROKERNEL-V70")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V7.0-COGNITIVE-MICROKERNEL",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            mk_res = FreeRunningAutonomyHarness().run_cognitive_microkernel_v70_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "federated mvcc microkernel rfc6902 disjoint rebase kleppmann fencing biba taint lattice"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V7.0-COGNITIVE-MICROKERNEL",
                seed=args.seed,
            )
            packet = mk_res["awakening_packet"]
        elif use_sovereign_play:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-023-CROSS-DOMAIN-FAULT-PLAY-V61")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V6.1-SOVEREIGN-PLAY",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            sp_res = FreeRunningAutonomyHarness().run_sovereign_play_v61_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "byzantine simultaneous sensor fault isolation cross-domain play overlay assimilation"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V6.1-SOVEREIGN-PLAY",
                seed=args.seed,
            )
            packet = sp_res["awakening_packet"]
        elif use_at_dream:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-022-AT-DREAM-SOVEREIGN-MCP-V60")
            cycle_id_hb = args.cycle_id or "CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP"
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=cycle_id_hb,
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            eff_wq = (
                args.wake_query
                if args.wake_query is not None
                else "sovereign four-gift continuity stereo flip risk live overlay crdt crucible"
            )
            eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0
            harness_hb = FreeRunningAutonomyHarness()
            packet = _cli_tx_cached_epoch(
                harness=harness_hb,
                method_tag="v60_cli",
                args=args,
                prompt_doc=prompt_doc,
                wo_id_hb=wo_id_hb,
                cycle_id=cycle_id_hb,
                eff_prior_cap=eff_prior_cap,
                eff_wq=eff_wq,
                eff_eh=eff_eh,
                runner=lambda: harness_hb.run_at_dream_v60_epoch(
                    journals_dir=args.journals_dir,
                    prompt_spec=prompt_doc,
                    wo_id=wo_id_hb,
                    sidecars_dir=args.sidecars_dir,
                    scorecard_path=args.scorecard_out,
                    prior_capsule_path=eff_prior_cap,
                    capsule_path=args.capsule_out,
                    brief_path=args.brief_out,
                    state_path=args.checkpoint,
                    heartbeat_writer=hb_writer,
                    wake_query=eff_wq,
                    elapsed_hours=eff_eh,
                    cycle_id=cycle_id_hb,
                    seed=args.seed,
                ),
            )
        elif use_hierarchical_mpc:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-021-HIERARCHICAL-HOMEOSTATIC-MPC-V53")
            cycle_id_hb = args.cycle_id or "CYCLE-V5.3-HIERARCHICAL-MPC"
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=cycle_id_hb,
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            eff_wq = (
                args.wake_query
                if args.wake_query is not None
                else "hierarchical two-timescale homeostatic mpc pomdp latent kalman observer pareto setpoint"
            )
            eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0
            harness_hb = FreeRunningAutonomyHarness()
            packet = _cli_tx_cached_epoch(
                harness=harness_hb,
                method_tag="v53_cli",
                args=args,
                prompt_doc=prompt_doc,
                wo_id_hb=wo_id_hb,
                cycle_id=cycle_id_hb,
                eff_prior_cap=eff_prior_cap,
                eff_wq=eff_wq,
                eff_eh=eff_eh,
                runner=lambda: harness_hb.run_hierarchical_mpc_v53_epoch(
                    journals_dir=args.journals_dir,
                    prompt_spec=prompt_doc,
                    wo_id=wo_id_hb,
                    sidecars_dir=args.sidecars_dir,
                    scorecard_path=args.scorecard_out,
                    reevaluation_path=args.reevaluation_out,
                    prior_capsule_path=eff_prior_cap,
                    capsule_path=args.capsule_out,
                    brief_path=args.brief_out,
                    state_path=args.checkpoint,
                    heartbeat_writer=hb_writer,
                    wake_query=eff_wq,
                    elapsed_hours=eff_eh,
                    cycle_id=cycle_id_hb,
                    seed=args.seed,
                ),
            )
        elif use_regime_transfer:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-020-DUAL-CONTROL-REGIME-V52")
            cycle_id_hb = args.cycle_id or "CYCLE-V5.2-REGIME-TRANSFER"
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=cycle_id_hb,
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            eff_wq = (
                args.wake_query
                if args.wake_query is not None
                else "multivariate cross-coupled dual-control mpc regime transfer non-stationary ttt"
            )
            eff_eh = float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0
            harness_hb = FreeRunningAutonomyHarness()
            packet = _cli_tx_cached_epoch(
                harness=harness_hb,
                method_tag="v52_cli",
                args=args,
                prompt_doc=prompt_doc,
                wo_id_hb=wo_id_hb,
                cycle_id=cycle_id_hb,
                eff_prior_cap=eff_prior_cap,
                eff_wq=eff_wq,
                eff_eh=eff_eh,
                runner=lambda: harness_hb.run_regime_transfer_v52_epoch(
                    journals_dir=args.journals_dir,
                    prompt_spec=prompt_doc,
                    wo_id=wo_id_hb,
                    sidecars_dir=args.sidecars_dir,
                    scorecard_path=args.scorecard_out,
                    reevaluation_path=args.reevaluation_out,
                    prior_capsule_path=eff_prior_cap,
                    capsule_path=args.capsule_out,
                    brief_path=args.brief_out,
                    state_path=args.checkpoint,
                    heartbeat_writer=hb_writer,
                    wake_query=eff_wq,
                    elapsed_hours=eff_eh,
                    cycle_id=cycle_id_hb,
                    seed=args.seed,
                ),
            )
        elif use_active_mpc:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-019-ACTIVE-MPC-NONLINEAR-V51")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V5.1-ACTIVE-MPC",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            am_res = FreeRunningAutonomyHarness().run_active_mpc_v51_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                reevaluation_path=args.reevaluation_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "active fisher mpc nonlinear saturation hinge branch entropy mutation oracle"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V5.1-ACTIVE-MPC",
                seed=args.seed,
            )
            packet = am_res["awakening_packet"]
        elif use_world_model:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-GRA-DRM-018-GRADIENT-WORLD-MODEL-V50")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V5.0-GRADIENT-WORLD-MODEL",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            wm_res = FreeRunningAutonomyHarness().run_world_model_v50_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                wo_id=wo_id_hb,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                reevaluation_path=args.reevaluation_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "continuous prequential silicon world model contrastive null space spectral innovation"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 0.0,
                cycle_id=args.cycle_id or "CYCLE-V5.0-GRADIENT-WORLD-MODEL",
                seed=args.seed,
            )
            packet = wm_res["awakening_packet"]
        elif use_bus_watch:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-LOCAL-DRP5-HEARTBEAT")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V4.3-LEASE-BUS-WATCH",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            packet = FreeRunningAutonomyHarness().run_lease_bus_watch_v43_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "tri-session semigroup associativity dissipative Liouville area lease"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 1.0,
                cycle_id=args.cycle_id or "CYCLE-V4.3-LEASE-BUS-WATCH",
                seed=args.seed,
            )
        elif use_drp5:
            from dreamland.bus_relay import ProgressHeartbeatWriter

            wo_id_hb = str((prompt_doc or {}).get("wo_id") or "WO-LOCAL-DRP5-HEARTBEAT")
            hb_writer = (
                ProgressHeartbeatWriter(
                    None,
                    wo_id=wo_id_hb,
                    cycle_id=args.cycle_id or "CYCLE-V4.2-DRP5-SIMD-MCP",
                    local_mirror_path=Path(args.sidecars_dir) / "latest_heartbeat.json",
                )
                if args.sidecars_dir
                else None
            )
            eff_prior_cap = args.prior_capsule or (
                "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json"
                if Path("docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json").exists()
                else None
            )
            packet = FreeRunningAutonomyHarness().run_drp5_v42_verification_epoch(
                journals_dir=args.journals_dir,
                prompt_spec=prompt_doc,
                sidecars_dir=args.sidecars_dir,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=eff_prior_cap,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                heartbeat_writer=hb_writer,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "multi-session Jacobian semigroup dissipative Liouville area scaling"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 1.0,
                cycle_id=args.cycle_id or "CYCLE-V4.2-DRP5-SIMD-MCP",
                seed=args.seed,
            )
        elif use_wake_transfer:
            packet = FreeRunningAutonomyHarness().run_wake_transfer_v41_epochs(
                journals_dir=args.journals_dir,
                epochs=int(args.epochs) if args.epochs is not None else 5,
                interval_ms=args.interval_ms,
                prompt_spec=prompt_doc,
                scorecard_path=args.scorecard_out,
                prior_capsule_path=args.prior_capsule,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                benchmark_path=args.benchmark_out,
                state_path=args.checkpoint,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "conservative dissipative dynamical Jacobian Lyapunov wake transfer silicon"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 6.0,
                cycle_id=args.cycle_id or "CYCLE-V4.1-WAKE-TRANSFER",
                seed=args.seed,
            )
        elif use_hippocampus:
            packet = FreeRunningAutonomyHarness().run_hippocampus_v40_epochs(
                journals_dir=args.journals_dir,
                epochs=int(args.epochs) if args.epochs is not None else 5,
                interval_ms=args.interval_ms,
                prompt_spec=prompt_doc,
                scorecard_path=args.scorecard_out,
                capsule_path=args.capsule_out,
                brief_path=args.brief_out,
                state_path=args.checkpoint,
                wake_query=(
                    args.wake_query
                    if args.wake_query is not None
                    else "6x6 multivariate symplectic phase conservation silicon cliffs"
                ),
                elapsed_hours=float(args.elapsed_hours) if args.elapsed_hours is not None else 6.0,
                cycle_id=args.cycle_id or "CYCLE-V4.0-HIPPOCAMPUS",
                seed=args.seed,
            )
        elif use_bicameral:
            eff_prior_sc = args.prior_scorecard or (
                "docs/dreamland/AUTONOMY_SCORECARD.md"
                if Path("docs/dreamland/AUTONOMY_SCORECARD.md").exists()
                else None
            )
            packet = FreeRunningAutonomyHarness().run_bicameral_v33_epochs(
                journals_dir=args.journals_dir,
                epochs=int(args.epochs) if args.epochs is not None else 5,
                interval_ms=args.interval_ms,
                prompt_spec=prompt_doc,
                scorecard_path=args.scorecard_out,
                prior_scorecard_path=eff_prior_sc,
                state_path=args.checkpoint,
                cycle_id=args.cycle_id or "CYCLE-V3.3-BICAMERAL-ISOMORPHISM",
                seed=args.seed,
            )
        elif use_adhesion:
            packet = FreeRunningAutonomyHarness().run_structural_adhesion_v32_epochs(
                journals_dir=args.journals_dir,
                epochs=int(args.epochs) if args.epochs is not None else 4,
                interval_ms=args.interval_ms,
                prompt_spec=prompt_doc,
                scorecard_path=args.scorecard_out,
                state_path=args.checkpoint,
                cycle_id=args.cycle_id or "CYCLE-V3.2-STRUCTURAL-ADHESION",
                seed=args.seed,
            )
        elif use_recursive:
            packet = FreeRunningAutonomyHarness().run_recursive_v31_epochs(
                journals_dir=args.journals_dir,
                epochs=int(args.epochs) if args.epochs is not None else 6,
                interval_ms=args.interval_ms,
                prompt_spec=prompt_doc,
                scorecard_path=args.scorecard_out,
                state_path=args.checkpoint,
                cycle_id=args.cycle_id or "CYCLE-V3.1-SECOND-EXPANSION",
                seed=args.seed,
            )
        else:
            packet = FreeRunningAutonomyHarness().run_free_epochs(
                journals_dir=args.journals_dir,
                epochs=int(args.epochs) if args.epochs is not None else 5,
                interval_ms=args.interval_ms,
                prompt_spec=prompt_doc,
                scorecard_path=args.scorecard_out,
                state_path=args.checkpoint,
                cycle_id=args.cycle_id or "CYCLE-V3.0-AUTONOMY",
                seed=args.seed,
            )
        if args.out:
            target = Path(args.out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if args.json:
            sys.stdout.write(json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n")
        elif use_standalone_v90:
            _print_standalone_v90_report(packet)
        elif use_blind_assay:
            _print_blind_assay_v81_report(packet)
        elif use_proof_kernel:
            _print_universal_proof_v80_report(packet)
        elif use_causal_replay:
            _print_causal_replay_v71_report(packet)
        elif use_microkernel:
            _print_microkernel_v70_report(packet)
        elif use_sovereign_play:
            _print_sovereign_play_v61_report(packet)
        elif use_at_dream:
            _print_at_dream_v60_report(packet)
        elif use_hierarchical_mpc:
            _print_hierarchical_mpc_v53_report(packet)
        elif use_regime_transfer:
            _print_regime_transfer_v52_report(packet)
        elif use_active_mpc:
            _print_active_mpc_v51_report(packet)
        elif use_world_model:
            _print_world_model_v50_report(packet)
        elif use_bus_watch:
            _print_lease_bus_watch_v43_report(packet)
        elif use_drp5:
            _print_drp5_v42_report(packet)
        elif use_wake_transfer:
            _print_autonomy_v41_report(packet)
        elif use_hippocampus:
            _print_autonomy_v40_report(packet)
        elif use_bicameral:
            _print_autonomy_v33_report(packet)
        elif use_adhesion:
            _print_autonomy_v32_report(packet)
        elif use_recursive:
            _print_autonomy_v31_report(packet)
        else:
            _print_autonomy_v3_report(packet)
        return 0

    if args.command == "bus-revoke":
        from dreamland.bus_watch import revoke_bus_lease

        receipt = revoke_bus_lease(
            reason=args.reason,
            manifest_path=args.manifest_out,
            revoke_sentinel_path=args.revoke_sentinel,
        )
        if args.json:
            sys.stdout.write(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            print("=" * 96)
            print(f"DREAMLAND BUS LEASE REVOKED | mode={receipt['mode']} | reason={receipt['reason']}")
            print(f"Sentinel: {receipt['sentinel_path']} | Manifest updated: {receipt['manifest_updated']}")
            print("=" * 96)
        return 0

    if args.command == "bus-watch":
        from dreamland.bus_relay import GcloudWorkOrderBusStore
        from dreamland.bus_watch import HumanExecutionLease, LeaseGatedBusWatcher

        lease = HumanExecutionLease.resume_or_grant(
            lease_minutes=args.lease_minutes,
            max_work_orders=args.max_work_orders,
            manifest_path=args.manifest_out,
            revoke_sentinel_path=args.revoke_sentinel,
            clear_prior_revoke=bool(args.clear_prior_revoke),
            force_new_lease=bool(args.new_lease),
        )
        store_kwargs: dict[str, Any] = {}
        if args.bucket:
            store_kwargs["bucket_name"] = args.bucket
        if args.project:
            store_kwargs["project"] = args.project
        watcher = LeaseGatedBusWatcher(
            GcloudWorkOrderBusStore(**store_kwargs),
            lease,
            journals_dir=args.journals_dir,
            sidecars_dir=args.sidecars_dir,
            agent_cmd=args.agent_cmd,
            per_order_timeout_s=args.per_order_timeout_s,
            poll_interval_s=args.poll_interval_s,
            run_live_pytest_gate=True,
            auto_commit=True,
        )
        report = watcher.run(max_polls=args.max_polls)
        if args.json:
            sys.stdout.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            print("=" * 96)
            print(
                f"DREAMLAND BUS WATCH COMPLETE | lease={report['lease']['lease_id']} "
                f"| status={report['lease']['status']} | halt={report['halt_reason']}"
            )
            print(
                f"Polls: {report['polls_executed']} | Completed: {report['completed_wo_ids']} "
                f"| Deferred DAG: {len(report['deferred_dag_events'])} "
                f"| Rogue blocked: {report['rogue_wo_blocked_count']} "
                f"| Idle recalibrations: {report['idle_recalibrations']} "
                f"| Post-chain idle: {report.get('post_chain_idle_state', 'STANDBY')}"
            )
            print("=" * 96)
        return 0

    if args.command == "recall":
        from dreamland.adhesion import AssociativeContextBridge
        from dreamland.journals import CognitiveJournalEngine

        query_text = str(args.query or "").strip()
        if args.plan_id:
            j_rec = CognitiveJournalEngine(args.journals_dir)
            matched = next((p for p in j_rec.get_horizon_plans() if p.plan_id == args.plan_id), None)
            if matched is not None:
                query_text = f"{query_text} {matched.plan_id} {matched.title} {matched.rationale}".strip()
            else:
                query_text = f"{query_text} {args.plan_id}".strip()
        bridge = AssociativeContextBridge.from_journals(args.journals_dir, seed=args.seed)
        res = bridge.recall(
            query_text or "structural adhesion hankel dodgson",
            top_k=args.top_k,
            hazard_threshold=args.hazard_threshold,
        )
        if args.json:
            sys.stdout.write(json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            print("=" * 96)
            print(f"DREAMLAND ASSOCIATIVE RECALL (d_in={res['d_in']}, rank={res['lora_rank']}, leak={res['core_subspace_leakage_l2']:.2e})")
            print(f"Query: {res['query']}")
            print("[TOP RESONANCES]")
            for hit in res["top_resonances"]:
                print(f"  * {hit['id']:<34} ({hit['kind']}) score={hit['resonance_score']:.4f} assoc={hit['assoc_rank_r_score']:.4f}")
            print("[SCAR-TISSUE HAZARDS]")
            for hz in res["scar_tissue_hazards"]:
                print(f"  ! {hz['scar_id']:<30} sim={hz['similarity']:.4f} | {hz['title']} | witness={hz['witness']}")
            print("=" * 96)
        return 0

    if args.command == "wake-brief":
        from dreamland.hippocampus import EpistemicHippocampusBridge
        from dreamland.wake_transfer import ChronosRecalibrationReflex

        bridge_wb = EpistemicHippocampusBridge.from_journals(args.journals_dir, seed=args.seed)
        prev_sha = args.prev_capsule_sha256
        overrides: dict[str, float] | None = None
        if args.recalibrate:
            recal = ChronosRecalibrationReflex().recalibrate(
                prior_capsule_path=args.prior_capsule or args.capsule_out,
                fallback_bridge=bridge_wb,
                seed=args.seed,
            )
            prev_sha = str(recal["report"]["prev_capsule_sha256"])
            overrides = dict(recal["posterior_sigma2_overrides"])
        capsule = bridge_wb.emit_wake_capsule(
            args.query,
            elapsed_hours=args.elapsed_hours,
            top_k=args.top_k,
            prev_capsule_sha256=prev_sha,
            posterior_sigma2_overrides=overrides,
            capsule_path=args.capsule_out,
            brief_path=args.brief_out,
        )
        if args.json:
            sys.stdout.write(json.dumps(capsule, indent=2, sort_keys=True, allow_nan=False) + "\n")
        else:
            sv = capsule["svd_core_telemetry"]
            print("=" * 96)
            print(f"DREAMLAND WAKE BRIEF ({capsule['schema']}) | sha256={capsule['capsule_sha256'][:16]}")
            print(
                f"SVD Core: d_in={sv['d_in']} | writes={sv['raw_writes_count']} -> eff_rank={sv['compressed_effective_rank']} "
                f"(-{sv['rank_reduction_pct']:.1f}%, core_drift={sv['core_drift_fro']:.2e}, leak={sv['core_subspace_leakage_l2']:.2e})"
            )
            print(f"Query: {capsule['query']} | elapsed_hours={capsule['elapsed_hours_since_calibration']}")
            print("[TOP SVD+TASTE ANALOGIES]")
            for a in capsule["taste_weighted_analogies"]:
                print(
                    f"  * {a['theorem_id']:<14} score={a['combined_wake_score']:.4f} "
                    f"taste={a['epistemic_taste_score']:.4f} d_r={a['delta_r_svd']:.4f} | {a['concept_level_expr']}"
                )
            print("[ACTIVE META-OPERATORS]")
            for op in capsule["applicable_meta_operators"]:
                print(f"  * {op['operator_id']:<38} gen={op['generation']} score={op['resonance_score']:.4f}")
            print("[SCAR-TISSUE TRAPS]")
            for sc in capsule["scar_tissue_traps_to_avoid"]:
                print(f"  ! {sc['scar_id']:<34} sim={sc['similarity']:.4f} | witness={sc['witness']}")
            print("[CHRONOS OU INTERVALS]")
            for ch in capsule["chronos_belief_uncertainty_intervals"]:
                print(
                    f"  ~ {ch['belief_id']:<34} sigma2={ch['sigma2_at_wake']:.6f} "
                    f"+/-{ch['ci95_half_width']:.6f} recal={ch['recalibration_recommended']}"
                )
            print("=" * 96)
        return 0

    if args.command == "dock-xreal":
        from dreamland.xreal_aura_dock import XRealAuraDock

        act_map = {
            "audit": "AUDIT_BUNDLE_PROFILES",
            "probe": "PROBE_ADB_USB",
            "selftest": "SYNTHETIC_STEREO_CALIBRATION",
            "dropzone-audit": "DROPZONE_READINESS_AUDIT",
            "ingest-dropzone": "INGEST_DROPZONE",
            "pin01-audit": "PIN01_ASSAY_AUDIT",
            "handheld-audit": "HANDHELD_CALIBRATOR_AUDIT",
            "lane-b-audit": "LANE_B_USB_AUDIT",
        }
        chosen_action = str(args.action)
        if args.ingest_dropzone and chosen_action == "selftest":
            chosen_action = "ingest-dropzone"
        res_xreal = XRealAuraDock().dispatch(
            action=act_map[chosen_action],
            profile=args.profile,
            seed=int(args.seed),
            dropzone_path=args.ingest_dropzone,
            out_capsule_dir=args.capsule_out,
            repo_root=args.repo_root,
        )
        rendered = json.dumps(res_xreal, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND XREAL DOCK ({res_xreal['action']}) | 3-profile={res_xreal.get('xreal_3profile_dock_verified')} "
                f"| usb_attached={res_xreal.get('physical_xreal_usb_attached')} | plan59={res_xreal.get('plan59_status')}"
            )
            if "zncc_subpixel_telemetry" in res_xreal:
                zt = res_xreal["zncc_subpixel_telemetry"]
                pc = res_xreal["pareto_calibration"]
                print(
                    f"  ZNCC subpixel RMSE={zt['subpixel_disparity_rmse_px']:.4f}px (int={zt['integer_disparity_rmse_px']:.4f}px) "
                    f"| Pareto={pc['discovered_equation']!r} | Z3={pc['z3_triangulation_status']}"
                )
            elif "oof_calibration_summary" in res_xreal:
                oof = res_xreal["oof_calibration_summary"]
                print(
                    f"  Dropzone v17.3 | ok={res_xreal.get('ok')} | traps={res_xreal.get('z3_dropzone_sabotage_traps_caught')} "
                    f"| mutant_kill={res_xreal.get('dropzone_mutant_kill_ratio')} "
                    f"| mirage_err_mm={oof.get('mirage_max_abs_err_mm')} -> comp_err_mm={oof.get('compensated_max_abs_err_mm')}"
                )
            elif "provenance_status" in res_xreal:
                print(
                    f"  Dropzone ingest | ok={res_xreal.get('ok')} | provenance={res_xreal.get('provenance_status')} "
                    f"| conj116_unminted={res_xreal.get('conj_auto_116_reserved_unminted')}"
                )
            print("=" * 96)
        return 0

    if args.command == "daydream":
        from dreamland.daydream_engine import AutonomousDaydreamEngine

        res_dd = AutonomousDaydreamEngine(seed=int(args.seed)).run_standalone_episode(
            persist_overlay=bool(args.persist_overlay),
        )
        rendered = json.dumps(res_dd, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND DAYDREAM v15.0 | agenda={res_dd['agenda_origin']} | ENR={res_dd['ENR']:.4f} "
                f"| SAR={res_dd['SAR']:.4f} | proved={res_dd['daydream_theorem_ids']} "
                f"| min_taste={res_dd['min_taste_score']:.4f} | spurious={res_dd['spurious_noise_laws_admitted']} "
                f"| halt={res_dd['homeostatic_halt']['final_state']}"
            )
            print("=" * 96)
        return 0

    if args.command == "fab-drc":
        from dreamland.fab_compiler_drc import verify_fab_artifacts_on_disk

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        res_fab = verify_fab_artifacts_on_disk(root)
        rendered = json.dumps(res_fab, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            g_rep = res_fab.get("gerber_report") or {}
            drc = g_rep.get("drc") if isinstance(g_rep.get("drc"), dict) else g_rep
            print("=" * 96)
            print(
                f"DREAMLAND FAB DRC v15.1 | ok={res_fab['ok']} | gerber={res_fab['gerber_zip_drc_and_creepage_verified']} "
                f"(creepage={float(drc.get('min_galvanic_creepage_mm', 0.0)):.2f}mm, clearance={float(drc.get('min_trace_clearance_mm', 0.0)):.2f}mm) "
                f"| stl={res_fab['stl_meshes_watertight_manifold_verified']} | udev={res_fab['xreal_udev_rules_verified']}"
            )
            print("=" * 96)
        return 0 if res_fab["ok"] else 1

    if args.command == "agy-dispatch":
        from dreamland.agy_dispatcher import run_cli_from_args

        return run_cli_from_args(args)

    if args.command == "hil-rehearsal":
        from dreamland.hil_digital_twin_v160 import DrpHilBenchDigitalTwinV160

        res_hil = DrpHilBenchDigitalTwinV160(
            seed=int(args.seed),
            max_epochs=int(args.max_epochs),
        ).run_standalone_summary()
        rendered = json.dumps(res_hil, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            tw = res_hil["bounded_tw1_report"]
            print("=" * 96)
            print(
                f"DREAMLAND HIL DIGITAL TWIN v16.0 | epochs={tw['epochs_executed']}/{tw['max_epochs_cap']} "
                f"| halt={tw['final_state']} | proved={res_hil['hil_theorem_ids']} "
                f"| min_taste={res_hil['min_taste_score']:.4f} | spurious={res_hil['spurious_noise_laws_admitted']} "
                f"| xreal_usb={res_hil['physical_xreal_usb_attached']} | plan59={res_hil['plan59_status']}"
            )
            print("=" * 96)
        return 0

    if args.command == "quartermaster":
        from dreamland.quartermaster import (
            build_hw02d_5mic_closure_cart_dossier,
            build_hw03_pendulum_and_bench_supply_dossier,
            build_master_consolidated_bench_cart,
            run_jrn0054_sabotage_suite,
            run_quartermaster_v162_verification_suite,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        target_map = {
            "hw02d": "hw02d-dossier",
            "hw03": "hw03-dossier",
            "master": "master-cart",
            "audit": "audit",
        }
        effective_action = target_map[args.target] if getattr(args, "target", None) else args.action
        if effective_action == "sabotage-suite":
            res_qm: dict[str, Any] = run_jrn0054_sabotage_suite()
        elif effective_action == "hw02d-dossier":
            d_out = build_hw02d_5mic_closure_cart_dossier(
                write_artifacts=bool(args.write_dossier),
                repo_root=root,
            )
            res_qm = {k: v for k, v in d_out.items() if k != "markdown"}
        elif effective_action == "hw03-dossier":
            d_out = build_hw03_pendulum_and_bench_supply_dossier(
                write_artifacts=bool(args.write_dossier),
                repo_root=root,
            )
            res_qm = {k: v for k, v in d_out.items() if k != "markdown"}
        elif effective_action == "master-cart":
            d_out = build_master_consolidated_bench_cart(
                write_artifacts=bool(args.write_dossier),
                repo_root=root,
            )
            res_qm = {k: v for k, v in d_out.items() if k != "markdown"}
        else:
            res_qm = run_quartermaster_v162_verification_suite(
                repo_root=root,
                write_dossier=bool(args.write_dossier),
            )
        rendered = json.dumps(res_qm, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND QUARTERMASTER v16.2 | action={effective_action} | ok={res_qm.get('ok')} "
                f"| traps_caught={res_qm.get('jrn0054_sabotage_traps_caught')} "
                f"| actual_spend={res_qm.get('actual_spend_executed_usd', 0.0):.2f} USD "
                f"| auto_checkout={res_qm.get('auto_checkout_permitted', False)}"
            )
            print("=" * 96)
        return 0 if res_qm.get("ok") else 1

    if args.command == "pmel":
        from dreamland.pmel_metrology import (
            Z3FirstPowerInterlockGate,
            certify_three_rig_gum_budgets,
            render_xreal_day1_flight_plan_md,
            run_pmel_v163_audit,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        pmel_act = str(args.action or "audit").strip().lower()
        if pmel_act == "gum":
            if not args.write_docs:
                gum_res = run_pmel_v163_audit(repo_root=root, write_docs=False)["gum_budgets"]
            else:
                gum_res = certify_three_rig_gum_budgets()
            res_pmel: dict[str, Any] = {
                "ok": bool(
                    gum_res["iso_gum_uncertainty_engine_verified"]
                    and gum_res["asme_guardband_abstention_verified"]
                ),
                "action": "gum",
                **gum_res,
            }
        elif pmel_act == "first-power":
            if not args.write_docs:
                fp_res = run_pmel_v163_audit(repo_root=root, write_docs=False)["first_power_interlock"]
            else:
                fp_res = Z3FirstPowerInterlockGate().run_first_power_hazard_suite()
            res_pmel = {
                "ok": bool(fp_res["z3_first_power_interlock_verified"]),
                "action": "first-power",
                **fp_res,
            }
        elif pmel_act == "xreal-flight-plan":
            full_pmel = run_pmel_v163_audit(repo_root=root, write_docs=bool(args.write_docs))
            flight_md = render_xreal_day1_flight_plan_md(
                full_pmel["gum_budgets"],
                full_pmel["first_power_interlock"],
            )
            res_pmel = {
                "ok": bool(full_pmel["ok"]),
                "action": "xreal-flight-plan",
                "xreal_day1_flight_plan_generated": bool(full_pmel["xreal_day1_flight_plan_generated"]),
                "plan_59_status": "QUARANTINED_EMPIRICAL",
                "physical_xreal_usb_attached": False,
                "conj_auto_116_reserved_unminted": True,
                "rig1_xreal_mg62781": full_pmel["gum_budgets"]["rig1_xreal_mg62781"],
                "flight_plan_path": full_pmel["docs"]["xreal_day1_flight_plan_rel"],
                "flight_plan_markdown": flight_md,
            }
        else:
            res_pmel = run_pmel_v163_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_pmel["action"] = "audit"
        rendered = json.dumps(res_pmel, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND PMEL METROLOGY v16.3 | action={pmel_act} | ok={res_pmel.get('ok')} "
                f"| gum={res_pmel.get('iso_gum_uncertainty_engine_verified')} "
                f"| guardband={res_pmel.get('asme_guardband_abstention_verified')} "
                f"| z3_interlock={res_pmel.get('z3_first_power_interlock_verified')} "
                f"| hazards_caught={res_pmel.get('first_power_hazards_caught')}"
            )
            print("=" * 96)
        return 0 if res_pmel.get("ok") else 1

    if args.command == "dreamstem":
        from dreamland.dreamstem import (
            CorticalHabituationDownlink,
            Z3HabituationSafetyGate,
            build_canonical_conj106_habituation_spec,
            run_dreamstem_v164_audit,
            simulate_dreamstem_four_epoch_lifecycle,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        ds_act = str(args.action or "audit").strip().lower()
        if ds_act == "simulate-lifecycle":
            if not args.write_docs:
                lc_res = run_dreamstem_v164_audit(repo_root=root, write_docs=False)["lifecycle_audit"]
            else:
                lc_res = simulate_dreamstem_four_epoch_lifecycle()
            res_ds: dict[str, Any] = {
                "ok": bool(lc_res["ok"]),
                "action": "simulate-lifecycle",
                **lc_res,
            }
        elif ds_act == "compile-downlink":
            if not args.write_docs:
                full_ds = run_dreamstem_v164_audit(repo_root=root, write_docs=False)
                dl = full_ds["canonical_downlink"]
                sab = full_ds["habituation_sabotage_audit"]
            else:
                gate = Z3HabituationSafetyGate()
                dl = CorticalHabituationDownlink(safety_gate=gate).compile_downlink(
                    build_canonical_conj106_habituation_spec(epoch_generation=1),
                    last_epoch_generation=0,
                )
                sab = gate.run_habituation_sabotage_suite()
            res_ds = {
                "ok": bool(dl["ok"] and sab["ok"]),
                "action": "compile-downlink",
                "downlink": dl,
                "habituation_sabotage_audit": sab,
                "habituation_sabotage_traps_caught": int(sab["habituation_sabotage_traps_caught"]),
                "actual_spend_executed_usd": 0.0,
            }
        else:
            res_ds = run_dreamstem_v164_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_ds["action"] = "audit"
        rendered = json.dumps(res_ds, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND DREAMSTEM v16.4 | action={ds_act} | ok={res_ds.get('ok')} "
                f"| ring30s={res_ds.get('causal_ring_30s_horizon_verified')} "
                f"| gum_ville={res_ds.get('gum_ville_wake_gate_verified')} "
                f"| traps={res_ds.get('habituation_sabotage_traps_caught')}"
            )
            print("=" * 96)
        return 0 if res_ds.get("ok") else 1

    if args.command == "fractal-memory":
        from dreamland.fractal_cls_memory import run_fractal_cls_v165_audit

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        fm_act = str(args.action or "audit").strip().lower()
        full_fm = run_fractal_cls_v165_audit(repo_root=root, write_docs=bool(args.write_docs))
        if fm_act == "simulate-cls":
            m0m1 = full_fm["m0_to_m1_audit"]
            gum_d = full_fm["scale_breaking_gum_and_drift_audit"]
            res_fm: dict[str, Any] = {
                "ok": bool(
                    m0m1["haar_parseval_energy_conserved"]
                    and m0m1["m0_to_m1_eviction_cascade_verified"]
                    and gum_d["slow_multihour_drift_captured"]
                    and gum_d["scale_breaking_gum_floor_verified"]
                    and gum_d["episodic_furnace_suppression_verified"]
                ),
                "action": "simulate-cls",
                "haar_parseval_energy_conserved": bool(m0m1["haar_parseval_energy_conserved"]),
                "m0_to_m1_eviction_cascade_verified": bool(m0m1["m0_to_m1_eviction_cascade_verified"]),
                "slow_multihour_drift_captured": bool(gum_d["slow_multihour_drift_captured"]),
                "scale_breaking_gum_floor_verified": bool(gum_d["scale_breaking_gum_floor_verified"]),
                "episodic_furnace_suppression_verified": bool(gum_d["episodic_furnace_suppression_verified"]),
                "actual_spend_executed_usd": 0.0,
                "m0_to_m1_audit": m0m1,
                "scale_breaking_gum_and_drift_audit": gum_d,
            }
        elif fm_act == "renormalize-sleep":
            rg_hab = full_fm["rg_sleep_and_habituation_audit"]
            sab = full_fm["cls_sabotage_audit"]
            res_fm = {
                "ok": bool(rg_hab["ok"] and sab["ok"]),
                "action": "renormalize-sleep",
                "rg_sleep_zero_scar_forgetting_verified": bool(rg_hab["rg_sleep_zero_scar_forgetting_verified"]),
                "multiscale_habituation_verified": bool(rg_hab["multiscale_habituation_verified"]),
                "cls_sabotage_traps_caught": int(sab["cls_sabotage_traps_caught"]),
                "cls_sabotage_traps_total": int(sab["cls_sabotage_traps_total"]),
                "z3_python_parity_100pct": bool(sab["z3_python_parity_100pct"]),
                "actual_spend_executed_usd": 0.0,
                "rg_sleep_and_habituation_audit": rg_hab,
                "cls_sabotage_audit": sab,
            }
        else:
            res_fm = full_fm
            res_fm["action"] = "audit"
        rendered = json.dumps(res_fm, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND FRACTAL CLS v16.5 | action={fm_act} | ok={res_fm.get('ok')} "
                f"| parseval={res_fm.get('haar_parseval_energy_conserved')} "
                f"| gum_floor={res_fm.get('scale_breaking_gum_floor_verified')} "
                f"| rg_sleep={res_fm.get('rg_sleep_zero_scar_forgetting_verified')} "
                f"| traps={res_fm.get('cls_sabotage_traps_caught')}"
            )
            print("=" * 96)
        return 0 if res_fm.get("ok") else 1

    if args.command == "mjx-twin":
        from dreamland.mjx_digital_twin import (
            run_mjx_twin_v170_audit,
            simulate_hw03_mjx_or_symplectic_batch,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        mjx_act = str(args.action or "audit").strip().lower()
        if mjx_act == "simulate-vmap":
            res_mjx = simulate_hw03_mjx_or_symplectic_batch(
                repo_root=root,
                num_envs=max(32, int(args.num_envs)),
                steps=int(args.steps),
                use_jax_mjx=bool(args.use_jax_mjx),
            )
            res_mjx["action"] = "simulate-vmap"
        else:
            res_mjx = run_mjx_twin_v170_audit(
                repo_root=root,
                include_live_jax_vmap=bool(args.use_jax_mjx),
                num_envs=max(32, int(args.num_envs)),
                steps=int(args.steps),
                write_docs=bool(args.write_docs),
            )
            res_mjx["action"] = "audit"
        rendered = json.dumps(res_mjx, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND MJX DIGITAL TWIN v17.0 | action={mjx_act} | ok={res_mjx.get('ok')} "
                f"| closure={res_mjx.get('mjcf_stl_inertia_closure_verified')} "
                f"| vmap={res_mjx.get('jax_mjx_vmap_batch_verified')} "
                f"| envs={res_mjx.get('mjx_parallel_envs_tested')}"
            )
            print("=" * 96)
        return 0 if res_mjx.get("ok") else 1

    if args.command == "sleep-job":
        import os

        from dreamland.mjx_digital_twin import simulate_hw03_mjx_or_symplectic_batch
        from dreamland.pubsub_sleep_jobs import (
            Z3SleepJobFiduciaryGate,
            run_pubsub_l4_v170_audit,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        sj_act = str(args.action or "audit").strip().lower()
        profile = str(getattr(args, "profile", "cpu-free") or "cpu-free").strip().lower()
        if sj_act == "dry-run-plan":
            allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
            is_l4 = profile == "gpu-l4"
            gate_cfg = {
                "gpu_count": 1 if is_l4 else 0,
                "cpu_vcpu": 4 if is_l4 else 2,
                "memory_gib": 16 if is_l4 else 2,
                "gpu_zonal_redundancy_disabled": 1,
                "max_retries": 0,
                "min_instances": 0,
                "task_timeout_s": 900,
                "human_fiduciary_signoff": 1,
                "allow_paid_l4_lease": 1 if (is_l4 and allow_l4) else 0,
                "u_max_milli": 650,
                "omega_max_milli": 18000,
                "deadman_ms": 100,
                "event_generation": 1798420196363485,
                "last_processed_generation": 1798417901193431,
                "inbound_ports_opened": 0,
                "pubsub_monthly_bytes": 1_048_576,
                "mint_conj_auto_116": 0,
                "physical_xreal_usb_attached": 0,
            }
            gate_verdict = Z3SleepJobFiduciaryGate().verify_state(gate_cfg, use_z3=True)
            audit_ref = run_pubsub_l4_v170_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_sj: dict[str, Any] = {
                "ok": bool(audit_ref["ok"]),
                "action": "dry-run-plan",
                "profile": profile,
                "execution_permitted_now": bool(gate_verdict["safe"]),
                "fiduciary_gate_verdict": gate_verdict,
                "human_fiduciary_signoff_required": True,
                "auto_checkout_permitted": False,
                "actual_spend_executed_usd": 0.0,
                "self_requeue_work_orders_published": 0,
                "l4_cloud_run_job_manifest_verified": bool(audit_ref["l4_cloud_run_job_manifest_verified"]),
                "pubsub_streaming_pull_fallback_verified": bool(audit_ref["pubsub_streaming_pull_fallback_verified"]),
                "fiduciary_sabotage_traps_caught": int(audit_ref["fiduciary_sabotage_traps_caught"]),
            }
        elif sj_act == "run-batch":
            audit_ref = run_pubsub_l4_v170_audit(repo_root=root, write_docs=bool(args.write_docs))
            sim_ref = simulate_hw03_mjx_or_symplectic_batch(
                repo_root=root,
                num_envs=max(32, int(args.num_envs)),
                steps=160,
                use_jax_mjx=bool(args.use_jax_mjx),
            )
            res_sj = {
                "ok": bool(audit_ref["ok"] and sim_ref["ok"]),
                "action": "run-batch",
                "profile": profile,
                "local_batch_only": True,
                "human_fiduciary_signoff_required": True,
                "actual_spend_executed_usd": 0.0,
                "self_requeue_work_orders_published": 0,
                "simulation": sim_ref,
                "audit": audit_ref,
            }
        elif sj_act == "tier2-audit":
            from dreamland.l4_gpu_runner import run_tier2_l4_v190_audit

            res_sj = run_tier2_l4_v190_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_sj["action"] = "tier2-audit"
            res_sj["profile"] = profile
        elif sj_act in {"budget-audit", "read-latest-l4-job", "run-tier2-burst", "run-year-end-soak", "read-latest-year-end-soak", "run-exo-astro-flight", "read-latest-exo-astro-flight", "run-blind-thermo-flight", "read-latest-blind-thermo-flight", "run-obstruction-flight", "read-latest-obstruction-flight", "run-rem-burst", "read-latest-rem-mission", "run-w9-harvest-burst", "read-latest-yearend-harvest", "run-w10-self-play-burst", "read-latest-self-play-l4", "run-w11-cathedral-burst", "read-latest-cathedral-v230-l4", "run-w12-nocturnal-burst", "read-latest-nocturnal-v231-l4", "run-w13-edges-burst", "read-latest-edges-v232-l4", "run-w13-frp-burst", "read-latest-frp-v240-l4", "run-w14-frp11-burst", "read-latest-frp11-v241-l4", "run-w15-connectivity-burst", "read-latest-connectivity-v242-l4", "run-w16-wave5-burst", "read-latest-wave5-v250-l4"}:
            import shutil

            def _resolve_tier2_store(persist_gcs: bool) -> Any:
                from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore

                if not persist_gcs:
                    return DreamScopedStore(InMemoryGcsStore())
                bucket = (
                    os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip()
                    or "goldrater-aurora-artifacts"
                )
                if shutil.which("gcloud") and (
                    os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                    or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
                ):
                    from dreamland.bus_relay import GcloudWorkOrderBusStore

                    return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket, project_id="goldrater-web"))
                return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

            if sj_act == "budget-audit":
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = Tier2L4BudgetGovernor(store=eff_store).summarize_month()
                res_sj["action"] = "budget-audit"
            elif sj_act == "read-latest-wave5-v250-l4":
                from dreamland.l4_gpu_runner import read_latest_wave5_v250_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_wave5_v250_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-wave5-v250-l4"
            elif sj_act == "run-w16-wave5-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_wave5_v250_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w16-wave5-burst"
            elif sj_act == "read-latest-connectivity-v242-l4":
                from dreamland.l4_gpu_runner import read_latest_connectivity_v242_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_connectivity_v242_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-connectivity-v242-l4"
            elif sj_act == "run-w15-connectivity-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_connectivity_v242_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w15-connectivity-burst"
            elif sj_act == "read-latest-frp11-v241-l4":
                from dreamland.l4_gpu_runner import read_latest_frp11_v241_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_frp11_v241_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-frp11-v241-l4"
            elif sj_act == "run-w14-frp11-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_frp11_v241_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w14-frp11-burst"
            elif sj_act == "read-latest-frp-v240-l4":
                from dreamland.l4_gpu_runner import read_latest_frp_v240_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_frp_v240_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-frp-v240-l4"
            elif sj_act == "run-w13-frp-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_frp_v240_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w13-frp-burst"
            elif sj_act == "read-latest-edges-v232-l4":
                from dreamland.l4_gpu_runner import read_latest_edges_v232_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_edges_v232_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-edges-v232-l4"
            elif sj_act == "run-w13-edges-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_edges_v232_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w13-edges-burst"
            elif sj_act == "read-latest-nocturnal-v231-l4":
                from dreamland.l4_gpu_runner import read_latest_nocturnal_v231_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_nocturnal_v231_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-nocturnal-v231-l4"
            elif sj_act == "run-w12-nocturnal-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_nocturnal_v231_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w12-nocturnal-burst"
            elif sj_act == "read-latest-cathedral-v230-l4":
                from dreamland.l4_gpu_runner import read_latest_cathedral_autopoiesis_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_cathedral_autopoiesis_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-cathedral-v230-l4"
            elif sj_act == "run-w11-cathedral-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_cathedral_v230_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w11-cathedral-burst"
            elif sj_act == "read-latest-self-play-l4":
                from dreamland.l4_gpu_runner import read_latest_bicameral_self_play_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_bicameral_self_play_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-self-play-l4"
            elif sj_act == "run-w10-self-play-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_bicameral_self_play_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w10-self-play-burst"
            elif sj_act == "read-latest-l4-job":
                from dreamland.l4_gpu_runner import read_latest_l4_sleep_job_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_l4_sleep_job_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-l4-job"
            elif sj_act == "read-latest-year-end-soak":
                from dreamland.l4_gpu_runner import read_latest_year_end_l4_soak_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_year_end_l4_soak_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-year-end-soak"
            elif sj_act == "read-latest-exo-astro-flight":
                from dreamland.l4_gpu_runner import read_latest_exo_astro_l4_flight_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_exo_astro_l4_flight_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-exo-astro-flight"
            elif sj_act == "read-latest-blind-thermo-flight":
                from dreamland.l4_gpu_runner import read_latest_frozen_blind_thermo_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_frozen_blind_thermo_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-blind-thermo-flight"
            elif sj_act == "read-latest-rem-mission":
                from dreamland.l4_gpu_runner import read_latest_nocturnal_rem_mission_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_nocturnal_rem_mission_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-rem-mission"
            elif sj_act == "read-latest-yearend-harvest":
                from dreamland.l4_gpu_runner import read_latest_yearend_harvest_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_yearend_harvest_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-yearend-harvest"
            elif sj_act == "run-w9-harvest-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_yearend_harvest_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                )
                res_sj["action"] = "run-w9-harvest-burst"
            elif sj_act == "run-rem-burst":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_positivstellensatz_rem_sharded_l4_burst(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    seed=int(args.seed),
                    stratum_id=str(args.stratum_id or "C4"),
                )
                res_sj["action"] = "run-rem-burst"
            elif sj_act == "read-latest-obstruction-flight":
                from dreamland.l4_gpu_runner import read_latest_obstruction_holonomy_l4_receipt

                eff_store = _resolve_tier2_store(True) if args.persist_gcs else None
                res_sj = read_latest_obstruction_holonomy_l4_receipt(store=eff_store, repo_root=root)
                res_sj["action"] = "read-latest-obstruction-flight"
            elif sj_act == "run-obstruction-flight":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_obstruction_holonomy_sharded_l4_flight(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx or profile == "gpu-l4"),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                )
                res_sj["action"] = "run-obstruction-flight"
            elif sj_act == "run-blind-thermo-flight":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_frozen_blind_thermo_sharded_l4_flight(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                )
                res_sj["action"] = "run-blind-thermo-flight"
            elif sj_act == "run-exo-astro-flight":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_exo_astro_sharded_l4_flight(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                )
                res_sj["action"] = "run-exo-astro-flight"
            elif sj_act == "run-year-end-soak":
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                res_sj = runner.run_year_end_sharded_soak(
                    run_id=args.run_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count) if args.task_count else None,
                    simulate_all_shards_locally=not bool(args.persist_gcs),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    use_jax_mjx=bool(args.use_jax_mjx),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                )
                res_sj["action"] = "run-year-end-soak"
            else:
                from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
                from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
                eff_shape = str(args.shape or ("l4-4c16g" if profile == "gpu-l4" else "cpu-free"))
                eff_store = _resolve_tier2_store(bool(args.persist_gcs))
                gov = Tier2L4BudgetGovernor(store=eff_store)
                runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=gov)
                eff_wo_id = (
                    str(args.wo_id)
                    if getattr(args, "wo_id", None)
                    else (
                        "WO-DRM-041-PIN01-BATCH3-DAYLIGHT-L4-ASSAY-V212"
                        if args.gcs_xreal_batch and "batch3" in str(args.gcs_xreal_batch).lower()
                        else "WO-DRM-033-TIER2-L4-SERVERLESS-GPU-SLEEP-JOBS-V190"
                    )
                )
                res_sj = runner.run_coalesced_burst(
                    run_id=args.run_id,
                    wo_id=eff_wo_id,
                    shape=eff_shape,
                    scale=str(args.scale or "smoke"),
                    timeout_s=float(args.timeout_s),
                    task_count=int(args.task_count),
                    human_fiduciary_signoff=bool(
                        allow_l4
                        or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                    ),
                    requested_monthly_cap_usd=args.monthly_cap_usd,
                    requested_run_budget_cap_usd=args.run_budget_cap_usd,
                    use_jax_mjx=bool(args.use_jax_mjx),
                    persist_gcs=bool(args.persist_gcs),
                    is_self_check=not bool(args.persist_gcs),
                    gcs_xreal_batch=args.gcs_xreal_batch,
                    real_clip_dir=args.real_clip_dir,
                    sample_stride=int(args.sample_stride),
                    quota_gate_note=str(args.quota_note or ""),
                )
                res_sj["action"] = "run-tier2-burst"
        else:
            res_sj = run_pubsub_l4_v170_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_sj["action"] = "audit"
            res_sj["profile"] = profile
        rendered = json.dumps(res_sj, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND SLEEP JOB v19.2 | action={sj_act} | profile={profile} | ok={res_sj.get('ok')} "
                f"| spend_usd={res_sj.get('soak_settled_usd', res_sj.get('actual_spend_executed_usd', 0.0))}"
            )
            print("=" * 96)
        return 0 if res_sj.get("ok") else 1

    if args.command == "trio-dock":
        from dreamland.heterogeneous_trio_dock import (
            HeterogeneousSpatialTrioDock,
            run_heterogeneous_trio_v192_audit,
            run_trio_dock_mutant_kill_audit,
        )

        root_td = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        td_act = str(args.action or "audit").strip().lower()
        if td_act == "probe":
            res_td = HeterogeneousSpatialTrioDock().probe_trio(execute_live=bool(args.execute_live))
        elif td_act == "mutant-kill":
            res_td = run_trio_dock_mutant_kill_audit()
        else:
            res_td = run_heterogeneous_trio_v192_audit(root_td, write_docs=bool(args.write_docs))
        res_td["action"] = td_act
        rendered_td = json.dumps(res_td, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_td, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_td)
        else:
            print(f"DREAMLAND TRIO-DOCK v19.2 | action={td_act} | ok={res_td.get('ok')}")
        return 0 if res_td.get("ok") else 1

    if args.command == "l4-year-end-soak":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, read_latest_year_end_l4_soak_receipt
        from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

        root_ye = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        ye_act = str(args.action or "audit").strip().lower()

        def _resolve_ye_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if ye_act == "read-latest":
            eff_store = _resolve_ye_store(True) if args.persist_gcs else None
            res_ye = read_latest_year_end_l4_soak_receipt(store=eff_store, repo_root=root_ye)
        else:
            allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
            eff_store = _resolve_ye_store(bool(args.persist_gcs))
            runner = L4ServerlessSleepRunner(repo_root=root_ye, store=eff_store, governor=Tier2L4BudgetGovernor(store=eff_store))
            res_ye = runner.run_year_end_sharded_soak(
                run_id=args.run_id,
                shape=str(args.shape or "cpu-free"),
                scale="smoke" if ye_act == "audit" else str(args.scale or "smoke"),
                timeout_s=float(args.timeout_s),
                task_count=int(args.task_count),
                simulate_all_shards_locally=bool(args.simulate_all_shards or not args.persist_gcs),
                human_fiduciary_signoff=bool(
                    allow_l4
                    or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                ),
                use_jax_mjx=bool(args.use_jax_mjx),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        res_ye["action"] = ye_act
        rendered_ye = json.dumps(res_ye, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_ye, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_ye)
        else:
            print(f"DREAMLAND L4-YEAR-END-SOAK v19.2 | action={ye_act} | ok={res_ye.get('ok')}")
        return 0 if res_ye.get("ok") else 1

    if args.command == "exo-astro-flight":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.exo_astronomy_l4_collider import (
            ExoAstronomyCatalogHarvester,
            Z3ExoAstronomySaboteurGate,
            run_exo_astronomy_mutant_kill_audit,
            run_exo_astronomy_v193_audit,
        )
        from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, read_latest_exo_astro_l4_flight_receipt
        from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

        root_ea = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        ea_act = str(args.action or "audit").strip().lower()

        def _resolve_ea_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if ea_act == "read-latest":
            eff_store = _resolve_ea_store(True) if args.persist_gcs else None
            res_ea = read_latest_exo_astro_l4_flight_receipt(store=eff_store, repo_root=root_ea)
        elif ea_act == "harvester":
            res_ea = ExoAstronomyCatalogHarvester(repo_root=root_ea).run_ten_dataset_discovery_sweep()
        elif ea_act == "z3-traps":
            res_ea = Z3ExoAstronomySaboteurGate().run_sabotage_trap_suite()
        elif ea_act == "mutant-kill":
            res_ea = run_exo_astronomy_mutant_kill_audit()
        elif ea_act == "flight":
            allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
            eff_store = _resolve_ea_store(bool(args.persist_gcs))
            runner = L4ServerlessSleepRunner(repo_root=root_ea, store=eff_store, governor=Tier2L4BudgetGovernor(store=eff_store))
            res_ea = runner.run_exo_astro_sharded_l4_flight(
                run_id=args.run_id,
                shape=str(args.shape or "cpu-free"),
                scale=str(args.scale or "smoke"),
                timeout_s=float(args.timeout_s),
                task_index=args.task_index,
                task_count=int(args.task_count),
                simulate_all_shards_locally=bool(args.simulate_all_shards or not args.persist_gcs),
                human_fiduciary_signoff=bool(
                    args.human_fiduciary_signoff
                    or allow_l4
                    or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                ),
                use_jax_mjx=bool(args.use_jax_mjx),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_ea = run_exo_astronomy_v193_audit(root_ea, write_docs=bool(args.write_docs))
        res_ea["action"] = ea_act
        rendered_ea = json.dumps(res_ea, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_ea, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_ea)
        else:
            print(f"DREAMLAND EXO-ASTRO-FLIGHT v19.3 | action={ea_act} | ok={res_ea.get('ok')}")
        return 0 if res_ea.get("ok") else 1

    if args.command == "blind-thermo-flight":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.epistemic_thermodynamics import (
            Z3FrozenBlindThermoSaboteurGate,
            run_blind_thermo_mutant_kill_audit,
            run_frozen_blind_thermo_v194_audit,
        )
        from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, read_latest_frozen_blind_thermo_l4_receipt
        from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

        root_bt = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        bt_act = str(args.action or "audit").strip().lower()

        def _resolve_bt_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if bt_act == "read-latest":
            eff_store = _resolve_bt_store(True) if args.persist_gcs else None
            res_bt = read_latest_frozen_blind_thermo_l4_receipt(store=eff_store, repo_root=root_bt)
        elif bt_act in {"z3-gate", "z3-traps"}:
            res_bt = Z3FrozenBlindThermoSaboteurGate().run_all_traps()
        elif bt_act == "mutant-kill":
            res_bt = run_blind_thermo_mutant_kill_audit()
        elif bt_act in {"flight", "run-flight"}:
            allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
            eff_shape = str(args.shape or ("l4-4c16g" if args.profile == "gpu-l4" else "cpu-free"))
            eff_store = _resolve_bt_store(bool(args.persist_gcs))
            runner = L4ServerlessSleepRunner(repo_root=root_bt, store=eff_store, governor=Tier2L4BudgetGovernor(store=eff_store))
            res_bt = runner.run_frozen_blind_thermo_sharded_l4_flight(
                run_id=args.run_id,
                shape=eff_shape,
                scale=str(args.scale or "smoke"),
                timeout_s=float(args.timeout_s),
                task_index=args.task_index,
                task_count=int(args.task_count),
                simulate_all_shards_locally=bool(args.simulate_all_shards or not args.persist_gcs),
                human_fiduciary_signoff=bool(
                    args.human_fiduciary_signoff
                    or allow_l4
                    or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                ),
                use_jax_mjx=bool(args.use_jax_mjx or args.profile == "gpu-l4"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_bt = run_frozen_blind_thermo_v194_audit(repo_root=root_bt, write_docs=bool(args.write_docs))
        res_bt["action"] = bt_act
        rendered_bt = json.dumps(res_bt, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_bt, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_bt)
        else:
            print(f"DREAMLAND BLIND-THERMO-FLIGHT v19.4 | action={bt_act} | ok={res_bt.get('ok')}")
        return 0 if res_bt.get("ok") else 1

    if args.command == "obstruction-flight":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, read_latest_obstruction_holonomy_l4_receipt
        from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor
        from dreamland.obstruction_alchemy import (
            Z3ObstructionAlchemySaboteurGate,
            run_obstruction_alchemy_v200_audit,
            run_obstruction_mutant_kill_audit,
        )

        root_ob = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        ob_act = str(args.action or "audit").strip().lower()

        def _resolve_ob_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if ob_act == "read-latest":
            eff_store = _resolve_ob_store(True) if args.persist_gcs else None
            res_ob = read_latest_obstruction_holonomy_l4_receipt(store=eff_store, repo_root=root_ob)
        elif ob_act in {"z3-gate", "z3-traps"}:
            res_ob = Z3ObstructionAlchemySaboteurGate().run_all_traps()
        elif ob_act == "mutant-kill":
            res_ob = run_obstruction_mutant_kill_audit()
        elif ob_act in {"flight", "run-flight"}:
            allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
            eff_shape = str(args.shape or ("l4-4c16g" if args.profile == "gpu-l4" else "cpu-free"))
            eff_store = _resolve_ob_store(bool(args.persist_gcs))
            runner = L4ServerlessSleepRunner(repo_root=root_ob, store=eff_store, governor=Tier2L4BudgetGovernor(store=eff_store))
            res_ob = runner.run_obstruction_holonomy_sharded_l4_flight(
                run_id=args.run_id,
                shape=eff_shape,
                scale=str(args.scale or "smoke"),
                timeout_s=float(args.timeout_s),
                task_index=args.task_index,
                task_count=int(args.task_count),
                simulate_all_shards_locally=bool(args.simulate_all_shards or not args.persist_gcs),
                human_fiduciary_signoff=bool(
                    args.human_fiduciary_signoff
                    or allow_l4
                    or os.environ.get("DREAMLAND_HUMAN_FIDUCIARY_SIGNOFF", "").lower() in {"1", "true"}
                ),
                use_jax_mjx=bool(args.use_jax_mjx or args.profile == "gpu-l4"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_ob = run_obstruction_alchemy_v200_audit(repo_root=root_ob, write_docs=bool(args.write_docs))
        res_ob["action"] = ob_act
        rendered_ob = json.dumps(res_ob, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_ob, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_ob)
        else:
            print(f"DREAMLAND OBSTRUCTION-FLIGHT v20.0 | action={ob_act} | ok={res_ob.get('ok')}")
        return 0 if res_ob.get("ok") else 1

    if args.command == "nocturnal-rem":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.l4_gpu_runner import read_latest_nocturnal_rem_mission_receipt
        from dreamland.nocturnal_rem_mission import (
            NocturnalRemMissionOrchestrator,
            Z3NocturnalRemMissionGate,
            run_nocturnal_rem_mutant_kill_audit,
            run_nocturnal_rem_v210_audit,
        )

        root_rem = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        rem_act = str(args.action or "audit").strip().lower()

        def _resolve_rem_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if rem_act == "status":
            eff_store = _resolve_rem_store(True) if args.persist_gcs else None
            res_rem = read_latest_nocturnal_rem_mission_receipt(store=eff_store, repo_root=root_rem)
        elif rem_act == "z3-gate":
            res_rem = Z3NocturnalRemMissionGate().run_all_traps()
        elif rem_act == "mutant-kill":
            res_rem = run_nocturnal_rem_mutant_kill_audit()
        elif rem_act == "run":
            eff_store = _resolve_rem_store(bool(args.persist_gcs))
            orch = NocturnalRemMissionOrchestrator(
                repo_root=root_rem,
                store=eff_store,
                mission_budget_cap_usd=float(args.mission_budget_cap_usd),
            )
            res_rem = orch.run_mission(
                mission_id=str(args.mission_id or "NOCTURNAL-MISSION-REM-V210"),
                resume_mission_id=args.resume_mission_id,
                profile=str(args.profile or "smoke"),
                cycles_per_invocation=int(args.cycles_per_invocation or 8),
                l4_burst_mode=str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs or args.no_self_check),
                target_active_s_per_cycle=args.target_active_s,
                wo_id=str(args.wo_id or "WO-DRM-039-NOCTURNAL-MISSION-REM-V210"),
            )
        else:
            res_rem = run_nocturnal_rem_v210_audit(repo_root=root_rem, write_docs=bool(args.write_docs))
        res_rem["action"] = rem_act
        rendered_rem = json.dumps(res_rem, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_rem, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_rem)
        else:
            print(f"DREAMLAND NOCTURNAL-REM v21.0 | action={rem_act} | ok={res_rem.get('ok')}")
        return 0 if res_rem.get("ok") else 1

    if args.command == "yearend-harvest":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.l4_gpu_runner import (
            execute_live_yearend_harvest_w9_campaign,
            read_latest_yearend_harvest_l4_receipt,
        )
        from dreamland.self_play_seed_gym import (
            SelfPlaySeedGymnasiumGenerator,
            Z3YearEndHarvestSaboteurGate,
            run_yearend_harvest_mutant_kill_audit,
            run_yearend_harvest_v211_audit,
        )

        root_yh = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        yh_act = str(args.action or "audit").strip().lower()

        def _resolve_yh_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if yh_act == "read-latest":
            eff_store = _resolve_yh_store(True) if args.persist_gcs else None
            res_yh = read_latest_yearend_harvest_l4_receipt(store=eff_store, repo_root=root_yh)
        elif yh_act == "z3-gate":
            res_yh = Z3YearEndHarvestSaboteurGate().run_all_traps()
        elif yh_act == "mutant-kill":
            res_yh = run_yearend_harvest_mutant_kill_audit()
        elif yh_act == "sync-seed-gym":
            eff_store = _resolve_yh_store(bool(args.persist_gcs))
            res_yh = SelfPlaySeedGymnasiumGenerator().sync_to_gcs(eff_store)
        elif yh_act == "run":
            eff_store = _resolve_yh_store(bool(args.persist_gcs))
            res_yh = execute_live_yearend_harvest_w9_campaign(
                repo_root=root_yh,
                store=eff_store,
                bursts=int(args.bursts or 2),
                l4_burst_mode=str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_yh = run_yearend_harvest_v211_audit(repo_root=root_yh, write_docs=bool(args.write_docs))
        res_yh["action"] = yh_act
        rendered_yh = json.dumps(res_yh, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_yh, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_yh)
        else:
            print(f"DREAMLAND YEAREND-HARVEST v21.1 | action={yh_act} | ok={res_yh.get('ok')}")
        return 0 if res_yh.get("ok") else 1

    if args.command == "cathedral-v230":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.autopoietic_upgrader import (
            Z3CathedralAutopoiesisSaboteurGate,
            run_cathedral_v230_audit,
            run_cathedral_v230_mutant_kill_audit,
        )
        from dreamland.l4_gpu_runner import (
            execute_live_cathedral_v230_w11_campaign,
            read_latest_cathedral_autopoiesis_l4_receipt,
        )

        root_c = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        c_act = str(args.action or "audit").strip().lower()

        def _resolve_c_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if c_act == "z3-gate":
            res_c = Z3CathedralAutopoiesisSaboteurGate().run_all_traps()
        elif c_act == "mutant-kill":
            res_c = run_cathedral_v230_mutant_kill_audit(repo_root=root_c)
        elif c_act == "read-latest":
            eff_store = _resolve_c_store(True) if args.persist_gcs else None
            res_c = read_latest_cathedral_autopoiesis_l4_receipt(store=eff_store, repo_root=root_c)
        elif c_act in {"run", "run-l4"}:
            eff_store = _resolve_c_store(bool(args.persist_gcs))
            res_c = execute_live_cathedral_v230_w11_campaign(
                repo_root=root_c,
                store=eff_store,
                bursts=int(args.bursts or 2),
                l4_burst_mode="cloud-run-l4" if c_act == "run-l4" else str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_c = run_cathedral_v230_audit(repo_root=root_c, write_docs=bool(args.write_docs))
        res_c["action"] = c_act
        rendered_c = json.dumps(res_c, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_c, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_c)
        else:
            print(f"DREAMLAND CATHEDRAL v23.0 | action={c_act} | ok={res_c.get('ok')}")
        return 0 if res_c.get("ok") else 1

    if args.command == "nocturnal-v231":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.autopoietic_upgrader import (
            Z3NocturnalBatch4SaboteurGate,
            render_morning_postcard_v231_markdown,
            run_nocturnal_v231_audit,
            run_nocturnal_v231_mutant_kill_audit,
        )
        from dreamland.l4_gpu_runner import (
            execute_live_nocturnal_v231_w12_campaign,
            read_latest_nocturnal_v231_l4_receipt,
        )

        root_n = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        n_act = str(args.action or "audit").strip().lower()

        def _resolve_n_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket, project_id="goldrater-web"))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if n_act == "z3-gate":
            res_n = Z3NocturnalBatch4SaboteurGate().run_all_traps()
        elif n_act == "mutant-kill":
            res_n = run_nocturnal_v231_mutant_kill_audit(repo_root=root_n)
        elif n_act == "postcard":
            aud_p = run_nocturnal_v231_audit(repo_root=root_n, write_docs=False)
            eff_store = _resolve_n_store(True) if args.persist_gcs else None
            live_p = read_latest_nocturnal_v231_l4_receipt(store=eff_store, repo_root=root_n)
            md_p = render_morning_postcard_v231_markdown(
                audit_doc=aud_p,
                w12_receipt=live_p.get("latest_nocturnal_v231_l4_receipt") or {},
            )
            res_n = {
                "ok": True,
                "schema": "dreamland.morning_postcard_v231.v1",
                "morning_postcard_v231_bytes": len(md_p.encode("utf-8")),
                "markdown": md_p,
            }
            if args.write_docs:
                pc_path = root_n / "docs" / "dreamland" / "nocturnal" / "MORNING_POSTCARD_V231.md"
                pc_path.parent.mkdir(parents=True, exist_ok=True)
                pc_path.write_text(md_p, encoding="utf-8")
                res_n["written_path"] = str(pc_path)
        elif n_act == "read-latest":
            eff_store = _resolve_n_store(True) if args.persist_gcs else None
            res_n = read_latest_nocturnal_v231_l4_receipt(store=eff_store, repo_root=root_n)
        elif n_act in {"run", "run-l4"}:
            eff_store = _resolve_n_store(bool(args.persist_gcs))
            res_n = execute_live_nocturnal_v231_w12_campaign(
                repo_root=root_n,
                store=eff_store,
                bursts=int(args.bursts or 1),
                l4_burst_mode="cloud-run-l4" if n_act == "run-l4" else str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_n = run_nocturnal_v231_audit(repo_root=root_n, write_docs=bool(args.write_docs))
        res_n["action"] = n_act
        rendered_n = json.dumps(res_n, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_n, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_n)
        else:
            print(f"DREAMLAND NOCTURNAL v23.1 | action={n_act} | ok={res_n.get('ok')}")
        return 0 if res_n.get("ok") else 1

    if args.command == "edges-v232":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.autopoietic_upgrader import run_edges_v232_audit
        from dreamland.cold_start_reflex import benchmark_slab_vs_json_deserialization
        from dreamland.l4_gpu_runner import read_latest_edges_v232_l4_receipt
        from dreamland.reality_transducer import verify_readonly_transducer_zero_overlay_bump

        root_e = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        e_act = str(args.action or "audit").strip().lower()

        def _resolve_e_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket, project_id="goldrater-web"))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if e_act == "slab-bench":
            res_e = benchmark_slab_vs_json_deserialization(root_e)
        elif e_act == "read-latest-l4":
            eff_store = _resolve_e_store(True) if args.persist_gcs else None
            res_e = read_latest_edges_v232_l4_receipt(store=eff_store, repo_root=root_e)
        else:
            res_e = run_edges_v232_audit(repo_root=root_e)
            ro_e = verify_readonly_transducer_zero_overlay_bump()
            res_e["readonly_transducer_zero_overlay_bump_verified"] = bool(ro_e["readonly_transducer_zero_overlay_bump_verified"])
            res_e["ok"] = bool(res_e["ok"] and ro_e["ok"])
        res_e["action"] = e_act
        rendered_e = json.dumps(res_e, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_e, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_e)
        else:
            print(f"DREAMLAND EDGES v23.2 | action={e_act} | ok={res_e.get('ok')}")
        return 0 if res_e.get("ok") else 1

    if args.command == "frp-v240":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.functorial_reconsolidation import (
            Z3FunctorialReconsolidationSaboteurGate,
            run_frp_v240_audit,
            run_frp_v240_mutant_kill_audit,
            run_functorial_reconsolidation_verification,
        )
        from dreamland.l4_gpu_runner import (
            execute_live_frp_v240_w13_campaign,
            read_latest_frp_v240_l4_receipt,
        )

        root_f = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        f_act = str(args.action or "audit").strip().lower()

        def _resolve_f_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket, project_id="goldrater-web"))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if f_act == "z3-gate":
            res_f = Z3FunctorialReconsolidationSaboteurGate().run_all_traps()
        elif f_act == "mutant-kill":
            res_f = run_frp_v240_mutant_kill_audit(repo_root=root_f)
        elif f_act == "verify-crucible":
            res_f = run_functorial_reconsolidation_verification()
        elif f_act == "read-latest":
            eff_store = _resolve_f_store(True) if args.persist_gcs else None
            res_f = read_latest_frp_v240_l4_receipt(store=eff_store, repo_root=root_f)
        elif f_act in {"run", "run-l4"}:
            eff_store = _resolve_f_store(bool(args.persist_gcs))
            res_f = execute_live_frp_v240_w13_campaign(
                repo_root=root_f,
                store=eff_store,
                bursts=int(args.bursts or 1),
                l4_burst_mode="cloud-run-l4" if f_act == "run-l4" else str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_f = run_frp_v240_audit(repo_root=root_f, write_docs=bool(args.write_docs))
        res_f["action"] = f_act
        rendered_f = json.dumps(res_f, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_f, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_f)
        else:
            print(f"DREAMLAND FRP v24.0 | action={f_act} | ok={res_f.get('ok')}")
        return 0 if res_f.get("ok") else 1

    if args.command == "frp11-v241":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.fractal_cls_memory import RenormalizationSleepConsolidator
        from dreamland.functorial_reconsolidation import (
            Z3Frp11SpinalSaboteurGate,
            run_frp11_v241_audit,
            run_frp11_v241_mutant_kill_audit,
            run_frp11_v241_verification,
        )
        from dreamland.l4_gpu_runner import (
            execute_live_frp11_v241_w14_campaign,
            read_latest_frp11_v241_l4_receipt,
        )

        root_f = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        f_act = str(args.action or "audit").strip().lower()

        def _resolve_f11_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket, project_id="goldrater-web"))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if f_act == "z3-gate":
            res_f = Z3Frp11SpinalSaboteurGate().run_all_traps()
        elif f_act == "mutant-kill":
            res_f = run_frp11_v241_mutant_kill_audit(repo_root=root_f)
        elif f_act == "verify-crucible":
            res_f = run_frp11_v241_verification()
        elif f_act == "spinal-tap":
            res_f = RenormalizationSleepConsolidator().consolidate_procedural_spinal_taps(verify_z3=True)
        elif f_act == "read-latest":
            eff_store = _resolve_f11_store(True) if args.persist_gcs else None
            res_f = read_latest_frp11_v241_l4_receipt(store=eff_store, repo_root=root_f)
        elif f_act in {"run", "run-l4"}:
            eff_store = _resolve_f11_store(bool(args.persist_gcs))
            res_f = execute_live_frp11_v241_w14_campaign(
                repo_root=root_f,
                store=eff_store,
                bursts=int(args.bursts or 1),
                l4_burst_mode="cloud-run-l4" if f_act == "run-l4" else str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_f = run_frp11_v241_audit(repo_root=root_f, write_docs=bool(args.write_docs))
        res_f["action"] = f_act
        rendered_f = json.dumps(res_f, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_f, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_f)
        else:
            print(f"DREAMLAND FRP/1.1 v24.1 | action={f_act} | ok={res_f.get('ok')}")
        return 0 if res_f.get("ok") else 1

    if args.command == "wave5-v250":
        from dreamland.concept_tower_genesis import (
            Z3Wave5FrontierV250SaboteurGate,
            run_wave5_v250_audit,
            run_wave5_v250_mutant_kill_audit,
        )
        from dreamland.l4_gpu_runner import execute_live_wave5_v250_w16_campaign

        root_w = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        w_act = str(args.action or "audit").strip().lower()
        if w_act == "z3-gate":
            res_w = Z3Wave5FrontierV250SaboteurGate().run_all_traps()
        elif w_act == "mutant-kill":
            res_w = run_wave5_v250_mutant_kill_audit(repo_root=root_w)
        elif w_act == "w16-local-sim":
            res_w = execute_live_wave5_v250_w16_campaign(repo_root=root_w, bursts=1, l4_burst_mode="local-sim", is_self_check=True)
        else:
            res_w = run_wave5_v250_audit(repo_root=root_w)
        res_w["action"] = w_act
        rendered_w = json.dumps(res_w, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_w, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_w)
        else:
            print(f"DREAMLAND WAVE-V v25.0 | action={w_act} | ok={res_w.get('ok')}")
        return 0 if res_w.get("ok") else 1

    if args.command == "antigravity-v243":
        from dreamland.antigravity_sdk_bridge import (
            VilleSurpriseTriggerBridge,
            Z3AntigravitySdkV243SaboteurGate,
            run_antigravity_v243_audit,
            run_antigravity_v243_mutant_kill_audit,
        )

        root_a = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        a_act = str(args.action or "audit").strip().lower()
        if a_act == "z3-gate":
            res_a = Z3AntigravitySdkV243SaboteurGate().run_all_traps()
        elif a_act == "mutant-kill":
            res_a = run_antigravity_v243_mutant_kill_audit(repo_root=root_a)
        elif a_act == "ville-trigger":
            res_a = VilleSurpriseTriggerBridge().run_verification_trace()
        else:
            res_a = run_antigravity_v243_audit(repo_root=root_a)
        res_a["action"] = a_act
        rendered_a = json.dumps(res_a, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_a, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_a)
        else:
            print(f"DREAMLAND ANTIGRAVITY v24.3 | action={a_act} | ok={res_a.get('ok')}")
        return 0 if res_a.get("ok") else 1

    if args.command == "self-play":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.bicameral_self_play import (
            Z3BicameralSelfPlaySaboteurGate,
            run_bicameral_self_play_mutant_kill_audit,
            run_bicameral_self_play_v220_audit,
            run_skeleton_disjoint_warm_vs_cold_ablation,
        )
        from dreamland.epistemic_capsules import run_a2a_bidirectional_torture_capsule_duel
        from dreamland.l4_gpu_runner import (
            execute_live_bicameral_self_play_w10_campaign,
            read_latest_bicameral_self_play_l4_receipt,
        )

        root_sp = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        sp_act = str(args.action or "audit").strip().lower()

        def _resolve_sp_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if sp_act == "read-latest":
            eff_store = _resolve_sp_store(True) if args.persist_gcs else None
            res_sp = read_latest_bicameral_self_play_l4_receipt(store=eff_store, repo_root=root_sp)
        elif sp_act == "z3-gate":
            res_sp = Z3BicameralSelfPlaySaboteurGate().run_all_traps()
        elif sp_act == "mutant-kill":
            res_sp = run_bicameral_self_play_mutant_kill_audit()
        elif sp_act == "ablation":
            ab = run_skeleton_disjoint_warm_vs_cold_ablation(repo_root=root_sp)
            res_sp = {k: v for k, v in ab.items() if k != "trained_weights"}
        elif sp_act == "a2a-duel":
            res_sp = run_a2a_bidirectional_torture_capsule_duel(rounds=16)
        elif sp_act in {"run", "run-l4"}:
            eff_store = _resolve_sp_store(bool(args.persist_gcs))
            res_sp = execute_live_bicameral_self_play_w10_campaign(
                repo_root=root_sp,
                store=eff_store,
                bursts=int(args.bursts or 2),
                l4_burst_mode=str(args.l4_burst_mode or "local-sim"),
                persist_gcs=bool(args.persist_gcs),
                is_self_check=not bool(args.persist_gcs),
            )
        else:
            res_sp = run_bicameral_self_play_v220_audit(repo_root=root_sp, write_docs=bool(args.write_docs))
        res_sp["action"] = sp_act
        rendered_sp = json.dumps(res_sp, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_sp, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_sp)
        else:
            print(f"DREAMLAND SELF-PLAY v22.0 | action={sp_act} | ok={res_sp.get('ok')}")
        return 0 if res_sp.get("ok") else 1

    if args.command == "pin01-l4":
        import os
        import shutil

        from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore
        from dreamland.l4_pin01_statutory_cegis import (
            LocalPreUploadMediaScrubberStager,
            read_latest_l4_pin01_statutory_receipt,
            run_l4_pin01_statutory_v191_audit,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        p_act = str(args.action or "statutory-audit").strip().lower()

        def _resolve_p01_store(persist_gcs: bool) -> Any:
            if not persist_gcs:
                return DreamScopedStore(InMemoryGcsStore())
            bucket = os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts").strip() or "goldrater-aurora-artifacts"
            if shutil.which("gcloud") and (
                os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
                or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
            ):
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                return DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=bucket))
            return DreamScopedStore(GcsJsonStore(bucket_name=bucket))

        if p_act == "stage-scrubbed":
            from dreamland.xreal_dropzone_ingestor import EXPECTED_PIN01_SV_CLIPS

            stager = LocalPreUploadMediaScrubberStager()
            sync_rep = None
            if args.sync_from_gdrive:
                sync_rep = stager.sync_batch1_from_gdrive_by_title(args.source_dir)
            allow = EXPECTED_PIN01_SV_CLIPS if args.only_pin01_batch1 else None
            eff_store = _resolve_p01_store(bool(args.apply))
            res_p01 = stager.scrub_and_stage_batch(
                args.source_dir,
                batch_id=args.batch_id,
                store=eff_store,
                clip_allowlist=allow,
                apply_upload=bool(args.apply),
            )
            if sync_rep is not None:
                res_p01["gdrive_sync"] = sync_rep
        elif p_act in {"read-latest-pin01-l4", "read-latest"}:
            eff_store = _resolve_p01_store(True) if args.persist_gcs else None
            res_p01 = read_latest_l4_pin01_statutory_receipt(store=eff_store, repo_root=root)
        elif p_act == "batch3-audit":
            from dreamland.l4_pin01_statutory_cegis import run_pin01_batch3_v212_audit

            eff_store = _resolve_p01_store(True) if args.persist_gcs else None
            res_p01 = run_pin01_batch3_v212_audit(repo_root=root, store=eff_store)
        elif p_act == "run-local":
            from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
            from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

            eff_store = _resolve_p01_store(bool(args.persist_gcs))
            runner = L4ServerlessSleepRunner(repo_root=root, store=eff_store, governor=Tier2L4BudgetGovernor(store=eff_store))
            res_p01 = runner.run_workload_w4_full_sbs_stereo_zncc(
                scale="smoke",
                real_clip_dir=args.source_dir,
                sample_stride=int(args.sample_stride),
                store=eff_store,
            )
            res_p01.pop("_pin01_statutory_receipt", None)
        elif p_act == "execute-cloud-l4":
            import subprocess

            allow_l4 = os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION", "").strip() == "1"
            if args.apply and not allow_l4:
                res_p01 = {
                    "ok": False,
                    "action": "execute-cloud-l4",
                    "error": "FIDUCIARY_AIR_GAP_BLOCK_MISSING_DREAMLAND_ALLOW_PAID_L4_EXECUTION",
                    "actual_spend_executed_usd": 0.0,
                }
            else:
                deploy_sh = root / "scripts" / "deploy_dream_sleep_job.sh"
                cmd = [
                    "bash",
                    str(deploy_sh),
                    "--profile",
                    "gpu-l4",
                    "--shape",
                    "l4-4c16g",
                    "--gcs-xreal-batch",
                    str(args.batch_id),
                ]
                if args.apply:
                    cmd.extend(["--apply", "--execute"])
                proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
                res_p01 = {
                    "ok": proc.returncode == 0,
                    "action": "execute-cloud-l4",
                    "applied": bool(args.apply),
                    "batch_id": str(args.batch_id),
                    "returncode": int(proc.returncode),
                    "stdout_tail": (proc.stdout or "")[-1200:],
                    "stderr_tail": (proc.stderr or "")[-600:],
                }
        else:
            res_p01 = run_l4_pin01_statutory_v191_audit(repo_root=root, write_docs=bool(args.write_docs))
        res_p01["action"] = p_act
        rendered_p = json.dumps(res_p01, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_p, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_p)
        else:
            print(f"DREAMLAND PIN01-L4 v19.1 | action={p_act} | ok={res_p01.get('ok')}")
        return 0 if res_p01.get("ok") else 1

    if args.command == "bq-observatory":
        from dreamland.bq_public_observatory import BigQueryPublicObservatory, run_bq_public_v171_audit

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        bq_act = str(args.action or "audit").strip().lower()
        obs = BigQueryPublicObservatory(repo_root=root)
        if bq_act == "dry-run":
            res_bq: dict[str, Any] = obs.dry_run_preflight(
                str(args.sql),
                simulated_bytes=int(args.simulated_bytes),
            )
            res_bq["action"] = "dry-run"
        elif bq_act == "discover":
            res_bq = obs.discover_snapshot(str(args.preset))
            res_bq["action"] = "discover"
        else:
            res_bq = run_bq_public_v171_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_bq["action"] = "audit"
        rendered = json.dumps(res_bq, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND BQ PUBLIC OBSERVATORY v17.1 | action={bq_act} | ok={res_bq.get('ok')} "
                f"| spend_usd={res_bq.get('actual_spend_executed_usd', 0.0)}"
            )
            print("=" * 96)
        return 0 if res_bq.get("ok") else 1

    if args.command == "capsule":
        import tempfile

        from dreamland.bq_public_observatory import load_bq_public_snapshot_anonymized
        from dreamland.epistemic_capsules import (
            EpistemicCapsuleBundler,
            ZeroTrustPeerFalsifier,
            run_capsule_webgpu_v171_audit,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        c_act = str(args.action or "audit").strip().lower()
        bundler = EpistemicCapsuleBundler()
        falsifier = ZeroTrustPeerFalsifier()
        if c_act == "pack":
            c_dir = Path(args.capsule_dir) if args.capsule_dir else Path(tempfile.mkdtemp(prefix="dreamland_cap_pack_"))
            kind_norm = str(args.kind or "CONJECTURE_PROOF").strip().upper()
            if kind_norm == "FISHER_TORTURE_CHALLENGE":
                snap_m = load_bq_public_snapshot_anonymized("bq_public:noaa_gsod_gas_density", repo_root=root)
                pay: dict[str, Any] = {
                    "columns": snap_m["columns"],
                    "include_degree1": True,
                    "include_cross": True,
                    "max_support_size": 4,
                }
            elif kind_norm == "VOL2_COUNTEREXAMPLE_WITNESS":
                pay = {"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + b**2", "witness_point": {"a": 2, "b": 3}}
            else:
                pay = {"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + 2*a*b + b**2"}
            res_cap: dict[str, Any] = bundler.pack_capsule_dir(
                kind=kind_norm,
                capsule_id=str(args.capsule_id),
                payload=pay,
                out_dir=c_dir,
            )
            res_cap["action"] = "pack"
        elif c_act == "challenge":
            c_dir = Path(args.capsule_dir) if args.capsule_dir else Path(tempfile.mkdtemp(prefix="dreamland_cap_chal_"))
            snap_m = load_bq_public_snapshot_anonymized("bq_public:noaa_gsod_gas_density", repo_root=root)
            packed = bundler.pack_capsule_dir(
                kind="FISHER_TORTURE_CHALLENGE",
                capsule_id=str(args.capsule_id or "CAP-V171-CHALLENGE"),
                payload={
                    "columns": snap_m["columns"],
                    "include_degree1": True,
                    "include_cross": True,
                    "max_support_size": 4,
                },
                out_dir=c_dir,
            )
            verified = falsifier.verify_and_ingest_capsule(c_dir)
            res_cap = {"ok": bool(packed["ok"] and verified["ok"]), "action": "challenge", "packed": packed, "verified": verified}
        elif c_act in ("verify", "ingest-peer"):
            if args.capsule_dir:
                res_cap = falsifier.verify_and_ingest_capsule(Path(args.capsule_dir))
                res_cap["action"] = c_act
            else:
                with tempfile.TemporaryDirectory(prefix="dreamland_cap_ver_") as td:
                    c_dir = Path(td) / "sample"
                    bundler.pack_capsule_dir(
                        kind="CONJECTURE_PROOF",
                        capsule_id=str(args.capsule_id),
                        payload={"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + 2*a*b + b**2"},
                        out_dir=c_dir,
                        claimed_taint_level=0,
                    )
                    res_cap = falsifier.verify_and_ingest_capsule(c_dir)
                    res_cap["action"] = c_act
        else:
            res_cap = run_capsule_webgpu_v171_audit(repo_root=root, write_docs=bool(args.write_docs))
            res_cap["action"] = "audit"
        rendered = json.dumps(res_cap, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(f"DREAMLAND EPISTEMIC CAPSULE v17.1 | action={c_act} | ok={res_cap.get('ok')}")
            print("=" * 96)
        return 0 if res_cap.get("ok") else 1

    if args.command == "nocturnal-odyssey":
        from dreamland.guardrail_cartographer import (
            GuardrailBoundaryCartographer,
            build_morning_adventure_postcard_v172,
            run_nocturnal_odyssey_v172_audit,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        n_act = str(args.action or "audit").strip().lower()
        if n_act == "guardrails":
            res_noc: dict[str, Any] = GuardrailBoundaryCartographer().map_all_seven_guardrails()
            res_noc["action"] = "guardrails"
        elif n_act == "morning-postcard":
            base_noc = run_nocturnal_odyssey_v172_audit(
                repo_root=root,
                num_branches=max(16, int(args.branches)),
                use_jax=bool(args.use_jax),
                write_docs=bool(args.write_docs),
            )
            res_noc = build_morning_adventure_postcard_v172(
                base_noc,
                repo_root=root,
                write_markdown=bool(args.write_docs),
            )
            res_noc["ok"] = bool(base_noc.get("ok"))
            res_noc["action"] = "morning-postcard"
        else:
            res_noc = run_nocturnal_odyssey_v172_audit(
                repo_root=root,
                num_branches=max(16, int(args.branches)),
                use_jax=bool(args.use_jax),
                write_docs=bool(args.write_docs),
            )
            res_noc["action"] = n_act
        rendered = json.dumps(res_noc, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND NOCTURNAL ODYSSEY v17.2 | action={n_act} | ok={res_noc.get('ok')} "
                f"| spend_usd={res_noc.get('actual_spend_executed_usd', 0.0)}"
            )
            print("=" * 96)
        return 0 if res_noc.get("ok") else 1

    if args.command == "nocturnal-marathon":
        from dreamland.wave2_nocturnal_marathon import (
            Wave2NocturnalMarathonHarness,
            read_latest_nocturnal_soak_receipt,
            run_wave2_marathon_v185_audit,
        )

        root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
        m_act = str(args.action or "run").strip().lower()
        gcs_store = None
        if args.persist_gcs or m_act == "read-latest":
            try:
                from dream_mcp.store import DreamScopedStore
                from dreamland.bus_relay import GcloudWorkOrderBusStore

                gcs_store = DreamScopedStore(GcloudWorkOrderBusStore())
            except Exception:
                gcs_store = None
        if m_act == "audit":
            res_mar: dict[str, Any] = run_wave2_marathon_v185_audit(
                repo_root=root,
                write_docs=bool(args.write_docs),
            )
            res_mar["action"] = "audit"
        elif m_act == "read-latest":
            res_mar = read_latest_nocturnal_soak_receipt(store=gcs_store, repo_root=root)
        else:
            harness = Wave2NocturnalMarathonHarness(repo_root=root, store=gcs_store)
            res_mar = harness.run(
                profile=str(args.profile or "standard"),
                wo_id=str(args.wo_id),
                max_wall_minutes=args.max_wall_minutes,
                max_epochs=args.max_epochs,
                fuzz_iterations_per_epoch=args.fuzz_iterations_per_epoch,
                persist_gcs=bool(args.persist_gcs and gcs_store is not None),
                is_self_check=False,
                write_docs=bool(args.write_docs),
            )
            res_mar["action"] = "run"
            if args.sync_drive:
                import subprocess as _sub

                sync_py = root / "scripts" / "sync_cockpit_drive_feed.py"
                if sync_py.is_file():
                    _sub.run(
                        [sys.executable, str(sync_py), "--repo-root", str(root), "--apply", "--json"],
                        cwd=str(root),
                        check=False,
                        timeout=60,
                    )
        rendered = json.dumps(res_mar, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND WAVE-II NOCTURNAL MARATHON v18.5.0 | action={m_act} "
                f"| state={res_mar.get('final_state', res_mar.get('source', 'OK'))} | ok={res_mar.get('ok')}"
            )
            print("=" * 96)
        return 0 if res_mar.get("ok") else 1

    if args.command == "edge-wake":
        from dreamland.edge_wake_daemon import (
            _evaluate_saboteur_vector_suite,
            run_edge_mutant_kill_audit,
            run_edge_wake_saboteur_hardening_audit,
        )

        root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        ew_act = str(args.action)
        if ew_act == "saboteur-suite":
            res_ew = _evaluate_saboteur_vector_suite()
            res_ew["action"] = "saboteur-suite"
        elif ew_act == "mutant-kill":
            res_ew = run_edge_mutant_kill_audit()
            res_ew["ok"] = bool(res_ew.get("edge_mutant_kill_ratio") == 1.0)
            res_ew["action"] = "mutant-kill"
        elif ew_act == "lane-b-loop":
            from dreamland.edge_wake_daemon import run_lane_b_outbound_loop

            res_ew = run_lane_b_outbound_loop(
                max_ticks=int(args.max_ticks),
                interval_ms=int(args.interval_ms),
            )
        else:
            res_ew = run_edge_wake_saboteur_hardening_audit(repo_root=root, force_uncached=True)
            res_ew["action"] = "audit"
        rendered = json.dumps(res_ew, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND EDGE-WAKE HARDENING v17.2.1 | action={ew_act} | ok={res_ew.get('ok')} "
                f"| mutant_kill={res_ew.get('edge_mutant_kill_ratio', 1.0)} "
                f"| heap_10k_b={res_ew.get('net_retained_heap_bytes_10k', 0)}"
            )
            print("=" * 96)
        return 0 if res_ew.get("ok") else 1

    if args.command == "cockpit-wrap":
        from dreamland.cockpit_flight_recorder import (
            DEFAULT_LOCAL_PTY_RING_PATH,
            CockpitFlightRecorder,
            read_local_pty_tail_ring,
            run_cockpit_witness_v1731_audit,
        )

        root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        ring_p = args.ring_path or DEFAULT_LOCAL_PTY_RING_PATH
        gcs_store = None
        if getattr(args, "gcs", False):
            from dream_mcp.store import DreamScopedStore
            from dreamland.bus_relay import GcloudWorkOrderBusStore

            bkt = args.bucket or os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts")
            proj = os.environ.get("DREAMLAND_GCP_PROJECT", "goldrater-web")
            gcs_store = DreamScopedStore(GcloudWorkOrderBusStore(bkt, project_id=proj))

        if getattr(args, "audit", False):
            res_cw: dict[str, Any] = run_cockpit_witness_v1731_audit(repo_root=root, force_uncached=True)
            res_cw["action"] = "audit"
        elif getattr(args, "tail", False):
            ring_doc = None
            if gcs_store is not None:
                from dreamland.dream_bus import DreamWorkOrderBus

                ring_doc, _ = DreamWorkOrderBus(gcs_store).read_pty_tail_ring()
            if ring_doc is None:
                ring_doc = read_local_pty_tail_ring(ring_p)
            res_cw = {"ok": True, "action": "tail", "found": ring_doc is not None, "pty_tail_ring": ring_doc}
        else:
            raw_cmd = list(getattr(args, "cmd", []) or [])
            if raw_cmd and raw_cmd[0] == "--":
                raw_cmd = raw_cmd[1:]
            rec = CockpitFlightRecorder(
                wo_id=str(args.wo_id or "INTERACTIVE"),
                store=gcs_store,
                local_path=ring_p,
                min_flush_interval_s=float(args.min_flush_s),
            )
            res_cw = rec.wrap_command(raw_cmd, cwd=root, echo_stdout=bool(getattr(args, "echo", False)))
            res_cw["action"] = "wrap"
        rendered = json.dumps(res_cw, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered)
        else:
            print("=" * 96)
            print(
                f"DREAMLAND COCKPIT-WRAP v17.3.1 | action={res_cw.get('action')} | ok={res_cw.get('ok')} "
                f"| wo_id={args.wo_id}"
            )
            print("=" * 96)
        return 0 if res_cw.get("ok") else 1

    if args.command == "code-wizard":
        from dreamland.code_wizard import (
            ExoticParadigmTestbed,
            TypedDreamIRTranspiler,
            WizIRKernel,
            build_a2a_agent_card,
            run_code_wizard_v174_audit,
            verify_a2a_agent_card,
        )
        from dream_mcp import VERSION

        root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        act_w = str(args.action or "audit")
        if act_w == "audit":
            res_w: dict[str, Any] = run_code_wizard_v174_audit(
                repo_root=root, write_docs=bool(args.write_docs), force_uncached=bool(args.write_docs)
            )
        elif act_w == "transpile":
            expr_s = str(args.expr or "clamp((a * b) / (abs(c) + 0.25), -2.0, 2.0)")
            kern = WizIRKernel(kernel_id="cli_kernel", expr=expr_s, inputs=("a", "b", "c"))
            res_w = TypedDreamIRTranspiler().transpile_all(kern)
        elif act_w == "exotic-bench":
            res_w = ExoticParadigmTestbed().run_all()
        elif act_w == "a2a-handshake":
            from dreamland.code_wizard import A2APeerHandshakeVerifier

            res_w = A2APeerHandshakeVerifier().run_handshake_suite()
        elif act_w == "phase3-audit":
            from dreamland.code_wizard import run_phase3_v1741_audit

            res_w = run_phase3_v1741_audit(repo_root=root, force_uncached=True)
        else:
            card = build_a2a_agent_card(str(args.base_url), version=VERSION)
            res_w = {"card": card, "verification": verify_a2a_agent_card(card)}
            res_w["ok"] = bool(res_w["verification"]["ok"])
        res_w["action"] = act_w
        rendered_w = json.dumps(res_w, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_w, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_w)
        else:
            print("=" * 96)
            print(f"DREAMLAND CODE-WIZARD v{VERSION} | action={act_w} | ok={res_w.get('ok')}")
            print("=" * 96)
        return 0 if res_w.get("ok") else 1

    if args.command == "lean4-kernel":
        from dream_mcp import VERSION
        from dreamland.lean4_proof_kernel import promote_pin05_v180_theorems, run_lean4_v180_audit

        root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        act_l4 = str(args.action or "audit")
        if act_l4 == "prove-pin05":
            res_l4 = promote_pin05_v180_theorems()
            res_l4["new_theorems"] = [t.to_dict() for t in res_l4.get("new_theorems") or []]
        else:
            res_l4 = run_lean4_v180_audit(
                repo_root=root, write_docs=bool(args.write_docs), force_uncached=bool(args.write_docs)
            )
        res_l4["action"] = act_l4
        rendered_l4 = json.dumps(res_l4, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_l4, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_l4)
        else:
            print("=" * 96)
            print(f"DREAMLAND LEAN4-KERNEL v{VERSION} | action={act_l4} | ok={res_l4.get('ok')}")
            print("=" * 96)
        return 0 if res_l4.get("ok") else 1

    if args.command == "egraph":
        from dream_mcp import VERSION
        from dreamland.egraph_canonicalizer import (
            ProofProducingEGraph,
            export_rewrite_chain_to_lean4_calc,
            run_egraph_v181_audit,
        )

        root_e = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        act_e = str(args.action or "audit")
        if act_e == "canonicalize":
            rec = ProofProducingEGraph().canonicalize_expr(str(args.expr), str(args.sort))
            res_e = {
                "ok": True,
                "expr": rec.expr,
                "sort": rec.sort,
                "canonical_expr": rec.canonical_expr,
                "soundness_guard": rec.soundness_guard,
                "enodes_used": rec.enodes_used,
                "rounds_run": rec.rounds_run,
                "steps": [{"lhs": s.lhs, "rhs": s.rhs, "rule": s.rule} for s in rec.steps],
            }
        elif act_e == "export-calc":
            res_e = export_rewrite_chain_to_lean4_calc(expr=str(args.expr), sort=str(args.sort))
        else:
            res_e = run_egraph_v181_audit(
                repo_root=root_e, write_docs=bool(args.write_docs), force_uncached=bool(args.write_docs)
            )
        res_e["action"] = act_e
        rendered_e = json.dumps(res_e, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_e, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_e)
        else:
            print("=" * 96)
            print(f"DREAMLAND EGRAPH v{VERSION} | action={act_e} | ok={res_e.get('ok')}")
            print("=" * 96)
        return 0 if res_e.get("ok") else 1

    if args.command == "field-collider":
        from dream_mcp import VERSION
        from dreamland.transcendental_field_collider import (
            CounterfactualActiveTieBreaker,
            DeltaCompleteIntervalSMT,
            WeakFormSpatiotemporalCollider,
            run_field_v182_audit,
        )

        root_f = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        act_f = str(args.action or "audit")
        if act_f == "discover-weak":
            res_f = WeakFormSpatiotemporalCollider().run_all(use_pysindy_probe=bool(args.use_pysindy))
        elif act_f == "verify-dreal":
            smt_f = DeltaCompleteIntervalSMT()
            ly_f = smt_f.certify_lyapunov_dissipation()
            ce_f = smt_f.refute_small_angle_with_counterexample_box()
            res_f = {"ok": bool(ly_f["ok"] and ce_f["ok"]), "lyapunov": ly_f, "counterexample": ce_f}
        elif act_f == "tie-break":
            res_f = CounterfactualActiveTieBreaker().select_optimal_intervention(n_worlds=1024)
        else:
            res_f = run_field_v182_audit(
                repo_root=root_f,
                write_docs=bool(args.write_docs),
                force_uncached=bool(args.write_docs or args.use_pysindy),
                use_pysindy_probe=bool(args.use_pysindy),
            )
        res_f["action"] = act_f
        rendered_f = json.dumps(res_f, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_f, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_f)
        else:
            print("=" * 96)
            print(f"DREAMLAND FIELD-COLLIDER v{VERSION} | action={act_f} | ok={res_f.get('ok')}")
            print("=" * 96)
        return 0 if res_f.get("ok") else 1

    if args.command == "fpga-wavefront":
        from dream_mcp import VERSION
        from dreamland.fpga_wavefront_compiler import (
            FPGAWavefrontCompiler,
            FormalRTLModelChecker,
            run_fpga_v183_audit,
        )

        root_g = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
        act_g = str(args.action or "audit")
        if act_g == "synthesize":
            comp_g = FPGAWavefrontCompiler()
            res_g = {
                **comp_g.compile_wiz_ir(),
                "rtl_checks": comp_g.inspect_rtl_files(root_g),
                "simulation": comp_g.simulate_16ch_cycle_accurate(),
            }
            if args.use_yowasp:
                res_g["yowasp_probe"] = FormalRTLModelChecker().run_optional_yowasp_probe(root_g)
                res_g["ok"] = bool(res_g["ok"] and res_g["rtl_checks"]["ok"] and res_g["simulation"]["ok"] and res_g["yowasp_probe"]["ok"])
            else:
                res_g["ok"] = bool(res_g["ok"] and res_g["rtl_checks"]["ok"] and res_g["simulation"]["ok"])
        elif act_g == "formal-bmc":
            chk_g = FormalRTLModelChecker()
            res_g = chk_g.verify_z3_bmc_and_kinduction()
            if args.use_yowasp:
                res_g["yowasp_probe"] = chk_g.run_optional_yowasp_probe(root_g)
                res_g["ok"] = bool(res_g["ok"] and res_g["yowasp_probe"]["ok"])
        else:
            res_g = run_fpga_v183_audit(
                repo_root=root_g,
                write_docs=bool(args.write_docs),
                force_uncached=bool(args.write_docs or args.use_yowasp),
                use_yowasp_probe=bool(args.use_yowasp),
            )
        res_g["action"] = act_g
        rendered_g = json.dumps(res_g, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(rendered_g, encoding="utf-8")
        if args.json:
            sys.stdout.write(rendered_g)
        else:
            print("=" * 96)
            print(f"DREAMLAND FPGA-WAVEFRONT v{VERSION} | action={act_g} | ok={res_g.get('ok')}")
            print("=" * 96)
        return 0 if res_g.get("ok") else 1

    from dreamland.bus_relay import DRPBusMultiplexer, GcloudWorkOrderBusStore

    bus = DRPBusMultiplexer(GcloudWorkOrderBusStore())
    if args.command == "pull-drp":
        wo_doc, gen, frame = bus.pull_downlink(args.wo_id, expected_generation=args.expected_generation)
        out_obj = {"wo_id": args.wo_id, "generation": gen, "drp_frame": frame.raw_frame, "title": wo_doc.get("title")}
        rendered = json.dumps(out_obj, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).write_text(rendered, encoding="utf-8")
        sys.stdout.write(rendered)
        return 0

    if args.command == "complete-drp":
        packet = strict_json_loads(Path(args.packet).read_text(encoding="utf-8"))
        res = bus.push_uplink_completion(
            wo_id=args.wo_id,
            commit_sha=args.commit_sha,
            summary=args.summary,
            awakening_packet=packet,
            expected_generation=args.expected_generation,
        )
        sys.stdout.write(json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n")
        return 0

    fetched = bus.service.get_work_order({"wo_id": args.wo_id})
    sys.stdout.write(json.dumps(fetched, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv and raw_argv[0] in _V2_SUBCOMMANDS:
        return _run_v2_subcommand(raw_argv)

    parser = argparse.ArgumentParser(
        prog="dreamland",
        description="Project Dreamland v2.0 — Autonomous Continuity & Discovery Engine (WP4)",
    )
    parser.add_argument("--hours", type=float, default=8.0, help="Elapsed overnight silence in hours")
    parser.add_argument("--seed", type=int, default=42, help="PRNG seed for homeostatic simulation")
    parser.add_argument("--receipt-out", type=str, default=None, help="Optional output path for strict JSON receipt")
    parser.add_argument("--ledger-out", type=str, default=None, help="Optional output path for bi-temporal ledger JSON")
    parser.add_argument("--json", action="store_true", help="Print strict JSON receipt to stdout")
    args = parser.parse_args(raw_argv)

    receipt = run_dreamland_cycle(
        hours=args.hours,
        seed=args.seed,
        receipt_path=args.receipt_out,
        ledger_path=args.ledger_out,
    )
    if args.json:
        sys.stdout.write(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n")
    else:
        _print_report(receipt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

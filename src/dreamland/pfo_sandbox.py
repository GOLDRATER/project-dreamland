"""Proposer-Falsifier-Oracle (PFO) sandbox with clean-room boundary probing and Alpha-Investing."""

from __future__ import annotations

import ast
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from dreamland.ast_mdl import (
    canonical_ast_sha256,
    compile_reference_spec,
    compute_semantic_mdl_bits,
    compute_total_mdl_score,
    extract_ast_integer_constants,
    extract_compare_constants,
    generate_ast_mutants,
    safe_eval_ast,
    safe_eval_ast_with_steps,
    validate_and_parse,
)
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.proposer import AutonomousProposer
from dreamland.simd_ast import DEFAULT_SIMD_COMPILER


class FosterStineAlphaGovernor:
    """Sequential Alpha-Investing martingale controller against repeated false discovery."""

    def __init__(
        self,
        initial_wealth: float = 0.08,
        bet_frac: float = 0.22,
        payout: float = 0.035,
        max_wealth: float = 0.14,
    ) -> None:
        self.wealth = float(initial_wealth)
        self.bet_frac = float(bet_frac)
        self.payout = float(payout)
        self.max_wealth = float(max_wealth)
        self.trials = 0

    def next_hurdle(self, base_kappa_bits: float = 8.0) -> tuple[float, float]:
        """Allocate alpha budget for the next trial and return ``(alpha_n, hurdle_bits)``."""
        self.trials += 1
        alpha_n = max(1e-5, self.wealth * self.bet_frac)
        hurdle_bits = float(base_kappa_bits) + math.log2(1.0 / alpha_n)
        return alpha_n, hurdle_bits

    def commit(self, alpha_n: float, consolidated: bool) -> None:
        """Update alpha-wealth after oracle acceptance or rejection."""
        if consolidated:
            self.wealth = min(self.max_wealth, self.wealth - alpha_n + self.payout)
        else:
            self.wealth = max(1e-5, self.wealth - alpha_n)


def build_adversarial_probe_grid(
    var_names: Sequence[str],
    pre_tree: ast.Expression,
    cand_tree: ast.Expression,
) -> list[dict[str, int]]:
    """Build clean-room probe grid injecting ``{c-1, c, c+1}`` boundaries from ``ast.Compare`` nodes."""
    compare_consts = extract_compare_constants(pre_tree) + extract_compare_constants(cand_tree)
    all_consts = extract_ast_integer_constants(pre_tree) + extract_ast_integer_constants(cand_tree)
    boundary_pts: set[int] = set()
    for c in compare_consts:
        if -50000 <= c <= 50000:
            boundary_pts.update({c - 1, c, c + 1})
    for c in all_consts:
        if 0 <= c <= 50000:
            boundary_pts.update({max(0, c - 1), c, c + 1})

    if len(var_names) == 1:
        var = var_names[0]
        base_1d = set(range(0, 60)) | {64, 73, 100, 127} | {p for p in boundary_pts if p >= 0}
        return [{var: x} for x in sorted(base_1d)]

    v1, v2 = var_names[0], var_names[1]
    v1_grid = sorted({0, 1, 10, 50, 100, 200, 250, 500, 1000, 1500} | {p for p in boundary_pts if p >= 0})
    small_ratios = sorted({c for c in all_consts if 1 <= c <= 64}) or [1, 10, 12]
    probes: list[dict[str, int]] = []
    seen: set[tuple[int, int]] = set()
    for x1 in v1_grid:
        v2_candidates: set[int] = {1, 100, 500, 1200, 2400, 10000}
        for p in compare_consts:
            if p > 0:
                v2_candidates.update({max(1, p - 1), p, p + 1})
        for k in small_ratios:
            for delta in (-1, 0, 1):
                if x1 * k + delta > 0:
                    v2_candidates.add(x1 * k + delta)
        for x2 in sorted(v2_candidates):
            if (x1, x2) not in seen:
                seen.add((x1, x2))
                probes.append({v1: x1, v2: x2})
    return probes


def run_clean_room_falsifier(
    var_names: Sequence[str],
    pre_tree: ast.Expression,
    cand_tree: ast.Expression,
    oracle_fn: Callable[[Mapping[str, int], int], int],
    *,
    extra_probes: Sequence[Mapping[str, int]] = (),
) -> dict[str, int] | None:
    """Return the first counterexample environment refuting ``cand_tree``, or ``None``."""
    grid = build_adversarial_probe_grid(var_names, pre_tree, cand_tree)
    for item in extra_probes:
        grid.append(dict(item))
    if not grid:
        return None
    pre_mask = DEFAULT_SIMD_COMPILER.eval_batch(pre_tree, grid)
    active_envs = [env for env, keep in zip(grid, pre_mask) if bool(keep)]
    if not active_envs:
        return None
    preds = DEFAULT_SIMD_COMPILER.eval_batch(cand_tree, active_envs)
    for env, pred in zip(active_envs, preds):
        if pred != int(oracle_fn(env, 0)):
            return dict(env)
    return None


def refine_cegis_boundary(
    var_names: Sequence[str],
    passing_anchors: Sequence[tuple[Mapping[str, int], int]],
    counterexample_env: Mapping[str, int],
    oracle_fn: Callable[[Mapping[str, int], int], int],
) -> list[tuple[dict[str, int], int]]:
    """Active CEGIS boundary refinement via ray bisection (2D) or prefix expansion (1D)."""
    cx_dict = dict(counterexample_env)
    new_points: list[tuple[dict[str, int], int]] = [(cx_dict, int(oracle_fn(cx_dict, 0)))]
    if len(var_names) != 2:
        var = var_names[0]
        cx_val = cx_dict[var]
        for k in range(0, min(cx_val + 2, 7)):
            pt = {var: k}
            new_points.append((pt, int(oracle_fn(pt, 0))))
        return new_points

    v1, v2 = var_names[0], var_names[1]
    cx1, cx2 = cx_dict[v1], cx_dict[v2]
    if cx1 <= 0 or cx2 % cx1 != 0:
        return new_points
    ratio_k = cx2 // cx1
    pos_v1 = [env[v1] for env, y in passing_anchors if y == 1 and env[v2] == env[v1] * ratio_k]
    if not pos_v1:
        return new_points

    lo = max(pos_v1)
    hi = cx1
    if lo >= hi:
        return new_points
    while hi - lo > 1:
        mid = (lo + hi) // 2
        mid_env = {v1: mid, v2: max(1, mid * ratio_k)}
        if int(oracle_fn(mid_env, 0)) == 1:
            lo = mid
        else:
            hi = mid
    lo_env = {v1: lo, v2: max(1, lo * ratio_k)}
    hi_env = {v1: hi, v2: max(1, hi * ratio_k)}
    new_points.append((lo_env, int(oracle_fn(lo_env, 0))))
    new_points.append((hi_env, int(oracle_fn(hi_env, 0))))
    return new_points


def audit_ast_mutants(
    cand_tree: ast.Expression,
    eval_envs: Sequence[Mapping[str, int]],
    oracle_fn: Callable[[Mapping[str, int], int], int],
) -> tuple[int, int, float]:
    """Run exhaustive single-point AST mutants and return ``(killed, total, kill_ratio)``."""
    mutants = generate_ast_mutants(cand_tree)
    if not mutants:
        return 0, 0, 1.0
    truth_vals = [int(oracle_fn(env, 0)) for env in eval_envs]
    killed = 0
    for m_tree in mutants:
        try:
            preds = DEFAULT_SIMD_COMPILER.eval_batch(m_tree, eval_envs)
            if any(p != t for p, t in zip(preds, truth_vals)):
                killed += 1
        except ZeroDivisionError:
            killed += 1
    return killed, len(mutants), killed / len(mutants)


@dataclass
class ResidualTask:
    """Formal or empirical overnight epistemic residual submitted to the PFO sandbox."""

    residual_id: str
    var_names: list[str]
    precondition_expr: str
    reference_source: str
    fn_name: str
    wake_anchors: list[dict[str, int]]
    forced_first_precondition: str | None = None
    forced_candidates: list[tuple[str, str, str]] | None = None
    max_rounds: int = 4
    tension: float = 3.0
    is_empirical_expectation: bool = False


@dataclass
class TaskOutcome:
    """Immutable PFO audit outcome for one residual task."""

    residual_id: str
    status: str
    synthesized_expr: str | None
    canonical_ast_sha256: str | None
    baseline_ast_bits: float
    candidate_ast_bits: float
    baseline_op_steps: int
    candidate_op_steps: int
    verified_mdl_gain_bits: float
    hurdle_bits: float
    witness_density: float
    counterexamples_found: int
    mutants_killed: int
    mutants_total: int
    mutation_kill_ratio: float
    is_empirical_expectation: bool
    rounds_executed: int
    round_logs: list[dict[str, Any]] = field(default_factory=list)


class PFOSandboxEngine:
    """Executes Gate 0-4 PFO discovery, falsification, mutation audit, and MDL gating."""

    def __init__(
        self,
        *,
        proposer: AutonomousProposer | None = None,
        governor: FosterStineAlphaGovernor | None = None,
        min_witness_density: float = 0.50,
        min_mutation_kill_ratio: float = 0.90,
        base_kappa_bits: float = 8.0,
        step_weight: float = 1.0,
    ) -> None:
        self.proposer = proposer or AutonomousProposer()
        self.governor = governor or FosterStineAlphaGovernor()
        self.min_witness_density = float(min_witness_density)
        self.min_mutation_kill_ratio = float(min_mutation_kill_ratio)
        self.base_kappa_bits = float(base_kappa_bits)
        self.step_weight = float(step_weight)

    def _select_mdl_envs(
        self,
        working_anchors: Sequence[tuple[dict[str, int], int]],
        adv_grid: Sequence[dict[str, int]],
        pre_tree: ast.Expression,
    ) -> list[dict[str, int]]:
        chosen: list[dict[str, int]] = []
        seen: set[tuple[tuple[str, int], ...]] = set()
        for env, _ in working_anchors:
            key = tuple(sorted(env.items()))
            if key not in seen and all(abs(v) <= 500 for v in env.values()):
                seen.add(key)
                chosen.append(dict(env))
        for env in adv_grid:
            if len(chosen) >= 16:
                break
            if not bool(safe_eval_ast(pre_tree, env)):
                continue
            key = tuple(sorted(env.items()))
            if key not in seen and all(abs(v) <= 50 for v in env.values()):
                seen.add(key)
                chosen.append(dict(env))
        if not chosen and working_anchors:
            chosen.append(dict(working_anchors[0][0]))
        return chosen

    def run_task(
        self,
        task: ResidualTask,
        ledger: BiTemporalChronosLedger,
    ) -> TaskOutcome:
        """Run all five PFO gates on ``task`` and record negative constraints in ``ledger``."""
        ref_spec = compile_reference_spec(task.reference_source, task.fn_name)
        oracle_fn = lambda env, ext=0, _s=ref_spec: _s(env, ext_drift=ext)

        # Gate 0: Cave-Wall Jacobian empirical sensitivity probe (before spending alpha-wealth)
        probe_env = task.wake_anchors[0]
        out_neg = oracle_fn(probe_env, -1)
        out_pos = oracle_fn(probe_env, 1)
        if out_neg != out_pos:
            return TaskOutcome(
                residual_id=task.residual_id,
                status="QUARANTINED_EMPIRICAL",
                synthesized_expr=None,
                canonical_ast_sha256=None,
                baseline_ast_bits=round(ref_spec.ast_bits, 4),
                candidate_ast_bits=0.0,
                baseline_op_steps=0,
                candidate_op_steps=0,
                verified_mdl_gain_bits=0.0,
                hurdle_bits=0.0,
                witness_density=0.0,
                counterexamples_found=0,
                mutants_killed=0,
                mutants_total=0,
                mutation_kill_ratio=0.0,
                is_empirical_expectation=task.is_empirical_expectation,
                rounds_executed=0,
                round_logs=[
                    {
                        "round": 0,
                        "event": "QUARANTINED_EMPIRICAL",
                        "detail": f"Output flips ({out_neg} vs {out_pos}) under unobserved state perturbation",
                    }
                ],
            )

        working_anchors: list[tuple[dict[str, int], int]] = [
            (dict(env), oracle_fn(env, 0)) for env in task.wake_anchors
        ]
        task_tabu = set(ledger.tabu_hashes_for(task.residual_id))
        round_logs: list[dict[str, Any]] = []
        max_rounds = (
            len(task.forced_candidates) if task.forced_candidates is not None else task.max_rounds
        )
        final_status = "REFUTED_PRUNED"
        zero_tree = validate_and_parse("0")

        for r_idx in range(1, max_rounds + 1):
            forced_label: str | None = None
            forced_expr: str | None = None
            if task.forced_candidates is not None:
                forced_label, active_pre_str, forced_expr = task.forced_candidates[r_idx - 1]
            elif r_idx == 1 and task.forced_first_precondition is not None:
                active_pre_str = task.forced_first_precondition
            else:
                active_pre_str = task.precondition_expr

            pre_tree = validate_and_parse(active_pre_str)
            alpha_n, hurdle_bits = self.governor.next_hurdle(base_kappa_bits=self.base_kappa_bits)

            # Gate 1: Non-vacuity witness-density check
            pre_probes = build_adversarial_probe_grid(task.var_names, pre_tree, zero_tree)
            pre_mask = DEFAULT_SIMD_COMPILER.eval_batch(pre_tree, pre_probes)
            density = sum(1 for keep in pre_mask if bool(keep)) / max(1, len(pre_probes))
            if density < self.min_witness_density:
                self.governor.commit(alpha_n, consolidated=False)
                h_vac = canonical_ast_sha256(pre_tree, zero_tree)
                task_tabu.add(h_vac)
                ledger.record_tabu(
                    residual_id=task.residual_id,
                    round_idx=r_idx,
                    canonical_ast_sha256=h_vac,
                    precondition_expr=active_pre_str,
                    rejected_expr="0",
                    failure_mode="VACUOUS_SPEC_GAMING",
                    witness=f"density={density:.4f} < {self.min_witness_density:.2f}",
                )
                round_logs.append(
                    {
                        "round": r_idx,
                        "event": "REJECTED_VACUOUS_SPEC",
                        "density": round(density, 4),
                        "alpha_wealth": round(self.governor.wealth, 5),
                    }
                )
                continue

            if forced_expr is not None and forced_label is not None:
                proposal: tuple[str, str] | None = (forced_label, forced_expr)
            else:
                proposal = self.proposer.propose(task.var_names, working_anchors, task_tabu, pre_tree)

            if proposal is None:
                self.governor.commit(alpha_n, consolidated=False)
                final_status = "REFUTED_PRUNED"
                round_logs.append(
                    {
                        "round": r_idx,
                        "event": "REFUTED_PRUNED",
                        "detail": "No valid low-MDL hypothesis survived tabu constraints",
                        "alpha_wealth": round(self.governor.wealth, 5),
                    }
                )
                break

            synth_label, cand_expr = proposal
            cand_tree = validate_and_parse(cand_expr)
            ast_hash = canonical_ast_sha256(pre_tree, cand_tree)

            # Gate 2: Clean-room adversarial falsifier + active boundary bisection
            adv_grid = build_adversarial_probe_grid(task.var_names, pre_tree, cand_tree)
            counterexample = run_clean_room_falsifier(
                task.var_names,
                pre_tree,
                cand_tree,
                oracle_fn,
            )
            if counterexample is not None:
                self.governor.commit(alpha_n, consolidated=False)
                task_tabu.add(ast_hash)
                pred_v = safe_eval_ast(cand_tree, counterexample)
                true_v = oracle_fn(counterexample, 0)
                witness_str = f"{counterexample} (pred={pred_v}, oracle={true_v})"
                ledger.record_tabu(
                    residual_id=task.residual_id,
                    round_idx=r_idx,
                    canonical_ast_sha256=ast_hash,
                    precondition_expr=active_pre_str,
                    rejected_expr=cand_expr,
                    failure_mode="FALSIFIER_COUNTEREXAMPLE",
                    witness=witness_str,
                )
                refined = refine_cegis_boundary(task.var_names, working_anchors, counterexample, oracle_fn)
                for env_new, y_new in refined:
                    if (env_new, y_new) not in working_anchors:
                        working_anchors.append((env_new, y_new))
                round_logs.append(
                    {
                        "round": r_idx,
                        "event": "REFUTED_COUNTEREXAMPLE",
                        "strategy": synth_label,
                        "expr": cand_expr,
                        "witness": witness_str,
                        "cegis_added": len(refined),
                        "alpha_wealth": round(self.governor.wealth, 5),
                    }
                )
                continue

            # Gate 3: Exhaustive single-point AST mutation-kill audit
            kill_envs = [env for env, _ in working_anchors] + [
                env for env in adv_grid[:80] if bool(safe_eval_ast(pre_tree, env))
            ]
            killed, total_mutants, kill_ratio = audit_ast_mutants(cand_tree, kill_envs, oracle_fn)
            if kill_ratio < self.min_mutation_kill_ratio:
                self.governor.commit(alpha_n, consolidated=False)
                task_tabu.add(ast_hash)
                ledger.record_tabu(
                    residual_id=task.residual_id,
                    round_idx=r_idx,
                    canonical_ast_sha256=ast_hash,
                    precondition_expr=active_pre_str,
                    rejected_expr=cand_expr,
                    failure_mode="MUTATION_SURVIVAL_LEAK",
                    witness=f"killed={killed}/{total_mutants} ({kill_ratio:.4f})",
                )
                round_logs.append(
                    {
                        "round": r_idx,
                        "event": "REJECTED_MUTATION_LEAK",
                        "strategy": synth_label,
                        "expr": cand_expr,
                        "mutants_killed": killed,
                        "mutants_total": total_mutants,
                        "alpha_wealth": round(self.governor.wealth, 5),
                    }
                )
                continue

            # Gate 4: Symmetric semantic AST + log2(1 + operational steps) MDL vs Foster-Stine hurdle
            mdl_envs = self._select_mdl_envs(working_anchors, adv_grid, pre_tree)
            base_steps = 0
            cand_steps = 0
            for env in mdl_envs:
                _, b_steps = ref_spec.eval_with_steps(env, ext_drift=0)
                _, c_steps = safe_eval_ast_with_steps(cand_tree, env)
                base_steps += b_steps
                cand_steps += c_steps

            cand_ast_bits = compute_semantic_mdl_bits(cand_tree)
            base_total_mdl = compute_total_mdl_score(ref_spec.ast_bits, base_steps, self.step_weight)
            cand_total_mdl = compute_total_mdl_score(cand_ast_bits, cand_steps, self.step_weight)
            delta_mdl = base_total_mdl - cand_total_mdl

            if delta_mdl < hurdle_bits:
                self.governor.commit(alpha_n, consolidated=False)
                task_tabu.add(ast_hash)
                ledger.record_tabu(
                    residual_id=task.residual_id,
                    round_idx=r_idx,
                    canonical_ast_sha256=ast_hash,
                    precondition_expr=active_pre_str,
                    rejected_expr=cand_expr,
                    failure_mode="INSUFFICIENT_MDL_GAIN",
                    witness=f"gain={delta_mdl:.2f}b < hurdle={hurdle_bits:.2f}b",
                )
                round_logs.append(
                    {
                        "round": r_idx,
                        "event": "REJECTED_ALPHA_MDL_GATE",
                        "strategy": synth_label,
                        "expr": cand_expr,
                        "delta_mdl_bits": round(delta_mdl, 4),
                        "hurdle_bits": round(hurdle_bits, 4),
                        "alpha_wealth": round(self.governor.wealth, 5),
                    }
                )
                return TaskOutcome(
                    residual_id=task.residual_id,
                    status="PARKED_LOW_COMPRESSION",
                    synthesized_expr=None,
                    canonical_ast_sha256=ast_hash,
                    baseline_ast_bits=round(ref_spec.ast_bits, 4),
                    candidate_ast_bits=round(cand_ast_bits, 4),
                    baseline_op_steps=base_steps,
                    candidate_op_steps=cand_steps,
                    verified_mdl_gain_bits=round(delta_mdl, 4),
                    hurdle_bits=round(hurdle_bits, 4),
                    witness_density=round(density, 4),
                    counterexamples_found=0,
                    mutants_killed=killed,
                    mutants_total=total_mutants,
                    mutation_kill_ratio=round(kill_ratio, 4),
                    is_empirical_expectation=task.is_empirical_expectation,
                    rounds_executed=r_idx,
                    round_logs=round_logs,
                )

            self.governor.commit(alpha_n, consolidated=True)
            round_logs.append(
                {
                    "round": r_idx,
                    "event": "CONSOLIDATED",
                    "strategy": synth_label,
                    "expr": cand_expr,
                    "sha256": ast_hash,
                    "delta_mdl_bits": round(delta_mdl, 4),
                    "hurdle_bits": round(hurdle_bits, 4),
                    "mutants_killed": killed,
                    "mutants_total": total_mutants,
                    "alpha_wealth": round(self.governor.wealth, 5),
                }
            )
            return TaskOutcome(
                residual_id=task.residual_id,
                status="CONSOLIDATED",
                synthesized_expr=cand_expr,
                canonical_ast_sha256=ast_hash,
                baseline_ast_bits=round(ref_spec.ast_bits, 4),
                candidate_ast_bits=round(cand_ast_bits, 4),
                baseline_op_steps=base_steps,
                candidate_op_steps=cand_steps,
                verified_mdl_gain_bits=round(delta_mdl, 4),
                hurdle_bits=round(hurdle_bits, 4),
                witness_density=round(density, 4),
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total_mutants,
                mutation_kill_ratio=round(kill_ratio, 4),
                is_empirical_expectation=task.is_empirical_expectation,
                rounds_executed=r_idx,
                round_logs=round_logs,
            )

        return TaskOutcome(
            residual_id=task.residual_id,
            status=final_status,
            synthesized_expr=None,
            canonical_ast_sha256=None,
            baseline_ast_bits=round(ref_spec.ast_bits, 4),
            candidate_ast_bits=0.0,
            baseline_op_steps=0,
            candidate_op_steps=0,
            verified_mdl_gain_bits=0.0,
            hurdle_bits=0.0,
            witness_density=0.0,
            counterexamples_found=sum(1 for log in round_logs if log["event"] == "REFUTED_COUNTEREXAMPLE"),
            mutants_killed=0,
            mutants_total=0,
            mutation_kill_ratio=0.0,
            is_empirical_expectation=task.is_empirical_expectation,
            rounds_executed=len(round_logs),
            round_logs=round_logs,
        )

    def run_tasks(
        self,
        tasks: Sequence[ResidualTask],
        ledger: BiTemporalChronosLedger,
    ) -> list[TaskOutcome]:
        """Execute PFO audits sequentially across ``tasks`` sharing one alpha-wealth governor."""
        return [self.run_task(task, ledger) for task in tasks]

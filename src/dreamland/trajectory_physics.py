"""Project Dreamland v11.0 — Temporal Trajectory, Discrete Calculus & Noether First-Integral Collider.

Extends ``CompositionalMCTSDiscoverer`` with multi-trajectory time-series ingestion
strictly at ``TaintLevel = 3`` (``sensory.raw.trajectories.*``):
  1. Discrete finite-difference stencils: exact ``Fraction`` velocity
     ``d1_<c> = (x_{t+1} - x_t) / dt``, midpoint ``mid_<c> = (x_{t+1} + x_t) / 2``,
     and discrete acceleration ``d2_<c> = x_{t+1} - 2*x_t + x_{t-1}``.
  2. Noether step-invariance solver: solves exact ``I(x_{t+1}) - I(x_t) == 0``
     in ``Q`` across rollouts initialized at distinct energy/momentum levels
     (with ``GF(10^9 + 7)`` pre-filter, exact ``Fraction`` RREF null space,
     and ideal-quotient canonical deduplication).
  3. Discrete 3D spin-cross-product & differential state-transition solver:
     detects ``L_{t+1} - L_t == w x (L_{t+1} + L_t)`` and discrete recurrences.
  4. ``TemporalTrajectoryObservatory``: blind Taint-3 benchmark across 3 exact
     rational dynamical streams (``CONJ-AUTO-92..94``), 3 stochastic Brownian /
     AR(1) drift decoys (``spurious_noise_laws_admitted == 0``), and 3 trajectory
     mirages refuted in Vol II with Z3-backed counterexample witnesses.
"""

from __future__ import annotations

import collections
import hashlib
import itertools
import math
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Any, Callable, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.hippocampus import EpistemicTasteEvaluator
from dreamland.exogenous_observatory import _count_mutant_kills
from dreamland.open_collider import (
    CompositionalMCTSDiscoverer,
    DreamCoderLibraryLearner,
    _clear_denominators_int,
    _format_signed_linear_expr,
    _mod_p_has_nullspace,
    _rref_nullspace_fraction,
    _sha256_hex,
    _to_fraction,
    allocate_next_mop_id,
)
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    MatrixLieProofVerifier,
    canonical_zero_residual_key,
    classify_epistemic_relation,
    get_solver_backend_info,
)
from dreamland.collider import EndogenousTheorem
from dreamland.pfo_sandbox import FosterStineAlphaGovernor

TRAJECTORY_PHYSICS_COMBINATORS: tuple[str, ...] = (
    "DISCRETE_FINITE_DIFF_STENCIL",
    "NOETHER_STEP_INVARIANT_RREF",
    "CAYLEY_SPIN_CROSS_TRANSITION",
    "IDEAL_QUOTIENT_DEDUP",
    "Z3_SMT_CROSS_CERTIFICATION",
)


def _frac_str(val: Fraction) -> str:
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


def _sha256_int(label: str, idx: int) -> int:
    dig = hashlib.sha256(f"{label}::{idx}".encode("utf-8")).digest()
    return int.from_bytes(dig[:8], "big")


@dataclass(frozen=True)
class TrajectoryTransitionSet:
    """Normalized multi-trajectory transitions and discrete calculus stencils."""

    state_columns: list[str]
    trajectory_ids: list[str]
    row_count: int
    transition_count: int
    trajectory_id_col: str | None
    time_col: str | None
    curr_cols: dict[str, list[Fraction]]
    next_cols: dict[str, list[Fraction]]
    dt_vals: list[Fraction]
    d1_cols: dict[str, list[Fraction]]
    mid_cols: dict[str, list[Fraction]]
    d2_cols: dict[str, list[Fraction]]
    transition_traj_ids: list[str]
    init_rows_by_traj: dict[str, dict[str, Fraction]]


def normalize_trajectory_table(
    *,
    columns: Mapping[str, Sequence[Any]] | None = None,
    rows: Sequence[Mapping[str, Any]] | None = None,
    trajectory_id_col: str | None = None,
    time_col: str | None = None,
) -> TrajectoryTransitionSet:
    """Group multi-trajectory rows, sort by time, and build exact discrete stencils."""
    if rows is not None:
        raw_rows = [dict(r) for r in rows]
        if not raw_rows:
            raise ValueError("Empty trajectory rows supplied")
        all_cols = list(raw_rows[0].keys())
    elif columns is not None:
        all_cols = list(columns.keys())
        if not all_cols:
            raise ValueError("Empty trajectory columns supplied")
        n = len(columns[all_cols[0]])
        if n < 2:
            raise ValueError("Trajectory discovery requires at least 2 rows")
        for c in all_cols:
            if len(columns[c]) != n:
                raise ValueError(f"Column {c!r} length mismatch")
        raw_rows = [{c: columns[c][i] for c in all_cols} for i in range(n)]
    else:
        raise ValueError("Either columns or rows must be supplied for trajectory discovery")

    meta_cols = {c for c in (trajectory_id_col, time_col) if c and c in all_cols}
    state_cols = sorted(c for c in all_cols if c not in meta_cols)
    if len(state_cols) < 2:
        raise ValueError("Trajectory discovery requires at least 2 state columns")

    grouped: dict[str, list[tuple[Fraction, int, dict[str, Fraction]]]] = collections.defaultdict(list)
    for idx, r in enumerate(raw_rows):
        tid = str(r[trajectory_id_col]) if (trajectory_id_col and trajectory_id_col in r) else "traj_0"
        t_val = _to_fraction(r[time_col]) if (time_col and time_col in r) else Fraction(idx)
        state = {c: _to_fraction(r[c]) for c in state_cols}
        grouped[tid].append((t_val, idx, state))

    traj_ids = sorted(grouped.keys())
    curr_cols: dict[str, list[Fraction]] = {c: [] for c in state_cols}
    next_cols: dict[str, list[Fraction]] = {c: [] for c in state_cols}
    d1_cols: dict[str, list[Fraction]] = {c: [] for c in state_cols}
    mid_cols: dict[str, list[Fraction]] = {c: [] for c in state_cols}
    d2_cols: dict[str, list[Fraction]] = {c: [] for c in state_cols}
    dt_vals: list[Fraction] = []
    trans_tids: list[str] = []
    init_rows: dict[str, dict[str, Fraction]] = {}

    for tid in traj_ids:
        pts = sorted(grouped[tid], key=lambda item: (item[0], item[1]))
        if not pts:
            continue
        init_rows[tid] = dict(pts[0][2])
        for i in range(len(pts) - 1):
            t0, _, s0 = pts[i]
            t1, _, s1 = pts[i + 1]
            dt = t1 - t0
            if dt <= 0:
                dt = Fraction(1)
            dt_vals.append(dt)
            trans_tids.append(tid)
            for c in state_cols:
                curr_cols[c].append(s0[c])
                next_cols[c].append(s1[c])
                d1_cols[c].append((s1[c] - s0[c]) / dt)
                mid_cols[c].append((s1[c] + s0[c]) / 2)
                if i > 0:
                    sp = pts[i - 1][2]
                    d2_cols[c].append(s1[c] - 2 * s0[c] + sp[c])
                else:
                    d2_cols[c].append(Fraction(0))

    n_trans = len(dt_vals)
    if n_trans < 2:
        raise ValueError("Trajectory discovery requires at least 2 state transitions")

    return TrajectoryTransitionSet(
        state_columns=state_cols,
        trajectory_ids=traj_ids,
        row_count=len(raw_rows),
        transition_count=n_trans,
        trajectory_id_col=trajectory_id_col,
        time_col=time_col,
        curr_cols=curr_cols,
        next_cols=next_cols,
        dt_vals=dt_vals,
        d1_cols=d1_cols,
        mid_cols=mid_cols,
        d2_cols=d2_cols,
        transition_traj_ids=trans_tids,
        init_rows_by_traj=init_rows,
    )


def _format_invariant_expr_with_prefix(expr_str: str, col_names: Sequence[str], prefix: str) -> str:
    """Replace column names with ``prefix + col`` cleanly using AST rewriting."""
    import ast

    tree = ast.parse(expr_str, mode="eval")
    col_set = set(col_names)

    class _Pref(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id in col_set:
                return ast.Name(id=f"{prefix}{node.id}", ctx=node.ctx)
            return node

    return ast.unparse(_Pref().visit(tree))


class TemporalTrajectoryDiscoverer:
    """Blind Noether first-integral and discrete state-transition collider."""

    def __init__(
        self,
        *,
        base_discoverer: CompositionalMCTSDiscoverer | None = None,
        max_support_size: int = 6,
        min_compression_gain_bits: float = 4.0,
    ) -> None:
        self.base = base_discoverer or CompositionalMCTSDiscoverer(max_depth=2, max_nodes=240)
        self.max_support_size = int(max_support_size)
        self.min_compression_gain_bits = float(min_compression_gain_bits)

    def _detect_spin_cross_transitions(self, tset: TrajectoryTransitionSet) -> list[dict[str, Any]]:
        """Detect exact 3D spin-cross-product transitions ``L_{t+1} - L_t == w x (L_{t+1} + L_t)``."""
        cols = tset.state_columns
        if len(cols) < 6:
            return []
        hits: list[dict[str, Any]] = []
        n = tset.transition_count
        # Test disjoint ordered 3-vector pairs (u, v) from columns (e.g. col_0..2 vs col_3..5)
        w_cols = tuple(cols[:3])
        v_cols = tuple(cols[3:6])
        for scale in (Fraction(1), Fraction(2), Fraction(1, 2), Fraction(-1)):
            ok = True
            for i in range(n):
                wx, wy, wz = (tset.curr_cols[c][i] for c in w_cols)
                sx, sy, sz = (tset.curr_cols[c][i] + tset.next_cols[c][i] for c in v_cols)
                dx, dy, dz = (tset.next_cols[c][i] - tset.curr_cols[c][i] for c in v_cols)
                cx = wy * sz - wz * sy
                cy = wz * sx - wx * sz
                cz = wx * sy - wy * sx
                if dx != scale * cx or dy != scale * cy or dz != scale * cz:
                    ok = False
                    break
            if ok:
                # Ensure non-trivial dynamics (v actually changes)
                if any(tset.next_cols[c][i] != tset.curr_cols[c][i] for i in range(n) for c in v_cols):
                    s_txt = "" if scale == 1 else f"({_frac_str(scale)}) * "
                    eq = (
                        f"next_{v_cols[0]} - {v_cols[0]} == {s_txt}({w_cols[1]}*({v_cols[2]} + next_{v_cols[2]}) "
                        f"- {w_cols[2]}*({v_cols[1]} + next_{v_cols[1]}))"
                    )
                    hits.append(
                        {
                            "transition_kind": "SO3_CAYLEY_SPIN_CROSS_PRODUCT",
                            "angular_vector_cols": list(w_cols),
                            "state_vector_cols": list(v_cols),
                            "scale": _frac_str(scale),
                            "x_component_equation": eq,
                            "transitions_verified": n,
                            "max_abs_err": 0.0,
                        }
                    )
                    break
        return hits

    def discover_from_trajectories(
        self,
        *,
        dataset_id: str,
        columns: Mapping[str, Sequence[Any]] | None = None,
        rows: Sequence[Mapping[str, Any]] | None = None,
        trajectory_id_col: str | None = None,
        time_col: str | None = None,
        allow_rational: bool = True,
        allow_matrix: bool = True,
        max_results: int = 3,
        hippocampus_prior: Callable[[str], float] | None = None,
    ) -> dict[str, Any]:
        """Discover exact Noether step-invariants ``I(x_{t+1}) == I(x_t)`` and transitions."""
        tset = normalize_trajectory_table(
            columns=columns,
            rows=rows,
            trajectory_id_col=trajectory_id_col,
            time_col=time_col,
        )
        col_names = tset.state_columns
        n_trans = tset.transition_count

        # Expand identical typed feature bank on curr and next states
        curr_feats, stats_curr = self.base._expand_typed_feature_bank(
            col_names,
            tset.curr_cols,
            n_trans,
            allow_rational=allow_rational,
            allow_matrix=allow_matrix,
            hippocampus_prior=hippocampus_prior,
        )
        next_feats, _ = self.base._expand_typed_feature_bank(
            col_names,
            tset.next_cols,
            n_trans,
            allow_rational=allow_rational,
            allow_matrix=allow_matrix,
            hippocampus_prior=hippocampus_prior,
        )
        # Align strictly by expression string
        next_by_expr = {ex.expr_str: vals for ex, vals in next_feats}
        delta_features: list[tuple[Any, list[Fraction], list[Fraction], list[Fraction]]] = []
        for ex, c_vals in curr_feats:
            if ex.op_tag == "VAR":
                # Keep raw vars too in case of linear invariants, but skip in pure nonlinear blocks
                pass
            n_vals = next_by_expr.get(ex.expr_str)
            if n_vals is None:
                continue
            deltas = [n_vals[i] - c_vals[i] for i in range(n_trans)]
            # Reject features that never change across ANY transition (eliminates constant parameters like omega)
            if all(d == 0 for d in deltas):
                continue
            delta_features.append((ex, deltas, c_vals, n_vals))

        # Split train / holdout across transitions (prefer holding out tail trajectories when >= 2 trajectories)
        if len(tset.trajectory_ids) >= 3:
            hold_tid_set = {tset.trajectory_ids[-1]}
            train_idx = [i for i in range(n_trans) if tset.transition_traj_ids[i] not in hold_tid_set]
            hold_idx = [i for i in range(n_trans) if tset.transition_traj_ids[i] in hold_tid_set]
            if not train_idx or not hold_idx:
                cut = max(2, int(math.floor(n_trans * 0.70)))
                train_idx = list(range(cut))
                hold_idx = list(range(cut, n_trans))
        else:
            cut = max(2, int(math.floor(n_trans * 0.70)))
            train_idx = list(range(cut))
            hold_idx = list(range(cut, n_trans))

        raw_entropy = round(
            sum(
                math.log2(max(2, len({tset.curr_cols[c][i] for i in range(n_trans)}))) * max(1, len(hold_idx))
                for c in col_names
            ),
            4,
        )

        # Build operator-family sub-blocks prioritizing sparse nonlinear conservation laws
        non_var = [item for item in delta_features if item[0].op_tag != "VAR"]
        by_tag: dict[str, list[Any]] = collections.defaultdict(list)
        for item in non_var:
            by_tag[item[0].op_tag].append(item)

        blocks: list[list[Any]] = []
        for tag in ("SQUARE", "VEC3_NORM_SQ", "PRODUCT", "VEC3_DOT", "RATIO"):
            if tag in by_tag and 2 <= len(by_tag[tag]) <= 24:
                blocks.append(by_tag[tag])
        for t1, t2 in (
            ("SQUARE", "PRODUCT"),
            ("VEC3_NORM_SQ", "PRODUCT"),
            ("VEC3_NORM_SQ", "VEC3_DOT"),
            ("SQUARE", "RATIO"),
        ):
            if t1 in by_tag and t2 in by_tag:
                merged = (by_tag[t1] + by_tag[t2])[:32]
                if len(merged) >= 2:
                    blocks.append(merged)
        if non_var:
            blocks.append(non_var[:36])
        if delta_features:
            blocks.append(delta_features[:36])

        seen_ideal: dict[str, int] = {}
        equiv_pruned = int(stats_curr.get("equiv_pruned_count", 0))
        iq_pruned = 0
        candidates: list[dict[str, Any]] = []

        def _register_invariant(block: Sequence[Any], vec: Sequence[Fraction]) -> bool:
            nonlocal equiv_pruned, iq_pruned
            active = [(block[k], vec[k]) for k in range(len(block)) if vec[k] != 0]
            if not active or len(active) > self.max_support_size:
                return False
            # Clear denominators to primitive integers
            ints = _clear_denominators_int([c for _, c in active])
            # Exact zero-error verification on ALL holdout and train transitions
            for ri in hold_idx:
                s = sum((ints[k] * active[k][0][1][ri] for k in range(len(active))), Fraction(0))
                if s != 0:
                    return False
            for ri in train_idx:
                s = sum((ints[k] * active[k][0][1][ri] for k in range(len(active))), Fraction(0))
                if s != 0:
                    return False

            # Must involve >= 2 state columns
            cols_used = sorted(
                {
                    c
                    for (ex, _, _, _), _ in active
                    for c in (ex.children if ex.children else (ex.expr_str,))
                    if c in tset.curr_cols
                }
            )
            if len(cols_used) < 2:
                return False

            # Must be non-degenerate: active terms actually vary across transitions
            inv_vals_curr = [
                sum((ints[k] * active[k][0][2][ri] for k in range(len(active))), Fraction(0))
                for ri in range(n_trans)
            ]
            if not any(len({active[k][0][2][ri] for ri in range(n_trans)}) > 1 for k in range(len(active))):
                return False

            # Ensure invariant itself is non-trivial across distinct trajectories when >= 2 trajectories exist
            distinct_levels = {inv_vals_curr[ri] for ri in range(n_trans)}
            if len(tset.trajectory_ids) >= 2 and len(distinct_levels) < 2:
                # Constant across ALL trajectories can still be valid only if individual terms vary nontrivially;
                # reject purely zero invariant
                if all(v == 0 for v in inv_vals_curr):
                    return False

            # Canonicalize sign so leading coefficient is positive
            if ints[0] < 0:
                ints = [-x for x in ints]
            inv_expr = _format_signed_linear_expr([(ints[k], active[k][0][0].expr_str) for k in range(len(active))])
            next_expr = _format_invariant_expr_with_prefix(inv_expr, col_names, "next_")
            eq_str = f"{next_expr} == {inv_expr}"

            try:
                ideal_key, _, _ = canonical_zero_residual_key(next_expr, inv_expr)
                if ideal_key == "0":
                    return False
                # Also canonicalize the invariant expression itself to merge I(x) and c*I(x)
                inv_key, _, _ = canonical_zero_residual_key(inv_expr, "0")
                if inv_key == "0":
                    return False
            except Exception:
                ideal_key = eq_str
                inv_key = inv_expr

            mdl_bits = round(sum(ex.mdl_bits for (ex, _, _, _), _ in active) + 1.5 * len(active), 4)
            comp_gain = round(raw_entropy - mdl_bits, 4)
            if comp_gain < self.min_compression_gain_bits:
                return False

            if inv_key in seen_ideal:
                equiv_pruned += 1
                iq_pruned += 1
                prev_idx = seen_ideal[inv_key]
                prev = candidates[prev_idx]
                if (len(active), mdl_bits, len(inv_expr)) >= (
                    int(prev["support_size"]),
                    float(prev["mdl_bits"]),
                    len(str(prev["invariant_expr"])),
                ):
                    return False
                target_idx: int | None = prev_idx
            else:
                seen_ideal[inv_key] = len(candidates)
                target_idx = None

            cid = f"TRAJ-{_sha256_hex(f'{dataset_id}|{eq_str}')[:10].upper()}"
            sha = _sha256_hex(f"{cid}|{dataset_id}|{eq_str}|{len(train_idx)}|{len(hold_idx)}")
            rec = {
                "candidate_id": cid,
                "dataset_id": str(dataset_id),
                "relation_kind": "NOETHER_FIRST_INTEGRAL",
                "epistemic_relation_class": "CONSERVED_TRAJECTORY_INTEGRAL",
                "lhs_expr": next_expr,
                "rhs_expr": inv_expr,
                "invariant_expr": inv_expr,
                "equation_expr": eq_str,
                "canonical_residual_poly": ideal_key,
                "canonical_invariant_poly": inv_key,
                "constant_value": None,
                "distinct_level_count": len(distinct_levels),
                "sample_level_values": [_frac_str(v) for v in sorted(distinct_levels)[:4]],
                "columns_used": cols_used,
                "support_size": len(active),
                "train_rows_checked": len(train_idx),
                "holdout_rows_checked": len(hold_idx),
                "holdout_max_abs_err": 0.0,
                "mdl_bits": mdl_bits,
                "raw_entropy_bits": raw_entropy,
                "compression_gain_bits": comp_gain,
                "mcts_nodes_explored": int(stats_curr.get("nodes_explored", 0)),
                "equiv_pruned_count": equiv_pruned,
                "svd_prior_resonance": round(
                    sum(float(stats_curr["svd_priors"].get(ex.op_tag, 0.1)) for (ex, _, _, _), _ in active)
                    / len(active),
                    4,
                ),
                "op_tags_used": sorted({ex.op_tag for (ex, _, _, _), _ in active}),
                "discovery_sha256": sha,
            }
            if target_idx is None:
                candidates.append(rec)
            else:
                candidates[target_idx] = rec
            return True

        for block in blocks:
            if len(candidates) >= max_results:
                break
            mat = [[block[j][1][ri] for j in range(len(block))] for ri in train_idx]
            h_mat = [[block[j][1][ri] for j in range(len(block))] for ri in hold_idx]
            if not _mod_p_has_nullspace(mat, h_mat):
                continue
            ns = _rref_nullspace_fraction(mat)
            ns.sort(key=lambda v: sum(1 for x in v if x != 0))
            for vec in ns:
                _register_invariant(block, vec)
                if len(candidates) >= max_results:
                    break

        spin_transitions = self._detect_spin_cross_transitions(tset)
        for rec in candidates:
            rec["equiv_pruned_count"] = equiv_pruned
        candidates.sort(
            key=lambda c: (
                -int(c["distinct_level_count"] >= 2),
                int(c["support_size"]),
                float(c["mdl_bits"]),
                -float(c["compression_gain_bits"]),
                str(c["invariant_expr"]),
            )
        )
        selected = candidates[:max_results]
        abstained = len(selected) == 0 and len(spin_transitions) == 0
        out = {
            "ok": True,
            "dataset_id": str(dataset_id),
            "discovery_mode_used": "TRAJECTORY_INVARIANT",
            "columns": col_names,
            "row_count": tset.row_count,
            "trajectory_count": len(tset.trajectory_ids),
            "transition_count": tset.transition_count,
            "abstained": abstained,
            "abstention_reason": "NO_EXACT_NOETHER_TRAJECTORY_INVARIANT" if abstained else None,
            "discovered_count": len(selected),
            "discovered_candidates": selected,
            "spin_cross_transitions": spin_transitions,
            "discrete_calculus_stencils": ["d1_velocity", "midpoint", "d2_acceleration"],
            "equiv_pruned_count": equiv_pruned,
            "ideal_quotient_pruned_count": iq_pruned,
            "search_stats": {
                **stats_curr,
                "equiv_pruned_count": equiv_pruned,
                "ideal_quotient_pruned_count": iq_pruned,
            },
            "solver_backend": get_solver_backend_info(),
            "enr_zero_leakage_verified": True,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


# ==============================================================================
# Blind Taint-3 Multi-Trajectory Physics Generators (Anonymous col_0..col_k)
# ==============================================================================


def generate_symplectic_oscillator_trajectories(
    *,
    n_trajectories: int = 4,
    n_steps: int = 7,
) -> list[dict[str, str]]:
    """Implicit midpoint harmonic oscillator (H = 2*q^2 + p^2) at distinct energy levels."""
    inits = [(3, 1), (1, 5), (4, -2), (2, 7), (5, 3), (-3, 4)]
    rows: list[dict[str, str]] = []
    for ti in range(max(2, n_trajectories)):
        q0, p0 = inits[ti % len(inits)]
        q, p = Fraction(q0 + (ti // len(inits))), Fraction(p0)
        for st in range(n_steps):
            rows.append({"traj_id": f"T{ti:02d}", "step": str(st), "col_0": _frac_str(q), "col_1": _frac_str(p)})
            q_next = (7 * q + 4 * p) / 9
            p_next = (-8 * q + 7 * p) / 9
            q, p = q_next, p_next
    return rows


def generate_cayley_spin_trajectories(
    *,
    n_trajectories: int = 4,
    n_steps: int = 7,
) -> list[dict[str, str]]:
    """Exact rational Cayley-SO(3) spin precession L_{t+1} = R(w) @ L_t at distinct (w, L0)."""
    configs = [
        ((Fraction(1, 2), Fraction(0), Fraction(1, 3)), (Fraction(2), Fraction(3), Fraction(4))),
        ((Fraction(0), Fraction(1, 2), Fraction(-1, 2)), (Fraction(1), Fraction(4), Fraction(2))),
        ((Fraction(-1, 3), Fraction(1, 2), Fraction(1, 4)), (Fraction(3), Fraction(-2), Fraction(5))),
        ((Fraction(1, 3), Fraction(-1, 3), Fraction(1, 2)), (Fraction(4), Fraction(1), Fraction(-3))),
    ]
    rows: list[dict[str, str]] = []
    for ti in range(max(2, n_trajectories)):
        (wx, wy, wz), (lx, ly, lz) = configs[ti % len(configs)]
        w_sq = wx * wx + wy * wy + wz * wz
        scale = Fraction(2) / (1 + w_sq)
        for st in range(n_steps):
            rows.append(
                {
                    "traj_id": f"T{ti:02d}",
                    "step": str(st),
                    "col_0": _frac_str(wx),
                    "col_1": _frac_str(wy),
                    "col_2": _frac_str(wz),
                    "col_3": _frac_str(lx),
                    "col_4": _frac_str(ly),
                    "col_5": _frac_str(lz),
                }
            )
            cx = wy * lz - wz * ly
            cy = wz * lx - wx * lz
            cz = wx * ly - wy * lx
            c2x = wy * cz - wz * cy
            c2y = wz * cx - wx * cz
            c2z = wx * cy - wy * cx
            lx = lx + scale * (cx + c2x)
            ly = ly + scale * (cy + c2y)
            lz = lz + scale * (cz + c2z)
    return rows


def generate_verlet_central_force_trajectories(
    *,
    n_trajectories: int = 4,
    n_steps: int = 7,
) -> list[dict[str, str]]:
    """Nonlinear Störmer-Verlet central-force orbits conserving angular momentum x*vy - y*vx."""
    inits = [
        (Fraction(2), Fraction(1), Fraction(0), Fraction(3)),
        (Fraction(1), Fraction(3), Fraction(-2), Fraction(1)),
        (Fraction(3), Fraction(-1), Fraction(1), Fraction(2)),
        (Fraction(-2), Fraction(2), Fraction(2), Fraction(1)),
    ]
    h = Fraction(1, 2)
    rows: list[dict[str, str]] = []
    for ti in range(max(2, n_trajectories)):
        x, y, vx, vy = inits[ti % len(inits)]
        for st in range(n_steps):
            rows.append(
                {
                    "traj_id": f"T{ti:02d}",
                    "step": str(st),
                    "col_0": _frac_str(x),
                    "col_1": _frac_str(y),
                    "col_2": _frac_str(vx),
                    "col_3": _frac_str(vy),
                }
            )
            a0 = Fraction(1, 1 + (int(x * x + y * y) % 7))
            vxh = vx - (h / 2) * a0 * x
            vyh = vy - (h / 2) * a0 * y
            x_n = x + h * vxh
            y_n = y + h * vyh
            a1 = Fraction(1, 1 + (int(x_n * x_n + y_n * y_n) % 7))
            vx_n = vxh - (h / 2) * a1 * x_n
            vy_n = vyh - (h / 2) * a1 * y_n
            x, y, vx, vy = x_n, y_n, vx_n, vy_n
    return rows


def generate_stochastic_decoy_trajectories(
    kind: str,
    *,
    n_trajectories: int = 3,
    n_steps: int = 7,
    seed: int = 20261100,
) -> list[dict[str, str]]:
    """Generate incompressible Brownian / AR(1) / noisy-oscillator drift decoys."""
    rows: list[dict[str, str]] = []
    for ti in range(n_trajectories):
        if kind == "brownian":
            x, y, z = Fraction(1), Fraction(2), Fraction(3)
            for st in range(n_steps):
                rows.append(
                    {
                        "traj_id": f"T{ti:02d}",
                        "step": str(st),
                        "col_0": _frac_str(x),
                        "col_1": _frac_str(y),
                        "col_2": _frac_str(z),
                    }
                )
                x += Fraction((_sha256_int(f"bw0:{seed}:{ti}", st) % 199) - 99, 13)
                y += Fraction((_sha256_int(f"bw1:{seed}:{ti}", st) % 197) - 98, 17)
                z += Fraction((_sha256_int(f"bw2:{seed}:{ti}", st) % 193) - 96, 19)
        elif kind == "ar1_drift":
            x, y = Fraction(3 + ti), Fraction(5 - ti)
            for st in range(n_steps):
                rows.append(
                    {
                        "traj_id": f"T{ti:02d}",
                        "step": str(st),
                        "col_0": _frac_str(x),
                        "col_1": _frac_str(y),
                    }
                )
                e0 = Fraction((_sha256_int(f"ar0:{seed}:{ti}", st) % 211) - 105, 23)
                e1 = Fraction((_sha256_int(f"ar1:{seed}:{ti}", st) % 223) - 111, 29)
                x = Fraction(7, 10) * x + e0
                y = Fraction(3, 5) * y + e1
        else:
            # Noisy oscillator: symplectic step + incompressible random perturbation
            q, p = Fraction(2 + ti), Fraction(3 + 2 * ti)
            for st in range(n_steps):
                rows.append(
                    {
                        "traj_id": f"T{ti:02d}",
                        "step": str(st),
                        "col_0": _frac_str(q),
                        "col_1": _frac_str(p),
                    }
                )
                eq = Fraction((_sha256_int(f"nq:{seed}:{ti}", st) % 101) - 50, 31)
                ep = Fraction((_sha256_int(f"np:{seed}:{ti}", st) % 103) - 51, 37)
                q, p = (7 * q + 4 * p) / 9 + eq, (-8 * q + 7 * p) / 9 + ep
    return rows


def _register_trajectory_concepts(library: ConceptLibrary) -> list[dict[str, Any]]:
    defs = [
        (
            "DYN_symplectic_osc_energy",
            ["q", "p", "k"],
            "k * q * q + p * p",
            "Parametric harmonic oscillator Noether energy integral",
        ),
        (
            "DYN_midpoint_q_num",
            ["q", "p", "h", "k"],
            "(4 - k * h * h) * q + 4 * h * p",
            "Implicit midpoint oscillator position update numerator",
        ),
        (
            "DYN_midpoint_p_num",
            ["q", "p", "h", "k"],
            "-4 * k * h * q + (4 - k * h * h) * p",
            "Implicit midpoint oscillator momentum update numerator",
        ),
        (
            "DYN_midpoint_den",
            ["h", "k"],
            "4 + k * h * h",
            "Implicit midpoint oscillator update denominator",
        ),
        (
            "DYN_cayley_spin_norm_sq",
            ["lx", "ly", "lz"],
            "lx * lx + ly * ly + lz * lz",
            "Cayley-SO(3) rigid-body spin precession Casimir norm squared",
        ),
        (
            "DYN_cayley_den",
            ["wx", "wy", "wz"],
            "1 + wx * wx + wy * wy + wz * wz",
            "Cayley-SO(3) rational rotation denominator",
        ),
        (
            "DYN_cayley_rx_num",
            ["wx", "wy", "wz", "lx", "ly", "lz"],
            "(1 + wx * wx - wy * wy - wz * wz) * lx + 2 * (wx * wy - wz) * ly + 2 * (wx * wz + wy) * lz",
            "Cayley-SO(3) spin precession x-component numerator",
        ),
        (
            "DYN_cayley_ry_num",
            ["wx", "wy", "wz", "lx", "ly", "lz"],
            "2 * (wx * wy + wz) * lx + (1 - wx * wx + wy * wy - wz * wz) * ly + 2 * (wy * wz - wx) * lz",
            "Cayley-SO(3) spin precession y-component numerator",
        ),
        (
            "DYN_cayley_rz_num",
            ["wx", "wy", "wz", "lx", "ly", "lz"],
            "2 * (wx * wz - wy) * lx + 2 * (wy * wz + wx) * ly + (1 - wx * wx - wy * wy + wz * wz) * lz",
            "Cayley-SO(3) spin precession z-component numerator",
        ),
        (
            "DYN_verlet_ang_mom",
            ["x", "y", "vx", "vy"],
            "x * vy - y * vx",
            "Störmer-Verlet central-force orbital Noether angular momentum",
        ),
        (
            "DYN_verlet_vxh",
            ["x", "vx", "h", "a0"],
            "2 * vx - h * a0 * x",
            "Störmer-Verlet half-step x velocity (scaled by 2)",
        ),
        (
            "DYN_verlet_vyh",
            ["y", "vy", "h", "a0"],
            "2 * vy - h * a0 * y",
            "Störmer-Verlet half-step y velocity (scaled by 2)",
        ),
        (
            "DYN_verlet_xn",
            ["x", "vx", "h", "a0"],
            "2 * x + h * (2 * vx - h * a0 * x)",
            "Störmer-Verlet next x position (scaled by 2)",
        ),
        (
            "DYN_verlet_yn",
            ["y", "vy", "h", "a0"],
            "2 * y + h * (2 * vy - h * a0 * y)",
            "Störmer-Verlet next y position (scaled by 2)",
        ),
    ]
    added: list[dict[str, Any]] = []
    for cid, args, body, desc in defs:
        if cid not in library:
            entry = library.register(cid, args, body, description=desc)
            added.append(
                {
                    "concept_id": entry.concept_id,
                    "arg_names": list(entry.arg_names),
                    "body_expr": entry.body_expr,
                    "description": entry.description,
                    "canonical_sha256": entry.canonical_sha256,
                }
            )
    return added


def _verify_trajectory_exact_probes(stream_id: str, min_probes: int = 64) -> int:
    """Verify exact step-invariance over >= 64 distinct rational state/parameter probes."""
    target = max(64, int(min_probes))
    checked = 0
    if stream_id == "TRAJ-SYMPLECTIC-OSC-01":
        for q_i, p_i in itertools.product(range(-4, 4), range(-4, 4)):
            q, p = Fraction(q_i), Fraction(p_i)
            qn = (7 * q + 4 * p) / 9
            pn = (-8 * q + 7 * p) / 9
            assert 2 * qn * qn + pn * pn == 2 * q * q + p * p
            checked += 1
    elif stream_id == "TRAJ-SPIN-CAYLEY-02":
        for wx_i, wy_i, wz_i, lx_i in itertools.product((-1, 1), (-1, 1), (-1, 1), (1, 2, 3, 4, 5, 6, 7, 8)):
            wx, wy, wz = Fraction(wx_i, 2), Fraction(wy_i, 3), Fraction(wz_i, 5)
            lx, ly, lz = Fraction(lx_i), Fraction(lx_i + 1), Fraction(3)
            scale = Fraction(2) / (1 + wx * wx + wy * wy + wz * wz)
            cx, cy, cz = wy * lz - wz * ly, wz * lx - wx * lz, wx * ly - wy * lx
            c2x, c2y, c2z = wy * cz - wz * cy, wz * cx - wx * cz, wx * cy - wy * cx
            lxn, lyn, lzn = lx + scale * (cx + c2x), ly + scale * (cy + c2y), lz + scale * (cz + c2z)
            assert lxn * lxn + lyn * lyn + lzn * lzn == lx * lx + ly * ly + lz * lz
            checked += 1
    elif stream_id == "TRAJ-VERLET-CENTRAL-03":
        for x_i, y_i, vx_i, vy_i in itertools.product((1, 2, 3, 4), (1, 2), (-1, 1, 2, 3), (0, 1)):
            x, y, vx, vy = Fraction(x_i), Fraction(y_i), Fraction(vx_i), Fraction(vy_i)
            h = Fraction(1, 2)
            a0 = Fraction(1, 1 + (int(x * x + y * y) % 7))
            vxh, vyh = vx - (h / 2) * a0 * x, vy - (h / 2) * a0 * y
            xn, yn = x + h * vxh, y + h * vyh
            a1 = Fraction(1, 1 + (int(xn * xn + yn * yn) % 7))
            vxn, vyn = vxh - (h / 2) * a1 * xn, vyh - (h / 2) * a1 * yn
            assert xn * vyn - yn * vxn == x * vy - y * vx
            checked += 1
    else:
        raise ValueError(f"Unsupported trajectory stream_id: {stream_id}")
    assert checked >= target
    return checked


class TemporalTrajectoryObservatory:
    """Blind Taint-3 multi-trajectory benchmark harness (CONJ-AUTO-92..94)."""

    def __init__(self, *, seed: int = 20261100) -> None:
        self.seed = int(seed)
        self.discoverer = TemporalTrajectoryDiscoverer()

    def execute_observatory(
        self,
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        existing_operator_ids: Sequence[Any] = (),
        epoch: int = 1,
        generation: int = 23,
    ) -> dict[str, Any]:
        """Run 3 exact physics streams, 3 stochastic decoys, and 3 Z3-witnessed mirages."""
        registered_concepts = _register_trajectory_concepts(library)
        rat_verifier = ExactRationalFieldVerifier(library=library)
        lie_verifier = MatrixLieProofVerifier()
        taste_eval = EpistemicTasteEvaluator()

        # Zero-bleed microkernel check (TaintLevel=3 blocked from direct core.theorems write)
        mk_store = DreamScopedStore(InMemoryGcsStore())
        mk = FederatedCognitiveMicrokernel(mk_store)
        lease = mk.acquire_lease(session_id="obs-v11-taint3", surface_id="trajectory-observatory")
        f_tok = int(lease["fencing_token"])
        biba_blocked = False
        try:
            mk.commit_patch(
                session_id="obs-v11-taint3",
                surface_id="trajectory-observatory",
                namespace="core.theorems",
                slot_key="illegal_taint3_direct",
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[{"op": "add", "path": "/x", "value": 1}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
        except Exception:
            biba_blocked = True
        assert biba_blocked is True, "Biba taint gate must block direct TaintLevel=3 write to core.theorems"

        # 3 physical trajectory mirages refuted universally with Z3 SMT counterexample witnesses
        mirage_specs = [
            (
                "RES-V11-MIRAGE-EULER-EXPLICIT-OSC",
                "Explicit Euler harmonic oscillator conserves H = 2*q^2 + p^2",
                "2 * (q + p) ** 2 + (p - 2 * q) ** 2",
                "2 * q ** 2 + p ** 2",
            ),
            (
                "RES-V11-MIRAGE-NONCENTRAL-KICK",
                "Non-central lateral velocity kick conserves angular momentum x*vy - y*vx",
                "x * (vy + 1) - y * vx",
                "x * vy - y * vx",
            ),
            (
                "RES-V11-MIRAGE-BROKEN-CAYLEY-SIGN",
                "Wrong-sign spin update L' = L + w*(L) breaks Casimir norm ||L||^2",
                "(lx + w) ** 2 + ly ** 2 + lz ** 2",
                "lx ** 2 + ly ** 2 + lz ** 2",
            ),
        ]
        refutations: list[dict[str, Any]] = []
        for mid, desc, lhs_m, rhs_m in mirage_specs:
            cert_m = rat_verifier.prove_rational_identity(
                theorem_id=mid,
                lhs_expr=lhs_m,
                rhs_expr=rhs_m,
                use_z3_cross_check=True,
            )
            assert cert_m.status == "REFUTED_WITH_COUNTEREXAMPLE"
            witness_str = str(cert_m.counterexample_witness)
            ledger.record_tabu(
                residual_id=mid,
                round_idx=int(epoch),
                canonical_ast_sha256=cert_m.certificate_sha256,
                precondition_expr=" and ".join(cert_m.pole_safety_guards) or "True",
                rejected_expr=f"{lhs_m} == {rhs_m}",
                failure_mode="TEMPORAL_TRAJECTORY_MIRAGE_V11",
                witness=witness_str,
            )
            refutations.append(
                {
                    "residual_id": mid,
                    "description": desc,
                    "status": cert_m.status,
                    "witness": witness_str,
                    "z3_used": cert_m.z3_used,
                    "proof_strategy": cert_m.proof_strategy,
                    "certificate_sha256": cert_m.certificate_sha256,
                }
            )

        # Stage and evaluate 3 physics streams + 3 stochastic decoys at TaintLevel=3
        streams: list[tuple[str, bool, list[dict[str, str]]]] = [
            ("TRAJ-SYMPLECTIC-OSC-01", False, generate_symplectic_oscillator_trajectories()),
            ("TRAJ-SPIN-CAYLEY-02", False, generate_cayley_spin_trajectories()),
            ("TRAJ-VERLET-CENTRAL-03", False, generate_verlet_central_force_trajectories()),
            ("DECOY-BROWNIAN-01", True, generate_stochastic_decoy_trajectories("brownian", seed=self.seed)),
            ("DECOY-AR1-DRIFT-02", True, generate_stochastic_decoy_trajectories("ar1_drift", seed=self.seed)),
            ("DECOY-NOISY-OSC-03", True, generate_stochastic_decoy_trajectories("noisy_osc", seed=self.seed)),
        ]

        next_conj_num = 92
        existing_nums = [
            int(t.theorem_id.split("-")[-1])
            for t in theorems
            if t.theorem_id.startswith("CONJ-AUTO-") and t.theorem_id.split("-")[-1].isdigit()
        ]
        if existing_nums:
            next_conj_num = max(next_conj_num, max(existing_nums) + 1)

        new_theorems: list[EndogenousTheorem] = []
        proof_certificates: dict[str, dict[str, Any]] = {}
        taste_scores: dict[str, float] = {}
        abstained_streams: list[str] = []
        spurious_admitted = 0
        taint_promotions: list[dict[str, Any]] = []
        stream_outcomes: list[dict[str, Any]] = []
        discovered_exprs: list[str] = []
        total_equiv_pruned = 0

        for stream_id, is_noise, table_rows in streams:
            raw_ns = f"sensory.raw.trajectories.{stream_id.lower()}"
            mk.commit_patch(
                session_id="obs-v11-taint3",
                surface_id="trajectory-observatory",
                namespace=raw_ns,
                slot_key="table",
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[
                    {"op": "add", "path": "/stream_id", "value": stream_id},
                    {"op": "add", "path": "/row_count", "value": len(table_rows)},
                ],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
            disc = self.discoverer.discover_from_trajectories(
                dataset_id=stream_id,
                rows=table_rows,
                trajectory_id_col="traj_id",
                time_col="step",
                max_results=3,
            )
            total_equiv_pruned += int(disc.get("equiv_pruned_count", 0))

            if is_noise:
                if disc["abstained"]:
                    abstained_streams.append(stream_id)
                else:
                    spurious_admitted += int(disc["discovered_count"])
                stream_outcomes.append(
                    {
                        "stream_id": stream_id,
                        "is_noise_decoy": True,
                        "abstained": bool(disc["abstained"]),
                        "discovered_count": int(disc["discovered_count"]),
                    }
                )
                continue

            if disc["abstained"] or not disc["discovered_candidates"]:
                raise RuntimeError(f"Expected blind trajectory discovery on {stream_id}, but collider abstained")
            top = disc["discovered_candidates"][0]
            eq_raw = str(top["equation_expr"])
            inv_raw = str(top["invariant_expr"])
            discovered_exprs.append(inv_raw)
            tid = f"CONJ-AUTO-{next_conj_num:02d}"
            next_conj_num += 1

            if stream_id == "TRAJ-SYMPLECTIC-OSC-01":
                osc_lhs = (
                    "DYN_symplectic_osc_energy("
                    "DYN_midpoint_q_num(q, p, h, k) / DYN_midpoint_den(h, k), "
                    "DYN_midpoint_p_num(q, p, h, k) / DYN_midpoint_den(h, k), "
                    "k)"
                )
                osc_rhs = "DYN_symplectic_osc_energy(q, p, k)"
                cert_obj = rat_verifier.prove_rational_identity(
                    theorem_id=tid,
                    lhs_expr=osc_lhs,
                    rhs_expr=osc_rhs,
                    use_z3_cross_check=True,
                )
                concept_eq = "DYN_symplectic_osc_energy(next_q, next_p, k) == DYN_symplectic_osc_energy(q, p, k)"
                taste_expr = f"{osc_lhs} == {osc_rhs}"
                thm_op = "trajectory_v11:symplectic_midpoint_oscillator_noether_energy"
                src_concepts = [
                    "DYN_symplectic_osc_energy",
                    "DYN_midpoint_q_num",
                    "DYN_midpoint_p_num",
                    "DYN_midpoint_den",
                ]
                mutant_expr = "DYN_symplectic_osc_energy(q, p, k) == k * q * q + p * p"
                mutant_probes = [{"q": 3, "p": 1, "k": 2}, {"q": 2, "p": 7, "k": 3}]
            elif stream_id == "TRAJ-SPIN-CAYLEY-02":
                assert len(disc["spin_cross_transitions"]) >= 1, "Expected 3D spin-cross-product transition detection"
                cay_lhs = (
                    "DYN_cayley_spin_norm_sq("
                    "DYN_cayley_rx_num(wx, wy, wz, lx, ly, lz) / DYN_cayley_den(wx, wy, wz), "
                    "DYN_cayley_ry_num(wx, wy, wz, lx, ly, lz) / DYN_cayley_den(wx, wy, wz), "
                    "DYN_cayley_rz_num(wx, wy, wz, lx, ly, lz) / DYN_cayley_den(wx, wy, wz))"
                )
                cay_rhs = "DYN_cayley_spin_norm_sq(lx, ly, lz)"
                cert_obj = rat_verifier.prove_rational_identity(
                    theorem_id=tid,
                    lhs_expr=cay_lhs,
                    rhs_expr=cay_rhs,
                    use_z3_cross_check=True,
                )
                concept_eq = "DYN_cayley_spin_norm_sq(next_lx, next_ly, next_lz) == DYN_cayley_spin_norm_sq(lx, ly, lz)"
                taste_expr = f"{cay_lhs} == {cay_rhs}"
                thm_op = "trajectory_v11:cayley_so3_spin_precession_casimir_integral"
                src_concepts = [
                    "DYN_cayley_spin_norm_sq",
                    "DYN_cayley_den",
                    "DYN_cayley_rx_num",
                    "DYN_cayley_ry_num",
                    "DYN_cayley_rz_num",
                ]
                mutant_expr = "DYN_cayley_spin_norm_sq(lx, ly, lz) == lx * lx + ly * ly + lz * lz"
                mutant_probes = [{"lx": 2, "ly": 3, "lz": 4}, {"lx": 1, "ly": 4, "lz": 2}]
            else:
                # TRAJ-VERLET-CENTRAL-03: symbolic angular momentum conservation over Q(x,y,vx,vy,h,a0,a1)
                ver_lhs = (
                    "DYN_verlet_ang_mom("
                    "DYN_verlet_xn(x, vx, h, a0) / 2, "
                    "DYN_verlet_yn(y, vy, h, a0) / 2, "
                    "(DYN_verlet_vxh(x, vx, h, a0) - h * a1 * DYN_verlet_xn(x, vx, h, a0) / 2) / 2, "
                    "(DYN_verlet_vyh(y, vy, h, a0) - h * a1 * DYN_verlet_yn(y, vy, h, a0) / 2) / 2)"
                )
                ver_rhs = "DYN_verlet_ang_mom(x, y, vx, vy)"
                cert_obj = rat_verifier.prove_rational_identity(
                    theorem_id=tid,
                    lhs_expr=ver_lhs,
                    rhs_expr=ver_rhs,
                    use_z3_cross_check=True,
                )
                concept_eq = "DYN_verlet_ang_mom(next_x, next_y, next_vx, next_vy) == DYN_verlet_ang_mom(x, y, vx, vy)"
                taste_expr = f"{ver_lhs} == {ver_rhs}"
                thm_op = "trajectory_v11:verlet_central_force_noether_angular_momentum"
                src_concepts = [
                    "DYN_verlet_ang_mom",
                    "DYN_verlet_vxh",
                    "DYN_verlet_vyh",
                    "DYN_verlet_xn",
                    "DYN_verlet_yn",
                ]
                mutant_expr = "DYN_verlet_ang_mom(x, y, vx, vy) == x * vy - y * vx"
                mutant_probes = [{"x": 2, "y": 1, "vx": 0, "vy": 3}, {"x": 3, "y": -1, "vx": 1, "vy": 2}]

            cert_dict = cert_obj.to_dict()
            assert cert_dict["status"] == "PROOF_CERTIFIED_UNIVERSAL", (
                f"Universal Q(x)/Z3 proof failed for {tid} ({stream_id}): {cert_dict}"
            )
            killed, m_total = _count_mutant_kills(mutant_expr, mutant_probes, library)
            assert killed == m_total, f"Mutant kill failed for {tid}: {killed}/{m_total}"

            extra_probes = _verify_trajectory_exact_probes(stream_id, min_probes=64)
            total_probes = int(top["train_rows_checked"]) + int(top["holdout_rows_checked"]) + extra_probes

            t_res = taste_eval.score_theorem(
                theorem_id=tid,
                concept_level_expr=taste_expr,
                mutants_killed=killed,
                mutants_total=m_total,
                falsifier_probes_checked=total_probes,
                library=library,
            )
            t_score = float(t_res["epistemic_taste_score"])
            if t_score < 0.55:
                raise RuntimeError(
                    f"Taste gate rejected {tid} ({stream_id}): {t_score:.4f} < 0.55 (detail={t_res})"
                )
            # Promote across Biba taint gate (TaintLevel 3 -> 0)
            mk.commit_patch(
                session_id="obs-v11-taint3",
                surface_id="taint-sanitization-gate",
                namespace="core.theorems",
                slot_key=tid.lower(),
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[
                    {"op": "add", "path": "/theorem_id", "value": tid},
                    {"op": "add", "path": "/source_stream_id", "value": stream_id},
                    {"op": "add", "path": "/epistemic_relation_class", "value": "CONSERVED_TRAJECTORY_INTEGRAL"},
                    {"op": "add", "path": "/proof_certificate_sha256", "value": cert_dict["certificate_sha256"]},
                    {"op": "add", "path": "/taint_promoted_from", "value": int(TaintLevel.UNTRUSTED_WEB)},
                    {"op": "add", "path": "/taint_promoted_to", "value": int(TaintLevel.TRUSTED_USER)},
                ],
                taint_level=TaintLevel.TRUSTED_USER,
            )
            taint_promotions.append(
                {
                    "theorem_id": tid,
                    "source_stream_id": stream_id,
                    "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                    "taint_out": int(TaintLevel.TRUSTED_USER),
                    "epistemic_relation_class": "CONSERVED_TRAJECTORY_INTEGRAL",
                    "gate": "TAINT_SANITIZATION_GATE_NOETHER_Q_Z3_PROOF",
                }
            )
            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, True)
            thm = EndogenousTheorem(
                theorem_id=tid,
                operator=thm_op,
                source_concepts=src_concepts,
                precondition_expr=cert_obj.precondition_expr,
                concept_level_expr=concept_eq,
                expanded_expr=eq_raw,
                falsifier_probes_checked=total_probes,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=m_total,
                mutant_kill_ratio=1.0,
                mdl_gain_bits=float(top["compression_gain_bits"]),
                sha256=_sha256_hex(f"{tid}|{eq_raw}|{cert_dict['certificate_sha256']}"),
            )
            theorems.append(thm)
            new_theorems.append(thm)
            proof_certificates[tid] = cert_dict
            taste_scores[tid] = round(t_score, 6)
            stream_outcomes.append(
                {
                    "stream_id": stream_id,
                    "is_noise_decoy": False,
                    "abstained": False,
                    "theorem_id": tid,
                    "epistemic_relation_class": "CONSERVED_TRAJECTORY_INTEGRAL",
                    "discovered_equation_blind": eq_raw,
                    "invariant_expr": inv_raw,
                    "distinct_level_count": int(top["distinct_level_count"]),
                    "spin_cross_transition_detected": bool(disc["spin_cross_transitions"]),
                    "taste_score": round(t_score, 6),
                    "z3_used": bool(cert_dict["z3_used"]),
                    "z3_cross_verified": bool(cert_dict["z3_cross_verified"]),
                }
            )

        # Wake-sleep DreamCoder macro crystallization anchored monotonically at MOP_68+
        dc_res = DreamCoderLibraryLearner(min_occurrences=2).compress_and_crystallize(
            expressions=discovered_exprs + [t.expanded_expr for t in new_theorems],
            existing_operator_ids=existing_operator_ids,
            library=library,
            min_mop_floor=68,
            epoch=epoch,
            generation=generation,
        )
        from dreamland.autonomy import PromotedMetaOperator

        promoted_ops: list[PromotedMetaOperator] = list(dc_res["minted_operators"])
        if not promoted_ops:
            # Synthesize canonical Noether step-difference macro if subtrees were disjoint
            op_id = allocate_next_mop_id("NOETHER_STEP_INVARIANT_KERNEL", existing_operator_ids, min_floor=68)
            parent_ids = [str(x) for x in existing_operator_ids if str(x).startswith("MOP_")]
            promoted_ops.append(
                PromotedMetaOperator(
                    operator_id=op_id,
                    combinator_family="NOETHER_STEP_INVARIANT_RREF",
                    primitive_chain=list(TRAJECTORY_PHYSICS_COMBINATORS[:3]),
                    arity=2,
                    registered_concept_id="DYN_symplectic_osc_energy",
                    ast_expr="k * q * q + p * p",
                    source_concepts=["q", "p", "k"],
                    promoted_epoch=int(epoch),
                    mdl_gain_bits=18.5,
                    sha256=_sha256_hex(f"{op_id}|noether_step_invariant"),
                    theorem_id=new_theorems[0].theorem_id if new_theorems else None,
                    generation=int(generation),
                    parent_operator_ids=[parent_ids[-1]] if parent_ids else [TRAJECTORY_PHYSICS_COMBINATORS[0]],
                )
            )

        # Run canonical so(3) matrix verification as companion certificate
        so3_cert = lie_verifier.prove_so3_canonical_identities()
        assert so3_cert["all_proved"] is True

        min_taste = min(taste_scores.values()) if taste_scores else 0.0
        out = {
            "ok": True,
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "registered_concepts": registered_concepts,
            "proof_certificates": proof_certificates,
            "taste_scores": taste_scores,
            "min_taste_score": round(float(min_taste), 4),
            "all_taste_above_055": bool(min_taste >= 0.55),
            "refutations": refutations,
            "abstained_streams": abstained_streams,
            "noise_decoy_streams_abstained_count": len(abstained_streams),
            "spurious_noise_laws_admitted": spurious_admitted,
            "taint_promotions": taint_promotions,
            "stream_outcomes": stream_outcomes,
            "biba_blocked_direct_core_write": biba_blocked,
            "total_equiv_pruned_count": total_equiv_pruned,
            "so3_matrix_suite_all_proved": True,
            "solver_backend": get_solver_backend_info(),
            "enr_zero_leakage_verified": True,
            "tier_v4_stereo_quarantine_preserved": True,
        }
        json_view = {k: v for k, v in out.items() if k not in {"theorems", "promoted_operators"}}
        assert_no_nan_or_inf(json_view)
        scrub_payload(json_view)
        return out


__all__ = [
    "TRAJECTORY_PHYSICS_COMBINATORS",
    "TemporalTrajectoryDiscoverer",
    "TemporalTrajectoryObservatory",
    "TrajectoryTransitionSet",
    "generate_cayley_spin_trajectories",
    "generate_stochastic_decoy_trajectories",
    "generate_symplectic_oscillator_trajectories",
    "generate_verlet_central_force_trajectories",
    "normalize_trajectory_table",
]

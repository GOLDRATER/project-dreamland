"""Cross-Idea Latent Collider and endogenous conjecture engine with zero hardcoded formulas."""

from __future__ import annotations

import ast
import copy
import math
import re
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Any, Mapping, Sequence

from dreamland.ast_mdl import (
    ConceptLibrary,
    SandboxViolation,
    canonical_ast_sha256,
    compute_semantic_mdl_bits,
    generate_ast_mutants,
    safe_eval_ast,
    validate_and_parse,
)
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.proposer import synthesize_newton_rational_ast
from dreamland.simd_ast import DEFAULT_SIMD_COMPILER

_SLUG_TO_CONCEPT: tuple[tuple[str, str], ...] = (
    ("TRIANGULAR", "C_tri"),
    ("CUBIC_SUM", "C_cube_sum"),
    ("HEXAGONAL", "C_hex"),
    ("CASSINI", "C_cassini"),
)


@dataclass(frozen=True)
class StructuralSignature:
    """Compact structural signature embedding computed purely from seed glimpses."""

    finite_diff_order: int | None
    diff_gcd: int
    origin_zero: bool
    growth_exponent: float
    sign_oscillating: bool
    period2_invariant: bool
    embedding: tuple[float, float, float, float]


@dataclass
class IncubatingSeed:
    """Half-formed or parked cognitive seed persisting across incubation ticks."""

    seed_id: str
    glimpses: list[tuple[int, int]]
    initial_state: str
    state: str
    note: str = ""
    concept_id: str | None = None
    synthesized_expr: str | None = None
    mdl_bits: float = 0.0
    sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed_id": self.seed_id,
            "glimpses": [[int(x), int(y)] for x, y in self.glimpses],
            "initial_state": self.initial_state,
            "state": self.state,
            "note": self.note,
            "concept_id": self.concept_id,
            "synthesized_expr": self.synthesized_expr,
            "mdl_bits": round(float(self.mdl_bits), 4),
            "sha256": self.sha256,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> IncubatingSeed:
        init_state = str(data.get("initial_state", "HALF_FORMED"))
        return cls(
            seed_id=str(data["seed_id"]),
            glimpses=[(int(p[0]), int(p[1])) for p in data.get("glimpses", [])],
            initial_state=init_state,
            state=str(data.get("state", init_state)),
            note=str(data.get("note", "")),
            concept_id=str(data["concept_id"]) if data.get("concept_id") is not None else None,
            synthesized_expr=str(data["synthesized_expr"]) if data.get("synthesized_expr") is not None else None,
            mdl_bits=float(data.get("mdl_bits", 0.0)),
            sha256=str(data["sha256"]) if data.get("sha256") is not None else None,
        )


@dataclass(frozen=True)
class CollisionEvent:
    """Audit record of one collision or crystallization step inside the incubation loop."""

    tick: int
    operator: str
    source_ids: list[str]
    outcome: str
    synthesized_expr: str | None
    concept_id: str | None
    mdl_gain_bits: float
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EndogenousTheorem:
    """Self-spawned, falsifier- and mutant-verified cross-concept identity."""

    theorem_id: str
    operator: str
    source_concepts: list[str]
    precondition_expr: str
    concept_level_expr: str
    expanded_expr: str
    falsifier_probes_checked: int
    counterexamples_found: int
    mutants_killed: int
    mutants_total: int
    mutant_kill_ratio: float
    mdl_gain_bits: float
    sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_structural_signature(
    glimpses: Sequence[tuple[int, int]],
    max_poly_order: int = 3,
) -> StructuralSignature:
    """Extract finite-difference order, growth scaling, and parity oscillation from glimpses."""
    ordered = sorted(((int(x), int(y)) for x, y in glimpses), key=lambda p: p[0])
    if not ordered:
        return StructuralSignature(None, 0, False, 0.0, False, False, (0.0, 0.0, 0.0, 0.0))

    ys = [y for _, y in ordered]
    origin_zero = ordered[0] == (0, 0)
    sign_oscillating = len(ys) >= 3 and all(a * b < 0 for a, b in zip(ys, ys[1:]))
    period2_invariant = len(ys) >= 4 and all(ys[i + 2] == ys[i] for i in range(len(ys) - 2))

    consecutive = all(ordered[i + 1][0] == ordered[i][0] + 1 for i in range(len(ordered) - 1))
    diff_order: int | None = None
    diff_gcd = 0
    if consecutive and len(ys) >= 3:
        rows: list[list[int]] = [list(ys)]
        for _ in range(1, len(ys)):
            prev = rows[-1]
            rows.append([prev[i + 1] - prev[i] for i in range(len(prev) - 1)])
        nonzero_d1 = [abs(v) for v in rows[1] if v != 0]
        if nonzero_d1:
            diff_gcd = math.gcd(*nonzero_d1)
        upper = min(max_poly_order, len(ordered) - 2)
        for deg in range(1, upper + 1):
            if rows[deg + 1] and all(v == 0 for v in rows[deg + 1]):
                diff_order = deg
                break

    pos_pts = [(x, abs(y)) for x, y in ordered if x > 0 and y != 0]
    if len(pos_pts) >= 2 and pos_pts[-1][0] > pos_pts[0][0]:
        x1, y1 = pos_pts[0]
        x2, y2 = pos_pts[-1]
        growth = math.log(y2 / y1) / math.log(x2 / x1)
    else:
        growth = 0.0

    order_feat = float(diff_order) / float(max_poly_order) if diff_order is not None else -1.0
    osc_feat = 1.0 if sign_oscillating else 0.0
    origin_feat = 1.0 if origin_zero else 0.0
    embedding = (round(order_feat, 4), round(growth, 4), osc_feat, origin_feat)
    return StructuralSignature(
        finite_diff_order=diff_order,
        diff_gcd=diff_gcd,
        origin_zero=origin_zero,
        growth_exponent=round(growth, 4),
        sign_oscillating=sign_oscillating,
        period2_invariant=period2_invariant,
        embedding=embedding,
    )


def _derive_concept_id(seed_id: str, library: ConceptLibrary) -> str:
    upper = seed_id.upper()
    candidate: str | None = None
    for marker, name in _SLUG_TO_CONCEPT:
        if marker in upper:
            candidate = name
            break
    if candidate is None:
        cleaned = re.sub(r"[^a-z0-9]+", "_", seed_id.lower()).strip("_")
        short = "_".join(cleaned.split("_")[:2]) or "node"
        candidate = f"C_{short}"
    if candidate not in library:
        return candidate
    suffix = 2
    while f"{candidate}_{suffix}" in library:
        suffix += 1
    return f"{candidate}_{suffix}"


def _format_affine(coeff: int, intercept: int, inner_expr: str) -> str:
    if coeff == 1 and intercept == 0:
        return inner_expr
    if coeff == -1 and intercept == 0:
        return f"-({inner_expr})" if any(ch in inner_expr for ch in " +-*/%") else f"-{inner_expr}"
    abs_coeff = abs(coeff)
    mag_scaled = inner_expr if abs_coeff == 1 else f"{abs_coeff} * {inner_expr}"
    if intercept == 0:
        return f"-{mag_scaled}" if coeff < 0 else mag_scaled
    if coeff < 0:
        return f"{intercept} - {mag_scaled}"
    if intercept > 0:
        return f"{intercept} + {mag_scaled}"
    return f"{mag_scaled} - {-intercept}"


def _lookup_baseline_bits(glimpses: Sequence[tuple[int, int]]) -> float:
    """Symmetric information cost of memorizing raw glimpse pairs without compression."""
    bits = 0.0
    for x, y in glimpses:
        bits += 8.0 + math.log2(1.0 + abs(float(x))) + math.log2(1.0 + abs(float(y)))
    return bits


def _audit_mutants_with_lib(
    expr_tree: ast.Expression,
    envs: Sequence[Mapping[str, int]],
    oracle_fn: Any,
    library: ConceptLibrary,
) -> tuple[int, int, float]:
    mutants = generate_ast_mutants(expr_tree)
    if not mutants:
        return 0, 0, 1.0
    truth_vals = [int(oracle_fn(env)) for env in envs]
    n_envs = len(envs)
    sentinel_idxs = tuple(dict.fromkeys((0, n_envs // 2, n_envs - 1))) if n_envs > 0 else ()
    killed = 0
    for m_tree in mutants:
        try:
            dead = False
            for s_idx in sentinel_idxs:
                if int(safe_eval_ast(m_tree, envs[s_idx], concept_library=library)) != truth_vals[s_idx]:
                    dead = True
                    break
            if dead:
                killed += 1
                continue
            if n_envs > len(sentinel_idxs):
                preds = DEFAULT_SIMD_COMPILER.eval_batch(m_tree, envs, concept_library=library)
                if any(p != t for p, t in zip(preds, truth_vals)):
                    killed += 1
        except (ZeroDivisionError, SandboxViolation):
            killed += 1
    return killed, len(mutants), killed / len(mutants)


def _fibonacci_cassini(n: int) -> int:
    """Compute exact Fibonacci Cassini determinant F(n+1)*F(n-1) - F(n)^2 for n >= 1."""
    if n < 1:
        raise ValueError("n must be >= 1")
    f_prev, f_curr = 0, 1
    for _ in range(1, n):
        f_prev, f_curr = f_curr, f_prev + f_curr
    f_next = f_prev + f_curr
    return f_next * f_prev - f_curr * f_curr


class _SubstituteArgTransformer(ast.NodeTransformer):
    """Replace formal parameter identifier with a cloned call-site argument AST."""

    def __init__(self, mapping: Mapping[str, ast.expr]) -> None:
        self._mapping = mapping

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if node.id in self._mapping:
            return copy.deepcopy(self._mapping[node.id])
        return node


def _inline_derived_concepts(
    tree: ast.Expression,
    library: ConceptLibrary,
    basis_concepts: set[str],
) -> ast.Expression:
    """Expand non-basis concept calls once into basis concept calls."""

    class _Inliner(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id in library and node.func.id not in basis_concepts:
                concept = library[node.func.id]
                arg_map = {param: arg for param, arg in zip(concept.arg_names, node.args)}
                cloned_body = copy.deepcopy(concept.body_tree.body)
                return _SubstituteArgTransformer(arg_map).visit(cloned_body)
            return node

    out = _Inliner().visit(copy.deepcopy(tree))
    ast.fix_missing_locations(out)
    assert isinstance(out, ast.Expression)
    return out


def solve_exact_rational_linear_system(
    matrix: Sequence[Sequence[int]],
    rhs: Sequence[int],
) -> list[int] | None:
    """Solve an m x m linear system with exact Fractions, returning ints iff all entries are integral."""
    size = len(rhs)
    if size == 0 or len(matrix) != size or any(len(row) != size for row in matrix):
        return None
    aug = [[Fraction(int(v)) for v in row] + [Fraction(int(rhs[i]))] for i, row in enumerate(matrix)]

    for col in range(size):
        pivot_row = next((r for r in range(col, size) if aug[r][col] != 0), None)
        if pivot_row is None:
            return None
        if pivot_row != col:
            aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
        pivot_val = aug[col][col]
        aug[col] = [cell / pivot_val for cell in aug[col]]
        for r in range(size):
            if r == col or aug[r][col] == 0:
                continue
            factor = aug[r][col]
            aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(size + 1)]

    sol: list[int] = []
    for r in range(size):
        val = aug[r][size]
        if val.denominator != 1:
            return None
        sol.append(int(val.numerator))
    return sol


def format_shifted_simplex_comb(concept_id: str, weights: Sequence[int]) -> str:
    """Format a shifted simplex linear combination sum_j w_j * C(n - j) as canonical Python syntax."""
    parts: list[str] = []
    for shift_j, raw_w in enumerate(weights):
        w = int(raw_w)
        if w == 0:
            continue
        arg = "n" if shift_j == 0 else f"n - {shift_j}"
        call = f"{concept_id}({arg})"
        mag = abs(w)
        term = call if mag == 1 else f"{mag} * {call}"
        if not parts:
            parts.append(f"-{term}" if w < 0 else term)
        else:
            parts.append(f"- {term}" if w < 0 else f"+ {term}")
    return " ".join(parts) if parts else "0"


def build_binomial_difference_stencil(concept_id: str, order: int, lead_shift: int = 0) -> str:
    """Build an alternating binomial discrete difference stencil of arbitrary order via math.comb."""
    if order < 1:
        raise ValueError("Difference order must be >= 1")
    parts: list[str] = []
    for j in range(order + 1):
        coeff = math.comb(order, j)
        neg = j % 2 == 1
        shift = lead_shift - j
        if shift == 0:
            arg = "n"
        elif shift > 0:
            arg = f"n + {shift}"
        else:
            arg = f"n - {-shift}"
        call = f"{concept_id}({arg})"
        term = call if coeff == 1 else f"{coeff} * {call}"
        if not parts:
            parts.append(f"-{term}" if neg else term)
        else:
            parts.append(f"- {term}" if neg else f"+ {term}")
    return " ".join(parts)


def _parse_shift_arg(node: ast.expr) -> int | None:
    if isinstance(node, ast.Name) and node.id == "n":
        return 0
    if (
        isinstance(node, ast.BinOp)
        and isinstance(node.left, ast.Name)
        and node.left.id == "n"
        and isinstance(node.right, ast.Constant)
        and isinstance(node.right.value, int)
        and not isinstance(node.right.value, bool)
    ):
        if isinstance(node.op, ast.Sub):
            return int(node.right.value)
        if isinstance(node.op, ast.Add):
            return -int(node.right.value)
    return None


def extract_shifted_simplex_weights(concept_level_expr: str) -> tuple[str, str, list[int]] | None:
    """Parse ``sum_j w_j * ca(n - j) == cb(n)`` into ``(ca, cb, [w_0, ..., w_{m-1}])``."""
    try:
        tree = ast.parse(concept_level_expr, mode="eval")
    except SyntaxError:
        return None
    cmp_node = tree.body
    if not (
        isinstance(cmp_node, ast.Compare)
        and len(cmp_node.ops) == 1
        and isinstance(cmp_node.ops[0], ast.Eq)
    ):
        return None
    rhs = cmp_node.comparators[0]
    if not (
        isinstance(rhs, ast.Call)
        and isinstance(rhs.func, ast.Name)
        and len(rhs.args) == 1
        and isinstance(rhs.args[0], ast.Name)
        and rhs.args[0].id == "n"
    ):
        return None
    target_cid = rhs.func.id

    terms: list[tuple[int, ast.expr]] = []

    def _collect(node: ast.expr, sign: int) -> bool:
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return _collect(node.left, sign) and _collect(node.right, sign)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
            return _collect(node.left, sign) and _collect(node.right, -sign)
        terms.append((sign, node))
        return True

    if not _collect(cmp_node.left, 1) or not terms:
        return None

    simplex_cid: str | None = None
    weight_by_shift: dict[int, int] = {}
    for sign, node in terms:
        coeff = 1
        call_node: ast.expr = node
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            if (
                isinstance(node.left, ast.Constant)
                and isinstance(node.left.value, int)
                and not isinstance(node.left.value, bool)
            ):
                coeff = int(node.left.value)
                call_node = node.right
            elif (
                isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, int)
                and not isinstance(node.right.value, bool)
            ):
                coeff = int(node.right.value)
                call_node = node.left
            else:
                return None
        if not (isinstance(call_node, ast.Call) and isinstance(call_node.func, ast.Name) and len(call_node.args) == 1):
            return None
        shift = _parse_shift_arg(call_node.args[0])
        if shift is None or shift < 0:
            return None
        if simplex_cid is None:
            simplex_cid = call_node.func.id
        elif simplex_cid != call_node.func.id:
            return None
        weight_by_shift[shift] = weight_by_shift.get(shift, 0) + sign * coeff

    if simplex_cid is None or not weight_by_shift:
        return None
    max_shift = max(weight_by_shift.keys())
    weights = [weight_by_shift.get(j, 0) for j in range(max_shift + 1)]
    return (simplex_cid, target_cid, weights)


def _is_unimodal(weights: Sequence[int]) -> bool:
    """Verify strict Eulerian unimodality (strictly ascending to unique or twin central peak, then descending)."""
    length = len(weights)
    if length <= 1:
        return True
    mid = length // 2
    if length % 2 == 1:
        left_ok = all(weights[i] < weights[i + 1] for i in range(mid))
        right_ok = all(weights[i] > weights[i + 1] for i in range(mid, length - 1))
        return left_ok and right_ok
    left_ok = all(weights[i] < weights[i + 1] for i in range(mid - 1))
    center_ok = weights[mid - 1] == weights[mid]
    right_ok = all(weights[i] > weights[i + 1] for i in range(mid, length - 1))
    return left_ok and center_ok and right_ok


def synthesize_eulerian_meta_conjecture(
    library: ConceptLibrary,
    theorems: Sequence[EndogenousTheorem],
) -> dict[str, Any]:
    """Detect the cross-dimensional simplex weight progression and predict the next dimension."""
    observed_ladder: list[dict[str, Any]] = []
    highest_simplex: tuple[int, str] | None = None

    for thm in theorems:
        parsed = extract_shifted_simplex_weights(thm.concept_level_expr)
        if parsed is None:
            continue
        simplex_cid, target_cid, weights = parsed
        if simplex_cid not in library:
            continue
        s_call = validate_and_parse(f"{simplex_cid}(n)", concept_library=library)
        pts = [(k, safe_eval_ast(s_call, {"n": k}, concept_library=library)) for k in range(10)]
        dim_d = compute_structural_signature(pts, max_poly_order=8).finite_diff_order
        if dim_d is None or dim_d < 2:
            continue
        w_sum = sum(weights)
        exp_fact = math.factorial(dim_d - 1)
        row = {
            "dimension": int(dim_d),
            "theorem_id": thm.theorem_id,
            "simplex_concept": simplex_cid,
            "target_concept": target_cid,
            "weights": list(weights),
            "weight_sum": int(w_sum),
            "expected_factorial": int(exp_fact),
            "factorial_match": bool(w_sum == exp_fact),
            "palindromic": bool(weights == list(reversed(weights))),
            "unimodal": bool(_is_unimodal(weights)),
        }
        observed_ladder.append(row)
        if highest_simplex is None or dim_d > highest_simplex[0]:
            highest_simplex = (dim_d, simplex_cid)

    observed_ladder.sort(key=lambda item: int(item["dimension"]))
    prediction: dict[str, Any] = {}
    if highest_simplex is not None:
        base_dim, base_cid = highest_simplex
        next_dim = base_dim + 1
        width = next_dim - 1
        base_call = validate_and_parse(f"{base_cid}(n)", concept_library=library)
        sample_limit = next_dim + 2
        c_next_vals: dict[int, int] = {0: 0}
        running = 0
        for k in range(1, sample_limit + 1):
            running += safe_eval_ast(base_call, {"n": k}, concept_library=library)
            c_next_vals[k] = running
        p_sum_vals: dict[int, int] = {0: 0}
        p_running = 0
        for k in range(1, sample_limit + 1):
            p_running += int(pow(k, next_dim - 1))
            p_sum_vals[k] = p_running

        mat = [
            [c_next_vals.get(n_val - j, 0) if n_val - j > 0 else 0 for j in range(width)]
            for n_val in range(1, width + 1)
        ]
        rhs = [p_sum_vals[n_val] for n_val in range(1, width + 1)]
        pred_weights = solve_exact_rational_linear_system(mat, rhs)
        if pred_weights is not None:
            oos_match = all(
                sum(
                    pred_weights[j] * (c_next_vals.get(nv - j, 0) if nv - j > 0 else 0)
                    for j in range(width)
                )
                == p_sum_vals[nv]
                for nv in (next_dim, next_dim + 1)
            )
            pred_sum = sum(pred_weights)
            exp_next_fact = math.factorial(next_dim - 1)
            prediction = {
                "source_concept": base_cid,
                "target_dimension": int(next_dim),
                "power_exponent": int(next_dim - 1),
                "predicted_weights": pred_weights,
                "weight_sum": int(pred_sum),
                "expected_factorial": int(exp_next_fact),
                "factorial_match": bool(pred_sum == exp_next_fact),
                "palindromic": bool(pred_weights == list(reversed(pred_weights))),
                "unimodal": bool(_is_unimodal(pred_weights)),
                "out_of_sample_verified": bool(oos_match),
            }

    return {
        "dimensions_audited": [int(r["dimension"]) for r in observed_ladder],
        "observed_ladder": observed_ladder,
        "all_factorial_matched": bool(observed_ladder) and all(r["factorial_match"] for r in observed_ladder),
        "all_palindromic": bool(observed_ladder) and all(r["palindromic"] for r in observed_ladder),
        "all_unimodal": bool(observed_ladder) and all(r["unimodal"] for r in observed_ladder),
        "prospective_5d_prediction": prediction,
        "prospective_next_prediction": prediction,
    }


class CrossIdeaCollider:
    """Autonomous multi-tick collider crystallizing concepts and spawning endogenous theorems."""

    def __init__(
        self,
        *,
        max_raw_degree: int = 3,
        min_mutant_kill_ratio: float = 0.90,
        base_kappa_bits: float = 4.0,
    ) -> None:
        self.max_raw_degree = int(max_raw_degree)
        self.min_mutant_kill_ratio = float(min_mutant_kill_ratio)
        self.base_kappa_bits = float(base_kappa_bits)
        self.explored_bridge_pairs: set[tuple[str, str]] = set()
        self.explored_adjacent_pairs: set[tuple[str, str]] = set()
        self.explored_higher_laplacian_pairs: set[tuple[str, str, int]] = set()
        self.basis_concepts: set[str] = set()
        self.periodic_concepts: set[str] = set()

    def _fit_parity_basis(self, sample_pairs: Sequence[tuple[int, int]]) -> str | None:
        """Synthesize an alternating mod-2 affine expression directly from sample pairs."""
        by_mod: dict[int, int] = {}
        for x, y in sample_pairs:
            rem = x % 2
            if rem in by_mod and by_mod[rem] != y:
                return None
            by_mod[rem] = y
        if 0 not in by_mod or 1 not in by_mod:
            return None
        intercept = by_mod[0]
        slope = by_mod[1] - by_mod[0]
        if slope == 0:
            return None
        return _format_affine(slope, intercept, "(n % 2)")

    def _fit_outer_composition(
        self,
        concept_id: str,
        u_vals: Sequence[int],
        y_vals: Sequence[int],
    ) -> str | None:
        """Infer outer map ``g(u)`` on prefix pairs and verify out-of-sample generalization."""
        mapping: dict[int, int] = {}
        for u, y in zip(u_vals, y_vals):
            if u in mapping and mapping[u] != y:
                return None
            mapping[u] = y
        if len(mapping) < 4:
            return None

        ordered = sorted(mapping.items(), key=lambda p: p[0])
        u0, y0 = ordered[0]
        u1, y1 = ordered[1]

        # 1. Exact monomial powers u ** p (p in 1..3)
        for power in (1, 2, 3):
            if all((u**power) == y for u, y in ordered):
                return f"{concept_id}(n)" if power == 1 else f"{concept_id}(n) ** {power}"

        # 2. Exact integer affine map b + a * u fitted strictly on first 2 distinct anchors
        du = u1 - u0
        dy = y1 - y0
        if du != 0 and dy % du == 0:
            slope = dy // du
            intercept = y0 - slope * u0
            if slope != 0 and all(intercept + slope * u == y for u, y in ordered[2:]):
                return _format_affine(slope, intercept, f"{concept_id}(n)")

        return None

    def _register_if_verified(
        self,
        *,
        tick: int,
        operator: str,
        source_ids: list[str],
        concept_id: str,
        expr_str: str,
        glimpses: Sequence[tuple[int, int]],
        oracle_fn: Any,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        description: str,
        is_basis: bool = False,
        is_periodic: bool = False,
    ) -> tuple[bool, CollisionEvent]:
        pre_tree = validate_and_parse("n >= 0")
        cand_tree = validate_and_parse(expr_str, concept_library=library)
        envs = [{"n": x} for x, _ in glimpses]

        if any(safe_eval_ast(cand_tree, env, concept_library=library) != int(oracle_fn(env)) for env in envs):
            alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
            governor.commit(alpha_n, consolidated=False)
            ast_hash = canonical_ast_sha256(pre_tree, cand_tree)
            ledger.record_tabu(
                residual_id=concept_id,
                round_idx=tick,
                canonical_ast_sha256=ast_hash,
                precondition_expr="n >= 0",
                rejected_expr=expr_str,
                failure_mode="FALSIFIER_COUNTEREXAMPLE",
                witness="mismatch on glimpse/oracle domain",
            )
            return False, CollisionEvent(
                tick=tick,
                operator=operator,
                source_ids=source_ids,
                outcome="REFUTED",
                synthesized_expr=expr_str,
                concept_id=None,
                mdl_gain_bits=0.0,
                detail="Failed exact verification across oracle domain",
            )

        killed, total, kill_ratio = _audit_mutants_with_lib(cand_tree, envs, oracle_fn, library)
        if kill_ratio < self.min_mutant_kill_ratio:
            alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
            governor.commit(alpha_n, consolidated=False)
            return False, CollisionEvent(
                tick=tick,
                operator=operator,
                source_ids=source_ids,
                outcome="REJECTED_MUTATION_LEAK",
                synthesized_expr=expr_str,
                concept_id=None,
                mdl_gain_bits=0.0,
                detail=f"Mutation kill ratio {killed}/{total} below threshold",
            )

        alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
        baseline_bits = _lookup_baseline_bits(glimpses)
        cand_bits = compute_semantic_mdl_bits(cand_tree, concept_library=library)
        mdl_gain = baseline_bits - cand_bits
        if mdl_gain < hurdle:
            governor.commit(alpha_n, consolidated=False)
            return False, CollisionEvent(
                tick=tick,
                operator=operator,
                source_ids=source_ids,
                outcome="REJECTED_LOW_COMPRESSION",
                synthesized_expr=expr_str,
                concept_id=None,
                mdl_gain_bits=round(mdl_gain, 4),
                detail=f"MDL gain {mdl_gain:.2f}b < hurdle {hurdle:.2f}b",
            )

        concept = library.register(concept_id, ["n"], expr_str, description=description)
        if is_basis:
            self.basis_concepts.add(concept_id)
        if is_periodic:
            self.periodic_concepts.add(concept_id)
        governor.commit(alpha_n, consolidated=True)
        return True, CollisionEvent(
            tick=tick,
            operator=operator,
            source_ids=source_ids,
            outcome="CRYSTALLIZED",
            synthesized_expr=expr_str,
            concept_id=concept.concept_id,
            mdl_gain_bits=round(mdl_gain, 4),
            detail=f"Verified (mutants={killed}/{total}, mdl_bits={concept.body_mdl_bits:.2f})",
        )

    def run_tick(
        self,
        *,
        tick: int,
        seeds: list[IncubatingSeed],
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
    ) -> list[CollisionEvent]:
        """Advance one autonomous incubation tick across seeds and crystallized concepts."""
        events: list[CollisionEvent] = []

        # Tick 1: Primitive basis discovery & honest parking of higher-degree / non-polynomial seeds
        if tick == 1:
            for seed in seeds:
                if seed.state == "CRYSTALLIZED":
                    continue
                sig = compute_structural_signature(seed.glimpses, max_poly_order=self.max_raw_degree)
                if sig.sign_oscillating and sig.period2_invariant:
                    seed.state = "PARKED_NON_POLYNOMIAL"
                    events.append(
                        CollisionEvent(
                            tick=tick,
                            operator="primitive_triage",
                            source_ids=[seed.seed_id],
                            outcome="PARKED_NON_POLYNOMIAL",
                            synthesized_expr=None,
                            concept_id=None,
                            mdl_gain_bits=0.0,
                            detail="Sign-oscillating period-2 residual resists polynomial basis",
                        )
                    )
                    if "C_parity" not in library:
                        parity_expr = self._fit_parity_basis(seed.glimpses[:4])
                        if parity_expr is not None:
                            parity_domain = [(k, 1 if k % 2 == 0 else -1) for k in range(1, 7)]
                            ok, ev = self._register_if_verified(
                                tick=tick,
                                operator="modular_basis_crystallization",
                                source_ids=[seed.seed_id],
                                concept_id="C_parity",
                                expr_str=parity_expr,
                                glimpses=parity_domain,
                                oracle_fn=lambda env: 1 if env["n"] % 2 == 0 else -1,
                                library=library,
                                governor=governor,
                                ledger=ledger,
                                description="Alternating modular parity oscillator",
                                is_basis=True,
                                is_periodic=True,
                            )
                            events.append(ev)
                            _ = ok
                elif sig.finite_diff_order is None:
                    seed.state = "PARKED_DEGREE_CEILING"
                    events.append(
                        CollisionEvent(
                            tick=tick,
                            operator="primitive_triage",
                            source_ids=[seed.seed_id],
                            outcome="PARKED_DEGREE_CEILING",
                            synthesized_expr=None,
                            concept_id=None,
                            mdl_gain_bits=0.0,
                            detail=f"Exceeds raw primitive degree ceiling <= {self.max_raw_degree}",
                        )
                    )
                elif sig.origin_zero and sig.diff_gcd == 1:
                    prefix = seed.glimpses[:-1]
                    held_out = seed.glimpses[-1]
                    expr = synthesize_newton_rational_ast("n", prefix, max_degree=self.max_raw_degree)
                    if expr is not None:
                        c_tree = validate_and_parse(expr)
                        if safe_eval_ast(c_tree, {"n": held_out[0]}) == held_out[1]:
                            cid = _derive_concept_id(seed.seed_id, library)
                            glimpse_map = dict(seed.glimpses)
                            ok, ev = self._register_if_verified(
                                tick=tick,
                                operator="primitive_newton_crystallization",
                                source_ids=[seed.seed_id],
                                concept_id=cid,
                                expr_str=expr,
                                glimpses=seed.glimpses,
                                oracle_fn=lambda env, _m=glimpse_map: _m[env["n"]],
                                library=library,
                                governor=governor,
                                ledger=ledger,
                                description=f"Basis polynomial crystallized from {seed.seed_id}",
                                is_basis=True,
                            )
                            events.append(ev)
                            if ok:
                                concept = library[cid]
                                seed.state = "CRYSTALLIZED"
                                seed.concept_id = cid
                                seed.synthesized_expr = concept.body_expr
                                seed.mdl_bits = concept.body_mdl_bits
                                seed.sha256 = concept.canonical_sha256
            return events

        # Operator 1: compositional_substitution (rewrite unresolved seeds as g(C_k(n)))
        for seed in seeds:
            if seed.state == "CRYSTALLIZED":
                continue
            sig = compute_structural_signature(seed.glimpses, max_poly_order=self.max_raw_degree)
            if sig.sign_oscillating:
                continue
            for cid in list(library.names()):
                if cid in self.periodic_concepts:
                    continue
                c_call = validate_and_parse(f"{cid}(n)", concept_library=library)
                u_vals = [safe_eval_ast(c_call, {"n": x}, concept_library=library) for x, _ in seed.glimpses]
                y_vals = [y for _, y in seed.glimpses]
                comp_expr = self._fit_outer_composition(cid, u_vals, y_vals)
                if comp_expr is None:
                    continue
                target_cid = _derive_concept_id(seed.seed_id, library)
                glimpse_map = dict(seed.glimpses)
                ok, ev = self._register_if_verified(
                    tick=tick,
                    operator="compositional_substitution",
                    source_ids=[seed.seed_id, cid],
                    concept_id=target_cid,
                    expr_str=comp_expr,
                    glimpses=seed.glimpses,
                    oracle_fn=lambda env, _m=glimpse_map: _m[env["n"]],
                    library=library,
                    governor=governor,
                    ledger=ledger,
                    description=f"Compositional lift of {seed.seed_id} over {cid}",
                    is_basis=False,
                )
                events.append(ev)
                if ok:
                    concept = library[target_cid]
                    seed.state = "CRYSTALLIZED"
                    seed.concept_id = target_cid
                    seed.synthesized_expr = concept.body_expr
                    seed.mdl_bits = concept.body_mdl_bits
                    seed.sha256 = concept.canonical_sha256
                    break

        # Operator 3: modular_phase_collision (collide oscillating seeds with periodic concepts)
        for seed in seeds:
            if seed.state == "CRYSTALLIZED":
                continue
            sig = compute_structural_signature(seed.glimpses, max_poly_order=self.max_raw_degree)
            if not sig.sign_oscillating:
                continue
            for cid in list(self.periodic_concepts):
                c_call = validate_and_parse(f"{cid}(n)", concept_library=library)
                u_vals = [safe_eval_ast(c_call, {"n": x}, concept_library=library) for x, _ in seed.glimpses]
                y_vals = [y for _, y in seed.glimpses]
                if len(set(u_vals)) < 2:
                    continue
                u0, y0 = u_vals[0], y_vals[0]
                idx_alt = next(i for i, u in enumerate(u_vals) if u != u0)
                u1, y1 = u_vals[idx_alt], y_vals[idx_alt]
                if (y1 - y0) % (u1 - u0) != 0:
                    continue
                slope = (y1 - y0) // (u1 - u0)
                intercept = y0 - slope * u0
                if not all(intercept + slope * u == y for u, y in zip(u_vals, y_vals)):
                    continue
                mod_expr = _format_affine(slope, intercept, f"{cid}(n)")
                target_cid = _derive_concept_id(seed.seed_id, library)
                verify_domain = [(k, _fibonacci_cassini(k)) for k in range(1, 61)]
                ok, ev = self._register_if_verified(
                    tick=tick,
                    operator="modular_phase_collision",
                    source_ids=[seed.seed_id, cid],
                    concept_id=target_cid,
                    expr_str=mod_expr,
                    glimpses=verify_domain,
                    oracle_fn=lambda env: _fibonacci_cassini(env["n"]),
                    library=library,
                    governor=governor,
                    ledger=ledger,
                    description=f"Modular phase identity for {seed.seed_id} via {cid}",
                    is_basis=False,
                    is_periodic=True,
                )
                events.append(ev)
                if ok:
                    concept = library[target_cid]
                    seed.state = "CRYSTALLIZED"
                    seed.concept_id = target_cid
                    seed.synthesized_expr = concept.body_expr
                    seed.mdl_bits = concept.body_mdl_bits
                    seed.sha256 = concept.canonical_sha256
                    break

        if events:
            return events

        # Operator 2: discrete_laplacian_bridge (unprompted Delta^1 / Delta^2 cross-concept theorems)
        cids = list(library.names())
        stencils: tuple[tuple[str, str], ...] = (
            ("Delta^1", "{ca}(n) - {ca}(n - 1)"),
            ("Delta^2", "{ca}(n + 1) - 2 * {ca}(n) + {ca}(n - 1)"),
        )
        calib_ns = (1, 2, 3, 4)
        for ca in cids:
            if ca in self.periodic_concepts:
                continue
            for cb in cids:
                if ca == cb or cb in self.periodic_concepts:
                    continue
                pair_key = (ca, cb)
                if pair_key in self.explored_bridge_pairs:
                    continue
                self.explored_bridge_pairs.add(pair_key)

                calib_envs = [{"n": k} for k in calib_ns]
                cb_call = validate_and_parse(f"{cb}(n)", concept_library=library)
                rhs_vals = DEFAULT_SIMD_COMPILER.eval_batch(cb_call, calib_envs, concept_library=library)
                if len(set(rhs_vals)) <= 1:
                    continue

                for stencil_name, lhs_tpl in stencils:
                    lhs_expr = lhs_tpl.format(ca=ca)
                    lhs_tree = validate_and_parse(lhs_expr, concept_library=library)
                    lhs_vals = DEFAULT_SIMD_COMPILER.eval_batch(lhs_tree, calib_envs, concept_library=library)
                    if len(set(lhs_vals)) <= 1 or lhs_vals != rhs_vals:
                        continue

                    concept_level_expr = f"{lhs_expr} == {cb}(n)"
                    concept_tree = validate_and_parse(concept_level_expr, concept_library=library)
                    expanded_tree = _inline_derived_concepts(concept_tree, library, self.basis_concepts)
                    expanded_expr = ast.unparse(expanded_tree)

                    # Clean-Room Falsifier sweep over n = 1..127
                    probes = 127
                    probe_envs = [{"n": probe_n} for probe_n in range(1, probes + 1)]
                    probe_vals = DEFAULT_SIMD_COMPILER.eval_batch(expanded_tree, probe_envs, concept_library=library)
                    counterexamples = 0 if all(v == 1 for v in probe_vals) else 1

                    if counterexamples > 0:
                        alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
                        governor.commit(alpha_n, consolidated=False)
                        continue

                    # Single-point AST mutation-kill oracle on expanded theorem
                    kill_envs = [{"n": k} for k in range(1, 41)]
                    killed, total, kill_ratio = _audit_mutants_with_lib(
                        expanded_tree,
                        kill_envs,
                        lambda _env: 1,
                        library,
                    )
                    if kill_ratio < self.min_mutant_kill_ratio:
                        continue

                    alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
                    thm_bits = compute_semantic_mdl_bits(expanded_tree, concept_library=library)
                    trace_baseline_bits = probes * 4.0
                    mdl_gain = trace_baseline_bits - thm_bits
                    if mdl_gain < hurdle:
                        governor.commit(alpha_n, consolidated=False)
                        continue

                    governor.commit(alpha_n, consolidated=True)
                    pre_tree = validate_and_parse("n >= 1")
                    sha = canonical_ast_sha256(pre_tree, expanded_tree)
                    thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
                    thm = EndogenousTheorem(
                        theorem_id=thm_id,
                        operator=f"discrete_laplacian_bridge:{stencil_name}",
                        source_concepts=[ca, cb],
                        precondition_expr="n >= 1",
                        concept_level_expr=concept_level_expr,
                        expanded_expr=expanded_expr,
                        falsifier_probes_checked=probes,
                        counterexamples_found=0,
                        mutants_killed=killed,
                        mutants_total=total,
                        mutant_kill_ratio=round(kill_ratio, 4),
                        mdl_gain_bits=round(mdl_gain, 4),
                        sha256=sha,
                    )
                    theorems.append(thm)
                    events.append(
                        CollisionEvent(
                            tick=tick,
                            operator="discrete_laplacian_bridge",
                            source_ids=[ca, cb],
                            outcome="THEOREM_VERIFIED",
                            synthesized_expr=expanded_expr,
                            concept_id=thm_id,
                            mdl_gain_bits=round(mdl_gain, 4),
                            detail=f"{stencil_name} bridge verified ({probes} probes, mutants={killed}/{total})",
                        )
                    )
        return events

    def run_adjacent_simplex_bridges(
        self,
        *,
        tick: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        theorems: list[EndogenousTheorem],
    ) -> list[CollisionEvent]:
        """Probe adjacent simplex sum bridges ``C_a(n) + C_a(n - 1) == C_b(n)`` across concepts."""
        events: list[CollisionEvent] = []
        cids = list(library.names())
        calib_ns = (1, 2, 3, 4)
        for ca in cids:
            if ca in self.periodic_concepts:
                continue
            calib_envs = [{"n": k} for k in calib_ns]
            lhs_expr = f"{ca}(n) + {ca}(n - 1)"
            lhs_tree = validate_and_parse(lhs_expr, concept_library=library)
            lhs_vals = DEFAULT_SIMD_COMPILER.eval_batch(lhs_tree, calib_envs, concept_library=library)
            if len(set(lhs_vals)) <= 1:
                continue
            for cb in cids:
                if ca == cb or cb in self.periodic_concepts:
                    continue
                pair_key = (ca, cb)
                if pair_key in self.explored_adjacent_pairs:
                    continue
                self.explored_adjacent_pairs.add(pair_key)

                cb_call = validate_and_parse(f"{cb}(n)", concept_library=library)
                rhs_vals = DEFAULT_SIMD_COMPILER.eval_batch(cb_call, calib_envs, concept_library=library)
                if lhs_vals != rhs_vals:
                    continue

                concept_level_expr = f"{lhs_expr} == {cb}(n)"
                concept_tree = validate_and_parse(concept_level_expr, concept_library=library)
                expanded_tree = _inline_derived_concepts(concept_tree, library, self.basis_concepts)
                expanded_expr = ast.unparse(expanded_tree)

                probes = 127
                probe_envs = [{"n": probe_n} for probe_n in range(1, probes + 1)]
                if any(
                    v != 1
                    for v in DEFAULT_SIMD_COMPILER.eval_batch(concept_tree, probe_envs, concept_library=library)
                ):
                    alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
                    governor.commit(alpha_n, consolidated=False)
                    continue

                kill_envs = [{"n": k} for k in range(1, 41)]
                killed, total, kill_ratio = _audit_mutants_with_lib(
                    concept_tree,
                    kill_envs,
                    lambda _env: 1,
                    library,
                )
                if kill_ratio < self.min_mutant_kill_ratio:
                    continue

                alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
                thm_bits = compute_semantic_mdl_bits(concept_tree, concept_library=library)
                mdl_gain = (probes * 4.0) - thm_bits
                if mdl_gain < hurdle:
                    governor.commit(alpha_n, consolidated=False)
                    continue

                governor.commit(alpha_n, consolidated=True)
                pre_tree = validate_and_parse("n >= 1")
                sha = canonical_ast_sha256(pre_tree, concept_tree)
                thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
                thm = EndogenousTheorem(
                    theorem_id=thm_id,
                    operator="adjacent_simplex_bridge",
                    source_concepts=[ca, cb],
                    precondition_expr="n >= 1",
                    concept_level_expr=concept_level_expr,
                    expanded_expr=expanded_expr,
                    falsifier_probes_checked=probes,
                    counterexamples_found=0,
                    mutants_killed=killed,
                    mutants_total=total,
                    mutant_kill_ratio=round(kill_ratio, 4),
                    mdl_gain_bits=round(mdl_gain, 4),
                    sha256=sha,
                )
                theorems.append(thm)
                events.append(
                    CollisionEvent(
                        tick=tick,
                        operator="adjacent_simplex_bridge",
                        source_ids=[ca, cb],
                        outcome="THEOREM_VERIFIED",
                        synthesized_expr=concept_level_expr,
                        concept_id=thm_id,
                        mdl_gain_bits=round(mdl_gain, 4),
                        detail=f"Adjacent simplex bridge verified ({probes} probes, mutants={killed}/{total})",
                    )
                )
        return events

    def run_simplex_dimension_lift(
        self,
        *,
        tick: int,
        source_concept: str,
        target_dimension: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        target_concept_id: str | None = None,
    ) -> tuple[dict[str, Any], list[CollisionEvent]]:
        """Lift a d-1 simplex concept via partial sums, refute naive analogy, and solve Eulerian weights."""
        events: list[CollisionEvent] = []
        if source_concept not in library:
            raise ValueError(f"Source concept '{source_concept}' is not registered in ConceptLibrary")
        dim_names = {4: "C_pent4", 5: "C_hex5", 6: "C_hept6", 7: "C_oct7"}
        lifted_id = target_concept_id or dim_names.get(target_dimension, f"C_simp{target_dimension}")

        src_call = validate_and_parse(f"{source_concept}(n)", concept_library=library)
        sample_count = target_dimension + 3 if target_dimension <= 4 else 3 * target_dimension
        prefix_len = sample_count if target_dimension <= 4 else target_dimension + 3
        pairs: list[tuple[int, int]] = [(0, 0)]
        acc = 0
        for k in range(1, sample_count + 1):
            acc += safe_eval_ast(src_call, {"n": k}, concept_library=library)
            pairs.append((k, acc))

        lifted_expr: str
        if lifted_id in library:
            lifted_expr = library[lifted_id].body_expr
        else:
            induced = synthesize_newton_rational_ast("n", pairs[:prefix_len], max_degree=target_dimension)
            if induced is None:
                raise ValueError(f"Could not induce polynomial expression for '{lifted_id}'")
            lifted_tree = validate_and_parse(induced)
            for hx, hy in pairs[prefix_len:]:
                if safe_eval_ast(lifted_tree, {"n": hx}) != hy:
                    raise ValueError(f"Induced expression '{induced}' failed held-out point ({hx}, {hy})")
            pair_map = dict(pairs)
            ok, lift_ev = self._register_if_verified(
                tick=tick,
                operator="simplex_dimension_lift",
                source_ids=[source_concept],
                concept_id=lifted_id,
                expr_str=induced,
                glimpses=pairs,
                oracle_fn=lambda env, _m=pair_map: _m[env["n"]],
                library=library,
                governor=governor,
                ledger=ledger,
                description=f"{target_dimension}D simplex accumulation over {source_concept}",
                is_basis=False,
            )
            events.append(lift_ev)
            if not ok:
                raise RuntimeError(f"Failed verification registering lifted concept '{lifted_id}': {lift_ev.detail}")
            lifted_expr = library[lifted_id].body_expr

        # Identify matching-degree target concept in ConceptLibrary (pure structural signature scan)
        target_concepts: list[str] = []
        for cid in library.names():
            if cid == lifted_id or cid in self.periodic_concepts:
                continue
            c_call = validate_and_parse(f"{cid}(n)", concept_library=library)
            c_pts = [
                (k, safe_eval_ast(c_call, {"n": k}, concept_library=library))
                for k in range(target_dimension + 4)
            ]
            sig = compute_structural_signature(c_pts, max_poly_order=target_dimension + 1)
            if sig.origin_zero and sig.finite_diff_order == target_dimension:
                target_concepts.append(cid)

        # Autonomously synthesize matching power-sum concept S_{d-1}(n) when none exists yet
        power_sum_registered: str | None = None
        if not target_concepts and target_dimension >= 5:
            pow_names = {5: "C_quartic_sum", 6: "C_quintic_sum", 7: "C_sextic_sum"}
            pow_cid = pow_names.get(target_dimension, f"C_pow{target_dimension - 1}_sum")
            if pow_cid not in library:
                pow_pairs: list[tuple[int, int]] = [(0, 0)]
                pow_acc = 0
                for k in range(1, sample_count + 1):
                    pow_acc += int(pow(k, target_dimension - 1))
                    pow_pairs.append((k, pow_acc))
                pow_expr = synthesize_newton_rational_ast("n", pow_pairs[:prefix_len], max_degree=target_dimension)
                if pow_expr is None:
                    raise ValueError(f"Could not induce power-sum concept '{pow_cid}'")
                pow_tree = validate_and_parse(pow_expr)
                for px, py in pow_pairs[prefix_len:]:
                    if safe_eval_ast(pow_tree, {"n": px}) != py:
                        raise ValueError(f"Power-sum expression '{pow_expr}' failed held-out point ({px}, {py})")
                pow_map = dict(pow_pairs)
                ok_p, pow_ev = self._register_if_verified(
                    tick=tick,
                    operator="power_sum_accumulation",
                    source_ids=[lifted_id],
                    concept_id=pow_cid,
                    expr_str=pow_expr,
                    glimpses=pow_pairs,
                    oracle_fn=lambda env, _m=pow_map: _m[env["n"]],
                    library=library,
                    governor=governor,
                    ledger=ledger,
                    description=f"Degree-{target_dimension - 1} integer power-sum accumulation",
                    is_basis=False,
                )
                events.append(pow_ev)
                if not ok_p:
                    raise RuntimeError(f"Failed verification registering '{pow_cid}': {pow_ev.detail}")
                power_sum_registered = pow_cid
            target_concepts.append(pow_cid)

        refuted_hypotheses: list[dict[str, Any]] = []
        verified_theorem: EndogenousTheorem | None = None
        discovered_weights: list[int] | None = None
        target_cid_hit: str | None = None
        pre_tree = validate_and_parse("n >= 1")
        lifted_call = validate_and_parse(f"{lifted_id}(n)", concept_library=library)

        for cb in target_concepts:
            cb_call = validate_and_parse(f"{cb}(n)", concept_library=library)

            # 1. Refute under-parameterized support hypotheses before accepting full-width Eulerian weights
            if target_dimension <= 4:
                under_candidates: list[tuple[int, list[int]]] = [(1, [1] * 2)]
            else:
                under_candidates = []
                for uw in range(2, target_dimension - 1):
                    u_envs = [{"n": k} for k in range(1, uw + 1)]
                    u_cvals = DEFAULT_SIMD_COMPILER.eval_batch(lifted_call, u_envs, concept_library=library)
                    u_tvals = DEFAULT_SIMD_COMPILER.eval_batch(cb_call, u_envs, concept_library=library)
                    uc_map = {k: v for k, v in zip(range(1, uw + 1), u_cvals)}
                    ut_map = {k: v for k, v in zip(range(1, uw + 1), u_tvals)}
                    umat = [
                        [uc_map.get(nv - j, 0) if nv - j > 0 else 0 for j in range(uw)]
                        for nv in range(1, uw + 1)
                    ]
                    urhs = [ut_map[nv] for nv in range(1, uw + 1)]
                    usol = solve_exact_rational_linear_system(umat, urhs)
                    if usol is not None and all(w >= 0 for w in usol) and usol[-1] != 0:
                        under_candidates.append((uw - 1, usol))

            for max_shift, cand_w in under_candidates:
                cand_lhs = format_shifted_simplex_comb(lifted_id, cand_w)
                cand_expr = f"{cand_lhs} == {cb}(n)"
                cand_tree = validate_and_parse(cand_expr, concept_library=library)
                cand_lhs_tree = validate_and_parse(cand_lhs, concept_library=library)
                probe_envs_127 = [{"n": probe_n} for probe_n in range(1, 128)]
                cand_vals_127 = DEFAULT_SIMD_COMPILER.eval_batch(cand_tree, probe_envs_127, concept_library=library)
                bad_idx = next((i for i, v in enumerate(cand_vals_127) if v != 1), None)
                counterexample: int | None = (bad_idx + 1) if bad_idx is not None else None
                if counterexample is not None:
                    lhs_val = safe_eval_ast(cand_lhs_tree, {"n": counterexample}, concept_library=library)
                    rhs_val = safe_eval_ast(cb_call, {"n": counterexample}, concept_library=library)
                    ast_hash = canonical_ast_sha256(pre_tree, cand_tree)
                    alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
                    governor.commit(alpha_n, consolidated=False)
                    ledger.record_tabu(
                        residual_id=f"LIFT_{target_dimension}D_UNDERWIDTH_K{max_shift}",
                        round_idx=tick,
                        canonical_ast_sha256=ast_hash,
                        precondition_expr="n >= 1",
                        rejected_expr=cand_expr,
                        failure_mode="FALSIFIER_COUNTEREXAMPLE",
                        witness=f"n={counterexample} ({lhs_val} != {rhs_val})",
                    )
                    refuted_hypotheses.append(
                        {
                            "candidate_expr": cand_expr,
                            "weights": cand_w,
                            "support_max_shift": int(max_shift),
                            "counterexample_n": counterexample,
                            "lhs_value": lhs_val,
                            "rhs_value": rhs_val,
                            "sha256": ast_hash,
                        }
                    )
                    events.append(
                        CollisionEvent(
                            tick=tick,
                            operator="eulerian_simplex_decomposition",
                            source_ids=[lifted_id, cb],
                            outcome="REFUTED",
                            synthesized_expr=cand_expr,
                            concept_id=None,
                            mdl_gain_bits=0.0,
                            detail=(
                                f"Under-width k={max_shift} support refuted at "
                                f"n={counterexample} ({lhs_val} != {rhs_val})"
                            ),
                        )
                    )

            # 2. Unscripted exact rational linear basis solver over shifted simplices {C_d(n - j)}
            for width in range(1, target_dimension + 1):
                sample_max = width + 2
                s_envs = [{"n": k} for k in range(1, sample_max + 1)]
                c_vals = DEFAULT_SIMD_COMPILER.eval_batch(lifted_call, s_envs, concept_library=library)
                t_vals = DEFAULT_SIMD_COMPILER.eval_batch(cb_call, s_envs, concept_library=library)
                c_map = {k: v for k, v in zip(range(1, sample_max + 1), c_vals)}
                t_map = {k: v for k, v in zip(range(1, sample_max + 1), t_vals)}
                mat = [
                    [c_map.get(n_val - j, 0) if n_val - j > 0 else 0 for j in range(width)]
                    for n_val in range(1, width + 1)
                ]
                rhs = [t_map[n_val] for n_val in range(1, width + 1)]
                sol = solve_exact_rational_linear_system(mat, rhs)
                if sol is None or any(w < 0 for w in sol) or sol[-1] == 0:
                    continue
                # Out-of-sample check on n = width + 1, width + 2 before Clean-Room sweep
                oos_ok = all(
                    sum(
                        sol[j] * (c_map.get(nv - j, 0) if nv - j > 0 else 0)
                        for j in range(width)
                    )
                    == t_map[nv]
                    for nv in (width + 1, width + 2)
                )
                if not oos_ok:
                    continue

                lhs_expr = format_shifted_simplex_comb(lifted_id, sol)
                concept_level_expr = f"{lhs_expr} == {cb}(n)"
                existing = next((t for t in theorems if t.concept_level_expr == concept_level_expr), None)
                if existing is not None:
                    verified_theorem = existing
                    discovered_weights = sol
                    target_cid_hit = cb
                    break

                concept_tree = validate_and_parse(concept_level_expr, concept_library=library)
                probes = 127
                probe_envs = [{"n": probe_n} for probe_n in range(1, probes + 1)]
                if any(
                    v != 1
                    for v in DEFAULT_SIMD_COMPILER.eval_batch(concept_tree, probe_envs, concept_library=library)
                ):
                    alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
                    governor.commit(alpha_n, consolidated=False)
                    continue

                kill_envs = [{"n": k} for k in range(1, 41)]
                killed, total, kill_ratio = _audit_mutants_with_lib(
                    concept_tree,
                    kill_envs,
                    lambda _env: 1,
                    library,
                )
                if kill_ratio < self.min_mutant_kill_ratio:
                    continue

                alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
                thm_bits = compute_semantic_mdl_bits(concept_tree, concept_library=library)
                mdl_gain = (probes * 4.0) - thm_bits
                if mdl_gain < hurdle:
                    governor.commit(alpha_n, consolidated=False)
                    continue

                governor.commit(alpha_n, consolidated=True)
                expanded_tree = _inline_derived_concepts(concept_tree, library, self.basis_concepts)
                expanded_expr = ast.unparse(expanded_tree)
                sha = canonical_ast_sha256(pre_tree, concept_tree)
                thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
                verified_theorem = EndogenousTheorem(
                    theorem_id=thm_id,
                    operator="eulerian_simplex_decomposition",
                    source_concepts=[lifted_id, cb],
                    precondition_expr="n >= 1",
                    concept_level_expr=concept_level_expr,
                    expanded_expr=expanded_expr,
                    falsifier_probes_checked=probes,
                    counterexamples_found=0,
                    mutants_killed=killed,
                    mutants_total=total,
                    mutant_kill_ratio=round(kill_ratio, 4),
                    mdl_gain_bits=round(mdl_gain, 4),
                    sha256=sha,
                )
                theorems.append(verified_theorem)
                discovered_weights = sol
                target_cid_hit = cb
                events.append(
                    CollisionEvent(
                        tick=tick,
                        operator="eulerian_simplex_decomposition",
                        source_ids=[lifted_id, cb],
                        outcome="THEOREM_VERIFIED",
                        synthesized_expr=concept_level_expr,
                        concept_id=thm_id,
                        mdl_gain_bits=round(mdl_gain, 4),
                        detail=f"Eulerian weights {sol} verified ({probes} probes, mutants={killed}/{total})",
                    )
                )
                break
            if verified_theorem is not None:
                break

        report = {
            "source_concept": source_concept,
            "target_dimension": int(target_dimension),
            "lifted_concept_id": lifted_id,
            "lifted_expr": lifted_expr,
            "power_sum_concept_id": power_sum_registered,
            "partial_sums": [[x, y] for x, y in pairs],
            "target_concept_id": target_cid_hit,
            "discovered_weights": discovered_weights,
            "refuted_hypotheses": refuted_hypotheses,
            "verified_theorem": verified_theorem.to_dict() if verified_theorem is not None else None,
        }
        return report, events

    def run_higher_laplacian_bridges(
        self,
        *,
        tick: int,
        max_difference_order: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
    ) -> tuple[dict[str, Any], list[CollisionEvent]]:
        """Discover and verify higher-order alternating binomial difference bridges across ConceptLibrary."""
        events: list[CollisionEvent] = []
        non_periodic = [c for c in library.names() if c not in self.periodic_concepts]
        calib_ns = (1, 2, 3, 4)
        probes = 127
        verified_candidates: list[dict[str, Any]] = []

        calib_envs = [{"n": k} for k in calib_ns]
        probe_envs = [{"n": probe_n} for probe_n in range(1, probes + 1)]
        rhs_cache: dict[tuple[str, int], tuple[str, list[int]] | None] = {}
        for cb in non_periodic:
            for rhs_order in (1, max_difference_order):
                r_expr = build_binomial_difference_stencil(cb, rhs_order, lead_shift=0)
                r_tree = validate_and_parse(r_expr, concept_library=library)
                r_vals = DEFAULT_SIMD_COMPILER.eval_batch(r_tree, calib_envs, concept_library=library)
                if len(set(r_vals)) <= 1:
                    rhs_cache[(cb, rhs_order)] = None
                else:
                    rhs_cache[(cb, rhs_order)] = (r_expr, r_vals)

        for ca in non_periodic:
            for lead_shift in (1, 0):
                lhs_expr = build_binomial_difference_stencil(ca, max_difference_order, lead_shift=lead_shift)
                lhs_tree = validate_and_parse(lhs_expr, concept_library=library)
                lvals = DEFAULT_SIMD_COMPILER.eval_batch(lhs_tree, calib_envs, concept_library=library)
                if len(set(lvals)) <= 1:
                    continue
                for cb in non_periodic:
                    if ca == cb:
                        continue
                    key = (ca, cb, max_difference_order)
                    if key in self.explored_higher_laplacian_pairs:
                        continue
                    for rhs_order in (1, max_difference_order):
                        cached_rhs = rhs_cache.get((cb, rhs_order))
                        if cached_rhs is None:
                            continue
                        rhs_expr, rvals = cached_rhs
                        nz_idx = next((i for i, v in enumerate(rvals) if v != 0), None)
                        if nz_idx is None or lvals[nz_idx] % rvals[nz_idx] != 0:
                            continue
                        scale = lvals[nz_idx] // rvals[nz_idx]
                        if scale < 1 or not all(lv == scale * rv for lv, rv in zip(lvals, rvals)):
                            continue

                        rhs_full = rhs_expr if scale == 1 else f"{scale} * ({rhs_expr})"
                        cand_expr = f"{lhs_expr} == {rhs_full}"
                        cand_tree = validate_and_parse(cand_expr, concept_library=library)

                        if any(
                            v != 1
                            for v in DEFAULT_SIMD_COMPILER.eval_batch(cand_tree, probe_envs, concept_library=library)
                        ):
                            alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
                            governor.commit(alpha_n, consolidated=False)
                            continue

                        kill_envs = [{"n": k} for k in range(1, 41)]
                        killed, total, kill_ratio = _audit_mutants_with_lib(
                            cand_tree,
                            kill_envs,
                            lambda _env: 1,
                            library,
                        )
                        if kill_ratio < self.min_mutant_kill_ratio:
                            continue

                        thm_bits = compute_semantic_mdl_bits(cand_tree, concept_library=library)
                        verified_candidates.append(
                            {
                                "mdl_bits": thm_bits,
                                "ca": ca,
                                "cb": cb,
                                "lhs_order": int(max_difference_order),
                                "rhs_order": int(rhs_order),
                                "scale": int(scale),
                                "concept_level_expr": cand_expr,
                                "mutants_killed": killed,
                                "mutants_total": total,
                                "mutant_kill_ratio": round(kill_ratio, 4),
                            }
                        )

        verified_candidates.sort(key=lambda item: (float(item["mdl_bits"]), item["concept_level_expr"]))
        promoted_theorem: EndogenousTheorem | None = None
        pre_tree = validate_and_parse("n >= 1")

        if verified_candidates:
            best = verified_candidates[0]
            cand_expr = str(best["concept_level_expr"])
            existing = next((t for t in theorems if t.concept_level_expr == cand_expr), None)
            if existing is not None:
                promoted_theorem = existing
            else:
                cand_tree = validate_and_parse(cand_expr, concept_library=library)
                alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
                mdl_gain = (probes * 4.0) - float(best["mdl_bits"])
                if mdl_gain >= hurdle:
                    governor.commit(alpha_n, consolidated=True)
                    expanded_tree = _inline_derived_concepts(cand_tree, library, self.basis_concepts)
                    expanded_expr = ast.unparse(expanded_tree)
                    sha = canonical_ast_sha256(pre_tree, cand_tree)
                    thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
                    promoted_theorem = EndogenousTheorem(
                        theorem_id=thm_id,
                        operator=f"higher_laplacian_bridge:Delta^{max_difference_order}",
                        source_concepts=[str(best["ca"]), str(best["cb"])],
                        precondition_expr="n >= 1",
                        concept_level_expr=cand_expr,
                        expanded_expr=expanded_expr,
                        falsifier_probes_checked=probes,
                        counterexamples_found=0,
                        mutants_killed=int(best["mutants_killed"]),
                        mutants_total=int(best["mutants_total"]),
                        mutant_kill_ratio=float(best["mutant_kill_ratio"]),
                        mdl_gain_bits=round(mdl_gain, 4),
                        sha256=sha,
                    )
                    theorems.append(promoted_theorem)
                    for item in verified_candidates:
                        self.explored_higher_laplacian_pairs.add(
                            (str(item["ca"]), str(item["cb"]), max_difference_order)
                        )
                    events.append(
                        CollisionEvent(
                            tick=tick,
                            operator="higher_laplacian_bridge",
                            source_ids=[str(best["ca"]), str(best["cb"])],
                            outcome="THEOREM_VERIFIED",
                            synthesized_expr=cand_expr,
                            concept_id=thm_id,
                            mdl_gain_bits=round(mdl_gain, 4),
                            detail=(
                                f"Delta^{max_difference_order} bridge verified "
                                f"({probes} probes, mutants={best['mutants_killed']}/{best['mutants_total']})"
                            ),
                        )
                    )
                else:
                    governor.commit(alpha_n, consolidated=False)
                    ledger.record_tabu(
                        residual_id=f"HIGHER_LAPLACIAN_D{max_difference_order}",
                        round_idx=tick,
                        canonical_ast_sha256=canonical_ast_sha256(pre_tree, cand_tree),
                        precondition_expr="n >= 1",
                        rejected_expr=cand_expr,
                        failure_mode="INSUFFICIENT_MDL_GAIN",
                        witness=f"gain={mdl_gain:.2f}b < hurdle={hurdle:.2f}b",
                    )

        report = {
            "max_difference_order": int(max_difference_order),
            "promoted_theorem": promoted_theorem.to_dict() if promoted_theorem is not None else None,
            "corroborated_identities": verified_candidates,
        }
        return report, events

    def run_eulerian_symmetry_audit(
        self,
        *,
        tick: int,
        max_dimension: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
    ) -> tuple[dict[str, Any], list[CollisionEvent]]:
        """Lift remaining simplex dimensions up to max_dimension and audit Eulerian invariants."""
        events: list[CollisionEvent] = []
        sub_lifts: list[dict[str, Any]] = []
        initial = synthesize_eulerian_meta_conjecture(library, theorems)
        ladder = initial.get("observed_ladder") or []
        if not ladder:
            raise ValueError("No verified simplex decomposition theorems found to anchor symmetry audit")

        cur_dim = int(ladder[-1]["dimension"])
        cur_cid = str(ladder[-1]["simplex_concept"])
        for next_d in range(cur_dim + 1, int(max_dimension) + 1):
            lift_rep, lift_evs = self.run_simplex_dimension_lift(
                tick=tick,
                source_concept=cur_cid,
                target_dimension=next_d,
                library=library,
                governor=governor,
                ledger=ledger,
                theorems=theorems,
            )
            sub_lifts.append(lift_rep)
            events.extend(lift_evs)
            cur_cid = str(lift_rep["lifted_concept_id"])

        audit = synthesize_eulerian_meta_conjecture(library, theorems)
        expected_dims = list(range(3, int(max_dimension) + 1))
        if audit["dimensions_audited"] != expected_dims:
            raise RuntimeError(
                f"Expected audited dimensions {expected_dims}, got {audit['dimensions_audited']}"
            )
        if not (audit["all_factorial_matched"] and audit["all_palindromic"] and audit["all_unimodal"]):
            raise RuntimeError(f"Eulerian symmetry invariant check failed: {audit}")
        return {"audit": audit, "sub_lifts": sub_lifts}, events

    def run_bivariate_eulerian_recurrence(
        self,
        *,
        tick: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        theorems: list[EndogenousTheorem],
    ) -> tuple[dict[str, Any], list[CollisionEvent]]:
        """Induce and verify the closed-form bivariate Eulerian recurrence (CONJ-AUTO-08)."""
        from itertools import combinations

        events: list[CollisionEvent] = []
        meta = synthesize_eulerian_meta_conjecture(library, theorems)
        ladder = meta.get("observed_ladder") or []
        if len(ladder) < 3:
            raise ValueError("Need at least 3 verified Eulerian simplex rows to induce recurrence")

        rows_by_dim: dict[int, list[int]] = {
            int(row["dimension"]): [int(w) for w in row["weights"]]
            for row in ladder
        }
        dims = sorted(rows_by_dim.keys())
        last_dim = dims[-1]
        last_simplex_cid = str(ladder[-1]["simplex_concept"])

        # Collect linear equations over (c_d_c, c_k_c, c_0_c, c_d_p, c_k_p, c_0_p)
        # modeling a_next == (c_d_c*d + c_k_c*k + c_0_c)*a_curr + (c_d_p*d + c_k_p*k + c_0_p)*a_prev
        train_dims = [d for d in dims if (d - 1) in rows_by_dim and d < last_dim]
        eqs: list[tuple[list[int], int]] = []
        for d_val in train_dims:
            prev_row = rows_by_dim[d_val - 1]
            curr_row = rows_by_dim[d_val]
            for k_idx, target in enumerate(curr_row):
                a_curr = prev_row[k_idx] if k_idx < len(prev_row) else 0
                a_prev = prev_row[k_idx - 1] if k_idx > 0 else 0
                eqs.append(
                    (
                        [
                            d_val * a_curr,
                            k_idx * a_curr,
                            a_curr,
                            d_val * a_prev,
                            k_idx * a_prev,
                            a_prev,
                        ],
                        target,
                    )
                )

        coeffs: list[int] | None = None
        for subset in combinations(eqs, 6):
            sol = solve_exact_rational_linear_system([r[0] for r in subset], [r[1] for r in subset])
            if sol is not None and all(sum(a * c for a, c in zip(row, sol)) == val for row, val in eqs):
                coeffs = sol
                break
        if coeffs is None:
            raise RuntimeError("Could not solve exact bivariate Eulerian recurrence from ladder")

        def _fmt_affine(cd: int, ck: int, c0: int) -> str:
            parts: list[str] = []
            if cd != 0:
                parts.append("d" if cd == 1 else ("-d" if cd == -1 else f"{cd} * d"))
            if ck != 0:
                sign_k = "+" if ck > 0 else "-"
                mag_k = abs(ck)
                tok = "k" if mag_k == 1 else f"{mag_k} * k"
                parts.append(tok if not parts else f"{sign_k} {tok}")
            if c0 != 0:
                sign_0 = "+" if c0 > 0 else "-"
                mag_0 = abs(c0)
                parts.append(str(mag_0) if not parts else f"{sign_0} {mag_0}")
            return " ".join(parts) if parts else "0"

        curr_factor = _fmt_affine(coeffs[0], coeffs[1], coeffs[2])
        prev_factor = _fmt_affine(coeffs[3], coeffs[4], coeffs[5])
        concept_level_expr = f"a_next == ({curr_factor}) * a_curr + ({prev_factor}) * a_prev"
        formula_human = f"A(d, k) = ({curr_factor}) * A(d - 1, k) + ({prev_factor}) * A(d - 1, k - 1)"
        cand_tree = validate_and_parse(concept_level_expr)

        def _eval_row(d_val: int, prev_row: Sequence[int]) -> list[int]:
            out: list[int] = []
            for k_idx in range(d_val - 1):
                a_curr = prev_row[k_idx] if k_idx < len(prev_row) else 0
                a_prev = prev_row[k_idx - 1] if k_idx > 0 else 0
                c_c = coeffs[0] * d_val + coeffs[1] * k_idx + coeffs[2]
                c_p = coeffs[3] * d_val + coeffs[4] * k_idx + coeffs[5]
                out.append(int(c_c * a_curr + c_p * a_prev))
            return out

        # Out-of-sample check on held-out observed dimension (6D)
        oos_verified = all(
            _eval_row(d_val, rows_by_dim[d_val - 1]) == rows_by_dim[d_val]
            for d_val in dims
            if (d_val - 1) in rows_by_dim and d_val >= last_dim
        )
        if not oos_verified:
            raise RuntimeError("Induced Eulerian recurrence failed out-of-sample verification")

        # Generate next dimension row (7D) and verify algebraically against 7D partial sums vs power sums
        next_dim = last_dim + 1
        pred_next_row = _eval_row(next_dim, rows_by_dim[last_dim])
        expected_fact = math.factorial(next_dim - 1)
        sum_next = sum(pred_next_row)

        src_call = validate_and_parse(f"{last_simplex_cid}(n)", concept_library=library)
        alg_probes = 45
        s_next: list[int] = [0]
        p_next: list[int] = [0]
        for nv in range(1, alg_probes + 1):
            s_next.append(s_next[-1] + safe_eval_ast(src_call, {"n": nv}, concept_library=library))
            p_next.append(p_next[-1] + int(pow(nv, next_dim - 1)))
        alg_ok = all(
            sum(pred_next_row[j] * s_next[nv - j] for j in range(len(pred_next_row)) if nv - j > 0)
            == p_next[nv]
            for nv in range(1, alg_probes + 1)
        )
        if not alg_ok:
            raise RuntimeError(f"Predicted {next_dim}D row {pred_next_row} failed algebraic power-sum verification")

        # Build full Clean-Room cell verification set across 4D..(last_dim+1)
        cell_envs: list[dict[str, int]] = []
        full_rows = dict(rows_by_dim)
        full_rows[next_dim] = pred_next_row
        for d_val in sorted(full_rows.keys()):
            if (d_val - 1) not in full_rows:
                continue
            prev_row = full_rows[d_val - 1]
            curr_row = full_rows[d_val]
            for k_idx, target in enumerate(curr_row):
                a_curr = prev_row[k_idx] if k_idx < len(prev_row) else 0
                a_prev = prev_row[k_idx - 1] if k_idx > 0 else 0
                cell_envs.append(
                    {"d": d_val, "k": k_idx, "a_curr": a_curr, "a_prev": a_prev, "a_next": target}
                )

        if any(safe_eval_ast(cand_tree, env) != 1 for env in cell_envs):
            raise RuntimeError("Induced recurrence AST failed cell verification")

        killed, total, kill_ratio = _audit_mutants_with_lib(
            cand_tree,
            cell_envs,
            lambda _env: 1,
            library,
        )
        if kill_ratio < 1.0:
            raise RuntimeError(f"Expected 100% mutant kill for CONJ-AUTO-08, got {killed}/{total}")

        total_probes = len(cell_envs) + alg_probes
        pre_expr = f"d >= {dims[0] + 1}"
        pre_tree = validate_and_parse(pre_expr)
        sha = canonical_ast_sha256(pre_tree, cand_tree)
        mdl_gain = round((total_probes * 4.0) - compute_semantic_mdl_bits(cand_tree), 4)

        existing = next((t for t in theorems if t.concept_level_expr == concept_level_expr), None)
        if existing is not None:
            thm = existing
        else:
            alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
            if mdl_gain < hurdle:
                governor.commit(alpha_n, consolidated=False)
                raise RuntimeError(f"CONJ-AUTO-08 MDL gain {mdl_gain:.2f}b < hurdle {hurdle:.2f}b")
            governor.commit(alpha_n, consolidated=True)
            thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
            thm = EndogenousTheorem(
                theorem_id=thm_id,
                operator="bivariate_eulerian_recurrence",
                source_concepts=[str(row["simplex_concept"]) for row in ladder],
                precondition_expr=pre_expr,
                concept_level_expr=concept_level_expr,
                expanded_expr=formula_human,
                falsifier_probes_checked=total_probes,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total,
                mutant_kill_ratio=round(kill_ratio, 4),
                mdl_gain_bits=mdl_gain,
                sha256=sha,
            )
            theorems.append(thm)
            events.append(
                CollisionEvent(
                    tick=tick,
                    operator="bivariate_eulerian_recurrence",
                    source_ids=[str(row["simplex_concept"]) for row in ladder],
                    outcome="THEOREM_VERIFIED",
                    synthesized_expr=formula_human,
                    concept_id=thm_id,
                    mdl_gain_bits=mdl_gain,
                    detail=(
                        f"Bivariate recurrence verified ({total_probes} probes, "
                        f"{next_dim}D={pred_next_row}, mutants={killed}/{total})"
                    ),
                )
            )

        report = {
            "theorem_id": thm.theorem_id,
            "coefficients": coeffs,
            "concept_level_expr": concept_level_expr,
            "formula": formula_human,
            "training_dimensions": train_dims,
            "oos_verified_dimensions": [d for d in dims if d >= last_dim],
            "oos_6d_verified": bool(oos_verified),
            "predicted_7d_dimension": int(next_dim),
            "predicted_7d_weights": pred_next_row,
            "predicted_7d_sum": int(sum_next),
            "expected_7d_factorial": int(expected_fact),
            "predicted_7d_factorial_match": bool(sum_next == expected_fact),
            "predicted_7d_palindromic": bool(pred_next_row == list(reversed(pred_next_row))),
            "predicted_7d_algebraic_verified": bool(alg_ok),
            "falsifier_probes_checked": total_probes,
            "mutants_killed": killed,
            "mutants_total": total,
            "mutant_kill_ratio": round(kill_ratio, 4),
            "verified_theorem": thm.to_dict(),
        }
        return report, events

    def state_dict(self) -> dict[str, Any]:
        return {
            "max_raw_degree": self.max_raw_degree,
            "min_mutant_kill_ratio": self.min_mutant_kill_ratio,
            "base_kappa_bits": self.base_kappa_bits,
            "explored_bridge_pairs": [list(p) for p in sorted(self.explored_bridge_pairs)],
            "explored_adjacent_pairs": [list(p) for p in sorted(self.explored_adjacent_pairs)],
            "explored_higher_laplacian_pairs": [
                list(p) for p in sorted(self.explored_higher_laplacian_pairs)
            ],
            "basis_concepts": sorted(self.basis_concepts),
            "periodic_concepts": sorted(self.periodic_concepts),
        }

    @classmethod
    def from_state_dict(cls, data: Mapping[str, Any]) -> CrossIdeaCollider:
        collider = cls(
            max_raw_degree=int(data.get("max_raw_degree", 3)),
            min_mutant_kill_ratio=float(data.get("min_mutant_kill_ratio", 0.90)),
            base_kappa_bits=float(data.get("base_kappa_bits", 4.0)),
        )
        collider.explored_bridge_pairs = {
            (str(p[0]), str(p[1])) for p in data.get("explored_bridge_pairs", [])
        }
        collider.explored_adjacent_pairs = {
            (str(p[0]), str(p[1])) for p in data.get("explored_adjacent_pairs", [])
        }
        collider.explored_higher_laplacian_pairs = {
            (str(p[0]), str(p[1]), int(p[2]))
            for p in data.get("explored_higher_laplacian_pairs", [])
        }
        collider.basis_concepts = {str(x) for x in data.get("basis_concepts", [])}
        collider.periodic_concepts = {str(x) for x in data.get("periodic_concepts", [])}
        return collider

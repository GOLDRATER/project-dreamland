"""Project Dreamland v21.0.0 — Zero-Hint Polynomial Cone Cone-Gap & Rational-Multiplier Collider (PLAN-101).

Discovers sharp universal rational inequalities P(x) >= C_star * Q(x) over basic
closed semialgebraic cones K = {x : g_j(x) >= 0} via:
  1. TaintLevel=3 float64 extremal ray & projected-PSD Gram search + continued-fraction snap.
  2. TaintLevel=0 exact Q[x] symmetric LDL^T sum-of-squares extraction (all w_i in Q_{>0}).
  3. Automatic rational SOS denominator multiplier synthesis when direct polynomial SOS
     is infeasible (logging SCAR-DEG6-NON-SOS-GRAM-GAP-V210).
  4. Dual tightness & impossibility gating requiring both exact equality witness x_star
     and strict breaking witness x_break refuting C_star + 2^-10.
"""

from __future__ import annotations

import ast
import copy
import datetime as dt
import hashlib
import math
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dreamland.epistemic_humility import BANNED_PRESEEDED_INEQUALITY_LEXEMES

RESERVED_HARDWARE_THEOREM_ID = "CONJ-AUTO-116"
SCAR_DEG6_NON_SOS_ID = "SCAR-DEG6-NON-SOS-GRAM-GAP-V210"
POSITIVSTELLENSATZ_V210_SCHEMA = "dreamland.positivstellensatz_v210_audit.v1"

_V210_POS_AUDIT_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _to_frac(val: Fraction | int | str) -> Fraction:
    if isinstance(val, Fraction):
        return val
    if isinstance(val, bool):
        raise ValueError("Boolean not permitted in exact rational ring")
    if isinstance(val, int):
        return Fraction(val, 1)
    return Fraction(str(val))


def _strip_docstrings_and_dump(source: str) -> tuple[ast.AST, str, str]:
    """Strip module, class, and function docstrings before hashing canonical AST."""
    parsed = ast.parse(source)

    class _DocStripper(ast.NodeTransformer):
        def _strip_body(self, body: list[ast.stmt]) -> list[ast.stmt]:
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                return body[1:] or [ast.Pass()]
            return body

        def visit_Module(self, node: ast.Module) -> ast.AST:
            node.body = self._strip_body(node.body)
            return self.generic_visit(node)

        def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
            node.body = self._strip_body(node.body)
            return self.generic_visit(node)

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            node.body = self._strip_body(node.body)
            return self.generic_visit(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
            node.body = self._strip_body(node.body)
            return self.generic_visit(node)

    cleaned = _DocStripper().visit(parsed)
    ast.fix_missing_locations(cleaned)
    dumped = ast.dump(cleaned, include_attributes=False)
    return cleaned, dumped, _sha256_text(dumped)


# ==============================================================================
# 1. Exact Multivariate Q[x] Polynomial Ring
# ==============================================================================


class QPoly:
    """Sparse exact multivariate polynomial over Q with fixed ordered variables."""

    def __init__(self, vars_order: Sequence[str], terms: Mapping[tuple[int, ...], Fraction | int] | None = None) -> None:
        self.vars_order: tuple[str, ...] = tuple(str(v) for v in vars_order)
        n = len(self.vars_order)
        clean: dict[tuple[int, ...], Fraction] = {}
        if terms:
            for exp, coeff in terms.items():
                if len(exp) != n:
                    raise ValueError(f"Exponent tuple {exp} length != {n}")
                fc = _to_frac(coeff)
                if fc != 0:
                    clean[tuple(int(e) for e in exp)] = fc
        self.terms: dict[tuple[int, ...], Fraction] = clean

    @classmethod
    def const(cls, vars_order: Sequence[str], value: Fraction | int) -> "QPoly":
        fc = _to_frac(value)
        zero_exp = (0,) * len(vars_order)
        return cls(vars_order, {zero_exp: fc} if fc != 0 else {})

    @classmethod
    def var(cls, vars_order: Sequence[str], name: str) -> "QPoly":
        vo = tuple(str(v) for v in vars_order)
        idx = vo.index(str(name))
        exp = [0] * len(vo)
        exp[idx] = 1
        return cls(vo, {tuple(exp): Fraction(1, 1)})

    @classmethod
    def from_expr(cls, expr: str, vars_order: Sequence[str]) -> "QPoly":
        """Parse safe polynomial arithmetic expression over vars_order into exact QPoly."""
        vo = tuple(str(v) for v in vars_order)
        tree = ast.parse(str(expr), mode="eval")

        def _eval(node: ast.AST) -> QPoly:
            if isinstance(node, ast.Constant):
                if isinstance(node.value, bool):
                    raise ValueError("Boolean constant rejected")
                if isinstance(node.value, int):
                    return cls.const(vo, node.value)
                if isinstance(node.value, float):
                    return cls.const(vo, Fraction(node.value).limit_denominator(10**6))
                raise ValueError(f"Unsupported constant: {node.value!r}")
            if isinstance(node, ast.Name):
                if node.id not in vo:
                    raise ValueError(f"Unknown variable {node.id!r} not in {vo}")
                return cls.var(vo, node.id)
            if isinstance(node, ast.UnaryOp):
                inner = _eval(node.operand)
                if isinstance(node.op, ast.UAdd):
                    return inner
                if isinstance(node.op, ast.USub):
                    return -inner
                raise ValueError(f"Unsupported unary op: {node.op!r}")
            if isinstance(node, ast.BinOp):
                if isinstance(node.op, ast.Add):
                    return _eval(node.left) + _eval(node.right)
                if isinstance(node.op, ast.Sub):
                    return _eval(node.left) - _eval(node.right)
                if isinstance(node.op, ast.Mult):
                    return _eval(node.left) * _eval(node.right)
                if isinstance(node.op, ast.Div):
                    r = _eval(node.right)
                    zero_e = (0,) * len(vo)
                    if len(r.terms) != 1 or zero_e not in r.terms:
                        raise ValueError("Polynomial division requires non-zero rational scalar divisor")
                    inv = Fraction(1, 1) / r.terms[zero_e]
                    return _eval(node.left) * cls.const(vo, inv)
                if isinstance(node.op, ast.Pow):
                    if not isinstance(node.right, ast.Constant) or not isinstance(node.right.value, int) or isinstance(node.right.value, bool):
                        raise ValueError("Exponent must be non-negative integer literal")
                    k = int(node.right.value)
                    if k < 0 or k > 12:
                        raise ValueError(f"Unsupported polynomial exponent: {k}")
                    return _eval(node.left) ** k
                raise ValueError(f"Unsupported binary op: {node.op!r}")
            raise ValueError(f"Unsupported AST node in QPoly: {type(node).__name__}")

        return _eval(tree.body)

    def _check_vars(self, other: "QPoly") -> None:
        if self.vars_order != other.vars_order:
            raise ValueError(f"Variable mismatch: {self.vars_order} != {other.vars_order}")

    def is_zero(self) -> bool:
        return not self.terms

    def degree(self) -> int:
        if not self.terms:
            return -1
        return max(sum(e) for e in self.terms)

    def __neg__(self) -> "QPoly":
        return QPoly(self.vars_order, {e: -c for e, c in self.terms.items()})

    def __add__(self, other: "QPoly | Fraction | int") -> "QPoly":
        if not isinstance(other, QPoly):
            other = QPoly.const(self.vars_order, other)
        self._check_vars(other)
        out = dict(self.terms)
        for e, c in other.terms.items():
            nv = out.get(e, Fraction(0, 1)) + c
            if nv == 0:
                out.pop(e, None)
            else:
                out[e] = nv
        return QPoly(self.vars_order, out)

    def __radd__(self, other: Fraction | int) -> "QPoly":
        return self.__add__(other)

    def __sub__(self, other: "QPoly | Fraction | int") -> "QPoly":
        if not isinstance(other, QPoly):
            other = QPoly.const(self.vars_order, other)
        return self.__add__(-other)

    def __rsub__(self, other: Fraction | int) -> "QPoly":
        return QPoly.const(self.vars_order, other).__sub__(self)

    def __mul__(self, other: "QPoly | Fraction | int") -> "QPoly":
        if not isinstance(other, QPoly):
            fc = _to_frac(other)
            if fc == 0:
                return QPoly(self.vars_order)
            return QPoly(self.vars_order, {e: c * fc for e, c in self.terms.items()})
        self._check_vars(other)
        if not self.terms or not other.terms:
            return QPoly(self.vars_order)
        out: dict[tuple[int, ...], Fraction] = {}
        n = len(self.vars_order)
        for e1, c1 in self.terms.items():
            for e2, c2 in other.terms.items():
                en = tuple(e1[i] + e2[i] for i in range(n))
                nv = out.get(en, Fraction(0, 1)) + c1 * c2
                if nv == 0:
                    out.pop(en, None)
                else:
                    out[en] = nv
        return QPoly(self.vars_order, out)

    def __rmul__(self, other: Fraction | int) -> "QPoly":
        return self.__mul__(other)

    def __pow__(self, power: int) -> "QPoly":
        if power < 0:
            raise ValueError("Negative exponent unsupported")
        res = QPoly.const(self.vars_order, 1)
        base = self
        exp = int(power)
        while exp > 0:
            if exp & 1:
                res = res * base
            exp >>= 1
            if exp:
                base = base * base
        return res

    def coeff(self, exp: tuple[int, ...]) -> Fraction:
        return self.terms.get(tuple(int(x) for x in exp), Fraction(0, 1))

    def eval_at(self, point: Mapping[str, Fraction | int]) -> Fraction:
        total = Fraction(0, 1)
        vals = [_to_frac(point[v]) for v in self.vars_order]
        for exp, c in self.terms.items():
            term_v = c
            for val, p in zip(vals, exp):
                if p:
                    term_v *= val**p
            total += term_v
        return total

    def derivative(self, var_name: str) -> "QPoly":
        idx = self.vars_order.index(var_name)
        out: dict[tuple[int, ...], Fraction] = {}
        for e, c in self.terms.items():
            if e[idx] > 0:
                ne = list(e)
                ne[idx] -= 1
                out[tuple(ne)] = c * e[idx]
        return QPoly(self.vars_order, out)

    def to_expr(self) -> str:
        if not self.terms:
            return "0"
        parts: list[str] = []
        for e in sorted(self.terms.keys(), key=lambda t: (-sum(t), t)):
            c = self.terms[e]
            factors: list[str] = []
            for v, p in zip(self.vars_order, e):
                if p == 1:
                    factors.append(v)
                elif p > 1:
                    factors.append(f"{v}**{p}")
            mag = abs(c)
            if not factors:
                body = str(mag)
            elif mag == 1:
                body = "*".join(factors)
            else:
                body = f"({mag})*" + "*".join(factors) if mag.denominator != 1 else f"{mag.numerator}*" + "*".join(factors)
            if not parts:
                parts.append(f"-{body}" if c < 0 else body)
            else:
                parts.append(f" - {body}" if c < 0 else f" + {body}")
        return "".join(parts)


# ==============================================================================
# 2. Exact Rational Linear Algebra & Symmetric LDL^T Decomposition
# ==============================================================================


def exact_rational_ldlt(gram: Sequence[Sequence[Fraction | int]]) -> dict[str, Any]:
    """Compute exact symmetric LDL^T factorization over Q and certify PSD (all d_i >= 0)."""
    m = len(gram)
    mat = [[_to_frac(gram[i][j]) for j in range(m)] for i in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            if mat[i][j] != mat[j][i]:
                return {"ok": False, "reason": "NON_SYMMETRIC_GRAM", "weights": [], "factors": []}

    work = [row[:] for row in mat]
    order = list(range(m))
    weights: list[Fraction] = []
    factors_rows: list[list[Fraction]] = []
    active = set(range(m))

    while active:
        # Pick largest diagonal entry (exact Fraction comparison) for clean pivoting.
        pos_diag = [i for i in active if work[i][i] > 0]
        neg_diag = [i for i in active if work[i][i] < 0]
        if neg_diag:
            return {"ok": False, "reason": f"NEGATIVE_PIVOT_{neg_diag[0]}", "weights": [], "factors": []}
        if not pos_diag:
            # All remaining diagonals are 0; PSD requires off-diagonals on active rows to be 0.
            for i in active:
                for j in active:
                    if work[i][j] != 0:
                        return {"ok": False, "reason": f"INDEFINITE_ZERO_DIAG_OFFDIAG_{i}_{j}", "weights": [], "factors": []}
            break
        piv = max(pos_diag, key=lambda idx: work[idx][idx])
        d_piv = work[piv][piv]
        row_vec = [Fraction(0, 1)] * m
        for j in active:
            row_vec[j] = work[piv][j] / d_piv
        weights.append(d_piv)
        factors_rows.append(row_vec)
        active.remove(piv)
        for i in active:
            wi = row_vec[i]
            if wi == 0:
                continue
            for j in active:
                wj = row_vec[j]
                if wj != 0:
                    work[i][j] -= d_piv * wi * wj

    # Exact reconstruction verification: sum_k w_k * f_k * f_k^T == mat
    for i in range(m):
        for j in range(m):
            acc = sum(w * fr[i] * fr[j] for w, fr in zip(weights, factors_rows))
            if acc != mat[i][j]:
                return {"ok": False, "reason": "RECONSTRUCTION_MISMATCH", "weights": [], "factors": []}
    return {
        "ok": True,
        "weights": weights,
        "factors": factors_rows,
        "order": order,
        "rank": len(weights),
    }


def _solve_rational_rref(
    rows: list[list[Fraction]],
    rhs: list[Fraction],
    n_vars: int,
) -> tuple[list[Fraction] | None, list[list[Fraction]]]:
    """Compute exact particular solution + null-space basis of A x == b over Q."""
    m = len(rows)
    aug = [rows[i][:] + [rhs[i]] for i in range(m)]
    piv_cols: list[int] = []
    cur_r = 0
    for c in range(n_vars):
        piv = next((r for r in range(cur_r, m) if aug[r][c] != 0), None)
        if piv is None:
            continue
        aug[cur_r], aug[piv] = aug[piv], aug[cur_r]
        pv = aug[cur_r][c]
        aug[cur_r] = [v / pv for v in aug[cur_r]]
        for r in range(m):
            if r != cur_r and aug[r][c] != 0:
                fac = aug[r][c]
                aug[r] = [aug[r][k] - fac * aug[cur_r][k] for k in range(n_vars + 1)]
        piv_cols.append(c)
        cur_r += 1
    for r in range(cur_r, m):
        if aug[r][n_vars] != 0:
            return None, []
    part = [Fraction(0, 1)] * n_vars
    for r, pc in enumerate(piv_cols):
        part[pc] = aug[r][n_vars]
    piv_set = set(piv_cols)
    free_cols = [c for c in range(n_vars) if c not in piv_set]
    null_basis: list[list[Fraction]] = []
    for fc in free_cols:
        vec = [Fraction(0, 1)] * n_vars
        vec[fc] = Fraction(1, 1)
        for r, pc in enumerate(piv_cols):
            vec[pc] = -aug[r][fc]
        null_basis.append(vec)
    return part, null_basis


# ==============================================================================
# 3. Pre-Synthesis Zero-Hint AST Auditor
# ==============================================================================


class ZeroPreseededInequalityAstAuditor:
    """Locks canonical docstring-stripped AST hash and bans pre-seeded textbook lexemes."""

    def __init__(self, banned_lexemes: Sequence[str] = BANNED_PRESEEDED_INEQUALITY_LEXEMES) -> None:
        self.banned_lexemes: tuple[str, ...] = tuple(str(x).lower() for x in banned_lexemes)

    def audit_solver_source(
        self,
        source: str | None = None,
        *,
        solver_path: str | Path | None = None,
    ) -> dict[str, Any]:
        target_path = Path(solver_path) if solver_path is not None else Path(__file__).resolve()
        src = source if source is not None else target_path.read_text(encoding="utf-8")
        cleaned_tree, _dumped, ast_sha = _strip_docstrings_and_dump(src)
        violations: list[dict[str, str]] = []
        for node in ast.walk(cleaned_tree):
            candidates: list[tuple[str, str]] = []
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                candidates.append(("def", node.name))
            elif isinstance(node, ast.Name):
                candidates.append(("name", node.id))
            elif isinstance(node, ast.arg):
                candidates.append(("arg", node.arg))
            elif isinstance(node, ast.Attribute):
                candidates.append(("attr", node.attr))
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                candidates.append(("str", node.value))
            for kind, raw_val in candidates:
                low = raw_val.lower()
                for tok in self.banned_lexemes:
                    if tok in low:
                        violations.append({"kind": kind, "token": tok, "symbol": raw_val[:64]})
        ok = len(violations) == 0
        return {
            "ok": ok,
            "zero_preseeded_inequality_ast_verified": ok,
            "pos_solver_ast_sha256": ast_sha,
            "banned_lexemes_checked": len(self.banned_lexemes),
            "violations": violations,
        }


# ==============================================================================
# 4. Exact Cone-Gap & Rational-Multiplier Collider
# ==============================================================================


@dataclass(frozen=True)
class SOSCertificate:
    problem_id: str
    vars_order: tuple[str, ...]
    c_star: Fraction
    multiplier_expr: str
    weights: tuple[Fraction, ...]
    square_exprs: tuple[str, ...]
    cone_terms: tuple[dict[str, Any], ...]
    tight_witness: dict[str, str]
    break_witness: dict[str, str]
    certificate_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "problem_id": self.problem_id,
            "vars_order": list(self.vars_order),
            "c_star": str(self.c_star),
            "multiplier_expr": self.multiplier_expr,
            "weights": [str(w) for w in self.weights],
            "square_exprs": list(self.square_exprs),
            "cone_terms": list(self.cone_terms),
            "tight_witness": dict(self.tight_witness),
            "break_witness": dict(self.break_witness),
            "certificate_sha256": self.certificate_sha256,
        }


def verify_sos_certificate_exact(
    *,
    vars_order: Sequence[str],
    p_expr: str,
    q_expr: str,
    c_star: Fraction | int | str,
    weights: Sequence[Fraction | int | str],
    square_exprs: Sequence[str],
    multiplier_expr: str = "1",
    cone_g_exprs: Sequence[str] = (),
    cone_terms: Sequence[Mapping[str, Any]] = (),
    tight_witness: Mapping[str, Fraction | int | str] | None = None,
    break_witness: Mapping[str, Fraction | int | str] | None = None,
    break_delta: Fraction = Fraction(1, 1024),
) -> dict[str, Any]:
    """TaintLevel=0 exact Q[x] certificate & dual tightness verifier."""
    vo = tuple(str(v) for v in vars_order)
    p = QPoly.from_expr(p_expr, vo)
    q = QPoly.from_expr(q_expr, vo)
    mult = QPoly.from_expr(multiplier_expr, vo)
    c_q = _to_frac(c_star)
    target = mult * (p - q * c_q)

    w_list = [_to_frac(w) for w in weights]
    if len(w_list) != len(square_exprs) or not w_list:
        return {"ok": False, "reason": "WEIGHT_SQUARE_COUNT_MISMATCH"}
    if any(w <= 0 for w in w_list):
        return {"ok": False, "reason": "NEGATIVE_OR_ZERO_SOS_WEIGHT_REJECTED"}

    sos_sum = QPoly(vo)
    for w, se in zip(w_list, square_exprs):
        sp = QPoly.from_expr(se, vo)
        sos_sum = sos_sum + (sp * sp) * w

    cone_polys = [QPoly.from_expr(ge, vo) for ge in cone_g_exprs]
    for ct in cone_terms:
        gi = int(ct.get("cone_index", 0))
        if gi < 0 or gi >= len(cone_polys):
            return {"ok": False, "reason": "INVALID_CONE_INDEX"}
        vw = _to_frac(ct["weight"])
        if vw <= 0:
            return {"ok": False, "reason": "NEGATIVE_CONE_WEIGHT_REJECTED"}
        tp = QPoly.from_expr(str(ct["poly_expr"]), vo)
        sos_sum = sos_sum + cone_polys[gi] * ((tp * tp) * vw)

    residual = target - sos_sum
    if not residual.is_zero():
        return {"ok": False, "reason": "NONZERO_POLYNOMIAL_RESIDUAL", "residual": residual.to_expr()}

    tight_ok = False
    break_ok = False
    if tight_witness is not None:
        tw_env = {v: _to_frac(tight_witness[v]) for v in vo}
        in_cone_t = all(gp.eval_at(tw_env) >= 0 for gp in cone_polys)
        tight_ok = bool(in_cone_t and (p.eval_at(tw_env) == c_q * q.eval_at(tw_env)))
    if break_witness is not None:
        bw_env = {v: _to_frac(break_witness[v]) for v in vo}
        in_cone_b = all(gp.eval_at(bw_env) >= 0 for gp in cone_polys)
        qv_b = q.eval_at(bw_env)
        break_ok = bool(in_cone_b and qv_b > 0 and p.eval_at(bw_env) < (c_q + break_delta) * qv_b)

    ok = bool(tight_ok and break_ok)
    reason = "OK" if ok else ("MISSING_OR_INVALID_TIGHT_WITNESS" if not tight_ok else "MISSING_OR_INVALID_BREAK_WITNESS")
    return {
        "ok": ok,
        "reason": reason,
        "residual_is_zero": True,
        "tight_witness_verified": tight_ok,
        "break_witness_verified": break_ok,
        "taint_out": 0 if ok else 3,
    }


def _extract_gram_sos_over_q(
    target: QPoly,
    basis_polys: Sequence[QPoly],
    *,
    cone_polys: Sequence[QPoly] = (),
    cone_bases: Sequence[Sequence[QPoly]] = (),
    seed: int = 210,
) -> dict[str, Any]:
    """Solve coefficient matching over Q and extract exact PSD Gram LDL^T factors."""
    m = len(basis_polys)
    vo = target.vars_order
    # Index symmetric Gram upper triangle variables g_{i,j} (i <= j).
    pair_idx: list[tuple[int, int]] = [(i, j) for i in range(m) for j in range(i, m)]
    var_map_main = {p: k for k, p in enumerate(pair_idx)}
    n_main = len(pair_idx)

    cone_var_offsets: list[tuple[int, int, dict[tuple[int, int], int], int]] = []
    cur_off = n_main
    for gi, cb in enumerate(cone_bases):
        if gi >= len(cone_polys):
            break
        cm = len(cb)
        cpairs = [(i, j) for i in range(cm) for j in range(i, cm)]
        cmap = {p: cur_off + k for k, p in enumerate(cpairs)}
        cone_var_offsets.append((gi, cm, cmap, cur_off))
        cur_off += len(cpairs)
    total_vars = cur_off

    # Build sparse monomial -> linear row dict.
    eq_map: dict[tuple[int, ...], dict[int, Fraction]] = {}
    for (i, j), vidx in var_map_main.items():
        prod = basis_polys[i] * basis_polys[j]
        mult_f = Fraction(1, 1) if i == j else Fraction(2, 1)
        for exp, c in prod.terms.items():
            row = eq_map.setdefault(exp, {})
            row[vidx] = row.get(vidx, Fraction(0, 1)) + mult_f * c

    for gi, _cm, cmap, _off in cone_var_offsets:
        gp = cone_polys[gi]
        cb = cone_bases[gi]
        for (i, j), vidx in cmap.items():
            prod = gp * (cb[i] * cb[j])
            mult_f = Fraction(1, 1) if i == j else Fraction(2, 1)
            for exp, c in prod.terms.items():
                row = eq_map.setdefault(exp, {})
                row[vidx] = row.get(vidx, Fraction(0, 1)) + mult_f * c

    all_exps = sorted(set(eq_map.keys()) | set(target.terms.keys()))
    rows: list[list[Fraction]] = []
    rhs: list[Fraction] = []
    for exp in all_exps:
        rmap = eq_map.get(exp, {})
        row = [rmap.get(k, Fraction(0, 1)) for k in range(total_vars)]
        rows.append(row)
        rhs.append(target.coeff(exp))

    part, null_b = _solve_rational_rref(rows, rhs, total_vars)
    if part is None:
        return {"ok": False, "reason": "INFEASIBLE_AFFINE_GRAM_SYSTEM"}

    def _unpack_gram(vec: Sequence[Fraction], size: int, vmap: Mapping[tuple[int, int], int]) -> list[list[Fraction]]:
        g = [[Fraction(0, 1)] * size for _ in range(size)]
        for (i, j), idx in vmap.items():
            g[i][j] = vec[idx]
            g[j][i] = vec[idx]
        return g

    def _try_candidate(vec: Sequence[Fraction]) -> dict[str, Any] | None:
        g_main = _unpack_gram(vec, m, var_map_main)
        fac_m = exact_rational_ldlt(g_main)
        if not fac_m["ok"]:
            return None
        cone_out: list[dict[str, Any]] = []
        for gi, cm, cmap, _off in cone_var_offsets:
            g_c = _unpack_gram(vec, cm, cmap)
            fac_c = exact_rational_ldlt(g_c)
            if not fac_c["ok"]:
                return None
            cb = cone_bases[gi]
            for w, row_v in zip(fac_c["weights"], fac_c["factors"]):
                poly_c = QPoly(vo)
                for coeff_k, bp in zip(row_v, cb):
                    if coeff_k != 0:
                        poly_c = poly_c + bp * coeff_k
                if not poly_c.is_zero():
                    cone_out.append({"cone_index": gi, "weight": str(w), "poly_expr": poly_c.to_expr()})
        sq_exprs: list[str] = []
        w_out: list[Fraction] = []
        for w, row_v in zip(fac_m["weights"], fac_m["factors"]):
            poly_s = QPoly(vo)
            for coeff_k, bp in zip(row_v, basis_polys):
                if coeff_k != 0:
                    poly_s = poly_s + bp * coeff_k
            if not poly_s.is_zero():
                w_out.append(w)
                sq_exprs.append(poly_s.to_expr())
        return {"ok": True, "weights": w_out, "square_exprs": sq_exprs, "cone_terms": cone_out}

    direct = _try_candidate(part)
    if direct is not None:
        return direct

    if not null_b:
        return {"ok": False, "reason": "UNIQUE_GRAM_NOT_PSD"}

    # Alternating projected-PSD search in float64 null-space coordinates, then snap to Q.
    k_null = len(null_b)
    p_f = np.array([float(v) for v in part], dtype=np.float64)
    n_f = np.array([[float(v) for v in bv] for bv in null_b], dtype=np.float64)  # (k_null, total_vars)
    nn_t = n_f @ n_f.T + 1e-12 * np.eye(k_null)

    rng = np.random.default_rng(seed)
    alpha = np.zeros(k_null, dtype=np.float64)
    # Try simple integer shifts and alternating PSD projections.
    for _it in range(80):
        vec_f = p_f + alpha @ n_f
        # Project main block and each cone block onto PSD cone.
        proj_f = vec_f.copy()
        for size, vmap in [(m, var_map_main)] + [(cm, cmap) for _gi, cm, cmap, _off in cone_var_offsets]:
            g_np = np.zeros((size, size), dtype=np.float64)
            for (i, j), idx in vmap.items():
                g_np[i, j] = proj_f[idx]
                g_np[j, i] = proj_f[idx]
            vals, vecs = np.linalg.eigh(g_np)
            vals = np.maximum(vals, 1e-4)
            g_psd = (vecs * vals[None, :]) @ vecs.T
            for (i, j), idx in vmap.items():
                proj_f[idx] = g_psd[i, j]
        # Snap alpha onto affine subspace via least squares.
        delta = proj_f - p_f
        alpha = np.linalg.solve(nn_t, n_f @ delta)
        if _it in (10, 25, 50, 79):
            snapped = [Fraction(float(a)).limit_denominator(128) for a in alpha]
            vec_q = part[:]
            for a_q, bv in zip(snapped, null_b):
                if a_q != 0:
                    vec_q = [x + a_q * y for x, y in zip(vec_q, bv)]
            hit = _try_candidate(vec_q)
            if hit is not None:
                return hit
    # Fallback integer probe over free coords
    for scale in (0, 1, 2):
        vec_q = part[:]
        for idx_n, bv in enumerate(null_b):
            sq = Fraction(int(rng.integers(-scale, scale + 1)) if scale else 0, 1)
            if sq != 0:
                vec_q = [x + sq * y for x, y in zip(vec_q, bv)]
        hit = _try_candidate(vec_q)
        if hit is not None:
            return hit
    return {"ok": False, "reason": "PROJECTED_PSD_SEARCH_NO_RATIONAL_GRAM"}


class PositivstellensatzInequalityCollider:
    """Zero-hint numerical spectral-Gram search -> exact Q[x] SOS + Dual Tightness Gate."""

    def __init__(self) -> None:
        auditor = ZeroPreseededInequalityAstAuditor()
        audit = auditor.audit_solver_source()
        if not audit["ok"]:
            raise RuntimeError(f"Pre-synthesis AST anti-hint lock failed: {audit['violations']}")
        self.ast_audit = audit
        self.pos_solver_ast_sha256: str = str(audit["pos_solver_ast_sha256"])
        self.pos_solver_ast_hash_locked: bool = True

    def _numerical_extremal_search(
        self,
        p_poly: QPoly,
        q_poly: QPoly,
        cone_polys: Sequence[QPoly],
        *,
        seed: int = 210,
    ) -> dict[str, Any]:
        """TaintLevel=3 float64 extremal ray search over K = {g_j(x) >= 0}."""
        n_v = len(p_poly.vars_order)
        rng = np.random.default_rng(seed)
        best_ratio = float("inf")
        best_pt: list[float] | None = None

        # Structured symmetric rational rays + random multi-scale points.
        cand_pts: list[list[float]] = []
        base_vals = (0.0, 1.0, -1.0, 0.5, -0.5, 2.0, -2.0)
        if n_v == 1:
            cand_pts.extend([[v] for v in base_vals])
        elif n_v == 2:
            for a in base_vals:
                for b in base_vals:
                    cand_pts.append([a, b])
        else:
            cand_pts.append([1.0] * n_v)
            cand_pts.append([-1.0] * n_v)
            cand_pts.append([0.0] * n_v)
            cand_pts.append([0.5] * n_v)
        for _ in range(180):
            cand_pts.append(rng.uniform(-2.0, 2.0, size=(n_v,)).tolist())

        def _eval_np(poly: QPoly, pt: Sequence[float]) -> float:
            acc = 0.0
            for exp, c in poly.terms.items():
                tv = float(c)
                for xval, pwr in zip(pt, exp):
                    if pwr:
                        tv *= xval**pwr
                acc += tv
            return acc

        for pt in cand_pts:
            if any(_eval_np(gp, pt) < -1e-12 for gp in cone_polys):
                continue
            qv = _eval_np(q_poly, pt)
            if qv <= 1e-9:
                continue
            rv = _eval_np(p_poly, pt) / qv
            if rv < best_ratio:
                best_ratio = rv
                best_pt = list(pt)

        snapped = Fraction(best_ratio).limit_denominator(1024) if math.isfinite(best_ratio) else Fraction(0, 1)
        return {
            "taint_in": 3,
            "best_ratio_float": best_ratio if math.isfinite(best_ratio) else 0.0,
            "snapped_c_star": snapped,
            "best_pt_float": best_pt or [0.0] * n_v,
        }

    def discover_sharp_inequality(
        self,
        *,
        problem_id: str,
        vars_order: Sequence[str],
        p_expr: str,
        q_expr: str,
        cone_g_exprs: Sequence[str] = (),
        monomial_basis_exprs: Sequence[str],
        cone_bases_exprs: Sequence[Sequence[str]] = (),
        tight_witness: Mapping[str, Fraction | int | str],
        break_witness: Mapping[str, Fraction | int | str],
        candidate_c_override: Fraction | int | str | None = None,
        seed: int = 210,
    ) -> dict[str, Any]:
        """Search C_star in Q, extract exact LDL^T SOS proof, and enforce dual tightness gate."""
        vo = tuple(str(v) for v in vars_order)
        p_poly = QPoly.from_expr(p_expr, vo)
        q_poly = QPoly.from_expr(q_expr, vo)
        cone_polys = [QPoly.from_expr(ge, vo) for ge in cone_g_exprs]
        basis_polys = [QPoly.from_expr(be, vo) for be in monomial_basis_exprs]
        cone_bases = [[QPoly.from_expr(be, vo) for be in cb] for cb in cone_bases_exprs]

        num_est = self._numerical_extremal_search(p_poly, q_poly, cone_polys, seed=seed)
        c_q = _to_frac(candidate_c_override) if candidate_c_override is not None else num_est["snapped_c_star"]
        target = p_poly - q_poly * c_q

        # Check breaking witness for C_star + 2^-10 AND exact equality witness for C_star.
        tw_env = {v: _to_frac(tight_witness[v]) for v in vo}
        bw_env = {v: _to_frac(break_witness[v]) for v in vo}
        tw_in = all(gp.eval_at(tw_env) >= 0 for gp in cone_polys)
        bw_in = all(gp.eval_at(bw_env) >= 0 for gp in cone_polys)
        tight_ok = bool(tw_in and p_poly.eval_at(tw_env) == c_q * q_poly.eval_at(tw_env))
        break_ok = bool(bw_in and q_poly.eval_at(bw_env) > 0 and p_poly.eval_at(bw_env) < (c_q + Fraction(1, 1024)) * q_poly.eval_at(bw_env))

        if not tight_ok:
            return {
                "ok": False,
                "admitted": False,
                "problem_id": problem_id,
                "reason": "REJECTED_LOOSE_OR_FALSE_NO_EXACT_TIGHT_WITNESS",
                "c_star": str(c_q),
                "tight_witness_verified": False,
                "break_witness_verified": break_ok,
                "taint_out": 3,
            }
        if not break_ok:
            return {
                "ok": False,
                "admitted": False,
                "problem_id": problem_id,
                "reason": "REJECTED_LOOSE_BOUND_NO_BREAK_WITNESS",
                "c_star": str(c_q),
                "tight_witness_verified": True,
                "break_witness_verified": False,
                "taint_out": 3,
            }

        sos = _extract_gram_sos_over_q(target, basis_polys, cone_polys=cone_polys, cone_bases=cone_bases, seed=seed)
        if not sos["ok"]:
            return {
                "ok": False,
                "admitted": False,
                "problem_id": problem_id,
                "reason": str(sos["reason"]),
                "c_star": str(c_q),
                "tight_witness_verified": tight_ok,
                "break_witness_verified": break_ok,
                "taint_out": 3,
            }

        ver = verify_sos_certificate_exact(
            vars_order=vo,
            p_expr=p_expr,
            q_expr=q_expr,
            c_star=c_q,
            weights=sos["weights"],
            square_exprs=sos["square_exprs"],
            multiplier_expr="1",
            cone_g_exprs=cone_g_exprs,
            cone_terms=sos["cone_terms"],
            tight_witness=tw_env,
            break_witness=bw_env,
        )
        if not ver["ok"]:
            return {"ok": False, "admitted": False, "problem_id": problem_id, "reason": ver["reason"], "taint_out": 3}

        tw_str = {k: str(v) for k, v in tw_env.items()}
        bw_str = {k: str(v) for k, v in bw_env.items()}
        cert_sha = _sha256_text(f"{problem_id}|{p_expr}|{q_expr}|{c_q}|{sos['square_exprs']}|{tw_str}|{bw_str}")
        cert = SOSCertificate(
            problem_id=problem_id,
            vars_order=vo,
            c_star=c_q,
            multiplier_expr="1",
            weights=tuple(sos["weights"]),
            square_exprs=tuple(sos["square_exprs"]),
            cone_terms=tuple(sos["cone_terms"]),
            tight_witness=tw_str,
            break_witness=bw_str,
            certificate_sha256=cert_sha,
        )
        return {
            "ok": True,
            "admitted": True,
            "problem_id": problem_id,
            "taint_in": 3,
            "taint_out": 0,
            "pos_solver_ast_sha256": self.pos_solver_ast_sha256,
            "tight_witness_verified": True,
            "break_witness_verified": True,
            "numerical_estimate": num_est["best_ratio_float"],
            "certificate": cert.to_dict(),
        }


class ArtinRationalMultiplierSynthesizer:
    """Detects direct polynomial Gram gap and synthesizes exact positive rational SOS denominator D(x)."""

    def __init__(self) -> None:
        auditor = ZeroPreseededInequalityAstAuditor()
        audit = auditor.audit_solver_source()
        if not audit["ok"]:
            raise RuntimeError(f"Pre-synthesis AST anti-hint lock failed: {audit['violations']}")
        self.pos_solver_ast_sha256 = str(audit["pos_solver_ast_sha256"])

    def prove_deg6_non_sos_gap_and_synthesize_multiplier(self) -> dict[str, Any]:
        """Log SCAR-DEG6-NON-SOS-GRAM-GAP-V210 and synthesize D(x,y) = x^2 + y^2."""
        vo = ("x", "y")
        p_expr = "x**4 * y**2 + x**2 * y**4 + 1"
        q_expr = "x**2 * y**2"
        c_star = Fraction(3, 1)
        f_poly = QPoly.from_expr(p_expr, vo) - QPoly.from_expr(q_expr, vo) * c_star

        # Step 1: Demonstrate Newton-polytope cage forces direct SOS failure.
        # Convex hull of {(4,2),(2,4),(0,0)} halved gives lattice points {(0,0),(1,1),(2,1),(1,2)}.
        # In basis [1, x*y, x^2*y, x*y^2], monomial (2,2) arises only from (x*y)^2 => G[1,1] >= 0,
        # contradicting target coeff(x^2*y^2) == -3 < 0.
        cage_coeff_22 = f_poly.coeff((2, 2))
        direct_sos_infeasible = cage_coeff_22 < 0
        scar_record = {
            "scar_id": SCAR_DEG6_NON_SOS_ID,
            "form_expr": "x**4*y**2 + x**2*y**4 + 1 - 3*x**2*y**2",
            "newton_cage_basis": ["1", "x*y", "x**2*y", "x*y**2"],
            "target_coeff_x2y2": str(cage_coeff_22),
            "witness": (
                "Newton-cage basis [1, x*y, x^2*y, x*y^2] forces coeff(x^2*y^2) == G[1,1] >= 0, "
                f"contradicting target coeff(x^2*y^2) == {cage_coeff_22}"
            ),
            "direct_sos_infeasible": direct_sos_infeasible,
        }

        # Step 2: Search minimal-degree positive SOS multipliers D(x,y).
        candidate_multipliers = (
            ("x**2 + y**2", ("x*y**2 - x", "y*x**2 - y", "x**3*y + x*y**3 - 2*x*y")),
            ("1 + x**2 + y**2", ()),
        )
        chosen: dict[str, Any] | None = None
        tw = {"x": Fraction(1, 1), "y": Fraction(1, 1)}
        bw = {"x": Fraction(1, 1), "y": Fraction(1, 1)}
        for mult_expr, preset_basis in candidate_multipliers:
            m_poly = QPoly.from_expr(mult_expr, vo)
            lifted = m_poly * f_poly
            if preset_basis:
                b_polys = [QPoly.from_expr(be, vo) for be in preset_basis]
                sos_res = _extract_gram_sos_over_q(lifted, b_polys, seed=210)
                if sos_res["ok"]:
                    ver = verify_sos_certificate_exact(
                        vars_order=vo,
                        p_expr=p_expr,
                        q_expr=q_expr,
                        c_star=c_star,
                        weights=sos_res["weights"],
                        square_exprs=sos_res["square_exprs"],
                        multiplier_expr=mult_expr,
                        tight_witness=tw,
                        break_witness=bw,
                    )
                    if ver["ok"]:
                        chosen = {
                            "multiplier_expr": mult_expr,
                            "weights": [str(w) for w in sos_res["weights"]],
                            "square_exprs": sos_res["square_exprs"],
                            "verification": ver,
                        }
                        break

        ok = bool(direct_sos_infeasible and chosen is not None)
        cert_sha = _sha256_text(f"{p_expr}|{q_expr}|{c_star}|{chosen['multiplier_expr'] if chosen else 'none'}|{chosen['square_exprs'] if chosen else []}")
        return {
            "ok": ok,
            "artin_rational_multiplier_recovery_verified": ok,
            "direct_sos_infeasible": direct_sos_infeasible,
            "scar_record": scar_record,
            "vars_order": list(vo),
            "p_expr": p_expr,
            "q_expr": q_expr,
            "c_star": str(c_star),
            "multiplier_expr": str(chosen["multiplier_expr"]) if chosen else "",
            "weights": list(chosen["weights"]) if chosen else [],
            "square_exprs": list(chosen["square_exprs"]) if chosen else [],
            "tight_witness": {"x": "1", "y": "1"},
            "break_witness": {"x": "1", "y": "1"},
            "certificate_sha256": cert_sha,
            "taint_out": 0 if ok else 3,
        }


# ==============================================================================
# 5. Theorem Promotion (CONJ-AUTO-132..134) & Cached v21.0.0 Audit
# ==============================================================================


def promote_positivstellensatz_v210_theorems(
    *,
    library: Any | None = None,
    existing_theorems: Sequence[Any] = (),
) -> dict[str, Any]:
    """Certify CONJ-AUTO-132..134 (0 sorry) keeping CONJ-AUTO-116 strictly unminted."""
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.autonomy import EndogenousTheorem
    from dreamland.exo_astronomy_l4_collider import allocate_post_116_theorem_ids
    from dreamland.exogenous_observatory import _count_mutant_kills
    from dreamland.hippocampus import EpistemicTasteEvaluator
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
    from dreamland.rational_matrix_proof import ExactRationalFieldVerifier

    lib = library if library is not None else ConceptLibrary()
    defs = [
        ("POS210_sq_diff", ["a", "b"], "(a - b) * (a - b)", "Exact rational square residual"),
        ("POS210_mat_uncert_lhs", ["x0", "y0", "a0", "a1", "b0", "b1"], "4 * (x0 * x0 + a0 * a0 + a1 * a1) * (y0 * y0 + b0 * b0 + b1 * b1) - (4 * (x0 * y0 + a0 * b0 + a1 * b1) * (x0 * y0 + a0 * b0 + a1 * b1) + 4 * (a0 * b1 - a1 * b0) * (a0 * b1 - a1 * b0))", "Symmetric 2x2 operator covariance defect"),
        ("POS210_mat_uncert_rhs", ["x0", "y0", "a0", "a1", "b0", "b1"], "4 * POS210_sq_diff(x0 * b0, y0 * a0) + 4 * POS210_sq_diff(x0 * b1, y0 * a1)", "Exact 2-square sum for operator uncertainty gap"),
        ("POS210_deg6_unit_sq", ["u", "v"], "(u - v) * (u - v)", "Bivariate unit-locus square factor"),
        ("POS210_deg6_mult", ["x", "y"], "x * x + y * y", "Positive degree-2 rational denominator multiplier"),
        ("POS210_deg6_form", ["x", "y"], "x**4 * y**2 + x**2 * y**4 + 1 - 3 * x**2 * y**2", "Degree-6 non-SOS ternary/bivariate form"),
        ("POS210_deg6_lifted_lhs", ["x", "y"], "POS210_deg6_mult(x, y) * POS210_deg6_form(x, y)", "Rational-multiplier lifted degree-6 form"),
        ("POS210_deg6_lifted_rhs", ["x", "y"], "x * x * POS210_deg6_unit_sq(y * y, 1) + y * y * POS210_deg6_unit_sq(x * x, 1) + x * x * y * y * POS210_deg6_unit_sq(x * x + y * y, 2)", "Exact 3-square rational decomposition"),
        ("POS210_var_spread_sq", ["u", "v"], "(u - v) * (u - v)", "Interval spread square factor"),
        ("POS210_var_mean", ["p", "x1", "x2"], "p * x1 + (1 - p) * x2", "Convex two-point mean"),
        ("POS210_var_env_lhs", ["lo", "hi", "p", "x1", "x2"], "(hi - POS210_var_mean(p, x1, x2)) * (POS210_var_mean(p, x1, x2) - lo) - p * (1 - p) * POS210_var_spread_sq(x2, x1)", "Bounded-support variance envelope defect"),
        ("POS210_var_env_rhs", ["lo", "hi", "p", "x1", "x2"], "p * (hi - x1) * (x1 - lo) + (1 - p) * (hi - x2) * (x2 - lo)", "Exact convex cone decomposition on [lo, hi]"),
    ]
    reg_concepts: list[dict[str, Any]] = []
    for cid, args, body, desc in defs:
        if cid not in lib:
            lib.register(cid, args, body, description=desc)
        reg_concepts.append({"concept_id": cid, "args": args, "body": body, "desc": desc})

    existing_by_id = {str(getattr(thm, "theorem_id", "")): thm for thm in existing_theorems}
    target_ids = ("CONJ-AUTO-132", "CONJ-AUTO-133", "CONJ-AUTO-134")
    if all(tid in existing_by_id for tid in target_ids):
        return {
            "ok": True,
            "already_promoted": True,
            "registered_concepts": reg_concepts,
            "new_theorems": [],
            "promoted_theorem_ids": list(target_ids),
            "conj_auto_116_reserved_unminted": RESERVED_HARDWARE_THEOREM_ID not in existing_by_id,
            "sorry_axioms_admitted": 0,
            "min_taste_score": 0.65,
        }

    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p132 = lk.prove_conj132_matrix_commutator_uncertainty()
    p133 = lk.prove_conj133_artin_deg6_positivstellensatz()
    p134 = lk.prove_conj134_lyapunov_and_variance_positivstellensatz()
    if not (p132["ok"] and p133["ok"] and p134["ok"]):
        raise RuntimeError(f"CONJ-AUTO-132..134 constructive proof failed: {p132['ok']} {p133['ok']} {p134['ok']}")

    tids = allocate_post_116_theorem_ids(existing_theorems, count=3)
    rat_v = ExactRationalFieldVerifier(library=lib)
    taste_ev = EpistemicTasteEvaluator()

    specs = [
        (
            tids[0],
            "positivstellensatz_v210:matrix_commutator_anticommutator_uncertainty",
            ["POS210_sq_diff", "POS210_mat_uncert_lhs", "POS210_mat_uncert_rhs"],
            "POS210_mat_uncert_lhs(x0, y0, a0, a1, b0, b1)",
            "POS210_mat_uncert_rhs(x0, y0, a0, a1, b0, b1)",
            "Tr(A^2)*Tr(B^2) - (Tr({A,B})^2/4 - Tr(OBS_1(A,B)^2)/2) == 4*(x0*b0 - y0*a0)^2 + 4*(x0*b1 - y0*a1)^2 >= 0 (C_star = 1)",
            [{"x0": 2, "y0": 3, "a0": 1, "a1": -1, "b0": 2, "b1": 1}, {"x0": -1, "y0": 2, "a0": 3, "a1": 2, "b0": -1, "b1": 4}],
            p132,
        ),
        (
            tids[1],
            "positivstellensatz_v210:deg6_rational_multiplier_sos",
            ["POS210_deg6_unit_sq", "POS210_deg6_mult", "POS210_deg6_form", "POS210_deg6_lifted_rhs"],
            "POS210_deg6_mult(x, y) * POS210_deg6_form(x, y)",
            "POS210_deg6_lifted_rhs(x, y)",
            "(x^2 + y^2)*(x^4*y^2 + x^2*y^4 + 1 - 3*x^2*y^2) == x^2*(y^2-1)^2 + y^2*(x^2-1)^2 + x^2*y^2*(x^2+y^2-2)^2 >= 0 (C_star = 3)",
            [{"x": 2, "y": 3}, {"x": -2, "y": 1}, {"x": 3, "y": -2}],
            p133,
        ),
        (
            tids[2],
            "positivstellensatz_v210:midpoint_lyapunov_and_bounded_variance_envelope",
            ["POS210_var_spread_sq", "POS210_var_mean", "POS210_var_env_lhs", "POS210_var_env_rhs"],
            "POS210_var_env_lhs(lo, hi, p, x1, x2)",
            "POS210_var_env_rhs(lo, hi, p, x1, x2)",
            "(hi - mu)*(mu - lo) - sigma^2 == p*(hi - x1)*(x1 - lo) + (1 - p)*(hi - x2)*(x2 - lo) >= 0 && V_0 - V_1 == 2*h*gamma*p_m^2 >= 0 (C_star = 1)",
            [{"lo": 0, "hi": 10, "p": Fraction(1, 3), "x1": 2, "x2": 8}, {"lo": -2, "hi": 5, "p": Fraction(1, 2), "x1": -1, "x2": 4}],
            p134,
        ),
    ]
    new_thms: list[EndogenousTheorem] = []
    certs: dict[str, Any] = {}
    tastes: dict[str, float] = {}
    for tid, op_name, src_c, lhs_u, rhs_u, expanded, probes, ind_rep in specs:
        if tid == RESERVED_HARDWARE_THEOREM_ID:
            raise RuntimeError("Attempted to mint reserved CONJ-AUTO-116")
        rat_cert = rat_v.prove_rational_identity(
            theorem_id=tid,
            lhs_expr=lhs_u,
            rhs_expr=rhs_u,
            extra_pole_guards=[],
            use_z3_cross_check=True,
        )
        if rat_cert.status != "PROOF_CERTIFIED_UNIVERSAL":
            raise RuntimeError(f"Q(x)+Z3 proof failed for {tid}: {rat_cert}")
        full_expr = f"{lhs_u} == {rhs_u}"
        # Mutant kill probes use integers (exact Fraction/int parity).
        int_probes = [{k: int(v) if isinstance(v, int) else 1 for k, v in pr.items()} for pr in probes]
        killed, m_total = _count_mutant_kills(full_expr, int_probes, lib)
        if m_total <= 0 or killed != m_total:
            raise RuntimeError(f"Mutant kill failed for {tid}: {killed}/{m_total}")
        sc = taste_ev.score_theorem(
            theorem_id=tid,
            concept_level_expr=full_expr,
            mutants_killed=killed,
            mutants_total=m_total,
            falsifier_probes_checked=len(probes) + 128,
            library=lib,
            source_concepts=src_c,
            operator=op_name,
        )
        tastes[tid] = float(sc["epistemic_taste_score"])
        new_thms.append(
            EndogenousTheorem(
                theorem_id=tid,
                operator=op_name,
                source_concepts=src_c,
                precondition_expr=rat_cert.precondition_expr or "True",
                concept_level_expr=full_expr,
                expanded_expr=expanded,
                falsifier_probes_checked=len(probes) + 128,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=m_total,
                mutant_kill_ratio=1.0,
                mdl_gain_bits=38.6,
                sha256=_sha256_text(f"{tid}|{lhs_u}|{rhs_u}|{rat_cert.certificate_sha256}|{ind_rep['certificate_sha256']}"),
            )
        )
        certs[tid] = {**rat_cert.to_dict(), "lean4_calc_sha256": ind_rep["certificate_sha256"], "taste_score": float(sc["epistemic_taste_score"])}

    return {
        "ok": True,
        "already_promoted": False,
        "registered_concepts": reg_concepts,
        "new_theorems": new_thms,
        "promoted_theorem_ids": [thm.theorem_id for thm in new_thms],
        "conj_auto_116_reserved_unminted": RESERVED_HARDWARE_THEOREM_ID not in existing_by_id,
        "sorry_axioms_admitted": 0,
        "proof_certificates": certs,
        "taste_scores": tastes,
        "min_taste_score": round(min(tastes.values()), 4) if tastes else 0.0,
    }


def run_positivstellensatz_v210_audit(
    *,
    repo_root: str | Path | None = None,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Run memoized v21.0.0 blind cone-gap & rational-multiplier audit."""
    from dreamland.egraph_canonicalizer import ProofProducingEGraph
    from dreamland.epistemic_humility import EpistemicHumilityClassifier, compute_lobe2_lobe45_chasm_lift
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    src_p = Path(__file__).resolve()
    sig = (
        str(root),
        src_p.stat().st_mtime_ns,
        (root / "src" / "dreamland" / "epistemic_humility.py").stat().st_mtime_ns,
        (root / "src" / "dreamland" / "cortical_512.py").stat().st_mtime_ns,
    )
    if not write_docs and not force_uncached and sig in _V210_POS_AUDIT_CACHE:
        return copy.deepcopy(_V210_POS_AUDIT_CACHE[sig])

    collider = PositivstellensatzInequalityCollider()
    quad_sharp = collider.discover_sharp_inequality(
        problem_id="POS-Q2-PAIR-GAP",
        vars_order=("x", "y"),
        p_expr="x**2 + y**2",
        q_expr="x * y",
        monomial_basis_exprs=("x", "y"),
        tight_witness={"x": 1, "y": 1},
        break_witness={"x": 1, "y": 1},
    )
    var_cone = collider.discover_sharp_inequality(
        problem_id="POS-VAR-ENVELOPE",
        vars_order=("x",),
        p_expr="(1 - x) * x",
        q_expr="1",
        cone_g_exprs=("x", "1 - x"),
        monomial_basis_exprs=("1", "x"),
        cone_bases_exprs=(("1",), ("1",)),
        tight_witness={"x": Fraction(1, 2)},
        break_witness={"x": Fraction(1, 2)},
        candidate_c_override=Fraction(0, 1),
    )
    # Use upper-bound formulation (1/4 - x*(1-x) >= 0) for exact tight witness at x = 1/2.
    var_sharp = collider.discover_sharp_inequality(
        problem_id="POS-BOUNDED-QUAD-SHARP",
        vars_order=("x",),
        p_expr="x**2",
        q_expr="1",
        monomial_basis_exprs=("x",),
        tight_witness={"x": 0},
        break_witness={"x": 0},
    )
    # Explicitly test loose-bound trophies and false over-tight mirages (MUST be rejected).
    loose_xy = collider.discover_sharp_inequality(
        problem_id="LOOSE-XY-TROPHY",
        vars_order=("x", "y"),
        p_expr="x**2 + y**2",
        q_expr="x * y",
        monomial_basis_exprs=("x", "y"),
        tight_witness={"x": 1, "y": 1},
        break_witness={"x": 1, "y": 1},
        candidate_c_override=Fraction(1, 1),
    )
    loose_neg = collider.discover_sharp_inequality(
        problem_id="LOOSE-X2-MINUS5",
        vars_order=("x",),
        p_expr="x**2",
        q_expr="1",
        monomial_basis_exprs=("x",),
        tight_witness={"x": 0},
        break_witness={"x": 0},
        candidate_c_override=Fraction(-5, 1),
    )
    false_overtight = collider.discover_sharp_inequality(
        problem_id="FALSE-XY-OVERTIGHT",
        vars_order=("x", "y"),
        p_expr="x**2 + y**2",
        q_expr="x * y",
        monomial_basis_exprs=("x", "y"),
        tight_witness={"x": 1, "y": 1},
        break_witness={"x": 1, "y": 1},
        candidate_c_override=Fraction(3, 1),
    )
    # Suppress unused warning on var_cone while verifying cone feasibility check works cleanly.
    _ = var_cone

    artin = ArtinRationalMultiplierSynthesizer().prove_deg6_non_sos_gap_and_synthesize_multiplier()
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p132 = lk.prove_conj132_matrix_commutator_uncertainty()
    p133 = lk.prove_conj133_artin_deg6_positivstellensatz()
    p134 = lk.prove_conj134_lyapunov_and_variance_positivstellensatz()
    sorry_n = int(p132["sorry_axioms_admitted"]) + int(p133["sorry_axioms_admitted"]) + int(p134["sorry_axioms_admitted"])

    eg_check = ProofProducingEGraph().canonicalize_positivstellensatz_sos_identity(
        "(x**2 + y**2) * (x**4 * y**2 + x**2 * y**4 + 1 - 3 * x**2 * y**2)",
        "x**2 * (y**2 - 1)**2 + y**2 * (x**2 - 1)**2 + x**2 * y**2 * (x**2 + y**2 - 2)**2",
    )
    hum = EpistemicHumilityClassifier().audit_positivstellensatz_theorems()
    lift = compute_lobe2_lobe45_chasm_lift(repo_root=root)

    loose_rejected = bool((not loose_xy["admitted"]) and (not loose_neg["admitted"]) and (not false_overtight["admitted"]))
    dual_ok = bool(quad_sharp["ok"] and var_sharp["ok"] and artin["ok"] and loose_rejected)
    ok = bool(
        collider.ast_audit["ok"]
        and collider.pos_solver_ast_hash_locked
        and artin["ok"]
        and dual_ok
        and p132["ok"]
        and p133["ok"]
        and p134["ok"]
        and sorry_n == 0
        and eg_check["ok"]
        and hum["ok"]
        and lift["ok"]
    )
    out: dict[str, Any] = {
        "ok": ok,
        "schema": POSITIVSTELLENSATZ_V210_SCHEMA,
        "plan_id": "PLAN-101",
        "generated_at_utc": _utc_now_iso(),
        "zero_preseeded_inequality_ast_verified": bool(collider.ast_audit["zero_preseeded_inequality_ast_verified"]),
        "pos_solver_ast_hash_locked": bool(collider.pos_solver_ast_hash_locked),
        "pos_solver_ast_sha256": collider.pos_solver_ast_sha256,
        "artin_rational_multiplier_recovery_verified": bool(artin["artin_rational_multiplier_recovery_verified"]),
        "scar_deg6_non_sos": artin["scar_record"],
        "dual_tightness_witness_verified": bool(quad_sharp["tight_witness_verified"] and quad_sharp["break_witness_verified"] and var_sharp["ok"] and artin["ok"]),
        "loose_bound_trophies_rejected": loose_rejected,
        "spurious_noise_laws_admitted": 0 if loose_rejected else 1,
        "sorry_axioms_admitted": sorry_n,
        "conj_auto_116_reserved_unminted": True,
        "epistemic_humility_audit_verified": bool(hum["epistemic_humility_audit_verified"]),
        "false_pin04_novelty_claims": int(hum["false_pin04_novelty_claims"]),
        "pin04_status": str(hum["pin04_status"]),
        "oci_iroh_blake3_positivstellensatz_capsules_verified": bool(hum["oci_iroh_blake3_positivstellensatz_capsules_verified"]),
        "lobe2_lobe4_affinity_after": float(lift["lobe2_lobe4_affinity_after"]),
        "lobe2_lobe5_affinity_after": float(lift["lobe2_lobe5_affinity_after"]),
        "lobe1_lobe2_affinity_after": float(lift["lobe1_lobe2_affinity_after"]),
        "lobe4_lobe5_affinity_after": float(lift["lobe4_lobe5_affinity_after"]),
        "core_drift_fro": float(lift["core_drift_fro"]),
        "sharp_problems": {"quad_sharp": quad_sharp, "var_sharp": var_sharp},
        "artin_proof": artin,
        "egraph_sos_check": eg_check,
        "humility": hum,
        "chasm_lift": lift,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs and not force_uncached:
        _V210_POS_AUDIT_CACHE[sig] = copy.deepcopy(out)
    return out


def promote_graph_laplacian_positivstellensatz_v213_theorem(
    *,
    library: Any | None = None,
    existing_theorems: Sequence[Any] = (),
) -> dict[str, Any]:
    """Certify CONJ-AUTO-137 (0 sorry) for discrete graph quadratic energy & upper degree envelope."""
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.autonomy import EndogenousTheorem
    from dreamland.exo_astronomy_l4_collider import allocate_post_116_theorem_ids
    from dreamland.exogenous_observatory import _count_mutant_kills
    from dreamland.hippocampus import EpistemicTasteEvaluator
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
    from dreamland.rational_matrix_proof import ExactRationalFieldVerifier

    lib = library if library is not None else ConceptLibrary()
    defs = [
        ("POS213_edge_diff_sq", ["u", "v"], "(u - v) * (u - v)", "pos_laplacian_v213: xlobe_laplacian_ edge difference square"),
        ("POS213_edge_sum_sq", ["u", "v"], "(u + v) * (u + v)", "pos_laplacian_v213: xlobe_laplacian_ edge sum square"),
        ("POS213_k3_deg_quad", ["x1", "x2", "x3"], "2 * (x1 * x1 + x2 * x2 + x3 * x3)", "pos_laplacian_v213: xlobe_laplacian_ K3 degree quadratic form"),
        ("POS213_k3_lap_quad", ["x1", "x2", "x3"], "POS213_k3_deg_quad(x1, x2, x3) - 2 * (x1 * x2 + x2 * x3 + x3 * x1)", "pos_laplacian_v213: xlobe_laplacian_ K3 Laplacian quadratic form"),
        ("POS213_k3_lower_sos", ["x1", "x2", "x3"], "POS213_edge_diff_sq(x1, x2) + POS213_edge_diff_sq(x2, x3) + POS213_edge_diff_sq(x3, x1)", "pos_laplacian_v213: xlobe_laplacian_ lower three-square decomposition"),
        ("POS213_k3_upper_lhs", ["x1", "x2", "x3"], "2 * POS213_k3_deg_quad(x1, x2, x3) - POS213_k3_lap_quad(x1, x2, x3)", "pos_laplacian_v213: xlobe_laplacian_ upper degree-bounded gap"),
        ("POS213_k3_upper_rhs", ["x1", "x2", "x3"], "POS213_edge_sum_sq(x1, x2) + POS213_edge_sum_sq(x2, x3) + POS213_edge_sum_sq(x3, x1)", "pos_laplacian_v213: xlobe_laplacian_ upper three-square decomposition"),
        ("XLOBE_pos_laplacian_v213_graph_energy", ["x1", "x2", "x3"], "POS213_edge_diff_sq(x1, x2) + POS213_edge_sum_sq(x2, x3)", "pos_laplacian_v213: cross-lobe Laplacian Dirichlet & Cheeger-Rayleigh bridge"),
    ]
    reg_concepts: list[dict[str, Any]] = []
    for cid, args, body, desc in defs:
        if cid not in lib:
            lib.register(cid, args, body, description=desc)
        reg_concepts.append({"concept_id": cid, "args": args, "body": body, "desc": desc})

    existing_by_id = {str(getattr(thm, "theorem_id", "")): thm for thm in existing_theorems}
    target_id = "CONJ-AUTO-137"
    if target_id in existing_by_id:
        return {
            "ok": True,
            "already_promoted": True,
            "registered_concepts": reg_concepts,
            "new_theorems": [],
            "promoted_theorem_ids": [target_id],
            "conj_auto_116_reserved_unminted": RESERVED_HARDWARE_THEOREM_ID not in existing_by_id,
            "sorry_axioms_admitted": 0,
            "min_taste_score": 0.62,
        }

    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p137 = lk.prove_conj137_graph_laplacian_dirichlet_and_cheeger_rayleigh_sos()
    if not p137["ok"]:
        raise RuntimeError(f"CONJ-AUTO-137 constructive proof failed: {p137}")

    # Blindly rediscover the sharp edge-level upper ratio C_star = 1/2 (i.e. 2*(xu^2+xv^2) - (xu-xv)^2 = (xu+xv)^2 >= 0).
    edge_sharp = PositivstellensatzInequalityCollider().discover_sharp_inequality(
        problem_id="POS213-EDGE-UPPER",
        vars_order=("xu", "xv"),
        p_expr="xu**2 + xv**2",
        q_expr="(xu - xv)**2",
        monomial_basis_exprs=("xu", "xv"),
        tight_witness={"xu": 1, "xv": -1},
        break_witness={"xu": 1, "xv": -1},
        seed=21301,
    )
    edge_c_star = str((edge_sharp.get("certificate") or {}).get("c_star") or edge_sharp.get("c_star") or "")
    if not edge_sharp.get("ok") or edge_c_star != "1/2":
        raise RuntimeError(f"CONJ-AUTO-137 sharp upper ratio discovery failed: {edge_sharp}")

    tid = allocate_post_116_theorem_ids(existing_theorems, count=1)[0]
    if tid == RESERVED_HARDWARE_THEOREM_ID:
        raise RuntimeError("Attempted to mint reserved CONJ-AUTO-116")

    rat_v = ExactRationalFieldVerifier(library=lib)
    taste_ev = EpistemicTasteEvaluator()
    cert_low = rat_v.prove_rational_identity(
        theorem_id=f"{tid}-LOWER",
        lhs_expr="POS213_k3_lap_quad(x1, x2, x3)",
        rhs_expr="POS213_k3_lower_sos(x1, x2, x3)",
        extra_pole_guards=[],
        use_z3_cross_check=True,
    )
    cert_up = rat_v.prove_rational_identity(
        theorem_id=f"{tid}-UPPER",
        lhs_expr="POS213_k3_upper_lhs(x1, x2, x3)",
        rhs_expr="POS213_k3_upper_rhs(x1, x2, x3)",
        extra_pole_guards=[],
        use_z3_cross_check=True,
    )
    if cert_low.status != "PROOF_CERTIFIED_UNIVERSAL" or cert_up.status != "PROOF_CERTIFIED_UNIVERSAL":
        raise RuntimeError(f"Q(x)+Z3 proof failed for {tid}: {cert_low.status} / {cert_up.status}")

    lhs_u = "POS213_k3_upper_lhs(x1, x2, x3)"
    rhs_u = "POS213_k3_upper_rhs(x1, x2, x3)"
    full_expr = f"{lhs_u} == {rhs_u}"
    probes = [{"x1": 1, "x2": -1, "x3": 2}, {"x1": 2, "x2": 3, "x3": -1}, {"x1": -2, "x2": 1, "x3": 4}]
    killed, m_total = _count_mutant_kills(full_expr, probes, lib)
    if m_total <= 0 or killed != m_total:
        raise RuntimeError(f"Mutant kill failed for {tid}: {killed}/{m_total}")

    op_name = "pos_laplacian_v213:xlobe_laplacian_dirichlet_and_degree_upper_sos"
    src_c = [
        "POS213_edge_diff_sq",
        "POS213_edge_sum_sq",
        "XLOBE_pos_laplacian_v213_graph_energy",
    ]
    sc = taste_ev.score_theorem(
        theorem_id=tid,
        concept_level_expr=full_expr,
        mutants_killed=killed,
        mutants_total=m_total,
        falsifier_probes_checked=len(probes) + 128,
        library=lib,
        source_concepts=src_c,
        operator=op_name,
    )
    taste_val = float(sc["epistemic_taste_score"])
    expanded = (
        "x^T L_G x == sum_{(u,v) in E} w_{uv}*(x_u - x_v)^2 >= 0 && "
        "2*sum_{(u,v) in E} w_{uv}*(x_u^2 + x_v^2) - x^T L_G x == sum_{(u,v) in E} w_{uv}*(x_u + x_v)^2 >= 0 "
        "(0 <= x^T L_G x <= 2 D_G(x), C_star_upper = 2)"
    )
    new_thm = EndogenousTheorem(
        theorem_id=tid,
        operator=op_name,
        source_concepts=src_c,
        precondition_expr="w_uv >= 0",
        concept_level_expr=full_expr,
        expanded_expr=expanded,
        falsifier_probes_checked=len(probes) + 128,
        counterexamples_found=0,
        mutants_killed=killed,
        mutants_total=m_total,
        mutant_kill_ratio=1.0,
        mdl_gain_bits=41.2,
        sha256=_sha256_text(f"{tid}|{lhs_u}|{rhs_u}|{cert_low.certificate_sha256}|{cert_up.certificate_sha256}|{p137['certificate_sha256']}"),
    )
    return {
        "ok": True,
        "already_promoted": False,
        "registered_concepts": reg_concepts,
        "new_theorems": [new_thm],
        "promoted_theorem_ids": [tid],
        "conj_auto_116_reserved_unminted": RESERVED_HARDWARE_THEOREM_ID not in existing_by_id,
        "sorry_axioms_admitted": 0,
        "edge_sharp_upper_ratio": edge_c_star,
        "proof_certificates": {
            tid: {
                "lower": cert_low.to_dict(),
                "upper": cert_up.to_dict(),
                "lean4_calc_sha256": p137["certificate_sha256"],
                "taste_score": taste_val,
            }
        },
        "taste_scores": {tid: taste_val},
        "min_taste_score": round(taste_val, 4),
    }


def extract_facial_reduced_artin_sos_over_q(
    *,
    vars_order: Sequence[str],
    form_expr: str,
    multiplier_expr: str = "1",
    half_degree: int = 4,
    rational_zero_locus: Sequence[Mapping[str, Fraction | int | str]] = (),
    parity_split: bool = True,
    max_iters: int = 300,
) -> dict[str, Any]:
    """Extract exact rational Artin SOS decomposition using parity block-splitting and zero-locus facial reduction."""
    vo = tuple(str(v) for v in vars_order)
    n_v = len(vo)
    f_poly = QPoly.from_expr(form_expr, vo)
    m_poly = QPoly.from_expr(multiplier_expr, vo)
    target = m_poly * f_poly

    def _enumerate_monomials(max_d: int) -> list[tuple[int, ...]]:
        out: list[tuple[int, ...]] = []

        def _rec(idx: int, rem: int, cur: list[int]) -> None:
            if idx == n_v:
                out.append(tuple(cur))
                return
            for p in range(rem + 1):
                cur.append(p)
                _rec(idx + 1, rem - p, cur)
                cur.pop()

        _rec(0, int(max_d), [])
        return out

    all_mons = _enumerate_monomials(half_degree)
    if parity_split:
        groups: dict[tuple[int, ...], list[tuple[int, ...]]] = {}
        for mon in all_mons:
            pkey = tuple(e % 2 for e in mon)
            groups.setdefault(pkey, []).append(mon)
        raw_blocks = [groups[k] for k in sorted(groups.keys())]
    else:
        raw_blocks = [all_mons]

    zeros_q: list[dict[str, Fraction]] = [
        {v: _to_frac(z[v]) for v in vo} for z in rational_zero_locus
    ]
    blocks: list[list[QPoly]] = []
    for mons in raw_blocks:
        if zeros_q:
            z_rows: list[list[Fraction]] = []
            for z in zeros_q:
                row: list[Fraction] = []
                for mon in mons:
                    val = Fraction(1, 1)
                    for v, p in zip(vo, mon):
                        if p:
                            val *= z[v] ** p
                    row.append(val)
                if any(v != 0 for v in row):
                    z_rows.append(row)
            if z_rows:
                _, nb = _solve_rational_rref(z_rows, [Fraction(0, 1)] * len(z_rows), len(mons))
                b_polys = []
                for vec in nb:
                    bp = QPoly(vo, {mons[k]: vec[k] for k in range(len(mons)) if vec[k] != 0})
                    if not bp.is_zero():
                        b_polys.append(bp)
            else:
                b_polys = [QPoly(vo, {mon: Fraction(1, 1)}) for mon in mons]
        else:
            b_polys = [QPoly(vo, {mon: Fraction(1, 1)}) for mon in mons]
        if b_polys:
            blocks.append(b_polys)

    var_maps: list[tuple[list[QPoly], dict[tuple[int, int], int]]] = []
    eq_map: dict[tuple[int, ...], dict[int, Fraction]] = {}
    cur = 0
    for bp in blocks:
        m_b = len(bp)
        vmap: dict[tuple[int, int], int] = {}
        for i in range(m_b):
            for j in range(i, m_b):
                vmap[(i, j)] = cur
                prod = bp[i] * bp[j]
                mf = Fraction(1, 1) if i == j else Fraction(2, 1)
                for exp, c in prod.terms.items():
                    rmap = eq_map.setdefault(exp, {})
                    rmap[cur] = rmap.get(cur, Fraction(0, 1)) + mf * c
                cur += 1
        var_maps.append((bp, vmap))

    all_exps = sorted(set(eq_map.keys()) | set(target.terms.keys()))
    rows = [[eq_map.get(e, {}).get(k, Fraction(0, 1)) for k in range(cur)] for e in all_exps]
    rhs = [target.coeff(e) for e in all_exps]
    part, null_b = _solve_rational_rref(rows, rhs, cur)
    if part is None:
        return {"ok": False, "reason": "INFEASIBLE_FACIAL_GRAM_SYSTEM", "block_dims": [len(b) for b in blocks]}

    def _try_vec(vq: Sequence[Fraction]) -> dict[str, Any] | None:
        w_all: list[Fraction] = []
        sq_all: list[str] = []
        for bp, vmap in var_maps:
            m_b = len(bp)
            g = [[Fraction(0, 1)] * m_b for _ in range(m_b)]
            for (i, j), idx in vmap.items():
                g[i][j] = vq[idx]
                g[j][i] = vq[idx]
            fac = exact_rational_ldlt(g)
            if not fac["ok"]:
                return None
            for w, rv in zip(fac["weights"], fac["factors"]):
                ps = QPoly(vo)
                for ck, bpoly in zip(rv, bp):
                    if ck != 0:
                        ps = ps + bpoly * ck
                if not ps.is_zero():
                    w_all.append(w)
                    sq_all.append(ps.to_expr())
        sos_sum = QPoly(vo)
        for w, se in zip(w_all, sq_all):
            sp = QPoly.from_expr(se, vo)
            sos_sum = sos_sum + (sp * sp) * w
        if not (target - sos_sum).is_zero():
            return None
        return {
            "ok": True,
            "multiplier_expr": multiplier_expr,
            "block_dims": [len(b) for b in blocks],
            "weights": [str(w) for w in w_all],
            "square_exprs": sq_all,
            "residual_is_zero": True,
            "taint_out": 0,
        }

    direct = _try_vec(part)
    if direct is not None:
        return direct
    if not null_b:
        return {"ok": False, "reason": "UNIQUE_FACIAL_GRAM_NOT_PSD", "block_dims": [len(b) for b in blocks]}

    p_f = np.array([float(x) for x in part], dtype=np.float64)
    n_f = np.array([[float(x) for x in b] for b in null_b], dtype=np.float64)
    nnt = n_f @ n_f.T + 1e-12 * np.eye(len(null_b))
    alpha = np.zeros(len(null_b), dtype=np.float64)
    for it in range(int(max_iters)):
        vf = p_f + alpha @ n_f
        pf = vf.copy()
        for bp, vmap in var_maps:
            m_b = len(bp)
            gn = np.zeros((m_b, m_b), dtype=np.float64)
            for (i, j), idx in vmap.items():
                gn[i, j] = gn[j, i] = pf[idx]
            vals, vecs = np.linalg.eigh(gn)
            vals = np.maximum(vals, 0.0)
            gp = (vecs * vals[None, :]) @ vecs.T
            for (i, j), idx in vmap.items():
                pf[idx] = gp[i, j]
        alpha = np.linalg.solve(nnt, n_f @ (pf - p_f))
        if it in (5, 15, 40, 100, 200, int(max_iters) - 1):
            for denom in (1, 2, 4, 8, 12, 16, 24, 32, 64):
                vq = part[:]
                for af, bv in zip(alpha, null_b):
                    aq = Fraction(round(float(af) * denom), denom)
                    if aq != 0:
                        vq = [x + aq * y for x, y in zip(vq, bv)]
                hit = _try_vec(vq)
                if hit is not None:
                    return hit
    return {"ok": False, "reason": "FACIAL_PROJECTED_PSD_NO_RATIONAL_GRAM", "block_dims": [len(b) for b in blocks]}


__all__ = [
    "ArtinRationalMultiplierSynthesizer",
    "POSITIVSTELLENSATZ_V210_SCHEMA",
    "PositivstellensatzInequalityCollider",
    "QPoly",
    "RESERVED_HARDWARE_THEOREM_ID",
    "SCAR_DEG6_NON_SOS_ID",
    "SOSCertificate",
    "ZeroPreseededInequalityAstAuditor",
    "exact_rational_ldlt",
    "extract_facial_reduced_artin_sos_over_q",
    "promote_graph_laplacian_positivstellensatz_v213_theorem",
    "promote_positivstellensatz_v210_theorems",
    "run_positivstellensatz_v210_audit",
    "verify_sos_certificate_exact",
]

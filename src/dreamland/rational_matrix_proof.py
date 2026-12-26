"""Project Dreamland v10.0 — Exact Rational Field Q(x) & Non-Commutative 3x3 Lie-Matrix Proof Kernel.

Extends ``proof_kernel.py`` with:
  1. ``QRational`` & ``ExactRationalFieldVerifier`` — exact verification of rational
     identities ``P1(x)/Q1(x) == P2(x)/Q2(x)`` over ``Q(x_1, ..., x_k)`` via exact
     cross-multiplication ``P1 * Q2 - P2 * Q1 == 0`` plus explicit denominator
     pole-safety preconditions ``Q_i(x) != 0`` and concrete witness extraction on
     refutation.
  2. ``SymMat3`` / ``SymRatMat3`` & ``MatrixLieProofVerifier`` — exact non-commutative
     ``3x3`` matrix algebra over ``Q[x]`` and ``Q(x)`` with matrix multiplication,
     Lie bracket ``[A, B] = A @ B - B @ A``, trace, determinant, transpose, powers,
     skew-symmetric hat map, and rational Cayley transform ``R(w) = (I+[w]_x)(I-[w]_x)^{-1}``,
     proving universal ``so(3)`` Jacobi, cubic Rodrigues, commutator-closure, and
     Cayley orthogonality identities.
  3. Optional ``z3`` / ``scipy`` backend detection via ``get_solver_backend_info()``
     while keeping pure-Python exact ``QPoly`` / ``QRational`` / ``SymMat3`` as the
     primary sound certificate engine.
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import itertools
import math
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload

from dreamland.ast_mdl import ConceptLibrary
from dreamland.proof_kernel import QPoly

try:  # pragma: no cover - optional acceleration
    import scipy as _scipy_mod  # type: ignore[import-not-found]
except Exception:  # pragma: no cover
    _scipy_mod = None

try:  # pragma: no cover - optional cross-verifier
    import z3 as _z3_mod  # type: ignore[import-not-found]
except Exception:  # pragma: no cover
    _z3_mod = None

RATIONAL_MATRIX_COMBINATORS: tuple[str, ...] = (
    "EXACT_QRATIONAL_CROSS_MULT",
    "POLE_LOCUS_SAFETY_GUARD",
    "NONCOMM_MAT3_LIE_BRACKET",
    "SO3_JACOBI_IDENTITY_PROVER",
    "SO3_CUBIC_RODRIGUES_PROVER",
    "CAYLEY_RAT_ORTHOGONALITY_PROVER",
)

_MAX_RAT_POW_EXP = 12


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_solver_backend_info() -> dict[str, Any]:
    """Report optional scipy / z3 solver acceleration status with pure-Python fallback."""
    return {
        "scipy_available": _scipy_mod is not None,
        "scipy_version": getattr(_scipy_mod, "__version__", None) if _scipy_mod is not None else None,
        "z3_available": _z3_mod is not None,
        "z3_version": _z3_mod.get_version_string() if _z3_mod is not None else None,
        "primary_exact_engine": "pure_python_qpoly_symmat3",
        "exact_fallback_active": True,
    }


def _frac_to_str(val: Fraction) -> str:
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


def _qpoly_content_unit(poly: QPoly) -> tuple[QPoly, Fraction]:
    """Normalize a non-zero QPoly by dividing out its leading rational coefficient."""
    if poly.is_zero():
        return poly, Fraction(1)
    # Pick deterministic canonical leading monomial (highest degree, lexicographically first)
    lead_mon = sorted(
        poly.terms.keys(),
        key=lambda m: (-sum(e for _, e in m), m),
    )[0]
    lead_coef = poly.terms[lead_mon]
    if lead_coef == 1:
        return poly, Fraction(1)
    inv = Fraction(1) / lead_coef
    return poly * inv, lead_coef


def _qpoly_to_z3_expr(poly: QPoly, vars_map: Mapping[str, Any]) -> Any:
    expr: Any = _z3_mod.Q(0, 1)
    for mon, coef in poly.terms.items():
        term: Any = _z3_mod.Q(coef.numerator, coef.denominator)
        for v, e in mon:
            for _ in range(e):
                term = term * vars_map[v]
        expr = expr + term
    return expr


def _z3_model_val_to_str(val: Any) -> str:
    try:
        if hasattr(val, "numerator_as_long") and hasattr(val, "denominator_as_long"):
            num = int(val.numerator_as_long())
            den = int(val.denominator_as_long())
            f = Fraction(num, den)
            return _frac_to_str(f)
        if hasattr(val, "as_fraction"):
            return _frac_to_str(val.as_fraction())
    except Exception:
        pass
    return str(val)


def _z3_check_qpoly_zero(
    poly: QPoly,
    guard_polys: Sequence[QPoly] = (),
) -> tuple[bool, bool]:
    """Optionally cross-check ``poly == 0`` using Z3 QF_NRA/QF_NIA when installed.

    Returns ``(z3_used, z3_agrees_zero)``.
    """
    if _z3_mod is None:
        return False, False
    try:
        all_vars = set(poly.variables())
        for gp in guard_polys:
            all_vars.update(gp.variables())
        vars_map = {v: _z3_mod.Real(v) for v in sorted(all_vars)}
        expr = _qpoly_to_z3_expr(poly, vars_map)
        solver = _z3_mod.Solver()
        solver.set("timeout", 1500)
        for gp in guard_polys:
            if not gp.is_constant():
                solver.add(_qpoly_to_z3_expr(gp, vars_map) != 0)
        solver.add(expr != 0)
        res = solver.check()
        if res == _z3_mod.unsat:
            return True, True
        if res == _z3_mod.sat:
            return True, False
        return True, poly.is_zero()
    except Exception:
        return False, False


def _z3_find_counterexample_witness(
    diff_poly: QPoly,
    guard_polys: Sequence[QPoly],
    variables: Sequence[str],
) -> dict[str, str] | None:
    """Use Z3 SMT to extract an exact counterexample witness away from pole loci."""
    if _z3_mod is None or diff_poly.is_zero():
        return None
    try:
        vs = sorted(set(variables) | set(diff_poly.variables()))
        for gp in guard_polys:
            vs = sorted(set(vs) | set(gp.variables()))
        if not vs:
            return {} if not diff_poly.is_zero() else None
        vars_map = {v: _z3_mod.Real(v) for v in vs}
        solver = _z3_mod.Solver()
        solver.set("timeout", 1500)
        for gp in guard_polys:
            if not gp.is_constant():
                solver.add(_qpoly_to_z3_expr(gp, vars_map) != 0)
        solver.add(_qpoly_to_z3_expr(diff_poly, vars_map) != 0)
        if solver.check() != _z3_mod.sat:
            return None
        model = solver.model()
        out: dict[str, str] = {}
        for v in vs:
            mv = model.eval(vars_map[v], model_completion=True)
            out[v] = _z3_model_val_to_str(mv)
        return out
    except Exception:
        return None


def _qpoly_to_python_expr_str(poly: QPoly) -> str:
    """Render QPoly into valid Python syntax (``**`` instead of ``^``)."""
    return poly.canonical_str().replace("^", "**")


def _search_rational_witness(
    diff_poly: QPoly,
    guard_polys: Sequence[QPoly],
    variables: Sequence[str],
) -> dict[str, str] | None:
    """Search deterministic integer & rational probes away from denominator pole loci."""
    vs = sorted(set(variables) | set(diff_poly.variables()))
    if not vs:
        if not diff_poly.is_zero():
            return {}
        return None

    def _safe_and_nonzero(env: Mapping[str, Fraction]) -> bool:
        for gp in guard_polys:
            if gp.eval_exact(env) == 0:
                return False
        return diff_poly.eval_exact(env) != 0

    # Stage 1: small clean integer probe vectors
    int_pool = (1, 2, -1, 3, -2, 0, 4, -3, 5)
    for k in range(len(int_pool)):
        env = {v: Fraction(int_pool[(i + k) % len(int_pool)]) for i, v in enumerate(vs)}
        if _safe_and_nonzero(env):
            return {v: _frac_to_str(val) for v, val in env.items()}

    # Stage 2: low-dimensional Cartesian product over small integers
    if len(vs) <= 4:
        grid = (1, -1, 2, 0, 3, -2)
        for pt in itertools.product(grid, repeat=len(vs)):
            env = {v: Fraction(val) for v, val in zip(vs, pt)}
            if _safe_and_nonzero(env):
                return {v: _frac_to_str(val) for v, val in env.items()}

    # Stage 3: deterministic rational probe vectors with coprime denominators
    rat_pool = (Fraction(1, 2), Fraction(2, 3), Fraction(-1, 3), Fraction(3, 5), Fraction(5, 7), Fraction(-2, 5), Fraction(7, 3))
    for k in range(18):
        env = {v: rat_pool[(i * 3 + k) % len(rat_pool)] for i, v in enumerate(vs)}
        if _safe_and_nonzero(env):
            return {v: _frac_to_str(val) for v, val in env.items()}

    # Stage 4: deterministic prime-shifted integers
    primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for shift in range(1, 12):
        env = {v: Fraction(primes[(i + shift) % len(primes)] * (-1 if (i + shift) % 5 == 0 else 1)) for i, v in enumerate(vs)}
        if _safe_and_nonzero(env):
            return {v: _frac_to_str(val) for v, val in env.items()}
    return None


# ==============================================================================
# 1. Exact Rational Field Q(x_1, ..., x_k)
# ==============================================================================


class QRational:
    """Exact element ``num / den`` of the rational function field ``Q(x_1, ..., x_k)``."""

    __slots__ = ("num", "den", "pole_factors")

    def __init__(
        self,
        num: QPoly | int | Fraction,
        den: QPoly | int | Fraction = 1,
        pole_factors: Sequence[QPoly] = (),
    ) -> None:
        num_p = num if isinstance(num, QPoly) else QPoly.const(num)
        den_p = den if isinstance(den, QPoly) else QPoly.const(den)
        if den_p.is_zero():
            raise ZeroDivisionError("Identically zero denominator in Q(x)")
        # Normalize constant denominator directly into numerator
        if den_p.is_constant():
            inv = Fraction(1) / den_p.constant_value()
            num_p = num_p * inv
            den_p = QPoly.const(1)
        elif num_p.is_zero():
            # Keep pole factor recorded even if numerator simplifies to 0
            unit_den, _ = _qpoly_content_unit(den_p)
            pole_factors = (*pole_factors, unit_den)
            den_p = QPoly.const(1)
        else:
            # Fast exact cancellation when den divides num evenly
            q_exact, rem = num_p.exact_divmod(den_p)
            if rem.is_zero():
                unit_den, _ = _qpoly_content_unit(den_p)
                pole_factors = (*pole_factors, unit_den)
                num_p = q_exact
                den_p = QPoly.const(1)
            else:
                unit_den, lead_c = _qpoly_content_unit(den_p)
                num_p = num_p * (Fraction(1) / lead_c)
                den_p = unit_den

        self.num: QPoly = num_p
        self.den: QPoly = den_p
        # Deduplicate non-constant pole factors deterministically
        seen: dict[str, QPoly] = {}
        for pf in (*pole_factors, den_p):
            if not pf.is_constant() and not pf.is_zero():
                upf, _ = _qpoly_content_unit(pf)
                seen[upf.canonical_str()] = upf
        self.pole_factors: tuple[QPoly, ...] = tuple(seen[k] for k in sorted(seen.keys()))

    @classmethod
    def zero(cls) -> QRational:
        return cls(QPoly.zero(), QPoly.const(1))

    @classmethod
    def const(cls, value: int | Fraction) -> QRational:
        return cls(QPoly.const(value), QPoly.const(1))

    @classmethod
    def var(cls, name: str) -> QRational:
        return cls(QPoly.var(name), QPoly.const(1))

    def _merge_poles(self, other: QRational) -> tuple[QPoly, ...]:
        return (*self.pole_factors, *other.pole_factors)

    def is_zero(self) -> bool:
        return self.num.is_zero()

    def is_constant(self) -> bool:
        return self.num.is_constant() and self.den.is_constant()

    def variables(self) -> tuple[str, ...]:
        vs = set(self.num.variables()) | set(self.den.variables())
        for pf in self.pole_factors:
            vs.update(pf.variables())
        return tuple(sorted(vs))

    def __neg__(self) -> QRational:
        return QRational(-self.num, self.den, self.pole_factors)

    def __add__(self, other: QRational | QPoly | int | Fraction) -> QRational:
        rhs = other if isinstance(other, QRational) else QRational(other)
        poles = self._merge_poles(rhs)
        if self.den == rhs.den:
            return QRational(self.num + rhs.num, self.den, poles)
        return QRational(self.num * rhs.den + rhs.num * self.den, self.den * rhs.den, poles)

    def __radd__(self, other: QPoly | int | Fraction) -> QRational:
        return self.__add__(other)

    def __sub__(self, other: QRational | QPoly | int | Fraction) -> QRational:
        rhs = other if isinstance(other, QRational) else QRational(other)
        poles = self._merge_poles(rhs)
        if self.den == rhs.den:
            return QRational(self.num - rhs.num, self.den, poles)
        return QRational(self.num * rhs.den - rhs.num * self.den, self.den * rhs.den, poles)

    def __rsub__(self, other: QPoly | int | Fraction) -> QRational:
        return QRational(other).__sub__(self)

    def __mul__(self, other: QRational | QPoly | int | Fraction) -> QRational:
        rhs = other if isinstance(other, QRational) else QRational(other)
        return QRational(self.num * rhs.num, self.den * rhs.den, self._merge_poles(rhs))

    def __rmul__(self, other: QPoly | int | Fraction) -> QRational:
        return self.__mul__(other)

    def __truediv__(self, other: QRational | QPoly | int | Fraction) -> QRational:
        rhs = other if isinstance(other, QRational) else QRational(other)
        if rhs.num.is_zero():
            raise ZeroDivisionError("Division by identically zero rational expression in Q(x)")
        poles = (*self._merge_poles(rhs), rhs.num)
        return QRational(self.num * rhs.den, self.den * rhs.num, poles)

    def __rtruediv__(self, other: QPoly | int | Fraction) -> QRational:
        return QRational(other).__truediv__(self)

    def __pow__(self, exp: int) -> QRational:
        e = int(exp)
        if abs(e) > _MAX_RAT_POW_EXP:
            raise ValueError(f"Rational exponent {e} exceeds bound ±{_MAX_RAT_POW_EXP}")
        if e == 0:
            return QRational(1, 1, self.pole_factors)
        if e < 0:
            if self.num.is_zero():
                raise ZeroDivisionError("Negative power of identically zero rational expression")
            p = -e
            return QRational(self.den ** p, self.num ** p, (*self.pole_factors, self.num))
        return QRational(self.num ** e, self.den ** e, self.pole_factors)

    def cross_diff_poly(self, other: QRational) -> QPoly:
        """Exact numerator ``P1 * Q2 - P2 * Q1`` in ``Q[x_1, ..., x_k]``."""
        return (self.num * other.den) - (other.num * self.den)

    def equiv(self, other: QRational) -> bool:
        return self.cross_diff_poly(other).is_zero()

    def eval_exact(self, env: Mapping[str, int | Fraction]) -> Fraction:
        dval = self.den.eval_exact(env)
        if dval == 0:
            raise ZeroDivisionError(f"Pole hit evaluating denominator {self.den.canonical_str()}")
        return self.num.eval_exact(env) / dval

    def canonical_str(self) -> str:
        if self.den == QPoly.const(1):
            return self.num.canonical_str()
        return f"({self.num.canonical_str()}) / ({self.den.canonical_str()})"

    def __repr__(self) -> str:
        return f"QRational({self.canonical_str()})"


@dataclass(frozen=True)
class RationalProofCertificate:
    """Cryptographically hashed universal proof or refutation over ``Q(x_1, ..., x_k)``."""

    theorem_id: str
    status: str
    field_domain: str
    variables: list[str]
    precondition_expr: str
    pole_safety_guards: list[str]
    lhs_expr: str
    rhs_expr: str
    canonical_cross_diff_poly: str
    z3_used: bool
    z3_cross_verified: bool
    counterexample_witness: dict[str, str] | None
    proof_strategy: str
    certificate_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _make_rational_cert(
    *,
    theorem_id: str,
    status: str,
    variables: Sequence[str],
    precondition_expr: str,
    pole_safety_guards: Sequence[str],
    lhs_expr: str,
    rhs_expr: str,
    canonical_cross_diff_poly: str,
    z3_used: bool,
    z3_cross_verified: bool,
    counterexample_witness: dict[str, str] | None,
    proof_strategy: str,
) -> RationalProofCertificate:
    body = {
        "theorem_id": str(theorem_id),
        "status": str(status),
        "field_domain": "Q(x)",
        "variables": sorted({str(v) for v in variables}),
        "precondition_expr": str(precondition_expr),
        "pole_safety_guards": sorted({str(g) for g in pole_safety_guards if str(g).strip()}),
        "lhs_expr": str(lhs_expr),
        "rhs_expr": str(rhs_expr),
        "canonical_cross_diff_poly": str(canonical_cross_diff_poly),
        "z3_used": bool(z3_used),
        "z3_cross_verified": bool(z3_cross_verified),
        "counterexample_witness": dict(sorted(counterexample_witness.items()))
        if counterexample_witness is not None
        else None,
        "proof_strategy": str(proof_strategy),
    }
    assert_no_nan_or_inf(body)
    scrub_payload(body)
    import json

    digest = _sha256_hex(json.dumps(body, sort_keys=True, allow_nan=False))
    return RationalProofCertificate(**body, certificate_sha256=digest)


class ExactRationalFieldVerifier:
    """Hermetic exact verifier for rational identities over ``Q(x_1, ..., x_k)``."""

    def __init__(self, library: ConceptLibrary | None = None) -> None:
        self.library = library

    def _parse_rational_ast(self, expr: str) -> ast.expr:
        tree = ast.parse(str(expr), mode="eval")
        allowed = (
            ast.Expression,
            ast.BinOp,
            ast.UnaryOp,
            ast.Call,
            ast.Constant,
            ast.Name,
            ast.Load,
            ast.Add,
            ast.Sub,
            ast.Mult,
            ast.Div,
            ast.Pow,
            ast.USub,
            ast.UAdd,
        )
        for node in ast.walk(tree):
            if not isinstance(node, allowed):
                raise ValueError(f"Disallowed AST node in Q(x) expression: {type(node).__name__}")
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name):
                    raise ValueError("Only direct named concept calls are permitted in Q(x)")
                if node.keywords:
                    raise ValueError("Keyword arguments are not permitted in Q(x) concept calls")
        return tree.body

    def to_qrational(self, node_or_expr: ast.expr | str, *, _depth: int = 0) -> QRational:
        """Lower a hermetic AST/string expression to an exact ``QRational`` over ``Q(x)``."""
        if _depth > 24:
            raise ValueError("Concept expansion depth exceeded in Q(x) verifier")
        node = self._parse_rational_ast(node_or_expr) if isinstance(node_or_expr, str) else node_or_expr
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return QRational.const(1 if node.value else 0)
            if isinstance(node.value, int):
                return QRational.const(int(node.value))
            if isinstance(node.value, float):
                return QRational.const(Fraction(str(node.value)).limit_denominator(10**9))
            raise ValueError(f"Unsupported constant in Q(x): {node.value!r}")
        if isinstance(node, ast.Name):
            return QRational.var(node.id)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            cname = node.func.id
            args_q = [self.to_qrational(a, _depth=_depth + 1) for a in node.args]
            # Support kinematic primitives seamlessly over Q(x)
            if cname.startswith(("VEC3_", "SO3_", "STEREO_")):
                from dreamland.spatial_kinematics import eval_kinematic_primitive_qpoly

                if all(aq.den.is_constant() for aq in args_q):
                    arg_polys = [aq.num for aq in args_q]
                    kin_p = eval_kinematic_primitive_qpoly(cname, arg_polys)
                    if kin_p is not None:
                        poles: list[QPoly] = []
                        for aq in args_q:
                            poles.extend(aq.pole_factors)
                        return QRational(kin_p, QPoly.const(1), poles)
            if self.library is not None and cname in self.library:
                entry = self.library.get(cname)
                assert entry is not None
                if len(args_q) != len(entry.arg_names):
                    raise ValueError(f"Arity mismatch calling '{cname}': expected {len(entry.arg_names)}, got {len(args_q)}")
                body_q = self.to_qrational(entry.body_expr, _depth=_depth + 1)
                # Substitute each parameter rational via exact evaluation on parsed body AST
                return self._subst_qrational(entry.body_expr, dict(zip(entry.arg_names, args_q)), _depth=_depth + 1)
            raise ValueError(f"Unknown concept call '{cname}' in Q(x) verifier")
        if isinstance(node, ast.UnaryOp):
            inner = self.to_qrational(node.operand, _depth=_depth + 1)
            if isinstance(node.op, ast.USub):
                return -inner
            if isinstance(node.op, ast.UAdd):
                return inner
            raise ValueError(f"Unsupported unary op in Q(x): {type(node.op).__name__}")
        if isinstance(node, ast.BinOp):
            left = self.to_qrational(node.left, _depth=_depth + 1)
            right = self.to_qrational(node.right, _depth=_depth + 1)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                if not right.is_constant():
                    raise ValueError("Exponent must be constant in Q(x)")
                val = right.num.constant_value()
                if val.denominator != 1:
                    raise ValueError(f"Exponent must be an integer in Q(x), got {val}")
                return left ** int(val.numerator)
            raise ValueError(f"Unsupported binary op in Q(x): {type(node.op).__name__}")
        raise ValueError(f"Unsupported AST node in Q(x): {type(node).__name__}")

    def _subst_qrational(
        self,
        expr: str,
        bindings: Mapping[str, QRational],
        *,
        _depth: int,
    ) -> QRational:
        if _depth > 24:
            raise ValueError("Substitution depth exceeded in Q(x) verifier")
        root = self._parse_rational_ast(expr)

        def _eval(n: ast.expr) -> QRational:
            if isinstance(n, ast.Constant):
                if isinstance(n.value, bool):
                    return QRational.const(1 if n.value else 0)
                if isinstance(n.value, int):
                    return QRational.const(int(n.value))
                raise ValueError(f"Unsupported constant in concept body: {n.value!r}")
            if isinstance(n, ast.Name):
                return bindings[n.id] if n.id in bindings else QRational.var(n.id)
            if isinstance(n, ast.UnaryOp):
                v = _eval(n.operand)
                return -v if isinstance(n.op, ast.USub) else v
            if isinstance(n, ast.BinOp):
                lv = _eval(n.left)
                rv = _eval(n.right)
                if isinstance(n.op, ast.Add):
                    return lv + rv
                if isinstance(n.op, ast.Sub):
                    return lv - rv
                if isinstance(n.op, ast.Mult):
                    return lv * rv
                if isinstance(n.op, ast.Div):
                    return lv / rv
                if isinstance(n.op, ast.Pow):
                    val = rv.num.constant_value()
                    if not rv.is_constant() or val.denominator != 1:
                        raise ValueError("Non-integer exponent in concept body")
                    return lv ** int(val.numerator)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                sub_args = [_eval(a) for a in n.args]
                cname = n.func.id
                if self.library is not None and cname in self.library:
                    entry = self.library.get(cname)
                    assert entry is not None
                    return self._subst_qrational(
                        entry.body_expr,
                        dict(zip(entry.arg_names, sub_args)),
                        _depth=_depth + 1,
                    )
            raise ValueError(f"Unsupported node during Q(x) substitution: {type(n).__name__}")

        return _eval(root)

    def prove_rational_identity(
        self,
        *,
        theorem_id: str,
        lhs_expr: str,
        rhs_expr: str,
        precondition_expr: str = "True",
        extra_pole_guards: Sequence[str] = (),
        use_z3_cross_check: bool = True,
    ) -> RationalProofCertificate:
        """Prove ``lhs_expr == rhs_expr`` over ``Q(x)`` via exact cross-multiplication."""
        try:
            lhs_q = self.to_qrational(lhs_expr)
            rhs_q = self.to_qrational(rhs_expr)
        except ZeroDivisionError as exc:
            return _make_rational_cert(
                theorem_id=theorem_id,
                status="REFUTED_IDENTICALLY_ZERO_DENOMINATOR",
                variables=(),
                precondition_expr=precondition_expr,
                pole_safety_guards=list(extra_pole_guards),
                lhs_expr=lhs_expr,
                rhs_expr=rhs_expr,
                canonical_cross_diff_poly=str(exc),
                z3_used=False,
                z3_cross_verified=False,
                counterexample_witness=None,
                proof_strategy="DENOMINATOR_ZERO_GUARD",
            )
        except (SyntaxError, ValueError) as exc:
            return _make_rational_cert(
                theorem_id=theorem_id,
                status="REJECTED_SANDBOX_OR_SYNTAX",
                variables=(),
                precondition_expr=precondition_expr,
                pole_safety_guards=list(extra_pole_guards),
                lhs_expr=lhs_expr,
                rhs_expr=rhs_expr,
                canonical_cross_diff_poly=str(exc),
                z3_used=False,
                z3_cross_verified=False,
                counterexample_witness=None,
                proof_strategy="HERMETIC_AST_REJECT",
            )

        all_poles: dict[str, QPoly] = {}
        for pf in (*lhs_q.pole_factors, *rhs_q.pole_factors):
            if not pf.is_constant() and not pf.is_zero():
                upf, _ = _qpoly_content_unit(pf)
                all_poles[upf.canonical_str()] = upf
        pole_guards = [f"({_qpoly_to_python_expr_str(p)}) != 0" for _, p in sorted(all_poles.items())]
        for g in extra_pole_guards:
            if str(g).strip() and str(g).strip() not in pole_guards:
                pole_guards.append(str(g).strip())

        diff_poly = lhs_q.cross_diff_poly(rhs_q)
        vars_all = sorted(set(lhs_q.variables()) | set(rhs_q.variables()))
        eff_pre = precondition_expr
        if pole_guards:
            guard_conj = " and ".join(pole_guards)
            eff_pre = guard_conj if precondition_expr in ("", "True") else f"({precondition_expr}) and {guard_conj}"

        z3_used = False
        z3_ok = False
        if use_z3_cross_check:
            z3_used, z3_ok = _z3_check_qpoly_zero(diff_poly, list(all_poles.values()))

        if diff_poly.is_zero():
            return _make_rational_cert(
                theorem_id=theorem_id,
                status="PROOF_CERTIFIED_UNIVERSAL",
                variables=vars_all,
                precondition_expr=eff_pre,
                pole_safety_guards=pole_guards,
                lhs_expr=lhs_expr,
                rhs_expr=rhs_expr,
                canonical_cross_diff_poly="0",
                z3_used=z3_used,
                z3_cross_verified=(z3_used and z3_ok),
                counterexample_witness=None,
                proof_strategy="EXACT_QRATIONAL_CROSS_MULT" + ("+Z3" if (z3_used and z3_ok) else ""),
            )

        witness = None
        strategy = "EXACT_QRATIONAL_CROSS_MULT"
        if use_z3_cross_check and _z3_mod is not None:
            witness = _z3_find_counterexample_witness(diff_poly, list(all_poles.values()), vars_all)
            if witness is not None:
                z3_used = True
                strategy = "EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS"
        if witness is None:
            witness = _search_rational_witness(diff_poly, list(all_poles.values()), vars_all)
        return _make_rational_cert(
            theorem_id=theorem_id,
            status="REFUTED_WITH_COUNTEREXAMPLE" if witness is not None else "REFUTED_NONZERO_CROSS_DIFF",
            variables=vars_all,
            precondition_expr=eff_pre,
            pole_safety_guards=pole_guards,
            lhs_expr=lhs_expr,
            rhs_expr=rhs_expr,
            canonical_cross_diff_poly=diff_poly.canonical_str(),
            z3_used=z3_used,
            z3_cross_verified=(z3_used and not z3_ok),
            counterexample_witness=witness,
            proof_strategy=strategy,
        )


# ==============================================================================
# 2. Non-Commutative 3x3 Matrix Ring M_3(Q[x]) & Rational Field M_3(Q(x))
# ==============================================================================


class SymMat3:
    """Exact non-commutative ``3x3`` matrix over ``Q[x_1, ..., x_k]``."""

    __slots__ = ("rows",)

    def __init__(self, rows: Sequence[Sequence[QPoly | int | Fraction]]) -> None:
        if len(rows) != 3 or any(len(r) != 3 for r in rows):
            raise ValueError("SymMat3 requires exact 3x3 entries")
        self.rows: tuple[tuple[QPoly, QPoly, QPoly], ...] = tuple(
            tuple(e if isinstance(e, QPoly) else QPoly.const(e) for e in r)  # type: ignore[misc]
            for r in rows
        )

    @classmethod
    def zero(cls) -> SymMat3:
        z = QPoly.zero()
        return cls(((z, z, z), (z, z, z), (z, z, z)))

    @classmethod
    def eye(cls) -> SymMat3:
        z, o = QPoly.zero(), QPoly.const(1)
        return cls(((o, z, z), (z, o, z), (z, z, o)))

    @classmethod
    def diag(cls, a: QPoly | int | Fraction, b: QPoly | int | Fraction, c: QPoly | int | Fraction) -> SymMat3:
        z = QPoly.zero()
        return cls(((a, z, z), (z, b, z), (z, z, c)))

    @classmethod
    def hat(cls, wx: QPoly | str | int | Fraction, wy: QPoly | str | int | Fraction, wz: QPoly | str | int | Fraction) -> SymMat3:
        """Skew-symmetric ``so(3)`` hat map ``[w]_x``."""
        px = wx if isinstance(wx, QPoly) else (QPoly.var(wx) if isinstance(wx, str) else QPoly.const(wx))
        py = wy if isinstance(wy, QPoly) else (QPoly.var(wy) if isinstance(wy, str) else QPoly.const(wy))
        pz = wz if isinstance(wz, QPoly) else (QPoly.var(wz) if isinstance(wz, str) else QPoly.const(wz))
        z = QPoly.zero()
        return cls(
            (
                (z, -pz, py),
                (pz, z, -px),
                (-py, px, z),
            )
        )

    def variables(self) -> tuple[str, ...]:
        vs: set[str] = set()
        for r in self.rows:
            for e in r:
                vs.update(e.variables())
        return tuple(sorted(vs))

    def is_zero(self) -> bool:
        return all(e.is_zero() for r in self.rows for e in r)

    def transpose(self) -> SymMat3:
        return SymMat3(tuple(tuple(self.rows[j][i] for j in range(3)) for i in range(3)))

    def tr(self) -> QPoly:
        return self.rows[0][0] + self.rows[1][1] + self.rows[2][2]

    def det(self) -> QPoly:
        a = self.rows
        return (
            a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
            - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
            + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
        )

    def __neg__(self) -> SymMat3:
        return SymMat3(tuple(tuple(-e for e in r) for r in self.rows))

    def __add__(self, other: SymMat3) -> SymMat3:
        return SymMat3(
            tuple(tuple(self.rows[i][j] + other.rows[i][j] for j in range(3)) for i in range(3))
        )

    def __sub__(self, other: SymMat3) -> SymMat3:
        return SymMat3(
            tuple(tuple(self.rows[i][j] - other.rows[i][j] for j in range(3)) for i in range(3))
        )

    def scale(self, scalar: QPoly | int | Fraction) -> SymMat3:
        s = scalar if isinstance(scalar, QPoly) else QPoly.const(scalar)
        return SymMat3(tuple(tuple(s * e for e in r) for r in self.rows))

    def __matmul__(self, other: SymMat3) -> SymMat3:
        """Exact non-commutative ``3x3`` matrix product ``self @ other``."""
        out: list[list[QPoly]] = []
        for i in range(3):
            row: list[QPoly] = []
            for j in range(3):
                acc = QPoly.zero()
                for k in range(3):
                    acc = acc + (self.rows[i][k] * other.rows[k][j])
                row.append(acc)
            out.append(row)
        return SymMat3(out)

    def matvec(self, vec: Sequence[QPoly | int | Fraction]) -> tuple[QPoly, QPoly, QPoly]:
        if len(vec) != 3:
            raise ValueError("matvec requires length-3 vector")
        vp = tuple(v if isinstance(v, QPoly) else QPoly.const(v) for v in vec)
        return (
            self.rows[0][0] * vp[0] + self.rows[0][1] * vp[1] + self.rows[0][2] * vp[2],
            self.rows[1][0] * vp[0] + self.rows[1][1] * vp[1] + self.rows[1][2] * vp[2],
            self.rows[2][0] * vp[0] + self.rows[2][1] * vp[1] + self.rows[2][2] * vp[2],
        )

    def pow(self, k: int) -> SymMat3:
        exp = int(k)
        if exp < 0 or exp > 8:
            raise ValueError(f"Unsupported matrix power: {exp}")
        res = SymMat3.eye()
        base = self
        while exp > 0:
            if exp & 1:
                res = res @ base
            exp >>= 1
            if exp > 0:
                base = base @ base
        return res

    def lie_bracket(self, other: SymMat3) -> SymMat3:
        """Exact Lie bracket ``[self, other] = self @ other - other @ self``."""
        return (self @ other) - (other @ self)

    def as_rat_mat3(self, den: QPoly | int | Fraction = 1) -> SymRatMat3:
        dp = den if isinstance(den, QPoly) else QPoly.const(den)
        return SymRatMat3(tuple(tuple(QRational(e, dp) for e in r) for r in self.rows))

    def canonical_entries(self) -> list[list[str]]:
        return [[e.canonical_str() for e in r] for r in self.rows]


class SymRatMat3:
    """Exact non-commutative ``3x3`` matrix over ``Q(x_1, ..., x_k)``."""

    __slots__ = ("rows",)

    def __init__(self, rows: Sequence[Sequence[QRational | QPoly | int | Fraction]]) -> None:
        if len(rows) != 3 or any(len(r) != 3 for r in rows):
            raise ValueError("SymRatMat3 requires exact 3x3 entries")
        self.rows: tuple[tuple[QRational, QRational, QRational], ...] = tuple(
            tuple(e if isinstance(e, QRational) else QRational(e) for e in r)  # type: ignore[misc]
            for r in rows
        )

    @classmethod
    def eye(cls) -> SymRatMat3:
        return SymMat3.eye().as_rat_mat3()

    @classmethod
    def cayley(cls, wx: str = "wx", wy: str = "wy", wz: str = "wz") -> SymRatMat3:
        """Exact Cayley rotation ``R(w) = (I + [w]_x)(I - [w]_x)^{-1}`` in ``SO(3)`` over ``Q(wx,wy,wz)``."""
        px, py, pz = QPoly.var(wx), QPoly.var(wy), QPoly.var(wz)
        w = SymMat3.hat(px, py, pz)
        norm_sq = px * px + py * py + pz * pz
        den = QPoly.const(1) + norm_sq
        # Exact closed-form numerator: (1 - ||w||^2) I + 2 [w]_x + 2 w w^T
        wwt = SymMat3(
            (
                (px * px, px * py, px * pz),
                (py * px, py * py, py * pz),
                (pz * px, pz * py, pz * pz),
            )
        )
        num = SymMat3.eye().scale(QPoly.const(1) - norm_sq) + w.scale(2) + wwt.scale(2)
        return num.as_rat_mat3(den=den)

    def pole_factors(self) -> tuple[QPoly, ...]:
        seen: dict[str, QPoly] = {}
        for r in self.rows:
            for e in r:
                for pf in e.pole_factors:
                    if not pf.is_constant() and not pf.is_zero():
                        upf, _ = _qpoly_content_unit(pf)
                        seen[upf.canonical_str()] = upf
        return tuple(seen[k] for k in sorted(seen.keys()))

    def variables(self) -> tuple[str, ...]:
        vs: set[str] = set()
        for r in self.rows:
            for e in r:
                vs.update(e.variables())
        return tuple(sorted(vs))

    def transpose(self) -> SymRatMat3:
        return SymRatMat3(tuple(tuple(self.rows[j][i] for j in range(3)) for i in range(3)))

    def tr(self) -> QRational:
        return self.rows[0][0] + self.rows[1][1] + self.rows[2][2]

    def det(self) -> QRational:
        a = self.rows
        return (
            a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
            - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
            + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
        )

    def __sub__(self, other: SymRatMat3) -> SymRatMat3:
        return SymRatMat3(
            tuple(tuple(self.rows[i][j] - other.rows[i][j] for j in range(3)) for i in range(3))
        )

    def __matmul__(self, other: SymRatMat3) -> SymRatMat3:
        out: list[list[QRational]] = []
        for i in range(3):
            row: list[QRational] = []
            for j in range(3):
                acc = QRational.zero()
                for k in range(3):
                    acc = acc + (self.rows[i][k] * other.rows[k][j])
                row.append(acc)
            out.append(row)
        return SymRatMat3(out)


def mat3_lie_bracket(a: SymMat3, b: SymMat3) -> SymMat3:
    """Compute exact Lie bracket ``[A, B] = A @ B - B @ A``."""
    return a.lie_bracket(b)


def mat3_hat(wx: QPoly | str | int | Fraction, wy: QPoly | str | int | Fraction, wz: QPoly | str | int | Fraction) -> SymMat3:
    """Construct skew-symmetric ``so(3)`` matrix ``[w]_x``."""
    return SymMat3.hat(wx, wy, wz)


def mat3_cross_vec(
    u: Sequence[QPoly | str],
    v: Sequence[QPoly | str],
) -> tuple[QPoly, QPoly, QPoly]:
    up = tuple(x if isinstance(x, QPoly) else QPoly.var(x) for x in u)
    vp = tuple(x if isinstance(x, QPoly) else QPoly.var(x) for x in v)
    return (
        up[1] * vp[2] - up[2] * vp[1],
        up[2] * vp[0] - up[0] * vp[2],
        up[0] * vp[1] - up[1] * vp[0],
    )


@dataclass(frozen=True)
class MatrixLieProofCertificate:
    """Cryptographically hashed proof or counterexample over ``M_3(Q[x])`` / ``M_3(Q(x))``."""

    theorem_id: str
    status: str
    algebra_domain: str
    variables: list[str]
    description: str
    pole_safety_guards: list[str]
    nonzero_entries_count: int
    diff_matrix_canonical: list[list[str]]
    counterexample_entry: dict[str, Any] | None
    counterexample_witness: dict[str, str] | None
    proof_strategy: str
    certificate_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MatrixLieProofVerifier:
    """Exact non-commutative ``3x3`` Lie-matrix identity prover over ``Q[x]`` and ``Q(x)``."""

    def prove_matrix_identity(
        self,
        *,
        theorem_id: str,
        lhs: SymMat3 | SymRatMat3,
        rhs: SymMat3 | SymRatMat3,
        description: str = "",
        proof_strategy: str = "NONCOMM_MAT3_ENTRYWISE_EXACT",
    ) -> MatrixLieProofCertificate:
        lhs_r = lhs if isinstance(lhs, SymRatMat3) else lhs.as_rat_mat3()
        rhs_r = rhs if isinstance(rhs, SymRatMat3) else rhs.as_rat_mat3()
        diff = lhs_r - rhs_r

        all_poles: dict[str, QPoly] = {}
        for pf in (*lhs_r.pole_factors(), *rhs_r.pole_factors()):
            if not pf.is_constant() and not pf.is_zero():
                upf, _ = _qpoly_content_unit(pf)
                all_poles[upf.canonical_str()] = upf
        pole_guards = [f"({_qpoly_to_python_expr_str(p)}) != 0" for _, p in sorted(all_poles.items())]
        domain = "M_3(Q(x))" if pole_guards else "M_3(Q[x])"

        vars_all = sorted(set(lhs_r.variables()) | set(rhs_r.variables()))
        diff_canon: list[list[str]] = []
        nonzero_entries = 0
        first_ce_entry: dict[str, Any] | None = None
        first_witness: dict[str, str] | None = None

        for i in range(3):
            row_s: list[str] = []
            for j in range(3):
                e = diff.rows[i][j]
                row_s.append(e.canonical_str())
                if not e.num.is_zero():
                    nonzero_entries += 1
                    if first_ce_entry is None:
                        w = _search_rational_witness(e.num, list(all_poles.values()), vars_all)
                        first_ce_entry = {"row": i, "col": j, "diff_expr": e.canonical_str()}
                        first_witness = w
            diff_canon.append(row_s)

        status = (
            "PROOF_CERTIFIED_UNIVERSAL"
            if nonzero_entries == 0
            else ("REFUTED_WITH_COUNTEREXAMPLE" if first_witness is not None else "REFUTED_NONZERO_DIFF")
        )
        body = {
            "theorem_id": str(theorem_id),
            "status": status,
            "algebra_domain": domain,
            "variables": vars_all,
            "description": str(description),
            "pole_safety_guards": pole_guards,
            "nonzero_entries_count": int(nonzero_entries),
            "diff_matrix_canonical": diff_canon,
            "counterexample_entry": first_ce_entry,
            "counterexample_witness": dict(sorted(first_witness.items())) if first_witness is not None else None,
            "proof_strategy": str(proof_strategy),
        }
        assert_no_nan_or_inf(body)
        scrub_payload(body)
        import json

        digest = _sha256_hex(json.dumps(body, sort_keys=True, allow_nan=False))
        return MatrixLieProofCertificate(**body, certificate_sha256=digest)

    def prove_so3_jacobi_identity(self, theorem_id: str = "SO3-JACOBI-UNIVERSAL") -> MatrixLieProofCertificate:
        """Prove ``[[A, B], C] + [[B, C], A] + [[C, A], B] == 0_3x3`` for all ``A, B, C in so(3)``."""
        a = SymMat3.hat("ax", "ay", "az")
        b = SymMat3.hat("bx", "by", "bz")
        c = SymMat3.hat("cx", "cy", "cz")
        lhs = (
            mat3_lie_bracket(mat3_lie_bracket(a, b), c)
            + mat3_lie_bracket(mat3_lie_bracket(b, c), a)
            + mat3_lie_bracket(mat3_lie_bracket(c, a), b)
        )
        return self.prove_matrix_identity(
            theorem_id=theorem_id,
            lhs=lhs,
            rhs=SymMat3.zero(),
            description="Universal so(3) Jacobi identity: [[A,B],C] + [[B,C],A] + [[C,A],B] == 0",
            proof_strategy="SO3_JACOBI_IDENTITY_PROVER",
        )

    def prove_so3_cubic_rodrigues_identity(
        self, theorem_id: str = "SO3-CUBIC-RODRIGUES-UNIVERSAL"
    ) -> MatrixLieProofCertificate:
        """Prove ``[w]_x^3 + (wx^2 + wy^2 + wz^2) * [w]_x == 0_3x3`` universally."""
        px, py, pz = QPoly.var("wx"), QPoly.var("wy"), QPoly.var("wz")
        w = SymMat3.hat(px, py, pz)
        norm_sq = px * px + py * py + pz * pz
        lhs = w.pow(3) + w.scale(norm_sq)
        return self.prove_matrix_identity(
            theorem_id=theorem_id,
            lhs=lhs,
            rhs=SymMat3.zero(),
            description="Universal cubic Rodrigues identity: [w]_x^3 + ||w||^2 [w]_x == 0",
            proof_strategy="SO3_CUBIC_RODRIGUES_PROVER",
        )

    def prove_so3_commutator_closure(
        self, theorem_id: str = "SO3-COMMUTATOR-CLOSURE-UNIVERSAL"
    ) -> MatrixLieProofCertificate:
        """Prove ``[[u]_x, [v]_x] == [u x v]_x`` universally."""
        u_hat = SymMat3.hat("ux", "uy", "uz")
        v_hat = SymMat3.hat("vx", "vy", "vz")
        cx, cy, cz = mat3_cross_vec(("ux", "uy", "uz"), ("vx", "vy", "vz"))
        return self.prove_matrix_identity(
            theorem_id=theorem_id,
            lhs=mat3_lie_bracket(u_hat, v_hat),
            rhs=SymMat3.hat(cx, cy, cz),
            description="Universal so(3) commutator closure: [[u]_x, [v]_x] == [u x v]_x",
            proof_strategy="NONCOMM_MAT3_LIE_BRACKET",
        )

    def prove_cayley_orthogonality(
        self, theorem_id: str = "SO3-CAYLEY-ORTHOGONALITY-Q(x)"
    ) -> dict[str, Any]:
        """Prove ``R(w)^T @ R(w) == I_3`` and ``det(R(w)) == 1`` over ``Q(wx, wy, wz)``."""
        r_mat = SymRatMat3.cayley("wx", "wy", "wz")
        ortho_cert = self.prove_matrix_identity(
            theorem_id=theorem_id,
            lhs=r_mat.transpose() @ r_mat,
            rhs=SymRatMat3.eye(),
            description="Exact Cayley rotation orthogonality R(w)^T @ R(w) == I_3 over Q(wx,wy,wz)",
            proof_strategy="CAYLEY_RAT_ORTHOGONALITY_PROVER",
        )
        det_r = r_mat.det()
        det_diff = det_r.cross_diff_poly(QRational.const(1))
        det_poles = [f"({_qpoly_to_python_expr_str(p)}) != 0" for p in r_mat.pole_factors()]
        det_cert = _make_rational_cert(
            theorem_id=f"{theorem_id}-DET",
            status="PROOF_CERTIFIED_UNIVERSAL" if det_diff.is_zero() else "REFUTED_NONZERO_CROSS_DIFF",
            variables=list(r_mat.variables()),
            precondition_expr=" and ".join(det_poles),
            pole_safety_guards=det_poles,
            lhs_expr="det(R_cayley(wx, wy, wz))",
            rhs_expr="1",
            canonical_cross_diff_poly=det_diff.canonical_str(),
            z3_used=False,
            z3_cross_verified=False,
            counterexample_witness=None,
            proof_strategy="CAYLEY_RAT_ORTHOGONALITY_PROVER",
        )
        return {
            "orthogonality_certificate": ortho_cert,
            "determinant_certificate": det_cert,
            "all_proved": (
                ortho_cert.status == "PROOF_CERTIFIED_UNIVERSAL"
                and det_cert.status == "PROOF_CERTIFIED_UNIVERSAL"
            ),
        }

    def prove_so3_canonical_identities(self) -> dict[str, Any]:
        """Prove the canonical quartet of universal ``so(3)`` / ``SO(3)`` matrix identities."""
        jacobi = self.prove_so3_jacobi_identity()
        rodrigues = self.prove_so3_cubic_rodrigues_identity()
        closure = self.prove_so3_commutator_closure()
        cayley = self.prove_cayley_orthogonality()
        all_proved = (
            jacobi.status == "PROOF_CERTIFIED_UNIVERSAL"
            and rodrigues.status == "PROOF_CERTIFIED_UNIVERSAL"
            and closure.status == "PROOF_CERTIFIED_UNIVERSAL"
            and bool(cayley["all_proved"])
        )
        return {
            "all_proved": all_proved,
            "jacobi": jacobi,
            "cubic_rodrigues": rodrigues,
            "commutator_closure": closure,
            "cayley_orthogonality": cayley["orthogonality_certificate"],
            "cayley_determinant": cayley["determinant_certificate"],
            "solver_backend": get_solver_backend_info(),
        }


# ==============================================================================
# 3. Ideal-Quotient Zero-Residual Canonicalizer, Classifier & Z3 Polyhedra
# ==============================================================================


def _primitive_qpoly(poly: QPoly) -> QPoly:
    """Clear denominators and divide by global integer GCD with positive leading term."""
    if poly.is_zero():
        return QPoly.zero()
    lcm_den = 1
    for coef in poly.terms.values():
        lcm_den = math.lcm(lcm_den, abs(int(coef.denominator)))
    scaled = {mon: int(coef.numerator) * (lcm_den // int(coef.denominator)) for mon, coef in poly.terms.items() if coef != 0}
    if not scaled:
        return QPoly.zero()
    g = 0
    for val in scaled.values():
        g = math.gcd(g, abs(val))
    g = max(1, g)
    reduced = {mon: val // g for mon, val in scaled.items()}
    lead_mon = sorted(reduced.keys(), key=lambda m: (-sum(e for _, e in m), m))[0]
    sign = -1 if reduced[lead_mon] < 0 else 1
    return QPoly({mon: Fraction(sign * val) for mon, val in reduced.items()})


def canonical_zero_residual_key(
    lhs_expr: str,
    rhs_expr: str,
    library: ConceptLibrary | None = None,
) -> tuple[str, QPoly, str]:
    """Canonicalize ``lhs_expr == rhs_expr`` by primitive zero-residual numerator ``P_LHS - P_RHS``."""
    verifier = ExactRationalFieldVerifier(library=library)
    lhs_q = verifier.to_qrational(lhs_expr)
    rhs_q = verifier.to_qrational(rhs_expr)
    diff_poly = lhs_q.cross_diff_poly(rhs_q)
    if diff_poly.is_zero():
        return "0", QPoly.zero(), "0"
    prim = _primitive_qpoly(diff_poly)
    return prim.canonical_str(), prim, _qpoly_to_python_expr_str(prim)


def classify_epistemic_relation(
    *,
    lhs_expr: str,
    rhs_expr: str,
    verified_on_data: bool = True,
    is_trajectory_integral: bool = False,
    library: ConceptLibrary | None = None,
    use_z3_cross_check: bool = False,
) -> dict[str, Any]:
    """Classify a verified relation into tautology, conserved trajectory integral, or empirical manifold."""
    verifier = ExactRationalFieldVerifier(library=library)
    lhs_q = verifier.to_qrational(lhs_expr)
    rhs_q = verifier.to_qrational(rhs_expr)
    all_poles: dict[str, QPoly] = {}
    for pf in (*lhs_q.pole_factors, *rhs_q.pole_factors):
        if not pf.is_constant() and not pf.is_zero():
            upf, _ = _qpoly_content_unit(pf)
            all_poles[upf.canonical_str()] = upf
    pole_guards = [f"({_qpoly_to_python_expr_str(p)}) != 0" for _, p in sorted(all_poles.items())]
    diff_poly = lhs_q.cross_diff_poly(rhs_q)
    vars_all = sorted(set(lhs_q.variables()) | set(rhs_q.variables()))

    z3_used = False
    z3_ok = False
    if use_z3_cross_check:
        z3_used, z3_ok = _z3_check_qpoly_zero(diff_poly, list(all_poles.values()))

    if diff_poly.is_zero():
        rel_class = "UNIVERSAL_ALGEBRAIC_TAUTOLOGY"
        prim_str = "0"
        prim_py = "0"
        free_witness: dict[str, str] | None = None
    else:
        prim = _primitive_qpoly(diff_poly)
        prim_str = prim.canonical_str()
        prim_py = _qpoly_to_python_expr_str(prim)
        if verified_on_data and is_trajectory_integral:
            rel_class = "CONSERVED_TRAJECTORY_INTEGRAL"
        elif verified_on_data:
            rel_class = "EMPIRICAL_MANIFOLD_CONSTRAINT"
        else:
            rel_class = "REFUTED_WITH_COUNTEREXAMPLE"
        free_witness = None
        if use_z3_cross_check and _z3_mod is not None:
            free_witness = _z3_find_counterexample_witness(diff_poly, list(all_poles.values()), vars_all)
            if free_witness is not None:
                z3_used = True
        if free_witness is None:
            free_witness = _search_rational_witness(diff_poly, list(all_poles.values()), vars_all)

    out = {
        "epistemic_relation_class": rel_class,
        "canonical_residual_poly": prim_str,
        "canonical_residual_python": prim_py,
        "pole_safety_guards": pole_guards,
        "variables": vars_all,
        "z3_used": bool(z3_used),
        "z3_cross_verified": bool(z3_used and (z3_ok if diff_poly.is_zero() else not z3_ok)),
        "free_variable_witness": free_witness,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def verify_polyhedral_feasibility_z3(
    inequality_exprs: Sequence[str],
    variables: Sequence[str],
) -> dict[str, Any]:
    """Check feasibility of nonlinear/polyhedral constraints via Z3 (with grid fallback)."""
    ops_order = ("<=", ">=", "==", "!=", "<", ">")
    parsed_constraints: list[tuple[str, QPoly, QPoly]] = []
    verifier = ExactRationalFieldVerifier()
    all_vars = {str(v) for v in variables if str(v).strip()}
    for raw in inequality_exprs:
        text = str(raw).strip()
        found_op = None
        for op in ops_order:
            if op in text:
                lhs_s, rhs_s = text.split(op, 1)
                found_op = op
                lq = verifier.to_qrational(lhs_s.strip())
                rq = verifier.to_qrational(rhs_s.strip())
                if not lq.den.is_constant() or not rq.den.is_constant():
                    # Cross-multiply into polynomial residual (requires positive denom if inequality)
                    parsed_constraints.append((op, lq.cross_diff_poly(rq), QPoly.zero()))
                else:
                    parsed_constraints.append((op, lq.num, rq.num))
                all_vars.update(lq.variables())
                all_vars.update(rq.variables())
                break
        if found_op is None:
            raise ValueError(f"Unsupported constraint syntax (missing comparison op): {raw!r}")

    sorted_vars = sorted(all_vars)
    if _z3_mod is not None:
        try:
            zvars = {v: _z3_mod.Real(v) for v in sorted_vars}
            solver = _z3_mod.Solver()
            solver.set("timeout", 2000)
            for op, lp, rp in parsed_constraints:
                zl = _qpoly_to_z3_expr(lp, zvars)
                zr = _qpoly_to_z3_expr(rp, zvars)
                if op == "<=":
                    solver.add(zl <= zr)
                elif op == ">=":
                    solver.add(zl >= zr)
                elif op == "<":
                    solver.add(zl < zr)
                elif op == ">":
                    solver.add(zl > zr)
                elif op == "==":
                    solver.add(zl == zr)
                elif op == "!=":
                    solver.add(zl != zr)
            res = solver.check()
            if res == _z3_mod.sat:
                model = solver.model()
                witness = {v: _z3_model_val_to_str(model.eval(zvars[v], model_completion=True)) for v in sorted_vars}
                return {
                    "ok": True,
                    "backend": "z3_smt",
                    "status": "SAT",
                    "feasible": True,
                    "witness": witness,
                    "constraint_count": len(parsed_constraints),
                }
            if res == _z3_mod.unsat:
                return {
                    "ok": True,
                    "backend": "z3_smt",
                    "status": "UNSAT",
                    "feasible": False,
                    "witness": None,
                    "constraint_count": len(parsed_constraints),
                }
        except Exception:
            pass

    # Pure-Python deterministic grid fallback
    grid = (0, 1, -1, 2, -2, 3, -3)
    if len(sorted_vars) <= 4:
        for pt in itertools.product(grid, repeat=len(sorted_vars)):
            env = {v: Fraction(val) for v, val in zip(sorted_vars, pt)}
            ok_all = True
            for op, lp, rp in parsed_constraints:
                lv = lp.eval_exact(env)
                rv = rp.eval_exact(env)
                if not (
                    (op == "<=" and lv <= rv)
                    or (op == ">=" and lv >= rv)
                    or (op == "<" and lv < rv)
                    or (op == ">" and lv > rv)
                    or (op == "==" and lv == rv)
                    or (op == "!=" and lv != rv)
                ):
                    ok_all = False
                    break
            if ok_all:
                return {
                    "ok": True,
                    "backend": "pure_python_grid",
                    "status": "SAT",
                    "feasible": True,
                    "witness": {v: _frac_to_str(val) for v, val in env.items()},
                    "constraint_count": len(parsed_constraints),
                }
    return {
        "ok": True,
        "backend": "pure_python_grid",
        "status": "UNKNOWN",
        "feasible": None,
        "witness": None,
        "constraint_count": len(parsed_constraints),
    }


__all__ = [
    "ExactRationalFieldVerifier",
    "MatrixLieProofCertificate",
    "MatrixLieProofVerifier",
    "QRational",
    "RATIONAL_MATRIX_COMBINATORS",
    "RationalProofCertificate",
    "SymMat3",
    "SymRatMat3",
    "canonical_zero_residual_key",
    "classify_epistemic_relation",
    "get_solver_backend_info",
    "mat3_cross_vec",
    "mat3_hat",
    "mat3_lie_bracket",
    "verify_polyhedral_feasibility_z3",
]

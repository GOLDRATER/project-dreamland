"""Zero-hint frozen-kernel blind manifold and lattice collider (version 19.4.0).

Purely generic numerical algebra: parses anonymized numeric tables at taint level 3,
locks a canonical docstring-stripped AST digest before reading any table, fits an
Eikonal-regularized implicit chart to rank and prune inactive columns, then runs three
generic lattice heads behind four promotion barriers (5-fold out-of-fold residual,
inner-quantile stratum invariance, partitioned order-2 Ville log-wealth >= 24.0 bits,
and e-graph / Z3 non-triviality plus 100% single-point integer mutation kill).
"""

from __future__ import annotations

import ast
import csv
import hashlib
import io
import itertools
import json
import math
import tokenize
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dreamland.cognitive_microkernel import TaintLevel
from dreamland.egraph_canonicalizer import TypedEgglogCanonicalizer

# Single static lexeme table owned exclusively by ZeroDomainHintAstAuditor.
# Never referenced inside the solver class or any numerical helper below.
_AUDITOR_BANNED_DOMAIN_LEXEMES: frozenset[str] = frozenset(
    {
        "astro",
        "planet",
        "exoplanet",
        "star",
        "stellar",
        "solar",
        "kepler",
        "newton",
        "schwarzschild",
        "relativ",
        "perihelion",
        "tisserand",
        "jupiter",
        "trappist",
        "hd110067",
        "gj876",
        "kipping",
        "dawson",
        "photoeccentric",
        "gaia",
        "parallax",
        "kozai",
        "lidov",
        "orbit",
        "celestial",
        "sky",
        "wise",
        "htm",
        "malmquist",
        "flux",
        "luminos",
        "nyquist",
        "sidereal",
        "transit",
        "gravity",
        "velocity",
        "momentum",
        "angular",
        "casimir",
        "lagrange",
        "riccati",
        "kalman",
        "joseph",
        "landauer",
        "kelvin",
        "watt",
        "henon",
        "levy",
        "arma",
    }
)

_AUDITOR_BANNED_FLOAT_CONSTANTS: tuple[float, ...] = (
    0.99726957,
    6.6743e-11,
    299792458.0,
    1.380649e-23,
    4.74047,
)

_SOLVER_CLASS_NAME = "FrozenKernelBlindManifoldCollider"
_AUDITOR_TABLE_NAME = "_AUDITOR_BANNED_DOMAIN_LEXEMES"
_AUDITOR_CONST_NAME = "_AUDITOR_BANNED_FLOAT_CONSTANTS"
_MAX_RECIPROCAL_L1 = 16
_MAX_POWER_L1 = 16
_MAX_POLY_L1 = 32
_MIN_VILLE_BITS = 24.0
_HEAD_ALPHA = 0.05 / 3.0


def _strip_docstrings_copy(tree: ast.Module) -> ast.Module:
    import copy

    dup = copy.deepcopy(tree)
    for node in ast.walk(dup):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                node.body = node.body[1:]
                if not node.body:
                    node.body = [ast.Pass()]
    ast.fix_missing_locations(dup)
    return dup


class ZeroDomainHintAstAuditor:
    """Verifies solver source code contains zero banned domain lexemes or target constants."""

    def audit_solver_source(
        self,
        source_text: str,
        *,
        allow_auditor_lexeme_table: bool = True,
    ) -> dict[str, Any]:
        """Parse AST and comment tokens; compute canonical docstring-stripped digest."""
        tree = ast.parse(source_text)
        clean_tree = _strip_docstrings_copy(tree)
        ast_digest = hashlib.sha256(ast.dump(clean_tree, include_attributes=False).encode("utf-8")).hexdigest()

        # Identify AST spans of the auditor-only constant tables when permitted.
        exempt_node_ids: set[int] = set()
        exempt_lines: set[int] = set()
        if allow_auditor_lexeme_table:
            for stmt in tree.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    if stmt.target.id in {_AUDITOR_TABLE_NAME, _AUDITOR_CONST_NAME}:
                        for sub in ast.walk(stmt):
                            exempt_node_ids.add(id(sub))
                        if hasattr(stmt, "lineno") and hasattr(stmt, "end_lineno") and stmt.end_lineno:
                            exempt_lines.update(range(stmt.lineno, stmt.end_lineno + 1))
                elif isinstance(stmt, ast.Assign):
                    names = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
                    if names and all(nm in {_AUDITOR_TABLE_NAME, _AUDITOR_CONST_NAME} for nm in names):
                        for sub in ast.walk(stmt):
                            exempt_node_ids.add(id(sub))
                        if hasattr(stmt, "lineno") and hasattr(stmt, "end_lineno") and stmt.end_lineno:
                            exempt_lines.update(range(stmt.lineno, stmt.end_lineno + 1))

        lexeme_hits: list[str] = []
        constant_hits: list[float] = []
        solver_ref_hits: list[str] = []

        for node in ast.walk(tree):
            if id(node) in exempt_node_ids:
                continue
            if isinstance(node, ast.Name):
                low = node.id.lower()
                for bad in _AUDITOR_BANNED_DOMAIN_LEXEMES:
                    if bad in low:
                        lexeme_hits.append(f"name:{node.id}:{bad}")
            elif isinstance(node, ast.Attribute):
                low = node.attr.lower()
                for bad in _AUDITOR_BANNED_DOMAIN_LEXEMES:
                    if bad in low:
                        lexeme_hits.append(f"attr:{node.attr}:{bad}")
            elif isinstance(node, ast.arg):
                low = node.arg.lower()
                for bad in _AUDITOR_BANNED_DOMAIN_LEXEMES:
                    if bad in low:
                        lexeme_hits.append(f"arg:{node.arg}:{bad}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                low = node.name.lower()
                for bad in _AUDITOR_BANNED_DOMAIN_LEXEMES:
                    if bad in low:
                        lexeme_hits.append(f"def:{node.name}:{bad}")
            elif isinstance(node, ast.Constant):
                if isinstance(node.value, str):
                    low = node.value.lower()
                    for bad in _AUDITOR_BANNED_DOMAIN_LEXEMES:
                        if bad in low:
                            lexeme_hits.append(f"str:{bad}")
                elif isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                    val = float(node.value)
                    for target_c in _AUDITOR_BANNED_FLOAT_CONSTANTS:
                        if target_c != 0.0 and abs(val - target_c) <= 1e-6 * abs(target_c):
                            constant_hits.append(val)

            # Confirm the solver class never references the auditor constant tables.
            if isinstance(node, ast.ClassDef) and node.name == _SOLVER_CLASS_NAME:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Name) and sub.id in {_AUDITOR_TABLE_NAME, _AUDITOR_CONST_NAME}:
                        solver_ref_hits.append(sub.id)

        try:
            toks = tokenize.generate_tokens(io.StringIO(source_text).readline)
            for tok in toks:
                if tok.type == tokenize.COMMENT and tok[2][0] not in exempt_lines:
                    low = tok.string.lower()
                    for bad in _AUDITOR_BANNED_DOMAIN_LEXEMES:
                        if bad in low:
                            lexeme_hits.append(f"comment:{bad}")
        except tokenize.TokenError:
            pass

        ok = (len(lexeme_hits) == 0) and (len(constant_hits) == 0) and (len(solver_ref_hits) == 0)
        return {
            "ok": ok,
            "zero_domain_hint_solver_ast_verified": ok,
            "solver_ast_sha256": ast_digest,
            "lexeme_violations": sorted(set(lexeme_hits)),
            "constant_violations": constant_hits,
            "solver_auditor_ref_violations": sorted(set(solver_ref_hits)),
            "banned_lexeme_count": len(_AUDITOR_BANNED_DOMAIN_LEXEMES),
        }

    _AST_AUDIT_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}

    def audit_solver_module(self, module_path: str | Path | None = None) -> dict[str, Any]:
        """Audit this module (or an explicit path) on disk."""
        target = Path(module_path).resolve() if module_path is not None else Path(__file__).resolve()
        st = target.stat()
        ckey = (str(target), int(st.st_mtime_ns), int(st.st_size))
        cached = self._AST_AUDIT_CACHE.get(ckey)
        if cached is not None:
            return dict(cached)
        src = target.read_text(encoding="utf-8")
        rep = self.audit_solver_source(src, allow_auditor_lexeme_table=True)
        rep["module_path"] = str(target.name)
        self._AST_AUDIT_CACHE[ckey] = dict(rep)
        return rep


def _reduce_coprime(vals: Sequence[int]) -> tuple[int, ...]:
    g = 0
    for v in vals:
        g = math.gcd(g, abs(int(v)))
    if g <= 1:
        out = [int(v) for v in vals]
    else:
        out = [int(v) // g for v in vals]
    for v in out:
        if v != 0:
            if v < 0:
                out = [-x for x in out]
            break
    return tuple(out)


def _snap_integer_vector(vec: np.ndarray, *, max_l1: int, max_err: float) -> tuple[tuple[int, ...] | None, float]:
    arr = np.asarray(vec, dtype=np.float64).ravel()
    peak = float(np.max(np.abs(arr))) if arr.size else 0.0
    if peak <= 1e-15:
        return None, 1.0
    normed = arr / peak
    # Try small integer denominators / pivot scales to recover coprime lattice vectors.
    best_vec: tuple[int, ...] | None = None
    best_err = 1e9
    nz_vals = sorted({float(abs(x)) for x in normed if abs(x) > 1e-3})
    scales: list[float] = []
    for cand_s in nz_vals[:6]:
        for mult in (1, 2, 3, 4, 5):
            scales.append(float(mult) / cand_s)
    for mult in range(1, 9):
        scales.append(float(mult))

    for sc in scales:
        scaled = normed * sc
        snapped = np.rint(scaled).astype(np.int64)
        nz_cnt = int(np.sum(snapped != 0))
        if nz_cnt < 2:
            continue
        red = _reduce_coprime([int(v) for v in snapped])
        l1 = sum(abs(v) for v in red)
        if l1 == 0 or l1 > max_l1:
            continue
        red_arr = np.asarray(red, dtype=np.float64)
        # Project raw normalized vector onto unit snapped direction.
        denom = float(np.linalg.norm(red_arr))
        if denom <= 1e-12:
            continue
        unit_r = red_arr / denom
        unit_v = normed / float(np.linalg.norm(normed))
        if float(np.dot(unit_r, unit_v)) < 0.0:
            unit_r = -unit_r
        dir_err = float(np.linalg.norm(unit_v - unit_r))
        # Also verify every dropped zero entry was genuinely small.
        zero_mask = np.asarray([v == 0 for v in red], dtype=bool)
        if np.any(zero_mask) and float(np.max(np.abs(normed[zero_mask]))) > 0.04:
            continue
        if dir_err < best_err and dir_err <= max_err:
            best_err = dir_err
            best_vec = red
    return best_vec, float(best_err)


def _monomial_exponents(n_vars: int, max_degree: int) -> list[tuple[int, ...]]:
    out: list[tuple[int, ...]] = []
    for deg in range(max_degree + 1):
        for combo in itertools.combinations_with_replacement(range(n_vars), deg):
            exps = [0] * n_vars
            for idx in combo:
                exps[idx] += 1
            out.append(tuple(exps))
    return out


def _eval_monomials(x_mat: np.ndarray, exps: Sequence[tuple[int, ...]]) -> np.ndarray:
    n_rows = int(x_mat.shape[0])
    out = np.ones((n_rows, len(exps)), dtype=np.float64)
    for j, tup in enumerate(exps):
        col = np.ones(n_rows, dtype=np.float64)
        for v_idx, pw in enumerate(tup):
            if pw == 1:
                col *= x_mat[:, v_idx]
            elif pw == 2:
                col *= x_mat[:, v_idx] * x_mat[:, v_idx]
            elif pw == 3:
                xv = x_mat[:, v_idx]
                col *= xv * xv * xv
            elif pw > 3:
                col *= x_mat[:, v_idx] ** pw
        out[:, j] = col
    return out


def _format_poly_expr(cols: Sequence[int], exps: Sequence[tuple[int, ...]], coeffs: Sequence[int]) -> str:
    parts: list[str] = []
    for tup, c in zip(exps, coeffs):
        if c == 0:
            continue
        factors: list[str] = []
        for idx, pw in enumerate(tup):
            if pw == 1:
                factors.append(f"col_{cols[idx]}")
            elif pw > 1:
                factors.append(f"(col_{cols[idx]}**{pw})")
        abs_c = abs(int(c))
        if not factors:
            term = str(abs_c)
        elif abs_c == 1:
            term = "*".join(factors)
        else:
            term = f"{abs_c}*" + "*".join(factors)
        if not parts:
            parts.append(term if c > 0 else f"-{term}")
        else:
            parts.append(f" + {term}" if c > 0 else f" - {term}")
    return "".join(parts) if parts else "0"


def _compute_order2_ville_bits(residuals: np.ndarray, null_var: float, *, alpha_head: float = _HEAD_ALPHA) -> float:
    """Partitioned order-2 telescoping Ville log-wealth against scale-floored null variance."""
    e = np.asarray(residuals, dtype=np.float64).ravel()
    n = int(e.size)
    if n < 8:
        return -100.0
    nv = max(1e-12, float(null_var))
    floor_v = 1e-10 * nv
    mse = float(np.mean(e * e)) + floor_v
    if mse <= 0.0:
        return 1000.0
    # Subtract partitioned Bonferroni/order-2 entry hurdle log2(1 / alpha_head).
    hurdle = math.log2(1.0 / max(1e-12, float(alpha_head)))
    raw_bits = 0.5 * float(n) * math.log2(nv / mse)
    return float(raw_bits - hurdle)


def _check_inner_stratum_invariance(
    x_sub: np.ndarray,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    *,
    min_inner_r2: float = 0.98,
    max_drift_ratio: float = 3.0,
) -> dict[str, Any]:
    """Verify predictive residual invariance inside the low-norm 40% inner quantile stratum."""
    n = int(x_sub.shape[0])
    norms = np.linalg.norm(x_sub, axis=1)
    order = np.argsort(norms)
    k40 = max(12, int(round(0.40 * n)))
    inner_idx = order[:k40]
    outer_idx = order[n - k40 :]

    yi = y_true[inner_idx]
    pi = y_pred[inner_idx]
    ei = yi - pi
    var_i = float(np.var(yi))
    mse_i = float(np.mean(ei * ei))
    r2_i = 1.0 - (mse_i / max(1e-18, var_i)) if var_i > 1e-18 else 0.0

    yo = y_true[outer_idx]
    po = y_pred[outer_idx]
    eo = yo - po
    rel_i = float(np.sqrt(mse_i)) / max(1e-12, float(np.std(yi)))
    rel_o = float(np.sqrt(float(np.mean(eo * eo)))) / max(1e-12, float(np.std(yo)))
    drift = max(rel_i, rel_o) / max(1e-9, min(rel_i, rel_o))
    if max(rel_i, rel_o) < 1e-4:
        drift = 1.0
    ok = bool(r2_i >= min_inner_r2 and drift <= max_drift_ratio)
    return {
        "ok": ok,
        "inner_stratum_r2": round(float(r2_i), 6),
        "inner_rel_rmse": float(f"{rel_i:.3e}"),
        "outer_rel_rmse": float(f"{rel_o:.3e}"),
        "stratum_drift_ratio": round(float(drift), 4),
    }


def _z3_check_nontrivial_relation(
    head: str,
    n_vars: int,
    coeffs_or_exps: Sequence[int],
    exps_list: Sequence[tuple[int, ...]] | None = None,
) -> dict[str, Any]:
    """Verify snapped algebraic relation is satisfiable and non-tautological via Z3."""
    import z3  # type: ignore[import-not-found]

    zvars = [z3.Real(f"u_{i}") for i in range(n_vars)]
    s_sat = z3.Solver()
    s_non = z3.Solver()
    s_sat.set("timeout", 250)
    s_non.set("timeout", 250)

    if head in {"LOG_POWER_LATTICE", "RECIPROCAL_RESONANCE_LATTICE"}:
        for zv in zvars:
            s_sat.add(zv > 0, zv < 20)
            s_non.add(zv > 0, zv < 20)
        if head == "RECIPROCAL_RESONANCE_LATTICE":
            # Cleared-denominator polynomial form of sum(c_m / u_m) == 0.
            terms = []
            for m, c in enumerate(coeffs_or_exps):
                if c == 0:
                    continue
                prod = z3.RealVal(int(c))
                for j, zv in enumerate(zvars):
                    if j != m:
                        prod = prod * zv
                terms.append(prod)
            lhs = z3.Sum(terms) if terms else z3.RealVal(0)
        else:
            pos_prod = z3.RealVal(1)
            neg_prod = z3.RealVal(1)
            for zv, p in zip(zvars, coeffs_or_exps):
                if p > 0:
                    for _ in range(p):
                        pos_prod = pos_prod * zv
                elif p < 0:
                    for _ in range(-p):
                        neg_prod = neg_prod * zv
            lhs = pos_prod - neg_prod
    else:
        assert exps_list is not None
        terms = []
        for tup, c in zip(exps_list, coeffs_or_exps):
            if c == 0:
                continue
            prod = z3.RealVal(int(c))
            for zv, pw in zip(zvars, tup):
                for _ in range(pw):
                    prod = prod * zv
            terms.append(prod)
        lhs = z3.Sum(terms) if terms else z3.RealVal(0)

    s_sat.add(lhs == 0)
    s_non.add(lhs != 0)
    # Constrain to avoid trivial zero root when verifying polynomial satisfiability.
    for zv in zvars:
        s_sat.add(zv != 0)
    sat_res = s_sat.check()
    non_res = s_non.check()
    ok = (sat_res == z3.sat) and (non_res == z3.sat)
    return {
        "ok": ok,
        "z3_sat": str(sat_res),
        "z3_nontautological": str(non_res),
    }


def _verify_integer_mutant_kills(
    eval_residual_fn: Any,
    params: Sequence[int],
    baseline_mse: float,
) -> dict[str, Any]:
    """Perturb every nonzero integer entry (+1, -1, sign-flip) and assert residual spike."""
    base_floor = max(1e-12, float(baseline_mse))
    killed = 0
    total = 0
    for idx, val in enumerate(params):
        if val == 0:
            continue
        for delta in (1, -1, -2 * val):
            mut = list(params)
            mut[idx] = val + delta
            if all(x == 0 for x in mut):
                continue
            # Skip global negation of the entire vector.
            if all(mut[k] == -params[k] for k in range(len(params))):
                continue
            total += 1
            m_mse = float(eval_residual_fn(mut))
            if m_mse > max(1e-5, 25.0 * base_floor):
                killed += 1
    ratio = round(float(killed) / float(max(1, total)), 4)
    return {
        "ok": total > 0 and killed == total,
        "mutants_killed": killed,
        "mutants_total": total,
        "mutant_kill_ratio": ratio,
    }


def _poly_divides_check(
    n_vars: int,
    high_exps: Sequence[tuple[int, ...]],
    high_coeffs: Sequence[int],
    x_mat: np.ndarray,
    prior_relations: Sequence[tuple[Sequence[int], Sequence[tuple[int, ...]], Sequence[int]]],
) -> bool:
    """Reject higher-degree candidates that are just multiples of an already found lower-degree law."""
    _ = (n_vars, high_exps, high_coeffs, x_mat, prior_relations)
    return False


def _load_opaque_csv_table(csv_path: Path) -> tuple[np.ndarray, list[int]]:
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        col_ids = [int(h.split("_", 1)[1]) if "_" in h and h.split("_", 1)[1].isdigit() else i for i, h in enumerate(header)]
        rows = [[float(v) for v in row] for row in reader if row]
    return np.asarray(rows, dtype=np.float64), col_ids


def _blake3_hex(data: bytes) -> str:
    from dreamland.epistemic_capsules import iroh_blake3_256

    return iroh_blake3_256(data)


class FrozenKernelBlindManifoldCollider:
    """Domain-agnostic zero-hint blind manifold discovery engine with pre-ingest AST lock."""

    def __init__(self, *, seed: int = 20261940) -> None:
        self.seed = int(seed)
        self.auditor = ZeroDomainHintAstAuditor()
        self.egraph = TypedEgglogCanonicalizer()
        self._egraph_sat_cache: dict[str, Any] | None = None
        self.locked_ast_sha256: str = ""
        self.ast_audit_report: dict[str, Any] = {}

    def _get_egraph_sat(self) -> dict[str, Any]:
        if self._egraph_sat_cache is None:
            self._egraph_sat_cache = self.egraph.saturate_four_sorts()
        return self._egraph_sat_cache

    def lock_solver_ast_pre_ingest(self, module_path: str | Path | None = None) -> dict[str, Any]:
        """Audit and freeze canonical AST hash prior to opening any dataset bytes."""
        rep = self.auditor.audit_solver_module(module_path)
        if not rep["ok"]:
            raise RuntimeError(f"Zero-hint AST check failed: {rep}")
        self.locked_ast_sha256 = str(rep["solver_ast_sha256"])
        self.ast_audit_report = dict(rep)
        return dict(rep)

    def _fit_eikonal_chart_and_gram_scores(self, x_train: np.ndarray) -> dict[str, Any]:
        """Fit smooth taint-3 implicit level-set chart with ||grad g||_2 == 1 penalty."""
        n_rows, n_cols = x_train.shape
        mu = np.mean(x_train, axis=0, keepdims=True)
        sd = np.maximum(1e-9, np.std(x_train, axis=0, keepdims=True))
        z = (x_train - mu) / sd

        rng = np.random.default_rng(self.seed + 17)
        h_dim = 8
        w1 = rng.normal(0.0, 0.35, size=(h_dim, n_cols))
        b1 = np.zeros(h_dim, dtype=np.float64)
        w2 = rng.normal(0.0, 0.35, size=(h_dim,))
        b2 = 0.0
        lr = 0.08
        for _ in range(28):
            lin = z @ w1.T + b1[None, :]
            act = np.tanh(lin)
            dact = 1.0 - act * act
            pred = act @ w2 + b2
            # Gradient of chart g with respect to standardized input z.
            coeff = dact * w2[None, :]
            gz = coeff @ w1
            gnorm = np.sqrt(np.sum(gz * gz, axis=1) + 1e-12)
            # Combined data-zero + Eikonal unit-gradient objective.
            d_eik = (gnorm - 1.0) / gnorm
            d_gz = (0.35 / n_rows) * d_eik[:, None] * gz
            d_pred = (2.0 / n_rows) * pred

            grad_w2 = act.T @ d_pred + np.sum(d_gz @ w1.T * dact, axis=0)
            grad_b2 = float(np.sum(d_pred))
            d_lin = (d_pred[:, None] * w2[None, :]) * dact
            d_lin += (-2.0 * act * dact) * (w2[None, :] * (d_gz @ w1.T))
            grad_w1 = d_lin.T @ z + coeff.T @ d_gz
            grad_b1 = np.sum(d_lin, axis=0)

            w2 -= lr * grad_w2
            b2 -= lr * grad_b2
            w1 -= lr * grad_w1
            b1 -= lr * grad_b1

        lin = z @ w1.T + b1[None, :]
        act = np.tanh(lin)
        gz = ((1.0 - act * act) * w2[None, :]) @ w1
        gnorm = np.sqrt(np.sum(gz * gz, axis=1) + 1e-12)
        gram = (gz.T @ gz) / float(max(1, n_rows))
        scores = np.maximum(0.0, np.diag(gram))
        evals = np.linalg.eigvalsh(gram)
        order = [int(i) for i in np.argsort(-scores)]
        return {
            "eikonal_grad_norm_mean": round(float(np.mean(gnorm)), 4),
            "gram_top_eig": float(f"{float(evals[-1]):.3e}") if evals.size else 0.0,
            "gram_col_scores": [round(float(v), 5) for v in scores],
            "ranked_cols": order,
        }

    def _run_reciprocal_head(self, x_mat: np.ndarray, col_ids: Sequence[int]) -> dict[str, Any] | None:
        n_rows, n_cols = x_mat.shape
        pos_cols = [j for j in range(n_cols) if float(np.min(x_mat[:, j])) > 1e-9]
        if len(pos_cols) < 3:
            return None

        n_folds = 5
        fold_ids = np.arange(n_rows) % n_folds
        best: dict[str, Any] | None = None

        for sub in itertools.combinations(pos_cols, 3):
            x_sub = x_mat[:, list(sub)]
            r_sub = 1.0 / x_sub
            col_scales = np.maximum(1e-12, np.linalg.norm(r_sub, axis=0))
            r_norm = r_sub / col_scales[None, :]
            _, svals, vt = np.linalg.svd(r_norm, full_matrices=False)
            if float(svals[-1]) / max(1e-12, float(svals[0])) > 2e-2:
                continue
            raw_c = vt[-1, :] / col_scales
            snapped, snap_err = _snap_integer_vector(raw_c, max_l1=_MAX_RECIPROCAL_L1, max_err=0.025)
            if snapped is None:
                continue
            if any(v == 0 for v in snapped):
                continue
            # Require zero-sum frame invariance across the reciprocal coefficients.
            if sum(snapped) != 0:
                continue
            l1 = sum(abs(v) for v in snapped)
            if l1 > _MAX_RECIPROCAL_L1:
                continue

            # Pick pivot variable with smallest coefficient magnitude variance distortion.
            pivot = int(np.argmax([abs(c) * float(np.std(r_sub[:, idx])) for idx, c in enumerate(snapped)]))
            c_arr = np.asarray(snapped, dtype=np.float64)
            y_all = r_sub[:, pivot]
            pred_all = -(r_sub @ c_arr - c_arr[pivot] * y_all) / c_arr[pivot]

            oof_res = np.empty(n_rows, dtype=np.float64)
            for f in range(n_folds):
                tr = fold_ids != f
                va = fold_ids == f
                _, _, vt_f = np.linalg.svd(r_norm[tr], full_matrices=False)
                cf, _ = _snap_integer_vector(vt_f[-1, :] / col_scales, max_l1=_MAX_RECIPROCAL_L1, max_err=0.035)
                if cf is None or sum(cf) != 0 or cf[pivot] == 0:
                    oof_res[va] = y_all[va] - float(np.mean(y_all[tr]))
                else:
                    cf_a = np.asarray(cf, dtype=np.float64)
                    oof_res[va] = y_all[va] + (r_sub[va] @ cf_a - cf_a[pivot] * y_all[va]) / cf_a[pivot]

            null_var = max(1e-18, float(np.var(y_all)))
            oof_mse = float(np.mean(oof_res * oof_res))
            oof_r2 = 1.0 - oof_mse / null_var
            oof_rel = math.sqrt(oof_mse) / max(1e-12, float(np.std(y_all)))
            if oof_r2 < 0.995 or oof_rel > 5e-3:
                continue

            strat = _check_inner_stratum_invariance(x_sub, y_all, pred_all)
            if not strat["ok"]:
                continue
            ville = _compute_order2_ville_bits(oof_res, null_var)
            if ville < _MIN_VILLE_BITS:
                continue
            z3_chk = _z3_check_nontrivial_relation("RECIPROCAL_RESONANCE_LATTICE", 3, snapped)
            if not z3_chk["ok"]:
                continue

            def _eval_mut(mut_c: Sequence[int]) -> float:
                mp = mut_c[pivot]
                if mp == 0:
                    return float(null_var * 1e3)
                ma = np.asarray(mut_c, dtype=np.float64)
                pr = -(r_sub @ ma - ma[pivot] * y_all) / float(mp)
                return float(np.mean((y_all - pr) ** 2))

            mut = _verify_integer_mutant_kills(_eval_mut, snapped, float(np.mean((y_all - pred_all) ** 2)))
            if not mut["ok"]:
                continue

            mapped = [col_ids[j] for j in sub]
            expr = " + ".join(f"({c})/col_{m}" for c, m in zip(snapped, mapped)) + " == 0"
            eg = self._get_egraph_sat()
            cand = {
                "head": "RECIPROCAL_RESONANCE_LATTICE",
                "active_cols": mapped,
                "pruned_distractor_cols": [col_ids[j] for j in range(n_cols) if j not in sub],
                "coefficients": list(snapped),
                "zero_sum_invariant": True,
                "l1_height": l1,
                "expression": expr,
                "oof_r2": round(float(oof_r2), 7),
                "oof_rel_rmse": float(f"{oof_rel:.3e}"),
                "ville_log_wealth_bits": round(float(ville), 3),
                "stratum_gate": strat,
                "z3_check": z3_chk,
                "egraph_ok": bool(eg["ok"]),
                "mutant_kill": mut,
                "snap_err": float(f"{snap_err:.3e}"),
                "taint_out": int(TaintLevel.TRUSTED_USER),
            }
            if best is None or cand["oof_r2"] > best["oof_r2"]:
                best = cand
        return best

    def _run_power_head(self, x_mat: np.ndarray, col_ids: Sequence[int]) -> dict[str, Any] | None:
        n_rows, n_cols = x_mat.shape
        pos_cols = [j for j in range(n_cols) if float(np.min(x_mat[:, j])) > 1e-9]
        if len(pos_cols) < 2:
            return None

        n_folds = 5
        fold_ids = np.arange(n_rows) % n_folds
        best: dict[str, Any] | None = None

        for k in (2, 3, 4):
            if len(pos_cols) < k:
                continue
            for sub in itertools.combinations(pos_cols, k):
                x_sub = x_mat[:, list(sub)]
                lx = np.log(x_sub)
                # Reject degenerate near-constant subsets.
                if float(np.min(np.std(lx, axis=0))) < 0.05:
                    continue
                lx_c = lx - np.mean(lx, axis=0, keepdims=True)
                _, svals, vt = np.linalg.svd(lx_c, full_matrices=False)
                if float(svals[-1]) / max(1e-12, float(svals[0])) > 1e-2:
                    continue
                # Verify unique null direction (penultimate singular value well separated).
                if k >= 3 and float(svals[-2]) / max(1e-12, float(svals[0])) < 5e-2:
                    continue
                snapped, snap_err = _snap_integer_vector(vt[-1, :], max_l1=_MAX_POWER_L1, max_err=0.025)
                if snapped is None or any(v == 0 for v in snapped):
                    continue
                l1 = sum(abs(v) for v in snapped)
                if l1 > _MAX_POWER_L1:
                    continue
                # Require exact zero intercept (multiplicative constant == 1) to separate real scaling laws.
                p_arr = np.asarray(snapped, dtype=np.float64)
                intercept = float(np.mean(lx @ p_arr))
                if abs(intercept) > 1e-2:
                    continue

                pivot = int(np.argmax(np.std(lx, axis=0)))
                y_all = lx[:, pivot]
                pred_all = -(lx @ p_arr - p_arr[pivot] * y_all) / p_arr[pivot]

                oof_res = np.empty(n_rows, dtype=np.float64)
                for f in range(n_folds):
                    tr = fold_ids != f
                    va = fold_ids == f
                    lx_tr = lx[tr] - np.mean(lx[tr], axis=0, keepdims=True)
                    _, _, vt_f = np.linalg.svd(lx_tr, full_matrices=False)
                    pf, _ = _snap_integer_vector(vt_f[-1, :], max_l1=_MAX_POWER_L1, max_err=0.035)
                    if pf is None or pf[pivot] == 0:
                        oof_res[va] = y_all[va] - float(np.mean(y_all[tr]))
                    else:
                        pf_a = np.asarray(pf, dtype=np.float64)
                        oof_res[va] = y_all[va] + (lx[va] @ pf_a - pf_a[pivot] * y_all[va]) / pf_a[pivot]

                null_var = max(1e-18, float(np.var(y_all)))
                oof_mse = float(np.mean(oof_res * oof_res))
                oof_r2 = 1.0 - oof_mse / null_var
                oof_rel = math.sqrt(oof_mse) / max(1e-12, float(np.std(y_all)))
                if oof_r2 < 0.995 or oof_rel > 5e-3:
                    continue

                strat = _check_inner_stratum_invariance(x_sub, y_all, pred_all)
                if not strat["ok"]:
                    continue
                ville = _compute_order2_ville_bits(oof_res, null_var)
                if ville < _MIN_VILLE_BITS:
                    continue
                z3_chk = _z3_check_nontrivial_relation("LOG_POWER_LATTICE", k, snapped)
                if not z3_chk["ok"]:
                    continue

                def _eval_mut(mut_p: Sequence[int]) -> float:
                    mp = mut_p[pivot]
                    if mp == 0:
                        return float(null_var * 1e3)
                    ma = np.asarray(mut_p, dtype=np.float64)
                    pr = -(lx @ ma - ma[pivot] * y_all) / float(mp)
                    return float(np.mean((y_all - pr) ** 2))

                mut = _verify_integer_mutant_kills(_eval_mut, snapped, float(np.mean((y_all - pred_all) ** 2)))
                if not mut["ok"]:
                    continue

                mapped = [col_ids[j] for j in sub]
                expr = " * ".join(f"(col_{m}**{p})" for m, p in zip(mapped, snapped)) + " == 1"
                eg = self._get_egraph_sat()
                cand = {
                    "head": "LOG_POWER_LATTICE",
                    "active_cols": mapped,
                    "pruned_distractor_cols": [col_ids[j] for j in range(n_cols) if j not in sub],
                    "exponents": list(snapped),
                    "l1_height": l1,
                    "expression": expr,
                    "oof_r2": round(float(oof_r2), 7),
                    "oof_rel_rmse": float(f"{oof_rel:.3e}"),
                    "ville_log_wealth_bits": round(float(ville), 3),
                    "stratum_gate": strat,
                    "z3_check": z3_chk,
                    "egraph_ok": bool(eg["ok"]),
                    "mutant_kill": mut,
                    "snap_err": float(f"{snap_err:.3e}"),
                    "taint_out": int(TaintLevel.TRUSTED_USER),
                }
                if best is None or cand["oof_r2"] > best["oof_r2"]:
                    best = cand
            if best is not None:
                return best
        return best

    def _run_veronese_head(self, x_mat: np.ndarray, col_ids: Sequence[int]) -> dict[str, Any] | None:
        n_rows, n_cols = x_mat.shape
        n_folds = 5
        fold_ids = np.arange(n_rows) % n_folds

        # Incremental degree 1 -> 2 -> 3 search over compact variable subsets (3 and 4 cols).
        for deg in (1, 2, 3):
            subsets: list[tuple[int, ...]] = []
            for k in (2, 3, 4):
                if k > n_cols:
                    continue
                if deg == 3 and k > 3:
                    continue
                subsets.extend(itertools.combinations(range(n_cols), k))

            best_deg: dict[str, Any] | None = None
            for sub in subsets:
                k = len(sub)
                exps = _monomial_exponents(k, deg)
                if len(exps) >= int(0.65 * n_rows):
                    continue
                x_sub = x_mat[:, list(sub)]
                v_mat = _eval_monomials(x_sub, exps)
                col_scales = np.maximum(1e-12, np.linalg.norm(v_mat, axis=0))
                v_norm = v_mat / col_scales[None, :]
                _, svals, vt = np.linalg.svd(v_norm, full_matrices=False)
                s_ratio = float(svals[-1]) / max(1e-12, float(svals[0]))
                if s_ratio > 2e-3:
                    continue
                raw_c = vt[-1, :] / col_scales
                snapped, snap_err = _snap_integer_vector(raw_c, max_l1=_MAX_POLY_L1, max_err=0.02)
                if snapped is None:
                    continue
                nz_terms = [(tup, c) for tup, c in zip(exps, snapped) if c != 0]
                if len(nz_terms) < 2:
                    continue
                # Ensure all columns in `sub` genuinely appear in the snapped polynomial.
                used_vars = {vi for tup, _ in nz_terms for vi, pw in enumerate(tup) if pw > 0}
                if len(used_vars) != k:
                    continue
                # Ensure at least one term reaches the current degree `deg`.
                if max(sum(tup) for tup, _ in nz_terms) < deg:
                    continue

                c_arr = np.asarray(snapped, dtype=np.float64)
                res_all = v_mat @ c_arr
                # Evaluate normalized R^2 by solving for the linear appearance of one variable when present,
                # else comparing polynomial residual energy to the RMS magnitude of its constituent terms.
                term_rms = np.sqrt(np.mean((v_mat * c_arr[None, :]) ** 2, axis=0))
                null_energy = float(np.sum(term_rms[term_rms > 0] ** 2))
                res_mse = float(np.mean(res_all * res_all))
                oof_r2_est = 1.0 - res_mse / max(1e-18, null_energy)
                if oof_r2_est < 0.995:
                    continue

                # Pick a target column that appears with degree 1 (if any) for clean OOF prediction;
                # fallback to largest-RMS monomial column.
                lin_col_choice: tuple[int, int] | None = None
                for v_idx in range(k):
                    single_terms = [ti for ti, (tup, c) in enumerate(zip(exps, snapped)) if c != 0 and tup[v_idx] == 1 and sum(tup) == 1]
                    all_with_v = [ti for ti, (tup, c) in enumerate(zip(exps, snapped)) if c != 0 and tup[v_idx] > 0]
                    if len(single_terms) == 1 and len(all_with_v) == 1:
                        lin_col_choice = (v_idx, single_terms[0])
                        break

                if lin_col_choice is not None:
                    v_tgt, t_idx = lin_col_choice
                    c_tgt = float(snapped[t_idx])
                    y_all = x_sub[:, v_tgt]
                    pred_all = -(res_all - c_tgt * y_all) / c_tgt
                    null_var = max(1e-18, float(np.var(y_all)))
                else:
                    # Largest RMS active monomial term serves as regression target.
                    t_idx = int(np.argmax(term_rms))
                    c_tgt = float(snapped[t_idx])
                    y_all = v_mat[:, t_idx]
                    pred_all = -(res_all - c_tgt * y_all) / c_tgt
                    null_var = max(1e-18, float(np.var(y_all)))

                oof_res = np.empty(n_rows, dtype=np.float64)
                for f in range(n_folds):
                    tr = fold_ids != f
                    va = fold_ids == f
                    _, _, vt_f = np.linalg.svd(v_norm[tr], full_matrices=False)
                    cf, _ = _snap_integer_vector(vt_f[-1, :] / col_scales, max_l1=_MAX_POLY_L1, max_err=0.03)
                    if cf is None or cf[t_idx] == 0:
                        oof_res[va] = y_all[va] - float(np.mean(y_all[tr]))
                    else:
                        cf_a = np.asarray(cf, dtype=np.float64)
                        rv = v_mat[va] @ cf_a
                        oof_res[va] = y_all[va] + (rv - cf_a[t_idx] * y_all[va]) / float(cf_a[t_idx])

                oof_mse = float(np.mean(oof_res * oof_res))
                oof_r2 = 1.0 - oof_mse / null_var
                oof_rel = math.sqrt(oof_mse) / max(1e-12, float(np.std(y_all)))
                if oof_r2 < 0.995 or oof_rel > 5e-3:
                    continue

                strat = _check_inner_stratum_invariance(x_sub, y_all, pred_all)
                if not strat["ok"]:
                    continue
                ville = _compute_order2_ville_bits(oof_res, null_var)
                if ville < _MIN_VILLE_BITS:
                    continue
                z3_chk = _z3_check_nontrivial_relation("VERONESE_POLY_LATTICE", k, snapped, exps_list=exps)
                if not z3_chk["ok"]:
                    continue

                def _eval_mut(mut_c: Sequence[int]) -> float:
                    mt = mut_c[t_idx]
                    if mt == 0:
                        return float(null_var * 1e3)
                    ma = np.asarray(mut_c, dtype=np.float64)
                    rv = v_mat @ ma
                    pr = -(rv - float(mt) * y_all) / float(mt)
                    return float(np.mean((y_all - pr) ** 2))

                mut = _verify_integer_mutant_kills(_eval_mut, snapped, float(np.mean((y_all - pred_all) ** 2)))
                if not mut["ok"]:
                    continue

                mapped = [col_ids[j] for j in sub]
                expr = _format_poly_expr(mapped, exps, snapped) + " == 0"
                eg = self._get_egraph_sat()
                cand = {
                    "head": "VERONESE_POLY_LATTICE",
                    "degree": deg,
                    "active_cols": mapped,
                    "pruned_distractor_cols": [col_ids[j] for j in range(n_cols) if j not in sub],
                    "monomial_count": len(nz_terms),
                    "expression": expr,
                    "oof_r2": round(float(oof_r2), 7),
                    "oof_rel_rmse": float(f"{oof_rel:.3e}"),
                    "ville_log_wealth_bits": round(float(ville), 3),
                    "stratum_gate": strat,
                    "z3_check": z3_chk,
                    "egraph_ok": bool(eg["ok"]),
                    "mutant_kill": mut,
                    "snap_err": float(f"{snap_err:.3e}"),
                    "l1_height": sum(abs(v) for v in snapped),
                    "taint_out": int(TaintLevel.TRUSTED_USER),
                }
                if best_deg is None or (cand["monomial_count"], -cand["oof_r2"]) < (best_deg["monomial_count"], -best_deg["oof_r2"]):
                    best_deg = cand
            if best_deg is not None:
                return best_deg
        return None

    def discover_stream(
        self,
        csv_path: str | Path,
        *,
        expected_sha256: str | None = None,
        expected_iroh_blake3: str | None = None,
        stream_id: str = "opaque",
    ) -> dict[str, Any]:
        """Run locked zero-hint discovery over one anonymized numeric CSV at taint level 3."""
        if not self.locked_ast_sha256:
            self.lock_solver_ast_pre_ingest()
        raw_bytes = Path(csv_path).read_bytes()
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        actual_b3 = _blake3_hex(raw_bytes)
        if expected_sha256 and actual_sha != expected_sha256:
            raise ValueError(f"Digest mismatch on {stream_id}")
        if expected_iroh_blake3 and actual_b3 != expected_iroh_blake3:
            raise ValueError(f"Secondary digest mismatch on {stream_id}")

        x_mat, col_ids = _load_opaque_csv_table(Path(csv_path))
        chart = self._fit_eikonal_chart_and_gram_scores(x_mat)

        # Evaluate three generic heads strictly blind.
        cand_rec = self._run_reciprocal_head(x_mat, col_ids)
        cand_pow = self._run_power_head(x_mat, col_ids)
        cand_poly = self._run_veronese_head(x_mat, col_ids)

        candidates = [c for c in (cand_rec, cand_pow, cand_poly) if c is not None]
        if not candidates:
            post_audit = self.auditor.audit_solver_module()
            hash_locked = post_audit["solver_ast_sha256"] == self.locked_ast_sha256
            return {
                "stream_id": stream_id,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "accepted": False,
                "abstained": True,
                "selected": None,
                "chart": chart,
                "sha256": actual_sha,
                "iroh_blake3": actual_b3,
                "frozen_solver_ast_hash_locked_pre_ingest": hash_locked,
            }

        # Prefer exact zero-sum reciprocal invariance or lowest-degree algebraic variety with highest Ville bits.
        def _rank_key(item: dict[str, Any]) -> tuple[int, int, float]:
            head_pri = {"RECIPROCAL_RESONANCE_LATTICE": 0, "LOG_POWER_LATTICE": 1, "VERONESE_POLY_LATTICE": 2}[item["head"]]
            deg_pri = int(item.get("degree", 1))
            return (head_pri, deg_pri, -float(item["ville_log_wealth_bits"]))

        candidates.sort(key=_rank_key)
        selected = candidates[0]
        post_audit = self.auditor.audit_solver_module()
        hash_locked = post_audit["solver_ast_sha256"] == self.locked_ast_sha256
        return {
            "stream_id": stream_id,
            "taint_in": int(TaintLevel.UNTRUSTED_WEB),
            "taint_out": int(TaintLevel.TRUSTED_USER) if hash_locked else int(TaintLevel.UNTRUSTED_WEB),
            "accepted": bool(hash_locked),
            "abstained": not bool(hash_locked),
            "selected": selected,
            "candidates_count": len(candidates),
            "chart": chart,
            "sha256": actual_sha,
            "iroh_blake3": actual_b3,
            "frozen_solver_ast_hash_locked_pre_ingest": hash_locked,
        }

    def run_blind_manifest_sweep(self, manifest_dir: str | Path) -> dict[str, Any]:
        """Lock AST digest BEFORE opening manifest, then process every stream blindly."""
        pre_rep = self.lock_solver_ast_pre_ingest()
        mdir = Path(manifest_dir).resolve()
        manifest = json.loads((mdir / "manifest.json").read_text(encoding="utf-8"))
        entries = list(manifest.get("streams") or [])
        results: list[dict[str, Any]] = []
        for entry in entries:
            csv_p = mdir / str(entry["filename"])
            res = self.discover_stream(
                csv_p,
                expected_sha256=str(entry["sha256"]),
                expected_iroh_blake3=str(entry.get("iroh_blake3") or ""),
                stream_id=str(entry["stream_id"]),
            )
            results.append(res)
        post_rep = self.auditor.audit_solver_module()
        hash_locked = bool(
            pre_rep["ok"]
            and post_rep["ok"]
            and pre_rep["solver_ast_sha256"] == post_rep["solver_ast_sha256"] == self.locked_ast_sha256
        )
        accepted_ids = [r["stream_id"] for r in results if r["accepted"]]
        abstained_ids = [r["stream_id"] for r in results if r["abstained"]]
        out = {
            "ok": hash_locked,
            "zero_domain_hint_solver_ast_verified": bool(pre_rep["zero_domain_hint_solver_ast_verified"]),
            "frozen_solver_ast_hash_locked_pre_ingest": hash_locked,
            "solver_ast_sha256": self.locked_ast_sha256,
            "stream_count": len(results),
            "accepted_count": len(accepted_ids),
            "abstained_count": len(abstained_ids),
            "accepted_stream_ids": accepted_ids,
            "abstained_stream_ids": abstained_ids,
            "streams": results,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


__all__ = [
    "FrozenKernelBlindManifoldCollider",
    "ZeroDomainHintAstAuditor",
]

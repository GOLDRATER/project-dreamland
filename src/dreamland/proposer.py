"""Unscripted autonomous symbolic proposer with Newton rational synthesis and observational-equivalence grammar search."""

from __future__ import annotations

import ast
import math
from fractions import Fraction
from typing import Mapping, Sequence

from dreamland.ast_mdl import (
    canonical_ast_sha256,
    compute_semantic_mdl_bits,
    safe_eval_ast,
    validate_and_parse,
)

_SMALL_SEED_CONSTANTS = (0, 1, 2, 3)
_MAX_RATIO_CONSTANT = 64


def _int_divisors(val: int) -> list[int]:
    n = abs(val)
    if n == 0:
        return [1]
    divs: list[int] = []
    for d in range(1, int(math.isqrt(n)) + 1):
        if n % d == 0:
            divs.append(d)
            if d * d != n:
                divs.append(n // d)
    return sorted(divs)


def _format_linear_factor(var: str, q: int, p: int) -> str:
    """Format linear factor ``(q * var - p)`` with ``q > 0``."""
    var_part = var if q == 1 else f"{q} * {var}"
    if p == 0:
        return var_part
    if p < 0:
        return f"({var_part} + {-p})"
    return f"({var_part} - {p})"


def _format_remaining_poly(var: str, coeffs: list[int]) -> str:
    """Format an irreducible integer polynomial remainder using Horner's scheme."""
    deg = len(coeffs) - 1
    while deg > 0 and coeffs[deg] == 0:
        deg -= 1
    if deg == 0:
        return str(coeffs[0])
    expr = str(coeffs[deg]) if coeffs[deg] != 1 else ""
    for k in range(deg, 0, -1):
        c_next = coeffs[k - 1]
        if expr == "":
            term = var
        elif expr == "-1":
            term = f"(-{var})"
        else:
            term = f"({expr} * {var})"
        if c_next > 0:
            expr = f"({term} + {c_next})"
        elif c_next < 0:
            expr = f"({term} - {-c_next})"
        else:
            expr = term
    return expr


def synthesize_newton_rational_ast(
    var_name: str,
    xy_pairs: Sequence[tuple[int, int]],
    max_degree: int = 4,
) -> str | None:
    """Induce a factored closed-form rational polynomial AST via Newton forward differences.

    Clears rational denominators with ``math.lcm`` and extracts linear rational roots
    via the Rational Root Theorem and integer synthetic division.
    """
    unique_map: dict[int, int] = {}
    for x, y in xy_pairs:
        if x in unique_map and unique_map[x] != y:
            return None
        unique_map[x] = y

    ordered = sorted(unique_map.items(), key=lambda item: item[0])
    if len(ordered) < 3:
        return None
    x0 = ordered[0][0]
    if any(ordered[idx][0] != x0 + idx for idx in range(len(ordered))):
        return None

    diff_rows: list[list[int]] = [[y for _, y in ordered]]
    for _ in range(1, len(ordered)):
        prev = diff_rows[-1]
        diff_rows.append([prev[i + 1] - prev[i] for i in range(len(prev) - 1)])

    detected_deg: int | None = None
    if len(ordered) == 3 and diff_rows[2][0] != 0:
        detected_deg = 2
    else:
        upper = min(max_degree, len(ordered) - 2)
        for deg in range(1, upper + 1):
            if all(val == 0 for val in diff_rows[deg + 1]):
                detected_deg = deg
                break
    if detected_deg is None:
        return None

    poly_frac = [Fraction(0)] * (detected_deg + 1)
    falling = [Fraction(1)]
    for k in range(detected_deg + 1):
        scale = Fraction(diff_rows[k][0], math.factorial(k))
        for p, coeff in enumerate(falling):
            poly_frac[p] += scale * coeff
        shift = Fraction(x0 + k)
        nxt = [Fraction(0)] * (len(falling) + 1)
        for p, coeff in enumerate(falling):
            nxt[p] -= shift * coeff
            nxt[p + 1] += coeff
        falling = nxt

    denom_lcm = 1
    for coeff in poly_frac:
        denom_lcm = math.lcm(denom_lcm, coeff.denominator)
    int_coeffs = [int(coeff * denom_lcm) for coeff in poly_frac]

    if all(c == 0 for c in int_coeffs):
        return "0"

    factors: list[str] = []
    while len(int_coeffs) > 1 and int_coeffs[0] == 0:
        factors.append(var_name)
        int_coeffs = int_coeffs[1:]

    while len(int_coeffs) > 2:
        a0, ad = int_coeffs[0], int_coeffs[-1]
        found_root = False
        for q in _int_divisors(ad):
            for p_abs in _int_divisors(a0):
                for p in (p_abs, -p_abs):
                    if math.gcd(abs(p), q) != 1:
                        continue
                    deg_now = len(int_coeffs) - 1
                    eval_homog = sum(
                        int_coeffs[j] * (p**j) * (q ** (deg_now - j))
                        for j in range(deg_now + 1)
                    )
                    if eval_homog == 0 and ad % q == 0:
                        quot = [0] * deg_now
                        quot[deg_now - 1] = ad // q
                        divisible = True
                        for j in range(deg_now - 2, -1, -1):
                            num = int_coeffs[j + 1] + p * quot[j + 1]
                            if num % q != 0:
                                divisible = False
                                break
                            quot[j] = num // q
                        if divisible and (-p * quot[0] == a0):
                            factors.append(_format_linear_factor(var_name, q, p))
                            int_coeffs = quot
                            found_root = True
                            break
                if found_root:
                    break
            if found_root:
                break
        if not found_root:
            break

    rem_str = _format_remaining_poly(var_name, int_coeffs)
    if rem_str != "1" or not factors:
        if rem_str == "-1" and factors:
            factors[0] = f"(-{factors[0]})"
        else:
            factors.append(rem_str)

    if len(factors) == 1:
        num_expr = factors[0]
    else:
        num_expr = "(" + " * ".join(factors) + ")"

    if denom_lcm > 1:
        return f"{num_expr} // {denom_lcm}"
    return num_expr


def _infer_boundary_constants(
    var_names: Sequence[str],
    anchors: Sequence[tuple[Mapping[str, int], int]],
) -> dict[str, list[int]]:
    """Infer adjacent threshold flip points strictly from observed anchor transitions."""
    per_var: dict[str, list[int]] = {}
    for var in var_names:
        values_by_out: dict[int, set[int]] = {}
        for env, out in anchors:
            values_by_out.setdefault(out, set()).add(env[var])
        flips: set[int] = set()
        if set(values_by_out.keys()).issubset({0, 1}) and 1 in values_by_out and 0 in values_by_out:
            pos_vals = values_by_out[1]
            neg_vals = values_by_out[0]
            for pv in pos_vals:
                if (pv + 1) in neg_vals:
                    flips.add(pv)
        else:
            ordered_vals = sorted({env[var] for env, _ in anchors})
            for a, b in zip(ordered_vals, ordered_vals[1:]):
                if b == a + 1:
                    outs_a = {out for env, out in anchors if env[var] == a}
                    outs_b = {out for env, out in anchors if env[var] == b}
                    if outs_a != outs_b:
                        flips.add(a)
        per_var[var] = sorted(flips)
    return per_var


def _infer_ratio_constants(
    var_names: Sequence[str],
    anchors: Sequence[tuple[Mapping[str, int], int]],
) -> list[int]:
    """Infer integer scaling ratios between variable pairs from positive anchors."""
    if len(var_names) < 2:
        return []
    ratios: set[int] = set()
    for i in range(len(var_names)):
        for j in range(len(var_names)):
            if i == j:
                continue
            v_num, v_den = var_names[i], var_names[j]
            for env, out in anchors:
                if out == 0:
                    continue
                if env[v_den] > 0 and env[v_num] >= env[v_den]:
                    ratio = env[v_num] // env[v_den]
                    if 1 <= ratio <= _MAX_RATIO_CONSTANT:
                        ratios.add(ratio)
    return sorted(ratios)


class ObservationalEquivalenceSynthesizer:
    """Bottom-up bounded AST enumerator with observational-equivalence deduplication."""

    def synthesize_candidates(
        self,
        var_names: Sequence[str],
        anchors: Sequence[tuple[Mapping[str, int], int]],
        tabu_hashes: set[str],
        pre_tree: ast.Expression,
    ) -> list[tuple[float, str, str]]:
        """Return ``(mdl_bits, label, expr_str)`` candidates matching all anchors."""
        if not anchors:
            return []

        target_sig = tuple(int(y) for _, y in anchors)
        out_set = set(target_sig)
        results: list[tuple[float, str, str]] = []
        seen_exprs: set[str] = set()

        def _consider(label: str, expr: str) -> None:
            if expr in seen_exprs:
                return
            seen_exprs.add(expr)
            c_tree = validate_and_parse(expr)
            if canonical_ast_sha256(pre_tree, c_tree) in tabu_hashes:
                return
            if all(safe_eval_ast(c_tree, env) == y for env, y in anchors):
                results.append((compute_semantic_mdl_bits(c_tree), label, expr))

        # Constant hypothesis (uniform anchor outputs)
        if len(out_set) == 1:
            const_val = next(iter(out_set))
            _consider("Uniform Constant Hypothesis", str(const_val))

        # Build observational-equivalence arithmetic pool
        arith_by_sig: dict[tuple[int, ...], tuple[float, str]] = {}

        def _register_arith(expr: str) -> None:
            c_tree = validate_and_parse(expr)
            sig = tuple(safe_eval_ast(c_tree, env) for env, _ in anchors)
            bits = compute_semantic_mdl_bits(c_tree)
            prev = arith_by_sig.get(sig)
            if prev is None or bits < prev[0]:
                arith_by_sig[sig] = (bits, expr)
            if sig == target_sig:
                _consider("Bottom-Up Arithmetic Synthesis", expr)

        ratio_consts = _infer_ratio_constants(var_names, anchors)
        mul_consts = sorted((set(_SMALL_SEED_CONSTANTS) | set(ratio_consts)) - {0, 1})

        for c in _SMALL_SEED_CONSTANTS:
            _register_arith(str(c))
        for var in var_names:
            _register_arith(var)

        base_vars = list(var_names)
        for var in base_vars:
            for c in mul_consts:
                _register_arith(f"{var} * {c}")
            for c in (1, 2, 3):
                _register_arith(f"{var} + {c}")
                _register_arith(f"{var} - {c}")

        # Depth-2 affine expressions: var * k +/- c and var_a +/- var_b
        for i in range(len(base_vars)):
            for j in range(i + 1, len(base_vars)):
                _register_arith(f"{base_vars[i]} + {base_vars[j]}")
                _register_arith(f"{base_vars[i]} - {base_vars[j]}")
                _register_arith(f"{base_vars[j]} - {base_vars[i]}")
        for var in base_vars:
            for k in mul_consts[:8]:
                for c in (1, 2, 3):
                    _register_arith(f"{var} * {k} + {c}")
                    _register_arith(f"{var} * {k} - {c}")

        # Binary predicate & conditional gate synthesis when outputs are in {0, 1}
        if out_set.issubset({0, 1}) and len(out_set) > 1:
            target_bool_sig = tuple(bool(y) for y in target_sig)
            var_vals = {v: tuple(int(env[v]) for env, _ in anchors) for v in var_names}
            pred_by_sig: dict[tuple[bool, ...], tuple[float, str]] = {}

            def _register_pred_sig(expr: str, sig: tuple[bool, ...]) -> None:
                if not any(sig) or all(sig):
                    return
                c_tree = validate_and_parse(expr)
                bits = compute_semantic_mdl_bits(c_tree)
                prev = pred_by_sig.get(sig)
                if prev is None or bits < prev[0]:
                    pred_by_sig[sig] = (bits, expr)
                if sig == target_bool_sig:
                    _consider("Single-Clause Predicate Gate", f"1 if {expr} else 0")

            # Threshold flip predicates inferred strictly from anchors
            boundary_map = _infer_boundary_constants(var_names, anchors)
            for var, flips in boundary_map.items():
                vv = var_vals[var]
                for c in flips:
                    _register_pred_sig(f"({var} <= {c})", tuple(x <= c for x in vv))

            # Variable-to-variable and scaled linear ratio predicates from pruned arith pool
            prioritized_terms: list[str] = list(var_names)
            for var in var_names:
                for k in ratio_consts:
                    if 2 <= k <= _MAX_RATIO_CONSTANT:
                        prioritized_terms.append(f"{var} * {k}")
            arith_entries = sorted(arith_by_sig.values(), key=lambda pair: pair[0])
            compact_terms: list[str] = []
            for term in [*prioritized_terms, *(expr for _, expr in arith_entries if not expr.isdigit())]:
                if term not in compact_terms:
                    compact_terms.append(term)
                if len(compact_terms) >= 18:
                    break
            term_vals = {
                t: tuple(safe_eval_ast(validate_and_parse(t), env) for env, _ in anchors)
                for t in compact_terms
            }
            for lhs in compact_terms:
                lv = term_vals[lhs]
                for rhs in compact_terms:
                    if lhs == rhs:
                        continue
                    rv = term_vals[rhs]
                    _register_pred_sig(f"({lhs} <= {rhs})", tuple(a <= b for a, b in zip(lv, rv)))
                    _register_pred_sig(f"({lhs} < {rhs})", tuple(a < b for a, b in zip(lv, rv)))
                for c in _SMALL_SEED_CONSTANTS:
                    _register_pred_sig(f"({lhs} == {c})", tuple(a == c for a in lv))
                    _register_pred_sig(f"({lhs} <= {c})", tuple(a <= c for a in lv))

            # Two-atom conjunctive and disjunctive laws over equivalence-pruned predicates
            pruned_items = sorted(pred_by_sig.items(), key=lambda kv: kv[1][0])
            for i in range(len(pruned_items)):
                s1, (_, p1) = pruned_items[i]
                for j in range(i + 1, len(pruned_items)):
                    s2, (_, p2) = pruned_items[j]
                    if all((a and b) == t for a, b, t in zip(s1, s2, target_bool_sig)):
                        _consider("Conjunctive Rule Synthesis", f"1 if ({p1} and {p2}) else 0")
                    if all((a or b) == t for a, b, t in zip(s1, s2, target_bool_sig)):
                        _consider("Disjunctive Rule Synthesis", f"1 if ({p1} or {p2}) else 0")

        results.sort(key=lambda item: (item[0], item[2]))
        return results


class AutonomousProposer:
    """Synthesize minimum-MDL non-tabu candidate ASTs strictly from observed anchors."""

    def __init__(self) -> None:
        self._oe_synth = ObservationalEquivalenceSynthesizer()

    def propose(
        self,
        var_names: Sequence[str],
        anchors: Sequence[tuple[Mapping[str, int], int]],
        tabu_hashes: set[str],
        pre_tree: ast.Expression,
    ) -> tuple[str, str] | None:
        """Return ``(strategy_label, candidate_expr)`` with lowest semantic AST MDL."""
        candidates: list[tuple[float, str, str]] = list(
            self._oe_synth.synthesize_candidates(var_names, anchors, tabu_hashes, pre_tree)
        )

        if len(var_names) == 1:
            var = var_names[0]
            xy = [(env[var], y) for env, y in anchors]
            poly_expr = synthesize_newton_rational_ast(var, xy)
            if poly_expr is not None:
                c_tree = validate_and_parse(poly_expr)
                if canonical_ast_sha256(pre_tree, c_tree) not in tabu_hashes:
                    if all(safe_eval_ast(c_tree, env) == y for env, y in anchors):
                        candidates.append(
                            (
                                compute_semantic_mdl_bits(c_tree),
                                "Newton-Factored Rational Synthesis",
                                poly_expr,
                            )
                        )

        if not candidates:
            return None
        candidates.sort(key=lambda item: (item[0], item[2]))
        _, label, expr = candidates[0]
        return label, expr

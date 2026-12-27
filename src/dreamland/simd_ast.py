"""Overflow-safe SIMD NumPy AST vectorizer with topological ConceptLibrary DAG inlining and SSA CSE."""

from __future__ import annotations

import ast
import copy
import hashlib
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from dreamland.ast_mdl import (
    ConceptLibrary,
    SandboxViolation,
    _cached_ast_dump,
    safe_eval_ast,
    validate_and_parse,
)

SAFE_INT64_BOUND: int = (1 << 62) - 1
_MAX_POW_EXPONENT: int = 8
_EMPTY_CLOSURE_SHA256: str = hashlib.sha256(b"").hexdigest()
_CLOSURE_DIGEST_CACHE: dict[tuple[str, tuple[tuple[str, str], ...]], tuple[dict[str, str], str]] = {}
_GLOBAL_SSA_CACHE: dict[tuple[str, str], Any] = {}
_STR_SSA_CACHE: dict[tuple[str, tuple[tuple[str, str], ...]], Any] = {}

_BINOP_NAMES: dict[type[ast.operator], str] = {
    ast.Add: "add",
    ast.Sub: "sub",
    ast.Mult: "mul",
    ast.FloorDiv: "floordiv",
    ast.Mod: "mod",
    ast.Pow: "pow",
}
_UNARYOP_NAMES: dict[type[ast.unaryop], str] = {
    ast.USub: "usub",
    ast.UAdd: "uadd",
    ast.Not: "not",
}
_CMPOP_NAMES: dict[type[ast.cmpop], str] = {
    ast.Eq: "eq",
    ast.NotEq: "ne",
    ast.Lt: "lt",
    ast.LtE: "le",
    ast.Gt: "gt",
    ast.GtE: "ge",
}


def _collect_concept_closure(
    tree: ast.AST,
    concept_library: ConceptLibrary | None,
) -> dict[str, str]:
    """Collect transitive ConceptLibrary concept SHA-256 fingerprints referenced by ``tree``."""
    if concept_library is None:
        return {}
    closure: dict[str, str] = {}
    stack = [tree]
    while stack:
        cur = stack.pop()
        for node in ast.walk(cur):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in concept_library
            ):
                cid = node.func.id
                if cid not in closure:
                    concept = concept_library[cid]
                    closure[cid] = concept.canonical_sha256
                    stack.append(concept.body_tree)
    return closure


@dataclass(frozen=True)
class _SSAInstr:
    """Single immutable SSA register instruction lowered from a validated AST."""

    op: str
    args: tuple[Any, ...]


@dataclass(frozen=True)
class CompiledVectorAST:
    """LRU-cached SSA representation of a validated Dreamland expression."""

    expr_key: str
    closure_digest: str
    var_names: tuple[str, ...]
    instructions: tuple[_SSAInstr, ...]
    output_reg: int
    has_div_or_mod: bool
    has_conditional_or_shortcircuit: bool
    orig_tree: ast.Expression
    concept_names: tuple[str, ...]


def _lower_to_ssa_direct(
    orig_tree: ast.Expression,
    concept_library: ConceptLibrary | None,
    closure: Mapping[str, str],
) -> CompiledVectorAST:
    """Directly lower an AST + ConceptLibrary DAG to CSE SSA with affine folding and zero deepcopy."""
    instrs: list[_SSAInstr] = []
    expr_to_reg: dict[tuple[str, tuple[Any, ...]], int] = {}
    const_val_by_reg: dict[int, int] = {}
    reg_affine: dict[int, tuple[int, int]] = {}
    call_memo: dict[tuple[str, tuple[int, ...]], int] = {}
    var_names: set[str] = set()
    has_div_or_mod = False
    has_cond_or_sc = False

    def _emit(op: str, args: tuple[Any, ...]) -> int:
        key = (op, args)
        existing = expr_to_reg.get(key)
        if existing is not None:
            return existing
        reg = len(instrs)
        instrs.append(_SSAInstr(op=op, args=args))
        expr_to_reg[key] = reg
        return reg

    def _emit_const(val: int) -> int:
        reg = _emit("const", (val,))
        const_val_by_reg[reg] = val
        return reg

    def _apply_int_offset(reg: int, delta: int) -> int:
        if delta == 0:
            return reg
        if reg in const_val_by_reg:
            return _emit_const(const_val_by_reg[reg] + delta)
        base_r, c1 = reg_affine.get(reg, (reg, 0))
        net = c1 + delta
        if net == 0:
            return base_r
        if net > 0:
            c_r = _emit_const(net)
            out = _emit("add", (base_r, c_r))
            reg_affine[out] = (base_r, net)
            return out
        c_r = _emit_const(-net)
        out = _emit("sub", (base_r, c_r))
        reg_affine[out] = (base_r, net)
        return out

    def _visit(
        node: ast.AST,
        bound_env: Mapping[str, int] | None,
        active: frozenset[str],
    ) -> int:
        nonlocal has_div_or_mod, has_cond_or_sc
        if isinstance(node, ast.Expression):
            return _visit(node.body, bound_env, active)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return _emit_const(1 if node.value else 0)
            if isinstance(node.value, int):
                return _emit_const(int(node.value))
            if isinstance(node.value, float):
                return _emit("const_flt", (float(node.value),))
            raise SandboxViolation(f"Unsupported constant type in SIMD AST: {type(node.value).__name__}")
        if isinstance(node, ast.Name):
            if bound_env is not None:
                if node.id not in bound_env:
                    raise SandboxViolation(f"Unbound identifier: '{node.id}'")
                return bound_env[node.id]
            var_names.add(node.id)
            return _emit("var", (node.id,))
        if isinstance(node, ast.Call):
            if (
                concept_library is None
                or not isinstance(node.func, ast.Name)
                or node.keywords
                or node.func.id not in concept_library
            ):
                raise SandboxViolation("Disallowed ast.Call during SIMD compilation")
            cid = node.func.id
            if cid in active:
                raise SandboxViolation(f"Cyclic concept call detected: '{cid}'")
            concept = concept_library[cid]
            if len(node.args) != len(concept.arg_names):
                raise SandboxViolation(f"Arity mismatch calling '{cid}'")
            arg_regs = tuple(_visit(arg, bound_env, active) for arg in node.args)
            memo_key = (cid, arg_regs)
            cached_reg = call_memo.get(memo_key)
            if cached_reg is not None:
                return cached_reg
            local_env = dict(zip(concept.arg_names, arg_regs))
            res_reg = _visit(concept.body_tree.body, local_env, active | {cid})
            call_memo[memo_key] = res_reg
            return res_reg
        if isinstance(node, ast.UnaryOp):
            op_name = _UNARYOP_NAMES.get(type(node.op))
            if op_name is None:
                raise SandboxViolation(f"Unsupported unary op in SIMD AST: {type(node.op).__name__}")
            child = _visit(node.operand, bound_env, active)
            if op_name == "uadd":
                return child
            if op_name == "usub" and child in const_val_by_reg:
                return _emit_const(-const_val_by_reg[child])
            return _emit(op_name, (child,))
        if isinstance(node, ast.BinOp):
            op_name = _BINOP_NAMES.get(type(node.op))
            if op_name is None:
                raise SandboxViolation(f"Unsupported binary op in SIMD AST: {type(node.op).__name__}")
            left = _visit(node.left, bound_env, active)
            if op_name == "pow":
                if (
                    not isinstance(node.right, ast.Constant)
                    or isinstance(node.right.value, bool)
                    or not isinstance(node.right.value, int)
                    or not (0 <= node.right.value <= _MAX_POW_EXPONENT)
                ):
                    raise SandboxViolation("Exponentiation restricted to integer constants in [0, 8]")
                exp = int(node.right.value)
                if left in const_val_by_reg:
                    return _emit_const(const_val_by_reg[left] ** exp)
                return _emit("pow", (left, exp))
            right = _visit(node.right, bound_env, active)
            if op_name == "add":
                if right in const_val_by_reg:
                    return _apply_int_offset(left, const_val_by_reg[right])
                if left in const_val_by_reg:
                    return _apply_int_offset(right, const_val_by_reg[left])
            elif op_name == "sub":
                if right in const_val_by_reg:
                    return _apply_int_offset(left, -const_val_by_reg[right])
            elif op_name in ("floordiv", "mod"):
                has_div_or_mod = True
            return _emit(op_name, (left, right))
        if isinstance(node, ast.Compare):
            left = _visit(node.left, bound_env, active)
            if len(node.ops) > 1:
                has_cond_or_sc = True
            pair_regs: list[int] = []
            for cmp_op, comp_node in zip(node.ops, node.comparators):
                cmp_name = _CMPOP_NAMES.get(type(cmp_op))
                if cmp_name is None:
                    raise SandboxViolation(f"Unsupported comparator in SIMD AST: {type(cmp_op).__name__}")
                right = _visit(comp_node, bound_env, active)
                pair_regs.append(_emit(cmp_name, (left, right)))
                left = right
            if len(pair_regs) == 1:
                return pair_regs[0]
            acc = pair_regs[0]
            for nxt in pair_regs[1:]:
                acc = _emit("and", (acc, nxt))
            return acc
        if isinstance(node, ast.BoolOp):
            has_cond_or_sc = True
            if isinstance(node.op, ast.And):
                op_name = "and"
            elif isinstance(node.op, ast.Or):
                op_name = "or"
            else:
                raise SandboxViolation(f"Unsupported boolean op in SIMD AST: {type(node.op).__name__}")
            val_regs = [_visit(v, bound_env, active) for v in node.values]
            acc = val_regs[0]
            for nxt in val_regs[1:]:
                acc = _emit(op_name, (acc, nxt))
            return acc
        if isinstance(node, ast.IfExp):
            has_cond_or_sc = True
            c_reg = _visit(node.test, bound_env, active)
            t_reg = _visit(node.body, bound_env, active)
            e_reg = _visit(node.orelse, bound_env, active)
            return _emit("where", (c_reg, t_reg, e_reg))
        raise SandboxViolation(f"Disallowed AST node in SIMD compiler: {type(node).__name__}")

    out_reg = _visit(orig_tree, None, frozenset())
    closure_items = sorted(closure.items())
    closure_digest = hashlib.sha256(
        "|".join(f"{k}:{v}" for k, v in closure_items).encode("utf-8")
    ).hexdigest()
    return CompiledVectorAST(
        expr_key=ast.dump(orig_tree, include_attributes=False),
        closure_digest=closure_digest,
        var_names=tuple(sorted(var_names)),
        instructions=tuple(instrs),
        output_reg=out_reg,
        has_div_or_mod=has_div_or_mod,
        has_conditional_or_shortcircuit=has_cond_or_sc,
        orig_tree=orig_tree,
        concept_names=tuple(k for k, _ in closure_items),
    )


def _pow_interval(lo: int, hi: int, exp: int) -> tuple[int, int]:
    if exp == 0:
        return (1, 1)
    if exp % 2 == 1:
        return (lo**exp, hi**exp)
    a = lo**exp
    b = hi**exp
    if lo <= 0 <= hi:
        return (0, max(a, b))
    return (min(a, b), max(a, b))


def _check_safe_int64_bounds(
    compiled: CompiledVectorAST,
    col_bounds: Mapping[str, tuple[int, int]],
) -> bool:
    """Propagate exact Python integer interval bounds across all SSA registers."""
    bounds: list[tuple[int, int]] = []
    limit = SAFE_INT64_BOUND

    for instr in compiled.instructions:
        op = instr.op
        args = instr.args
        if op == "const":
            v = int(args[0])
            lo, hi = v, v
        elif op == "const_flt":
            return False
        elif op == "var":
            lo, hi = col_bounds[args[0]]
        elif op == "usub":
            a_lo, a_hi = bounds[args[0]]
            lo, hi = -a_hi, -a_lo
        elif op == "uadd":
            lo, hi = bounds[args[0]]
        elif op in ("not", "eq", "ne", "lt", "le", "gt", "ge", "and", "or"):
            lo, hi = 0, 1
        elif op == "where":
            b_lo, b_hi = bounds[args[1]]
            e_lo, e_hi = bounds[args[2]]
            lo, hi = min(b_lo, e_lo), max(b_hi, e_hi)
        elif op == "add":
            a_lo, a_hi = bounds[args[0]]
            b_lo, b_hi = bounds[args[1]]
            lo, hi = a_lo + b_lo, a_hi + b_hi
        elif op == "sub":
            a_lo, a_hi = bounds[args[0]]
            b_lo, b_hi = bounds[args[1]]
            lo, hi = a_lo - b_hi, a_hi - b_lo
        elif op == "mul":
            a_lo, a_hi = bounds[args[0]]
            b_lo, b_hi = bounds[args[1]]
            corners = (a_lo * b_lo, a_lo * b_hi, a_hi * b_lo, a_hi * b_hi)
            lo, hi = min(corners), max(corners)
        elif op == "pow":
            a_lo, a_hi = bounds[args[0]]
            lo, hi = _pow_interval(a_lo, a_hi, int(args[1]))
        elif op == "floordiv":
            a_lo, a_hi = bounds[args[0]]
            b_lo, b_hi = bounds[args[1]]
            if b_lo <= 0 <= b_hi:
                mag = max(abs(a_lo), abs(a_hi))
                lo, hi = -mag, mag
            else:
                corners = (a_lo // b_lo, a_lo // b_hi, a_hi // b_lo, a_hi // b_hi)
                lo, hi = min(corners), max(corners)
        elif op == "mod":
            a_lo, a_hi = bounds[args[0]]
            b_lo, b_hi = bounds[args[1]]
            if b_lo <= 0 <= b_hi:
                mag = max(abs(a_lo), abs(a_hi), abs(b_lo), abs(b_hi))
                lo, hi = -mag, mag
            else:
                lo, hi = min(0, b_lo), max(0, b_hi)
        else:
            return False

        if abs(lo) > limit or abs(hi) > limit:
            return False
        bounds.append((lo, hi))
    return True


def _eval_ssa_int64(
    compiled: CompiledVectorAST,
    cols: Mapping[str, np.ndarray],
    n_rows: int,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Evaluate SSA registers using contiguous ``np.int64`` SIMD arrays."""
    regs: list[np.ndarray] = []
    zero_div_mask: np.ndarray | None = None

    for instr in compiled.instructions:
        op = instr.op
        args = instr.args
        if op == "const":
            regs.append(np.full(n_rows, int(args[0]), dtype=np.int64))
        elif op == "var":
            regs.append(cols[args[0]])
        elif op == "usub":
            regs.append(-regs[args[0]])
        elif op == "uadd":
            regs.append(regs[args[0]])
        elif op == "not":
            regs.append((regs[args[0]] == 0).astype(np.int64))
        elif op == "add":
            regs.append(regs[args[0]] + regs[args[1]])
        elif op == "sub":
            regs.append(regs[args[0]] - regs[args[1]])
        elif op == "mul":
            regs.append(regs[args[0]] * regs[args[1]])
        elif op == "pow":
            exp = int(args[1])
            if exp == 0:
                regs.append(np.ones(n_rows, dtype=np.int64))
            elif exp == 1:
                regs.append(regs[args[0]])
            elif exp == 2:
                base = regs[args[0]]
                regs.append(base * base)
            else:
                regs.append(np.power(regs[args[0]], np.int64(exp), dtype=np.int64))
        elif op == "floordiv":
            lhs = regs[args[0]]
            rhs = regs[args[1]]
            bad = rhs == 0
            if np.any(bad):
                zero_div_mask = bad if zero_div_mask is None else (zero_div_mask | bad)
                safe_rhs = np.where(bad, np.int64(1), rhs)
                regs.append(np.floor_divide(lhs, safe_rhs))
            else:
                regs.append(np.floor_divide(lhs, rhs))
        elif op == "mod":
            lhs = regs[args[0]]
            rhs = regs[args[1]]
            bad = rhs == 0
            if np.any(bad):
                zero_div_mask = bad if zero_div_mask is None else (zero_div_mask | bad)
                safe_rhs = np.where(bad, np.int64(1), rhs)
                regs.append(np.mod(lhs, safe_rhs))
            else:
                regs.append(np.mod(lhs, rhs))
        elif op == "eq":
            regs.append((regs[args[0]] == regs[args[1]]).astype(np.int64))
        elif op == "ne":
            regs.append((regs[args[0]] != regs[args[1]]).astype(np.int64))
        elif op == "lt":
            regs.append((regs[args[0]] < regs[args[1]]).astype(np.int64))
        elif op == "le":
            regs.append((regs[args[0]] <= regs[args[1]]).astype(np.int64))
        elif op == "gt":
            regs.append((regs[args[0]] > regs[args[1]]).astype(np.int64))
        elif op == "ge":
            regs.append((regs[args[0]] >= regs[args[1]]).astype(np.int64))
        elif op == "and":
            regs.append(((regs[args[0]] != 0) & (regs[args[1]] != 0)).astype(np.int64))
        elif op == "or":
            regs.append(((regs[args[0]] != 0) | (regs[args[1]] != 0)).astype(np.int64))
        elif op == "where":
            regs.append(np.where(regs[args[0]] != 0, regs[args[1]], regs[args[2]]))
        else:
            raise SandboxViolation(f"Unknown SIMD SSA op: {op}")

    return regs[compiled.output_reg], zero_div_mask


def _eval_ssa_object_bigint(
    compiled: CompiledVectorAST,
    cols: Mapping[str, list[int]],
    n_rows: int,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Exact arbitrary-precision Python-int object-array fallback for expressions exceeding int64."""
    regs: list[np.ndarray] = []
    zero_div_mask: np.ndarray | None = None

    for instr in compiled.instructions:
        op = instr.op
        args = instr.args
        if op == "const":
            val = int(args[0])
            regs.append(np.fromiter((val for _ in range(n_rows)), dtype=object, count=n_rows))
        elif op == "const_flt":
            val_f = float(args[0])
            regs.append(np.fromiter((val_f for _ in range(n_rows)), dtype=object, count=n_rows))
        elif op == "var":
            vals = cols[args[0]]
            regs.append(np.array(vals, dtype=object))
        elif op == "usub":
            src = regs[args[0]]
            regs.append(np.array([-x for x in src], dtype=object))
        elif op == "uadd":
            regs.append(regs[args[0]])
        elif op == "not":
            src = regs[args[0]]
            regs.append(np.array([0 if x else 1 for x in src], dtype=object))
        elif op == "add":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([x + y for x, y in zip(a, b)], dtype=object))
        elif op == "sub":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([x - y for x, y in zip(a, b)], dtype=object))
        elif op == "mul":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([x * y for x, y in zip(a, b)], dtype=object))
        elif op == "pow":
            base = regs[args[0]]
            exp = int(args[1])
            regs.append(np.array([x**exp for x in base], dtype=object))
        elif op == "floordiv":
            a, b = regs[args[0]], regs[args[1]]
            out_list: list[Any] = []
            bad_indices: list[int] = []
            for idx, (x, y) in enumerate(zip(a, b)):
                if y == 0:
                    bad_indices.append(idx)
                    out_list.append(0)
                else:
                    out_list.append(x // y)
            if bad_indices:
                bmask = np.zeros(n_rows, dtype=bool)
                bmask[bad_indices] = True
                zero_div_mask = bmask if zero_div_mask is None else (zero_div_mask | bmask)
            regs.append(np.array(out_list, dtype=object))
        elif op == "mod":
            a, b = regs[args[0]], regs[args[1]]
            out_list = []
            bad_indices = []
            for idx, (x, y) in enumerate(zip(a, b)):
                if y == 0:
                    bad_indices.append(idx)
                    out_list.append(0)
                else:
                    out_list.append(x % y)
            if bad_indices:
                bmask = np.zeros(n_rows, dtype=bool)
                bmask[bad_indices] = True
                zero_div_mask = bmask if zero_div_mask is None else (zero_div_mask | bmask)
            regs.append(np.array(out_list, dtype=object))
        elif op == "eq":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if x == y else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "ne":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if x != y else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "lt":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if x < y else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "le":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if x <= y else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "gt":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if x > y else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "ge":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if x >= y else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "and":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if (x and y) else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "or":
            a, b = regs[args[0]], regs[args[1]]
            regs.append(np.array([1 if (x or y) else 0 for x, y in zip(a, b)], dtype=object))
        elif op == "where":
            c, t, e = regs[args[0]], regs[args[1]], regs[args[2]]
            regs.append(np.array([tv if cv else ev for cv, tv, ev in zip(c, t, e)], dtype=object))
        else:
            raise SandboxViolation(f"Unknown bigint SSA op: {op}")

    return regs[compiled.output_reg], zero_div_mask


class VectorizedASTCompiler:
    """LRU-cached NumPy SIMD AST evaluator with automatic arbitrary-precision int64 overflow fallback."""

    def __init__(self, max_cache_entries: int = 2048) -> None:
        self.max_cache_entries = max(16, int(max_cache_entries))
        self._cache: OrderedDict[tuple[str, str], CompiledVectorAST] = OrderedDict()
        self.simd_int64_batches: int = 0
        self.overflow_fallback_count: int = 0
        self.cache_hits: int = 0
        self.cache_misses: int = 0
        self.parity_probes_checked: int = 0
        self.parity_mismatches: int = 0

    def reset_telemetry(self) -> None:
        self.simd_int64_batches = 0
        self.overflow_fallback_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.parity_probes_checked = 0
        self.parity_mismatches = 0

    def telemetry(self) -> dict[str, int]:
        return {
            "cache_size": len(self._cache),
            "cache_hits": int(self.cache_hits),
            "cache_misses": int(self.cache_misses),
            "simd_int64_batches": int(self.simd_int64_batches),
            "overflow_fallback_count": int(self.overflow_fallback_count),
            "parity_probes_checked": int(self.parity_probes_checked),
            "parity_mismatches": int(self.parity_mismatches),
        }

    def compile(
        self,
        tree_or_expr: ast.Expression | str,
        concept_library: ConceptLibrary | None = None,
    ) -> CompiledVectorAST:
        """Validate, inline ConceptLibrary calls, lower to CSE SSA, and cache the compiled AST."""
        str_key: tuple[str, tuple[tuple[str, str], ...]] | None = None
        if isinstance(tree_or_expr, str):
            str_key = (
                tree_or_expr,
                () if (concept_library is None or len(concept_library) == 0) else concept_library._sig,
            )
            str_hit = _STR_SSA_CACHE.get(str_key)
            if str_hit is not None:
                cache_key = (str_hit.expr_key, str_hit.closure_digest)
                if cache_key in self._cache:
                    self.cache_hits += 1
                    self._cache.move_to_end(cache_key)
                    return str_hit
                self.cache_misses += 1
                self._cache[cache_key] = str_hit
                while len(self._cache) > self.max_cache_entries:
                    self._cache.popitem(last=False)
                return str_hit
            orig_tree = validate_and_parse(tree_or_expr, concept_library=concept_library)
        else:
            orig_tree = tree_or_expr

        dump_str = _cached_ast_dump(orig_tree)
        if concept_library is None or len(concept_library) == 0 or "Call(" not in dump_str:
            closure: dict[str, str] = {}
            closure_digest = _EMPTY_CLOSURE_SHA256
        else:
            cd_key = (dump_str, concept_library._sig)
            cd_cached = _CLOSURE_DIGEST_CACHE.get(cd_key)
            if cd_cached is not None:
                closure, closure_digest = cd_cached
            else:
                closure = _collect_concept_closure(orig_tree, concept_library)
                closure_digest = hashlib.sha256(
                    "|".join(f"{k}:{v}" for k, v in sorted(closure.items())).encode("utf-8")
                ).hexdigest()
                if len(_CLOSURE_DIGEST_CACHE) > 8192:
                    _CLOSURE_DIGEST_CACHE.clear()
                _CLOSURE_DIGEST_CACHE[cd_key] = (closure, closure_digest)
        cache_key = (dump_str, closure_digest)

        cached = self._cache.get(cache_key)
        if cached is not None:
            self.cache_hits += 1
            self._cache.move_to_end(cache_key)
            if str_key is not None:
                if len(_STR_SSA_CACHE) > 8192:
                    _STR_SSA_CACHE.clear()
                _STR_SSA_CACHE[str_key] = cached
            return cached

        self.cache_misses += 1
        compiled = _GLOBAL_SSA_CACHE.get(cache_key)
        if compiled is None:
            compiled = _lower_to_ssa_direct(orig_tree, concept_library, closure)
            if len(_GLOBAL_SSA_CACHE) > 8192:
                _GLOBAL_SSA_CACHE.clear()
            _GLOBAL_SSA_CACHE[cache_key] = compiled
        if str_key is not None:
            if len(_STR_SSA_CACHE) > 8192:
                _STR_SSA_CACHE.clear()
            _STR_SSA_CACHE[str_key] = compiled
        self._cache[cache_key] = compiled
        while len(self._cache) > self.max_cache_entries:
            self._cache.popitem(last=False)
        return compiled

    def choose_execution_mode(
        self,
        compiled: CompiledVectorAST,
        col_bounds: Mapping[str, tuple[int, int]],
    ) -> str:
        """Return ``'simd_int64'`` iff static interval analysis proves ``|reg| < 2**62``."""
        return "simd_int64" if _check_safe_int64_bounds(compiled, col_bounds) else "object_bigint"

    def eval_batch_array(
        self,
        tree_or_expr: ast.Expression | str,
        envs: Sequence[Mapping[str, int]],
        concept_library: ConceptLibrary | None = None,
        *,
        return_meta: bool = False,
    ) -> np.ndarray | tuple[np.ndarray, dict[str, Any]]:
        """Evaluate ``tree_or_expr`` across ``envs`` using int64 SIMD or object-bigint fallback."""
        compiled = self.compile(tree_or_expr, concept_library=concept_library)
        n_rows = len(envs)
        if n_rows == 0:
            empty = np.empty(0, dtype=np.int64)
            if return_meta:
                return empty, {"mode": "simd_int64", "rows": 0, "overflow_fallback": False}
            return empty

        cols_py: dict[str, list[int]] = {}
        col_bounds: dict[str, tuple[int, int]] = {}
        for var in compiled.var_names:
            try:
                vals = [int(env[var]) for env in envs]
            except KeyError as exc:
                raise SandboxViolation(f"Unbound identifier in AST: '{var}'") from exc
            cols_py[var] = vals
            col_bounds[var] = (min(vals), max(vals))

        mode = self.choose_execution_mode(compiled, col_bounds)
        if mode == "simd_int64":
            self.simd_int64_batches += 1
            np_cols = {v: np.asarray(vals, dtype=np.int64) for v, vals in cols_py.items()}
            out_arr, zero_div_mask = _eval_ssa_int64(compiled, np_cols, n_rows)
            overflow_fb = False
        else:
            self.overflow_fallback_count += 1
            out_arr, zero_div_mask = _eval_ssa_object_bigint(compiled, cols_py, n_rows)
            overflow_fb = True

        # Preserve exact guarded/short-circuit ZeroDivisionError semantics against safe_eval_ast.
        if zero_div_mask is not None and np.any(zero_div_mask):
            bad_rows = np.nonzero(zero_div_mask)[0]
            if out_arr.dtype != object and len(bad_rows) > 0:
                out_arr = out_arr.astype(object)
            for r_idx in bad_rows:
                i = int(r_idx)
                out_arr[i] = safe_eval_ast(
                    compiled.orig_tree,
                    envs[i],
                    concept_library=concept_library,
                )

        if return_meta:
            return out_arr, {
                "mode": mode,
                "rows": n_rows,
                "overflow_fallback": overflow_fb,
                "ssa_registers": len(compiled.instructions),
            }
        return out_arr

    def eval_batch(
        self,
        tree_or_expr: ast.Expression | str,
        envs: Sequence[Mapping[str, int]],
        concept_library: ConceptLibrary | None = None,
    ) -> list[int]:
        """Evaluate ``tree_or_expr`` across ``envs`` and return exact Python ``int`` values."""
        arr = self.eval_batch_array(tree_or_expr, envs, concept_library=concept_library)
        assert isinstance(arr, np.ndarray)
        return [int(x) for x in arr.tolist()]

    def verify_parity_against_safe_eval(
        self,
        tree_or_expr: ast.Expression | str,
        envs: Sequence[Mapping[str, int]],
        concept_library: ConceptLibrary | None = None,
    ) -> dict[str, Any]:
        """Verify bit-for-bit equality between ``VectorizedASTCompiler`` and ``safe_eval_ast``."""
        compiled = self.compile(tree_or_expr, concept_library=concept_library)
        simd_arr, meta = self.eval_batch_array(
            compiled.orig_tree,
            envs,
            concept_library=concept_library,
            return_meta=True,
        )
        assert isinstance(simd_arr, np.ndarray)
        simd_vals = [int(x) for x in simd_arr.tolist()]
        ref_vals = [
            safe_eval_ast(compiled.orig_tree, env, concept_library=concept_library)
            for env in envs
        ]
        mismatches = sum(1 for a, b in zip(simd_vals, ref_vals) if a != b)
        self.parity_probes_checked += len(envs)
        self.parity_mismatches += mismatches
        return {
            "probes_checked": len(envs),
            "mismatches": mismatches,
            "bit_exact": mismatches == 0,
            "mode": str(meta["mode"]),
            "overflow_fallback": bool(meta["overflow_fallback"]),
            "ssa_registers": int(meta["ssa_registers"]),
        }


DEFAULT_SIMD_COMPILER = VectorizedASTCompiler()

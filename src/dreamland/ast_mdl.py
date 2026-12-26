"""Hermetic Python 3.12 AST validator, ConceptLibrary, step-counted evaluator, MDL meter, and mutant generator."""

from __future__ import annotations

import ast
import builtins
import copy
import hashlib
import json
import keyword
import math
import re
import textwrap
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

ALLOWED_CANDIDATE_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Compare,
    ast.BoolOp,
    ast.IfExp,
    ast.Constant,
    ast.Name,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.USub,
    ast.UAdd,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.And,
    ast.Or,
    ast.Not,
)

ZERO_INFO_AST_MARKERS = (
    ast.Module,
    ast.Expression,
    ast.expr_context,
    ast.operator,
    ast.unaryop,
    ast.cmpop,
    ast.boolop,
)

_MAX_POW_EXPONENT = 8
_BUILTIN_NAMES = frozenset(dir(builtins))
_SAFE_BUILTINS: dict[str, Any] = {
    "range": range,
    "abs": abs,
    "min": min,
    "max": max,
    "int": int,
    "bool": bool,
}


class SandboxViolation(Exception):
    """Raised when an untrusted candidate AST or runtime invariant violates safety bounds."""


@dataclass(frozen=True)
class CrystallizedConcept:
    """Verified, pure, acyclic AST concept callable via ``ast.Call`` inside ``ConceptLibrary``."""

    concept_id: str
    arg_names: tuple[str, ...]
    body_expr: str
    body_tree: ast.Expression
    body_mdl_bits: float
    canonical_sha256: str
    description: str = ""


_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CRYSTALLIZED_CONCEPT_CACHE: dict[tuple[Any, ...], CrystallizedConcept] = {}
_VALIDATED_AST_CACHE: dict[tuple[str, tuple[tuple[str, str], ...]], ast.Expression] = {}


def _cached_ast_dump(node: ast.AST) -> str:
    """Return cached canonical AST dump string without attributes (safe under deepcopy via id check)."""
    pair = getattr(node, "_dreamland_dump_pair", None)
    if pair is not None and pair[0] == id(node):
        return pair[1]
    dumped = ast.dump(node, include_attributes=False)
    try:
        node._dreamland_dump_pair = (id(node), dumped)  # type: ignore[attr-defined]
    except AttributeError:
        pass
    return dumped


class ConceptLibrary:
    """Registry of previously verified pure-whitelist AST functions permitting safe ``ast.Call``."""

    def __init__(self) -> None:
        self._concepts: dict[str, CrystallizedConcept] = {}
        self._sig: tuple[tuple[str, str], ...] = ()

    def __contains__(self, concept_id: object) -> bool:
        return isinstance(concept_id, str) and concept_id in self._concepts

    def __len__(self) -> int:
        return len(self._concepts)

    def __getitem__(self, concept_id: str) -> CrystallizedConcept:
        return self._concepts[concept_id]

    def get(self, concept_id: str) -> CrystallizedConcept | None:
        return self._concepts.get(concept_id)

    def names(self) -> list[str]:
        return list(self._concepts.keys())

    def values(self) -> list[CrystallizedConcept]:
        return list(self._concepts.values())

    def _validate_identifier(self, name: str, label: str) -> None:
        if (
            not isinstance(name, str)
            or not name.isidentifier()
            or keyword.iskeyword(name)
            or name.startswith("__")
            or name in _BUILTIN_NAMES
        ):
            raise SandboxViolation(f"Disallowed {label} identifier: {name!r}")

    def _check_closed_body(self, body_tree: ast.Expression, allowed_args: set[str]) -> None:
        """Verify every variable reference is bound by ``allowed_args`` (strict DAG, zero globals)."""

        def _walk(node: ast.AST) -> None:
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name) or node.func.id not in self._concepts:
                    raise SandboxViolation("ast.Call target must be a registered ConceptLibrary symbol")
                if node.keywords:
                    raise SandboxViolation("Keyword arguments are disallowed in concept calls")
                for arg in node.args:
                    _walk(arg)
                return
            if isinstance(node, ast.Name):
                if node.id not in allowed_args:
                    raise SandboxViolation(f"Free variable '{node.id}' disallowed in concept definition")
                return
            for child in ast.iter_child_nodes(node):
                _walk(child)

        _walk(body_tree)

    def register(
        self,
        concept_id: str,
        arg_names: Sequence[str],
        body_expr: str,
        *,
        description: str = "",
    ) -> CrystallizedConcept:
        """Validate, hash, meter, and register a pure acyclic concept in this library."""
        self._validate_identifier(concept_id, "concept")
        if concept_id in self._concepts:
            raise SandboxViolation(f"Concept '{concept_id}' is already registered")
        params = tuple(arg_names)
        if len(set(params)) != len(params):
            raise SandboxViolation(f"Duplicate argument names in concept '{concept_id}': {params!r}")
        for param in params:
            self._validate_identifier(param, "parameter")

        clean_body = body_expr.strip()
        dep_sig = tuple(
            (tok, self._concepts[tok].canonical_sha256)
            for tok in sorted(set(_IDENT_RE.findall(clean_body)))
            if tok in self._concepts
        )
        c_key = (concept_id, params, clean_body, description, dep_sig)
        cached_concept = _CRYSTALLIZED_CONCEPT_CACHE.get(c_key)
        if cached_concept is not None:
            self._concepts[concept_id] = cached_concept
            self._sig = (*self._sig, (concept_id, cached_concept.canonical_sha256))
            return cached_concept

        body_tree = validate_and_parse(body_expr, concept_library=self)
        self._check_closed_body(body_tree, set(params))

        mdl_bits = compute_semantic_mdl_bits(body_tree, concept_library=self)
        digest_payload = (
            f"{concept_id}({','.join(params)})::"
            f"{_cached_ast_dump(body_tree)}"
        )
        sha256 = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()
        concept = CrystallizedConcept(
            concept_id=concept_id,
            arg_names=params,
            body_expr=clean_body,
            body_tree=body_tree,
            body_mdl_bits=mdl_bits,
            canonical_sha256=sha256,
            description=description,
        )
        if len(_CRYSTALLIZED_CONCEPT_CACHE) > 4096:
            _CRYSTALLIZED_CONCEPT_CACHE.clear()
        _CRYSTALLIZED_CONCEPT_CACHE[c_key] = concept
        self._concepts[concept_id] = concept
        self._sig = (*self._sig, (concept_id, concept.canonical_sha256))
        return concept

    def to_dict(self) -> dict[str, dict[str, Any]]:
        """Serialize concept definitions in strict JSON-compatible dictionary format."""
        return {
            cid: {
                "arg_names": list(c.arg_names),
                "ast_expr": c.body_expr,
                "mdl_bits": round(c.body_mdl_bits, 4),
                "sha256": c.canonical_sha256,
                "description": c.description,
            }
            for cid, c in self._concepts.items()
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Mapping[str, Any]]) -> ConceptLibrary:
        """Rehydrate a ``ConceptLibrary`` in dependency order with full AST re-validation."""
        normalized: dict[str, Mapping[str, Any]] = {str(k): v for k, v in data.items()}
        snap_key = json.dumps(
            {k: dict(v) for k, v in normalized.items()},
            sort_keys=True,
        )
        cached_tuple = _CONCEPT_LIB_SNAPSHOT_CACHE.get(snap_key)
        if cached_tuple is not None:
            lib = cls()
            lib._concepts = {c.concept_id: c for c in cached_tuple}
            lib._sig = tuple((c.concept_id, c.canonical_sha256) for c in cached_tuple)
            return lib

        lib = cls()
        deps: dict[str, set[str]] = {}
        for cid, entry in normalized.items():
            try:
                parsed = ast.parse(str(entry["ast_expr"]), mode="eval")
                deps[cid] = {
                    n.func.id
                    for n in ast.walk(parsed)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in normalized
                }
            except (SyntaxError, KeyError, TypeError):
                deps[cid] = set()

        order: list[str] = []
        visited: set[str] = set()
        visiting: set[str] = set()

        def _visit_dep(cid: str) -> None:
            if cid in visited or cid in visiting:
                return
            visiting.add(cid)
            for dep_id in sorted(deps.get(cid, ())):
                _visit_dep(dep_id)
            visiting.discard(cid)
            visited.add(cid)
            order.append(cid)

        for cid in normalized:
            _visit_dep(cid)

        pending: dict[str, Mapping[str, Any]] = {cid: normalized[cid] for cid in order}
        while pending:
            progressed = False
            last_exc: Exception | None = None
            for cid in list(pending.keys()):
                entry = pending[cid]
                try:
                    lib.register(
                        cid,
                        list(entry.get("arg_names", ["n"])),
                        str(entry["ast_expr"]),
                        description=str(entry.get("description", "")),
                    )
                except SandboxViolation as exc:
                    last_exc = exc
                    continue
                del pending[cid]
                progressed = True
            if not progressed:
                assert last_exc is not None
                raise last_exc
        if len(_CONCEPT_LIB_SNAPSHOT_CACHE) > 512:
            _CONCEPT_LIB_SNAPSHOT_CACHE.clear()
        _CONCEPT_LIB_SNAPSHOT_CACHE[snap_key] = tuple(lib._concepts.values())
        return lib


_CONCEPT_LIB_SNAPSHOT_CACHE: dict[str, tuple[CrystallizedConcept, ...]] = {}


def validate_and_parse(
    expr_str: str,
    concept_library: ConceptLibrary | None = None,
) -> ast.Expression:
    """Parse and strictly validate a candidate Python expression AST.

    Permits ``ast.Call`` nodes exclusively when invoking previously verified,
    pure-whitelist functions registered in ``concept_library`` with positional
    arguments matching exact arity.
    """
    lib_sig = concept_library._sig if (concept_library is not None and "(" in expr_str) else ()
    v_key = (expr_str, lib_sig)
    cached_tree = _VALIDATED_AST_CACHE.get(v_key)
    if cached_tree is not None:
        return cached_tree

    try:
        tree = ast.parse(expr_str, mode="eval")
    except SyntaxError as exc:
        raise SandboxViolation(f"Syntax error in candidate expression: {exc}") from exc

    has_calls = False

    def _validate(node: ast.AST) -> None:
        nonlocal has_calls
        if isinstance(node, ast.Call):
            has_calls = True
            if concept_library is None:
                raise SandboxViolation("Disallowed AST node: Call (no ConceptLibrary provided)")
            if not isinstance(node.func, ast.Name):
                raise SandboxViolation("ast.Call must reference a bare ConceptLibrary symbol name")
            if node.keywords:
                raise SandboxViolation("Keyword arguments are disallowed in concept calls")
            concept = concept_library.get(node.func.id)
            if concept is None:
                raise SandboxViolation(f"Disallowed or unregistered callable: '{node.func.id}'")
            if len(node.args) != len(concept.arg_names):
                raise SandboxViolation(
                    f"Arity mismatch calling '{concept.concept_id}': "
                    f"expected {len(concept.arg_names)}, got {len(node.args)}"
                )
            for arg in node.args:
                _validate(arg)
            return

        if not isinstance(node, ALLOWED_CANDIDATE_NODES):
            raise SandboxViolation(f"Disallowed AST node: {type(node).__name__}")
        if isinstance(node, ast.Constant):
            if not isinstance(node.value, (bool, int, float)):
                raise SandboxViolation(f"Disallowed constant type: {type(node.value).__name__}")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if not (
                isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, int)
                and not isinstance(node.right.value, bool)
                and 0 <= node.right.value <= _MAX_POW_EXPONENT
            ):
                raise SandboxViolation(
                    f"Exponentiation restricted to non-bool integer constants in [0, {_MAX_POW_EXPONENT}]"
                )
        for child in ast.iter_child_nodes(node):
            _validate(child)

    _validate(tree)
    try:
        tree._dreamland_calls_pair = (id(tree), has_calls)  # type: ignore[attr-defined]
    except AttributeError:
        pass
    if len(_VALIDATED_AST_CACHE) > 16384:
        _VALIDATED_AST_CACHE.clear()
    _VALIDATED_AST_CACHE[v_key] = tree
    return tree


def canonical_ast_sha256(pre_tree: ast.AST, cand_tree: ast.AST) -> str:
    """Return full 64-character canonical SHA-256 hex digest over AST dumps."""
    payload = (
        f"{_cached_ast_dump(pre_tree)}::"
        f"{_cached_ast_dump(cand_tree)}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _eval_binop(op: ast.operator, left: Any, right: Any) -> Any:
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    if isinstance(op, ast.FloorDiv):
        return left // right
    if isinstance(op, ast.Mod):
        return left % right
    if isinstance(op, ast.Pow):
        if isinstance(right, bool) or not isinstance(right, int) or not (0 <= right <= _MAX_POW_EXPONENT):
            raise SandboxViolation(f"Unsafe exponent value at runtime: {right!r}")
        return left**right
    raise SandboxViolation(f"Unsupported binary operator: {type(op).__name__}")


def _eval_cmpop(op: ast.cmpop, left: Any, right: Any) -> bool:
    if isinstance(op, ast.Eq):
        return bool(left == right)
    if isinstance(op, ast.NotEq):
        return bool(left != right)
    if isinstance(op, ast.Lt):
        return bool(left < right)
    if isinstance(op, ast.LtE):
        return bool(left <= right)
    if isinstance(op, ast.Gt):
        return bool(left > right)
    if isinstance(op, ast.GtE):
        return bool(left >= right)
    raise SandboxViolation(f"Unsupported comparator: {type(op).__name__}")


_GLOBAL_CONCEPT_MEMO_BY_LIB: dict[
    tuple[tuple[str, str], ...],
    dict[tuple[str, tuple[int, ...]], tuple[int, int]],
] = {}
_GLOBAL_FAST_VAL_MEMO_BY_LIB: dict[
    tuple[tuple[str, str], ...],
    dict[tuple[str, tuple[int, ...]], int],
] = {}
_PURE_CLOSURE_BY_DUMP: dict[str, Any] = {}
_LIB_CLOSURE_BY_DUMP: dict[tuple[str, tuple[tuple[str, str], ...]], Any] = {}
_MDL_BITS_BY_DUMP: dict[tuple[str, tuple[tuple[str, str], ...]], float] = {}


def safe_eval_ast_with_steps(
    tree: ast.Expression,
    env: Mapping[str, int],
    concept_library: ConceptLibrary | None = None,
    *,
    _memo: dict[tuple[str, tuple[int, ...]], tuple[int, int]] | None = None,
) -> tuple[int, int]:
    """Deterministically evaluate a validated AST without ``eval`` and count operational steps."""
    steps = 0
    if _memo is not None:
        memo = _memo
    elif concept_library is not None and len(concept_library) > 0:
        lib_sig = concept_library._sig
        cached_memo = _GLOBAL_CONCEPT_MEMO_BY_LIB.get(lib_sig)
        if cached_memo is None:
            if len(_GLOBAL_CONCEPT_MEMO_BY_LIB) > 128:
                _GLOBAL_CONCEPT_MEMO_BY_LIB.clear()
            cached_memo = {}
            _GLOBAL_CONCEPT_MEMO_BY_LIB[lib_sig] = cached_memo
        elif len(cached_memo) > 32768:
            cached_memo.clear()
        memo = cached_memo
    else:
        memo = {}

    def _visit(node: ast.AST) -> Any:
        nonlocal steps
        if isinstance(node, ast.Expression):
            return _visit(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise SandboxViolation(f"Unbound identifier in AST: '{node.id}'")
            return env[node.id]
        if isinstance(node, ast.Call):
            if concept_library is None or not isinstance(node.func, ast.Name) or node.keywords:
                raise SandboxViolation("Unsafe ast.Call encountered during evaluation")
            concept = concept_library.get(node.func.id)
            if concept is None or len(node.args) != len(concept.arg_names):
                raise SandboxViolation(f"Invalid concept call during evaluation: '{node.func.id}'")
            arg_vals = [_visit(arg) for arg in node.args]
            arg_tuple = tuple(int(val) for val in arg_vals)
            cache_key = (concept.concept_id, arg_tuple)
            steps += 1
            cached = memo.get(cache_key)
            if cached is not None:
                result, body_steps = cached
                steps += body_steps
                return result
            local_env = {param: int(val) for param, val in zip(concept.arg_names, arg_tuple)}
            result, body_steps = safe_eval_ast_with_steps(
                concept.body_tree,
                local_env,
                concept_library=concept_library,
                _memo=memo,
            )
            memo[cache_key] = (result, body_steps)
            steps += body_steps
            return result
        if isinstance(node, ast.UnaryOp):
            operand = _visit(node.operand)
            steps += 1
            if isinstance(node.op, ast.USub):
                return -operand
            if isinstance(node.op, ast.UAdd):
                return +operand
            if isinstance(node.op, ast.Not):
                return not operand
            raise SandboxViolation(f"Unsupported unary operator: {type(node.op).__name__}")
        if isinstance(node, ast.BinOp):
            left = _visit(node.left)
            right = _visit(node.right)
            steps += 1
            return _eval_binop(node.op, left, right)
        if isinstance(node, ast.Compare):
            left = _visit(node.left)
            for op, comp in zip(node.ops, node.comparators):
                right = _visit(comp)
                steps += 1
                if not _eval_cmpop(op, left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                result: Any = True
                for value_node in node.values:
                    result = _visit(value_node)
                    steps += 1
                    if not result:
                        return False
                return bool(result)
            if isinstance(node.op, ast.Or):
                result = False
                for value_node in node.values:
                    result = _visit(value_node)
                    steps += 1
                    if result:
                        return True
                return bool(result)
            raise SandboxViolation(f"Unsupported boolean operator: {type(node.op).__name__}")
        if isinstance(node, ast.IfExp):
            cond = _visit(node.test)
            steps += 1
            return _visit(node.body) if cond else _visit(node.orelse)
        raise SandboxViolation(f"Disallowed AST node during evaluation: {type(node).__name__}")

    value = _visit(tree)
    return int(value), steps


_UNSET = object()


def _compile_pure_closure(tree: ast.Expression) -> Any:
    """Compile a pure call-free validated AST into nested Python closures without eval."""

    def _build(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _build(node.body)
        if isinstance(node, ast.Constant):
            val = node.value
            if not isinstance(val, (bool, int, float)):
                return None
            return lambda _env, _v=val: _v
        if isinstance(node, ast.Name):
            name = node.id

            def _get(env: Mapping[str, int], _k: str = name) -> Any:
                try:
                    return env[_k]
                except KeyError as exc:
                    raise SandboxViolation(f"Unbound identifier in AST: '{_k}'") from exc

            return _get
        if isinstance(node, ast.UnaryOp):
            inner = _build(node.operand)
            if inner is None:
                return None
            op = node.op
            if isinstance(op, ast.USub):
                return lambda env, _i=inner: -_i(env)
            if isinstance(op, ast.UAdd):
                return lambda env, _i=inner: +_i(env)
            if isinstance(op, ast.Not):
                return lambda env, _i=inner: not _i(env)
            return None
        if isinstance(node, ast.BinOp):
            left_fn = _build(node.left)
            if left_fn is None:
                return None
            op = node.op
            if isinstance(op, ast.Pow):
                if (
                    isinstance(node.right, ast.Constant)
                    and type(node.right.value) is int
                    and 0 <= node.right.value <= _MAX_POW_EXPONENT
                ):
                    exp_val = node.right.value
                    return lambda env, _l=left_fn, _e=exp_val: _l(env) ** _e
                return None
            right_fn = _build(node.right)
            if right_fn is None:
                return None
            if isinstance(op, ast.Add):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) + _r(env)
            if isinstance(op, ast.Sub):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) - _r(env)
            if isinstance(op, ast.Mult):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) * _r(env)
            if isinstance(op, ast.FloorDiv):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) // _r(env)
            if isinstance(op, ast.Mod):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) % _r(env)
            return None
        if isinstance(node, ast.Compare):
            left_fn = _build(node.left)
            if left_fn is None:
                return None
            pairs: list[tuple[type[ast.cmpop], Any]] = []
            for op, comp in zip(node.ops, node.comparators):
                if not isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                    return None
                comp_fn = _build(comp)
                if comp_fn is None:
                    return None
                pairs.append((type(op), comp_fn))
            if len(pairs) == 1:
                op_t, r_fn = pairs[0]
                if op_t is ast.Eq:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) == _r(env)
                if op_t is ast.NotEq:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) != _r(env)
                if op_t is ast.Lt:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) < _r(env)
                if op_t is ast.LtE:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) <= _r(env)
                if op_t is ast.Gt:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) > _r(env)
                return lambda env, _l=left_fn, _r=r_fn: _l(env) >= _r(env)

            def _cmp_chain(env: Mapping[str, int], _l=left_fn, _ps=tuple(pairs)) -> bool:
                lv = _l(env)
                for op_t, r_fn in _ps:
                    rv = r_fn(env)
                    if op_t is ast.Eq:
                        ok = lv == rv
                    elif op_t is ast.NotEq:
                        ok = lv != rv
                    elif op_t is ast.Lt:
                        ok = lv < rv
                    elif op_t is ast.LtE:
                        ok = lv <= rv
                    elif op_t is ast.Gt:
                        ok = lv > rv
                    else:
                        ok = lv >= rv
                    if not ok:
                        return False
                    lv = rv
                return True

            return _cmp_chain
        if isinstance(node, ast.BoolOp):
            val_fns = [_build(v) for v in node.values]
            if any(fn is None for fn in val_fns):
                return None
            vf_t = tuple(val_fns)
            if isinstance(node.op, ast.And):
                def _and(env: Mapping[str, int], _fs=vf_t) -> bool:
                    res: Any = True
                    for fn in _fs:
                        res = fn(env)
                        if not res:
                            return False
                    return bool(res)
                return _and
            if isinstance(node.op, ast.Or):
                def _or(env: Mapping[str, int], _fs=vf_t) -> bool:
                    res: Any = False
                    for fn in _fs:
                        res = fn(env)
                        if res:
                            return True
                    return bool(res)
                return _or
            return None
        if isinstance(node, ast.IfExp):
            test_fn = _build(node.test)
            body_fn = _build(node.body)
            else_fn = _build(node.orelse)
            if test_fn is None or body_fn is None or else_fn is None:
                return None
            return lambda env, _t=test_fn, _b=body_fn, _e=else_fn: _b(env) if _t(env) else _e(env)
        return None

    return _build(tree)


def _compile_lib_closure(
    tree: ast.Expression,
    concept_library: ConceptLibrary,
    val_memo: dict[tuple[str, tuple[int, ...]], int],
) -> Any:
    """Compile a validated AST with ConceptLibrary calls into nested Python closures without eval."""
    lib_sig = concept_library._sig

    def _build(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _build(node.body)
        if isinstance(node, ast.Constant):
            val = node.value
            if not isinstance(val, (bool, int, float)):
                return None
            return lambda _env, _v=val: _v
        if isinstance(node, ast.Name):
            name = node.id

            def _get(env: Mapping[str, int], _k: str = name) -> Any:
                try:
                    return env[_k]
                except KeyError as exc:
                    raise SandboxViolation(f"Unbound identifier in AST: '{_k}'") from exc

            return _get
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                return None
            concept = concept_library.get(node.func.id)
            if concept is None or len(node.args) != len(concept.arg_names):
                return None
            arg_fns = [_build(arg) for arg in node.args]
            if any(fn is None for fn in arg_fns):
                return None
            body_tree = concept.body_tree
            bkey = (_cached_ast_dump(body_tree), lib_sig)
            if bkey in _LIB_CLOSURE_BY_DUMP:
                body_fn = _LIB_CLOSURE_BY_DUMP[bkey]
            else:
                body_fn = _compile_lib_closure(body_tree, concept_library, val_memo)
                if len(_LIB_CLOSURE_BY_DUMP) > 16384:
                    _LIB_CLOSURE_BY_DUMP.clear()
                _LIB_CLOSURE_BY_DUMP[bkey] = body_fn
            if body_fn is None:
                return None
            afns_t = tuple(arg_fns)
            cid = concept.concept_id
            anames_t = tuple(concept.arg_names)

            def _call(
                env: Mapping[str, int],
                _afns=afns_t,
                _cid: str = cid,
                _anames=anames_t,
                _bfn=body_fn,
                _memo=val_memo,
            ) -> int:
                arg_tuple = tuple(int(fn(env)) for fn in _afns)
                ck = (_cid, arg_tuple)
                cached = _memo.get(ck)
                if cached is not None:
                    return cached
                res = int(_bfn(dict(zip(_anames, arg_tuple))))
                if len(_memo) > 32768:
                    _memo.clear()
                _memo[ck] = res
                return res

            return _call
        if isinstance(node, ast.UnaryOp):
            inner = _build(node.operand)
            if inner is None:
                return None
            op = node.op
            if isinstance(op, ast.USub):
                return lambda env, _i=inner: -_i(env)
            if isinstance(op, ast.UAdd):
                return lambda env, _i=inner: +_i(env)
            if isinstance(op, ast.Not):
                return lambda env, _i=inner: not _i(env)
            return None
        if isinstance(node, ast.BinOp):
            left_fn = _build(node.left)
            if left_fn is None:
                return None
            op = node.op
            if isinstance(op, ast.Pow):
                if (
                    isinstance(node.right, ast.Constant)
                    and type(node.right.value) is int
                    and 0 <= node.right.value <= _MAX_POW_EXPONENT
                ):
                    exp_val = node.right.value
                    return lambda env, _l=left_fn, _e=exp_val: _l(env) ** _e
                return None
            right_fn = _build(node.right)
            if right_fn is None:
                return None
            if isinstance(op, ast.Add):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) + _r(env)
            if isinstance(op, ast.Sub):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) - _r(env)
            if isinstance(op, ast.Mult):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) * _r(env)
            if isinstance(op, ast.FloorDiv):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) // _r(env)
            if isinstance(op, ast.Mod):
                return lambda env, _l=left_fn, _r=right_fn: _l(env) % _r(env)
            return None
        if isinstance(node, ast.Compare):
            left_fn = _build(node.left)
            if left_fn is None:
                return None
            pairs: list[tuple[type[ast.cmpop], Any]] = []
            for op, comp in zip(node.ops, node.comparators):
                if not isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                    return None
                comp_fn = _build(comp)
                if comp_fn is None:
                    return None
                pairs.append((type(op), comp_fn))
            if len(pairs) == 1:
                op_t, r_fn = pairs[0]
                if op_t is ast.Eq:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) == _r(env)
                if op_t is ast.NotEq:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) != _r(env)
                if op_t is ast.Lt:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) < _r(env)
                if op_t is ast.LtE:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) <= _r(env)
                if op_t is ast.Gt:
                    return lambda env, _l=left_fn, _r=r_fn: _l(env) > _r(env)
                return lambda env, _l=left_fn, _r=r_fn: _l(env) >= _r(env)

            def _cmp_chain(env: Mapping[str, int], _l=left_fn, _ps=tuple(pairs)) -> bool:
                lv = _l(env)
                for op_t, r_fn in _ps:
                    rv = r_fn(env)
                    if op_t is ast.Eq:
                        ok = lv == rv
                    elif op_t is ast.NotEq:
                        ok = lv != rv
                    elif op_t is ast.Lt:
                        ok = lv < rv
                    elif op_t is ast.LtE:
                        ok = lv <= rv
                    elif op_t is ast.Gt:
                        ok = lv > rv
                    else:
                        ok = lv >= rv
                    if not ok:
                        return False
                    lv = rv
                return True

            return _cmp_chain
        if isinstance(node, ast.BoolOp):
            val_fns = [_build(v) for v in node.values]
            if any(fn is None for fn in val_fns):
                return None
            vf_t = tuple(val_fns)
            if isinstance(node.op, ast.And):
                def _and(env: Mapping[str, int], _fs=vf_t) -> bool:
                    res: Any = True
                    for fn in _fs:
                        res = fn(env)
                        if not res:
                            return False
                    return bool(res)
                return _and
            if isinstance(node.op, ast.Or):
                def _or(env: Mapping[str, int], _fs=vf_t) -> bool:
                    res: Any = False
                    for fn in _fs:
                        res = fn(env)
                        if res:
                            return True
                    return bool(res)
                return _or
            return None
        if isinstance(node, ast.IfExp):
            test_fn = _build(node.test)
            body_fn = _build(node.body)
            else_fn = _build(node.orelse)
            if test_fn is None or body_fn is None or else_fn is None:
                return None
            return lambda env, _t=test_fn, _b=body_fn, _e=else_fn: _b(env) if _t(env) else _e(env)
        return None

    return _build(tree)


def safe_eval_ast(
    tree: ast.Expression,
    env: Mapping[str, int],
    concept_library: ConceptLibrary | None = None,
) -> int:
    """Evaluate a validated AST and return its integer value."""
    dump_str = _cached_ast_dump(tree)
    calls_pair = getattr(tree, "_dreamland_calls_pair", None)
    has_calls = calls_pair[1] if (calls_pair is not None and calls_pair[0] == id(tree)) else ("Call(" in dump_str)
    if concept_library is None or not has_calls:
        if dump_str in _PURE_CLOSURE_BY_DUMP:
            pure_fn = _PURE_CLOSURE_BY_DUMP[dump_str]
        else:
            pure_fn = _compile_pure_closure(tree)
            if len(_PURE_CLOSURE_BY_DUMP) > 16384:
                _PURE_CLOSURE_BY_DUMP.clear()
            _PURE_CLOSURE_BY_DUMP[dump_str] = pure_fn
        if pure_fn is not None:
            return int(pure_fn(env))
    elif len(concept_library) > 0:
        lib_sig = concept_library._sig
        lkey = (dump_str, lib_sig)
        if lkey in _LIB_CLOSURE_BY_DUMP:
            lib_fn = _LIB_CLOSURE_BY_DUMP[lkey]
        else:
            if len(_GLOBAL_FAST_VAL_MEMO_BY_LIB) > 128:
                _GLOBAL_FAST_VAL_MEMO_BY_LIB.clear()
            val_memo = _GLOBAL_FAST_VAL_MEMO_BY_LIB.setdefault(lib_sig, {})
            lib_fn = _compile_lib_closure(tree, concept_library, val_memo)
            if len(_LIB_CLOSURE_BY_DUMP) > 16384:
                _LIB_CLOSURE_BY_DUMP.clear()
            _LIB_CLOSURE_BY_DUMP[lkey] = lib_fn
        if lib_fn is not None:
            return int(lib_fn(env))
    val, _ = safe_eval_ast_with_steps(tree, env, concept_library=concept_library)
    return val


def compute_semantic_mdl_bits(
    tree: ast.AST,
    concept_library: ConceptLibrary | None = None,
) -> float:
    """Compute symmetric semantic AST description length skipping zero-field AST markers.

    Calls to registered concepts in ``concept_library`` are metered at compressed
    call-site pointer cost rather than re-paying for the crystallized body AST.
    """
    lib_sig = concept_library._sig if (concept_library is not None and len(concept_library) > 0) else ()
    mdl_key = (_cached_ast_dump(tree), lib_sig)
    cached_bits = _MDL_BITS_BY_DUMP.get(mdl_key)
    if cached_bits is not None:
        return cached_bits

    grammar_bits = math.log2(len(ALLOWED_CANDIDATE_NODES))

    def _mdl_walk(node: ast.AST) -> float:
        if (
            isinstance(node, ast.Call)
            and concept_library is not None
            and isinstance(node.func, ast.Name)
            and node.func.id in concept_library
            and not node.keywords
        ):
            symbol_bits = math.log2(2.0 + len(concept_library))
            return grammar_bits + symbol_bits + sum(_mdl_walk(arg) for arg in node.args)

        if isinstance(node, ZERO_INFO_AST_MARKERS):
            return sum(_mdl_walk(child) for child in ast.iter_child_nodes(node))

        cost = grammar_bits
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                cost += 1.0
            elif isinstance(node.value, (int, float)):
                cost += 1.0 + math.log2(1.0 + abs(float(node.value)))
        elif isinstance(node, (ast.Name, ast.arg)):
            cost += 3.0
        for child in ast.iter_child_nodes(node):
            cost += _mdl_walk(child)
        return cost

    out_bits = _mdl_walk(tree)
    if len(_MDL_BITS_BY_DUMP) > 16384:
        _MDL_BITS_BY_DUMP.clear()
    _MDL_BITS_BY_DUMP[mdl_key] = out_bits
    return out_bits


def compute_total_mdl_score(
    ast_bits: float,
    total_op_steps: int,
    step_weight: float = 1.0,
) -> float:
    """Combine static AST bit length with logarithmic dynamic operational step cost."""
    return float(ast_bits) + float(step_weight) * math.log2(1.0 + max(0, int(total_op_steps)))


class _StepInstrumentingTransformer(ast.NodeTransformer):
    """Instrument a reference specification AST copy to count runtime operational steps."""

    def _tick_call(self, expr: ast.expr, amount: int = 1) -> ast.Call:
        return ast.Call(
            func=ast.Name(id="__dl_tick__", ctx=ast.Load()),
            args=[expr, ast.Constant(value=amount)],
            keywords=[],
        )

    def _inc_stmt(self, amount: int = 1) -> ast.Expr:
        return ast.Expr(
            value=ast.Call(
                func=ast.Name(id="__dl_inc__", ctx=ast.Load()),
                args=[ast.Constant(value=amount)],
                keywords=[],
            )
        )

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        return self._tick_call(node)

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
        self.generic_visit(node)
        return self._tick_call(node)

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        return self._tick_call(node, max(1, len(node.ops)))

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        return self._tick_call(node, max(1, len(node.values) - 1))

    def visit_IfExp(self, node: ast.IfExp) -> ast.AST:
        self.generic_visit(node)
        node.test = self._tick_call(node.test)
        return node

    def visit_If(self, node: ast.If) -> ast.AST:
        self.generic_visit(node)
        node.test = self._tick_call(node.test)
        return node

    def visit_For(self, node: ast.For) -> ast.AST:
        self.generic_visit(node)
        node.body.insert(0, self._inc_stmt())
        return node

    def visit_While(self, node: ast.While) -> ast.AST:
        self.generic_visit(node)
        node.test = self._tick_call(node.test)
        node.body.insert(0, self._inc_stmt())
        return node


@dataclass(frozen=True)
class ReferenceSpec:
    """Compiled reference oracle paired with its symmetric semantic AST MDL bit cost."""

    fn_name: str
    ast_bits: float
    _fn: Callable[..., int]
    _step_counter: dict[str, int]
    _accepts_ext_drift: bool

    def eval_with_steps(self, env: Mapping[str, int], ext_drift: int = 0) -> tuple[int, int]:
        """Run the reference oracle on ``env`` and return ``(output, executed_op_steps)``."""
        self._step_counter["count"] = 0
        kwargs: dict[str, Any] = dict(env)
        if self._accepts_ext_drift:
            kwargs["ext_drift"] = ext_drift
        out = int(self._fn(**kwargs))
        return out, int(self._step_counter["count"])

    def __call__(self, env: Mapping[str, int], ext_drift: int = 0) -> int:
        out, _ = self.eval_with_steps(env, ext_drift=ext_drift)
        return out


_COMPILED_REF_CODE_CACHE: dict[tuple[str, str], tuple[float, bool, Any]] = {}


def compile_reference_spec(source_code: str, fn_name: str) -> ReferenceSpec:
    """Compile a self-contained Python reference function with symmetric MDL & step metering."""
    clean_src = textwrap.dedent(source_code).strip()
    cache_key = (fn_name, clean_src)
    cached = _COMPILED_REF_CODE_CACHE.get(cache_key)
    if cached is not None:
        ast_bits, accepts_ext_drift, compiled_code = cached
    else:
        ref_tree = ast.parse(clean_src, mode="exec")
        ast_bits = compute_semantic_mdl_bits(ref_tree)

        accepts_ext_drift = False
        for node in ref_tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == fn_name:
                arg_names = [a.arg for a in node.args.args] + [a.arg for a in node.args.kwonlyargs]
                accepts_ext_drift = "ext_drift" in arg_names
                break

        instrumented = _StepInstrumentingTransformer().visit(copy.deepcopy(ref_tree))
        ast.fix_missing_locations(instrumented)
        compiled_code = compile(instrumented, filename=f"<ref:{fn_name}>", mode="exec")
        if len(_COMPILED_REF_CODE_CACHE) > 512:
            _COMPILED_REF_CODE_CACHE.clear()
        _COMPILED_REF_CODE_CACHE[cache_key] = (ast_bits, accepts_ext_drift, compiled_code)

    counter: dict[str, int] = {"count": 0}

    def _dl_tick(val: Any, amount: int = 1) -> Any:
        counter["count"] += int(amount)
        return val

    def _dl_inc(amount: int = 1) -> None:
        counter["count"] += int(amount)

    exec_globals: dict[str, Any] = {
        "__builtins__": _SAFE_BUILTINS,
        "__dl_tick__": _dl_tick,
        "__dl_inc__": _dl_inc,
    }
    ns: dict[str, Any] = {}
    exec(  # noqa: S102 - restricted self-contained reference specification namespace
        compiled_code,
        exec_globals,
        ns,
    )
    fn = ns.get(fn_name)
    if not callable(fn):
        raise SandboxViolation(f"Reference function '{fn_name}' not found after compilation")
    return ReferenceSpec(
        fn_name=fn_name,
        ast_bits=ast_bits,
        _fn=fn,
        _step_counter=counter,
        _accepts_ext_drift=accepts_ext_drift,
    )


def _extract_signed_int(node: ast.AST) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return int(node.value)
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, ast.USub)
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, int)
        and not isinstance(node.operand.value, bool)
    ):
        return -int(node.operand.value)
    return None


def extract_compare_constants(tree: ast.AST) -> list[int]:
    """Extract literal integer constants appearing inside ``ast.Compare`` nodes."""
    consts: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for part in [node.left, *node.comparators]:
                signed = _extract_signed_int(part)
                if signed is not None:
                    consts.add(signed)
                for sub in ast.walk(part):
                    if (
                        isinstance(sub, ast.Constant)
                        and isinstance(sub.value, int)
                        and not isinstance(sub.value, bool)
                    ):
                        consts.add(int(sub.value))
    return sorted(consts)


def extract_ast_integer_constants(tree: ast.AST) -> list[int]:
    """Extract all non-bool integer constants anywhere in an AST."""
    consts: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            consts.add(int(node.value))
    return sorted(consts)


_MUTANT_TREE_CACHE: dict[str, tuple[ast.Expression, ...]] = {}


def _clone_ast(node: ast.AST) -> ast.AST:
    cls = type(node)
    out = cls.__new__(cls)
    for f in node._fields:
        val = getattr(node, f)
        if isinstance(val, ast.AST):
            setattr(out, f, _clone_ast(val))
        elif isinstance(val, list):
            setattr(out, f, [_clone_ast(x) if isinstance(x, ast.AST) else x for x in val])
        else:
            setattr(out, f, val)
    for a in node._attributes:
        if hasattr(node, a):
            setattr(out, a, getattr(node, a))
    return out


def generate_ast_mutants(tree: ast.Expression) -> list[ast.Expression]:
    """Generate exhaustive single-point operator, comparator, boolean, unary, constant, and call-arg mutants."""
    dump_key = _cached_ast_dump(tree)
    cached = _MUTANT_TREE_CACHE.get(dump_key)
    if cached is not None:
        return list(cached)
    mutants: list[ast.Expression] = []
    bin_swaps: dict[type[ast.operator], type[ast.operator]] = {
        ast.Add: ast.Sub,
        ast.Sub: ast.Add,
        ast.Mult: ast.Add,
        ast.FloorDiv: ast.Mult,
        ast.Mod: ast.Add,
    }
    cmp_swaps: dict[type[ast.cmpop], type[ast.cmpop]] = {
        ast.LtE: ast.Lt,
        ast.Lt: ast.LtE,
        ast.GtE: ast.Gt,
        ast.Gt: ast.GtE,
        ast.Eq: ast.NotEq,
        ast.NotEq: ast.Eq,
    }
    bool_swaps: dict[type[ast.boolop], type[ast.boolop]] = {
        ast.And: ast.Or,
        ast.Or: ast.And,
    }
    unary_swaps: dict[type[ast.unaryop], type[ast.unaryop]] = {
        ast.USub: ast.UAdd,
        ast.UAdd: ast.USub,
    }

    nodes = list(ast.walk(tree))
    for idx, node in enumerate(nodes):
        if isinstance(node, ast.BinOp) and type(node.op) in bin_swaps:
            m_tree = _clone_ast(tree)
            assert isinstance(m_tree, ast.Expression)
            target = list(ast.walk(m_tree))[idx]
            assert isinstance(target, ast.BinOp)
            target.op = bin_swaps[type(node.op)]()
            ast.fix_missing_locations(m_tree)
            mutants.append(m_tree)
        elif isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in cmp_swaps:
            m_tree = _clone_ast(tree)
            assert isinstance(m_tree, ast.Expression)
            target = list(ast.walk(m_tree))[idx]
            assert isinstance(target, ast.Compare)
            target.ops[0] = cmp_swaps[type(node.ops[0])]()
            ast.fix_missing_locations(m_tree)
            mutants.append(m_tree)
        elif isinstance(node, ast.BoolOp) and type(node.op) in bool_swaps:
            m_tree = _clone_ast(tree)
            assert isinstance(m_tree, ast.Expression)
            target = list(ast.walk(m_tree))[idx]
            assert isinstance(target, ast.BoolOp)
            target.op = bool_swaps[type(node.op)]()
            ast.fix_missing_locations(m_tree)
            mutants.append(m_tree)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in unary_swaps:
            m_tree = _clone_ast(tree)
            assert isinstance(m_tree, ast.Expression)
            target = list(ast.walk(m_tree))[idx]
            assert isinstance(target, ast.UnaryOp)
            target.op = unary_swaps[type(node.op)]()
            ast.fix_missing_locations(m_tree)
            mutants.append(m_tree)
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            m_tree = _clone_ast(tree)
            assert isinstance(m_tree, ast.Expression)
            target = list(ast.walk(m_tree))[idx]
            assert isinstance(target, ast.Constant)
            target.value = int(node.value) + 1
            ast.fix_missing_locations(m_tree)
            mutants.append(m_tree)

    if len(mutants) < 3:
        for idx, node in enumerate(nodes):
            if isinstance(node, ast.Call) and node.args:
                m_tree = _clone_ast(tree)
                assert isinstance(m_tree, ast.Expression)
                target = list(ast.walk(m_tree))[idx]
                assert isinstance(target, ast.Call)
                cloned_arg = _clone_ast(target.args[0])
                assert isinstance(cloned_arg, ast.expr)
                target.args[0] = ast.BinOp(
                    left=cloned_arg,
                    op=ast.Add(),
                    right=ast.Constant(value=1),
                )
                ast.fix_missing_locations(m_tree)
                mutants.append(m_tree)
    if len(_MUTANT_TREE_CACHE) > 4096:
        _MUTANT_TREE_CACHE.clear()
    _MUTANT_TREE_CACHE[dump_key] = tuple(mutants)
    return mutants

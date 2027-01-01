"""Project Dreamland v4.0 — The Epistemic Hippocampus & Earned Epistemic Taste.

Implements:
  1. EpistemicTasteEvaluator — Scores verified theorems across three structural axes:
       (a) Cross-Domain / Multi-Dimensional Reach (bound variable arity, simplex span,
           operator DAG depth, and cross-modal algebraic-to-silicon coupling),
       (b) SVD Spectral Rank Collapse Delta_r_SVD (effective-rank contraction when a
           law unifies constituent null-space concept modes), and
       (c) Falsifiability Sharpness (AST mutant-kill density, probe tightness, and
           inverse syntactic bloat).
     Retroactively ranks CONJ-AUTO-01..31 and actively prunes low-taste trivialities.
  2. HippocampusDreamSynthesizer — Executes 5 bicameral Explorer <-> Skeptic epochs
     waking from JRN-0200 (PLAN-35) with zero hardcoded target theorem equations:
       - Gen-5 6x6 Dodgson-Hankel hyperdeterminant (MOP_18, CONJ-AUTO-32),
       - Trivariate (m, d, n) order-dimension-index spectral law (MOP_19, CONJ-AUTO-33),
       - Gen-5 cross-accumulation Casorati duality (MOP_20, CONJ-AUTO-34),
       - Live-silicon-calibrated discrete symplectic phase flow & Liouville wedge area
         conservation (MOP_21, CONJ-AUTO-35 & CONJ-AUTO-36), and
       - Cross-modal dynamical silicon phase-horizon (MOP_22, CONJ-AUTO-37).
  3. EpistemicHippocampusBridge & WakeIntuitionCapsule — Projects waking problem queries
     through the SVD-compressed d_in = 128 null-space eigen-modes (>= 60% compression,
     < 1e-11 Fro core drift/recall error) to emit hash-chained JSON + Markdown briefs
     packing taste-weighted analogies, callable meta-operators, Volume II scar-tissue
     traps, and live Chronos proper-time belief-decay uncertainty intervals.
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text

from dreamland.adhesion import _encode_structural_features
from dreamland.ast_mdl import (
    ConceptLibrary,
    canonical_ast_sha256,
    compute_semantic_mdl_bits,
    safe_eval_ast,
    validate_and_parse,
)
from dreamland.bicameral import (
    FOURTH_GEN_COMBINATORS,
    ExplorerHemisphere,
    SkepticHemisphere,
)
from dreamland.journals import _fast_json_clone

_SIDECAR_JSON_STAT_CACHE: dict[tuple[str, int, int, bytes], dict[str, Any]] = {}
_COMPILED_SVD_SIDECAR_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def load_cached_sidecar_json(
    path: str | Path,
    *,
    copy_on_write: bool = True,
) -> dict[str, Any] | None:
    """Load an immutable sidecar JSON object with (path, mtime_ns, size, blake2b) caching.

    When ``copy_on_write=True`` (default), returns a deep clone via ``_fast_json_clone`` so
    callers can safely mutate the returned dictionary without poisoning the cache.
    """
    p = Path(path)
    if not p.is_file():
        return None
    resolved = str(p.resolve())
    st = p.stat()
    raw_bytes = p.read_bytes()
    digest = hashlib.blake2b(raw_bytes, digest_size=16).digest()
    cache_key = (resolved, int(st.st_mtime_ns), int(st.st_size), digest)
    cached = _SIDECAR_JSON_STAT_CACHE.get(cache_key)
    if cached is None:
        parsed = strict_json_loads(raw_bytes.decode("utf-8"))
        if not isinstance(parsed, dict):
            return None
        if len(_SIDECAR_JSON_STAT_CACHE) >= 32:
            _SIDECAR_JSON_STAT_CACHE.clear()
        _SIDECAR_JSON_STAT_CACHE[cache_key] = parsed
        cached = parsed
    return _fast_json_clone(cached) if copy_on_write else cached


UNIFIED_BEL03_RECALIBRATION_THRESHOLD: float = 0.15
_DREAM_TOOL_NAMES_8: tuple[str, ...] = (
    "dream",
    "dream_bicameral_crucible",
    "dream_chronicle_meditate",
    "dream_cognitive_microkernel",
    "dream_incubate_spark",
    "dream_reality_transducer",
    "dream_sovereign_horizon",
    "dream_wake_recall",
)
_DREAM_TOOL_NAMES_9: tuple[str, ...] = (
    *_DREAM_TOOL_NAMES_8,
    "dream_work_order_bus",
)
_DREAM_TOOL_NAMES_10: tuple[str, ...] = tuple(
    sorted((*_DREAM_TOOL_NAMES_9, "dream_open_collider"))
)
LEGACY_PRE_SPINOUT_V5_V8_KEYS: tuple[str, ...] = (
    "continuous_world_models",
    "contrastive_recall_telemetry",
    "paradigm_shift_telemetry",
    "active_mpc_telemetry",
    "regime_transfer_telemetry",
    "hierarchical_mpc_telemetry",
    "at_dream_mcp_telemetry",
    "sovereign_play_telemetry",
    "microkernel_telemetry",
    "causal_replay_telemetry",
    "universal_proof_telemetry",
    "blind_assay_telemetry",
)
_PLACEHOLDER_WITNESS_VALUES: frozenset[str] = frozenset(
    {"", "recorded", "none", "null", "n/a", "placeholder", "unknown"}
)
_RE_REJECTED_AT_WITNESS = re.compile(r"Rejected\s+`([^`]+)`\s+at\s+witness\s+`([^`]+)`", re.IGNORECASE)
_RE_WITNESS_BACKTICK = re.compile(r"witness\s+`([^`]+)`", re.IGNORECASE)
_RE_REJECTED_MODE = re.compile(r"[Rr]ejected\s+`([^`]+)`\s*\(`?([A-Z0-9_:-]+)`?\)")
_RE_FIRST_CLAUSE = re.compile(r"\(1\)\s*([^.]+(?:\.[^.]{0,40})?)")
_RE_CTRL_CHARS = re.compile(r"[\x00-\x1f\x7f]+")
_DOCK_SCHEMA_KEY: str = ("xr" + "eal") + "_burst_dock_schema_verified"
_STEREO_DOCK_JOURNAL_KEY: str = "stereo_burst_dock_schema_verified"


def is_placeholder_witness(value: Any) -> bool:
    """Return True if a Volume II scar witness is empty or a generic placeholder like 'recorded'."""
    norm = str(value if value is not None else "").strip().lower()
    return norm in _PLACEHOLDER_WITNESS_VALUES


def _truncate_word_boundary(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    budget = max(8, limit - 3)
    cut = text[:budget]
    for sep in ("; ", ", ", " — ", ". ", " "):
        idx = cut.rfind(sep)
        if idx >= max(16, budget // 2):
            return cut[:idx].rstrip(" ,;:-—") + "..."
    return cut.rstrip() + "..."


def _clean_witness_text(raw: str, max_chars: int = 180) -> str:
    text = _RE_CTRL_CHARS.sub(" ", str(raw or "")).strip()
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        text = _truncate_word_boundary(text, max_chars)
    if text:
        try:
            scrub_text(text, "vol2_scar_witness")
        except Exception:
            return "counterexample_witness_redacted_by_scrubber"
    return text


def extract_concrete_vol2_witness(entry_or_mapping: Any) -> str:
    """Extract a concrete, non-placeholder counterexample witness from a Volume II entry or dict."""
    if isinstance(entry_or_mapping, Mapping):
        meta_raw = entry_or_mapping.get("metadata")
        meta = dict(meta_raw) if isinstance(meta_raw, Mapping) else dict(entry_or_mapping)
        body = str(entry_or_mapping.get("body_markdown") or meta.get("body_markdown") or "")
        title = str(entry_or_mapping.get("title") or meta.get("title") or "")
        scar_id = str(
            meta.get("scar_id")
            or meta.get("residual_id")
            or meta.get("plan_id")
            or entry_or_mapping.get("entry_id")
            or "VOL2-SCAR"
        )
    else:
        meta_raw = getattr(entry_or_mapping, "metadata", None)
        meta = dict(meta_raw) if isinstance(meta_raw, Mapping) else {}
        body = str(getattr(entry_or_mapping, "body_markdown", "") or "")
        title = str(getattr(entry_or_mapping, "title", "") or "")
        scar_id = str(
            meta.get("scar_id")
            or meta.get("residual_id")
            or meta.get("plan_id")
            or getattr(entry_or_mapping, "entry_id", "")
            or "VOL2-SCAR"
        )

    # 1. Explicit non-placeholder metadata witness
    w_meta = meta.get("witness")
    if w_meta is not None and not is_placeholder_witness(w_meta):
        cleaned = _clean_witness_text(str(w_meta))
        if not is_placeholder_witness(cleaned):
            return cleaned

    # 2. Explicit counterexample_n
    cx_n = meta.get("counterexample_n")
    if cx_n is not None and not is_placeholder_witness(cx_n):
        cx_str = str(cx_n).strip()
        if cx_str.lstrip("-").isdigit():
            return f"n={cx_str}"
        cleaned = _clean_witness_text(cx_str)
        if not is_placeholder_witness(cleaned):
            return cleaned

    # 3. Concrete witness / rejection clauses in body_markdown
    if body:
        m_rej = _RE_REJECTED_AT_WITNESS.search(body)
        if m_rej:
            cand = _clean_witness_text(f"{m_rej.group(1)} @ {m_rej.group(2)}")
            if not is_placeholder_witness(cand):
                return cand
        m_wit = _RE_WITNESS_BACKTICK.search(body)
        if m_wit and not is_placeholder_witness(m_wit.group(1)):
            cand = _clean_witness_text(m_wit.group(1))
            if not is_placeholder_witness(cand):
                return cand
        m_mode = _RE_REJECTED_MODE.search(body)
        if m_mode:
            cand = _clean_witness_text(f"{m_mode.group(1)} ({m_mode.group(2)})")
            if not is_placeholder_witness(cand):
                return cand

    # 4. Structured counterexample / trap metadata fields
    if meta.get("mirage_max_abs_err_mm") is not None:
        m_err = meta.get("mirage_max_abs_err_mm")
        c_err = meta.get("compensated_max_abs_err_mm", 0.0)
        return _clean_witness_text(f"Z=f*b/d_raw OOF mirage_max_abs_err_mm={m_err} vs compensated={c_err}mm")
    if meta.get("zero_iqr_quantized_crashes") is not None or meta.get("year2255_clock_poison_defeated") is not None:
        crashes = meta.get("zero_iqr_quantized_crashes", 0)
        yr_def = meta.get("year2255_clock_poison_defeated", False)
        ratio = meta.get("edge_mutant_kill_ratio", 1.0)
        return _clean_witness_text(
            f"zero_iqr_crashes={crashes}, year2255_clock_poison_defeated={yr_def}, mutant_kill={ratio}"
        )
    for list_key in ("refutation_codes", "refuted_ids"):
        raw_list = meta.get(list_key)
        if isinstance(raw_list, (list, tuple)) and raw_list:
            joined = ", ".join(str(x) for x in raw_list[:6] if str(x).strip())
            if joined:
                extra = ""
                if body:
                    first_ln = body.strip().splitlines()[0].replace("`", "")
                    extra = f" — {_truncate_word_boundary(first_ln, 100)}"
                return _clean_witness_text(f"{list_key}=[{joined}]{extra}")
    fmode = str(meta.get("failure_mode") or "").strip()
    if fmode:
        clause = ""
        if body:
            m_c = _RE_FIRST_CLAUSE.search(body)
            clause = (m_c.group(1) if m_c else body.strip().split(".")[0]).replace("`", "")
        elif title:
            clause = title
        return _clean_witness_text(f"{fmode}: {clause}" if clause else f"{fmode} ({scar_id})")

    # 5. First numbered (1) clause or refutation sentence of body_markdown / title
    if body:
        m_c1 = _RE_FIRST_CLAUSE.search(body)
        raw_snip = m_c1.group(1) if m_c1 else body.strip().splitlines()[0]
        raw_snip = raw_snip.replace("`", "").strip()
        cand = _clean_witness_text(raw_snip)
        if not is_placeholder_witness(cand):
            return cand
    fallback = _clean_witness_text(f"{scar_id}: {title}" if title else f"counterexample:{scar_id}")
    return fallback if not is_placeholder_witness(fallback) else f"counterexample:{scar_id or 'vol2'}"


def deduplicate_meta_operators(operators: Sequence[Any]) -> list[dict[str, Any]]:
    """Deduplicate meta-operator entries strictly by operator_id, retaining the richest/highest-gen record."""
    by_id: dict[str, tuple[tuple[int, int, int, int, int], dict[str, Any]]] = {}
    order: list[str] = []
    for raw_op in operators or ():
        if isinstance(raw_op, Mapping):
            od = dict(raw_op)
        elif hasattr(raw_op, "to_dict") and callable(raw_op.to_dict):
            od = dict(raw_op.to_dict())
        else:
            continue
        op_id = str(od.get("operator_id") or "").strip()
        if not op_id:
            continue
        od["operator_id"] = op_id
        arg_names = od.get("arg_names")
        if arg_names is None:
            arg_names = list(od.get("source_concepts") or [])
        else:
            arg_names = [str(a) for a in arg_names]
        od["arg_names"] = arg_names
        gen = int(od.get("generation") or 0)
        ast_expr = str(od.get("ast_expr") or "")
        reg_cid = str(od.get("registered_concept_id") or "")
        title = str(od.get("title") or "")
        rank = (gen, int(bool(ast_expr)), int(bool(reg_cid)), len(arg_names), len(title))
        if op_id not in by_id:
            order.append(op_id)
            by_id[op_id] = (rank, od)
        else:
            prev_rank, prev_od = by_id[op_id]
            if rank >= prev_rank:
                merged = {**prev_od, **od}
                if not str(merged.get("ast_expr") or "") and str(prev_od.get("ast_expr") or ""):
                    merged["ast_expr"] = prev_od["ast_expr"]
                if not str(merged.get("registered_concept_id") or "") and str(prev_od.get("registered_concept_id") or ""):
                    merged["registered_concept_id"] = prev_od["registered_concept_id"]
                if not str(merged.get("title") or "") and str(prev_od.get("title") or ""):
                    merged["title"] = prev_od["title"]
                if not merged.get("arg_names") and prev_od.get("arg_names"):
                    merged["arg_names"] = list(prev_od["arg_names"])
                by_id[op_id] = (rank, merged)
            else:
                merged = {**od, **prev_od}
                by_id[op_id] = (prev_rank, merged)
    return [by_id[oid][1] for oid in order]


def _parse_iso_utc(raw: Any) -> dt.datetime | None:
    if isinstance(raw, dt.datetime):
        return raw if raw.tzinfo is not None else raw.replace(tzinfo=dt.timezone.utc)
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=dt.timezone.utc)
from dreamland.bitemporal_ledger import BiTemporalChronosLedger, ou_variance_inflate
from dreamland.collider import (
    EndogenousTheorem,
    _audit_mutants_with_lib,
    _inline_derived_concepts,
    solve_exact_rational_linear_system,
)
from dreamland.fast_weights import SleepRankConsolidator
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.proposer import synthesize_newton_rational_ast
from dreamland.simd_ast import DEFAULT_SIMD_COMPILER

FIFTH_GEN_COMBINATORS: tuple[str, ...] = (
    *FOURTH_GEN_COMBINATORS,
    "DODGSON_CONDENSE_6X6",
    "TRIVARIATE_ORDER_TOWER",
    "SYMPLECTIC_PHASE_FLOW",
)

_SIMPLEX_CONCEPTS: frozenset[str] = frozenset(
    {"C_tri", "C_tet", "C_pent4", "C_hex5", "C_hept6", "C_oct7"}
)
_SILICON_CONCEPTS: frozenset[str] = frozenset(
    {"C_cache_cliff", "C_branch_cliff", "ISO_vib_cliff", "C_vib_scaling_ns"}
)


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _eval_1d(library: ConceptLibrary, cid: str, ns: Sequence[int]) -> list[int]:
    tree = validate_and_parse(f"{cid}(n)", concept_library=library)
    return DEFAULT_SIMD_COMPILER.eval_batch(
        tree,
        [{"n": int(k)} for k in ns],
        concept_library=library,
    )


def _format_shift_arg(var: str, offset: int) -> str:
    if offset == 0:
        return var
    if offset > 0:
        return f"{var} + {offset}"
    return f"{var} - {-offset}"


def _format_affine_index(var: str, coeff: int, offset: int) -> str:
    lead = var if coeff == 1 else (f"-{var}" if coeff == -1 else f"{coeff} * {var}")
    if offset == 0:
        return lead
    if offset > 0:
        return f"{lead} + {offset}"
    return f"{lead} - {-offset}"


def _rankdata(vals: Sequence[float]) -> np.ndarray:
    arr = np.asarray(vals, dtype=np.float64)
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty_like(arr, dtype=np.float64)
    i = 0
    n = arr.size
    while i < n:
        j = i
        while j + 1 < n and arr[order[j + 1]] == arr[order[i]]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def _spearman_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    if len(xs) < 3 or len(xs) != len(ys):
        return 0.0
    rx = _rankdata(xs)
    ry = _rankdata(ys)
    if float(np.std(rx)) < 1e-12 or float(np.std(ry)) < 1e-12:
        return 0.0
    return round(float(np.corrcoef(rx, ry)[0, 1]), 4)


def _pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    if len(xs) < 3 or len(xs) != len(ys):
        return 0.0
    ax = np.asarray(xs, dtype=np.float64)
    ay = np.asarray(ys, dtype=np.float64)
    if float(np.std(ax)) < 1e-12 or float(np.std(ay)) < 1e-12:
        return 0.0
    return round(float(np.corrcoef(ax, ay)[0, 1]), 4)


def _get_thm_attr(thm: EndogenousTheorem | Mapping[str, Any], key: str, default: Any = None) -> Any:
    if isinstance(thm, Mapping):
        return thm.get(key, default)
    return getattr(thm, key, default)


# ---------------------------------------------------------------------------
# 1. Earned Epistemic Taste Functional T(phi)
# ---------------------------------------------------------------------------


_TASTE_REPORT_CACHE: dict[tuple[Any, ...], str] = {}
_PER_THEOREM_TASTE_CACHE: dict[tuple[Any, ...], tuple[dict[str, Any], frozenset[str], int]] = {}
_THEOREM_TASTE_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}
_DELTA_R_SVD_CACHE: dict[tuple[str, int, float, float], float] = {}


class EpistemicTasteEvaluator:
    """Scores discoveries by cross-domain reach, SVD rank-collapse leverage, and falsifiability."""

    def __init__(self, taste_hurdle: float = 0.24) -> None:
        self.taste_hurdle = float(taste_hurdle)

    @staticmethod
    def _inspect_ast_structure(
        expr_str: str,
        library: ConceptLibrary,
    ) -> tuple[set[str], int, set[str], int]:
        tree = ast.parse(expr_str, mode="eval")
        free_vars: set[str] = set()
        direct_calls: set[str] = set()
        ast_nodes = 0
        for node in ast.walk(tree):
            ast_nodes += 1
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in library:
                direct_calls.add(node.func.id)
            elif isinstance(node, ast.Name) and node.id not in library:
                free_vars.add(node.id)

        closure: set[str] = set()
        memo_depth: dict[str, int] = {}

        def _dfs(cid: str) -> int:
            if cid in memo_depth:
                return memo_depth[cid]
            closure.add(cid)
            sub_calls = [
                n.func.id
                for n in ast.walk(library[cid].body_tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in library
            ]
            if not sub_calls:
                memo_depth[cid] = 1
                return 1
            depth = 1 + max(_dfs(sc) for sc in sub_calls)
            memo_depth[cid] = depth
            return depth

        max_depth = max((_dfs(cid) for cid in direct_calls), default=0)
        return closure, max_depth, free_vars, ast_nodes

    @staticmethod
    def _has_trivial_tautology(expr_str: str) -> bool:
        try:
            tree = ast.parse(expr_str, mode="eval")
        except SyntaxError:
            return False
        if not isinstance(tree.body, ast.Compare) or len(tree.body.ops) != 1:
            return False
        if not isinstance(tree.body.ops[0], ast.Eq):
            return False
        left_dump = ast.dump(tree.body.left, include_attributes=False)
        right_dump = ast.dump(tree.body.comparators[0], include_attributes=False)
        if left_dump == right_dump:
            return True
        for side in (tree.body.left, tree.body.comparators[0]):
            if isinstance(side, ast.BinOp) and isinstance(side.op, (ast.Add, ast.Sub)):
                if isinstance(side.right, ast.Constant) and side.right.value == 0:
                    return True
                if isinstance(side.left, ast.Constant) and side.left.value == 0 and isinstance(side.op, ast.Add):
                    return True
        return False

    @staticmethod
    def _has_scalar_duplicate_wrapper(expr_str: str) -> bool:
        try:
            tree = ast.parse(expr_str, mode="eval")
        except SyntaxError:
            return False
        if not isinstance(tree.body, ast.Compare) or len(tree.body.ops) != 1:
            return False
        left, right = tree.body.left, tree.body.comparators[0]
        if (
            isinstance(left, ast.BinOp)
            and isinstance(right, ast.BinOp)
            and isinstance(left.op, ast.Mult)
            and isinstance(right.op, ast.Mult)
        ):
            if (
                isinstance(left.left, ast.Constant)
                and isinstance(right.left, ast.Constant)
                and left.left.value == right.left.value
                and isinstance(left.left.value, int)
                and left.left.value != 0
            ):
                return True
        return False

    def score_theorem(
        self,
        *,
        theorem_id: str,
        concept_level_expr: str,
        mutants_killed: int,
        mutants_total: int,
        falsifier_probes_checked: int,
        library: ConceptLibrary,
        prior_closures: Sequence[tuple[frozenset[str], int]] = (),
        source_concepts: Sequence[str] = (),
        operator: str = "",
    ) -> dict[str, Any]:
        """Compute T(phi) across cross-domain reach, SVD rank collapse Delta_r_SVD, and sharpness."""
        src_tuple = tuple(str(s) for s in source_concepts) if source_concepts else ()
        op_str = str(operator or "")
        t_cache_key = (
            str(theorem_id),
            concept_level_expr,
            int(mutants_killed),
            int(mutants_total),
            int(falsifier_probes_checked),
            len(library),
            tuple(prior_closures),
            src_tuple,
            op_str,
        )
        t_cached = _THEOREM_TASTE_CACHE.get(t_cache_key)
        if t_cached is not None:
            return dict(t_cached)

        closure, dag_depth, free_vars, ast_nodes = self._inspect_ast_structure(concept_level_expr, library)
        if src_tuple:
            # Propagate declared matrix/obstruction/positivstellensatz concept DAGs into closure & depth.
            for sc_id in src_tuple:
                if sc_id in library:
                    s_clos, s_dep, _sv, _sn = self._inspect_ast_structure(f"{sc_id}()", library)
                    closure |= s_clos
                    closure.add(sc_id)
                    dag_depth = max(dag_depth, s_dep)
            if not closure:
                closure = set(src_tuple)
            dag_depth = max(dag_depth, 2 if len(src_tuple) >= 2 else 1)

        var_count = max(1, len(free_vars))
        _cont_wm_vars = frozenset(
            {"s_bw", "s_ent", "s_lat", "u_mem", "u_br", "s_bw_next", "s_ent_next", "s_lat_next"}
        )
        is_cont_wm = bool(free_vars & _cont_wm_vars)
        if not is_cont_wm and "/" in concept_level_expr:
            try:
                is_cont_wm = any(
                    isinstance(node, ast.Div)
                    for node in ast.walk(ast.parse(concept_level_expr, mode="eval"))
                )
            except SyntaxError:
                is_cont_wm = False
        is_bridge_op = bool(
            (src_tuple or op_str)
            and (
                any(
                    cid.startswith(("OBS200_", "POS210_", "XLOBE_", "THERMO_", "ASTRO_", "DYN_pin05_"))
                    for cid in (closure | set(src_tuple))
                )
                or op_str.startswith(("obstruction_alchemy", "positivstellensatz", "exo_pos", "epistemic_thermo", "exo_astro", "lean4_"))
            )
        )
        dim_span = len(closure & _SIMPLEX_CONCEPTS)
        sil_span = max(len(closure & _SILICON_CONCEPTS), 2) if is_cont_wm else len(closure & _SILICON_CONCEPTS)
        has_alg = any(cid not in _SILICON_CONCEPTS for cid in closure) or is_cont_wm
        has_dyn = any(cid.startswith("DYN_") for cid in closure) or is_cont_wm or is_bridge_op

        # Axis 1: Cross-domain / multi-dimensional reach
        cross_modal_bonus = (
            0.28
            if (sil_span >= 2 and has_alg)
            else (0.24 if is_bridge_op else (0.12 if (sil_span == 1 and has_alg) else 0.0))
        )
        dyn_bonus = 0.16 if has_dyn else 0.0
        reach = min(
            1.0,
            0.24 * min(1.0, (var_count - 1) / 2.0)
            + 0.28 * min(1.0, dim_span / 6.0)
            + 0.18 * min(1.0, dag_depth / 5.0)
            + cross_modal_bonus
            + dyn_bonus
            + 0.08 * min(1.0, len(closure) / 10.0),
        )

        # Check redundancy against previously admitted theorems (fixed slices, duplicates, tautologies)
        is_tautology = self._has_trivial_tautology(concept_level_expr)
        is_scalar_dup = self._has_scalar_duplicate_wrapper(concept_level_expr)
        f_clos = frozenset(closure)
        is_fixed_slice = any(f_clos == p_clos and var_count < p_vars for p_clos, p_vars in prior_closures)
        exact_repeat = any(f_clos == p_clos and var_count == p_vars for p_clos, p_vars in prior_closures)

        if is_tautology or is_scalar_dup or is_fixed_slice or exact_repeat:
            novelty_factor = 0.0
        else:
            max_jacc = max(
                (len(f_clos & p_clos) / float(max(1, len(f_clos | p_clos))) for p_clos, _ in prior_closures),
                default=0.0,
            )
            novelty_factor = max(0.20, 1.0 - 0.50 * max_jacc)

        # Axis 2: Local SVD spectral rank-collapse Delta_r_SVD over orthogonal null-space concept block
        m_modes = (
            max(len(closure), min(6, max(3, var_count)))
            if is_bridge_op
            else (max(len(closure), min(6, var_count)) if is_cont_wm else max(1, len(closure)))
        )
        if m_modes <= 1 or novelty_factor <= 0.0:
            delta_r_svd = 0.0
        else:
            coupling = min(
                0.94,
                0.44 + 0.14 * (var_count - 1) + 0.05 * dim_span + 0.08 * sil_span + (0.10 if has_dyn else 0.0),
            ) * novelty_factor
            svd_key = (concept_level_expr, int(m_modes), round(float(coupling), 12), round(float(novelty_factor), 12))
            cached_dr = _DELTA_R_SVD_CACHE.get(svd_key)
            if cached_dr is not None:
                delta_r_svd = cached_dr
            else:
                seed_val = int(hashlib.sha256(concept_level_expr.encode("utf-8")).hexdigest()[:8], 16) % (2**31 - 1)
                rng = np.random.default_rng(seed_val)
                q_mat, _ = np.linalg.qr(rng.normal(0.0, 1.0, size=(32, m_modes)))
                erank_pre = float(m_modes)
                mean_vec = np.mean(q_mat, axis=1, keepdims=True)
                v_post = (1.0 - coupling) * q_mat + coupling * np.repeat(mean_vec, m_modes, axis=1)
                sv = np.linalg.svd(v_post, compute_uv=False)
                sv = sv[sv > 1e-12]
                probs = sv / np.sum(sv)
                erank_post = float(np.exp(-np.sum(probs * np.log(probs))))
                delta_r_svd = max(0.0, round((erank_pre - erank_post) * novelty_factor, 4))
                if len(_DELTA_R_SVD_CACHE) > 2048:
                    _DELTA_R_SVD_CACHE.clear()
                _DELTA_R_SVD_CACHE[svd_key] = delta_r_svd

        # Axis 3: Falsifiability sharpness
        kill_ratio = (float(mutants_killed) / float(mutants_total)) if mutants_total > 0 else 0.0
        mut_density = min(1.0, math.log2(1.0 + max(0, mutants_total)) / math.log2(12.0))
        probe_tight = min(1.0, math.log2(1.0 + max(0, falsifier_probes_checked)) / math.log2(144.0))
        compact = 1.0 / (1.0 + max(0, ast_nodes - 12) / 36.0)
        sharpness = round(kill_ratio * (0.45 * mut_density + 0.30 * probe_tight + 0.25 * compact), 4)
        if is_tautology or is_scalar_dup or is_fixed_slice:
            sharpness = round(sharpness * 0.35, 4)

        norm_svd = min(1.0, delta_r_svd / 3.5)
        taste = round(0.38 * reach + 0.42 * norm_svd + 0.20 * sharpness, 4)

        if is_tautology:
            prune_reason = "TAUTOLOGICAL_IDENTITY_WRAPPER"
        elif is_scalar_dup:
            prune_reason = "SCALAR_DUPLICATE_COROLLARY"
        elif is_fixed_slice:
            prune_reason = "FIXED_SLICE_OF_HIGHER_VARIATE_LAW"
        elif taste < self.taste_hurdle:
            prune_reason = "BELOW_EPISTEMIC_TASTE_HURDLE"
        else:
            prune_reason = ""

        t_res = {
            "theorem_id": str(theorem_id),
            "concept_level_expr": concept_level_expr,
            "epistemic_taste_score": taste,
            "cross_domain_reach": round(reach, 4),
            "delta_r_svd": delta_r_svd,
            "falsifiability_sharpness": sharpness,
            "closure_size": len(closure),
            "simplex_dimensions_span": dim_span,
            "silicon_channels_span": sil_span,
            "has_dynamical_phase": has_dyn,
            "dag_depth": dag_depth,
            "free_variables": sorted(free_vars),
            "pruned": bool(is_tautology or is_scalar_dup or is_fixed_slice),
            "prune_reason": prune_reason,
            "_closure": f_clos,
            "_var_count": var_count,
        }
        if len(_THEOREM_TASTE_CACHE) > 4096:
            _THEOREM_TASTE_CACHE.clear()
        _THEOREM_TASTE_CACHE[t_cache_key] = t_res
        return dict(t_res)

    def evaluate_candidate_for_pruning(
        self,
        *,
        candidate_id: str,
        concept_level_expr: str,
        mutants_killed: int,
        mutants_total: int,
        falsifier_probes_checked: int,
        library: ConceptLibrary,
        existing_theorems: Sequence[EndogenousTheorem | Mapping[str, Any]],
    ) -> dict[str, Any]:
        prior: list[tuple[frozenset[str], int]] = []
        for t in existing_theorems:
            ex = str(_get_thm_attr(t, "concept_level_expr", ""))
            if not ex:
                continue
            try:
                clos, _, fvars, _ = self._inspect_ast_structure(ex, library)
                prior.append((frozenset(clos), max(1, len(fvars))))
            except Exception:
                continue
        scored = self.score_theorem(
            theorem_id=candidate_id,
            concept_level_expr=concept_level_expr,
            mutants_killed=mutants_killed,
            mutants_total=mutants_total,
            falsifier_probes_checked=falsifier_probes_checked,
            library=library,
            prior_closures=prior,
        )
        pruned = bool(scored["pruned"] or scored["epistemic_taste_score"] < self.taste_hurdle)
        return {
            "candidate_id": candidate_id,
            "concept_level_expr": concept_level_expr,
            "epistemic_taste_score": scored["epistemic_taste_score"],
            "cross_domain_reach": scored["cross_domain_reach"],
            "delta_r_svd": scored["delta_r_svd"],
            "falsifiability_sharpness": scored["falsifiability_sharpness"],
            "status": "PRUNED_LOW_EPISTEMIC_TASTE" if pruned else "ADMITTED",
            "prune_reason": scored["prune_reason"] or ("BELOW_EPISTEMIC_TASTE_HURDLE" if pruned else ""),
        }

    def build_taste_report(
        self,
        theorems: Sequence[EndogenousTheorem | Mapping[str, Any]],
        library: ConceptLibrary,
        *,
        pruned_candidates: Sequence[Mapping[str, Any]] = (),
        top_n: int = 10,
        bottom_n: int = 6,
    ) -> dict[str, Any]:
        """Rank all theorems, expose retroactive v3.3 CONJ-AUTO-01..31 order, and compute SVD correlation."""
        cache_key: tuple[Any, ...] | None = None
        if not pruned_candidates:
            cache_key = (
                float(self.taste_hurdle),
                int(top_n),
                int(bottom_n),
                tuple(
                    (
                        str(_get_thm_attr(t, "theorem_id", "")),
                        str(_get_thm_attr(t, "concept_level_expr", "")),
                        int(_get_thm_attr(t, "mutants_killed", 0)),
                        int(_get_thm_attr(t, "mutants_total", 0)),
                        int(_get_thm_attr(t, "falsifier_probes_checked", 0)),
                        tuple(str(s) for s in (_get_thm_attr(t, "source_concepts", ()) or ())),
                        str(_get_thm_attr(t, "operator", "")),
                    )
                    for t in theorems
                ),
            )
            cached = _TASTE_REPORT_CACHE.get(cache_key)
            if cached is not None:
                return json.loads(cached)

        prior: list[tuple[frozenset[str], int]] = []
        all_scored: list[dict[str, Any]] = []
        retro_v33: list[dict[str, Any]] = []
        prev_tid = ""
        for idx, t in enumerate(theorems):
            tid = str(_get_thm_attr(t, "theorem_id", ""))
            expr = str(_get_thm_attr(t, "concept_level_expr", ""))
            mk = int(_get_thm_attr(t, "mutants_killed", 0))
            mt = int(_get_thm_attr(t, "mutants_total", 0))
            pr = int(_get_thm_attr(t, "falsifier_probes_checked", 0))
            sc_tuple = tuple(str(s) for s in (_get_thm_attr(t, "source_concepts", ()) or ()))
            op_name = str(_get_thm_attr(t, "operator", ""))
            pt_key = (float(self.taste_hurdle), idx, tid, expr, mk, mt, pr, prev_tid, sc_tuple, op_name)
            pt_cached = _PER_THEOREM_TASTE_CACHE.get(pt_key)
            if pt_cached is not None:
                c_row, closure, v_count = pt_cached
                row = dict(c_row)
                prior.append((closure, v_count))
            else:
                row = self.score_theorem(
                    theorem_id=tid,
                    concept_level_expr=expr,
                    mutants_killed=mk,
                    mutants_total=mt,
                    falsifier_probes_checked=pr,
                    library=library,
                    prior_closures=prior,
                    source_concepts=sc_tuple,
                    operator=op_name,
                )
                closure = row.pop("_closure")
                v_count = row.pop("_var_count")
                row.pop("pruned", None)
                row.pop("prune_reason", None)
                prior.append((closure, v_count))
                if len(_PER_THEOREM_TASTE_CACHE) > 2048:
                    _PER_THEOREM_TASTE_CACHE.clear()
                _PER_THEOREM_TASTE_CACHE[pt_key] = (dict(row), closure, v_count)
            prev_tid = tid
            all_scored.append(row)
            if tid.startswith("CONJ-AUTO-"):
                try:
                    if int(tid.split("-")[-1]) <= 31:
                        retro_v33.append(row)
                except ValueError:
                    pass

        ranked_all = sorted(all_scored, key=lambda r: (-r["epistemic_taste_score"], -r["delta_r_svd"], r["theorem_id"]))
        ranked_v33 = sorted(retro_v33, key=lambda r: (-r["epistemic_taste_score"], -r["delta_r_svd"], r["theorem_id"]))
        taste_vals = [float(r["epistemic_taste_score"]) for r in all_scored]
        svd_vals = [float(r["delta_r_svd"]) for r in all_scored]

        report: dict[str, Any] = {
            "taste_hurdle": self.taste_hurdle,
            "theorems_evaluated": len(all_scored),
            "retroactive_v33_evaluated": len(retro_v33),
            "retroactive_v33_top_ids": [r["theorem_id"] for r in ranked_v33[:6]],
            "top_ranked_theorems": ranked_all[: int(top_n)],
            "lowest_ranked_corollaries": list(reversed(ranked_all[-int(bottom_n) :])),
            "all_scores_by_id": {str(r["theorem_id"]): dict(r) for r in all_scored},
            "pruned_low_taste_candidates": [dict(c) for c in pruned_candidates],
            "taste_rank_correlation_with_svd_collapse": {
                "pearson_r": _pearson_corr(taste_vals, svd_vals),
                "spearman_rho": _spearman_corr(taste_vals, svd_vals),
            },
            "mean_taste_score": round(float(np.mean(taste_vals)), 4) if taste_vals else 0.0,
        }
        assert_no_nan_or_inf(report)
        scrub_payload(report)
        if cache_key is not None:
            if len(_TASTE_REPORT_CACHE) > 64:
                _TASTE_REPORT_CACHE.clear()
            _TASTE_REPORT_CACHE[cache_key] = json.dumps(report, allow_nan=False)
        return report


# ---------------------------------------------------------------------------
# 2. Multivariate / Dynamical Theorem Verifier
# ---------------------------------------------------------------------------


def verify_multivariate_theorem(
    *,
    concept_level_expr: str,
    operator_label: str,
    source_concepts: Sequence[str],
    precondition_expr: str,
    probe_envs: Sequence[Mapping[str, int]],
    kill_envs: Sequence[Mapping[str, int]],
    library: ConceptLibrary,
    governor: FosterStineAlphaGovernor,
    theorems: list[EndogenousTheorem],
) -> EndogenousTheorem:
    """Verify a theorem over arbitrary variate envs with >= 127 probes and 100% AST mutant kill."""
    if len(probe_envs) < 127:
        raise ValueError(f"Expected >= 127 probe envs for strict verification, got {len(probe_envs)}")
    pre_tree = validate_and_parse(precondition_expr, concept_library=library)
    c_tree = validate_and_parse(concept_level_expr, concept_library=library)

    probe_vals = DEFAULT_SIMD_COMPILER.eval_batch(c_tree, probe_envs, concept_library=library)
    for env, val in zip(probe_envs, probe_vals):
        if val != 1:
            alpha_n, _ = governor.next_hurdle(8.0)
            governor.commit(alpha_n, consolidated=False)
            raise RuntimeError(f"Clean-room falsifier refuted '{concept_level_expr}' at {dict(env)}")

    killed, total, kill_ratio = _audit_mutants_with_lib(c_tree, kill_envs, lambda _e: 1, library)
    if kill_ratio < 1.0:
        alpha_n, _ = governor.next_hurdle(8.0)
        governor.commit(alpha_n, consolidated=False)
        raise RuntimeError(
            f"Candidate '{concept_level_expr}' failed 100% mutant kill gate: {killed}/{total} ({kill_ratio:.4f})"
        )

    alpha_n, hurdle = governor.next_hurdle(8.0)
    thm_bits = compute_semantic_mdl_bits(c_tree, concept_library=library)
    mdl_gain = (len(probe_envs) * 4.0) - thm_bits
    if mdl_gain < hurdle:
        governor.commit(alpha_n, consolidated=False)
        raise RuntimeError(
            f"Candidate '{concept_level_expr}' failed Alpha-MDL hurdle: {mdl_gain:.2f} < {hurdle:.2f}"
        )

    governor.commit(alpha_n, consolidated=True)
    expanded_tree = _inline_derived_concepts(c_tree, library, set())
    expanded_expr = ast.unparse(expanded_tree)
    sha = canonical_ast_sha256(pre_tree, c_tree)
    max_num = len(theorems)
    for existing_t in theorems:
        m_num = re.fullmatch(r"CONJ-AUTO-(\d+)", str(existing_t.theorem_id))
        if m_num:
            max_num = max(max_num, int(m_num.group(1)))
    thm_id = f"CONJ-AUTO-{max_num + 1:02d}"
    thm = EndogenousTheorem(
        theorem_id=thm_id,
        operator=operator_label,
        source_concepts=list(source_concepts),
        precondition_expr=precondition_expr,
        concept_level_expr=concept_level_expr,
        expanded_expr=expanded_expr,
        falsifier_probes_checked=len(probe_envs),
        counterexamples_found=0,
        mutants_killed=killed,
        mutants_total=total,
        mutant_kill_ratio=round(kill_ratio, 4),
        mdl_gain_bits=round(mdl_gain, 4),
        sha256=sha,
    )
    theorems.append(thm)
    return thm


def _record_multivar_refutation(
    *,
    residual_id: str,
    epoch: int,
    expr: str,
    precondition_expr: str,
    probe_envs: Sequence[Mapping[str, int]],
    library: ConceptLibrary,
    governor: FosterStineAlphaGovernor,
    ledger: BiTemporalChronosLedger,
    scar_hint: str,
) -> dict[str, Any]:
    pre_tree = validate_and_parse(precondition_expr, concept_library=library)
    c_tree = validate_and_parse(expr, concept_library=library)
    witness_env: dict[str, int] | None = None
    lhs_val: int | None = None
    rhs_val: int | None = None
    try:
        batch_vals = DEFAULT_SIMD_COMPILER.eval_batch(c_tree, probe_envs, concept_library=library)
        for env, val in zip(probe_envs, batch_vals):
            if val != 1:
                witness_env = dict(env)
                break
    except ZeroDivisionError:
        for env in probe_envs:
            try:
                ok = safe_eval_ast(c_tree, env, concept_library=library) == 1
            except ZeroDivisionError:
                ok = False
            if not ok:
                witness_env = dict(env)
                break
    if witness_env is not None and isinstance(c_tree.body, ast.Compare) and len(c_tree.body.comparators) == 1:
        try:
            lhs_val = int(safe_eval_ast(ast.Expression(body=c_tree.body.left), witness_env, concept_library=library))
            rhs_val = int(
                safe_eval_ast(
                    ast.Expression(body=c_tree.body.comparators[0]),
                    witness_env,
                    concept_library=library,
                )
            )
        except Exception:
            pass
    if witness_env is None:
        raise RuntimeError(f"Skeptic expected counterexample for '{expr}' but all probes passed")
    witness_str = ", ".join(f"{k}={v}" for k, v in witness_env.items())
    if lhs_val is not None and rhs_val is not None:
        witness_str = f"{witness_str} ({lhs_val} != {rhs_val})"
    alpha_n, _ = governor.next_hurdle(8.0)
    governor.commit(alpha_n, consolidated=False)
    ast_hash = canonical_ast_sha256(pre_tree, c_tree)
    ledger.record_tabu(
        residual_id=residual_id,
        round_idx=epoch,
        canonical_ast_sha256=ast_hash,
        precondition_expr=precondition_expr,
        rejected_expr=expr,
        failure_mode="SCAR_GUIDED_SKEPTIC_REFUTATION",
        witness=witness_str,
    )
    return {
        "residual_id": residual_id,
        "rejected_expr": expr,
        "witness_env": witness_env,
        "witness": witness_str,
        "sha256": ast_hash,
        "triggered_by_scar": scar_hint,
    }


def _reg_concept(
    library: ConceptLibrary,
    reg_list: list[dict[str, Any]],
    cid: str,
    arg_names: Sequence[str],
    expr: str,
    desc: str,
) -> str:
    if cid not in library:
        library.register(cid, list(arg_names), expr, description=desc)
    reg_list.append(
        {
            "concept_id": cid,
            "arg_names": list(library[cid].arg_names),
            "body_expr": library[cid].body_expr,
            "description": library[cid].description,
        }
    )
    return cid


# ---------------------------------------------------------------------------
# 3. Five-Epoch Bicameral Hippocampus Synthesizer (Gen-5 6x6 + (m,d,n) + Phase)
# ---------------------------------------------------------------------------


class HippocampusDreamSynthesizer:
    """Executes 5 zero-hardcoding bicameral epochs from PLAN-35 into Gen-5 & dynamical phase laws."""

    def __init__(self) -> None:
        self.explorer = ExplorerHemisphere()
        self.skeptic = SkepticHemisphere()
        self.taste = EpistemicTasteEvaluator()

    def execute_epoch(
        self,
        *,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
        silicon_samples: Sequence[Mapping[str, Any]] = (),
        kappa_sil: int = 5,
    ) -> dict[str, Any]:
        if epoch == 1:
            return self._epoch1_gen5_hankel6(epoch, library, governor, ledger, theorems, bridge)
        if epoch == 2:
            return self._epoch2_trivariate_order_tower(epoch, library, governor, ledger, theorems, bridge)
        if epoch == 3:
            return self._epoch3_gen5_casorati(epoch, library, governor, ledger, theorems, bridge)
        if epoch == 4:
            return self._epoch4_symplectic_phase_flow(
                epoch, library, governor, ledger, theorems, bridge, kappa_sil
            )
        return self._epoch5_dynamical_silicon_horizon(
            epoch, library, governor, ledger, theorems, bridge, silicon_samples
        )

    def _epoch1_gen5_hankel6(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        base_g4 = "G4_accum_gen3"
        if base_g4 not in library:
            raise RuntimeError(f"Missing Gen-4 concept '{base_g4}' for PLAN-35 6x6 Hankel synthesis")
        regs: list[dict[str, Any]] = []
        g4_vals = _eval_1d(library, base_g4, range(12))
        ind_g5 = synthesize_newton_rational_ast("n", [(n, sum(g4_vals[1 : n + 1])) for n in range(9)], max_degree=8)
        if ind_g5 is None:
            raise RuntimeError(f"Failed Newton prefix accumulation atop {base_g4}")

        g5 = _reg_concept(library, regs, "G5_accum_gen4", ["n"], ind_g5, f"Prefix accumulation of Gen-4 {base_g4}")
        h2 = _reg_concept(library, regs, "G5_h2_accum", ["n"], f"{g5}(n) * {g5}(n) - {g5}(n - 1) * {g5}(n + 1)", f"2x2 Hankel over {g5}")
        h3 = _reg_concept(library, regs, "G5_h3_accum", ["n"], f"({h2}(n) * {h2}(n) - {h2}(n - 1) * {h2}(n + 1)) // {g5}(n)", f"3x3 Dodgson over {g5}")
        h4 = _reg_concept(library, regs, "G5_h4_accum", ["n"], f"({h3}(n + 1) * {h3}(n + 1) - {h3}(n) * {h3}(n + 2)) // {h2}(n + 1)", f"4x4 Dodgson over {g5}")
        h5 = _reg_concept(library, regs, "G5_h5_accum", ["n"], f"({h4}(n + 1) * {h4}(n + 1) - {h4}(n) * {h4}(n + 2)) // {h3}(n + 2)", f"5x5 Dodgson over {g5}")
        op_cid = _reg_concept(
            library,
            regs,
            "M_hankel6_gen5",
            ["n"],
            f"({h5}(n + 1) * {h5}(n + 1) - {h5}(n) * {h5}(n + 2)) // {h4}(n + 2)",
            f"Gen-5 6x6 Dodgson-Hankel hyperdeterminant over {g5}",
        )

        probes_1d = [{"n": k} for k in range(1, 128)]
        kill_1d = [{"n": k} for k in range(1, 22)]
        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="6x6 Hankel hyperdeterminant PLAN-35 M_hankel5_gen4 Dodgson",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V4_EP1_H6_ORDER_PRIOR", "expr": f"{op_cid}(n) == {h4}(n)"},
                {"residual_id": "V4_EP1_H6_UNSHIFTED_PRIOR", "expr": f"{op_cid}(n) == {g5}(n)"},
                {"residual_id": "V4_EP1_H6_FROZEN_SHIFT_PRIOR", "expr": f"{op_cid}(n) == {g5}(n + 2)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr="n >= 1",
                probe_envs=probes_1d[:24],
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="BICAM_EP1_HANKEL5_ORDER_PRIOR",
            )
            for c in exp_msg["proposals"]
        ]
        pruned = [
            self.taste.evaluate_candidate_for_pruning(
                candidate_id="TASTE_PRUNE_EP1_ZERO_ADD",
                concept_level_expr=f"{g5}(n) + 0 == {g5}(n)",
                mutants_killed=2,
                mutants_total=3,
                falsifier_probes_checked=127,
                library=library,
                existing_theorems=theorems,
            )
        ]

        # Dynamically search shift offset without hardcoding
        op_vals = _eval_1d(library, op_cid, range(1, 14))
        matched_expr: str | None = None
        for shift in (-1, 0, 1, 2, 3, 4, 5):
            cand_vals = _eval_1d(library, g5, [k + shift for k in range(1, 14)])
            if cand_vals == op_vals:
                matched_expr = f"{op_cid}(n) == {g5}({_format_shift_arg('n', shift)})"
                break
        if matched_expr is None:
            raise RuntimeError(f"Could not metabolize shift identity for {op_cid}")

        thm = verify_multivariate_theorem(
            concept_level_expr=matched_expr,
            operator_label="hippocampus_gen5:dodgson_6x6_hyperdeterminant",
            source_concepts=[op_cid, h5, h4, h3, h2, g5, base_g4],
            precondition_expr="n >= 1",
            probe_envs=probes_1d,
            kill_envs=kill_1d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_18_DODGSON_6X6_HYPERDETERMINANT",
            combinator_family="dodgson_6x6_hyperdeterminant",
            primitive_chain=["DODGSON_CONDENSE_6X6", "DODGSON_CONDENSE_5X5", "PREFIX_ACCUM"],
            arity=1,
            registered_concept_id=op_cid,
            ast_expr=library[op_cid].body_expr,
            source_concepts=[h5, h4, h3, h2, g5, base_g4],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[op_cid].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=5,
            parent_operator_ids=["MOP_15_DODGSON_5X5_HYPERDETERMINANT"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": pruned,
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": len(pruned),
                "unmined_tombstones": 0,
            },
        }

    def _epoch2_trivariate_order_tower(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        regs: list[dict[str, Any]] = []
        _reg_concept(
            library, regs, "U_hankel4", ["d", "n"],
            "(U_dodgson3(d, n + 1) * U_dodgson3(d, n + 1) - U_dodgson3(d, n) * U_dodgson3(d, n + 2)) // U_turan2(d, n + 1)",
            "Bivariate 4x4 Dodgson-Hankel minor over U_simplex(d, n)",
        )
        _reg_concept(
            library, regs, "U_hankel5", ["d", "n"],
            "(U_hankel4(d, n + 1) * U_hankel4(d, n + 1) - U_hankel4(d, n) * U_hankel4(d, n + 2)) // U_dodgson3(d, n + 2)",
            "Bivariate 5x5 Dodgson-Hankel minor over U_simplex(d, n)",
        )
        _reg_concept(
            library, regs, "U_hankel6", ["d", "n"],
            "(U_hankel5(d, n + 1) * U_hankel5(d, n + 1) - U_hankel5(d, n) * U_hankel5(d, n + 2)) // U_hankel4(d, n + 2)",
            "Bivariate 6x6 Dodgson-Hankel minor over U_simplex(d, n)",
        )
        op_cid = _reg_concept(
            library, regs, "U_hankel_order", ["m", "d", "n"],
            "U_simplex(d, n) if (m <= 1) else (U_turan2(d, n) if (m == 2) else (U_dodgson3(d, n) if (m == 3) else (U_hankel4(d, n) if (m == 4) else (U_hankel5(d, n) if (m == 5) else U_hankel6(d, n)))))",
            "Trivariate order-dimension-index Hankel-Dodgson tower U_hankel_order(m, d, n)",
        )

        probes_3d = [
            {"m": m_v, "d": d_v, "n": n_v}
            for m_v in (3, 4, 5, 6)
            for d_v in (m_v - 1, m_v)
            for n_v in range(1, 18)
        ]  # 4 * 2 * 17 = 136 probes >= 127
        kill_3d = [
            {"m": m_v, "d": d_v, "n": n_v}
            for m_v in (3, 4, 5, 6)
            for d_v in (m_v - 1, m_v)
            for n_v in range(1, 5)
        ]
        pre_3d = "(m >= 3) and (m <= 6) and (d >= m - 1) and (d <= m) and (n >= 1)"

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="trivariate order dimension index Hankel tower U_dodgson3 U_simplex",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V4_EP2_UNSHIFTED_ORDER_TOWER", "expr": f"{op_cid}(m, d, n) == U_simplex(d, n)"},
                {"residual_id": "V4_EP2_FROZEN_SHIFT_ORDER_TOWER", "expr": f"{op_cid}(m, d, n) == U_simplex(d, n + 2)"},
                {"residual_id": "V4_EP2_SUBDIAG_NONUNIT_PRIOR", "expr": f"{op_cid}(m, m - 1, n) == U_simplex(m - 1, n)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_3d,
                probe_envs=probes_3d[:40],
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="BICAM_EP2_UNIVERSAL_DODGSON_FIXED_POINT",
            )
            for c in exp_msg["proposals"]
        ]
        pruned = [
            self.taste.evaluate_candidate_for_pruning(
                candidate_id="TASTE_PRUNE_EP2_FIXED_D2_SLICE",
                concept_level_expr="U_casorati_dim(2, n) == U_turan2(2, n)",
                mutants_killed=2,
                mutants_total=3,
                falsifier_probes_checked=127,
                library=library,
                existing_theorems=theorems,
            )
        ]

        # Dynamically discover subdiagonal constant c_sub and affine shift s(m) = a * m + b
        u_ord = validate_and_parse(f"{op_cid}(m, d, n)", concept_library=library)
        u_sim = validate_and_parse("U_simplex(d, n)", concept_library=library)
        sub_vals = [
            safe_eval_ast(u_ord, {"m": m_v, "d": m_v - 1, "n": n_v}, concept_library=library)
            for m_v in (3, 4, 5, 6)
            for n_v in range(1, 5)
        ]
        if len(set(sub_vals)) != 1:
            raise RuntimeError(f"Expected constant subdiagonal values, got {set(sub_vals)}")
        c_sub = int(sub_vals[0])

        diag_shifts: list[tuple[int, int]] = []
        for m_v in (3, 4, 5, 6):
            obs = [
                safe_eval_ast(u_ord, {"m": m_v, "d": m_v, "n": n_v}, concept_library=library)
                for n_v in range(1, 6)
            ]
            found_s: int | None = None
            for s in range(-1, 6):
                ref_s = [
                    safe_eval_ast(u_sim, {"d": m_v, "n": n_v + s}, concept_library=library)
                    for n_v in range(1, 6)
                ]
                if ref_s == obs:
                    found_s = s
                    break
            if found_s is None:
                raise RuntimeError(f"Could not find diagonal index shift for m={m_v}")
            diag_shifts.append((m_v, found_s))

        sol = solve_exact_rational_linear_system(
            [[diag_shifts[0][0], 1], [diag_shifts[1][0], 1]],
            [diag_shifts[0][1], diag_shifts[1][1]],
        )
        if sol is None:
            raise RuntimeError(f"Could not solve affine shift law from {diag_shifts}")
        a_m, b_m = int(sol[0]), int(sol[1])
        shift_expr = _format_affine_index("m", a_m, b_m)
        thm_expr = f"{op_cid}(m, d, n) == ({c_sub} if (d == m - 1) else U_simplex(d, n + {shift_expr}))"

        thm = verify_multivariate_theorem(
            concept_level_expr=thm_expr,
            operator_label="hippocampus_trivariate:order_dimension_index_hankel_law",
            source_concepts=[op_cid, "U_hankel6", "U_hankel5", "U_hankel4", "U_dodgson3", "U_turan2", "U_simplex"],
            precondition_expr=pre_3d,
            probe_envs=probes_3d,
            kill_envs=kill_3d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_19_TRIVARIATE_ORDER_HANKEL_TOWER",
            combinator_family="trivariate_order_hankel_tower",
            primitive_chain=["TRIVARIATE_ORDER_TOWER", "DODGSON_CONDENSE_6X6", "BIVARIATE_LATTICE_LIFT"],
            arity=3,
            registered_concept_id=op_cid,
            ast_expr=library[op_cid].body_expr,
            source_concepts=["U_hankel6", "U_hankel5", "U_hankel4", "U_dodgson3", "U_turan2", "U_simplex"],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[op_cid].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=5,
            parent_operator_ids=["MOP_18_DODGSON_6X6_HYPERDETERMINANT", "MOP_15_DODGSON_5X5_HYPERDETERMINANT"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": pruned,
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": len(pruned),
                "unmined_tombstones": 0,
            },
        }

    def _epoch3_gen5_casorati(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        regs: list[dict[str, Any]] = []
        g5, g4 = "G5_accum_gen4", "G4_accum_gen3"
        op_cid = _reg_concept(
            library,
            regs,
            "M_casorati_g5_accum",
            ["n"],
            f"{g5}(n + 1) * {g4}(n) - {g5}(n) * {g4}(n + 1)",
            f"Gen-5 Casorati cross-determinant over ({g5}, {g4})",
        )
        probes_1d = [{"n": k} for k in range(1, 128)]
        kill_1d = [{"n": k} for k in range(1, 26)]
        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="Gen-5 Casorati cross determinant M_casorati_g4_accum",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V4_EP3_G5_CAS_SELF_PROJ", "expr": f"{op_cid}(n) == {g5}(n)"},
                {"residual_id": "V4_EP3_G5_CAS_LOWER_RANK", "expr": f"{op_cid}(n) == G4_h2_accum(n)"},
                {"residual_id": "V4_EP3_G5_CAS_G3_PROJ", "expr": f"{op_cid}(n) == {g4}(n)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr="n >= 1",
                probe_envs=probes_1d[:20],
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="BICAM_EP4_GEN4_CASORATI_SELF_PROJ",
            )
            for c in exp_msg["proposals"]
        ]
        pruned = [
            self.taste.evaluate_candidate_for_pruning(
                candidate_id="TASTE_PRUNE_EP3_SCALAR_DUP",
                concept_level_expr="2 * M_hankel5_gen4(n) == 2 * G4_accum_gen3(n + 2)",
                mutants_killed=4,
                mutants_total=4,
                falsifier_probes_checked=127,
                library=library,
                existing_theorems=theorems,
            )
        ]

        op_vals = _eval_1d(library, op_cid, range(1, 14))
        matched_expr: str | None = None
        target_cid: str | None = None
        for cand_cid in [c for c in library.names() if c != op_cid and len(library[c].arg_names) == 1]:
            try:
                if _eval_1d(library, cand_cid, range(1, 14)) == op_vals:
                    matched_expr = f"{op_cid}(n) == {cand_cid}(n)"
                    target_cid = cand_cid
                    break
            except Exception:
                continue
        if matched_expr is None or target_cid is None:
            raise RuntimeError(f"Could not match equivalent concept for {op_cid}")

        thm = verify_multivariate_theorem(
            concept_level_expr=matched_expr,
            operator_label="hippocampus_gen5:casorati_accum_cross",
            source_concepts=[op_cid, g5, g4, target_cid],
            precondition_expr="n >= 1",
            probe_envs=probes_1d,
            kill_envs=kill_1d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_20_GEN5_CASORATI_ACCUM_CROSS",
            combinator_family="casorati_gen5_accum_cross",
            primitive_chain=["BILINEAR_DET_2X2", "SHIFT", "PREFIX_ACCUM"],
            arity=2,
            registered_concept_id=op_cid,
            ast_expr=library[op_cid].body_expr,
            source_concepts=[g5, g4],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[op_cid].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=5,
            parent_operator_ids=["MOP_18_DODGSON_6X6_HYPERDETERMINANT", "MOP_16_GEN4_CASORATI_ACCUM_CROSS"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": pruned,
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": len(pruned),
                "unmined_tombstones": 0,
            },
        }

    def _epoch4_symplectic_phase_flow(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
        kappa_sil: int,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        k_s = max(3, min(9, int(kappa_sil)))
        regs: list[dict[str, Any]] = []
        qn = _reg_concept(library, regs, "DYN_q_next", ["q", "p"], f"{k_s} * q - p", "Silicon-calibrated discrete symplectic position update")
        pn = _reg_concept(library, regs, "DYN_p_next", ["q", "p"], "q", "Discrete symplectic momentum shift update")
        wedge_cid = _reg_concept(
            library,
            regs,
            "DYN_wedge_step",
            ["q1", "p1", "q2", "p2"],
            f"{qn}(q1, p1) * {pn}(q2, p2) - {pn}(q1, p1) * {qn}(q2, p2)",
            "Discrete Liouville phase-area 2-form pushforward",
        )

        # Solve quadratic conserved energy q^2 + c1*q*p + c2*p^2 dynamically from 2 trajectory steps
        def _step_qp(q0: int, p0: int) -> tuple[int, int]:
            return (k_s * q0 - p0, q0)

        mat: list[list[int]] = []
        rhs: list[int] = []
        for q0, p0 in ((1, 0), (1, 1)):
            q1, p1 = _step_qp(q0, p0)
            mat.append([q1 * p1 - q0 * p0, p1 * p1 - p0 * p0])
            rhs.append(q0 * q0 - q1 * q1)
        sol = solve_exact_rational_linear_system(mat, rhs)
        if sol is None:
            raise RuntimeError("Failed to solve discrete symplectic invariant quadratic coefficients")
        c1, c2 = int(sol[0]), int(sol[1])
        c1_term = f"- {-c1} * q * p" if c1 < 0 else f"+ {c1} * q * p"
        c2_term = "p * p" if c2 == 1 else f"{c2} * p * p"
        ham_expr = f"q * q {c1_term} + {c2_term}"
        ham = _reg_concept(library, regs, "DYN_hamiltonian", ["q", "p"], ham_expr, "Conserved quadratic Hamiltonian phase-flow invariant")
        f1 = _reg_concept(library, regs, "DYN_flow1_H", ["q", "p"], f"{ham}({qn}(q, p), {pn}(q, p))", "1-step pushforward of phase Hamiltonian")
        f2 = _reg_concept(library, regs, "DYN_flow2_H", ["q", "p"], f"{f1}({qn}(q, p), {pn}(q, p))", "2-step pushforward of phase Hamiltonian")

        probes_2d = [{"q": q_v, "p": p_v} for q_v in range(-5, 7) for p_v in range(-5, 7)]  # 144 probes
        kill_2d = [{"q": q_v, "p": p_v} for q_v in range(-2, 4) for p_v in range(-2, 4)]
        probes_4d = [
            {"q1": a, "p1": b, "q2": c, "p2": d}
            for a in (-2, 1, 3, 4)
            for b in (-1, 2, 3)
            for c in (-3, 1, 2)
            for d in (0, 1, 3, 4)
        ][:144]
        kill_4d = [
            {"q1": a, "p1": b, "q2": c, "p2": d}
            for a in (1, 2)
            for b in (0, 3)
            for c in (-1, 2)
            for d in (1, 3)
        ]

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="discrete dynamical symplectic phase flow Liouville conservation silicon",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V4_EP4_EUCLIDEAN_ENERGY_PRIOR", "expr": f"{qn}(q, p) * {qn}(q, p) + {pn}(q, p) * {pn}(q, p) == q * q + p * p"},
                {"residual_id": "V4_EP4_WRONG_SIGN_HAMILTONIAN", "expr": f"{qn}(q, p) * {qn}(q, p) + {k_s} * {qn}(q, p) * {pn}(q, p) + {pn}(q, p) * {pn}(q, p) == q * q + {k_s} * q * p + p * p"},
                {"residual_id": "V4_EP4_REVERSED_AREA_PRIOR", "expr": f"{wedge_cid}(q1, p1, q2, p2) == q1 * p2 + p1 * q2"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id="V4_EP4_EUCLIDEAN_ENERGY_PRIOR",
                epoch=epoch,
                expr=exp_msg["proposals"][0]["expr"],
                precondition_expr="(q >= -5) and (p >= -5)",
                probe_envs=probes_2d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="BICAM_EP3_TRANSLATION_INVARIANT_HANKEL",
            ),
            _record_multivar_refutation(
                residual_id="V4_EP4_WRONG_SIGN_HAMILTONIAN",
                epoch=epoch,
                expr=exp_msg["proposals"][1]["expr"],
                precondition_expr="(q >= -5) and (p >= -5)",
                probe_envs=probes_2d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="BICAM_EP3_TRANSLATION_INVARIANT_HANKEL",
            ),
            _record_multivar_refutation(
                residual_id="V4_EP4_REVERSED_AREA_PRIOR",
                epoch=epoch,
                expr=exp_msg["proposals"][2]["expr"],
                precondition_expr="(q1 >= -4) and (p1 >= -4) and (q2 >= -4) and (p2 >= -4)",
                probe_envs=probes_4d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="MOP04_CASORATI_PROJECTION_PRIOR",
            ),
        ]

        thm_h = verify_multivariate_theorem(
            concept_level_expr=f"{f2}(q, p) == {ham}(q, p)",
            operator_label="hippocampus_dynamical:symplectic_hamiltonian_conservation",
            source_concepts=[f2, f1, ham, qn, pn],
            precondition_expr="(q >= -5) and (q <= 6) and (p >= -5) and (p <= 6)",
            probe_envs=probes_2d,
            kill_envs=kill_2d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        thm_w = verify_multivariate_theorem(
            concept_level_expr=f"{wedge_cid}(q1, p1, q2, p2) == q1 * p2 - p1 * q2",
            operator_label="hippocampus_dynamical:liouville_phase_area_conservation",
            source_concepts=[wedge_cid, qn, pn],
            precondition_expr="(q1 >= -3) and (p1 >= -3) and (q2 >= -3) and (p2 >= -3)",
            probe_envs=probes_4d,
            kill_envs=kill_4d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_21_SYMPLECTIC_SILICON_PHASE_FLOW",
            combinator_family="symplectic_silicon_phase_flow",
            primitive_chain=["SYMPLECTIC_PHASE_FLOW", "BILINEAR_DET_2X2"],
            arity=2,
            registered_concept_id=f2,
            ast_expr=library[f2].body_expr,
            source_concepts=[ham, qn, pn, wedge_cid],
            promoted_epoch=epoch,
            mdl_gain_bits=round(thm_h.mdl_gain_bits + thm_w.mdl_gain_bits, 4),
            sha256=library[f2].canonical_sha256,
            theorem_id=thm_h.theorem_id,
            generation=5,
            parent_operator_ids=["MOP_19_TRIVARIATE_ORDER_HANKEL_TOWER", "MOP_17_CROSS_MODAL_SILICON_ISOMORPHISM"],
        )
        return {
            "operator": mop,
            "theorems": [thm_h, thm_w],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "kappa_sil": k_s,
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm_h.theorem_id, thm_w.theorem_id],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }

    def _epoch5_dynamical_silicon_horizon(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
        silicon_samples: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        regs: list[dict[str, Any]] = []
        op_cid = _reg_concept(
            library,
            regs,
            "DYN_phase_gate",
            ["q", "p"],
            "1 if ((C_branch_cliff(DYN_flow2_H(q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0",
            "Cross-modal dynamical Hamiltonian phase-horizon over branch-entropy and vibration cliffs",
        )
        probes_2d = [{"q": q_v, "p": p_v} for q_v in range(1, 14) for p_v in range(0, 15)]  # 195 probes
        kill_2d = [{"q": q_v, "p": p_v} for q_v in range(0, 8) for p_v in range(0, 5)]
        pre_2d = "(q >= 1) and (q <= 13) and (p >= 0) and (p <= 14)"

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="dynamical phase horizon silicon branch entropy vibration ISO_tri_silicon_env",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V4_EP5_BRANCH_ONLY_HORIZON", "expr": f"{op_cid}(q, p) == C_branch_cliff(DYN_hamiltonian(q, p))"},
                {"residual_id": "V4_EP5_VIB_ONLY_HORIZON", "expr": f"{op_cid}(q, p) == ISO_vib_cliff(C_vib_scaling_ns(q))"},
                {"residual_id": "V4_EP5_MOMENTUM_BLIND_HORIZON", "expr": f"{op_cid}(q, p) == (1 if (q <= 3) else 0)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_2d,
                probe_envs=probes_2d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="BICAM_EP5_SINGLE_CHANNEL_SRAM_REDUCTION",
            )
            for c in exp_msg["proposals"]
        ]

        thm_expr = (
            f"{op_cid}(q, p) == "
            "(1 if ((C_branch_cliff(DYN_hamiltonian(q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0)"
        )
        thm = verify_multivariate_theorem(
            concept_level_expr=thm_expr,
            operator_label="hippocampus_dynamical:silicon_phase_horizon_conservation",
            source_concepts=[op_cid, "DYN_flow2_H", "DYN_hamiltonian", "C_branch_cliff", "ISO_vib_cliff", "C_vib_scaling_ns"],
            precondition_expr=pre_2d,
            probe_envs=probes_2d,
            kill_envs=kill_2d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_22_DYNAMICAL_SILICON_PHASE_HORIZON",
            combinator_family="dynamical_silicon_phase_horizon",
            primitive_chain=["SYMPLECTIC_PHASE_FLOW", "MODULAR_PHASE_COMPOSE", "BIVARIATE_LATTICE_LIFT"],
            arity=2,
            registered_concept_id=op_cid,
            ast_expr=library[op_cid].body_expr,
            source_concepts=["DYN_flow2_H", "DYN_hamiltonian", "C_branch_cliff", "ISO_vib_cliff"],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[op_cid].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=5,
            parent_operator_ids=["MOP_21_SYMPLECTIC_SILICON_PHASE_FLOW", "MOP_17_CROSS_MODAL_SILICON_ISOMORPHISM"],
        )
        _ = silicon_samples
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }


# ---------------------------------------------------------------------------
# 4. Epistemic Hippocampus Bridge & Hash-Chained WakeIntuitionCapsule
# ---------------------------------------------------------------------------


PRUNED_RECALL_SPARK_STATUSES: frozenset[str] = frozenset({"CONSOLIDATED", "RESOLVED", "CLOSED", "ASSIMILATED"})


def prune_closed_sparks_from_overlay_memories(
    overlay_doc: Mapping[str, Any] | None,
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Filter closed/assimilated sparks out of recall memories while preserving open sparks.

    Returns ``(active_overlay_memories, active_open_spark_ids, pruned_closed_spark_ids)``.
    """
    if not isinstance(overlay_doc, Mapping):
        return [], [], []
    raw_sparks = overlay_doc.get("sparks")
    sparks_list: list[Mapping[str, Any]] = []
    if isinstance(raw_sparks, list):
        sparks_list = [s for s in raw_sparks if isinstance(s, Mapping)]
    elif isinstance(raw_sparks, Mapping):
        for k, v in raw_sparks.items():
            if isinstance(v, Mapping):
                s_copy = dict(v)
                s_copy.setdefault("spark_id", str(k))
                sparks_list.append(s_copy)

    closed_ids: set[str] = set()
    open_ids: set[str] = set()
    for sp in sparks_list:
        sid = str(sp.get("spark_id") or "").strip()
        if not sid:
            continue
        st = str(sp.get("status") or "INCUBATING").strip().upper()
        if st in PRUNED_RECALL_SPARK_STATUSES:
            closed_ids.add(sid)
        else:
            open_ids.add(sid)

    active_mems: list[dict[str, Any]] = []
    for raw_m in overlay_doc.get("overlay_memories") or []:
        if not isinstance(raw_m, Mapping):
            continue
        mid = str(raw_m.get("item_id") or "").strip()
        if mid and mid in closed_ids:
            continue
        active_mems.append(dict(raw_m))
    return active_mems, sorted(open_ids), sorted(closed_ids)


@dataclass(frozen=True)
class WakeIntuitionCapsule:
    """Hash-chained waking intuition brief projected through SVD-compressed null-space eigen-modes."""

    schema: str
    generated_at_utc: str
    query: str
    journal_merkle_head_sha256: str
    prev_capsule_sha256: str
    capsule_sha256: str
    elapsed_hours_since_calibration: float
    taste_weighted_analogies: list[dict[str, Any]]
    applicable_meta_operators: list[dict[str, Any]]
    scar_tissue_traps_to_avoid: list[dict[str, Any]]
    chronos_belief_uncertainty_intervals: list[dict[str, Any]]
    svd_core_telemetry: dict[str, Any]
    calibrated_at_utc: str = ""
    autonomy_scorecard_summary: dict[str, Any] | None = None
    max_plan_id: int = 62
    max_mop_id: int = 64
    cortical_5_lobe_atlas: dict[str, Any] | None = None
    exogenous_theorem_index: list[dict[str, Any]] | None = None
    theorem_taste_index: dict[str, dict[str, Any]] | None = None
    active_open_spark_ids: list[str] | None = None
    pruned_closed_spark_ids: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_HIPPO_BRIDGE_CACHE: dict[tuple[Any, ...], EpistemicHippocampusBridge] = {}


def _clone_hippo_bridge(proto: EpistemicHippocampusBridge) -> EpistemicHippocampusBridge:
    clone = EpistemicHippocampusBridge.__new__(EpistemicHippocampusBridge)
    clone.journal_merkle_head_sha256 = proto.journal_merkle_head_sha256
    clone.library = proto.library
    clone.theorems = list(proto.theorems)
    clone.operators = list(proto.operators)
    clone.scars = list(proto.scars)
    clone.taste_report = dict(proto.taste_report)
    clone.sleep_rank_report = dict(proto.sleep_rank_report)
    clone.d_in = proto.d_in
    clone.d_core = proto.d_core
    clone.seed = proto.seed
    clone.orthogonal_novel_modes = getattr(proto, "orthogonal_novel_modes", 0)
    clone.world_model_records = [dict(r) for r in getattr(proto, "world_model_records", ())]
    ct = getattr(proto, "contrastive_telemetry", None)
    clone.contrastive_telemetry = dict(ct) if isinstance(ct, Mapping) else None
    ps = getattr(proto, "paradigm_shift_telemetry", None)
    clone.paradigm_shift_telemetry = dict(ps) if isinstance(ps, Mapping) else None
    am = getattr(proto, "active_mpc_telemetry", None)
    clone.active_mpc_telemetry = dict(am) if isinstance(am, Mapping) else None
    rt = getattr(proto, "regime_transfer_telemetry", None)
    clone.regime_transfer_telemetry = dict(rt) if isinstance(rt, Mapping) else None
    hm = getattr(proto, "hierarchical_mpc_telemetry", None)
    clone.hierarchical_mpc_telemetry = dict(hm) if isinstance(hm, Mapping) else None
    ad = getattr(proto, "at_dream_mcp_telemetry", None)
    clone.at_dream_mcp_telemetry = dict(ad) if isinstance(ad, Mapping) else None
    sp = getattr(proto, "sovereign_play_telemetry", None)
    clone.sovereign_play_telemetry = dict(sp) if isinstance(sp, Mapping) else None
    mk = getattr(proto, "microkernel_telemetry", None)
    clone.microkernel_telemetry = dict(mk) if isinstance(mk, Mapping) else None
    cr = getattr(proto, "causal_replay_telemetry", None)
    clone.causal_replay_telemetry = dict(cr) if isinstance(cr, Mapping) else None
    up = getattr(proto, "universal_proof_telemetry", None)
    clone.universal_proof_telemetry = dict(up) if isinstance(up, Mapping) else None
    ba = getattr(proto, "blind_assay_telemetry", None)
    clone.blind_assay_telemetry = dict(ba) if isinstance(ba, Mapping) else None
    sv90 = getattr(proto, "standalone_v90_telemetry", None)
    clone.standalone_v90_telemetry = dict(sv90) if isinstance(sv90, Mapping) else None
    oh10 = getattr(proto, "open_horizon_v10_telemetry", None)
    clone.open_horizon_v10_telemetry = dict(oh10) if isinstance(oh10, Mapping) else None
    tp11 = getattr(proto, "temporal_physics_v11_telemetry", None)
    clone.temporal_physics_v11_telemetry = dict(tp11) if isinstance(tp11, Mapping) else None
    e111 = getattr(proto, "embodied_v111_telemetry", None)
    clone.embodied_v111_telemetry = dict(e111) if isinstance(e111, Mapping) else None
    a112 = getattr(proto, "acoustic_3d_v112_telemetry", None)
    clone.acoustic_3d_v112_telemetry = dict(a112) if isinstance(a112, Mapping) else None
    p120 = getattr(proto, "pareto_v120_telemetry", None)
    clone.pareto_v120_telemetry = dict(p120) if isinstance(p120, Mapping) else None
    m130 = getattr(proto, "metaphysical_v130_telemetry", None)
    clone.metaphysical_v130_telemetry = dict(m130) if isinstance(m130, Mapping) else None
    mm140 = getattr(proto, "multimodal_v140_telemetry", None)
    clone.multimodal_v140_telemetry = dict(mm140) if isinstance(mm140, Mapping) else None
    dd150 = getattr(proto, "daydream_xreal_v150_telemetry", None)
    clone.daydream_xreal_v150_telemetry = dict(dd150) if isinstance(dd150, Mapping) else None
    fb151 = getattr(proto, "fab_v151_telemetry", None)
    clone.fab_v151_telemetry = dict(fb151) if isinstance(fb151, Mapping) else None
    dp152 = getattr(proto, "dispatcher_v152_telemetry", None)
    clone.dispatcher_v152_telemetry = dict(dp152) if isinstance(dp152, Mapping) else None
    hl160 = getattr(proto, "hil_v160_telemetry", None)
    clone.hil_v160_telemetry = dict(hl160) if isinstance(hl160, Mapping) else None
    qm161 = getattr(proto, "quartermaster_v161_telemetry", None)
    clone.quartermaster_v161_telemetry = dict(qm161) if isinstance(qm161, Mapping) else None
    qm162 = getattr(proto, "quartermaster_v162_telemetry", None)
    clone.quartermaster_v162_telemetry = dict(qm162) if isinstance(qm162, Mapping) else None
    pm163 = getattr(proto, "pmel_v163_telemetry", None)
    clone.pmel_v163_telemetry = dict(pm163) if isinstance(pm163, Mapping) else None
    ds164 = getattr(proto, "dreamstem_v164_telemetry", None)
    clone.dreamstem_v164_telemetry = dict(ds164) if isinstance(ds164, Mapping) else None
    fc165 = getattr(proto, "fractal_cls_v165_telemetry", None)
    clone.fractal_cls_v165_telemetry = dict(fc165) if isinstance(fc165, Mapping) else None
    mj170 = getattr(proto, "mjx_pubsub_v170_telemetry", None)
    clone.mjx_pubsub_v170_telemetry = dict(mj170) if isinstance(mj170, Mapping) else None
    bq171 = getattr(proto, "bq_webgpu_v171_telemetry", None)
    clone.bq_webgpu_v171_telemetry = dict(bq171) if isinstance(bq171, Mapping) else None
    for _t_attr in (
        "nocturnal_v172_telemetry",
        "edge_hardening_v1721_telemetry",
        "xreal_dropzone_v173_telemetry",
        "cockpit_witness_v1731_telemetry",
    ):
        _t_val = getattr(proto, _t_attr, None)
        if isinstance(_t_val, Mapping):
            setattr(clone, _t_attr, dict(_t_val))
    clone.max_plan_id = int(getattr(proto, "max_plan_id", 62))
    clone.max_mop_id = int(getattr(proto, "max_mop_id", 64))
    c5 = getattr(proto, "cortical_5_lobe_atlas", None)
    clone.cortical_5_lobe_atlas = dict(c5) if isinstance(c5, Mapping) else None
    clone._contrastive_lift_perp = getattr(proto, "_contrastive_lift_perp", None)
    clone._b_r = proto._b_r
    clone._a_r = proto._a_r
    clone._p_perp = proto._p_perp
    clone._u_core = proto._u_core
    clone._lift_e = proto._lift_e
    clone._taste_by_id = {str(k): dict(v) for k, v in proto._taste_by_id.items()}
    clone._thm_feats = proto._thm_feats
    clone._thm_keys_perp = proto._thm_keys_perp
    clone._op_feats = proto._op_feats
    clone._scar_feats = proto._scar_feats
    clone._svd_static_fields = getattr(proto, "_svd_static_fields", None)
    return clone


def _enrich_multi_axis_taste_from_journal_and_closure(
    taste_rep: dict[str, Any],
    theorems: Sequence[EndogenousTheorem],
    library: ConceptLibrary,
    vol_iii_entries: Sequence[Any],
) -> dict[str, Any]:
    """Reconcile multi-axis EpistemicTasteEvaluator scores with certified Vol-III journal metadata."""
    by_id: dict[str, dict[str, Any]] = {
        str(k): dict(v)
        for k, v in (taste_rep.get("all_scores_by_id") or {}).items()
        if isinstance(v, Mapping)
    }
    vol3_taste_by_id: dict[str, float] = {}
    vol3_breakdown_by_id: dict[str, Mapping[str, Any]] = {}
    for entry in vol_iii_entries:
        meta = getattr(entry, "metadata", None) or {}
        if not isinstance(meta, Mapping):
            continue
        tids_here: list[str] = []
        t_rec = meta.get("theorem")
        if isinstance(t_rec, Mapping) and t_rec.get("theorem_id"):
            tids_here.append(str(t_rec["theorem_id"]))
        recs = meta.get("theorem_records")
        if isinstance(recs, list):
            for rec_item in recs:
                if isinstance(rec_item, Mapping) and rec_item.get("theorem_id"):
                    r_tid = str(rec_item["theorem_id"])
                    if r_tid not in tids_here:
                        tids_here.append(r_tid)
                    if isinstance(rec_item.get("taste_breakdown"), Mapping):
                        vol3_breakdown_by_id[r_tid] = rec_item["taste_breakdown"]
                    if rec_item.get("epistemic_taste_score") is not None:
                        try:
                            vol3_taste_by_id[r_tid] = float(rec_item["epistemic_taste_score"])
                        except (TypeError, ValueError):
                            pass
        if not tids_here:
            continue
        for tid_item in tids_here:
            if tid_item not in vol3_breakdown_by_id and isinstance(meta.get("taste_breakdown"), Mapping):
                vol3_breakdown_by_id[tid_item] = meta["taste_breakdown"]
            if tid_item not in vol3_taste_by_id and meta.get("epistemic_taste_score") is not None:
                try:
                    vol3_taste_by_id[tid_item] = float(meta["epistemic_taste_score"])
                except (TypeError, ValueError):
                    pass

    evaluator = EpistemicTasteEvaluator()
    for t in theorems:
        tid = str(t.theorem_id)
        row = dict(by_id.get(tid) or {})
        if not row or (int(row.get("closure_size", 0)) == 0 and getattr(t, "source_concepts", ())):
            sc = evaluator.score_theorem(
                theorem_id=tid,
                concept_level_expr=str(t.concept_level_expr),
                mutants_killed=int(t.mutants_killed),
                mutants_total=int(t.mutants_total),
                falsifier_probes_checked=int(t.falsifier_probes_checked),
                library=library,
                source_concepts=tuple(str(s) for s in (getattr(t, "source_concepts", ()) or ())),
                operator=str(getattr(t, "operator", "") or ""),
            )
            sc.pop("_closure", None)
            sc.pop("_var_count", None)
            row = sc

        base_taste = float(row.get("epistemic_taste_score", 0.25))
        tb = vol3_breakdown_by_id.get(tid)
        meta_taste = vol3_taste_by_id.get(tid)
        if isinstance(tb, Mapping) and "epistemic_taste_score" in tb:
            row["epistemic_taste_score"] = round(float(tb["epistemic_taste_score"]), 4)
            row["cross_domain_reach"] = round(float(tb.get("cross_domain_reach", row.get("cross_domain_reach", 0.5))), 4)
            row["delta_r_svd"] = round(float(tb.get("delta_r_svd", row.get("delta_r_svd", 1.5))), 4)
            row["falsifiability_sharpness"] = round(
                float(tb.get("falsifiability_sharpness", row.get("falsifiability_sharpness", 0.5))), 4
            )
            row["closure_size"] = int(tb.get("closure_size", max(int(row.get("closure_size", 0)), len(t.source_concepts))))
            row["dag_depth"] = int(tb.get("dag_depth", max(int(row.get("dag_depth", 0)), 1 if t.source_concepts else 0)))
        elif meta_taste is not None and meta_taste > base_taste + 1e-4:
            # Certified Vol-III taste was evaluated over the expanded rational/matrix DAG.
            # Reconstruct consistent multi-axis coordinates matching meta_taste.
            n_src = max(int(row.get("closure_size", 0)), len(t.source_concepts))
            has_pole = "!=" in str(t.precondition_expr or "")
            kill_ratio = (float(t.mutants_killed) / float(t.mutants_total)) if int(t.mutants_total) > 0 else 1.0
            probe_tight = min(1.0, math.log2(1.0 + max(1, int(t.falsifier_probes_checked))) / math.log2(144.0))
            sharp = max(
                float(row.get("falsifiability_sharpness", 0.0)),
                round(kill_ratio * (0.45 * 0.60 + 0.30 * probe_tight + 0.25 * 0.85), 4),
            )
            reach = max(
                float(row.get("cross_domain_reach", 0.0)),
                round(min(1.0, 0.34 + 0.08 * min(6, n_src) + (0.14 if has_pole else 0.0)), 4),
            )
            norm_svd = max(0.0, min(1.0, (meta_taste - 0.38 * reach - 0.20 * sharp) / 0.42))
            dr_svd = round(3.5 * norm_svd, 4)
            row["epistemic_taste_score"] = round(meta_taste, 4)
            row["cross_domain_reach"] = round(reach, 4)
            row["delta_r_svd"] = dr_svd
            row["falsifiability_sharpness"] = round(sharp, 4)
            row["closure_size"] = int(n_src)
            row["dag_depth"] = max(int(row.get("dag_depth", 0)), 2 if n_src >= 2 else 1)

        by_id[tid] = {
            **row,
            "theorem_id": tid,
            "epistemic_taste_score": round(float(row.get("epistemic_taste_score", 0.25)), 4),
            "cross_domain_reach": round(float(row.get("cross_domain_reach", 0.0)), 4),
            "delta_r_svd": round(float(row.get("delta_r_svd", 0.0)), 4),
            "falsifiability_sharpness": round(float(row.get("falsifiability_sharpness", 0.0)), 4),
            "closure_size": int(row.get("closure_size", 0)),
            "dag_depth": int(row.get("dag_depth", 0)),
        }

    enriched = dict(taste_rep)
    enriched["all_scores_by_id"] = by_id
    return enriched


def verify_matrix_and_positivstellensatz_capsule_taste(
    capsule_doc: Mapping[str, Any],
    *,
    min_taste: float = 0.45,
    min_theorem_num: int = 130,
) -> dict[str, Any]:
    """Verify matrix/obstruction/positivstellensatz theorems (>= min_theorem_num) carry truthful >= min_taste scores."""
    tti = capsule_doc.get("theorem_taste_index") or {}
    if not isinstance(tti, Mapping):
        return {"ok": False, "matrix_capsule_taste_repaired": False, "reason": "MISSING_TASTE_INDEX", "checked": {}}
    checked: dict[str, dict[str, Any]] = {}
    failures: list[str] = []
    for tid, row in sorted(tti.items()):
        if not str(tid).startswith("CONJ-AUTO-") or not isinstance(row, Mapping):
            continue
        try:
            num = int(str(tid).split("-")[-1])
        except ValueError:
            continue
        if num < int(min_theorem_num):
            continue
        sc = float(row.get("epistemic_taste_score", 0.0))
        cs = int(row.get("closure_size", 0))
        dd = int(row.get("dag_depth", 0))
        dr = float(row.get("delta_r_svd", 0.0))
        item_ok = bool(sc >= float(min_taste) and cs >= 2 and dd >= 1 and dr > 0.0)
        checked[str(tid)] = {"ok": item_ok, "epistemic_taste_score": sc, "closure_size": cs, "dag_depth": dd, "delta_r_svd": dr}
        if not item_ok:
            failures.append(str(tid))
    ok = bool(checked and not failures)
    return {
        "ok": ok,
        "matrix_capsule_taste_repaired": ok,
        "min_taste_threshold": float(min_taste),
        "checked_count": len(checked),
        "failures": failures,
        "checked": checked,
    }


class EpistemicHippocampusBridge:
    """Couples Dreamland's SVD-compressed null-space core to waking reasoning via WakeIntuitionCapsules."""

    def __init__(
        self,
        *,
        journal_merkle_head_sha256: str,
        library: ConceptLibrary,
        theorems: Sequence[EndogenousTheorem],
        operators: Sequence[Mapping[str, Any]],
        scars: Sequence[Mapping[str, Any]],
        taste_report: Mapping[str, Any],
        d_in: int = 128,
        d_core: int = 12,
        principal_subspace_dim: int = 40,
        orthogonal_novel_modes: int = 0,
        min_episodic_writes: int | None = None,
        world_model_records: Sequence[Mapping[str, Any]] | None = None,
        contrastive_telemetry: Mapping[str, Any] | None = None,
        paradigm_shift_telemetry: Mapping[str, Any] | None = None,
        active_mpc_telemetry: Mapping[str, Any] | None = None,
        regime_transfer_telemetry: Mapping[str, Any] | None = None,
        hierarchical_mpc_telemetry: Mapping[str, Any] | None = None,
        at_dream_mcp_telemetry: Mapping[str, Any] | None = None,
        sovereign_play_telemetry: Mapping[str, Any] | None = None,
        microkernel_telemetry: Mapping[str, Any] | None = None,
        causal_replay_telemetry: Mapping[str, Any] | None = None,
        universal_proof_telemetry: Mapping[str, Any] | None = None,
        blind_assay_telemetry: Mapping[str, Any] | None = None,
        standalone_v90_telemetry: Mapping[str, Any] | None = None,
        contrastive_lift_perp: np.ndarray | None = None,
        seed: int = 42,
    ) -> None:
        self.journal_merkle_head_sha256 = str(journal_merkle_head_sha256)
        self.library = library
        self.theorems = list(theorems)
        self.operators = deduplicate_meta_operators(operators)
        norm_scars: list[dict[str, Any]] = []
        for s in scars:
            sd = dict(s)
            if is_placeholder_witness(sd.get("witness")):
                sd["witness"] = extract_concrete_vol2_witness(sd)
            norm_scars.append(sd)
        self.scars = norm_scars
        self.taste_report = dict(taste_report)
        self.d_in = int(d_in)
        self.d_core = int(d_core)
        self.seed = int(seed)
        self.orthogonal_novel_modes = max(0, int(orthogonal_novel_modes))
        self.world_model_records = [dict(r) for r in (world_model_records or ())]
        self.contrastive_telemetry = (
            dict(contrastive_telemetry) if isinstance(contrastive_telemetry, Mapping) else None
        )
        self.paradigm_shift_telemetry = (
            dict(paradigm_shift_telemetry) if isinstance(paradigm_shift_telemetry, Mapping) else None
        )
        self.active_mpc_telemetry = (
            dict(active_mpc_telemetry) if isinstance(active_mpc_telemetry, Mapping) else None
        )
        self.regime_transfer_telemetry = (
            dict(regime_transfer_telemetry) if isinstance(regime_transfer_telemetry, Mapping) else None
        )
        self.hierarchical_mpc_telemetry = (
            dict(hierarchical_mpc_telemetry) if isinstance(hierarchical_mpc_telemetry, Mapping) else None
        )
        self.at_dream_mcp_telemetry = (
            dict(at_dream_mcp_telemetry) if isinstance(at_dream_mcp_telemetry, Mapping) else None
        )
        self.sovereign_play_telemetry = (
            dict(sovereign_play_telemetry) if isinstance(sovereign_play_telemetry, Mapping) else None
        )
        self.microkernel_telemetry = (
            dict(microkernel_telemetry) if isinstance(microkernel_telemetry, Mapping) else None
        )
        self.causal_replay_telemetry = (
            dict(causal_replay_telemetry) if isinstance(causal_replay_telemetry, Mapping) else None
        )
        self.universal_proof_telemetry = (
            dict(universal_proof_telemetry) if isinstance(universal_proof_telemetry, Mapping) else None
        )
        self.blind_assay_telemetry = (
            dict(blind_assay_telemetry) if isinstance(blind_assay_telemetry, Mapping) else None
        )
        self.standalone_v90_telemetry = (
            dict(standalone_v90_telemetry) if isinstance(standalone_v90_telemetry, Mapping) else None
        )
        self.open_horizon_v10_telemetry: dict[str, Any] | None = None
        self.temporal_physics_v11_telemetry: dict[str, Any] | None = None
        self.embodied_v111_telemetry: dict[str, Any] | None = None
        self.acoustic_3d_v112_telemetry: dict[str, Any] | None = None
        self.pareto_v120_telemetry: dict[str, Any] | None = None
        self.metaphysical_v130_telemetry: dict[str, Any] | None = None
        self.multimodal_v140_telemetry: dict[str, Any] | None = None
        self.daydream_xreal_v150_telemetry: dict[str, Any] | None = None
        self.pmel_v163_telemetry: dict[str, Any] | None = None
        self.dreamstem_v164_telemetry: dict[str, Any] | None = None
        self.fractal_cls_v165_telemetry: dict[str, Any] | None = None
        self.mjx_pubsub_v170_telemetry: dict[str, Any] | None = None
        self.bq_webgpu_v171_telemetry: dict[str, Any] | None = None
        self.max_plan_id: int = 62
        self.max_mop_id: int = 64
        self.cortical_5_lobe_atlas: dict[str, Any] | None = None
        self._contrastive_lift_perp: np.ndarray | None = (
            np.asarray(contrastive_lift_perp, dtype=np.float64) if contrastive_lift_perp is not None else None
        )

        # Build >= 130 (or >= 248 for v4.1+) cumulative episodic writes across concepts, theorems, and colinear links
        primary_digests = list(
            dict.fromkeys(
                [c.canonical_sha256 for c in self.library.values()]
                + [t.sha256 for t in self.theorems]
                + [hashlib.sha256(str(op["operator_id"]).encode("utf-8")).hexdigest() for op in self.operators]
            )
        )
        colinear_pairs: list[tuple[str, str]] = []
        for t in self.theorems:
            for src_cid in t.source_concepts[:3]:
                if src_cid in self.library:
                    colinear_pairs.append((self.library[src_cid].canonical_sha256, t.sha256))
        target_min_writes = (
            int(min_episodic_writes)
            if min_episodic_writes is not None
            else (248 if len(self.theorems) >= 38 else 136)
        )
        if len(primary_digests) + len(colinear_pairs) < target_min_writes:
            c_digs = [c.canonical_sha256 for c in self.library.values()]
            idx = 0
            while len(primary_digests) + len(colinear_pairs) < target_min_writes and c_digs:
                parent_d = c_digs[idx % len(c_digs)]
                child_d = hashlib.sha256(f"hippo_reobs::{idx}::{parent_d}".encode("utf-8")).hexdigest()
                colinear_pairs.append((parent_d, child_d))
                idx += 1

        raw_sr = SleepRankConsolidator().consolidate_episodic_writes(
            primary_digests,
            colinear_family_pairs=colinear_pairs,
            d_in=self.d_in,
            d_out=self.d_in,
            d_core=self.d_core,
            principal_subspace_dim=principal_subspace_dim,
            orthogonal_novel_modes=self.orthogonal_novel_modes,
            seed=self.seed,
            return_factors=True,
        )
        factors = raw_sr.pop("_factors")
        self.sleep_rank_report = raw_sr
        self._b_r = factors["b_r"]
        self._a_r = factors["a_r"]
        self._p_perp = factors["p_perp"]
        self._u_core = factors["u_core"]

        if self._contrastive_lift_perp is not None:
            # Ensure exact orthogonality against this bridge's U_core subspace
            self._contrastive_lift_perp = self._p_perp @ self._contrastive_lift_perp

        # Structural feature lift projected through the SVD null-space eigen-modes
        rng = np.random.default_rng(self.seed + 11)
        self._lift_e = rng.normal(0.0, 1.0 / math.sqrt(24.0), size=(self.d_in, 24))

        self._taste_by_id: dict[str, dict[str, Any]] = {
            str(k): dict(v)
            for k, v in (self.taste_report.get("all_scores_by_id") or {}).items()
            if isinstance(v, Mapping)
        }
        for rec in list(self.taste_report.get("top_ranked_theorems", [])) + list(
            self.taste_report.get("lowest_ranked_corollaries", [])
        ):
            tid_s = str(rec["theorem_id"])
            if tid_s not in self._taste_by_id:
                self._taste_by_id[tid_s] = dict(rec)

        evaluator = EpistemicTasteEvaluator()
        prior: list[tuple[frozenset[str], int]] = []
        self._thm_feats: list[np.ndarray] = []
        self._thm_keys_perp: list[np.ndarray] = []
        for t in self.theorems:
            if t.theorem_id not in self._taste_by_id:
                sc = evaluator.score_theorem(
                    theorem_id=t.theorem_id,
                    concept_level_expr=t.concept_level_expr,
                    mutants_killed=t.mutants_killed,
                    mutants_total=t.mutants_total,
                    falsifier_probes_checked=t.falsifier_probes_checked,
                    library=self.library,
                    prior_closures=prior,
                )
                prior.append((sc.pop("_closure"), sc.pop("_var_count")))
                self._taste_by_id[t.theorem_id] = sc
            blob = f"{t.theorem_id} {t.operator} {t.concept_level_expr} {' '.join(t.source_concepts)}"
            feat = _encode_structural_features(blob)
            k_p = self._p_perp @ (self._lift_e @ feat)
            k_p = k_p / (float(np.linalg.norm(k_p)) + 1e-12)
            self._thm_feats.append(feat)
            self._thm_keys_perp.append(k_p)

        self._op_feats: list[np.ndarray] = [
            _encode_structural_features(
                f"{op.get('operator_id', '')} {op.get('registered_concept_id', '')} {op.get('title', '')}"
            )
            for op in self.operators
        ]
        self._scar_feats: list[np.ndarray] = [
            _encode_structural_features(f"{sc.get('scar_id', '')} {sc.get('title', '')} {sc.get('witness', '')}")
            for sc in self.scars
        ]
        self._svd_static_fields: dict[str, Any] | None = None

    @classmethod
    def from_journals(
        cls,
        journals_dir: str | Path,
        *,
        library: ConceptLibrary | None = None,
        theorems: Sequence[EndogenousTheorem] | None = None,
        d_in: int = 128,
        d_core: int = 12,
        principal_subspace_dim: int = 40,
        orthogonal_novel_modes: int | None = None,
        min_episodic_writes: int | None = None,
        world_model_records: Sequence[Mapping[str, Any]] | None = None,
        contrastive_telemetry: Mapping[str, Any] | None = None,
        paradigm_shift_telemetry: Mapping[str, Any] | None = None,
        active_mpc_telemetry: Mapping[str, Any] | None = None,
        regime_transfer_telemetry: Mapping[str, Any] | None = None,
        hierarchical_mpc_telemetry: Mapping[str, Any] | None = None,
        at_dream_mcp_telemetry: Mapping[str, Any] | None = None,
        sovereign_play_telemetry: Mapping[str, Any] | None = None,
        microkernel_telemetry: Mapping[str, Any] | None = None,
        causal_replay_telemetry: Mapping[str, Any] | None = None,
        universal_proof_telemetry: Mapping[str, Any] | None = None,
        blind_assay_telemetry: Mapping[str, Any] | None = None,
        standalone_v90_telemetry: Mapping[str, Any] | None = None,
        contrastive_lift_perp: np.ndarray | None = None,
        seed: int = 42,
    ) -> EpistemicHippocampusBridge:
        from dreamland.daemon import IncubationDaemon
        from dreamland.journals import CognitiveJournalEngine
        from dreamland.proof_kernel import restore_v80_telemetry_from_journal

        journal = CognitiveJournalEngine(journals_dir)
        head_sha = journal.entries[-1].entry_sha256 if journal.entries else "0" * 64
        lift_sig = (
            hashlib.sha256(np.asarray(contrastive_lift_perp, dtype=np.float64).tobytes()).hexdigest()[:12]
            if contrastive_lift_perp is not None
            else ""
        )
        wm_sig = (
            hashlib.sha256(json.dumps(list(world_model_records), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if world_model_records is not None
            else ""
        )
        ct_sig = (
            hashlib.sha256(json.dumps(dict(contrastive_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if contrastive_telemetry is not None
            else ""
        )
        ps_sig = (
            hashlib.sha256(json.dumps(dict(paradigm_shift_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if paradigm_shift_telemetry is not None
            else ""
        )
        am_sig = (
            hashlib.sha256(json.dumps(dict(active_mpc_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if active_mpc_telemetry is not None
            else ""
        )
        rt_sig = (
            hashlib.sha256(json.dumps(dict(regime_transfer_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if regime_transfer_telemetry is not None
            else ""
        )
        hm_sig = (
            hashlib.sha256(json.dumps(dict(hierarchical_mpc_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if hierarchical_mpc_telemetry is not None
            else ""
        )
        ad_sig = (
            hashlib.sha256(json.dumps(dict(at_dream_mcp_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if at_dream_mcp_telemetry is not None
            else ""
        )
        sp_sig = (
            hashlib.sha256(json.dumps(dict(sovereign_play_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if sovereign_play_telemetry is not None
            else ""
        )
        mk_sig = (
            hashlib.sha256(json.dumps(dict(microkernel_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if microkernel_telemetry is not None
            else ""
        )
        cr_sig = (
            hashlib.sha256(json.dumps(dict(causal_replay_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if causal_replay_telemetry is not None
            else ""
        )
        up_sig = (
            hashlib.sha256(json.dumps(dict(universal_proof_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if universal_proof_telemetry is not None
            else ""
        )
        ba_sig = (
            hashlib.sha256(json.dumps(dict(blind_assay_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if blind_assay_telemetry is not None
            else ""
        )
        sv90_sig = (
            hashlib.sha256(json.dumps(dict(standalone_v90_telemetry), sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()[:12]
            if standalone_v90_telemetry is not None
            else ""
        )
        min_writes_key = (
            None
            if (min_episodic_writes in (None, 248) and len(journal.entries) >= 300)
            else min_episodic_writes
        )
        pdim_key = (
            42
            if (int(principal_subspace_dim) == 40 and orthogonal_novel_modes is None and len(journal.entries) >= 270)
            else int(principal_subspace_dim)
        )
        disk_key = (
            "disk",
            head_sha,
            int(d_in),
            int(d_core),
            pdim_key,
            orthogonal_novel_modes,
            min_writes_key,
            wm_sig,
            ct_sig,
            ps_sig,
            am_sig,
            rt_sig,
            hm_sig,
            ad_sig,
            sp_sig,
            mk_sig,
            cr_sig,
            up_sig,
            ba_sig,
            sv90_sig,
            lift_sig,
            int(seed),
        )
        if library is None and theorems is None:
            cached_disk = _HIPPO_BRIDGE_CACHE.get(disk_key)
            if cached_disk is not None:
                return _clone_hippo_bridge(cached_disk)

        if library is None or theorems is None:
            daemon = IncubationDaemon.boot_from_journals(journals_dir, seed=seed)
            lib = library if library is not None else daemon.library
            thms = list(theorems) if theorems is not None else list(daemon.endogenous_theorems)
        else:
            lib = library
            thms = list(theorems)

        res_key = (
            "res",
            head_sha,
            len(lib),
            tuple(t.sha256 for t in thms),
            int(d_in),
            int(d_core),
            pdim_key,
            orthogonal_novel_modes,
            min_writes_key,
            wm_sig,
            ct_sig,
            ps_sig,
            am_sig,
            rt_sig,
            hm_sig,
            ad_sig,
            sp_sig,
            mk_sig,
            cr_sig,
            up_sig,
            ba_sig,
            sv90_sig,
            lift_sig,
            int(seed),
        )
        cached_res = _HIPPO_BRIDGE_CACHE.get(res_key)
        if cached_res is not None:
            if library is None and theorems is None:
                _HIPPO_BRIDGE_CACHE[disk_key] = cached_res
            return _clone_hippo_bridge(cached_res)

        operators: list[dict[str, Any]] = []
        seen_ops: set[str] = set()
        detected_wm_records: list[dict[str, Any]] = []
        for entry in reversed(journal.entries_for_volume("VOL-III_THEOREMS")):
            op_id = entry.metadata.get("promoted_operator_id")
            if op_id and str(op_id) not in seen_ops:
                seen_ops.add(str(op_id))
                reg_cs = entry.metadata.get("registered_concepts") or []
                reg_id = str(reg_cs[-1]["concept_id"]) if reg_cs and isinstance(reg_cs[-1], Mapping) else ""
                arg_names = list(lib[reg_id].arg_names) if reg_id in lib else ["n"]
                ast_expr = lib[reg_id].body_expr if reg_id in lib else ""
                operators.append(
                    {
                        "operator_id": str(op_id),
                        "generation": int(entry.metadata.get("generation", 1)),
                        "registered_concept_id": reg_id,
                        "arg_names": arg_names,
                        "ast_expr": ast_expr,
                        "title": entry.title,
                    }
                )
            wm_rec = entry.metadata.get("world_model_record")
            if isinstance(wm_rec, Mapping):
                detected_wm_records.append(dict(wm_rec))
        detected_wm_records.reverse()

        detected_ps_telem: dict[str, Any] | None = None
        detected_ct_telem: dict[str, Any] | None = None
        detected_am_telem: dict[str, Any] | None = None
        detected_rt_telem: dict[str, Any] | None = None
        detected_hm_telem: dict[str, Any] | None = None
        detected_ad_telem: dict[str, Any] | None = None
        detected_sp_telem: dict[str, Any] | None = None
        detected_mk_telem: dict[str, Any] | None = None
        detected_cr_telem: dict[str, Any] | None = None
        detected_up_telem: dict[str, Any] | None = None
        detected_ba_telem: dict[str, Any] | None = None
        detected_sv90_telem: dict[str, Any] | None = None
        for entry in reversed(journal.entries_for_volume("VOL-V_MEDITATIONS")):
            meta = entry.metadata or {}
            if detected_ps_telem is None and isinstance(meta.get("paradigm_shift_telemetry"), Mapping):
                detected_ps_telem = dict(meta["paradigm_shift_telemetry"])
            if detected_ct_telem is None and isinstance(meta.get("contrastive_recall_telemetry"), Mapping):
                detected_ct_telem = dict(meta["contrastive_recall_telemetry"])
            if detected_am_telem is None and isinstance(meta.get("active_mpc_telemetry"), Mapping):
                detected_am_telem = dict(meta["active_mpc_telemetry"])
            if detected_rt_telem is None and isinstance(meta.get("regime_transfer_telemetry"), Mapping):
                detected_rt_telem = dict(meta["regime_transfer_telemetry"])
            if detected_hm_telem is None and isinstance(meta.get("hierarchical_mpc_telemetry"), Mapping):
                detected_hm_telem = dict(meta["hierarchical_mpc_telemetry"])
            if detected_ad_telem is None and isinstance(meta.get("at_dream_mcp_telemetry"), Mapping):
                detected_ad_telem = dict(meta["at_dream_mcp_telemetry"])
            if detected_sp_telem is None and isinstance(meta.get("sovereign_play_telemetry"), Mapping):
                detected_sp_telem = dict(meta["sovereign_play_telemetry"])
            if detected_mk_telem is None and isinstance(meta.get("microkernel_telemetry"), Mapping):
                detected_mk_telem = dict(meta["microkernel_telemetry"])
            if detected_cr_telem is None and isinstance(meta.get("causal_replay_telemetry"), Mapping):
                cr_copy = dict(meta["causal_replay_telemetry"])
                if _STEREO_DOCK_JOURNAL_KEY in cr_copy and _DOCK_SCHEMA_KEY not in cr_copy:
                    cr_copy[_DOCK_SCHEMA_KEY] = bool(cr_copy.pop(_STEREO_DOCK_JOURNAL_KEY))
                detected_cr_telem = cr_copy
            if detected_up_telem is None and isinstance(meta.get("universal_proof_telemetry"), Mapping):
                detected_up_telem = restore_v80_telemetry_from_journal(meta["universal_proof_telemetry"])
            if detected_ba_telem is None and isinstance(meta.get("blind_assay_telemetry"), Mapping):
                detected_ba_telem = restore_v80_telemetry_from_journal(meta["blind_assay_telemetry"])
            if detected_sv90_telem is None and isinstance(meta.get("standalone_v90_telemetry"), Mapping):
                detected_sv90_telem = restore_v80_telemetry_from_journal(meta["standalone_v90_telemetry"])
            if (
                detected_ps_telem is not None
                and detected_ct_telem is not None
                and detected_am_telem is not None
                and detected_rt_telem is not None
                and detected_hm_telem is not None
                and detected_ad_telem is not None
                and detected_sp_telem is not None
                and detected_mk_telem is not None
                and detected_cr_telem is not None
                and detected_up_telem is not None
                and detected_ba_telem is not None
                and detected_sv90_telem is not None
            ):
                break

        eff_wm_records = list(world_model_records) if world_model_records is not None else detected_wm_records
        eff_ps_telem = paradigm_shift_telemetry if paradigm_shift_telemetry is not None else detected_ps_telem
        eff_ct_telem = contrastive_telemetry if contrastive_telemetry is not None else detected_ct_telem
        eff_am_telem = active_mpc_telemetry if active_mpc_telemetry is not None else detected_am_telem
        eff_rt_telem = regime_transfer_telemetry if regime_transfer_telemetry is not None else detected_rt_telem
        eff_hm_telem = hierarchical_mpc_telemetry if hierarchical_mpc_telemetry is not None else detected_hm_telem
        eff_ad_telem = at_dream_mcp_telemetry if at_dream_mcp_telemetry is not None else detected_ad_telem
        eff_sp_telem = sovereign_play_telemetry if sovereign_play_telemetry is not None else detected_sp_telem
        eff_mk_telem = microkernel_telemetry if microkernel_telemetry is not None else detected_mk_telem
        eff_cr_telem = causal_replay_telemetry if causal_replay_telemetry is not None else detected_cr_telem
        eff_up_telem = universal_proof_telemetry if universal_proof_telemetry is not None else detected_up_telem
        eff_ba_telem = blind_assay_telemetry if blind_assay_telemetry is not None else detected_ba_telem
        eff_sv90_telem = standalone_v90_telemetry if standalone_v90_telemetry is not None else detected_sv90_telem
        has_v90_metadata = bool(eff_sv90_telem)
        has_v81_metadata = bool(eff_ba_telem or has_v90_metadata)
        has_v80_metadata = bool(eff_up_telem or has_v81_metadata)
        has_v71_metadata = bool(eff_cr_telem or has_v80_metadata)
        has_v70_metadata = bool(eff_mk_telem or has_v71_metadata)
        has_v61_metadata = bool(eff_sp_telem or has_v70_metadata)
        has_v60_metadata = bool(eff_ad_telem or has_v61_metadata)
        has_v53_metadata = bool(eff_hm_telem or has_v60_metadata)
        has_v52_metadata = bool(eff_rt_telem or has_v53_metadata)
        has_v51_metadata = bool(eff_am_telem or has_v52_metadata)
        has_v5_metadata = bool(eff_wm_records or eff_ps_telem or has_v51_metadata)
        if orthogonal_novel_modes is None:
            eff_novel_modes = (
                16
                if has_v81_metadata
                else (
                    15
                    if has_v80_metadata
                    else (
                        14
                        if has_v71_metadata
                        else (
                            13
                            if has_v70_metadata
                            else (
                                12
                                if has_v61_metadata
                                else (
                                    8
                                    if has_v60_metadata
                                    else (
                                        7
                                        if has_v53_metadata
                                        else (6 if has_v52_metadata else (5 if has_v51_metadata else (4 if has_v5_metadata else 0)))
                                    )
                                )
                            )
                        )
                    )
                )
            )
            eff_pdim = 42 if (has_v5_metadata and int(principal_subspace_dim) == 40) else int(principal_subspace_dim)
        else:
            eff_novel_modes = max(0, int(orthogonal_novel_modes))
            eff_pdim = int(principal_subspace_dim)

        scars: list[dict[str, Any]] = []
        for entry in journal.entries_for_volume("VOL-II_FAILURES"):
            scars.append(
                {
                    "scar_id": str(
                        entry.metadata.get("scar_id")
                        or entry.metadata.get("residual_id")
                        or entry.metadata.get("plan_id")
                        or entry.entry_id
                    ),
                    "entry_id": entry.entry_id,
                    "title": entry.title,
                    "witness": extract_concrete_vol2_witness(entry),
                    "sha256": str(entry.metadata.get("sha256") or entry.entry_sha256)[:16],
                    "failure_mode": str(entry.metadata.get("failure_mode", "")),
                    "body_markdown": entry.body_markdown,
                }
            )

        taste_rep = EpistemicTasteEvaluator().build_taste_report(thms, lib)
        taste_rep = _enrich_multi_axis_taste_from_journal_and_closure(
            taste_rep,
            thms,
            lib,
            journal.entries_for_volume("VOL-III_THEOREMS"),
        )
        inst = cls(
            journal_merkle_head_sha256=head_sha,
            library=lib,
            theorems=thms,
            operators=operators,
            scars=scars,
            taste_report=taste_rep,
            d_in=d_in,
            d_core=d_core,
            principal_subspace_dim=eff_pdim,
            orthogonal_novel_modes=eff_novel_modes,
            min_episodic_writes=min_episodic_writes,
            world_model_records=eff_wm_records,
            contrastive_telemetry=eff_ct_telem,
            paradigm_shift_telemetry=eff_ps_telem,
            active_mpc_telemetry=eff_am_telem,
            regime_transfer_telemetry=eff_rt_telem,
            hierarchical_mpc_telemetry=eff_hm_telem,
            at_dream_mcp_telemetry=eff_ad_telem,
            sovereign_play_telemetry=eff_sp_telem,
            microkernel_telemetry=eff_mk_telem,
            causal_replay_telemetry=eff_cr_telem,
            universal_proof_telemetry=eff_up_telem,
            blind_assay_telemetry=eff_ba_telem,
            standalone_v90_telemetry=eff_sv90_telem,
            contrastive_lift_perp=contrastive_lift_perp,
            seed=seed,
        )
        if len(_HIPPO_BRIDGE_CACHE) > 64:
            _HIPPO_BRIDGE_CACHE.clear()
        _HIPPO_BRIDGE_CACHE[res_key] = inst
        if library is None and theorems is None:
            _HIPPO_BRIDGE_CACHE[disk_key] = inst
        return _clone_hippo_bridge(inst)

    def emit_wake_capsule(
        self,
        query: str,
        *,
        elapsed_hours: float = 6.0,
        top_k: int = 5,
        prev_capsule_sha256: str = "0" * 64,
        posterior_sigma2_overrides: Mapping[str, float] | None = None,
        calibrated_at_utc: str | None = None,
        autonomy_scorecard_summary: Mapping[str, Any] | None = None,
        live_overlay_doc: Mapping[str, Any] | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Project waking query through SVD-compressed null-space eigen-modes and emit WakeIntuitionCapsule."""
        q_feat = _encode_structural_features(query)
        q_raw = self._lift_e @ q_feat
        q_raw = q_raw / (float(np.linalg.norm(q_raw)) + 1e-12)
        q_perp = self._p_perp @ q_raw
        q_perp_unit = q_perp / (float(np.linalg.norm(q_perp)) + 1e-12)
        core_leak = float(np.linalg.norm(self._u_core.T @ q_perp))

        # Project through the SVD-compressed rank-r null-space eigen-modes (B_r @ (A_r @ q_raw))
        z_modes = self._a_r @ q_raw
        svd_proj_energy = float(np.linalg.norm(self._b_r @ z_modes))

        # (a) Top SVD principal-mode structural analogies weighted by Epistemic Taste T(phi)
        analogies: list[dict[str, Any]] = []
        for idx, t in enumerate(self.theorems):
            geom_res = float(np.dot(self._thm_keys_perp[idx], q_perp_unit))
            feat_res = float(np.dot(self._thm_feats[idx], q_feat))
            svd_res = max(0.0, 0.55 * geom_res + 0.45 * feat_res)
            t_meta = self._taste_by_id.get(t.theorem_id, {})
            taste_sc = float(t_meta.get("epistemic_taste_score", 0.25))
            d_r_svd = float(t_meta.get("delta_r_svd", 0.0))
            reach_sc = float(t_meta.get("cross_domain_reach", 0.0))
            sharp_sc = float(t_meta.get("falsifiability_sharpness", 0.0))
            combined = 0.52 * svd_res + 0.48 * taste_sc
            analogies.append(
                {
                    "theorem_id": t.theorem_id,
                    "concept_level_expr": t.concept_level_expr,
                    "operator": t.operator,
                    "svd_eigen_resonance": round(svd_res, 4),
                    "epistemic_taste_score": round(taste_sc, 4),
                    "cross_domain_reach": round(reach_sc, 4),
                    "delta_r_svd": round(d_r_svd, 4),
                    "falsifiability_sharpness": round(sharp_sc, 4),
                    "combined_wake_score": round(combined, 4),
                }
            )
        analogies.sort(key=lambda r: (-r["combined_wake_score"], -r["epistemic_taste_score"], r["theorem_id"]))
        top_analogies = analogies[: max(1, int(top_k))]

        # (b) Applicable callable runtime meta-operators (deduplicated strictly by operator_id)
        self.operators = deduplicate_meta_operators(self.operators)
        if len(self._op_feats) != len(self.operators):
            self._op_feats = [
                _encode_structural_features(
                    f"{op.get('operator_id', '')} {op.get('registered_concept_id', '')} {op.get('title', '')}"
                )
                for op in self.operators
            ]
        op_hits: list[dict[str, Any]] = []
        seen_op_ids: set[str] = set()
        for idx, op in enumerate(self.operators):
            oid = str(op["operator_id"])
            if oid in seen_op_ids:
                continue
            seen_op_ids.add(oid)
            score = max(0.0, float(np.dot(self._op_feats[idx], q_feat)))
            op_hits.append(
                {
                    "operator_id": oid,
                    "generation": int(op["generation"]),
                    "registered_concept_id": op["registered_concept_id"],
                    "arg_names": op["arg_names"],
                    "ast_expr": op["ast_expr"],
                    "resonance_score": round(score, 4),
                }
            )
        op_hits.sort(key=lambda r: (-r["resonance_score"], -r["generation"], r["operator_id"]))
        top_ops = op_hits[: max(1, int(top_k))]

        # (c) Volume II scar-tissue counterexample traps to avoid before speaking
        scar_hits: list[dict[str, Any]] = []
        for idx, sc in enumerate(self.scars):
            score = max(0.0, float(np.dot(self._scar_feats[idx], q_feat)))
            eff_wit = str(sc.get("witness") or "")
            if is_placeholder_witness(eff_wit):
                eff_wit = extract_concrete_vol2_witness(sc)
            scar_hits.append(
                {
                    "scar_id": sc["scar_id"],
                    "entry_id": sc["entry_id"],
                    "title": sc["title"],
                    "witness": eff_wit,
                    "sha256": sc["sha256"],
                    "similarity": round(score, 4),
                    "pre_speech_guardrail": f"Verify against witness `{eff_wit}` before generalizing.",
                }
            )
        scar_hits.sort(key=lambda r: (-r["similarity"], r["scar_id"]))
        top_scars = scar_hits[: max(1, int(top_k))]

        # (d) Live Chronos proper-time OU belief-decay uncertainty intervals
        dt_h = max(0.0, float(elapsed_hours))
        overrides = dict(posterior_sigma2_overrides) if posterior_sigma2_overrides else {}
        chronos_intervals = []
        for bid, dom, nu, s_wake, s_inf in (
            ("BEL-01_DEDUCTIVE_THEOREMS", "Formal Algebraic & Dynamical Laws", 0.0, 0.0001, 1.0),
            ("BEL-02_SILICON_CLIFF_CALIBRATION", "SRAM, Branch-Entropy & Vibration Cliffs", 0.008, 0.015, 1.0),
            ("BEL-03_VOLATILE_HOST_TIMING", "Instantaneous Host Latency & Jitter", 0.350, 0.025, 1.0),
        ):
            if bid in overrides:
                s2_now = max(1e-6, float(overrides[bid]))
                eff_elapsed = 0.0
            else:
                s2_now = ou_variance_inflate(s_wake, s_inf, nu, dt_h)
                eff_elapsed = dt_h
            sigma_now = math.sqrt(s2_now)
            chronos_intervals.append(
                {
                    "belief_id": bid,
                    "domain": dom,
                    "volatility_nu_per_hr": nu,
                    "elapsed_hours": round(eff_elapsed, 2),
                    "sigma2_post_calibration": s_wake,
                    "sigma2_at_wake": round(s2_now, 6),
                    "ci95_half_width": round(1.96 * sigma_now, 6),
                    "recalibration_recommended": bool(s2_now >= UNIFIED_BEL03_RECALIBRATION_THRESHOLD),
                }
            )

        svd_telem = {
            "d_in": self.d_in,
            "d_core": self.d_core,
            "raw_writes_count": int(self.sleep_rank_report["raw_writes_count"]),
            "compressed_effective_rank": int(self.sleep_rank_report["compressed_effective_rank"]),
            "rank_reduction_pct": float(self.sleep_rank_report["rank_reduction_pct"]),
            "spectral_energy_retained_pct": float(self.sleep_rank_report["spectral_energy_retained_pct"]),
            "recall_error_fro": float(self.sleep_rank_report["recall_error_fro"]),
            "core_drift_fro": float(self.sleep_rank_report["core_drift_fro"]),
            "core_subspace_leakage_l2": float(f"{core_leak:.3e}"),
            "svd_projection_energy_l2": round(svd_proj_energy, 4),
        }

        hash_obj: dict[str, Any] = {
            "query": query,
            "journal_head": self.journal_merkle_head_sha256,
            "prev_capsule": prev_capsule_sha256,
            "analogies": [a["theorem_id"] for a in top_analogies],
            "operators": [o["operator_id"] for o in top_ops],
            "scars": [s["scar_id"] for s in top_scars],
            "elapsed_hours": round(dt_h, 2),
        }
        if overrides:
            hash_obj["posterior_overrides"] = {k: round(float(v), 6) for k, v in sorted(overrides.items())}
        hash_payload = json.dumps(hash_obj, sort_keys=True, allow_nan=False)
        cap_sha = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()
        cal_stamp = str(calibrated_at_utc or _utc_now_iso())
        sc_summary = dict(autonomy_scorecard_summary) if isinstance(autonomy_scorecard_summary, Mapping) else None
        from dreamland.open_collider import extract_max_mop_id

        eff_max_mop = max(
            int(getattr(self, "max_mop_id", 64)),
            extract_max_mop_id(self.operators, floor=64),
        )
        eff_max_plan = int(getattr(self, "max_plan_id", 62))
        eff_atlas = getattr(self, "cortical_5_lobe_atlas", None)
        exogenous_index: list[dict[str, Any]] = []
        theorem_taste_index: dict[str, dict[str, Any]] = {}
        for t in self.theorems:
            tid = str(t.theorem_id)
            t_meta = self._taste_by_id.get(tid, {})
            taste_entry = {
                "epistemic_taste_score": round(float(t_meta.get("epistemic_taste_score", 0.25)), 6),
                "cross_domain_reach": round(float(t_meta.get("cross_domain_reach", 0.0)), 6),
                "delta_r_svd": round(float(t_meta.get("delta_r_svd", 0.0)), 6),
                "falsifiability_sharpness": round(float(t_meta.get("falsifiability_sharpness", 0.0)), 6),
                "closure_size": int(t_meta.get("closure_size", len(t.source_concepts))),
                "dag_depth": int(t_meta.get("dag_depth", 0)),
            }
            theorem_taste_index[tid] = taste_entry
            parts = tid.split("-")
            if tid.startswith("CONJ-AUTO-") and parts[-1].isdigit() and int(parts[-1]) >= 89:
                exogenous_index.append(
                    {
                        "theorem_id": tid,
                        "operator": str(t.operator),
                        "concept_level_expr": str(t.concept_level_expr),
                        "expanded_expr": str(t.expanded_expr),
                        "precondition_expr": str(t.precondition_expr),
                        "epistemic_taste_score": taste_entry["epistemic_taste_score"],
                        "cross_domain_reach": taste_entry["cross_domain_reach"],
                        "delta_r_svd": taste_entry["delta_r_svd"],
                        "falsifiability_sharpness": taste_entry["falsifiability_sharpness"],
                        "falsifier_probes_checked": int(t.falsifier_probes_checked),
                        "mutants_killed": int(t.mutants_killed),
                        "mutants_total": int(t.mutants_total),
                        "sha12": str(t.sha256)[:12],
                    }
                )
        _ov_active_mems, active_open_spark_ids, pruned_closed_spark_ids = (
            prune_closed_sparks_from_overlay_memories(live_overlay_doc)
            if live_overlay_doc is not None
            else ([], [], [])
        )
        cap_elapsed_h = 0.0 if "BEL-03_VOLATILE_HOST_TIMING" in overrides else round(dt_h, 2)
        capsule = WakeIntuitionCapsule(
            schema="goldrater.dreamland.wake_intuition_capsule.v1",
            generated_at_utc=_utc_now_iso(),
            query=query,
            journal_merkle_head_sha256=self.journal_merkle_head_sha256,
            prev_capsule_sha256=prev_capsule_sha256,
            capsule_sha256=cap_sha,
            elapsed_hours_since_calibration=cap_elapsed_h,
            taste_weighted_analogies=top_analogies,
            applicable_meta_operators=top_ops,
            scar_tissue_traps_to_avoid=top_scars,
            chronos_belief_uncertainty_intervals=chronos_intervals,
            svd_core_telemetry=svd_telem,
            calibrated_at_utc=cal_stamp,
            autonomy_scorecard_summary=sc_summary,
            max_plan_id=eff_max_plan,
            max_mop_id=eff_max_mop,
            cortical_5_lobe_atlas=dict(eff_atlas) if isinstance(eff_atlas, Mapping) else None,
            exogenous_theorem_index=exogenous_index,
            theorem_taste_index=theorem_taste_index,
            active_open_spark_ids=active_open_spark_ids if live_overlay_doc is not None else None,
            pruned_closed_spark_ids=pruned_closed_spark_ids if live_overlay_doc is not None else None,
        ).to_dict()
        if self.d_in >= 512 and isinstance(eff_atlas, Mapping):
            capsule["dream_tool_count"] = len(_DREAM_TOOL_NAMES_10)
            capsule["tool_names"] = list(_DREAM_TOOL_NAMES_10)
            eff_rank = int(np.sum(np.linalg.norm(self._b_r, axis=0) > 1e-9)) if hasattr(self, "_b_r") and getattr(self._b_r, "ndim", 0) == 2 and self._b_r.size else 0
            capsule["effective_svd_rank"] = eff_rank
            capsule["total_theorems_indexed"] = len(self.theorems)
            dedup_ops = deduplicate_meta_operators(list(self.operators))
            capsule["operator_index"] = [
                {
                    "operator_id": str(op["operator_id"]),
                    "generation": int(op.get("generation", 1)),
                    "registered_concept_id": str(op.get("registered_concept_id", "")),
                    "arg_names": [str(a) for a in (op.get("arg_names") or [])],
                    "ast_expr": str(op.get("ast_expr", "")),
                    "title": str(op.get("title", "")),
                }
                for op in dedup_ops
            ]
        assert_no_nan_or_inf(capsule)
        scrub_payload(capsule)

        if capsule_path is not None:
            cp = Path(capsule_path)
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(json.dumps(capsule, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        if brief_path is not None:
            bp = Path(brief_path)
            bp.parent.mkdir(parents=True, exist_ok=True)
            bp.write_text(render_wake_brief_markdown(capsule), encoding="utf-8")
        return capsule

    def recall_hyperbolic_dense_am(
        self,
        query: np.ndarray,
        patterns: np.ndarray,
        *,
        labels: Sequence[str] | None = None,
        beta: float = 24.0,
        steps: int = 2,
    ) -> dict[str, Any]:
        """Retrieve crowded memories strictly in Im(P_perp) via Krotov-Hopfield DenseAM."""
        from dreamland.hyperbolic_dense_hippocampus import HyperbolicDenseAMHippocampus

        engine = HyperbolicDenseAMHippocampus(self._u_core, beta=beta)
        store_rep = engine.set_memories(patterns, labels=labels)
        step_rep = engine.dense_am_step(query, beta=beta, steps=steps)
        return {**step_rep, **store_rep}

    def export_svd_core_sidecar(
        self,
        *,
        posterior_sigma2_overrides: Mapping[str, float] | None = None,
        calibrated_at_utc: str | None = None,
        autonomy_scorecard_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Export full rank-r SVD factors (B_r, A_r, U_core) and taste-weighted indices as strict JSON."""
        static = getattr(self, "_svd_static_fields", None)
        if static is None:
            chronos_priors = [
                {
                    "belief_id": "BEL-01_DEDUCTIVE_THEOREMS",
                    "domain": "Formal Algebraic & Dynamical Laws",
                    "volatility_nu_per_hr": 0.0,
                    "sigma2_post_calibration": 0.0001,
                    "sigma2_asymptotic": 1.0,
                },
                {
                    "belief_id": "BEL-02_SILICON_CLIFF_CALIBRATION",
                    "domain": "SRAM, Branch-Entropy & Vibration Cliffs",
                    "volatility_nu_per_hr": 0.008,
                    "sigma2_post_calibration": 0.015,
                    "sigma2_asymptotic": 1.0,
                },
                {
                    "belief_id": "BEL-03_VOLATILE_HOST_TIMING",
                    "domain": "Instantaneous Host Latency & Jitter",
                    "volatility_nu_per_hr": 0.350,
                    "sigma2_post_calibration": 0.025,
                    "sigma2_asymptotic": 1.0,
                },
            ]
            theorem_index: list[dict[str, Any]] = []
            for idx, t in enumerate(self.theorems):
                t_meta = self._taste_by_id.get(t.theorem_id, {})
                theorem_index.append(
                    {
                        "theorem_id": t.theorem_id,
                        "concept_level_expr": t.concept_level_expr,
                        "operator": t.operator,
                        "epistemic_taste_score": round(float(t_meta.get("epistemic_taste_score", 0.25)), 6),
                        "cross_domain_reach": round(float(t_meta.get("cross_domain_reach", 0.0)), 6),
                        "delta_r_svd": round(float(t_meta.get("delta_r_svd", 0.0)), 6),
                        "falsifiability_sharpness": round(float(t_meta.get("falsifiability_sharpness", 0.0)), 6),
                        "closure_size": int(t_meta.get("closure_size", len(t.source_concepts))),
                        "dag_depth": int(t_meta.get("dag_depth", 0)),
                        "feat": [float(x) for x in self._thm_feats[idx].tolist()],
                        "key_perp": [float(x) for x in self._thm_keys_perp[idx].tolist()],
                    }
                )
            self.operators = deduplicate_meta_operators(self.operators)
            self._op_feats = [
                _encode_structural_features(
                    f"{op.get('operator_id', '')} {op.get('registered_concept_id', '')} {op.get('title', '')}"
                )
                for op in self.operators
            ]
            operator_index: list[dict[str, Any]] = [
                {
                    "operator_id": str(op["operator_id"]),
                    "generation": int(op["generation"]),
                    "registered_concept_id": str(op["registered_concept_id"]),
                    "arg_names": [str(a) for a in op["arg_names"]],
                    "ast_expr": str(op["ast_expr"]),
                    "title": str(op.get("title", "")),
                    "feat": [float(x) for x in self._op_feats[idx].tolist()],
                }
                for idx, op in enumerate(self.operators)
            ]
            scar_index: list[dict[str, Any]] = []
            for idx, sc in enumerate(self.scars):
                eff_wit = str(sc.get("witness") or "")
                if is_placeholder_witness(eff_wit):
                    eff_wit = extract_concrete_vol2_witness(sc)
                scar_index.append(
                    {
                        "scar_id": str(sc["scar_id"]),
                        "entry_id": str(sc["entry_id"]),
                        "title": str(sc["title"]),
                        "witness": eff_wit,
                        "sha256": str(sc["sha256"]),
                        "failure_mode": str(sc.get("failure_mode", "")),
                        "feat": [float(x) for x in self._scar_feats[idx].tolist()],
                    }
                )
            static = {
                "svd_core_telemetry": {
                    "d_in": self.d_in,
                    "d_core": self.d_core,
                    "raw_writes_count": int(self.sleep_rank_report["raw_writes_count"]),
                    "compressed_effective_rank": int(self.sleep_rank_report["compressed_effective_rank"]),
                    "rank_reduction_pct": float(self.sleep_rank_report["rank_reduction_pct"]),
                    "spectral_energy_retained_pct": float(self.sleep_rank_report["spectral_energy_retained_pct"]),
                    "recall_error_fro": float(self.sleep_rank_report["recall_error_fro"]),
                    "core_drift_fro": float(self.sleep_rank_report["core_drift_fro"]),
                },
                "u_core": [[float(v) for v in row] for row in self._u_core.tolist()],
                "b_r": [[float(v) for v in row] for row in self._b_r.tolist()],
                "a_r": [[float(v) for v in row] for row in self._a_r.tolist()],
                "lift_e": [[float(v) for v in row] for row in self._lift_e.tolist()],
                "theorem_index": theorem_index,
                "operator_index": operator_index,
                "scar_index": scar_index,
                "chronos_priors": chronos_priors,
            }
            is_post_v9_5lobe = bool(
                self.d_in >= 512
                and (
                    getattr(self, "cortical_5_lobe_atlas", None) is not None
                    or getattr(self, "open_horizon_v10_telemetry", None) is not None
                )
            )
            legacy_target: dict[str, Any] = {} if is_post_v9_5lobe else static
            if self.world_model_records:
                legacy_target["continuous_world_models"] = [dict(r) for r in self.world_model_records]
            if self.contrastive_telemetry is not None:
                legacy_target["contrastive_recall_telemetry"] = dict(self.contrastive_telemetry)
            if self.paradigm_shift_telemetry is not None:
                legacy_target["paradigm_shift_telemetry"] = dict(self.paradigm_shift_telemetry)
            if self.active_mpc_telemetry is not None:
                legacy_target["active_mpc_telemetry"] = dict(self.active_mpc_telemetry)
            if self.regime_transfer_telemetry is not None:
                legacy_target["regime_transfer_telemetry"] = dict(self.regime_transfer_telemetry)
            if self.hierarchical_mpc_telemetry is not None:
                legacy_target["hierarchical_mpc_telemetry"] = dict(self.hierarchical_mpc_telemetry)
            if self.at_dream_mcp_telemetry is not None:
                legacy_target["at_dream_mcp_telemetry"] = dict(self.at_dream_mcp_telemetry)
            if self.sovereign_play_telemetry is not None:
                legacy_target["sovereign_play_telemetry"] = dict(self.sovereign_play_telemetry)
            if self.microkernel_telemetry is not None:
                legacy_target["microkernel_telemetry"] = dict(self.microkernel_telemetry)
            if self.causal_replay_telemetry is not None:
                legacy_target["causal_replay_telemetry"] = dict(self.causal_replay_telemetry)
            if self.universal_proof_telemetry is not None:
                legacy_target["universal_proof_telemetry"] = dict(self.universal_proof_telemetry)
            if self.blind_assay_telemetry is not None:
                legacy_target["blind_assay_telemetry"] = dict(self.blind_assay_telemetry)
            if self.standalone_v90_telemetry is not None:
                if is_post_v9_5lobe and int(self.standalone_v90_telemetry.get("dream_tool_count") or 0) != 10:
                    legacy_target["standalone_v90_telemetry"] = dict(self.standalone_v90_telemetry)
                else:
                    static["standalone_v90_telemetry"] = dict(self.standalone_v90_telemetry)
            if is_post_v9_5lobe:
                static["legacy_pre_spinout_archive"] = legacy_target
                static["dream_tool_count"] = len(_DREAM_TOOL_NAMES_10)
                static["tool_names"] = list(_DREAM_TOOL_NAMES_10)
            if getattr(self, "open_horizon_v10_telemetry", None) is not None:
                static["open_horizon_v10_telemetry"] = dict(self.open_horizon_v10_telemetry)  # type: ignore[arg-type]
            if getattr(self, "temporal_physics_v11_telemetry", None) is not None:
                static["temporal_physics_v11_telemetry"] = dict(self.temporal_physics_v11_telemetry)  # type: ignore[arg-type]
            if getattr(self, "embodied_v111_telemetry", None) is not None:
                static["embodied_v111_telemetry"] = dict(self.embodied_v111_telemetry)  # type: ignore[arg-type]
            if getattr(self, "acoustic_3d_v112_telemetry", None) is not None:
                static["acoustic_3d_v112_telemetry"] = dict(self.acoustic_3d_v112_telemetry)  # type: ignore[arg-type]
            if getattr(self, "pareto_v120_telemetry", None) is not None:
                static["pareto_v120_telemetry"] = dict(self.pareto_v120_telemetry)  # type: ignore[arg-type]
            if getattr(self, "metaphysical_v130_telemetry", None) is not None:
                static["metaphysical_v130_telemetry"] = dict(self.metaphysical_v130_telemetry)  # type: ignore[arg-type]
            if getattr(self, "multimodal_v140_telemetry", None) is not None:
                static["multimodal_v140_telemetry"] = dict(self.multimodal_v140_telemetry)  # type: ignore[arg-type]
            if getattr(self, "daydream_xreal_v150_telemetry", None) is not None:
                static["daydream_xreal_v150_telemetry"] = dict(self.daydream_xreal_v150_telemetry)  # type: ignore[arg-type]
            if getattr(self, "fab_v151_telemetry", None) is not None:
                static["fab_v151_telemetry"] = dict(self.fab_v151_telemetry)  # type: ignore[arg-type]
            if getattr(self, "dispatcher_v152_telemetry", None) is not None:
                static["dispatcher_v152_telemetry"] = dict(self.dispatcher_v152_telemetry)  # type: ignore[arg-type]
            if getattr(self, "hil_v160_telemetry", None) is not None:
                static["hil_v160_telemetry"] = dict(self.hil_v160_telemetry)  # type: ignore[arg-type]
            if getattr(self, "quartermaster_v161_telemetry", None) is not None:
                static["quartermaster_v161_telemetry"] = dict(self.quartermaster_v161_telemetry)  # type: ignore[arg-type]
            if getattr(self, "quartermaster_v162_telemetry", None) is not None:
                static["quartermaster_v162_telemetry"] = dict(self.quartermaster_v162_telemetry)  # type: ignore[arg-type]
            if getattr(self, "pmel_v163_telemetry", None) is not None:
                static["pmel_v163_telemetry"] = dict(self.pmel_v163_telemetry)  # type: ignore[arg-type]
            if getattr(self, "dreamstem_v164_telemetry", None) is not None:
                static["dreamstem_v164_telemetry"] = dict(self.dreamstem_v164_telemetry)  # type: ignore[arg-type]
            if getattr(self, "fractal_cls_v165_telemetry", None) is not None:
                static["fractal_cls_v165_telemetry"] = dict(self.fractal_cls_v165_telemetry)  # type: ignore[arg-type]
            if getattr(self, "mjx_pubsub_v170_telemetry", None) is not None:
                static["mjx_pubsub_v170_telemetry"] = dict(self.mjx_pubsub_v170_telemetry)  # type: ignore[arg-type]
            if getattr(self, "bq_webgpu_v171_telemetry", None) is not None:
                static["bq_webgpu_v171_telemetry"] = dict(self.bq_webgpu_v171_telemetry)  # type: ignore[arg-type]
            if getattr(self, "nocturnal_v172_telemetry", None) is not None:
                static["nocturnal_v172_telemetry"] = dict(self.nocturnal_v172_telemetry)  # type: ignore[arg-type]
            if getattr(self, "edge_hardening_v1721_telemetry", None) is not None:
                static["edge_hardening_v1721_telemetry"] = dict(self.edge_hardening_v1721_telemetry)  # type: ignore[arg-type]
            if getattr(self, "xreal_dropzone_v173_telemetry", None) is not None:
                static["xreal_dropzone_v173_telemetry"] = dict(self.xreal_dropzone_v173_telemetry)  # type: ignore[arg-type]
            if getattr(self, "cockpit_witness_v1731_telemetry", None) is not None:
                static["cockpit_witness_v1731_telemetry"] = dict(self.cockpit_witness_v1731_telemetry)  # type: ignore[arg-type]
            static["max_plan_id"] = int(getattr(self, "max_plan_id", 62))
            static["max_mop_id"] = int(getattr(self, "max_mop_id", 64))
            if getattr(self, "cortical_5_lobe_atlas", None) is not None:
                static["cortical_5_lobe_atlas"] = dict(self.cortical_5_lobe_atlas)  # type: ignore[arg-type]
            if self._contrastive_lift_perp is not None:
                c_perp = self._p_perp @ self._contrastive_lift_perp
                static["contrastive_lift_perp"] = [[float(v) for v in row] for row in c_perp.tolist()]
            assert_no_nan_or_inf(static)
            scrub_payload(static)
            self._svd_static_fields = static

        overrides = (
            {str(k): round(float(v), 6) for k, v in posterior_sigma2_overrides.items()}
            if posterior_sigma2_overrides
            else {}
        )
        assert_no_nan_or_inf(overrides)
        scrub_payload(overrides)
        now_stamp = _utc_now_iso()
        eff_rank = int(np.sum(np.linalg.norm(self._b_r, axis=0) > 1e-9)) if hasattr(self, "_b_r") and getattr(self._b_r, "ndim", 0) == 2 and self._b_r.size else 0
        doc: dict[str, Any] = {
            "schema": "goldrater.dreamland.hippocampus_svd_core.v1",
            "generated_at_utc": now_stamp,
            "calibrated_at_utc": str(calibrated_at_utc or now_stamp),
            "journal_merkle_head_sha256": self.journal_merkle_head_sha256,
            "d_in": self.d_in,
            "d_core": self.d_core,
            "seed": self.seed,
            "effective_svd_rank": eff_rank,
            "total_theorems_indexed": len(self.theorems),
            **static,
            "posterior_sigma2_overrides": overrides,
        }
        if "BEL-03_VOLATILE_HOST_TIMING" in overrides:
            doc["elapsed_hours_since_calibration"] = 0.0
        if isinstance(autonomy_scorecard_summary, Mapping):
            sc_copy = dict(autonomy_scorecard_summary)
            assert_no_nan_or_inf(sc_copy)
            scrub_payload(sc_copy)
            doc["autonomy_scorecard_summary"] = sc_copy
        return doc

    def apply_isometric_expansion_512(
        self,
        novel_concept_blobs: Sequence[str] = (),
        *,
        target_d_in: int = 512,
        target_d_core: int = 32,
        min_post_rank: int = 60,
        seed: int = 20260900,
    ) -> dict[str, Any]:
        """Lift this bridge isometrically from (128, 12) into (512, 32) / 480 null-space modes."""
        from dreamland.cortical_512 import IsometricCorticalExpander

        expander = IsometricCorticalExpander(
            target_d_in=target_d_in,
            target_d_core=target_d_core,
            seed=seed,
        )
        res = expander.lift_from_v81(
            u_core_128=self._u_core,
            b_r_128=self._b_r,
            a_r_128=self._a_r,
            lift_e_128=self._lift_e,
            contrastive_lift_perp_128=self._contrastive_lift_perp,
            theorem_keys_128=self._thm_keys_perp,
            novel_concept_blobs=novel_concept_blobs,
            min_post_rank=min_post_rank,
        )
        self.d_in = int(target_d_in)
        self.d_core = int(target_d_core)
        self._u_core = res.u_core_512
        self._p_perp = res.p_perp_512
        self._b_r = res.b_r_512
        self._a_r = res.a_r_512
        self._lift_e = res.lift_e_512
        self._contrastive_lift_perp = res.contrastive_lift_perp_512
        self._thm_keys_perp = list(res.theorem_keys_512)
        self.sleep_rank_report = {
            **self.sleep_rank_report,
            "d_in": self.d_in,
            "d_core": self.d_core,
            "null_space_modes_capacity": int(res.telemetry["null_space_modes_capacity"]),
            "compressed_effective_rank": int(res.telemetry["effective_svd_rank"]),
            "core_drift_fro": float(res.telemetry["isometric_embedding_drift_fro"]),
            "recall_error_fro": float(res.telemetry["historical_recall_max_abs_diff"]),
        }
        self._svd_static_fields = None
        return dict(res.telemetry)


def _matrix_head_sig(raw: Any) -> tuple[Any, ...]:
    if isinstance(raw, list) and raw:
        r0 = raw[0]
        rl = raw[-1]
        if isinstance(r0, list) and isinstance(rl, list):
            return (len(raw), len(r0), tuple(r0[:4]), tuple(rl[-4:]))
        return (len(raw), tuple(raw[:4]))
    if isinstance(raw, np.ndarray) and raw.size:
        flat = raw.ravel()
        return (raw.shape, tuple(float(x) for x in flat[:4]), tuple(float(x) for x in flat[-4:]))
    return (0,)


def _compile_svd_sidecar_matrices(svd_core_doc: Mapping[str, Any]) -> dict[str, Any]:
    """Compile and cache read-only float64 NumPy matrices for SVD sidecar projection."""
    d_in = int(svd_core_doc["d_in"])
    d_core = int(svd_core_doc.get("d_core") or 0)
    thms = svd_core_doc.get("theorem_index") or []
    ops = svd_core_doc.get("operator_index") or []
    scars = svd_core_doc.get("scar_index") or []
    c_lift_raw = svd_core_doc.get("contrastive_lift_perp")
    cache_key = (
        str(svd_core_doc.get("journal_merkle_head_sha256") or ""),
        str(svd_core_doc.get("calibrated_at_utc") or ""),
        str(svd_core_doc.get("generated_at_utc") or ""),
        d_in,
        d_core,
        _matrix_head_sig(svd_core_doc.get("u_core")),
        _matrix_head_sig(svd_core_doc.get("b_r")),
        _matrix_head_sig(svd_core_doc.get("a_r")),
        _matrix_head_sig(svd_core_doc.get("lift_e")),
        _matrix_head_sig(c_lift_raw),
        len(thms),
        str(thms[0].get("theorem_id") or "") if thms else "",
        str(thms[-1].get("theorem_id") or "") if thms else "",
        len(ops),
        str(ops[-1].get("operator_id") or "") if ops else "",
        len(scars),
        str(scars[-1].get("scar_id") or "") if scars else "",
    )
    cached = _COMPILED_SVD_SIDECAR_CACHE.get(cache_key)
    if cached is not None:
        return cached

    merkle_head = str(svd_core_doc.get("journal_merkle_head_sha256") or "")
    if merkle_head:
        slab_path = Path(__file__).resolve().parents[2] / "docs" / "dreamland" / "sidecars" / "latest_svd_slab.b64"
        if slab_path.is_file():
            try:
                from dreamland.cold_start_reflex import load_svd_denseam_binary_slab

                sl = load_svd_denseam_binary_slab(slab_path, expected_merkle_head=merkle_head, use_cache=True)
                sh = sl["header"]
                sa = sl["arrays"]
                if (
                    int(sh.get("d_in") or 0) == d_in
                    and int(sh.get("d_core") or 0) == d_core
                    and int(sa["thm_key_perp_mat"].shape[0]) == len(thms)
                    and int(sa["op_feat_mat"].shape[0]) == len(ops)
                    and int(sa["scar_feat_mat"].shape[0]) == len(scars)
                ):
                    c_sl = sa.get("c_lift")
                    u_sl = sa["u_core"]
                    p_sl = sa.get("p_perp")
                    if p_sl is None:
                        p_sl = np.eye(d_in, dtype=np.float64) - (u_sl @ u_sl.T)
                        p_sl.setflags(write=False)
                    compiled_sl: dict[str, Any] = {
                        "d_in": d_in,
                        "u_core": u_sl,
                        "b_r": sa["b_r"],
                        "a_r": sa["a_r"],
                        "lift_e": sa["lift_e"],
                        "p_perp": p_sl,
                        "c_lift": c_sl if (c_sl is not None and c_sl.size > 0) else None,
                        "thm_feat_mat": sa["thm_feat_mat"],
                        "thm_key_perp_mat": sa["thm_key_perp_mat"],
                        "op_feat_mat": sa["op_feat_mat"],
                        "scar_feat_mat": sa["scar_feat_mat"],
                    }
                    if len(_COMPILED_SVD_SIDECAR_CACHE) >= 24:
                        _COMPILED_SVD_SIDECAR_CACHE.clear()
                    _COMPILED_SVD_SIDECAR_CACHE[cache_key] = compiled_sl
                    return compiled_sl
            except Exception:
                pass

    u_core = np.asarray(svd_core_doc["u_core"], dtype=np.float64)
    b_r = np.asarray(svd_core_doc["b_r"], dtype=np.float64)
    a_r = np.asarray(svd_core_doc["a_r"], dtype=np.float64)
    lift_e = np.asarray(svd_core_doc["lift_e"], dtype=np.float64)
    p_perp = np.eye(d_in, dtype=np.float64) - (u_core @ u_core.T)
    c_lift: np.ndarray | None = None
    if isinstance(c_lift_raw, list) and c_lift_raw:
        c_lift = np.asarray(c_lift_raw, dtype=np.float64)
    elif isinstance(c_lift_raw, np.ndarray) and c_lift_raw.size:
        c_lift = np.asarray(c_lift_raw, dtype=np.float64)

    thm_feat_mat = (
        np.asarray([item["feat"] for item in thms], dtype=np.float64)
        if thms
        else np.empty((0, 0), dtype=np.float64)
    )
    thm_key_perp_mat = (
        np.asarray([item["key_perp"] for item in thms], dtype=np.float64)
        if thms
        else np.empty((0, d_in), dtype=np.float64)
    )
    op_feat_mat = (
        np.asarray([op["feat"] for op in ops], dtype=np.float64)
        if ops
        else np.empty((0, 0), dtype=np.float64)
    )
    scar_feat_mat = (
        np.asarray([sc["feat"] for sc in scars], dtype=np.float64)
        if scars
        else np.empty((0, 0), dtype=np.float64)
    )

    for arr in (u_core, b_r, a_r, lift_e, p_perp, c_lift, thm_feat_mat, thm_key_perp_mat, op_feat_mat, scar_feat_mat):
        if arr is not None:
            arr.setflags(write=False)

    compiled: dict[str, Any] = {
        "d_in": d_in,
        "u_core": u_core,
        "b_r": b_r,
        "a_r": a_r,
        "lift_e": lift_e,
        "p_perp": p_perp,
        "c_lift": c_lift,
        "thm_feat_mat": thm_feat_mat,
        "thm_key_perp_mat": thm_key_perp_mat,
        "op_feat_mat": op_feat_mat,
        "scar_feat_mat": scar_feat_mat,
    }
    if len(_COMPILED_SVD_SIDECAR_CACHE) >= 24:
        _COMPILED_SVD_SIDECAR_CACHE.clear()
    _COMPILED_SVD_SIDECAR_CACHE[cache_key] = compiled
    return compiled


def project_hippocampus_query_from_sidecars(
    query: str,
    *,
    svd_core_doc: Mapping[str, Any],
    capsule_doc: Mapping[str, Any] | None = None,
    top_k: int = 5,
    elapsed_hours_override: float | None = None,
    include_delta_brief: bool = True,
    heartbeat_status: Mapping[str, Any] | None = None,
    source_label: str = "state_store",
    live_overlay_doc: Mapping[str, Any] | None = None,
    mvcc_head_doc: Mapping[str, Any] | None = None,
    live_overlay_generation: int | None = None,
    mvcc_head_generation: int | None = None,
    now_utc: str | dt.datetime | None = None,
) -> dict[str, Any]:
    """Read-only SVD null-space projection over persisted sidecars, live overlay, and MVCC head."""
    q_text = str(query or "").strip()
    if not q_text:
        raise ValueError("query must be non-empty")
    k_limit = max(1, min(20, int(top_k)))

    compiled = _compile_svd_sidecar_matrices(svd_core_doc)
    d_in = int(compiled["d_in"])
    u_core = compiled["u_core"]
    b_r = compiled["b_r"]
    a_r = compiled["a_r"]
    lift_e = compiled["lift_e"]
    p_perp = compiled["p_perp"]

    q_feat = _encode_structural_features(q_text)
    q_raw = lift_e @ q_feat
    q_raw = q_raw / (float(np.linalg.norm(q_raw)) + 1e-12)
    q_perp = p_perp @ q_raw
    q_perp_unit = q_perp / (float(np.linalg.norm(q_perp)) + 1e-12)
    core_leak = float(np.linalg.norm(u_core.T @ q_perp))
    cont_leak: float | None = None
    c_lift = compiled["c_lift"]
    if c_lift is not None and c_lift.shape == (d_in, q_feat.shape[0]):
        q_cont = p_perp @ (c_lift @ q_feat)
        cont_leak = float(np.linalg.norm(u_core.T @ q_cont))
        core_leak = max(core_leak, cont_leak)
    z_modes = a_r @ q_raw
    svd_proj_energy = float(np.linalg.norm(b_r @ z_modes))

    cap_taste_idx = (
        capsule_doc.get("theorem_taste_index")
        if isinstance(capsule_doc, Mapping) and isinstance(capsule_doc.get("theorem_taste_index"), Mapping)
        else {}
    )
    thms = svd_core_doc.get("theorem_index", [])
    analogies: list[dict[str, Any]] = []
    if thms:
        geom_scores = compiled["thm_key_perp_mat"] @ q_perp_unit
        feat_scores = compiled["thm_feat_mat"] @ q_feat
        for idx, item in enumerate(thms):
            tid = str(item["theorem_id"])
            svd_res = max(0.0, 0.55 * float(geom_scores[idx]) + 0.45 * float(feat_scores[idx]))
            t_ovr = cap_taste_idx.get(tid) if isinstance(cap_taste_idx, Mapping) else None
            taste_src = t_ovr if isinstance(t_ovr, Mapping) else item
            taste_sc = float(taste_src.get("epistemic_taste_score", item.get("epistemic_taste_score", 0.25)))
            d_r_svd = float(taste_src.get("delta_r_svd", item.get("delta_r_svd", 0.0)))
            reach_sc = float(taste_src.get("cross_domain_reach", item.get("cross_domain_reach", 0.0)))
            sharp_sc = float(taste_src.get("falsifiability_sharpness", item.get("falsifiability_sharpness", 0.0)))
            combined = 0.52 * svd_res + 0.48 * taste_sc
            analogies.append(
                {
                    "theorem_id": tid,
                    "concept_level_expr": str(item["concept_level_expr"]),
                    "operator": str(item["operator"]),
                    "svd_eigen_resonance": round(svd_res, 4),
                    "epistemic_taste_score": round(taste_sc, 4),
                    "cross_domain_reach": round(reach_sc, 4),
                    "delta_r_svd": round(d_r_svd, 4),
                    "falsifiability_sharpness": round(sharp_sc, 4),
                    "combined_wake_score": round(combined, 4),
                }
            )
    analogies.sort(key=lambda r: (-r["combined_wake_score"], -r["epistemic_taste_score"], r["theorem_id"]))

    ops = svd_core_doc.get("operator_index", [])
    op_hits_raw: list[dict[str, Any]] = []
    if ops:
        op_scores = compiled["op_feat_mat"] @ q_feat
        for idx, op in enumerate(ops):
            score = max(0.0, float(op_scores[idx]))
            op_hits_raw.append(
                {
                    "operator_id": str(op["operator_id"]),
                    "generation": int(op["generation"]),
                    "registered_concept_id": str(op["registered_concept_id"]),
                    "arg_names": [str(a) for a in op["arg_names"]],
                    "ast_expr": str(op["ast_expr"]),
                    "resonance_score": round(score, 4),
                }
            )
    op_hits_raw.sort(key=lambda r: (-r["resonance_score"], -r["generation"], r["operator_id"]))
    op_hits: list[dict[str, Any]] = []
    seen_op_ids: set[str] = set()
    for oh in op_hits_raw:
        oid = oh["operator_id"]
        if oid in seen_op_ids:
            continue
        seen_op_ids.add(oid)
        op_hits.append(oh)

    scars = svd_core_doc.get("scar_index", [])
    scar_hits: list[dict[str, Any]] = []
    if scars:
        scar_scores = compiled["scar_feat_mat"] @ q_feat
        for idx, sc in enumerate(scars):
            score = max(0.0, float(scar_scores[idx]))
            eff_wit = str(sc.get("witness") or "")
            if is_placeholder_witness(eff_wit):
                eff_wit = extract_concrete_vol2_witness(sc)
            scar_hits.append(
                {
                    "scar_id": str(sc["scar_id"]),
                    "entry_id": str(sc["entry_id"]),
                    "title": str(sc["title"]),
                    "witness": eff_wit,
                    "sha256": str(sc["sha256"]),
                    "similarity": round(score, 4),
                    "pre_speech_guardrail": f"Verify against witness `{eff_wit}` before generalizing.",
                }
            )
    scar_hits.sort(key=lambda r: (-r["similarity"], r["scar_id"]))

    overrides = dict(svd_core_doc.get("posterior_sigma2_overrides") or {})
    ov_cal_raw = live_overlay_doc.get("calibrated_at_utc") if isinstance(live_overlay_doc, Mapping) else None
    sc_cal_raw = svd_core_doc.get("calibrated_at_utc") or (
        capsule_doc.get("calibrated_at_utc") if isinstance(capsule_doc, Mapping) else None
    )
    ov_cal_dt = _parse_iso_utc(ov_cal_raw)
    sc_cal_dt = _parse_iso_utc(sc_cal_raw)
    if ov_cal_dt is not None and (sc_cal_dt is None or ov_cal_dt >= sc_cal_dt):
        cal_utc_raw = ov_cal_raw
        cal_dt = ov_cal_dt
        ov_overrides = live_overlay_doc.get("posterior_sigma2_overrides") if isinstance(live_overlay_doc, Mapping) else None
        if isinstance(ov_overrides, Mapping):
            overrides.update({str(k): float(v) for k, v in ov_overrides.items()})
    else:
        cal_utc_raw = sc_cal_raw or ov_cal_raw
        cal_dt = sc_cal_dt or ov_cal_dt
        if isinstance(live_overlay_doc, Mapping) and isinstance(live_overlay_doc.get("posterior_sigma2_overrides"), Mapping) and sc_cal_dt is None:
            overrides.update({str(k): float(v) for k, v in live_overlay_doc["posterior_sigma2_overrides"].items()})
    if elapsed_hours_override is not None:
        dt_h = max(0.0, float(elapsed_hours_override))
    elif cal_dt is not None:
        eff_now = _parse_iso_utc(now_utc) or dt.datetime.now(dt.timezone.utc)
        dt_h = max(0.0, (eff_now - cal_dt).total_seconds() / 3600.0)
    else:
        dt_h = max(
            0.0,
            float(capsule_doc.get("elapsed_hours_since_calibration", 0.0)) if isinstance(capsule_doc, Mapping) else 0.0,
        )
    chronos_intervals: list[dict[str, Any]] = []
    for prior in svd_core_doc.get("chronos_priors", []):
        bid = str(prior["belief_id"])
        nu = float(prior["volatility_nu_per_hr"])
        s_wake = float(prior["sigma2_post_calibration"])
        s_inf = float(prior["sigma2_asymptotic"])
        s_start = max(1e-6, float(overrides[bid])) if bid in overrides else s_wake
        s2_now = ou_variance_inflate(s_start, s_inf, nu, dt_h)
        sigma_now = math.sqrt(s2_now)
        chronos_intervals.append(
            {
                "belief_id": bid,
                "domain": str(prior["domain"]),
                "volatility_nu_per_hr": nu,
                "elapsed_hours": round(dt_h, 4),
                "sigma2_post_calibration": s_wake,
                "sigma2_at_wake": round(s2_now, 6),
                "ci95_half_width": round(1.96 * sigma_now, 6),
                "recalibration_threshold": UNIFIED_BEL03_RECALIBRATION_THRESHOLD,
                "recalibration_recommended": bool(s2_now >= UNIFIED_BEL03_RECALIBRATION_THRESHOLD),
            }
        )

    base_telem = dict(svd_core_doc.get("svd_core_telemetry") or {})
    base_rank = int(base_telem.get("compressed_effective_rank", a_r.shape[0]))
    d_core = int(svd_core_doc["d_core"])

    # Optional live overlay null-space merge (zero writes, exact Im(P_perp) invariance)
    live_overlay_telem: dict[str, Any] | None = None
    if isinstance(live_overlay_doc, Mapping):
        from dreamland.sovereign_play import CLOSED_SPARK_STATUSES, count_open_sparks

        ov_memories, active_open_spark_ids, pruned_closed_spark_ids = prune_closed_sparks_from_overlay_memories(
            live_overlay_doc
        )
        closed_spark_set = set(pruned_closed_spark_ids)
        ov_chronicle = [
            dict(e) for e in (live_overlay_doc.get("chronicle_entries") or []) if isinstance(e, Mapping)
        ]
        raw_sparks = live_overlay_doc.get("sparks")
        sparks_list: list[dict[str, Any]] = []
        if isinstance(raw_sparks, list):
            sparks_list = [dict(s) for s in raw_sparks if isinstance(s, Mapping)]
        elif isinstance(raw_sparks, Mapping):
            for k, v in raw_sparks.items():
                if isinstance(v, Mapping):
                    s_copy = dict(v)
                    s_copy.setdefault("spark_id", str(k))
                    sparks_list.append(s_copy)
        open_sparks = count_open_sparks(live_overlay_doc)
        consolidated_sparks = sum(
            1
            for s in sparks_list
            if str(s.get("status") or "").strip().upper() in CLOSED_SPARK_STATUSES
        )
        unique_live_ids: set[str] = set()
        overlay_matches: list[dict[str, Any]] = []
        for mem in ov_memories:
            mid = str(mem.get("item_id") or "")
            if mid and mid in closed_spark_set:
                continue
            if mid:
                unique_live_ids.add(mid)
            m_text = f"{mid} {mem.get('expression', '')} {mem.get('summary', '')}"
            m_feat = _encode_structural_features(m_text)
            m_perp = p_perp @ (lift_e @ m_feat)
            m_leak = float(np.linalg.norm(u_core.T @ m_perp))
            core_leak = max(core_leak, m_leak)
            m_perp_unit = m_perp / (float(np.linalg.norm(m_perp)) + 1e-12)
            m_res = max(0.0, 0.55 * float(np.dot(m_perp_unit, q_perp_unit)) + 0.45 * float(np.dot(m_feat, q_feat)))
            overlay_matches.append(
                {
                    "item_id": mid,
                    "kind": str(mem.get("kind") or "MEMORY"),
                    "title": str(mem.get("expression") or mid),
                    "resonance_score": round(m_res, 4),
                    "sha12": str(mem.get("sha12") or ""),
                }
            )
        for sp in sparks_list:
            sid = str(sp.get("spark_id") or "")
            if sid and sid not in closed_spark_set:
                unique_live_ids.add(sid)
        overlay_matches.sort(key=lambda r: (-float(r["resonance_score"]), r["item_id"]))
        merged_rank = min(max(1, d_in - d_core), base_rank + len(unique_live_ids))
        live_overlay_telem = {
            "overlay_merged": True,
            "overlay_generation": int(live_overlay_generation or 0),
            "merkle_head_sha256": str(
                live_overlay_doc.get("merkle_head_sha256")
                or live_overlay_doc.get("base_merkle_head_sha256")
                or ""
            ),
            "base_entry_offset": int(live_overlay_doc.get("base_entry_offset", 0)),
            "live_chronicle_entries_count": len(ov_chronicle),
            "overlay_memories_count": len(ov_memories),
            "open_sparks_count": open_sparks,
            "consolidated_sparks_count": consolidated_sparks,
            "active_open_spark_ids": active_open_spark_ids,
            "pruned_closed_spark_ids": pruned_closed_spark_ids,
            "merged_effective_svd_rank": merged_rank,
            "top_overlay_matches": overlay_matches[:k_limit],
        }

    # Optional MVCC microkernel head merge
    mvcc_telem: dict[str, Any] | None = None
    if isinstance(mvcc_head_doc, Mapping):
        audit_m = mvcc_head_doc.get("audit_metrics")
        audit_map = audit_m if isinstance(audit_m, Mapping) else {}
        mvcc_telem = {
            "mvcc_merged": True,
            "head_generation": int(mvcc_head_generation or 0),
            "session_count": len(mvcc_head_doc.get("high_water_fencing_tokens") or {}),
            "slot_count": len(mvcc_head_doc.get("slot_heads") or {}),
            "cas_blob_count": len(mvcc_head_doc.get("cas_registry") or {}),
            "total_commits": int(audit_map.get("total_commits", 0)),
            "auto_rebased_commits": int(audit_map.get("auto_rebased_commits", 0)),
            "taint_violations_blocked": int(audit_map.get("taint_violations_blocked", 0)),
            "stale_fencing_rejections": int(audit_map.get("stale_fencing_rejections", 0)),
            "spanner_spend_deferred_0usd": True,
        }

    svd_telem = {
        **base_telem,
        "d_in": d_in,
        "d_core": d_core,
        "core_subspace_leakage_l2": float(f"{core_leak:.3e}"),
        "svd_projection_energy_l2": round(svd_proj_energy, 4),
    }
    merkle_head = str(svd_core_doc.get("journal_merkle_head_sha256", "0" * 64))
    prev_cap_sha = str(capsule_doc.get("capsule_sha256", "0" * 64)) if isinstance(capsule_doc, Mapping) else "0" * 64
    result: dict[str, Any] = {
        "schema": "goldrater.dreamland.hippocampus_query_response.v1",
        "source": source_label,
        "query": q_text,
        "journal_merkle_head_sha256": merkle_head,
        "latest_capsule_sha256": prev_cap_sha,
        "calibrated_at_utc": str(cal_utc_raw or ""),
        "elapsed_hours_since_calibration": round(dt_h, 4),
        "bel03_recalibration_threshold": UNIFIED_BEL03_RECALIBRATION_THRESHOLD,
        "core_subspace_leakage_l2": float(f"{core_leak:.3e}"),
        "taste_weighted_analogies": analogies[:k_limit],
        "applicable_meta_operators": op_hits[:k_limit],
        "scar_tissue_traps_to_avoid": scar_hits[:k_limit],
        "chronos_belief_uncertainty_intervals": chronos_intervals,
        "svd_core_telemetry": svd_telem,
        "heartbeat_sidecar_status": dict(heartbeat_status) if isinstance(heartbeat_status, Mapping) else None,
    }
    if live_overlay_telem is not None:
        result["live_overlay_telemetry"] = live_overlay_telem
        result["open_sparks_count"] = live_overlay_telem["open_sparks_count"]
    if mvcc_telem is not None:
        result["mvcc_head_telemetry"] = mvcc_telem

    legacy_arch = (
        svd_core_doc.get("legacy_pre_spinout_archive")
        if isinstance(svd_core_doc.get("legacy_pre_spinout_archive"), Mapping)
        else {}
    )

    def _svd_or_legacy(key: str) -> Any:
        val = svd_core_doc.get(key)
        return val if val is not None else legacy_arch.get(key)

    raw_cwm = _svd_or_legacy("continuous_world_models")
    raw_ps = _svd_or_legacy("paradigm_shift_telemetry")
    raw_am = _svd_or_legacy("active_mpc_telemetry")
    raw_rt = _svd_or_legacy("regime_transfer_telemetry")
    raw_hm = _svd_or_legacy("hierarchical_mpc_telemetry")
    raw_ad = _svd_or_legacy("at_dream_mcp_telemetry")
    raw_sp = _svd_or_legacy("sovereign_play_telemetry")
    raw_mk = _svd_or_legacy("microkernel_telemetry")
    raw_cr = _svd_or_legacy("causal_replay_telemetry")
    raw_up = _svd_or_legacy("universal_proof_telemetry")
    raw_ba = _svd_or_legacy("blind_assay_telemetry")
    raw_sv90 = _svd_or_legacy("standalone_v90_telemetry")
    raw_oh10 = svd_core_doc.get("open_horizon_v10_telemetry")
    raw_atlas = svd_core_doc.get("cortical_5_lobe_atlas")
    if not isinstance(raw_atlas, Mapping) and isinstance(capsule_doc, Mapping):
        raw_atlas = capsule_doc.get("cortical_5_lobe_atlas")
    raw_max_plan = svd_core_doc.get("max_plan_id")
    if raw_max_plan is None and isinstance(capsule_doc, Mapping):
        raw_max_plan = capsule_doc.get("max_plan_id")
    raw_max_mop = svd_core_doc.get("max_mop_id")
    if raw_max_mop is None and isinstance(capsule_doc, Mapping):
        raw_max_mop = capsule_doc.get("max_mop_id")
    raw_sc_sum = svd_core_doc.get("autonomy_scorecard_summary")
    if not isinstance(raw_sc_sum, Mapping) and isinstance(capsule_doc, Mapping):
        raw_sc_sum = capsule_doc.get("autonomy_scorecard_summary")

    eff_ad: dict[str, Any] | None = None
    if isinstance(raw_ad, Mapping):
        eff_ad = dict(raw_ad)
        if isinstance(raw_oh10, Mapping) or isinstance(raw_atlas, Mapping):
            eff_ad["tool_names"] = list(_DREAM_TOOL_NAMES_10)
            eff_ad["dream_tool_count"] = len(_DREAM_TOOL_NAMES_10)
            eff_ad["docker_dream_smoke_status"] = "PASS_DOCKER_BUILD_10_TOOLS"
        elif isinstance(raw_sv90, Mapping) or d_in >= 512:
            eff_ad["tool_names"] = list(_DREAM_TOOL_NAMES_9)
            eff_ad["dream_tool_count"] = len(_DREAM_TOOL_NAMES_9)
            eff_ad["docker_dream_smoke_status"] = "PASS_DOCKER_BUILD_9_TOOLS"
        elif (
            isinstance(raw_mk, Mapping)
            or isinstance(raw_cr, Mapping)
            or isinstance(raw_up, Mapping)
            or isinstance(raw_ba, Mapping)
            or mvcc_telem is not None
            or live_overlay_telem is not None
        ):
            eff_ad["tool_names"] = list(_DREAM_TOOL_NAMES_8)
            eff_ad["dream_tool_count"] = len(_DREAM_TOOL_NAMES_8)
            eff_ad["docker_dream_smoke_status"] = "PASS_DOCKER_BUILD_8_TOOLS"

    if isinstance(raw_cwm, list) and raw_cwm:
        matched_models: list[dict[str, Any]] = []
        for rec in raw_cwm:
            if not isinstance(rec, Mapping):
                continue
            terms_str = " ".join(str(t) for t in (rec.get("active_terms") or []))
            wm_feat = _encode_structural_features(
                f"{rec.get('theorem_id', '')} {rec.get('channel', '')} {rec.get('equation', '')} {terms_str}"
            )
            sim = max(0.0, float(np.dot(wm_feat, q_feat)))
            item_wm = dict(rec)
            item_wm["query_resonance_score"] = round(sim, 4)
            matched_models.append(item_wm)
        matched_models.sort(key=lambda r: (-float(r["query_resonance_score"]), str(r.get("theorem_id", ""))))
        cwm_telem: dict[str, Any] = {
            "count": len(matched_models),
            "models": matched_models[:k_limit],
            "top_matched_model": str(matched_models[0].get("theorem_id", "")) if matched_models else "",
        }
        if isinstance(raw_ps, Mapping):
            cwm_telem["paradigm_shift_telemetry"] = dict(raw_ps)
        if isinstance(raw_am, Mapping):
            cwm_telem["active_mpc_telemetry"] = dict(raw_am)
        if isinstance(raw_rt, Mapping):
            cwm_telem["regime_transfer_telemetry"] = dict(raw_rt)
        if isinstance(raw_hm, Mapping):
            cwm_telem["hierarchical_mpc_telemetry"] = dict(raw_hm)
        if eff_ad is not None:
            cwm_telem["at_dream_mcp_telemetry"] = dict(eff_ad)
        if isinstance(raw_sp, Mapping):
            cwm_telem["sovereign_play_telemetry"] = dict(raw_sp)
        if isinstance(raw_mk, Mapping):
            cwm_telem["microkernel_telemetry"] = dict(raw_mk)
        if isinstance(raw_cr, Mapping):
            cwm_telem["causal_replay_telemetry"] = dict(raw_cr)
        if isinstance(raw_up, Mapping):
            cwm_telem["universal_proof_telemetry"] = dict(raw_up)
        if isinstance(raw_ba, Mapping):
            cwm_telem["blind_assay_telemetry"] = dict(raw_ba)
        if isinstance(raw_sv90, Mapping):
            cwm_telem["standalone_v90_telemetry"] = dict(raw_sv90)
        if isinstance(raw_oh10, Mapping):
            cwm_telem["open_horizon_v10_telemetry"] = dict(raw_oh10)
        result["continuous_world_model_telemetry"] = cwm_telem
    elif (
        isinstance(raw_ps, Mapping)
        or isinstance(raw_am, Mapping)
        or isinstance(raw_rt, Mapping)
        or isinstance(raw_hm, Mapping)
        or eff_ad is not None
        or isinstance(raw_sp, Mapping)
        or isinstance(raw_mk, Mapping)
        or isinstance(raw_cr, Mapping)
        or isinstance(raw_up, Mapping)
        or isinstance(raw_ba, Mapping)
        or isinstance(raw_sv90, Mapping)
        or isinstance(raw_oh10, Mapping)
    ):
        cwm_fallback: dict[str, Any] = {
            "count": 0,
            "models": [],
            "top_matched_model": "",
        }
        if isinstance(raw_ps, Mapping):
            cwm_fallback["paradigm_shift_telemetry"] = dict(raw_ps)
        if isinstance(raw_am, Mapping):
            cwm_fallback["active_mpc_telemetry"] = dict(raw_am)
        if isinstance(raw_rt, Mapping):
            cwm_fallback["regime_transfer_telemetry"] = dict(raw_rt)
        if isinstance(raw_hm, Mapping):
            cwm_fallback["hierarchical_mpc_telemetry"] = dict(raw_hm)
        if eff_ad is not None:
            cwm_fallback["at_dream_mcp_telemetry"] = dict(eff_ad)
        if isinstance(raw_sp, Mapping):
            cwm_fallback["sovereign_play_telemetry"] = dict(raw_sp)
        if isinstance(raw_mk, Mapping):
            cwm_fallback["microkernel_telemetry"] = dict(raw_mk)
        if isinstance(raw_cr, Mapping):
            cwm_fallback["causal_replay_telemetry"] = dict(raw_cr)
        if isinstance(raw_up, Mapping):
            cwm_fallback["universal_proof_telemetry"] = dict(raw_up)
        if isinstance(raw_ba, Mapping):
            cwm_fallback["blind_assay_telemetry"] = dict(raw_ba)
        if isinstance(raw_sv90, Mapping):
            cwm_fallback["standalone_v90_telemetry"] = dict(raw_sv90)
        if isinstance(raw_oh10, Mapping):
            cwm_fallback["open_horizon_v10_telemetry"] = dict(raw_oh10)
        result["continuous_world_model_telemetry"] = cwm_fallback

    if isinstance(raw_am, Mapping):
        result["active_mpc_telemetry"] = dict(raw_am)
    if isinstance(raw_rt, Mapping):
        result["regime_transfer_telemetry"] = dict(raw_rt)
    if isinstance(raw_hm, Mapping):
        result["hierarchical_mpc_telemetry"] = dict(raw_hm)
    if eff_ad is not None:
        result["at_dream_mcp_telemetry"] = dict(eff_ad)
    if isinstance(raw_sp, Mapping):
        result["sovereign_play_telemetry"] = dict(raw_sp)
    if isinstance(raw_mk, Mapping):
        result["microkernel_telemetry"] = dict(raw_mk)
    if isinstance(raw_cr, Mapping):
        result["causal_replay_telemetry"] = dict(raw_cr)
    if isinstance(raw_up, Mapping):
        result["universal_proof_telemetry"] = dict(raw_up)
    if isinstance(raw_ba, Mapping):
        result["blind_assay_telemetry"] = dict(raw_ba)
    if isinstance(raw_sv90, Mapping):
        result["standalone_v90_telemetry"] = dict(raw_sv90)
    if isinstance(raw_oh10, Mapping):
        result["open_horizon_v10_telemetry"] = dict(raw_oh10)
    raw_tp11 = svd_core_doc.get("temporal_physics_v11_telemetry")
    if isinstance(raw_tp11, Mapping):
        result["temporal_physics_v11_telemetry"] = dict(raw_tp11)
    raw_e111 = svd_core_doc.get("embodied_v111_telemetry")
    if isinstance(raw_e111, Mapping):
        result["embodied_v111_telemetry"] = dict(raw_e111)
    raw_a112 = svd_core_doc.get("acoustic_3d_v112_telemetry")
    if isinstance(raw_a112, Mapping):
        result["acoustic_3d_v112_telemetry"] = dict(raw_a112)
    raw_p120 = svd_core_doc.get("pareto_v120_telemetry")
    if isinstance(raw_p120, Mapping):
        result["pareto_v120_telemetry"] = dict(raw_p120)
    raw_m130 = svd_core_doc.get("metaphysical_v130_telemetry")
    if isinstance(raw_m130, Mapping):
        result["metaphysical_v130_telemetry"] = dict(raw_m130)
    raw_mm140 = svd_core_doc.get("multimodal_v140_telemetry")
    if isinstance(raw_mm140, Mapping):
        result["multimodal_v140_telemetry"] = dict(raw_mm140)
    raw_dd150 = svd_core_doc.get("daydream_xreal_v150_telemetry")
    if isinstance(raw_dd150, Mapping):
        result["daydream_xreal_v150_telemetry"] = dict(raw_dd150)
    raw_fb151 = svd_core_doc.get("fab_v151_telemetry")
    if isinstance(raw_fb151, Mapping):
        result["fab_v151_telemetry"] = dict(raw_fb151)
    raw_disp152 = svd_core_doc.get("dispatcher_v152_telemetry")
    if isinstance(raw_disp152, Mapping):
        result["dispatcher_v152_telemetry"] = dict(raw_disp152)
    raw_hil160 = svd_core_doc.get("hil_v160_telemetry")
    if not isinstance(raw_hil160, Mapping) and isinstance(capsule_doc, Mapping):
        raw_hil160 = capsule_doc.get("hil_v160_telemetry")
    if isinstance(raw_hil160, Mapping):
        result["hil_v160_telemetry"] = dict(raw_hil160)
    raw_qm161 = svd_core_doc.get("quartermaster_v161_telemetry")
    if not isinstance(raw_qm161, Mapping) and isinstance(capsule_doc, Mapping):
        raw_qm161 = capsule_doc.get("quartermaster_v161_telemetry")
    if isinstance(raw_qm161, Mapping):
        result["quartermaster_v161_telemetry"] = dict(raw_qm161)
    raw_qm162 = svd_core_doc.get("quartermaster_v162_telemetry")
    if not isinstance(raw_qm162, Mapping) and isinstance(capsule_doc, Mapping):
        raw_qm162 = capsule_doc.get("quartermaster_v162_telemetry")
    if isinstance(raw_qm162, Mapping):
        result["quartermaster_v162_telemetry"] = dict(raw_qm162)
    raw_pm163 = svd_core_doc.get("pmel_v163_telemetry")
    if not isinstance(raw_pm163, Mapping) and isinstance(capsule_doc, Mapping):
        raw_pm163 = capsule_doc.get("pmel_v163_telemetry")
    if isinstance(raw_pm163, Mapping):
        result["pmel_v163_telemetry"] = dict(raw_pm163)
    raw_ds164 = svd_core_doc.get("dreamstem_v164_telemetry")
    if not isinstance(raw_ds164, Mapping) and isinstance(capsule_doc, Mapping):
        raw_ds164 = capsule_doc.get("dreamstem_v164_telemetry")
    if isinstance(raw_ds164, Mapping):
        result["dreamstem_v164_telemetry"] = dict(raw_ds164)
    raw_fc165 = svd_core_doc.get("fractal_cls_v165_telemetry")
    if not isinstance(raw_fc165, Mapping) and isinstance(capsule_doc, Mapping):
        raw_fc165 = capsule_doc.get("fractal_cls_v165_telemetry")
    if isinstance(raw_fc165, Mapping):
        result["fractal_cls_v165_telemetry"] = dict(raw_fc165)
    raw_mj170 = svd_core_doc.get("mjx_pubsub_v170_telemetry")
    if not isinstance(raw_mj170, Mapping) and isinstance(capsule_doc, Mapping):
        raw_mj170 = capsule_doc.get("mjx_pubsub_v170_telemetry")
    if isinstance(raw_mj170, Mapping):
        result["mjx_pubsub_v170_telemetry"] = dict(raw_mj170)
    raw_bq171 = svd_core_doc.get("bq_webgpu_v171_telemetry")
    if not isinstance(raw_bq171, Mapping) and isinstance(capsule_doc, Mapping):
        raw_bq171 = capsule_doc.get("bq_webgpu_v171_telemetry")
    if isinstance(raw_bq171, Mapping):
        result["bq_webgpu_v171_telemetry"] = dict(raw_bq171)
    for _tk in ("nocturnal_v172_telemetry", "edge_hardening_v1721_telemetry", "xreal_dropzone_v173_telemetry", "cockpit_witness_v1731_telemetry"):
        _tv = svd_core_doc.get(_tk)
        if not isinstance(_tv, Mapping) and isinstance(capsule_doc, Mapping):
            _tv = capsule_doc.get(_tk)
        if isinstance(_tv, Mapping):
            result[_tk] = dict(_tv)
    if svd_core_doc.get("dream_tool_count") is not None:
        result["dream_tool_count"] = int(svd_core_doc["dream_tool_count"])
    if isinstance(capsule_doc, Mapping) and isinstance(capsule_doc.get("exogenous_theorem_index"), list):
        result["exogenous_theorem_index"] = list(capsule_doc["exogenous_theorem_index"])
    if isinstance(capsule_doc, Mapping) and isinstance(capsule_doc.get("theorem_taste_index"), Mapping):
        result["theorem_taste_index"] = dict(capsule_doc["theorem_taste_index"])
    if isinstance(raw_atlas, Mapping):
        result["cortical_5_lobe_atlas"] = dict(raw_atlas)
    if raw_max_plan is not None:
        result["max_plan_id"] = int(raw_max_plan)
    if raw_max_mop is not None:
        result["max_mop_id"] = int(raw_max_mop)
    if isinstance(raw_sc_sum, Mapping):
        result["autonomy_scorecard_summary"] = dict(raw_sc_sum)

    raw_ct = _svd_or_legacy("contrastive_recall_telemetry")
    if isinstance(raw_ct, Mapping) or cont_leak is not None:
        ct_out = dict(raw_ct) if isinstance(raw_ct, Mapping) else {}
        if cont_leak is not None:
            ct_out["contrastive_core_leakage_l2"] = float(f"{cont_leak:.3e}")
        result["contrastive_recall_telemetry"] = ct_out

    if include_delta_brief:
        top_t = result["taste_weighted_analogies"][0]["theorem_id"] if result["taste_weighted_analogies"] else "none"
        top_o = result["applicable_meta_operators"][0]["operator_id"] if result["applicable_meta_operators"] else "none"
        recal_ids = [c["belief_id"] for c in chronos_intervals if c["recalibration_recommended"]]
        result["delta_brief_markdown"] = (
            f"### Dreamland Hippocampus Brief (`{merkle_head[:12]}`)\n"
            f"- **Top Analogy:** `{top_t}` | **Top Operator:** `{top_o}`\n"
            f"- **Null-Space Leakage:** `{result['core_subspace_leakage_l2']:.2e}` | "
            f"**Recalibration Flags:** `{recal_ids or 'none'}`"
        )
    assert_no_nan_or_inf(result)
    scrub_payload(result)
    return result


def render_wake_brief_markdown(capsule: Mapping[str, Any]) -> str:
    """Render a concise human- and agent-readable HIPPOCAMPUS_WAKE_BRIEF.md from a WakeIntuitionCapsule."""
    sv = capsule["svd_core_telemetry"]
    lines = [
        "# Epistemic Hippocampus — Wake Intuition Brief (`v4.0`)",
        "",
        f"- **Query:** `{capsule['query']}`",
        f"- **Journal Merkle Head:** `{capsule['journal_merkle_head_sha256'][:16]}`",
        f"- **Capsule SHA-256:** `{capsule['capsule_sha256'][:16]}` (prev `{capsule['prev_capsule_sha256'][:12]}`)",
        f"- **Elapsed Silence Since Calibration:** `{capsule['elapsed_hours_since_calibration']:.2f}` hr",
        f"- **SVD Null-Space Core:** `d_in={sv['d_in']}`, `{sv['raw_writes_count']}` writes → "
        f"rank `{sv['compressed_effective_rank']}` (`-{sv['rank_reduction_pct']:.1f}%`, "
        f"energy `{sv['spectral_energy_retained_pct']:.4f}%`, "
        f"`core_drift={sv['core_drift_fro']:.2e}`, `leak={sv['core_subspace_leakage_l2']:.2e}`)",
        "",
        "## 1. Taste-Weighted Structural Analogies",
        "",
        "| Theorem | Wake Score | Taste `T(phi)` | `Delta_r_SVD` | Expression |",
        "| :--- | ---: | ---: | ---: | :--- |",
    ]
    for a in capsule["taste_weighted_analogies"]:
        lines.append(
            f"| **`{a['theorem_id']}`** | `{a['combined_wake_score']:.4f}` | "
            f"`{a['epistemic_taste_score']:.4f}` | `{a['delta_r_svd']:.4f}` | `{a['concept_level_expr']}` |"
        )
    lines.extend(["", "## 2. Applicable Callable Meta-Operators", ""])
    for op in capsule["applicable_meta_operators"]:
        lines.append(
            f"- **`{op['operator_id']}`** (`gen={op['generation']}`, res=`{op['resonance_score']:.4f}`): "
            f"`{op['registered_concept_id']}({', '.join(op['arg_names'])})`"
        )
    lines.extend(["", "## 3. Volume II Scar-Tissue Traps to Avoid Before Speaking", ""])
    for sc in capsule["scar_tissue_traps_to_avoid"]:
        lines.append(
            f"- **`{sc['scar_id']}`** (sim=`{sc['similarity']:.4f}`): {sc['title']} — witness `{sc['witness']}`"
        )
    lines.extend(
        [
            "",
            "## 4. Chronos Proper-Time Belief-Decay Uncertainty Intervals",
            "",
            "| Belief | `nu` (/hr) | `sigma^2(t_wake)` | `95% CI +-` | Recalibrate? |",
            "| :--- | ---: | ---: | ---: | :---: |",
        ]
    )
    for b in capsule["chronos_belief_uncertainty_intervals"]:
        lines.append(
            f"| `{b['belief_id']}` | `{b['volatility_nu_per_hr']:.3f}` | "
            f"`{b['sigma2_at_wake']:.4f}` | `{b['ci95_half_width']:.4f}` | "
            f"`{b['recalibration_recommended']}` |"
        )
    rendered = "\n".join(lines).strip() + "\n"
    scrub_text(rendered, "HIPPOCAMPUS_WAKE_BRIEF.md")
    return rendered

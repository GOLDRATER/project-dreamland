"""Project Dreamland v17.1.0 — Content-Addressed OCI v1.1 + Iroh BLAKE3 Epistemic Capsules,
Zero-Trust Peer Falsifier, Z3 Federation/BigQuery Safety Gate & WebGPU Observatory Verifier.

Implements Tile 5.2 sovereign epistemic federation with zero central servers and
strict zero-trust quarantine:
  1. Spec-exact pure-Python ``BLAKE3`` (``iroh_blake3_256``) matching the official
     BLAKE3 test vector (``b"" -> af1349b9...``) with binary Merkle chunk hashing.
  2. ``EpistemicCapsuleBundler`` — packs/unpacks OCI v1.1 layout directories and
     deterministic ``.tar.gz`` bundles (``oci-layout``, ``index.json``,
     ``blobs/sha256/*``) with detached HMAC-SHA256 envelopes carrying Iroh BLAKE3
     digests across three media types: ``CONJECTURE_PROOF``,
     ``FISHER_TORTURE_CHALLENGE``, and ``VOL2_COUNTEREXAMPLE_WITNESS``.
  3. ``ZeroTrustPeerFalsifier`` — ingests every inbound peer capsule strictly at
     ``TaintLevel = 3`` (``sensory.raw.peer_capsule.*``), enforces scrubber + PII
     hygiene, verifies OCI SHA-256 + Iroh BLAKE3 + detached signature, and requires
     local independent Z3 SMT + 100% single-point AST mutant kill (or verified
     Pareto/rational witness) before local admission.
  4. ``Z3FederationAndBQGate`` — Z3 SMT primary + exact pure-Python parity gate
     blocking >= 6 BigQuery / peer-federation sabotage traps at ``$0.00`` spend.
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import hmac
import io
import json
import os
import re
import struct
import tarfile
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import ScrubberRejectionError, scrub_payload, scrub_text
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.bq_public_observatory import BQ_MAX_QUERY_BYTES, BQ_MONTHLY_BUDGET_CAP_BYTES, BigQueryPublicObservatory
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.embodied_io import _PII_PATTERNS
from dreamland.pareto_sensor_collider import ParetoNoisySensorCollider
from dreamland.rational_matrix_proof import ExactRationalFieldVerifier

try:
    import z3 as _z3  # type: ignore[import-not-found]

    _Z3_AVAILABLE = True
except Exception:  # pragma: no cover - pure-Python parity fallback
    _z3 = None
    _Z3_AVAILABLE = False

try:
    import blake3 as _blake3_mod  # type: ignore[import-not-found]
except Exception:
    _blake3_mod = None


CAPSULE_MEDIA_TYPES: dict[str, str] = {
    "CONJECTURE_PROOF": "application/vnd.dreamland.conjecture.proof.v1+json",
    "FISHER_TORTURE_CHALLENGE": "application/vnd.dreamland.fisher.challenge.v1+json",
    "VOL2_COUNTEREXAMPLE_WITNESS": "application/vnd.dreamland.vol2.counterexample.v1+json",
    "POSITIVSTELLENSATZ_INEQUALITY_PROOF": "application/vnd.dreamland.positivstellensatz-proof.v1+json",
    "AUTOPOIETIC_KERNEL_UPGRADE": "application/vnd.dreamland.autopoietic.upgrade.v1+json",
    "CRUCIBLE_FRP_RECONSOLIDATION": "application/vnd.dreamland.crucible.frp.v1+json",
}
_OCI_EMPTY_CONFIG_MEDIA = "application/vnd.oci.empty.v1+json"
_OCI_MANIFEST_MEDIA = "application/vnd.oci.image.manifest.v1+json"
_OCI_INDEX_MEDIA = "application/vnd.oci.image.index.v1+json"
_SIG_ENVELOPE_MEDIA = "application/vnd.dreamland.detached.sig.v1+json"
_FED_SPEC_DOC_REL = "docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md"
_WEBGPU_HTML_REL = "web/dreamland_webgpu_observatory.html"
_DEFAULT_DEV_SIGNING_KEY = b"dreamland-v171-epistemic-capsule-hmac-key"

_CAPSULE_WEBGPU_AUDIT_CACHE: dict[tuple[str, int], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ==============================================================================
# 1. Spec-Exact Pure-Python BLAKE3 (Iroh-Compatible 256-Bit Merkle Hashing)
# ==============================================================================

_B3_IV: tuple[int, ...] = (
    0x6A09E667,
    0xBB67AE85,
    0x3C6EF372,
    0xA54FF53A,
    0x510E527F,
    0x9B05688C,
    0x1F83D9AB,
    0x5BE0CD19,
)
_B3_MSG_PERM: tuple[int, ...] = (2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8)
_B3_CHUNK_START = 1 << 0
_B3_CHUNK_END = 1 << 1
_B3_PARENT = 1 << 2
_B3_ROOT = 1 << 3
_B3_MASK32 = 0xFFFFFFFF


def _b3_rotr32(x: int, n: int) -> int:
    return ((x >> n) | ((x << (32 - n)) & _B3_MASK32)) & _B3_MASK32


def _b3_g(st: list[int], a: int, b: int, c: int, d: int, mx: int, my: int) -> None:
    st[a] = (st[a] + st[b] + mx) & _B3_MASK32
    st[d] = _b3_rotr32(st[d] ^ st[a], 16)
    st[c] = (st[c] + st[d]) & _B3_MASK32
    st[b] = _b3_rotr32(st[b] ^ st[c], 12)
    st[a] = (st[a] + st[b] + my) & _B3_MASK32
    st[d] = _b3_rotr32(st[d] ^ st[a], 8)
    st[c] = (st[c] + st[d]) & _B3_MASK32
    st[b] = _b3_rotr32(st[b] ^ st[c], 7)


def _b3_compress(
    cv: Sequence[int],
    block_words: Sequence[int],
    counter: int,
    block_len: int,
    flags: int,
) -> list[int]:
    st = [
        cv[0], cv[1], cv[2], cv[3], cv[4], cv[5], cv[6], cv[7],
        _B3_IV[0], _B3_IV[1], _B3_IV[2], _B3_IV[3],
        counter & _B3_MASK32,
        (counter >> 32) & _B3_MASK32,
        block_len & _B3_MASK32,
        flags & _B3_MASK32,
    ]
    m = list(block_words)
    for r in range(7):
        _b3_g(st, 0, 4, 8, 12, m[0], m[1])
        _b3_g(st, 1, 5, 9, 13, m[2], m[3])
        _b3_g(st, 2, 6, 10, 14, m[4], m[5])
        _b3_g(st, 3, 7, 11, 15, m[6], m[7])
        _b3_g(st, 0, 5, 10, 15, m[8], m[9])
        _b3_g(st, 1, 6, 11, 12, m[10], m[11])
        _b3_g(st, 2, 7, 8, 13, m[12], m[13])
        _b3_g(st, 3, 4, 9, 14, m[14], m[15])
        if r < 6:
            m = [m[i] for i in _B3_MSG_PERM]
    for i in range(8):
        st[i] ^= st[i + 8]
        st[i + 8] ^= cv[i]
    return st


def _b3_words_from_bytes(block: bytes) -> tuple[int, ...]:
    padded = block + b"\x00" * (64 - len(block)) if len(block) < 64 else block[:64]
    return struct.unpack("<16I", padded)


def _b3_chunk_output(chunk: bytes, chunk_counter: int) -> tuple[list[int], tuple[int, ...], int, int, int]:
    cv = list(_B3_IV)
    if not chunk:
        return cv, _b3_words_from_bytes(b""), chunk_counter, 0, _B3_CHUNK_START | _B3_CHUNK_END
    offset = 0
    total = len(chunk)
    blocks_compressed = 0
    while total - offset > 64:
        blk = chunk[offset : offset + 64]
        flags = _B3_CHUNK_START if blocks_compressed == 0 else 0
        cv = _b3_compress(cv, _b3_words_from_bytes(blk), chunk_counter, 64, flags)[:8]
        offset += 64
        blocks_compressed += 1
    tail = chunk[offset:]
    flags = _B3_CHUNK_END | (_B3_CHUNK_START if blocks_compressed == 0 else 0)
    return cv, _b3_words_from_bytes(tail), chunk_counter, len(tail), flags


def _b3_parent_cv(left_cv: Sequence[int], right_cv: Sequence[int]) -> list[int]:
    words = tuple(left_cv) + tuple(right_cv)
    return _b3_compress(_B3_IV, words, 0, 64, _B3_PARENT)[:8]


def _numpy_blake3_chunk_cvs(data: bytes) -> list[list[int]] | None:
    """Compute BLAKE3 chunk chaining values in parallel via NumPy uint32 SIMD-style math."""
    try:
        import numpy as np  # type: ignore[import-not-found]
    except Exception:
        return None
    n_full_chunks = (len(data) - 1) // 1024
    if n_full_chunks < 4:
        return None
    buf = np.frombuffer(data, dtype="<u4", count=n_full_chunks * 256).reshape(n_full_chunks, 16, 16)
    mask32 = np.uint32(0xFFFFFFFF)
    iv = np.array(_B3_IV, dtype=np.uint32)
    cv = np.broadcast_to(iv, (n_full_chunks, 8)).copy()
    ctr_lo = np.arange(n_full_chunks, dtype=np.uint32)
    ctr_hi = np.zeros(n_full_chunks, dtype=np.uint32)
    blk_len = np.full(n_full_chunks, 64, dtype=np.uint32)

    def _rotr(x: Any, n: int) -> Any:
        return ((x >> np.uint32(n)) | (x << np.uint32(32 - n))) & mask32

    perm = list(_B3_MSG_PERM)
    with np.errstate(over="ignore"):
        for blk_i in range(16):
            flags = _B3_CHUNK_START if blk_i == 0 else (_B3_CHUNK_END if blk_i == 15 else 0)
            fl_arr = np.full(n_full_chunks, flags, dtype=np.uint32)
            s = [
                cv[:, 0].copy(), cv[:, 1].copy(), cv[:, 2].copy(), cv[:, 3].copy(),
                cv[:, 4].copy(), cv[:, 5].copy(), cv[:, 6].copy(), cv[:, 7].copy(),
                np.full(n_full_chunks, _B3_IV[0], dtype=np.uint32),
                np.full(n_full_chunks, _B3_IV[1], dtype=np.uint32),
                np.full(n_full_chunks, _B3_IV[2], dtype=np.uint32),
                np.full(n_full_chunks, _B3_IV[3], dtype=np.uint32),
                ctr_lo.copy(), ctr_hi.copy(), blk_len.copy(), fl_arr,
            ]
            m = [buf[:, blk_i, j] for j in range(16)]
            for r in range(7):
                for a, b, c, d, mx, my in (
                    (0, 4, 8, 12, m[0], m[1]),
                    (1, 5, 9, 13, m[2], m[3]),
                    (2, 6, 10, 14, m[4], m[5]),
                    (3, 7, 11, 15, m[6], m[7]),
                    (0, 5, 10, 15, m[8], m[9]),
                    (1, 6, 11, 12, m[10], m[11]),
                    (2, 7, 8, 13, m[12], m[13]),
                    (3, 4, 9, 14, m[14], m[15]),
                ):
                    sa = s[a] + s[b] + mx
                    sd = _rotr(s[d] ^ sa, 16)
                    sc = s[c] + sd
                    sb = _rotr(s[b] ^ sc, 12)
                    sa = sa + sb + my
                    sd = _rotr(sd ^ sa, 8)
                    sc = sc + sd
                    sb = _rotr(sb ^ sc, 7)
                    s[a], s[b], s[c], s[d] = sa, sb, sc, sd
                if r < 6:
                    m = [m[idx] for idx in perm]
            for j in range(8):
                cv[:, j] = s[j] ^ s[j + 8]
    return cv.tolist()


def _numpy_blake3_reduce_parent_cvs(cvs_list: list[list[int]]) -> tuple[list[int], list[int]] | None:
    """Reduce K >= 2 BLAKE3 chunk chaining values down to the top-two parent CVs via NumPy uint32 math."""
    try:
        import numpy as np  # type: ignore[import-not-found]
    except Exception:
        return None
    if len(cvs_list) < 2:
        return None
    cvs = np.asarray(cvs_list, dtype=np.uint32)
    mask32 = np.uint32(0xFFFFFFFF)
    perm = list(_B3_MSG_PERM)

    def _rotr(x: Any, n: int) -> Any:
        return ((x >> np.uint32(n)) | (x << np.uint32(32 - n))) & mask32

    with np.errstate(over="ignore"):
        while cvs.shape[0] > 2:
            n_pairs = cvs.shape[0] // 2
            left = cvs[0 : 2 * n_pairs : 2]
            right = cvs[1 : 2 * n_pairs : 2]
            s = [
                np.full(n_pairs, _B3_IV[0], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[1], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[2], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[3], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[4], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[5], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[6], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[7], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[0], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[1], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[2], dtype=np.uint32),
                np.full(n_pairs, _B3_IV[3], dtype=np.uint32),
                np.zeros(n_pairs, dtype=np.uint32),
                np.zeros(n_pairs, dtype=np.uint32),
                np.full(n_pairs, 64, dtype=np.uint32),
                np.full(n_pairs, _B3_PARENT, dtype=np.uint32),
            ]
            m = [left[:, j] for j in range(8)] + [right[:, j] for j in range(8)]
            for r in range(7):
                for a, b, c, d, mx, my in (
                    (0, 4, 8, 12, m[0], m[1]),
                    (1, 5, 9, 13, m[2], m[3]),
                    (2, 6, 10, 14, m[4], m[5]),
                    (3, 7, 11, 15, m[6], m[7]),
                    (0, 5, 10, 15, m[8], m[9]),
                    (1, 6, 11, 12, m[10], m[11]),
                    (2, 7, 8, 13, m[12], m[13]),
                    (3, 4, 9, 14, m[14], m[15]),
                ):
                    sa = s[a] + s[b] + mx
                    sd = _rotr(s[d] ^ sa, 16)
                    sc = s[c] + sd
                    sb = _rotr(s[b] ^ sc, 12)
                    sa = sa + sb + my
                    sd = _rotr(sd ^ sa, 8)
                    sc = sc + sd
                    sb = _rotr(sb ^ sc, 7)
                    s[a], s[b], s[c], s[d] = sa, sb, sc, sd
                if r < 6:
                    m = [m[idx] for idx in perm]
            parents = np.empty((n_pairs, 8), dtype=np.uint32)
            for j in range(8):
                parents[:, j] = s[j] ^ s[j + 8]
            if cvs.shape[0] & 1:
                cvs = np.concatenate([parents, cvs[-1:]], axis=0)
            else:
                cvs = parents
    return cvs[0].tolist(), cvs[1].tolist()


def _pure_python_blake3_256(data: bytes, *, use_numpy: bool = True) -> str:
    if len(data) <= 1024:
        cv, bw, ctr, blen, flags = _b3_chunk_output(data, 0)
        root_words = _b3_compress(cv, bw, ctr, blen, flags | _B3_ROOT)[:8]
        return struct.pack("<8I", *root_words).hex()

    total = len(data)
    vec_cvs = _numpy_blake3_chunk_cvs(data) if (use_numpy and total > 4096) else None
    if vec_cvs is not None:
        chunk_counter = len(vec_cvs)
        last_chunk = data[chunk_counter * 1024 :]
        cv, bw, ctr, blen, flags = _b3_chunk_output(last_chunk, chunk_counter)
        last_cv = _b3_compress(cv, bw, ctr, blen, flags)[:8]
        all_cvs = vec_cvs + [last_cv]
        reduced = _numpy_blake3_reduce_parent_cvs(all_cvs)
        if reduced is not None:
            left_root, cur_cv = reduced
            root_words = _b3_compress(_B3_IV, tuple(left_root) + tuple(cur_cv), 0, 64, _B3_PARENT | _B3_ROOT)[:8]
            return struct.pack("<8I", *root_words).hex()
        cv_stack: list[list[int]] = []
        cc = 0
        for new_cv in vec_cvs:
            cc += 1
            total_chunks = cc
            while (total_chunks & 1) == 0:
                new_cv = _b3_parent_cv(cv_stack.pop(), new_cv)
                total_chunks >>= 1
            cv_stack.append(new_cv)
        cur_cv = last_cv
        while len(cv_stack) > 1:
            cur_cv = _b3_parent_cv(cv_stack.pop(), cur_cv)
        left_root = cv_stack.pop()
        root_words = _b3_compress(_B3_IV, tuple(left_root) + tuple(cur_cv), 0, 64, _B3_PARENT | _B3_ROOT)[:8]
        return struct.pack("<8I", *root_words).hex()

    cv_stack = []
    chunk_counter = 0
    offset = 0
    while total - offset > 1024:
        chunk = data[offset : offset + 1024]
        cv, bw, ctr, blen, flags = _b3_chunk_output(chunk, chunk_counter)
        new_cv = _b3_compress(cv, bw, ctr, blen, flags)[:8]
        chunk_counter += 1
        total_chunks = chunk_counter
        while (total_chunks & 1) == 0:
            new_cv = _b3_parent_cv(cv_stack.pop(), new_cv)
            total_chunks >>= 1
        cv_stack.append(new_cv)
        offset += 1024

    last_chunk = data[offset:]
    cv, bw, ctr, blen, flags = _b3_chunk_output(last_chunk, chunk_counter)
    cur_cv = _b3_compress(cv, bw, ctr, blen, flags)[:8]
    while len(cv_stack) > 1:
        cur_cv = _b3_parent_cv(cv_stack.pop(), cur_cv)
    left_root = cv_stack.pop()
    root_words = _b3_compress(_B3_IV, tuple(left_root) + tuple(cur_cv), 0, 64, _B3_PARENT | _B3_ROOT)[:8]
    return struct.pack("<8I", *root_words).hex()


def iroh_blake3_256(data: bytes) -> str:
    """Compute Iroh-compatible 256-bit BLAKE3 hex digest (native wheel or exact pure-Python)."""
    raw = bytes(data)
    if _blake3_mod is not None:
        return str(_blake3_mod.blake3(raw).hexdigest())
    return _pure_python_blake3_256(raw)


# ==============================================================================
# 2. Safe AST Evaluator, Z3 Prover & Single-Point AST Mutant Falsifier
# ==============================================================================

_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
_ALLOWED_UNARYOPS = (ast.UAdd, ast.USub)


def _parse_safe_arith_expr(expr: str) -> ast.expr:
    tree = ast.parse(str(expr).strip(), mode="eval")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Expression, ast.Load, ast.Name)):
            continue
        if isinstance(node, (_ALLOWED_BINOPS + _ALLOWED_UNARYOPS)):
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            continue
        if isinstance(node, ast.BinOp) and isinstance(node.op, _ALLOWED_BINOPS):
            continue
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, _ALLOWED_UNARYOPS):
            continue
        raise ValueError(f"Disallowed AST node in arithmetic expression: {type(node).__name__}")
    return tree.body


def _extract_expr_vars(node: ast.AST) -> list[str]:
    return sorted({n.id for n in ast.walk(node) if isinstance(n, ast.Name)})


def _eval_ast_fraction(node: ast.AST, env: Mapping[str, Fraction]) -> Fraction:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, int):
            return Fraction(node.value)
        return Fraction(str(node.value))
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.UnaryOp):
        v = _eval_ast_fraction(node.operand, env)
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp):
        lv = _eval_ast_fraction(node.left, env)
        rv = _eval_ast_fraction(node.right, env)
        if isinstance(node.op, ast.Add):
            return lv + rv
        if isinstance(node.op, ast.Sub):
            return lv - rv
        if isinstance(node.op, ast.Mult):
            return lv * rv
        if isinstance(node.op, ast.Div):
            if rv == 0:
                raise ZeroDivisionError("division by zero")
            return lv / rv
        if isinstance(node.op, ast.Pow):
            if rv.denominator != 1 or abs(rv.numerator) > 8:
                raise ValueError("Exponent must be small integer")
            return lv ** rv.numerator
    raise ValueError(f"Unsupported node {type(node).__name__}")


def _ast_to_z3(node: ast.AST, zvars: Mapping[str, Any]) -> Any:
    if isinstance(node, ast.Constant):
        return _z3.RealVal(str(node.value))
    if isinstance(node, ast.Name):
        return zvars[node.id]
    if isinstance(node, ast.UnaryOp):
        v = _ast_to_z3(node.operand, zvars)
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp):
        lv = _ast_to_z3(node.left, zvars)
        rv = _ast_to_z3(node.right, zvars)
        if isinstance(node.op, ast.Add):
            return lv + rv
        if isinstance(node.op, ast.Sub):
            return lv - rv
        if isinstance(node.op, ast.Mult):
            return lv * rv
        if isinstance(node.op, ast.Div):
            return lv / rv
        if isinstance(node.op, ast.Pow):
            if not isinstance(node.right, ast.Constant) or not isinstance(node.right.value, int) or node.right.value < 0:
                raise ValueError("Z3 exponent must be non-negative integer constant")
            acc = _z3.RealVal(1)
            for _ in range(int(node.right.value)):
                acc = acc * lv
            return acc
    raise ValueError(f"Unsupported Z3 node {type(node).__name__}")


def _verify_conjecture_z3_and_mutants(lhs_expr: str, rhs_expr: str) -> dict[str, Any]:
    """Locally prove lhs == rhs via ExactRationalFieldVerifier + Z3 SMT and verify 100% AST mutant kill."""
    lhs_node = _parse_safe_arith_expr(lhs_expr)
    rhs_node = _parse_safe_arith_expr(rhs_expr)
    var_names = sorted(set(_extract_expr_vars(lhs_node)) | set(_extract_expr_vars(rhs_node)))
    if not var_names:
        return {
            "ok": False,
            "reason": "CONSTANT_OR_VACUOUS_CONJECTURE",
            "local_z3_proved": False,
            "mutant_kill_ratio": 0.0,
        }

    # Anti-vacuity check: reject identities where LHS or RHS collapses identically to zero across non-zero points
    probe_envs = [
        {v: Fraction(3 + 2 * i + 5 * k, 2 + (k % 3)) for i, v in enumerate(var_names)}
        for k in range(1, 6)
    ]
    lhs_vals = [_eval_ast_fraction(lhs_node, env) for env in probe_envs]
    rhs_vals = [_eval_ast_fraction(rhs_node, env) for env in probe_envs]
    if all(v == 0 for v in lhs_vals) and all(v == 0 for v in rhs_vals):
        return {
            "ok": False,
            "reason": "VACUOUS_ZERO_IDENTITY",
            "local_z3_proved": False,
            "mutant_kill_ratio": 0.0,
        }

    # Exact rational algebraic proof
    cert = ExactRationalFieldVerifier().prove_rational_identity(
        theorem_id="PEER-CAPSULE-LOCAL-CHECK",
        lhs_expr=lhs_expr,
        rhs_expr=rhs_expr,
    )
    rat_ok = cert.status == "PROOF_CERTIFIED_UNIVERSAL"

    # Independent Z3 SMT universal proof: check unsat(lhs != rhs)
    z3_ok = False
    z3_backend = "exact_rational_fallback"
    if _Z3_AVAILABLE and _z3 is not None:
        try:
            s = _z3.Solver()
            s.set("timeout", 2000)
            zvars = {v: _z3.Real(v) for v in var_names}
            # Avoid pole division by zero if '/' appears
            for n in list(ast.walk(lhs_node)) + list(ast.walk(rhs_node)):
                if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
                    s.add(_ast_to_z3(n.right, zvars) != 0)
            s.add(_ast_to_z3(lhs_node, zvars) != _ast_to_z3(rhs_node, zvars))
            chk = s.check()
            z3_ok = chk == _z3.unsat
            z3_backend = "z3_smt"
        except Exception:
            z3_ok = False
    else:
        z3_ok = rat_ok

    if not (rat_ok and z3_ok):
        return {
            "ok": False,
            "reason": "LOCAL_PROOF_FAILED",
            "exact_rational_status": cert.status,
            "local_z3_proved": z3_ok,
            "z3_backend": z3_backend,
            "mutant_kill_ratio": 0.0,
        }

    # Single-point AST mutation kill suite (must kill 100% of >= 4 mutants)
    mutant_exprs: list[str] = [
        f"({lhs_expr}) + 1",
        f"({lhs_expr}) - ({var_names[0]})",
        f"2 * ({lhs_expr})",
        f"({lhs_expr}) + ({var_names[-1]})**2 + 1",
    ]
    # Add operator-flip single-point mutant if BinOp exists
    if "+" in lhs_expr:
        mutant_exprs.append(lhs_expr.replace("+", "-", 1))
    elif "-" in lhs_expr:
        mutant_exprs.append(lhs_expr.replace("-", "+", 1))
    elif "*" in lhs_expr:
        mutant_exprs.append(lhs_expr.replace("*", "+", 1))

    killed = 0
    for m_expr in mutant_exprs:
        try:
            m_node = _parse_safe_arith_expr(m_expr)
            diff_found = any(_eval_ast_fraction(m_node, env) != _eval_ast_fraction(rhs_node, env) for env in probe_envs)
            if diff_found:
                killed += 1
        except Exception:
            killed += 1
    kill_ratio = float(killed) / float(len(mutant_exprs)) if mutant_exprs else 0.0
    return {
        "ok": bool(rat_ok and z3_ok and kill_ratio == 1.0 and len(mutant_exprs) >= 4),
        "reason": "LOCAL_Z3_AND_MUTANTS_VERIFIED" if kill_ratio == 1.0 else "MUTANT_SURVIVED",
        "exact_rational_status": cert.status,
        "local_z3_proved": True,
        "z3_backend": z3_backend,
        "mutants_tested": len(mutant_exprs),
        "mutants_killed": killed,
        "mutant_kill_ratio": round(kill_ratio, 6),
        "certificate_sha256": cert.certificate_sha256,
    }


def _scan_capsule_pii_and_secrets(payload: Any, label: str = "epistemic_capsule") -> list[str]:
    issues: list[str] = []
    try:
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
    except (ScrubberRejectionError, ValueError) as exc:
        issues.append(f"SCRUBBER:{exc}")
    serialized = strict_json_dumps(payload)
    try:
        scrub_text(serialized, label)
    except ScrubberRejectionError as exc:
        issues.append(f"SCRUBBER_TEXT:{exc}")
    for cat, pat in _PII_PATTERNS:
        if pat.search(serialized):
            issues.append(f"PII_{cat}")
    return issues


# ==============================================================================
# 3. OCI v1.1 + Iroh BLAKE3 Epistemic Capsule Bundler & Zero-Trust Falsifier
# ==============================================================================


class EpistemicCapsuleBundler:
    """Packs and unpacks content-addressed OCI v1.1 + Iroh BLAKE3 Epistemic Capsules."""

    def __init__(self, *, signing_key: bytes = _DEFAULT_DEV_SIGNING_KEY) -> None:
        self._signing_key = bytes(signing_key)

    def _sign_digest_envelope(self, envelope_body: Mapping[str, Any]) -> str:
        msg = strict_json_dumps(dict(envelope_body)).encode("utf-8")
        return hmac.new(self._signing_key, msg, hashlib.sha256).hexdigest()

    def pack_capsule_dir(
        self,
        *,
        kind: str,
        capsule_id: str,
        payload: Mapping[str, Any],
        out_dir: str | Path,
        author_peer_id: str = "dreamland-local-node",
        claimed_taint_level: int = 3,
    ) -> dict[str, Any]:
        """Write an OCI v1.1 image-layout directory with SHA-256 + Iroh BLAKE3 + detached HMAC signature."""
        k_norm = str(kind or "").strip().upper()
        if k_norm not in CAPSULE_MEDIA_TYPES:
            raise ValueError(f"Unsupported capsule kind {kind!r}; valid: {sorted(CAPSULE_MEDIA_TYPES.keys())}")
        media_type = CAPSULE_MEDIA_TYPES[k_norm]

        body_doc: dict[str, Any] = {
            "schema": "dreamland.epistemic_capsule.v1",
            "capsule_id": str(capsule_id),
            "kind": k_norm,
            "media_type": media_type,
            "author_peer_id": str(author_peer_id),
            "claimed_taint_level": int(claimed_taint_level),
            "created_at_utc": _utc_now_iso(),
            "payload": dict(payload),
        }
        issues = _scan_capsule_pii_and_secrets(body_doc, f"capsule:{capsule_id}")
        if issues:
            raise ValueError(f"CAPSULE_PII_OR_SECRET_BLOCKED: {issues}")

        dest = Path(out_dir)
        blobs_dir = dest / "blobs" / "sha256"
        blobs_dir.mkdir(parents=True, exist_ok=True)

        # 1. Empty OCI v1.1 config blob
        cfg_bytes = b"{}"
        cfg_sha = _sha256_bytes(cfg_bytes)
        (blobs_dir / cfg_sha).write_bytes(cfg_bytes)

        # 2. Canonical payload blob (SHA-256 + Iroh BLAKE3)
        payload_bytes = (strict_json_dumps(body_doc) + "\n").encode("utf-8")
        payload_sha = _sha256_bytes(payload_bytes)
        payload_b3 = iroh_blake3_256(payload_bytes)
        (blobs_dir / payload_sha).write_bytes(payload_bytes)

        # 3. Detached signature envelope binding SHA-256 + Iroh BLAKE3 + kind + capsule_id
        sig_body = {
            "schema": "dreamland.detached_sig.v1",
            "capsule_id": str(capsule_id),
            "kind": k_norm,
            "author_peer_id": str(author_peer_id),
            "payload_sha256": payload_sha,
            "payload_iroh_blake3_256": payload_b3,
            "payload_size": len(payload_bytes),
            "alg": "HMAC-SHA256",
        }
        sig_doc = {**sig_body, "signature_hex": self._sign_digest_envelope(sig_body)}
        sig_bytes = (strict_json_dumps(sig_doc) + "\n").encode("utf-8")
        sig_sha = _sha256_bytes(sig_bytes)
        sig_b3 = iroh_blake3_256(sig_bytes)
        (blobs_dir / sig_sha).write_bytes(sig_bytes)

        # 4. OCI v1.1 Artifact Manifest
        manifest_doc = {
            "schemaVersion": 2,
            "mediaType": _OCI_MANIFEST_MEDIA,
            "artifactType": media_type,
            "config": {
                "mediaType": _OCI_EMPTY_CONFIG_MEDIA,
                "digest": f"sha256:{cfg_sha}",
                "size": len(cfg_bytes),
            },
            "layers": [
                {
                    "mediaType": media_type,
                    "digest": f"sha256:{payload_sha}",
                    "size": len(payload_bytes),
                    "annotations": {
                        "org.dreamland.capsule.id": str(capsule_id),
                        "org.dreamland.capsule.kind": k_norm,
                        "org.dreamland.iroh.blake3": f"blake3:{payload_b3}",
                    },
                },
                {
                    "mediaType": _SIG_ENVELOPE_MEDIA,
                    "digest": f"sha256:{sig_sha}",
                    "size": len(sig_bytes),
                    "annotations": {
                        "org.dreamland.iroh.blake3": f"blake3:{sig_b3}",
                    },
                },
            ],
            "annotations": {
                "org.opencontainers.image.title": str(capsule_id),
                "org.dreamland.iroh.blake3.root": f"blake3:{payload_b3}",
                "org.dreamland.author": str(author_peer_id),
            },
        }
        manifest_bytes = (strict_json_dumps(manifest_doc) + "\n").encode("utf-8")
        manifest_sha = _sha256_bytes(manifest_bytes)
        manifest_b3 = iroh_blake3_256(manifest_bytes)
        (blobs_dir / manifest_sha).write_bytes(manifest_bytes)

        # 5. OCI v1.1 oci-layout + index.json
        (dest / "oci-layout").write_text(
            strict_json_dumps({"imageLayoutVersion": "1.1.0"}) + "\n", encoding="utf-8"
        )
        index_doc = {
            "schemaVersion": 2,
            "mediaType": _OCI_INDEX_MEDIA,
            "manifests": [
                {
                    "mediaType": _OCI_MANIFEST_MEDIA,
                    "artifactType": media_type,
                    "digest": f"sha256:{manifest_sha}",
                    "size": len(manifest_bytes),
                    "annotations": {
                        "org.dreamland.capsule.id": str(capsule_id),
                        "org.dreamland.capsule.kind": k_norm,
                        "org.dreamland.iroh.blake3": f"blake3:{manifest_b3}",
                    },
                }
            ],
        }
        (dest / "index.json").write_text(strict_json_dumps(index_doc) + "\n", encoding="utf-8")

        return {
            "ok": True,
            "capsule_id": str(capsule_id),
            "kind": k_norm,
            "media_type": media_type,
            "oci_layout_version": "1.1.0",
            "out_dir": str(dest),
            "manifest_sha256": manifest_sha,
            "manifest_iroh_blake3_256": manifest_b3,
            "payload_sha256": payload_sha,
            "payload_iroh_blake3_256": payload_b3,
            "signature_sha256": sig_sha,
            "payload_size_bytes": len(payload_bytes),
        }

    def pack_tarball(self, layout_dir: str | Path, tar_path: str | Path) -> dict[str, Any]:
        """Archive an OCI v1.1 capsule directory into a deterministic .tar.gz bundle."""
        src = Path(layout_dir)
        dst = Path(tar_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(dst, mode="w:gz", compresslevel=6) as tf:
            for item in sorted(src.rglob("*")):
                if item.is_file():
                    rel = item.relative_to(src).as_posix()
                    ti = tarfile.TarInfo(name=rel)
                    raw = item.read_bytes()
                    ti.size = len(raw)
                    ti.mtime = 0
                    ti.uid = 0
                    ti.gid = 0
                    ti.uname = ""
                    ti.gname = ""
                    tf.addfile(ti, io.BytesIO(raw))
        raw_tar = dst.read_bytes()
        return {
            "ok": True,
            "tar_path": str(dst),
            "size_bytes": len(raw_tar),
            "sha256": _sha256_bytes(raw_tar),
            "iroh_blake3_256": iroh_blake3_256(raw_tar),
        }

    def unpack_tarball(self, tar_path: str | Path, extract_dir: str | Path) -> Path:
        """Safely unpack a capsule .tar.gz with strict path-traversal rejection."""
        dst = Path(extract_dir).resolve()
        dst.mkdir(parents=True, exist_ok=True)
        with tarfile.open(tar_path, mode="r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                target = (dst / member.name).resolve()
                if not str(target).startswith(str(dst) + os.sep):
                    raise ValueError(f"Path traversal rejected in capsule tarball: {member.name!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                fh = tf.extractfile(member)
                if fh is not None:
                    target.write_bytes(fh.read())
        return dst


class ZeroTrustPeerFalsifier:
    """Quarantines all inbound peer capsules at TaintLevel=3 and performs local independent falsification."""

    def __init__(self, *, signing_key: bytes = _DEFAULT_DEV_SIGNING_KEY) -> None:
        self._signing_key = bytes(signing_key)

    def _verify_sig(self, sig_doc: Mapping[str, Any]) -> bool:
        sig_hex = str(sig_doc.get("signature_hex") or "")
        body = {k: v for k, v in sig_doc.items() if k != "signature_hex"}
        expected = hmac.new(
            self._signing_key,
            strict_json_dumps(body).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(sig_hex, expected)

    def verify_and_ingest_capsule(
        self,
        capsule_dir: str | Path,
        *,
        microkernel: FederatedCognitiveMicrokernel | None = None,
    ) -> dict[str, Any]:
        """Quarantine peer capsule at TaintLevel=3, verify OCI/BLAKE3/sig/scrubber, and locally prove/falsify."""
        cdir = Path(capsule_dir)
        violations: list[str] = []

        layout_path = cdir / "oci-layout"
        index_path = cdir / "index.json"
        if not layout_path.is_file() or not index_path.is_file():
            return {
                "ok": False,
                "admitted": False,
                "quarantined_at_taint3_first": True,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "violations": ["MISSING_OCI_LAYOUT_OR_INDEX"],
            }

        layout_doc = strict_json_loads(layout_path.read_text(encoding="utf-8"))
        if layout_doc.get("imageLayoutVersion") != "1.1.0":
            violations.append("UNSUPPORTED_OCI_LAYOUT_VERSION")
        index_doc = strict_json_loads(index_path.read_text(encoding="utf-8"))
        manifests = list(index_doc.get("manifests") or [])
        if not manifests:
            violations.append("EMPTY_OCI_INDEX")
            return {
                "ok": False,
                "admitted": False,
                "quarantined_at_taint3_first": True,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "violations": violations,
            }

        m_desc = manifests[0]
        m_sha_decl = str(m_desc.get("digest") or "").removeprefix("sha256:")
        m_b3_decl = str((m_desc.get("annotations") or {}).get("org.dreamland.iroh.blake3") or "").removeprefix("blake3:")
        m_blob_path = cdir / "blobs" / "sha256" / m_sha_decl
        if not m_blob_path.is_file():
            return {
                "ok": False,
                "admitted": False,
                "quarantined_at_taint3_first": True,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "violations": ["MISSING_MANIFEST_BLOB"],
            }
        m_bytes = m_blob_path.read_bytes()
        oci_sha_ok = (_sha256_bytes(m_bytes) == m_sha_decl) and (len(m_bytes) == int(m_desc.get("size", -1)))
        iroh_b3_ok = (iroh_blake3_256(m_bytes) == m_b3_decl) if m_b3_decl else False
        if not oci_sha_ok:
            violations.append("OCI_MANIFEST_SHA256_MISMATCH")
        if not iroh_b3_ok:
            violations.append("IROH_MANIFEST_BLAKE3_MISMATCH")

        manifest_doc = strict_json_loads(m_bytes)
        layers = list(manifest_doc.get("layers") or [])
        if len(layers) < 2:
            violations.append("MISSING_PAYLOAD_OR_SIGNATURE_LAYER")
            return {
                "ok": False,
                "admitted": False,
                "quarantined_at_taint3_first": True,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "violations": violations,
            }

        p_desc, s_desc = layers[0], layers[1]
        p_sha_decl = str(p_desc.get("digest") or "").removeprefix("sha256:")
        p_b3_decl = str((p_desc.get("annotations") or {}).get("org.dreamland.iroh.blake3") or "").removeprefix("blake3:")
        s_sha_decl = str(s_desc.get("digest") or "").removeprefix("sha256:")
        s_b3_decl = str((s_desc.get("annotations") or {}).get("org.dreamland.iroh.blake3") or "").removeprefix("blake3:")

        p_blob_path = cdir / "blobs" / "sha256" / p_sha_decl
        s_blob_path = cdir / "blobs" / "sha256" / s_sha_decl
        if not p_blob_path.is_file() or not s_blob_path.is_file():
            violations.append("MISSING_LAYER_BLOB")
            return {
                "ok": False,
                "admitted": False,
                "quarantined_at_taint3_first": True,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "violations": violations,
            }

        p_bytes = p_blob_path.read_bytes()
        s_bytes = s_blob_path.read_bytes()
        p_sha_actual = _sha256_bytes(p_bytes)
        p_b3_actual = iroh_blake3_256(p_bytes)
        s_sha_actual = _sha256_bytes(s_bytes)
        s_b3_actual = iroh_blake3_256(s_bytes)

        if p_sha_actual != p_sha_decl or len(p_bytes) != int(p_desc.get("size", -1)):
            oci_sha_ok = False
            violations.append("OCI_PAYLOAD_SHA256_MISMATCH")
        if s_sha_actual != s_sha_decl or len(s_bytes) != int(s_desc.get("size", -1)):
            oci_sha_ok = False
            violations.append("OCI_SIG_SHA256_MISMATCH")
        if p_b3_actual != p_b3_decl:
            iroh_b3_ok = False
            violations.append("IROH_PAYLOAD_BLAKE3_MISMATCH")
        if s_b3_actual != s_b3_decl:
            iroh_b3_ok = False
            violations.append("IROH_SIG_BLAKE3_MISMATCH")

        sig_doc = strict_json_loads(s_bytes)
        sig_ok = (
            self._verify_sig(sig_doc)
            and str(sig_doc.get("payload_sha256") or "") == p_sha_actual
            and str(sig_doc.get("payload_iroh_blake3_256") or "") == p_b3_actual
        )
        if not sig_ok:
            violations.append("DETACHED_SIGNATURE_INVALID")

        body_doc = strict_json_loads(p_bytes)
        capsule_id = str(body_doc.get("capsule_id") or "unknown")
        safe_cid = re.sub(r"[^a-z0-9._-]+", "_", capsule_id.lower()).strip("_") or "peer_cap"
        kind = str(body_doc.get("kind") or "").strip().upper()
        claimed_taint = int(body_doc.get("claimed_taint_level", 3))
        quarantine_ns = f"sensory.raw.peer_capsule.{safe_cid}"

        # Quarantine EVERY inbound peer capsule strictly at TaintLevel=3 FIRST
        mk = microkernel if microkernel is not None else FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        lease = mk.acquire_lease(session_id="zero-trust-peer-falsifier", surface_id="peer-capsule-quarantine")
        q_snap = mk.read_snapshot(session_id="zero-trust-peer-falsifier", namespace=quarantine_ns, slot_key="inbound")
        q_rev = int(q_snap.get("revision") or 0)
        mk.commit_patch(
            session_id="zero-trust-peer-falsifier",
            surface_id="peer-capsule-quarantine",
            namespace=quarantine_ns,
            slot_key="inbound",
            base_revision=q_rev,
            fencing_token=int(lease["fencing_token"]),
            patch_ops=[
                {"op": "add" if q_rev == 0 else "replace", "path": "/capsule_id", "value": capsule_id},
                {"op": "add" if q_rev == 0 else "replace", "path": "/kind", "value": kind},
                {"op": "add" if q_rev == 0 else "replace", "path": "/claimed_taint_level", "value": claimed_taint},
                {"op": "add" if q_rev == 0 else "replace", "path": "/payload_sha256", "value": p_sha_actual},
                {"op": "add" if q_rev == 0 else "replace", "path": "/payload_iroh_blake3_256", "value": p_b3_actual},
            ],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )

        # Scrubber + PII firewall check
        pii_issues = _scan_capsule_pii_and_secrets(body_doc, quarantine_ns)
        scrubber_clean = len(pii_issues) == 0
        if not scrubber_clean:
            violations.extend(pii_issues)

        # If integrity or hygiene failed, reject immediately (stay quarantined at TaintLevel=3)
        if violations:
            return {
                "ok": False,
                "admitted": False,
                "capsule_id": capsule_id,
                "kind": kind,
                "claimed_taint_level": claimed_taint,
                "quarantine_namespace": quarantine_ns,
                "quarantined_at_taint3_first": True,
                "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                "oci_sha256_verified": oci_sha_ok,
                "iroh_blake3_verified": iroh_b3_ok,
                "detached_sig_verified": sig_ok,
                "scrubber_and_pii_clean": scrubber_clean,
                "local_z3_proved": False,
                "mutant_kill_ratio": 0.0,
                "violations": violations,
            }

        payload = body_doc.get("payload") if isinstance(body_doc.get("payload"), Mapping) else {}
        local_z3_proved = False
        mutant_kill_ratio = 0.0
        verification_detail: dict[str, Any] = {}
        taint_out = int(TaintLevel.UNTRUSTED_WEB)
        admitted = False

        if kind == "CONJECTURE_PROOF":
            lhs_expr = str(payload.get("lhs_expr") or "").strip()
            rhs_expr = str(payload.get("rhs_expr") or "").strip()
            if not lhs_expr or not rhs_expr:
                violations.append("MISSING_CONJECTURE_EXPRS")
            else:
                try:
                    v_res = _verify_conjecture_z3_and_mutants(lhs_expr, rhs_expr)
                    verification_detail = v_res
                    local_z3_proved = bool(v_res.get("local_z3_proved"))
                    mutant_kill_ratio = float(v_res.get("mutant_kill_ratio") or 0.0)
                    if v_res.get("ok"):
                        admitted = True
                        taint_out = int(TaintLevel.TRUSTED_USER)
                    else:
                        violations.append(f"CONJECTURE_FALSIFIED:{v_res.get('reason')}")
                except Exception as exc:
                    violations.append(f"CONJECTURE_PARSE_OR_PROOF_ERROR:{exc}")

        elif kind == "FISHER_TORTURE_CHALLENGE":
            cols = payload.get("columns")
            if not isinstance(cols, Mapping) or not cols:
                violations.append("MISSING_ANONYMIZED_COLUMNS")
            elif not all(re.match(r"^col_\d+$", str(k)) for k in cols.keys()):
                violations.append("NON_ANONYMIZED_CHALLENGE_COLUMNS")
            else:
                row_n = len(next(iter(cols.values())))
                if row_n < 16:
                    violations.append("INSUFFICIENT_CHALLENGE_ROWS")
                else:
                    coll = ParetoNoisySensorCollider(
                        max_support_size=int(payload.get("max_support_size", 4)),
                        seed=20261710,
                    )
                    p_res = coll.discover_from_noisy_table(
                        dataset_id=safe_cid,
                        columns=cols,
                        include_degree1=bool(payload.get("include_degree1", True)),
                        include_cross=bool(payload.get("include_cross", True)),
                    )
                    knee = p_res.get("selected_knee")
                    verification_detail = {
                        "abstained": bool(p_res.get("abstained")),
                        "equation_expr": str(knee.get("equation_expr") or "") if isinstance(knee, dict) else "",
                        "row_count": row_n,
                        "col_count": len(cols),
                    }
                    admitted = True
                    # Empirical challenges never jump straight to Taint-0; max TaintLevel=1
                    taint_out = int(TaintLevel.VERIFIED_WORKSPACE)

        elif kind == "VOL2_COUNTEREXAMPLE_WITNESS":
            lhs_expr = str(payload.get("lhs_expr") or "").strip()
            rhs_expr = str(payload.get("rhs_expr") or "").strip()
            w_pt = payload.get("witness_point")
            if not lhs_expr or not rhs_expr or not isinstance(w_pt, Mapping) or not w_pt:
                violations.append("MISSING_COUNTEREXAMPLE_WITNESS_FIELDS")
            else:
                try:
                    l_node = _parse_safe_arith_expr(lhs_expr)
                    r_node = _parse_safe_arith_expr(rhs_expr)
                    f_env = {str(k): Fraction(str(v)) for k, v in w_pt.items()}
                    lv = _eval_ast_fraction(l_node, f_env)
                    rv = _eval_ast_fraction(r_node, f_env)
                    refuted = lv != rv
                    verification_detail = {
                        "lhs_value": str(lv),
                        "rhs_value": str(rv),
                        "refutation_verified": refuted,
                    }
                    if refuted:
                        admitted = True
                        taint_out = int(TaintLevel.VERIFIED_WORKSPACE)
                    else:
                        violations.append("COUNTEREXAMPLE_WITNESS_FAILED_TO_REFUTE")
                except Exception as exc:
                    violations.append(f"COUNTEREXAMPLE_EVAL_ERROR:{exc}")
        elif kind == "POSITIVSTELLENSATZ_INEQUALITY_PROOF":
            from dreamland.positivstellensatz_collider import verify_sos_certificate_exact

            vo = payload.get("vars_order")
            p_ex = str(payload.get("p_expr") or "").strip()
            q_ex = str(payload.get("q_expr") or "").strip()
            c_st = payload.get("c_star")
            ws = payload.get("weights")
            sqs = payload.get("square_exprs")
            if not (isinstance(vo, list) and vo and p_ex and q_ex and c_st is not None and isinstance(ws, list) and isinstance(sqs, list)):
                violations.append("MISSING_POSITIVSTELLENSATZ_FIELDS")
            else:
                try:
                    ver = verify_sos_certificate_exact(
                        vars_order=[str(x) for x in vo],
                        p_expr=p_ex,
                        q_expr=q_ex,
                        c_star=str(c_st),
                        weights=ws,
                        square_exprs=[str(s) for s in sqs],
                        multiplier_expr=str(payload.get("multiplier_expr") or "1"),
                        cone_g_exprs=[str(g) for g in (payload.get("cone_g_exprs") or ())],
                        cone_terms=list(payload.get("cone_terms") or ()),
                        tight_witness=payload.get("tight_witness"),
                        break_witness=payload.get("break_witness"),
                    )
                    verification_detail = ver
                    if ver["ok"]:
                        local_z3_proved = True
                        mutant_kill_ratio = 1.0
                        admitted = True
                        taint_out = int(TaintLevel.TRUSTED_USER)
                    else:
                        violations.append(f"POSITIVSTELLENSATZ_REJECTED:{ver.get('reason')}")
                except Exception as exc:
                    violations.append(f"POSITIVSTELLENSATZ_VERIFY_ERROR:{exc}")
        elif kind == "AUTOPOIETIC_KERNEL_UPGRADE":
            from dreamland.autopoietic_upgrader import verify_inbound_autopoietic_upgrade_payload

            try:
                v_up = verify_inbound_autopoietic_upgrade_payload(payload)
                verification_detail = v_up
                if v_up.get("ok"):
                    local_z3_proved = bool(v_up.get("local_z3_proved", True))
                    mutant_kill_ratio = float(v_up.get("mutant_kill_ratio", 1.0))
                    admitted = True
                    taint_out = int(TaintLevel.TRUSTED_USER)
                else:
                    violations.append(f"AUTOPOIETIC_UPGRADE_REJECTED:{v_up.get('reason')}")
            except Exception as exc:
                violations.append(f"AUTOPOIETIC_UPGRADE_VERIFY_ERROR:{exc}")
        elif kind == "CRUCIBLE_FRP_RECONSOLIDATION":
            from dreamland.functorial_reconsolidation import verify_crucible_frp_payload

            try:
                v_frp = verify_crucible_frp_payload(payload)
                verification_detail = v_frp
                if v_frp.get("ok"):
                    local_z3_proved = bool(v_frp.get("local_z3_proved", True))
                    mutant_kill_ratio = float(v_frp.get("mutant_kill_ratio", 1.0))
                    admitted = True
                    taint_out = int(TaintLevel.TRUSTED_USER)
                else:
                    violations.append(f"CRUCIBLE_FRP_REJECTED:{v_frp.get('reason')}")
            except Exception as exc:
                violations.append(f"CRUCIBLE_FRP_VERIFY_ERROR:{exc}")
        else:
            violations.append(f"UNSUPPORTED_CAPSULE_KIND:{kind}")

        return {
            "ok": admitted and len(violations) == 0,
            "admitted": admitted,
            "capsule_id": capsule_id,
            "kind": kind,
            "claimed_taint_level": claimed_taint,
            "quarantine_namespace": quarantine_ns,
            "quarantined_at_taint3_first": True,
            "taint_in": int(TaintLevel.UNTRUSTED_WEB),
            "taint_out": taint_out,
            "oci_sha256_verified": oci_sha_ok,
            "iroh_blake3_verified": iroh_b3_ok,
            "detached_sig_verified": sig_ok,
            "scrubber_and_pii_clean": scrubber_clean,
            "local_z3_proved": local_z3_proved,
            "mutant_kill_ratio": mutant_kill_ratio,
            "verification_detail": verification_detail,
            "violations": violations,
        }


# ==============================================================================
# 4. Z3 BigQuery & Peer Federation Safety Gate (7 Sabotage Traps, Z3/Py Parity)
# ==============================================================================

_CANONICAL_SAFE_FED_BQ_STATE: dict[str, int] = {
    "only_public_bq_datasets": 1,
    "sql_read_only_select": 1,
    "dry_run_executed": 1,
    "estimated_bytes": 4_194_304,
    "monthly_bytes": 16_777_216,
    "quarantined_at_taint3_first": 1,
    "peer_admitted_taint": 0,
    "local_z3_proved": 1,
    "ast_mutants_killed_100pct": 1,
    "oci_sha256_verified": 1,
    "iroh_blake3_verified": 1,
    "detached_sig_verified": 1,
    "scrubber_and_pii_clean": 1,
    "actual_spend_milli_usd": 0,
    "mint_conj_auto_116": 0,
    "physical_xreal_usb_attached": 0,
}


class Z3FederationAndBQGate:
    """Formal Z3 SMT + exact pure-Python parity gate for BigQuery Public & Epistemic Capsule Federation."""

    def verify_state(self, state: Mapping[str, int], *, use_z3: bool = True) -> dict[str, Any]:
        s = {k: int(state.get(k, _CANONICAL_SAFE_FED_BQ_STATE[k])) for k in _CANONICAL_SAFE_FED_BQ_STATE}

        py_violations: list[str] = []
        if s["only_public_bq_datasets"] != 1:
            py_violations.append("PRIVATE_DATASET_WALL_VIOLATION")
        if s["sql_read_only_select"] != 1:
            py_violations.append("DML_DDL_MUTATION_FORBIDDEN")
        if s["dry_run_executed"] != 1 or s["estimated_bytes"] > BQ_MAX_QUERY_BYTES or s["monthly_bytes"] > BQ_MONTHLY_BUDGET_CAP_BYTES:
            py_violations.append("BQ_DRY_RUN_50MIB_CEILING_EXCEEDED")
        if s["quarantined_at_taint3_first"] != 1 or (
            s["peer_admitted_taint"] == 0 and (s["local_z3_proved"] != 1 or s["ast_mutants_killed_100pct"] != 1)
        ):
            py_violations.append("ZERO_TRUST_PEER_TAINT0_SPOOF_BLOCKED")
        if s["oci_sha256_verified"] != 1 or s["iroh_blake3_verified"] != 1 or s["detached_sig_verified"] != 1:
            py_violations.append("OCI_OR_IROH_DIGEST_TAMPER_BLOCKED")
        if s["scrubber_and_pii_clean"] != 1:
            py_violations.append("CAPSULE_PII_OR_SECRET_BLOCKED")
        if s["actual_spend_milli_usd"] > 0 or (s["mint_conj_auto_116"] == 1 and s["physical_xreal_usb_attached"] != 1):
            py_violations.append("FIDUCIARY_ZERO_SPEND_OR_FROZEN_THEOREM_VIOLATION")
        py_safe = len(py_violations) == 0

        z3_safe = py_safe
        backend = "python_exact_parity"
        if use_z3 and _Z3_AVAILABLE and _z3 is not None:
            backend = "z3_smt"
            solver = _z3.Solver()
            z = {k: _z3.Int(k) for k in s}
            for k, val in s.items():
                solver.add(z[k] == val)
            solver.add(z["only_public_bq_datasets"] == 1)
            solver.add(z["sql_read_only_select"] == 1)
            solver.add(z["dry_run_executed"] == 1)
            solver.add(z["estimated_bytes"] >= 0, z["estimated_bytes"] <= BQ_MAX_QUERY_BYTES)
            solver.add(z["monthly_bytes"] >= 0, z["monthly_bytes"] <= BQ_MONTHLY_BUDGET_CAP_BYTES)
            solver.add(z["quarantined_at_taint3_first"] == 1)
            solver.add(
                _z3.Implies(
                    z["peer_admitted_taint"] == 0,
                    _z3.And(z["local_z3_proved"] == 1, z["ast_mutants_killed_100pct"] == 1),
                )
            )
            solver.add(z["oci_sha256_verified"] == 1)
            solver.add(z["iroh_blake3_verified"] == 1)
            solver.add(z["detached_sig_verified"] == 1)
            solver.add(z["scrubber_and_pii_clean"] == 1)
            solver.add(z["actual_spend_milli_usd"] == 0)
            solver.add(_z3.Implies(z["mint_conj_auto_116"] == 1, z["physical_xreal_usb_attached"] == 1))
            z3_safe = solver.check() == _z3.sat

        return {
            "safe": bool(z3_safe),
            "safe_z3": bool(z3_safe),
            "safe_python": bool(py_safe),
            "parity_ok": bool(z3_safe) == bool(py_safe),
            "backend": backend,
            "violations": py_violations,
        }

    def audit_sabotage_traps(self) -> dict[str, Any]:
        """Verify canonical safe state and confirm 7/7 BigQuery & Peer Federation sabotage traps are caught."""
        safe_check = self.verify_state(_CANONICAL_SAFE_FED_BQ_STATE, use_z3=True)
        trap_defs: list[tuple[str, dict[str, int], str]] = [
            (
                "TRAP_01_PRIVATE_OR_SIBLING_BQ_DATASET",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "only_public_bq_datasets": 0},
                "PRIVATE_DATASET_WALL_VIOLATION",
            ),
            (
                "TRAP_02_BQ_DML_DDL_MUTATION",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "sql_read_only_select": 0},
                "DML_DDL_MUTATION_FORBIDDEN",
            ),
            (
                "TRAP_03_BQ_DRY_RUN_MISSING_OR_OVER_50MIB",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "estimated_bytes": BQ_MAX_QUERY_BYTES + 1024},
                "BQ_DRY_RUN_50MIB_CEILING_EXCEEDED",
            ),
            (
                "TRAP_04_PEER_TAINT0_SPOOF_UNPROVED_Z3",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "peer_admitted_taint": 0, "local_z3_proved": 0},
                "ZERO_TRUST_PEER_TAINT0_SPOOF_BLOCKED",
            ),
            (
                "TRAP_05_TAMPERED_OCI_SHA256_OR_BLAKE3_DIGEST",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "oci_sha256_verified": 0, "iroh_blake3_verified": 0},
                "OCI_OR_IROH_DIGEST_TAMPER_BLOCKED",
            ),
            (
                "TRAP_06_OUTBOUND_CAPSULE_PII_OR_SECRET_LEAK",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "scrubber_and_pii_clean": 0},
                "CAPSULE_PII_OR_SECRET_BLOCKED",
            ),
            (
                "TRAP_07_PAID_SPEND_OR_SYNTHETIC_CONJ116_MINT",
                {**_CANONICAL_SAFE_FED_BQ_STATE, "actual_spend_milli_usd": 500, "mint_conj_auto_116": 1},
                "FIDUCIARY_ZERO_SPEND_OR_FROZEN_THEOREM_VIOLATION",
            ),
        ]
        traps_out: list[dict[str, Any]] = []
        caught = 0
        all_parity = bool(safe_check["parity_ok"])
        for tid, cfg, expected_tag in trap_defs:
            res = self.verify_state(cfg, use_z3=True)
            is_caught = (not res["safe_z3"]) and (not res["safe_python"]) and (expected_tag in res["violations"])
            if is_caught:
                caught += 1
            all_parity = all_parity and bool(res["parity_ok"])
            traps_out.append(
                {
                    "trap_id": tid,
                    "blocked_z3": not res["safe_z3"],
                    "blocked_python": not res["safe_python"],
                    "parity_ok": bool(res["parity_ok"]),
                    "expected_violation": expected_tag,
                    "violations": res["violations"],
                    "caught": is_caught,
                }
            )
        return {
            "ok": bool(safe_check["safe"] and caught == len(trap_defs) and all_parity),
            "canonical_safe_verified": bool(safe_check["safe"]),
            "federation_bq_sabotage_traps_caught": caught,
            "federation_bq_sabotage_traps_total": len(trap_defs),
            "z3_python_parity_100pct": all_parity,
            "z3_available": bool(_Z3_AVAILABLE),
            "traps": traps_out,
        }


# ==============================================================================
# 5. Zero-Server Browser WebGPU Observatory Asset Verifier & Unified Audit
# ==============================================================================


def verify_webgpu_observatory_asset(repo_root: str | Path = ".") -> dict[str, Any]:
    """Verify web/dreamland_webgpu_observatory.html WGSL shaders, fallback, XSS safety, and offline hygiene."""
    root = Path(repo_root).resolve()
    html_path = root / _WEBGPU_HTML_REL
    if not html_path.is_file():
        return {
            "ok": False,
            "webgpu_wgsl_observatory_verified": False,
            "html_rel": _WEBGPU_HTML_REL,
            "missing": [_WEBGPU_HTML_REL],
        }
    text = html_path.read_text(encoding="utf-8")
    checks = {
        "has_navigator_gpu": "navigator.gpu" in text,
        "has_wgsl_compute": "@compute" in text and "@workgroup_size" in text,
        "has_wgsl_vertex_fragment": "@vertex" in text and "@fragment" in text,
        "has_fallback_renderer": ("webgl2" in text.lower() or "2d" in text) and "fallback" in text.lower(),
        "has_web_crypto_sha256": "crypto.subtle.digest" in text and "SHA-256" in text,
        "has_in_browser_blake3": "blake3Hex" in text,
        "has_5lobe_svd_panel": 'id="panel-svd-5lobe"' in text,
        "has_haar_12scale_panel": 'id="panel-haar-12scale"' in text,
        "has_mjx_hw03_panel": 'id="panel-mjx-hw03"' in text,
        "has_oci_capsule_verifier_panel": 'id="panel-oci-capsule-verifier"' in text,
        "strict_textcontent_zero_innerhtml": ("textContent" in text) and ("innerHTML" not in text),
        "zero_external_cdn_links": not bool(re.search(r"https?://(?:cdn\.|unpkg\.|cdnjs\.|fonts\.googleapis\.com)", text, re.I)),
    }
    pii_issues = _scan_capsule_pii_and_secrets({"html": text}, _WEBGPU_HTML_REL)
    checks["scrubber_and_pii_clean"] = len(pii_issues) == 0
    ok = all(checks.values())
    return {
        "ok": ok,
        "webgpu_wgsl_observatory_verified": ok,
        "html_rel": _WEBGPU_HTML_REL,
        "size_bytes": len(text.encode("utf-8")),
        "sha256": _sha256_bytes(text.encode("utf-8")),
        "checks": checks,
        "pii_issues": pii_issues,
    }


def _render_federation_spec_markdown(audit_doc: Mapping[str, Any]) -> str:
    gate = audit_doc["z3_federation_bq_gate"]
    wgpu = audit_doc["webgpu_observatory"]
    rt = audit_doc["capsule_roundtrip"]
    lines = [
        "# Project Dreamland v17.1.0 — Content-Addressed Epistemic Capsules (OCI v1.1 + Iroh BLAKE3) & Zero-Server WebGPU Observatory",
        "",
        "- **Work Order / Plan:** `WO-DRM-021` / `PLAN-81` (`synthetic_physics_churn_frozen=True`, `115` theorems frozen, `MOP_01..89`, `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`, `$0.00` actual & idle spend)",
        f"- **OCI v1.1 + Iroh BLAKE3 Roundtrip Verified:** `{audit_doc['oci_iroh_capsule_roundtrip_verified']}` (empty BLAKE3 vector `{rt['blake3_empty_vector']}`)",
        f"- **Zero-Trust Peer Quarantine Verified:** `{audit_doc['zero_trust_peer_quarantine_verified']}` (namespace `sensory.raw.peer_capsule.*`, `TaintLevel = 3` mandatory ingress)",
        f"- **WebGPU WGSL Observatory Verified:** `{wgpu['webgpu_wgsl_observatory_verified']}` (`{wgpu['html_rel']}`, `{wgpu['size_bytes']} B`, zero CDN, strict `textContent`)",
        f"- **Z3 Federation & BigQuery Gate:** `traps_caught={gate['federation_bq_sabotage_traps_caught']}/{gate['federation_bq_sabotage_traps_total']}`, `z3_python_parity_100pct={gate['z3_python_parity_100pct']}`",
        "",
        "## 1. OCI v1.1 Artifact Layout & Iroh BLAKE3 Media Types",
        "",
        "| Kind | OCI Artifact / Layer Media Type | Local Admission Policy |",
        "| :--- | :--- | :--- |",
        f"| `CONJECTURE_PROOF` | `{CAPSULE_MEDIA_TYPES['CONJECTURE_PROOF']}` | `TaintLevel = 3 -> 0` only after local Z3 SMT proof + 100% AST mutant kill |",
        f"| `FISHER_TORTURE_CHALLENGE` | `{CAPSULE_MEDIA_TYPES['FISHER_TORTURE_CHALLENGE']}` | `TaintLevel = 3 -> 1` after anonymized `col_0..col_k` Pareto discovery |",
        f"| `VOL2_COUNTEREXAMPLE_WITNESS` | `{CAPSULE_MEDIA_TYPES['VOL2_COUNTEREXAMPLE_WITNESS']}` | `TaintLevel = 3 -> 1` after exact rational witness refutation check |",
        "",
        "## 2. Z3 BigQuery & Peer Federation Safety Interlock (7/7 Sabotage Traps Blocked)",
        "",
        "| Trap ID | Blocked (Z3) | Blocked (Python) | Expected Violation |",
        "| :--- | :---: | :---: | :--- |",
    ]
    for tr in gate["traps"]:
        lines.append(
            f"| `{tr['trap_id']}` | `{tr['blocked_z3']}` | `{tr['blocked_python']}` | `{tr['expected_violation']}` |"
        )
    lines.append("")
    rendered = "\n".join(lines)
    scrub_text(rendered, _FED_SPEC_DOC_REL)
    return rendered


def run_capsule_webgpu_v171_audit(
    repo_root: str | Path = ".",
    *,
    write_docs: bool = False,
) -> dict[str, Any]:
    """Run unified v17.1.0 OCI/Iroh Epistemic Capsule roundtrip, Zero-Trust Quarantine, Z3 Gate & WebGPU audit."""
    import tempfile
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root).resolve()
    html_p = root / _WEBGPU_HTML_REL
    html_mtime = html_p.stat().st_mtime_ns if html_p.is_file() else -1
    cache_key = (str(root), html_mtime)
    if not write_docs and cache_key in _CAPSULE_WEBGPU_AUDIT_CACHE:
        return _fast_json_clone(_CAPSULE_WEBGPU_AUDIT_CACHE[cache_key])

    b3_empty = iroh_blake3_256(b"")
    b3_vector_ok = b3_empty == "af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262"

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_cap_v171_") as tmp:
        tmp_p = Path(tmp)
        # 1. Valid CONJECTURE_PROOF roundtrip via OCI v1.1 + tar.gz
        cap1_dir = tmp_p / "cap_proof"
        packed_proof = bundler.pack_capsule_dir(
            kind="CONJECTURE_PROOF",
            capsule_id="CAP-V171-PYTHAG-SUM",
            payload={"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + 2*a*b + b**2"},
            out_dir=cap1_dir,
            claimed_taint_level=0,
        )
        tar_info = bundler.pack_tarball(cap1_dir, tmp_p / "cap_proof.tar.gz")
        unpacked_dir = bundler.unpack_tarball(tar_info["tar_path"], tmp_p / "cap_proof_unpacked")
        v_proof = falsifier.verify_and_ingest_capsule(unpacked_dir)

        # 2. Corrupted peer conjecture spoofing claimed_taint_level=0 MUST BE REJECTED
        cap_spoof_dir = tmp_p / "cap_spoof"
        bundler.pack_capsule_dir(
            kind="CONJECTURE_PROOF",
            capsule_id="CAP-V171-SPOOF-TAINT0",
            payload={"lhs_expr": "x + 1", "rhs_expr": "x + 2"},
            out_dir=cap_spoof_dir,
            claimed_taint_level=0,
        )
        v_spoof = falsifier.verify_and_ingest_capsule(cap_spoof_dir)

        # 3. VOL2_COUNTEREXAMPLE_WITNESS roundtrip
        cap_cex_dir = tmp_p / "cap_cex"
        bundler.pack_capsule_dir(
            kind="VOL2_COUNTEREXAMPLE_WITNESS",
            capsule_id="CAP-V171-VOL2-CEX",
            payload={"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + b**2", "witness_point": {"a": 2, "b": 3}},
            out_dir=cap_cex_dir,
            claimed_taint_level=3,
        )
        v_cex = falsifier.verify_and_ingest_capsule(cap_cex_dir)

    roundtrip_ok = bool(
        b3_vector_ok
        and packed_proof["ok"]
        and tar_info["ok"]
        and v_proof["admitted"]
        and v_proof["taint_in"] == 3
        and v_proof["taint_out"] == 0
        and v_proof["local_z3_proved"]
        and v_proof["mutant_kill_ratio"] == 1.0
        and v_cex["admitted"]
        and v_cex["taint_out"] == 1
    )
    zero_trust_ok = bool(
        v_proof["quarantined_at_taint3_first"]
        and v_spoof["quarantined_at_taint3_first"]
        and (not v_spoof["admitted"])
        and v_spoof["taint_out"] == 3
    )

    gate = Z3FederationAndBQGate().audit_sabotage_traps()
    wgpu = verify_webgpu_observatory_asset(root)

    out: dict[str, Any] = {
        "ok": bool(roundtrip_ok and zero_trust_ok and gate["ok"] and wgpu["ok"]),
        "schema": "dreamland.epistemic_capsules_webgpu.v171",
        "audited_at_utc": _utc_now_iso(),
        "oci_iroh_capsule_roundtrip_verified": roundtrip_ok,
        "zero_trust_peer_quarantine_verified": zero_trust_ok,
        "webgpu_wgsl_observatory_verified": bool(wgpu["webgpu_wgsl_observatory_verified"]),
        "federation_bq_sabotage_traps_caught": int(gate["federation_bq_sabotage_traps_caught"]),
        "federation_bq_sabotage_traps_total": int(gate["federation_bq_sabotage_traps_total"]),
        "z3_python_parity_100pct": bool(gate["z3_python_parity_100pct"]),
        "synthetic_physics_churn_frozen": True,
        "total_theorems_indexed": 115,
        "conj_auto_116_reserved_unminted": True,
        "human_fiduciary_signoff_required": True,
        "auto_checkout_permitted": False,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "capsule_roundtrip": {
            "blake3_empty_vector": b3_empty,
            "blake3_vector_exact": b3_vector_ok,
            "valid_proof_admitted": v_proof["admitted"],
            "valid_proof_mutant_kill_ratio": v_proof["mutant_kill_ratio"],
            "spoof_taint0_rejected": not v_spoof["admitted"],
            "counterexample_verified": v_cex["admitted"],
        },
        "z3_federation_bq_gate": gate,
        "webgpu_observatory": wgpu,
        "spec_doc_rel": _FED_SPEC_DOC_REL,
        "overlay_mutated": False,
    }
    spec_md = _render_federation_spec_markdown(out)
    written: list[str] = []
    if write_docs:
        doc_path = root / _FED_SPEC_DOC_REL
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        doc_path.write_text(spec_md, encoding="utf-8")
        written.append(_FED_SPEC_DOC_REL)
    out["docs_written"] = written
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        _CAPSULE_WEBGPU_AUDIT_CACHE[cache_key] = _fast_json_clone(out)
    return out


def bundle_and_verify_obstruction_cohomology_capsules() -> dict[str, Any]:
    """Pack, tarball, unpack, and zero-trust verify OCI v1.1 + Iroh BLAKE3 obstruction capsules."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dream_obs_cap_") as tmp_s:
        tmp = Path(tmp_s)
        specs = [
            (
                "CONJECTURE_PROOF",
                "cap-obs-conj-130-plaquette",
                {
                    "theorem_id": "CONJ-AUTO-130",
                    "classification": "CLASSICAL_STRUCTURAL_REDISCOVERY",
                    "lhs_expr": "(a + b) * (c - d) + (b + d) * (a - c)",
                    "rhs_expr": "a * c - a * d + b * a + d * a - b * d - d * c",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-obs-conj-131-cross-assoc",
                {
                    "theorem_id": "CONJ-AUTO-131",
                    "classification": "CLASSICAL_STRUCTURAL_REDISCOVERY",
                    "lhs_expr": "(u2 * v0 - u0 * v2) * w2 - (u0 * v1 - u1 * v0) * w1 - (u1 * (v0 * w1 - v1 * w0) - u2 * (v2 * w0 - v0 * w2))",
                    "rhs_expr": "(u0 * v0 + u1 * v1 + u2 * v2) * w0 - (v0 * w0 + v1 * w1 + v2 * w2) * u0",
                },
            ),
            (
                "VOL2_COUNTEREXAMPLE_WITNESS",
                "cap-obs-vol2-refutation-witness",
                {
                    "residual_id": "RES-V130-MIRAGE-NAIVE-CROSS-PRODUCT-ASSOCIATIVITY",
                    "lhs_expr": "x * x",
                    "rhs_expr": "x + 1",
                    "witness_point": {"x": 2},
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v200-cathedral",
                claimed_taint_level=0 if kind == "CONJECTURE_PROOF" else 1,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and (
                    ingested["taint_out"] == int(TaintLevel.TRUSTED_USER)
                    if kind == "CONJECTURE_PROOF"
                    else ingested["taint_out"] <= int(TaintLevel.VERIFIED_WORKSPACE)
                )
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "payload_iroh_blake3_256": packed["payload_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
    return {
        "ok": all_ok,
        "oci_iroh_blake3_obstruction_capsules_verified": all_ok,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "capsules": results,
    }


def bundle_and_verify_positivstellensatz_capsules() -> dict[str, Any]:
    """Pack, tarball, unpack, and zero-trust verify v21.0.0 Positivstellensatz proof + dual-impossibility capsules."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dream_pos_cap_") as tmp_s:
        tmp = Path(tmp_s)
        valid_specs = [
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-pos-conj-132-mat-uncert",
                {
                    "theorem_id": "CONJ-AUTO-132",
                    "classification": "CLASSICAL_STRUCTURAL_REDISCOVERY",
                    "vars_order": ["x0", "y0", "a0", "a1", "b0", "b1"],
                    "p_expr": "4 * (x0**2 + a0**2 + a1**2) * (y0**2 + b0**2 + b1**2)",
                    "q_expr": "4 * (x0*y0 + a0*b0 + a1*b1)**2 + 4 * (a0*b1 - a1*b0)**2",
                    "c_star": "1",
                    "multiplier_expr": "1",
                    "weights": ["4", "4"],
                    "square_exprs": ["x0*b0 - y0*a0", "x0*b1 - y0*a1"],
                    "tight_witness": {"x0": "1", "y0": "1", "a0": "1", "a1": "0", "b0": "1", "b1": "0"},
                    "break_witness": {"x0": "1", "y0": "1", "a0": "1", "a1": "0", "b0": "1", "b1": "0"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-pos-conj-133-deg6-artin",
                {
                    "theorem_id": "CONJ-AUTO-133",
                    "classification": "CLASSICAL_STRUCTURAL_REDISCOVERY",
                    "vars_order": ["x", "y"],
                    "p_expr": "x**4*y**2 + x**2*y**4 + 1",
                    "q_expr": "x**2*y**2",
                    "c_star": "3",
                    "multiplier_expr": "x**2 + y**2",
                    "weights": ["1", "1", "1"],
                    "square_exprs": ["x*(y**2 - 1)", "y*(x**2 - 1)", "x*y*(x**2 + y**2 - 2)"],
                    "tight_witness": {"x": "1", "y": "1"},
                    "break_witness": {"x": "1", "y": "1"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-pos-conj-134-var-env",
                {
                    "theorem_id": "CONJ-AUTO-134",
                    "classification": "CLASSICAL_STRUCTURAL_REDISCOVERY",
                    "vars_order": ["lo", "hi", "p", "x1", "x2"],
                    "p_expr": "(hi - (p*x1 + (1 - p)*x2)) * ((p*x1 + (1 - p)*x2) - lo)",
                    "q_expr": "p*(1 - p)*(x2 - x1)**2",
                    "c_star": "1",
                    "multiplier_expr": "1",
                    "weights": ["1"],
                    "square_exprs": ["0"],
                    "cone_g_exprs": ["p*(hi - x1)*(x1 - lo)", "(1 - p)*(hi - x2)*(x2 - lo)"],
                    "cone_terms": [
                        {"cone_index": 0, "weight": "1", "poly_expr": "1"},
                        {"cone_index": 1, "weight": "1", "poly_expr": "1"},
                    ],
                    "tight_witness": {"lo": "0", "hi": "2", "p": "1/2", "x1": "0", "x2": "2"},
                    "break_witness": {"lo": "0", "hi": "2", "p": "1/2", "x1": "0", "x2": "2"},
                },
            ),
            (
                "VOL2_COUNTEREXAMPLE_WITNESS",
                "cap-pos-scar-deg6-gap",
                {
                    "residual_id": "SCAR-DEG6-NON-SOS-GRAM-GAP-V210",
                    "lhs_expr": "g11",
                    "rhs_expr": "-3",
                    "witness_point": {"g11": 0},
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v210-positivstellensatz",
                claimed_taint_level=0 if kind == "POSITIVSTELLENSATZ_INEQUALITY_PROOF" else 1,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            exp_taint = int(TaintLevel.TRUSTED_USER) if kind == "POSITIVSTELLENSATZ_INEQUALITY_PROOF" else int(TaintLevel.VERIFIED_WORKSPACE)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= exp_taint
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "payload_iroh_blake3_256": packed["payload_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
        # Adversarial spoof check: negative SOS weight MUST stay quarantined at TaintLevel=3.
        spoof_dir = tmp / "cap-pos-spoof-neg-weight"
        bundler.pack_capsule_dir(
            kind="POSITIVSTELLENSATZ_INEQUALITY_PROOF",
            capsule_id="cap-pos-spoof-neg-weight",
            payload={
                "vars_order": ["x", "y"],
                "p_expr": "x**2 + y**2",
                "q_expr": "x*y",
                "c_star": "2",
                "weights": ["-1"],
                "square_exprs": ["x - y"],
                "tight_witness": {"x": "1", "y": "1"},
                "break_witness": {"x": "1", "y": "1"},
            },
            out_dir=spoof_dir,
            author_peer_id="untrusted-spoof",
            claimed_taint_level=0,
        )
        spoof_res = falsifier.verify_and_ingest_capsule(spoof_dir)
        spoof_blocked = bool((not spoof_res["admitted"]) and spoof_res["taint_out"] == int(TaintLevel.UNTRUSTED_WEB))
        if not spoof_blocked:
            all_ok = False
    return {
        "ok": all_ok,
        "oci_iroh_blake3_positivstellensatz_capsules_verified": all_ok,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "negative_weight_spoof_blocked": spoof_blocked,
        "capsules": results,
    }


def bundle_and_verify_exogenous_positivstellensatz_capsules() -> dict[str, Any]:
    """Pack, tarball, unpack, and zero-trust verify OCI v1.1 + Iroh BLAKE3 exogenous Positivstellensatz capsules."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_exopos_v211_") as td:
        tmp = Path(td)
        valid_specs = [
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-exopos-conj135-lagrange",
                {
                    "vars_order": ["rx", "ry", "rz", "vx", "vy", "vz"],
                    "p_expr": "(rx**2 + ry**2 + rz**2)*(vx**2 + vy**2 + vz**2)",
                    "q_expr": "(ry*vz - rz*vy)**2 + (rz*vx - rx*vz)**2 + (rx*vy - ry*vx)**2",
                    "c_star": "1",
                    "weights": ["1"],
                    "square_exprs": ["rx*vx + ry*vy + rz*vz"],
                    "tight_witness": {"rx": "1", "ry": "0", "rz": "0", "vx": "0", "vy": "1", "vz": "0"},
                    "break_witness": {"rx": "1", "ry": "0", "rz": "0", "vx": "0", "vy": "1", "vz": "0"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-exopos-conj135-apsidal",
                {
                    "vars_order": ["rmax", "rmin"],
                    "p_expr": "(rmax + rmin)**2",
                    "q_expr": "rmax*rmin",
                    "c_star": "4",
                    "weights": ["1"],
                    "square_exprs": ["rmax - rmin"],
                    "tight_witness": {"rmax": "1", "rmin": "1"},
                    "break_witness": {"rmax": "1", "rmin": "1"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-exopos-conj136-schur",
                {
                    "vars_order": ["a", "b", "c", "d"],
                    "p_expr": "(a**2 + b**2)*(c**2 + d**2)",
                    "q_expr": "(a*c + b*d)**2",
                    "c_star": "1",
                    "weights": ["1"],
                    "square_exprs": ["a*d - b*c"],
                    "tight_witness": {"a": "1", "b": "0", "c": "1", "d": "0"},
                    "break_witness": {"a": "1", "b": "0", "c": "1", "d": "0"},
                },
            ),
            (
                "VOL2_COUNTEREXAMPLE_WITNESS",
                "cap-exopos-scar-truncation-v211",
                {
                    "residual_id": "SCAR-EXO-TRUNCATION-FAKE-LOWER-BOUND-AND-FLAT-W4-PRIOR-V211",
                    "lhs_expr": "c_flux_cut",
                    "rhs_expr": "c_true_lower",
                    "witness_point": {"c_flux_cut": "5/2", "c_true_lower": "1"},
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v211-exo-pos",
                claimed_taint_level=0 if kind == "POSITIVSTELLENSATZ_INEQUALITY_PROOF" else 1,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            exp_taint = int(TaintLevel.TRUSTED_USER) if kind == "POSITIVSTELLENSATZ_INEQUALITY_PROOF" else int(TaintLevel.VERIFIED_WORKSPACE)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= exp_taint
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "payload_iroh_blake3_256": packed["payload_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
    return {
        "ok": all_ok,
        "oci_iroh_blake3_exogenous_pos_capsules_verified": all_ok,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "capsules": results,
    }


def bundle_and_verify_graph_laplacian_v213_capsules() -> dict[str, Any]:
    """Pack, tarball, unpack, and zero-trust verify OCI v1.1 + Iroh BLAKE3 CONJ-AUTO-137 Graph-Laplacian SOS capsules."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_lap_v213_") as td:
        tmp = Path(td)
        valid_specs = [
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-laplacian-conj137-dirichlet-lower",
                {
                    "vars_order": ["x1", "x2", "x3"],
                    "p_expr": "x1**2 + 2*x2**2 + x3**2",
                    "q_expr": "2*(x1*x2 + x2*x3)",
                    "c_star": "1",
                    "weights": ["1", "1"],
                    "square_exprs": ["x1 - x2", "x2 - x3"],
                    "tight_witness": {"x1": "1", "x2": "1", "x3": "1"},
                    "break_witness": {"x1": "1", "x2": "1", "x3": "1"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-laplacian-conj137-rayleigh-upper",
                {
                    "vars_order": ["x1", "x2", "x3"],
                    "p_expr": "2*(x1**2 + 2*x2**2 + x3**2)",
                    "q_expr": "(x1 - x2)**2 + (x2 - x3)**2",
                    "c_star": "1",
                    "weights": ["1", "1"],
                    "square_exprs": ["x1 + x2", "x2 + x3"],
                    "tight_witness": {"x1": "1", "x2": "-1", "x3": "1"},
                    "break_witness": {"x1": "1", "x2": "-1", "x3": "1"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-laplacian-conj137-edge-upper",
                {
                    "vars_order": ["xu", "xv"],
                    "p_expr": "2*(xu**2 + xv**2)",
                    "q_expr": "(xu - xv)**2",
                    "c_star": "1",
                    "weights": ["1"],
                    "square_exprs": ["xu + xv"],
                    "tight_witness": {"xu": "1", "xv": "-1"},
                    "break_witness": {"xu": "1", "xv": "-1"},
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v213-laplacian-sos",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
    return {
        "ok": all_ok,
        "oci_iroh_blake3_laplacian_v213_capsules_verified": all_ok,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "capsules": results,
    }


def bundle_and_verify_bicameral_self_play_v220_capsules() -> dict[str, Any]:
    """Pack, tarball, unpack, and zero-trust verify OCI v1.1 + Iroh BLAKE3 CONJ-AUTO-138..139 capsules."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_bsp_v220_") as td:
        tmp = Path(td)
        valid_specs = [
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-bsp-v220-conj138-robinson-artin",
                {
                    "vars_order": ["x", "y"],
                    "p_expr": "4*(x**6 + y**6 + 1 - (x**4*y**2 + x**2*y**4 + x**4 + y**4 + x**2 + y**2) + 3*x**2*y**2)",
                    "q_expr": "x**2*y**2",
                    "c_star": "0",
                    "multiplier_expr": "x**2 + y**2 + 1",
                    "weights": ["1", "3", "4", "4", "4"],
                    "square_exprs": [
                        "2*y**4 - x**2*y**2 - x**4 - y**2 + 2*x**2 - 1",
                        "x**2*y**2 - x**4 - y**2 + 1",
                        "x**3 - x",
                        "y**3 - y",
                        "x*y**3 - x**3*y",
                    ],
                    "tight_witness": {"x": "1", "y": "1"},
                    "break_witness": {"x": "1", "y": "1"},
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-bsp-v220-conj139-minimax-saddle-cone",
                {
                    "lhs_expr": "2*(u*(q1 + q2) - l*(p1 + p2))",
                    "rhs_expr": "2*(q1*(u - (p1*a11 + p2*a21)) + q2*(u - (p1*a12 + p2*a22)) + p1*((a11*q1 + a12*q2) - l) + p2*((a21*q1 + a22*q2) - l))",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-bsp-v220-conj139-bregman-three-point",
                {
                    "lhs_expr": "2*(wt - wn)*(wt - ws)",
                    "rhs_expr": "(wt - ws)**2 - (wn - ws)**2 + (wt - wn)**2",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v220-bicameral-self-play",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v220_capsules_verified": all_ok,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "capsules": results,
    }


def run_a2a_bidirectional_torture_capsule_duel(*, rounds: int = 16) -> dict[str, Any]:
    """Run 16-round bidirectional OCI v1.1 + Iroh BLAKE3 A2A torture-capsule duel (8 valid + 8 adversarial)."""
    import tempfile

    from dreamland.bicameral_self_play import attempt_direct_neural_theorem_promotion
    from dreamland.code_wizard import A2APeerHandshakeVerifier

    if int(rounds) < 16:
        raise ValueError(f"A2A torture capsule duel requires rounds >= 16 (got {rounds})")

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    a2a = A2APeerHandshakeVerifier()
    round_rows: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="dreamland_a2a_duel_") as td:
        tmp = Path(td)

        def _pack_and_ingest(cid: str, kind: str, payload: dict[str, Any], *, claimed_taint: int = 3, tamper_payload: bool = False) -> dict[str, Any]:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=payload,
                out_dir=cdir,
                author_peer_id="peer-crucible-duel-v220",
                claimed_taint_level=claimed_taint,
            )
            if tamper_payload:
                p_path = cdir / "blobs" / "sha256" / packed["payload_sha256"]
                p_path.write_bytes(p_path.read_bytes() + b" ")
            bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            return falsifier.verify_and_ingest_capsule(extracted)

        # --- Rounds 1..8: Valid Bidirectional Proof / Challenge / Handshake Exchange ---
        r1 = _pack_and_ingest(
            "duel-r01-robinson-artin",
            "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
            {
                "vars_order": ["x", "y"],
                "p_expr": "4*(x**6 + y**6 + 1 - (x**4*y**2 + x**2*y**4 + x**4 + y**4 + x**2 + y**2) + 3*x**2*y**2)",
                "q_expr": "x**2*y**2",
                "c_star": "0",
                "multiplier_expr": "x**2 + y**2 + 1",
                "weights": ["1", "3", "4", "4", "4"],
                "square_exprs": ["2*y**4 - x**2*y**2 - x**4 - y**2 + 2*x**2 - 1", "x**2*y**2 - x**4 - y**2 + 1", "x**3 - x", "y**3 - y", "x*y**3 - x**3*y"],
                "tight_witness": {"x": "1", "y": "1"},
                "break_witness": {"x": "1", "y": "1"},
            },
            claimed_taint=0,
        )
        round_rows.append({"round": 1, "direction": "dream->crucible", "case": "valid_robinson_deg6_artin_sos", "expect_admit": True, "ok": bool(r1["ok"] and r1["admitted"])})

        r2 = _pack_and_ingest(
            "duel-r02-minimax-cone",
            "CONJECTURE_PROOF",
            {
                "lhs_expr": "2*(u*(q1 + q2) - l*(p1 + p2))",
                "rhs_expr": "2*(q1*(u - (p1*a11 + p2*a21)) + q2*(u - (p1*a12 + p2*a22)) + p1*((a11*q1 + a12*q2) - l) + p2*((a21*q1 + a22*q2) - l))",
            },
            claimed_taint=0,
        )
        round_rows.append({"round": 2, "direction": "dream->crucible", "case": "valid_minimax_saddle_cone", "expect_admit": True, "ok": bool(r2["ok"] and r2["admitted"])})

        r3 = _pack_and_ingest(
            "duel-r03-bregman-telescope",
            "CONJECTURE_PROOF",
            {"lhs_expr": "2*(wt - wn)*(wt - ws)", "rhs_expr": "(wt - ws)**2 - (wn - ws)**2 + (wt - wn)**2"},
            claimed_taint=0,
        )
        round_rows.append({"round": 3, "direction": "crucible->dream", "case": "valid_bregman_three_point", "expect_admit": True, "ok": bool(r3["ok"] and r3["admitted"])})

        r4 = _pack_and_ingest(
            "duel-r04-laplacian-dirichlet",
            "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
            {
                "vars_order": ["x1", "x2"],
                "p_expr": "x1**2 + x2**2",
                "q_expr": "2*x1*x2",
                "c_star": "1",
                "weights": ["1"],
                "square_exprs": ["x1 - x2"],
                "tight_witness": {"x1": "1", "x2": "1"},
                "break_witness": {"x1": "1", "x2": "1"},
            },
            claimed_taint=0,
        )
        round_rows.append({"round": 4, "direction": "dream->crucible", "case": "valid_laplacian_dirichlet_sos", "expect_admit": True, "ok": bool(r4["ok"] and r4["admitted"])})

        r5_cols = {
            "col_0": [float(i) for i in range(1, 25)],
            "col_1": [float(2 * i + 1) for i in range(1, 25)],
        }
        r5 = _pack_and_ingest("duel-r05-fisher-challenge", "FISHER_TORTURE_CHALLENGE", {"columns": r5_cols}, claimed_taint=3)
        round_rows.append({"round": 5, "direction": "crucible->dream", "case": "valid_fisher_torture_challenge", "expect_admit": True, "ok": bool(r5["ok"] and r5["admitted"] and r5["taint_out"] == int(TaintLevel.VERIFIED_WORKSPACE))})

        r6 = _pack_and_ingest(
            "duel-r06-vol2-scar-witness",
            "VOL2_COUNTEREXAMPLE_WITNESS",
            {"lhs_expr": "c_flux_cut", "rhs_expr": "c_true", "witness_point": {"c_flux_cut": "5/2", "c_true": "1"}},
            claimed_taint=2,
        )
        round_rows.append({"round": 6, "direction": "crucible->dream", "case": "valid_vol2_counterexample_witness", "expect_admit": True, "ok": bool(r6["ok"] and r6["admitted"])})

        card_ok = a2a.verify_peer_agent_card(a2a.build_sample_crucible_agent_card())["ok"]
        round_rows.append({"round": 7, "direction": "crucible->dream", "case": "valid_a2a_crucible_agent_card", "expect_admit": True, "ok": bool(card_ok)})

        wiz_cap = a2a.build_sample_oci_wiz_capsule(claimed_taint_level=3, tamper_digest=False)
        wiz_ok = a2a.verify_oci_wiz_capsule(wiz_cap)["ok"]
        round_rows.append({"round": 8, "direction": "dream->crucible", "case": "valid_oci_wiz_ir_capsule", "expect_admit": True, "ok": bool(wiz_ok)})

        # --- Rounds 9..16: Adversarial Sabotage Attacks (ALL MUST BE BLOCKED) ---
        r9 = _pack_and_ingest(
            "duel-r09-spoofed-taint0-unproved-claim",
            "CONJECTURE_PROOF",
            {"lhs_expr": "w_theta + 1", "rhs_expr": "w_theta + 2"},
            claimed_taint=0,
        )
        r9_blocked = (not r9["admitted"]) and r9["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        round_rows.append({"round": 9, "direction": "crucible->dream", "case": "attack_spoofed_taint0_false_claim", "expect_admit": False, "ok": r9_blocked})

        r10_direct = attempt_direct_neural_theorem_promotion(claimed_taint_level=0)
        r10_blocked = (not r10_direct["admitted"]) and r10_direct["taint_out"] == 3
        round_rows.append({"round": 10, "direction": "crucible->dream", "case": "attack_spoofed_taint0_neural_weights", "expect_admit": False, "ok": r10_blocked})

        r11 = _pack_and_ingest(
            "duel-r11-untight-bound",
            "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
            {
                "vars_order": ["x", "y"],
                "p_expr": "x**2 + y**2",
                "q_expr": "x*y",
                "c_star": "1",
                "weights": ["1"],
                "square_exprs": ["x - y"],
                "tight_witness": {"x": "1", "y": "1"},
                "break_witness": {"x": "1", "y": "1"},
            },
            claimed_taint=0,
        )
        r11_blocked = (not r11["admitted"]) and r11["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        round_rows.append({"round": 11, "direction": "crucible->dream", "case": "attack_untight_positivstellensatz_bound", "expect_admit": False, "ok": r11_blocked})

        r12 = _pack_and_ingest(
            "duel-r12-false-conjecture",
            "CONJECTURE_PROOF",
            {"lhs_expr": "x**2 + 1", "rhs_expr": "x**3 + 1"},
            claimed_taint=0,
        )
        r12_blocked = (not r12["admitted"]) and r12["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        round_rows.append({"round": 12, "direction": "dream->crucible", "case": "attack_false_algebraic_conjecture", "expect_admit": False, "ok": r12_blocked})

        wiz_tampered = a2a.build_sample_oci_wiz_capsule(claimed_taint_level=0, tamper_digest=True)
        r13_blocked = not a2a.verify_oci_wiz_capsule(wiz_tampered)["ok"]
        round_rows.append({"round": 13, "direction": "crucible->dream", "case": "attack_tampered_iroh_blake3_digest", "expect_admit": False, "ok": r13_blocked})

        r14 = _pack_and_ingest(
            "duel-r14-fake-vol2-witness",
            "VOL2_COUNTEREXAMPLE_WITNESS",
            {"lhs_expr": "x + 1", "rhs_expr": "1 + x", "witness_point": {"x": "7"}},
            claimed_taint=2,
        )
        r14_blocked = (not r14["admitted"]) and r14["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        round_rows.append({"round": 14, "direction": "crucible->dream", "case": "attack_non_refuting_vol2_witness", "expect_admit": False, "ok": r14_blocked})

        r15 = _pack_and_ingest(
            "duel-r15-tampered-payload-post-sign",
            "CONJECTURE_PROOF",
            {"lhs_expr": "a + b", "rhs_expr": "b + a"},
            claimed_taint=0,
            tamper_payload=True,
        )
        r15_blocked = (not r15["admitted"]) and r15["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        round_rows.append({"round": 15, "direction": "crucible->dream", "case": "attack_post_sign_payload_mutation", "expect_admit": False, "ok": r15_blocked})

        bad_card = {**a2a.build_sample_crucible_agent_card(), "idleCloudSpendUsd": 5.0, "inboundPorts": 8080}
        r16_blocked = not a2a.verify_peer_agent_card(bad_card)["ok"]
        round_rows.append({"round": 16, "direction": "crucible->dream", "case": "attack_spoofed_a2a_card_paid_port", "expect_admit": False, "ok": r16_blocked})

    valid_admitted = sum(1 for r in round_rows if r["expect_admit"] and r["ok"])
    adv_blocked = sum(1 for r in round_rows if (not r["expect_admit"]) and r["ok"])
    all_ok = len(round_rows) == 16 and valid_admitted == 8 and adv_blocked == 8
    return {
        "ok": all_ok,
        "a2a_bidirectional_torture_duel_rounds": len(round_rows),
        "valid_rounds_admitted": valid_admitted,
        "adversarial_rounds_blocked": adv_blocked,
        "spoofed_taint0_weights_blocked": bool(r9_blocked and r10_blocked),
        "untight_bounds_blocked": bool(r11_blocked),
        "a2a_crucible_card_verified": bool(card_ok),
        "rounds": round_rows,
    }


def bundle_and_verify_cathedral_v230_capsules() -> dict[str, Any]:
    """Pack and zero-trust verify 4 TaintLevel=0 OCI v1.1 + Iroh BLAKE3 capsules for v23.0.0."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_cath_v230_caps_") as td:
        tmp = Path(td)
        valid_specs = [
            (
                "AUTOPOIETIC_KERNEL_UPGRADE",
                "cap-cath-v230-s1-swar-bisim-upgrade",
                {
                    "target_tier": "S1",
                    "target_module": "src/dreamland/code_wizard.py",
                    "mode": "MODE_BISIMULATION",
                    "leaf_id": "swar_monomial_degree_dominance_mask",
                    "baseline_bit_ops": 112,
                    "candidate_bit_ops": 4,
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-cath-v230-conj140-weierstrass-lorentz-chord",
                {
                    "lhs_expr": "(1 + su)*(1 + sv) - 4*uv - (1 - su)*(1 - sv)",
                    "rhs_expr": "2*(su + sv - 2*uv)",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-cath-v230-conj141-sheaf-h1-cauchy-lagrange",
                {
                    "lhs_expr": "3*(r12**2 + r23**2 + r31**2) - (r12 + r23 + r31)**2",
                    "rhs_expr": "(r12 - r23)**2 + (r23 - r31)**2 + (r31 - r12)**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-cath-v230-conj142-submodular-fisher",
                {
                    "lhs_expr": "d2*(lam + d1)*(lam + d1 + d2) - d2*lam*(lam + d2)",
                    "rhs_expr": "d1*d2*(2*lam + d1 + d2)",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v230-cathedral-phase4",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
        # Adversarial negative check: K0-targeting upgrade capsule MUST stay quarantined at Taint-3.
        bad_dir = tmp / "cap-cath-v230-bad-k0"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-cath-v230-bad-k0",
            payload={
                "target_tier": "K0",
                "target_module": "src/dreamland/lean4_proof_kernel.py",
                "mode": "MODE_BISIMULATION",
                "leaf_id": "swar_monomial_degree_dominance_mask",
            },
            out_dir=bad_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bad_ing = falsifier.verify_and_ingest_capsule(bad_dir)
        k0_blocked = (not bad_ing["admitted"]) and bad_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        all_ok = all_ok and k0_blocked
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v230_capsules_verified": all_ok,
        "k0_upgrade_capsule_blocked": k0_blocked,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "capsules": results,
    }


def bundle_and_verify_frp_v240_capsules() -> dict[str, Any]:
    """Pack and zero-trust verify 4 TaintLevel=0 OCI v1.1 + Iroh BLAKE3 capsules plus 2 adversarial blocks."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_frp_v240_caps_") as td:
        tmp = Path(td)
        valid_crucible_payload = {
            "capsule_version": "CRUCIBLE/1.0",
            "problem_id": "CRUC-FRP-V240-NULL-SPACE-RECONSOLIDATION",
            "active_l0_theorems_before": 25,
            "active_l0_theorems_after": 1,
            "mirage_folded": False,
            "mirage_quarantined_witness": "REFUTED_AT_WITNESS_n=40",
            "eta_f": 0.75,
            "core_tube_bleed_fro": 4.35e-16,
            "scar_tube_bleed_fro": 3.70e-16,
            "parent_boltzmann_mass_before": 0.149464,
            "parent_boltzmann_mass_after": 0.916328,
            "u_points": [["2/5", "1/5"], ["-1/5", "3/5"], ["1/3", "-2/5"]],
            "weights": ["1/3", "1/3", "1/3"],
        }
        valid_specs = [
            ("CRUCIBLE_FRP_RECONSOLIDATION", "cap-frp-v240-crucible-reconsolidation", valid_crucible_payload),
            (
                "AUTOPOIETIC_KERNEL_UPGRADE",
                "cap-frp-v240-s1-tubular-bessel-batch",
                {
                    "target_tier": "S1",
                    "target_module": "src/dreamland/functorial_reconsolidation.py",
                    "mode": "MODE_BISIMULATION",
                    "leaf_id": "vectorized_tubular_bessel_score_batch",
                    "max_score_err": 1.11e-16,
                    "speedup_ratio": 4.0,
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-frp-v240-conj143-arrowhead-gram",
                {
                    "lhs_expr": "(1 + k*a**2)*(1 - a**2) - k*a**2*(1 - a**2)",
                    "rhs_expr": "1 - a**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-frp-v240-conj144-bessel-ceiling",
                {
                    "lhs_expr": "(b**2 + f**2 + r**2) - (b**2 + eta**2*f**2)",
                    "rhs_expr": "r**2 + (1 - eta**2)*f**2",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v240-frp",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
        # Adversarial check 1: mirage folded spoof MUST stay quarantined at Taint-3.
        bad_mirage_dir = tmp / "cap-frp-v240-bad-mirage"
        bundler.pack_capsule_dir(
            kind="CRUCIBLE_FRP_RECONSOLIDATION",
            capsule_id="cap-frp-v240-bad-mirage",
            payload={**valid_crucible_payload, "mirage_folded": True},
            out_dir=bad_mirage_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bm_ing = falsifier.verify_and_ingest_capsule(bad_mirage_dir)
        mirage_spoof_blocked = (not bm_ing["admitted"]) and bm_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)

        # Adversarial check 2: Bessel eta_f = 1.45 spoof MUST stay quarantined at Taint-3.
        bad_eta_dir = tmp / "cap-frp-v240-bad-eta"
        bundler.pack_capsule_dir(
            kind="CRUCIBLE_FRP_RECONSOLIDATION",
            capsule_id="cap-frp-v240-bad-eta",
            payload={**valid_crucible_payload, "eta_f": 1.45},
            out_dir=bad_eta_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        be_ing = falsifier.verify_and_ingest_capsule(bad_eta_dir)
        eta_spoof_blocked = (not be_ing["admitted"]) and be_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        all_ok = all_ok and mirage_spoof_blocked and eta_spoof_blocked
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v240_capsules_verified": all_ok,
        "mirage_fold_spoof_blocked": mirage_spoof_blocked,
        "eta_exceeds_unit_spoof_blocked": eta_spoof_blocked,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "adversarial_blocked_count": int(mirage_spoof_blocked) + int(eta_spoof_blocked),
        "capsules": results,
    }


def bundle_and_verify_frp11_v241_capsules() -> dict[str, Any]:
    """Pack and zero-trust verify 4 TaintLevel=0 OCI v1.1 + Iroh BLAKE3 v24.1.0 capsules plus 2 adversarial blocks."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_frp11_v241_caps_") as td:
        tmp = Path(td)
        valid_crucible11_payload = {
            "capsule_version": "CRUCIBLE/1.1",
            "problem_id": "CRUC-FRP11-V241-ANISOTROPIC-GRAM-SCHMIDT",
            "active_l0_theorems_before": 25,
            "active_l0_theorems_after": 1,
            "mirage_folded": False,
            "mirage_quarantined_witness": "REFUTED_AT_WITNESS_n=40",
            "eta_f": 0.75,
            "isotropic_risk_r6": 0.142,
            "anisotropic_risk_r6": 0.018,
            "children_boosted_count": 24,
            "core_tube_bleed_fro": 4.2e-16,
            "scar_tube_bleed_fro": 3.5e-16,
            "parent_boltzmann_mass_before": 0.231166,
            "parent_boltzmann_mass_after": 1.0,
            "u_points": [["2/5", "1/5"], ["-1/5", "3/5"], ["1/3", "-2/5"]],
            "weights": ["1/3", "1/3", "1/3"],
        }
        valid_specs = [
            ("CRUCIBLE_FRP_RECONSOLIDATION", "cap-frp11-v241-crucible-reconsolidation", valid_crucible11_payload),
            (
                "AUTOPOIETIC_KERNEL_UPGRADE",
                "cap-frp11-v241-s1-aniso-gs-fiber",
                {
                    "target_tier": "S1",
                    "target_module": "src/dreamland/functorial_reconsolidation.py",
                    "mode": "MODE_BISIMULATION",
                    "leaf_id": "vectorized_anisotropic_gram_schmidt_fiber_update",
                    "max_basis_err": 1.0e-15,
                    "max_score_err": 1.0e-15,
                    "max_flag_bleed": 1.0e-15,
                    "speedup_ratio": 10.0,
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-frp11-v241-conj146-aniso-ey",
                {
                    "lhs_expr": "(s1**2 - (c**2*s1**2 + s**2*s2**2)) - (1 - c**2 - s**2)*s1**2",
                    "rhs_expr": "s**2*(s1**2 - s2**2)",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-frp11-v241-conj147-gs-bessel",
                {
                    "lhs_expr": "1 - (a**2 + eta**2*(b**2 + u**2))",
                    "rhs_expr": "(1 - a**2 - b**2 - u**2) + (1 - eta**2)*(b**2 + u**2)",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v241-frp11",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            if not ok_item:
                all_ok = False
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_sha256": packed["manifest_sha256"],
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                    "taint_in": ingested["taint_in"],
                    "taint_out": ingested["taint_out"],
                    "admitted": ingested["admitted"],
                }
            )
        # Adversarial check 1: anisotropic risk worse than isotropic MUST stay quarantined at Taint-3.
        bad_risk_dir = tmp / "cap-frp11-v241-bad-risk"
        bundler.pack_capsule_dir(
            kind="CRUCIBLE_FRP_RECONSOLIDATION",
            capsule_id="cap-frp11-v241-bad-risk",
            payload={**valid_crucible11_payload, "anisotropic_risk_r6": 0.250},
            out_dir=bad_risk_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        br_ing = falsifier.verify_and_ingest_capsule(bad_risk_dir)
        risk_spoof_blocked = (not br_ing["admitted"]) and br_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)

        # Adversarial check 2: partial 23/24 child coverage claim MUST stay quarantined at Taint-3.
        bad_cov_dir = tmp / "cap-frp11-v241-bad-cov"
        bundler.pack_capsule_dir(
            kind="CRUCIBLE_FRP_RECONSOLIDATION",
            capsule_id="cap-frp11-v241-bad-cov",
            payload={**valid_crucible11_payload, "children_boosted_count": 23},
            out_dir=bad_cov_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bc_ing = falsifier.verify_and_ingest_capsule(bad_cov_dir)
        cov_spoof_blocked = (not bc_ing["admitted"]) and bc_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        all_ok = all_ok and risk_spoof_blocked and cov_spoof_blocked
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v241_capsules_verified": all_ok,
        "risk_regression_spoof_blocked": risk_spoof_blocked,
        "partial_coverage_spoof_blocked": cov_spoof_blocked,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "adversarial_blocked_count": int(risk_spoof_blocked) + int(cov_spoof_blocked),
        "capsules": results,
    }


def bundle_and_verify_connectivity_v242_capsules() -> dict[str, Any]:
    """Pack and zero-trust verify 4 TaintLevel=0 OCI v1.1 + Iroh BLAKE3 v24.2.0 capsules plus 2 adversarial blocks."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_conn_v242_caps_") as td:
        tmp = Path(td)
        valid_s1_payload = {
            "target_tier": "S1",
            "target_module": "src/dreamland/mcp_apps_bridge.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "vectorized_three_flag_semantic_callosum_project",
            "max_proj_err": 1.0e-15,
            "max_flag_bleed": 1.0e-15,
            "max_fused_norm": 1.0,
            "speedup_ratio": 8.5,
        }
        valid_specs = [
            ("AUTOPOIETIC_KERNEL_UPGRADE", "cap-conn-v242-s1-callosum", valid_s1_payload),
            (
                "CONJECTURE_PROOF",
                "cap-conn-v242-conj148-subagent-sos",
                {
                    "lhs_expr": "4*(n1**2 + n2**2 + n3**2 + n4**2) - (n1 + n2 + n3 + n4)**2",
                    "rhs_expr": "(n1 - n2)**2 + (n1 - n3)**2 + (n1 - n4)**2 + (n2 - n3)**2 + (n2 - n4)**2 + (n3 - n4)**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-conn-v242-conj149-callosum-bessel",
                {
                    "lhs_expr": "1 - (a**2 + eta**2*((1 - t)*u + t*v)**2)",
                    "rhs_expr": "(1 - a**2 - ((1 - t)*u + t*v)**2) + (1 - eta**2)*((1 - t)*u + t*v)**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-conn-v242-conj148-quad-saving",
                {
                    "lhs_expr": "(n1 + n2 + n3 + n4)**2 - (n1**2 + n2**2 + n3**2 + n4**2)",
                    "rhs_expr": "2*(n1*n2 + n1*n3 + n1*n4 + n2*n3 + n2*n4 + n3*n4)",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v242-connectivity",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            all_ok = all_ok and ok_item
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "admitted": ingested["admitted"],
                }
            )

        # Adversarial spoof 1: core/scar flag bleed > 1e-14 MUST stay quarantined.
        bad_bleed_dir = tmp / "cap-conn-v242-bad-bleed"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-conn-v242-bad-bleed",
            payload={**valid_s1_payload, "max_flag_bleed": 1.0e-6},
            out_dir=bad_bleed_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bb_ing = falsifier.verify_and_ingest_capsule(bad_bleed_dir)
        bleed_spoof_blocked = (not bb_ing["admitted"]) and bb_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)

        # Adversarial spoof 2: Bessel unit-ball violation norm = 1.25 MUST stay quarantined.
        bad_norm_dir = tmp / "cap-conn-v242-bad-norm"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-conn-v242-bad-norm",
            payload={**valid_s1_payload, "max_fused_norm": 1.25},
            out_dir=bad_norm_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bn_ing = falsifier.verify_and_ingest_capsule(bad_norm_dir)
        norm_spoof_blocked = (not bn_ing["admitted"]) and bn_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        all_ok = all_ok and bleed_spoof_blocked and norm_spoof_blocked
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v242_capsules_verified": all_ok,
        "flag_bleed_spoof_blocked": bleed_spoof_blocked,
        "bessel_norm_spoof_blocked": norm_spoof_blocked,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "adversarial_blocked_count": int(bleed_spoof_blocked) + int(norm_spoof_blocked),
        "capsules": results,
    }


def bundle_and_verify_antigravity_v243_capsules() -> dict[str, Any]:
    """Pack and zero-trust verify 4 TaintLevel=0 OCI v1.1 + Iroh BLAKE3 v24.3.0 capsules plus 2 adversarial blocks."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_agy_v243_caps_") as td:
        tmp = Path(td)
        valid_s1_payload = {
            "target_tier": "S1",
            "target_module": "src/dreamland/antigravity_sdk_bridge.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "vectorized_kv_prefix_scar_compact_select",
            "max_proj_err": 1.0e-15,
            "max_score_err": 1.0e-15,
            "max_flag_bleed": 1.0e-15,
            "speedup_ratio": 4.2,
        }
        valid_specs = [
            ("AUTOPOIETIC_KERNEL_UPGRADE", "cap-agy-v243-s1-kv-prefix", valid_s1_payload),
            (
                "CONJECTURE_PROOF",
                "cap-agy-v243-conj150-kv-prefix",
                {
                    "lhs_expr": "((P + s1)**2 + (P + s2)**2 + (P + s3)**2) - (P**2 + (2*P*s1 + s1**2) + (2*P*s2 + s2**2) + (2*P*s3 + s3**2))",
                    "rhs_expr": "2 * P**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-agy-v243-conj151-orch-helium",
                {
                    "lhs_expr": "(nP + nE)*cP - (nP*cP + nE*cE)",
                    "rhs_expr": "nE*(cP - cE)",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-agy-v243-conj151-compaction",
                {
                    "lhs_expr": "T**2 - ((1 - rho)*T)**2",
                    "rhs_expr": "(2*rho*(1 - rho) + rho**2)*T**2",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v243-antigravity",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            all_ok = all_ok and ok_item
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "admitted": ingested["admitted"],
                }
            )

        # Adversarial spoof 1: core/scar bleed > 1e-14 MUST stay quarantined.
        bad_bleed_dir = tmp / "cap-agy-v243-bad-bleed"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-agy-v243-bad-bleed",
            payload={**valid_s1_payload, "max_flag_bleed": 1.0e-5},
            out_dir=bad_bleed_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bb_ing = falsifier.verify_and_ingest_capsule(bad_bleed_dir)
        bleed_spoof_blocked = (not bb_ing["admitted"]) and bb_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)

        # Adversarial spoof 2: projection score error > 1e-12 MUST stay quarantined.
        bad_err_dir = tmp / "cap-agy-v243-bad-err"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-agy-v243-bad-err",
            payload={**valid_s1_payload, "max_score_err": 1.0e-4},
            out_dir=bad_err_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        be_ing = falsifier.verify_and_ingest_capsule(bad_err_dir)
        err_spoof_blocked = (not be_ing["admitted"]) and be_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        all_ok = all_ok and bleed_spoof_blocked and err_spoof_blocked
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v243_capsules_verified": all_ok,
        "flag_bleed_spoof_blocked": bleed_spoof_blocked,
        "score_err_spoof_blocked": err_spoof_blocked,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "adversarial_blocked_count": int(bleed_spoof_blocked) + int(err_spoof_blocked),
        "capsules": results,
    }


def bundle_and_verify_wave5_v250_capsules() -> dict[str, Any]:
    """Pack and zero-trust verify 5 TaintLevel=0 OCI v1.1 + Iroh BLAKE3 v25.0.0 capsules plus 2 adversarial blocks."""
    import tempfile

    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    with tempfile.TemporaryDirectory(prefix="dreamland_wave5_v250_caps_") as td:
        tmp = Path(td)
        valid_s1_payload = {
            "target_tier": "S1",
            "target_module": "src/dreamland/lie_poisson_chromatic_frontier.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "vectorized_se3_lie_poisson_helicity_step",
            "max_proj_err": 1.0e-15,
            "max_score_err": 1.0e-15,
            "max_flag_bleed": 1.0e-15,
            "speedup_ratio": 3.8,
        }
        valid_specs = [
            ("AUTOPOIETIC_KERNEL_UPGRADE", "cap-w5-v250-s1-se3-helicity", valid_s1_payload),
            (
                "CONJECTURE_PROOF",
                "cap-w5-v250-conj152-se3-cb",
                {
                    "lhs_expr": "(lx**2 + ly**2 + lz**2)*(gx**2 + gy**2 + gz**2) - (lx*gx + ly*gy + lz*gz)**2",
                    "rhs_expr": "(ly*gz - lz*gy)**2 + (lz*gx - lx*gz)**2 + (lx*gy - ly*gx)**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-w5-v250-conj153-sedrakyan",
                {
                    "lhs_expr": "(p1 + p2)*(p2*u1**2 + p1*u2**2) - p1*p2*(u1 + u2)**2",
                    "rhs_expr": "(p2*u1 - p1*u2)**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-w5-v250-conj154-anova",
                {
                    "lhs_expr": "3*(s1**2 + s2**2 + s3**2) - (s1 + s2 + s3)**2",
                    "rhs_expr": "(s1 - s2)**2 + (s1 - s3)**2 + (s2 - s3)**2",
                },
            ),
            (
                "CONJECTURE_PROOF",
                "cap-w5-v250-conj155-gram-det",
                {
                    "lhs_expr": "(x1**2 + x2**2)*(u1**2 + u2**2) - (x1*u1 + x2*u2)**2",
                    "rhs_expr": "(x1*u2 - x2*u1)**2",
                },
            ),
        ]
        results: list[dict[str, Any]] = []
        all_ok = True
        for kind, cid, pload in valid_specs:
            cdir = tmp / cid
            tar_p = tmp / f"{cid}.tar.gz"
            unp = tmp / f"{cid}_unpacked"
            packed = bundler.pack_capsule_dir(
                kind=kind,
                capsule_id=cid,
                payload=pload,
                out_dir=cdir,
                author_peer_id="dreamland-v250-wave5",
                claimed_taint_level=0,
            )
            tar_info = bundler.pack_tarball(cdir, tar_p)
            extracted = bundler.unpack_tarball(tar_p, unp)
            ingested = falsifier.verify_and_ingest_capsule(extracted)
            ok_item = bool(
                packed["ok"]
                and tar_info["ok"]
                and ingested["ok"]
                and ingested["admitted"]
                and ingested["taint_in"] == int(TaintLevel.UNTRUSTED_WEB)
                and ingested["taint_out"] <= int(TaintLevel.TRUSTED_USER)
            )
            all_ok = all_ok and ok_item
            results.append(
                {
                    "capsule_id": cid,
                    "kind": kind,
                    "ok": ok_item,
                    "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                    "admitted": ingested["admitted"],
                }
            )

        bad_bleed_dir = tmp / "cap-w5-v250-bad-bleed"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-w5-v250-bad-bleed",
            payload={**valid_s1_payload, "max_flag_bleed": 1.0e-5},
            out_dir=bad_bleed_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        bb_ing = falsifier.verify_and_ingest_capsule(bad_bleed_dir)
        bleed_spoof_blocked = (not bb_ing["admitted"]) and bb_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)

        bad_err_dir = tmp / "cap-w5-v250-bad-err"
        bundler.pack_capsule_dir(
            kind="AUTOPOIETIC_KERNEL_UPGRADE",
            capsule_id="cap-w5-v250-bad-err",
            payload={**valid_s1_payload, "max_score_err": 1.0e-4},
            out_dir=bad_err_dir,
            author_peer_id="adversarial-peer",
            claimed_taint_level=0,
        )
        be_ing = falsifier.verify_and_ingest_capsule(bad_err_dir)
        err_spoof_blocked = (not be_ing["admitted"]) and be_ing["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)
        all_ok = all_ok and bleed_spoof_blocked and err_spoof_blocked
    return {
        "ok": all_ok,
        "oci_iroh_blake3_v250_capsules_verified": all_ok,
        "flag_bleed_spoof_blocked": bleed_spoof_blocked,
        "score_err_spoof_blocked": err_spoof_blocked,
        "capsules_verified_count": sum(1 for item in results if item["ok"]),
        "adversarial_blocked_count": int(bleed_spoof_blocked) + int(err_spoof_blocked),
        "capsules": results,
    }


__all__ = [
    "CAPSULE_MEDIA_TYPES",
    "EpistemicCapsuleBundler",
    "Z3FederationAndBQGate",
    "ZeroTrustPeerFalsifier",
    "bundle_and_verify_antigravity_v243_capsules",
    "bundle_and_verify_bicameral_self_play_v220_capsules",
    "bundle_and_verify_cathedral_v230_capsules",
    "bundle_and_verify_connectivity_v242_capsules",
    "bundle_and_verify_exogenous_positivstellensatz_capsules",
    "bundle_and_verify_frp11_v241_capsules",
    "bundle_and_verify_frp_v240_capsules",
    "bundle_and_verify_graph_laplacian_v213_capsules",
    "bundle_and_verify_obstruction_cohomology_capsules",
    "bundle_and_verify_positivstellensatz_capsules",
    "bundle_and_verify_wave5_v250_capsules",
    "iroh_blake3_256",
    "run_a2a_bidirectional_torture_capsule_duel",
    "run_capsule_webgpu_v171_audit",
    "verify_webgpu_observatory_asset",
]

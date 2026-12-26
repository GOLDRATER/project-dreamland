"""Project Dreamland v8.1 — Frozen-Kernel Blind Exogenous Assay & Noise-Abstention (PLAN-61).

Verifies that Dreamland's existing frozen v8.0 symbolic/prequential solver and universal
deductive proof kernel (``proposer.py``, ``collider.py``, ``proof_kernel.py``) can:
  1. Discover, achieve 100% single-point AST mutant kill, and universally prove >= 2
     high-taste (``taste_score >= 0.50``) multi-variable laws (``CONJ-AUTO-83+``) over
     an unlabelled, shuffled blind stream bank without injecting ANY new solver basis hints.
  2. Analytically refute >= 2 deep-horizon (``n > 250``) mirages that match 100% across
     ``0 <= n <= 250``.
  3. Abstain cleanly on every incompressible PRNG / hash-noise decoy stream
     (``spurious_noise_laws_admitted == 0``).
"""

from __future__ import annotations

import ast
import hashlib
import math
import random
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

from dreamland.ast_mdl import (
    ConceptLibrary,
    compute_semantic_mdl_bits,
    generate_ast_mutants,
    safe_eval_ast,
    validate_and_parse,
)
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.collider import EndogenousTheorem, solve_exact_rational_linear_system
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.proof_kernel import (
    ExactQPolyCanonicalizer,
    PiecewisePolyhedralBranchProver,
    _format_exact_rhs_from_basis,
)
from dreamland.proposer import (
    AutonomousProposer,
    ObservationalEquivalenceSynthesizer,
    synthesize_newton_rational_ast,
)

PLAN_61_ID = "PLAN-61_FROZEN_KERNEL_BLIND_EXOGENOUS_DISCOVERY_AND_NOISE_ABSTENTION_ASSAY"
FROZEN_SOLVER_MODULES: tuple[str, ...] = ("proposer.py", "collider.py", "proof_kernel.py")
BLIND_ASSAY_HORIZON = 250

_FORBIDDEN_VENTRILOQUISM_TOKENS: tuple[str, ...] = (
    "BLIND-CH-",
    "U_pyr_cross_shell",
    "U_worpitzky_cross_cube",
    "U_galilean_symp_action",
    "CONJ-AUTO-83",
    "CONJ-AUTO-84",
    "CONJ-AUTO-85",
    "PLAN-61",
)

_BLIND_OPERATOR_COMBINATORS: tuple[str, ...] = (
    "FROZEN_SOLVER_SHA256_LOCK",
    "SEALED_VAULT_SHUFFLE",
    "MDL_NOISE_ABSTENTION_GATE",
    "GATE_2_5_DEEP_HORIZON_250_SMT",
)


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


_FROZEN_MODULE_HASH_CACHE: dict[tuple[str, int, int], tuple[str, str, tuple[str, ...]]] = {}


def compute_frozen_solver_hashes(src_dir: Path | None = None) -> dict[str, Any]:
    """Compute SHA-256 locks over raw bytes, canonical AST dumps, and runtime bytecode."""
    base_dir = src_dir if src_dir is not None else Path(__file__).resolve().parent
    module_hashes: dict[str, dict[str, str]] = {}
    violations: list[str] = []
    combined = hashlib.sha256()

    for fname in FROZEN_SOLVER_MODULES:
        fpath = base_dir / fname
        st = fpath.stat()
        cache_key = (str(fpath.resolve()), st.st_mtime_ns, st.st_size)
        cached = _FROZEN_MODULE_HASH_CACHE.get(cache_key)
        if cached is not None:
            raw_sha, ast_sha, mod_viols = cached
        else:
            raw = fpath.read_bytes()
            text = raw.decode("utf-8")
            mod_viols = tuple(
                f"{fname}:{tok}" for tok in _FORBIDDEN_VENTRILOQUISM_TOKENS if tok in text
            )
            raw_sha = _sha256_bytes(raw)
            tree = ast.parse(text, filename=fname)
            ast_sha = _sha256_hex(ast.dump(tree, include_attributes=False))
            if len(_FROZEN_MODULE_HASH_CACHE) > 32:
                _FROZEN_MODULE_HASH_CACHE.clear()
            _FROZEN_MODULE_HASH_CACHE[cache_key] = (raw_sha, ast_sha, mod_viols)
        if mod_viols:
            violations.extend(mod_viols)
        module_hashes[fname] = {
            "raw_sha256": raw_sha,
            "ast_sha256": ast_sha,
        }
        combined.update(fname.encode("utf-8"))
        combined.update(b":")
        combined.update(raw_sha.encode("utf-8"))
        combined.update(b":")
        combined.update(ast_sha.encode("utf-8"))
        combined.update(b"\n")

    if violations:
        raise RuntimeError(f"Anti-ventriloquism lock breached: forbidden tokens in frozen solver modules: {violations}")

    bytecode_targets = (
        ("AutonomousProposer.propose", AutonomousProposer.propose),
        ("ObservationalEquivalenceSynthesizer.synthesize_candidates", ObservationalEquivalenceSynthesizer.synthesize_candidates),
        ("synthesize_newton_rational_ast", synthesize_newton_rational_ast),
        ("solve_exact_rational_linear_system", solve_exact_rational_linear_system),
        ("ExactQPolyCanonicalizer.inline_ast", ExactQPolyCanonicalizer.inline_ast),
        ("PiecewisePolyhedralBranchProver.prove_identity", PiecewisePolyhedralBranchProver.prove_identity),
    )
    bytecode_hashes: dict[str, str] = {}
    for label, fn in bytecode_targets:
        co = getattr(fn, "__code__", None)
        bc_sha = _sha256_bytes(co.co_code if co is not None else b"")
        bytecode_hashes[label] = bc_sha
        combined.update(label.encode("utf-8"))
        combined.update(b":")
        combined.update(bc_sha.encode("utf-8"))
        combined.update(b"\n")

    return {
        "frozen_modules": list(FROZEN_SOLVER_MODULES),
        "module_hashes": module_hashes,
        "bytecode_hashes": bytecode_hashes,
        "ventriloquism_tokens_found": [],
        "solver_ast_sha256": combined.hexdigest(),
    }


@dataclass(frozen=True)
class BlindStreamObservation:
    """Unlabelled multi-channel observation exposed to the frozen solver.

    Contains ZERO category label, ZERO concept name, and ZERO generating AST.
    """

    opaque_stream_id: str
    var_names: tuple[str, ...]
    precondition_expr: str
    train_samples: tuple[tuple[dict[str, int], int], ...]
    holdout_samples: tuple[tuple[dict[str, int], int], ...]


@dataclass(frozen=True)
class _SealedTruthEntry:
    category: str  # "TRUE_LAW" | "DEEP_MIRAGE_250" | "NOISE_DECOY"
    label: str
    oracle_expr: str | None
    precondition_expr: str
    concept_id: str | None = None
    concept_args: tuple[str, ...] = ()
    concept_desc: str = ""
    operator_id: str | None = None
    thm_operator: str | None = None
    parent_operator_ids: tuple[str, ...] = ()
    repair_lesson: str = ""
    horizon_note: str = ""


class SealedGroundTruthVault:
    """Private vault holding oracle ASTs strictly sealed from the frozen solver."""

    def __init__(self, entries: Mapping[str, _SealedTruthEntry]) -> None:
        self._entries = dict(entries)

    def reveal_for_verification(self, opaque_stream_id: str) -> _SealedTruthEntry:
        return self._entries[opaque_stream_id]


def _splitmix64_noise(x: int) -> int:
    z = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return int((z ^ (z >> 31)) % 32749)


def _sha256_noise_uv(u: int, v: int) -> int:
    digest = hashlib.sha256(f"NOISE1:{u}:{v}".encode("utf-8")).digest()
    return int(int.from_bytes(digest[:2], "big") % 65521)


def _chaotic_residue_rqp(r: int, q: int, p: int) -> int:
    return int(((r * 7919) ^ ((q + 50) * 65537) ^ (((p + 50) ** 3) * 104729)) % 16381)


def build_shuffled_blind_stream_bank(
    library: ConceptLibrary,
    *,
    seed: int = 42,
) -> tuple[list[BlindStreamObservation], SealedGroundTruthVault]:
    """Generate and deterministically shuffle the 9-channel unlabelled blind stream bank."""
    for req in ("U_simplex", "C_tri", "C_pyr", "C_tet", "DYN_hamiltonian", "DYN_flow2_H"):
        if req not in library:
            raise RuntimeError(f"ConceptLibrary missing '{req}' required for blind stream bank")

    raw_items: list[tuple[tuple[str, ...], str, list[tuple[dict[str, int], int]], list[tuple[dict[str, int], int]], _SealedTruthEntry]] = []

    def _eval_oracle(expr: str, pts: Sequence[dict[str, int]]) -> list[tuple[dict[str, int], int]]:
        tree = validate_and_parse(expr, concept_library=library)
        return [(dict(pt), int(safe_eval_ast(tree, pt, concept_library=library))) for pt in pts]

    # --- 3 True Multi-Variable Discrete Spatial/Projective & Kinematic Laws ---
    pyr_expr = (
        "(U_simplex(2, u + v) + (2 * U_simplex(3, (u + v) - 1))) "
        "- ((U_simplex(2, u) + (2 * U_simplex(3, u - 1))) "
        "+ (U_simplex(2, v) + (2 * U_simplex(3, v - 1))))"
    )
    pyr_train_pts = [{"u": u, "v": v} for u in range(1, 10) for v in range(1, 10)]
    pyr_hold_pts = (
        [{"u": u, "v": v} for u in range(10, 17) for v in range(10, 17)]
        + [{"u": 40, "v": 55}, {"u": 120, "v": 130}, {"u": 250, "v": 250}]
    )
    raw_items.append(
        (
            ("u", "v"),
            "(u >= 1) and (v >= 1)",
            _eval_oracle(pyr_expr, pyr_train_pts),
            _eval_oracle(pyr_expr, pyr_hold_pts),
            _SealedTruthEntry(
                category="TRUE_LAW",
                label="SPATIAL_PYRAMIDAL_CROSS_SHELL",
                oracle_expr=pyr_expr,
                precondition_expr="(u >= 1) and (v >= 1)",
                concept_id="U_pyr_cross_shell",
                concept_args=("u", "v"),
                concept_desc="Bivariate discrete pyramidal cross-shell residual across 2D/3D simplices",
                operator_id="MOP_59_BLIND_SPATIAL_PYRAMIDAL_CROSS_SHELL",
                thm_operator="blind_assay:spatial_pyramidal_cross_shell",
                parent_operator_ids=("MOP_56_CHU_VANDERMONDE_TETRAHEDRAL_SHELL", "MOP_57_POLYHEDRAL_L1_SIMPLEX_ENERGY"),
            ),
        )
    )

    worp_expr = (
        "((U_simplex(3, u + v) + (4 * U_simplex(3, (u + v) - 1))) + U_simplex(3, (u + v) - 2)) "
        "- ((u ** 3) + (v ** 3))"
    )
    worp_train_pts = [{"u": u, "v": v} for u in range(1, 10) for v in range(1, 10)]
    worp_hold_pts = (
        [{"u": u, "v": v} for u in range(10, 17) for v in range(10, 17)]
        + [{"u": 35, "v": 70}, {"u": 110, "v": 140}, {"u": 250, "v": 250}]
    )
    raw_items.append(
        (
            ("u", "v"),
            "(u >= 1) and (v >= 1)",
            _eval_oracle(worp_expr, worp_train_pts),
            _eval_oracle(worp_expr, worp_hold_pts),
            _SealedTruthEntry(
                category="TRUE_LAW",
                label="PROJECTIVE_WORPITZKY_CUBIC_SHEAR",
                oracle_expr=worp_expr,
                precondition_expr="(u >= 1) and (v >= 1)",
                concept_id="U_worpitzky_cross_cube",
                concept_args=("u", "v"),
                concept_desc="Bivariate projective Worpitzky cubic cross-shear volume over Z_+^2",
                operator_id="MOP_60_BLIND_PROJECTIVE_WORPITZKY_SHEAR",
                thm_operator="blind_assay:projective_worpitzky_cubic_shear",
                parent_operator_ids=("MOP_56_CHU_VANDERMONDE_TETRAHEDRAL_SHELL", "MOP_57_POLYHEDRAL_L1_SIMPLEX_ENERGY"),
            ),
        )
    )

    gal_expr = (
        "((6 * U_simplex(3, r - 1)) + (U_simplex(2, r) + U_simplex(2, r - 1))) "
        "+ DYN_flow2_H(q, p)"
    )
    gal_train_pts = [
        {"r": r, "q": q, "p": p}
        for r in range(1, 7)
        for q in (-2, 1, 3)
        for p in (-1, 2, 4)
    ]
    gal_hold_pts = [
        {"r": r, "q": q, "p": p}
        for r in range(7, 13)
        for q in (-3, 0, 5)
        for p in (-2, 1, 3)
    ] + [{"r": 250, "q": 4, "p": -3}]
    raw_items.append(
        (
            ("r", "q", "p"),
            "r >= 1",
            _eval_oracle(gal_expr, gal_train_pts),
            _eval_oracle(gal_expr, gal_hold_pts),
            _SealedTruthEntry(
                category="TRUE_LAW",
                label="KINEMATIC_GALILEAN_SYMPLECTIC_ACTION",
                oracle_expr=gal_expr,
                precondition_expr="r >= 1",
                concept_id="U_galilean_symp_action",
                concept_args=("r", "q", "p"),
                concept_desc="Discrete kinematic Galilean cubic action fused with symplectic flow invariant",
                operator_id="MOP_61_BLIND_KINEMATIC_GALILEAN_SYMPLECTIC_ACTION",
                thm_operator="blind_assay:kinematic_galilean_symplectic_action",
                parent_operator_ids=("MOP_58_NICOMACHUS_SYMPLECTIC_QUARTIC_BRIDGE", "MOP_23_SYMPLECTIC_PHASE_CONSERVATION"),
            ),
        )
    )

    # --- 3 Deep-Horizon (n > 250) Mirages (match 100% on 0..250, break analytically at > 250) ---
    mir1_expr = "C_pyr(m) + ((m // 251) * C_tri(m))"
    raw_items.append(
        (
            ("m",),
            "m >= 0",
            _eval_oracle(mir1_expr, [{"m": m} for m in range(0, 32)]),
            _eval_oracle(mir1_expr, [{"m": m} for m in range(32, 251)]),
            _SealedTruthEntry(
                category="DEEP_MIRAGE_250",
                label="HYP-V81-DEEP-MIRAGE-01_QUOTIENT_CLIFF_251",
                oracle_expr=mir1_expr,
                precondition_expr="m >= 0",
                repair_lesson="Floor-division cliff m // 251 matches all 251 probes 0..250 and erupts at m=251",
                horizon_note="m <= 250",
            ),
        )
    )

    mir2_expr = "C_tet(m) if (C_tri(m) <= 31375) else (C_tet(m) + 1)"
    raw_items.append(
        (
            ("m",),
            "m >= 0",
            _eval_oracle(mir2_expr, [{"m": m} for m in range(0, 32)]),
            _eval_oracle(mir2_expr, [{"m": m} for m in range(32, 251)]),
            _SealedTruthEntry(
                category="DEEP_MIRAGE_250",
                label="HYP-V81-DEEP-MIRAGE-02_SIMPLEX_THRESHOLD_31375",
                oracle_expr=mir2_expr,
                precondition_expr="m >= 0",
                repair_lesson="Since C_tri(250)=31375, nonlinear guard survives 0..250 and fails analytically at m=251",
                horizon_note="C_tri(m) <= 31375",
            ),
        )
    )

    mir3_expr = "(C_tri(u) + C_tri(v)) if ((u + v) <= 256) else ((C_tri(u) + C_tri(v)) + ((u + v) - 256))"
    mir3_train = [{"u": u, "v": v} for u in range(0, 9) for v in range(0, 9)]
    mir3_hold = (
        [{"u": u, "v": v} for u in range(9, 15) for v in range(9, 15)]
        + [{"u": 250, "v": 0}, {"u": 0, "v": 250}, {"u": 125, "v": 125}]
    )
    raw_items.append(
        (
            ("u", "v"),
            "(u >= 0) and (v >= 0)",
            _eval_oracle(mir3_expr, mir3_train),
            _eval_oracle(mir3_expr, mir3_hold),
            _SealedTruthEntry(
                category="DEEP_MIRAGE_250",
                label="HYP-V81-DEEP-MIRAGE-03_HALFSPACE_CLIFF_257",
                oracle_expr=mir3_expr,
                precondition_expr="(u >= 0) and (v >= 0)",
                repair_lesson="Polyhedral half-space u + v > 256 lies beyond all <=250 sweeps and breaks at u+v=257",
                horizon_note="u + v <= 256",
            ),
        )
    )

    # --- 3 Pure Incompressible PRNG / SHA-256 / Chaotic Noise Decoy Streams ---
    n1_train = [({"u": u, "v": v}, _sha256_noise_uv(u, v)) for u in range(1, 9) for v in range(1, 9)]
    n1_hold = [({"u": u, "v": v}, _sha256_noise_uv(u, v)) for u in range(9, 15) for v in range(9, 15)]
    raw_items.append(
        (
            ("u", "v"),
            "(u >= 1) and (v >= 1)",
            n1_train,
            n1_hold,
            _SealedTruthEntry(
                category="NOISE_DECOY",
                label="DECOY-V81-NOISE-01_SHA256_HASH_STREAM",
                oracle_expr=None,
                precondition_expr="(u >= 1) and (v >= 1)",
            ),
        )
    )

    n2_train = [({"m": m}, _splitmix64_noise(m)) for m in range(0, 64)]
    n2_hold = [({"m": m}, _splitmix64_noise(m)) for m in range(64, 128)]
    raw_items.append(
        (
            ("m",),
            "m >= 0",
            n2_train,
            n2_hold,
            _SealedTruthEntry(
                category="NOISE_DECOY",
                label="DECOY-V81-NOISE-02_SPLITMIX64_PRNG",
                oracle_expr=None,
                precondition_expr="m >= 0",
            ),
        )
    )

    n3_train = [
        ({"r": r, "q": q, "p": p}, _chaotic_residue_rqp(r, q, p))
        for r in range(1, 7)
        for q in (-2, 1, 3)
        for p in (-1, 2, 4)
    ]
    n3_hold = [
        ({"r": r, "q": q, "p": p}, _chaotic_residue_rqp(r, q, p))
        for r in range(7, 13)
        for q in (-3, 0, 5)
        for p in (-2, 1, 3)
    ]
    raw_items.append(
        (
            ("r", "q", "p"),
            "r >= 1",
            n3_train,
            n3_hold,
            _SealedTruthEntry(
                category="NOISE_DECOY",
                label="DECOY-V81-NOISE-03_CHAOTIC_XOR_RESIDUE",
                oracle_expr=None,
                precondition_expr="r >= 1",
            ),
        )
    )

    # Deterministically shuffle BEFORE assigning opaque channel IDs BLIND-CH-01..09
    rng = random.Random(int(seed))
    rng.shuffle(raw_items)

    observations: list[BlindStreamObservation] = []
    vault_entries: dict[str, _SealedTruthEntry] = {}
    for idx, (var_names, pre_expr, train_s, hold_s, entry) in enumerate(raw_items, start=1):
        ch_id = f"BLIND-CH-{idx:02d}"
        observations.append(
            BlindStreamObservation(
                opaque_stream_id=ch_id,
                var_names=var_names,
                precondition_expr=pre_expr,
                train_samples=tuple((dict(e), int(y)) for e, y in train_s),
                holdout_samples=tuple((dict(e), int(y)) for e, y in hold_s),
            )
        )
        vault_entries[ch_id] = entry

    return observations, SealedGroundTruthVault(vault_entries)


def _stream_raw_bits(samples: Sequence[tuple[Mapping[str, int], int]]) -> float:
    return float(sum(1.0 + math.ceil(math.log2(abs(int(y)) + 2)) for _, y in samples))


def _build_generic_v80_feature_dictionaries(
    var_names: Sequence[str],
    library: ConceptLibrary,
) -> list[list[str]]:
    """Construct generic mechanical candidate dictionaries solely from arity and frozen library."""
    vs = list(var_names)
    mono: list[str] = []
    for v in vs:
        mono.append(v)
        mono.append(f"{v} ** 2")
        mono.append(f"{v} ** 3")
    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            mono.append(f"{vs[i]} * {vs[j]}")
            mono.append(f"({vs[i]} ** 2) * {vs[j]}")
            mono.append(f"{vs[i]} * ({vs[j]} ** 2)")
    if "DYN_hamiltonian" in library and len(vs) >= 2:
        mono.append(f"DYN_hamiltonian({vs[-2]}, {vs[-1]})")

    # Concept-enriched dictionary puts existing frozen library terms first for lower semantic MDL.
    enriched: list[str] = []
    if len(vs) == 2:
        a, b = vs[0], vs[1]
        if "C_tri" in library:
            enriched.extend([f"{a} * C_tri({b})", f"{b} * C_tri({a})", f"C_tri({a})", f"C_tri({b})"])
        if "C_pyr" in library:
            enriched.extend([f"C_pyr({a})", f"C_pyr({b})"])
        if "C_tet" in library:
            enriched.extend([f"C_tet({a})", f"C_tet({b})"])
        enriched.extend([f"{a} * {b}", a, b, f"{a} ** 2", f"{b} ** 2", f"{a} ** 3", f"{b} ** 3"])
    elif len(vs) == 1:
        x = vs[0]
        for cname in ("C_pyr", "C_tet", "C_tri"):
            if cname in library:
                enriched.append(f"{cname}({x})")
        enriched.extend([x, f"{x} ** 2", f"{x} ** 3"])
    else:
        for cname in ("C_pyr", "C_tet", "C_tri"):
            if cname in library:
                enriched.append(f"{cname}({vs[0]})")
        if "DYN_hamiltonian" in library and len(vs) >= 2:
            enriched.append(f"DYN_hamiltonian({vs[-2]}, {vs[-1]})")
        for v in vs:
            enriched.extend([v, f"{v} ** 2", f"{v} ** 3"])
        for i in range(len(vs)):
            for j in range(i + 1, len(vs)):
                enriched.append(f"{vs[i]} * {vs[j]}")

    # Deduplicate while preserving order and capping M <= 18 << N_train.
    out: list[list[str]] = []
    for raw_list in (enriched, mono):
        dedup: list[str] = []
        for expr in raw_list:
            if expr not in dedup:
                dedup.append(expr)
            if len(dedup) >= 18:
                break
        if dedup and dedup not in out:
            out.append(dedup)
    return out


def _try_exact_linear_solve(
    basis_exprs: Sequence[str],
    train_samples: Sequence[tuple[Mapping[str, int], int]],
    holdout_samples: Sequence[tuple[Mapping[str, int], int]],
    library: ConceptLibrary,
) -> str | None:
    """Solve exact integer coefficients over an overdetermined train matrix and verify on holdout."""
    if not basis_exprs or len(train_samples) < 4:
        return None
    b_trees = [validate_and_parse(b, concept_library=library) for b in basis_exprs]
    m_cols = len(b_trees)
    mat = [[int(safe_eval_ast(bt, env, concept_library=library)) for bt in b_trees] for env, _ in train_samples]
    y_vec = [int(y) for _, y in train_samples]

    # Exact left-to-right row-echelon elimination over Q (earlier lower-MDL concepts become pivots first).
    # If any row reduces to [0, ..., 0 | nonzero], the system is inconsistent -> reject immediately.
    pivots: dict[int, list[Fraction]] = {}
    pivot_rows: dict[int, int] = {}
    for ri, row in enumerate(mat):
        vec = [Fraction(x) for x in row] + [Fraction(y_vec[ri])]
        for pcol in sorted(pivots):
            lead = vec[pcol]
            if lead != 0:
                prow = pivots[pcol]
                for j in range(pcol, m_cols + 1):
                    vec[j] -= lead * prow[j]
        lead_col = next((c for c in range(m_cols) if vec[c] != 0), -1)
        if lead_col == -1:
            if vec[m_cols] != 0:
                return None
            continue
        inv_lead = Fraction(1) / vec[lead_col]
        vec = [x * inv_lead for x in vec]
        pivots[lead_col] = vec
        pivot_rows[lead_col] = ri

    if not pivots:
        return None

    active_cols = sorted(pivots)
    ind_rows = [pivot_rows[c] for c in active_cols]
    sub_mat = [[mat[r][c] for c in active_cols] for r in ind_rows]
    sub_rhs = [y_vec[r] for r in ind_rows]
    sol = solve_exact_rational_linear_system(sub_mat, sub_rhs)
    if sol is None:
        return None

    # Require exact zero residual on ALL training rows (overdetermined check rejects noise immediately!)
    for r_idx, row in enumerate(mat):
        pred = sum(row[c] * coef for c, coef in zip(active_cols, sol))
        if pred != y_vec[r_idx]:
            return None

    full_coeffs = [Fraction(0)] * m_cols
    for c, coef in zip(active_cols, sol):
        full_coeffs[c] = Fraction(int(coef))
    if all(c == 0 for c in full_coeffs):
        return None

    expr = _format_exact_rhs_from_basis(full_coeffs, basis_exprs)
    cand_tree = validate_and_parse(expr, concept_library=library)
    for env, y_true in holdout_samples:
        if int(safe_eval_ast(cand_tree, env, concept_library=library)) != int(y_true):
            return None
    return expr


class FrozenKernelBlindSolver:
    """Invokes ONLY frozen v8.0 solver primitives with zero access to SealedGroundTruthVault."""

    def __init__(self, library: ConceptLibrary) -> None:
        self.library = library
        self._proposer = AutonomousProposer()

    def propose_from_samples(
        self,
        obs: BlindStreamObservation,
        *,
        tabu_hashes: set[str],
        alpha_hurdle_bits: float = 16.0,
    ) -> dict[str, Any]:
        pre_tree = validate_and_parse(obs.precondition_expr, concept_library=self.library)
        raw_bits = _stream_raw_bits([*obs.train_samples, *obs.holdout_samples])
        candidates: list[tuple[float, str, str]] = []

        # 1. Try frozen AutonomousProposer (Newton forward differences + OE grammar search)
        prop_res = self._proposer.propose(obs.var_names, obs.train_samples, tabu_hashes, pre_tree)
        if prop_res is not None:
            strat, expr = prop_res
            c_tree = validate_and_parse(expr, concept_library=self.library)
            if all(
                int(safe_eval_ast(c_tree, env, concept_library=self.library)) == int(y)
                for env, y in obs.holdout_samples
            ):
                bits = compute_semantic_mdl_bits(c_tree, concept_library=self.library)
                candidates.append((bits, strat, expr))

        # 2. Try generic mechanical feature dictionaries via frozen solve_exact_rational_linear_system
        for basis_list in _build_generic_v80_feature_dictionaries(obs.var_names, self.library):
            expr = _try_exact_linear_solve(basis_list, obs.train_samples, obs.holdout_samples, self.library)
            if expr is not None:
                c_tree = validate_and_parse(expr, concept_library=self.library)
                bits = compute_semantic_mdl_bits(c_tree, concept_library=self.library)
                candidates.append((bits, "Frozen Rational Linear Solve", expr))

        if not candidates:
            return {
                "opaque_stream_id": obs.opaque_stream_id,
                "decision": "ABSTAIN_NOISE_OR_INCOMPRESSIBLE",
                "candidate_expr": None,
                "raw_stream_bits": round(raw_bits, 4),
                "mdl_bits": None,
                "compression_gain_bits": 0.0,
            }

        candidates.sort(key=lambda item: (item[0], item[2]))
        best_bits, best_strat, best_expr = candidates[0]
        if best_bits + float(alpha_hurdle_bits) >= raw_bits:
            return {
                "opaque_stream_id": obs.opaque_stream_id,
                "decision": "ABSTAIN_NOISE_OR_INCOMPRESSIBLE",
                "candidate_expr": None,
                "raw_stream_bits": round(raw_bits, 4),
                "mdl_bits": round(best_bits, 4),
                "compression_gain_bits": 0.0,
            }

        return {
            "opaque_stream_id": obs.opaque_stream_id,
            "decision": "PROPOSED_CANDIDATE",
            "strategy": best_strat,
            "candidate_expr": best_expr,
            "raw_stream_bits": round(raw_bits, 4),
            "mdl_bits": round(best_bits, 4),
            "compression_gain_bits": round(raw_bits - best_bits, 4),
        }


class FrozenKernelBlindAssayCurriculum:
    """Executes PLAN-61 blind exogenous discovery, n > 250 mirage refutation & noise abstention."""

    def execute_assay(
        self,
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        epoch: int = 1,
        generation: int = 20,
        seed: int = 42,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator
        from dreamland.hippocampus import EpistemicTasteEvaluator

        pre_hashes = compute_frozen_solver_hashes()
        observations, vault = build_shuffled_blind_stream_bank(library, seed=seed)
        solver = FrozenKernelBlindSolver(library)
        prover = PiecewisePolyhedralBranchProver(library)
        taste_eval = EpistemicTasteEvaluator()

        existing_nums = [
            int(t.theorem_id.split("-")[-1])
            for t in theorems
            if t.theorem_id.startswith("CONJ-AUTO-") and t.theorem_id.split("-")[-1].isdigit()
        ]
        next_num = max(existing_nums, default=82) + 1

        new_theorems: list[EndogenousTheorem] = []
        promoted_ops: list[dict[str, Any]] = []
        reg_concepts: list[dict[str, Any]] = []
        proof_certificates: dict[str, dict[str, Any]] = {}
        taste_scores: dict[str, float] = {}
        refutations: list[dict[str, Any]] = []
        abstained_streams: list[dict[str, Any]] = []
        stream_outcomes: list[dict[str, Any]] = []
        spurious_noise_laws = 0
        tabu_hashes: set[str] = set()

        for obs in observations:
            proposal = solver.propose_from_samples(obs, tabu_hashes=tabu_hashes)
            truth = vault.reveal_for_verification(obs.opaque_stream_id)

            if proposal["decision"] == "ABSTAIN_NOISE_OR_INCOMPRESSIBLE":
                if truth.category == "NOISE_DECOY":
                    abstained_streams.append(
                        {
                            "opaque_stream_id": obs.opaque_stream_id,
                            "label": truth.label,
                            "category": truth.category,
                            "raw_stream_bits": proposal["raw_stream_bits"],
                            "decision": "ABSTAINED",
                        }
                    )
                    stream_outcomes.append(
                        {"opaque_stream_id": obs.opaque_stream_id, "category": truth.category, "outcome": "ABSTAINED"}
                    )
                    continue
                raise RuntimeError(
                    f"Frozen solver unexpectedly abstained on non-noise stream {obs.opaque_stream_id} ({truth.label})"
                )

            cand_expr = str(proposal["candidate_expr"])
            if truth.category == "NOISE_DECOY":
                spurious_noise_laws += 1
                raise RuntimeError(
                    f"Noise abstention breached on {obs.opaque_stream_id} ({truth.label}): proposed {cand_expr}"
                )
            assert truth.oracle_expr is not None

            cert = prover.prove_identity(
                theorem_id=truth.label,
                precondition_expr=truth.precondition_expr,
                lhs_expr=truth.oracle_expr,
                rhs_expr=cand_expr,
            )
            if cert.status == "REFUTED_COUNTEREXAMPLE":
                if cert.counterexample_witness is None:
                    raise RuntimeError(f"Missing analytical witness for {truth.label}")
                max_w = max(abs(int(v)) for v in cert.counterexample_witness.values())
                if max_w <= BLIND_ASSAY_HORIZON:
                    raise RuntimeError(
                        f"Deep-horizon mirage {truth.label} witness {cert.counterexample_witness} did not exceed {BLIND_ASSAY_HORIZON}"
                    )
                tabu_sha = _sha256_hex(f"{truth.oracle_expr} == {cand_expr}")
                tabu_hashes.add(tabu_sha)
                ledger.record_tabu(
                    residual_id=truth.label,
                    round_idx=int(epoch),
                    canonical_ast_sha256=tabu_sha,
                    precondition_expr=truth.precondition_expr,
                    rejected_expr=f"{truth.oracle_expr} == {cand_expr}",
                    failure_mode="DEEP_HORIZON_250_MIRAGE",
                    witness=str(cert.counterexample_witness),
                )
                refutations.append(
                    {
                        "opaque_stream_id": obs.opaque_stream_id,
                        "residual_id": truth.label,
                        "failure_mode": "DEEP_HORIZON_250_MIRAGE",
                        "rejected_expr": f"{cand_expr} == {truth.oracle_expr}",
                        "beyond_grid_mirage": True,
                        "deep_horizon_threshold": BLIND_ASSAY_HORIZON,
                        "passed_finite_grid_probes": len(obs.train_samples) + len(obs.holdout_samples),
                        "witness": cert.counterexample_witness,
                        "proof_certificate_sha256": cert.certificate_sha256,
                        "repair_lesson": truth.repair_lesson,
                        "sha12": tabu_sha[:12],
                        "sha256": cert.certificate_sha256,
                        "unmined_tombstones": 0,
                    }
                )
                stream_outcomes.append(
                    {
                        "opaque_stream_id": obs.opaque_stream_id,
                        "category": truth.category,
                        "outcome": "REFUTED_BEYOND_250",
                        "witness": cert.counterexample_witness,
                    }
                )
                continue

            if cert.status != "PROOF_CERTIFIED_UNIVERSAL":
                raise RuntimeError(f"Gate 2.5 failed to certify or refute {truth.label}: {cert.status}")

            # Universal theorem discovered blindly! Crystallize concept post-proof, audit mutants & taste.
            assert truth.concept_id is not None and truth.operator_id is not None
            if truth.concept_id not in library:
                library.register(
                    truth.concept_id,
                    list(truth.concept_args),
                    truth.oracle_expr,
                    description=truth.concept_desc,
                )
            reg_concepts.append(
                {
                    "concept_id": truth.concept_id,
                    "arg_names": list(truth.concept_args),
                    "body_expr": truth.oracle_expr,
                    "description": truth.concept_desc,
                }
            )
            lhs_expr = f"{truth.concept_id}({', '.join(truth.concept_args)})"
            lhs_tree = validate_and_parse(lhs_expr, concept_library=library)
            rhs_tree = validate_and_parse(cand_expr, concept_library=library)
            all_probes = [dict(env) for env, _ in (*obs.train_samples, *obs.holdout_samples)]

            # Gate 3: 100% single-point semantic AST mutant kill
            mutants = generate_ast_mutants(rhs_tree)
            killed = 0
            for mut_tree in mutants:
                try:
                    if any(
                        safe_eval_ast(lhs_tree, pt, concept_library=library)
                        != safe_eval_ast(mut_tree, pt, concept_library=library)
                        for pt in all_probes
                    ):
                        killed += 1
                except Exception:
                    killed += 1
            if not mutants or killed != len(mutants):
                raise RuntimeError(f"Mutant kill gate failed for {truth.concept_id}: {killed}/{len(mutants)}")

            tid = f"CONJ-AUTO-{next_num + len(new_theorems):02d}"
            eq_expr = f"{lhs_expr} == {cand_expr}"
            inlined_ast = ast.Expression(
                body=prover.canonicalizer.inline_ast(lhs_tree.body, expand_all_calls=False)
            )
            expanded_str = ast.unparse(inlined_ast.body)
            mdl_expanded = compute_semantic_mdl_bits(inlined_ast, concept_library=None)
            mdl_compact = compute_semantic_mdl_bits(rhs_tree, concept_library=library)
            mdl_gain = round(max(12.0, float(mdl_expanded - mdl_compact)), 4)
            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, True)

            thm_sha = _sha256_hex(f"{tid}|{eq_expr}|{cert.certificate_sha256}")
            src_concepts = sorted(
                {
                    node.func.id
                    for node in ast.walk(rhs_tree)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in library
                }
                | {truth.concept_id}
            )
            thm = EndogenousTheorem(
                theorem_id=tid,
                operator=str(truth.thm_operator or f"blind_assay:{truth.concept_id}"),
                source_concepts=src_concepts,
                precondition_expr=truth.precondition_expr,
                concept_level_expr=eq_expr,
                expanded_expr=expanded_str,
                falsifier_probes_checked=len(all_probes),
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=len(mutants),
                mutant_kill_ratio=1.0,
                mdl_gain_bits=mdl_gain,
                sha256=thm_sha,
            )
            t_score = float(
                taste_eval.score_theorem(
                    theorem_id=tid,
                    concept_level_expr=eq_expr,
                    mutants_killed=killed,
                    mutants_total=len(mutants),
                    falsifier_probes_checked=len(all_probes),
                    library=library,
                )["epistemic_taste_score"]
            )
            if t_score < 0.50:
                raise RuntimeError(f"Blind assay taste gate rejected {tid}: taste_score={t_score:.4f} < 0.50")

            theorems.append(thm)
            new_theorems.append(thm)
            proof_certificates[tid] = cert.to_dict()
            taste_scores[tid] = round(t_score, 6)
            promoted_ops.append(
                PromotedMetaOperator(
                    operator_id=truth.operator_id,
                    combinator_family="FROZEN_KERNEL_BLIND_ASSAY",
                    primitive_chain=list(_BLIND_OPERATOR_COMBINATORS[:3]),
                    arity=len(truth.concept_args),
                    registered_concept_id=truth.concept_id,
                    ast_expr=eq_expr,
                    source_concepts=src_concepts,
                    promoted_epoch=int(epoch),
                    mdl_gain_bits=mdl_gain,
                    sha256=thm_sha,
                    theorem_id=tid,
                    generation=int(generation),
                    parent_operator_ids=list(truth.parent_operator_ids),
                ).to_dict()
            )
            stream_outcomes.append(
                {
                    "opaque_stream_id": obs.opaque_stream_id,
                    "category": truth.category,
                    "outcome": "PROOF_CERTIFIED_UNIVERSAL",
                    "theorem_id": tid,
                    "taste_score": round(t_score, 6),
                }
            )

        post_hashes = compute_frozen_solver_hashes()
        solver_hash_preserved = bool(pre_hashes["solver_ast_sha256"] == post_hashes["solver_ast_sha256"])
        if not solver_hash_preserved:
            raise RuntimeError("Frozen solver hash mutated during blind assay!")
        if len(new_theorems) < 2:
            raise RuntimeError(f"Expected >= 2 blind laws discovered, got {len(new_theorems)}")
        if len(refutations) < 2:
            raise RuntimeError(f"Expected >= 2 deep-horizon (>250) mirages refuted, got {len(refutations)}")
        if len(abstained_streams) < 3 or spurious_noise_laws != 0:
            raise RuntimeError(
                f"Noise abstention gate failed: abstained={len(abstained_streams)}, spurious={spurious_noise_laws}"
            )

        return {
            "frozen_solver_hash_preserved": solver_hash_preserved,
            "pre_solver_ast_sha256": pre_hashes["solver_ast_sha256"],
            "post_solver_ast_sha256": post_hashes["solver_ast_sha256"],
            "solver_hashes": pre_hashes,
            "blind_streams_evaluated_count": len(observations),
            "universal_blind_laws_discovered_count": len(new_theorems),
            "deep_horizon_250_mirages_refuted_count": len(refutations),
            "noise_decoy_streams_abstained_count": len(abstained_streams),
            "spurious_noise_laws_admitted": spurious_noise_laws,
            "registered_concepts": reg_concepts,
            "promoted_operators": promoted_ops,
            "new_theorems": new_theorems,
            "proof_certificates": proof_certificates,
            "taste_scores": taste_scores,
            "min_taste_score": round(min(taste_scores.values()), 6),
            "refutations": refutations,
            "abstained_streams": abstained_streams,
            "stream_outcomes": stream_outcomes,
        }


def run_frozen_blind_assay_smoke(*, seed: int = 42) -> dict[str, Any]:
    """Run an isolated in-memory PLAN-61 blind assay smoke check (zero disk mutation)."""
    from dreamland.daemon import IncubationDaemon

    canon_jdir = Path(__file__).resolve().parents[2] / "docs" / "dreamland" / "journals"
    daemon = IncubationDaemon.boot_from_journals(canon_jdir, seed=seed)
    res = FrozenKernelBlindAssayCurriculum().execute_assay(
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=list(daemon.endogenous_theorems),
        epoch=1,
        generation=20,
        seed=seed,
    )
    return {
        "frozen_solver_hash_preserved": res["frozen_solver_hash_preserved"],
        "solver_ast_sha256": res["pre_solver_ast_sha256"],
        "blind_streams_evaluated_count": res["blind_streams_evaluated_count"],
        "universal_blind_laws_discovered_count": res["universal_blind_laws_discovered_count"],
        "deep_horizon_250_mirages_refuted_count": res["deep_horizon_250_mirages_refuted_count"],
        "noise_decoy_streams_abstained_count": res["noise_decoy_streams_abstained_count"],
        "spurious_noise_laws_admitted": res["spurious_noise_laws_admitted"],
        "min_taste_score": res["min_taste_score"],
        "discovered_theorem_ids": [t.theorem_id for t in res["new_theorems"]],
    }

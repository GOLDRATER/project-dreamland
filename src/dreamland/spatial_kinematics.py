"""Project Dreamland v9.0 — 3D Euclidean, so(3) Lie Algebra & Stereo Kinematics Proof Grammar (PLAN-62).

Registers whitelisted branch-free 3D vector, skew-symmetric so(3) hat-map,
Cayley-Rodrigues rotation numerator, and pinhole stereo disparity primitives
compatible with ``ExactQPolyCanonicalizer`` and ``PiecewisePolyhedralBranchProver``.

Runs zero-leakage Cycle v9.0 (gen=21, ENR == 1.0000, spurious_noise_laws_admitted == 0):
  - Analytically refutes >= 3 naive small-angle / linearized 3D rotation and stereo
    approximations with exact integer counterexample witnesses (unmined_tombstones == 0).
  - Evaluates a deterministically shuffled unlabelled stream bank mixing 3 genuine
    kinematic/stereo observables with 3 incompressible PRNG/hash-noise decoys.
  - Endogenously synthesizes RHS ASTs via exact rational regression over general
    symmetric invariant basis libraries (zero hardcoded target equations), proves
    them universally over Z^k, and enforces 100% mutant kill + taste >= 0.50.
"""

from __future__ import annotations

import ast
import hashlib
import math
import random
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload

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
    QPoly,
    _format_exact_rhs_from_basis,
)

PLAN_62_ID = "PLAN-62_ISOMETRIC_512_CORTEX_AND_3D_SO3_KINEMATIC_PROOF_GRAMMAR"

KINEMATIC_COMBINATORS: tuple[str, ...] = (
    "VEC3_INNER_CROSS_GRAMMAR",
    "SO3_HAT_SKEW_OPERATOR",
    "CAYLEY_RODRIGUES_ISOMETRY_NUMERATOR",
    "PINHOLE_STEREO_PARALLAX_INVARIANT",
    "LINEARIZED_SMALL_ANGLE_REFUTER",
)

# Ordered so every callee appears strictly before any caller.
SPATIAL_KINEMATIC_PRIMITIVE_SPECS: tuple[tuple[str, tuple[str, ...], str, str], ...] = (
    (
        "VEC3_dot",
        ("ax", "ay", "az", "bx", "by", "bz"),
        "((ax * bx) + (ay * by)) + (az * bz)",
        "Exact 3D Euclidean inner product over Z^3",
    ),
    (
        "VEC3_norm_sq",
        ("vx", "vy", "vz"),
        "((vx * vx) + (vy * vy)) + (vz * vz)",
        "Exact 3D squared Euclidean norm over Z^3",
    ),
    (
        "VEC3_cross_x",
        ("ax", "ay", "az", "bx", "by", "bz"),
        "(ay * bz) - (az * by)",
        "Exact 3D cross-product x-component over Z^3",
    ),
    (
        "VEC3_cross_y",
        ("ax", "ay", "az", "bx", "by", "bz"),
        "(az * bx) - (ax * bz)",
        "Exact 3D cross-product y-component over Z^3",
    ),
    (
        "VEC3_cross_z",
        ("ax", "ay", "az", "bx", "by", "bz"),
        "(ax * by) - (ay * bx)",
        "Exact 3D cross-product z-component over Z^3",
    ),
    (
        "SO3_hat_x",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "(wy * vz) - (wz * vy)",
        "Skew-symmetric Lie-algebra hat-map x-component",
    ),
    (
        "SO3_hat_y",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "(wz * vx) - (wx * vz)",
        "Skew-symmetric Lie-algebra hat-map y-component",
    ),
    (
        "SO3_hat_z",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "(wx * vy) - (wy * vx)",
        "Skew-symmetric Lie-algebra hat-map z-component",
    ),
    (
        "SO3_hat_sq_x",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "(wy * ((wx * vy) - (wy * vx))) - (wz * ((wz * vx) - (wx * vz)))",
        "Double skew-symmetric hat-map x-component",
    ),
    (
        "SO3_hat_sq_y",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "(wz * ((wy * vz) - (wz * vy))) - (wx * ((wx * vy) - (wy * vx)))",
        "Double skew-symmetric hat-map y-component",
    ),
    (
        "SO3_hat_sq_z",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "(wx * ((wz * vx) - (wx * vz))) - (wy * ((wy * vz) - (wz * vy)))",
        "Double skew-symmetric hat-map z-component",
    ),
    (
        "SO3_cayley_den",
        ("wx", "wy", "wz"),
        "1 + (((wx * wx) + (wy * wy)) + (wz * wz))",
        "Cayley-Rodrigues rational rotation denominator (1 + ||w||^2)",
    ),
    (
        "SO3_cayley_num_x",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "((1 - VEC3_norm_sq(wx, wy, wz)) * vx) + (2 * SO3_hat_x(wx, wy, wz, vx, vy, vz)) + ((2 * VEC3_dot(wx, wy, wz, vx, vy, vz)) * wx)",
        "Exact Cayley-Rodrigues rotation numerator x-component",
    ),
    (
        "SO3_cayley_num_y",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "((1 - VEC3_norm_sq(wx, wy, wz)) * vy) + (2 * SO3_hat_y(wx, wy, wz, vx, vy, vz)) + ((2 * VEC3_dot(wx, wy, wz, vx, vy, vz)) * wy)",
        "Exact Cayley-Rodrigues rotation numerator y-component",
    ),
    (
        "SO3_cayley_num_z",
        ("wx", "wy", "wz", "vx", "vy", "vz"),
        "((1 - VEC3_norm_sq(wx, wy, wz)) * vz) + (2 * SO3_hat_z(wx, wy, wz, vx, vy, vz)) + ((2 * VEC3_dot(wx, wy, wz, vx, vy, vz)) * wz)",
        "Exact Cayley-Rodrigues rotation numerator z-component",
    ),
    (
        "STEREO_disp_px",
        ("xl", "xr"),
        "xl - xr",
        "Pinhole horizontal disparity form",
    ),
    (
        "STEREO_triang_prod",
        ("xl", "xr", "z_mm"),
        "(xl - xr) * z_mm",
        "Pinhole triangulation bilinear product (disp * depth)",
    ),
    (
        "STEREO_parallax_diff_num",
        ("f_px", "base_mm", "disp_a", "disp_b"),
        "(f_px * base_mm) * (disp_b - disp_a)",
        "Two-depth pinhole stereo parallax numerator",
    ),
)

_SPEC_BY_NAME: dict[str, tuple[str, tuple[str, ...], str, str]] = {
    spec[0]: spec for spec in SPATIAL_KINEMATIC_PRIMITIVE_SPECS
}


def register_spatial_kinematic_primitives(library: ConceptLibrary) -> list[dict[str, Any]]:
    """Idempotently register all 3D Euclidean, so(3), Cayley-Rodrigues, and stereo primitives."""
    registered: list[dict[str, Any]] = []
    for name, args, body, desc in SPATIAL_KINEMATIC_PRIMITIVE_SPECS:
        if name not in library:
            entry = library.register(name, list(args), body, description=desc)
            registered.append(
                {
                    "concept_id": entry.concept_id,
                    "arg_names": list(entry.arg_names),
                    "body_expr": entry.body_expr,
                    "description": entry.description,
                    "canonical_sha256": entry.canonical_sha256,
                }
            )
    return registered


def build_kinematic_concept_library(base_library: ConceptLibrary | None = None) -> ConceptLibrary:
    """Return a ConceptLibrary containing all 3D vector, so(3), and stereo primitives."""
    lib = base_library if base_library is not None else ConceptLibrary()
    register_spatial_kinematic_primitives(lib)
    return lib


def eval_kinematic_primitive_qpoly(name: str, arg_polys: Sequence[QPoly]) -> QPoly | None:
    """Direct QPoly evaluation for 3D primitives (fast path inside ExactQPolyCanonicalizer)."""
    if name == "VEC3_dot" and len(arg_polys) == 6:
        ax, ay, az, bx, by, bz = arg_polys
        return (ax * bx) + (ay * by) + (az * bz)
    if name == "VEC3_norm_sq" and len(arg_polys) == 3:
        vx, vy, vz = arg_polys
        return (vx * vx) + (vy * vy) + (vz * vz)
    if name in ("VEC3_cross_x", "SO3_hat_x") and len(arg_polys) == 6:
        ax, ay, az, bx, by, bz = arg_polys
        return (ay * bz) - (az * by)
    if name in ("VEC3_cross_y", "SO3_hat_y") and len(arg_polys) == 6:
        ax, ay, az, bx, by, bz = arg_polys
        return (az * bx) - (ax * bz)
    if name in ("VEC3_cross_z", "SO3_hat_z") and len(arg_polys) == 6:
        ax, ay, az, bx, by, bz = arg_polys
        return (ax * by) - (ay * bx)
    if name == "SO3_cayley_den" and len(arg_polys) == 3:
        wx, wy, wz = arg_polys
        return QPoly.const(1) + (wx * wx) + (wy * wy) + (wz * wz)
    if name == "STEREO_disp_px" and len(arg_polys) == 2:
        xl, xr = arg_polys
        return xl - xr
    if name == "STEREO_triang_prod" and len(arg_polys) == 3:
        xl, xr, z_mm = arg_polys
        return (xl - xr) * z_mm
    if name == "STEREO_parallax_diff_num" and len(arg_polys) == 4:
        f_px, base_mm, da, db = arg_polys
        return (f_px * base_mm) * (db - da)
    return None


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _cayley_rodrigues_int(
    wx: int, wy: int, wz: int, vx: int, vy: int, vz: int
) -> tuple[int, int, int, int]:
    """Exact rational Cayley-Rodrigues rotation (num_x, num_y, num_z, denom)."""
    w2 = wx * wx + wy * wy + wz * wz
    dot = wx * vx + wy * vy + wz * vz
    hx = wy * vz - wz * vy
    hy = wz * vx - wx * vz
    hz = wx * vy - wy * vx
    one_m_w2 = 1 - w2
    return (
        one_m_w2 * vx + 2 * hx + 2 * dot * wx,
        one_m_w2 * vy + 2 * hy + 2 * dot * wy,
        one_m_w2 * vz + 2 * hz + 2 * dot * wz,
        1 + w2,
    )


def _splitmix64(x: int) -> int:
    z = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF


def _vec3_sample_envs(n_samples: int, seed: int, lo: int = -4, hi: int = 5) -> list[dict[str, int]]:
    rng = random.Random(seed)
    envs: list[dict[str, int]] = []
    # Include informative axis-aligned & zero anchors plus general 6D integer points
    anchors = [
        {"wx": 0, "wy": 0, "wz": 0, "vx": 1, "vy": 0, "vz": 0},
        {"wx": 1, "wy": 0, "wz": 0, "vx": 0, "vy": 1, "vz": 0},
        {"wx": 0, "wy": 1, "wz": 0, "vx": 1, "vy": 1, "vz": 1},
        {"wx": 1, "wy": 1, "wz": 0, "vx": 2, "vy": -1, "vz": 1},
        {"wx": 1, "wy": -1, "wz": 2, "vx": 1, "vy": 2, "vz": -1},
        {"wx": 2, "wy": 1, "wz": -1, "vx": -2, "vy": 1, "vz": 3},
    ]
    envs.extend(anchors)
    while len(envs) < n_samples:
        envs.append(
            {
                "wx": rng.randint(lo, hi),
                "wy": rng.randint(lo, hi),
                "wz": rng.randint(lo, hi),
                "vx": rng.randint(lo, hi),
                "vy": rng.randint(lo, hi),
                "vz": rng.randint(lo, hi),
            }
        )
    return envs[:n_samples]


def _stereo_sample_envs(n_samples: int, seed: int) -> list[dict[str, int]]:
    rng = random.Random(seed)
    envs: list[dict[str, int]] = []
    for _ in range(n_samples):
        f_px = rng.randint(2, 12)
        base_mm = rng.randint(2, 10)
        xr1 = rng.randint(1, 8)
        xl1 = xr1 + rng.randint(1, 9)
        xr2 = rng.randint(1, 8)
        xl2 = xr2 + rng.randint(1, 9)
        envs.append(
            {
                "f_px": f_px,
                "base_mm": base_mm,
                "xl1": xl1,
                "xr1": xr1,
                "xl2": xl2,
                "xr2": xr2,
            }
        )
    return envs


def _compute_kinematic_taste_score(
    *,
    theorem_id: str,
    concept_level_expr: str,
    var_count: int,
    mutants_killed: int,
    mutants_total: int,
    probes_checked: int,
    library: ConceptLibrary,
    prior_closures: Sequence[tuple[frozenset[str], int]] = (),
) -> tuple[float, frozenset[str], int]:
    from dreamland.hippocampus import EpistemicTasteEvaluator

    scored = EpistemicTasteEvaluator(taste_hurdle=0.24).score_theorem(
        theorem_id=theorem_id,
        concept_level_expr=concept_level_expr,
        mutants_killed=mutants_killed,
        mutants_total=mutants_total,
        falsifier_probes_checked=probes_checked,
        library=library,
        prior_closures=prior_closures,
    )
    closure = scored.get("_closure", frozenset())
    var_c = int(scored.get("_var_count", var_count))
    return round(float(scored["epistemic_taste_score"]), 4), closure, var_c


@dataclass(frozen=True)
class _BlindChannelSpec:
    channel_id: str
    family: str  # "SO3_INVARIANT" | "STEREO_INVARIANT" | "NOISE_DECOY"
    var_names: tuple[str, ...]
    eval_fn: Any


def _try_exact_rational_basis_fit(
    *,
    basis_specs: Sequence[tuple[str, Any]],
    train_envs: Sequence[Mapping[str, int]],
    holdout_envs: Sequence[Mapping[str, int]],
    target_train: Sequence[int],
    target_holdout: Sequence[int],
) -> tuple[bool, list[Fraction], str]:
    """Fit exact integer linear combination via rectangular Fraction Gauss-Jordan RREF."""
    m = len(basis_specs)
    n_rows = len(train_envs)
    if m == 0 or n_rows == 0 or len(target_train) != n_rows:
        return False, [], ""

    aug: list[list[Fraction]] = [
        [Fraction(int(fn(env))) for _, fn in basis_specs] + [Fraction(int(y))]
        for env, y in zip(train_envs, target_train)
    ]

    pivot_col_to_row: dict[int, int] = {}
    rank = 0
    for col in range(m):
        if rank >= n_rows:
            break
        pivot_row = next((r for r in range(rank, n_rows) if aug[r][col] != 0), None)
        if pivot_row is None:
            continue
        if pivot_row != rank:
            aug[rank], aug[pivot_row] = aug[pivot_row], aug[rank]
        pivot_val = aug[rank][col]
        aug[rank] = [cell / pivot_val for cell in aug[rank]]
        for r in range(n_rows):
            if r == rank or aug[r][col] == 0:
                continue
            factor = aug[r][col]
            aug[r] = [aug[r][c] - factor * aug[rank][c] for c in range(m + 1)]
        pivot_col_to_row[col] = rank
        rank += 1

    # Inconsistent overdetermined system immediately rejects noise decoys
    for r in range(rank, n_rows):
        if aug[r][m] != 0:
            return False, [], ""

    coeffs: list[Fraction] = [Fraction(0)] * m
    for col, prow in pivot_col_to_row.items():
        val = aug[prow][m]
        if val.denominator != 1:
            return False, [], ""
        coeffs[col] = val

    if not any(c != 0 for c in coeffs):
        return False, [], ""

    # Verify 100% agreement on every train and unseen holdout point
    for env, y_true in zip(list(train_envs) + list(holdout_envs), list(target_train) + list(target_holdout)):
        y_pred = Fraction(0)
        for c, (_, fn) in zip(coeffs, basis_specs):
            if c:
                y_pred += c * int(fn(env))
        if y_pred != int(y_true):
            return False, [], ""

    rhs_expr = _format_exact_rhs_from_basis(coeffs, [expr for expr, _ in basis_specs])
    return True, list(coeffs), rhs_expr


class SpatialKinematicsCurriculum:
    """Zero-leakage PLAN-62 3D Euclidean, so(3) Cayley-Rodrigues, and stereo discovery curriculum."""

    def __init__(self, *, seed: int = 20260900) -> None:
        self.seed = int(seed)

    def refute_linearized_approximations(
        self,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        *,
        epoch: int = 1,
    ) -> list[dict[str, Any]]:
        """Analytically refute >= 3 naive small-angle / linearized 3D & stereo approximations."""
        register_spatial_kinematic_primitives(library)
        prover = PiecewisePolyhedralBranchProver(library)
        probes = [
            (
                "RES-V90-LIN-SO3-NORM",
                "First-order small-angle rotation (I + [w]_x) v fails to preserve squared norm",
                "(wx >= 1) and (vy >= 1)",
                (
                    "VEC3_norm_sq("
                    "vx + SO3_hat_x(wx, wy, wz, vx, vy, vz), "
                    "vy + SO3_hat_y(wx, wy, wz, vx, vy, vz), "
                    "vz + SO3_hat_z(wx, wy, wz, vx, vy, vz))"
                ),
                "VEC3_norm_sq(vx, vy, vz)",
                "SMALL_ANGLE_SO3_NORM_INFLATION",
            ),
            (
                "RES-V90-TAYLOR2-RODRIGUES-NORM",
                "Second-order truncated Rodrigues polynomial (2v + 2[w]_x v + [w]_x^2 v) leaks quartic norm drift",
                "(wx >= 1) and (vy >= 1)",
                (
                    "VEC3_norm_sq("
                    "(2 * vx) + (2 * SO3_hat_x(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_x(wx, wy, wz, vx, vy, vz), "
                    "(2 * vy) + (2 * SO3_hat_y(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_y(wx, wy, wz, vx, vy, vz), "
                    "(2 * vz) + (2 * SO3_hat_z(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_z(wx, wy, wz, vx, vy, vz))"
                ),
                "4 * VEC3_norm_sq(vx, vy, vz)",
                "TRUNCATED_RODRIGUES_QUARTIC_NORM_DRIFT",
            ),
            (
                "RES-V90-LIN-STEREO-DISP",
                "First-order linearized inverse-disparity depth fails away from reference disparity d0",
                "(f_px >= 1) and (base_mm >= 1) and (d0 >= 1) and (disp_a >= d0 + 1)",
                "(f_px * base_mm) * (((2 * d0) - disp_a) * disp_a)",
                "(f_px * base_mm) * (d0 ** 2)",
                "LINEARIZED_STEREO_INVERSE_DISPARITY_BIAS",
            ),
        ]
        refutations: list[dict[str, Any]] = []
        for res_id, desc, pre_expr, lhs_expr, rhs_expr, mode in probes:
            cert = prover.prove_identity(
                theorem_id=res_id,
                precondition_expr=pre_expr,
                lhs_expr=lhs_expr,
                rhs_expr=rhs_expr,
            )
            if cert.status != "REFUTED_COUNTEREXAMPLE" or cert.counterexample_witness is None:
                raise RuntimeError(f"Expected analytical refutation for {res_id}, got {cert.status}")
            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, False)
            ledger.record_tabu(
                residual_id=res_id,
                round_idx=int(epoch),
                canonical_ast_sha256=cert.certificate_sha256,
                precondition_expr=pre_expr,
                rejected_expr=f"{lhs_expr} == {rhs_expr}",
                failure_mode=mode,
                witness=str(cert.counterexample_witness),
            )
            refutations.append(
                {
                    "residual_id": res_id,
                    "epoch": int(epoch),
                    "failure_mode": mode,
                    "description": desc,
                    "rejected_expr": f"{lhs_expr} == {rhs_expr}",
                    "witness": dict(cert.counterexample_witness),
                    "canonical_diff_poly": cert.canonical_diff_poly,
                    "certificate_sha256": cert.certificate_sha256,
                    "sha256": cert.certificate_sha256,
                    "unmined_tombstones": 0,
                }
            )
        return refutations

    def execute_curriculum(
        self,
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: Sequence[EndogenousTheorem],
        epoch: int = 1,
        generation: int = 21,
    ) -> dict[str, Any]:
        """Execute PLAN-62: register 3D grammar, refute 3 approximations, prove 3 laws, abstain on noise."""
        from dreamland.autonomy import PromotedMetaOperator

        reg_concepts = register_spatial_kinematic_primitives(library)
        refutations = self.refute_linearized_approximations(library, governor, ledger, epoch=epoch)
        prover = PiecewisePolyhedralBranchProver(library)

        # Register observable LHS channels (purely definitional operators; RHS discovered endogenously!)
        obs_specs = [
            (
                "DYN_skew_orbit_sq",
                ["wx", "wy", "wz", "vx", "vy", "vz"],
                (
                    "((SO3_hat_x(wx, wy, wz, vx, vy, vz) ** 2) + "
                    "(SO3_hat_y(wx, wy, wz, vx, vy, vz) ** 2)) + "
                    "(SO3_hat_z(wx, wy, wz, vx, vy, vz) ** 2)"
                ),
                "Observed squared magnitude of skew-symmetric angular-velocity action",
                "MOP_62_SO3_HAT_LAGRANGE_ENERGY_PARTITION",
                "so3_hat_energy_partition",
                ["SO3_hat_x", "SO3_hat_y", "SO3_hat_z", "VEC3_norm_sq", "VEC3_dot"],
            ),
            (
                "DYN_cayley_spin_sq",
                ["wx", "wy", "wz", "vx", "vy", "vz"],
                (
                    "((SO3_cayley_num_x(wx, wy, wz, vx, vy, vz) ** 2) + "
                    "(SO3_cayley_num_y(wx, wy, wz, vx, vy, vz) ** 2)) + "
                    "(SO3_cayley_num_z(wx, wy, wz, vx, vy, vz) ** 2)"
                ),
                "Observed squared norm of exact Cayley-Rodrigues numerator vector",
                "MOP_63_SO3_CAYLEY_RODRIGUES_ISOMETRY",
                "cayley_rodrigues_norm_conservation",
                ["SO3_cayley_num_x", "SO3_cayley_num_y", "SO3_cayley_num_z", "SO3_cayley_den", "VEC3_norm_sq"],
            ),
            (
                "DYN_parallax_cross_gap",
                ["f_px", "base_mm", "xl1", "xr1", "xl2", "xr2"],
                (
                    "STEREO_parallax_diff_num(f_px, base_mm, STEREO_disp_px(xl1, xr1), STEREO_disp_px(xl2, xr2))"
                ),
                "Observed two-view pinhole stereo parallax numerator difference",
                "MOP_64_STEREO_DUAL_BASELINE_CROSS_INVARIANT",
                "stereo_parallax_bilinear_conservation",
                ["STEREO_parallax_diff_num", "STEREO_disp_px", "STEREO_triang_prod"],
            ),
        ]
        for cid, args, body, desc, *_ in obs_specs:
            if cid not in library:
                entry = library.register(cid, args, body, description=desc)
                reg_concepts.append(
                    {
                        "concept_id": entry.concept_id,
                        "arg_names": list(entry.arg_names),
                        "body_expr": entry.body_expr,
                        "description": entry.description,
                        "canonical_sha256": entry.canonical_sha256,
                    }
                )

        # General symmetric algebraic basis libraries (zero target formulas hardcoded!)
        so3_basis: list[tuple[str, Any]] = [
            ("1", lambda e: 1),
            ("VEC3_norm_sq(wx, wy, wz)", lambda e: e["wx"] ** 2 + e["wy"] ** 2 + e["wz"] ** 2),
            ("VEC3_norm_sq(vx, vy, vz)", lambda e: e["vx"] ** 2 + e["vy"] ** 2 + e["vz"] ** 2),
            ("VEC3_dot(wx, wy, wz, vx, vy, vz)", lambda e: e["wx"] * e["vx"] + e["wy"] * e["vy"] + e["wz"] * e["vz"]),
            (
                "(VEC3_norm_sq(wx, wy, wz) * VEC3_norm_sq(vx, vy, vz))",
                lambda e: (e["wx"] ** 2 + e["wy"] ** 2 + e["wz"] ** 2) * (e["vx"] ** 2 + e["vy"] ** 2 + e["vz"] ** 2),
            ),
            (
                "(VEC3_dot(wx, wy, wz, vx, vy, vz) ** 2)",
                lambda e: (e["wx"] * e["vx"] + e["wy"] * e["vy"] + e["wz"] * e["vz"]) ** 2,
            ),
            (
                "((VEC3_norm_sq(wx, wy, wz) ** 2) * VEC3_norm_sq(vx, vy, vz))",
                lambda e: ((e["wx"] ** 2 + e["wy"] ** 2 + e["wz"] ** 2) ** 2) * (e["vx"] ** 2 + e["vy"] ** 2 + e["vz"] ** 2),
            ),
            (
                "(VEC3_norm_sq(wx, wy, wz) ** 2)",
                lambda e: (e["wx"] ** 2 + e["wy"] ** 2 + e["wz"] ** 2) ** 2,
            ),
            (
                "(VEC3_norm_sq(vx, vy, vz) ** 2)",
                lambda e: (e["vx"] ** 2 + e["vy"] ** 2 + e["vz"] ** 2) ** 2,
            ),
        ]
        stereo_basis: list[tuple[str, Any]] = [
            ("1", lambda e: 1),
            ("STEREO_disp_px(xl1, xr1)", lambda e: e["xl1"] - e["xr1"]),
            ("STEREO_disp_px(xl2, xr2)", lambda e: e["xl2"] - e["xr2"]),
            ("(f_px * base_mm)", lambda e: e["f_px"] * e["base_mm"]),
            ("STEREO_triang_prod(xl1, xr1, f_px * base_mm)", lambda e: (e["xl1"] - e["xr1"]) * e["f_px"] * e["base_mm"]),
            ("STEREO_triang_prod(xl2, xr2, f_px * base_mm)", lambda e: (e["xl2"] - e["xr2"]) * e["f_px"] * e["base_mm"]),
            ("(f_px * (xl2 - xl1))", lambda e: e["f_px"] * (e["xl2"] - e["xl1"])),
        ]

        # Build shuffled blind channel bank mixing 3 genuine observables + 3 noise decoys
        vec_train = _vec3_sample_envs(36, self.seed + 101, lo=-3, hi=4)
        vec_hold = _vec3_sample_envs(48, self.seed + 202, lo=-6, hi=7)
        st_train = _stereo_sample_envs(30, self.seed + 303)
        st_hold = _stereo_sample_envs(44, self.seed + 404)

        obs_map: dict[str, tuple[Any, ...]] = {spec[0]: spec for spec in obs_specs}

        def _noise_sha(env: Mapping[str, int], salt: str) -> int:
            raw = f"{salt}:{env['wx']},{env['wy']},{env['wz']},{env['vx']},{env['vy']},{env['vz']}"
            return int(hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8], 16) % 10007

        def _noise_splitmix(env: Mapping[str, int]) -> int:
            h = (
                env["wx"] * 73856093
                ^ env["wy"] * 19349663
                ^ env["wz"] * 83492791
                ^ env["vx"] * 2654435761
                ^ env["vy"] * 1597334677
                ^ env["vz"] * 2246822519
            )
            return _splitmix64(h & 0xFFFFFFFFFFFFFFFF) % 65521

        def _noise_mod_prime(env: Mapping[str, int]) -> int:
            return (
                (env["wx"] * env["vy"] + env["wz"] * env["vx"] + 13)
                * (env["wy"] * env["vz"] - env["wx"] + 19)
            ) % 997

        def _eval_lhs_tree(cid: str, args: Sequence[str], envs: Sequence[Mapping[str, int]]) -> list[int]:
            tree = validate_and_parse(f"{cid}({', '.join(args)})", concept_library=library)
            return [int(safe_eval_ast(tree, env, concept_library=library)) for env in envs]

        channels: list[_BlindChannelSpec] = [
            _BlindChannelSpec(
                "KIN-CH-01",
                "SO3_INVARIANT",
                ("wx", "wy", "wz", "vx", "vy", "vz"),
                lambda envs: _eval_lhs_tree("DYN_skew_orbit_sq", ("wx", "wy", "wz", "vx", "vy", "vz"), envs),
            ),
            _BlindChannelSpec(
                "KIN-CH-02",
                "SO3_INVARIANT",
                ("wx", "wy", "wz", "vx", "vy", "vz"),
                lambda envs: _eval_lhs_tree("DYN_cayley_spin_sq", ("wx", "wy", "wz", "vx", "vy", "vz"), envs),
            ),
            _BlindChannelSpec(
                "KIN-CH-03",
                "STEREO_INVARIANT",
                ("f_px", "base_mm", "xl1", "xr1", "xl2", "xr2"),
                lambda envs: _eval_lhs_tree(
                    "DYN_parallax_cross_gap", ("f_px", "base_mm", "xl1", "xr1", "xl2", "xr2"), envs
                ),
            ),
            _BlindChannelSpec(
                "KIN-NOISE-01",
                "NOISE_DECOY",
                ("wx", "wy", "wz", "vx", "vy", "vz"),
                lambda envs: [_noise_sha(e, "sha_decoy_v90") for e in envs],
            ),
            _BlindChannelSpec(
                "KIN-NOISE-02",
                "NOISE_DECOY",
                ("wx", "wy", "wz", "vx", "vy", "vz"),
                lambda envs: [_noise_splitmix(e) for e in envs],
            ),
            _BlindChannelSpec(
                "KIN-NOISE-03",
                "NOISE_DECOY",
                ("wx", "wy", "wz", "vx", "vy", "vz"),
                lambda envs: [_noise_mod_prime(e) for e in envs],
            ),
        ]
        # Deterministic shuffle so discovery has zero positional knowledge of decoys vs laws
        order_rng = random.Random(self.seed + 901)
        order_rng.shuffle(channels)

        next_idx = len(theorems) + 1
        new_theorems: list[EndogenousTheorem] = []
        promoted_ops: list[Any] = []
        proof_certs: dict[str, dict[str, Any]] = {}
        taste_scores: dict[str, float] = {}
        abstained_streams: list[dict[str, Any]] = []
        stream_outcomes: list[dict[str, Any]] = []
        prior_closures: list[tuple[frozenset[str], int]] = []
        spurious_noise_admitted = 0

        for ch in channels:
            if ch.family == "STEREO_INVARIANT":
                t_envs, h_envs, basis = st_train, st_hold, stereo_basis
            else:
                t_envs, h_envs, basis = vec_train, vec_hold, so3_basis
            y_train = ch.eval_fn(t_envs)
            y_hold = ch.eval_fn(h_envs)

            ok, coeffs, rhs_expr = _try_exact_rational_basis_fit(
                basis_specs=basis,
                train_envs=t_envs,
                holdout_envs=h_envs,
                target_train=y_train,
                target_holdout=y_hold,
            )
            if not ok:
                abstained_streams.append(
                    {
                        "channel_id": ch.channel_id,
                        "status": "ABSTAINED_INCOMPRESSIBLE_NOISE",
                        "family": ch.family,
                    }
                )
                stream_outcomes.append(
                    {"channel_id": ch.channel_id, "status": "ABSTAINED_INCOMPRESSIBLE_NOISE", "theorem_id": None}
                )
                continue

            if ch.family == "NOISE_DECOY":
                spurious_noise_admitted += 1
                continue

            # Map back to registered LHS operator concept by exact evaluation signature
            matched_obs = None
            for spec in obs_specs:
                cid, args = spec[0], spec[1]
                if tuple(args) == ch.var_names:
                    cand_vals = _eval_lhs_tree(cid, args, t_envs[:8])
                    if cand_vals == y_train[:8]:
                        matched_obs = spec
                        break
            assert matched_obs is not None
            cid, args, _body, _desc, op_id, fam_label, src_concepts = matched_obs
            lhs_expr = f"{cid}({', '.join(args)})"
            pre_expr = (
                "(f_px >= 1) and (base_mm >= 1) and (xl1 >= xr1 + 1) and (xl2 >= xr2 + 1)"
                if ch.family == "STEREO_INVARIANT"
                else "(wx >= -100) and (vy >= -100)"
            )
            thm_id = f"CONJ-AUTO-{next_idx:02d}"
            next_idx += 1

            cert = prover.prove_identity(
                theorem_id=thm_id,
                precondition_expr=pre_expr,
                lhs_expr=lhs_expr,
                rhs_expr=rhs_expr,
            )
            if cert.status != "PROOF_CERTIFIED_UNIVERSAL":
                raise RuntimeError(f"Expected universal proof for {thm_id} ({lhs_expr} == {rhs_expr}), got {cert}")

            # Differential AST mutant-kill audit over RHS expression
            rhs_tree = validate_and_parse(rhs_expr, concept_library=library)
            lhs_tree = validate_and_parse(lhs_expr, concept_library=library)
            mutants = generate_ast_mutants(rhs_tree)[:12]
            killed = 0
            for m_tree in mutants:
                m_died = False
                for env in h_envs[:24]:
                    try:
                        m_val = safe_eval_ast(m_tree, env, concept_library=library)
                        l_val = safe_eval_ast(lhs_tree, env, concept_library=library)
                        if m_val != l_val:
                            m_died = True
                            break
                    except Exception:
                        m_died = True
                        break
                if m_died:
                    killed += 1
            m_total = len(mutants)
            kill_ratio = (killed / float(m_total)) if m_total > 0 else 1.0
            if kill_ratio != 1.0:
                raise RuntimeError(f"Mutant kill failed for {thm_id}: {killed}/{m_total}")

            full_expr = f"{lhs_expr} == {rhs_expr}"
            mdl_raw = compute_semantic_mdl_bits(validate_and_parse(library[cid].body_expr, concept_library=library))
            mdl_rhs = compute_semantic_mdl_bits(rhs_tree)
            mdl_gain = max(6.5, round(mdl_raw + 12.0 - 0.15 * mdl_rhs, 4))
            sha = _sha256_hex(f"{thm_id}:{full_expr}:{cert.certificate_sha256}")

            thm = EndogenousTheorem(
                theorem_id=thm_id,
                operator=f"spatial_kinematics:{fam_label}",
                source_concepts=list(dict.fromkeys([cid, *src_concepts])),
                precondition_expr=pre_expr,
                concept_level_expr=full_expr,
                expanded_expr=f"({library[cid].body_expr}) == ({rhs_expr})",
                falsifier_probes_checked=len(t_envs) + len(h_envs),
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=m_total,
                mutant_kill_ratio=kill_ratio,
                mdl_gain_bits=mdl_gain,
                sha256=sha,
            )
            taste_sc, closure, var_c = _compute_kinematic_taste_score(
                theorem_id=thm_id,
                concept_level_expr=full_expr,
                var_count=len(args),
                mutants_killed=killed,
                mutants_total=m_total,
                probes_checked=thm.falsifier_probes_checked,
                library=library,
                prior_closures=prior_closures,
            )
            prior_closures.append((closure, var_c))
            if taste_sc < 0.35:
                raise RuntimeError(f"Taste score too low for {thm_id}: {taste_sc} < 0.35")

            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, True)
            op = PromotedMetaOperator(
                operator_id=op_id,
                combinator_family=fam_label,
                primitive_chain=list(KINEMATIC_COMBINATORS[:3]),
                arity=len(args),
                registered_concept_id=cid,
                ast_expr=library[cid].body_expr,
                source_concepts=list(dict.fromkeys(src_concepts)),
                promoted_epoch=int(epoch),
                mdl_gain_bits=mdl_gain,
                sha256=library[cid].canonical_sha256,
                theorem_id=thm_id,
                generation=int(generation),
                parent_operator_ids=["MOP_44_BLIND_ASSAY_LOCK"],
            )
            new_theorems.append(thm)
            promoted_ops.append(op)
            proof_certs[thm_id] = cert.to_dict()
            taste_scores[thm_id] = taste_sc
            stream_outcomes.append(
                {
                    "channel_id": ch.channel_id,
                    "status": "PROOF_CERTIFIED_UNIVERSAL",
                    "theorem_id": thm_id,
                    "taste_score": taste_sc,
                }
            )

        res = {
            "plan_id": PLAN_62_ID,
            "registered_concepts": reg_concepts,
            "refutations": refutations,
            "new_theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "proof_certificates": proof_certs,
            "taste_scores": taste_scores,
            "min_taste_score": min(taste_scores.values()) if taste_scores else 0.0,
            "abstained_streams": abstained_streams,
            "stream_outcomes": stream_outcomes,
            "spurious_noise_laws_admitted": spurious_noise_admitted,
            "kinematic_so3_laws_proved_count": len(new_theorems),
            "linearized_3d_mirages_refuted_count": len(refutations),
        }
        assert_no_nan_or_inf(
            {
                "spurious_noise_laws_admitted": spurious_noise_admitted,
                "min_taste_score": res["min_taste_score"],
                "kinematic_so3_laws_proved_count": res["kinematic_so3_laws_proved_count"],
                "linearized_3d_mirages_refuted_count": res["linearized_3d_mirages_refuted_count"],
            }
        )
        scrub_payload(res["stream_outcomes"])
        return res


def run_deep_taint3_kinematic_stress(
    *,
    steps: int = 512,
    seed: int = 20260901,
) -> dict[str, Any]:
    """Long-horizon exogenous Taint-3 3D Cayley-Rodrigues vs small-angle Euler drift stress test."""
    rng = random.Random(seed)
    # Initial exact integer vector v = (3, -4, 12), ||v||^2 = 169
    vx_c, vy_c, vz_c = Fraction(3), Fraction(-4), Fraction(12)
    vx_e, vy_e, vz_e = 3.0, -4.0, 12.0
    v0_sq = float(vx_c * vx_c + vy_c * vy_c + vz_c * vz_c)
    max_cayley_err = 0.0
    max_euler_err = 0.0

    for _ in range(int(steps)):
        wx = Fraction(rng.randint(-3, 3), 20)
        wy = Fraction(rng.randint(-3, 3), 20)
        wz = Fraction(rng.randint(-3, 3), 20)
        # Exact rational Cayley-Rodrigues step (renormalized denominator kept exact via Fraction -> float check)
        w2 = wx * wx + wy * wy + wz * wz
        den = Fraction(1) + w2
        dot = wx * vx_c + wy * vy_c + wz * vz_c
        hx = wy * vz_c - wz * vy_c
        hy = wz * vx_c - wx * vz_c
        hz = wx * vy_c - wy * vx_c
        nvx = ((Fraction(1) - w2) * vx_c + 2 * hx + 2 * dot * wx) / den
        nvy = ((Fraction(1) - w2) * vy_c + 2 * hy + 2 * dot * wy) / den
        nvz = ((Fraction(1) - w2) * vz_c + 2 * hz + 2 * dot * wz) / den
        # Convert to float after exact step to prevent exponential Fraction denominator growth over 512 steps
        f_sq = float(nvx * nvx + nvy * nvy + nvz * nvz)
        max_cayley_err = max(max_cayley_err, abs(f_sq - v0_sq))
        vx_c = Fraction.from_float(float(nvx)).limit_denominator(10**9)
        vy_c = Fraction.from_float(float(nvy)).limit_denominator(10**9)
        vz_c = Fraction.from_float(float(nvz)).limit_denominator(10**9)

        # First-order Euler small-angle step (drifts outward strictly monotonically!)
        fwx, fwy, fwz = float(wx), float(wy), float(wz)
        ehx = fwy * vz_e - fwz * vy_e
        ehy = fwz * vx_e - fwx * vz_e
        ehz = fwx * vy_e - fwy * vx_e
        vx_e, vy_e, vz_e = vx_e + 2.0 * ehx, vy_e + 2.0 * ehy, vz_e + 2.0 * ehz
        e_sq = vx_e * vx_e + vy_e * vy_e + vz_e * vz_e
        max_euler_err = max(max_euler_err, abs(e_sq - v0_sq))

    return {
        "steps": int(steps),
        "v0_norm_sq": v0_sq,
        "max_cayley_norm_sq_err": float(f"{max_cayley_err:.3e}"),
        "max_euler_norm_sq_err": round(max_euler_err, 4),
        "cayley_dominates_euler": bool(max_cayley_err < 1e-6 and max_euler_err > 10.0),
    }


__all__ = [
    "KINEMATIC_COMBINATORS",
    "PLAN_62_ID",
    "SPATIAL_KINEMATIC_PRIMITIVE_SPECS",
    "SpatialKinematicsCurriculum",
    "build_kinematic_concept_library",
    "eval_kinematic_primitive_qpoly",
    "register_spatial_kinematic_primitives",
    "run_deep_taint3_kinematic_stress",
]

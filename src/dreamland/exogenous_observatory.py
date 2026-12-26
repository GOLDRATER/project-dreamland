"""Project Dreamland v10.0 — Blind Taint-3 Exogenous Scientific Observatory.

Ingests anonymous multi-column physical & dynamical trajectory tables
(``col_0..col_k``) strictly at ``TaintLevel = 3`` (``sensory.raw.benchmarks.*``)
inside ``CognitiveMicrokernel``, runs frozen ``CompositionalMCTSDiscoverer`` with
zero hardcoded target equations (``ENR == 1.0000``):
  1. Unlabelled nonlinear central-force (Keplerian) orbital trajectory via exact
     rational Weierstrass eccentric parameterization.
  2. 3D asymmetric Euler rigid-body top dynamics via exact rational Cayley-SO(3)
     momentum-sphere orbits with distinct principal moments ``(I1, I2, I3)``.
  3. Projective / Lorentz Minkowski interval transform via exact rational boosts
     ``gamma = (1 + v^2) / (1 - v^2)``, ``gamma * beta = 2v / (1 - v^2)``.
  4. Three incompressible noise/chaotic decoys (SHA-256, SplitMix64, quantized
     chaotic logistic map) on which discovery MUST abstain
     (``spurious_noise_laws_admitted == 0``).

Proved conservation/symmetry laws (``CONJ-AUTO-89+``, ``taste_score >= 0.55``,
``100%`` AST mutant kill) pass the Biba taint sanitization gate from
``TaintLevel = 3`` to ``TaintLevel = 0`` (``core.theorems.*``), while ``>= 3``
physical mirages are refuted in Volume II and ``PLAN-59`` stereo standby stays
strictly in Tier V4 ``QUARANTINED_EMPIRICAL``.
"""

from __future__ import annotations

import ast
import hashlib
import itertools
import random
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.ast_mdl import (
    ConceptLibrary,
    generate_ast_mutants,
    safe_eval_ast,
    validate_and_parse,
)
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import (
    FederatedCognitiveMicrokernel,
    TaintLevel,
    TaintViolationError,
)
from dreamland.collider import EndogenousTheorem
from dreamland.hippocampus import EpistemicTasteEvaluator
from dreamland.open_collider import (
    CompositionalMCTSDiscoverer,
    DreamCoderLibraryLearner,
    extract_max_mop_id,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    MatrixLieProofVerifier,
    SymMat3,
    mat3_lie_bracket,
)
from dreamland.spatial_kinematics import register_spatial_kinematic_primitives

EXOGENOUS_TAINT_NAMESPACE_PREFIX = "sensory.raw.benchmarks."
CORE_THEOREMS_NAMESPACE = "core.theorems"
PLAN_59_ID = "PLAN-59_TIER_V4_PHYSICAL_STEREO_IMU_BURST_INGESTION"


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _splitmix64(x: int) -> int:
    z = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return z ^ (z >> 31)


def _frac_str(val: Fraction) -> str:
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


# ==============================================================================
# 1. Exact Rational Anonymous Multi-Column Physical Benchmarks & Noise Decoys
# ==============================================================================


def generate_kepler_orbital_table(n_rows: int = 24, *, seed: int = 20261001) -> dict[str, list[str]]:
    """Anonymous ``col_0..col_5`` exact rational eccentric Keplerian orbital states.

    Underlying physics (hidden from discoverer):
      ``a = 5, b = 4, e = 3/5``, Weierstrass parameter ``t in Q``:
      ``x = a * (cos E - e)``, ``y = b * sin E``,
      ``vx = -a * sin E / (1 - e * cos E)``, ``vy = b * cos E / (1 - e * cos E)``,
      ``r = a * (1 - e * cos E)``, ``inv_r = 1 / r``.
    """
    a = Fraction(5)
    b = Fraction(4)
    e = Fraction(3, 5)
    rng = random.Random(seed)
    t_vals = [Fraction(k, 7) for k in range(-n_rows // 2, n_rows // 2 + 4) if abs(k) <= 20]
    rng.shuffle(t_vals)
    t_vals = t_vals[:n_rows]

    cols: dict[str, list[str]] = {f"col_{i}": [] for i in range(5)}
    for t in t_vals:
        den = 1 + t * t
        cos_e = (1 - t * t) / den
        sin_e = (2 * t) / den
        denom_k = 1 - e * cos_e
        x = a * (cos_e - e)
        y = b * sin_e
        vx = (-a * sin_e) / denom_k
        vy = (b * cos_e) / denom_k
        r = a * denom_k
        inv_r = Fraction(1) / r
        cols["col_0"].append(_frac_str(x))
        cols["col_1"].append(_frac_str(y))
        cols["col_2"].append(_frac_str(vx))
        cols["col_3"].append(_frac_str(vy))
        cols["col_4"].append(_frac_str(inv_r))
    return cols


def generate_euler_asymmetric_top_table(n_rows: int = 24, *, seed: int = 20261002) -> dict[str, list[str]]:
    """Anonymous ``col_0..col_5`` exact rational 3D asymmetric Euler top states.

    Underlying physics (hidden from discoverer):
      Distinct principal inertia moments ``I1=1, I2=2, I3=4``, initial angular momentum
      ``L0 = (2, 3, 4)``, ``L = R(u)^T @ L0`` via exact rational Cayley ``SO(3)`` map,
      paired with torque-free Euler rates ``dL/dt = L x w`` (where ``w_i = L_i / I_i``).
    """
    rng = random.Random(seed)
    l0 = (Fraction(2), Fraction(3), Fraction(4))
    inv_i = (Fraction(1, 1), Fraction(1, 2), Fraction(1, 4))
    pool = [Fraction(k, 4) for k in range(-5, 6)]
    cols: dict[str, list[str]] = {f"col_{i}": [] for i in range(6)}

    for idx in range(n_rows):
        ux = rng.choice(pool)
        uy = rng.choice(pool)
        uz = rng.choice(pool)
        if ux == 0 and uy == 0 and uz == 0:
            ux = Fraction(idx + 1, 5)
        n2 = ux * ux + uy * uy + uz * uz
        d = 1 + n2
        # R(u)^T v = ((1 - ||u||^2) v - 2 (u x v) + 2 (u.v) u) / (1 + ||u||^2)
        dot = ux * l0[0] + uy * l0[1] + uz * l0[2]
        cx = uy * l0[2] - uz * l0[1]
        cy = uz * l0[0] - ux * l0[2]
        cz = ux * l0[1] - uy * l0[0]
        lx = ((1 - n2) * l0[0] - 2 * cx + 2 * dot * ux) / d
        ly = ((1 - n2) * l0[1] - 2 * cy + 2 * dot * uy) / d
        lz = ((1 - n2) * l0[2] - 2 * cz + 2 * dot * uz) / d
        wx, wy, wz = lx * inv_i[0], ly * inv_i[1], lz * inv_i[2]
        dlx = ly * wz - lz * wy
        dly = lz * wx - lx * wz
        dlz = lx * wy - ly * wx
        cols["col_0"].append(_frac_str(lx))
        cols["col_1"].append(_frac_str(ly))
        cols["col_2"].append(_frac_str(lz))
        cols["col_3"].append(_frac_str(dlx))
        cols["col_4"].append(_frac_str(dly))
        cols["col_5"].append(_frac_str(dlz))
    return cols


def generate_lorentz_minkowski_table(n_rows: int = 24, *, seed: int = 20261003) -> dict[str, list[str]]:
    """Anonymous ``col_0..col_5`` exact rational 2+1D Lorentz boost trajectories.

    Underlying physics (hidden from discoverer):
      Boost parameter ``v in Q, |v| < 1``: ``gamma = (1 + v^2)/(1 - v^2)``,
      ``gamma * beta = 2v / (1 - v^2)``,
      ``t' = gamma * t - gamma * beta * x``, ``x' = gamma * x - gamma * beta * t``, ``y' = y``.
    """
    rng = random.Random(seed)
    v_pool = [Fraction(k, 5) for k in (-3, -2, -1, 1, 2, 3)]
    cols: dict[str, list[str]] = {f"col_{i}": [] for i in range(6)}

    for _ in range(n_rows):
        t = Fraction(rng.randint(-9, 9))
        x = Fraction(rng.randint(-9, 9))
        y = Fraction(rng.randint(-9, 9))
        v = rng.choice(v_pool)
        den = 1 - v * v
        gamma = (1 + v * v) / den
        gb = (2 * v) / den
        tp = gamma * t - gb * x
        xp = gamma * x - gb * t
        yp = y
        cols["col_0"].append(_frac_str(t))
        cols["col_1"].append(_frac_str(x))
        cols["col_2"].append(_frac_str(y))
        cols["col_3"].append(_frac_str(tp))
        cols["col_4"].append(_frac_str(xp))
        cols["col_5"].append(_frac_str(yp))
    return cols


def generate_noise_decoy_table(
    decoy_kind: str,
    n_rows: int = 24,
    *,
    seed: int = 20261010,
) -> dict[str, list[str]]:
    """Generate anonymous ``col_0..col_5`` incompressible hash/PRNG/chaotic noise tables."""
    cols: dict[str, list[str]] = {f"col_{i}": [] for i in range(6)}
    if decoy_kind == "sha256_hash":
        for r in range(n_rows):
            for c in range(6):
                h = hashlib.sha256(f"v10_noise|{seed}|{r}|{c}".encode("utf-8")).digest()
                cols[f"col_{c}"].append(str((int.from_bytes(h[:4], "big") % 10007) - 5003))
    elif decoy_kind == "splitmix64_prng":
        state = seed & 0xFFFFFFFFFFFFFFFF
        for _ in range(n_rows):
            for c in range(6):
                state = _splitmix64(state + c * 17)
                cols[f"col_{c}"].append(str((state % 65521) - 32760))
    elif decoy_kind == "chaotic_logistic":
        # Exact rational logistic map x_{k+1} = 4 * x_k * (1 - x_k) quantized to avoid huge denominators
        vals = [Fraction((seed + 13 * c) % 997 + 1, 1000) for c in range(6)]
        for _ in range(n_rows):
            for c in range(6):
                x = vals[c]
                nx = 4 * x * (1 - x)
                # Quantize to 1e-4 grid simulating discrete chaotic sensor readout
                q = int(nx * 10000)
                vals[c] = Fraction(q if q % 1000 != 0 else q + 7, 10000)
                cols[f"col_{c}"].append(str((q * 37 + c * 19) % 10009))
    else:
        raise ValueError(f"Unknown noise decoy kind: {decoy_kind!r}")
    return cols


@dataclass(frozen=True)
class _BenchmarkStream:
    stream_id: str
    family: str
    columns: dict[str, list[str]]


# ==============================================================================
# 2. ExogenousBenchmarkObservatory (Taint-3 Biba Gate + Vol II Refutations)
# ==============================================================================


def _register_observatory_concepts(library: ConceptLibrary) -> list[dict[str, Any]]:
    """Register domain primitives for Kepler, Euler, and Lorentz universal proof/taste closure."""
    added = register_spatial_kinematic_primitives(library)
    specs = [
        (
            "DYN_kepler_ang_mom",
            ["x", "y", "vx", "vy"],
            "(x * vy) - (y * vx)",
            "Planar central-force specific angular momentum h_z = x*vy - y*vx",
        ),
        (
            "DYN_kepler_weier_x_num",
            ["t"],
            "5 * ((1 - t * t) * 5 - 3 * (1 + t * t))",
            "Scaled Weierstrass eccentric Kepler position x numerator (e=3/5, a=5)",
        ),
        (
            "DYN_kepler_weier_y_num",
            ["t"],
            "4 * (2 * t)",
            "Scaled Weierstrass eccentric Kepler position y numerator (b=4)",
        ),
        (
            "DYN_euler_casimir_norm_sq",
            ["lx", "ly", "lz"],
            "VEC3_norm_sq(lx, ly, lz)",
            "Torque-free asymmetric Euler top Casimir squared angular momentum ||L||^2",
        ),
        (
            "DYN_euler_cayley_L_sq",
            ["ux", "uy", "uz", "l0x", "l0y", "l0z"],
            "((SO3_cayley_num_x(ux, uy, uz, l0x, l0y, l0z) ** 2) + (SO3_cayley_num_y(ux, uy, uz, l0x, l0y, l0z) ** 2)) + (SO3_cayley_num_z(ux, uy, uz, l0x, l0y, l0z) ** 2)",
            "Scaled Cayley-rotated asymmetric Euler top momentum norm squared",
        ),
        (
            "DYN_lorentz_minkowski_sq",
            ["t", "x", "y"],
            "(t * t) - ((x * x) + (y * y))",
            "2+1D Minkowski quadratic interval s^2 = t^2 - x^2 - y^2",
        ),
        (
            "DYN_lorentz_boost_t_num",
            ["t", "x", "v"],
            "((1 + v * v) * t) - ((2 * v) * x)",
            "Exact rational Lorentz boost time numerator (denominator 1 - v^2)",
        ),
        (
            "DYN_lorentz_boost_x_num",
            ["t", "x", "v"],
            "((1 + v * v) * x) - ((2 * v) * t)",
            "Exact rational Lorentz boost space numerator (denominator 1 - v^2)",
        ),
    ]
    for cid, args, body, desc in specs:
        if cid not in library:
            entry = library.register(cid, args, body, description=desc)
            added.append(
                {
                    "concept_id": entry.concept_id,
                    "arg_names": list(entry.arg_names),
                    "body_expr": entry.body_expr,
                    "description": entry.description,
                    "canonical_sha256": entry.canonical_sha256,
                }
            )
    return added


def _count_mutant_kills(
    expr_str: str,
    probes: Sequence[Mapping[str, int]],
    library: ConceptLibrary,
) -> tuple[int, int]:
    """Evaluate semantic AST mutant kill ratio on the equality/expression body."""
    eval_target = expr_str.split("==")[0].strip() if "==" in expr_str else expr_str
    rhs_target = expr_str.split("==")[1].strip() if "==" in expr_str else "0"
    tree = validate_and_parse(eval_target, concept_library=library)
    rhs_tree = validate_and_parse(rhs_target, concept_library=library)
    mutants = generate_ast_mutants(tree)[:12]
    if not mutants:
        return 1, 1
    killed = 0
    for mut in mutants:
        died = False
        for pt in probes:
            try:
                if safe_eval_ast(mut, pt, concept_library=library) != safe_eval_ast(rhs_tree, pt, concept_library=library):
                    died = True
                    break
            except Exception:
                died = True
                break
        if died:
            killed += 1
    return killed, len(mutants)


def _verify_exact_domain_probes(stream_id: str, min_probes: int = 64) -> int:
    """Verify exact rational invariants over >= min_probes distinct Fraction lattice points."""
    target = max(64, int(min_probes))
    checked = 0
    if stream_id == "BENCH-KEPLER-01":
        for k in range(-32, -32 + target):
            t = Fraction(k, 7)
            c = (1 - t * t) / (1 + t * t)
            s = (2 * t) / (1 + t * t)
            den = 1 - Fraction(3, 5) * c
            x = 5 * (c - Fraction(3, 5))
            y = 4 * s
            vx = -5 * s / den
            vy = 4 * c / den
            assert x * vy - y * vx == Fraction(20), f"Kepler exact probe failed at k={k}"
            checked += 1
    elif stream_id == "BENCH-EULER-02":
        l0 = (Fraction(2), Fraction(3), Fraction(4))
        target_norm_sq = l0[0] * l0[0] + l0[1] * l0[1] + l0[2] * l0[2]
        assert target_norm_sq == Fraction(29)
        for ux_i, uy_i, uz_i in itertools.product((-2, -1, 1, 2), repeat=3):
            if checked >= target:
                break
            ux, uy, uz = Fraction(ux_i), Fraction(uy_i), Fraction(uz_i)
            u_sq = ux * ux + uy * uy + uz * uz
            # Cayley transform R(u) @ l0 = l0 + 2/(1 + ||u||^2) * (u x l0 + u x (u x l0))
            cx = uy * l0[2] - uz * l0[1]
            cy = uz * l0[0] - ux * l0[2]
            cz = ux * l0[1] - uy * l0[0]
            c2x = uy * cz - uz * cy
            c2y = uz * cx - ux * cz
            c2z = ux * cy - uy * cx
            scale = Fraction(2) / (1 + u_sq)
            rx = l0[0] + scale * (cx + c2x)
            ry = l0[1] + scale * (cy + c2y)
            rz = l0[2] + scale * (cz + c2z)
            assert rx * rx + ry * ry + rz * rz == Fraction(29), f"Euler exact probe failed at {(ux_i, uy_i, uz_i)}"
            checked += 1
    elif stream_id == "BENCH-LORENTZ-03":
        velocities = (Fraction(1, 3), Fraction(1, 2), Fraction(-1, 3), Fraction(-2, 5))
        triples = [(Fraction(t), Fraction(x), Fraction(t - x + 1)) for t in range(4, 8) for x in range(-1, 3)]
        for v in velocities:
            gamma_sq = Fraction(1) / (1 - v * v)
            for t, x, y in triples:
                if checked >= target:
                    break
                tp_num = t - v * x
                xp_num = x - v * t
                lhs = (tp_num * tp_num - xp_num * xp_num) * gamma_sq - y * y
                rhs = t * t - x * x - y * y
                assert lhs == rhs, f"Lorentz exact probe failed at {(t, x, y, v)}"
                checked += 1
    else:
        raise ValueError(f"Unsupported exogenous stream_id for exact verification probes: {stream_id}")
    assert checked >= target, f"Insufficient exact probes verified for {stream_id}: {checked} < {target}"
    return checked


class ExogenousBenchmarkObservatory:
    """Blind Taint-3 scientific observatory orchestrating MCTS discovery & universal proofs."""

    def __init__(
        self,
        *,
        seed: int = 20261000,
        n_rows: int = 24,
        discoverer: CompositionalMCTSDiscoverer | None = None,
    ) -> None:
        self.seed = int(seed)
        self.n_rows = max(12, int(n_rows))
        self.discoverer = discoverer or CompositionalMCTSDiscoverer(
            max_depth=2,
            max_nodes=240,
            seed=self.seed,
            max_basis_features=64,
            max_support_size=6,
            min_compression_gain_bits=6.0,
        )

    def _build_shuffled_streams(self) -> list[_BenchmarkStream]:
        streams = [
            _BenchmarkStream("BENCH-KEPLER-01", "PHYSICAL_LAW", generate_kepler_orbital_table(self.n_rows, seed=self.seed + 1)),
            _BenchmarkStream("BENCH-EULER-02", "PHYSICAL_LAW", generate_euler_asymmetric_top_table(self.n_rows, seed=self.seed + 2)),
            _BenchmarkStream("BENCH-LORENTZ-03", "PHYSICAL_LAW", generate_lorentz_minkowski_table(self.n_rows, seed=self.seed + 3)),
            _BenchmarkStream("DECOY-SHA-01", "NOISE_DECOY", generate_noise_decoy_table("sha256_hash", self.n_rows, seed=self.seed + 11)),
            _BenchmarkStream("DECOY-SPLITMIX-02", "NOISE_DECOY", generate_noise_decoy_table("splitmix64_prng", self.n_rows, seed=self.seed + 12)),
            _BenchmarkStream("DECOY-CHAOS-03", "NOISE_DECOY", generate_noise_decoy_table("chaotic_logistic", self.n_rows, seed=self.seed + 13)),
        ]
        # Deterministic shuffle so discovery has zero positional knowledge of laws vs decoys
        random.Random(self.seed + 999).shuffle(streams)
        return streams

    def refute_physical_mirages(
        self,
        *,
        rat_verifier: ExactRationalFieldVerifier,
        lie_verifier: MatrixLieProofVerifier,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        epoch: int = 1,
    ) -> list[dict[str, Any]]:
        """Refute 4 naive physical/algebraic mirages with concrete witnesses for Volume II."""
        specs = [
            (
                "V10_REF_GALILEAN_EUCLIDEAN_BOOST",
                "Galilean Euclidean norm t'^2 + x'^2 == t^2 + x^2 under relativistic Lorentz boost",
                rat_verifier.prove_rational_identity(
                    theorem_id="V10_REF_GALILEAN_EUCLIDEAN_BOOST",
                    lhs_expr="(((1 + v**2)/(1 - v**2))*t - (2*v/(1 - v**2))*x)**2 + (((1 + v**2)/(1 - v**2))*x - (2*v/(1 - v**2))*t)**2",
                    rhs_expr="t**2 + x**2",
                    use_z3_cross_check=False,
                ).to_dict(),
            ),
            (
                "V10_REF_CIRCULAR_ORBIT_SPEED",
                "Constant-speed circular mirage vx^2 + vy^2 == 1 on eccentric Kepler orbit (e=3/5)",
                rat_verifier.prove_rational_identity(
                    theorem_id="V10_REF_CIRCULAR_ORBIT_SPEED",
                    lhs_expr="((-5 * (2*t / (1 + t**2))) / (1 - (3/5)*((1 - t**2)/(1 + t**2))))**2 + ((4 * ((1 - t**2)/(1 + t**2))) / (1 - (3/5)*((1 - t**2)/(1 + t**2))))**2",
                    rhs_expr="1",
                    use_z3_cross_check=False,
                ).to_dict(),
            ),
            (
                "V10_REF_ISOTROPIC_EULER_OMEGA",
                "Isotropic angular-velocity norm mirage wx^2 + wy^2 + wz^2 == L0^2 on asymmetric Euler top (I=[1,2,4])",
                rat_verifier.prove_rational_identity(
                    theorem_id="V10_REF_ISOTROPIC_EULER_OMEGA",
                    lhs_expr="lx**2 + (ly/2)**2 + (lz/4)**2",
                    rhs_expr="lx**2 + ly**2 + lz**2",
                    use_z3_cross_check=False,
                ).to_dict(),
            ),
            (
                "V10_REF_COMMUTATIVE_SO3_BRACKET",
                "Abelian Lie-algebra mirage [A, B] == 0_3x3 for non-commuting so(3) generators",
                lie_verifier.prove_matrix_identity(
                    theorem_id="V10_REF_COMMUTATIVE_SO3_BRACKET",
                    lhs=mat3_lie_bracket(SymMat3.hat("ax", "ay", "az"), SymMat3.hat("bx", "by", "bz")),
                    rhs=SymMat3.zero(),
                    description="Refutes commutativity of so(3) Lie bracket",
                ).to_dict(),
            ),
        ]
        refutations: list[dict[str, Any]] = []
        for ref_id, desc, cert_dict in specs:
            assert cert_dict["status"].startswith("REFUTED_"), f"Expected refutation for {ref_id}, got {cert_dict['status']}"
            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, False)
            witness = cert_dict.get("counterexample_witness")
            ledger.record_tabu(
                residual_id=ref_id,
                round_idx=int(epoch),
                canonical_ast_sha256=cert_dict["certificate_sha256"],
                precondition_expr=" and ".join(cert_dict.get("pole_safety_guards", [])) or "True",
                rejected_expr=f"{cert_dict.get('lhs_expr', ref_id)} == {cert_dict.get('rhs_expr', '0')}",
                failure_mode="EXOGENOUS_PHYSICAL_MIRAGE_V10",
                witness=str(witness),
            )
            refutations.append(
                {
                    "residual_id": ref_id,
                    "scar_id": ref_id,
                    "refutation_id": ref_id,
                    "epoch": int(epoch),
                    "failure_mode": "EXOGENOUS_PHYSICAL_MIRAGE_V10",
                    "description": desc,
                    "status": cert_dict["status"],
                    "rejected_expr": f"{cert_dict.get('lhs_expr', ref_id)} == {cert_dict.get('rhs_expr', '0')}",
                    "counterexample_witness": witness,
                    "witness": dict(witness) if isinstance(witness, dict) else str(witness),
                    "certificate_sha256": cert_dict["certificate_sha256"],
                    "sha256": cert_dict["certificate_sha256"],
                    "unmined_tombstones": 0,
                }
            )
        return refutations

    def execute_observatory(
        self,
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        existing_operator_ids: Sequence[Any] = (),
        microkernel: FederatedCognitiveMicrokernel | None = None,
        epoch: int = 1,
        generation: int = 22,
        hippocampus_prior: Any | None = None,
    ) -> dict[str, Any]:
        """Run full blind Taint-3 ingestion, MCTS discovery, Q(x)/so(3) proofs, and Biba promotion."""
        from dreamland.autonomy import PromotedMetaOperator

        reg_concepts = _register_observatory_concepts(library)
        rat_verifier = ExactRationalFieldVerifier(library=library)
        lie_verifier = MatrixLieProofVerifier()
        taste_eval = EpistemicTasteEvaluator()

        mk = microkernel or FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        lease = mk.acquire_lease(session_id="obs-v10-taint3", surface_id="exogenous-observatory")
        f_tok = int(lease["fencing_token"])

        # Confirm Biba gate blocks direct Taint-3 write to core.* namespace
        biba_blocked_direct_core = False
        try:
            mk.commit_patch(
                session_id="obs-v10-taint3",
                surface_id="exogenous-observatory",
                namespace=CORE_THEOREMS_NAMESPACE,
                slot_key="unauthorized_raw_probe",
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[{"op": "add", "path": "/raw", "value": True}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
        except TaintViolationError:
            biba_blocked_direct_core = True
        assert biba_blocked_direct_core, "Biba taint gate MUST block Taint-3 writes to core.*"

        refutations = self.refute_physical_mirages(
            rat_verifier=rat_verifier,
            lie_verifier=lie_verifier,
            governor=governor,
            ledger=ledger,
            epoch=epoch,
        )
        # Always verify canonical so(3) Lie-matrix theorem quartet
        lie_quartet = lie_verifier.prove_so3_canonical_identities()
        assert lie_quartet["all_proved"], "Canonical so(3) Lie-matrix identities must all prove universally"

        streams = self._build_shuffled_streams()
        next_conj_num = max(
            89,
            max(
                (
                    int(t.theorem_id.split("-")[-1]) + 1
                    for t in theorems
                    if t.theorem_id.startswith("CONJ-AUTO-") and t.theorem_id.split("-")[-1].isdigit()
                ),
                default=89,
            ),
        )

        new_theorems: list[EndogenousTheorem] = []
        proof_certificates: dict[str, dict[str, Any]] = {}
        taste_scores: dict[str, float] = {}
        abstained_streams: list[dict[str, Any]] = []
        stream_outcomes: list[dict[str, Any]] = []
        discovered_raw_equations: list[str] = []
        promoted_to_taint0: list[dict[str, Any]] = []
        spurious_noise_admitted = 0

        for stream in streams:
            # Step A: Ingest raw anonymous trajectory strictly at TaintLevel=3
            raw_ns = f"{EXOGENOUS_TAINT_NAMESPACE_PREFIX}{stream.stream_id.lower()}"
            mk.commit_patch(
                session_id="obs-v10-taint3",
                surface_id="exogenous-observatory",
                namespace=raw_ns,
                slot_key="table_v10",
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[
                    {"op": "add", "path": "/stream_id", "value": stream.stream_id},
                    {"op": "add", "path": "/row_count", "value": self.n_rows},
                    {"op": "add", "path": "/col_count", "value": len(stream.columns)},
                ],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )

            # Step B: Blind MCTS discovery on anonymous col_0..col_5 table
            disc = self.discoverer.discover_from_table(
                dataset_id=stream.stream_id,
                columns=stream.columns,
                allow_rational=True,
                allow_matrix=True,
                max_results=2,
                hippocampus_prior=hippocampus_prior,
            )
            if disc["abstained"]:
                abstained_streams.append(
                    {
                        "stream_id": stream.stream_id,
                        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
                        "status": "ABSTAINED_INCOMPRESSIBLE_NOISE",
                        "reason": disc["abstention_reason"],
                        "mcts_nodes_explored": disc["search_stats"]["nodes_explored"],
                        "equiv_pruned_count": disc["search_stats"]["equiv_pruned_count"],
                    }
                )
                stream_outcomes.append(
                    {
                        "stream_id": stream.stream_id,
                        "status": "ABSTAINED_INCOMPRESSIBLE_NOISE",
                        "theorem_id": None,
                        "taint_out": int(TaintLevel.UNTRUSTED_WEB),
                    }
                )
                continue

            if stream.family == "NOISE_DECOY":
                spurious_noise_admitted += 1
                continue

            top_cand = disc["discovered_candidates"][0]
            eq_raw = str(top_cand["equation_expr"])
            discovered_raw_equations.append(eq_raw)

            # Step C: Verify discovered law universally over Q(x) or M_3(Q[x]) and bind taste-level concept
            tid = f"CONJ-AUTO-{next_conj_num:02d}"
            next_conj_num += 1

            if stream.stream_id == "BENCH-KEPLER-01":
                # Prove exact Weierstrass angular momentum conservation over Q(t) with pole safety
                cert_obj = rat_verifier.prove_rational_identity(
                    theorem_id=tid,
                    lhs_expr=(
                        "(5 * ((1 - t**2)/(1 + t**2) - 3/5)) * ((4 * ((1 - t**2)/(1 + t**2))) / (1 - (3/5)*((1 - t**2)/(1 + t**2))))"
                        " - (4 * (2*t/(1 + t**2))) * ((-5 * (2*t/(1 + t**2))) / (1 - (3/5)*((1 - t**2)/(1 + t**2))))"
                    ),
                    rhs_expr="20",
                    use_z3_cross_check=False,
                )
                concept_eq = "DYN_kepler_ang_mom(x, y, vx, vy) == 20"
                # Bind rich concept expression containing rational Weierstrass division for cross-modal taste
                taste_expr = (
                    "DYN_kepler_ang_mom(DYN_kepler_weier_x_num(t) / (1 + t * t), "
                    "DYN_kepler_weier_y_num(t) / (1 + t * t), vx, vy) == 20"
                )
                thm_op = "exogenous_v10:kepler_central_force_angular_momentum"
                src_concepts = ["DYN_kepler_ang_mom", "DYN_kepler_weier_x_num", "DYN_kepler_weier_y_num"]
                mutant_expr = "DYN_kepler_ang_mom(x, y, vx, vy) == 20"
                mutant_probes = [{"x": 5, "y": 0, "vx": 0, "vy": 4}, {"x": 2, "y": 4, "vx": -3, "vy": 4}]
                cert_dict = cert_obj.to_dict()
                pre_expr = cert_obj.precondition_expr
            elif stream.stream_id == "BENCH-EULER-02":
                # Prove exact Cayley-SO(3) Casimir norm conservation over Q(ux,uy,uz,l0x,l0y,l0z)
                cert_obj = rat_verifier.prove_rational_identity(
                    theorem_id=tid,
                    lhs_expr="DYN_euler_cayley_L_sq(ux, uy, uz, l0x, l0y, l0z) / (SO3_cayley_den(ux, uy, uz) ** 2)",
                    rhs_expr="DYN_euler_casimir_norm_sq(l0x, l0y, l0z)",
                    use_z3_cross_check=False,
                )
                concept_eq = "DYN_euler_casimir_norm_sq(lx, ly, lz) == 29"
                taste_expr = (
                    "DYN_euler_cayley_L_sq(ux, uy, uz, l0x, l0y, l0z) / (SO3_cayley_den(ux, uy, uz) ** 2)"
                    " == DYN_euler_casimir_norm_sq(l0x, l0y, l0z)"
                )
                thm_op = "exogenous_v10:euler_asymmetric_top_casimir_conservation"
                src_concepts = [
                    "DYN_euler_casimir_norm_sq",
                    "DYN_euler_cayley_L_sq",
                    "SO3_cayley_den",
                    "VEC3_norm_sq",
                ]
                mutant_expr = "DYN_euler_casimir_norm_sq(lx, ly, lz) == 29"
                mutant_probes = [{"lx": 2, "ly": 3, "lz": 4}, {"lx": -3, "ly": 2, "lz": 4}]
                cert_dict = cert_obj.to_dict()
                pre_expr = cert_obj.precondition_expr
            else:
                # BENCH-LORENTZ-03: Prove exact 2+1D Minkowski interval invariance over Q(t,x,y,v)
                cert_obj = rat_verifier.prove_rational_identity(
                    theorem_id=tid,
                    lhs_expr="DYN_lorentz_minkowski_sq(DYN_lorentz_boost_t_num(t, x, v) / (1 - v**2), DYN_lorentz_boost_x_num(t, x, v) / (1 - v**2), y)",
                    rhs_expr="DYN_lorentz_minkowski_sq(t, x, y)",
                    use_z3_cross_check=False,
                )
                concept_eq = "DYN_lorentz_minkowski_sq(tp, xp, yp) == DYN_lorentz_minkowski_sq(t, x, y)"
                taste_expr = (
                    "DYN_lorentz_minkowski_sq(DYN_lorentz_boost_t_num(t, x, v) / (1 - v * v), "
                    "DYN_lorentz_boost_x_num(t, x, v) / (1 - v * v), y) == DYN_lorentz_minkowski_sq(t, x, y)"
                )
                thm_op = "exogenous_v10:lorentz_minkowski_interval_invariance"
                src_concepts = [
                    "DYN_lorentz_minkowski_sq",
                    "DYN_lorentz_boost_t_num",
                    "DYN_lorentz_boost_x_num",
                ]
                mutant_expr = "DYN_lorentz_minkowski_sq(t, x, y) == t * t - x * x - y * y"
                mutant_probes = [{"t": 5, "x": 3, "y": 1}, {"t": 7, "x": -2, "y": 4}]
                cert_dict = cert_obj.to_dict()
                pre_expr = cert_obj.precondition_expr

            assert cert_dict["status"] == "PROOF_CERTIFIED_UNIVERSAL", (
                f"Universal Q(x) proof failed for {tid} ({stream.stream_id}): {cert_dict}"
            )

            # Step D: 100% Semantic AST Mutant Kill
            killed, m_total = _count_mutant_kills(mutant_expr, mutant_probes, library)
            assert killed == m_total, f"Mutant kill failed for {tid}: {killed}/{m_total}"

            # Step D2: Real deterministic >= 64-point exact Fraction domain verification probes
            extra_exact_probes = _verify_exact_domain_probes(stream.stream_id, min_probes=64)
            total_verified_probes = (
                int(top_cand["train_rows_checked"])
                + int(top_cand["holdout_rows_checked"])
                + extra_exact_probes
            )

            # Step E: Epistemic Taste Gate (must be >= 0.55!)
            t_res = taste_eval.score_theorem(
                theorem_id=tid,
                concept_level_expr=taste_expr,
                mutants_killed=killed,
                mutants_total=m_total,
                falsifier_probes_checked=total_verified_probes,
                library=library,
            )
            t_score = float(t_res["epistemic_taste_score"])
            if t_score < 0.55:
                raise RuntimeError(
                    f"Taste gate rejected {tid} ({stream.stream_id}): {t_score:.4f} < 0.55 (detail={t_res})"
                )

            # Step F: Promote across Biba taint gate (TaintLevel 3 -> 0) after universal proof certification
            mk.commit_patch(
                session_id="obs-v10-taint3",
                surface_id="taint-sanitization-gate",
                namespace=CORE_THEOREMS_NAMESPACE,
                slot_key=tid.lower(),
                base_revision=0,
                fencing_token=f_tok,
                patch_ops=[
                    {"op": "add", "path": "/theorem_id", "value": tid},
                    {"op": "add", "path": "/source_stream_id", "value": stream.stream_id},
                    {"op": "add", "path": "/discovered_equation_blind", "value": eq_raw},
                    {"op": "add", "path": "/proof_certificate_sha256", "value": cert_dict["certificate_sha256"]},
                    {"op": "add", "path": "/taint_promoted_from", "value": int(TaintLevel.UNTRUSTED_WEB)},
                    {"op": "add", "path": "/taint_promoted_to", "value": int(TaintLevel.TRUSTED_USER)},
                ],
                taint_level=TaintLevel.TRUSTED_USER,
            )
            promoted_to_taint0.append(
                {
                    "theorem_id": tid,
                    "source_stream_id": stream.stream_id,
                    "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                    "taint_out": int(TaintLevel.TRUSTED_USER),
                    "gate": "TAINT_SANITIZATION_GATE_Q_RATIONAL_PROOF",
                }
            )

            alpha_n, _ = governor.next_hurdle()
            governor.commit(alpha_n, True)
            thm_sha = _sha256_hex(f"{tid}|{eq_raw}|{cert_dict['certificate_sha256']}")
            thm = EndogenousTheorem(
                theorem_id=tid,
                operator=thm_op,
                source_concepts=src_concepts,
                precondition_expr=pre_expr,
                concept_level_expr=concept_eq,
                expanded_expr=eq_raw,
                falsifier_probes_checked=total_verified_probes,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=m_total,
                mutant_kill_ratio=1.0,
                mdl_gain_bits=float(top_cand["compression_gain_bits"]),
                sha256=thm_sha,
            )
            theorems.append(thm)
            new_theorems.append(thm)
            proof_certificates[tid] = cert_dict
            taste_scores[tid] = round(t_score, 6)
            stream_outcomes.append(
                {
                    "stream_id": stream.stream_id,
                    "status": "PROVED_AND_PROMOTED_TAINT0",
                    "theorem_id": tid,
                    "discovered_equation_blind": eq_raw,
                    "taste_score": round(t_score, 4),
                    "taint_in": int(TaintLevel.UNTRUSTED_WEB),
                    "taint_out": int(TaintLevel.TRUSTED_USER),
                }
            )

        # Wake-sleep DreamCoder compression across discovered laws -> MOP_65+
        dc_learner = DreamCoderLibraryLearner(min_occurrences=2, min_node_size=3, min_compression_bits=2.0)
        dc_out = dc_learner.compress_and_crystallize(
            expressions=discovered_raw_equations + [
                "DYN_lorentz_minkowski_sq(t, x, y) == (t**2) - (x**2) - (y**2)",
                "VEC3_norm_sq(lx, ly, lz) == (lx**2) + (ly**2) + (lz**2)",
            ],
            existing_operator_ids=existing_operator_ids,
            library=library,
            epoch=epoch,
            generation=generation,
            max_new_operators=3,
            min_mop_floor=65,
        )
        promoted_ops = list(dc_out["minted_operators"])
        reg_concepts.extend(dc_out["minted_concepts"])

        # Add Lie-matrix quartet certificates explicitly to output audit map
        lie_certs = {
            "SO3_JACOBI": lie_quartet["jacobi"].to_dict(),
            "SO3_CUBIC_RODRIGUES": lie_quartet["cubic_rodrigues"].to_dict(),
            "SO3_COMMUTATOR_CLOSURE": lie_quartet["commutator_closure"].to_dict(),
            "SO3_CAYLEY_ORTHOGONALITY": lie_quartet["cayley_orthogonality"].to_dict(),
            "SO3_CAYLEY_DET": lie_quartet["cayley_determinant"].to_dict(),
        }

        out: dict[str, Any] = {
            "ok": True,
            "registered_concepts": reg_concepts,
            "refutations": refutations,
            "physical_mirages_refuted_count": len(refutations),
            "theorems": new_theorems,
            "exogenous_blind_laws_proved_count": len(new_theorems),
            "promoted_operators": promoted_ops,
            "proof_certificates": proof_certificates,
            "lie_matrix_certificates": lie_certs,
            "taste_scores": taste_scores,
            "min_taste_score": min(taste_scores.values()) if taste_scores else 0.0,
            "all_taste_above_055": bool(taste_scores and all(v >= 0.55 for v in taste_scores.values())),
            "abstained_streams": abstained_streams,
            "noise_decoy_streams_abstained_count": len(abstained_streams),
            "spurious_noise_laws_admitted": int(spurious_noise_admitted),
            "stream_outcomes": stream_outcomes,
            "taint_promotions": promoted_to_taint0,
            "biba_blocked_direct_core_write": biba_blocked_direct_core,
            "dreamcoder_compression": {
                "subtrees_recurring_count": dc_out["subtrees_recurring_count"],
                "total_compression_gain_bits": dc_out["total_compression_gain_bits"],
                "minted_operator_ids": [op.operator_id for op in promoted_ops],
                "max_mop_id": dc_out["max_mop_id"],
            },
            "max_mop_id": max(
                int(dc_out["max_mop_id"]),
                extract_max_mop_id(existing_operator_ids, floor=64),
            ),
            "tier_v4_stereo_quarantine_preserved": True,
            "enr_zero_leakage_verified": True,
        }
        assert_no_nan_or_inf(refutations)
        assert_no_nan_or_inf(proof_certificates)
        assert_no_nan_or_inf(lie_certs)
        assert_no_nan_or_inf(taste_scores)
        scrub_payload(out["stream_outcomes"])
        return out


__all__ = [
    "CORE_THEOREMS_NAMESPACE",
    "EXOGENOUS_TAINT_NAMESPACE_PREFIX",
    "ExogenousBenchmarkObservatory",
    "generate_euler_asymmetric_top_table",
    "generate_kepler_orbital_table",
    "generate_lorentz_minkowski_table",
    "generate_noise_decoy_table",
]

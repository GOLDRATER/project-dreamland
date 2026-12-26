"""3D Euclidean, so(3) Lie algebra, Cayley-Rodrigues & stereo kinematics tests (+ @pytest.mark.deep tier)."""

from __future__ import annotations

import pytest

from dreamland.ast_mdl import ConceptLibrary
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import AutonomyTelemetryAuditor
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel, TaintViolationError
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.proof_kernel import PiecewisePolyhedralBranchProver
from dreamland.spatial_kinematics import (
    PLAN_62_ID,
    SPATIAL_KINEMATIC_PRIMITIVE_SPECS,
    SpatialKinematicsCurriculum,
    build_kinematic_concept_library,
    run_deep_taint3_kinematic_stress,
)
from dream_mcp.store import InMemoryGcsStore


def _prove(lhs: str, rhs: str, pre: str = "(wx >= -10) and (vy >= -10)", tid: str = "T-KIN") -> str:
    lib = build_kinematic_concept_library()
    cert = PiecewisePolyhedralBranchProver(lib).prove_identity(
        theorem_id=tid, precondition_expr=pre, lhs_expr=lhs, rhs_expr=rhs
    )
    return cert.status


def test_kinematic_primitives_registered_count() -> None:
    lib = build_kinematic_concept_library()
    assert len(SPATIAL_KINEMATIC_PRIMITIVE_SPECS) == 18
    for name, *_ in SPATIAL_KINEMATIC_PRIMITIVE_SPECS:
        assert name in lib


def test_vec3_dot_symmetry_and_norm_sq_consistency() -> None:
    assert (
        _prove(
            "VEC3_dot(ax, ay, az, bx, by, bz)",
            "VEC3_dot(bx, by, bz, ax, ay, az)",
            "(ax >= -5) and (bx >= -5)",
        )
        == "PROOF_CERTIFIED_UNIVERSAL"
    )
    assert (
        _prove(
            "VEC3_dot(vx, vy, vz, vx, vy, vz)",
            "VEC3_norm_sq(vx, vy, vz)",
            "(vx >= -5)",
        )
        == "PROOF_CERTIFIED_UNIVERSAL"
    )


def test_cross_product_anticommutativity_and_orthogonality() -> None:
    assert (
        _prove(
            "VEC3_cross_x(ax, ay, az, bx, by, bz) + VEC3_cross_x(bx, by, bz, ax, ay, az)",
            "0",
            "(ax >= -5)",
        )
        == "PROOF_CERTIFIED_UNIVERSAL"
    )
    assert (
        _prove(
            "VEC3_dot(ax, ay, az, VEC3_cross_x(ax, ay, az, bx, by, bz), VEC3_cross_y(ax, ay, az, bx, by, bz), VEC3_cross_z(ax, ay, az, bx, by, bz))",
            "0",
            "(ax >= -5)",
        )
        == "PROOF_CERTIFIED_UNIVERSAL"
    )


def test_so3_hat_skew_symmetry_and_dot_nullity() -> None:
    assert (
        _prove(
            "VEC3_dot(wx, wy, wz, SO3_hat_x(wx, wy, wz, vx, vy, vz), SO3_hat_y(wx, wy, wz, vx, vy, vz), SO3_hat_z(wx, wy, wz, vx, vy, vz))",
            "0",
        )
        == "PROOF_CERTIFIED_UNIVERSAL"
    )


def test_so3_hat_energy_partition_lagrange_identity() -> None:
    lhs = "(SO3_hat_x(wx, wy, wz, vx, vy, vz) ** 2) + (SO3_hat_y(wx, wy, wz, vx, vy, vz) ** 2) + (SO3_hat_z(wx, wy, wz, vx, vy, vz) ** 2)"
    rhs = "(VEC3_norm_sq(wx, wy, wz) * VEC3_norm_sq(vx, vy, vz)) - (VEC3_dot(wx, wy, wz, vx, vy, vz) ** 2)"
    assert _prove(lhs, rhs) == "PROOF_CERTIFIED_UNIVERSAL"


def test_so3_hat_sq_bac_cab_vector_triple_identity() -> None:
    lhs = "SO3_hat_sq_x(wx, wy, wz, vx, vy, vz)"
    rhs = "(VEC3_dot(wx, wy, wz, vx, vy, vz) * wx) - (VEC3_norm_sq(wx, wy, wz) * vx)"
    assert _prove(lhs, rhs) == "PROOF_CERTIFIED_UNIVERSAL"


def test_so3_jacobi_identity_exact_universal() -> None:
    lhs = (
        "SO3_hat_x(ax, ay, az, SO3_hat_x(bx, by, bz, cx, cy, cz), SO3_hat_y(bx, by, bz, cx, cy, cz), SO3_hat_z(bx, by, bz, cx, cy, cz)) + "
        "SO3_hat_x(bx, by, bz, SO3_hat_x(cx, cy, cz, ax, ay, az), SO3_hat_y(cx, cy, cz, ax, ay, az), SO3_hat_z(cx, cy, cz, ax, ay, az)) + "
        "SO3_hat_x(cx, cy, cz, SO3_hat_x(ax, ay, az, bx, by, bz), SO3_hat_y(ax, ay, az, bx, by, bz), SO3_hat_z(ax, ay, az, bx, by, bz))"
    )
    assert _prove(lhs, "0", "(ax >= -5)") == "PROOF_CERTIFIED_UNIVERSAL"


def test_cayley_rodrigues_norm_conservation_exact() -> None:
    lhs = "VEC3_norm_sq(SO3_cayley_num_x(wx, wy, wz, vx, vy, vz), SO3_cayley_num_y(wx, wy, wz, vx, vy, vz), SO3_cayley_num_z(wx, wy, wz, vx, vy, vz))"
    rhs = "(SO3_cayley_den(wx, wy, wz) ** 2) * VEC3_norm_sq(vx, vy, vz)"
    assert _prove(lhs, rhs) == "PROOF_CERTIFIED_UNIVERSAL"


def test_cayley_rodrigues_axis_fixed_point() -> None:
    lhs = "SO3_cayley_num_x(wx, wy, wz, wx, wy, wz)"
    rhs = "SO3_cayley_den(wx, wy, wz) * wx"
    assert _prove(lhs, rhs) == "PROOF_CERTIFIED_UNIVERSAL"


def test_stereo_parallax_bilinear_identity() -> None:
    lhs = "STEREO_parallax_diff_num(f_px, base_mm, STEREO_disp_px(xl1, xr1), STEREO_disp_px(xl2, xr2))"
    rhs = "STEREO_triang_prod(xl2, xr2, f_px * base_mm) - STEREO_triang_prod(xl1, xr1, f_px * base_mm)"
    assert _prove(lhs, rhs, "(f_px >= 1) and (base_mm >= 1) and (xl1 >= xr1 + 1) and (xl2 >= xr2 + 1)") == "PROOF_CERTIFIED_UNIVERSAL"


def test_dream_proof_kernel_mode_handles_so3_and_rejects_bad_syntax() -> None:
    eng = AtDreamSovereignEngine(store=InMemoryGcsStore())
    ok = eng.dream(
        mode="PROOF_KERNEL",
        conjecture_id="PK-SO3-DOT",
        candidate_expr="VEC3_dot(ax, ay, az, bx, by, bz)",
        reference_expr="VEC3_dot(bx, by, bz, ax, ay, az)",
        precondition_expr="(ax >= -5)",
    )
    assert ok["ok"] is True
    assert ok["certificate"]["status"] == "PROOF_CERTIFIED_UNIVERSAL"

    bad = eng.dream(
        mode="PROOF_KERNEL",
        conjecture_id="PK-BAD-SYNTAX",
        candidate_expr="unknown_fn(wx)",
        reference_expr="0",
    )
    assert bad["ok"] is False and bad["status"] == "REJECTED_SANDBOX_OR_SYNTAX"


def test_refutes_linearized_small_angle_and_stereo_approximations() -> None:
    lib = ConceptLibrary()
    refs = SpatialKinematicsCurriculum().refute_linearized_approximations(
        lib, FosterStineAlphaGovernor(), BiTemporalChronosLedger(), epoch=1
    )
    assert len(refs) == 3
    ids = {r["residual_id"] for r in refs}
    assert ids == {
        "RES-V90-LIN-SO3-NORM",
        "RES-V90-TAYLOR2-RODRIGUES-NORM",
        "RES-V90-LIN-STEREO-DISP",
    }
    assert all(r["unmined_tombstones"] == 0 and bool(r["witness"]) for r in refs)


def test_curriculum_discovers_3_laws_abstains_on_all_noise_and_zero_leakage() -> None:
    lib = ConceptLibrary()
    out = SpatialKinematicsCurriculum(seed=20260900).execute_curriculum(
        library=lib,
        governor=FosterStineAlphaGovernor(),
        ledger=BiTemporalChronosLedger(),
        theorems=[None] * 85,  # type: ignore[list-item]
        epoch=1,
        generation=21,
    )
    assert out["plan_id"] == PLAN_62_ID
    assert out["kinematic_so3_laws_proved_count"] == 3
    assert out["linearized_3d_mirages_refuted_count"] == 3
    assert len(out["abstained_streams"]) == 3
    assert out["spurious_noise_laws_admitted"] == 0
    assert sum(1 for v in out["taste_scores"].values() if v >= 0.50) >= 2
    for thm in out["new_theorems"]:
        assert thm.mutant_kill_ratio == 1.0
        assert thm.falsifier_probes_checked >= 60

    audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
        "U_core_512 = diag(U_core_128, U_new_384x20) d_in=512 d_core=32 so(3)",
        out["new_theorems"],
    )
    assert audit["prompt_leakage_audit_passed"] is True
    assert audit["mean_enr"] == 1.0


def test_naive_linearized_so3_counterexample_is_strictly_positive_drift() -> None:
    # At w=(1,0,0), v=(0,1,0): (I + [w]_x) v = (0,1,1), norm^2 = 2 > 1
    assert _prove(
        "VEC3_norm_sq(vx + SO3_hat_x(wx, wy, wz, vx, vy, vz), vy + SO3_hat_y(wx, wy, wz, vx, vy, vz), vz + SO3_hat_z(wx, wy, wz, vx, vy, vz))",
        "VEC3_norm_sq(vx, vy, vz)",
        "(wx >= 1) and (vy >= 1)",
    ) == "REFUTED_COUNTEREXAMPLE"


def test_so3_hat_linearity_in_vector_argument() -> None:
    lhs = "SO3_hat_z(wx, wy, wz, vx + ux, vy + uy, vz + uz)"
    rhs = "SO3_hat_z(wx, wy, wz, vx, vy, vz) + SO3_hat_z(wx, wy, wz, ux, uy, uz)"
    assert _prove(lhs, rhs, "(wx >= -3) and (ux >= -3)") == "PROOF_CERTIFIED_UNIVERSAL"


def test_stereo_disp_sign_flip_antisymmetry() -> None:
    assert (
        _prove("STEREO_disp_px(xl, xr) + STEREO_disp_px(xr, xl)", "0", "(xl >= 0) and (xr >= 0)")
        == "PROOF_CERTIFIED_UNIVERSAL"
    )


def test_stereo_triang_prod_scales_linearly_with_baseline() -> None:
    assert (
        _prove(
            "STEREO_triang_prod(xl, xr, 2 * z_mm)",
            "2 * STEREO_triang_prod(xl, xr, z_mm)",
            "(xl >= 0) and (xr >= 0) and (z_mm >= 1)",
        )
        == "PROOF_CERTIFIED_UNIVERSAL"
    )


# ---------------------------------------------------------------------------
# Tier 2: @pytest.mark.deep — Long-Horizon Exogenous Taint-3 Stress Checks
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_taint3_512_step_cayley_rodrigues_vs_euler_drift() -> None:
    res = run_deep_taint3_kinematic_stress(steps=512, seed=20260901)
    assert res["steps"] == 512
    assert res["max_cayley_norm_sq_err"] < 1e-6
    assert res["max_euler_norm_sq_err"] > 10.0
    assert res["cayley_dominates_euler"] is True


@pytest.mark.deep
def test_deep_taint3_dense_6d_so3_lattice_stress() -> None:
    lib = build_kinematic_concept_library()
    prover = PiecewisePolyhedralBranchProver(lib)
    # Multi-axis full-degree Cayley-Rodrigues orthogonality on inner product of two rotated vectors
    lhs = (
        "VEC3_dot("
        "SO3_cayley_num_x(wx, wy, wz, ax, ay, az), "
        "SO3_cayley_num_y(wx, wy, wz, ax, ay, az), "
        "SO3_cayley_num_z(wx, wy, wz, ax, ay, az), "
        "SO3_cayley_num_x(wx, wy, wz, bx, by, bz), "
        "SO3_cayley_num_y(wx, wy, wz, bx, by, bz), "
        "SO3_cayley_num_z(wx, wy, wz, bx, by, bz))"
    )
    rhs = "(SO3_cayley_den(wx, wy, wz) ** 2) * VEC3_dot(ax, ay, az, bx, by, bz)"
    cert = prover.prove_identity(
        theorem_id="DEEP-SO3-INNER-PRESERVE",
        precondition_expr="(wx >= -20) and (ax >= -20) and (bx >= -20)",
        lhs_expr=lhs,
        rhs_expr=rhs,
    )
    assert cert.status == "PROOF_CERTIFIED_UNIVERSAL"


@pytest.mark.deep
def test_deep_taint3_stereo_parallax_multi_step_polyhedral_sweep() -> None:
    lib = build_kinematic_concept_library()
    prover = PiecewisePolyhedralBranchProver(lib)
    for delta in (1, 3, 7, 15, 31):
        cert = prover.prove_identity(
            theorem_id=f"DEEP-STEREO-SWEEP-{delta}",
            precondition_expr=f"(f_px >= 1) and (base_mm >= 1) and (d0 >= 1) and (disp_a >= d0 + {delta})",
            lhs_expr="(f_px * base_mm) * (((2 * d0) - disp_a) * disp_a)",
            rhs_expr="(f_px * base_mm) * (d0 ** 2)",
        )
        assert cert.status == "REFUTED_COUNTEREXAMPLE"
        assert cert.counterexample_witness is not None


@pytest.mark.deep
def test_deep_taint3_mvcc_sanitization_gate_blocks_raw_and_allows_certified() -> None:
    store = InMemoryGcsStore()
    mk = FederatedCognitiveMicrokernel(store)
    lease = mk.acquire_lease(session_id="deep-kin", surface_id="bench")
    f_tok = int(lease["fencing_token"])

    # Raw Taint-3 write into core.kinematics MUST fail closed
    with pytest.raises(TaintViolationError):
        mk.commit_patch(
            session_id="deep-kin",
            surface_id="bench",
            namespace="core.kinematics",
            slot_key="so3",
            base_revision=0,
            fencing_token=f_tok,
            patch_ops=[{"op": "add", "path": "/raw_bench", "value": "unverified"}],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )

    # Raw Taint-3 write into isolated sensory.raw.benchmarks.* succeeds
    raw_c = mk.commit_patch(
        session_id="deep-kin",
        surface_id="bench",
        namespace="sensory.raw.benchmarks",
        slot_key="so3_run",
        base_revision=0,
        fencing_token=f_tok,
        patch_ops=[{"op": "add", "path": "/steps", "value": 512}],
        taint_level=TaintLevel.UNTRUSTED_WEB,
    )
    assert raw_c["revision"] == 1

    # Verified deductive proof summary promotes cleanly into core.kinematics
    stress = run_deep_taint3_kinematic_stress(steps=128, seed=99)
    assert stress["cayley_dominates_euler"] is True
    prom_c = mk.commit_patch(
        session_id="deep-kin",
        surface_id="bench",
        namespace="core.kinematics",
        slot_key="so3",
        base_revision=0,
        fencing_token=f_tok,
        patch_ops=[{"op": "add", "path": "/certified_steps", "value": stress["steps"]}],
        taint_level=TaintLevel.VERIFIED_WORKSPACE,
    )
    assert prom_c["revision"] == 1

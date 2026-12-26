"""Unit and deep stress tests for ExactRationalFieldVerifier Q(x) and MatrixLieProofVerifier 3x3."""

from __future__ import annotations

from fractions import Fraction

import pytest

from dreamland.proof_kernel import QPoly
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    MatrixLieProofVerifier,
    QRational,
    SymMat3,
    SymRatMat3,
    get_solver_backend_info,
    mat3_lie_bracket,
)


def test_solver_backend_reports_pure_python_exact_fallback() -> None:
    info = get_solver_backend_info()
    assert info["primary_exact_engine"] == "pure_python_qpoly_symmat3"
    assert info["exact_fallback_active"] is True


def test_qrational_cross_multiplication_and_pole_guards() -> None:
    v = ExactRationalFieldVerifier()
    # (x^2 - 1)/(x - 1) == x + 1 with explicit pole guard (x - 1) != 0
    cert = v.prove_rational_identity(
        theorem_id="RAT-CANCEL-01",
        lhs_expr="(x**2 - 1) / (x - 1)",
        rhs_expr="x + 1",
    )
    assert cert.status == "PROOF_CERTIFIED_UNIVERSAL"
    assert cert.field_domain == "Q(x)"
    assert cert.canonical_cross_diff_poly == "0"
    assert any("x - 1" in g and "!= 0" in g for g in cert.pole_safety_guards)
    assert cert.counterexample_witness is None


def test_qrational_lorentz_boost_interval_invariance() -> None:
    v = ExactRationalFieldVerifier()
    cert = v.prove_rational_identity(
        theorem_id="RAT-LORENTZ-01",
        lhs_expr=(
            "(((1 + v**2)/(1 - v**2))*t - (2*v/(1 - v**2))*x)**2"
            " - (((1 + v**2)/(1 - v**2))*x - (2*v/(1 - v**2))*t)**2"
        ),
        rhs_expr="t**2 - x**2",
    )
    assert cert.status == "PROOF_CERTIFIED_UNIVERSAL"
    assert cert.canonical_cross_diff_poly == "0"
    assert any("!= 0" in g for g in cert.pole_safety_guards)


def test_qrational_refutes_false_identity_with_pole_safe_witness() -> None:
    v = ExactRationalFieldVerifier()
    cert = v.prove_rational_identity(
        theorem_id="RAT-FALSE-01",
        lhs_expr="1 / (x - 1)",
        rhs_expr="1 / (x + 1)",
    )
    assert cert.status == "REFUTED_WITH_COUNTEREXAMPLE"
    assert cert.counterexample_witness is not None
    xw = Fraction(cert.counterexample_witness["x"])
    assert xw != 1 and xw != -1
    assert Fraction(1) / (xw - 1) != Fraction(1) / (xw + 1)


def test_qrational_rejects_identically_zero_denominator() -> None:
    v = ExactRationalFieldVerifier()
    cert = v.prove_rational_identity(
        theorem_id="RAT-ZERODEN-01",
        lhs_expr="x / (y - y)",
        rhs_expr="0",
    )
    assert cert.status == "REFUTED_IDENTICALLY_ZERO_DENOMINATOR"


def test_qrational_sandbox_blocks_disallowed_ast_nodes() -> None:
    v = ExactRationalFieldVerifier()
    cert = v.prove_rational_identity(
        theorem_id="RAT-SANDBOX-01",
        lhs_expr="__import__('os').system('echo hi')",
        rhs_expr="0",
    )
    assert cert.status == "REJECTED_SANDBOX_OR_SYNTAX"


def test_symmat3_non_commutative_lie_bracket_and_trace_det() -> None:
    a = SymMat3.hat("ax", "ay", "az")
    b = SymMat3.hat("bx", "by", "bz")
    ab = a @ b
    ba = b @ a
    br = mat3_lie_bracket(a, b)
    assert not br.is_zero()
    assert br.tr().is_zero()
    assert (a.transpose() + a).is_zero()
    assert a.det().is_zero()
    assert (ab - ba).canonical_entries() == br.canonical_entries()


def test_matrix_lie_verifier_proves_so3_canonical_quartet() -> None:
    verifier = MatrixLieProofVerifier()
    quartet = verifier.prove_so3_canonical_identities()
    assert quartet["all_proved"] is True
    assert quartet["jacobi"].status == "PROOF_CERTIFIED_UNIVERSAL"
    assert quartet["cubic_rodrigues"].status == "PROOF_CERTIFIED_UNIVERSAL"
    assert quartet["commutator_closure"].status == "PROOF_CERTIFIED_UNIVERSAL"
    assert quartet["cayley_orthogonality"].status == "PROOF_CERTIFIED_UNIVERSAL"
    assert quartet["cayley_determinant"].status == "PROOF_CERTIFIED_UNIVERSAL"
    assert quartet["cayley_orthogonality"].algebra_domain == "M_3(Q(x))"


def test_matrix_lie_verifier_refutes_abelian_so3_claim() -> None:
    verifier = MatrixLieProofVerifier()
    cert = verifier.prove_matrix_identity(
        theorem_id="SO3-FALSE-ABELIAN",
        lhs=mat3_lie_bracket(SymMat3.hat("ax", "ay", "az"), SymMat3.hat("bx", "by", "bz")),
        rhs=SymMat3.zero(),
    )
    assert cert.status == "REFUTED_WITH_COUNTEREXAMPLE"
    assert cert.nonzero_entries_count > 0
    assert cert.counterexample_witness is not None


@pytest.mark.deep
def test_deep_projective_mobius_cross_ratio_invariance_over_qx() -> None:
    """Deep Q(x) check: Möbius transformation (a*z+b)/(c*z+d) preserves 4-point cross-ratio."""
    v = ExactRationalFieldVerifier()

    def mob(z: str) -> str:
        return f"((a * {z} + b) / (c * {z} + d))"

    lhs = (
        f"(({mob('z1')} - {mob('z3')}) * ({mob('z2')} - {mob('z4')})) / "
        f"(({mob('z1')} - {mob('z4')}) * ({mob('z2')} - {mob('z3')}))"
    )
    rhs = "((z1 - z3) * (z2 - z4)) / ((z1 - z4) * (z2 - z3))"
    cert = v.prove_rational_identity(
        theorem_id="DEEP-MOBIUS-CROSS-RATIO",
        lhs_expr=lhs,
        rhs_expr=rhs,
        use_z3_cross_check=False,
    )
    assert cert.status == "PROOF_CERTIFIED_UNIVERSAL"
    assert cert.canonical_cross_diff_poly == "0"
    assert len(cert.pole_safety_guards) >= 4


@pytest.mark.deep
def test_deep_cayley_matrix_triple_composition_and_trace_conservation() -> None:
    """Deep M_3(Q(x)) stress check: generic SO(3) Cayley rotation preserves determinant and trace of [v]_x."""
    verifier = MatrixLieProofVerifier()
    r = SymRatMat3.cayley("wx", "wy", "wz")
    # Similarity transform R @ A @ R^T preserves trace & antisymmetry
    v_hat = SymMat3.hat("vx", "vy", "vz").as_rat_mat3()
    sim = (r @ v_hat) @ r.transpose()
    assert sim.tr().equiv(QRational.zero())
    cert_skew = verifier.prove_matrix_identity(
        theorem_id="DEEP-SO3-SIM-SKEW",
        lhs=sim.transpose(),
        rhs=SymRatMat3(tuple(tuple(-e for e in row) for row in sim.rows)),
    )
    assert cert_skew.status == "PROOF_CERTIFIED_UNIVERSAL"

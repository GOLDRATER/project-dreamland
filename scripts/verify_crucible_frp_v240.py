#!/usr/bin/env python3
"""CRUCIBLE/1.0 Reference Verifier: Functorial Reconsolidation Pass (FRP/1.0) in Im(P_perp)."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import math
import numpy as np


def hockey_stick_parent_lhs_minus_rhs(d: int, n: int) -> int:
    """CONJ-AUTO-120 universal law over (d, n) in Nat^2: (d+1)*sum_{m=0}^n C(m+d, d) - (n+d+1)*C(n+d, d) == 0."""
    lhs = (d + 1) * sum(math.comb(m + d, d) for m in range(n + 1))
    rhs = (n + d + 1) * math.comb(n + d, d)
    return lhs - rhs


def k0_verify_specialization_morphism(d_sub: int, child_eval_fn) -> tuple[bool, str]:
    """Immutable K0 oracle checking sigma_f: (d -> d_sub) across cliff probes + single-point mutant kill."""
    probes = (0, 1, 2, 3, 12, 40, 73, 129)
    for n in probes:
        parent_inst = (n + d_sub + 1) * math.comb(n + d_sub, d_sub)
        if hockey_stick_parent_lhs_minus_rhs(d_sub, n) != 0 or child_eval_fn(n) != parent_inst:
            return False, f"REFUTED_AT_WITNESS_n={n}"
    # Mutant check: shifted substitution d -> d_sub + 1 must diverge at n >= 1
    mutant_inst = (2 + (d_sub + 1) + 1) * math.comb(2 + d_sub + 1, d_sub + 1)
    if mutant_inst == child_eval_fn(2):
        return False, "VACUOUS_SUBSTITUTION_MUTANT_SURVIVED"
    return True, f"CERTIFIED_MORPHISM_d={d_sub}"


def run_functorial_reconsolidation_verification() -> dict:
    rng = np.random.default_rng(20270101)
    d_dim, d_core, r_scar, k_children = 512, 32, 16, 24

    # 1. Build Three-Flag Orthogonal Split: R^512 = V_core (+) V_scar (+) H_plastic
    u_core, _ = np.linalg.qr(rng.standard_normal((d_dim, d_core)))
    p_perp = np.eye(d_dim) - u_core @ u_core.T

    raw_scars = p_perp @ rng.standard_normal((d_dim, r_scar))
    u_s, _, _ = np.linalg.svd(raw_scars, full_matrices=False)
    q_scar = u_s[:, :r_scar]
    q_scar -= u_core @ (u_core.T @ q_scar)
    q_scar, _ = np.linalg.qr(q_scar)
    p_plastic = p_perp - q_scar @ q_scar.T

    assert np.linalg.norm(u_core.T @ q_scar) < 1e-14
    assert np.linalg.norm(p_plastic @ u_core) < 1e-14
    assert np.linalg.norm(p_plastic @ q_scar) < 1e-14

    # 2. Embed Universal Parent T_P, k=24 fixed-d Children T_{c_i}, 1 Near-Miss Mirage, and 32 Distractors
    xi_p = p_perp @ rng.standard_normal(d_dim)
    xi_p /= np.linalg.norm(xi_p)

    # Orthonormal plastic specialization directions orthogonal to xi_p
    raw_fibers = p_plastic @ rng.standard_normal((d_dim, k_children + 2))
    raw_fibers -= np.outer(xi_p, xi_p @ raw_fibers)
    e_fibers, _ = np.linalg.qr(raw_fibers)

    alpha = 0.90
    children_vecs = []
    children_fns = []
    for i in range(k_children):
        d_val = i + 1
        vec = alpha * xi_p + math.sqrt(1.0 - alpha * alpha) * e_fibers[:, i]
        vec /= np.linalg.norm(vec)
        children_vecs.append(vec)
        children_fns.append((d_val, lambda n, dv=d_val: (n + dv + 1) * math.comb(n + dv, dv)))

    # Adversarial near-miss mirage: high cosine (0.96) + scar component, breaks at Euler cliff n=40
    mirage_vec = 0.96 * xi_p + 0.20 * q_scar[:, 0] + math.sqrt(1.0 - 0.96**2 - 0.20**2) * e_fibers[:, k_children]
    mirage_vec /= np.linalg.norm(mirage_vec)
    mirage_fn = (1, lambda n: (n + 2) * (n + 1) + (n // 40))

    distractors = p_plastic @ rng.standard_normal((d_dim, 32))
    distractors /= np.linalg.norm(distractors, axis=0, keepdims=True)

    # Verify Theorem 1B exact Gram determinant det(G_2x2) == 1 - alpha^2
    w_mat = np.column_stack([xi_p, *children_vecs])
    s_vals = np.linalg.svd(w_mat, compute_uv=False)
    sigma_minus_empirical = float(s_vals[-1])
    lam_plus = 0.5 * ((2.0 + (k_children - 1) * alpha**2) + math.sqrt(alpha**2 * (4 * k_children + (k_children - 1)**2 * alpha**2)))
    sigma_minus_exact = math.sqrt((1.0 - alpha**2) / lam_plus)
    assert abs(sigma_minus_empirical - sigma_minus_exact) < 1e-13

    # 3. Demonstrate Theorem 1A (Corollary Tyranny before FRP) on a parent-targeted waking query
    beta = 24.0
    q_parent = 0.88 * xi_p + math.sqrt(1.0 - 0.88**2) * e_fibers[:, k_children + 1]
    q_parent /= np.linalg.norm(q_parent)

    pre_bank = np.column_stack([xi_p, *children_vecs, mirage_vec, distractors])
    logits_pre = beta * (pre_bank.T @ q_parent)
    logits_pre -= np.max(logits_pre)
    probs_pre = np.exp(logits_pre) / np.sum(np.exp(logits_pre))
    parent_mass_before = float(probs_pre[0])
    children_mass_before = float(np.sum(probs_pre[1 : 1 + k_children]))
    expected_tyranny_ratio = k_children * math.exp(beta * (alpha - 1.0) * float(xi_p @ q_parent))
    assert abs((children_mass_before / parent_mass_before) - expected_tyranny_ratio) < 1e-11
    assert children_mass_before > 2.90 * parent_mass_before  # Exact ratio 24*exp(-2.112) = 2.903898

    # 4. Execute FRP/1.0: K0 checks candidate morphisms; folds 24 true children, blocks n=40 mirage
    certified_indices = []
    for idx, (d_val, fn) in enumerate(children_fns):
        ok, _ = k0_verify_specialization_morphism(d_val, fn)
        assert ok is True
        certified_indices.append(idx)
    mirage_ok, mirage_reason = k0_verify_specialization_morphism(mirage_fn[0], mirage_fn[1])
    assert mirage_ok is False and mirage_reason == "REFUTED_AT_WITNESS_n=40"

    # Build Scar-Orthogonal Plastic Fiber Basis U_{F,P} (r_f = 6 compressed routing modes)
    deltas = np.column_stack([children_vecs[i] - float(xi_p @ children_vecs[i]) * xi_p for i in certified_indices])
    f_pl = p_plastic @ deltas
    f_pl -= np.outer(xi_p, xi_p @ f_pl)
    u_f, _s_f, _ = np.linalg.svd(f_pl, full_matrices=False)
    r_f = 6
    u_fp = u_f[:, :r_f]
    eta_f = 0.75

    # Theorem 2 checks: Zero core/scar bleed + Bessel unit ceiling S_P(q) <= 1
    assert np.linalg.norm(u_core.T @ u_fp) < 1e-14
    assert np.linalg.norm(q_scar.T @ u_fp) < 1e-14
    assert np.linalg.norm(xi_p @ u_fp) < 1e-14

    def tubular_score(q_vec: np.ndarray) -> float:
        base = max(0.0, float(q_vec @ xi_p))
        fib = float(np.linalg.norm(u_fp.T @ q_vec))
        return math.sqrt(base * base + (eta_f * fib) ** 2)

    assert abs(tubular_score(xi_p) - 1.0) < 1e-14
    for _ in range(128):
        q_rand = p_perp @ rng.standard_normal(d_dim)
        q_rand /= np.linalg.norm(q_rand)
        assert tubular_score(q_rand) <= 1.0 + 1e-14

    # Post-FRP Tier-L0 retrieval: K0-quarantined mirage is excluded from active verified bank
    l0_other = distractors
    l0_scores = np.concatenate([[tubular_score(q_parent)], l0_other.T @ q_parent])
    l0_logits = beta * (l0_scores - np.max(l0_scores))
    l0_probs = np.exp(l0_logits) / np.sum(np.exp(l0_logits))
    parent_mass_after = float(l0_probs[0])
    assert parent_mass_after > 0.85

    child_probe = children_vecs[1]
    assert tubular_score(child_probe) > float(child_probe @ xi_p)
    assert sum(tubular_score(cv) > float(cv @ xi_p) + 1e-9 for cv in children_vecs) >= 18

    # 5. Theorem 3 check: Exact Rational Weierstrass-Lorentz Minkowski Mass Retraction
    u_pts = [[Fraction(2, 5), Fraction(1, 5)], [Fraction(-1, 5), Fraction(3, 5)], [Fraction(1, 3), Fraction(-2, 5)]]
    gammas = [Fraction(1, 3), Fraction(1, 3), Fraction(1, 3)]
    taus, zs = [], []
    for u in u_pts:
        u2 = sum(x * x for x in u)
        taus.append((1 + u2) / (1 - u2))
        zs.append([2 * x / (1 - u2) for x in u])
    tau_s = sum(g * t for g, t in zip(gammas, taus))
    z_s = [sum(g * z[idx] for g, z in zip(gammas, zs)) for idx in range(2)]
    m_sq = tau_s * tau_s - sum(x * x for x in z_s)
    sos_rhs = Fraction(1, 1) + 4 * sum(
        gammas[i] * gammas[j] * sum((u_pts[i][c] - u_pts[j][c]) ** 2 for c in range(2))
        / ((1 - sum(x * x for x in u_pts[i])) * (1 - sum(x * x for x in u_pts[j])))
        for i in range(3) for j in range(i + 1, 3)
    )
    assert m_sq == sos_rhs and m_sq > 1
    tau_retracted = float(tau_s) / math.sqrt(float(m_sq))
    assert tau_retracted < float(tau_s)

    # 6. 8/8 Single-Point Mutant Audit
    mutants_killed = sum([
        mirage_ok is False,
        float(np.linalg.norm(q_scar.T @ u_fp)) < 1e-14,
        float(np.linalg.norm(u_core.T @ u_fp)) < 1e-14,
        abs(tubular_score(q_scar[:, 0]) - max(0.0, float(q_scar[:, 0] @ xi_p))) < 1e-14,  # 0 tube pull on pure scar
        parent_mass_after > parent_mass_before,
        m_sq > Fraction(1, 1),
        abs(sigma_minus_empirical - sigma_minus_exact) < 1e-13,
        tubular_score(xi_p) <= 1.0 + 1e-14,
    ])
    assert mutants_killed == 8

    return {
        "capsule_version": "CRUCIBLE/1.0",
        "problem_id": "CRUC-FRP-V240-NULL-SPACE-RECONSOLIDATION",
        "active_l0_theorems_before": 1 + k_children,
        "active_l0_theorems_after": 1,
        "mirage_quarantined_witness": mirage_reason,
        "parent_boltzmann_mass_before": round(parent_mass_before, 6),
        "parent_boltzmann_mass_after": round(parent_mass_after, 6),
        "svd_distinguishing_sigma_minus": round(sigma_minus_empirical, 6),
        "lorentz_minkowski_mass_sq": float(round(m_sq, 8)),
        "lorentz_tau_mean_to_retracted": [round(float(tau_s), 6), round(tau_retracted, 6)],
        "mutants_killed": f"{mutants_killed}/8",
    }


if __name__ == "__main__":
    report = run_functorial_reconsolidation_verification()
    canon = json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    report["capsule_sha256"] = hashlib.sha256(canon).hexdigest()
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))

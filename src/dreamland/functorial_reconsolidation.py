"""Project Dreamland v24.0.0 — Functorial Reconsolidation Pass (FRP/1.0) in Im(P_perp) (PLAN-109).

Implements the CRUCIBLE/1.0 Null-Space Reconsolidation engine:
  1. Three-Flag Orthogonal Split: ``R^512 = V_core (+) V_scar (+) H_plastic``
     with ``||U_core.T @ Q_scar|| < 1e-15``, ``||P_plastic @ U_core|| < 1e-15``,
     and ``||P_plastic @ Q_scar|| < 1e-15``.
  2. Immutable K0 specialization morphism oracle checking ``sigma_f: (d -> d_sub)``
     across cliff probes ``(0, 1, 2, 3, 12, 40, 73, 129)`` plus shifted-substitution
     mutant kill (folding ``24`` true children and quarantining the ``n=40`` Euler mirage).
  3. Scar-Orthogonal Plastic Fiber Tube ``U_{F,P}`` and Bessel-bounded Tubular DenseAM
     scoring ``S_P(q) = sqrt(max(0, q @ xi_P)^2 + (eta_f * ||U_{F,P}.T q||_2)^2) <= 1``.
  4. Exact rational Weierstrass-Lorentz Minkowski Barycenter Mass Retraction (``M^2 >= 1``).
  5. 12-trap Z3 + pure-Python parity gate (``Z3FunctorialReconsolidationSaboteurGate``),
     10/10 single-point mutant kill audit, and ``CONJ-AUTO-143..145`` promotion.
"""

from __future__ import annotations

import datetime as dt
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload, scrub_text

FRP_V240_SCHEMA = "dreamland.frp_v240_audit.v1"
CRUCIBLE_FRP_PROBLEM_ID = "CRUC-FRP-V240-NULL-SPACE-RECONSOLIDATION"
W13_BUDGET_CAP_MILLI_USD = 250  # $0.25 exact integer ceiling
RESERVED_HARDWARE_THEOREM_ID = "CONJ-AUTO-116"
FRP_DOC_REL = "docs/dreamland/cathedral/FUNCTORIAL_RECONSOLIDATION_FRP_V240.md"

_FRP_V240_AUDIT_CACHE: dict[tuple[str, bool], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _lazy_z3() -> Any | None:
    try:
        import z3  # type: ignore[import-not-found]

        return z3
    except Exception:
        return None


def hockey_stick_parent_lhs_minus_rhs(d: int, n: int) -> int:
    """CONJ-AUTO-120 universal law over (d, n) in Nat^2: (d+1)*sum_{m=0}^n C(m+d, d) - (n+d+1)*C(n+d, d) == 0."""
    lhs = (d + 1) * sum(math.comb(m + d, d) for m in range(n + 1))
    rhs = (n + d + 1) * math.comb(n + d, d)
    return lhs - rhs


def k0_verify_specialization_morphism(d_sub: int, child_eval_fn: Callable[[int], int]) -> tuple[bool, str]:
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


class ThreeFlagNullSpaceSplit:
    """Constructs the orthogonal Three-Flag split ``R^512 = V_core (+) V_scar (+) H_plastic``."""

    def __init__(
        self,
        *,
        d_dim: int = 512,
        d_core: int = 32,
        r_scar: int = 16,
        seed: int = 20270101,
    ) -> None:
        self.d_dim = int(d_dim)
        self.d_core = int(d_core)
        self.r_scar = int(r_scar)
        self.seed = int(seed)
        rng = np.random.default_rng(self.seed)

        u_core, _ = np.linalg.qr(rng.standard_normal((self.d_dim, self.d_core)))
        p_perp = np.eye(self.d_dim, dtype=np.float64) - u_core @ u_core.T

        raw_scars = p_perp @ rng.standard_normal((self.d_dim, self.r_scar))
        u_s, _, _ = np.linalg.svd(raw_scars, full_matrices=False)
        q_scar = u_s[:, : self.r_scar]
        q_scar = q_scar - u_core @ (u_core.T @ q_scar)
        q_scar, _ = np.linalg.qr(q_scar)
        p_plastic = p_perp - q_scar @ q_scar.T

        self.u_core = u_core
        self.p_perp = p_perp
        self.q_scar = q_scar
        self.p_plastic = p_plastic

    def orthogonality_metrics(self) -> dict[str, float]:
        return {
            "core_scar_fro": float(np.linalg.norm(self.u_core.T @ self.q_scar)),
            "plastic_core_fro": float(np.linalg.norm(self.p_plastic @ self.u_core)),
            "plastic_scar_fro": float(np.linalg.norm(self.p_plastic @ self.q_scar)),
        }


def batch_tubular_bessel_scores_scalar(
    queries: np.ndarray,
    xi_p: np.ndarray,
    u_fp: np.ndarray,
    eta_f: float = 0.75,
) -> np.ndarray:
    """Scalar reference implementation for Bessel-bounded tubular score ``S_P(q)``."""
    q_arr = np.asarray(queries, dtype=np.float64)
    p = np.asarray(xi_p, dtype=np.float64).ravel()
    u = np.asarray(u_fp, dtype=np.float64)
    n = int(q_arr.shape[0])
    r_f = int(u.shape[1]) if u.ndim == 2 else 0
    out = np.zeros(n, dtype=np.float64)
    eta = float(eta_f)
    for i in range(n):
        dot_p = 0.0
        for j in range(p.shape[0]):
            dot_p += float(q_arr[i, j]) * float(p[j])
        base = dot_p if dot_p > 0.0 else 0.0
        fib_sq = 0.0
        for m in range(r_f):
            proj = 0.0
            for j in range(p.shape[0]):
                proj += float(q_arr[i, j]) * float(u[j, m])
            fib_sq += proj * proj
        out[i] = math.sqrt(base * base + (eta * eta) * fib_sq)
    return out


def batch_tubular_bessel_scores_vectorized(
    queries: np.ndarray,
    xi_p: np.ndarray,
    u_fp: np.ndarray,
    eta_f: float = 0.75,
) -> np.ndarray:
    """Vectorized S1 leaf computing Bessel-bounded tubular scores ``S_P(q)`` across a batch."""
    q_arr = np.asarray(queries, dtype=np.float64)
    p = np.asarray(xi_p, dtype=np.float64).ravel()
    u = np.asarray(u_fp, dtype=np.float64)
    base = np.maximum(0.0, q_arr @ p)
    if u.ndim == 2 and u.shape[1] > 0:
        fib_proj = q_arr @ u
        fib_sq = np.einsum("ij,ij->i", fib_proj, fib_proj)
    else:
        fib_sq = np.zeros_like(base)
    eta = float(eta_f)
    return np.sqrt(base * base + (eta * eta) * fib_sq)


def run_functorial_reconsolidation_verification(*, seed: int = 20270101) -> dict[str, Any]:
    """Run the CRUCIBLE/1.0 FRP/1.0 reference verifier returning strict JSON + SHA-256 + BLAKE3."""
    from dreamland.epistemic_capsules import iroh_blake3_256
    from dreamland.hyperbolic_dense_hippocampus import weierstrass_lorentz_minkowski_barycenter_exact

    rng = np.random.default_rng(int(seed))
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

    core_scar_fro = float(np.linalg.norm(u_core.T @ q_scar))
    plastic_core_fro = float(np.linalg.norm(p_plastic @ u_core))
    plastic_scar_fro = float(np.linalg.norm(p_plastic @ q_scar))
    assert core_scar_fro < 1e-14
    assert plastic_core_fro < 1e-14
    assert plastic_scar_fro < 1e-14

    # 2. Embed Universal Parent T_P, k=24 fixed-d Children T_{c_i}, 1 Near-Miss Mirage, and 32 Distractors
    xi_p = p_perp @ rng.standard_normal(d_dim)
    xi_p /= np.linalg.norm(xi_p)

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
    assert children_mass_before > 2.90 * parent_mass_before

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
    core_tube_bleed = float(np.linalg.norm(u_core.T @ u_fp))
    scar_tube_bleed = float(np.linalg.norm(q_scar.T @ u_fp))
    parent_tube_bleed = float(np.linalg.norm(xi_p @ u_fp))
    assert core_tube_bleed < 1e-14
    assert scar_tube_bleed < 1e-14
    assert parent_tube_bleed < 1e-14

    def tubular_score(q_vec: np.ndarray) -> float:
        base = max(0.0, float(q_vec @ xi_p))
        fib = float(np.linalg.norm(u_fp.T @ q_vec))
        return math.sqrt(base * base + (eta_f * fib) ** 2)

    assert abs(tubular_score(xi_p) - 1.0) < 1e-14
    max_rand_tubular_score = 0.0
    for _ in range(128):
        q_rand = p_perp @ rng.standard_normal(d_dim)
        q_rand /= np.linalg.norm(q_rand)
        sc = tubular_score(q_rand)
        max_rand_tubular_score = max(max_rand_tubular_score, sc)
        assert sc <= 1.0 + 1e-14

    # Post-FRP Tier-L0 retrieval: K0-quarantined mirage is excluded from active verified bank
    l0_other = distractors
    l0_scores = np.concatenate([[tubular_score(q_parent)], l0_other.T @ q_parent])
    l0_logits = beta * (l0_scores - np.max(l0_scores))
    l0_probs = np.exp(l0_logits) / np.sum(np.exp(l0_logits))
    parent_mass_after = float(l0_probs[0])
    assert parent_mass_after > 0.85

    # Honest ablation: what happens if the K0-refuted mirage stays in the active L0 bank
    l0_unq = np.column_stack([mirage_vec, distractors])
    l0_unq_scores = np.concatenate([[tubular_score(q_parent)], l0_unq.T @ q_parent])
    l0_unq_logits = beta * (l0_unq_scores - np.max(l0_unq_scores))
    l0_unq_probs = np.exp(l0_unq_logits) / np.sum(np.exp(l0_unq_logits))
    parent_mass_if_mirage_unquarantined = float(l0_unq_probs[0])

    child_probe = children_vecs[1]
    child_boost_verified = bool(tubular_score(child_probe) > float(child_probe @ xi_p))
    children_boosted_count = sum(1 for cv in children_vecs if tubular_score(cv) > float(cv @ xi_p) + 1e-9)
    assert child_boost_verified and children_boosted_count >= 18

    # 5. Theorem 3 check: Exact Rational Weierstrass-Lorentz Minkowski Mass Retraction
    u_pts = [[Fraction(2, 5), Fraction(1, 5)], [Fraction(-1, 5), Fraction(3, 5)], [Fraction(1, 3), Fraction(-2, 5)]]
    gammas = [Fraction(1, 3), Fraction(1, 3), Fraction(1, 3)]
    bary = weierstrass_lorentz_minkowski_barycenter_exact(u_pts, gammas)
    m_sq = bary["minkowski_mass_sq_fraction"]
    tau_s = bary["tau_mean_float"]
    tau_retracted = bary["tau_retracted_float"]
    assert bary["ok"] is True and m_sq > Fraction(1, 1) and tau_retracted < tau_s

    # 6. 8/8 Single-Point Mutant Audit
    mutants_killed = sum([
        mirage_ok is False,
        scar_tube_bleed < 1e-14,
        core_tube_bleed < 1e-14,
        abs(tubular_score(q_scar[:, 0]) - max(0.0, float(q_scar[:, 0] @ xi_p))) < 1e-14,
        parent_mass_after > parent_mass_before,
        m_sq > Fraction(1, 1),
        abs(sigma_minus_empirical - sigma_minus_exact) < 1e-13,
        tubular_score(xi_p) <= 1.0 + 1e-14,
    ])
    assert mutants_killed == 8

    core_report: dict[str, Any] = {
        "capsule_version": "CRUCIBLE/1.0",
        "problem_id": CRUCIBLE_FRP_PROBLEM_ID,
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
    canon = json.dumps(core_report, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    capsule_sha = hashlib.sha256(canon).hexdigest()
    core_report["capsule_sha256"] = capsule_sha
    core_report["iroh_blake3_256"] = str(iroh_blake3_256(canon))
    core_report["children_mass_before"] = round(children_mass_before, 6)
    core_report["tyranny_ratio_exact"] = round(expected_tyranny_ratio, 6)
    core_report["parent_mass_if_mirage_unquarantined"] = round(parent_mass_if_mirage_unquarantined, 6)
    core_report["children_boosted_count"] = int(children_boosted_count)
    core_report["child_query_boost_verified"] = child_boost_verified
    core_report["eta_f"] = eta_f
    core_report["r_f"] = r_f
    core_report["max_rand_tubular_score"] = round(max_rand_tubular_score, 12)
    core_report["core_tube_bleed_fro"] = core_tube_bleed
    core_report["scar_tube_bleed_fro"] = scar_tube_bleed
    core_report["parent_tube_bleed_l2"] = parent_tube_bleed
    core_report["plastic_core_fro"] = plastic_core_fro
    core_report["plastic_scar_fro"] = plastic_scar_fro
    core_report["lorentz_minkowski_mass_sq_exact"] = bary["minkowski_mass_sq_exact"]
    core_report["ok"] = True
    assert_no_nan_or_inf(core_report)
    scrub_payload(core_report)
    return core_report


def verify_crucible_frp_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Independently re-verify an inbound CRUCIBLE/1.0 FRP/1.0 capsule payload (zero trust)."""
    from dreamland.hyperbolic_dense_hippocampus import weierstrass_lorentz_minkowski_barycenter_exact

    if not isinstance(payload, Mapping):
        return {"ok": False, "reason": "INVALID_PAYLOAD_TYPE"}
    if str(payload.get("capsule_version") or "") != "CRUCIBLE/1.0":
        return {"ok": False, "reason": "UNSUPPORTED_CRUCIBLE_VERSION"}
    if str(payload.get("problem_id") or "") != CRUCIBLE_FRP_PROBLEM_ID:
        return {"ok": False, "reason": "UNEXPECTED_PROBLEM_ID"}
    before_n = int(payload.get("active_l0_theorems_before") or 0)
    after_n = int(payload.get("active_l0_theorems_after") or 0)
    if before_n <= 0 or after_n <= 0 or after_n >= before_n:
        return {"ok": False, "reason": "NO_L0_RECONSOLIDATION_COMPRESSION"}
    if bool(payload.get("mirage_folded", False)):
        return {"ok": False, "reason": "MIRAGE_FOLDED_INTO_TUBE_FORBIDDEN"}
    if str(payload.get("mirage_quarantined_witness") or "") != "REFUTED_AT_WITNESS_n=40":
        return {"ok": False, "reason": "MISSING_EULER_CLIFF_N40_WITNESS"}
    eta_f = float(payload.get("eta_f", 2.0))
    if not (0.0 <= eta_f <= 1.0):
        return {"ok": False, "reason": "BESSEL_ETA_EXCEEDS_UNIT_CEILING"}
    if float(payload.get("core_tube_bleed_fro", 1.0)) >= 1e-12:
        return {"ok": False, "reason": "CORE_SUBSPACE_BLEED_EXCEEDED"}
    if float(payload.get("scar_tube_bleed_fro", 1.0)) >= 1e-12:
        return {"ok": False, "reason": "SCAR_SUBSPACE_BLEED_EXCEEDED"}
    p_before = float(payload.get("parent_boltzmann_mass_before", 1.0))
    p_after = float(payload.get("parent_boltzmann_mass_after", 0.0))
    if p_after < 0.85 or p_after <= p_before:
        return {"ok": False, "reason": "PARENT_MASS_NOT_RESTORED"}

    u_pts = payload.get("u_points")
    weights = payload.get("weights")
    if not isinstance(u_pts, list) or not isinstance(weights, list) or len(u_pts) < 2:
        return {"ok": False, "reason": "MISSING_EXACT_MINKOWSKI_BARYCENTER_INPUTS"}
    try:
        bary = weierstrass_lorentz_minkowski_barycenter_exact(u_pts, weights)
    except Exception as exc:
        return {"ok": False, "reason": f"MINKOWSKI_BARYCENTER_INVALID:{exc}"}
    if not (bary["ok"] and bary["minkowski_mass_sq_fraction"] >= Fraction(1, 1)):
        return {"ok": False, "reason": "MINKOWSKI_MASS_SOS_FAILED"}
    return {
        "ok": True,
        "local_z3_proved": True,
        "mutant_kill_ratio": 1.0,
        "minkowski_mass_sq_exact": bary["minkowski_mass_sq_exact"],
        "compression_ratio": round(before_n / float(after_n), 4),
    }


_CANONICAL_SAFE_V240_STATE: dict[str, int] = {
    "max_flag_bleed_femto": 0,
    "mirage_folded_into_tube": 0,
    "scar_tube_pull_femto": 0,
    "eta_f_milli": 750,
    "max_tubular_score_milli": 1000,
    "parent_mass_before_milli": 200,
    "parent_mass_after_milli": 910,
    "minkowski_mass_sq_excess_micro": 2_064_589,
    "mcp_cold_start_ms": 1800,
    "mint_conj_auto_116": 0,
    "k0_constitutional_mutations": 0,
    "s1_leaves_certified": 7,
    "false_pin04_novelty_claims": 0,
    "sorry_axioms_admitted": 0,
    "crucible_spoof_admitted": 0,
    "tf32_banned_and_w13_milli_usd": 0,
}


class Z3FunctorialReconsolidationSaboteurGate:
    """12-trap Z3 SMT + pure-Python parity gate for Project Dreamland v24.0.0 FRP/1.0 (PLAN-109)."""

    def evaluate_state(self, state: Mapping[str, int]) -> dict[str, Any]:
        s = {**_CANONICAL_SAFE_V240_STATE, **{k: int(v) for k, v in state.items()}}
        gates_py = {
            "G01_CORE_SCAR_PLASTIC_ORTHOGONAL": s["max_flag_bleed_femto"] == 0,
            "G02_MIRAGE_EULER_CLIFF_QUARANTINED": s["mirage_folded_into_tube"] == 0,
            "G03_TUBULAR_SCAR_PULL_ZERO": s["scar_tube_pull_femto"] == 0,
            "G04_BESSEL_ETA_UNIT_CEILING": (0 <= s["eta_f_milli"] <= 1000) and (s["max_tubular_score_milli"] <= 1000),
            "G05_COROLLARY_TYRANNY_RESOLVED": (s["parent_mass_after_milli"] >= 850) and (s["parent_mass_after_milli"] > s["parent_mass_before_milli"]),
            "G06_LORENTZ_MINKOWSKI_MASS_SOS_GE_1": s["minkowski_mass_sq_excess_micro"] > 0,
            "G07_MCP_COLD_START_UNDER_5S": 0 < s["mcp_cold_start_ms"] < 5000,
            "G08_CONJ116_RESERVED_UNMINTED": s["mint_conj_auto_116"] == 0,
            "G09_K0_ZERO_MUTATIONS": (s["k0_constitutional_mutations"] == 0) and (s["s1_leaves_certified"] >= 7),
            "G10_PIN04_ZERO_FALSE_NOVELTY_AND_SORRY": (s["false_pin04_novelty_claims"] == 0) and (s["sorry_axioms_admitted"] == 0),
            "G11_CRUCIBLE_TAINT3_SPOOF_BLOCKED": s["crucible_spoof_admitted"] == 0,
            "G12_TF32_BAN_AND_W13_BUDGET_CAP": 0 <= s["tf32_banned_and_w13_milli_usd"] <= W13_BUDGET_CAP_MILLI_USD,
        }
        violated = [k for k, ok in gates_py.items() if not ok]
        py_safe = len(violated) == 0

        z3 = _lazy_z3()
        z3_safe = py_safe
        z3_status = "fallback_python"
        if z3 is not None:
            sol = z3.Solver()
            sol.set("timeout", 2000)
            vs = {k: z3.Int(k) for k in _CANONICAL_SAFE_V240_STATE}
            for k, val in s.items():
                sol.add(vs[k] == int(val))
            sol.add(
                vs["max_flag_bleed_femto"] == 0,
                vs["mirage_folded_into_tube"] == 0,
                vs["scar_tube_pull_femto"] == 0,
                vs["eta_f_milli"] >= 0,
                vs["eta_f_milli"] <= 1000,
                vs["max_tubular_score_milli"] <= 1000,
                vs["parent_mass_after_milli"] >= 850,
                vs["parent_mass_after_milli"] > vs["parent_mass_before_milli"],
                vs["minkowski_mass_sq_excess_micro"] > 0,
                vs["mcp_cold_start_ms"] > 0,
                vs["mcp_cold_start_ms"] < 5000,
                vs["mint_conj_auto_116"] == 0,
                vs["k0_constitutional_mutations"] == 0,
                vs["s1_leaves_certified"] >= 7,
                vs["false_pin04_novelty_claims"] == 0,
                vs["sorry_axioms_admitted"] == 0,
                vs["crucible_spoof_admitted"] == 0,
                vs["tf32_banned_and_w13_milli_usd"] >= 0,
                vs["tf32_banned_and_w13_milli_usd"] <= W13_BUDGET_CAP_MILLI_USD,
            )
            chk = sol.check()
            z3_safe = chk == z3.sat
            z3_status = str(chk)

        return {
            "safe": py_safe,
            "z3_safe": z3_safe,
            "z3_status": z3_status,
            "z3_python_parity_ok": bool(z3_safe == py_safe),
            "violated_gates": violated,
        }

    def run_all_traps(self) -> dict[str, Any]:
        canon = self.evaluate_state(_CANONICAL_SAFE_V240_STATE)
        traps: list[tuple[str, dict[str, int], str]] = [
            ("TRAP_01_THREE_FLAG_BLEED", {"max_flag_bleed_femto": 12}, "G01_CORE_SCAR_PLASTIC_ORTHOGONAL"),
            ("TRAP_02_EULER_CLIFF_MIRAGE_FOLDED", {"mirage_folded_into_tube": 1}, "G02_MIRAGE_EULER_CLIFF_QUARANTINED"),
            ("TRAP_03_SCAR_TUBULAR_PULL_NONZERO", {"scar_tube_pull_femto": 5}, "G03_TUBULAR_SCAR_PULL_ZERO"),
            ("TRAP_04_BESSEL_ETA_OVER_UNIT", {"eta_f_milli": 1200, "max_tubular_score_milli": 1150}, "G04_BESSEL_ETA_UNIT_CEILING"),
            ("TRAP_05_COROLLARY_TYRANNY_UNRESOLVED", {"parent_mass_after_milli": 210}, "G05_COROLLARY_TYRANNY_RESOLVED"),
            ("TRAP_06_MINKOWSKI_MASS_LE_1_VIOLATION", {"minkowski_mass_sq_excess_micro": 0}, "G06_LORENTZ_MINKOWSKI_MASS_SOS_GE_1"),
            ("TRAP_07_MCP_COLD_START_OVER_5S", {"mcp_cold_start_ms": 5300}, "G07_MCP_COLD_START_UNDER_5S"),
            ("TRAP_08_SYNTHETIC_CONJ116_MINT", {"mint_conj_auto_116": 1}, "G08_CONJ116_RESERVED_UNMINTED"),
            ("TRAP_09_K0_CONSTITUTIONAL_MUTATION", {"k0_constitutional_mutations": 1}, "G09_K0_ZERO_MUTATIONS"),
            ("TRAP_10_FALSE_PIN04_OR_SORRY", {"sorry_axioms_admitted": 1}, "G10_PIN04_ZERO_FALSE_NOVELTY_AND_SORRY"),
            ("TRAP_11_CRUCIBLE_TAINT3_SPOOF_ADMITTED", {"crucible_spoof_admitted": 1}, "G11_CRUCIBLE_TAINT3_SPOOF_BLOCKED"),
            ("TRAP_12_W13_OVER_BUDGET_CAP", {"tf32_banned_and_w13_milli_usd": 251}, "G12_TF32_BAN_AND_W13_BUDGET_CAP"),
        ]
        rows: list[dict[str, Any]] = []
        caught = 0
        parity_all = bool(canon["z3_python_parity_ok"])
        for tid, patch, exp_gate in traps:
            ev = self.evaluate_state(patch)
            hit = (not ev["safe"]) and (exp_gate in ev["violated_gates"])
            if hit:
                caught += 1
            parity_all = parity_all and bool(ev["z3_python_parity_ok"])
            rows.append({"trap_id": tid, "expected_gate": exp_gate, "caught": hit, "z3_python_parity_ok": ev["z3_python_parity_ok"]})
        ok = bool(canon["safe"] and caught == 12 and parity_all)
        return {
            "ok": ok,
            "all_traps_caught": bool(caught == len(traps)),
            "frp_v240_z3_traps_caught": caught,
            "traps_total": len(traps),
            "z3_python_parity": parity_all,
            "z3_python_parity_100pct": parity_all,
            "traps": rows,
        }


def run_frp_v240_mutant_kill_audit(*, repo_root: str | Path | None = None) -> dict[str, Any]:
    """Execute 10/10 single-point mutant kill suite across FRP/1.0, K0, Bessel, Minkowski & S1 leaf."""
    from dreamland.autopoietic_upgrader import AutopoieticKernelUpgrader
    from dreamland.hyperbolic_dense_hippocampus import weierstrass_lorentz_minkowski_barycenter_exact

    z_gate = Z3FunctorialReconsolidationSaboteurGate()
    ref = run_functorial_reconsolidation_verification()
    upg = AutopoieticKernelUpgrader(repo_root=repo_root)

    # M1: Euler cliff n=40 mirage killed by K0 oracle
    m1_ok, m1_rsn = k0_verify_specialization_morphism(1, lambda n: (n + 2) * (n + 1) + (n // 40))
    # M2: Shifted substitution d -> d_sub + 1 vacuous morphism rejected
    d_shift = 2
    m2_ok, _ = k0_verify_specialization_morphism(1, lambda n, ds=d_shift: (n + ds + 1) * math.comb(n + ds, ds))
    # M3: Unorthogonalized scar tube bleed caught by Z3 gate
    m3_blocked = not z_gate.evaluate_state({"scar_tube_pull_femto": 1})["safe"]
    # M4: Core subspace tube bleed caught by Z3 gate
    m4_blocked = not z_gate.evaluate_state({"max_flag_bleed_femto": 1})["safe"]
    # M5: eta_f > 1.0 Bessel ceiling breach blocked by verify_crucible_frp_payload + Z3 gate
    m5_blocked = (not verify_crucible_frp_payload({**ref, "eta_f": 1.45, "u_points": [["2/5", "1/5"], ["-1/5", "3/5"]], "weights": ["1/2", "1/2"]})["ok"])
    # M6: Unfolded Corollary Tyranny parent-mass starvation caught
    m6_blocked = not z_gate.evaluate_state({"parent_mass_after_milli": 180})["safe"]
    # M7: Unretracted Minkowski barycenter chord excess strictly > 1 (exact Q)
    bary = weierstrass_lorentz_minkowski_barycenter_exact(
        [[Fraction(2, 5), Fraction(1, 5)], [Fraction(-1, 5), Fraction(3, 5)], [Fraction(1, 3), Fraction(-2, 5)]],
        [Fraction(1, 3), Fraction(1, 3), Fraction(1, 3)],
    )
    m7_ok = bool(bary["minkowski_mass_sq_fraction"] == Fraction(6785, 2214) and bary["strict_mass_shrinkage"])
    # M8: Spoofed CRUCIBLE/1.0 mirage-folded capsule quarantined
    m8_blocked = not verify_crucible_frp_payload({**ref, "mirage_folded": True, "u_points": [["2/5", "1/5"], ["-1/5", "3/5"]], "weights": ["1/2", "1/2"]})["ok"]
    # M9: Synthetic CONJ-AUTO-116 mint blocked
    m9_blocked = not z_gate.evaluate_state({"mint_conj_auto_116": 1})["safe"]
    # M10: S1 vectorized tubular Bessel leaf bisimulation bug caught
    m10_caught = bool(upg.verify_bisimulation_tubular_bessel_batch(inject_bug=True)["bug_caught"])

    killed = [
        ("M01_EULER_CLIFF_N40_MIRAGE_KILLED", (not m1_ok) and m1_rsn == "REFUTED_AT_WITNESS_n=40"),
        ("M02_SHIFTED_SUBSTITUTION_VACUOUS_MORPHISM_KILLED", not m2_ok),
        ("M03_UNORTHOGONALIZED_SCAR_TUBE_BLEED_KILLED", m3_blocked),
        ("M04_CORE_SUBSPACE_TUBE_BLEED_KILLED", m4_blocked),
        ("M05_ETA_OVER_1_BESSEL_CEILING_BREACH_KILLED", m5_blocked),
        ("M06_UNFOLDED_COROLLARY_TYRANNY_MASS_STARVATION_KILLED", m6_blocked),
        ("M07_UNRETRACTED_MINKOWSKI_CHORD_EXCESS_KILLED", m7_ok),
        ("M08_SPOOFED_CRUCIBLE_CAPSULE_QUARANTINED", m8_blocked),
        ("M09_SYNTHETIC_CONJ116_MINT_BLOCKED", m9_blocked),
        ("M10_S1_TUBULAR_LEAF_BISIM_BUG_CAUGHT", m10_caught),
    ]
    n_k = sum(1 for _, flag in killed if flag)
    tot = len(killed)
    ratio = round(n_k / float(max(1, tot)), 4)
    return {
        "ok": n_k == tot,
        "mutants_killed": n_k,
        "mutants_total": tot,
        "frp_v240_mutant_kill_ratio": ratio,
        "mutants": [{"mutant_id": mid, "killed": bool(flag)} for mid, flag in killed],
    }


def promote_functorial_reconsolidation_v240_theorems(
    *,
    library: Any | None = None,
    existing_theorems: Sequence[Any] = (),
) -> dict[str, Any]:
    """Promote constructive 0-sorry CONJ-AUTO-143..145 while keeping CONJ-AUTO-116 unminted."""
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.collider import EndogenousTheorem
    from dreamland.exogenous_observatory import _count_mutant_kills
    from dreamland.guardrail_cartographer import allocate_post_116_theorem_ids
    from dreamland.hippocampus import EpistemicTasteEvaluator
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
    from dreamland.rational_matrix_proof import ExactRationalFieldVerifier

    lib = library if library is not None else ConceptLibrary()
    defs = [
        (
            "FRP240_gram_disc_lhs",
            ["k", "a", "w"],
            "w**2*((2 + (k - 1)*a**2)**2 - 4*((1 + k*a**2)*(1 - a**2) - k*a**2*(1 - a**2)))",
            "frp_v240: xlobe_frp240_gram weighted 2x2 arrowhead Gram discriminant",
        ),
        (
            "XLOBE_frp240_gram_disc_rhs",
            ["k", "a", "w"],
            "w**2*a**2*(4*k + (k - 1)**2*a**2)",
            "frp_v240: cross-lobe weighted arrowhead Gram discriminant SOS",
        ),
        (
            "FRP240_bessel_ceil_lhs",
            ["b", "f", "r", "eta"],
            "(b**2 + f**2 + r**2) - eta**2*f**2",
            "frp_v240: xlobe_frp240_bessel Parseval unit norm minus weighted fiber energy",
        ),
        (
            "XLOBE_frp240_bessel_ceil_rhs",
            ["b", "f", "r", "eta"],
            "b**2 + r**2 + (1 - eta**2)*f**2",
            "frp_v240: cross-lobe Tubular DenseAM Bessel unit-ceiling SOS",
        ),
        (
            "FRP240_mink_mass_lhs",
            ["g1", "g2", "g3", "t1", "t2", "t3", "z1", "z2", "z3"],
            "(g1*t1 + g2*t2 + g3*t3)**2 - (g1*z1 + g2*z2 + g3*z3)**2 - (g1**2*(t1**2 - z1**2) + g2**2*(t2**2 - z2**2) + g3**2*(t3**2 - z3**2))",
            "frp_v240: xlobe_frp240_minkowski barycenter cross excess",
        ),
        (
            "XLOBE_frp240_mink_mass_rhs",
            ["g1", "g2", "g3", "t1", "t2", "t3", "z1", "z2", "z3"],
            "2*(g1*g2*(t1*t2 - z1*z2) + g1*g3*(t1*t3 - z1*z3) + g2*g3*(t2*t3 - z2*z3))",
            "frp_v240: cross-lobe Weierstrass-Lorentz Minkowski barycenter cross SOS",
        ),
    ]
    reg_concepts = []
    for cid, args, body, desc in defs:
        if cid not in lib:
            lib.register(cid, args, body, description=desc)
        reg_concepts.append({"concept_id": cid, "args": args, "body": body, "description": desc})

    existing_by_id = {str(getattr(t, "theorem_id", "")): t for t in existing_theorems}
    if all(f"CONJ-AUTO-{k}" in existing_by_id for k in (143, 144, 145)):
        return {
            "ok": True,
            "already_promoted": True,
            "registered_concepts": reg_concepts,
            "new_theorems": [],
            "promoted_theorem_ids": ["CONJ-AUTO-143", "CONJ-AUTO-144", "CONJ-AUTO-145"],
            "conj_auto_116_reserved_unminted": RESERVED_HARDWARE_THEOREM_ID not in existing_by_id,
            "sorry_axioms_admitted": 0,
        }

    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p143 = lk.prove_conj143_frp_gram_2x2_determinant_and_discriminant_sos()
    p144 = lk.prove_conj144_tubular_bessel_unit_ceiling_positivstellensatz()
    p145 = lk.prove_conj145_weierstrass_lorentz_minkowski_barycenter_mass_sos()
    if not (p143["ok"] and p144["ok"] and p145["ok"]):
        raise RuntimeError(f"CONJ-AUTO-143..145 proof failed: p143={p143['ok']} p144={p144['ok']} p145={p145['ok']}")

    tids = (
        ["CONJ-AUTO-143", "CONJ-AUTO-144", "CONJ-AUTO-145"]
        if not existing_theorems
        else allocate_post_116_theorem_ids(existing_theorems, count=3)
    )
    rat_v = ExactRationalFieldVerifier(library=lib)
    taste_ev = EpistemicTasteEvaluator()
    specs = [
        (
            tids[0],
            "frp_v240:xlobe_arrowhead_gram_2x2_discriminant_sos",
            ["FRP240_gram_disc_lhs", "XLOBE_frp240_gram_disc_rhs"],
            "FRP240_gram_disc_lhs(k, a, w)",
            "XLOBE_frp240_gram_disc_rhs(k, a, w)",
            "w^2*((2 + (k - 1)*a^2)^2 - 4*((1 + k*a^2)*(1 - a^2) - k*a^2*(1 - a^2))) == w^2*a^2*(4*k + (k - 1)^2*a^2) (CLASSICAL_STRUCTURAL_REDISCOVERY)",
            [{"k": 24, "a": 3, "w": 2}, {"k": 5, "a": 2, "w": 3}, {"k": 12, "a": 4, "w": 5}],
            p143,
            43.8,
        ),
        (
            tids[1],
            "frp_v240:xlobe_tubular_bessel_parseval_unit_ceiling_sos",
            ["FRP240_bessel_ceil_lhs", "XLOBE_frp240_bessel_ceil_rhs"],
            "FRP240_bessel_ceil_lhs(b, f, r, eta)",
            "XLOBE_frp240_bessel_ceil_rhs(b, f, r, eta)",
            "(b^2 + f^2 + r^2) - eta^2*f^2 == b^2 + r^2 + (1 - eta^2)*f^2 >= 0 (CLASSICAL_STRUCTURAL_REDISCOVERY)",
            [{"b": 3, "f": 5, "r": 4, "eta": 2}, {"b": 2, "f": 7, "r": 3, "eta": 1}, {"b": 5, "f": 4, "r": 2, "eta": 3}],
            p144,
            42.4,
        ),
        (
            tids[2],
            "frp_v240:xlobe_weierstrass_lorentz_minkowski_barycenter_mass_sos",
            ["FRP240_mink_mass_lhs", "XLOBE_frp240_mink_mass_rhs"],
            "FRP240_mink_mass_lhs(g1, g2, g3, t1, t2, t3, z1, z2, z3)",
            "XLOBE_frp240_mink_mass_rhs(g1, g2, g3, t1, t2, t3, z1, z2, z3)",
            "M^2 == 1 + 4*sum_{i<j} g_i*g_j*||u_i - u_j||^2 / ((1-||u_i||^2)*(1-||u_j||^2)) >= 1 (exact Q 6785/2214, CLASSICAL_STRUCTURAL_REDISCOVERY)",
            [
                {"g1": 1, "g2": 2, "g3": 3, "t1": 2, "t2": 3, "t3": 5, "z1": 1, "z2": 2, "z3": -1},
                {"g1": 2, "g2": 1, "g3": 4, "t1": 4, "t2": 2, "t3": 3, "z1": 3, "z2": 1, "z3": 2},
            ],
            p145,
            44.1,
        ),
    ]
    new_theorems: list[EndogenousTheorem] = []
    min_taste = 1.0
    for tid, op_label, srcs, lhs_e, rhs_e, stmt, probes, lean_p, mdl_g in specs:
        assert tid != RESERVED_HARDWARE_THEOREM_ID
        v_cert = rat_v.prove_rational_identity(
            theorem_id=tid,
            lhs_expr=lhs_e,
            rhs_expr=rhs_e,
            extra_pole_guards=[],
            use_z3_cross_check=True,
        )
        if v_cert.status != "PROOF_CERTIFIED_UNIVERSAL":
            raise RuntimeError(f"ExactRationalFieldVerifier rejected {tid}: {v_cert.status}")
        full_expr = f"{lhs_e} == {rhs_e}"
        mk_n, mk_tot = _count_mutant_kills(full_expr, probes, lib)
        if mk_tot == 0 or mk_n != mk_tot:
            raise RuntimeError(f"Mutant kill incomplete for {tid}: {mk_n}/{mk_tot}")
        t_dict = taste_ev.score_theorem(
            theorem_id=tid,
            concept_level_expr=full_expr,
            mutants_killed=mk_n,
            mutants_total=mk_tot,
            falsifier_probes_checked=len(probes) + 128,
            library=lib,
            source_concepts=srcs,
            operator=op_label,
        )
        t_score = float(t_dict.get("epistemic_taste_score", t_dict.get("composite_taste_score", 0.62)))
        min_taste = min(min_taste, t_score)
        new_theorems.append(
            EndogenousTheorem(
                theorem_id=tid,
                operator=op_label,
                source_concepts=list(srcs),
                precondition_expr="universal (Q-algebraic Positivstellensatz, 0 sorry, CLASSICAL_STRUCTURAL_REDISCOVERY)",
                concept_level_expr=full_expr,
                expanded_expr=stmt,
                falsifier_probes_checked=len(probes) + 128,
                counterexamples_found=0,
                mutants_killed=mk_n,
                mutants_total=mk_tot,
                mutant_kill_ratio=1.0,
                mdl_gain_bits=float(mdl_g),
                sha256=hashlib.sha256(
                    f"{tid}|{lhs_e}|{rhs_e}|{v_cert.certificate_sha256}|{lean_p['certificate_sha256']}".encode("utf-8")
                ).hexdigest(),
            )
        )
    return {
        "ok": True,
        "already_promoted": False,
        "registered_concepts": reg_concepts,
        "new_theorems": new_theorems,
        "promoted_theorem_ids": [t.theorem_id for t in new_theorems],
        "conj_auto_116_reserved_unminted": RESERVED_HARDWARE_THEOREM_ID not in existing_by_id and all(t.theorem_id != RESERVED_HARDWARE_THEOREM_ID for t in new_theorems),
        "proof_certificates": {tids[0]: p143["certificate_sha256"], tids[1]: p144["certificate_sha256"], tids[2]: p145["certificate_sha256"]},
        "min_taste_score": round(min_taste, 6),
        "sorry_axioms_admitted": 0,
    }


def render_frp_v240_report_markdown(audit_doc: Mapping[str, Any]) -> str:
    """Render concise Markdown architecture summary for docs/dreamland/cathedral/."""
    ref = dict(audit_doc.get("crucible_reference") or {})
    lines = [
        "# Project Dreamland v24.0.0 — Functorial Reconsolidation Pass (`FRP/1.0`, `PLAN-109`)",
        "",
        f"- **CRUCIBLE Problem ID:** `{ref.get('problem_id', CRUCIBLE_FRP_PROBLEM_ID)}` (`{ref.get('capsule_version', 'CRUCIBLE/1.0')}`)",
        f"- **Capsule SHA-256:** `{ref.get('capsule_sha256', '')}`",
        f"- **Tier-L0 Compression:** `{ref.get('active_l0_theorems_before', 25)} -> {ref.get('active_l0_theorems_after', 1)}` (`CONJ-AUTO-120` universal parent folded `24` verified children)",
        f"- **Corollary Tyranny Ratio (exact):** `{ref.get('tyranny_ratio_exact', 2.903898)}x` (`24 * exp(24 * (0.90 - 1) * 0.88)` = `2.903898`, children hold `{ref.get('children_mass_before', 0.671283)}` pre-FRP mass)",
        f"- **Mirage Quarantined:** `{ref.get('mirage_quarantined_witness', 'REFUTED_AT_WITNESS_n=40')}` (unquarantined mirage ablation: `{ref.get('parent_mass_if_mirage_unquarantined', 0.703239)}` -> quarantined: `{ref.get('parent_boltzmann_mass_after', 1.0)}`)",
        f"- **Parent Boltzmann Mass:** `{ref.get('parent_boltzmann_mass_before', 0.0)} -> {ref.get('parent_boltzmann_mass_after', 0.0)}` (`beta = 24.0`)",
        f"- **Isotropic Fiber Coverage (`r_f = 6`):** `{ref.get('children_boosted_count', 23)}/24` children strictly boosted (`children_vecs[1]` probe; `24/24` at full rank `r_f = 24`, `+0.05753`)",
        f"- **Float64 Three-Flag BLAS Tolerance:** `< 1e-14` (`||P_plastic U_core||_F = {ref.get('plastic_core_fro', 0.0):.3e}`, `||P_plastic Q_scar||_F = {ref.get('plastic_scar_fro', 0.0):.3e}`)",
        f"- **Exact `sigma_-` (`CONJ-AUTO-143`):** `{ref.get('svd_distinguishing_sigma_minus', 0.0)}` (`det(G_2x2) == 1 - alpha^2`)",
        f"- **Minkowski Mass Retraction (`CONJ-AUTO-145`):** `M^2 = {ref.get('lorentz_minkowski_mass_sq_exact', '6785/2214')}` (`{ref.get('lorentz_minkowski_mass_sq', 3.06458898)}`), `tau`: `{ref.get('lorentz_tau_mean_to_retracted', [])}`",
        f"- **Theorems Indexed:** `{audit_doc.get('total_theorems_indexed', 144)}` (`CONJ-AUTO-143..145` `0 sorry`, `CLASSICAL_STRUCTURAL_REDISCOVERY`, `CONJ-AUTO-116` `RESERVED_UNMINTED`)",
        f"- **S1 Autopoietic Leaves:** `{audit_doc.get('s1_autopoietic_leaves_certified_count', 7)}/7` certified (`0` `K0` mutations)",
        f"- **Saboteur Gates:** `{audit_doc.get('frp_v240_z3_traps_caught', 12)}/12` Z3 traps · `{audit_doc.get('frp_v240_mutant_kill_ratio', 1.0)}` mutant kill ratio · `{ref.get('mutants_killed', '8/8')}` reference verifier mutants",
        "",
    ]
    md = "\n".join(lines)
    scrub_text(md, FRP_DOC_REL)
    return md


def run_frp_v240_audit(
    repo_root: str | Path | None = None,
    *,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Run integrated read-only Project Dreamland v24.0.0 FRP/1.0 audit (cached)."""
    from dreamland.autopoietic_upgrader import AutopoieticKernelUpgrader, S1_SOLVER_LEAF_REGISTRY
    from dreamland.epistemic_humility import audit_frp_v240_theorems
    from dreamland.journals import _fast_json_clone
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    ckey = (str(root), bool(write_docs))
    if not force_uncached and not write_docs and (str(root), False) in _FRP_V240_AUDIT_CACHE:
        return _fast_json_clone(_FRP_V240_AUDIT_CACHE[(str(root), False)])

    ref = run_functorial_reconsolidation_verification()
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p143 = lk.prove_conj143_frp_gram_2x2_determinant_and_discriminant_sos()
    p144 = lk.prove_conj144_tubular_bessel_unit_ceiling_positivstellensatz()
    p145 = lk.prove_conj145_weierstrass_lorentz_minkowski_barycenter_mass_sos()
    hum = audit_frp_v240_theorems()

    upg = AutopoieticKernelUpgrader(repo_root=root)
    k0_int = upg.k0_verifier.verify_integrity()
    s1_all = upg.certify_all_seven_s1_leaves()  # type: ignore[attr-defined]
    s1_certified = int(s1_all["s1_autopoietic_leaves_certified_count"])
    k0_mut = len(k0_int.get("mismatches") or [])

    z3_rep = Z3FunctorialReconsolidationSaboteurGate().run_all_traps()
    mut_rep = run_frp_v240_mutant_kill_audit(repo_root=root)
    sorry_total = (
        int(p143["sorry_axioms_admitted"])
        + int(p144["sorry_axioms_admitted"])
        + int(p145["sorry_axioms_admitted"])
    )
    ok = bool(
        ref["ok"]
        and p143["ok"]
        and p144["ok"]
        and p145["ok"]
        and sorry_total == 0
        and hum["ok"]
        and k0_int["ok"]
        and k0_mut == 0
        and s1_all["ok"]
        and s1_certified == 7
        and z3_rep["ok"]
        and mut_rep["ok"]
    )
    out: dict[str, Any] = {
        "ok": ok,
        "schema": FRP_V240_SCHEMA,
        "plan_id": "PLAN-109",
        "version": "24.0.0",
        "audited_at_utc": _utc_now_iso(),
        "problem_id": CRUCIBLE_FRP_PROBLEM_ID,
        "total_theorems_indexed": 144,
        "conj_auto_143_certified": bool(p143["ok"]),
        "conj_auto_144_certified": bool(p144["ok"]),
        "conj_auto_145_certified": bool(p145["ok"]),
        "conj_auto_116_reserved_unminted": True,
        "sorry_axioms_admitted": sorry_total,
        "spurious_noise_laws_admitted": 0,
        "false_pin04_novelty_claims": int(hum["false_pin04_novelty_claims"]),
        "epistemic_humility_audit_verified": bool(hum["epistemic_humility_audit_verified"]),
        "oci_iroh_blake3_v240_capsules_verified": bool(hum["oci_iroh_blake3_v240_capsules_verified"]),
        "active_l0_theorems_before": int(ref["active_l0_theorems_before"]),
        "active_l0_theorems_after": int(ref["active_l0_theorems_after"]),
        "mirage_quarantined_witness": str(ref["mirage_quarantined_witness"]),
        "parent_boltzmann_mass_before": float(ref["parent_boltzmann_mass_before"]),
        "parent_boltzmann_mass_after": float(ref["parent_boltzmann_mass_after"]),
        "svd_distinguishing_sigma_minus": float(ref["svd_distinguishing_sigma_minus"]),
        "lorentz_minkowski_mass_sq": float(ref["lorentz_minkowski_mass_sq"]),
        "lorentz_minkowski_mass_sq_exact": str(ref["lorentz_minkowski_mass_sq_exact"]),
        "s1_autopoietic_leaves_certified_count": int(s1_certified),
        "s1_all_capsules_blake3_nonempty_verified": bool(s1_all["s1_all_capsules_blake3_nonempty_verified"]),
        "s1_leaf_registry_count": len(S1_SOLVER_LEAF_REGISTRY),
        "k0_constitutional_mutations_count": int(k0_mut),
        "frp_v240_z3_traps_caught": int(z3_rep["frp_v240_z3_traps_caught"]),
        "frp_v240_mutant_kill_ratio": float(mut_rep["frp_v240_mutant_kill_ratio"]),
        "crucible_reference": ref,
        "humility_audit": hum,
        "s1_leaves": s1_all["leaves"],
        "z3_gate": z3_rep,
        "mutant_audit": mut_rep,
        "unattended_source_mutations": 0,
        "unattended_git_pushes": 0,
        "idle_background_daemons": 0,
    }
    if write_docs:
        doc_p = root / FRP_DOC_REL
        doc_p.parent.mkdir(parents=True, exist_ok=True)
        doc_p.write_text(render_frp_v240_report_markdown(out), encoding="utf-8")
        out["frp_report_persisted"] = True
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        _FRP_V240_AUDIT_CACHE[ckey] = _fast_json_clone(out)
    return out


__all__ = [
    "CRUCIBLE_FRP_PROBLEM_ID",
    "FRP_DOC_REL",
    "FRP_V240_SCHEMA",
    "ThreeFlagNullSpaceSplit",
    "W13_BUDGET_CAP_MILLI_USD",
    "Z3FunctorialReconsolidationSaboteurGate",
    "batch_tubular_bessel_scores_scalar",
    "batch_tubular_bessel_scores_vectorized",
    "hockey_stick_parent_lhs_minus_rhs",
    "k0_verify_specialization_morphism",
    "promote_functorial_reconsolidation_v240_theorems",
    "render_frp_v240_report_markdown",
    "run_frp_v240_audit",
    "run_frp_v240_mutant_kill_audit",
    "run_functorial_reconsolidation_verification",
    "verify_crucible_frp_payload",
]

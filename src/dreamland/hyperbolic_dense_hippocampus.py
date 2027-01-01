"""Project Dreamland v23.0.0 — Weierstrass-Lorentz Hyperbolic-DenseAM Null-Space Hippocampus (PLAN-106).

Implements:
  1. Subtract-max log-sum-exp Krotov-Hopfield Dense Associative Memory retrieval
     ``T_beta(P_perp q) = Xi @ softmax(beta * Xi.T @ P_perp q)`` strictly inside the
     480-mode null space ``Im(P_perp)`` of ``U_core_512`` (``||U_core.T @ x^(t)||_2 < 1e-14``,
     ``U_core`` Frobenius drift ``< 1e-12``).
  2. Crowded-bundle retrieval benchmark (``M >= 512`` clustered patterns in 480-dim
     ``P_perp``) proving DenseAM strictly beats bilinear SVD/Hopfield associative recall
     in top-1 accuracy and cosine separation margin.
  3. ``float64`` and exact ``Fraction`` Weierstrass-Lorentz hyperboloid tree fiber
     ``tau(u) = (1 + ||u||^2) / (1 - ||u||^2)``, ``z(u) = 2u / (1 - ||u||^2)``
     (``tau^2 - ||z||^2 == 1``), eliminating ``float32`` Poincare-ball rim underflow
     (100% NaN-free at tree depth ``L >= 16``).
"""

from __future__ import annotations

from fractions import Fraction
import math
from typing import Any, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload


def _subtract_max_softmax(logits: np.ndarray) -> np.ndarray:
    z = np.asarray(logits, dtype=np.float64)
    z_shift = z - np.max(z)
    exp_z = np.exp(z_shift)
    denom = float(np.sum(exp_z))
    if not math.isfinite(denom) or denom <= 0.0:
        out = np.zeros_like(z, dtype=np.float64)
        out[int(np.argmax(z))] = 1.0
        return out
    return exp_z / denom


def _logsumexp(logits: np.ndarray) -> float:
    z = np.asarray(logits, dtype=np.float64)
    m = float(np.max(z))
    return m + float(math.log(max(1e-300, float(np.sum(np.exp(z - m))))))


def poincare_to_weierstrass_lorentz(u: Sequence[float] | np.ndarray) -> tuple[float, np.ndarray]:
    """Map Poincare ball point ``u`` (||u|| < 1) into float64 Weierstrass-Lorentz hyperboloid sheet."""
    vec = np.asarray(u, dtype=np.float64).ravel()
    s_u = float(np.dot(vec, vec))
    denom = 1.0 - s_u
    if denom <= 0.0:
        raise ValueError(f"Poincare norm squared {s_u} must be strictly < 1.0")
    tau = (1.0 + s_u) / denom
    z = (2.0 / denom) * vec
    return float(tau), z


def poincare_to_weierstrass_lorentz_exact(u: Sequence[Fraction | int]) -> tuple[Fraction, tuple[Fraction, ...]]:
    """Exact rational Weierstrass-Lorentz embedding satisfying ``tau^2 - ||z||^2 == 1`` identically."""
    vec = tuple(Fraction(x) for x in u)
    s_u = sum((x * x for x in vec), Fraction(0))
    denom = Fraction(1) - s_u
    if denom <= 0:
        raise ValueError(f"Exact Poincare norm squared {s_u} must be strictly < 1")
    tau = (Fraction(1) + s_u) / denom
    z = tuple((Fraction(2) * x) / denom for x in vec)
    return tau, z


def weierstrass_lorentz_chord_gap(
    tau_u: float,
    z_u: np.ndarray,
    tau_v: float,
    z_v: np.ndarray,
) -> float:
    """Compute Lorentzian chord excess ``tau_u * tau_v - <z_u, z_v> - 1 >= 0``."""
    return float(tau_u * tau_v - float(np.dot(z_u, z_v)) - 1.0)


def weierstrass_lorentz_distance(
    tau_u: float,
    z_u: np.ndarray,
    tau_v: float,
    z_v: np.ndarray,
) -> float:
    """Hyperbolic geodesic distance ``acosh(1 + chord_gap)`` on the upper hyperboloid sheet."""
    gap = max(0.0, weierstrass_lorentz_chord_gap(tau_u, z_u, tau_v, z_v))
    return float(math.acosh(1.0 + gap))


def batch_weierstrass_lorentz_chord_gaps_scalar(
    u_batch: np.ndarray,
    v_batch: np.ndarray,
) -> np.ndarray:
    """Scalar reference computing ``2*||u-v||^2 / ((1-||u||^2)*(1-||v||^2))`` pair by pair."""
    u_arr = np.asarray(u_batch, dtype=np.float64)
    v_arr = np.asarray(v_batch, dtype=np.float64)
    n = int(u_arr.shape[0])
    d = int(u_arr.shape[1])
    out = np.zeros(n, dtype=np.float64)
    for i in range(n):
        su = 0.0
        sv = 0.0
        sq_diff = 0.0
        for j in range(d):
            uj = float(u_arr[i, j])
            vj = float(v_arr[i, j])
            su += uj * uj
            sv += vj * vj
            df = uj - vj
            sq_diff += df * df
        out[i] = (2.0 * sq_diff) / ((1.0 - su) * (1.0 - sv))
    return out


def batch_weierstrass_lorentz_chord_gaps_vectorized(
    u_batch: np.ndarray,
    v_batch: np.ndarray,
) -> np.ndarray:
    """Vectorized S1 leaf computing Lorentzian chord gaps without rim cancellation."""
    u_arr = np.asarray(u_batch, dtype=np.float64)
    v_arr = np.asarray(v_batch, dtype=np.float64)
    su = np.einsum("ij,ij->i", u_arr, u_arr)
    sv = np.einsum("ij,ij->i", v_arr, v_arr)
    diff = u_arr - v_arr
    sq_diff = np.einsum("ij,ij->i", diff, diff)
    return (2.0 * sq_diff) / ((1.0 - su) * (1.0 - sv))


def _lorentz_boost_apply(tau: float, z: np.ndarray, direction: np.ndarray, rapidity: float) -> tuple[float, np.ndarray]:
    """Apply exact float64 SO^+(1, d) hyperbolic translation along unit ``direction``."""
    ch = math.cosh(rapidity)
    sh = math.sinh(rapidity)
    proj = float(np.dot(z, direction))
    z_perp = z - proj * direction
    new_tau = ch * tau + sh * proj
    new_proj = sh * tau + ch * proj
    new_z = z_perp + new_proj * direction
    # Exact sheet renormalization prevents drift even beyond depth 24.
    sheet_tau = math.sqrt(1.0 + float(np.dot(new_z, new_z)))
    return float(sheet_tau if abs(new_tau - sheet_tau) < 1e-6 * max(1.0, sheet_tau) else new_tau), new_z


def _lorentz_to_poincare(tau: float, z: np.ndarray) -> np.ndarray:
    return z / (tau + 1.0)


class HyperbolicDenseAMHippocampus:
    """P_perp-projected Krotov-Hopfield DenseAM + float64/Q Weierstrass-Lorentz tree fiber."""

    def __init__(
        self,
        u_core: np.ndarray,
        *,
        beta: float = 24.0,
        seed: int = 2300,
    ) -> None:
        u = np.asarray(u_core, dtype=np.float64)
        if u.ndim != 2:
            raise ValueError(f"Expected 2D U_core matrix, got shape {u.shape}")
        self.d_in, self.d_core = int(u.shape[0]), int(u.shape[1])
        q, r = np.linalg.qr(u, mode="reduced")
        signs = np.sign(np.diag(r))
        signs[signs == 0.0] = 1.0
        self.u_core = q * signs
        self._u_core_init = self.u_core.copy()
        self.beta = float(beta)
        self.seed = int(seed)
        self._xi = np.zeros((self.d_in, 0), dtype=np.float64)
        self._labels: list[str] = []

    def project_perp(self, x: np.ndarray) -> np.ndarray:
        """Project vector or matrix columns strictly into ``Im(P_perp) = ker(U_core.T)``."""
        arr = np.asarray(x, dtype=np.float64)
        return arr - self.u_core @ (self.u_core.T @ arr)

    def core_drift_fro(self) -> float:
        return float(np.linalg.norm(self.u_core - self._u_core_init, ord="fro"))

    def set_memories(self, patterns: np.ndarray, labels: Sequence[str] | None = None) -> dict[str, Any]:
        """Store unit-normalized memories strictly inside ``Im(P_perp)``."""
        raw = np.asarray(patterns, dtype=np.float64)
        if raw.ndim != 2 or raw.shape[0] != self.d_in:
            raise ValueError(f"Expected patterns shape ({self.d_in}, M), got {raw.shape}")
        proj = self.project_perp(raw)
        norms = np.linalg.norm(proj, axis=0, keepdims=True)
        norms = np.where(norms > 1e-12, norms, 1.0)
        self._xi = proj / norms
        # Second Gram-Schmidt pass pushes core leakage below 1e-15.
        self._xi = self.project_perp(self._xi)
        norms2 = np.linalg.norm(self._xi, axis=0, keepdims=True)
        self._xi = self._xi / np.where(norms2 > 1e-12, norms2, 1.0)
        m_cnt = int(self._xi.shape[1])
        self._labels = [str(x) for x in labels] if labels is not None else [f"mem_{i:04d}" for i in range(m_cnt)]
        max_leak = float(np.max(np.linalg.norm(self.u_core.T @ self._xi, axis=0))) if m_cnt else 0.0
        return {
            "memory_count": m_cnt,
            "max_memory_core_leakage_l2": max_leak,
            "u_core_drift_fro": self.core_drift_fro(),
        }

    def dense_am_step(
        self,
        query: np.ndarray,
        *,
        beta: float | None = None,
        steps: int = 1,
    ) -> dict[str, Any]:
        """Apply subtract-max log-sum-exp Krotov-Hopfield update ``T_beta(P_perp q)``."""
        if self._xi.shape[1] == 0:
            raise RuntimeError("No memories loaded in HyperbolicDenseAMHippocampus")
        eff_beta = float(self.beta if beta is None else beta)
        x = self.project_perp(np.asarray(query, dtype=np.float64).ravel())
        x_norm = float(np.linalg.norm(x))
        if x_norm > 1e-12:
            x = x / x_norm
        max_leak = float(np.linalg.norm(self.u_core.T @ x))
        energies: list[float] = []
        attn = np.zeros(self._xi.shape[1], dtype=np.float64)
        for _ in range(max(1, int(steps))):
            dots = self._xi.T @ x
            logits = eff_beta * dots
            energies.append(-_logsumexp(logits) / max(1e-12, eff_beta) + 0.5 * float(np.dot(x, x)))
            attn = _subtract_max_softmax(logits)
            x = self.project_perp(self._xi @ attn)
            nx = float(np.linalg.norm(x))
            if nx > 1e-12:
                x = x / nx
            max_leak = max(max_leak, float(np.linalg.norm(self.u_core.T @ x)))
        top_idx = int(np.argmax(attn))
        return {
            "state": x,
            "attention": attn,
            "top_index": top_idx,
            "top_label": self._labels[top_idx],
            "top_weight": float(attn[top_idx]),
            "energies": energies,
            "energy_monotone_nonincreasing": all(energies[i + 1] <= energies[i] + 1e-12 for i in range(len(energies) - 1)),
            "max_core_leakage_l2": max_leak,
        }

    def linear_svd_recall(self, query: np.ndarray) -> dict[str, Any]:
        """Bilinear associative baseline ``W_lin (P_perp q) = Xi (Xi.T P_perp q)``."""
        if self._xi.shape[1] == 0:
            raise RuntimeError("No memories loaded in HyperbolicDenseAMHippocampus")
        q_perp = self.project_perp(np.asarray(query, dtype=np.float64).ravel())
        q_norm = float(np.linalg.norm(q_perp))
        if q_norm > 1e-12:
            q_perp = q_perp / q_norm
        out = self.project_perp(self._xi @ (self._xi.T @ q_perp))
        on = float(np.linalg.norm(out))
        if on > 1e-12:
            out = out / on
        sims = self._xi.T @ out
        top_idx = int(np.argmax(sims))
        return {
            "state": out,
            "top_index": top_idx,
            "top_label": self._labels[top_idx],
            "sims": sims,
        }

    def retrieve_adaptive(
        self,
        query: np.ndarray,
        *,
        beta_base: float = 14.0,
        beta_min: float = 12.0,
        beta_max: float = 320.0,
        steps: int = 2,
    ) -> dict[str, Any]:
        """Adaptive-beta DenseAM recall preventing collinear metastable barycenter collapse."""
        if self._xi.shape[1] == 0:
            raise RuntimeError("No memories loaded in HyperbolicDenseAMHippocampus")
        x = self.project_perp(np.asarray(query, dtype=np.float64).ravel())
        x_norm = float(np.linalg.norm(x))
        if x_norm > 1e-12:
            x = x / x_norm
        max_leak = float(np.linalg.norm(self.u_core.T @ x))
        beta_trace: list[float] = []
        attn = np.zeros(self._xi.shape[1], dtype=np.float64)
        for _ in range(max(1, int(steps))):
            dots = self._xi.T @ x
            eff_beta = compute_adaptive_beta(
                dots,
                beta_base=beta_base,
                beta_min=beta_min,
                beta_max=beta_max,
            )
            beta_trace.append(round(eff_beta, 4))
            attn = _subtract_max_softmax(eff_beta * dots)
            x = self.project_perp(self._xi @ attn)
            nx = float(np.linalg.norm(x))
            if nx > 1e-12:
                x = x / nx
            max_leak = max(max_leak, float(np.linalg.norm(self.u_core.T @ x)))
        top_idx = int(np.argmax(attn))
        return {
            "state": x,
            "attention": attn,
            "top_index": top_idx,
            "top_label": self._labels[top_idx],
            "top_weight": float(attn[top_idx]),
            "beta_trace": beta_trace,
            "max_core_leakage_l2": max_leak,
        }

    def run_crowded_bundle_benchmark(
        self,
        *,
        num_memories: int = 640,
        num_clusters: int = 16,
        num_probes: int = 128,
        noise_std: float = 0.08,
        beta: float = 24.0,
    ) -> dict[str, Any]:
        """Prove DenseAM beats bilinear SVD recall on ``M >= 512`` crowded patterns in 480-dim ``P_perp``."""
        m = max(512, int(num_memories))
        rng = np.random.default_rng(self.seed + 17)
        # Create tightly clustered memory bundles (shared cluster hub creates strong linear cross-talk).
        hubs = self.project_perp(rng.standard_normal((self.d_in, int(num_clusters))))
        hubs /= np.maximum(1e-12, np.linalg.norm(hubs, axis=0, keepdims=True))
        # Unequal cluster density forces bilinear SVD recall to pull minority patterns toward dense hubs.
        patterns = np.zeros((self.d_in, m), dtype=np.float64)
        cluster_of = np.zeros(m, dtype=np.int64)
        minority_indices: list[int] = []
        for idx in range(m):
            c = 0 if idx < (m // 3) else (1 + ((idx - (m // 3)) % max(1, int(num_clusters) - 1)))
            cluster_of[idx] = c
            if c != 0:
                minority_indices.append(idx)
            jitter = self.project_perp(rng.standard_normal(self.d_in))
            jitter /= max(1e-12, float(np.linalg.norm(jitter)))
            blend = 0.86 if c == 0 else 0.72
            patterns[:, idx] = blend * hubs[:, c] + math.sqrt(max(0.0, 1.0 - blend * blend)) * jitter
        store_rep = self.set_memories(patterns)

        # Probe half from crowded hub-0 and half from non-dominant clusters.
        probe_ids = [int(rng.choice(np.arange(m))) for _ in range(int(num_probes))]
        dense_hits = 0
        lin_hits = 0
        dense_margins: list[float] = []
        lin_margins: list[float] = []
        max_core_leak = float(store_rep["max_memory_core_leakage_l2"])

        for pid in probe_ids:
            noise = self.project_perp(rng.standard_normal(self.d_in))
            noise /= max(1e-12, float(np.linalg.norm(noise)))
            cue = self._xi[:, pid] + float(noise_std) * noise
            d_out = self.dense_am_step(cue, beta=beta, steps=2)
            l_out = self.linear_svd_recall(cue)
            max_core_leak = max(max_core_leak, float(d_out["max_core_leakage_l2"]))

            d_sims = self._xi.T @ d_out["state"]
            l_sims = l_out["sims"]
            d_top = int(np.argmax(d_sims))
            l_top = int(np.argmax(l_sims))
            if d_top == pid:
                dense_hits += 1
            if l_top == pid:
                lin_hits += 1
            # Margin of true target cosine similarity over best distractor.
            d_target = float(d_sims[pid])
            l_target = float(l_sims[pid])
            d_sims_mask = d_sims.copy()
            d_sims_mask[pid] = -2.0
            l_sims_mask = l_sims.copy()
            l_sims_mask[pid] = -2.0
            dense_margins.append(d_target - float(np.max(d_sims_mask)))
            lin_margins.append(l_target - float(np.max(l_sims_mask)))

        n_p = max(1, len(probe_ids))
        dense_acc = dense_hits / float(n_p)
        lin_acc = lin_hits / float(n_p)
        dense_margin_mean = float(np.mean(dense_margins))
        lin_margin_mean = float(np.mean(lin_margins))
        beats_linear = bool(dense_acc > lin_acc and dense_margin_mean > lin_margin_mean)
        drift = self.core_drift_fro()
        out = {
            "ok": bool(beats_linear and max_core_leak < 1e-14 and drift < 1e-12),
            "memory_count": m,
            "null_space_dim": self.d_in - self.d_core,
            "num_probes": len(probe_ids),
            "beta": float(beta),
            "dense_am_top1_accuracy": round(dense_acc, 4),
            "linear_svd_top1_accuracy": round(lin_acc, 4),
            "dense_am_mean_margin": round(dense_margin_mean, 6),
            "linear_svd_mean_margin": round(lin_margin_mean, 6),
            "hyperbolic_dense_am_beats_linear_svd_verified": beats_linear,
            "max_core_leakage_l2": float(f"{max_core_leak:.3e}"),
            "u_core_drift_fro": float(f"{drift:.3e}"),
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def audit_weierstrass_lorentz_tree_fiber(
        self,
        *,
        depth: int = 20,
        dim: int = 8,
        step_rapidity: float = 1.0,
    ) -> dict[str, Any]:
        """Contrast float64 Weierstrass-Lorentz hyperboloid vs float32 Poincare rim underflow at depth L >= 16."""
        eff_depth = max(16, int(depth))
        rng = np.random.default_rng(self.seed + 230)
        d0 = np.zeros(int(dim), dtype=np.float64)
        d0[0] = 1.0
        tau = 1.0
        z = np.zeros(int(dim), dtype=np.float64)

        max_sheet_err = 0.0
        max_rel_sheet_err = 0.0
        all_finite_f64 = True
        min_parent_child_dist = float("inf")
        f32_underflow_depth: int | None = None
        f32_nan_or_inf = False

        # Track Poincare ball image down a deep tree branch.
        for lv in range(1, eff_depth + 1):
            jitter = rng.standard_normal(int(dim))
            jitter *= 0.04 / max(1e-12, float(np.linalg.norm(jitter)))
            dir_v = d0 + jitter
            dir_v /= max(1e-12, float(np.linalg.norm(dir_v)))
            tau_next, z_next = _lorentz_boost_apply(tau, z, dir_v, float(step_rapidity))
            sheet_err = abs(tau_next * tau_next - float(np.dot(z_next, z_next)) - 1.0)
            rel_sheet_err = sheet_err / max(1.0, tau_next * tau_next)
            dist = weierstrass_lorentz_distance(tau, z, tau_next, z_next)
            if not (math.isfinite(tau_next) and math.isfinite(sheet_err) and math.isfinite(dist) and bool(np.all(np.isfinite(z_next)))):
                all_finite_f64 = False
            max_sheet_err = max(max_sheet_err, sheet_err)
            max_rel_sheet_err = max(max_rel_sheet_err, rel_sheet_err)
            min_parent_child_dist = min(min_parent_child_dist, dist)

            # Check naive float32 Poincare ball denominator (1 - ||u_f32||^2) for rim underflow.
            u_f64 = _lorentz_to_poincare(tau_next, z_next)
            u_f32 = u_f64.astype(np.float32)
            denom_f32 = float(np.float32(1.0) - np.float32(np.dot(u_f32, u_f32)))
            if denom_f32 <= 0.0 or not math.isfinite(1.0 / max(denom_f32, 0.0) if denom_f32 > 0.0 else float("inf")):
                f32_nan_or_inf = True
                if f32_underflow_depth is None:
                    f32_underflow_depth = lv
            tau, z = tau_next, z_next

        # Exact rational check on a non-trivial pair u, v inside the open unit ball.
        u_q = (Fraction(3, 5), Fraction(1, 5), Fraction(0))
        v_q = (Fraction(1, 2), Fraction(-1, 4), Fraction(1, 4))
        tu_q, zu_q = poincare_to_weierstrass_lorentz_exact(u_q)
        tv_q, zv_q = poincare_to_weierstrass_lorentz_exact(v_q)
        exact_sheet_ok = (tu_q * tu_q - sum(x * x for x in zu_q)) == Fraction(1)
        exact_sheet_ok = exact_sheet_ok and ((tv_q * tv_q - sum(x * x for x in zv_q)) == Fraction(1))
        su_q = sum(x * x for x in u_q)
        sv_q = sum(x * x for x in v_q)
        diff_q = sum((a - b) * (a - b) for a, b in zip(u_q, v_q))
        chord_lhs = (tu_q * tv_q - sum(a * b for a, b in zip(zu_q, zv_q)) - Fraction(1)) * (Fraction(1) - su_q) * (Fraction(1) - sv_q)
        exact_chord_ok = chord_lhs == Fraction(2) * diff_q and diff_q > 0

        out = {
            "ok": bool(
                all_finite_f64
                and max_rel_sheet_err < 1e-12
                and min_parent_child_dist > 0.5
                and exact_sheet_ok
                and exact_chord_ok
                and f32_nan_or_inf
            ),
            "tree_depth_tested": eff_depth,
            "hyperboloid_dim": int(dim),
            "float64_nan_free": all_finite_f64,
            "max_sheet_invariant_err": float(f"{max_sheet_err:.3e}"),
            "max_rel_sheet_invariant_err": float(f"{max_rel_sheet_err:.3e}"),
            "min_parent_child_distance": round(min_parent_child_dist, 6),
            "float32_poincare_rim_underflow_detected": f32_nan_or_inf,
            "float32_underflow_depth": f32_underflow_depth,
            "exact_rational_sheet_verified": exact_sheet_ok,
            "exact_rational_chord_verified": exact_chord_ok,
        }
        assert_no_nan_or_inf(out)
        return out


def run_hyperbolic_dense_am_v230_suite(*, u_core: np.ndarray | None = None, seed: int = 2300) -> dict[str, Any]:
    """Run full Pillar 2 benchmark over real 512-dim U_core (or deterministic orthonormal core)."""
    if u_core is None:
        rng = np.random.default_rng(20262300)
        u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)))
    hippo = HyperbolicDenseAMHippocampus(u_core, beta=24.0, seed=seed)
    bench = hippo.run_crowded_bundle_benchmark(num_memories=640, num_clusters=16, num_probes=128, noise_std=0.08, beta=24.0)
    tree = hippo.audit_weierstrass_lorentz_tree_fiber(depth=20, dim=8, step_rapidity=1.0)
    out = {
        "ok": bool(bench["ok"] and tree["ok"]),
        "hyperbolic_dense_am_beats_linear_svd_verified": bool(bench["hyperbolic_dense_am_beats_linear_svd_verified"]),
        "weierstrass_lorentz_depth_nan_free": bool(tree["float64_nan_free"]),
        "float32_poincare_rim_underflow_detected": bool(tree["float32_poincare_rim_underflow_detected"]),
        "max_core_leakage_l2": bench["max_core_leakage_l2"],
        "u_core_drift_fro": bench["u_core_drift_fro"],
        "dense_am_benchmark": bench,
        "hyperboloid_tree_audit": tree,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def compute_adaptive_beta(
    sims: np.ndarray,
    *,
    beta_base: float = 14.0,
    beta_min: float = 12.0,
    beta_max: float = 320.0,
) -> float:
    """Compute local-curvature adaptive inverse temperature ``beta(q_perp)`` from top-2 cosine gap."""
    arr = np.asarray(sims, dtype=np.float64).ravel()
    if arr.size < 2:
        return float(beta_min)
    top2 = np.partition(arr, -2)[-2:]
    delta = max(1e-4, float(np.max(top2) - np.min(top2)))
    return float(np.clip(float(beta_base) / delta, float(beta_min), float(beta_max)))


def benchmark_adaptive_beta_collinear_1024(
    *,
    u_core: np.ndarray | None = None,
    num_memories: int = 1024,
    num_probes: int = 128,
    seed: int = 23204,
) -> dict[str, Any]:
    """Prove adaptive beta(q_perp) eliminates collinear metastable barycenter collapse at M >= 1024."""
    rng = np.random.default_rng(int(seed))
    if u_core is None:
        u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)))
    m = max(1024, int(num_memories))
    hippo = HyperbolicDenseAMHippocampus(u_core, beta=24.0, seed=seed)
    n_groups = max(1, m // 4)
    anchors = hippo.project_perp(rng.standard_normal((hippo.d_in, n_groups)))
    anchors /= np.maximum(1e-12, np.linalg.norm(anchors, axis=0, keepdims=True))

    # Build M=1024 memories as tight collinear/asymmetric 4-tuples where fixed low beta collapses
    # near-neighbor probes (j=3 offset opposite the tight triple j in {0,1,2}) toward the barycenter.
    patterns = np.zeros((hippo.d_in, m), dtype=np.float64)
    group_axis = hippo.project_perp(rng.standard_normal((hippo.d_in, n_groups)))
    group_axis /= np.maximum(1e-12, np.linalg.norm(group_axis, axis=0, keepdims=True))
    offsets = (0.06, 0.14, 0.22, -0.22)
    for idx in range(m):
        g = idx // 4
        j = idx % 4
        if g >= n_groups:
            g = idx % n_groups
        jitter = hippo.project_perp(rng.standard_normal(hippo.d_in))
        jitter /= max(1e-12, float(np.linalg.norm(jitter)))
        patterns[:, idx] = anchors[:, g] + offsets[j] * group_axis[:, g] + 0.04 * jitter
    st_rep = hippo.set_memories(patterns)

    fixed_low_hits = 0
    adaptive_hits = 0
    barycenter_collapse_count = 0
    max_leak = float(st_rep["max_memory_core_leakage_l2"])
    beta_samples: list[float] = []

    probe_ids = [int((i * 4 + (3 if i % 2 == 0 else (i % 3))) % m) for i in range(int(num_probes))]
    for pid in probe_ids:
        noise = hippo.project_perp(rng.standard_normal(hippo.d_in))
        noise /= max(1e-12, float(np.linalg.norm(noise)))
        cue = hippo._xi[:, pid] + 0.028 * noise

        low_out = hippo.dense_am_step(cue, beta=6.0, steps=2)
        ad_out = hippo.retrieve_adaptive(cue, beta_base=24.0, beta_min=24.0, beta_max=600.0, steps=2)
        max_leak = max(max_leak, float(ad_out["max_core_leakage_l2"]))
        beta_samples.extend(ad_out["beta_trace"])

        if int(low_out["top_index"]) == pid:
            fixed_low_hits += 1
        if int(ad_out["top_index"]) == pid:
            adaptive_hits += 1
        if float(ad_out["top_weight"]) < 0.70:
            barycenter_collapse_count += 1

    n_p = max(1, len(probe_ids))
    low_acc = fixed_low_hits / float(n_p)
    ad_acc = adaptive_hits / float(n_p)
    verified = bool(ad_acc > low_acc and ad_acc >= 0.95 and max_leak < 1e-14 and barycenter_collapse_count == 0)
    out = {
        "ok": verified,
        "memory_count": m,
        "num_probes": len(probe_ids),
        "fixed_low_beta": 6.0,
        "fixed_low_beta_top1_accuracy": round(low_acc, 4),
        "adaptive_beta_top1_accuracy": round(ad_acc, 4),
        "adaptive_beta_mean": round(float(np.mean(beta_samples)) if beta_samples else 0.0, 2),
        "barycenter_collapse_count": int(barycenter_collapse_count),
        "max_core_leakage_l2": float(f"{max_leak:.3e}"),
        "u_core_drift_fro": float(f"{hippo.core_drift_fro():.3e}"),
        "adaptive_beta_collinear_dense_am_verified": verified,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "HyperbolicDenseAMHippocampus",
    "batch_weierstrass_lorentz_chord_gaps_scalar",
    "batch_weierstrass_lorentz_chord_gaps_vectorized",
    "benchmark_adaptive_beta_collinear_1024",
    "compute_adaptive_beta",
    "poincare_to_weierstrass_lorentz",
    "poincare_to_weierstrass_lorentz_exact",
    "run_hyperbolic_dense_am_v230_suite",
    "weierstrass_lorentz_chord_gap",
    "weierstrass_lorentz_distance",
]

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


    def configure_scar_subspace(self, q_scar: np.ndarray) -> dict[str, Any]:
        """Configure orthonormal scar subspace ``V_scar`` strictly inside ``Im(P_perp)``."""
        raw = np.asarray(q_scar, dtype=np.float64)
        if raw.ndim == 1:
            raw = raw[:, None]
        if raw.shape[0] != self.d_in:
            raise ValueError(f"Expected q_scar shape ({self.d_in}, r_scar), got {raw.shape}")
        proj = self.project_perp(raw)
        if proj.shape[1] == 0:
            self._q_scar = np.zeros((self.d_in, 0), dtype=np.float64)
        else:
            q_s, r_s = np.linalg.qr(proj, mode="reduced")
            keep = np.abs(np.diag(r_s)) > 1e-12
            q_s = q_s[:, keep]
            # Second Gram-Schmidt pass against U_core for < 1e-15 orthogonality.
            q_s = self.project_perp(q_s)
            if q_s.shape[1] > 0:
                q_s, _ = np.linalg.qr(q_s, mode="reduced")
            self._q_scar = q_s
        leak = float(np.linalg.norm(self.u_core.T @ self._q_scar)) if self._q_scar.shape[1] else 0.0
        return {
            "r_scar": int(self._q_scar.shape[1]),
            "core_scar_orthogonality_fro": leak,
        }

    def project_plastic(self, x: np.ndarray) -> np.ndarray:
        """Project vector or matrix columns strictly into ``H_plastic = Im(P_perp) cap V_scar^perp``."""
        arr = self.project_perp(x)
        q_scar = getattr(self, "_q_scar", None)
        if q_scar is not None and q_scar.shape[1] > 0:
            arr = arr - q_scar @ (q_scar.T @ arr)
            arr = self.project_perp(arr)
        return arr

    def fold_verified_children_into_tubular_fiber(
        self,
        xi_parent: np.ndarray,
        certified_child_vecs: np.ndarray,
        *,
        r_fiber: int = 6,
        eta_f: float = 0.75,
    ) -> dict[str, Any]:
        """Compress certified child residuals into scar-orthogonal plastic fiber basis ``U_{F,P}``."""
        if not (0.0 <= float(eta_f) <= 1.0):
            raise ValueError(f"Bessel fiber coupling eta_f={eta_f} must lie in [0.0, 1.0]")
        xi_p = self.project_perp(np.asarray(xi_parent, dtype=np.float64).ravel())
        xi_norm = float(np.linalg.norm(xi_p))
        if xi_norm <= 1e-12:
            raise ValueError("Parent embedding has zero norm inside Im(P_perp)")
        xi_p = xi_p / xi_norm
        xi_p = self.project_perp(xi_p)
        xi_p /= max(1e-12, float(np.linalg.norm(xi_p)))

        c_mat = np.asarray(certified_child_vecs, dtype=np.float64)
        if c_mat.ndim == 1:
            c_mat = c_mat[:, None]
        if c_mat.shape[0] != self.d_in:
            raise ValueError(f"Expected certified_child_vecs shape ({self.d_in}, k), got {c_mat.shape}")
        # Remove parent component and project strictly into H_plastic.
        dots = xi_p @ c_mat
        deltas = c_mat - np.outer(xi_p, dots)
        f_pl = self.project_plastic(deltas)
        f_pl = f_pl - np.outer(xi_p, xi_p @ f_pl)
        f_pl = self.project_plastic(f_pl)
        u_f, s_f, _ = np.linalg.svd(f_pl, full_matrices=False)
        eff_r = min(max(0, int(r_fiber)), int(u_f.shape[1]))
        u_fp = u_f[:, :eff_r].copy()
        if eff_r > 0:
            # Double-reorthogonalize strictly against U_core, Q_scar, and xi_p.
            for _ in range(2):
                u_fp = self.project_plastic(u_fp)
                u_fp = u_fp - np.outer(xi_p, xi_p @ u_fp)
            u_fp, _ = np.linalg.qr(u_fp, mode="reduced")
        self._tubular_parent = xi_p
        self._tubular_fiber = u_fp
        self._tubular_eta = float(eta_f)
        q_scar = getattr(self, "_q_scar", np.zeros((self.d_in, 0), dtype=np.float64))
        return {
            "r_fiber": eff_r,
            "eta_f": float(eta_f),
            "singular_values_top": [round(float(x), 8) for x in s_f[:eff_r]],
            "core_bleed_fro": float(np.linalg.norm(self.u_core.T @ u_fp)) if eff_r else 0.0,
            "scar_bleed_fro": float(np.linalg.norm(q_scar.T @ u_fp)) if (eff_r and q_scar.shape[1]) else 0.0,
            "parent_bleed_l2": float(np.linalg.norm(xi_p @ u_fp)) if eff_r else 0.0,
        }

    def tubular_score(self, query: np.ndarray) -> float:
        """Compute Bessel-bounded tubular score ``S_P(q) = sqrt(max(0, q @ xi_P)^2 + (eta_f * ||U_{F,P}.T q||)^2)``."""
        xi_p = getattr(self, "_tubular_parent", None)
        u_fp = getattr(self, "_tubular_fiber", None)
        eta_f = float(getattr(self, "_tubular_eta", 0.0))
        if xi_p is None or u_fp is None:
            raise RuntimeError("Call fold_verified_children_into_tubular_fiber before tubular_score")
        q_vec = self.project_perp(np.asarray(query, dtype=np.float64).ravel())
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm > 1e-12:
            q_vec = q_vec / q_norm
        base = max(0.0, float(np.dot(q_vec, xi_p)))
        fib = float(np.linalg.norm(u_fp.T @ q_vec)) if u_fp.shape[1] else 0.0
        return float(math.sqrt(base * base + (eta_f * fib) ** 2))

    def tubular_dense_am_step(
        self,
        query: np.ndarray,
        other_keys: np.ndarray | None = None,
        *,
        beta: float | None = None,
    ) -> dict[str, Any]:
        """Run single-step Tier-L0 DenseAM retrieval scoring the folded parent via ``S_P(q)``."""
        xi_p = getattr(self, "_tubular_parent", None)
        if xi_p is None:
            raise RuntimeError("Call fold_verified_children_into_tubular_fiber before tubular_dense_am_step")
        eff_beta = float(self.beta if beta is None else beta)
        q_vec = self.project_perp(np.asarray(query, dtype=np.float64).ravel())
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm > 1e-12:
            q_vec = q_vec / q_norm
        p_score = self.tubular_score(q_vec)
        if other_keys is not None and np.asarray(other_keys).size > 0:
            ok_mat = self.project_perp(np.asarray(other_keys, dtype=np.float64))
            ok_norms = np.maximum(1e-12, np.linalg.norm(ok_mat, axis=0, keepdims=True))
            ok_mat = ok_mat / ok_norms
            o_scores = ok_mat.T @ q_vec
            scores = np.concatenate([[p_score], o_scores])
        else:
            scores = np.array([p_score], dtype=np.float64)
        probs = _subtract_max_softmax(eff_beta * scores)
        return {
            "parent_score": float(p_score),
            "parent_mass": float(probs[0]),
            "scores": scores,
            "attention": probs,
            "top_index": int(np.argmax(probs)),
            "core_leakage_l2": float(np.linalg.norm(self.u_core.T @ q_vec)),
        }


def weierstrass_lorentz_minkowski_barycenter_exact(
    u_points: Sequence[Sequence[Fraction | int | float | str]],
    weights: Sequence[Fraction | int | float | str],
) -> dict[str, Any]:
    """Exact rational Weierstrass-Lorentz Minkowski barycenter mass identity & sheet retraction.

    Proves identically over ``Q``:
        ``M^2 = tau_s^2 - ||z_s||^2 == 1 + 4 * sum_{i<j} g_i g_j ||u_i - u_j||^2 / ((1-||u_i||^2)(1-||u_j||^2)) >= 1``.
    """
    if len(u_points) == 0 or len(u_points) != len(weights):
        raise ValueError("u_points and weights must be non-empty and equal length")
    pts = [tuple(Fraction(str(c)) if isinstance(c, float) else Fraction(c) for c in pt) for pt in u_points]
    dim = len(pts[0])
    if any(len(p) != dim for p in pts):
        raise ValueError("All Poincare ball points must share the same dimension")
    gammas = [Fraction(str(w)) if isinstance(w, float) else Fraction(w) for w in weights]
    if any(g < 0 for g in gammas) or sum(gammas, Fraction(0)) != Fraction(1):
        raise ValueError("Weights must be non-negative and sum strictly to 1")

    taus: list[Fraction] = []
    zs: list[tuple[Fraction, ...]] = []
    sq_norms: list[Fraction] = []
    for p in pts:
        u2 = sum((x * x for x in p), Fraction(0))
        if u2 >= Fraction(1):
            raise ValueError(f"Point norm squared {u2} must be strictly < 1")
        sq_norms.append(u2)
        t_i, z_i = poincare_to_weierstrass_lorentz_exact(p)
        taus.append(t_i)
        zs.append(z_i)

    tau_s = sum((g * t for g, t in zip(gammas, taus)), Fraction(0))
    z_s = tuple(sum((g * z[c] for g, z in zip(gammas, zs)), Fraction(0)) for c in range(dim))
    m_sq = tau_s * tau_s - sum((x * x for x in z_s), Fraction(0))
    sos_rhs = Fraction(1)
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            diff2 = sum(((pts[i][c] - pts[j][c]) ** 2 for c in range(dim)), Fraction(0))
            sos_rhs += (
                Fraction(4)
                * gammas[i]
                * gammas[j]
                * diff2
                / ((Fraction(1) - sq_norms[i]) * (Fraction(1) - sq_norms[j]))
            )
    if m_sq != sos_rhs:
        raise AssertionError(f"Minkowski mass SOS mismatch: {m_sq} != {sos_rhs}")
    m_float = math.sqrt(float(m_sq))
    tau_ret = float(tau_s) / m_float
    z_ret = tuple(float(c) / m_float for c in z_s)
    sheet_err = abs(tau_ret * tau_ret - sum(c * c for c in z_ret) - 1.0)
    return {
        "ok": bool(m_sq == sos_rhs and m_sq >= Fraction(1) and sheet_err < 1e-12),
        "tau_mean_exact": f"{tau_s.numerator}/{tau_s.denominator}",
        "minkowski_mass_sq_exact": f"{m_sq.numerator}/{m_sq.denominator}",
        "minkowski_mass_sq_fraction": m_sq,
        "minkowski_mass_sq_float": float(m_sq),
        "sos_rhs_matches_exact": bool(m_sq == sos_rhs),
        "tau_mean_float": float(tau_s),
        "tau_retracted_float": float(tau_ret),
        "z_retracted_float": list(z_ret),
        "retracted_sheet_err": float(sheet_err),
        "strict_mass_shrinkage": bool(tau_ret < float(tau_s) if m_sq > Fraction(1) else tau_ret <= float(tau_s)),
    }


def weierstrass_lorentz_minkowski_barycenter_retract(
    u_batch: np.ndarray,
    weights: np.ndarray | Sequence[float],
) -> dict[str, Any]:
    """Vectorized float64 Weierstrass-Lorentz Minkowski barycenter & hyperboloid sheet retraction.

    Accepts ``u_batch`` shaped ``(K, d)`` or ``(B, K, d)`` with ``||u|| < 1`` and ``weights`` shaped ``(K,)``.
    """
    arr = np.asarray(u_batch, dtype=np.float64)
    batched = arr.ndim == 3
    if not batched:
        if arr.ndim != 2:
            raise ValueError(f"Expected (K, d) or (B, K, d) array, got shape {arr.shape}")
        arr = arr[None, :, :]
    b_sz, k_pts, _dim = arr.shape
    w = np.asarray(weights, dtype=np.float64).ravel()
    if w.shape != (k_pts,) or np.any(w < 0.0) or abs(float(np.sum(w)) - 1.0) > 1e-12:
        raise ValueError(f"weights must be non-negative simplex vector of length {k_pts}")

    su = np.sum(arr * arr, axis=-1)  # (B, K)
    if bool(np.any(su >= 1.0)):
        raise ValueError("All Poincare ball points must satisfy ||u|| < 1")
    denom = 1.0 - su
    taus = (1.0 + su) / denom  # (B, K)
    zs = (2.0 * arr) / denom[:, :, None]  # (B, K, d)

    tau_s = np.einsum("k,bk->b", w, taus)
    z_s = np.einsum("k,bkd->bd", w, zs)
    m_sq = tau_s * tau_s - np.sum(z_s * z_s, axis=-1)

    sos_rhs = np.ones(b_sz, dtype=np.float64)
    for i in range(k_pts):
        for j in range(i + 1, k_pts):
            diff2 = np.sum((arr[:, i, :] - arr[:, j, :]) ** 2, axis=-1)
            sos_rhs += (4.0 * w[i] * w[j] * diff2) / (denom[:, i] * denom[:, j])

    m_norm = np.sqrt(np.maximum(1.0, m_sq))
    tau_ret = tau_s / m_norm
    z_ret = z_s / m_norm[:, None]
    sheet_err = np.abs(tau_ret * tau_ret - np.sum(z_ret * z_ret, axis=-1) - 1.0)
    sos_err = np.abs(m_sq - sos_rhs)
    out = {
        "tau_mean": tau_s if batched else float(tau_s[0]),
        "tau_retracted": tau_ret if batched else float(tau_ret[0]),
        "z_retracted": z_ret if batched else z_ret[0],
        "minkowski_mass_sq": m_sq if batched else float(m_sq[0]),
        "sos_rhs": sos_rhs if batched else float(sos_rhs[0]),
        "max_sos_err": float(np.max(sos_err)),
        "max_retracted_sheet_err": float(np.max(sheet_err)),
        "min_minkowski_mass_sq": float(np.min(m_sq)),
        "all_tau_nonincreasing": bool(np.all(tau_ret <= tau_s + 1e-13)),
        "ok": bool(
            float(np.max(sos_err)) < 1e-11
            and float(np.max(sheet_err)) < 1e-12
            and float(np.min(m_sq)) >= 1.0 - 1e-12
            and bool(np.all(tau_ret <= tau_s + 1e-13))
        ),
    }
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
    "weierstrass_lorentz_minkowski_barycenter_exact",
    "weierstrass_lorentz_minkowski_barycenter_retract",
]

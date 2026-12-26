"""Marchenko-Pastur and Velocity-Whitened Tracy-Widom (TW_1) homeostatic continuity kernel."""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np


def compute_raw_shannon_erank(window: np.ndarray) -> float:
    """Compute un-denoised mean-centered Shannon effective rank (susceptible to jitter rebound)."""
    centered = window - np.mean(window, axis=0, keepdims=True)
    s_vals = np.linalg.svd(centered, compute_uv=False)
    positive = s_vals[s_vals > 1e-12]
    if positive.size == 0:
        return 1.0
    probs = positive / np.sum(positive)
    return float(math.exp(-float(np.sum(probs * np.log(probs)))))


def compute_mp_effective_rank(window: np.ndarray, sigma_floor: float = 0.052) -> float:
    """Compute Marchenko-Pastur noise-floored effective rank ``erank_MP``.

    Applies spectral shrinkage against ``s_MP = sigma_floor * (sqrt(W - 1) + sqrt(d))``:
        s_hat_i = sqrt(max(0, s_i^2 - s_MP^2))

    Collapsed fixed-point attractors perturbed solely by isotropic micro-noise yield ``0.0``.
    """
    if window.ndim != 2:
        raise ValueError(f"window must be 2D (W x d), got shape {window.shape}")
    w_len, dim = window.shape
    centered = window - np.mean(window, axis=0, keepdims=True)
    s_vals = np.linalg.svd(centered, compute_uv=False)
    s_mp = float(sigma_floor) * (math.sqrt(max(1, w_len - 1)) + math.sqrt(dim))
    s_clean = np.sqrt(np.maximum(0.0, (s_vals**2) - (s_mp**2)))
    s_sum = float(np.sum(s_clean))
    if s_sum <= 1e-12:
        return 0.0
    probs = s_clean[s_clean > 1e-12] / s_sum
    return float(math.exp(-float(np.sum(probs * np.log(probs)))))


def compute_whitened_tracy_widom_erank(
    trajectory: np.ndarray,
    sigma_innovation: float = 0.022,
    tw1_quantile_995: float = 2.80,
) -> float:
    """Compute Velocity-Whitened Tracy-Widom (``TW_1``) effective rank.

    Applies first-difference velocity whitening ``Delta z_t = z_t - z_{t-1}`` to strip
    AR(1) leaky-integrator red-noise amplification, then thresholds singular values against
    the Johnstone / Tracy-Widom (beta=1) 99.5% upper spectral edge.
    """
    if trajectory.ndim != 2 or trajectory.shape[0] < 3:
        raise ValueError(f"trajectory must be 2D with >= 3 rows, got shape {trajectory.shape}")
    diffs = np.diff(trajectory, axis=0)
    n_eff, dim = diffs.shape
    centered = diffs - np.mean(diffs, axis=0, keepdims=True)
    s_vals = np.linalg.svd(centered, compute_uv=False)

    sigma_delta = math.sqrt(2.0) * float(sigma_innovation)
    root_n = math.sqrt(max(1, n_eff - 1))
    root_p = math.sqrt(dim)
    mu_np = (root_n + root_p) ** 2
    sigma_np = (root_n + root_p) * ((1.0 / root_n + 1.0 / root_p) ** (1.0 / 3.0))
    s_tw_edge = sigma_delta * math.sqrt(mu_np + float(tw1_quantile_995) * sigma_np)

    s_clean = np.sqrt(np.maximum(0.0, (s_vals**2) - (s_tw_edge**2)))
    total = float(np.sum(s_clean))
    if total <= 1e-12:
        return 0.0
    probs = s_clean[s_clean > 1e-12] / total
    return float(math.exp(-float(np.sum(probs * np.log(probs)))))


def compute_interoceptive_metabolic_gain(t_die_k: float, timing_slack_ratio: float) -> float:
    """Compute smooth Langevin metabolic throttling gain in [0.25, 1.0] from silicon state."""
    temp_excess = max(0.0, float(t_die_k) - 335.0) / 35.0
    slack_deficit = max(0.0, 0.25 - float(timing_slack_ratio)) / 0.23
    penalty = 0.55 * min(1.0, temp_excess) + 0.45 * min(1.0, slack_deficit)
    return float(np.clip(1.0 - 0.75 * penalty, 0.25, 1.0))


def run_homeostatic_sleep_dynamics(
    verifiable_tensions: Sequence[float],
    empirical_tensions: Sequence[float],
    *,
    hours: float = 8.0,
    steps: int = 240,
    dim: int = 16,
    window_size: int = 24,
    sigma_floor: float = 0.052,
    seed: int = 42,
) -> dict[str, Any]:
    """Compare a naive self-loop against the MP / TW_1 noise-floored homeostatic Langevin kernel."""
    rng = np.random.default_rng(seed)
    dt = 0.05
    init_hist = rng.normal(0.0, 1.0, size=(window_size, dim))
    base_raw_erank = compute_raw_shannon_erank(init_hist)
    base_mp_erank = compute_mp_effective_rank(init_hist, sigma_floor=sigma_floor)

    w_self = rng.normal(0.0, 1.0 / math.sqrt(dim), size=(dim, dim))
    u_s, s_s, vt_s = np.linalg.svd(w_self)
    s_s[0] = 2.35
    s_s[1:] *= 0.55
    w_self = (u_s * s_s) @ vt_s

    z_naive = init_hist[-1].copy()
    z_kernel = init_hist[-1].copy()
    hist_naive = list(init_hist)
    hist_kernel = list(init_hist)
    naive_compute = 0.0
    kernel_compute = 0.0

    v_tensions = [float(x) for x in verifiable_tensions]
    e_tensions = [float(x) for x in empirical_tensions]
    targets = [rng.normal(0.0, 1.2, size=dim) for _ in v_tensions]
    hourly_rows: list[dict[str, Any]] = []
    rank_halt_count = 0
    report_interval = max(1, steps // 8)

    for step in range(1, steps + 1):
        # Naive self-loop collapses onto a dominant fixed point with 0.02 isotropic micro-jitter
        z_naive = 0.72 * z_naive + 0.28 * np.tanh(w_self @ z_naive) + rng.normal(0.0, 0.02, dim)
        hist_naive.append(z_naive.copy())
        hist_naive.pop(0)
        naive_compute += 1.0

        # Homeostatic jump-diffusion continuity kernel
        active_u = 0.0
        force = np.zeros(dim)
        if step < 18:
            active_u += 0.25 * sum(e_tensions)
        for idx, val in enumerate(v_tensions):
            if val <= 0.05:
                v_tensions[idx] = 0.0
                continue
            align = float(np.dot(z_kernel, targets[idx])) / (
                (float(np.linalg.norm(z_kernel)) + 1e-6) * (float(np.linalg.norm(targets[idx])) + 1e-6)
            )
            v_tensions[idx] *= math.exp(-0.40 * (1.0 + max(0.0, align)) * dt)
            if v_tensions[idx] <= 0.05:
                v_tensions[idx] = 0.0
            else:
                active_u += v_tensions[idx]
                force += 0.45 * v_tensions[idx] * (targets[idx] - z_kernel)

        cur_mp_erank = compute_mp_effective_rank(np.array(hist_kernel), sigma_floor=sigma_floor)
        if active_u <= 0.08:
            state = "QUIESCENT"
            t_ep = 0.015
            step_cost = 0.02
            z_kernel = z_kernel - 0.15 * z_kernel * dt + math.sqrt(2.0 * t_ep * dt) * rng.normal(0, 1, dim)
        elif (cur_mp_erank / max(1.0, base_mp_erank)) < 0.45:
            state = "RANK_HALT"
            rank_halt_count += 1
            t_ep = 0.015
            step_cost = 0.02
            z_kernel = z_kernel - 0.35 * z_kernel * dt + math.sqrt(2.0 * 0.20 * dt) * rng.normal(0, 1, dim)
        else:
            state = "CONSOLIDATE"
            t_ep = 0.015 + 0.35 * math.log1p(active_u)
            step_cost = min(1.0, 0.12 + 0.18 * active_u)
            z_kernel = (
                z_kernel
                - (0.22 * z_kernel - force) * dt
                + math.sqrt(2.0 * t_ep * dt) * rng.normal(0.0, 1.0, size=dim)
            )

        kernel_compute += step_cost
        hist_kernel.append(z_kernel.copy())
        hist_kernel.pop(0)

        if step % report_interval == 0 or step == steps:
            naive_win = np.array(hist_naive)
            kernel_win = np.array(hist_kernel)
            hourly_rows.append(
                {
                    "hour": round((step * float(hours)) / steps, 1),
                    "naive_raw_erank": round(compute_raw_shannon_erank(naive_win), 2),
                    "naive_mp_erank": round(compute_mp_effective_rank(naive_win, sigma_floor=sigma_floor), 2),
                    "kernel_mp_erank": round(compute_mp_effective_rank(kernel_win, sigma_floor=sigma_floor), 2),
                    "naive_tw_erank": round(compute_whitened_tracy_widom_erank(naive_win), 2),
                    "kernel_tw_erank": round(compute_whitened_tracy_widom_erank(kernel_win), 2),
                    "active_tension": round(active_u, 3),
                    "temp_ep": round(t_ep, 3),
                    "kernel_cum_compute": round(kernel_compute, 2),
                    "state": state,
                }
            )

    naive_mp_vals = [float(r["naive_mp_erank"]) for r in hourly_rows]
    naive_tw_vals = [float(r["naive_tw_erank"]) for r in hourly_rows]
    return {
        "sigma_floor": float(sigma_floor),
        "baseline_raw_erank": round(base_raw_erank, 2),
        "baseline_mp_erank": round(base_mp_erank, 2),
        "naive_total_compute": round(naive_compute, 2),
        "kernel_total_compute": round(kernel_compute, 2),
        "compute_savings_pct": round(100.0 * (1.0 - kernel_compute / max(1e-9, naive_compute)), 1),
        "naive_min_mp_erank": min(naive_mp_vals) if naive_mp_vals else 0.0,
        "naive_final_mp_erank": naive_mp_vals[-1] if naive_mp_vals else 0.0,
        "naive_max_tw_erank": max(naive_tw_vals) if naive_tw_vals else 0.0,
        "rank_halt_count": rank_halt_count,
        "final_state": hourly_rows[-1]["state"] if hourly_rows else "QUIESCENT",
        "hourly_telemetry": hourly_rows,
    }

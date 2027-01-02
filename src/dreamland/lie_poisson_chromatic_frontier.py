"""Project Dreamland v25.0.0 — Wave V Pillar 2a: Semidirect se(3)* Heavy-Top /
Magnetic-Pendulum Lie-Poisson Dynamics & Multi-CCT (3000K/4000K/5000K) von Kries Radiometry.

Bridges #1 cortical deficit ``LOBE_2_LIE_PROJECTIVE <-> LOBE_3_HAMILTONIAN_DYNAMICAL``:
  1. Structure-preserving Lie-Poisson splitting integrator on ``se(3)* = R^3 x R^3``
     (exact SO(3) Cayley free rigid-body subflow + midpoint gravity/magnetic torque kick
     ``L <- L + dt * (Gamma x r)``), preserving both Casimirs ``||Gamma||^2`` and exact
     helicity ``L . Gamma`` to machine precision.
  2. Scalar float64 reference & vectorized NumPy float64 11th ``S1`` autopoietic leaf
     ``vectorized_se3_lie_poisson_helicity_step``.
  3. Concrete Volume-II scar refutation of naive free-Euler ``||L||^2`` conservation under
     external gravity/magnetic torque ``Gamma x r != 0``.
  4. Multi-CCT (3000K / 4000K / 5000K) von Kries projective albedo cross-determinant
     cancellation ``I_AR*I_BB - I_AB*I_BR == e_R*e_B*g_A*g_B*(r_AR*r_BB - r_AB*r_BR)`` and
     3-stratum ANOVA Fisher-precision SOS boost (``CONJ-AUTO-152``, ``CONJ-AUTO-154``).
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload

MULTICCT_TEMPERATURES_K: tuple[int, ...] = (3000, 4000, 5000)


def _cayley_rot_vec(v: tuple[float, float, float], w: tuple[float, float, float], dt: float) -> tuple[float, float, float]:
    """Exact orthogonal Cayley rotation of vector ``v`` around angular velocity ``w`` by ``dt``."""
    wx, wy, wz = 0.5 * dt * w[0], 0.5 * dt * w[1], 0.5 * dt * w[2]
    vx, vy, vz = v
    # R(w) v = v + (2 / (1 + ||w||^2)) * (w x v + w x (w x v))
    wn2 = wx * wx + wy * wy + wz * wz
    scale = 2.0 / (1.0 + wn2)
    cx = wy * vz - wz * vy
    cy = wz * vx - wx * vz
    cz = wx * vy - wy * vx
    ccx = wy * cz - wz * cy
    ccy = wz * cx - wx * cz
    ccz = wx * cy - wy * cx
    return (vx + scale * (cx + ccx), vy + scale * (cy + ccy), vz + scale * (cz + ccz))


def scalar_se3_lie_poisson_helicity_step(
    L_batch: np.ndarray,
    Gamma_batch: np.ndarray,
    inv_I: Sequence[float] = (1.0, 0.5, 0.25),
    r_vec: Sequence[float] = (0.35, -0.20, 0.45),
    dt: float = 0.02,
    *,
    corrupt_torque_sign: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Pure-Python scalar float64 reference step on ``se(3)*`` preserving ``||Gamma||^2`` & ``L . Gamma``."""
    l_arr = np.asarray(L_batch, dtype=np.float64)
    g_arr = np.asarray(Gamma_batch, dtype=np.float64)
    n = int(l_arr.shape[0])
    i0, i1, i2 = float(inv_I[0]), float(inv_I[1]), float(inv_I[2])
    rx, ry, rz = float(r_vec[0]), float(r_vec[1]), float(r_vec[2])
    t_sgn = -1.0 if corrupt_torque_sign else 1.0
    h = float(dt)

    l_out = np.empty((n, 3), dtype=np.float64)
    g_out = np.empty((n, 3), dtype=np.float64)
    for idx in range(n):
        lx, ly, lz = float(l_arr[idx, 0]), float(l_arr[idx, 1]), float(l_arr[idx, 2])
        gx, gy, gz = float(g_arr[idx, 0]), float(g_arr[idx, 1]), float(g_arr[idx, 2])

        # Stage 1: half torque kick L += (h/2) * (Gamma x r) — strictly perpendicular to Gamma!
        tx = t_sgn * (gy * rz - gz * ry)
        ty = t_sgn * (gz * rx - gx * rz)
        tz = t_sgn * (gx * ry - gy * rx)
        lx += 0.5 * h * tx
        ly += 0.5 * h * ty
        lz += 0.5 * h * tz

        # Stage 2: exact orthogonal SO(3) Cayley rotation using body angular velocity Omega = I^{-1} L.
        # In body frame, dL/dt = -Omega x L and dGamma/dt = -Omega x Gamma (same rotation R(-Omega*h)).
        ox, oy, oz = -(i0 * lx), -(i1 * ly), -(i2 * lz)
        # Midpoint angular-velocity estimate improves energy fidelity while preserving orthogonality.
        lx_m, ly_m, lz_m = _cayley_rot_vec((lx, ly, lz), (ox, oy, oz), 0.5 * h)
        omx, omy, omz = -(i0 * lx_m), -(i1 * ly_m), -(i2 * lz_m)
        lx, ly, lz = _cayley_rot_vec((lx, ly, lz), (omx, omy, omz), h)
        gx, gy, gz = _cayley_rot_vec((gx, gy, gz), (omx, omy, omz), h)

        # Stage 3: half torque kick L += (h/2) * (Gamma_new x r) — preserves L . Gamma identically!
        tx2 = t_sgn * (gy * rz - gz * ry)
        ty2 = t_sgn * (gz * rx - gx * rz)
        tz2 = t_sgn * (gx * ry - gy * rx)
        l_out[idx, 0] = lx + 0.5 * h * tx2
        l_out[idx, 1] = ly + 0.5 * h * ty2
        l_out[idx, 2] = lz + 0.5 * h * tz2
        g_out[idx, 0] = gx
        g_out[idx, 1] = gy
        g_out[idx, 2] = gz
    return l_out, g_out


def vectorized_se3_lie_poisson_helicity_step(
    L_batch: np.ndarray,
    Gamma_batch: np.ndarray,
    inv_I: Sequence[float] = (1.0, 0.5, 0.25),
    r_vec: Sequence[float] = (0.35, -0.20, 0.45),
    dt: float = 0.02,
    *,
    corrupt_torque_sign: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Vectorized float64 ``S1`` leaf step on ``se(3)*`` matching scalar Cayley-Strang splitting."""
    l0 = np.asarray(L_batch, dtype=np.float64)
    g0 = np.asarray(Gamma_batch, dtype=np.float64)
    inv_i = np.asarray(inv_I, dtype=np.float64).reshape(1, 3)
    rv = np.asarray(r_vec, dtype=np.float64).reshape(1, 3)
    h = float(dt)
    t_sgn = -1.0 if corrupt_torque_sign else 1.0

    def _cayley_batch(v: np.ndarray, w: np.ndarray, step: float) -> np.ndarray:
        wh = (0.5 * step) * w
        wn2 = np.sum(wh * wh, axis=1, keepdims=True)
        sc = 2.0 / (1.0 + wn2)
        c1 = np.cross(wh, v)
        c2 = np.cross(wh, c1)
        return v + sc * (c1 + c2)

    # Stage 1: half kick along Gamma x r
    l_k = l0 + (0.5 * h * t_sgn) * np.cross(g0, rv)

    # Stage 2: exact shared orthogonal SO(3) Cayley midpoint step
    w0 = -(l_k * inv_i)
    l_mid = _cayley_batch(l_k, w0, 0.5 * h)
    wm = -(l_mid * inv_i)
    l_rot = _cayley_batch(l_k, wm, h)
    g_rot = _cayley_batch(g0, wm, h)

    # Stage 3: half kick along Gamma_rot x r
    l_out = l_rot + (0.5 * h * t_sgn) * np.cross(g_rot, rv)
    return l_out, g_rot


def refute_free_euler_norm_under_gravity_torque(
    *,
    L0: tuple[float, float, float] = (1.0, 2.0, 3.0),
    Gamma0: tuple[float, float, float] = (0.0, 0.0, 1.0),
    r_vec: tuple[float, float, float] = (1.0, 0.0, 0.0),
    inv_I: tuple[float, float, float] = (1.0, 0.5, 0.25),
    steps: int = 80,
    dt: float = 0.02,
) -> dict[str, Any]:
    """Refute free-Euler ``||L||^2`` conservation under ``Gamma x r != 0`` while confirming helicity."""
    l_vec = np.asarray([L0], dtype=np.float64)
    g_vec = np.asarray([Gamma0], dtype=np.float64)
    torque0 = np.cross(g_vec[0], np.asarray(r_vec, dtype=np.float64))
    d_norm_sq_dt_0 = float(2.0 * np.dot(l_vec[0], torque0))

    norm_l0 = float(np.dot(l_vec[0], l_vec[0]))
    norm_g0 = float(np.dot(g_vec[0], g_vec[0]))
    hel0 = float(np.dot(l_vec[0], g_vec[0]))

    max_l_norm_drift = 0.0
    max_g_norm_drift = 0.0
    max_hel_drift = 0.0
    max_cb_err = 0.0

    l_cur, g_cur = l_vec.copy(), g_vec.copy()
    for _ in range(int(steps)):
        l_cur, g_cur = vectorized_se3_lie_poisson_helicity_step(l_cur, g_cur, inv_I=inv_I, r_vec=r_vec, dt=dt)
        nl = float(np.dot(l_cur[0], l_cur[0]))
        ng = float(np.dot(g_cur[0], g_cur[0]))
        hel = float(np.dot(l_cur[0], g_cur[0]))
        cr = np.cross(l_cur[0], g_cur[0])
        cb_lhs = nl * ng - hel * hel
        cb_rhs = float(np.dot(cr, cr))
        max_l_norm_drift = max(max_l_norm_drift, abs(nl - norm_l0))
        max_g_norm_drift = max(max_g_norm_drift, abs(ng - norm_g0))
        max_hel_drift = max(max_hel_drift, abs(hel - hel0))
        max_cb_err = max(max_cb_err, abs(cb_lhs - cb_rhs))

    refuted = bool(abs(d_norm_sq_dt_0) > 1e-6 and max_l_norm_drift > 0.5)
    casimirs_ok = bool(max_g_norm_drift < 1e-12 and max_hel_drift < 1e-12 and max_cb_err < 1e-12)
    return {
        "ok": bool(refuted and casimirs_ok),
        "scar_id": "SCAR-FREE-EULER-L-NORM-UNDER-GRAVITY-TORQUE-V250",
        "volume_id": "VOL-II_FAILURES",
        "free_euler_norm_refuted": refuted,
        "initial_d_norm_l_sq_dt": round(d_norm_sq_dt_0, 6),
        "max_l_norm_sq_drift": round(max_l_norm_drift, 6),
        "max_gamma_norm_sq_drift": float(f"{max_g_norm_drift:.3e}"),
        "max_helicity_drift": float(f"{max_hel_drift:.3e}"),
        "max_cauchy_binet_err": float(f"{max_cb_err:.3e}"),
        "witness": {
            "L0": list(L0),
            "Gamma0": list(Gamma0),
            "r_vec": list(r_vec),
            "torque0": [round(float(x), 6) for x in torque0.tolist()],
            "d_norm_l_sq_dt_0": round(d_norm_sq_dt_0, 6),
            "steps_integrated": int(steps),
            "dt": float(dt),
        },
        "helicity_casimir_conserved": casimirs_ok,
    }


def evaluate_multicct_von_kries_cross_ratio(
    *,
    rho_patch_a: tuple[float, float] = (0.72, 0.24),
    rho_patch_b: tuple[float, float] = (0.36, 0.48),
    geometry_factors: tuple[float, float] = (0.85, 1.15),
    illuminant_gains_by_cct: Mapping[int, tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Verify 3000K/4000K/5000K von Kries projective cross-ratio & 3-stratum Fisher ANOVA boost."""
    gains = dict(
        illuminant_gains_by_cct
        or {
            3000: (1.32, 0.68),  # warm tungsten-LED
            4000: (1.00, 1.00),  # neutral reference
            5000: (0.82, 1.28),  # cool daylight-LED
        }
    )
    r_ar, r_ab = float(rho_patch_a[0]), float(rho_patch_a[1])
    r_br, r_bb = float(rho_patch_b[0]), float(rho_patch_b[1])
    g_a, g_b = float(geometry_factors[0]), float(geometry_factors[1])
    true_ratio = (r_ar * r_bb) / (r_ab * r_br)

    # Matched-albedo proportionality (zero-locus witness where I_AR*I_BB - I_AB*I_BR == 0).
    r_br_zero = r_ar
    r_bb_zero = r_ab

    max_ratio_err = 0.0
    max_det_zero_err = 0.0
    per_cct: dict[str, dict[str, float]] = {}
    red_blue_slopes: list[float] = []
    for cct in sorted(gains.keys()):
        e_r, e_b = float(gains[cct][0]), float(gains[cct][1])
        i_ar, i_ab = e_r * g_a * r_ar, e_b * g_a * r_ab
        i_br, i_bb = e_r * g_b * r_br, e_b * g_b * r_bb
        obs_ratio = (i_ar * i_bb) / (i_ab * i_br)
        max_ratio_err = max(max_ratio_err, abs(obs_ratio - true_ratio))

        # Proportional patch pair gives exact zero cross-determinant at every CCT!
        iz_ar, iz_ab = e_r * g_a * r_ar, e_b * g_a * r_ab
        iz_br, iz_bb = e_r * g_b * r_br_zero, e_b * g_b * r_bb_zero
        det_zero = iz_ar * iz_bb - iz_ab * iz_br
        max_det_zero_err = max(max_det_zero_err, abs(det_zero))
        slope = e_r / e_b
        red_blue_slopes.append(slope)
        per_cct[f"{cct}K"] = {
            "e_R": round(e_r, 4),
            "e_B": round(e_b, 4),
            "cross_ratio_obs": round(obs_ratio, 8),
            "zero_locus_det_err": float(f"{abs(det_zero):.3e}"),
            "rb_gain_ratio": round(slope, 6),
        }

    # 3-stratum Multi-CCT ANOVA Fisher-precision SOS (CONJ-AUTO-154):
    # 3*(s1^2 + s2^2 + s3^2) - (s1 + s2 + s3)^2 == (s1-s2)^2 + (s1-s3)^2 + (s2-s3)^2 >= 0
    s1, s2, s3 = red_blue_slopes[0], red_blue_slopes[1], red_blue_slopes[2]
    anova_lhs = 3.0 * (s1 * s1 + s2 * s2 + s3 * s3) - (s1 + s2 + s3) ** 2
    anova_rhs = (s1 - s2) ** 2 + (s1 - s3) ** 2 + (s2 - s3) ** 2
    anova_err = abs(anova_lhs - anova_rhs)
    fisher_boost_ratio = (anova_rhs / 3.0) / max(1e-12, 0.01)  # vs single-CCT nominal 0.1^2 variance floor

    ok = bool(
        len(red_blue_slopes) == 3
        and max_ratio_err < 1e-12
        and max_det_zero_err < 1e-12
        and anova_err < 1e-12
        and anova_rhs > 0.5
    )
    return {
        "ok": ok,
        "ccts_evaluated_k": sorted(int(k) for k in gains.keys()),
        "true_albedo_cross_ratio": round(true_ratio, 8),
        "max_cross_ratio_err": float(f"{max_ratio_err:.3e}"),
        "max_zero_locus_det_err": float(f"{max_det_zero_err:.3e}"),
        "anova_sos_lhs": round(anova_lhs, 8),
        "anova_sos_rhs": round(anova_rhs, 8),
        "anova_sos_err": float(f"{anova_err:.3e}"),
        "between_cct_fisher_precision_boost_ratio": round(fisher_boost_ratio, 4),
        "per_cct": per_cct,
    }


def verify_se3_and_multicct_suite(*, num_states: int = 256, seed: int = 250) -> dict[str, Any]:
    """Run integrated Pillar-2a verification for LOBE_2 <-> LOBE_3 welding."""
    rng = np.random.default_rng(int(seed))
    l_batch = rng.standard_normal((int(num_states), 3))
    g_batch = rng.standard_normal((int(num_states), 3))
    g_batch /= np.linalg.norm(g_batch, axis=1, keepdims=True)
    l_sc, g_sc = scalar_se3_lie_poisson_helicity_step(l_batch, g_batch)
    l_vc, g_vc = vectorized_se3_lie_poisson_helicity_step(l_batch, g_batch)
    max_step_err = float(max(np.max(np.abs(l_sc - l_vc)), np.max(np.abs(g_sc - g_vc))))
    scar = refute_free_euler_norm_under_gravity_torque()
    cct = evaluate_multicct_von_kries_cross_ratio()
    ok = bool(max_step_err < 1e-12 and scar["ok"] and cct["ok"])
    out = {
        "ok": ok,
        "se3_helicity_and_multicct_chromatic_verified": ok,
        "max_scalar_vec_step_err": float(f"{max_step_err:.3e}"),
        "free_euler_scar": scar,
        "multicct_radiometry": cct,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "MULTICCT_TEMPERATURES_K",
    "evaluate_multicct_von_kries_cross_ratio",
    "refute_free_euler_norm_under_gravity_torque",
    "scalar_se3_lie_poisson_helicity_step",
    "vectorized_se3_lie_poisson_helicity_step",
    "verify_se3_and_multicct_suite",
]

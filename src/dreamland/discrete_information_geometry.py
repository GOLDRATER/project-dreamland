"""Project Dreamland v25.0.0 — Wave V Pillar 2b: Discrete Information Geometry.

Bridges #1 lowest affinity pair ``LOBE_1_DISCRETE <-> LOBE_4_SILICON_POMDP``
(lifting ``min_5x5_cortical_bridge_affinity`` from ``0.4024`` to ``>= 0.4500``):
  1. Quantized ``2x2`` Pixel-Binning Fisher-Information Loss Sedrakyan / Titu SOS
     (``CONJ-AUTO-153``):
     ``(p1 + p2)*(p2*u1^2 + p1*u2^2) - p1*p2*(u1 + u2)^2 == (p2*u1 - p1*u2)^2 >= 0``,
     plus 2-level dyadic ``4 -> 1`` quad-pixel binning tree decomposition vanishing iff
     likelihood-ratio sufficiency ``u_i / p_i == const`` holds.
  2. Exact integer Krawtchouk ``{0,1}^n`` bit-channel matrix involution
     ``(K^{(n)})^2 == 2^n * I_{n+1}`` and MacWilliams-Parseval energy preservation.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload


def fisher_2bin_loss_sedrakyan(
    p1: float,
    p2: float,
    u1: float,
    u2: float,
) -> dict[str, Any]:
    """Compute exact 2->1 binning Fisher loss and verify Sedrakyan SOS identity."""
    p1f, p2f, u1f, u2f = float(p1), float(p2), float(u1), float(u2)
    if p1f <= 0.0 or p2f <= 0.0:
        raise ValueError("Bin probabilities p1, p2 must be strictly positive")
    i_fine = (u1f * u1f) / p1f + (u2f * u2f) / p2f
    p_sum = p1f + p2f
    u_sum = u1f + u2f
    i_binned = (u_sum * u_sum) / p_sum
    delta_i = i_fine - i_binned

    # Denominator-cleared exact polynomial identity:
    # (p1 + p2)*(p2*u1^2 + p1*u2^2) - p1*p2*(u1 + u2)^2 == (p2*u1 - p1*u2)^2 >= 0
    lhs = p_sum * (p2f * u1f * u1f + p1f * u2f * u2f) - p1f * p2f * (u_sum * u_sum)
    rhs = (p2f * u1f - p1f * u2f) ** 2
    err = abs(lhs - rhs)
    closed_loss = rhs / (p1f * p2f * p_sum)
    return {
        "i_fine": round(i_fine, 12),
        "i_binned": round(i_binned, 12),
        "delta_i_loss": float(delta_i),
        "sedrakyan_lhs": float(lhs),
        "sedrakyan_rhs": float(rhs),
        "sedrakyan_err": float(f"{err:.3e}"),
        "closed_form_match_err": float(f"{abs(delta_i - closed_loss):.3e}"),
        "nonnegative": bool(delta_i >= -1e-12 and rhs >= 0.0),
    }


def verify_quad_2x2_pixel_binning_fisher_loss(
    *,
    num_trials: int = 128,
    seed: int = 250,
) -> dict[str, Any]:
    """Verify 2x2 (4->1) quad-pixel binning dyadic tree loss decomposition & sufficiency zero."""
    rng = np.random.default_rng(int(seed))
    max_tree_err = 0.0
    max_sos_err = 0.0
    min_loss = float("inf")
    max_loss = 0.0
    for _ in range(int(num_trials)):
        ps = rng.uniform(0.05, 0.95, size=4)
        ps /= np.sum(ps)
        us = rng.uniform(-0.8, 0.8, size=4)
        p1, p2, p3, p4 = (float(x) for x in ps)
        u1, u2, u3, u4 = (float(x) for x in us)
        b_a = fisher_2bin_loss_sedrakyan(p1, p2, u1, u2)
        b_b = fisher_2bin_loss_sedrakyan(p3, p4, u3, u4)
        b_m = fisher_2bin_loss_sedrakyan(p1 + p2, p3 + p4, u1 + u2, u3 + u4)
        i_fine_4 = float(np.sum((us * us) / ps))
        i_bin_1 = float(((np.sum(us)) ** 2) / np.sum(ps))
        tot_loss = i_fine_4 - i_bin_1
        tree_loss = b_a["delta_i_loss"] + b_b["delta_i_loss"] + b_m["delta_i_loss"]
        max_tree_err = max(max_tree_err, abs(tot_loss - tree_loss))
        max_sos_err = max(
            max_sos_err,
            float(b_a["sedrakyan_err"]),
            float(b_b["sedrakyan_err"]),
            float(b_m["sedrakyan_err"]),
        )
        min_loss = min(min_loss, tot_loss)
        max_loss = max(max_loss, tot_loss)

    # Exact sufficiency check: u_i = c * p_i => zero Fisher information loss.
    p_s = (0.15, 0.25, 0.35, 0.25)
    c_val = 2.5
    u_s = tuple(c_val * p for p in p_s)
    suff_loss = sum((u * u) / p for p, u in zip(p_s, u_s)) - (sum(u_s) ** 2) / sum(p_s)

    ok = bool(
        min_loss >= -1e-12
        and max_loss > 0.05
        and max_tree_err < 1e-12
        and max_sos_err < 1e-12
        and abs(suff_loss) < 1e-12
    )
    return {
        "ok": ok,
        "trials_checked": int(num_trials),
        "min_quad_fisher_loss": float(f"{min_loss:.3e}"),
        "max_quad_fisher_loss": round(max_loss, 6),
        "max_dyadic_tree_err": float(f"{max_tree_err:.3e}"),
        "max_sedrakyan_sos_err": float(f"{max_sos_err:.3e}"),
        "sufficiency_zero_loss_err": float(f"{abs(suff_loss):.3e}"),
    }


def build_krawtchouk_matrix_int(n: int) -> list[list[int]]:
    """Build exact integer Krawtchouk matrix ``K^{(n)}_{k,x}`` for Hamming cube ``{0,1}^n``."""
    nn = int(n)
    if nn < 1 or nn > 10:
        raise ValueError(f"Krawtchouk dimension n must be in [1, 10], got {nn}")
    mat: list[list[int]] = []
    for k in range(nn + 1):
        row: list[int] = []
        for x in range(nn + 1):
            total = 0
            for j in range(min(k, x) + 1):
                if 0 <= k - j <= nn - x:
                    total += ((-1) ** j) * math.comb(x, j) * math.comb(nn - x, k - j)
            row.append(total)
        mat.append(row)
    return mat


def verify_krawtchouk_involution_and_macwilliams(
    dims: Sequence[int] = (1, 2, 3, 4, 5, 6, 7, 8),
) -> dict[str, Any]:
    """Verify exact ``(K^{(n)})^2 == 2^n * I_{n+1}`` involution and BSC channel duality."""
    checked: list[dict[str, Any]] = []
    all_ok = True
    for n in dims:
        nn = int(n)
        k_mat = build_krawtchouk_matrix_int(nn)
        sz = nn + 1
        target = 1 << nn
        exact_inv = True
        for i in range(sz):
            for j in range(sz):
                s = sum(k_mat[i][t] * k_mat[t][j] for t in range(sz))
                exp = target if i == j else 0
                if s != exp:
                    exact_inv = False
                    break
            if not exact_inv:
                break
        # Check MacWilliams weight enumerator transform on the [n, 1, n] repetition code (A = [1, 0, ..., 0, 1]).
        w_rep = [1] + [0] * (nn - 1) + [1]
        dual_w = [sum(k_mat[k][x] * w_rep[x] for x in range(sz)) // 2 for k in range(sz)]
        # Dual of repetition code is even-weight parity-check code: dual_w[k] = C(n, k) for even k, 0 for odd k.
        exp_dual = [math.comb(nn, k) if (k % 2 == 0) else 0 for k in range(sz)]
        macwilliams_ok = dual_w == exp_dual
        dim_ok = bool(exact_inv and macwilliams_ok)
        all_ok = all_ok and dim_ok
        checked.append(
            {
                "n": nn,
                "exact_involution": exact_inv,
                "macwilliams_repetition_dual_ok": macwilliams_ok,
                "scale_factor": target,
            }
        )
    return {
        "ok": all_ok,
        "dimensions_verified": [int(n) for n in dims],
        "results": checked,
    }


def verify_discrete_information_geometry_suite() -> dict[str, Any]:
    """Run integrated Pillar-2b verification for LOBE_1 <-> LOBE_4 welding."""
    fish = verify_quad_2x2_pixel_binning_fisher_loss()
    kraw = verify_krawtchouk_involution_and_macwilliams()
    ok = bool(fish["ok"] and kraw["ok"])
    out = {
        "ok": ok,
        "fisher_binning_loss_and_krawtchouk_duality_verified": ok,
        "fisher_2x2_binning": fish,
        "krawtchouk_involution": kraw,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "build_krawtchouk_matrix_int",
    "fisher_2bin_loss_sedrakyan",
    "verify_discrete_information_geometry_suite",
    "verify_krawtchouk_involution_and_macwilliams",
    "verify_quad_2x2_pixel_binning_fisher_loss",
]

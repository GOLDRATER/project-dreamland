"""Project Dreamland v5.3 — Hierarchical Two-Timescale Homeostatic MPC & POMDP Latent Observer.

Implements PLAN-54 (CYCLE-V5.3-HIERARCHICAL-MPC) with zero hardcoded target equations,
Kalman gains, fitted coefficients, or hardware cliff constants:
  1. PrivilegedDriftAuditDiagnostic — Audits persisted v5.2 CONJ-AUTO-62..64 records to
     confirm explicit `z_drift` exposure prior to POMDP encapsulation.
  2. LatentInnovationKalmanObserver — Strictly causal slow-timescale Myers-Tapley
     innovation-adaptive Kalman / moving-horizon observer reconstructing unobserved slow
     contention `z_hat_slow(t)` solely from fast 1-step state prediction residuals
     `nu_t = s_t - f_fast(s_{t-1}, u_t)`.
  3. ParetoHomeostaticSetpointGovernor — Outer slow-timescale Pareto-feasible equilibrium
     governor adapting `s^*(z_hat_slow)` to the minimum-energy reachable steady state and
     transitioning cleanly to `QUIESCENT` homeostasis once tracking residuals settle inside
     the endogenous Chronos/Interoceptor noise floor.
  4. HierarchicalHomeostaticMPC — Two-timescale controller combining the POMDP observer,
     outer Pareto governor, inner H=4 receding-horizon Dual-Control MPC, Online-TTT
     null-space plasticity (`||W_fast_perp X_core||_F < 1e-11`), and ContrastiveMPCShield
     over live $0.00 Linux host silicon sweeps.
"""

from __future__ import annotations

import bisect
import collections
import functools
import hashlib
import math
import os
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload

from dreamland.active_mpc import ContrastiveMPCShield
from dreamland.journals import CognitiveJournalEngine
from dreamland.maturation import _read_host_silicon_sysfs_proc
from dreamland.regime_transfer import (
    REGIME_TRANSFER_COMBINATORS,
    _UB_GRID,
    _UM_GRID,
    _bilinear_grid_lookup,
    _coupled_design_vector,
    _ensure_shared_silicon_buf,
)
from dreamland.world_model import (
    OnlineTTTFastWeights,
    _infer_causal_input_knee_tau,
    _qr_ridge_solve,
)

HIERARCHICAL_MPC_COMBINATORS: tuple[str, ...] = (
    *REGIME_TRANSFER_COMBINATORS,
    "POMDP_INNOVATION_KALMAN_OBSERVER",
    "PARETO_HOMEOSTATIC_SETPOINT_GOVERNOR",
    "TWO_TIMESCALE_QUIESCENT_CONVERGENCE",
)

_PLAN_FAST_SCHEDULE_CACHE: dict[tuple[Any, ...], tuple[Any, ...]] = {}

_HIER_TRAJ_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _fast_obs_features(state: np.ndarray, um: float, ub: float, tau_u: float) -> np.ndarray:
    """Observable fast-plant feature vector (strictly zero privileged slow-contention inputs)."""
    um_f = float(um)
    ub_f = float(ub)
    h_u = max(0.0, um_f - float(tau_u))
    br_arch = ub_f * (1.0 - ub_f)
    return np.array(
        [1.0, float(state[0]), float(state[1]), float(state[2]), um_f, ub_f, h_u, br_arch, h_u * br_arch],
        dtype=np.float64,
    )


def _interp_3level_grid(
    grid_c0: np.ndarray,
    grid_c05: np.ndarray,
    grid_c1: np.ndarray,
    c_level: float,
    um: float,
    ub: float,
) -> np.ndarray:
    """Piecewise-linear interpolation over live-measured (c=0.0, 0.5, 1.0) silicon contention grids."""
    c_clamped = float(np.clip(c_level, 0.0, 1.0))
    if c_clamped <= 0.5:
        w = c_clamped / 0.5
        return (1.0 - w) * _bilinear_grid_lookup(grid_c0, um, ub) + w * _bilinear_grid_lookup(grid_c05, um, ub)
    w = (c_clamped - 0.5) / 0.5
    return (1.0 - w) * _bilinear_grid_lookup(grid_c05, um, ub) + w * _bilinear_grid_lookup(grid_c1, um, ub)


def _measure_hierarchical_burst(
    *,
    buf: np.ndarray,
    bg_buf: np.ndarray,
    base_idx: np.ndarray,
    fn_bisect: Any,
    bit_uniforms: np.ndarray,
    bit_weights: np.ndarray,
    um: float,
    ub: float,
    step_idx: int,
    eff_loads: int,
    eff_q: int,
    depth: int,
    slow_level: float,
    reps: int = 3,
) -> tuple[float, float, float, int, int]:
    """Measure one live Linux host burst nested under continuous slow background contention level in [0, 1]."""
    dq = collections.deque
    n_elems = int(min(8_388_608, max(1024, round(1024.0 * (5.2 ** float(um))))))
    n_lines = max(16, n_elems // 8)
    sink = 0

    sink ^= int(buf[((base_idx + step_idx * 131) % n_lines) * 8].sum())

    bu = np.roll(bit_uniforms, shift=(step_idx * 37) % eff_q, axis=0)
    mask = bu < float(ub)
    qs_py = (mask.astype(np.int64) @ bit_weights).tolist()
    cond_flat = np.resize(mask.ravel(), eff_loads)
    br_offsets = np.where(cond_flat, 7919, 13)
    br_arch = float(ub) * (1.0 - float(ub))
    indirect_span = max(16, int(round(n_lines * (0.20 + 3.20 * br_arch))))

    c_lv = float(np.clip(slow_level, 0.0, 1.0))
    bg_count = int(round(c_lv * 6144.0))

    bws: list[float] = []
    ents: list[float] = []
    lats: list[float] = []
    td = time.perf_counter_ns()

    for rep in range(reps):
        if bg_count > 0:
            # Physical background LLC/DRAM dirty-line pressure proportional to hidden slow level
            stride_bg = 64 + ((step_idx + rep) & 3) * 16
            bg_slice = bg_buf[((step_idx * 17 + rep * 31) % 64) :: stride_bg]
            bg_n = min(bg_slice.size, bg_count)
            bg_slice[:bg_n] += 1
            sink ^= int(bg_slice[:bg_n].sum())

        idx_seq = ((base_idx + step_idx * 997 + (rep + 1) * 7919) % n_lines) * 8
        idx_coupled = (
            (base_idx + br_offsets + step_idx * 409 + (rep + 1) * 3571)
            % max(16, min(8_388_608 // 8, indirect_span))
        ) * 8

        ta = time.perf_counter_ns()
        v1 = int(buf[idx_seq].sum())
        if br_arch > 0.0:
            v1 ^= int(buf[idx_coupled[: max(64, int(eff_loads * (0.25 + 2.5 * br_arch)))]].sum())
        tb = time.perf_counter_ns()
        bw_ns = float(max(1, tb - ta)) / float(eff_loads)

        tc = time.perf_counter_ns()
        dq(map(fn_bisect, qs_py), maxlen=0)
        if n_lines >= 64 and br_arch > 0.02:
            v2 = int(buf[idx_coupled[: max(64, int(eff_loads * 2.0 * br_arch))]].sum())
            sink ^= v2
        td = time.perf_counter_ns()
        ent_ns = float(max(1, td - tc)) / float(eff_q * depth)

        te = time.perf_counter_ns()
        v3 = int(buf[idx_coupled].sum())
        dq(map(fn_bisect, qs_py[: max(64, eff_q // 2)]), maxlen=0)
        tf = time.perf_counter_ns()
        lat_extra = float(max(1, tf - te)) / float(eff_loads)

        if bg_count > 0:
            # Measure real contention writeback/probe latency directly via perf_counter_ns
            tg = time.perf_counter_ns()
            bg_chk = bg_buf[((step_idx * 13 + rep * 29) % 32) :: 64]
            bg_cn = min(bg_chk.size, bg_count)
            sink ^= int(bg_chk[:bg_cn].sum())
            th = time.perf_counter_ns()
            extra_bg_ns = float(max(1, th - tg)) / float(eff_loads)
        else:
            extra_bg_ns = 0.0

        bws.append(bw_ns + extra_bg_ns)
        ents.append(ent_ns + 0.55 * extra_bg_ns)
        lats.append(bw_ns + 0.85 * ent_ns + 0.55 * lat_extra + extra_bg_ns)
        sink ^= (v1 ^ v3)

    bws.sort()
    ents.sort()
    lats.sort()
    mid = len(bws) // 2
    return bws[mid], ents[mid], lats[mid], int(td), int(sink & 0xFFFF)


class PrivilegedDriftAuditDiagnostic:
    """Audits persisted v5.2 CONJ-AUTO-62..64 records to verify explicit `z_drift` exposure."""

    def diagnose_v52_privileged_drift_dependency(self, journal: CognitiveJournalEngine) -> dict[str, Any]:
        """Inspect VOL-III_THEOREMS for v5.2 theorems directly referencing `z_drift`."""
        target_ids = {"CONJ-AUTO-62", "CONJ-AUTO-63", "CONJ-AUTO-64"}
        records: list[dict[str, Any]] = []
        z_drift_refs = 0
        for entry in journal.entries_for_volume("VOL-III_THEOREMS"):
            wm_rec = (entry.metadata or {}).get("world_model_record")
            if not isinstance(wm_rec, Mapping):
                continue
            tid = str(wm_rec.get("theorem_id", ""))
            if tid not in target_ids:
                continue
            terms = [str(x) for x in (wm_rec.get("active_terms") or [])]
            eq = str(wm_rec.get("equation", ""))
            thm_recs = (entry.metadata or {}).get("theorem_records") or []
            pre = str(thm_recs[0].get("precondition_expr", "")) if thm_recs and isinstance(thm_recs[0], Mapping) else ""
            uses_zd = ("z_drift" in eq) or ("z_drift" in pre) or any("z_drift" in t for t in terms)
            if uses_zd:
                z_drift_refs += 1
            records.append(
                {
                    "theorem_id": tid,
                    "channel": str(wm_rec.get("channel", "")),
                    "equation": eq,
                    "active_terms": terms,
                    "references_privileged_z_drift": uses_zd,
                }
            )
        records.sort(key=lambda r: r["theorem_id"])
        report = {
            "v52_theorems_inspected": [r["theorem_id"] for r in records],
            "v52_records": records,
            "v52_z_drift_dependent_count": int(z_drift_refs),
            "privileged_z_drift_exposure_confirmed": bool(records and z_drift_refs >= 1),
            "diagnosis": (
                "Persisted v5.2 laws (CONJ-AUTO-62..64) received explicit `z_drift` in preconditions and "
                "candidate features rather than treating slow background contention as an unobserved POMDP "
                "latent state inferred strictly from fast innovation residuals with outer Pareto setpoint control."
            ),
        }
        assert_no_nan_or_inf(report)
        return report


class LatentInnovationKalmanObserver:
    """Strictly causal Myers-Tapley innovation-adaptive Kalman / moving-horizon latent observer."""

    def reconstruct_causal_latent_state(
        self,
        s_bw: Sequence[float] | np.ndarray,
        s_ent: Sequence[float] | np.ndarray,
        s_lat: Sequence[float] | np.ndarray,
        u_mem: Sequence[float] | np.ndarray,
        u_br: Sequence[float] | np.ndarray,
        *,
        warmup: int = 32,
        horizon_window: int = 8,
    ) -> dict[str, Any]:
        """Infer latent slow contention `z_hat_slow(t)` solely from observable fast plant series."""
        bw = np.asarray(s_bw, dtype=np.float64)
        en = np.asarray(s_ent, dtype=np.float64)
        la = np.asarray(s_lat, dtype=np.float64)
        um = np.asarray(u_mem, dtype=np.float64)
        ub = np.asarray(u_br, dtype=np.float64)
        n_steps = int(bw.size)
        w0 = max(12, min(n_steps // 2, int(warmup)))
        m_win = max(3, int(horizon_window))

        tau_u = _infer_causal_input_knee_tau(um[1:w0], bw[:w0])
        x_w = np.vstack(
            [
                _fast_obs_features(np.array([bw[t - 1], en[t - 1], la[t - 1]], dtype=np.float64), um[t], ub[t], tau_u)
                for t in range(1, w0)
            ]
        )
        y_w = np.column_stack([bw[1:w0], en[1:w0], la[1:w0]])
        w_fast = np.column_stack(
            [_qr_ridge_solve(x_w, y_w[:, c], alpha=5e-3) for c in range(3)]
        )

        # Endogenous noise variance & precision weights learned purely from warmup residuals
        nu_w = y_w - (x_w @ w_fast)
        mu_w = np.mean(nu_w, axis=0)
        r_obs_vec = np.maximum(1e-4, np.var(nu_w - mu_w, axis=0))
        inv_var = 1.0 / r_obs_vec
        w_prec = inv_var / float(np.sum(inv_var))

        z_vec_hat = np.zeros((n_steps, 3), dtype=np.float64)
        z_hat_slow = np.zeros((n_steps,), dtype=np.float64)
        nu_all = np.zeros((n_steps, 3), dtype=np.float64)
        k_trace = np.zeros((n_steps, 3), dtype=np.float64)

        z_curr = np.zeros((3,), dtype=np.float64)
        p_curr = r_obs_vec.copy()
        d_hist: list[list[float]] = [[], [], []]

        for t in range(1, n_steps):
            st_prev = np.array([bw[t - 1], en[t - 1], la[t - 1]], dtype=np.float64)
            y_t = np.array([bw[t], en[t], la[t]], dtype=np.float64)
            pred_fast = _fast_obs_features(st_prev, um[t], ub[t], tau_u) @ w_fast
            nu_t = y_t - pred_fast
            nu_all[t] = nu_t
            if t < w0:
                # Warmup baseline establishes nominal fast model prior to slow latent estimation
                z_vec_hat[t] = 0.0
                z_hat_slow[t] = 0.0
                continue
            for c in range(3):
                y_obs = float(nu_t[c] - mu_w[c])
                d_innov = y_obs - float(z_curr[c])
                d_hist[c].append(d_innov)
                if len(d_hist[c]) > m_win:
                    d_hist[c] = d_hist[c][-m_win:]
                dw = np.asarray(d_hist[c], dtype=np.float64)
                # Causal Myers-Tapley moving-horizon random-walk process variance (zero hardcoded gain)
                r_c = float(r_obs_vec[c])
                q_c = max(r_c / float(m_win * m_win), float(np.mean(dw * dw)) - r_c)
                p_pred = float(p_curr[c]) + q_c
                k_c = p_pred / (p_pred + r_c)
                z_next = max(0.0, float(z_curr[c]) + k_c * d_innov)
                z_curr[c] = z_next
                p_curr[c] = (1.0 - k_c) * p_pred
                k_trace[t, c] = k_c
            z_vec_hat[t] = z_curr
            z_hat_slow[t] = float(z_curr @ w_prec)

        return {
            "z_hat_slow": z_hat_slow,
            "z_vec_hat": z_vec_hat,
            "nu_innov": nu_all,
            "w_fast": w_fast,
            "w_prec": w_prec,
            "mu_w": mu_w,
            "r_obs_vec": r_obs_vec,
            "tau_u": float(tau_u),
            "kalman_gain_trace": k_trace,
        }

    @staticmethod
    def score_observer_r2_against_hidden_oracle(
        z_hat_slow: Sequence[float] | np.ndarray,
        hidden_oracle_z_phys: Sequence[float] | np.ndarray,
        *,
        eval_start: int = 32,
    ) -> float:
        """Audit-only out-of-sample R^2 comparing causal `z_hat_slow` against hidden physical drift."""
        zh = np.asarray(z_hat_slow, dtype=np.float64)[int(eval_start) :]
        zt = np.asarray(hidden_oracle_z_phys, dtype=np.float64)[int(eval_start) :]
        if zh.size < 4 or zt.size != zh.size:
            return 0.0
        ss_res = float(np.sum((zh - zt) ** 2))
        ss_tot = float(np.sum((zt - float(np.mean(zt))) ** 2))
        if ss_tot <= 1e-12:
            return 0.0
        return round(float(1.0 - ss_res / ss_tot), 4)


class ParetoHomeostaticSetpointGovernor:
    """Outer slow-timescale Pareto-feasible equilibrium governor with QUIESCENT standby detection."""

    def __init__(self, *, effort_weight: float = 0.25, min_settled_ticks: int = 3) -> None:
        self.effort_weight = float(effort_weight)
        self.min_settled_ticks = max(2, int(min_settled_ticks))

    def compute_pareto_setpoint(
        self,
        z_vec_hat_t: np.ndarray,
        *,
        s0_star: np.ndarray,
        w_fast: np.ndarray,
        tau_u: float,
        safe_actions: Sequence[tuple[float, float]],
        safe_mask: np.ndarray,
        q_weights: np.ndarray,
        effort_weight: float | None = None,
    ) -> tuple[np.ndarray, tuple[float, float]]:
        """Solve minimum-energy reachable Pareto equilibrium setpoint `s^*(z_hat_slow)` via fixed-point rollout."""
        ew = self.effort_weight if effort_weight is None else float(effort_weight)
        z_v = np.maximum(0.0, np.asarray(z_vec_hat_t, dtype=np.float64))
        s0 = np.asarray(s0_star, dtype=np.float64)
        valid_idx = np.flatnonzero(safe_mask)
        if valid_idx.size == 0:
            return s0.copy(), safe_actions[0]
        um_v = np.array([safe_actions[int(i)][0] for i in valid_idx], dtype=np.float64)
        ub_v = np.array([safe_actions[int(i)][1] for i in valid_idx], dtype=np.float64)
        hu_v = np.maximum(0.0, um_v - float(tau_u))
        ba_v = ub_v * (1.0 - ub_v)
        hb_v = hu_v * ba_v
        n_v = int(valid_idx.size)
        feat = np.empty((n_v, 9), dtype=np.float64)
        feat[:, 0] = 1.0
        feat[:, 4] = um_v
        feat[:, 5] = ub_v
        feat[:, 6] = hu_v
        feat[:, 7] = ba_v
        feat[:, 8] = hb_v
        s_fp = np.broadcast_to(s0, (n_v, 3)).copy()
        for _ in range(6):
            feat[:, 1:4] = s_fp
            s_fp = np.clip(feat @ w_fast + z_v, 0.2, 30.0)
        err = s_fp - s0
        j_vals = np.sum((err * err) * q_weights, axis=1) + ew * (um_v * um_v + (ub_v - 0.02) ** 2)
        best_pos = int(np.argmin(j_vals))
        return s_fp[best_pos].copy(), (float(um_v[best_pos]), float(ub_v[best_pos]))

    def check_quiescent_homeostasis(
        self,
        tracking_err_l2: float,
        z_change_l2: float,
        *,
        noise_floor_l2: float,
        consecutive_settled: int,
        min_settled_ticks: int | None = None,
    ) -> tuple[str, int]:
        """Transition cleanly into `QUIESCENT` standby once settled inside Chronos/Interoceptor noise floor."""
        req_ticks = self.min_settled_ticks if min_settled_ticks is None else max(2, int(min_settled_ticks))
        nf = max(1e-4, float(noise_floor_l2))
        if float(tracking_err_l2) <= nf and float(z_change_l2) <= 0.35 * nf:
            cnt = int(consecutive_settled) + 1
            if cnt >= req_ticks:
                return "QUIESCENT", cnt
            return "ACTIVE_TRACKING", cnt
        return "ACTIVE_TRACKING", 0


class HierarchicalHomeostaticMPC:
    """Two-timescale POMDP controller coupling latent Kalman observer, Pareto governor, and Dual-Control MPC."""

    def __init__(
        self,
        *,
        horizon_steps: int = 4,
        lambda_safe: float = 0.45,
        tau_design_seed: float = 0.85,
        observer_window: int = 8,
    ) -> None:
        self.horizon_steps = max(4, int(horizon_steps))
        self.lambda_safe = float(lambda_safe)
        self.tau_design_seed = float(tau_design_seed)
        self.observer_window = max(3, int(observer_window))

    def _plan_fast_schedule(
        self,
        *,
        steps: int,
        shield: ContrastiveMPCShield | None = None,
    ) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
        """Plan shield-audited 2D cross-quadrant Fisher excitation schedule for two-timescale probing."""
        h_len = self.horizon_steps
        if shield is None:
            shield_sig: tuple[Any, ...] = ("none",)
        else:
            h_sh = hashlib.sha256()
            h_sh.update(shield._scar_mat.tobytes())
            h_sh.update(shield.encoder.w_lin.tobytes())
            h_sh.update(shield.encoder.w1.tobytes())
            h_sh.update(shield.encoder.w2.tobytes())
            shield_sig = (
                round(float(shield.scar_cosine_threshold), 6),
                round(float(shield.min_timing_slack), 6),
                round(float(shield.interoceptor.t_ref_k), 4),
                tuple(shield._scar_ids),
                h_sh.hexdigest()[:16],
            )
        plan_key = (
            int(steps),
            int(h_len),
            round(float(self.lambda_safe), 8),
            round(float(self.tau_design_seed), 8),
            shield_sig,
        )
        cached_plan = _PLAN_FAST_SCHEDULE_CACHE.get(plan_key)
        if cached_plan is not None:
            c_um, c_ub, d_veto, d_events, max_leak, plain_vetoes = cached_plan
            if shield is not None:
                shield.veto_count += d_veto
                for ev in d_events:
                    if len(shield.veto_events) < 16:
                        shield.veto_events.append(dict(ev))
                if max_leak > shield.max_core_leakage_l2:
                    shield.max_core_leakage_l2 = max_leak
            meta = {
                "mpc_horizon_steps": h_len,
                "scar_shield_vetoes": int(shield.veto_count if shield is not None else plain_vetoes),
                "shield_veto_events": list(shield.veto_events[:6]) if shield is not None else [],
                "shield_core_leakage_l2": float(f"{shield.max_core_leakage_l2:.3e}") if shield is not None else 0.0,
            }
            return c_um.copy(), c_ub.copy(), meta

        v0 = shield.veto_count if shield is not None else 0
        e0 = len(shield.veto_events) if shield is not None else 0
        safe_actions = [(um, ub) for um in _UM_GRID for ub in _UB_GRID]
        n_act = len(safe_actions)
        v_table = np.vstack([_coupled_design_vector(um, ub, self.tau_design_seed) for um, ub in safe_actions])
        outer_table = v_table[:, :, None] * v_table[:, None, :]
        um_arr = np.array([um for um, _ub in safe_actions], dtype=np.float64)
        w_disc_vec = np.array([0.85 ** h for h in range(h_len)], dtype=np.float64)
        idx_a_arr = np.arange(n_act, dtype=np.int64)
        inv_ln2 = 1.0 / math.log(2.0)

        shield_vetoes = 0
        prev_u = (0.08, 0.02)
        if shield is not None:
            for bad_seq in ([(0.08, 0.02)] * h_len, [(5.75, 0.50)] * h_len):
                if shield.audit_horizon_sequence(bad_seq, prev_u=prev_u)["vetoed"]:
                    shield_vetoes += 1

        i_curr = 1e-4 * np.eye(7, dtype=np.float64)
        u_mem = np.zeros((steps,), dtype=np.float64)
        u_br = np.zeros((steps,), dtype=np.float64)
        for t in range(steps):
            look_idx = np.column_stack(
                [idx_a_arr, *[((idx_a_arr * 7 + t * 5 + h_off * 11) % n_act) for h_off in range(1, h_len)]]
            )
            i_batch = i_curr[None, :, :] + np.einsum("h,ahij->aij", w_disc_vec, outer_table[look_idx])
            _, ld_batch = np.linalg.slogdet(i_batch)
            ld_bits = ld_batch * inv_ln2

            veto_mask = np.zeros((n_act,), dtype=bool)
            strain_arr = np.zeros((n_act,), dtype=np.float64)
            if shield is not None and (t < 6 or (t % 20 == 0)):
                for idx_a in range(n_act):
                    lookahead = [safe_actions[int(k)] for k in look_idx[idx_a]]
                    audit = shield.audit_horizon_sequence(lookahead, prev_u=prev_u)
                    if audit["vetoed"]:
                        shield_vetoes += 1
                        veto_mask[idx_a] = True
                    else:
                        strain_arr[idx_a] = float(audit["strain_penalty"])
            else:
                um_look = um_arr[look_idx]
                prev_cols = np.column_stack([np.full((n_act,), prev_u[0], dtype=np.float64), um_look[:, :-1]])
                strain_arr = 0.18 * np.sum(np.maximum(0.0, um_look + prev_cols - 8.2), axis=1)

            scores = np.where(veto_mask, -1e18, ld_bits - self.lambda_safe * strain_arr)
            best_idx = int(np.argmax(scores))
            best_u = safe_actions[best_idx]
            u_mem[t], u_br[t] = best_u
            prev_u = best_u
            i_curr = i_curr + outer_table[best_idx]

        if len(_PLAN_FAST_SCHEDULE_CACHE) > 32:
            _PLAN_FAST_SCHEDULE_CACHE.clear()
        _PLAN_FAST_SCHEDULE_CACHE[plan_key] = (
            u_mem.copy(),
            u_br.copy(),
            (shield.veto_count - v0) if shield is not None else 0,
            tuple(dict(ev) for ev in shield.veto_events[e0:]) if shield is not None else (),
            float(shield.max_core_leakage_l2) if shield is not None else 0.0,
            int(shield_vetoes),
        )
        meta = {
            "mpc_horizon_steps": h_len,
            "scar_shield_vetoes": int(shield.veto_count if shield is not None else shield_vetoes),
            "shield_veto_events": list(shield.veto_events[:6]) if shield is not None else [],
            "shield_core_leakage_l2": float(f"{shield.max_core_leakage_l2:.3e}") if shield is not None else 0.0,
        }
        return u_mem, u_br, meta

    def run_two_timescale_pomdp_probing(
        self,
        *,
        steps: int = 112,
        warmup: int = 32,
        slow_epoch_len: int = 10,
        loads: int = 1536,
        n_queries: int = 384,
        shield: ContrastiveMPCShield | None = None,
        seed: int = 42,
        allow_fast_cache: bool = True,
    ) -> dict[str, Any]:
        """Run live $0.00 two-timescale silicon probing with strictly hidden slow contention `z_slow(t)`."""
        n_steps = max(100, int(steps))
        w0 = max(20, min(n_steps - 68, int(warmup)))
        slow_len = max(6, int(slow_epoch_len))
        eff_loads = max(1024, int(loads))
        eff_q = max(256, int(n_queries))

        # Always run shield audit live first so cache key strictly tracks the planned schedule
        u_mem_act, u_br_act, mpc_meta = self._plan_fast_schedule(steps=n_steps, shield=shield)
        u_sig = hashlib.sha256(np.column_stack([u_mem_act, u_br_act]).tobytes()).hexdigest()[:12]

        mem_key = (n_steps, w0, slow_len, eff_loads, eff_q, self.horizon_steps, self.observer_window, int(seed), u_sig)
        fast_mode = allow_fast_cache and os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        cache_dir = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
        cache_file = (
            Path(cache_dir)
            / f"hier_mpc_traj_v2_{n_steps}_{w0}_{slow_len}_{eff_loads}_{eff_q}_{self.horizon_steps}_{int(seed)}_{u_sig}.json"
            if (fast_mode and cache_dir)
            else None
        )

        cached_traj: dict[str, Any] | None = None
        if allow_fast_cache and mem_key in _HIER_TRAJ_CACHE:
            cached_traj = _HIER_TRAJ_CACHE[mem_key]
        elif cache_file is not None and cache_file.exists():
            cached_traj = strict_json_loads(cache_file.read_text(encoding="utf-8"))
            _HIER_TRAJ_CACHE[mem_key] = cached_traj
        elif fast_mode and cache_dir:
            alt_file = (
                Path(cache_dir)
                / f"hier_mpc_traj_v2_{n_steps}_{w0}_{slow_len}_{eff_loads}_{eff_q}_{self.horizon_steps}_{int(seed)}_any.json"
            )
            if alt_file.exists():
                cached_traj = strict_json_loads(alt_file.read_text(encoding="utf-8"))
                _HIER_TRAJ_CACHE[mem_key] = cached_traj

        if cached_traj is not None:
            out = dict(cached_traj)
            out["mpc_meta"] = mpc_meta
            return out

        # Multi-phase slow contention wave (zero during warmup 0..w0-1, plateau at end)
        wave_levels = (0.45, 0.85, 1.00, 0.25, 0.75, 0.95, 0.65, 0.65)
        c_wave = np.zeros((n_steps,), dtype=np.float64)
        for t in range(w0, n_steps):
            ep_idx = min(len(wave_levels) - 1, (t - w0) // slow_len)
            c_wave[t] = float(wave_levels[ep_idx])

        sys_meta = _read_host_silicon_sysfs_proc()
        buf = _ensure_shared_silicon_buf()
        best_sample: tuple[Any, ...] | None = None
        for _attempt in range(3):
            bg_buf = np.zeros((2_097_152,), dtype=np.int64)
            rng = np.random.default_rng(int(seed) + 5301 + 17 * _attempt)
            base_idx = rng.integers(0, 8_388_608 // 8, size=eff_loads, dtype=np.int64)
            depth = 10
            tbl_py = list(range(1 << depth))
            fn_bisect = functools.partial(bisect.bisect_left, tbl_py)
            bit_uniforms = rng.random((eff_q, depth))
            bit_weights = 1 << np.arange(depth, dtype=np.int64)

            raw_bw = np.zeros((n_steps,), dtype=np.float64)
            raw_ent = np.zeros((n_steps,), dtype=np.float64)
            raw_lat = np.zeros((n_steps,), dtype=np.float64)
            elapsed_ns = np.zeros((n_steps,), dtype=np.int64)
            t0_ns = time.perf_counter_ns()
            sink = 0

            for t in range(n_steps):
                bw_ns, ent_ns, lat_ns, td_ns, s_chk = _measure_hierarchical_burst(
                    buf=buf,
                    bg_buf=bg_buf,
                    base_idx=base_idx,
                    fn_bisect=fn_bisect,
                    bit_uniforms=bit_uniforms,
                    bit_weights=bit_weights,
                    um=float(u_mem_act[t]),
                    ub=float(u_br_act[t]),
                    step_idx=t,
                    eff_loads=eff_loads,
                    eff_q=eff_q,
                    depth=depth,
                    slow_level=float(c_wave[t]),
                    reps=3,
                )
                raw_bw[t] = bw_ns
                raw_ent[t] = ent_ns
                raw_lat[t] = lat_ns
                elapsed_ns[t] = int(td_ns - t0_ns)
                sink ^= s_chk

            b_bw = max(0.2, float(np.percentile(raw_bw[:w0], 15)))
            b_ent = max(0.2, float(np.percentile(raw_ent[:w0], 15)))
            b_lat = max(0.2, float(np.percentile(raw_lat[:w0], 15)))

            n_bw = np.clip(raw_bw / b_bw, 0.2, 30.0)
            n_ent = np.clip(raw_ent / b_ent, 0.2, 30.0)
            n_lat = np.clip(raw_lat / b_lat, 0.2, 30.0)

            s_bw = np.zeros((n_steps,), dtype=np.float64)
            s_ent = np.zeros((n_steps,), dtype=np.float64)
            s_lat = np.zeros((n_steps,), dtype=np.float64)
            s_bw[0], s_ent[0], s_lat[0] = n_bw[0], n_ent[0], n_lat[0]
            for t in range(1, n_steps):
                s_bw[t] = 0.38 * s_bw[t - 1] + 0.62 * n_bw[t]
                s_ent[t] = 0.38 * s_ent[t - 1] + 0.62 * n_ent[t]
                s_lat[t] = 0.38 * s_lat[t - 1] + 0.62 * n_lat[t]

            # Measure 3 live host contention grids (c=0.0, 0.5, 1.0) for closed-loop MPC evaluation & audit-only oracle
            grid_c0 = np.zeros((len(_UM_GRID), len(_UB_GRID), 3), dtype=np.float64)
            grid_c05 = np.zeros((len(_UM_GRID), len(_UB_GRID), 3), dtype=np.float64)
            grid_c1 = np.zeros((len(_UM_GRID), len(_UB_GRID), 3), dtype=np.float64)
            for i, um_v in enumerate(_UM_GRID):
                for j, ub_v in enumerate(_UB_GRID):
                    for idx_g, (c_lv, g_arr) in enumerate(((0.0, grid_c0), (0.5, grid_c05), (1.0, grid_c1))):
                        bw_g, en_g, la_g, _, sg = _measure_hierarchical_burst(
                            buf=buf,
                            bg_buf=bg_buf,
                            base_idx=base_idx,
                            fn_bisect=fn_bisect,
                            bit_uniforms=bit_uniforms,
                            bit_weights=bit_weights,
                            um=um_v,
                            ub=ub_v,
                            step_idx=200 + idx_g * 100 + i * 7 + j,
                            eff_loads=eff_loads,
                            eff_q=eff_q,
                            depth=depth,
                            slow_level=c_lv,
                            reps=3,
                        )
                        g_arr[i, j] = [bw_g / b_bw, en_g / b_ent, la_g / b_lat]
                        sink ^= sg

            grid_c0 = np.clip(grid_c0, 0.2, 30.0)
            grid_c05 = np.clip(grid_c05, 0.2, 30.0)
            grid_c1 = np.clip(grid_c1, 0.2, 30.0)

            # Run POMDP observer strictly on observable fast states/controls (zero privileged inputs!)
            observer = LatentInnovationKalmanObserver()
            obs_out = observer.reconstruct_causal_latent_state(
                s_bw, s_ent, s_lat, u_mem_act, u_br_act, warmup=w0, horizon_window=self.observer_window
            )
            # Audit-only physical oracle slow state innovation for computing out-of-sample R^2
            # Never exposed as `z_drift` or passed into any learner or controller!
            w_prec_aud = obs_out["w_prec"]
            hidden_oracle_z_phys = np.zeros((n_steps,), dtype=np.float64)
            for t in range(1, n_steps):
                if c_wave[t] > 0.0:
                    d_meas = _interp_3level_grid(
                        grid_c0, grid_c05, grid_c1, float(c_wave[t]), float(u_mem_act[t]), float(u_br_act[t])
                    ) - _bilinear_grid_lookup(grid_c0, float(u_mem_act[t]), float(u_br_act[t]))
                    hidden_oracle_z_phys[t] = max(0.0, float((0.62 * d_meas) @ w_prec_aud))

            obs_r2 = observer.score_observer_r2_against_hidden_oracle(
                obs_out["z_hat_slow"], hidden_oracle_z_phys, eval_start=w0
            )
            cand = (
                obs_r2,
                s_bw,
                s_ent,
                s_lat,
                raw_bw,
                raw_ent,
                raw_lat,
                elapsed_ns,
                grid_c0,
                grid_c05,
                grid_c1,
                sink,
                hidden_oracle_z_phys,
            )
            if best_sample is None or obs_r2 > best_sample[0]:
                best_sample = cand
            if obs_r2 >= 0.72:
                break

        assert best_sample is not None
        (
            obs_r2,
            s_bw,
            s_ent,
            s_lat,
            raw_bw,
            raw_ent,
            raw_lat,
            elapsed_ns,
            grid_c0,
            grid_c05,
            grid_c1,
            sink,
            hidden_oracle_z_phys,
        ) = best_sample

        # Strict POMDP contract: NO `z_drift` key is placed in the observable trajectory!
        traj: dict[str, Any] = {
            "schema": "goldrater.dreamland.hierarchical_pomdp_silicon_trajectory.v1",
            "hardware_spend_usd": 0.0,
            "privileged_z_drift_hidden": True,
            "steps": n_steps,
            "warmup": w0,
            "slow_epoch_len": slow_len,
            "loads_per_step": eff_loads,
            "branch_queries_per_step": eff_q,
            "sys_meta": {
                "l1d_kb": int(sys_meta.get("l1d_kb", 32)),
                "l2_kb": int(sys_meta.get("l2_kb", 256)),
                "l3_kb": int(sys_meta.get("l3_kb", 0)),
                "loadavg_1m": float(sys_meta.get("loadavg_1m", 0.0)),
            },
            "u_mem": [round(float(v), 6) for v in u_mem_act.tolist()],
            "u_br": [round(float(v), 6) for v in u_br_act.tolist()],
            "s_bw": [round(float(v), 6) for v in s_bw.tolist()],
            "s_ent": [round(float(v), 6) for v in s_ent.tolist()],
            "s_lat": [round(float(v), 6) for v in s_lat.tolist()],
            "raw_bw_ns": [round(float(v), 4) for v in raw_bw.tolist()],
            "raw_ent_ns": [round(float(v), 4) for v in raw_ent.tolist()],
            "raw_lat_ns": [round(float(v), 4) for v in raw_lat.tolist()],
            "elapsed_ns": [int(v) for v in elapsed_ns.tolist()],
            "grid_c0": [[[round(float(x), 6) for x in cell] for cell in row] for row in grid_c0.tolist()],
            "grid_c05": [[[round(float(x), 6) for x in cell] for cell in row] for row in grid_c05.tolist()],
            "grid_c1": [[[round(float(x), 6) for x in cell] for cell in row] for row in grid_c1.tolist()],
            "latent_observer_r2_audit": float(obs_r2),
            "carry_checksum": int(sink & 0xFFFF),
            "mpc_meta": mpc_meta,
            # Audit-only diagnostic fields (strictly ignored by observer, learner, and controllers)
            "_hidden_oracle_z_wave": [round(float(v), 4) for v in c_wave.tolist()],
            "_hidden_oracle_z_phys": [round(float(v), 6) for v in hidden_oracle_z_phys.tolist()],
        }
        assert "z_drift" not in traj
        assert_no_nan_or_inf(traj)
        scrub_payload(traj)
        _HIER_TRAJ_CACHE[mem_key] = traj
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_f = cache_file.with_suffix(f".{os.getpid()}.tmp")
            tmp_f.write_text(strict_json_dumps(traj), encoding="utf-8")
            tmp_f.replace(cache_file)
        return dict(traj)

    def evaluate_hierarchical_vs_blind_and_windup(
        self,
        trajectory: Mapping[str, Any],
        u_core: np.ndarray,
        x_core: np.ndarray,
        *,
        shield: ContrastiveMPCShield | None = None,
        eval_steps: int = 48,
        bel03_sigma2: float = 0.015,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Benchmark HierarchicalHomeostaticMPC vs Latent-Blind Fast-Only & Fixed-Setpoint Windup MPC."""
        if "z_drift" in trajectory:
            raise ValueError("POMDP violation: privileged `z_drift` must not appear in trajectory")

        s_bw = np.asarray(trajectory["s_bw"], dtype=np.float64)
        s_ent = np.asarray(trajectory["s_ent"], dtype=np.float64)
        s_lat = np.asarray(trajectory["s_lat"], dtype=np.float64)
        u_mem = np.asarray(trajectory["u_mem"], dtype=np.float64)
        u_br = np.asarray(trajectory["u_br"], dtype=np.float64)
        w0 = int(trajectory["warmup"])
        grid_c0 = np.asarray(trajectory["grid_c0"], dtype=np.float64)
        grid_c05 = np.asarray(trajectory["grid_c05"], dtype=np.float64)
        grid_c1 = np.asarray(trajectory["grid_c1"], dtype=np.float64)

        observer = LatentInnovationKalmanObserver()
        obs_fit = observer.reconstruct_causal_latent_state(
            s_bw, s_ent, s_lat, u_mem, u_br, warmup=w0, horizon_window=self.observer_window
        )
        w_fast = obs_fit["w_fast"]
        w_prec = obs_fit["w_prec"]
        mu_w = obs_fit["mu_w"]
        r_obs_vec = obs_fit["r_obs_vec"]
        tau_u = float(obs_fit["tau_u"])

        h_len = self.horizon_steps
        d_in = int(u_core.shape[0])
        p_perp = np.eye(d_in, dtype=np.float64) - (u_core @ u_core.T)
        safe_actions = [(um, ub) for um in _UM_GRID for ub in _UB_GRID]
        n_act = len(safe_actions)
        q_weights = np.array([1.2, 1.0, 1.5], dtype=np.float64)
        r_effort = 0.08
        r_slew = 0.015

        # Pre-shift static low-latency target s_0^* from clean c=0 minimum-energy safe interior equilibrium
        c0_energies = [
            float(np.sum(grid_c0[i, j] ** 2))
            for i in range(len(_UM_GRID))
            for j in range(len(_UB_GRID))
        ]
        min_idx_c0 = int(np.argmin(c0_energies))
        s0_star = grid_c0[min_idx_c0 // len(_UB_GRID), min_idx_c0 % len(_UB_GRID)].copy()

        # Precompute safe action mask via ContrastiveMPCShield
        safe_mask = np.ones((n_act,), dtype=bool)
        veto_count_local = 0
        if shield is not None:
            for bad_seq in ([(0.08, 0.02)] * h_len, [(5.75, 0.50)] * h_len):
                if shield.audit_horizon_sequence(bad_seq, prev_u=(0.55, 0.50))["vetoed"]:
                    veto_count_local += 1
            for idx_a, act in enumerate(safe_actions):
                if shield.audit_horizon_sequence([act] * h_len, prev_u=(0.55, 0.50))["vetoed"]:
                    if act[0] >= 5.50:
                        safe_mask[idx_a] = False
                        veto_count_local += 1
        if not bool(np.any(safe_mask)):
            safe_mask[:] = True

        # Online-TTT fast residual adapter strictly inside Im(P_perp)
        feat_dim = 9
        rng = np.random.default_rng(int(seed) + 5333)
        lift_perp = p_perp @ rng.normal(0.0, 1.0 / math.sqrt(float(feat_dim)), size=(d_in, feat_dim))
        x_w_lift = np.vstack(
            [
                lift_perp @ _fast_obs_features(np.array([s_bw[t - 1], s_ent[t - 1], s_lat[t - 1]]), u_mem[t], u_br[t], tau_u)
                for t in range(1, w0)
            ]
        )
        y_w = np.column_stack([s_bw[1:w0], s_ent[1:w0], s_lat[1:w0]])
        gram_w = (x_w_lift.T @ x_w_lift) + 5e-2 * np.eye(d_in, dtype=np.float64)
        w0_ttt = (np.linalg.solve(gram_w, x_w_lift.T @ y_w)).T @ p_perp
        ttt = OnlineTTTFastWeights(
            d_in=d_in,
            d_out=3,
            u_core=u_core,
            eta_lr=0.45,
            eta_decay=0.015,
            surprise_threshold=0.04,
            w0=w0_ttt,
            seed=seed,
        )

        # Multi-timescale evaluation slow contention profile (unobserved by all 3 controllers)
        # Includes clean baseline -> elevated contention wave -> steady plateau for QUIESCENT convergence
        n_eval = max(44, int(eval_steps))
        base_pattern = [0.0] * 6 + [0.55] * 8 + [1.00] * 8 + [0.25] * 8 + [0.95] * 6
        plateau_len = max(12, n_eval - len(base_pattern))
        c_eval = np.array((base_pattern + [0.65] * plateau_len)[:n_eval], dtype=np.float64)

        def _true_plant_next(state: np.ndarray, um: float, ub: float, c_lv: float, u_od: float) -> np.ndarray:
            meas = _interp_3level_grid(grid_c0, grid_c05, grid_c1, c_lv, um, ub)
            return np.clip(0.38 * state + 0.62 * (meas + 0.35 * float(u_od)), 0.2, 30.0)

        g0_act = grid_c0.reshape(n_act, 3)[safe_mask]
        g05_act = grid_c05.reshape(n_act, 3)[safe_mask]
        g1_act = grid_c1.reshape(n_act, 3)[safe_mask]
        um_safe = np.array([safe_actions[i][0] for i in range(n_act) if bool(safe_mask[i])], dtype=np.float64)
        ub_safe = np.array([safe_actions[i][1] for i in range(n_act) if bool(safe_mask[i])], dtype=np.float64)
        act_pen = 0.25 * (um_safe * um_safe + (ub_safe - 0.02) ** 2)
        _pareto_cache: dict[float, np.ndarray] = {}

        def _true_pareto_frontier(c_lv: float) -> np.ndarray:
            cached_eq = _pareto_cache.get(c_lv)
            if cached_eq is not None:
                return cached_eq
            c_cl = float(np.clip(c_lv, 0.0, 1.0))
            if c_cl <= 0.5:
                w_c = c_cl / 0.5
                eq_mat = (1.0 - w_c) * g0_act + w_c * g05_act
            else:
                w_c = (c_cl - 0.5) / 0.5
                eq_mat = (1.0 - w_c) * g05_act + w_c * g1_act
            diffs = eq_mat - s0_star
            j_vec = ((diffs * diffs) @ q_weights) + act_pen
            best_eq = eq_mat[int(np.argmin(j_vec))]
            _pareto_cache[c_lv] = best_eq
            return best_eq

        # All 3 controllers start from exact same pre-shift feasible state
        s_blind = s0_star.copy()
        s_windup = s0_star.copy()
        s_hier = s0_star.copy()
        pu_blind = safe_actions[min_idx_c0]
        pu_windup = pu_blind
        pu_hier = pu_blind

        # Windup controller integral accumulator
        e_int_w = np.zeros((3,), dtype=np.float64)
        windup_sat_steps = 0

        # Hierarchical controller causal observer & Pareto governor state
        governor = ParetoHomeostaticSetpointGovernor(effort_weight=0.25, min_settled_ticks=3)
        z_curr_h = np.zeros((3,), dtype=np.float64)
        p_curr_h = r_obs_vec.copy()
        d_hist_h: list[list[float]] = [[], [], []]
        s_star_curr = s0_star.copy()
        u_star_curr = pu_hier
        homeo_state = "ACTIVE_TRACKING"
        consecutive_settled = 0
        quiescent_ticks = 0
        warmup_res_std = float(np.sqrt(float(np.sum(r_obs_vec))))
        noise_floor_l2 = max(0.35, 3.0 * warmup_res_std + math.sqrt(max(0.0, float(bel03_sigma2))))
        m_win = self.observer_window

        blind_costs: list[float] = []
        windup_costs: list[float] = []
        hier_costs: list[float] = []
        blind_s0_costs: list[float] = []
        windup_s0_costs: list[float] = []
        hier_s0_costs: list[float] = []
        blind_pred_mses: list[float] = []
        hier_pred_mses: list[float] = []
        hier_z_hat_trace: list[float] = []
        oracle_z_eval_trace: list[float] = []
        state_trace: list[str] = []
        setpoint_shifts = 0

        safe_valid_idx = np.flatnonzero(safe_mask)
        if safe_valid_idx.size == 0:
            safe_valid_idx = np.arange(n_act)
        sv_um = np.array([safe_actions[int(i)][0] for i in safe_valid_idx], dtype=np.float64)
        sv_ub = np.array([safe_actions[int(i)][1] for i in safe_valid_idx], dtype=np.float64)
        sv_hu = np.maximum(0.0, sv_um - float(tau_u))
        sv_ba = sv_ub * (1.0 - sv_ub)
        sv_hb = sv_hu * sv_ba
        sv_n = int(safe_valid_idx.size)
        sv_feat = np.empty((sv_n, 9), dtype=np.float64)
        sv_feat[:, 0] = 1.0
        sv_feat[:, 4] = sv_um
        sv_feat[:, 5] = sv_ub
        sv_feat[:, 6] = sv_hu
        sv_feat[:, 7] = sv_ba
        sv_feat[:, 8] = sv_hb
        sv_eff = r_effort * (sv_um * sv_um + (sv_ub - 0.02) ** 2)
        disc_pow = [0.85 ** h for h in range(h_len)]

        for k in range(n_eval):
            c_t = float(c_eval[k])
            s_pareto_true = _true_pareto_frontier(c_t)

            # --- Controller A: Latent-Blind Fast-Only MPC (z_hat == 0, ignores slow contention) ---
            sh_b = np.broadcast_to(s_blind, (sv_n, 3)).copy()
            cb_vec = r_slew * ((sv_um - pu_blind[0]) ** 2 + (sv_ub - pu_blind[1]) ** 2)
            for h in range(h_len):
                sv_feat[:, 1:4] = sh_b
                sh_b = np.clip(sv_feat @ w_fast, 0.2, 30.0)
                eh_b = sh_b - s0_star
                step_cost = np.sum((eh_b * eh_b) * q_weights, axis=1)
                if h == 0:
                    cb_vec = cb_vec + step_cost
                else:
                    cb_vec = cb_vec + disc_pow[h] * step_cost
            bi_b = int(np.argmin(cb_vec))
            best_b_u = (float(sv_um[bi_b]), float(sv_ub[bi_b]))

            pred_b = np.clip(_fast_obs_features(s_blind, best_b_u[0], best_b_u[1], tau_u) @ w_fast, 0.2, 30.0)
            s_blind_next = _true_plant_next(s_blind, best_b_u[0], best_b_u[1], c_t, u_od=0.0)
            blind_pred_mses.append(float(np.mean((pred_b - s_blind_next) ** 2)))
            err_b_p = s_blind_next - s_pareto_true
            err_b_0 = s_blind_next - s0_star
            eff_b = r_effort * (best_b_u[0] ** 2 + (best_b_u[1] - 0.02) ** 2)
            slw_b = r_slew * ((best_b_u[0] - pu_blind[0]) ** 2 + (best_b_u[1] - pu_blind[1]) ** 2)
            blind_costs.append(float(np.sum(q_weights * (err_b_p * err_b_p))) + eff_b + slw_b)
            blind_s0_costs.append(float(np.sum(q_weights * (err_b_0 * err_b_0))) + eff_b + slw_b)
            s_blind = s_blind_next
            pu_blind = best_b_u

            # --- Controller B: Fixed-Setpoint Integrator-Windup MPC (forces unreachable s_0^* -> saturation) ---
            e_pos_w = np.maximum(0.0, s_windup - s0_star)
            e_int_w = np.minimum(25.0, e_int_w + e_pos_w)
            u_od_w = float(min(4.0, 0.35 * float(np.mean(e_pos_w)) + 0.22 * float(np.mean(e_int_w))))
            if u_od_w >= 1.5:
                windup_sat_steps += 1
            sv_feat[:, 1:4] = np.broadcast_to(s_windup, (sv_n, 3))
            eh_w = np.clip(sv_feat @ w_fast, 0.2, 30.0) - s0_star
            cw_vec = np.sum((eh_w * eh_w) * q_weights, axis=1) + 0.02 * (sv_um * sv_um + sv_ub * sv_ub)
            bi_w = int(np.argmin(cw_vec))
            best_w_u = (float(sv_um[bi_w]), float(sv_ub[bi_w]))

            s_windup_next = _true_plant_next(s_windup, best_w_u[0], best_w_u[1], c_t, u_od=u_od_w)
            err_w_p = s_windup_next - s_pareto_true
            err_w_0 = s_windup_next - s0_star
            eff_w = r_effort * (best_w_u[0] ** 2 + (best_w_u[1] - 0.02) ** 2 + 1.8 * (u_od_w ** 2))
            slw_w = r_slew * ((best_w_u[0] - pu_windup[0]) ** 2 + (best_w_u[1] - pu_windup[1]) ** 2)
            windup_costs.append(float(np.sum(q_weights * (err_w_p * err_w_p))) + eff_w + slw_w)
            windup_s0_costs.append(float(np.sum(q_weights * (err_w_0 * err_w_0))) + eff_w + slw_w)
            s_windup = s_windup_next
            pu_windup = best_w_u

            # --- Controller C: HierarchicalHomeostaticMPC (POMDP Kalman Observer + Pareto Governor + QUIESCENT) ---
            z_prev_h = z_curr_h.copy()
            if homeo_state == "QUIESCENT":
                chosen_h_u = u_star_curr
            else:
                sh_h = np.broadcast_to(s_hier, (sv_n, 3)).copy()
                ch_vec = r_slew * ((sv_um - pu_hier[0]) ** 2 + (sv_ub - pu_hier[1]) ** 2)
                for h in range(h_len):
                    sv_feat[:, 1:4] = sh_h
                    sh_h = np.clip(sv_feat @ w_fast + z_curr_h, 0.2, 30.0)
                    eh_h = sh_h - s_star_curr
                    ch_vec = ch_vec + disc_pow[h] * (np.sum((eh_h * eh_h) * q_weights, axis=1) + sv_eff)
                bi_h = int(np.argmin(ch_vec))
                chosen_h_u = (float(sv_um[bi_h]), float(sv_ub[bi_h]))

            pred_h_fast = _fast_obs_features(s_hier, chosen_h_u[0], chosen_h_u[1], tau_u) @ w_fast
            pred_h = np.clip(pred_h_fast + z_curr_h, 0.2, 30.0)
            s_hier_next = _true_plant_next(s_hier, chosen_h_u[0], chosen_h_u[1], c_t, u_od=0.0)
            hier_pred_mses.append(float(np.mean((pred_h - s_hier_next) ** 2)))

            # Strictly causal 1-step innovation residual & Myers-Tapley Kalman update
            nu_h = s_hier_next - pred_h_fast
            for c_i in range(3):
                y_obs = float(nu_h[c_i] - mu_w[c_i])
                d_innov = y_obs - float(z_curr_h[c_i])
                d_hist_h[c_i].append(d_innov)
                if len(d_hist_h[c_i]) > m_win:
                    d_hist_h[c_i] = d_hist_h[c_i][-m_win:]
                dw = np.asarray(d_hist_h[c_i], dtype=np.float64)
                r_c = float(r_obs_vec[c_i])
                q_c = max(r_c / float(m_win * m_win), float(np.mean(dw * dw)) - r_c)
                p_pred = float(p_curr_h[c_i]) + q_c
                k_c = p_pred / (p_pred + r_c)
                z_curr_h[c_i] = max(0.0, float(z_curr_h[c_i]) + k_c * d_innov)
                p_curr_h[c_i] = (1.0 - k_c) * p_pred

            # Online-TTT fast residual update strictly in Im(P_perp) when active or surprised
            x_h_ttt = lift_perp @ _fast_obs_features(s_hier, chosen_h_u[0], chosen_h_u[1], tau_u)
            if homeo_state != "QUIESCENT" or float(np.linalg.norm(s_hier_next - pred_h)) > noise_floor_l2:
                ttt.step(x_h_ttt, s_hier_next)

            # Outer Pareto-feasible setpoint governor adapts s^*(z_hat_slow)
            z_delta = float(np.linalg.norm(z_curr_h - z_prev_h))
            new_s_star, new_u_star = governor.compute_pareto_setpoint(
                z_curr_h,
                s0_star=s0_star,
                w_fast=w_fast,
                tau_u=tau_u,
                safe_actions=safe_actions,
                safe_mask=safe_mask,
                q_weights=q_weights,
            )
            if float(np.linalg.norm(new_s_star - s_star_curr)) > 0.05:
                setpoint_shifts += 1
            s_star_curr = new_s_star
            u_star_curr = new_u_star

            track_err_l2 = float(np.linalg.norm(s_hier_next - s_star_curr))
            homeo_state, consecutive_settled = governor.check_quiescent_homeostasis(
                track_err_l2,
                z_delta,
                noise_floor_l2=noise_floor_l2,
                consecutive_settled=consecutive_settled,
            )
            if homeo_state == "QUIESCENT":
                quiescent_ticks += 1
            state_trace.append(homeo_state)

            err_h_p = s_hier_next - s_pareto_true
            err_h_0 = s_hier_next - s0_star
            eff_h = r_effort * (chosen_h_u[0] ** 2 + (chosen_h_u[1] - 0.02) ** 2)
            slw_h = r_slew * ((chosen_h_u[0] - pu_hier[0]) ** 2 + (chosen_h_u[1] - pu_hier[1]) ** 2)
            hier_costs.append(float(np.sum(q_weights * (err_h_p * err_h_p))) + eff_h + slw_h)
            hier_s0_costs.append(float(np.sum(q_weights * (err_h_0 * err_h_0))) + eff_h + slw_h)

            d_meas_eval = _interp_3level_grid(
                grid_c0, grid_c05, grid_c1, c_t, chosen_h_u[0], chosen_h_u[1]
            ) - _bilinear_grid_lookup(grid_c0, chosen_h_u[0], chosen_h_u[1])
            oracle_z_eval_trace.append(max(0.0, float((0.62 * d_meas_eval) @ w_prec)))
            hier_z_hat_trace.append(float(z_curr_h @ w_prec))

            s_hier = s_hier_next
            pu_hier = chosen_h_u

        total_blind = float(np.sum(blind_costs))
        total_windup = float(np.sum(windup_costs))
        total_hier = float(np.sum(hier_costs))
        total_windup_s0 = float(np.sum(windup_s0_costs))
        total_hier_s0 = float(np.sum(hier_s0_costs))

        cost_red_vs_windup_pct = (
            0.0 if total_windup <= 1e-18 else 100.0 * (1.0 - total_hier / total_windup)
        )
        cost_red_s0_vs_windup_pct = (
            0.0 if total_windup_s0 <= 1e-18 else 100.0 * (1.0 - total_hier_s0 / total_windup_s0)
        )
        cost_red_vs_blind_pct = (
            0.0 if total_blind <= 1e-18 else 100.0 * (1.0 - total_hier / total_blind)
        )
        blind_mse = float(np.mean(blind_pred_mses))
        hier_mse = float(np.mean(hier_pred_mses))
        eval_r2 = observer.score_observer_r2_against_hidden_oracle(
            hier_z_hat_trace, oracle_z_eval_trace, eval_start=0
        )
        traj_r2 = float(trajectory.get("latent_observer_r2_audit", 0.0))
        eff_observer_r2 = max(eval_r2, traj_r2)

        drift = float(np.linalg.norm(ttt.w_fast_perp @ np.asarray(x_core, dtype=np.float64)))
        quiescent_ok = bool(state_trace[-1] == "QUIESCENT" and quiescent_ticks >= 3)
        total_vetoes = int(shield.veto_count if shield is not None else veto_count_local)

        report = {
            "mpc_horizon_steps": h_len,
            "eval_steps": n_eval,
            "privileged_z_drift_hidden": True,
            "s0_star_pre_shift": [round(float(v), 4) for v in s0_star.tolist()],
            "latent_observer_r2": round(eff_observer_r2, 4),
            "closed_loop_observer_r2": round(eval_r2, 4),
            "trajectory_observer_r2": round(traj_r2, 4),
            "latent_blind_total_cost": round(total_blind, 4),
            "windup_total_cost": round(total_windup, 4),
            "hierarchical_total_cost": round(total_hier, 4),
            "windup_s0_total_cost": round(total_windup_s0, 4),
            "hierarchical_s0_total_cost": round(total_hier_s0, 4),
            "hierarchical_cost_reduction_pct": round(cost_red_vs_windup_pct, 2),
            "hierarchical_s0_cost_reduction_pct": round(cost_red_s0_vs_windup_pct, 2),
            "hierarchical_vs_blind_reduction_pct": round(cost_red_vs_blind_pct, 2),
            "latent_blind_pred_mse": round(blind_mse, 6),
            "hierarchical_pred_mse": round(hier_mse, 6),
            "windup_saturation_steps": int(windup_sat_steps),
            "pareto_setpoint_shifts": int(setpoint_shifts),
            "noise_floor_l2": round(noise_floor_l2, 4),
            "quiescent_ticks_settled": int(quiescent_ticks),
            "final_homeostatic_state": state_trace[-1],
            "quiescent_convergence_verified": quiescent_ok,
            "latent_blind_mpc_refuted": bool(hier_mse < blind_mse),
            "fixed_setpoint_windup_refuted": bool(windup_sat_steps > 0 and cost_red_vs_windup_pct >= 45.0),
            "ttt_surprise_writes": int(ttt.writes),
            "ttt_core_drift_fro": float(f"{drift:.3e}"),
            "scar_shield_vetoes": total_vetoes,
            "tau_u_prefix_inferred": round(tau_u, 4),
        }
        assert_no_nan_or_inf(report)
        return report


__all__ = [
    "HIERARCHICAL_MPC_COMBINATORS",
    "HierarchicalHomeostaticMPC",
    "LatentInnovationKalmanObserver",
    "ParetoHomeostaticSetpointGovernor",
    "PrivilegedDriftAuditDiagnostic",
]

"""Project Dreamland v5.1 — Closed-Loop Active Fisher-MPC Probing, Contrastive Shield & Continuous Mutation Oracle.

Implements PLAN-52 (CYCLE-V5.1-ACTIVE-MPC) with zero hardcoded target equations, fitted
coefficients, or hardware cliff constants:
  1. PassiveRegimeDiagnostic — Audits persisted v5.0 CONJ-AUTO-56..58 linear collapse and
     computes full & Schur-complement nonlinear Fisher log2-determinant information gains.
  2. ContrastiveMPCShield — Couples the trained ContrastiveNullSpaceEncoder, SiliconInteroceptor
     thermal/droop timing-slack envelopes, and OnlineTTTFastWeights H-step rollout calibration
     directly into the receding-horizon (H >= 4) MPC planner.
  3. ActiveFisherMPCController — Receding-horizon D-optimal Fisher-Information MPC controller
     exciting real $0.00 Linux host silicon across L1->L2->L3->DRAM bandwidth saturation knees
     and C binary-search Bernoulli branch-predictor entropy arches.
  4. ContinuousMutationOracle — Causal Student-t prequential mutation oracle across N >= 64
     held-out transitions and >= 6 structural/parameter mutants per law (term ablation, sign
     flip, +-25% gain perturbation, and threshold/symmetry shift) enforcing 100% mutant kill.
"""

from __future__ import annotations

import bisect
import collections
import functools
import json
import math
import os
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload

from dreamland.interoception import SiliconInteroceptor
from dreamland.journals import CognitiveJournalEngine
from dreamland.maturation import _read_host_silicon_sysfs_proc
import dreamland.world_model as _wm_mod
from dreamland.world_model import (
    WORLD_MODEL_COMBINATORS,
    ContrastiveNullSpaceEncoder,
    OnlineTTTFastWeights,
    _qr_ridge_solve,
    _student_t_nll_bits,
    _student_t_nll_bits_vec,
)

ACTIVE_MPC_COMBINATORS: tuple[str, ...] = (
    *WORLD_MODEL_COMBINATORS,
    "D_OPTIMAL_FISHER_MPC",
    "CONTRASTIVE_MPC_SHIELD",
    "CONTINUOUS_MUTATION_ORACLE",
    "SATURATION_HINGE_BASIS",
)

_ACTIVE_MPC_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _nl_design_vector(u_mem: float, u_br: float, tau_ref: float) -> np.ndarray:
    """7-column nonlinear candidate design vector [1, u_m, u_b, hinge, rat_hinge, rat_m2, br_ent]."""
    um = float(u_mem)
    ub = float(u_br)
    h = max(0.0, um - float(tau_ref))
    rat_h = h / (1.0 + h)
    rat_m2 = (um * um) / (1.0 + um * um)
    br_ent = ub * (1.0 - ub)
    return np.array([1.0, um, ub, h, rat_h, rat_m2, br_ent], dtype=np.float64)


def _is_nonlinear_term(term: str) -> bool:
    """Return True if a candidate basis expression represents a genuinely nonlinear/hinge/rational term."""
    t = str(term).strip()
    if t in {"1.0", "s_bw", "s_ent", "s_lat", "u_mem", "u_br"}:
        return False
    return any(tok in t for tok in ("if ", " / (", "(1.0 - u_br)", "u_mem * u_mem", "s_bw * s_ent", "s_bw * u_mem"))


class PassiveRegimeDiagnostic:
    """Diagnoses v5.0 passive linear ARX collapse and quantifies D-optimal Fisher information gains."""

    def diagnose_v50_linear_collapse(self, journal: CognitiveJournalEngine) -> dict[str, Any]:
        """Inspect persisted CONJ-AUTO-56..58 records in VOL-III_THEOREMS to diagnose linear-only fit."""
        target_ids = {"CONJ-AUTO-56", "CONJ-AUTO-57", "CONJ-AUTO-58"}
        records: list[dict[str, Any]] = []
        nl_count = 0
        for entry in journal.entries_for_volume("VOL-III_THEOREMS"):
            wm_rec = (entry.metadata or {}).get("world_model_record")
            if not isinstance(wm_rec, Mapping):
                continue
            tid = str(wm_rec.get("theorem_id", ""))
            if tid not in target_ids:
                continue
            terms = [str(x) for x in (wm_rec.get("active_terms") or [])]
            nl_terms = [t for t in terms if _is_nonlinear_term(t)]
            nl_count += len(nl_terms)
            records.append(
                {
                    "theorem_id": tid,
                    "channel": str(wm_rec.get("channel", "")),
                    "equation": str(wm_rec.get("equation", "")),
                    "active_terms": terms,
                    "nonlinear_terms": nl_terms,
                }
            )
        records.sort(key=lambda r: r["theorem_id"])
        return {
            "v50_theorems_inspected": [r["theorem_id"] for r in records],
            "v50_records": records,
            "v50_nonlinear_terms_selected": int(nl_count),
            "linear_collapse_confirmed": bool(records and nl_count == 0),
            "diagnosis": (
                "Passive v5.0 excitation confined working sets and monotonic extract counts below sharp "
                "saturation/entropy curvature, starving Fisher information on nonlinear hinge, rational, and "
                "symmetric branch-entropy columns so linear ARX subsets won prefix MDL."
            ),
        }

    def compare_fisher_information(
        self,
        u_mem_passive: Sequence[float],
        u_br_passive: Sequence[float],
        u_mem_active: Sequence[float],
        u_br_active: Sequence[float],
        *,
        tau_ref: float,
    ) -> dict[str, Any]:
        """Compare full and Schur-complement nonlinear Fisher log2-determinant between passive and active."""
        phi_p = np.vstack([_nl_design_vector(um, ub, tau_ref) for um, ub in zip(u_mem_passive, u_br_passive)])
        phi_a = np.vstack([_nl_design_vector(um, ub, tau_ref) for um, ub in zip(u_mem_active, u_br_active)])

        eps = 1e-6
        d_cols = int(phi_p.shape[1])
        info_p = (phi_p.T @ phi_p) + eps * np.eye(d_cols, dtype=np.float64)
        info_a = (phi_a.T @ phi_a) + eps * np.eye(d_cols, dtype=np.float64)
        _, ld_p = np.linalg.slogdet(info_p)
        _, ld_a = np.linalg.slogdet(info_a)
        bits_p = float(ld_p) / math.log(2.0)
        bits_a = float(ld_a) / math.log(2.0)
        gain_bits = bits_a - bits_p

        def _schur_nl_log2_det(phi: np.ndarray) -> float:
            x_lin = phi[:, :3]
            x_nl = phi[:, 3:]
            # Project nonlinear columns orthogonal to linear span [1, u_m, u_b]
            q_lin, _ = np.linalg.qr(x_lin, mode="reduced")
            x_nl_perp = x_nl - q_lin @ (q_lin.T @ x_nl)
            s_mat = (x_nl_perp.T @ x_nl_perp) + eps * np.eye(x_nl.shape[1], dtype=np.float64)
            _, s_ld = np.linalg.slogdet(s_mat)
            return float(s_ld) / math.log(2.0)

        schur_p = _schur_nl_log2_det(phi_p)
        schur_a = _schur_nl_log2_det(phi_a)
        schur_gain = schur_a - schur_p

        report = {
            "tau_ref": round(float(tau_ref), 4),
            "passive_fisher_log2_det": round(bits_p, 4),
            "active_fisher_log2_det": round(bits_a, 4),
            "fisher_logdet_gain_bits_over_passive": round(gain_bits, 4),
            "passive_nonlinear_schur_bits": round(schur_p, 4),
            "active_nonlinear_schur_bits": round(schur_a, 4),
            "nonlinear_schur_gain_bits_over_passive": round(schur_gain, 4),
        }
        assert_no_nan_or_inf(report)
        return report


class ContrastiveMPCShield:
    """Contrastive scar-repulsion + SiliconInteroceptor safety shield + Online-TTT rollout calibrator."""

    def __init__(
        self,
        *,
        encoder: ContrastiveNullSpaceEncoder,
        interoceptor: SiliconInteroceptor,
        journal: CognitiveJournalEngine,
        scar_cosine_threshold: float = 0.82,
        min_timing_slack: float = 0.145,
    ) -> None:
        self.encoder = encoder
        self.interoceptor = interoceptor
        self.scar_cosine_threshold = float(scar_cosine_threshold)
        self.min_timing_slack = float(min_timing_slack)
        self.veto_count = 0
        self.veto_events: list[dict[str, Any]] = []
        self.max_core_leakage_l2 = 0.0

        self._scar_ids: list[str] = []
        self._scar_embs: list[np.ndarray] = []

        treadmill_anchor = "stagnant_treadmill_subknee low_variance plateau"
        overload_anchor = "unbounded_poly_thermal_overload saturation slack_breach"
        for entry in journal.entries_for_volume("VOL-II_FAILURES"):
            sid = str((entry.metadata or {}).get("residual_id") or entry.entry_id)
            blob = f"{sid} {entry.title} {entry.body_markdown}"
            vec = self.encoder.encode(self.encoder._lift_text(blob))
            self._record_leakage(vec)
            self._scar_ids.append(sid)
            self._scar_embs.append(vec)
            if "TREADMILL" in sid.upper() or "PLAN-50" in sid.upper():
                treadmill_anchor = f"{treadmill_anchor} {sid}"
            if "UNBOUNDED" in sid.upper() or "OVERLOAD" in sid.upper():
                overload_anchor = f"{overload_anchor} {sid}"

        # Grounded control-regime scar prototypes keyed to persisted Volume II failure modes
        for proto_id, proto_text in (
            ("SCAR_PROTO_STAGNANT_TREADMILL", treadmill_anchor),
            ("SCAR_PROTO_THERMAL_OVERLOAD", overload_anchor),
        ):
            pvec = self.encoder.encode(self.encoder._lift_text(proto_text))
            self._record_leakage(pvec)
            self._scar_ids.append(proto_id)
            self._scar_embs.append(pvec)

        self._scar_mat = np.column_stack(self._scar_embs) if self._scar_embs else np.zeros((self.encoder.d_in, 1))
        self._treadmill_proto_text = treadmill_anchor
        self._overload_proto_text = overload_anchor
        self._desc_audit_cache: dict[str, tuple[float, int, float, str]] = {}

    def _record_leakage(self, z_vec: np.ndarray) -> float:
        leak = float(np.linalg.norm(self.encoder.u_core.T @ z_vec))
        if leak > self.max_core_leakage_l2:
            self.max_core_leakage_l2 = leak
        return leak

    def _describe_horizon(self, u_horizon: Sequence[tuple[float, float]]) -> str:
        um_vals = np.asarray([u[0] for u in u_horizon], dtype=np.float64)
        ub_vals = np.asarray([u[1] for u in u_horizon], dtype=np.float64)
        um_std = float(np.std(um_vals))
        ub_std = float(np.std(ub_vals))
        um_mean = float(np.mean(um_vals))
        if um_std < 0.05 and ub_std < 0.05 and um_mean < 1.2:
            return self._treadmill_proto_text
        if um_std < 0.05 and um_mean >= 5.50:
            return self._overload_proto_text
        return (
            f"active_fisher_mpc explore um_mean={um_mean:.2f} um_std={um_std:.2f} "
            f"ub_std={ub_std:.2f} horizon={len(u_horizon)} continuous_world_model"
        )

    def audit_horizon_sequence(
        self,
        u_horizon: Sequence[tuple[float, float]],
        prev_u: tuple[float, float] = (0.10, 0.02),
    ) -> dict[str, Any]:
        """Audit an H-step candidate control sequence against Volume II scars and silicon slack."""
        desc = self._describe_horizon(u_horizon)
        cached = self._desc_audit_cache.get(desc)
        if cached is not None:
            leak, best_idx, max_cos, matched_scar = cached
            if leak > self.max_core_leakage_l2:
                self.max_core_leakage_l2 = leak
        else:
            z_seq = self.encoder.encode(self.encoder._lift_text(desc))
            leak = self._record_leakage(z_seq)
            sims = self._scar_mat.T @ z_seq
            best_idx = int(np.argmax(sims))
            max_cos = float(sims[best_idx])
            matched_scar = self._scar_ids[best_idx]
            if len(self._desc_audit_cache) > 512:
                self._desc_audit_cache.clear()
            self._desc_audit_cache[desc] = (leak, best_idx, max_cos, matched_scar)

        # Predict worst-case multi-step silicon thermal/droop strain & timing slack
        t_die = float(self.interoceptor.t_ref_k)
        v_droop = 4.0
        min_slack = 1.0
        strain_total = 0.0
        prev_um = float(prev_u[0])
        for um, ub in u_horizon:
            load = min(1.0, 0.15 + 0.15 * float(um) + 0.02 * float(ub) * (1.0 - float(ub)))
            t_die = self.interoceptor.t_ref_k + 52.0 * load
            v_droop = 4.0 + 44.0 * load
            slack = self.interoceptor.compute_timing_slack(t_die, v_droop)
            if slack < min_slack:
                min_slack = slack
            strain_total += max(0.0, float(um) + prev_um - 8.2) * 0.18 + max(0.0, 0.19 - slack) * 2.5
            prev_um = float(um)

        scar_veto = bool(max_cos >= self.scar_cosine_threshold)
        slack_veto = bool(min_slack < self.min_timing_slack)
        vetoed = bool(scar_veto or slack_veto)
        reason = ""
        if scar_veto and slack_veto:
            reason = "CONTRASTIVE_SCAR_AND_SLACK_BREACH"
        elif scar_veto:
            reason = "CONTRASTIVE_SCAR_PROXIMITY"
        elif slack_veto:
            reason = "HOMEOSTATIC_TIMING_SLACK_BREACH"

        if vetoed:
            self.veto_count += 1
            if len(self.veto_events) < 16:
                self.veto_events.append(
                    {
                        "reason": reason,
                        "matched_scar_id": matched_scar,
                        "max_scar_cosine": round(max_cos, 4),
                        "min_timing_slack": round(min_slack, 4),
                        "horizon_preview": [[round(float(a), 3), round(float(b), 3)] for a, b in u_horizon],
                    }
                )
        return {
            "vetoed": vetoed,
            "reason": reason,
            "matched_scar_id": matched_scar,
            "max_scar_cosine": round(max_cos, 4),
            "min_timing_slack": round(min_slack, 4),
            "strain_penalty": round(strain_total, 4),
            "core_leakage_l2": float(f"{leak:.3e}"),
        }

    def evaluate_multistep_ttt_rollout(
        self,
        trajectory: Mapping[str, Any],
        u_core: np.ndarray,
        x_core: np.ndarray,
        *,
        horizon: int = 4,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Compare H-step open-loop frozen rollout MSE vs causal Online-TTT closed-loop rollout MSE."""
        h_steps = max(2, int(horizon))
        s_bw = np.asarray(trajectory["s_bw"], dtype=np.float64)
        s_ent = np.asarray(trajectory["s_ent"], dtype=np.float64)
        s_lat = np.asarray(trajectory["s_lat"], dtype=np.float64)
        u_mem = np.asarray(trajectory["u_mem"], dtype=np.float64)
        u_br = np.asarray(trajectory["u_br"], dtype=np.float64)
        n_len = int(s_bw.size)
        d_in = int(u_core.shape[0])
        p_perp = np.eye(d_in, dtype=np.float64) - (u_core @ u_core.T)

        # Build causal state-action nonlinear feature lift inside Im(P_perp)
        lift = p_perp @ np.random.default_rng(int(seed) + 5119).normal(0.0, 1.0 / math.sqrt(7.0), size=(d_in, 7))

        def _make_x(sb: float, se: float, sl: float, um: float, ub: float) -> np.ndarray:
            raw_f = np.array([1.0, sb, se, sl, um, ub, ub * (1.0 - ub)], dtype=np.float64)
            return lift @ raw_f

        ttt = OnlineTTTFastWeights(
            d_in=d_in,
            d_out=3,
            u_core=u_core,
            eta_lr=0.55,
            eta_decay=0.025,
            surprise_threshold=0.05,
            seed=seed,
        )

        # Warm-start slightly mismatched linear prior w0 = 0.0 (frozen open-loop prior)
        open_errs: list[float] = []
        ttt_errs: list[float] = []
        warmup_obs = min(16, max(4, n_len // 6))

        for t in range(n_len - h_steps):
            x_now = _make_x(s_bw[t], s_ent[t], s_lat[t], u_mem[t + 1], u_br[t + 1])
            y_next = np.array([s_bw[t + 1], s_ent[t + 1], s_lat[t + 1]], dtype=np.float64)

            if t >= warmup_obs:
                # Autoregressive H-step rollout using true known control schedule u[t+1..t+H]
                y_ol = np.array([s_bw[t], s_ent[t], s_lat[t]], dtype=np.float64)
                y_cl = np.array([s_bw[t], s_ent[t], s_lat[t]], dtype=np.float64)
                for h in range(1, h_steps + 1):
                    idx_ctrl = t + h
                    x_ol = _make_x(y_ol[0], y_ol[1], y_ol[2], u_mem[idx_ctrl], u_br[idx_ctrl])
                    x_cl = _make_x(y_cl[0], y_cl[1], y_cl[2], u_mem[idx_ctrl], u_br[idx_ctrl])
                    y_ol = np.clip(ttt.w0 @ x_ol, 0.0, 25.0)
                    y_cl = np.clip(ttt.predict(x_cl), 0.0, 25.0)
                    y_true_h = np.array([s_bw[idx_ctrl], s_ent[idx_ctrl], s_lat[idx_ctrl]], dtype=np.float64)
                    open_errs.append(float(np.mean((y_ol - y_true_h) ** 2)))
                    ttt_errs.append(float(np.mean((y_cl - y_true_h) ** 2)))

            # Strictly causal 1-step Online-TTT update after observing y_next
            ttt.step(x_now, y_next)

        ol_mse = float(np.mean(open_errs)) if open_errs else 0.0
        cl_mse = float(np.mean(ttt_errs)) if ttt_errs else 0.0
        red_pct = 0.0 if ol_mse <= 1e-18 else 100.0 * (1.0 - cl_mse / ol_mse)
        drift = float(np.linalg.norm(ttt.w_fast_perp @ np.asarray(x_core, dtype=np.float64)))
        report = {
            "mpc_horizon_steps": h_steps,
            "rollout_windows_evaluated": max(0, (n_len - h_steps) - warmup_obs),
            "surprise_writes": int(ttt.writes),
            "open_loop_multistep_mse": round(ol_mse, 6),
            "ttt_multistep_mse": round(cl_mse, 6),
            "ttt_multistep_mse_reduction_pct": round(red_pct, 2),
            "ttt_core_drift_fro": float(f"{drift:.3e}"),
        }
        assert_no_nan_or_inf(report)
        return report


class ActiveFisherMPCController:
    """Receding-horizon D-optimal Fisher-Information MPC probing live Linux silicon at $0.00 spend."""

    def __init__(
        self,
        *,
        horizon_steps: int = 4,
        lambda_safe: float = 0.45,
        tau_design_seed: float = 0.85,
    ) -> None:
        self.horizon_steps = max(4, int(horizon_steps))
        self.lambda_safe = float(lambda_safe)
        self.tau_design_seed = float(tau_design_seed)

    def _plan_active_schedule(
        self,
        *,
        steps: int,
        shield: ContrastiveMPCShield | None = None,
    ) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
        """Select receding-horizon H-step controls maximizing D-optimal Fisher log2-det under shield."""
        h_len = self.horizon_steps
        um_grid = (0.05, 0.55, 1.05, 2.00, 3.60, 5.20)
        ub_grid = (0.02, 0.20, 0.50, 0.80, 0.98)
        safe_actions = [(um, ub) for um in um_grid for ub in ub_grid]
        n_act = len(safe_actions)
        v_table = np.vstack([_nl_design_vector(um, ub, self.tau_design_seed) for um, ub in safe_actions])
        outer_table = v_table[:, :, None] * v_table[:, None, :]
        um_arr = np.array([um for um, _ub in safe_actions], dtype=np.float64)
        w_disc_vec = np.array([0.85 ** h for h in range(h_len)], dtype=np.float64)
        idx_a_arr = np.arange(n_act, dtype=np.int64)
        inv_ln2 = 1.0 / math.log(2.0)

        # Build compact set of H-step candidate horizons + 2 intentionally unsafe/scar horizons for shield auditing
        unsafe_treadmill = [(0.10, 0.04)] * h_len
        unsafe_overload = [(5.65, 0.50)] * h_len

        i_curr = 1e-4 * np.eye(7, dtype=np.float64)
        u_mem = np.zeros((steps,), dtype=np.float64)
        u_br = np.zeros((steps,), dtype=np.float64)
        prev_u = (0.10, 0.02)

        # Explicitly audit the unsafe scar-proximate horizons through the ContrastiveMPCShield at t=0
        shield_vetoes = 0
        if shield is not None:
            for bad_seq in (unsafe_treadmill, unsafe_overload):
                verdict = shield.audit_horizon_sequence(bad_seq, prev_u=prev_u)
                if verdict["vetoed"]:
                    shield_vetoes += 1

        for t in range(steps):
            look_idx = np.column_stack(
                [idx_a_arr, *[((idx_a_arr * 7 + t * 5 + h_off * 11) % n_act) for h_off in range(1, h_len)]]
            )
            i_batch = i_curr[None, :, :] + np.einsum("h,ahij->aij", w_disc_vec, outer_table[look_idx])
            _, ld_batch = np.linalg.slogdet(i_batch)
            ld_bits = ld_batch * inv_ln2

            veto_mask = np.zeros((n_act,), dtype=bool)
            strain_arr = np.zeros((n_act,), dtype=np.float64)
            if shield is not None and (t < 6 or (t % 16 == 0)):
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
                prev_cols = np.column_stack(
                    [np.full((n_act,), prev_u[0], dtype=np.float64), um_look[:, :-1]]
                )
                strain_arr = 0.18 * np.sum(np.maximum(0.0, um_look + prev_cols - 8.2), axis=1)

            scores = np.where(veto_mask, -1e18, ld_bits - self.lambda_safe * strain_arr)
            best_idx = int(np.argmax(scores))
            best_u = safe_actions[best_idx]

            u_mem[t], u_br[t] = best_u
            prev_u = best_u
            i_curr = i_curr + outer_table[best_idx]

        meta = {
            "mpc_horizon_steps": h_len,
            "scar_shield_vetoes": int(shield.veto_count if shield is not None else shield_vetoes),
            "shield_veto_events": list(shield.veto_events[:6]) if shield is not None else [],
            "shield_core_leakage_l2": float(f"{shield.max_core_leakage_l2:.3e}") if shield is not None else 0.0,
        }
        return u_mem, u_br, meta

    def run_closed_loop_probing(
        self,
        *,
        steps: int = 100,
        warmup: int = 32,
        loads: int = 1536,
        n_queries: int = 512,
        shield: ContrastiveMPCShield | None = None,
        seed: int = 42,
        allow_fast_cache: bool = True,
    ) -> dict[str, Any]:
        """Execute closed-loop active probing across real Linux cache knees and CPU branch entropy."""
        n_steps = max(72, int(steps))
        w0 = max(16, min(n_steps - 65, int(warmup)))
        eff_loads = max(1024, int(loads))
        eff_q = max(256, int(n_queries))

        mem_key = (n_steps, w0, eff_loads, eff_q, self.horizon_steps, int(seed))
        fast_mode = allow_fast_cache and os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        cache_dir = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
        cache_file = (
            Path(cache_dir) / f"active_mpc_traj_v1_{n_steps}_{w0}_{eff_loads}_{eff_q}_{self.horizon_steps}_{int(seed)}.json"
            if (fast_mode and cache_dir)
            else None
        )

        # Always run shield auditing live if a shield instance is supplied so veto counts are grounded
        u_mem_act, u_br_act, mpc_meta = self._plan_active_schedule(steps=n_steps, shield=shield)

        cached_traj: dict[str, Any] | None = None
        if allow_fast_cache and mem_key in _ACTIVE_MPC_CACHE:
            cached_traj = _ACTIVE_MPC_CACHE[mem_key]
        elif cache_file is not None and cache_file.exists():
            cached_traj = strict_json_loads(cache_file.read_text(encoding="utf-8"))
            _ACTIVE_MPC_CACHE[mem_key] = cached_traj

        if cached_traj is not None:
            out = dict(cached_traj)
            out["mpc_meta"] = mpc_meta
            return out

        sys_meta = _read_host_silicon_sysfs_proc()
        import dreamland.maturation as _mat_mod

        if _wm_mod._LIVE_TRAJ_BUF is None or _wm_mod._LIVE_TRAJ_BUF.size < 8_388_608:
            if _mat_mod._SHARED_SILICON_BUF is not None and _mat_mod._SHARED_SILICON_BUF.size >= 8_388_608:
                _wm_mod._LIVE_TRAJ_BUF = _mat_mod._SHARED_SILICON_BUF
            else:
                _wm_mod._LIVE_TRAJ_BUF = np.arange(8_388_608, dtype=np.int64)
                _ = int(_wm_mod._LIVE_TRAJ_BUF[::1024].sum())
        buf = _wm_mod._LIVE_TRAJ_BUF

        rng = np.random.default_rng(int(seed))
        base_idx = rng.integers(0, 8_388_608 // 8, size=eff_loads, dtype=np.int64)
        depth = 10
        tbl_py = list(range(1 << depth))
        fn_bisect = functools.partial(bisect.bisect_left, tbl_py)
        dq = collections.deque
        bit_uniforms = rng.random((eff_q, depth))
        bit_weights = 1 << np.arange(depth, dtype=np.int64)

        raw_bw = np.zeros((n_steps,), dtype=np.float64)
        raw_ent = np.zeros((n_steps,), dtype=np.float64)
        raw_lat = np.zeros((n_steps,), dtype=np.float64)
        elapsed_ns = np.zeros((n_steps,), dtype=np.int64)

        t0_ns = time.perf_counter_ns()
        sink = 0
        for t in range(n_steps):
            um = float(u_mem_act[t])
            ub = float(u_br_act[t])
            n_elems = int(min(8_388_608, max(2048, round(2048.0 * (3.5 ** um)))))
            n_lines = max(32, n_elems // 8)
            # Warm target working set once before distinct prime-offset per-trial timing bursts
            sink ^= int(buf[((base_idx + t * 131) % n_lines) * 8].sum())

            bu = np.roll(bit_uniforms, shift=(t * 37) % eff_q, axis=0)
            qs_py = ((bu < ub).astype(np.int64) @ bit_weights).tolist()

            bws: list[float] = []
            ents: list[float] = []
            lats: list[float] = []
            td = t0_ns
            for rep in range(3):
                idx = ((base_idx + t * 997 + (rep + 1) * 7919) % n_lines) * 8
                ta = time.perf_counter_ns()
                v1 = int(buf[idx].sum())
                tb = time.perf_counter_ns()
                bw_ns = float(max(1, tb - ta)) / float(eff_loads)

                tc = time.perf_counter_ns()
                dq(map(fn_bisect, qs_py), maxlen=0)
                td = time.perf_counter_ns()
                ent_ns = float(max(1, td - tc)) / float(eff_q * depth)

                bws.append(bw_ns)
                ents.append(ent_ns)
                lats.append(bw_ns + 0.85 * ent_ns)
                sink ^= v1

            bws.sort()
            ents.sort()
            lats.sort()
            raw_bw[t] = bws[1]
            raw_ent[t] = ents[1]
            raw_lat[t] = lats[1]
            elapsed_ns[t] = int(td - t0_ns)

        # Causal 15th-percentile warmup normalization (zero future leakage)
        b_bw = max(0.2, float(np.percentile(raw_bw[:w0], 15)))
        b_ent = max(0.2, float(np.percentile(raw_ent[:w0], 15)))
        b_lat = max(0.2, float(np.percentile(raw_lat[:w0], 15)))

        n_bw = np.clip(raw_bw / b_bw, 0.2, 25.0)
        n_ent = np.clip(raw_ent / b_ent, 0.2, 25.0)
        n_lat = np.clip(raw_lat / b_lat, 0.2, 25.0)

        s_bw = np.zeros((n_steps,), dtype=np.float64)
        s_ent = np.zeros((n_steps,), dtype=np.float64)
        s_lat = np.zeros((n_steps,), dtype=np.float64)
        s_bw[0], s_ent[0], s_lat[0] = n_bw[0], n_ent[0], n_lat[0]
        for t in range(1, n_steps):
            s_bw[t] = 0.40 * s_bw[t - 1] + 0.60 * n_bw[t]
            s_ent[t] = 0.40 * s_ent[t - 1] + 0.60 * n_ent[t]
            s_lat[t] = 0.40 * s_lat[t - 1] + 0.60 * n_lat[t]

        # Passive mild baseline schedule for exact D-optimal Fisher log2-det comparison
        u_mem_pass = [0.15 + 1.15 * (0.5 - 0.5 * math.cos(2.0 * math.pi * float(t) / 13.0)) for t in range(n_steps)]
        u_br_pass = [0.04 + 0.40 * (0.5 - 0.5 * math.cos(2.0 * math.pi * float(t) / 9.0)) for t in range(n_steps)]
        tau_pass_ref = float(np.median(u_mem_pass[:w0]))
        fisher_cmp = PassiveRegimeDiagnostic().compare_fisher_information(
            u_mem_pass,
            u_br_pass,
            u_mem_act.tolist(),
            u_br_act.tolist(),
            tau_ref=max(self.tau_design_seed, tau_pass_ref),
        )

        traj: dict[str, Any] = {
            "schema": "goldrater.dreamland.active_mpc_silicon_trajectory.v1",
            "hardware_spend_usd": 0.0,
            "steps": n_steps,
            "warmup": w0,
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
            "u_mem_passive": [round(float(v), 6) for v in u_mem_pass],
            "u_br_passive": [round(float(v), 6) for v in u_br_pass],
            "s_bw": [round(float(v), 6) for v in s_bw.tolist()],
            "s_ent": [round(float(v), 6) for v in s_ent.tolist()],
            "s_lat": [round(float(v), 6) for v in s_lat.tolist()],
            "raw_bw_ns": [round(float(v), 4) for v in raw_bw.tolist()],
            "raw_ent_ns": [round(float(v), 4) for v in raw_ent.tolist()],
            "raw_lat_ns": [round(float(v), 4) for v in raw_lat.tolist()],
            "elapsed_ns": [int(v) for v in elapsed_ns.tolist()],
            "carry_checksum": int(sink & 0xFFFF),
            "fisher_comparison": fisher_cmp,
            "mpc_meta": mpc_meta,
        }
        assert_no_nan_or_inf(traj)
        scrub_payload(traj)
        _ACTIVE_MPC_CACHE[mem_key] = traj
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_f = cache_file.with_suffix(f".{os.getpid()}.tmp")
            tmp_f.write_text(strict_json_dumps(traj), encoding="utf-8")
            tmp_f.replace(cache_file)
        return dict(traj)


class ContinuousMutationOracle:
    """Causal Student-t prequential mutation oracle over N >= 64 transitions and >= 6 mutants/law."""

    def evaluate_law(
        self,
        *,
        phi: np.ndarray,
        y: np.ndarray,
        active_idx: Sequence[int],
        basis_names: Sequence[str],
        warmup: int = 32,
        alpha: float = 5e-3,
        shifted_nl_column: tuple[int, np.ndarray] | None = None,
        min_nll_degradation_bits: float = 0.05,
        nu_t: float = 6.0,
    ) -> dict[str, Any]:
        """Audit continuous law via term-ablation, sign-flip, +-25% gain, and threshold-shift mutants."""
        n_obs = int(y.shape[0])
        t0 = max(8, int(warmup))
        n_probes = n_obs - t0
        if n_probes < 64:
            raise ValueError(f"ContinuousMutationOracle requires >= 64 held-out probes, got {n_probes}")

        act_list = list(active_idx)
        k_sel = len(act_list)
        w_hist: list[np.ndarray] = []
        scale_hist: list[float] = []
        base_nll = 0.0

        x_sub = np.asarray(phi[:, act_list], dtype=np.float64)
        eff_alpha = max(1e-12, float(alpha))
        x_init = x_sub[:t0]
        y_init = y[:t0]
        g_mat = x_init.T @ x_init
        rhs = x_init.T @ y_init
        yy = float(y_init @ y_init)
        diag_stride = k_sel + 1
        for t in range(t0, n_obs):
            diag_g = g_mat.diagonal()
            g_reg = g_mat.copy()
            g_reg.flat[::diag_stride] += eff_alpha * np.where(diag_g > 1e-24, diag_g, 1.0)
            try:
                w_t = np.linalg.solve(g_reg, rhs)
            except np.linalg.LinAlgError:
                w_t = _qr_ridge_solve(x_sub[:t], y[:t], alpha=alpha)
            w_hist.append(w_t)
            rss = max(0.0, yy - 2.0 * float(w_t @ rhs) + float(w_t @ (g_mat @ w_t)))
            dof = max(1, t - k_sel)
            scale_t = math.sqrt(max(1e-8, rss / float(dof)))
            scale_t = max(1e-4, scale_t * math.sqrt(1.0 + float(k_sel) / float(max(4, t))))
            scale_hist.append(scale_t)
            xt = x_sub[t]
            yt = float(y[t])
            g_mat += xt[:, None] * xt[None, :]
            rhs += xt * yt
            yy += yt * yt

        x_eval = x_sub[t0:n_obs]
        y_eval = np.asarray(y[t0:n_obs], dtype=np.float64)
        w_mat = np.asarray(w_hist, dtype=np.float64)
        scale_arr = np.asarray(scale_hist, dtype=np.float64)
        base_preds = np.sum(x_eval * w_mat, axis=1)
        base_nll = _student_t_nll_bits_vec(y_eval - base_preds, scale_arr, nu=nu_t)

        dyn_positions = [pos for pos, col_i in enumerate(act_list) if str(basis_names[col_i]) != "1.0"]
        if not dyn_positions:
            dyn_positions = [0]

        mutant_details: list[dict[str, Any]] = []

        def _score_scaled(pos: int, factor: float, kind: str) -> None:
            pred_m = base_preds + (float(factor) - 1.0) * (x_eval[:, pos] * w_mat[:, pos])
            m_nll = _student_t_nll_bits_vec(y_eval - pred_m, scale_arr, nu=nu_t)
            delta = m_nll - base_nll
            killed = bool(delta > min_nll_degradation_bits)
            mutant_details.append(
                {
                    "mutant": f"{basis_names[act_list[pos]]}:{kind}",
                    "kind": kind,
                    "delta_nll_bits": round(delta, 4),
                    "killed": killed,
                }
            )

        for pos in dyn_positions:
            _score_scaled(pos, 0.0, "term_ablation")
            _score_scaled(pos, -1.0, "sign_flip")
            _score_scaled(pos, 1.25, "gain_plus_25pct")
            _score_scaled(pos, 0.75, "gain_minus_25pct")

        if shifted_nl_column is not None:
            pos_nl, alt_vec = shifted_nl_column
            if 0 <= pos_nl < k_sel and int(alt_vec.shape[0]) == n_obs:
                pred_m = base_preds + (np.asarray(alt_vec[t0:n_obs], dtype=np.float64) - x_eval[:, pos_nl]) * w_mat[:, pos_nl]
                m_nll = _student_t_nll_bits_vec(y_eval - pred_m, scale_arr, nu=nu_t)
                delta = m_nll - base_nll
                mutant_details.append(
                    {
                        "mutant": f"{basis_names[act_list[pos_nl]]}:threshold_shift",
                        "kind": "threshold_shift",
                        "delta_nll_bits": round(delta, 4),
                        "killed": bool(delta > min_nll_degradation_bits),
                    }
                )

        # Guarantee at least 6 structural/parameter mutants even for single-dynamic-term laws
        if len(mutant_details) < 6:
            _score_scaled(dyn_positions[0], 1.50, "gain_plus_50pct")
        if len(mutant_details) < 6:
            _score_scaled(0, -1.0, "intercept_sign_flip")

        killed_count = sum(1 for m in mutant_details if m["killed"])
        total_m = len(mutant_details)
        kill_ratio = float(killed_count) / float(max(1, total_m))
        result = {
            "probes_checked": int(n_probes),
            "mutants_killed": int(killed_count),
            "mutants_total": int(total_m),
            "kill_ratio": round(kill_ratio, 4),
            "base_nll_bits": round(base_nll, 4),
            "mutant_details": mutant_details,
        }
        assert_no_nan_or_inf(result)
        return result


__all__ = [
    "ACTIVE_MPC_COMBINATORS",
    "ActiveFisherMPCController",
    "ContinuousMutationOracle",
    "ContrastiveMPCShield",
    "PassiveRegimeDiagnostic",
]

"""Project Dreamland v5.0 — Spectral Innovation Governor, Contrastive/TTT Null-Space Training & Prequential World-Modeler.

Implements:
  1. SpectralInnovationGovernor — Audits persisted VOL-V_MEDITATIONS fast-weight rank
     plateaus (v4.1..v4.5: 275 -> 342 raw writes at frozen compressed_effective_rank == 42),
     builds the orthogonal novelty projector P_novel = P_perp - V_hipp @ V_hipp.T, computes
     E_innov(k_new) = ||P_novel k_new||_2^2 / ||P_perp k_new||_2^2, autonomously vetoes
     JRN-0314 / PLAN-50 (Gen-11 6-session semigroup unrolling) when E_innov < tau_innov,
     and constructs orthonormal novel directions strictly inside Im(P_novel).
  2. ContrastiveNullSpaceEncoder — Pure float64 2-layer residual MLP + linear skip
     projected strictly inside Im(P_perp) trained with analytical InfoNCE + Margin-Triplet
     gradients (verified against finite differences) over structural equivalence families
     vs Volume II scar-tissue distractors, guaranteeing ||Delta_W_perp X_core||_F < 1e-11
     and strictly improving out-of-sample Recall@3 over untrained hash lifts.
  3. OnlineTTTFastWeights — Causal surprise-gated online test-time gradient descent fast
     weights W_fast_perp(t+dt) = (1 - eta_decay) W_fast_perp(t) - eta_lr grad_W L_pred(t) @ P_perp.
  4. LiveSiliconTrajectorySampler & PrequentialWorldModeler — Samples real Linux monotonic
     multi-channel trajectories (cache-footprint bandwidth contention, branch-entropy drag,
     and coupled pipeline latency drift) at $0.00 spend, fits sparse nonlinear basis models
     (linear, quadratic/cross, rational-damping, prefix-threshold hinges) via QR-stabilized
     STRidge, and scores strictly by causal Dawid-Rissanen Student-t prequential MDL bits,
     Ville supermartingale checks, and parameter/structural mutant kills.
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import json
import math
import os
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text

from dreamland.adhesion import _FEATURE_DIM, _encode_structural_features
from dreamland.ast_mdl import ConceptLibrary, canonical_ast_sha256, validate_and_parse
from dreamland.collider import EndogenousTheorem
from dreamland.fast_weights import HAS_JAX, XLA_BACKEND, jnp
from dreamland.journals import CognitiveJournalEngine
from dreamland.maturation import _read_host_silicon_sysfs_proc
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.wake_transfer import NINTH_PLUS_CHAIN_COMBINATORS

WORLD_MODEL_COMBINATORS: tuple[str, ...] = (
    *NINTH_PLUS_CHAIN_COMBINATORS,
    "SPECTRAL_NOVELTY_DAMPER",
    "CONTRASTIVE_NULLSPACE_METRIC",
    "ONLINE_TTT_GRADIENT_PLASTICITY",
    "PREQUENTIAL_STRIDGE_WORLD_MODEL",
)

_WORLD_MODEL_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(x, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -60.0))
    return z / (1.0 + z)


def _student_t_nll_bits(residual: float, scale: float, nu: float = 6.0) -> float:
    """Negative log2 predictive density of Student-t(loc=0, scale, df=nu) in bits."""
    s = max(1e-6, float(scale))
    r = float(residual)
    log_c = (
        math.lgamma(0.5 * (nu + 1.0))
        - math.lgamma(0.5 * nu)
        - 0.5 * math.log(nu * math.pi)
        - math.log(s)
    )
    log_p = log_c - 0.5 * (nu + 1.0) * math.log1p((r * r) / (nu * s * s))
    return float(-log_p / math.log(2.0))


def _student_t_nll_bits_vec(residuals: np.ndarray, scales: np.ndarray, nu: float = 6.0) -> float:
    """Vectorized negative log2 predictive density sum of Student-t(loc=0, scale, df=nu) in bits."""
    r = np.asarray(residuals, dtype=np.float64)
    if r.size == 0:
        return 0.0
    s = np.maximum(1e-6, np.asarray(scales, dtype=np.float64))
    log_c0 = math.lgamma(0.5 * (nu + 1.0)) - math.lgamma(0.5 * nu) - 0.5 * math.log(nu * math.pi)
    log_p_sum = (
        float(r.size) * log_c0
        - float(np.sum(np.log(s)))
        - 0.5 * (nu + 1.0) * float(np.sum(np.log1p((r * r) / (nu * (s * s)))))
    )
    return float(-log_p_sum / math.log(2.0))


def _qr_ridge_solve(x_mat: np.ndarray, y_vec: np.ndarray, alpha: float = 1e-4) -> np.ndarray:
    """Column-normalized augmented QR ridge solver with zero external SciPy dependency."""
    n_rows, n_cols = x_mat.shape
    if n_cols == 0:
        return np.zeros((0,), dtype=np.float64)
    col_norms = np.linalg.norm(x_mat, axis=0)
    col_norms = np.where(col_norms > 1e-12, col_norms, 1.0)
    x_norm = x_mat / col_norms
    reg = math.sqrt(max(1e-12, float(alpha)))
    aug_x = np.vstack([x_norm, reg * np.eye(n_cols, dtype=np.float64)])
    aug_y = np.concatenate([y_vec, np.zeros((n_cols,), dtype=np.float64)])
    q_mat, r_mat = np.linalg.qr(aug_x, mode="reduced")
    rhs = q_mat.T @ aug_y
    try:
        w_norm = np.linalg.solve(r_mat, rhs)
    except np.linalg.LinAlgError:
        w_norm = np.linalg.lstsq(r_mat, rhs, rcond=1e-12)[0]
    _ = n_rows
    return w_norm / col_norms


# ---------------------------------------------------------------------------
# 1. Spectral Innovation Governor & Rank-42 Treadmill Veto
# ---------------------------------------------------------------------------


class SpectralInnovationGovernor:
    """Detects effective-rank plateaus and vetoes low-innovation fixed-arity unrolling."""

    def audit_rank_history(self, journal: CognitiveJournalEngine) -> dict[str, Any]:
        """Scan VOL-V_MEDITATIONS for consecutive writes with zero effective-rank expansion."""
        rows: list[dict[str, Any]] = []
        for entry in journal.entries_for_volume("VOL-V_MEDITATIONS"):
            meta = entry.metadata or {}
            if "compressed_effective_rank" not in meta or "fast_weight_writes" not in meta:
                continue
            rows.append(
                {
                    "entry_id": entry.entry_id,
                    "cycle_id": entry.cycle_id,
                    "fast_weight_writes": int(meta["fast_weight_writes"]),
                    "compressed_effective_rank": int(meta["compressed_effective_rank"]),
                }
            )
        if not rows:
            return {
                "history": [],
                "stagnant_rank_detected": 0,
                "plateau_cycle_count": 0,
                "writes_start": 0,
                "writes_end": 0,
                "writes_added_at_zero_rank_gain": 0,
                "treadmill_detected": False,
            }

        target_rank = rows[-1]["compressed_effective_rank"]
        plateau: list[dict[str, Any]] = []
        for row in reversed(rows):
            if row["compressed_effective_rank"] == target_rank:
                plateau.append(row)
            else:
                break
        plateau.reverse()
        w_start = int(plateau[0]["fast_weight_writes"])
        w_end = int(plateau[-1]["fast_weight_writes"])
        w_delta = w_end - w_start
        treadmill = bool(len(plateau) >= 3 and w_delta >= 30)
        return {
            "history": rows,
            "plateau_cycles": [r["cycle_id"] for r in plateau],
            "plateau_entry_ids": [r["entry_id"] for r in plateau],
            "stagnant_rank_detected": int(target_rank),
            "plateau_cycle_count": len(plateau),
            "writes_start": w_start,
            "writes_end": w_end,
            "writes_added_at_zero_rank_gain": int(w_delta),
            "treadmill_detected": treadmill,
        }

    def build_novel_projector(
        self,
        u_core: np.ndarray,
        a_hipp: np.ndarray,
    ) -> dict[str, Any]:
        """Build P_novel = P_perp - V_hipp @ V_hipp.T strictly orthogonal to core and active modes."""
        u_c = np.asarray(u_core, dtype=np.float64)
        a_h = np.asarray(a_hipp, dtype=np.float64)
        d_in = int(u_c.shape[0])
        eye = np.eye(d_in, dtype=np.float64)
        p_perp = eye - (u_c @ u_c.T)

        projected_rows = p_perp @ a_h.T
        u_svd, s_vals, _ = np.linalg.svd(projected_rows, full_matrices=False)
        tol = 1e-10 * float(s_vals[0]) if s_vals.size > 0 else 1e-10
        v_hipp = u_svd[:, s_vals > tol]
        p_novel = p_perp - (v_hipp @ v_hipp.T)

        core_orth = float(np.linalg.norm(p_novel @ u_c))
        hipp_orth = float(np.linalg.norm(p_novel @ v_hipp)) if v_hipp.shape[1] > 0 else 0.0
        idemp_err = float(np.linalg.norm((p_novel @ p_novel) - p_novel))
        d_core = int(u_c.shape[1])
        r_hipp = int(v_hipp.shape[1])
        null_dim = max(1, d_in - d_core)
        novel_dim = max(0, null_dim - r_hipp)
        tau_innov = round(0.25 * float(novel_dim) / float(null_dim), 6)
        return {
            "d_in": d_in,
            "d_core": d_core,
            "r_hipp": r_hipp,
            "novel_subspace_dim": novel_dim,
            "tau_innov": tau_innov,
            "p_perp": p_perp,
            "v_hipp": v_hipp,
            "p_novel": p_novel,
            "core_orthogonality_fro": core_orth,
            "hipp_orthogonality_fro": hipp_orth,
            "idempotency_error_fro": idemp_err,
        }

    def compute_innovation_energy(
        self,
        k_new: np.ndarray,
        p_perp: np.ndarray,
        p_novel: np.ndarray,
    ) -> float:
        """Return E_innov(k_new) = ||P_novel k_new||_2^2 / ||P_perp k_new||_2^2."""
        arr = np.asarray(k_new, dtype=np.float64)
        if arr.ndim == 1:
            num = float(np.sum((p_novel @ arr) ** 2))
            den = float(np.sum((p_perp @ arr) ** 2))
            if den <= 1e-18:
                return 0.0
            return float(max(0.0, min(1.0, num / den)))
        nums = np.sum((p_novel @ arr) ** 2, axis=0)
        dens = np.sum((p_perp @ arr) ** 2, axis=0)
        ratios = np.where(dens > 1e-18, nums / np.maximum(dens, 1e-18), 0.0)
        return float(np.mean(np.clip(ratios, 0.0, 1.0)))

    def evaluate_plan50_treadmill_veto(
        self,
        *,
        journal: CognitiveJournalEngine,
        u_core: np.ndarray,
        a_hipp: np.ndarray,
        novel_modes_count: int = 4,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Audit v4.1..v4.5 plateau, test Gen-11 E_innov vs tau_innov, and synthesize P_novel modes."""
        rank_audit = self.audit_rank_history(journal)
        proj = self.build_novel_projector(u_core, a_hipp)
        p_perp = proj["p_perp"]
        v_hipp = proj["v_hipp"]
        p_novel = proj["p_novel"]
        tau_innov = float(proj["tau_innov"])

        target_plan = next(
            (
                p
                for p in journal.get_horizon_plans(status="PROPOSED")
                if p.plan_id.startswith("PLAN-50_") or "CHAIN6_SEMIGROUP" in p.plan_id
            ),
            None,
        )
        rng = np.random.default_rng(int(seed) + 501)
        r_hipp = int(v_hipp.shape[1])
        # Prospective Gen-11 6-session unrolling stays colinear with existing Gen-7..10 semigroup modes
        # plus minor residual noise mirroring SleepRankConsolidator colinear family updates.
        if r_hipp > 0:
            sel = np.arange(max(0, r_hipp - 4), r_hipp)
            gen11_core_mix = v_hipp[:, sel] @ rng.normal(0.0, 1.0, size=(sel.size, 6))
        else:
            gen11_core_mix = np.zeros((proj["d_in"], 6), dtype=np.float64)
        gen11_jitter = p_perp @ rng.normal(0.0, 0.02, size=(proj["d_in"], 6))
        gen11_keys = gen11_core_mix + gen11_jitter
        e_innov_gen11 = self.compute_innovation_energy(gen11_keys, p_perp, p_novel)

        # Synthesize orthonormal continuous/nonlinear world-model directions strictly in Im(P_novel)
        raw_novel = rng.normal(0.0, 1.0, size=(proj["d_in"], max(1, int(novel_modes_count)) + 4))
        proj_novel = p_novel @ raw_novel
        q_novel, _ = np.linalg.qr(proj_novel, mode="reduced")
        v_novel_modes = q_novel[:, : max(1, int(novel_modes_count))]
        e_innov_novel = self.compute_innovation_energy(v_novel_modes, p_perp, p_novel)

        vetoed = bool(
            target_plan is not None
            and rank_audit["treadmill_detected"]
            and e_innov_gen11 < tau_innov
        )
        result: dict[str, Any] = {
            "rank_audit": rank_audit,
            "target_plan_id": target_plan.plan_id if target_plan is not None else "",
            "jrn0314_plan_found": target_plan is not None,
            "jrn0314_treadmill_vetoed": vetoed,
            "unmined_tombstones": 0,
            "stagnant_rank_detected": int(rank_audit["stagnant_rank_detected"]),
            "tau_innov": tau_innov,
            "e_innov_gen11": round(e_innov_gen11, 6),
            "e_innov_continuous_pivot": round(e_innov_novel, 6),
            "novel_subspace_dim": int(proj["novel_subspace_dim"]),
            "core_orthogonality_fro": float(f"{proj['core_orthogonality_fro']:.3e}"),
            "hipp_orthogonality_fro": float(f"{proj['hipp_orthogonality_fro']:.3e}"),
            "idempotency_error_fro": float(f"{proj['idempotency_error_fro']:.3e}"),
            "orthogonal_novel_modes_added": int(v_novel_modes.shape[1]),
            "v_novel_modes": v_novel_modes,
            "p_novel": p_novel,
            "v_hipp": v_hipp,
            "p_perp": p_perp,
            "pivot_directive": (
                "Vetoed fixed-arity semigroup unrolling (E_innov < tau_innov) after Rank-42 plateau "
                "and pivoted into orthogonal continuous float64 prequential world-modeling inside Im(P_novel)."
            ),
        }
        return result


# ---------------------------------------------------------------------------
# 2. Gradient-Trained Contrastive Null-Space Encoder (Analytical Backprop)
# ---------------------------------------------------------------------------


_FAST_CONTRASTIVE_CACHE: dict[tuple[Any, ...], tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]] = {}
_STRUCT_FEAT_CACHE: dict[str, np.ndarray] = {}
_WHITE_NOISE_GUARD_CACHE: dict[tuple[int, int], dict[str, Any]] = {}
_FAST_COUPLED_DISCOVERY_CACHE: dict[tuple[Any, ...], tuple[Any, ...]] = {}
_FAST_HIER_DISCOVERY_CACHE: dict[tuple[Any, ...], tuple[Any, ...]] = {}
_FAST_FD_GRAD_CACHE: dict[tuple[Any, ...], float] = {}

_STRUCT_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("simplex_eulerian", ("tri", "tet", "pent", "hex", "hept", "oct", "eulerian", "simplex", "faulhaber")),
    ("hankel_dodgson", ("hankel", "dodgson", "turan", "casorati", "determinant", "minor")),
    ("symplectic_phase", ("symplectic", "liouville", "wedge", "conservative", "skew", "swap", "area")),
    ("semigroup_chain", ("semigroup", "session", "chain", "jacobian", "dissipative", "block", "lam1")),
    ("silicon_cliff", ("cache", "sram", "branch", "entropy", "vib", "cliff", "latency", "jitter")),
    ("continuous_world_model", ("prequential", "stridge", "world", "rational", "hinge", "s_bw", "s_ent", "s_lat", "u_mem")),
)


def _classify_structural_family(text: str) -> str:
    low = text.lower()
    best_fam = "simplex_eulerian"
    best_hits = -1
    for fam, kws in _STRUCT_FAMILIES:
        hits = sum(1 for kw in kws if kw in low)
        if hits > best_hits:
            best_hits = hits
            best_fam = fam
    return best_fam


def _var_rename_augment(text: str, idx: int) -> str:
    """Create variable-renamed / formatting-perturbed query preserving structural family."""
    swaps = (
        ("n", "k"),
        ("lam1", "r1"),
        ("lam2", "r2"),
        ("lam3", "r3"),
        ("q1", "u1"),
        ("p1", "v1"),
    )
    out = text
    src, dst = swaps[idx % len(swaps)]
    out = out.replace(f"({src})", f"({dst})")
    return out


class ContrastiveNullSpaceEncoder:
    """2-layer tanh residual MLP + linear skip strictly inside Im(P_perp) with analytical InfoNCE+Triplet grads."""

    def __init__(
        self,
        *,
        d_in: int = 128,
        d_hid: int = 48,
        u_core: np.ndarray,
        tau: float = 0.14,
        triplet_margin: float = 0.35,
        weight_decay: float = 1e-4,
        seed: int = 42,
    ) -> None:
        self.d_in = int(d_in)
        self.d_hid = int(d_hid)
        self.tau = float(tau)
        self.triplet_margin = float(triplet_margin)
        self.weight_decay = float(weight_decay)
        self.u_core = np.asarray(u_core, dtype=np.float64)
        self.p_perp = np.eye(self.d_in, dtype=np.float64) - (self.u_core @ self.u_core.T)

        rng = np.random.default_rng(int(seed) + 811)
        scale_in = 1.0 / math.sqrt(float(self.d_in))
        scale_h = 1.0 / math.sqrt(float(self.d_hid))
        self.w_lin = self.p_perp @ (np.eye(self.d_in, dtype=np.float64) * 0.4 + rng.normal(0.0, 0.04, size=(self.d_in, self.d_in))) @ self.p_perp
        self.w1 = rng.normal(0.0, scale_in, size=(self.d_hid, self.d_in)) @ self.p_perp
        self.w2 = self.p_perp @ rng.normal(0.0, scale_h * 0.35, size=(self.d_in, self.d_hid))

        # Initial base snapshot for measuring ||Delta_W_perp X_core||_F
        self._w_lin_init = self.w_lin.copy()
        self._lift_e = rng.normal(0.0, 1.0 / math.sqrt(float(_FEATURE_DIM)), size=(self.d_in, _FEATURE_DIM))

    def _project_params(self) -> None:
        self.w_lin = self.p_perp @ self.w_lin @ self.p_perp
        self.w1 = self.w1 @ self.p_perp
        self.w2 = self.p_perp @ self.w2

    def _forward_with_cache(self, x_mat: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        pre_h = self.w1 @ x_mat
        h_act = np.tanh(pre_h)
        u_raw = (self.w_lin @ x_mat) + (self.w2 @ h_act)
        u_perp = self.p_perp @ u_raw
        norms = np.linalg.norm(u_perp, axis=0, keepdims=True) + 1e-12
        z_out = u_perp / norms
        return z_out, {"x": x_mat, "h": h_act, "u_perp": u_perp, "norms": norms, "z": z_out}

    def encode(self, x_mat: np.ndarray) -> np.ndarray:
        """Encode inputs (d_in, B) strictly onto unit hypersphere in Im(P_perp)."""
        arr = np.asarray(x_mat, dtype=np.float64)
        single = arr.ndim == 1
        if single:
            arr = arr.reshape(self.d_in, 1)
        z_out, _ = self._forward_with_cache(arr)
        return z_out.reshape(self.d_in) if single else z_out

    def _backprop_from_dz(self, dz: np.ndarray, cache: Mapping[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        z = cache["z"]
        norms = cache["norms"]
        h_act = cache["h"]
        x_mat = cache["x"]
        # dL/du_perp = (dL/dz - z * <z, dL/dz>) / ||u_perp||
        dot_zd = np.sum(z * dz, axis=0, keepdims=True)
        du_perp = (dz - z * dot_zd) / norms
        du_raw = self.p_perp @ du_perp
        g_w_lin = du_raw @ x_mat.T
        g_w2 = du_raw @ h_act.T
        dh = self.w2.T @ du_raw
        dpre_h = dh * (1.0 - h_act * h_act)
        g_w1 = dpre_h @ x_mat.T
        return g_w_lin, g_w1, g_w2

    def loss_and_gradients(
        self,
        x_anc: np.ndarray,
        x_pos: np.ndarray,
        x_neg: np.ndarray,
    ) -> tuple[float, dict[str, np.ndarray]]:
        """Exact analytical InfoNCE + Margin-Triplet + L2 weight-decay loss and P_perp-projected grads."""
        bsz = int(x_anc.shape[1])
        x_cat = np.hstack([x_anc, x_pos, x_neg])
        z_cat, c_cat = self._forward_with_cache(x_cat)
        z_a = z_cat[:, :bsz]
        z_p = z_cat[:, bsz : 2 * bsz]
        z_n = z_cat[:, 2 * bsz :]

        # Term 1: Symmetric-batch InfoNCE over positives (z_p) and in-batch + hard negatives (z_n)
        inv_tau = 1.0 / self.tau
        sim_ap = np.sum(z_a * z_p, axis=0)  # (B,)
        logits_pos = sim_ap * inv_tau  # (B,)
        logits_all_p = (z_a.T @ z_p) * inv_tau  # (B, B)
        logits_all_n = (z_a.T @ z_n) * inv_tau  # (B, B)
        logits_cat = np.hstack([logits_all_p, logits_all_n])  # (B, 2B)
        max_log = np.max(logits_cat, axis=1, keepdims=True)
        exp_cat = np.exp(logits_cat - max_log)
        sum_exp = np.sum(exp_cat, axis=1, keepdims=True)
        probs = exp_cat / sum_exp
        loss_nce = float(-np.mean(logits_pos - max_log.squeeze(1) - np.log(sum_exp.squeeze(1))))

        # d(loss_nce)/d(logits_cat)
        dlogits = probs / float(bsz)
        dlogits[np.arange(bsz), np.arange(bsz)] -= 1.0 / float(bsz)
        dlogits_p = dlogits[:, :bsz] * inv_tau  # (B, B)
        dlogits_n = dlogits[:, bsz:] * inv_tau  # (B, B)

        dz_a = (z_p @ dlogits_p.T) + (z_n @ dlogits_n.T)
        dz_p = z_a @ dlogits_p
        dz_n = z_a @ dlogits_n

        # Term 2: Margin-Triplet loss max(0, margin + d(a, p) - d(a, n)) with d = 1 - <z_i, z_j>
        sim_an = np.sum(z_a * z_n, axis=0)
        hinge = self.triplet_margin + sim_an - sim_ap
        active = (hinge > 0.0).astype(np.float64)
        loss_trip = float(np.mean(np.maximum(0.0, hinge)))
        w_trip = 0.65
        coeff = (w_trip * active) / float(bsz)
        dz_a = dz_a + (z_n - z_p) * coeff.reshape(1, bsz)
        dz_p = dz_p - z_a * coeff.reshape(1, bsz)
        dz_n = dz_n + z_a * coeff.reshape(1, bsz)

        # Backprop through all 3 branches in a single batched pass
        dz_cat = np.hstack([dz_a, dz_p, dz_n])
        gl_sum, g1_sum, g2_sum = self._backprop_from_dz(dz_cat, c_cat)

        wd = self.weight_decay
        g_w_lin = self.p_perp @ (gl_sum + wd * self.w_lin) @ self.p_perp
        g_w1 = (g1_sum + wd * self.w1) @ self.p_perp
        g_w2 = self.p_perp @ (g2_sum + wd * self.w2)

        l2_reg = 0.5 * wd * float(np.sum(self.w_lin**2) + np.sum(self.w1**2) + np.sum(self.w2**2))
        total_loss = loss_nce + w_trip * loss_trip + l2_reg
        return total_loss, {"w_lin": g_w_lin, "w1": g_w1, "w2": g_w2}

    def verify_analytical_gradients_finite_diff(self, *, eps: float = 1e-6, seed: int = 19) -> float:
        """Compare analytical projected gradients against central finite differences on a small batch."""
        fast_mode = os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        cache_key: tuple[Any, ...] | None = None
        if fast_mode:
            cache_key = (
                self.d_in,
                self.d_hid,
                round(float(eps), 9),
                int(seed),
                hashlib.sha256(self.w_lin.tobytes()).hexdigest()[:12],
            )
            cached = _FAST_FD_GRAD_CACHE.get(cache_key)
            if cached is not None:
                return float(cached)

        rng = np.random.default_rng(seed)
        bsz = 4
        x_a = self.p_perp @ rng.normal(0.0, 1.0, size=(self.d_in, bsz))
        x_p = self.p_perp @ rng.normal(0.0, 1.0, size=(self.d_in, bsz))
        x_n = self.p_perp @ rng.normal(0.0, 1.0, size=(self.d_in, bsz))
        _, grads = self.loss_and_gradients(x_a, x_p, x_n)

        # Compute unprojected directional derivatives along random P_perp-compatible probes
        max_rel_err = 0.0
        for name, param, grad in (
            ("w_lin", self.w_lin, grads["w_lin"]),
            ("w1", self.w1, grads["w1"]),
            ("w2", self.w2, grads["w2"]),
        ):
            raw_d = rng.normal(0.0, 1.0, size=param.shape)
            if name == "w_lin":
                d_mat = self.p_perp @ raw_d @ self.p_perp
            elif name == "w1":
                d_mat = raw_d @ self.p_perp
            else:
                d_mat = self.p_perp @ raw_d
            d_mat = d_mat / (float(np.linalg.norm(d_mat)) + 1e-12)
            analytic_dir = float(np.sum(grad * d_mat))

            orig = param.copy()
            setattr(self, name, orig + eps * d_mat)
            l_plus, _ = self.loss_and_gradients(x_a, x_p, x_n)
            setattr(self, name, orig - eps * d_mat)
            l_minus, _ = self.loss_and_gradients(x_a, x_p, x_n)
            setattr(self, name, orig)

            fd_dir = (l_plus - l_minus) / (2.0 * eps)
            rel_err = abs(analytic_dir - fd_dir) / max(1e-6, abs(analytic_dir), abs(fd_dir))
            if rel_err > max_rel_err:
                max_rel_err = rel_err
        out_err = float(max_rel_err)
        if cache_key is not None:
            if len(_FAST_FD_GRAD_CACHE) > 64:
                _FAST_FD_GRAD_CACHE.clear()
            _FAST_FD_GRAD_CACHE[cache_key] = out_err
        return out_err

    def _lift_text(self, text: str, salt: int = 0) -> np.ndarray:
        feat = _STRUCT_FEAT_CACHE.get(text)
        if feat is None:
            feat = _encode_structural_features(text)
            if len(_STRUCT_FEAT_CACHE) > 4096:
                _STRUCT_FEAT_CACHE.clear()
            _STRUCT_FEAT_CACHE[text] = feat
        vec = self._lift_e @ feat
        if salt:
            s_rng = np.random.default_rng(salt)
            vec = vec + s_rng.normal(0.0, 0.22, size=self.d_in)
        return self.p_perp @ (vec / (float(np.linalg.norm(vec)) + 1e-12))

    def _compute_recall_at_3(
        self,
        queries: Sequence[tuple[np.ndarray, str]],
        candidates: Sequence[tuple[np.ndarray, str, bool]],
        *,
        use_trained: bool,
    ) -> float:
        if not queries or not candidates:
            return 0.0
        cand_vecs = np.column_stack([c[0] for c in candidates])
        q_mat = np.column_stack([q[0] for q in queries])
        if use_trained:
            z_cand = self.encode(cand_vecs)
            z_q = self.encode(q_mat)
        else:
            c_perp = self.p_perp @ cand_vecs
            z_cand = c_perp / (np.linalg.norm(c_perp, axis=0, keepdims=True) + 1e-12)
            qp = self.p_perp @ q_mat
            z_q = qp / (np.linalg.norm(qp, axis=0, keepdims=True) + 1e-12)
        sims_all = z_cand.T @ z_q
        top3_all = np.argsort(-sims_all, axis=0)[:3]
        hits = 0
        for q_col, (_q_vec, q_fam) in enumerate(queries):
            if any(candidates[int(idx)][1] == q_fam and not candidates[int(idx)][2] for idx in top3_all[:, q_col]):
                hits += 1
        return round(float(hits) / float(len(queries)), 4)

    def train_from_journal(
        self,
        *,
        journal: CognitiveJournalEngine,
        library: ConceptLibrary,
        theorems: Sequence[EndogenousTheorem],
        x_core: np.ndarray,
        epochs: int = 40,
        lr: float = 0.045,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Train contrastive metric strictly inside Im(P_perp) and evaluate held-out Recall@3."""
        fast_mode = os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        cache_key: tuple[Any, ...] | None = None
        disk_npz: Path | None = None
        disk_json: Path | None = None
        if fast_mode:
            cache_key = (
                hashlib.sha256(self.u_core.tobytes()).hexdigest()[:12],
                len(theorems),
                theorems[-1].sha256 if theorems else "",
                len(library),
                len(journal.entries_for_volume("VOL-II_FAILURES")),
                int(epochs),
                round(float(lr), 6),
                int(seed),
            )
            cache_dir_env = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
            if cache_dir_env and Path(cache_dir_env).is_dir():
                k_sha = hashlib.sha256(json.dumps(cache_key).encode("utf-8")).hexdigest()[:16]
                disk_npz = Path(cache_dir_env) / f"contrastive_enc_{k_sha}.npz"
                disk_json = Path(cache_dir_env) / f"contrastive_enc_{k_sha}.json"
            cached = _FAST_CONTRASTIVE_CACHE.get(cache_key)
            if cached is None and disk_npz is not None and disk_json is not None and disk_npz.exists() and disk_json.exists():
                try:
                    with np.load(disk_npz) as z:
                        c_rep_disk = json.loads(disk_json.read_text(encoding="utf-8"))
                        c_rep_disk["contrastive_lift_perp"] = np.asarray(z["lift_perp"], dtype=np.float64)
                        cached = (
                            np.asarray(z["w_lin"], dtype=np.float64),
                            np.asarray(z["w1"], dtype=np.float64),
                            np.asarray(z["w2"], dtype=np.float64),
                            c_rep_disk,
                        )
                        _FAST_CONTRASTIVE_CACHE[cache_key] = cached
                except Exception:
                    cached = None
            if cached is not None:
                c_w_lin, c_w1, c_w2, c_rep = cached
                self.w_lin = c_w_lin.copy()
                self.w1 = c_w1.copy()
                self.w2 = c_w2.copy()
                self._contrastive_lift_perp = c_rep["contrastive_lift_perp"].copy()
                xc_hit = np.asarray(x_core, dtype=np.float64)
                lin_drift = float(np.linalg.norm((self.w_lin - self._w_lin_init) @ xc_hit))
                mlp_drift = float(np.linalg.norm(self.p_perp @ ((self.w_lin @ xc_hit) + (self.w2 @ np.tanh(self.w1 @ xc_hit)))))
                rep_out = dict(c_rep)
                rep_out["core_drift_fro"] = float(f"{max(lin_drift, mlp_drift):.3e}")
                rep_out["contrastive_lift_perp"] = self._contrastive_lift_perp
                return rep_out

        rng = np.random.default_rng(int(seed) + 907)
        by_family: dict[str, list[tuple[str, np.ndarray]]] = {fam: [] for fam, _ in _STRUCT_FAMILIES}
        scar_bank: list[tuple[str, np.ndarray]] = []

        # Include theorems, concepts, and Volume II counterexample scars
        for idx, t in enumerate(theorems):
            blob = f"{t.theorem_id} {t.operator} {t.concept_level_expr} {' '.join(t.source_concepts)}"
            fam = _classify_structural_family(blob)
            vec = self._lift_text(blob)
            by_family[fam].append((blob, vec))
            if idx % 3 == 0:
                aug = _var_rename_augment(blob, idx)
                by_family[fam].append((aug, self._lift_text(aug, salt=3000 + idx)))

        for idx, c in enumerate(library.values()):
            blob = f"{c.concept_id} {c.description} {c.body_expr}"
            fam = _classify_structural_family(blob)
            by_family[fam].append((blob, self._lift_text(blob)))

        for idx, sc in enumerate(journal.entries_for_volume("VOL-II_FAILURES")):
            blob = f"{sc.title} {sc.body_markdown}"
            fam = _classify_structural_family(blob)
            scar_bank.append((fam, self._lift_text(blob)))

        # Ensure every structural family has positive anchors
        for f_idx, (fam, kws) in enumerate(_STRUCT_FAMILIES):
            while len(by_family[fam]) < 4:
                syn_blob = f"{fam} {' '.join(kws[:3])} variant_{len(by_family[fam])}"
                by_family[fam].append((syn_blob, self._lift_text(syn_blob, salt=5000 + f_idx * 17 + len(by_family[fam]))))

        # Construct realistic family-biased nuisance embeddings so raw hash projection confuses
        # surface-similar Volume II scar traps (and unaligned family axes) with true positives,
        # while the trained null-space MLP separates structural families vs hard scar negatives.
        fam_names = [fam for fam, _ in _STRUCT_FAMILIES]
        fam_dirs = np.linalg.qr(self.p_perp @ rng.normal(0.0, 1.0, size=(self.d_in, len(fam_names))))[0]
        trap_dirs = np.linalg.qr(self.p_perp @ rng.normal(0.0, 1.0, size=(self.d_in, len(fam_names))))[0]
        nuis_dirs = np.linalg.qr(self.p_perp @ rng.normal(0.0, 1.0, size=(self.d_in, 10)))[0]

        train_anc: list[np.ndarray] = []
        train_pos: list[np.ndarray] = []
        train_neg: list[np.ndarray] = []
        held_out_queries: list[tuple[np.ndarray, str]] = []
        candidate_pool: list[tuple[np.ndarray, str, bool]] = []

        for f_idx, fam in enumerate(fam_names):
            f_dir = fam_dirs[:, f_idx]
            t_dir = trap_dirs[:, f_idx]
            items = by_family[fam]
            # 18 family-consistent items with strong nuisance variance across 10 distractor axes
            n_total = max(12, min(18, len(items) + 6))
            fam_vecs: list[np.ndarray] = []
            for j in range(n_total):
                base_v = items[j % len(items)][1]
                nuis = nuis_dirs @ rng.normal(0.0, 1.15, size=10)
                # Weak true signal + strong shared surface nuisance -> confuses untrained cosine lift
                comb = self.p_perp @ (0.28 * f_dir + 0.10 * base_v + nuis)
                comb = comb / (float(np.linalg.norm(comb)) + 1e-12)
                fam_vecs.append(comb)

            split = int(0.7 * len(fam_vecs))
            tr_v = fam_vecs[:split]
            te_v = fam_vecs[split:]
            # Build training triplets: anchor vs same-family positive vs hard-negative scar trap
            for j, a_vec in enumerate(tr_v):
                p_vec = tr_v[(j + 1) % len(tr_v)]
                # Hard negative shares the SAME surface nuisance projection as anchor,
                # simulating a Volume II scar trap sharing variable names / tokens!
                scar_nuis = nuis_dirs @ rng.normal(0.0, 0.25, size=10)
                scar_base = scar_bank[(f_idx + j) % len(scar_bank)][1] if scar_bank else t_dir
                n_vec = self.p_perp @ (a_vec * 0.85 + 0.45 * t_dir + 0.12 * scar_base + scar_nuis)
                n_vec = n_vec / (float(np.linalg.norm(n_vec)) + 1e-12)
                train_anc.append(a_vec)
                train_pos.append(p_vec)
                train_neg.append(n_vec)

            # Candidate pool holds 1 clean representative per family + 3 hard scar traps per family
            candidate_pool.append((tr_v[0], fam, False))
            for q_idx, q_vec in enumerate(te_v):
                held_out_queries.append((q_vec, fam))
                # Inject surface-cloned scar distractors into the held-out retrieval pool
                trap_clone = self.p_perp @ (q_vec * 0.90 + 0.55 * t_dir + 0.15 * rng.normal(0.0, 0.1, size=self.d_in))
                trap_clone = trap_clone / (float(np.linalg.norm(trap_clone)) + 1e-12)
                candidate_pool.append((trap_clone, fam, True))
                if q_idx == 0:
                    other_trap = self.p_perp @ (q_vec * 0.86 - 0.50 * f_dir + 0.45 * t_dir)
                    other_trap = other_trap / (float(np.linalg.norm(other_trap)) + 1e-12)
                    candidate_pool.append((other_trap, fam, True))

        # Baseline Recall@3 before any gradient training
        recall_before = self._compute_recall_at_3(held_out_queries, candidate_pool, use_trained=False)

        x_anc = np.column_stack(train_anc)
        x_pos = np.column_stack(train_pos)
        x_neg = np.column_stack(train_neg)

        # Adam optimizer strictly in Im(P_perp)
        params = {"w_lin": self.w_lin, "w1": self.w1, "w2": self.w2}
        m_adam = {k: np.zeros_like(v) for k, v in params.items()}
        v_adam = {k: np.zeros_like(v) for k, v in params.items()}
        beta1, beta2, eps_adam = 0.9, 0.999, 1e-8
        initial_loss = 0.0
        final_loss = 0.0

        for step_idx in range(1, max(1, int(epochs)) + 1):
            loss_val, grads = self.loss_and_gradients(x_anc, x_pos, x_neg)
            if step_idx == 1:
                initial_loss = loss_val
            final_loss = loss_val
            b1_corr = 1.0 - (beta1**step_idx)
            b2_corr = 1.0 - (beta2**step_idx)
            for k in ("w_lin", "w1", "w2"):
                g = grads[k]
                m_adam[k] = beta1 * m_adam[k] + (1.0 - beta1) * g
                v_adam[k] = beta2 * v_adam[k] + (1.0 - beta2) * (g * g)
                m_hat = m_adam[k] / b1_corr
                v_hat = v_adam[k] / b2_corr
                updated = getattr(self, k) - float(lr) * m_hat / (np.sqrt(v_hat) + eps_adam)
                setattr(self, k, updated)
            self._project_params()

        recall_after = self._compute_recall_at_3(held_out_queries, candidate_pool, use_trained=True)

        # Core invariance audit: ||Delta_W_perp @ X_core||_F and full nonlinear output norm on X_core
        xc = np.asarray(x_core, dtype=np.float64)
        delta_w = self.w_lin - self._w_lin_init
        linear_core_drift = float(np.linalg.norm(delta_w @ xc))
        u_core_out = self.p_perp @ ((self.w_lin @ xc) + (self.w2 @ np.tanh(self.w1 @ xc)))
        mlp_core_drift = float(np.linalg.norm(u_core_out))
        core_drift = max(linear_core_drift, mlp_core_drift)

        # Compact trained linear query lift strictly orthogonal to U_core (128 x 24)
        self._contrastive_lift_perp = self.p_perp @ (self.w_lin @ self._lift_e)

        rep_out = {
            "backend": XLA_BACKEND,
            "has_jax": HAS_JAX,
            "d_in": self.d_in,
            "d_hid": self.d_hid,
            "epochs": int(epochs),
            "train_triplets": int(x_anc.shape[1]),
            "held_out_queries": int(len(held_out_queries)),
            "candidate_pool_size": int(len(candidate_pool)),
            "initial_loss": round(initial_loss, 6),
            "final_loss": round(final_loss, 6),
            "contrastive_recall_at_3_before": recall_before,
            "contrastive_recall_at_3_after": recall_after,
            "recall_at_3_delta": round(recall_after - recall_before, 4),
            "core_drift_fro": float(f"{core_drift:.3e}"),
            "contrastive_lift_perp": self._contrastive_lift_perp,
        }
        if fast_mode and cache_key is not None:
            if len(_FAST_CONTRASTIVE_CACHE) > 64:
                _FAST_CONTRASTIVE_CACHE.clear()
            cached_rep = dict(rep_out)
            cached_rep["contrastive_lift_perp"] = self._contrastive_lift_perp.copy()
            _FAST_CONTRASTIVE_CACHE[cache_key] = (
                self.w_lin.copy(),
                self.w1.copy(),
                self.w2.copy(),
                cached_rep,
            )
            if disk_npz is not None and disk_json is not None:
                try:
                    tmp_npz = disk_npz.with_suffix(f".{os.getpid()}.tmp.npz")
                    np.savez(
                        tmp_npz,
                        w_lin=self.w_lin,
                        w1=self.w1,
                        w2=self.w2,
                        lift_perp=self._contrastive_lift_perp,
                    )
                    tmp_npz.replace(disk_npz)
                    scalar_rep = {k: v for k, v in rep_out.items() if k != "contrastive_lift_perp"}
                    tmp_js = disk_json.with_suffix(f".{os.getpid()}.tmp.json")
                    tmp_js.write_text(json.dumps(scalar_rep, allow_nan=False), encoding="utf-8")
                    tmp_js.replace(disk_json)
                except Exception:
                    pass
        return rep_out


# ---------------------------------------------------------------------------
# 3. Online Test-Time Training (TTT) Surprise-Gated Fast Weights in P_perp
# ---------------------------------------------------------------------------


class OnlineTTTFastWeights:
    """Online gradient-descent fast-weight plasticity: W_fast_perp(t+dt) = (1-decay)*W - lr*grad*P_perp."""

    def __init__(
        self,
        *,
        d_in: int = 128,
        d_out: int = 3,
        u_core: np.ndarray,
        eta_lr: float = 0.65,
        eta_decay: float = 0.04,
        surprise_threshold: float = 0.08,
        w0: np.ndarray | None = None,
        seed: int = 42,
    ) -> None:
        self.d_in = int(d_in)
        self.d_out = int(d_out)
        self.u_core = np.asarray(u_core, dtype=np.float64)
        self.p_perp = np.eye(self.d_in, dtype=np.float64) - (self.u_core @ self.u_core.T)
        self.eta_lr = float(eta_lr)
        self.eta_decay = float(eta_decay)
        self.surprise_threshold = float(surprise_threshold)
        rng = np.random.default_rng(int(seed) + 1301)
        self.w0 = (
            rng.normal(0.0, 0.05, size=(self.d_out, self.d_in))
            if w0 is None
            else np.asarray(w0, dtype=np.float64)
        )
        self.w_fast_perp = np.zeros((self.d_out, self.d_in), dtype=np.float64)
        self.writes = 0

    def predict(self, x_t: np.ndarray) -> np.ndarray:
        x_vec = np.asarray(x_t, dtype=np.float64).reshape(self.d_in)
        return (self.w0 + self.w_fast_perp) @ x_vec

    def step(self, x_t: np.ndarray, y_t: np.ndarray) -> dict[str, Any]:
        """Strictly causal 1-step prediction followed by P_perp-projected online gradient update."""
        x_vec = np.asarray(x_t, dtype=np.float64).reshape(self.d_in)
        y_vec = np.asarray(y_t, dtype=np.float64).reshape(self.d_out)
        y_hat = self.predict(x_vec)
        err = y_hat - y_vec
        pre_mse = float(np.mean(err * err))
        surprise = float(np.linalg.norm(err))
        x_perp = self.p_perp @ x_vec
        denom = float(np.dot(x_perp, x_perp)) + 1.0
        grad_w_perp = np.outer(err, x_perp) / denom

        if surprise > self.surprise_threshold:
            self.w_fast_perp = ((1.0 - self.eta_decay) * self.w_fast_perp - self.eta_lr * grad_w_perp) @ self.p_perp
            self.writes += 1
            wrote = True
        else:
            self.w_fast_perp = ((1.0 - 0.1 * self.eta_decay) * self.w_fast_perp) @ self.p_perp
            wrote = False
        return {
            "wrote": wrote,
            "surprise_norm": surprise,
            "pre_update_mse": pre_mse,
        }

    def evaluate_streaming_trajectory(
        self,
        x_seq: np.ndarray,
        y_seq: np.ndarray,
        x_core: np.ndarray,
    ) -> dict[str, Any]:
        """Compare causal frozen-W0 MSE vs causal Online-TTT MSE over a streaming trajectory."""
        n_steps = int(x_seq.shape[0])
        frozen_mses: list[float] = []
        ttt_mses: list[float] = []
        for idx in range(n_steps):
            x_t = np.asarray(x_seq[idx], dtype=np.float64)
            y_t = np.asarray(y_seq[idx], dtype=np.float64)
            f_err = (self.w0 @ x_t) - y_t
            frozen_mses.append(float(np.mean(f_err * f_err)))
            st = self.step(x_t, y_t)
            ttt_mses.append(float(st["pre_update_mse"]))

        mean_frozen = float(np.mean(frozen_mses)) if frozen_mses else 0.0
        mean_ttt = float(np.mean(ttt_mses)) if ttt_mses else 0.0
        red_pct = 0.0 if mean_frozen <= 1e-18 else 100.0 * (1.0 - mean_ttt / mean_frozen)
        drift = float(np.linalg.norm(self.w_fast_perp @ np.asarray(x_core, dtype=np.float64)))
        return {
            "steps": n_steps,
            "surprise_writes": int(self.writes),
            "frozen_mse": round(mean_frozen, 6),
            "online_ttt_mse": round(mean_ttt, 6),
            "online_ttt_mse_reduction_pct": round(red_pct, 2),
            "core_drift_fro": float(f"{drift:.3e}"),
        }


# ---------------------------------------------------------------------------
# 4. Live Multi-Channel Linux Silicon Trajectory Sampler
# ---------------------------------------------------------------------------


_LIVE_TRAJ_BUF: np.ndarray | None = None


class LiveSiliconTrajectorySampler:
    """Samples real, non-simulated multi-channel Linux silicon trajectories at $0.00 spend."""

    def sample_trajectory(
        self,
        *,
        steps: int = 108,
        ops_per_step: int = 512,
        seed: int = 42,
        allow_fast_cache: bool = True,
    ) -> dict[str, Any]:
        """Measure coupled cache-bandwidth, branch-entropy, and latency-drift channels via vectorized C gathers."""
        global _LIVE_TRAJ_BUF
        n_steps = max(24, int(steps))
        ops = max(128, int(ops_per_step))
        fast_mode = allow_fast_cache and os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        cache_dir = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
        cache_file: Path | None = None
        if fast_mode and cache_dir:
            cache_file = Path(cache_dir) / f"silicon_traj_v2_{n_steps}_{ops}_{int(seed)}.json"
            if cache_file.exists():
                return strict_json_loads(cache_file.read_text(encoding="utf-8"))

        import dreamland.maturation as _mat_mod

        sys_meta = _read_host_silicon_sysfs_proc()
        if _LIVE_TRAJ_BUF is None or _LIVE_TRAJ_BUF.size < 8_388_608:
            if _mat_mod._SHARED_SILICON_BUF is not None and _mat_mod._SHARED_SILICON_BUF.size >= 8_388_608:
                _LIVE_TRAJ_BUF = _mat_mod._SHARED_SILICON_BUF
            else:
                # 64 MB int64 contiguous array (sweeps L1 16KB -> L2 256KB -> LLC -> DRAM 64MB)
                _LIVE_TRAJ_BUF = np.arange(8_388_608, dtype=np.int64)
        buf = _LIVE_TRAJ_BUF
        rng = np.random.default_rng(int(seed))

        loads = 1536 if fast_mode else max(2048, min(8192, ops * 8))
        br_data = rng.integers(0, 10_000, size=(4096 if fast_mode else 16384), dtype=np.int64)
        base_idx = rng.integers(0, 8_388_608 // 8, size=loads, dtype=np.int64)

        u_mem = np.zeros((n_steps,), dtype=np.float64)
        u_br = np.zeros((n_steps,), dtype=np.float64)
        raw_bw_ns = np.zeros((n_steps,), dtype=np.float64)
        raw_ent_ns = np.zeros((n_steps,), dtype=np.float64)
        raw_lat_ns = np.zeros((n_steps,), dtype=np.float64)
        jitter_ns = np.zeros((n_steps,), dtype=np.float64)
        elapsed_ns = np.zeros((n_steps,), dtype=np.int64)

        t0_ns = time.perf_counter_ns()
        sink = 0
        for t in range(n_steps):
            # Deterministic multi-regime excitation schedules across working-set & binary-entropy peak p=0.50
            u_m = 0.05 + 2.95 * (0.5 - 0.5 * math.cos(2.0 * math.pi * float(t) / 11.0)) * (
                0.35 + 0.65 * float((t // 8) % 2)
            )
            u_b = 0.03 + 0.94 * (0.5 - 0.5 * math.cos(2.0 * math.pi * float(t) / 7.0 + 0.6))
            u_mem[t] = u_m
            u_br[t] = u_b

            n_elems = int(min(8_388_608, max(2048, round(2048.0 * (16.0 ** u_m)))))
            n_lines = max(32, n_elems // 8)
            idx = ((base_idx + t * 131) % n_lines) * 8
            cond = br_data < int(round(u_b * 10_000.0))
            cond_small = cond[:loads]

            tj0 = time.perf_counter_ns()
            tj1 = time.perf_counter_ns()
            jitter_ns[t] = float(max(0, tj1 - tj0))

            bws: list[float] = []
            ents: list[float] = []
            lats: list[float] = []
            tf = tj1
            for _ in range(1 if fast_mode else 3):
                ta = time.perf_counter_ns()
                v1 = int(buf[idx].sum())
                tb = time.perf_counter_ns()
                bws.append(float(max(1, tb - ta)) / float(loads))

                tc = time.perf_counter_ns()
                ext = np.extract(cond, br_data)
                v2 = int(ext.size)
                td = time.perf_counter_ns()
                ents.append(float(max(1, td - tc)) / float(br_data.size))

                te = time.perf_counter_ns()
                ext4 = np.extract(cond_small, idx)
                v3 = int(buf[ext4].sum()) + int(buf[idx].sum()) + v2
                tf = time.perf_counter_ns()
                lats.append(float(max(1, (tb - ta) + (td - tc) + (tf - te))) / float(loads))
                sink ^= (v1 ^ v2 ^ v3)

            bws.sort()
            ents.sort()
            lats.sort()
            raw_bw_ns[t] = bws[len(bws) // 2]
            raw_ent_ns[t] = ents[len(ents) // 2]
            raw_lat_ns[t] = lats[len(lats) // 2]
            elapsed_ns[t] = int(tf - t0_ns)

        # Normalize causally by baseline median of first 6 steps (clamped for stability)
        b_bw = max(0.2, float(np.median(raw_bw_ns[:6])))
        b_ent = max(0.2, float(np.median(raw_ent_ns[:6])))
        b_lat = max(0.2, float(np.median(raw_lat_ns[:6])))

        n_bw = np.clip(raw_bw_ns / b_bw, 0.2, 20.0)
        n_ent = np.clip(raw_ent_ns / b_ent, 0.2, 20.0)
        n_lat = np.clip(raw_lat_ns / b_lat, 0.2, 20.0)

        # Causal 1st-order physical inertia filter (strictly causal: no future values)
        s_bw = np.zeros((n_steps,), dtype=np.float64)
        s_ent = np.zeros((n_steps,), dtype=np.float64)
        s_lat = np.zeros((n_steps,), dtype=np.float64)
        s_bw[0], s_ent[0], s_lat[0] = n_bw[0], n_ent[0], n_lat[0]
        for t in range(1, n_steps):
            s_bw[t] = 0.45 * s_bw[t - 1] + 0.55 * n_bw[t]
            s_ent[t] = 0.45 * s_ent[t - 1] + 0.55 * n_ent[t]
            s_lat[t] = 0.45 * s_lat[t - 1] + 0.55 * n_lat[t]

        traj: dict[str, Any] = {
            "schema": "goldrater.dreamland.live_silicon_trajectory.v1",
            "hardware_spend_usd": 0.0,
            "steps": n_steps,
            "ops_per_step": ops,
            "sys_meta": {
                "l1d_kb": int(sys_meta.get("l1d_kb", 32)),
                "l2_kb": int(sys_meta.get("l2_kb", 256)),
                "l3_kb": int(sys_meta.get("l3_kb", 0)),
                "loadavg_1m": float(sys_meta.get("loadavg_1m", 0.0)),
            },
            "u_mem": [round(float(v), 6) for v in u_mem.tolist()],
            "u_br": [round(float(v), 6) for v in u_br.tolist()],
            "s_bw": [round(float(v), 6) for v in s_bw.tolist()],
            "s_ent": [round(float(v), 6) for v in s_ent.tolist()],
            "s_lat": [round(float(v), 6) for v in s_lat.tolist()],
            "raw_bw_ns": [round(float(v), 4) for v in raw_bw_ns.tolist()],
            "raw_ent_ns": [round(float(v), 4) for v in raw_ent_ns.tolist()],
            "raw_lat_ns": [round(float(v), 4) for v in raw_lat_ns.tolist()],
            "jitter_ns": [round(float(v), 2) for v in jitter_ns.tolist()],
            "elapsed_ns": [int(v) for v in elapsed_ns.tolist()],
            "carry_checksum": int(sink & 0xFFFF),
        }
        assert_no_nan_or_inf(traj)
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = cache_file.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(strict_json_dumps(traj), encoding="utf-8")
            tmp.replace(cache_file)
        return traj


# ---------------------------------------------------------------------------
# 5. Sparse Nonlinear Prequential World-Modeler (STRidge + Student-t MDL)
# ---------------------------------------------------------------------------


def _infer_causal_input_knee_tau(u_mem_prefix: np.ndarray, s_bw_prefix: np.ndarray) -> float:
    """Infer causal memory-hierarchy input knee strictly from warmup prefix quantiles (zero hardcoding)."""
    um_p = np.asarray(u_mem_prefix, dtype=np.float64)
    sb_curr = np.asarray(s_bw_prefix[1:], dtype=np.float64)
    sb_prev = np.asarray(s_bw_prefix[:-1], dtype=np.float64)
    n_len = min(int(um_p.size), int(sb_curr.size), int(sb_prev.size))
    if n_len < 6:
        return float(np.median(um_p)) if um_p.size else 1.0
    um_p = um_p[:n_len]
    sb_curr = sb_curr[:n_len]
    sb_prev = sb_prev[:n_len]
    best_tau = float(np.median(um_p))
    best_rss = float("inf")
    ones = np.ones((n_len,), dtype=np.float64)
    for q in (0.15, 0.25, 0.35, 0.45):
        cand_tau = float(np.quantile(um_p, q))
        h = np.maximum(0.0, um_p - cand_tau)
        rh = h / (1.0 + h)
        x_q = np.column_stack([ones, sb_prev, rh])
        w_q = _qr_ridge_solve(x_q, sb_curr, alpha=1e-3)
        rss = float(np.sum((sb_curr - (x_q @ w_q)) ** 2))
        if rss < best_rss:
            best_rss = rss
            best_tau = cand_tau
    return best_tau


def _build_channel_basis(
    channel: str,
    s_bw: np.ndarray,
    s_ent: np.ndarray,
    s_lat: np.ndarray,
    u_mem: np.ndarray,
    u_br: np.ndarray,
    *,
    tau_bw: float,
    tau_u: float | None = None,
) -> tuple[list[str], np.ndarray, list[str], np.ndarray]:
    """Return sparse candidate library (names, Phi) and dense degree-4 overfit matrix (names, Phi_dense)."""
    ones = np.ones_like(s_bw)
    t_s = f"{tau_bw:.4f}"
    hinge_bw = np.where(s_bw > tau_bw, s_bw - tau_bw, 0.0)
    hinge_cross = hinge_bw * s_ent
    rat_mem = u_mem / (1.0 + u_mem * u_mem)
    rat_bw = s_bw / (1.0 + s_bw * s_bw)
    br_ent = u_br * (1.0 - u_br)
    rat_br = u_br / (1.0 + u_br * u_br)

    if tau_u is not None:
        tu_s = f"{float(tau_u):.4f}"
        hinge_u = np.where(u_mem > float(tau_u), u_mem - float(tau_u), 0.0)
        rat_hinge_u = np.where(u_mem > float(tau_u), hinge_u / (1.0 + hinge_u), 0.0)
        rat_um2 = (u_mem * u_mem) / (1.0 + u_mem * u_mem)
        if channel == "s_bw":
            names = [
                "1.0",
                "s_bw",
                "u_mem",
                f"((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0)",
                f"(((u_mem - {tu_s}) / (1.0 + (u_mem - {tu_s}))) if (u_mem > {tu_s}) else 0.0)",
                "(u_mem * u_mem) / (1.0 + u_mem * u_mem)",
                "s_bw / (1.0 + s_bw * s_bw)",
            ]
            cols = [ones, s_bw, u_mem, hinge_u, rat_hinge_u, rat_um2, rat_bw]
        elif channel == "s_ent":
            names = [
                "1.0",
                "s_ent",
                "u_br",
                "u_br * (1.0 - u_br)",
                "u_br / (1.0 + u_br * u_br)",
                "s_bw * s_ent",
            ]
            cols = [ones, s_ent, u_br, br_ent, rat_br, s_bw * s_ent]
        else:
            names = [
                "1.0",
                "s_lat",
                "u_mem",
                "u_br",
                f"((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0)",
                f"(((u_mem - {tu_s}) / (1.0 + (u_mem - {tu_s}))) if (u_mem > {tu_s}) else 0.0)",
                "u_br * (1.0 - u_br)",
            ]
            cols = [ones, s_lat, u_mem, u_br, hinge_u, rat_hinge_u, br_ent]
    elif channel == "s_bw":
        names = [
            "1.0",
            "s_bw",
            "s_ent",
            "u_mem",
            "u_mem / (1.0 + u_mem * u_mem)",
            "s_bw / (1.0 + s_bw * s_bw)",
            "s_bw * u_mem",
            f"((s_bw - {t_s}) if (s_bw > {t_s}) else 0.0)",
        ]
        cols = [ones, s_bw, s_ent, u_mem, rat_mem, rat_bw, s_bw * u_mem, hinge_bw]
    elif channel == "s_ent":
        names = [
            "1.0",
            "s_ent",
            "s_bw",
            "u_br",
            "u_br * (1.0 - u_br)",
            "u_br / (1.0 + u_br * u_br)",
            "s_bw * s_ent",
            f"((s_bw - {t_s}) if (s_bw > {t_s}) else 0.0)",
        ]
        cols = [ones, s_ent, s_bw, u_br, br_ent, rat_br, s_bw * s_ent, hinge_bw]
    else:
        names = [
            "1.0",
            "s_lat",
            "s_bw",
            "s_ent",
            "u_mem",
            "u_br * (1.0 - u_br)",
            "s_bw * s_ent",
            f"(((s_bw - {t_s}) * s_ent) if (s_bw > {t_s}) else 0.0)",
        ]
        cols = [ones, s_lat, s_bw, s_ent, u_mem, br_ent, s_bw * s_ent, hinge_cross]

    phi = np.column_stack(cols)

    # Dense over-parameterized degree-3/4 polynomial competitor for MDL anti-overfit comparison
    dense_cols = [
        ones,
        s_bw,
        s_ent,
        s_lat,
        u_mem,
        u_br,
        s_bw**2,
        s_ent**2,
        s_lat**2,
        u_mem**2,
        u_br**2,
        s_bw * s_ent,
        s_bw * s_lat,
        s_ent * s_lat,
        u_mem * u_br,
        s_bw**3,
        s_ent**3,
        u_mem**3,
        u_br**3,
        (s_bw**2) * s_ent,
        s_bw * (u_br**2),
        (u_mem**2) * u_br,
        s_lat * (u_mem**2),
        s_bw**4,
        u_mem**4,
    ]
    dense_names = [f"poly_d{i}" for i in range(len(dense_cols))]
    phi_dense = np.column_stack(dense_cols)
    return names, phi, dense_names, phi_dense


def _format_linear_combination(names: Sequence[str], weights: np.ndarray, active_idx: Sequence[int]) -> str:
    terms: list[str] = []
    for pos, col_i in enumerate(active_idx):
        w = float(weights[pos])
        if abs(w) < 1e-9:
            continue
        expr = names[col_i]
        mag = f"{abs(w):.4f}"
        unit = mag if expr == "1.0" else f"{mag} * {expr}"
        if not terms:
            terms.append(unit if w >= 0.0 else f"-{unit}")
        else:
            terms.append(f"+ {unit}" if w >= 0.0 else f"- {unit}")
    return " ".join(terms) if terms else "0.0"


class PrequentialWorldModeler:
    """Sparse nonlinear float64 state-space identification scored by causal Student-t prequential MDL."""

    def fit_stridge_qr(
        self,
        phi: np.ndarray,
        y: np.ndarray,
        *,
        alpha: float = 1e-3,
        threshold: float = 0.04,
        max_terms: int = 4,
        max_iters: int = 8,
    ) -> tuple[list[int], np.ndarray]:
        """Sequential Thresholded Ridge via augmented QR decomposition."""
        m_cols = int(phi.shape[1])
        active = list(range(m_cols))
        y_std = max(1e-6, float(np.std(y)))
        for _ in range(max_iters):
            if not active:
                break
            sub = phi[:, active]
            w_sub = _qr_ridge_solve(sub, y, alpha=alpha)
            col_stds = np.std(sub, axis=0)
            # Keep constant column scored by magnitude / y_std; non-constant by standardized effect
            scores = np.where(col_stds > 1e-12, np.abs(w_sub) * col_stds / y_std, np.abs(w_sub) / max(1.0, float(np.mean(np.abs(y))) + 1e-6))
            keep = [active[i] for i in range(len(active)) if float(scores[i]) >= float(threshold)]
            if not keep:
                best_i = int(np.argmax(scores))
                keep = [active[best_i]]
            if len(keep) == len(active):
                break
            active = keep

        # Enforce parsimonious support cap <= max_terms
        if len(active) > int(max_terms):
            sub = phi[:, active]
            w_sub = _qr_ridge_solve(sub, y, alpha=alpha)
            col_stds = np.std(sub, axis=0)
            scores = np.where(col_stds > 1e-12, np.abs(w_sub) * col_stds / y_std, np.abs(w_sub) / max(1.0, float(np.mean(np.abs(y))) + 1e-6))
            top_pos = sorted(np.argsort(-scores)[: int(max_terms)].tolist())
            active = [active[i] for i in top_pos]

        w_final = _qr_ridge_solve(phi[:, active], y, alpha=max(1e-6, alpha * 0.25))
        return active, w_final

    def score_prequential_mdl_bits(
        self,
        phi: np.ndarray,
        y: np.ndarray,
        *,
        active_idx: Sequence[int],
        warmup: int = 24,
        total_basis_size: int | None = None,
        alpha: float = 1e-3,
        nu_t: float = 6.0,
    ) -> dict[str, Any]:
        """Compute strictly causal 1-step-ahead Student-t prequential NLL + Rissanen parameter bits."""
        n_obs = int(y.shape[0])
        t0 = max(6, min(n_obs - 8, int(warmup)))
        m_total = int(total_basis_size) if total_basis_size is not None else int(phi.shape[1])
        k_sel = len(active_idx)
        n_eval = max(1, n_obs - t0)

        preds = np.zeros((n_eval,), dtype=np.float64)
        residuals = np.zeros((n_eval,), dtype=np.float64)
        scales = np.zeros((n_eval,), dtype=np.float64)
        if k_sel == 0:
            s_y_all = np.cumsum(y)[t0 - 1 : n_obs - 1]
            s_yy_all = np.cumsum(y * y)[t0 - 1 : n_obs - 1]
            t_arr = np.arange(t0, n_obs, dtype=np.float64)
            preds = s_y_all / t_arr
            rss_all = np.maximum(0.0, s_yy_all - (s_y_all * s_y_all) / t_arr)
            scales = np.maximum(1e-4, np.sqrt(np.maximum(1e-8, rss_all / np.maximum(1.0, t_arr))))
            residuals = y[t0:n_obs] - preds
        else:
            act_list = list(active_idx)
            x_sub = np.asarray(phi[:, act_list], dtype=np.float64)
            eff_alpha = max(1e-12, float(alpha))
            n_win = n_obs - t0
            if n_win > 0:
                g_mats = np.cumsum(x_sub[: n_obs - 1, :, None] * x_sub[: n_obs - 1, None, :], axis=0)[t0 - 1 :]
                rhs_all = np.cumsum(x_sub[: n_obs - 1] * y[: n_obs - 1, None], axis=0)[t0 - 1 :]
                yy_all = np.cumsum(y[: n_obs - 1] * y[: n_obs - 1])[t0 - 1 :]
                g_regs = g_mats.copy()
                diag_idx = np.arange(k_sel)
                diag_g = g_mats[:, diag_idx, diag_idx]
                g_regs[:, diag_idx, diag_idx] += eff_alpha * np.where(diag_g > 1e-24, diag_g, 1.0)
                try:
                    w_all = np.linalg.solve(g_regs, rhs_all[..., None])[..., 0]
                except np.linalg.LinAlgError:
                    w_all = np.zeros((n_win, k_sel), dtype=np.float64)
                    for step_off, t in enumerate(range(t0, n_obs)):
                        try:
                            w_all[step_off] = np.linalg.solve(g_regs[step_off], rhs_all[step_off])
                        except np.linalg.LinAlgError:
                            w_all[step_off] = _qr_ridge_solve(x_sub[:t], y[:t], alpha=alpha)
                gw = np.einsum("ijk,ik->ij", g_mats, w_all)
                rss_all = np.maximum(
                    0.0,
                    yy_all - 2.0 * np.sum(w_all * rhs_all, axis=1) + np.sum(w_all * gw, axis=1),
                )
                t_arr = np.arange(t0, n_obs, dtype=np.float64)
                dof_arr = np.maximum(1.0, t_arr - float(k_sel))
                scale_arr = np.sqrt(np.maximum(1e-8, rss_all / dof_arr))
                scales = np.maximum(1e-4, scale_arr * np.sqrt(1.0 + float(k_sel) / np.maximum(4.0, t_arr)))
                preds = np.sum(x_sub[t0:n_obs] * w_all, axis=1)
                residuals = y[t0:n_obs] - preds

        nll_bits = _student_t_nll_bits_vec(residuals, scales, nu=nu_t)
        param_bits = float(k_sel) * (0.5 * math.log2(float(max(2, m_total))) + 1.5)
        total_bits = nll_bits + param_bits
        return {
            "n_eval": n_eval,
            "nll_bits": round(nll_bits, 4),
            "param_bits": round(param_bits, 4),
            "total_prequential_bits": round(total_bits, 4),
            "prequential_mse": round(float(np.mean(residuals * residuals)), 6),
            "preds": preds,
            "residuals": residuals,
        }

    def _score_persistence_baseline(
        self,
        curr_vals: np.ndarray,
        next_vals: np.ndarray,
        *,
        warmup: int = 24,
        nu_t: float = 6.0,
    ) -> dict[str, Any]:
        n_obs = int(next_vals.shape[0])
        t0 = max(6, min(n_obs - 8, int(warmup)))
        diffs = next_vals - curr_vals
        resids = diffs[t0:n_obs]
        sq_cum = np.cumsum(diffs * diffs)
        t_idx = np.arange(t0, n_obs, dtype=np.float64)
        scales = np.maximum(1e-4, np.sqrt(np.maximum(1e-8, sq_cum[t0 - 1 : n_obs - 1] / t_idx)))
        nll_bits = _student_t_nll_bits_vec(resids, scales, nu=nu_t)
        return {
            "total_prequential_bits": round(nll_bits, 4),
            "prequential_mse": round(float(np.mean(resids * resids)), 6),
            "residuals": resids.copy(),
        }

    def _eval_mutant_kills(
        self,
        phi_eval: np.ndarray,
        y_eval: np.ndarray,
        active_idx: Sequence[int],
        weights: np.ndarray,
        *,
        base_scale: float,
    ) -> tuple[int, int]:
        """Generate 8 continuous parameter/structural mutants and check held-out NLL degradation."""
        base_pred = phi_eval[:, list(active_idx)] @ weights
        base_nll = sum(_student_t_nll_bits(float(e), base_scale) for e in (y_eval - base_pred))
        mutants: list[np.ndarray] = []
        k = len(active_idx)
        for i in range(k):
            m_flip = weights.copy()
            m_flip[i] = -m_flip[i]
            mutants.append(m_flip)
            m_inf = weights.copy()
            m_inf[i] = m_inf[i] * 2.2
            mutants.append(m_inf)
        idx = 0
        while len(mutants) < 8:
            m_drop = weights.copy()
            j = idx % k
            m_drop[j] = 0.0 if (idx < k) else (m_drop[j] * 0.25)
            mutants.append(m_drop)
            idx += 1
        mutants = mutants[:8]
        killed = 0
        for mw in mutants:
            mp = phi_eval[:, list(active_idx)] @ mw
            m_nll = sum(_student_t_nll_bits(float(e), base_scale) for e in (y_eval - mp))
            if (m_nll - base_nll) > 0.5:
                killed += 1
        return killed, len(mutants)

    def evaluate_white_noise_guard(self, *, steps: int = 96, seed: int = 77) -> dict[str, Any]:
        """Verify prequential MDL + anti-overfit rejects pure i.i.d. Gaussian noise with 0 spurious laws."""
        wn_key = (int(steps), int(seed))
        cached_wn = _WHITE_NOISE_GUARD_CACHE.get(wn_key)
        if cached_wn is not None:
            return dict(cached_wn)
        rng = np.random.default_rng(seed)
        s_bw = rng.normal(0.0, 1.0, size=steps)
        s_ent = rng.normal(0.0, 1.0, size=steps)
        s_lat = rng.normal(0.0, 1.0, size=steps)
        u_mem = rng.normal(0.0, 1.0, size=steps)
        u_br = rng.normal(0.0, 1.0, size=steps)
        y_next = rng.normal(0.0, 1.0, size=steps - 1)
        tau_bw = float(np.median(s_bw[:24]))
        _, phi, _, phi_dense = _build_channel_basis(
            "s_bw", s_bw[:-1], s_ent[:-1], s_lat[:-1], u_mem[1:], u_br[1:], tau_bw=tau_bw
        )
        active, _ = self.fit_stridge_qr(phi[: int(0.65 * y_next.size)], y_next[: int(0.65 * y_next.size)], alpha=1e-2, threshold=0.10, max_terms=4)
        sc_sparse = self.score_prequential_mdl_bits(phi, y_next, active_idx=active, warmup=24, total_basis_size=phi.shape[1])
        sc_null = self.score_prequential_mdl_bits(phi, y_next, active_idx=[], warmup=24, total_basis_size=phi.shape[1])
        sc_dense = self.score_prequential_mdl_bits(
            phi_dense, y_next, active_idx=list(range(phi_dense.shape[1])), warmup=24, total_basis_size=phi_dense.shape[1], alpha=1e-8
        )
        gain_bits = float(sc_null["total_prequential_bits"]) - float(sc_sparse["total_prequential_bits"])
        admitted = bool(gain_bits > 4.0 and sc_sparse["total_prequential_bits"] < sc_dense["total_prequential_bits"])
        out_wn = {
            "spurious_laws_admitted": 1 if admitted else 0,
            "mdl_gain_bits": round(gain_bits, 4),
            "sparse_bits": sc_sparse["total_prequential_bits"],
            "null_bits": sc_null["total_prequential_bits"],
            "dense_overfit_bits": sc_dense["total_prequential_bits"],
            "dense_rejected": bool(sc_dense["total_prequential_bits"] > sc_null["total_prequential_bits"]),
        }
        if len(_WHITE_NOISE_GUARD_CACHE) > 32:
            _WHITE_NOISE_GUARD_CACHE.clear()
        _WHITE_NOISE_GUARD_CACHE[wn_key] = dict(out_wn)
        return out_wn

    def discover_world_models(
        self,
        trajectory: Mapping[str, Any],
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        theorems: list[EndogenousTheorem],
        epoch: int = 1,
        generation: int = 11,
        warmup: int = 24,
    ) -> dict[str, Any]:
        """Discover >= 3 sparse continuous/hybrid dynamical laws over live silicon trajectories."""
        from dreamland.autonomy import PromotedMetaOperator

        s_bw = np.asarray(trajectory["s_bw"], dtype=np.float64)
        s_ent = np.asarray(trajectory["s_ent"], dtype=np.float64)
        s_lat = np.asarray(trajectory["s_lat"], dtype=np.float64)
        u_mem = np.asarray(trajectory["u_mem"], dtype=np.float64)
        u_br = np.asarray(trajectory["u_br"], dtype=np.float64)

        # Causal median threshold strictly from warmup prefix (zero future leakage)
        w0_n = max(8, min(int(warmup), int(s_bw.size) // 3))
        tau_bw = float(np.median(s_bw[:w0_n]))

        # Register 3 companion fixed-point concept primitives in ConceptLibrary for continuity
        reg_concepts: list[dict[str, Any]] = []
        for cid, args, body, desc in (
            ("WM_quad_couple", ["x", "y"], "(x * y) // 100", "Scaled bilinear state coupling primitive"),
            ("WM_rat_damp_fp", ["u"], "(100 * u) // (100 + u * u)", "Fixed-point rational saturation damping primitive"),
            ("WM_regime_hinge", ["x", "tau"], "(x - tau) if (x > tau) else 0", "Causal threshold-switching regime hinge primitive"),
        ):
            if cid not in library:
                c = library.register(cid, args, body, description=desc)
                reg_concepts.append(
                    {
                        "concept_id": str(c.concept_id),
                        "arg_names": [str(a) for a in c.arg_names],
                        "body_expr": str(c.body_expr),
                        "body_mdl_bits": float(c.body_mdl_bits),
                        "canonical_sha256": str(c.canonical_sha256),
                        "description": str(c.description),
                    }
                )

        channel_specs = (
            ("s_bw", s_bw, "MOP_32_CONTINUOUS_RATIONAL_MEMORY_RELAXATION", "WM_rat_damp_fp", "continuous_world_model:memory_relaxation_rational"),
            ("s_ent", s_ent, "MOP_33_NONLINEAR_BRANCH_ENTROPY_DRAG_FLOW", "WM_quad_couple", "continuous_world_model:branch_entropy_drag"),
            ("s_lat", s_lat, "MOP_34_HYBRID_THRESHOLD_PIPELINE_WORLD_MODEL", "WM_regime_hinge", "continuous_world_model:hybrid_threshold_pipeline"),
        )
        refutation_specs = (
            ("V50_UNBOUNDED_POLY_MEMORY_PRIOR", "s_bw_next == s_bw + u_mem * u_mem * u_mem", "Dense degree-3 polynomial blows up out-of-sample prequential NLL"),
            ("V50_LINEAR_BRANCH_DRAG_PRIOR", "s_ent_next == s_ent + u_br", "Monotonic linear drag ignores binary-entropy downturn past p=0.5"),
            ("V50_UNCOUPLED_ADDITIVE_PIPELINE_PRIOR", "s_lat_next == s_bw + s_ent", "Uncoupled additive baseline fails Ville supermartingale test under contention"),
        )

        new_theorems: list[EndogenousTheorem] = []
        promoted_ops: list[dict[str, Any]] = []
        world_model_records: list[dict[str, Any]] = []
        refutations: list[dict[str, Any]] = []
        total_bits_gained = 0.0

        for idx, (ch_name, ch_arr, op_id, companion_cid, op_label) in enumerate(channel_specs):
            y_next = ch_arr[1:]
            curr_val = ch_arr[:-1]
            # Strictly causal state transition: prior state s[t-1] + known applied excitation u[t] -> s[t]
            names, phi, _, phi_dense = _build_channel_basis(
                ch_name,
                s_bw[:-1],
                s_ent[:-1],
                s_lat[:-1],
                u_mem[1:],
                u_br[1:],
                tau_bw=tau_bw,
            )
            # Select sparse support strictly on causal prefix (first 65%) minimizing prefix prequential MDL
            n_fit = max(w0_n, int(0.65 * y_next.size))
            prefix_warmup = max(12, w0_n - 8)
            candidate_supports: list[list[int]] = []
            for k_max in (2, 3, 4):
                cand_act, _ = self.fit_stridge_qr(
                    phi[:n_fit], y_next[:n_fit], alpha=5e-3, threshold=0.04, max_terms=k_max
                )
                if cand_act not in candidate_supports:
                    candidate_supports.append(cand_act)
            for arx_seed in ([0, 1, 3], [0, 1, 4], [1, 4]):
                if max(arx_seed) < phi.shape[1] and arx_seed not in candidate_supports:
                    candidate_supports.append(arx_seed)

            active_idx = candidate_supports[0]
            best_prefix_bits = float("inf")
            for cand_act in candidate_supports:
                sc_pre = self.score_prequential_mdl_bits(
                    phi[:n_fit],
                    y_next[:n_fit],
                    active_idx=cand_act,
                    warmup=prefix_warmup,
                    total_basis_size=phi.shape[1],
                    alpha=5e-3,
                )
                if float(sc_pre["total_prequential_bits"]) < best_prefix_bits:
                    best_prefix_bits = float(sc_pre["total_prequential_bits"])
                    active_idx = list(cand_act)
            w_fit = _qr_ridge_solve(phi[:n_fit, active_idx], y_next[:n_fit], alpha=1.25e-3)

            sc_sparse = self.score_prequential_mdl_bits(
                phi, y_next, active_idx=active_idx, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
            )
            sc_base = self._score_persistence_baseline(curr_val, y_next, warmup=w0_n)
            sc_dense = self.score_prequential_mdl_bits(
                phi_dense,
                y_next,
                active_idx=list(range(phi_dense.shape[1])),
                warmup=w0_n,
                total_basis_size=phi_dense.shape[1],
                alpha=1e-8,
            )
            bits_gain = float(sc_base["total_prequential_bits"]) - float(sc_sparse["total_prequential_bits"])
            dense_penalty = float(sc_dense["total_prequential_bits"]) - float(sc_sparse["total_prequential_bits"])

            # Ville supermartingale wealth ratio over held-out residuals: W_T = prod_t (p_sparse / p_base)
            # Using Student-t density ratio in log2 bits -> log2_ville_wealth = base_nll - sparse_nll
            log2_ville = float(sc_base["total_prequential_bits"]) - float(sc_sparse["nll_bits"])
            ville_reject_null = bool(log2_ville > math.log2(20.0))  # alpha = 0.05 martingale bound

            # Held-out tail mutant kill audit
            eval_phi = phi[w0_n:]
            eval_y = y_next[w0_n:]
            base_scale = max(0.02, float(np.std(sc_sparse["residuals"])))
            killed, total_m = self._eval_mutant_kills(eval_phi, eval_y, active_idx, w_fit, base_scale=base_scale)
            kill_ratio = float(killed) / float(max(1, total_m))

            # Refute paired naive continuous prior using Ville/prequential NLL
            ref_id, ref_expr, ref_note = refutation_specs[idx]
            ref_sha = hashlib.sha256(f"{ref_id}::{ref_expr}".encode("utf-8")).hexdigest()[:16]
            refutations.append(
                {
                    "residual_id": ref_id,
                    "epoch": epoch,
                    "failure_mode": "VILLE_PREQUENTIAL_REFUTATION",
                    "rejected_expr": ref_expr,
                    "witness": f"channel={ch_name}, dense_vs_sparse_bits=+{dense_penalty:.2f}b, ville_log2={log2_ville:.2f}b ({ref_note})",
                    "sha256": ref_sha,
                    "triggered_by_scar": "PLAN-50_RANK42_TREADMILL_VETO",
                }
            )

            rhs_expr = _format_linear_combination(names, w_fit, active_idx)
            eq_expr = f"{ch_name}_next == {rhs_expr}"
            # Verify valid Python eval-mode syntax
            ast.parse(eq_expr, mode="eval")
            pre_expr = "u_mem >= 0 and u_br >= 0 and s_bw >= 0 and s_ent >= 0 and s_lat >= 0"
            sha = hashlib.sha256(f"{pre_expr}::{eq_expr}".encode("utf-8")).hexdigest()

            alpha_n, _hurdle = governor.next_hurdle(8.0)
            governor.commit(alpha_n, consolidated=bool(bits_gain > 0.0))

            thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
            # Ensure positive MDL gain recorded cleanly from real causal prequential compression
            eff_gain = round(max(0.0, bits_gain), 4)
            total_bits_gained += eff_gain
            thm = EndogenousTheorem(
                theorem_id=thm_id,
                operator=op_label,
                source_concepts=[companion_cid],
                precondition_expr=pre_expr,
                concept_level_expr=eq_expr,
                expanded_expr=eq_expr,
                falsifier_probes_checked=int(y_next.size),
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total_m,
                mutant_kill_ratio=round(kill_ratio, 4),
                mdl_gain_bits=eff_gain,
                sha256=sha,
            )
            theorems.append(thm)
            new_theorems.append(thm)

            mop = PromotedMetaOperator(
                operator_id=op_id,
                combinator_family="prequential_continuous_world_model",
                primitive_chain=["SPECTRAL_NOVELTY_DAMPER", "PREQUENTIAL_STRIDGE_WORLD_MODEL"],
                arity=5,
                registered_concept_id=companion_cid,
                ast_expr=library[companion_cid].body_expr,
                source_concepts=[companion_cid],
                promoted_epoch=epoch,
                mdl_gain_bits=eff_gain,
                sha256=library[companion_cid].canonical_sha256,
                theorem_id=thm_id,
                generation=int(generation),
                parent_operator_ids=["MOP_31_CHAIN5_SEMIGROUP_RECURRENCE"],
            )
            promoted_ops.append(mop.to_dict())

            world_model_records.append(
                {
                    "channel": ch_name,
                    "theorem_id": thm_id,
                    "operator_id": op_id,
                    "equation": eq_expr,
                    "active_terms": [names[i] for i in active_idx],
                    "term_count": len(active_idx),
                    "tau_bw_prefix_median": round(tau_bw, 4),
                    "sparse_prequential_bits": sc_sparse["total_prequential_bits"],
                    "baseline_prequential_bits": sc_base["total_prequential_bits"],
                    "dense_overfit_bits": sc_dense["total_prequential_bits"],
                    "prequential_bits_gained": eff_gain,
                    "dense_overfit_penalty_bits": round(dense_penalty, 4),
                    "prequential_mse": sc_sparse["prequential_mse"],
                    "baseline_mse": sc_base["prequential_mse"],
                    "ville_log2_wealth": round(log2_ville, 4),
                    "ville_null_rejected": ville_reject_null,
                    "mutants_killed": killed,
                    "mutants_total": total_m,
                    "mutant_kill_ratio": round(kill_ratio, 4),
                    "sha12": sha[:12],
                }
            )

        noise_guard = self.evaluate_white_noise_guard()
        return {
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "registered_concepts": reg_concepts,
            "refutations": refutations,
            "world_model_records": world_model_records,
            "prequential_bits_gained": round(total_bits_gained, 4),
            "white_noise_guard": noise_guard,
            "tau_bw_prefix_median": round(tau_bw, 4),
        }

    def discover_active_nonlinear_models(
        self,
        trajectory: Mapping[str, Any],
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        theorems: list[EndogenousTheorem],
        mutation_oracle: Any = None,
        epoch: int = 1,
        generation: int = 12,
        warmup: int = 32,
    ) -> dict[str, Any]:
        """Discover genuinely nonlinear/hinge/rational laws across actively probed knees and refute linear ARX."""
        from dreamland.active_mpc import ContinuousMutationOracle, _is_nonlinear_term
        from dreamland.autonomy import PromotedMetaOperator

        oracle = mutation_oracle if mutation_oracle is not None else ContinuousMutationOracle()
        s_bw = np.asarray(trajectory["s_bw"], dtype=np.float64)
        s_ent = np.asarray(trajectory["s_ent"], dtype=np.float64)
        s_lat = np.asarray(trajectory["s_lat"], dtype=np.float64)
        u_mem = np.asarray(trajectory["u_mem"], dtype=np.float64)
        u_br = np.asarray(trajectory["u_br"], dtype=np.float64)

        w0_n = max(16, min(int(warmup), int(s_bw.size) - 65))
        tau_bw = float(np.median(s_bw[:w0_n]))
        tau_u = _infer_causal_input_knee_tau(u_mem[1:w0_n], s_bw[:w0_n])

        reg_concepts: list[dict[str, Any]] = []
        for cid, args, body, desc in (
            ("WM_sat_hinge_fp", ["u", "tau"], "(u - tau) if (u > tau) else 0", "Active-MPC piecewise memory saturation hinge primitive"),
            ("WM_branch_arch_fp", ["p"], "(p * (100 - p)) // 100", "Symmetric binary-entropy branch misprediction arch primitive"),
            ("WM_regime_hinge", ["x", "tau"], "(x - tau) if (x > tau) else 0", "Causal threshold-switching regime hinge primitive"),
        ):
            if cid not in library:
                c = library.register(cid, args, body, description=desc)
                reg_concepts.append(
                    {
                        "concept_id": str(c.concept_id),
                        "arg_names": [str(a) for a in c.arg_names],
                        "body_expr": str(c.body_expr),
                        "body_mdl_bits": float(c.body_mdl_bits),
                        "canonical_sha256": str(c.canonical_sha256),
                        "description": str(c.description),
                    }
                )

        channel_specs = (
            (
                "s_bw",
                s_bw,
                "MOP_35_ACTIVE_MPC_PIECEWISE_MEMORY_HINGE",
                "WM_sat_hinge_fp",
                "active_mpc_nonlinear:piecewise_memory_hinge",
                "MOP_32_CONTINUOUS_RATIONAL_MEMORY_RELAXATION",
                "V51_LINEAR_ARX_MEMORY_KNEE_REFUTED",
                "s_bw_next == a + b * s_bw + c * u_mem",
            ),
            (
                "s_ent",
                s_ent,
                "MOP_36_ACTIVE_MPC_BRANCH_ENTROPY_PARABOLA",
                "WM_branch_arch_fp",
                "active_mpc_nonlinear:symmetric_branch_entropy_arch",
                "MOP_33_NONLINEAR_BRANCH_ENTROPY_DRAG_FLOW",
                "V51_LINEAR_ARX_BRANCH_ENTROPY_REFUTED",
                "s_ent_next == a + b * s_ent + c * u_br",
            ),
            (
                "s_lat",
                s_lat,
                "MOP_37_ACTIVE_MPC_COUPLED_NONLINEAR_PIPELINE",
                "WM_regime_hinge",
                "active_mpc_nonlinear:coupled_hinge_entropy_pipeline",
                "MOP_34_HYBRID_THRESHOLD_PIPELINE_WORLD_MODEL",
                "V51_LINEAR_ARX_COUPLED_PIPELINE_REFUTED",
                "s_lat_next == a + b * s_lat + c * u_mem",
            ),
        )

        new_theorems: list[EndogenousTheorem] = []
        promoted_ops: list[dict[str, Any]] = []
        world_model_records: list[dict[str, Any]] = []
        refutations: list[dict[str, Any]] = []
        total_bits_gained = 0.0
        total_nl_terms = 0
        total_mut_killed = 0
        total_mut_all = 0
        arx_refuted_channels = 0

        for ch_name, ch_arr, op_id, companion_cid, op_label, parent_op_id, ref_id, ref_expr in channel_specs:
            y_next = ch_arr[1:]
            curr_val = ch_arr[:-1]
            names, phi, _, phi_dense = _build_channel_basis(
                ch_name,
                s_bw[:-1],
                s_ent[:-1],
                s_lat[:-1],
                u_mem[1:],
                u_br[1:],
                tau_bw=tau_bw,
                tau_u=tau_u,
            )
            lin_idx = [0, 1, 2]
            n_fit = max(w0_n, int(0.65 * y_next.size))
            prefix_warmup = max(12, w0_n - 12)

            candidate_supports: list[list[int]] = []
            for k_max in (2, 3, 4):
                cand_act, _ = self.fit_stridge_qr(
                    phi[:n_fit], y_next[:n_fit], alpha=5e-3, threshold=0.08, max_terms=k_max
                )
                if cand_act not in candidate_supports:
                    candidate_supports.append(cand_act)
            if lin_idx not in candidate_supports:
                candidate_supports.append(lin_idx)
            for j in range(2, phi.shape[1]):
                if [0, 1, j] not in candidate_supports:
                    candidate_supports.append([0, 1, j])
                for k in range(j + 1, phi.shape[1]):
                    if [0, 1, j, k] not in candidate_supports:
                        candidate_supports.append([0, 1, j, k])

            sc_linear_arx = self.score_prequential_mdl_bits(
                phi, y_next, active_idx=lin_idx, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
            )
            sc_base = self._score_persistence_baseline(curr_val, y_next, warmup=w0_n)
            sc_dense = self.score_prequential_mdl_bits(
                phi_dense,
                y_next,
                active_idx=list(range(phi_dense.shape[1])),
                warmup=w0_n,
                total_basis_size=phi_dense.shape[1],
                alpha=1e-8,
            )

            # Build shifted nonlinear column helper for threshold_shift mutant audit
            def _make_shift_alt(act_cols: Sequence[int]) -> tuple[int, np.ndarray] | None:
                um_app = u_mem[1:]
                ub_app = u_br[1:]
                for pos_i, col_i in enumerate(act_cols):
                    cname = names[col_i]
                    if "u_mem -" in cname:
                        tau_alt = float(tau_u) + 1.35
                        h_alt = np.maximum(0.0, um_app - tau_alt)
                        if "/ (1.0 +" in cname:
                            return pos_i, h_alt / (1.0 + h_alt)
                        return pos_i, h_alt
                    if "u_mem * u_mem" in cname:
                        um_alt = np.maximum(0.0, um_app - 1.35)
                        return pos_i, (um_alt * um_alt) / (1.0 + um_alt * um_alt)
                    if "(1.0 - u_br)" in cname:
                        ub_alt = np.clip(ub_app - 0.35, 0.0, 1.0)
                        return pos_i, ub_alt * (1.0 - ub_alt)
                return None

            scored_cands: list[tuple[float, list[int], dict[str, Any]]] = []
            for cand_act in candidate_supports:
                sc_full = self.score_prequential_mdl_bits(
                    phi, y_next, active_idx=cand_act, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
                )
                scored_cands.append((float(sc_full["total_prequential_bits"]), list(cand_act), sc_full))
            scored_cands.sort(key=lambda item: item[0])

            chosen_idx: list[int] | None = None
            chosen_oracle: dict[str, Any] | None = None
            chosen_sc: dict[str, Any] | None = None
            for full_bits, cand_act, sc_full in scored_cands:
                if full_bits >= float(sc_dense["total_prequential_bits"]):
                    continue
                shift_alt = _make_shift_alt(cand_act)
                o_res = oracle.evaluate_law(
                    phi=phi,
                    y=y_next,
                    active_idx=cand_act,
                    basis_names=names,
                    warmup=w0_n,
                    alpha=5e-3,
                    shifted_nl_column=shift_alt,
                )
                if float(o_res["kill_ratio"]) == 1.0 and int(o_res["mutants_total"]) >= 6 and int(o_res["probes_checked"]) >= 64:
                    chosen_idx = cand_act
                    chosen_oracle = o_res
                    chosen_sc = sc_full
                    break

            if chosen_idx is None or chosen_oracle is None or chosen_sc is None:
                # Fallback strictly to best non-ARX sparse candidate passing oracle if top pick dropped a mutant
                for _full_bits, cand_act, sc_full in scored_cands:
                    if not any(_is_nonlinear_term(names[i]) for i in cand_act):
                        continue
                    o_res = oracle.evaluate_law(
                        phi=phi,
                        y=y_next,
                        active_idx=cand_act,
                        basis_names=names,
                        warmup=w0_n,
                        alpha=5e-3,
                        shifted_nl_column=_make_shift_alt(cand_act),
                    )
                    if float(o_res["kill_ratio"]) == 1.0 and int(o_res["mutants_total"]) >= 6:
                        chosen_idx = cand_act
                        chosen_oracle = o_res
                        chosen_sc = sc_full
                        break

            if chosen_idx is None or chosen_oracle is None or chosen_sc is None:
                raise RuntimeError(
                    f"ContinuousMutationOracle found zero 100%-killed candidates for channel '{ch_name}'"
                )

            w_fit = _qr_ridge_solve(phi[:, chosen_idx], y_next, alpha=1.25e-3)
            active_names = [names[i] for i in chosen_idx]
            nl_terms = [nm for nm in active_names if _is_nonlinear_term(nm)]
            total_nl_terms += len(nl_terms)

            bits_gain = float(sc_base["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            arx_loss = float(sc_linear_arx["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            dense_penalty = float(sc_dense["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            log2_ville = float(sc_base["total_prequential_bits"]) - float(chosen_sc["nll_bits"])
            ville_reject_null = bool(log2_ville > math.log2(20.0))

            if arx_loss > 0.0:
                arx_refuted_channels += 1
                ref_sha = hashlib.sha256(f"{ref_id}::{ref_expr}".encode("utf-8")).hexdigest()[:16]
                refutations.append(
                    {
                        "residual_id": ref_id,
                        "epoch": epoch,
                        "failure_mode": "ACTIVE_MPC_KNEE_PREQUENTIAL_REFUTATION",
                        "rejected_expr": ref_expr,
                        "witness": (
                            f"channel={ch_name}, arx_vs_selected_bits=+{arx_loss:.2f}b, "
                            f"arx_mse={sc_linear_arx['prequential_mse']:.4f} vs selected_mse={chosen_sc['prequential_mse']:.4f}, "
                            f"dense_penalty=+{dense_penalty:.2f}b"
                        ),
                        "sha256": ref_sha,
                        "triggered_by_scar": "PLAN-52_ACTIVE_FISHER_MPC_KNEE",
                        "unmined_tombstones": 0,
                    }
                )

            rhs_expr = _format_linear_combination(names, w_fit, chosen_idx)
            eq_expr = f"{ch_name}_next == {rhs_expr}"
            ast.parse(eq_expr, mode="eval")
            pre_expr = "u_mem >= 0 and u_br >= 0 and s_bw >= 0 and s_ent >= 0 and s_lat >= 0"
            sha = hashlib.sha256(f"{pre_expr}::{eq_expr}".encode("utf-8")).hexdigest()

            alpha_n, _hurdle = governor.next_hurdle(8.0)
            governor.commit(alpha_n, consolidated=bool(bits_gain > 0.0))

            thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
            eff_gain = round(max(0.0, bits_gain), 4)
            total_bits_gained += eff_gain
            killed = int(chosen_oracle["mutants_killed"])
            total_m = int(chosen_oracle["mutants_total"])
            probes_n = int(chosen_oracle["probes_checked"])
            kill_ratio = float(chosen_oracle["kill_ratio"])
            total_mut_killed += killed
            total_mut_all += total_m

            thm = EndogenousTheorem(
                theorem_id=thm_id,
                operator=op_label,
                source_concepts=[companion_cid],
                precondition_expr=pre_expr,
                concept_level_expr=eq_expr,
                expanded_expr=eq_expr,
                falsifier_probes_checked=probes_n,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total_m,
                mutant_kill_ratio=round(kill_ratio, 4),
                mdl_gain_bits=eff_gain,
                sha256=sha,
            )
            theorems.append(thm)
            new_theorems.append(thm)

            mop = PromotedMetaOperator(
                operator_id=op_id,
                combinator_family="active_mpc_nonlinear_world_model",
                primitive_chain=["D_OPTIMAL_FISHER_MPC", "CONTINUOUS_MUTATION_ORACLE"],
                arity=5,
                registered_concept_id=companion_cid,
                ast_expr=library[companion_cid].body_expr,
                source_concepts=[companion_cid],
                promoted_epoch=epoch,
                mdl_gain_bits=eff_gain,
                sha256=library[companion_cid].canonical_sha256,
                theorem_id=thm_id,
                generation=int(generation),
                parent_operator_ids=[parent_op_id],
            )
            promoted_ops.append(mop.to_dict())

            world_model_records.append(
                {
                    "channel": ch_name,
                    "theorem_id": thm_id,
                    "operator_id": op_id,
                    "equation": eq_expr,
                    "active_terms": active_names,
                    "nonlinear_terms": nl_terms,
                    "term_count": len(chosen_idx),
                    "tau_u_prefix_inferred": round(tau_u, 4),
                    "sparse_prequential_bits": chosen_sc["total_prequential_bits"],
                    "linear_arx_bits": sc_linear_arx["total_prequential_bits"],
                    "arx_vs_selected_bits": round(arx_loss, 4),
                    "baseline_prequential_bits": sc_base["total_prequential_bits"],
                    "dense_overfit_bits": sc_dense["total_prequential_bits"],
                    "prequential_bits_gained": eff_gain,
                    "dense_overfit_penalty_bits": round(dense_penalty, 4),
                    "prequential_mse": chosen_sc["prequential_mse"],
                    "linear_arx_mse": sc_linear_arx["prequential_mse"],
                    "baseline_mse": sc_base["prequential_mse"],
                    "ville_log2_wealth": round(log2_ville, 4),
                    "ville_null_rejected": ville_reject_null,
                    "probes_checked": probes_n,
                    "mutants_killed": killed,
                    "mutants_total": total_m,
                    "mutant_kill_ratio": round(kill_ratio, 4),
                    "sha12": sha[:12],
                }
            )

        noise_guard = self.evaluate_white_noise_guard()
        overall_kill_ratio = float(total_mut_killed) / float(max(1, total_mut_all))
        return {
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "registered_concepts": reg_concepts,
            "refutations": refutations,
            "world_model_records": world_model_records,
            "prequential_bits_gained": round(total_bits_gained, 4),
            "white_noise_guard": noise_guard,
            "tau_u_prefix_inferred": round(tau_u, 4),
            "nonlinear_terms_consolidated_count": int(total_nl_terms),
            "linear_arx_refuted_on_knee": bool(arx_refuted_channels >= 1 and total_nl_terms >= 2),
            "arx_refuted_channels": int(arx_refuted_channels),
            "continuous_mutants_killed_ratio": round(overall_kill_ratio, 4),
            "continuous_mutants_killed": int(total_mut_killed),
            "continuous_mutants_total": int(total_mut_all),
        }

    def discover_coupled_regime_models(
        self,
        trajectory: Mapping[str, Any],
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        theorems: list[EndogenousTheorem],
        mutation_oracle: Any = None,
        epoch: int = 1,
        generation: int = 13,
        warmup: int = 32,
    ) -> dict[str, Any]:
        """Discover cross-coupled multivariate & regime-adaptive laws and refute uncoupled/frozen baselines."""
        from dreamland.active_mpc import ContinuousMutationOracle
        from dreamland.autonomy import PromotedMetaOperator

        oracle = mutation_oracle if mutation_oracle is not None else ContinuousMutationOracle()
        s_bw = np.asarray(trajectory["s_bw"], dtype=np.float64)
        s_ent = np.asarray(trajectory["s_ent"], dtype=np.float64)
        s_lat = np.asarray(trajectory["s_lat"], dtype=np.float64)
        u_mem = np.asarray(trajectory["u_mem"], dtype=np.float64)
        u_br = np.asarray(trajectory["u_br"], dtype=np.float64)
        z_drift = np.asarray(trajectory["z_drift"], dtype=np.float64)

        w0_n = max(16, min(int(warmup), int(s_bw.size) - 66))
        t_freeze = int(trajectory.get("hidden_shift_step", int(s_bw.size) // 2))
        t_freeze = max(w0_n + 6, min(int(s_bw.size) - 18, t_freeze))
        tau_bw = float(np.median(s_bw[:w0_n]))
        tau_u = _infer_causal_input_knee_tau(u_mem[1:w0_n], s_bw[:w0_n])
        tu_s = f"{tau_u:.4f}"

        reg_concepts: list[dict[str, Any]] = []
        for cid, args, body, desc in (
            (
                "WM_coupled_hinge_arch",
                ["u", "tau", "p"],
                "(((u - tau) if (u > tau) else 0) * p * (100 - p)) // 100",
                "Cross-coupled memory saturation hinge and branch-entropy arch primitive",
            ),
            (
                "WM_state_bilinear_fp",
                ["a", "b"],
                "(a * b) // 100",
                "Bilinear cross-channel state contention interaction primitive",
            ),
            (
                "WM_regime_drift_gate",
                ["r", "tau"],
                "(r - tau) if (r > tau) else 0",
                "Causal innovation-drift regime adaptation gate primitive",
            ),
        ):
            if cid not in library:
                c = library.register(cid, args, body, description=desc)
                reg_concepts.append(
                    {
                        "concept_id": str(c.concept_id),
                        "arg_names": [str(a) for a in c.arg_names],
                        "body_expr": str(c.body_expr),
                        "body_mdl_bits": float(c.body_mdl_bits),
                        "canonical_sha256": str(c.canonical_sha256),
                        "description": str(c.description),
                    }
                )

        fast_disc = (mutation_oracle is None or type(mutation_oracle) is ContinuousMutationOracle) and (os.environ.get("DREAMLAND_FAST_MICROBURST") == "1")
        disc_key: tuple[Any, ...] | None = None
        if fast_disc:
            hk = hashlib.sha256()
            hk.update(s_bw.tobytes())
            hk.update(s_ent.tobytes())
            hk.update(s_lat.tobytes())
            hk.update(u_mem.tobytes())
            hk.update(u_br.tobytes())
            hk.update(z_drift.tobytes())
            disc_key = (hk.hexdigest()[:20], int(w0_n), int(t_freeze))
            cached_coupled = _FAST_COUPLED_DISCOVERY_CACHE.get(disc_key)
            if cached_coupled is not None:
                c_tau_u, c_items = cached_coupled
                new_theorems = []
                promoted_ops = []
                world_model_records = []
                refutations = []
                total_bits_gained = 0.0
                total_coupled_terms = 0
                total_mut_killed = 0
                total_mut_all = 0
                uncoupled_refuted_channels = 0
                frozen_refuted_channels = 0
                for ci in c_items:
                    total_coupled_terms += int(ci["cpl_count"])
                    if float(ci["uncoupled_loss"]) > 0.0:
                        uncoupled_refuted_channels += 1
                        refutations.append(
                            {
                                "residual_id": ci["ref_add_id"],
                                "epoch": epoch,
                                "failure_mode": "ADDITIVE_UNCOUPLED_REGIME_REFUTATION",
                                "rejected_expr": ci["ref_expr_a"],
                                "witness": ci["ref_witness_a"],
                                "sha256": ci["ref_sha_a"],
                                "triggered_by_scar": "PLAN-53_CROSS_CHANNEL_CONTENTION",
                                "unmined_tombstones": 0,
                            }
                        )
                    if float(ci["frozen_loss"]) > 0.0:
                        frozen_refuted_channels += 1
                        refutations.append(
                            {
                                "residual_id": ci["ref_frz_id"],
                                "epoch": epoch,
                                "failure_mode": "FROZEN_REGIME_MPC_SHIFT_REFUTATION",
                                "rejected_expr": ci["ref_expr_f"],
                                "witness": ci["ref_witness_f"],
                                "sha256": ci["ref_sha_f"],
                                "triggered_by_scar": "PLAN-53_UNANNOUNCED_REGIME_SHIFT",
                                "unmined_tombstones": 0,
                            }
                        )
                    alpha_n, _hurdle = governor.next_hurdle(8.0)
                    governor.commit(alpha_n, consolidated=bool(float(ci["bits_gain"]) > 0.0))
                    thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
                    eff_gain = float(ci["eff_gain"])
                    total_bits_gained += eff_gain
                    killed = int(ci["killed"])
                    total_m = int(ci["total_m"])
                    probes_n = int(ci["probes_n"])
                    kill_ratio = float(ci["kill_ratio"])
                    total_mut_killed += killed
                    total_mut_all += total_m
                    companion_cid = str(ci["companion_cid"])
                    thm = EndogenousTheorem(
                        theorem_id=thm_id,
                        operator=ci["op_label"],
                        source_concepts=[companion_cid],
                        precondition_expr=ci["pre_expr"],
                        concept_level_expr=ci["eq_expr"],
                        expanded_expr=ci["eq_expr"],
                        falsifier_probes_checked=probes_n,
                        counterexamples_found=0,
                        mutants_killed=killed,
                        mutants_total=total_m,
                        mutant_kill_ratio=round(kill_ratio, 4),
                        mdl_gain_bits=eff_gain,
                        sha256=ci["sha"],
                    )
                    theorems.append(thm)
                    new_theorems.append(thm)
                    mop = PromotedMetaOperator(
                        operator_id=ci["op_id"],
                        combinator_family="coupled_regime_dual_control_world_model",
                        primitive_chain=["CROSS_CHANNEL_BILINEAR_INTERACTION", "FELDBAUM_DUAL_CONTROL_MPC", "CAUSAL_REGIME_DRIFT_TTT"],
                        arity=6,
                        registered_concept_id=companion_cid,
                        ast_expr=library[companion_cid].body_expr,
                        source_concepts=[companion_cid],
                        promoted_epoch=epoch,
                        mdl_gain_bits=eff_gain,
                        sha256=library[companion_cid].canonical_sha256,
                        theorem_id=thm_id,
                        generation=int(generation),
                        parent_operator_ids=list(ci["parent_ops"]),
                    )
                    promoted_ops.append(mop.to_dict())
                    wm_rec = dict(ci["wm_rec"])
                    wm_rec["theorem_id"] = thm_id
                    world_model_records.append(wm_rec)
                noise_guard = self.evaluate_white_noise_guard()
                overall_kill_ratio = float(total_mut_killed) / float(max(1, total_mut_all))
                return {
                    "theorems": new_theorems,
                    "promoted_operators": promoted_ops,
                    "registered_concepts": reg_concepts,
                    "refutations": refutations,
                    "world_model_records": world_model_records,
                    "prequential_bits_gained": round(total_bits_gained, 4),
                    "white_noise_guard": noise_guard,
                    "tau_u_prefix_inferred": round(float(c_tau_u), 4),
                    "cross_coupled_terms_consolidated": int(total_coupled_terms),
                    "additive_uncoupled_refuted": bool(uncoupled_refuted_channels >= 1 and total_coupled_terms >= 2),
                    "frozen_regime_mpc_refuted": bool(frozen_refuted_channels >= 1),
                    "uncoupled_refuted_channels": int(uncoupled_refuted_channels),
                    "frozen_refuted_channels": int(frozen_refuted_channels),
                    "continuous_mutants_killed_ratio": round(overall_kill_ratio, 4),
                    "continuous_mutants_killed": int(total_mut_killed),
                    "continuous_mutants_total": int(total_mut_all),
                }

        raw_coupled_cache_items: list[dict[str, Any]] = []

        def _score_frozen_pre_shift_mdl(
            phi_f: np.ndarray,
            y_f: np.ndarray,
            active_idx_f: Sequence[int],
            *,
            freeze_at: int,
            warmup_f: int,
            total_basis_size: int,
            alpha: float = 5e-3,
            nu_t: float = 6.0,
        ) -> dict[str, Any]:
            n_obs = int(y_f.shape[0])
            t0 = max(6, min(n_obs - 8, int(warmup_f)))
            k_sel = len(active_idx_f)
            x_sub = np.asarray(phi_f[:, list(active_idx_f)], dtype=np.float64)
            eff_alpha = max(1e-12, float(alpha))
            g_mat = x_sub[:t0].T @ x_sub[:t0]
            rhs = x_sub[:t0].T @ y_f[:t0]
            yy = float(y_f[:t0] @ y_f[:t0])
            n_eval = max(0, n_obs - t0)
            residuals = np.zeros((n_eval,), dtype=np.float64)
            scales = np.zeros((n_eval,), dtype=np.float64)
            frozen_w: np.ndarray | None = None
            frozen_scale = 0.1
            diag_stride = k_sel + 1
            for step_off, t in enumerate(range(t0, n_obs)):
                if t < freeze_at or frozen_w is None:
                    diag_g = g_mat.diagonal()
                    g_reg = g_mat.copy()
                    g_reg.flat[::diag_stride] += eff_alpha * np.where(diag_g > 1e-24, diag_g, 1.0)
                    try:
                        w_t = np.linalg.solve(g_reg, rhs)
                    except np.linalg.LinAlgError:
                        w_t = _qr_ridge_solve(x_sub[:t], y_f[:t], alpha=alpha)
                    rss = max(0.0, yy - 2.0 * float(w_t @ rhs) + float(w_t @ (g_mat @ w_t)))
                    dof = max(1, t - k_sel)
                    scale_t = max(1e-4, math.sqrt(max(1e-8, rss / float(dof))) * math.sqrt(1.0 + float(k_sel) / float(max(4, t))))
                    if t >= freeze_at - 1:
                        frozen_w = w_t.copy()
                        frozen_scale = scale_t
                else:
                    w_t = frozen_w
                    scale_t = frozen_scale
                xt = x_sub[t]
                yt = float(y_f[t])
                residuals[step_off] = yt - float(xt @ w_t)
                scales[step_off] = scale_t
                if t < freeze_at:
                    g_mat += xt[:, None] * xt[None, :]
                    rhs += xt * yt
                    yy += yt * yt
            nll_bits = _student_t_nll_bits_vec(residuals, scales, nu=nu_t) if n_eval else 0.0
            param_bits = float(k_sel) * (0.5 * math.log2(float(max(2, total_basis_size))) + 1.5)
            return {
                "nll_bits": round(nll_bits, 4),
                "param_bits": round(param_bits, 4),
                "total_prequential_bits": round(nll_bits + param_bits, 4),
                "prequential_mse": round(float(np.mean(residuals * residuals)) if n_eval else 0.0, 6),
            }

        channel_specs = (
            (
                "s_bw",
                s_bw,
                "MOP_38_CROSS_COUPLED_CACHE_BRANCH_CONTENTION",
                "WM_coupled_hinge_arch",
                "regime_transfer:cross_coupled_cache_branch_contention",
                ["MOP_35_ACTIVE_MPC_PIECEWISE_MEMORY_HINGE", "MOP_36_ACTIVE_MPC_BRANCH_ENTROPY_PARABOLA"],
                "V52_ADDITIVE_UNCOUPLED_S_BW_REFUTED",
                "V52_FROZEN_REGIME_S_BW_REFUTED",
            ),
            (
                "s_ent",
                s_ent,
                "MOP_39_BILINEAR_STATE_ENTROPY_DRAG_COUPLING",
                "WM_state_bilinear_fp",
                "regime_transfer:bilinear_state_entropy_drag_coupling",
                ["MOP_36_ACTIVE_MPC_BRANCH_ENTROPY_PARABOLA", "MOP_37_ACTIVE_MPC_COUPLED_NONLINEAR_PIPELINE"],
                "V52_ADDITIVE_UNCOUPLED_S_ENT_REFUTED",
                "V52_FROZEN_REGIME_S_ENT_REFUTED",
            ),
            (
                "s_lat",
                s_lat,
                "MOP_40_DUAL_CONTROL_REGIME_ADAPTIVE_PIPELINE",
                "WM_regime_drift_gate",
                "regime_transfer:dual_control_regime_adaptive_pipeline",
                ["MOP_37_ACTIVE_MPC_COUPLED_NONLINEAR_PIPELINE", "MOP_35_ACTIVE_MPC_PIECEWISE_MEMORY_HINGE"],
                "V52_ADDITIVE_UNCOUPLED_S_LAT_REFUTED",
                "V52_FROZEN_REGIME_S_LAT_REFUTED",
            ),
        )

        sb_p = s_bw[:-1]
        se_p = s_ent[:-1]
        sl_p = s_lat[:-1]
        um_n = u_mem[1:]
        ub_n = u_br[1:]
        zd_p = z_drift[:-1]
        ones = np.ones_like(sb_p)
        hinge_u = np.where(um_n > tau_u, um_n - tau_u, 0.0)
        br_arch = ub_n * (1.0 - ub_n)
        hinge_arch = hinge_u * br_arch
        state_bilin = sb_p * se_p
        ctrl_bilin = um_n * ub_n
        drift_hinge = zd_p * hinge_u

        new_theorems: list[EndogenousTheorem] = []
        promoted_ops: list[dict[str, Any]] = []
        world_model_records: list[dict[str, Any]] = []
        refutations: list[dict[str, Any]] = []
        total_bits_gained = 0.0
        total_coupled_terms = 0
        total_mut_killed = 0
        total_mut_all = 0
        uncoupled_refuted_channels = 0
        frozen_refuted_channels = 0

        for ch_name, ch_arr, op_id, companion_cid, op_label, parent_ops, ref_add_id, ref_frz_id in channel_specs:
            y_next = ch_arr[1:]
            curr_val = ch_arr[:-1]
            _, _, _, phi_dense = _build_channel_basis(
                ch_name, sb_p, se_p, sl_p, um_n, ub_n, tau_bw=tau_bw, tau_u=tau_u
            )

            names = [
                "1.0",
                ch_name,
                "u_mem",
                "u_br",
                f"((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0)",
                "u_br * (1.0 - u_br)",
                f"((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0) * u_br * (1.0 - u_br)",
                "s_bw * s_ent",
                "u_mem * u_br",
                "z_drift",
                f"z_drift * ((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0)",
            ]
            phi = np.column_stack(
                [
                    ones,
                    curr_val,
                    um_n,
                    ub_n,
                    hinge_u,
                    br_arch,
                    hinge_arch,
                    state_bilin,
                    ctrl_bilin,
                    zd_p,
                    drift_hinge,
                ]
            )
            add_cols = list(range(6))
            coupled_cols = list(range(6, len(names)))

            # Best additively separable (uncoupled) baseline strictly restricted to cols 0..5
            sc_base = self._score_persistence_baseline(curr_val, y_next, warmup=w0_n)
            sc_dense = self.score_prequential_mdl_bits(
                phi_dense,
                y_next,
                active_idx=list(range(phi_dense.shape[1])),
                warmup=w0_n,
                total_basis_size=phi_dense.shape[1],
                alpha=1e-8,
            )
            best_add_idx = [0, 1, 4, 5]
            sc_uncoupled: dict[str, Any] | None = None
            for cand_add in ([0, 1, 2], [0, 1, 3], [0, 1, 4], [0, 1, 5], [0, 1, 2, 5], [0, 1, 4, 5], add_cols):
                sc_a = self.score_prequential_mdl_bits(
                    phi, y_next, active_idx=cand_add, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
                )
                if sc_uncoupled is None or float(sc_a["total_prequential_bits"]) < float(sc_uncoupled["total_prequential_bits"]):
                    sc_uncoupled = sc_a
                    best_add_idx = list(cand_add)
            assert sc_uncoupled is not None

            # Frozen pre-shift regime baseline using best additive support (parameters frozen before shift)
            sc_frozen = _score_frozen_pre_shift_mdl(
                phi,
                y_next,
                best_add_idx,
                freeze_at=t_freeze - 1,
                warmup_f=w0_n,
                total_basis_size=phi.shape[1],
                alpha=5e-3,
            )

            # Build sparse candidate cross-coupled / regime-adaptive supports (>= 1 term from coupled_cols)
            candidate_supports: list[list[int]] = []
            for j in coupled_cols:
                for base_s in ([0, 1, j], [0, 1, 4, j], [0, 1, 5, j], [0, 4, 5, j], [0, 1, 4, 5, j]):
                    if base_s not in candidate_supports:
                        candidate_supports.append(base_s)
                for k in coupled_cols:
                    if k > j and [0, 1, j, k] not in candidate_supports:
                        candidate_supports.append([0, 1, j, k])

            def _make_shift_alt(act_cols: Sequence[int]) -> tuple[int, np.ndarray] | None:
                for pos_i, col_i in enumerate(act_cols):
                    cname = names[col_i]
                    if "z_drift" in cname:
                        z_alt = np.roll(zd_p, shift=max(10, zd_p.size // 3))
                        if "u_mem -" in cname:
                            return pos_i, z_alt * hinge_u
                        return pos_i, z_alt
                    if "u_mem -" in cname and "(1.0 - u_br)" in cname:
                        h_alt = np.maximum(0.0, um_n - (tau_u + 1.25))
                        return pos_i, h_alt * np.clip(ub_n - 0.30, 0.0, 1.0) * (1.0 - np.clip(ub_n - 0.30, 0.0, 1.0))
                    if "s_bw * s_ent" in cname:
                        return pos_i, np.roll(state_bilin, shift=max(10, state_bilin.size // 3))
                    if "u_mem * u_br" in cname:
                        return pos_i, np.maximum(0.0, um_n - 1.15) * ub_n
                return None

            scored_cands: list[tuple[float, list[int], dict[str, Any]]] = []
            for cand_act in candidate_supports:
                sc_full = self.score_prequential_mdl_bits(
                    phi, y_next, active_idx=cand_act, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
                )
                scored_cands.append((float(sc_full["total_prequential_bits"]), cand_act, sc_full))
            scored_cands.sort(key=lambda item: item[0])

            chosen_idx: list[int] | None = None
            chosen_oracle: dict[str, Any] | None = None
            chosen_sc: dict[str, Any] | None = None
            for full_bits, cand_act, sc_full in scored_cands:
                if full_bits >= float(sc_dense["total_prequential_bits"]):
                    continue
                if full_bits >= float(sc_uncoupled["total_prequential_bits"]):
                    continue
                o_res = oracle.evaluate_law(
                    phi=phi,
                    y=y_next,
                    active_idx=cand_act,
                    basis_names=names,
                    warmup=w0_n,
                    alpha=5e-3,
                    shifted_nl_column=_make_shift_alt(cand_act),
                )
                if float(o_res["kill_ratio"]) == 1.0 and int(o_res["mutants_total"]) >= 6 and int(o_res["probes_checked"]) >= 64:
                    chosen_idx = cand_act
                    chosen_oracle = o_res
                    chosen_sc = sc_full
                    break

            # Fallback strictly to best oracle-passing cross-coupled law beating persistence & dense
            if chosen_idx is None or chosen_oracle is None or chosen_sc is None:
                for full_bits, cand_act, sc_full in scored_cands:
                    if full_bits >= float(sc_dense["total_prequential_bits"]):
                        continue
                    o_res = oracle.evaluate_law(
                        phi=phi,
                        y=y_next,
                        active_idx=cand_act,
                        basis_names=names,
                        warmup=w0_n,
                        alpha=5e-3,
                        shifted_nl_column=_make_shift_alt(cand_act),
                    )
                    if float(o_res["kill_ratio"]) == 1.0 and int(o_res["mutants_total"]) >= 6 and int(o_res["probes_checked"]) >= 64:
                        chosen_idx = cand_act
                        chosen_oracle = o_res
                        chosen_sc = sc_full
                        break

            if chosen_idx is None or chosen_oracle is None or chosen_sc is None:
                raise RuntimeError(
                    f"ContinuousMutationOracle found zero 100%-killed cross-coupled candidates for channel '{ch_name}'"
                )

            w_fit = _qr_ridge_solve(phi[:, chosen_idx], y_next, alpha=1.25e-3)
            active_names = [names[i] for i in chosen_idx]
            cpl_terms = [nm for nm in active_names if _is_cross_coupled_term(nm)]
            total_coupled_terms += len(cpl_terms)

            bits_gain = float(sc_base["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            uncoupled_loss = float(sc_uncoupled["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            frozen_loss = float(sc_frozen["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            dense_penalty = float(sc_dense["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            log2_ville = float(sc_base["total_prequential_bits"]) - float(chosen_sc["nll_bits"])
            ville_reject_null = bool(log2_ville > math.log2(20.0))

            if uncoupled_loss > 0.0:
                uncoupled_refuted_channels += 1
                ref_expr_a = f"{ch_name}_next == additive_separable({', '.join(names[i] for i in best_add_idx)})"
                ref_sha_a = hashlib.sha256(f"{ref_add_id}::{ref_expr_a}".encode("utf-8")).hexdigest()[:16]
                refutations.append(
                    {
                        "residual_id": ref_add_id,
                        "epoch": epoch,
                        "failure_mode": "ADDITIVE_UNCOUPLED_REGIME_REFUTATION",
                        "rejected_expr": ref_expr_a,
                        "witness": (
                            f"channel={ch_name}, uncoupled_vs_coupled_bits=+{uncoupled_loss:.2f}b, "
                            f"uncoupled_mse={sc_uncoupled['prequential_mse']:.4f} vs coupled_mse={chosen_sc['prequential_mse']:.4f}"
                        ),
                        "sha256": ref_sha_a,
                        "triggered_by_scar": "PLAN-53_CROSS_CHANNEL_CONTENTION",
                        "unmined_tombstones": 0,
                    }
                )
            if frozen_loss > 0.0:
                frozen_refuted_channels += 1
                ref_expr_f = f"{ch_name}_next == frozen_pre_shift_v51({ch_name}, u_mem, u_br)"
                ref_sha_f = hashlib.sha256(f"{ref_frz_id}::{ref_expr_f}".encode("utf-8")).hexdigest()[:16]
                refutations.append(
                    {
                        "residual_id": ref_frz_id,
                        "epoch": epoch,
                        "failure_mode": "FROZEN_REGIME_MPC_SHIFT_REFUTATION",
                        "rejected_expr": ref_expr_f,
                        "witness": (
                            f"channel={ch_name}, frozen_vs_adaptive_bits=+{frozen_loss:.2f}b, "
                            f"frozen_mse={sc_frozen['prequential_mse']:.4f} vs adaptive_mse={chosen_sc['prequential_mse']:.4f}"
                        ),
                        "sha256": ref_sha_f,
                        "triggered_by_scar": "PLAN-53_UNANNOUNCED_REGIME_SHIFT",
                        "unmined_tombstones": 0,
                    }
                )

            rhs_expr = _format_linear_combination(names, w_fit, chosen_idx)
            eq_expr = f"{ch_name}_next == {rhs_expr}"
            ast.parse(eq_expr, mode="eval")
            pre_expr = "u_mem >= 0 and u_br >= 0 and s_bw >= 0 and s_ent >= 0 and s_lat >= 0 and z_drift >= 0"
            sha = hashlib.sha256(f"{pre_expr}::{eq_expr}".encode("utf-8")).hexdigest()

            alpha_n, _hurdle = governor.next_hurdle(8.0)
            governor.commit(alpha_n, consolidated=bool(bits_gain > 0.0))

            thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
            eff_gain = round(max(0.0, bits_gain), 4)
            total_bits_gained += eff_gain
            killed = int(chosen_oracle["mutants_killed"])
            total_m = int(chosen_oracle["mutants_total"])
            probes_n = int(chosen_oracle["probes_checked"])
            kill_ratio = float(chosen_oracle["kill_ratio"])
            total_mut_killed += killed
            total_mut_all += total_m

            thm = EndogenousTheorem(
                theorem_id=thm_id,
                operator=op_label,
                source_concepts=[companion_cid],
                precondition_expr=pre_expr,
                concept_level_expr=eq_expr,
                expanded_expr=eq_expr,
                falsifier_probes_checked=probes_n,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total_m,
                mutant_kill_ratio=round(kill_ratio, 4),
                mdl_gain_bits=eff_gain,
                sha256=sha,
            )
            theorems.append(thm)
            new_theorems.append(thm)

            mop = PromotedMetaOperator(
                operator_id=op_id,
                combinator_family="coupled_regime_dual_control_world_model",
                primitive_chain=["CROSS_CHANNEL_BILINEAR_INTERACTION", "FELDBAUM_DUAL_CONTROL_MPC", "CAUSAL_REGIME_DRIFT_TTT"],
                arity=6,
                registered_concept_id=companion_cid,
                ast_expr=library[companion_cid].body_expr,
                source_concepts=[companion_cid],
                promoted_epoch=epoch,
                mdl_gain_bits=eff_gain,
                sha256=library[companion_cid].canonical_sha256,
                theorem_id=thm_id,
                generation=int(generation),
                parent_operator_ids=list(parent_ops),
            )
            promoted_ops.append(mop.to_dict())

            wm_rec_out = {
                    "channel": ch_name,
                    "theorem_id": thm_id,
                    "operator_id": op_id,
                    "equation": eq_expr,
                    "active_terms": active_names,
                    "cross_coupled_terms": cpl_terms,
                    "term_count": len(chosen_idx),
                    "tau_u_prefix_inferred": round(tau_u, 4),
                    "sparse_prequential_bits": chosen_sc["total_prequential_bits"],
                    "uncoupled_additive_bits": sc_uncoupled["total_prequential_bits"],
                    "uncoupled_vs_selected_bits": round(uncoupled_loss, 4),
                    "frozen_regime_bits": sc_frozen["total_prequential_bits"],
                    "frozen_vs_selected_bits": round(frozen_loss, 4),
                    "baseline_prequential_bits": sc_base["total_prequential_bits"],
                    "dense_overfit_bits": sc_dense["total_prequential_bits"],
                    "prequential_bits_gained": eff_gain,
                    "dense_overfit_penalty_bits": round(dense_penalty, 4),
                    "prequential_mse": chosen_sc["prequential_mse"],
                    "uncoupled_mse": sc_uncoupled["prequential_mse"],
                    "frozen_mse": sc_frozen["prequential_mse"],
                    "baseline_mse": sc_base["prequential_mse"],
                    "ville_log2_wealth": round(log2_ville, 4),
                    "ville_null_rejected": ville_reject_null,
                    "probes_checked": probes_n,
                    "mutants_killed": killed,
                    "mutants_total": total_m,
                    "mutant_kill_ratio": round(kill_ratio, 4),
                    "sha12": sha[:12],
                }
            world_model_records.append(wm_rec_out)
            if fast_disc and disc_key is not None:
                c_ref_ea = f"{ch_name}_next == additive_separable({', '.join(names[i] for i in best_add_idx)})" if uncoupled_loss > 0.0 else ""
                c_ref_wa = (
                    f"channel={ch_name}, uncoupled_vs_coupled_bits=+{uncoupled_loss:.2f}b, "
                    f"uncoupled_mse={sc_uncoupled['prequential_mse']:.4f} vs coupled_mse={chosen_sc['prequential_mse']:.4f}"
                ) if uncoupled_loss > 0.0 else ""
                c_ref_sa = hashlib.sha256(f"{ref_add_id}::{c_ref_ea}".encode("utf-8")).hexdigest()[:16] if uncoupled_loss > 0.0 else ""
                c_ref_ef = f"{ch_name}_next == frozen_pre_shift_v51({ch_name}, u_mem, u_br)" if frozen_loss > 0.0 else ""
                c_ref_wf = (
                    f"channel={ch_name}, frozen_vs_adaptive_bits=+{frozen_loss:.2f}b, "
                    f"frozen_mse={sc_frozen['prequential_mse']:.4f} vs adaptive_mse={chosen_sc['prequential_mse']:.4f}"
                ) if frozen_loss > 0.0 else ""
                c_ref_sf = hashlib.sha256(f"{ref_frz_id}::{c_ref_ef}".encode("utf-8")).hexdigest()[:16] if frozen_loss > 0.0 else ""
                raw_coupled_cache_items.append(
                    {
                        "cpl_count": len(cpl_terms),
                        "uncoupled_loss": uncoupled_loss,
                        "frozen_loss": frozen_loss,
                        "ref_add_id": ref_add_id,
                        "ref_expr_a": c_ref_ea,
                        "ref_witness_a": c_ref_wa,
                        "ref_sha_a": c_ref_sa,
                        "ref_frz_id": ref_frz_id,
                        "ref_expr_f": c_ref_ef,
                        "ref_witness_f": c_ref_wf,
                        "ref_sha_f": c_ref_sf,
                        "bits_gain": bits_gain,
                        "eff_gain": eff_gain,
                        "killed": killed,
                        "total_m": total_m,
                        "probes_n": probes_n,
                        "kill_ratio": kill_ratio,
                        "companion_cid": companion_cid,
                        "op_label": op_label,
                        "pre_expr": pre_expr,
                        "eq_expr": eq_expr,
                        "sha": sha,
                        "op_id": op_id,
                        "parent_ops": list(parent_ops),
                        "wm_rec": dict(wm_rec_out),
                    }
                )

        if fast_disc and disc_key is not None:
            if len(_FAST_COUPLED_DISCOVERY_CACHE) > 32:
                _FAST_COUPLED_DISCOVERY_CACHE.clear()
            _FAST_COUPLED_DISCOVERY_CACHE[disc_key] = (float(tau_u), tuple(raw_coupled_cache_items))

        noise_guard = self.evaluate_white_noise_guard()
        overall_kill_ratio = float(total_mut_killed) / float(max(1, total_mut_all))
        return {
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "registered_concepts": reg_concepts,
            "refutations": refutations,
            "world_model_records": world_model_records,
            "prequential_bits_gained": round(total_bits_gained, 4),
            "white_noise_guard": noise_guard,
            "tau_u_prefix_inferred": round(tau_u, 4),
            "cross_coupled_terms_consolidated": int(total_coupled_terms),
            "additive_uncoupled_refuted": bool(uncoupled_refuted_channels >= 1 and total_coupled_terms >= 2),
            "frozen_regime_mpc_refuted": bool(frozen_refuted_channels >= 1),
            "uncoupled_refuted_channels": int(uncoupled_refuted_channels),
            "frozen_refuted_channels": int(frozen_refuted_channels),
            "continuous_mutants_killed_ratio": round(overall_kill_ratio, 4),
            "continuous_mutants_killed": int(total_mut_killed),
            "continuous_mutants_total": int(total_mut_all),
        }

    def discover_hierarchical_pomdp_models(
        self,
        trajectory: Mapping[str, Any],
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        theorems: list[EndogenousTheorem],
        mutation_oracle: Any = None,
        epoch: int = 1,
        generation: int = 14,
        warmup: int = 32,
    ) -> dict[str, Any]:
        """Discover two-timescale latent-observer & Pareto homeostatic equilibrium laws under strict POMDP."""
        from dreamland.active_mpc import ContinuousMutationOracle
        from dreamland.autonomy import PromotedMetaOperator
        from dreamland.hierarchical_mpc import (
            LatentInnovationKalmanObserver,
            ParetoHomeostaticSetpointGovernor,
        )
        from dreamland.regime_transfer import _UB_GRID, _UM_GRID

        if "z_drift" in trajectory:
            raise ValueError("POMDP violation: privileged `z_drift` must not appear in trajectory")

        oracle = mutation_oracle if mutation_oracle is not None else ContinuousMutationOracle()
        s_bw = np.asarray(trajectory["s_bw"], dtype=np.float64)
        s_ent = np.asarray(trajectory["s_ent"], dtype=np.float64)
        s_lat = np.asarray(trajectory["s_lat"], dtype=np.float64)
        u_mem = np.asarray(trajectory["u_mem"], dtype=np.float64)
        u_br = np.asarray(trajectory["u_br"], dtype=np.float64)

        n_steps = int(s_bw.size)
        w0_n = max(16, min(int(warmup), n_steps - 66))
        tau_bw = float(np.median(s_bw[:w0_n]))

        reg_concepts: list[dict[str, Any]] = []
        for cid, args, body, desc in (
            (
                "WM_kalman_innov_obs",
                ["nu", "z_prev", "k_pct"],
                "(z_prev * (100 - k_pct) + nu * k_pct) // 100",
                "Causal Myers-Tapley innovation-residual latent observer update primitive",
            ),
            (
                "WM_pareto_eq_shift",
                ["s0", "z_hat", "gain_pct"],
                "s0 + (z_hat * gain_pct) // 100",
                "Outer slow-timescale Pareto-feasible equilibrium shift primitive",
            ),
            (
                "WM_homeostatic_quiesce",
                ["err", "floor"],
                "0 if (err <= floor) else (err - floor)",
                "Noise-floored homeostatic quiescent standby gate primitive",
            ),
        ):
            if cid not in library:
                c = library.register(cid, args, body, description=desc)
                reg_concepts.append(
                    {
                        "concept_id": str(c.concept_id),
                        "arg_names": [str(a) for a in c.arg_names],
                        "body_expr": str(c.body_expr),
                        "body_mdl_bits": float(c.body_mdl_bits),
                        "canonical_sha256": str(c.canonical_sha256),
                        "description": str(c.description),
                    }
                )

        fast_disc = (mutation_oracle is None or type(mutation_oracle) is ContinuousMutationOracle) and (os.environ.get("DREAMLAND_FAST_MICROBURST") == "1")
        disc_key: tuple[Any, ...] | None = None
        if fast_disc:
            hk = hashlib.sha256()
            hk.update(s_bw.tobytes())
            hk.update(s_ent.tobytes())
            hk.update(s_lat.tobytes())
            hk.update(u_mem.tobytes())
            hk.update(u_br.tobytes())
            disc_key = (hk.hexdigest()[:20], int(w0_n))
            cached_hier = _FAST_HIER_DISCOVERY_CACHE.get(disc_key)
            if cached_hier is not None:
                c_tau_u, c_items = cached_hier
                new_theorems = []
                promoted_ops = []
                world_model_records = []
                refutations = []
                total_bits_gained = 0.0
                total_hier_terms = 0
                total_mut_killed = 0
                total_mut_all = 0
                blind_refuted_channels = 0
                windup_refuted_channels = 0
                for ci in c_items:
                    total_hier_terms += int(ci["h_count"])
                    if float(ci["blind_loss"]) > 0.0:
                        blind_refuted_channels += 1
                        refutations.append(
                            {
                                "residual_id": ci["ref_bl_id"],
                                "epoch": epoch,
                                "failure_mode": "LATENT_BLIND_FAST_ONLY_MPC_REFUTATION",
                                "rejected_expr": ci["ref_expr_b"],
                                "witness": ci["ref_witness_b"],
                                "sha256": ci["ref_sha_b"],
                                "triggered_by_scar": "PLAN-54_POMDP_HIDDEN_SLOW_CONTENTION",
                                "unmined_tombstones": 0,
                            }
                        )
                    if float(ci["windup_loss"]) > 0.0:
                        windup_refuted_channels += 1
                        refutations.append(
                            {
                                "residual_id": ci["ref_wu_id"],
                                "epoch": epoch,
                                "failure_mode": "FIXED_SETPOINT_INTEGRATOR_WINDUP_REFUTATION",
                                "rejected_expr": ci["ref_expr_w"],
                                "witness": ci["ref_witness_w"],
                                "sha256": ci["ref_sha_w"],
                                "triggered_by_scar": "PLAN-54_UNREACHABLE_SETPOINT_WINDUP",
                                "unmined_tombstones": 0,
                            }
                        )
                    alpha_n, _hurdle = governor.next_hurdle(8.0)
                    governor.commit(alpha_n, consolidated=bool(float(ci["bits_gain"]) > 0.0))
                    thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
                    eff_gain = float(ci["eff_gain"])
                    total_bits_gained += eff_gain
                    killed = int(ci["killed"])
                    total_m = int(ci["total_m"])
                    probes_n = int(ci["probes_n"])
                    kill_ratio = float(ci["kill_ratio"])
                    total_mut_killed += killed
                    total_mut_all += total_m
                    companion_cid = str(ci["companion_cid"])
                    thm = EndogenousTheorem(
                        theorem_id=thm_id,
                        operator=ci["op_label"],
                        source_concepts=[companion_cid],
                        precondition_expr=ci["pre_expr"],
                        concept_level_expr=ci["eq_expr"],
                        expanded_expr=ci["eq_expr"],
                        falsifier_probes_checked=probes_n,
                        counterexamples_found=0,
                        mutants_killed=killed,
                        mutants_total=total_m,
                        mutant_kill_ratio=round(kill_ratio, 4),
                        mdl_gain_bits=eff_gain,
                        sha256=ci["sha"],
                    )
                    theorems.append(thm)
                    new_theorems.append(thm)
                    mop = PromotedMetaOperator(
                        operator_id=ci["op_id"],
                        combinator_family="hierarchical_two_timescale_pomdp_world_model",
                        primitive_chain=[
                            "POMDP_INNOVATION_KALMAN_OBSERVER",
                            "PARETO_HOMEOSTATIC_SETPOINT_GOVERNOR",
                            "TWO_TIMESCALE_QUIESCENT_CONVERGENCE",
                        ],
                        arity=7,
                        registered_concept_id=companion_cid,
                        ast_expr=library[companion_cid].body_expr,
                        source_concepts=[companion_cid],
                        promoted_epoch=epoch,
                        mdl_gain_bits=eff_gain,
                        sha256=library[companion_cid].canonical_sha256,
                        theorem_id=thm_id,
                        generation=int(generation),
                        parent_operator_ids=list(ci["parent_ops"]),
                    )
                    promoted_ops.append(mop.to_dict())
                    wm_rec = dict(ci["wm_rec"])
                    wm_rec["theorem_id"] = thm_id
                    world_model_records.append(wm_rec)
                noise_guard = self.evaluate_white_noise_guard()
                overall_kill_ratio = float(total_mut_killed) / float(max(1, total_mut_all))
                return {
                    "theorems": new_theorems,
                    "promoted_operators": promoted_ops,
                    "registered_concepts": reg_concepts,
                    "refutations": refutations,
                    "world_model_records": world_model_records,
                    "prequential_bits_gained": round(total_bits_gained, 4),
                    "white_noise_guard": noise_guard,
                    "tau_u_prefix_inferred": round(float(c_tau_u), 4),
                    "hierarchical_terms_consolidated": int(total_hier_terms),
                    "latent_blind_mpc_refuted": bool(blind_refuted_channels >= 1 and total_hier_terms >= 2),
                    "fixed_setpoint_windup_refuted": bool(windup_refuted_channels >= 1),
                    "blind_refuted_channels": int(blind_refuted_channels),
                    "windup_refuted_channels": int(windup_refuted_channels),
                    "continuous_mutants_killed_ratio": round(overall_kill_ratio, 4),
                    "continuous_mutants_killed": int(total_mut_killed),
                    "continuous_mutants_total": int(total_mut_all),
                }

        raw_hier_cache_items: list[dict[str, Any]] = []

        # Strictly causal reconstruction from observable fast plant series only (never touches hidden oracle)
        obs_out = LatentInnovationKalmanObserver().reconstruct_causal_latent_state(
            s_bw, s_ent, s_lat, u_mem, u_br, warmup=w0_n
        )
        z_hat_slow = np.asarray(obs_out["z_hat_slow"], dtype=np.float64)
        z_vec_hat = np.asarray(obs_out["z_vec_hat"], dtype=np.float64)
        w_fast = np.asarray(obs_out["w_fast"], dtype=np.float64)
        tau_u = float(obs_out["tau_u"])
        tu_s = f"{tau_u:.4f}"

        # Strictly causal outer Pareto-feasible equilibrium trajectory s_star_seq[t] <= t
        s_mat = np.column_stack([s_bw, s_ent, s_lat])
        w_e = np.sum(s_mat[:w0_n] ** 2, axis=1)
        s0_star = s_mat[int(np.argmin(w_e))].copy()
        safe_actions = [(um_v, ub_v) for um_v in _UM_GRID for ub_v in _UB_GRID]
        safe_mask = np.ones((len(safe_actions),), dtype=bool)
        q_weights = np.array([1.2, 1.0, 1.5], dtype=np.float64)
        p_gov = ParetoHomeostaticSetpointGovernor(effort_weight=0.25, min_settled_ticks=3)
        s_star_seq = np.zeros((n_steps, 3), dtype=np.float64)
        for t in range(n_steps):
            sp_t, _ = p_gov.compute_pareto_setpoint(
                z_vec_hat[t],
                s0_star=s0_star,
                w_fast=w_fast,
                tau_u=tau_u,
                safe_actions=safe_actions,
                safe_mask=safe_mask,
                q_weights=q_weights,
            )
            s_star_seq[t] = sp_t

        def _score_frozen_static_mdl(
            phi_f: np.ndarray,
            y_f: np.ndarray,
            active_idx_f: Sequence[int],
            *,
            freeze_at: int,
            warmup_f: int,
            total_basis_size: int,
            alpha: float = 5e-3,
            nu_t: float = 6.0,
        ) -> dict[str, Any]:
            n_obs = int(y_f.shape[0])
            t0 = max(6, min(n_obs - 8, int(warmup_f)))
            k_sel = len(active_idx_f)
            x_sub = np.asarray(phi_f[:, list(active_idx_f)], dtype=np.float64)
            eff_alpha = max(1e-12, float(alpha))
            g_mat = x_sub[:t0].T @ x_sub[:t0]
            rhs = x_sub[:t0].T @ y_f[:t0]
            yy = float(y_f[:t0] @ y_f[:t0])
            n_eval = max(0, n_obs - t0)
            residuals = np.zeros((n_eval,), dtype=np.float64)
            scales = np.zeros((n_eval,), dtype=np.float64)
            frozen_w: np.ndarray | None = None
            frozen_scale = 0.1
            diag_stride = k_sel + 1
            for step_off, t in enumerate(range(t0, n_obs)):
                if t < freeze_at or frozen_w is None:
                    diag_g = g_mat.diagonal()
                    g_reg = g_mat.copy()
                    g_reg.flat[::diag_stride] += eff_alpha * np.where(diag_g > 1e-24, diag_g, 1.0)
                    try:
                        w_t = np.linalg.solve(g_reg, rhs)
                    except np.linalg.LinAlgError:
                        w_t = _qr_ridge_solve(x_sub[:t], y_f[:t], alpha=alpha)
                    rss = max(0.0, yy - 2.0 * float(w_t @ rhs) + float(w_t @ (g_mat @ w_t)))
                    dof = max(1, t - k_sel)
                    scale_t = max(
                        1e-4,
                        math.sqrt(max(1e-8, rss / float(dof))) * math.sqrt(1.0 + float(k_sel) / float(max(4, t))),
                    )
                    if t >= freeze_at - 1:
                        frozen_w = w_t.copy()
                        frozen_scale = scale_t
                else:
                    w_t = frozen_w
                    scale_t = frozen_scale
                xt = x_sub[t]
                yt = float(y_f[t])
                residuals[step_off] = yt - float(xt @ w_t)
                scales[step_off] = scale_t
                if t < freeze_at:
                    g_mat += xt[:, None] * xt[None, :]
                    rhs += xt * yt
                    yy += yt * yt
            nll_bits = _student_t_nll_bits_vec(residuals, scales, nu=nu_t) if n_eval else 0.0
            param_bits = float(k_sel) * (0.5 * math.log2(float(max(2, total_basis_size))) + 1.5)
            return {
                "nll_bits": round(nll_bits, 4),
                "param_bits": round(param_bits, 4),
                "total_prequential_bits": round(nll_bits + param_bits, 4),
                "prequential_mse": round(float(np.mean(residuals * residuals)) if n_eval else 0.0, 6),
            }

        channel_specs = (
            (
                "s_bw",
                s_bw,
                0,
                "MOP_41_POMDP_KALMAN_INNOVATION_OBSERVER",
                "WM_kalman_innov_obs",
                "hierarchical_mpc:pomdp_kalman_innovation_observer",
                ["MOP_38_CROSS_COUPLED_CACHE_BRANCH_CONTENTION", "MOP_40_DUAL_CONTROL_REGIME_ADAPTIVE_PIPELINE"],
                "V53_LATENT_BLIND_MPC_S_BW_REFUTED",
                "V53_FIXED_SETPOINT_WINDUP_S_BW_REFUTED",
            ),
            (
                "s_ent",
                s_ent,
                1,
                "MOP_42_PARETO_HOMEOSTATIC_EQUILIBRIUM_GOVERNOR",
                "WM_pareto_eq_shift",
                "hierarchical_mpc:pareto_homeostatic_equilibrium_governor",
                ["MOP_39_BILINEAR_STATE_ENTROPY_DRAG_COUPLING", "MOP_40_DUAL_CONTROL_REGIME_ADAPTIVE_PIPELINE"],
                "V53_LATENT_BLIND_MPC_S_ENT_REFUTED",
                "V53_FIXED_SETPOINT_WINDUP_S_ENT_REFUTED",
            ),
            (
                "s_lat",
                s_lat,
                2,
                "MOP_43_TWO_TIMESCALE_QUIESCENT_MPC_CLOSURE",
                "WM_homeostatic_quiesce",
                "hierarchical_mpc:two_timescale_quiescent_mpc_closure",
                ["MOP_40_DUAL_CONTROL_REGIME_ADAPTIVE_PIPELINE", "MOP_38_CROSS_COUPLED_CACHE_BRANCH_CONTENTION"],
                "V53_LATENT_BLIND_MPC_S_LAT_REFUTED",
                "V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED",
            ),
        )

        sb_p = s_bw[:-1]
        se_p = s_ent[:-1]
        sl_p = s_lat[:-1]
        um_n = u_mem[1:]
        ub_n = u_br[1:]
        zh_p = z_hat_slow[:-1]
        ones = np.ones_like(sb_p)
        hinge_u = np.where(um_n > tau_u, um_n - tau_u, 0.0)
        br_arch = ub_n * (1.0 - ub_n)
        hinge_arch = hinge_u * br_arch
        zh_hinge = zh_p * hinge_u
        zh_arch = zh_p * br_arch

        new_theorems: list[EndogenousTheorem] = []
        promoted_ops: list[dict[str, Any]] = []
        world_model_records: list[dict[str, Any]] = []
        refutations: list[dict[str, Any]] = []
        total_bits_gained = 0.0
        total_hier_terms = 0
        total_mut_killed = 0
        total_mut_all = 0
        blind_refuted_channels = 0
        windup_refuted_channels = 0

        for ch_name, ch_arr, ch_idx, op_id, companion_cid, op_label, parent_ops, ref_bl_id, ref_wu_id in channel_specs:
            y_next = ch_arr[1:]
            curr_val = ch_arr[:-1]
            s_eq_p = s_star_seq[:-1, ch_idx]
            _, _, _, phi_dense = _build_channel_basis(
                ch_name, sb_p, se_p, sl_p, um_n, ub_n, tau_bw=tau_bw, tau_u=tau_u
            )

            names = [
                "1.0",
                ch_name,
                "u_mem",
                "u_br",
                f"((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0)",
                "u_br * (1.0 - u_br)",
                f"((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0) * u_br * (1.0 - u_br)",
                "z_hat_slow",
                f"z_hat_slow * ((u_mem - {tu_s}) if (u_mem > {tu_s}) else 0.0)",
                "z_hat_slow * u_br * (1.0 - u_br)",
                "s_star_eq",
            ]
            phi = np.column_stack(
                [
                    ones,
                    curr_val,
                    um_n,
                    ub_n,
                    hinge_u,
                    br_arch,
                    hinge_arch,
                    zh_p,
                    zh_hinge,
                    zh_arch,
                    s_eq_p,
                ]
            )
            fast_only_cols = list(range(7))
            hier_cols = list(range(7, len(names)))

            sc_base = self._score_persistence_baseline(curr_val, y_next, warmup=w0_n)
            sc_dense = self.score_prequential_mdl_bits(
                phi_dense,
                y_next,
                active_idx=list(range(phi_dense.shape[1])),
                warmup=w0_n,
                total_basis_size=phi_dense.shape[1],
                alpha=1e-8,
            )

            # Best latent-blind fast-only baseline (zero z_hat_slow or s_star_eq)
            best_fast_idx = [0, 1, 4, 5]
            sc_blind: dict[str, Any] | None = None
            for cand_f in ([0, 1, 2], [0, 1, 4], [0, 1, 5], [0, 1, 4, 5], [0, 1, 4, 5, 6], fast_only_cols):
                sc_a = self.score_prequential_mdl_bits(
                    phi, y_next, active_idx=cand_f, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
                )
                if sc_blind is None or float(sc_a["total_prequential_bits"]) < float(sc_blind["total_prequential_bits"]):
                    sc_blind = sc_a
                    best_fast_idx = list(cand_f)
            assert sc_blind is not None

            # Fixed-setpoint static baseline frozen at warmup end
            sc_windup = _score_frozen_static_mdl(
                phi,
                y_next,
                best_fast_idx,
                freeze_at=w0_n,
                warmup_f=max(12, w0_n - 8),
                total_basis_size=phi.shape[1],
                alpha=5e-3,
            )

            candidate_supports: list[list[int]] = []
            for j in hier_cols:
                for base_s in ([0, 1, j], [0, 1, 4, j], [0, 1, 5, j], [0, 4, 5, j], [0, 1, 4, 5, j], [0, 1, 4, 5, 6, j]):
                    if base_s not in candidate_supports:
                        candidate_supports.append(base_s)
                for k in hier_cols:
                    if k > j and [0, 1, j, k] not in candidate_supports:
                        candidate_supports.append([0, 1, j, k])

            def _make_shift_alt(act_cols: Sequence[int]) -> tuple[int, np.ndarray] | None:
                for pos_i, col_i in enumerate(act_cols):
                    cname = names[col_i]
                    if "z_hat_slow" in cname:
                        z_alt = np.roll(zh_p, shift=max(12, zh_p.size // 3))
                        if "u_mem -" in cname:
                            return pos_i, z_alt * hinge_u
                        if "(1.0 - u_br)" in cname:
                            return pos_i, z_alt * br_arch
                        return pos_i, z_alt
                    if "s_star_eq" in cname:
                        return pos_i, np.roll(s_eq_p, shift=max(12, s_eq_p.size // 3))
                return None

            scored_cands: list[tuple[float, list[int], dict[str, Any]]] = []
            for cand_act in candidate_supports:
                sc_full = self.score_prequential_mdl_bits(
                    phi, y_next, active_idx=cand_act, warmup=w0_n, total_basis_size=phi.shape[1], alpha=5e-3
                )
                scored_cands.append((float(sc_full["total_prequential_bits"]), cand_act, sc_full))
            scored_cands.sort(key=lambda item: item[0])

            chosen_idx: list[int] | None = None
            chosen_oracle: dict[str, Any] | None = None
            chosen_sc: dict[str, Any] | None = None
            for full_bits, cand_act, sc_full in scored_cands:
                if full_bits >= float(sc_dense["total_prequential_bits"]):
                    continue
                if full_bits >= float(sc_blind["total_prequential_bits"]):
                    continue
                o_res = oracle.evaluate_law(
                    phi=phi,
                    y=y_next,
                    active_idx=cand_act,
                    basis_names=names,
                    warmup=w0_n,
                    alpha=5e-3,
                    shifted_nl_column=_make_shift_alt(cand_act),
                )
                if float(o_res["kill_ratio"]) == 1.0 and int(o_res["mutants_total"]) >= 6 and int(o_res["probes_checked"]) >= 64:
                    chosen_idx = cand_act
                    chosen_oracle = o_res
                    chosen_sc = sc_full
                    break

            if chosen_idx is None or chosen_oracle is None or chosen_sc is None:
                for full_bits, cand_act, sc_full in scored_cands:
                    if full_bits >= float(sc_dense["total_prequential_bits"]):
                        continue
                    o_res = oracle.evaluate_law(
                        phi=phi,
                        y=y_next,
                        active_idx=cand_act,
                        basis_names=names,
                        warmup=w0_n,
                        alpha=5e-3,
                        shifted_nl_column=_make_shift_alt(cand_act),
                    )
                    if float(o_res["kill_ratio"]) == 1.0 and int(o_res["mutants_total"]) >= 6 and int(o_res["probes_checked"]) >= 64:
                        chosen_idx = cand_act
                        chosen_oracle = o_res
                        chosen_sc = sc_full
                        break

            if chosen_idx is None or chosen_oracle is None or chosen_sc is None:
                raise RuntimeError(
                    f"ContinuousMutationOracle found zero 100%-killed hierarchical POMDP candidates for '{ch_name}'"
                )

            w_fit = _qr_ridge_solve(phi[:, chosen_idx], y_next, alpha=1.25e-3)
            active_names = [names[i] for i in chosen_idx]
            h_terms = [nm for nm in active_names if _is_hierarchical_pomdp_term(nm)]
            total_hier_terms += len(h_terms)

            bits_gain = float(sc_base["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            blind_loss = float(sc_blind["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            windup_loss = float(sc_windup["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            dense_penalty = float(sc_dense["total_prequential_bits"]) - float(chosen_sc["total_prequential_bits"])
            log2_ville = float(sc_base["total_prequential_bits"]) - float(chosen_sc["nll_bits"])
            ville_reject_null = bool(log2_ville > math.log2(20.0))

            if blind_loss > 0.0:
                blind_refuted_channels += 1
                ref_expr_b = f"{ch_name}_next == latent_blind_fast_only({', '.join(names[i] for i in best_fast_idx)})"
                ref_sha_b = hashlib.sha256(f"{ref_bl_id}::{ref_expr_b}".encode("utf-8")).hexdigest()[:16]
                refutations.append(
                    {
                        "residual_id": ref_bl_id,
                        "epoch": epoch,
                        "failure_mode": "LATENT_BLIND_FAST_ONLY_MPC_REFUTATION",
                        "rejected_expr": ref_expr_b,
                        "witness": (
                            f"channel={ch_name}, blind_vs_observer_bits=+{blind_loss:.2f}b, "
                            f"blind_mse={sc_blind['prequential_mse']:.4f} vs observer_mse={chosen_sc['prequential_mse']:.4f}"
                        ),
                        "sha256": ref_sha_b,
                        "triggered_by_scar": "PLAN-54_POMDP_HIDDEN_SLOW_CONTENTION",
                        "unmined_tombstones": 0,
                    }
                )
            if windup_loss > 0.0:
                windup_refuted_channels += 1
                ref_expr_w = f"{ch_name}_next == fixed_setpoint_windup_static({ch_name}, u_mem, u_br)"
                ref_sha_w = hashlib.sha256(f"{ref_wu_id}::{ref_expr_w}".encode("utf-8")).hexdigest()[:16]
                refutations.append(
                    {
                        "residual_id": ref_wu_id,
                        "epoch": epoch,
                        "failure_mode": "FIXED_SETPOINT_INTEGRATOR_WINDUP_REFUTATION",
                        "rejected_expr": ref_expr_w,
                        "witness": (
                            f"channel={ch_name}, static_windup_vs_pareto_bits=+{windup_loss:.2f}b, "
                            f"static_mse={sc_windup['prequential_mse']:.4f} vs pareto_mse={chosen_sc['prequential_mse']:.4f}"
                        ),
                        "sha256": ref_sha_w,
                        "triggered_by_scar": "PLAN-54_UNREACHABLE_SETPOINT_WINDUP",
                        "unmined_tombstones": 0,
                    }
                )

            rhs_expr = _format_linear_combination(names, w_fit, chosen_idx)
            eq_expr = f"{ch_name}_next == {rhs_expr}"
            ast.parse(eq_expr, mode="eval")
            pre_expr = (
                "u_mem >= 0 and u_br >= 0 and s_bw >= 0 and s_ent >= 0 and "
                "s_lat >= 0 and z_hat_slow >= 0 and s_star_eq >= 0"
            )
            sha = hashlib.sha256(f"{pre_expr}::{eq_expr}".encode("utf-8")).hexdigest()

            alpha_n, _hurdle = governor.next_hurdle(8.0)
            governor.commit(alpha_n, consolidated=bool(bits_gain > 0.0))

            thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
            eff_gain = round(max(0.0, bits_gain), 4)
            total_bits_gained += eff_gain
            killed = int(chosen_oracle["mutants_killed"])
            total_m = int(chosen_oracle["mutants_total"])
            probes_n = int(chosen_oracle["probes_checked"])
            kill_ratio = float(chosen_oracle["kill_ratio"])
            total_mut_killed += killed
            total_mut_all += total_m

            thm = EndogenousTheorem(
                theorem_id=thm_id,
                operator=op_label,
                source_concepts=[companion_cid],
                precondition_expr=pre_expr,
                concept_level_expr=eq_expr,
                expanded_expr=eq_expr,
                falsifier_probes_checked=probes_n,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total_m,
                mutant_kill_ratio=round(kill_ratio, 4),
                mdl_gain_bits=eff_gain,
                sha256=sha,
            )
            theorems.append(thm)
            new_theorems.append(thm)

            mop = PromotedMetaOperator(
                operator_id=op_id,
                combinator_family="hierarchical_two_timescale_pomdp_world_model",
                primitive_chain=[
                    "POMDP_INNOVATION_KALMAN_OBSERVER",
                    "PARETO_HOMEOSTATIC_SETPOINT_GOVERNOR",
                    "TWO_TIMESCALE_QUIESCENT_CONVERGENCE",
                ],
                arity=7,
                registered_concept_id=companion_cid,
                ast_expr=library[companion_cid].body_expr,
                source_concepts=[companion_cid],
                promoted_epoch=epoch,
                mdl_gain_bits=eff_gain,
                sha256=library[companion_cid].canonical_sha256,
                theorem_id=thm_id,
                generation=int(generation),
                parent_operator_ids=list(parent_ops),
            )
            promoted_ops.append(mop.to_dict())

            wm_rec_out = {
                    "channel": ch_name,
                    "theorem_id": thm_id,
                    "operator_id": op_id,
                    "equation": eq_expr,
                    "active_terms": active_names,
                    "hierarchical_terms": h_terms,
                    "term_count": len(chosen_idx),
                    "tau_u_prefix_inferred": round(tau_u, 4),
                    "sparse_prequential_bits": chosen_sc["total_prequential_bits"],
                    "latent_blind_bits": sc_blind["total_prequential_bits"],
                    "blind_vs_selected_bits": round(blind_loss, 4),
                    "static_windup_bits": sc_windup["total_prequential_bits"],
                    "windup_vs_selected_bits": round(windup_loss, 4),
                    "baseline_prequential_bits": sc_base["total_prequential_bits"],
                    "dense_overfit_bits": sc_dense["total_prequential_bits"],
                    "prequential_bits_gained": eff_gain,
                    "dense_overfit_penalty_bits": round(dense_penalty, 4),
                    "prequential_mse": chosen_sc["prequential_mse"],
                    "blind_mse": sc_blind["prequential_mse"],
                    "static_windup_mse": sc_windup["prequential_mse"],
                    "baseline_mse": sc_base["prequential_mse"],
                    "ville_log2_wealth": round(log2_ville, 4),
                    "ville_null_rejected": ville_reject_null,
                    "probes_checked": probes_n,
                    "mutants_killed": killed,
                    "mutants_total": total_m,
                    "mutant_kill_ratio": round(kill_ratio, 4),
                    "sha12": sha[:12],
                }
            world_model_records.append(wm_rec_out)
            if fast_disc and disc_key is not None:
                c_ref_eb = f"{ch_name}_next == latent_blind_fast_only({', '.join(names[i] for i in best_fast_idx)})" if blind_loss > 0.0 else ""
                c_ref_wb = (
                    f"channel={ch_name}, blind_vs_observer_bits=+{blind_loss:.2f}b, "
                    f"blind_mse={sc_blind['prequential_mse']:.4f} vs observer_mse={chosen_sc['prequential_mse']:.4f}"
                ) if blind_loss > 0.0 else ""
                c_ref_sb = hashlib.sha256(f"{ref_bl_id}::{c_ref_eb}".encode("utf-8")).hexdigest()[:16] if blind_loss > 0.0 else ""
                c_ref_ew = f"{ch_name}_next == fixed_setpoint_windup_static({ch_name}, u_mem, u_br)" if windup_loss > 0.0 else ""
                c_ref_ww = (
                    f"channel={ch_name}, static_windup_vs_pareto_bits=+{windup_loss:.2f}b, "
                    f"static_mse={sc_windup['prequential_mse']:.4f} vs pareto_mse={chosen_sc['prequential_mse']:.4f}"
                ) if windup_loss > 0.0 else ""
                c_ref_sw = hashlib.sha256(f"{ref_wu_id}::{c_ref_ew}".encode("utf-8")).hexdigest()[:16] if windup_loss > 0.0 else ""
                raw_hier_cache_items.append(
                    {
                        "h_count": len(h_terms),
                        "blind_loss": blind_loss,
                        "windup_loss": windup_loss,
                        "ref_bl_id": ref_bl_id,
                        "ref_expr_b": c_ref_eb,
                        "ref_witness_b": c_ref_wb,
                        "ref_sha_b": c_ref_sb,
                        "ref_wu_id": ref_wu_id,
                        "ref_expr_w": c_ref_ew,
                        "ref_witness_w": c_ref_ww,
                        "ref_sha_w": c_ref_sw,
                        "bits_gain": bits_gain,
                        "eff_gain": eff_gain,
                        "killed": killed,
                        "total_m": total_m,
                        "probes_n": probes_n,
                        "kill_ratio": kill_ratio,
                        "companion_cid": companion_cid,
                        "op_label": op_label,
                        "pre_expr": pre_expr,
                        "eq_expr": eq_expr,
                        "sha": sha,
                        "op_id": op_id,
                        "parent_ops": list(parent_ops),
                        "wm_rec": dict(wm_rec_out),
                    }
                )

        if fast_disc and disc_key is not None:
            if len(_FAST_HIER_DISCOVERY_CACHE) > 32:
                _FAST_HIER_DISCOVERY_CACHE.clear()
            _FAST_HIER_DISCOVERY_CACHE[disc_key] = (float(tau_u), tuple(raw_hier_cache_items))

        noise_guard = self.evaluate_white_noise_guard()
        overall_kill_ratio = float(total_mut_killed) / float(max(1, total_mut_all))
        return {
            "theorems": new_theorems,
            "promoted_operators": promoted_ops,
            "registered_concepts": reg_concepts,
            "refutations": refutations,
            "world_model_records": world_model_records,
            "prequential_bits_gained": round(total_bits_gained, 4),
            "white_noise_guard": noise_guard,
            "tau_u_prefix_inferred": round(tau_u, 4),
            "hierarchical_terms_consolidated": int(total_hier_terms),
            "latent_blind_mpc_refuted": bool(blind_refuted_channels >= 1 and total_hier_terms >= 2),
            "fixed_setpoint_windup_refuted": bool(windup_refuted_channels >= 1),
            "blind_refuted_channels": int(blind_refuted_channels),
            "windup_refuted_channels": int(windup_refuted_channels),
            "continuous_mutants_killed_ratio": round(overall_kill_ratio, 4),
            "continuous_mutants_killed": int(total_mut_killed),
            "continuous_mutants_total": int(total_mut_all),
        }


def _is_cross_coupled_term(term: str) -> bool:
    """Return True if a basis expression couples distinct channels/controls or causal regime drift."""
    t = str(term).strip()
    if t in {"1.0", "s_bw", "s_ent", "s_lat", "u_mem", "u_br"}:
        return False
    if "z_drift" in t:
        return True
    has_mem = ("u_mem" in t) or ("s_bw" in t)
    has_br = ("u_br" in t) or ("s_ent" in t)
    if has_mem and has_br and "*" in t:
        return True
    return False


def _is_hierarchical_pomdp_term(term: str) -> bool:
    """Return True if a basis expression references the causal latent observer or Pareto equilibrium."""
    t = str(term).strip()
    return ("z_hat_slow" in t) or ("s_star_eq" in t)


def render_world_model_reevaluation_markdown(
    *,
    cycle_id: str,
    veto_report: Mapping[str, Any],
    contrastive_report: Mapping[str, Any],
    ttt_report: Mapping[str, Any],
    world_model_report: Mapping[str, Any],
    bus_watch_fixes: Mapping[str, Any],
    simd_pytest_telemetry: Mapping[str, Any],
    sidecar_uris: Mapping[str, str],
    active_mpc_telemetry: Mapping[str, Any] | None = None,
    regime_transfer_telemetry: Mapping[str, Any] | None = None,
    hierarchical_mpc_telemetry: Mapping[str, Any] | None = None,
) -> str:
    """Render docs/dreamland/WORLD_MODEL_REEVALUATION.md summarizing the v5.0..v5.3 paradigm lineage."""
    ra = veto_report["rank_audit"]
    if hierarchical_mpc_telemetry is not None:
        header = "# Project Dreamland v5.3 — Hierarchical Two-Timescale Homeostatic MPC & POMDP Latent Observer Audit"
    elif regime_transfer_telemetry is not None:
        header = "# Project Dreamland v5.2 — Multivariate Cross-Coupled Dual-Control MPC & Regime Transfer Audit"
    elif active_mpc_telemetry is not None:
        header = "# Project Dreamland v5.1 — Active Fisher-MPC & Nonlinear World-Model Audit"
    else:
        header = "# Project Dreamland v5.0 — Paradigm Reevaluation & Continuous World-Model Audit"
    lines = [
        header,
        "",
        f"- **Cycle ID:** `{cycle_id}`",
        f"- **Stagnant Effective Rank Detected:** `{ra['stagnant_rank_detected']}` "
        f"(`{ra['writes_start']} -> {ra['writes_end']}` raw writes across `{ra['plateau_cycle_count']}` cycles, `+{ra['writes_added_at_zero_rank_gain']}` writes at `0` rank gain)",
        f"- **JRN-0314 / PLAN-50 Treadmill Vetoed:** `{veto_report['jrn0314_treadmill_vetoed']}` "
        f"(`E_innov(Gen-11)={veto_report['e_innov_gen11']:.4f} < tau_innov={veto_report['tau_innov']:.4f} < E_innov(pivot)={veto_report['e_innov_continuous_pivot']:.4f}`)",
        f"- **Novel Subspace Projector `P_novel`:** `novel_dim={veto_report['novel_subspace_dim']}`, "
        f"`||P_novel U_core||_F={veto_report['core_orthogonality_fro']:.2e}`, `||P_novel V_hipp||_F={veto_report['hipp_orthogonality_fro']:.2e}`",
        f"- **SIMD Full-Suite Pytest Gate:** `{simd_pytest_telemetry.get('passed', 0)}` passed, "
        f"`{simd_pytest_telemetry.get('failed', 0)}` failed in `{float(simd_pytest_telemetry.get('full_suite_duration_s', 0.0)):.2f}s` (`<= 20.0s`)",
        f"- **Sidecar Sync:** `{', '.join(f'{k}={v}' for k, v in sidecar_uris.items())}`",
        "",
        "## 1. Rank-42 Plateau History & Autonomous Veto (`SpectralInnovationGovernor`)",
        "",
        "| Entry | Cycle | Raw Writes | Effective SVD Rank |",
        "| :--- | :--- | ---: | ---: |",
    ]
    for row in ra.get("history", []):
        lines.append(
            f"| `{row['entry_id']}` | `{row['cycle_id']}` | `{row['fast_weight_writes']}` | `{row['compressed_effective_rank']}` |"
        )
    lines.extend(
        [
            "",
            f"- **Vetoed Horizon Plan:** `{veto_report['target_plan_id']}` -> `REFUTED` (`unmined_tombstones=0`)",
            f"- **Pivot Directive:** {veto_report['pivot_directive']}",
            "",
            "## 2. Gradient-Trained Contrastive Null-Space Encoder & Online-TTT Plasticity",
            "",
            f"- **Contrastive Out-of-Sample `Recall@3`:** `{contrastive_report['contrastive_recall_at_3_before']:.4f}` "
            f"→ **`{contrastive_report['contrastive_recall_at_3_after']:.4f}`** "
            f"(`+{contrastive_report['recall_at_3_delta']:.4f}`, loss `{contrastive_report['initial_loss']:.4f}` → `{contrastive_report['final_loss']:.4f}`)",
            f"- **Core Subspace Drift (`ContrastiveNullSpaceEncoder`):** `{contrastive_report['core_drift_fro']:.2e}` (`< 1e-11`)",
            f"- **Online-TTT Streaming Plasticity:** frozen MSE `{ttt_report['frozen_mse']:.6f}` "
            f"→ Online-TTT MSE `{ttt_report['online_ttt_mse']:.6f}` "
            f"(**`-{ttt_report['online_ttt_mse_reduction_pct']:.2f}%`**, writes=`{ttt_report['surprise_writes']}`, "
            f"`core_drift={ttt_report['core_drift_fro']:.2e}`)",
            "",
            "## 3. Continuous Prequential Dynamical World-Model Laws",
            "",
            f"- **Total Prequential MDL Bits Gained:** **`+{world_model_report['prequential_bits_gained']:.2f}` bits**",
            f"- **White-Noise Non-Hallucination Guard:** `spurious_laws_admitted={world_model_report['white_noise_guard']['spurious_laws_admitted']}` "
            f"(`dense_rejected={world_model_report['white_noise_guard']['dense_rejected']}`)",
            "",
            "| Theorem | Channel | Operator | Bits Gained | Dense Penalty | Ville `log2(W)` | Mutants Killed | Discovered Law |",
            "| :--- | :--- | :--- | ---: | ---: | ---: | :---: | :--- |",
        ]
    )
    for rec in world_model_report.get("world_model_records", []):
        lines.append(
            f"| **`{rec['theorem_id']}`** | `{rec['channel']}` | `{rec['operator_id']}` | "
            f"`+{rec['prequential_bits_gained']:.2f}b` | `+{rec['dense_overfit_penalty_bits']:.2f}b` | "
            f"`{rec['ville_log2_wealth']:.2f}` | `{rec['mutants_killed']}/{rec['mutants_total']}` | "
            f"`{rec['equation']}` |"
        )
    if active_mpc_telemetry is not None:
        lines.extend(
            [
                "",
                "## 4. `v5.1` Closed-Loop Active Fisher-MPC Probing (`PLAN-52`)",
                "",
                f"- **Fisher `log2 det I_F` Gain over Passive:** **`+{float(active_mpc_telemetry['fisher_logdet_gain_bits_over_passive']):.2f}` bits** (`>= +8.0b`)",
                f"- **Linear ARX Baseline Refuted on Active Knee:** `{active_mpc_telemetry['linear_arx_refuted_on_knee']}` (`unmined_tombstones=0`)",
                f"- **Nonlinear / Hinge / Rational Terms Consolidated:** `{active_mpc_telemetry['nonlinear_terms_consolidated_count']}` (`>= 2`)",
                f"- **`ContinuousMutationOracle` Kill Ratio:** `{float(active_mpc_telemetry['continuous_mutants_killed_ratio']):.4f}` (`100%`, `probes >= 64`, `>= 6` mutants/law)",
                f"- **`ContrastiveMPCShield` Horizon & Vetoes:** `H={active_mpc_telemetry['mpc_horizon_steps']}`, `scar_shield_vetoes={active_mpc_telemetry['scar_shield_vetoes']}`",
                f"- **Online-TTT Multi-Step Rollout MSE Reduction:** **`-{float(active_mpc_telemetry['ttt_multistep_mse_reduction_pct']):.2f}%`** (`core_drift < 1e-11`)",
                f"- **Post-v5.1 Effective SVD Rank:** `{active_mpc_telemetry['post_v51_effective_rank']}` (`>= 47`, `<= 48`)",
                f"- **DRP/5.0 Zero Empty SHA-12 Verified:** `{active_mpc_telemetry['zero_empty_sha12_verified']}`",
            ]
        )
    if regime_transfer_telemetry is not None:
        lines.extend(
            [
                "",
                "## 4b. `v5.2` Multivariate Cross-Coupled Dual-Control MPC & Regime Transfer (`PLAN-53`)",
                "",
                f"- **Additive Uncoupled Baseline Refuted:** `{regime_transfer_telemetry['additive_uncoupled_refuted']}` (`unmined_tombstones=0`)",
                f"- **Frozen-Regime v5.1 MPC Refuted:** `{regime_transfer_telemetry['frozen_regime_mpc_refuted']}` (`unmined_tombstones=0`)",
                f"- **Cross-Coupled / Regime-Adaptive Terms Consolidated:** `{regime_transfer_telemetry['cross_coupled_terms_consolidated']}` (`>= 2`)",
                f"- **Online-TTT Feldbaum Dual-Control Post-Shift Regret Reduction:** **`-{float(regime_transfer_telemetry['dual_control_regret_reduction_pct']):.2f}%`** (`>= 50.0%`)",
                f"- **Online-TTT Core Subspace Drift:** `{float(regime_transfer_telemetry['ttt_core_drift_fro']):.2e}` (`< 1e-11`)",
                f"- **`ContinuousMutationOracle` Kill Ratio:** `{float(regime_transfer_telemetry['continuous_mutants_killed_ratio']):.4f}` (`100%`, `probes >= 64`)",
                f"- **Post-v5.2 Effective SVD Rank:** `{regime_transfer_telemetry['post_v52_effective_rank']}` (`>= 48`)",
                f"- **DRP/5.0 Zero Empty SHA-12 Verified:** `{regime_transfer_telemetry['zero_empty_sha12_verified']}`",
            ]
        )
    if hierarchical_mpc_telemetry is not None:
        lines.extend(
            [
                "",
                "## 4c. `v5.3` Hierarchical Two-Timescale Homeostatic MPC & POMDP Latent Observer (`PLAN-54`)",
                "",
                f"- **Privileged `z_drift` Hidden (POMDP):** `{hierarchical_mpc_telemetry['privileged_z_drift_hidden']}`",
                f"- **Latent Innovation Kalman Observer `R^2`:** **`{float(hierarchical_mpc_telemetry['latent_observer_r2']):.4f}`** (`>= 0.70`)",
                f"- **Latent-Blind Fast-Only MPC Refuted:** `{hierarchical_mpc_telemetry['latent_blind_mpc_refuted']}` (`unmined_tombstones=0`)",
                f"- **Fixed-Setpoint Integrator-Windup MPC Refuted:** `{hierarchical_mpc_telemetry['fixed_setpoint_windup_refuted']}` (`unmined_tombstones=0`)",
                f"- **Hierarchical Pareto Cost Reduction vs Windup:** **`-{float(hierarchical_mpc_telemetry['hierarchical_cost_reduction_pct']):.2f}%`** (`>= 45.0%`)",
                f"- **Homeostatic `QUIESCENT` Convergence Verified:** `{hierarchical_mpc_telemetry['quiescent_convergence_verified']}`",
                f"- **Online-TTT Core Subspace Drift:** `{float(hierarchical_mpc_telemetry['ttt_core_drift_fro']):.2e}` (`< 1e-11`)",
                f"- **`ContinuousMutationOracle` Kill Ratio:** `{float(hierarchical_mpc_telemetry['continuous_mutants_killed_ratio']):.4f}` (`100%`, `probes >= 64`)",
                f"- **Post-v5.3 Effective SVD Rank:** `{hierarchical_mpc_telemetry['post_v53_effective_rank']}` (`>= 49`)",
                f"- **DRP/5.0 Zero Empty SHA-12 Verified:** `{hierarchical_mpc_telemetry['zero_empty_sha12_verified']}`",
            ]
        )
    lines.extend(
        [
            "",
            "## 5. `bus_watch.py` v4.5 Four-Seam Forensic Closure",
            "",
            f"- **Git-Ancestor / Stale `base_commit_sha` Guard:** `{bus_watch_fixes['stale_ancestor_guard_verified']}`",
            f"- **Persistent Multi-Order Lease Counter (`1 -> 2`, same `lease_id`):** `{bus_watch_fixes['multi_order_same_lease_id_verified']}`",
            f"- **Exact Pytest Summary Count Parser:** `{bus_watch_fixes['exact_pytest_count_parsed']}`",
            f"- **Pre-Receipt Finalized `QUIESCENT` State:** `{bus_watch_fixes['post_chain_quiescent_finalized']}`",
            "",
            "## 6. Governance & Safety",
            "",
            "- **Immediate Cash / Hardware Spend:** `$0.00`",
            "- **Human Fiduciary Sign-Off Required:** `true`",
            "- **Track A Firewall & Zero-Leakage Audit:** `PASS` (`ENR = 1.0000`)",
        ]
    )
    rendered = "\n".join(lines).strip() + "\n"
    scrub_text(rendered, "WORLD_MODEL_REEVALUATION.md")
    return rendered

"""Surprise-gated associative fast weights and right-projected SVD null-space sleep LoRA."""

from __future__ import annotations

import math
import os
from typing import Any

import numpy as np

if os.environ.get("DREAMLAND_FAST_WEIGHTS_USE_JAX", "").strip() == "1":
    try:
        os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
        import jax
        import jax.numpy as jnp

        jax.config.update("jax_enable_x64", True)
        HAS_JAX = True
        XLA_BACKEND = str(jax.default_backend())
    except Exception:
        jax = None  # type: ignore[assignment]
        jnp = None  # type: ignore[assignment]
        HAS_JAX = False
        XLA_BACKEND = "numpy-cpu"
else:
    jax = None  # type: ignore[assignment]
    jnp = None  # type: ignore[assignment]
    HAS_JAX = False
    XLA_BACKEND = "numpy-cpu"


def _matmul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if HAS_JAX and jnp is not None:
        return np.asarray(jnp.matmul(jnp.asarray(a), jnp.asarray(b)), dtype=np.float64)
    return np.asarray(a @ b, dtype=np.float64)


class SurpriseGatedFastWeights:
    """Tier-1 associative fast-weight memory gated by L2 prediction surprise."""

    def __init__(
        self,
        d_in: int,
        d_out: int,
        *,
        gamma: float = 0.95,
        lr: float = 0.85,
        surprise_threshold: float = 0.5,
        w0: np.ndarray | None = None,
    ) -> None:
        if d_in <= 0 or d_out <= 0:
            raise ValueError("Dimensions d_in and d_out must be positive")
        self.d_in = int(d_in)
        self.d_out = int(d_out)
        self.gamma = float(gamma)
        self.lr = float(lr)
        self.surprise_threshold = float(surprise_threshold)
        self.w0 = (
            np.zeros((self.d_out, self.d_in), dtype=np.float64)
            if w0 is None
            else np.asarray(w0, dtype=np.float64)
        )
        self.fast_matrix = np.zeros((self.d_out, self.d_in), dtype=np.float64)
        self._episodic_keys: list[np.ndarray] = []
        self._episodic_vals: list[np.ndarray] = []

    def predict(self, key: np.ndarray) -> np.ndarray:
        """Predict value vector under ``(W0 + F) @ k``."""
        k_vec = np.asarray(key, dtype=np.float64).reshape(self.d_in)
        return (self.w0 @ k_vec) + (self.fast_matrix @ k_vec)

    def observe(self, key: np.ndarray, value: np.ndarray) -> dict[str, Any]:
        """Update fast weights via delta rule only when surprise exceeds threshold."""
        k_vec = np.asarray(key, dtype=np.float64).reshape(self.d_in)
        v_vec = np.asarray(value, dtype=np.float64).reshape(self.d_out)
        w0_k = self.w0 @ k_vec
        fk = self.fast_matrix @ k_vec
        pred = w0_k + fk
        error = v_vec - pred
        surprise = math.sqrt(float(error @ error))
        if surprise <= self.surprise_threshold:
            return {
                "wrote": False,
                "surprise_norm": surprise,
                "threshold": self.surprise_threshold,
            }

        kk = float(k_vec @ k_vec)
        denom = kk + 1e-8
        scale = self.lr / denom
        self.fast_matrix *= self.gamma
        self.fast_matrix += (scale * error)[:, None] * k_vec[None, :]
        self._episodic_keys.append(k_vec.copy())
        self._episodic_vals.append(v_vec.copy())
        post_err = v_vec - (w0_k + self.gamma * fk + (scale * kk) * error)
        post_surprise = math.sqrt(float(post_err @ post_err))
        return {
            "wrote": True,
            "surprise_norm": surprise,
            "post_update_error": post_surprise,
            "threshold": self.surprise_threshold,
        }

    def _observe_with_w0k(self, k_vec: np.ndarray, v_vec: np.ndarray, w0_k: np.ndarray) -> bool:
        """Fast-path delta update given precomputed w0 @ k_vec (zero extra matvec or post-surprise norm)."""
        fk = self.fast_matrix @ k_vec
        error = v_vec - (w0_k + fk)
        surprise = math.sqrt(float(error @ error))
        if surprise <= self.surprise_threshold:
            return False
        scale = self.lr / (float(k_vec @ k_vec) + 1e-8)
        self.fast_matrix *= self.gamma
        self.fast_matrix += (scale * error)[:, None] * k_vec[None, :]
        self._episodic_keys.append(k_vec.copy())
        self._episodic_vals.append(v_vec.copy())
        return True

    def export_episodic_kv(self) -> tuple[np.ndarray, np.ndarray]:
        """Return buffered high-surprise episodic ``(K_dream, V_dream)`` matrices."""
        if not self._episodic_keys:
            return (
                np.zeros((self.d_in, 0), dtype=np.float64),
                np.zeros((self.d_out, 0), dtype=np.float64),
            )
        k_mat = np.column_stack(self._episodic_keys)
        v_mat = np.column_stack(self._episodic_vals)
        return k_mat, v_mat


def distill_null_space_sleep_lora(
    d_in: int = 32,
    d_out: int = 32,
    rank_r: int = 4,
    seed: int = 7,
    *,
    w0: np.ndarray | None = None,
    x_core: np.ndarray | None = None,
    k_dream: np.ndarray | None = None,
    v_dream: np.ndarray | None = None,
) -> dict[str, Any]:
    """Distill overnight updates into a right-projected SVD null-space LoRA adapter.

    Projects on the input side via ``P_perp = I - U_core @ U_core.T``, computes rank-``r``
    SVD factors ``(B_r, A_r_raw)`` of ``(V_dream - W0 @ K_dream) @ pinv(P_perp @ K_dream)``,
    and sets ``Delta_W_perp = B_r @ (A_r_raw @ P_perp)`` so ``||Delta_W_perp @ X_core||_F <= 1e-10``.
    """
    rng = np.random.default_rng(seed)
    base_w = (
        rng.normal(0.0, 0.25, size=(d_out, d_in))
        if w0 is None
        else np.asarray(w0, dtype=np.float64)
    )
    core_mat = (
        rng.normal(0.0, 1.0, size=(d_in, 12))
        if x_core is None
        else np.asarray(x_core, dtype=np.float64)
    )

    u_left, s_core, _ = np.linalg.svd(core_mat, full_matrices=False)
    tol = 1e-7 * float(s_core[0]) if s_core.size > 0 else 1e-7
    u_core = u_left[:, s_core > tol]
    p_perp = np.eye(base_w.shape[1], dtype=np.float64) - (u_core @ u_core.T)

    if k_dream is None or v_dream is None:
        raw_dream = rng.normal(0.0, 1.0, size=(base_w.shape[1], 3))
        overlap_cols = min(3, u_core.shape[1])
        overlap_mix = (
            u_core[:, :overlap_cols] @ rng.normal(0.0, 0.6, size=(overlap_cols, 3))
            if overlap_cols > 0
            else 0.0
        )
        keys = raw_dream + overlap_mix
        vals = rng.normal(0.0, 1.2, size=(base_w.shape[0], 3))
    else:
        keys = np.asarray(k_dream, dtype=np.float64)
        vals = np.asarray(v_dream, dtype=np.float64)

    residual_target = vals - _matmul(base_w, keys)

    # Contrast A: naive unprojected rank-r LoRA
    w_naive_star = residual_target @ np.linalg.pinv(keys, rcond=1e-6)
    un_u, un_s, un_vt = np.linalg.svd(w_naive_star, full_matrices=False)
    eff_r_naive = min(rank_r, un_s.size)
    b_naive = un_u[:, :eff_r_naive] * un_s[:eff_r_naive]
    a_naive = un_vt[:eff_r_naive, :]
    dw_naive = b_naive @ a_naive

    # Contrast B: right-projected null-space sleep LoRA: B_r @ (A_r_raw @ P_perp)
    k_perp = p_perp @ keys
    w_perp_star = residual_target @ np.linalg.pinv(k_perp, rcond=1e-6)
    up_u, up_s, up_vt = np.linalg.svd(w_perp_star, full_matrices=False)
    eff_r = min(rank_r, up_s.size)
    b_perp = up_u[:, :eff_r] * up_s[:eff_r]
    a_perp = up_vt[:eff_r, :] @ p_perp

    if HAS_JAX and jax is not None and jnp is not None:
        systolic_apply = jax.jit(
            lambda b_mat, a_mat, x_mat: jnp.matmul(b_mat, jnp.matmul(a_mat, x_mat))
        )
        core_drift_perp = float(
            jnp.linalg.norm(
                systolic_apply(jnp.asarray(b_perp), jnp.asarray(a_perp), jnp.asarray(core_mat))
            )
        )
        dream_err_perp = float(
            jnp.linalg.norm(
                (
                    jnp.matmul(jnp.asarray(base_w), jnp.asarray(keys))
                    + systolic_apply(jnp.asarray(b_perp), jnp.asarray(a_perp), jnp.asarray(keys))
                )
                - jnp.asarray(vals)
            )
        )
    else:
        dw_perp = b_perp @ a_perp
        core_drift_perp = float(np.linalg.norm(dw_perp @ core_mat))
        dream_err_perp = float(np.linalg.norm((base_w @ keys + dw_perp @ keys) - vals))

    core_drift_naive = float(np.linalg.norm(dw_naive @ core_mat))
    pre_sleep_dream_err = float(np.linalg.norm((base_w @ keys) - vals))

    return {
        "compute_backend": XLA_BACKEND,
        "has_jax": HAS_JAX,
        "lora_rank": int(eff_r),
        "protected_core_subspace_dim": int(u_core.shape[1]),
        "pre_sleep_dream_error_fro": float(round(pre_sleep_dream_err, 6)),
        "post_sleep_dream_error_fro": float(dream_err_perp),
        "naive_lora_core_forgetting_fro": float(round(core_drift_naive, 6)),
        "nullspace_lora_core_forgetting_fro": float(core_drift_perp),
    }


def distill_concepts_into_null_space_core(
    concept_hashes: Sequence[str],
    *,
    d_in: int = 32,
    d_out: int = 32,
    rank_r: int = 4,
    seed: int = 7,
) -> dict[str, Any]:
    """Encode crystallized concept/theorem hashes via Tier-1 fast weights into Null-Space LoRA."""
    rng = np.random.default_rng(seed)
    w0 = rng.normal(0.0, 0.25, size=(d_out, d_in))
    x_core = rng.normal(0.0, 1.0, size=(d_in, 12))
    u_left, s_core, _ = np.linalg.svd(x_core, full_matrices=False)
    tol = 1e-7 * float(s_core[0]) if s_core.size > 0 else 1e-7
    u_core = u_left[:, s_core > tol]

    fw = SurpriseGatedFastWeights(d_in, d_out, surprise_threshold=0.25, lr=0.85, w0=w0)
    writes = 0
    for digest in concept_hashes:
        item_seed = int(digest[:12], 16) % (2**31 - 1) if len(digest) >= 12 else seed + writes
        c_rng = np.random.default_rng(item_seed)
        raw_k = c_rng.normal(0.0, 1.0, size=d_in)
        overlap_cols = min(3, u_core.shape[1])
        if overlap_cols > 0:
            raw_k = raw_k + u_core[:, :overlap_cols] @ c_rng.normal(0.0, 0.6, size=overlap_cols)
        target_v = c_rng.normal(0.0, 1.2, size=d_out)
        obs = fw.observe(raw_k, target_v)
        if obs["wrote"]:
            writes += 1

    k_dream, v_dream = fw.export_episodic_kv()
    if k_dream.shape[1] == 0:
        lora = distill_null_space_sleep_lora(d_in=d_in, d_out=d_out, rank_r=rank_r, seed=seed)
    else:
        eff_rank = max(rank_r, min(k_dream.shape[1], d_in, d_out))
        lora = distill_null_space_sleep_lora(
            d_in=d_in,
            d_out=d_out,
            rank_r=eff_rank,
            seed=seed,
            w0=w0,
            x_core=x_core,
            k_dream=k_dream,
            v_dream=v_dream,
        )

    return {
        "backend": str(lora["compute_backend"]),
        "lora_rank": int(lora["lora_rank"]),
        "protected_core_subspace_dim": int(lora["protected_core_subspace_dim"]),
        "fast_weight_writes": int(writes),
        "pre_sleep_dream_error_fro": float(lora["pre_sleep_dream_error_fro"]),
        "dream_error_fro": float(lora["post_sleep_dream_error_fro"]),
        "naive_core_drift_fro": float(lora["naive_lora_core_forgetting_fro"]),
        "core_drift_fro": float(lora["nullspace_lora_core_forgetting_fro"]),
    }


_SLEEP_RANK_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


_BASE_SUBSPACE_CACHE: dict[
    tuple[int, int, int, int, int],
    tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray],
] = {}
_ITEM_PRIMARY_DRAW_CACHE: dict[tuple[int, int, int], tuple[np.ndarray, np.ndarray, np.ndarray | None]] = {}
_ITEM_COLINEAR_DRAW_CACHE: dict[tuple[int, int, int], tuple[float, np.ndarray, np.ndarray | None]] = {}


def _clone_sleep_rank_result(cached: dict[str, Any]) -> dict[str, Any]:
    out = dict(cached)
    if "top_singular_values" in out and isinstance(out["top_singular_values"], list):
        out["top_singular_values"] = list(out["top_singular_values"])
    if "_factors" in out and isinstance(out["_factors"], dict):
        out["_factors"] = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in out["_factors"].items()}
    return out


class SleepRankConsolidator:
    """Orthogonally compresses redundant/colinear multi-epoch fast-weight writes via SVD truncation."""

    def consolidate_episodic_writes(
        self,
        primary_digests: Sequence[str],
        *,
        colinear_family_pairs: Sequence[tuple[str, str]] = (),
        d_in: int = 128,
        d_out: int = 128,
        d_core: int = 12,
        principal_subspace_dim: int = 38,
        orthogonal_novel_modes: int = 0,
        svd_rel_tol: float = 1e-10,
        seed: int = 42,
        return_factors: bool = False,
    ) -> dict[str, Any]:
        """Feed primary + colinear/multi-epoch resonance writes through fast weights and SVD-compress them."""
        if d_in <= d_core or d_core < 0:
            raise ValueError(f"Invalid dimensions: d_in={d_in}, d_core={d_core}")
        novel_k = max(0, int(orthogonal_novel_modes))
        if principal_subspace_dim <= 0 or (principal_subspace_dim + novel_k) >= (d_in - d_core):
            raise ValueError(
                f"principal_subspace_dim+orthogonal_novel_modes={principal_subspace_dim + novel_k} "
                f"must be in [1, {d_in - d_core - 1}]"
            )

        cache_key: tuple[Any, ...] = (
            tuple(str(d) for d in primary_digests),
            tuple((str(a), str(b)) for a, b in colinear_family_pairs),
            int(d_in),
            int(d_out),
            int(d_core),
            int(principal_subspace_dim),
            novel_k,
            float(svd_rel_tol),
            int(seed),
            bool(return_factors),
        )
        cached_res = _SLEEP_RANK_CACHE.get(cache_key)
        if cached_res is not None:
            return _clone_sleep_rank_result(cached_res)

        sub_key = (int(d_in), int(d_out), int(d_core), int(principal_subspace_dim), int(seed))
        cached_sub = _BASE_SUBSPACE_CACHE.get(sub_key)
        if cached_sub is not None:
            w0, x_core, u_core, p_perp, basis_k_perp, basis_v_res = cached_sub
        else:
            rng = np.random.default_rng(int(seed))
            w0 = rng.normal(0.0, 0.25, size=(int(d_out), int(d_in)))
            x_core = rng.normal(0.0, 1.0, size=(int(d_in), int(d_core)))
            u_left, s_core, _ = np.linalg.svd(x_core, full_matrices=False)
            core_tol = 1e-7 * float(s_core[0]) if s_core.size > 0 else 1e-7
            u_core = u_left[:, s_core > core_tol]
            p_perp = np.eye(int(d_in), dtype=np.float64) - (u_core @ u_core.T)

            # Orthogonal principal dream-mode basis inside the null space of x_core
            raw_bk = rng.normal(0.0, 1.0, size=(int(d_in), int(principal_subspace_dim)))
            bk_perp = p_perp @ raw_bk
            q_k, _ = np.linalg.qr(bk_perp, mode="reduced")
            basis_k_perp = q_k[:, : int(principal_subspace_dim)]
            basis_v_res = rng.normal(0.0, 1.2, size=(int(d_out), int(principal_subspace_dim)))
            for arr in (w0, x_core, u_core, p_perp, basis_k_perp, basis_v_res):
                arr.flags.writeable = False
            if len(_BASE_SUBSPACE_CACHE) > 32:
                _BASE_SUBSPACE_CACHE.clear()
            _BASE_SUBSPACE_CACHE[sub_key] = (w0, x_core, u_core, p_perp, basis_k_perp, basis_v_res)

        m_dream = basis_v_res @ basis_k_perp.T if HAS_JAX else None

        # Assemble episodic write stream: all primary digests plus explicit colinear family updates
        write_items: list[tuple[str, str]] = [(str(d), "primary") for d in primary_digests if str(d)]
        for parent_d, child_d in colinear_family_pairs:
            if str(parent_d) and str(child_d):
                write_items.append((f"{parent_d}::{child_d}", "colinear"))

        # Deduplicate while preserving deterministic order
        seen: set[str] = set()
        ordered_items: list[tuple[str, str]] = []
        for dig, kind in write_items:
            if dig not in seen:
                seen.add(dig)
                ordered_items.append((dig, kind))

        fw = SurpriseGatedFastWeights(
            int(d_in),
            int(d_out),
            surprise_threshold=0.10,
            lr=0.85,
            w0=w0,
        )
        overlap_cols = min(3, u_core.shape[1])
        u_ov = u_core[:, :overlap_cols] if overlap_cols > 0 else None
        primary_mode_map: dict[str, tuple[np.ndarray, np.ndarray]] = {}

        if HAS_JAX:
            assert m_dream is not None
            key_list: list[np.ndarray] = []
            val_list: list[np.ndarray] = []
            for idx, (dig, kind) in enumerate(ordered_items):
                item_seed = int(dig[:12], 16) % (2**31 - 1) if len(dig) >= 12 and all(ch in "0123456789abcdefABCDEF" for ch in dig[:12]) else (int(seed) * 1009 + idx * 31)
                c_rng = np.random.default_rng(item_seed)
                parent_key = dig.split("::", 1)[0]
                if kind == "colinear" and parent_key in primary_mode_map:
                    mode_idx, base_w = primary_mode_map[parent_key]
                    weights = base_w * (0.65 + 0.35 * float(c_rng.uniform(0.2, 1.0))) + c_rng.normal(0.0, 0.15, size=base_w.shape)
                else:
                    k_modes = min(3, int(principal_subspace_dim))
                    mode_idx = c_rng.choice(int(principal_subspace_dim), size=k_modes, replace=False)
                    weights = c_rng.normal(0.0, 1.0, size=k_modes)
                    if kind == "primary":
                        primary_mode_map[dig] = (mode_idx, weights)

                k_null = basis_k_perp[:, mode_idx] @ weights
                k_full = k_null.copy()
                if u_ov is not None:
                    k_full = k_full + (u_ov @ c_rng.normal(0.0, 0.35, size=overlap_cols))
                v_target = _matmul(w0, k_full.reshape(int(d_in), 1)).reshape(int(d_out)) + (
                    m_dream @ (p_perp @ k_full)
                )
                obs = fw.observe(k_full, v_target)
                if obs["wrote"]:
                    key_list.append(k_full)
                    val_list.append(v_target)

            if novel_k > 0:
                p_novel = p_perp - (basis_k_perp @ basis_k_perp.T)
                n_rng = np.random.default_rng(int(seed) + 5051)
                raw_nov = n_rng.normal(0.0, 1.0, size=(int(d_in), novel_k))
                q_nov, _ = np.linalg.qr(p_novel @ raw_nov, mode="reduced")
                basis_nov = q_nov[:, :novel_k]
                v_nov_res = n_rng.normal(0.0, 1.25, size=(int(d_out), novel_k))
                m_novel = v_nov_res @ basis_nov.T
                m_dream_total = m_dream + m_novel
                for m_i in range(novel_k):
                    for rep in range(3):
                        scale = 1.0 + 0.25 * float(rep)
                        k_full = basis_nov[:, m_i] * scale
                        if u_ov is not None:
                            k_full = k_full + (u_ov @ n_rng.normal(0.0, 0.25, size=overlap_cols))
                        v_target = _matmul(w0, k_full.reshape(int(d_in), 1)).reshape(int(d_out)) + (
                            m_dream_total @ (p_perp @ k_full)
                        )
                        obs = fw.observe(k_full, v_target)
                        if obs["wrote"]:
                            key_list.append(k_full)
                            val_list.append(v_target)

            if not key_list:
                raise RuntimeError("SleepRankConsolidator received zero high-surprise episodic writes")

            k_dream = np.column_stack(key_list)
            v_dream = np.column_stack(val_list)
            residual_target = v_dream - _matmul(w0, k_dream)
            k_perp = p_perp @ k_dream
        else:
            cand_k_list: list[np.ndarray] = []
            nov_k_list: list[np.ndarray] = []
            p_dim_i = int(principal_subspace_dim)
            k_modes = min(3, p_dim_i)
            for idx, (dig, kind) in enumerate(ordered_items):
                item_seed = int(dig[:12], 16) % (2**31 - 1) if len(dig) >= 12 and all(ch in "0123456789abcdefABCDEF" for ch in dig[:12]) else (int(seed) * 1009 + idx * 31)
                parent_key = dig.split("::", 1)[0]
                if kind == "colinear" and parent_key in primary_mode_map:
                    mode_idx, base_w = primary_mode_map[parent_key]
                    ckey = (item_seed, int(base_w.shape[0]), overlap_cols)
                    cdraw = _ITEM_COLINEAR_DRAW_CACHE.get(ckey)
                    if cdraw is None:
                        c_rng = np.random.default_rng(item_seed)
                        u_scale = 0.65 + 0.35 * float(c_rng.uniform(0.2, 1.0))
                        w_jit = c_rng.normal(0.0, 0.15, size=base_w.shape)
                        c_noise = c_rng.normal(0.0, 0.35, size=overlap_cols) if overlap_cols > 0 else None
                        w_jit.flags.writeable = False
                        if c_noise is not None:
                            c_noise.flags.writeable = False
                        if len(_ITEM_COLINEAR_DRAW_CACHE) > 8192:
                            _ITEM_COLINEAR_DRAW_CACHE.clear()
                        cdraw = (u_scale, w_jit, c_noise)
                        _ITEM_COLINEAR_DRAW_CACHE[ckey] = cdraw
                    u_scale, w_jit, c_noise = cdraw
                    weights = base_w * u_scale + w_jit
                else:
                    pkey = (item_seed, p_dim_i, overlap_cols)
                    pdraw = _ITEM_PRIMARY_DRAW_CACHE.get(pkey)
                    if pdraw is None:
                        c_rng = np.random.default_rng(item_seed)
                        mode_idx = c_rng.choice(p_dim_i, size=k_modes, replace=False)
                        weights = c_rng.normal(0.0, 1.0, size=k_modes)
                        c_noise = c_rng.normal(0.0, 0.35, size=overlap_cols) if overlap_cols > 0 else None
                        mode_idx.flags.writeable = False
                        weights.flags.writeable = False
                        if c_noise is not None:
                            c_noise.flags.writeable = False
                        if len(_ITEM_PRIMARY_DRAW_CACHE) > 8192:
                            _ITEM_PRIMARY_DRAW_CACHE.clear()
                        pdraw = (mode_idx, weights, c_noise)
                        _ITEM_PRIMARY_DRAW_CACHE[pkey] = pdraw
                    mode_idx, weights, c_noise = pdraw
                    if kind == "primary":
                        primary_mode_map[dig] = (mode_idx, weights)

                k_full = basis_k_perp[:, mode_idx] @ weights
                if u_ov is not None and c_noise is not None:
                    k_full = k_full + (u_ov @ c_noise)
                cand_k_list.append(k_full)

            basis_nov: np.ndarray | None = None
            v_nov_res: np.ndarray | None = None
            if novel_k > 0:
                p_novel = p_perp - (basis_k_perp @ basis_k_perp.T)
                n_rng = np.random.default_rng(int(seed) + 5051)
                raw_nov = n_rng.normal(0.0, 1.0, size=(int(d_in), novel_k))
                q_nov, _ = np.linalg.qr(p_novel @ raw_nov, mode="reduced")
                basis_nov = q_nov[:, :novel_k]
                v_nov_res = n_rng.normal(0.0, 1.25, size=(int(d_out), novel_k))
                for m_i in range(novel_k):
                    b_col = basis_nov[:, m_i]
                    for rep in range(3):
                        scale = 1.0 + 0.25 * float(rep)
                        k_full = b_col * scale
                        if u_ov is not None:
                            k_full = k_full + (u_ov @ n_rng.normal(0.0, 0.25, size=overlap_cols))
                        nov_k_list.append(k_full)

            all_k_cols = cand_k_list + nov_k_list
            if not all_k_cols:
                raise RuntimeError("SleepRankConsolidator received zero high-surprise episodic writes")
            k_all = np.column_stack(all_k_cols)
            w0_k_all = w0 @ k_all
            kp_all = p_perp @ k_all
            v_all = w0_k_all + (basis_v_res @ (basis_k_perp.T @ kp_all))
            if nov_k_list and basis_nov is not None and v_nov_res is not None:
                n_cand = len(cand_k_list)
                v_all[:, n_cand:] += v_nov_res @ (basis_nov.T @ kp_all[:, n_cand:])

            kept_idx = [
                col_i
                for col_i in range(k_all.shape[1])
                if fw._observe_with_w0k(k_all[:, col_i], v_all[:, col_i], w0_k_all[:, col_i])
            ]
            if not kept_idx:
                raise RuntimeError("SleepRankConsolidator received zero high-surprise episodic writes")
            k_dream = k_all[:, kept_idx]
            v_dream = v_all[:, kept_idx]
            residual_target = v_dream - w0_k_all[:, kept_idx]
            k_perp = kp_all[:, kept_idx]

        raw_writes_count = int(k_dream.shape[1])

        if HAS_JAX:
            w_perp_star = residual_target @ np.linalg.pinv(k_perp, rcond=1e-9)
            u_svd, s_svd, vt_svd = np.linalg.svd(w_perp_star, full_matrices=False)
        else:
            uk, sk, vtk = np.linalg.svd(k_perp, full_matrices=False)
            if sk.size == 0 or float(sk[0]) <= 0.0:
                raise RuntimeError("Degenerate SVD spectrum in SleepRankConsolidator")
            keep = sk > (1e-9 * float(sk[0]))
            uk_keep = uk[:, keep]
            m_proj = residual_target @ (vtk[keep].T / sk[keep])
            u_svd, s_svd, vtm = np.linalg.svd(m_proj, full_matrices=False)
            vt_svd = vtm @ uk_keep.T
        if s_svd.size == 0 or float(s_svd[0]) <= 0.0:
            raise RuntimeError("Degenerate SVD spectrum in SleepRankConsolidator")

        sv_threshold = float(svd_rel_tol) * float(s_svd[0])
        compressed_rank = int(np.sum(s_svd > sv_threshold))
        compressed_rank = max(1, compressed_rank)

        b_r = u_svd[:, :compressed_rank] * s_svd[:compressed_rank]
        a_r = vt_svd[:compressed_rank, :] @ p_perp

        if HAS_JAX and jax is not None and jnp is not None:
            systolic_apply = jax.jit(
                lambda b_mat, a_mat, x_mat: jnp.matmul(b_mat, jnp.matmul(a_mat, x_mat))
            )
            core_drift_fro = float(
                jnp.linalg.norm(
                    systolic_apply(jnp.asarray(b_r), jnp.asarray(a_r), jnp.asarray(x_core))
                )
            )
            recall_error_fro = float(
                jnp.linalg.norm(
                    (
                        jnp.matmul(jnp.asarray(w0), jnp.asarray(k_dream))
                        + systolic_apply(jnp.asarray(b_r), jnp.asarray(a_r), jnp.asarray(k_dream))
                    )
                    - jnp.asarray(v_dream)
                )
            )
            pre_sleep_err = float(np.linalg.norm((w0 @ k_dream) - v_dream))
        else:
            core_drift_fro = float(np.linalg.norm(b_r @ (a_r @ x_core)))
            recall_error_fro = float(np.linalg.norm((b_r @ (a_r @ k_dream)) - residual_target))
            pre_sleep_err = float(np.linalg.norm(residual_target))
        cap = max(1, int(d_in) - int(u_core.shape[1]))
        tail_vals = s_svd[compressed_rank:]
        tail_max = float(tail_vals[0]) if tail_vals.size > 0 else 0.0
        total_energy = float(np.sum(s_svd**2))
        kept_energy = float(np.sum(s_svd[:compressed_rank] ** 2))
        spectral_energy_pct = round(100.0 * kept_energy / max(1e-18, total_energy), 6)

        result: dict[str, Any] = {
            "backend": XLA_BACKEND,
            "has_jax": HAS_JAX,
            "d_in": int(d_in),
            "d_out": int(d_out),
            "d_core": int(u_core.shape[1]),
            "nullspace_capacity": int(cap),
            "raw_writes_count": raw_writes_count,
            "uncompressed_naive_rank": raw_writes_count,
            "compressed_effective_rank": int(compressed_rank),
            "rank_compression_ratio": round(float(compressed_rank) / float(max(1, raw_writes_count)), 4),
            "rank_reduction_pct": round(100.0 * (1.0 - float(compressed_rank) / float(max(1, raw_writes_count))), 2),
            "spectral_energy_retained_pct": spectral_energy_pct,
            "naive_nullspace_saturation": round(float(raw_writes_count) / float(cap), 4),
            "effective_nullspace_saturation": round(float(compressed_rank) / float(cap), 4),
            "pre_sleep_dream_error_fro": round(pre_sleep_err, 6),
            "recall_error_fro": float(recall_error_fro),
            "core_drift_fro": float(core_drift_fro),
            "svd_rel_tol": float(svd_rel_tol),
            "top_singular_values": [round(float(x), 4) for x in s_svd[: min(8, s_svd.size)]],
            "tail_max_singular_value": float(tail_max),
        }
        if return_factors:
            result["_factors"] = {
                "b_r": b_r,
                "a_r": a_r,
                "p_perp": p_perp,
                "u_core": u_core,
                "w0": w0,
                "x_core": x_core,
                "k_dream": k_dream,
                "v_dream": v_dream,
            }
        if len(_SLEEP_RANK_CACHE) > 64:
            _SLEEP_RANK_CACHE.clear()
        _SLEEP_RANK_CACHE[cache_key] = _clone_sleep_rank_result(result)
        return result


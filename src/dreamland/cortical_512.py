"""Project Dreamland v9.0 — Isometric Cortical Expander (d_in=128 -> 512, d_core=12 -> 32).

Lifts the persisted v8.1 d_in=128, d_core=12 SVD Null-Space Hippocampus into
d_in=512, d_core=32 (480 orthogonal null-space modes) via exact block-diagonal
isometric embedding:

    U_core_512 = diag(U_core_128, U_new_384x20),   U_core_512.T @ U_core_512 == I_32
    B_512_hist = [B_128; 0_{384 x r}]
    A_512_hist = [A_128, 0_{r x 384}] @ P_perp_512
    E_512      = [E_128; 0_{384 x 24}]

Guarantees:
  - Exact historical singular-value preservation (< 1e-12)
  - Exact historical waking-query recall invariance (< 1e-12)
  - Orthogonal plasticity in the 364-mode expansion of Im(P_perp_512)
  - ||W_perp_512 @ U_core_512||_F < 1e-11
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload

V81_D_IN = 128
V81_D_CORE = 12
V90_D_IN = 512
V90_D_CORE = 32
V90_NULL_SPACE_CAPACITY = V90_D_IN - V90_D_CORE  # 480
EXT_D_IN = V90_D_IN - V81_D_IN  # 384
EXT_D_CORE = V90_D_CORE - V81_D_CORE  # 20
EXT_NULL_SPACE_CAPACITY = EXT_D_IN - EXT_D_CORE  # 364


def _positive_diag_qr(mat: np.ndarray) -> np.ndarray:
    """Reduced QR with canonical positive R-diagonal signs for determinism."""
    q, r = np.linalg.qr(mat, mode="reduced")
    signs = np.sign(np.diag(r))
    signs[signs == 0.0] = 1.0
    return q * signs


def _deterministic_ext_embedding(text: str, dim: int = EXT_D_IN) -> np.ndarray:
    vec = np.zeros(dim, dtype=np.float64)
    tokens = [tok for tok in text.lower().replace("::", " ").replace("(", " ").replace(")", " ").split() if tok]
    if not tokens:
        tokens = ["empty"]
    grams = list(tokens) + [f"{tokens[i]}::{tokens[i + 1]}" for i in range(len(tokens) - 1)]
    for gram in grams:
        digest = hashlib.sha256(f"cortical512::{gram}".encode("utf-8")).digest()
        for off in range(0, 16, 4):
            idx = int.from_bytes(digest[off : off + 2], "big") % dim
            sign = 1.0 if (digest[off + 2] & 1) == 0 else -1.0
            mag = 0.5 + (digest[off + 3] / 255.0)
            vec[idx] += sign * mag
    norm = float(np.linalg.norm(vec))
    return vec / max(norm, 1e-12)


@dataclass(frozen=True)
class IsometricExpansionResult:
    """Expanded 512-dim cortical matrices and exact invariance audit metrics."""

    u_core_512: np.ndarray
    p_perp_512: np.ndarray
    b_r_512: np.ndarray
    a_r_512: np.ndarray
    lift_e_512: np.ndarray
    contrastive_lift_perp_512: np.ndarray | None
    theorem_keys_512: list[np.ndarray]
    u_new_ext: np.ndarray
    telemetry: dict[str, Any]


class IsometricCorticalExpander:
    """Block-isometric lifter from v8.1 (128, 12) into v9.0 (512, 32) / 480 null-space modes."""

    def __init__(
        self,
        *,
        target_d_in: int = V90_D_IN,
        target_d_core: int = V90_D_CORE,
        seed: int = 20260900,
    ) -> None:
        self.target_d_in = int(target_d_in)
        self.target_d_core = int(target_d_core)
        self.seed = int(seed)
        if self.target_d_in <= V81_D_IN or self.target_d_core <= V81_D_CORE:
            raise ValueError(
                f"Target dims ({self.target_d_in}, {self.target_d_core}) must strictly exceed "
                f"v8.1 baseline ({V81_D_IN}, {V81_D_CORE})"
            )

    def build_ext_core_basis(self, ext_d_in: int, ext_d_core: int) -> np.ndarray:
        """Deterministically construct orthonormal U_new in R^{ext_d_in x ext_d_core}."""
        rng = np.random.default_rng(self.seed)
        raw = rng.standard_normal((int(ext_d_in), int(ext_d_core)))
        return _positive_diag_qr(raw)

    def lift_from_v81(
        self,
        *,
        u_core_128: np.ndarray,
        b_r_128: np.ndarray,
        a_r_128: np.ndarray,
        lift_e_128: np.ndarray | None = None,
        contrastive_lift_perp_128: np.ndarray | None = None,
        theorem_keys_128: Sequence[np.ndarray] | None = None,
        novel_concept_blobs: Sequence[str] = (),
        min_post_rank: int = 60,
    ) -> IsometricExpansionResult:
        """Lift (128, 12) core and factors into (target_d_in, target_d_core) isometrically."""
        u128 = np.asarray(u_core_128, dtype=np.float64)
        b128 = np.asarray(b_r_128, dtype=np.float64)
        a128 = np.asarray(a_r_128, dtype=np.float64)

        d_in_old, d_core_old = u128.shape
        if d_in_old != V81_D_IN or d_core_old != V81_D_CORE:
            raise ValueError(
                f"Expected v8.1 U_core shape ({V81_D_IN}, {V81_D_CORE}), got {u128.shape}"
            )
        if b128.ndim != 2 or a128.ndim != 2:
            raise ValueError("b_r_128 and a_r_128 must be 2D matrices")
        if b128.shape[0] != d_in_old or a128.shape[1] != d_in_old or b128.shape[1] != a128.shape[0]:
            raise ValueError(
                f"Factor shape mismatch: b_r={b128.shape}, a_r={a128.shape} for d_in={d_in_old}"
            )

        # Preserve orthonormal U_core_128 verbatim if already orthonormal within 1e-11
        ortho_old = float(np.linalg.norm((u128.T @ u128) - np.eye(d_core_old), ord="fro"))
        if ortho_old >= 1e-11:
            u128 = _positive_diag_qr(u128)

        ext_in = self.target_d_in - d_in_old
        ext_core = self.target_d_core - d_core_old
        u_new = self.build_ext_core_basis(ext_in, ext_core)

        # Exact block-diagonal isometric core U_core_512 = diag(U_core_128, U_new_384x20)
        u_512 = np.zeros((self.target_d_in, self.target_d_core), dtype=np.float64)
        u_512[:d_in_old, :d_core_old] = u128
        u_512[d_in_old:, d_core_old:] = u_new
        p_perp_512 = np.eye(self.target_d_in, dtype=np.float64) - (u_512 @ u_512.T)

        ortho_err_512 = float(np.linalg.norm((u_512.T @ u_512) - np.eye(self.target_d_core), ord="fro"))

        r_hist = int(b128.shape[1])
        b_hist = np.zeros((self.target_d_in, r_hist), dtype=np.float64)
        b_hist[:d_in_old, :] = b128
        a_hist_raw = np.zeros((r_hist, self.target_d_in), dtype=np.float64)
        a_hist_raw[:, :d_in_old] = a128
        a_hist = a_hist_raw @ p_perp_512

        # Historical singular-value invariance check via fast QR-SVD
        def _fast_svd_vals(b_mat: np.ndarray, a_mat: np.ndarray) -> np.ndarray:
            if b_mat.shape[1] == 0:
                return np.zeros(0, dtype=np.float64)
            _, rb = np.linalg.qr(b_mat, mode="reduced")
            _, ra = np.linalg.qr(a_mat.T, mode="reduced")
            return np.linalg.svd(rb @ ra.T, compute_uv=False)

        sv_128 = _fast_svd_vals(b128, a128)
        sv_512_hist = _fast_svd_vals(b_hist, a_hist)
        max_sv_diff = (
            float(np.max(np.abs(sv_128 - sv_512_hist)))
            if sv_128.size == sv_512_hist.size and sv_128.size > 0
            else 0.0
        )

        # Lift structural feature projection E_128 -> E_512 = [E_128; 0_{384 x 24}]
        if lift_e_128 is not None:
            e128 = np.asarray(lift_e_128, dtype=np.float64)
            e_512 = np.zeros((self.target_d_in, e128.shape[1]), dtype=np.float64)
            e_512[:d_in_old, :] = e128
        else:
            e128 = np.zeros((d_in_old, 24), dtype=np.float64)
            e_512 = np.zeros((self.target_d_in, 24), dtype=np.float64)

        c_512: np.ndarray | None = None
        if contrastive_lift_perp_128 is not None:
            c128 = np.asarray(contrastive_lift_perp_128, dtype=np.float64)
            c_raw = np.zeros((self.target_d_in, c128.shape[1]), dtype=np.float64)
            c_raw[:d_in_old, :] = c128
            c_512 = p_perp_512 @ c_raw

        # Lift historical theorem null-space keys verbatim into upper 128 coordinates
        lifted_keys: list[np.ndarray] = []
        for k128 in (theorem_keys_128 or ()):
            k_arr = np.asarray(k128, dtype=np.float64).ravel()
            k_full = np.zeros(self.target_d_in, dtype=np.float64)
            k_full[: min(d_in_old, k_arr.size)] = k_arr[: min(d_in_old, k_arr.size)]
            lifted_keys.append(k_full)

        # Historical query recall invariance check across 16 deterministic unit probes
        rng_q = np.random.default_rng(self.seed + 7)
        q_probes_128 = rng_q.normal(0.0, 1.0, size=(d_in_old, 16))
        q_probes_128 /= np.linalg.norm(q_probes_128, axis=0, keepdims=True) + 1e-12
        q_probes_512 = np.zeros((self.target_d_in, 16), dtype=np.float64)
        q_probes_512[:d_in_old, :] = q_probes_128
        recall_128 = b128 @ (a128 @ q_probes_128)
        recall_512_hist = (b_hist @ (a_hist @ q_probes_512))[:d_in_old, :]
        max_recall_diff = float(np.max(np.abs(recall_128 - recall_512_hist)))

        # Embed novel v9.0 cortical modes strictly inside the orthogonal 364-mode extension subspace
        p_ext = np.eye(ext_in, dtype=np.float64) - (u_new @ u_new.T)
        novel_count_target = max(0, max(len(novel_concept_blobs), max(0, int(min_post_rank) - r_hist)))
        b_out = b_hist
        a_out = a_hist
        new_modes_added = 0
        if novel_count_target > 0:
            blobs = list(novel_concept_blobs)
            while len(blobs) < novel_count_target:
                blobs.append(f"dreamland_v90_orthogonal_mode_{len(blobs)}")
            raw_ext_keys = np.column_stack([p_ext @ _deterministic_ext_embedding(b, ext_in) for b in blobs])
            raw_ext_vals = np.column_stack([p_ext @ _deterministic_ext_embedding(f"val::{b}", ext_in) for b in blobs])
            q_ext_k = _positive_diag_qr(raw_ext_keys)
            q_ext_v = _positive_diag_qr(raw_ext_vals)
            m_new = q_ext_k.shape[1]
            scale_base = float(np.median(sv_128)) if sv_128.size > 0 else 1.0
            scales = np.array([scale_base * (0.98 ** i) for i in range(m_new)], dtype=np.float64)

            b_new = np.zeros((self.target_d_in, m_new), dtype=np.float64)
            b_new[d_in_old:, :] = q_ext_v * scales
            a_new = np.zeros((m_new, self.target_d_in), dtype=np.float64)
            a_new[:, d_in_old:] = q_ext_k.T
            a_new = a_new @ p_perp_512

            b_out = np.hstack([b_hist, b_new])
            a_out = np.vstack([a_hist, a_new])
            new_modes_added = m_new

        # Verify historical recall remains invariant EVEN AFTER adding new 384-dim cortical modes
        recall_512_full = (b_out @ (a_out @ q_probes_512))[:d_in_old, :]
        max_recall_diff_post_add = float(np.max(np.abs(recall_128 - recall_512_full)))

        # Compute exact Frobenius drift ||W_perp_512 @ U_core_512||_F via O(r * d * d_core) factor product
        au_prod = a_out @ u_512
        core_drift_fro = float(np.linalg.norm(b_out @ au_prod, ord="fro"))
        # Null-space projector rank (trace of idempotent P_perp_512)
        null_space_capacity = int(round(float(np.trace(p_perp_512))))

        # Effective rank over consolidated 512-dim factors
        sv_full = _fast_svd_vals(b_out, a_out)
        eff_rank = int(np.sum(sv_full > 1e-9))

        telemetry: dict[str, Any] = {
            "d_in_before": d_in_old,
            "d_core_before": d_core_old,
            "d_in": self.target_d_in,
            "d_core": self.target_d_core,
            "ext_d_in": ext_in,
            "ext_d_core": ext_core,
            "null_space_modes_capacity": null_space_capacity,
            "u_core_orthonormality_err_fro": float(f"{ortho_err_512:.3e}"),
            "historical_rank": r_hist,
            "new_cortical_modes_added": new_modes_added,
            "effective_svd_rank": eff_rank,
            "max_historical_sv_diff": float(f"{max_sv_diff:.3e}"),
            "historical_recall_max_abs_diff": float(f"{max(max_recall_diff, max_recall_diff_post_add):.3e}"),
            "isometric_embedding_drift_fro": float(f"{core_drift_fro:.3e}"),
            "isometric_invariance_verified": bool(
                ortho_err_512 < 1e-11
                and max_sv_diff < 1e-11
                and max(max_recall_diff, max_recall_diff_post_add) < 1e-11
                and core_drift_fro < 1e-11
                and null_space_capacity == self.target_d_in - self.target_d_core
            ),
            "expansion_seed": self.seed,
        }
        assert_no_nan_or_inf(telemetry)
        scrub_payload(telemetry)
        return IsometricExpansionResult(
            u_core_512=u_512,
            p_perp_512=p_perp_512,
            b_r_512=b_out,
            a_r_512=a_out,
            lift_e_512=e_512,
            contrastive_lift_perp_512=c_512,
            theorem_keys_512=lifted_keys,
            u_new_ext=u_new,
            telemetry=telemetry,
        )


__all__ = [
    "EXT_D_CORE",
    "EXT_D_IN",
    "EXT_NULL_SPACE_CAPACITY",
    "IsometricCorticalExpander",
    "IsometricExpansionResult",
    "V81_D_CORE",
    "V81_D_IN",
    "V90_D_CORE",
    "V90_D_IN",
    "V90_NULL_SPACE_CAPACITY",
]

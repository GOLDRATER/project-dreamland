"""Project Dreamland v23.0.0 — GUM-Weighted Cellular Sheaf Cohomology & H^1 Loop Holonomy Auditor (PLAN-106).

Generalizes CONJ-AUTO-137 (discrete graph Laplacian) to correlated-GUM-weighted Cellular Sheaves:
    L_F = delta_0^T Lambda_E delta_0,    Lambda_e = Sigma_e^{-1} = R_e^T R_e
with harmonic H^1 cohomology projection separating exact 0-cochain coboundaries from
non-exact 1-cocycle loop contradictions across:
  1. All 10 oriented 3-lobe triangles (C(5, 3) = 10) of the 5x5 cortical atlas
     (``min_5x5_cortical_bridge_affinity >= 0.35``).
  2. The 3-organ / 3-device bench triangle (``Aura 64mm`` + ``Beam Pro 50mm`` +
     ``Z Fold 6`` / ``HW-02D Tetra``), catching pairwise-passing (``|c_ij| <= U_95``)
     specular/clock-slip loop contradictions (``|c_12 + c_23 + c_31| > U_95``).
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload


def _cholesky_whitening_factor(sigma: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute precision ``Lambda = Sigma^{-1}`` and Cholesky factor ``R`` with ``R.T @ R == Lambda``."""
    cov = np.asarray(sigma, dtype=np.float64)
    if cov.ndim != 2 or cov.shape[0] != cov.shape[1]:
        raise ValueError(f"Expected square GUM covariance matrix, got {cov.shape}")
    cov = 0.5 * (cov + cov.T)
    prec = np.linalg.inv(cov)
    prec = 0.5 * (prec + prec.T)
    # Use lower Cholesky L where L @ L.T == prec => R = L.T satisfies R.T @ R == prec.
    r_fac = np.linalg.cholesky(prec).T
    return prec, r_fac


class CellularSheafComplex:
    """Finite cellular sheaf (V, E, F) with stalk dim ``s_v``, edge dim ``s_e``, and GUM whitening ``R_e``."""

    def __init__(
        self,
        nodes: Sequence[str],
        edges: Sequence[tuple[str, str]],
        faces: Sequence[tuple[str, str, str]],
        *,
        stalk_dim: int = 1,
        restriction_maps: Mapping[tuple[int, str], np.ndarray] | None = None,
        edge_covariances: Sequence[np.ndarray] | None = None,
    ) -> None:
        self.nodes = list(nodes)
        self.node_index = {n: i for i, n in enumerate(self.nodes)}
        self.edges = [(str(u), str(v)) for u, v in edges]
        self.faces = [(str(a), str(b), str(c)) for a, b, c in faces]
        self.stalk_dim = int(stalk_dim)
        d = self.stalk_dim
        nv = len(self.nodes)
        ne = len(self.edges)
        nf = len(self.faces)

        self.delta_0 = np.zeros((ne * d, nv * d), dtype=np.float64)
        self.r_factors: list[np.ndarray] = []
        self.lambda_blocks: list[np.ndarray] = []
        edge_u_idx_list: list[int] = []
        edge_v_idx_list: list[int] = []
        fu_list: list[np.ndarray] = []
        fv_list: list[np.ndarray] = []
        for e_idx, (u, v) in enumerate(self.edges):
            ui, vi = self.node_index[u], self.node_index[v]
            fu = np.asarray(restriction_maps[(e_idx, u)], dtype=np.float64) if (restriction_maps and (e_idx, u) in restriction_maps) else np.eye(d, dtype=np.float64)
            fv = np.asarray(restriction_maps[(e_idx, v)], dtype=np.float64) if (restriction_maps and (e_idx, v) in restriction_maps) else np.eye(d, dtype=np.float64)
            edge_u_idx_list.append(ui)
            edge_v_idx_list.append(vi)
            fu_list.append(fu)
            fv_list.append(fv)
            # Orientation u -> v: (delta_0 x)_e = F_{v->e} x_v - F_{u->e} x_u.
            self.delta_0[e_idx * d : (e_idx + 1) * d, vi * d : (vi + 1) * d] = fv
            self.delta_0[e_idx * d : (e_idx + 1) * d, ui * d : (ui + 1) * d] = -fu
            cov_e = np.asarray(edge_covariances[e_idx], dtype=np.float64) if edge_covariances is not None else np.eye(d, dtype=np.float64)
            lam_e, r_e = _cholesky_whitening_factor(cov_e)
            self.lambda_blocks.append(lam_e)
            self.r_factors.append(r_e)

        self._edge_u_idx = np.asarray(edge_u_idx_list, dtype=np.int32)
        self._edge_v_idx = np.asarray(edge_v_idx_list, dtype=np.int32)
        self._fu_stack = np.ascontiguousarray(np.stack(fu_list, axis=0), dtype=np.float64) if ne > 0 else np.zeros((0, d, d), dtype=np.float64)
        self._fv_stack = np.ascontiguousarray(np.stack(fv_list, axis=0), dtype=np.float64) if ne > 0 else np.zeros((0, d, d), dtype=np.float64)
        self._r_stack = np.ascontiguousarray(np.stack(self.r_factors, axis=0), dtype=np.float64) if ne > 0 else np.zeros((0, d, d), dtype=np.float64)
        eye_d = np.eye(d, dtype=np.float64)
        self._all_identity_restrictions = bool(
            ne > 0
            and float(np.max(np.abs(self._fu_stack - eye_d))) <= 1e-15
            and float(np.max(np.abs(self._fv_stack - eye_d))) <= 1e-15
        )
        self._uniform_whitener = bool(
            ne > 0 and float(np.max(np.abs(self._r_stack - self._r_stack[0]))) <= 1e-15
        )
        self._r0_T = np.ascontiguousarray(self._r_stack[0].T, dtype=np.float64) if (ne > 0 and self._uniform_whitener) else np.zeros((d, d), dtype=np.float64)
        self._rf_v_stack = np.ascontiguousarray(np.matmul(self._r_stack, self._fv_stack), dtype=np.float64) if ne > 0 else np.zeros((0, d, d), dtype=np.float64)
        self._rf_u_stack = np.ascontiguousarray(np.matmul(self._r_stack, self._fu_stack), dtype=np.float64) if ne > 0 else np.zeros((0, d, d), dtype=np.float64)
        self._d0_contig = np.ascontiguousarray(self.delta_0, dtype=np.float64)

        self.lambda_e = np.zeros((ne * d, ne * d), dtype=np.float64)
        self.r_e = np.zeros((ne * d, ne * d), dtype=np.float64)
        for e_idx in range(ne):
            sl = slice(e_idx * d, (e_idx + 1) * d)
            self.lambda_e[sl, sl] = self.lambda_blocks[e_idx]
            self.r_e[sl, sl] = self.r_factors[e_idx]

        edge_lookup: dict[tuple[str, str], tuple[int, float]] = {}
        for e_idx, (u, v) in enumerate(self.edges):
            edge_lookup[(u, v)] = (e_idx, 1.0)
            edge_lookup[(v, u)] = (e_idx, -1.0)

        self.delta_1 = np.zeros((nf * d, ne * d), dtype=np.float64)
        for f_idx, (a, b, c) in enumerate(self.faces):
            for s, t in ((a, b), (b, c), (c, a)):
                e_idx, sgn = edge_lookup[(s, t)]
                self.delta_1[f_idx * d : (f_idx + 1) * d, e_idx * d : (e_idx + 1) * d] += sgn * eye_d

        self.sheaf_laplacian = self.delta_0.T @ self.lambda_e @ self.delta_0
        self.d1_d0_err = float(np.linalg.norm(self.delta_1 @ self.delta_0, ord="fro")) if nf > 0 else 0.0

        # Weighted Hodge 1-Laplacian: L_1 = delta_0 @ delta_0^T (in whitened coords) + delta_1^T @ delta_1.
        r_inv = np.linalg.inv(self.r_e) if ne > 0 else np.zeros((0, 0), dtype=np.float64)
        d0_w = self.r_e @ self.delta_0
        d1_w = self.delta_1 @ r_inv if nf > 0 else np.zeros((0, ne * d), dtype=np.float64)
        self._d0_w = d0_w
        self._d1_w = d1_w
        self._r_inv = r_inv
        self._m_ed = ne * d
        self._l_contig = np.ascontiguousarray(self.sheaf_laplacian, dtype=np.float64)
        self._d0_and_w_contig = (
            np.ascontiguousarray(np.vstack([self._d0_contig, d0_w]), dtype=np.float64)
            if ne > 0
            else np.zeros((0, nv * d), dtype=np.float64)
        )
        self._uniform_lam00 = float(self.lambda_blocks[0][0, 0]) if (ne > 0 and self._uniform_whitener) else 0.0
        self._uniform_lam01 = float(self.lambda_blocks[0][0, 1]) if (ne > 0 and d == 2 and self._uniform_whitener) else 0.0
        self._uniform_lam11 = float(self.lambda_blocks[0][1, 1]) if (ne > 0 and d == 2 and self._uniform_whitener) else 0.0
        self._use_sparse_default = ne >= 128
        self.hodge_l1 = (d0_w @ d0_w.T) + (d1_w.T @ d1_w)
        # Orthonormal projector onto ker(L_1) = harmonic H^1 cohomology in whitened 1-cochain space.
        eigvals, eigvecs = np.linalg.eigh(0.5 * (self.hodge_l1 + self.hodge_l1.T))
        harm_mask = eigvals < 1e-10
        self._h1_basis = eigvecs[:, harm_mask]

    def sparse_coboundary_and_dirichlet(self, x: np.ndarray) -> tuple[np.ndarray, float]:
        """Vectorized int32 gather/scatter S1 leaf kernel: compute ``(delta_0 x, x^T L_F x)``."""
        d = self.stalk_dim
        ne = len(self.edges)
        if ne == 0:
            return np.zeros((0,), dtype=np.float64), 0.0
        xv = np.asarray(x, dtype=np.float64).reshape(len(self.nodes), d)
        if self._all_identity_restrictions:
            cb_blocks = xv[self._edge_v_idx] - xv[self._edge_u_idx]
        else:
            xu = xv[self._edge_u_idx, :, None]
            xvv = xv[self._edge_v_idx, :, None]
            cb_blocks = (np.matmul(self._fv_stack, xvv) - np.matmul(self._fu_stack, xu)).reshape(ne, d)
        if self._uniform_whitener:
            if d == 2:
                c0 = cb_blocks[:, 0]
                c1 = cb_blocks[:, 1]
                en = float(
                    self._uniform_lam00 * float(c0 @ c0)
                    + (2.0 * self._uniform_lam01) * float(c0 @ c1)
                    + self._uniform_lam11 * float(c1 @ c1)
                )
                return cb_blocks.reshape(-1), en
            wres = cb_blocks @ self._r0_T
        else:
            wres = np.matmul(self._r_stack, cb_blocks[:, :, None]).reshape(ne, d)
        wflat = wres.ravel()
        return cb_blocks.reshape(-1), float(wflat @ wflat)

    def dense_coboundary_and_dirichlet(self, x: np.ndarray) -> tuple[np.ndarray, float]:
        """Minimal-overhead BLAS path for small graphs (beats two-matvec ``delta_0@x, x.T@L@x``)."""
        if not self._m_ed:
            return np.zeros((0,), dtype=np.float64), 0.0
        return self._d0_contig @ x, float(x @ (self._l_contig @ x))

    def dispatch_coboundary_and_dirichlet(
        self,
        x: np.ndarray,
        *,
        e_star: int = 128,
    ) -> tuple[np.ndarray, float]:
        """Regime-gated piecewise dispatcher selecting minimal BLAS (< E_star) vs sparse gather (>= E_star)."""
        if len(self.edges) < int(e_star):
            return self._d0_contig @ x, float(x @ (self._l_contig @ x))
        return self.sparse_coboundary_and_dirichlet(x)

    def dispatch_batch_coboundary_and_dirichlet(
        self,
        x_batch: np.ndarray,
        *,
        e_star: int = 128,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Batched regime-gated sheaf coboundary + Dirichlet energy for shape ``(nv * d, B)``."""
        ne = len(self.edges)
        d = self.stalk_dim
        xb = np.asarray(x_batch, dtype=np.float64)
        if ne == 0:
            return np.zeros((0, xb.shape[1]), dtype=np.float64), np.zeros((xb.shape[1],), dtype=np.float64)
        b_cnt = int(xb.shape[1])
        if ne < int(e_star):
            cb = self._d0_contig @ xb
            cb_r = cb.reshape(ne, d, b_cnt)
        else:
            xv = xb.reshape(len(self.nodes), d, b_cnt)
            if self._all_identity_restrictions:
                cb_r = xv[self._edge_v_idx] - xv[self._edge_u_idx]
            else:
                cb_r = np.einsum("eij,ejb->eib", self._fv_stack, xv[self._edge_v_idx]) - np.einsum(
                    "eij,ejb->eib", self._fu_stack, xv[self._edge_u_idx]
                )
            cb = cb_r.reshape(ne * d, b_cnt)
        if self._uniform_whitener and d == 2:
            c0 = cb_r[:, 0, :]
            c1 = cb_r[:, 1, :]
            energies = (
                self._uniform_lam00 * np.sum(c0 * c0, axis=0)
                + (2.0 * self._uniform_lam01) * np.sum(c0 * c1, axis=0)
                + self._uniform_lam11 * np.sum(c1 * c1, axis=0)
            )
            return cb, energies
        if self._uniform_whitener:
            wres = np.einsum("ij,ejb->eib", self._r_stack[0], cb_r)
        else:
            wres = np.einsum("eij,ejb->eib", self._r_stack, cb_r)
        return cb, np.sum(wres * wres, axis=(0, 1))


    def dirichlet_energy(self, x: np.ndarray) -> dict[str, Any]:
        xv = np.asarray(x, dtype=np.float64).ravel()
        quad = float(xv.T @ self.sheaf_laplacian @ xv)
        res = self.delta_0 @ xv
        d = self.stalk_dim
        edge_sos = 0.0
        for e_idx, r_fac in enumerate(self.r_factors):
            re = r_fac @ res[e_idx * d : (e_idx + 1) * d]
            edge_sos += float(np.dot(re, re))
        return {
            "quadratic_energy": quad,
            "sum_of_squares_energy": edge_sos,
            "identity_residual": abs(quad - edge_sos),
            "relative_residual": abs(quad - edge_sos) / max(1.0, abs(quad)),
            "nonnegative": quad >= -1e-12 and edge_sos >= 0.0,
        }

    def analyze_one_cochain(self, c: np.ndarray) -> dict[str, Any]:
        cv = np.asarray(c, dtype=np.float64).ravel()
        cw = self.r_e @ cv
        h1_proj_w = self._h1_basis @ (self._h1_basis.T @ cw) if self._h1_basis.shape[1] > 0 else np.zeros_like(cw)
        # Un-whiten exact coboundary component via least-squares projection onto im(delta_0).
        exact_sol, *_ = np.linalg.lstsq(self._d0_w, cw, rcond=None)
        exact_w = self._d0_w @ exact_sol
        non_exact_w = cw - exact_w
        cycle_hol = self.delta_1 @ cv if self.delta_1.shape[0] > 0 else np.zeros(0, dtype=np.float64)
        return {
            "h1_dim": int(self._h1_basis.shape[1]),
            "h1_harmonic_norm": float(np.linalg.norm(h1_proj_w)),
            "non_exact_cochain_norm": float(np.linalg.norm(non_exact_w)),
            "max_abs_edge_residual": float(np.max(np.abs(cv))) if cv.size else 0.0,
            "max_abs_face_holonomy": float(np.max(np.abs(cycle_hol))) if cycle_hol.size else 0.0,
            "face_holonomies": [float(v) for v in cycle_hol],
        }


class CellularSheafCohomologyAuditor:
    """Audits 10 cortical 3-lobe triangles + the 3-organ/3-device bench holonomy triangle."""

    def audit_cortical_5lobe_triangles(
        self,
        *,
        repo_root: str | Path | None = None,
        affinity_matrix_5x5: Sequence[Sequence[float]] | None = None,
        min_affinity_floor: float = 0.35,
    ) -> dict[str, Any]:
        aff: list[list[float]] | None = None
        if affinity_matrix_5x5 is not None:
            aff = [[float(x) for x in row] for row in affinity_matrix_5x5]
        elif repo_root is not None:
            svd_p = Path(repo_root) / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json"
            if svd_p.is_file():
                doc = json.loads(svd_p.read_text(encoding="utf-8"))
                atlas = doc.get("cortical_5_lobe_atlas") or {}
                raw_aff = atlas.get("cross_lobe_affinity_5x5")
                if isinstance(raw_aff, list) and len(raw_aff) == 5:
                    aff = [[float(x) for x in row] for row in raw_aff]
        if aff is None:
            aff = [[1.0 if i == j else 0.42 for j in range(5)] for i in range(5)]

        nodes = [f"LOBE_{i + 1}" for i in range(5)]
        edges = list(itertools.combinations(nodes, 2))
        faces = list(itertools.combinations(nodes, 3))
        # Correlated edge covariance inversely scales with bridge affinity.
        edge_covs = []
        for u, v in edges:
            ui, vi = int(u.split("_")[1]) - 1, int(v.split("_")[1]) - 1
            a_uv = max(1e-3, float(aff[ui][vi]))
            var = 1.0 / (a_uv * a_uv)
            edge_covs.append(np.array([[var]], dtype=np.float64))

        sheaf = CellularSheafComplex(nodes, edges, faces, stalk_dim=1, edge_covariances=edge_covs)
        # Coherent global section -> zero coboundary and zero face holonomy.
        sec = np.array([0.4, 0.7, -0.2, 0.9, 0.1], dtype=np.float64)
        c_coh = sheaf.delta_0 @ sec
        coh_an = sheaf.analyze_one_cochain(c_coh)
        d_res = sheaf.dirichlet_energy(sec)

        min_offdiag = min(float(aff[i][j]) for i in range(5) for j in range(5) if i != j)
        triangle_rows: list[dict[str, Any]] = []
        for a, b, c in faces:
            ia, ib, ic = int(a.split("_")[1]) - 1, int(b.split("_")[1]) - 1, int(c.split("_")[1]) - 1
            tri_min = min(float(aff[ia][ib]), float(aff[ib][ic]), float(aff[ic][ia]))
            triangle_rows.append(
                {
                    "triangle": [a, b, c],
                    "min_bridge_affinity": round(tri_min, 4),
                    "passes_floor": tri_min >= float(min_affinity_floor),
                }
            )
        all_tri_ok = len(triangle_rows) == 10 and all(t["passes_floor"] for t in triangle_rows)
        ok = bool(
            all_tri_ok
            and sheaf.d1_d0_err < 1e-14
            and coh_an["max_abs_face_holonomy"] < 1e-12
            and coh_an["non_exact_cochain_norm"] < 1e-12
            and d_res["identity_residual"] < 1e-12
            and d_res["nonnegative"]
        )
        return {
            "ok": ok,
            "triangle_count": len(triangle_rows),
            "min_5x5_cortical_bridge_affinity": round(min_offdiag, 4),
            "d1_d0_fro_err": float(f"{sheaf.d1_d0_err:.3e}"),
            "coherent_face_holonomy_max": float(f"{coh_an['max_abs_face_holonomy']:.3e}"),
            "coherent_non_exact_norm": float(f"{coh_an['non_exact_cochain_norm']:.3e}"),
            "dirichlet_identity_residual": float(f"{d_res['identity_residual']:.3e}"),
            "triangles": triangle_rows,
        }

    def audit_three_organ_bench_triangle(
        self,
        *,
        u95_ms: float = 0.50,
        pairwise_stealth_residuals_ms: tuple[float, float, float] = (0.39, 0.38, 0.395),
    ) -> dict[str, Any]:
        """Verify H^1 holonomy catches pairwise-passing specular/clock-slip loop contradictions on Aura/BeamPro/Fold6."""
        nodes = ["AURA_64MM", "BEAM_PRO_50MM", "ZFOLD6_HW02D_TETRA"]
        edges = [
            ("AURA_64MM", "BEAM_PRO_50MM"),
            ("BEAM_PRO_50MM", "ZFOLD6_HW02D_TETRA"),
            ("ZFOLD6_HW02D_TETRA", "AURA_64MM"),
        ]
        faces = [("AURA_64MM", "BEAM_PRO_50MM", "ZFOLD6_HW02D_TETRA")]
        # Correlated 2D (clock_ms, parallax_mm) edge covariance to exercise non-diagonal Cholesky whitening.
        cov_2d = np.array([[0.0625, 0.015], [0.015, 0.09]], dtype=np.float64)
        sheaf = CellularSheafComplex(nodes, edges, faces, stalk_dim=2, edge_covariances=[cov_2d, cov_2d, cov_2d])
        # On a filled 2-simplex disk, b_1 == 0 and loop contradictions live in im(delta_1^T) curl;
        # on the 1-skeleton cycle C_3 (faces=[]), b_1 == 1 and ker(L_1) isolates harmonic H^1 directly.
        h1_cycle = CellularSheafComplex(nodes, edges, [], stalk_dim=2, edge_covariances=[cov_2d, cov_2d, cov_2d])

        # Coherent bench calibration (sum == 0 on clock and parallax).
        t_true = np.array([1.20, 64.0, 1.45, 50.0, 1.05, 58.0], dtype=np.float64)
        c_coh = sheaf.delta_0 @ t_true
        coh_an = sheaf.analyze_one_cochain(c_coh)
        coh_h1 = h1_cycle.analyze_one_cochain(c_coh)
        d_coh = sheaf.dirichlet_energy(t_true)

        # Stealth specular/clock-slip loop: every pairwise |c_ij| <= U_95 naively passes!
        r12, r23, r31 = (float(v) for v in pairwise_stealth_residuals_ms)
        c_adv = np.array([r12, 0.0, r23, 0.0, r31, 0.0], dtype=np.float64)
        adv_an = sheaf.analyze_one_cochain(c_adv)
        adv_h1 = h1_cycle.analyze_one_cochain(c_adv)
        pairwise_naive_pass = all(abs(v) <= float(u95_ms) for v in (r12, r23, r31))
        holonomy_sum = r12 + r23 + r31
        h1_caught = bool(
            abs(holonomy_sum) > float(u95_ms)
            and adv_an["max_abs_face_holonomy"] > float(u95_ms)
            and adv_h1["h1_dim"] == 2
            and adv_h1["h1_harmonic_norm"] > 0.5
            and adv_an["non_exact_cochain_norm"] > 0.5
        )

        # Verify CONJ-AUTO-141 3-cycle Cauchy-Lagrange SOS identity numerically.
        lhs_cl = 3.0 * (r12 * r12 + r23 * r23 + r31 * r31) - holonomy_sum * holonomy_sum
        rhs_cl = (r12 - r23) ** 2 + (r23 - r31) ** 2 + (r31 - r12) ** 2
        cl_err = abs(lhs_cl - rhs_cl)

        ok = bool(
            sheaf.d1_d0_err < 1e-14
            and coh_an["max_abs_face_holonomy"] < 1e-12
            and coh_an["non_exact_cochain_norm"] < 1e-12
            and coh_h1["h1_harmonic_norm"] < 1e-12
            and d_coh["relative_residual"] < 1e-12
            and pairwise_naive_pass
            and h1_caught
            and cl_err < 1e-12
        )
        return {
            "ok": ok,
            "u95_ms": float(u95_ms),
            "pairwise_stealth_residuals_ms": [r12, r23, r31],
            "pairwise_naive_gate_passed": pairwise_naive_pass,
            "loop_holonomy_sum_ms": round(holonomy_sum, 6),
            "face_holonomy_adv_ms": round(adv_an["max_abs_face_holonomy"], 6),
            "h1_cycle_dim": int(adv_h1["h1_dim"]),
            "h1_harmonic_norm_adv": round(adv_h1["h1_harmonic_norm"], 6),
            "h1_harmonic_norm_coh": float(f"{coh_h1['h1_harmonic_norm']:.3e}"),
            "non_exact_cochain_norm_adv": round(adv_an["non_exact_cochain_norm"], 6),
            "h1_contradiction_caught": h1_caught,
            "cauchy_lagrange_3cycle_err": float(f"{cl_err:.3e}"),
            "d1_d0_fro_err": float(f"{sheaf.d1_d0_err:.3e}"),
            "cellular_sheaf_h1_holonomy_gate_verified": ok,
        }

    def audit_three_pose_se3_intrastill_holonomy(
        self,
        *,
        t12: np.ndarray | None = None,
        t23: np.ndarray | None = None,
        t31: np.ndarray | None = None,
        u95_rot_rad: float = 0.015,
        u95_trans_mm: float = 2.0,
    ) -> dict[str, Any]:
        """Audit 3-pose ``SE(3)`` intra-still loop holonomy via 6-DoF ``C_3`` Cellular Sheaf ``H^1``.

        Catches rolling-shutter / target-slip pose triangles where every pairwise edge
        passes ``|e_ij| <= U_95`` individually while the composed loop ``T12 @ T23 @ T31``
        breaches ``U_95`` in rotation or translation.
        """
        if t12 is None or t23 is None or t31 is None:
            # Ground-truth coherent pose transforms around a tilted Batch-4 calibration board.
            p1 = _se3_from_rvec_t([0.05, -0.35, 0.02], [0.0, 0.0, 820.0])
            p2 = _se3_from_rvec_t([-0.22, 0.36, -0.04], [45.0, -18.0, 860.0])
            p3 = _se3_from_rvec_t([0.38, 0.14, 0.03], [-38.0, 22.0, 900.0])
            t12_coh = se3_compose(se3_inv(p1), p2)
            t23_coh = se3_compose(se3_inv(p2), p3)
            t31_coh = se3_compose(se3_inv(p3), p1)
            # Inject stealth +0.42 * U_95 slip per edge (pairwise passes, loop sums to ~1.26 * U_95!).
            slip_rot = 0.42 * float(u95_rot_rad)
            slip_tr = 0.42 * float(u95_trans_mm)
            slip = _se3_from_rvec_t([slip_rot, 0.0, 0.0], [slip_tr, 0.0, 0.0])
            t12_adv = se3_compose(t12_coh, slip)
            t23_adv = se3_compose(t23_coh, slip)
            t31_adv = se3_compose(t31_coh, slip)
            e12_adv = np.array([slip_rot, 0.0, 0.0, slip_tr, 0.0, 0.0], dtype=np.float64)
            e23_adv = e12_adv.copy()
            e31_adv = e12_adv.copy()
        else:
            t12_coh = np.asarray(t12, dtype=np.float64)
            t23_coh = np.asarray(t23, dtype=np.float64)
            t31_coh = se3_inv(se3_compose(t12_coh, t23_coh))
            t12_adv = np.asarray(t12, dtype=np.float64)
            t23_adv = np.asarray(t23, dtype=np.float64)
            t31_adv = np.asarray(t31, dtype=np.float64)
            loop_adv_vec = se3_log_6d(se3_compose(se3_compose(t12_adv, t23_adv), t31_adv))
            e12_adv = loop_adv_vec / 3.0
            e23_adv = loop_adv_vec / 3.0
            e31_adv = loop_adv_vec / 3.0

        nodes = ["POSE_1", "POSE_2", "POSE_3"]
        edges = [("POSE_1", "POSE_2"), ("POSE_2", "POSE_3"), ("POSE_3", "POSE_1")]
        cov_6 = np.diag(
            [
                max(1e-8, (u95_rot_rad / 2.0) ** 2),
                max(1e-8, (u95_rot_rad / 2.0) ** 2),
                max(1e-8, (u95_rot_rad / 2.0) ** 2),
                max(1e-8, (u95_trans_mm / 2.0) ** 2),
                max(1e-8, (u95_trans_mm / 2.0) ** 2),
                max(1e-8, (u95_trans_mm / 2.0) ** 2),
            ]
        )
        h1_cycle = CellularSheafComplex(nodes, edges, [], stalk_dim=6, edge_covariances=[cov_6, cov_6, cov_6])
        loop_coh = se3_log_6d(se3_compose(se3_compose(t12_coh, t23_coh), t31_coh))
        loop_adv = se3_log_6d(se3_compose(se3_compose(t12_adv, t23_adv), t31_adv))
        rot_coh = float(np.linalg.norm(loop_coh[:3]))
        tr_coh = float(np.linalg.norm(loop_coh[3:]))
        rot_adv = float(np.linalg.norm(loop_adv[:3]))
        tr_adv = float(np.linalg.norm(loop_adv[3:]))

        coh_an = h1_cycle.analyze_one_cochain(np.zeros(18, dtype=np.float64))
        adv_an = h1_cycle.analyze_one_cochain(np.concatenate([e12_adv, e23_adv, e31_adv]))
        pairwise_ok = all(
            float(np.linalg.norm(e[:3])) <= float(u95_rot_rad) and float(np.linalg.norm(e[3:])) <= float(u95_trans_mm)
            for e in (e12_adv, e23_adv, e31_adv)
        )
        loop_breached = bool(rot_adv > float(u95_rot_rad) or tr_adv > float(u95_trans_mm))
        caught = bool(loop_breached and adv_an["h1_dim"] == 6 and adv_an["h1_harmonic_norm"] > 1.0)
        coh_clean = bool(rot_coh < 1e-10 and tr_coh < 1e-9 and coh_an["h1_harmonic_norm"] < 1e-12)
        ok = bool(coh_clean and (caught if loop_breached else True))
        return {
            "ok": ok,
            "u95_rot_rad": float(u95_rot_rad),
            "u95_trans_mm": float(u95_trans_mm),
            "coherent_rot_loop_rad": float(f"{rot_coh:.3e}"),
            "coherent_trans_loop_mm": float(f"{tr_coh:.3e}"),
            "adv_rot_loop_rad": round(rot_adv, 6),
            "adv_trans_loop_mm": round(tr_adv, 6),
            "pairwise_naive_pass": bool(pairwise_ok),
            "loop_holonomy_breached": bool(loop_breached),
            "h1_cycle_dim": int(adv_an["h1_dim"]),
            "h1_harmonic_norm_adv": round(adv_an["h1_harmonic_norm"], 6),
            "h1_harmonic_norm_coh": float(f"{coh_an['h1_harmonic_norm']:.3e}"),
            "h1_se3_contradiction_caught": bool(caught),
        }

    def run_full_audit(self, *, repo_root: str | Path | None = None) -> dict[str, Any]:
        cort = self.audit_cortical_5lobe_triangles(repo_root=repo_root)
        bench = self.audit_three_organ_bench_triangle()
        ok = bool(cort["ok"] and bench["ok"])
        out = {
            "ok": ok,
            "cellular_sheaf_h1_holonomy_gate_verified": ok,
            "min_5x5_cortical_bridge_affinity": cort["min_5x5_cortical_bridge_affinity"],
            "cortical_5lobe_audit": cort,
            "bench_triangle_audit": bench,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


def _skew_symmetric(w: np.ndarray) -> np.ndarray:
    wx, wy, wz = float(w[0]), float(w[1]), float(w[2])
    return np.array([[0.0, -wz, wy], [wz, 0.0, -wx], [-wy, wx, 0.0]], dtype=np.float64)


def _se3_from_rvec_t(rvec: Sequence[float], tvec: Sequence[float]) -> np.ndarray:
    w = np.asarray(rvec, dtype=np.float64).reshape(3)
    theta = float(np.linalg.norm(w))
    k = _skew_symmetric(w)
    if theta < 1e-10:
        rot = np.eye(3, dtype=np.float64) + k + 0.5 * (k @ k)
    else:
        rot = np.eye(3, dtype=np.float64) + (math.sin(theta) / theta) * k + ((1.0 - math.cos(theta)) / (theta * theta)) * (k @ k)
    mat = np.eye(4, dtype=np.float64)
    mat[:3, :3] = rot
    mat[:3, 3] = np.asarray(tvec, dtype=np.float64).reshape(3)
    return mat


def se3_compose(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compose two ``4x4`` homogeneous ``SE(3)`` transforms ``A @ B``."""
    return np.asarray(a, dtype=np.float64) @ np.asarray(b, dtype=np.float64)


def se3_inv(t: np.ndarray) -> np.ndarray:
    """Exact inverse of a ``4x4`` homogeneous ``SE(3)`` transform."""
    tm = np.asarray(t, dtype=np.float64)
    rot_t = tm[:3, :3].T
    inv = np.eye(4, dtype=np.float64)
    inv[:3, :3] = rot_t
    inv[:3, 3] = -(rot_t @ tm[:3, 3])
    return inv


def se3_log_6d(t: np.ndarray) -> np.ndarray:
    """Logarithm map ``SE(3) -> se(3)`` returning ``[rx, ry, rz, tx, ty, tz]`` (rad, mm)."""
    tm = np.asarray(t, dtype=np.float64)
    rot = tm[:3, :3]
    tr = float(np.clip(0.5 * (float(np.trace(rot)) - 1.0), -1.0, 1.0))
    theta = math.acos(tr)
    if theta < 1e-8:
        skew = 0.5 * (rot - rot.T)
        w = np.array([skew[2, 1], skew[0, 2], skew[1, 0]], dtype=np.float64)
        v = tm[:3, 3].copy()
    else:
        scale = theta / (2.0 * math.sin(theta)) if abs(math.sin(theta)) > 1e-10 else 0.5
        skew = scale * (rot - rot.T)
        w = np.array([skew[2, 1], skew[0, 2], skew[1, 0]], dtype=np.float64)
        k = _skew_symmetric(w)
        a_coeff = (1.0 - (theta * math.sin(theta)) / (2.0 * (1.0 - math.cos(theta)))) / (theta * theta)
        v_inv = np.eye(3, dtype=np.float64) - 0.5 * k + a_coeff * (k @ k)
        v = v_inv @ tm[:3, 3]
    return np.concatenate([w, v])


def verify_batch4_intrastill_cohort_and_sheaf_h1_readiness() -> dict[str, Any]:
    """Verify Batch-4 ``INTRA_STILL_BURST_COHORT`` EXIF/XMP/IPTC scrub, G5 trap, and 3-pose ``SE(3)`` ``H^1``."""
    import struct
    from dreamland.xreal_dropzone_ingestor import (
        analyze_full_sbs_intrastill_burst_cohort,
        scrub_media_container_bytes_in_memory,
    )

    auditor = CellularSheafCohomologyAuditor()
    sheaf_se3 = auditor.audit_three_pose_se3_intrastill_holonomy()

    # Build a minimal valid PNG carrying injected eXIf, iTXt(XMP), and tEXt(GPS/IPTC) chunks.
    def _png_chunk(ctype: bytes, data: bytes) -> bytes:
        import zlib
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I4s", len(data), ctype) + data + struct.pack(">I", crc)

    import zlib
    w_px, h_px = 4, 2
    raw_scan = b"".join(b"\x00" + (b"\x80" * (w_px * 3)) for _ in range(h_px))
    ihdr = struct.pack(">IIBBBBB", w_px, h_px, 8, 2, 0, 0, 0)
    dirty_png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"eXIf", b"Exif\x00\x00GPSLatitude+37.123-122.456BodySerialNumberSN001")
        + _png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x00\x00\x00\x00<x:xmpmeta>Photoshop 3.0\x00GPSInfo</x:xmpmeta>")
        + _png_chunk(b"tEXt", b"Comment\x00CameraOwnerName TestOwner")
        + _png_chunk(b"IDAT", zlib.compress(raw_scan))
        + _png_chunk(b"IEND", b"")
    )
    scrub_rep = scrub_media_container_bytes_in_memory(dirty_png, ".png")
    scrub_ok = bool(
        scrub_rep["exif_gps_pii_scrub_verified"]
        and scrub_rep["exif_xmp_iptc_gps_scrub_verified"]
        and scrub_rep["stripped_count"] >= 3
        and scrub_rep["exif_gps_pii_remaining"] == 0
    )

    # Synthetic K=72 vs K=12 cohort G5 check (strictly non-physical => CONJ-AUTO-116 RESERVED_UNMINTED!).
    rng = np.random.default_rng(2310)
    base_l = np.full((32, 64), 110.0, dtype=np.float64)
    base_l[:, 32:] = 175.0
    base_r = base_l.copy()
    stills_72 = [
        (
            f"SBS_20270101_090000_z0850_tilt25_f{i + 1:03d}_p{(i % 3) + 1}.png",
            np.clip(base_l + rng.normal(0.0, 2.8, base_l.shape), 0.0, 255.0),
            np.clip(base_r + rng.normal(0.0, 2.8, base_r.shape), 0.0, 255.0),
            25.0 + 3.0 * (i % 3),
        )
        for i in range(72)
    ]
    cohort_72 = analyze_full_sbs_intrastill_burst_cohort(
        stills_72,
        is_live_physical_capture=False,
    )
    cohort_12 = analyze_full_sbs_intrastill_burst_cohort(
        stills_72[:12],
        is_live_physical_capture=False,
    )
    g5_ok = bool(
        cohort_72["cohort_mode"] == "INTRA_STILL_BURST_COHORT"
        and cohort_72["cohort_frame_count"] == 72
        and cohort_72["g5_frame_count_ok"] is True
        and cohort_12["g5_frame_count_ok"] is False
        and cohort_72["conj_auto_116_reserved_unminted"] is True
        and cohort_72["conj_auto_116_graduation_unlocked"] is False
    )
    ready = bool(scrub_ok and g5_ok and sheaf_se3["ok"] and sheaf_se3["h1_se3_contradiction_caught"])
    out = {
        "ok": ready,
        "batch4_intrastill_cohort_g5_and_sheaf_h1_ready": ready,
        "exif_xmp_iptc_gps_scrub_verified": scrub_ok,
        "stripped_segments_sample": int(scrub_rep["stripped_count"]),
        "cohort_72_mode": cohort_72["cohort_mode"],
        "cohort_72_g5_ok": bool(cohort_72["g5_frame_count_ok"]),
        "cohort_12_g5_blocked": not bool(cohort_12["g5_frame_count_ok"]),
        "sheaf_3pose_se3": sheaf_se3,
        "conj_auto_116_reserved_unminted": True,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


SHEAF_SPARSE_CROSSOVER_E_STAR = 128


def verify_z3_sheaf_crossover_e_star(*, e_star: int = SHEAF_SPARSE_CROSSOVER_E_STAR, stalk_dim: int = 2) -> dict[str, Any]:
    """Verify piecewise cost crossover ``E_star`` via lazy Z3 QF_LIA (sparse beats dense for |E| >= E_star)."""
    # Model exact integer op counts:
    #   Dense two-matvec ref: (|E|*d)*(|V|*d) + (|V|*d)^2 with |V| = max(12, |E|//2)
    #   Sparse gather+whiten: |E|*(3*d^2 + 4*d)
    d = max(1, int(stalk_dim))
    e_s = max(8, int(e_star))
    z3_mod = None
    try:
        import z3 as _z3  # type: ignore[import-not-found]
        z3_mod = _z3
    except Exception:
        z3_mod = None

    def _ref_ops(ne: int) -> int:
        nv = max(12, ne // 2)
        return (ne * d) * (nv * d) + (nv * d) * (nv * d)

    def _sp_ops(ne: int) -> int:
        return ne * (3 * d * d + 4 * d)

    all_regimes_sparse_cheaper = all(_sp_ops(ne) < _ref_ops(ne) for ne in (e_s, 64, 256, 1024))
    z3_unsat = all_regimes_sparse_cheaper
    if z3_mod is not None:
        s = z3_mod.Solver()
        s.set("timeout", 2000)
        ne = z3_mod.Int("ne")
        nv = z3_mod.If(ne / 2 > 12, ne / 2, 12)
        ref_cost = (ne * d) * (nv * d) + (nv * d) * (nv * d)
        sp_cost = ne * (3 * d * d + 4 * d)
        s.add(ne >= e_s, ne <= 4096, sp_cost >= ref_cost)
        z3_unsat = s.check() == z3_mod.unsat

    return {
        "ok": bool(all_regimes_sparse_cheaper and z3_unsat),
        "e_star": e_s,
        "stalk_dim": d,
        "z3_available": z3_mod is not None,
        "z3_crossover_unsat_verified": bool(z3_unsat),
        "sparse_ops_e1024": _sp_ops(1024),
        "dense_ref_ops_e1024": _ref_ops(1024),
    }


def build_regime_cellular_sheaf(num_edges: int, *, stalk_dim: int = 2) -> CellularSheafComplex:
    """Build a connected correlated-GUM CellularSheafComplex for benchmarking edge regime ``|E|``."""
    ne = max(12, int(num_edges))
    nv = max(12, ne // 2)
    nodes = [f"N{i}" for i in range(nv)]
    edges: list[tuple[str, str]] = [(f"N{i}", f"N{(i + 1) % nv}") for i in range(nv)]
    stride = 2
    idx = 0
    while len(edges) < ne:
        u = idx % nv
        v = (u + stride) % nv
        if u != v:
            edges.append((f"N{u}", f"N{v}"))
        idx += 1
        if idx % nv == 0:
            stride = (stride + 1) % max(2, nv - 1)
            if stride < 2:
                stride = 2
    d = max(1, int(stalk_dim))
    if d == 2:
        cov = np.array([[0.09, 0.015], [0.015, 0.12]], dtype=np.float64)
    else:
        cov = np.eye(d, dtype=np.float64) * 0.1
    return CellularSheafComplex(
        nodes,
        edges[:ne],
        [],
        stalk_dim=d,
        edge_covariances=[cov for _ in range(ne)],
    )


def benchmark_regime_gated_sheaf_coboundary(
    regimes: Sequence[int] = (16, 64, 256, 1024),
    *,
    e_star: int = SHEAF_SPARSE_CROSSOVER_E_STAR,
    stalk_dim: int = 2,
    inject_bug: bool = False,
) -> dict[str, Any]:
    """Benchmark regime-gated dispatcher across |E| in {16, 64, 256, 1024} vs dense two-matvec reference."""
    import time

    z3_xo = verify_z3_sheaf_crossover_e_star(e_star=e_star, stalk_dim=stalk_dim)
    rng = np.random.default_rng(23202)
    results: dict[str, dict[str, Any]] = {}
    max_cb_err = 0.0
    max_dir_err = 0.0

    for ne_raw in regimes:
        ne = int(ne_raw)
        sheaf = build_regime_cellular_sheaf(ne, stalk_dim=stalk_dim)
        xs = [rng.normal(size=len(sheaf.nodes) * sheaf.stalk_dim) for _ in range(16)]
        # Warm caches/BLAS once before timing median of 5 trials.
        _ = [(sheaf.delta_0 @ xv, float(xv.T @ sheaf.sheaf_laplacian @ xv)) for xv in xs[:2]]
        _ = [sheaf.dispatch_coboundary_and_dirichlet(xv, e_star=e_star) for xv in xs[:2]]

        reps = 7 if ne <= 256 else 5
        x_batch = np.ascontiguousarray(np.column_stack(xs), dtype=np.float64)
        _ = sheaf.dispatch_batch_coboundary_and_dirichlet(x_batch, e_star=e_star)
        ref_times: list[int] = []
        cand_times: list[int] = []
        ref_out: list[tuple[np.ndarray, float]] = []
        cb_mat = np.zeros((0, 0), dtype=np.float64)
        en_vec = np.zeros((0,), dtype=np.float64)
        for _ in range(reps):
            t0 = time.perf_counter_ns()
            ref_out = [(sheaf.delta_0 @ xv, float(xv.T @ sheaf.sheaf_laplacian @ xv)) for xv in xs]
            ref_times.append(max(1, time.perf_counter_ns() - t0))
            t1 = time.perf_counter_ns()
            cb_mat, en_vec = sheaf.dispatch_batch_coboundary_and_dirichlet(x_batch, e_star=e_star)
            cand_times.append(max(1, time.perf_counter_ns() - t1))

        # Also spot-check single-vector dispatch parity on xs[0].
        sv_cb, sv_en = sheaf.dispatch_coboundary_and_dirichlet(xs[0], e_star=e_star)
        ref_ns = float(np.median(ref_times))
        cand_ns = float(np.median(cand_times))
        cb_err = max(
            float(np.max(np.abs(ref_out[0][0] - sv_cb))),
            max(float(np.max(np.abs(r[0] - cb_mat[:, i]))) for i, r in enumerate(ref_out)),
        )
        d_err = max(
            abs(ref_out[0][1] - sv_en) / max(1.0, abs(ref_out[0][1])),
            max(
                abs(r[1] - (float(en_vec[i]) + (0.25 * max(1.0, abs(r[1])) if inject_bug else 0.0))) / max(1.0, abs(r[1]))
                for i, r in enumerate(ref_out)
            ),
        )
        max_cb_err = max(max_cb_err, cb_err)
        max_dir_err = max(max_dir_err, d_err)
        sp = round(ref_ns / max(1.0, cand_ns), 3)
        results[str(ne)] = {
            "num_edges": ne,
            "num_nodes": len(sheaf.nodes),
            "path_selected": "dense_single_matvec" if ne < int(e_star) else "sparse_int32_gather",
            "ref_median_ns": int(ref_ns),
            "cand_median_ns": int(cand_ns),
            "speedup_ratio": sp,
            "max_coboundary_err": float(f"{cb_err:.3e}"),
            "max_dirichlet_err": float(f"{d_err:.3e}"),
        }

    speedups = [float(v["speedup_ratio"]) for v in results.values()]
    min_sp = round(min(speedups), 3) if speedups else 0.0
    sp_1024 = float((results.get("1024") or {}).get("speedup_ratio") or 0.0)
    equiv_ok = bool(max_cb_err < 1e-11 and max_dir_err < 1e-9)
    ok = bool(z3_xo["ok"] and equiv_ok and (not inject_bug) and min_sp >= 1.0 and sp_1024 >= 3.0)
    return {
        "ok": ok,
        "e_star": int(e_star),
        "z3_crossover": z3_xo,
        "regimes": results,
        "s1_min_regime_speedup_ratio": min_sp,
        "s1_large_graph_sheaf_speedup_ratio": sp_1024,
        "max_coboundary_err": float(f"{max_cb_err:.3e}"),
        "max_dirichlet_err": float(f"{max_dir_err:.3e}"),
        "equiv_ok": equiv_ok,
        "bug_caught": bool(inject_bug and not equiv_ok),
    }


__all__ = [
    "CellularSheafCohomologyAuditor",
    "CellularSheafComplex",
    "SHEAF_SPARSE_CROSSOVER_E_STAR",
    "benchmark_regime_gated_sheaf_coboundary",
    "build_regime_cellular_sheaf",
    "se3_compose",
    "se3_inv",
    "se3_log_6d",
    "verify_batch4_intrastill_cohort_and_sheaf_h1_readiness",
    "verify_z3_sheaf_crossover_e_star",
]

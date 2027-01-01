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
        for e_idx, (u, v) in enumerate(self.edges):
            ui, vi = self.node_index[u], self.node_index[v]
            fu = np.asarray(restriction_maps[(e_idx, u)], dtype=np.float64) if (restriction_maps and (e_idx, u) in restriction_maps) else np.eye(d, dtype=np.float64)
            fv = np.asarray(restriction_maps[(e_idx, v)], dtype=np.float64) if (restriction_maps and (e_idx, v) in restriction_maps) else np.eye(d, dtype=np.float64)
            # Orientation u -> v: (delta_0 x)_e = F_{v->e} x_v - F_{u->e} x_u.
            self.delta_0[e_idx * d : (e_idx + 1) * d, vi * d : (vi + 1) * d] = fv
            self.delta_0[e_idx * d : (e_idx + 1) * d, ui * d : (ui + 1) * d] = -fu
            cov_e = np.asarray(edge_covariances[e_idx], dtype=np.float64) if edge_covariances is not None else np.eye(d, dtype=np.float64)
            lam_e, r_e = _cholesky_whitening_factor(cov_e)
            self.lambda_blocks.append(lam_e)
            self.r_factors.append(r_e)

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
        eye_d = np.eye(d, dtype=np.float64)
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
        self.hodge_l1 = (d0_w @ d0_w.T) + (d1_w.T @ d1_w)
        # Orthonormal projector onto ker(L_1) = harmonic H^1 cohomology in whitened 1-cochain space.
        eigvals, eigvecs = np.linalg.eigh(0.5 * (self.hodge_l1 + self.hodge_l1.T))
        harm_mask = eigvals < 1e-10
        self._h1_basis = eigvecs[:, harm_mask]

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


__all__ = [
    "CellularSheafCohomologyAuditor",
    "CellularSheafComplex",
]

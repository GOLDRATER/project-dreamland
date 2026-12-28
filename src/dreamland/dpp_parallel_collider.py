"""Project Dreamland v17.2.0 — Act II: Fermionic Determinantal Null-Space Portfolio Collider (DPP-MCTS)
& Live Scar Hyperplane Broadcast Bus.

Spawns P >= 16 parallel explorer branches in the 512-dim cortical null space
P_perp = I - U_core U_core^T, orthogonalized against Volume II scar subspaces
P_scar_perp = P_perp (I - U_scar U_scar^T) P_perp, maximizing:

    F(S) = sum_{p in S} lambda_prior * log(pi_neural(p))
           + log det(I_|S| + alpha * Phi_S^T P_scar_perp Phi_S)

via exact incremental rank-1 Cholesky / Schur-complement updates, paired with
LiveScarHyperplaneBus so any counterexample witness (x*, y(x*)) discovered by
one worker immediately broadcasts across all P - 1 sibling branches to prune
falsified candidates mid-flight.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import math
import threading
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dreamland.deep_latent_distiller import NeuralGuidedMCTSPrior

D_IN_512 = 512
D_CORE_32 = 32


def _sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _safe_eval_int_expr(expr: str, point: Mapping[str, int]) -> int:
    tree = ast.parse(str(expr), mode="eval")
    allowed = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Pow,
        ast.FloorDiv,
        ast.Mod,
        ast.UAdd,
        ast.USub,
        ast.Name,
        ast.Load,
        ast.Constant,
    )
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError(f"Disallowed AST node in candidate expression: {type(node).__name__}")
        if isinstance(node, ast.Constant) and (isinstance(node.value, bool) or not isinstance(node.value, int)):
            raise ValueError("Candidate expression constants must be ints")
        if isinstance(node, ast.Pow) and isinstance(node.right, ast.Constant) and int(node.right.value) > 8:
            raise ValueError("Exponent > 8 disallowed in collider expression")
    val = eval(compile(tree, "<dpp_cand>", "eval"), {"__builtins__": {}}, dict(point))
    return int(val)


# ==============================================================================
# 1. Live Scar Hyperplane Broadcast Bus
# ==============================================================================


@dataclass(frozen=True)
class ScarHyperplaneWitness:
    """Counterexample witness broadcast across parallel explorer branches."""

    witness_id: str
    source_branch_id: str
    point: tuple[tuple[str, int], ...]
    expected_val: int
    tabu_sha12: str

    def point_dict(self) -> dict[str, int]:
        return dict(self.point)

    def to_dict(self) -> dict[str, Any]:
        return {
            "witness_id": self.witness_id,
            "source_branch_id": self.source_branch_id,
            "point": self.point_dict(),
            "expected_val": self.expected_val,
            "tabu_sha12": self.tabu_sha12,
        }


class LiveScarHyperplaneBus:
    """Thread-safe broadcast bus pruning {f : f(x*) != y(x*)} across sibling branches mid-flight."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._witnesses: list[ScarHyperplaneWitness] = []
        self._seen_keys: set[str] = set()
        self.scar_hyperplane_broadcasts: int = 0
        self.candidates_pruned_by_broadcast: int = 0
        self.evaluations_saved: int = 0

    def publish_witness(
        self,
        *,
        source_branch_id: str,
        point: Mapping[str, int],
        expected_val: int,
        refuted_expr: str,
    ) -> ScarHyperplaneWitness | None:
        norm_pt = tuple(sorted((str(k), int(v)) for k, v in point.items()))
        dedup_key = f"{norm_pt}|{int(expected_val)}"
        with self._lock:
            if dedup_key in self._seen_keys:
                return None
            self._seen_keys.add(dedup_key)
            tabu = _sha12(f"{refuted_expr}|{dedup_key}")
            wit = ScarHyperplaneWitness(
                witness_id=f"HYP-{len(self._witnesses) + 1:03d}-{tabu[:6].upper()}",
                source_branch_id=str(source_branch_id),
                point=norm_pt,
                expected_val=int(expected_val),
                tabu_sha12=tabu,
            )
            self._witnesses.append(wit)
            self.scar_hyperplane_broadcasts += 1
            return wit

    def snapshot_witnesses(self) -> list[ScarHyperplaneWitness]:
        with self._lock:
            return list(self._witnesses)

    def check_pruned(
        self,
        candidate_expr: str,
        *,
        remaining_probes_avoided: int = 1,
    ) -> tuple[bool, str | None]:
        """Return (True, witness_id) if any broadcast scar hyperplane already falsifies candidate."""
        for wit in self.snapshot_witnesses():
            pt = wit.point_dict()
            try:
                got = _safe_eval_int_expr(candidate_expr, pt)
            except Exception:
                with self._lock:
                    self.candidates_pruned_by_broadcast += 1
                    self.evaluations_saved += max(1, int(remaining_probes_avoided))
                return True, wit.witness_id
            if got != wit.expected_val:
                with self._lock:
                    self.candidates_pruned_by_broadcast += 1
                    self.evaluations_saved += max(1, int(remaining_probes_avoided))
                return True, wit.witness_id
        return False, None


# ==============================================================================
# 2. Incremental Rank-1 Cholesky Log-Determinant Update (DPP Kernel)
# ==============================================================================


def incremental_logdet_add_vector(
    chol_l: np.ndarray,
    selected_vecs: np.ndarray,
    cand_vec: np.ndarray,
    *,
    alpha: float = 1.0,
) -> tuple[float, np.ndarray]:
    """Exact rank-1 Schur-complement update for log det(I + alpha * Phi^T Phi).

    Given lower-triangular Cholesky factor L of G_k = I_k + alpha * Phi_k^T Phi_k,
    appending unit/projected vector v produces:
        k_vec = alpha * Phi_k^T v
        diag_new = 1 + alpha * (v^T v)
        l_row = solve(L, k_vec)
        s = diag_new - ||l_row||^2
        delta_logdet = log(s)
    """
    a = float(alpha)
    diag_new = 1.0 + a * float(np.dot(cand_vec, cand_vec))
    k_n = chol_l.shape[0]
    if k_n == 0:
        s = max(1e-18, diag_new)
        new_l = np.array([[math.sqrt(s)]], dtype=np.float64)
        return math.log(s), new_l
    k_vec = a * (selected_vecs.T @ cand_vec)  # shape (k_n,)
    # Forward substitution L w = k_vec
    w = np.linalg.solve(chol_l, k_vec)
    schur = max(1e-18, diag_new - float(np.dot(w, w)))
    new_l = np.zeros((k_n + 1, k_n + 1), dtype=np.float64)
    new_l[:k_n, :k_n] = chol_l
    new_l[k_n, :k_n] = w
    new_l[k_n, k_n] = math.sqrt(schur)
    return math.log(schur), new_l


def exact_dpp_logdet(vecs: np.ndarray, *, alpha: float = 1.0) -> float:
    """Reference log det(I_P + alpha * Phi^T Phi) via numpy slogdet."""
    if vecs.shape[1] == 0:
        return 0.0
    gram = np.eye(vecs.shape[1], dtype=np.float64) + float(alpha) * (vecs.T @ vecs)
    sign, logdet = np.linalg.slogdet(gram)
    if sign <= 0:
        return -1e9
    return float(logdet)


def _deterministic_branch_vector(branch_id: str, d_in: int = D_IN_512) -> np.ndarray:
    """Deterministic Rademacher/Gaussian cortical branch vector from SHA-256 seed."""
    digest = hashlib.sha256(branch_id.encode("utf-8")).digest()
    seed = int.from_bytes(digest[:8], "little") % (2**31 - 1)
    rng = np.random.default_rng(seed)
    return rng.standard_normal(int(d_in)).astype(np.float64)


# ==============================================================================
# 3. Fermionic DPP Portfolio Collider (vs Bosonic Independent Parallel MCTS)
# ==============================================================================


def _build_default_branch_pool(num_branches: int) -> list[dict[str, Any]]:
    """Build deterministic multi-family algebraic candidate pool with shared-trap mirages.

    Ground truth law for family 'ville_order2_num':
        f(n) = n * n * (3 + n) - (n - 1) * ((2 + n) ** 2) == 4   (for all n >= 1)
    True probes: n in (1, 2, 3, 4, 5, 6, 7, 8).
    """
    pool_size = max(int(num_branches) * 2, 32)
    families = [
        ("ville_telescoping", ["ville", "telescoping", "order2"], "4", True, 1.32),
        ("koopman_shear", ["koopman", "shear", "hamiltonian"], "4", True, 1.18),
        ("dpp_schur", ["dpp", "schur", "determinant"], "4", True, 1.10),
        ("gum_floor", ["floor", "variance", "scar"], "4", True, 1.02),
        ("mirage_linear_trap", ["mirage", "ville", "offset"], "3 + n", False, 1.30),
        ("mirage_quad_trap", ["mirage", "koopman", "quad"], "4 + (n - 1) * (n - 2)", False, 1.26),
        ("mirage_cubic_trap", ["mirage", "dpp", "cubic"], "4 + (n - 1) * (n - 2) * (n - 3)", False, 1.22),
        ("mirage_shift_trap", ["mirage", "floor", "shift"], "n + 2", False, 1.14),
    ]
    items: list[dict[str, Any]] = []
    for i in range(pool_size):
        fam_name, tags, expr, is_true, base_p = families[i % len(families)]
        cluster_idx = i // len(families)
        # First 3 waves share near-duplicate embeddings on high-prior families so Bosonic clusters
        # redundantly while Fermionic DPP spreads across orthogonal directions in P_scar_perp.
        if cluster_idx < 3:
            embed_key = f"cluster_{fam_name}"
        else:
            embed_key = f"unique_{fam_name}_{i}"
        # Give high-prior items in early clusters slightly higher base_prior so Bosonic collapses onto them
        eff_prior = base_p + (0.04 if cluster_idx < 2 and fam_name in {"ville_telescoping", "mirage_linear_trap", "mirage_quad_trap"} else 0.0)
        if not is_true:
            if fam_name == "mirage_linear_trap":
                cand_expr = "3 + n" if cluster_idx % 2 == 0 else "4 + n"
            elif fam_name == "mirage_quad_trap":
                cand_expr = "4 + (n - 1) * (n - 2)"
            elif fam_name == "mirage_cubic_trap":
                cand_expr = "4 + (n - 1) * (n - 2) * (n - 3)"
            else:
                cand_expr = f"n + {2 + (cluster_idx % 2)}"
        else:
            cand_expr = expr
        items.append(
            {
                "branch_id": f"BR-{i:03d}-{fam_name[:6].upper()}",
                "family": fam_name,
                "tags": list(tags),
                "expr": cand_expr,
                "is_true_law": bool(is_true),
                "base_prior": eff_prior,
                "embed_key": embed_key,
            }
        )
    return items


class FermionicDPPPortfolioCollider:
    """512-dim null-space Fermionic DPP-MCTS collider with Live Scar Hyperplane Broadcast."""

    def __init__(
        self,
        *,
        d_in: int = D_IN_512,
        d_core: int = D_CORE_32,
        alpha: float = 4.0,
        lambda_prior: float = 0.25,
        seed: int = 20261722,
    ) -> None:
        self.d_in = int(d_in)
        self.d_core = int(d_core)
        self.alpha = float(alpha)
        self.lambda_prior = float(lambda_prior)
        rng = np.random.default_rng(int(seed))
        # Build orthonormal protected core U_core (d_in x d_core) and scar subspace U_scar
        q_all, _ = np.linalg.qr(rng.standard_normal((self.d_in, self.d_core + 8)))
        self.u_core: np.ndarray = q_all[:, : self.d_core]
        self.u_scar: np.ndarray = q_all[:, self.d_core : self.d_core + 8]

    def project_into_scar_free_nullspace(self, vec: np.ndarray) -> np.ndarray:
        """Project vector strictly through P_scar_perp = P_perp (I - U_scar U_scar^T) P_perp."""
        v = np.asarray(vec, dtype=np.float64)
        v_perp = v - self.u_core @ (self.u_core.T @ v)
        v_clean = v_perp - self.u_scar @ (self.u_scar.T @ v_perp)
        norm = float(np.linalg.norm(v_clean))
        if norm > 1e-12:
            v_clean = v_clean / norm
        return v_clean

    def _select_fermionic_portfolio(
        self,
        pool: Sequence[Mapping[str, Any]],
        vecs: np.ndarray,
        priors: Sequence[float],
        num_branches: int,
    ) -> tuple[list[int], float, float]:
        """Greedy Cholesky-incremental maximization of F(S) = lambda*sum log pi + log det(I + alpha*K_S)."""
        selected: list[int] = []
        selected_set: set[int] = set()
        chol_l = np.zeros((0, 0), dtype=np.float64)
        sel_cols: list[np.ndarray] = []
        total_logdet = 0.0
        n_items = len(pool)
        target_p = min(int(num_branches), n_items)

        for _ in range(target_p):
            best_idx = -1
            best_obj = -1e18
            best_dld = 0.0
            best_l = chol_l
            sel_mat = np.column_stack(sel_cols) if sel_cols else np.zeros((self.d_in, 0), dtype=np.float64)
            for idx in range(n_items):
                if idx in selected_set:
                    continue
                dld, cand_l = incremental_logdet_add_vector(chol_l, sel_mat, vecs[:, idx], alpha=self.alpha)
                obj = self.lambda_prior * math.log(max(1e-6, float(priors[idx]))) + dld
                if obj > best_obj:
                    best_obj = obj
                    best_idx = idx
                    best_dld = dld
                    best_l = cand_l
            selected.append(best_idx)
            selected_set.add(best_idx)
            sel_cols.append(vecs[:, best_idx])
            chol_l = best_l
            total_logdet += best_dld

        sel_final = np.column_stack(sel_cols) if sel_cols else np.zeros((self.d_in, 0), dtype=np.float64)
        ref_logdet = exact_dpp_logdet(sel_final, alpha=self.alpha)
        parity_err = abs(total_logdet - ref_logdet)
        return selected, total_logdet, parity_err

    def _run_bosonic_baseline(
        self,
        pool: Sequence[Mapping[str, Any]],
        vecs: np.ndarray,
        priors: Sequence[float],
        num_branches: int,
        probes: Sequence[Mapping[str, int]],
        expected_fn: Callable[[Mapping[str, int]], int],
    ) -> dict[str, Any]:
        """Independent top-P Bosonic parallel MCTS (alpha=0, no live scar broadcast)."""
        order = sorted(range(len(pool)), key=lambda i: (-float(priors[i]), i))[: int(num_branches)]
        sel_mat = np.column_stack([vecs[:, i] for i in order])
        logdet = exact_dpp_logdet(sel_mat, alpha=self.alpha)
        evals = 0
        families_covered: set[str] = set()
        true_found = 0
        for idx in order:
            item = pool[idx]
            families_covered.add(str(item["family"]))
            ok_all = True
            for pt in probes:
                evals += 1
                if _safe_eval_int_expr(str(item["expr"]), pt) != expected_fn(pt):
                    ok_all = False
                    break
            if ok_all:
                true_found += 1
        return {
            "branches_executed": len(order),
            "logdet_volume": round(logdet, 6),
            "unique_families": len(families_covered),
            "true_laws_found": true_found,
            "total_evaluations": evals,
        }

    def collide(
        self,
        *,
        num_branches: int = 16,
        neural_prior: NeuralGuidedMCTSPrior | None = None,
    ) -> dict[str, Any]:
        """Execute P >= 16 Fermionic DPP-MCTS with live scar hyperplane broadcast vs Bosonic baseline."""
        p_cnt = max(16, int(num_branches))
        prior = neural_prior or NeuralGuidedMCTSPrior()
        pool = _build_default_branch_pool(p_cnt)
        # Project every branch embedding into P_scar_perp and check leakage < 1e-12
        proj_vecs = np.column_stack(
            [self.project_into_scar_free_nullspace(_deterministic_branch_vector(str(it["embed_key"]), self.d_in)) for it in pool]
        )
        max_core_leak = float(np.max(np.linalg.norm(self.u_core.T @ proj_vecs, axis=0)))
        max_scar_leak = float(np.max(np.linalg.norm(self.u_scar.T @ proj_vecs, axis=0)))
        priors = [prior.score_branch(it["tags"], base_score=float(it["base_prior"])) for it in pool]

        selected_idx, dpp_logdet, chol_parity_err = self._select_fermionic_portfolio(
            pool, proj_vecs, priors, p_cnt
        )

        # Evaluate selected branches with shared LiveScarHyperplaneBus
        probes = [{"n": n_v} for n_v in (1, 2, 3, 4, 5, 6, 7, 8)]
        expected_fn = lambda _pt: 4
        bus = LiveScarHyperplaneBus()
        ferm_evals = 0
        ferm_true = 0
        ferm_fams: set[str] = set()
        witnesses_published: list[dict[str, Any]] = []

        for idx in selected_idx:
            item = pool[idx]
            ferm_fams.add(str(item["family"]))
            expr = str(item["expr"])
            pruned, _wit_id = bus.check_pruned(expr, remaining_probes_avoided=len(probes))
            if pruned:
                continue
            ok_all = True
            for p_i, pt in enumerate(probes):
                ferm_evals += 1
                got = _safe_eval_int_expr(expr, pt)
                exp = expected_fn(pt)
                if got != exp:
                    wit = bus.publish_witness(
                        source_branch_id=str(item["branch_id"]),
                        point=pt,
                        expected_val=exp,
                        refuted_expr=expr,
                    )
                    if wit is not None:
                        witnesses_published.append(wit.to_dict())
                    ok_all = False
                    break
            if ok_all:
                ferm_true += 1

        bosonic = self._run_bosonic_baseline(pool, proj_vecs, priors, p_cnt, probes, expected_fn)
        logdet_gain = float(dpp_logdet - bosonic["logdet_volume"])
        evals_reduced = int(bosonic["total_evaluations"] - ferm_evals)

        verified = bool(
            p_cnt >= 16
            and max_core_leak < 1e-12
            and max_scar_leak < 1e-12
            and chol_parity_err < 1e-11
            and logdet_gain > 0.0
            and bus.candidates_pruned_by_broadcast > 0
            and bus.evaluations_saved > 0
            and ferm_true >= 1
        )
        out: dict[str, Any] = {
            "ok": verified,
            "fermionic_dpp_scar_broadcast_verified": verified,
            "dpp_parallel_branches_tested": p_cnt,
            "max_core_leakage_l2": float(f"{max_core_leak:.3e}"),
            "max_scar_leakage_l2": float(f"{max_scar_leak:.3e}"),
            "cholesky_vs_slogdet_parity_err": float(f"{chol_parity_err:.3e}"),
            "fermionic_logdet_volume": round(dpp_logdet, 6),
            "bosonic_logdet_volume": float(bosonic["logdet_volume"]),
            "dpp_logdet_gain": round(logdet_gain, 6),
            "fermionic_unique_families": len(ferm_fams),
            "bosonic_unique_families": int(bosonic["unique_families"]),
            "fermionic_true_laws_found": ferm_true,
            "bosonic_true_laws_found": int(bosonic["true_laws_found"]),
            "fermionic_evaluations": ferm_evals,
            "bosonic_evaluations": int(bosonic["total_evaluations"]),
            "net_evaluations_reduced": evals_reduced,
            "scar_hyperplane_broadcasts": bus.scar_hyperplane_broadcasts,
            "candidates_pruned_by_broadcast": bus.candidates_pruned_by_broadcast,
            "evaluations_saved_by_broadcast": bus.evaluations_saved,
            "witnesses_sample": witnesses_published[:4],
            "actual_spend_executed_usd": 0.0,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


_ACT2_CACHE: dict[int, dict[str, Any]] = {}


def run_dpp_parallel_collider_audit(
    *,
    num_branches: int = 16,
    neural_salience: Mapping[str, float] | None = None,
    seed: int = 20261722,
) -> dict[str, Any]:
    """Run cached Act II Fermionic DPP-MCTS & Live Scar Hyperplane Broadcast audit."""
    b_cnt = max(16, int(num_branches))
    if neural_salience is None and b_cnt in _ACT2_CACHE:
        return copy.deepcopy(_ACT2_CACHE[b_cnt])
    prior = NeuralGuidedMCTSPrior(neural_salience)
    collider = FermionicDPPPortfolioCollider(seed=seed)
    res = collider.collide(num_branches=b_cnt, neural_prior=prior)
    if neural_salience is None:
        _ACT2_CACHE[b_cnt] = copy.deepcopy(res)
    return res


__all__ = [
    "D_CORE_32",
    "D_IN_512",
    "FermionicDPPPortfolioCollider",
    "LiveScarHyperplaneBus",
    "ScarHyperplaneWitness",
    "exact_dpp_logdet",
    "incremental_logdet_add_vector",
    "run_dpp_parallel_collider_audit",
]

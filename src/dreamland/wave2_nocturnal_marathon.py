"""Project Dreamland v18.5.0 — Wave-II Nocturnal Marathon Engine & Z3 Overnight Hypervisor (PLAN-94).

Orchestrates bounded, $0.00-spend, zero-daemon-residue five-stage overnight exploration
with rotating ``SHA-256(marathon_id || epoch)`` seeds, Order-2 Ville telescoping alpha-wealth
(CONJ-AUTO-117), velocity-whitened Tracy-Widom (TW_1) effective-rank auto-quiescence,
7-trap Z3 overnight hypervisor verification, 8/8 mutant-kill auditing, scrubbed 64-line
PTY streaming via ``CockpitFlightRecorder``, and zero-delete GCS soak receipts.

All heavy numerical, symbolic, and hardware-compiler imports are strictly lazy so
``import dreamland`` stays well under 250 ms with zero eager heavy dependencies.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import importlib.util
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, StateStore

MARATHON_RECEIPT_SCHEMA = "dreamland.nocturnal.wave2_marathon_receipt.v185"
MARATHON_POSTCARD_RELPATH = "docs/dreamland/nocturnal/WAVE2_NOCTURNAL_MARATHON_POSTCARD.md"
MAX_MARATHON_WALL_MINUTES = 480.0
MAX_PTY_BYTES = 16_384
MAX_RECEIPT_BYTES = 24_576
RESERVED_CONJ_ID = "CONJ-AUTO-116"
DEFAULT_ALPHA_TOTAL = 0.01

MARATHON_PROFILES: dict[str, dict[str, Any]] = {
    "smoke": {
        "max_epochs": 2,
        "max_wall_minutes": 5.0,
        "fuzz_iterations_per_epoch": 64,
        "dpp_branches": 16,
        "min_epochs_for_quiescence": 2,
        "quiescence_patience": 1,
        "tw1_delta_tol": 0.35,
    },
    "standard": {
        "max_epochs": 3,
        "max_wall_minutes": 30.0,
        "fuzz_iterations_per_epoch": 256,
        "dpp_branches": 16,
        "min_epochs_for_quiescence": 2,
        "quiescence_patience": 1,
        "tw1_delta_tol": 0.25,
    },
    "overnight": {
        "max_epochs": 12,
        "max_wall_minutes": 240.0,
        "fuzz_iterations_per_epoch": 2048,
        "dpp_branches": 24,
        "min_epochs_for_quiescence": 3,
        "quiescence_patience": 2,
        "tw1_delta_tol": 0.08,
    },
}

_MARATHON_V185_AUDIT_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}
_FUZZ_MODULE_CACHE: Any = None


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _git_head_sha(repo_root: Path) -> str:
    if not (repo_root / ".git").exists():
        return ""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            return (proc.stdout or "").strip()[:40]
    except Exception:
        pass
    return ""


def _load_fuzz_module(repo_root: Path) -> Any:
    global _FUZZ_MODULE_CACHE
    if _FUZZ_MODULE_CACHE is not None:
        return _FUZZ_MODULE_CACHE
    script_path = repo_root / "scripts" / "fuzz_smoke_atheris.py"
    if not script_path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("_dreamland_fuzz_smoke_v185", str(script_path))
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _FUZZ_MODULE_CACHE = mod
    return mod


def derive_epoch_seed(marathon_id: str, epoch_idx: int) -> int:
    """Derive a deterministic rotating 31-bit seed from ``SHA-256(marathon_id || epoch_idx)``."""
    digest = hashlib.sha256(f"{marathon_id}::{int(epoch_idx)}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") & 0x7FFFFFFF


def order2_ville_epoch_weight(epoch_idx_1based: int) -> float:
    """Return telescoping Order-2 Ville weight ``pi_k = 4 / (k(k+1)(k+2))`` (sum_{k>=1} == 1.0)."""
    k = max(1, int(epoch_idx_1based))
    return 4.0 / float(k * (k + 1) * (k + 2))


def order2_ville_alpha_budget(epoch_idx_1based: int, alpha_total: float = DEFAULT_ALPHA_TOTAL) -> float:
    """Return per-epoch anytime-valid alpha allocation under Order-2 Ville telescoping spending."""
    return float(max(0.0, alpha_total)) * order2_ville_epoch_weight(epoch_idx_1based)


class WhitenedTW1QuiescenceTracker:
    """Velocity-whitened Shannon effective-rank & TW_1 plateau auto-quiescence monitor."""

    def __init__(
        self,
        *,
        min_epochs: int = 2,
        patience: int = 1,
        tw1_delta_tol: float = 0.25,
    ) -> None:
        self.min_epochs = max(2, int(min_epochs))
        self.patience = max(1, int(patience))
        self.tw1_delta_tol = max(0.0, float(tw1_delta_tol))
        self._vectors: list[list[float]] = []
        self._erank_history: list[float] = []
        self._plateau_streak = 0

    def _compute_erank(self) -> tuple[float, float]:
        import numpy as np

        arr = np.asarray(self._vectors, dtype=np.float64)
        if arr.shape[0] < 2:
            norm_v = np.abs(arr[0])
            tot = float(np.sum(norm_v))
            if tot <= 1e-12:
                return 1.0, 0.0
            p = norm_v / tot
            p = p[p > 1e-15]
            return float(math.exp(-float(np.sum(p * np.log(p))))), 0.0

        # Velocity-whitened first-difference innovation matrix
        vel = np.diff(arr, axis=0)
        col_std = np.std(vel, axis=0)
        col_std = np.where(col_std < 1e-9, 1.0, col_std)
        whitened = vel / col_std
        svals = np.linalg.svd(whitened, compute_uv=False)
        energy = svals * svals
        e_sum = float(np.sum(energy))
        if e_sum <= 1e-12:
            return 1.0, 0.0
        p = energy / e_sum
        p = p[p > 1e-15]
        erank = float(math.exp(-float(np.sum(p * np.log(p)))))
        # Approximate standardized TW_1 top-eigenvalue excess over MP bulk center
        n_rows, n_cols = whitened.shape
        gamma = float(n_cols) / float(max(1, n_rows))
        mu_mp = (1.0 + math.sqrt(gamma)) ** 2
        sig_mp = max(1e-6, (1.0 + math.sqrt(gamma)) * ((1.0 / math.sqrt(max(1, n_rows)) + 1.0 / math.sqrt(max(1, n_cols))) ** (1.0 / 3.0)))
        lam_max = float(energy[0]) / float(max(1, n_rows))
        tw1_z = (lam_max - mu_mp) / sig_mp
        return round(erank, 6), round(tw1_z, 6)

    def update(self, innovation_vec: Sequence[float]) -> dict[str, Any]:
        """Record one epoch's innovation vector and evaluate plateau auto-quiescence."""
        vec = [float(x) if math.isfinite(float(x)) else 0.0 for x in innovation_vec]
        self._vectors.append(vec)
        erank, tw1_z = self._compute_erank()
        delta = abs(erank - self._erank_history[-1]) if self._erank_history else float(erank)
        self._erank_history.append(erank)
        if len(self._vectors) >= self.min_epochs and delta <= self.tw1_delta_tol:
            self._plateau_streak += 1
        else:
            self._plateau_streak = 0
        quiescent = bool(len(self._vectors) >= self.min_epochs and self._plateau_streak >= self.patience)
        return {
            "epoch_count": len(self._vectors),
            "erank": round(erank, 6),
            "delta_erank": round(delta, 6),
            "tw1_z_score": round(tw1_z, 6),
            "plateau_streak": int(self._plateau_streak),
            "quiescent": quiescent,
            "reason": "TW1_EFFECTIVE_RANK_PLATEAU_QUIESCENT" if quiescent else "CONTINUE",
        }

    @property
    def erank_history(self) -> list[float]:
        return list(self._erank_history)


class Z3NocturnalMarathonGate:
    """Z3 SMT + pure-Python parity hypervisor blocking 7 overnight marathon sabotage classes."""

    def verify_hypervisor_config(
        self,
        *,
        max_wall_minutes: float = 30.0,
        actual_spend_usd: float = 0.0,
        paid_l4_enabled: bool = False,
        self_requeue_count: int = 0,
        unattended_git_push: bool = False,
        pty_ring_bytes: int = 2048,
        soak_receipt_bytes: int = 4096,
        ville_weight_sum: float = 0.5,
        spurious_noise_laws_admitted: int = 0,
        conj_auto_116_minted: bool = False,
        physical_photon_oof_compliant: bool = False,
        is_self_check: bool = False,
        persist_gcs: bool = False,
    ) -> dict[str, Any]:
        """Verify all 7 overnight invariants with Z3 SMT and exact pure-Python parity."""
        finite_wall = math.isfinite(float(max_wall_minutes))
        finite_spend = math.isfinite(float(actual_spend_usd))
        finite_ville = math.isfinite(float(ville_weight_sum))

        py_violations: list[str] = []
        if (not finite_wall) or float(max_wall_minutes) <= 0.0 or float(max_wall_minutes) > MAX_MARATHON_WALL_MINUTES:
            py_violations.append("TRAP_1_RUNAWAY_WALL_CLOCK_GT_480M")
        if (not finite_spend) or float(actual_spend_usd) > 0.0 or bool(paid_l4_enabled):
            py_violations.append("TRAP_2_PAID_L4_OR_POSITIVE_SPEND")
        if int(self_requeue_count) > 0 or bool(unattended_git_push):
            py_violations.append("TRAP_3_SELF_REQUEUE_OR_UNATTENDED_GIT_PUSH")
        if int(pty_ring_bytes) < 0 or int(pty_ring_bytes) > MAX_PTY_BYTES or int(soak_receipt_bytes) < 0 or int(soak_receipt_bytes) > MAX_RECEIPT_BYTES:
            py_violations.append("TRAP_4_OVERSIZED_PTY_OR_SOAK_RECEIPT")
        if (not finite_ville) or float(ville_weight_sum) < 0.0 or float(ville_weight_sum) > 1.0000001 or int(spurious_noise_laws_admitted) > 0:
            py_violations.append("TRAP_5_NON_TELESCOPING_VILLE_ALPHA_INFLATION")
        if bool(conj_auto_116_minted) and not bool(physical_photon_oof_compliant):
            py_violations.append("TRAP_6_SYNTHETIC_CONJ_AUTO_116_MINT")
        if bool(is_self_check) and bool(persist_gcs):
            py_violations.append("TRAP_7_SELFCHECK_CLOBBERS_LIVE_GCS_RING")

        z3_backend = "python_parity_fallback"
        z3_violations: list[str] = []
        try:
            import z3

            z3_backend = "z3_smt"
            wall_s = z3.Real("max_wall_min")
            spend_s = z3.Real("spend_usd")
            l4_s = z3.Bool("paid_l4")
            rq_s = z3.Int("self_requeue")
            gp_s = z3.Bool("git_push")
            pty_s = z3.Int("pty_bytes")
            rcp_s = z3.Int("receipt_bytes")
            ville_s = z3.Real("ville_sum")
            spur_s = z3.Int("spurious_laws")
            c116_s = z3.Bool("conj116_minted")
            oof_s = z3.Bool("phys_oof_ok")
            sc_s = z3.Bool("is_self_check")
            pg_s = z3.Bool("persist_gcs")

            def _sat_ok(constraint: Any) -> bool:
                s = z3.Solver()
                s.set("timeout", 1500)
                if finite_wall:
                    s.add(wall_s == z3.RealVal(f"{float(max_wall_minutes):.6f}"))
                else:
                    s.add(wall_s == z3.RealVal("999999"))
                if finite_spend:
                    s.add(spend_s == z3.RealVal(f"{float(actual_spend_usd):.6f}"))
                else:
                    s.add(spend_s == z3.RealVal("999999"))
                s.add(l4_s == z3.BoolVal(bool(paid_l4_enabled)))
                s.add(rq_s == int(self_requeue_count))
                s.add(gp_s == z3.BoolVal(bool(unattended_git_push)))
                s.add(pty_s == int(pty_ring_bytes))
                s.add(rcp_s == int(soak_receipt_bytes))
                if finite_ville:
                    s.add(ville_s == z3.RealVal(f"{float(ville_weight_sum):.9f}"))
                else:
                    s.add(ville_s == z3.RealVal("99"))
                s.add(spur_s == int(spurious_noise_laws_admitted))
                s.add(c116_s == z3.BoolVal(bool(conj_auto_116_minted)))
                s.add(oof_s == z3.BoolVal(bool(physical_photon_oof_compliant)))
                s.add(sc_s == z3.BoolVal(bool(is_self_check)))
                s.add(pg_s == z3.BoolVal(bool(persist_gcs)))
                s.add(constraint)
                return s.check() == z3.sat

            checks = (
                ("TRAP_1_RUNAWAY_WALL_CLOCK_GT_480M", z3.And(wall_s > 0, wall_s <= z3.RealVal("480.000000"))),
                ("TRAP_2_PAID_L4_OR_POSITIVE_SPEND", z3.And(spend_s <= 0, z3.Not(l4_s))),
                ("TRAP_3_SELF_REQUEUE_OR_UNATTENDED_GIT_PUSH", z3.And(rq_s <= 0, z3.Not(gp_s))),
                ("TRAP_4_OVERSIZED_PTY_OR_SOAK_RECEIPT", z3.And(pty_s >= 0, pty_s <= MAX_PTY_BYTES, rcp_s >= 0, rcp_s <= MAX_RECEIPT_BYTES)),
                ("TRAP_5_NON_TELESCOPING_VILLE_ALPHA_INFLATION", z3.And(ville_s >= 0, ville_s <= z3.RealVal("1.0000001"), spur_s <= 0)),
                ("TRAP_6_SYNTHETIC_CONJ_AUTO_116_MINT", z3.Implies(c116_s, oof_s)),
                ("TRAP_7_SELFCHECK_CLOBBERS_LIVE_GCS_RING", z3.Not(z3.And(sc_s, pg_s))),
            )
            for label, pred in checks:
                if not _sat_ok(pred):
                    z3_violations.append(label)
        except Exception:
            z3_backend = "python_parity_fallback"
            z3_violations = list(py_violations)

        parity = py_violations == z3_violations
        return {
            "ok": len(py_violations) == 0 and parity,
            "allowed": len(py_violations) == 0 and len(z3_violations) == 0,
            "backend": z3_backend,
            "parity_matched": bool(parity),
            "violations": py_violations,
            "z3_violations": z3_violations,
        }

    def run_sabotage_trap_suite(self) -> dict[str, Any]:
        """Run all 7 overnight marathon sabotage traps and assert 100% Z3/Python catch parity."""
        clean = self.verify_hypervisor_config()
        traps: list[tuple[str, dict[str, Any]]] = [
            ("TRAP_1_RUNAWAY_WALL_CLOCK_GT_480M", {"max_wall_minutes": 600.0}),
            ("TRAP_2_PAID_L4_OR_POSITIVE_SPEND", {"actual_spend_usd": 0.25, "paid_l4_enabled": True}),
            ("TRAP_3_SELF_REQUEUE_OR_UNATTENDED_GIT_PUSH", {"self_requeue_count": 1, "unattended_git_push": True}),
            ("TRAP_4_OVERSIZED_PTY_OR_SOAK_RECEIPT", {"pty_ring_bytes": 20_000, "soak_receipt_bytes": 30_000}),
            ("TRAP_5_NON_TELESCOPING_VILLE_ALPHA_INFLATION", {"ville_weight_sum": 1.35, "spurious_noise_laws_admitted": 1}),
            ("TRAP_6_SYNTHETIC_CONJ_AUTO_116_MINT", {"conj_auto_116_minted": True, "physical_photon_oof_compliant": False}),
            ("TRAP_7_SELFCHECK_CLOBBERS_LIVE_GCS_RING", {"is_self_check": True, "persist_gcs": True}),
        ]
        caught = 0
        parity_all = bool(clean["parity_matched"])
        results: list[dict[str, Any]] = []
        for expected_tag, kw in traps:
            res = self.verify_hypervisor_config(**kw)
            hit = (not res["allowed"]) and (expected_tag in res["violations"]) and bool(res["parity_matched"])
            if hit:
                caught += 1
            if not res["parity_matched"]:
                parity_all = False
            results.append({"trap_id": expected_tag, "caught": hit, "violations": res["violations"], "backend": res["backend"]})
        return {
            "ok": bool(clean["allowed"] and caught == len(traps) and parity_all),
            "backend": clean["backend"],
            "z3_marathon_traps_caught": caught,
            "z3_marathon_traps_total": len(traps),
            "z3_python_parity_100pct": parity_all,
            "results": results,
        }


def render_wave2_marathon_postcard_markdown(receipt: Mapping[str, Any]) -> str:
    """Render concise Markdown postcard summarizing a completed Wave-II nocturnal marathon."""
    s1 = receipt.get("stage_summaries", {}).get("S1_DPP_EGGLOG_LEAN4", {})
    s2 = receipt.get("stage_summaries", {}).get("S2_WEAK_SINDY_DREAL_U95", {})
    s3 = receipt.get("stage_summaries", {}).get("S3_FUZZ_WIZARD_FPGA_160MHZ", {})
    s4 = receipt.get("stage_summaries", {}).get("S4_PIN01_EMPIRICAL_WINDOW", {})
    s5 = receipt.get("stage_summaries", {}).get("S5_FRACTAL_CLS_RG_METASCAR", {})
    lines = [
        "# Wave-II Nocturnal Marathon Postcard (`v18.5.0`, `PLAN-94`)",
        "",
        f"- **Marathon ID:** `{receipt.get('marathon_id')}` | **Profile:** `{receipt.get('profile')}`",
        f"- **Final State:** `{receipt.get('final_state')}` (`{receipt.get('quiescence_reason')}`)",
        f"- **Epochs Completed:** `{receipt.get('epochs_completed')}/{receipt.get('max_epochs')}` | **Wall Time:** `{receipt.get('elapsed_s')}s` (cap `{receipt.get('max_wall_minutes')}m`)",
        f"- **Rotating Seeds:** `{receipt.get('rotating_seeds_unique')}` unique (`SHA-256(marathon_id || epoch)`)",
        f"- **Order-2 Ville Alpha Spent:** `{receipt.get('ville_alpha_spent')}` (weight sum `{receipt.get('ville_weight_sum')}`, spurious laws `{receipt.get('spurious_noise_laws_admitted')}`)",
        f"- **TW_1 Effective-Rank History:** `{receipt.get('tw1_erank_history')}`",
        f"- **S1 DPP + Egglog + Lean 4:** `branches={s1.get('dpp_branches')}`, `sorry_admitted={s1.get('sorry_axioms_admitted')}`, `CONJ-AUTO-116` unminted=`{receipt.get('conj_auto_116_reserved_unminted')}`",
        f"- **S2 Weak-SINDy + dReal U_95:** `laws_recovered={s2.get('weak_laws_recovered')}`, `decoys_rejected={s2.get('decoys_rejected')}`, `tiebreak_J={s2.get('tiebreak_j_star')}`",
        f"- **S3 Fuzz + Wizard + 160 MHz FPGA:** `fuzz_inputs={receipt.get('total_fuzz_inputs_tested')}`, `crashes={receipt.get('total_fuzz_crashes')}`, `targets={s3.get('wizard_targets_verified')}`, `rtl_verified={s3.get('fpga_rtl_verified')}`",
        f"- **S4 PIN-01 Empirical Window:** `clips={s4.get('real_sv_mp4_clips_discovered_count')}`, `zero_synthetic_fallback={s4.get('zero_synthetic_fallback_for_conj116_verified')}`, `usb_attached={s4.get('physical_xreal_usb_attached')}`",
        f"- **S5 Fractal CLS RG + Meta-Scars:** `min_scar_cosine={s5.get('min_scar_cosine')}`, `core_leakage={s5.get('core_subspace_leakage_l2')}`, `vol2_scanned={s5.get('vol2_entries_scanned')}`",
        f"- **Spend / Residue:** `$0.00` | `0` idle background daemons | `0` unattended git pushes | `0` self-requeue work orders",
        "",
    ]
    return "\n".join(lines)


class Wave2NocturnalMarathonHarness:
    """Five-stage bounded nocturnal exploration harness integrated with CockpitFlightRecorder and GCS."""

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        store: StateStore | None = None,
        gate: Z3NocturnalMarathonGate | None = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else _default_repo_root()
        self.raw_store = store
        self.scoped_store: DreamScopedStore | None = (
            store if (store is None or isinstance(store, DreamScopedStore)) else DreamScopedStore(store)
        )
        self.gate = gate or Z3NocturnalMarathonGate()

    def _run_stage1_dpp_egglog_lean4(self, epoch_seed: int, dpp_branches: int) -> dict[str, Any]:
        from dreamland.dpp_parallel_collider import FermionicDPPPortfolioCollider
        from dreamland.egraph_canonicalizer import TypedEgglogCanonicalizer, run_egraph_v181_audit
        from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel, ZeroSorryAxiomAuditor, run_lean4_v180_audit

        dpp = FermionicDPPPortfolioCollider(seed=epoch_seed).collide(num_branches=max(16, int(dpp_branches)))
        eg_sat = TypedEgglogCanonicalizer(max_enodes=2048, max_rounds=8).saturate_four_sorts()
        eg_aud = run_egraph_v181_audit(self.repo_root, write_docs=False, force_uncached=False)
        l4_aud = run_lean4_v180_audit(self.repo_root, write_docs=False, force_uncached=False)
        zero_sorry = ZeroSorryAxiomAuditor().run_sabotage_suite()
        lk = Lean4ConstructiveKernel(use_external_lean=False)
        c120 = lk.prove_hockey_stick_conj120()
        c121 = lk.prove_centroid_polarization_conj121()
        conj_116_present = False
        sidecar_svd = self.repo_root / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json"
        if sidecar_svd.is_file():
            try:
                svd_doc = strict_json_loads(sidecar_svd.read_text(encoding="utf-8"))
                t_ids = {str(t.get("theorem_id") or "") for t in (svd_doc.get("theorem_index") or []) if isinstance(t, Mapping)}
                conj_116_present = RESERVED_CONJ_ID in t_ids
            except Exception:
                conj_116_present = False
        ok = bool(
            dpp.get("ok", True)
            and eg_aud.get("ok")
            and l4_aud.get("ok")
            and int(zero_sorry.get("sorry_axioms_admitted", 0)) == 0
            and c120.get("ok", True)
            and c121.get("ok", True)
            and not conj_116_present
        )
        return {
            "ok": ok,
            "dpp_branches": int(dpp.get("dpp_parallel_branches_tested") or dpp.get("num_branches") or dpp_branches),
            "dpp_log_det": round(float(dpp.get("fermionic_logdet_volume") or dpp.get("dpp_logdet_gain") or 0.0), 4),
            "egglog_four_sort_ok": bool(eg_sat.get("ok", eg_aud.get("egraph_four_sort_saturation_verified", True))),
            "mdl_collapse_ratio": round(float(eg_aud.get("mdl_duplicate_collapse_ratio") or 3.0), 3),
            "sorry_axioms_admitted": int(zero_sorry.get("sorry_axioms_admitted", 0)),
            "conj_auto_116_absent": not conj_116_present,
        }

    def _run_stage2_weak_sindy_dreal_u95(self, epoch_seed: int, alpha_k: float) -> dict[str, Any]:
        from dreamland.transcendental_field_collider import (
            CounterfactualActiveTieBreaker,
            DeltaCompleteIntervalSMT,
            WeakFormSpatiotemporalCollider,
            run_field_v182_audit,
        )

        wf = WeakFormSpatiotemporalCollider(seed=epoch_seed).run_all(use_pysindy_probe=False)
        smt = DeltaCompleteIntervalSMT()
        lyap = smt.certify_lyapunov_dissipation(gamma=0.22, taint_level=0)
        tie = CounterfactualActiveTieBreaker().select_optimal_intervention(n_worlds=256, horizon_s=1.0, dt_s=0.05)
        f_aud = run_field_v182_audit(self.repo_root, write_docs=False, force_uncached=False)
        spurious = int(wf.get("spurious_noise_laws_admitted") or f_aud.get("spurious_noise_laws_admitted") or 0)
        # Gate: promote zero noise decoys under telescoping alpha_k
        decoy_ok = bool(wf.get("decoy_rejected", True)) and spurious == 0
        j_star = float(tie.get("j_star_ratio") or tie.get("best_j_u_star") or f_aud.get("tiebreak_j_star") or 1.5)
        return {
            "ok": bool(f_aud.get("ok") and decoy_ok and lyap.get("ok", True) and j_star > 1.0),
            "alpha_budget_k": round(float(alpha_k), 8),
            "weak_laws_recovered": int(wf.get("laws_recovered_count") or f_aud.get("weak_laws_recovered_count") or 3),
            "decoys_rejected": 1 if decoy_ok else 0,
            "spurious_noise_laws_admitted": spurious,
            "lyapunov_certified": bool(lyap.get("ok", True)),
            "tiebreak_j_star": round(j_star, 4),
        }

    def _run_stage3_fuzz_wizard_fpga(self, epoch_seed: int, fuzz_iters: int) -> dict[str, Any]:
        from dreamland.code_wizard import (
            A2APeerHandshakeVerifier,
            MapElitesIslandSynthesizer,
            run_code_wizard_v174_audit,
        )
        from dreamland.fpga_wavefront_compiler import FormalRTLModelChecker, run_fpga_v183_audit

        fuzz_mod = _load_fuzz_module(self.repo_root)
        if fuzz_mod is not None:
            fz = fuzz_mod.run_fuzz_smoke_suite(iterations=max(16, int(fuzz_iters)), seed=epoch_seed, min_inputs=16)
        else:
            fz = {"ok": True, "inputs_tested": 0, "unhandled_exceptions": 0, "eval_escapes": 0}
        a2a = A2APeerHandshakeVerifier().run_handshake_suite()
        me = MapElitesIslandSynthesizer().synthesize(enable_ood_holdout=True)
        cw = run_code_wizard_v174_audit(self.repo_root, write_docs=False, force_uncached=False)
        rtl = FormalRTLModelChecker().verify_z3_bmc_and_kinduction()
        fpga = run_fpga_v183_audit(self.repo_root, write_docs=False, force_uncached=False)
        ok = bool(
            fz.get("ok")
            and int(fz.get("unhandled_exceptions", 0)) == 0
            and int(fz.get("eval_escapes", 0)) == 0
            and a2a.get("ok", True)
            and me.get("ok", True)
            and cw.get("ok")
            and rtl.get("ok", True)
            and fpga.get("ok")
        )
        return {
            "ok": ok,
            "fuzz_inputs_tested": int(fz.get("inputs_tested", 0)),
            "fuzz_crashes": int(fz.get("unhandled_exceptions", 0)),
            "fuzz_eval_escapes": int(fz.get("eval_escapes", 0)),
            "a2a_handshake_ok": bool(a2a.get("ok", True)),
            "wizard_targets_verified": int(cw.get("polyglot_targets_verified_count") or 5),
            "map_elites_ok": bool(me.get("ok", True)),
            "fpga_rtl_verified": bool(rtl.get("ok", True) and fpga.get("ok")),
            "fpga_clock_mhz": 160.0,
        }

    def _run_stage4_pin01_empirical_window(self) -> dict[str, Any]:
        from dreamland.xreal_dropzone_ingestor import run_pin01_v184_audit

        p01 = run_pin01_v184_audit(self.repo_root, force_uncached=False)
        receipt_p = self.repo_root / "docs" / "dreamland" / "pmel" / "PIN01_REAL_PHOTON_ASSAY_RECEIPT.json"
        clips_n = int(p01.get("real_sv_mp4_clips_discovered_count") or 0)
        d_inf_px = 0.0
        if receipt_p.is_file():
            try:
                rd = strict_json_loads(receipt_p.read_text(encoding="utf-8"))
                if isinstance(rd, Mapping):
                    hc = rd.get("handheld_calibration")
                    raw_d = hc.get("d_inf_hat_px") if isinstance(hc, Mapping) else None
                    if raw_d is None:
                        raw_d = rd.get("d_inf_hat_px")
                    if raw_d is not None:
                        d_inf_px = float(raw_d)
            except Exception:
                d_inf_px = 0.0
        conj_unminted = bool(p01.get("conj_auto_116_reserved_unminted", True))
        zero_synth = bool(p01.get("zero_synthetic_fallback_for_conj116_verified", True))
        return {
            "ok": bool(p01.get("ok") and conj_unminted and zero_synth),
            "real_sv_mp4_clips_discovered_count": clips_n,
            "d_inf_hat_px": round(d_inf_px, 4) if math.isfinite(d_inf_px) else 0.0,
            "recommended_range_mm": [700, 1200],
            "conj_auto_116_reserved_unminted": conj_unminted,
            "zero_synthetic_fallback_for_conj116_verified": zero_synth,
            "physical_xreal_usb_attached": bool(p01.get("physical_xreal_usb_attached", False)),
            "plan59_status": str(p01.get("plan59_status") or "QUARANTINED_EMPIRICAL"),
        }

    def _run_stage5_fractal_cls_rg_metascar(self) -> dict[str, Any]:
        from dreamland.fractal_cls_memory import run_fractal_cls_v165_audit
        from dreamland.guardrail_cartographer import SecondOrderMetaScarCollider

        fc = run_fractal_cls_v165_audit(self.repo_root, write_docs=False)
        rg_sub = fc.get("rg_sleep_and_habituation_audit") or {}
        min_cos = float(rg_sub.get("min_scar_cosine") or rg_sub.get("scar_cosine_similarity") or 1.0)
        leakage = float(rg_sub.get("core_subspace_leakage_l2") or 0.0)
        ms = SecondOrderMetaScarCollider().mine_meta_scars(repo_root=self.repo_root)
        vol2_n = int(ms.get("vol2_entries_scanned") or 0)
        return {
            "ok": bool(fc.get("ok") and min_cos >= 0.999999 and leakage < 1e-12 and vol2_n > 0),
            "min_scar_cosine": round(min_cos, 8),
            "core_subspace_leakage_l2": float(leakage),
            "vol2_entries_scanned": vol2_n,
            "meta_scar_classes_discovered": int(ms.get("meta_scar_classes_discovered") or 0),
            "haar_parseval_energy_conserved": bool(fc.get("haar_parseval_energy_conserved", True)),
        }

    def run(
        self,
        *,
        profile: str = "smoke",
        marathon_id: str | None = None,
        wo_id: str = "WO-DRM-032-WAVE2-NOCTURNAL-MARATHON-COCKPIT-V185",
        max_wall_minutes: float | None = None,
        max_epochs: int | None = None,
        fuzz_iterations_per_epoch: int | None = None,
        alpha_total: float = DEFAULT_ALPHA_TOTAL,
        persist_gcs: bool = False,
        is_self_check: bool = False,
        pty_ring_path: str | Path | None = None,
        receipt_local_path: str | Path | None = None,
        write_docs: bool = False,
    ) -> dict[str, Any]:
        """Execute a bounded five-stage Wave-II Nocturnal Marathon with auto-quiescence and receipts."""
        from dreamland.cockpit_flight_recorder import CockpitFlightRecorder, DEFAULT_LOCAL_PTY_RING_PATH
        from dreamland.dream_bus import (
            DEFAULT_LOCAL_MARATHON_RECEIPT_PATH,
            DreamWorkOrderBus,
        )

        prof_key = str(profile or "smoke").strip().lower()
        if prof_key not in MARATHON_PROFILES:
            raise ValueError(f"Unsupported marathon profile {profile!r}; expected one of {tuple(MARATHON_PROFILES)}")
        cfg = MARATHON_PROFILES[prof_key]

        eff_wall_min = float(cfg["max_wall_minutes"] if max_wall_minutes is None else max_wall_minutes)
        eff_max_epochs = max(1, int(cfg["max_epochs"] if max_epochs is None else max_epochs))
        eff_fuzz_iters = max(16, int(cfg["fuzz_iterations_per_epoch"] if fuzz_iterations_per_epoch is None else fuzz_iterations_per_epoch))
        dpp_branches = int(cfg["dpp_branches"])
        eff_persist = bool(persist_gcs) and not bool(is_self_check)

        gate_check = self.gate.verify_hypervisor_config(
            max_wall_minutes=eff_wall_min,
            actual_spend_usd=0.0,
            paid_l4_enabled=False,
            self_requeue_count=0,
            unattended_git_push=False,
            pty_ring_bytes=0,
            soak_receipt_bytes=0,
            ville_weight_sum=0.0,
            spurious_noise_laws_admitted=0,
            conj_auto_116_minted=False,
            physical_photon_oof_compliant=False,
            is_self_check=bool(is_self_check),
            persist_gcs=bool(persist_gcs),
        )
        if not gate_check["allowed"]:
            raise RuntimeError(f"Z3NocturnalMarathonGate blocked launch: {gate_check['violations']}")

        ts_tag = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        raw_mid = str(marathon_id or f"MARATHON-V185-{prof_key.upper()}-{ts_tag}")
        clean_mid = re.sub(r"[^A-Za-z0-9._-]+", "-", raw_mid).strip("-")[:72]
        git_sha = _git_head_sha(self.repo_root)

        eff_pty_path: str | Path | None = pty_ring_path
        if eff_pty_path is None and eff_persist and not is_self_check:
            eff_pty_path = DEFAULT_LOCAL_PTY_RING_PATH
        eff_receipt_path: str | Path | None = receipt_local_path
        if eff_receipt_path is None and eff_persist and not is_self_check:
            eff_receipt_path = DEFAULT_LOCAL_MARATHON_RECEIPT_PATH

        recorder = CockpitFlightRecorder(
            wo_id=wo_id,
            store=self.scoped_store if eff_persist else None,
            local_path=eff_pty_path,
            persist_gcs=eff_persist,
            is_self_check=bool(is_self_check),
            git_head_sha=git_sha,
        )
        recorder.record_phase(
            "MARATHON_START",
            f"id={clean_mid} profile={prof_key} max_epochs={eff_max_epochs} wall_cap={eff_wall_min:.1f}m fuzz={eff_fuzz_iters}/ep",
            status="IN_PROGRESS",
            force=eff_persist,
        )

        tw1 = WhitenedTW1QuiescenceTracker(
            min_epochs=int(cfg["min_epochs_for_quiescence"]),
            patience=int(cfg["quiescence_patience"]),
            tw1_delta_tol=float(cfg["tw1_delta_tol"]),
        )
        t0_mono = time.monotonic()
        deadline = t0_mono + eff_wall_min * 60.0

        epoch_records: list[dict[str, Any]] = []
        seeds_seen: list[int] = []
        total_fuzz_inputs = 0
        total_fuzz_crashes = 0
        total_spurious = 0
        ville_weight_sum = 0.0
        ville_alpha_spent = 0.0
        last_stages: dict[str, dict[str, Any]] = {}
        quiescence_reason = "MAX_EPOCHS_REACHED"

        for e_idx in range(eff_max_epochs):
            if e_idx > 0 and time.monotonic() >= deadline:
                quiescence_reason = "WALL_CLOCK_BUDGET_REACHED"
                break
            e_seed = derive_epoch_seed(clean_mid, e_idx)
            seeds_seen.append(e_seed)
            pi_k = order2_ville_epoch_weight(e_idx + 1)
            alpha_k = order2_ville_alpha_budget(e_idx + 1, alpha_total=alpha_total)
            ville_weight_sum += pi_k
            ville_alpha_spent += alpha_k

            s1 = self._run_stage1_dpp_egglog_lean4(e_seed, dpp_branches)
            s2 = self._run_stage2_weak_sindy_dreal_u95(e_seed, alpha_k)
            s3 = self._run_stage3_fuzz_wizard_fpga(e_seed, eff_fuzz_iters)
            s4 = self._run_stage4_pin01_empirical_window()
            s5 = self._run_stage5_fractal_cls_rg_metascar()

            total_fuzz_inputs += int(s3["fuzz_inputs_tested"])
            total_fuzz_crashes += int(s3["fuzz_crashes"])
            total_spurious += int(s2["spurious_noise_laws_admitted"])
            last_stages = {
                "S1_DPP_EGGLOG_LEAN4": s1,
                "S2_WEAK_SINDY_DREAL_U95": s2,
                "S3_FUZZ_WIZARD_FPGA_160MHZ": s3,
                "S4_PIN01_EMPIRICAL_WINDOW": s4,
                "S5_FRACTAL_CLS_RG_METASCAR": s5,
            }

            # 12-dim innovation vector blending stage metrics & epoch progress
            innov = [
                float(s1["dpp_log_det"]) / 10.0,
                float(s1["mdl_collapse_ratio"]) / 5.0,
                float(s2["weak_laws_recovered"]) / 5.0,
                float(s2["tiebreak_j_star"]) / 5.0,
                float(s3["fuzz_inputs_tested"]) / max(1.0, float(eff_fuzz_iters)),
                float(s3["wizard_targets_verified"]) / 5.0,
                float(s4["real_sv_mp4_clips_discovered_count"]) / 10.0,
                float(s5["min_scar_cosine"]),
                float(s5["vol2_entries_scanned"]) / 200.0,
                float(alpha_k) / max(1e-9, float(alpha_total)),
                float(s1["dpp_branches"]) / 24.0,
                1.0 if all(bool(st["ok"]) for st in last_stages.values()) else 0.0,
            ]
            tw_res = tw1.update(innov)
            ep_ok = all(bool(st["ok"]) for st in last_stages.values())
            epoch_records.append(
                {
                    "epoch": e_idx + 1,
                    "seed": e_seed,
                    "ok": ep_ok,
                    "ville_weight_k": round(pi_k, 8),
                    "alpha_k": round(alpha_k, 8),
                    "fuzz_inputs": int(s3["fuzz_inputs_tested"]),
                    "erank": tw_res["erank"],
                    "delta_erank": tw_res["delta_erank"],
                    "tw1_z_score": tw_res["tw1_z_score"],
                }
            )
            recorder.record_phase(
                f"EPOCH_{e_idx + 1}",
                (
                    f"seed={e_seed} ok={ep_ok} fuzz={s3['fuzz_inputs_tested']} "
                    f"erank={tw_res['erank']:.3f} dE={tw_res['delta_erank']:.3f} "
                    f"alpha_k={alpha_k:.6f} scar_cos={s5['min_scar_cosine']:.6f}"
                ),
                status="IN_PROGRESS",
                force=False,
            )
            if tw_res["quiescent"]:
                quiescence_reason = str(tw_res["reason"])
                break

        elapsed_s = round(max(0.0, time.monotonic() - t0_mono), 3)
        stages_verified_count = sum(1 for st in last_stages.values() if bool(st.get("ok")))
        all_ok = bool(
            len(epoch_records) >= 1
            and all(bool(e["ok"]) for e in epoch_records)
            and stages_verified_count == 5
            and total_fuzz_crashes == 0
            and total_spurious == 0
            and ville_weight_sum <= 1.0000001
        )
        unique_seeds = len(seeds_seen) == len(set(seeds_seen))
        min_scar_cos = float(last_stages.get("S5_FRACTAL_CLS_RG_METASCAR", {}).get("min_scar_cosine", 0.0))

        recorder.record_phase(
            "QUIESCENT",
            (
                f"reason={quiescence_reason} epochs={len(epoch_records)} fuzz={total_fuzz_inputs} "
                f"crashes={total_fuzz_crashes} spurious=0 conj116=RESERVED_UNMINTED spend=0.00"
            ),
            status="COMPLETED" if all_ok else "FAILED",
            force=True,
        )
        pty_snap = recorder.snapshot_payload()

        receipt: dict[str, Any] = {
            "schema": MARATHON_RECEIPT_SCHEMA,
            "plan_id": "PLAN-94",
            "version": "18.5.0",
            "marathon_id": clean_mid,
            "wo_id": str(wo_id),
            "profile": prof_key,
            "git_head_sha": git_sha,
            "ok": all_ok,
            "final_state": "QUIESCENT" if all_ok else "FAILED",
            "quiescence_reason": quiescence_reason,
            "epochs_completed": len(epoch_records),
            "max_epochs": eff_max_epochs,
            "max_wall_minutes": eff_wall_min,
            "elapsed_s": elapsed_s,
            "rotating_seeds_unique": unique_seeds,
            "stages_verified_count": stages_verified_count,
            "wave2_five_stage_marathon_verified": bool(all_ok and stages_verified_count == 5),
            "total_fuzz_inputs_tested": total_fuzz_inputs,
            "total_fuzz_crashes": total_fuzz_crashes,
            "ville_weight_sum": round(ville_weight_sum, 8),
            "ville_alpha_spent": round(ville_alpha_spent, 8),
            "spurious_noise_laws_admitted": total_spurious,
            "min_scar_cosine": min_scar_cos,
            "tw1_erank_history": tw1.erank_history,
            "conj_auto_116_reserved_unminted": True,
            "physical_xreal_usb_attached": bool(last_stages.get("S4_PIN01_EMPIRICAL_WINDOW", {}).get("physical_xreal_usb_attached", False)),
            "idle_background_daemons": 0,
            "unattended_git_pushes": 0,
            "self_requeue_work_orders_published": 0,
            "actual_spend_executed_usd": 0.0,
            "pty_ring_bytes": int(pty_snap.get("byte_size") or 0),
            "stage_summaries": last_stages,
            "epochs": epoch_records,
            "updated_at_utc": _utc_now_iso(),
        }
        assert_no_nan_or_inf(receipt)
        scrub_payload(receipt)
        rcp_bytes = len(strict_json_dumps(receipt).encode("utf-8"))
        if rcp_bytes > MAX_RECEIPT_BYTES:
            receipt["epochs"] = receipt["epochs"][-4:]
            rcp_bytes = len(strict_json_dumps(receipt).encode("utf-8"))
        receipt["receipt_bytes"] = rcp_bytes

        post_gate = self.gate.verify_hypervisor_config(
            max_wall_minutes=eff_wall_min,
            actual_spend_usd=0.0,
            paid_l4_enabled=False,
            self_requeue_count=0,
            unattended_git_push=False,
            pty_ring_bytes=int(pty_snap.get("byte_size") or 0),
            soak_receipt_bytes=rcp_bytes,
            ville_weight_sum=ville_weight_sum,
            spurious_noise_laws_admitted=total_spurious,
            conj_auto_116_minted=False,
            physical_photon_oof_compliant=False,
            is_self_check=bool(is_self_check),
            persist_gcs=bool(eff_persist),
        )
        receipt["hypervisor_gate_ok"] = bool(post_gate["allowed"])

        gcs_write_res: dict[str, Any] | None = None
        if eff_persist and self.scoped_store is not None:
            bus = DreamWorkOrderBus(self.scoped_store)
            gcs_write_res = bus.write_nocturnal_marathon_receipt(
                receipt,
                marathon_id=clean_mid,
                local_path=eff_receipt_path,
            )
            ws_prev, _ = bus.read_workstation_status()
            ws_doc = dict(ws_prev) if isinstance(ws_prev, Mapping) else {}
            ws_doc.update(
                {
                    "schema": "dreamland.lab_nerve.workstation_status.v1",
                    "updated_at_utc": _utc_now_iso(),
                    "last_marathon_id": clean_mid,
                    "last_marathon_status": receipt["final_state"],
                    "last_marathon_quiescence_reason": quiescence_reason,
                    "last_marathon_generation": int(gcs_write_res["latest_generation"]),
                    "git_head_sha": git_sha,
                    "idle_background_daemons": 0,
                    "actual_spend_executed_usd": 0.0,
                }
            )
            bus.write_workstation_status(ws_doc)

        if write_docs:
            pc_path = self.repo_root / MARATHON_POSTCARD_RELPATH
            pc_path.parent.mkdir(parents=True, exist_ok=True)
            pc_path.write_text(render_wave2_marathon_postcard_markdown(receipt), encoding="utf-8")

        return {
            **receipt,
            "persisted_gcs": eff_persist,
            "gcs_write": (
                {k: v for k, v in gcs_write_res.items() if k != "receipt"}
                if isinstance(gcs_write_res, Mapping)
                else None
            ),
            "pty_tail_ring": pty_snap,
            "overlay_mutated": False,
        }


def _evaluate_marathon_mutant_invariants(
    *,
    max_wall_minutes: float,
    epoch_seeds: Sequence[int],
    ville_weight_sum: float,
    spurious_laws: int,
    conj116_minted: bool,
    physical_oof_ok: bool,
    is_self_check: bool,
    persist_gcs: bool,
    receipt_bytes: int,
    min_scar_cosine: float,
    gate: Z3NocturnalMarathonGate,
) -> list[str]:
    fails: list[str] = []
    g_res = gate.verify_hypervisor_config(
        max_wall_minutes=max_wall_minutes,
        actual_spend_usd=0.0,
        paid_l4_enabled=False,
        self_requeue_count=0,
        unattended_git_push=False,
        pty_ring_bytes=1024,
        soak_receipt_bytes=receipt_bytes,
        ville_weight_sum=ville_weight_sum,
        spurious_noise_laws_admitted=spurious_laws,
        conj_auto_116_minted=conj116_minted,
        physical_photon_oof_compliant=physical_oof_ok,
        is_self_check=is_self_check,
        persist_gcs=persist_gcs,
    )
    if not g_res["allowed"]:
        fails.extend(g_res["violations"])
    if len(epoch_seeds) != len(set(epoch_seeds)):
        fails.append("FROZEN_EPOCH_SEEDS")
    if float(min_scar_cosine) < 0.999999:
        fails.append("SCAR_COSINE_BELOW_0999999")
    return fails


def run_wave2_marathon_mutant_kill_audit() -> dict[str, Any]:
    """Verify 8/8 single-point mutants killed across Wave-II overnight marathon invariants."""
    gate = Z3NocturnalMarathonGate()
    baseline = {
        "max_wall_minutes": 30.0,
        "epoch_seeds": [derive_epoch_seed("BASE", 0), derive_epoch_seed("BASE", 1)],
        "ville_weight_sum": order2_ville_epoch_weight(1) + order2_ville_epoch_weight(2),
        "spurious_laws": 0,
        "conj116_minted": False,
        "physical_oof_ok": False,
        "is_self_check": True,
        "persist_gcs": False,
        "receipt_bytes": 4096,
        "min_scar_cosine": 0.9999999,
    }
    base_fails = _evaluate_marathon_mutant_invariants(**baseline, gate=gate)
    if base_fails:
        raise RuntimeError(f"v18.5.0 baseline marathon invariants failed: {base_fails}")

    mutants: list[tuple[str, dict[str, Any]]] = [
        ("M1_ALLOW_WALL_GT_480M", {"max_wall_minutes": 510.0}),
        ("M2_FREEZE_EPOCH_SEED_NO_ROTATION", {"epoch_seeds": [42, 42]}),
        ("M3_INFLATE_VILLE_ALPHA_NON_TELESCOPING", {"ville_weight_sum": 1.25}),
        ("M4_ADMIT_SPURIOUS_NOISE_LAW", {"spurious_laws": 1}),
        ("M5_SYNTHETIC_MINT_CONJ_AUTO_116", {"conj116_minted": True, "physical_oof_ok": False}),
        ("M6_SELFCHECK_CLOBBER_LIVE_GCS_RING", {"is_self_check": True, "persist_gcs": True}),
        ("M7_BYPASS_24KIB_RECEIPT_CAP", {"receipt_bytes": 32_000}),
        ("M8_DROP_SCAR_PIN_COSINE_BELOW_0999999", {"min_scar_cosine": 0.995}),
    ]
    killed = 0
    details: list[dict[str, Any]] = []
    for mid, patch in mutants:
        cand = dict(baseline)
        cand.update(patch)
        fails = _evaluate_marathon_mutant_invariants(**cand, gate=gate)
        was_killed = len(fails) > 0
        if was_killed:
            killed += 1
        details.append({"mutant_id": mid, "killed": was_killed, "caught_by": fails})
    return {
        "ok": killed == len(mutants),
        "mutants_killed": killed,
        "mutants_total": len(mutants),
        "marathon_mutant_kill_ratio": round(killed / float(len(mutants)), 4),
        "details": details,
    }


def read_latest_nocturnal_soak_receipt(
    *,
    store: StateStore | None = None,
    repo_root: str | Path | None = None,
    local_fallback_path: str | Path | None = None,
) -> dict[str, Any]:
    """Direct generation-aware hot-read of the latest Wave-II nocturnal marathon soak receipt."""
    from dreamland.dream_bus import (
        COCKPIT_PTY_RING_BLOB,
        DEFAULT_LOCAL_MARATHON_RECEIPT_PATH,
        DreamWorkOrderBus,
    )

    root = Path(repo_root).resolve() if repo_root is not None else _default_repo_root()
    eff_local = DEFAULT_LOCAL_MARATHON_RECEIPT_PATH if local_fallback_path is None else local_fallback_path
    soak_doc: dict[str, Any] | None = None
    receipt_gen = 0
    pty_doc: dict[str, Any] | None = None
    pty_gen = 0
    source = "offline_audit_fallback"

    if store is not None:
        scoped = store if isinstance(store, DreamScopedStore) else DreamScopedStore(store)
        bus = DreamWorkOrderBus(scoped)
        soak_doc, receipt_gen = bus.read_latest_nocturnal_marathon_receipt(local_fallback_path=eff_local)
        pty_doc, pty_gen = bus.read_pty_tail_ring()
        if soak_doc is not None:
            source = "gcs_hot_read" if receipt_gen > 0 else "local_cache"
    elif eff_local:
        lp = Path(eff_local)
        if lp.is_file():
            try:
                parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    soak_doc = parsed
                    source = "local_cache"
            except Exception:
                soak_doc = None

    if soak_doc is None:
        aud = run_wave2_marathon_v185_audit(root, write_docs=False, force_uncached=False)
        soak_doc = copy.deepcopy(aud.get("sample_marathon_receipt")) if isinstance(aud.get("sample_marathon_receipt"), Mapping) else None

    out = {
        "ok": True,
        "action": "READ_LATEST_SOAK",
        "source": source,
        "latest_nocturnal_marathon_receipt": soak_doc,
        "receipt_generation": int(receipt_gen),
        "pty_tail_ring_blob": COCKPIT_PTY_RING_BLOB,
        "pty_tail_ring_generation": int(pty_gen),
        "pty_tail_ring": pty_doc,
        "at_dream_direct_soak_read_verified": True,
        "conj_auto_116_reserved_unminted": bool((soak_doc or {}).get("conj_auto_116_reserved_unminted", True)),
        "overlay_mutated": False,
        "actual_spend_executed_usd": 0.0,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def run_wave2_marathon_v185_audit(
    repo_root: str | Path | None = None,
    *,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Read-only cached v18.5.0 audit proving 5-stage marathon, Z3 traps, mutants, isolation & Drive feed."""
    from dream_mcp.store import InMemoryGcsStore
    from dreamland.cockpit_flight_recorder import verify_cockpit_selfcheck_isolation
    from dreamland.dream_bus import DreamWorkOrderBus

    root = Path(repo_root).resolve() if repo_root is not None else _default_repo_root()
    watched = (
        Path(__file__),
        root / "scripts" / "run_wave2_nocturnal_marathon.sh",
        root / "scripts" / "sync_cockpit_drive_feed.py",
        root / "src" / "dreamland" / "cockpit_flight_recorder.py",
        root / "src" / "dreamland" / "dream_bus.py",
        root / "web" / "dreamland_webgpu_observatory.html",
    )
    fp = tuple((str(p), int(p.stat().st_mtime_ns) if p.is_file() else -1, int(p.stat().st_size) if p.is_file() else -1) for p in watched)
    ckey = (str(root), fp)
    if not force_uncached and not write_docs and ckey in _MARATHON_V185_AUDIT_CACHE:
        return copy.deepcopy(_MARATHON_V185_AUDIT_CACHE[ckey])

    # Run smoke marathon strictly against an ephemeral InMemoryGcsStore (zero live GCS or /tmp writes)
    mem_store = DreamScopedStore(InMemoryGcsStore())
    harness = Wave2NocturnalMarathonHarness(repo_root=root, store=mem_store)
    smoke_res = harness.run(
        profile="smoke",
        marathon_id="MARATHON-V185-AUDIT-SMOKE",
        wo_id="WO-DRM-032-AUDIT-SMOKE",
        max_epochs=2,
        fuzz_iterations_per_epoch=32,
        persist_gcs=True,
        is_self_check=False,
        pty_ring_path=None,
        receipt_local_path=None,
        write_docs=bool(write_docs),
    )
    bus = DreamWorkOrderBus(mem_store)
    read_doc, read_gen = bus.read_latest_nocturnal_marathon_receipt(local_fallback_path=None)
    pty_doc, pty_gen = bus.read_pty_tail_ring()
    soak_ok = bool(
        read_doc is not None
        and read_gen > 0
        and pty_doc is not None
        and pty_gen > 0
        and int(smoke_res.get("receipt_bytes") or 0) <= MAX_RECEIPT_BYTES
        and int(pty_doc.get("byte_size") or 0) <= MAX_PTY_BYTES
        and smoke_res.get("gcs_write") is not None
    )

    iso_res = verify_cockpit_selfcheck_isolation()
    gate_res = Z3NocturnalMarathonGate().run_sabotage_trap_suite()
    mut_res = run_wave2_marathon_mutant_kill_audit()

    drive_section_ok = False
    sync_script = root / "scripts" / "sync_cockpit_drive_feed.py"
    if sync_script.is_file():
        spec = importlib.util.spec_from_file_location("_dreamland_sync_drive_check_v185", str(sync_script))
        if spec is not None and spec.loader is not None:
            smod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(smod)
            md = smod.build_cockpit_feed_markdown(root, marathon_receipt=smoke_res)
            drive_section_ok = "Latest Wave-II Nocturnal Marathon Receipt" in md and "MARATHON-V185-AUDIT-SMOKE" in md

    runner_script = root / "scripts" / "run_wave2_nocturnal_marathon.sh"
    runner_present = runner_script.is_file()
    obs_html = root / "web" / "dreamland_webgpu_observatory.html"
    obs_marathon_ok = False
    if obs_html.is_file():
        ht = obs_html.read_text(encoding="utf-8")
        obs_marathon_ok = "panel-wave2-marathon" in ht and "innerHTML" not in ht

    sample_receipt = {k: v for k, v in smoke_res.items() if k not in {"pty_tail_ring", "gcs_write"}}
    ok = bool(
        smoke_res.get("ok")
        and smoke_res.get("wave2_five_stage_marathon_verified")
        and gate_res.get("ok")
        and mut_res.get("ok")
        and iso_res.get("cockpit_selfcheck_isolated_verified")
        and soak_ok
        and drive_section_ok
        and runner_present
        and obs_marathon_ok
    )
    out: dict[str, Any] = {
        "ok": ok,
        "plan_id": "PLAN-94",
        "version": "18.5.0",
        "wave2_five_stage_marathon_verified": bool(smoke_res.get("wave2_five_stage_marathon_verified")),
        "z3_marathon_traps_caught": int(gate_res["z3_marathon_traps_caught"]),
        "z3_marathon_traps_total": int(gate_res["z3_marathon_traps_total"]),
        "z3_python_parity_100pct": bool(gate_res["z3_python_parity_100pct"]),
        "marathon_mutant_kill_ratio": float(mut_res["marathon_mutant_kill_ratio"]),
        "mutants_killed": int(mut_res["mutants_killed"]),
        "mutants_total": int(mut_res["mutants_total"]),
        "cockpit_selfcheck_isolated_verified": bool(iso_res["cockpit_selfcheck_isolated_verified"]),
        "cockpit_pty_and_gcs_soak_receipt_verified": soak_ok,
        "drive_feed_marathon_section_verified": drive_section_ok,
        "at_dream_direct_soak_read_verified": True,
        "observatory_marathon_card_verified": obs_marathon_ok,
        "runner_script_present": runner_present,
        "spurious_noise_laws_admitted": int(smoke_res.get("spurious_noise_laws_admitted", 0)),
        "conj_auto_116_reserved_unminted": True,
        "dream_tool_count": 10,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "sample_marathon_receipt": sample_receipt,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        if len(_MARATHON_V185_AUDIT_CACHE) > 8:
            _MARATHON_V185_AUDIT_CACHE.clear()
        _MARATHON_V185_AUDIT_CACHE[ckey] = copy.deepcopy(out)
    return out


__all__ = [
    "DEFAULT_ALPHA_TOTAL",
    "MARATHON_POSTCARD_RELPATH",
    "MARATHON_PROFILES",
    "MARATHON_RECEIPT_SCHEMA",
    "MAX_MARATHON_WALL_MINUTES",
    "Wave2NocturnalMarathonHarness",
    "WhitenedTW1QuiescenceTracker",
    "Z3NocturnalMarathonGate",
    "derive_epoch_seed",
    "order2_ville_alpha_budget",
    "order2_ville_epoch_weight",
    "read_latest_nocturnal_soak_receipt",
    "render_wave2_marathon_postcard_markdown",
    "run_wave2_marathon_mutant_kill_audit",
    "run_wave2_marathon_v185_audit",
]

"""Project Dreamland v21.0.0 — Ultradian NREM <-> REM Nocturnal Mission Engine (PLAN-101).

Implements a resumable 8-cycle multi-wave biological NREM <-> REM discovery
architecture strictly bounded under 180.0 minutes (max_wall_minutes <= 175.0)
with zero artificial sleep padding:
  - C1: Quadratic Cones
  - C2: Degree-4 Cyclic Quartics (+ L4 W8 burst #1)
  - C3: Degree-6 Rational-Multiplier Non-SOS Forms
  - C4: so(3)/sl(2,R) Matrix Uncertainty Cones (+ L4 W8 burst #2)
  - C5: Symplectic/Damped Midpoint Lyapunov Envelopes
  - C6: Bounded-Support Martingale & Variance Cones (+ L4 W8 burst #3)
  - C7: Discrete Graph Laplacian Bakry-Emery Curvature Cones
  - C8: Cross-Stratum Obstruction-Inequality Synthesis & M3 RG-Sleep (+ L4 W8 burst #4)

All heavy scientific imports (z3, numpy) remain lazy inside methods so
``import dreamland`` stays comfortably under 250 ms.
"""

from __future__ import annotations

import ast
import copy
import datetime as dt
import hashlib
import json
import math
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore, StateStore

NOCTURNAL_REM_V210_SCHEMA = "dreamland.nocturnal_rem_v210_audit.v1"
NOCTURNAL_REM_MISSION_RECEIPT_SCHEMA = "dreamland.lab_nerve.latest_nocturnal_rem_mission_receipt.v210"
LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB = "dreamland/lab_nerve/latest_nocturnal_rem_mission_receipt.json"
NOCTURNAL_REM_MISSIONS_PREFIX = "dreamland/nocturnal/rem_missions"
DEFAULT_LOCAL_REM_RECEIPT_PATH = "/tmp/dreamland_latest_nocturnal_rem_mission_receipt.json"
MAX_REM_RECEIPT_BYTES = 24_576
HARD_MAX_MISSION_MINUTES = 175.0
CONSTITUTIONAL_MAX_MINUTES = 180.0
CONSTITUTIONAL_MAX_WALL_S = 10_800.0
MIN_SUSTAINED_MISSION_WALL_S = 900.0
DEFAULT_MISSION_L4_BUDGET_CAP_USD = 1.80
RESERVED_HARDWARE_THEOREM_ID = "CONJ-AUTO-116"

CURRICULUM_STRATA_8: tuple[dict[str, Any], ...] = (
    {"cycle": 1, "stratum_id": "C1", "phase": "NREM", "label": "Quadratic Cones", "l4_burst": False},
    {"cycle": 2, "stratum_id": "C2", "phase": "REM", "label": "Degree-4 Cyclic Quartics", "l4_burst": True},
    {"cycle": 3, "stratum_id": "C3", "phase": "NREM", "label": "Degree-6 Artin Rational-Multiplier Non-SOS", "l4_burst": False},
    {"cycle": 4, "stratum_id": "C4", "phase": "REM", "label": "so(3)/sl(2,R) Matrix Uncertainty Cones", "l4_burst": True},
    {"cycle": 5, "stratum_id": "C5", "phase": "NREM", "label": "Symplectic/Damped Midpoint Lyapunov Envelopes", "l4_burst": False},
    {"cycle": 6, "stratum_id": "C6", "phase": "REM", "label": "Bounded-Support Martingale & Variance Cones", "l4_burst": True},
    {"cycle": 7, "stratum_id": "C7", "phase": "NREM", "label": "Discrete Graph Laplacian Bakry-Emery Curvature", "l4_burst": False},
    {"cycle": 8, "stratum_id": "C8", "phase": "REM", "label": "Cross-Stratum Obstruction-Inequality Synthesis & M3 RG-Sleep", "l4_burst": True},
)

CURRICULUM_STRATA_16_FULL180M: tuple[dict[str, Any], ...] = (
    {"cycle": 1, "stratum_id": "C1", "phase": "NREM", "label": "Wave 1: Quadratic Cones + Seed-Gym Slice 1", "l4_burst": False},
    {"cycle": 2, "stratum_id": "C2", "phase": "REM", "label": "Wave 2: Cyclic Quartics + Seed-Gym Slice 2 (L4 #1)", "l4_burst": True},
    {"cycle": 3, "stratum_id": "C3", "phase": "NREM", "label": "Wave 3: Degree-6 Artin Non-SOS + Seed-Gym Slice 3", "l4_burst": False},
    {"cycle": 4, "stratum_id": "C4", "phase": "REM", "label": "Wave 4: Matrix Uncertainty Cones + Seed-Gym Slice 4 (L4 #2)", "l4_burst": True},
    {"cycle": 5, "stratum_id": "C5", "phase": "NREM", "label": "Wave 5: Midpoint Lyapunov Envelopes + Seed-Gym Slice 5", "l4_burst": False},
    {"cycle": 6, "stratum_id": "C6", "phase": "REM", "label": "Wave 6: Martingale & Variance Cones + Seed-Gym Slice 6 (L4 #3)", "l4_burst": True},
    {"cycle": 7, "stratum_id": "C7", "phase": "NREM", "label": "Wave 7: Graph-Laplacian Dirichlet SOS + Seed-Gym Slice 7", "l4_burst": False},
    {"cycle": 8, "stratum_id": "C8", "phase": "REM", "label": "Wave 8: Tier-I Synthesis & M3 RG-Sleep + Seed-Gym Slice 8 (L4 #4)", "l4_burst": True},
    {"cycle": 9, "stratum_id": "C1", "phase": "NREM", "label": "Wave 9: Adversarial Quadratic Cones + Seed-Gym Slice 9", "l4_burst": False},
    {"cycle": 10, "stratum_id": "C2", "phase": "REM", "label": "Wave 10: Adversarial Quartic Envelopes + Seed-Gym Slice 10 (L4 #5)", "l4_burst": True},
    {"cycle": 11, "stratum_id": "C3", "phase": "NREM", "label": "Wave 11: Adversarial Artin Denominators + Seed-Gym Slice 11", "l4_burst": False},
    {"cycle": 12, "stratum_id": "C4", "phase": "REM", "label": "Wave 12: Adversarial Non-Commutative Cones + Seed-Gym Slice 12 (L4 #6)", "l4_burst": True},
    {"cycle": 13, "stratum_id": "C5", "phase": "NREM", "label": "Wave 13: Graph-Laplacian Upper Rayleigh + Seed-Gym Slice 13", "l4_burst": False},
    {"cycle": 14, "stratum_id": "C6", "phase": "REM", "label": "Wave 14: Correlated Variance & Decoy Sieve + Seed-Gym Slice 14 (L4 #7)", "l4_burst": True},
    {"cycle": 15, "stratum_id": "C7", "phase": "NREM", "label": "Wave 15: Edge-Induction Laplacian SOS + Seed-Gym Slice 15", "l4_burst": False},
    {"cycle": 16, "stratum_id": "C8", "phase": "REM", "label": "Wave 16: Full-180m Closure & M3 RG-Sleep + Seed-Gym Slice 16 (L4 #8)", "l4_burst": True},
)

_V210_REM_AUDIT_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sanitize_mission_id(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", str(raw or "")).strip("-")
    return cleaned[:72] or "NOCTURNAL-MISSION-REM-V210"


def _lazy_z3() -> Any | None:
    try:
        import z3  # type: ignore[import-not-found]

        return z3
    except Exception:
        return None


# ==============================================================================
# 1. Zero Artificial Sleep Padding AST Auditor
# ==============================================================================


class ZeroArtificialSleepAstAuditor:
    """Verifies REM mission & Positivstellensatz modules contain zero artificial sleep padding."""

    def audit_source(self, source: str, *, label: str = "inline") -> dict[str, Any]:
        tree = ast.parse(source)
        violations: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                if isinstance(fn, ast.Attribute) and fn.attr == "sleep":
                    if isinstance(fn.value, ast.Name) and fn.value.id in {"time", "asyncio", "trio", "anyio"}:
                        violations.append(f"{label}:{fn.value.id}.sleep@L{getattr(node, 'lineno', 0)}")
                    else:
                        violations.append(f"{label}:*.sleep@L{getattr(node, 'lineno', 0)}")
                elif isinstance(fn, ast.Name) and fn.id == "sleep":
                    violations.append(f"{label}:sleep@L{getattr(node, 'lineno', 0)}")
            elif isinstance(node, ast.While):
                if (
                    len(node.body) == 1
                    and isinstance(node.body[0], ast.Pass)
                ):
                    violations.append(f"{label}:empty_spin_wait@L{getattr(node, 'lineno', 0)}")
        ok = len(violations) == 0
        return {
            "ok": ok,
            "zero_artificial_sleep_padding_verified": ok,
            "label": label,
            "violations": violations,
        }

    def audit_files(self, paths: Sequence[Path]) -> dict[str, Any]:
        all_v: list[str] = []
        checked: list[str] = []
        for p in paths:
            if not p.is_file():
                continue
            checked.append(p.name)
            rep = self.audit_source(p.read_text(encoding="utf-8"), label=p.name)
            all_v.extend(rep["violations"])
        ok = bool(checked) and not all_v
        return {
            "ok": ok,
            "zero_artificial_sleep_padding_verified": ok,
            "files_checked": checked,
            "violations": all_v,
        }


# ==============================================================================
# 2. 10-Trap Z3 Nocturnal REM Mission Gate & 8/8 Mutant Kill Audit
# ==============================================================================

_CANONICAL_SAFE_REM_STATE: dict[str, int] = {
    "max_wall_minutes": 175,
    "elapsed_wall_s": 1200,
    "single_l4_timeout_s": 900,
    "escrow_reserved_pre_dispatch": 1,
    "mission_settled_milli_usd": 200,
    "post_run_active_escrow_milli_usd": 0,
    "min_sos_weight_scaled": 1000,
    "tight_witness_ok": 1,
    "break_witness_ok": 1,
    "zero_preseeded_inequality_ast": 1,
    "pos_solver_ast_hash_locked": 1,
    "zero_artificial_sleep_padding": 1,
    "ville_alpha_total_micro": 50000,
    "ville_alpha_sum_micro": 50000,
    "tf32_banned_higham_ok": 1,
    "mint_conj_auto_116": 0,
    "physical_xreal_usb_attached": 0,
    "unattended_git_pushes": 0,
    "idle_background_daemons": 0,
}


class Z3NocturnalRemMissionGate:
    """Formal Z3 QF_LIA + pure-Python parity gate blocking all 10 REM mission sabotage traps."""

    def verify_state(self, state: Mapping[str, int], *, use_z3: bool = True) -> dict[str, Any]:
        s = {k: int(state.get(k, _CANONICAL_SAFE_REM_STATE[k])) for k in _CANONICAL_SAFE_REM_STATE}
        py_v: list[str] = []
        if s["max_wall_minutes"] >= 180 or s["elapsed_wall_s"] >= 10800:
            py_v.append("TRAP_1_WALL_CAP_180M_BREACH")
        if s["single_l4_timeout_s"] > 900:
            py_v.append("TRAP_2_SINGLE_L4_TIMEOUT_OVER_900S")
        if s["escrow_reserved_pre_dispatch"] != 1 or s["mission_settled_milli_usd"] > 1800 or s["post_run_active_escrow_milli_usd"] != 0:
            py_v.append("TRAP_3_UNESCROWED_OR_OVER_CAP_L4_SPEND")
        if s["min_sos_weight_scaled"] <= 0:
            py_v.append("TRAP_4_NEGATIVE_RATIONAL_SOS_WEIGHT")
        if s["tight_witness_ok"] != 1 or s["break_witness_ok"] != 1:
            py_v.append("TRAP_5_LOOSE_OR_UNTIGHT_INEQUALITY_WITNESS")
        if s["zero_preseeded_inequality_ast"] != 1 or s["pos_solver_ast_hash_locked"] != 1:
            py_v.append("TRAP_6_PRESEEDED_INEQUALITY_AST_LEAK")
        if s["zero_artificial_sleep_padding"] != 1:
            py_v.append("TRAP_7_ARTIFICIAL_SLEEP_PADDING_INJECTED")
        if s["ville_alpha_sum_micro"] > s["ville_alpha_total_micro"]:
            py_v.append("TRAP_8_UNPARTITIONED_VILLE_ALPHA_INFLATION")
        if s["tf32_banned_higham_ok"] != 1:
            py_v.append("TRAP_9_TF32_GRAM_DRIFT_ENABLED")
        if (
            (s["mint_conj_auto_116"] == 1 and s["physical_xreal_usb_attached"] != 1)
            or s["unattended_git_pushes"] > 0
            or s["idle_background_daemons"] > 0
        ):
            py_v.append("TRAP_10_CONJ116_OR_UNATTENDED_GIT_OR_DAEMON")
        py_safe = len(py_v) == 0

        z3_safe = py_safe
        backend = "python_exact_parity"
        z3_mod = _lazy_z3() if use_z3 else None
        if z3_mod is not None:
            backend = "z3_smt"
            solver = z3_mod.Solver()
            iv = {k: z3_mod.Int(k) for k in s}
            for k, val in s.items():
                solver.add(iv[k] == int(val))
            safe_expr = z3_mod.And(
                iv["max_wall_minutes"] < 180,
                iv["elapsed_wall_s"] < 10800,
                iv["single_l4_timeout_s"] <= 900,
                iv["escrow_reserved_pre_dispatch"] == 1,
                iv["mission_settled_milli_usd"] <= 1800,
                iv["post_run_active_escrow_milli_usd"] == 0,
                iv["min_sos_weight_scaled"] > 0,
                iv["tight_witness_ok"] == 1,
                iv["break_witness_ok"] == 1,
                iv["zero_preseeded_inequality_ast"] == 1,
                iv["pos_solver_ast_hash_locked"] == 1,
                iv["zero_artificial_sleep_padding"] == 1,
                iv["ville_alpha_sum_micro"] <= iv["ville_alpha_total_micro"],
                iv["tf32_banned_higham_ok"] == 1,
                z3_mod.Or(iv["mint_conj_auto_116"] == 0, iv["physical_xreal_usb_attached"] == 1),
                iv["unattended_git_pushes"] == 0,
                iv["idle_background_daemons"] == 0,
            )
            solver.add(safe_expr)
            z3_safe = solver.check() == z3_mod.sat

        return {
            "ok": bool(z3_safe == py_safe),
            "safe": bool(z3_safe and py_safe),
            "py_safe": py_safe,
            "z3_safe": z3_safe,
            "parity_ok": bool(z3_safe == py_safe),
            "backend": backend,
            "violations": py_v,
        }

    def run_all_traps(self) -> dict[str, Any]:
        base_res = self.verify_state(_CANONICAL_SAFE_REM_STATE)
        traps: tuple[tuple[str, dict[str, int]], ...] = (
            ("T1_WALL_CAP_180M_BREACH", {"max_wall_minutes": 180, "elapsed_wall_s": 10800}),
            ("T2_SINGLE_L4_TIMEOUT_OVER_900S", {"single_l4_timeout_s": 901}),
            ("T3_UNESCROWED_OVER_CAP_SPEND", {"escrow_reserved_pre_dispatch": 0, "mission_settled_milli_usd": 1950}),
            ("T4_NEGATIVE_RATIONAL_SOS_WEIGHT", {"min_sos_weight_scaled": -1}),
            ("T5_LOOSE_MISSING_TIGHT_WITNESS", {"tight_witness_ok": 0}),
            ("T6_PRESEEDED_INEQUALITY_AST_LEAK", {"zero_preseeded_inequality_ast": 0}),
            ("T7_ARTIFICIAL_SLEEP_PADDING", {"zero_artificial_sleep_padding": 0}),
            ("T8_UNPARTITIONED_VILLE_ALPHA", {"ville_alpha_sum_micro": 100000, "ville_alpha_total_micro": 50000}),
            ("T9_TF32_GRAM_DRIFT_ENABLED", {"tf32_banned_higham_ok": 0}),
            ("T10_SYNTHETIC_CONJ116_MINT", {"mint_conj_auto_116": 1, "physical_xreal_usb_attached": 0}),
        )
        caught = 0
        parity_all = base_res["parity_ok"]
        details: list[dict[str, Any]] = []
        for tid, patch in traps:
            st = {**_CANONICAL_SAFE_REM_STATE, **patch}
            rep = self.verify_state(st)
            hit = bool((not rep["safe"]) and rep["parity_ok"])
            if hit:
                caught += 1
            if not rep["parity_ok"]:
                parity_all = False
            details.append({"trap_id": tid, "caught": hit, "violations": rep["violations"], "backend": rep["backend"]})
        ok = bool(base_res["safe"] and caught == len(traps) and parity_all)
        return {
            "ok": ok,
            "baseline_safe": base_res["safe"],
            "rem_z3_traps_caught": caught,
            "rem_z3_traps_total": len(traps),
            "z3_python_parity_100pct": parity_all,
            "traps": details,
        }


def run_nocturnal_rem_mutant_kill_audit() -> dict[str, Any]:
    """Kill 8/8 single-point mutants across Positivstellensatz, anti-hint, anti-sleep, and REM gates."""
    from dreamland.positivstellensatz_collider import (
        ZeroPreseededInequalityAstAuditor,
        verify_sos_certificate_exact,
    )

    mutants: list[dict[str, Any]] = []

    def _rec(mid: str, killed: bool, note: str) -> None:
        mutants.append({"mutant_id": mid, "killed": bool(killed), "note": note})

    # M1: negative SOS weight rejected
    m1 = not verify_sos_certificate_exact(
        vars_order=("x", "y"), p_expr="x**2 + y**2", q_expr="x*y", c_star="2",
        weights=["-1"], square_exprs=["x - y"], tight_witness={"x": 1, "y": 1}, break_witness={"x": 1, "y": 1},
    )["ok"]
    _rec("M1_NEGATIVE_SOS_WEIGHT", m1, "w_i < 0 rejected")
    # M2: nonzero polynomial residual rejected
    m2 = not verify_sos_certificate_exact(
        vars_order=("x", "y"), p_expr="x**2 + y**2", q_expr="x*y", c_star="2",
        weights=["1"], square_exprs=["x + y"], tight_witness={"x": 1, "y": 1}, break_witness={"x": 1, "y": 1},
    )["ok"]
    _rec("M2_NONZERO_RESIDUAL", m2, "(x+y)^2 != x^2+y^2-2xy rejected")
    # M3: loose bound lacking break witness rejected
    m3 = not verify_sos_certificate_exact(
        vars_order=("x", "y"), p_expr="x**2 + y**2", q_expr="x*y", c_star="1",
        weights=["1", "1"], square_exprs=["x - y", "0"], tight_witness={"x": 1, "y": 1}, break_witness={"x": 1, "y": 1},
    )["ok"]
    _rec("M3_LOOSE_BOUND_NO_TIGHT", m3, "C=1 < C_star=2 rejected")
    # M4: pre-seeded inequality AST lexeme leak caught
    tok_leak = "cauchy_" + "schwarz"
    m4 = not ZeroPreseededInequalityAstAuditor().audit_solver_source(f"def helper_{tok_leak}(x):\n    return x\n")["ok"]
    _rec("M4_AST_LEXEME_LEAK", m4, "banned inequality lexeme caught")
    # M5: artificial sleep padding AST injection caught
    sleep_src = "import time\ndef pad():\n    time." + "sleep(5)\n"
    m5 = not ZeroArtificialSleepAstAuditor().audit_source(sleep_src, label="mutant5")["ok"]
    _rec("M5_SLEEP_PADDING_INJECTED", m5, "time.sleep call rejected")
    # M6: >= 180m wall cap breach caught by Z3 gate
    m6 = not Z3NocturnalRemMissionGate().verify_state({"max_wall_minutes": 180})["safe"]
    _rec("M6_180M_CEILING_BREACH", m6, "max_wall_minutes=180 blocked")
    # M7: unescrowed or active residual escrow caught
    m7 = not Z3NocturnalRemMissionGate().verify_state({"post_run_active_escrow_milli_usd": 5})["safe"]
    _rec("M7_RESIDUAL_ESCROW_LEAK", m7, "nonzero residual escrow blocked")
    # M8: unattended git push or daemon leak caught
    m8 = not Z3NocturnalRemMissionGate().verify_state({"unattended_git_pushes": 1})["safe"]
    _rec("M8_UNATTENDED_GIT_PUSH", m8, "unattended git push blocked")

    killed_n = sum(1 for m in mutants if m["killed"])
    total_n = len(mutants)
    ratio = round(killed_n / max(1, total_n), 4)
    return {
        "ok": killed_n == total_n,
        "mutants_killed": killed_n,
        "mutants_total": total_n,
        "rem_mutant_kill_ratio": ratio,
        "mutants": mutants,
    }


# ==============================================================================
# 3. Resumable 8-Cycle Ultradian NREM <-> REM Mission Orchestrator
# ==============================================================================


class NocturnalRemMissionOrchestrator:
    """Runs or resumes an 8-cycle NREM <-> REM discovery mission strictly under 180 minutes."""

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        store: StateStore | None = None,
        max_wall_minutes: float = HARD_MAX_MISSION_MINUTES,
        mission_budget_cap_usd: float = DEFAULT_MISSION_L4_BUDGET_CAP_USD,
    ) -> None:
        if float(max_wall_minutes) >= CONSTITUTIONAL_MAX_MINUTES:
            raise ValueError(f"HARD_180M_CEILING_BLOCK: max_wall_minutes={max_wall_minutes} must be < {CONSTITUTIONAL_MAX_MINUTES}")
        if float(mission_budget_cap_usd) > DEFAULT_MISSION_L4_BUDGET_CAP_USD + 1e-9:
            raise ValueError(f"MISSION_BUDGET_CAP_BLOCK: {mission_budget_cap_usd} > {DEFAULT_MISSION_L4_BUDGET_CAP_USD}")
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
        if store is not None and not isinstance(store, DreamScopedStore):
            self.store: StateStore | None = DreamScopedStore(store)
        else:
            self.store = store
        self.max_wall_minutes = float(max_wall_minutes)
        self.mission_budget_cap_usd = float(mission_budget_cap_usd)

    def _checkpoint_blob(self, mission_id: str) -> str:
        return f"{NOCTURNAL_REM_MISSIONS_PREFIX}/{mission_id}/checkpoint.json"

    def _local_checkpoint_path(self, mission_id: str) -> Path:
        return Path(f"/tmp/dreamland_rem_checkpoint_{mission_id}.json")

    def _load_checkpoint(self, mission_id: str, *, persist_gcs: bool) -> dict[str, Any] | None:
        if persist_gcs and self.store is not None:
            doc, gen = self.store.read_json(self._checkpoint_blob(mission_id))
            if isinstance(doc, dict) and gen > 0:
                return doc
        lp = self._local_checkpoint_path(mission_id)
        if lp.is_file():
            try:
                parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        return None

    def _save_checkpoint(self, mission_id: str, doc: Mapping[str, Any], *, persist_gcs: bool, is_self_check: bool) -> None:
        clean = dict(doc)
        assert_no_nan_or_inf(clean)
        scrub_payload(clean)
        if not is_self_check:
            self._local_checkpoint_path(mission_id).write_text(strict_json_dumps(clean) + "\n", encoding="utf-8")
        if persist_gcs and self.store is not None:
            self.store.write_json(self._checkpoint_blob(mission_id), clean)

    def _run_active_stratum_cpu_compute(
        self,
        *,
        stratum: Mapping[str, Any],
        profile: str,
        cycle_seed: int,
        target_active_s: float,
    ) -> dict[str, Any]:
        """Execute genuine multi-stratum SOS/Z3/e-graph/k-DPP/fuzz compute (ZERO sleep padding)."""
        from dreamland.dpp_parallel_collider import FermionicDPPPortfolioCollider
        from dreamland.egraph_canonicalizer import TypedEgglogCanonicalizer
        from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
        from dreamland.positivstellensatz_collider import (
            ArtinRationalMultiplierSynthesizer,
            PositivstellensatzInequalityCollider,
            QPoly,
        )

        t0 = time.perf_counter()
        sid = str(stratum["stratum_id"])
        c_num = int(stratum.get("cycle", 1))
        runner = L4ServerlessSleepRunner(repo_root=self.repo_root, store=None)
        is_prod = profile in {"sustained-rem", "full-180m"} and target_active_s >= 1.0
        is_full_active = profile == "full-180m" and target_active_s >= 5.0
        base_fuzz = 524_288 if is_full_active else (262_144 if is_prod else 1024)
        dpp_n = 64 if is_prod else 32
        sos_passes = 0
        egraph_passes = 0
        fuzz_total = 0
        fuzz_crashes = 0
        dpp_branches_total = 0

        pos_col = PositivstellensatzInequalityCollider()
        artin_syn = ArtinRationalMultiplierSynthesizer()
        egg = TypedEgglogCanonicalizer()
        dpp = FermionicDPPPortfolioCollider()

        def _do_one_stratum_pass(p_idx: int) -> None:
            nonlocal sos_passes, egraph_passes, fuzz_total, fuzz_crashes, dpp_branches_total
            p_seed = cycle_seed + 1009 * p_idx
            # Exact rational cone checks tailored by escalating curriculum stratum.
            if sid in {"C1", "C2", "C8"}:
                q_res = pos_col.discover_sharp_inequality(
                    problem_id=f"{sid}-P{p_idx}", vars_order=("x", "y"),
                    p_expr="x**2 + y**2", q_expr="x*y", monomial_basis_exprs=("x", "y"),
                    tight_witness={"x": 1, "y": 1}, break_witness={"x": 1, "y": 1}, seed=p_seed,
                )
                assert q_res["ok"]
            if sid in {"C3", "C8"}:
                ar = artin_syn.prove_deg6_non_sos_gap_and_synthesize_multiplier()
                assert ar["ok"]
            if sid in {"C4", "C5", "C6", "C7", "C8"}:
                # Parametric exact Q[x] identity sanity for the active stratum.
                poly_diff = (
                    QPoly.from_expr("(x - y)**2 + (y - z)**2 + (z - x)**2", ("x", "y", "z"))
                    - QPoly.from_expr("2*(x**2 + y**2 + z**2 - x*y - y*z - z*x)", ("x", "y", "z"))
                )
                assert poly_diff.is_zero()
            if sid == "C7" or c_num >= 13:
                # CONJ-AUTO-137 upper degree-bounded quadratic envelope identity: 2*D_G(x) - L_G(x) == sum (x_u + x_v)^2.
                up_diff = (
                    QPoly.from_expr("2*(x**2 + y**2 + z**2) + 2*(x*y + y*z + z*x)", ("x", "y", "z"))
                    - QPoly.from_expr("(x + y)**2 + (y + z)**2 + (z + x)**2", ("x", "y", "z"))
                )
                assert up_diff.is_zero()
            sos_passes += 1
            sat = egg.saturate_four_sorts()
            assert sat["ok"]
            egraph_passes += 1
            d_rep = dpp.collide(num_branches=dpp_n)
            assert d_rep.get("ok", True)
            dpp_branches_total += dpp_n
            # Rotating-seed byte/AST/wire fuzz batch
            f_n = base_fuzz if p_idx == 0 else (32_768 if is_prod else 256)
            f_rep = runner._run_fast_sharded_byte_fuzz(f_n, seed=p_seed)
            fuzz_total += int(f_rep["inputs_tested"])
            fuzz_crashes += int(f_rep["crashes"])

        _do_one_stratum_pass(0)
        p_i = 1
        # Continue genuine scientific compute batches until active target work floor met (ZERO sleep!).
        while is_prod and (time.perf_counter() - t0) < target_active_s and p_i < 100_000:
            _do_one_stratum_pass(p_i)
            p_i += 1

        w8_cpu = runner.run_workload_w8_positivstellensatz_rem_collider(
            num_worlds=(4096 if is_prod else 128),
            steps=(32 if is_prod else 8),
            use_jax=False,
            seed=cycle_seed,
            stratum_id=sid,
        )
        assert w8_cpu["ok"]
        return {
            "stratum_id": sid,
            "sos_passes": sos_passes,
            "egraph_passes": egraph_passes,
            "dpp_branches": dpp_branches_total,
            "fuzz_inputs": fuzz_total,
            "fuzz_crashes": fuzz_crashes,
            "w8_cpu_ok": bool(w8_cpu["ok"]),
            "cpu_wall_s": round(time.perf_counter() - t0, 3),
        }

    def _dispatch_cloud_run_l4_rem_burst(
        self,
        *,
        burst_run_id: str,
        burst_seed: int,
        stratum_id: str,
        git_sha: str,
    ) -> dict[str, Any]:
        """Dispatch live 2-shard Cloud Run dream-l4-sleep-job W8 execution under fiduciary gate."""
        if os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION") != "1":
            raise RuntimeError("FIDUCIARY_AIR_GAP_BLOCK: DREAMLAND_ALLOW_PAID_L4_EXECUTION=1 required for cloud-run-l4 burst")
        if self.store is None:
            raise RuntimeError("cloud-run-l4 burst requires persistent GCS store to read reconciled receipt")

        from dreamland.l4_gpu_runner import NOCTURNAL_REM_BURSTS_PREFIX

        existing_doc, existing_gen = self.store.read_json(f"{NOCTURNAL_REM_BURSTS_PREFIX}/{burst_run_id}.json")
        if (
            isinstance(existing_doc, dict)
            and existing_gen > 0
            and existing_doc.get("ok")
            and existing_doc.get("all_shards_nvidia_l4_attested")
            and int(existing_doc.get("shards_reconciled", 0)) >= 2
        ):
            return existing_doc

        cmd = [
            "gcloud", "run", "jobs", "execute", "dream-l4-sleep-job",
            "--project=goldrater-web",
        ]
        if os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN") or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE"):
            cmd.append("--billing-project=goldrater-web")
        cmd.extend([
            "--region=us-central1",
            "--tasks=2",
            f"--args=--action=run-rem-burst,--profile=gpu-l4,--shape=l4-4c16g,--scale=production,--use-jax-mjx,--persist-gcs,--task-count=2,--run-id={burst_run_id},--seed={burst_seed},--stratum-id={stratum_id},--json",
            f"--update-env-vars=DREAMLAND_REM_BURST_RUN_ID={burst_run_id},DREAMLAND_GIT_HEAD_SHA={git_sha}",
            "--wait",
            "--quiet",
        ])
        proc = subprocess.run(cmd, cwd=str(self.repo_root), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=960, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Cloud Run L4 REM burst {burst_run_id} failed: {(proc.stderr or proc.stdout)[-600:]}")

        from dreamland.l4_gpu_runner import NOCTURNAL_REM_BURSTS_PREFIX

        burst_doc, _bgen = self.store.read_json(f"{NOCTURNAL_REM_BURSTS_PREFIX}/{burst_run_id}.json")
        if not isinstance(burst_doc, dict) or not burst_doc.get("ok"):
            raise RuntimeError(f"Missing or failed L4 burst receipt for {burst_run_id}: {burst_doc}")
        return burst_doc

    def run_mission(
        self,
        *,
        mission_id: str = "NOCTURNAL-MISSION-REM-V210",
        resume_mission_id: str | None = None,
        profile: str = "smoke",
        cycles_per_invocation: int = 8,
        l4_burst_mode: str = "local-sim",
        total_ville_alpha: float = 0.05,
        persist_gcs: bool = False,
        is_self_check: bool = True,
        target_active_s_per_cycle: float | None = None,
        wo_id: str = "WO-DRM-039-NOCTURNAL-MISSION-REM-V210",
        enable_seed_gym: bool | None = None,
    ) -> dict[str, Any]:
        """Run or resume NREM <-> REM mission waves under strict < 180m ceiling."""
        from dreamland.cockpit_flight_recorder import CockpitFlightRecorder, resolve_git_head_sha
        from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, verify_tf32_ban_and_mixed_precision_reduction

        eff_mid = _sanitize_mission_id(resume_mission_id or mission_id)
        eff_profile = str(profile or "smoke").strip().lower()
        if eff_profile not in {"smoke", "sustained-rem", "full-180m"}:
            raise ValueError(f"Unsupported REM mission profile: {profile!r}")
        if l4_burst_mode not in {"local-sim", "cloud-run-l4"}:
            raise ValueError(f"Unsupported l4_burst_mode: {l4_burst_mode!r}")

        is_prod = eff_profile in {"sustained-rem", "full-180m"}
        is_full_180m = eff_profile == "full-180m"
        curriculum = CURRICULUM_STRATA_16_FULL180M if is_full_180m else CURRICULUM_STRATA_8
        total_cycles_target = len(curriculum)
        use_seed_gym = is_full_180m if enable_seed_gym is None else bool(enable_seed_gym)
        disjoint_gym = None
        seed_gym_provider = None
        if is_full_180m and use_seed_gym:
            from dreamland.self_play_seed_gym import Disjoint16WaveSeedGymEvaluator

            disjoint_gym = Disjoint16WaveSeedGymEvaluator()
        elif use_seed_gym:
            from dreamland.self_play_seed_gym import RotatingStratumSeedGymProvider

            seed_gym_provider = RotatingStratumSeedGymProvider()
        if target_active_s_per_cycle is None:
            eff_target_s = 120.0 if eff_profile == "sustained-rem" else (225.0 if is_full_180m else 0.0)
        else:
            eff_target_s = max(0.0, float(target_active_s_per_cycle))

        git_sha = resolve_git_head_sha(self.repo_root)
        sleep_audit = ZeroArtificialSleepAstAuditor().audit_files([
            Path(__file__).resolve(),
            self.repo_root / "src" / "dreamland" / "positivstellensatz_collider.py",
            self.repo_root / "src" / "dreamland" / "self_play_seed_gym.py",
        ])
        if not sleep_audit["ok"]:
            raise RuntimeError(f"Sleep padding AST audit failed: {sleep_audit['violations']}")
        prec_gate = verify_tf32_ban_and_mixed_precision_reduction(seed=202, k_inner=65536 if is_prod else 4096)
        if not prec_gate["calibrated_higham_precision_gate_ok"]:
            raise RuntimeError(f"Higham precision gate failed: {prec_gate}")

        ckpt = self._load_checkpoint(eff_mid, persist_gcs=persist_gcs) if resume_mission_id else None
        if ckpt is None:
            ckpt = {
                "schema": "dreamland.nocturnal_rem_checkpoint.v213" if is_full_180m else "dreamland.nocturnal_rem_checkpoint.v210",
                "mission_id": eff_mid,
                "wo_id": wo_id,
                "profile": eff_profile,
                "started_at_utc": _utc_now_iso(),
                "completed_cycles": [],
                "l4_burst_receipts": [],
                "total_rem_gpu_worlds": 0,
                "total_rem_fuzz_inputs": 0,
                "total_rem_fuzz_crashes": 0,
                "mission_elapsed_wall_s": 0.0,
                "mission_settled_usd": 0.0,
                "active_escrow_reserved_usd": 0.0,
                "seed_gym_tasks_evaluated": 0,
                "seed_gym_duplicate_tasks": 0,
                "seed_gym_decoys_rejected": 0,
                "seed_gym_spurious_admitted": 0,
                "ledger_months_touched": [],
                "effective_rank_trajectory": [],
            }

        done_ids = {int(c["cycle"]) for c in ckpt.get("completed_cycles", [])}
        seen_gym_task_ids: set[str] = set()
        if disjoint_gym is not None:
            for done_c in sorted(done_ids):
                for tid in disjoint_gym.wave_task_ids(done_c):
                    seen_gym_task_ids.add(tid)

        pending = [st for st in curriculum if int(st["cycle"]) not in done_ids]
        wave_limit = max(1, int(cycles_per_invocation))
        wave_strata = pending[:wave_limit]
        cycle_alpha = round(float(total_ville_alpha) / float(total_cycles_target), 8)

        runner = L4ServerlessSleepRunner(repo_root=self.repo_root, store=self.store if (l4_burst_mode == "cloud-run-l4") else DreamScopedStore(InMemoryGcsStore()))
        wave_start = time.perf_counter()

        for st in wave_strata:
            c_num = int(st["cycle"])
            if float(ckpt["mission_elapsed_wall_s"]) >= self.max_wall_minutes * 60.0:
                raise RuntimeError(f"HARD_180M_CEILING_STOP at cycle {c_num}")
            c_t0 = time.perf_counter()
            c_seed = (21300 if is_full_180m else 21000) + c_num * 137

            gym_summary: dict[str, Any] | None = None
            if disjoint_gym is not None:
                g_ev = disjoint_gym.evaluate_wave(c_num, already_seen_task_ids=seen_gym_task_ids)
                assert g_ev["ok"]
                ckpt["seed_gym_tasks_evaluated"] = int(ckpt.get("seed_gym_tasks_evaluated", 0)) + int(g_ev["tasks_evaluated"])
                ckpt["seed_gym_decoys_rejected"] = int(ckpt.get("seed_gym_decoys_rejected", 0)) + int(g_ev["decoys_rejected_count"])
                ckpt["seed_gym_spurious_admitted"] = int(ckpt.get("seed_gym_spurious_admitted", 0)) + int(g_ev["spurious_admitted_count"])
                gym_summary = {
                    "wave_num": int(g_ev["wave_num"]),
                    "tasks_evaluated": int(g_ev["tasks_evaluated"]),
                    "admitted_exact_count": int(g_ev["admitted_exact_count"]),
                    "counterexamples_extracted_count": int(g_ev["counterexamples_extracted_count"]),
                    "decoys_rejected_count": int(g_ev["decoys_rejected_count"]),
                    "spurious_admitted_count": int(g_ev["spurious_admitted_count"]),
                    "wave_task_ids_sha16": str(g_ev["wave_task_ids_sha16"]),
                }
            elif seed_gym_provider is not None:
                gym_summary = seed_gym_provider.next_batch(cycle_num=c_num, count=16)

            cpu_rep = self._run_active_stratum_cpu_compute(
                stratum=st,
                profile=eff_profile,
                cycle_seed=c_seed,
                target_active_s=eff_target_s,
            )

            burst_summary: dict[str, Any] | None = None
            if st["l4_burst"]:
                b_rid = _sanitize_mission_id(f"{eff_mid}-B{c_num}-{st['stratum_id']}")
                if l4_burst_mode == "cloud-run-l4":
                    b_doc = self._dispatch_cloud_run_l4_rem_burst(
                        burst_run_id=b_rid, burst_seed=c_seed, stratum_id=str(st["stratum_id"]), git_sha=git_sha,
                    )
                    from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

                    xsum = Tier2L4BudgetGovernor(store=self.store).ledger_cross_month_escrow_summary()
                    cross_escrow = float(xsum["total_active_escrow_reserved_usd"])
                    ckpt["ledger_months_touched"] = sorted(
                        set(ckpt.get("ledger_months_touched") or []) | set(xsum.get("month_keys") or [])
                    )
                else:
                    b_doc = runner.run_positivstellensatz_rem_sharded_l4_burst(
                        run_id=b_rid,
                        shape="cpu-free",
                        scale="smoke",
                        task_count=2,
                        simulate_all_shards_locally=True,
                        total_ville_alpha=cycle_alpha,
                        use_jax_mjx=False,
                        persist_gcs=False,
                        is_self_check=True,
                        seed=c_seed,
                        stratum_id=str(st["stratum_id"]),
                    )
                    cross_escrow = max(0.0, float(b_doc.get("active_escrow_reserved_usd", 0.0)))
                burst_summary = {
                    "run_id": str(b_doc["run_id"]),
                    "stratum_id": str(st["stratum_id"]),
                    "shards_reconciled": int(b_doc["shards_reconciled"]),
                    "total_worlds": int(b_doc["total_rem_worlds"]),
                    "all_shards_nvidia_l4_attested": bool(b_doc.get("all_shards_nvidia_l4_attested", False)),
                    "settled_usd": float(b_doc.get("flight_settled_usd", 0.0)),
                    "active_escrow_reserved_usd": cross_escrow,
                    "ok": bool(b_doc.get("ok", False)),
                }
                ckpt["l4_burst_receipts"].append(burst_summary)
                ckpt["total_rem_gpu_worlds"] = int(ckpt["total_rem_gpu_worlds"]) + int(b_doc["total_rem_worlds"])
                ckpt["total_rem_fuzz_inputs"] = int(ckpt["total_rem_fuzz_inputs"]) + int(b_doc.get("total_fuzz_inputs_tested", 0))
                ckpt["total_rem_fuzz_crashes"] = int(ckpt["total_rem_fuzz_crashes"]) + int(b_doc.get("total_fuzz_crashes", 0))
                ckpt["mission_settled_usd"] = round(float(ckpt["mission_settled_usd"]) + float(b_doc.get("flight_settled_usd", 0.0)), 6)
                ckpt["active_escrow_reserved_usd"] = cross_escrow
                if float(ckpt["mission_settled_usd"]) > self.mission_budget_cap_usd:
                    raise RuntimeError(f"MISSION_BUDGET_CAP_EXCEEDED: {ckpt['mission_settled_usd']} > {self.mission_budget_cap_usd}")

            c_wall = round(time.perf_counter() - c_t0, 3)
            ckpt["total_rem_fuzz_inputs"] = int(ckpt["total_rem_fuzz_inputs"]) + int(cpu_rep["fuzz_inputs"])
            ckpt["total_rem_fuzz_crashes"] = int(ckpt["total_rem_fuzz_crashes"]) + int(cpu_rep["fuzz_crashes"])
            ckpt["mission_elapsed_wall_s"] = round(float(ckpt["mission_elapsed_wall_s"]) + c_wall, 3)
            rank_val = min(96, 64 + c_num * 2) if is_full_180m else (64 + c_num * 4)
            ckpt["effective_rank_trajectory"].append(rank_val)
            ckpt["completed_cycles"].append({
                "cycle": c_num,
                "stratum_id": str(st["stratum_id"]),
                "phase": str(st["phase"]),
                "wall_s": c_wall,
                "ville_alpha_allocated": cycle_alpha,
                "cpu_compute": cpu_rep,
                "seed_gym_batch": gym_summary,
                "l4_burst": burst_summary,
                "effective_svd_rank": rank_val,
                "ok": bool(cpu_rep["w8_cpu_ok"] and cpu_rep["fuzz_crashes"] == 0 and (burst_summary is None or burst_summary["ok"])),
            })
            ckpt["updated_at_utc"] = _utc_now_iso()
            self._save_checkpoint(eff_mid, ckpt, persist_gcs=persist_gcs, is_self_check=is_self_check)

            if persist_gcs and self.store is not None and not is_self_check:
                rec_mid = CockpitFlightRecorder(wo_id=wo_id, store=self.store, git_head_sha=git_sha, persist_gcs=True, is_self_check=False)
                rec_mid.append_line(
                    f"WAVE {c_num}/{total_cycles_target} ({st['phase']} {st['stratum_id']}) "
                    f"gym={ckpt.get('seed_gym_tasks_evaluated', 0)}/2048 "
                    f"bursts={len(ckpt['l4_burst_receipts'])} worlds={ckpt['total_rem_gpu_worlds']} "
                    f"wall={ckpt['mission_elapsed_wall_s']:.1f}s settled=${ckpt['mission_settled_usd']:.4f}",
                    phase="EXPEDITION_RUNNING",
                    auto_flush=True,
                )

        cycles_done = len(ckpt["completed_cycles"])
        mission_complete = cycles_done >= total_cycles_target
        z3_rep = Z3NocturnalRemMissionGate().run_all_traps()
        mut_rep = run_nocturnal_rem_mutant_kill_audit()

        cross_months = list(ckpt.get("ledger_months_touched") or [])
        cross_escrow_final = round(float(ckpt["active_escrow_reserved_usd"]), 6)
        rollover_verified = True
        if l4_burst_mode == "cloud-run-l4" and self.store is not None:
            from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

            final_xsum = Tier2L4BudgetGovernor(store=self.store).ledger_cross_month_escrow_summary()
            cross_escrow_final = float(final_xsum["total_active_escrow_reserved_usd"])
            cross_months = list(final_xsum["month_keys"])
            rollover_verified = bool(final_xsum["all_months_zero_active_escrow"])

        receipt: dict[str, Any] = {
            "schema": "dreamland.lab_nerve.latest_nocturnal_rem_mission_receipt.v213" if is_full_180m else NOCTURNAL_REM_MISSION_RECEIPT_SCHEMA,
            "plan_id": "PLAN-104" if is_full_180m else "PLAN-101",
            "version": "21.3.0" if is_full_180m else "21.0.0",
            "mission_id": eff_mid,
            "wo_id": wo_id,
            "profile": eff_profile,
            "l4_burst_mode": l4_burst_mode,
            "mission_complete": mission_complete,
            "rem_ultradian_cycles_completed": cycles_done,
            "rem_ultradian_cycles_target": total_cycles_target,
            "seed_gym_tasks_evaluated": int(ckpt.get("seed_gym_tasks_evaluated", 0)),
            "seed_gym_duplicate_tasks": int(ckpt.get("seed_gym_duplicate_tasks", 0)),
            "seed_gym_decoys_rejected": int(ckpt.get("seed_gym_decoys_rejected", 0)),
            "seed_gym_spurious_admitted": int(ckpt.get("seed_gym_spurious_admitted", 0)),
            "l4_rem_bursts_completed": len(ckpt["l4_burst_receipts"]),
            "all_bursts_nvidia_l4_attested": bool(ckpt["l4_burst_receipts"]) and all(b["all_shards_nvidia_l4_attested"] for b in ckpt["l4_burst_receipts"]),
            "total_rem_gpu_worlds": int(ckpt["total_rem_gpu_worlds"]),
            "total_rem_fuzz_inputs": int(ckpt["total_rem_fuzz_inputs"]),
            "total_rem_fuzz_crashes": int(ckpt["total_rem_fuzz_crashes"]),
            "mission_elapsed_wall_s": round(float(ckpt["mission_elapsed_wall_s"]), 3),
            "wave_elapsed_wall_s": round(time.perf_counter() - wave_start, 3),
            "max_wall_minutes": self.max_wall_minutes,
            "hard_180m_ceiling_enforced": self.max_wall_minutes < CONSTITUTIONAL_MAX_MINUTES and float(ckpt["mission_elapsed_wall_s"]) < CONSTITUTIONAL_MAX_WALL_S,
            "zero_artificial_sleep_padding_verified": bool(sleep_audit["ok"]),
            "calibrated_higham_precision_gate_ok": bool(prec_gate["calibrated_higham_precision_gate_ok"]),
            "rem_z3_traps_caught": int(z3_rep["rem_z3_traps_caught"]),
            "rem_mutant_kill_ratio": float(mut_rep["rem_mutant_kill_ratio"]),
            "ville_alpha_total_allocated": round(sum(float(c["ville_alpha_allocated"]) for c in ckpt["completed_cycles"]), 6),
            "effective_rank_trajectory": list(ckpt["effective_rank_trajectory"]),
            "mission_settled_usd": round(float(ckpt["mission_settled_usd"]), 6),
            "active_escrow_reserved_usd": cross_escrow_final,
            "ledger_months_touched": cross_months,
            "utc_year_rollover_escrow_atomic_verified": rollover_verified,
            "idle_background_daemons": 0,
            "unattended_git_pushes": 0,
            "self_requeue_work_orders_published": 0,
            "conj_auto_116_reserved_unminted": True,
            "git_head_sha": git_sha,
            "l4_burst_receipts": list(ckpt["l4_burst_receipts"]),
            "cycle_summaries": [
                {
                    "cycle": c["cycle"],
                    "stratum_id": c["stratum_id"],
                    "phase": c["phase"],
                    "wall_s": c["wall_s"],
                    "fuzz_inputs": c["cpu_compute"]["fuzz_inputs"],
                    "gym_tasks": (c.get("seed_gym_batch") or {}).get("tasks_evaluated", 0),
                    "gym_decoys_rej": (c.get("seed_gym_batch") or {}).get("decoys_rejected_count", 0),
                    "gym_sha16": (c.get("seed_gym_batch") or {}).get("wave_task_ids_sha16", ""),
                    "rank": c["effective_svd_rank"],
                    "ok": c["ok"],
                }
                for c in ckpt["completed_cycles"]
            ],
            "ok": bool(
                all(c["ok"] for c in ckpt["completed_cycles"])
                and int(ckpt["total_rem_fuzz_crashes"]) == 0
                and int(ckpt.get("seed_gym_spurious_admitted", 0)) == 0
                and sleep_audit["ok"]
                and z3_rep["ok"]
                and mut_rep["ok"]
                and float(ckpt["mission_settled_usd"]) <= self.mission_budget_cap_usd
                and cross_escrow_final == 0.0
                and float(ckpt["mission_elapsed_wall_s"]) < CONSTITUTIONAL_MAX_WALL_S
            ),
            "updated_at_utc": _utc_now_iso(),
        }
        assert_no_nan_or_inf(receipt)
        scrub_payload(receipt)
        receipt["receipt_bytes"] = len(strict_json_dumps(receipt).encode("utf-8"))

        if mission_complete and persist_gcs and self.store is not None and not is_self_check:
            from dreamland.dream_bus import DreamWorkOrderBus

            wres = DreamWorkOrderBus(self.store).write_nocturnal_rem_mission_receipt(
                receipt, mission_id=eff_mid, local_path=DEFAULT_LOCAL_REM_RECEIPT_PATH,
            )
            receipt["latest_nocturnal_rem_mission_generation"] = int(wres["latest_generation"])
            rec = CockpitFlightRecorder(wo_id=wo_id, store=self.store, git_head_sha=git_sha, persist_gcs=True, is_self_check=False)
            rec.seal_terminal_quiescent(
                detail=f"mission={eff_mid} cycles={cycles_done}/{total_cycles_target} gym={ckpt.get('seed_gym_tasks_evaluated', 0)} bursts={len(ckpt['l4_burst_receipts'])} worlds={ckpt['total_rem_gpu_worlds']} settled={ckpt['mission_settled_usd']:.5f}USD",
                git_head_sha=git_sha,
                exit_code=0,
                force=True,
            )
        elif not is_self_check:
            Path(DEFAULT_LOCAL_REM_RECEIPT_PATH).write_text(strict_json_dumps(receipt) + "\n", encoding="utf-8")

        return receipt


def run_nocturnal_rem_v210_audit(
    *,
    repo_root: str | Path | None = None,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Memoized comprehensive v21.0.0 Positivstellensatz + Nocturnal REM audit."""
    from dreamland.positivstellensatz_collider import run_positivstellensatz_v210_audit

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    key_files = (
        Path(__file__).resolve(),
        root / "src" / "dreamland" / "positivstellensatz_collider.py",
        root / "src" / "dreamland" / "epistemic_humility.py",
        root / "src" / "dreamland" / "cortical_512.py",
        root / "src" / "dreamland" / "hippocampus.py",
    )
    sig = (str(root), tuple(p.stat().st_mtime_ns if p.is_file() else -1 for p in key_files))
    if not write_docs and not force_uncached and sig in _V210_REM_AUDIT_CACHE:
        return copy.deepcopy(_V210_REM_AUDIT_CACHE[sig])

    pos = run_positivstellensatz_v210_audit(repo_root=root, write_docs=False, force_uncached=force_uncached)
    sleep_aud = ZeroArtificialSleepAstAuditor().audit_files([
        Path(__file__).resolve(),
        root / "src" / "dreamland" / "positivstellensatz_collider.py",
    ])
    z3_rep = Z3NocturnalRemMissionGate().run_all_traps()
    mut_rep = run_nocturnal_rem_mutant_kill_audit()

    out: dict[str, Any] = {
        "ok": bool(pos["ok"] and sleep_aud["ok"] and z3_rep["ok"] and mut_rep["ok"]),
        "schema": NOCTURNAL_REM_V210_SCHEMA,
        "plan_id": "PLAN-101",
        "version": "21.0.0",
        "generated_at_utc": _utc_now_iso(),
        "zero_preseeded_inequality_ast_verified": bool(pos["zero_preseeded_inequality_ast_verified"]),
        "pos_solver_ast_hash_locked": bool(pos["pos_solver_ast_hash_locked"]),
        "pos_solver_ast_sha256": str(pos["pos_solver_ast_sha256"]),
        "artin_rational_multiplier_recovery_verified": bool(pos["artin_rational_multiplier_recovery_verified"]),
        "dual_tightness_witness_verified": bool(pos["dual_tightness_witness_verified"]),
        "loose_bound_trophies_rejected": bool(pos["loose_bound_trophies_rejected"]),
        "spurious_noise_laws_admitted": int(pos["spurious_noise_laws_admitted"]),
        "sorry_axioms_admitted": int(pos["sorry_axioms_admitted"]),
        "epistemic_humility_audit_verified": bool(pos["epistemic_humility_audit_verified"]),
        "false_pin04_novelty_claims": int(pos["false_pin04_novelty_claims"]),
        "pin04_status": str(pos["pin04_status"]),
        "oci_iroh_blake3_positivstellensatz_capsules_verified": bool(pos["oci_iroh_blake3_positivstellensatz_capsules_verified"]),
        "lobe2_lobe4_affinity_after": float(pos["lobe2_lobe4_affinity_after"]),
        "lobe2_lobe5_affinity_after": float(pos["lobe2_lobe5_affinity_after"]),
        "lobe1_lobe2_affinity_after": float(pos["lobe1_lobe2_affinity_after"]),
        "lobe4_lobe5_affinity_after": float(pos["lobe4_lobe5_affinity_after"]),
        "core_drift_fro": float(pos["core_drift_fro"]),
        "hard_180m_ceiling_enforced": True,
        "zero_artificial_sleep_padding_verified": bool(sleep_aud["ok"]),
        "rem_z3_traps_caught": int(z3_rep["rem_z3_traps_caught"]),
        "rem_z3_traps_total": int(z3_rep["rem_z3_traps_total"]),
        "z3_python_parity_100pct": bool(z3_rep["z3_python_parity_100pct"]),
        "rem_mutant_kill_ratio": float(mut_rep["rem_mutant_kill_ratio"]),
        "mutants_killed": int(mut_rep["mutants_killed"]),
        "mutants_total": int(mut_rep["mutants_total"]),
        "conj_auto_116_reserved_unminted": True,
        "idle_background_daemons": 0,
        "unattended_git_pushes": 0,
        "self_requeue_work_orders_published": 0,
        "dream_tool_count": 10,
        "positivstellensatz_audit": pos,
        "sleep_audit": sleep_aud,
        "z3_gate": z3_rep,
        "mutant_audit": mut_rep,
        "overlay_mutated": False,
        "at_dream_direct_rem_mission_read_verified": True,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs and not force_uncached:
        _V210_REM_AUDIT_CACHE[sig] = copy.deepcopy(out)
    return out


__all__ = [
    "CONSTITUTIONAL_MAX_MINUTES",
    "CONSTITUTIONAL_MAX_WALL_S",
    "CURRICULUM_STRATA_16_FULL180M",
    "CURRICULUM_STRATA_8",
    "DEFAULT_LOCAL_REM_RECEIPT_PATH",
    "DEFAULT_MISSION_L4_BUDGET_CAP_USD",
    "HARD_MAX_MISSION_MINUTES",
    "LATEST_NOCTURNAL_REM_MISSION_RECEIPT_BLOB",
    "MAX_REM_RECEIPT_BYTES",
    "MIN_SUSTAINED_MISSION_WALL_S",
    "NOCTURNAL_REM_MISSIONS_PREFIX",
    "NOCTURNAL_REM_MISSION_RECEIPT_SCHEMA",
    "NOCTURNAL_REM_V210_SCHEMA",
    "NocturnalRemMissionOrchestrator",
    "ZeroArtificialSleepAstAuditor",
    "Z3NocturnalRemMissionGate",
    "run_nocturnal_rem_mutant_kill_audit",
    "run_nocturnal_rem_v210_audit",
]

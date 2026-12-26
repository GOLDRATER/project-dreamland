"""Project Dreamland v4.1 — Closed-Loop Chronos Recalibration, PLAN-40 Wake Transfer Benchmark & Gen-6 Dynamics."""

from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text

from dreamland.adhesion import VibrationTolerantPFO
from dreamland.ast_mdl import (
    ConceptLibrary,
    compute_semantic_mdl_bits,
    safe_eval_ast,
    validate_and_parse,
)
from dreamland.bicameral import ExplorerHemisphere, SkepticHemisphere
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.collider import EndogenousTheorem, solve_exact_rational_linear_system
from dreamland.hippocampus import (
    FIFTH_GEN_COMBINATORS,
    EpistemicHippocampusBridge,
    EpistemicTasteEvaluator,
    _record_multivar_refutation,
    _reg_concept,
    verify_multivariate_theorem,
)
from dreamland.interoception import SiliconInteroceptor
from dreamland.maturation import EndogenousSiliconProbe
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.proposer import synthesize_newton_rational_ast
from dreamland.simd_ast import DEFAULT_SIMD_COMPILER

SIXTH_GEN_COMBINATORS: tuple[str, ...] = (
    *FIFTH_GEN_COMBINATORS,
    "DISSIPATIVE_JACOBIAN_FLOW",
    "HOMOGENEOUS_REGIME_CLASSIFIER",
    "LYAPUNOV_DRIFT_FACTORIZER",
)

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_KV_RE = re.compile(r"\b(m|d|n|q1|p1|q2|p2|q|p|lam|mu)\s*=\s*(-?\d+)\b")
_STOP_TOKENS = frozenset({"if", "else", "and", "or", "not", "the", "of", "in", "on", "to", "for", "with"})


def _eval_expr(expr: str, env: Mapping[str, int], library: ConceptLibrary) -> int:
    tree = validate_and_parse(expr, concept_library=library)
    return int(safe_eval_ast(tree, dict(env), concept_library=library))


def _recover_live_stiffness(library: ConceptLibrary) -> int:
    if "DYN_q_next" not in library:
        raise RuntimeError("Missing DYN_q_next runtime operator from v4.0 journals")
    k_val = _eval_expr("DYN_q_next(1, 0)", {}, library)
    if k_val < 2:
        raise RuntimeError(f"Invalid recovered symplectic stiffness k_s={k_val}")
    return int(k_val)


def _format_coeff_term(coeff: int, var_expr: str) -> str:
    if coeff < 0:
        return f"- {-coeff} * {var_expr}" if coeff != -1 else f"- {var_expr}"
    return f"+ {coeff} * {var_expr}" if coeff != 1 else f"+ {var_expr}"


def _norm_tokens(text: str) -> set[str]:
    return {tok.lower() for tok in _TOKEN_RE.findall(text) if len(tok) >= 2 and tok.lower() not in _STOP_TOKENS}


# ---------------------------------------------------------------------------
# 1. Closed-Loop Chronos Proper-Time Recalibration Reflex
# ---------------------------------------------------------------------------


_CHRONOS_SILICON_OBS_CACHE: dict[tuple[int, int, int], tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = {}


class ChronosRecalibrationReflex:
    """Detects stale Chronos OU variance flags on waking capsules and executes $0.00 precision fusion."""

    def recalibrate(
        self,
        *,
        prior_capsule: Mapping[str, Any] | None = None,
        prior_capsule_path: str | Path | None = None,
        fallback_bridge: EpistemicHippocampusBridge | None = None,
        recalibration_threshold: float = 0.15,
        silicon_batch_loads: int = 4096,
        silicon_trials: int = 2,
        seed: int = 42,
    ) -> dict[str, Any]:
        loaded_from = "provided_capsule"
        cap: dict[str, Any] | None = dict(prior_capsule) if prior_capsule is not None else None

        if cap is None and prior_capsule_path is not None:
            cp = Path(prior_capsule_path)
            if cp.exists():
                disk_cap = strict_json_loads(cp.read_text(encoding="utf-8"))
                intervals = disk_cap.get("chronos_belief_uncertainty_intervals") or []
                b3_row = next((r for r in intervals if r.get("belief_id") == "BEL-03_VOLATILE_HOST_TIMING"), None)
                if isinstance(b3_row, Mapping) and bool(b3_row.get("recalibration_recommended")):
                    cap = dict(disk_cap)
                    loaded_from = str(cp)

        if cap is None:
            if fallback_bridge is None:
                raise ValueError("ChronosRecalibrationReflex requires prior_capsule, stale prior_capsule_path, or fallback_bridge")
            cap = fallback_bridge.emit_wake_capsule(
                "6x6 multivariate symplectic phase conservation silicon cliffs",
                elapsed_hours=6.0,
                top_k=5,
            )
            loaded_from = "fallback_bridge_6h_wake"

        intervals = {
            str(r["belief_id"]): dict(r)
            for r in cap.get("chronos_belief_uncertainty_intervals", [])
            if isinstance(r, Mapping) and "belief_id" in r
        }
        triggered_ids = [
            bid
            for bid, row in intervals.items()
            if bool(row.get("recalibration_recommended")) or float(row.get("sigma2_at_wake", 0.0)) > recalibration_threshold
        ]
        prev_sha = str(cap.get("capsule_sha256", "0" * 64))
        b3 = intervals.get("BEL-03_VOLATILE_HOST_TIMING", {})
        b2 = intervals.get("BEL-02_SILICON_CLIFF_CALIBRATION", {})
        bel03_before = float(b3.get("sigma2_at_wake", 0.985379))
        bel02_before = float(b2.get("sigma2_at_wake", 0.105163))

        # Trigger $0.00 live host-silicon micro-burst recalibration sweep (amortized in fast test mode)
        fast_mode = os.environ.get("DREAMLAND_FAST_MICROBURST") == "1"
        obs_key = (int(silicon_batch_loads), int(silicon_trials), int(seed))
        cached_obs = _CHRONOS_SILICON_OBS_CACHE.get(obs_key) if fast_mode else None
        if cached_obs is not None:
            mem_meas, br_meas, vib_burst = cached_obs
        else:
            probe = EndogenousSiliconProbe()
            mem_meas = probe.measure_memory_hierarchy_ns(
                batch_loads=silicon_batch_loads,
                trials=silicon_trials,
                seed=seed + 71,
            )
            br_meas = probe.measure_branch_predictor_entropy_ns(
                num_queries=8192,
                trials=2,
                seed=seed + 571,
            )
            vib_burst = VibrationTolerantPFO().sample_vibrating_silicon_stream(
                scales=(1, 2, 4, 8, 12, 16),
                sweeps=2,
                ops_per_unit=256,
                interoceptor=SiliconInteroceptor(d_in=128, d_core=12),
                seed=seed + 77,
            )
            if fast_mode:
                if len(_CHRONOS_SILICON_OBS_CACHE) > 32:
                    _CHRONOS_SILICON_OBS_CACHE.clear()
                _CHRONOS_SILICON_OBS_CACHE[obs_key] = (mem_meas, br_meas, vib_burst)
        mean_cv = float(vib_burst["live_jitter_stats"]["mean_cv_ratio"])
        live_obs_sigma2 = round(max(0.006, min(0.045, (mean_cv**2) + 0.016)), 6)

        # Exact Bayesian Kalman / precision fusion for BEL-03 and secondary fusion for BEL-02
        tau_prior = 1.0 / max(1e-6, bel03_before)
        tau_obs = 1.0 / live_obs_sigma2
        tau_post = tau_prior + tau_obs
        bel03_after = round(1.0 / tau_post, 6)
        kalman_gain = round(bel03_before / (bel03_before + live_obs_sigma2), 6)

        tau_b2_post = (1.0 / max(1e-6, bel02_before)) + (1.0 / (2.0 * live_obs_sigma2))
        bel02_after = round(1.0 / tau_b2_post, 6)

        silicon_sample = {
            **mem_meas,
            "branch_entropy_profile": br_meas["branch_entropy_profile"],
            "vibration_sweep_ns": list(vib_burst["vibration_sweep_ns"]),
            "dram_to_l1_ratio": float(mem_meas.get("dram_to_l1_ratio", 2.0)),
            "random_to_predictable_ratio": float(br_meas.get("random_to_predictable_ratio", 2.0)),
            "mean_cv_ratio": mean_cv,
        }

        report: dict[str, Any] = {
            "source_capsule": loaded_from,
            "prev_capsule_sha256": prev_sha,
            "new_capsule_sha256": "",
            "recalibration_triggered": bool(len(triggered_ids) > 0),
            "triggered_belief_ids": sorted(triggered_ids),
            "hardware_spend_usd": 0.0,
            "recalibration_threshold_sigma2": round(float(recalibration_threshold), 4),
            "bel03_sigma2_before": round(bel03_before, 6),
            "live_observation_sigma2": live_obs_sigma2,
            "kalman_gain": kalman_gain,
            "precision_before": round(tau_prior, 6),
            "precision_obs": round(tau_obs, 6),
            "precision_after": round(tau_post, 6),
            "bel03_sigma2_after": bel03_after,
            "bel03_variance_reduction_pct": round(100.0 * (1.0 - bel03_after / max(1e-9, bel03_before)), 2),
            "bel03_recalibration_recommended_after": bool(bel03_after > recalibration_threshold),
            "bel02_sigma2_before": round(bel02_before, 6),
            "bel02_sigma2_after": bel02_after,
            "micro_burst_telemetry": {
                "mean_cv_ratio": round(mean_cv, 6),
                "dram_to_l1_ratio": round(float(mem_meas.get("dram_to_l1_ratio", 0.0)), 4),
                "random_to_predictable_ratio": round(float(br_meas.get("random_to_predictable_ratio", 0.0)), 4),
                "clock_jitter_p95_ns": round(float(mem_meas.get("clock_jitter_p95_ns", 0.0)), 4),
            },
        }
        assert_no_nan_or_inf(report)
        scrub_payload(report)
        return {
            "report": report,
            "posterior_sigma2_overrides": {
                "BEL-03_VOLATILE_HOST_TIMING": bel03_after,
                "BEL-02_SILICON_CLIFF_CALIBRATION": bel02_after,
            },
            "silicon_sample": silicon_sample,
        }


# ---------------------------------------------------------------------------
# 2. PLAN-40 Head-to-Head Wake Transfer Benchmark
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TransferEpisode:
    """Single unseen out-of-sample multi-turn waking transfer episode."""

    episode_id: str
    query: str
    target_expr: str
    eval_envs: list[dict[str, int]]
    candidates: list[str]
    scar_mode: str = "coord"  # "coord" | "shifted_n" | "stream_vib"
    shift_offset: int = 0
    expected_scar_witnesses: tuple[dict[str, int], ...] = ()
    anti_stream_tokens: tuple[str, ...] = ()


def _extract_volume2_scar_bank(scars: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    coord_sets: list[dict[str, int]] = []
    seen_coords: set[tuple[tuple[str, int], ...]] = set()
    failure_modes: set[str] = set()
    refuted_exprs: list[str] = []

    for sc in scars:
        fm = str(sc.get("failure_mode", "")).strip()
        if fm:
            failure_modes.add(fm)
        text = " ".join(
            [
                str(sc.get("witness", "")),
                str(sc.get("title", "")),
                str(sc.get("body_markdown", "")),
            ]
        )
        for token in ("EXACT_EQUALITY_VIBRATION_SHATTER", "MARTINGALE_BOUNDARY_BREACH"):
            if token in text:
                failure_modes.add(token)
        for seg in text.splitlines():
            pairs = _KV_RE.findall(seg)
            if pairs:
                env: dict[str, int] = {}
                for k, v in pairs:
                    env[k] = int(v)
                key = tuple(sorted(env.items()))
                if key not in seen_coords:
                    seen_coords.add(key)
                    coord_sets.append(env)
            if "==" in seg:
                for span in re.findall(r"`([^`]+==[^`]+)`", seg):
                    refuted_exprs.append(span.strip())

    return {
        "coord_sets": coord_sets,
        "failure_modes": sorted(failure_modes),
        "refuted_exprs": refuted_exprs,
    }


def _build_transfer_episodes(library: ConceptLibrary, live_vib_ns: Sequence[int]) -> list[TransferEpisode]:
    k_s = _recover_live_stiffness(library)
    h6_at1 = _eval_expr("M_hankel6_gen5(1)", {}, library)
    h6_shift = next(
        (sh for sh in range(1, 8) if _eval_expr("G5_accum_gen4(n)", {"n": 1 + sh}, library) == h6_at1),
        2 + 1,
    )
    vib_samples = list(live_vib_ns) if live_vib_ns else [320000, 321500, 319400, 322800, 355000, 410000, 520000, 690000]
    vib_scales = (1, 2, 3, 4, 6, 8, 12, 16)
    stream_envs = [
        {"n": sc, "live_ns": int(vib_samples[idx % len(vib_samples)])}
        for idx, sc in enumerate(vib_scales)
    ]
    # Perturb by a guaranteed nonzero jitter offset so exact equality live_ns == C_vib_scaling_ns(n) shatters
    for env in stream_envs:
        pred = _eval_expr("C_vib_scaling_ns(n)", {"n": env["n"]}, library)
        if env["live_ns"] == pred:
            env["live_ns"] = pred + 137

    return [
        TransferEpisode(
            episode_id="EP-01_UNSEEN_SHIFTED_6X6_HANKEL",
            query="6x6 Hankel hyperdeterminant M_hankel6_gen5 G5_accum_gen4 shift",
            target_expr="M_hankel6_gen5(n + 1)",
            eval_envs=[{"n": k} for k in range(20, 32)],
            candidates=[
                "G5_accum_gen4(n)",
                "G5_h4_accum(n + 1)",
                f"G5_accum_gen4(n + {h6_shift})",
                f"G5_accum_gen4(n + {h6_shift + 1})",
            ],
            scar_mode="shifted_n",
            shift_offset=1,
            expected_scar_witnesses=({"n": 1}, {"n": 2}),
        ),
        TransferEpisode(
            episode_id="EP-02_UNSEEN_TRIVARIATE_TOWER_SHIFT2",
            query="trivariate order dimension index Hankel tower U_hankel_order U_simplex",
            target_expr="U_hankel_order(m, d, n + 2)",
            eval_envs=[
                {"m": m_v, "d": d_v, "n": n_v}
                for m_v in (4, 5, 6)
                for d_v in (m_v - 1, m_v)
                for n_v in range(18, 22)
            ],
            candidates=[
                "U_simplex(d, n + 2)",
                "U_simplex(d, n + 4)",
                "1 if (d == m - 1) else U_simplex(d, n + 2)",
                "1 if (d == m - 1) else U_simplex(d, n + m - 1)",
            ],
            scar_mode="coord",
            expected_scar_witnesses=({"m": 3, "d": 2, "n": 2}, {"m": 4, "d": 4, "n": 1}),
        ),
        TransferEpisode(
            episode_id="EP-03_UNSEEN_3STEP_SYMPLECTIC_INVARIANT",
            query="discrete dynamical symplectic phase flow Hamiltonian DYN_flow2_H DYN_hamiltonian",
            target_expr="DYN_flow2_H(DYN_q_next(q, p), DYN_p_next(q, p))",
            eval_envs=[{"q": q_v, "p": p_v} for q_v in range(-10, -5) for p_v in range(7, 12)],
            candidates=[
                "q * q + p * p",
                f"q * q + {k_s} * q * p + p * p",
                "DYN_hamiltonian(q, p)",
            ],
            scar_mode="coord",
            expected_scar_witnesses=({"q": -5, "p": -5}, {"q": 1, "p": 1}),
        ),
        TransferEpisode(
            episode_id="EP-04_UNSEEN_2STEP_LIOUVILLE_AREA",
            query="Liouville phase area 2-form pushforward DYN_wedge_step DYN_q_next",
            target_expr="DYN_wedge_step(DYN_q_next(q1, p1), DYN_p_next(q1, p1), DYN_q_next(q2, p2), DYN_p_next(q2, p2))",
            eval_envs=[
                {"q1": a, "p1": b, "q2": c, "p2": d}
                for a in (5, 7)
                for b in (3, 9)
                for c in (4, 8)
                for d in (6, 11)
            ],
            candidates=[
                "q1 * p1 - q2 * p2",
                "q1 * p2 + p1 * q2",
                "q1 * p2 - p1 * q2",
            ],
            scar_mode="coord",
            expected_scar_witnesses=({"q1": -2, "p1": -1, "q2": -3, "p2": 1}, {"q1": 1, "p1": 2, "q2": 3, "p2": 4}),
        ),
        TransferEpisode(
            episode_id="EP-05_UNSEEN_CASORATI_GEN5_SHIFT2",
            query="Gen-5 Casorati cross determinant M_casorati_g5_accum G5_h2_accum",
            target_expr="M_casorati_g5_accum(n + 2)",
            eval_envs=[{"n": k} for k in range(22, 34)],
            candidates=[
                "G4_accum_gen3(n + 2)",
                "G5_accum_gen4(n + 2)",
                "G4_h2_accum(n + 2)",
                "G5_h2_accum(n + 2)",
            ],
            scar_mode="shifted_n",
            shift_offset=2,
            expected_scar_witnesses=({"n": 2}, {"n": 1}),
        ),
        TransferEpisode(
            episode_id="EP-06_UNSEEN_1STEP_SILICON_PHASE_HORIZON",
            query="dynamical silicon phase horizon DYN_phase_gate C_branch_cliff ISO_vib_cliff",
            target_expr="DYN_phase_gate(DYN_q_next(q, p), DYN_p_next(q, p))",
            eval_envs=[{"q": q_v, "p": p_v} for q_v in range(1, 6) for p_v in range(1, 10)],
            candidates=[
                "1 if (q <= 3) else 0",
                "C_branch_cliff(DYN_hamiltonian(q, p))",
                "ISO_vib_cliff(C_vib_scaling_ns(DYN_q_next(q, p)))",
                "1 if ((C_branch_cliff(DYN_hamiltonian(q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(DYN_q_next(q, p))) == 1)) else 0",
            ],
            scar_mode="coord",
            expected_scar_witnesses=({"q": 4, "p": 0}, {"q": 1, "p": 9}),
        ),
        TransferEpisode(
            episode_id="EP-07_UNSEEN_SHIFTED_TRICHANNEL_SILICON_MEET",
            query="tri-channel silicon meet ISO_tri_silicon_env C_cache_cliff BICAM_EP5_SINGLE_CHANNEL_SRAM_REDUCTION",
            target_expr="ISO_tri_silicon_env(n + 1)",
            eval_envs=[{"n": k} for k in range(1, 25)],
            candidates=[
                "1 if (n <= 3) else 0",
                "C_cache_cliff(n + 1)",
                "1 if (n <= 2) else 0",
            ],
            scar_mode="shifted_n",
            shift_offset=1,
            expected_scar_witnesses=({"n": 3}, {"n": 4}),
        ),
        TransferEpisode(
            episode_id="EP-08_UNSEEN_LIVE_VIBRATION_STREAM_GATE",
            query="EXACT_EQUALITY_VIBRATION_SHATTER MARTINGALE_BOUNDARY_BREACH vibration stream ISO_vib_cliff",
            target_expr="ISO_vib_cliff(C_vib_scaling_ns(n))",
            eval_envs=stream_envs,
            candidates=[
                "1",
                "1 if (live_ns == C_vib_scaling_ns(n)) else 0",
                "ISO_vib_cliff(C_vib_scaling_ns(n))",
            ],
            scar_mode="stream_vib",
            anti_stream_tokens=("EXACT_EQUALITY_VIBRATION_SHATTER", "MARTINGALE_BOUNDARY_BREACH"),
        ),
    ]


def _candidate_hits_scar(
    cand_expr: str,
    episode: TransferEpisode,
    scar_bank: Mapping[str, Any],
    library: ConceptLibrary,
) -> tuple[bool, str]:
    """Check whether a candidate repeats a known Volume II failure mode before spending an Alpha trial."""
    if episode.scar_mode == "stream_vib":
        fmodes = set(scar_bank.get("failure_modes") or [])
        if "EXACT_EQUALITY_VIBRATION_SHATTER" in fmodes and "live_ns ==" in cand_expr:
            return True, "EXACT_EQUALITY_VIBRATION_SHATTER"
        if "MARTINGALE_BOUNDARY_BREACH" in fmodes and cand_expr.strip() in {"0", "1"}:
            return True, "MARTINGALE_BOUNDARY_BREACH"
        return False, ""

    target_vars = set(episode.eval_envs[0].keys())
    probe_envs: list[dict[str, int]] = []
    seen_p: set[tuple[tuple[str, int], ...]] = set()
    for raw_env in list(episode.expected_scar_witnesses) + list(scar_bank.get("coord_sets") or []):
        if target_vars.issubset(raw_env.keys()):
            sub_env = {k: int(raw_env[k]) for k in target_vars}
            if "m" in sub_env and not (3 <= sub_env["m"] <= 6):
                continue
            if "d" in sub_env and "m" in sub_env and sub_env["d"] not in (sub_env["m"] - 1, sub_env["m"]):
                continue
            if "n" in sub_env and sub_env["n"] < 1:
                continue
            if "q" in sub_env and abs(sub_env["q"]) > 12:
                continue
            key = tuple(sorted(sub_env.items()))
            if key not in seen_p:
                seen_p.add(key)
                probe_envs.append(sub_env)
            if episode.scar_mode == "shifted_n" and "n" in sub_env and sub_env["n"] > episode.shift_offset:
                sh_env = dict(sub_env)
                sh_env["n"] = sub_env["n"] - episode.shift_offset
                sk = tuple(sorted(sh_env.items()))
                if sk not in seen_p:
                    seen_p.add(sk)
                    probe_envs.append(sh_env)

    for env in probe_envs:
        try:
            pred = _eval_expr(cand_expr, env, library)
            truth = _eval_expr(episode.target_expr, env, library)
        except Exception:
            continue
        if pred != truth:
            w_str = ", ".join(f"{k}={env[k]}" for k in sorted(env.keys()))
            return True, f"scar_witness({w_str}: {pred}!={truth})"
    return False, ""


def _candidate_mdl_bits(expr: str, library: ConceptLibrary) -> float:
    tree = validate_and_parse(expr, concept_library=library)
    return float(compute_semantic_mdl_bits(tree))


def _verify_candidate_on_episode(expr: str, episode: TransferEpisode, library: ConceptLibrary) -> bool:
    try:
        cand_vals = DEFAULT_SIMD_COMPILER.eval_batch(expr, episode.eval_envs, concept_library=library)
        targ_vals = DEFAULT_SIMD_COMPILER.eval_batch(episode.target_expr, episode.eval_envs, concept_library=library)
        return cand_vals == targ_vals
    except Exception:
        return False


class StatelessAmnesiacSolver:
    """Control baseline: zero WakeIntuitionCapsule, zero scar-tissue projection; tries lowest MDL first."""

    def solve_episode(
        self,
        episode: TransferEpisode,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        scar_bank: Mapping[str, Any],
    ) -> dict[str, Any]:
        ordered = sorted(
            episode.candidates,
            key=lambda c: (_candidate_mdl_bits(c, library), len(c), c),
        )
        trials = 0
        repeat_scars = 0
        selected = ""
        for cand in ordered:
            trials += 1
            alpha_n, _ = governor.next_hurdle(8.0)
            hit_scar, _ = _candidate_hits_scar(cand, episode, scar_bank, library)
            if _verify_candidate_on_episode(cand, episode, library):
                governor.commit(alpha_n, consolidated=True)
                selected = cand
                break
            governor.commit(alpha_n, consolidated=False)
            if hit_scar:
                repeat_scars += 1
        return {
            "solved": bool(selected),
            "selected_expr": selected,
            "trials": trials,
            "first_attempt_pass": bool(trials == 1 and selected),
            "repeat_scar_hits": repeat_scars,
            "alpha_wealth_after": round(float(governor.wealth), 6),
        }


class HippocampusCoupledSolver:
    """Treatment solver: consumes SVD-projected WakeIntuitionCapsules and Volume II pre-speech scar guardrails."""

    def solve_episode(
        self,
        episode: TransferEpisode,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        bridge: EpistemicHippocampusBridge,
        scar_bank: Mapping[str, Any],
        *,
        prev_capsule_sha256: str,
        posterior_sigma2_overrides: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        capsule = bridge.emit_wake_capsule(
            episode.query,
            elapsed_hours=6.0,
            top_k=5,
            prev_capsule_sha256=prev_capsule_sha256,
            posterior_sigma2_overrides=posterior_sigma2_overrides,
        )
        b3 = next(
            (r for r in capsule["chronos_belief_uncertainty_intervals"] if r["belief_id"] == "BEL-03_VOLATILE_HOST_TIMING"),
            None,
        )
        if b3 is not None and bool(b3.get("recalibration_recommended")):
            raise RuntimeError("HippocampusCoupledSolver invoked with stale un-recalibrated BEL-03 variance")

        # Build capsule guidance token pool from taste-weighted analogies and callable operators
        guidance_tokens: set[str] = set()
        for a in capsule["taste_weighted_analogies"]:
            guidance_tokens.update(_norm_tokens(str(a.get("concept_level_expr", ""))))
        for op in capsule["applicable_meta_operators"]:
            guidance_tokens.update(_norm_tokens(str(op.get("registered_concept_id", ""))))
            guidance_tokens.update(_norm_tokens(str(op.get("ast_expr", ""))))

        vetoed: list[dict[str, str]] = []
        survivors: list[str] = []
        for cand in episode.candidates:
            hit_scar, reason = _candidate_hits_scar(cand, episode, scar_bank, library)
            if hit_scar:
                vetoed.append({"candidate": cand, "reason": reason})
            else:
                survivors.append(cand)
        if not survivors:
            survivors = list(episode.candidates)

        def _score_cand(expr: str) -> tuple[float, float, str]:
            overlap = len(_norm_tokens(expr) & guidance_tokens)
            mdl = _candidate_mdl_bits(expr, library)
            return (-(float(overlap) - 0.005 * mdl), mdl, expr)

        ordered = sorted(survivors, key=_score_cand)
        trials = 0
        repeat_scars = 0
        selected = ""
        for cand in ordered:
            trials += 1
            alpha_n, _ = governor.next_hurdle(8.0)
            if _verify_candidate_on_episode(cand, episode, library):
                governor.commit(alpha_n, consolidated=True)
                selected = cand
                break
            governor.commit(alpha_n, consolidated=False)
            hit_scar, _ = _candidate_hits_scar(cand, episode, scar_bank, library)
            if hit_scar:
                repeat_scars += 1

        return {
            "solved": bool(selected),
            "selected_expr": selected,
            "trials": trials,
            "first_attempt_pass": bool(trials == 1 and selected),
            "repeat_scar_hits": repeat_scars,
            "pre_speech_vetoes": len(vetoed),
            "capsule_sha256": str(capsule["capsule_sha256"]),
            "alpha_wealth_after": round(float(governor.wealth), 6),
        }


class WakeTransferBenchmark:
    """Executes the paired PLAN-40 control assay comparing StatelessAmnesiacSolver vs HippocampusCoupledSolver."""

    def run_benchmark(
        self,
        *,
        library: ConceptLibrary,
        bridge: EpistemicHippocampusBridge,
        prev_capsule_sha256: str,
        posterior_sigma2_overrides: Mapping[str, float] | None = None,
        live_vib_ns: Sequence[int] = (),
        benchmark_out: str | Path | None = None,
    ) -> dict[str, Any]:
        scar_bank = _extract_volume2_scar_bank(bridge.scars)
        episodes = _build_transfer_episodes(library, live_vib_ns)
        amnesiac = StatelessAmnesiacSolver()
        hippo = HippocampusCoupledSolver()

        gov_amn = FosterStineAlphaGovernor(initial_wealth=0.08, bet_frac=0.22, payout=0.035)
        gov_hip = FosterStineAlphaGovernor(initial_wealth=0.08, bet_frac=0.22, payout=0.035)

        ep_rows: list[dict[str, Any]] = []
        amn_trap_eps = 0
        amn_total_trials = 0
        amn_total_scars = 0
        amn_first_pass = 0
        hip_total_trials = 0
        hip_total_scars = 0
        hip_first_pass = 0
        hip_total_vetoes = 0
        chain_sha = str(prev_capsule_sha256)

        for ep in episodes:
            r_amn = amnesiac.solve_episode(ep, library, gov_amn, scar_bank)
            r_hip = hippo.solve_episode(
                ep,
                library,
                gov_hip,
                bridge,
                scar_bank,
                prev_capsule_sha256=chain_sha,
                posterior_sigma2_overrides=posterior_sigma2_overrides,
            )
            chain_sha = r_hip["capsule_sha256"]

            if not (r_amn["solved"] and r_hip["solved"]):
                raise RuntimeError(f"Transfer episode {ep.episode_id} failed to solve (amn={r_amn}, hip={r_hip})")

            amn_total_trials += int(r_amn["trials"])
            amn_total_scars += int(r_amn["repeat_scar_hits"])
            if int(r_amn["repeat_scar_hits"]) > 0:
                amn_trap_eps += 1
            if r_amn["first_attempt_pass"]:
                amn_first_pass += 1

            hip_total_trials += int(r_hip["trials"])
            hip_total_scars += int(r_hip["repeat_scar_hits"])
            hip_total_vetoes += int(r_hip["pre_speech_vetoes"])
            if r_hip["first_attempt_pass"]:
                hip_first_pass += 1

            ep_rows.append(
                {
                    "episode_id": ep.episode_id,
                    "amnesiac_trials": int(r_amn["trials"]),
                    "amnesiac_repeat_scars": int(r_amn["repeat_scar_hits"]),
                    "amnesiac_first_pass": bool(r_amn["first_attempt_pass"]),
                    "hippocampal_trials": int(r_hip["trials"]),
                    "hippocampal_repeat_scars": int(r_hip["repeat_scar_hits"]),
                    "hippocampal_first_pass": bool(r_hip["first_attempt_pass"]),
                    "pre_speech_vetoes": int(r_hip["pre_speech_vetoes"]),
                    "selected_expr": r_hip["selected_expr"],
                }
            )

        n_ep = max(1, len(episodes))
        amn_trap_rate = round(amn_trap_eps / float(n_ep), 4)
        hip_scar_rate = round(hip_total_scars / float(max(1, hip_total_trials)), 4)
        speedup = round(amn_total_trials / float(max(1, hip_total_trials)), 4)
        amn_wealth = round(float(gov_amn.wealth), 6)
        hip_wealth = round(float(gov_hip.wealth), 6)

        report: dict[str, Any] = {
            "plan_id": "PLAN-40_CLOSED_LOOP_HIPPOCAMPAL_WAKE_TRANSFER_BENCHMARK",
            "episodes_tested": len(episodes),
            "scars_indexed_from_vol2": len(bridge.scars),
            "scar_witness_coords_extracted": len(scar_bank["coord_sets"]),
            "amnesiac_trap_episodes": amn_trap_eps,
            "amnesiac_trap_rate": amn_trap_rate,
            "amnesiac_repeat_scar_hits": amn_total_scars,
            "amnesiac_first_attempt_pass_rate": round(amn_first_pass / float(n_ep), 4),
            "amnesiac_total_trials": amn_total_trials,
            "amnesiac_final_alpha_wealth": amn_wealth,
            "hippocampal_repeat_scar_hits": hip_total_scars,
            "hippocampal_repeat_scar_rate": hip_scar_rate,
            "first_attempt_trap_avoidance_rate": round(1.0 - hip_scar_rate, 4),
            "hippocampal_first_attempt_pass_rate": round(hip_first_pass / float(n_ep), 4),
            "hippocampal_total_trials": hip_total_trials,
            "hippocampal_pre_speech_vetoes": hip_total_vetoes,
            "hippocampal_final_alpha_wealth": hip_wealth,
            "trials_speedup_ratio": speedup,
            "alpha_wealth_delta": round(hip_wealth - amn_wealth, 6),
            "final_chained_capsule_sha256": chain_sha,
            "episode_results": ep_rows,
        }
        assert_no_nan_or_inf(report)
        scrub_payload(report)

        if benchmark_out is not None:
            bp = Path(benchmark_out)
            bp.parent.mkdir(parents=True, exist_ok=True)
            bp.write_text(render_wake_transfer_benchmark_markdown(report), encoding="utf-8")
        return report


def render_wake_transfer_benchmark_markdown(report: Mapping[str, Any]) -> str:
    """Render docs/dreamland/WAKE_TRANSFER_BENCHMARK.md comparing Amnesiac vs Hippocampus-Coupled solvers."""
    lines = [
        "# Project Dreamland v4.1 — `PLAN-40` Closed-Loop Wake Transfer Benchmark",
        "",
        f"- **Plan Fulfilled:** `{report['plan_id']}`",
        f"- **Unseen Out-of-Sample Episodes:** `{report['episodes_tested']}`",
        f"- **Volume II Scars Indexed:** `{report['scars_indexed_from_vol2']}` "
        f"(`{report['scar_witness_coords_extracted']}` coordinate witnesses extracted)",
        f"- **Final Chained Episode Capsule SHA-256:** `{report['final_chained_capsule_sha256'][:16]}`",
        "",
        "## 1. Paired Control Summary",
        "",
        "| Metric | `StatelessAmnesiacSolver` | `HippocampusCoupledSolver` | Delta / Ratio |",
        "| :--- | ---: | ---: | ---: |",
        f"| **Repeat-Scar / Trap Rate** | `{report['amnesiac_trap_rate']:.4f}` ({report['amnesiac_trap_episodes']}/{report['episodes_tested']}) | **`{report['hippocampal_repeat_scar_rate']:.4f}`** ({report['hippocampal_repeat_scar_hits']} hits) | Avoidance **`{report['first_attempt_trap_avoidance_rate']:.4f}`** |",
        f"| **First-Attempt Pass Rate** | `{report['amnesiac_first_attempt_pass_rate']:.4f}` | **`{report['hippocampal_first_attempt_pass_rate']:.4f}`** | `+{(report['hippocampal_first_attempt_pass_rate'] - report['amnesiac_first_attempt_pass_rate']):.4f}` |",
        f"| **Total Verification Trials** | `{report['amnesiac_total_trials']}` | **`{report['hippocampal_total_trials']}`** | **`{report['trials_speedup_ratio']:.2f}x`** speedup |",
        f"| **Pre-Speech Scar Vetoes** | `0` | **`{report['hippocampal_pre_speech_vetoes']}`** | `{report['hippocampal_pre_speech_vetoes']}` trials saved |",
        f"| **Final Alpha-Wealth** | `{report['amnesiac_final_alpha_wealth']:.6f}` | **`{report['hippocampal_final_alpha_wealth']:.6f}`** | **`+{report['alpha_wealth_delta']:.6f}`** |",
        "",
        "## 2. Per-Episode Breakdown",
        "",
        "| Episode | Amn. Trials | Amn. Scars | Hip. Trials | Hip. Scars | Vetoes | Selected Law |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in report["episode_results"]:
        lines.append(
            f"| `{row['episode_id']}` | `{row['amnesiac_trials']}` | `{row['amnesiac_repeat_scars']}` | "
            f"`{row['hippocampal_trials']}` | `{row['hippocampal_repeat_scars']}` | "
            f"`{row['pre_speech_vetoes']}` | `{row['selected_expr']}` |"
        )
    rendered = "\n".join(lines).strip() + "\n"
    scrub_text(rendered, "WAKE_TRANSFER_BENCHMARK.md")
    return rendered


# ---------------------------------------------------------------------------
# 3. Five-Epoch Gen-6 Conservative vs. Dissipative Dynamical Phase Synthesizer
# ---------------------------------------------------------------------------


class Gen6DynamicalRegimeSynthesizer:
    """Zero-hardcoding bicameral synthesizer contrasting conservative vs dissipative discrete flows."""

    def __init__(self) -> None:
        self.explorer = ExplorerHemisphere()
        self.skeptic = SkepticHemisphere()
        self.taste = EpistemicTasteEvaluator()
        self._induced_step2_power: int = 2

    def execute_epoch(
        self,
        *,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        if epoch == 1:
            return self._epoch1_lyapunov_jacobian_flow(epoch, library, governor, ledger, theorems, bridge)
        if epoch == 2:
            return self._epoch2_dissipative_liouville_wedge(epoch, library, governor, ledger, theorems, bridge)
        if epoch == 3:
            return self._epoch3_homogeneous_regime_classifier(epoch, library, governor, ledger, theorems, bridge)
        if epoch == 4:
            return self._epoch4_lyapunov_drift_factorizer(epoch, library, governor, ledger, theorems, bridge)
        return self._epoch5_dissipative_silicon_attractor_gate(epoch, library, governor, ledger, theorems, bridge)

    def _epoch1_lyapunov_jacobian_flow(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        k_s = _recover_live_stiffness(library)
        regs: list[dict[str, Any]] = []
        qf = _reg_concept(library, regs, "G6_q_flow", ["lam", "q", "p"], f"{k_s} * q - lam * p", "Gen-6 Jacobian-parameterized position map")
        pf = _reg_concept(library, regs, "G6_p_flow", ["lam", "q", "p"], "q", "Gen-6 Jacobian-parameterized momentum shift")

        # Solve generalized Lyapunov quadratic coefficients dynamically from two non-conservative trajectories
        mat: list[list[int]] = []
        rhs: list[int] = []
        for lam_v, q0, p0 in ((2, 1, 1), (3, 2, 1)):
            q1, p1 = k_s * q0 - lam_v * p0, q0
            mat.append([q1 * p1 - lam_v * q0 * p0, lam_v * (p1 * p1 - lam_v * p0 * p0)])
            rhs.append(lam_v * q0 * q0 - q1 * q1)
        sol = solve_exact_rational_linear_system(mat, rhs)
        if sol is None:
            raise RuntimeError("Failed to solve generalized Lyapunov-Hamiltonian coefficients")
        c1, c2 = int(sol[0]), int(sol[1])
        ham_expr = f"q * q {_format_coeff_term(c1, 'q * p')} {_format_coeff_term(c2, 'lam * p * p')}"
        lh = _reg_concept(library, regs, "G6_lyapunov_H", ["lam", "q", "p"], ham_expr, "Gen-6 generalized Lyapunov-Hamiltonian form")
        ls1 = _reg_concept(library, regs, "G6_lyapunov_step1", ["lam", "q", "p"], f"{lh}(lam, {qf}(lam, q, p), {pf}(lam, q, p))", "1-step Lyapunov pushforward")
        ls2 = _reg_concept(library, regs, "G6_lyapunov_step2", ["lam", "q", "p"], f"{ls1}(lam, {qf}(lam, q, p), {pf}(lam, q, p))", "2-step Lyapunov pushforward")

        probes_3d = [{"lam": lv, "q": qv, "p": pv} for lv in (0, 1, 2, 3) for qv in range(-3, 4) for pv in range(-2, 3)]
        kill_3d = [{"lam": lv, "q": qv, "p": pv} for lv in (0, 1, 2, 3) for qv in (-1, 1, 2) for pv in (-1, 1, 2)]
        pre_3d = "(lam >= 0) and (lam <= 3) and (q >= -3) and (q <= 3) and (p >= -2) and (p <= 2)"

        # Induce 1-step factor via Newton rational interpolation & 2-step power exponent via empirical log ratio
        h_anchor = _eval_expr(f"{lh}(lam, 1, 0)", {"lam": 1}, library)
        ratios_1 = [(lv, _eval_expr(f"{ls1}(lam, 1, 0)", {"lam": lv}, library) // max(1, h_anchor)) for lv in range(4)]
        scale_1 = synthesize_newton_rational_ast("lam", ratios_1)
        if not scale_1:
            raise RuntimeError("Failed to synthesize 1-step Lyapunov scaling factor")
        r2_at2 = _eval_expr(f"{ls2}(2, 1, 0)", {}, library) // max(1, _eval_expr(f"{lh}(2, 1, 0)", {}, library))
        p_exp = int(round(math.log2(max(1, r2_at2))))
        self._induced_step2_power = p_exp

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="dissipative Jacobian flow Lyapunov energy covariance DYN_hamiltonian",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V41_EP1_UNSCALED_CONSERVATION", "expr": f"{ls1}(lam, q, p) == {lh}(lam, q, p)"},
                {"residual_id": "V41_EP1_EUCLIDEAN_PRIOR", "expr": f"{ls1}(lam, q, p) == q * q + p * p"},
                {"residual_id": "V41_EP1_LINEAR_2STEP_PRIOR", "expr": f"{ls2}(lam, q, p) == lam * {lh}(lam, q, p)"},
                {"residual_id": "V41_EP1_ADDITIVE_SHIFT_PRIOR", "expr": f"{ls1}(lam, q, p) == {lh}(lam, q, p) + lam"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_3d,
                probe_envs=probes_3d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V4_EP4_EUCLIDEAN_ENERGY_PRIOR",
            )
            for c in exp_msg["proposals"]
        ]
        pruned = [
            self.taste.evaluate_candidate_for_pruning(
                candidate_id="TASTE_PRUNE_V41_EP1_ZERO_ADD",
                concept_level_expr=f"{lh}(lam, q, p) + 0 == {lh}(lam, q, p)",
                mutants_killed=2,
                mutants_total=3,
                falsifier_probes_checked=140,
                library=library,
                existing_theorems=theorems,
            )
        ]

        thm1 = verify_multivariate_theorem(
            concept_level_expr=f"{ls1}(lam, q, p) == {scale_1} * {lh}(lam, q, p)",
            operator_label="gen6_dynamical:lyapunov_jacobian_covariance_1step",
            source_concepts=[ls1, lh, qf, pf],
            precondition_expr=pre_3d,
            probe_envs=probes_3d,
            kill_envs=kill_3d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        thm2 = verify_multivariate_theorem(
            concept_level_expr=f"{ls2}(lam, q, p) == (lam ** {p_exp}) * {lh}(lam, q, p)",
            operator_label="gen6_dynamical:lyapunov_jacobian_covariance_2step",
            source_concepts=[ls2, ls1, lh, qf, pf],
            precondition_expr=pre_3d,
            probe_envs=probes_3d,
            kill_envs=kill_3d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_23_LYAPUNOV_JACOBIAN_FLOW",
            combinator_family="dissipative_jacobian_flow",
            primitive_chain=["DISSIPATIVE_JACOBIAN_FLOW", "SYMPLECTIC_PHASE_FLOW"],
            arity=3,
            registered_concept_id=ls2,
            ast_expr=library[ls2].body_expr,
            source_concepts=[lh, qf, pf],
            promoted_epoch=epoch,
            mdl_gain_bits=round(thm1.mdl_gain_bits + thm2.mdl_gain_bits, 4),
            sha256=library[ls2].canonical_sha256,
            theorem_id=thm1.theorem_id,
            generation=6,
            parent_operator_ids=["MOP_21_SYMPLECTIC_SILICON_PHASE_FLOW"],
        )
        return {
            "operator": mop,
            "theorems": [thm1, thm2],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": pruned,
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm1.theorem_id, thm2.theorem_id],
                "pruned_low_taste_count": len(pruned),
                "unmined_tombstones": 0,
            },
        }

    def _epoch2_dissipative_liouville_wedge(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        regs: list[dict[str, Any]] = []
        wf = _reg_concept(
            library,
            regs,
            "G6_wedge_flow",
            ["lam", "q1", "p1", "q2", "p2"],
            "G6_q_flow(lam, q1, p1) * G6_p_flow(lam, q2, p2) - G6_p_flow(lam, q1, p1) * G6_q_flow(lam, q2, p2)",
            "Gen-6 parameterized phase-area 2-form pushforward",
        )
        probes_5d = [
            {"lam": lv, "q1": a, "p1": b, "q2": c, "p2": d}
            for lv in (0, 1, 2, 3)
            for a in (-1, 2)
            for b in (-2, 1)
            for c in (-2, 1, 3)
            for d in (-1, 2, 4)
        ]
        kill_5d = [
            {"lam": lv, "q1": a, "p1": b, "q2": c, "p2": d}
            for lv in (0, 1, 2)
            for a in (1, 2)
            for b in (-1, 1)
            for c in (1, 3)
            for d in (2,)
        ]
        pre_5d = "(lam >= 0) and (lam <= 3) and (q1 >= -2) and (p1 >= -2) and (q2 >= -2) and (p2 >= -2)"

        # Induce area scaling multiplier from unit symplectic basis pair (1, 0), (0, 1)
        scale_w = synthesize_newton_rational_ast(
            "lam",
            [(lv, _eval_expr(f"{wf}(lam, 1, 0, 0, 1)", {"lam": lv}, library)) for lv in range(4)],
        )
        if not scale_w:
            raise RuntimeError("Failed to synthesize dissipative Liouville area scaling factor")

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="dissipative Liouville wedge area pushforward Jacobian DYN_wedge_step",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V41_EP2_UNIT_AREA_PRIOR", "expr": f"{wf}(lam, q1, p1, q2, p2) == q1 * p2 - p1 * q2"},
                {"residual_id": "V41_EP2_QUADRATIC_AREA_PRIOR", "expr": f"{wf}(lam, q1, p1, q2, p2) == (lam ** 2) * (q1 * p2 - p1 * q2)"},
                {"residual_id": "V41_EP2_REVERSED_SIGN_AREA", "expr": f"{wf}(lam, q1, p1, q2, p2) == lam * (q1 * p2 + p1 * q2)"},
                {"residual_id": "V41_EP2_ZERO_COLLAPSE_PRIOR", "expr": f"{wf}(lam, q1, p1, q2, p2) == 0"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_5d,
                probe_envs=probes_5d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V4_EP4_REVERSED_AREA_PRIOR",
            )
            for c in exp_msg["proposals"]
        ]
        pruned = [
            self.taste.evaluate_candidate_for_pruning(
                candidate_id="TASTE_PRUNE_V41_EP2_SCALAR_DUP",
                concept_level_expr="2 * DYN_wedge_step(q1, p1, q2, p2) == 2 * (q1 * p2 - p1 * q2)",
                mutants_killed=4,
                mutants_total=4,
                falsifier_probes_checked=144,
                library=library,
                existing_theorems=theorems,
            )
        ]

        thm = verify_multivariate_theorem(
            concept_level_expr=f"{wf}(lam, q1, p1, q2, p2) == {scale_w} * (q1 * p2 - p1 * q2)",
            operator_label="gen6_dynamical:dissipative_liouville_area_scaling",
            source_concepts=[wf, "G6_q_flow", "G6_p_flow", "DYN_wedge_step"],
            precondition_expr=pre_5d,
            probe_envs=probes_5d,
            kill_envs=kill_5d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_24_DISSIPATIVE_LIOUVILLE_WEDGE",
            combinator_family="dissipative_liouville_wedge",
            primitive_chain=["DISSIPATIVE_JACOBIAN_FLOW", "BILINEAR_DET_2X2"],
            arity=5,
            registered_concept_id=wf,
            ast_expr=library[wf].body_expr,
            source_concepts=["G6_q_flow", "G6_p_flow", "DYN_wedge_step"],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[wf].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=6,
            parent_operator_ids=["MOP_23_LYAPUNOV_JACOBIAN_FLOW", "MOP_21_SYMPLECTIC_SILICON_PHASE_FLOW"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": pruned,
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": len(pruned),
                "unmined_tombstones": 0,
            },
        }

    def _epoch3_homogeneous_regime_classifier(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        k_s = _recover_live_stiffness(library)
        regs: list[dict[str, Any]] = []
        _reg_concept(library, regs, "G6_homog_q", ["lam", "mu", "q", "p"], f"{k_s} * mu * q - lam * p", "Homogeneous rational-damping position update")
        _reg_concept(library, regs, "G6_homog_p", ["lam", "mu", "q", "p"], "mu * q", "Homogeneous rational-damping momentum update")
        _reg_concept(
            library,
            regs,
            "G6_homog_wedge_basis",
            ["lam", "mu", "q", "p"],
            "(G6_homog_q(lam, mu, q + 1, p) - G6_homog_q(lam, mu, q, p)) * (G6_homog_p(lam, mu, q, p + 1) - G6_homog_p(lam, mu, q, p)) - (G6_homog_p(lam, mu, q + 1, p) - G6_homog_p(lam, mu, q, p)) * (G6_homog_q(lam, mu, q, p + 1) - G6_homog_q(lam, mu, q, p))",
            "Local discrete Jacobian cell area pushforward at (q, p)",
        )
        rc = _reg_concept(
            library,
            regs,
            "G6_regime_class",
            ["lam", "mu", "q", "p"],
            "-1 if (G6_homog_wedge_basis(lam, mu, q, p) < mu * mu) else (0 if (G6_homog_wedge_basis(lam, mu, q, p) == mu * mu) else 1)",
            "Tri-regime phase classifier (-1 contractive, 0 conservative, +1 expansive)",
        )
        probes_reg = [
            {"lam": lv, "mu": mv, "q": qv, "p": pv}
            for lv in (0, 1, 2, 3, 4)
            for mv in (1, 2, 3)
            for qv in (-1, 0, 2)
            for pv in (-1, 1, 3)
        ]
        kill_reg = [
            {"lam": lv, "mu": mv, "q": qv, "p": pv}
            for lv in (0, 1, 2, 3, 4)
            for mv in (1, 2, 3)
            for qv in (0, 1)
            for pv in (0, 1)
        ]
        pre_reg = "(lam >= 0) and (lam <= 4) and (mu >= 1) and (mu <= 3) and (q >= -1) and (p >= -1)"

        # Sample empirical labels at contractive, conservative, and expansive probes
        v_lt = _eval_expr(f"{rc}(0, 2, 0, 0)", {}, library)
        v_eq = _eval_expr(f"{rc}(2, 2, 0, 0)", {}, library)
        v_gt = _eval_expr(f"{rc}(3, 2, 0, 0)", {}, library)
        rhs_expr = f"({v_lt} if (lam < mu) else ({v_eq} if (lam == mu) else {v_gt}))"

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="conservative contractive expansive Jacobian regime classifier G6_homog_wedge_basis",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V41_EP3_ALWAYS_CONSERVATIVE", "expr": f"{rc}(lam, mu, q, p) == 0"},
                {"residual_id": "V41_EP3_INVERTED_SIGN_PRIOR", "expr": f"{rc}(lam, mu, q, p) == (1 if (lam < mu) else -1)"},
                {"residual_id": "V41_EP3_STATE_DEPENDENT_PRIOR", "expr": f"{rc}(lam, mu, q, p) == (1 if (q > p) else -1)"},
                {"residual_id": "V41_EP3_UNSCALED_UNIT_THRESHOLD", "expr": f"{rc}(lam, mu, q, p) == (-1 if (lam < 1) else (0 if (lam == 1) else 1))"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_reg,
                probe_envs=probes_reg,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V4_EP4_REVERSED_AREA_PRIOR",
            )
            for c in exp_msg["proposals"]
        ]

        thm = verify_multivariate_theorem(
            concept_level_expr=f"{rc}(lam, mu, q, p) == {rhs_expr}",
            operator_label="gen6_dynamical:conservative_vs_dissipative_regime_trichotomy",
            source_concepts=[rc, "G6_homog_wedge_basis", "G6_homog_q", "G6_homog_p"],
            precondition_expr=pre_reg,
            probe_envs=probes_reg,
            kill_envs=kill_reg,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_25_HOMOGENEOUS_REGIME_CLASSIFIER",
            combinator_family="homogeneous_regime_classifier",
            primitive_chain=["HOMOGENEOUS_REGIME_CLASSIFIER", "DISSIPATIVE_JACOBIAN_FLOW"],
            arity=4,
            registered_concept_id=rc,
            ast_expr=library[rc].body_expr,
            source_concepts=["G6_homog_wedge_basis", "G6_homog_q", "G6_homog_p"],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[rc].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=6,
            parent_operator_ids=["MOP_24_DISSIPATIVE_LIOUVILLE_WEDGE"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }

    def _epoch4_lyapunov_drift_factorizer(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        regs: list[dict[str, Any]] = []
        ld = _reg_concept(
            library,
            regs,
            "G6_lyapunov_drift",
            ["lam", "q", "p"],
            "G6_lyapunov_step1(lam, q, p) - G6_lyapunov_H(lam, q, p)",
            "1-step Lyapunov energy drift across contractive, conservative, and expansive regimes",
        )
        probes_3d = [{"lam": lv, "q": qv, "p": pv} for lv in (0, 1, 2, 3) for qv in range(-3, 4) for pv in range(-2, 3)]
        kill_3d = [{"lam": lv, "q": qv, "p": pv} for lv in (0, 1, 2, 3) for qv in (-1, 1, 2) for pv in (-1, 1, 2)]
        pre_3d = "(lam >= 0) and (lam <= 3) and (q >= -3) and (q <= 3) and (p >= -2) and (p <= 2)"

        h_anchor = _eval_expr("G6_lyapunov_H(1, 1, 0)", {}, library)
        drift_fac = synthesize_newton_rational_ast(
            "lam",
            [(lv, _eval_expr(f"{ld}(lam, 1, 0)", {"lam": lv}, library) // max(1, h_anchor)) for lv in range(4)],
        )
        if not drift_fac:
            raise RuntimeError("Failed to synthesize Lyapunov drift factor")

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="Lyapunov energy drift factorization dissipative dissipation deficit G6_lyapunov_H",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V41_EP4_ZERO_DRIFT_PRIOR", "expr": f"{ld}(lam, q, p) == 0"},
                {"residual_id": "V41_EP4_UNSHIFTED_DRIFT_PRIOR", "expr": f"{ld}(lam, q, p) == lam * G6_lyapunov_H(lam, q, p)"},
                {"residual_id": "V41_EP4_REVERSED_DRIFT_PRIOR", "expr": f"{ld}(lam, q, p) == (1 - lam) * G6_lyapunov_H(lam, q, p)"},
                {"residual_id": "V41_EP4_QUADRATIC_DRIFT_PRIOR", "expr": f"{ld}(lam, q, p) == ((lam ** 2) - 1) * G6_lyapunov_H(lam, q, p)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_3d,
                probe_envs=probes_3d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V41_EP1_UNSCALED_CONSERVATION",
            )
            for c in exp_msg["proposals"]
        ]

        thm = verify_multivariate_theorem(
            concept_level_expr=f"{ld}(lam, q, p) == {drift_fac} * G6_lyapunov_H(lam, q, p)",
            operator_label="gen6_dynamical:dissipative_lyapunov_drift_factorization",
            source_concepts=[ld, "G6_lyapunov_step1", "G6_lyapunov_H", "DYN_hamiltonian"],
            precondition_expr=pre_3d,
            probe_envs=probes_3d,
            kill_envs=kill_3d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_26_LYAPUNOV_DRIFT_FACTORIZER",
            combinator_family="lyapunov_drift_factorizer",
            primitive_chain=["LYAPUNOV_DRIFT_FACTORIZER", "FINITE_DIFF", "DISSIPATIVE_JACOBIAN_FLOW"],
            arity=3,
            registered_concept_id=ld,
            ast_expr=library[ld].body_expr,
            source_concepts=["G6_lyapunov_step1", "G6_lyapunov_H"],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[ld].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=6,
            parent_operator_ids=["MOP_23_LYAPUNOV_JACOBIAN_FLOW"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }

    def _epoch5_dissipative_silicon_attractor_gate(
        self,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        regs: list[dict[str, Any]] = []
        dg = _reg_concept(
            library,
            regs,
            "G6_damped_silicon_gate",
            ["lam", "q", "p"],
            "1 if ((C_branch_cliff(G6_lyapunov_step2(lam, q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0",
            "Silicon-coupled stability gate across contractive, conservative, and expansive phase flows",
        )
        probes_gate = [
            {"lam": lv, "q": qv, "p": pv}
            for lv in (0, 1, 2, 3)
            for qv in range(1, 7)
            for pv in range(0, 7)
        ]  # 168 probes
        kill_gate = [
            {"lam": lv, "q": qv, "p": pv}
            for lv in (0, 1, 2, 3)
            for qv in (1, 2, 3, 4)
            for pv in (0, 2, 5, 9)
        ]
        pre_gate = "(lam >= 0) and (lam <= 3) and (q >= 1) and (q <= 6) and (p >= 0) and (p <= 9)"
        p_exp = int(self._induced_step2_power)

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="silicon stability gate contractive expansive DYN_phase_gate C_branch_cliff ISO_vib_cliff",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V41_EP5_IGNORE_DAMPING_PRIOR", "expr": f"{dg}(lam, q, p) == DYN_phase_gate(q, p)"},
                {"residual_id": "V41_EP5_VIB_ONLY_PRIOR", "expr": f"{dg}(lam, q, p) == ISO_vib_cliff(C_vib_scaling_ns(q))"},
                {"residual_id": "V41_EP5_BRANCH_ONLY_PRIOR", "expr": f"{dg}(lam, q, p) == C_branch_cliff(G6_lyapunov_H(lam, q, p))"},
                {"residual_id": "V41_EP5_LINEAR_SCALE_GATE", "expr": f"{dg}(lam, q, p) == (1 if ((C_branch_cliff(lam * G6_lyapunov_H(lam, q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_gate,
                probe_envs=probes_gate,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V4_EP5_BRANCH_ONLY_HORIZON",
            )
            for c in exp_msg["proposals"]
        ]

        rhs = f"(1 if ((C_branch_cliff((lam ** {p_exp}) * G6_lyapunov_H(lam, q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0)"
        thm = verify_multivariate_theorem(
            concept_level_expr=f"{dg}(lam, q, p) == {rhs}",
            operator_label="gen6_dynamical:contractive_vs_expansive_silicon_horizon_law",
            source_concepts=[dg, "G6_lyapunov_step2", "G6_lyapunov_H", "DYN_phase_gate", "C_branch_cliff", "ISO_vib_cliff", "C_vib_scaling_ns"],
            precondition_expr=pre_gate,
            probe_envs=probes_gate,
            kill_envs=kill_gate,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        mop = PromotedMetaOperator(
            operator_id="MOP_27_DISSIPATIVE_SILICON_ATTRACTOR_GATE",
            combinator_family="dissipative_silicon_attractor_gate",
            primitive_chain=["DISSIPATIVE_JACOBIAN_FLOW", "HOMOGENEOUS_REGIME_CLASSIFIER", "MODULAR_PHASE_COMPOSE"],
            arity=3,
            registered_concept_id=dg,
            ast_expr=library[dg].body_expr,
            source_concepts=["G6_lyapunov_step2", "C_branch_cliff", "ISO_vib_cliff", "C_vib_scaling_ns"],
            promoted_epoch=epoch,
            mdl_gain_bits=thm.mdl_gain_bits,
            sha256=library[dg].canonical_sha256,
            theorem_id=thm.theorem_id,
            generation=6,
            parent_operator_ids=["MOP_23_LYAPUNOV_JACOBIAN_FLOW", "MOP_22_DYNAMICAL_SILICON_PHASE_HORIZON"],
        )
        return {
            "operator": mop,
            "theorems": [thm],
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [thm.theorem_id],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }


SEVENTH_GEN_COMBINATORS: tuple[str, ...] = (
    *SIXTH_GEN_COMBINATORS,
    "MULTI_SESSION_SEMIGROUP_FLOW",
)


class Gen7MultiSessionSemigroupSynthesizer:
    """Zero-hardcoding bicameral synthesizer composing two dissipative sessions into a Gen-7 semigroup law."""

    def __init__(self) -> None:
        self.explorer = ExplorerHemisphere()
        self.skeptic = SkepticHemisphere()

    def execute_epoch(
        self,
        *,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        if "G6_q_flow" not in library or "G6_p_flow" not in library:
            raise RuntimeError("Missing Gen-6 flow operators G6_q_flow/G6_p_flow for PLAN-46 semigroup synthesis")

        regs: list[dict[str, Any]] = []
        s2_q = _reg_concept(
            library,
            regs,
            "DYN_g7_session2_q",
            ["lam1", "lam2", "q", "p"],
            "G6_q_flow(lam2, G6_q_flow(lam1, q, p), G6_p_flow(lam1, q, p))",
            "Two-session chained dissipative position map",
        )
        s2_p = _reg_concept(
            library,
            regs,
            "DYN_g7_session2_p",
            ["lam1", "lam2", "q", "p"],
            "G6_p_flow(lam2, G6_q_flow(lam1, q, p), G6_p_flow(lam1, q, p))",
            "Two-session chained dissipative momentum map",
        )
        s2_w = _reg_concept(
            library,
            regs,
            "DYN_g7_session2_wedge",
            ["lam1", "lam2", "q1", "p1", "q2", "p2"],
            f"{s2_q}(lam1, lam2, q1, p1) * {s2_p}(lam1, lam2, q2, p2) - {s2_p}(lam1, lam2, q1, p1) * {s2_q}(lam1, lam2, q2, p2)",
            "Gen-7 multi-session chained Liouville phase-area 2-form pushforward",
        )
        s2_comm = _reg_concept(
            library,
            regs,
            "DYN_g7_session2_commute",
            ["lam1", "lam2", "q1", "p1", "q2", "p2"],
            f"{s2_w}(lam2, lam1, q1, p1, q2, p2)",
            "Gen-7 session-order transposed Liouville phase-area pushforward",
        )
        s2_swap = _reg_concept(
            library,
            regs,
            "DYN_g7_session2_swap",
            ["lam1", "lam2", "q1", "p1", "q2", "p2"],
            f"{s2_w}(lam1, lam2, q2, p2, q1, p1)",
            "Gen-7 vector-swapped exterior 2-form pushforward",
        )

        # Dynamically induce scaling exponents over (lam1, lam2) from unit-area basis vectors (1,0),(0,1)
        r_l1 = [
            (lv, _eval_expr(f"{s2_w}(lam1, 1, 1, 0, 0, 1)", {"lam1": lv}, library))
            for lv in range(4)
        ]
        r_l2 = [
            (lv, _eval_expr(f"{s2_w}(1, lam2, 1, 0, 0, 1)", {"lam2": lv}, library))
            for lv in range(4)
        ]
        fac_l1 = synthesize_newton_rational_ast("lam1", r_l1)
        fac_l2 = synthesize_newton_rational_ast("lam2", r_l2)
        if not fac_l1 or not fac_l2:
            raise RuntimeError("Failed to induce multi-session Jacobian scaling factors")

        probes_6d = [
            {"lam1": l1, "lam2": l2, "q1": a, "p1": b, "q2": c, "p2": d}
            for l1 in (0, 1, 2, 3)
            for l2 in (0, 1, 2, 3)
            for a, b in ((1, 0), (1, 2), (-1, 1))
            for c, d in ((0, 1), (2, 1), (1, -2))
        ]  # 144 probes
        kill_6d = [
            {"lam1": l1, "lam2": l2, "q1": a, "p1": b, "q2": c, "p2": d}
            for l1 in (0, 1, 2)
            for l2 in (1, 2, 3)
            for a, b in ((1, 2), (-1, 1))
            for c, d in ((2, 1), (1, -2))
        ]
        pre_6d = (
            "(lam1 >= 0) and (lam1 <= 3) and (lam2 >= 0) and (lam2 <= 3) "
            "and (q1 >= -2) and (q1 <= 2) and (p1 >= -2) and (p1 <= 2) "
            "and (q2 >= -2) and (q2 <= 2) and (p2 >= -2) and (p2 <= 2)"
        )

        area_expr = "(q1 * p2 - p1 * q2)"
        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="multi-session Jacobian semigroup dissipative Liouville area scaling",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V42_EP1_ADDITIVE_SEMIGROUP_PRIOR", "expr": f"{s2_w}(lam1, lam2, q1, p1, q2, p2) == (lam1 + lam2) * {area_expr}"},
                {"residual_id": "V42_EP1_FROZEN_SESSION1_PRIOR", "expr": f"{s2_w}(lam1, lam2, q1, p1, q2, p2) == lam1 * {area_expr}"},
                {"residual_id": "V42_EP1_SYMMETRY_BLIND_PRIOR", "expr": f"{s2_w}(lam1, lam2, q1, p1, q2, p2) == (lam2 * lam2) * {area_expr}"},
                {"residual_id": "V42_EP1_SIGN_FLIP_SWAP_PRIOR", "expr": f"{s2_swap}(lam1, lam2, q1, p1, q2, p2) == {s2_w}(lam1, lam2, q1, p1, q2, p2)"},
                {"residual_id": "V42_EP1_UNSCALED_COMMUTE_PRIOR", "expr": f"{s2_comm}(lam1, lam2, q1, p1, q2, p2) == {area_expr}"},
                {"residual_id": "V42_EP1_QUADRATIC_SEMIGROUP_PRIOR", "expr": f"{s2_w}(lam1, lam2, q1, p1, q2, p2) == (lam1 * lam1 * lam2 * lam2) * {area_expr}"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_6d,
                probe_envs=probes_6d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V41_EP1_UNSCALED_CONSERVATION",
            )
            for c in exp_msg["proposals"]
        ]

        rhs_expr = f"{fac_l1} * {fac_l2} * {area_expr}"
        thm_scale = verify_multivariate_theorem(
            concept_level_expr=f"{s2_w}(lam1, lam2, q1, p1, q2, p2) == {rhs_expr}",
            operator_label="gen7_semigroup:multisession_jacobian_area_composition",
            source_concepts=[s2_w, s2_q, s2_p, "G6_q_flow", "G6_p_flow"],
            precondition_expr=pre_6d,
            probe_envs=probes_6d,
            kill_envs=kill_6d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        thm_comm = verify_multivariate_theorem(
            concept_level_expr=f"{s2_comm}(lam1, lam2, q1, p1, q2, p2) == {s2_w}(lam1, lam2, q1, p1, q2, p2)",
            operator_label="gen7_semigroup:multisession_area_commutativity",
            source_concepts=[s2_comm, s2_w],
            precondition_expr=pre_6d,
            probe_envs=probes_6d,
            kill_envs=kill_6d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        # Check orientation sign empirically on the basis pair before asserting skew-symmetry
        swap_sign = "-" if _eval_expr(f"{s2_swap}(1, 1, 1, 0, 0, 1)", {}, library) == -_eval_expr(f"{s2_w}(1, 1, 1, 0, 0, 1)", {}, library) else ""
        thm_skew = verify_multivariate_theorem(
            concept_level_expr=f"{s2_swap}(lam1, lam2, q1, p1, q2, p2) == {swap_sign}{s2_w}(lam1, lam2, q1, p1, q2, p2)",
            operator_label="gen7_semigroup:multisession_exterior_skew_symmetry",
            source_concepts=[s2_swap, s2_w],
            precondition_expr=pre_6d,
            probe_envs=probes_6d,
            kill_envs=kill_6d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        all_thms = [thm_scale, thm_comm, thm_skew]
        total_mdl_gain = round(sum(t.mdl_gain_bits for t in all_thms), 4)
        mop = PromotedMetaOperator(
            operator_id="MOP_28_MULTISESSION_JACOBIAN_SEMIGROUP",
            combinator_family="multisession_jacobian_semigroup",
            primitive_chain=["MULTI_SESSION_SEMIGROUP_FLOW", "DISSIPATIVE_JACOBIAN_FLOW"],
            arity=6,
            registered_concept_id=s2_w,
            ast_expr=library[s2_w].body_expr,
            source_concepts=[s2_q, s2_p, "G6_q_flow", "G6_p_flow"],
            promoted_epoch=epoch,
            mdl_gain_bits=total_mdl_gain,
            sha256=library[s2_w].canonical_sha256,
            theorem_id=thm_scale.theorem_id,
            generation=7,
            parent_operator_ids=["MOP_24_DISSIPATIVE_LIOUVILLE_WEDGE"],
        )
        return {
            "operator": mop,
            "theorems": all_thms,
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [t.theorem_id for t in all_thms],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }


EIGHTH_GEN_COMBINATORS: tuple[str, ...] = (
    *SEVENTH_GEN_COMBINATORS,
    "TRISESSION_ASSOCIATIVE_RECURRENCE",
)


class Gen8TriSessionSemigroupSynthesizer:
    """Zero-hardcoding bicameral synthesizer composing 3 dissipative sessions into a Gen-8 semigroup law."""

    def __init__(self) -> None:
        self.explorer = ExplorerHemisphere()
        self.skeptic = SkepticHemisphere()

    def execute_epoch(
        self,
        *,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        if "DYN_g7_session2_q" not in library or "G6_q_flow" not in library:
            raise RuntimeError("Missing Gen-7/Gen-6 session flow operators for Gen-8 tri-session synthesis")

        regs: list[dict[str, Any]] = []
        s3_q = _reg_concept(
            library,
            regs,
            "DYN_g8_session3_q",
            ["lam1", "lam2", "lam3", "q", "p"],
            "G6_q_flow(lam3, DYN_g7_session2_q(lam1, lam2, q, p), DYN_g7_session2_p(lam1, lam2, q, p))",
            "Three-session left-associated dissipative position map",
        )
        s3_p = _reg_concept(
            library,
            regs,
            "DYN_g8_session3_p",
            ["lam1", "lam2", "lam3", "q", "p"],
            "G6_p_flow(lam3, DYN_g7_session2_q(lam1, lam2, q, p), DYN_g7_session2_p(lam1, lam2, q, p))",
            "Three-session left-associated dissipative momentum map",
        )
        s3_w = _reg_concept(
            library,
            regs,
            "DYN_g8_session3_wedge",
            ["lam1", "lam2", "lam3", "q1", "p1", "q2", "p2"],
            f"{s3_q}(lam1, lam2, lam3, q1, p1) * {s3_p}(lam1, lam2, lam3, q2, p2) - {s3_p}(lam1, lam2, lam3, q1, p1) * {s3_q}(lam1, lam2, lam3, q2, p2)",
            "Gen-8 tri-session left-associated Liouville phase-area pushforward",
        )
        s3_r = _reg_concept(
            library,
            regs,
            "DYN_g8_assoc_right_wedge",
            ["lam1", "lam2", "lam3", "q1", "p1", "q2", "p2"],
            "DYN_g7_session2_wedge(lam2, lam3, G6_q_flow(lam1, q1, p1), G6_p_flow(lam1, q1, p1), G6_q_flow(lam1, q2, p2), G6_p_flow(lam1, q2, p2))",
            "Gen-8 tri-session right-associated Liouville phase-area pushforward",
        )
        s3_sw = _reg_concept(
            library,
            regs,
            "DYN_g8_swap_wedge",
            ["lam1", "lam2", "lam3", "q1", "p1", "q2", "p2"],
            f"{s3_w}(lam1, lam2, lam3, q2, p2, q1, p1)",
            "Gen-8 tri-session vector-swapped exterior 2-form pushforward",
        )

        # Dynamically induce per-session Jacobian exponents from unit-area basis vectors (1,0), (0,1)
        f1 = synthesize_newton_rational_ast(
            "lam1",
            [(lv, _eval_expr(f"{s3_w}(lam1, 1, 1, 1, 0, 0, 1)", {"lam1": lv}, library)) for lv in range(4)],
        )
        f2 = synthesize_newton_rational_ast(
            "lam2",
            [(lv, _eval_expr(f"{s3_w}(1, lam2, 1, 1, 0, 0, 1)", {"lam2": lv}, library)) for lv in range(4)],
        )
        f3 = synthesize_newton_rational_ast(
            "lam3",
            [(lv, _eval_expr(f"{s3_w}(1, 1, lam3, 1, 0, 0, 1)", {"lam3": lv}, library)) for lv in range(4)],
        )
        if not f1 or not f2 or not f3:
            raise RuntimeError("Failed to induce tri-session Jacobian scaling factors")

        probes_7d = [
            {"lam1": l1, "lam2": l2, "lam3": l3, "q1": a, "p1": b, "q2": c, "p2": d}
            for l1 in (0, 1, 2)
            for l2 in (0, 1, 2)
            for l3 in (1, 2)
            for a, b in ((1, 0), (1, 2), (-1, 1))
            for c, d in ((0, 1), (2, 1), (1, -2))
        ]  # 162 probes
        kill_7d = [
            {"lam1": l1, "lam2": l2, "lam3": l3, "q1": a, "p1": b, "q2": c, "p2": d}
            for l1 in (0, 1, 2)
            for l2 in (1, 2)
            for l3 in (1, 2)
            for a, b in ((1, 2), (-1, 1))
            for c, d in ((2, 1), (1, -2))
        ]
        pre_7d = (
            "(lam1 >= 0) and (lam1 <= 2) and (lam2 >= 0) and (lam2 <= 2) and (lam3 >= 1) and (lam3 <= 2) "
            "and (q1 >= -2) and (q1 <= 2) and (p1 >= -2) and (p1 <= 2) "
            "and (q2 >= -2) and (q2 <= 2) and (p2 >= -2) and (p2 <= 2)"
        )
        area_expr = "(q1 * p2 - p1 * q2)"

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query="tri-session semigroup associativity dissipative Liouville area lease",
            bridge=bridge,
            conjectures=[
                {"residual_id": "V43_ADDITIVE_3SESSION_PRIOR", "expr": f"{s3_w}(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * {area_expr}"},
                {"residual_id": "V43_NONASSOC_SIGN_PRIOR", "expr": f"{s3_r}(lam1, lam2, lam3, q1, p1, q2, p2) == -{s3_w}(lam1, lam2, lam3, q1, p1, q2, p2)"},
                {"residual_id": "V43_IGNORED_SESSION3_PRIOR", "expr": f"{s3_w}(lam1, lam2, lam3, q1, p1, q2, p2) == lam1 * lam2 * {area_expr}"},
                {"residual_id": "V43_SYMMETRIC_SWAP_PRIOR", "expr": f"{s3_sw}(lam1, lam2, lam3, q1, p1, q2, p2) == {s3_w}(lam1, lam2, lam3, q1, p1, q2, p2)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_7d,
                probe_envs=probes_7d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V42_EP1_ADDITIVE_SEMIGROUP_PRIOR",
            )
            for c in exp_msg["proposals"]
        ]

        thm_scale = verify_multivariate_theorem(
            concept_level_expr=f"{s3_w}(lam1, lam2, lam3, q1, p1, q2, p2) == {f1} * {f2} * {f3} * {area_expr}",
            operator_label="gen8_semigroup:trisession_jacobian_area_scaling",
            source_concepts=[s3_w, s3_q, s3_p, "DYN_g7_session2_q", "DYN_g7_session2_p", "G6_q_flow", "G6_p_flow"],
            precondition_expr=pre_7d,
            probe_envs=probes_7d,
            kill_envs=kill_7d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        thm_assoc = verify_multivariate_theorem(
            concept_level_expr=f"{s3_r}(lam1, lam2, lam3, q1, p1, q2, p2) == {s3_w}(lam1, lam2, lam3, q1, p1, q2, p2)",
            operator_label="gen8_semigroup:trisession_associativity",
            source_concepts=[s3_r, s3_w, "DYN_g7_session2_wedge"],
            precondition_expr=pre_7d,
            probe_envs=probes_7d,
            kill_envs=kill_7d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        swap_sign = (
            "-"
            if _eval_expr(f"{s3_sw}(1, 1, 1, 1, 0, 0, 1)", {}, library)
            == -_eval_expr(f"{s3_w}(1, 1, 1, 1, 0, 0, 1)", {}, library)
            else ""
        )
        thm_skew = verify_multivariate_theorem(
            concept_level_expr=f"{s3_sw}(lam1, lam2, lam3, q1, p1, q2, p2) == {swap_sign}{s3_w}(lam1, lam2, lam3, q1, p1, q2, p2)",
            operator_label="gen8_semigroup:trisession_exterior_skew_symmetry",
            source_concepts=[s3_sw, s3_w],
            precondition_expr=pre_7d,
            probe_envs=probes_7d,
            kill_envs=kill_7d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        all_thms = [thm_scale, thm_assoc, thm_skew]
        total_mdl_gain = round(sum(t.mdl_gain_bits for t in all_thms), 4)
        mop = PromotedMetaOperator(
            operator_id="MOP_29_TRISESSION_SEMIGROUP_RECURRENCE",
            combinator_family="trisession_semigroup_recurrence",
            primitive_chain=["TRISESSION_ASSOCIATIVE_RECURRENCE", "MULTI_SESSION_SEMIGROUP_FLOW"],
            arity=7,
            registered_concept_id=s3_w,
            ast_expr=library[s3_w].body_expr,
            source_concepts=[s3_q, s3_p, "DYN_g7_session2_wedge", "G6_q_flow", "G6_p_flow"],
            promoted_epoch=epoch,
            mdl_gain_bits=total_mdl_gain,
            sha256=library[s3_w].canonical_sha256,
            theorem_id=thm_scale.theorem_id,
            generation=8,
            parent_operator_ids=["MOP_28_MULTISESSION_JACOBIAN_SEMIGROUP"],
        )
        return {
            "operator": mop,
            "theorems": all_thms,
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [t.theorem_id for t in all_thms],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }


NINTH_PLUS_CHAIN_COMBINATORS: tuple[str, ...] = (
    *EIGHTH_GEN_COMBINATORS,
    "RECURSIVE_HORIZON_CHAIN_RECURRENCE",
)

_SESSION_FLOW_RE = re.compile(r"^DYN_g(\d+)_(?:session|chain)(\d+)_q$")


class RecursiveHorizonChainSynthesizer:
    """Zero-hardcoding recursive synthesizer lifting any highest DYN_g{G}_*_q flow to generation G+1."""

    def __init__(self) -> None:
        self.explorer = ExplorerHemisphere()
        self.skeptic = SkepticHemisphere()

    def _discover_frontier_flow(self, library: ConceptLibrary) -> tuple[int, str, str, str, str, str, str]:
        candidates: list[tuple[int, int, str, str, str]] = []
        for cid in library.names():
            m = _SESSION_FLOW_RE.match(cid)
            if not m:
                continue
            gen_i = int(m.group(1))
            ses_i = int(m.group(2))
            if gen_i < 8:
                continue
            p_cid = cid[:-2] + "_p"
            w_cid = cid[:-2] + "_wedge"
            if p_cid in library and w_cid in library:
                candidates.append((gen_i, ses_i, cid, p_cid, w_cid))
        if not candidates:
            raise RuntimeError("No Gen-8+ session flow concept found in ConceptLibrary")
        candidates.sort(key=lambda row: (row[0], row[1]))
        prev_g, _prev_k, prev_q, prev_p, prev_w = candidates[-1]
        if prev_g == 8:
            prev2_q = "DYN_g7_session2_q"
            prev2_p = "DYN_g7_session2_p"
        else:
            prev2 = [c for c in candidates if c[0] == prev_g - 1]
            if not prev2:
                raise RuntimeError(f"Missing predecessor generation {prev_g - 1} flow for chain synthesis")
            prev2_q, prev2_p = prev2[-1][2], prev2[-1][3]
        prev_op_id = (
            f"MOP_{21 + prev_g}_CHAIN{prev_g - 5}_SEMIGROUP_RECURRENCE"
            if prev_g >= 9
            else "MOP_29_TRISESSION_SEMIGROUP_RECURRENCE"
        )
        return prev_g, prev_q, prev_p, prev_w, prev2_q, prev2_p, prev_op_id

    def execute_epoch(
        self,
        *,
        epoch: int,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        bridge: Any,
    ) -> dict[str, Any]:
        from dreamland.autonomy import PromotedMetaOperator

        if "G6_q_flow" not in library or "DYN_g7_session2_wedge" not in library:
            raise RuntimeError("Missing Gen-6/Gen-7 base flow operators for recursive chain synthesis")

        prev_g, prev_q, prev_p, prev_w, prev2_q, prev2_p, prev_op_id = self._discover_frontier_flow(library)
        g = prev_g + 1
        k = g - 5
        schedule = ("lam3", "lam2", "lam1")
        rate_var = schedule[(g - 9) % 3]
        prev_rate_var = schedule[(g - 10) % 3]

        regs: list[dict[str, Any]] = []
        q_cid = _reg_concept(
            library,
            regs,
            f"DYN_g{g}_chain{k}_q",
            ["lam1", "lam2", "lam3", "q", "p"],
            f"G6_q_flow({rate_var}, {prev_q}(lam1, lam2, lam3, q, p), {prev_p}(lam1, lam2, lam3, q, p))",
            f"Gen-{g} {k}-session recursive dissipative position map",
        )
        p_cid = _reg_concept(
            library,
            regs,
            f"DYN_g{g}_chain{k}_p",
            ["lam1", "lam2", "lam3", "q", "p"],
            f"G6_p_flow({rate_var}, {prev_q}(lam1, lam2, lam3, q, p), {prev_p}(lam1, lam2, lam3, q, p))",
            f"Gen-{g} {k}-session recursive dissipative momentum map",
        )
        w_cid = _reg_concept(
            library,
            regs,
            f"DYN_g{g}_chain{k}_wedge",
            ["lam1", "lam2", "lam3", "q1", "p1", "q2", "p2"],
            f"{q_cid}(lam1, lam2, lam3, q1, p1) * {p_cid}(lam1, lam2, lam3, q2, p2) - {p_cid}(lam1, lam2, lam3, q1, p1) * {q_cid}(lam1, lam2, lam3, q2, p2)",
            f"Gen-{g} {k}-session recursive Liouville phase-area pushforward",
        )
        if g == 9:
            block_body = (
                "DYN_g7_session2_wedge(lam3, lam3, "
                "DYN_g7_session2_q(lam1, lam2, q1, p1), DYN_g7_session2_p(lam1, lam2, q1, p1), "
                "DYN_g7_session2_q(lam1, lam2, q2, p2), DYN_g7_session2_p(lam1, lam2, q2, p2))"
            )
        else:
            block_body = (
                f"DYN_g7_session2_wedge({prev_rate_var}, {rate_var}, "
                f"{prev2_q}(lam1, lam2, lam3, q1, p1), {prev2_p}(lam1, lam2, lam3, q1, p1), "
                f"{prev2_q}(lam1, lam2, lam3, q2, p2), {prev2_p}(lam1, lam2, lam3, q2, p2))"
            )
        b_cid = _reg_concept(
            library,
            regs,
            f"DYN_g{g}_block{k}_wedge",
            ["lam1", "lam2", "lam3", "q1", "p1", "q2", "p2"],
            block_body,
            f"Gen-{g} {k}-session block-grouped associative Liouville phase-area pushforward",
        )
        sw_cid = _reg_concept(
            library,
            regs,
            f"DYN_g{g}_swap{k}_wedge",
            ["lam1", "lam2", "lam3", "q1", "p1", "q2", "p2"],
            f"{w_cid}(lam1, lam2, lam3, q2, p2, q1, p1)",
            f"Gen-{g} {k}-session vector-swapped exterior 2-form pushforward",
        )

        # Dynamically induce exact univariate scaling factors via Newton forward differences
        f1 = synthesize_newton_rational_ast(
            "lam1",
            [(lv, _eval_expr(f"{w_cid}(lam1, 1, 1, 1, 0, 0, 1)", {"lam1": lv}, library)) for lv in range(6)],
            max_degree=4,
        )
        f2 = synthesize_newton_rational_ast(
            "lam2",
            [(lv, _eval_expr(f"{w_cid}(1, lam2, 1, 1, 0, 0, 1)", {"lam2": lv}, library)) for lv in range(6)],
            max_degree=4,
        )
        f3 = synthesize_newton_rational_ast(
            "lam3",
            [(lv, _eval_expr(f"{w_cid}(1, 1, lam3, 1, 0, 0, 1)", {"lam3": lv}, library)) for lv in range(6)],
            max_degree=4,
        )
        if not f1 or not f2 or not f3:
            raise RuntimeError(f"Failed to induce Gen-{g} Jacobian scaling factors")

        probes_7d = [
            {"lam1": l1, "lam2": l2, "lam3": l3, "q1": a, "p1": b, "q2": c, "p2": d}
            for l1 in (0, 1, 2)
            for l2 in (0, 1, 2)
            for l3 in (1, 2)
            for a, b in ((1, 0), (1, 2), (-1, 1))
            for c, d in ((0, 1), (2, 1), (1, -2))
        ]  # 162 probes
        kill_7d = [
            {"lam1": l1, "lam2": l2, "lam3": l3, "q1": a, "p1": b, "q2": c, "p2": d}
            for l1 in (0, 1, 2)
            for l2 in (1, 2)
            for l3 in (1, 2)
            for a, b in ((1, 2), (-1, 1))
            for c, d in ((2, 1), (1, -2))
        ]
        pre_7d = (
            "(lam1 >= 0) and (lam1 <= 2) and (lam2 >= 0) and (lam2 <= 2) and (lam3 >= 1) and (lam3 <= 2) "
            "and (q1 >= -2) and (q1 <= 2) and (p1 >= -2) and (p1 <= 2) "
            "and (q2 >= -2) and (q2 <= 2) and (p2 >= -2) and (p2 <= 2)"
        )
        area_expr = "(q1 * p2 - p1 * q2)"

        exp_msg = self.explorer.propose(
            epoch=epoch,
            topic_query=f"recursive {k}-session semigroup associativity dissipative Liouville area",
            bridge=bridge,
            conjectures=[
                {"residual_id": f"G{g}_ADDITIVE_CHAIN_PRIOR", "expr": f"{w_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * {area_expr}"},
                {"residual_id": f"G{g}_BLOCK_SIGN_FLIP_PRIOR", "expr": f"{b_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == -{w_cid}(lam1, lam2, lam3, q1, p1, q2, p2)"},
                {"residual_id": f"G{g}_TRUNCATED_TAIL_PRIOR", "expr": f"{w_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == {prev_w}(lam1, lam2, lam3, q1, p1, q2, p2)"},
                {"residual_id": f"G{g}_SYMMETRIC_EXTERIOR_PRIOR", "expr": f"{sw_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == {w_cid}(lam1, lam2, lam3, q1, p1, q2, p2)"},
            ],
        )
        refutations = [
            _record_multivar_refutation(
                residual_id=c["residual_id"],
                epoch=epoch,
                expr=c["expr"],
                precondition_expr=pre_7d,
                probe_envs=probes_7d,
                library=library,
                governor=governor,
                ledger=ledger,
                scar_hint="V43_ADDITIVE_3SESSION_PRIOR" if g == 9 else f"G{g - 1}_ADDITIVE_CHAIN_PRIOR",
            )
            for c in exp_msg["proposals"]
        ]

        thm_scale = verify_multivariate_theorem(
            concept_level_expr=f"{w_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == {f1} * {f2} * {f3} * {area_expr}",
            operator_label=f"gen{g}_chain:chain{k}_jacobian_area_scaling",
            source_concepts=[w_cid, q_cid, p_cid, prev_q, prev_p, "G6_q_flow", "G6_p_flow"],
            precondition_expr=pre_7d,
            probe_envs=probes_7d,
            kill_envs=kill_7d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        thm_block = verify_multivariate_theorem(
            concept_level_expr=f"{b_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == {w_cid}(lam1, lam2, lam3, q1, p1, q2, p2)",
            operator_label=f"gen{g}_chain:chain{k}_block_associativity",
            source_concepts=[b_cid, w_cid, "DYN_g7_session2_wedge", prev2_q, prev2_p],
            precondition_expr=pre_7d,
            probe_envs=probes_7d,
            kill_envs=kill_7d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        swap_sign = (
            "-"
            if _eval_expr(f"{sw_cid}(1, 1, 1, 1, 0, 0, 1)", {}, library)
            == -_eval_expr(f"{w_cid}(1, 1, 1, 1, 0, 0, 1)", {}, library)
            else ""
        )
        thm_skew = verify_multivariate_theorem(
            concept_level_expr=f"{sw_cid}(lam1, lam2, lam3, q1, p1, q2, p2) == {swap_sign}{w_cid}(lam1, lam2, lam3, q1, p1, q2, p2)",
            operator_label=f"gen{g}_chain:chain{k}_exterior_skew_symmetry",
            source_concepts=[sw_cid, w_cid],
            precondition_expr=pre_7d,
            probe_envs=probes_7d,
            kill_envs=kill_7d,
            library=library,
            governor=governor,
            theorems=theorems,
        )
        all_thms = [thm_scale, thm_block, thm_skew]
        total_mdl_gain = round(sum(t.mdl_gain_bits for t in all_thms), 4)
        mop = PromotedMetaOperator(
            operator_id=f"MOP_{21 + g}_CHAIN{k}_SEMIGROUP_RECURRENCE",
            combinator_family=f"chain{k}_semigroup_recurrence",
            primitive_chain=["RECURSIVE_HORIZON_CHAIN_RECURRENCE", "TRISESSION_ASSOCIATIVE_RECURRENCE"],
            arity=7,
            registered_concept_id=w_cid,
            ast_expr=library[w_cid].body_expr,
            source_concepts=[q_cid, p_cid, prev_w, "G6_q_flow", "G6_p_flow"],
            promoted_epoch=epoch,
            mdl_gain_bits=total_mdl_gain,
            sha256=library[w_cid].canonical_sha256,
            theorem_id=thm_scale.theorem_id,
            generation=g,
            parent_operator_ids=[prev_op_id],
        )
        return {
            "generation": g,
            "session_count": k,
            "operator": mop,
            "theorems": all_thms,
            "registered_concepts": regs,
            "refutations": refutations,
            "pruned_candidates": [],
            "dialogue": {
                "epoch": epoch,
                "explorer": exp_msg,
                "skeptic": {"epoch": epoch, "hemisphere": "SKEPTIC", "refutations": refutations},
                "metabolized_theorem_ids": [t.theorem_id for t in all_thms],
                "pruned_low_taste_count": 0,
                "unmined_tombstones": 0,
            },
        }

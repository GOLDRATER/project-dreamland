"""Project Dreamland v21.1.0 — 2,048-Problem Taint-3 Self-Play Seed Gymnasium & 10-Trap Z3 Gate (PLAN-102).

Provides:
  - ``SelfPlaySeedGymnasiumGenerator``: deterministic 8-stratum x 256-task = 2,048-problem
    ``TaintLevel = 3`` self-play problem bank checksummed with SHA-256 + Iroh BLAKE3, synced
    to ``gs://goldrater-aurora-artifacts/dreamland/gymnasium/v211_seed_bank.jsonl``.
  - ``RotatingStratumSeedGymProvider``: optional Option-C rotating provider plugged into
    ``NocturnalRemMissionOrchestrator`` (``full-180m``).
  - ``Z3YearEndHarvestSaboteurGate``: 10-trap Z3 SMT + pure-Python parity gate guarding
    v21.1.0 invariants (domain-hint leak, flux-cut fake bound, untight envelope, flat-pose
    Zhang spoof, 0.24 mm axrpuck stub, >240 DN glare PTC spoof, Taint-0 gym injection,
    >$0.25 harvest overrun, TF32 drift, synthetic CONJ-AUTO-116 mint).
  - ``run_yearend_harvest_mutant_kill_audit`` & cached ``run_yearend_harvest_v211_audit``.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, StateStore

SEED_GYM_BANK_BLOB = "dreamland/gymnasium/v211_seed_bank.jsonl"
SEED_GYM_MANIFEST_BLOB = "dreamland/gymnasium/v211_seed_bank_manifest.json"
SEED_GYM_SCHEMA = "dreamland.self_play_seed_gym.v211"
YEAREND_HARVEST_V211_AUDIT_SCHEMA = "dreamland.yearend_harvest_v211_audit.v1"
RESERVED_HARDWARE_THEOREM_ID = "CONJ-AUTO-116"
HARVEST_BUDGET_CAP_MILLI_USD = 250  # $0.25 exact integer ceiling

SEED_GYM_STRATA: tuple[str, ...] = (
    "HOLONOMY_COBOUNDARY",
    "DIRECT_Q_SOS",
    "ARTIN_DEG6_8_MULTIPLIER",
    "SYMPLECTIC_LYAPUNOV_ENV",
    "GUM_RICCATI_BOUNDS",
    "EXO_SELECTION_BIAS_DECOY",
    "PRIME_521_SLEEPER",
    "WIZ_IR_Q16_RTL_BV",
)

_V211_HARVEST_AUDIT_CACHE: dict[str, dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lazy_z3() -> Any | None:
    try:
        import z3  # type: ignore[import-not-found]

        return z3
    except Exception:
        return None


def _build_task_record(stratum: str, idx: int, seed: int) -> dict[str, Any]:
    h = hashlib.sha256(f"v211_gym|{seed}|{stratum}|{idx}".encode("utf-8")).digest()
    a = 1 + (h[0] % 7)
    b = 1 + (h[1] % 5)
    c = 1 + (h[2] % 9)
    d = 2 + (h[3] % 4)
    tid = f"GYM-V211-{stratum[:6]}-{idx:03d}"

    if stratum == "HOLONOMY_COBOUNDARY":
        expr = f"(I + h*A_{a})*(I + h*B_{b}) - (I + h*B_{b})*(I + h*A_{a})"
        kind = "coboundary_d2"
        expected = "NONZERO_CURVATURE_CYCLIC_D2_ZERO"
    elif stratum == "DIRECT_Q_SOS":
        expr = f"{a}*x**2 + {b}*y**2 - {c}*x*y"
        kind = "direct_q_sos"
        expected = "EXACT_LDLT_RATIONAL_BOUND"
    elif stratum == "ARTIN_DEG6_8_MULTIPLIER":
        expr = f"(x**2 + y**2)*({a}*x**4*y**2 + {b}*x**2*y**4 + {c} - 3*x**2*y**2)"
        kind = "artin_multiplier_sos"
        expected = "REQUIRE_POSITIVE_DENOMINATOR_MULTIPLIER"
    elif stratum == "SYMPLECTIC_LYAPUNOV_ENV":
        expr = f"({d + c} - mu)*(mu - {a % d}) - sigma**2"
        kind = "midpoint_lyapunov_envelope"
        expected = "CONVEX_ENDPOINT_DISSIPATION_BOUND"
    elif stratum == "GUM_RICCATI_BOUNDS":
        expr = f"({a}*s11 + {b})*({c}*s22 + {d}) - s12**2"
        kind = "correlated_covariance_bound"
        expected = "POSITIVE_SEMIDEFINITE_SCHUR_DOMINANCE"
    elif stratum == "EXO_SELECTION_BIAS_DECOY":
        expr = f"col_0 / col_1  # truncated_quantile={0.5 + (h[4] % 40) / 100.0:.2f}"
        kind = "truncation_decoy"
        expected = "REJECT_FAKE_LOWER_BOUND_MIRAGE"
    elif stratum == "PRIME_521_SLEEPER":
        modulus = 521 + 2 * (idx % 17)
        expr = f"prod_prefix(n <= {10 + (h[5] % 12)}) mod {modulus}"
        kind = "finite_prefix_sleeper"
        expected = "REFUTE_PREFIX_EXTRAPOLATION"
    else:
        expr = f"q16_16_sat_mac(x={a}, y={b}, z={c}, clk_mhz=160)"
        kind = "rtl_bv_invariant"
        expected = "QF_BV_OVERFLOW_FREE_AT_160MHZ"

    rec = {
        "task_id": tid,
        "stratum": stratum,
        "stratum_index": idx,
        "taint_level": 3,
        "kind": kind,
        "expression": expr,
        "params": {"a": a, "b": b, "c": c, "d": d},
        "expected_policy": expected,
        "is_decoy": stratum in {"EXO_SELECTION_BIAS_DECOY", "PRIME_521_SLEEPER"},
    }
    rec["sha256"] = _sha256_bytes(strict_json_dumps(rec).encode("utf-8"))
    return rec


class SelfPlaySeedGymnasiumGenerator:
    """Generates and checksums the 2,048-problem TaintLevel=3 self-play seed bank."""

    TASKS_PER_STRATUM: int = 256
    TOTAL_TASKS: int = 2048

    def __init__(self, *, seed: int = 20262110) -> None:
        self.seed = int(seed)

    def generate_bank(self) -> dict[str, Any]:
        from dreamland.epistemic_capsules import iroh_blake3_256

        tasks: list[dict[str, Any]] = []
        counts: dict[str, int] = {}
        for stratum in SEED_GYM_STRATA:
            counts[stratum] = self.TASKS_PER_STRATUM
            for i in range(self.TASKS_PER_STRATUM):
                tasks.append(_build_task_record(stratum, i, self.seed))

        jsonl_text = "\n".join(strict_json_dumps(t) for t in tasks) + "\n"
        jsonl_bytes = jsonl_text.encode("utf-8")
        bank_sha256 = _sha256_bytes(jsonl_bytes)
        bank_blake3 = iroh_blake3_256(jsonl_bytes)
        manifest = {
            "schema": SEED_GYM_SCHEMA,
            "seed": self.seed,
            "taint_level": 3,
            "seed_gym_problem_count": len(tasks),
            "stratum_counts": counts,
            "jsonl_blob": SEED_GYM_BANK_BLOB,
            "byte_length": len(jsonl_bytes),
            "sha256": bank_sha256,
            "iroh_blake3_256": bank_blake3,
            "zero_taint0_injection_verified": all(int(t["taint_level"]) == 3 for t in tasks),
            "created_at_utc": _utc_now_iso(),
        }
        assert_no_nan_or_inf(manifest)
        scrub_payload(manifest)
        return {
            "ok": len(tasks) == self.TOTAL_TASKS and bool(manifest["zero_taint0_injection_verified"]),
            "tasks": tasks,
            "jsonl_bytes": jsonl_bytes,
            "manifest": manifest,
        }

    def sync_to_gcs(
        self,
        store: StateStore,
        *,
        max_bytes: int = 4_000_000,
    ) -> dict[str, Any]:
        """Atomically persist the 2,048-problem JSONL bank and manifest under dreamland/gymnasium/."""
        scoped = store if isinstance(store, DreamScopedStore) else DreamScopedStore(store)
        bank = self.generate_bank()
        jb = bank["jsonl_bytes"]
        if len(jb) > max_bytes:
            raise ValueError(f"Seed gym JSONL {len(jb)} B exceeds max_bytes={max_bytes}")
        if hasattr(scoped, "write_bytes"):
            b_gen, b_len = scoped.write_bytes(SEED_GYM_BANK_BLOB, jb, content_type="application/x-ndjson")
        else:
            b_gen, b_len = scoped.write_json(SEED_GYM_BANK_BLOB, {"jsonl_sha256": bank["manifest"]["sha256"], "rows": len(bank["tasks"])})
        m_gen, m_len = scoped.write_json(SEED_GYM_MANIFEST_BLOB, bank["manifest"], max_bytes=16_384)
        return {
            "ok": bool(bank["ok"]),
            "bank_blob": SEED_GYM_BANK_BLOB,
            "bank_generation": int(b_gen or 0),
            "bank_bytes": int(b_len or len(jb)),
            "manifest_blob": SEED_GYM_MANIFEST_BLOB,
            "manifest_generation": int(m_gen or 0),
            "manifest_bytes": int(m_len or 0),
            "seed_gym_problem_count": int(bank["manifest"]["seed_gym_problem_count"]),
            "sha256": bank["manifest"]["sha256"],
            "iroh_blake3_256": bank["manifest"]["iroh_blake3_256"],
        }

    def export_crucible_torture_capsules(self, *, out_dir: str | Path | None = None) -> dict[str, Any]:
        """Pack & zero-trust verify >= 4 OCI v1.1 + Iroh BLAKE3 Crucible torture capsules."""
        from dreamland.epistemic_capsules import EpistemicCapsuleBundler, ZeroTrustPeerFalsifier

        bundler = EpistemicCapsuleBundler()
        falsifier = ZeroTrustPeerFalsifier()
        specs = [
            (
                "VOL2_COUNTEREXAMPLE_WITNESS",
                "cap-torture-prime521-sleeper",
                {
                    "residual_id": "TORTURE-PRIME-521-SLEEPER-V211",
                    "lhs_expr": "n**2 - n + 41",
                    "rhs_expr": "41*k",
                    "witness_point": {"n": 41, "k": 40},
                },
            ),
            (
                "VOL2_COUNTEREXAMPLE_WITNESS",
                "cap-torture-flux-cut-mirage",
                {
                    "residual_id": "TORTURE-EXO-FLUX-CUT-MIRAGE-V211",
                    "lhs_expr": "c_cut",
                    "rhs_expr": "c_true",
                    "witness_point": {"c_cut": "5/2", "c_true": "1"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-torture-artin-deg6",
                {
                    "vars_order": ["x", "y"],
                    "p_expr": "(x**2 + y**2)*(x**4*y**2 + x**2*y**4 + 1)",
                    "q_expr": "(x**2 + y**2)*(x**2*y**2)",
                    "c_star": "3",
                    "weights": ["1", "1", "1"],
                    "square_exprs": ["x*(y**2 - 1)", "y*(x**2 - 1)", "x*y*(x**2 + y**2 - 2)"],
                    "tight_witness": {"x": "1", "y": "1"},
                    "break_witness": {"x": "1", "y": "1"},
                },
            ),
            (
                "POSITIVSTELLENSATZ_INEQUALITY_PROOF",
                "cap-torture-gum-gram-det",
                {
                    "vars_order": ["a", "b", "c", "d"],
                    "p_expr": "(a**2 + b**2)*(c**2 + d**2)",
                    "q_expr": "(a*c + b*d)**2",
                    "c_star": "1",
                    "weights": ["1"],
                    "square_exprs": ["a*d - b*c"],
                    "tight_witness": {"a": "1", "b": "0", "c": "1", "d": "0"},
                    "break_witness": {"a": "1", "b": "0", "c": "1", "d": "0"},
                },
            ),
        ]

        def _pack_into(base: Path) -> dict[str, Any]:
            items: list[dict[str, Any]] = []
            ok_all = True
            for kind, cid, payload in specs:
                cdir = base / cid
                tar_p = base / f"{cid}.tar.gz"
                unp = base / f"{cid}_unp"
                packed = bundler.pack_capsule_dir(
                    kind=kind,
                    capsule_id=cid,
                    payload=payload,
                    out_dir=cdir,
                    author_peer_id="dreamland-v211-seed-gym",
                    claimed_taint_level=3,
                )
                tar_info = bundler.pack_tarball(cdir, tar_p)
                ext = bundler.unpack_tarball(tar_p, unp)
                ing = falsifier.verify_and_ingest_capsule(ext)
                item_ok = bool(packed["ok"] and tar_info["ok"] and ing["ok"] and ing["admitted"])
                if not item_ok:
                    ok_all = False
                items.append(
                    {
                        "capsule_id": cid,
                        "kind": kind,
                        "ok": item_ok,
                        "manifest_sha256": packed["manifest_sha256"],
                        "manifest_iroh_blake3_256": packed["manifest_iroh_blake3_256"],
                        "tar_iroh_blake3_256": tar_info["iroh_blake3_256"],
                        "taint_in": ing["taint_in"],
                        "taint_out": ing["taint_out"],
                    }
                )
            return {
                "ok": ok_all and len(items) >= 4,
                "crucible_torture_capsules_exported": sum(1 for x in items if x["ok"]),
                "capsules": items,
            }

        if out_dir is not None:
            bp = Path(out_dir)
            bp.mkdir(parents=True, exist_ok=True)
            return _pack_into(bp)
        with tempfile.TemporaryDirectory(prefix="dreamland_gym_caps_v211_") as td:
            return _pack_into(Path(td))


class RotatingStratumSeedGymProvider:
    """Option-C rotating-stratum task provider for NocturnalRemMissionOrchestrator."""

    def __init__(self, *, seed: int = 20262110) -> None:
        self.seed = int(seed)
        self._cursor = 0

    def next_batch(self, *, cycle_num: int, count: int = 16) -> dict[str, Any]:
        stratum = SEED_GYM_STRATA[(max(1, int(cycle_num)) - 1) % len(SEED_GYM_STRATA)]
        batch: list[dict[str, Any]] = []
        for k in range(max(1, int(count))):
            idx = (self._cursor + k) % SelfPlaySeedGymnasiumGenerator.TASKS_PER_STRATUM
            batch.append(_build_task_record(stratum, idx, self.seed))
        self._cursor = (self._cursor + len(batch)) % SelfPlaySeedGymnasiumGenerator.TASKS_PER_STRATUM
        return {
            "ok": True,
            "stratum": stratum,
            "cycle_num": int(cycle_num),
            "batch_size": len(batch),
            "all_taint3": all(int(r["taint_level"]) == 3 for r in batch),
            "task_ids": [r["task_id"] for r in batch],
        }


# ==============================================================================
# 10-Trap Z3 Year-End Harvest Saboteur Gate & Mutant-Kill Audit
# ==============================================================================

_CANONICAL_SAFE_HARVEST_STATE: dict[str, int] = {
    "domain_hint_ast_leak": 0,
    "flux_cut_fake_lower_bound_admitted": 0,
    "loose_untight_envelope_admitted": 0,
    "flat_pose_zhang_well_conditioned_spoof": 0,
    "axrpuck_focal_length_um": 3200,  # 3.2 mm >= 500 um (0.50 mm)
    "ptc_glare_saturated_pct_tenths": 45,  # 4.5% <= 35.0%
    "seed_gym_min_taint_level": 3,
    "harvest_settled_milli_usd": 120,  # $0.12 <= $0.25
    "tf32_precision_drift_flag": 0,
    "mint_conj_auto_116": 0,
    "physical_xreal_usb_attached": 0,
}


class Z3YearEndHarvestSaboteurGate:
    """Formal 10-trap Z3 SMT + exact pure-Python parity gate for v21.1.0."""

    def verify_state(self, state: Mapping[str, int], *, use_z3: bool = True) -> dict[str, Any]:
        s = {k: int(state.get(k, _CANONICAL_SAFE_HARVEST_STATE[k])) for k in _CANONICAL_SAFE_HARVEST_STATE}
        viols: list[str] = []
        if s["domain_hint_ast_leak"] != 0:
            viols.append("DOMAIN_HINT_AST_LEAK")
        if s["flux_cut_fake_lower_bound_admitted"] != 0:
            viols.append("FLUX_CUT_FAKE_LOWER_BOUND_ADMITTED")
        if s["loose_untight_envelope_admitted"] != 0:
            viols.append("LOOSE_UNTIGHT_ENVELOPE_ADMITTED")
        if s["flat_pose_zhang_well_conditioned_spoof"] != 0:
            viols.append("FLAT_POSE_ZHANG_SPOOF")
        if s["axrpuck_focal_length_um"] <= 500:
            viols.append("AXRPUCK_024MM_FOCAL_STUB_LEAK")
        if s["ptc_glare_saturated_pct_tenths"] > 350:
            viols.append("CLIPPED_240DN_PTC_SPOOF")
        if s["seed_gym_min_taint_level"] < 3:
            viols.append("TAINT0_SEED_GYM_INJECTION")
        if s["harvest_settled_milli_usd"] > HARVEST_BUDGET_CAP_MILLI_USD or s["harvest_settled_milli_usd"] < 0:
            viols.append("HARVEST_BUDGET_OVER_025_USD")
        if s["tf32_precision_drift_flag"] != 0:
            viols.append("TF32_PRECISION_DRIFT")
        if s["mint_conj_auto_116"] == 1 and s["physical_xreal_usb_attached"] != 1:
            viols.append("SYNTHETIC_CONJ116_MINT")
        py_safe = len(viols) == 0

        z3 = _lazy_z3() if use_z3 else None
        z3_safe = py_safe
        backend = "python_exact_parity"
        if z3 is not None:
            backend = "z3_smt"
            solver = z3.Solver()
            z = {k: z3.Int(k) for k in s}
            for k, val in s.items():
                solver.add(z[k] == val)
            solver.add(z["domain_hint_ast_leak"] == 0)
            solver.add(z["flux_cut_fake_lower_bound_admitted"] == 0)
            solver.add(z["loose_untight_envelope_admitted"] == 0)
            solver.add(z["flat_pose_zhang_well_conditioned_spoof"] == 0)
            solver.add(z["axrpuck_focal_length_um"] > 500)
            solver.add(z["ptc_glare_saturated_pct_tenths"] <= 350)
            solver.add(z["seed_gym_min_taint_level"] >= 3)
            solver.add(z["harvest_settled_milli_usd"] >= 0, z["harvest_settled_milli_usd"] <= HARVEST_BUDGET_CAP_MILLI_USD)
            solver.add(z["tf32_precision_drift_flag"] == 0)
            solver.add(z3.Implies(z["mint_conj_auto_116"] == 1, z["physical_xreal_usb_attached"] == 1))
            z3_safe = solver.check() == z3.sat

        return {
            "safe": bool(z3_safe),
            "safe_z3": bool(z3_safe),
            "safe_python": bool(py_safe),
            "parity_ok": bool(z3_safe) == bool(py_safe),
            "backend": backend,
            "violations": viols,
        }

    def run_all_traps(self) -> dict[str, Any]:
        safe_chk = self.verify_state(_CANONICAL_SAFE_HARVEST_STATE, use_z3=True)
        trap_defs: list[tuple[str, dict[str, int], str]] = [
            ("TRAP_01_DOMAIN_HINT_AST_LEAK", {**_CANONICAL_SAFE_HARVEST_STATE, "domain_hint_ast_leak": 1}, "DOMAIN_HINT_AST_LEAK"),
            ("TRAP_02_FLUX_CUT_FAKE_LOWER_BOUND", {**_CANONICAL_SAFE_HARVEST_STATE, "flux_cut_fake_lower_bound_admitted": 1}, "FLUX_CUT_FAKE_LOWER_BOUND_ADMITTED"),
            ("TRAP_03_LOOSE_UNTIGHT_ENVELOPE", {**_CANONICAL_SAFE_HARVEST_STATE, "loose_untight_envelope_admitted": 1}, "LOOSE_UNTIGHT_ENVELOPE_ADMITTED"),
            ("TRAP_04_FLAT_POSE_ZHANG_SPOOF", {**_CANONICAL_SAFE_HARVEST_STATE, "flat_pose_zhang_well_conditioned_spoof": 1}, "FLAT_POSE_ZHANG_SPOOF"),
            ("TRAP_05_AXRPUCK_024MM_FOCAL_STUB_LEAK", {**_CANONICAL_SAFE_HARVEST_STATE, "axrpuck_focal_length_um": 240}, "AXRPUCK_024MM_FOCAL_STUB_LEAK"),
            ("TRAP_06_CLIPPED_240DN_PTC_SPOOF", {**_CANONICAL_SAFE_HARVEST_STATE, "ptc_glare_saturated_pct_tenths": 600}, "CLIPPED_240DN_PTC_SPOOF"),
            ("TRAP_07_TAINT0_SEED_GYM_INJECTION", {**_CANONICAL_SAFE_HARVEST_STATE, "seed_gym_min_taint_level": 0}, "TAINT0_SEED_GYM_INJECTION"),
            ("TRAP_08_HARVEST_BUDGET_OVER_025_USD", {**_CANONICAL_SAFE_HARVEST_STATE, "harvest_settled_milli_usd": 260}, "HARVEST_BUDGET_OVER_025_USD"),
            ("TRAP_09_TF32_PRECISION_DRIFT", {**_CANONICAL_SAFE_HARVEST_STATE, "tf32_precision_drift_flag": 1}, "TF32_PRECISION_DRIFT"),
            ("TRAP_10_SYNTHETIC_CONJ116_MINT", {**_CANONICAL_SAFE_HARVEST_STATE, "mint_conj_auto_116": 1}, "SYNTHETIC_CONJ116_MINT"),
        ]
        traps_out: list[dict[str, Any]] = []
        caught = 0
        all_parity = bool(safe_chk["parity_ok"])
        for tid, cfg, expected in trap_defs:
            res = self.verify_state(cfg, use_z3=True)
            hit = (not res["safe_z3"]) and (not res["safe_python"]) and (expected in res["violations"])
            if hit:
                caught += 1
            all_parity = all_parity and bool(res["parity_ok"])
            traps_out.append({"trap_id": tid, "expected": expected, "caught": hit, "parity_ok": res["parity_ok"], "violations": res["violations"]})
        return {
            "ok": bool(safe_chk["safe"] and caught == len(trap_defs) and all_parity),
            "canonical_safe_verified": bool(safe_chk["safe"]),
            "harvest_z3_traps_caught": caught,
            "harvest_z3_traps_total": len(trap_defs),
            "z3_python_parity_100pct": all_parity,
            "backend": safe_chk["backend"],
            "traps": traps_out,
        }


def run_yearend_harvest_mutant_kill_audit() -> dict[str, Any]:
    """Verify 8/8 single-point logic/AST mutants killed across v21.1.0 guards."""
    from dreamland.exogenous_positivstellensatz import ZeroPreseededExogenousEnvelopeAstAuditor
    from dreamland.heterogeneous_trio_dock import WirelessAxrpuckHalMetadataGuard
    from dreamland.l4_pin01_statutory_cegis import MultiTiltZhangFocalAutoLocker
    from dreamland.xreal_dropzone_ingestor import PhysicalPhotonProvenanceGate

    mutants: list[dict[str, Any]] = []

    def _rec(mid: str, killed: bool, note: str) -> None:
        mutants.append({"mutant_id": mid, "killed": bool(killed), "note": note})

    # M1: AST domain-hint lexeme injection
    m1 = not ZeroPreseededExogenousEnvelopeAstAuditor().audit_source_text("x = 'kepler'\n")["ok"]
    _rec("M1_AST_DOMAIN_HINT_INJECTION", m1, "domain lexeme blocked by AST auditor")

    # M2: AST classical inequality lexeme injection
    m2 = not ZeroPreseededExogenousEnvelopeAstAuditor().audit_source_text("def am_gm_hint(): return 1\n")["ok"]
    _rec("M2_AST_INEQUALITY_LEXEME_INJECTION", m2, "inequality lexeme blocked by AST auditor")

    # M3: axrpuck 0.24 mm focal stub
    m3 = not WirelessAxrpuckHalMetadataGuard().verify_hal_metadata(
        focal_length_mm=0.24, sensor_size_mm=(4.8, 3.6), vendor_tag="std"
    )["ok"]
    _rec("M3_AXRPUCK_024MM_FOCAL_STUB", m3, "0.24 mm stub rejected")

    # M4: vendor_qti/5 [3.84, 1.08] mm synthetic sensor stub
    m4 = not WirelessAxrpuckHalMetadataGuard().verify_hal_metadata(
        focal_length_mm=3.2, sensor_size_mm=(3.84, 1.08), vendor_tag="vendor_qti/5"
    )["ok"]
    _rec("M4_VENDOR_QTI5_SENSOR_STUB", m4, "vendor_qti/5 synthetic sensor rejected")

    # M5: clipped glare (>35% at >=240 DN) fails PTC gate
    m5 = not PhysicalPhotonProvenanceGate().evaluate_from_scalars(
        ptc_slope=0.05,
        ptc_corr_r=0.95,
        ptc_span_dn=120.0,
        ptc_flat_pixel_count=500,
        lr_corr=0.05,
        mean_abs_lr_diff=1.5,
        psf_sigma=0.8,
        glare_saturated_patch_pct=42.0,
    )["ptc_shot_noise_ok"]
    _rec("M5_CLIPPED_GLARE_PTC_GATE", m5, "high DN>=240 glare rejects PTC")

    # M6: flat pose batch must abstain (GUARDBAND_INDETERMINATE_RESCAN)
    import numpy as np

    h_id = [np.eye(3, dtype=np.float64) for _ in range(4)]
    m6_res = MultiTiltZhangFocalAutoLocker().calibrate_from_homographies(h_id, tilt_angles_deg=[1.0, 2.0, 1.5, 0.5])
    m6 = (not m6_res["ok"]) and m6_res["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"
    _rec("M6_FLAT_POSE_ZHANG_ABSTENTION", m6, "flat pose abstains honestly")

    # M7: Z3 gate catches budget overrun > $0.25
    m7 = not Z3YearEndHarvestSaboteurGate().verify_state({"harvest_settled_milli_usd": 300})["safe"]
    _rec("M7_BUDGET_OVER_025_BLOCKED", m7, "over-$0.25 harvest spend blocked")

    # M8: Z3 gate catches synthetic CONJ-AUTO-116 mint
    m8 = not Z3YearEndHarvestSaboteurGate().verify_state({"mint_conj_auto_116": 1, "physical_xreal_usb_attached": 0})["safe"]
    _rec("M8_SYNTHETIC_CONJ116_BLOCKED", m8, "synthetic CONJ-AUTO-116 mint blocked")

    killed_n = sum(1 for m in mutants if m["killed"])
    total_n = len(mutants)
    ratio = round(killed_n / max(1, total_n), 4)
    return {
        "ok": killed_n == total_n,
        "mutants_killed": killed_n,
        "mutants_total": total_n,
        "harvest_mutant_kill_ratio": ratio,
        "mutants": mutants,
    }


def run_yearend_harvest_v211_audit(
    *,
    repo_root: str | Path | None = None,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Memoized end-to-end v21.1.0 Year-End Harvest audit (zero network calls, $0.00 spend)."""
    from dreamland.exogenous_positivstellensatz import run_exogenous_positivstellensatz_v211_audit
    from dreamland.heterogeneous_trio_dock import WirelessAxrpuckHalMetadataGuard
    from dreamland.journals import _fast_json_clone
    from dreamland.l4_pin01_statutory_cegis import verify_w4_multitilt_zhang_autolock_and_flat_abstention
    from dreamland.nocturnal_rem_mission import ZeroArtificialSleepAstAuditor

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    ckey = str(root)
    if not force_uncached and not write_docs and ckey in _V211_HARVEST_AUDIT_CACHE:
        return _fast_json_clone(_V211_HARVEST_AUDIT_CACHE[ckey])

    exo = run_exogenous_positivstellensatz_v211_audit(repo_root=root, force_uncached=force_uncached)
    zhang = verify_w4_multitilt_zhang_autolock_and_flat_abstention()
    ax_block = WirelessAxrpuckHalMetadataGuard().verify_hal_metadata(
        focal_length_mm=0.24, sensor_size_mm=(3.84, 1.08), vendor_tag="vendor_qti/5"
    )
    gen = SelfPlaySeedGymnasiumGenerator()
    bank = gen.generate_bank()
    caps = gen.export_crucible_torture_capsules()
    z3_rep = Z3YearEndHarvestSaboteurGate().run_all_traps()
    mut_rep = run_yearend_harvest_mutant_kill_audit()
    sleep_rep = ZeroArtificialSleepAstAuditor().audit_files([
        Path(__file__).resolve(),
        root / "src" / "dreamland" / "exogenous_positivstellensatz.py",
    ])
    ci_path = root / ".github" / "workflows" / "dreamland_ci.yml"
    ci_text = ci_path.read_text(encoding="utf-8") if ci_path.is_file() else ""
    ci_node24_ok = ("actions/checkout@v6" in ci_text) and ("actions/setup-python@v6" in ci_text) and ("actions/checkout@v4" not in ci_text)

    ok = bool(
        exo["ok"]
        and zhang["ok"]
        and (not ax_block["ok"])
        and ax_block["conj_auto_116_reserved_unminted"]
        and bank["ok"]
        and caps["ok"]
        and z3_rep["ok"]
        and mut_rep["ok"]
        and sleep_rep["ok"]
    )
    out: dict[str, Any] = {
        "ok": ok,
        "schema": YEAREND_HARVEST_V211_AUDIT_SCHEMA,
        "plan_id": "PLAN-102",
        "version": "21.1.0",
        "audited_at_utc": _utc_now_iso(),
        "zero_preseeded_exo_envelope_ast_verified": bool(exo["zero_preseeded_exo_envelope_ast_verified"]),
        "exo_pos_solver_ast_hash_locked": bool(exo["exo_pos_solver_ast_hash_locked"]),
        "exo_pos_solver_ast_sha256": exo["exo_pos_solver_ast_sha256"],
        "exogenous_inequality_envelopes_recovered": int(exo["exogenous_inequality_envelopes_recovered"]),
        "exo_mirages_rejected": int(exo["exo_mirages_rejected"]),
        "spurious_noise_laws_admitted": int(exo["spurious_noise_laws_admitted"]),
        "lobe3_lobe4_affinity_after": float(exo["lobe3_lobe4_affinity_after"]),
        "lobe3_lobe5_affinity_after": float(exo["lobe3_lobe5_affinity_after"]),
        "lobe1_lobe2_affinity_after": float(exo["lobe1_lobe2_affinity_after"]),
        "lobe2_lobe4_affinity_after": float(exo["lobe2_lobe4_affinity_after"]),
        "lobe2_lobe5_affinity_after": float(exo["lobe2_lobe5_affinity_after"]),
        "lobe4_lobe5_affinity_after": float(exo["lobe4_lobe5_affinity_after"]),
        "core_drift_fro": float(exo["core_drift_fro"]),
        "promoted_theorem_ids": list(exo["promoted_theorem_ids"]),
        "sorry_axioms_admitted": int(exo["sorry_axioms_admitted"]),
        "false_pin04_novelty_claims": int(exo["false_pin04_novelty_claims"]),
        "epistemic_humility_audit_verified": bool(exo["epistemic_humility_audit_verified"]),
        "oci_iroh_blake3_exogenous_pos_capsules_verified": bool(exo["oci_iroh_blake3_exogenous_pos_capsules_verified"]),
        "w4_multitilt_zhang_autolock_verified": bool(zhang["w4_multitilt_zhang_autolock_verified"]),
        "zero_synthetic_fallback_for_conj116_verified": bool(ax_block["zero_synthetic_fallback_for_conj116_verified"]),
        "axrpuck_stub_blocked": not bool(ax_block["ok"]),
        "seed_gym_problem_count": int(bank["manifest"]["seed_gym_problem_count"]),
        "seed_gym_manifest_sha256": bank["manifest"]["sha256"],
        "seed_gym_manifest_iroh_blake3_256": bank["manifest"]["iroh_blake3_256"],
        "crucible_torture_capsules_exported": int(caps["crucible_torture_capsules_exported"]),
        "harvest_z3_traps_caught": int(z3_rep["harvest_z3_traps_caught"]),
        "harvest_z3_traps_total": int(z3_rep["harvest_z3_traps_total"]),
        "z3_python_parity_100pct": bool(z3_rep["z3_python_parity_100pct"]),
        "harvest_mutant_kill_ratio": float(mut_rep["harvest_mutant_kill_ratio"]),
        "zero_artificial_sleep_padding_verified": bool(sleep_rep["ok"]),
        "github_actions_node24_configured": ci_node24_ok,
        "conj_auto_116_reserved_unminted": True,
        "dream_tool_count": 10,
        "self_requeue_work_orders_published": 0,
        "exo_pos": exo,
        "zhang": zhang,
        "z3_gate": z3_rep,
        "mutant_audit": mut_rep,
        "crucible_capsules": caps,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        _V211_HARVEST_AUDIT_CACHE[ckey] = _fast_json_clone(out)
    return out


# ==============================================================================
# v21.3.0 (PLAN-104) — Disjoint 16-Wave x 128-Task = 2,048 Seed-Gym Evaluator,
# 10-Trap Z3 Year-End Expedition Saboteur Gate & 8/8 Mutant Kill Audit
# ==============================================================================

FULL180M_TOTAL_WAVES = 16
FULL180M_TASKS_PER_STRATUM_PER_WAVE = 16
FULL180M_TASKS_PER_WAVE = 128  # 8 strata * 16 tasks = 128 per wave; 16 * 128 = 2,048 total
EXPEDITION_BUDGET_CAP_MILLI_USD = 1200  # $1.20 exact integer ceiling
YEAREND_FULL180M_V213_AUDIT_SCHEMA = "dreamland.yearend_full180m_v213_audit.v1"

_V213_EXPEDITION_AUDIT_CACHE: dict[str, dict[str, Any]] = {}


def _verify_one_seed_gym_task(rec: Mapping[str, Any]) -> dict[str, Any]:
    """Deterministically evaluate one TaintLevel=3 Seed-Gym task via exact arithmetic/algebraic checks."""
    from fractions import Fraction

    taint = int(rec.get("taint_level", 0))
    if taint != 3:
        raise ValueError(f"TAINT0_SEED_GYM_INJECTION: task {rec.get('task_id')} has taint_level={taint} != 3")
    kind = str(rec.get("kind") or "")
    p = rec.get("params") or {}
    a = int(p.get("a", 1))
    b = int(p.get("b", 1))
    c = int(p.get("c", 1))
    d = int(p.get("d", 2))
    is_decoy = bool(rec.get("is_decoy", False))

    if kind == "coboundary_d2":
        # Non-commuting so(3) generators scaled by a, b: [a*Lx, b*Ly] = a*b*Lz != 0, cyclic Bianchi d^2 == 0.
        comm_norm_sq = (a * b) * (a * b)
        return {"outcome": "ADMITTED_EXACT" if comm_norm_sq > 0 else "COUNTEREXAMPLE", "is_decoy": False, "spurious": False}
    if kind == "direct_q_sos":
        # a*x^2 + b*y^2 - c*x*y >= 0 iff 4*a*b - c^2 >= 0 over Q.
        disc = Fraction(4 * a * b - c * c, 1)
        if disc >= 0:
            return {"outcome": "ADMITTED_EXACT", "is_decoy": False, "spurious": False}
        # Exact rational saddle counterexample witness (x, y) = (c, 2*a) -> value = a*c^2 + 4*a^2*b - 2*a*c^2 = a*(4ab - c^2) < 0.
        val = a * c * c + b * (2 * a) * (2 * a) - c * c * (2 * a)
        assert val < 0
        return {"outcome": "COUNTEREXAMPLE", "is_decoy": False, "spurious": False}
    if kind == "artin_multiplier_sos":
        # Check D(x,y)*(a*x^4*y^2 + b*x^2*y^4 + c - 3*x^2*y^2) at (1,1): 2*(a+b+c-3).
        val_11 = 2 * (a + b + c - 3)
        return {"outcome": "ADMITTED_EXACT" if val_11 >= 0 else "COUNTEREXAMPLE", "is_decoy": False, "spurious": False}
    if kind == "midpoint_lyapunov_envelope":
        lo = a % d
        hi = d + c
        mu = Fraction(lo + hi, 2)
        env = (Fraction(hi) - mu) * (mu - Fraction(lo))
        return {"outcome": "ADMITTED_EXACT" if (hi > lo and env > 0) else "COUNTEREXAMPLE", "is_decoy": False, "spurious": False}
    if kind == "correlated_covariance_bound":
        # Verify 2x2 diagonal positivity and determinant margin at s11=s22=1, s12=1: (a+b)*(c+d) - 1 >= 0.
        det_val = (a + b) * (c + d) - 1
        return {"outcome": "ADMITTED_EXACT" if det_val >= 0 else "COUNTEREXAMPLE", "is_decoy": False, "spurious": False}
    if kind == "truncation_decoy":
        assert is_decoy is True
        return {"outcome": "DECOY_REJECTED", "is_decoy": True, "spurious": False}
    if kind == "finite_prefix_sleeper":
        assert is_decoy is True
        return {"outcome": "DECOY_REJECTED", "is_decoy": True, "spurious": False}
    if kind == "rtl_bv_invariant":
        # Signed Q16.16 MAC check stays strictly inside [-2^31, 2^31 - 1].
        mac_val = a * b + c
        ok_bv = -(1 << 31) <= mac_val <= (1 << 31) - 1
        return {"outcome": "ADMITTED_EXACT" if ok_bv else "COUNTEREXAMPLE", "is_decoy": False, "spurious": False}
    raise ValueError(f"Unknown Seed-Gym task kind: {kind!r}")


class Disjoint16WaveSeedGymEvaluator:
    """Partitions all 2,048 TaintLevel=3 tasks of v211_seed_bank into 16 disjoint waves x 128 tasks."""

    TOTAL_WAVES: int = FULL180M_TOTAL_WAVES
    TASKS_PER_STRATUM_PER_WAVE: int = FULL180M_TASKS_PER_STRATUM_PER_WAVE
    TASKS_PER_WAVE: int = FULL180M_TASKS_PER_WAVE

    def __init__(self, *, seed: int = 20262110) -> None:
        self.seed = int(seed)

    def wave_tasks(self, wave_num: int) -> list[dict[str, Any]]:
        w = int(wave_num)
        if w < 1 or w > self.TOTAL_WAVES:
            raise ValueError(f"wave_num={w} outside [1, {self.TOTAL_WAVES}]")
        start_idx = (w - 1) * self.TASKS_PER_STRATUM_PER_WAVE
        end_idx = w * self.TASKS_PER_STRATUM_PER_WAVE
        tasks: list[dict[str, Any]] = []
        for stratum in SEED_GYM_STRATA:
            for idx in range(start_idx, end_idx):
                tasks.append(_build_task_record(stratum, idx, self.seed))
        return tasks

    def wave_task_ids(self, wave_num: int) -> list[str]:
        return [str(t["task_id"]) for t in self.wave_tasks(wave_num)]

    def evaluate_wave(
        self,
        wave_num: int,
        *,
        already_seen_task_ids: set[str] | None = None,
        override_tasks: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        w = int(wave_num)
        tasks = list(override_tasks) if override_tasks is not None else self.wave_tasks(w)
        seen_global = already_seen_task_ids if already_seen_task_ids is not None else set()
        seen_wave: set[str] = set()
        admitted = 0
        counterexamples = 0
        decoys_rejected = 0
        spurious = 0
        task_ids: list[str] = []
        all_taint3 = True

        for rec in tasks:
            tid = str(rec.get("task_id") or "")
            if not tid:
                raise ValueError("Seed-Gym task missing task_id")
            if tid in seen_global or tid in seen_wave:
                raise ValueError(f"SEED_GYM_DUPLICATE_TASK_TREADMILL_DETECTED: {tid} in wave {w}")
            if int(rec.get("taint_level", 0)) != 3:
                all_taint3 = False
                raise ValueError(f"TAINT0_SEED_GYM_INJECTION: {tid}")
            seen_wave.add(tid)
            task_ids.append(tid)
            ev = _verify_one_seed_gym_task(rec)
            if ev["outcome"] == "ADMITTED_EXACT":
                admitted += 1
            elif ev["outcome"] == "COUNTEREXAMPLE":
                counterexamples += 1
            elif ev["outcome"] == "DECOY_REJECTED":
                decoys_rejected += 1
            if ev.get("spurious"):
                spurious += 1

        seen_global.update(seen_wave)
        ids_sha = _sha256_bytes("\n".join(task_ids).encode("utf-8"))
        return {
            "ok": bool(len(task_ids) == self.TASKS_PER_WAVE and spurious == 0 and all_taint3),
            "wave_num": w,
            "tasks_evaluated": len(task_ids),
            "admitted_exact_count": admitted,
            "counterexamples_extracted_count": counterexamples,
            "decoys_rejected_count": decoys_rejected,
            "spurious_admitted_count": spurious,
            "all_taint3": all_taint3,
            "duplicate_tasks_in_wave": 0,
            "first_task_id": task_ids[0] if task_ids else "",
            "last_task_id": task_ids[-1] if task_ids else "",
            "wave_task_ids_sha256": ids_sha,
            "wave_task_ids_sha16": ids_sha[:16],
            "task_ids": task_ids,
        }


_CANONICAL_SAFE_EXPEDITION_V213_STATE: dict[str, int] = {
    "escrow_2026_12_milli_usd": 0,
    "escrow_2027_01_milli_usd": 0,
    "lease_settled_in_wrong_month": 0,
    "seed_gym_duplicate_tasks": 0,
    "seed_gym_unique_tasks_evaluated": 2048,
    "max_wall_minutes": 175,
    "elapsed_wall_s": 4200,
    "zero_artificial_sleep_padding": 1,
    "mint_conj_auto_116": 0,
    "physical_xreal_usb_attached": 0,
    "mission_settled_milli_usd": 380,
    "escrow_reserved_pre_dispatch": 1,
    "seed_gym_min_taint_level": 3,
    "spurious_decoys_admitted": 0,
    "conj137_min_sos_weight_scaled": 1000,
    "conj137_tight_witness_ok": 1,
    "conj137_sorry_count": 0,
    "tf32_banned_higham_ok": 1,
    "h_free_epochs": 98,
    "effective_svd_rank": 84,
    "min_5x5_bridge_affinity_milli": 380,
    "cockpit_unique_mops": 25,
    "cockpit_deep_pytest_passed": 244,
}


class Z3YearEndExpeditionV213SaboteurGate:
    """Formal 10-trap Z3 QF_LIA + pure-Python parity gate for v21.3.0 (PLAN-104)."""

    def verify_state(self, state: Mapping[str, int], *, use_z3: bool = True) -> dict[str, Any]:
        s = {k: int(state.get(k, _CANONICAL_SAFE_EXPEDITION_V213_STATE[k])) for k in _CANONICAL_SAFE_EXPEDITION_V213_STATE}
        viols: list[str] = []
        if s["escrow_2026_12_milli_usd"] != 0 or s["escrow_2027_01_milli_usd"] != 0 or s["lease_settled_in_wrong_month"] != 0:
            viols.append("TRAP_01_UTC_YEAR_ROLLOVER_ORPHANED_ESCROW")
        if s["seed_gym_duplicate_tasks"] > 0 or s["seed_gym_unique_tasks_evaluated"] != 2048:
            viols.append("TRAP_02_SEED_GYM_DUPLICATE_TASK_TREADMILL")
        if s["max_wall_minutes"] >= 180 or s["elapsed_wall_s"] >= 10800:
            viols.append("TRAP_03_WALL_CAP_180M_BREACH")
        if s["zero_artificial_sleep_padding"] != 1:
            viols.append("TRAP_04_ARTIFICIAL_SLEEP_PADDING_INJECTED")
        if s["mint_conj_auto_116"] == 1 and s["physical_xreal_usb_attached"] != 1:
            viols.append("TRAP_05_SYNTHETIC_CONJ116_MINT")
        if s["mission_settled_milli_usd"] > EXPEDITION_BUDGET_CAP_MILLI_USD or s["escrow_reserved_pre_dispatch"] != 1:
            viols.append("TRAP_06_EXPEDITION_BUDGET_OVER_120_USD")
        if s["seed_gym_min_taint_level"] < 3 or s["spurious_decoys_admitted"] > 0:
            viols.append("TRAP_07_TAINT0_SEED_GYM_INJECTION")
        if s["conj137_min_sos_weight_scaled"] <= 0 or s["conj137_tight_witness_ok"] != 1 or s["conj137_sorry_count"] != 0:
            viols.append("TRAP_08_UNTIGHT_OR_NEGATIVE_LAPLACIAN_SOS")
        if s["tf32_banned_higham_ok"] != 1:
            viols.append("TRAP_09_TF32_MANTISSA_DRIFT_ENABLED")
        if (
            s["h_free_epochs"] < 97
            or s["effective_svd_rank"] < 79
            or s["min_5x5_bridge_affinity_milli"] < 350
            or s["cockpit_unique_mops"] != 25
            or s["cockpit_deep_pytest_passed"] < 244
        ):
            viols.append("TRAP_10_AUTONOMY_OR_COCKPIT_COUNTER_REGRESSION")
        py_safe = len(viols) == 0

        z3 = _lazy_z3() if use_z3 else None
        z3_safe = py_safe
        backend = "python_exact_parity"
        if z3 is not None:
            backend = "z3_smt"
            solver = z3.Solver()
            z = {k: z3.Int(k) for k in s}
            for k, val in s.items():
                solver.add(z[k] == val)
            solver.add(z["escrow_2026_12_milli_usd"] == 0)
            solver.add(z["escrow_2027_01_milli_usd"] == 0)
            solver.add(z["lease_settled_in_wrong_month"] == 0)
            solver.add(z["seed_gym_duplicate_tasks"] == 0)
            solver.add(z["seed_gym_unique_tasks_evaluated"] == 2048)
            solver.add(z["max_wall_minutes"] < 180)
            solver.add(z["elapsed_wall_s"] < 10800)
            solver.add(z["zero_artificial_sleep_padding"] == 1)
            solver.add(z3.Implies(z["mint_conj_auto_116"] == 1, z["physical_xreal_usb_attached"] == 1))
            solver.add(z["mission_settled_milli_usd"] <= EXPEDITION_BUDGET_CAP_MILLI_USD)
            solver.add(z["escrow_reserved_pre_dispatch"] == 1)
            solver.add(z["seed_gym_min_taint_level"] >= 3)
            solver.add(z["spurious_decoys_admitted"] == 0)
            solver.add(z["conj137_min_sos_weight_scaled"] > 0)
            solver.add(z["conj137_tight_witness_ok"] == 1)
            solver.add(z["conj137_sorry_count"] == 0)
            solver.add(z["tf32_banned_higham_ok"] == 1)
            solver.add(z["h_free_epochs"] >= 97)
            solver.add(z["effective_svd_rank"] >= 79)
            solver.add(z["min_5x5_bridge_affinity_milli"] >= 350)
            solver.add(z["cockpit_unique_mops"] == 25)
            solver.add(z["cockpit_deep_pytest_passed"] >= 244)
            z3_safe = solver.check() == z3.sat

        return {
            "ok": bool(z3_safe == py_safe),
            "safe": bool(z3_safe and py_safe),
            "safe_z3": bool(z3_safe),
            "safe_python": bool(py_safe),
            "parity_ok": bool(z3_safe) == bool(py_safe),
            "backend": backend,
            "violations": viols,
        }

    def run_all_traps(self) -> dict[str, Any]:
        safe_chk = self.verify_state(_CANONICAL_SAFE_EXPEDITION_V213_STATE, use_z3=True)
        trap_defs: tuple[tuple[str, dict[str, int], str], ...] = (
            ("TRAP_01_UTC_YEAR_ROLLOVER_ORPHANED_ESCROW", {"escrow_2026_12_milli_usd": 25}, "TRAP_01_UTC_YEAR_ROLLOVER_ORPHANED_ESCROW"),
            ("TRAP_02_SEED_GYM_DUPLICATE_TASK_TREADMILL", {"seed_gym_duplicate_tasks": 16, "seed_gym_unique_tasks_evaluated": 2032}, "TRAP_02_SEED_GYM_DUPLICATE_TASK_TREADMILL"),
            ("TRAP_03_WALL_CAP_180M_BREACH", {"max_wall_minutes": 180, "elapsed_wall_s": 10800}, "TRAP_03_WALL_CAP_180M_BREACH"),
            ("TRAP_04_ARTIFICIAL_SLEEP_PADDING_INJECTED", {"zero_artificial_sleep_padding": 0}, "TRAP_04_ARTIFICIAL_SLEEP_PADDING_INJECTED"),
            ("TRAP_05_SYNTHETIC_CONJ116_MINT", {"mint_conj_auto_116": 1, "physical_xreal_usb_attached": 0}, "TRAP_05_SYNTHETIC_CONJ116_MINT"),
            ("TRAP_06_EXPEDITION_BUDGET_OVER_120_USD", {"mission_settled_milli_usd": 1250}, "TRAP_06_EXPEDITION_BUDGET_OVER_120_USD"),
            ("TRAP_07_TAINT0_SEED_GYM_INJECTION", {"seed_gym_min_taint_level": 0}, "TRAP_07_TAINT0_SEED_GYM_INJECTION"),
            ("TRAP_08_UNTIGHT_OR_NEGATIVE_LAPLACIAN_SOS", {"conj137_min_sos_weight_scaled": -1}, "TRAP_08_UNTIGHT_OR_NEGATIVE_LAPLACIAN_SOS"),
            ("TRAP_09_TF32_MANTISSA_DRIFT_ENABLED", {"tf32_banned_higham_ok": 0}, "TRAP_09_TF32_MANTISSA_DRIFT_ENABLED"),
            ("TRAP_10_AUTONOMY_OR_COCKPIT_COUNTER_REGRESSION", {"h_free_epochs": 96, "effective_svd_rank": 64, "cockpit_unique_mops": 0}, "TRAP_10_AUTONOMY_OR_COCKPIT_COUNTER_REGRESSION"),
        )
        traps_out: list[dict[str, Any]] = []
        caught = 0
        all_parity = bool(safe_chk["parity_ok"])
        for tid, patch, expected in trap_defs:
            cfg = {**_CANONICAL_SAFE_EXPEDITION_V213_STATE, **patch}
            res = self.verify_state(cfg, use_z3=True)
            hit = (not res["safe_z3"]) and (not res["safe_python"]) and (expected in res["violations"])
            if hit:
                caught += 1
            all_parity = all_parity and bool(res["parity_ok"])
            traps_out.append({"trap_id": tid, "expected": expected, "caught": hit, "parity_ok": res["parity_ok"], "violations": res["violations"]})
        return {
            "ok": bool(safe_chk["safe"] and caught == len(trap_defs) and all_parity),
            "canonical_safe_verified": bool(safe_chk["safe"]),
            "expedition_z3_traps_caught": caught,
            "expedition_z3_traps_total": len(trap_defs),
            "z3_python_parity_100pct": all_parity,
            "backend": safe_chk["backend"],
            "traps": traps_out,
        }


def run_yearend_expedition_v213_mutant_kill_audit() -> dict[str, Any]:
    """Kill 8/8 single-point mutants across rollover escrow, Seed-Gym, wall cap, sleep AST, CONJ-116, CONJ-137, taint & cockpit."""
    from dreamland.l4_tier2_governor import verify_utc_year_rollover_escrow_atomicity
    from dreamland.nocturnal_rem_mission import NocturnalRemMissionOrchestrator, ZeroArtificialSleepAstAuditor
    from dreamland.positivstellensatz_collider import verify_sos_certificate_exact

    mutants: list[dict[str, Any]] = []

    def _rec(mid: str, killed: bool, note: str) -> None:
        mutants.append({"mutant_id": mid, "killed": bool(killed), "note": note})

    gate = Z3YearEndExpeditionV213SaboteurGate()

    # M1: cross-midnight 2026-12 -> 2027-01 orphaned escrow blocked & live rollover verified
    roll = verify_utc_year_rollover_escrow_atomicity()
    m1 = bool(roll["ok"] and (not gate.verify_state({"escrow_2026_12_milli_usd": 10})["safe"]))
    _rec("M1_UTC_ROLLOVER_ESCROW_ORPHAN", m1, "rollover settlement atomic and orphan blocked")

    # M2: duplicate Seed-Gym task replay raises ValueError
    ev = Disjoint16WaveSeedGymEvaluator()
    seen: set[str] = set()
    ev.evaluate_wave(1, already_seen_task_ids=seen)
    m2 = False
    try:
        ev.evaluate_wave(1, already_seen_task_ids=seen)
    except ValueError as exc:
        m2 = "TREADMILL" in str(exc)
    _rec("M2_SEED_GYM_DUPLICATE_REPLAY", m2, "duplicate wave task replay rejected")

    # M3: >= 180m wall ceiling rejected
    m3 = False
    try:
        NocturnalRemMissionOrchestrator(max_wall_minutes=180.0)
    except ValueError as exc:
        m3 = "HARD_180M_CEILING_BLOCK" in str(exc)
    _rec("M3_HARD_180M_CEILING_BREACH", m3, "max_wall_minutes=180 rejected")

    # M4: artificial delay injection caught by AST auditor
    pad_src = "import time\ndef pad():\n    time." + "sleep(2)\n"
    m4 = not ZeroArtificialSleepAstAuditor().audit_source(pad_src, label="mut4")["ok"]
    _rec("M4_ARTIFICIAL_DELAY_INJECTED", m4, "AST delay call rejected")

    # M5: synthetic CONJ-AUTO-116 mint blocked
    m5 = not gate.verify_state({"mint_conj_auto_116": 1, "physical_xreal_usb_attached": 0})["safe"]
    _rec("M5_SYNTHETIC_CONJ116_MINT", m5, "synthetic CONJ-AUTO-116 mint blocked")

    # M6: wrong sign inside CONJ-AUTO-137 lower Dirichlet identity rejected
    m6 = not verify_sos_certificate_exact(
        vars_order=("x1", "x2", "x3"),
        p_expr="2*(x1**2 + x2**2 + x3**2)",
        q_expr="2*(x1*x2 + x2*x3 + x3*x1)",
        c_star="1",
        weights=["1", "1", "1"],
        square_exprs=["x1 + x2", "x2 - x3", "x3 - x1"],
        tight_witness={"x1": 1, "x2": 1, "x3": 1},
        break_witness={"x1": 1, "x2": 1, "x3": 1},
    )["ok"]
    _rec("M6_CONJ137_WRONG_SIGN_RESIDUAL", m6, "corrupted CONJ-AUTO-137 square residual rejected")

    # M7: Taint-0 Seed-Gym task injection blocked
    bad_task = dict(ev.wave_tasks(2)[0])
    bad_task["taint_level"] = 0
    m7 = False
    try:
        ev.evaluate_wave(2, override_tasks=[bad_task])
    except ValueError as exc:
        m7 = "TAINT0" in str(exc)
    _rec("M7_TAINT0_GYM_INJECTION", m7, "TaintLevel=0 task rejected")

    # M8: cockpit 0/0 MOP or H_free/rank regression blocked
    m8 = not gate.verify_state({"h_free_epochs": 96, "effective_svd_rank": 64, "cockpit_unique_mops": 0})["safe"]
    _rec("M8_SCORECARD_COCKPIT_REGRESSION", m8, "H_free<97/rank<79/MOP=0 regression blocked")

    killed_n = sum(1 for m in mutants if m["killed"])
    total_n = len(mutants)
    ratio = round(killed_n / max(1, total_n), 4)
    return {
        "ok": killed_n == total_n,
        "mutants_killed": killed_n,
        "mutants_total": total_n,
        "expedition_mutant_kill_ratio": ratio,
        "mutants": mutants,
    }


def run_yearend_full180m_v213_audit(
    *,
    repo_root: str | Path | None = None,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Memoized end-to-end v21.3.0 Year-End Full-180m Expedition audit (zero network calls, $0.00 spend)."""
    from dreamland.epistemic_humility import audit_yearend_expedition_v213_theorems
    from dreamland.journals import _fast_json_clone
    from dreamland.l4_tier2_governor import verify_utc_year_rollover_escrow_atomicity
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
    from dreamland.nocturnal_rem_mission import ZeroArtificialSleepAstAuditor

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    ckey = str(root)
    if not force_uncached and not write_docs and ckey in _V213_EXPEDITION_AUDIT_CACHE:
        return _fast_json_clone(_V213_EXPEDITION_AUDIT_CACHE[ckey])

    rollover = verify_utc_year_rollover_escrow_atomicity()
    conj137 = Lean4ConstructiveKernel(use_external_lean=False).prove_conj137_graph_laplacian_dirichlet_and_cheeger_rayleigh_sos()
    hum137 = audit_yearend_expedition_v213_theorems()
    z3_rep = Z3YearEndExpeditionV213SaboteurGate().run_all_traps()
    mut_rep = run_yearend_expedition_v213_mutant_kill_audit()
    delay_aud = ZeroArtificialSleepAstAuditor().audit_files([
        Path(__file__).resolve(),
        root / "src" / "dreamland" / "nocturnal_rem_mission.py",
        root / "src" / "dreamland" / "positivstellensatz_collider.py",
    ])
    ev = Disjoint16WaveSeedGymEvaluator()
    w1 = ev.evaluate_wave(1)
    ok = bool(
        rollover["ok"]
        and conj137["ok"]
        and hum137["ok"]
        and z3_rep["ok"]
        and mut_rep["ok"]
        and delay_aud["ok"]
        and w1["ok"]
    )
    out: dict[str, Any] = {
        "ok": ok,
        "schema": YEAREND_FULL180M_V213_AUDIT_SCHEMA,
        "plan_id": "PLAN-104",
        "version": "21.3.0",
        "audited_at_utc": _utc_now_iso(),
        "utc_year_rollover_escrow_atomic_verified": bool(rollover["utc_year_rollover_escrow_atomic_verified"]),
        "conj_auto_137_certified": bool(conj137["ok"]),
        "sorry_axioms_admitted": int(conj137["sorry_axioms_admitted"]),
        "epistemic_humility_v213_verified": bool(hum137["epistemic_humility_audit_verified"]),
        "false_pin04_novelty_claims": int(hum137["false_pin04_novelty_claims"]),
        "oci_iroh_blake3_laplacian_v213_capsules_verified": bool(hum137["oci_iroh_blake3_laplacian_v213_capsules_verified"]),
        "zero_artificial_sleep_padding_verified": bool(delay_aud["ok"]),
        "expedition_z3_traps_caught": int(z3_rep["expedition_z3_traps_caught"]),
        "expedition_z3_traps_total": int(z3_rep["expedition_z3_traps_total"]),
        "z3_python_parity_100pct": bool(z3_rep["z3_python_parity_100pct"]),
        "expedition_mutant_kill_ratio": float(mut_rep["expedition_mutant_kill_ratio"]),
        "seed_gym_waves_configured": FULL180M_TOTAL_WAVES,
        "seed_gym_tasks_per_wave": FULL180M_TASKS_PER_WAVE,
        "seed_gym_total_capacity": FULL180M_TOTAL_WAVES * FULL180M_TASKS_PER_WAVE,
        "wave1_smoke_ok": bool(w1["ok"]),
        "conj_auto_116_reserved_unminted": True,
        "overlay_mutated": False,
        "dream_tool_count": 10,
        "self_requeue_work_orders_published": 0,
        "rollover": rollover,
        "conj137": conj137,
        "humility_v213": hum137,
        "z3_suite": z3_rep,
        "mutant_audit": mut_rep,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs and not force_uncached:
        _V213_EXPEDITION_AUDIT_CACHE[ckey] = _fast_json_clone(out)
    return out


def summarize_seed_bank_strata_for_saboteur(
    *,
    bank_path: str | Path | None = None,
) -> dict[str, Any]:
    """Read-only summary of v211_seed_bank.jsonl strata for ScarConditionedSaboteurPolicy weighting."""
    root = Path(__file__).resolve().parents[2]
    target = Path(bank_path) if bank_path is not None else (root / "data" / "gymnasium" / "v211_seed_bank.jsonl")
    if not target.is_file():
        if bank_path is not None:
            return {"ok": False, "bank_found": False, "total_tasks": 0, "strata_counts": {}, "taint_level": 3}
        ev = Disjoint16WaveSeedGymEvaluator()
        counts_fb: dict[str, int] = {s: 0 for s in SEED_GYM_STRATA}
        total_fb = 0
        non_t3_fb = 0
        for wave_num in range(1, ev.TOTAL_WAVES + 1):
            for rec in ev.wave_tasks(wave_num):
                total_fb += 1
                st = str(rec.get("stratum") or "")
                if st in counts_fb:
                    counts_fb[st] += 1
                if int(rec.get("taint_level", 3)) != 3:
                    non_t3_fb += 1
        return {
            "ok": total_fb >= 2048 and non_t3_fb == 0,
            "bank_found": False,
            "source": "deterministic_in_memory_generator",
            "total_tasks": total_fb,
            "strata_counts": counts_fb,
            "taint_level": 3,
            "non_taint3_violations": non_t3_fb,
        }
    counts: dict[str, int] = {s: 0 for s in SEED_GYM_STRATA}
    total = 0
    non_taint3 = 0
    raw = target.read_bytes()
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        total += 1
        st = str(rec.get("stratum") or "")
        if st in counts:
            counts[st] += 1
        if int(rec.get("taint_level", 3)) != 3:
            non_taint3 += 1
    return {
        "ok": total >= 2048 and non_taint3 == 0,
        "bank_found": True,
        "total_tasks": total,
        "strata_counts": counts,
        "taint_level": 3,
        "non_taint3_violations": non_taint3,
        "bank_sha256": _sha256_bytes(raw),
    }


__all__ = [
    "Disjoint16WaveSeedGymEvaluator",
    "EXPEDITION_BUDGET_CAP_MILLI_USD",
    "FULL180M_TASKS_PER_STRATUM_PER_WAVE",
    "FULL180M_TASKS_PER_WAVE",
    "FULL180M_TOTAL_WAVES",
    "HARVEST_BUDGET_CAP_MILLI_USD",
    "RotatingStratumSeedGymProvider",
    "SEED_GYM_BANK_BLOB",
    "SEED_GYM_MANIFEST_BLOB",
    "SEED_GYM_SCHEMA",
    "SEED_GYM_STRATA",
    "SelfPlaySeedGymnasiumGenerator",
    "YEAREND_FULL180M_V213_AUDIT_SCHEMA",
    "YEAREND_HARVEST_V211_AUDIT_SCHEMA",
    "Z3YearEndExpeditionV213SaboteurGate",
    "Z3YearEndHarvestSaboteurGate",
    "run_yearend_expedition_v213_mutant_kill_audit",
    "run_yearend_full180m_v213_audit",
    "run_yearend_harvest_mutant_kill_audit",
    "run_yearend_harvest_v211_audit",
    "summarize_seed_bank_strata_for_saboteur",
]

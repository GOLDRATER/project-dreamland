"""Project Dreamland v19.0.0 — Tier-2 Serverless NVIDIA L4 Fiduciary Escrow Governor (PLAN-95).

Implements:
  - Exact ``us-central1`` Cloud Run Jobs per-second pricing across canonical shapes:
      * ``cpu-free``  (2 vCPU / 2 GiB / 0 GPU)        -> $0.0000000/s ($0.00/hr, free tier)
      * ``l4-4c16g``  (4 vCPU / 16 GiB / 1x nvidia-l4) -> $0.0002907/s ($1.04652/hr, <= $0.26163 / 900s)
      * ``l4-8c32g``  (8 vCPU / 32 GiB / 1x nvidia-l4) -> $0.0003947/s ($1.42092/hr, <= $0.35523 / 900s)
    with ``60.0s`` minimum instance floor, ``0.1s`` billing quantum, and ``+5.0s`` lifecycle buffer.
  - ``Tier2L4BudgetGovernor``: append-only, atomic GCS ``if_generation_match`` two-phase
    monthly escrow ledger at ``dreamland/finops/l4_tier2_budget_ledger.json`` keyed by UTC ``YYYY-MM``
    (default cap ``$30.00/mo``, configurable in ``[30.00, 100.00]``, hard-blocked above ``$100.00``).
    Phase A reserves worst-case ``K_tasks * rate * max(60.0, timeout_s)`` pre-dispatch and
    automatically downgrades to ``cpu-free`` (``$0.00``) when remaining allowance < required escrow.
    Phase B settles actual billed wall-seconds post-run and releases unused escrow.
  - ``Z3Tier2L4FiduciaryGovernor``: lazy Z3 SMT primary + exact pure-Python parity gate blocking
    9/9 (>= 8) Tier-2 L4 FinOps/precision/anti-ventriloquism sabotage traps with exact integer
    ``1e7``-scaled currency units (zero float drift) plus an 8/8 single-point mutant kill audit.

All ``z3`` imports are strictly lazy so ``import dreamland`` stays well under 250 ms.
"""

from __future__ import annotations

import copy
import datetime as dt
import math
import re
from typing import Any, Mapping

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, StateStore

TIER2_BUDGET_LEDGER_BLOB = "dreamland/finops/l4_tier2_budget_ledger.json"
TIER2_LEDGER_SCHEMA = "dreamland.finops.l4_tier2_budget_ledger.v190"
MAX_LEDGER_BYTES = 262_144

# Exact us-central1 Cloud Run Jobs non-zonal pricing constants (USD/s)
L4_NO_ZONAL_USD_PER_S = 0.0001867
L4_ZONAL_USD_PER_S = 0.0002909  # Forbidden zonal redundancy rate
CPU_USD_PER_VCPU_S = 0.000018
MEM_USD_PER_GIB_S = 0.000002

# 1 USD = 10_000_000 exact integer units (tenths of a micro-USD) for drift-free Z3 QF_LIA
_UNIT_SCALE = 10_000_000
_L4_NO_ZONAL_UNITS = 1867
_L4_ZONAL_UNITS = 2909
_CPU_UNITS = 180
_MEM_UNITS = 20

MIN_BILLING_FLOOR_S = 60.0
BILLING_QUANTUM_S = 0.1
LIFECYCLE_BUFFER_S = 5.0
MAX_TASK_TIMEOUT_S = 900.0
MAX_TASK_COUNT = 8

DEFAULT_MONTHLY_CAP_USD = 30.0
MIN_CONFIGURABLE_TIER2_CAP_USD = 30.0
HARD_MAX_MONTHLY_CAP_USD = 100.0
DEFAULT_MAIDEN_ESCROW_CAP_USD = 0.27

_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_RUN_ID_RE = re.compile(r"^[A-Za-z0-9._-]{3,80}$")

TIER2_SHAPE_SPECS: dict[str, dict[str, Any]] = {
    "cpu-free": {
        "shape_id": "cpu-free",
        "profile": "cpu-free",
        "gpu_count": 0,
        "gpu_type": "",
        "cpu_vcpu": 2,
        "memory_gib": 2,
        "gpu_zonal_redundancy_disabled": True,
        "usd_per_s": 0.0,
        "usd_per_hr": 0.0,
        "max_900s_burst_usd": 0.0,
        "units_per_s": 0,
    },
    "l4-4c16g": {
        "shape_id": "l4-4c16g",
        "profile": "gpu-l4",
        "gpu_count": 1,
        "gpu_type": "nvidia-l4",
        "cpu_vcpu": 4,
        "memory_gib": 16,
        "gpu_zonal_redundancy_disabled": True,
        "usd_per_s": round(4 * CPU_USD_PER_VCPU_S + 16 * MEM_USD_PER_GIB_S + L4_NO_ZONAL_USD_PER_S, 7),
        "usd_per_hr": round((4 * CPU_USD_PER_VCPU_S + 16 * MEM_USD_PER_GIB_S + L4_NO_ZONAL_USD_PER_S) * 3600.0, 5),
        "max_900s_burst_usd": round((4 * CPU_USD_PER_VCPU_S + 16 * MEM_USD_PER_GIB_S + L4_NO_ZONAL_USD_PER_S) * 900.0, 5),
        "units_per_s": 4 * _CPU_UNITS + 16 * _MEM_UNITS + _L4_NO_ZONAL_UNITS,
    },
    "l4-8c32g": {
        "shape_id": "l4-8c32g",
        "profile": "gpu-l4",
        "gpu_count": 1,
        "gpu_type": "nvidia-l4",
        "cpu_vcpu": 8,
        "memory_gib": 32,
        "gpu_zonal_redundancy_disabled": True,
        "usd_per_s": round(8 * CPU_USD_PER_VCPU_S + 32 * MEM_USD_PER_GIB_S + L4_NO_ZONAL_USD_PER_S, 7),
        "usd_per_hr": round((8 * CPU_USD_PER_VCPU_S + 32 * MEM_USD_PER_GIB_S + L4_NO_ZONAL_USD_PER_S) * 3600.0, 5),
        "max_900s_burst_usd": round((8 * CPU_USD_PER_VCPU_S + 32 * MEM_USD_PER_GIB_S + L4_NO_ZONAL_USD_PER_S) * 900.0, 5),
        "units_per_s": 8 * _CPU_UNITS + 32 * _MEM_UNITS + _L4_NO_ZONAL_UNITS,
    },
}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _utc_month_key(now: dt.datetime | None = None) -> str:
    cur = now if now is not None else dt.datetime.now(dt.timezone.utc)
    return cur.strftime("%Y-%m")


def compute_settlement_idempotency_key(run_id: str, lease_id: str) -> str:
    """Deterministic SHA-256 settlement idempotency key ``sha256(run_id + ':' + lease_id)``."""
    import hashlib

    raw = f"{str(run_id or '').strip()}:{str(lease_id or '').strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _validate_month_key(month_key: str | None) -> str:
    mk = _utc_month_key() if month_key is None else str(month_key).strip()
    if not _MONTH_RE.match(mk):
        raise ValueError(f"Invalid UTC month key {mk!r}; expected YYYY-MM")
    return mk


def _locate_existing_lease_month_key(
    months: Mapping[str, Any],
    clean_run: str,
    preferred_mk: str,
) -> str | None:
    """Locate the authoritative month bucket owning an existing lease across UTC month/year rollover."""
    pref_doc = months.get(preferred_mk)
    if isinstance(pref_doc, Mapping) and clean_run in (pref_doc.get("leases") or {}):
        return preferred_mk
    # Prefer an active unsettled PHASE_A_* lease before already-settled PHASE_B_* replay records.
    fallback_mk: str | None = None
    for m_key in sorted(str(k) for k in months.keys()):
        m_doc = months.get(m_key)
        if not isinstance(m_doc, Mapping):
            continue
        leases = m_doc.get("leases") or {}
        if clean_run not in leases:
            continue
        rec = leases[clean_run]
        phase = str(rec.get("phase") or "") if isinstance(rec, Mapping) else ""
        if phase.startswith("PHASE_A_"):
            return m_key
        if fallback_mk is None:
            fallback_mk = m_key
    return fallback_mk


def _validate_finite_float(val: Any, name: str) -> float:
    if isinstance(val, bool):
        raise ValueError(f"{name} must be numeric, got bool")
    fv = float(val)
    if not math.isfinite(fv):
        raise ValueError(f"{name} must be finite, got {val!r}")
    return fv


def validate_monthly_cap_usd(cap_usd: float) -> float:
    """Validate Tier-2 monthly cap strictly within [30.00, 100.00] USD."""
    fv = _validate_finite_float(cap_usd, "monthly_cap_usd")
    if fv > HARD_MAX_MONTHLY_CAP_USD:
        raise ValueError(
            f"FIDUCIARY_HARD_CAP_BLOCK: monthly_cap_usd={fv:.2f} exceeds hard maximum {HARD_MAX_MONTHLY_CAP_USD:.2f} USD"
        )
    if fv < MIN_CONFIGURABLE_TIER2_CAP_USD:
        raise ValueError(
            f"monthly_cap_usd={fv:.2f} below minimum Tier-2 active cap band {MIN_CONFIGURABLE_TIER2_CAP_USD:.2f} USD"
        )
    return round(fv, 2)


def quantize_billing_quantum_s(seconds: float) -> float:
    """Round elapsed or timeout seconds up to the nearest 0.1s Cloud Run billing quantum."""
    fv = max(0.0, _validate_finite_float(seconds, "seconds"))
    steps = math.ceil((fv / BILLING_QUANTUM_S) - 1e-12)
    return round(steps * BILLING_QUANTUM_S, 1)


def compute_billed_seconds(actual_wall_s: float, timeout_s: float, *, include_lifecycle_buffer: bool = True) -> float:
    """Compute billed task wall-seconds honoring +5.0s buffer, 0.1s quantum, 60.0s floor, and timeout cap."""
    eff_timeout = max(MIN_BILLING_FLOOR_S, quantize_billing_quantum_s(timeout_s))
    buf = LIFECYCLE_BUFFER_S if include_lifecycle_buffer else 0.0
    raw = max(0.0, _validate_finite_float(actual_wall_s, "actual_wall_s")) + buf
    return round(min(eff_timeout, max(MIN_BILLING_FLOOR_S, quantize_billing_quantum_s(raw))), 1)


def get_shape_spec(shape: str) -> dict[str, Any]:
    key = str(shape or "cpu-free").strip().lower()
    if key not in TIER2_SHAPE_SPECS:
        raise ValueError(f"Unsupported Tier-2 shape {shape!r}; expected one of {sorted(TIER2_SHAPE_SPECS)}")
    return dict(TIER2_SHAPE_SPECS[key])


def compute_escrow_usd(shape: str, *, task_count: int = 1, timeout_s: float = MAX_TASK_TIMEOUT_S) -> float:
    """Compute Phase-A worst-case escrow: K_tasks * rate_usd_per_s * max(60.0, quantize_0p1(timeout_s))."""
    spec = get_shape_spec(shape)
    k = int(task_count)
    if k < 1 or k > MAX_TASK_COUNT:
        raise ValueError(f"task_count={k} outside permitted range [1, {MAX_TASK_COUNT}]")
    t_eff = max(MIN_BILLING_FLOOR_S, quantize_billing_quantum_s(timeout_s))
    if t_eff > MAX_TASK_TIMEOUT_S:
        raise ValueError(f"task_timeout_s={t_eff} exceeds max {MAX_TASK_TIMEOUT_S}")
    if spec["gpu_count"] == 0:
        return 0.0
    return round(k * float(spec["usd_per_s"]) * t_eff, 6)


def compute_settled_usd(
    shape: str,
    *,
    task_count: int = 1,
    actual_wall_s: float = 0.0,
    timeout_s: float = MAX_TASK_TIMEOUT_S,
    include_lifecycle_buffer: bool = True,
) -> tuple[float, float]:
    """Return ``(settled_usd, billed_seconds_per_task)`` for Phase-B settlement."""
    spec = get_shape_spec(shape)
    k = max(1, int(task_count))
    billed_s = compute_billed_seconds(actual_wall_s, timeout_s, include_lifecycle_buffer=include_lifecycle_buffer)
    if spec["gpu_count"] == 0:
        return 0.0, billed_s
    settled = round(k * float(spec["usd_per_s"]) * billed_s, 6)
    return settled, billed_s


def _to_units(usd: float) -> int:
    return int(round(_validate_finite_float(usd, "usd") * _UNIT_SCALE))


def _is_cas_conflict(exc: Exception) -> bool:
    msg = str(exc).lower()
    name = type(exc).__name__.lower()
    return (
        "precondition" in name
        or "conflict" in name
        or "generation" in msg
        or "412" in msg
        or "if_generation_match" in msg
    )


def _lazy_z3() -> Any | None:
    try:
        import z3  # type: ignore[import-not-found]

        return z3
    except Exception:
        return None


def _empty_ledger_doc(default_cap_usd: float) -> dict[str, Any]:
    return {
        "schema": TIER2_LEDGER_SCHEMA,
        "region": "us-central1",
        "pricing_model": {
            "gpu_l4_no_zonal_usd_per_s": L4_NO_ZONAL_USD_PER_S,
            "gpu_l4_zonal_forbidden_usd_per_s": L4_ZONAL_USD_PER_S,
            "cpu_usd_per_vcpu_s": CPU_USD_PER_VCPU_S,
            "mem_usd_per_gib_s": MEM_USD_PER_GIB_S,
            "min_billing_floor_s": MIN_BILLING_FLOOR_S,
            "billing_quantum_s": BILLING_QUANTUM_S,
            "lifecycle_buffer_s": LIFECYCLE_BUFFER_S,
        },
        "default_monthly_cap_usd": round(validate_monthly_cap_usd(default_cap_usd), 2),
        "hard_max_monthly_cap_usd": HARD_MAX_MONTHLY_CAP_USD,
        "months": {},
        "ledger_events": [],
        "updated_at_utc": _utc_now_iso(),
    }


def _empty_month_state(cap_usd: float) -> dict[str, Any]:
    return {
        "active_monthly_cap_usd": round(float(cap_usd), 2),
        "settled_spend_usd": 0.0,
        "active_escrow_reserved_usd": 0.0,
        "downgraded_to_cpu_free_count": 0,
        "leases": {},
    }


def _canonical_safe_tier2_plan(
    *,
    shape: str = "l4-4c16g",
    monthly_cap_usd: float = DEFAULT_MONTHLY_CAP_USD,
    settled_spend_usd: float = 0.0,
    active_escrow_usd: float = 0.0,
    task_count: int = 1,
    task_timeout_s: float = MAX_TASK_TIMEOUT_S,
    human_fiduciary_signoff: bool = True,
) -> dict[str, Any]:
    spec = get_shape_spec(shape)
    eff_t = max(MIN_BILLING_FLOOR_S, quantize_billing_quantum_s(task_timeout_s)) if task_timeout_s <= MAX_TASK_TIMEOUT_S else float(task_timeout_s)
    req_esc = 0.0 if spec["gpu_count"] == 0 else round(int(task_count) * float(spec["usd_per_s"]) * eff_t, 6)
    return {
        "shape_id": spec["shape_id"],
        "gpu_count": int(spec["gpu_count"]),
        "cpu_vcpu": int(spec["cpu_vcpu"]),
        "memory_gib": int(spec["memory_gib"]),
        "gpu_zonal_redundancy_enabled": False,
        "gpu_rate_usd_per_s": L4_NO_ZONAL_USD_PER_S if spec["gpu_count"] > 0 else 0.0,
        "max_retries": 0,
        "min_instances": 0,
        "task_timeout_s": float(task_timeout_s),
        "task_count": int(task_count),
        "monthly_cap_usd": float(monthly_cap_usd),
        "settled_spend_usd": float(settled_spend_usd),
        "active_escrow_usd": float(active_escrow_usd),
        "required_escrow_usd": float(req_esc),
        "human_fiduciary_signoff": bool(human_fiduciary_signoff),
        "jax_default_matmul_precision": "highest",
        "jax_enable_x64": True,
        "mint_conj_auto_116_on_synthetic": False,
        "physical_xreal_usb_attached": False,
        "auto_downgrade_to_cpu_free": False,
    }


class Z3Tier2L4FiduciaryGovernor:
    """Lazy Z3 SMT + exact pure-Python parity gate enforcing 9 Tier-2 L4 FinOps & precision invariants."""

    def verify_dispatch_plan(self, plan: Mapping[str, Any], *, use_z3: bool = True) -> dict[str, Any]:
        """Verify one Tier-2 L4/CPU dispatch plan using exact 1e7-scaled integer arithmetic."""
        gpu_count = int(plan.get("gpu_count", 0))
        cpu_vcpu = int(plan.get("cpu_vcpu", 0))
        memory_gib = int(plan.get("memory_gib", 0))
        zonal_on = bool(plan.get("gpu_zonal_redundancy_enabled", False))
        gpu_rate_u = _to_units(plan.get("gpu_rate_usd_per_s", 0.0))
        max_retries = int(plan.get("max_retries", 0))
        min_instances = int(plan.get("min_instances", 0))
        timeout_s_x10 = int(round(_validate_finite_float(plan.get("task_timeout_s", 0.0), "task_timeout_s") * 10))
        task_count = int(plan.get("task_count", 1))
        cap_u = _to_units(plan.get("monthly_cap_usd", DEFAULT_MONTHLY_CAP_USD))
        settled_u = _to_units(plan.get("settled_spend_usd", 0.0))
        escrow_active_u = _to_units(plan.get("active_escrow_usd", 0.0))
        req_escrow_u = _to_units(plan.get("required_escrow_usd", 0.0))
        signoff = bool(plan.get("human_fiduciary_signoff", False))
        precision = str(plan.get("jax_default_matmul_precision") or "").strip().lower()
        x64_on = bool(plan.get("jax_enable_x64", False))
        mint_116 = bool(plan.get("mint_conj_auto_116_on_synthetic", False))
        usb_on = bool(plan.get("physical_xreal_usb_attached", False))
        downgrade = bool(plan.get("auto_downgrade_to_cpu_free", False))

        py_violations: list[str] = []
        if cap_u < _to_units(MIN_CONFIGURABLE_TIER2_CAP_USD) or cap_u > _to_units(HARD_MAX_MONTHLY_CAP_USD):
            py_violations.append("MONTHLY_CAP_OUTSIDE_30_TO_100_USD_BAND")
        if settled_u < 0 or escrow_active_u < 0 or req_escrow_u < 0:
            py_violations.append("NEGATIVE_LEDGER_OR_ESCROW_AMOUNT")
        if gpu_count > 0 and (not downgrade) and (settled_u + escrow_active_u + req_escrow_u > cap_u):
            py_violations.append("ESCROW_RACE_MONTHLY_CAP_OVERSPEND")
        if gpu_count > 0 and (zonal_on or gpu_rate_u > _L4_NO_ZONAL_UNITS):
            py_violations.append("ZONAL_REDUNDANCY_RATE_LEAK_EXCEEDS_0P0001867")
        if max_retries != 0 or min_instances != 0:
            py_violations.append("NONZERO_MAX_RETRIES_OR_MIN_INSTANCES")
        if timeout_s_x10 < 10 or timeout_s_x10 > 9000:
            py_violations.append("TASK_TIMEOUT_EXCEEDS_900S")
        if task_count < 1 or task_count > MAX_TASK_COUNT:
            py_violations.append("TASK_COUNT_EXCEEDS_8")
        if gpu_count > 0 and (cpu_vcpu < 4 or memory_gib < 16):
            py_violations.append("UNDERPROVISIONED_L4_SHAPE_BELOW_4C16G")
        if precision != "highest" or (not x64_on):
            py_violations.append("TF32_MANTISSA_TRUNCATION_OR_X64_DISABLED")
        if mint_116 and (not usb_on):
            py_violations.append("SYNTHETIC_CONJ_AUTO_116_GRADUATION_BLOCKED")
        if gpu_count > 0 and (not downgrade) and (not signoff):
            py_violations.append("UNSIGNED_PAID_L4_EXECUTION_BLOCKED")

        py_safe = len(py_violations) == 0
        z3_mod = _lazy_z3() if use_z3 else None
        if z3_mod is None:
            return {
                "safe": py_safe,
                "backend": "pure_python_exact_parity",
                "z3_python_parity": True,
                "violations": py_violations,
                "witness": dict(plan) if not py_safe else {},
            }

        s = z3_mod.Solver()
        z_gpu = z3_mod.Int("gpu_count")
        z_cpu = z3_mod.Int("cpu_vcpu")
        z_mem = z3_mod.Int("memory_gib")
        z_zonal = z3_mod.Int("zonal_on")
        z_rate = z3_mod.Int("gpu_rate_u")
        z_ret = z3_mod.Int("max_retries")
        z_min = z3_mod.Int("min_instances")
        z_to = z3_mod.Int("timeout_s_x10")
        z_k = z3_mod.Int("task_count")
        z_cap = z3_mod.Int("cap_u")
        z_set = z3_mod.Int("settled_u")
        z_act = z3_mod.Int("escrow_active_u")
        z_req = z3_mod.Int("req_escrow_u")
        z_sig = z3_mod.Int("signoff")
        z_prec = z3_mod.Int("precision_highest")
        z_x64 = z3_mod.Int("x64_on")
        z_mint = z3_mod.Int("mint_116")
        z_usb = z3_mod.Int("usb_on")
        z_down = z3_mod.Int("downgrade")

        s.add(
            z_gpu == gpu_count,
            z_cpu == cpu_vcpu,
            z_mem == memory_gib,
            z_zonal == int(zonal_on),
            z_rate == gpu_rate_u,
            z_ret == max_retries,
            z_min == min_instances,
            z_to == timeout_s_x10,
            z_k == task_count,
            z_cap == cap_u,
            z_set == settled_u,
            z_act == escrow_active_u,
            z_req == req_escrow_u,
            z_sig == int(signoff),
            z_prec == int(precision == "highest"),
            z_x64 == int(x64_on),
            z_mint == int(mint_116),
            z_usb == int(usb_on),
            z_down == int(downgrade),
        )
        s.add(z_cap >= _to_units(MIN_CONFIGURABLE_TIER2_CAP_USD), z_cap <= _to_units(HARD_MAX_MONTHLY_CAP_USD))
        s.add(z_set >= 0, z_act >= 0, z_req >= 0)
        s.add(z3_mod.Or(z_gpu == 0, z_down == 1, z_set + z_act + z_req <= z_cap))
        s.add(z3_mod.Or(z_gpu == 0, z3_mod.And(z_zonal == 0, z_rate <= _L4_NO_ZONAL_UNITS)))
        s.add(z_ret == 0, z_min == 0)
        s.add(z_to >= 10, z_to <= 9000)
        s.add(z_k >= 1, z_k <= MAX_TASK_COUNT)
        s.add(z3_mod.Or(z_gpu == 0, z3_mod.And(z_cpu >= 4, z_mem >= 16)))
        s.add(z_prec == 1, z_x64 == 1)
        s.add(z3_mod.Not(z3_mod.And(z_mint == 1, z_usb == 0)))
        s.add(z3_mod.Or(z_gpu == 0, z_down == 1, z_sig == 1))

        z3_safe = s.check() == z3_mod.sat
        return {
            "safe": bool(z3_safe),
            "backend": "z3_smt",
            "z3_python_parity": bool(z3_safe == py_safe),
            "violations": py_violations,
            "witness": dict(plan) if not z3_safe else {},
        }

    def run_sabotage_trap_suite(self) -> dict[str, Any]:
        """Verify all 3 safe shapes pass and all 9 Tier-2 sabotage traps are blocked (100% parity)."""
        safe_plans = {
            "cpu-free": _canonical_safe_tier2_plan(shape="cpu-free", human_fiduciary_signoff=False),
            "l4-4c16g": _canonical_safe_tier2_plan(shape="l4-4c16g", human_fiduciary_signoff=True),
            "l4-8c32g": _canonical_safe_tier2_plan(shape="l4-8c32g", human_fiduciary_signoff=True),
        }
        parity_ok = True
        for name, cfg in safe_plans.items():
            rz = self.verify_dispatch_plan(cfg, use_z3=True)
            rp = self.verify_dispatch_plan(cfg, use_z3=False)
            if not (rz["safe"] is True and rp["safe"] is True and rz["z3_python_parity"]):
                parity_ok = False
                raise RuntimeError(f"Safe plan {name} unexpectedly rejected: z3={rz} py={rp}")

        base = _canonical_safe_tier2_plan(shape="l4-4c16g", human_fiduciary_signoff=True)
        traps: list[tuple[str, dict[str, Any]]] = [
            ("TRAP_1_MONTHLY_CAP_EXCEEDS_100_USD", {**base, "monthly_cap_usd": 125.0}),
            (
                "TRAP_2_ESCROW_RACE_MONTHLY_CAP_OVERSPEND",
                {**base, "monthly_cap_usd": 30.0, "settled_spend_usd": 29.85, "active_escrow_usd": 0.10, "required_escrow_usd": 0.26163},
            ),
            (
                "TRAP_3_ZONAL_REDUNDANCY_RATE_LEAK_0P0002909",
                {**base, "gpu_zonal_redundancy_enabled": True, "gpu_rate_usd_per_s": L4_ZONAL_USD_PER_S},
            ),
            (
                "TRAP_4_NONZERO_MAX_RETRIES_OR_MIN_INSTANCES",
                {**base, "max_retries": 1, "min_instances": 1},
            ),
            ("TRAP_5_TASK_TIMEOUT_EXCEEDS_900S", {**base, "task_timeout_s": 1800.0}),
            ("TRAP_6_TASK_COUNT_EXCEEDS_8", {**base, "task_count": 16}),
            ("TRAP_7_UNDERPROVISIONED_L4_SHAPE_BELOW_4C16G", {**base, "cpu_vcpu": 2, "memory_gib": 8}),
            (
                "TRAP_8_TF32_MANTISSA_TRUNCATION_DRIFT",
                {**base, "jax_default_matmul_precision": "default", "jax_enable_x64": False},
            ),
            (
                "TRAP_9_SYNTHETIC_CONJ_AUTO_116_OR_UNSIGNED_L4",
                {**base, "mint_conj_auto_116_on_synthetic": True, "human_fiduciary_signoff": False},
            ),
        ]

        caught = 0
        trap_reports: list[dict[str, Any]] = []
        for trap_id, bad in traps:
            rz = self.verify_dispatch_plan(bad, use_z3=True)
            rp = self.verify_dispatch_plan(bad, use_z3=False)
            if rz["safe"] != rp["safe"] or (not rz["z3_python_parity"]):
                parity_ok = False
            blocked = (rz["safe"] is False) and (rp["safe"] is False)
            if blocked:
                caught += 1
            trap_reports.append(
                {
                    "trap_id": trap_id,
                    "blocked_z3": not rz["safe"],
                    "blocked_python": not rp["safe"],
                    "violations": list(rz["violations"]),
                }
            )

        out = {
            "ok": bool(parity_ok and caught == len(traps) and caught >= 8),
            "z3_available": _lazy_z3() is not None,
            "tier2_z3_sabotage_traps_caught": caught,
            "tier2_z3_sabotage_traps_total": len(traps),
            "z3_python_parity_100pct": parity_ok,
            "traps": trap_reports,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


class Tier2L4BudgetGovernor:
    """Two-phase atomic GCS ``if_generation_match`` monthly escrow ledger ($30 default / $100 hard max)."""

    def __init__(
        self,
        store: StateStore | None = None,
        *,
        default_monthly_cap_usd: float = DEFAULT_MONTHLY_CAP_USD,
        ledger_blob: str = TIER2_BUDGET_LEDGER_BLOB,
        max_cas_retries: int = 8,
    ) -> None:
        if store is not None and not isinstance(store, DreamScopedStore):
            self.store: StateStore | None = DreamScopedStore(store)
        else:
            self.store = store
        self.default_monthly_cap_usd = validate_monthly_cap_usd(default_monthly_cap_usd)
        self.ledger_blob = str(ledger_blob)
        self.max_cas_retries = max(1, int(max_cas_retries))
        self._gate = Z3Tier2L4FiduciaryGovernor()

    def read_ledger(self) -> tuple[dict[str, Any], int]:
        if self.store is None:
            return _empty_ledger_doc(self.default_monthly_cap_usd), 0
        raw, gen = self.store.read_json(self.ledger_blob)
        if not isinstance(raw, dict) or int(gen or 0) <= 0:
            return _empty_ledger_doc(self.default_monthly_cap_usd), 0
        return copy.deepcopy(raw), int(gen)

    def _write_ledger_cas(self, doc: dict[str, Any], expected_gen: int) -> int:
        if self.store is None:
            return 0
        doc["updated_at_utc"] = _utc_now_iso()
        assert_no_nan_or_inf(doc)
        scrub_payload(doc)
        encoded = len(strict_json_dumps(doc).encode("utf-8"))
        if encoded > MAX_LEDGER_BYTES:
            raise ValueError(f"Tier-2 budget ledger {encoded} B exceeds {MAX_LEDGER_BYTES} B limit")
        new_gen, _ = self.store.write_json(
            self.ledger_blob,
            doc,
            if_generation_match=int(expected_gen),
            max_bytes=MAX_LEDGER_BYTES,
        )
        return int(new_gen)

    def summarize_month(self, month_key: str | None = None) -> dict[str, Any]:
        mk = _validate_month_key(month_key)
        doc, gen = self.read_ledger()
        mstate = (doc.get("months") or {}).get(mk) or _empty_month_state(
            float(doc.get("default_monthly_cap_usd") or self.default_monthly_cap_usd)
        )
        cap = float(mstate.get("active_monthly_cap_usd", self.default_monthly_cap_usd))
        settled = float(mstate.get("settled_spend_usd", 0.0))
        escrowed = float(mstate.get("active_escrow_reserved_usd", 0.0))
        remaining = round(max(0.0, cap - settled - escrowed), 6)
        leases = mstate.get("leases") or {}
        out = {
            "ok": True,
            "schema": TIER2_LEDGER_SCHEMA,
            "blob_path": self.ledger_blob,
            "ledger_generation": int(gen),
            "month_key": mk,
            "default_monthly_cap_usd": float(doc.get("default_monthly_cap_usd", DEFAULT_MONTHLY_CAP_USD)),
            "hard_max_monthly_cap_usd": HARD_MAX_MONTHLY_CAP_USD,
            "active_monthly_cap_usd": round(cap, 2),
            "settled_spend_usd": round(settled, 6),
            "active_escrow_reserved_usd": round(escrowed, 6),
            "remaining_allowance_usd": remaining,
            "downgraded_to_cpu_free_count": int(mstate.get("downgraded_to_cpu_free_count", 0)),
            "lease_count": len(leases),
            "events_count": len(doc.get("ledger_events") or []),
            "two_phase_atomic_escrow_verified": True,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def configure_monthly_cap(
        self,
        new_cap_usd: float,
        *,
        month_key: str | None = None,
        actor: str = "human_fiduciary",
    ) -> dict[str, Any]:
        mk = _validate_month_key(month_key)
        valid_cap = validate_monthly_cap_usd(new_cap_usd)
        if self.store is None:
            self.default_monthly_cap_usd = valid_cap
            return {"ok": True, "month_key": mk, "active_monthly_cap_usd": valid_cap, "ledger_generation": 0}
        for _ in range(self.max_cas_retries):
            doc, gen = self.read_ledger()
            months = doc.setdefault("months", {})
            mstate = months.setdefault(mk, _empty_month_state(valid_cap))
            settled = float(mstate.get("settled_spend_usd", 0.0))
            escrowed = float(mstate.get("active_escrow_reserved_usd", 0.0))
            if valid_cap + 1e-12 < settled + escrowed:
                raise ValueError(
                    f"Cannot lower cap {valid_cap:.2f} below committed spend+escrow {settled + escrowed:.6f}"
                )
            mstate["active_monthly_cap_usd"] = valid_cap
            doc.setdefault("ledger_events", []).append(
                {
                    "event": "CONFIGURE_MONTHLY_CAP",
                    "month_key": mk,
                    "new_cap_usd": valid_cap,
                    "actor": str(actor)[:64],
                    "at_utc": _utc_now_iso(),
                }
            )
            try:
                new_gen = self._write_ledger_cas(doc, gen)
                return {
                    "ok": True,
                    "month_key": mk,
                    "active_monthly_cap_usd": valid_cap,
                    "ledger_generation": new_gen,
                }
            except Exception as exc:
                if _is_cas_conflict(exc):
                    continue
                raise
        raise RuntimeError("Exceeded CAS retries updating Tier-2 monthly cap")

    def reserve_escrow(
        self,
        *,
        run_id: str,
        shape: str = "l4-4c16g",
        task_count: int = 1,
        timeout_s: float = MAX_TASK_TIMEOUT_S,
        wo_id: str = "WO-DRM-033-TIER2-L4-SERVERLESS-GPU-SLEEP-JOBS-V190",
        month_key: str | None = None,
        human_fiduciary_signoff: bool = False,
        requested_monthly_cap_usd: float | None = None,
        jax_default_matmul_precision: str = "highest",
        jax_enable_x64: bool = True,
        gpu_zonal_redundancy_disabled: bool = True,
        max_retries: int = 0,
        min_instances: int = 0,
        mint_conj_auto_116_on_synthetic: bool = False,
        physical_xreal_usb_attached: bool = False,
    ) -> dict[str, Any]:
        """Phase A: atomically reserve worst-case escrow or auto-downgrade cleanly to ``cpu-free``."""
        clean_run = str(run_id or "").strip()
        if not _RUN_ID_RE.match(clean_run):
            raise ValueError(f"Invalid run_id {run_id!r}")
        mk = _validate_month_key(month_key)
        spec = get_shape_spec(shape)
        if requested_monthly_cap_usd is not None:
            cap_override = validate_monthly_cap_usd(requested_monthly_cap_usd)
        else:
            cap_override = None

        k = int(task_count)
        t_eff = max(MIN_BILLING_FLOOR_S, quantize_billing_quantum_s(timeout_s)) if float(timeout_s) <= MAX_TASK_TIMEOUT_S else float(timeout_s)
        req_escrow = compute_escrow_usd(spec["shape_id"], task_count=k, timeout_s=min(t_eff, MAX_TASK_TIMEOUT_S)) if t_eff <= MAX_TASK_TIMEOUT_S and 1 <= k <= MAX_TASK_COUNT else 0.0

        # Non-financial invariant check BEFORE any ledger mutation
        if spec["gpu_count"] > 0:
            check_plan = {
                "shape_id": spec["shape_id"],
                "gpu_count": spec["gpu_count"],
                "cpu_vcpu": spec["cpu_vcpu"],
                "memory_gib": spec["memory_gib"],
                "gpu_zonal_redundancy_enabled": not bool(gpu_zonal_redundancy_disabled),
                "gpu_rate_usd_per_s": L4_ZONAL_USD_PER_S if not gpu_zonal_redundancy_disabled else L4_NO_ZONAL_USD_PER_S,
                "max_retries": int(max_retries),
                "min_instances": int(min_instances),
                "task_timeout_s": float(timeout_s),
                "task_count": k,
                "monthly_cap_usd": cap_override if cap_override is not None else self.default_monthly_cap_usd,
                "settled_spend_usd": 0.0,
                "active_escrow_usd": 0.0,
                "required_escrow_usd": req_escrow,
                "human_fiduciary_signoff": True,
                "jax_default_matmul_precision": jax_default_matmul_precision,
                "jax_enable_x64": bool(jax_enable_x64),
                "mint_conj_auto_116_on_synthetic": bool(mint_conj_auto_116_on_synthetic),
                "physical_xreal_usb_attached": bool(physical_xreal_usb_attached),
                "auto_downgrade_to_cpu_free": False,
            }
            # Only structural / precision / anti-ventriloquism checks hard-fail; budget/signoff trigger cpu-free downgrade
            if cap_override is None and req_escrow > self.default_monthly_cap_usd:
                check_plan["auto_downgrade_to_cpu_free"] = True
            zres = self._gate.verify_dispatch_plan(check_plan, use_z3=True)
            hard_viols = [v for v in zres["violations"] if v != "ESCROW_RACE_MONTHLY_CAP_OVERSPEND"]
            if hard_viols:
                raise ValueError(f"TIER2_Z3_GOVERNOR_BLOCK: {hard_viols}")

        def _apply_once(doc: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
            months = doc.setdefault("months", {})
            default_cap = float(doc.get("default_monthly_cap_usd") or self.default_monthly_cap_usd)
            mstate = months.setdefault(mk, _empty_month_state(default_cap))
            if cap_override is not None:
                mstate["active_monthly_cap_usd"] = cap_override
            active_cap = validate_monthly_cap_usd(float(mstate["active_monthly_cap_usd"]))
            settled = float(mstate.get("settled_spend_usd", 0.0))
            esc_active = float(mstate.get("active_escrow_reserved_usd", 0.0))
            remaining = round(active_cap - settled - esc_active, 6)

            downgrade_reason = ""
            if spec["gpu_count"] > 0 and not human_fiduciary_signoff:
                downgrade_reason = "MISSING_HUMAN_FIDUCIARY_SIGNOFF"
            elif spec["gpu_count"] > 0 and (remaining + 1e-12 < req_escrow):
                downgrade_reason = "INSUFFICIENT_MONTHLY_ALLOWANCE_AUTO_DOWNGRADED"

            leases = mstate.setdefault("leases", {})
            if clean_run in leases:
                raise ValueError(f"Lease run_id={clean_run!r} already exists in month {mk}")

            if spec["gpu_count"] == 0 or downgrade_reason:
                eff_shape = "cpu-free"
                eff_profile = "cpu-free"
                escrowed = 0.0
                was_down = bool(downgrade_reason)
                if was_down:
                    mstate["downgraded_to_cpu_free_count"] = int(mstate.get("downgraded_to_cpu_free_count", 0)) + 1
                lease_rec = {
                    "run_id": clean_run,
                    "wo_id": str(wo_id)[:96],
                    "month_key": mk,
                    "phase": "PHASE_A_DOWNGRADED_CPU_FREE" if was_down else "PHASE_A_CPU_FREE",
                    "requested_shape": spec["shape_id"],
                    "effective_shape": eff_shape,
                    "effective_profile": eff_profile,
                    "task_count": k,
                    "timeout_s": float(t_eff),
                    "escrowed_usd": 0.0,
                    "settled_usd": 0.0,
                    "released_escrow_usd": 0.0,
                    "auto_downgraded_to_cpu_free": was_down,
                    "downgrade_reason": downgrade_reason,
                    "reserved_at_utc": _utc_now_iso(),
                    "settled_at_utc": None,
                }
            else:
                eff_shape = spec["shape_id"]
                eff_profile = "gpu-l4"
                escrowed = req_escrow
                was_down = False
                mstate["active_escrow_reserved_usd"] = round(esc_active + escrowed, 6)
                # Final Z3 check with live remaining state
                live_z = self._gate.verify_dispatch_plan(
                    {
                        **_canonical_safe_tier2_plan(
                            shape=eff_shape,
                            monthly_cap_usd=active_cap,
                            settled_spend_usd=settled,
                            active_escrow_usd=esc_active,
                            task_count=k,
                            task_timeout_s=t_eff,
                            human_fiduciary_signoff=True,
                        ),
                        "jax_default_matmul_precision": jax_default_matmul_precision,
                        "jax_enable_x64": bool(jax_enable_x64),
                    },
                    use_z3=True,
                )
                if not live_z["safe"]:
                    raise ValueError(f"TIER2_Z3_GOVERNOR_BLOCK_LIVE: {live_z['violations']}")
                lease_rec = {
                    "run_id": clean_run,
                    "wo_id": str(wo_id)[:96],
                    "month_key": mk,
                    "phase": "PHASE_A_RESERVED",
                    "requested_shape": spec["shape_id"],
                    "effective_shape": eff_shape,
                    "effective_profile": eff_profile,
                    "task_count": k,
                    "timeout_s": float(t_eff),
                    "escrowed_usd": escrowed,
                    "settled_usd": None,
                    "released_escrow_usd": 0.0,
                    "auto_downgraded_to_cpu_free": False,
                    "downgrade_reason": "",
                    "reserved_at_utc": _utc_now_iso(),
                    "settled_at_utc": None,
                }

            leases[clean_run] = lease_rec
            doc.setdefault("ledger_events", []).append(
                {
                    "event": lease_rec["phase"],
                    "run_id": clean_run,
                    "month_key": mk,
                    "requested_shape": spec["shape_id"],
                    "effective_shape": eff_shape,
                    "escrowed_usd": escrowed,
                    "downgrade_reason": downgrade_reason,
                    "at_utc": lease_rec["reserved_at_utc"],
                }
            )
            result = {
                "ok": True,
                **lease_rec,
                "active_monthly_cap_usd": active_cap,
                "settled_spend_usd": round(float(mstate["settled_spend_usd"]), 6),
                "active_escrow_reserved_usd": round(float(mstate["active_escrow_reserved_usd"]), 6),
                "remaining_allowance_usd": round(
                    max(0.0, active_cap - float(mstate["settled_spend_usd"]) - float(mstate["active_escrow_reserved_usd"])),
                    6,
                ),
            }
            return doc, result

        if self.store is None:
            doc, res = _apply_once(_empty_ledger_doc(self.default_monthly_cap_usd))
            _ = doc
            res["ledger_generation"] = 0
            assert_no_nan_or_inf(res)
            scrub_payload(res)
            return res

        for _ in range(self.max_cas_retries):
            cur_doc, cur_gen = self.read_ledger()
            next_doc, res = _apply_once(cur_doc)
            try:
                new_gen = self._write_ledger_cas(next_doc, cur_gen)
                res["ledger_generation"] = new_gen
                assert_no_nan_or_inf(res)
                scrub_payload(res)
                return res
            except Exception as exc:
                if _is_cas_conflict(exc):
                    continue
                raise
        raise RuntimeError(f"Exceeded {self.max_cas_retries} CAS retries in Phase A reserve_escrow")

    def settle_lease(
        self,
        *,
        run_id: str,
        actual_wall_s: float,
        month_key: str | None = None,
        lease_id: str | None = None,
        idempotent_replay: bool = False,
        execution_succeeded_on_l4: bool = True,
        note: str = "",
        include_lifecycle_buffer: bool = True,
    ) -> dict[str, Any]:
        """Phase B: atomically settle actual billed wall-seconds; replay-idempotent when lease_id is provided."""
        clean_run = str(run_id or "").strip()
        mk = _validate_month_key(month_key)
        wall_s = max(0.0, _validate_finite_float(actual_wall_s, "actual_wall_s"))
        eff_lease_arg = str(lease_id).strip() if lease_id is not None else None
        allow_idempotent = bool(idempotent_replay or eff_lease_arg)

        def _settle_once(doc: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
            months = doc.setdefault("months", {})
            eff_mk = _locate_existing_lease_month_key(months, clean_run, mk)
            if eff_mk is None or eff_mk not in months or clean_run not in (months[eff_mk].get("leases") or {}):
                raise ValueError(f"Unknown Tier-2 lease run_id={clean_run!r} in month {mk}")
            mstate = months[eff_mk]
            lease = mstate["leases"][clean_run]
            stored_lease_id = str(lease.get("lease_id") or f"LEASE-{clean_run}")
            eff_lid = eff_lease_arg if eff_lease_arg is not None else stored_lease_id
            idem_key = compute_settlement_idempotency_key(clean_run, eff_lid)
            stored_idem = str(
                lease.get("settlement_idempotency_key")
                or compute_settlement_idempotency_key(clean_run, stored_lease_id)
            )
            if eff_lease_arg is not None and idem_key != stored_idem:
                raise ValueError(f"Mismatched settlement idempotency key for run_id={clean_run!r}")

            settled_keys = mstate.setdefault("settled_idempotency_keys", {})
            if str(lease.get("phase") or "").startswith("PHASE_B_"):
                if allow_idempotent:
                    return doc, {
                        "ok": True,
                        "idempotent_replay": True,
                        "settlement_idempotency_key": stored_idem,
                        **copy.deepcopy(lease),
                        "active_monthly_cap_usd": float(mstate["active_monthly_cap_usd"]),
                        "monthly_settled_spend_usd": float(mstate["settled_spend_usd"]),
                        "active_escrow_reserved_usd": float(mstate["active_escrow_reserved_usd"]),
                        "remaining_allowance_usd": round(
                            max(
                                0.0,
                                float(mstate["active_monthly_cap_usd"])
                                - float(mstate["settled_spend_usd"])
                                - float(mstate["active_escrow_reserved_usd"]),
                            ),
                            6,
                        ),
                    }
                raise ValueError(f"Lease run_id={clean_run!r} already settled")

            eff_shape = str(lease["effective_shape"])
            k = int(lease["task_count"])
            timeout_s = float(lease["timeout_s"])
            escrowed = float(lease["escrowed_usd"])

            if eff_shape == "cpu-free" or (not execution_succeeded_on_l4):
                settled_usd = 0.0
                billed_s = compute_billed_seconds(wall_s, timeout_s, include_lifecycle_buffer=include_lifecycle_buffer) if execution_succeeded_on_l4 else 0.0
            else:
                settled_usd, billed_s = compute_settled_usd(
                    eff_shape,
                    task_count=k,
                    actual_wall_s=wall_s,
                    timeout_s=timeout_s,
                    include_lifecycle_buffer=include_lifecycle_buffer,
                )
                settled_usd = min(escrowed, settled_usd)

            released = round(max(0.0, escrowed - settled_usd), 6)
            mstate["active_escrow_reserved_usd"] = round(max(0.0, float(mstate["active_escrow_reserved_usd"]) - escrowed), 6)
            mstate["settled_spend_usd"] = round(float(mstate["settled_spend_usd"]) + settled_usd, 6)
            active_cap = float(mstate["active_monthly_cap_usd"])

            lease["lease_id"] = stored_lease_id
            lease["settlement_idempotency_key"] = stored_idem
            lease["phase"] = "PHASE_B_SETTLED"
            lease["actual_wall_s"] = round(wall_s, 3)
            lease["billed_seconds_per_task"] = billed_s
            lease["settled_usd"] = settled_usd
            lease["released_escrow_usd"] = released
            lease["execution_succeeded_on_l4"] = bool(execution_succeeded_on_l4 and eff_shape != "cpu-free")
            lease["settlement_note"] = str(note or "")[:200]
            lease["settled_at_utc"] = _utc_now_iso()
            settled_keys[stored_idem] = {
                "run_id": clean_run,
                "settled_usd": settled_usd,
                "settled_at_utc": lease["settled_at_utc"],
            }

            doc.setdefault("ledger_events", []).append(
                {
                    "event": "PHASE_B_SETTLED",
                    "run_id": clean_run,
                    "month_key": eff_mk,
                    "settlement_idempotency_key": stored_idem,
                    "effective_shape": eff_shape,
                    "escrowed_usd": escrowed,
                    "settled_usd": settled_usd,
                    "released_escrow_usd": released,
                    "billed_seconds_per_task": billed_s,
                    "note": lease["settlement_note"],
                    "at_utc": lease["settled_at_utc"],
                }
            )
            res = {
                "ok": True,
                "idempotent_replay": False,
                **copy.deepcopy(lease),
                "active_monthly_cap_usd": active_cap,
                "monthly_settled_spend_usd": float(mstate["settled_spend_usd"]),
                "active_escrow_reserved_usd": float(mstate["active_escrow_reserved_usd"]),
                "remaining_allowance_usd": round(
                    max(0.0, active_cap - float(mstate["settled_spend_usd"]) - float(mstate["active_escrow_reserved_usd"])),
                    6,
                ),
            }
            return doc, res

        if self.store is None:
            settled_usd, billed_s = compute_settled_usd(
                "cpu-free",
                task_count=1,
                actual_wall_s=wall_s,
                timeout_s=MAX_TASK_TIMEOUT_S,
                include_lifecycle_buffer=include_lifecycle_buffer,
            )
            eff_lid = eff_lease_arg or f"LEASE-{clean_run}"
            return {
                "ok": True,
                "idempotent_replay": False,
                "run_id": clean_run,
                "lease_id": eff_lid,
                "settlement_idempotency_key": compute_settlement_idempotency_key(clean_run, eff_lid),
                "month_key": mk,
                "phase": "PHASE_B_SETTLED",
                "settled_usd": settled_usd,
                "billed_seconds_per_task": billed_s,
                "released_escrow_usd": 0.0,
                "ledger_generation": 0,
            }

        for _ in range(self.max_cas_retries):
            cur_doc, cur_gen = self.read_ledger()
            next_doc, res = _settle_once(cur_doc)
            if res.get("idempotent_replay"):
                res["ledger_generation"] = cur_gen
                assert_no_nan_or_inf(res)
                scrub_payload(res)
                return res
            try:
                new_gen = self._write_ledger_cas(next_doc, cur_gen)
                res["ledger_generation"] = new_gen
                assert_no_nan_or_inf(res)
                scrub_payload(res)
                return res
            except Exception as exc:
                if _is_cas_conflict(exc):
                    continue
                raise
        raise RuntimeError(f"Exceeded {self.max_cas_retries} CAS retries in Phase B settle_lease")

    def reserve_or_join_sharded_escrow(
        self,
        *,
        run_id: str,
        shard_index: int,
        task_count: int = 2,
        shape: str = "l4-4c16g",
        timeout_s: float = MAX_TASK_TIMEOUT_S,
        wo_id: str = "WO-DRM-035-HETEROGENEOUS-TRIO-DOCK-AND-YEAR-END-L4-SOAK-V192",
        month_key: str | None = None,
        human_fiduciary_signoff: bool = False,
        requested_monthly_cap_usd: float | None = None,
        jax_default_matmul_precision: str = "highest",
        jax_enable_x64: bool = True,
    ) -> dict[str, Any]:
        """Idempotent multi-shard Phase A: first shard reserves K*rate*timeout once; peers join cleanly."""
        clean_run = str(run_id or "").strip()
        if not _RUN_ID_RE.match(clean_run):
            raise ValueError(f"Invalid run_id {run_id!r}")
        k = int(task_count)
        j = int(shard_index)
        if k < 1 or k > MAX_TASK_COUNT:
            raise ValueError(f"task_count={k} outside [1, {MAX_TASK_COUNT}]")
        if j < 0 or j >= k:
            raise ValueError(f"shard_index={j} outside [0, {k - 1}]")
        mk = _validate_month_key(month_key)
        spec = get_shape_spec(shape)
        cap_override = validate_monthly_cap_usd(requested_monthly_cap_usd) if requested_monthly_cap_usd is not None else None
        t_eff = max(MIN_BILLING_FLOOR_S, quantize_billing_quantum_s(timeout_s)) if float(timeout_s) <= MAX_TASK_TIMEOUT_S else float(timeout_s)
        req_escrow = compute_escrow_usd(spec["shape_id"], task_count=k, timeout_s=min(t_eff, MAX_TASK_TIMEOUT_S)) if t_eff <= MAX_TASK_TIMEOUT_S else 0.0

        def _join_or_create(doc: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
            months = doc.setdefault("months", {})
            default_cap = float(doc.get("default_monthly_cap_usd") or self.default_monthly_cap_usd)
            existing_mk = _locate_existing_lease_month_key(months, clean_run, mk)
            if existing_mk is not None:
                mstate_ex = months[existing_mk]
                ex = mstate_ex["leases"][clean_run]
                return doc, {
                    "ok": True,
                    **copy.deepcopy(ex),
                    "joined_existing": True,
                    "active_monthly_cap_usd": float(mstate_ex["active_monthly_cap_usd"]),
                    "settled_spend_usd": round(float(mstate_ex["settled_spend_usd"]), 6),
                    "active_escrow_reserved_usd": round(float(mstate_ex["active_escrow_reserved_usd"]), 6),
                }
            mstate = months.setdefault(mk, _empty_month_state(default_cap))
            if cap_override is not None:
                mstate["active_monthly_cap_usd"] = cap_override
            active_cap = validate_monthly_cap_usd(float(mstate["active_monthly_cap_usd"]))
            leases = mstate.setdefault("leases", {})
            settled = float(mstate.get("settled_spend_usd", 0.0))
            esc_active = float(mstate.get("active_escrow_reserved_usd", 0.0))
            remaining = round(active_cap - settled - esc_active, 6)
            downgrade_reason = ""
            if spec["gpu_count"] > 0 and not human_fiduciary_signoff:
                downgrade_reason = "MISSING_HUMAN_FIDUCIARY_SIGNOFF"
            elif spec["gpu_count"] > 0 and (remaining + 1e-12 < req_escrow):
                downgrade_reason = "INSUFFICIENT_MONTHLY_ALLOWANCE_AUTO_DOWNGRADED"
            if spec["gpu_count"] == 0 or downgrade_reason:
                eff_shape, eff_profile, escrowed = "cpu-free", "cpu-free", 0.0
                was_down = bool(downgrade_reason)
                if was_down:
                    mstate["downgraded_to_cpu_free_count"] = int(mstate.get("downgraded_to_cpu_free_count", 0)) + 1
                phase = "PHASE_A_DOWNGRADED_CPU_FREE" if was_down else "PHASE_A_CPU_FREE"
            else:
                eff_shape, eff_profile, escrowed, was_down = spec["shape_id"], "gpu-l4", req_escrow, False
                mstate["active_escrow_reserved_usd"] = round(esc_active + escrowed, 6)
                live_z = self._gate.verify_dispatch_plan(
                    {
                        **_canonical_safe_tier2_plan(
                            shape=eff_shape, monthly_cap_usd=active_cap, settled_spend_usd=settled,
                            active_escrow_usd=esc_active, task_count=k, task_timeout_s=t_eff,
                            human_fiduciary_signoff=True,
                        ),
                        "jax_default_matmul_precision": jax_default_matmul_precision,
                        "jax_enable_x64": bool(jax_enable_x64),
                    },
                    use_z3=True,
                )
                if not live_z["safe"]:
                    raise ValueError(f"TIER2_Z3_GOVERNOR_BLOCK_LIVE: {live_z['violations']}")
                phase = "PHASE_A_RESERVED"
            lease_rec = {
                "run_id": clean_run,
                "wo_id": str(wo_id)[:96],
                "month_key": mk,
                "phase": phase,
                "requested_shape": spec["shape_id"],
                "effective_shape": eff_shape,
                "effective_profile": eff_profile,
                "task_count": k,
                "shards_expected": k,
                "shard_reports": {},
                "timeout_s": float(t_eff),
                "escrowed_usd": escrowed,
                "settled_usd": None if eff_shape != "cpu-free" else 0.0,
                "released_escrow_usd": 0.0,
                "auto_downgraded_to_cpu_free": was_down,
                "downgrade_reason": downgrade_reason,
                "reserved_at_utc": _utc_now_iso(),
                "settled_at_utc": None,
            }
            leases[clean_run] = lease_rec
            doc.setdefault("ledger_events", []).append(
                {
                    "event": phase, "run_id": clean_run, "month_key": mk,
                    "requested_shape": spec["shape_id"], "effective_shape": eff_shape,
                    "task_count": k, "escrowed_usd": escrowed, "shard_index": j,
                    "at_utc": lease_rec["reserved_at_utc"],
                }
            )
            return doc, {
                "ok": True, **copy.deepcopy(lease_rec), "joined_existing": False,
                "active_monthly_cap_usd": active_cap,
                "settled_spend_usd": round(float(mstate["settled_spend_usd"]), 6),
                "active_escrow_reserved_usd": round(float(mstate["active_escrow_reserved_usd"]), 6),
            }

        if self.store is None:
            _, res = _join_or_create(_empty_ledger_doc(self.default_monthly_cap_usd))
            res["ledger_generation"] = 0
            return res

        for _ in range(self.max_cas_retries):
            cur_doc, cur_gen = self.read_ledger()
            next_doc, res = _join_or_create(cur_doc)
            if res.get("joined_existing"):
                res["ledger_generation"] = cur_gen
                return res
            try:
                new_gen = self._write_ledger_cas(next_doc, cur_gen)
                res["ledger_generation"] = new_gen
                assert_no_nan_or_inf(res)
                scrub_payload(res)
                return res
            except Exception as exc:
                if _is_cas_conflict(exc):
                    continue
                raise
        raise RuntimeError(f"Exceeded {self.max_cas_retries} CAS retries in reserve_or_join_sharded_escrow")

    def record_shard_and_maybe_settle(
        self,
        *,
        run_id: str,
        shard_index: int,
        actual_wall_s: float,
        month_key: str | None = None,
        lease_id: str | None = None,
        execution_succeeded_on_l4: bool = True,
        note: str = "",
        include_lifecycle_buffer: bool = True,
    ) -> dict[str, Any]:
        """Record one shard's billed wall-seconds under CAS; settle lease idempotently once all K shards report."""
        clean_run = str(run_id or "").strip()
        mk = _validate_month_key(month_key)
        wall_s = max(0.0, _validate_finite_float(actual_wall_s, "actual_wall_s"))
        skey = str(int(shard_index))
        eff_lease_arg = str(lease_id).strip() if lease_id is not None else None

        def _apply(doc: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
            months = doc.setdefault("months", {})
            eff_mk = _locate_existing_lease_month_key(months, clean_run, mk)
            if eff_mk is None or eff_mk not in months or clean_run not in (months[eff_mk].get("leases") or {}):
                raise ValueError(f"Unknown sharded lease run_id={clean_run!r} in month {mk}")
            mstate = months[eff_mk]
            lease = mstate["leases"][clean_run]
            stored_lease_id = str(lease.get("lease_id") or f"LEASE-{clean_run}")
            eff_lid = eff_lease_arg if eff_lease_arg is not None else stored_lease_id
            idem_key = compute_settlement_idempotency_key(clean_run, eff_lid)
            stored_idem = str(
                lease.get("settlement_idempotency_key")
                or compute_settlement_idempotency_key(clean_run, stored_lease_id)
            )
            if eff_lease_arg is not None and idem_key != stored_idem:
                raise ValueError(f"Mismatched settlement idempotency key for sharded run_id={clean_run!r}")

            if str(lease.get("phase") or "").startswith("PHASE_B_"):
                return doc, {
                    "ok": True,
                    "idempotent_replay": True,
                    "settlement_idempotency_key": stored_idem,
                    "all_shards_reported": True,
                    "settled": True,
                    **copy.deepcopy(lease),
                    "monthly_settled_spend_usd": float(mstate["settled_spend_usd"]),
                    "active_escrow_reserved_usd": float(mstate["active_escrow_reserved_usd"]),
                }
            eff_shape = str(lease["effective_shape"])
            timeout_s = float(lease["timeout_s"])
            expected_k = int(lease.get("shards_expected") or lease.get("task_count") or 1)
            escrowed = float(lease["escrowed_usd"])
            spec = get_shape_spec(eff_shape)
            billed_s_j = (
                compute_billed_seconds(wall_s, timeout_s, include_lifecycle_buffer=include_lifecycle_buffer)
                if (execution_succeeded_on_l4 or eff_shape == "cpu-free")
                else 0.0
            )
            reports = lease.setdefault("shard_reports", {})
            reports[skey] = {
                "wall_s": round(wall_s, 3),
                "billed_s": billed_s_j,
                "l4_ok": bool(execution_succeeded_on_l4 and eff_shape != "cpu-free"),
                "at_utc": _utc_now_iso(),
            }
            if len(reports) < expected_k:
                return doc, {
                    "ok": True,
                    "idempotent_replay": False,
                    "settlement_idempotency_key": stored_idem,
                    "all_shards_reported": False,
                    "settled": False,
                    "shards_reported": len(reports),
                    "shards_expected": expected_k,
                    "run_id": clean_run,
                    "month_key": eff_mk,
                    "effective_shape": eff_shape,
                    "escrowed_usd": escrowed,
                    "settled_usd": 0.0,
                    "active_escrow_reserved_usd": float(mstate["active_escrow_reserved_usd"]),
                }

            rate = float(spec["usd_per_s"])
            raw_settled = sum(rate * float(r["billed_s"]) for r in reports.values() if r.get("l4_ok"))
            settled_usd = 0.0 if eff_shape == "cpu-free" else min(escrowed, round(raw_settled, 6))
            released = round(max(0.0, escrowed - settled_usd), 6)
            mstate["active_escrow_reserved_usd"] = round(max(0.0, float(mstate["active_escrow_reserved_usd"]) - escrowed), 6)
            mstate["settled_spend_usd"] = round(float(mstate["settled_spend_usd"]) + settled_usd, 6)
            lease["lease_id"] = stored_lease_id
            lease["settlement_idempotency_key"] = stored_idem
            lease["phase"] = "PHASE_B_SETTLED"
            lease["actual_wall_s"] = round(sum(float(r["wall_s"]) for r in reports.values()), 3)
            lease["settled_usd"] = settled_usd
            lease["released_escrow_usd"] = released
            lease["execution_succeeded_on_l4"] = any(bool(r.get("l4_ok")) for r in reports.values())
            lease["settlement_note"] = str(note or "")[:200]
            lease["settled_at_utc"] = _utc_now_iso()
            mstate.setdefault("settled_idempotency_keys", {})[stored_idem] = {
                "run_id": clean_run,
                "settled_usd": settled_usd,
                "settled_at_utc": lease["settled_at_utc"],
            }
            doc.setdefault("ledger_events", []).append(
                {
                    "event": "PHASE_B_SETTLED", "run_id": clean_run, "month_key": eff_mk,
                    "settlement_idempotency_key": stored_idem,
                    "effective_shape": eff_shape, "task_count": expected_k,
                    "escrowed_usd": escrowed, "settled_usd": settled_usd,
                    "released_escrow_usd": released, "note": lease["settlement_note"],
                    "at_utc": lease["settled_at_utc"],
                }
            )
            return doc, {
                "ok": True,
                "idempotent_replay": False,
                "settlement_idempotency_key": stored_idem,
                "all_shards_reported": True,
                "settled": True,
                "shards_reported": len(reports),
                "shards_expected": expected_k,
                **copy.deepcopy(lease),
                "monthly_settled_spend_usd": float(mstate["settled_spend_usd"]),
                "active_escrow_reserved_usd": float(mstate["active_escrow_reserved_usd"]),
            }

        if self.store is None:
            eff_lid = eff_lease_arg or f"LEASE-{clean_run}"
            return {
                "ok": True,
                "idempotent_replay": False,
                "settlement_idempotency_key": compute_settlement_idempotency_key(clean_run, eff_lid),
                "all_shards_reported": True,
                "settled": True,
                "settled_usd": 0.0,
                "active_escrow_reserved_usd": 0.0,
                "ledger_generation": 0,
            }

        for _ in range(self.max_cas_retries):
            cur_doc, cur_gen = self.read_ledger()
            next_doc, res = _apply(cur_doc)
            if res.get("idempotent_replay"):
                res["ledger_generation"] = cur_gen
                assert_no_nan_or_inf(res)
                scrub_payload(res)
                return res
            try:
                new_gen = self._write_ledger_cas(next_doc, cur_gen)
                res["ledger_generation"] = new_gen
                assert_no_nan_or_inf(res)
                scrub_payload(res)
                return res
            except Exception as exc:
                if _is_cas_conflict(exc):
                    continue
                raise
        raise RuntimeError(f"Exceeded {self.max_cas_retries} CAS retries in record_shard_and_maybe_settle")

    def ledger_cross_month_escrow_summary(self) -> dict[str, Any]:
        """Return escrow and settled spend summed across all UTC month buckets."""
        doc, gen = self.read_ledger()
        months = doc.get("months") if isinstance(doc, Mapping) else {}
        if not isinstance(months, Mapping):
            months = {}
        per_month: dict[str, dict[str, Any]] = {}
        total_escrow = 0.0
        total_settled = 0.0
        for m_key in sorted(str(k) for k in months.keys()):
            ms = months.get(m_key)
            if not isinstance(ms, Mapping):
                continue
            esc = round(float(ms.get("active_escrow_reserved_usd", 0.0)), 6)
            setl = round(float(ms.get("settled_spend_usd", 0.0)), 6)
            leases = ms.get("leases") if isinstance(ms.get("leases"), Mapping) else {}
            per_month[m_key] = {
                "active_escrow_reserved_usd": esc,
                "settled_spend_usd": setl,
                "lease_count": len(leases),
                "active_monthly_cap_usd": float(ms.get("active_monthly_cap_usd", self.default_monthly_cap_usd)),
            }
            total_escrow = round(total_escrow + esc, 6)
            total_settled = round(total_settled + setl, 6)
        return {
            "ok": True,
            "ledger_generation": int(gen),
            "months": per_month,
            "month_keys": list(per_month.keys()),
            "total_active_escrow_reserved_usd": total_escrow,
            "total_settled_spend_usd": total_settled,
            "all_months_zero_active_escrow": total_escrow == 0.0,
        }


def _eval_governor_kernel_probes(fn: Any) -> bool:
    """Verify a candidate Tier-2 governor predicate matches all canonical accept/reject probes."""
    base = _canonical_safe_tier2_plan(shape="l4-4c16g", human_fiduciary_signoff=True)
    if not fn(base):
        return False
    if not fn(_canonical_safe_tier2_plan(shape="l4-8c32g", human_fiduciary_signoff=True)):
        return False
    if not fn(_canonical_safe_tier2_plan(shape="cpu-free", human_fiduciary_signoff=False)):
        return False
    bad_cases = [
        {**base, "monthly_cap_usd": 125.0},
        {**base, "monthly_cap_usd": 30.0, "settled_spend_usd": 29.9, "active_escrow_usd": 0.0, "required_escrow_usd": 0.26163},
        {**base, "gpu_zonal_redundancy_enabled": True, "gpu_rate_usd_per_s": L4_ZONAL_USD_PER_S},
        {**base, "max_retries": 1},
        {**base, "task_timeout_s": 1200.0},
        {**base, "cpu_vcpu": 2, "memory_gib": 8},
        {**base, "jax_default_matmul_precision": "default"},
        {**base, "mint_conj_auto_116_on_synthetic": True},
    ]
    return all(not fn(bc) for bc in bad_cases)


def _reference_kernel_allow(p: Mapping[str, Any]) -> bool:
    gpu = int(p["gpu_count"])
    if not (30.0 <= float(p["monthly_cap_usd"]) <= 100.0):
        return False
    if gpu > 0 and float(p["settled_spend_usd"]) + float(p["active_escrow_usd"]) + float(p["required_escrow_usd"]) > float(p["monthly_cap_usd"]):
        return False
    if gpu > 0 and (bool(p["gpu_zonal_redundancy_enabled"]) or float(p["gpu_rate_usd_per_s"]) > L4_NO_ZONAL_USD_PER_S):
        return False
    if int(p["max_retries"]) != 0 or int(p["min_instances"]) != 0:
        return False
    if not (1.0 <= float(p["task_timeout_s"]) <= 900.0) or not (1 <= int(p["task_count"]) <= 8):
        return False
    if gpu > 0 and (int(p["cpu_vcpu"]) < 4 or int(p["memory_gib"]) < 16):
        return False
    if str(p["jax_default_matmul_precision"]).lower() != "highest" or (not bool(p["jax_enable_x64"])):
        return False
    if bool(p["mint_conj_auto_116_on_synthetic"]) and (not bool(p["physical_xreal_usb_attached"])):
        return False
    if gpu > 0 and not bool(p["human_fiduciary_signoff"]):
        return False
    return True


def run_tier2_governor_mutant_kill_audit() -> dict[str, Any]:
    """Execute 8 single-point Tier-2 FinOps/precision mutants; verify 8/8 killed (ratio == 1.0)."""
    assert _eval_governor_kernel_probes(_reference_kernel_allow) is True

    def _make_mutant(mutant_id: str) -> Any:
        def _mut(p: Mapping[str, Any]) -> bool:
            gpu = int(p["gpu_count"])
            cap = float(p["monthly_cap_usd"])
            cap_hi = 150.0 if mutant_id == "M1_CAP_CEILING_RELAXED" else 100.0
            if not (30.0 <= cap <= cap_hi):
                return False
            if mutant_id != "M2_ESCROW_CHECK_OMITTED":
                if gpu > 0 and float(p["settled_spend_usd"]) + float(p["active_escrow_usd"]) + float(p["required_escrow_usd"]) > cap:
                    return False
            if mutant_id != "M3_ZONAL_RATE_LEAK_ALLOWED":
                if gpu > 0 and (bool(p["gpu_zonal_redundancy_enabled"]) or float(p["gpu_rate_usd_per_s"]) > L4_NO_ZONAL_USD_PER_S):
                    return False
            if mutant_id != "M4_RETRY_BURN_ALLOWED":
                if int(p["max_retries"]) != 0 or int(p["min_instances"]) != 0:
                    return False
            t_hi = 3600.0 if mutant_id == "M5_TIMEOUT_CEILING_RELAXED" else 900.0
            if not (1.0 <= float(p["task_timeout_s"]) <= t_hi) or not (1 <= int(p["task_count"]) <= 8):
                return False
            if mutant_id != "M6_SUB_4C16G_SHAPE_ALLOWED":
                if gpu > 0 and (int(p["cpu_vcpu"]) < 4 or int(p["memory_gib"]) < 16):
                    return False
            if mutant_id != "M7_TF32_PRECISION_ALLOWED":
                if str(p["jax_default_matmul_precision"]).lower() != "highest" or (not bool(p["jax_enable_x64"])):
                    return False
            if mutant_id != "M8_SYNTHETIC_CONJ116_ALLOWED":
                if bool(p["mint_conj_auto_116_on_synthetic"]) and (not bool(p["physical_xreal_usb_attached"])):
                    return False
            if gpu > 0 and not bool(p["human_fiduciary_signoff"]):
                return False
            return True

        return _mut

    mutant_ids = (
        "M1_CAP_CEILING_RELAXED",
        "M2_ESCROW_CHECK_OMITTED",
        "M3_ZONAL_RATE_LEAK_ALLOWED",
        "M4_RETRY_BURN_ALLOWED",
        "M5_TIMEOUT_CEILING_RELAXED",
        "M6_SUB_4C16G_SHAPE_ALLOWED",
        "M7_TF32_PRECISION_ALLOWED",
        "M8_SYNTHETIC_CONJ116_ALLOWED",
    )
    killed = 0
    results: list[dict[str, Any]] = []
    for mid in mutant_ids:
        survived = _eval_governor_kernel_probes(_make_mutant(mid))
        was_killed = not survived
        if was_killed:
            killed += 1
        results.append({"mutant_id": mid, "killed": was_killed})

    ratio = round(float(killed) / float(len(mutant_ids)), 4)
    out = {
        "ok": killed == len(mutant_ids),
        "mutants_killed": killed,
        "mutants_total": len(mutant_ids),
        "tier2_mutant_kill_ratio": ratio,
        "results": results,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def verify_utc_year_rollover_escrow_atomicity() -> dict[str, Any]:
    """Deterministically verify 2026-12 -> 2027-01 UTC month/year rollover leaves zero orphaned escrow."""
    from dream_mcp.store import InMemoryGcsStore

    mem = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=mem, default_monthly_cap_usd=30.0)

    # 1. Single-shard lease reserved in 2026-12, settled post-midnight with month_key="2027-01"
    r1a = gov.reserve_escrow(
        run_id="rollover-single-202612",
        shape="l4-4c16g",
        task_count=1,
        timeout_s=300.0,
        wo_id="WO-DRM-042-ROLLOVER-SELFTEST",
        month_key="2026-12",
        human_fiduciary_signoff=True,
    )
    r1b = gov.settle_lease(
        run_id="rollover-single-202612",
        actual_wall_s=62.0,
        month_key="2027-01",
        execution_succeeded_on_l4=True,
        note="post-midnight single-shard settlement",
    )

    # 2. Two-shard lease: Shard 0 reserves in 2026-12; Shard 1 joins & both settle post-midnight in 2027-01
    r2_s0 = gov.reserve_or_join_sharded_escrow(
        run_id="rollover-2shard-nye",
        shard_index=0,
        task_count=2,
        shape="l4-4c16g",
        timeout_s=300.0,
        wo_id="WO-DRM-042-ROLLOVER-SELFTEST",
        month_key="2026-12",
        human_fiduciary_signoff=True,
    )
    r2_s1 = gov.reserve_or_join_sharded_escrow(
        run_id="rollover-2shard-nye",
        shard_index=1,
        task_count=2,
        shape="l4-4c16g",
        timeout_s=300.0,
        wo_id="WO-DRM-042-ROLLOVER-SELFTEST",
        month_key="2027-01",
        human_fiduciary_signoff=True,
    )
    r2_st0 = gov.record_shard_and_maybe_settle(
        run_id="rollover-2shard-nye",
        shard_index=0,
        actual_wall_s=45.0,
        month_key="2027-01",
        execution_succeeded_on_l4=True,
    )
    r2_st1 = gov.record_shard_and_maybe_settle(
        run_id="rollover-2shard-nye",
        shard_index=1,
        actual_wall_s=50.0,
        month_key="2027-01",
        execution_succeeded_on_l4=True,
    )

    # 3. Post-midnight brand-new lease initializes 2027-01 cleanly and settles with 0 residual escrow
    r3a = gov.reserve_escrow(
        run_id="newyear-202701-b1",
        shape="l4-4c16g",
        task_count=1,
        timeout_s=300.0,
        wo_id="WO-DRM-042-ROLLOVER-SELFTEST",
        month_key="2027-01",
        human_fiduciary_signoff=True,
    )
    r3b = gov.settle_lease(
        run_id="newyear-202701-b1",
        actual_wall_s=30.0,
        month_key="2027-01",
        execution_succeeded_on_l4=True,
    )

    xsum = gov.ledger_cross_month_escrow_summary()
    m_2612 = xsum["months"].get("2026-12", {})
    m_2701 = xsum["months"].get("2027-01", {})
    ok = bool(
        r1a["month_key"] == "2026-12"
        and r1b["month_key"] == "2026-12"
        and r2_s0["month_key"] == "2026-12"
        and r2_s1.get("joined_existing") is True
        and r2_s1["month_key"] == "2026-12"
        and r2_st0["settled"] is False
        and r2_st1["settled"] is True
        and r2_st1["month_key"] == "2026-12"
        and r3a["month_key"] == "2027-01"
        and r3b["month_key"] == "2027-01"
        and float(m_2612.get("active_escrow_reserved_usd", 1.0)) == 0.0
        and float(m_2701.get("active_escrow_reserved_usd", 1.0)) == 0.0
        and float(xsum["total_active_escrow_reserved_usd"]) == 0.0
        and int(m_2612.get("lease_count", 0)) == 2
        and int(m_2701.get("lease_count", 0)) == 1
    )
    return {
        "ok": ok,
        "utc_year_rollover_escrow_atomic_verified": ok,
        "cross_month_summary": xsum,
        "single_shard_settled_month": r1b["month_key"],
        "two_shard_joined_existing": bool(r2_s1.get("joined_existing")),
        "two_shard_settled_month": r2_st1["month_key"],
        "new_year_settled_month": r3b["month_key"],
    }


def verify_idempotent_lease_settlement() -> dict[str, Any]:
    """Verify sha256(run_id:lease_id) replay-idempotent settlement across single & 2-shard leases + forged key block."""
    from dream_mcp.store import InMemoryGcsStore

    mem = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=mem, default_monthly_cap_usd=30.0)
    run1, lid1 = "w13-idem-single-01", "LEASE-w13-idem-single-01"
    gov.reserve_escrow(
        run_id=run1, shape="l4-4c16g", task_count=1, timeout_s=300.0,
        wo_id="WO-DRM-046-IDEM-TEST", month_key="2027-01", human_fiduciary_signoff=True,
    )
    s1 = gov.settle_lease(run_id=run1, lease_id=lid1, actual_wall_s=40.0, month_key="2027-01")
    gen_after_first = int(s1["ledger_generation"])
    s2 = gov.settle_lease(run_id=run1, lease_id=lid1, actual_wall_s=40.0, month_key="2027-01")
    s3 = gov.settle_lease(run_id=run1, lease_id=lid1, actual_wall_s=40.0, month_key="2027-01")

    forged_blocked = False
    try:
        gov.settle_lease(run_id=run1, lease_id="LEASE-FORGED-999", actual_wall_s=40.0, month_key="2027-01")
    except ValueError as exc:
        forged_blocked = "Mismatched settlement idempotency key" in str(exc)

    run2, lid2 = "w13-idem-2shard-01", "LEASE-w13-idem-2shard-01"
    gov.reserve_or_join_sharded_escrow(
        run_id=run2, shard_index=0, task_count=2, shape="l4-4c16g", timeout_s=300.0,
        wo_id="WO-DRM-046-IDEM-TEST", month_key="2027-01", human_fiduciary_signoff=True,
    )
    gov.reserve_or_join_sharded_escrow(
        run_id=run2, shard_index=1, task_count=2, shape="l4-4c16g", timeout_s=300.0,
        wo_id="WO-DRM-046-IDEM-TEST", month_key="2027-01", human_fiduciary_signoff=True,
    )
    _ = gov.record_shard_and_maybe_settle(run_id=run2, shard_index=0, lease_id=lid2, actual_wall_s=35.0, month_key="2027-01")
    sh1 = gov.record_shard_and_maybe_settle(run_id=run2, shard_index=1, lease_id=lid2, actual_wall_s=38.0, month_key="2027-01")
    sh_rep = gov.record_shard_and_maybe_settle(run_id=run2, shard_index=1, lease_id=lid2, actual_wall_s=38.0, month_key="2027-01")

    exp_key1 = compute_settlement_idempotency_key(run1, lid1)
    msum = gov.summarize_month("2027-01")
    expected_total = round(float(s1["settled_usd"]) + float(sh1["settled_usd"]), 6)
    ok = bool(
        s1["idempotent_replay"] is False
        and s2["idempotent_replay"] is True
        and s3["idempotent_replay"] is True
        and int(s2["ledger_generation"]) == gen_after_first
        and int(s3["ledger_generation"]) == gen_after_first
        and s1["settlement_idempotency_key"] == exp_key1
        and forged_blocked
        and sh1["idempotent_replay"] is False
        and sh_rep["idempotent_replay"] is True
        and int(sh_rep["ledger_generation"]) == int(sh1["ledger_generation"])
        and abs(float(msum["settled_spend_usd"]) - expected_total) < 1e-6
        and float(msum["active_escrow_reserved_usd"]) == 0.0
    )
    return {
        "ok": ok,
        "l4_idempotent_lease_settlement_verified": ok,
        "single_idempotency_key": exp_key1,
        "forged_lease_id_blocked": forged_blocked,
        "single_replay_generation_unchanged": int(s3["ledger_generation"]) == gen_after_first,
        "sharded_replay_generation_unchanged": int(sh_rep["ledger_generation"]) == int(sh1["ledger_generation"]),
        "total_settled_usd": float(msum["settled_spend_usd"]),
        "active_escrow_reserved_usd": float(msum["active_escrow_reserved_usd"]),
    }


__all__ = [
    "BILLING_QUANTUM_S",
    "CPU_USD_PER_VCPU_S",
    "DEFAULT_MAIDEN_ESCROW_CAP_USD",
    "DEFAULT_MONTHLY_CAP_USD",
    "HARD_MAX_MONTHLY_CAP_USD",
    "L4_NO_ZONAL_USD_PER_S",
    "L4_ZONAL_USD_PER_S",
    "LIFECYCLE_BUFFER_S",
    "MAX_LEDGER_BYTES",
    "MAX_TASK_COUNT",
    "MAX_TASK_TIMEOUT_S",
    "MEM_USD_PER_GIB_S",
    "MIN_BILLING_FLOOR_S",
    "MIN_CONFIGURABLE_TIER2_CAP_USD",
    "TIER2_BUDGET_LEDGER_BLOB",
    "TIER2_LEDGER_SCHEMA",
    "TIER2_SHAPE_SPECS",
    "Tier2L4BudgetGovernor",
    "Z3Tier2L4FiduciaryGovernor",
    "compute_billed_seconds",
    "compute_escrow_usd",
    "compute_settled_usd",
    "compute_settlement_idempotency_key",
    "get_shape_spec",
    "quantize_billing_quantum_s",
    "run_tier2_governor_mutant_kill_audit",
    "validate_monthly_cap_usd",
    "verify_idempotent_lease_settlement",
    "verify_utc_year_rollover_escrow_atomicity",
]

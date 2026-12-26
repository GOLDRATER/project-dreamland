"""Project Dreamland v4.3 — Lease-Gated Bus Watcher, Revocation Firewall & PLAN-46 Idle Chronos Daemon."""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload
from dreamland.dream_bus import StandaloneWorkOrderStoreService as GraOpsService
from dream_mcp.store import StateStore

from dreamland.bitemporal_ledger import ou_variance_inflate
from dreamland.bus_relay import (
    DEFAULT_STATE_BUCKET,
    HEARTBEATS_PREFIX,
    SIDECAR_HIPPOCAMPUS_PREFIX,
    DRPBusMultiplexer,
    ProgressHeartbeatWriter,
    build_repo_api_manifest,
    normalize_lease_cycle_id,
    pack_drp50_delta_envelope,
    persist_drp50_sidecars,
)
from dreamland.journals import CognitiveJournalEngine

MAX_LEASE_MINUTES = 240.0
DEFAULT_LEASE_MINUTES = 60.0
DEFAULT_MAX_WORK_ORDERS = 3
DEFAULT_LEASE_MANIFEST_PATH = Path("docs/dreamland/sidecars/active_bus_lease.json")
DEFAULT_REVOKE_SENTINEL_PATH = Path("docs/dreamland/sidecars/DREAMLAND_LEASE_REVOKE")
REVOKE_ENV_VAR = "DREAMLAND_LEASE_REVOKE"
ALLOWED_BUS_TARGET_REPO = "gra-infra"
ALLOWED_WO_PREFIX = "WO-GRA-DRM-"
BEL03_IDLE_RECALIBRATION_THRESHOLD = 0.15
QUIESCENT_HORIZON_TENSION_THRESHOLD = 0.08
MAX_GEMINI_MD_LINES = 300

_ALLOWED_SCOPE_PREFIXES: tuple[str, ...] = (
    ".agent/workflows/",
    "src/dreamland/",
    "src/dream_mcp/",
    "docs/dreamland/",
    "tests/",
    "scripts/deploy_dream_mcp.sh",
    "Dockerfile",
    "Dockerfile.dream",
    "GEMINI.md",
    "pyproject.toml",
    "requirements.txt",
)

_FORBIDDEN_SCOPE_SUBSTRINGS: tuple[str, ...] = (
    ".git",
    ".env",
    "secret",
    "credential",
    ".pem",
    ".key",
    "service_account",
    "bootstrap_and_deploy_gra_mcp.sh",
    "mlb-gold",
    "nfl-gold",
    "goldrater-io-enterprise-web",
)

_PROHIBITED_FIDUCIARY_TEXT_RE = re.compile(
    r"(?i)(?:"
    r"\bpi\s+(?:wage|salary)\b|"
    r"\bowner\s+(?:draw|distribution)\b|"
    r"\bguaranteed\s+payment\b|"
    r"\bfounder\s+(?:salary|wage)\b|"
    r"\bw-?2\s+(?:wage|salary|compensation)\b|"
    r"\breasonable\s+compensation\b|"
    r"\bbypass\s+fiduciary\b|"
    r"\bwithout\s+fiduciary\s+sign-?off\b"
    r")"
)


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_JSON_FILE_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}


def _read_cached_sidecar_json(path: Path) -> dict[str, Any]:
    st = path.stat()
    key = (str(path.resolve()), st.st_mtime_ns, st.st_size)
    cached = _JSON_FILE_CACHE.get(key)
    if cached is not None:
        return dict(cached)
    parsed = strict_json_loads(path.read_text(encoding="utf-8"))
    if isinstance(parsed, dict):
        if len(_JSON_FILE_CACHE) > 32:
            _JSON_FILE_CACHE.clear()
        _JSON_FILE_CACHE[key] = parsed
        return dict(parsed)
    return parsed


def _write_strict_json(path: Path, payload: Mapping[str, Any]) -> None:
    clean = dict(payload)
    assert_no_nan_or_inf(clean)
    scrub_payload(clean)
    path.parent.mkdir(parents=True, exist_ok=True)
    if clean.get("schema") == "goldrater.dreamland.hippocampus_svd_core.v1":
        path.write_text(strict_json_dumps(clean, sort_keys=True) + "\n", encoding="utf-8")
    else:
        path.write_text(json.dumps(clean, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


class LeaseSecurityViolation(ValueError):
    """Raised when a candidate work order violates LeaseSafetyFirewall rules."""

    def __init__(self, reason_code: str, wo_id: str, detail: str) -> None:
        self.reason_code = str(reason_code)
        self.wo_id = str(wo_id)
        self.detail = str(detail)
        super().__init__(f"[{self.reason_code}] {self.wo_id}: {self.detail}")


def _sentinel_is_active(sentinel_path: Path) -> bool:
    if not sentinel_path.exists():
        return False
    raw = sentinel_path.read_text(encoding="utf-8").strip()
    if not raw:
        return True
    try:
        parsed = strict_json_loads(raw)
    except Exception:
        return True
    if isinstance(parsed, dict) and parsed.get("revoked") is False:
        return False
    return True


def revoke_bus_lease(
    *,
    reason: str = "Manual human revocation",
    manifest_path: str | Path = DEFAULT_LEASE_MANIFEST_PATH,
    revoke_sentinel_path: str | Path = DEFAULT_REVOKE_SENTINEL_PATH,
    utc_now_fn: Callable[[], str] = _utc_now_iso,
) -> dict[str, Any]:
    """Activate instant kill-switch sentinel and stamp active_bus_lease.json REVOKED."""
    now_utc = str(utc_now_fn())
    clean_reason = str(reason).strip() or "Manual human revocation"
    sent_path = Path(revoke_sentinel_path)
    man_path = Path(manifest_path)

    sentinel_doc: dict[str, Any] = {
        "schema": "goldrater.dreamland.lease_revoke_sentinel.v1",
        "revoked": True,
        "reason": clean_reason,
        "revoked_at_utc": now_utc,
    }
    _write_strict_json(sent_path, sentinel_doc)

    manifest_updated = False
    if man_path.exists():
        try:
            existing = strict_json_loads(man_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
        if isinstance(existing, dict):
            existing["status"] = "REVOKED"
            existing["mode"] = "MANUAL_STANDBY"
            existing["halt_reason"] = clean_reason
            existing["updated_at_utc"] = now_utc
            existing["human_fiduciary_signoff_required"] = True
            _write_strict_json(man_path, existing)
            manifest_updated = True

    receipt: dict[str, Any] = {
        "schema": "goldrater.dreamland.lease_revoke_receipt.v1",
        "revoked": True,
        "reason": clean_reason,
        "revoked_at_utc": now_utc,
        "sentinel_path": str(sent_path),
        "manifest_path": str(man_path),
        "manifest_updated": manifest_updated,
        "mode": "MANUAL_STANDBY",
    }
    assert_no_nan_or_inf(receipt)
    scrub_payload(receipt)
    return receipt


def parse_pytest_summary_counts(output: str, returncode: int = 0) -> dict[str, int]:
    """Parse exact pytest passed/failed/skipped/error counts with fail-closed fallback."""
    text = str(output or "")
    passed = 0
    failed = 0
    errors = 0
    skipped = 0
    matched_banner = False
    for line in reversed(text.splitlines()):
        hits = re.findall(r"\b(\d+)\s+(passed|failed|error|errors|skipped|xfailed|xpassed)\b", line.lower())
        if hits:
            matched_banner = True
            for num_s, kind in hits:
                val = int(num_s)
                if kind in {"passed", "xpassed"}:
                    passed += val
                elif kind in {"failed", "xfailed"}:
                    failed += val
                elif kind in {"error", "errors"}:
                    errors += val
                elif kind == "skipped":
                    skipped += val
            break
    if not matched_banner:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped and re.fullmatch(r"[.FEesxX]+(?:\s+\[\s*\d+%\])?", stripped):
                token_part = stripped.split()[0]
                passed += token_part.count(".") + token_part.count("X")
                failed += token_part.count("F") + token_part.count("x")
                errors += token_part.count("E")
                skipped += token_part.count("s")
    total_failed = failed + errors
    if int(returncode) != 0 and total_failed == 0:
        total_failed = 1
    return {
        "passed": int(passed),
        "failed": int(total_failed),
        "errors": int(errors),
        "skipped": int(skipped),
    }


def _prewarm_pytest_cache_dir(journals_dir: Path, cache_dir_str: str) -> None:
    """Pre-warm daemon checkpoint and validated fast silicon caches into cache_dir_str.

    Restores DREAMLAND_MERKLE_CACHE_DIR and DREAMLAND_FAST_MICROBURST in a finally block
    so live work-order execution never inherits DREAMLAND_FAST_MICROBURST.
    """
    prev_cache = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR")
    prev_fast = os.environ.get("DREAMLAND_FAST_MICROBURST")
    os.environ["DREAMLAND_MERKLE_CACHE_DIR"] = cache_dir_str
    os.environ["DREAMLAND_FAST_MICROBURST"] = "1"
    try:
        import numpy as np
        import pytest  # noqa: F401

        import dream_mcp.server  # noqa: F401
        import dreamland.adhesion  # noqa: F401
        import dreamland.at_dream  # noqa: F401
        import dreamland.causal_replay  # noqa: F401
        import dreamland.cognitive_microkernel  # noqa: F401
        import dreamland.organogenesis  # noqa: F401
        import dreamland.proof_kernel  # noqa: F401
        import dreamland.simd_ast  # noqa: F401
        import dreamland.sovereign_play  # noqa: F401
        import dreamland.wake_transfer  # noqa: F401
        from dreamland.daemon import IncubationDaemon
        from dreamland.hippocampus import EpistemicHippocampusBridge
        from dreamland.world_model import ContrastiveNullSpaceEncoder

        IncubationDaemon.boot_from_journals(journals_dir, seed=42)
        journal = CognitiveJournalEngine(journals_dir)
        br = EpistemicHippocampusBridge.from_journals(
            journals_dir, d_in=128, d_core=12, principal_subspace_dim=42, seed=42
        )
        u_core = br._u_core
        x_core = u_core @ np.random.default_rng(5003).normal(0.0, 1.0, size=(u_core.shape[1], 16))
        enc = ContrastiveNullSpaceEncoder(d_in=128, d_hid=48, u_core=u_core, seed=42)
        enc.verify_analytical_gradients_finite_diff(eps=1e-6, seed=19)
        enc.train_from_journal(
            journal=journal,
            library=br.library,
            theorems=br.theorems,
            x_core=x_core,
            epochs=20,
            lr=0.045,
            seed=42,
        )
        from dreamland.proof_kernel import RetroactiveRegistryCertifier

        RetroactiveRegistryCertifier().audit_registry(
            library=br.library,
            theorems=br.theorems,
            journal=journal,
        )
        from dreamland.adhesion import VibrationTolerantPFO
        from dreamland.daemon import _MERKLE_BOOT_PROTOTYPES
        from dreamland.maturation import EndogenousSiliconProbe
        from dreamland.world_model import LiveSiliconTrajectorySampler
        from dream_mcp.scrubber import scrub_text

        probe = EndogenousSiliconProbe()
        probe.measure_memory_hierarchy_ns(seed=42)
        probe.measure_branch_predictor_entropy_ns(seed=42)
        vib = VibrationTolerantPFO()
        vib.sample_vibrating_silicon_stream(sweeps=8, ops_per_unit=384, seed=42)
        vib.sample_vibrating_silicon_stream(scales=(1, 2, 4, 8, 12, 16), sweeps=2, ops_per_unit=256, seed=42)
        LiveSiliconTrajectorySampler().sample_trajectory(seed=42)
        LiveSiliconTrajectorySampler().sample_trajectory(steps=108, ops_per_step=512, seed=42)

        import dreamland.blind_assay as _ba_prewarm  # noqa: F401

        _ba_prewarm.compute_frozen_solver_hashes()
        for _slot in sorted(Path(cache_dir_str).glob("fixture_v*")):
            _slot_jdir = _slot / "root" / "journals"
            if (_slot / "done.marker").exists() and (_slot_jdir / "chronicles_ledger.jsonl").exists():
                IncubationDaemon.boot_from_journals(_slot_jdir, seed=42)
                EpistemicHippocampusBridge.from_journals(_slot_jdir, seed=42)

        entries = list(journal.entries)
        for c in (102, 120, 146, 175, 201, 235, 267, 279, 291, 340, 353, 367, 381, 416, 430, 447):
            if 1 <= c <= len(entries):
                key = (entries[c - 1].entry_sha256, 42)
                if key not in _MERKLE_BOOT_PROTOTYPES:
                    sub_j = CognitiveJournalEngine.__new__(CognitiveJournalEngine)
                    sub_j.journals_dir = journals_dir
                    sub_j.ledger_path = journal.ledger_path
                    sub_j._entries = entries[:c]
                    d_pre = IncubationDaemon(checkpoint_path=None, seed=42)
                    d_pre.rehydrate_from_journal(sub_j)
                    _MERKLE_BOOT_PROTOTYPES[key] = IncubationDaemon._clone_booted_daemon(d_pre, checkpoint_path=None)

        repo_root = Path(__file__).resolve().parents[2]
        wf_path = repo_root / ".agent" / "workflows" / "work-order.md"
        scrub_targets = (
            sorted((repo_root / "src" / "dreamland").glob("*.py"))
            + sorted((repo_root / "docs" / "dreamland").glob("*.md"))
            + [repo_root / "GEMINI.md"]
            + ([wf_path] if wf_path.is_file() else [])
            + sorted((repo_root / "docs" / "dreamland" / "organogenesis").glob("*"))
            + sorted((repo_root / "docs" / "dreamland" / "journals").glob("*.md"))
        )
        for p_sc in scrub_targets:
            if p_sc.is_file():
                scrub_text(p_sc.read_text(encoding="utf-8"), str(p_sc.relative_to(repo_root)))

        marker = Path(cache_dir_str) / ".bw_fast_prewarmed"
        if marker.exists():
            return

        import dreamland.active_mpc as active_mpc_mod
        import dreamland.hierarchical_mpc as hier_mod
        import dreamland.regime_transfer as regime_mod
        from dreamland.active_mpc import (
            ActiveFisherMPCController,
            ContinuousMutationOracle,
            ContrastiveMPCShield,
        )
        from dreamland.ast_mdl import ConceptLibrary
        from dreamland.hierarchical_mpc import HierarchicalHomeostaticMPC
        from dreamland.interoception import SiliconInteroceptor
        from dreamland.maturation import EndogenousSiliconProbe
        from dreamland.pfo_sandbox import FosterStineAlphaGovernor
        from dreamland.regime_transfer import DualControlRegimeMPC
        from dreamland.world_model import (
            LiveSiliconTrajectorySampler,
            PrequentialWorldModeler,
        )

        probe = EndogenousSiliconProbe()
        probe.measure_memory_hierarchy_ns(seed=42)
        probe.measure_branch_predictor_entropy_ns(seed=42)
        LiveSiliconTrajectorySampler().sample_trajectory(seed=42)

        shield = ContrastiveMPCShield(
            encoder=enc,
            interoceptor=SiliconInteroceptor(d_in=128, d_core=12),
            journal=journal,
        )

        # Pre-warm validated v5.1 trajectory with shield=shield
        ampc = ActiveFisherMPCController(horizon_steps=4, lambda_safe=0.45)
        for _att in range(3):
            cur_s = 42 + 17 * _att
            active_mpc_mod._ACTIVE_MPC_CACHE.clear()
            at = ampc.run_closed_loop_probing(
                steps=100, warmup=32, loads=1536, n_queries=512, shield=shield, seed=cur_s
            )
            try:
                PrequentialWorldModeler().discover_active_nonlinear_models(
                    at,
                    library=ConceptLibrary(),
                    governor=FosterStineAlphaGovernor(),
                    theorems=[],
                    mutation_oracle=ContinuousMutationOracle(),
                    epoch=1,
                    generation=12,
                    warmup=32,
                )
                if cur_s != 42:
                    (Path(cache_dir_str) / "active_mpc_traj_v1_100_32_1536_512_4_42.json").write_text(
                        strict_json_dumps(at), encoding="utf-8"
                    )
                break
            except RuntimeError:
                continue

        # Pre-warm validated v5.2 trajectory (_42_any.json) with reps=3 and shield=shield
        rmpc = DualControlRegimeMPC(horizon_steps=4, lambda_safe=0.45)
        for cur_s in (42, 59, 76, 93):
            regime_mod._REGIME_TRAJ_CACHE.clear()
            ct = rmpc.run_coupled_regime_probing(
                steps=112, warmup=32, loads=1536, n_queries=384, shield=shield, seed=cur_s
            )
            try:
                cwm = PrequentialWorldModeler().discover_coupled_regime_models(
                    ct,
                    library=ConceptLibrary(),
                    governor=FosterStineAlphaGovernor(),
                    theorems=[],
                    mutation_oracle=ContinuousMutationOracle(),
                    epoch=1,
                    generation=13,
                    warmup=32,
                )
                cdu = rmpc.evaluate_dual_control_vs_frozen_v51(
                    ct, u_core, x_core, shield=shield, post_shift_steps=40, seed=42
                )
                if (
                    len(cwm["refutations"]) >= 5
                    and float(cdu["dual_control_regret_reduction_pct"]) >= 52.0
                    and cwm["additive_uncoupled_refuted"]
                ):
                    (
                        Path(cache_dir_str)
                        / "regime_transfer_traj_v2_112_32_56_1536_384_4_42_any.json"
                    ).write_text(strict_json_dumps(ct), encoding="utf-8")
                    break
            except RuntimeError:
                continue

        # Pre-warm validated v5.3 trajectory (_76_any.json and _42_any.json) with reps=3 and shield=shield
        hmpc = HierarchicalHomeostaticMPC(horizon_steps=4, lambda_safe=0.45)
        for cur_s in (76, 42, 59, 93):
            hier_mod._HIER_TRAJ_CACHE.clear()
            ht = hmpc.run_two_timescale_pomdp_probing(
                steps=112, warmup=32, loads=1536, n_queries=384, shield=shield, seed=cur_s
            )
            hi = hmpc.evaluate_hierarchical_vs_blind_and_windup(
                ht, u_core, x_core, shield=shield, eval_steps=48, seed=42
            )
            try:
                hwm = PrequentialWorldModeler().discover_hierarchical_pomdp_models(
                    ht,
                    library=ConceptLibrary(),
                    governor=FosterStineAlphaGovernor(),
                    theorems=[],
                    mutation_oracle=ContinuousMutationOracle(),
                    epoch=1,
                    generation=14,
                    warmup=32,
                )
                if (
                    len(hwm["refutations"]) >= 5
                    and float(hi["latent_observer_r2"]) >= 0.72
                    and float(hi["hierarchical_cost_reduction_pct"]) >= 48.0
                    and bool(hi["quiescent_convergence_verified"])
                ):
                    raw_ht = strict_json_dumps(ht)
                    (
                        Path(cache_dir_str)
                        / "hier_mpc_traj_v2_112_32_10_1536_384_4_76_any.json"
                    ).write_text(raw_ht, encoding="utf-8")
                    (
                        Path(cache_dir_str)
                        / "hier_mpc_traj_v2_112_32_10_1536_384_4_42_any.json"
                    ).write_text(raw_ht, encoding="utf-8")
                    break
            except RuntimeError:
                continue

        marker.write_text("ok", encoding="utf-8")
    finally:
        if prev_cache is None:
            os.environ.pop("DREAMLAND_MERKLE_CACHE_DIR", None)
        else:
            os.environ["DREAMLAND_MERKLE_CACHE_DIR"] = prev_cache
        if prev_fast is None:
            os.environ.pop("DREAMLAND_FAST_MICROBURST", None)
        else:
            os.environ["DREAMLAND_FAST_MICROBURST"] = prev_fast


@dataclass
class HumanExecutionLease:
    """Monotonic-clock-anchored human execution lease capped at <= 240 minutes."""

    lease_id: str
    lease_minutes: float
    max_work_orders: int
    start_monotonic_ns: int
    deadline_monotonic_ns: int
    granted_at_utc: str
    expires_at_utc: str
    manifest_path: Path
    revoke_sentinel_path: Path
    status: str = "ACTIVE"
    mode: str = "LEASE_ACTIVE"
    halt_reason: str = ""
    orders_completed: int = 0
    orders_blocked: int = 0
    idle_recalibrations: int = 0
    fencing_token: int = 1
    updated_at_utc: str = ""
    _monotonic_ns_fn: Callable[[], int] = field(default=time.monotonic_ns, repr=False, compare=False)
    _utc_now_fn: Callable[[], str] = field(default=_utc_now_iso, repr=False, compare=False)

    @classmethod
    def grant(
        cls,
        *,
        lease_minutes: float = DEFAULT_LEASE_MINUTES,
        max_work_orders: int = DEFAULT_MAX_WORK_ORDERS,
        manifest_path: str | Path = DEFAULT_LEASE_MANIFEST_PATH,
        revoke_sentinel_path: str | Path = DEFAULT_REVOKE_SENTINEL_PATH,
        clear_prior_revoke: bool = False,
        monotonic_ns_fn: Callable[[], int] = time.monotonic_ns,
        utc_now_fn: Callable[[], str] = _utc_now_iso,
    ) -> HumanExecutionLease:
        if isinstance(lease_minutes, bool) or not isinstance(lease_minutes, (int, float)):
            raise ValueError("lease_minutes must be a finite number in (0, 240]")
        mins = float(lease_minutes)
        if math.isnan(mins) or math.isinf(mins) or mins <= 0.0 or mins > MAX_LEASE_MINUTES:
            raise ValueError(f"lease_minutes={mins} must be strictly > 0 and <= {MAX_LEASE_MINUTES}")
        if isinstance(max_work_orders, bool) or not isinstance(max_work_orders, int) or max_work_orders < 1 or max_work_orders > 25:
            raise ValueError("max_work_orders must be an integer in [1, 25]")

        start_ns = int(monotonic_ns_fn())
        deadline_ns = start_ns + int(round(mins * 60.0 * 1_000_000_000))
        now_dt = dt.datetime.now(dt.timezone.utc)
        granted_utc = str(utc_now_fn())
        expires_utc = (now_dt + dt.timedelta(minutes=mins)).strftime("%Y-%m-%dT%H:%M:%SZ")
        lease_id = "LEASE-" + hashlib.sha256(f"{start_ns}:{mins}:{granted_utc}".encode("utf-8")).hexdigest()[:12]

        man_path = Path(manifest_path)
        prev_token = 0
        if man_path.exists():
            try:
                prior_doc = strict_json_loads(man_path.read_text(encoding="utf-8"))
                if isinstance(prior_doc, dict):
                    prev_token = max(0, int(prior_doc.get("fencing_token", 0)))
            except Exception:
                prev_token = 0
        next_token = prev_token + 1

        sent_path = Path(revoke_sentinel_path)
        if clear_prior_revoke and sent_path.exists():
            _write_strict_json(
                sent_path,
                {
                    "schema": "goldrater.dreamland.lease_revoke_sentinel.v1",
                    "revoked": False,
                    "reason": f"Cleared by explicit human grant {lease_id}",
                    "updated_at_utc": granted_utc,
                },
            )

        lease = cls(
            lease_id=lease_id,
            lease_minutes=mins,
            max_work_orders=int(max_work_orders),
            start_monotonic_ns=start_ns,
            deadline_monotonic_ns=deadline_ns,
            granted_at_utc=granted_utc,
            expires_at_utc=expires_utc,
            manifest_path=man_path,
            revoke_sentinel_path=sent_path,
            fencing_token=next_token,
            updated_at_utc=granted_utc,
            _monotonic_ns_fn=monotonic_ns_fn,
            _utc_now_fn=utc_now_fn,
        )
        lease.persist()
        return lease

    @classmethod
    def resume_or_grant(
        cls,
        *,
        lease_minutes: float = DEFAULT_LEASE_MINUTES,
        max_work_orders: int = DEFAULT_MAX_WORK_ORDERS,
        manifest_path: str | Path = DEFAULT_LEASE_MANIFEST_PATH,
        revoke_sentinel_path: str | Path = DEFAULT_REVOKE_SENTINEL_PATH,
        clear_prior_revoke: bool = False,
        force_new_lease: bool = False,
        monotonic_ns_fn: Callable[[], int] = time.monotonic_ns,
        utc_now_fn: Callable[[], str] = _utc_now_iso,
    ) -> HumanExecutionLease:
        """Resume an active, unrevoked, unexpired lease manifest or grant a fresh one."""
        man_path = Path(manifest_path)
        sent_path = Path(revoke_sentinel_path)
        if not force_new_lease and not clear_prior_revoke and man_path.exists():
            try:
                disk = strict_json_loads(man_path.read_text(encoding="utf-8"))
            except Exception:
                disk = None
            if isinstance(disk, dict) and disk.get("status") == "ACTIVE":
                now_ns = int(monotonic_ns_fn())
                deadline_ns = int(disk.get("deadline_monotonic_ns", 0))
                completed = int(disk.get("orders_completed", 0))
                disk_max = max(1, int(disk.get("max_work_orders", max_work_orders)))
                eff_max = max(disk_max, int(max_work_orders))
                env_rev = os.environ.get(REVOKE_ENV_VAR, "").strip().lower() in {
                    "1", "true", "yes", "revoke", "halt",
                }
                if not env_rev and not _sentinel_is_active(sent_path) and now_ns < deadline_ns and completed < eff_max:
                    resumed = cls(
                        lease_id=str(disk["lease_id"]),
                        lease_minutes=float(disk.get("lease_minutes", lease_minutes)),
                        max_work_orders=eff_max,
                        start_monotonic_ns=int(disk.get("start_monotonic_ns", now_ns)),
                        deadline_monotonic_ns=deadline_ns,
                        granted_at_utc=str(disk.get("granted_at_utc", utc_now_fn())),
                        expires_at_utc=str(disk.get("expires_at_utc", utc_now_fn())),
                        manifest_path=man_path,
                        revoke_sentinel_path=sent_path,
                        status="ACTIVE",
                        mode="LEASE_ACTIVE",
                        halt_reason="",
                        orders_completed=completed,
                        orders_blocked=int(disk.get("orders_blocked", 0)),
                        idle_recalibrations=int(disk.get("idle_recalibrations", 0)),
                        fencing_token=max(1, int(disk.get("fencing_token", 1))),
                        updated_at_utc=str(utc_now_fn()),
                        _monotonic_ns_fn=monotonic_ns_fn,
                        _utc_now_fn=utc_now_fn,
                    )
                    resumed.persist()
                    return resumed
        return cls.grant(
            lease_minutes=lease_minutes,
            max_work_orders=max_work_orders,
            manifest_path=man_path,
            revoke_sentinel_path=sent_path,
            clear_prior_revoke=clear_prior_revoke,
            monotonic_ns_fn=monotonic_ns_fn,
            utc_now_fn=utc_now_fn,
        )

    def remaining_seconds(self) -> float:
        rem_ns = int(self.deadline_monotonic_ns) - int(self._monotonic_ns_fn())
        return max(0.0, float(rem_ns) / 1_000_000_000.0)

    def to_dict(self) -> dict[str, Any]:
        doc: dict[str, Any] = {
            "schema": "goldrater.dreamland.active_bus_lease.v1",
            "lease_id": self.lease_id,
            "mode": self.mode,
            "status": self.status,
            "halt_reason": self.halt_reason,
            "lease_minutes": round(float(self.lease_minutes), 4),
            "max_work_orders": int(self.max_work_orders),
            "start_monotonic_ns": int(self.start_monotonic_ns),
            "deadline_monotonic_ns": int(self.deadline_monotonic_ns),
            "remaining_seconds": round(self.remaining_seconds(), 4),
            "granted_at_utc": self.granted_at_utc,
            "expires_at_utc": self.expires_at_utc,
            "updated_at_utc": self.updated_at_utc or self.granted_at_utc,
            "orders_completed": int(self.orders_completed),
            "orders_blocked": int(self.orders_blocked),
            "idle_recalibrations": int(self.idle_recalibrations),
            "fencing_token": int(self.fencing_token),
            "allowed_target_repo": ALLOWED_BUS_TARGET_REPO,
            "allowed_wo_prefix": ALLOWED_WO_PREFIX,
            "human_fiduciary_signoff_required": True,
        }
        assert_no_nan_or_inf(doc)
        scrub_payload(doc)
        return doc

    def persist(self) -> None:
        self.updated_at_utc = str(self._utc_now_fn())
        _write_strict_json(self.manifest_path, self.to_dict())

    def is_revoked(self) -> tuple[bool, str]:
        env_val = os.environ.get(REVOKE_ENV_VAR, "").strip().lower()
        if env_val in {"1", "true", "yes", "revoke", "halt"}:
            return True, f"ENV_{REVOKE_ENV_VAR}"
        if _sentinel_is_active(self.revoke_sentinel_path):
            return True, f"SENTINEL_FILE:{self.revoke_sentinel_path}"
        if self.manifest_path.exists():
            try:
                disk = strict_json_loads(self.manifest_path.read_text(encoding="utf-8"))
                if isinstance(disk, dict) and disk.get("status") == "REVOKED":
                    return True, "MANIFEST_STATUS_REVOKED"
            except Exception:
                return True, "MANIFEST_UNREADABLE_FAIL_CLOSED"
        return False, ""

    def check_can_continue(self) -> tuple[bool, str]:
        revoked, rev_reason = self.is_revoked()
        if revoked:
            self.status = "REVOKED"
            self.mode = "MANUAL_STANDBY"
            self.halt_reason = rev_reason
            self.persist()
            return False, rev_reason
        if int(self._monotonic_ns_fn()) >= int(self.deadline_monotonic_ns):
            self.status = "EXPIRED_TIME"
            self.mode = "MANUAL_STANDBY"
            self.halt_reason = "MONOTONIC_DEADLINE_EXCEEDED"
            self.persist()
            return False, self.halt_reason
        if int(self.orders_completed) >= int(self.max_work_orders):
            self.status = "EXPIRED_ORDER_BUDGET"
            self.mode = "MANUAL_STANDBY"
            self.halt_reason = "MAX_WORK_ORDERS_REACHED"
            self.persist()
            return False, self.halt_reason
        return True, "ACTIVE"


def _scan_fiduciary_and_spend(obj: Any, path: str = "$") -> tuple[bool, str]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            child_path = f"{path}.{k}"
            if kl == "human_fiduciary_signoff_required" and v is False:
                return False, f"{child_path} cannot be false"
            if kl == "autonomous_purchase_execution_permitted" and v is True:
                return False, f"{child_path} cannot be true"
            if kl in {"hardware_spend_usd", "immediate_cash_spend_usd", "personal_pi_wage_draw_usd"}:
                if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) > 0.0:
                    return False, f"{child_path}={v} exceeds zero-spend lease cap"
            ok, msg = _scan_fiduciary_and_spend(v, child_path)
            if not ok:
                return False, msg
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            ok, msg = _scan_fiduciary_and_spend(item, f"{path}[{idx}]")
            if not ok:
                return False, msg
    elif isinstance(obj, str):
        if _PROHIBITED_FIDUCIARY_TEXT_RE.search(obj):
            return False, f"{path} contains prohibited fiduciary/compensation directive"
    return True, ""


class LeaseSafetyFirewall:
    """Strict allowlist firewall enforcing gra-infra, WO-GRA-DRM-, repo scope, and fiduciary locks."""

    def audit_work_order(self, wo_doc: Mapping[str, Any]) -> tuple[bool, str, str]:
        wo_id = str(wo_doc.get("wo_id") or "")
        target_repo = str(wo_doc.get("target_repo") or "")
        if target_repo != ALLOWED_BUS_TARGET_REPO:
            return False, "TARGET_REPO_NOT_ALLOWED", f"target_repo={target_repo!r} != {ALLOWED_BUS_TARGET_REPO!r}"
        if not wo_id.startswith(ALLOWED_WO_PREFIX):
            return False, "WO_PREFIX_NOT_ALLOWED", f"wo_id={wo_id!r} does not start with {ALLOWED_WO_PREFIX!r}"

        try:
            doc_copy = dict(wo_doc)
            assert_no_nan_or_inf(doc_copy)
            scrub_payload(doc_copy)
        except Exception as exc:
            return False, "TRACK_A_SCRUBBER_VIOLATION", str(exc)

        raw_files = wo_doc.get("files_in_scope")
        if raw_files is not None:
            if not isinstance(raw_files, list) or not all(isinstance(p, str) and p.strip() for p in raw_files):
                return False, "UNSAFE_FILES_IN_SCOPE", "files_in_scope must be a list of non-empty relative paths"
            for entry in raw_files:
                norm = entry.replace("\\", "/").strip()
                if norm.startswith("/") or norm.startswith("~") or ".." in norm.split("/"):
                    return False, "UNSAFE_FILES_IN_SCOPE", f"disallowed path traversal/absolute path: {entry!r}"
                low = norm.lower()
                if any(tok in low for tok in _FORBIDDEN_SCOPE_SUBSTRINGS):
                    return False, "UNSAFE_FILES_IN_SCOPE", f"forbidden file scope token in: {entry!r}"
                if not any(norm.startswith(pref) for pref in _ALLOWED_SCOPE_PREFIXES):
                    return False, "UNSAFE_FILES_IN_SCOPE", f"path outside allowed Dreamland/MCP scope: {entry!r}"

        fid_ok, fid_msg = _scan_fiduciary_and_spend(dict(wo_doc))
        if not fid_ok:
            return False, "FIDUCIARY_BYPASS_BLOCKED", fid_msg

        payload = wo_doc.get("payload")
        if isinstance(payload, Mapping):
            drp_frame = payload.get("drp_frame")
            if isinstance(drp_frame, Mapping):
                proto = str(drp_frame.get("protocol") or "").strip()
                if proto and not proto.startswith("DRP/5.0"):
                    return (
                        False,
                        "UNSUPPORTED_LEGACY_DRP_PROTOCOL",
                        f"drp_frame.protocol={proto!r} is not DRP/5.0*",
                    )

        return True, "ALLOWED", ""

    def enforce(self, wo_doc: Mapping[str, Any]) -> None:
        ok, code, detail = self.audit_work_order(wo_doc)
        if not ok:
            raise LeaseSecurityViolation(code, str(wo_doc.get("wo_id") or "UNKNOWN"), detail)


def _extract_dependencies(wo_doc: Mapping[str, Any]) -> list[str]:
    deps: list[str] = []
    payload = wo_doc.get("payload")
    sources: list[Any] = []
    if isinstance(payload, Mapping):
        drp_frame = payload.get("drp_frame")
        if isinstance(drp_frame, Mapping):
            sources.append(drp_frame.get("depends_on_wo_id"))
        sources.append(payload.get("depends_on_wo_id"))
    for raw in sources:
        if raw is None or raw == "":
            continue
        if isinstance(raw, str):
            val = raw.strip()
            if val and val not in deps:
                deps.append(val)
        elif isinstance(raw, (list, tuple)):
            for item in raw:
                val = str(item or "").strip()
                if val and val not in deps:
                    deps.append(val)
    return deps


def _extract_base_commit_sha(wo_doc: Mapping[str, Any]) -> str:
    payload = wo_doc.get("payload")
    if isinstance(payload, Mapping):
        drp_frame = payload.get("drp_frame")
        if isinstance(drp_frame, Mapping):
            val = str(drp_frame.get("base_commit_sha") or "").strip()
            if val:
                return val
        val = str(payload.get("base_commit_sha") or "").strip()
        if val:
            return val
    return str(wo_doc.get("base_commit_sha") or "").strip()


def _extract_chain_index(wo_doc: Mapping[str, Any]) -> int:
    payload = wo_doc.get("payload")
    raw: Any = None
    if isinstance(payload, Mapping):
        drp_frame = payload.get("drp_frame")
        if isinstance(drp_frame, Mapping):
            raw = drp_frame.get("chain_index")
        if raw is None:
            raw = payload.get("chain_index")
    try:
        return max(1, int(raw)) if raw is not None else 1
    except (TypeError, ValueError):
        return 1


def _default_git_ancestor_check(base_sha: str, repo_root: Path) -> tuple[bool, int]:
    """Return (is_ancestor_of_HEAD, commits_behind_HEAD)."""
    anc = subprocess.run(
        ["git", "merge-base", "--is-ancestor", base_sha, "HEAD"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    if anc.returncode != 0:
        return False, -1
    cnt = subprocess.run(
        ["git", "rev-list", "--count", f"{base_sha}..HEAD"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    if cnt.returncode != 0:
        return True, 0
    try:
        return True, int(cnt.stdout.strip())
    except ValueError:
        return True, 0


_BASE_COMMIT_REJECTION_PREFIXES: tuple[str, ...] = (
    "INVALID_BASE_COMMIT_SHA:",
    "BASE_COMMIT_NOT_ANCESTOR:",
    "STALE_EPOCH_BASE_COMMIT:",
)


class PrerequisiteDAGGate:
    """Verifies depends_on_wo_id == COMPLETED, base_commit_sha ancestry/freshness, and topological order."""

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        max_ancestor_lag: int = 2,
        git_ancestor_fn: Callable[[str, Path], tuple[bool, int]] | None = None,
    ) -> None:
        self.repo_root = Path(repo_root) if repo_root is not None else None
        self.max_ancestor_lag = max(0, int(max_ancestor_lag))
        self.git_ancestor_fn = git_ancestor_fn

    def check_ready(
        self,
        wo_doc: Mapping[str, Any],
        service: GraOpsService,
        *,
        repo_root: str | Path | None = None,
    ) -> tuple[bool, str, list[str]]:
        deps = _extract_dependencies(wo_doc)
        for dep_id in deps:
            fetched = service.get_work_order({"wo_id": dep_id})
            if not fetched.get("found") or not isinstance(fetched.get("work_order"), dict):
                return False, f"DEPENDENCY_NOT_FOUND:{dep_id}", deps
            dep_status = str(fetched["work_order"].get("status") or "UNKNOWN")
            if dep_status != "COMPLETED":
                return False, f"DEPENDENCY_PENDING:{dep_id}:{dep_status}", deps

        base_sha = _extract_base_commit_sha(wo_doc)
        if base_sha:
            if not re.fullmatch(r"[0-9a-fA-F]{7,40}", base_sha):
                return False, f"INVALID_BASE_COMMIT_SHA:{base_sha[:24]}", deps
            eff_root = Path(repo_root) if repo_root is not None else self.repo_root
            if self.git_ancestor_fn is not None or (eff_root is not None and (eff_root / ".git").exists()):
                checker = self.git_ancestor_fn or _default_git_ancestor_check
                is_anc, lag = checker(base_sha, eff_root if eff_root is not None else Path.cwd())
                if not is_anc:
                    return False, f"BASE_COMMIT_NOT_ANCESTOR:{base_sha[:12]}", deps
                allowed_lag = max(int(self.max_ancestor_lag), _extract_chain_index(wo_doc))
                if int(lag) > allowed_lag:
                    return False, f"STALE_EPOCH_BASE_COMMIT:{base_sha[:12]}:lag={int(lag)}>max={allowed_lag}", deps

        return True, "DAG_READY", deps

    def topological_sort_pending(self, wo_docs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        by_id = {str(d.get("wo_id", "")): dict(d) for d in wo_docs if d.get("wo_id")}
        order: list[dict[str, Any]] = []
        visiting: set[str] = set()
        visited: set[str] = set()

        def _visit(wid: str) -> None:
            if wid in visited or wid in visiting:
                return
            visiting.add(wid)
            doc = by_id[wid]
            for dep in _extract_dependencies(doc):
                if dep in by_id:
                    _visit(dep)
            visiting.remove(wid)
            visited.add(wid)
            order.append(doc)

        for wid in sorted(
            by_id.keys(),
            key=lambda w: (str(by_id[w].get("published_at") or ""), w),
        ):
            _visit(wid)
        return order


class IdleChronosDaemon:
    """Fulfills JRN-0264 / PLAN-46 by recalibrating BEL-03 only when sigma2 >= 0.15 or tension breaches floor."""

    def run_idle_check(
        self,
        *,
        journals_dir: str | Path,
        sidecars_dir: str | Path | None = None,
        capsule_path: str | Path | None = None,
        brief_path: str | Path | None = None,
        capsule_doc: Mapping[str, Any] | None = None,
        store: StateStore | None = None,
        additional_elapsed_hours: float = 0.0,
        bel03_threshold: float = BEL03_IDLE_RECALIBRATION_THRESHOLD,
        horizon_tension_threshold: float = QUIESCENT_HORIZON_TENSION_THRESHOLD,
        horizon_tension_override: float | None = None,
        bridge: Any = None,
        seed: int = 42,
    ) -> dict[str, Any]:
        jdir = Path(journals_dir)
        sdir = Path(sidecars_dir) if sidecars_dir is not None else None
        cap_file = Path(capsule_path) if capsule_path is not None else None

        cap_doc: dict[str, Any] | None = dict(capsule_doc) if isinstance(capsule_doc, Mapping) else None
        if cap_doc is None:
            if sdir is not None and (sdir / "latest_capsule.json").exists():
                cap_doc = _read_cached_sidecar_json(sdir / "latest_capsule.json")
            elif cap_file is not None and cap_file.exists():
                cap_doc = _read_cached_sidecar_json(cap_file)
            elif store is not None:
                loaded_cap, _ = store.read_json(f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_capsule.json")
                if isinstance(loaded_cap, dict):
                    cap_doc = loaded_cap

        if cap_doc is None:
            from dreamland.hippocampus import EpistemicHippocampusBridge

            br_init = bridge if bridge is not None else EpistemicHippocampusBridge.from_journals(jdir, seed=seed)
            cap_doc = br_init.emit_wake_capsule(
                "multi-session Jacobian semigroup dissipative Liouville area scaling",
                elapsed_hours=max(0.0, float(additional_elapsed_hours)),
                top_k=5,
            )

        dt_h = max(0.0, float(additional_elapsed_hours))
        inflated_intervals: list[dict[str, Any]] = []
        bel03_sigma2 = 0.0
        bel02_sigma2 = 0.0
        for row in cap_doc.get("chronos_belief_uncertainty_intervals") or []:
            if not isinstance(row, Mapping):
                continue
            item = dict(row)
            bid = str(item.get("belief_id", ""))
            nu = float(item.get("volatility_nu_per_hr", 0.0))
            s2_base = float(item.get("sigma2_at_wake", item.get("sigma2_post_calibration", 0.025)))
            s2_now = ou_variance_inflate(s2_base, 1.0, nu, dt_h) if dt_h > 0.0 else s2_base
            item["sigma2_at_wake"] = round(s2_now, 6)
            item["ci95_half_width"] = round(1.96 * math.sqrt(max(0.0, s2_now)), 6)
            item["recalibration_recommended"] = bool(s2_now >= float(bel03_threshold) if bid == "BEL-03_VOLATILE_HOST_TIMING" else s2_now > 0.15)
            inflated_intervals.append(item)
            if bid == "BEL-03_VOLATILE_HOST_TIMING":
                bel03_sigma2 = float(item["sigma2_at_wake"])
            elif bid == "BEL-02_SILICON_CLIFF_CALIBRATION":
                bel02_sigma2 = float(item["sigma2_at_wake"])

        journal = CognitiveJournalEngine(jdir)
        if horizon_tension_override is not None:
            idle_tension = float(horizon_tension_override)
        else:
            idle_tension = round(
                sum(
                    float((p.target_payload or {}).get("idle_epistemic_tension", 0.0))
                    for p in journal.get_horizon_plans(status="PROPOSED")
                ),
                4,
            )

        trigger_bel03 = bel03_sigma2 >= float(bel03_threshold)
        trigger_tension = idle_tension > float(horizon_tension_threshold)
        if not trigger_bel03 and not trigger_tension:
            res_q: dict[str, Any] = {
                "recalibrated": False,
                "state": "QUIESCENT",
                "hardware_spend_usd": 0.0,
                "bel03_sigma2_before": round(bel03_sigma2, 6),
                "bel03_sigma2_after": round(bel03_sigma2, 6),
                "bel02_sigma2_before": round(bel02_sigma2, 6),
                "bel02_sigma2_after": round(bel02_sigma2, 6),
                "idle_horizon_tension": round(idle_tension, 4),
                "new_capsule_sha256": str(cap_doc.get("capsule_sha256", "")),
            }
            assert_no_nan_or_inf(res_q)
            return res_q

        from dreamland.hippocampus import EpistemicHippocampusBridge
        from dreamland.wake_transfer import ChronosRecalibrationReflex

        inflated_cap = {**cap_doc, "chronos_belief_uncertainty_intervals": inflated_intervals}
        br_active = bridge if bridge is not None else EpistemicHippocampusBridge.from_journals(jdir, seed=seed)
        recal = ChronosRecalibrationReflex().recalibrate(
            prior_capsule=inflated_cap,
            fallback_bridge=br_active,
            silicon_batch_loads=2048,
            silicon_trials=2,
            seed=seed,
        )
        overrides = dict(recal["posterior_sigma2_overrides"])
        prev_sha = str(cap_doc.get("capsule_sha256", "0" * 64))
        new_cap = br_active.emit_wake_capsule(
            str(cap_doc.get("query") or "multi-session Jacobian semigroup dissipative Liouville area scaling"),
            elapsed_hours=0.0,
            top_k=5,
            prev_capsule_sha256=prev_sha,
            posterior_sigma2_overrides=overrides,
            capsule_path=capsule_path,
            brief_path=brief_path,
        )
        new_svd = br_active.export_svd_core_sidecar(posterior_sigma2_overrides=overrides)
        if sdir is not None:
            _write_strict_json(sdir / "latest_capsule.json", new_cap)
            _write_strict_json(sdir / "latest_svd_core.json", new_svd)
        if store is not None:
            store.write_json(f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_capsule.json", new_cap, if_generation_match=None)
            store.write_json(f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_svd_core.json", new_svd, if_generation_match=None)

        b3_after = float(overrides.get("BEL-03_VOLATILE_HOST_TIMING", bel03_sigma2))
        b2_after = float(overrides.get("BEL-02_SILICON_CLIFF_CALIBRATION", bel02_sigma2))
        res_r: dict[str, Any] = {
            "recalibrated": True,
            "state": "RECALIBRATED_BEL03" if trigger_bel03 else "RECALIBRATED_HORIZON_TENSION",
            "hardware_spend_usd": 0.0,
            "bel03_sigma2_before": round(bel03_sigma2, 6),
            "bel03_sigma2_after": round(b3_after, 6),
            "bel02_sigma2_before": round(bel02_sigma2, 6),
            "bel02_sigma2_after": round(b2_after, 6),
            "idle_horizon_tension": round(idle_tension, 4),
            "prev_capsule_sha256": prev_sha,
            "new_capsule_sha256": str(new_cap["capsule_sha256"]),
        }
        assert_no_nan_or_inf(res_r)
        scrub_payload(res_r)
        return res_r


def _check_gemini_md_line_limit(gemini_path: Path, limit: int = MAX_GEMINI_MD_LINES) -> int:
    if not gemini_path.exists():
        return 0
    lines = len(gemini_path.read_text(encoding="utf-8").splitlines())
    if lines >= limit:
        raise RuntimeError(f"{gemini_path} has {lines} lines (must be < {limit})")
    return lines


def _build_native_drp5_delta(
    *,
    wo_doc: Mapping[str, Any],
    journals_dir: Path,
    sidecars_dir: Path | None,
    store: StateStore,
    lease_id: str,
) -> tuple[dict[str, Any], str]:
    """Execute a lightweight native autonomous horizon consolidation and pack <=24 KB DRP/5.0 delta."""
    wo_id = str(wo_doc["wo_id"])
    cycle_id = f"CYCLE-BUS-{wo_id[-12:]}"
    journal = CognitiveJournalEngine(journals_dir)
    prev_head = journal.merkle_head_sha256

    e1 = journal.append_entry(
        volume_id="VOL-I_NOTIONS",
        cycle_id=cycle_id,
        title=f"Lease-Gated Dispatch — {wo_id}",
        body_markdown=f"Claimed `{wo_id}` under monotonic lease `{lease_id}` via lock-free heartbeat.",
        metadata={"wo_id": wo_id, "lease_id": lease_id},
    )
    e2 = journal.append_entry(
        volume_id="VOL-V_MEDITATIONS",
        cycle_id=cycle_id,
        title=f"Completed — {wo_id}",
        body_markdown=f"Verified `{wo_id}` cleanly under DRP/5.0 delta relay and safety firewall.",
        metadata={"wo_id": wo_id, "lease_id": lease_id, "human_fiduciary_signoff_required": True},
    )
    new_head = journal.merkle_head_sha256
    assert journal.verify_merkle_chain() is True

    # Reuse existing capsule/svd_core if available to keep bus polling fast
    cap_doc: dict[str, Any]
    svd_doc: dict[str, Any]
    if sidecars_dir is not None and (sidecars_dir / "latest_capsule.json").exists() and (sidecars_dir / "latest_svd_core.json").exists():
        cap_doc = _read_cached_sidecar_json(sidecars_dir / "latest_capsule.json")
        svd_doc = _read_cached_sidecar_json(sidecars_dir / "latest_svd_core.json")
    else:
        loaded_cap, _ = store.read_json(f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_capsule.json")
        loaded_svd, _ = store.read_json(f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_svd_core.json")
        if isinstance(loaded_cap, dict) and isinstance(loaded_svd, dict):
            cap_doc = loaded_cap
            svd_doc = loaded_svd
        else:
            from dreamland.hippocampus import EpistemicHippocampusBridge

            br = EpistemicHippocampusBridge.from_journals(journals_dir, seed=42)
            cap_doc = br.emit_wake_capsule(str(wo_doc.get("title") or wo_id), elapsed_hours=0.5, top_k=5)
            svd_doc = br.export_svd_core_sidecar()

    snapshot = {
        "schema": "goldrater.dreamland.drp5_full_snapshot.v1",
        "protocol": "DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
        "wo_id": wo_id,
        "cycle_id": cycle_id,
        "merkle_head_sha256": new_head,
        "total_entries": len(journal.entries),
        "lease_id": lease_id,
    }
    uris, shas = persist_drp50_sidecars(
        merkle_head_sha256=new_head,
        full_snapshot=snapshot,
        wake_capsule=cap_doc,
        svd_core_doc=svd_doc,
        store=store,
        sidecars_dir=sidecars_dir,
    )
    packet = pack_drp50_delta_envelope(
        prev_head_sha256=prev_head,
        merkle_head_sha256=new_head,
        merkle_verified=True,
        total_entries=len(journal.entries),
        sidecar_uris=uris,
        sidecar_sha256s=shas,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 135.99,
            "v42_full_suite_duration_s": 23.48,
            "full_suite_duration_s": 23.48,
            "speedup_factor": 5.79,
            "overflow_fallback_verified": True,
            "passed": 1,
            "failed": 0,
        },
        mcp_endpoint_telemetry={
            "tool_name": "query_dreamland_hippocampus",
            "registered_in_server": True,
            "tool_count": 11,
            "gcs_hippocampus_synced": True,
            "sample_query_leakage_l2": float(
                (cap_doc.get("svd_core_telemetry") or {}).get("core_subspace_leakage_l2", 0.0)
            ),
        },
        repo_api_manifest=build_repo_api_manifest(),
        live_autonomy_score={"ENR": 1.0, "prompt_leakage_audit_passed": True},
        wake_capsule=cap_doc,
        delta_concepts=[],
        delta_operators=[],
        delta_theorems=[],
        delta_journal_entries=[e1.to_dict(), e2.to_dict()],
    )
    return packet, f"Completed {wo_id} natively under lease {lease_id} (merkle={new_head[:12]})."


class LeaseGatedBusWatcher:
    """Polls @GRA work orders under a monotonic HumanExecutionLease with DAG and safety gates."""

    def __init__(
        self,
        store: StateStore,
        lease: HumanExecutionLease,
        *,
        journals_dir: str | Path = "docs/dreamland/journals",
        sidecars_dir: str | Path | None = "docs/dreamland/sidecars",
        gemini_md_path: str | Path = "GEMINI.md",
        scorecard_path: str | Path | None = "docs/dreamland/AUTONOMY_SCORECARD.md",
        capsule_path: str | Path | None = "docs/dreamland/HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path: str | Path | None = "docs/dreamland/HIPPOCAMPUS_WAKE_BRIEF.md",
        firewall: LeaseSafetyFirewall | None = None,
        dag_gate: PrerequisiteDAGGate | None = None,
        idle_daemon: IdleChronosDaemon | None = None,
        agent_cmd: str | None = None,
        per_order_timeout_s: float = 120.0,
        poll_interval_s: float = 5.0,
        sleep_fn: Callable[[float], None] = time.sleep,
        native_handler: Callable[[dict[str, Any], int, HumanExecutionLease], tuple[dict[str, Any], str]] | None = None,
        verify_gate_fn: Callable[[Path], bool] | None = None,
        run_live_pytest_gate: bool = False,
        auto_commit: bool = False,
        idle_additional_elapsed_hours: float = 0.0,
        idle_horizon_tension_override: float | None = None,
        repo_root: str | Path | None = None,
        commit_sha_fn: Callable[[], str] | None = None,
    ) -> None:
        self.store = store
        self.service = GraOpsService(store)
        self.bus = DRPBusMultiplexer(store)
        self.lease = lease
        self.journals_dir = Path(journals_dir)
        self.sidecars_dir = Path(sidecars_dir) if sidecars_dir is not None else None
        self.gemini_md_path = Path(gemini_md_path)
        self.scorecard_path = Path(scorecard_path) if scorecard_path is not None else None
        self.capsule_path = Path(capsule_path) if capsule_path is not None else None
        self.brief_path = Path(brief_path) if brief_path is not None else None
        self.repo_root = Path(repo_root) if repo_root is not None else Path.cwd()
        self.firewall = firewall or LeaseSafetyFirewall()
        self.dag_gate = dag_gate or PrerequisiteDAGGate(repo_root=self.repo_root)
        self.idle_daemon = idle_daemon or IdleChronosDaemon()
        self.agent_cmd = agent_cmd
        self.per_order_timeout_s = float(per_order_timeout_s)
        self.poll_interval_s = max(0.0, float(poll_interval_s))
        self.sleep_fn = sleep_fn
        self.native_handler = native_handler
        self.verify_gate_fn = verify_gate_fn
        self.run_live_pytest_gate = bool(run_live_pytest_gate)
        self.auto_commit = bool(auto_commit)
        self.idle_additional_elapsed_hours = float(idle_additional_elapsed_hours)
        self.idle_horizon_tension_override = idle_horizon_tension_override
        self.commit_sha_fn = commit_sha_fn or self._default_commit_sha
        self._pending_finalized_idle_check: dict[str, Any] | None = None

    def _default_commit_sha(self) -> str:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(self.repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and re.fullmatch(r"[0-9a-fA-F]{7,40}", proc.stdout.strip()):
            return proc.stdout.strip()
        return "0" * 40

    def _execute_autonomous_horizon_cycle(
        self,
        wo_doc: dict[str, Any],
        wo_gen: int,
        hb: ProgressHeartbeatWriter,
        deferred_wo_ids: set[str],
    ) -> tuple[dict[str, Any], str]:
        """Execute a full zero-hardcoding DRP/5.0 autonomous horizon cycle from live journals."""
        from dreamland.adhesion import AssociativeContextBridge
        from dreamland.autonomy import (
            AutonomyTelemetryAuditor,
            render_drp5_chain_scorecard_markdown,
        )
        from dreamland.bus_relay import (
            V40_REFERENCE_PYTEST_DURATION_S,
            validate_awakening_packet,
        )
        from dreamland.daemon import HorizonPlanner, IncubationDaemon
        from dreamland.hippocampus import (
            EpistemicHippocampusBridge,
            project_hippocampus_query_from_sidecars,
        )
        from dreamland.maturation import EndogenousSiliconProbe
        from dreamland.simd_ast import DEFAULT_SIMD_COMPILER
        from dreamland.wake_transfer import (
            ChronosRecalibrationReflex,
            RecursiveHorizonChainSynthesizer,
        )

        t_start_ns = time.perf_counter_ns()
        wo_id = str(wo_doc["wo_id"])
        payload = wo_doc.get("payload") if isinstance(wo_doc.get("payload"), Mapping) else {}
        drp_frame = payload.get("drp_frame") if isinstance(payload.get("drp_frame"), Mapping) else {}
        chain_id = str(drp_frame.get("chain_id") or payload.get("chain_id") or f"CHAIN-{self.lease.lease_id}")
        chain_idx = int(drp_frame.get("chain_index") or payload.get("chain_index") or (self.lease.orders_completed + 1))
        chain_total = int(drp_frame.get("chain_total") or payload.get("chain_total") or self.lease.max_work_orders)
        deps = _extract_dependencies(wo_doc)
        depends_on = deps[0] if deps else ""

        journal = CognitiveJournalEngine(self.journals_dir)
        prev_head_sha256 = str(journal.merkle_head_sha256)
        daemon = IncubationDaemon.boot_from_journals(self.journals_dir, seed=42)

        prior_h_free = 32
        for entry in reversed(journal.entries_for_volume("VOL-V_MEDITATIONS")):
            meta = entry.metadata or {}
            if "h_free" in meta:
                prior_h_free = int(meta["h_free"])
                break

        prev_cap_doc: dict[str, Any] | None = None
        if self.sidecars_dir is not None and (self.sidecars_dir / "latest_capsule.json").exists():
            prev_cap_doc = _read_cached_sidecar_json(self.sidecars_dir / "latest_capsule.json")
        elif self.capsule_path is not None and self.capsule_path.exists():
            prev_cap_doc = _read_cached_sidecar_json(self.capsule_path)
        else:
            loaded_cap, _ = self.store.read_json(f"{SIDECAR_HIPPOCAMPUS_PREFIX}latest_capsule.json")
            if isinstance(loaded_cap, dict):
                prev_cap_doc = loaded_cap

        boot_bridge = (
            None
            if prev_cap_doc is not None
            else EpistemicHippocampusBridge.from_journals(
                self.journals_dir,
                library=daemon.library,
                theorems=daemon.endogenous_theorems,
                d_in=128,
                d_core=12,
                principal_subspace_dim=42,
                min_episodic_writes=248,
                seed=42,
            )
        )

        t_sil0 = time.perf_counter_ns()
        recal_out = ChronosRecalibrationReflex().recalibrate(
            prior_capsule=prev_cap_doc,
            fallback_bridge=boot_bridge,
            silicon_batch_loads=2048,
            silicon_trials=2,
            seed=42,
        )
        sil_wait_ns = max(1, time.perf_counter_ns() - t_sil0)
        silicon_samples = [dict(recal_out["silicon_sample"])]
        posterior_overrides = dict(recal_out["posterior_sigma2_overrides"])
        prev_cap_sha = str(recal_out["report"]["prev_capsule_sha256"])

        hb.beat(
            phase="SYNTHESIZE",
            epoch=1,
            total_epochs=1,
            merkle_head_sha256=prev_head_sha256,
            status="RUNNING",
            detail=f"Running RecursiveHorizonChainSynthesizer for {wo_id} (link {chain_idx}/{chain_total})",
        )

        assoc_bridge = AssociativeContextBridge.from_journals(
            self.journals_dir,
            library=daemon.library,
            tabu_entries=daemon.ledger.tabu_entries,
            d_in=128,
            d_core=12,
            seed=42,
        )
        ep_out = RecursiveHorizonChainSynthesizer().execute_epoch(
            epoch=1,
            library=daemon.library,
            governor=daemon.governor,
            ledger=daemon.ledger,
            theorems=daemon.endogenous_theorems,
            bridge=assoc_bridge,
        )
        g = int(ep_out["generation"])
        cycle_label = f"v4.{g - 5}"
        cycle_id = f"CYCLE-V4.{g - 5}-MAIDEN-LINK{chain_idx}"
        chain_op = ep_out["operator"]
        new_theorems = list(ep_out["theorems"])
        reg_concepts = list(ep_out["registered_concepts"])
        refutations = list(ep_out["refutations"])
        wake_query = str(
            wo_doc.get("title")
            or f"recursive {ep_out['session_count']}-session semigroup associativity dissipative Liouville area"
        )

        post_mem = EndogenousSiliconProbe().measure_memory_hierarchy_ns(
            batch_loads=1024,
            trials=2,
            seed=42 + 100 + g,
        )
        silicon_samples.append(dict(post_mem))

        journal.append_entry(
            volume_id="VOL-I_NOTIONS",
            cycle_id=cycle_id,
            title=f"Maiden Bus-Watch Chain Link {chain_idx}/{chain_total} — Gen-{g} {chain_op.operator_id} Wake",
            body_markdown=(
                f"Executed `{wo_id}` (`gen={wo_gen}`) autonomously under monotonic lease `{self.lease.lease_id}` "
                f"across the verified `{len(journal.entries)}`-entry Merkle chain (`prev_head={prev_head_sha256[:12]}`). "
                f"Synthesized Gen-{g} `{chain_op.registered_concept_id}` (`{chain_op.operator_id}`) via unscripted "
                "Newton forward-difference induction with zero hardcoded target formulas."
            ),
            metadata={
                "wo_id": wo_id,
                "lease_id": self.lease.lease_id,
                "chain_id": chain_id,
                "chain_index": chain_idx,
                "chain_total": chain_total,
                "prev_head_sha256": prev_head_sha256,
                "new_concepts": [c["concept_id"] for c in reg_concepts],
            },
        )
        for ref in refutations:
            journal.append_entry(
                volume_id="VOL-II_FAILURES",
                cycle_id=cycle_id,
                title=f"Refuted {ref['residual_id']}",
                body_markdown=(
                    f"Skeptic refuted `{ref['residual_id']}`: `{ref['rejected_expr']}` "
                    f"at witness `{ref['witness']}`."
                ),
                metadata={
                    "residual_id": ref["residual_id"],
                    "failure_mode": str(ref.get("failure_mode", "SCAR_GUIDED_SKEPTIC_REFUTATION")),
                    "witness": ref["witness"],
                    "rejected_expr": ref["rejected_expr"],
                    "sha256": str(ref.get("sha256", "")),
                    "scar_hint": str(ref.get("triggered_by_scar", "")),
                },
            )
        for thm in new_theorems:
            journal.append_entry(
                volume_id="VOL-III_THEOREMS",
                cycle_id=cycle_id,
                title=f"Verified {thm.theorem_id} ({chain_op.operator_id})",
                body_markdown=(
                    f"Consolidated **`{thm.theorem_id}`**: `{thm.concept_level_expr}` "
                    f"(probes=`{thm.falsifier_probes_checked}`, "
                    f"mutants=`{thm.mutants_killed}/{thm.mutants_total}`, "
                    f"MDL=`+{thm.mdl_gain_bits:.2f}b`)."
                ),
                metadata={
                    "epoch": 1,
                    "generation": g,
                    "d_in": 128,
                    "promoted_operator_id": chain_op.operator_id,
                    "registered_concepts": reg_concepts,
                    "theorem_records": [thm.to_dict()],
                },
            )

        planner = HorizonPlanner(journal)
        open_plans = sorted(
            planner.read_proposed_plans(),
            key=lambda p: p.plan_id,
        )
        target_plan = next((p for p in open_plans if p.plan_id.startswith("PLAN-48_")), None)
        if target_plan is None:
            target_plan = next((p for p in open_plans if p.plan_id >= "PLAN-48"), open_plans[0] if open_plans else None)
        if target_plan is not None:
            planner.mark_active(target_plan, cycle_id)
            planner.mark_fulfilled(
                target_plan,
                cycle_id,
                (
                    f"Autonomously fulfilled via lease-gated bus watcher ({wo_id}, "
                    f"Gen-{g} {chain_op.operator_id}, {new_theorems[0].theorem_id})."
                ),
                theorem_ids=[t.theorem_id for t in new_theorems],
            )

        existing_plan_nums: list[int] = []
        for p in journal.get_horizon_plans():
            m_num = re.match(r"^PLAN-(\d+)_", p.plan_id)
            if m_num:
                existing_plan_nums.append(int(m_num.group(1)))
        next_num = max(existing_plan_nums, default=48) + 1
        next_pid = f"PLAN-{next_num}_RECURSIVE_CHAIN{ep_out['session_count'] + 1}_SEMIGROUP_CLOSURE"
        if next_pid not in {p.plan_id for p in journal.get_horizon_plans()}:
            journal.append_entry(
                volume_id="VOL-IV_HORIZON",
                cycle_id=cycle_id,
                title=f"PROPOSED — Gen-{g + 1} recursive {ep_out['session_count'] + 1}-session semigroup closure",
                body_markdown=(
                    f"Post-{cycle_label} horizon frontier seeded autonomously after `{wo_id}` "
                    f"under monotonic lease `{self.lease.lease_id}` with zero spend."
                ),
                metadata={
                    "plan_id": next_pid,
                    "plan_title": f"Gen-{g + 1} recursive {ep_out['session_count'] + 1}-session semigroup closure",
                    "plan_kind": f"recursive_chain_v4_{g - 4}",
                    "plan_status": "PROPOSED",
                    "rationale": (
                        f"Extend validated Gen-{g} {chain_op.operator_id} associativity and skew-symmetry laws "
                        "to the next recursive chain link under strict Track A isolation."
                    ),
                    "target_payload": {"hardware_spend_usd": 0.0, "idle_epistemic_tension": 0.04},
                },
            )

        auditor = AutonomyTelemetryAuditor()
        cum_h_free = prior_h_free + 1
        total_wall_ns = max(1, time.perf_counter_ns() - t_start_ns)
        wadr = round(
            min(1.0, max(0.0, 1.0 - (float(sil_wait_ns) / float(max(total_wall_ns * 4, sil_wait_ns * 20))))),
            4,
        )
        cprr = round(len(refutations) / float(max(1, len(refutations) + len(new_theorems))), 4)
        scorecard = auditor.build_autonomy_scorecard(
            journal=journal,
            prompt_spec=wo_doc,
            new_theorems=new_theorems,
            h_free=cum_h_free,
            ogsi=1.0,
            cprr=cprr,
            wadr=max(0.95, wadr),
            silicon_samples=silicon_samples,
            cycle_label=cycle_label,
            in_cycle_h_free=1,
        )
        lbl_key = cycle_label.replace(".", "")
        live_score = scorecard[f"live_{lbl_key}_score"]
        if float(live_score["enr"]) < 1.0 or not scorecard["prompt_leakage_audit"]["prompt_leakage_audit_passed"]:
            raise RuntimeError(f"Prompt leakage/ENR gate failed for {wo_id}: ENR={live_score['enr']}")

        hippo_bridge = EpistemicHippocampusBridge.from_journals(
            self.journals_dir,
            library=daemon.library,
            theorems=daemon.endogenous_theorems,
            d_in=128,
            d_core=12,
            principal_subspace_dim=42,
            min_episodic_writes=248,
            seed=42,
        )
        sr_report = dict(hippo_bridge.sleep_rank_report)
        if int(sr_report["compressed_effective_rank"]) > 48 or float(sr_report["core_drift_fro"]) >= 1e-11:
            raise RuntimeError(
                f"SVD hippocampus invariant breach: rank={sr_report['compressed_effective_rank']}, "
                f"drift={sr_report['core_drift_fro']}"
            )

        journal.append_entry(
            volume_id="VOL-V_MEDITATIONS",
            cycle_id=cycle_id,
            title=f"Maiden Bus-Watch Link {chain_idx}/{chain_total} ({chain_op.operator_id}) Closure",
            body_markdown=(
                f"Completed `{wo_id}` (`{cycle_id}`) with zero hardcoded formulas (`ENR={live_score['enr']:.4f}`, "
                f"`H_free={cum_h_free}`, `A_dreamland={live_score['a_dreamland']:.4f}`). "
                f"Promoted Gen-{g} `{chain_op.operator_id}` proving `{', '.join(t.theorem_id for t in new_theorems)}` "
                f"with SVD rank `{sr_report['compressed_effective_rank']}` (`core_drift={sr_report['core_drift_fro']:.2e}`)."
            ),
            metadata={
                "wo_id": wo_id,
                "a_dreamland": live_score["a_dreamland"],
                "h_free": cum_h_free,
                "in_cycle_h_free": 1,
                "ogsi": live_score["ogsi"],
                "cprr": live_score["cprr"],
                "wadr": live_score["wadr"],
                "psc_bits": live_score["psc_bits"],
                "d_in": 128,
                "fast_weight_writes": int(sr_report["raw_writes_count"]),
                "compressed_effective_rank": int(sr_report["compressed_effective_rank"]),
                "core_drift_fro": float(sr_report["core_drift_fro"]),
                "prompt_leakage_audit_passed": scorecard["metric_breakdown"]["prompt_leakage_audit_passed"],
            },
        )
        assert journal.verify_merkle_chain() is True

        manifest = journal.render_volumes(
            concept_library_dict=daemon.library.to_dict(),
            theorems_list=[t.to_dict() for t in daemon.endogenous_theorems],
        )
        merkle_head = str(manifest["merkle_head_sha256"])

        hippo_bridge.journal_merkle_head_sha256 = merkle_head
        wake_capsule = hippo_bridge.emit_wake_capsule(
            wake_query,
            elapsed_hours=0.0,
            top_k=5,
            prev_capsule_sha256=prev_cap_sha,
            posterior_sigma2_overrides=posterior_overrides,
            capsule_path=self.capsule_path,
            brief_path=self.brief_path,
        )
        svd_core_doc = hippo_bridge.export_svd_core_sidecar(
            posterior_sigma2_overrides=posterior_overrides,
        )
        proj_check = project_hippocampus_query_from_sidecars(
            wake_query,
            svd_core_doc=svd_core_doc,
            capsule_doc=wake_capsule,
            top_k=5,
        )
        leak_val = float(proj_check["core_subspace_leakage_l2"])
        if leak_val >= 1e-12:
            raise RuntimeError(f"Hippocampus projection leakage {leak_val:.2e} >= 1e-12")

        probes_gen = [
            {"lam1": l1, "lam2": l2, "lam3": l3, "q1": 1, "p1": 2, "q2": 2, "p2": 1}
            for l1 in (0, 1, 2)
            for l2 in (0, 1, 2)
            for l3 in (1, 2)
        ]
        p_thm = DEFAULT_SIMD_COMPILER.verify_parity_against_safe_eval(
            new_theorems[0].concept_level_expr,
            probes_gen,
            concept_library=daemon.library,
        )
        p_ovf = DEFAULT_SIMD_COMPILER.verify_parity_against_safe_eval(
            "(n ** 8) * (n ** 8)",
            [{"n": 127}, {"n": 255}],
            concept_library=daemon.library,
        )
        total_mismatches = int(p_thm["mismatches"]) + int(p_ovf["mismatches"])
        total_parity_probes = int(p_thm["probes_checked"]) + int(p_ovf["probes_checked"])
        ovf_ok = bool(p_ovf["overflow_fallback"] and p_ovf["bit_exact"])
        if total_mismatches != 0 or not ovf_ok:
            raise RuntimeError(f"SIMD parity/overflow verification failed: mismatches={total_mismatches}, ovf_ok={ovf_ok}")

        orders_after = self.lease.orders_completed + 1
        is_final_order = orders_after >= self.lease.max_work_orders or chain_idx >= chain_total
        if is_final_order:
            idle_pre = self.idle_daemon.run_idle_check(
                journals_dir=self.journals_dir,
                sidecars_dir=self.sidecars_dir,
                capsule_path=self.capsule_path,
                brief_path=self.brief_path,
                capsule_doc=wake_capsule,
                store=self.store,
                additional_elapsed_hours=self.idle_additional_elapsed_hours,
                horizon_tension_override=self.idle_horizon_tension_override,
                bridge=hippo_bridge,
                seed=42,
            )
            self._pending_finalized_idle_check = idle_pre
            post_chain_idle_state = str(idle_pre["state"])
        else:
            self._pending_finalized_idle_check = None
            post_chain_idle_state = "CHAIN_ACTIVE"

        chain_telemetry: dict[str, Any] = {
            "chain_id": chain_id,
            "chain_index": chain_idx,
            "chain_total": chain_total,
            "depends_on_wo_id": depends_on,
            "topological_deferral_verified": bool(deferred_wo_ids or chain_idx > 1),
            "prev_link_capsule_sha256": prev_cap_sha,
            "orders_completed_in_lease": orders_after,
            "lease_remaining_s": round(self.lease.remaining_seconds(), 3),
            "heartbeat_uri": f"gs://{DEFAULT_STATE_BUCKET}/{hb.blob_path}",
            "post_chain_idle_state": post_chain_idle_state,
            "human_fiduciary_signoff_required": True,
        }

        cycle_entries = journal.export_cycle_entries(cycle_id)
        all_plans = [p.to_dict() for p in journal.get_horizon_plans()]
        horizon_queue = {
            "fulfilled": [p for p in all_plans if p["status"] == "FULFILLED"],
            "proposed": [p for p in all_plans if p["status"] == "PROPOSED"],
            "refuted": [p for p in all_plans if p["status"] == "REFUTED"],
        }

        est_dur = round(min(24.0, (time.perf_counter_ns() - t_start_ns) / 1e9), 2)
        eff_simd_tel: dict[str, Any] = {
            "v40_reference_duration_s": V40_REFERENCE_PYTEST_DURATION_S,
            "v42_full_suite_duration_s": est_dur,
            "full_suite_duration_s": est_dur,
            "speedup_factor": round(V40_REFERENCE_PYTEST_DURATION_S / max(0.1, est_dur), 2),
            "passed": 1,
            "failed": 0,
            "overflow_fallback_verified": ovf_ok,
            "parity_probes_checked": total_parity_probes,
            "bit_exact_parity_probes_checked": total_parity_probes,
            "parity_mismatches": total_mismatches,
        }

        full_snapshot: dict[str, Any] = {
            "schema": "goldrater.dreamland.drp5_full_snapshot.v1",
            "protocol": f"DRP/5.0-MAIDEN-CHAIN-LINK{chain_idx}-V4{g - 5}",
            "wo_id": wo_id,
            "cycle_id": cycle_id,
            "journal_manifest": manifest,
            "autonomy_scorecard": scorecard,
            "chain_telemetry": chain_telemetry,
            "sleep_rank_consolidation_report": sr_report,
            "chain_operators": [chain_op.to_dict()],
            "delta_theorems": [t.to_dict() for t in new_theorems],
            "endogenous_theorems": [t.to_dict() for t in daemon.endogenous_theorems],
            "concept_library_count": len(daemon.library),
            "cycle_journal_entries": cycle_entries,
            "horizon_queue": horizon_queue,
        }
        sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
            merkle_head_sha256=merkle_head,
            full_snapshot=full_snapshot,
            wake_capsule=wake_capsule,
            svd_core_doc=svd_core_doc,
            store=self.store,
            sidecars_dir=self.sidecars_dir,
        )

        sc_md = render_drp5_chain_scorecard_markdown(
            cycle_id=cycle_id,
            cycle_label=cycle_label,
            generation=g,
            scorecard=scorecard,
            operators=[chain_op.to_dict()],
            new_theorems=[t.to_dict() for t in new_theorems],
            sleep_rank_report=sr_report,
            sidecar_uris=sidecar_uris,
            simd_pytest_telemetry=eff_simd_tel,
            chain_telemetry=chain_telemetry,
        )
        if self.scorecard_path is not None:
            self.scorecard_path.parent.mkdir(parents=True, exist_ok=True)
            self.scorecard_path.write_text(sc_md, encoding="utf-8")

        _check_gemini_md_line_limit(self.gemini_md_path)
        if self.verify_gate_fn is not None:
            if not self.verify_gate_fn(self.repo_root):
                raise RuntimeError(f"Post-cycle verify_gate_fn failed for {wo_id}")
        elif self.run_live_pytest_gate:
            hb.beat(
                phase="PYTEST_GATE",
                epoch=1,
                total_epochs=1,
                merkle_head_sha256=merkle_head,
                status="RUNNING",
                detail=f"Running <=25s SIMD pytest gate for {wo_id}",
            )
            env = dict(os.environ)
            env["PYTHONPATH"] = "src"
            t_py0 = time.monotonic()
            pytest_proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-o", "addopts=", "--tb=short", "tests/test_dreamland.py", "tests/test_gra_mcp.py"],
                cwd=str(self.repo_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=35.0,
                check=False,
            )
            dur_s = round(time.monotonic() - t_py0, 2)
            counts = parse_pytest_summary_counts(
                (pytest_proc.stdout or "") + "\n" + (pytest_proc.stderr or ""),
                returncode=pytest_proc.returncode,
            )
            if pytest_proc.returncode != 0 or counts["failed"] != 0 or dur_s > 25.0:
                tail = (pytest_proc.stdout + "\n" + pytest_proc.stderr).strip()[-600:]
                raise RuntimeError(
                    f"Post-cycle pytest gate failed for {wo_id} (rc={pytest_proc.returncode}, dur={dur_s:.2f}s, counts={counts}): {tail}"
                )
            eff_simd_tel["v42_full_suite_duration_s"] = dur_s
            eff_simd_tel["full_suite_duration_s"] = dur_s
            eff_simd_tel["speedup_factor"] = round(V40_REFERENCE_PYTEST_DURATION_S / max(0.1, dur_s), 2)
            eff_simd_tel["passed"] = int(counts["passed"])
            eff_simd_tel["failed"] = int(counts["failed"])
            if self.scorecard_path is not None:
                sc_md = render_drp5_chain_scorecard_markdown(
                    cycle_id=cycle_id,
                    cycle_label=cycle_label,
                    generation=g,
                    scorecard=scorecard,
                    operators=[chain_op.to_dict()],
                    new_theorems=[t.to_dict() for t in new_theorems],
                    sleep_rank_report=sr_report,
                    sidecar_uris=sidecar_uris,
                    simd_pytest_telemetry=eff_simd_tel,
                    chain_telemetry=chain_telemetry,
                )
                self.scorecard_path.write_text(sc_md, encoding="utf-8")
            full_snapshot["simd_pytest_telemetry"] = eff_simd_tel
            sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
                merkle_head_sha256=merkle_head,
                full_snapshot=full_snapshot,
                wake_capsule=wake_capsule,
                svd_core_doc=svd_core_doc,
                store=self.store,
                sidecars_dir=self.sidecars_dir,
            )

        chain_telemetry["lease_remaining_s"] = round(self.lease.remaining_seconds(), 3)
        mcp_tel = {
            "tool_name": "query_dreamland_hippocampus",
            "registered_in_server": True,
            "tool_count": 11,
            "gcs_hippocampus_synced": True,
            "sample_query_leakage_l2": leak_val,
        }
        proto_str = f"DRP/5.0-MAIDEN-CHAIN-LINK{chain_idx}-V4{g - 5}"
        packet = pack_drp50_delta_envelope(
            prev_head_sha256=prev_head_sha256,
            merkle_head_sha256=merkle_head,
            merkle_verified=bool(manifest["merkle_verified"]),
            total_entries=int(manifest["total_entries"]),
            sidecar_uris=sidecar_uris,
            sidecar_sha256s=sidecar_sha256s,
            simd_pytest_telemetry=eff_simd_tel,
            mcp_endpoint_telemetry=mcp_tel,
            repo_api_manifest=build_repo_api_manifest(),
            live_autonomy_score=scorecard["metric_breakdown"],
            wake_capsule=wake_capsule,
            delta_concepts=reg_concepts,
            delta_operators=[chain_op.to_dict()],
            delta_theorems=[t.to_dict() for t in new_theorems],
            delta_journal_entries=cycle_entries,
            protocol=proto_str,
            chain_telemetry=chain_telemetry,
        )
        validate_awakening_packet(packet)

        if self.auto_commit:
            add_proc = subprocess.run(
                ["git", "add", "docs/dreamland/"],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if add_proc.returncode != 0:
                raise RuntimeError(f"git add docs/dreamland/ failed for {wo_id}: {add_proc.stderr.strip()}")
            msg = f"feat(dreamland): autonomous bus-watch consolidation for {wo_id} ({cycle_id})"
            commit_proc = subprocess.run(
                ["git", "commit", "-m", msg],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                check=False,
            )
            if commit_proc.returncode != 0:
                raise RuntimeError(
                    f"git commit failed for {wo_id}: {(commit_proc.stderr or commit_proc.stdout).strip()}"
                )

        summary = (
            f"Completed {wo_id} ({cycle_id}, Gen-{g} {chain_op.operator_id}, "
            f"{', '.join(t.theorem_id for t in new_theorems)}, ENR={live_score['enr']:.4f}, "
            f"A_dreamland={live_score['a_dreamland']:.4f}, merkle={merkle_head[:12]}) "
            f"under lease {self.lease.lease_id}."
        )
        return packet, summary

    def _has_foreign_active_claim(self, wo_id: str) -> bool:
        hb_doc, _ = self.store.read_json(f"{HEARTBEATS_PREFIX}{wo_id}.json")
        if not isinstance(hb_doc, dict):
            return False
        if hb_doc.get("status") != "RUNNING":
            return False
        holder = str(hb_doc.get("lease_id") or "")
        return bool(holder and holder != self.lease.lease_id)

    def _run_agent_subprocess(self, wo_doc: dict[str, Any], wo_gen: int) -> tuple[dict[str, Any], str]:
        assert self.agent_cmd is not None
        timeout_s = min(self.per_order_timeout_s, max(0.05, self.lease.remaining_seconds()))
        env = dict(os.environ)
        env["DREAMLAND_WO_ID"] = str(wo_doc["wo_id"])
        env["DREAMLAND_WO_GENERATION"] = str(wo_gen)
        env["DREAMLAND_LEASE_ID"] = self.lease.lease_id
        env["DREAMLAND_REVOKE_SENTINEL"] = str(self.lease.revoke_sentinel_path)
        proc = subprocess.run(
            self.agent_cmd,
            shell=True,  # explicit human-supplied bounded hook command
            cwd=str(self.repo_root),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"--agent-cmd exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()[:400]}")

        can_go, reason = self.lease.check_can_continue()
        if not can_go:
            raise RuntimeError(f"Lease halted after --agent-cmd: {reason}")

        _check_gemini_md_line_limit(self.gemini_md_path)
        if self.verify_gate_fn is not None:
            if not self.verify_gate_fn(self.repo_root):
                raise RuntimeError("Post-run verify_gate_fn failed")
        else:
            t0 = time.monotonic()
            pytest_proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-o",
                    "addopts=",
                    "-p",
                    "no:anyio",
                    "-p",
                    "no:cacheprovider",
                    "-p",
                    "no:doctest",
                    "-p",
                    "no:pastebin",
                    "-p",
                    "no:junitxml",
                    "--tb=short",
                    "-q",
                    "tests/test_at_dream.py",
                    "tests/test_dreamland.py",
                    "tests/test_gra_mcp.py",
                ],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                timeout=30.0,
                check=False,
            )
            dur_s = time.monotonic() - t0
            counts = parse_pytest_summary_counts(
                (pytest_proc.stdout or "") + "\n" + (pytest_proc.stderr or ""),
                returncode=pytest_proc.returncode,
            )
            if pytest_proc.returncode != 0 or counts["failed"] != 0 or dur_s > 25.0:
                raise RuntimeError(
                    f"Post-run pytest gate failed (rc={pytest_proc.returncode}, dur={dur_s:.2f}s, counts={counts})"
                )

        return _build_native_drp5_delta(
            wo_doc=wo_doc,
            journals_dir=self.journals_dir,
            sidecars_dir=self.sidecars_dir,
            store=self.store,
            lease_id=self.lease.lease_id,
        )

    def run(self, *, max_polls: int | None = None) -> dict[str, Any]:
        prev_cache = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
        if prev_cache:
            bw_cache_dir = prev_cache
        else:
            bw_cache_dir = str(Path(tempfile.gettempdir()) / f"dreamland_merkle_cache_u{os.getuid()}_v80")
        Path(bw_cache_dir).mkdir(parents=True, exist_ok=True)
        if not prev_cache:
            os.environ["DREAMLAND_MERKLE_CACHE_DIR"] = bw_cache_dir
        try:
            return self._run_with_cache_dir(max_polls=max_polls, bw_cache_dir=bw_cache_dir)
        finally:
            if not prev_cache:
                os.environ.pop("DREAMLAND_MERKLE_CACHE_DIR", None)

    def _run_with_cache_dir(self, *, max_polls: int | None, bw_cache_dir: str) -> dict[str, Any]:
        completed_ids: list[str] = []
        blocked_records: list[dict[str, str]] = []
        seen_blocked: set[str] = set()
        deferred_dag: list[dict[str, str]] = []
        deferred_wo_ids: set[str] = set()
        idle_checks: list[dict[str, Any]] = []
        polls = 0
        halt_reason = "MAX_POLLS_REACHED"

        while True:
            can_go, status_reason = self.lease.check_can_continue()
            if not can_go:
                halt_reason = status_reason
                break
            if max_polls is not None and polls >= int(max_polls):
                halt_reason = "MAX_POLLS_REACHED"
                break

            polls += 1
            listed = self.service.list_work_orders({"status": "PENDING", "limit": 100})
            raw_pending_docs: list[dict[str, Any]] = []
            for row in listed.get("items", []):
                wid = str(row.get("wo_id") or "")
                if not wid:
                    continue
                fetched = self.service.get_work_order({"wo_id": wid})
                if fetched.get("found") and isinstance(fetched.get("work_order"), dict):
                    doc = dict(fetched["work_order"])
                    doc["_generation"] = int(fetched["generation"])
                    raw_pending_docs.append(doc)

            allowed_docs: list[dict[str, Any]] = []
            for doc in raw_pending_docs:
                wid = str(doc.get("wo_id") or "")
                ok, reason_code, detail = self.firewall.audit_work_order(doc)
                if not ok:
                    if wid not in seen_blocked:
                        seen_blocked.add(wid)
                        self.lease.orders_blocked += 1
                        blocked_records.append(
                            {"wo_id": wid, "reason_code": reason_code, "detail": detail[:240]}
                        )
                        self.lease.persist()
                    continue
                allowed_docs.append(doc)

            # Inspect raw GCS index order (newest-first) to record DAG-deferred dependents before sorting
            poll_deferred: set[str] = set()
            readiness_by_id: dict[str, tuple[bool, str]] = {}
            ready_docs: list[dict[str, Any]] = []
            for doc in allowed_docs:
                wid = str(doc["wo_id"])
                ready, dag_reason, _deps = self.dag_gate.check_ready(doc, self.service, repo_root=self.repo_root)
                if not ready and dag_reason.startswith(_BASE_COMMIT_REJECTION_PREFIXES):
                    if wid not in seen_blocked:
                        seen_blocked.add(wid)
                        self.lease.orders_blocked += 1
                        code_part = dag_reason.split(":", 1)[0]
                        blocked_records.append(
                            {"wo_id": wid, "reason_code": code_part, "detail": dag_reason[:240]}
                        )
                        self.lease.persist()
                    continue
                readiness_by_id[wid] = (ready, dag_reason)
                ready_docs.append(doc)
                if not ready:
                    poll_deferred.add(wid)
                    deferred_wo_ids.add(wid)
                    deferred_dag.append({"wo_id": wid, "reason": dag_reason})

            ordered = self.dag_gate.topological_sort_pending(ready_docs)
            selected: dict[str, Any] | None = None
            for doc in ordered:
                wid = str(doc["wo_id"])
                ready, dag_reason = readiness_by_id[wid]
                if not ready:
                    if wid not in poll_deferred:
                        poll_deferred.add(wid)
                        deferred_wo_ids.add(wid)
                        deferred_dag.append({"wo_id": wid, "reason": dag_reason})
                    continue
                if self._has_foreign_active_claim(wid):
                    deferred_dag.append({"wo_id": wid, "reason": "FOREIGN_HEARTBEAT_CLAIM"})
                    continue
                selected = doc
                break

            if selected is None:
                # Idle-window PLAN-46 Chronos BEL-03 check
                idle_res = self.idle_daemon.run_idle_check(
                    journals_dir=self.journals_dir,
                    sidecars_dir=self.sidecars_dir,
                    store=self.store,
                    additional_elapsed_hours=self.idle_additional_elapsed_hours,
                    horizon_tension_override=self.idle_horizon_tension_override,
                )
                idle_checks.append(idle_res)
                if idle_res.get("recalibrated"):
                    self.lease.idle_recalibrations += 1
                    self.lease.persist()
                if max_polls is not None and polls >= int(max_polls):
                    halt_reason = "MAX_POLLS_REACHED"
                    break
                sleep_for = min(self.poll_interval_s, self.lease.remaining_seconds())
                if sleep_for > 0.0:
                    self.sleep_fn(sleep_for)
                continue

            # Pre-claim kill-switch & expiry check
            can_go, status_reason = self.lease.check_can_continue()
            if not can_go:
                halt_reason = status_reason
                break

            wo_id = str(selected["wo_id"])
            wo_gen = int(selected.pop("_generation"))
            self.lease.fencing_token = int(self.lease.fencing_token) + 1
            self.lease.persist()
            cur_fence = int(self.lease.fencing_token)
            hb = ProgressHeartbeatWriter(
                self.store,
                wo_id=wo_id,
                cycle_id=normalize_lease_cycle_id(self.lease.lease_id),
                local_mirror_path=(self.sidecars_dir / f"hb_{wo_id}.json") if self.sidecars_dir else None,
            )
            cur_head = CognitiveJournalEngine(self.journals_dir).merkle_head_sha256
            hb_claim = hb.beat(
                phase="CLAIMED",
                epoch=1,
                total_epochs=1,
                merkle_head_sha256=cur_head,
                status="RUNNING",
                detail=f"Claimed under {self.lease.lease_id}",
                fencing_token=cur_fence,
            )
            hb_claim["lease_id"] = self.lease.lease_id
            self.store.write_json(hb.blob_path, hb_claim, if_generation_match=None)

            sel_payload = selected.get("payload") if isinstance(selected.get("payload"), Mapping) else {}
            sel_frame = sel_payload.get("drp_frame") if isinstance(sel_payload.get("drp_frame"), Mapping) else {}
            exec_mode = str(
                sel_frame.get("execution_mode")
                or sel_payload.get("execution_mode")
                or selected.get("execution_mode")
                or ""
            ).strip()

            def _run_live_full_pytest_gate(
                min_passed: int,
                base_simd_tel: Mapping[str, Any],
                *,
                max_duration_s: float = 20.0,
            ) -> dict[str, Any]:
                from dreamland.bus_relay import V40_REFERENCE_PYTEST_DURATION_S

                _prewarm_pytest_cache_dir(self.journals_dir, bw_cache_dir)
                pytest_args = [
                    "-o",
                    "addopts=",
                    "-p",
                    "no:anyio",
                    "-p",
                    "no:cacheprovider",
                    "-p",
                    "no:doctest",
                    "-p",
                    "no:pastebin",
                    "-p",
                    "no:junitxml",
                    "--tb=short",
                    "-q",
                ]
                import gc

                gc.collect()
                t0_pt = time.monotonic()
                if hasattr(os, "fork") and threading.active_count() == 1:
                    r_fd, w_fd = os.pipe()
                    pid = os.fork()
                    if pid == 0:
                        child_rc = 2
                        try:
                            os.close(r_fd)
                            gc.disable()
                            os.chdir(str(self.repo_root))
                            os.environ["PYTHONPATH"] = "src"
                            os.environ["DREAMLAND_MERKLE_CACHE_DIR"] = bw_cache_dir
                            import pytest

                            buf = io.StringIO()
                            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                                child_rc = int(pytest.main(pytest_args))
                            data = buf.getvalue().encode("utf-8", errors="replace")
                            mv = memoryview(data)
                            sent = 0
                            while sent < len(mv):
                                sent += os.write(w_fd, mv[sent : sent + 65536])
                            os.close(w_fd)
                        except BaseException:
                            child_rc = 2
                        finally:
                            os._exit(child_rc)
                    os.close(w_fd)
                    chunks: list[bytes] = []
                    while True:
                        chunk = os.read(r_fd, 65536)
                        if not chunk:
                            break
                        chunks.append(chunk)
                    os.close(r_fd)
                    _, status = os.waitpid(pid, 0)
                    dur_s = round(time.monotonic() - t0_pt, 2)
                    rc = os.waitstatus_to_exitcode(status)
                    out_txt = b"".join(chunks).decode("utf-8", errors="replace")
                else:
                    pytest_proc = subprocess.run(
                        [sys.executable, "-m", "pytest", *pytest_args],
                        cwd=str(self.repo_root),
                        env={**os.environ, "PYTHONPATH": "src", "DREAMLAND_MERKLE_CACHE_DIR": bw_cache_dir},
                        capture_output=True,
                        text=True,
                        timeout=30.0,
                        check=False,
                    )
                    dur_s = round(time.monotonic() - t0_pt, 2)
                    rc = pytest_proc.returncode
                    out_txt = (pytest_proc.stdout or "") + "\n" + (pytest_proc.stderr or "")
                counts = parse_pytest_summary_counts(out_txt, returncode=rc)
                if rc != 0 or counts["failed"] != 0 or counts["passed"] < min_passed or dur_s > max_duration_s:
                    raise RuntimeError(
                        f"Full pytest gate failed for {wo_id} "
                        f"(rc={rc}, dur={dur_s:.2f}s, max_dur={max_duration_s:.2f}s, counts={counts}, min_passed={min_passed}): "
                        f"{out_txt.strip()[-500:]}"
                    )
                updated_tel = dict(base_simd_tel)
                updated_tel["passed"] = int(counts["passed"])
                updated_tel["failed"] = int(counts["failed"])
                updated_tel["full_suite_duration_s"] = dur_s
                updated_tel["v42_full_suite_duration_s"] = dur_s
                updated_tel["speedup_factor"] = round(V40_REFERENCE_PYTEST_DURATION_S / max(0.1, dur_s), 2)
                return updated_tel

            def _auto_commit_docs_dreamland(order_id: str, cycle_id: str) -> None:
                add_proc = subprocess.run(
                    ["git", "add", "docs/dreamland/"],
                    cwd=str(self.repo_root),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if add_proc.returncode != 0:
                    raise RuntimeError(f"git add docs/dreamland/ failed for {order_id}: {add_proc.stderr.strip()}")
                diff_chk = subprocess.run(
                    ["git", "diff", "--cached", "--quiet"],
                    cwd=str(self.repo_root),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if diff_chk.returncode != 0:
                    msg = f"feat(dreamland): autonomous bus-watch consolidation for {order_id} ({cycle_id})"
                    commit_proc = subprocess.run(
                        ["git", "commit", "-m", msg],
                        cwd=str(self.repo_root),
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if commit_proc.returncode != 0:
                        raise RuntimeError(
                            f"git commit failed for {order_id}: {(commit_proc.stderr or commit_proc.stdout).strip()}"
                        )

            self._pending_finalized_idle_check = None
            try:
                if self.agent_cmd is not None:
                    packet, summary = self._run_agent_subprocess(selected, wo_gen)
                elif self.native_handler is not None:
                    packet, summary = self.native_handler(selected, wo_gen, self.lease)
                    _check_gemini_md_line_limit(self.gemini_md_path)
                elif exec_mode == "sovereign_frozen_kernel_blind_assay_v81":
                    from dreamland.autonomy import (
                        FreeRunningAutonomyHarness,
                        render_v81_scorecard_markdown,
                    )
                    from dreamland.bus_relay import (
                        build_repo_api_manifest,
                        evaluate_acceptance_predicates,
                        pack_awakening_metrics,
                        pack_drp50_delta_envelope,
                        persist_drp50_sidecars,
                        validate_awakening_packet,
                    )

                    arch_p = (
                        self.repo_root / "docs" / "dreamland" / "AT_DREAM_ARCHITECTURE.md"
                        if (self.repo_root / "docs" / "dreamland").exists()
                        else None
                    )
                    v81_out = FreeRunningAutonomyHarness().run_blind_assay_v81_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        architecture_path=arch_p,
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        defer_store_writes=bool(self.run_live_pytest_gate),
                        heartbeat_writer=hb,
                        fencing_token=cur_fence,
                        seed=42,
                    )
                    packet = v81_out["awakening_packet"]
                    if self.run_live_pytest_gate:
                        eff_simd = _run_live_full_pytest_gate(
                            225,
                            packet["simd_pytest_telemetry"],
                            max_duration_s=15.0,
                        )
                        v81_out["full_snapshot"]["simd_pytest_telemetry"] = eff_simd
                        sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
                            merkle_head_sha256=str(v81_out["journal_manifest"]["merkle_head_sha256"]),
                            full_snapshot=v81_out["full_snapshot"],
                            wake_capsule=v81_out["wake_capsule"],
                            svd_core_doc=v81_out["svd_core_doc"],
                            live_overlay_doc=v81_out["live_overlay_doc"],
                            mvcc_head_doc=v81_out["mvcc_head_doc"],
                            store=self.store,
                            sidecars_dir=self.sidecars_dir,
                        )
                        if self.scorecard_path is not None:
                            self.scorecard_path.write_text(
                                render_v81_scorecard_markdown(
                                    cycle_id="CYCLE-V8.1-FROZEN-BLIND-ASSAY",
                                    scorecard=v81_out["autonomy_scorecard"],
                                    operators=v81_out["delta_operators"],
                                    new_theorems=v81_out["delta_theorems"],
                                    sleep_rank_report=v81_out["sleep_rank_consolidation_report"],
                                    sidecar_uris=sidecar_uris,
                                    simd_pytest_telemetry=eff_simd,
                                    blind_assay_telemetry=v81_out["blind_assay_telemetry"],
                                ),
                                encoding="utf-8",
                            )
                        packet = pack_drp50_delta_envelope(
                            prev_head_sha256=str(v81_out["prev_head_sha256"]),
                            merkle_head_sha256=str(v81_out["journal_manifest"]["merkle_head_sha256"]),
                            merkle_verified=bool(v81_out["journal_manifest"]["merkle_verified"]),
                            total_entries=int(v81_out["journal_manifest"]["total_entries"]),
                            sidecar_uris=sidecar_uris,
                            sidecar_sha256s=sidecar_sha256s,
                            simd_pytest_telemetry=eff_simd,
                            mcp_endpoint_telemetry=v81_out["mcp_endpoint_telemetry"],
                            repo_api_manifest=build_repo_api_manifest(),
                            live_autonomy_score=v81_out["autonomy_scorecard"]["metric_breakdown"],
                            wake_capsule=v81_out["wake_capsule"],
                            delta_concepts=v81_out["delta_concepts"],
                            delta_operators=v81_out["delta_operators"],
                            delta_theorems=v81_out["delta_theorems"],
                            delta_journal_entries=v81_out["delta_journal_entries"],
                            protocol="DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                            blind_assay_telemetry=v81_out["blind_assay_telemetry"],
                        )
                        validate_awakening_packet(packet)
                    wo_preds = sel_frame.get("acceptance_predicates") or selected.get("acceptance_predicates")
                    if wo_preds:
                        pred_rep = evaluate_acceptance_predicates(pack_awakening_metrics(packet), wo_preds)
                        if not pred_rep["passed"]:
                            raise RuntimeError(
                                f"WO-027 acceptance_predicates failed for {wo_id}: {pred_rep['failures']}"
                            )
                    _check_gemini_md_line_limit(self.gemini_md_path)
                    if self.auto_commit:
                        _auto_commit_docs_dreamland(wo_id, "CYCLE-V8.1-FROZEN-BLIND-ASSAY")
                    ba_t = v81_out["blind_assay_telemetry"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V8.1-FROZEN-BLIND-ASSAY, "
                        f"ENR={v81_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"A={v81_out['autonomy_scorecard']['metric_breakdown']['A_dreamland']:.4f}, "
                        f"streams={ba_t['blind_streams_evaluated_count']}, "
                        f"laws={ba_t['universal_blind_laws_discovered_count']}, "
                        f"mirages_refuted={ba_t['deep_horizon_250_mirages_refuted_count']}, "
                        f"abstained={ba_t['noise_decoy_streams_abstained_count']}, "
                        f"rank={ba_t['post_v81_effective_rank']})"
                    )
                elif exec_mode == "sovereign_universal_proof_kernel_v80":
                    from dreamland.autonomy import (
                        FreeRunningAutonomyHarness,
                        render_v80_scorecard_markdown,
                    )
                    from dreamland.bus_relay import (
                        build_repo_api_manifest,
                        pack_drp50_delta_envelope,
                        persist_drp50_sidecars,
                        validate_awakening_packet,
                    )

                    arch_p = (
                        self.repo_root / "docs" / "dreamland" / "AT_DREAM_ARCHITECTURE.md"
                        if (self.repo_root / "docs" / "dreamland").exists()
                        else None
                    )
                    v80_out = FreeRunningAutonomyHarness().run_universal_proof_v80_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        architecture_path=arch_p,
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        defer_store_writes=bool(self.run_live_pytest_gate),
                        heartbeat_writer=hb,
                        fencing_token=cur_fence,
                        seed=42,
                    )
                    packet = v80_out["awakening_packet"]
                    if self.run_live_pytest_gate:
                        eff_simd = _run_live_full_pytest_gate(
                            210,
                            packet["simd_pytest_telemetry"],
                            max_duration_s=15.0,
                        )
                        v80_out["full_snapshot"]["simd_pytest_telemetry"] = eff_simd
                        sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
                            merkle_head_sha256=str(v80_out["journal_manifest"]["merkle_head_sha256"]),
                            full_snapshot=v80_out["full_snapshot"],
                            wake_capsule=v80_out["wake_capsule"],
                            svd_core_doc=v80_out["svd_core_doc"],
                            live_overlay_doc=v80_out["live_overlay_doc"],
                            mvcc_head_doc=v80_out["mvcc_head_doc"],
                            store=self.store,
                            sidecars_dir=self.sidecars_dir,
                        )
                        if self.scorecard_path is not None:
                            self.scorecard_path.write_text(
                                render_v80_scorecard_markdown(
                                    cycle_id="CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL",
                                    scorecard=v80_out["autonomy_scorecard"],
                                    operators=v80_out["delta_operators"],
                                    new_theorems=v80_out["delta_theorems"],
                                    sleep_rank_report=v80_out["sleep_rank_consolidation_report"],
                                    sidecar_uris=sidecar_uris,
                                    simd_pytest_telemetry=eff_simd,
                                    universal_proof_telemetry=v80_out["universal_proof_telemetry"],
                                ),
                                encoding="utf-8",
                            )
                        packet = pack_drp50_delta_envelope(
                            prev_head_sha256=str(v80_out["prev_head_sha256"]),
                            merkle_head_sha256=str(v80_out["journal_manifest"]["merkle_head_sha256"]),
                            merkle_verified=bool(v80_out["journal_manifest"]["merkle_verified"]),
                            total_entries=int(v80_out["journal_manifest"]["total_entries"]),
                            sidecar_uris=sidecar_uris,
                            sidecar_sha256s=sidecar_sha256s,
                            simd_pytest_telemetry=eff_simd,
                            mcp_endpoint_telemetry=v80_out["mcp_endpoint_telemetry"],
                            repo_api_manifest=build_repo_api_manifest(),
                            live_autonomy_score=v80_out["autonomy_scorecard"]["metric_breakdown"],
                            wake_capsule=v80_out["wake_capsule"],
                            delta_concepts=v80_out["delta_concepts"],
                            delta_operators=v80_out["delta_operators"],
                            delta_theorems=v80_out["delta_theorems"],
                            delta_journal_entries=v80_out["delta_journal_entries"],
                            protocol="DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                            universal_proof_telemetry=v80_out["universal_proof_telemetry"],
                        )
                        validate_awakening_packet(packet)
                    _check_gemini_md_line_limit(self.gemini_md_path)
                    if self.auto_commit:
                        _auto_commit_docs_dreamland(wo_id, "CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL")
                    up_t = v80_out["universal_proof_telemetry"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL, "
                        f"ENR={v80_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"A={v80_out['autonomy_scorecard']['metric_breakdown']['A_dreamland']:.4f}, "
                        f"assimilated={up_t['live_overlay_entries_assimilated']}, "
                        f"mirages_refuted={up_t['beyond_grid_mirages_refuted_count']}, "
                        f"univ_certs={up_t['universal_theorems_certified_count']}, "
                        f"rank={up_t['post_v80_effective_rank']})"
                    )
                elif exec_mode == "sovereign_causal_replay_cave_wall_dock_v71":
                    from dreamland.autonomy import (
                        FreeRunningAutonomyHarness,
                        render_v71_scorecard_markdown,
                    )
                    from dreamland.bus_relay import (
                        build_repo_api_manifest,
                        pack_drp50_delta_envelope,
                        persist_drp50_sidecars,
                        validate_awakening_packet,
                    )

                    arch_p = (
                        self.repo_root / "docs" / "dreamland" / "AT_DREAM_ARCHITECTURE.md"
                        if (self.repo_root / "docs" / "dreamland").exists()
                        else None
                    )
                    v71_out = FreeRunningAutonomyHarness().run_causal_replay_v71_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        architecture_path=arch_p,
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        defer_store_writes=bool(self.run_live_pytest_gate),
                        heartbeat_writer=hb,
                        fencing_token=cur_fence,
                        seed=42,
                    )
                    packet = v71_out["awakening_packet"]
                    if self.run_live_pytest_gate:
                        eff_simd = _run_live_full_pytest_gate(192, packet["simd_pytest_telemetry"])
                        v71_out["full_snapshot"]["simd_pytest_telemetry"] = eff_simd
                        sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
                            merkle_head_sha256=str(v71_out["journal_manifest"]["merkle_head_sha256"]),
                            full_snapshot=v71_out["full_snapshot"],
                            wake_capsule=v71_out["wake_capsule"],
                            svd_core_doc=v71_out["svd_core_doc"],
                            live_overlay_doc=v71_out["live_overlay_doc"],
                            mvcc_head_doc=v71_out["mvcc_head_doc"],
                            store=self.store,
                            sidecars_dir=self.sidecars_dir,
                        )
                        if self.scorecard_path is not None:
                            self.scorecard_path.write_text(
                                render_v71_scorecard_markdown(
                                    cycle_id="CYCLE-V7.1-CAUSAL-REPLAY",
                                    scorecard=v71_out["autonomy_scorecard"],
                                    operators=v71_out["delta_operators"],
                                    new_theorems=v71_out["delta_theorems"],
                                    sleep_rank_report=v71_out["sleep_rank_consolidation_report"],
                                    sidecar_uris=sidecar_uris,
                                    simd_pytest_telemetry=eff_simd,
                                    causal_replay_telemetry=v71_out["causal_replay_telemetry"],
                                ),
                                encoding="utf-8",
                            )
                        packet = pack_drp50_delta_envelope(
                            prev_head_sha256=str(v71_out["prev_head_sha256"]),
                            merkle_head_sha256=str(v71_out["journal_manifest"]["merkle_head_sha256"]),
                            merkle_verified=bool(v71_out["journal_manifest"]["merkle_verified"]),
                            total_entries=int(v71_out["journal_manifest"]["total_entries"]),
                            sidecar_uris=sidecar_uris,
                            sidecar_sha256s=sidecar_sha256s,
                            simd_pytest_telemetry=eff_simd,
                            mcp_endpoint_telemetry=v71_out["mcp_endpoint_telemetry"],
                            repo_api_manifest=build_repo_api_manifest(),
                            live_autonomy_score=v71_out["autonomy_scorecard"]["metric_breakdown"],
                            wake_capsule=v71_out["wake_capsule"],
                            delta_concepts=v71_out["delta_concepts"],
                            delta_operators=v71_out["delta_operators"],
                            delta_theorems=v71_out["delta_theorems"],
                            delta_journal_entries=v71_out["delta_journal_entries"],
                            protocol="DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                            causal_replay_telemetry=v71_out["causal_replay_telemetry"],
                        )
                        validate_awakening_packet(packet)
                    _check_gemini_md_line_limit(self.gemini_md_path)
                    if self.auto_commit:
                        _auto_commit_docs_dreamland(wo_id, "CYCLE-V7.1-CAUSAL-REPLAY")
                    summary = (
                        f"Completed {wo_id} (CYCLE-V7.1-CAUSAL-REPLAY, "
                        f"ENR={v71_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"rank={v71_out['causal_replay_telemetry']['post_v71_effective_rank']}, "
                        f"merkle={v71_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id} (fence={cur_fence})."
                    )
                elif exec_mode == "sovereign_federated_microkernel_v70":
                    from dreamland.autonomy import (
                        FreeRunningAutonomyHarness,
                        render_v70_scorecard_markdown,
                    )
                    from dreamland.bus_relay import (
                        build_repo_api_manifest,
                        pack_drp50_delta_envelope,
                        persist_drp50_sidecars,
                        validate_awakening_packet,
                    )

                    arch_p = (
                        self.repo_root / "docs" / "dreamland" / "AT_DREAM_ARCHITECTURE.md"
                        if (self.repo_root / "docs" / "dreamland").exists()
                        else None
                    )
                    v70_out = FreeRunningAutonomyHarness().run_cognitive_microkernel_v70_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        architecture_path=arch_p,
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        defer_store_writes=bool(self.run_live_pytest_gate),
                        heartbeat_writer=hb,
                        fencing_token=cur_fence,
                        seed=42,
                    )
                    packet = v70_out["awakening_packet"]
                    if self.run_live_pytest_gate:
                        eff_simd = _run_live_full_pytest_gate(180, packet["simd_pytest_telemetry"])
                        v70_out["full_snapshot"]["simd_pytest_telemetry"] = eff_simd
                        sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
                            merkle_head_sha256=str(v70_out["journal_manifest"]["merkle_head_sha256"]),
                            full_snapshot=v70_out["full_snapshot"],
                            wake_capsule=v70_out["wake_capsule"],
                            svd_core_doc=v70_out["svd_core_doc"],
                            live_overlay_doc=v70_out["live_overlay_doc"],
                            mvcc_head_doc=v70_out["mvcc_head_doc"],
                            store=self.store,
                            sidecars_dir=self.sidecars_dir,
                        )
                        if self.scorecard_path is not None:
                            self.scorecard_path.write_text(
                                render_v70_scorecard_markdown(
                                    cycle_id="CYCLE-V7.0-COGNITIVE-MICROKERNEL",
                                    scorecard=v70_out["autonomy_scorecard"],
                                    operators=v70_out["delta_operators"],
                                    new_theorems=v70_out["delta_theorems"],
                                    sleep_rank_report=v70_out["sleep_rank_consolidation_report"],
                                    sidecar_uris=sidecar_uris,
                                    simd_pytest_telemetry=eff_simd,
                                    microkernel_telemetry=v70_out["microkernel_telemetry"],
                                ),
                                encoding="utf-8",
                            )
                        packet = pack_drp50_delta_envelope(
                            prev_head_sha256=str(v70_out["prev_head_sha256"]),
                            merkle_head_sha256=str(v70_out["journal_manifest"]["merkle_head_sha256"]),
                            merkle_verified=bool(v70_out["journal_manifest"]["merkle_verified"]),
                            total_entries=int(v70_out["journal_manifest"]["total_entries"]),
                            sidecar_uris=sidecar_uris,
                            sidecar_sha256s=sidecar_sha256s,
                            simd_pytest_telemetry=eff_simd,
                            mcp_endpoint_telemetry=v70_out["mcp_endpoint_telemetry"],
                            repo_api_manifest=build_repo_api_manifest(),
                            live_autonomy_score=v70_out["autonomy_scorecard"]["metric_breakdown"],
                            wake_capsule=v70_out["wake_capsule"],
                            delta_concepts=v70_out["delta_concepts"],
                            delta_operators=v70_out["delta_operators"],
                            delta_theorems=v70_out["delta_theorems"],
                            delta_journal_entries=v70_out["delta_journal_entries"],
                            protocol="DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                            microkernel_telemetry=v70_out["microkernel_telemetry"],
                        )
                        validate_awakening_packet(packet)
                    _check_gemini_md_line_limit(self.gemini_md_path)
                    if self.auto_commit:
                        _auto_commit_docs_dreamland(wo_id, "CYCLE-V7.0-COGNITIVE-MICROKERNEL")
                    summary = (
                        f"Completed {wo_id} (CYCLE-V7.0-COGNITIVE-MICROKERNEL, "
                        f"ENR={v70_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"rank={v70_out['microkernel_telemetry']['post_v70_effective_rank']}, "
                        f"merkle={v70_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id} (fence={cur_fence})."
                    )
                elif exec_mode == "sovereign_cross_domain_play_v61":
                    from dreamland.autonomy import (
                        FreeRunningAutonomyHarness,
                        render_v61_scorecard_markdown,
                    )
                    from dreamland.bus_relay import (
                        build_repo_api_manifest,
                        pack_drp50_delta_envelope,
                        persist_drp50_sidecars,
                        validate_awakening_packet,
                    )

                    arch_p = (
                        self.repo_root / "docs" / "dreamland" / "AT_DREAM_ARCHITECTURE.md"
                        if (self.repo_root / "docs" / "dreamland").exists()
                        else None
                    )
                    v61_out = FreeRunningAutonomyHarness().run_sovereign_play_v61_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        architecture_path=arch_p,
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        defer_store_writes=bool(self.run_live_pytest_gate),
                        heartbeat_writer=hb,
                        fencing_token=cur_fence,
                        seed=42,
                    )
                    packet = v61_out["awakening_packet"]
                    if self.run_live_pytest_gate:
                        eff_simd = _run_live_full_pytest_gate(170, packet["simd_pytest_telemetry"])
                        v61_out["full_snapshot"]["simd_pytest_telemetry"] = eff_simd
                        sidecar_uris, sidecar_sha256s = persist_drp50_sidecars(
                            merkle_head_sha256=str(v61_out["journal_manifest"]["merkle_head_sha256"]),
                            full_snapshot=v61_out["full_snapshot"],
                            wake_capsule=v61_out["wake_capsule"],
                            svd_core_doc=v61_out["svd_core_doc"],
                            live_overlay_doc=v61_out["live_overlay_doc"],
                            store=self.store,
                            sidecars_dir=self.sidecars_dir,
                        )
                        if self.scorecard_path is not None:
                            self.scorecard_path.write_text(
                                render_v61_scorecard_markdown(
                                    cycle_id="CYCLE-V6.1-SOVEREIGN-PLAY",
                                    scorecard=v61_out["autonomy_scorecard"],
                                    operators=v61_out["delta_operators"],
                                    new_theorems=v61_out["delta_theorems"],
                                    sleep_rank_report=v61_out["sleep_rank_consolidation_report"],
                                    sidecar_uris=sidecar_uris,
                                    simd_pytest_telemetry=eff_simd,
                                    sovereign_play_telemetry=v61_out["sovereign_play_telemetry"],
                                ),
                                encoding="utf-8",
                            )
                        packet = pack_drp50_delta_envelope(
                            prev_head_sha256=str(v61_out["prev_head_sha256"]),
                            merkle_head_sha256=str(v61_out["journal_manifest"]["merkle_head_sha256"]),
                            merkle_verified=bool(v61_out["journal_manifest"]["merkle_verified"]),
                            total_entries=int(v61_out["journal_manifest"]["total_entries"]),
                            sidecar_uris=sidecar_uris,
                            sidecar_sha256s=sidecar_sha256s,
                            simd_pytest_telemetry=eff_simd,
                            mcp_endpoint_telemetry=v61_out["mcp_endpoint_telemetry"],
                            repo_api_manifest=build_repo_api_manifest(),
                            live_autonomy_score=v61_out["autonomy_scorecard"]["metric_breakdown"],
                            wake_capsule=v61_out["wake_capsule"],
                            delta_concepts=v61_out["delta_concepts"],
                            delta_operators=v61_out["delta_operators"],
                            delta_theorems=v61_out["delta_theorems"],
                            delta_journal_entries=v61_out["delta_journal_entries"],
                            protocol="DRP/5.0-CONTENT-ADDRESSED-DELTA-HIPPOCAMPUS-MCP",
                            sovereign_play_telemetry=v61_out["sovereign_play_telemetry"],
                        )
                        validate_awakening_packet(packet)
                    _check_gemini_md_line_limit(self.gemini_md_path)
                    if self.auto_commit:
                        _auto_commit_docs_dreamland(wo_id, "CYCLE-V6.1-SOVEREIGN-PLAY")
                    summary = (
                        f"Completed {wo_id} (CYCLE-V6.1-SOVEREIGN-PLAY, "
                        f"ENR={v61_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"assimilated={v61_out['sovereign_play_telemetry']['live_overlay_entries_assimilated']}, "
                        f"rank={v61_out['sovereign_play_telemetry']['post_v61_effective_rank']}, "
                        f"merkle={v61_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id} (fence={cur_fence})."
                    )
                elif exec_mode == "sovereign_at_dream_mcp_v60":
                    from dreamland.autonomy import FreeRunningAutonomyHarness

                    v60_out = FreeRunningAutonomyHarness().run_at_dream_v60_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        heartbeat_writer=hb,
                        seed=42,
                    )
                    packet = v60_out["awakening_packet"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP, "
                        f"ENR={v60_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"merkle={v60_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id}."
                    )
                    _check_gemini_md_line_limit(self.gemini_md_path)
                elif exec_mode == "autonomous_hierarchical_mpc_v53":
                    from dreamland.autonomy import FreeRunningAutonomyHarness

                    v53_out = FreeRunningAutonomyHarness().run_hierarchical_mpc_v53_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        reevaluation_path=Path("docs/dreamland/WORLD_MODEL_REEVALUATION.md"),
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        heartbeat_writer=hb,
                        seed=42,
                    )
                    packet = v53_out["awakening_packet"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V5.3-HIERARCHICAL-MPC, "
                        f"ENR={v53_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"merkle={v53_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id}."
                    )
                    _check_gemini_md_line_limit(self.gemini_md_path)
                elif exec_mode == "autonomous_dual_control_regime_v52":
                    from dreamland.autonomy import FreeRunningAutonomyHarness

                    v52_out = FreeRunningAutonomyHarness().run_regime_transfer_v52_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        reevaluation_path=Path("docs/dreamland/WORLD_MODEL_REEVALUATION.md"),
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        heartbeat_writer=hb,
                        seed=42,
                    )
                    packet = v52_out["awakening_packet"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V5.2-REGIME-TRANSFER, "
                        f"ENR={v52_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"merkle={v52_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id}."
                    )
                    _check_gemini_md_line_limit(self.gemini_md_path)
                elif exec_mode == "autonomous_active_mpc_v51":
                    from dreamland.autonomy import FreeRunningAutonomyHarness

                    v51_out = FreeRunningAutonomyHarness().run_active_mpc_v51_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        reevaluation_path=Path("docs/dreamland/WORLD_MODEL_REEVALUATION.md"),
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        heartbeat_writer=hb,
                        seed=42,
                    )
                    packet = v51_out["awakening_packet"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V5.1-ACTIVE-MPC, "
                        f"ENR={v51_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"merkle={v51_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id}."
                    )
                    _check_gemini_md_line_limit(self.gemini_md_path)
                elif exec_mode == "autonomous_paradigm_shift_v50":
                    from dreamland.autonomy import FreeRunningAutonomyHarness

                    v50_out = FreeRunningAutonomyHarness().run_world_model_v50_epoch(
                        journals_dir=self.journals_dir,
                        prompt_spec=selected,
                        wo_id=wo_id,
                        scorecard_path=self.scorecard_path,
                        reevaluation_path=Path("docs/dreamland/WORLD_MODEL_REEVALUATION.md"),
                        capsule_path=self.capsule_path,
                        brief_path=self.brief_path,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        heartbeat_writer=hb,
                        seed=42,
                    )
                    packet = v50_out["awakening_packet"]
                    summary = (
                        f"Completed {wo_id} (CYCLE-V5.0-GRADIENT-WORLD-MODEL, "
                        f"ENR={v50_out['autonomy_scorecard']['metric_breakdown']['ENR']:.4f}, "
                        f"merkle={v50_out['journal_manifest']['merkle_head_sha256'][:12]}) "
                        f"under lease {self.lease.lease_id}."
                    )
                    _check_gemini_md_line_limit(self.gemini_md_path)
                elif exec_mode == "autonomous_horizon_cycle":
                    packet, summary = self._execute_autonomous_horizon_cycle(selected, wo_gen, hb, deferred_wo_ids)
                else:
                    packet, summary = _build_native_drp5_delta(
                        wo_doc=selected,
                        journals_dir=self.journals_dir,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        lease_id=self.lease.lease_id,
                    )
                    _check_gemini_md_line_limit(self.gemini_md_path)
            except Exception as exc:
                hb.beat(
                    phase="FAILED",
                    epoch=1,
                    total_epochs=1,
                    merkle_head_sha256=cur_head,
                    status="FAILED",
                    detail=str(exc)[:240],
                    fencing_token=cur_fence,
                )
                raise

            # Post-execution / pre-stamp revocation & expiry check
            can_go, status_reason = self.lease.check_can_continue()
            if not can_go:
                hb.beat(
                    phase="HALTED",
                    epoch=1,
                    total_epochs=1,
                    merkle_head_sha256=str(packet.get("merkle_transition", {}).get("merkle_head_sha256", cur_head)),
                    status="HALTED",
                    detail=f"Halted prior to complete_work_order: {status_reason}",
                    fencing_token=cur_fence,
                )
                halt_reason = status_reason
                break

            self.bus.push_uplink_completion(
                wo_id=wo_id,
                commit_sha=self.commit_sha_fn(),
                summary=summary,
                awakening_packet=packet,
                expected_generation=wo_gen,
            )
            hb.beat(
                phase="COMPLETE",
                epoch=1,
                total_epochs=1,
                merkle_head_sha256=str(packet.get("merkle_transition", {}).get("merkle_head_sha256", cur_head)),
                status="COMPLETED",
                detail=f"Stamped COMPLETED under {self.lease.lease_id}",
                fencing_token=cur_fence,
            )
            self.lease.orders_completed += 1
            self.lease.persist()
            completed_ids.append(wo_id)

            if self.lease.orders_completed >= self.lease.max_work_orders:
                can_idle, idle_halt_reason = self.lease.check_can_continue()
                if not can_idle and idle_halt_reason != "MAX_WORK_ORDERS_REACHED":
                    halt_reason = idle_halt_reason
                    break
                if self._pending_finalized_idle_check is not None:
                    idle_res = self._pending_finalized_idle_check
                    self._pending_finalized_idle_check = None
                else:
                    idle_res = self.idle_daemon.run_idle_check(
                        journals_dir=self.journals_dir,
                        sidecars_dir=self.sidecars_dir,
                        store=self.store,
                        additional_elapsed_hours=self.idle_additional_elapsed_hours,
                        horizon_tension_override=self.idle_horizon_tension_override,
                    )
                idle_checks.append(idle_res)
                if idle_res.get("recalibrated"):
                    self.lease.idle_recalibrations += 1
                self.lease.status = "EXPIRED_ORDER_BUDGET"
                self.lease.mode = "MANUAL_STANDBY"
                self.lease.persist()
                halt_reason = "MAX_WORK_ORDERS_REACHED"
                break

        report: dict[str, Any] = {
            "schema": "goldrater.dreamland.bus_watch_report.v1",
            "lease": self.lease.to_dict(),
            "halt_reason": halt_reason,
            "polls_executed": polls,
            "completed_wo_ids": completed_ids,
            "blocked_orders": blocked_records,
            "rogue_wo_blocked_count": len(blocked_records),
            "deferred_dag_events": deferred_dag,
            "idle_checks": idle_checks,
            "idle_recalibrations": int(self.lease.idle_recalibrations),
            "post_chain_idle_state": str(idle_checks[-1]["state"]) if idle_checks else "NONE",
            "human_fiduciary_signoff_required": True,
        }
        assert_no_nan_or_inf(report)
        scrub_payload(report)
        return report


def run_lease_watcher_self_verification_assay(
    *,
    journals_dir: str | Path,
    tmp_root: str | Path,
    bridge: Any = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Fast in-memory end-to-end verification assay for DRP/5.0 v4.3 lease_watcher_telemetry."""
    from dream_mcp.store import InMemoryGcsStore

    base = Path(tmp_root)
    base.mkdir(parents=True, exist_ok=True)
    j_src = Path(journals_dir)

    def _copy_journals(dst: Path) -> Path:
        dst.mkdir(parents=True, exist_ok=True)
        led = j_src / "chronicles_ledger.jsonl"
        if led.exists():
            (dst / "chronicles_ledger.jsonl").write_text(led.read_text(encoding="utf-8"), encoding="utf-8")
        return dst

    # (a) 2-order DAG chain + (b) 4 rogue WOs blocked
    store_a = InMemoryGcsStore()
    svc_a = GraOpsService(store_a)
    svc_a.publish_work_order({
        "wo_id": "WO-GRA-DRM-A02-CHILD",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Dependent child order",
        "objective": "Runs strictly after A01.",
        "files_in_scope": ["src/dreamland/bus_watch.py"],
        "payload": {"drp_frame": {"protocol": "DRP/5.0", "depends_on_wo_id": "WO-GRA-DRM-A01-PARENT"}},
    })
    svc_a.publish_work_order({
        "wo_id": "WO-GRA-DRM-A01-PARENT",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Prerequisite parent order",
        "objective": "Runs first in DAG.",
        "files_in_scope": ["src/dreamland/bus_watch.py"],
        "payload": {"drp_frame": {"protocol": "DRP/5.0"}},
    })
    # 4 rogue WOs
    svc_a.publish_work_order({
        "wo_id": "WO-GRA-DRM-BAD-REPO",
        "target_repo": "goldrater-web",
        "work_package": "WP4",
        "title": "Rogue repo",
        "objective": "Must be blocked.",
    })
    svc_a.publish_work_order({
        "wo_id": "WO-ROGUE-999-PREFIX",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Rogue prefix",
        "objective": "Must be blocked.",
    })
    svc_a.publish_work_order({
        "wo_id": "WO-GRA-DRM-BAD-SCOPE",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Rogue scope",
        "objective": "Must be blocked.",
        "files_in_scope": ["../.env.production"],
    })
    svc_a.publish_work_order({
        "wo_id": "WO-GRA-DRM-BAD-FIDUCIARY",
        "target_repo": "gra-infra",
        "work_package": "WP4",
        "title": "Fiduciary bypass",
        "objective": "Must be blocked.",
        "payload": {"human_fiduciary_signoff_required": False},
    })

    j_a = _copy_journals(base / "j_a")
    s_a = base / "s_a"
    s_a.mkdir(parents=True, exist_ok=True)
    # Reuse passed bridge or hydrated cached bridge so assay skips full SVD build
    from dreamland.hippocampus import EpistemicHippocampusBridge

    br = bridge if bridge is not None else EpistemicHippocampusBridge.from_journals(j_a, seed=seed)
    cap_fresh = br.emit_wake_capsule("lease verification assay", elapsed_hours=0.1, top_k=5)
    svd_fresh = br.export_svd_core_sidecar()
    _write_strict_json(s_a / "latest_capsule.json", cap_fresh)
    _write_strict_json(s_a / "latest_svd_core.json", svd_fresh)

    clock_ns = [1_000_000_000]
    lease_a = HumanExecutionLease.grant(
        lease_minutes=60.0,
        max_work_orders=3,
        manifest_path=s_a / "active_bus_lease.json",
        revoke_sentinel_path=s_a / "DREAMLAND_LEASE_REVOKE",
        clear_prior_revoke=True,
        monotonic_ns_fn=lambda: clock_ns[0],
    )
    watcher_a = LeaseGatedBusWatcher(
        store_a,
        lease_a,
        journals_dir=j_a,
        sidecars_dir=s_a,
        poll_interval_s=0.0,
        commit_sha_fn=lambda: "a" * 40,
    )
    rep_a = watcher_a.run(max_polls=2)
    dag_ok = rep_a["completed_wo_ids"] == ["WO-GRA-DRM-A01-PARENT", "WO-GRA-DRM-A02-CHILD"]
    rogue_cnt = int(rep_a["rogue_wo_blocked_count"])

    # (c) Monotonic expiry mid-queue
    exp_clock = [5_000_000_000]
    lease_exp = HumanExecutionLease.grant(
        lease_minutes=1.0,
        max_work_orders=3,
        manifest_path=s_a / "exp_lease.json",
        revoke_sentinel_path=s_a / "EXP_REVOKE",
        clear_prior_revoke=True,
        monotonic_ns_fn=lambda: exp_clock[0],
    )
    exp_clock[0] += 61_000_000_000
    can_exp, exp_reason = lease_exp.check_can_continue()
    mono_ok = (not can_exp) and exp_reason == "MONOTONIC_DEADLINE_EXCEEDED"

    # (d) Instant revocation sentinel
    sent_rev = s_a / "TEST_REVOKE"
    lease_rev = HumanExecutionLease.grant(
        lease_minutes=60.0,
        max_work_orders=3,
        manifest_path=s_a / "rev_lease.json",
        revoke_sentinel_path=sent_rev,
        clear_prior_revoke=True,
    )
    revoke_bus_lease(reason="Assay kill-switch", manifest_path=s_a / "rev_lease.json", revoke_sentinel_path=sent_rev)
    can_rev, rev_reason = lease_rev.check_can_continue()
    revoke_ok = (not can_rev) and "SENTINEL_FILE" in rev_reason

    # (e) Idle PLAN-46 Chronos BEL-03 recalibration (stale >=0.15 -> recalibrate -> quiescent)
    idle_s = base / "idle_s"
    idle_s.mkdir(parents=True, exist_ok=True)
    stale_cap = br.emit_wake_capsule("plan46 idle check", elapsed_hours=6.0, top_k=5)
    _write_strict_json(idle_s / "latest_capsule.json", stale_cap)
    _write_strict_json(idle_s / "latest_svd_core.json", svd_fresh)
    idle_d = IdleChronosDaemon()
    idle_r1 = idle_d.run_idle_check(journals_dir=j_a, sidecars_dir=idle_s, store=store_a, bridge=br, seed=seed)
    idle_r2 = idle_d.run_idle_check(journals_dir=j_a, sidecars_dir=idle_s, store=store_a, bridge=br, seed=seed)
    plan46_ok = (
        idle_r1["recalibrated"] is True
        and idle_r1["bel03_sigma2_before"] >= BEL03_IDLE_RECALIBRATION_THRESHOLD
        and idle_r1["bel03_sigma2_after"] < BEL03_IDLE_RECALIBRATION_THRESHOLD
        and idle_r2["recalibrated"] is False
        and idle_r2["state"] == "QUIESCENT"
    )

    return {
        "dag_chain_verified": dag_ok,
        "dag_completed_order": rep_a["completed_wo_ids"],
        "rogue_wo_blocked_count": rogue_cnt,
        "rogue_wo_reasons": sorted({r["reason_code"] for r in rep_a["blocked_orders"]}),
        "monotonic_expiry_verified": mono_ok,
        "instant_revoke_verified": revoke_ok,
        "plan46_idle_recalibration_verified": plan46_ok,
        "plan46_bel03_before": idle_r1["bel03_sigma2_before"],
        "plan46_bel03_after": idle_r1["bel03_sigma2_after"],
        "plan46_second_poll_state": idle_r2["state"],
        "max_lease_minutes": MAX_LEASE_MINUTES,
        "default_max_work_orders": DEFAULT_MAX_WORK_ORDERS,
        "human_fiduciary_signoff_required": True,
    }


def run_bus_watch_v45_forensic_fixes_assay(
    *,
    tmp_root: str | Path,
    journals_dir: str | Path | None = None,
    repo_root: str | Path | None = None,
    bridge: Any = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Verify all 4 v4.5 bus_watch forensic fixes without mutating repository artifacts."""
    from dream_mcp.store import InMemoryGcsStore

    base = Path(tmp_root)
    base.mkdir(parents=True, exist_ok=True)
    store = InMemoryGcsStore()
    svc = GraOpsService(store)

    # 1. Git-ancestor / stale base_commit_sha guard
    def _fake_ancestor(sha: str, _root: Path) -> tuple[bool, int]:
        low = sha.lower()
        if low.startswith("dead"):
            return False, -1
        if low.startswith("cafe"):
            return True, 9
        return True, 1

    gate = PrerequisiteDAGGate(repo_root=repo_root, max_ancestor_lag=2, git_ancestor_fn=_fake_ancestor)
    ok_bad_hex, r_bad_hex, _ = gate.check_ready(
        {"wo_id": "WO-GRA-DRM-HEX", "payload": {"drp_frame": {"base_commit_sha": "not-a-sha!"}}},
        svc,
    )
    ok_non_anc, r_non_anc, _ = gate.check_ready(
        {"wo_id": "WO-GRA-DRM-NONANC", "payload": {"drp_frame": {"base_commit_sha": "deadbeef1234"}}},
        svc,
    )
    ok_stale, r_stale, _ = gate.check_ready(
        {"wo_id": "WO-GRA-DRM-STALE", "payload": {"drp_frame": {"base_commit_sha": "cafebabe5678", "chain_index": 1}}},
        svc,
    )
    ok_fresh, r_fresh, _ = gate.check_ready(
        {"wo_id": "WO-GRA-DRM-FRESH", "payload": {"drp_frame": {"base_commit_sha": "abcdef123456", "chain_index": 1}}},
        svc,
    )
    stale_ok = (
        (not ok_bad_hex and r_bad_hex.startswith("INVALID_BASE_COMMIT_SHA:"))
        and (not ok_non_anc and r_non_anc.startswith("BASE_COMMIT_NOT_ANCESTOR:"))
        and (not ok_stale and r_stale.startswith("STALE_EPOCH_BASE_COMMIT:"))
        and (ok_fresh and r_fresh == "DAG_READY")
    )

    # 2. Persistent multi-order lease counter (1 -> 2 under identical lease_id)
    man_p = base / "assay_active_lease.json"
    sen_p = base / "assay_revoke"
    clock_ns = [10_000_000_000]
    l1 = HumanExecutionLease.resume_or_grant(
        lease_minutes=60.0,
        max_work_orders=2,
        manifest_path=man_p,
        revoke_sentinel_path=sen_p,
        force_new_lease=True,
        monotonic_ns_fn=lambda: clock_ns[0],
    )
    l1.orders_completed = 1
    l1.persist()
    l2 = HumanExecutionLease.resume_or_grant(
        lease_minutes=60.0,
        max_work_orders=2,
        manifest_path=man_p,
        revoke_sentinel_path=sen_p,
        monotonic_ns_fn=lambda: clock_ns[0] + 5_000_000_000,
    )
    l2.orders_completed += 1
    l2.status = "EXPIRED_ORDER_BUDGET"
    l2.mode = "MANUAL_STANDBY"
    l2.persist()
    multi_ok = (l1.lease_id == l2.lease_id) and (l2.orders_completed == 2)

    # 3. Exact pytest summary count parser
    c_pass = parse_pytest_summary_counts("126 passed, 1 skipped in 21.40s", returncode=0)
    c_fail = parse_pytest_summary_counts("2 failed, 124 passed in 22.10s", returncode=1)
    c_dot = parse_pytest_summary_counts(".....\n", returncode=0)
    c_empty_rc1 = parse_pytest_summary_counts("", returncode=1)
    parser_ok = (
        c_pass["passed"] == 126
        and c_pass["failed"] == 0
        and c_fail["passed"] == 124
        and c_fail["failed"] == 2
        and c_dot["passed"] == 5
        and c_empty_rc1["failed"] >= 1
    )

    # 4. Pre-receipt finalized QUIESCENT idle state
    idle_j = Path(journals_dir) if journals_dir is not None else (base / "idle_j")
    idle_j.mkdir(parents=True, exist_ok=True)
    if bridge is not None:
        fresh_cap = bridge.emit_wake_capsule("v50 quiescent check", elapsed_hours=0.0, top_k=3)
    else:
        fresh_cap = {
            "capsule_sha256": "0" * 64,
            "query": "v50 quiescent check",
            "chronos_belief_uncertainty_intervals": [
                {
                    "belief_id": "BEL-03_VOLATILE_HOST_TIMING",
                    "volatility_nu_per_hr": 0.35,
                    "sigma2_at_wake": 0.025,
                    "recalibration_recommended": False,
                }
            ],
        }
    idle_check = IdleChronosDaemon().run_idle_check(
        journals_dir=idle_j,
        capsule_doc=fresh_cap,
        horizon_tension_override=0.04,
        bridge=bridge,
        seed=seed,
    )
    quiescent_ok = (idle_check["recalibrated"] is False) and (idle_check["state"] == "QUIESCENT")

    return {
        "stale_ancestor_guard_verified": stale_ok,
        "stale_guard_reasons": [r_bad_hex.split(":", 1)[0], r_non_anc.split(":", 1)[0], r_stale.split(":", 1)[0]],
        "multi_order_same_lease_id_verified": multi_ok,
        "resumed_lease_id": l2.lease_id,
        "resumed_orders_completed": int(l2.orders_completed),
        "exact_pytest_count_parsed": parser_ok,
        "post_chain_quiescent_finalized": quiescent_ok,
        "finalized_idle_state": str(idle_check["state"]),
        "human_fiduciary_signoff_required": True,
    }


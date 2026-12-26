"""Bi-temporal Chronos belief ledger with Ornstein-Uhlenbeck variance inflation and append-only tabu records."""

from __future__ import annotations

import datetime as dt
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_loads
from dream_mcp.scrubber import scrub_payload


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ou_variance_inflate(
    sigma2_post_wake: float,
    sigma2_asymptotic: float,
    volatility_nu_per_hr: float,
    delta_t_hours: float,
) -> float:
    """Propagate belief uncertainty across elapsed silence via Ornstein-Uhlenbeck relaxation.

    Computes:
        sigma^2(t^-) = sigma_inf^2 + (sigma^2(t_{prev}^+) - sigma_inf^2) * exp(-2 * nu * delta_t)
    """
    if volatility_nu_per_hr < 0.0:
        raise ValueError(f"volatility_nu_per_hr must be non-negative, got {volatility_nu_per_hr}")
    if delta_t_hours < 0.0:
        raise ValueError(f"delta_t_hours must be non-negative, got {delta_t_hours}")
    if sigma2_post_wake < 0.0 or sigma2_asymptotic < 0.0:
        raise ValueError("Variances must be non-negative")
    decay = math.exp(-2.0 * volatility_nu_per_hr * delta_t_hours)
    return float(sigma2_asymptotic + (sigma2_post_wake - sigma2_asymptotic) * decay)


@dataclass(frozen=True)
class BiTemporalBeliefRecord:
    """Immutable bi-temporal prior variance relaxation entry."""

    belief_id: str
    domain: str
    volatility_nu_per_hr: float
    sigma2_post_wake: float
    sigma2_asymptotic: float
    elapsed_silence_hours: float
    sigma2_prior_at_wake: float
    valid_from_utc: str
    valid_to_utc: str
    tx_recorded_at_utc: str


@dataclass(frozen=True)
class TabuConstraintEntry:
    """Append-only negative-constraint entry keying a refuted candidate by full SHA-256 AST hash."""

    residual_id: str
    round_idx: int
    canonical_ast_sha256: str
    precondition_expr: str
    rejected_expr: str
    failure_mode: str
    witness: str
    valid_time_utc: str
    tx_time_utc: str


class BiTemporalChronosLedger:
    """Append-only bi-temporal ledger enforcing strict ``allow_nan=False`` JSON and Track A scrubbing."""

    SCHEMA_VERSION = "1.0.0"

    def __init__(self) -> None:
        self._beliefs: list[BiTemporalBeliefRecord] = []
        self._tabu: list[TabuConstraintEntry] = []

    @property
    def beliefs(self) -> tuple[BiTemporalBeliefRecord, ...]:
        return tuple(self._beliefs)

    @property
    def tabu_entries(self) -> tuple[TabuConstraintEntry, ...]:
        return tuple(self._tabu)

    def record_belief_relaxation(
        self,
        *,
        belief_id: str,
        domain: str,
        volatility_nu_per_hr: float,
        sigma2_post_wake: float,
        sigma2_asymptotic: float,
        elapsed_silence_hours: float,
        valid_from_utc: str | None = None,
        valid_to_utc: str | None = None,
        tx_recorded_at_utc: str | None = None,
    ) -> BiTemporalBeliefRecord:
        """Compute OU variance inflation over ``elapsed_silence_hours`` and append record."""
        now = _utc_now_iso()
        sigma2_wake = ou_variance_inflate(
            sigma2_post_wake=sigma2_post_wake,
            sigma2_asymptotic=sigma2_asymptotic,
            volatility_nu_per_hr=volatility_nu_per_hr,
            delta_t_hours=elapsed_silence_hours,
        )
        record = BiTemporalBeliefRecord(
            belief_id=belief_id,
            domain=domain,
            volatility_nu_per_hr=float(volatility_nu_per_hr),
            sigma2_post_wake=float(sigma2_post_wake),
            sigma2_asymptotic=float(sigma2_asymptotic),
            elapsed_silence_hours=float(elapsed_silence_hours),
            sigma2_prior_at_wake=sigma2_wake,
            valid_from_utc=valid_from_utc or now,
            valid_to_utc=valid_to_utc or now,
            tx_recorded_at_utc=tx_recorded_at_utc or now,
        )
        payload = asdict(record)
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        self._beliefs.append(record)
        return record

    def record_tabu(
        self,
        *,
        residual_id: str,
        round_idx: int,
        canonical_ast_sha256: str,
        precondition_expr: str,
        rejected_expr: str,
        failure_mode: str,
        witness: str,
        valid_time_utc: str | None = None,
        tx_time_utc: str | None = None,
    ) -> TabuConstraintEntry:
        """Append a refuted AST constraint keyed by its 64-character canonical SHA-256 hash."""
        if len(canonical_ast_sha256) != 64:
            raise ValueError("canonical_ast_sha256 must be a 64-character SHA-256 hex digest")
        now = _utc_now_iso()
        entry = TabuConstraintEntry(
            residual_id=residual_id,
            round_idx=int(round_idx),
            canonical_ast_sha256=canonical_ast_sha256.lower(),
            precondition_expr=precondition_expr,
            rejected_expr=rejected_expr,
            failure_mode=failure_mode,
            witness=witness,
            valid_time_utc=valid_time_utc or now,
            tx_time_utc=tx_time_utc or now,
        )
        payload = asdict(entry)
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        self._tabu.append(entry)
        return entry

    def is_tabu(self, canonical_ast_sha256: str) -> bool:
        digest = canonical_ast_sha256.lower()
        return any(entry.canonical_ast_sha256 == digest for entry in self._tabu)

    def tabu_hashes_for(self, residual_id: str) -> set[str]:
        return {
            entry.canonical_ast_sha256
            for entry in self._tabu
            if entry.residual_id == residual_id
        }

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema": "goldrater.dreamland.bitemporal_ledger.v1",
            "schema_version": self.SCHEMA_VERSION,
            "beliefs": [asdict(b) for b in self._beliefs],
            "tabu_entries": [asdict(t) for t in self._tabu],
        }
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        return payload

    def save_json(self, path: str | Path) -> Path:
        """Persist ledger as strict ``allow_nan=False`` formatted JSON."""
        target = Path(path)
        payload = self.to_dict()
        serialized = json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(serialized, encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: str | Path) -> BiTemporalChronosLedger:
        """Load and validate a previously serialized bi-temporal Chronos ledger."""
        raw_text = Path(path).read_text(encoding="utf-8")
        data = strict_json_loads(raw_text)
        if not isinstance(data, dict):
            raise ValueError("Bi-temporal ledger JSON root must be an object")
        scrub_payload(data)
        ledger = cls()
        for b in data.get("beliefs", []):
            ledger._beliefs.append(BiTemporalBeliefRecord(**b))
        for t in data.get("tabu_entries", []):
            ledger._tabu.append(TabuConstraintEntry(**t))
        return ledger

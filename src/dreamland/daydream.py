"""Daydream facade & v19.4.0 dry-run theorem-ID de-collision helpers.

Re-exports ``AutonomousDaydreamEngine`` from ``dreamland.daydream_engine`` and adds
``extract_max_persisted_conj_id`` (parses numeric ``CONJ-AUTO-<N>`` suffixes instead of
using ``len(theorems)``, which undercounts whenever ``CONJ-AUTO-116`` is unminted),
``format_daydream_theorem_id`` (prefixes ``DD-DRYRUN-CONJ-`` on dry runs and skips ``116``),
and ``verify_daydream_id_decollision``.
"""

from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

from dreamland.daydream_engine import (
    AGENDA_ORIGIN_DAYDREAM,
    AutonomousDaydreamEngine,
    DAYDREAM_COMBINATORS,
    generate_daydream_bidir_clock_skew_stream,
    generate_daydream_cross_ratio_stream,
    generate_daydream_kalman_joseph_stream,
    harvest_live_linux_host_observables,
    refute_daydream_pre_embodiment_mirages,
)

RESERVED_CONJ_ID_NUM = 116
_CONJ_NUM_RE = re.compile(r"^CONJ-AUTO-(\d+)$", re.IGNORECASE)


def _scan_obj_for_conj_nums(obj: Any, out: set[int]) -> None:
    if obj is None:
        return
    if isinstance(obj, str):
        m = _CONJ_NUM_RE.match(obj.strip())
        if m:
            out.add(int(m.group(1)))
        return
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            if isinstance(k, str):
                m = _CONJ_NUM_RE.match(k.strip())
                if m:
                    out.add(int(m.group(1)))
            if k in {"theorem_id", "id"} and isinstance(v, str):
                m = _CONJ_NUM_RE.match(v.strip())
                if m:
                    out.add(int(m.group(1)))
            elif k in {"theorem_index", "theorem_taste_index", "endogenous_theorems", "theorems"}:
                _scan_obj_for_conj_nums(v, out)
        return
    if isinstance(obj, Sequence) and not isinstance(obj, (bytes, bytearray)):
        for item in obj:
            tid = getattr(item, "theorem_id", None)
            if isinstance(tid, str):
                _scan_obj_for_conj_nums(tid, out)
            else:
                _scan_obj_for_conj_nums(item, out)


def extract_max_persisted_conj_id(*sources: Any, floor: int = 107) -> int:
    """Return max numeric suffix across persisted CONJ-AUTO-<N> entries (never len(theorems))."""
    nums: set[int] = set()
    for src in sources:
        _scan_obj_for_conj_nums(src, nums)
    return max([int(floor)] + list(nums))


def format_daydream_theorem_id(num: int, *, dry_run: bool = True) -> str:
    """Format a Daydream theorem ID, skipping reserved 116 and prefixing dry-runs."""
    n = int(num)
    if n == RESERVED_CONJ_ID_NUM:
        n += 1
    if dry_run:
        return f"DD-DRYRUN-CONJ-{n:02d}"
    return f"CONJ-AUTO-{n:02d}"


def verify_daydream_id_decollision(
    *,
    persisted_theorem_ids: Sequence[str],
    dry_run_theorem_ids: Sequence[str],
) -> dict[str, Any]:
    """Assert zero overlap between dry-run Daydream theorem IDs and persisted CONJ-AUTO-* IDs."""
    persisted_set = {str(x).strip() for x in persisted_theorem_ids if str(x).strip()}
    dry_set = {str(x).strip() for x in dry_run_theorem_ids if str(x).strip()}
    collisions = sorted(persisted_set & dry_set)
    reserved_hit = "CONJ-AUTO-116" in dry_set or "CONJ-AUTO-116" in persisted_set
    all_prefixed = bool(dry_set) and all(x.startswith("DD-DRYRUN-CONJ-") for x in dry_set)
    ok = bool(len(collisions) == 0 and (not reserved_hit) and all_prefixed)
    return {
        "ok": ok,
        "daydream_id_collision_resolved": ok,
        "collisions": collisions,
        "reserved_116_hit": reserved_hit,
        "all_dry_run_prefixed": all_prefixed,
    }


__all__ = [
    "AGENDA_ORIGIN_DAYDREAM",
    "AutonomousDaydreamEngine",
    "DAYDREAM_COMBINATORS",
    "RESERVED_CONJ_ID_NUM",
    "extract_max_persisted_conj_id",
    "format_daydream_theorem_id",
    "generate_daydream_bidir_clock_skew_stream",
    "generate_daydream_cross_ratio_stream",
    "generate_daydream_kalman_joseph_stream",
    "harvest_live_linux_host_observables",
    "refute_daydream_pre_embodiment_mirages",
    "verify_daydream_id_decollision",
]

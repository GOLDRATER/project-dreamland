"""Project Dreamland v18.5.0 — Nocturnal Odyssey & Wave-II Marathon Facade (PLAN-94).

Thin zero-eager-dependency facade exposing the v18.5.0 Wave-II Nocturnal Marathon
orchestrator, Z3 overnight hypervisor, and generation-aware GCS soak reader.
"""

from __future__ import annotations

from typing import Any


def __getattr__(name: str) -> Any:
    if name in {
        "MARATHON_PROFILES",
        "MARATHON_RECEIPT_SCHEMA",
        "MAX_MARATHON_WALL_MINUTES",
        "Wave2NocturnalMarathonHarness",
        "WhitenedTW1QuiescenceTracker",
        "Z3NocturnalMarathonGate",
        "read_latest_nocturnal_soak_receipt",
        "render_wave2_marathon_postcard_markdown",
        "run_wave2_marathon_mutant_kill_audit",
        "run_wave2_marathon_v185_audit",
    }:
        from dreamland import wave2_nocturnal_marathon as _m

        return getattr(_m, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def hydrate_nocturnal_postcard_from_sidecars(
    payload: dict[str, Any],
    *,
    repo_root: str | None = None,
    merkle_head_sha256: str | None = None,
    total_theorems_indexed: int | None = None,
) -> dict[str, Any]:
    """Hydrate top-level and nested morning_postcard head/count fields from sidecars or explicit overrides."""
    import json
    import re
    from pathlib import Path

    root = Path(repo_root).resolve() if repo_root else Path(__file__).resolve().parents[2]
    eff_head = str(merkle_head_sha256 or "").strip()
    eff_count = int(total_theorems_indexed) if total_theorems_indexed is not None else 0

    cap_path = root / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    if cap_path.is_file():
        try:
            cap_doc = json.loads(cap_path.read_text(encoding="utf-8"))
            if not eff_head:
                eff_head = str(cap_doc.get("journal_merkle_head_sha256") or cap_doc.get("merkle_head_sha256") or "").strip()
            if eff_count <= 0:
                tidx = cap_doc.get("theorem_index") or cap_doc.get("theorem_taste_index") or []
                eff_count = int(cap_doc.get("total_theorems_indexed") or len(tidx) or 0)
        except Exception:
            pass

    if eff_head:
        payload["merkle_head_sha256"] = eff_head
    if eff_count > 0:
        payload["total_theorems_indexed"] = max(int(payload.get("total_theorems_indexed") or 0), eff_count)
    pc = payload.get("morning_postcard")
    if isinstance(pc, dict):
        if eff_head:
            pc["merkle_head_sha256"] = eff_head
        if eff_count > 0:
            pc["total_theorems_indexed"] = max(int(pc.get("total_theorems_indexed") or 0), eff_count)
        md = pc.get("markdown")
        if isinstance(md, str) and eff_count > 0:
            pc["markdown"] = re.sub(
                r"total_theorems_indexed\s*=\s*\d+",
                f"total_theorems_indexed = {int(pc['total_theorems_indexed'])}",
                md,
            )
    return payload


__all__ = [
    "MARATHON_PROFILES",
    "MARATHON_RECEIPT_SCHEMA",
    "MAX_MARATHON_WALL_MINUTES",
    "Wave2NocturnalMarathonHarness",
    "WhitenedTW1QuiescenceTracker",
    "Z3NocturnalMarathonGate",
    "hydrate_nocturnal_postcard_from_sidecars",
    "read_latest_nocturnal_soak_receipt",
    "render_wave2_marathon_postcard_markdown",
    "run_wave2_marathon_mutant_kill_audit",
    "run_wave2_marathon_v185_audit",
]

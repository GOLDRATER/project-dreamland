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


__all__ = [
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
]

"""Project Dreamland v23.2.0 — Read-Only Reality Transducer Isolation Helpers (PLAN-108).

Enforces ``auto_commit_overlay=False`` as the safe default for read-only MCP transducer probes
so inspecting physical/silicon status never bumps ``dreamland/live_overlay/overlay_state.json``
generation unless the caller explicitly requests ``auto_commit_overlay=True``.
"""

from __future__ import annotations

from typing import Any, Mapping

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload

DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY = False


def resolve_transducer_auto_commit(args: Mapping[str, Any] | None) -> bool:
    """Resolve ``auto_commit_overlay`` defaulting strictly to ``False`` for read-only probes."""
    if not isinstance(args, Mapping) or "auto_commit_overlay" not in args:
        return DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY
    val = args.get("auto_commit_overlay")
    if val is None:
        return DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY
    return bool(val)


def verify_readonly_transducer_zero_overlay_bump() -> dict[str, Any]:
    """Verify default MCP transducer/wake calls produce 0 overlay generation bumps while explicit True commits."""
    from dream_mcp.server import DreamMcpService
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.at_dream import AtDreamSovereignEngine, AtomicOverlayStore

    raw = InMemoryGcsStore()
    scoped = DreamScopedStore(raw)
    overlay_blob = "dreamland/live_overlay/overlay_state.json"
    ov_store = AtomicOverlayStore(state_store=scoped)
    scoped.write_json(
        overlay_blob,
        {
            "schema": "dreamland.live_overlay.v1",
            "calibrated_at_utc": "2025-01-01T00:00:00Z",
            "last_interaction_epoch_s": 0.0,
            "posterior_sigma2_overrides": {"BEL-03_VOLATILE_HOST_TIMING": 0.30},
            "sparks": [],
            "overlay_memories": [],
        },
    )
    gen_before = scoped.get_generation(overlay_blob)

    eng = AtDreamSovereignEngine(overlay_store=ov_store)
    svc = DreamMcpService(store=scoped, engine=eng)

    r_default = svc.call_tool(
        "dream_reality_transducer",
        {"elapsed_hours_override": 24.0},
    )
    gen_after_default = scoped.get_generation(overlay_blob)

    r_wake = svc.call_tool(
        "dream_wake_recall",
        {"query": "read-only isolation probe", "top_k": 3},
    )
    gen_after_wake = scoped.get_generation(overlay_blob)

    r_explicit = svc.call_tool(
        "dream_reality_transducer",
        {"elapsed_hours_override": 24.0, "auto_commit_overlay": True},
    )
    gen_after_explicit = scoped.get_generation(overlay_blob)

    zero_bump_ok = (gen_after_default == gen_before) and (gen_after_wake == gen_before)
    explicit_ok = gen_after_explicit == gen_before + 1
    def_persisted = bool((r_default.get("chronos_bel03_recalibration") or {}).get("persisted_to_overlay", False))
    exp_persisted = bool((r_explicit.get("chronos_bel03_recalibration") or {}).get("persisted_to_overlay", False))
    out = {
        "ok": bool(
            zero_bump_ok
            and explicit_ok
            and (not def_persisted)
            and exp_persisted
            and bool(r_wake.get("mode"))
        ),
        "default_auto_commit_overlay": DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY,
        "overlay_gen_before": int(gen_before),
        "overlay_gen_after_default_transducer": int(gen_after_default),
        "overlay_gen_after_wake_recall": int(gen_after_wake),
        "overlay_gen_after_explicit_commit": int(gen_after_explicit),
        "readonly_transducer_zero_overlay_bump_verified": bool(zero_bump_ok and explicit_ok),
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY",
    "resolve_transducer_auto_commit",
    "verify_readonly_transducer_zero_overlay_bump",
]

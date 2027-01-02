#!/usr/bin/env python3
"""Deterministic Antigravity 2.0 lifecycle hook gate for Project Dreamland v24.2.0 (`PLAN-111`).

Reads strict camelCase protojson from stdin for `--event PreToolUse|PostToolUse|Stop` and emits
valid camelCase protojson to stdout (exit code 0). Also exports `evaluate_hook_event()` for
deterministic in-process verification by `subagent_orchestrator.verify_workspace_subagents_and_hooks`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Mapping

_FALLBACK_K0_SUFFIXES: tuple[str, ...] = (
    "src/dreamland/autopoietic_upgrader.py",
    "src/dreamland/lean4_proof_kernel.py",
    "src/dreamland/epistemic_humility.py",
    "src/dreamland/dream_bus.py",
    "src/dreamland/l4_gpu_runner.py",
    "src/dreamland/rational_matrix_proof.py",
    "src/dream_mcp/scrubber.py",
    "src/dream_mcp/json_strict.py",
)

_SUNSET_2027_RE = re.compile(
    r"(?:\bgoogle[-_]generativeai\b|\bvertexai\.(?:generative_models|preview)\b|\b(?:google[-_])?jules(?:[-_]sdk|[-_]cli)?\b|\bgemini[-_]cli\b|\bfirebase[-_]studio[-_]idx\b|\bproject[-_]idx\b)",
    re.IGNORECASE,
)
_SECRET_SCRUB_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "[REDACTED_GCP_KEY]"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{16,}"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"https?://drive\.google\.com/[^\s\"'>]+"), "[REDACTED_DRIVE_URL]"),
)


def _k0_module_suffixes() -> tuple[str, ...]:
    try:
        from dreamland.autopoietic_upgrader import K0_CONSTITUTIONAL_MODULES

        return tuple(str(p).replace("\\", "/") for p in K0_CONSTITUTIONAL_MODULES)
    except Exception:
        return _FALLBACK_K0_SUFFIXES


def _scrub_result_text(raw_text: str) -> str:
    txt = str(raw_text or "")
    try:
        from dream_mcp.scrubber import scrub_text

        txt = scrub_text(txt)
    except Exception:
        pass
    for pat, repl in _SECRET_SCRUB_PATTERNS:
        txt = pat.sub(repl, txt)
    return txt


def evaluate_hook_event(event_name: str, payload: Mapping[str, Any] | None) -> dict[str, Any]:
    """Evaluate a PreToolUse, PostToolUse, or Stop hook payload deterministically."""
    ev = str(event_name or "").strip()
    body = payload if isinstance(payload, Mapping) else {}

    if ev == "PreToolUse":
        tc = body.get("toolCall") if isinstance(body.get("toolCall"), Mapping) else {}
        args = tc.get("args") if isinstance(tc.get("args"), Mapping) else {}
        target_file = str(args.get("TargetFile") or args.get("target_file") or "").replace("\\", "/")
        if target_file:
            k0_list = _k0_module_suffixes()
            if any(target_file.endswith(mod) or target_file == mod for mod in k0_list):
                if os.environ.get("DREAMLAND_CUSTODIAN_K0_OVERRIDE") != "1":
                    return {
                        "decision": "deny",
                        "reason": (
                            f"Blocked edit to K0 constitutional module ({target_file}); "
                            "set DREAMLAND_CUSTODIAN_K0_OVERRIDE=1 for authorized custodian work."
                        ),
                    }

        cmd_line = str(args.get("CommandLine") or args.get("command") or "")
        if cmd_line:
            if _SUNSET_2027_RE.search(cmd_line):
                return {
                    "decision": "deny",
                    "reason": "Blocked 2027 Google Sunset SDK/CLI invocation by Dreamland governance hook.",
                }
            if "--profile gpu-l4" in cmd_line or "--profile=gpu-l4" in cmd_line:
                has_env_gate = (
                    "DREAMLAND_ALLOW_PAID_L4_EXECUTION=1" in cmd_line
                    or os.environ.get("DREAMLAND_ALLOW_PAID_L4_EXECUTION") == "1"
                )
                if not has_env_gate:
                    return {
                        "decision": "deny",
                        "reason": "Blocked unescrowed paid gpu-l4 run without DREAMLAND_ALLOW_PAID_L4_EXECUTION=1.",
                    }
        return {"decision": "allow"}

    if ev == "PostToolUse":
        raw_val = body.get("rawResult")
        if raw_val is None:
            raw_val = body.get("result")
        if raw_val is None:
            return {}
        raw_str = raw_val if isinstance(raw_val, str) else json.dumps(raw_val, allow_nan=False)
        cleaned = _scrub_result_text(raw_str)
        return {"overwriteResult": cleaned}

    if ev == "Stop":
        if bool(body.get("continuationActive")):
            return {"decision": "allow"}
        try:
            escrow_usd = float(body.get("activeEscrowReservedUsd") or 0.0)
        except (TypeError, ValueError):
            escrow_usd = 0.0
        if escrow_usd > 0.0:
            return {
                "decision": "continue",
                "reason": (
                    f"Unsettled Tier-2 L4 escrow ({escrow_usd:.4f} USD) remains reserved; "
                    "reconcile escrow to $0.00 before halting."
                ),
            }
        return {"decision": "allow"}

    return {"decision": "allow"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dreamland v24.2.0 Antigravity 2.0 hook gate")
    parser.add_argument("--event", required=True, choices=["PreToolUse", "PostToolUse", "Stop"])
    args = parser.parse_args(argv)
    raw = sys.stdin.read().strip()
    payload: dict[str, Any] = {}
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                payload = parsed
        except Exception:
            payload = {}
    out = evaluate_hook_event(args.event, payload)
    sys.stdout.write(json.dumps(out, allow_nan=False) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

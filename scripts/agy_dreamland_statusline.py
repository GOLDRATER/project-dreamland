#!/usr/bin/env python3
"""Sub-15ms zero-network CLI `/statusline` emitter & scrubbed `antigravity://` deep-link builder.

Strictly stdlib-only (no numpy/scipy/z3/dreamland top-level imports) so cold execution
remains lightweight and offline at $0.00 spend.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "[REDACTED_GCP_KEY]"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{16,}"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"https?://drive\.google\.com/[^\s\"'>]+"), "[REDACTED_DRIVE_URL]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[REDACTED_EMAIL]"),
)
_MAX_DEEPLINK_PROMPT_CHARS = 1024


def scrub_deeplink_prompt(raw_prompt: str) -> str:
    txt = str(raw_prompt or "")
    for pat, repl in _SECRET_PATTERNS:
        txt = pat.sub(repl, txt)
    txt = " ".join(txt.split())
    return txt[:_MAX_DEEPLINK_PROMPT_CHARS]


def build_scrubbed_antigravity_deeplink(prompt: str, *, workspace: str = "") -> str:
    cleaned = scrub_deeplink_prompt(prompt)
    params: dict[str, str] = {"prompt": cleaned}
    if workspace:
        params["workspace"] = scrub_deeplink_prompt(workspace)
    return "antigravity://open?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def emit_statusline_payload(*, repo_root: str | Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter_ns()
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[1]
    cap_path = root / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    version = "24.3.0"
    theorems = 150
    rank = 0
    merkle12 = "unknown"
    conj116 = "RESERVED_UNMINTED"
    if cap_path.is_file():
        try:
            raw_txt = cap_path.read_text(encoding="utf-8")
            doc = json.loads(raw_txt)
            if isinstance(doc, dict):
                sc = doc.get("autonomy_scorecard_summary") if isinstance(doc.get("autonomy_scorecard_summary"), dict) else {}
                theorems = int(sc.get("total_theorems_indexed") or len(doc.get("theorem_index") or []) or theorems)
                rank = int(sc.get("effective_svd_rank") or 0)
                merkle12 = str(doc.get("journal_merkle_head_sha256") or "unknown")[:12]
                if sc.get("conj_auto_116_reserved_unminted") is False:
                    conj116 = "GRADUATED"
        except Exception:
            pass
    elapsed_ms = round((time.perf_counter_ns() - t0) / 1e6, 3)
    line = f"Dream v{version} | thm={theorems} | rank={rank} | mk={merkle12} | C116={conj116} | L4=$0.00"
    return {
        "ok": True,
        "statusline": line,
        "version": version,
        "total_theorems_indexed": theorems,
        "effective_svd_rank": rank,
        "merkle12": merkle12,
        "conj_auto_116_status": conj116,
        "l4_spend_usd": 0.0,
        "network_calls": 0,
        "elapsed_ms": elapsed_ms,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dreamland zero-network CLI /statusline")
    parser.add_argument("--json", action="store_true", default=False)
    parser.add_argument("--deeplink-prompt", default="")
    args = parser.parse_args(argv)
    if args.deeplink_prompt:
        sys.stdout.write(build_scrubbed_antigravity_deeplink(args.deeplink_prompt) + "\n")
        return 0
    rep = emit_statusline_payload()
    if args.json:
        sys.stdout.write(json.dumps(rep, sort_keys=True, allow_nan=False) + "\n")
    else:
        sys.stdout.write(rep["statusline"] + "\n")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    raise SystemExit(main())

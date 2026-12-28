#!/usr/bin/env python3
"""Executable wrapper for Project Dreamland v17.0 Outbound Pub/Sub + GCS -> `agy -p` Auto-Dispatcher."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from dreamland.agy_dispatcher import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())

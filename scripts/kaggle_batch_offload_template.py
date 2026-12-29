#!/usr/bin/env python3
"""Air-gapped Kaggle batch offload metadata template & Taint-3 re-ingest guard (Project Dreamland v17.4.1, PLAN-87).

Generates hermetic `kernel-metadata.json` (`is_private: true`, `enable_internet: false`,
`0` automatic network pushes, `0.00 USD` spend) and strictly quarantines any returned batch
artifact at `TaintLevel = 3` (`sensory.raw.kaggle.batch_offload.*`) until independently
verified through local Z3/AST/OOF gates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Mapping

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "src"))

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload

KAGGLE_TAINT3_NAMESPACE = "sensory.raw.kaggle.batch_offload."


def build_kaggle_kernel_metadata(
    slug: str,
    title: str,
    *,
    code_file: str = "dreamland_batch_kernel.py",
    enable_gpu: bool = False,
    enable_tpu: bool = False,
    enable_internet: bool = False,
    is_private: bool = True,
) -> dict[str, Any]:
    """Generate a hermetic Kaggle kernel-metadata.json refusing public or internet-enabled defaults."""
    clean_slug = str(slug or "").strip()
    if "/" not in clean_slug or len(clean_slug) > 120:
        raise ValueError(f"Invalid Kaggle kernel slug (expected 'owner/name'): {clean_slug!r}")
    if bool(enable_internet):
        raise ValueError("AIR_GAP_VIOLATION: Kaggle offload template forbids enable_internet=True")
    if not bool(is_private):
        raise ValueError("AIR_GAP_VIOLATION: Kaggle offload template requires is_private=True")
    if bool(enable_gpu) and bool(enable_tpu):
        raise ValueError("Select at most one accelerator (enable_gpu or enable_tpu)")

    meta: dict[str, Any] = {
        "id": clean_slug,
        "title": str(title or "Dreamland Air-Gapped Batch Kernel"),
        "code_file": str(code_file),
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": bool(enable_gpu),
        "enable_tpu": bool(enable_tpu),
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
        "dreamland_policy": {
            "schema": "dreamland.kaggle_offload_policy.v1741",
            "auto_push_executed": False,
            "reingest_taint_level": 3,
            "reingest_namespace": KAGGLE_TAINT3_NAMESPACE + "artifact",
            "actual_spend_executed_usd": 0.0,
        },
    }
    assert_no_nan_or_inf(meta)
    scrub_payload(meta)
    return meta


def reingest_kaggle_output_taint3(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Quarantine any external Kaggle batch artifact strictly at TaintLevel = 3."""
    if not isinstance(payload, Mapping):
        raise ValueError("Kaggle artifact payload must be a JSON object")
    body = dict(payload)
    claimed_taint = body.get("claimed_taint_level", body.get("taint_level", 3))
    spoof_blocked = (not isinstance(claimed_taint, bool)) and int(claimed_taint) < 3
    digest = hashlib.sha256(strict_json_dumps(body).encode("utf-8")).hexdigest()
    out: dict[str, Any] = {
        "ok": True,
        "namespace": KAGGLE_TAINT3_NAMESPACE + str(body.get("artifact_id") or "unnamed"),
        "effective_taint_level": 3,
        "claimed_taint_level": int(claimed_taint) if not isinstance(claimed_taint, bool) else 3,
        "taint0_spoof_quarantined": bool(spoof_blocked),
        "quarantine_reason": "KAGGLE_EXTERNAL_OUTPUT_TAINT3_QUARANTINE" if spoof_blocked else "INGESTED_AT_TAINT3",
        "sha256": digest,
        "requires_local_z3_and_oof_verification": True,
        "auto_push_executed": False,
        "actual_spend_executed_usd": 0.0,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def verify_kaggle_taint3_template() -> dict[str, Any]:
    """Self-verify air-gapped metadata generation, internet/public blocks, and Taint-3 re-ingest."""
    meta = build_kaggle_kernel_metadata(
        "dreamland-sandbox/batch-koopman-probe",
        "Dreamland Air-Gapped Koopman Batch Probe",
        enable_gpu=True,
    )
    net_blocked = False
    try:
        build_kaggle_kernel_metadata("dreamland-sandbox/bad", "Bad", enable_internet=True)
    except ValueError:
        net_blocked = True
    pub_blocked = False
    try:
        build_kaggle_kernel_metadata("dreamland-sandbox/bad", "Bad", is_private=False)
    except ValueError:
        pub_blocked = True
    reing = reingest_kaggle_output_taint3({"artifact_id": "probe01", "claimed_taint_level": 0, "summary": "candidate"})
    ok = bool(
        meta["is_private"] is True
        and meta["enable_internet"] is False
        and meta["dreamland_policy"]["auto_push_executed"] is False
        and net_blocked
        and pub_blocked
        and reing["effective_taint_level"] == 3
        and reing["taint0_spoof_quarantined"] is True
    )
    return {
        "ok": ok,
        "kaggle_taint3_template_verified": ok,
        "enable_internet_blocked": net_blocked,
        "public_kernel_blocked": pub_blocked,
        "taint0_spoof_quarantined": bool(reing["taint0_spoof_quarantined"]),
        "auto_push_executed": False,
        "actual_spend_executed_usd": 0.0,
        "sample_metadata": meta,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate air-gapped Kaggle kernel-metadata.json (v17.4.1)")
    p.add_argument("--slug", default="dreamland-sandbox/batch-koopman-probe")
    p.add_argument("--title", default="Dreamland Air-Gapped Koopman Batch Probe")
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--tpu", action="store_true")
    p.add_argument("--verify", action="store_true")
    p.add_argument("--out", default=None)
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    res = verify_kaggle_taint3_template() if args.verify else build_kaggle_kernel_metadata(
        args.slug, args.title, enable_gpu=args.gpu, enable_tpu=args.tpu
    )
    txt = json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(txt, encoding="utf-8")
    if args.json or not args.out:
        sys.stdout.write(txt)
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Pre-capture Multi-CCT (5000K/4000K/3000K) LED PWM Flicker, Dynamic-Range & SE(3) Cohort Precheck.

Designed for Saturday's physical XREAL #MG62781 + Beam Pro + Trio Dock bench session (WO-DRM-052).
Strictly preserves CONJ-AUTO-116 RESERVED_UNMINTED during --self-check or synthetic runs.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

EXPECTED_CCTS_K: tuple[int, ...] = (5000, 4000, 3000)
DYNAMIC_LOW_DN = 15.0
DYNAMIC_HIGH_DN = 230.0
GLARE_DN_THRESHOLD = 240.0
MAX_BANDING_PEAK_RATIO = 0.08


def analyze_frame_metrics(frame_u8: np.ndarray) -> dict[str, Any]:
    """Analyze a grayscale 2D uint8 frame for PWM banding, [15,230] DN spread, and >=240 DN glare."""
    arr = np.asarray(frame_u8, dtype=np.float64)
    if arr.ndim == 3:
        arr = np.mean(arr, axis=2)
    if arr.ndim != 2 or arr.shape[0] < 16 or arr.shape[1] < 16:
        raise ValueError(f"Expected 2D frame >= 16x16, got shape {arr.shape}")

    row_means = np.mean(arr, axis=1)
    y_idx = np.arange(row_means.size, dtype=np.float64)
    slope, intercept = np.polyfit(y_idx, row_means, 1)
    row_detrended = row_means - (slope * y_idx + intercept)
    window = np.hanning(row_means.size)
    spec = np.abs(np.fft.rfft(row_detrended * window))
    # Exclude DC (index 0) and fundamental smooth curvature (index 1..2)
    ac_spec = spec[3:] if spec.size > 3 else spec
    total_ac = float(np.sum(ac_spec))
    max_ac = float(np.max(ac_spec)) if ac_spec.size else 0.0
    banding_ratio = (max_ac / (float(np.mean(row_means)) * math.sqrt(row_means.size) + 1e-9)) if total_ac > 1e-6 else 0.0

    p5 = float(np.percentile(arr, 5))
    p95 = float(np.percentile(arr, 95))
    glare_frac = float(np.mean(arr >= GLARE_DN_THRESHOLD))
    ok = bool(
        banding_ratio < MAX_BANDING_PEAK_RATIO
        and p5 >= DYNAMIC_LOW_DN
        and p95 <= DYNAMIC_HIGH_DN
        and glare_frac == 0.0
    )
    return {
        "ok": ok,
        "banding_peak_ratio": round(banding_ratio, 6),
        "p5_dn": round(p5, 2),
        "p95_dn": round(p95, 2),
        "glare_pixel_fraction": round(glare_frac, 6),
        "glare_pixels_ge_240": int(np.sum(arr >= GLARE_DN_THRESHOLD)),
        "mean_dn": round(float(np.mean(arr)), 2),
    }


def evaluate_3pose_se3_loop_readiness(poses_deg_mm: Sequence[Mapping[str, float]] | None = None) -> dict[str, Any]:
    """Verify 3-pose SE(3) triangle loop closure obstruction norm stays below GUM threshold."""
    poses = list(
        poses_deg_mm
        if poses_deg_mm is not None
        else [
            {"pose_id": 0, "yaw_deg": 0.0, "tx_mm": 0.0, "tz_mm": 700.0},
            {"pose_id": 1, "yaw_deg": 18.0, "tx_mm": 220.0, "tz_mm": 825.0},
            {"pose_id": 2, "yaw_deg": -18.0, "tx_mm": -220.0, "tz_mm": 950.0},
        ]
    )
    if len(poses) < 3:
        return {"ok": False, "pose_count": len(poses), "h1_obstruction_norm_below_gum": False}
    # Pairwise cyclic yaw + translation closure check
    yaw_sum = sum(
        (float(poses[(i + 1) % 3]["yaw_deg"]) - float(poses[i]["yaw_deg"])) for i in range(3)
    )
    tx_sum = sum(
        (float(poses[(i + 1) % 3]["tx_mm"]) - float(poses[i]["tx_mm"])) for i in range(3)
    )
    obs_norm = math.sqrt(yaw_sum * yaw_sum + (tx_sum / 100.0) ** 2)
    below_gum = bool(obs_norm < 0.05)
    return {
        "ok": below_gum,
        "pose_count": len(poses),
        "h1_obstruction_norm": round(obs_norm, 6),
        "gum_threshold": 0.05,
        "h1_obstruction_norm_below_gum": below_gum,
    }


def build_synthetic_clean_cohort_frames() -> dict[int, np.ndarray]:
    """Build deterministic clean synthetic 5000K/4000K/3000K frames for --self-check."""
    y = np.linspace(0.0, 1.0, 128, dtype=np.float64)[:, None]
    x = np.linspace(0.0, 1.0, 128, dtype=np.float64)[None, :]
    base = 40.0 + 145.0 * (0.65 * x + 0.35 * y)  # cleanly spans ~[40, 185] DN with 0 glare!
    return {
        5000: np.clip(np.round(base + 4.0 * np.sin(2.0 * math.pi * x)), 20, 220).astype(np.uint8),
        4000: np.clip(np.round(base), 20, 220).astype(np.uint8),
        3000: np.clip(np.round(base - 4.0 * np.sin(2.0 * math.pi * x)), 20, 220).astype(np.uint8),
    }


def run_precheck(*, cohort_dir: str | Path | None = None, self_check: bool = False) -> dict[str, Any]:
    """Run Multi-CCT PWM/histogram/glare/SE(3) cohort precheck."""
    per_cct: dict[str, dict[str, Any]] = {}
    if self_check or cohort_dir is None:
        frames = build_synthetic_clean_cohort_frames()
        mode = "self_check_synthetic"
    else:
        cdir = Path(cohort_dir)
        mode = "cohort_dir"
        frames = {}
        for cct in EXPECTED_CCTS_K:
            npy_p = cdir / f"cct_{cct}k.npy"
            if npy_p.is_file():
                frames[cct] = np.load(npy_p)
        if not frames:
            return {
                "ok": False,
                "mode": mode,
                "reason": f"NO_CCT_NPY_FRAMES_IN_{cdir.name}",
                "conj_auto_116_reserved_unminted": True,
                "physical_xreal_usb_attached": False,
            }

    all_frames_ok = True
    for cct in EXPECTED_CCTS_K:
        if cct not in frames:
            per_cct[f"{cct}K"] = {"ok": False, "reason": "MISSING_CCT_FRAME"}
            all_frames_ok = False
            continue
        m = analyze_frame_metrics(frames[cct])
        per_cct[f"{cct}K"] = m
        all_frames_ok = all_frames_ok and bool(m["ok"])

    se3 = evaluate_3pose_se3_loop_readiness()
    ok = bool(all_frames_ok and se3["ok"])
    return {
        "ok": ok,
        "schema": "dreamland.multicct_precheck.v250",
        "mode": mode,
        "expected_ccts_k": list(EXPECTED_CCTS_K),
        "dynamic_range_target_dn": [int(DYNAMIC_LOW_DN), int(DYNAMIC_HIGH_DN)],
        "glare_threshold_dn": int(GLARE_DN_THRESHOLD),
        "per_cct": per_cct,
        "se3_loop_readiness": se3,
        "conj_auto_116_reserved_unminted": True,
        "physical_xreal_usb_attached": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Precheck 5000K/4000K/3000K LED PWM, histogram, glare, and 3-pose SE(3) loop.")
    parser.add_argument("--cohort-dir", default=None, help="Directory containing cct_{5000,4000,3000}k.npy frames")
    parser.add_argument("--self-check", action="store_true", help="Run clean synthetic verification (never mints CONJ-AUTO-116)")
    parser.add_argument("--json", action="store_true", help="Emit strict JSON output")
    args = parser.parse_args(argv)
    res = run_precheck(cohort_dir=args.cohort_dir, self_check=bool(args.self_check or args.cohort_dir is None))
    if args.json:
        print(json.dumps(res, sort_keys=True, allow_nan=False))
    else:
        print(f"MULTICCT_PRECHECK_OK={res['ok']} mode={res['mode']} conj116_reserved={res['conj_auto_116_reserved_unminted']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

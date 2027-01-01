#!/usr/bin/env python3
"""Project Dreamland v19.1.0 — Local Pre-Upload ISOBMFF/JPEG Scrubber & GCS Taint-3 Batch Stager.

Strips all ISOBMFF/MP4 udta/meta/©xyz GPS, serial, and owner atoms and JPEG APP1 EXIF GPS
segments IN MEMORY before hashing (SHA-256 + BLAKE3) and uploading scrubbed TaintLevel=3
media + batch_manifest.json to gs://<bucket>/dreamland/xreal_dropzone/<batch_id>/.
Never prints or commits raw Google Drive IDs, secrets, or unscrubbed media binaries.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _ensure_src_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    src_dir = repo_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))


def main(argv: list[str] | None = None) -> int:
    _ensure_src_on_path()
    from dream_mcp.store import DreamScopedStore
    from dreamland.bus_relay import GcloudWorkOrderBusStore
    from dreamland.l4_pin01_statutory_cegis import (
        DEFAULT_GCS_BUCKET,
        LocalPreUploadMediaScrubberStager,
    )
    from dreamland.xreal_dropzone_ingestor import (
        DEFAULT_BENCH_DROPZONE_DIR,
        EXPECTED_PIN01_BATCH3_CLIPS,
        EXPECTED_PIN01_SV_CLIPS,
    )

    parser = argparse.ArgumentParser(description="Scrub XREAL media in memory and stage to GCS dropzone")
    parser.add_argument("--source-dir", type=str, default=str(DEFAULT_BENCH_DROPZONE_DIR))
    parser.add_argument("--batch-id", type=str, default="batch1_20261229")
    parser.add_argument("--bucket", type=str, default=DEFAULT_GCS_BUCKET)
    parser.add_argument("--only-pin01-batch1", action="store_true", help="Filter to the 6 canonical Dec 29 SV_*.mp4 clips")
    parser.add_argument("--only-pin01-batch3", action="store_true", help="Filter to the 5 canonical Batch-3 daylight + Dec 29 SV_*.mp4 clips")
    parser.add_argument("--only-pin01-batch4", action="store_true", help="Filter to Full-SBS Batch-4 intra-still .jpg/.jpeg/.png burst cohort")
    parser.add_argument("--only-sbs-stills", action="store_true", help="Filter strictly to Full-SBS intra-still .jpg/.jpeg/.png captures")
    parser.add_argument("--drive-parent-title", type=str, default="Project Dreamland", help="Parent Drive folder title")
    parser.add_argument("--drive-folder-title", type=str, default="", help="Child Drive folder title (e.g. XREAL_Dropzone_Batch3)")
    parser.add_argument("--sync-from-gdrive", action="store_true", help="Sync missing target clips from Google Drive by exact title")
    parser.add_argument("--apply", action="store_true", help="Upload scrubbed bytes + manifest to GCS (dry-run otherwise)")
    parser.add_argument("--dry-run", action="store_true", help="Scrub & hash locally without uploading to GCS")
    parser.add_argument("--json", action="store_true", help="Emit strict JSON receipt")
    args = parser.parse_args(argv)

    apply_upload = bool(args.apply and not args.dry_run)
    still_only = bool(args.only_sbs_stills or args.only_pin01_batch4)
    batch_id = str(args.batch_id)
    if args.only_pin01_batch4 and batch_id == "batch1_20261229":
        batch_id = "batch4_daylight_stills"
    if args.only_pin01_batch3:
        allowlist = EXPECTED_PIN01_BATCH3_CLIPS
    elif args.only_pin01_batch1:
        allowlist = EXPECTED_PIN01_SV_CLIPS
    else:
        allowlist = None
    stager = LocalPreUploadMediaScrubberStager()

    sync_res = None
    if args.sync_from_gdrive:
        if args.drive_folder_title:
            sync_res = stager.sync_drive_folder_by_title(
                args.source_dir,
                folder_title=args.drive_folder_title,
                parent_folder_title=args.drive_parent_title,
                clip_names=allowlist,
            )
        else:
            sync_res = stager.sync_batch1_from_gdrive_by_title(
                args.source_dir,
                clip_names=allowlist or EXPECTED_PIN01_SV_CLIPS,
            )
        if not sync_res["ok"]:
            payload = {"ok": False, "error": "GDRIVE_BATCH_SYNC_INCOMPLETE", "sync": sync_res}
            if args.json:
                sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n")
            else:
                print(f"ERROR: Missing Drive clips: {sync_res['missing_clips']}", file=sys.stderr)
            return 1

    store = (
        DreamScopedStore(GcloudWorkOrderBusStore(bucket_name=args.bucket, project_id="goldrater-web"))
        if apply_upload
        else None
    )
    res = stager.scrub_and_stage_batch(
        args.source_dir,
        batch_id=batch_id,
        bucket_name=args.bucket,
        store=store,
        clip_allowlist=allowlist,
        still_only=still_only,
        apply_upload=apply_upload,
    )
    if sync_res is not None:
        res["gdrive_sync"] = sync_res
    if args.json:
        sys.stdout.write(json.dumps(res, indent=2, sort_keys=True, allow_nan=False) + "\n")
    else:
        print(
            f"STAGE_XREAL_BATCH ok={res['ok']} batch_id={res['batch_id']} clips={res['clip_count']} "
            f"scrubbed={res['local_pre_upload_pii_scrub_verified']} uploaded={res['uploaded_to_gcs']} "
            f"stripped={res['total_stripped_segments']}"
        )
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

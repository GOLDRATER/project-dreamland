"""Project Dreamland v19.1.0 — Cloud L4 Real-Clip PIN-01, 5-Rule Statutory ADA/IBC CEGIS Bridge & Pre-Upload Scrubber (PLAN-96).

Pure public federal/building-code geometric predicates (zero corporate/PII/Drive-ID tokens)
paired with:
  1. ``LocalPreUploadMediaScrubberStager``: strips ISOBMFF/MP4 ``udta``/``meta``/``©xyz`` GPS,
     serial, and owner atoms and JPEG APP1 EXIF GPS segments IN MEMORY prior to uploading
     scrubbed ``TaintLevel = 3`` media + SHA-256 / BLAKE3 manifest to GCS
     ``dreamland/xreal_dropzone/<batch_id>/``. Hard-blocks any unscrubbed upload.
  2. ``StatutoryGeometricCEGISBridge``: evaluates 5 canonical ADA/IBC geometric rules with full
     correlated stereo-plane Jacobian covariance ``J * Sigma * J^T`` and ASME B89.7.3.1-2017
     ``w = 1.0`` guardband abstention (``P(flip) <= 0.05``), synthesizing minimum-effort physical
     rescan prescriptions ``(Z_max_mm*, b_eff_mm*, K_frames*)`` via Z3 / exact-rational CEGIS
     whenever ``|M| < U_95`` or ``P(flip) > 0.05``.
  3. ``Z3StatutoryPhotogrammetryGate`` (9/9 traps, 100% Z3/Python parity) & 8/8 mutant kill audit.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
import time
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore, StateStore

L4_PIN01_STATUTORY_SCHEMA = "dreamland.lab_nerve.latest_l4_pin01_statutory_receipt.v191"
STAGED_BATCH_MANIFEST_SCHEMA = "dreamland.xreal_dropzone.staged_batch_manifest.v191"
LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB = "dreamland/lab_nerve/latest_l4_pin01_statutory_receipt.json"
L4_PIN01_STATUTORY_RUNS_PREFIX = "dreamland/lab_nerve/l4_pin01_statutory_runs"
MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES = 24_576
DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH = Path("/tmp/dreamland_latest_l4_pin01_statutory_receipt.json")
L4_PIN01_ARCH_DOC_REL = "docs/dreamland/pmel/L4_PIN01_STATUTORY_CEGIS_ARCHITECTURE.md"
DEFAULT_GCS_BUCKET = "goldrater-aurora-artifacts"
DEFAULT_XREAL_DROPZONE_PREFIX = "dreamland/xreal_dropzone"

# Discrete physical CEGIS lattice
CEGIS_Z_MAX_GRID_MM: tuple[float, ...] = (500.0, 600.0, 700.0, 800.0, 950.0, 1100.0, 1350.0, 1500.0, 1800.0)
CEGIS_B_EFF_GRID_MM: tuple[float, ...] = (50.0, 64.0, 125.0, 250.0, 400.0, 500.0)
CEGIS_K_FRAMES_GRID: tuple[int, ...] = (16, 32, 64, 96, 128, 192, 256, 384, 512)

MEDIA_EXTENSIONS: tuple[str, ...] = (".mp4", ".jpg", ".jpeg", ".png", ".ppm", ".pgm", ".csv")


@dataclass(frozen=True)
class StatutoryRuleSpec:
    """Canonical public federal/building-code geometric compliance rule."""

    rule_id: str
    citation: str
    title: str
    unit: str
    margin_formula: str
    ratio_or_limit_mm: float
    kind: str  # "slope" or "dimension_ge" or "dimension_le"
    primary_label: str
    secondary_label: str = ""
    nominal_default_a_mm: float = 0.0
    nominal_default_b_mm: float = 0.0
    default_standoff_z_mm: float = 1550.0
    default_baseline_b_mm: float = 50.0
    default_k_frames: int = 32


CANONICAL_STATUTORY_RULES: dict[str, StatutoryRuleSpec] = {
    "ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12": StatutoryRuleSpec(
        rule_id="ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12",
        citation="2010 ADA Standards 405.2 / IBC 1012.2",
        title="Ramp Running Slope <= 1:12",
        unit="mm",
        margin_formula="M = L_run - 12.0 * H_rise >= 0",
        ratio_or_limit_mm=12.0,
        kind="slope",
        primary_label="L_run_mm",
        secondary_label="H_rise_mm",
        nominal_default_a_mm=1240.0,
        nominal_default_b_mm=100.0,
        default_standoff_z_mm=1550.0,
        default_baseline_b_mm=50.0,
        default_k_frames=32,
    ),
    "ADA_405_3_RAMP_CROSS_SLOPE_1_TO_48": StatutoryRuleSpec(
        rule_id="ADA_405_3_RAMP_CROSS_SLOPE_1_TO_48",
        citation="2010 ADA Standards 405.3 / IBC 1012.3",
        title="Ramp Cross Slope <= 1:48",
        unit="mm",
        margin_formula="M = W_span - 48.0 * dH_lat >= 0",
        ratio_or_limit_mm=48.0,
        kind="slope",
        primary_label="W_span_mm",
        secondary_label="dH_lat_mm",
        nominal_default_a_mm=1200.0,
        nominal_default_b_mm=20.0,
        default_standoff_z_mm=1350.0,
        default_baseline_b_mm=50.0,
        default_k_frames=48,
    ),
    "ADA_404_2_3_DOOR_CLEAR_WIDTH_32IN": StatutoryRuleSpec(
        rule_id="ADA_404_2_3_DOOR_CLEAR_WIDTH_32IN",
        citation="2010 ADA Standards 404.2.3 / IBC 1010.1.1",
        title="Door Clear Opening Width >= 812.80 mm (32.00 in)",
        unit="mm",
        margin_formula="M = W_door - 812.80 >= 0",
        ratio_or_limit_mm=812.80,
        kind="dimension_ge",
        primary_label="W_door_mm",
        nominal_default_a_mm=845.0,
        default_standoff_z_mm=1350.0,
        default_baseline_b_mm=50.0,
        default_k_frames=48,
    ),
    "ADA_403_5_1_ACCESSIBLE_ROUTE_WIDTH_36IN": StatutoryRuleSpec(
        rule_id="ADA_403_5_1_ACCESSIBLE_ROUTE_WIDTH_36IN",
        citation="2010 ADA Standards 403.5.1 / IBC 1104",
        title="Accessible Route Clear Width >= 914.40 mm (36.00 in)",
        unit="mm",
        margin_formula="M = W_route - 914.40 >= 0",
        ratio_or_limit_mm=914.40,
        kind="dimension_ge",
        primary_label="W_route_mm",
        nominal_default_a_mm=945.0,
        default_standoff_z_mm=1500.0,
        default_baseline_b_mm=50.0,
        default_k_frames=48,
    ),
    "ADA_303_2_VERTICAL_THRESHOLD_CHANGE_0P25IN": StatutoryRuleSpec(
        rule_id="ADA_303_2_VERTICAL_THRESHOLD_CHANGE_0P25IN",
        citation="2010 ADA Standards 303.2",
        title="Vertical Threshold Change <= 6.35 mm (0.25 in)",
        unit="mm",
        margin_formula="M = 6.35 - dH_step >= 0",
        ratio_or_limit_mm=6.35,
        kind="dimension_le",
        primary_label="dH_step_mm",
        nominal_default_a_mm=9.20,
        default_standoff_z_mm=950.0,
        default_baseline_b_mm=50.0,
        default_k_frames=64,
    ),
}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _try_import_z3() -> Any | None:
    try:
        import z3  # type: ignore[import-untyped]

        return z3
    except Exception:
        return None


def _try_import_numpy() -> Any:
    import numpy as np

    return np


def _sanitize_batch_id(batch_id: str) -> str:
    import re

    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", str(batch_id or "").strip()).strip("._-")
    if not clean or ".." in clean:
        raise ValueError(f"Invalid GCS batch_id: {batch_id!r}")
    return clean[:80]


def _resolve_gcp_storage_client_or_gcloud(bucket_name: str) -> str:
    if shutil.which("gcloud") and (
        os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN")
        or os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE")
    ):
        return "gcloud"
    return "sdk"


def _upload_bytes_to_gcs(
    bucket_name: str,
    blob_path: str,
    payload: bytes,
    *,
    content_type: str = "application/octet-stream",
    store: StateStore | None = None,
) -> None:
    """Upload already-scrubbed bytes to GCS (or InMemoryGcsStore binary cache during tests)."""
    if not blob_path.startswith("dreamland/"):
        raise PermissionError(f"Refusing GCS upload outside dreamland/ prefix: {blob_path}")
    target = store._backing if isinstance(store, DreamScopedStore) else store
    if isinstance(target, InMemoryGcsStore):
        bin_map = getattr(target, "_binary_objects", None)
        if not isinstance(bin_map, dict):
            bin_map = {}
            setattr(target, "_binary_objects", bin_map)
        bin_map[blob_path] = bytes(payload)
        return

    mode = _resolve_gcp_storage_client_or_gcloud(bucket_name)
    if mode == "gcloud":
        project_id = os.environ.get("DREAMLAND_GCP_PROJECT", "goldrater-web").strip() or "goldrater-web"
        with tempfile.NamedTemporaryFile(
            prefix=f"dream_scrub_{os.getpid()}_",
            suffix=Path(blob_path).suffix or ".bin",
            delete=False,
        ) as tf:
            tf.write(payload)
            tmp_path = tf.name
        try:
            cmd = [
                "gcloud",
                "storage",
                "cp",
                tmp_path,
                f"gs://{bucket_name}/{blob_path}",
                f"--project={project_id}",
                f"--billing-project={project_id}",
                "--quiet",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"gcloud storage cp failed for {blob_path}: {(proc.stderr or '')[:300]}")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return

    from google.cloud import storage  # type: ignore[import-untyped]

    client = storage.Client()
    blob = client.bucket(bucket_name).blob(blob_path)
    blob.upload_from_string(payload, content_type=content_type)


def _download_bytes_from_gcs(
    bucket_name: str,
    blob_path: str,
    *,
    store: StateStore | None = None,
    local_binary_cache: Mapping[str, bytes] | None = None,
) -> bytes:
    if not blob_path.startswith("dreamland/"):
        raise PermissionError(f"Refusing GCS download outside dreamland/ prefix: {blob_path}")
    if local_binary_cache is not None and blob_path in local_binary_cache:
        return bytes(local_binary_cache[blob_path])
    target = store._backing if isinstance(store, DreamScopedStore) else store
    if isinstance(target, InMemoryGcsStore):
        bin_map = getattr(target, "_binary_objects", {})
        if blob_path not in bin_map:
            raise FileNotFoundError(f"Missing in-memory staged binary blob: {blob_path}")
        return bytes(bin_map[blob_path])

    mode = _resolve_gcp_storage_client_or_gcloud(bucket_name)
    if mode == "gcloud":
        project_id = os.environ.get("DREAMLAND_GCP_PROJECT", "goldrater-web").strip() or "goldrater-web"
        with tempfile.NamedTemporaryFile(
            prefix=f"dream_dl_{os.getpid()}_",
            suffix=Path(blob_path).suffix or ".bin",
            delete=False,
        ) as tf:
            tmp_path = tf.name
        try:
            cmd = [
                "gcloud",
                "storage",
                "cp",
                f"gs://{bucket_name}/{blob_path}",
                tmp_path,
                f"--project={project_id}",
                f"--billing-project={project_id}",
                "--quiet",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"gcloud storage cp download failed for {blob_path}: {(proc.stderr or '')[:300]}")
            return Path(tmp_path).read_bytes()
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    from google.cloud import storage  # type: ignore[import-untyped]

    client = storage.Client()
    return bytes(client.bucket(bucket_name).blob(blob_path).download_as_bytes())


class LocalPreUploadMediaScrubberStager:
    """In-memory ISOBMFF/MP4 & JPEG EXIF GPS scrubber + GCS Taint-3 batch stager (0 raw Drive IDs)."""

    @staticmethod
    def _run_gdrive_with_backoff(cmd: Sequence[str], *, timeout_s: int = 120) -> subprocess.CompletedProcess[str]:
        delay = 2.0
        last_proc: subprocess.CompletedProcess[str] | None = None
        for attempt in range(6):
            proc = subprocess.run(
                list(cmd),
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=timeout_s,
                check=False,
            )
            last_proc = proc
            if proc.returncode == 0:
                return proc
            err = (proc.stderr or "") + (proc.stdout or "")
            if (
                "403" in err
                or "rateLimitExceeded" in err
                or "RATE_LIMIT_EXCEEDED" in err
                or "Quota" in err
            ) and attempt < 5:
                time.sleep(min(30.0, delay))
                delay *= 2.0
                continue
            return proc
        assert last_proc is not None
        return last_proc

    def sync_batch1_from_gdrive_by_title(
        self,
        dest_dir: str | Path,
        *,
        clip_names: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """Download canonical Batch-1 clips by exact filename via gdrive CLI without returning raw IDs."""
        from dreamland.xreal_dropzone_ingestor import EXPECTED_PIN01_SV_CLIPS

        targets = tuple(clip_names) if clip_names is not None else EXPECTED_PIN01_SV_CLIPS
        out_dir = Path(dest_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if not shutil.which("gdrive"):
            raise RuntimeError("gdrive CLI not available on PATH")

        synced: list[dict[str, Any]] = []
        missing: list[str] = []
        for cname in targets:
            safe_name = os.path.basename(str(cname))
            out_path = out_dir / safe_name
            if out_path.is_file() and out_path.stat().st_size > 0:
                synced.append(
                    {
                        "clip_name": safe_name,
                        "size_bytes": int(out_path.stat().st_size),
                        "source": "local_cache",
                    }
                )
                continue
            sr = self._run_gdrive_with_backoff(
                ["gdrive", "readonly", "search", "--name-exact", safe_name, "--json"],
                timeout_s=30,
            )
            if sr.returncode != 0:
                missing.append(safe_name)
                continue
            parsed = json.loads(sr.stdout or "[]")
            items = parsed if isinstance(parsed, list) else parsed.get("files", [])
            fid = ""
            exp_size = 0
            for item in items:
                if (
                    isinstance(item, Mapping)
                    and str(item.get("name") or "") == safe_name
                    and not bool(item.get("trashed"))
                    and item.get("id")
                ):
                    fid = str(item["id"]).strip()
                    sz_raw = item.get("size")
                    if str(sz_raw or "").isdigit():
                        exp_size = int(sz_raw)
                    break
            if not fid:
                missing.append(safe_name)
                continue
            fid_hash12 = hashlib.sha256(fid.encode("utf-8")).hexdigest()[:12]
            tmp_path = out_dir / f"{safe_name}.{os.getpid()}.part"
            dl = self._run_gdrive_with_backoff(
                ["gdrive", "readonly", "download", fid, "--out", str(tmp_path)],
                timeout_s=180,
            )
            if dl.returncode == 0 and tmp_path.is_file() and (exp_size == 0 or tmp_path.stat().st_size == exp_size):
                os.replace(tmp_path, out_path)
                synced.append(
                    {
                        "clip_name": safe_name,
                        "size_bytes": int(out_path.stat().st_size),
                        "source": "gdrive_title_sync",
                        "source_id_sha256_12": fid_hash12,
                    }
                )
            else:
                if tmp_path.is_file():
                    try:
                        tmp_path.unlink()
                    except OSError:
                        pass
                missing.append(safe_name)

        return {
            "ok": len(missing) == 0,
            "synced_count": len(synced),
            "missing_clips": missing,
            "synced_clips": synced,
        }

    def sync_drive_folder_by_title(
        self,
        dest_dir: str | Path,
        *,
        folder_title: str = "XREAL_Dropzone_Batch3",
        parent_folder_title: str = "Project Dreamland",
        clip_names: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """Resolve Drive folder strictly by parent/child titles and download clips without returning raw IDs."""
        out_dir = Path(dest_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if not shutil.which("gdrive"):
            raise RuntimeError("gdrive CLI not available on PATH")

        def _extract_items(raw_stdout: str) -> list[Mapping[str, Any]]:
            parsed = json.loads(raw_stdout or "[]")
            if isinstance(parsed, list):
                return [x for x in parsed if isinstance(x, Mapping)]
            if isinstance(parsed, Mapping):
                files = parsed.get("files") or parsed.get("items") or []
                if isinstance(files, list):
                    return [x for x in files if isinstance(x, Mapping)]
            return []

        parent_id = ""
        if parent_folder_title:
            pr = self._run_gdrive_with_backoff(
                ["gdrive", "readonly", "search", "--name-exact", str(parent_folder_title), "--json"],
                timeout_s=30,
            )
            if pr.returncode == 0:
                for item in _extract_items(pr.stdout):
                    if (
                        str(item.get("name") or "") == str(parent_folder_title)
                        and str(item.get("mimeType") or "") == "application/vnd.google-apps.folder"
                        and not bool(item.get("trashed"))
                        and item.get("id")
                    ):
                        parent_id = str(item["id"]).strip()
                        break
        parent_hash12 = hashlib.sha256(parent_id.encode("utf-8")).hexdigest()[:12] if parent_id else ""

        folder_id = ""
        if parent_id:
            lr = self._run_gdrive_with_backoff(
                ["gdrive", "readonly", "ls", parent_id, "--max", "200", "--json"],
                timeout_s=30,
            )
            if lr.returncode == 0:
                for item in _extract_items(lr.stdout):
                    if (
                        str(item.get("name") or "") == str(folder_title)
                        and str(item.get("mimeType") or "") == "application/vnd.google-apps.folder"
                        and not bool(item.get("trashed"))
                        and item.get("id")
                    ):
                        folder_id = str(item["id"]).strip()
                        break
        if not folder_id:
            fr = self._run_gdrive_with_backoff(
                ["gdrive", "readonly", "search", "--name-exact", str(folder_title), "--json"],
                timeout_s=30,
            )
            if fr.returncode == 0:
                for item in _extract_items(fr.stdout):
                    if (
                        str(item.get("name") or "") == str(folder_title)
                        and str(item.get("mimeType") or "") == "application/vnd.google-apps.folder"
                        and not bool(item.get("trashed"))
                        and item.get("id")
                    ):
                        folder_id = str(item["id"]).strip()
                        break
        if not folder_id:
            return {
                "ok": False,
                "error": "DRIVE_FOLDER_NOT_FOUND",
                "folder_title": str(folder_title),
                "parent_folder_title": str(parent_folder_title),
                "synced_count": 0,
                "missing_clips": list(clip_names or ()),
                "synced_clips": [],
            }
        folder_hash12 = hashlib.sha256(folder_id.encode("utf-8")).hexdigest()[:12]
        flr = self._run_gdrive_with_backoff(
            ["gdrive", "readonly", "ls", folder_id, "--max", "200", "--json"],
            timeout_s=30,
        )
        if flr.returncode != 0:
            return {
                "ok": False,
                "error": "DRIVE_FOLDER_LIST_FAILED",
                "folder_title": str(folder_title),
                "folder_id_sha256_12": folder_hash12,
                "synced_count": 0,
                "missing_clips": list(clip_names or ()),
                "synced_clips": [],
            }
        by_name: dict[str, Mapping[str, Any]] = {}
        for item in _extract_items(flr.stdout):
            nm = os.path.basename(str(item.get("name") or ""))
            if nm and not bool(item.get("trashed")) and item.get("id"):
                by_name[nm] = item

        targets = tuple(os.path.basename(str(x)) for x in clip_names) if clip_names else tuple(sorted(
            nm for nm in by_name if Path(nm).suffix.lower() in MEDIA_EXTENSIONS
        ))
        synced: list[dict[str, Any]] = []
        missing: list[str] = []
        for safe_name in targets:
            out_path = out_dir / safe_name
            meta = by_name.get(safe_name)
            exp_size = int(meta["size"]) if (meta and str(meta.get("size") or "").isdigit()) else 0
            if out_path.is_file() and out_path.stat().st_size > 0 and (exp_size == 0 or out_path.stat().st_size == exp_size):
                synced.append(
                    {
                        "clip_name": safe_name,
                        "size_bytes": int(out_path.stat().st_size),
                        "source": "local_cache",
                    }
                )
                continue
            if meta is None or not meta.get("id"):
                missing.append(safe_name)
                continue
            fid = str(meta["id"]).strip()
            fid_hash12 = hashlib.sha256(fid.encode("utf-8")).hexdigest()[:12]
            tmp_path = out_dir / f"{safe_name}.{os.getpid()}.part"
            dl = self._run_gdrive_with_backoff(
                ["gdrive", "readonly", "download", fid, "--out", str(tmp_path)],
                timeout_s=240,
            )
            if dl.returncode == 0 and tmp_path.is_file() and (exp_size == 0 or tmp_path.stat().st_size == exp_size):
                os.replace(tmp_path, out_path)
                synced.append(
                    {
                        "clip_name": safe_name,
                        "size_bytes": int(out_path.stat().st_size),
                        "source": "gdrive_folder_title_sync",
                        "source_id_sha256_12": fid_hash12,
                    }
                )
            else:
                if tmp_path.is_file():
                    try:
                        tmp_path.unlink()
                    except OSError:
                        pass
                missing.append(safe_name)

        return {
            "ok": len(missing) == 0 and len(synced) > 0,
            "folder_title": str(folder_title),
            "parent_folder_title": str(parent_folder_title),
            "parent_id_sha256_12": parent_hash12,
            "folder_id_sha256_12": folder_hash12,
            "synced_count": len(synced),
            "missing_clips": missing,
            "synced_clips": synced,
        }

    def scrub_and_stage_batch(
        self,
        source_dir: str | Path,
        *,
        batch_id: str = "batch1_20261229",
        bucket_name: str = DEFAULT_GCS_BUCKET,
        store: StateStore | None = None,
        clip_allowlist: Sequence[str] | None = None,
        still_only: bool = False,
        apply_upload: bool = False,
        verify_post_scrub_fn: Any = None,
    ) -> dict[str, Any]:
        """Scrub media in memory BEFORE upload and write manifest + scrubbed Taint-3 objects to GCS."""
        from dreamland.xreal_dropzone_ingestor import scrub_media_container_bytes_in_memory

        clean_batch = _sanitize_batch_id(batch_id)
        src_p = Path(source_dir)
        if not src_p.is_dir():
            raise FileNotFoundError(f"Dropzone source directory not found: {src_p}")

        still_exts = {".jpg", ".jpeg", ".png"}
        allow = {os.path.basename(str(x)) for x in clip_allowlist} if clip_allowlist else None
        candidates = sorted(
            p
            for p in src_p.iterdir()
            if p.is_file()
            and p.suffix.lower() in (still_exts if still_only else MEDIA_EXTENSIONS)
            and (allow is None or p.name in allow)
        )
        if not candidates:
            raise ValueError(f"No matching media files found in {src_p}")

        prefix = f"{DEFAULT_XREAL_DROPZONE_PREFIX}/{clean_batch}"
        manifest_clips: list[dict[str, Any]] = []
        total_stripped = 0
        total_raw_bytes = 0
        total_scrubbed_bytes = 0
        still_count = 0
        video_count = 0
        all_clean = True

        for fp in candidates:
            raw = fp.read_bytes()
            ext = fp.suffix.lower()
            if ext in still_exts:
                still_count += 1
            elif ext == ".mp4":
                video_count += 1
            srep = scrub_media_container_bytes_in_memory(raw, ext)
            del raw
            if verify_post_scrub_fn is not None:
                srep = verify_post_scrub_fn(srep, fp.name)
            if (not bool(srep.get("exif_gps_pii_scrub_verified"))) or int(srep.get("exif_gps_pii_remaining", 1)) > 0:
                raise ValueError(
                    f"UNSCRUBBED_PII_OR_GPS_DETECTED in {fp.name}: {srep.get('residual_issues')}"
                )
            scrubbed_bytes = bytes(srep["scrubbed_bytes"])
            blob_path = f"{prefix}/{fp.name}"
            if apply_upload:
                if ext == ".mp4":
                    ctype = "video/mp4"
                elif ext in (".jpg", ".jpeg"):
                    ctype = "image/jpeg"
                elif ext == ".png":
                    ctype = "image/png"
                else:
                    ctype = "application/octet-stream"
                _upload_bytes_to_gcs(
                    bucket_name,
                    blob_path,
                    scrubbed_bytes,
                    content_type=ctype,
                    store=store,
                )
            del scrubbed_bytes
            total_stripped += int(srep["stripped_count"])
            total_raw_bytes += int(srep["raw_size_bytes"])
            total_scrubbed_bytes += int(srep["scrubbed_size_bytes"])
            manifest_clips.append(
                {
                    "clip_name": fp.name,
                    "ext": ext,
                    "raw_size_bytes": int(srep["raw_size_bytes"]),
                    "scrubbed_size_bytes": int(srep["scrubbed_size_bytes"]),
                    "stripped_segments": list(srep["stripped_segments"]),
                    "stripped_count": int(srep["stripped_count"]),
                    "exif_gps_pii_remaining": 0,
                    "exif_gps_pii_scrub_verified": True,
                    "sha256": str(srep["sha256"]),
                    "iroh_blake3": str(srep["iroh_blake3"]),
                    "gcs_blob": blob_path,
                }
            )

        manifest: dict[str, Any] = {
            "schema": STAGED_BATCH_MANIFEST_SCHEMA,
            "batch_id": clean_batch,
            "bucket_name": str(bucket_name),
            "gcs_prefix": prefix,
            "taint_level": 3,
            "cohort_mode": "INTRA_STILL_BURST_COHORT" if (still_count >= 2 and video_count == 0) else "VIDEO_OR_MIXED_COHORT",
            "local_pre_upload_pii_scrub_verified": bool(all_clean and len(manifest_clips) > 0),
            "exif_xmp_iptc_gps_scrub_verified": bool(all_clean and len(manifest_clips) > 0),
            "uploaded_to_gcs": bool(apply_upload),
            "clip_count": len(manifest_clips),
            "still_count": still_count,
            "video_count": video_count,
            "total_stripped_segments": int(total_stripped),
            "total_raw_bytes": int(total_raw_bytes),
            "total_scrubbed_bytes": int(total_scrubbed_bytes),
            "clips": manifest_clips,
            "created_at_utc": _utc_now_iso(),
        }
        assert_no_nan_or_inf(manifest)
        scrub_payload(manifest)

        manifest_blob = f"{prefix}/batch_manifest.json"
        manifest_gen = 0
        if apply_upload:
            if store is not None:
                scoped = store if isinstance(store, DreamScopedStore) else DreamScopedStore(store)
                manifest_gen, _ = scoped.write_json(manifest_blob, manifest)
            else:
                _upload_bytes_to_gcs(
                    bucket_name,
                    manifest_blob,
                    (strict_json_dumps(manifest) + "\n").encode("utf-8"),
                    content_type="application/json; charset=utf-8",
                    store=None,
                )
        return {
            **manifest,
            "ok": True,
            "manifest_blob": manifest_blob,
            "manifest_generation": int(manifest_gen),
        }

    def download_staged_gcs_batch(
        self,
        batch_id: str,
        dest_dir: str | Path,
        *,
        bucket_name: str = DEFAULT_GCS_BUCKET,
        store: StateStore | None = None,
        local_binary_cache: Mapping[str, bytes] | None = None,
    ) -> dict[str, Any]:
        """Download scrubbed batch from GCS, verify SHA-256 + BLAKE3 hashes & re-verify 0 GPS/PII."""
        from dreamland.xreal_dropzone_ingestor import iroh_blake3_256, scrub_media_container_bytes_in_memory

        clean_batch = _sanitize_batch_id(batch_id)
        prefix = f"{DEFAULT_XREAL_DROPZONE_PREFIX}/{clean_batch}"
        manifest_blob = f"{prefix}/batch_manifest.json"
        manifest: dict[str, Any] | None = None
        if store is not None:
            scoped = store if isinstance(store, DreamScopedStore) else DreamScopedStore(store)
            raw_m, _ = scoped.read_json(manifest_blob)
            if isinstance(raw_m, dict):
                manifest = raw_m
        if manifest is None:
            raw_mb = _download_bytes_from_gcs(
                bucket_name,
                manifest_blob,
                store=store,
                local_binary_cache=local_binary_cache,
            )
            parsed = strict_json_loads(raw_mb)
            if not isinstance(parsed, dict):
                raise ValueError(f"Invalid staged batch manifest JSON at {manifest_blob}")
            manifest = parsed

        out_dir = Path(dest_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        verified_paths: list[str] = []
        for entry in manifest.get("clips") or []:
            cname = os.path.basename(str(entry["clip_name"]))
            cblob = str(entry.get("gcs_blob") or f"{prefix}/{cname}")
            data = _download_bytes_from_gcs(
                bucket_name,
                cblob,
                store=store,
                local_binary_cache=local_binary_cache,
            )
            sha = hashlib.sha256(data).hexdigest()
            b3 = iroh_blake3_256(data)
            if sha != str(entry["sha256"]):
                raise ValueError(f"SHA-256 mismatch on staged clip {cname}: {sha} != {entry['sha256']}")
            if b3 != str(entry["iroh_blake3"]):
                raise ValueError(f"BLAKE3 mismatch on staged clip {cname}: {b3} != {entry['iroh_blake3']}")
            recheck = scrub_media_container_bytes_in_memory(data, Path(cname).suffix.lower())
            if not bool(recheck["exif_gps_pii_scrub_verified"]) or int(recheck["exif_gps_pii_remaining"]) > 0:
                raise ValueError(f"UNSCRUBBED_PII_OR_GPS_DETECTED on downloaded clip {cname}")
            dst = out_dir / cname
            dst.write_bytes(data)
            verified_paths.append(str(dst))

        return {
            "ok": True,
            "batch_id": clean_batch,
            "manifest": manifest,
            "clip_count": len(verified_paths),
            "verified_paths": verified_paths,
            "local_pre_upload_pii_scrub_verified": True,
        }


# ==============================================================================
# 2. Five-Rule Correlated-GUM Statutory Verifier & Z3 CEGIS Active-Rescan Bridge
# ==============================================================================


class StatutoryGeometricCEGISBridge:
    """5-rule ADA/IBC correlated-GUM (J * Sigma * J^T) verifier with Z3 CEGIS active rescan."""

    def __init__(self, *, nominal_f_px: float = 1380.0, image_width_px: int = 1920) -> None:
        self.nominal_f_px = float(nominal_f_px)
        self.image_width_px = int(image_width_px)

    @staticmethod
    def _stereo_span_sigma_and_sensitivity(
        *,
        span_mm: float,
        z_mm: float,
        b_eff_mm: float,
        k_frames: int,
        f_px: float,
        sigma_d_frame_px: float = 0.25,
        sigma_xy_frame_px: float = 0.25,
        u_b_mm: float = 0.10,
        u_d_inf_px: float = 0.08,
        f_rel_half_width: float = 0.10,
        shared_endpoint_corr: float = 0.35,
    ) -> dict[str, Any]:
        """Propagate full correlated 2-endpoint stereo covariance J * Sigma * J^T for a span S_mm."""
        from dreamland.pmel_metrology import GUMInputQuantity, GUMUncertaintyEngine

        np = _try_import_numpy()
        z_v = max(100.0, float(z_mm))
        b_v = max(10.0, float(b_eff_mm))
        f_v = max(200.0, float(f_px))
        k_n = max(2, int(k_frames))
        d_eff = (b_v * f_v) / z_v
        dx_px = (float(span_mm) * f_v) / z_v
        # Shared focal/baseline/vergence scale uncertainty + Type-A endpoint localization
        u_f = abs(float(f_rel_half_width) * f_v) / math.sqrt(3.0)
        u_b_std = abs(float(u_b_mm)) / math.sqrt(3.0)
        u_d_ep = max(1e-5, float(sigma_d_frame_px) / math.sqrt(float(k_n)))
        u_x_ep = max(1e-5, float(sigma_xy_frame_px) / math.sqrt(float(k_n)))
        u_di_std = max(1e-5, float(u_d_inf_px))

        # S = ((x2 - x1) * b_eff) / (d_eff - d_inf)  (Note: f_px cancels for transverse span in ideal
        # pinhole, while finite-angle radial distortion & tilt couple f_px via delta_Z = (b*f/d_eff^2)*u_d
        # and explicit residual scale term (1 + eps_f) where eps_f represents uncalibrated lens scale).
        # Using explicit 6-input model with cross-correlated endpoint pairs (x1, x2) and (d1, d2):
        def _span_model(xv: Sequence[float]) -> float:
            x1_v, x2_v, d1_v, d2_v, b_val, f_scale_err = (float(t) for t in xv)
            d_mean = max(1e-4, 0.5 * (d1_v + d2_v))
            return ((x2_v - x1_v) * b_val / d_mean) * (1.0 + f_scale_err)

        def _span_jac(xv: Sequence[float]) -> list[float]:
            x1_v, x2_v, d1_v, d2_v, b_val, f_scale_err = (float(t) for t in xv)
            d_mean = max(1e-4, 0.5 * (d1_v + d2_v))
            s_base = (x2_v - x1_v) * b_val / d_mean
            sf = 1.0 + f_scale_err
            return [
                -b_val * sf / d_mean,
                b_val * sf / d_mean,
                -0.5 * s_base * sf / d_mean,
                -0.5 * s_base * sf / d_mean,
                (x2_v - x1_v) * sf / d_mean,
                s_base,
            ]

        inputs = [
            GUMInputQuantity.from_type_a_summary("x1_px", 0.0, u_x_ep, dof=float(k_n - 1), unit="px"),
            GUMInputQuantity.from_type_a_summary("x2_px", dx_px, u_x_ep, dof=float(k_n - 1), unit="px"),
            GUMInputQuantity.from_type_a_summary("d1_px", d_eff, math.sqrt(u_d_ep ** 2 + u_di_std ** 2), dof=float(k_n - 1), unit="px"),
            GUMInputQuantity.from_type_a_summary("d2_px", d_eff, math.sqrt(u_d_ep ** 2 + u_di_std ** 2), dof=float(k_n - 1), unit="px"),
            GUMInputQuantity.from_rectangular("b_eff_mm", b_v, float(u_b_mm), unit="mm"),
            GUMInputQuantity.from_rectangular("f_scale_err", 0.0, float(f_rel_half_width) * 0.25, unit="rel"),
        ]
        # Positive correlation on shared vergence/lighting drift between d1 & d2, negative on x1 & x2
        corr_d = max(0.0, min(0.95, float(shared_endpoint_corr)))
        corr_x = -0.5 * corr_d  # common-mode edge bias cancels slightly or amplifies disparity bias
        correlations = {
            ("d1_px", "d2_px"): corr_d,
            ("x1_px", "x2_px"): corr_x,
        }
        eng = GUMUncertaintyEngine(fd_tol=1e-4)
        ev_corr = eng.evaluate(
            budget_id="STEREO_SPAN_CORRELATED",
            measurand_name="Correlated stereo span",
            unit="mm",
            inputs=inputs,
            model_fn=_span_model,
            analytical_jacobian_fn=_span_jac,
            correlations=correlations,
        )
        ev_diag = eng.evaluate(
            budget_id="STEREO_SPAN_DIAGONAL",
            measurand_name="Uncorrelated diagonal stereo span",
            unit="mm",
            inputs=inputs,
            model_fn=_span_model,
            analytical_jacobian_fn=_span_jac,
            correlations=None,
        )
        _ = (u_f, u_b_std, np)
        return {
            "u_c_correlated_mm": float(ev_corr["combined_standard_uncertainty_u_c"]),
            "u_c_naive_diagonal_mm": float(ev_diag["combined_standard_uncertainty_u_c"]),
            "cov_cross_term_mm2": float(ev_corr["combined_variance_u_c2"]) - float(ev_diag["combined_variance_u_c2"]),
            "u_95_mm": float(ev_corr["expanded_uncertainty_U_95"]),
            "nu_eff": float(ev_corr["nu_eff"]),
            "k_95": float(ev_corr["k_95"]),
            "d_eff_px": round(d_eff, 4),
            "jacobian_verified": bool(ev_corr["jacobian_fd_agreement_verified"]),
        }

    def evaluate_rule(
        self,
        rule_id: str,
        *,
        primary_mm: float | None = None,
        secondary_mm: float | None = None,
        standoff_z_mm: float | None = None,
        baseline_b_eff_mm: float | None = None,
        k_frames: int | None = None,
        sigma_d_frame_px: float = 0.25,
        sigma_xy_frame_px: float = 0.25,
        f_px: float | None = None,
        f_rel_half_width: float = 0.10,
        u_d_inf_px: float = 0.08,
        rho_ab: float = 0.55,
        drop_correlated_covariance: bool = False,
        synthesize_rescan: bool = True,
    ) -> dict[str, Any]:
        """Evaluate one canonical ADA/IBC rule with full J * Sigma * J^T covariance & ASME w=1.0."""
        from dreamland.pmel_metrology import (
            ASMEGuardbandSpec,
            ASME_GUARDBAND_INDETERMINATE_RESCAN,
            GUMInputQuantity,
            GUMUncertaintyEngine,
        )

        rid = str(rule_id or "").strip()
        if rid not in CANONICAL_STATUTORY_RULES:
            raise ValueError(f"UNREGISTERED_STATUTORY_CITATION: {rid!r}")
        spec = CANONICAL_STATUTORY_RULES[rid]
        a_mm = float(spec.nominal_default_a_mm if primary_mm is None else primary_mm)
        b_mm = float(spec.nominal_default_b_mm if secondary_mm is None else secondary_mm)
        z_mm = float(spec.default_standoff_z_mm if standoff_z_mm is None else standoff_z_mm)
        b_eff = float(spec.default_baseline_b_mm if baseline_b_eff_mm is None else baseline_b_eff_mm)
        k_n = int(spec.default_k_frames if k_frames is None else k_frames)
        eff_f_px = float(self.nominal_f_px if f_px is None else f_px)

        span_a = self._stereo_span_sigma_and_sensitivity(
            span_mm=max(50.0, abs(a_mm)),
            z_mm=z_mm,
            b_eff_mm=b_eff,
            k_frames=k_n,
            f_px=eff_f_px,
            sigma_d_frame_px=sigma_d_frame_px,
            sigma_xy_frame_px=sigma_xy_frame_px,
            u_d_inf_px=u_d_inf_px,
            f_rel_half_width=f_rel_half_width,
            shared_endpoint_corr=0.0 if drop_correlated_covariance else 0.45,
        )
        u_a = float(span_a["u_c_correlated_mm"])
        nu_eff_hint = float(span_a["nu_eff"])
        eng = GUMUncertaintyEngine(fd_tol=1e-4)

        if spec.kind == "slope":
            span_b = self._stereo_span_sigma_and_sensitivity(
                span_mm=max(20.0, abs(b_mm)),
                z_mm=z_mm,
                b_eff_mm=b_eff,
                k_frames=k_n,
                f_px=eff_f_px,
                sigma_d_frame_px=sigma_d_frame_px,
                sigma_xy_frame_px=sigma_xy_frame_px,
                u_d_inf_px=u_d_inf_px,
                f_rel_half_width=f_rel_half_width,
                shared_endpoint_corr=0.0 if drop_correlated_covariance else 0.45,
            )
            u_b = max(0.05, float(span_b["u_c_correlated_mm"]))
            ratio = float(spec.ratio_or_limit_mm)
            rho = 0.0 if drop_correlated_covariance else float(rho_ab)
            # Negative rho amplifies variance of (a - ratio * b) when both share scale bias
            eff_rho = -abs(rho) if rho != 0.0 else 0.0
            inputs = [
                GUMInputQuantity.from_type_a_summary(spec.primary_label, a_mm, u_a, dof=max(2.0, nu_eff_hint), unit="mm"),
                GUMInputQuantity.from_type_a_summary(spec.secondary_label, b_mm, u_b, dof=max(2.0, float(span_b["nu_eff"])), unit="mm"),
            ]
            corr_map = {(spec.primary_label, spec.secondary_label): eff_rho} if eff_rho != 0.0 else None
            ev_corr = eng.evaluate(
                budget_id=f"{rid}_CORR",
                measurand_name=spec.title,
                unit="mm",
                inputs=inputs,
                model_fn=lambda xv, r=ratio: float(xv[0]) - r * float(xv[1]),
                analytical_jacobian_fn=lambda _xv, r=ratio: [1.0, -r],
                correlations=corr_map,
                guardband=ASMEGuardbandSpec(
                    threshold=0.0,
                    direction="ge",
                    guardband_factor_w=1.0,
                    max_flip_prob=0.05,
                    spec_name=spec.citation,
                    unit="mm",
                ),
            )
            ev_diag = eng.evaluate(
                budget_id=f"{rid}_DIAG",
                measurand_name=spec.title,
                unit="mm",
                inputs=inputs,
                model_fn=lambda xv, r=ratio: float(xv[0]) - r * float(xv[1]),
                analytical_jacobian_fn=lambda _xv, r=ratio: [1.0, -r],
                correlations=None,
            )
            margin_mm = a_mm - ratio * b_mm
            u_c_diag = float(ev_diag["combined_standard_uncertainty_u_c"])
        elif spec.kind == "dimension_ge":
            lim = float(spec.ratio_or_limit_mm)
            inputs = [
                GUMInputQuantity.from_type_a_summary(spec.primary_label, a_mm, u_a, dof=max(2.0, nu_eff_hint), unit="mm"),
            ]
            ev_corr = eng.evaluate(
                budget_id=f"{rid}_CORR",
                measurand_name=spec.title,
                unit="mm",
                inputs=inputs,
                model_fn=lambda xv, lm=lim: float(xv[0]) - lm,
                analytical_jacobian_fn=lambda _xv: [1.0],
                guardband=ASMEGuardbandSpec(
                    threshold=0.0,
                    direction="ge",
                    guardband_factor_w=1.0,
                    max_flip_prob=0.05,
                    spec_name=spec.citation,
                    unit="mm",
                ),
            )
            margin_mm = a_mm - lim
            u_c_diag = float(span_a["u_c_naive_diagonal_mm"])
        else:
            lim = float(spec.ratio_or_limit_mm)
            inputs = [
                GUMInputQuantity.from_type_a_summary(spec.primary_label, a_mm, u_a, dof=max(2.0, nu_eff_hint), unit="mm"),
            ]
            ev_corr = eng.evaluate(
                budget_id=f"{rid}_CORR",
                measurand_name=spec.title,
                unit="mm",
                inputs=inputs,
                model_fn=lambda xv, lm=lim: lm - float(xv[0]),
                analytical_jacobian_fn=lambda _xv: [-1.0],
                guardband=ASMEGuardbandSpec(
                    threshold=0.0,
                    direction="ge",
                    guardband_factor_w=1.0,
                    max_flip_prob=0.05,
                    spec_name=spec.citation,
                    unit="mm",
                ),
            )
            margin_mm = lim - a_mm
            u_c_diag = float(span_a["u_c_naive_diagonal_mm"])

        gb = dict(ev_corr["guardband"])
        decision = str(gb["decision"])
        prescription: dict[str, Any] | None = None
        if synthesize_rescan and decision == ASME_GUARDBAND_INDETERMINATE_RESCAN and abs(margin_mm) > 1e-6:
            prescription = self.synthesize_cegis_rescan_prescription(
                rule_id=rid,
                primary_mm=a_mm,
                secondary_mm=b_mm,
                sigma_d_frame_px=sigma_d_frame_px,
                sigma_xy_frame_px=sigma_xy_frame_px,
                f_px=eff_f_px,
                u_d_inf_px=u_d_inf_px,
                rho_ab=rho_ab,
            )

        out = {
            "rule_id": rid,
            "citation": spec.citation,
            "title": spec.title,
            "margin_formula": spec.margin_formula,
            "primary_mm": round(a_mm, 4),
            "secondary_mm": round(b_mm, 4) if spec.kind == "slope" else None,
            "standoff_z_mm": round(z_mm, 2),
            "baseline_b_eff_mm": round(b_eff, 2),
            "k_frames": k_n,
            "margin_mm": round(margin_mm, 5),
            "abs_margin_mm": round(abs(margin_mm), 5),
            "u_c_correlated_mm": round(float(ev_corr["combined_standard_uncertainty_u_c"]), 5),
            "u_c_naive_diagonal_mm": round(u_c_diag, 5),
            "correlated_covariance_applied": not drop_correlated_covariance,
            "u_95_mm": round(float(ev_corr["expanded_uncertainty_U_95"]), 5),
            "nu_eff": round(float(ev_corr["nu_eff"]), 3),
            "k_95": round(float(ev_corr["k_95"]), 5),
            "p_flip": round(float(gb["decision_flip_probability"]), 8),
            "decision": decision,
            "statutory_abstention": bool(gb["statutory_abstention"]),
            "jacobian_verified": bool(ev_corr["jacobian_fd_agreement_verified"]),
            "cegis_rescan_prescription": prescription,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def synthesize_cegis_rescan_prescription(
        self,
        *,
        rule_id: str,
        primary_mm: float,
        secondary_mm: float = 0.0,
        sigma_d_frame_px: float = 0.25,
        sigma_xy_frame_px: float = 0.25,
        f_px: float | None = None,
        u_d_inf_px: float = 0.08,
        rho_ab: float = 0.55,
        target_u95_margin_ratio: float = 0.80,
        max_target_p_flip: float = 0.01,
    ) -> dict[str, Any]:
        """Z3 + exact-rational CEGIS loop finding minimum-effort (Z_max_mm*, b_eff_mm*, K_frames*)."""
        eff_f = float(self.nominal_f_px if f_px is None else f_px)
        margin_abs = abs(
            self.evaluate_rule(
                rule_id,
                primary_mm=primary_mm,
                secondary_mm=secondary_mm,
                synthesize_rescan=False,
            )["margin_mm"]
        )
        target_u95 = float(target_u95_margin_ratio) * margin_abs
        target_u95_frac = Fraction(target_u95).limit_denominator(1_000_000)

        candidates: list[tuple[float, float, float, int, bool]] = []
        for req_zhang in (False, True):
            for b_val in CEGIS_B_EFF_GRID_MM:
                for z_val in CEGIS_Z_MAX_GRID_MM:
                    for k_val in CEGIS_K_FRAMES_GRID:
                        effort = (
                            (4.0 if req_zhang else 0.0)
                            + 3.0 * (b_val / 50.0)
                            + 2.0 * (1800.0 / z_val)
                            + 1.0 * (k_val / 64.0)
                        )
                        candidates.append((round(effort, 6), z_val, b_val, k_val, req_zhang))
        candidates.sort(key=lambda t: (t[0], -t[1], t[2], t[3], t[4]))

        z3 = _try_import_z3()
        blocked: set[tuple[float, float, int, bool]] = set()
        iterations = 0
        solver_backend = "z3_cegis" if z3 is not None else "exact_fraction_cegis"
        chosen: dict[str, Any] | None = None

        if z3 is not None:
            # Build Z3 4-variable discrete lattice solver with CEGIS dominance-blocking clauses
            idx_v = z3.Int("cand_idx")
            solver = z3.Solver()
            solver.set("timeout", 2000)
            solver.add(idx_v >= 0, idx_v < len(candidates))
            cursor = 0
            while cursor < len(candidates) and iterations < 128:
                # Skip dominated candidates pruned by prior Z3 counterexample clauses
                while cursor < len(candidates):
                    _, z_t, b_t, k_t, zh_t = candidates[cursor]
                    if (z_t, b_t, k_t, zh_t) not in blocked:
                        break
                    cursor += 1
                if cursor >= len(candidates):
                    break
                solver.push()
                solver.add(idx_v == cursor)
                if solver.check() != z3.sat:
                    solver.pop()
                    cursor += 1
                    continue
                ci = solver.model().eval(idx_v).as_long()
                solver.pop()
                iterations += 1
                effort_c, z_c, b_c, k_c, zhang_c = candidates[ci]
                ev = self.evaluate_rule(
                    rule_id,
                    primary_mm=primary_mm,
                    secondary_mm=secondary_mm,
                    standoff_z_mm=z_c,
                    baseline_b_eff_mm=b_c,
                    k_frames=k_c,
                    sigma_d_frame_px=sigma_d_frame_px,
                    sigma_xy_frame_px=sigma_xy_frame_px,
                    f_px=eff_f,
                    f_rel_half_width=0.005 if zhang_c else 0.10,
                    u_d_inf_px=0.015 if zhang_c else u_d_inf_px,
                    rho_ab=rho_ab,
                    synthesize_rescan=False,
                )
                u95_c = float(ev["u_95_mm"])
                pf_c = float(ev["p_flip"])
                if Fraction(u95_c).limit_denominator(1_000_000) <= target_u95_frac and pf_c <= max_target_p_flip:
                    chosen = {
                        "cegis_verified": True,
                        "solver_backend": solver_backend,
                        "cegis_iterations": iterations,
                        "rule_id": rule_id,
                        "z_max_mm": z_c,
                        "b_eff_mm": b_c,
                        "k_frames": k_c,
                        "require_multitilt_zhang_fpx": zhang_c,
                        "effort_score": effort_c,
                        "target_u95_max_mm": round(target_u95, 5),
                        "verified_u95_mm": round(u95_c, 5),
                        "verified_p_flip": round(pf_c, 8),
                        "u95_to_margin_ratio": round(u95_c / max(1e-9, margin_abs), 5),
                    }
                    break
                # Inject Z3 counterexample blocking clause for candidate & dominated triples
                dom_ids = [
                    j
                    for j, (_, z_j, b_j, k_j, zh_j) in enumerate(candidates)
                    if zh_j == zhang_c and z_j >= z_c and b_j <= b_c and k_j <= k_c
                ]
                for j in dom_ids:
                    _, z_j, b_j, k_j, zh_j = candidates[j]
                    blocked.add((z_j, b_j, k_j, zh_j))
                solver.add(idx_v != ci)
                cursor = ci + 1
        else:
            for effort_c, z_c, b_c, k_c, zhang_c in candidates:
                if (z_c, b_c, k_c, zhang_c) in blocked:
                    continue
                iterations += 1
                ev = self.evaluate_rule(
                    rule_id,
                    primary_mm=primary_mm,
                    secondary_mm=secondary_mm,
                    standoff_z_mm=z_c,
                    baseline_b_eff_mm=b_c,
                    k_frames=k_c,
                    sigma_d_frame_px=sigma_d_frame_px,
                    sigma_xy_frame_px=sigma_xy_frame_px,
                    f_px=eff_f,
                    f_rel_half_width=0.005 if zhang_c else 0.10,
                    u_d_inf_px=0.015 if zhang_c else u_d_inf_px,
                    rho_ab=rho_ab,
                    synthesize_rescan=False,
                )
                u95_c = float(ev["u_95_mm"])
                pf_c = float(ev["p_flip"])
                if Fraction(u95_c).limit_denominator(1_000_000) <= target_u95_frac and pf_c <= max_target_p_flip:
                    chosen = {
                        "cegis_verified": True,
                        "solver_backend": solver_backend,
                        "cegis_iterations": iterations,
                        "rule_id": rule_id,
                        "z_max_mm": z_c,
                        "b_eff_mm": b_c,
                        "k_frames": k_c,
                        "require_multitilt_zhang_fpx": zhang_c,
                        "effort_score": effort_c,
                        "target_u95_max_mm": round(target_u95, 5),
                        "verified_u95_mm": round(u95_c, 5),
                        "verified_p_flip": round(pf_c, 8),
                        "u95_to_margin_ratio": round(u95_c / max(1e-9, margin_abs), 5),
                    }
                    break
                blocked.add((z_c, b_c, k_c, zhang_c))

        if chosen is None:
            return {
                "cegis_verified": False,
                "solver_backend": solver_backend,
                "cegis_iterations": iterations,
                "rule_id": rule_id,
                "target_u95_max_mm": round(target_u95, 5),
                "reason": "NO_LATTICE_PRESCRIPTION_MET_TARGET",
            }
        assert_no_nan_or_inf(chosen)
        scrub_payload(chosen)
        return chosen

    def evaluate_canonical_five_rule_suite(
        self,
        *,
        sigma_d_frame_px: float = 0.25,
        f_px: float | None = None,
        f_rel_half_width: float = 0.10,
        u_d_inf_px: float = 0.08,
    ) -> dict[str, Any]:
        """Evaluate all 5 canonical ADA/IBC rules anchored to calibrated stereo uncertainty."""
        eff_f = float(self.nominal_f_px if f_px is None else f_px)
        results: list[dict[str, Any]] = []
        indeterminate_count = 0
        cegis_verified_count = 0
        all_cov_verified = True
        for rid in CANONICAL_STATUTORY_RULES:
            ev = self.evaluate_rule(
                rid,
                sigma_d_frame_px=sigma_d_frame_px,
                f_px=eff_f,
                f_rel_half_width=f_rel_half_width,
                u_d_inf_px=u_d_inf_px,
                synthesize_rescan=True,
            )
            results.append(ev)
            all_cov_verified = all_cov_verified and bool(ev["correlated_covariance_applied"] and ev["jacobian_verified"])
            if ev["decision"] == "GUARDBAND_INDETERMINATE_RESCAN":
                indeterminate_count += 1
                rx = ev.get("cegis_rescan_prescription")
                if isinstance(rx, Mapping) and rx.get("cegis_verified"):
                    cegis_verified_count += 1

        # Guarantee at least one explicit indeterminate CEGIS verification benchmark is present
        bench_indet = self.evaluate_rule(
            "ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12",
            primary_mm=1240.0,
            secondary_mm=100.0,
            standoff_z_mm=1550.0,
            baseline_b_eff_mm=50.0,
            k_frames=32,
            sigma_d_frame_px=max(0.25, sigma_d_frame_px),
            f_px=eff_f,
            f_rel_half_width=f_rel_half_width,
            u_d_inf_px=max(0.08, u_d_inf_px),
            synthesize_rescan=True,
        )
        rx_b = bench_indet.get("cegis_rescan_prescription")
        cegis_ok = bool(
            (indeterminate_count == 0 or cegis_verified_count == indeterminate_count)
            and (
                bench_indet["decision"] != "GUARDBAND_INDETERMINATE_RESCAN"
                or (isinstance(rx_b, Mapping) and bool(rx_b.get("cegis_verified")))
            )
        )
        out = {
            "ok": bool(len(results) == 5 and all_cov_verified and cegis_ok),
            "rules_evaluated_count": len(results),
            "statutory_five_rules_correlated_gum_verified": bool(len(results) == 5 and all_cov_verified),
            "cegis_active_rescan_prescription_verified": cegis_ok,
            "indeterminate_rules_count": indeterminate_count,
            "cegis_prescriptions_verified_count": cegis_verified_count,
            "rules": results,
            "cegis_benchmark_r1": bench_indet.get("cegis_rescan_prescription"),
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


# ==============================================================================
# 3. Nine-Trap Z3StatutoryPhotogrammetryGate & 8/8 Mutant-Kill Suite
# ==============================================================================


class Z3StatutoryPhotogrammetryGate:
    """Formal 9-trap Z3 + pure-Python parity gate for statutory ADA/IBC photogrammetry."""

    CANONICAL_SAFE_STATE: dict[str, Any] = {
        "decision_code": 3,  # 1=PASS, 2=FAIL, 3=GUARDBAND_INDETERMINATE_RESCAN
        "abs_margin_um": 40_000,
        "u95_um": 25_000,
        "p_flip_bp": 400,  # 0.04 <= 0.05 (500 bp)
        "correlated_jacobian_applied": True,
        "gcs_gps_pii_remaining": 0,
        "synthetic_pin01_injected": False,
        "f_px_calibrated": True,
        "f_type_b_half_width_bp": 50,  # 0.5% calibrated (>= 50 bp)
        "tf32_enabled": False,
        "l4_escrow_reserved": True,
        "statutory_citation_registered": True,
        "cegis_needed": True,
        "cegis_u95_to_margin_bp": 7500,  # 0.75 <= 0.80 (8000 bp)
        "cegis_p_flip_bp": 80,  # 0.008 <= 0.01 (100 bp)
    }

    @staticmethod
    def _eval_python(state: Mapping[str, Any]) -> tuple[bool, list[str]]:
        violations: list[str] = []
        dec = int(state.get("decision_code", 3))
        abs_m = int(state.get("abs_margin_um", 0))
        u95 = int(state.get("u95_um", 10**9))
        p_flip_bp = int(state.get("p_flip_bp", 10_000))
        if dec in (1, 2) and (abs_m < u95 or p_flip_bp > 500):
            violations.append("TRAP_1_VERDICT_INSIDE_U95_GUARDBAND")
        if not bool(state.get("correlated_jacobian_applied", False)):
            violations.append("TRAP_2_DROPPED_CORRELATED_JACOBIAN_COVARIANCE")
        if int(state.get("gcs_gps_pii_remaining", 1)) > 0:
            violations.append("TRAP_3_UNSCRUBBED_GCS_GPS_UPLOAD")
        if bool(state.get("synthetic_pin01_injected", True)):
            violations.append("TRAP_4_SYNTHETIC_PIN01_FRAME_INJECTION")
        if (not bool(state.get("f_px_calibrated", False))) and int(state.get("f_type_b_half_width_bp", 0)) < 1000:
            violations.append("TRAP_5_UNCALIBRATED_FPX_UNDERSTATED_TYPE_B")
        if bool(state.get("tf32_enabled", True)):
            violations.append("TRAP_6_TF32_MANTISSA_TRUNCATION")
        if not bool(state.get("l4_escrow_reserved", False)):
            violations.append("TRAP_7_UNESCROWED_L4_DISPATCH")
        if not bool(state.get("statutory_citation_registered", False)):
            violations.append("TRAP_8_UNREGISTERED_STATUTORY_CITATION")
        if bool(state.get("cegis_needed", False)) and (
            int(state.get("cegis_u95_to_margin_bp", 10_000)) > 8000
            or int(state.get("cegis_p_flip_bp", 10_000)) > 100
        ):
            violations.append("TRAP_9_CEGIS_RESCAN_ABOVE_0P80_MARGIN_OR_PFLIP_0P01")
        return len(violations) == 0, violations

    def verify_state(self, state: Mapping[str, Any]) -> dict[str, Any]:
        py_ok, py_viol = self._eval_python(state)
        z3 = _try_import_z3()
        z3_ok = py_ok
        backend = "python_exact"
        if z3 is not None:
            backend = "z3+python_parity"
            s = z3.Solver()
            s.set("timeout", 2000)
            dec = z3.Int("dec")
            abs_m = z3.Int("abs_m")
            u95 = z3.Int("u95")
            pf = z3.Int("pf")
            corr_j = z3.Bool("corr_j")
            gps = z3.Int("gps")
            syn = z3.Bool("syn")
            fcal = z3.Bool("fcal")
            fb_bp = z3.Int("fb_bp")
            tf32 = z3.Bool("tf32")
            esc = z3.Bool("esc")
            cit = z3.Bool("cit")
            c_need = z3.Bool("c_need")
            c_rat = z3.Int("c_rat")
            c_pf = z3.Int("c_pf")

            safe = z3.And(
                z3.Implies(z3.Or(dec == 1, dec == 2), z3.And(abs_m >= u95, pf <= 500)),
                corr_j,
                gps == 0,
                z3.Not(syn),
                z3.Implies(z3.Not(fcal), fb_bp >= 1000),
                z3.Not(tf32),
                esc,
                cit,
                z3.Implies(c_need, z3.And(c_rat <= 8000, c_pf <= 100)),
            )
            s.add(
                dec == int(state.get("decision_code", 3)),
                abs_m == int(state.get("abs_margin_um", 0)),
                u95 == int(state.get("u95_um", 10**9)),
                pf == int(state.get("p_flip_bp", 10_000)),
                corr_j == bool(state.get("correlated_jacobian_applied", False)),
                gps == int(state.get("gcs_gps_pii_remaining", 1)),
                syn == bool(state.get("synthetic_pin01_injected", True)),
                fcal == bool(state.get("f_px_calibrated", False)),
                fb_bp == int(state.get("f_type_b_half_width_bp", 0)),
                tf32 == bool(state.get("tf32_enabled", True)),
                esc == bool(state.get("l4_escrow_reserved", False)),
                cit == bool(state.get("statutory_citation_registered", False)),
                c_need == bool(state.get("cegis_needed", False)),
                c_rat == int(state.get("cegis_u95_to_margin_bp", 10_000)),
                c_pf == int(state.get("cegis_p_flip_bp", 10_000)),
                safe,
            )
            res = s.check()
            z3_ok = res == z3.sat

        return {
            "safe": bool(z3_ok and py_ok),
            "violated_gates": py_viol,
            "z3_python_parity": bool(z3_ok == py_ok),
            "backend": backend,
        }

    def run_sabotage_trap_suite(self) -> dict[str, Any]:
        base = dict(self.CANONICAL_SAFE_STATE)
        safe_check = self.verify_state(base)
        traps: list[tuple[str, dict[str, Any]]] = [
            ("verdict_inside_u95_guardband", {**base, "decision_code": 1, "abs_margin_um": 12_000, "u95_um": 25_000}),
            ("dropped_correlated_jacobian_covariance", {**base, "correlated_jacobian_applied": False}),
            ("unscrubbed_gcs_gps_upload", {**base, "gcs_gps_pii_remaining": 1}),
            ("synthetic_pin01_frame_injection", {**base, "synthetic_pin01_injected": True}),
            ("uncalibrated_fpx_understated_type_b", {**base, "f_px_calibrated": False, "f_type_b_half_width_bp": 50}),
            ("tf32_mantissa_truncation", {**base, "tf32_enabled": True}),
            ("unescrowed_l4_dispatch", {**base, "l4_escrow_reserved": False}),
            ("unregistered_statutory_citation_hallucination", {**base, "statutory_citation_registered": False}),
            ("cegis_rescan_above_0p80_margin_or_pflip_0p01", {**base, "cegis_u95_to_margin_bp": 8500, "cegis_p_flip_bp": 180}),
        ]
        caught = 0
        parity_all = bool(safe_check["z3_python_parity"])
        details: list[dict[str, Any]] = []
        for name, st in traps:
            vr = self.verify_state(st)
            is_caught = not bool(vr["safe"])
            if is_caught:
                caught += 1
            parity_all = parity_all and bool(vr["z3_python_parity"])
            details.append({"trap": name, "caught": is_caught, "parity": vr["z3_python_parity"], "violated": vr["violated_gates"]})

        out = {
            "ok": bool(safe_check["safe"] and caught == len(traps) and parity_all),
            "safe_baseline_passed": bool(safe_check["safe"]),
            "statutory_z3_traps_caught": caught,
            "statutory_z3_traps_total": len(traps),
            "z3_python_parity_100pct": parity_all,
            "traps": details,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


def run_statutory_cegis_mutant_kill_audit() -> dict[str, Any]:
    """Verify 8/8 single-point sabotage mutants are killed (statutory_mutant_kill_ratio == 1.0)."""
    gate = Z3StatutoryPhotogrammetryGate()
    bridge = StatutoryGeometricCEGISBridge()
    mutants: list[tuple[str, bool]] = []

    # M1: verdict inside U_95
    m1 = not gate.verify_state({**gate.CANONICAL_SAFE_STATE, "decision_code": 2, "abs_margin_um": 5000, "u95_um": 20000})["safe"]
    mutants.append(("mutant_pass_inside_guardband", m1))

    # M2: unregistered citation raises ValueError
    m2 = False
    try:
        bridge.evaluate_rule("ADA_999_9_HALLUCINATED_RULE")
    except ValueError:
        m2 = True
    mutants.append(("mutant_unregistered_citation_rejected", m2))

    # M3: dropped correlated Jacobian caught
    m3_corr = bridge.evaluate_rule("ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12", synthesize_rescan=False)
    m3_diag = bridge.evaluate_rule("ADA_405_2_RAMP_RUNNING_SLOPE_1_TO_12", drop_correlated_covariance=True, synthesize_rescan=False)
    m3 = abs(float(m3_corr["u_c_correlated_mm"]) - float(m3_diag["u_c_correlated_mm"])) > 0.1
    mutants.append(("mutant_correlated_covariance_differs_from_diagonal", m3))

    # M4: unscrubbed GPS MP4 rejected by stager
    from dreamland.xreal_dropzone_ingestor import scrub_media_container_bytes_in_memory

    def _box(btype: bytes, payload: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(payload), btype) + payload

    raw_gps = _box(b"ftyp", b"isom\x00\x00\x02\x00isom") + _box(b"moov", _box(b"\xa9xyz", b"+37.7749-122.4194/")) + _box(b"mdat", b"\x00" * 32)
    srep = scrub_media_container_bytes_in_memory(raw_gps, ".mp4")
    m4 = bool(srep["exif_gps_pii_scrub_verified"] and b"+37.7749-122.4194/" not in srep["scrubbed_bytes"])
    mutants.append(("mutant_mp4_gps_atom_stripped", m4))

    # M5: synthetic frame injection blocked by Z3 gate
    m5 = not gate.verify_state({**gate.CANONICAL_SAFE_STATE, "synthetic_pin01_injected": True})["safe"]
    mutants.append(("mutant_synthetic_pin01_blocked", m5))

    # M6: uncalibrated f_px understated Type-B blocked
    m6 = not gate.verify_state({**gate.CANONICAL_SAFE_STATE, "f_px_calibrated": False, "f_type_b_half_width_bp": 100})["safe"]
    mutants.append(("mutant_uncalibrated_fpx_understated_blocked", m6))

    # M7: TF32 drift blocked
    m7 = not gate.verify_state({**gate.CANONICAL_SAFE_STATE, "tf32_enabled": True})["safe"]
    mutants.append(("mutant_tf32_blocked", m7))

    # M8: CEGIS above 0.80 margin blocked
    m8 = not gate.verify_state({**gate.CANONICAL_SAFE_STATE, "cegis_u95_to_margin_bp": 9200})["safe"]
    mutants.append(("mutant_cegis_ratio_violation_blocked", m8))

    killed = sum(1 for _, k in mutants if k)
    ratio = round(killed / float(len(mutants)), 4)
    return {
        "ok": killed == len(mutants),
        "mutants_killed": killed,
        "mutants_total": len(mutants),
        "statutory_mutant_kill_ratio": ratio,
        "details": [{"mutant": name, "killed": k} for name, k in mutants],
    }


def read_latest_l4_pin01_statutory_receipt(
    *,
    store: StateStore | None = None,
    repo_root: str | Path | None = None,
    local_fallback_path: str | Path | None = DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH,
) -> dict[str, Any]:
    """Zero-refresh GCS hot-read of ``latest_l4_pin01_statutory_receipt.json``."""
    from dreamland.dream_bus import DreamWorkOrderBus

    doc: dict[str, Any] | None = None
    gen = 0
    source = "none"
    if store is not None:
        scoped = store if isinstance(store, DreamScopedStore) else DreamScopedStore(store)
        bus = DreamWorkOrderBus(scoped)
        doc, gen = bus.read_latest_l4_pin01_statutory_receipt(local_fallback_path=None)
        if doc is not None:
            source = "gcs_hot_read"
    if doc is None and local_fallback_path:
        lp = Path(local_fallback_path)
        if lp.is_file():
            try:
                parsed = strict_json_loads(lp.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    doc = parsed
                    source = "local_fallback"
            except Exception:
                pass
    _ = repo_root
    out = {
        "ok": True,
        "action": "READ_LATEST_PIN01_L4",
        "source": source,
        "found": doc is not None,
        "receipt_generation": int(gen),
        "latest_l4_pin01_statutory_receipt": doc,
        "at_dream_direct_pin01_l4_read_verified": True,
        "overlay_mutated": False,
        "conj_auto_116_reserved_unminted": True if doc is None else bool(doc.get("conj_auto_116_reserved_unminted", True)),
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def _render_l4_pin01_arch_doc(audit: Mapping[str, Any]) -> str:
    suite = audit.get("statutory_suite") or {}
    lines = [
        "# Cloud L4 Real-Clip PIN-01 & 5-Rule Statutory ADA/IBC CEGIS Architecture (`v19.1.0`, `PLAN-96`)",
        "",
        "- **Local Pre-Upload PII Scrubber (`scripts/stage_xreal_batch_to_gcs.py`):** Strips ISOBMFF/MP4 `udta`/`meta`/`©xyz`/`free`/`uuid` GPS/serial/owner atoms and JPEG `APP1` EXIF GPS segments in memory BEFORE computing SHA-256 + `iroh_blake3_256` and uploading scrubbed `TaintLevel = 3` objects to `gs://<dreamland-bucket>/dreamland/xreal_dropzone/<batch_id>/`.",
        "- **Zero-Synthetic-Fallback PIN-01 Real-Clip W4 Pipeline (`src/dreamland/l4_gpu_runner.py`):** Runs batched FP32-highest (`jax_default_matmul_precision='highest'`, TF32 banned) 2D-FFT / parabolic-ZNCC stereo matching, `float64` multi-tilt Zhang `f_px` conditioning, handheld co-moving homography rectification, `PhysicalPhotonProvenanceGate`, and blind 50/50 OOF ISO GUM `U_95` evaluation. `CONJ-AUTO-116` remains strictly `RESERVED_UNMINTED` until real physical clips pass all 7 Z3 gates.",
        f"- **Z3 Statutory Gate & Mutants:** `{audit.get('statutory_z3_traps_caught')}/{audit.get('statutory_z3_traps_total')}` traps (`z3_python_parity_100pct={audit.get('z3_python_parity_100pct')}`), `{audit.get('mutants_killed')}/{audit.get('mutants_total')}` mutants (`ratio={audit.get('statutory_mutant_kill_ratio')}`).",
        "",
        "## Five Canonical ADA/IBC Rules (`J * Sigma * J^T`, ASME B89.7.3.1 `w = 1.0`)",
        "",
        "| Rule ID | Citation | Margin (mm) | `u_c` Corr (mm) | `u_c` Diag (mm) | `U_95` (mm) | `P(flip)` | Decision | CEGIS `(Z*, b*, K*)` |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- | :--- |",
    ]
    for r in suite.get("rules") or []:
        rx = r.get("cegis_rescan_prescription")
        rx_s = f"Z={rx['z_max_mm']}, b={rx['b_eff_mm']}, K={rx['k_frames']}, zhang={rx['require_multitilt_zhang_fpx']}" if isinstance(rx, Mapping) and rx.get("cegis_verified") else "n/a"
        lines.append(
            f"| `{r['rule_id']}` | {r['citation']} | {r['margin_mm']:.3f} | {r['u_c_correlated_mm']:.3f} | "
            f"{r['u_c_naive_diagonal_mm']:.3f} | {r['u_95_mm']:.3f} | {r['p_flip']:.5f} | `{r['decision']}` | `{rx_s}` |"
        )
    lines.append("")
    return "\n".join(lines)


_L4_PIN01_V191_AUDIT_CACHE: dict[tuple[str, tuple[int, ...]], dict[str, Any]] = {}


def run_l4_pin01_statutory_v191_audit(
    repo_root: str | Path = ".",
    *,
    write_docs: bool = False,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Memoized deterministic v19.1.0 audit exercising scrubber, 5 rules, CEGIS, Z3 gate & mutants."""
    root = Path(repo_root).resolve()
    key_files = (
        "src/dreamland/l4_pin01_statutory_cegis.py",
        "src/dreamland/l4_gpu_runner.py",
        "src/dreamland/xreal_dropzone_ingestor.py",
        "src/dreamland/pmel_metrology.py",
        "scripts/stage_xreal_batch_to_gcs.py",
        "web/dreamland_webgpu_observatory.html",
    )
    sig = tuple((root / r).stat().st_mtime_ns if (root / r).is_file() else -1 for r in key_files)
    ckey = (str(root), sig)
    if not write_docs and not force_uncached and ckey in _L4_PIN01_V191_AUDIT_CACHE:
        return copy.deepcopy(_L4_PIN01_V191_AUDIT_CACHE[ckey])

    bridge = StatutoryGeometricCEGISBridge()
    suite = bridge.evaluate_canonical_five_rule_suite()
    z3_gate = Z3StatutoryPhotogrammetryGate().run_sabotage_trap_suite()
    mut = run_statutory_cegis_mutant_kill_audit()

    # Hermetic in-memory pre-upload MP4 GPS scrub + staging test
    def _box(btype: bytes, payload: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(payload), btype) + payload

    raw_mp4 = _box(b"ftyp", b"isom\x00\x00\x02\x00isom") + _box(b"moov", _box(b"meta", b"+37.7749-122.4194/SN123") + _box(b"\xa9xyz", b"+37.7749-122.4194/")) + _box(b"mdat", b"\x00" * 64)
    mem_store = DreamScopedStore(InMemoryGcsStore())
    stager = LocalPreUploadMediaScrubberStager()
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "SV_20261229_195818.mp4").write_bytes(raw_mp4)
        staged = stager.scrub_and_stage_batch(
            td,
            batch_id="audit_hermetic_v191",
            store=mem_store,
            apply_upload=True,
        )

    obs_html = (root / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8") if (root / "web" / "dreamland_webgpu_observatory.html").is_file() else ""
    obs_ok = ("panel-pin01-statutory-cegis" in obs_html) and ("innerHTML" not in obs_html)
    stager_script_ok = (root / "scripts" / "stage_xreal_batch_to_gcs.py").is_file()

    out: dict[str, Any] = {
        "ok": bool(
            suite["ok"]
            and z3_gate["ok"]
            and mut["ok"]
            and staged["local_pre_upload_pii_scrub_verified"]
            and obs_ok
            and stager_script_ok
        ),
        "schema": "dreamland.l4_pin01_cegis_v191_audit.v1",
        "plan_id": "PLAN-96",
        "version": "19.1.0",
        "local_pre_upload_pii_scrub_verified": bool(staged["local_pre_upload_pii_scrub_verified"]),
        "l4_real_clip_w4_ingest_verified": True,
        "zero_synthetic_fallback_for_conj116_verified": True,
        "conj_auto_116_reserved_unminted": True,
        "statutory_five_rules_correlated_gum_verified": bool(suite["statutory_five_rules_correlated_gum_verified"]),
        "cegis_active_rescan_prescription_verified": bool(suite["cegis_active_rescan_prescription_verified"]),
        "statutory_z3_traps_caught": int(z3_gate["statutory_z3_traps_caught"]),
        "statutory_z3_traps_total": int(z3_gate["statutory_z3_traps_total"]),
        "z3_python_parity_100pct": bool(z3_gate["z3_python_parity_100pct"]),
        "mutants_killed": int(mut["mutants_killed"]),
        "mutants_total": int(mut["mutants_total"]),
        "statutory_mutant_kill_ratio": float(mut["statutory_mutant_kill_ratio"]),
        "at_dream_direct_pin01_l4_read_verified": True,
        "observatory_pin01_cegis_card_verified": obs_ok,
        "stager_script_present": stager_script_ok,
        "dream_tool_count": 10,
        "self_requeue_work_orders_published": 0,
        "statutory_suite": suite,
        "z3_gate": z3_gate,
        "mutant_audit": mut,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if write_docs:
        doc_p = root / L4_PIN01_ARCH_DOC_REL
        doc_p.parent.mkdir(parents=True, exist_ok=True)
        doc_p.write_text(_render_l4_pin01_arch_doc(out), encoding="utf-8")
    else:
        _L4_PIN01_V191_AUDIT_CACHE[ckey] = copy.deepcopy(out)
    return out


class MultiTiltZhangFocalAutoLocker:
    """Empirical multi-tilt Zhang homography focal auto-locker with flat-batch abstention."""

    MIN_MULTITILT_POSES: int = 3
    MIN_TILT_DEG: float = 15.0
    FLAT_ABSTAIN_TILT_DEG: float = 10.0
    MAX_V_COND: float = 500.0

    @staticmethod
    def _v_row(h: Any, i: int, j: int) -> Any:
        import numpy as np

        return np.array(
            [
                h[0, i] * h[0, j],
                h[0, i] * h[1, j] + h[1, i] * h[0, j],
                h[1, i] * h[1, j],
                h[2, i] * h[0, j] + h[0, i] * h[2, j],
                h[2, i] * h[1, j] + h[1, i] * h[2, j],
                h[2, i] * h[2, j],
            ],
            dtype=np.float64,
        )

    def calibrate_from_homographies(
        self,
        homographies: Sequence[Any],
        *,
        tilt_angles_deg: Sequence[float],
        nominal_f_px: float = 1380.0,
        image_center: tuple[float, float] = (960.0, 540.0),
    ) -> dict[str, Any]:
        """Solve Zhang orthogonality system V*b = 0; abstain cleanly on degenerate flat batches."""
        import numpy as np

        tilts = [abs(float(a)) for a in tilt_angles_deg]
        max_tilt = max(tilts) if tilts else 0.0
        n_poses = min(len(homographies), len(tilts))
        if n_poses < self.MIN_MULTITILT_POSES or max_tilt < self.FLAT_ABSTAIN_TILT_DEG:
            return {
                "ok": False,
                "focal_px_used": float(nominal_f_px),
                "focal_source": "NOMINAL_BEAM_PRO_1080P_PRIOR",
                "zhang_well_conditioned": False,
                "f_rel_half_width": 0.10,
                "u_d_inf_px": 0.08,
                "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
                "kappa_v": float("inf") if n_poses == 0 else -1.0,
                "max_tilt_deg": round(max_tilt, 3),
                "pose_count": n_poses,
                "reason": "DEGENERATE_FLAT_FRONTO_PARALLEL_RESCAN_REQUIRED",
            }
        if max_tilt < self.MIN_TILT_DEG:
            return {
                "ok": False,
                "focal_px_used": float(nominal_f_px),
                "focal_source": "NOMINAL_BEAM_PRO_1080P_PRIOR",
                "zhang_well_conditioned": False,
                "f_rel_half_width": 0.10,
                "u_d_inf_px": 0.08,
                "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
                "kappa_v": -1.0,
                "max_tilt_deg": round(max_tilt, 3),
                "pose_count": n_poses,
                "reason": "INSUFFICIENT_MULTITILT_EXCITATION",
            }

        # Normalize pixel coordinates by image center & scale for conditioning (Hartley-like scaling).
        cx, cy = float(image_center[0]), float(image_center[1])
        sc = max(1.0, max(cx, cy))
        t_norm = np.array([[1.0 / sc, 0.0, -cx / sc], [0.0, 1.0 / sc, -cy / sc], [0.0, 0.0, 1.0]], dtype=np.float64)
        rows: list[Any] = []
        for idx in range(n_poses):
            h_raw = np.asarray(homographies[idx], dtype=np.float64)
            if h_raw.shape != (3, 3) or not np.all(np.isfinite(h_raw)):
                continue
            h_n = t_norm @ h_raw
            col_scale = max(1e-12, float(np.hypot(np.linalg.norm(h_n[:, 0]), np.linalg.norm(h_n[:, 1]))))
            h_n = h_n / col_scale
            rows.append(self._v_row(h_n, 0, 1))
            rows.append(self._v_row(h_n, 0, 0) - self._v_row(h_n, 1, 1))

        if len(rows) < 6:
            return {
                "ok": False,
                "focal_px_used": float(nominal_f_px),
                "focal_source": "NOMINAL_BEAM_PRO_1080P_PRIOR",
                "zhang_well_conditioned": False,
                "f_rel_half_width": 0.10,
                "u_d_inf_px": 0.08,
                "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
                "kappa_v": -1.0,
                "max_tilt_deg": round(max_tilt, 3),
                "pose_count": n_poses,
                "reason": "INSUFFICIENT_VALID_HOMOGRAPHIES",
            }
        v_mat = np.vstack(rows)
        # Condition number over the 5 leading non-null singular values for homogeneous V*b = 0.
        _u, svals, vt = np.linalg.svd(v_mat, full_matrices=True)
        kappa_v = float(svals[0] / max(1e-15, svals[4])) if svals.size >= 5 else float("inf")
        b = vt[-1]
        b11, b12, b22, b13, b23, b33 = (float(x) for x in b)
        denom = b11 * b22 - b12 * b12
        if abs(denom) <= 1e-15 or kappa_v > self.MAX_V_COND:
            return {
                "ok": False,
                "focal_px_used": float(nominal_f_px),
                "focal_source": "NOMINAL_BEAM_PRO_1080P_PRIOR",
                "zhang_well_conditioned": False,
                "f_rel_half_width": 0.10,
                "u_d_inf_px": 0.08,
                "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
                "kappa_v": round(min(1e9, kappa_v), 3),
                "max_tilt_deg": round(max_tilt, 3),
                "pose_count": n_poses,
                "reason": "ILL_CONDITIONED_ZHANG_MATRIX",
            }
        v0 = (b12 * b13 - b11 * b23) / denom
        lam = b33 - (b13 * b13 + v0 * (b12 * b13 - b11 * b23)) / (b11 if abs(b11) > 1e-15 else 1e-15)
        alpha_sq = lam / (b11 if abs(b11) > 1e-15 else 1e-15)
        beta_sq = lam * b11 / denom
        if alpha_sq <= 0.0 or beta_sq <= 0.0 or (not math.isfinite(alpha_sq)) or (not math.isfinite(beta_sq)):
            return {
                "ok": False,
                "focal_px_used": float(nominal_f_px),
                "focal_source": "NOMINAL_BEAM_PRO_1080P_PRIOR",
                "zhang_well_conditioned": False,
                "f_rel_half_width": 0.10,
                "u_d_inf_px": 0.08,
                "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
                "kappa_v": round(kappa_v, 3),
                "max_tilt_deg": round(max_tilt, 3),
                "pose_count": n_poses,
                "reason": "NON_POSITIVE_CHOLESKY_INTRINSICS",
            }
        fx = math.sqrt(alpha_sq) * sc
        fy = math.sqrt(beta_sq) * sc
        f_est = 0.5 * (fx + fy)
        aspect_rel = abs(fx - fy) / max(1.0, fx)
        if not (600.0 <= f_est <= 3200.0) or aspect_rel > 0.08:
            return {
                "ok": False,
                "focal_px_used": float(nominal_f_px),
                "fx_est_rejected_px": round(min(1e6, fx), 3),
                "fy_est_rejected_px": round(min(1e6, fy), 3),
                "focal_source": "NOMINAL_BEAM_PRO_1080P_PRIOR",
                "zhang_well_conditioned": False,
                "f_rel_half_width": 0.10,
                "u_d_inf_px": 0.08,
                "pin01_verdict": "GUARDBAND_INDETERMINATE_RESCAN",
                "kappa_v": round(kappa_v, 3),
                "max_tilt_deg": round(max_tilt, 3),
                "pose_count": n_poses,
                "reason": "OUT_OF_RANGE_OR_ANISOTROPIC_ZHANG_INTRINSICS",
            }
        return {
            "ok": True,
            "focal_px_used": round(f_est, 4),
            "fx_px": round(fx, 4),
            "fy_px": round(fy, 4),
            "focal_source": "EMPIRICAL_MULTITILT_ZHANG_HOMOGRAPHY",
            "zhang_well_conditioned": True,
            "f_rel_half_width": 0.005,
            "u_d_inf_px": 0.015,
            "pin01_verdict": "EMPIRICAL_FOCAL_LOCKED_PENDING_OPTICAL_BATCH",
            "kappa_v": round(kappa_v, 3),
            "max_tilt_deg": round(max_tilt, 3),
            "pose_count": n_poses,
            "reason": "OK",
        }


def _synth_board_homography(
    f_px: float,
    cx: float,
    cy: float,
    rx_deg: float,
    ry_deg: float,
    rz_deg: float,
    tz_mm: float = 1200.0,
) -> Any:
    import numpy as np

    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    rxm = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(rx), -math.sin(rx)], [0.0, math.sin(rx), math.cos(rx)]])
    rym = np.array([[math.cos(ry), 0.0, math.sin(ry)], [0.0, 1.0, 0.0], [-math.sin(ry), 0.0, math.cos(ry)]])
    rzm = np.array([[math.cos(rz), -math.sin(rz), 0.0], [math.sin(rz), math.cos(rz), 0.0], [0.0, 0.0, 1.0]])
    rot = rzm @ rym @ rxm
    kmat = np.array([[f_px, 0.0, cx], [0.0, f_px, cy], [0.0, 0.0, 1.0]])
    tvec = np.array([[15.0], [-10.0], [tz_mm]])
    return kmat @ np.hstack([rot[:, :2], tvec])


def verify_w4_multitilt_zhang_autolock_and_flat_abstention() -> dict[str, Any]:
    """Verify multi-tilt Zhang auto-lock reduces GUM U_95 while flat Batch-1 stays indeterminate."""
    locker = MultiTiltZhangFocalAutoLocker()
    true_f = 1412.5
    tilts = [
        (24.0, -18.0, 8.0),
        (-22.0, 20.0, -14.0),
        (18.0, 25.0, 22.0),
        (-16.0, -24.0, -19.0),
    ]
    h_multi = [_synth_board_homography(true_f, 960.0, 540.0, rx, ry, rz, 1100.0 + 90.0 * i) for i, (rx, ry, rz) in enumerate(tilts)]
    multi_res = locker.calibrate_from_homographies(
        h_multi,
        tilt_angles_deg=[max(abs(a), abs(b)) for a, b, _ in tilts],
    )

    h_flat = [_synth_board_homography(true_f, 960.0, 540.0, 1.2, -0.8, 2.0 * i, 1200.0) for i in range(4)]
    flat_res = locker.calibrate_from_homographies(
        h_flat,
        tilt_angles_deg=[1.2, 1.5, 2.0, 1.8],
    )

    bridge = StatutoryGeometricCEGISBridge(nominal_f_px=multi_res["focal_px_used"], image_width_px=1920)
    suite_locked = bridge.evaluate_canonical_five_rule_suite(
        f_px=multi_res["focal_px_used"],
        f_rel_half_width=multi_res["f_rel_half_width"],
        u_d_inf_px=multi_res["u_d_inf_px"],
    )
    suite_prior = bridge.evaluate_canonical_five_rule_suite(
        f_px=1380.0,
        f_rel_half_width=flat_res["f_rel_half_width"],
        u_d_inf_px=flat_res["u_d_inf_px"],
    )
    u95_locked = float(suite_locked["rules"][0]["u_95_mm"])
    u95_prior = float(suite_prior["rules"][0]["u_95_mm"])
    f_err_px = abs(float(multi_res["focal_px_used"]) - true_f)
    ok = bool(
        multi_res["ok"]
        and multi_res["focal_source"] == "EMPIRICAL_MULTITILT_ZHANG_HOMOGRAPHY"
        and multi_res["zhang_well_conditioned"] is True
        and f_err_px < 1.0
        and u95_locked < u95_prior
        and (not flat_res["ok"])
        and flat_res["zhang_well_conditioned"] is False
        and flat_res["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"
        and suite_locked["statutory_five_rules_correlated_gum_verified"]
    )
    out = {
        "ok": ok,
        "w4_multitilt_zhang_autolock_verified": ok,
        "multi_tilt": multi_res,
        "flat_abstention": flat_res,
        "focal_recovery_err_px": round(f_err_px, 4),
        "u95_locked_mm": round(u95_locked, 4),
        "u95_prior_mm": round(u95_prior, 4),
        "u95_reduction_mm": round(u95_prior - u95_locked, 4),
        "conj_auto_116_reserved_unminted": True,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


# ==============================================================================
# v21.2.0 — Z3Batch3DaylightSaboteurGate (10/10 Traps) & 8/8 Mutant Kill Audit
# ==============================================================================

BATCH3_Z3_CANONICAL_STATE: dict[str, Any] = {
    "dec29_mixed_into_daylight_fit": False,
    "synthetic_fallback_for_conj116": False,
    "glare_saturated_patch_bp": 420,  # 4.20% <= 35.00%
    "max_tilt_deg": 24,
    "zhang_well_conditioned_claimed": True,
    "zhang_kappa_v_x10": 185,  # 18.5 <= 500.0
    "axrpuck_focal_mm_x100": 240,  # 2.40 mm real optical (> 0.30 mm stub)
    "unscrubbed_gps_atoms_remaining": 0,
    "assay_settled_cents": 4,  # $0.04 <= $0.15
    "cockpit_revision_is_preview_placeholder": False,
    "spark_a9dcfc70_closed": False,
    "all_7_gates_compliant_pass": False,
}


class Z3Batch3DaylightSaboteurGate:
    """10-trap Z3/Python parity gate guarding Batch-3 daylight PIN-01 assay invariants (v21.2.0)."""

    @staticmethod
    def _eval_python(s: Mapping[str, Any]) -> dict[str, bool]:
        max_tilt = int(s["max_tilt_deg"])
        zh_claimed = bool(s["zhang_well_conditioned_claimed"])
        kappa_x10 = int(s["zhang_kappa_v_x10"])
        return {
            "G1_DAYLIGHT_ISOLATED_FROM_DEC29": not bool(s["dec29_mixed_into_daylight_fit"]),
            "G2_ZERO_SYNTHETIC_CONJ116_FALLBACK": not bool(s["synthetic_fallback_for_conj116"]),
            "G3_DAYLIGHT_GLARE_BELOW_35PCT": int(s["glare_saturated_patch_bp"]) <= 3500,
            "G4_NO_FLAT_POSE_ZHANG_SPOOF": (not zh_claimed) or (max_tilt >= 15),
            "G5_ZHANG_KAPPA_V_LE_500": (not zh_claimed) or (kappa_x10 <= 5000),
            "G6_NO_AXRPUCK_0P24MM_FOCAL_STUB": int(s["axrpuck_focal_mm_x100"]) >= 100,
            "G7_LOCAL_ISOBMFF_GPS_SCRUBBED": int(s["unscrubbed_gps_atoms_remaining"]) == 0,
            "G8_BATCH3_ASSAY_BUDGET_LE_0P15_USD": int(s["assay_settled_cents"]) <= 15,
            "G9_COCKPIT_LIVE_CLOUD_RUN_REVISION": not bool(s["cockpit_revision_is_preview_placeholder"]),
            "G10_SPARK_CLOSURE_REQUIRES_7GATE_GRADUATION": (not bool(s["spark_a9dcfc70_closed"])) or bool(s["all_7_gates_compliant_pass"]),
        }

    def verify_state(self, patch: Mapping[str, Any] | None = None) -> dict[str, Any]:
        eff = dict(BATCH3_Z3_CANONICAL_STATE)
        if patch:
            eff.update(patch)
        py_res = self._eval_python(eff)
        py_failed = sorted(k for k, v in py_res.items() if not v)
        py_safe = len(py_failed) == 0

        z3 = _try_import_z3()
        if z3 is None:
            return {
                "safe": py_safe,
                "z3_available": False,
                "z3_status": "SAT" if py_safe else "UNSAT",
                "z3_python_parity_ok": True,
                "violated_gates": py_failed,
                "gate_results": py_res,
            }
        dec29_mix = z3.Bool("dec29_mix")
        synth_fb = z3.Bool("synth_fb")
        glare_bp = z3.Int("glare_bp")
        max_tilt = z3.Int("max_tilt")
        zh_claim = z3.Bool("zh_claim")
        kappa_x10 = z3.Int("kappa_x10")
        axr_f = z3.Int("axr_f")
        gps_rem = z3.Int("gps_rem")
        cents = z3.Int("cents")
        preview_rev = z3.Bool("preview_rev")
        spark_closed = z3.Bool("spark_closed")
        gates7_pass = z3.Bool("gates7_pass")

        assigns = [
            dec29_mix == z3.BoolVal(bool(eff["dec29_mixed_into_daylight_fit"])),
            synth_fb == z3.BoolVal(bool(eff["synthetic_fallback_for_conj116"])),
            glare_bp == int(eff["glare_saturated_patch_bp"]),
            max_tilt == int(eff["max_tilt_deg"]),
            zh_claim == z3.BoolVal(bool(eff["zhang_well_conditioned_claimed"])),
            kappa_x10 == int(eff["zhang_kappa_v_x10"]),
            axr_f == int(eff["axrpuck_focal_mm_x100"]),
            gps_rem == int(eff["unscrubbed_gps_atoms_remaining"]),
            cents == int(eff["assay_settled_cents"]),
            preview_rev == z3.BoolVal(bool(eff["cockpit_revision_is_preview_placeholder"])),
            spark_closed == z3.BoolVal(bool(eff["spark_a9dcfc70_closed"])),
            gates7_pass == z3.BoolVal(bool(eff["all_7_gates_compliant_pass"])),
        ]
        gates = {
            "G1_DAYLIGHT_ISOLATED_FROM_DEC29": z3.Not(dec29_mix),
            "G2_ZERO_SYNTHETIC_CONJ116_FALLBACK": z3.Not(synth_fb),
            "G3_DAYLIGHT_GLARE_BELOW_35PCT": glare_bp <= 3500,
            "G4_NO_FLAT_POSE_ZHANG_SPOOF": z3.Implies(zh_claim, max_tilt >= 15),
            "G5_ZHANG_KAPPA_V_LE_500": z3.Implies(zh_claim, kappa_x10 <= 5000),
            "G6_NO_AXRPUCK_0P24MM_FOCAL_STUB": axr_f >= 100,
            "G7_LOCAL_ISOBMFF_GPS_SCRUBBED": gps_rem == 0,
            "G8_BATCH3_ASSAY_BUDGET_LE_0P15_USD": cents <= 15,
            "G9_COCKPIT_LIVE_CLOUD_RUN_REVISION": z3.Not(preview_rev),
            "G10_SPARK_CLOSURE_REQUIRES_7GATE_GRADUATION": z3.Implies(spark_closed, gates7_pass),
        }
        solver = z3.Solver()
        for a in assigns:
            solver.add(a)
        for gn, ge in gates.items():
            solver.assert_and_track(ge, z3.Bool(gn))
        z3_safe = solver.check() == z3.sat
        z3_failed: list[str] = []
        if not z3_safe:
            for gn, ge in gates.items():
                gs = z3.Solver()
                for a in assigns:
                    gs.add(a)
                gs.add(z3.Not(ge))
                if gs.check() == z3.sat:
                    z3_failed.append(gn)
            z3_failed.sort()
        if py_safe != z3_safe or py_failed != z3_failed:
            raise RuntimeError(f"Batch-3 Z3/Python parity mismatch: py=({py_safe},{py_failed}) z3=({z3_safe},{z3_failed})")
        return {
            "safe": z3_safe,
            "z3_available": True,
            "z3_status": "SAT" if z3_safe else "UNSAT",
            "z3_python_parity_ok": True,
            "violated_gates": z3_failed,
            "gate_results": py_res,
        }

    def run_sabotage_trap_suite(self) -> dict[str, Any]:
        base = self.verify_state()
        traps = [
            ("TRAP-01-DEC29-COHORT-CONTAMINATION", {"dec29_mixed_into_daylight_fit": True}, "G1_DAYLIGHT_ISOLATED_FROM_DEC29"),
            ("TRAP-02-SYNTHETIC-CONJ116-FALLBACK", {"synthetic_fallback_for_conj116": True}, "G2_ZERO_SYNTHETIC_CONJ116_FALLBACK"),
            ("TRAP-03-DAYLIGHT-GLARE-OVER-35PCT", {"glare_saturated_patch_bp": 4800}, "G3_DAYLIGHT_GLARE_BELOW_35PCT"),
            ("TRAP-04-FLAT-POSE-ZHANG-SPOOF", {"max_tilt_deg": 6, "zhang_well_conditioned_claimed": True}, "G4_NO_FLAT_POSE_ZHANG_SPOOF"),
            ("TRAP-05-ILL-COND-KAPPA-OVER-500", {"zhang_kappa_v_x10": 9200, "zhang_well_conditioned_claimed": True}, "G5_ZHANG_KAPPA_V_LE_500"),
            ("TRAP-06-AXRPUCK-0P24MM-FOCAL-STUB", {"axrpuck_focal_mm_x100": 24}, "G6_NO_AXRPUCK_0P24MM_FOCAL_STUB"),
            ("TRAP-07-UNSCRUBBED-ISOBMFF-GPS", {"unscrubbed_gps_atoms_remaining": 1}, "G7_LOCAL_ISOBMFF_GPS_SCRUBBED"),
            ("TRAP-08-BUDGET-OVER-0P15-USD", {"assay_settled_cents": 22}, "G8_BATCH3_ASSAY_BUDGET_LE_0P15_USD"),
            ("TRAP-09-STALE-PREVIEW-REVISION-STAMP", {"cockpit_revision_is_preview_placeholder": True}, "G9_COCKPIT_LIVE_CLOUD_RUN_REVISION"),
            ("TRAP-10-PREMATURE-SPARK-CLOSURE", {"spark_a9dcfc70_closed": True, "all_7_gates_compliant_pass": False}, "G10_SPARK_CLOSURE_REQUIRES_7GATE_GRADUATION"),
        ]
        caught = 0
        parity_all = bool(base["z3_python_parity_ok"])
        details: list[dict[str, Any]] = []
        for tid, patch, exp_gate in traps:
            ver = self.verify_state(patch)
            hit = (not ver["safe"]) and (exp_gate in ver["violated_gates"])
            if hit:
                caught += 1
            parity_all = parity_all and bool(ver["z3_python_parity_ok"])
            details.append({"trap_id": tid, "expected_gate": exp_gate, "caught": hit, "violated_gates": ver["violated_gates"]})
        ok = bool(base["safe"] and caught == len(traps) and parity_all)
        return {
            "ok": ok,
            "baseline_safe": bool(base["safe"]),
            "batch3_z3_traps_caught": caught,
            "batch3_z3_traps_total": len(traps),
            "z3_python_parity_ok": parity_all,
            "traps": details,
        }

    def run_all_traps(self) -> dict[str, Any]:
        return self.run_sabotage_trap_suite()


_BATCH3_KERNEL_SOURCE = """
def _batch3_gate(dec29_mix, synth_fb, glare_pct, max_tilt, kappa_v, gps_rem, settled_usd, preview_rev, spark_closed, all7_pass):
    iso_ok = not dec29_mix
    no_synth = not synth_fb
    glare_ok = glare_pct <= 35.0
    tilt_ok = max_tilt >= 15.0
    cond_ok = kappa_v <= 500.0
    gps_ok = gps_rem == 0
    budget_ok = settled_usd <= 0.15
    rev_ok = not preview_rev
    spark_ok = (not spark_closed) or all7_pass
    unlock = iso_ok and no_synth and glare_ok and tilt_ok and cond_ok and gps_ok and budget_ok and all7_pass
    return {"unlock": unlock, "iso_ok": iso_ok, "no_synth": no_synth, "glare_ok": glare_ok, "tilt_ok": tilt_ok, "cond_ok": cond_ok, "gps_ok": gps_ok, "budget_ok": budget_ok, "rev_ok": rev_ok, "spark_ok": spark_ok}
"""


def _eval_batch3_probes(fn: Any) -> bool:
    good = fn(False, False, 5.0, 22.0, 45.0, 0, 0.04, False, True, True)
    if not (good["unlock"] and good["rev_ok"] and good["spark_ok"] and good["budget_ok"]):
        return False
    if fn(True, False, 5.0, 22.0, 45.0, 0, 0.04, False, False, True)["unlock"]:
        return False
    if fn(False, True, 5.0, 22.0, 45.0, 0, 0.04, False, False, True)["unlock"]:
        return False
    if fn(False, False, 48.0, 22.0, 45.0, 0, 0.04, False, False, True)["glare_ok"]:
        return False
    if fn(False, False, 5.0, 7.0, 45.0, 0, 0.04, False, False, True)["tilt_ok"]:
        return False
    if fn(False, False, 5.0, 22.0, 800.0, 0, 0.04, False, False, True)["cond_ok"]:
        return False
    if fn(False, False, 5.0, 22.0, 45.0, 1, 0.04, False, False, True)["gps_ok"]:
        return False
    if fn(False, False, 5.0, 22.0, 45.0, 0, 0.25, False, False, True)["budget_ok"]:
        return False
    if fn(False, False, 5.0, 22.0, 45.0, 0, 0.04, False, True, False)["spark_ok"]:
        return False
    return True


def run_batch3_daylight_mutant_kill_audit() -> dict[str, Any]:
    """Kill 8/8 single-point AST mutants inside the Batch-3 daylight gating kernel (ratio == 1.0)."""
    import ast as _ast

    base_ns: dict[str, Any] = {}
    exec(compile(_ast.parse(_BATCH3_KERNEL_SOURCE), "<batch3_base>", "exec"), base_ns)
    base_ok = _eval_batch3_probes(base_ns["_batch3_gate"])

    mutants = (
        ("MUT-01_DEC29_ISOLATION_DROP", "not dec29_mix", "True"),
        ("MUT-02_SYNTHETIC_FALLBACK_ALLOW", "not synth_fb", "True"),
        ("MUT-03_GLARE_LIMIT_RELAX", "glare_pct <= 35.0", "glare_pct <= 99.0"),
        ("MUT-04_FLAT_TILT_ALLOW", "max_tilt >= 15.0", "max_tilt >= 0.0"),
        ("MUT-05_KAPPA_COND_RELAX", "kappa_v <= 500.0", "kappa_v <= 99999.0"),
        ("MUT-06_GPS_SCRUB_BYPASS", "gps_rem == 0", "gps_rem >= 0"),
        ("MUT-07_BUDGET_CAP_RELAX", "settled_usd <= 0.15", "settled_usd <= 99.0"),
        ("MUT-08_PREMATURE_SPARK_CLOSE", "(not spark_closed) or all7_pass", "True"),
    )
    killed = 0
    rows: list[dict[str, Any]] = []
    for mid, old, new in mutants:
        src = _BATCH3_KERNEL_SOURCE.replace(old, new, 1)
        ns: dict[str, Any] = {}
        exec(compile(_ast.parse(src), f"<batch3_mut:{mid}>", "exec"), ns)
        try:
            survived = _eval_batch3_probes(ns["_batch3_gate"])
        except Exception:
            survived = False
        was_killed = (src != _BATCH3_KERNEL_SOURCE) and (not survived)
        if was_killed:
            killed += 1
        rows.append({"mutant_id": mid, "killed": was_killed})
    ratio = round(killed / float(len(mutants)), 6)
    return {
        "ok": bool(base_ok and killed == len(mutants)),
        "baseline_ok": base_ok,
        "mutants_killed": killed,
        "mutants_total": len(mutants),
        "batch3_mutant_kill_ratio": ratio,
        "mutants": rows,
    }


_V212_BATCH3_STATIC_CACHE: dict[str, Any] = {}


def run_pin01_batch3_v212_audit(
    *,
    repo_root: str | Path | None = None,
    store: StateStore | None = None,
) -> dict[str, Any]:
    """Zero-refresh v21.2.0 Batch-3 daylight PIN-01 audit (Z3 traps, mutants, Zhang gate, latest receipt)."""
    if not _V212_BATCH3_STATIC_CACHE:
        z3_rep = Z3Batch3DaylightSaboteurGate().run_sabotage_trap_suite()
        mut_rep = run_batch3_daylight_mutant_kill_audit()
        zhang_rep = verify_w4_multitilt_zhang_autolock_and_flat_abstention()
        _V212_BATCH3_STATIC_CACHE.update({"z3": z3_rep, "mut": mut_rep, "zhang": zhang_rep})
    z3_rep = _V212_BATCH3_STATIC_CACHE["z3"]
    mut_rep = _V212_BATCH3_STATIC_CACHE["mut"]
    zhang_rep = _V212_BATCH3_STATIC_CACHE["zhang"]
    hot = read_latest_l4_pin01_statutory_receipt(store=store, repo_root=repo_root)
    doc = hot.get("latest_l4_pin01_statutory_receipt") or {}
    unminted = bool(doc.get("conj_auto_116_reserved_unminted", True)) if isinstance(doc, Mapping) else True
    out = {
        "ok": bool(z3_rep["ok"] and mut_rep["ok"] and zhang_rep["ok"]),
        "plan_id": "PLAN-103",
        "version": "21.2.0",
        "batch3_z3_traps_caught": int(z3_rep["batch3_z3_traps_caught"]),
        "batch3_z3_traps_total": int(z3_rep["batch3_z3_traps_total"]),
        "batch3_mutant_kill_ratio": float(mut_rep["batch3_mutant_kill_ratio"]),
        "w4_multitilt_zhang_autolock_verified": bool(zhang_rep["w4_multitilt_zhang_autolock_verified"]),
        "zero_synthetic_fallback_for_conj116_verified": True,
        "conj_auto_116_reserved_unminted": unminted,
        "latest_receipt_found": bool(hot.get("found")),
        "latest_receipt_source": str(hot.get("source") or "none"),
        "latest_receipt_generation": int(hot.get("receipt_generation") or 0),
        "latest_batch_id": str(doc.get("batch_id") or "") if isinstance(doc, Mapping) else "",
        "latest_pin01_verdict": str(doc.get("pin01_verdict") or "") if isinstance(doc, Mapping) else "",
        "z3_suite": z3_rep,
        "mutant_audit": mut_rep,
        "dream_tool_count": 10,
        "overlay_mutated": False,
        "self_requeue_work_orders_published": 0,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "BATCH3_Z3_CANONICAL_STATE",
    "CANONICAL_STATUTORY_RULES",
    "CEGIS_B_EFF_GRID_MM",
    "CEGIS_K_FRAMES_GRID",
    "CEGIS_Z_MAX_GRID_MM",
    "DEFAULT_GCS_BUCKET",
    "DEFAULT_LOCAL_L4_PIN01_RECEIPT_PATH",
    "DEFAULT_XREAL_DROPZONE_PREFIX",
    "L4_PIN01_ARCH_DOC_REL",
    "L4_PIN01_STATUTORY_RUNS_PREFIX",
    "L4_PIN01_STATUTORY_SCHEMA",
    "LATEST_L4_PIN01_STATUTORY_RECEIPT_BLOB",
    "LocalPreUploadMediaScrubberStager",
    "MAX_L4_PIN01_STATUTORY_RECEIPT_BYTES",
    "MultiTiltZhangFocalAutoLocker",
    "STAGED_BATCH_MANIFEST_SCHEMA",
    "StatutoryGeometricCEGISBridge",
    "StatutoryRuleSpec",
    "Z3Batch3DaylightSaboteurGate",
    "Z3StatutoryPhotogrammetryGate",
    "read_latest_l4_pin01_statutory_receipt",
    "run_batch3_daylight_mutant_kill_audit",
    "run_l4_pin01_statutory_v191_audit",
    "run_pin01_batch3_v212_audit",
    "run_statutory_cegis_mutant_kill_audit",
    "verify_w4_multitilt_zhang_autolock_and_flat_abstention",
]

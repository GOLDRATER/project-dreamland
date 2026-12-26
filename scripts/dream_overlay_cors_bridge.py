#!/usr/bin/env python3
"""Zero-bleed local CORS bridge watching GCS overlay_state.json generation without waking Cloud Run."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping, Protocol

_REPO_SRC = Path(__file__).resolve().parents[1] / "src"
if _REPO_SRC.is_dir() and str(_REPO_SRC) not in sys.path:
    sys.path.insert(0, str(_REPO_SRC))

from dream_mcp.json_strict import (  # noqa: E402
    assert_no_nan_or_inf,
    strict_json_dumps,
    strict_json_loads,
)
from dream_mcp.scrubber import scrub_payload  # noqa: E402

DEFAULT_BUCKET = "goldrater-aurora-artifacts"
DEFAULT_PROJECT = "goldrater-web"
OVERLAY_BLOB_PATH = "dreamland/live_overlay/overlay_state.json"
CAPSULE_BLOB_PATH = "dreamland/hippocampus/latest_capsule.json"
DEFAULT_BASE_ENTRY_OFFSET = 416
DEFAULT_BASE_SVD_RANK = 55
DEFAULT_D_IN = 128
DEFAULT_D_CORE = 12

_FORBIDDEN_BUCKET_SUBSTRINGS: tuple[str, ...] = (
    "goldrater-io-enterprise-web",
    "mlb-gold",
    "nfl-gold",
)


def validate_bucket_name(bucket_name: str) -> str:
    """Enforce Track A bucket isolation and block Track B or enterprise web buckets."""
    cleaned = str(bucket_name or "").strip()
    if not cleaned:
        raise ValueError("Bucket name must be non-empty.")
    lowered = cleaned.lower()
    for forbidden in _FORBIDDEN_BUCKET_SUBSTRINGS:
        if forbidden in lowered:
            raise ValueError(f"Bucket '{cleaned}' is blocked by Track A firewall policy ({forbidden}).")
    return cleaned


def _validate_dreamland_blob_path(blob_path: str) -> str:
    cleaned = str(blob_path or "").strip()
    if not cleaned.startswith("dreamland/"):
        raise ValueError(f"Blob path '{cleaned}' must stay scoped under the 'dreamland/' prefix.")
    return cleaned


class GenerationReader(Protocol):
    """Read-only generation-aware GCS reader contract."""

    def peek_generation(self, blob_path: str) -> int:
        ...

    def download_text(self, blob_path: str) -> tuple[str, int]:
        ...


class GcsGenerationReader:
    """Lightweight GCS metadata/media reader using ADC with REST token fallback ($0 Cloud Run wake)."""

    def __init__(self, bucket_name: str, *, project: str | None = None) -> None:
        self.bucket_name = validate_bucket_name(bucket_name)
        self.project = str(
            project
            or os.environ.get("GOOGLE_CLOUD_PROJECT")
            or os.environ.get("CLOUDSDK_CORE_PROJECT")
            or DEFAULT_PROJECT
        ).strip()
        self._client: Any | None = None
        self._use_rest = False
        self._lock = threading.RLock()

    def _get_client(self) -> Any:
        from google.cloud import storage

        if self._client is None:
            self._client = storage.Client(project=self.project)
        return self._client

    def _get_bearer_token(self) -> str:
        tok = os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN", "").strip()
        if tok:
            return tok
        tok_file = os.environ.get("CLOUDSDK_AUTH_ACCESS_TOKEN_FILE", "").strip()
        if tok_file and Path(tok_file).is_file():
            content = Path(tok_file).read_text(encoding="utf-8").strip()
            if content:
                return content
        proc = subprocess.run(
            ["gcloud", "auth", "print-access-token", "--quiet"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        token = (proc.stdout or "").strip()
        if proc.returncode != 0 or not token:
            raise RuntimeError(
                f"Failed to acquire GCS access token via gcloud (rc={proc.returncode}): "
                f"{(proc.stderr or '').strip()[:240]}"
            )
        return token

    def _rest_request(self, blob_path: str, *, alt_media: bool, timeout_s: float) -> tuple[int, str, int]:
        encoded_obj = urllib.parse.quote(blob_path, safe="")
        query = "alt=media" if alt_media else "fields=generation"
        url = f"https://storage.googleapis.com/storage/v1/b/{self.bucket_name}/o/{encoded_obj}?{query}"
        headers = {
            "Authorization": f"Bearer {self._get_bearer_token()}",
            "X-Goog-User-Project": self.project,
        }
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                hdr_gen = resp.headers.get("x-goog-generation")
                return resp.status, raw, int(hdr_gen) if hdr_gen and hdr_gen.isdigit() else 0
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return 404, "", 0
            raise

    def peek_generation(self, blob_path: str) -> int:
        safe_path = _validate_dreamland_blob_path(blob_path)
        with self._lock:
            if not self._use_rest:
                try:
                    from google.api_core import exceptions as api_exceptions
                    from google.auth import exceptions as auth_exceptions

                    try:
                        blob = self._get_client().bucket(self.bucket_name).blob(safe_path)
                        blob.reload()
                        return int(blob.generation or 0)
                    except api_exceptions.NotFound:
                        return 0
                    except auth_exceptions.DefaultCredentialsError:
                        self._use_rest = True
                except ImportError:
                    self._use_rest = True

            status, body, _ = self._rest_request(safe_path, alt_media=False, timeout_s=10.0)
            if status == 404:
                return 0
            meta = strict_json_loads(body)
            if not isinstance(meta, dict):
                return 0
            gen_raw = meta.get("generation", 0)
            return int(gen_raw or 0)

    def download_text(self, blob_path: str) -> tuple[str, int]:
        safe_path = _validate_dreamland_blob_path(blob_path)
        with self._lock:
            if not self._use_rest:
                try:
                    from google.api_core import exceptions as api_exceptions
                    from google.auth import exceptions as auth_exceptions

                    try:
                        blob = self._get_client().bucket(self.bucket_name).blob(safe_path)
                        blob.reload()
                        text = blob.download_as_text(encoding="utf-8")
                        return text, int(blob.generation or 0)
                    except api_exceptions.NotFound:
                        return "", 0
                    except auth_exceptions.DefaultCredentialsError:
                        self._use_rest = True
                except ImportError:
                    self._use_rest = True

            status, body, hdr_gen = self._rest_request(safe_path, alt_media=True, timeout_s=15.0)
            if status == 404:
                return "", 0
            gen = hdr_gen if hdr_gen > 0 else self.peek_generation(safe_path)
            return body, int(gen)


def _as_dict_records(val: Any) -> list[dict[str, Any]]:
    if isinstance(val, list):
        return [dict(item) for item in val if isinstance(item, Mapping)]
    if isinstance(val, Mapping):
        out: list[dict[str, Any]] = []
        for key, item in val.items():
            if isinstance(item, Mapping):
                row = dict(item)
                row.setdefault("key", str(key))
                out.append(row)
        return out
    return []


def _synthesize_recent_overlay_entries(
    *,
    overlay_memories: list[dict[str, Any]],
    sparks_list: list[dict[str, Any]],
    meditations_list: list[dict[str, Any]],
    crucible_list: list[dict[str, Any]],
    horizon_plans: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for mem in overlay_memories:
        item_id = str(mem.get("item_id") or mem.get("key") or "")
        rows.append(
            {
                "source": "overlay_memories",
                "item_id": item_id,
                "kind": str(mem.get("kind") or "MEMORY"),
                "title": str(mem.get("expression") or mem.get("title") or item_id),
                "summary": str(mem.get("summary") or ""),
                "sha12": str(mem.get("sha12") or ""),
            }
        )
    for spark in sparks_list:
        if str(spark.get("status", "INCUBATING")).upper() == "ASSIMILATED":
            continue
        spark_id = str(spark.get("spark_id") or spark.get("key") or "")
        rows.append(
            {
                "source": "sparks",
                "entry_id": spark_id,
                "title": str(spark.get("title") or spark_id),
                "summary": str(spark.get("content") or spark.get("hypothesis") or ""),
                "sha12": str(spark.get("sha12") or ""),
            }
        )
    for med in meditations_list:
        med_id = str(med.get("meditation_id") or med.get("entry_id") or med.get("key") or "")
        rows.append(
            {
                "source": "meditations",
                "entry_id": med_id,
                "title": str(med.get("title") or med_id),
                "summary": str(med.get("summary") or med.get("body") or med.get("content") or ""),
                "sha12": str(med.get("sha12") or ""),
            }
        )
    for verdict in crucible_list:
        verdict_id = str(verdict.get("conjecture_id") or verdict.get("verdict_id") or verdict.get("key") or "")
        rows.append(
            {
                "source": "crucible_verdicts",
                "entry_id": verdict_id,
                "title": str(verdict.get("title") or verdict.get("status") or verdict_id),
                "summary": str(verdict.get("summary") or verdict.get("reason") or verdict.get("candidate_expr") or ""),
                "sha12": str(verdict.get("sha12") or ""),
            }
        )
    for plan in horizon_plans:
        plan_id = str(plan.get("entry_id") or plan.get("plan_id") or plan.get("key") or "")
        rows.append(
            {
                "source": "horizon_plans",
                "entry_id": plan_id,
                "title": str(plan.get("title") or plan_id),
                "summary": str(plan.get("rationale") or ""),
                "sha12": str(plan.get("sha12") or ""),
            }
        )
    return rows[-25:]


class OverlayBridgeCache:
    """Thread-safe generation-keyed cache aligned to goldrater.dreamland.live_overlay_crdt.v1."""

    def __init__(self, reader: GenerationReader, *, bucket_name: str = DEFAULT_BUCKET) -> None:
        self.reader = reader
        self.bucket_name = validate_bucket_name(bucket_name)
        self._lock = threading.RLock()
        self._capsule_gen: int | None = None
        self._overlay_gen: int | None = None
        self._capsule_meta: dict[str, Any] = {
            "base_svd_rank": DEFAULT_BASE_SVD_RANK,
            "d_in": DEFAULT_D_IN,
            "d_core": DEFAULT_D_CORE,
            "capsule_merkle_head": "",
        }
        self._overlay_raw: dict[str, Any] = {}
        self._payload: dict[str, Any] = {
            "schema": "goldrater.dreamland.live_overlay_crdt.v1",
            "overlay_generation": 0,
            "capsule_generation": 0,
            "merkle_head_sha256": "",
            "base_entry_offset": DEFAULT_BASE_ENTRY_OFFSET,
            "live_chronicle_entries_count": 0,
            "drained_entries_count": 0,
            "total_merkle_entries": DEFAULT_BASE_ENTRY_OFFSET,
            "base_svd_rank": DEFAULT_BASE_SVD_RANK,
            "effective_svd_rank": DEFAULT_BASE_SVD_RANK,
            "overlay_memories_count": 0,
            "open_sparks_count": 0,
            "paused": False,
            "revoked": False,
            "recent_overlay_entries": [],
            "live_chronicle_entries": [],
            "overlay_memories": [],
        }

    def _build_payload(self, *, cur_ov_gen: int, cur_cap_gen: int) -> dict[str, Any]:
        raw = self._overlay_raw
        chronicle_raw = raw.get("chronicle_entries")
        if isinstance(chronicle_raw, list):
            chronicle_entries = [dict(e) for e in chronicle_raw if isinstance(e, Mapping)]
        elif isinstance(raw.get("entries"), list):
            chronicle_entries = [dict(e) for e in raw["entries"] if isinstance(e, Mapping)]
        elif isinstance(raw.get("overlay_entries"), list):
            chronicle_entries = [dict(e) for e in raw["overlay_entries"] if isinstance(e, Mapping)]
        else:
            chronicle_entries = []

        overlay_memories = _as_dict_records(raw.get("overlay_memories"))
        sparks_raw = raw.get("sparks")
        sparks_list = _as_dict_records(sparks_raw)
        meditations_list = _as_dict_records(raw.get("meditations"))
        crucible_list = _as_dict_records(raw.get("crucible_verdicts"))
        horizon_plans = _as_dict_records(raw.get("horizon_plans"))

        base_entry_offset = int(raw.get("base_entry_offset", DEFAULT_BASE_ENTRY_OFFSET))
        total_merkle_entries = base_entry_offset + len(chronicle_entries)
        merkle_head_sha256 = str(
            raw.get("merkle_head_sha256")
            or raw.get("base_merkle_head_sha256")
            or self._capsule_meta["capsule_merkle_head"]
            or ""
        )

        base_svd_rank = int(self._capsule_meta["base_svd_rank"])
        d_in = int(self._capsule_meta["d_in"])
        d_core = int(self._capsule_meta["d_core"])

        explicit_rank = raw.get("effective_svd_rank")
        if isinstance(explicit_rank, int) and not isinstance(explicit_rank, bool) and explicit_rank > 0:
            effective_svd_rank = int(explicit_rank)
        else:
            unique_live_ids: set[str] = {
                str(m.get("item_id"))
                for m in overlay_memories
                if m.get("item_id")
            }
            if isinstance(sparks_raw, Mapping):
                for key, val in sparks_raw.items():
                    if isinstance(val, Mapping):
                        sid = str(val.get("spark_id") or key)
                        if sid:
                            unique_live_ids.add(sid)
            max_null_rank = max(1, d_in - d_core)
            effective_svd_rank = min(max_null_rank, base_svd_rank + len(unique_live_ids))

        if chronicle_entries:
            recent_overlay_entries = [dict(e) for e in chronicle_entries[-25:]]
        else:
            recent_overlay_entries = _synthesize_recent_overlay_entries(
                overlay_memories=overlay_memories,
                sparks_list=sparks_list,
                meditations_list=meditations_list,
                crucible_list=crucible_list,
                horizon_plans=horizon_plans,
            )

        drained_shas = raw.get("drained_entry_shas")
        drained_count = len(drained_shas) if isinstance(drained_shas, list) else 0
        open_sparks_count = sum(
            1
            for s in sparks_list
            if str(s.get("status", "INCUBATING")).upper() != "ASSIMILATED"
        )

        payload: dict[str, Any] = {
            "schema": str(raw.get("schema") or "goldrater.dreamland.live_overlay_crdt.v1"),
            "overlay_generation": int(cur_ov_gen),
            "capsule_generation": int(cur_cap_gen),
            "merkle_head_sha256": merkle_head_sha256,
            "base_entry_offset": base_entry_offset,
            "live_chronicle_entries_count": len(chronicle_entries),
            "drained_entries_count": drained_count,
            "total_merkle_entries": total_merkle_entries,
            "base_svd_rank": base_svd_rank,
            "effective_svd_rank": effective_svd_rank,
            "overlay_memories_count": len(overlay_memories),
            "open_sparks_count": open_sparks_count,
            "paused": bool(raw.get("paused", False)),
            "revoked": bool(raw.get("revoked", False)),
            "recent_overlay_entries": recent_overlay_entries,
            "live_chronicle_entries": [dict(e) for e in chronicle_entries[-25:]],
            "overlay_memories": [dict(m) for m in overlay_memories[-25:]],
        }
        assert_no_nan_or_inf(payload)
        scrub_payload(payload)
        return payload

    def fetch_if_changed(self) -> dict[str, Any]:
        with self._lock:
            changed = False

            cur_cap_gen = int(self.reader.peek_generation(CAPSULE_BLOB_PATH))
            if cur_cap_gen != self._capsule_gen:
                if cur_cap_gen == 0:
                    self._capsule_meta = {
                        "base_svd_rank": DEFAULT_BASE_SVD_RANK,
                        "d_in": DEFAULT_D_IN,
                        "d_core": DEFAULT_D_CORE,
                        "capsule_merkle_head": "",
                    }
                else:
                    cap_text, dl_cap_gen = self.reader.download_text(CAPSULE_BLOB_PATH)
                    cur_cap_gen = int(dl_cap_gen or cur_cap_gen)
                    cap_doc = strict_json_loads(cap_text) if cap_text else {}
                    if not isinstance(cap_doc, dict):
                        raise ValueError("Capsule sidecar JSON must be an object.")
                    svd_tel = cap_doc.get("svd_core_telemetry")
                    svd_map = svd_tel if isinstance(svd_tel, Mapping) else {}
                    self._capsule_meta = {
                        "base_svd_rank": int(
                            svd_map.get("compressed_effective_rank", DEFAULT_BASE_SVD_RANK)
                        ),
                        "d_in": int(svd_map.get("d_in", DEFAULT_D_IN)),
                        "d_core": int(svd_map.get("d_core", DEFAULT_D_CORE)),
                        "capsule_merkle_head": str(cap_doc.get("merkle_head_sha256") or ""),
                    }
                self._capsule_gen = cur_cap_gen
                changed = True

            cur_ov_gen = int(self.reader.peek_generation(OVERLAY_BLOB_PATH))
            if cur_ov_gen != self._overlay_gen:
                if cur_ov_gen == 0:
                    self._overlay_raw = {}
                else:
                    ov_text, dl_ov_gen = self.reader.download_text(OVERLAY_BLOB_PATH)
                    cur_ov_gen = int(dl_ov_gen or cur_ov_gen)
                    ov_doc = strict_json_loads(ov_text) if ov_text else {}
                    if not isinstance(ov_doc, dict):
                        raise ValueError("Overlay state JSON must be an object.")
                    self._overlay_raw = ov_doc
                self._overlay_gen = cur_ov_gen
                changed = True

            if changed:
                self._payload = self._build_payload(
                    cur_ov_gen=int(self._overlay_gen or 0),
                    cur_cap_gen=int(self._capsule_gen or 0),
                )

            return self._payload


def make_handler(cache: OverlayBridgeCache) -> type[BaseHTTPRequestHandler]:
    """Build a CORS-enabled read-only HTTP request handler bound to cache."""

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, payload: Mapping[str, Any]) -> None:
            body = strict_json_dumps(dict(payload)).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            path = urllib.parse.urlsplit(self.path).path
            if path == "/state":
                self._send_json(200, cache.fetch_if_changed())
                return
            if path == "/health":
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "service": "dream-overlay-cors-bridge",
                        "bucket": cache.bucket_name,
                        "overlay_blob": OVERLAY_BLOB_PATH,
                    },
                )
                return
            self._send_json(404, {"ok": False, "error": "not_found"})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return Handler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zero-bleed local CORS bridge watching GCS overlay_state.json generation."
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("DREAMLAND_BRIDGE_HOST", "127.0.0.1"),
        help="Bind host (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("DREAMLAND_BRIDGE_PORT", "8765")),
        help="Bind port (default: 8765).",
    )
    parser.add_argument(
        "--bucket",
        default=os.environ.get("DREAMLAND_GCS_BUCKET", DEFAULT_BUCKET),
        help="GCS bucket holding dreamland/live_overlay/overlay_state.json.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Fetch once, emit strict JSON to stdout, and exit without starting HTTP server.",
    )
    args = parser.parse_args(argv)

    bucket_name = validate_bucket_name(args.bucket)
    reader = GcsGenerationReader(bucket_name)
    cache = OverlayBridgeCache(reader, bucket_name=bucket_name)

    if args.once:
        sys.stdout.write(strict_json_dumps(cache.fetch_if_changed()) + "\n")
        return 0

    server = ThreadingHTTPServer((args.host, int(args.port)), make_handler(cache))
    print(
        f"Watching gs://{bucket_name}/{OVERLAY_BLOB_PATH} on "
        f"http://{args.host}:{args.port}/state ($0 Cloud Run wake)..."
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

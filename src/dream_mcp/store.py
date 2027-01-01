"""Standalone GCS JSON state store with atomic if_generation_match locking and zero deletes."""

from __future__ import annotations

import threading
from typing import Any, Protocol

from dream_mcp import DEFAULT_STATE_BUCKET, MAX_WORK_ORDER_BYTES
from dream_mcp.json_strict import strict_json_dumps, strict_json_loads

DREAM_PREFIX = "dreamland/"
REVOKED_JTIS_BLOB = "mcp_auth/revoked_jtis.json"


class GenerationConflictError(RuntimeError):
    """Raised when an atomic GCS conditional write fails due to generation mismatch."""

    def __init__(
        self,
        blob_path: str,
        expected_generation: int | None,
        actual_generation: int | None = None,
    ) -> None:
        self.blob_path = blob_path
        self.expected_generation = expected_generation
        self.actual_generation = actual_generation
        super().__init__(
            f"GCS generation conflict on '{blob_path}': "
            f"expected={expected_generation}, actual={actual_generation}"
        )


class PayloadTooLargeError(ValueError):
    """Raised when a serialized JSON object exceeds its configured byte limit."""

    def __init__(self, blob_path: str, size_bytes: int, max_bytes: int) -> None:
        self.blob_path = blob_path
        self.size_bytes = size_bytes
        self.max_bytes = max_bytes
        super().__init__(
            f"Payload for '{blob_path}' is {size_bytes} bytes, exceeding limit {max_bytes} bytes"
        )


class StateStore(Protocol):
    """Zero-delete JSON storage contract."""

    bucket_name: str

    def read_json(self, blob_path: str) -> tuple[dict[str, Any] | list[Any] | None, int]:
        """Return (parsed_json_or_none, generation). Missing objects return (None, 0)."""
        ...

    def write_json(
        self,
        blob_path: str,
        payload: dict[str, Any] | list[Any],
        *,
        if_generation_match: int | None = None,
        max_bytes: int | None = None,
    ) -> tuple[int, int]:
        """Serialize with allow_nan=False and write atomically. Returns (new_generation, byte_len)."""
        ...

    def list_json_blobs(self, prefix: str) -> list[str]:
        """Return sorted blob paths ending with .json under the given prefix."""
        ...

    def get_generation(self, blob_path: str) -> int:
        """Return current blob generation integer without downloading payload (0 if missing)."""
        ...

    def get_blob_metadata(self, blob_path: str) -> tuple[int, int]:
        """Return authoritative (generation, size_bytes) for a blob ((0, 0) if missing)."""
        ...


class InMemoryGcsStore:
    """Thread-safe in-memory simulation of GCS JSON generation locking (zero deletes)."""

    def __init__(self, bucket_name: str = DEFAULT_STATE_BUCKET) -> None:
        self.bucket_name = bucket_name
        self._lock = threading.RLock()
        self._objects: dict[str, tuple[bytes, int]] = {}

    def get_generation(self, blob_path: str) -> int:
        with self._lock:
            entry = self._objects.get(blob_path)
            return 0 if entry is None else int(entry[1])

    def get_blob_metadata(self, blob_path: str) -> tuple[int, int]:
        with self._lock:
            entry = self._objects.get(blob_path)
            if entry is None:
                return 0, 0
            raw_bytes, generation = entry
            return int(generation), len(raw_bytes)

    def read_json(self, blob_path: str) -> tuple[dict[str, Any] | list[Any] | None, int]:
        with self._lock:
            entry = self._objects.get(blob_path)
            if entry is None:
                return None, 0
            raw_bytes, generation = entry
        parsed = strict_json_loads(raw_bytes)
        return parsed, generation

    def write_preencoded_json(
        self,
        blob_path: str,
        encoded: bytes,
        *,
        if_generation_match: int | None = None,
        max_bytes: int | None = None,
    ) -> tuple[int, int]:
        if max_bytes is not None and len(encoded) > max_bytes:
            raise PayloadTooLargeError(blob_path, len(encoded), max_bytes)
        with self._lock:
            entry = self._objects.get(blob_path)
            current_gen = 0 if entry is None else entry[1]
            if if_generation_match is not None and if_generation_match != current_gen:
                raise GenerationConflictError(
                    blob_path=blob_path,
                    expected_generation=if_generation_match,
                    actual_generation=current_gen,
                )
            new_gen = current_gen + 1
            self._objects[blob_path] = (encoded, new_gen)
            return new_gen, len(encoded)

    def write_json(
        self,
        blob_path: str,
        payload: dict[str, Any] | list[Any],
        *,
        if_generation_match: int | None = None,
        max_bytes: int | None = None,
    ) -> tuple[int, int]:
        encoded = strict_json_dumps(payload).encode("utf-8")
        return self.write_preencoded_json(
            blob_path,
            encoded,
            if_generation_match=if_generation_match,
            max_bytes=max_bytes,
        )

    def list_json_blobs(self, prefix: str) -> list[str]:
        with self._lock:
            return sorted(
                path for path in self._objects if path.startswith(prefix) and path.endswith(".json")
            )

    def write_bytes(
        self,
        blob_path: str,
        payload: bytes,
        *,
        content_type: str = "application/octet-stream",
        if_generation_match: int | None = None,
    ) -> tuple[int, int]:
        _ = content_type
        raw = bytes(payload)
        with self._lock:
            entry = self._objects.get(blob_path)
            current_gen = 0 if entry is None else entry[1]
            if if_generation_match is not None and if_generation_match != current_gen:
                raise GenerationConflictError(
                    blob_path=blob_path,
                    expected_generation=if_generation_match,
                    actual_generation=current_gen,
                )
            new_gen = current_gen + 1
            self._objects[blob_path] = (raw, new_gen)
            return new_gen, len(raw)


def configure_gcs_keep_alive_pool(
    client: Any,
    *,
    pool_connections: int = 16,
    pool_maxsize: int = 16,
) -> dict[str, Any]:
    """Mount persistent HTTP Keep-Alive connection pool on a google-cloud-storage Client session."""
    http_sess = getattr(client, "_http", None)
    if http_sess is None:
        return {"ok": False, "keep_alive_mounted": False, "reason": "no_http_session"}
    try:
        from requests.adapters import HTTPAdapter

        adapter = HTTPAdapter(
            pool_connections=max(1, int(pool_connections)),
            pool_maxsize=max(1, int(pool_maxsize)),
            max_retries=2,
        )
        mount_fn = getattr(http_sess, "mount", None)
        if callable(mount_fn):
            mount_fn("https://", adapter)
            mount_fn("http://", adapter)
        hdrs = getattr(http_sess, "headers", None)
        if isinstance(hdrs, dict):
            hdrs["Connection"] = "keep-alive"
        return {
            "ok": True,
            "keep_alive_mounted": True,
            "pool_connections": int(pool_connections),
            "pool_maxsize": int(pool_maxsize),
        }
    except Exception as exc:
        return {"ok": False, "keep_alive_mounted": False, "reason": str(exc)[:120]}


class GcsJsonStore:
    """Production Google Cloud Storage JSON store with lazy client initialization & HTTPS Keep-Alive."""

    def __init__(self, bucket_name: str = DEFAULT_STATE_BUCKET, *, pool_size: int = 16) -> None:
        self.bucket_name = bucket_name
        self.pool_size = max(1, int(pool_size))
        self._client: Any | None = None
        self._keep_alive_info: dict[str, Any] = {}
        self._lock = threading.RLock()

    def _get_bucket(self) -> Any:
        with self._lock:
            if self._client is None:
                from google.cloud import storage

                self._client = storage.Client()
                self._keep_alive_info = configure_gcs_keep_alive_pool(
                    self._client,
                    pool_connections=self.pool_size,
                    pool_maxsize=self.pool_size,
                )
            return self._client.bucket(self.bucket_name)

    def get_generation(self, blob_path: str) -> int:
        gen, _ = self.get_blob_metadata(blob_path)
        return int(gen)

    def get_blob_metadata(self, blob_path: str) -> tuple[int, int]:
        from google.api_core import exceptions as api_exceptions

        bucket = self._get_bucket()
        blob = bucket.blob(blob_path)
        try:
            blob.reload()
        except api_exceptions.NotFound:
            return 0, 0
        return int(blob.generation or 0), int(blob.size or 0)

    def read_json(self, blob_path: str) -> tuple[dict[str, Any] | list[Any] | None, int]:
        from google.api_core import exceptions as api_exceptions

        bucket = self._get_bucket()
        for attempt in range(3):
            blob = bucket.blob(blob_path)
            try:
                blob.reload()
                raw_bytes = blob.download_as_bytes()
                generation = int(blob.generation or 0)
                return strict_json_loads(raw_bytes), generation
            except api_exceptions.NotFound:
                if blob.generation and attempt < 2:
                    continue
                return None, 0
        return None, 0

    def write_json(
        self,
        blob_path: str,
        payload: dict[str, Any] | list[Any],
        *,
        if_generation_match: int | None = None,
        max_bytes: int | None = None,
    ) -> tuple[int, int]:
        from google.api_core import exceptions as api_exceptions

        encoded = strict_json_dumps(payload).encode("utf-8")
        if max_bytes is not None and len(encoded) > max_bytes:
            raise PayloadTooLargeError(blob_path, len(encoded), max_bytes)

        bucket = self._get_bucket()
        blob = bucket.blob(blob_path)
        upload_kwargs: dict[str, Any] = {
            "content_type": "application/json; charset=utf-8",
        }
        if if_generation_match is not None:
            upload_kwargs["if_generation_match"] = if_generation_match

        try:
            blob.upload_from_string(encoded, **upload_kwargs)
        except api_exceptions.PreconditionFailed as exc:
            raise GenerationConflictError(
                blob_path=blob_path,
                expected_generation=if_generation_match,
                actual_generation=None,
            ) from exc

        if not blob.generation or int(blob.generation) <= 0:
            blob.reload()
        actual_size = int(blob.size) if blob.size is not None else len(encoded)
        return int(blob.generation or 0), actual_size

    def list_json_blobs(self, prefix: str) -> list[str]:
        bucket = self._get_bucket()
        names = [blob.name for blob in bucket.list_blobs(prefix=prefix) if blob.name.endswith(".json")]
        return sorted(names)

    def write_bytes(
        self,
        blob_path: str,
        payload: bytes,
        *,
        content_type: str = "application/octet-stream",
        if_generation_match: int | None = None,
    ) -> tuple[int, int]:
        from google.api_core import exceptions as api_exceptions

        raw = bytes(payload)
        bucket = self._get_bucket()
        blob = bucket.blob(blob_path)
        upload_kwargs: dict[str, Any] = {"content_type": content_type}
        if if_generation_match is not None:
            upload_kwargs["if_generation_match"] = if_generation_match
        try:
            blob.upload_from_string(raw, **upload_kwargs)
        except api_exceptions.PreconditionFailed as exc:
            raise GenerationConflictError(
                blob_path=blob_path,
                expected_generation=if_generation_match,
                actual_generation=None,
            ) from exc
        if not blob.generation or int(blob.generation) <= 0:
            blob.reload()
        actual_size = int(blob.size) if blob.size is not None else len(raw)
        return int(blob.generation or 0), actual_size


class DreamScopedStore:
    """Least-privilege zero-delete StateStore wrapper confined to the dreamland/ prefix."""

    def __init__(self, backing_store: StateStore) -> None:
        self._backing = backing_store
        self.bucket_name = backing_store.bucket_name

    def get_generation(self, blob_path: str) -> int:
        if not (blob_path.startswith(DREAM_PREFIX) or blob_path == REVOKED_JTIS_BLOB):
            raise PermissionError(
                f"DreamScopedStore denied metadata read outside '{DREAM_PREFIX}' prefix: {blob_path}"
            )
        fn = getattr(self._backing, "get_generation", None)
        if callable(fn):
            return int(fn(blob_path))
        _, gen = self._backing.read_json(blob_path)
        return int(gen)

    def get_blob_metadata(self, blob_path: str) -> tuple[int, int]:
        if not (blob_path.startswith(DREAM_PREFIX) or blob_path == REVOKED_JTIS_BLOB):
            raise PermissionError(
                f"DreamScopedStore denied metadata read outside '{DREAM_PREFIX}' prefix: {blob_path}"
            )
        fn = getattr(self._backing, "get_blob_metadata", None)
        if callable(fn):
            gen, size = fn(blob_path)
            return int(gen), int(size)
        doc, gen = self._backing.read_json(blob_path)
        size = len(strict_json_dumps(doc).encode("utf-8")) if doc is not None else 0
        return int(gen), int(size)

    def read_json(self, blob_path: str) -> tuple[dict[str, Any] | list[Any] | None, int]:
        if not (blob_path.startswith(DREAM_PREFIX) or blob_path == REVOKED_JTIS_BLOB):
            raise PermissionError(
                f"DreamScopedStore denied read outside '{DREAM_PREFIX}' prefix: {blob_path}"
            )
        return self._backing.read_json(blob_path)

    def write_json(
        self,
        blob_path: str,
        payload: dict[str, Any] | list[Any],
        *,
        if_generation_match: int | None = None,
        max_bytes: int | None = None,
    ) -> tuple[int, int]:
        if not blob_path.startswith(DREAM_PREFIX):
            raise PermissionError(
                f"DreamScopedStore denied write outside '{DREAM_PREFIX}' prefix: {blob_path}"
            )
        return self._backing.write_json(
            blob_path,
            payload,
            if_generation_match=if_generation_match,
            max_bytes=max_bytes,
        )

    def write_bytes(
        self,
        blob_path: str,
        payload: bytes,
        *,
        content_type: str = "application/octet-stream",
        if_generation_match: int | None = None,
    ) -> tuple[int, int]:
        if not blob_path.startswith(DREAM_PREFIX):
            raise PermissionError(
                f"DreamScopedStore denied write outside '{DREAM_PREFIX}' prefix: {blob_path}"
            )
        fn = getattr(self._backing, "write_bytes", None)
        if not callable(fn):
            raise NotImplementedError(f"Backing store {type(self._backing).__name__} does not implement write_bytes")
        return fn(
            blob_path,
            payload,
            content_type=content_type,
            if_generation_match=if_generation_match,
        )

    def list_json_blobs(self, prefix: str) -> list[str]:
        if not prefix.startswith(DREAM_PREFIX):
            raise PermissionError(
                f"DreamScopedStore denied list outside '{DREAM_PREFIX}' prefix: {prefix}"
            )
        return self._backing.list_json_blobs(prefix)


__all__ = [
    "DEFAULT_STATE_BUCKET",
    "DREAM_PREFIX",
    "DreamScopedStore",
    "GcsJsonStore",
    "GenerationConflictError",
    "InMemoryGcsStore",
    "MAX_WORK_ORDER_BYTES",
    "PayloadTooLargeError",
    "REVOKED_JTIS_BLOB",
    "StateStore",
]

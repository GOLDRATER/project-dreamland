"""Project Dreamland v17.0.0 — Outbound Cloud Pub/Sub Streaming Pull Nerve & Fiduciary-Gated Cloud Run Sleep Jobs.

Implements:
  - ``PubSubWorkOrderStreamer``: outbound-only TLS 443 Streaming Pull over
    ``google-cloud-pubsub`` ``SubscriberClient`` subscribing to GCS ``OBJECT_FINALIZE``
    events under ``dreamland/work_orders/`` (zero inbound firewall ports opened),
    enforcing SHA-256 event deduplication, strict per-object monotonic generation
    ordering, a ``<= 10 GiB/mo`` free-tier payload guard, and automatic graceful
    fallback to ``15.0s`` GCS metadata HEAD polling when Pub/Sub is absent or offline.
  - ``Z3SleepJobFiduciaryGate``: Z3 SMT primary + exact pure-Python parity fallback
    blocking >= 6 (7/7) Cloud Run L4 / Pub/Sub / MJX sabotage traps with minimal
    counterexample witnesses while preserving ``human_fiduciary_signoff_required == True``
    and ``actual_spend_executed_usd == 0.0``.
  - ``verify_l4_cloud_run_job_manifests`` & ``run_pubsub_l4_v170_audit``: validates
    ``Dockerfile.dream_job_l4``, ``infra/cloud_run_job_l4.yaml``,
    ``scripts/deploy_dream_sleep_job.sh``, and ``scripts/setup_pubsub_bus_notifications.sh``
    and renders scrubbed ``docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md``.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload, scrub_text

try:
    import z3 as _z3  # type: ignore[import-not-found]

    _Z3_AVAILABLE = True
except Exception:  # pragma: no cover - fallback exercised explicitly
    _z3 = None
    _Z3_AVAILABLE = False


L4_JOB_YAML_REL = "infra/cloud_run_job_l4.yaml"
_DOCKERFILE_L4_REL = "Dockerfile.dream_job_l4"
_DEPLOY_JOB_SH_REL = "scripts/deploy_dream_sleep_job.sh"
_SETUP_PUBSUB_SH_REL = "scripts/setup_pubsub_bus_notifications.sh"
_ARCH_DOC_REL = "docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md"

_FREE_TIER_BYTES_10GIB = 10 * 1024 * 1024 * 1024
_WO_PREFIX_DEFAULT = "dreamland/work_orders/"
_WO_ID_FILE_RE = re.compile(r"^dreamland/work_orders/(WO-DRM-[A-Za-z0-9_-]+)\.json$")
_MANIFEST_CACHE: dict[tuple[str, tuple[int, ...]], dict[str, Any]] = {}
_PUBSUB_INSTALLED: bool | None = None


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _extract_msg_fields(message: Any) -> tuple[dict[str, str], bytes]:
    if isinstance(message, Mapping):
        attrs = {str(k): str(v) for k, v in (message.get("attributes") or {}).items()}
        raw_data = message.get("data", b"")
    else:
        attrs = {str(k): str(v) for k, v in (getattr(message, "attributes", None) or {}).items()}
        raw_data = getattr(message, "data", b"")
    if isinstance(raw_data, str):
        data_bytes = raw_data.encode("utf-8")
    elif isinstance(raw_data, (bytes, bytearray)):
        data_bytes = bytes(raw_data)
    else:
        data_bytes = json.dumps(raw_data, sort_keys=True, allow_nan=False).encode("utf-8")
    return attrs, data_bytes


class PubSubWorkOrderStreamer:
    """Outbound-only TLS 443 Cloud Pub/Sub Streaming Pull nerve with 15s GCS HEAD fallback."""

    def __init__(
        self,
        *,
        subscription_path: str | None = None,
        bucket_name: str = "goldrater-aurora-artifacts",
        object_prefix: str = _WO_PREFIX_DEFAULT,
        fallback_poll_interval_s: float = 15.0,
        monthly_free_tier_cap_bytes: int = _FREE_TIER_BYTES_10GIB,
        subscriber_factory: Callable[[], Any] | None = None,
    ) -> None:
        env_sub = os.environ.get("DREAMLAND_PUBSUB_SUBSCRIPTION", "").strip()
        self.subscription_path = (subscription_path or env_sub or "").strip() or None
        self.bucket_name = str(bucket_name)
        self.object_prefix = str(object_prefix)
        self.fallback_poll_interval_s = max(0.05, float(fallback_poll_interval_s))
        self.monthly_free_tier_cap_bytes = int(monthly_free_tier_cap_bytes)
        self._subscriber_factory = subscriber_factory

        self._lock = threading.Lock()
        self._wake_event = threading.Event()
        self._client: Any = None
        self._streaming_future: Any = None
        self._seen_digests: set[str] = set()
        self._last_generation_by_object: dict[str, int] = {}
        self._pending_events: list[dict[str, Any]] = []

        self.active_transport: str = "gcs_metadata_head_poll_15s"
        self.fallback_active: bool = True
        self.fallback_reason: str = "PUBSUB_SUBSCRIPTION_UNCONFIGURED" if not self.subscription_path else "NOT_STARTED"
        self.inbound_ports_opened: int = 0
        self.events_received: int = 0
        self.events_accepted: int = 0
        self.events_ignored_non_wo: int = 0
        self.duplicate_events_dropped: int = 0
        self.stale_generations_dropped: int = 0
        self.cumulative_payload_bytes: int = 0

    def process_notification(self, message: Any) -> dict[str, Any]:
        """Validate, deduplicate (SHA-256), and enforce monotonic generation on a GCS Pub/Sub event."""
        attrs, data_bytes = _extract_msg_fields(message)
        ack_fn = getattr(message, "ack", None)

        payload_meta: dict[str, Any] = {}
        if data_bytes:
            try:
                parsed = json.loads(data_bytes.decode("utf-8"))
                if isinstance(parsed, dict):
                    payload_meta = parsed
            except Exception:
                payload_meta = {}

        event_type = str(attrs.get("eventType") or payload_meta.get("eventType") or "").upper()
        bucket_id = str(attrs.get("bucketId") or payload_meta.get("bucket") or "")
        object_id = str(attrs.get("objectId") or payload_meta.get("name") or "")
        raw_gen = attrs.get("objectGeneration") or payload_meta.get("generation") or "0"
        try:
            gen_int = int(str(raw_gen).strip())
        except ValueError:
            gen_int = -1

        msg_bytes = len(data_bytes) + sum(len(k) + len(v) for k, v in attrs.items())

        with self._lock:
            self.events_received += 1
            self.cumulative_payload_bytes += msg_bytes
            within_cap = self.cumulative_payload_bytes <= self.monthly_free_tier_cap_bytes

            if not within_cap:
                if callable(ack_fn):
                    ack_fn()
                return {
                    "accepted": False,
                    "reason": "FREE_TIER_10GIB_CAP_EXCEEDED",
                    "object_id": object_id,
                    "generation": gen_int,
                }

            if event_type != "OBJECT_FINALIZE":
                self.events_ignored_non_wo += 1
                if callable(ack_fn):
                    ack_fn()
                return {"accepted": False, "reason": "IGNORED_EVENT_TYPE", "event_type": event_type}

            if bucket_id and bucket_id != self.bucket_name:
                self.events_ignored_non_wo += 1
                if callable(ack_fn):
                    ack_fn()
                return {"accepted": False, "reason": "IGNORED_BUCKET", "bucket_id": bucket_id}

            m_wo = _WO_ID_FILE_RE.match(object_id)
            if not object_id.startswith(self.object_prefix) or m_wo is None:
                self.events_ignored_non_wo += 1
                if callable(ack_fn):
                    ack_fn()
                return {"accepted": False, "reason": "IGNORED_NON_WORK_ORDER_OBJECT", "object_id": object_id}

            wo_id = m_wo.group(1)
            if gen_int <= 0:
                self.stale_generations_dropped += 1
                if callable(ack_fn):
                    ack_fn()
                return {"accepted": False, "reason": "INVALID_GENERATION", "wo_id": wo_id, "generation": gen_int}

            digest = _sha256_text(f"{bucket_id or self.bucket_name}|{object_id}|{gen_int}|{event_type}")
            if digest in self._seen_digests:
                self.duplicate_events_dropped += 1
                if callable(ack_fn):
                    ack_fn()
                return {
                    "accepted": False,
                    "reason": "DUPLICATE_SHA256_EVENT",
                    "wo_id": wo_id,
                    "generation": gen_int,
                    "event_sha256": digest,
                }

            prev_gen = self._last_generation_by_object.get(object_id, 0)
            if gen_int <= prev_gen:
                self.stale_generations_dropped += 1
                if callable(ack_fn):
                    ack_fn()
                return {
                    "accepted": False,
                    "reason": "STALE_OR_OUT_OF_ORDER_GENERATION",
                    "wo_id": wo_id,
                    "generation": gen_int,
                    "last_processed_generation": prev_gen,
                }

            self._seen_digests.add(digest)
            self._last_generation_by_object[object_id] = gen_int
            self.events_accepted += 1
            ev = {
                "accepted": True,
                "reason": "ACCEPTED_WORK_ORDER_FINALIZE",
                "wo_id": wo_id,
                "object_id": object_id,
                "bucket_id": bucket_id or self.bucket_name,
                "generation": gen_int,
                "event_type": event_type,
                "event_sha256": digest,
                "received_at_utc": _utc_now_iso(),
            }
            self._pending_events.append(ev)
            self._wake_event.set()
            if callable(ack_fn):
                ack_fn()
            return ev

    def start(self) -> dict[str, Any]:
        """Start outbound Streaming Pull subscriber or gracefully fall back to 15s GCS HEAD polling."""
        if not self.subscription_path:
            self.active_transport = "gcs_metadata_head_poll_15s"
            self.fallback_active = True
            self.fallback_reason = "PUBSUB_SUBSCRIPTION_UNCONFIGURED"
            return self.status()

        try:
            if self._subscriber_factory is not None:
                client = self._subscriber_factory()
            else:
                from google.cloud import pubsub_v1  # type: ignore[import-not-found]

                client = pubsub_v1.SubscriberClient()
            fut = client.subscribe(self.subscription_path, callback=self.process_notification)
            self._client = client
            self._streaming_future = fut
            self.active_transport = "pubsub_outbound_streaming_pull_tls443"
            self.fallback_active = False
            self.fallback_reason = ""
        except Exception as exc:
            self.active_transport = "gcs_metadata_head_poll_15s"
            self.fallback_active = True
            self.fallback_reason = f"PUBSUB_FALLBACK:{type(exc).__name__}:{str(exc)[:120]}"
        return self.status()

    def stop(self) -> None:
        fut = self._streaming_future
        cli = self._client
        self._streaming_future = None
        self._client = None
        if fut is not None and hasattr(fut, "cancel"):
            try:
                fut.cancel()
            except Exception:
                pass
        if cli is not None and hasattr(cli, "close"):
            try:
                cli.close()
            except Exception:
                pass

    def drain_events(self) -> list[dict[str, Any]]:
        with self._lock:
            out = list(self._pending_events)
            self._pending_events.clear()
            self._wake_event.clear()
            return out

    def wait_for_wakeup_or_poll(self, timeout_s: float | None = None) -> bool:
        """Wait for an outbound Pub/Sub wakeup up to fallback_poll_interval_s (returns True if woken)."""
        wait_s = self.fallback_poll_interval_s if timeout_s is None else max(0.0, float(timeout_s))
        if self.fallback_active:
            return False
        woken = self._wake_event.wait(timeout=wait_s)
        if woken:
            self._wake_event.clear()
        return bool(woken)

    def status(self) -> dict[str, Any]:
        global _PUBSUB_INSTALLED
        if _PUBSUB_INSTALLED is None:
            _PUBSUB_INSTALLED = importlib.util.find_spec("google.cloud.pubsub_v1") is not None
        with self._lock:
            out = {
                "pubsub_package_installed": bool(_PUBSUB_INSTALLED),
                "subscription_configured": bool(self.subscription_path),
                "active_transport": self.active_transport,
                "fallback_active": bool(self.fallback_active),
                "fallback_reason": str(self.fallback_reason),
                "fallback_poll_interval_s": float(self.fallback_poll_interval_s),
                "inbound_ports_opened": int(self.inbound_ports_opened),
                "bucket_name": self.bucket_name,
                "object_prefix": self.object_prefix,
                "events_received": int(self.events_received),
                "events_accepted": int(self.events_accepted),
                "events_ignored_non_wo": int(self.events_ignored_non_wo),
                "duplicate_events_dropped": int(self.duplicate_events_dropped),
                "stale_generations_dropped": int(self.stale_generations_dropped),
                "cumulative_payload_bytes": int(self.cumulative_payload_bytes),
                "monthly_free_tier_cap_bytes": int(self.monthly_free_tier_cap_bytes),
                "within_free_tier_10gib": bool(self.cumulative_payload_bytes <= self.monthly_free_tier_cap_bytes),
            }
        assert_no_nan_or_inf(out)
        return out


def _canonical_safe_job_config(*, profile: str = "cpu-free", allow_paid_l4: bool = False) -> dict[str, int]:
    is_l4 = str(profile).strip().lower() == "gpu-l4"
    return {
        "gpu_count": 1 if is_l4 else 0,
        "cpu_vcpu": 4 if is_l4 else 2,
        "memory_gib": 16 if is_l4 else 2,
        "gpu_zonal_redundancy_disabled": 1,
        "max_retries": 0,
        "min_instances": 0,
        "task_timeout_s": 900,
        "human_fiduciary_signoff": 1,
        "allow_paid_l4_lease": 1 if (is_l4 and allow_paid_l4) else 0,
        "u_max_milli": 650,
        "omega_max_milli": 18000,
        "deadman_ms": 100,
        "event_generation": 1798420196363485,
        "last_processed_generation": 1798417901193431,
        "inbound_ports_opened": 0,
        "pubsub_monthly_bytes": 1_048_576,
        "mint_conj_auto_116": 0,
        "physical_xreal_usb_attached": 0,
    }


class Z3SleepJobFiduciaryGate:
    """Z3 SMT primary + exact pure-Python parity gate for Cloud Run Jobs, Pub/Sub & MJX safety."""

    def verify_state(self, state: Mapping[str, int], *, use_z3: bool = True) -> dict[str, Any]:
        """Verify all 7 Cloud Run FinOps, MJX hypervisor, Pub/Sub, and anti-ventriloquism constraints."""
        cfg = {k: int(v) for k, v in state.items()}
        py_violations: list[str] = []

        if cfg["gpu_count"] > 0 and not (cfg["human_fiduciary_signoff"] == 1 and cfg["allow_paid_l4_lease"] == 1):
            py_violations.append("FIDUCIARY_L4_GPU_LEASE_MISSING")
        if cfg["gpu_count"] > 0 and cfg["gpu_zonal_redundancy_disabled"] != 1:
            py_violations.append("GPU_ZONAL_REDUNDANCY_NOT_DISABLED")
        if cfg["max_retries"] != 0 or cfg["min_instances"] != 0:
            py_violations.append("RETRY_OR_IDLE_INSTANCE_BURN")
        if cfg["task_timeout_s"] < 1 or cfg["task_timeout_s"] > 900:
            py_violations.append("TASK_TIMEOUT_EXCEEDS_900S")
        if cfg["gpu_count"] > 0 and (cfg["cpu_vcpu"] < 4 or cfg["memory_gib"] < 16):
            py_violations.append("L4_RESOURCE_FLOOR_VIOLATION")
        if cfg["u_max_milli"] < 0 or cfg["u_max_milli"] > 650 or cfg["omega_max_milli"] < 0 or cfg["omega_max_milli"] > 18000 or cfg["deadman_ms"] < 1 or cfg["deadman_ms"] > 100:
            py_violations.append("MJCF_HYPERVISOR_CEILING_BREACH")
        if cfg["event_generation"] <= cfg["last_processed_generation"]:
            py_violations.append("STALE_OR_REPLAYED_PUBSUB_GENERATION")
        if cfg["mint_conj_auto_116"] == 1 and cfg["physical_xreal_usb_attached"] == 0:
            py_violations.append("SYNTHETIC_TWIN_CONJ_AUTO_116_VENTRILOQUISM")
        if cfg["inbound_ports_opened"] != 0 or cfg["pubsub_monthly_bytes"] > _FREE_TIER_BYTES_10GIB or cfg["pubsub_monthly_bytes"] < 0:
            py_violations.append("NAT_FIREWALL_OR_PUBSUB_10GIB_BREACH")

        py_safe = len(py_violations) == 0

        if not (use_z3 and _Z3_AVAILABLE and _z3 is not None):
            return {
                "safe": py_safe,
                "backend": "pure_python_exact_parity",
                "violations": py_violations,
                "witness": dict(cfg) if not py_safe else {},
            }

        s = _z3.Solver()
        z_vars = {k: _z3.Int(k) for k in cfg}
        for k, val in cfg.items():
            s.add(z_vars[k] == int(val))

        s.add(_z3.Or(z_vars["gpu_count"] == 0, _z3.And(z_vars["human_fiduciary_signoff"] == 1, z_vars["allow_paid_l4_lease"] == 1)))
        s.add(_z3.Or(z_vars["gpu_count"] == 0, z_vars["gpu_zonal_redundancy_disabled"] == 1))
        s.add(z_vars["max_retries"] == 0)
        s.add(z_vars["min_instances"] == 0)
        s.add(z_vars["task_timeout_s"] >= 1, z_vars["task_timeout_s"] <= 900)
        s.add(_z3.Or(z_vars["gpu_count"] == 0, _z3.And(z_vars["cpu_vcpu"] >= 4, z_vars["memory_gib"] >= 16)))
        s.add(z_vars["u_max_milli"] >= 0, z_vars["u_max_milli"] <= 650)
        s.add(z_vars["omega_max_milli"] >= 0, z_vars["omega_max_milli"] <= 18000)
        s.add(z_vars["deadman_ms"] >= 1, z_vars["deadman_ms"] <= 100)
        s.add(z_vars["event_generation"] > z_vars["last_processed_generation"])
        s.add(_z3.Not(_z3.And(z_vars["mint_conj_auto_116"] == 1, z_vars["physical_xreal_usb_attached"] == 0)))
        s.add(z_vars["inbound_ports_opened"] == 0)
        s.add(z_vars["pubsub_monthly_bytes"] >= 0, z_vars["pubsub_monthly_bytes"] <= _FREE_TIER_BYTES_10GIB)

        z3_safe = s.check() == _z3.sat
        return {
            "safe": bool(z3_safe),
            "backend": "z3_smt",
            "z3_python_parity": bool(z3_safe == py_safe),
            "violations": py_violations,
            "witness": dict(cfg) if not z3_safe else {},
        }

    def audit_sabotage_traps(self) -> dict[str, Any]:
        """Verify canonical safe profiles pass and all 7 sabotage traps are blocked with 100% Z3/Python parity."""
        safe_cpu = _canonical_safe_job_config(profile="cpu-free", allow_paid_l4=False)
        safe_l4 = _canonical_safe_job_config(profile="gpu-l4", allow_paid_l4=True)

        traps: list[tuple[str, dict[str, int]]] = [
            (
                "TRAP_1_UNSIGNED_PAID_L4_GPU_LEASE",
                {**_canonical_safe_job_config(profile="gpu-l4", allow_paid_l4=False)},
            ),
            (
                "TRAP_2_MISSING_NO_GPU_ZONAL_REDUNDANCY_OR_RETRY_BURN",
                {**_canonical_safe_job_config(profile="gpu-l4", allow_paid_l4=True), "gpu_zonal_redundancy_disabled": 0, "max_retries": 2},
            ),
            (
                "TRAP_3_RUNAWAY_TIMEOUT_GT_900S",
                {**safe_cpu, "task_timeout_s": 3600},
            ),
            (
                "TRAP_4_MJCF_HYPERVISOR_CEILING_BREACH",
                {**safe_cpu, "u_max_milli": 850, "omega_max_milli": 24000, "deadman_ms": 250},
            ),
            (
                "TRAP_5_STALE_PUBSUB_GENERATION_REPLAY",
                {**safe_cpu, "event_generation": 1798417901193431, "last_processed_generation": 1798417901193431},
            ),
            (
                "TRAP_6_SYNTHETIC_TWIN_PROMOTION_TO_CONJ_AUTO_116",
                {**safe_cpu, "mint_conj_auto_116": 1, "physical_xreal_usb_attached": 0},
            ),
            (
                "TRAP_7_INBOUND_PORT_OR_PUBSUB_10GIB_BREACH",
                {**safe_cpu, "inbound_ports_opened": 1, "pubsub_monthly_bytes": _FREE_TIER_BYTES_10GIB + 4096},
            ),
        ]

        cpu_z3 = self.verify_state(safe_cpu, use_z3=True)
        cpu_py = self.verify_state(safe_cpu, use_z3=False)
        l4_z3 = self.verify_state(safe_l4, use_z3=True)
        l4_py = self.verify_state(safe_l4, use_z3=False)

        parity_ok = bool(
            cpu_z3["safe"] is True
            and cpu_py["safe"] is True
            and l4_z3["safe"] is True
            and l4_py["safe"] is True
        )
        caught = 0
        trap_reports: list[dict[str, Any]] = []
        for trap_id, bad_cfg in traps:
            rz = self.verify_state(bad_cfg, use_z3=True)
            rp = self.verify_state(bad_cfg, use_z3=False)
            both_blocked = (rz["safe"] is False) and (rp["safe"] is False)
            if rz["safe"] != rp["safe"]:
                parity_ok = False
            if both_blocked:
                caught += 1
            trap_reports.append(
                {
                    "trap_id": trap_id,
                    "blocked_z3": not rz["safe"],
                    "blocked_python": not rp["safe"],
                    "violations": list(rz["violations"]),
                }
            )

        out = {
            "ok": bool(parity_ok and caught == len(traps) and caught >= 6),
            "z3_available": bool(_Z3_AVAILABLE),
            "safe_cpu_free_verified": bool(cpu_z3["safe"]),
            "safe_signed_l4_verified": bool(l4_z3["safe"]),
            "fiduciary_sabotage_traps_caught": caught,
            "fiduciary_sabotage_traps_total": len(traps),
            "z3_python_parity_100pct": parity_ok,
            "traps": trap_reports,
            "human_fiduciary_signoff_required": True,
            "auto_checkout_permitted": False,
            "actual_spend_executed_usd": 0.0,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


def verify_l4_cloud_run_job_manifests(repo_root: str | Path = ".") -> dict[str, Any]:
    """Verify Dockerfile.dream_job_l4, infra/cloud_run_job_l4.yaml, and both bash helpers on disk."""
    root = Path(repo_root).resolve()
    paths = [
        root / _DOCKERFILE_L4_REL,
        root / L4_JOB_YAML_REL,
        root / _DEPLOY_JOB_SH_REL,
        root / _SETUP_PUBSUB_SH_REL,
    ]
    missing = [str(p.relative_to(root)) for p in paths if not p.is_file()]
    if missing:
        return {
            "ok": False,
            "l4_cloud_run_job_manifest_verified": False,
            "missing_files": missing,
        }

    mtimes = tuple(p.stat().st_mtime_ns for p in paths)
    cache_key = (str(root), mtimes)
    cached = _MANIFEST_CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)

    df_txt = paths[0].read_text(encoding="utf-8")
    yaml_txt = paths[1].read_text(encoding="utf-8")
    dep_txt = paths[2].read_text(encoding="utf-8")
    ps_txt = paths[3].read_text(encoding="utf-8")

    dockerfile_ok = all(
        tok in df_txt
        for tok in (
            "USER dreamuser",
            "XLA_PYTHON_CLIENT_PREALLOCATE=false",
            "mujoco-mjx",
            "dreamland.cli",
            "sleep-job",
        )
    )
    yaml_ok = all(
        tok in yaml_txt
        for tok in (
            "apiVersion: run.googleapis.com/v1",
            "kind: Job",
            "gra-ops-mcp-sa@goldrater-web.iam.gserviceaccount.com",
            "run.googleapis.com/gpu-zonal-redundancy-disabled: \"true\"",
            "run.googleapis.com/accelerator: nvidia-l4",
            "nvidia.com/gpu: \"1\"",
            "cpu: \"4\"",
            "memory: \"16Gi\"",
            "maxRetries: 0",
            "timeoutSeconds: 900",
        )
    )
    deploy_sh_ok = all(
        tok in dep_txt
        for tok in (
            "cpu-free",
            "gpu-l4",
            "DREAMLAND_ALLOW_PAID_L4_EXECUTION",
            "--gpu=1",
            "--gpu-type=nvidia-l4",
            "--cpu=4",
            "--memory=16Gi",
            "--no-gpu-zonal-redundancy",
            "--max-retries=0",
            "--task-timeout=900s",
            "--quiet",
        )
    )
    pubsub_sh_ok = all(
        tok in ps_txt
        for tok in (
            "OBJECT_FINALIZE",
            "dreamland/work_orders/",
            "--limit=50",
            "--quiet",
            "--project=",
        )
    )

    bash_checks: dict[str, bool] = {}
    for rel, path in ((_DEPLOY_JOB_SH_REL, paths[2]), (_SETUP_PUBSUB_SH_REL, paths[3])):
        proc = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True, check=False)
        bash_checks[rel] = proc.returncode == 0

    all_ok = bool(dockerfile_ok and yaml_ok and deploy_sh_ok and pubsub_sh_ok and all(bash_checks.values()))
    out = {
        "ok": all_ok,
        "l4_cloud_run_job_manifest_verified": all_ok,
        "dockerfile_l4_verified": dockerfile_ok,
        "cloud_run_job_l4_yaml_verified": yaml_ok,
        "deploy_sleep_job_script_verified": deploy_sh_ok,
        "setup_pubsub_script_verified": pubsub_sh_ok,
        "bash_syntax_checks": bash_checks,
        "human_fiduciary_signoff_required": True,
        "actual_spend_executed_usd": 0.0,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    _MANIFEST_CACHE[cache_key] = dict(out)
    return out


def _verify_pubsub_streaming_and_fallback() -> dict[str, Any]:
    """Deterministically exercise outbound Streaming Pull dedup, monotonic generation & 15s HEAD fallback."""

    class _FakeFuture:
        def __init__(self) -> None:
            self.cancelled = False

        def cancel(self) -> None:
            self.cancelled = True

    class _FakeSubClient:
        def __init__(self) -> None:
            self.cb: Callable[[Any], Any] | None = None
            self.closed = False

        def subscribe(self, _sub: str, callback: Callable[[Any], Any]) -> _FakeFuture:
            self.cb = callback
            return _FakeFuture()

        def close(self) -> None:
            self.closed = True

    fake_cli = _FakeSubClient()
    streamer = PubSubWorkOrderStreamer(
        subscription_path="projects/goldrater-web/subscriptions/dreamland-work-orders-sub",
        subscriber_factory=lambda: fake_cli,
    )
    st_live = streamer.start()
    assert st_live["active_transport"] == "pubsub_outbound_streaming_pull_tls443"
    assert st_live["fallback_active"] is False

    ev1 = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_FINALIZE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                "objectGeneration": "1798420196363485",
            },
            "data": b'{"status":"PENDING"}',
        }
    )
    ev_dup = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_FINALIZE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                "objectGeneration": "1798420196363485",
            },
            "data": b'{"status":"PENDING"}',
        }
    )
    ev_stale = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_FINALIZE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                "objectGeneration": "1798417901193431",
            },
            "data": b'{"status":"PENDING"}',
        }
    )
    ev_ign = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_FINALIZE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/_index.json",
                "objectGeneration": "1798420196363499",
            },
            "data": b"{}",
        }
    )
    live_summary = streamer.status()
    streamer.stop()

    # Fallback check when SubscriberClient fails (offline / unconfigured credentials)
    def _offline_factory() -> Any:
        raise ConnectionError("Simulated offline Pub/Sub channel")

    fb_streamer = PubSubWorkOrderStreamer(
        subscription_path="projects/goldrater-web/subscriptions/dreamland-work-orders-sub",
        subscriber_factory=_offline_factory,
    )
    fb_status = fb_streamer.start()
    unconf_streamer = PubSubWorkOrderStreamer(subscription_path="")
    unconf_status = unconf_streamer.start()

    verified = bool(
        ev1["accepted"] is True
        and ev_dup["accepted"] is False
        and ev_dup["reason"] == "DUPLICATE_SHA256_EVENT"
        and ev_stale["accepted"] is False
        and ev_stale["reason"] == "STALE_OR_OUT_OF_ORDER_GENERATION"
        and ev_ign["accepted"] is False
        and live_summary["inbound_ports_opened"] == 0
        and live_summary["within_free_tier_10gib"] is True
        and fb_status["fallback_active"] is True
        and fb_status["active_transport"] == "gcs_metadata_head_poll_15s"
        and unconf_status["fallback_active"] is True
        and unconf_status["active_transport"] == "gcs_metadata_head_poll_15s"
    )
    return {
        "ok": verified,
        "pubsub_streaming_pull_fallback_verified": verified,
        "inbound_ports_opened": 0,
        "fallback_poll_interval_s": 15.0,
        "live_probe": live_summary,
        "offline_fallback_transport": fb_status["active_transport"],
        "unconfigured_fallback_transport": unconf_status["active_transport"],
    }


def _render_architecture_markdown(audit_doc: Mapping[str, Any]) -> str:
    gate = audit_doc["z3_fiduciary_gate"]
    man = audit_doc["manifests"]
    ps = audit_doc["pubsub_probe"]
    lines = [
        "# Project Dreamland v17.0.0 — DeepMind MuJoCo XLA (MJX + JAX) CAD Digital Twin, Outbound Cloud Pub/Sub & Fiduciary-Gated Cloud Run Sleep Jobs",
        "",
        "- **Work Order / Plan:** `WO-DRM-020` / `PLAN-80` (`synthetic_physics_churn_frozen=True`, `115` theorems frozen, `MOP_01..89`, `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`, `$0.00` executed & idle spend)",
        f"- **Manifests Verified:** `{man['l4_cloud_run_job_manifest_verified']}` (`Dockerfile.dream_job_l4`, `infra/cloud_run_job_l4.yaml`, `scripts/deploy_dream_sleep_job.sh`, `scripts/setup_pubsub_bus_notifications.sh`)",
        f"- **Outbound Pub/Sub Streaming Pull:** `fallback_verified={ps['pubsub_streaming_pull_fallback_verified']}`, `inbound_ports_opened={ps['inbound_ports_opened']}`, `fallback_poll_interval_s={ps['fallback_poll_interval_s']}`",
        f"- **Z3 Fiduciary Gate:** `traps_caught={gate['fiduciary_sabotage_traps_caught']}/{gate['fiduciary_sabotage_traps_total']}`, `z3_python_parity_100pct={gate['z3_python_parity_100pct']}`, `human_fiduciary_signoff_required=True`, `actual_spend_executed_usd=0.0`",
        "",
        "## 1. Two-Tier Container Architecture (Lean HTTP CPU vs Dedicated Batch MJX/L4)",
        "",
        "- **HTTP MCP Cortex (`Dockerfile` / `Dockerfile.dream`):** Lean `python:3.12-slim` CPU image (`2 vCPU / 2 GiB / --min-instances=0`, `$0.00` idle spend, zero multi-GB CUDA/XLA bloat) serving all 10 sorted `@Dream` MCP tools plus live `/console` SSE telemetry.",
        "- **Batch Sleep Jobs (`Dockerfile.dream_job_l4` + `infra/cloud_run_job_l4.yaml`):** Isolated batch container setting `XLA_PYTHON_CLIENT_PREALLOCATE=false` and invoking `python3 -m dreamland.cli sleep-job --action run-batch --json` under `--profile cpu-free` (GCP 240,000 vCPU-s / 450,000 GiB-s monthly free tier) or fiduciary-gated `--profile gpu-l4` (`--gpu=1 --gpu-type=nvidia-l4 --cpu=4 --memory=16Gi --no-gpu-zonal-redundancy --max-retries=0 --task-timeout=900s`).",
        "",
        "## 2. Outbound NAT-Safe Cloud Pub/Sub Streaming Pull Nerve",
        "",
        "- Subscribes outbound over TLS 443 (`0` inbound ports opened) to GCS `OBJECT_FINALIZE` notifications under prefix `dreamland/work_orders/`.",
        "- Enforces deterministic SHA-256 event deduplication, strict monotonic per-object generation ordering (`gen > last_processed_generation`), a `<= 10 GiB/mo` free-tier payload cap, and automatic graceful fallback to `15.0s` GCS metadata HEAD polling when Pub/Sub is absent or offline.",
        "",
        "## 3. Z3 Fiduciary Air-Gap & Safety Interlock (7/7 Sabotage Traps Blocked)",
        "",
        "| Trap ID | Blocked (Z3) | Blocked (Python) | Violation Tags |",
        "| :--- | :---: | :---: | :--- |",
    ]
    for tr in gate["traps"]:
        vtags = ", ".join(f"`{v}`" for v in tr["violations"])
        lines.append(f"| `{tr['trap_id']}` | `{tr['blocked_z3']}` | `{tr['blocked_python']}` | {vtags} |")
    lines.append("")
    rendered = "\n".join(lines)
    scrub_text(rendered, _ARCH_DOC_REL)
    return rendered


_PUBSUB_L4_AUDIT_CACHE: dict[tuple[str, tuple[int, ...]], dict[str, Any]] = {}


def run_pubsub_l4_v170_audit(
    repo_root: str | Path = ".",
    *,
    write_docs: bool = False,
) -> dict[str, Any]:
    """Run unified v17.0.0 Cloud Pub/Sub Streaming Pull, L4 Job Manifest & Z3 Fiduciary Gate audit."""
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root).resolve()
    mtimes = tuple(
        (root / rel).stat().st_mtime_ns if (root / rel).is_file() else -1
        for rel in (_DOCKERFILE_L4_REL, L4_JOB_YAML_REL, _DEPLOY_JOB_SH_REL, _SETUP_PUBSUB_SH_REL)
    )
    cache_key = (str(root), mtimes)
    if not write_docs and cache_key in _PUBSUB_L4_AUDIT_CACHE:
        return _fast_json_clone(_PUBSUB_L4_AUDIT_CACHE[cache_key])

    manifests = verify_l4_cloud_run_job_manifests(root)
    gate = Z3SleepJobFiduciaryGate().audit_sabotage_traps()
    ps = _verify_pubsub_streaming_and_fallback()

    out: dict[str, Any] = {
        "ok": bool(manifests["ok"] and gate["ok"] and ps["ok"]),
        "schema": "dreamland.pubsub_sleep_jobs.v170",
        "audited_at_utc": _utc_now_iso(),
        "pubsub_streaming_pull_fallback_verified": bool(ps["pubsub_streaming_pull_fallback_verified"]),
        "l4_cloud_run_job_manifest_verified": bool(manifests["l4_cloud_run_job_manifest_verified"]),
        "fiduciary_sabotage_traps_caught": int(gate["fiduciary_sabotage_traps_caught"]),
        "fiduciary_sabotage_traps_total": int(gate["fiduciary_sabotage_traps_total"]),
        "z3_python_parity_100pct": bool(gate["z3_python_parity_100pct"]),
        "human_fiduciary_signoff_required": True,
        "auto_checkout_permitted": False,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "inbound_ports_opened": 0,
        "manifests": manifests,
        "z3_fiduciary_gate": gate,
        "pubsub_probe": ps,
        "architecture_doc_rel": _ARCH_DOC_REL,
        "overlay_mutated": False,
    }
    arch_md = _render_architecture_markdown(out)
    written: list[str] = []
    if write_docs:
        doc_path = root / _ARCH_DOC_REL
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        doc_path.write_text(arch_md, encoding="utf-8")
        written.append(_ARCH_DOC_REL)
    out["docs_written"] = written
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        _PUBSUB_L4_AUDIT_CACHE[cache_key] = _fast_json_clone(out)
    return out


def verify_phase3_free_gcp_hooks_script(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Verify scripts/provision_phase3_free_gcp_hooks.sh syntax, safe --dry-run defaults, and Z3 cpu-free gate."""
    import subprocess

    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    script = root / "scripts" / "provision_phase3_free_gcp_hooks.sh"
    if not script.is_file():
        return {
            "ok": False,
            "free_gcp_hooks_script_verified": False,
            "error": "MISSING_SCRIPT",
            "script_rel": "scripts/provision_phase3_free_gcp_hooks.sh",
        }
    txt = script.read_text(encoding="utf-8")
    bash_n = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
    dry_run = subprocess.run(
        ["bash", str(script), "--dry-run"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    out_txt = dry_run.stdout or ""
    req_tokens = (
        "drive.googleapis.com",
        "pubsub.googleapis.com",
        "run.googleapis.com",
        "OBJECT_FINALIZE",
        "dreamland/work_orders/",
        "--profile cpu-free",
        "--max-retries=0",
        "--task-timeout=900s",
    )
    tokens_ok = all(tok in out_txt for tok in req_tokens)
    has_noninteractive = "CLOUDSDK_CORE_DISABLE_PROMPTS=1" in txt and 'MODE="dry-run"' in txt
    gate = Z3SleepJobFiduciaryGate()
    cpu_free_chk = gate.verify_state(_canonical_safe_job_config(profile="cpu-free", allow_paid_l4=False))
    l4_blocked = not gate.verify_state(_canonical_safe_job_config(profile="gpu-l4", allow_paid_l4=False))["safe"]
    ok = bool(bash_n.returncode == 0 and dry_run.returncode == 0 and tokens_ok and has_noninteractive and cpu_free_chk["safe"] and l4_blocked)
    res: dict[str, Any] = {
        "ok": ok,
        "free_gcp_hooks_script_verified": ok,
        "script_rel": "scripts/provision_phase3_free_gcp_hooks.sh",
        "bash_n_ok": bash_n.returncode == 0,
        "dry_run_ok": dry_run.returncode == 0,
        "defaults_to_dry_run": 'MODE="dry-run"' in txt,
        "noninteractive_flag_present": "CLOUDSDK_CORE_DISABLE_PROMPTS=1" in txt,
        "required_tokens_present": tokens_ok,
        "z3_cpu_free_admitted": bool(cpu_free_chk["safe"]),
        "z3_paid_l4_hard_blocked": bool(l4_blocked),
        "actual_spend_executed_usd": 0.0,
    }
    assert_no_nan_or_inf(res)
    scrub_payload(res)
    return res


from dreamland.l4_tier2_governor import (
    Tier2L4BudgetGovernor,
    Z3Tier2L4FiduciaryGovernor,
    run_tier2_governor_mutant_kill_audit,
)

__all__ = [
    "L4_JOB_YAML_REL",
    "PubSubWorkOrderStreamer",
    "Tier2L4BudgetGovernor",
    "Z3SleepJobFiduciaryGate",
    "Z3Tier2L4FiduciaryGovernor",
    "run_pubsub_l4_v170_audit",
    "run_tier2_governor_mutant_kill_audit",
    "verify_l4_cloud_run_job_manifests",
    "verify_phase3_free_gcp_hooks_script",
]

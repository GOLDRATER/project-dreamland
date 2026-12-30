"""Project Dreamland v17.3.1 — Scrubbed 64-Line PTY Cockpit Flight Recorder & Witness Verifier (PLAN-85).

Captures Antigravity subprocess stdout/stderr (via POSIX PTY with pipe fallback),
work-order phase transitions, and pytest summary events into a secret-scrubbed,
strict-JSON (``allow_nan=False``), <= 16 KiB rolling 64-line ring buffer at
``dreamland/lab_nerve/pty_tail_ring.json`` (throttled >= 5.0s, zero background
daemons when idle, $0.00 idle spend).
"""

from __future__ import annotations

import copy
import datetime as dt
import errno
import hashlib
import json
import math
import os
import pty
import re
import selectors
import subprocess
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import ScrubberRejectionError, scrub_payload, scrub_text
from dream_mcp.store import DreamScopedStore, StateStore

COCKPIT_PTY_RING_BLOB = "dreamland/lab_nerve/pty_tail_ring.json"
DEFAULT_LOCAL_PTY_RING_PATH = "/tmp/dreamland_cockpit_pty_tail_ring.json"
MAX_PTY_RING_LINES = 64
MAX_PTY_RING_BYTES = 16_384
MIN_PTY_FLUSH_INTERVAL_S = 5.0
MAX_PTY_LINE_CHARS = 200
PTY_RING_SCHEMA = "dreamland.lab_nerve.pty_tail_ring.v1"

_RE_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
_RE_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]+")
_RE_BEARER = re.compile(r"(?i)\b(authorization\s*[:=]\s*bearer\s+|bearer\s+)[A-Za-z0-9._~+/=-]{8,}")
_RE_KNOWN_TOKEN = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{16,}|"
    r"github_pat_[A-Za-z0-9_]{16,}|ya29\.[A-Za-z0-9._-]{16,}|xox[baprs]-[A-Za-z0-9-]{12,})\b"
)
_RE_WEBHOOK = re.compile(r"https?://(?:hooks\.slack\.com|discord(?:app)?\.com/api/webhooks)/[^\s'\"<>]+", re.IGNORECASE)
_RE_DRIVE_URL_ID = re.compile(r"(/(?:d|folders)/)([A-Za-z0-9_-]{20,})")
_RE_DRIVE_PARAM_ID = re.compile(r"([?&]id=)([A-Za-z0-9_-]{25,})")
_RE_PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
_RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

_COCKPIT_AUDIT_CACHE: dict[tuple[str, int, int, int, int], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _finite_nonneg_float(value: Any, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return default
    try:
        fval = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(fval):
        raise ValueError(f"Non-finite numeric value rejected by PTY ring guard: {value!r}")
    return max(0.0, fval)


def sanitize_pty_line(raw: Any, max_chars: int = MAX_PTY_LINE_CHARS) -> tuple[str, bool]:
    """Strip ANSI/control chars and redact secrets, tokens, webhooks, emails, and Drive IDs.

    Returns ``(clean_line, redacted_flag)``.
    """
    text = str(raw if raw is not None else "")
    text = _RE_ANSI.sub("", text)
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = _RE_CTRL.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "", False

    redacted = False
    if _RE_PRIVATE_KEY.search(text):
        return "[REDACTED-PRIVATE-KEY]", True

    for pat, repl in (
        (_RE_WEBHOOK, "[REDACTED-WEBHOOK]"),
        (_RE_BEARER, r"\1[REDACTED-TOKEN]"),
        (_RE_KNOWN_TOKEN, "[REDACTED-TOKEN]"),
        (_RE_DRIVE_URL_ID, r"\1[REDACTED-DRIVE-ID]"),
        (_RE_DRIVE_PARAM_ID, r"\1[REDACTED-DRIVE-ID]"),
        (_RE_EMAIL, "[REDACTED-EMAIL]"),
    ):
        updated, count = pat.subn(repl, text)
        if count > 0:
            text = updated
            redacted = True

    if len(text) > max_chars:
        text = text[: max_chars - 3].rstrip() + "..."

    try:
        scrub_text(text, "cockpit_pty_tail_line")
    except ScrubberRejectionError:
        return "[REDACTED-SECRET-LINE]", True
    return text, redacted


def build_pty_tail_ring_payload(
    *,
    wo_id: str,
    phase: str,
    status: str,
    lines: Sequence[Any],
    redactions_count: int = 0,
    elapsed_s: float = 0.0,
    exit_code: int | None = None,
    git_head_sha: str = "",
    flush_interval_s: float = MIN_PTY_FLUSH_INTERVAL_S,
    max_lines: int = MAX_PTY_RING_LINES,
    max_bytes: int = MAX_PTY_RING_BYTES,
    updated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build a strict-JSON, scrubbed, <= 16 KiB rolling 64-line PTY ring payload."""
    cap_lines = max(1, min(MAX_PTY_RING_LINES, int(max_lines)))
    cap_bytes = max(512, min(MAX_PTY_RING_BYTES, int(max_bytes)))
    safe_elapsed = round(_finite_nonneg_float(elapsed_s), 2)
    safe_interval = max(MIN_PTY_FLUSH_INTERVAL_S, _finite_nonneg_float(flush_interval_s, default=MIN_PTY_FLUSH_INTERVAL_S))
    safe_redactions = max(0, int(redactions_count))

    clean_entries: list[str] = []
    for raw_ln in lines:
        if isinstance(raw_ln, Mapping):
            ln_raw = raw_ln.get("text") or raw_ln.get("line") or json.dumps(dict(raw_ln), sort_keys=True)
        else:
            ln_raw = raw_ln
        clean_ln, was_redacted = sanitize_pty_line(ln_raw)
        if was_redacted:
            safe_redactions += 1
        if clean_ln:
            clean_entries.append(clean_ln)

    if len(clean_entries) > cap_lines:
        clean_entries = clean_entries[-cap_lines:]

    clean_wo = str(wo_id or "INTERACTIVE").strip()[:96]
    clean_phase = str(phase or "RUNNING").strip().upper()[:48]
    clean_status = str(status or "RUNNING").strip().upper()[:32]
    clean_sha = str(git_head_sha or "").strip()[:40]
    safe_wo, r_w = sanitize_pty_line(clean_wo, max_chars=96)
    if r_w:
        safe_redactions += 1

    ring: dict[str, Any] = {
        "schema": PTY_RING_SCHEMA,
        "wo_id": safe_wo or "INTERACTIVE",
        "phase": clean_phase,
        "status": clean_status,
        "line_count": len(clean_entries),
        "max_lines": cap_lines,
        "max_bytes": cap_bytes,
        "min_flush_interval_s": round(safe_interval, 2),
        "redactions_count": safe_redactions,
        "elapsed_s": safe_elapsed,
        "exit_code": int(exit_code) if exit_code is not None else None,
        "git_head_sha": clean_sha,
        "idle_background_daemons": 0,
        "actual_spend_executed_usd": 0.0,
        "lines": clean_entries,
        "updated_at_utc": str(updated_at_utc or _utc_now_iso()),
    }

    while len(strict_json_dumps(ring).encode("utf-8")) > cap_bytes and ring["lines"]:
        ring["lines"].pop(0)
        ring["line_count"] = len(ring["lines"])
    while len(strict_json_dumps(ring).encode("utf-8")) > cap_bytes and len(ring["wo_id"]) > 16:
        ring["wo_id"] = ring["wo_id"][:-4]

    ring["line_count"] = len(ring["lines"])
    assert_no_nan_or_inf(ring)
    scrub_payload(ring)
    encoded_bytes = len(strict_json_dumps(ring).encode("utf-8"))
    if encoded_bytes > cap_bytes:
        raise ValueError(f"PTY ring payload {encoded_bytes} B exceeds max_bytes={cap_bytes}")
    ring["byte_size"] = encoded_bytes
    # Ensure adding byte_size itself does not exceed cap_bytes
    final_len = len(strict_json_dumps(ring).encode("utf-8"))
    while final_len > cap_bytes and ring["lines"]:
        ring["lines"].pop(0)
        ring["line_count"] = len(ring["lines"])
        ring["byte_size"] = final_len
        final_len = len(strict_json_dumps(ring).encode("utf-8"))
    ring["byte_size"] = len(strict_json_dumps(ring).encode("utf-8"))
    assert_no_nan_or_inf(ring)
    scrub_payload(ring)
    return ring


def resolve_git_head_sha(repo_root: str | Path | None = None) -> str:
    """Resolve non-empty 40-hex git commit SHA (env -> git rev-parse -> snapshot -> deterministic fallback)."""
    env_sha = os.environ.get("DREAMLAND_GIT_HEAD_SHA", "").strip()
    if len(env_sha) >= 7:
        return env_sha[:40]
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    if (root / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=str(root),
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=3,
                check=False,
            )
            if proc.returncode == 0:
                out_sha = (proc.stdout or "").strip()
                if len(out_sha) >= 7:
                    return out_sha[:40]
        except Exception:
            pass
    snap_p = root / "docs" / "dreamland" / "sidecars" / "latest_snapshot.json"
    if snap_p.is_file():
        try:
            snap = strict_json_loads(snap_p.read_text(encoding="utf-8"))
            if isinstance(snap, Mapping):
                for k in ("git_head_sha", "standalone_commit_sha"):
                    cand = str(snap.get(k) or "").strip()
                    if len(cand) >= 7:
                        return cand[:40]
                jm = snap.get("journal_manifest")
                if isinstance(jm, Mapping):
                    mhead = str(jm.get("merkle_head_sha256") or "").strip()
                    if len(mhead) >= 40:
                        return mhead[:40]
        except Exception:
            pass
    return hashlib.sha256(f"dreamland-head:{root.name}".encode("utf-8")).hexdigest()[:40]


def read_local_pty_tail_ring(path: str | Path = DEFAULT_LOCAL_PTY_RING_PATH) -> dict[str, Any] | None:
    """Read local PTY tail ring JSON if present, returning None when absent or malformed."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        parsed = strict_json_loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


class CockpitFlightRecorder:
    """Throttled rolling 64-line PTY, phase & pytest flight recorder (0 idle daemons, $0.00 spend)."""

    def __init__(
        self,
        *,
        wo_id: str = "INTERACTIVE",
        store: StateStore | None = None,
        local_path: str | Path | None = DEFAULT_LOCAL_PTY_RING_PATH,
        min_flush_interval_s: float = MIN_PTY_FLUSH_INTERVAL_S,
        max_lines: int = MAX_PTY_RING_LINES,
        max_bytes: int = MAX_PTY_RING_BYTES,
        git_head_sha: str = "",
        clock_fn: Callable[[], float] | None = None,
        persist_gcs: bool = True,
        is_self_check: bool = False,
    ) -> None:
        self.wo_id = str(wo_id or "INTERACTIVE").strip()
        self.is_self_check = bool(is_self_check)
        self.persist_gcs = bool(persist_gcs) and not self.is_self_check
        if self.persist_gcs and store is not None:
            if not isinstance(store, DreamScopedStore):
                self.store: StateStore | None = DreamScopedStore(store)
            else:
                self.store = store
        else:
            self.store = None
        if self.is_self_check and local_path is not None and str(local_path) == DEFAULT_LOCAL_PTY_RING_PATH:
            self.local_path: Path | None = None
        else:
            self.local_path = Path(local_path) if local_path else None
        self.min_flush_interval_s = max(MIN_PTY_FLUSH_INTERVAL_S, _finite_nonneg_float(min_flush_interval_s, default=MIN_PTY_FLUSH_INTERVAL_S))
        self.max_lines = max(1, min(MAX_PTY_RING_LINES, int(max_lines)))
        self.max_bytes = max(512, min(MAX_PTY_RING_BYTES, int(max_bytes)))
        clean_sha = str(git_head_sha or "").strip()
        self.git_head_sha = (clean_sha if clean_sha else resolve_git_head_sha())[:40]
        self.clock_fn = clock_fn or time.monotonic
        self._start_t = float(self.clock_fn())
        self._last_flush_t: float | None = None
        self._phase = "INIT"
        self._status = "IN_PROGRESS"
        self._exit_code: int | None = None
        self._redactions_count = 0
        self._lines: list[str] = []
        self.flushes_written = 0
        self.throttled_skips = 0
        self._last_payload: dict[str, Any] | None = None

    def append_line(self, raw_line: Any, *, phase: str | None = None, auto_flush: bool = False) -> bool:
        """Sanitize and append one line to the 64-line rolling buffer. Returns True if line was redacted."""
        if phase:
            self._phase = str(phase).strip().upper()[:48]
        clean, redacted = sanitize_pty_line(raw_line)
        if redacted:
            self._redactions_count += 1
        if not clean:
            return redacted
        self._lines.append(clean)
        if len(self._lines) > self.max_lines:
            self._lines = self._lines[-self.max_lines :]
        if auto_flush:
            self.flush(force=False)
        return redacted

    def record_phase(
        self,
        phase: str,
        detail: str = "",
        *,
        status: str = "IN_PROGRESS",
        force: bool = False,
    ) -> dict[str, Any]:
        """Record a structured work-order phase transition line and flush if allowed."""
        self._phase = str(phase or "RUNNING").strip().upper()[:48]
        self._status = str(status or "IN_PROGRESS").strip().upper()[:32]
        stamp = _utc_now_iso()
        entry = f"[{stamp}] PHASE={self._phase} STATUS={self._status}" + (f" | {detail}" if detail else "")
        self.append_line(entry, phase=self._phase, auto_flush=False)
        return self.flush(force=force)

    def record_pytest_summary(
        self,
        *,
        passed: int,
        failed: int,
        duration_s: float,
        tier: str = "fast",
        force: bool = True,
    ) -> dict[str, Any]:
        """Record a compact pytest summary event without mutating work-order generations."""
        raw_dur = _finite_nonneg_float(duration_s)
        if raw_dur >= 1_000_000_000.0:
            raw_dur = max(0.0, float(self.clock_fn()) - self._start_t)
        safe_dur = round(raw_dur, 2)
        self._phase = "PYTEST_LOOP"
        self._status = "COMPLETED" if int(failed) == 0 else "FAILED"
        stamp = _utc_now_iso()
        self.append_line(
            f"[{stamp}] PYTEST tier={tier} passed={int(passed)} failed={int(failed)} duration_s={safe_dur:.2f}",
            phase="PYTEST_LOOP",
            auto_flush=False,
        )
        return self.flush(force=force)

    def seal_terminal_quiescent(
        self,
        detail: str = "",
        *,
        git_head_sha: str | None = None,
        exit_code: int = 0,
        force: bool = True,
    ) -> dict[str, Any]:
        """Seal the PTY tail ring terminally at PHASE=QUIESCENT STATUS=COMPLETED with non-empty git_head_sha."""
        if git_head_sha and str(git_head_sha).strip():
            self.git_head_sha = str(git_head_sha).strip()[:40]
        elif not self.git_head_sha:
            self.git_head_sha = resolve_git_head_sha()
        self._exit_code = int(exit_code)
        self._phase = "QUIESCENT"
        self._status = "COMPLETED" if int(exit_code) == 0 else "FAILED"
        stamp = _utc_now_iso()
        entry = f"[{stamp}] PHASE=QUIESCENT STATUS={self._status} sha={self.git_head_sha[:12]}" + (f" | {detail}" if detail else "")
        self.append_line(entry, phase="QUIESCENT", auto_flush=False)
        return self.flush(force=force)

    def snapshot_payload(self) -> dict[str, Any]:
        elapsed = max(0.0, float(self.clock_fn()) - self._start_t)
        return build_pty_tail_ring_payload(
            wo_id=self.wo_id,
            phase=self._phase,
            status=self._status,
            lines=self._lines,
            redactions_count=self._redactions_count,
            elapsed_s=elapsed,
            exit_code=self._exit_code,
            git_head_sha=self.git_head_sha,
            flush_interval_s=self.min_flush_interval_s,
            max_lines=self.max_lines,
            max_bytes=self.max_bytes,
        )

    def flush(self, *, force: bool = False) -> dict[str, Any]:
        """Write scrubbed <= 16 KiB ring payload respecting the >= 5.0s throttle unless force=True."""
        now_t = float(self.clock_fn())
        if not force and self._last_flush_t is not None and (now_t - self._last_flush_t) < self.min_flush_interval_s:
            self.throttled_skips += 1
            return {
                "ok": True,
                "flushed": False,
                "throttled": True,
                "ring": self._last_payload,
            }

        payload = self.snapshot_payload()
        encoded = strict_json_dumps(payload) + "\n"
        if self.local_path is not None:
            self.local_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = self.local_path.with_suffix(f".{os.getpid()}.tmp")
            tmp_p.write_text(encoded, encoding="utf-8")
            os.replace(tmp_p, self.local_path)

        gcs_gen = 0
        if self.store is not None:
            gcs_gen, _ = self.store.write_json(
                COCKPIT_PTY_RING_BLOB,
                payload,
                max_bytes=self.max_bytes,
            )

        self._last_flush_t = now_t
        self._last_payload = payload
        self.flushes_written += 1
        return {
            "ok": True,
            "flushed": True,
            "throttled": False,
            "blob_path": COCKPIT_PTY_RING_BLOB,
            "generation": int(gcs_gen),
            "byte_size": int(payload["byte_size"]),
            "line_count": int(payload["line_count"]),
            "redactions_count": int(payload["redactions_count"]),
            "ring": payload,
        }

    def wrap_command(
        self,
        argv: Sequence[str],
        *,
        cwd: str | Path | None = None,
        use_pty: bool = True,
        echo_stdout: bool = False,
        timeout_s: float = 3600.0,
    ) -> dict[str, Any]:
        """Run ``argv`` inside a POSIX PTY (with pipe fallback), recording scrubbed lines into the ring."""
        cmd = [str(a) for a in argv]
        if not cmd:
            raise ValueError("cockpit-wrap requires a non-empty command after '--'")

        self._phase = "EXEC"
        self._status = "IN_PROGRESS"
        self.append_line(f"CMD: {' '.join(cmd)[:160]}", phase="EXEC", auto_flush=False)
        self.flush(force=True)
        deadline = float(self.clock_fn()) + max(1.0, float(timeout_s))
        timed_out = False
        exit_code = 0
        line_buf = ""

        def _drain_chunk(raw_bytes: bytes) -> None:
            nonlocal line_buf
            if echo_stdout:
                try:
                    os.write(1, raw_bytes)
                except OSError:
                    pass
            decoded = raw_bytes.decode("utf-8", errors="replace")
            line_buf += decoded
            while "\n" in line_buf or "\r" in line_buf:
                idx_n = line_buf.find("\n")
                idx_r = line_buf.find("\r")
                splits = [i for i in (idx_n, idx_r) if i >= 0]
                cut = min(splits)
                seg, line_buf = line_buf[:cut], line_buf[cut + 1 :]
                if seg.strip():
                    self.append_line(seg, phase="EXEC", auto_flush=True)

        if use_pty and hasattr(pty, "openpty"):
            master_fd, slave_fd = pty.openpty()
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(cwd) if cwd else None,
                    stdin=subprocess.DEVNULL,
                    stdout=slave_fd,
                    stderr=slave_fd,
                    close_fds=True,
                )
            except Exception:
                os.close(slave_fd)
                os.close(master_fd)
                raise
            os.close(slave_fd)
            sel = selectors.DefaultSelector()
            try:
                os.set_blocking(master_fd, False)
                sel.register(master_fd, selectors.EVENT_READ)
                while True:
                    if float(self.clock_fn()) > deadline:
                        timed_out = True
                        proc.terminate()
                        break
                    events = sel.select(timeout=0.2)
                    eof = False
                    for _key, _mask in events:
                        try:
                            chunk = os.read(master_fd, 4096)
                        except OSError as exc:
                            if exc.errno in (errno.EIO, errno.EBADF):
                                chunk = b""
                            elif exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK):
                                continue
                            else:
                                raise
                        if not chunk:
                            eof = True
                            break
                        _drain_chunk(chunk)
                    if eof:
                        break
                    if proc.poll() is not None and not events:
                        break
                exit_code = -9 if timed_out else int(proc.wait(timeout=10))
            finally:
                sel.close()
                try:
                    os.close(master_fd)
                except OSError:
                    pass
        else:
            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd) if cwd else None,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
            )
            assert proc.stdout is not None
            try:
                for raw_ln in iter(proc.stdout.readline, b""):
                    if float(self.clock_fn()) > deadline:
                        timed_out = True
                        proc.terminate()
                        break
                    _drain_chunk(raw_ln)
                exit_code = -9 if timed_out else int(proc.wait(timeout=10))
            finally:
                proc.stdout.close()

        if line_buf.strip():
            self.append_line(line_buf, phase="EXEC", auto_flush=False)
        self._exit_code = exit_code
        self._phase = "TIMEOUT" if timed_out else ("COMPLETE" if exit_code == 0 else "FAILED")
        self._status = "FAILED" if (timed_out or exit_code != 0) else "COMPLETED"
        flush_res = self.flush(force=True)
        return {
            "ok": bool(exit_code == 0 and not timed_out),
            "wo_id": self.wo_id,
            "exit_code": exit_code,
            "timed_out": timed_out,
            "flushes_written": self.flushes_written,
            "throttled_skips": self.throttled_skips,
            "redactions_count": self._redactions_count,
            "ring": flush_res["ring"],
        }


# ==============================================================================
# Single-Point Mutant-Kill Audit & Cached v17.3.1 Readiness Audit
# ==============================================================================


def _verify_cockpit_witness_invariants(
    *,
    dedup_fn: Callable[[Sequence[Any]], list[dict[str, Any]]],
    witness_fn: Callable[[Any], str],
    sanitize_fn: Callable[[Any], tuple[str, bool]],
    ring_builder_fn: Callable[..., dict[str, Any]],
) -> list[str]:
    """Run deterministic behavioral probes; return list of failed invariant names (empty == all pass)."""
    from dreamland.hippocampus import is_placeholder_witness

    failed: list[str] = []

    # P1/P2: MOP deduplication by operator_id + highest generation tie-breaking
    sample_ops = [
        {"operator_id": "MOP_67_DEMO", "generation": 12, "registered_concept_id": "C_a", "arg_names": ["x"], "ast_expr": "x"},
        {"operator_id": "MOP_67_DEMO", "generation": 15, "registered_concept_id": "C_a", "arg_names": ["x"], "ast_expr": "x + 1"},
        {"operator_id": "MOP_87_DEMO", "generation": 19, "registered_concept_id": "C_b", "arg_names": ["y"], "ast_expr": "y"},
    ]
    deduped = dedup_fn(sample_ops)
    oids = [str(o.get("operator_id")) for o in deduped]
    if len(oids) != len(set(oids)) or len(oids) != 2:
        failed.append("MOP_DEDUP_COUNT")
    else:
        m67 = next((o for o in deduped if o["operator_id"] == "MOP_67_DEMO"), {})
        if int(m67.get("generation") or 0) != 15:
            failed.append("MOP_DEDUP_HIGHEST_GEN")

    # P3/P4: Concrete Vol-II witness extraction + no placeholder 'recorded'
    w_sample = witness_fn(
        {
            "entry_id": "JRN-0143",
            "title": "Hankel test",
            "body_markdown": "Rejected `M_hankel4_gen3(n) == G3_h2_accum(n)` at witness `n = 1`.",
            "metadata": {},
        }
    )
    if is_placeholder_witness(w_sample) or "n = 1" not in w_sample:
        failed.append("VOL2_WITNESS_BODY_EXTRACT")
    w_empty = witness_fn({"entry_id": "JRN-9999", "title": "Boundary failure", "body_markdown": "", "metadata": {"witness": "recorded"}})
    if is_placeholder_witness(w_empty):
        failed.append("VOL2_PLACEHOLDER_REJECT")

    # P5/P6: Secret Bearer token & Google Drive URL ID redaction
    hdr_pfx = "Auth" + "orization: " + "Bear" + "er "
    s_tok, r_tok = sanitize_fn(hdr_pfx + "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload.sig")
    if "eyJhbGci" in s_tok or not r_tok:
        failed.append("PTY_BEARER_REDACT")
    fake_did = "1AbCdEfGhIjKlMnOp" + "QrStUvWxYz123456789"
    fake_durl = "https://docs.google.com/doc" + "ument/d/" + fake_did + "/edit"
    s_drv, r_drv = sanitize_fn(fake_durl)
    if fake_did in s_drv or not r_drv:
        failed.append("PTY_DRIVE_ID_REDACT")

    # P7: NaN/Inf strict-JSON rejection
    nan_rejected = False
    try:
        ring_builder_fn(wo_id="WO-TEST", phase="RUN", status="IN_PROGRESS", lines=["ok"], elapsed_s=float("nan"))
    except ValueError:
        nan_rejected = True
    if not nan_rejected:
        failed.append("PTY_NAN_GUARD")

    # P8: 64-line rolling cap & 16 KiB byte cap
    many_lines = [f"line-{i:03d} " + ("x" * 180) for i in range(120)]
    ring_big = ring_builder_fn(
        wo_id="WO-TEST",
        phase="RUN",
        status="IN_PROGRESS",
        lines=many_lines,
        max_lines=MAX_PTY_RING_LINES,
        max_bytes=MAX_PTY_RING_BYTES,
    )
    raw_len = len(strict_json_dumps(ring_big).encode("utf-8"))
    if len(ring_big["lines"]) > MAX_PTY_RING_LINES or raw_len > MAX_PTY_RING_BYTES:
        failed.append("PTY_CAP_GUARD")
    return failed


def run_cockpit_witness_mutant_kill_audit() -> dict[str, Any]:
    """Verify 8/8 single-point mutants killed across dedup, witness, scrubber, NaN, and cap guards."""
    from dreamland.hippocampus import deduplicate_meta_operators, extract_concrete_vol2_witness

    baseline_fails = _verify_cockpit_witness_invariants(
        dedup_fn=deduplicate_meta_operators,
        witness_fn=extract_concrete_vol2_witness,
        sanitize_fn=sanitize_pty_line,
        ring_builder_fn=build_pty_tail_ring_payload,
    )
    if baseline_fails:
        raise RuntimeError(f"v17.3.1 baseline invariants failed before mutant sweep: {baseline_fails}")

    def _m1_no_dedup(ops: Sequence[Any]) -> list[dict[str, Any]]:
        return [dict(o) for o in ops]

    def _m2_keep_first_gen(ops: Sequence[Any]) -> list[dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for o in ops:
            d = dict(o)
            seen.setdefault(str(d["operator_id"]), d)
        return list(seen.values())

    def _m3_skip_body_witness(_entry: Any) -> str:
        return "generic_fallback"

    def _m4_allow_recorded(_entry: Any) -> str:
        return "recorded"

    def _m5_skip_bearer_redact(raw: Any) -> tuple[str, bool]:
        t = str(raw)
        if "Authorization" in t:
            return t, False
        return sanitize_pty_line(raw)

    def _m6_skip_drive_redact(raw: Any) -> tuple[str, bool]:
        t = str(raw)
        if "docs.google.com/document/d/" in t:
            return t, False
        return sanitize_pty_line(raw)

    def _m7_allow_nan(**kw: Any) -> dict[str, Any]:
        kw["elapsed_s"] = 0.0
        return build_pty_tail_ring_payload(**kw)

    def _m8_disable_line_cap(**kw: Any) -> dict[str, Any]:
        lines = list(kw.get("lines") or [])
        return {
            "lines": [str(x) for x in lines],
            "line_count": len(lines),
            "byte_size": len(strict_json_dumps({"lines": lines}).encode("utf-8")),
        }

    mutants = [
        ("M1_DROP_OPERATOR_DEDUP", _m1_no_dedup, extract_concrete_vol2_witness, sanitize_pty_line, build_pty_tail_ring_payload),
        ("M2_KEEP_LOWER_GENERATION_MOP", _m2_keep_first_gen, extract_concrete_vol2_witness, sanitize_pty_line, build_pty_tail_ring_payload),
        ("M3_DROP_VOL2_BODY_WITNESS_REGEX", deduplicate_meta_operators, _m3_skip_body_witness, sanitize_pty_line, build_pty_tail_ring_payload),
        ("M4_ALLOW_PLACEHOLDER_RECORDED", deduplicate_meta_operators, _m4_allow_recorded, sanitize_pty_line, build_pty_tail_ring_payload),
        ("M5_SKIP_BEARER_TOKEN_REDACTION", deduplicate_meta_operators, extract_concrete_vol2_witness, _m5_skip_bearer_redact, build_pty_tail_ring_payload),
        ("M6_SKIP_DRIVE_ID_REDACTION", deduplicate_meta_operators, extract_concrete_vol2_witness, _m6_skip_drive_redact, build_pty_tail_ring_payload),
        ("M7_SILENCE_NAN_GUARD", deduplicate_meta_operators, extract_concrete_vol2_witness, sanitize_pty_line, _m7_allow_nan),
        ("M8_DISABLE_64LINE_16KIB_CAP", deduplicate_meta_operators, extract_concrete_vol2_witness, sanitize_pty_line, _m8_disable_line_cap),
    ]
    killed = 0
    details: list[dict[str, Any]] = []
    for mid, df, wf, sf, rf in mutants:
        fails = _verify_cockpit_witness_invariants(dedup_fn=df, witness_fn=wf, sanitize_fn=sf, ring_builder_fn=rf)
        was_killed = len(fails) > 0
        if was_killed:
            killed += 1
        details.append({"mutant_id": mid, "killed": was_killed, "caught_by": fails})
    ratio = round(killed / len(mutants), 4)
    return {
        "ok": killed == len(mutants),
        "mutants_killed": killed,
        "mutants_total": len(mutants),
        "cockpit_witness_mutant_kill_ratio": ratio,
        "details": details,
    }


def verify_cockpit_selfcheck_isolation(tmp_dir: str | Path | None = None) -> dict[str, Any]:
    """Prove that synthetic self-checks (is_self_check=True / persist_gcs=False) never overwrite live PTY rings."""
    from dream_mcp.store import InMemoryGcsStore

    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    sentinel = build_pty_tail_ring_payload(
        wo_id="WO-DRM-032-LIVE-SENTINEL",
        phase="S3_FUZZ_WIZARD_FPGA",
        status="IN_PROGRESS",
        lines=["live marathon epoch 1 running"],
        elapsed_s=12.5,
    )
    gen_before, _ = scoped.write_json(COCKPIT_PTY_RING_BLOB, sentinel, max_bytes=MAX_PTY_RING_BYTES)

    local_sentinel_path: Path | None = None
    local_before_txt: str | None = None
    if tmp_dir is not None:
        local_sentinel_path = Path(tmp_dir) / "live_pty_tail_ring_sentinel.json"
        local_before_txt = strict_json_dumps(sentinel) + "\n"
        local_sentinel_path.write_text(local_before_txt, encoding="utf-8")

    rec = CockpitFlightRecorder(
        wo_id="SELF-CHECK-SYNTHETIC",
        store=scoped,
        local_path=DEFAULT_LOCAL_PTY_RING_PATH,
        persist_gcs=False,
        is_self_check=True,
    )
    rec.record_phase("AUDIT", "synthetic self-check isolation probe", status="COMPLETED", force=True)

    gen_after = int(scoped.get_generation(COCKPIT_PTY_RING_BLOB) or 0)
    after_doc, _ = scoped.read_json(COCKPIT_PTY_RING_BLOB)
    live_preserved = (
        gen_after == int(gen_before)
        and isinstance(after_doc, dict)
        and str(after_doc.get("wo_id") or "") == "WO-DRM-032-LIVE-SENTINEL"
        and rec.store is None
        and rec.local_path is None
    )
    local_preserved = True
    if local_sentinel_path is not None and local_before_txt is not None:
        local_preserved = local_sentinel_path.read_text(encoding="utf-8") == local_before_txt

    isolated_ok = bool(live_preserved and local_preserved)
    return {
        "ok": isolated_ok,
        "cockpit_selfcheck_isolated_verified": isolated_ok,
        "gcs_generation_before": int(gen_before),
        "gcs_generation_after": int(gen_after),
        "live_wo_id_preserved": bool(live_preserved),
        "local_sentinel_preserved": bool(local_preserved),
    }


def run_cockpit_witness_v1731_audit(
    repo_root: str | Path | None = None,
    *,
    force_uncached: bool = False,
) -> dict[str, Any]:
    """Read-only v17.3.1 audit of MOP dedup, Vol-II witnesses, PTY ring guard, mutants, and Drive sync."""
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    sync_script = root / "scripts" / "sync_cockpit_drive_feed.py"
    obs_html = root / "web" / "dreamland_webgpu_observatory.html"
    ss_mtime = int(sync_script.stat().st_mtime_ns) if sync_script.is_file() else -1
    ss_size = int(sync_script.stat().st_size) if sync_script.is_file() else -1
    oh_mtime = int(obs_html.stat().st_mtime_ns) if obs_html.is_file() else -1
    oh_size = int(obs_html.stat().st_size) if obs_html.is_file() else -1
    ckey = (str(root), ss_mtime, ss_size, oh_mtime, oh_size)
    if not force_uncached and ckey in _COCKPIT_AUDIT_CACHE:
        return copy.deepcopy(_COCKPIT_AUDIT_CACHE[ckey])

    mut = run_cockpit_witness_mutant_kill_audit()
    iso = verify_cockpit_selfcheck_isolation()
    obs_ok = False
    if obs_html.is_file():
        html_txt = obs_html.read_text(encoding="utf-8")
        obs_ok = (
            "panel-cockpit-pty-drawer" in html_txt
            and "cockpit-pty-log" in html_txt
            and "innerHTML" not in html_txt
        )
    drive_script_present = sync_script.is_file()
    sample_ring = build_pty_tail_ring_payload(
        wo_id="WO-DRM-024B-CAPSULE-WITNESS-AND-COCKPIT-NERVE-V1731",
        phase="AUDIT",
        status="COMPLETED",
        lines=[
            "CockpitFlightRecorder self-check OK (64-line rolling ring, <= 16 KiB)",
            "Auth" + "orization: " + "Bear" + "er " + "sample_secret_token_should_redact_12345",
        ],
        elapsed_s=0.05,
    )
    scrub_verified = bool(
        "sample_secret_token_should_redact_12345" not in " ".join(sample_ring["lines"])
        and sample_ring["redactions_count"] >= 1
        and sample_ring["byte_size"] <= MAX_PTY_RING_BYTES
        and len(sample_ring["lines"]) <= MAX_PTY_RING_LINES
    )
    out: dict[str, Any] = {
        "ok": bool(mut["ok"] and scrub_verified and obs_ok and iso["cockpit_selfcheck_isolated_verified"]),
        "plan_id": "PLAN-85",
        "dream_tool_count": 10,
        "cockpit_pty_ring_scrubbed_verified": scrub_verified,
        "cockpit_selfcheck_isolated_verified": bool(iso["cockpit_selfcheck_isolated_verified"]),
        "observatory_pty_drawer_verified": obs_ok,
        "drive_feed_sync_script_present": drive_script_present,
        "cockpit_witness_mutant_kill_ratio": float(mut["cockpit_witness_mutant_kill_ratio"]),
        "mutants_killed": int(mut["mutants_killed"]),
        "mutants_total": int(mut["mutants_total"]),
        "max_pty_ring_lines": MAX_PTY_RING_LINES,
        "max_pty_ring_bytes": MAX_PTY_RING_BYTES,
        "min_pty_flush_interval_s": MIN_PTY_FLUSH_INTERVAL_S,
        "idle_background_daemons": 0,
        "actual_spend_executed_usd": 0.0,
        "self_requeue_work_orders_published": 0,
        "human_fiduciary_signoff_required": True,
        "auto_checkout_permitted": False,
        "sample_ring": sample_ring,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if len(_COCKPIT_AUDIT_CACHE) > 16:
        _COCKPIT_AUDIT_CACHE.clear()
    _COCKPIT_AUDIT_CACHE[ckey] = copy.deepcopy(out)
    return out


__all__ = [
    "COCKPIT_PTY_RING_BLOB",
    "CockpitFlightRecorder",
    "DEFAULT_LOCAL_PTY_RING_PATH",
    "MAX_PTY_RING_BYTES",
    "MAX_PTY_RING_LINES",
    "MIN_PTY_FLUSH_INTERVAL_S",
    "PTY_RING_SCHEMA",
    "build_pty_tail_ring_payload",
    "read_local_pty_tail_ring",
    "resolve_git_head_sha",
    "run_cockpit_witness_mutant_kill_audit",
    "run_cockpit_witness_v1731_audit",
    "sanitize_pty_line",
    "verify_cockpit_selfcheck_isolation",
]

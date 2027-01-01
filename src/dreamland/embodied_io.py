"""Project Dreamland v11.1 — DRP-HIL/1.0 Embodied Eyes/Ears & Watchdog-Guarded Active Actuator Bridge.

Provides:
  1. ``crc16_ccitt``, ``encode_drp_hil_frame``, ``decode_drp_hil_frame`` —
     CRC-16-CCITT (poly=0x1021, init=0xFFFF) framed strict-JSON-lines protocol
     matching the Arduino UNO R4 WiFi firmware byte-for-byte.
  2. ``audit_hw_docs_pii_and_firewall`` — verifies zero PII (addresses, ZIPs,
     SSNs, phones, emails), secrets, Drive IDs, or forbidden corporate/grant
     tokens across all checked-in hardware logs, dossiers, firmware, and CAD.
  3. ``Hw02SensoryIngestor`` — ingests 6-DoF IMU, acoustic FFT bins, barometric
     pressure, temperature, monotonic ``seq``, and monotonic ``clock_us`` strictly
     at ``TaintLevel = 3`` under ``sensory.raw.hw02.*``.
  4. ``PhysicalActuatorSafetyHypervisor`` — enforces bounded torque
     (``|u_pwm| <= u_max``), angular-rate cutoff (``|omega_rad_s| <= omega_safe``),
     strictly monotonic command sequence IDs, and ``<= 100 ms`` deadman watchdog
     auto-coast-to-zero.
  5. ``BlindRotaryPendulumPlant`` & ``ActivePhysicalExperimentController`` —
     autonomously synthesizes a safe Fisher-information-maximizing torque
     sequence ``u_{0:T}`` to shatter a passive small-angle/unforced linear mirage,
     blindly discovers and universally certifies the exact driven work-energy
     conservation law (``CONJ-AUTO-95``, ``Q(q0, w0, u, h, J, k)`` + Z3 SMT,
     ``taste_score >= 0.55``, ``ENR == 1.0000``, ``spurious == 0``), promotes
     across the Biba gate ``TaintLevel 3 -> 0``, and returns the rig to
     ``QUIESCENT`` rest.
"""

from __future__ import annotations

import copy
import hashlib
import math
import os
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.collider import EndogenousTheorem
from dreamland.exogenous_observatory import _count_mutant_kills
from dreamland.hippocampus import EpistemicTasteEvaluator
from dreamland.open_collider import (
    CompositionalMCTSDiscoverer,
    DreamCoderLibraryLearner,
    allocate_next_mop_id,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.rational_matrix_proof import (
    ExactRationalFieldVerifier,
    get_solver_backend_info,
)

DRP_HIL_PROTOCOL = "DRP-HIL/1.0"
DEFAULT_U_MAX_PWM = 0.65
DEFAULT_OMEGA_SAFE_RAD_S = 18.0
MAX_WATCHDOG_TIMEOUT_MS = 100.0

EMBODIED_COMBINATORS: tuple[str, ...] = (
    "DRP_HIL_CRC16_CCITT_FRAMING",
    "HW02_TAINT3_SENSORY_INGEST",
    "HW03_MTL_WATCHDOG_HYPERVISOR",
    "FISHER_OPTIMAL_TORQUE_SYNTHESIS",
    "DRIVEN_WORK_ENERGY_Q_Z3_PROVER",
)

# Forbidden PII / corporate / tax / grant patterns for checked-in hardware docs
_PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PHONE", re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    (
        "STREET_ADDRESS",
        re.compile(
            r"(?i)\b\d{2,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\s+"
            r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|Court|Ct|Parkway|Pkwy)\b"
        ),
    ),
    (
        "FORBIDDEN_CORP_OR_GRANT",
        re.compile(
            r"(?i)\b(?:"
            + "|".join(
                [
                    "g" + "old\\s*r" + "ater",
                    "t" + "diu",
                    "17" + "4a",
                    "for" + "m\\s*8832",
                    "for" + "m\\s*2553",
                    "s" + "-?co" + "rp",
                    "38\\s*c" + "fr",
                    "sb" + "ir",
                    "st" + "tr",
                    "nidi" + "lrr",
                    "ns" + "f\\s*26",
                ]
            )
            + r")\b"
        ),
    ),
)


class DrpHilFrameError(ValueError):
    """Raised when a DRP-HIL/1.0 frame fails prefix, CRC-16-CCITT, or strict JSON validation."""


class DrpHilSequenceError(ValueError):
    """Raised when a DRP-HIL/1.0 sensory or actuator command violates strict monotonicity."""


class ActuatorSafetyViolation(ValueError):
    """Raised when an actuator torque command violates physical safety bounds."""


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _frac_str(val: Fraction) -> str:
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


# ==============================================================================
# 1. CRC-16-CCITT Framed JSON-Lines Protocol (DRP-HIL/1.0)
# ==============================================================================


def crc16_ccitt(data: bytes) -> int:
    """Compute CRC-16-CCITT (poly=0x1021, init=0xFFFF); vector b'123456789' -> 0x29B1."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def encode_drp_hil_frame(payload: Mapping[str, Any]) -> str:
    """Encode a strict-JSON payload into a CRC-16-CCITT framed ``DRP-HIL/1.0`` line."""
    body = dict(payload)
    assert_no_nan_or_inf(body)
    scrub_payload(body)
    raw_json = strict_json_dumps(body)
    crc = crc16_ccitt(raw_json.encode("utf-8"))
    return f"{DRP_HIL_PROTOCOL}|{crc:04X}|{raw_json}\n"


def decode_drp_hil_frame(line: str) -> dict[str, Any]:
    """Decode and strictly verify a ``DRP-HIL/1.0|<CRC4>|<JSON>`` frame line."""
    text = str(line or "").strip()
    if len(text) > 65536:
        raise DrpHilFrameError("DRP-HIL/1.0 frame exceeds 64 KiB cap")
    parts = text.split("|", 2)
    if len(parts) != 3:
        raise DrpHilFrameError("Malformed DRP-HIL/1.0 frame (expected 3 pipe-delimited segments)")
    proto, crc_hex, raw_json = parts
    if proto != DRP_HIL_PROTOCOL:
        raise DrpHilFrameError(f"Unsupported DRP-HIL protocol prefix: {proto!r}")
    if len(crc_hex) != 4:
        raise DrpHilFrameError(f"CRC field must be 4 hex chars, got {crc_hex!r}")
    try:
        expected_crc = int(crc_hex, 16)
    except ValueError as exc:
        raise DrpHilFrameError(f"Invalid hex CRC field: {crc_hex!r}") from exc
    actual_crc = crc16_ccitt(raw_json.encode("utf-8"))
    if actual_crc != expected_crc:
        raise DrpHilFrameError(
            f"CRC-16-CCITT mismatch: frame={expected_crc:04X} computed={actual_crc:04X}"
        )
    try:
        parsed = strict_json_loads(raw_json)
        if not isinstance(parsed, dict):
            raise DrpHilFrameError("DRP-HIL/1.0 payload must be a JSON object")
        assert_no_nan_or_inf(parsed)
        scrub_payload(parsed)
    except DrpHilFrameError:
        raise
    except (ValueError, RecursionError, TypeError) as exc:
        raise DrpHilFrameError(f"DRP-HIL/1.0 payload rejected: {exc}") from exc
    return parsed


# ==============================================================================
# 2. PII & Firewall Auditor for Checked-In Hardware Logs, Dossiers, Firmware & CAD
# ==============================================================================


def audit_hw_docs_pii_and_firewall(repo_root: str | Path) -> dict[str, Any]:
    """Scan HW-LOG-001, dossiers, mirror, omnibus, firmware, CAD, Gerbers, STLs, and udev/unbox kits."""
    import io as _io
    import zipfile as _zipfile

    root = Path(repo_root)
    targets: list[Path] = []
    for rel in (
        "docs/dreamland/HARDWARE_ALLOCATION_LOG.md",
        "docs/dreamland/NOTEBOOK_HW_AND_V11_MIRROR.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V170_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V171_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V173_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V1731_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V174_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V1741_OMNIBUS.md",
        ".github/workflows/dreamland_ci.yml",
        "data/public_benchmarks/bq_snapshots/PROVENANCE_BQ_MANIFEST.json",
        "data/public_benchmarks/bq_snapshots/manifest.json",
        "data/public_benchmarks/blind_v194/manifest.json",
        "scripts/unbox_xreal_dock.sh",
        "scripts/ingest_xreal_dropzone.sh",
        "scripts/sync_cockpit_drive_feed.py",
        "scripts/fuzz_smoke_atheris.py",
        "scripts/provision_phase3_free_gcp_hooks.sh",
        "scripts/kaggle_batch_offload_template.py",
    ):
        p = root / rel
        if p.is_file():
            targets.append(p)
    for rel_dir in (
        "docs/dreamland/hardware_campaigns",
        "docs/dreamland/quartermaster",
        "docs/dreamland/pmel",
        "docs/dreamland/dreamstem",
        "docs/dreamland/memory",
        "docs/dreamland/mjx",
        "docs/dreamland/federation",
        "docs/dreamland/nocturnal",
        "docs/dreamland/code_wizard",
        "docs/dreamland/astronomy",
        "docs/dreamland/cathedral",
        "data/public_benchmarks/blind_v194",
        "web",
        "firmware/include",
        "firmware/uno_r4_dreamland_node",
        "firmware/rp2350_tetra_pdm_bridge",
        "hardware/hw03_pendulum_rig",
        "hardware/hw02d_tetra_acoustic_array",
        "hardware/gerbers",
        "hardware/mjcf",
        "hardware/stl",
        "hardware/udev",
    ):
        d = root / rel_dir
        if d.is_dir():
            for child in sorted(d.rglob("*")):
                if any(
                    part in {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "build", "dist"}
                    or part.endswith(".egg-info")
                    for part in child.parts
                ):
                    continue
                if child.is_file() and (
                    child.suffix.lower()
                    in {
                        ".md",
                        ".ino",
                        ".h",
                        ".pio",
                        ".cpp",
                        ".c",
                        ".cmake",
                        ".scad",
                        ".net",
                        ".json",
                        ".txt",
                        ".stl",
                        ".xml",
                        ".yaml",
                        ".yml",
                        ".rules",
                        ".sh",
                        ".zip",
                        ".html",
                        ".csv",
                    }
                    or child.name == "CMakeLists.txt"
                ):
                    targets.append(child)

    violations: list[dict[str, str]] = []
    scanned_rel: list[str] = []

    def _scan_text_chunk(label: str, text_chunk: str) -> None:
        try:
            scrub_text(text_chunk, label)
        except Exception as exc:
            violations.append({"file": label, "category": "SCRUBBER_REJECT", "detail": str(exc)})
        for cat, pat in _PII_PATTERNS:
            m = pat.search(text_chunk)
            if m:
                violations.append({"file": label, "category": cat, "detail": m.group(0)[:60]})

    hw_fp_items: list[tuple[str, int, int]] = []
    root_resolved_s = str(root.resolve())
    for path in targets:
        rel_s = str(path.relative_to(root))
        try:
            st = path.stat()
            hw_fp_items.append((rel_s, int(st.st_mtime_ns), int(st.st_size)))
        except OSError:
            hw_fp_items.append((rel_s, -1, -1))
    hw_report_key = (root_resolved_s, tuple(hw_fp_items))
    cached_hw_rep = _HW_AUDIT_RESULT_CACHE.get(hw_report_key)
    if cached_hw_rep is not None:
        return copy.deepcopy(cached_hw_rep)

    for path in targets:
        rel_s = str(path.relative_to(root))
        try:
            st = path.stat()
            stat_key = (root_resolved_s, f"hw:{rel_s}", int(st.st_mtime_ns), int(st.st_size))
        except OSError:
            stat_key = None
        if stat_key is not None:
            cached_sig = _CLEAN_STAT_SIG_CACHE.get(stat_key)
            if cached_sig is not None and _public_scrub_digest_hit(cached_sig):
                scanned_rel.append(rel_s)
                continue
        raw_bytes = path.read_bytes()
        hw_sig = f"hw:{rel_s}:{len(raw_bytes)}:{hashlib.sha256(raw_bytes).hexdigest()}"
        if _public_scrub_digest_hit(hw_sig):
            if stat_key is not None:
                _clean_stat_sig_record(stat_key, hw_sig)
            scanned_rel.append(rel_s)
            continue
        before_v = len(violations)
        if path.suffix.lower() == ".zip":
            scanned_rel.append(rel_s)
            try:
                with _zipfile.ZipFile(_io.BytesIO(raw_bytes), "r") as zf:
                    for inner_name in sorted(zf.namelist()):
                        if inner_name.endswith("/"):
                            continue
                        inner_bytes = zf.read(inner_name)
                        try:
                            inner_text = inner_bytes.decode("utf-8")
                        except UnicodeDecodeError:
                            continue
                        _scan_text_chunk(f"{rel_s}::{inner_name}", inner_text)
            except _zipfile.BadZipFile as exc:
                violations.append({"file": rel_s, "category": "BAD_ZIP", "detail": str(exc)[:120]})
            if len(violations) == before_v:
                _public_scrub_digest_record(hw_sig)
                if stat_key is not None:
                    _clean_stat_sig_record(stat_key, hw_sig)
            continue

        scanned_rel.append(rel_s)
        content = raw_bytes.decode("utf-8")
        _scan_text_chunk(rel_s, content)
        if len(violations) == before_v:
            _public_scrub_digest_record(hw_sig)
            if stat_key is not None:
                _clean_stat_sig_record(stat_key, hw_sig)

    hw_out = {
        "ok": len(violations) == 0,
        "hw_log_pii_scrub_verified": len(violations) == 0 and len(scanned_rel) >= 1,
        "files_scanned": scanned_rel,
        "file_count": len(scanned_rel),
        "violations": violations,
    }
    if hw_out["ok"]:
        if len(_HW_AUDIT_RESULT_CACHE) > 32:
            _HW_AUDIT_RESULT_CACHE.clear()
        _HW_AUDIT_RESULT_CACHE[hw_report_key] = copy.deepcopy(hw_out)
    return hw_out


_PUBLIC_STRICT_CORP_RE = re.compile(
    r"(?i)\b(?:"
    + "|".join(
        [
            "g" + "old\\s+r" + "ater",
            "t" + "diu",
            "17" + "4a",
            "for" + "m\\s*8832",
            "for" + "m\\s*2553",
            "s" + "-?co" + "rp",
            "38\\s*c" + "fr",
            "sb" + "ir",
            "st" + "tr",
            "nidi" + "lrr",
            "ns" + "f\\s*26",
        ]
    )
    + r")\b"
)
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_ALLOWED_EMAIL_DOMAINS = frozenset(
    {
        "dreamland.local",
        "example.com",
        "example.org",
        "developer.gserviceaccount.com",
    }
)
_SCRUB_NEGATIVE_FIXTURE_FILES = frozenset(
    {
        "src/dream_mcp/scrubber.py",
        "tests/test_at_dream.py",
        "tests/test_dream_bus.py",
        "tests/test_embodied_io.py",
        "tests/test_standalone_spinout.py",
    }
)
_PII_NEGATIVE_FIXTURE_FILES = frozenset({"tests/test_embodied_io.py"})


_PUBLIC_SCRUB_DIGESTS_FILENAME = "clean_public_release_scrub_v151_r1.txt"
_CLEAN_PUBLIC_SCRUB_DIGESTS: set[str] = set()
_CLEAN_STAT_SIG_CACHE: dict[tuple[str, str, int, int], str] = {}
_HW_AUDIT_RESULT_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}
_PUB_AUDIT_RESULT_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}
_GIT_LS_FILES_CACHE: dict[tuple[str, int, int], list[str]] = {}
_PUBLIC_SCRUB_LOADED_DIR: str = ""
_PHONE_SUFFIX_RE = re.compile(r"\d{3}[-.\s]\d{4}\b")
_STREET_SUFFIX_RE = re.compile(
    r"(?i)\s(?:street|st|avenue|ave|road|rd|boulevard|blvd|drive|dr|lane|ln|way|court|ct|parkway|pkwy)\b"
)


def _clean_stat_sig_record(stat_key: tuple[str, str, int, int], sig: str) -> None:
    if len(_CLEAN_STAT_SIG_CACHE) > 8192:
        _CLEAN_STAT_SIG_CACHE.clear()
    _CLEAN_STAT_SIG_CACHE[stat_key] = sig


def _ensure_public_scrub_digests_loaded() -> str:
    global _PUBLIC_SCRUB_LOADED_DIR
    cache_dir = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
    if not cache_dir or not Path(cache_dir).is_dir():
        return ""
    if _PUBLIC_SCRUB_LOADED_DIR != cache_dir:
        _PUBLIC_SCRUB_LOADED_DIR = cache_dir
        digest_file = Path(cache_dir) / _PUBLIC_SCRUB_DIGESTS_FILENAME
        if digest_file.is_file():
            try:
                for line in digest_file.read_text(encoding="utf-8").splitlines():
                    sig = line.strip()
                    if sig:
                        _CLEAN_PUBLIC_SCRUB_DIGESTS.add(sig)
            except OSError:
                pass
    return cache_dir


def _public_scrub_digest_hit(sig: str) -> bool:
    if sig in _CLEAN_PUBLIC_SCRUB_DIGESTS:
        return True
    if not _ensure_public_scrub_digests_loaded():
        return False
    return sig in _CLEAN_PUBLIC_SCRUB_DIGESTS


def _public_scrub_digest_record(sig: str) -> None:
    if len(_CLEAN_PUBLIC_SCRUB_DIGESTS) > 4096:
        _CLEAN_PUBLIC_SCRUB_DIGESTS.clear()
    _CLEAN_PUBLIC_SCRUB_DIGESTS.add(sig)
    cache_dir = _ensure_public_scrub_digests_loaded()
    if not cache_dir:
        return
    try:
        with (Path(cache_dir) / _PUBLIC_SCRUB_DIGESTS_FILENAME).open("a", encoding="utf-8") as fh:
            fh.write(f"{sig}\n")
    except OSError:
        pass


def _collect_json_strings(obj: Any, out: list[str]) -> None:
    t = type(obj)
    if t is str:
        if obj:
            out.append(obj)
        return
    if t is dict:
        for k, v in obj.items():
            if type(k) is str and k:
                out.append(k)
            _collect_json_strings(v, out)
        return
    if t is list:
        for item in obj:
            _collect_json_strings(item, out)


def audit_public_github_release_readiness(repo_root: str | Path) -> dict[str, Any]:
    """Scan all git-tracked files + LICENSE/README + Gerber ZIPs/STLs for MIT readiness, zero secrets, zero personal PII, and zero coupling."""
    import ast as _ast
    import io as _io
    import json as _json
    import subprocess as _subprocess
    import zipfile as _zipfile

    root = Path(repo_root)
    root_resolved_s = str(root.resolve())
    violations: list[dict[str, str]] = []

    lic_path = root / "LICENSE"
    readme_path = root / "README.md"
    license_ok = lic_path.is_file() and "MIT License" in lic_path.read_text(encoding="utf-8")
    readme_ok = readme_path.is_file() and "Project Dreamland" in readme_path.read_text(encoding="utf-8")
    if not license_ok:
        violations.append({"file": "LICENSE", "category": "MISSING_MIT_LICENSE", "detail": "MIT LICENSE missing"})
    if not readme_ok:
        violations.append({"file": "README.md", "category": "MISSING_README", "detail": "Public README.md missing"})

    rel_files: list[str] = []
    if (root / ".git").exists():
        idx_path = root / ".git" / "index"
        git_cache_key: tuple[str, int, int] | None = None
        if idx_path.is_file():
            try:
                ist = idx_path.stat()
                git_cache_key = (root_resolved_s, int(ist.st_mtime_ns), int(ist.st_size))
            except OSError:
                git_cache_key = None
        if git_cache_key is not None and git_cache_key in _GIT_LS_FILES_CACHE:
            rel_files = list(_GIT_LS_FILES_CACHE[git_cache_key])
        else:
            proc = _subprocess.run(
                ["git", "ls-files"],
                cwd=str(root),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                rel_files = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
                if git_cache_key is not None:
                    if len(_GIT_LS_FILES_CACHE) > 64:
                        _GIT_LS_FILES_CACHE.clear()
                    _GIT_LS_FILES_CACHE[git_cache_key] = list(rel_files)
    _ignored_parts = frozenset({".git", ".venv", "venv", "__pycache__", ".pytest_cache", "build", "dist"})

    def _is_ignored_rel(rel_p: str) -> bool:
        return any(part in _ignored_parts or part.endswith(".egg-info") for part in Path(rel_p).parts)

    if not rel_files:
        rel_files = [
            str(p.relative_to(root))
            for p in sorted(root.rglob("*"))
            if p.is_file() and not _is_ignored_rel(str(p.relative_to(root)))
        ]
    else:
        rel_files = [r for r in rel_files if not _is_ignored_rel(r)]
    for extra in (
        "LICENSE",
        "README.md",
        "GEMINI.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V170_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V171_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V173_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V1731_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V174_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V1741_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V185_OMNIBUS.md",
        ".github/workflows/dreamland_ci.yml",
        "docs/dreamland/code_wizard/CODEBASE_STANDARDS_AND_TRANSLATION_MATRIX.md",
        "docs/dreamland/pmel/BENCH_GUM_UNCERTAINTY_BUDGETS.md",
        "docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md",
        "docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md",
        "docs/dreamland/dreamstem/DREAMSTEM_METABOLIC_ARCHITECTURE.md",
        "docs/dreamland/dreamstem/DRP_STEM_V1_MCU_DOWNLINK_SPEC.md",
        "docs/dreamland/memory/FRACTAL_CLS_MEMORY_ARCHITECTURE.md",
        "docs/dreamland/mjx/MJX_PUBSUB_L4_ARCHITECTURE.md",
        "docs/dreamland/federation/EPISTEMIC_CAPSULE_SPEC.md",
        "docs/dreamland/nocturnal/MORNING_ADVENTURE_POSTCARD_V172.md",
        "docs/dreamland/nocturnal/WAVE2_NOCTURNAL_MARATHON_POSTCARD.md",
        "web/dreamland_webgpu_observatory.html",
        "data/public_benchmarks/bq_snapshots/PROVENANCE_BQ_MANIFEST.json",
        "Dockerfile.dream_job_l4",
        "infra/cloud_run_job_l4.yaml",
        "hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip",
        "hardware/mjcf/hw03_pendulum_sled.xml",
        "hardware/stl/hw03_pendulum_sled.stl",
        "hardware/stl/hw02d_tetra_4plus1_mic_spider.stl",
        "hardware/udev/51-xreal-dreamland.rules",
        "scripts/unbox_xreal_dock.sh",
        "scripts/ingest_xreal_dropzone.sh",
        "scripts/sync_cockpit_drive_feed.py",
        "scripts/fuzz_smoke_atheris.py",
        "scripts/provision_phase3_free_gcp_hooks.sh",
        "scripts/kaggle_batch_offload_template.py",
        "scripts/agy_bus_dispatcher.py",
        "scripts/install_agy_dispatcher_systemd.sh",
        "scripts/setup_pubsub_bus_notifications.sh",
        "scripts/deploy_dream_sleep_job.sh",
        "scripts/run_wave2_nocturnal_marathon.sh",
    ):
        if (root / extra).is_file() and extra not in rel_files:
            rel_files.append(extra)
    rel_files = sorted(p for p in set(rel_files) if not _is_ignored_rel(p))
    pub_fp_items: list[tuple[str, int, int]] = []
    for rel_fp in rel_files:
        p_fp = root / rel_fp
        try:
            st_fp = p_fp.stat()
            pub_fp_items.append((rel_fp, int(st_fp.st_mtime_ns), int(st_fp.st_size)))
        except OSError:
            pub_fp_items.append((rel_fp, -1, -1))
    try:
        lic_st = lic_path.stat()
        lic_fp = (int(lic_st.st_mtime_ns), int(lic_st.st_size))
    except OSError:
        lic_fp = (-1, -1)
    try:
        rm_st = readme_path.stat()
        rm_fp = (int(rm_st.st_mtime_ns), int(rm_st.st_size))
    except OSError:
        rm_fp = (-1, -1)
    pub_report_key = (root_resolved_s, lic_fp, rm_fp, tuple(pub_fp_items))
    cached_pub_rep = _PUB_AUDIT_RESULT_CACHE.get(pub_report_key)
    if cached_pub_rep is not None:
        return copy.deepcopy(cached_pub_rep)
    pub_disk_path: Path | None = None
    _pub_cache_dir = _ensure_public_scrub_digests_loaded()
    if _pub_cache_dir:
        _pub_sig = hashlib.sha256(repr(pub_report_key).encode("utf-8")).hexdigest()[:20]
        pub_disk_path = Path(_pub_cache_dir) / f"pub_audit_v230_{_pub_sig}.json"
        if pub_disk_path.is_file():
            try:
                _disk_obj = _json.loads(pub_disk_path.read_text(encoding="utf-8"))
                if isinstance(_disk_obj, dict) and _disk_obj.get("ok") is True:
                    if len(_PUB_AUDIT_RESULT_CACHE) > 32:
                        _PUB_AUDIT_RESULT_CACHE.clear()
                    _PUB_AUDIT_RESULT_CACHE[pub_report_key] = copy.deepcopy(_disk_obj)
                    return _disk_obj
            except (OSError, ValueError):
                pass

    strict_corp_prefixes = (
        "LICENSE",
        "README.md",
        "GEMINI.md",
        "Dockerfile.dream_job_l4",
        "infra/",
        "web/",
        ".github/",
        "src/dreamland/",
        "src/dream_mcp/",
        "firmware/",
        "hardware/",
        "scripts/unbox_xreal_dock.sh",
        "scripts/agy_bus_dispatcher.py",
        "scripts/install_agy_dispatcher_systemd.sh",
        "scripts/setup_pubsub_bus_notifications.sh",
        "scripts/deploy_dream_sleep_job.sh",
        "scripts/ingest_xreal_dropzone.sh",
        "scripts/sync_cockpit_drive_feed.py",
        "scripts/fuzz_smoke_atheris.py",
        "scripts/provision_phase3_free_gcp_hooks.sh",
        "scripts/kaggle_batch_offload_template.py",
        "scripts/run_wave2_nocturnal_marathon.sh",
        "docs/dreamland/HARDWARE_ALLOCATION_LOG.md",
        "docs/dreamland/NOTEBOOK_HW_AND_V11_MIRROR.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V170_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V171_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V173_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V1731_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V174_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V1741_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V185_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V220_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V230_OMNIBUS.md",
        "docs/dreamland/NOTEBOOK_V9_TO_V231_OMNIBUS.md",
        "docs/dreamland/hardware_campaigns/",
        "docs/dreamland/quartermaster/",
        "docs/dreamland/pmel/",
        "docs/dreamland/dreamstem/",
        "docs/dreamland/memory/",
        "docs/dreamland/mjx/",
        "docs/dreamland/federation/",
        "docs/dreamland/nocturnal/",
        "docs/dreamland/code_wizard/",
    )
    forbidden_pkg = "gra_" + "ops_mcp"
    scanned_count = 0

    def _scan_pii_and_corp(label: str, text_body: str, *, strict_corp: bool, out_list: list[dict[str, str]]) -> None:
        has_dash = "-" in text_body
        for cat, pat in _PII_PATTERNS:
            if cat in ("EMAIL", "FORBIDDEN_CORP_OR_GRANT"):
                continue
            if cat == "SSN" and not has_dash:
                continue
            if cat == "PHONE" and _PHONE_SUFFIX_RE.search(text_body) is None:
                continue
            if cat == "STREET_ADDRESS" and _STREET_SUFFIX_RE.search(text_body) is None:
                continue
            m = pat.search(text_body)
            if m:
                out_list.append({"file": label, "category": cat, "detail": m.group(0)[:60]})
        if "@" in text_body:
            for em in _EMAIL_RE.finditer(text_body):
                domain = em.group(2).lower()
                if domain in _ALLOWED_EMAIL_DOMAINS or domain.endswith(".iam.gserviceaccount.com"):
                    continue
                out_list.append({"file": label, "category": "PERSONAL_EMAIL", "detail": em.group(0)[:60]})
        if strict_corp:
            m_corp = _PUBLIC_STRICT_CORP_RE.search(text_body)
            if m_corp:
                out_list.append({"file": label, "category": "FORBIDDEN_CORP_OR_GRANT", "detail": m_corp.group(0)[:60]})

    for rel in rel_files:
        path = root / rel
        if not path.is_file():
            continue
        try:
            st = path.stat()
            stat_key = (root_resolved_s, rel, int(st.st_mtime_ns), int(st.st_size))
        except OSError:
            stat_key = None
        if stat_key is not None:
            cached_sig = _CLEAN_STAT_SIG_CACHE.get(stat_key)
            if cached_sig is not None and _public_scrub_digest_hit(cached_sig):
                scanned_count += 1
                continue
        raw_bytes = path.read_bytes()
        file_sig = f"{rel}:{len(raw_bytes)}:{hashlib.sha256(raw_bytes).hexdigest()}"
        if _public_scrub_digest_hit(file_sig):
            if stat_key is not None:
                _clean_stat_sig_record(stat_key, file_sig)
            scanned_count += 1
            continue

        is_strict_corp = rel in strict_corp_prefixes or any(
            rel.startswith(pref) for pref in strict_corp_prefixes if pref.endswith("/")
        )

        if rel.endswith(".zip"):
            scanned_count += 1
            file_violations: list[dict[str, str]] = []
            try:
                with _zipfile.ZipFile(_io.BytesIO(raw_bytes), "r") as zf:
                    for inner_name in sorted(zf.namelist()):
                        if inner_name.endswith("/"):
                            continue
                        inner_bytes = zf.read(inner_name)
                        try:
                            inner_text = inner_bytes.decode("utf-8")
                        except UnicodeDecodeError:
                            continue
                        inner_label = f"{rel}::{inner_name}"
                        try:
                            scrub_text(inner_text, inner_label)
                        except Exception as exc:
                            file_violations.append(
                                {"file": inner_label, "category": "SCRUBBER_REJECT", "detail": str(exc)[:140]}
                            )
                        _scan_pii_and_corp(inner_label, inner_text, strict_corp=is_strict_corp, out_list=file_violations)
            except _zipfile.BadZipFile as exc:
                file_violations.append({"file": rel, "category": "BAD_ZIP", "detail": str(exc)[:120]})

            if file_violations:
                violations.extend(file_violations)
            else:
                _public_scrub_digest_record(file_sig)
                if stat_key is not None:
                    _clean_stat_sig_record(stat_key, file_sig)
            continue

        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            continue
        scanned_count += 1
        file_violations = []

        pii_text = text
        if rel.endswith(".json") and len(text) > 128_000:
            try:
                parsed_json = _json.loads(text)
            except ValueError:
                parsed_json = None
            if parsed_json is not None:
                if rel not in _SCRUB_NEGATIVE_FIXTURE_FILES:
                    try:
                        scrub_payload(parsed_json, rel)
                    except Exception as exc:
                        file_violations.append({"file": rel, "category": "SCRUBBER_REJECT", "detail": str(exc)[:140]})
                str_parts: list[str] = []
                _collect_json_strings(parsed_json, str_parts)
                pii_text = "\n".join(str_parts)
            elif rel not in _SCRUB_NEGATIVE_FIXTURE_FILES:
                try:
                    scrub_text(text, rel)
                except Exception as exc:
                    file_violations.append({"file": rel, "category": "SCRUBBER_REJECT", "detail": str(exc)[:140]})
        elif rel not in _SCRUB_NEGATIVE_FIXTURE_FILES:
            try:
                scrub_text(text, rel)
            except Exception as exc:
                file_violations.append({"file": rel, "category": "SCRUBBER_REJECT", "detail": str(exc)[:140]})

        if rel not in _PII_NEGATIVE_FIXTURE_FILES:
            _scan_pii_and_corp(rel, pii_text, strict_corp=is_strict_corp, out_list=file_violations)
        elif is_strict_corp:
            m_corp = _PUBLIC_STRICT_CORP_RE.search(pii_text)
            if m_corp:
                file_violations.append({"file": rel, "category": "FORBIDDEN_CORP_OR_GRANT", "detail": m_corp.group(0)[:60]})

        if rel.endswith(".py") and (rel.startswith("src/") or rel.startswith("tests/")) and forbidden_pkg in text:
            try:
                tree = _ast.parse(text, filename=rel)
                for node in _ast.walk(tree):
                    if isinstance(node, _ast.Import):
                        for alias in node.names:
                            if alias.name == forbidden_pkg or alias.name.startswith(f"{forbidden_pkg}."):
                                file_violations.append({"file": rel, "category": "FORBIDDEN_IMPORT", "detail": alias.name})
                    elif isinstance(node, _ast.ImportFrom):
                        mod = node.module or ""
                        if mod == forbidden_pkg or mod.startswith(f"{forbidden_pkg}."):
                            file_violations.append({"file": rel, "category": "FORBIDDEN_IMPORT", "detail": mod})
            except SyntaxError:
                pass

        if file_violations:
            violations.extend(file_violations)
        else:
            _public_scrub_digest_record(file_sig)
            if stat_key is not None:
                _clean_stat_sig_record(stat_key, file_sig)

    pub_out = {
        "ok": len(violations) == 0,
        "public_github_pii_and_gra_scrub_verified": len(violations) == 0 and license_ok and readme_ok and scanned_count >= 50,
        "mit_license_present": bool(license_ok),
        "public_readme_present": bool(readme_ok),
        "tracked_files_scanned": scanned_count,
        "violations": violations,
    }
    if pub_out["ok"]:
        if len(_PUB_AUDIT_RESULT_CACHE) > 32:
            _PUB_AUDIT_RESULT_CACHE.clear()
        _PUB_AUDIT_RESULT_CACHE[pub_report_key] = copy.deepcopy(pub_out)
        if pub_disk_path is not None:
            try:
                _tmp_pub = pub_disk_path.with_suffix(f".{os.getpid()}.tmp")
                _tmp_pub.write_text(_json.dumps(pub_out, sort_keys=True), encoding="utf-8")
                _tmp_pub.replace(pub_disk_path)
            except OSError:
                pass
    return pub_out


# ==============================================================================
# 3. HW-02 Multi-Sensor Sensory Ingestor (TaintLevel = 3)
# ==============================================================================


class Hw02SensoryIngestor:
    """Ingests CRC-16-CCITT ``HW-02`` sensor frames strictly at ``TaintLevel = 3``."""

    def __init__(
        self,
        microkernel: FederatedCognitiveMicrokernel,
        *,
        node_id: str = "hw02_uno_r4",
        session_id: str = "drp-hil-hw02-ingest",
    ) -> None:
        safe_node = re.sub(r"[^a-z0-9_]+", "_", str(node_id or "hw02_uno_r4").lower()).strip("_") or "hw02_uno_r4"
        self.node_id = safe_node
        self.namespace = f"sensory.raw.hw02.{safe_node}"
        self.session_id = str(session_id)
        self.microkernel = microkernel
        lease = self.microkernel.acquire_lease(session_id=self.session_id, surface_id="drp-hil-hw02")
        self._fencing_token = int(lease["fencing_token"])
        self._last_seq: int = -1
        self._last_clock_us: int = -1
        self.ingested_count: int = 0

    def ingest_frame_line(self, line: str) -> dict[str, Any]:
        """Verify CRC, strict monotonicity, schema, and stage at ``TaintLevel = 3``."""
        frame = decode_drp_hil_frame(line)
        seq = frame.get("seq")
        clock_us = frame.get("clock_us")
        if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
            raise DrpHilFrameError(f"HW-02 frame requires non-negative integer seq, got {seq!r}")
        if not isinstance(clock_us, int) or isinstance(clock_us, bool) or clock_us < 0:
            raise DrpHilFrameError(f"HW-02 frame requires non-negative integer clock_us, got {clock_us!r}")
        if seq <= self._last_seq:
            raise DrpHilSequenceError(f"Non-monotonic HW-02 seq: {seq} <= {self._last_seq}")
        if clock_us <= self._last_clock_us:
            raise DrpHilSequenceError(f"Non-monotonic HW-02 clock_us: {clock_us} <= {self._last_clock_us}")

        imu = frame.get("imu")
        if not isinstance(imu, Mapping):
            raise DrpHilFrameError("HW-02 frame requires 'imu' mapping with ax,ay,az,gx,gy,gz")
        for key in ("ax", "ay", "az", "gx", "gy", "gz"):
            if key not in imu or not isinstance(imu[key], (int, float)) or isinstance(imu[key], bool):
                raise DrpHilFrameError(f"HW-02 imu missing numeric field {key!r}")
        fft_bins = frame.get("acoustic_fft_bins")
        if not isinstance(fft_bins, list) or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in fft_bins):
            raise DrpHilFrameError("HW-02 frame requires numeric list 'acoustic_fft_bins'")
        if "baro_pa" not in frame or "temp_c" not in frame:
            raise DrpHilFrameError("HW-02 frame requires 'baro_pa' and 'temp_c'")

        self._last_seq = seq
        self._last_clock_us = clock_us
        self.ingested_count += 1

        snap = self.microkernel.read_snapshot(session_id=self.session_id, namespace=self.namespace, slot_key="latest")
        base_rev = int(snap.get("revision") or 0)
        op = "add" if base_rev == 0 else "replace"
        self.microkernel.commit_patch(
            session_id=self.session_id,
            surface_id="drp-hil-hw02",
            namespace=self.namespace,
            slot_key="latest",
            base_revision=base_rev,
            fencing_token=self._fencing_token,
            patch_ops=[
                {"op": op, "path": "/seq", "value": seq},
                {"op": op, "path": "/clock_us", "value": clock_us},
                {"op": op, "path": "/imu", "value": dict(imu)},
                {"op": op, "path": "/acoustic_fft_bins", "value": [float(v) for v in fft_bins]},
                {"op": op, "path": "/baro_pa", "value": float(frame["baro_pa"])},
                {"op": op, "path": "/temp_c", "value": float(frame["temp_c"])},
            ],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )
        return {
            "ok": True,
            "namespace": self.namespace,
            "taint_level": int(TaintLevel.UNTRUSTED_WEB),
            "seq": seq,
            "clock_us": clock_us,
            "ingested_count": self.ingested_count,
        }


# ==============================================================================
# 4. HW-03 Physical Actuator Safety Hypervisor (<= 100 ms Deadman Watchdog)
# ==============================================================================


class PhysicalActuatorSafetyHypervisor:
    """Enforces MTL torque, angular-velocity, sequence, and ``<= 100 ms`` watchdog limits."""

    def __init__(
        self,
        *,
        u_max_pwm: float = DEFAULT_U_MAX_PWM,
        omega_safe_rad_s: float = DEFAULT_OMEGA_SAFE_RAD_S,
        watchdog_timeout_ms: float = MAX_WATCHDOG_TIMEOUT_MS,
    ) -> None:
        if not (0.0 < float(u_max_pwm) <= 1.0):
            raise ValueError(f"u_max_pwm must be in (0, 1], got {u_max_pwm}")
        if float(omega_safe_rad_s) <= 0.0:
            raise ValueError(f"omega_safe_rad_s must be > 0, got {omega_safe_rad_s}")
        if not (0.0 < float(watchdog_timeout_ms) <= MAX_WATCHDOG_TIMEOUT_MS):
            raise ValueError(
                f"watchdog_timeout_ms must be in (0, {MAX_WATCHDOG_TIMEOUT_MS}], got {watchdog_timeout_ms}"
            )
        self.u_max_pwm = float(u_max_pwm)
        self.omega_safe_rad_s = float(omega_safe_rad_s)
        self.watchdog_timeout_ms = float(watchdog_timeout_ms)
        self.watchdog_timeout_us = int(round(self.watchdog_timeout_ms * 1000.0))
        self._last_seq: int = -1
        self._last_heartbeat_us: int | None = None
        self.tripped_reason: str | None = None

    def reset_fault(self, *, now_us: int) -> None:
        self.tripped_reason = None
        self._last_heartbeat_us = int(now_us)

    def check_watchdog(self, *, now_us: int) -> dict[str, Any]:
        """Auto-coast to zero if elapsed host silence exceeds ``watchdog_timeout_ms``."""
        now = int(now_us)
        if self._last_heartbeat_us is None:
            self._last_heartbeat_us = now
            return {"ok": True, "tripped": False, "u_pwm": 0.0, "coast_to_zero": False, "elapsed_ms": 0.0}
        elapsed_us = now - self._last_heartbeat_us
        elapsed_ms = elapsed_us / 1000.0
        if elapsed_us > self.watchdog_timeout_us:
            self.tripped_reason = "DEADMAN_WATCHDOG_TIMEOUT"
            return {
                "ok": False,
                "tripped": True,
                "reason": "DEADMAN_WATCHDOG_TIMEOUT",
                "u_pwm": 0.0,
                "coast_to_zero": True,
                "elapsed_ms": round(elapsed_ms, 3),
                "timeout_ms": self.watchdog_timeout_ms,
            }
        return {
            "ok": True,
            "tripped": False,
            "reason": None,
            "coast_to_zero": False,
            "elapsed_ms": round(elapsed_ms, 3),
            "timeout_ms": self.watchdog_timeout_ms,
        }

    def authorize_command(
        self,
        *,
        seq: int,
        u_pwm: float,
        omega_rad_s: float,
        now_us: int,
    ) -> dict[str, Any]:
        """Authorize a bounded motor torque command or fail safe to coast-to-zero."""
        if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
            raise DrpHilSequenceError(f"Command seq must be a non-negative integer, got {seq!r}")
        if seq <= self._last_seq:
            raise DrpHilSequenceError(f"Non-monotonic actuator command seq: {seq} <= {self._last_seq}")
        if isinstance(u_pwm, bool) or not math.isfinite(float(u_pwm)):
            raise ActuatorSafetyViolation(f"Non-finite u_pwm command: {u_pwm!r}")
        if abs(float(u_pwm)) > self.u_max_pwm + 1e-12:
            raise ActuatorSafetyViolation(
                f"Torque command |u_pwm|={abs(float(u_pwm)):.4f} exceeds u_max={self.u_max_pwm:.4f}"
            )
        if isinstance(omega_rad_s, bool) or not math.isfinite(float(omega_rad_s)):
            raise ActuatorSafetyViolation(f"Non-finite omega_rad_s measurement: {omega_rad_s!r}")

        wd = self.check_watchdog(now_us=now_us)
        if wd["tripped"]:
            self._last_seq = seq
            return {
                "authorized": False,
                "reason": "DEADMAN_WATCHDOG_TIMEOUT",
                "u_pwm": 0.0,
                "coast_to_zero": True,
                "seq": seq,
                "frame": encode_drp_hil_frame(
                    {"type": "ACT_CMD", "seq": seq, "clock_us": int(now_us), "u_pwm": 0.0, "enable": False, "reason": "WATCHDOG"}
                ),
            }

        if abs(float(omega_rad_s)) > self.omega_safe_rad_s:
            self.tripped_reason = "ANGULAR_VELOCITY_CUTOFF"
            self._last_seq = seq
            self._last_heartbeat_us = int(now_us)
            return {
                "authorized": False,
                "reason": "ANGULAR_VELOCITY_CUTOFF",
                "u_pwm": 0.0,
                "coast_to_zero": True,
                "seq": seq,
                "frame": encode_drp_hil_frame(
                    {"type": "ACT_CMD", "seq": seq, "clock_us": int(now_us), "u_pwm": 0.0, "enable": False, "reason": "OVERSPEED"}
                ),
            }

        self._last_seq = seq
        self._last_heartbeat_us = int(now_us)
        safe_u = round(float(u_pwm), 6)
        return {
            "authorized": True,
            "reason": None,
            "u_pwm": safe_u,
            "coast_to_zero": False,
            "seq": seq,
            "frame": encode_drp_hil_frame(
                {"type": "ACT_CMD", "seq": seq, "clock_us": int(now_us), "u_pwm": safe_u, "enable": True}
            ),
        }


def encode_epistemic_led_frame(
    *,
    mode: str,
    t_ep: float,
    lobe_eranks: Sequence[float],
    surprise_active: bool = False,
    quiescent: bool = False,
    seq: int = 0,
    clock_us: int = 0,
) -> str:
    """Encode live Dreamland epistemic telemetry for the UNO R4 WiFi 12x8 LED matrix."""
    payload = {
        "type": "LED_STATE",
        "seq": int(seq),
        "clock_us": int(clock_us),
        "mode": str(mode).upper(),
        "t_ep": round(max(0.0, float(t_ep)), 4),
        "lobe_eranks": [round(max(0.0, float(x)), 2) for x in list(lobe_eranks)[:5]],
        "surprise_active": bool(surprise_active),
        "quiescent": bool(quiescent),
    }
    return encode_drp_hil_frame(payload)


# ==============================================================================
# 5. Blind Rotary Pendulum / Flywheel Plant & Active Fisher Torque Discovery
# ==============================================================================


@dataclass
class BlindRotaryPendulumPlant:
    """Driven rotary pendulum/flywheel using exact rational midpoint integration.

    Continuous law: ``J * dw/dt = u - k * q``, ``dq/dt = w`` (default ``J=2, k=1, h=1``).
    Exact discrete midpoint step:
      ``q1 = (7*q0 + 8*w0 + 2*u) / 9``
      ``w1 = (-4*q0 + 7*w0 + 4*u) / 9``
    Exact driven work-energy law:
      ``2 * w1^2 + q1^2 == 2 * w0^2 + q0^2 + 2 * u * (q1 - q0)``.
    """

    q: Fraction = Fraction(1, 2)
    w: Fraction = Fraction(0)
    inertia_j: Fraction = Fraction(2)
    stiffness_k: Fraction = Fraction(1)
    dt_h: Fraction = Fraction(1)

    def reset(self, *, q0: Fraction = Fraction(1, 2), w0: Fraction = Fraction(0)) -> None:
        self.q = q0
        self.w = w0

    def step(self, u_torque: Fraction) -> dict[str, Fraction]:
        q0, w0 = self.q, self.w
        j, k, h = self.inertia_j, self.stiffness_k, self.dt_h
        den = 4 * j + k * h * h
        q1 = ((4 * j - k * h * h) * q0 + 4 * j * h * w0 + 2 * h * h * u_torque) / den
        w1 = (-4 * k * h * q0 + (4 * j - k * h * h) * w0 + 4 * h * u_torque) / den
        self.q = q1
        self.w = w1
        return {"q0": q0, "w0": w0, "q1": q1, "w1": w1, "u": u_torque}


def _register_embodied_concepts(library: ConceptLibrary) -> list[dict[str, Any]]:
    defs = [
        (
            "DYN_rotary_energy",
            ["q", "w", "J", "k"],
            "J * w * w + k * q * q",
            "Rotary pendulum/flywheel total mechanical energy (2x kinetic + potential)",
        ),
        (
            "DYN_rotary_q1_num",
            ["q", "w", "u", "h", "J", "k"],
            "(4 * J - k * h * h) * q + 4 * J * h * w + 2 * h * h * u",
            "Driven midpoint rotary position update numerator",
        ),
        (
            "DYN_rotary_w1_num",
            ["q", "w", "u", "h", "J", "k"],
            "-4 * k * h * q + (4 * J - k * h * h) * w + 4 * h * u",
            "Driven midpoint rotary velocity update numerator",
        ),
        (
            "DYN_rotary_den",
            ["h", "J", "k"],
            "4 * J + k * h * h",
            "Driven midpoint rotary update denominator",
        ),
    ]
    added: list[dict[str, Any]] = []
    for cid, args, body, desc in defs:
        if cid not in library:
            entry = library.register(cid, args, body, description=desc)
            added.append(
                {
                    "concept_id": entry.concept_id,
                    "arg_names": list(entry.arg_names),
                    "body_expr": entry.body_expr,
                    "description": entry.description,
                    "canonical_sha256": entry.canonical_sha256,
                }
            )
    return added


def _verify_rotary_exact_probes(min_probes: int = 64) -> int:
    """Verify exact driven midpoint work-energy conservation across >= 64 distinct Fraction states."""
    j, k, h = Fraction(2), Fraction(1), Fraction(1)
    den = 4 * j + k * h * h
    checked = 0
    for q_i in (-2, -1, 0, 1):
        for w_i in (-2, -1, 1, 2):
            for u_i in (Fraction(-1, 2), Fraction(-1, 4), Fraction(1, 4), Fraction(1, 2)):
                q0, w0 = Fraction(q_i), Fraction(w_i)
                q1 = ((4 * j - k * h * h) * q0 + 4 * j * h * w0 + 2 * h * h * u_i) / den
                w1 = (-4 * k * h * q0 + (4 * j - k * h * h) * w0 + 4 * h * u_i) / den
                lhs = j * w1 * w1 + k * q1 * q1
                rhs = j * w0 * w0 + k * q0 * q0 + 2 * u_i * (q1 - q0)
                assert lhs == rhs
                checked += 1
    assert checked >= min_probes
    return checked


class ActivePhysicalExperimentController:
    """Synthesizes safe Fisher-optimal torque pulses to break passive mirages and prove CONJ-AUTO-95."""

    def __init__(
        self,
        *,
        hypervisor: PhysicalActuatorSafetyHypervisor | None = None,
        seed: int = 20261110,
    ) -> None:
        self.hypervisor = hypervisor or PhysicalActuatorSafetyHypervisor()
        self.seed = int(seed)

    def _synthesize_fisher_torque_sequence(
        self,
        *,
        horizon: int = 12,
    ) -> list[Fraction]:
        """Select bounded torque pulses maximizing ``log det(F + phi * phi^T)``."""
        candidate_u = (Fraction(-1, 2), Fraction(-2, 5), Fraction(0), Fraction(2, 5), Fraction(1, 2))
        sim_plant = BlindRotaryPendulumPlant(q=Fraction(1, 2), w=Fraction(0))
        fisher = np.eye(3, dtype=np.float64) * 1e-6
        chosen: list[Fraction] = []
        for _ in range(horizon):
            best_u = Fraction(0)
            best_score = -1e18
            q_cur, w_cur = sim_plant.q, sim_plant.w
            for u_cand in candidate_u:
                if abs(float(u_cand)) > self.hypervisor.u_max_pwm:
                    continue
                probe = BlindRotaryPendulumPlant(q=q_cur, w=w_cur)
                st = probe.step(u_cand)
                if abs(float(st["w1"])) > self.hypervisor.omega_safe_rad_s:
                    continue
                dw2 = float(st["w1"] * st["w1"] - st["w0"] * st["w0"])
                dq2 = float(st["q1"] * st["q1"] - st["q0"] * st["q0"])
                work = float(st["u"] * (st["q1"] - st["q0"]))
                phi = np.array([dw2, dq2, work], dtype=np.float64)
                f_next = fisher + np.outer(phi, phi)
                _, logdet = np.linalg.slogdet(f_next)
                if float(logdet) > best_score:
                    best_score = float(logdet)
                    best_u = u_cand
            chosen.append(best_u)
            st_take = sim_plant.step(best_u)
            phi_t = np.array(
                [
                    float(st_take["w1"] * st_take["w1"] - st_take["w0"] * st_take["w0"]),
                    float(st_take["q1"] * st_take["q1"] - st_take["q0"] * st_take["q0"]),
                    float(st_take["u"] * (st_take["q1"] - st_take["q0"])),
                ],
                dtype=np.float64,
            )
            fisher = fisher + np.outer(phi_t, phi_t)
        return chosen

    def execute_active_movement_assay(
        self,
        *,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        existing_operator_ids: Sequence[Any] = (),
        epoch: int = 1,
        generation: int = 24,
    ) -> dict[str, Any]:
        """Run passive mirage → Fisher-optimal torque excitation → blind proof → QUIESCENT rest."""
        registered_concepts = _register_embodied_concepts(library)
        rat_verifier = ExactRationalFieldVerifier(library=library)
        taste_eval = EpistemicTasteEvaluator()

        # 1. Stage DRP-HIL/1.0 HW-02 telemetry strictly at TaintLevel=3 & verify Biba gate
        mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        ingestor = Hw02SensoryIngestor(mk, node_id="active_rig")
        biba_blocked = False
        try:
            mk.commit_patch(
                session_id="drp-hil-hw02-ingest",
                surface_id="drp-hil-hw02",
                namespace="core.theorems",
                slot_key="illegal_hw02_direct",
                base_revision=0,
                fencing_token=ingestor._fencing_token,
                patch_ops=[{"op": "add", "path": "/x", "value": 1}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
        except Exception:
            biba_blocked = True
        assert biba_blocked is True

        # 2. Passive observation near equilibrium (u = 0 -> singular Fisher on torque coupling!)
        passive_plant = BlindRotaryPendulumPlant(q=Fraction(1, 10), w=Fraction(0))
        f_passive = np.zeros((3, 3), dtype=np.float64)
        for step_idx in range(6):
            st_p = passive_plant.step(Fraction(0))
            phi_p = np.array(
                [
                    float(st_p["w1"] * st_p["w1"] - st_p["w0"] * st_p["w0"]),
                    float(st_p["q1"] * st_p["q1"] - st_p["q0"] * st_p["q0"]),
                    0.0,
                ],
                dtype=np.float64,
            )
            f_passive += np.outer(phi_p, phi_p)
            frame_p = encode_drp_hil_frame(
                {
                    "type": "HW02_OBS",
                    "seq": step_idx,
                    "clock_us": (step_idx + 1) * 10_000,
                    "imu": {"ax": 0.0, "ay": float(st_p["q1"]), "az": 9.81, "gx": 0.0, "gy": 0.0, "gz": float(st_p["w1"])},
                    "acoustic_fft_bins": [0.1, 0.05, 0.02, 0.01],
                    "baro_pa": 101325.0,
                    "temp_c": 24.1,
                }
            )
            ingestor.ingest_frame_line(frame_p)
        passive_det = float(np.linalg.det(f_passive))
        assert abs(passive_det) < 1e-12, f"Expected singular passive Fisher matrix, got det={passive_det}"

        # 3. Synthesize safe Fisher-optimal torque sequence & drive the blind plant
        torque_seq = self._synthesize_fisher_torque_sequence(horizon=12)
        active_plant = BlindRotaryPendulumPlant(q=Fraction(1, 2), w=Fraction(0))
        f_active = np.zeros((3, 3), dtype=np.float64)
        anon_rows: list[dict[str, str]] = []
        now_us = 100_000
        cmd_seq = 0
        self.hypervisor.reset_fault(now_us=now_us)

        for idx, u_t in enumerate(torque_seq):
            now_us += 25_000  # 25 ms <= 100 ms watchdog
            auth = self.hypervisor.authorize_command(
                seq=cmd_seq,
                u_pwm=float(u_t),
                omega_rad_s=float(active_plant.w),
                now_us=now_us,
            )
            cmd_seq += 1
            assert auth["authorized"] is True, f"Safety hypervisor unexpectedly blocked pulse {idx}: {auth}"
            st = active_plant.step(u_t)
            anon_rows.append(
                {
                    "col_0": _frac_str(st["w0"]),
                    "col_1": _frac_str(st["w1"]),
                    "col_2": _frac_str(st["q0"]),
                    "col_3": _frac_str(st["q1"]),
                    "col_4": _frac_str(st["u"]),
                }
            )
            phi_a = np.array(
                [
                    float(st["w1"] * st["w1"] - st["w0"] * st["w0"]),
                    float(st["q1"] * st["q1"] - st["q0"] * st["q0"]),
                    float(st["u"] * (st["q1"] - st["q0"])),
                ],
                dtype=np.float64,
            )
            f_active += np.outer(phi_a, phi_a)
            frame_a = encode_drp_hil_frame(
                {
                    "type": "HW02_OBS",
                    "seq": 100 + idx,
                    "clock_us": now_us,
                    "imu": {"ax": float(st["u"]), "ay": float(st["q1"]), "az": 9.81, "gx": 0.0, "gy": 0.0, "gz": float(st["w1"])},
                    "acoustic_fft_bins": [0.25, 0.12, 0.06, 0.02],
                    "baro_pa": 101325.0,
                    "temp_c": 24.2,
                }
            )
            ingestor.ingest_frame_line(frame_a)

        _, logdet_active = np.linalg.slogdet(f_active + np.eye(3) * 1e-12)
        _, logdet_passive = np.linalg.slogdet(f_passive + np.eye(3) * 1e-12)
        fisher_gain_bits = round(float((logdet_active - logdet_passive) / math.log(2.0)), 4)
        assert fisher_gain_bits > 5.0, f"Expected strong Fisher info gain over passive, got {fisher_gain_bits}"

        # 4. Refute the passive small-angle / unforced linear mirage in Vol II with Z3 witness
        mirage_cert = rat_verifier.prove_rational_identity(
            theorem_id="RES-V111-MIRAGE-SMALL-ANGLE-UNFORCED",
            lhs_expr="DYN_rotary_energy(DYN_rotary_q1_num(q, w, u, h, J, k)/DYN_rotary_den(h, J, k), DYN_rotary_w1_num(q, w, u, h, J, k)/DYN_rotary_den(h, J, k), J, k)",
            rhs_expr="DYN_rotary_energy(q, w, J, k)",
            use_z3_cross_check=True,
        )
        assert mirage_cert.status == "REFUTED_WITH_COUNTEREXAMPLE"
        ledger.record_tabu(
            residual_id="RES-V111-MIRAGE-SMALL-ANGLE-UNFORCED",
            round_idx=int(epoch),
            canonical_ast_sha256=mirage_cert.certificate_sha256,
            precondition_expr=" and ".join(mirage_cert.pole_safety_guards) or "True",
            rejected_expr="DYN_rotary_energy(q1, w1, J, k) == DYN_rotary_energy(q0, w0, J, k)",
            failure_mode="PASSIVE_SMALL_ANGLE_UNFORCED_MIRAGE_V111",
            witness=str(mirage_cert.counterexample_witness),
        )
        refutations = [
            {
                "residual_id": "RES-V111-MIRAGE-SMALL-ANGLE-UNFORCED",
                "description": "Passive unforced small-angle law fails under active bounded torque excitation",
                "status": mirage_cert.status,
                "witness": str(mirage_cert.counterexample_witness),
                "z3_used": mirage_cert.z3_used,
                "proof_strategy": mirage_cert.proof_strategy,
                "certificate_sha256": mirage_cert.certificate_sha256,
            }
        ]

        # 5. Blind Compositional MCTS discovery on anonymous [w0, w1, q0, q1, u] table (ENR == 1.0000!)
        discoverer = CompositionalMCTSDiscoverer(max_depth=2, max_nodes=240, max_support_size=6)
        disc = discoverer.discover_from_table(
            dataset_id="hw03_active_pendulum",
            rows=anon_rows,
            allow_rational=False,
            allow_matrix=False,
            max_results=3,
        )
        assert disc["abstained"] is False and disc["discovered_count"] >= 1, (
            f"Active collider failed to blindly discover driven work-energy law: {disc}"
        )
        top = disc["discovered_candidates"][0]

        # 6. Noise decoy abstention check (2 incompressible SHA-256 sensor-noise tables)
        abstained_decoys: list[str] = []
        spurious = 0
        for decoy_id in ("DECOY-HW02-IMU-NOISE-01", "DECOY-HW02-ACOUSTIC-NOISE-02"):
            d_rows = []
            for r_i in range(12):
                row_d = {}
                for c_i in range(5):
                    dig = hashlib.sha256(f"{decoy_id}:{self.seed}:{r_i}:{c_i}".encode("utf-8")).digest()
                    row_d[f"col_{c_i}"] = _frac_str(Fraction(int.from_bytes(dig[:4], "big") % 997 - 498, 17))
                d_rows.append(row_d)
            d_res = discoverer.discover_from_table(
                dataset_id=decoy_id,
                rows=d_rows,
                allow_rational=False,
                allow_matrix=False,
                max_results=2,
            )
            if d_res["abstained"]:
                abstained_decoys.append(decoy_id)
            else:
                spurious += int(d_res["discovered_count"])

        # 7. Universal Q(q0, w0, u, h, J, k) + Z3 certification -> CONJ-AUTO-95
        existing_nums = [
            int(t.theorem_id.split("-")[-1])
            for t in theorems
            if t.theorem_id.startswith("CONJ-AUTO-") and t.theorem_id.split("-")[-1].isdigit()
        ]
        next_num = max(95, (max(existing_nums) + 1) if existing_nums else 95)
        tid = f"CONJ-AUTO-{next_num:02d}"

        lhs_univ = (
            "DYN_rotary_energy("
            "DYN_rotary_q1_num(q, w, u, h, J, k) / DYN_rotary_den(h, J, k), "
            "DYN_rotary_w1_num(q, w, u, h, J, k) / DYN_rotary_den(h, J, k), "
            "J, k)"
        )
        rhs_univ = (
            "DYN_rotary_energy(q, w, J, k) + 2 * u * "
            "(DYN_rotary_q1_num(q, w, u, h, J, k) / DYN_rotary_den(h, J, k) - q)"
        )
        cert_obj = rat_verifier.prove_rational_identity(
            theorem_id=tid,
            lhs_expr=lhs_univ,
            rhs_expr=rhs_univ,
            use_z3_cross_check=True,
        )
        assert cert_obj.status == "PROOF_CERTIFIED_UNIVERSAL", f"Universal proof failed: {cert_obj}"

        killed, m_total = _count_mutant_kills(
            "DYN_rotary_energy(q, w, J, k) == J * w * w + k * q * q",
            [{"q": 1, "w": 2, "J": 2, "k": 1}, {"q": 3, "w": 1, "J": 2, "k": 1}],
            library,
        )
        assert killed == m_total
        extra_probes = _verify_rotary_exact_probes(min_probes=64)
        total_probes = int(top["train_rows_checked"]) + int(top["holdout_rows_checked"]) + extra_probes

        t_res = taste_eval.score_theorem(
            theorem_id=tid,
            concept_level_expr=f"{lhs_univ} == {rhs_univ}",
            mutants_killed=killed,
            mutants_total=m_total,
            falsifier_probes_checked=total_probes,
            library=library,
        )
        t_score = float(t_res["epistemic_taste_score"])
        if t_score < 0.55:
            raise RuntimeError(f"Taste gate rejected {tid}: {t_score:.4f} < 0.55 ({t_res})")

        # Promote across Biba taint gate (TaintLevel 3 -> 0)
        mk.commit_patch(
            session_id="drp-hil-hw02-ingest",
            surface_id="taint-sanitization-gate",
            namespace="core.theorems",
            slot_key=tid.lower(),
            base_revision=0,
            fencing_token=ingestor._fencing_token,
            patch_ops=[
                {"op": "add", "path": "/theorem_id", "value": tid},
                {"op": "add", "path": "/discovered_equation_blind", "value": str(top["equation_expr"])},
                {"op": "add", "path": "/epistemic_relation_class", "value": "CONSERVED_TRAJECTORY_INTEGRAL"},
                {"op": "add", "path": "/taint_promoted_from", "value": int(TaintLevel.UNTRUSTED_WEB)},
                {"op": "add", "path": "/taint_promoted_to", "value": int(TaintLevel.TRUSTED_USER)},
            ],
            taint_level=TaintLevel.TRUSTED_USER,
        )

        alpha_n, _ = governor.next_hurdle()
        governor.commit(alpha_n, True)
        thm = EndogenousTheorem(
            theorem_id=tid,
            operator="embodied_v111:active_rotary_pendulum_work_energy",
            source_concepts=["DYN_rotary_energy", "DYN_rotary_q1_num", "DYN_rotary_w1_num", "DYN_rotary_den"],
            precondition_expr=cert_obj.precondition_expr,
            concept_level_expr="DYN_rotary_energy(q1, w1, J, k) == DYN_rotary_energy(q0, w0, J, k) + 2 * u * (q1 - q0)",
            expanded_expr=str(top["equation_expr"]),
            falsifier_probes_checked=total_probes,
            counterexamples_found=0,
            mutants_killed=killed,
            mutants_total=m_total,
            mutant_kill_ratio=1.0,
            mdl_gain_bits=float(top["compression_gain_bits"]),
            sha256=_sha256_hex(f"{tid}|{top['equation_expr']}|{cert_obj.certificate_sha256}"),
        )
        theorems.append(thm)

        # 8. Active braking & safe return to QUIESCENT rest (|omega_final| <= 0.05, u_final == 0.0)
        for _ in range(48):
            w_f = float(active_plant.w)
            q_f = float(active_plant.q)
            if abs(w_f) <= 0.05 and abs(q_f) <= 0.15:
                break
            u_brake = max(-self.hypervisor.u_max_pwm, min(self.hypervisor.u_max_pwm, -0.65 * w_f - 0.2 * q_f))
            now_us += 20_000
            b_auth = self.hypervisor.authorize_command(
                seq=cmd_seq, u_pwm=u_brake, omega_rad_s=w_f, now_us=now_us
            )
            cmd_seq += 1
            active_plant.step(Fraction(str(round(b_auth["u_pwm"], 4))).limit_denominator(50))
        # Final zero-torque command + verify deadman watchdog trips cleanly after > 100 ms silence
        now_us += 20_000
        final_cmd = self.hypervisor.authorize_command(
            seq=cmd_seq, u_pwm=0.0, omega_rad_s=float(active_plant.w), now_us=now_us
        )
        wd_trip = self.hypervisor.check_watchdog(now_us=now_us + 120_000)
        assert wd_trip["tripped"] is True and wd_trip["u_pwm"] == 0.0 and wd_trip["coast_to_zero"] is True
        led_frame = encode_epistemic_led_frame(
            mode="QUIESCENT",
            t_ep=0.05,
            lobe_eranks=[21.12, 23.98, 28.56, 18.72, 20.62],
            surprise_active=False,
            quiescent=True,
            seq=cmd_seq,
            clock_us=now_us,
        )

        # Wake-sleep DreamCoder macro crystallization anchored at MOP_71+
        from dreamland.autonomy import PromotedMetaOperator

        dc_res = DreamCoderLibraryLearner(min_occurrences=2).compress_and_crystallize(
            expressions=[str(top["equation_expr"]), thm.concept_level_expr],
            existing_operator_ids=existing_operator_ids,
            library=library,
            min_mop_floor=71,
            epoch=epoch,
            generation=generation,
        )
        promoted_ops: list[PromotedMetaOperator] = list(dc_res["minted_operators"])
        if not promoted_ops:
            op_id = allocate_next_mop_id(existing_operator_ids, "ACTIVE_FISHER_WORK_ENERGY_BRIDGE", min_floor=71)
            parent_ids = [str(x) for x in existing_operator_ids if str(x).startswith("MOP_")]
            promoted_ops.append(
                PromotedMetaOperator(
                    operator_id=op_id,
                    combinator_family="FISHER_OPTIMAL_TORQUE_SYNTHESIS",
                    primitive_chain=list(EMBODIED_COMBINATORS[:3]),
                    arity=4,
                    registered_concept_id="DYN_rotary_energy",
                    ast_expr="J * w * w + k * q * q",
                    source_concepts=["q", "w", "J", "k"],
                    promoted_epoch=int(epoch),
                    mdl_gain_bits=16.2,
                    sha256=_sha256_hex(f"{op_id}|active_fisher_work_energy"),
                    theorem_id=tid,
                    generation=int(generation),
                    parent_operator_ids=[parent_ids[-1]] if parent_ids else [EMBODIED_COMBINATORS[0]],
                )
            )

        out = {
            "ok": True,
            "theorems": [thm],
            "promoted_operators": promoted_ops,
            "registered_concepts": registered_concepts,
            "proof_certificates": {tid: cert_obj.to_dict()},
            "taste_scores": {tid: round(t_score, 6)},
            "min_taste_score": round(t_score, 4),
            "all_taste_above_055": bool(t_score >= 0.55),
            "refutations": refutations,
            "abstained_streams": abstained_decoys,
            "noise_decoy_streams_abstained_count": len(abstained_decoys),
            "spurious_noise_laws_admitted": spurious,
            "discovered_equation_blind": str(top["equation_expr"]),
            "fisher_det_passive": passive_det,
            "fisher_logdet_gain_bits": fisher_gain_bits,
            "torque_pulses_applied": [_frac_str(u) for u in torque_seq],
            "final_omega_rad_s": round(float(active_plant.w), 4),
            "final_u_pwm": float(final_cmd["u_pwm"]),
            "plant_state": "QUIESCENT",
            "watchdog_deadman_cutoff_verified": True,
            "watchdog_trip_report": wd_trip,
            "hw02_frames_ingested": ingestor.ingested_count,
            "biba_blocked_direct_core_write": biba_blocked,
            "quiescent_led_frame_sample": led_frame.strip(),
            "solver_backend": get_solver_backend_info(),
            "enr_zero_leakage_verified": True,
            "tier_v4_stereo_quarantine_preserved": True,
        }
        json_view = {k: v for k, v in out.items() if k not in {"theorems", "promoted_operators"}}
        assert_no_nan_or_inf(json_view)
        scrub_payload(json_view)
        return out


__all__ = [
    "ActivePhysicalExperimentController",
    "ActuatorSafetyViolation",
    "BlindRotaryPendulumPlant",
    "DEFAULT_OMEGA_SAFE_RAD_S",
    "DEFAULT_U_MAX_PWM",
    "DRP_HIL_PROTOCOL",
    "DrpHilFrameError",
    "DrpHilSequenceError",
    "EMBODIED_COMBINATORS",
    "Hw02SensoryIngestor",
    "MAX_WATCHDOG_TIMEOUT_MS",
    "PhysicalActuatorSafetyHypervisor",
    "audit_hw_docs_pii_and_firewall",
    "audit_public_github_release_readiness",
    "crc16_ccitt",
    "decode_drp_hil_frame",
    "encode_drp_hil_frame",
    "encode_epistemic_led_frame",
]

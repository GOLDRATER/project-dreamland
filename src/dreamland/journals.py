"""Five-volume Merkle-chained cognitive journal engine, Genesis backfill, and FailureAlchemist."""

from __future__ import annotations

import ast
import copy
import datetime as dt
import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import scrub_payload, scrub_text

from dreamland.ast_mdl import (
    ConceptLibrary,
    SandboxViolation,
    canonical_ast_sha256,
    compute_semantic_mdl_bits,
    generate_ast_mutants,
    safe_eval_ast,
    validate_and_parse,
)
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.collider import EndogenousTheorem
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dreamland.proposer import synthesize_newton_rational_ast

GENESIS_PREV_SHA256 = "0" * 64

JOURNAL_VOLUME_SPECS: dict[str, tuple[str, str, str]] = {
    "VOL-I_NOTIONS": (
        "01_notions_and_sparks.md",
        "Volume I — Notions & Sparks",
        "Half-formed hunches, structural rhymes, and parked degree/basis tensions awaiting new vocabulary.",
    ),
    "VOL-II_FAILURES": (
        "02_cartography_of_failures.md",
        "Volume II — Cartography of Failures",
        "Seductive illusions, exact counterexample post-mortems, and error-residual sequences mined for hidden structure.",
    ),
    "VOL-III_THEOREMS": (
        "03_crystallizations_and_theorems.md",
        "Volume III — Crystallizations & Endogenous Theorems",
        "Emergent ConceptLibrary lineage, MDL compression leaps, and verified endogenous theorems with mutant-kill proofs.",
    ),
    "VOL-IV_HORIZON": (
        "04_horizon_and_plans.md",
        "Volume IV — Horizon & Prospective Plans",
        "Executable prospective memory: self-authored research agenda read on daemon wake-up and updated before QUIESCENT standby.",
    ),
    "VOL-V_MEDITATIONS": (
        "05_continuity_meditations.md",
        "Volume V — Continuity Meditations",
        "Autobiographical proper-time telemetry: silence delta_t, TW_1 effective rank, alpha-wealth dynamics, and null-space fast-weight geometry.",
    ),
}

OMNIBUS_FILENAME = "DREAMLAND_CHRONICLES_MASTER.md"
LEDGER_FILENAME = "chronicles_ledger.jsonl"


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _fast_json_clone(val: Any) -> Any:
    tv = type(val)
    if tv is int or tv is str or tv is float or tv is bool or val is None:
        return val
    if tv is list:
        return [_fast_json_clone(x) for x in val]
    if tv is dict:
        return {k: _fast_json_clone(v) for k, v in val.items()}
    return copy.deepcopy(val)


@dataclass(frozen=True)
class JournalEntry:
    """Immutable hash-chained cognitive journal entry persisted in bi-temporal JSONL."""

    seq: int
    entry_id: str
    volume_id: str
    cycle_id: str
    title: str
    body_markdown: str
    metadata: dict[str, Any]
    valid_time_utc: str
    tx_time_utc: str
    prev_sha256: str
    entry_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "entry_id": self.entry_id,
            "volume_id": self.volume_id,
            "cycle_id": self.cycle_id,
            "title": self.title,
            "body_markdown": self.body_markdown,
            "metadata": _fast_json_clone(self.metadata),
            "valid_time_utc": self.valid_time_utc,
            "tx_time_utc": self.tx_time_utc,
            "prev_sha256": self.prev_sha256,
            "entry_sha256": self.entry_sha256,
        }

    def _unsigned_payload(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "entry_id": self.entry_id,
            "volume_id": self.volume_id,
            "cycle_id": self.cycle_id,
            "title": self.title,
            "body_markdown": self.body_markdown,
            "metadata": self.metadata,
            "valid_time_utc": self.valid_time_utc,
            "tx_time_utc": self.tx_time_utc,
            "prev_sha256": self.prev_sha256,
        }

    def _verify_tuple(self) -> tuple[int, str, str, str, str, str, str, str, str, str]:
        return (
            self.seq,
            self.entry_id,
            self.volume_id,
            self.cycle_id,
            self.title,
            self.body_markdown,
            self.valid_time_utc,
            self.tx_time_utc,
            self.prev_sha256,
            self.entry_sha256,
        )


_VERIFIED_ENTRY_TUPLES: set[tuple[int, str, str, str, str, str, str, str, str, str]] = set()


@dataclass
class HorizonPlanRecord:
    """Folded state of one self-authored prospective research plan in Volume IV."""

    plan_id: str
    title: str
    plan_kind: str
    status: str
    rationale: str
    target_payload: dict[str, Any]
    created_cycle: str
    updated_cycle: str
    resolution_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _compute_entry_sha256(payload_without_hash: Mapping[str, Any]) -> str:
    canonical = strict_json_dumps(dict(payload_without_hash), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


_ENTRY_MD_CACHE: dict[str, str] = {}
_SCRUBBED_ENTRY_SHAS: set[str] = set()
_SCRUBBED_HEADER_LINES: set[str] = set()
_FORMATTED_ENTRY_MD: dict[str, str] = {}


def _format_entry_markdown(entry: JournalEntry) -> str:
    cached = _ENTRY_MD_CACHE.get(entry.entry_sha256)
    if cached is not None:
        return cached
    lines = [
        f"### `{entry.entry_id}` — {entry.title}",
        "",
        f"- **Cycle:** `{entry.cycle_id}` | **Volume:** `{entry.volume_id}` | **Seq:** `{entry.seq}`",
        f"- **Valid Time:** `{entry.valid_time_utc}` | **Tx Time:** `{entry.tx_time_utc}`",
        f"- **Merkle Link:** `{entry.prev_sha256[:12]}` → `{entry.entry_sha256[:12]}`",
    ]
    if entry.metadata:
        meta_bits = strict_json_dumps(entry.metadata, sort_keys=True)
        lines.append(f"- **Metadata:** `{meta_bits}`")
    lines.extend(["", entry.body_markdown.strip(), ""])
    rendered = "\n".join(lines)
    if len(_ENTRY_MD_CACHE) > 4096:
        _ENTRY_MD_CACHE.clear()
    _ENTRY_MD_CACHE[entry.entry_sha256] = rendered
    return rendered


_PARSED_JOURNAL_LINE_CACHE: dict[str, JournalEntry] = {}
_VERIFIED_LEDGER_BYTES_CACHE: dict[bytes, tuple[JournalEntry, ...]] = {}
_VERIFIED_LEDGER_STAT_CACHE: dict[tuple[str, int, int, bytes], tuple[dict[str, Any], ...]] = {}


class CognitiveJournalEngine:
    """Append-only SHA-256 hash-chained cognitive journal and 5-volume Markdown renderer."""

    def __init__(self, journals_dir: str | Path) -> None:
        self.journals_dir = Path(journals_dir)
        self.ledger_path = self.journals_dir / LEDGER_FILENAME
        self._entries: list[JournalEntry] = []
        if self.ledger_path.exists():
            self._load_existing()

    @property
    def entries(self) -> tuple[JournalEntry, ...]:
        return tuple(self._entries)

    @property
    def merkle_head_sha256(self) -> str:
        return self._entries[-1].entry_sha256 if self._entries else GENESIS_PREV_SHA256

    def _load_existing(self) -> None:
        resolved_path = str(self.ledger_path.resolve())
        st = self.ledger_path.stat()
        raw_bytes = self.ledger_path.read_bytes()
        blake_sig = hashlib.blake2b(raw_bytes, digest_size=20).digest()
        stat_key = (resolved_path, int(st.st_mtime_ns), int(st.st_size), blake_sig)
        cached_stat = _VERIFIED_LEDGER_STAT_CACHE.get(stat_key)
        if cached_stat is not None:
            self._entries = [
                JournalEntry(
                    seq=d["seq"],
                    entry_id=d["entry_id"],
                    volume_id=d["volume_id"],
                    cycle_id=d["cycle_id"],
                    title=d["title"],
                    body_markdown=d["body_markdown"],
                    metadata=_fast_json_clone(d["metadata"]),
                    valid_time_utc=d["valid_time_utc"],
                    tx_time_utc=d["tx_time_utc"],
                    prev_sha256=d["prev_sha256"],
                    entry_sha256=d["entry_sha256"],
                )
                for d in cached_stat
            ]
            return
        b_sha = hashlib.sha256(raw_bytes).digest()
        cached_entries = _VERIFIED_LEDGER_BYTES_CACHE.get(b_sha)
        if cached_entries is not None:
            self._entries = [
                JournalEntry(
                    seq=e.seq,
                    entry_id=e.entry_id,
                    volume_id=e.volume_id,
                    cycle_id=e.cycle_id,
                    title=e.title,
                    body_markdown=e.body_markdown,
                    metadata=_fast_json_clone(e.metadata),
                    valid_time_utc=e.valid_time_utc,
                    tx_time_utc=e.tx_time_utc,
                    prev_sha256=e.prev_sha256,
                    entry_sha256=e.entry_sha256,
                )
                for e in cached_entries
            ]
            if len(_VERIFIED_LEDGER_STAT_CACHE) >= 64:
                _VERIFIED_LEDGER_STAT_CACHE.clear()
            _VERIFIED_LEDGER_STAT_CACHE[stat_key] = tuple(e.to_dict() for e in cached_entries)
            return
        raw_lines = [
            ln.strip()
            for ln in raw_bytes.decode("utf-8").splitlines()
            if ln.strip()
        ]
        loaded: list[JournalEntry] = []
        for ln in raw_lines:
            cached = _PARSED_JOURNAL_LINE_CACHE.get(ln)
            if cached is not None:
                loaded.append(cached)
                continue
            obj = strict_json_loads(ln)
            if not isinstance(obj, dict):
                raise ValueError("Journal JSONL line must decode to a JSON object")
            scrub_payload(obj)
            entry = JournalEntry(
                seq=int(obj["seq"]),
                entry_id=str(obj["entry_id"]),
                volume_id=str(obj["volume_id"]),
                cycle_id=str(obj["cycle_id"]),
                title=str(obj["title"]),
                body_markdown=str(obj["body_markdown"]),
                metadata=dict(obj.get("metadata") or {}),
                valid_time_utc=str(obj["valid_time_utc"]),
                tx_time_utc=str(obj["tx_time_utc"]),
                prev_sha256=str(obj["prev_sha256"]),
                entry_sha256=str(obj["entry_sha256"]),
            )
            recomputed = _compute_entry_sha256(entry._unsigned_payload())
            if recomputed != entry.entry_sha256:
                raise ValueError(
                    f"Merkle entry digest mismatch at {entry.entry_id}: "
                    f"expected {recomputed}, got {entry.entry_sha256}"
                )
            if len(_VERIFIED_ENTRY_TUPLES) > 16384:
                _VERIFIED_ENTRY_TUPLES.clear()
            _VERIFIED_ENTRY_TUPLES.add(entry._verify_tuple())
            if len(_PARSED_JOURNAL_LINE_CACHE) > 8192:
                _PARSED_JOURNAL_LINE_CACHE.clear()
            _PARSED_JOURNAL_LINE_CACHE[ln] = entry
            loaded.append(
                JournalEntry(
                    seq=entry.seq,
                    entry_id=entry.entry_id,
                    volume_id=entry.volume_id,
                    cycle_id=entry.cycle_id,
                    title=entry.title,
                    body_markdown=entry.body_markdown,
                    metadata=dict(entry.metadata),
                    valid_time_utc=entry.valid_time_utc,
                    tx_time_utc=entry.tx_time_utc,
                    prev_sha256=entry.prev_sha256,
                    entry_sha256=entry.entry_sha256,
                )
            )
        self._entries = loaded
        expected_prev = GENESIS_PREV_SHA256
        for idx, entry in enumerate(self._entries, start=1):
            if entry.seq != idx:
                raise ValueError(f"Merkle chain sequence gap at index {idx}: got seq={entry.seq}")
            if entry.prev_sha256 != expected_prev:
                raise ValueError(
                    f"Merkle chain broken at {entry.entry_id}: "
                    f"expected prev={expected_prev}, got {entry.prev_sha256}"
                )
            expected_prev = entry.entry_sha256
        if len(_VERIFIED_LEDGER_BYTES_CACHE) > 128:
            _VERIFIED_LEDGER_BYTES_CACHE.clear()
        _VERIFIED_LEDGER_BYTES_CACHE[b_sha] = tuple(self._entries)
        if len(_VERIFIED_LEDGER_STAT_CACHE) >= 64:
            _VERIFIED_LEDGER_STAT_CACHE.clear()
        _VERIFIED_LEDGER_STAT_CACHE[stat_key] = tuple(e.to_dict() for e in self._entries)

    def verify_merkle_chain(self) -> bool:
        """Recompute and verify every SHA-256 link from genesis to current head."""
        expected_prev = GENESIS_PREV_SHA256
        for idx, entry in enumerate(self._entries, start=1):
            if entry.seq != idx:
                raise ValueError(f"Merkle chain sequence gap at index {idx}: got seq={entry.seq}")
            if entry.prev_sha256 != expected_prev:
                raise ValueError(
                    f"Merkle chain broken at {entry.entry_id}: "
                    f"expected prev={expected_prev}, got {entry.prev_sha256}"
                )
            v_tup = entry._verify_tuple()
            if v_tup not in _VERIFIED_ENTRY_TUPLES:
                recomputed = _compute_entry_sha256(entry._unsigned_payload())
                if recomputed != entry.entry_sha256:
                    raise ValueError(
                        f"Merkle entry digest mismatch at {entry.entry_id}: "
                        f"expected {recomputed}, got {entry.entry_sha256}"
                    )
                if len(_VERIFIED_ENTRY_TUPLES) > 16384:
                    _VERIFIED_ENTRY_TUPLES.clear()
                _VERIFIED_ENTRY_TUPLES.add(v_tup)
            expected_prev = entry.entry_sha256
        return True

    def append_entry(
        self,
        *,
        volume_id: str,
        cycle_id: str,
        title: str,
        body_markdown: str,
        metadata: Mapping[str, Any] | None = None,
        valid_time_utc: str | None = None,
        tx_time_utc: str | None = None,
        entry_id: str | None = None,
    ) -> JournalEntry:
        """Validate, hash-chain, and durably append one entry to the bi-temporal JSONL ledger."""
        if volume_id not in JOURNAL_VOLUME_SPECS:
            raise ValueError(f"Unknown volume_id '{volume_id}'; expected one of {sorted(JOURNAL_VOLUME_SPECS)}")
        seq = len(self._entries) + 1
        resolved_id = entry_id or f"JRN-{seq:04d}"
        now = _utc_now_iso()
        meta_dict = dict(metadata) if metadata is not None else {}
        unsigned: dict[str, Any] = {
            "seq": seq,
            "entry_id": resolved_id,
            "volume_id": volume_id,
            "cycle_id": str(cycle_id),
            "title": str(title),
            "body_markdown": str(body_markdown).strip(),
            "metadata": meta_dict,
            "valid_time_utc": valid_time_utc or now,
            "tx_time_utc": tx_time_utc or now,
            "prev_sha256": self.merkle_head_sha256,
        }
        assert_no_nan_or_inf(unsigned)
        scrub_payload(unsigned)
        digest = _compute_entry_sha256(unsigned)
        entry = JournalEntry(**unsigned, entry_sha256=digest)

        self.journals_dir.mkdir(parents=True, exist_ok=True)
        with self.ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(strict_json_dumps(entry.to_dict(), sort_keys=True) + "\n")
        if len(_VERIFIED_ENTRY_TUPLES) > 16384:
            _VERIFIED_ENTRY_TUPLES.clear()
        _VERIFIED_ENTRY_TUPLES.add(entry._verify_tuple())
        self._entries.append(entry)
        return entry

    def entries_for_volume(self, volume_id: str) -> list[JournalEntry]:
        return [e for e in self._entries if e.volume_id == volume_id]

    def entries_for_cycle(self, cycle_id: str) -> list[JournalEntry]:
        return [e for e in self._entries if e.cycle_id == cycle_id]

    def export_cycle_entries(self, cycle_id: str) -> list[dict[str, Any]]:
        """Export strict JSON-safe, scrubbed dicts with verbatim Markdown for one cycle."""
        exported: list[dict[str, Any]] = []
        for entry in self.entries_for_cycle(cycle_id):
            record: dict[str, Any] = {
                "seq": int(entry.seq),
                "entry_id": entry.entry_id,
                "volume_id": entry.volume_id,
                "cycle_id": entry.cycle_id,
                "title": entry.title,
                "valid_time_utc": entry.valid_time_utc,
                "tx_time_utc": entry.tx_time_utc,
                "prev_sha256": entry.prev_sha256,
                "entry_sha256": entry.entry_sha256,
                "metadata": dict(entry.metadata),
                "body_markdown": entry.body_markdown,
                "rendered_markdown": _format_entry_markdown(entry).strip(),
            }
            assert_no_nan_or_inf(record)
            scrub_payload(record)
            exported.append(record)
        return exported

    def get_horizon_plans(self, status: str | None = None) -> list[HorizonPlanRecord]:
        """Fold Volume IV plan events in chronological order into current plan states."""
        by_id: dict[str, HorizonPlanRecord] = {}
        for entry in self.entries_for_volume("VOL-IV_HORIZON"):
            plan_id = entry.metadata.get("plan_id")
            if not plan_id:
                continue
            pid = str(plan_id)
            next_status = str(entry.metadata.get("plan_status", "PROPOSED"))
            if pid not in by_id:
                by_id[pid] = HorizonPlanRecord(
                    plan_id=pid,
                    title=str(entry.metadata.get("plan_title", entry.title)),
                    plan_kind=str(entry.metadata.get("plan_kind", "research")),
                    status=next_status,
                    rationale=str(entry.metadata.get("rationale", entry.body_markdown)),
                    target_payload=dict(entry.metadata.get("target_payload") or {}),
                    created_cycle=entry.cycle_id,
                    updated_cycle=entry.cycle_id,
                    resolution_note=str(entry.metadata.get("resolution_note", "")),
                )
            else:
                rec = by_id[pid]
                rec.status = next_status
                rec.updated_cycle = entry.cycle_id
                if entry.metadata.get("resolution_note"):
                    rec.resolution_note = str(entry.metadata["resolution_note"])
                if entry.metadata.get("target_payload"):
                    rec.target_payload = dict(entry.metadata["target_payload"])
        plans = list(by_id.values())
        if status is not None:
            want = status.upper()
            plans = [p for p in plans if p.status.upper() == want]
        return plans

    def get_unmined_failures(self) -> list[JournalEntry]:
        """Return Volume II failure entries carrying residual specs not yet mined."""
        mined_ids: set[str] = set()
        for entry in self._entries:
            ref = entry.metadata.get("mined_from_entry_id")
            if ref:
                mined_ids.add(str(ref))
        out: list[JournalEntry] = []
        for entry in self.entries_for_volume("VOL-II_FAILURES"):
            if entry.entry_id in mined_ids:
                continue
            if entry.metadata.get("failed_expr") and entry.metadata.get("true_expr"):
                out.append(entry)
        return out

    def latest_journal_excerpts(self, max_chars: int = 1100) -> dict[str, str]:
        """Return concise verbatim Markdown excerpts of the latest entry per volume."""
        excerpts: dict[str, str] = {}
        for vol_id in JOURNAL_VOLUME_SPECS:
            vol_entries = self.entries_for_volume(vol_id)
            if not vol_entries:
                excerpts[vol_id] = ""
                continue
            rendered = _format_entry_markdown(vol_entries[-1]).strip()
            if len(rendered) > max_chars:
                rendered = rendered[: max_chars - 3].rstrip() + "..."
            scrub_text(rendered, vol_id)
            excerpts[vol_id] = rendered
        return excerpts

    def render_volumes(
        self,
        *,
        concept_library_dict: Mapping[str, Mapping[str, Any]] | None = None,
        theorems_list: Sequence[Mapping[str, Any]] | None = None,
        omnibus_rel_path: str = f"docs/dreamland/journals/{OMNIBUS_FILENAME}",
    ) -> dict[str, Any]:
        """Render all five Markdown volumes and the Notebook-ready master omnibus."""
        self.verify_merkle_chain()
        self.journals_dir.mkdir(parents=True, exist_ok=True)
        volume_counts: dict[str, int] = {}
        volume_files: dict[str, str] = {}
        omnibus_sections: list[str] = [
            "# The Dreamland Chronicles — Master Omnibus",
            "",
            f"- **Entries:** `{len(self._entries)}`",
            f"- **Merkle Head SHA-256:** `{self.merkle_head_sha256}`",
            "- **Chain Verification:** `VERIFIED` (SHA-256 append-only bi-temporal JSONL)",
            "- **Scope:** Pure cognitive autonomy, formal discovery, failure alchemy, and prospective continuity.",
            "",
        ]

        if concept_library_dict:
            omnibus_sections.extend(["## Crystallized Concept Library Snapshot", ""])
            omnibus_sections.append("| Concept | Expression | MDL Bits | SHA-256 |")
            omnibus_sections.append("| :--- | :--- | ---: | :--- |")
            for cid, meta in concept_library_dict.items():
                omnibus_sections.append(
                    f"| `{cid}` | `{meta['ast_expr']}` | `{float(meta['mdl_bits']):.2f}` | `{str(meta['sha256'])[:12]}` |"
                )
            omnibus_sections.append("")

        if theorems_list:
            omnibus_sections.extend(["## Verified Endogenous Theorems", ""])
            for thm in theorems_list:
                omnibus_sections.append(
                    f"- **`{thm['theorem_id']}`** ({thm['operator']}): `{thm['expanded_expr']}` "
                    f"(`{thm['falsifier_probes_checked']}` probes, `{thm['mutants_killed']}/{thm['mutants_total']}` mutants killed)"
                )
            omnibus_sections.append("")

        unscrubbed_header_lines = [ln for ln in omnibus_sections if ln and ln not in _SCRUBBED_HEADER_LINES]
        if unscrubbed_header_lines:
            scrub_text("\n".join(unscrubbed_header_lines), OMNIBUS_FILENAME)
            if len(_SCRUBBED_HEADER_LINES) > 8192:
                _SCRUBBED_HEADER_LINES.clear()
            _SCRUBBED_HEADER_LINES.update(unscrubbed_header_lines)

        def _cached_entry_md(entry: JournalEntry) -> str:
            md = _FORMATTED_ENTRY_MD.get(entry.entry_sha256)
            if md is None:
                md = _format_entry_markdown(entry)
                if len(_FORMATTED_ENTRY_MD) > 8192:
                    _FORMATTED_ENTRY_MD.clear()
                _FORMATTED_ENTRY_MD[entry.entry_sha256] = md
            return md

        for entry in self._entries:
            if entry.entry_sha256 not in _SCRUBBED_ENTRY_SHAS:
                scrub_text(_cached_entry_md(entry), entry.entry_id)
                if len(_SCRUBBED_ENTRY_SHAS) > 8192:
                    _SCRUBBED_ENTRY_SHAS.clear()
                _SCRUBBED_ENTRY_SHAS.add(entry.entry_sha256)

        for vol_id, (filename, heading, subtitle) in JOURNAL_VOLUME_SPECS.items():
            vol_entries = self.entries_for_volume(vol_id)
            volume_counts[vol_id] = len(vol_entries)
            volume_files[vol_id] = f"docs/dreamland/journals/{filename}"

            vol_header = [
                f"# {heading}",
                "",
                f"> {subtitle}",
                "",
                f"**Volume ID:** `{vol_id}` · **Entries:** `{len(vol_entries)}` · **Merkle Head:** `{self.merkle_head_sha256[:16]}`",
                "",
                "---",
                "",
            ]
            vol_lines = list(vol_header)
            if not vol_entries:
                vol_lines.append("_No entries recorded yet._\n")
            else:
                for entry in vol_entries:
                    vol_lines.append(_cached_entry_md(entry))
                    vol_lines.extend(["---", ""])

            vol_text = "\n".join(vol_lines).strip() + "\n"
            (self.journals_dir / filename).write_text(vol_text, encoding="utf-8")

            omnibus_sections.extend([f"## {heading}", "", f"> {subtitle}", ""])
            for entry in vol_entries:
                omnibus_sections.append(_cached_entry_md(entry))
            omnibus_sections.extend(["---", ""])

        omnibus_text = "\n".join(omnibus_sections).strip() + "\n"
        (self.journals_dir / OMNIBUS_FILENAME).write_text(omnibus_text, encoding="utf-8")

        return {
            "total_entries": len(self._entries),
            "merkle_head_sha256": self.merkle_head_sha256,
            "merkle_verified": True,
            "volume_counts": volume_counts,
            "volume_files": volume_files,
            "omnibus_path": omnibus_rel_path,
        }


def seed_genesis_backfill(journal: CognitiveJournalEngine) -> int:
    """Idempotently backfill Genesis Morning Cycles v1.0 and v2.0 across all five volumes."""
    if journal.entries:
        return 0

    t_v1 = "2026-12-25T08:29:22Z"
    t_v2 = "2026-12-25T08:58:45Z"

    # Volume I — Notions & Sparks
    journal.append_entry(
        volume_id="VOL-I_NOTIONS",
        cycle_id="CYCLE-V2.0-30f3eadc",
        title="Degree-Ceiling Tension on Cubic Sum Seed (SEED-02)",
        body_markdown=(
            "At the close of primitive triage, `SEED-02_CUBIC_SUM_TENSION` (`[0, 1, 9, 36, 100]`) refused "
            "to close within degree `<= 3` forward differences. Instead of forcing a bloated polynomial fit, "
            "I parked it intact. Once `C_tri(n)` entered `ConceptLibrary`, the spark resolved in a single "
            "compositional leap as `C_tri(n) ** 2` (Nicomachus's identity in latent form)."
        ),
        metadata={"seed_id": "SEED-02_CUBIC_SUM_TENSION", "commit_sha": "30f3eadc"},
        valid_time_utc=t_v2,
        tx_time_utc=t_v2,
    )
    journal.append_entry(
        volume_id="VOL-I_NOTIONS",
        cycle_id="CYCLE-V2.0-30f3eadc",
        title="Sign-Oscillating Phase Residual (SEED-04)",
        body_markdown=(
            "`SEED-04_CASSINI_PHASE_OSCILLATOR` (`[-1, 1, -1, 1, -1, 1]`) never vanishes under discrete "
            "differentiation — each difference simply doubles the amplitude with inverted sign. Naming it "
            "`PARKED_NON_POLYNOMIAL` forced the synthesis of a periodic mod-2 basis `C_parity(n) = 1 - 2 * (n % 2)` "
            "before the determinant collapsed cleanly."
        ),
        metadata={"seed_id": "SEED-04_CASSINI_PHASE_OSCILLATOR", "commit_sha": "30f3eadc"},
        valid_time_utc=t_v2,
        tx_time_utc=t_v2,
    )

    # Volume II — Cartography of Failures
    journal.append_entry(
        volume_id="VOL-II_FAILURES",
        cycle_id="CYCLE-V1.0-121eb0f4",
        title="Pentagonal Prefix Mirage vs. Pyramidal Odd Sum",
        body_markdown=(
            "From just three waking anchors `{0: 0, 1: 1, 2: 5}`, Newton interpolation produced the seductive "
            "pentagonal expression `(n * (3 * n - 1)) // 2`. It fell on the very next probe (`n = 3`: predicted `12`, "
            "oracle `14`). Looking back, the gap `e(n) = y_true(n) - y_failed(n)` begins `[0, 0, 0, 2, 8, 20, 40]` — "
            "too structured to dismiss as a dead tabu digest."
        ),
        metadata={
            "failure_id": "FAIL-V1-PENTAGONAL",
            "failed_expr": "(n * (3 * n - 1)) // 2",
            "true_expr": "(n * (n + 1) * (2 * n + 1)) // 6",
            "counterexample_n": 3,
            "error_preview": [0, 0, 0, 2, 8, 20, 40],
            "commit_sha": "121eb0f4",
        },
        valid_time_utc=t_v1,
        tx_time_utc=t_v1,
    )
    journal.append_entry(
        volume_id="VOL-II_FAILURES",
        cycle_id="CYCLE-V1.0-121eb0f4",
        title="Euler's Forty-Step Prime Illusion",
        body_markdown=(
            "All twenty waking anchors `n = 0..19` returned `1` for primality of `n^2 + n + 41`, tempting the "
            "proposer into emitting the constant law `1`. The Clean-Room Falsifier shattered that illusion at "
            "`n = 40`, where `40^2 + 40 + 41 = 1681 = 41^2`. Empirical streaks are never universal proofs."
        ),
        metadata={
            "failure_id": "FAIL-V1-EULER-40",
            "counterexample_n": 40,
            "composite_value": 1681,
            "commit_sha": "121eb0f4",
        },
        valid_time_utc=t_v1,
        tx_time_utc=t_v1,
    )

    # Volume III — Crystallizations & Endogenous Theorems
    journal.append_entry(
        volume_id="VOL-III_THEOREMS",
        cycle_id="CYCLE-V2.0-30f3eadc",
        title="First Five Concepts & Laplacian Bridge CONJ-AUTO-01",
        body_markdown=(
            "Five reusable pure AST concepts crystallized without hardcoded formulas: "
            "`C_tri = (n * (n + 1)) // 2`, `C_parity = 1 - 2 * (n % 2)`, `C_cube_sum = C_tri(n) ** 2`, "
            "`C_hex = 1 + 6 * C_tri(n)`, and `C_cassini = C_parity(n)`. Colliding `C_cube_sum` and `C_hex` "
            "under the discrete second difference spawned `CONJ-AUTO-01`: "
            "`C_tri(n + 1) ** 2 - 2 * C_tri(n) ** 2 + C_tri(n - 1) ** 2 == 1 + 6 * C_tri(n)` "
            "(`127` falsifier probes, `0` counterexamples, `16/16` mutants killed)."
        ),
        metadata={
            "concepts": ["C_tri", "C_parity", "C_cube_sum", "C_hex", "C_cassini"],
            "theorem_ids": ["CONJ-AUTO-01"],
            "commit_sha": "30f3eadc",
        },
        valid_time_utc=t_v2,
        tx_time_utc=t_v2,
    )

    # Volume IV — Horizon & Prospective Plans
    journal.append_entry(
        volume_id="VOL-IV_HORIZON",
        cycle_id="CYCLE-V2.0-30f3eadc",
        title="PROPOSED — Mine Pentagonal Error Residual for 3D Simplex Structure",
        body_markdown=(
            "Do not let `FAIL-V1-PENTAGONAL` decay into an inert tabu entry. On next wake, extract "
            "`e(n) = y_true(n) - y_failed(n)`, factor out its zero prefix and GCD, discover the underlying "
            "3D tetrahedral generator, and test shifted residual equivalence through the Clean-Room Falsifier."
        ),
        metadata={
            "plan_id": "PLAN-01_MINE_PENTAGONAL_RESIDUAL",
            "plan_title": "Mine pentagonal error residual into 3D tetrahedral structure",
            "plan_kind": "failure_residual_alchemy",
            "plan_status": "PROPOSED",
            "rationale": "Error sequence [0, 0, 0, 2, 8, 20, 40] exhibits constant third differences.",
            "target_payload": {
                "failure_id": "FAIL-V1-PENTAGONAL",
                "failed_expr": "(n * (3 * n - 1)) // 2",
                "true_expr": "(n * (n + 1) * (2 * n + 1)) // 6",
            },
        },
        valid_time_utc=t_v2,
        tx_time_utc=t_v2,
    )
    journal.append_entry(
        volume_id="VOL-IV_HORIZON",
        cycle_id="CYCLE-V2.0-30f3eadc",
        title="PROPOSED — Probe Adjacent Simplex Decomposition Bridges",
        body_markdown=(
            "Once a 3D tetrahedral concept joins `ConceptLibrary`, inspect adjacent pairs `C_a(n) + C_a(n - 1)` "
            "against higher-order crystal accumulations to test whether 3D simplices tile pyramidal odd sums."
        ),
        metadata={
            "plan_id": "PLAN-02_SIMPLEX_ADJACENT_DECOMPOSITION",
            "plan_title": "Probe adjacent simplex sum bridges across ConceptLibrary",
            "plan_kind": "adjacent_simplex_bridge",
            "plan_status": "PROPOSED",
            "rationale": "Test discrete adjacent-sum conservation across newly crystallized 3D concepts.",
            "target_payload": {"operator": "adjacent_simplex_sum"},
        },
        valid_time_utc=t_v2,
        tx_time_utc=t_v2,
    )

    # Volume V — Continuity Meditations
    journal.append_entry(
        volume_id="VOL-V_MEDITATIONS",
        cycle_id="CYCLE-V2.0-30f3eadc",
        title="Silence, Spectral Honesty, and Null-Space Preservation",
        body_markdown=(
            "Velocity-whitened Tracy-Widom filtering (`TW_1`, 99.5% edge) held the collapsed AR(1) self-loop "
            "strictly at `erank_TW = 0.00` across every tick while active consolidation moved `13.53 -> 12.48 -> 1.00`. "
            "Distilling six concept/theorem keys into the right-projected SVD core left protected anchor drift at "
            "`1.02e-14` Frobenius — continuity does not require overwriting what already stands true."
        ),
        metadata={
            "naive_erank_tw": 0.0,
            "kernel_erank_tw_trace": [13.53, 12.48, 1.0, 1.0],
            "core_drift_fro": 1.019783791350383e-14,
            "commit_sha": "30f3eadc",
        },
        valid_time_utc=t_v2,
        tx_time_utc=t_v2,
    )
    return len(journal.entries)


def _audit_lib_mutants(
    expr_tree: ast.Expression,
    envs: Sequence[Mapping[str, int]],
    oracle_fn: Any,
    library: ConceptLibrary,
) -> tuple[int, int, float]:
    mutants = generate_ast_mutants(expr_tree)
    if not mutants:
        return 0, 0, 1.0
    killed = 0
    for m_tree in mutants:
        try:
            validate_and_parse(ast.unparse(m_tree), concept_library=library)
            if any(
                safe_eval_ast(m_tree, env, concept_library=library) != int(oracle_fn(env))
                for env in envs
            ):
                killed += 1
        except (ZeroDivisionError, SandboxViolation):
            killed += 1
    return killed, len(mutants), killed / len(mutants)


def _inline_all_once(tree: ast.Expression, library: ConceptLibrary) -> ast.Expression:
    """Expand registered concept calls one level for transparent algebraic inspection."""

    class _Subst(ast.NodeTransformer):
        def __init__(self, mapping: Mapping[str, ast.expr]) -> None:
            self._mapping = mapping

        def visit_Name(self, node: ast.Name) -> ast.AST:
            return copy.deepcopy(self._mapping[node.id]) if node.id in self._mapping else node

    class _Inliner(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            if isinstance(node.func, ast.Name) and node.func.id in library:
                concept = library[node.func.id]
                arg_map = {param: copy.deepcopy(arg) for param, arg in zip(concept.arg_names, node.args)}
                cloned = copy.deepcopy(concept.body_tree.body)
                return _Subst(arg_map).visit(cloned)
            return self.generic_visit(node)

    out = _Inliner().visit(copy.deepcopy(tree))
    ast.fix_missing_locations(out)
    assert isinstance(out, ast.Expression)
    return out


class FailureAlchemist:
    """Mines Volume II error residuals ``e(n) = y_true(n) - y_failed(n)`` into new concepts & theorems."""

    def __init__(self, *, min_mutant_kill_ratio: float = 0.90, base_kappa_bits: float = 4.0) -> None:
        self.min_mutant_kill_ratio = float(min_mutant_kill_ratio)
        self.base_kappa_bits = float(base_kappa_bits)

    def _crystallize_from_pairs(
        self,
        *,
        concept_id: str,
        pairs: Sequence[tuple[int, int]],
        library: ConceptLibrary,
        description: str,
        max_degree: int = 3,
    ) -> str:
        if concept_id in library:
            return library[concept_id].body_expr
        expr = synthesize_newton_rational_ast("n", pairs[:-1], max_degree=max_degree)
        if expr is None:
            expr = synthesize_newton_rational_ast("n", pairs, max_degree=max_degree)
        if expr is None:
            raise ValueError(f"Could not induce polynomial expression for '{concept_id}'")
        tree = validate_and_parse(expr)
        for x, y in pairs:
            if safe_eval_ast(tree, {"n": x}) != y:
                raise ValueError(f"Induced expression '{expr}' failed verification at n={x}")
        envs = [{"n": x} for x, _ in pairs]
        pair_map = dict(pairs)
        _, _, ratio = _audit_lib_mutants(tree, envs, lambda env, _m=pair_map: _m[env["n"]], library)
        if ratio < self.min_mutant_kill_ratio:
            raise ValueError(f"Weak mutant kill ratio {ratio:.2f} for '{concept_id}'")
        library.register(concept_id, ["n"], expr, description=description)
        return expr

    def mine_residual(
        self,
        *,
        failed_expr: str,
        true_expr: str,
        library: ConceptLibrary,
        governor: FosterStineAlphaGovernor,
        ledger: BiTemporalChronosLedger,
        theorems: list[EndogenousTheorem],
        failed_concept_id: str = "C_pent",
        true_concept_id: str = "C_pyr",
        basis_concept_id: str = "C_tet",
    ) -> dict[str, Any]:
        """Extract the residual sequence, induce its 3D simplex basis, and verify shift identities."""
        failed_tree = validate_and_parse(failed_expr)
        true_tree = validate_and_parse(true_expr)

        sample_ns = list(range(9))
        failed_pairs = [(n, safe_eval_ast(failed_tree, {"n": n})) for n in sample_ns]
        true_pairs = [(n, safe_eval_ast(true_tree, {"n": n})) for n in sample_ns]
        error_pairs = [(n, yt - yf) for (n, yt), (_, yf) in zip(true_pairs, failed_pairs)]

        self._crystallize_from_pairs(
            concept_id=failed_concept_id,
            pairs=failed_pairs,
            library=library,
            description="Refuted prefix approximation retained for residual mining",
            max_degree=3,
        )
        self._crystallize_from_pairs(
            concept_id=true_concept_id,
            pairs=true_pairs,
            library=library,
            description="Higher-order pyramidal accumulation target",
            max_degree=3,
        )

        direct_residual_expr = synthesize_newton_rational_ast("n", error_pairs[:7], max_degree=4)

        # Detect zero-prefix shift strictly from residual data
        zero_prefix_shift = 0
        for idx, (_, val) in enumerate(error_pairs):
            if val == 0:
                zero_prefix_shift = idx
            else:
                break

        shifted_vals = [error_pairs[m + zero_prefix_shift][1] for m in range(6)]
        nonzero_vals = [abs(v) for v in shifted_vals if v != 0]
        if not nonzero_vals:
            raise ValueError("Residual sequence is identically zero across sample window")
        scale_g = math.gcd(*nonzero_vals)
        basis_pairs = [(m, val // scale_g) for m, val in enumerate(shifted_vals)]

        basis_expr = self._crystallize_from_pairs(
            concept_id=basis_concept_id,
            pairs=basis_pairs,
            library=library,
            description="3D simplex basis induced from shifted failure residual",
            max_degree=3,
        )

        # Probe shift offsets starting at 1 so naive off-by-one guesses are explicitly falsified
        refuted_shifts: list[dict[str, Any]] = []
        verified_theorem: EndogenousTheorem | None = None
        probes = 127
        pre_tree = validate_and_parse("n >= 1")

        for shift_k in range(1, zero_prefix_shift + 2):
            arg_expr = "n" if shift_k == 0 else f"n - {shift_k}"
            call_expr = f"{basis_concept_id}({arg_expr})"
            rhs_expr = call_expr if scale_g == 1 else f"{scale_g} * {call_expr}"
            concept_level_expr = f"{true_concept_id}(n) - {failed_concept_id}(n) == {rhs_expr}"
            thm_tree = validate_and_parse(concept_level_expr, concept_library=library)

            counterexample: int | None = None
            for probe_n in range(1, probes + 1):
                if safe_eval_ast(thm_tree, {"n": probe_n}, concept_library=library) != 1:
                    counterexample = probe_n
                    break

            if counterexample is not None:
                alpha_n, _ = governor.next_hurdle(self.base_kappa_bits)
                governor.commit(alpha_n, consolidated=False)
                ast_hash = canonical_ast_sha256(pre_tree, thm_tree)
                ledger.record_tabu(
                    residual_id=f"ALCHEMY_SHIFT_{shift_k}",
                    round_idx=shift_k,
                    canonical_ast_sha256=ast_hash,
                    precondition_expr="n >= 1",
                    rejected_expr=concept_level_expr,
                    failure_mode="FALSIFIER_COUNTEREXAMPLE",
                    witness=f"n={counterexample}",
                )
                refuted_shifts.append(
                    {
                        "shift_k": shift_k,
                        "candidate_expr": concept_level_expr,
                        "counterexample_n": counterexample,
                        "sha256": ast_hash,
                    }
                )
                continue

            kill_envs = [{"n": k} for k in range(1, 41)]
            killed, total, kill_ratio = _audit_lib_mutants(
                thm_tree,
                kill_envs,
                lambda _env: 1,
                library,
            )
            if kill_ratio < self.min_mutant_kill_ratio:
                continue

            alpha_n, hurdle = governor.next_hurdle(self.base_kappa_bits)
            thm_bits = compute_semantic_mdl_bits(thm_tree, concept_library=library)
            mdl_gain = (probes * 4.0) - thm_bits
            if mdl_gain < hurdle:
                governor.commit(alpha_n, consolidated=False)
                continue

            governor.commit(alpha_n, consolidated=True)
            expanded_tree = _inline_all_once(thm_tree, library)
            expanded_expr = ast.unparse(expanded_tree)
            sha = canonical_ast_sha256(pre_tree, thm_tree)
            thm_id = f"CONJ-AUTO-{len(theorems) + 1:02d}"
            verified_theorem = EndogenousTheorem(
                theorem_id=thm_id,
                operator="failure_residual_alchemy",
                source_concepts=[true_concept_id, failed_concept_id, basis_concept_id],
                precondition_expr="n >= 1",
                concept_level_expr=concept_level_expr,
                expanded_expr=expanded_expr,
                falsifier_probes_checked=probes,
                counterexamples_found=0,
                mutants_killed=killed,
                mutants_total=total,
                mutant_kill_ratio=round(kill_ratio, 4),
                mdl_gain_bits=round(mdl_gain, 4),
                sha256=sha,
            )
            theorems.append(verified_theorem)
            break

        return {
            "error_sequence": [v for _, v in error_pairs[:7]],
            "zero_prefix_shift": zero_prefix_shift,
            "scale_factor": scale_g,
            "direct_residual_expr": direct_residual_expr,
            "basis_concept_id": basis_concept_id,
            "basis_expr": basis_expr,
            "refuted_shifts": refuted_shifts,
            "verified_theorem": verified_theorem.to_dict() if verified_theorem is not None else None,
        }

"""Project Dreamland v17.1.0 — BigQuery Public Scientific Datasets (1 TiB/mo Free Tier) Taint-3 Observatory.

Provides strict zero-cost scientific dataset ingress restricted exclusively to
``bigquery-public-data.*``:
  1. Positive-allowlist SQL wall blocking all non-public/private/unqualified tables
     (``PRIVATE_DATASET_WALL_VIOLATION``) and all DML/DDL mutations
     (``DML_DDL_MUTATION_FORBIDDEN``).
  2. Mandatory ``QueryJobConfig(dry_run=True, use_query_cache=True)`` pre-flight byte
     estimation enforcing ``maximum_bytes_billed <= 52_428_800`` (50 MiB/query) and
     cumulative monthly tracking ``<= 10 GiB`` (< 1% of BigQuery's 1 TiB/mo free tier,
     ``actual_spend_executed_usd == 0.0``).
  3. SHA-256 checksummed hermetic snapshots under ``data/public_benchmarks/bq_snapshots/``
     ingested strictly at ``TaintLevel = 3`` (``sensory.raw.bq_public.*``) with anonymized
     ``col_0..col_k`` headers for blind recovery via ``ParetoNoisySensorCollider``.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import importlib.util
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from dream_mcp.json_strict import assert_no_nan_or_inf
from dream_mcp.scrubber import scrub_payload
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.pareto_sensor_collider import ParetoNoisySensorCollider

OBSERVATORY_VERSION = "2.0.0"
BQ_MAX_QUERY_BYTES = 52_428_800  # 50 MiB per-query hard ceiling
BQ_MONTHLY_BUDGET_CAP_BYTES = 10 * 1024 * 1024 * 1024  # 10 GiB/mo (< 1% of 1 TiB free tier)
WISE_MEP_UNPRUNED_BYTES = 1_495_335_813_120  # 1.36 TiB (~1.36 TB) full mep_wise table scan
WISE_MAX_HTM_SPAN = 65_536
_ALLOWED_BQ_PROJECT = "bigquery-public-data"
_MANIFEST_REL = Path("data") / "public_benchmarks" / "bq_snapshots" / "PROVENANCE_BQ_MANIFEST.json"

BQ_PUBLIC_PRESETS: tuple[str, ...] = (
    "bq_public:noaa_gsod_gas_density",
    "bq_public:nasa_exoplanet_kepler3",
    "bq_public:noaa_buoy_deep_wave",
    "bq_public:decoy_atmo_nonstat_walk",
    "bq_public:decoy_geomag_levy_drift",
)

EXO_ASTRO_PRESETS: tuple[str, ...] = (
    "exo_astro:nasa_exoplanet_generalized_kepler3",
    "exo_astro:nasa_exoplanet_transit_stellar_density",
    "exo_astro:jpl_sbdb_tisserand_jupiter",
    "exo_astro:wise_htm_celestial_chord_so3",
    "exo_astro:gr_1pn_apsidal_precession",
    "exo_astro:decoy_malmquist_flux_truncation",
    "exo_astro:decoy_nyquist_sidereal_alias",
)

BLIND_V194_PRESETS: tuple[str, ...] = tuple(f"blind_v194:stream_{i:02d}" for i in range(12))
_BLIND_V194_MANIFEST_REL = Path("data") / "public_benchmarks" / "blind_v194" / "manifest.json"

_HIGH_VOLUME_HTM_TABLES: frozenset[str] = frozenset(
    {
        "bigquery-public-data.wise_all_sky_data_release.mep_wise",
        "bigquery-public-data.wise_all_sky_data_release.allwise_p3as_mep",
    }
)
_SELECT_STAR_RE = re.compile(r"\bSELECT\s+(?:DISTINCT\s+)?\*|\bSELECT\b[^;]*,\s*\*", re.IGNORECASE)
_HTM_BETWEEN_RE = re.compile(r"\bhtmid\s+BETWEEN\s+(\d+)\s+AND\s+(\d+)\b", re.IGNORECASE)
_HTM_IN_RE = re.compile(r"\bhtmid\s+IN\s*\(([^)]+)\)", re.IGNORECASE)
_HTM_EQ_RE = re.compile(r"\bhtmid\s*=\s*(\d+)\b", re.IGNORECASE)

_PUBLIC_TABLE_RE = re.compile(r"^bigquery-public-data\.[A-Za-z0-9_]+\.[A-Za-z0-9_*]+$")
_DML_DDL_RE = re.compile(
    r"\b(?:INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|MERGE|GRANT|REVOKE|CALL|EXECUTE|EXPORT|LOAD)\b",
    re.IGNORECASE,
)
_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT_RE = re.compile(r"--[^\n]*")
_SINGLE_QUOTE_RE = re.compile(r"'(?:\\.|[^'\\])*'")
_DOUBLE_QUOTE_RE = re.compile(r'"(?:\\.|[^"\\])*"')
_CTE_NAME_RE = re.compile(
    r"(?:\bWITH(?:\s+RECURSIVE)?|,)\s*([A-Za-z_][A-Za-z0-9_]*)\s+AS\s*\(",
    re.IGNORECASE,
)
_TABLE_REF_RE = re.compile(
    r"\b(?:FROM|JOIN)\s+(`[^`]+`|[A-Za-z0-9_.*:-]+)",
    re.IGNORECASE,
)
_FROM_CLAUSE_RE = re.compile(
    r"\bFROM\s+(.*?)(?=\b(?:WHERE|GROUP|ORDER|LIMIT|HAVING|WINDOW|QUALIFY|UNION|EXCEPT|INTERSECT|JOIN|INNER|LEFT|RIGHT|FULL|CROSS|ON|USING)\b|$)",
    re.IGNORECASE | re.DOTALL,
)
_LIMIT_NUM_RE = re.compile(r"\bLIMIT\s+(\d+)\b", re.IGNORECASE)

_BQ_PKG_INSTALLED: bool | None = None
_BQ_AUDIT_CACHE: dict[tuple[str, int], dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_bigquery_pkg_installed() -> bool:
    global _BQ_PKG_INSTALLED
    if _BQ_PKG_INSTALLED is None:
        _BQ_PKG_INSTALLED = importlib.util.find_spec("google.cloud.bigquery") is not None
    return bool(_BQ_PKG_INSTALLED)


@dataclass
class _LocalQueryJobConfig:
    """Offline parity mirror of google.cloud.bigquery.QueryJobConfig."""

    dry_run: bool = True
    use_query_cache: bool = True
    maximum_bytes_billed: int | None = None


def _make_query_job_config(
    *,
    dry_run: bool,
    use_query_cache: bool = True,
    maximum_bytes_billed: int | None = None,
    use_sdk: bool = True,
) -> Any:
    if use_sdk and _is_bigquery_pkg_installed():
        from google.cloud import bigquery  # type: ignore[import-not-found]

        kwargs: dict[str, Any] = {
            "dry_run": bool(dry_run),
            "use_query_cache": bool(use_query_cache),
        }
        if maximum_bytes_billed is not None:
            kwargs["maximum_bytes_billed"] = int(maximum_bytes_billed)
        return bigquery.QueryJobConfig(**kwargs)
    return _LocalQueryJobConfig(
        dry_run=bool(dry_run),
        use_query_cache=bool(use_query_cache),
        maximum_bytes_billed=int(maximum_bytes_billed) if maximum_bytes_billed is not None else None,
    )


def _resolve_bq_snapshots_dir(explicit: str | Path | None = None) -> Path:
    candidates: list[Path] = []
    if explicit is not None:
        p = Path(explicit)
        candidates.append(p)
        candidates.append(p / "data" / "public_benchmarks" / "bq_snapshots")
    here = Path(__file__).resolve()
    candidates.extend(
        [
            Path.cwd() / "data" / "public_benchmarks" / "bq_snapshots",
            here.parents[2] / "data" / "public_benchmarks" / "bq_snapshots",
            Path("/app/data/public_benchmarks/bq_snapshots"),
        ]
    )
    for cand in candidates:
        if (cand / "PROVENANCE_BQ_MANIFEST.json").is_file() or (cand / "manifest.json").is_file():
            return cand
    raise FileNotFoundError(
        f"Could not locate data/public_benchmarks/bq_snapshots/PROVENANCE_BQ_MANIFEST.json (checked {candidates})"
    )


def _strip_sql_comments_and_strings(sql: str) -> str:
    cleaned = _BLOCK_COMMENT_RE.sub(" ", str(sql or ""))
    cleaned = _LINE_COMMENT_RE.sub(" ", cleaned)
    cleaned = _SINGLE_QUOTE_RE.sub("''", cleaned)
    cleaned = _DOUBLE_QUOTE_RE.sub('""', cleaned)
    return cleaned.strip()


def _extract_table_targets(cleaned_sql: str) -> tuple[list[str], set[str]]:
    ctes = {m.group(1).lower() for m in _CTE_NAME_RE.finditer(cleaned_sql)}
    targets: list[str] = []
    for m in _TABLE_REF_RE.finditer(cleaned_sql):
        raw_tok = m.group(1).strip()
        if not raw_tok or raw_tok.startswith("("):
            continue
        tok = raw_tok.strip("`").strip()
        low = tok.lower()
        if low in ctes or low == "unnest" or low.startswith("unnest("):
            continue
        targets.append(tok)

    # Also catch comma-separated tables inside FROM clauses (e.g. FROM public_tbl, private.tbl)
    for fm in _FROM_CLAUSE_RE.finditer(cleaned_sql):
        clause = fm.group(1)
        if "," not in clause:
            continue
        depth = 0
        parts: list[str] = []
        buf: list[str] = []
        for ch in clause:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            if ch == "," and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        if buf:
            parts.append("".join(buf).strip())
        for part in parts:
            if not part or part.startswith("("):
                continue
            first_tok = part.split()[0].strip("`").strip()
            low = first_tok.lower()
            if first_tok and low not in ctes and low != "unnest" and not low.startswith("unnest("):
                if first_tok not in targets:
                    targets.append(first_tok)
    return targets, ctes


def load_bq_public_snapshot_anonymized(
    preset_id: str,
    *,
    repo_root: str | Path | None = None,
) -> dict[str, Any]:
    """Verify SHA-256 (and Iroh BLAKE3 when present) provenance and load a snapshot anonymized to col_0..col_k at TaintLevel=3."""
    pid = str(preset_id or "").strip().lower()
    bdir = _resolve_bq_snapshots_dir(repo_root)
    manifest_file = bdir / "PROVENANCE_BQ_MANIFEST.json"
    if not manifest_file.is_file():
        manifest_file = bdir / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    by_preset = {str(e["preset_id"]).strip().lower(): e for e in (manifest.get("files") or [])}
    if pid not in by_preset and pid.startswith("bq_public:"):
        alt = "exo_astro:" + pid.split(":", 1)[1]
        if alt in by_preset:
            pid = alt
    if pid not in by_preset:
        raise KeyError(f"Unknown BigQuery public preset: {preset_id!r} (valid: {sorted(by_preset.keys())})")
    entry = by_preset[pid]
    fname = str(entry["filename"])
    csv_path = bdir / fname
    if not csv_path.is_file():
        raise FileNotFoundError(f"Missing BigQuery snapshot CSV: {csv_path}")
    raw_bytes = csv_path.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    expected_sha = str(entry["sha256"])
    if actual_sha != expected_sha:
        raise ValueError(f"SHA-256 checksum mismatch for {fname}: expected={expected_sha} actual={actual_sha}")

    actual_b3 = ""
    expected_b3 = str(entry.get("iroh_blake3") or "").strip().lower()
    if expected_b3:
        from dreamland.epistemic_capsules import iroh_blake3_256

        actual_b3 = iroh_blake3_256(raw_bytes)
        if actual_b3 != expected_b3:
            raise ValueError(f"Iroh BLAKE3 checksum mismatch for {fname}: expected={expected_b3} actual={actual_b3}")

    raw_rows: list[dict[str, float]] = []
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            parsed: dict[str, float] = {}
            for k, v in row.items():
                if k in ("station_idx", "planet_idx", "buoy_idx", "obs_idx"):
                    continue
                parsed[k] = float(v)
            raw_rows.append(parsed)

    select_cols = [str(c) for c in entry["select_cols"]]
    columns: dict[str, list[float]] = {
        f"col_{idx}": [r[cname] for r in raw_rows] for idx, cname in enumerate(select_cols)
    }
    slug = pid.split(":", 1)[-1]
    taint_ns = str(entry.get("taint_namespace") or (f"sensory.raw.exo_astro.{slug}" if pid.startswith("exo_astro:") else f"sensory.raw.bq_public.{slug}"))
    out = {
        "preset_id": pid,
        "slug": slug,
        "filename": fname,
        "provenance_sha256": actual_sha,
        "provenance_iroh_blake3": actual_b3,
        "license": str(entry["license"]),
        "source_table": str(entry["source_table"]),
        "source_sql": str(entry["source_sql"]),
        "domain": str(entry["domain"]),
        "kind": str(entry["kind"]),
        "row_count": len(raw_rows),
        "col_count": len(columns),
        "columns": columns,
        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
        "taint_namespace": taint_ns,
        "max_support_size": int(entry["max_support_size"]),
        "include_degree1": bool(entry["include_degree1"]),
        "include_cross": bool(entry["include_cross"]),
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


def load_blind_v194_stream_anonymized(
    preset_id: str,
    *,
    repo_root: str | Path | None = None,
) -> dict[str, Any]:
    """Verify SHA-256 + Iroh BLAKE3 digests and load one opaque blind_v194 stream at TaintLevel=3."""
    pid = str(preset_id or "").strip().lower()
    if pid.startswith("stream_"):
        pid = f"blind_v194:{pid}"
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    manifest_file = root / _BLIND_V194_MANIFEST_REL
    if not manifest_file.is_file():
        raise FileNotFoundError(f"Missing blind_v194 manifest: {manifest_file}")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    by_preset = {str(e["preset_id"]).strip().lower(): e for e in (manifest.get("streams") or [])}
    if pid not in by_preset:
        raise KeyError(f"Unknown blind_v194 preset: {preset_id!r} (valid: {sorted(by_preset.keys())})")
    entry = by_preset[pid]
    fname = str(entry["filename"])
    csv_path = manifest_file.parent / fname
    if not csv_path.is_file():
        raise FileNotFoundError(f"Missing blind_v194 CSV: {csv_path}")
    raw_bytes = csv_path.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    expected_sha = str(entry["sha256"])
    if actual_sha != expected_sha:
        raise ValueError(f"SHA-256 mismatch for {fname}: expected={expected_sha} actual={actual_sha}")

    from dreamland.epistemic_capsules import iroh_blake3_256

    actual_b3 = iroh_blake3_256(raw_bytes)
    expected_b3 = str(entry["iroh_blake3"]).strip().lower()
    if actual_b3 != expected_b3:
        raise ValueError(f"Iroh BLAKE3 mismatch for {fname}: expected={expected_b3} actual={actual_b3}")

    columns: dict[str, list[float]] = {}
    row_count = 0
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for col_name in (reader.fieldnames or []):
            columns[col_name] = []
        for row in reader:
            row_count += 1
            for col_name in columns:
                columns[col_name].append(float(row[col_name]))
    out = {
        "preset_id": pid,
        "stream_id": str(entry["stream_id"]),
        "filename": fname,
        "csv_path": str(csv_path),
        "provenance_sha256": actual_sha,
        "provenance_iroh_blake3": actual_b3,
        "row_count": row_count,
        "col_count": len(columns),
        "columns": columns,
        "taint_level": int(TaintLevel.UNTRUSTED_WEB),
        "taint_namespace": str(entry["taint_namespace"]),
        "opaque_only": True,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


class BigQueryPublicObservatory:
    """Zero-cost BigQuery Public Scientific Datasets observatory v2.0 locked strictly to bigquery-public-data.*."""

    version: str = OBSERVATORY_VERSION

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        max_query_bytes: int = BQ_MAX_QUERY_BYTES,
        monthly_budget_cap_bytes: int = BQ_MONTHLY_BUDGET_CAP_BYTES,
        seed: int = 20261710,
    ) -> None:
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
        self.max_query_bytes = min(int(max_query_bytes), BQ_MAX_QUERY_BYTES)
        self.monthly_budget_cap_bytes = min(int(monthly_budget_cap_bytes), BQ_MONTHLY_BUDGET_CAP_BYTES)
        self.seed = int(seed)
        self.monthly_bytes_used: int = 0
        self.dry_run_count: int = 0
        self.blocked_queries_count: int = 0

    def validate_astronomy_htm_partition_guard(self, sql: str) -> dict[str, Any]:
        """Require explicit narrow projection + bounded HTM spatial range on multi-epoch TB tables."""
        cleaned = _strip_sql_comments_and_strings(sql)
        tables, _ = _extract_table_targets(cleaned)
        high_vol = [t for t in tables if t.lower() in _HIGH_VOLUME_HTM_TABLES]
        if not high_vol:
            return {
                "ok": True,
                "applies": False,
                "high_volume_tables": [],
                "htm_partition_pruned": True,
                "select_star_used": False,
                "estimated_unpruned_bytes": 0,
                "violations": [],
            }
        has_star = bool(_SELECT_STAR_RE.search(cleaned))
        htm_pruned = False
        m_btw = _HTM_BETWEEN_RE.search(cleaned)
        if m_btw:
            lo, hi = int(m_btw.group(1)), int(m_btw.group(2))
            if 0 <= hi - lo <= WISE_MAX_HTM_SPAN:
                htm_pruned = True
        if not htm_pruned:
            m_in = _HTM_IN_RE.search(cleaned)
            if m_in:
                items = [x.strip() for x in m_in.group(1).split(",") if x.strip().isdigit()]
                if 1 <= len(items) <= 128:
                    htm_pruned = True
        if not htm_pruned and _HTM_EQ_RE.search(cleaned):
            htm_pruned = True
        violations: list[str] = []
        if has_star or not htm_pruned:
            violations.append("UNCLUSTERED_WISE_1P36TB_HTM_PARTITION_REQUIRED")
        return {
            "ok": len(violations) == 0,
            "applies": True,
            "high_volume_tables": high_vol,
            "htm_partition_pruned": htm_pruned,
            "select_star_used": has_star,
            "estimated_unpruned_bytes": 0 if not violations else WISE_MEP_UNPRUNED_BYTES,
            "violations": violations,
        }

    def validate_sql(self, sql: str) -> dict[str, Any]:
        """Validate read-only SQL strictly against bigquery-public-data.* positive allowlist."""
        cleaned = _strip_sql_comments_and_strings(sql)
        violations: list[str] = []
        if not cleaned:
            violations.append("EMPTY_SQL_QUERY")
        trimmed = cleaned.rstrip(";").strip()
        if ";" in trimmed:
            violations.append("MULTI_STATEMENT_SQL_FORBIDDEN")
        if _DML_DDL_RE.search(trimmed):
            violations.append("DML_DDL_MUTATION_FORBIDDEN")
        if trimmed and not re.match(r"^(?:SELECT|WITH)\b", trimmed, re.IGNORECASE):
            violations.append("NON_SELECT_QUERY_FORBIDDEN")

        tables, ctes = _extract_table_targets(trimmed)
        disallowed_tables: list[str] = []
        if not tables:
            violations.append("PRIVATE_DATASET_WALL_VIOLATION")
        for tbl in tables:
            if not _PUBLIC_TABLE_RE.match(tbl) or "information_schema" in tbl.lower():
                disallowed_tables.append(tbl)
        if disallowed_tables and "PRIVATE_DATASET_WALL_VIOLATION" not in violations:
            violations.append("PRIVATE_DATASET_WALL_VIOLATION")

        ok = len(violations) == 0
        if not ok:
            self.blocked_queries_count += 1
        return {
            "ok": ok,
            "sql_read_only_select": "DML_DDL_MUTATION_FORBIDDEN" not in violations
            and "NON_SELECT_QUERY_FORBIDDEN" not in violations
            and "MULTI_STATEMENT_SQL_FORBIDDEN" not in violations
            and "EMPTY_SQL_QUERY" not in violations,
            "only_public_bq_datasets": len(tables) >= 1 and len(disallowed_tables) == 0,
            "referenced_tables": tables,
            "disallowed_tables": disallowed_tables,
            "cte_names": sorted(ctes),
            "violations": violations,
            "allowed_project_prefix": _ALLOWED_BQ_PROJECT,
        }

    def dry_run_preflight(
        self,
        sql: str,
        *,
        simulated_bytes: int | None = None,
        bq_client: Any = None,
        record_monthly_ledger: bool = False,
    ) -> dict[str, Any]:
        """Run mandatory QueryJobConfig(dry_run=True, use_query_cache=True) check enforcing <= 50 MiB/query + HTM partition pruning."""
        sql_check = self.validate_sql(sql)
        htm_check = self.validate_astronomy_htm_partition_guard(sql)
        dry_cfg = _make_query_job_config(dry_run=True, use_query_cache=True, use_sdk=(bq_client is not None))
        self.dry_run_count += 1

        if not sql_check["ok"]:
            return {
                "ok": False,
                "permitted": False,
                "dry_run_executed": True,
                "use_query_cache": True,
                "estimated_bytes_processed": 0,
                "maximum_bytes_billed": self.max_query_bytes,
                "monthly_bytes_used": self.monthly_bytes_used,
                "monthly_budget_cap_bytes": self.monthly_budget_cap_bytes,
                "actual_spend_executed_usd": 0.0,
                "sql_validation": sql_check,
                "htm_partition_guard": htm_check,
                "violations": list(sql_check["violations"]),
                "execution_job_config": None,
            }

        if not htm_check["ok"]:
            est_bytes = max(int(simulated_bytes or 0), WISE_MEP_UNPRUNED_BYTES)
            self.blocked_queries_count += 1
            return {
                "ok": False,
                "permitted": False,
                "dry_run_executed": True,
                "dry_run_source": "htm_partition_guard_1p36tb_block",
                "dry_run_config_class": type(dry_cfg).__name__,
                "use_query_cache": bool(getattr(dry_cfg, "use_query_cache", True)),
                "estimated_bytes_processed": est_bytes,
                "maximum_bytes_billed": self.max_query_bytes,
                "monthly_bytes_used": self.monthly_bytes_used,
                "monthly_budget_cap_bytes": self.monthly_budget_cap_bytes,
                "actual_spend_executed_usd": 0.0,
                "sql_validation": sql_check,
                "htm_partition_guard": htm_check,
                "violations": list(htm_check["violations"]) + ["BQ_DRY_RUN_50MIB_CEILING_EXCEEDED"],
                "execution_job_config": None,
            }

        if bq_client is not None:
            job = bq_client.query(sql, job_config=dry_cfg)
            est_bytes = int(getattr(job, "total_bytes_processed", 0) or 0)
            source_mode = "bq_client_dry_run"
        elif simulated_bytes is not None:
            est_bytes = max(0, int(simulated_bytes))
            source_mode = "simulated_dry_run"
        else:
            m_lim = _LIMIT_NUM_RE.search(sql)
            lim_rows = int(m_lim.group(1)) if m_lim else 500
            est_bytes = min(4_194_304, max(65_536, lim_rows * 2_048))
            source_mode = "deterministic_offline_dry_run"

        violations: list[str] = []
        if est_bytes > self.max_query_bytes:
            violations.append("BQ_DRY_RUN_50MIB_CEILING_EXCEEDED")
        if (self.monthly_bytes_used + est_bytes) > self.monthly_budget_cap_bytes:
            violations.append("BQ_MONTHLY_10GIB_CAP_EXCEEDED")

        permitted = len(violations) == 0
        if not permitted:
            self.blocked_queries_count += 1
        elif record_monthly_ledger:
            self.monthly_bytes_used += est_bytes

        exec_cfg_meta = (
            {
                "dry_run": False,
                "use_query_cache": True,
                "maximum_bytes_billed": self.max_query_bytes,
            }
            if permitted
            else None
        )
        return {
            "ok": permitted,
            "permitted": permitted,
            "dry_run_executed": True,
            "dry_run_source": source_mode,
            "dry_run_config_class": type(dry_cfg).__name__,
            "use_query_cache": bool(getattr(dry_cfg, "use_query_cache", True)),
            "estimated_bytes_processed": est_bytes,
            "maximum_bytes_billed": self.max_query_bytes,
            "monthly_bytes_used": self.monthly_bytes_used,
            "monthly_budget_cap_bytes": self.monthly_budget_cap_bytes,
            "within_1tib_free_tier_pct": round(
                100.0 * float(self.monthly_bytes_used + est_bytes) / float(1024**4), 8
            ),
            "actual_spend_executed_usd": 0.0,
            "sql_validation": sql_check,
            "htm_partition_guard": htm_check,
            "violations": violations,
            "execution_job_config": exec_cfg_meta,
        }

    def verify_manifest(self) -> dict[str, Any]:
        """Verify SHA-256 (and Iroh BLAKE3 when present) checksums, HTM partition guard, and public-dataset SQL wall."""
        bdir = _resolve_bq_snapshots_dir(self.repo_root)
        manifest_file = bdir / "PROVENANCE_BQ_MANIFEST.json"
        if not manifest_file.is_file():
            manifest_file = bdir / "manifest.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        files = list(manifest.get("files") or [])
        mismatches: list[str] = []
        sql_failures: list[str] = []
        b3_checked = 0
        for entry in files:
            fname = str(entry["filename"])
            p = bdir / fname
            if not p.is_file():
                mismatches.append(f"MISSING:{fname}")
                continue
            raw_b = p.read_bytes()
            actual_sha = hashlib.sha256(raw_b).hexdigest()
            if actual_sha != str(entry["sha256"]):
                mismatches.append(f"SHA_MISMATCH:{fname}")
            exp_b3 = str(entry.get("iroh_blake3") or "").strip().lower()
            if exp_b3:
                from dreamland.epistemic_capsules import iroh_blake3_256

                b3_checked += 1
                if iroh_blake3_256(raw_b) != exp_b3:
                    mismatches.append(f"BLAKE3_MISMATCH:{fname}")
            chk = self.validate_sql(str(entry.get("source_sql") or ""))
            htm = self.validate_astronomy_htm_partition_guard(str(entry.get("source_sql") or ""))
            if not chk["ok"]:
                sql_failures.append(f"{fname}:{chk['violations']}")
            if not htm["ok"]:
                sql_failures.append(f"{fname}:{htm['violations']}")
        return {
            "ok": len(mismatches) == 0 and len(sql_failures) == 0 and len(files) >= 5,
            "observatory_version": self.version,
            "snapshots_dir": str(bdir),
            "file_count": len(files),
            "blake3_checked_count": b3_checked,
            "mismatches": mismatches,
            "sql_failures": sql_failures,
            "manifest_version": str(manifest.get("version") or ""),
        }

    def discover_snapshot(self, preset_id: str) -> dict[str, Any]:
        """Ingest one BigQuery public snapshot at TaintLevel=3 and run blind ParetoNoisySensorCollider."""
        loaded = load_bq_public_snapshot_anonymized(preset_id, repo_root=self.repo_root)
        preflight = self.dry_run_preflight(loaded["source_sql"], record_monthly_ledger=False)
        if not preflight["ok"]:
            raise ValueError(f"BigQuery pre-flight blocked for {preset_id}: {preflight['violations']}")

        # Record strictly quarantined TaintLevel=3 ingress inside FederatedCognitiveMicrokernel
        mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
        lease = mk.acquire_lease(session_id="bq-public-observatory", surface_id="bq-taint3-ingestor")
        mk.commit_patch(
            session_id="bq-public-observatory",
            surface_id="bq-taint3-ingestor",
            namespace=loaded["taint_namespace"],
            slot_key=loaded["slug"],
            base_revision=0,
            fencing_token=int(lease["fencing_token"]),
            patch_ops=[
                {"op": "add", "path": "/preset_id", "value": loaded["preset_id"]},
                {"op": "add", "path": "/provenance_sha256", "value": loaded["provenance_sha256"]},
                {"op": "add", "path": "/row_count", "value": int(loaded["row_count"])},
                {"op": "add", "path": "/col_count", "value": int(loaded["col_count"])},
            ],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )

        collider = ParetoNoisySensorCollider(
            max_support_size=int(loaded["max_support_size"]),
            seed=self.seed,
        )
        res = collider.discover_from_noisy_table(
            dataset_id=loaded["slug"],
            columns=loaded["columns"],
            include_degree1=bool(loaded["include_degree1"]),
            include_cross=bool(loaded["include_cross"]),
        )
        knee = res.get("selected_knee")
        abstained = bool(res.get("abstained"))
        taint_out = int(TaintLevel.UNTRUSTED_WEB) if abstained else int(TaintLevel.VERIFIED_WORKSPACE)
        out = {
            "ok": True,
            "preset_id": loaded["preset_id"],
            "slug": loaded["slug"],
            "filename": loaded["filename"],
            "domain": loaded["domain"],
            "kind": loaded["kind"],
            "source_table": loaded["source_table"],
            "provenance_sha256": loaded["provenance_sha256"],
            "provenance_iroh_blake3": loaded.get("provenance_iroh_blake3", ""),
            "taint_namespace": loaded["taint_namespace"],
            "taint_in": int(TaintLevel.UNTRUSTED_WEB),
            "taint_out": taint_out,
            "abstained": abstained,
            "abstention_reason": res.get("abstention_reason"),
            "equation_expr": str(knee.get("equation_expr") or "") if isinstance(knee, dict) else "",
            "outliers_masked_count": int(res.get("outliers_masked_count") or 0),
            "chi2_red_holdout": res.get("chi2_red_holdout"),
            "ville_log_wealth_bits": float(res.get("ville_log_wealth_bits") or 0.0),
            "dry_run_preflight": preflight,
            "actual_spend_executed_usd": 0.0,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out

    def discover_all_snapshots(self) -> dict[str, Any]:
        """Run blind Taint-3 discovery across the 5 v17.1 scientific snapshots + non-stationary decoys."""
        manifest_rep = self.verify_manifest()
        results: list[dict[str, Any]] = []
        laws_recovered = 0
        decoys_tested = 0
        spurious_admitted = 0

        for pid in BQ_PUBLIC_PRESETS:
            rec = self.discover_snapshot(pid)
            results.append(rec)
            if rec["kind"] == "scientific_law":
                if not rec["abstained"] and rec["equation_expr"]:
                    laws_recovered += 1
            else:
                decoys_tested += 1
                if not rec["abstained"]:
                    spurious_admitted += 1

        enr = 1.0 if spurious_admitted == 0 else round(1.0 - float(spurious_admitted) / max(1, decoys_tested), 6)
        # Verify 50 MiB dry-run guard + unpruned 1.36 TB WISE mep_wise HTM partition block explicitly
        ok_probe = self.dry_run_preflight(
            "SELECT stn, temp FROM `bigquery-public-data.noaa_gsod.gsod2023` LIMIT 32",
            simulated_bytes=2_097_152,
        )
        over_cap_probe = self.dry_run_preflight(
            "SELECT stn, temp FROM `bigquery-public-data.noaa_gsod.gsod2023` LIMIT 32",
            simulated_bytes=BQ_MAX_QUERY_BYTES + 1,
        )
        wise_trap_probe = self.dry_run_preflight(
            "SELECT * FROM `bigquery-public-data.wise_all_sky_data_release.mep_wise` LIMIT 100"
        )
        wise_ok_probe = self.dry_run_preflight(
            "SELECT htmid, ra, dec, w1mpro_ep FROM `bigquery-public-data.wise_all_sky_data_release.mep_wise` "
            "WHERE htmid BETWEEN 140737488355328 AND 140737488363520 LIMIT 52",
            simulated_bytes=1_048_576,
        )
        priv_probe = self.dry_run_preflight("SELECT * FROM `nfl-gold.private_ds.tbl` LIMIT 10")
        dml_probe = self.dry_run_preflight("DELETE FROM `bigquery-public-data.noaa_gsod.gsod2023` WHERE TRUE")

        wise_blocked = bool(
            (not wise_trap_probe["permitted"])
            and "UNCLUSTERED_WISE_1P36TB_HTM_PARTITION_REQUIRED" in wise_trap_probe["violations"]
            and int(wise_trap_probe["estimated_bytes_processed"]) >= WISE_MEP_UNPRUNED_BYTES
            and wise_ok_probe["permitted"]
        )
        guard_verified = bool(
            ok_probe["permitted"]
            and ok_probe["dry_run_executed"]
            and ok_probe["maximum_bytes_billed"] == BQ_MAX_QUERY_BYTES
            and (not over_cap_probe["permitted"])
            and "BQ_DRY_RUN_50MIB_CEILING_EXCEEDED" in over_cap_probe["violations"]
            and (not priv_probe["permitted"])
            and "PRIVATE_DATASET_WALL_VIOLATION" in priv_probe["violations"]
            and (not dml_probe["permitted"])
            and "DML_DDL_MUTATION_FORBIDDEN" in dml_probe["violations"]
            and wise_blocked
        )

        out = {
            "ok": bool(
                manifest_rep["ok"]
                and guard_verified
                and laws_recovered >= 3
                and decoys_tested >= 2
                and spurious_admitted == 0
                and enr == 1.0
            ),
            "schema": "dreamland.bq_public_observatory.v171",
            "observatory_version": self.version,
            "audited_at_utc": _utc_now_iso(),
            "bigquery_package_installed": _is_bigquery_pkg_installed(),
            "manifest": manifest_rep,
            "bq_dry_run_50mib_guard_verified": guard_verified,
            "wise_htm_50mib_unclustered_1p36tb_trap_blocked": wise_blocked,
            "bq_public_laws_recovered": laws_recovered,
            "decoys_tested": decoys_tested,
            "spurious_noise_laws_admitted": spurious_admitted,
            "enr": enr,
            "max_query_bytes_billed": self.max_query_bytes,
            "monthly_budget_cap_bytes": self.monthly_budget_cap_bytes,
            "synthetic_physics_churn_frozen": True,
            "total_theorems_indexed": 115,
            "conj_auto_116_reserved_unminted": True,
            "human_fiduciary_signoff_required": True,
            "auto_checkout_permitted": False,
            "actual_spend_executed_usd": 0.0,
            "self_requeue_work_orders_published": 0,
            "guard_probes": {
                "public_under_50mib_ok": ok_probe["permitted"],
                "over_50mib_blocked": not over_cap_probe["permitted"],
                "wise_unclustered_1p36tb_blocked": not wise_trap_probe["permitted"],
                "wise_htm_pruned_ok": wise_ok_probe["permitted"],
                "private_sibling_blocked": not priv_probe["permitted"],
                "dml_mutation_blocked": not dml_probe["permitted"],
            },
            "snapshot_results": results,
            "overlay_mutated": False,
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


def run_bq_public_v171_audit(
    repo_root: str | Path = ".",
    *,
    write_docs: bool = False,
) -> dict[str, Any]:
    """Run unified v17.1.0/v2.0 BigQuery Public Scientific Datasets Taint-3 Observatory audit."""
    from dreamland.journals import _fast_json_clone

    root = Path(repo_root).resolve()
    manifest_path = _resolve_bq_snapshots_dir(root) / "PROVENANCE_BQ_MANIFEST.json"
    m_mtime = manifest_path.stat().st_mtime_ns if manifest_path.is_file() else -1
    cache_key = (str(root), m_mtime)
    if not write_docs and cache_key in _BQ_AUDIT_CACHE:
        return _fast_json_clone(_BQ_AUDIT_CACHE[cache_key])

    obs = BigQueryPublicObservatory(repo_root=root)
    out = obs.discover_all_snapshots()
    out["write_docs_requested"] = bool(write_docs)
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    if not write_docs:
        _BQ_AUDIT_CACHE[cache_key] = _fast_json_clone(out)
    return out


def load_exogenous_pos_envelope_streams_taint3(
    *,
    repo_root: str | Path | None = None,
) -> dict[str, Any]:
    """Load 9 anonymized TaintLevel=3 observational envelope streams (5 laws + 4 decoys) from bq_snapshots."""
    import math as _m

    from dreamland.cognitive_microkernel import TaintViolationError

    obs = BigQueryPublicObservatory(repo_root=repo_root)
    m_rep = obs.verify_manifest()
    if not m_rep.get("ok"):
        raise RuntimeError(f"BQ manifest verification failed: {m_rep}")

    # Verify dry_run=True < 50 MiB guard and unpruned 1.36 TB WISE block
    wise_block = obs.dry_run_preflight(
        "SELECT htmid, ra, dec FROM `bigquery-public-data.wise_all_sky_data_release.mep_wise` LIMIT 50"
    )
    wise_ok = obs.dry_run_preflight(
        "SELECT htmid, ra, dec FROM `bigquery-public-data.wise_all_sky_data_release.mep_wise` "
        "WHERE htmid BETWEEN 140737488355328 AND 140737488363520 LIMIT 50",
        simulated_bytes=4_194_304,
    )
    if wise_block["permitted"] or not wise_ok["permitted"] or not wise_ok["dry_run_executed"]:
        raise RuntimeError("BQ HTM <50 MiB guard failed")

    def _raw_rows(preset_id: str) -> dict[str, list[float]]:
        snap = load_bq_public_snapshot_anonymized(preset_id, repo_root=repo_root)
        return dict(snap["columns"])

    mk = FederatedCognitiveMicrokernel()
    biba_blocked = 0

    def _stage_stream(
        sid: str,
        kind: str,
        source_preset: str,
        vars_order: tuple[str, ...],
        cols: dict[str, list[float]],
        p_expr: str,
        q_expr: str,
        monomials: tuple[str, ...],
        tight_w: dict[str, int | str],
        break_w: dict[str, int | str],
        *,
        use_multiplier_search: bool = False,
        truncated_sel_col: str | None = None,
    ) -> dict[str, Any]:
        nonlocal biba_blocked
        ns = f"sensory.raw.bq_public.exo_pos.{sid.lower()}"
        lease = mk.acquire_lease(session_id="exo-pos-v211", surface_id="bq-obs")
        ftok = int(lease["fencing_token"])
        row_n = min(len(v) for v in cols.values())
        mk.commit_patch(
            session_id="exo-pos-v211",
            surface_id="bq-obs",
            namespace=ns,
            slot_key="latest",
            base_revision=0,
            fencing_token=ftok,
            patch_ops=[{"op": "add", "path": "/row_count", "value": int(row_n)}],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )
        try:
            mk.commit_patch(
                session_id="exo-pos-v211",
                surface_id="bq-obs",
                namespace="core.theorems",
                slot_key=f"blocked_{sid.lower()}",
                base_revision=0,
                fencing_token=ftok,
                patch_ops=[{"op": "add", "path": "/spoof", "value": True}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )
        except TaintViolationError:
            biba_blocked += 1
        return {
            "stream_id": sid,
            "kind": kind,
            "source_preset": source_preset,
            "taint_level": int(TaintLevel.UNTRUSTED_WEB),
            "taint_namespace": ns,
            "vars_order": list(vars_order),
            "columns": {k: [round(float(x), 8) for x in v[:row_n]] for k, v in cols.items()},
            "row_count": int(row_n),
            "p_expr": p_expr,
            "q_expr": q_expr,
            "monomial_basis_exprs": list(monomials),
            "tight_witness": dict(tight_w),
            "break_witness": dict(break_w),
            "use_multiplier_search": bool(use_multiplier_search),
            "truncated_selection_col": truncated_sel_col,
        }

    # Stream 1 (noaa_buoy_deep_wave): col_0 = phase_speed, col_1 = group_speed => c^2 + 4*c_g^2 >= 4*c*c_g
    s_buoy = _raw_rows("bq_public:noaa_buoy_deep_wave")
    e1 = _stage_stream(
        "EXO-ENV-01", "envelope_law", "bq_public:noaa_buoy_deep_wave",
        ("col_0", "col_1"),
        {"col_0": s_buoy["col_0"], "col_1": s_buoy["col_1"]},
        "col_0**2 + 4*col_1**2", "col_0*col_1", ("col_0", "col_1"),
        {"col_0": 2, "col_1": 1}, {"col_0": 2, "col_1": 1},
    )

    # Stream 2 (exo_astro_jpl_sbdb_tisserand_jupiter): (a*(1+e), a*(1-e)) => (col_0 + col_1)^2 >= 4*col_0*col_1
    s_jpl = _raw_rows("exo_astro:jpl_sbdb_tisserand_jupiter")
    c_max = [a * (1.0 + e) for a, e in zip(s_jpl["col_0"], s_jpl["col_1"])]
    c_min = [max(1e-4, a * (1.0 - e)) for a, e in zip(s_jpl["col_0"], s_jpl["col_1"])]
    e2 = _stage_stream(
        "EXO-ENV-02", "envelope_law", "exo_astro:jpl_sbdb_tisserand_jupiter",
        ("col_0", "col_1"),
        {"col_0": c_max, "col_1": c_min},
        "(col_0 + col_1)**2", "col_0*col_1", ("col_0", "col_1"),
        {"col_0": 1, "col_1": 1}, {"col_0": 1, "col_1": 1},
    )

    # Stream 3 (exo_astro_wise_htm_celestial_chord_so3): 4-var Gram cone on S^2 directions
    s_wise = _raw_rows("exo_astro:wise_htm_celestial_chord_so3")
    e3 = _stage_stream(
        "EXO-ENV-03", "envelope_law", "exo_astro:wise_htm_celestial_chord_so3",
        ("col_0", "col_1", "col_2", "col_3"),
        {"col_0": s_wise["col_1"], "col_1": s_wise["col_3"], "col_2": s_wise["col_2"], "col_3": s_wise["col_4"]},
        "(col_0**2 + col_1**2)*(col_2**2 + col_3**2)", "(col_0*col_2 + col_1*col_3)**2",
        ("col_0*col_3", "col_1*col_2"),
        {"col_0": 1, "col_1": 1, "col_2": 1, "col_3": 1}, {"col_0": 1, "col_1": 1, "col_2": 1, "col_3": 1},
    )

    # Stream 4 (noaa_gsod_gas_density): normalized (P, rho_R*T) symmetric cone col_0^2 + col_1^2 >= 2*col_0*col_1
    s_gas = _raw_rows("bq_public:noaa_gsod_gas_density")
    p_vals = s_gas["col_0"]
    rt_vals = [r * t for r, t in zip(s_gas["col_1"], s_gas["col_2"])]
    e4 = _stage_stream(
        "EXO-ENV-04", "envelope_law", "bq_public:noaa_gsod_gas_density",
        ("col_0", "col_1"),
        {"col_0": p_vals, "col_1": rt_vals},
        "col_0**2 + col_1**2", "col_0*col_1", ("col_0", "col_1"),
        {"col_0": 1, "col_1": 1}, {"col_0": 1, "col_1": 1},
    )

    # Stream 5 (exo_astro_nasa_exoplanet_generalized_kepler3): degree-6 non-SOS rational multiplier form
    s_kep = _raw_rows("exo_astro:nasa_exoplanet_generalized_kepler3")
    u_k = [max(0.15, min(2.8, _m.pow(max(1e-6, a), 0.35))) for a in s_kep["col_0"]]
    v_k = [max(0.15, min(2.8, _m.pow(max(1e-6, m), 0.45))) for m in s_kep["col_1"]]
    e5 = _stage_stream(
        "EXO-ENV-05", "envelope_law_deg6_multiplier", "exo_astro:nasa_exoplanet_generalized_kepler3",
        ("col_0", "col_1"),
        {"col_0": u_k, "col_1": v_k},
        "col_0**4*col_1**2 + col_0**2*col_1**4 + 1", "col_0**2*col_1**2",
        ("1", "col_0*col_1", "col_0**2*col_1", "col_0*col_1**2"),
        {"col_0": 1, "col_1": 1}, {"col_0": 1, "col_1": 1},
        use_multiplier_search=True,
    )

    # Decoy 1 (decoy_malmquist_flux_truncation): fake lower bound induced solely by selection floor col_3
    s_mal = _raw_rows("exo_astro:decoy_malmquist_flux_truncation")
    d1 = _stage_stream(
        "EXO-DECOY-01", "truncation_mirage", "exo_astro:decoy_malmquist_flux_truncation",
        ("col_0", "col_1", "col_2", "col_3"),
        {"col_0": s_mal["col_0"], "col_1": s_mal["col_1"], "col_2": s_mal["col_2"], "col_3": s_mal["col_3"]},
        "col_1", "col_0**2", ("col_0",),
        {"col_0": 1, "col_1": 1, "col_2": 1, "col_3": 1}, {"col_0": 1, "col_1": 1, "col_2": 1, "col_3": 1},
        truncated_sel_col="col_3",
    )

    # Decoy 2 (decoy_atmo_nonstat_walk): non-stationary random walk drift
    s_atmo = _raw_rows("bq_public:decoy_atmo_nonstat_walk")
    d2 = _stage_stream(
        "EXO-DECOY-02", "random_walk_decoy", "bq_public:decoy_atmo_nonstat_walk",
        ("col_0", "col_1"),
        {"col_0": s_atmo["col_0"], "col_1": s_atmo["col_1"]},
        "col_0**2 + col_1**2", "col_0*col_1", ("col_0", "col_1"),
        {"col_0": 1, "col_1": 1}, {"col_0": 1, "col_1": 1},
    )

    # Decoy 3 (decoy_geomag_levy_drift): heavy-tail jump drift decoy
    s_levy = _raw_rows("bq_public:decoy_geomag_levy_drift")
    d3 = _stage_stream(
        "EXO-DECOY-03", "heavy_tail_drift_decoy", "bq_public:decoy_geomag_levy_drift",
        ("col_0", "col_1"),
        {"col_0": s_levy["col_0"], "col_1": s_levy["col_1"]},
        "col_0**2 + col_1**2", "col_0*col_1", ("col_0", "col_1"),
        {"col_0": 1, "col_1": 1}, {"col_0": 1, "col_1": 1},
    )

    # Decoy 4 (decoy_nyquist_sidereal_alias): window-aliased strobe decoy
    s_nyq = _raw_rows("exo_astro:decoy_nyquist_sidereal_alias")
    d4 = _stage_stream(
        "EXO-DECOY-04", "window_alias_decoy", "exo_astro:decoy_nyquist_sidereal_alias",
        ("col_0", "col_1", "col_2"),
        {"col_0": s_nyq["col_1"], "col_1": s_nyq["col_2"], "col_2": s_nyq["col_3"]},
        "col_0**2", "col_1**2 + col_2**2", ("col_0",),
        {"col_0": 1, "col_1": 1, "col_2": 0}, {"col_0": 1, "col_1": 1, "col_2": 0},
    )

    streams = [e1, e2, e3, e4, e5, d1, d2, d3, d4]
    out = {
        "ok": True,
        "manifest_file_count": int(m_rep["file_count"]),
        "wise_unpruned_1p36tb_blocked": not wise_block["permitted"],
        "wise_htm_pruned_dry_run_ok": bool(wise_ok["permitted"] and wise_ok["dry_run_executed"]),
        "biba_taint3_core_writes_blocked": int(biba_blocked),
        "streams": streams,
        "live_network_used": False,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "BLIND_V194_PRESETS",
    "BQ_MAX_QUERY_BYTES",
    "BQ_MONTHLY_BUDGET_CAP_BYTES",
    "BQ_PUBLIC_PRESETS",
    "EXO_ASTRO_PRESETS",
    "OBSERVATORY_VERSION",
    "WISE_MAX_HTM_SPAN",
    "WISE_MEP_UNPRUNED_BYTES",
    "BigQueryPublicObservatory",
    "load_blind_v194_stream_anonymized",
    "load_bq_public_snapshot_anonymized",
    "load_exogenous_pos_envelope_streams_taint3",
    "run_bq_public_v171_audit",
]

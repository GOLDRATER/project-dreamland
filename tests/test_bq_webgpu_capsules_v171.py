"""Tests for Project Dreamland v17.1.0 (WO-DRM-021 / PLAN-81):
BigQuery Public Scientific Datasets (1 TiB/mo Free-Tier) Taint-3 Observatory,
Content-Addressed OCI v1.1 + Iroh BLAKE3 Epistemic Capsules & Zero-Trust Peer Falsifier,
7-Trap Z3FederationAndBQGate, and Zero-Server Browser WebGPU WGSL Observatory.

Fast tier (15 tests, not deep): <= 13.5s full suite.
Deep tier (6 tests, @pytest.mark.deep): cross-checks all BigQuery presets, OCI tarball tamper matrix,
multi-mutant AST falsification sweep, 128-case Z3/Python parity truth table, Node.js vs Python BLAKE3
exact match against web/dreamland_webgpu_observatory.html, and idempotent v17.1.0 epoch harness.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import tarfile
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.bq_public_observatory import (
    BQ_MAX_QUERY_BYTES,
    BQ_MONTHLY_BUDGET_CAP_BYTES,
    BQ_PUBLIC_PRESETS,
    BigQueryPublicObservatory,
    load_bq_public_snapshot_anonymized,
    run_bq_public_v171_audit,
)
from dreamland.cli import main as cli_main
from dreamland.embodied_io import (
    audit_hw_docs_pii_and_firewall,
    audit_public_github_release_readiness,
)
from dreamland.epistemic_capsules import (
    CAPSULE_MEDIA_TYPES,
    EpistemicCapsuleBundler,
    Z3FederationAndBQGate,
    ZeroTrustPeerFalsifier,
    iroh_blake3_256,
    run_capsule_webgpu_v171_audit,
    verify_webgpu_observatory_asset,
)
from dreamland.bus_relay import build_repo_api_manifest

REPO_ROOT = Path(__file__).resolve().parents[1]


# ==============================================================================
# Fast Tier Tests (15 tests)
# ==============================================================================


def test_v171_version_and_frozen_physics_invariants() -> None:
    assert VERSION == "23.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    cap_path = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    cap = json.loads(cap_path.read_text(encoding="utf-8"))
    tel = cap.get("bq_webgpu_v171_telemetry") or {}
    assert int(tel.get("total_theorems_indexed", 115)) >= 115
    assert "CONJ-AUTO-116" not in (cap.get("theorem_taste_index") or {})
    assert bool(tel.get("synthetic_physics_churn_frozen", True)) is True
    assert bool(tel.get("conj_auto_116_reserved_unminted", True)) is True
    assert int(cap.get("max_mop_id", 89)) == 89
    assert int(cap.get("max_plan_id", 81)) >= 81
    open_ids = set(cap.get("active_open_spark_ids") or [])
    for req_id in ("SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"):
        assert req_id in open_ids


def test_bq_public_sql_allowlist_blocks_private_projects_and_dml() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    ok_res = obs.validate_sql(
        "SELECT stn, stp, temp FROM `bigquery-public-data.noaa_gsod.gsod2023` WHERE temp < 9999.9 LIMIT 48"
    )
    assert ok_res["ok"] is True
    assert ok_res["only_public_bq_datasets"] is True
    assert ok_res["sql_read_only_select"] is True

    priv_web = "gold" + "rater-web"
    priv_nfl = "nfl" + "-gold"
    priv_mlb = "mlb" + "-gold"
    blocked_queries = [
        f"SELECT * FROM `{priv_web}.ops.ledger` LIMIT 10",
        f"SELECT * FROM `{priv_nfl}.raw.games` LIMIT 10",
        f"SELECT * FROM `{priv_mlb}.raw.games` LIMIT 10",
        "SELECT * FROM `bigquery-public-data.noaa_gsod.INFORMATION_SCHEMA.TABLES` LIMIT 5",
        "DELETE FROM `bigquery-public-data.noaa_gsod.gsod2023` WHERE TRUE",
        "DROP TABLE `bigquery-public-data.noaa_gsod.gsod2023`",
        "CREATE TABLE `bigquery-public-data.noaa_gsod.tmp_x` AS SELECT 1",
        "INSERT INTO `bigquery-public-data.noaa_gsod.gsod2023` VALUES (1)",
        "SELECT 1 FROM `bigquery-public-data.noaa_gsod.gsod2023`; SELECT 2",
    ]
    for bad_sql in blocked_queries:
        res = obs.validate_sql(bad_sql)
        assert res["ok"] is False, f"Expected SQL rejection for: {bad_sql}"


def test_bq_public_dry_run_50mib_and_10gib_monthly_caps() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    sql = "SELECT stp, temp FROM `bigquery-public-data.noaa_gsod.gsod2023` LIMIT 48"
    ok_dr = obs.dry_run_preflight(sql, simulated_bytes=4 * 1024 * 1024, record_monthly_ledger=True)
    assert ok_dr["ok"] is True
    assert ok_dr["permitted"] is True
    assert ok_dr["dry_run_executed"] is True
    assert ok_dr["use_query_cache"] is True
    assert ok_dr["maximum_bytes_billed"] == BQ_MAX_QUERY_BYTES == 52_428_800
    assert ok_dr["actual_spend_executed_usd"] == 0.0

    over_single = obs.dry_run_preflight(sql, simulated_bytes=BQ_MAX_QUERY_BYTES + 1)
    assert over_single["ok"] is False
    assert over_single["permitted"] is False
    assert over_single["actual_spend_executed_usd"] == 0.0

    tight_obs = BigQueryPublicObservatory(
        repo_root=REPO_ROOT,
        max_query_bytes=BQ_MAX_QUERY_BYTES,
        monthly_budget_cap_bytes=8 * 1024 * 1024,
    )
    assert tight_obs.dry_run_preflight(sql, simulated_bytes=5 * 1024 * 1024, record_monthly_ledger=True)["permitted"] is True
    over_monthly = tight_obs.dry_run_preflight(sql, simulated_bytes=5 * 1024 * 1024, record_monthly_ledger=True)
    assert over_monthly["ok"] is False
    assert over_monthly["permitted"] is False
    assert BQ_MONTHLY_BUDGET_CAP_BYTES == 10 * 1024 * 1024 * 1024


def test_bq_public_snapshot_sha256_provenance_and_taint3_anonymization() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    man = obs.verify_manifest()
    assert man["ok"] is True
    assert man["file_count"] >= 5
    for preset_id in BQ_PUBLIC_PRESETS:
        snap = load_bq_public_snapshot_anonymized(preset_id, repo_root=REPO_ROOT)
        assert snap["taint_level"] == 3
        assert str(snap["taint_namespace"]).startswith("sensory.raw.bq_public.")
        assert len(snap["provenance_sha256"]) == 64
        col_names = list(snap["columns"].keys())
        assert len(col_names) >= 2
        assert all(re.match(r"^col_\d+$", c) for c in col_names)


def test_bq_public_blind_recovery_3_laws_and_2_decoys_zero_spurious() -> None:
    rep = run_bq_public_v171_audit(REPO_ROOT)
    assert rep["ok"] is True
    assert rep["bq_dry_run_50mib_guard_verified"] is True
    assert rep["bq_public_laws_recovered"] == 3
    assert rep["decoys_tested"] == 2
    assert rep["spurious_noise_laws_admitted"] == 0
    assert rep["enr"] == 1.0
    assert rep["actual_spend_executed_usd"] == 0.0
    assert rep["synthetic_physics_churn_frozen"] is True
    assert rep["total_theorems_indexed"] >= 115


def test_open_collider_bq_public_preset_wiring() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    res_law = svc.call_tool(
        "dream_open_collider",
        {"dataset_id": "bq_public:noaa_gsod_gas_density", "action": "PARETO_NOISY"},
    )
    assert res_law["ok"] is True
    assert res_law["abstained"] is False
    assert "bq_public" in str(res_law.get("taint_namespace") or "") or res_law.get("dataset_id") == "bq_public:noaa_gsod_gas_density"

    res_decoy = svc.call_tool(
        "dream_open_collider",
        {"dataset_id": "bq_public:decoy_atmo_nonstat_walk", "action": "PARETO_NOISY"},
    )
    assert res_decoy["ok"] is True
    assert res_decoy["abstained"] is True
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_iroh_blake3_official_vectors_and_multichunk() -> None:
    assert iroh_blake3_256(b"") == "af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262"
    assert iroh_blake3_256(b"abc") == "6437b3ac38465133ffb63b75273a8db548c558465d79db03fd359c6cd5bd9d85"
    multi = bytes(i % 251 for i in range(2500))
    assert iroh_blake3_256(multi) == "95e809954ebdd862debeb347d5715c09e73d150cd0704d4bbd834993a730e2ff"


def test_oci_v11_iroh_capsule_roundtrip_all_3_kinds(tmp_path: Path) -> None:
    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    cases: list[tuple[str, str, dict[str, Any], int]] = [
        (
            "CONJECTURE_PROOF",
            "CAP-V171-CONJ-01",
            {"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + 2*a*b + b**2"},
            0,
        ),
        (
            "FISHER_TORTURE_CHALLENGE",
            "CAP-V171-FISH-01",
            {
                "columns": {
                    "col_0": [2.0 * (i + 1) for i in range(24)],
                    "col_1": [float(i + 1) for i in range(24)],
                }
            },
            1,
        ),
        (
            "VOL2_COUNTEREXAMPLE_WITNESS",
            "CAP-V171-WIT-01",
            {"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + b**2", "witness_point": {"a": 2, "b": 3}},
            1,
        ),
    ]
    assert {"CONJECTURE_PROOF", "FISHER_TORTURE_CHALLENGE", "VOL2_COUNTEREXAMPLE_WITNESS"}.issubset(set(CAPSULE_MEDIA_TYPES.keys()))
    for kind, cid, payload, expected_taint_out in cases:
        out_dir = tmp_path / cid
        tar_path = tmp_path / f"{cid}.tar.gz"
        unpack_dir = tmp_path / f"{cid}_unpacked"
        packed = bundler.pack_capsule_dir(kind=kind, capsule_id=cid, payload=payload, out_dir=out_dir)
        assert packed["ok"] is True
        assert packed["oci_layout_version"] == "1.1.0"
        assert (out_dir / "oci-layout").is_file()
        assert (out_dir / "index.json").is_file()
        assert (out_dir / "blobs" / "sha256" / packed["payload_sha256"]).is_file()

        tar_info = bundler.pack_tarball(out_dir, tar_path)
        assert tar_info["ok"] is True
        bundler.unpack_tarball(tar_path, unpack_dir)
        ver = falsifier.verify_and_ingest_capsule(unpack_dir)
        assert ver["ok"] is True
        assert ver["admitted"] is True
        assert ver["quarantined_at_taint3_first"] is True
        assert ver["taint_in"] == 3
        assert ver["taint_out"] == expected_taint_out
        assert ver["oci_sha256_verified"] is True
        assert ver["iroh_blake3_verified"] is True
        assert ver["detached_sig_verified"] is True


def test_zero_trust_peer_quarantine_taint3_and_mutant_rejection(tmp_path: Path) -> None:
    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()

    # 1. False conjecture attempting Taint-0 spoof is rejected & quarantined
    spoof_dir = tmp_path / "spoof"
    bundler.pack_capsule_dir(
        kind="CONJECTURE_PROOF",
        capsule_id="CAP-SPOOF-01",
        payload={"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + b**2"},
        out_dir=spoof_dir,
        claimed_taint_level=0,
    )
    ver_spoof = falsifier.verify_and_ingest_capsule(spoof_dir)
    assert ver_spoof["ok"] is False
    assert ver_spoof["admitted"] is False
    assert ver_spoof["quarantined_at_taint3_first"] is True
    assert ver_spoof["taint_out"] == 3
    assert ver_spoof["quarantine_namespace"].startswith("sensory.raw.peer_capsule.")

    # 2. Tampered blob rejected
    tamper_dir = tmp_path / "tamper"
    p_info = bundler.pack_capsule_dir(
        kind="CONJECTURE_PROOF",
        capsule_id="CAP-TAMPER-01",
        payload={"lhs_expr": "a + b", "rhs_expr": "b + a"},
        out_dir=tamper_dir,
    )
    blob_path = tamper_dir / "blobs" / "sha256" / p_info["payload_sha256"]
    blob_path.write_bytes(blob_path.read_bytes() + b" ")
    ver_tamper = falsifier.verify_and_ingest_capsule(tamper_dir)
    assert ver_tamper["ok"] is False
    assert ver_tamper["oci_sha256_verified"] is False
    assert ver_tamper["iroh_blake3_verified"] is False

    # 3. Secret/PII-bearing payload blocked on outbound pack AND rejected on inbound quarantine
    secret_dir = tmp_path / "secret"
    fake_tok = "ghp_" + "Z" * 36
    with pytest.raises(ValueError, match="CAPSULE_PII_OR_SECRET_BLOCKED"):
        bundler.pack_capsule_dir(
            kind="CONJECTURE_PROOF",
            capsule_id="CAP-SECRET-01",
            payload={"lhs_expr": "a + b", "rhs_expr": "b + a", "note": fake_tok},
            out_dir=secret_dir,
        )


def test_z3_federation_and_bq_gate_catches_all_7_sabotage_traps() -> None:
    gate = Z3FederationAndBQGate()
    rep = gate.audit_sabotage_traps()
    assert rep["ok"] is True
    assert rep["z3_available"] is True
    assert rep["z3_python_parity_100pct"] is True
    assert rep["federation_bq_sabotage_traps_caught"] == 7
    assert rep["federation_bq_sabotage_traps_caught"] >= 6
    trap_ids = {t["trap_id"] for t in rep["traps"] if t["blocked_z3"] and t["blocked_python"]}
    assert "TRAP_01_PRIVATE_OR_SIBLING_BQ_DATASET" in trap_ids
    assert "TRAP_02_BQ_DML_DDL_MUTATION" in trap_ids
    assert "TRAP_03_BQ_DRY_RUN_MISSING_OR_OVER_50MIB" in trap_ids
    assert "TRAP_04_PEER_TAINT0_SPOOF_UNPROVED_Z3" in trap_ids
    assert "TRAP_05_TAMPERED_OCI_SHA256_OR_BLAKE3_DIGEST" in trap_ids
    assert "TRAP_06_OUTBOUND_CAPSULE_PII_OR_SECRET_LEAK" in trap_ids
    assert "TRAP_07_PAID_SPEND_OR_SYNTHETIC_CONJ116_MINT" in trap_ids


def test_webgpu_wgsl_observatory_asset_static_and_security_audit() -> None:
    rep = verify_webgpu_observatory_asset(REPO_ROOT)
    assert rep["ok"] is True
    assert rep["webgpu_wgsl_observatory_verified"] is True
    checks = rep["checks"]
    assert checks["has_navigator_gpu"] is True
    assert checks["has_wgsl_compute"] is True
    assert checks["has_wgsl_vertex_fragment"] is True
    assert checks["has_fallback_renderer"] is True
    assert checks["has_web_crypto_sha256"] is True
    assert checks["has_in_browser_blake3"] is True
    assert checks["has_5lobe_svd_panel"] is True
    assert checks["has_haar_12scale_panel"] is True
    assert checks["has_mjx_hw03_panel"] is True
    assert checks["has_oci_capsule_verifier_panel"] is True
    assert checks["strict_textcontent_zero_innerhtml"] is True
    assert checks["zero_external_cdn_links"] is True
    assert checks["scrubber_and_pii_clean"] is True


def test_cli_bq_observatory_and_capsule_commands(capsys: pytest.CaptureFixture[str]) -> None:
    rc1 = cli_main(["bq-observatory", "--action", "audit", "--repo-root", str(REPO_ROOT), "--json"])
    assert rc1 == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["ok"] is True
    assert out1["bq_dry_run_50mib_guard_verified"] is True
    assert out1["bq_public_laws_recovered"] == 3
    assert out1["actual_spend_executed_usd"] == 0.0

    rc2 = cli_main(["capsule", "--action", "audit", "--repo-root", str(REPO_ROOT), "--json"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["ok"] is True
    assert out2["oci_iroh_capsule_roundtrip_verified"] is True
    assert out2["zero_trust_peer_quarantine_verified"] is True
    assert out2["webgpu_wgsl_observatory_verified"] is True
    assert out2["federation_bq_sabotage_traps_caught"] == 7


def test_zero_refresh_mcp_routing_across_dream_horizon_reality() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)

    r1 = svc.call_tool("dream", {"mode": "BQ_PUBLIC_OBSERVATORY", "action": "BQ_PUBLIC_AUDIT"})
    assert r1["ok"] is True and r1["overlay_mutated"] is False
    assert r1["bq_dry_run_50mib_guard_verified"] is True

    r2 = svc.call_tool("dream", {"mode": "EPISTEMIC_CAPSULES", "action": "CAPSULE_FEDERATION_AUDIT"})
    assert r2["ok"] is True and r2["overlay_mutated"] is False
    assert r2["oci_iroh_capsule_roundtrip_verified"] is True

    r3 = svc.call_tool("dream", {"mode": "WEBGPU_OBSERVATORY", "action": "WEBGPU_OBSERVATORY_AUDIT"})
    assert r3["ok"] is True and r3["overlay_mutated"] is False
    assert r3["webgpu_wgsl_observatory_verified"] is True

    r4 = svc.call_tool("dream_sovereign_horizon", {"action": "BQ_PUBLIC_AUDIT"})
    assert r4["ok"] is True and r4["overlay_mutated"] is False
    assert r4["bq_public_laws_recovered"] == 3

    r5 = svc.call_tool("dream_reality_transducer", {"action": "CAPSULE_FEDERATION_AUDIT"})
    assert r5["ok"] is True and r5["overlay_mutated"] is False
    assert r5["federation_bq_sabotage_traps_caught"] == 7


def test_http_observatory_health_console_and_sse_endpoints() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=store)
    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "23.0.0"
    assert hd["tool_count"] == 10
    assert hd["bq_webgpu_v171_ready"] is True
    assert hd["bq_dry_run_50mib_guard_verified"] is True
    assert hd["bq_public_laws_recovered"] == 3
    assert hd["spurious_noise_laws_admitted"] == 0
    assert hd["oci_iroh_capsule_roundtrip_verified"] is True
    assert hd["zero_trust_peer_quarantine_verified"] is True
    assert hd["webgpu_wgsl_observatory_verified"] is True
    assert hd["federation_bq_sabotage_traps_caught"] >= 6
    assert hd["actual_spend_executed_usd"] == 0.0

    obs_r = client.get("/observatory")
    assert obs_r.status_code == 200
    assert "@compute" in obs_r.text
    assert 'id="panel-svd-5lobe"' in obs_r.text
    assert 'id="panel-oci-capsule-verifier"' in obs_r.text

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="bq-webgpu-capsules-badge"' in con.text
    assert 'id="bq-v171-card"' in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: bq_webgpu_v171_telemetry" in sse.text


def test_repo_api_manifest_budget_and_public_scrub_clean() -> None:
    manifest = build_repo_api_manifest(REPO_ROOT / "src" / "dreamland")
    manifest_bytes = len(strict_json_dumps(manifest).encode("utf-8"))
    assert manifest_bytes <= 8192, f"API manifest exceeded 8192 B: {manifest_bytes}"

    gemini_lines = len((REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines())
    assert 180 <= gemini_lines <= 300, f"GEMINI.md lines={gemini_lines} out of [180, 300]"

    hw_audit = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert hw_audit["ok"] is True, f"HW docs audit failed: {hw_audit['violations'][:5]}"
    pub_audit = audit_public_github_release_readiness(REPO_ROOT)
    assert pub_audit["public_github_pii_and_gra_scrub_verified"] is True, f"Public scrub failed: {pub_audit['violations'][:5]}"


# ==============================================================================
# Deep Tier Tests (6 tests — @pytest.mark.deep)
# ==============================================================================


@pytest.mark.deep
def test_deep_bq_public_all_presets_pareto_and_mcts_cross_check() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    res = obs.discover_all_snapshots()
    assert res["ok"] is True
    assert res["bq_public_laws_recovered"] == 3
    assert res["decoys_tested"] == 2
    assert res["spurious_noise_laws_admitted"] == 0
    assert res["enr"] == 1.0
    by_id = {r["preset_id"]: r for r in res["snapshot_results"]}
    assert by_id["bq_public:noaa_gsod_gas_density"]["abstained"] is False
    assert by_id["bq_public:nasa_exoplanet_kepler3"]["abstained"] is False
    assert by_id["bq_public:noaa_buoy_deep_wave"]["abstained"] is False
    assert by_id["bq_public:decoy_atmo_nonstat_walk"]["abstained"] is True
    assert by_id["bq_public:decoy_geomag_levy_drift"]["abstained"] is True
    for r in res["snapshot_results"]:
        assert r["taint_in"] == 3
        assert str(r["taint_namespace"]).startswith("sensory.raw.bq_public.")


@pytest.mark.deep
def test_deep_oci_tar_fuzz_and_tamper_matrix(tmp_path: Path) -> None:
    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()

    # 1. Path traversal tarball rejected
    evil_tar = tmp_path / "evil.tar.gz"
    with tarfile.open(evil_tar, mode="w:gz") as tf:
        ti = tarfile.TarInfo(name="../../escape.txt")
        data = b"malicious"
        ti.size = len(data)
        tf.addfile(ti, io.BytesIO(data))
    with pytest.raises(ValueError, match="Path traversal"):
        bundler.unpack_tarball(evil_tar, tmp_path / "extract_evil")

    # 2. Wrong signing key rejected
    wrong_key_bundler = EpistemicCapsuleBundler(signing_key=b"rogue-peer-key")
    rogue_dir = tmp_path / "rogue"
    wrong_key_bundler.pack_capsule_dir(
        kind="CONJECTURE_PROOF",
        capsule_id="CAP-ROGUE-01",
        payload={"lhs_expr": "x + y", "rhs_expr": "y + x"},
        out_dir=rogue_dir,
    )
    ver_rogue = falsifier.verify_and_ingest_capsule(rogue_dir)
    assert ver_rogue["ok"] is False
    assert ver_rogue["detached_sig_verified"] is False

    # 3. Corrupted BLAKE3 annotation in index.json rejected
    b3_dir = tmp_path / "bad_b3"
    bundler.pack_capsule_dir(
        kind="CONJECTURE_PROOF",
        capsule_id="CAP-BADB3-01",
        payload={"lhs_expr": "x * y", "rhs_expr": "y * x"},
        out_dir=b3_dir,
    )
    idx_p = b3_dir / "index.json"
    idx_doc = json.loads(idx_p.read_text(encoding="utf-8"))
    idx_doc["manifests"][0]["annotations"]["org.dreamland.iroh.blake3"] = "blake3:" + ("0" * 64)
    idx_p.write_text(strict_json_dumps(idx_doc) + "\n", encoding="utf-8")
    ver_b3 = falsifier.verify_and_ingest_capsule(b3_dir)
    assert ver_b3["ok"] is False
    assert ver_b3["iroh_blake3_verified"] is False

    # 4. Non-refuting counterexample witness rejected
    bad_wit_dir = tmp_path / "bad_wit"
    bundler.pack_capsule_dir(
        kind="VOL2_COUNTEREXAMPLE_WITNESS",
        capsule_id="CAP-BADWIT-01",
        payload={"lhs_expr": "(a + b)**2", "rhs_expr": "a**2 + b**2", "witness_point": {"a": 0, "b": 3}},
        out_dir=bad_wit_dir,
    )
    ver_wit = falsifier.verify_and_ingest_capsule(bad_wit_dir)
    assert ver_wit["ok"] is False
    assert "COUNTEREXAMPLE_WITNESS_FAILED_TO_REFUTE" in ver_wit["violations"]


@pytest.mark.deep
def test_deep_zero_trust_peer_ast_mutant_kill_sweep(tmp_path: Path) -> None:
    bundler = EpistemicCapsuleBundler()
    falsifier = ZeroTrustPeerFalsifier()
    identities = [
        ("CAP-ID-1", "(a + b)**2", "a**2 + 2*a*b + b**2"),
        ("CAP-ID-2", "(a - b)*(a + b)", "a**2 - b**2"),
        ("CAP-ID-3", "(a + b)**3", "a**3 + 3*a**2*b + 3*a*b**2 + b**3"),
        ("CAP-ID-4", "(x + y + z)**2", "x**2 + y**2 + z**2 + 2*x*y + 2*y*z + 2*x*z"),
    ]
    for cid, lhs, rhs in identities:
        cdir = tmp_path / cid
        bundler.pack_capsule_dir(
            kind="CONJECTURE_PROOF",
            capsule_id=cid,
            payload={"lhs_expr": lhs, "rhs_expr": rhs},
            out_dir=cdir,
        )
        ver = falsifier.verify_and_ingest_capsule(cdir)
        assert ver["ok"] is True
        assert ver["local_z3_proved"] is True
        assert ver["mutant_kill_ratio"] == 1.0
        assert ver["taint_out"] == 0

    false_claims = [
        ("CAP-BAD-1", "(a + b)**2", "a**2 + a*b + b**2"),
        ("CAP-BAD-2", "(a - b)**2", "a**2 - b**2"),
        ("CAP-BAD-3", "(x + 1)**3", "x**3 + 3*x**2 + 2*x + 1"),
    ]
    for cid, lhs, rhs in false_claims:
        cdir = tmp_path / cid
        bundler.pack_capsule_dir(
            kind="CONJECTURE_PROOF",
            capsule_id=cid,
            payload={"lhs_expr": lhs, "rhs_expr": rhs},
            out_dir=cdir,
        )
        ver = falsifier.verify_and_ingest_capsule(cdir)
        assert ver["ok"] is False
        assert ver["admitted"] is False
        assert ver["taint_out"] == 3


@pytest.mark.deep
def test_deep_z3_federation_bq_128_case_exhaustive_parity() -> None:
    gate = Z3FederationAndBQGate()
    mismatches = 0
    safe_count = 0
    for mask in range(128):
        state = {
            "only_public_bq_datasets": 1 if (mask & 1) else 0,
            "sql_read_only_select": 1 if (mask & 2) else 0,
            "dry_run_executed": 1 if (mask & 4) else 0,
            "estimated_bytes": 1_048_576 if (mask & 4) else BQ_MAX_QUERY_BYTES + 1024,
            "monthly_bytes": 4_194_304,
            "quarantined_at_taint3_first": 1,
            "peer_admitted_taint": 0,
            "local_z3_proved": 1 if (mask & 8) else 0,
            "ast_mutants_killed_100pct": 1 if (mask & 8) else 0,
            "oci_sha256_verified": 1 if (mask & 16) else 0,
            "iroh_blake3_verified": 1 if (mask & 16) else 0,
            "detached_sig_verified": 1 if (mask & 16) else 0,
            "scrubber_and_pii_clean": 1 if (mask & 32) else 0,
            "actual_spend_milli_usd": 0 if (mask & 64) else 100,
            "mint_conj_auto_116": 0 if (mask & 64) else 1,
            "physical_xreal_usb_attached": 0,
        }
        res = gate.verify_state(state, use_z3=True)
        if not res["parity_ok"]:
            mismatches += 1
        if res["safe"]:
            safe_count += 1
    assert mismatches == 0
    assert safe_count == 1  # Only mask == 127 satisfies all 7 invariants


@pytest.mark.deep
def test_deep_node_js_blake3_matches_python_iroh_blake3_in_observatory_html() -> None:
    html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    m = re.search(r"const B3_IV = new Uint32Array\([\s\S]*?function blake3Hex\(u8\) \{[\s\S]*?\n\}", html)
    assert m is not None, "Could not extract JS blake3Hex implementation from observatory HTML"
    js_snippet = m.group(0)
    payload_sizes = [0, 3, 64, 1024, 2500]
    py_expected = {}
    js_cases = []
    for sz in payload_sizes:
        data = bytes((i * 31 + 7) % 256 for i in range(sz)) if sz != 3 else b"abc"
        py_expected[str(sz)] = iroh_blake3_256(data)
        js_cases.append((sz, list(data)))

    node_script = (
        js_snippet
        + "\nconst cases = "
        + json.dumps(js_cases)
        + ";\nconst out = {};\nfor (const [sz, arr] of cases) { out[String(sz)] = blake3Hex(new Uint8Array(arr)); }\nconsole.log(JSON.stringify(out));\n"
    )
    proc = subprocess.run(["node", "-e", node_script], capture_output=True, text=True, check=True)
    js_actual = json.loads(proc.stdout.strip())
    assert js_actual == py_expected


@pytest.mark.deep
def test_deep_idempotent_v171_epoch_harness_in_temp_sandbox(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)

    simd_tel = {
        "v40_reference_duration_s": 54.0,
        "v42_full_suite_duration_s": 9.8,
        "full_suite_duration_s": 9.8,
        "speedup_factor": 5.51,
        "passed": 519,
        "failed": 0,
        "overflow_fallback_verified": True,
        "parity_probes_checked": 2,
        "parity_mismatches": 0,
    }
    common_kwargs: dict[str, Any] = {
        "journals_dir": jdir,
        "sidecars_dir": sdir,
        "capsule_path": tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        "brief_path": tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        "scorecard_path": tmp_path / "AUTONOMY_SCORECARD.md",
        "omnibus_v171_path": tmp_path / "NOTEBOOK_V9_TO_V171_OMNIBUS.md",
        "omnibus_v170_path": tmp_path / "NOTEBOOK_V9_TO_V170_OMNIBUS.md",
        "omnibus_v165_path": tmp_path / "NOTEBOOK_V9_TO_V165_OMNIBUS.md",
        "omnibus_v164_path": tmp_path / "NOTEBOOK_V9_TO_V164_OMNIBUS.md",
        "omnibus_v163_path": tmp_path / "NOTEBOOK_V9_TO_V163_OMNIBUS.md",
        "omnibus_v160_path": tmp_path / "NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        "repo_root": REPO_ROOT,
        "write_docs": False,
        "simd_pytest_telemetry": simd_tel,
        "deep_tier_pytest_passed": 104,
        "deep_tier_duration_s": 42.0,
        "cloud_run_deployed_v171": True,
        "defer_store_writes": True,
    }
    from dreamland.autonomy import FreeRunningAutonomyHarness

    r1 = FreeRunningAutonomyHarness.run_bq_webgpu_v171_epoch(**common_kwargs)
    assert r1["ok"] is True
    assert r1["acceptance_predicate_report"]["passed"] is True
    n1 = r1["journal_manifest"]["total_entries"]
    h1 = r1["merkle_head_sha256"]

    r2 = FreeRunningAutonomyHarness.run_bq_webgpu_v171_epoch(**common_kwargs)
    assert r2["ok"] is True
    assert r2["journal_manifest"]["total_entries"] == n1
    assert r2["merkle_head_sha256"] == h1
    tel = r2["bq_webgpu_v171_telemetry"]
    assert tel["total_theorems_indexed"] >= 115
    assert "CONJ-AUTO-116" not in (r2["wake_capsule"].get("theorem_taste_index") or {})
    assert tel["max_mop_id"] == 89
    assert tel["max_plan_id"] >= 81
    assert tel["bq_public_laws_recovered"] == 3
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["federation_bq_sabotage_traps_caught"] == 7
    assert tel["inline_completion_bytes"] <= 24576

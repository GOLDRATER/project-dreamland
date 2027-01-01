"""Project Dreamland v19.3.0 — Tile 5.1 Exogenous Deep-Astronomy 2-Shard L4 Flight Tests (PLAN-98)."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.bq_public_observatory import (
    BQ_MAX_QUERY_BYTES,
    EXO_ASTRO_PRESETS,
    OBSERVATORY_VERSION,
    WISE_MEP_UNPRUNED_BYTES,
    BigQueryPublicObservatory,
    load_bq_public_snapshot_anonymized,
)
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.egraph_canonicalizer import TypedEgglogCanonicalizer
from dreamland.exo_astronomy_l4_collider import (
    AstroLogSymplecticDistiller,
    ExoAstronomyCatalogHarvester,
    LutzKelkerParallaxIntervalGuard,
    MultiWindowNyquistVilleGate,
    SymplecticYoshida4RelativisticIntegrator,
    TruncatedStratumInvarianceGate,
    Z3ExoAstronomySaboteurGate,
    bundle_and_verify_exo_astronomy_capsules,
    promote_exo_astro_v193_theorems,
    run_exo_astronomy_mutant_kill_audit,
    run_exo_astronomy_v193_audit,
)
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    read_latest_exo_astro_l4_flight_receipt,
)
from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor
from dreamland.lean4_proof_kernel import (
    Lean4ConstructiveKernel,
    verify_import_dreamland_under_250ms,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_version_and_pyproject_v193() -> None:
    assert VERSION == "23.2.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "23.2.0"' in pp
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_import_dreamland_under_250ms_v193() -> None:
    imp = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert imp["ok"] is True
    assert imp["import_ms"] < 250.0


def test_bq_observatory_v2_blocks_unpruned_1p36tb_wise_mep() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    assert OBSERVATORY_VERSION == "2.0.0"
    assert obs.version == "2.0.0"
    bad_sql = "SELECT ra, dec, w1mpro FROM `bigquery-public-data.wise_all_sky_data_release.mep_wise` LIMIT 50"
    guard = obs.validate_astronomy_htm_partition_guard(bad_sql)
    assert guard["ok"] is False
    assert int(guard["estimated_unpruned_bytes"]) == WISE_MEP_UNPRUNED_BYTES
    pre = obs.dry_run_preflight(bad_sql, simulated_bytes=1_024)
    assert pre["permitted"] is False
    assert "BQ_DRY_RUN_50MIB_CEILING_EXCEEDED" in pre["violations"]


def test_bq_observatory_v2_allows_htm_pruned_under_50mib() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    good_sql = (
        "SELECT ra, dec, w1mpro FROM `bigquery-public-data.wise_all_sky_data_release.mep_wise` "
        "WHERE htmid BETWEEN 12000 AND 12064 LIMIT 50"
    )
    guard = obs.validate_astronomy_htm_partition_guard(good_sql)
    assert guard["ok"] is True
    pre = obs.dry_run_preflight(good_sql, simulated_bytes=BQ_MAX_QUERY_BYTES // 4)
    assert pre["permitted"] is True
    assert pre["dry_run_executed"] is True


def test_bq_snapshots_manifest_12_entries_sha256_and_blake3() -> None:
    obs = BigQueryPublicObservatory(repo_root=REPO_ROOT)
    rep = obs.verify_manifest()
    assert rep["ok"] is True
    assert int(rep["file_count"]) >= 12
    assert int(rep["blake3_checked_count"]) >= 12
    snap = load_bq_public_snapshot_anonymized("exo_astro:nasa_exoplanet_generalized_kepler3", repo_root=REPO_ROOT)
    assert snap["taint_level"] == 3
    assert set(snap["columns"].keys()) >= {"col_0", "col_1", "col_2"}


def test_harvester_recovers_5_laws_and_shatters_mirages() -> None:
    harv = ExoAstronomyCatalogHarvester(repo_root=REPO_ROOT, seed=20261930).run_ten_dataset_discovery_sweep()
    assert harv["ok"] is True
    assert harv["exogenous_astro_laws_recovered"] == 5
    assert harv["astrophysical_mirage_decoys_shattered"] >= 4
    assert harv["spurious_noise_laws_admitted"] == 0
    assert harv["enr"] == 1.0
    assert harv["wise_htm_50mib_unclustered_1p36tb_trap_blocked"] is True
    assert harv["malmquist_and_nyquist_mirages_rejected"] is True
    assert harv["biba_taint3_core_writes_blocked"] == 7
    assert harv["tap_endpoints"]["live_network_used"] is False


def test_malmquist_truncated_stratum_gate_shatters_bias() -> None:
    s = load_bq_public_snapshot_anonymized("exo_astro:decoy_malmquist_flux_truncation", repo_root=REPO_ROOT)
    res = TruncatedStratumInvarianceGate().evaluate(
        s["columns"]["col_0"],
        s["columns"]["col_1"],
        s["columns"]["col_2"],
        s["columns"]["col_3"],
    )
    assert res["abstained"] is True
    assert res["naive_loglog_r2"] > 0.85
    assert res["volume_complete_r2"] < 0.12


def test_sidereal_nyquist_multi_window_ville_gate_rejects_alias() -> None:
    s = load_bq_public_snapshot_anonymized("exo_astro:decoy_nyquist_sidereal_alias", repo_root=REPO_ROOT)
    res = MultiWindowNyquistVilleGate().evaluate(
        s["columns"]["col_0"],
        s["columns"]["col_1"],
        s["columns"]["col_2"],
        s["columns"]["col_3"],
        s["columns"]["col_4"],
    )
    assert res["abstained"] is True
    assert res["nyquist_alias_detected"] is True
    assert res["holdout_window_r2"] < 0.35
    assert res["cross_window_phase_coherence"] < 0.0
    assert res["ville_holdout_log_wealth_bits"] < 0.0


def test_astro_log_symplectic_distiller_taint3_to_0_firewall() -> None:
    from dreamland.deep_latent_distiller import AstroLogSymplecticDistiller as ReExported

    assert ReExported is AstroLogSymplecticDistiller
    fw = AstroLogSymplecticDistiller().run_taint3_neural_mirage_firewall_audit(repo_root=REPO_ROOT)
    assert fw["ok"] is True
    assert fw["log_symplectic_neural_distiller_taint3_to_0_verified"] is True
    assert fw["neural_mirages_admitted_to_taint0"] == 0
    assert fw["kepler3_log_svd"]["ok"] is True
    assert fw["kepler3_log_svd"]["snapped_exponents"] == [3, -1, -2]
    assert fw["kepler3_log_svd"]["dynamic_range_ratio"] > 1e3
    assert fw["kepler3_10pow9_wide_range_log_svd"]["ok"] is True
    assert fw["kepler3_10pow9_wide_range_log_svd"]["snapped_exponents"] == [3, -1, -2]
    assert fw["kepler3_10pow9_wide_range_log_svd"]["dynamic_range_ratio"] >= 1e9


def test_lutz_kelker_outward_rounded_u95_guardband() -> None:
    g = LutzKelkerParallaxIntervalGuard()
    ok_res = g.invert_parallax_arcsec(0.10, 0.004)
    hi_sig = g.invert_parallax_arcsec(0.01, 0.008)
    neg_p = g.invert_parallax_arcsec(-0.002, 0.005)
    assert ok_res["abstained"] is False
    assert hi_sig["abstained"] is True
    assert neg_p["abstained"] is True
    assert ok_res["distance_interval_pc"][0] < ok_res["distance_interval_pc"][1]


def test_lean4_conj126_conj127_and_egglog_zero_sorry() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p126 = lk.prove_lrl_orthogonality_and_energy_syzygy_conj126()
    p127 = lk.prove_celestial_s2_cayley_chord_and_parallax_stereo_conj127()
    assert p126["ok"] is True and p126["sorry_axioms_admitted"] == 0
    assert p127["ok"] is True and p127["sorry_axioms_admitted"] == 0
    eg = TypedEgglogCanonicalizer().saturate_four_sorts()
    assert eg["ok"] is True


def test_z3_exo_astro_saboteur_gate_9_traps() -> None:
    rep = Z3ExoAstronomySaboteurGate().run_sabotage_trap_suite()
    assert rep["ok"] is True
    assert rep["astro_z3_traps_caught"] >= 9
    assert rep["z3_python_parity_100pct"] is True


def test_oci_iroh_blake3_astro_capsules_verified() -> None:
    caps = bundle_and_verify_exo_astronomy_capsules()
    assert caps["ok"] is True
    assert caps["oci_iroh_blake3_astro_capsules_verified"] is True


def test_exo_astro_v193_audit_cached_ok() -> None:
    aud = run_exo_astronomy_v193_audit(REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["version"] == "19.3.0"
    assert aud["exogenous_astro_laws_recovered"] == 5
    assert aud["astrophysical_mirage_decoys_shattered"] >= 4
    assert aud["spurious_noise_laws_admitted"] == 0
    assert aud["astro_z3_traps_caught"] >= 9
    assert aud["astro_mutant_kill_ratio"] == 1.0
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["sorry_axioms_admitted"] == 0
    assert len(EXO_ASTRO_PRESETS) >= 7


def test_zero_refresh_at_dream_and_bus_exo_astro_routes() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    aud = svc.call_tool("dream", {"mode": "BQ_PUBLIC_OBSERVATORY", "action": "EXO_ASTRO_AUDIT"})
    assert aud["ok"] is True and aud["overlay_mutated"] is False and aud["dream_tool_count"] == 10
    rd1 = svc.call_tool("dream", {"mode": "PUBSUB_SLEEP_JOBS", "action": "READ_LATEST_EXO_ASTRO_L4_FLIGHT"})
    assert rd1["ok"] is True and rd1["overlay_mutated"] is False and rd1["at_dream_direct_exo_astro_read_verified"] is True
    rd2 = svc.call_tool("dream_work_order_bus", {"action": "READ_LATEST_EXO_ASTRO_L4_FLIGHT"})
    assert rd2["ok"] is True and rd2["at_dream_direct_exo_astro_read_verified"] is True and rd2["overlay_mutated"] is False
    rd3 = svc.call_tool("dream_wake_recall", {"query": "exo astronomy", "action": "READ_LATEST_EXO_ASTRO_L4_FLIGHT"})
    assert rd3["ok"] is True and rd3["overlay_mutated"] is False
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_health_console_sse_and_observatory_panel10_strict_textcontent() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=store)
    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "23.2.0"
    assert hd["tile51_astro_v193_ready"] is True
    assert hd["tile51_astro_v193_telemetry"]["conj_auto_116_reserved_unminted"] is True

    con = client.get("/console")
    assert con.status_code == 200
    assert "tile51-astro-v193-badge" in con.text
    assert "tile51-astro-v193-card" in con.text

    sse = client.get("/console/events?max_events=1")
    assert sse.status_code == 200
    assert "event: tile51_astro_v193_telemetry" in sse.text

    obs_html = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "panel-tile51-exo-astro-l4-flight" in obs_html
    assert "btn-exo-astro-sample" in obs_html
    assert "btn-exo-astro-fetch" in obs_html
    assert "exo-astro-kv" in obs_html
    assert "innerHTML" not in obs_html


def test_deploy_dream_sleep_job_exo_astro_dry_run() -> None:
    proc = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--exo-astro-flight",
            "--tasks",
            "2",
            "--parallelism",
            "2",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "dream-l4-sleep-job:v23.2.0" in proc.stdout
    assert "--action=run-exo-astro-flight" in proc.stdout
    assert "--tasks=2" in proc.stdout
    assert "--parallelism=2" in proc.stdout


def test_dream_bus_write_read_exo_astro_receipt_generation_cached() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    sample = {
        "schema": "dreamland.lab_nerve.latest_exo_astro_l4_flight_receipt.v193",
        "plan_id": "PLAN-98",
        "version": "19.3.0",
        "run_id": "EXO-ASTRO-CACHE-TEST",
        "shards_reconciled": 2,
        "task_count": 2,
        "total_orbital_worlds": 32768,
        "flight_settled_usd": 0.04,
        "active_escrow_reserved_usd": 0.0,
        "conj_auto_116_reserved_unminted": True,
    }
    w = bus.write_exo_astro_l4_flight_receipt(sample, local_path=None)
    assert w["ok"] is True and w["latest_generation"] > 0
    doc1, g1 = bus.read_latest_exo_astro_l4_flight_receipt(local_fallback_path=None)
    doc2, g2 = bus.read_latest_exo_astro_l4_flight_receipt(local_fallback_path=None)
    assert doc1 is not None and doc2 is not None
    assert g1 == g2 == w["latest_generation"]
    assert doc1["run_id"] == "EXO-ASTRO-CACHE-TEST"


@pytest.mark.deep
def test_deep_yoshida4_32768_worlds_and_1pn_precession() -> None:
    res = SymplecticYoshida4RelativisticIntegrator().integrate_worlds(
        num_worlds=32768,
        steps=64,
        use_jax=False,
        seed=193,
    )
    assert res["ok"] is True
    assert res["num_worlds"] == 32768
    assert res["tf32_banned"] is True
    assert res["jax_default_matmul_precision"] == "highest"
    assert res["euler_to_yoshida4_drift_ratio"] > 100.0
    assert res["pn1_precession_rel_err_median"] < 0.05


@pytest.mark.deep
def test_deep_exo_astro_9_of_9_mutant_kill_audit() -> None:
    rep = run_exo_astronomy_mutant_kill_audit()
    assert rep["ok"] is True
    assert rep["mutants_killed"] == rep["mutants_total"] >= 9
    assert rep["astro_mutant_kill_ratio"] == 1.0


@pytest.mark.deep
def test_deep_promote_conj_auto_126_and_127_keeping_116_unminted() -> None:
    from dreamland.daemon import IncubationDaemon

    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    promo = promote_exo_astro_v193_theorems(library=daemon.library, existing_theorems=daemon.endogenous_theorems)
    assert promo["ok"] is True
    assert promo["conj_auto_116_reserved_unminted"] is True
    assert promo["sorry_axioms_admitted"] == 0
    total = len(daemon.endogenous_theorems) + len(promo["new_theorems"])
    assert total >= 126
    if not promo["already_promoted"]:
        assert promo["promoted_theorem_ids"] == ["CONJ-AUTO-126", "CONJ-AUTO-127"]


@pytest.mark.deep
def test_deep_two_shard_exo_astro_flight_inmemory_gcs() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=store)
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=store, governor=gov)
    rec = runner.run_exo_astro_sharded_l4_flight(
        run_id="EXO-ASTRO-TEST-DEEP",
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        persist_gcs=True,
        is_self_check=False,
        local_receipt_path=None,
    )
    assert rec["ok"] is True
    assert rec["shards_reconciled"] == 2
    assert rec["total_fuzz_crashes"] == 0
    assert rec["exogenous_astro_laws_recovered"] == 5
    assert rec["spurious_noise_laws_admitted"] == 0
    assert rec["xla_gcs_cache_sync_verified"] is True
    assert rec["pty_ring_terminal_quiescent_sealed"] is True
    assert rec["active_escrow_reserved_usd"] == 0.0
    assert rec["receipt_bytes"] <= 24_576
    assert rec["conj_auto_116_reserved_unminted"] is True
    rd = read_latest_exo_astro_l4_flight_receipt(store=store, repo_root=REPO_ROOT, local_fallback_path=None)
    assert rd["found"] is True and rd["latest_exo_astro_l4_flight_receipt"]["run_id"] == "EXO-ASTRO-TEST-DEEP"


@pytest.mark.deep
def test_deep_cli_exo_astro_flight_json() -> None:
    p1 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "exo-astro-flight", "--action", "audit", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert p1.returncode == 0
    d1 = json.loads(p1.stdout)
    assert d1["ok"] is True and d1["astro_z3_traps_caught"] >= 9
    p2 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "exo-astro-flight", "--action", "flight", "--scale", "smoke", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert p2.returncode == 0
    d2 = json.loads(p2.stdout)
    assert d2["ok"] is True and d2["shards_reconciled"] == 2


@pytest.mark.deep
def test_deep_drive_feed_v193_markdown_scrubbed() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("sync_feed", REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        exo_astro_flight_receipt={
            "run_id": "EXO-ASTRO-FEED-TEST",
            "shards_reconciled": 2,
            "task_count": 2,
            "total_orbital_worlds": 32768,
            "total_dpp_branches": 256,
            "total_fuzz_inputs_tested": 262144,
            "total_fuzz_crashes": 0,
            "exogenous_astro_laws_recovered": 5,
            "astrophysical_mirage_decoys_shattered": 5,
            "flight_settled_usd": 0.05,
            "xla_gcs_cache_sync_verified": True,
            "all_shards_nvidia_l4_attested": True,
        },
    )
    assert "v19.3.0" in md and "EXO-ASTRO-FEED-TEST" in md and "CONJ-AUTO-126..127" in md and "CONJ-AUTO-116" in md


@pytest.mark.deep
def test_deep_run_tile51_astro_v193_epoch_31_predicates_and_idempotence(tmp_path: pathlib.Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_dst = tmp_path / "journals"
    s_dst = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", j_dst)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", s_dst)
    kwargs = dict(
        journals_dir=j_dst,
        sidecars_dir=s_dst,
        capsule_path=tmp_path / "cap.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        delta_v180_v193_path=tmp_path / "delta.md",
        omnibus_v193_path=tmp_path / "omni.md",
        morning_postcard_path=tmp_path / "postcard.json",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        flight_settled_usd=0.05,
        active_escrow_reserved_usd=0.0,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v193=True,
        cloud_run_revision="dream-mcp-cortex-00042-test",
        simd_pytest_telemetry={"passed": 736, "failed": 0, "full_suite_duration_s": 13.0},
        deep_tier_pytest_passed=186,
        deep_tier_duration_s=80.0,
    )
    r1 = FreeRunningAutonomyHarness.run_tile51_astro_v193_epoch(**kwargs)
    assert r1["ok"] is True
    assert r1["acceptance_predicate_report"]["checked_count"] == 31
    assert r1["acceptance_predicate_report"]["passed"] is True
    assert r1["tile51_astro_v193_telemetry"]["total_theorems_indexed"] >= 126
    assert r1["tile51_astro_v193_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert r1["tile51_astro_v193_telemetry"]["unique_meta_operators_exported"] is True
    assert r1["tile51_astro_v193_telemetry"]["placeholder_recorded_witness_count"] == 0
    count_after_1 = r1["journal_manifest"]["total_entries"]

    r2 = FreeRunningAutonomyHarness.run_tile51_astro_v193_epoch(**kwargs)
    assert r2["ok"] is True
    assert r2["journal_manifest"]["total_entries"] == count_after_1
    assert r2["merkle_head_sha256"] == r1["merkle_head_sha256"]

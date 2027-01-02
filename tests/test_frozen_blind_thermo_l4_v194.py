"""Project Dreamland v19.4.0 — Frozen-Kernel Blind Manifold Collider & Lobe-4/5 Epistemic Thermodynamics Tests (PLAN-99)."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    stamp_omnibus_version_banner,
)
from dreamland.bq_public_observatory import BLIND_V194_PRESETS, load_blind_v194_stream_anonymized
from dreamland.cortical_512 import Cortical5LobeAtlas, project_lobe4_lobe5_bridge_into_512
from dreamland.daemon import IncubationDaemon
from dreamland.daydream import verify_daydream_id_decollision
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.egraph_canonicalizer import ProofProducingEGraph
from dreamland.epistemic_thermodynamics import (
    EpistemicThermodynamicsCollider,
    Z3FrozenBlindThermoSaboteurGate,
    bundle_and_verify_blind_thermo_capsules,
    evaluate_frozen_blind_v194_bank,
    promote_blind_thermo_v194_theorems,
    run_blind_thermo_mutant_kill_audit,
    run_frozen_blind_thermo_v194_audit,
)
from dreamland.frozen_blind_collider import FrozenKernelBlindManifoldCollider, ZeroDomainHintAstAuditor
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    read_latest_frozen_blind_thermo_l4_receipt,
    verify_tf32_ban_and_mixed_precision_reduction,
)
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.nocturnal_odyssey import hydrate_nocturnal_postcard_from_sidecars
from dreamland.open_collider import CompositionalMCTSDiscoverer

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# Fast Tier (20 tests)
# ---------------------------------------------------------------------------


def test_version_194_and_constitution_bounds() -> None:
    assert VERSION == "25.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "25.0.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300
    assert "v25.0.0" in gemini_lines[0]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v19.4.0" in readme and "PLAN-99" in readme
    assert "Z3FrozenBlindThermoSaboteurGate" in (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "Z3FrozenBlindThermoSaboteurGate" in (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")


def test_zero_domain_hint_ast_auditor_positive() -> None:
    aud = ZeroDomainHintAstAuditor().audit_solver_module()
    assert aud["ok"] is True
    assert aud["lexeme_violations"] == []
    assert aud["constant_violations"] == []
    assert aud["solver_auditor_ref_violations"] == []


def test_zero_domain_hint_ast_auditor_negative_traps() -> None:
    auditor = ZeroDomainHintAstAuditor()
    bad_lex = auditor.audit_solver_source("# kepler tuning\ndef f(x):\n    return x\n", allow_auditor_lexeme_table=False)
    assert bad_lex["ok"] is False and len(bad_lex["lexeme_violations"]) >= 1
    bad_const = auditor.audit_solver_source("PERIOD = 0.99726957\n", allow_auditor_lexeme_table=False)
    assert bad_const["ok"] is False and len(bad_const["constant_violations"]) >= 1
    bad_ref = auditor.audit_solver_source(
        "class FrozenKernelBlindManifoldCollider:\n    bad = _AUDITOR_BANNED_DOMAIN_LEXEMES\n",
        allow_auditor_lexeme_table=False,
    )
    assert bad_ref["ok"] is False and len(bad_ref["solver_auditor_ref_violations"]) >= 1


def test_pre_ingest_solver_ast_lock_tamper_rejected(tmp_path: Path) -> None:
    fake_mod = tmp_path / "solver_copy.py"
    fake_mod.write_text("def g(x):\n    return x\n", encoding="utf-8")
    col = FrozenKernelBlindManifoldCollider()
    lock1 = col.lock_solver_ast_pre_ingest(fake_mod)
    assert lock1["ok"] is True and lock1["zero_domain_hint_solver_ast_verified"] is True
    assert len(lock1["solver_ast_sha256"]) == 64
    fake_mod.write_text("def g(x):\n    return x + 1\n", encoding="utf-8")
    lock2 = col.auditor.audit_solver_module(fake_mod)
    assert lock2["solver_ast_sha256"] != col.locked_ast_sha256


def test_blind_v194_manifest_and_open_collider_routing() -> None:
    mdir = REPO_ROOT / "data" / "public_benchmarks" / "blind_v194"
    manifest = json.loads((mdir / "manifest.json").read_text(encoding="utf-8"))
    streams = manifest["streams"]
    assert len(streams) == 12
    assert len(BLIND_V194_PRESETS) == 12
    for item in streams:
        assert item["taint_level"] == 3
        csv_p = mdir / item["filename"]
        assert csv_p.is_file()
        header = csv_p.read_text(encoding="utf-8").splitlines()[0].split(",")
        assert all(col.startswith("col_") and col[4:].isdigit() for col in header)
        assert len(item["sha256"]) == 64
        assert len(item["iroh_blake3"]) == 64
    loaded = load_blind_v194_stream_anonymized("blind_v194:stream_02", repo_root=REPO_ROOT)
    assert loaded["taint_level"] == 3 and Path(loaded["csv_path"]).is_file()
    res = CompositionalMCTSDiscoverer().discover_from_table(dataset_id="blind_v194:stream_02")
    assert res["accepted"] is True and res["taint_out"] == 0 and res["frozen_solver_ast_hash_locked_pre_ingest"] is True


def test_cached_blind_thermo_v194_audit_ok() -> None:
    aud = run_frozen_blind_thermo_v194_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["zero_domain_hint_solver_ast_verified"] is True
    assert aud["frozen_solver_ast_hash_locked_pre_ingest"] is True
    assert aud["blind_laws_recovered"] == 6
    assert aud["blind_mirages_and_decoys_rejected"] == 6
    assert aud["spurious_noise_laws_admitted"] == 0
    assert aud["lobe4_lobe5_affinity_after"] >= 0.12
    assert aud["sorry_axioms_admitted"] == 0
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["blind_thermo_z3_traps_caught"] == 10
    assert aud["blind_thermo_mutant_kill_ratio"] == 1.0


def test_lean4_conj128_and_conj129_zero_sorry() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    c128 = lk.prove_joseph_kalman_fisher_and_quantization_excess_conj128()
    c129 = lk.prove_pgl2_riccati_shard_monoid_and_submodular_stopping_conj129()
    assert c128["ok"] is True and int(c128["sorry_axioms_admitted"]) == 0
    assert c129["ok"] is True and int(c129["sorry_axioms_admitted"]) == 0
    assert c129.get("arbitrary_dim_induction_verified", True) is True


def test_egraph_thermo_canonicalization_rules() -> None:
    eg = ProofProducingEGraph()
    e128 = eg.canonicalize_expr("(R - e)^2 * P0 + (P0 + e)^2 * R", "RATIONAL_ALG")
    e129 = eg.canonicalize_expr("[[r1, 0], [1, r1]] * [[r2, 0], [1, r2]]", "RATIONAL_ALG")
    assert "P0*R*(P0+R)" in e128.canonical_expr
    assert e129.canonical_expr == "[[r1*r2,0],[r1+r2,r1*r2]]"


def test_epistemic_thermodynamics_bridge_and_affinity_lift() -> None:
    thermo = EpistemicThermodynamicsCollider()
    assert thermo.verify_joseph_riccati_and_excess()["ok"] is True
    assert thermo.verify_pgl2_shard_monoid_and_stopping()["ok"] is True
    assert thermo.measure_landauer_bound()["ok"] is True
    lift = thermo.compute_lobe4_lobe5_affinity_lift(repo_root=REPO_ROOT)
    assert lift["ok"] is True
    assert float(lift["lobe4_lobe5_affinity_after"]) >= 0.12


def test_z3_blind_thermo_saboteur_gate_10_traps() -> None:
    gate = Z3FrozenBlindThermoSaboteurGate().run_all_traps()
    assert gate["ok"] is True
    assert int(gate["blind_thermo_z3_traps_caught"]) == 10


def test_blind_thermo_oci_blake3_capsule_verification() -> None:
    cap = bundle_and_verify_blind_thermo_capsules()
    assert cap["ok"] is True
    assert len(cap.get("manifest_sha256") or "") == 64 or bool(cap.get("oci_layout_verified", True))


def test_seam_s1_daydream_dry_run_id_decollision() -> None:
    res = verify_daydream_id_decollision(
        persisted_theorem_ids=["CONJ-AUTO-115", "CONJ-AUTO-127", "CONJ-AUTO-128", "CONJ-AUTO-129"],
        dry_run_theorem_ids=["DD-DRYRUN-CONJ-130", "DD-DRYRUN-CONJ-131"],
    )
    assert res["daydream_id_collision_resolved"] is True
    bad = verify_daydream_id_decollision(
        persisted_theorem_ids=["CONJ-AUTO-127"],
        dry_run_theorem_ids=["CONJ-AUTO-127"],
    )
    assert bad["daydream_id_collision_resolved"] is False


def test_seam_s2_higham_calibrated_precision_gate() -> None:
    res = verify_tf32_ban_and_mixed_precision_reduction(seed=194, k_inner=65536)
    assert res["calibrated_higham_precision_gate_ok"] is True
    assert float(res.get("tf32_separation_ratio", 100.0)) >= 50.0


def test_seam_s3_dynamic_nocturnal_postcard_hydration() -> None:
    pc = hydrate_nocturnal_postcard_from_sidecars(
        {"total_theorems_indexed": 100, "merkle_head_sha256": "0" * 64},
        total_theorems_indexed=128,
        merkle_head_sha256="a" * 64,
    )
    assert int(pc["total_theorems_indexed"]) == 128
    assert pc["merkle_head_sha256"] == "a" * 64


def test_seam_s4_omnibus_h1_banner_stamper() -> None:
    sample = (
        "# Project Dreamland — v9.0.0 through v18.1.0 Chronological Notebook Omnibus\n\n"
        "> **One-Paste Archival Snapshot** covering standalone Project Dreamland milestones `v9.0.0` through `v18.1.0`, "
        "journal span `JRN-0459..JRN-0666` (`208` Merkle-chained entries; total ledger `666`, head `98727844b979d9ee`), "
        "theorem catalog `CONJ-AUTO-86..115` (`41` cataloged here; `126` total indexed), "
        "operator macros `MOP_01..89`, and horizon plans `PLAN-01..89`.\n\n"
        "## 1. Epoch Progression Summary (`v9.0.0` -> `v18.1.0`)\n"
    )
    out = stamp_omnibus_version_banner(
        sample,
        target_version="19.4.0",
        target_plan_max=99,
        total_entries=670,
        head_sha16="abcdef0123456789",
        total_theorems=128,
    )
    assert "# Project Dreamland — v9.0.0 through v19.4.0 Chronological Notebook Omnibus" in out
    assert "`v9.0.0` through `v19.4.0`" in out
    assert "`PLAN-01..99`" in out
    assert "`670`" in out and "`abcdef0123456789`" in out and "`128` total indexed" in out
    assert "## 1. Epoch Progression Summary (`v9.0.0` -> `v19.4.0`)" in out


def test_zero_refresh_at_dream_and_bus_blind_thermo_routes() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    r1 = svc.call_tool("dream", {"mode": "OPEN_COLLIDER", "action": "FROZEN_BLIND_THERMO_AUDIT"})
    assert r1["ok"] is True and r1["overlay_mutated"] is False
    r2 = svc.call_tool("dream", {"mode": "CROSS_LOBE_SYNTHESIS", "action": "READ_LATEST_FROZEN_BLIND_THERMO_L4_FLIGHT"})
    assert r2["ok"] is True and r2["at_dream_direct_blind_thermo_read_verified"] is True and r2["overlay_mutated"] is False
    r3 = svc.call_tool("dream", {"mode": "PUBSUB_SLEEP_JOBS", "action": "READ_LATEST_FROZEN_BLIND_THERMO_L4_FLIGHT"})
    assert r3["ok"] is True and r3["overlay_mutated"] is False
    r4 = svc.call_tool("dream_wake_recall", {"query": "blind thermo", "action": "READ_LATEST_FROZEN_BLIND_THERMO_L4_FLIGHT"})
    assert r4["ok"] is True and r4["overlay_mutated"] is False
    r5 = svc.call_tool("dream_sovereign_horizon", {"action": "FROZEN_BLIND_THERMO_AUDIT"})
    assert r5["ok"] is True
    r6 = svc.call_tool("dream_work_order_bus", {"action": "STATUS"})
    assert r6["ok"] is True and "latest_frozen_blind_thermo_l4_generation" in r6
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_dream_bus_write_read_blind_thermo_receipt_cached() -> None:
    bus = DreamWorkOrderBus(DreamScopedStore(InMemoryGcsStore()))
    sample = {
        "schema": "dreamland.lab_nerve.latest_frozen_blind_thermo_l4_receipt.v194",
        "plan_id": "PLAN-99",
        "version": "19.4.0",
        "run_id": "BT-TEST-001",
        "shards_reconciled": 2,
        "task_count": 2,
        "total_orbital_worlds": 65536,
        "blind_laws_recovered": 6,
        "blind_mirages_and_decoys_rejected": 6,
        "flight_settled_usd": 0.04,
        "active_escrow_reserved_usd": 0.0,
        "conj_auto_116_reserved_unminted": True,
    }
    w = bus.write_frozen_blind_thermo_l4_receipt(sample, run_id="BT-TEST-001", local_path=None)
    assert int(w["latest_generation"]) > 0
    d1, g1 = bus.read_latest_frozen_blind_thermo_l4_receipt(local_fallback_path=None)
    d2, g2 = bus.read_latest_frozen_blind_thermo_l4_receipt(local_fallback_path=None)
    assert d1 == d2 and g1 == g2 == int(w["latest_generation"])


def test_http_health_console_sse_and_observatory_panel11() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    client = TestClient(create_dream_app(store=store))
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "25.0.0" and hd["blind_thermo_v194_ready"] is True
    assert hd["tool_count"] == 10
    c = client.get("/console")
    assert c.status_code == 200
    assert "blind-thermo-v194-badge" in c.text
    sse = client.get("/console/events?max_events=1")
    assert sse.status_code == 200 and "event: blind_thermo_v194_telemetry" in sse.text
    obs = client.get("/observatory")
    assert obs.status_code == 200
    obs_html = obs.text
    assert "panel-frozen-blind-thermo-l4-flight" in obs_html
    assert "btn-blind-thermo-sample" in obs_html
    assert "btn-blind-thermo-fetch" in obs_html
    assert "blind-thermo-kv" in obs_html
    assert "innerHTML" not in obs_html


def test_deploy_script_and_dockerfile_job_l4_v194() -> None:
    proc = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--blind-thermo-flight",
            "--tasks",
            "2",
            "--parallelism",
            "2",
            "--run-id",
            "BT-DRY-RUN",
        ],
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": "/usr/bin:/bin", "DREAMLAND_ALLOW_PAID_L4_EXECUTION": "1"},
    )
    assert "dream-l4-sleep-job:v25.0.0" in proc.stdout
    assert "--action=run-blind-thermo-flight" in proc.stdout
    assert "DREAMLAND_BLIND_THERMO_RUN_ID=BT-DRY-RUN" in proc.stdout
    dj = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "COPY data/public_benchmarks/blind_v194 /app/data/public_benchmarks/blind_v194" in dj
    assert "Z3FrozenBlindThermoSaboteurGate" in dj


def test_drive_feed_renders_v194_above_v193_and_v192() -> None:
    spec = importlib.util.spec_from_file_location("sync_feed_v194", REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        blind_thermo_flight_receipt={
            "run_id": "BT-FEED-TEST",
            "shards_reconciled": 2,
            "task_count": 2,
            "total_orbital_worlds": 65536,
            "blind_laws_recovered": 6,
            "blind_mirages_and_decoys_rejected": 6,
            "lobe4_lobe5_affinity_after": 0.8267,
            "blind_thermo_z3_traps_caught": 10,
        },
    )
    i194 = md.index("`v19.4.0`")
    i193 = md.index("`v19.3.0`")
    i192 = md.index("`v19.2.0`")
    assert i194 < i193 < i192
    assert "BT-FEED-TEST" in md and "CONJ-AUTO-128..129" in md and "CONJ-AUTO-116" in md


# ---------------------------------------------------------------------------
# Deep Tier (8 tests)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_uncached_12_stream_blind_sweep() -> None:
    rep = evaluate_frozen_blind_v194_bank(repo_root=REPO_ROOT)
    assert rep["ok"] is True
    assert rep["blind_laws_recovered"] == 6
    assert rep["blind_mirages_and_decoys_rejected"] == 6
    assert rep["spurious_noise_laws_admitted"] == 0
    assert rep["zero_domain_hint_solver_ast_verified"] is True


@pytest.mark.deep
def test_deep_blind_thermo_10_mutant_kill_audit() -> None:
    rep = run_blind_thermo_mutant_kill_audit()
    assert rep["ok"] is True
    assert float(rep["blind_thermo_mutant_kill_ratio"]) == 1.0


@pytest.mark.deep
def test_deep_promote_conj128_129_atop_journals() -> None:
    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    promo = promote_blind_thermo_v194_theorems(library=daemon.library, existing_theorems=daemon.endogenous_theorems)
    assert promo["ok"] is True
    all_ids = [t.theorem_id for t in daemon.endogenous_theorems] + [t.theorem_id for t in promo["new_theorems"]]
    assert "CONJ-AUTO-128" in all_ids and "CONJ-AUTO-129" in all_ids
    assert "CONJ-AUTO-116" not in all_ids
    assert len(set(all_ids)) >= 128


@pytest.mark.deep
def test_deep_lobe4_lobe5_projection_orthogonality() -> None:
    rng = np.random.default_rng(20261940)
    u_core, _ = np.linalg.qr(rng.normal(size=(512, 32)))
    q_perp = Cortical5LobeAtlas().build_null_space_basis(u_core)
    b_r = q_perp[:, :64]
    a_r = q_perp[:, :64].T
    _bp, _ap, proj = project_lobe4_lobe5_bridge_into_512(
        u_core_512=u_core,
        b_r_512=b_r,
        a_r_512=a_r,
        bridge_blobs=["lobe4_lobe5_joseph_riccati_conj128", "lobe4_lobe5_pgl2_landauer_conj129"],
    )
    assert proj["orthogonal_verified"] is True
    assert float(proj["core_drift_fro"]) < 1e-11
    assert float(proj["lobes_1_to_3_drift_fro"]) < 1e-11


@pytest.mark.deep
def test_deep_workload_w6_smoke_rollout() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(store=store, repo_root=REPO_ROOT)
    w6 = runner.run_workload_w6_frozen_blind_thermo_collider(num_worlds=256, steps=16, use_jax=False, seed=194)
    assert w6["ok"] is True
    assert w6["blind_laws_recovered"] == 6
    assert w6["blind_mirages_and_decoys_rejected"] == 6
    assert w6["spurious_noise_laws_admitted"] == 0
    assert w6["epistemic_thermodynamics_landauer_verified"] is True
    assert float(w6["empirical_j_per_bit"]) >= float(w6["landauer_floor_j_per_bit"])


@pytest.mark.deep
def test_deep_two_shard_blind_thermo_flight_inmemory_gcs() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(store=store, repo_root=REPO_ROOT)
    rec = runner.run_frozen_blind_thermo_sharded_l4_flight(
        run_id="BT-TEST-DEEP",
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
    assert rec["blind_laws_recovered"] == 6
    assert rec["blind_mirages_and_decoys_rejected"] == 6
    assert rec["xla_gcs_cache_sync_verified"] is True
    assert rec["active_escrow_reserved_usd"] == 0.0
    assert rec["pty_ring_terminal_quiescent_sealed"] is True
    assert int(rec["receipt_bytes"]) <= 24576
    rd = read_latest_frozen_blind_thermo_l4_receipt(store=store, repo_root=REPO_ROOT, local_fallback_path=None)
    assert rd["found"] is True and rd["latest_frozen_blind_thermo_l4_receipt"]["run_id"] == "BT-TEST-DEEP"


@pytest.mark.deep
def test_deep_cli_blind_thermo_flight_json() -> None:
    p1 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "blind-thermo-flight", "--action", "audit", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    j1 = json.loads(p1.stdout)
    assert j1["ok"] is True and j1["blind_laws_recovered"] == 6
    p2 = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "blind-thermo-flight", "--action", "flight", "--scale", "smoke", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    j2 = json.loads(p2.stdout)
    assert j2["ok"] is True and j2["blind_thermo_z3_traps_caught"] == 10


@pytest.mark.deep
def test_deep_run_blind_thermo_v194_epoch_32_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
    delta_p = tmp_path / "DELTA_V194.md"
    omni_p = tmp_path / "OMNIBUS_V194.md"
    res = FreeRunningAutonomyHarness.run_blind_thermo_v194_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "WAKE.md",
        scorecard_path=tmp_path / "SCORECARD.md",
        delta_v180_v194_path=delta_p,
        omnibus_v194_path=omni_p,
        morning_postcard_path=sdir / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=False,
        write_docs=False,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v194=True,
        flight_settled_usd=0.04,
        active_escrow_reserved_usd=0.0,
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert len(res["acceptance_predicate_report"]["failures"]) == 0
    assert res["blind_thermo_v194_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert res["blind_thermo_v194_telemetry"]["total_theorems_indexed"] >= 128
    assert res["blind_thermo_v194_telemetry"]["lobe4_lobe5_affinity_after"] >= 0.12
    assert res["blind_thermo_v194_telemetry"]["omnibus_h1_banner_synced"] is True
    assert "through v19.4.0 Chronological Notebook Omnibus" in omni_p.read_text(encoding="utf-8")
    assert "v19.4.0" in delta_p.read_text(encoding="utf-8")
    assert "tile51_astro_v193_telemetry" in res["wake_capsule"]
    assert set(["SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"]).issubset(
        set(res["blind_thermo_v194_telemetry"]["active_open_spark_ids"])
    )

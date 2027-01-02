"""Project Dreamland v23.2.0 — Regime-Gated 6/6 S1 Autopoiesis, Epoch-Cut MVCC, Binary-Slab Cold-Start & W13 L4 Tests (PLAN-108)."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
import pytest

from dream_mcp import DREAM_RESOURCE_NAME, VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, GcsJsonStore, InMemoryGcsStore, configure_gcs_keep_alive_pool
from dreamland.autopoietic_upgrader import (
    AutopoieticKernelUpgrader,
    ConstitutionalK0PinVerifier,
    S1_SOLVER_LEAF_REGISTRY,
    SCAR_V232_ID,
    Z3AutopoieticConcurrencySaboteurGate,
    run_edges_v232_audit,
    run_edges_v232_mutant_kill_audit,
    verify_inbound_autopoietic_upgrade_payload,
)
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cellular_sheaf_cohomology import (
    SHEAF_SPARSE_CROSSOVER_E_STAR,
    benchmark_regime_gated_sheaf_coboundary,
    verify_z3_sheaf_crossover_e_star,
)
from dreamland.cold_start_reflex import (
    SLAB_MAGIC,
    SlabIntegrityError,
    benchmark_slab_vs_json_deserialization,
    cold_start_wake_recall_from_slab,
    export_svd_denseam_binary_slab,
    load_svd_denseam_binary_slab,
)
from dreamland.dream_bus import (
    EPOCH_CUT_SIDECAR_BLOBS,
    LATEST_EPOCH_CUT_BLOB,
    DreamWorkOrderBus,
    build_synced_workstation_status_payload,
    verify_mvcc_epoch_cut_16thread_chaos,
)
from dreamland.hyperbolic_dense_hippocampus import (
    benchmark_adaptive_beta_collinear_1024,
    compute_adaptive_beta,
)
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    execute_live_edges_v232_w13_campaign,
    read_latest_edges_v232_l4_receipt,
)
from dreamland.l4_tier2_governor import (
    Tier2L4BudgetGovernor,
    compute_settlement_idempotency_key,
    verify_idempotent_lease_settlement,
)
from dreamland.reality_transducer import (
    DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY,
    resolve_transducer_auto_commit,
    verify_readonly_transducer_zero_overlay_bump,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DRIVE_ID_RE = re.compile(r"(?<![A-Za-z0-9_.])1(?=[A-Za-z0-9_-]*[a-z])[A-Za-z0-9_-]{27,43}\b")
WO_ID_V232 = "WO-DRM-046-AUTOPOIETIC-PARETO-MVCC-EPOCH-COLDSTART-V232"


def _load_script_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# Fast-tier suite (>= 26 tests)
# ---------------------------------------------------------------------------


def test_v232_version_manifest_and_constitution_bounds() -> None:
    assert VERSION == "24.3.0"
    assert importlib.metadata.version("project-dreamland") == "24.3.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.3.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini_lines) <= 300
    assert "v24.3.0" in gemini_lines[0] and "PLAN-108" in gemini_lines[2] and "PLAN-107" in gemini_lines[2]
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v24.3.0" in yaml_t and "version: v24-3-0" in yaml_t
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w13-edges" in ds and "run-w13-edges-burst" in ds and "v24.3.0" in ds and "version=v24-3-0" in ds
    assert len(json.dumps(build_repo_api_manifest(REPO_ROOT / "src/dreamland"))) <= 8192
    assert len(DREAM_TOOL_NAMES) == 10


def test_v232_architectural_edges_doc_cleanroom_zero_drive_ids() -> None:
    doc_p = REPO_ROOT / "docs/dreamland/ARCHITECTURAL_EDGES_AND_BOUNDS_V232.md"
    assert doc_p.is_file()
    txt = doc_p.read_text(encoding="utf-8")
    assert "KDMX" in txt and "141" in txt and "CONJ-AUTO-116" in txt
    assert DRIVE_ID_RE.search(txt) is None
    assert "goldrater.io" not in txt.lower()


def test_v232_k0_pin_integrity_and_zero_mutations() -> None:
    rep = ConstitutionalK0PinVerifier(REPO_ROOT).verify_integrity()
    assert rep["ok"] is True
    assert rep["pinned_k0_module_count"] == 8
    assert rep["mismatches"] == []
    assert len(S1_SOLVER_LEAF_REGISTRY) == 10


def test_v232_six_s1_leaves_certified_with_nonempty_blake3_capsules() -> None:
    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    assert aud["ok"] is True
    assert aud["k0_constitutional_mutations_count"] == 0
    assert aud["s1_autopoietic_leaves_certified_count"] == 6
    assert aud["s1_all_capsules_blake3_nonempty_verified"] is True
    assert len(aud["s1_leaves"]) == 6
    for lv in aud["s1_leaves"].values():
        assert lv["ok"] is True
        b3 = str(lv.get("capsule_blake3") or "")
        assert re.fullmatch(r"[0-9a-f]{64}", b3), f"bad blake3 for {lv['leaf_id']}: {b3!r}"


def test_v232_sheaf_crossover_e_star_z3_and_pareto_regimes() -> None:
    assert SHEAF_SPARSE_CROSSOVER_E_STAR == 128
    z3_r = verify_z3_sheaf_crossover_e_star()
    assert z3_r["ok"] is True
    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    assert aud["s1_min_regime_speedup_ratio"] >= 1.0
    assert aud["s1_large_graph_sheaf_speedup_ratio"] >= 3.0


def test_v232_inbound_weak_pareto_bypass_closed() -> None:
    bad = verify_inbound_autopoietic_upgrade_payload({
        "leaf_id": "sparse_sheaf_coboundary_matvec",
        "target_tier": "S1",
        "target_module": "src/dreamland/cellular_sheaf_cohomology.py",
        "mode": "MODE_BISIMULATION",
        "max_coboundary_err": 0.0,
        "max_dirichlet_err": 0.0,
        "speedup_ratio": 4.2,
        "s1_min_regime_speedup_ratio": 0.191,
    })
    assert bad["ok"] is False


def test_v232_s1_two_step_chain_and_automatic_rollback() -> None:
    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    ch = aud["s1_chain_rollback"]
    assert aud["s1_two_step_chain_and_rollback_verified"] is True
    assert ch["s0_solved_count"] < ch["s1_solved_count"] < ch["s2_solved_count"]
    assert ch["mutant_regressions_detected"] >= 1
    assert ch["rolled_back_to_head"] == "S1^(1)"


def test_v232_adaptive_beta_collinear_dense_am_1024() -> None:
    b_close = compute_adaptive_beta(np.array([1.0, 0.999]))
    b_far = compute_adaptive_beta(np.array([1.0, 0.0]))
    assert b_close > b_far
    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    ab = aud["adaptive_beta_1024"]
    assert aud["adaptive_beta_collinear_dense_am_verified"] is True
    assert ab["adaptive_beta_top1_accuracy"] == 1.0
    assert ab["barycenter_collapse_count"] == 0
    assert ab["max_core_leakage_l2"] < 1e-12


def test_v232_mvcc_epoch_cut_manifest_and_16thread_chaos() -> None:
    assert len(EPOCH_CUT_SIDECAR_BLOBS) == 6
    assert LATEST_EPOCH_CUT_BLOB == "dreamland/manifest/latest_epoch_cut.json"
    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    mv = aud["mvcc_16thread_chaos"]
    assert aud["mvcc_epoch_cut_16thread_zero_torn_reads_verified"] is True
    assert mv["torn_reads"] == 0
    assert mv["total_reads"] >= 100


def test_v232_mvcc_read_consistent_epoch_cut_roundtrip() -> None:
    raw = InMemoryGcsStore()
    scoped = DreamScopedStore(raw)
    bus = DreamWorkOrderBus(scoped)
    for idx, blob in enumerate(EPOCH_CUT_SIDECAR_BLOBS):
        scoped.write_json(blob, {"seq": idx, "tag": "cut1"})
    cut = bus.write_epoch_cut_manifest(epoch_id="CUT-TEST-1", merkle_head_sha256="a" * 64)
    assert cut["ok"] is True
    rd = bus.read_consistent_epoch_cut()
    assert rd["ok"] is True and rd["epoch_id"] == "CUT-TEST-1"
    assert len(rd["sidecars"]) == 6


def test_v232_readonly_transducer_zero_overlay_bump_default() -> None:
    assert DEFAULT_TRANSDUCER_AUTO_COMMIT_OVERLAY is False
    assert resolve_transducer_auto_commit(None) is False
    assert resolve_transducer_auto_commit({}) is False
    assert resolve_transducer_auto_commit({"auto_commit_overlay": True}) is True
    res = verify_readonly_transducer_zero_overlay_bump()
    assert res["ok"] is True
    assert res["readonly_transducer_zero_overlay_bump_verified"] is True


def test_v232_l4_idempotent_lease_settlement_and_forged_rejection() -> None:
    k1 = compute_settlement_idempotency_key("RUN-A", "LEASE-A")
    k2 = compute_settlement_idempotency_key("RUN-A", "LEASE-A")
    k3 = compute_settlement_idempotency_key("RUN-A", "LEASE-B")
    assert k1 == k2 and k1 != k3
    rep = verify_idempotent_lease_settlement()
    assert rep["ok"] is True
    assert rep["l4_idempotent_lease_settlement_verified"] is True
    assert rep["forged_lease_id_blocked"] is True


def test_v232_l4_settle_without_lease_id_preserves_legacy_valueerror() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=scoped, default_monthly_cap_usd=30.0)
    gov.reserve_escrow(
        run_id="RUN-LEG",
        shape="l4-4c16g",
        task_count=1,
        timeout_s=60.0,
        month_key="2027-01",
        human_fiduciary_signoff=True,
    )
    gov.settle_lease(run_id="RUN-LEG", actual_wall_s=10.0, month_key="2027-01")
    with pytest.raises(ValueError, match="already settled"):
        gov.settle_lease(run_id="RUN-LEG", actual_wall_s=10.0, month_key="2027-01")


def test_v232_gcs_keep_alive_pool_configuration() -> None:
    from types import SimpleNamespace
    import requests

    sess = requests.Session()
    info = configure_gcs_keep_alive_pool(SimpleNamespace(_http=sess), pool_connections=16, pool_maxsize=16)
    assert info["ok"] is True
    assert sess.headers.get("Connection") == "keep-alive"
    st = GcsJsonStore(bucket_name="dummy-bucket")
    assert st.bucket_name == "dummy-bucket"


def test_v232_binary_slab_export_load_and_tamper_pickle_rejection(tmp_path: Path) -> None:
    svd_doc = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_svd_core.json").read_text(encoding="utf-8"))
    cap_doc = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    out_p = tmp_path / "test_slab.b64"
    exp = export_svd_denseam_binary_slab(svd_doc, capsule_doc=cap_doc, output_path=out_p)
    assert exp["ok"] is True and exp["zero_pickle_verified"] is True
    loaded = load_svd_denseam_binary_slab(out_p, use_cache=False)
    assert loaded["ok"] is True and loaded["header"]["magic"] == SLAB_MAGIC
    assert loaded["arrays"]["u_core"].flags.writeable is False
    # Reject pickle header (both raw bytes and str)
    with pytest.raises(SlabIntegrityError, match="PICKLE"):
        load_svd_denseam_binary_slab(b"\x80\x04pickle\npayload", use_cache=False)
    with pytest.raises(SlabIntegrityError, match="PICKLE"):
        load_svd_denseam_binary_slab("\x80\x04pickle\npayload", use_cache=False)
    # Reject tampered payload
    hdr, b64 = out_p.read_text(encoding="utf-8").split("\n", 1)
    bad = hdr + "\nAAAA" + b64[4:]
    with pytest.raises(SlabIntegrityError, match="SHA256|LENGTH|BASE64"):
        load_svd_denseam_binary_slab(bad, use_cache=False)


def test_v232_cold_start_slab_wake_recall_includes_dynamic_spark() -> None:
    raw = InMemoryGcsStore()
    scoped = DreamScopedStore(raw)
    scoped.write_json(
        "dreamland/live_overlay/overlay_state.json",
        {
            "schema": "dreamland.live_overlay.v1",
            "merkle_head_sha256": "0" * 64,
            "sparks": [
                {
                    "spark_id": "SPARK-SLABTEST",
                    "epistemic_kind": "INTRINSIC_PLAY_SEED",
                    "status": "OPEN",
                    "title": "Hexagonal Slab Recall Probe",
                    "content": "Dynamic spark visibility check through cold-start binary slab.",
                    "non_utilitarian_play": True,
                }
            ],
            "overlay_memories": [],
        },
    )
    out = cold_start_wake_recall_from_slab(
        repo_root=REPO_ROOT,
        store=scoped,
        query="Hexagonal Slab Recall Probe",
        top_k=10,
    )
    if out is None:
        pytest.skip("latest_svd_slab.b64 not yet exported")
    assert out["mode"] == "WAKE_RECALL"
    assert out["served_from_cold_start_slab"] is True
    assert out["overlay_mutated"] is False
    hr = out["hippocampus_recall"]
    for key in ("top_resonances", "pre_speech_scar_guardrails", "compressed_effective_rank", "raw_writes_count", "core_drift_fro", "core_subspace_leakage_l2"):
        assert key in hr
    assert hr["core_subspace_leakage_l2"] < 1e-12
    assert "SPARK-SLABTEST" in [r["item_id"] for r in hr["top_resonances"]]


def test_v232_z3_gate_12_traps_and_10_mutants() -> None:
    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    assert aud["edges_v232_z3_traps_caught"] == 12
    assert aud["edges_v232_mutant_kill_ratio"] == 1.0
    assert aud["z3_gate"]["z3_python_parity_100pct"] is True


def test_v232_mcp_fast_path_edges_audit_and_read_latest_l4() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    r1 = svc.call_tool("dream", {"mode": "EDGES_V232_AUDIT"})
    assert r1["ok"] is True and r1["plan_id"] == "PLAN-108"
    assert r1["dream_tool_count"] == 10
    r2 = svc.call_tool("dream", {"mode": "READ_LATEST_EDGES_V232_L4"})
    assert r2["ok"] is True and r2["plan_id"] == "PLAN-108"


def test_v232_healthz_and_agent_card_version() -> None:
    from fastapi.testclient import TestClient

    app = create_dream_app(store=DreamScopedStore(InMemoryGcsStore()))
    client = TestClient(app)
    h = client.get("/healthz")
    assert h.status_code == 200
    assert h.json()["version"] == "24.3.0"
    assert h.json()["tool_count"] == 10
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "24.3.0"


def test_v232_webgpu_panel19_strict_textcontent() -> None:
    html = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-edges-v232-autopoiesis-mvcc"' in html
    assert 'data-panel-slot="19"' in html
    assert "renderEdgesV232" in html
    assert "innerHTML" not in html[html.index("renderNocturnalV231"):]


def test_v232_cockpit_sync_post_seal_guard_and_zero_goldrater(tmp_path: Path) -> None:
    script_txt = (REPO_ROOT / "scripts/sync_cockpit_drive_feed.py").read_text(encoding="utf-8")
    assert "goldrater" not in script_txt.lower()
    mod = _load_script_module("scripts/sync_cockpit_drive_feed.py", "sync_cockpit_v232_t")
    titles = [t for t, _ in mod.NOTEBOOK_SYNC_TARGETS]
    assert "NOTEBOOK_DELTA_V180_TO_V243_ANTIGRAVITY_SDK_LITERT_PLUGIN.md" in titles
    assert "NOTEBOOK_V9_TO_V243_OMNIBUS.md" in titles

    running_ring = tmp_path / "ring_run.json"
    running_ring.write_text(json.dumps({"phase": "WO_CLAIMED", "status": "RUNNING"}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="POST_SEAL_GUARD_FAILED"):
        mod.sync_cockpit_drive_feed(
            REPO_ROOT,
            pty_ring_path=running_ring,
            post_seal=True,
            cloud_run_revision_override="dream-mcp-cortex-00053-abc",
            token_override="",
        )

    sealed_ring = tmp_path / "ring_ok.json"
    sealed_ring.write_text(json.dumps({"phase": "QUIESCENT", "status": "COMPLETED"}), encoding="utf-8")
    prev_env = os.environ.get("DREAMLAND_DISABLE_DRIVE_SYNC")
    os.environ["DREAMLAND_DISABLE_DRIVE_SYNC"] = "1"
    try:
        out = mod.sync_cockpit_drive_feed(
            REPO_ROOT,
            pty_ring_path=sealed_ring,
            post_seal=True,
            cloud_run_revision_override="dream-mcp-cortex-00053-abc",
        )
    finally:
        if prev_env is None:
            os.environ.pop("DREAMLAND_DISABLE_DRIVE_SYNC", None)
        else:
            os.environ["DREAMLAND_DISABLE_DRIVE_SYNC"] = prev_env
    assert out["cockpit_drive_post_seal_quiescent_completed_verified"] is True
    assert out["cockpit_drive_post_deploy_header_matches_live_revision"] is True


def test_v232_workstation_status_default_version() -> None:
    st = build_synced_workstation_status_payload({
        "active_wo_id": WO_ID_V232,
        "total_theorems_indexed": 141,
        "merkle_head_sha256": "b" * 64,
    })
    assert st["git_tag"] == "v24.3.0"
    assert st["wo_id"] == WO_ID_V232
    assert st["total_theorems_indexed"] == 141


@pytest.mark.deep
def test_v232_w13_local_sim_campaign_budget_and_idempotency() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    res = execute_live_edges_v232_w13_campaign(
        repo_root=REPO_ROOT,
        store=scoped,
        bursts=1,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.10,
        persist_gcs=False,
        is_self_check=True,
    )
    assert res["ok"] is True
    assert res["l4_w13_bursts_completed"] == 1
    assert res["total_w13_gpu_worlds"] >= 1024
    assert res["total_w13_dpp_branches"] >= 16
    assert res["total_w13_fuzz_inputs"] >= 2048
    assert res["total_w13_fuzz_crashes"] == 0
    assert res["w13_settled_usd"] <= 0.10
    assert res["active_escrow_reserved_usd"] == 0.0
    assert re.fullmatch(r"[0-9a-f]{64}", str(res["bursts"][0]["settlement_idempotency_key"]))


def test_v232_cli_edges_audit_and_smoke(capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as dream_cli_main

    rc = dream_cli_main(["sleep-job", "--action", "read-latest-edges-v232-l4", "--json"])
    assert rc == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    rc2 = dream_cli_main(["edges-v232", "--action", "read-latest-l4", "--json"])
    assert rc2 == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True


@pytest.mark.deep
def test_v232_delta_markdown_over_46kb_and_omnibus_banner() -> None:
    from dreamland.autonomy import (
        render_notebook_delta_v180_to_v232_markdown,
        render_notebook_v9_to_v232_omnibus_markdown,
    )

    aud = run_edges_v232_audit(repo_root=REPO_ROOT)
    d = render_notebook_delta_v180_to_v232_markdown(
        REPO_ROOT / "docs/dreamland/journals",
        REPO_ROOT,
        edges_audit=aud,
    )
    assert d["ok"] is True
    assert d["bytes"] >= 46000
    assert SCAR_V232_ID in d["markdown"]
    assert "| `1024` |" in d["markdown"]
    assert DRIVE_ID_RE.search(d["markdown"]) is None
    o = render_notebook_v9_to_v232_omnibus_markdown(
        REPO_ROOT / "docs/dreamland/journals",
        REPO_ROOT,
        edges_audit=aud,
    )
    assert o["ok"] is True and o["omnibus_h1_banner_synced"] is True
    mixed_case_drive_re = re.compile(r"\b1(?=[a-zA-Z0-9_-]*[a-z])[a-zA-Z0-9_-]{27,43}\b")
    assert mixed_case_drive_re.search(o["markdown"]) is None


@pytest.mark.deep
def test_v232_slab_speedup_benchmark_ge_4x() -> None:
    res = benchmark_slab_vs_json_deserialization(REPO_ROOT)
    assert res["ok"] is True
    assert res["slab_speedup_ratio"] >= 4.0
    assert res["zero_pickle_verified"] is True


# ---------------------------------------------------------------------------
# Deep-tier suite (>= 14 tests)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_v232_deep_sheaf_four_regime_benchmark_fresh() -> None:
    rep = benchmark_regime_gated_sheaf_coboundary()
    assert rep["ok"] is True
    assert rep["s1_min_regime_speedup_ratio"] >= 1.0
    assert rep["s1_large_graph_sheaf_speedup_ratio"] >= 3.0


@pytest.mark.deep
def test_v232_deep_adaptive_beta_1024_fresh() -> None:
    rep = benchmark_adaptive_beta_collinear_1024()
    assert rep["ok"] is True
    assert rep["adaptive_beta_top1_accuracy"] == 1.0
    assert rep["barycenter_collapse_count"] == 0


@pytest.mark.deep
def test_v232_deep_mvcc_16thread_chaos_fresh() -> None:
    rep = verify_mvcc_epoch_cut_16thread_chaos()
    assert rep["ok"] is True
    assert rep["torn_reads"] == 0


@pytest.mark.deep
def test_v232_deep_l4_runner_w13_direct_burst() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    gov = Tier2L4BudgetGovernor(store=scoped, default_monthly_cap_usd=30.0)
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=scoped, governor=gov)
    b = runner.run_edges_v232_sharded_l4_burst(
        run_id="W13-DEEP-TEST",
        shape="cpu-free",
        scale="smoke",
        simulate_all_shards_locally=True,
        persist_gcs=False,
        is_self_check=True,
    )
    assert b["ok"] is True
    assert b["active_escrow_reserved_usd"] == 0.0
    assert re.fullmatch(r"[0-9a-f]{64}", str(b["settlement_idempotency_key"]))


@pytest.mark.deep
def test_v232_deep_read_latest_edges_receipt_helper() -> None:
    rd = read_latest_edges_v232_l4_receipt(store=None, repo_root=REPO_ROOT)
    assert rd["ok"] is True


@pytest.mark.deep
def test_v232_deep_mutant_kill_all_10_fresh() -> None:
    rep = run_edges_v232_mutant_kill_audit(repo_root=REPO_ROOT)
    assert rep["ok"] is True
    assert rep["mutants_killed"] == 10
    assert rep["edges_v232_mutant_kill_ratio"] == 1.0


@pytest.mark.deep
def test_v232_deep_z3_all_12_traps_fresh() -> None:
    rep = Z3AutopoieticConcurrencySaboteurGate().run_all_traps()
    assert rep["ok"] is True
    assert rep["edges_v232_z3_traps_caught"] == 12
    assert rep["z3_python_parity_100pct"] is True


@pytest.mark.deep
@pytest.mark.parametrize(
    "bad_override",
    [
        {"k0_constitutional_mutations": 1},
        {"s1_leaves_certified": 5},
        {"s1_empty_blake3_capsules": 1},
        {"s1_min_regime_speedup_x100": 99},
        {"s1_large_graph_speedup_x100": 299},
        {"mvcc_torn_reads": 1},
        {"readonly_overlay_bumps": 1},
    ],
)
def test_v232_deep_z3_individual_trap_rejection(bad_override: dict[str, int]) -> None:
    ev = Z3AutopoieticConcurrencySaboteurGate().evaluate_state(bad_override)
    assert ev["safe"] is False and ev["z3_safe"] is False and ev["z3_python_parity_ok"] is True

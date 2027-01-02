"""Project Dreamland v14.0 — Small-Sample Pareto, True Capsule Taste, RP2350 PIO PDM & Multi-Modal Wake Tests.

Fast tier (15 tests, < 1.5s total) + Deep tier (6 @pytest.mark.deep tests).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.acoustic_3d_simplex import verify_rp2350_pio_pdm_firmware
from dreamland.ast_mdl import ConceptLibrary
from dreamland.at_dream import AtDreamSovereignEngine, HippocampusMemoryItem, QRSVDHippocampusOverlay
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.daemon import IncubationDaemon
from dreamland.edge_wake_daemon import (
    AGENDA_ORIGIN_SURPRISE_WAKE,
    SurpriseGatedEdgeWakeDaemon,
    build_multimodal_organ_frame,
    run_edge_wake_assay,
)
from dreamland.embodied_io import audit_hw_docs_pii_and_firewall
from dreamland.multimodal_discrepancy import (
    MultiModalCrossOrganDiscrepancyHunter,
    refute_single_modality_mirages,
)
from dreamland.pareto_sensor_collider import (
    ParetoNoisySensorCollider,
    generate_noisy_decoy_stream,
    generate_small_sample_24row_2spike_stream,
    verify_small_sample_pareto_calibration,
)
from dreamland.pfo_sandbox import FosterStineAlphaGovernor

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_KEY = "test-master-key-dreamland-v14-0000000000"
OWNER_PASSCODE = "test-owner-passcode-v14"


def _write_journal_prefix(dst_jdir: Path, count: int) -> Path:
    dst_jdir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs/dreamland/journals/chronicles_ledger.jsonl"
    lines = src.read_text(encoding="utf-8").splitlines()[:count]
    (dst_jdir / "chronicles_ledger.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dst_jdir


# ---------------------------------------------------------------------------
# Fast Tier (15 unit tests -> >= 350 fast tests total in <= 15.0s)
# ---------------------------------------------------------------------------


def test_v140_small_sample_24row_2spike_kfold_oof_discovery() -> None:
    cols, sigs = generate_small_sample_24row_2spike_stream(n_rows=24, n_spikes=2, seed=20261400)
    res = ParetoNoisySensorCollider(seed=20261400).discover_from_noisy_table(
        dataset_id="unit_small_24row_2spike",
        columns=cols,
        sensor_sigma_map=sigs,
        include_degree1=False,
        include_cross=False,
    )
    assert res["ok"] is True
    assert res["abstained"] is False
    assert res["calibration_mode"] == "KFOLD_OOF_VILLE"
    assert res["selected_knee"] is not None
    assert int(res["outliers_masked_count"]) >= 2
    assert float(res["chi2_red_holdout"]) <= 4.0


def test_v140_short_18row_colored_ar1_decoy_abstains() -> None:
    cols, sigs = generate_noisy_decoy_stream(kind="colored_ar1", n_rows=18, seed=20261411)
    res = ParetoNoisySensorCollider(seed=20261411, ransac_trials=24).discover_from_noisy_table(
        dataset_id="unit_decoy_ar1_18",
        columns=cols,
        sensor_sigma_map=sigs,
        include_degree1=False,
        include_cross=False,
    )
    assert res["abstained"] is True
    assert res["discovered_count"] == 0
    assert res["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)


def test_v140_short_24row_quantized_random_walk_decoy_abstains() -> None:
    cols, sigs = generate_noisy_decoy_stream(kind="quantized_random_walk", n_rows=24, seed=20261412)
    res = ParetoNoisySensorCollider(seed=20261412, ransac_trials=24).discover_from_noisy_table(
        dataset_id="unit_decoy_qrw_24",
        columns=cols,
        sensor_sigma_map=sigs,
        include_degree1=False,
        include_cross=False,
    )
    assert res["abstained"] is True
    assert res["discovered_count"] == 0
    assert res["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)


def test_v140_hippocampus_exact_boundary_id_matching_and_taste_axes() -> None:
    hip = QRSVDHippocampusOverlay(d_in=64, d_out=64, d_core=8, max_rank=24)
    hip.write_memory(
        HippocampusMemoryItem(
            item_id="CONJ-AUTO-10",
            kind="THEOREM",
            expression="x == x",
            summary="Older theorem 10",
            taste_score=0.41,
            modalities=["algebra"],
            sha12="aaaaaaaaaaaa",
        ),
        lane="base",
    )
    hip.write_memory(
        HippocampusMemoryItem(
            item_id="CONJ-AUTO-100",
            kind="THEOREM",
            expression="TET_d1_sq + TET_d2_sq + TET_d3_sq + TET_d4_sq - 4*TET_d0_sq == 12*a*a",
            summary="Centennial tetrahedral theorem 100",
            taste_score=0.7289,
            modalities=["pareto_v120"],
            sha12="bbbbbbbbbbbb",
            taste_axes={
                "epistemic_taste_score": 0.7289,
                "cross_domain_reach": 0.74,
                "delta_r_svd": 2.431,
                "falsifiability_sharpness": 0.7799,
            },
        ),
        lane="base",
    )
    out = hip.query("Recall CONJ-AUTO-100 tetrahedral curvature", top_k=2)
    top0 = out["top_resonances"][0]
    assert top0["item_id"] == "CONJ-AUTO-100"
    assert top0["taste_score"] == pytest.approx(0.7289, abs=1e-4)
    assert top0["taste_axes"]["cross_domain_reach"] == pytest.approx(0.74, abs=1e-4)


def test_v140_warm_hot_reload_refreshes_true_4axis_taste_in_place() -> None:
    import numpy as np

    rng = np.random.default_rng(20261499)
    q_full, _ = np.linalg.qr(rng.normal(size=(64, 12)))
    u_core = q_full[:, :8]
    b_r = q_full[:, 8:12]
    a_r = rng.normal(scale=0.05, size=(4, 64))
    a_r = a_r - (a_r @ u_core) @ u_core.T

    store = DreamScopedStore(InMemoryGcsStore())
    svd_v1: dict[str, Any] = {
        "journal_merkle_head_sha256": "a" * 64,
        "u_core": u_core.tolist(),
        "b_r": b_r.tolist(),
        "a_r": a_r.tolist(),
        "svd_core_telemetry": {"compressed_effective_rank": 4, "raw_writes_count": 4},
        "theorem_index": [
            {
                "theorem_id": "CONJ-AUTO-100",
                "concept_level_expr": "TET_d1_sq + TET_d2_sq + TET_d3_sq + TET_d4_sq - 4*TET_d0_sq == 12*a*a",
                "operator": "pareto_v120:noisy_tetra_4plus1_curvature_centennial",
                "epistemic_taste_score": 0.2838,
            }
        ],
        "operator_index": [],
        "scar_index": [],
        "max_plan_id": 68,
        "max_mop_id": 79,
    }
    cap_v1: dict[str, Any] = {
        "capsule_sha256": "b" * 64,
        "journal_merkle_head_sha256": "a" * 64,
        "taste_weighted_analogies": [],
        "exogenous_theorem_index": svd_v1["theorem_index"],
        "applicable_meta_operators": [],
        "scar_tissue_traps_to_avoid": [],
        "max_plan_id": 68,
        "max_mop_id": 79,
    }
    store.write_json("dreamland/hippocampus/latest_capsule.json", cap_v1)
    store.write_json("dreamland/hippocampus/latest_svd_core.json", svd_v1)

    eng = AtDreamSovereignEngine(store=store)
    cap_v2 = dict(cap_v1)
    cap_v2["capsule_sha256"] = "c" * 64
    cap_v2["theorem_taste_index"] = {
        f"CONJ-AUTO-{i:02d}": {
            "epistemic_taste_score": 0.7311 if i == 100 else 0.6123,
            "cross_domain_reach": 0.74,
            "delta_r_svd": 2.45,
            "falsifiability_sharpness": 0.78,
        }
        for i in range(1, 108)
    }
    store.write_json("dreamland/hippocampus/latest_capsule.json", cap_v2)

    rec = eng.wake_recall("CONJ-AUTO-100 tetrahedral curvature", top_k=3)
    assert eng._sidecar_hot_reload_count >= 1
    assert rec["capsule_true_taste_persisted"] is True
    top_ids = {m["item_id"]: m for m in rec["hippocampus_recall"]["top_resonances"]}
    assert "CONJ-AUTO-100" in top_ids
    assert top_ids["CONJ-AUTO-100"]["taste_score"] == pytest.approx(0.7311, abs=1e-4)
    assert top_ids["CONJ-AUTO-100"]["taste_axes"]["delta_r_svd"] == pytest.approx(2.45, abs=1e-4)


def test_v140_rp2350_pio_pdm_firmware_cycle_timing_and_jrn0054() -> None:
    fw = verify_rp2350_pio_pdm_firmware(REPO_ROOT)
    assert fw["rp2350_pio_pdm_firmware_verified"] is True
    assert fw["pdm_clk_hz"] == 3_072_000
    assert fw["cic_decimation_r"] == 32
    assert fw["pcm_fs_hz"] == 96_000
    assert fw["low_cycles"] == 4 and fw["high_cycles"] == 4
    assert fw["total_cycles"] == 8
    assert fw["inter_lane_skew_cycles"] == 0
    assert fw["channels_captured"] == 5 and fw["data_lanes"] == 3
    assert fw["nyquist_ok"] is True
    assert fw["failures"] == []


def test_v140_hw_docs_and_rp2350_firmware_zero_pii_and_firewall() -> None:
    rep = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert rep["ok"] is True
    assert rep["violations"] == []
    assert rep["file_count"] >= 17


def test_v140_edge_wake_daemon_quiescent_and_absorbs_single_emi_glitch() -> None:
    res = run_edge_wake_assay(seed=20261400)
    assert res["ok"] is True
    assert res["daemon_status"]["idle_cloud_spend_usd"] == 0.0
    assert res["isolated_glitches_absorbed"] >= 1
    assert res["discovery_wake_count"] >= 1
    assert res["trigger_event"]["agenda_origin"] == AGENDA_ORIGIN_SURPRISE_WAKE


def test_v140_edge_wake_daemon_rejects_corrupt_crc_and_stages_taint3() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    wd = SurpriseGatedEdgeWakeDaemon(stream_id="crc_unit", window_size=12, microkernel=mk)
    with pytest.raises(ValueError, match="CRC-16"):
        wd.ingest_frame('DRP-HIL/1.0|0000|{"seq":1,"clock_us":1000}')
    good_ln = build_multimodal_organ_frame(
        seq=1,
        clock_us=1000,
        z_opt_m=1.20,
        d_ac_m=1.20,
        toa_us=[3500.0, 3505.0, 3498.0, 3502.0, 3499.0],
        r_enc_m=1.20,
        r_opt_m=1.20,
    )
    out = wd.ingest_frame(good_ln)
    assert out["ok"] is True
    assert out["state"] == "QUIESCENT"
    assert out["wake_triggered"] is False
    assert wd.status()["idle_cloud_spend_usd"] == 0.0


def test_v140_single_modality_mirage_refutations_have_z3_witnesses() -> None:
    refs = refute_single_modality_mirages()
    assert len(refs) == 3
    for r in refs:
        assert r["status"] == "REFUTED_IN_VOL_II"
        assert "z3_feasible=True" in r["witness"]
        assert "Z3_SMT" in r["proof_strategy"]


def test_v140_biba_gate_blocks_direct_taint3_core_theorem_write() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    lease = mk.acquire_lease(session_id="biba-v140", surface_id="biba-v140")
    with pytest.raises(PermissionError):
        mk.commit_patch(
            session_id="biba-v140",
            surface_id="biba-v140",
            namespace="core.theorems",
            slot_key="raw_multimodal_inject",
            base_revision=0,
            fencing_token=int(lease["fencing_token"]),
            patch_ops=[{"op": "add", "path": "/raw", "value": "taint3"}],
            taint_level=TaintLevel.UNTRUSTED_WEB,
        )


def test_v140_dream_open_collider_small_sample_24row_preset() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    out = svc.call_tool("dream_open_collider", {"dataset_id": "pareto:small_sample_24row_2spike"})
    assert out["ok"] is True
    assert out["abstained"] is False
    assert out["discovery_mode_used"] == "PARETO_NOISY"
    assert out["calibration_mode"] == "KFOLD_OOF_VILLE"
    assert out["v140_preset_id"] == "pareto:small_sample_24row_2spike"
    assert int(out["outliers_masked_count"]) >= 2


def test_v140_dream_edge_wake_daemon_mcp_mode() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    out = svc.call_tool("dream", {"mode": "EDGE_WAKE_DAEMON", "seed": 20261400})
    assert out["ok"] is True
    assert out["mode"] == "EDGE_WAKE_DAEMON"
    assert out["idle_cloud_spend_usd"] == 0.0
    assert out["discovery_wake_count"] >= 1


def test_v140_health_console_and_sse_expose_multimodal_and_rp2350() -> None:
    assert VERSION == "24.1.0"
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    hd = client.get("/health").json()
    assert hd["version"] == "24.1.0"
    assert hd["multimodal_v140_ready"] is True
    assert hd["rp2350_pio_pdm_firmware_verified"] is True
    assert hd["small_sample_24row_pareto_verified"] is True
    assert hd["edge_wake_idle_cloud_spend_usd"] == 0.0

    pg = client.get("/console")
    assert pg.status_code == 200
    assert "RP2350 3-Lane PIO PDM" in pg.text

    ev = client.get("/console/events?once=true")
    assert ev.status_code == 200
    assert "event: multimodal_v140_telemetry" in ev.text


def test_v140_zero_external_coupling_and_repo_manifest_budget() -> None:
    forbidden = "gra_" + "ops_mcp"
    for p in (
        REPO_ROOT / "src/dreamland/edge_wake_daemon.py",
        REPO_ROOT / "src/dreamland/multimodal_discrepancy.py",
        REPO_ROOT / "firmware/rp2350_tetra_pdm_bridge/tetra_pdm_3lane.pio",
        REPO_ROOT / "firmware/rp2350_tetra_pdm_bridge/tetra_cic_chirp_dsp.h",
        REPO_ROOT / "firmware/rp2350_tetra_pdm_bridge/rp2350_tetra_pdm_bridge.cpp",
    ):
        assert forbidden not in p.read_text(encoding="utf-8")
    man = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    assert len(strict_json_dumps(man).encode("utf-8")) <= 8192


# ---------------------------------------------------------------------------
# Deep Tier (6 end-to-end tests -> 44 + 6 == 50 deep tests total)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def _v140_epoch_bundle(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, Any], DreamScopedStore]:
    dst_docs = tmp_path_factory.mktemp("v140_epoch") / "dreamland"
    shutil.copytree(REPO_ROOT / "docs/dreamland", dst_docs)
    _write_journal_prefix(dst_docs / "journals", 531)
    from dreamland.autonomy import FreeRunningAutonomyHarness

    mem_store = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_multimodal_v140_epoch(
        journals_dir=dst_docs / "journals",
        sidecars_dir=dst_docs / "sidecars",
        capsule_path=dst_docs / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=dst_docs / "WAKE_INTUITION_BRIEF.md",
        scorecard_path=dst_docs / "AUTONOMY_SCORECARD.md",
        store=mem_store,
        repo_root=REPO_ROOT,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 13.4,
            "full_suite_duration_s": 13.4,
            "speedup_factor": 4.03,
            "passed": 355,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=50,
        deep_tier_duration_s=58.0,
        cloud_run_deployed_v140=True,
        cloud_run_revision="dream-mcp-cortex-v140-test",
    )
    return res, mem_store


@pytest.mark.deep
def test_deep_v140_small_sample_pareto_full_sweep() -> None:
    rep = verify_small_sample_pareto_calibration(seed=20261400)
    assert rep["small_sample_24row_pareto_verified"] is True
    assert rep["positives_snapped"] == 5
    assert rep["decoys_abstained"] == 16
    assert rep["spurious_noise_laws_admitted"] == 0


@pytest.mark.deep
def test_deep_v140_5seed_24row_2spike_reproducibility() -> None:
    snapped = 0
    for s in range(5):
        cols, sigs = generate_small_sample_24row_2spike_stream(n_rows=24, n_spikes=2, seed=20261500 + s)
        res = ParetoNoisySensorCollider(seed=20261500 + s).discover_from_noisy_table(
            dataset_id=f"repro_24row_s{s}",
            columns=cols,
            sensor_sigma_map=sigs,
            include_degree1=False,
            include_cross=False,
        )
        if not res["abstained"] and res["calibration_mode"] == "KFOLD_OOF_VILLE":
            snapped += 1
    assert snapped == 5


@pytest.mark.deep
def test_deep_v140_multimodal_cross_organ_discrepancy_hunter() -> None:
    res = MultiModalCrossOrganDiscrepancyHunter(seed=20261400).execute_hunt(
        library=ConceptLibrary(),
        governor=FosterStineAlphaGovernor(),
        existing_operator_ids=["MOP_79_XLOBE_ANCHOR"],
    )
    assert res["ok"] is True
    assert res["multimodal_discrepancy_laws_proved"] == 3
    assert res["multimodal_theorem_ids"] == ["CONJ-AUTO-105", "CONJ-AUTO-106", "CONJ-AUTO-107"]
    assert res["single_modality_mirages_refuted"] == 3
    assert res["min_taste_score"] >= 0.60
    assert res["spurious_noise_laws_admitted"] == 0
    assert res["biba_blocked_direct_core_write"] is True
    assert all(op.operator_id.startswith(("MOP_80", "MOP_81", "MOP_82")) for op in res["promoted_operators"])


@pytest.mark.deep
def test_deep_v140_dream_multimodal_discrepancy_mcp_mode() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    out = svc.call_tool("dream", {"mode": "MULTIMODAL_DISCREPANCY", "seed": 20261400})
    assert out["ok"] is True
    assert out["mode"] == "MULTIMODAL_DISCREPANCY"
    assert out["multimodal_discrepancy_laws_proved"] == 3
    assert out["rp2350_pio_pdm_firmware_verified"] is True
    assert out["min_taste_score"] >= 0.60
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["edge_wake_idle_cloud_spend_usd"] == 0.0


@pytest.mark.deep
def test_deep_v140_multimodal_epoch_isolated_13_predicates(
    _v140_epoch_bundle: tuple[dict[str, Any], DreamScopedStore],
) -> None:
    res, _ = _v140_epoch_bundle
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 13
    tel = res["multimodal_v140_telemetry"]
    assert tel["small_sample_24row_pareto_verified"] is True
    assert tel["capsule_true_taste_persisted"] is True
    assert tel["rp2350_pio_pdm_firmware_verified"] is True
    assert tel["multimodal_discrepancy_laws_proved"] == 3
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["inline_completion_bytes"] <= 24576
    assert tel["total_theorems_indexed"] == 107
    assert tel["max_plan_id"] >= 69
    assert tel["max_mop_id"] >= 80


@pytest.mark.deep
def test_deep_v140_post_epoch_wake_recall_multi_axis_taste_audit(
    _v140_epoch_bundle: tuple[dict[str, Any], DreamScopedStore],
) -> None:
    res, mem_store = _v140_epoch_bundle
    cap = res["wake_capsule"]
    tti = cap["theorem_taste_index"]
    assert len(tti) == 107
    for tid in ("CONJ-AUTO-100", "CONJ-AUTO-105", "CONJ-AUTO-106", "CONJ-AUTO-107"):
        assert tid in tti
        assert float(tti[tid]["epistemic_taste_score"]) >= 0.60
        for axis in ("cross_domain_reach", "delta_r_svd", "falsifiability_sharpness"):
            assert axis in tti[tid]

    eng = AtDreamSovereignEngine(store=mem_store, repo_root=REPO_ROOT)
    for tid in ("CONJ-AUTO-100", "CONJ-AUTO-105", "CONJ-AUTO-106", "CONJ-AUTO-107"):
        rec = eng.wake_recall(f"Recall {tid} physical invariant", top_k=3)
        assert rec["capsule_true_taste_persisted"] is True
        assert float(rec["hippocampus_recall"]["core_subspace_leakage_l2"]) < 1e-12
        top0 = rec["hippocampus_recall"]["top_resonances"][0]
        assert top0["item_id"] == tid
        assert float(top0["taste_score"]) >= 0.60
        assert isinstance(top0["taste_axes"], dict)

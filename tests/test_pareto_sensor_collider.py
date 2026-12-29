"""Tests for Project Dreamland v12.0 — Pareto Noisy-Sensor Collider, Centennial CONJ-AUTO-100+ & GCS Hot-Reload."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import (
    HIPPOCAMPUS_CAPSULE_OBJECT,
    HIPPOCAMPUS_SVD_CORE_OBJECT,
    AtDreamSovereignEngine,
    AtomicOverlayStore,
)
from dreamland.cognitive_microkernel import TaintLevel
from dreamland.daemon import IncubationDaemon
from dreamland.open_collider import CompositionalMCTSDiscoverer
from dreamland.pareto_sensor_collider import (
    PARETO_COMBINATORS,
    CentennialParetoObservatory,
    ParetoNoisySensorCollider,
    RationalLatticeSnapper,
    build_weak_integral_table,
    generate_noisy_damped_oscillator_trajectories,
    generate_noisy_decoy_stream,
    generate_noisy_rotary_stream,
    generate_noisy_tetra_stream,
    has_noisy_float_data,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
MASTER_KEY = "test-master-key-dreamland-v12-0000000000"
OWNER_PASSCODE = "dreamland-test-passcode-v12"


# ---------------------------------------------------------------------------
# Fast Tier (18 ultra-fast unit tests, < 0.3s total)
# ---------------------------------------------------------------------------


def test_version_120_and_tool_count() -> None:
    assert VERSION == "17.4.1"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES


def test_pareto_combinators_registered() -> None:
    assert len(PARETO_COMBINATORS) >= 3
    assert all(isinstance(c, str) and c for c in PARETO_COMBINATORS)


def test_rational_lattice_snapper_exact_integers() -> None:
    snapper = RationalLatticeSnapper(q_max=24)
    res = snapper.snap_vector(
        np.array([1.0, -2.0, 3.0]),
        feature_names=["a", "b", "c"],
        feature_degrees=[2, 2, 1],
    )
    assert res is not None
    assert res.int_coeffs == (1, -2, 3)
    assert res.mdl_model_bits > 0.0
    assert "==" in res.expr


def test_rational_lattice_snapper_common_denominator_q12() -> None:
    snapper = RationalLatticeSnapper(q_max=24)
    # Ratios 4 : -1 : -1 : -1 : -1 : 12 scaled by 0.083333...
    raw = np.array([4.0, -1.0, -1.0, -1.0, -1.0, 12.0], dtype=np.float64) / 12.0
    raw += np.array([0.0005, -0.0003, 0.0002, -0.0002, 0.0001, 0.0])
    res = snapper.snap_vector(
        raw,
        feature_names=["c0", "c1", "c2", "c3", "c4", "c5"],
        feature_degrees=[2, 2, 2, 2, 2, 2],
    )
    assert res is not None
    assert res.int_coeffs == (4, -1, -1, -1, -1, 12)
    assert res.max_snap_rel_err <= 0.02


def test_rational_lattice_snapper_rejects_degenerate_vectors() -> None:
    snapper = RationalLatticeSnapper(q_max=24)
    assert snapper.snap_vector(np.zeros(4), ["a", "b", "c", "d"], [1, 1, 1, 1]) is None
    assert snapper.snap_vector(np.array([1.0, 0.0, 0.0]), ["a", "b", "c"], [1, 1, 1]) is None
    assert snapper.snap_vector(np.array([float("nan"), 1.0]), ["a", "b"], [1, 1]) is None


def test_rational_lattice_snapper_rejects_bad_q_max() -> None:
    with pytest.raises(ValueError):
        RationalLatticeSnapper(q_max=0)


def test_has_noisy_float_data_detects_floats_vs_exact_ints() -> None:
    assert has_noisy_float_data(columns={"c0": [1, 2, 3], "c1": [4, 5, 6]}, min_rows=3) is False
    assert has_noisy_float_data(columns={"c0": [1.1234, 2.5678, 3.9012], "c1": [4.0, 5.0, 6.0]}, min_rows=3) is True
    assert has_noisy_float_data(columns={"c0": [1.1234, 2.5678, 3.9012], "c1": [4.0, 5.0, 6.0]}) is False  # < 12 rows
    assert has_noisy_float_data(rows=[{"x": 1.23456, "y": -0.98765}], min_rows=1) is True
    assert has_noisy_float_data(columns=None, rows=None) is False


def test_weak_integral_table_emits_multiscale_windows() -> None:
    rows = []
    for tid in range(2):
        for s in range(10):
            rows.append({"traj": f"T{tid}", "t": 0.25 * s, "x": float(s) * 0.1, "v": float(10 - s) * 0.1})
    cols, mat = build_weak_integral_table(rows=rows, trajectory_id_col="traj", time_col="t", window=4)
    assert cols == ["col_0", "col_1", "col_2", "col_3", "col_4"]
    assert mat.ndim == 2 and mat.shape[1] == 5 and mat.shape[0] > 10
    assert np.all(np.isfinite(mat))


def test_weak_integral_table_requires_two_state_columns() -> None:
    with pytest.raises(ValueError):
        build_weak_integral_table(
            rows=[{"traj": "T0", "t": 0.0, "x": 1.0}],
            trajectory_id_col="traj",
            time_col="t",
        )


def test_pareto_frontier_dominance_filters_dominated_points() -> None:
    collider = ParetoNoisySensorCollider()
    cands = [
        {"mdl_model_bits": 20.0, "nll_bits": 10.0, "ll_gain_per_bit": 5.0, "expr": "a == b"},
        {"mdl_model_bits": 25.0, "nll_bits": 12.0, "ll_gain_per_bit": 4.0, "expr": "c == d"},  # dominated
        {"mdl_model_bits": 30.0, "nll_bits": 5.0, "ll_gain_per_bit": 6.0, "expr": "e == f"},
    ]
    frontier = collider._compute_pareto_frontier(cands)
    exprs = {c["expr"] for c in frontier}
    assert exprs == {"a == b", "e == f"}


def test_pareto_collider_abstains_on_insufficient_rows() -> None:
    res = ParetoNoisySensorCollider().discover_from_noisy_table(
        dataset_id="tiny_ds",
        columns={"col_0": [1.1, 2.2, 3.3], "col_1": [4.4, 5.5, 6.6]},
    )
    assert res["abstained"] is True
    assert res["abstention_reason"] == "INSUFFICIENT_ROWS_FOR_HOLDOUT"
    assert res["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)


def test_open_collider_idle_pareto_noisy_mode() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    res = eng.run_open_collider(dataset_id="idle_p", discovery_mode="PARETO_NOISY")
    assert res["ok"] is True
    assert res["discovery_mode_used"] == "PARETO_NOISY"
    assert res["abstained"] is True
    assert res["taint_in"] == 3 and res["taint_out"] == 3
    assert "pareto_frontier" in res and "selected_knee" in res


def test_open_collider_rejects_unknown_mode() -> None:
    with pytest.raises(ValueError):
        CompositionalMCTSDiscoverer().discover_from_table(
            dataset_id="bad",
            columns={"col_0": [1, 2], "col_1": [3, 4]},
            discovery_mode="BOGUS_MODE",
        )


def test_open_collider_auto_cascades_noisy_float_stream() -> None:
    cols, _ = generate_noisy_tetra_stream(n_rows=48, seed=20261202)
    store = DreamScopedStore(InMemoryGcsStore())
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    res = eng.run_open_collider(dataset_id="auto_tetra_noisy", columns=cols, discovery_mode="AUTO")
    assert res["ok"] is True
    assert res["discovery_mode_used"] == "PARETO_NOISY"
    assert res["pareto_cascade_triggered"] is True
    assert res["abstained"] is False
    assert res["taint_in"] == 3
    assert res["taint_out"] == int(TaintLevel.VERIFIED_WORKSPACE)
    assert res["epistemic_relation_class"] == "EMPIRICAL_PARETO_MANIFOLD"
    assert res["selected_knee"] is not None
    assert eng._last_pareto_telemetry is not None


def test_open_collider_explicit_pareto_noisy_preserves_empirical_taint() -> None:
    cols, _ = generate_noisy_rotary_stream(n_rows=48, seed=20261201)
    store = DreamScopedStore(InMemoryGcsStore())
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    res = eng.run_open_collider(dataset_id="exp_rot_noisy", columns=cols, discovery_mode="PARETO_NOISY")
    assert res["ok"] is True
    assert res["taint_namespace"] == "sensory.raw.pareto.exp_rot_noisy"
    assert res["abstained"] is False
    assert res["taint_out"] == 1
    assert res["epistemic_relation_class"] == "EMPIRICAL_PARETO_MANIFOLD"
    assert res["ville_log_wealth_bits"] >= 15.0


def test_store_get_generation_tracks_writes() -> None:
    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    assert scoped.get_generation(HIPPOCAMPUS_CAPSULE_OBJECT) == 0
    g1, _ = scoped.write_json(HIPPOCAMPUS_CAPSULE_OBJECT, {"v": 1})
    assert scoped.get_generation(HIPPOCAMPUS_CAPSULE_OBJECT) == g1
    g2, _ = scoped.write_json(HIPPOCAMPUS_CAPSULE_OBJECT, {"v": 2})
    assert g2 > g1
    assert scoped.get_generation(HIPPOCAMPUS_CAPSULE_OBJECT) == g2


def test_healthz_and_console_expose_pareto_and_hot_reload_fields() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    hz = client.get("/healthz")
    assert hz.status_code == 200
    hd = hz.json()
    assert hd["version"] == "17.4.1"
    assert hd["pareto_collider_ready"] is True
    assert "total_theorems_indexed" in hd
    assert "capsule_generation" in hd
    assert "svd_generation" in hd
    assert "hot_reload_count" in hd

    pg = client.get("/console")
    assert pg.status_code == 200
    assert "Pareto Noisy-Sensor Collider Telemetry" in pg.text
    assert "Hot-Reloads:" in pg.text

    ev = client.get("/console/events?once=true")
    assert ev.status_code == 200
    assert "event: pareto_telemetry" in ev.text
    assert "event: cortical_telemetry" in ev.text


def test_noisy_stream_generators_produce_finite_outliers() -> None:
    rot_cols, _ = generate_noisy_rotary_stream(n_rows=48, seed=11)
    tet_cols, _ = generate_noisy_tetra_stream(n_rows=48, seed=12)
    dmp_rows, _ = generate_noisy_damped_oscillator_trajectories(n_trajs=4, steps=10, seed=13)
    assert len(rot_cols["col_0"]) == 48
    assert len(tet_cols["col_0"]) == 48
    assert len(dmp_rows) == 40
    assert np.all(np.isfinite(np.asarray(list(rot_cols.values()), dtype=np.float64)))
    assert np.all(np.isfinite(np.asarray(list(tet_cols.values()), dtype=np.float64)))


# ---------------------------------------------------------------------------
# Deep Tier (6 end-to-end Pareto / Centennial / Epoch tests)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_deep_noisy_rotary_pareto_discovery() -> None:
    cols, sigmas = generate_noisy_rotary_stream(n_rows=84, seed=20261201)
    res = ParetoNoisySensorCollider(seed=20261200).discover_from_noisy_table(
        dataset_id="deep_rotary",
        columns=cols,
        sensor_sigma_map=sigmas,
        include_degree1=True,
    )
    assert res["abstained"] is False
    assert res["taint_out"] == int(TaintLevel.VERIFIED_WORKSPACE)
    assert res["epistemic_relation_class"] == "EMPIRICAL_PARETO_MANIFOLD"
    assert res["chi2_red_holdout"] <= 4.0
    assert res["ville_log_wealth_bits"] >= 15.0


@pytest.mark.deep
def test_deep_noisy_tetra_outlier_masked_discovery() -> None:
    cols, sigmas = generate_noisy_tetra_stream(n_rows=84, seed=20261202)
    res = ParetoNoisySensorCollider(seed=20261200).discover_from_noisy_table(
        dataset_id="deep_tetra",
        columns=cols,
        sensor_sigma_map=sigmas,
    )
    assert res["abstained"] is False
    assert res["outliers_masked_count"] >= 4
    assert res["selected_knee"] is not None
    assert "col_0**2" in res["selected_knee"]["equation_expr"]


@pytest.mark.deep
def test_deep_weak_form_damped_oscillator_discovery() -> None:
    rows, sigmas = generate_noisy_damped_oscillator_trajectories(n_trajs=10, steps=14, seed=20261203)
    res = ParetoNoisySensorCollider(seed=20261200).discover_from_noisy_table(
        dataset_id="deep_damped_wf",
        rows=rows,
        trajectory_id_col="traj",
        time_col="t",
        sensor_sigma_map=sigmas,
    )
    assert res["abstained"] is False
    assert res["outliers_masked_count"] >= 1
    assert res["ville_log_wealth_bits"] >= 15.0


@pytest.mark.deep
def test_deep_three_noisy_decoys_abstain() -> None:
    collider = ParetoNoisySensorCollider(seed=20261200)
    for idx, kind in enumerate(("colored_ar1", "quantized_random_walk", "impulse_spike_drift")):
        cols, sigmas = generate_noisy_decoy_stream(kind, n_rows=80, seed=20261290 + idx)
        res = collider.discover_from_noisy_table(
            dataset_id=f"decoy_{kind}",
            columns=cols,
            sensor_sigma_map=sigmas,
        )
        assert res["abstained"] is True, f"Decoy {kind} failed to abstain: {res}"
        assert res["taint_out"] == int(TaintLevel.UNTRUSTED_WEB)


def _write_journal_prefix(dst_jdir: Path, count: int) -> Path:
    dst_jdir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "docs/dreamland/journals/chronicles_ledger.jsonl"
    lines = src.read_text(encoding="utf-8").splitlines()[:count]
    (dst_jdir / "chronicles_ledger.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dst_jdir


@pytest.mark.deep
def test_deep_centennial_pareto_observatory_conj_auto_100(tmp_path: Path) -> None:
    daemon = IncubationDaemon.boot_from_journals(_write_journal_prefix(tmp_path / "j509", 509), seed=42)
    out = CentennialParetoObservatory(seed=20261200).execute_observatory(
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        existing_operator_ids=["MOP_74_TETRA_ACOUSTIC_PARETO_SEED"],
        epoch=1,
        generation=26,
    )
    assert out["ok"] is True
    assert out["centennial_conj_auto_100_certified"] is True
    ids = [t.theorem_id for t in out["theorems"]]
    assert ids == ["CONJ-AUTO-99", "CONJ-AUTO-100", "CONJ-AUTO-101"]
    assert out["min_taste_score"] >= 0.58
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["noise_decoy_streams_abstained_count"] == 3
    assert len(out["refutations"]) == 3
    assert out["biba_blocked_direct_core_write"] is True
    assert len(out["promoted_operators"]) >= 1
    assert all(op.operator_id.startswith(("MOP_75", "MOP_76", "MOP_77")) for op in out["promoted_operators"])


@pytest.mark.deep
def test_deep_pareto_centennial_v120_epoch_isolated(tmp_path: Path) -> None:
    dst_docs = tmp_path / "dreamland"
    shutil.copytree(REPO_ROOT / "docs/dreamland", dst_docs)
    _write_journal_prefix(dst_docs / "journals", 509)
    mem_store = DreamScopedStore(InMemoryGcsStore())
    from dreamland.autonomy import FreeRunningAutonomyHarness

    res = FreeRunningAutonomyHarness.run_pareto_centennial_v120_epoch(
        journals_dir=dst_docs / "journals",
        sidecars_dir=dst_docs / "sidecars",
        scorecard_path=dst_docs / "AUTONOMY_SCORECARD.md",
        capsule_path=dst_docs / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=dst_docs / "HIPPOCAMPUS_WAKE_BRIEF.md",
        store=mem_store,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 11.5,
            "full_suite_duration_s": 11.5,
            "speedup_factor": 4.7,
            "passed": 324,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=35,
        deep_tier_duration_s=18.5,
        cloud_run_deployed_v120=True,
        cloud_run_revision="dream-mcp-cortex-test-v120",
        gcs_sidecar_hot_reload_verified=True,
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    tel = res["pareto_v120_telemetry"]
    assert tel["centennial_conj_auto_100_certified"] is True
    assert tel["total_theorems_indexed"] >= 101
    assert tel["spurious_noise_laws_admitted"] == 0
    assert tel["inline_completion_bytes"] <= 24576
    assert tel["max_plan_id"] >= 67
    assert tel["max_mop_id"] >= 75
    assert mem_store.get_generation(HIPPOCAMPUS_CAPSULE_OBJECT) > 0
    assert mem_store.get_generation(HIPPOCAMPUS_SVD_CORE_OBJECT) > 0

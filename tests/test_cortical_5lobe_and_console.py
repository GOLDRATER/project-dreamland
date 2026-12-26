"""Unit and deep tests for 5-lobe 512-dim cartography, Tool #10 dream_open_collider, PLAN-63+ monotonicity & /console SSE."""

from __future__ import annotations

import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine, AtomicOverlayStore
from dreamland.cortical_512 import CORTICAL_5_LOBES, Cortical5LobeAtlas, classify_item_to_lobe


def test_5_lobe_atlas_partitions_480_modes_orthogonally() -> None:
    rng = np.random.default_rng(20261000)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)), mode="reduced")
    b_r = rng.standard_normal((512, 64))
    a_raw = rng.standard_normal((64, 512))
    p_perp = np.eye(512) - (u_core @ u_core.T)
    a_r = a_raw @ p_perp

    atlas = Cortical5LobeAtlas().compute_atlas(
        u_core_512=u_core,
        b_r_512=b_r,
        a_r_512=a_r,
        items=[
            {"item_id": "T1", "summary": "simplex binomial eulerian dodgson"},
            {"item_id": "T2", "summary": "so3 cayley rodrigues lie bracket lorentz"},
            {"item_id": "T3", "summary": "kepler orbit angular momentum casimir"},
            {"item_id": "T4", "summary": "silicon sram pomdp mpc mvcc taint"},
            {"item_id": "T5", "summary": "cross bridge isomorphism dc_macro mcts"},
        ],
    )
    assert atlas["lobe_count"] == 5
    assert atlas["modes_per_lobe"] == 96
    assert atlas["total_null_space_capacity"] == 480
    assert atlas["mutually_orthogonal_verified"] is True
    assert atlas["core_to_atlas_leakage_fro"] < 1e-11
    assert sum(l["capacity"] for l in atlas["lobes"]) == 480
    assert len(CORTICAL_5_LOBES) == 5


def test_lobe_classifier_routes_each_domain_correctly() -> None:
    assert classify_item_to_lobe("simplex dodgson hankel") == "LOBE_1_DISCRETE"
    assert classify_item_to_lobe("so3 cayley lorentz minkowski") == "LOBE_2_LIE_PROJECTIVE"
    assert classify_item_to_lobe("kepler orbit casimir hamiltonian") == "LOBE_3_HAMILTONIAN_DYNAMICAL"
    assert classify_item_to_lobe("silicon pomdp mvcc biba taint") == "LOBE_4_SILICON_POMDP"
    assert classify_item_to_lobe("cross bridge isomorphism dc_macro") == "LOBE_5_CROSS_LOBE_ISOMORPHISMS"


def test_dream_open_collider_tool_10_discovers_and_abstains() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES

    # Law table -> promoted to TaintLevel 0
    triples = [
        (3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29),
        (9, 40, 41), (12, 35, 37), (11, 60, 61), (13, 84, 85), (16, 63, 65),
    ]
    res_law = svc.call_tool(
        "dream_open_collider",
        {
            "dataset_id": "test_pythag",
            "columns": {
                "col_0": [str(a) for a, _, _ in triples],
                "col_1": [str(b) for _, b, _ in triples],
                "col_2": [str(c) for _, _, c in triples],
            },
            "prove_so3_suite": True,
        },
    )
    assert res_law["ok"] is True
    assert res_law["taint_in"] == 3
    assert res_law["taint_out"] == 0
    assert res_law["discovered_count"] >= 1
    assert res_law["so3_matrix_suite"]["all_proved"] is True

    # Noise table (incompressible SHA-256) -> stays at TaintLevel 3, abstains
    import hashlib

    res_noise = svc.call_tool(
        "dream_open_collider",
        {
            "dataset_id": "test_noise",
            "columns": {
                f"col_{c}": [
                    str((int(hashlib.sha256(f"n|{r}|{c}".encode()).hexdigest()[:6], 16) % 9973) - 4986)
                    for r in range(18)
                ]
                for c in range(4)
            },
        },
    )
    assert res_noise["abstained"] is True
    assert res_noise["taint_out"] == 3


def test_dream_mode_open_collider_and_rational_proof_kernel() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    out = eng.dream(mode="OPEN_COLLIDER", dataset_id="mode_check", prove_so3_suite=True)
    assert out["ok"] is True and out["so3_matrix_suite"]["all_proved"] is True

    pk_rat = eng.dream(
        mode="PROOF_KERNEL",
        conjecture_id="PK-RAT-1",
        candidate_expr="(x**2 - 1)/(x - 1)",
        reference_expr="x + 1",
    )
    assert pk_rat["ok"] is True
    assert pk_rat["certificate"]["status"] == "PROOF_CERTIFIED_UNIVERSAL"

    pk_mat = eng.dream(mode="PROOF_KERNEL", matrix_suite=True)
    assert pk_mat["ok"] is True and pk_mat["matrix_suite"]["all_proved"] is True


def test_sovereign_horizon_increments_monotonically_past_plan_63() -> None:
    backing = InMemoryGcsStore()
    scoped = DreamScopedStore(backing)
    scoped.write_json(
        "dreamland/hippocampus/latest_capsule.json",
        {
            "capsule_sha256": "abc123",
            "journal_merkle_head_sha256": "def456",
            "max_plan_id": 63,
            "max_mop_id": 67,
            "autonomy_scorecard_summary": {"A_dreamland": 0.94, "ENR": 1.0},
        },
    )
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=scoped))
    res = eng.evaluate_sovereign_horizon(
        propose_plan_title="NEXT_HORIZON_AFTER_V10",
        propose_plan_rationale="Verify monotonic PLAN-64 allocation without PLAN-55 drift.",
    )
    assert res["proposed_horizon_plan"]["plan_id"] == "PLAN-64"
    assert res["max_plan_id"] == 64
    assert res["max_mop_id"] >= 67


def test_console_html_and_sse_events_endpoint() -> None:
    app = create_dream_app(
        store=DreamScopedStore(InMemoryGcsStore()),
        auth_settings=AuthSettings(master_key="m" * 32, owner_passcode="p"),
    )
    client = TestClient(app)
    html_res = client.get("/console")
    assert html_res.status_code == 200
    assert "#0B132B" in html_res.text and "#D4AF37" in html_res.text
    assert "5-Lobe 512-Dim Cortical Occupancy" in html_res.text
    assert "WO-DRM-" in html_res.text

    sse_res = client.get("/console/events?once=true")
    assert sse_res.status_code == 200
    assert "text/event-stream" in sse_res.headers.get("content-type", "")
    assert "event: cortical_telemetry" in sse_res.text
    assert "event: work_order_bus" in sse_res.text
    for line in sse_res.text.splitlines():
        if line.startswith("data: "):
            parsed = json.loads(line[6:])
            assert "seq" in parsed


@pytest.mark.deep
def test_deep_5_lobe_basis_exact_mutual_orthogonality_across_all_pairs() -> None:
    rng = np.random.default_rng(9999)
    u_core, _ = np.linalg.qr(rng.standard_normal((512, 32)), mode="reduced")
    q_perp = Cortical5LobeAtlas().build_null_space_basis(u_core)
    assert q_perp.shape == (512, 480)
    assert float(np.linalg.norm(u_core.T @ q_perp, ord="fro")) < 1e-12
    assert float(np.linalg.norm((q_perp.T @ q_perp) - np.eye(480), ord="fro")) < 1e-11
    for i in range(5):
        qi = q_perp[:, i * 96 : (i + 1) * 96]
        for j in range(i + 1, 5):
            qj = q_perp[:, j * 96 : (j + 1) * 96]
            assert float(np.linalg.norm(qi.T @ qj, ord="fro")) < 1e-12

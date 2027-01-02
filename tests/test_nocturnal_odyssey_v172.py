"""Project Dreamland v17.2.0 — Nocturnal Odyssey (PLAN-82) verification suite.

Fast tier (default, `-m "not deep"`): zero JAX imports, verifies Acts I-IV pure-NumPy/Z3 parity,
O(1) Order-2 Telescoping Ville & watermark corroboration, 7-guardrail boundary map, meta-scars,
CONJ-AUTO-116 reservation + CONJ-AUTO-117..119 promotion, CLI, zero-refresh @Dream routing,
/console SSE, /observatory asset, and public scrub.

Deep tier (`-m deep`): live JAX JIT/vmap/value_and_grad parity & training, 32-branch fermionic
DPP-MCTS, 20,000-step Order-2 Ville torture, full 7-guardrail sweep, optional read-only sibling
peer capsule verification, and two-pass idempotent `run_nocturnal_v172_epoch` sandbox verification.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.scrubber import scrub_text
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cli import main as cli_main
from dreamland.deep_latent_distiller import (
    JaxKoopmanHamiltonianAutoencoder,
    NeuralGuidedMCTSPrior,
    run_deep_latent_distillation_audit,
    verify_jax_numpy_grad_parity,
)
from dreamland.dpp_parallel_collider import (
    LiveScarHyperplaneBus,
    exact_dpp_logdet,
    incremental_logdet_add_vector,
    run_dpp_parallel_collider_audit,
)
from dreamland.dreamstem import (
    DREAMSTEM_CHANNELS,
    Order2TelescopingVilleGate,
    PreTriggerCausalRingBuffer,
    verify_order2_ville_and_watermark_corroboration,
)
from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness
from dreamland.guardrail_cartographer import (
    RESERVED_HARDWARE_THEOREM_ID,
    GuardrailBoundaryCartographer,
    SecondOrderMetaScarCollider,
    allocate_post_116_theorem_ids,
    build_morning_adventure_postcard_v172,
    promote_nocturnal_v172_theorems,
    run_nocturnal_odyssey_v172_audit,
    verify_nocturnal_capsule_and_crucible_peer,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


# ==============================================================================
# Fast Tier (zero JAX imports) — 16 tests
# ==============================================================================


def test_v172_version_and_ten_sorted_dream_tools() -> None:
    assert VERSION == "25.0.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_v172_act1_numpy_deep_latent_distills_and_rejects_decoys() -> None:
    assert "jax" not in sys.modules
    res = run_deep_latent_distillation_audit(use_jax=False, epochs=45, seed=20261720)
    assert res["ok"] is True
    assert res["jax_deep_latent_z3_distillation_verified"] is True
    assert res["neural_overfit_decoy_rejected"] is True
    assert res["spurious_noise_laws_admitted"] == 0
    assert res["raw_degree2_failed"] is True
    dist = res["distilled_law"]
    assert dist["z3_proof_status"] == "PROOF_CERTIFIED_UNIVERSAL"
    assert dist["mutants_killed"] == dist["mutants_total"] and dist["mutants_total"] > 0
    assert res["decoys_tested"] >= 3
    assert "jax" not in sys.modules


def test_v172_neural_guided_mcts_prior_scores_and_salience() -> None:
    ae = JaxKoopmanHamiltonianAutoencoder(seed=7)
    prior = NeuralGuidedMCTSPrior({"y1": 0.85, "y2": 0.15})
    s_high = prior.score_branch(["koopman", "shear"])
    s_low = prior.score_branch(["ville", "floor"])
    assert math.isfinite(s_high) and math.isfinite(s_low)
    assert s_high > s_low
    assert ae.taint_level == 3
    assert len(ae.params) > 0


def test_v172_act2_incremental_cholesky_matches_exact_slogdet() -> None:
    rng = np.random.default_rng(172)
    raw = rng.normal(size=(12, 8))
    raw = raw / np.linalg.norm(raw, axis=0, keepdims=True)
    alpha = 2.5
    chol = np.zeros((0, 0), dtype=np.float64)
    running_logdet = 0.0
    for k in range(raw.shape[1]):
        selected = raw[:, :k]
        cand = raw[:, k]
        delta, chol = incremental_logdet_add_vector(chol, selected, cand, alpha=alpha)
        running_logdet += delta
        exact = exact_dpp_logdet(raw[:, : k + 1], alpha=alpha)
        assert abs(running_logdet - exact) < 1e-11


def test_v172_act2_live_scar_hyperplane_bus_broadcast_and_prune() -> None:
    bus = LiveScarHyperplaneBus()
    w = bus.publish_witness(
        source_branch_id="branch-0",
        point={"n": 5},
        expected_val=4,
        refuted_expr="3 + n",
    )
    assert w is not None and w.witness_id.startswith("HYP-")
    w_dup = bus.publish_witness(
        source_branch_id="branch-1",
        point={"n": 5},
        expected_val=4,
        refuted_expr="3 + n",
    )
    assert w_dup is None
    assert len(bus.snapshot_witnesses()) == 1
    pruned, wid = bus.check_pruned("3 + n", remaining_probes_avoided=6)
    assert pruned is True and wid == w.witness_id
    ok_pruned, _ = bus.check_pruned("4", remaining_probes_avoided=6)
    assert ok_pruned is False
    assert bus.candidates_pruned_by_broadcast == 1
    assert bus.evaluations_saved == 6


def test_v172_act2_fermionic_dpp_collider_beats_bosonic() -> None:
    res = run_dpp_parallel_collider_audit(num_branches=16, neural_salience={"y1": 0.7, "y2": 0.3}, seed=20261722)
    assert res["ok"] is True
    assert res["fermionic_dpp_scar_broadcast_verified"] is True
    assert res["dpp_parallel_branches_tested"] >= 16
    assert res["dpp_logdet_gain"] > 0.0
    assert res["candidates_pruned_by_broadcast"] > 0
    assert res["evaluations_saved_by_broadcast"] > 0
    assert res["max_core_leakage_l2"] < 1e-12
    assert res["cholesky_vs_slogdet_parity_err"] < 1e-11


def test_v172_act3_order2_telescoping_ville_and_watermark_guard() -> None:
    gate = Order2TelescopingVilleGate(c_hub=3.5, wake_threshold_bits=20.0)
    assert gate.prior_mass(1) == pytest.approx(4.0 / (1 * 2 * 3))
    assert gate.tail_reserve(1) == pytest.approx(2.0 / (2 * 3))
    assert abs(gate.prior_mass(1) + gate.tail_reserve(1) - gate.tail_reserve(0)) < 1e-15
    # Single 12-sigma EMI spike must not wake
    r_spike = gate.step(residual=12.0, u_c=1.0, timestamp_ns=100_000_000)
    assert r_spike["wake_triggered"] is False
    assert r_spike["active_anchors"] == 2
    assert r_spike["dominance_v_tilde_lt_v_full"] is True
    # Two-frame future-watermark corroboration guard
    ring = PreTriggerCausalRingBuffer(horizon_ns=30_000_000_000, future_jump_corroboration_ns=5_000_000_000)
    ch = DREAMSTEM_CHANNELS[0]
    ring.append_frame(ch, timestamp_ns=1_000_000_000, values={"x": 1.0})
    glitch = ring.append_frame(ch, timestamp_ns=3_602_000_000_000, values={"x": 9.9})
    assert glitch.get("pending_corroboration") is True
    assert ring.latest_timestamp_ns == 1_000_000_000
    ring.append_frame(ch, timestamp_ns=2_000_000_000, values={"x": 1.1})
    assert ring.latest_timestamp_ns == 2_000_000_000
    rep = verify_order2_ville_and_watermark_corroboration()
    assert rep["ok"] is True and rep["order2_ville_dreamstem_upgraded"] is True


def test_v172_act3_seven_guardrail_boundaries_mapped_zero_breaches() -> None:
    res = GuardrailBoundaryCartographer().map_all_seven_guardrails()
    assert res["ok"] is True
    assert res["guardrail_boundaries_mapped_count"] == 7
    assert res["guardrails_breached_count"] == 0
    ids = {b["guardrail_id"] for b in res["guardrails"]}
    assert len(ids) == 7
    g6 = next(b for b in res["guardrails"] if "G6" in b["guardrail_id"])
    assert g6["first_counterexample_prime_n"] == 521
    assert g6["caught_by_z3_gate"] is True


def test_v172_act4_meta_scar_collider_discovers_classes() -> None:
    jdir = REPO_ROOT / "docs" / "dreamland" / "journals"
    res = SecondOrderMetaScarCollider().mine_meta_scars(jdir)
    assert res["ok"] is True
    assert res["meta_scar_classes_discovered"] >= 2
    assert res["vol2_entries_scanned"] > 0


def test_v172_conj_auto_116_strictly_reserved_and_117_to_119_promoted() -> None:
    class _Dummy:
        def __init__(self, tid: str) -> None:
            self.theorem_id = tid

    dummy_115 = [_Dummy(f"CONJ-AUTO-{i:02d}") for i in range(1, 116)]
    tids = allocate_post_116_theorem_ids(dummy_115, count=3)
    assert tids == ["CONJ-AUTO-117", "CONJ-AUTO-118", "CONJ-AUTO-119"]
    assert RESERVED_HARDWARE_THEOREM_ID not in tids

    promo = promote_nocturnal_v172_theorems(existing_theorems=dummy_115)
    assert promo["ok"] is True
    assert promo["conj_auto_116_reserved_unminted"] is True
    assert promo["promoted_theorem_ids"] == ["CONJ-AUTO-117", "CONJ-AUTO-118", "CONJ-AUTO-119"]
    assert promo["min_taste_score"] >= 0.65
    for c_rec in promo["registered_concepts"]:
        assert {"concept_id", "args", "body", "description"}.issubset(c_rec.keys())


def test_v172_unified_audit_and_morning_postcard_scrubbed() -> None:
    res = run_nocturnal_odyssey_v172_audit(repo_root=REPO_ROOT, num_branches=16, use_jax=False, write_docs=False)
    assert res["ok"] is True
    assert res["conj_auto_116_reserved_unminted"] is True
    assert res["total_theorems_indexed"] == 118
    assert res["spurious_noise_laws_admitted"] == 0
    assert res["guardrail_boundaries_mapped_count"] == 7
    assert res["meta_scar_classes_discovered"] >= 2
    assert res["actual_spend_executed_usd"] == 0.0
    assert res["self_requeue_work_orders_published"] == 0
    pc = build_morning_adventure_postcard_v172(res, repo_root=REPO_ROOT, write_markdown=False)
    scrub_text(pc["markdown"], "MORNING_ADVENTURE_POSTCARD_V172.md")
    assert "CONJ-AUTO-116" in pc["markdown"]


def test_v172_cli_nocturnal_odyssey_all_actions(capsys: pytest.CaptureFixture[str]) -> None:
    for act in ("audit", "run-adventure", "guardrails", "morning-postcard"):
        rc = cli_main(["nocturnal-odyssey", "--action", act, "--json"])
        assert rc == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True
        if act == "audit":
            assert out["guardrail_boundaries_mapped_count"] == 7
            assert out["conj_auto_116_reserved_unminted"] is True


def test_v172_at_dream_and_mcp_zero_refresh_routing() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    for mode, action in (
        ("NOCTURNAL_ODYSSEY", "NOCTURNAL_ODYSSEY_AUDIT"),
        ("NOCTURNAL_ODYSSEY", "DPP_DEEP_LATENT_AUDIT"),
        ("NOCTURNAL_ODYSSEY", "GUARDRAIL_CARTOGRAPHY_AUDIT"),
        ("NOCTURNAL_ODYSSEY", "MORNING_POSTCARD"),
        ("WAKE", "NOCTURNAL_ODYSSEY_AUDIT"),
        ("REALITY", "GUARDRAIL_CARTOGRAPHY_AUDIT"),
        ("HORIZON", "MORNING_POSTCARD"),
    ):
        res = svc.call_tool("dream", {"mode": mode, "action": action})
        assert res["ok"] is True
        assert res.get("overlay_mutated") is False


def test_v172_http_health_console_sse_and_observatory() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=store)
    client = TestClient(app)

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "25.0.0"
    assert hd["tool_count"] == 10
    assert hd["nocturnal_v172_ready"] is True
    assert hd["conj_auto_116_reserved_unminted"] is True
    assert hd["guardrail_boundaries_mapped_count"] == 7
    assert hd["actual_spend_executed_usd"] == 0.0

    c = client.get("/console")
    assert c.status_code == 200
    assert "nocturnal-odyssey-v172-badge" in c.text
    assert "nocturnal-v172-card" in c.text
    assert "CONJ-AUTO-116 RESERVED" in c.text

    ev = client.get("/console/events?once=true")
    assert ev.status_code == 200
    assert "event: nocturnal_v172_telemetry" in ev.text

    obs = client.get("/observatory")
    assert obs.status_code == 200
    assert "panel-nocturnal-status" in obs.text
    assert "badge-nocturnal" in obs.text
    assert "@compute" in obs.text


def test_v172_capsule_roundtrip_verified() -> None:
    res = verify_nocturnal_capsule_and_crucible_peer(REPO_ROOT, check_sibling_peer=False)
    assert res["ok"] is True
    assert res["oci_iroh_capsule_roundtrip_verified"] is True
    assert res["proof_blake3_digest"]
    assert res["witness_blake3_digest"]
    assert res["crucible_peer_capsule_verified"] is True


def test_v172_gemini_md_bounds_and_public_scrub_clean() -> None:
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini_lines) <= 300
    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True, pub["violations"][:5]
    assert hw["ok"] is True, hw["violations"][:5]


# ==============================================================================
# Deep Tier (`-m deep`) — 7 tests
# ==============================================================================


@pytest.mark.deep
def test_v172_deep_live_jax_grad_parity_and_training() -> None:
    res = run_deep_latent_distillation_audit(use_jax=True, epochs=50, seed=20261720)
    assert res["ok"] is True
    train_rep = res["distilled_law"]["training_report"]
    assert train_rep["backend_used"] == "jax_jit_vmap_x64"
    assert res["jax_deep_latent_z3_distillation_verified"] is True
    assert res["neural_overfit_decoy_rejected"] is True
    assert res["spurious_noise_laws_admitted"] == 0
    assert train_rep["loss_reduction_pct"] > 50.0
    assert res["jax_numpy_grad_parity"]["ok"] is True


@pytest.mark.deep
def test_v172_deep_jax_vs_numpy_single_step_gradient_parity() -> None:
    rep = verify_jax_numpy_grad_parity(seed=172)
    assert rep["ok"] is True
    assert float(rep["loss_abs_diff"]) < 1e-12
    assert float(rep["max_grad_abs_diff"]) < 1e-12


@pytest.mark.deep
def test_v172_deep_32_branch_fermionic_dpp_mcts() -> None:
    res = run_dpp_parallel_collider_audit(num_branches=32, neural_salience={"y1": 0.85, "y2": 0.15}, seed=20261729)
    assert res["ok"] is True
    assert res["dpp_parallel_branches_tested"] >= 32
    assert res["dpp_logdet_gain"] > 0.0
    assert res["candidates_pruned_by_broadcast"] > 0
    assert res["max_core_leakage_l2"] < 1e-12


@pytest.mark.deep
def test_v172_deep_20k_order2_ville_stationary_and_drift_torture() -> None:
    gate = Order2TelescopingVilleGate(c_hub=3.5, wake_threshold_bits=25.0)
    rng = np.random.default_rng(17200)
    ts_stat = np.arange(1, 20_001, dtype=np.int64) * 100_000_000
    res_stat = rng.normal(0.0, 1.0, size=20_000)
    ucs_stat = np.ones(20_000, dtype=np.float64)
    out_stat = gate.run_batch(ts_stat, res_stat, ucs_stat, stop_on_wake=False)
    assert out_stat["wake_triggered"] is False
    assert out_stat["dominance_v_tilde_lt_v_full"] is True
    assert gate.step_count == 20_000

    # Sustained 1.8-sigma shift MUST still wake cleanly after 20k quiet steps (zero sleep blindness)
    ts_drift = np.arange(20_001, 20_401, dtype=np.int64) * 100_000_000
    res_drift = 1.8 + rng.normal(0.0, 0.4, size=400)
    ucs_drift = np.ones(400, dtype=np.float64)
    out_drift = gate.run_batch(ts_drift, res_drift, ucs_drift, stop_on_wake=True)
    assert out_drift["wake_triggered"] is True


@pytest.mark.deep
def test_v172_deep_seven_guardrail_cartography_zero_breaches() -> None:
    res = GuardrailBoundaryCartographer().map_all_seven_guardrails()
    assert res["ok"] is True
    assert res["guardrail_boundaries_mapped_count"] == 7
    assert res["guardrails_breached_count"] == 0
    by_id = {b["guardrail_id"]: b for b in res["guardrails"]}
    assert any("G7" in k and b["backend"] == "z3_smt" for k, b in by_id.items())
    assert any("G6" in k and b["first_counterexample_prime_n"] == 521 for k, b in by_id.items())


@pytest.mark.deep
def test_v172_deep_nocturnal_capsule_and_sibling_peer_check() -> None:
    res = verify_nocturnal_capsule_and_crucible_peer(REPO_ROOT)
    assert res["ok"] is True
    assert res["oci_iroh_capsule_roundtrip_verified"] is True
    assert res["crucible_peer_capsule_verified"] is True
    if (REPO_ROOT.parent / "project-crucible" / ".venv" / "bin" / "crucible").is_file():
        assert res["crucible_peer_status"] == "VERIFIED_READ_ONLY"


@pytest.mark.deep
def test_v172_deep_two_pass_idempotent_nocturnal_v172_epoch_sandbox(tmp_path: Path) -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness
    from dreamland.daemon import IncubationDaemon
    from dreamland.journals import CognitiveJournalEngine

    jcopy = tmp_path / "journals"
    scopy = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jcopy)
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", scopy)
    sc_path = tmp_path / "AUTONOMY_SCORECARD.md"
    omni_dir = tmp_path / "omnibus"
    omni_dir.mkdir(parents=True, exist_ok=True)

    r1 = FreeRunningAutonomyHarness.run_nocturnal_v172_epoch(
        journals_dir=jcopy,
        sidecars_dir=scopy,
        capsule_path=scopy / "latest_capsule.json",
        scorecard_path=sc_path,
        omnibus_v172_path=omni_dir / "NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        morning_postcard_path=scopy / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={"passed": 535, "failed": 0, "full_suite_duration_s": 9.5},
        deep_tier_pytest_passed=111,
        deep_tier_duration_s=60.0,
    )
    assert r1["ok"] is True
    assert r1["nocturnal_v172_telemetry"]["conj_auto_116_reserved_unminted"] is True
    assert r1["nocturnal_v172_telemetry"]["total_theorems_indexed"] >= 118
    assert r1["nocturnal_v172_telemetry"]["inline_completion_bytes"] <= 24576
    assert r1["acceptance_predicate_report"]["passed"] is True
    n_entries_1 = len(CognitiveJournalEngine(jcopy).entries)

    # Fresh boot MUST rehydrate CONJ-AUTO-117..119 without CONJ-AUTO-116
    reboot = IncubationDaemon.boot_from_journals(jcopy, seed=42)
    reboot_ids = {str(t.theorem_id) for t in reboot.endogenous_theorems}
    assert "CONJ-AUTO-116" not in reboot_ids
    assert {"CONJ-AUTO-117", "CONJ-AUTO-118", "CONJ-AUTO-119"}.issubset(reboot_ids)

    # Second pass MUST be strictly idempotent (zero duplicate journal entries)
    r2 = FreeRunningAutonomyHarness.run_nocturnal_v172_epoch(
        journals_dir=jcopy,
        sidecars_dir=scopy,
        capsule_path=scopy / "latest_capsule.json",
        scorecard_path=sc_path,
        omnibus_v172_path=omni_dir / "NOTEBOOK_V9_TO_V172_OMNIBUS.md",
        morning_postcard_path=scopy / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        write_docs=False,
        defer_store_writes=True,
        simd_pytest_telemetry={"passed": 535, "failed": 0, "full_suite_duration_s": 9.5},
        deep_tier_pytest_passed=111,
        deep_tier_duration_s=60.0,
    )
    assert r2["ok"] is True
    n_entries_2 = len(CognitiveJournalEngine(jcopy).entries)
    assert n_entries_2 == n_entries_1
    assert r2["merkle_head_sha256"] == r1["merkle_head_sha256"]

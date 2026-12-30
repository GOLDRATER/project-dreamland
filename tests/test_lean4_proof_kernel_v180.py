"""Project Dreamland v18.0.0 — Wave II Phase I Lean 4 Constructive Proof Kernel tests (PLAN-88, PIN-05).

Fast tier (default, `-m "not deep"`, 13 tests): verifies exact version & 10 sorted MCP tools,
PeanoSymbolicRingKernel + Z3 QF_NRA proofs for CONJ-AUTO-120..121, ZeroSorryAxiomAuditor 7/7 traps
(including comment-disguised `so/-x-/rry`), finite-dim prefix mirage refutations, CalcStep bridge,
8/8 mutant kill, explicit PHASE3_AUDIT route, word-boundary Vol-II witness slicing, PTY ring bogus
duration guard, dream_bus files_changed fallback, and /health + /console + SSE routing.

Deep tier (`-m deep`, 4 tests): clean subprocess `import dreamland, dream_mcp` < 250 ms with zero
eager heavy deps, `dreamland lean4-kernel --action audit --json` & `--action prove-pin05 --json`,
and isolated `FreeRunningAutonomyHarness.run_lean4_v180_epoch` verifying all 20 WO-DRM-026 predicates.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import pytest

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.cockpit_flight_recorder import CockpitFlightRecorder
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.hippocampus import _truncate_word_boundary
from dreamland.lean4_proof_kernel import (
    CalcStep,
    Lean4ConstructiveKernel,
    ZeroSorryAxiomAuditor,
    promote_pin05_v180_theorems,
    refute_finite_dim_prefix_mirages,
    verify_import_dreamland_under_250ms,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def _v180_client_bundle():
    from starlette.testclient import TestClient

    old_k = os.environ.get("GRA_MCP_MASTER_KEY")
    old_p = os.environ.get("GRA_MCP_OWNER_PASSCODE")
    os.environ["GRA_MCP_MASTER_KEY"] = "test-master-key-v180-0123456789abcdef"
    os.environ["GRA_MCP_OWNER_PASSCODE"] = "test-passcode-v180"
    try:
        mem_store = DreamScopedStore(InMemoryGcsStore())
        app = create_dream_app(store=mem_store)
        yield TestClient(app), mem_store
    finally:
        if old_k is None:
            os.environ.pop("GRA_MCP_MASTER_KEY", None)
        else:
            os.environ["GRA_MCP_MASTER_KEY"] = old_k
        if old_p is None:
            os.environ.pop("GRA_MCP_OWNER_PASSCODE", None)
        else:
            os.environ["GRA_MCP_OWNER_PASSCODE"] = old_p


# ==============================================================================
# Fast Tier (-m "not deep", 13 tests)
# ==============================================================================


def test_version_and_exact_10_sorted_tools_v180() -> None:
    assert VERSION == "18.3.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_lean4_audit_cached_ok_and_zero_sorry(readonly_lean4_v180_audit: dict[str, object]) -> None:
    assert readonly_lean4_v180_audit["ok"] is True
    assert readonly_lean4_v180_audit["lean4_constructive_kernel_verified"] is True
    assert readonly_lean4_v180_audit["sorry_axioms_admitted"] == 0
    assert int(readonly_lean4_v180_audit["zero_sorry_sabotage_traps_caught"]) >= 6
    assert int(readonly_lean4_v180_audit["pin05_arbitrary_dim_theorems_proved"]) == 2
    assert readonly_lean4_v180_audit["conj_auto_116_reserved_unminted"] is True


def test_zero_sorry_auditor_blocks_7_of_7_traps() -> None:
    rep = ZeroSorryAxiomAuditor().run_sabotage_suite()
    assert rep["ok"] is True
    assert rep["zero_sorry_sabotage_traps_caught"] == 7
    assert rep["sorry_axioms_admitted"] == 0


def test_conj_auto_120_and_121_constructive_qfnra_proofs() -> None:
    k = Lean4ConstructiveKernel(use_external_lean=False)
    p120 = k.prove_hockey_stick_conj120()
    p121 = k.prove_centroid_polarization_conj121()
    assert p120["ok"] is True and p120["induction"]["z3_universal_unsat_ok"] is True
    assert p121["ok"] is True and p121["induction"]["z3_universal_unsat_ok"] is True
    assert p120["induction"]["z3_backend"] == "z3_qfnra_forall"
    assert p121["induction"]["z3_backend"] == "z3_qfnra_forall"


def test_finite_dim_prefix_mirages_refuted() -> None:
    mirages = refute_finite_dim_prefix_mirages()
    assert len(mirages) >= 2
    assert all(m["prefix_ok"] is True and m["refuted"] is True for m in mirages)


def test_lean4_calc_block_bridge_valid_and_rejects_sorry() -> None:
    k = Lean4ConstructiveKernel(use_external_lean=False)
    good = k.verify_calc_block(
        [CalcStep("(a + b) * (a + b)", "a * a + 2 * a * b + b * b", "ring_expand")],
        theorem_name="demo_calc_ok",
        params=("a", "b"),
        taint_level=0,
    )
    assert good["ok"] is True and good["sorry_axioms_admitted"] == 0
    bad = k.verify_calc_block(
        [CalcStep("a", "b", "sorry")],
        theorem_name="demo_calc_bad",
        params=("a", "b"),
        taint_level=0,
    )
    assert bad["ok"] is False


def test_lean4_mutant_kill_8_of_8(readonly_lean4_v180_audit: dict[str, object]) -> None:
    assert readonly_lean4_v180_audit["mutants_killed"] == 8
    assert readonly_lean4_v180_audit["mutants_total"] == 8
    assert readonly_lean4_v180_audit["lean4_mutant_kill_ratio"] == 1.0


def test_promote_pin05_skips_reserved_116() -> None:
    promo = promote_pin05_v180_theorems()
    assert promo["ok"] is True
    assert promo["conj_auto_116_reserved_unminted"] is True
    assert "CONJ-AUTO-116" not in promo["promoted_theorem_ids"]
    assert len(promo["promoted_theorem_ids"]) == 2


def test_explicit_phase3_audit_route_zero_overlay_mutation(_v180_client_bundle) -> None:
    _client, mem_store = _v180_client_bundle
    eng = AtDreamSovereignEngine(store=mem_store, repo_root=str(REPO_ROOT))
    for mode in ("WAKE", "REALITY", "HORIZON", "CODE_WIZARD"):
        res = eng.dream(mode, action="PHASE3_AUDIT")
        assert res["ok"] is True
        assert res["overlay_mutated"] is False
    assert mem_store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_word_boundary_truncation_clean() -> None:
    sample = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi"
    out = _truncate_word_boundary(sample, 45)
    assert out.endswith("...")
    stem = out[:-3].split()[-1]
    assert stem in sample.split()


def test_pty_ring_guards_bogus_unix_epoch_duration(tmp_path: pathlib.Path) -> None:
    rp = tmp_path / "pty_ring.json"
    rec = CockpitFlightRecorder(wo_id="WO-TEST-V180", local_path=rp)
    res = rec.record_pytest_summary(passed=10, failed=0, duration_s=1_798_588_571.07, force=True)
    assert res["ok"] is True
    joined = "\n".join(res["ring"]["lines"])
    assert "1798588571" not in joined


def test_dream_bus_files_changed_fallback_to_scope() -> None:
    mem_store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(mem_store)
    pub = bus.service.publish_work_order(
        {
            "wo_id": "WO-DRM-TEST-FILES-CHANGED-V180",
            "title": "Test files_changed fallback",
            "target_repo": "project-dreamland",
            "files_in_scope": ["src/dreamland/lean4_proof_kernel.py"],
            "objective": "Verify fallback.",
        }
    )
    comp = bus.service.complete_work_order(
        wo_id="WO-DRM-TEST-FILES-CHANGED-V180",
        status="COMPLETED",
        summary="done",
        expected_generation=int(pub["generation"]),
        files_changed=[],
    )
    fetched = bus.dispatch("GET", wo_id="WO-DRM-TEST-FILES-CHANGED-V180")
    assert comp["ok"] is True
    assert fetched["work_order"]["completion"]["files_changed"] == ["src/dreamland/lean4_proof_kernel.py"]


def test_zero_refresh_lean4_routing_health_console_and_sse(_v180_client_bundle) -> None:
    client, mem_store = _v180_client_bundle
    eng = AtDreamSovereignEngine(store=mem_store, repo_root=str(REPO_ROOT))
    r1 = eng.dream("PROOF_KERNEL", action="LEAN4_KERNEL_AUDIT")
    assert r1["ok"] is True and r1["overlay_mutated"] is False and r1["sorry_axioms_admitted"] == 0
    r2 = eng.dream("HORIZON", action="LEAN4_AUDIT")
    assert r2["ok"] is True and r2["overlay_mutated"] is False
    assert mem_store.get_generation("dreamland/live_overlay/overlay_state.json") == 0

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "18.3.0"
    assert hd["tool_count"] == 10
    assert hd["lean4_v180_ready"] is True
    assert hd["lean4_constructive_kernel_verified"] is True
    assert hd["sorry_axioms_admitted"] == 0
    assert hd["zero_sorry_sabotage_traps_caught"] == 7
    assert hd["pin05_arbitrary_dim_theorems_proved"] == 2
    assert hd["lean4_mutant_kill_ratio"] == 1.0
    assert hd["import_dreamland_under_250ms_verified"] is True
    assert hd["phase3_audit_explicit_route_verified"] is True

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="lean4-v180-badge"' in con.text
    assert 'id="lean4-v180-card"' in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: lean4_v180_telemetry" in sse.text


# ==============================================================================
# Deep Tier (-m deep, 4 tests)
# ==============================================================================


@pytest.mark.deep
def test_import_dreamland_under_250ms_and_zero_eager_heavy_deps() -> None:
    res = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT, budget_ms=250.0)
    assert res["ok"] is True, res
    assert res["import_ms"] < 250.0
    assert res["eager_heavy_modules"] == []


@pytest.mark.deep
def test_deep_cli_lean4_audit_subprocess() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "lean4-kernel", "--action", "audit", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    rep = json.loads(proc.stdout)
    assert rep["ok"] is True and rep["sorry_axioms_admitted"] == 0


@pytest.mark.deep
def test_deep_cli_lean4_prove_pin05_subprocess() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "lean4-kernel", "--action", "prove-pin05", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    rep = json.loads(proc.stdout)
    assert rep["ok"] is True and rep["conj_auto_116_reserved_unminted"] is True


@pytest.mark.deep
def test_deep_isolated_lean4_v180_epoch_all_20_predicates() -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    with tempfile.TemporaryDirectory() as td:
        tp = pathlib.Path(td)
        jdir = tp / "journals"
        sdir = tp / "sidecars"
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
        res = FreeRunningAutonomyHarness.run_lean4_v180_epoch(  # type: ignore[attr-defined]
            journals_dir=jdir,
            sidecars_dir=sdir,
            capsule_path=tp / "HIPPOCAMPUS_WAKE_CAPSULE.json",
            brief_path=tp / "HIPPOCAMPUS_WAKE_BRIEF.md",
            scorecard_path=tp / "SCORECARD.md",
            omnibus_v180_path=tp / "OMNIBUS_V180.md",
            omnibus_v1741_path=tp / "OMNIBUS_V1741.md",
            morning_postcard_path=tp / "POSTCARD.json",
            store=DreamScopedStore(InMemoryGcsStore()),
            repo_root=REPO_ROOT,
            simd_pytest_telemetry={"full_suite_duration_s": 11.8, "passed": 616, "failed": 0},
            deep_tier_pytest_passed=140,
            deep_tier_duration_s=75.0,
            cloud_run_deployed_v180=True,
            write_docs=False,
            defer_store_writes=True,
        )
        assert res["ok"] is True
        pred = res["acceptance_predicate_report"]
        assert pred["passed"] is True, pred["failures"]
        assert pred["checked_count"] == 20
        tel = res["lean4_v180_telemetry"]
        assert tel["total_theorems_indexed"] >= 120
        assert tel["conj_auto_116_reserved_unminted"] is True
        assert tel["sorry_axioms_admitted"] == 0
        assert tel["inline_completion_bytes"] <= 24576


@pytest.mark.deep
def test_deep_hockey_stick_large_dimension_table() -> None:
    import math

    for dv in range(17):
        running = 0
        for nv in range(25):
            running += math.comb(nv + dv, dv)
            assert (dv + 1) * running == (nv + dv + 1) * math.comb(nv + dv, dv)


@pytest.mark.deep
def test_deep_centroid_polarization_high_dim_exact_fraction() -> None:
    from fractions import Fraction

    for dv in range(1, 15):
        verts = []
        for i in range(dv):
            row = [Fraction(0)] * dv
            row[i] = Fraction(dv + 1)
            verts.append(row)
        verts.append([Fraction(-dv - 1)] * dv)
        for j in range(dv):
            assert sum(v[j] for v in verts) == 0
        src = [Fraction(j + 3, 5) for j in range(dv)]
        lhs = sum(
            sum((src[j] - v[j]) ** 2 for j in range(dv)) - sum(v[j] ** 2 for j in range(dv))
            for v in verts
        )
        assert lhs == Fraction(dv + 1) * sum(s * s for s in src)


@pytest.mark.deep
def test_deep_zero_sorry_nested_comment_and_unicode_guards() -> None:
    aud = ZeroSorryAxiomAuditor()
    # Benign mention of sorry inside nested block comment must pass
    clean = (
        "/- outer /- sorry nested -/ still comment -/\n"
        "-- axiom comment\n"
        "theorem ok_univ (d : Nat) : d = d := by\n"
        "  induction d with\n"
        "  | zero => rfl\n"
        "  | succ k _ih => rfl\n"
    )
    assert aud.audit_lean_source(clean, taint_level=0, inductive_step_proved=True, require_arbitrary_dim=True)["ok"] is True
    bad = "theorem bad (d : Nat) : True := by\n  so/-a /-b-/ c-/rry\n"
    r_bad = aud.audit_lean_source(bad, taint_level=0, inductive_step_proved=True, require_arbitrary_dim=True)
    assert r_bad["ok"] is False and r_bad["sorry_axioms_admitted"] == 0


@pytest.mark.deep
def test_deep_lean4_calc_block_multi_step_and_taint3_reject() -> None:
    k = Lean4ConstructiveKernel(use_external_lean=False)
    steps = [
        CalcStep("(a + b)^2", "(a + b) * (a + b)", "pow_two"),
        CalcStep("(a + b) * (a + b)", "a * (a + b) + b * (a + b)", "distrib_right"),
        CalcStep("a * (a + b) + b * (a + b)", "a^2 + a * b + b * a + b^2", "distrib_left"),
        CalcStep("a^2 + a * b + b * a + b^2", "a^2 + 2 * a * b + b^2", "comm_combine"),
    ]
    good = k.verify_calc_block(steps, theorem_name="sq_expand_calc", params=("a", "b"), taint_level=0)
    assert good["ok"] is True and good["sorry_axioms_admitted"] == 0
    bad_taint = k.verify_calc_block(steps, theorem_name="sq_taint3", params=("a", "b"), taint_level=3)
    assert bad_taint["ok"] is False


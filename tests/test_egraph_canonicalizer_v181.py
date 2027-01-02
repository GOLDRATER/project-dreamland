"""Project Dreamland v18.3.0 — Wave II Phase II Egglog 4-Sort Canonicalizer tests (PLAN-89)."""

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
from dreamland.egraph_canonicalizer import (
    ProofProducingEGraph,
    TypedEgglogCanonicalizer,
    Z3EGraphSoundnessGate,
    benchmark_mcts_duplicate_collapse,
    export_rewrite_chain_to_lean4_calc,
    promote_egraph_v181_theorem,
)
from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms
from dreamland.open_collider import egraph_precollapse_candidates

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def _v181_client_bundle():
    from starlette.testclient import TestClient

    old_k, old_p = os.environ.get("GRA_MCP_MASTER_KEY"), os.environ.get("GRA_MCP_OWNER_PASSCODE")
    os.environ["GRA_MCP_MASTER_KEY"] = "test-master-key-v181-0123456789abcdef"
    os.environ["GRA_MCP_OWNER_PASSCODE"] = "test-passcode-v181"
    try:
        mem = DreamScopedStore(InMemoryGcsStore())
        yield TestClient(create_dream_app(store=mem)), mem
    finally:
        if old_k is None:
            os.environ.pop("GRA_MCP_MASTER_KEY", None)
        else:
            os.environ["GRA_MCP_MASTER_KEY"] = old_k
        if old_p is None:
            os.environ.pop("GRA_MCP_OWNER_PASSCODE", None)
        else:
            os.environ["GRA_MCP_OWNER_PASSCODE"] = old_p


def test_version_and_10_sorted_tools_v181() -> None:
    assert VERSION == "24.1.0"
    assert len(DREAM_TOOL_NAMES) == 10 and list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_egraph_audit_cached_ok(readonly_egraph_v181_audit: dict[str, object]) -> None:
    assert readonly_egraph_v181_audit["ok"] is True
    assert readonly_egraph_v181_audit["egraph_four_sort_saturation_verified"] is True
    assert readonly_egraph_v181_audit["egraph_to_lean4_calc_bridge_verified"] is True
    assert float(readonly_egraph_v181_audit["mdl_duplicate_collapse_ratio"]) >= 3.0
    assert int(readonly_egraph_v181_audit["egraph_sabotage_traps_caught"]) >= 6
    assert readonly_egraph_v181_audit["egraph_mutant_kill_ratio"] == 1.0


def test_four_sort_saturation_parity() -> None:
    sat = TypedEgglogCanonicalizer().saturate_four_sorts()
    assert sat["ok"] is True and len(sat["sorts_verified"]) == 4


def test_mcts_duplicate_collapse_ge_3x() -> None:
    res = benchmark_mcts_duplicate_collapse()
    assert res["ok"] is True and res["mdl_duplicate_collapse_ratio"] >= 3.0
    res2 = egraph_precollapse_candidates(["a + b", "b + a", "0 + (a + b)", "1 * (a + b)"])
    assert res2["canonical_count"] == 1


def test_egraph_to_lean4_calc_bridge_zero_sorry() -> None:
    rep = export_rewrite_chain_to_lean4_calc(expr="(a + b) * (a + b)", sort="RATIONAL_ALG")
    assert rep["ok"] is True and rep["sorry_axioms_admitted"] == 0


def test_z3_egraph_soundness_gate_7_traps() -> None:
    rep = Z3EGraphSoundnessGate().run_sabotage_suite()
    assert rep["ok"] is True and rep["egraph_sabotage_traps_caught"] == 7


def test_egraph_blocks_py_eval_and_cross_sort() -> None:
    eg = ProofProducingEGraph()
    with pytest.raises(ValueError):
        eg.add("py_eval('x')", "RATIONAL_ALG")
    eg.add("sin(x)", "TRIG_WAVE")
    with pytest.raises(ValueError):
        eg.add("sin(x)", "LIE_SO3_SE3")


def test_promote_egraph_theorem_skips_116() -> None:
    prom = promote_egraph_v181_theorem()
    assert prom["ok"] is True and prom["conj_auto_116_reserved_unminted"] is True


def test_egraph_max_enodes_cap_enforced() -> None:
    with pytest.raises(ValueError):
        ProofProducingEGraph(max_enodes=4096)
    with pytest.raises(ValueError):
        ProofProducingEGraph(max_rounds=16)


def test_zero_refresh_egraph_routing_health_console_sse(_v181_client_bundle) -> None:
    client, mem = _v181_client_bundle
    eng = AtDreamSovereignEngine(store=mem, repo_root=str(REPO_ROOT))
    r1 = eng.dream("PROOF_KERNEL", action="EGRAPH_CANONICALIZER_AUDIT")
    assert r1["ok"] is True and r1["overlay_mutated"] is False
    r2 = eng.dream("HORIZON", action="EGRAPH_EXPORT_LEAN_CALC")
    assert r2["ok"] is True and r2["overlay_mutated"] is False
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.1.0" and hd["egraph_v181_ready"] is True
    assert hd["egraph_four_sort_saturation_verified"] is True
    assert hd["egraph_to_lean4_calc_bridge_verified"] is True
    assert hd["egraph_mutant_kill_ratio"] == 1.0

    con = client.get("/console")
    assert 'id="egraph-v181-badge"' in con.text and 'id="egraph-v181-card"' in con.text
    sse = client.get("/console/events?once=true")
    assert "event: egraph_v181_telemetry" in sse.text


@pytest.mark.deep
def test_deep_egglog3_rust_live_probe() -> None:
    rep = TypedEgglogCanonicalizer().run_optional_egglog3_probe()
    assert rep["egglog_installed"] is True and rep["executed"] is True and rep["ok"] is True


@pytest.mark.deep
def test_deep_import_under_250ms_no_egglog_eager() -> None:
    res = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT, budget_ms=250.0)
    assert res["ok"] is True and "egglog" not in res["eager_heavy_modules"]


@pytest.mark.deep
def test_deep_cli_egraph_audit_subprocess() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    p = subprocess.run([sys.executable, "-m", "dreamland.cli", "egraph", "--action", "audit", "--json"], cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=60, check=False)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout)["egraph_four_sort_saturation_verified"] is True


@pytest.mark.deep
def test_deep_cli_egraph_export_calc_subprocess() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    p = subprocess.run([sys.executable, "-m", "dreamland.cli", "egraph", "--action", "export-calc", "--json"], cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=60, check=False)
    assert p.returncode == 0, p.stderr
    d = json.loads(p.stdout)
    assert d["ok"] is True and d["sorry_axioms_admitted"] == 0


@pytest.mark.deep
def test_deep_egraph_enode_limit_runtime_guard() -> None:
    eg = ProofProducingEGraph(max_enodes=8, max_rounds=4)
    for i in range(8):
        eg.add(f"x{i}", "RATIONAL_ALG")
    with pytest.raises(RuntimeError):
        eg.add("x8", "RATIONAL_ALG")


@pytest.mark.deep
def test_deep_isolated_egraph_v181_epoch_all_19_predicates() -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    with tempfile.TemporaryDirectory() as td:
        tp = pathlib.Path(td)
        jdir, sdir = tp / "journals", tp / "sidecars"
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
        res = FreeRunningAutonomyHarness.run_egraph_v181_epoch(  # type: ignore[attr-defined]
            journals_dir=jdir,
            sidecars_dir=sdir,
            capsule_path=tp / "CAPS.json",
            brief_path=tp / "BRIEF.md",
            scorecard_path=tp / "SC.md",
            omnibus_v181_path=tp / "O181.md",
            omnibus_v180_path=tp / "O180.md",
            morning_postcard_path=tp / "MP.json",
            store=DreamScopedStore(InMemoryGcsStore()),
            repo_root=REPO_ROOT,
            simd_pytest_telemetry={"full_suite_duration_s": 12.1, "passed": 627, "failed": 0},
            deep_tier_pytest_passed=146,
            deep_tier_duration_s=80.0,
            cloud_run_deployed_v181=True,
            write_docs=False,
            defer_store_writes=True,
        )
        assert res["ok"] is True
        pred = res["acceptance_predicate_report"]
        assert pred["passed"] is True, pred["failures"]
        assert pred["checked_count"] == 19
        assert res["egraph_v181_telemetry"]["total_theorems_indexed"] >= 121
        assert res["egraph_v181_telemetry"]["conj_auto_116_reserved_unminted"] is True

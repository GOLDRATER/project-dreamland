"""Project Dreamland v18.3.0 — Wave II Phase IV 160 MHz 16-Ch YoWASP FPGA Wavefront & Formal k-Induction tests (PLAN-91)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import FreeRunningAutonomyHarness
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cli import main as cli_main
from dreamland.fpga_wavefront_compiler import (
    CLOCK_MHZ,
    DEADMAN_TIMEOUT_MS,
    DEADMAN_TIMEOUT_TICKS,
    FPGAWavefrontCompiler,
    FormalRTLModelChecker,
    SPATIAL_QUANTUM_UM,
    TICK_NS,
    promote_fpga_v183_theorem,
    run_fpga_v183_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def _v183_client_bundle():
    from starlette.testclient import TestClient

    old_k, old_p = os.environ.get("GRA_MCP_MASTER_KEY"), os.environ.get("GRA_MCP_OWNER_PASSCODE")
    os.environ["GRA_MCP_MASTER_KEY"] = "test-master-key-v183-0123456789abcdef"
    os.environ["GRA_MCP_OWNER_PASSCODE"] = "test-passcode-v183"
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


def test_v183_version_and_optional_yowasp_not_in_core_deps() -> None:
    assert VERSION == "20.0.0"
    assert len(DREAM_TOOL_NAMES) == 10 and list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "20.0.0"' in pp
    deps_block = pp.split("[project.optional-dependencies]", 1)[0]
    assert "yowasp" not in deps_block
    assert "fpga = [" in pp


def test_v183_clock_physics_and_deadman_constants() -> None:
    assert CLOCK_MHZ == 160.0
    assert abs(TICK_NS - 6.25) < 1e-9
    assert abs(SPATIAL_QUANTUM_UM - 2.145) < 1e-3
    assert DEADMAN_TIMEOUT_TICKS == 16_000_000
    assert abs(DEADMAN_TIMEOUT_MS - 100.0) < 1e-9


def test_v183_audit_cached_all_flags_ok(readonly_fpga_v183_audit: dict[str, object]) -> None:
    r = readonly_fpga_v183_audit
    assert r["ok"] is True
    assert r["fpga_160mhz_16ch_rtl_verified"] is True
    assert r["fpga_deadman_100ms_interlock_verified"] is True
    assert r["formal_bmc_kinduction_verified"] is True
    assert r["fpga_rtl_sabotage_traps_caught"] == 7
    assert r["fpga_mutant_kill_ratio"] == 1.0
    assert r["conj_auto_116_reserved_unminted"] is True
    assert r["actual_spend_executed_usd"] == 0.0
    assert r["self_requeue_work_orders_published"] == 0


def test_v183_rtl_static_checks_and_sby_async2sync() -> None:
    chk = FPGAWavefrontCompiler().inspect_rtl_files(REPO_ROOT)
    assert chk["ok"] is True
    assert all(chk["checks"].values())
    sby_txt = (REPO_ROOT / "firmware/fpga/tetra_wavefront.sby").read_text(encoding="utf-8")
    assert "async2sync" in sby_txt and "smtbmc z3" in sby_txt


def test_v183_cycle_accurate_16ch_sim_and_saturation() -> None:
    sim = FPGAWavefrontCompiler().simulate_16ch_cycle_accurate()
    assert sim["ok"] is True
    assert sim["odd_symmetry_verified"] is True
    assert sim["two_ff_latency_enforced"] is True
    assert sim["post_timeout_gated_beam_q16"] == 0
    assert sim["prod_timeout_saturated_ticks"] == 16_000_000


def test_v183_taint3_and_invalid_bounds_rejected() -> None:
    comp = FPGAWavefrontCompiler()
    assert comp.compile_wiz_ir(taint_level=3)["ok"] is False
    assert comp.compile_wiz_ir(channels=8)["ok"] is False
    assert comp.compile_wiz_ir(timeout_ticks=0)["ok"] is False
    assert comp.compile_wiz_ir(timeout_ticks=DEADMAN_TIMEOUT_TICKS + 1)["ok"] is False


def test_v183_z3_bmc_kinduction_all_three_unsat(readonly_fpga_v183_audit: dict[str, object]) -> None:
    bmc = readonly_fpga_v183_audit["formal_bmc"]
    assert bmc["ok"] is True
    assert bmc["deadman_kinduction_unsat"] is True
    assert bmc["acc_64bit_no_overflow_unsat"] is True
    assert bmc["q16_rne_odd_symmetry_unsat"] is True


def test_v183_at_dream_zero_refresh_routing(_v183_client_bundle) -> None:
    _, mem = _v183_client_bundle
    eng = AtDreamSovereignEngine(store=mem, repo_root=str(REPO_ROOT))
    for mode in ("WAKE", "REALITY", "HORIZON", "PROOF_KERNEL", "CODE_WIZARD"):
        out = eng.dream(mode, action="FPGA_WAVEFRONT_AUDIT")
        assert out["ok"] is True
        assert out["dream_tool_count"] == 10
        assert out["overlay_mutated"] is False
        assert out["conj_auto_116_reserved_unminted"] is True
    omni = eng.dream("HORIZON", action="WAVE2_OMNIBUS_AUDIT")
    assert omni["ok"] is True and len(omni["wave2_phases"]) == 4
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v183_http_health_console_and_sse(_v183_client_bundle) -> None:
    client, _ = _v183_client_bundle
    hd = client.get("/health").json()
    assert hd["version"] == "20.0.0" and hd["fpga_v183_ready"] is True
    assert hd["tool_count"] == 10
    assert hd["fpga_160mhz_16ch_rtl_verified"] is True
    assert hd["fpga_deadman_100ms_interlock_verified"] is True
    assert hd["formal_bmc_kinduction_verified"] is True
    assert hd["fpga_rtl_sabotage_traps_caught"] == 7
    assert hd["fpga_mutant_kill_ratio"] == 1.0
    html = client.get("/console").text
    assert 'id="fpga-v183-badge"' in html and 'id="fpga-v183-card"' in html
    sse = client.get("/console/events?once=true")
    assert "event: fpga_v183_telemetry" in sse.text


def test_v183_webgpu_observatory_panel_wave2_status_safe() -> None:
    obs = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-wave2-status"' in obs
    assert "v17.3.1" in obs
    assert "v18.3.0" in obs
    assert "innerHTML" not in obs


def test_v183_cli_audit_inproc_and_manifest_budget(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["fpga-wavefront", "--action", "audit", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    m = build_repo_api_manifest(REPO_ROOT / "src" / "dreamland")
    assert len(json.dumps(m, separators=(",", ":")).encode("utf-8")) <= 8192
    assert len(json.dumps(m, sort_keys=True, allow_nan=False).encode("utf-8")) <= 8192


def test_v183_promote_conj_auto_124_cross_verified() -> None:
    class _Stub:
        def __init__(self, tid: str) -> None:
            self.theorem_id = tid
            self.operator = ""

    fake = [_Stub(f"CONJ-AUTO-{i}") for i in range(1, 124) if i != 116]
    prom = promote_fpga_v183_theorem(existing_theorems=fake)
    assert prom["ok"] is True
    assert prom["promoted_theorem_ids"] == ["CONJ-AUTO-124"]
    assert prom["conj_auto_116_reserved_unminted"] is True
    assert prom["lean4_cross_verified"] is True
    assert prom["q16_rtl_cross_verified"] is True


# ==============================================================================
# Deep-tier verification (live YoWASP WASM, <250ms import, CLI subprocesses, epoch)
# ==============================================================================


@pytest.mark.deep
def test_v183_deep_yowasp_yosys_smt2_and_synth_ice40() -> None:
    probe = FormalRTLModelChecker().run_optional_yowasp_probe(REPO_ROOT)
    assert probe["yowasp_installed"]["yowasp_yosys"] is True
    assert probe["yowasp_installed"]["yowasp_nextpnr_ice40"] is True
    assert probe["executed"] is True
    assert probe["ok"] is True
    assert probe["rc_smt2"] == 0 and probe["smt2_bytes"] > 500
    assert probe["rc_synth_ice40"] == 0 and probe["ice40_netlist_json_bytes"] > 1000
    assert probe["rc_core_hierarchy"] == 0


@pytest.mark.deep
def test_v183_deep_import_dreamland_under_250ms_no_eager_yowasp() -> None:
    from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms

    res = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert res["ok"] is True and res["import_ms"] < 250.0
    code = (
        "import sys, dreamland, dream_mcp; "
        "bad = [m for m in ('yowasp_yosys','yowasp_nextpnr_ice40','pysindy','egglog','jax','mujoco') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert proc.stdout.strip() == ""


@pytest.mark.deep
def test_v183_deep_cli_subprocesses() -> None:
    for act in ("audit", "synthesize", "formal-bmc"):
        proc = subprocess.run(
            [sys.executable, "-m", "dreamland.cli", "fpga-wavefront", "--action", act, "--json"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        assert data["ok"] is True


@pytest.mark.deep
def test_v183_deep_isolated_epoch_all_19_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    res = FreeRunningAutonomyHarness.run_fpga_v183_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        omnibus_v183_path=tmp_path / "OMNIBUS_V183.md",
        morning_postcard_path=sdir / "latest_morning_postcard.json",
        repo_root=REPO_ROOT,
        defer_store_writes=True,
        write_docs=False,
        simd_pytest_telemetry={"full_suite_duration_s": 11.5, "passed": 650, "failed": 0},
    )
    assert res["ok"] is True
    rep = res["acceptance_predicate_report"]
    assert rep["passed"] is True and rep["checked_count"] == 19
    tel = res["fpga_v183_telemetry"]
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["total_theorems_indexed"] >= 123
    assert "CONJ-AUTO-124" in tel["promoted_theorem_ids"]
    cap_out = json.loads((sdir / "latest_capsule.json").read_text(encoding="utf-8"))
    assert cap_out.get("quartermaster_v162_telemetry", {}).get("synthetic_physics_churn_frozen") is True


@pytest.mark.deep
def test_v183_deep_sabotage_suite_and_mutant_kill_uncached() -> None:
    r = run_fpga_v183_audit(REPO_ROOT, write_docs=False, force_uncached=True, use_yowasp_probe=False)
    assert r["ok"] is True
    assert r["fpga_rtl_sabotage_traps_caught"] == 7
    assert r["fpga_mutant_kill_ratio"] == 1.0


@pytest.mark.deep
def test_v183_deep_wave2_zero_gra_and_conj116_unminted() -> None:
    cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    assert "CONJ-AUTO-116" not in str(cap.get("theorem_taste_index", {}))
    assert cap.get("field_v182_telemetry", {}).get("conj_auto_116_reserved_unminted") is True

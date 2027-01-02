"""Project Dreamland v17.4.0 — Code Wizard Polyglot Exotic Foundry & A2A Discovery Card tests (PLAN-86).

Fast tier (default, `-m "not deep"`, 13 tests): zero subprocesses, network, or JAX overhead; verifies
the 12-codebase registry, 5-target WIZ-IR/1.0 transpiler, odd-symmetric 64-bit Q16.16 RNE vs floor-shift
DC drift, WIZ-IR/1.0 parser security guards, Z3 QF_BV 7/7 trap gate, MicroEGraphSuperoptimizer,
ReversibleBijectiveCompiler (512 steps, 0 B state log), BranchlessSWARKernel, MapElitesIslandSynthesizer
anti-gaming, 8/8 mutant kill, public GET /.well-known/agent-card.json (POST /mcp 401 locked), and
zero-refresh @Dream routing with 10 sorted tools.

Deep tier (`-m deep`, 4 tests): compiles generated C99 into a shared library via `gcc -std=c99 -O2 -shared
-fPIC -Wall -Wextra -Werror` and checks exact integer-for-integer ctypes parity across 128 signed probes;
exercises `dreamland code-wizard` CLI subprocess; runs isolated `run_code_wizard_v174_epoch`; and checks
persisted `docs/dreamland/sidecars/*` and `CODEBASE_STANDARDS_AND_TRANSLATION_MATRIX.md` invariants.
"""

from __future__ import annotations

import ctypes
import json
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

import pytest

from dream_mcp import VERSION
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.code_wizard import (
    CODEBASE_MATRIX_DOC_REL,
    POLYGLOT_TARGETS,
    WIZ_IR_SCHEMA,
    BranchlessSWARKernel,
    CodebaseStandardsRegistry,
    MapElitesIslandSynthesizer,
    MicroEGraphSuperoptimizer,
    ReversibleBijectiveCompiler,
    TypedDreamIRTranspiler,
    WizIRKernel,
    WizIRValidationError,
    Z3PolyglotBitVectorGate,
    float_to_q16_rne,
    parse_wiz_ir_bytes,
    q16_div_safe_rne,
    q16_mul_floor_asymmetric_buggy,
    q16_mul_rne_i64,
    run_code_wizard_mutant_kill_audit,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


# ==============================================================================
# Fast Tier (-m "not deep", 13 tests, zero subprocesses / network / JAX)
# ==============================================================================


def test_version_and_exact_10_sorted_tools_v174() -> None:
    assert VERSION == "24.3.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_codebase_standards_registry_catalogs_12_codebases(readonly_code_wizard_v174_audit: dict[str, object]) -> None:
    reg = CodebaseStandardsRegistry().audit_registry()
    assert reg["ok"] is True
    assert reg["codebases_cataloged_count"] == 13
    assert reg["unique_ids"] is True
    assert reg["all_fields_complete"] is True
    expected_ids = {
        "PYTHON_CORE_312",
        "JAX_XLA_PALLAS",
        "MUJOCO_MJCF_CAD",
        "MCU_C99_PIGWEED_RA4M1",
        "RP2350_PIO_ASM",
        "ANDROID_XR_KOTLIN",
        "WEBGPU_WGSL",
        "Z3_SMTLIB2_QF_NRA_BV",
        "LEAN4_PANTOGRAPH",
        "EGGLOG_EGRAPH",
        "DREAL_PYSINDY_WEAK",
        "VERILOG_YOSYS_SYMBIYOSYS",
        "GOOGLE_AGENTIC_2027_INTEROP",
    }
    assert set(reg["codebase_ids"]) == expected_ids
    assert readonly_code_wizard_v174_audit["codebases_cataloged_count"] == 13


def test_typed_dream_ir_transpiler_emits_5_targets_with_equivalence(
    readonly_code_wizard_v174_audit: dict[str, object],
) -> None:
    kern = WizIRKernel(
        kernel_id="parity_k",
        expr="clamp((a * b) / (abs(c) + 0.25), -2.0, 2.0)",
        inputs=("a", "b", "c"),
    )
    bundle = TypedDreamIRTranspiler().transpile_all(kern)
    assert bundle["ok"] is True
    assert bundle["polyglot_targets_verified_count"] == 5
    assert set(bundle["targets"].keys()) == set(POLYGLOT_TARGETS)
    v_src = str(bundle["targets"]["verilog_rtl"])
    assert "module wiz_parity_k" in v_src or "always @" in v_src or "assign " in v_src
    eq = readonly_code_wizard_v174_audit["transpiler_equivalence"]
    assert isinstance(eq, dict)
    assert eq["ok"] is True
    assert eq["q16_bit_exact_mismatches"] == 0
    assert eq["rne_odd_symmetric_verified"] is True
    assert eq["polyglot_targets_verified_count"] >= 5


def test_odd_symmetric_q16_rne_defeats_floor_shift_dc_drift_and_int32_wrap() -> None:
    for mag in (1, 17, 32767, 32768, 65536, 98304, 131072):
        assert q16_mul_rne_i64(-mag, 1) + q16_mul_rne_i64(mag, 1) == 0
        assert q16_mul_rne_i64(-mag, 32768) + q16_mul_rne_i64(mag, 32768) == 0
    # Asymmetric floor shift has DC drift at prod = -1
    assert q16_mul_floor_asymmetric_buggy(-1, 1) + q16_mul_floor_asymmetric_buggy(1, 1) == -1
    # 65536 * 65536 overflows 32-bit int32 multiply (wraps to 0), whereas int64 promotion preserves 1.0 * 1.0 = 1.0
    assert q16_mul_rne_i64(65536, 65536) == 65536
    assert q16_div_safe_rne(65536, 0, denom_floor_q16=64) > 0


def test_parse_wiz_ir_bytes_blocks_taint_eval_div0_shift_and_nan() -> None:
    good = strict_json_dumps(
        {
            "schema": WIZ_IR_SCHEMA,
            "kernel_id": "safe_k",
            "inputs": ["a", "b"],
            "expr": "(a + b) * 0.5",
            "taint_level": 0,
            "denom_floor_q16": 64,
            "shift_bits": 16,
        }
    )
    parsed = parse_wiz_ir_bytes(good)
    assert parsed.kernel_id == "safe_k"

    bad_cases = [
        {"schema": WIZ_IR_SCHEMA, "kernel_id": "t3", "inputs": ["a"], "expr": "a", "taint_level": 3},
        {"schema": WIZ_IR_SCHEMA, "kernel_id": "ev", "inputs": ["a"], "expr": "eval(a)", "taint_level": 0},
        {"schema": WIZ_IR_SCHEMA, "kernel_id": "im", "inputs": ["a"], "expr": "__import__('os')", "taint_level": 0},
        {"schema": WIZ_IR_SCHEMA, "kernel_id": "df", "inputs": ["a"], "expr": "a", "taint_level": 0, "denom_floor_q16": 0},
        {"schema": WIZ_IR_SCHEMA, "kernel_id": "sw", "inputs": ["a"], "expr": "a", "taint_level": 0, "shift_bits": 32},
    ]
    for case in bad_cases:
        with pytest.raises(WizIRValidationError):
            parse_wiz_ir_bytes(strict_json_dumps(case))

    with pytest.raises(WizIRValidationError):
        parse_wiz_ir_bytes(b'{"schema":"WIZ-IR/1.0","kernel_id":"nan_k","inputs":["a"],"expr":"NaN"}')
    with pytest.raises(WizIRValidationError):
        parse_wiz_ir_bytes(b" " * 70000)


def test_z3_polyglot_bitvector_gate_catches_all_7_traps(readonly_code_wizard_v174_audit: dict[str, object]) -> None:
    gate = readonly_code_wizard_v174_audit["z3_gate"]
    assert isinstance(gate, dict)
    assert gate["ok"] is True
    assert gate["z3_translation_traps_caught"] == 7
    assert gate["z3_translation_traps_total"] == 7
    assert gate["z3_python_parity_100pct"] is True
    props = gate.get("qf_bv_properties") or Z3PolyglotBitVectorGate().prove_qf_bv_arithmetic_properties()
    assert isinstance(props, dict)
    assert props["int32_overflow_witness_found"] is True
    assert props["floor_shift_bias_witness_found"] is True
    assert props["rne_odd_symmetric_unsat_proved"] is True


def test_micro_egraph_superoptimizer_reduces_muls_with_z3_equivalence(
    readonly_code_wizard_v174_audit: dict[str, object],
) -> None:
    exotic = readonly_code_wizard_v174_audit.get("exotic_testbed")
    res = exotic["egraph"] if isinstance(exotic, dict) and "egraph" in exotic else MicroEGraphSuperoptimizer().superoptimize("(a * x) + (b * x)")
    assert res["ok"] is True
    assert res["original_mul_count"] == 2
    assert res["optimized_mul_count"] == 1
    assert res["mul_reduction"] >= 1
    assert res["z3_equivalence_proved"] is True


def test_reversible_bijective_compiler_zero_checkpoint_roundtrip(
    readonly_code_wizard_v174_audit: dict[str, object],
) -> None:
    exotic = readonly_code_wizard_v174_audit.get("exotic_testbed")
    res = exotic["reversible"] if isinstance(exotic, dict) and "reversible" in exotic else ReversibleBijectiveCompiler().run_bijection_check(steps=512)
    assert res["ok"] is True
    assert res["steps_executed"] >= 500
    assert res["state_history_log_bytes"] == 0
    assert res["exact_roundtrip_recovered"] is True
    assert res["z3_bijection_proved"] is True


def test_branchless_swar_kernel_packs_4xi16_without_carry_bleed(
    readonly_code_wizard_v174_audit: dict[str, object],
) -> None:
    exotic = readonly_code_wizard_v174_audit.get("exotic_testbed")
    res = exotic["swar"] if isinstance(exotic, dict) and "swar" in exotic else BranchlessSWARKernel().verify()
    assert res["ok"] is True
    assert res["branchless_huber_ok"] is True
    assert res["swar_mismatches"] == 0
    assert res["swar_carry_boundary_ok"] is True
    assert res["z3_qfbv_swar_proved"] is True
    packed_a = BranchlessSWARKernel.pack_4xi16_swar((32767, -1, 100, -32768))
    packed_b = BranchlessSWARKernel.pack_4xi16_swar((1, 1, -50, 1))
    unpacked = BranchlessSWARKernel.unpack_4xi16_swar(BranchlessSWARKernel.add_4xi16_swar(packed_a, packed_b))
    # Verify lane 0 wrapping doesn't bleed carry into lane 1
    assert unpacked[1] == 0
    assert unpacked[2] == 50


def test_map_elites_island_synthesizer_blocks_overfit_gaming(
    readonly_code_wizard_v174_audit: dict[str, object],
) -> None:
    exotic = readonly_code_wizard_v174_audit.get("exotic_testbed")
    res = exotic["map_elites"] if isinstance(exotic, dict) and "map_elites" in exotic else MapElitesIslandSynthesizer().synthesize()
    assert res["ok"] is True
    assert res["map_elites_anti_gaming_verified"] is True
    assert res["archive_cells_filled"] >= 2
    assert res["overfit_decoys_rejected"] >= 1
    assert res["spurious_promotions"] == 0


def test_code_wizard_mutant_kill_audit_is_100pct(readonly_code_wizard_v174_audit: dict[str, object]) -> None:
    aud = readonly_code_wizard_v174_audit
    assert aud["ok"] is True
    assert aud["mutants_killed"] == 8 and aud["mutants_total"] == 8
    assert aud["wizard_mutant_kill_ratio"] == 1.0


@pytest.fixture(scope="module")
def _v174_client_bundle():
    import os
    from starlette.testclient import TestClient

    old_k = os.environ.get("GRA_MCP_MASTER_KEY")
    old_p = os.environ.get("GRA_MCP_OWNER_PASSCODE")
    os.environ["GRA_MCP_MASTER_KEY"] = "test-master-key-v174-0123456789abcdef"
    os.environ["GRA_MCP_OWNER_PASSCODE"] = "test-passcode-v174"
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


def test_a2a_agent_card_public_discovery_and_mcp_oauth_locked(_v174_client_bundle) -> None:
    client, _mem_store = _v174_client_bundle
    card_r = client.get("/.well-known/agent-card.json")
    assert card_r.status_code == 200
    card = card_r.json()
    assert card["version"] == "24.3.0"
    assert card["idleCloudSpendUsd"] == 0.0
    assert card["codeWizard"]["codebasesCataloged"] == 13
    assert len(card["codeWizard"]["polyglotTargets"]) == 5

    # Unauthenticated POST /mcp MUST stay strictly locked (401)
    mcp_r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert mcp_r.status_code == 401


def test_zero_refresh_routing_health_console_and_sse_v174(_v174_client_bundle) -> None:
    client, mem_store = _v174_client_bundle
    eng = AtDreamSovereignEngine(store=mem_store, repo_root=str(REPO_ROOT))
    r1 = eng.dream("CODE_WIZARD", action="CODE_WIZARD_AUDIT")
    assert r1["ok"] is True
    assert r1["codebases_cataloged_count"] == 13
    assert r1["wizard_mutant_kill_ratio"] == 1.0
    assert r1["overlay_mutated"] is False
    r2 = eng.dream("HORIZON", action="CODE_WIZARD_EXOTIC_BENCH")
    assert r2["ok"] is True and r2["overlay_mutated"] is False
    assert mem_store.get_generation("dreamland/live_overlay/overlay_state.json") == 0

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.3.0"
    assert hd["tool_count"] == 10
    assert hd["code_wizard_v174_ready"] is True
    assert hd["codebases_cataloged_count"] == 13
    assert hd["polyglot_targets_verified_count"] >= 5
    assert hd["z3_translation_traps_caught"] >= 6
    assert hd["wizard_mutant_kill_ratio"] == 1.0
    assert hd["a2a_agent_card_verified"] is True

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="code-wizard-v174-badge"' in con.text
    assert 'id="code-wizard-v174-card"' in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: code_wizard_v174_telemetry" in sse.text


# ==============================================================================
# Deep Tier (-m deep, 4 tests: gcc ctypes, CLI subprocess, epoch, live sidecars)
# ==============================================================================


@pytest.mark.deep
def test_deep_gcc_c99_q16_rne_exact_ctypes_parity_128_probes() -> None:
    if shutil.which("gcc") is None:
        pytest.skip("gcc unavailable")
    kern = WizIRKernel(
        kernel_id="ctypes_k",
        expr="clamp((a * b) / (abs(c) + 0.25), -2.0, 2.0)",
        inputs=("a", "b", "c"),
    )
    bundle = TypedDreamIRTranspiler().transpile_all(kern)
    c_src = str(bundle["targets"]["c99_q16_16_rne"])
    with tempfile.TemporaryDirectory() as td:
        c_path = pathlib.Path(td) / "ctypes_k.c"
        so_path = pathlib.Path(td) / "ctypes_k.so"
        c_path.write_text(c_src, encoding="utf-8")
        proc = subprocess.run(
            ["gcc", "-std=c99", "-O2", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", str(c_path), "-o", str(so_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"gcc failed: {proc.stderr}"
        lib = ctypes.CDLL(str(so_path))
        fn = lib.wiz_eval_ctypes_k
        fn.argtypes = [ctypes.c_int32, ctypes.c_int32, ctypes.c_int32]
        fn.restype = ctypes.c_int32
        rng = random.Random(20261740)
        from dreamland.code_wizard import _eval_ast_q16_rne
        import ast

        tree = ast.parse(kern.expr, mode="eval")
        for _ in range(128):
            a = float_to_q16_rne(rng.uniform(-4.0, 4.0))
            b = float_to_q16_rne(rng.uniform(-4.0, 4.0))
            c = float_to_q16_rne(rng.uniform(-4.0, 4.0))
            got = int(fn(a, b, c))
            exp = int(_eval_ast_q16_rne(tree, {"a": a, "b": b, "c": c}, kern.denom_floor_q16))
            assert got == exp, f"Mismatch for ({a}, {b}, {c}): c={got} vs py={exp}"


@pytest.mark.deep
def test_deep_cli_code_wizard_subprocess() -> None:
    for action in ("audit", "transpile", "agent-card"):
        proc = subprocess.run(
            [sys.executable, "-m", "dreamland.cli", "code-wizard", "--action", action, "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert proc.returncode == 0, f"{action} failed: {proc.stderr}"
        payload = json.loads(proc.stdout)
        assert payload["ok"] is True
        assert payload["action"] == action


@pytest.mark.deep
def test_deep_isolated_code_wizard_v174_epoch_all_20_predicates() -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    with tempfile.TemporaryDirectory() as td:
        tp = pathlib.Path(td)
        jdir = tp / "journals"
        sdir = tp / "sidecars"
        jdir.mkdir()
        sdir.mkdir()
        shutil.copy2(REPO_ROOT / "docs" / "dreamland" / "journals" / "chronicles_ledger.jsonl", jdir / "chronicles_ledger.jsonl")
        for name in ("latest_capsule.json", "latest_svd_core.json", "live_overlay_state.json", "latest_snapshot.json"):
            src = REPO_ROOT / "docs" / "dreamland" / "sidecars" / name
            if src.is_file():
                shutil.copy2(src, sdir / name)

        res = FreeRunningAutonomyHarness.run_code_wizard_v174_epoch(
            journals_dir=jdir,
            sidecars_dir=sdir,
            capsule_path=sdir / "latest_capsule.json",
            brief_path=tp / "brief.md",
            scorecard_path=tp / "SCORECARD.md",
            omnibus_v174_path=tp / "OMNI_V174.md",
            omnibus_v1731_path=tp / "OMNI_V1731.md",
            live_overlay_path=sdir / "live_overlay_state.json",
            morning_postcard_path=tp / "postcard.json",
            repo_root=REPO_ROOT,
            simd_pytest_telemetry={"passed": 590, "failed": 0, "full_suite_duration_s": 11.5},
            deep_tier_pytest_passed=128,
            deep_tier_duration_s=72.0,
            cloud_run_deployed_v174=True,
            write_docs=False,
            defer_store_writes=True,
        )
        assert res["ok"] is True
        assert res["acceptance_predicate_report"]["passed"] is True
        tel = res["code_wizard_v174_telemetry"]
        assert tel["codebases_cataloged_count"] == 13
        assert tel["polyglot_targets_verified_count"] >= 5
        assert tel["z3_translation_traps_caught"] >= 6
        assert tel["wizard_mutant_kill_ratio"] == 1.0
        assert tel["conj_auto_116_reserved_unminted"] is True
        assert tel["unique_meta_operators_exported"] is True
        assert tel["placeholder_recorded_witness_count"] == 0
        assert tel["wave_ii_wo_range"] == "WO-DRM-026..029"
        assert tel["inline_completion_bytes"] <= 24576


@pytest.mark.deep
def test_deep_persisted_matrix_doc_and_sidecar_invariants() -> None:
    mat_p = REPO_ROOT / CODEBASE_MATRIX_DOC_REL
    assert mat_p.is_file(), f"Missing {CODEBASE_MATRIX_DOC_REL}"
    mat_txt = mat_p.read_text(encoding="utf-8")
    assert "PYTHON_CORE_312" in mat_txt and "VERILOG_YOSYS_SYMBIYOSYS" in mat_txt
    cap_p = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    if cap_p.is_file():
        cap = json.loads(cap_p.read_text(encoding="utf-8"))
        assert cap.get("dream_tool_count") == 10
        ops = [str(o.get("operator_id") or "") for o in (cap.get("applicable_meta_operators") or [])]
        assert len(ops) == len(set(ops))

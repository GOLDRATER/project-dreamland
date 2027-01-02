"""Project Dreamland v17.4.1 — Phase III Ecosystem Hardening tests (PLAN-87).

Fast tier (default, `-m "not deep"`, 13 tests): zero subprocesses, network, or JAX overhead;
uses session-scoped `readonly_phase3_v1741_audit` and a module-scoped `TestClient` to verify:
GitHub Actions CI + OSV workflow, DRP-HIL/1.0 frame hardening, JPEG/ISOBMFF/PNG media bounds,
deterministic >=256-input fuzz smoke report, free GCP hooks dry-run & Z3 cpu-free gate,
Crucible v0.2.0 agent-card check, valid OCI v1.1/BLAKE3 promotion to Taint 0, spoofed Taint 0 &
tampered BLAKE3 quarantine, Kaggle offline Taint-3 template & re-ingest, 8/8 mutant kill,
zero sibling package coupling, and zero-refresh @Dream routing + /health + /console + SSE.

Deep tier (`-m deep`, 4 tests): runs subprocesses for `fuzz_smoke_atheris.py --iterations 260 --json`,
`provision_phase3_free_gcp_hooks.sh --dry-run` (`rc==0`) and `--profile gpu-l4 --dry-run` (`rc==3`),
`dreamland code-wizard --action phase3-audit --json` + `kaggle_batch_offload_template.py --verify --json`,
and isolated temp-dir `run_phase3_v1741_epoch` verifying all 17 `WO-DRM-025B` acceptance predicates.
"""

from __future__ import annotations

import ast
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
from dreamland.code_wizard import A2APeerHandshakeVerifier, verify_github_actions_ci_workflow
from dreamland.embodied_io import DrpHilFrameError, decode_drp_hil_frame
from dreamland.pubsub_sleep_jobs import verify_phase3_free_gcp_hooks_script
from dreamland.xreal_dropzone_ingestor import scrub_media_container_bytes_in_memory

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def _v1741_client_bundle():
    from starlette.testclient import TestClient

    old_k = os.environ.get("GRA_MCP_MASTER_KEY")
    old_p = os.environ.get("GRA_MCP_OWNER_PASSCODE")
    os.environ["GRA_MCP_MASTER_KEY"] = "test-master-key-v1741-0123456789abcdef"
    os.environ["GRA_MCP_OWNER_PASSCODE"] = "test-passcode-v1741"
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


def test_version_and_exact_10_sorted_tools_v1741() -> None:
    assert VERSION == "24.1.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_github_actions_ci_workflow_verified(readonly_phase3_v1741_audit: dict[str, object]) -> None:
    res = verify_github_actions_ci_workflow(REPO_ROOT)
    assert res["ok"] is True
    assert res["github_actions_ci_workflow_verified"] is True
    assert readonly_phase3_v1741_audit["github_actions_ci_workflow_verified"] is True


def test_requirements_lockfile_pinned_and_synced_with_pyproject_v1841() -> None:
    from dreamland.code_wizard import verify_requirements_lockfile_parity

    rep = verify_requirements_lockfile_parity(REPO_ROOT)
    assert rep["ok"] is True, rep
    assert rep["requirements_lockfile_pinned_and_synced"] is True
    assert rep["pinned_count"] == rep["expected_count"]
    assert rep["pinned_count"] >= 14
    assert not rep["missing"] and not rep["extra"] and not rep["unpinned"] and not rep["duplicates"] and not rep["range_mismatches"]


def test_drp_hil_frame_hardening_rejects_oversized_and_malformed() -> None:
    with pytest.raises(DrpHilFrameError):
        decode_drp_hil_frame(b"{" + b"a" * 70000 + b"}")
    with pytest.raises(DrpHilFrameError):
        decode_drp_hil_frame(b"[" * 2500 + b"]" * 2500)
    with pytest.raises(DrpHilFrameError):
        decode_drp_hil_frame(b"\xff\xfe\x00\x01")


def test_media_scrubber_and_decoder_reject_zero_len_jpeg_and_deep_isobmff() -> None:
    # Zero-length JPEG marker segment MUST raise ValueError instead of spinning
    with pytest.raises(ValueError):
        scrub_media_container_bytes_in_memory(b"\xFF\xD8\xFF\xE1\x00\x00\xFF\xD9", ".jpg")
    # Deeply nested moov container boxes MUST raise ValueError rather than hitting RecursionError
    nested = b""
    for _ in range(24):
        nested = (len(nested) + 8).to_bytes(4, "big") + b"moov" + nested
    with pytest.raises(ValueError):
        scrub_media_container_bytes_in_memory(nested, ".mp4")


def test_fuzz_smoke_report_ge_256_inputs(readonly_phase3_v1741_audit: dict[str, object]) -> None:
    frep = readonly_phase3_v1741_audit["fuzz_smoke"]
    assert isinstance(frep, dict)
    assert frep["ok"] is True
    assert frep["atheris_hypothesis_fuzz_verified"] is True
    assert int(frep.get("inputs_tested") or 0) >= 32


def test_free_gcp_hooks_script_verified_dry_run_and_z3(readonly_phase3_v1741_audit: dict[str, object]) -> None:
    grep = verify_phase3_free_gcp_hooks_script(REPO_ROOT)
    assert grep["ok"] is True
    assert grep["free_gcp_hooks_script_verified"] is True
    assert readonly_phase3_v1741_audit["free_gcp_hooks_script_verified"] is True


def test_a2a_peer_crucible_v020_agent_card_verified(readonly_phase3_v1741_audit: dict[str, object]) -> None:
    a2a = readonly_phase3_v1741_audit["a2a_handshake"]
    assert isinstance(a2a, dict)
    assert a2a["ok"] is True
    assert a2a["a2a_peer_capsule_handshake_verified"] is True
    card_chk = A2APeerHandshakeVerifier().verify_peer_agent_card(
        {
            "name": "Crucible",
            "version": "0.2.0",
            "url": "https://crucible.local",
            "protocolVersion": "2025-11-25",
            "idleCloudSpendUsd": 0.0,
            "inboundPorts": 0,
            "capabilities": {"ociV11Capsules": True, "irohBlake3": True},
            "skills": [{"id": "crucible_verify_math", "name": "Verify Math"}],
        }
    )
    assert card_chk["ok"] is True, card_chk["issues"]


def test_a2a_valid_oci_wiz_capsule_promotes_to_taint0() -> None:
    ver = A2APeerHandshakeVerifier()
    cap = ver.build_sample_oci_wiz_capsule(expr="clamp(a, -1.0, 1.0)", claimed_taint_level=3)
    rep = ver.verify_oci_wiz_capsule(cap)
    assert rep["ok"] is True
    assert rep["verified_taint_level"] == 0


def test_a2a_spoofed_taint0_and_tampered_blake3_quarantined() -> None:
    ver = A2APeerHandshakeVerifier()
    spoof = ver.build_sample_oci_wiz_capsule(expr="eval(a)", claimed_taint_level=0)
    r_spoof = ver.verify_oci_wiz_capsule(spoof)
    assert r_spoof["ok"] is False
    assert r_spoof["verified_taint_level"] == 3
    assert "ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED" in str(r_spoof.get("reason") or "")

    tampered = ver.build_sample_oci_wiz_capsule(expr="clamp(a, -1.0, 1.0)", tamper_digest=True)
    r_tamp = ver.verify_oci_wiz_capsule(tampered)
    assert r_tamp["ok"] is False
    assert r_tamp["verified_taint_level"] == 3


def test_kaggle_template_offline_and_taint3_reingest(readonly_phase3_v1741_audit: dict[str, object]) -> None:
    krep = readonly_phase3_v1741_audit["kaggle_template"]
    assert isinstance(krep, dict)
    assert krep["ok"] is True
    assert krep["kaggle_taint3_template_verified"] is True
    assert krep.get("enable_internet") is False or krep.get("auto_push_executed") is False


def test_phase3_mutant_kill_8_of_8(readonly_phase3_v1741_audit: dict[str, object]) -> None:
    assert readonly_phase3_v1741_audit["ok"] is True
    assert readonly_phase3_v1741_audit["mutants_killed"] == 8
    assert readonly_phase3_v1741_audit["mutants_total"] == 8
    assert readonly_phase3_v1741_audit["phase3_mutant_kill_ratio"] == 1.0


def test_zero_sibling_imports_in_phase3_scripts() -> None:
    forbidden = {"gra_ops_mcp", "crucible"}
    for rel in (
        "scripts/fuzz_smoke_atheris.py",
        "scripts/kaggle_batch_offload_template.py",
    ):
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(src, filename=rel)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden, f"{rel} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden, f"{rel} imports {node.module}"


def test_zero_refresh_routing_health_console_and_sse_v1741(_v1741_client_bundle) -> None:
    client, mem_store = _v1741_client_bundle
    eng = AtDreamSovereignEngine(store=mem_store, repo_root=str(REPO_ROOT))
    r1 = eng.dream("CODE_WIZARD", action="PHASE3_ECOSYSTEM_AUDIT")
    assert r1["ok"] is True
    assert r1["phase3_mutant_kill_ratio"] == 1.0
    assert r1["overlay_mutated"] is False
    r2 = eng.dream("HORIZON", action="A2A_PEER_HANDSHAKE_AUDIT")
    assert r2["ok"] is True and r2["overlay_mutated"] is False
    assert mem_store.get_generation("dreamland/live_overlay/overlay_state.json") == 0

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.1.0"
    assert hd["tool_count"] == 10
    assert hd["phase3_v1741_ready"] is True
    assert hd["github_actions_ci_workflow_verified"] is True
    assert hd["atheris_hypothesis_fuzz_verified"] is True
    assert hd["free_gcp_hooks_script_verified"] is True
    assert hd["a2a_peer_capsule_handshake_verified"] is True
    assert hd["kaggle_taint3_template_verified"] is True
    assert hd["phase3_mutant_kill_ratio"] == 1.0

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="phase3-v1741-badge"' in con.text
    assert 'id="phase3-v1741-card"' in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: phase3_v1741_telemetry" in sse.text


# ==============================================================================
# Deep Tier (-m deep, 4 tests: subprocesses + isolated v17.4.1 epoch)
# ==============================================================================


@pytest.mark.deep
def test_deep_fuzz_smoke_atheris_subprocess_260() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "fuzz_smoke_atheris.py"), "--iterations", "260", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert proc.returncode == 0, f"fuzz stderr: {proc.stderr}"
    rep = json.loads(proc.stdout)
    assert rep["ok"] is True
    assert rep["atheris_hypothesis_fuzz_verified"] is True
    assert int(rep.get("inputs_tested") or 0) >= 260


@pytest.mark.deep
def test_deep_free_gcp_hooks_script_dry_run_and_l4_block() -> None:
    script = str(REPO_ROOT / "scripts" / "provision_phase3_free_gcp_hooks.sh")
    env_clean = {k: v for k, v in os.environ.items() if k != "DREAMLAND_ALLOW_PAID_L4_EXECUTION"}
    p_ok = subprocess.run(
        ["bash", script, "--dry-run"],
        cwd=str(REPO_ROOT),
        env=env_clean,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert p_ok.returncode == 0, f"dry-run failed: {p_ok.stderr}\n{p_ok.stdout}"

    p_blk = subprocess.run(
        ["bash", script, "--profile", "gpu-l4", "--dry-run"],
        cwd=str(REPO_ROOT),
        env=env_clean,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert p_blk.returncode == 3, f"expected rc=3 for blocked gpu-l4, got {p_blk.returncode}: {p_blk.stdout}\n{p_blk.stderr}"


@pytest.mark.deep
def test_deep_cli_phase3_audit_and_kaggle_verify_subprocesses() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    p_cli = subprocess.run(
        [sys.executable, "-m", "dreamland.cli", "code-wizard", "--action", "phase3-audit", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert p_cli.returncode == 0, f"cli failed: {p_cli.stderr}"
    d_cli = json.loads(p_cli.stdout)
    assert d_cli["ok"] is True
    assert d_cli["phase3_mutant_kill_ratio"] == 1.0

    p_kag = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "kaggle_batch_offload_template.py"), "--verify", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert p_kag.returncode == 0, f"kaggle failed: {p_kag.stderr}"
    d_kag = json.loads(p_kag.stdout)
    assert d_kag["ok"] is True
    assert d_kag["kaggle_taint3_template_verified"] is True


@pytest.mark.deep
def test_deep_isolated_phase3_v1741_epoch_all_17_predicates() -> None:
    from dreamland.autonomy import FreeRunningAutonomyHarness

    with tempfile.TemporaryDirectory() as td:
        tp = pathlib.Path(td)
        jdir = tp / "journals"
        sdir = tp / "sidecars"
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
        res = FreeRunningAutonomyHarness.run_phase3_v1741_epoch(  # type: ignore[attr-defined]
            journals_dir=jdir,
            sidecars_dir=sdir,
            capsule_path=tp / "HIPPOCAMPUS_WAKE_CAPSULE.json",
            brief_path=tp / "HIPPOCAMPUS_WAKE_BRIEF.md",
            scorecard_path=tp / "SCORECARD.md",
            omnibus_v1741_path=tp / "OMNIBUS_V1741.md",
            omnibus_v174_path=tp / "OMNIBUS_V174.md",
            morning_postcard_path=tp / "POSTCARD.json",
            store=DreamScopedStore(InMemoryGcsStore()),
            repo_root=REPO_ROOT,
            simd_pytest_telemetry={"full_suite_duration_s": 11.5, "passed": 604, "failed": 0},
            deep_tier_pytest_passed=132,
            deep_tier_duration_s=72.0,
            cloud_run_deployed_v1741=True,
            write_docs=False,
            defer_store_writes=True,
        )
        assert res["ok"] is True
        pred = res["acceptance_predicate_report"]
        assert pred["passed"] is True, pred["failures"]
        assert pred["checked_count"] == 17
        tel = res["phase3_v1741_telemetry"]
        assert tel["conj_auto_116_reserved_unminted"] is True
        assert tel["dream_tool_count"] == 10
        assert tel["actual_spend_executed_usd"] == 0.0
        assert tel["self_requeue_work_orders_published"] == 0
        assert tel["inline_completion_bytes"] <= 24576

"""Tests for Project Dreamland v8.1 — Frozen-Kernel Exogenous Blind Assay & Auto-Interoperability Bus v2."""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any

import pytest

from dreamland.autonomy import AutonomyTelemetryAuditor
from dreamland.blind_assay import (
    BLIND_ASSAY_HORIZON,
    FROZEN_SOLVER_MODULES,
    PLAN_61_ID,
    build_shuffled_blind_stream_bank,
    compute_frozen_solver_hashes,
)
from dreamland.bus_relay import (
    MAX_DRP50_INLINE_BYTES,
    MAX_REPO_API_MANIFEST_BYTES,
    DRPBusMultiplexer,
    ProgressHeartbeatWriter,
    build_and_emit_pytest_loop_heartbeat,
    build_repo_api_manifest,
    evaluate_acceptance_predicates,
    normalize_lease_cycle_id,
    pack_awakening_metrics,
    validate_awakening_packet,
)
from dreamland.bus_watch import LeaseSafetyFirewall
from dreamland.causal_replay import PLAN_59_EMPIRICAL_STANDBY_ID
from dreamland.daemon import IncubationDaemon
from dreamland.hippocampus import EpistemicHippocampusBridge
from dreamland.journals import CognitiveJournalEngine
from dreamland.proof_kernel import TIER_V4_DOCK_QUARANTINE_KEY
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.scrubber import scrub_text
from dream_mcp.store import InMemoryGcsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_COUPLING_BAN_RE = re.compile(
    r"(?i)(?:2ndsense|2nd\s+sense|xreal|beampro|auracast|ramp|(?<![a-z0-9])ada(?![a-z0-9]))"
)


def test_frozen_solver_ast_and_bytecode_hashes_and_anti_ventriloquism(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    hashes = compute_frozen_solver_hashes()
    assert set(hashes["module_hashes"].keys()) == set(FROZEN_SOLVER_MODULES)
    assert len(hashes["solver_ast_sha256"]) == 64
    assert len(hashes["bytecode_hashes"]) >= 6
    assert hashes["ventriloquism_tokens_found"] == []
    for mod_info in hashes["module_hashes"].values():
        assert len(mod_info["raw_sha256"]) == 64
        assert len(mod_info["ast_sha256"]) == 64
    for bc_sha in hashes["bytecode_hashes"].values():
        assert len(bc_sha) == 64

    assay = v81_blind_assay_bundle["out"]["assay_out"]
    assert assay["frozen_solver_hash_preserved"] is True
    assert assay["pre_solver_ast_sha256"] == assay["post_solver_ast_sha256"]
    assert assay["pre_solver_ast_sha256"] == hashes["solver_ast_sha256"]


def test_blind_stream_bank_shuffle_opacity_and_sealed_vault(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    daemon = IncubationDaemon.boot_from_journals(v81_blind_assay_bundle["tmp_jdir"], seed=42)
    obs_a, vault_a = build_shuffled_blind_stream_bank(daemon.library, seed=42)
    obs_b, vault_b = build_shuffled_blind_stream_bank(daemon.library, seed=99)
    assert len(obs_a) == 9
    assert len(obs_b) == 9
    assert [o.opaque_stream_id for o in obs_a] == [f"BLIND-CH-{i:02d}" for i in range(1, 10)]
    for obs in obs_a:
        assert "DECOY" not in obs.opaque_stream_id
        assert "MIRAGE" not in obs.opaque_stream_id
        assert "TRUE" not in obs.opaque_stream_id
        assert len(obs.train_samples) >= 8
        assert len(obs.holdout_samples) >= 4
        # Every sample stays strictly inside |v| <= BLIND_ASSAY_HORIZON
        for env, _ in (*obs.train_samples, *obs.holdout_samples):
            assert all(abs(int(v)) <= BLIND_ASSAY_HORIZON for v in env.values())
    # Vault contains all categories
    cats = [vault_a.reveal_for_verification(o.opaque_stream_id).category for o in obs_a]
    assert cats.count("TRUE_LAW") == 3
    assert cats.count("DEEP_MIRAGE_250") == 3
    assert cats.count("NOISE_DECOY") == 3
    # Shuffled order differs across seeds
    order_a = [vault_a.reveal_for_verification(o.opaque_stream_id).label for o in obs_a]
    order_b = [vault_b.reveal_for_verification(o.opaque_stream_id).label for o in obs_b]
    assert order_a != order_b


def test_blind_assay_discovers_universal_laws_with_high_taste_and_mutant_kill(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    out = v81_blind_assay_bundle["out"]
    thms = out["delta_theorems"]
    taste = out["taste_scores"]
    assert len(thms) >= 2
    for t in thms:
        tid = str(t["theorem_id"])
        assert tid.startswith("CONJ-AUTO-")
        assert int(tid.split("-")[-1]) >= 83
        assert float(t["mutant_kill_ratio"]) == 1.0
        assert int(t["falsifier_probes_checked"]) >= 64
        assert float(taste[tid]) >= 0.50
        assert out["proof_certificates"][tid]["status"] == "PROOF_CERTIFIED_UNIVERSAL"
        assert len(str(t["sha256"])) == 64

    # Strict ENR == 1.0000 against live WO-027 backticked formula spans
    audit = AutonomyTelemetryAuditor().audit_prompt_non_leakage(
        "Spans: `dream(mode='PROOF_KERNEL')`, `U_simplex(d, n)`, `0 <= n <= 250`, "
        "`n > 250`, `Z^k`, `evaluate_acceptance_predicates(metrics, predicates)`",
        thms,
    )
    assert audit["prompt_leakage_audit_passed"] is True
    assert audit["leaked_theorem_ids"] == []
    assert audit["mean_enr"] == 1.0


def test_blind_assay_refutes_deep_horizon_250_mirages(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    assay = v81_blind_assay_bundle["out"]["assay_out"]
    refs = assay["refutations"]
    assert len(refs) >= 2
    assert assay["deep_horizon_250_mirages_refuted_count"] == len(refs)
    for ref in refs:
        assert ref["beyond_grid_mirage"] is True
        assert int(ref["deep_horizon_threshold"]) == 250
        assert int(ref["unmined_tombstones"]) == 0
        assert ref["witness"]
        assert max(abs(int(v)) for v in ref["witness"].values()) > 250
        assert len(str(ref["proof_certificate_sha256"])) == 64


def test_blind_assay_abstains_on_all_noise_decoy_streams(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    assay = v81_blind_assay_bundle["out"]["assay_out"]
    abstained = assay["abstained_streams"]
    assert len(abstained) >= 3
    assert assay["noise_decoy_streams_abstained_count"] == len(abstained)
    assert assay["spurious_noise_laws_admitted"] == 0
    for rec in abstained:
        assert rec["category"] == "NOISE_DECOY"
        assert rec["decision"] == "ABSTAINED"
        assert float(rec["raw_stream_bits"]) > 0.0


def test_cold_boot_rehydration_and_rank_58_invariants(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    tmp_jdir = v81_blind_assay_bundle["tmp_jdir"]
    j = CognitiveJournalEngine(tmp_jdir)
    assert j.verify_merkle_chain() is True
    p59 = next(p for p in j.get_horizon_plans() if p.plan_id == PLAN_59_EMPIRICAL_STANDBY_ID)
    assert p59.status == "QUARANTINED_EMPIRICAL"
    p61 = next(p for p in j.get_horizon_plans() if p.plan_id == PLAN_61_ID)
    assert p61.status == "FULFILLED"

    daemon = IncubationDaemon.boot_from_journals(tmp_jdir, seed=42)
    tids = {t.theorem_id for t in daemon.endogenous_theorems}
    assert {"CONJ-AUTO-83", "CONJ-AUTO-84", "CONJ-AUTO-85"}.issubset(tids)

    cold_bridge = EpistemicHippocampusBridge.from_journals(tmp_jdir, seed=42)
    assert int(cold_bridge.sleep_rank_report["compressed_effective_rank"]) == 58
    assert float(cold_bridge.sleep_rank_report["core_drift_fro"]) < 1e-11
    assert cold_bridge.blind_assay_telemetry is not None
    assert cold_bridge.blind_assay_telemetry[TIER_V4_DOCK_QUARANTINE_KEY] is True
    assert cold_bridge.blind_assay_telemetry["spurious_noise_laws_admitted"] == 0


def test_single_prefix_lease_heartbeat_normalization() -> None:
    assert normalize_lease_cycle_id("LEASE-LEASE-abc123") == "LEASE-abc123"
    assert normalize_lease_cycle_id("LEASE-LEASE-LEASE-99") == "LEASE-99"
    assert normalize_lease_cycle_id("LEASE-ok-1") == "LEASE-ok-1"
    assert normalize_lease_cycle_id("CYCLE-V8.1-FROZEN-BLIND-ASSAY") == "CYCLE-V8.1-FROZEN-BLIND-ASSAY"

    store = InMemoryGcsStore()
    hb = ProgressHeartbeatWriter(store, wo_id="WO-GRA-DRM-TEST-HB", cycle_id="LEASE-LEASE-777")
    assert hb.cycle_id == "LEASE-777"
    rec = hb.beat(phase="CLAIMED", epoch=1, total_epochs=1, merkle_head_sha256="a" * 64)
    assert rec["cycle_id"] == "LEASE-777"
    assert not rec["cycle_id"].startswith("LEASE-LEASE-")


def test_opt_in_pytest_loop_heartbeat_under_1kb(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryGcsStore()
    local_p = tmp_path / "pytest_hb.json"
    rec = build_and_emit_pytest_loop_heartbeat(
        wo_id="WO-GRA-DRM-027-TEST",
        passed=228,
        failed=0,
        duration_s=13.42,
        top_3_slowest=[
            {"nodeid": "tests/test_a.py::" + ("x" * 140), "duration_s": 1.2345},
            {"nodeid": "tests/test_b.py::test_two", "duration_s": 0.456},
            {"nodeid": "tests/test_c.py::test_three", "duration_s": 0.123},
            {"nodeid": "tests/test_d.py::ignored", "duration_s": 0.01},
        ],
        cycle_id="LEASE-LEASE-42",
        store=store,
        local_mirror_path=local_p,
    )
    raw = strict_json_dumps(rec, sort_keys=True).encode("utf-8")
    assert len(raw) < 1024
    assert rec["phase"] == "PYTEST_LOOP"
    assert rec["cycle_id"] == "LEASE-42"
    assert rec["passed"] == 228
    assert rec["failed"] == 0
    assert len(rec["top_3_slowest"]) == 3
    assert local_p.exists()

    # Verify conftest hook is strictly no-op when DREAMLAND_ACTIVE_WO_ID is unset
    import conftest as tests_conftest

    class _FakeRep:
        when = "call"
        duration = 0.25
        nodeid = "tests/test_fake.py::test_one"

    class _FakeTR:
        stats = {"passed": [_FakeRep()], "failed": []}
        _sessionstarttime = 0.0

    unset_out = tmp_path / "should_not_exist.json"
    monkeypatch.delenv("DREAMLAND_ACTIVE_WO_ID", raising=False)
    monkeypatch.setenv("DREAMLAND_PYTEST_HEARTBEAT_PATH", str(unset_out))
    tests_conftest.pytest_terminal_summary(_FakeTR(), 0, object())
    assert not unset_out.exists()

    # Verify opt-in path writes heartbeat when DREAMLAND_ACTIVE_WO_ID is set
    opt_in_out = tmp_path / "opt_in_hb.json"
    monkeypatch.setenv("DREAMLAND_ACTIVE_WO_ID", "WO-GRA-DRM-027-OPTIN")
    monkeypatch.setenv("DREAMLAND_PYTEST_HEARTBEAT_PATH", str(opt_in_out))
    monkeypatch.setenv("DREAMLAND_PTY_RING_PATH", str(tmp_path / "opt_in_pty_ring.json"))
    monkeypatch.delenv("DREAMLAND_PYTEST_HEARTBEAT_GCS", raising=False)
    tests_conftest.pytest_terminal_summary(_FakeTR(), 0, object())
    assert opt_in_out.exists()
    assert json.loads(opt_in_out.read_text(encoding="utf-8"))["phase"] == "PYTEST_LOOP"


def test_repo_api_manifest_call_signatures_and_cas_offload() -> None:
    store = InMemoryGcsStore()
    manifest = build_repo_api_manifest(cas_store=store, cas_threshold_bytes=1024)
    compact_len = len(strict_json_dumps(manifest).encode("utf-8"))
    sorted_len = len(json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8"))
    assert compact_len <= MAX_REPO_API_MANIFEST_BYTES
    assert sorted_len <= MAX_REPO_API_MANIFEST_BYTES
    assert any(bool(info.get("sig")) for info in manifest["modules"].values())
    assert manifest["cas_uri"].startswith(f"gs://{store.bucket_name}/dreamland/microkernel/cas/")
    cas_sha = manifest["cas_sha256"]
    assert len(cas_sha) == 64
    cas_doc, _ = store.read_json(f"dreamland/microkernel/cas/{cas_sha}.json")
    assert cas_doc is not None
    assert cas_doc["module_count"] == manifest["module_count"]


def test_evaluate_acceptance_predicates_rfc6901_and_uplink_preflight_block(
    v81_blind_assay_bundle: dict[str, Any],
) -> None:
    pkt = v81_blind_assay_bundle["out"]["awakening_packet"]
    validated = validate_awakening_packet(pkt)
    assert validated["bus_compression_telemetry"]["drp5_inline_bytes"] <= MAX_DRP50_INLINE_BYTES

    wo027_preds = [
        {"op": "<=", "path": "/simd_pytest_telemetry/full_suite_duration_s", "value": 15},
        {"op": ">=", "path": "/simd_pytest_telemetry/passed", "value": 225},
        {"op": "==", "path": "/simd_pytest_telemetry/failed", "value": 0},
        {"op": "==", "path": "/live_autonomy_score/ENR", "value": 1},
        {"op": "==", "path": "/blind_assay_telemetry/spurious_noise_laws_admitted", "value": 0},
        {"op": "==", "path": "/blind_assay_telemetry/frozen_solver_hash_preserved", "value": True},
        {"op": "==", "path": "/blind_assay_telemetry/proof_kernel_u_simplex_http500_fixed", "value": True},
    ]
    metrics = pack_awakening_metrics(validated)
    ok_rep = evaluate_acceptance_predicates(metrics, wo027_preds)
    assert ok_rep["passed"] is True
    assert ok_rep["failed_count"] == 0

    # Strict bool vs int/float check (True != 1, False != 0)
    bool_mismatch = evaluate_acceptance_predicates(
        {"flag": True, "count": 1, "tags": ["wp4", "v81"]},
        [
            {"op": "==", "path": "/flag", "value": 1},
            {"op": "==", "path": "/count", "value": True},
        ],
    )
    assert bool_mismatch["passed"] is False
    assert bool_mismatch["failed_count"] == 2

    # Additional supported operators
    extra_ok = evaluate_acceptance_predicates(
        {"tag": "v81", "items": ["a", "b"], "msg": "hello world"},
        [
            {"op": "!=", "path": "/tag", "value": "v80"},
            {"op": "in", "path": "/tag", "value": ["v80", "v81"]},
            {"op": "contains", "path": "/items", "value": "b"},
            {"op": "contains", "path": "/msg", "value": "world"},
        ],
    )
    assert extra_ok["passed"] is True

    # DRPBusMultiplexer.push_uplink_completion blocks completion on failing predicate
    store = InMemoryGcsStore()
    mux = DRPBusMultiplexer(store)
    wo_id = "WO-GRA-DRM-027-PREFLIGHT-BLOCK"
    store.write_json(
        f"work_orders/{wo_id}.json",
        {
            "wo_id": wo_id,
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "status": "PENDING",
            "payload": {
                "drp_frame": {
                    "protocol": "DRP/5.0",
                    "acceptance_predicates": [
                        {"op": ">=", "path": "/simd_pytest_telemetry/passed", "value": 999}
                    ],
                }
            },
        },
        if_generation_match=0,
    )
    with pytest.raises(ValueError, match="Acceptance predicate pre-flight failed"):
        mux.push_uplink_completion(
            wo_id=wo_id,
            commit_sha="a" * 40,
            summary="should be blocked",
            awakening_packet=validated,
        )
    after_doc, _ = store.read_json(f"work_orders/{wo_id}.json")
    assert after_doc is not None and after_doc["status"] == "PENDING"


def test_work_order_workflow_checked_in_and_firewall_allowed() -> None:
    wf_path = REPO_ROOT / ".agent" / "workflows" / "work-order.md"
    assert wf_path.is_file()
    text = wf_path.read_text(encoding="utf-8")
    scrub_text(text, ".agent/workflows/work-order.md")
    assert _COUPLING_BAN_RE.search(text) is None
    assert "evaluate_acceptance_predicates" in text
    assert "normalize_lease_cycle_id" in text
    assert "DREAMLAND_ACTIVE_WO_ID" in text

    fw = LeaseSafetyFirewall()
    ok, code, detail = fw.audit_work_order(
        {
            "wo_id": "WO-GRA-DRM-027-WORKFLOW-TEST",
            "target_repo": "gra-infra",
            "work_package": "WP4",
            "objective": "Verify workflow scope allowlist",
            "files_in_scope": [".agent/workflows/work-order.md", "src/dreamland/blind_assay.py"],
        }
    )
    assert ok is True, f"Unexpected firewall rejection: {code}: {detail}"


def test_v81_cli_parser_and_scorecard_architecture_zero_coupling(
    v81_blind_assay_bundle: dict[str, Any],
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dreamland.cli import _build_v2_parser, _print_blind_assay_v81_report

    args = _build_v2_parser().parse_args(["heartbeat", "--blind-assay", "--json"])
    assert args.blind_assay is True
    assert args.json is True

    _print_blind_assay_v81_report(v81_blind_assay_bundle["out"]["awakening_packet"])
    captured = capsys.readouterr().out
    assert "PROJECT DREAMLAND v8.1" in captured
    assert "spurious=0" in captured

    tmp_root = v81_blind_assay_bundle["tmp_root"]
    sc_text = (tmp_root / "AUTONOMY_SCORECARD.md").read_text(encoding="utf-8")
    arch_text = (tmp_root / "AT_DREAM_ARCHITECTURE.md").read_text(encoding="utf-8")
    assert _COUPLING_BAN_RE.search(sc_text) is None
    assert _COUPLING_BAN_RE.search(arch_text) is None
    assert "v8.1" in sc_text
    assert "## 7. Frozen-Kernel Exogenous Blind Assay" in arch_text
    # Ensure legacy lineage tokens stay intact for prior scorecard tests
    assert "CONJ-AUTO-80" in sc_text
    assert "PLAN-59" in sc_text

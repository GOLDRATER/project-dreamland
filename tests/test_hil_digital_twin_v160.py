"""Tests for Project Dreamland v16.0.0 (WO-DRM-014):
JRN-0576 assimilation, bounded (<=4 epoch) closed-loop 3-organ DRP-HIL/1.0
bench digital-twin rehearsal (CONJ-AUTO-113..115, MOP_87..89),
anti-runaway agy circuit-breaker integration, v9.0-v16.0 Notebook omnibus,
@Dream HIL_DIGITAL_TWIN mode, CLI hil-rehearsal, /health & /console SSE.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.cli import main as cli_main
from dreamland.embodied_io import (
    audit_hw_docs_pii_and_firewall,
    audit_public_github_release_readiness,
)
from dreamland.hil_digital_twin_v160 import (
    AGENDA_ORIGIN_HIL_V160,
    MAX_ALLOWED_HIL_EPOCHS,
    DrpHilBenchDigitalTwinV160,
    refute_hil_v160_mirages,
    simulate_organ_a_uno_r4_rotary_kelvin,
    simulate_organ_b_rp2350_tetra_pdm_thermal,
    simulate_organ_c_synthetic_50mm_sbs_specular,
)
from dreamland.journals import CognitiveJournalEngine
from dreamland.sovereign_play import assimilate_live_overlay_into_journals

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_KEY = "unit-test-dream-master-key-v160-deterministic"
OWNER_PASSCODE = "unit-test-dream-passcode-v160"


@pytest.fixture(scope="module")
def _v160_shared_runtime():
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    app = create_dream_app(
        store=store,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    return store, svc, client


def test_v160_version_and_10_sorted_tools() -> None:
    assert VERSION == "21.2.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    assert "dream_work_order_bus" in DREAM_TOOL_NAMES


def test_bounded_tw1_auto_quiescent_within_4_epochs() -> None:
    with pytest.raises(ValueError):
        DrpHilBenchDigitalTwinV160(seed=20261600, max_epochs=8)
    twin = DrpHilBenchDigitalTwinV160(seed=20261600, max_epochs=4)
    assert twin.max_epochs == MAX_ALLOWED_HIL_EPOCHS == 4
    rep = twin.run_bounded_tw1_epochs()
    assert rep["epochs_executed"] <= 4
    assert rep["within_bounded_cap"] is True
    assert rep["final_state"] == "QUIESCENT"
    assert rep["settled_homeostatically"] is True
    assert rep["idle_cloud_spend_usd"] == 0.0
    assert rep["final_erank_tw1"] <= 0.15


def test_organ_a_uno_r4_rotary_kelvin_watchdog_and_crc16() -> None:
    org_a = simulate_organ_a_uno_r4_rotary_kelvin(n_rows=24, n_spikes=2, seed=20261601)
    assert org_a.taint_namespace == "sensory.raw.hil_v160.organ_a_uno_r4"
    assert org_a.watchdog_tripped is True
    assert org_a.watchdog_u_pwm == 0.0
    assert org_a.coast_to_zero is True
    assert org_a.watchdog_cutoff_ms <= 100.0
    assert org_a.crc_verified_count >= 24
    assert org_a.quantization_bits == 12
    assert len(org_a.rows["col_0"]) == 24


def test_organ_b_rp2350_tetra_pdm_thermal_frames_and_crc16() -> None:
    org_b = simulate_organ_b_rp2350_tetra_pdm_thermal(n_rows=24, n_spikes=2, seed=20261602)
    assert org_b["taint_namespace"] == "sensory.raw.hil_v160.organ_b_rp2350"
    assert org_b["edge_len_mm"] == 80.0
    assert org_b["crc_verified_count"] >= 24
    assert len(org_b["rows"]["col_0"]) == 24


def test_organ_c_sbs_specular_quarantine_honesty() -> None:
    org_c = simulate_organ_c_synthetic_50mm_sbs_specular(n_rows=24, n_spikes=2, seed=20261603)
    assert org_c["taint_namespace"] == "sensory.raw.hil_v160.organ_c_sbs_stereo"
    assert org_c["physical_xreal_usb_attached"] is False
    assert org_c["plan59_status"] == "QUARANTINED_EMPIRICAL"
    assert org_c["crc_verified_count"] >= 24
    assert len(org_c["rows"]["col_0"]) == 24


def test_hil_v160_three_mirages_refuted() -> None:
    refs = refute_hil_v160_mirages()
    assert len(refs) == 3
    for r in refs:
        assert r["residual_id"]
        assert r["witness"]
        assert r["failure_mode"] == "HIL_DIGITAL_TWIN_MIRAGE_REFUTED"
        assert r["z3_feasible"] is True
        assert r["unmined_tombstones"] == 0


def test_hil_v160_zero_target_formula_leakage_in_discoverer() -> None:
    for rel in ("src/dreamland/open_collider.py", "src/dreamland/pareto_sensor_collider.py"):
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "hil_digital_twin_v160" not in src
        assert "CONJ-AUTO-113" not in src
        assert "CONJ-AUTO-114" not in src
        assert "CONJ-AUTO-115" not in src


def test_jrn_0576_overlay_assimilation_into_temp_journal(tmp_path: Path) -> None:
    jdir = tmp_path / "jrn"
    j = CognitiveJournalEngine(jdir)
    j.append_entry(
        volume_id="VOL-I_NOTIONS",
        cycle_id="SEED-V160",
        title="Seed entry",
        body_markdown="Seed ledger body.",
    )
    overlay = {
        "chronicle_entries": [
            {
                "entry_id": "JRN-0576",
                "entry_sha256": "b28d1c4ea95b59e4ab5ba5a0f0fab95e4ceb6ca820fe118685121d5d44ef4a13",
                "volume_id": "VOL-IV_HORIZON",
                "cycle_id": "OVERLAY-GATE-2026-12-27",
                "title": "GATE-2026-12-27 Submitted (0.00 USD Hardware Seeding)",
                "body_markdown": "Hackster 26e7b8, PCBWay W1212523AS6C1, SKU 32AK9232.",
            }
        ],
        "sparks": [],
        "drained_entry_shas": [],
    }
    res = assimilate_live_overlay_into_journals(j, overlay, cycle_id="CYCLE-TEST-V160")
    assert "JRN-0576" in res["assimilated_orig_entry_ids"]
    assert j.verify_merkle_chain() is True
    assert any(
        isinstance(e.metadata, dict)
        and isinstance(e.metadata.get("assimilated_live_overlay"), dict)
        and e.metadata["assimilated_live_overlay"].get("orig_entry_id") == "JRN-0576"
        for e in j.entries
    )


def test_dream_mcp_hil_digital_twin_status_mode_and_cli_help(_v160_shared_runtime) -> None:
    _store, svc, _client = _v160_shared_runtime
    res = svc.call_tool("dream", {"mode": "HIL_DIGITAL_TWIN", "action": "STATUS"})
    assert res["ok"] is True
    assert res["mode"] == "HIL_DIGITAL_TWIN"
    assert res["action"] == "STATUS"
    assert res["bounded_tw1_report"]["final_state"] == "QUIESCENT"
    assert res["bounded_tw1_report"]["epochs_executed"] <= 4
    assert res["self_requeue_permitted"] is False
    assert res["physical_xreal_usb_attached"] is False

    with pytest.raises(SystemExit) as exc:
        cli_main(["hil-rehearsal", "--help"])
    assert exc.value.code == 0


def test_server_health_and_console_expose_hil_v160_telemetry(_v160_shared_runtime) -> None:
    _store, _svc, client = _v160_shared_runtime
    hd = client.get("/health").json()
    assert hd["version"] == "21.2.0"
    assert hd["tool_count"] == 10
    assert hd["hil_v160_ready"] is True
    assert hd["anti_runaway_circuit_breaker_verified"] is True
    assert hd["self_requeue_work_orders_published"] == 0

    console_html = client.get("/console").text
    assert "hil-v160-card" in console_html

    sse_text = client.get("/console/events?once=true").text
    assert "event: hil_v160_telemetry" in sse_text


def test_persisted_v160_sidecars_and_115_theorems_on_disk() -> None:
    cap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_capsule.json").read_text(encoding="utf-8"))
    snap = json.loads((REPO_ROOT / "docs/dreamland/sidecars/latest_snapshot.json").read_text(encoding="utf-8"))
    tel = cap.get("hil_v160_telemetry") or snap.get("hil_v160_telemetry") or {}
    assert tel.get("jrn_0576_assimilated_into_git") is True
    assert tel.get("anti_runaway_circuit_breaker_verified") is True
    assert int(tel.get("self_requeue_work_orders_published", -1)) == 0
    assert int(tel.get("total_theorems_indexed", 0)) >= 115
    assert tel.get("notebook_omnibus_v9_to_v160_exported") is True
    assert "SPARK-88C86B37" not in list(cap.get("active_open_spark_ids") or [])
    assert "SPARK-33D9C99C" in list(cap.get("active_open_spark_ids") or [])


def test_notebook_omnibus_v9_to_v160_on_disk_and_pii_clean() -> None:
    omni = (REPO_ROOT / "docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md").read_text(encoding="utf-8")
    hw_log = (REPO_ROOT / "docs/dreamland/HARDWARE_ALLOCATION_LOG.md").read_text(encoding="utf-8")
    for tok in ("JRN-0459", "JRN-0576", "CONJ-AUTO-86", "CONJ-AUTO-113", "CONJ-AUTO-115", "26e7b8", "W1212523AS6C1", "32AK9232"):
        assert tok in omni, f"Missing {tok} in NOTEBOOK_V9_TO_V160_OMNIBUS.md"
    for tok in ("26e7b8", "W1212523AS6C1", "C-6C2W1212523A", "C-6C3W1212523A", "32AK9232"):
        assert tok in hw_log, f"Missing {tok} in HARDWARE_ALLOCATION_LOG.md"
    hw_audit = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert hw_audit["ok"] is True, hw_audit["violations"]


@pytest.mark.deep
def test_deep_full_3organ_hil_digital_twin_rehearsal_proves_conj_113_to_115() -> None:
    res = DrpHilBenchDigitalTwinV160(seed=20261600, max_epochs=4).run_rehearsal()
    assert res["ok"] is True
    assert res["agenda_origin"] == AGENDA_ORIGIN_HIL_V160
    assert res["ENR"] == 1.0
    assert res["SAR"] == 1.0
    assert res["hil_digital_twin_theorems_proved"] >= 3
    assert res["min_taste_score"] >= 0.65
    assert res["mirages_refuted_count"] >= 3
    assert res["physical_xreal_usb_attached"] is False
    assert res["plan59_status"] == "QUARANTINED_EMPIRICAL"
    assert res["biba_blocked_direct_core_write"] is True
    assert len(res["promoted_operators"]) == 3
    for thm in res["theorems"]:
        assert thm.mutant_kill_ratio == 1.0


@pytest.mark.deep
def test_deep_hil_v160_decoy_abstention_zero_spurious() -> None:
    res = DrpHilBenchDigitalTwinV160(seed=20261600, max_epochs=4).run_rehearsal()
    assert res["decoys_abstained_count"] >= 3
    assert res["spurious_noise_laws_admitted"] == 0


@pytest.mark.deep
def test_deep_dream_tool_full_hil_rehearsal_and_cli_json(tmp_path: Path) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    mcp_res = svc.call_tool("dream", {"mode": "HIL_DIGITAL_TWIN", "action": "RUN_REHEARSAL"})
    assert mcp_res["ok"] is True
    assert mcp_res["hil_digital_twin_theorems_proved"] >= 3
    assert mcp_res["spurious_noise_laws_admitted"] == 0

    out_file = tmp_path / "hil_out.json"
    rc = cli_main(["hil-rehearsal", "--max-epochs", "4", "--out", str(out_file), "--json"])
    assert rc == 0
    cli_doc = json.loads(out_file.read_text(encoding="utf-8"))
    assert cli_doc["ok"] is True
    assert cli_doc["bounded_tw1_report"]["final_state"] == "QUIESCENT"


@pytest.mark.deep
def test_deep_isolated_run_hil_v160_epoch_passes_all_15_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)

    overlay_doc = {
        "schema": "dreamland.live_overlay_crdt.v1",
        "base_entry_offset": 575,
        "merkle_head_sha256": "5f78b8f7740f14016b10594411b29c025798c2effc400b3fac7e7fdda292651a",
        "chronicle_entries": [
            {
                "entry_id": "JRN-0576",
                "entry_sha256": "b28d1c4ea95b59e4ab5ba5a0f0fab95e4ceb6ca820fe118685121d5d44ef4a13",
                "volume_id": "VOL-IV_HORIZON",
                "cycle_id": "OVERLAY-GATE-2026-12-27",
                "title": "GATE-2026-12-27 Submitted (0.00 USD Hardware Seeding)",
                "body_markdown": "Hackster 26e7b8, PCBWay W1212523AS6C1, C-6C2W1212523A, C-6C3W1212523A, SKU 32AK9232.",
            }
        ],
        "sparks": [],
        "horizon_plans": [],
        "overlay_memories": [],
        "drained_entry_shas": [],
    }
    from dreamland.autonomy import FreeRunningAutonomyHarness

    out = FreeRunningAutonomyHarness.run_hil_v160_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=tmp_path / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_path / "HIPPOCAMPUS_WAKE_BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        omnibus_v160_path=tmp_path / "NOTEBOOK_V9_TO_V160_OMNIBUS.md",
        omnibus_v151_path=tmp_path / "NOTEBOOK_V9_TO_V151_OMNIBUS.md",
        live_overlay_doc=overlay_doc,
        repo_root=REPO_ROOT,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 14.1,
            "full_suite_duration_s": 14.1,
            "speedup_factor": 3.83,
            "passed": 418,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=69,
        deep_tier_duration_s=32.0,
        cloud_run_deployed_v160=True,
        cloud_run_revision="dream-mcp-cortex-test-v160",
    )
    assert out["ok"] is True
    assert out["acceptance_predicate_report"]["passed"] is True
    assert out["acceptance_predicate_report"]["checked_count"] == 15
    tel = out["hil_v160_telemetry"]
    assert tel["jrn_0576_assimilated_into_git"] is True
    assert tel["anti_runaway_circuit_breaker_verified"] is True
    assert tel["self_requeue_work_orders_published"] == 0
    assert tel["hil_digital_twin_theorems_proved"] >= 3
    assert tel["total_theorems_indexed"] >= 115
    assert tel["notebook_omnibus_v9_to_v160_exported"] is True
    assert tel["inline_completion_bytes"] <= 24576
    assert tel["spurious_noise_laws_admitted"] == 0


@pytest.mark.deep
def test_deep_full_repo_public_github_and_hw_docs_scrub_v160() -> None:
    pub_rep = audit_public_github_release_readiness(REPO_ROOT)
    assert pub_rep["public_github_pii_and_gra_scrub_verified"] is True, pub_rep["violations"][:5]
    hw_rep = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert hw_rep["ok"] is True, hw_rep["violations"][:5]

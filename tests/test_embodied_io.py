"""Tests for Project Dreamland v11.1 — DRP-HIL/1.0, Hardware Safety Hypervisor, PII Audit & Active Assay."""

from __future__ import annotations

import json
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from dreamland.ast_mdl import ConceptLibrary
from dreamland.bitemporal_ledger import BiTemporalChronosLedger
from dreamland.cognitive_microkernel import FederatedCognitiveMicrokernel, TaintLevel
from dreamland.embodied_io import (
    ActivePhysicalExperimentController,
    ActuatorSafetyViolation,
    BlindRotaryPendulumPlant,
    DRP_HIL_PROTOCOL,
    DrpHilFrameError,
    DrpHilSequenceError,
    Hw02SensoryIngestor,
    MAX_WATCHDOG_TIMEOUT_MS,
    PhysicalActuatorSafetyHypervisor,
    audit_hw_docs_pii_and_firewall,
    crc16_ccitt,
    decode_drp_hil_frame,
    encode_drp_hil_frame,
    encode_epistemic_led_frame,
)
from dreamland.hippocampus import project_hippocampus_query_from_sidecars
from dreamland.pfo_sandbox import FosterStineAlphaGovernor
from dream_mcp import VERSION
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Fast Tier (not deep) — 14 ultra-fast unit tests (< 0.25s total)
# ---------------------------------------------------------------------------


def test_crc16_ccitt_standard_vector() -> None:
    assert crc16_ccitt(b"123456789") == 0x29B1


def test_drp_hil_frame_roundtrip_and_strict_json() -> None:
    payload = {"type": "HW02_OBS", "seq": 1, "clock_us": 25000, "temp_c": 23.5}
    line = encode_drp_hil_frame(payload)
    assert line.startswith(f"{DRP_HIL_PROTOCOL}|")
    assert line.endswith("\n")
    decoded = decode_drp_hil_frame(line)
    assert decoded == payload


def test_drp_hil_frame_rejects_bad_crc_and_protocol() -> None:
    line = encode_drp_hil_frame({"type": "HW02_OBS", "seq": 0, "clock_us": 1000})
    parts = line.strip().split("|")
    bad_crc = f"{parts[0]}|0000|{parts[2]}\n"
    with pytest.raises(DrpHilFrameError):
        decode_drp_hil_frame(bad_crc)
    with pytest.raises(DrpHilFrameError):
        decode_drp_hil_frame(f"BAD/1.0|{parts[1]}|{parts[2]}\n")


def test_drp_hil_frame_rejects_nan_payload() -> None:
    with pytest.raises(ValueError):
        encode_drp_hil_frame({"type": "HW02_OBS", "val": float("nan")})


def test_hw02_sensory_ingestor_taint3_and_monotonic_seq() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    ing = Hw02SensoryIngestor(mk, node_id="bench0")
    f0 = encode_drp_hil_frame(
        {
            "type": "HW02_OBS",
            "seq": 1,
            "clock_us": 10_000,
            "imu": {"ax": 0.0, "ay": 0.1, "az": 9.81, "gx": 0.0, "gy": 0.0, "gz": 0.2},
            "acoustic_fft_bins": [0.1, 0.2],
            "baro_pa": 101325.0,
            "temp_c": 24.0,
        }
    )
    r0 = ing.ingest_frame_line(f0)
    assert r0["taint_level"] == int(TaintLevel.UNTRUSTED_WEB)
    assert str(r0["namespace"]).startswith("sensory.raw.hw02.")
    assert ing.ingested_count == 1

    # Replay / non-monotonic seq rejected
    with pytest.raises(DrpHilSequenceError):
        ing.ingest_frame_line(f0)


def test_hw02_sensory_ingestor_rejects_non_monotonic_clock() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    ing = Hw02SensoryIngestor(mk, node_id="bench1")
    base = {
        "type": "HW02_OBS",
        "imu": {"ax": 0.0, "ay": 0.0, "az": 9.81, "gx": 0.0, "gy": 0.0, "gz": 0.0},
        "acoustic_fft_bins": [0.1, 0.2],
        "baro_pa": 101325.0,
        "temp_c": 24.0,
    }
    f1 = encode_drp_hil_frame({**base, "seq": 1, "clock_us": 50_000})
    f2 = encode_drp_hil_frame({**base, "seq": 2, "clock_us": 49_000})
    ing.ingest_frame_line(f1)
    with pytest.raises(DrpHilSequenceError):
        ing.ingest_frame_line(f2)


def test_actuator_hypervisor_allows_safe_command_and_emits_crc_frame() -> None:
    hv = PhysicalActuatorSafetyHypervisor(u_max_pwm=0.65, omega_safe_rad_s=18.0, watchdog_timeout_ms=100.0)
    hv.reset_fault(now_us=1_000)
    res = hv.authorize_command(seq=0, u_pwm=0.4, omega_rad_s=2.0, now_us=20_000)
    assert res["authorized"] is True
    assert res["u_pwm"] == 0.4
    assert res["coast_to_zero"] is False
    decoded = decode_drp_hil_frame(res["frame"])
    assert decoded["type"] == "ACT_CMD"
    assert decoded["u_pwm"] == 0.4


def test_actuator_hypervisor_enforces_torque_omega_and_seq_bounds() -> None:
    hv = PhysicalActuatorSafetyHypervisor(u_max_pwm=0.65, omega_safe_rad_s=18.0, watchdog_timeout_ms=100.0)
    hv.reset_fault(now_us=0)
    with pytest.raises(ActuatorSafetyViolation):
        hv.authorize_command(seq=0, u_pwm=0.90, omega_rad_s=0.0, now_us=10_000)
    hv.reset_fault(now_us=20_000)
    os_res = hv.authorize_command(seq=1, u_pwm=0.2, omega_rad_s=25.0, now_us=30_000)
    assert os_res["authorized"] is False
    assert os_res["reason"] == "ANGULAR_VELOCITY_CUTOFF"
    assert os_res["u_pwm"] == 0.0
    assert os_res["coast_to_zero"] is True
    hv.reset_fault(now_us=40_000)
    hv.authorize_command(seq=5, u_pwm=0.1, omega_rad_s=1.0, now_us=50_000)
    with pytest.raises(DrpHilSequenceError):
        hv.authorize_command(seq=5, u_pwm=0.1, omega_rad_s=1.0, now_us=60_000)


def test_actuator_hypervisor_deadman_watchdog_cutoff_under_100ms() -> None:
    assert MAX_WATCHDOG_TIMEOUT_MS == 100.0
    hv = PhysicalActuatorSafetyHypervisor(watchdog_timeout_ms=100.0)
    hv.reset_fault(now_us=0)
    hv.authorize_command(seq=0, u_pwm=0.5, omega_rad_s=1.0, now_us=10_000)
    ok_check = hv.check_watchdog(now_us=80_000)
    assert ok_check["tripped"] is False
    tripped = hv.check_watchdog(now_us=120_000)
    assert tripped["tripped"] is True
    assert tripped["u_pwm"] == 0.0
    assert tripped["coast_to_zero"] is True
    assert tripped["reason"] == "DEADMAN_WATCHDOG_TIMEOUT"


def test_epistemic_led_frame_encoding() -> None:
    line = encode_epistemic_led_frame(
        mode="five_lobe_erank",
        t_ep=0.42,
        lobe_eranks=[21.1, 24.0, 28.6, 18.7, 20.6, 99.9],
        surprise_active=False,
        quiescent=False,
        seq=7,
        clock_us=70_000,
    )
    doc = decode_drp_hil_frame(line)
    assert doc["type"] == "LED_STATE"
    assert doc["mode"] == "FIVE_LOBE_ERANK"
    assert len(doc["lobe_eranks"]) == 5


def test_blind_rotary_pendulum_exact_work_energy_step() -> None:
    plant = BlindRotaryPendulumPlant(q=Fraction(1, 2), w=Fraction(1))
    st = plant.step(Fraction(1, 4))
    j, k = plant.inertia_j, plant.stiffness_k
    lhs = j * st["w1"] * st["w1"] + k * st["q1"] * st["q1"]
    rhs = j * st["w0"] * st["w0"] + k * st["q0"] * st["q0"] + 2 * st["u"] * (st["q1"] - st["q0"])
    assert lhs == rhs


def test_hw_log_001_pii_and_firewall_audit_clean() -> None:
    res = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert res["ok"] is True
    assert res["hw_log_pii_scrub_verified"] is True
    assert res["file_count"] >= 9
    assert res["violations"] == []


def test_uno_r4_firmware_and_hw03_cad_netlist_present() -> None:
    ino = (REPO_ROOT / "firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino").read_text(encoding="utf-8")
    assert "0x1021u" in ino and "0xFFFFu" in ino
    assert "WATCHDOG_TIMEOUT_MS = 100UL" in ino
    assert "Arduino_LED_Matrix.h" in ino
    assert "AS5600_ADDR = 0x36" in ino

    scad = (REPO_ROOT / "hardware/hw03_pendulum_rig/pendulum_reaction_wheel_mount.scad").read_text(encoding="utf-8")
    assert "magnet_air_gap      = 1.5;" in scad
    assert "module reaction_wheel()" in scad
    assert "module pendulum_arm()" in scad

    net = (REPO_ROOT / "hardware/hw03_pendulum_rig/hw03_opto_isolated_dual_rail.net").read_text(encoding="utf-8")
    assert "6N137" in net and "PC817" in net and "DRV8871" in net and "R_WD_PULLDOWN" in net
    assert "+5V_LOGIC" in net and "+12V_MOTOR" in net


def test_version_and_hw_campaign_deadlines() -> None:
    assert VERSION == "23.1.0"
    hw_log = (REPO_ROOT / "docs/dreamland/HARDWARE_ALLOCATION_LOG.md").read_text(encoding="utf-8")
    assert "HW-LOG-001" in hw_log
    assert "January 10, 2027" in hw_log
    assert "Emotion in Motion" in hw_log
    assert "PCBWay" in hw_log
    assert "element14" in hw_log


def test_pii_auditor_catches_synthetic_pii_and_corp_tokens(tmp_path: Path) -> None:
    hw_path = tmp_path / "docs/dreamland/HARDWARE_ALLOCATION_LOG.md"
    hw_path.parent.mkdir(parents=True, exist_ok=True)
    hw_path.write_text(
        "Fake SSN 123-45-6789, email alice@example.org, addr 456 Maple Street.\n",
        encoding="utf-8",
    )
    res = audit_hw_docs_pii_and_firewall(tmp_path)
    assert res["ok"] is False
    cats = {v["category"] for v in res["violations"]}
    assert {"SSN", "EMAIL", "STREET_ADDRESS"}.issubset(cats)


def test_drp_hil_frame_rejects_bearer_secret() -> None:
    from dream_mcp.scrubber import ScrubberRejectionError

    with pytest.raises(ScrubberRejectionError):
        encode_drp_hil_frame({"type": "HW02_OBS", "auth": "Bearer sk-1234567890abcdef1234567890"})


def test_actuator_hypervisor_constructor_rejects_unsafe_limits() -> None:
    with pytest.raises(ValueError):
        PhysicalActuatorSafetyHypervisor(watchdog_timeout_ms=101.0)
    with pytest.raises(ValueError):
        PhysicalActuatorSafetyHypervisor(u_max_pwm=1.2)
    with pytest.raises(ValueError):
        PhysicalActuatorSafetyHypervisor(omega_safe_rad_s=0.0)


def test_hw02_ingestor_rejects_malformed_imu_and_invalid_seq() -> None:
    mk = FederatedCognitiveMicrokernel(DreamScopedStore(InMemoryGcsStore()))
    ing = Hw02SensoryIngestor(mk, node_id="bench2")
    with pytest.raises(DrpHilFrameError):
        ing.ingest_frame_line(encode_drp_hil_frame({"type": "HW02_OBS", "seq": 0, "clock_us": 1000}))
    with pytest.raises(DrpHilFrameError):
        ing.ingest_frame_line(encode_drp_hil_frame({"type": "HW02_OBS", "seq": -1, "clock_us": 1000}))
    with pytest.raises(DrpHilFrameError):
        ing.ingest_frame_line(encode_drp_hil_frame({"type": "HW02_OBS", "seq": True, "clock_us": 1000}))


def test_led_frame_all_four_modes_and_plant_reset_conservation() -> None:
    for mode in ("CURIOSITY", "FIVE_LOBE_ERANK", "SURPRISE", "QUIESCENT"):
        line = encode_epistemic_led_frame(
            mode=mode,
            t_ep=0.35,
            lobe_eranks=[20.0, 22.0, 25.0, 18.0, 21.0],
            surprise_active=(mode == "SURPRISE"),
            quiescent=(mode == "QUIESCENT"),
            seq=1,
            clock_us=10_000,
        )
        doc = decode_drp_hil_frame(line)
        assert doc["mode"] == mode
    plant = BlindRotaryPendulumPlant()
    plant.reset(q0=Fraction(1), w0=Fraction(-1))
    j, k = plant.inertia_j, plant.stiffness_k
    for u in (Fraction(-1, 3), Fraction(0), Fraction(1, 2)):
        st = plant.step(u)
        assert j * st["w1"] * st["w1"] + k * st["q1"] * st["q1"] == (
            j * st["w0"] * st["w0"] + k * st["q0"] * st["q0"] + 2 * u * (st["q1"] - st["q0"])
        )


# ---------------------------------------------------------------------------
# Deep Tier (@pytest.mark.deep) — 3 full physical-assay & consolidation tests
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_active_physical_movement_assay_breaks_mirage_and_proves_conj_auto_95() -> None:
    ctrl = ActivePhysicalExperimentController(seed=20261110)
    theorems: list = []
    out = ctrl.execute_active_movement_assay(
        library=ConceptLibrary(),
        governor=FosterStineAlphaGovernor(),
        ledger=BiTemporalChronosLedger(),
        theorems=theorems,
        existing_operator_ids=tuple(f"MOP_{i:02d}" for i in range(1, 71)),
        epoch=1,
        generation=24,
    )
    assert out["ok"] is True
    assert out["biba_blocked_direct_core_write"] is True
    assert out["fisher_det_passive"] == 0.0
    assert out["fisher_logdet_gain_bits"] > 5.0
    assert out["spurious_noise_laws_admitted"] == 0
    assert out["noise_decoy_streams_abstained_count"] == 2
    assert out["all_taste_above_055"] is True
    assert out["min_taste_score"] >= 0.55
    assert out["watchdog_deadman_cutoff_verified"] is True
    assert out["plant_state"] == "QUIESCENT"
    assert abs(out["final_omega_rad_s"]) <= 0.05
    assert out["final_u_pwm"] == 0.0
    assert out["proof_certificates"]["CONJ-AUTO-95"]["status"] == "PROOF_CERTIFIED_UNIVERSAL"
    assert out["promoted_operators"][0].operator_id.startswith("MOP_71_")
    assert out["promoted_operators"][0].parent_operator_ids


@pytest.mark.deep
def test_wake_recall_exposes_conj_auto_89_plus_and_zero_leakage() -> None:
    sdir = REPO_ROOT / "docs/dreamland/sidecars"
    if not (sdir / "latest_capsule.json").is_file():
        pytest.skip("Sidecars not yet generated")
    cap = json.loads((sdir / "latest_capsule.json").read_text(encoding="utf-8"))
    svd = json.loads((sdir / "latest_svd_core.json").read_text(encoding="utf-8"))
    ov = json.loads((sdir / "live_overlay_state.json").read_text(encoding="utf-8"))
    proj = project_hippocampus_query_from_sidecars(
        "DRP-HIL rotary pendulum CONJ-AUTO-89 CONJ-AUTO-92 CONJ-AUTO-95",
        svd_core_doc=svd,
        capsule_doc=cap,
        live_overlay_doc=ov,
        now_utc="2026-12-26T20:00:00Z",
        top_k=5,
    )
    assert proj["core_subspace_leakage_l2"] < 1e-12
    idx_ids = {t["theorem_id"] for t in proj.get("exogenous_theorem_index", [])}
    assert {"CONJ-AUTO-89", "CONJ-AUTO-90", "CONJ-AUTO-91", "CONJ-AUTO-92", "CONJ-AUTO-93", "CONJ-AUTO-94"}.issubset(idx_ids)


@pytest.mark.deep
def test_isolated_embodied_hil_v111_consolidation_epoch(tmp_path: Path) -> None:
    src_docs = REPO_ROOT / "docs/dreamland"
    dst_docs = tmp_path / "dreamland"
    shutil.copytree(src_docs, dst_docs)
    sdir = dst_docs / "sidecars"
    from dreamland.autonomy import FreeRunningAutonomyHarness

    res = FreeRunningAutonomyHarness.run_embodied_hil_v111_epoch(
        journals_dir=dst_docs / "journals",
        sidecars_dir=sdir,
        scorecard_path=dst_docs / "AUTONOMY_SCORECARD.md",
        capsule_path=dst_docs / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=dst_docs / "HIPPOCAMPUS_WAKE_BRIEF.md",
        live_overlay_path=sdir / "live_overlay_state.json",
        repo_root=REPO_ROOT,
        simd_pytest_telemetry={
            "v40_reference_duration_s": 54.0,
            "v42_full_suite_duration_s": 13.49,
            "full_suite_duration_s": 13.49,
            "speedup_factor": 4.0,
            "passed": 293,
            "failed": 0,
            "overflow_fallback_verified": True,
            "parity_probes_checked": 2,
            "parity_mismatches": 0,
        },
        deep_tier_pytest_passed=23,
        deep_tier_duration_s=12.53,
    )
    assert res["ok"] is True
    assert res["journal_manifest"]["total_entries"] > 492
    assert res["acceptance_predicate_report"]["passed"] is True
    assert res["acceptance_predicate_report"]["checked_count"] == 10
    assert res["embodied_v111_telemetry"]["hw_log_pii_scrub_verified"] is True
    assert res["embodied_v111_telemetry"]["watchdog_deadman_cutoff_verified"] is True
    assert res["embodied_v111_telemetry"]["spurious_noise_laws_admitted"] == 0
    assert res["embodied_v111_telemetry"]["max_plan_id"] >= 65
    assert res["embodied_v111_telemetry"]["max_mop_id"] >= 71

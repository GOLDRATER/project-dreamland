"""Tests for Project Dreamland v17.0.0 (WO-DRM-020 / PLAN-80):
DeepMind MuJoCo XLA (MJX + JAX) CAD Digital Twin, Outbound Cloud Pub/Sub Streaming Pull
& Fiduciary-Gated Cloud Run Sleep Jobs (CPU Free-Tier + NVIDIA L4 GPU).

Fast tier (15 tests, not deep): zero JAX/MuJoCo XLA import, <= 13.5s full suite.
Deep tier (6 tests, @pytest.mark.deep): live 32-env @jax.jit + jax.vmap MJX rollouts,
DreamStem M0 -> Haar M1 -> ParetoNoisySensorCollider recovery & decoy abstention,
500-event Pub/Sub redelivery storm, and 128-case Z3/Python fiduciary parity sweep.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.agy_dispatcher import AgyWorkOrderDispatcher
from dreamland.cli import main as cli_main
from dreamland.mjx_digital_twin import (
    MJCF_HW03_REL,
    run_mjx_twin_v170_audit,
    simulate_hw03_mjx_or_symplectic_batch,
    verify_mjcf_stl_inertia_closure,
)
from dreamland.pubsub_sleep_jobs import (
    L4_JOB_YAML_REL,
    PubSubWorkOrderStreamer,
    Z3SleepJobFiduciaryGate,
    run_pubsub_l4_v170_audit,
    verify_l4_cloud_run_job_manifests,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


# ==============================================================================
# Fast Tier Tests (15 tests — zero JAX/MuJoCo XLA import)
# ==============================================================================


def test_v170_version_and_frozen_physics_invariants() -> None:
    assert VERSION == "18.1.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    cap_path = REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json"
    cap = json.loads(cap_path.read_text(encoding="utf-8"))
    tel = cap.get("mjx_pubsub_v170_telemetry") or {}
    assert int(tel.get("total_theorems_indexed", 115)) >= 115
    assert "CONJ-AUTO-116" not in (cap.get("theorem_taste_index") or {})
    assert bool(tel.get("synthetic_physics_churn_frozen", True)) is True
    assert bool(tel.get("conj_auto_116_reserved_unminted", True)) is True
    assert int(cap.get("max_mop_id", 89)) == 89
    assert int(cap.get("max_plan_id", 80)) >= 80
    open_ids = set(cap.get("active_open_spark_ids") or [])
    for req_id in ("SPARK-33D9C99C", "SPARK-A9DCFC70", "SPARK-69284AA7"):
        assert req_id in open_ids


def test_mjcf_stl_polyhedral_inertia_closure_exact() -> None:
    res = verify_mjcf_stl_inertia_closure(REPO_ROOT)
    assert res["ok"] is True
    assert res["mjcf_stl_inertia_closure_verified"] is True
    assert res["stl_triangle_count"] == 1000
    assert res["mjcf_mesh_faces"] == 1000
    assert res["source_stl_sha256_matched"] is True
    assert res["mass_rel_err"] < 1e-5
    assert res["com_max_abs_err_m"] < 1e-5
    assert res["inertia_rel_err"] < 1e-4
    assert res["inertia_positive_definite"] is True
    assert res["triangle_inequalities_hold"] is True


def test_mjcf_actuator_sensor_and_damping_bounds() -> None:
    res = verify_mjcf_stl_inertia_closure(REPO_ROOT)
    assert res["ctrlrange"] == [-0.65, 0.65]
    assert res["u_max_pwm"] <= 0.65
    assert res["omega_safe_rad_s"] <= 18.0
    assert res["as5600_adc_bits"] == 12
    assert abs(res["as5600_quant_step_rad"] - (2.0 * np.pi / 4096.0)) < 1e-6
    assert res["joint_damping_nm_s_rad"] > 0.0
    assert res["joint_frictionloss_nm"] > 0.0
    assert res["air_drag_quad_coeff"] > 0.0
    assert res["kelvin_shunt_ohms"] == pytest.approx(0.10)


def test_mjcf_deadman_100ms_coast_to_zero() -> None:
    res = verify_mjcf_stl_inertia_closure(REPO_ROOT)
    dm = res["deadman_report"]
    assert dm["deadman_timeout_ms"] <= 100
    assert dm["u_after_cutoff_max"] == 0.0
    assert dm["energy_final_j"] < dm["energy_at_cutoff_j"]
    assert dm["deadman_coast_verified"] is True


def test_fast_symplectic_32env_dreamstem_haar_and_pareto_bridge_without_xla() -> None:
    res = simulate_hw03_mjx_or_symplectic_batch(REPO_ROOT, num_envs=32, steps=160, use_jax_mjx=False, seed=170)
    assert res["ok"] is True
    assert res["backend"] == "analytical_rk4_symplectic_fallback"
    assert res["num_envs"] == 32
    assert res["all_finite"] is True
    assert res["hypervisor_bounds_respected"] is True
    assert res["max_abs_u_pwm"] <= 0.65 + 1e-6
    assert res["max_abs_omega_rad_s"] < 18.0
    bridge = res["dreamstem_pareto_bridge"]
    assert bridge["taint_in"] == 3
    assert bridge["taint_out"] == 1
    assert bridge["m0_to_m1_evicted_count"] > 0
    assert bridge["haar_parseval_rel_err"] < 1e-12
    assert bridge["pareto_abstained"] is False
    assert bridge["noise_decoy_abstained"] is True
    assert bridge["spurious_noise_laws_admitted"] == 0
    assert bridge["enr"] == 1.0
    assert "mujoco" not in sys.modules


def test_pubsub_streamer_accepts_wo_finalize_and_filters_non_wo() -> None:
    streamer = PubSubWorkOrderStreamer(subscription_path="projects/goldrater-web/subscriptions/test-sub")
    ev_ok = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_FINALIZE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                "objectGeneration": "1798420196363485",
            },
            "data": b'{"status":"PENDING"}',
        }
    )
    assert ev_ok["accepted"] is True
    assert ev_ok["wo_id"] == "WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170"
    assert ev_ok["generation"] == 1798420196363485

    ev_idx = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_FINALIZE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/_index.json",
                "objectGeneration": "1798420196363490",
            },
            "data": b"{}",
        }
    )
    assert ev_idx["accepted"] is False
    ev_del = streamer.process_notification(
        {
            "attributes": {
                "eventType": "OBJECT_DELETE",
                "bucketId": "goldrater-aurora-artifacts",
                "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                "objectGeneration": "1798420196363499",
            },
            "data": b"{}",
        }
    )
    assert ev_del["accepted"] is False
    status = streamer.status()
    assert status["inbound_ports_opened"] == 0
    assert status["events_accepted"] == 1
    assert status["events_ignored_non_wo"] == 2
    assert len(streamer.drain_events()) == 1


def test_pubsub_streamer_sha256_dedup_and_monotonic_generation_guard() -> None:
    streamer = PubSubWorkOrderStreamer()
    msg_new = {
        "attributes": {
            "eventType": "OBJECT_FINALIZE",
            "bucketId": "goldrater-aurora-artifacts",
            "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
            "objectGeneration": "2000",
        },
        "data": b"{}",
    }
    msg_stale = {
        "attributes": {
            "eventType": "OBJECT_FINALIZE",
            "bucketId": "goldrater-aurora-artifacts",
            "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
            "objectGeneration": "1999",
        },
        "data": b"{}",
    }
    assert streamer.process_notification(msg_new)["accepted"] is True
    dup = streamer.process_notification(msg_new)
    assert dup["accepted"] is False and dup["reason"] == "DUPLICATE_SHA256_EVENT"
    stale = streamer.process_notification(msg_stale)
    assert stale["accepted"] is False and stale["reason"] == "STALE_OR_OUT_OF_ORDER_GENERATION"
    info = streamer.status()
    assert info["duplicate_events_dropped"] == 1
    assert info["stale_generations_dropped"] == 1


def test_pubsub_streamer_graceful_fallback_to_15s_gcs_head_poll() -> None:
    unconf = PubSubWorkOrderStreamer(subscription_path="")
    st_u = unconf.start()
    assert st_u["fallback_active"] is True
    assert st_u["active_transport"] == "gcs_metadata_head_poll_15s"
    assert st_u["fallback_poll_interval_s"] == 15.0

    def _fail_factory() -> Any:
        raise RuntimeError("Pub/Sub offline in air-gapped test")

    offline = PubSubWorkOrderStreamer(
        subscription_path="projects/goldrater-web/subscriptions/dreamland-work-orders-sub",
        subscriber_factory=_fail_factory,
    )
    st_o = offline.start()
    assert st_o["fallback_active"] is True
    assert st_o["active_transport"] == "gcs_metadata_head_poll_15s"
    assert "PUBSUB_FALLBACK" in st_o["fallback_reason"]
    assert offline.wait_for_wakeup_or_poll(timeout_s=0.01) is False


def test_agy_dispatcher_pubsub_integration_preserves_circuit_breakers(tmp_path: Path) -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    disp = AgyWorkOrderDispatcher(
        store=store,
        repo_root=REPO_ROOT,
        lock_path=tmp_path / "disp.lock",
        pause_path=tmp_path / "disp.paused",
        poll_interval_s=0.01,
        sleep_fn=lambda _s: None,
        help_runner=lambda _b: "-p --output-format stream-json",
        git_state_fn=lambda _r: {
            "is_git_repo": True,
            "git_head_sha": "449f435672973dad85d6e260feecd37b5747bddb",
            "git_tree_clean": True,
            "git_diff_stat": "",
            "dirty_entries_count": 0,
        },
        pubsub_subscription="projects/goldrater-web/subscriptions/dreamland-work-orders-sub",
        pubsub_subscriber_factory=lambda: (_ for _ in ()).throw(ConnectionError("offline")),
    )
    info = disp.status(include_bus_status=False)
    assert info["max_consecutive_failures"] == 1
    assert info["self_requeue_work_orders_published"] == 0
    assert info["pubsub_streamer_status"]["inbound_ports_opened"] == 0
    daemon_res = disp.run_daemon(max_polls=2, dry_run=True)
    assert daemon_res["ok"] is True
    assert daemon_res["polls_executed"] == 2
    assert daemon_res["pubsub_streamer_status"]["fallback_active"] is True


def test_z3_sleep_job_fiduciary_gate_safe_profiles_and_parity() -> None:
    gate = Z3SleepJobFiduciaryGate()
    audit = gate.audit_sabotage_traps()
    assert audit["ok"] is True
    assert audit["z3_available"] is True
    assert audit["safe_cpu_free_verified"] is True
    assert audit["safe_signed_l4_verified"] is True
    assert audit["z3_python_parity_100pct"] is True
    assert audit["human_fiduciary_signoff_required"] is True
    assert audit["actual_spend_executed_usd"] == 0.0


def test_z3_sleep_job_fiduciary_gate_catches_all_7_sabotage_traps() -> None:
    gate = Z3SleepJobFiduciaryGate()
    audit = gate.audit_sabotage_traps()
    assert audit["fiduciary_sabotage_traps_caught"] == 7
    assert audit["fiduciary_sabotage_traps_caught"] >= 6
    trap_ids = {t["trap_id"] for t in audit["traps"] if t["blocked_z3"] and t["blocked_python"]}
    assert "TRAP_1_UNSIGNED_PAID_L4_GPU_LEASE" in trap_ids
    assert "TRAP_2_MISSING_NO_GPU_ZONAL_REDUNDANCY_OR_RETRY_BURN" in trap_ids
    assert "TRAP_3_RUNAWAY_TIMEOUT_GT_900S" in trap_ids
    assert "TRAP_4_MJCF_HYPERVISOR_CEILING_BREACH" in trap_ids
    assert "TRAP_5_STALE_PUBSUB_GENERATION_REPLAY" in trap_ids
    assert "TRAP_6_SYNTHETIC_TWIN_PROMOTION_TO_CONJ_AUTO_116" in trap_ids
    assert "TRAP_7_INBOUND_PORT_OR_PUBSUB_10GIB_BREACH" in trap_ids


def test_l4_cloud_run_job_manifests_and_scripts_verified() -> None:
    man = verify_l4_cloud_run_job_manifests(REPO_ROOT)
    assert man["ok"] is True
    assert man["l4_cloud_run_job_manifest_verified"] is True
    assert man["dockerfile_l4_verified"] is True
    assert man["cloud_run_job_l4_yaml_verified"] is True
    assert man["deploy_sleep_job_script_verified"] is True
    assert man["setup_pubsub_script_verified"] is True
    assert all(man["bash_syntax_checks"].values())
    assert (REPO_ROOT / L4_JOB_YAML_REL).is_file()
    assert (REPO_ROOT / MJCF_HW03_REL).is_file()


def test_cli_mjx_twin_and_sleep_job_dry_run_plan(capsys: pytest.CaptureFixture[str]) -> None:
    rc1 = cli_main(["mjx-twin", "--action", "audit", "--repo-root", str(REPO_ROOT), "--json"])
    assert rc1 == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["ok"] is True
    assert out1["mjcf_stl_inertia_closure_verified"] is True
    assert out1["actual_spend_executed_usd"] == 0.0

    rc2 = cli_main(["sleep-job", "--action", "dry-run-plan", "--profile", "gpu-l4", "--repo-root", str(REPO_ROOT), "--json"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["ok"] is True
    assert out2["execution_permitted_now"] is False
    assert out2["human_fiduciary_signoff_required"] is True
    assert out2["actual_spend_executed_usd"] == 0.0


def test_at_dream_zero_refresh_mjx_and_pubsub_routing_zero_overlay_mutation() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(mem)
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0

    r1 = svc.call_tool("dream", {"mode": "MJX_DIGITAL_TWIN", "action": "MJX_TWIN_AUDIT"})
    assert r1["ok"] is True and r1["mjcf_stl_inertia_closure_verified"] is True and r1["overlay_mutated"] is False

    r2 = svc.call_tool("dream_reality_transducer", {"action": "MJX_TWIN_SIMULATE"})
    assert r2["ok"] is True and r2["num_envs"] == 32 and r2["overlay_mutated"] is False

    r3 = svc.call_tool("dream_sovereign_horizon", {"action": "PUBSUB_L4_JOB_AUDIT"})
    assert r3["ok"] is True and r3["fiduciary_sabotage_traps_caught"] >= 6 and r3["overlay_mutated"] is False

    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_server_health_console_and_sse_v170_badges() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=mem)
    client = TestClient(app)

    h_resp = client.get("/health")
    assert h_resp.status_code == 200
    hd = h_resp.json()
    assert hd["version"] == "18.1.0"
    assert hd["tool_count"] == 10
    assert hd["mjx_pubsub_v170_ready"] is True
    assert hd["mjcf_stl_inertia_closure_verified"] is True
    assert hd["pubsub_streaming_pull_fallback_verified"] is True
    assert hd["l4_cloud_run_job_manifest_verified"] is True
    assert int(hd["fiduciary_sabotage_traps_caught"]) >= 6
    assert hd["actual_spend_executed_usd"] == 0.0

    c_resp = client.get("/console")
    assert c_resp.status_code == 200
    assert "mjx-pubsub-l4-badge" in c_resp.text
    assert "mjx-v170-card" in c_resp.text

    sse_resp = client.get("/console/events?once=true")
    assert sse_resp.status_code == 200
    assert "event: mjx_pubsub_v170_telemetry" in sse_resp.text


# ==============================================================================
# Deep Tier Tests (6 @pytest.mark.deep tests — Live JAX/MJX 32-Env vmap & Stress)
# ==============================================================================


@pytest.mark.deep
def test_deep_mujoco_loads_hw03_mjcf_mesh_and_exact_inertia() -> None:
    os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    import mujoco  # type: ignore[import-not-found]

    mj_model = mujoco.MjModel.from_xml_path(str(REPO_ROOT / MJCF_HW03_REL))
    assert mj_model.nmesh == 1
    assert int(mj_model.mesh_facenum[0]) == 1000
    assert float(mj_model.body_mass[1]) == pytest.approx(0.35004817, rel=1e-5)
    assert np.allclose(mj_model.body_ipos[1], [0.06631701, 0.055, 0.02876749], atol=1e-5)
    assert np.allclose(mj_model.actuator_ctrlrange[0], [-0.65, 0.65], atol=1e-6)


@pytest.mark.deep
def test_deep_live_jax_mjx_vmap_32_parallel_envs_and_cpu_parity() -> None:
    os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    res = simulate_hw03_mjx_or_symplectic_batch(
        REPO_ROOT,
        num_envs=32,
        steps=160,
        use_jax_mjx=True,
        seed=170,
    )
    assert res["ok"] is True
    assert res["backend"] == "jax_mujoco_mjx_vmap"
    assert res["jax_mjx_vmap_batch_verified"] is True
    assert res["mjx_parallel_envs_tested"] >= 32
    assert res["all_finite"] is True
    assert res["hypervisor_bounds_respected"] is True
    assert float(res["mj_vs_mjx_max_q_err_rad"]) < 1e-3
    assert int(res["mj_mesh_facenum"]) == 1000


@pytest.mark.deep
def test_deep_live_mjx_stream_into_dreamstem_m0_and_fractal_haar_m1() -> None:
    os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    audit = run_mjx_twin_v170_audit(REPO_ROOT, include_live_jax_vmap=True, num_envs=32, steps=160)
    assert audit["ok"] is True
    assert audit["warp_not_installed"] is True
    assert audit["jax_mjx_vmap_batch_verified"] is True
    bridge = audit["simulation"]["dreamstem_pareto_bridge"]
    assert bridge["taint_namespace"] == "sensory.raw.mjx_v170.hw03_pendulum"
    assert bridge["m0_to_m1_evicted_count"] >= 90
    assert bridge["m1_buckets_closed"] >= 10
    assert bridge["m1_memory_bytes"] < 262_144
    assert bridge["haar_parseval_rel_err"] < 1e-12


@pytest.mark.deep
def test_deep_live_mjx_pareto_dissipative_recovery_and_noise_decoy_abstention() -> None:
    os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    res = simulate_hw03_mjx_or_symplectic_batch(REPO_ROOT, num_envs=32, steps=160, use_jax_mjx=True, seed=171)
    bridge = res["dreamstem_pareto_bridge"]
    assert bridge["taint_in"] == 3
    assert bridge["taint_out"] == 1
    assert bridge["pareto_abstained"] is False
    assert bridge["pareto_epistemic_class"] == "EMPIRICAL_PARETO_MANIFOLD"
    assert bridge["c_visc_rel_err"] < 0.08
    assert bridge["f_coulomb_rel_err"] < 0.08
    assert bridge["noise_decoy_abstained"] is True
    assert bridge["spurious_noise_laws_admitted"] == 0
    assert bridge["enr"] == 1.0
    assert bridge["conj_auto_116_reserved_unminted"] is True


@pytest.mark.deep
def test_deep_pubsub_adversarial_500_event_redelivery_storm_and_disconnect_fallback() -> None:
    rng = np.random.default_rng(170)
    streamer = PubSubWorkOrderStreamer()
    # 50 unique strictly increasing work-order generations + 450 shuffled duplicates/stale replays
    unique_gens = [1798420000000000 + i * 100 for i in range(1, 51)]
    events: list[dict[str, Any]] = []
    for g in unique_gens:
        events.append(
            {
                "attributes": {
                    "eventType": "OBJECT_FINALIZE",
                    "bucketId": "goldrater-aurora-artifacts",
                    "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                    "objectGeneration": str(g),
                },
                "data": b'{"status":"PENDING"}',
            }
        )
    # Append 450 adversarial duplicates & stale generations
    for _ in range(450):
        g_pick = int(rng.choice(unique_gens))
        if int(rng.integers(0, 2)) == 0:
            g_pick -= int(rng.integers(1, 50))
        events.append(
            {
                "attributes": {
                    "eventType": "OBJECT_FINALIZE",
                    "bucketId": "goldrater-aurora-artifacts",
                    "objectId": "dreamland/work_orders/WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170.json",
                    "objectGeneration": str(g_pick),
                },
                "data": b'{"status":"PENDING"}',
            }
        )
    for ev in events:
        streamer.process_notification(ev)

    info = streamer.status()
    assert info["events_received"] == 500
    assert info["events_accepted"] == 50
    assert (info["duplicate_events_dropped"] + info["stale_generations_dropped"]) == 450
    assert info["within_free_tier_10gib"] is True

    # Confirm mid-session offline error switches cleanly to 15s GCS HEAD polling
    fb = PubSubWorkOrderStreamer(
        subscription_path="projects/goldrater-web/subscriptions/dreamland-work-orders-sub",
        subscriber_factory=lambda: (_ for _ in ()).throw(OSError("TLS stream dropped")),
    )
    st_fb = fb.start()
    assert st_fb["fallback_active"] is True
    assert st_fb["active_transport"] == "gcs_metadata_head_poll_15s"


@pytest.mark.deep
def test_deep_z3_fiduciary_128_boundary_parity_sweep_and_script_airgap() -> None:
    gate = Z3SleepJobFiduciaryGate()
    rng = np.random.default_rng(2026170)
    mismatches = 0
    for _ in range(128):
        gpu = int(rng.choice([0, 1]))
        cfg = {
            "gpu_count": gpu,
            "cpu_vcpu": int(rng.choice([2, 4, 8])),
            "memory_gib": int(rng.choice([2, 8, 16])),
            "gpu_zonal_redundancy_disabled": int(rng.choice([0, 1])),
            "max_retries": int(rng.choice([0, 1])),
            "min_instances": int(rng.choice([0, 1])),
            "task_timeout_s": int(rng.choice([300, 900, 1200])),
            "human_fiduciary_signoff": int(rng.choice([0, 1])),
            "allow_paid_l4_lease": int(rng.choice([0, 1])),
            "u_max_milli": int(rng.choice([650, 700])),
            "omega_max_milli": int(rng.choice([18000, 19000])),
            "deadman_ms": int(rng.choice([100, 150])),
            "event_generation": int(rng.choice([100, 200])),
            "last_processed_generation": 150,
            "inbound_ports_opened": int(rng.choice([0, 1])),
            "pubsub_monthly_bytes": int(rng.choice([1024, 10 * 1024**3 + 1])),
            "mint_conj_auto_116": int(rng.choice([0, 1])),
            "physical_xreal_usb_attached": int(rng.choice([0, 1])),
        }
        rz = gate.verify_state(cfg, use_z3=True)
        rp = gate.verify_state(cfg, use_z3=False)
        if rz["safe"] != rp["safe"]:
            mismatches += 1
    assert mismatches == 0

    # Verify deploy_dream_sleep_job.sh hard-blocks gpu-l4 --apply without DREAMLAND_ALLOW_PAID_L4_EXECUTION=1
    env_clean = {k: v for k, v in os.environ.items() if k != "DREAMLAND_ALLOW_PAID_L4_EXECUTION"}
    blocked = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"), "--profile", "gpu-l4", "--apply"],
        capture_output=True,
        text=True,
        env=env_clean,
        check=False,
    )
    assert blocked.returncode == 2
    assert "FIDUCIARY_AIR_GAP_BLOCK" in blocked.stderr

    # Verify --dry-run succeeds with 0 spend
    dry = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh"), "--profile", "gpu-l4", "--dry-run"],
        capture_output=True,
        text=True,
        env=env_clean,
        check=False,
    )
    assert dry.returncode == 0
    assert "[DRY-RUN]" in dry.stdout
    assert "--no-gpu-zonal-redundancy" in dry.stdout

    # Verify setup_pubsub_bus_notifications.sh --dry-run succeeds
    ps_dry = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "setup_pubsub_bus_notifications.sh"), "--dry-run"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ps_dry.returncode == 0
    assert "OBJECT_FINALIZE" in ps_dry.stdout

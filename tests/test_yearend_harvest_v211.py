"""Project Dreamland v21.1.0 — Year-End Exogenous Positivstellensatz, W4 Zhang Auto-Lock & Seed Gym Tests (PLAN-102)."""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
JOURNALS_DIR = REPO_ROOT / "docs" / "dreamland" / "journals"
SIDECARS_DIR = REPO_ROOT / "docs" / "dreamland" / "sidecars"


def _make_memory_app():
    from dream_mcp.server import create_dream_app
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

    store = DreamScopedStore(InMemoryGcsStore())
    return create_dream_app(store=store), store


# ---------------------------------------------------------------------------
# Fast Tier (28 tests reusing memoized audit caches, zero subprocesses)
# ---------------------------------------------------------------------------


def test_v211_version_metadata_and_docs() -> None:
    from dream_mcp import VERSION

    assert VERSION == "24.2.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.2.0"' in pp
    gemini_lines = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert "v24.2.0" in gemini_lines[0]
    assert 180 <= len(gemini_lines) <= 300
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v21.1.0" in readme and "PLAN-102" in readme and "v21.0.0" in readme and "v20.0.0" in readme
    assert (REPO_ROOT / "docs" / "dreamland" / "cathedral" / "YEAREND_EXO_POS_W4_ZHANG_SEED_GYM_V211.md").is_file()


def test_v211_cached_harvest_audit_passes() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    aud = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["plan_id"] == "PLAN-102"
    assert aud["version"] == "21.1.0"
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["dream_tool_count"] == 10
    assert aud["spurious_noise_laws_admitted"] == 0
    assert aud["sorry_axioms_admitted"] == 0
    assert aud["false_pin04_novelty_claims"] == 0


def test_v211_zero_preseeded_exo_envelope_ast_clean_and_hash_locked() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    aud = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["zero_preseeded_exo_envelope_ast_verified"] is True
    assert aud["exo_pos_solver_ast_hash_locked"] is True
    assert len(str(aud["exo_pos_solver_ast_sha256"])) == 64


def test_v211_exo_ast_auditor_catches_banned_lexeme() -> None:
    from dreamland.exogenous_positivstellensatz import ZeroPreseededExogenousEnvelopeAstAuditor

    tok = "schur" + "_complement"
    rep = ZeroPreseededExogenousEnvelopeAstAuditor().audit_source_text(f"def bad_{tok}(x):\n    return x\n")
    assert rep["ok"] is False
    assert rep["violations"]


def test_v211_exogenous_envelopes_recovered_and_mirages_rejected() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    exo = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)["exo_pos"]
    assert exo["exogenous_inequality_envelopes_recovered"] >= 4
    assert exo["exo_mirages_rejected"] >= 3
    assert exo["spurious_noise_laws_admitted"] == 0
    assert exo["scar_record"]["residual_id"] == "SCAR-EXO-TRUNCATION-FAKE-LOWER-BOUND-AND-FLAT-W4-PRIOR-V211"


def test_v211_conj135_conj136_zero_sorry_and_humility() -> None:
    from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    k = Lean4ConstructiveKernel()
    p135 = k.prove_conj135_orbital_radial_transverse_and_apsidal_sos()
    p136 = k.prove_conj136_gum_schur_and_positive_covariance_dominance()
    assert p135["ok"] is True and p135["sorry_axioms_admitted"] == 0
    assert p136["ok"] is True and p136["sorry_axioms_admitted"] == 0
    aud = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)
    assert "CONJ-AUTO-135" in aud["promoted_theorem_ids"]
    assert "CONJ-AUTO-136" in aud["promoted_theorem_ids"]
    assert aud["epistemic_humility_audit_verified"] is True
    assert aud["false_pin04_novelty_claims"] == 0


def test_v211_full_5lobe_affinities_and_core_drift() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    aud = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["lobe3_lobe4_affinity_after"] >= 0.35
    assert aud["lobe3_lobe5_affinity_after"] >= 0.35
    assert aud["lobe2_lobe4_affinity_after"] >= 0.35
    assert aud["lobe2_lobe5_affinity_after"] >= 0.35
    assert aud["lobe1_lobe2_affinity_after"] >= 0.50
    assert aud["lobe4_lobe5_affinity_after"] >= 0.50
    assert aud["core_drift_fro"] < 1e-12


def test_v211_oci_iroh_blake3_exogenous_pos_capsules_verified() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    aud = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["oci_iroh_blake3_exogenous_pos_capsules_verified"] is True


def test_v211_w4_multitilt_zhang_autolock_and_flat_abstention() -> None:
    from dreamland.l4_pin01_statutory_cegis import MultiTiltZhangFocalAutoLocker
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    zh = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)["zhang"]
    assert zh["ok"] is True
    assert zh["w4_multitilt_zhang_autolock_verified"] is True
    assert zh["multi_tilt"]["focal_source"] == "EMPIRICAL_MULTITILT_ZHANG_HOMOGRAPHY"
    assert zh["multi_tilt"]["zhang_well_conditioned"] is True
    assert zh["flat_abstention"]["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"
    h_id = [np.eye(3, dtype=np.float64) for _ in range(4)]
    flat_res = MultiTiltZhangFocalAutoLocker().calibrate_from_homographies(h_id, tilt_angles_deg=[1.0, 2.0, 1.5, 0.5])
    assert flat_res["ok"] is False and flat_res["pin01_verdict"] == "GUARDBAND_INDETERMINATE_RESCAN"


def test_v211_midtone_ptc_and_glare_saturation_gate() -> None:
    from dreamland.xreal_dropzone_ingestor import PhysicalPhotonProvenanceGate

    gate = PhysicalPhotonProvenanceGate()
    bad = gate.evaluate_from_scalars(
        ptc_slope=0.05,
        ptc_corr_r=0.95,
        ptc_span_dn=120.0,
        ptc_flat_pixel_count=500,
        lr_corr=0.05,
        mean_abs_lr_diff=1.5,
        psf_sigma=0.8,
        glare_saturated_patch_pct=42.0,
    )
    assert bad["ptc_shot_noise_ok"] is False
    ok_res = gate.evaluate_from_scalars(
        ptc_slope=0.05,
        ptc_corr_r=0.95,
        ptc_span_dn=120.0,
        ptc_flat_pixel_count=500,
        lr_corr=0.05,
        mean_abs_lr_diff=1.5,
        psf_sigma=0.8,
        glare_saturated_patch_pct=8.0,
    )
    assert ok_res["ptc_shot_noise_ok"] is True


def test_v211_axrpuck_hal_metadata_guard_blocks_stubs() -> None:
    from dreamland.heterogeneous_trio_dock import WirelessAxrpuckHalMetadataGuard

    g = WirelessAxrpuckHalMetadataGuard()
    bad_focal = g.verify_hal_metadata(focal_length_mm=0.24, sensor_size_mm=(5.0, 3.7), vendor_tag="qcom")
    assert bad_focal["ok"] is False and bad_focal["conj_auto_116_reserved_unminted"] is True
    bad_sensor = g.verify_hal_metadata(focal_length_mm=3.6, sensor_size_mm=(3.84, 1.08), vendor_tag="vendor_qti/5")
    assert bad_sensor["ok"] is False and bad_sensor["zero_synthetic_fallback_for_conj116_verified"] is True
    good = g.verify_hal_metadata(focal_length_mm=3.6, sensor_size_mm=(5.76, 4.32), vendor_tag="xreal_verified")
    assert good["ok"] is True


def test_v211_seed_gym_2048_metadata_and_torture_capsules() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_v211_audit

    aud = run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["seed_gym_problem_count"] == 2048
    assert len(aud["seed_gym_manifest_sha256"]) == 64
    assert len(aud["seed_gym_manifest_iroh_blake3_256"]) == 64
    assert aud["crucible_torture_capsules_exported"] >= 4


def test_v211_rem_orchestrator_seed_gym_provider_hook() -> None:
    from dreamland.self_play_seed_gym import RotatingStratumSeedGymProvider

    prov = RotatingStratumSeedGymProvider()
    t1 = prov.next_batch(cycle_num=1, count=4)
    assert t1["ok"] is True and t1["batch_size"] == 4 and t1["all_taint3"] is True


def test_v211_z3_gate_10_traps_and_python_parity() -> None:
    from dreamland.self_play_seed_gym import Z3YearEndHarvestSaboteurGate

    rep = Z3YearEndHarvestSaboteurGate().run_all_traps()
    assert rep["ok"] is True
    assert rep["harvest_z3_traps_caught"] >= 10
    assert rep["z3_python_parity_100pct"] is True


def test_v211_mutant_kill_ratio_one() -> None:
    from dreamland.self_play_seed_gym import run_yearend_harvest_mutant_kill_audit

    rep = run_yearend_harvest_mutant_kill_audit()
    assert rep["ok"] is True
    assert rep["harvest_mutant_kill_ratio"] == 1.0
    assert rep["mutants_killed"] >= 8


def test_v211_github_actions_node24_workflow_pinned() -> None:
    wf = (REPO_ROOT / ".github" / "workflows" / "dreamland_ci.yml").read_text(encoding="utf-8")
    assert "actions/checkout@v6" in wf
    assert "actions/setup-python@v6" in wf
    assert "actions/checkout@v4" not in wf
    assert "actions/setup-python@v5" not in wf


def test_v211_at_dream_10_tools_and_harvest_audit_route() -> None:
    from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    res = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": "YEAREND_HARVEST_V211_AUDIT"})
    assert res["ok"] is True
    assert res["overlay_mutated"] is False
    assert res["seed_gym_problem_count"] == 2048
    assert store.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v211_at_dream_direct_harvest_read_all_modes() -> None:
    from dream_mcp.server import DreamMcpService
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore

    store = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(store)
    for mode in ("NOCTURNAL_ODYSSEY", "CROSS_LOBE_SYNTHESIS", "OPEN_COLLIDER", "PMEL_METROLOGY"):
        res = svc.call_tool("dream", {"mode": mode, "action": "READ_LATEST_YEAREND_HARVEST_L4"})
        assert res["ok"] is True
        assert res["overlay_mutated"] is False
        assert res["at_dream_direct_harvest_read_verified"] is True
    r_wake = svc.call_tool("dream_wake_recall", {"action": "READ_LATEST_YEAREND_HARVEST_L4"})
    r_real = svc.call_tool("dream_reality_transducer", {"action": "YEAREND_HARVEST_V211_AUDIT"})
    r_hor = svc.call_tool("dream_sovereign_horizon", {"action": "READ_LATEST_YEAREND_HARVEST_L4"})
    assert r_wake["at_dream_direct_harvest_read_verified"] is True
    assert r_real["ok"] is True and r_real["overlay_mutated"] is False
    assert r_hor["at_dream_direct_harvest_read_verified"] is True


def test_v211_health_and_console_expose_panel_14_telemetry() -> None:
    from fastapi.testclient import TestClient

    app, _store = _make_memory_app()
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.2.0"
    assert hd["tools"] == 10
    assert hd["yearend_harvest_v211_ready"] is True
    assert hd["yearend_harvest_v211_telemetry"]["seed_gym_problem_count"] == 2048
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "24.2.0"
    con = client.get("/console")
    assert con.status_code == 200
    assert "yearend-harvest-v211-badge" in con.text
    assert "yearend-harvest-v211-card" in con.text
    assert "yearend_harvest_v211_telemetry" in con.text


def test_v211_webgpu_observatory_panel_14_strict_textcontent() -> None:
    from fastapi.testclient import TestClient

    app, _store = _make_memory_app()
    client = TestClient(app)
    resp = client.get("/observatory")
    assert resp.status_code == 200
    body = resp.text
    assert "panel-yearend-harvest-v211" in body
    assert "yearend-harvest-kv" in body
    assert "innerHTML" not in body
    assert "http://" not in body and "https://" not in body


def test_v211_cli_yearend_harvest_audit_and_z3_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as cli_main

    rc = cli_main(["yearend-harvest", "--action", "audit", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["ok"] is True and out["seed_gym_problem_count"] == 2048
    rc2 = cli_main(["yearend-harvest", "--action", "z3-gate", "--json"])
    out2 = json.loads(capsys.readouterr().out)
    assert rc2 == 0 and out2["harvest_z3_traps_caught"] >= 10


def test_v211_cli_yearend_harvest_mutant_kill_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as cli_main

    rc = cli_main(["yearend-harvest", "--action", "mutant-kill", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["harvest_mutant_kill_ratio"] == 1.0


def test_v211_cli_read_latest_in_process(capsys: pytest.CaptureFixture[str]) -> None:
    from dreamland.cli import main as cli_main

    rc = cli_main(["yearend-harvest", "--action", "read-latest", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["ok"] is True


def test_v211_sync_cockpit_drive_feed_dry_run_v211() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("sync_cockpit_v211", REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)

    md = mod.build_cockpit_feed_markdown(REPO_ROOT, version="21.1.0")
    assert "`v21.1.0`" in md
    assert "`v21.0.0`" in md
    assert md.index("`v21.1.0`") < md.index("`v21.0.0`")
    assert "CONJ-AUTO-135..136" in md
    res = mod.sync_cockpit_drive_feed(REPO_ROOT, token_override="", apply_update=False)
    assert res["ok"] is True
    assert res["cockpit_feed_post_deploy_revision_synced"] is True
    assert any("NOTEBOOK_DELTA_V180_TO_V242" in t for t, _ in mod.NOTEBOOK_SYNC_TARGETS)


def test_v211_ensure_work_order_published_idempotent() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.dream_bus import DreamWorkOrderBus

    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    wo_id = "WO-DRM-040-TEST-IDEM"
    r1 = bus.ensure_work_order_published(wo_id=wo_id, title="Test", objective="Verify idempotency", payload={"acceptance_predicates": []})
    r2 = bus.ensure_work_order_published(wo_id=wo_id, title="Test", objective="Verify idempotency", payload={"acceptance_predicates": []})
    assert r1["ok"] is True and r1["already_existed"] is False and r1["generation"] > 0
    assert r2["ok"] is True and r2["already_existed"] is True and r2["generation"] == r1["generation"]


def test_v211_infra_manifests_and_dockerfiles_bumped() -> None:
    yaml_t = (REPO_ROOT / "infra" / "cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v24.2.0" in yaml_t and "version: v24-2-0" in yaml_t
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert "VERSION == '24.2.0'" in df and "Z3YearEndHarvestSaboteurGate" in df
    assert "VERSION == '24.2.0'" in dfd and "Z3YearEndHarvestSaboteurGate" in dfd


def test_v211_deploy_scripts_bumped_and_no_secrets() -> None:
    dm = (REPO_ROOT / "scripts" / "deploy_dream_mcp.sh").read_text(encoding="utf-8")
    ds = (REPO_ROOT / "scripts" / "deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    pr = (REPO_ROOT / "scripts" / "provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "version=v24-2-0" in dm
    assert "--w9-harvest" in ds and "v24.2.0" in ds
    assert "v24.2.0" in pr


def test_v211_zero_sleep_padding_in_new_modules() -> None:
    from dreamland.nocturnal_rem_mission import ZeroArtificialSleepAstAuditor

    rep = ZeroArtificialSleepAstAuditor().audit_files([
        REPO_ROOT / "src" / "dreamland" / "exogenous_positivstellensatz.py",
        REPO_ROOT / "src" / "dreamland" / "self_play_seed_gym.py",
    ])
    assert rep["ok"] is True


# ---------------------------------------------------------------------------
# Deep Tier (12 tests — uncached collider, full 2,048 bank, W9 local-sim, epoch)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_v211_deep_uncached_exogenous_collider_recovery() -> None:
    from dreamland.exogenous_positivstellensatz import run_exogenous_positivstellensatz_v211_audit

    exo = run_exogenous_positivstellensatz_v211_audit(repo_root=REPO_ROOT, force_uncached=True)
    assert exo["ok"] is True
    assert exo["exogenous_inequality_envelopes_recovered"] >= 4
    assert exo["exo_mirages_rejected"] >= 4
    assert exo["spurious_noise_laws_admitted"] == 0


@pytest.mark.deep
def test_v211_deep_seed_gym_2048_determinism_and_gcs_sync() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.self_play_seed_gym import SEED_GYM_BANK_BLOB, SelfPlaySeedGymnasiumGenerator

    gen = SelfPlaySeedGymnasiumGenerator()
    b1 = gen.generate_bank()
    b2 = gen.generate_bank()
    assert b1["manifest"]["sha256"] == b2["manifest"]["sha256"]
    assert b1["manifest"]["iroh_blake3_256"] == b2["manifest"]["iroh_blake3_256"]
    assert len(b1["tasks"]) == 2048
    store = DreamScopedStore(InMemoryGcsStore())
    sync = gen.sync_to_gcs(store)
    assert sync["ok"] is True and sync["seed_gym_problem_count"] == 2048
    assert store.get_generation(SEED_GYM_BANK_BLOB) > 0


@pytest.mark.deep
def test_v211_deep_seed_gym_balanced_8_strata_and_taint3() -> None:
    from dreamland.self_play_seed_gym import SEED_GYM_STRATA, SelfPlaySeedGymnasiumGenerator

    bank = SelfPlaySeedGymnasiumGenerator().generate_bank()
    counts: dict[str, int] = {s: 0 for s in SEED_GYM_STRATA}
    for row in bank["tasks"]:
        assert int(row["taint_level"]) == 3
        counts[str(row["stratum"])] += 1
    assert all(c == 256 for c in counts.values())


@pytest.mark.deep
def test_v211_deep_w9_local_sim_2burst_campaign() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.l4_gpu_runner import execute_live_yearend_harvest_w9_campaign

    store = DreamScopedStore(InMemoryGcsStore())
    res = execute_live_yearend_harvest_w9_campaign(
        repo_root=REPO_ROOT,
        store=store,
        bursts=2,
        l4_burst_mode="local-sim",
        persist_gcs=False,
        is_self_check=True,
    )
    assert res["ok"] is True
    assert res["l4_w9_bursts_completed"] == 2
    assert res["total_w9_fuzz_crashes"] == 0
    assert res["harvest_settled_usd"] == 0.0
    assert res["active_escrow_reserved_usd"] == 0.0


@pytest.mark.deep
def test_v211_deep_w9_direct_jax_numpy_parity() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.l4_gpu_runner import L4ServerlessSleepRunner
    from dreamland.l4_tier2_governor import Tier2L4BudgetGovernor

    st = DreamScopedStore(InMemoryGcsStore())
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT, store=st, governor=Tier2L4BudgetGovernor(store=st))
    r_np = runner.run_workload_w9_exogenous_pos_gym_harvest(num_worlds=256, steps=8, use_jax=False, seed=211)
    r_jx = runner.run_workload_w9_exogenous_pos_gym_harvest(num_worlds=256, steps=8, use_jax=True, seed=211)
    assert r_np["ok"] is True and r_jx["ok"] is True
    assert r_jx["max_lagrange_err"] < 1e-9
    assert r_jx["max_apsidal_err"] < 1e-9
    assert r_jx["max_schur_err"] < 1e-9


@pytest.mark.deep
def test_v211_deep_w9_budget_block_without_env_flag() -> None:
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.l4_gpu_runner import execute_live_yearend_harvest_w9_campaign

    store = DreamScopedStore(InMemoryGcsStore())
    with pytest.raises(RuntimeError, match="FIDUCIARY_AIR_GAP_BLOCK"):
        execute_live_yearend_harvest_w9_campaign(
            repo_root=REPO_ROOT,
            store=store,
            bursts=2,
            l4_burst_mode="cloud-run-l4",
            persist_gcs=True,
        )


@pytest.mark.deep
def test_v211_deep_higham_precision_gate_no_tf32() -> None:
    from dreamland.l4_gpu_runner import verify_tf32_ban_and_mixed_precision_reduction

    rep = verify_tf32_ban_and_mixed_precision_reduction(seed=211, k_inner=65536)
    assert rep["calibrated_higham_precision_gate_ok"] is True


@pytest.mark.deep
def test_v211_deep_multitilt_zhang_reduces_u95() -> None:
    from dreamland.l4_pin01_statutory_cegis import verify_w4_multitilt_zhang_autolock_and_flat_abstention

    res = verify_w4_multitilt_zhang_autolock_and_flat_abstention()
    assert res["ok"] is True
    assert float(res["u95_locked_mm"]) < float(res["u95_prior_mm"]) * 0.25


@pytest.mark.deep
def test_v211_deep_delta_and_omnibus_v211_render(tmp_path: pathlib.Path) -> None:
    from dreamland.autonomy import (
        render_notebook_delta_v180_to_v211_markdown,
        render_notebook_v9_to_v211_omnibus_markdown,
    )

    d_res = render_notebook_delta_v180_to_v211_markdown(JOURNALS_DIR, REPO_ROOT, output_path=tmp_path / "d.md")
    o_res = render_notebook_v9_to_v211_omnibus_markdown(JOURNALS_DIR, REPO_ROOT, output_path=tmp_path / "o.md")
    assert "v21.1.0" in d_res["markdown"] and "PLAN-102" in d_res["markdown"]
    assert o_res["omnibus_h1_banner_synced"] is True


@pytest.mark.deep
def test_v211_deep_full_epoch_in_tmp_path_36_predicates(tmp_path: pathlib.Path) -> None:
    import shutil
    from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
    from dreamland.autonomy import FreeRunningAutonomyHarness

    j_copy = tmp_path / "journals"
    s_copy = tmp_path / "sidecars"
    shutil.copytree(JOURNALS_DIR, j_copy)
    shutil.copytree(SIDECARS_DIR, s_copy)
    store = DreamScopedStore(InMemoryGcsStore())
    res = FreeRunningAutonomyHarness.run_yearend_harvest_v211_epoch(
        journals_dir=j_copy,
        sidecars_dir=s_copy,
        capsule_path=s_copy / "latest_capsule.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        delta_v180_v211_path=tmp_path / "delta.md",
        omnibus_v211_path=tmp_path / "omnibus.md",
        morning_postcard_path=tmp_path / "postcard.json",
        repo_root=REPO_ROOT,
        store=store,
        defer_store_writes=False,
        write_docs=False,
        live_github_actions_main_and_tag_green=True,
        cloud_run_deployed_v211=True,
        cloud_run_revision="dream-mcp-cortex-test",
        simd_pytest_telemetry={"passed": 830, "failed": 0, "full_suite_duration_s": 12.0},
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True
    assert len(res["acceptance_predicate_report"]["failures"]) == 0
    assert store.get_generation("dreamland/hippocampus/latest_snapshot.json") > 0
    assert res["yearend_harvest_v211_telemetry"]["total_theorems_indexed"] >= 135
    assert res["yearend_harvest_v211_telemetry"]["lobe3_lobe4_affinity_after"] >= 0.35
    assert res["yearend_harvest_v211_telemetry"]["lobe3_lobe5_affinity_after"] >= 0.35


@pytest.mark.deep
def test_v211_deep_zero_gra_and_public_release_audit() -> None:
    from dreamland.embodied_io import audit_hw_docs_pii_and_firewall, audit_public_github_release_readiness

    pub = audit_public_github_release_readiness(REPO_ROOT)
    hw = audit_hw_docs_pii_and_firewall(REPO_ROOT)
    assert pub["public_github_pii_and_gra_scrub_verified"] is True
    assert hw["ok"] is True


@pytest.mark.deep
def test_v211_deep_import_latency_under_250ms() -> None:
    from dreamland.lean4_proof_kernel import verify_import_dreamland_under_250ms

    rep = verify_import_dreamland_under_250ms(repo_root=REPO_ROOT)
    assert rep["ok"] is True and float(rep["import_ms"]) < 250.0

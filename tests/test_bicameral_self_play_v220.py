"""Project Dreamland v22.0.0 — Bicameral Alpha-Self-Play Crucible Duel Tests (PLAN-105)."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from starlette.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import AuthSettings
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, InMemoryGcsStore, create_dream_app
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v220_markdown,
    render_notebook_v9_to_v220_omnibus_markdown,
)
from dreamland.bicameral_self_play import (
    EquivariantGraphDagProposer,
    ScarConditionedSaboteurPolicy,
    Z3BicameralSelfPlaySaboteurGate,
    attempt_direct_neural_theorem_promotion,
    load_or_build_512_core_and_scars,
    load_quarantined_npz_checkpoint,
    promote_bicameral_self_play_v220_theorems,
    run_bicameral_self_play_mutant_kill_audit,
    run_bicameral_self_play_v220_audit,
    run_skeleton_disjoint_warm_vs_cold_ablation,
    save_quarantined_npz_checkpoint,
)
from dreamland.dream_bus import (
    _VALID_BUS_ACTIONS,
    DreamWorkOrderBus,
)
BICAMERAL_SELF_PLAY_AUDIT = "BICAMERAL_SELF_PLAY_AUDIT"
READ_LATEST_SELF_PLAY_L4 = "READ_LATEST_SELF_PLAY_L4"
from dreamland.epistemic_capsules import (
    bundle_and_verify_bicameral_self_play_v220_capsules,
    run_a2a_bidirectional_torture_capsule_duel,
)
from dreamland.epistemic_humility import audit_bicameral_self_play_v220_theorems
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    execute_live_bicameral_self_play_w10_campaign,
    read_latest_bicameral_self_play_l4_receipt,
)
from dreamland.l4_pin01_statutory_cegis import LocalPreUploadMediaScrubberStager
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.positivstellensatz_collider import (
    ZeroPreseededInequalityAstAuditor,
    extract_facial_reduced_artin_sos_over_q,
)
from dreamland.self_play_seed_gym import summarize_seed_bank_strata_for_saboteur
from dreamland.xreal_dropzone_ingestor import parse_dropzone_filename

REPO_ROOT = Path(__file__).resolve().parents[1]
DRIVE_ID_RE = re.compile(r"\b1(?=[A-Za-z0-9_-]*[a-z])[A-Za-z0-9_-]{27,43}\b")


def _load_script_module(rel_path: str, name: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _make_memory_service():
    store = InMemoryGcsStore()
    return store, DreamMcpService(store=store)


# ---------------------------------------------------------------------------
# Fast-tier tests (>= 20 tests)
# ---------------------------------------------------------------------------


def test_v220_version_metadata_docs_and_deploy_configs() -> None:
    assert VERSION == "24.0.0"
    assert importlib.metadata.version("project-dreamland") == "24.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.0.0"' in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini) <= 300
    assert "v24.0.0" in gemini[0] and "PLAN-105" in gemini[2] and "PLAN-104" in gemini[2]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v22.0.0" in readme and "PLAN-105" in readme and "v21.3.0" in readme
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v24.0.0" in yaml_t and "version: v24-0-0" in yaml_t
    for df_rel in ("Dockerfile", "Dockerfile.dream"):
        df_t = (REPO_ROOT / df_rel).read_text(encoding="utf-8")
        assert "VERSION == '24.0.0'" in df_t
    assert "Z3BicameralSelfPlaySaboteurGate" in (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    dm = (REPO_ROOT / "scripts/deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v24-0-0" in dm
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w10-self-play" in ds and "run-w10-self-play-burst" in ds and "v24.0.0" in ds
    assert "version=v24-0-0" in ds
    pr = (REPO_ROOT / "scripts/provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v24.0.0" in pr
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_v220_sn_variable_permutation_equivariance() -> None:
    u_core, scars = load_or_build_512_core_and_scars(REPO_ROOT)
    proposer = EquivariantGraphDagProposer(u_core=u_core, scar_basis=scars, seed=220)
    eq = proposer.verify_sn_variable_permutation_equivariance()
    assert eq["ok"] is True
    assert eq["max_invariant_prob_diff"] < 1e-12
    assert eq["max_equivariant_var_score_diff"] < 1e-12


def test_v220_p_perp_projection_core_drift_and_scar_cosine() -> None:
    u_core, scars = load_or_build_512_core_and_scars(REPO_ROOT)
    proposer = EquivariantGraphDagProposer(u_core=u_core, scar_basis=scars, seed=220)
    assert proposer.core_drift_fro() < 1e-12
    assert proposer.min_scar_cosine() >= 0.999999


def test_v220_npz_checkpoint_quarantine_and_tamper_blocks(tmp_path: Path) -> None:
    rng = np.random.default_rng(220)
    weights = {"w_in": rng.normal(size=(8, 4)).astype(np.float64), "b": np.zeros(4, dtype=np.float64)}
    save_res = save_quarantined_npz_checkpoint(weights, tmp_path / "ckpt_ok", metadata={"taint_level": 3})
    assert save_res["ok"] is True
    assert save_res["manifest"]["taint_level"] == 3
    assert save_res["manifest"]["allow_pickle"] is False
    loaded = load_quarantined_npz_checkpoint(tmp_path / "ckpt_ok")
    assert loaded["ok"] is True
    assert loaded["loaded_taint_level"] == 3
    assert loaded["zero_pickle_eval_checkpoint_verified"] is True
    np.testing.assert_allclose(loaded["arrays"]["w_in"], weights["w_in"])

    # Tamper weight bytes -> SHA-256 / BLAKE3 mismatch rejected.
    tamper_dir = tmp_path / "ckpt_tampered"
    save_quarantined_npz_checkpoint(weights, tamper_dir, metadata={"taint_level": 3})
    npz_p = tamper_dir / "policy_weights.npz"
    npz_p.write_bytes(npz_p.read_bytes() + b"\x00")
    t_res = load_quarantined_npz_checkpoint(tamper_dir)
    assert t_res["ok"] is False and "TAMPER" in t_res["reason"]

    # allow_pickle=True flag in manifest -> rejected before numpy touches archive.
    pkl_dir = tmp_path / "ckpt_pkl"
    save_quarantined_npz_checkpoint(weights, pkl_dir, metadata={"taint_level": 3})
    m_path = pkl_dir / "manifest.json"
    m_doc = json.loads(m_path.read_text(encoding="utf-8"))
    m_doc["allow_pickle"] = True
    m_path.write_text(json.dumps(m_doc), encoding="utf-8")
    p_res = load_quarantined_npz_checkpoint(pkl_dir)
    assert p_res["ok"] is False and p_res["reason"] == "PICKLE_FLAG_REJECTED"

    # Non-numeric dtype rejected on save.
    with pytest.raises(ValueError, match="Non-numeric dtype"):
        save_quarantined_npz_checkpoint({"bad": np.array(["eval"], dtype=object)}, tmp_path / "ckpt_obj")


def test_v220_direct_neural_theorem_promotion_strictly_blocked() -> None:
    blocked_no_sos = attempt_direct_neural_theorem_promotion(
        claimed_taint_level=0,
        has_exact_q_ldlt_sos=False,
        has_lean4_zero_sorry=True,
        has_dual_witnesses=True,
        mutant_kill_ratio=1.0,
    )
    assert blocked_no_sos["admitted"] is False
    blocked_mut = attempt_direct_neural_theorem_promotion(
        claimed_taint_level=0,
        has_exact_q_ldlt_sos=True,
        has_lean4_zero_sorry=True,
        has_dual_witnesses=True,
        mutant_kill_ratio=0.75,
    )
    assert blocked_mut["admitted"] is False
    blocked_no_lean = attempt_direct_neural_theorem_promotion(
        claimed_taint_level=0,
        has_exact_q_ldlt_sos=True,
        has_lean4_zero_sorry=False,
        has_dual_witnesses=True,
        mutant_kill_ratio=1.0,
    )
    assert blocked_no_lean["admitted"] is False
    allowed = attempt_direct_neural_theorem_promotion(
        claimed_taint_level=0,
        has_exact_q_ldlt_sos=True,
        has_lean4_zero_sorry=True,
        has_dual_witnesses=True,
        mutant_kill_ratio=1.0,
    )
    assert allowed["admitted"] is True


def test_v220_scar_conditioned_saboteur_and_homeostasis() -> None:
    sab = ScarConditionedSaboteurPolicy(repo_root=REPO_ROOT, seed=2201)
    assert len(sab.vol2_scars) >= 189
    ray = sab.synthesize_breaking_ray("degree6_non_sos_artin")
    assert "x_break" in ray
    low = sab.update_curriculum_homeostasis(0.10)
    mid = sab.update_curriculum_homeostasis(0.50)
    high = sab.update_curriculum_homeostasis(0.92)
    assert low["in_homeostasis_band"] is False
    assert mid["in_homeostasis_band"] is True
    assert high["in_homeostasis_band"] is False
    strata = summarize_seed_bank_strata_for_saboteur()
    assert strata["ok"] is True and strata["total_tasks"] == 2048


def test_v220_zero_preseeded_inequality_ast_auditor_clean() -> None:
    ast_audit = ZeroPreseededInequalityAstAuditor().audit_solver_source()
    assert ast_audit["ok"] is True
    assert ast_audit["violations"] == []


def test_v220_lean4_conj138_and_conj139_zero_sorry() -> None:
    kernel = Lean4ConstructiveKernel()
    c138 = kernel.prove_conj138_robinson_deg6_artin_positivstellensatz()
    c139 = kernel.prove_conj139_minimax_saddle_and_mirror_descent_positivstellensatz()
    assert c138["ok"] is True and c138["sorry_axioms_admitted"] == 0 and c138["theorem_id"] == "CONJ-AUTO-138"
    assert c139["ok"] is True and c139["sorry_axioms_admitted"] == 0 and c139["theorem_id"] == "CONJ-AUTO-139"


def test_v220_epistemic_humility_and_conj116_reserved() -> None:
    hum = audit_bicameral_self_play_v220_theorems()
    assert hum["ok"] is True
    assert hum["false_pin04_novelty_claims"] == 0
    classes = hum["theorem_classifications"]
    assert classes["CONJ-AUTO-138"] == "CLASSICAL_STRUCTURAL_REDISCOVERY"
    assert classes["CONJ-AUTO-139"] == "CLASSICAL_STRUCTURAL_REDISCOVERY"
    promo = promote_bicameral_self_play_v220_theorems()
    assert promo["conj_auto_116_reserved_unminted"] is True


def test_v220_capsules_and_16_round_a2a_torture_duel() -> None:
    caps = bundle_and_verify_bicameral_self_play_v220_capsules()
    assert caps["ok"] is True
    assert caps["capsules_verified_count"] >= 3
    duel = run_a2a_bidirectional_torture_capsule_duel(rounds=16)
    assert duel["ok"] is True
    assert duel["a2a_bidirectional_torture_duel_rounds"] == 16
    assert duel["valid_rounds_admitted"] == 8
    assert duel["adversarial_rounds_blocked"] == 8
    assert duel["spoofed_taint0_weights_blocked"] is True
    assert duel["untight_bounds_blocked"] is True


def test_v220_z3_saboteur_gate_10_traps_and_8_mutants() -> None:
    gate = Z3BicameralSelfPlaySaboteurGate()
    res = gate.run_all_traps()
    assert res["ok"] is True
    assert res["self_play_z3_traps_caught"] >= 10
    assert res["z3_python_parity_100pct"] is True
    mut = run_bicameral_self_play_mutant_kill_audit()
    assert mut["ok"] is True
    assert mut["self_play_mutant_kill_ratio"] == 1.0
    assert mut["mutants_killed"] == mut["mutants_total"] >= 8


def test_v220_cached_audit_invariants_and_promotion() -> None:
    audit = run_bicameral_self_play_v220_audit(repo_root=REPO_ROOT, write_docs=False, force_uncached=False)
    assert audit["ok"] is True
    assert audit["paired_ablation_warm_beats_cold_verified"] is True
    assert audit["train_holdout_skeleton_disjoint_verified"] is True
    assert audit["zero_pickle_eval_checkpoint_verified"] is True
    assert audit["a2a_bidirectional_torture_duel_rounds"] == 16
    assert audit["self_play_z3_traps_caught"] >= 10
    assert audit["self_play_mutant_kill_ratio"] == 1.0
    assert audit["conj_auto_116_reserved_unminted"] is True
    assert audit["spurious_noise_laws_admitted"] == 0
    assert audit["false_pin04_novelty_claims"] == 0
    assert audit["conj_auto_138_certified"] is True
    assert audit["conj_auto_139_certified"] is True
    assert audit["sorry_axioms_admitted"] == 0
    existing = [{"theorem_id": f"CONJ-AUTO-{i:02d}"} for i in range(1, 138) if i != 116]
    promo = promote_bicameral_self_play_v220_theorems(existing_theorems=existing)
    assert promo["ok"] is True
    assert promo["conj_auto_116_reserved_unminted"] is True
    assert promo["min_taste_score"] >= 0.45
    assert "CONJ-AUTO-138" in promo["promoted_theorem_ids"] and "CONJ-AUTO-139" in promo["promoted_theorem_ids"]


def test_v220_capture_beam_pro_sbs_stills_helper_guards() -> None:
    script = REPO_ROOT / "scripts/capture_beam_pro_sbs_stills.sh"
    assert script.is_file() and os.access(script, os.X_OK)
    chk = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
    assert chk.returncode == 0, chk.stderr
    p_check = subprocess.run([str(script), "--check", "--json"], capture_output=True, text=True, check=False)
    assert p_check.returncode == 0, p_check.stderr
    j_check = json.loads(p_check.stdout)
    assert j_check["conj_auto_116_reserved_unminted"] is True
    p_dry = subprocess.run(
        [str(script), "--serial", "DEMO-SER", "--range-mm", "850", "--tilt-deg", "25", "--dry-run", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_dry.returncode == 0, p_dry.stderr
    j_dry = json.loads(p_dry.stdout)
    assert j_dry["mode"] == "dry-run" and "adb -s SERIAL" in j_dry["note"]
    p_bad_z = subprocess.run(
        [str(script), "--range-mm", "1200", "--tilt-deg", "25", "--dry-run"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_bad_z.returncode != 0
    p_bad_tilt = subprocess.run(
        [str(script), "--range-mm", "850", "--tilt-deg", "10", "--dry-run"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_bad_tilt.returncode != 0


def test_v220_sbs_still_filename_parser_and_stage_only_stills(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    parsed = parse_dropzone_filename("SBS_20270101_001200_z0850_tilt25_f01.png")
    assert parsed is not None
    assert parsed.nominal_range_mm == 850.0
    assert parsed.media_ext == ".png"
    assert parsed.stop_index == 1
    raw_dir = tmp_path / "batch_in"
    raw_dir.mkdir()
    png_1x1 = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f"
        b"\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    (raw_dir / "SBS_20270101_001200_z0850_tilt25_f01.png").write_bytes(png_1x1)
    (raw_dir / "SV_20270101_001205.mp4").write_bytes(b"\x00\x00\x00\x18ftypisom" + b"\x00" * 40)
    res = LocalPreUploadMediaScrubberStager().scrub_and_stage_batch(
        raw_dir,
        batch_id="BATCH_STILL_TEST",
        still_only=True,
        apply_upload=False,
    )
    assert res["ok"] is True
    assert res["still_count"] == 1
    assert res["video_count"] == 0
    smod = _load_script_module("scripts/stage_xreal_batch_to_gcs.py", "stage_xreal_batch_v220_t")
    rc = smod.main(
        [
            "--source-dir",
            str(raw_dir),
            "--batch-id",
            "BATCH_STILL_TEST",
            "--only-sbs-stills",
            "--dry-run",
            "--json",
        ]
    )
    assert rc == 0
    cli_j = json.loads(capsys.readouterr().out)
    assert cli_j["ok"] is True and cli_j["still_count"] == 1 and cli_j["video_count"] == 0


def test_v220_dream_bus_actions_and_readonly_mcp_dispatch() -> None:
    assert BICAMERAL_SELF_PLAY_AUDIT in _VALID_BUS_ACTIONS
    assert READ_LATEST_SELF_PLAY_L4 in _VALID_BUS_ACTIONS
    store, svc = _make_memory_service()
    before_blobs = dict(store._blobs) if hasattr(store, "_blobs") else dict(getattr(store, "blobs", {}))
    r_noc = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": BICAMERAL_SELF_PLAY_AUDIT})
    assert r_noc["ok"] is True and r_noc["overlay_mutated"] is False and r_noc["self_play_z3_traps_caught"] >= 10
    r_audit = svc.call_tool("dream", {"mode": BICAMERAL_SELF_PLAY_AUDIT})
    assert r_audit["ok"] is True
    assert r_audit["overlay_mutated"] is False
    assert r_audit["self_play_z3_traps_caught"] >= 10
    r_read = svc.call_tool("dream", {"mode": READ_LATEST_SELF_PLAY_L4})
    assert r_read["ok"] is True
    assert r_read["overlay_mutated"] is False
    after_blobs = dict(store._blobs) if hasattr(store, "_blobs") else dict(getattr(store, "blobs", {}))
    assert after_blobs == before_blobs
    # Also verify bus status_summary exposes v22.0.0 keys cleanly.
    st = DreamWorkOrderBus(store).status_summary()
    assert "latest_bicameral_self_play_l4_receipt" in st and "latest_bicameral_self_play_l4_generation" in st


def test_v220_http_health_agent_card_console_and_auth_lock() -> None:
    store, _svc = _make_memory_service()
    app = create_dream_app(store=store, auth_settings=AuthSettings(master_key="m" * 32, owner_passcode="p" * 16))
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["ok"] is True
    assert hd["version"] == "24.0.0"
    assert hd["tool_count"] == 10
    assert hd["bicameral_self_play_v220_ready"] is True
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "24.0.0"
    con = client.get("/console")
    assert con.status_code == 200 and "bicameral_self_play_v220_telemetry" in con.text
    mcp_unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert mcp_unauth.status_code == 401


def test_v220_webgpu_observatory_panel_15_strict_textcontent() -> None:
    html = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-bicameral-self-play-v220"' in html
    assert 'data-panel-slot="15"' in html
    assert "renderBicameralSelfPlayV220" in html
    start = html.index("const renderBicameralSelfPlayV220")
    snippet = html[start : start + 2600]
    assert "innerHTML" not in snippet
    assert "textContent" in snippet


def test_v220_notebook_renderers_and_cockpit_feed_sync_targets() -> None:
    jdir = REPO_ROOT / "docs/dreamland/journals"
    aud = run_bicameral_self_play_v220_audit(repo_root=REPO_ROOT, write_docs=False)
    d = render_notebook_delta_v180_to_v220_markdown(jdir, repo_root=REPO_ROOT, self_play_audit=aud)
    o = render_notebook_v9_to_v220_omnibus_markdown(jdir, repo_root=REPO_ROOT, self_play_audit=aud)
    assert "v22.0.0" in d["markdown"] and "PLAN-105" in d["markdown"]
    assert "v22.0.0" in o["markdown"] and o["omnibus_h1_banner_synced"] is True
    assert DRIVE_ID_RE.search(d["markdown"]) is None
    assert DRIVE_ID_RE.search(o["markdown"]) is None
    mod = _load_script_module("scripts/sync_cockpit_drive_feed.py", "sync_cockpit_drive_feed_v220_t")
    titles = [t for t, _ in mod.NOTEBOOK_SYNC_TARGETS]
    assert "NOTEBOOK_DELTA_V180_TO_V240_FRP_NULL_SPACE_RECONSOLIDATION.md" in titles
    assert "NOTEBOOK_V9_TO_V240_OMNIBUS.md" in titles
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        version="22.0.0",
        snapshot_override={
            "latest_bicameral_self_play_l4_receipt": {
                "run_id": "W10-TEST-V220",
                "l4_w10_bursts_completed": 2,
                "total_w10_self_play_rollouts": 262144,
                "total_w10_dpp_branches": 256,
                "total_w10_fuzz_inputs": 524288,
                "total_w10_fuzz_crashes": 0,
                "w10_settled_usd": 0.08,
                "active_escrow_reserved_usd": 0.0,
            }
        },
    )
    assert "W10-TEST-V220" in md and "262144" in md and DRIVE_ID_RE.search(md) is None


def test_v220_cli_self_play_audit_and_smoke(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dream_mcp.server import main as dream_main
    from dreamland.cli import main as cli_main

    monkeypatch.delenv("DREAMLAND_GCS_BUCKET", raising=False)
    monkeypatch.delenv("GRA_STATE_BUCKET", raising=False)
    assert cli_main(["self-play", "--action", "audit", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True and data["self_play_z3_traps_caught"] >= 10
    assert dream_main(["--smoke"]) == 0
    smoke_out = capsys.readouterr().out
    assert "SMOKE_OK Dream 2025-11-25 10 version=24.0.0" in smoke_out


def test_v220_deploy_sleep_job_w10_dry_run_and_fiduciary_block() -> None:
    dry = subprocess.run(
        [
            str(REPO_ROOT / "scripts/deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--tasks",
            "2",
            "--w10-self-play",
            "--dry-run",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    assert "run-w10-self-play-burst" in dry.stdout
    assert "dream-l4-sleep-job:v24.0.0" in dry.stdout
    assert "version=v24-0-0" in dry.stdout
    env = dict(os.environ)
    env.pop("DREAMLAND_ALLOW_PAID_L4_EXECUTION", None)
    blocked = subprocess.run(
        [
            str(REPO_ROOT / "scripts/deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--w10-self-play",
            "--apply",
        ],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert blocked.returncode != 0
    assert "FIDUCIARY_AIR_GAP_BLOCK" in (blocked.stderr + blocked.stdout)


# ---------------------------------------------------------------------------
# Deep-tier tests (>= 8 @pytest.mark.deep tests)
# ---------------------------------------------------------------------------


@pytest.mark.deep
def test_v220_deep_jax_numpy_gradient_parity() -> None:
    u_core, scars = load_or_build_512_core_and_scars(REPO_ROOT)
    proposer = EquivariantGraphDagProposer(u_core=u_core, scar_basis=scars, seed=220)
    parity = proposer.verify_jax_numpy_gradient_parity(seed=220)
    assert parity["ok"] is True
    assert parity["max_finite_diff_err"] < 1e-6
    assert parity["max_jax_numpy_grad_diff"] < 1e-10


@pytest.mark.deep
def test_v220_deep_skeleton_disjoint_warm_vs_cold_ablation() -> None:
    res = run_skeleton_disjoint_warm_vs_cold_ablation(repo_root=REPO_ROOT, b_max=32, train_epochs=24, seed=220)
    assert res["ok"] is True
    assert res["train_holdout_skeleton_disjoint_verified"] is True
    assert res["skeleton_overlap_count"] == 0
    assert res["holdout_tasks_count"] >= 64
    assert res["paired_ablation_warm_beats_cold_verified"] is True
    assert res["warm_solve_rate"] > res["cold_solve_rate"]
    assert res["warm_median_nodes"] < res["cold_median_nodes"]
    assert res["solve_rate_homeostasis_verified"] is True
    assert res["core_drift_fro"] < 1e-12
    assert res["min_scar_cosine"] >= 0.999999


@pytest.mark.deep
def test_v220_deep_facial_reduced_robinson_artin_sos_over_q() -> None:
    res = extract_facial_reduced_artin_sos_over_q(
        vars_order=("x", "y"),
        form_expr="x**6 + y**6 + 1 - (x**4*y**2 + x**2*y**4 + x**4 + y**4 + x**2 + y**2) + 3*x**2*y**2",
        multiplier_expr="x**2 + y**2 + 1",
        half_degree=4,
        rational_zero_locus=[{"x": 1, "y": 1}, {"x": -1, "y": 1}, {"x": 1, "y": -1}, {"x": -1, "y": -1}],
    )
    assert res["ok"] is True
    assert res["residual_is_zero"] is True


@pytest.mark.deep
def test_v220_deep_w10_workload_smoke_execution() -> None:
    runner = L4ServerlessSleepRunner()
    out = runner.run_workload_w10_bicameral_self_play_arena(num_rollouts=1024, use_jax=True, seed=220)
    assert out["ok"] is True
    assert out["workload_id"] == "W10_BICAMERAL_SELF_PLAY_ARENA"
    assert out["conj_auto_138_verified"] is True
    assert out["conj_auto_139_verified"] is True
    assert out["sorry_axioms_admitted"] == 0
    assert out["self_play_z3_traps_caught"] >= 10
    assert out["self_play_mutant_kill_ratio"] == 1.0


@pytest.mark.deep
def test_v220_deep_w10_sharded_burst_local_simulation() -> None:
    runner = L4ServerlessSleepRunner()
    res = runner.run_bicameral_self_play_sharded_l4_burst(
        run_id="W10-LOCAL-TEST",
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        persist_gcs=False,
        is_self_check=True,
        seed=220,
    )
    assert res["ok"] is True
    assert res["shards_reconciled"] == 2
    assert res["total_w10_rollouts"] > 0
    assert res["total_fuzz_crashes"] == 0


@pytest.mark.deep
def test_v220_deep_w10_campaign_local_sim_and_zero_refresh_read(tmp_path: Path) -> None:
    local_fb = tmp_path / "latest_w10.json"
    res = execute_live_bicameral_self_play_w10_campaign(
        repo_root=REPO_ROOT,
        store=None,
        bursts=2,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.25,
        persist_gcs=False,
        is_self_check=True,
        seed=22000,
    )
    assert res["ok"] is True
    assert res["l4_w10_bursts_completed"] == 2
    assert res["w10_settled_usd"] <= 0.25
    assert res["active_escrow_reserved_usd"] == 0.0
    local_fb.write_text(json.dumps(res), encoding="utf-8")
    r_read = read_latest_bicameral_self_play_l4_receipt(store=None, local_fallback_path=local_fb)
    assert r_read["ok"] is True
    assert r_read["latest_bicameral_self_play_l4_receipt"]["l4_w10_bursts_completed"] == 2


@pytest.mark.deep
def test_v220_deep_w10_campaign_blocks_paid_cloud_without_opt_in() -> None:
    with patch.dict("os.environ", {"DREAMLAND_ALLOW_PAID_L4_EXECUTION": "0"}):
        with pytest.raises(RuntimeError, match="FIDUCIARY_AIR_GAP_BLOCK"):
            execute_live_bicameral_self_play_w10_campaign(
                repo_root=REPO_ROOT,
                l4_burst_mode="cloud-run-l4",
                persist_gcs=False,
                is_self_check=True,
            )


@pytest.mark.deep
def test_v220_deep_isolated_autonomy_epoch_v220(tmp_path: Path) -> None:
    import shutil

    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    store, _svc = _make_memory_service()
    res = FreeRunningAutonomyHarness.run_bicameral_self_play_v220_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=tmp_path / "capsule.json",
        brief_path=tmp_path / "brief.md",
        scorecard_path=tmp_path / "scorecard.md",
        delta_v180_v220_path=tmp_path / "NOTEBOOK_DELTA_V180_TO_V220_BICAMERAL_ALPHA_SELF_PLAY.md",
        omnibus_v220_path=tmp_path / "NOTEBOOK_V9_TO_V220_OMNIBUS.md",
        morning_postcard_path=tmp_path / "postcard.md",
        live_overlay_path=tmp_path / "overlay.json",
        repo_root=REPO_ROOT,
        store=store,
        defer_store_writes=True,
        write_docs=True,
        cycle_id="BICAMERAL-SELF-PLAY-V220-TEST",
        deep_tier_duration_s=85.0,
        deep_tier_pytest_passed=252,
        latest_bicameral_self_play_l4_receipt={
            "run_id": "W10-TEST-CAMPAIGN",
            "ok": True,
            "l4_w10_bursts_completed": 2,
            "all_bursts_nvidia_l4_attested": True,
            "total_w10_self_play_rollouts": 262144,
            "total_w10_dpp_branches": 256,
            "total_w10_fuzz_inputs": 524288,
            "total_w10_fuzz_crashes": 0,
            "w10_settled_usd": 0.09,
            "active_escrow_reserved_usd": 0.0,
        },
        simd_pytest_telemetry={"passed": 890, "failed": 0, "full_suite_duration_s": 13.5},
    )
    assert res["ok"] is True
    assert res["acceptance_predicate_report"]["passed"] is True, res["acceptance_predicate_report"]["failures"]
    score = res["full_snapshot"]["live_autonomy_score"]
    tel = res["bicameral_self_play_v220_telemetry"]
    assert score["ENR"] == 1.0
    assert score["H_free_epochs"] >= 98
    assert score["A_dreamland"] >= 0.999
    assert tel["effective_svd_rank"] >= 79
    assert tel["min_5x5_cortical_bridge_affinity"] >= 0.35
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["total_theorems_indexed"] >= 138

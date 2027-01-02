"""Project Dreamland v23.1.0 — Nocturnal Batch-4 Intra-Still Cohort, Sub-5s MCP Cold-Start, S1 Sleep & W12 L4 Tests (PLAN-107)."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from fastapi.testclient import TestClient
import numpy as np
import pytest

from dream_mcp import DREAM_RESOURCE_NAME, VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.autopoietic_upgrader import (
    AutopoieticKernelUpgrader,
    ConstitutionalK0PinVerifier,
    S1_SOLVER_LEAF_REGISTRY,
    Z3NocturnalBatch4SaboteurGate,
    ZeroPreseededPin04ForagerAstAuditor,
    render_morning_postcard_v231_markdown,
    run_nocturnal_v231_audit,
    run_nocturnal_v231_mutant_kill_audit,
    verify_inbound_autopoietic_upgrade_payload,
)
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v231_markdown,
    render_notebook_v9_to_v231_omnibus_markdown,
)
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cellular_sheaf_cohomology import (
    CellularSheafCohomologyAuditor,
    verify_batch4_intrastill_cohort_and_sheaf_h1_readiness,
)
from dreamland.cli import main as dream_cli_main
from dreamland.dream_bus import build_synced_workstation_status_payload
from dreamland.l4_gpu_runner import (
    L4ServerlessSleepRunner,
    execute_live_nocturnal_v231_w12_campaign,
)
from dreamland.l4_pin01_statutory_cegis import LocalPreUploadMediaScrubberStager
from dreamland.protentional_forager import run_nocturnal_v231_pin04_sleep_sweep
from dreamland.xreal_dropzone_ingestor import (
    analyze_full_sbs_intrastill_burst_cohort,
    classify_pin01_clip_cohort,
    estimate_paired_still_midtone_ptc,
    scrub_media_container_bytes_in_memory,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DRIVE_ID_RE = re.compile(r"(?<![A-Za-z0-9_.])1(?=[A-Za-z0-9_-]*[a-z])[A-Za-z0-9_-]{27,43}\b")
WO_ID_V231 = "WO-DRM-045-NOCTURNAL-BATCH4-STILL-COHORT-COLDSTART-S1-SLEEP-V231"


def _load_script_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_memory_service() -> DreamMcpService:
    return DreamMcpService(DreamScopedStore(InMemoryGcsStore()))


def _minimal_png_with_metadata() -> bytes:
    import struct
    import zlib

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", 64, 32, 8, 2, 0, 0, 0)
    row = b"\x00" + bytes((i * 3) % 256 for i in range(64 * 3))
    idat = zlib.compress(row * 32)
    exif_blob = b"Exif\x00\x00GPSInfo"
    xmp_blob = b"<x:xmpmeta>secret</x:xmpmeta>"
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"eXIf", exif_blob)
        + _chunk(b"iTXt", xmp_blob)
        + _chunk(b"tEXt", b"Comment\x00serial123")
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def _minimal_jpeg_with_metadata() -> bytes:
    app1_payload = b"Exif\x00\x00GPSInfo<x:xmpmeta>priv</x:xmpmeta>"
    app1 = b"\xFF\xE1" + (len(app1_payload) + 2).to_bytes(2, "big") + app1_payload
    app13_payload = b"Photoshop 3.0\x008BIMiptc"
    app13 = b"\xFF\xED" + (len(app13_payload) + 2).to_bytes(2, "big") + app13_payload
    com = b"\xFF\xFE" + (6).to_bytes(2, "big") + b"test"
    return b"\xFF\xD8" + app1 + app13 + com + b"\xFF\xDA\x00\x08\x01\x01\x00\x00\x3F\x00\x00\xFF\xD9"


def _make_poisson_sbs_frames(count: int, *, seed: int = 231) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    h, w = 24, 48
    base = np.linspace(40.0, 200.0, w, dtype=np.float64)[None, :]
    base = np.broadcast_to(base, (h, w))
    frames = []
    for _ in range(count):
        noisy = rng.poisson(np.clip(base, 1.0, 240.0)).astype(np.float64)
        frames.append(np.clip(noisy, 0.0, 255.0).astype(np.uint8))
    return frames


def _make_poisson_still_tuples(count: int, *, seed: int = 231) -> list[tuple[str, np.ndarray, np.ndarray, float]]:
    rng = np.random.default_rng(seed)
    base_l = np.full((32, 64), 110.0, dtype=np.float64)
    base_l[:, 32:] = 175.0
    out = []
    for i in range(count):
        l_img = np.clip(base_l + rng.normal(0.0, 2.8, base_l.shape), 0.0, 255.0)
        r_img = np.clip(base_l + rng.normal(0.0, 2.8, base_l.shape), 0.0, 255.0)
        out.append((f"SBS_20270101_090000_z0850_tilt25_f{i + 1:03d}_p{(i % 3) + 1}.png", l_img, r_img, 25.0 + 3.0 * (i % 3)))
    return out


def test_v231_version_metadata_docs_and_deploy_configs() -> None:
    assert VERSION == "24.3.0"
    assert importlib.metadata.version("project-dreamland") == "24.3.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.3.0"' in pp and "PLAN-107" in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini) <= 300
    assert "v24.3.0" in gemini[0] and "PLAN-107" in gemini[2] and "PLAN-106" in gemini[2]
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v24.3.0" in readme and "PLAN-107" in readme and "v23.0.0" in readme
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v24.3.0" in yaml_t and "version: v24-3-0" in yaml_t
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert df == dfd
    assert "VERSION == '24.3.0'" in df and "Z3NocturnalBatch4SaboteurGate" in df
    assert "Z3NocturnalBatch4SaboteurGate" in (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    dm = (REPO_ROOT / "scripts/deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v24-3-0" in dm and "ALLOW_UNAUTH_ARGS" in dm
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w12-nocturnal" in ds and "v24.3.0" in ds
    pr = (REPO_ROOT / "scripts/provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v24.3.0" in pr
    assert len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)


def test_v231_repo_api_manifest_budget() -> None:
    manifest = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    size_bytes = len(json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8"))
    assert size_bytes <= 8192, f"Manifest size {size_bytes} > 8192"


def test_v231_capture_beam_pro_sbs_stills_check_and_bounds() -> None:
    script = str(REPO_ROOT / "scripts/capture_beam_pro_sbs_stills.sh")
    proc = subprocess.run(
        [
            "bash",
            "-c",
            'set -e; bash "$1" --check >/dev/null; '
            '! bash "$1" --dry-run --count 300 >/dev/null 2>&1; '
            '! bash "$1" --dry-run --tilt-deg 10 >/dev/null 2>&1; '
            '! bash "$1" --dry-run --range-mm 1200 >/dev/null 2>&1; '
            'bash "$1" --dry-run --count 96 --pose-tag p2 --tilt-deg 25 --range-mm 800 --json',
            "_",
            script,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["count_requested"] == 96
    assert payload["pose_tag"] == "p2"


def test_v231_stage_batch4_dry_run_and_manifest_cohort_mode(tmp_path: Path) -> None:
    mod = _load_script_module("scripts/stage_xreal_batch_to_gcs.py", "stage_batch4_v231_t")
    assert hasattr(mod, "main")
    drop = tmp_path / "batch4"
    drop.mkdir()
    for i in range(4):
        (drop / f"SBS_20270101_1000{i:02d}_z0850_tilt25_f{i + 1:03d}_p1.png").write_bytes(_minimal_png_with_metadata())
    res = LocalPreUploadMediaScrubberStager().scrub_and_stage_batch(
        drop,
        batch_id="batch4_daylight_stills",
        still_only=True,
        apply_upload=False,
    )
    assert res["ok"] is True
    assert res["cohort_mode"] == "INTRA_STILL_BURST_COHORT"
    assert res["exif_xmp_iptc_gps_scrub_verified"] is True


def test_v231_prehash_exif_xmp_iptc_gps_scrubber_png_and_jpeg() -> None:
    for ext, raw in ((".png", _minimal_png_with_metadata()), (".jpg", _minimal_jpeg_with_metadata())):
        res = scrub_media_container_bytes_in_memory(raw, ext)
        assert res["exif_gps_pii_scrub_verified"] is True
        assert res["exif_xmp_iptc_gps_scrub_verified"] is True
        assert res["exif_gps_pii_remaining"] == 0
        cleaned = res["scrubbed_bytes"]
        assert b"GPSInfo" not in cleaned
        assert b"<x:xmpmeta" not in cleaned
        assert b"Photoshop 3.0\x00" not in cleaned


def test_v231_pin01_cohort_classification_batch4() -> None:
    assert classify_pin01_clip_cohort("SBS_20270101_090000_z0850_tilt25_f001_p1.png") == "BATCH4_INTRA_STILL_COHORT"
    assert classify_pin01_clip_cohort("SBS_20270101_090001_z0850_tilt30_f002_p2.jpg") == "BATCH4_INTRA_STILL_COHORT"
    assert classify_pin01_clip_cohort("SV_20261231_140000.mp4") == "DAYLIGHT_20261231"


def test_v231_paired_still_midtone_ptc_and_g5_gate() -> None:
    frames_72 = _make_poisson_sbs_frames(72, seed=2311)
    ptc = estimate_paired_still_midtone_ptc(np.stack(frames_72, axis=0), lo_dn=15.0, hi_dn=230.0)
    assert ptc["ok"] is True
    assert ptc["midtone_pixel_count"] > 0
    assert float(ptc["ptc_slope_gain_dn"]) > 0.0

    b4 = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False)["batch4_readiness"]
    assert b4["cohort_72_mode"] == "INTRA_STILL_BURST_COHORT"
    assert b4["cohort_72_g5_ok"] is True
    assert b4["cohort_12_g5_blocked"] is True
    assert b4["conj_auto_116_reserved_unminted"] is True


def test_v231_w4_routes_pure_still_cohort(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import dreamland.xreal_dropzone_ingestor as dz_mod

    still_dir = tmp_path / "stills"
    still_dir.mkdir()
    for i in range(2):
        (still_dir / f"SBS_20270101_1100{i:02d}_z0850_tilt25_f{i + 1:03d}_p1.png").write_bytes(_minimal_png_with_metadata())
    seen: dict[str, int] = {}

    def _stub_cohort(stills, *, is_live_physical_capture: bool = False):
        seen["n"] = len(stills)
        assert is_live_physical_capture is False
        return {
            "ok": True,
            "cohort_frame_count": len(stills),
            "g5_frame_count_ok": False,
            "exif_gps_pii_scrub_verified": True,
            "exif_xmp_iptc_gps_scrub_verified": True,
            "sheaf_3pose_se3_holonomy": {"ok": True},
            "paired_still_midtone_ptc_left": {"ok": True},
            "statutory_primary_decision": "GUARDBAND_INDETERMINATE_RESCAN",
        }

    monkeypatch.setattr(dz_mod, "analyze_full_sbs_intrastill_burst_cohort", _stub_cohort)
    res = L4ServerlessSleepRunner().run_workload_w4_full_sbs_stereo_zncc(real_clip_dir=still_dir)
    assert seen["n"] == 2
    assert res["workload_id"] == "W4_FULL_SBS_INTRA_STILL_COHORT"
    assert res["cohort_mode"] == "INTRA_STILL_BURST_COHORT"
    assert res["conj_auto_116_reserved_unminted"] is True


def test_v231_three_pose_se3_sheaf_h1_catches_slip_triangle() -> None:
    aud = CellularSheafCohomologyAuditor()
    clean = aud.audit_three_pose_se3_intrastill_holonomy()
    assert clean["ok"] is True
    ready = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False)["batch4_readiness"]
    assert ready["ok"] is True
    assert ready["batch4_intrastill_cohort_g5_and_sheaf_h1_ready"] is True
    assert ready["sheaf_3pose_se3"]["h1_se3_contradiction_caught"] is True
    assert ready["conj_auto_116_reserved_unminted"] is True


def test_v231_import_dreamland_under_200ms_and_cold_start_fast_path() -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import time; t0=time.perf_counter(); import dreamland; print(f'{(time.perf_counter()-t0)*1000:.2f}')",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert float(proc.stdout.strip()) < 200.0

    svc = _make_memory_service()
    assert svc._engine is None
    for act in (
        "READ_LATEST_CATHEDRAL_V230_L4",
        "READ_LATEST_NOCTURNAL_V231_L4",
        "CATHEDRAL_V230_AUDIT",
        "NOCTURNAL_V231_AUDIT",
    ):
        res = svc.call_tool("dream", {"mode": "NOCTURNAL_ODYSSEY", "action": act})
        assert res["ok"] is True
        assert res.get("served_from_cold_start_fast_path") is True
        assert res.get("overlay_mutated") is False
    assert svc._engine is None


def test_v231_http_health_agent_card_observatory_and_auth_lock() -> None:
    from dream_mcp.auth import AuthSettings

    store = DreamScopedStore(InMemoryGcsStore())
    auth = AuthSettings(master_key="k" * 40, owner_passcode="p" * 20)
    app = create_dream_app(store=store, auth_settings=auth)
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["ok"] is True
    assert hd["version"] == "24.3.0"
    assert hd["tool_count"] == 10
    assert hd["nocturnal_v231_ready"] is True
    ac = client.get("/.well-known/agent-card.json")
    assert ac.status_code == 200 and ac.json()["version"] == "24.3.0"
    obs = client.get("/observatory")
    assert obs.status_code == 200 and "panel-nocturnal-v231-batch4-sleep" in obs.text
    mcp_unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert mcp_unauth.status_code == 401


def test_v231_k0_immutable_and_s1_leaves_certified() -> None:
    aud = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert int(aud["k0_pinned_module_count"]) == 8
    assert int(aud["k0_constitutional_mutations_count"]) == 0
    leaf_ids = {entry["leaf_id"] for entry in S1_SOLVER_LEAF_REGISTRY}
    assert "vectorized_weierstrass_lorentz_batch_chord" in leaf_ids
    assert "sparse_sheaf_coboundary_matvec" in leaf_ids
    s1_leaves = aud["s1_leaves"]
    lor = s1_leaves["vectorized_weierstrass_lorentz_batch_chord"]
    shf = s1_leaves["sparse_sheaf_coboundary_matvec"]
    assert lor["ok"] is True and lor["max_abs_err"] < 1e-12
    assert shf["ok"] is True and shf["max_coboundary_err"] < 1e-12 and shf["max_dirichlet_err"] < 1e-11
    assert int(aud["s1_autopoietic_leaves_certified_count"]) >= 4


def test_v231_inbound_a2a_upgrade_capsule_verification_for_new_leaves() -> None:
    ok_lor = verify_inbound_autopoietic_upgrade_payload(
        {
            "target_tier": "S1",
            "target_module": "src/dreamland/hyperbolic_dense_hippocampus.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "vectorized_weierstrass_lorentz_batch_chord",
            "max_abs_err": 1e-15,
            "speedup_ratio": 1.8,
        }
    )
    assert ok_lor["ok"] is True
    bad_lor = verify_inbound_autopoietic_upgrade_payload(
        {
            "target_tier": "S1",
            "target_module": "src/dreamland/hyperbolic_dense_hippocampus.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "vectorized_weierstrass_lorentz_batch_chord",
            "max_abs_err": 1e-2,
            "speedup_ratio": 1.8,
        }
    )
    assert bad_lor["ok"] is False
    ok_shf = verify_inbound_autopoietic_upgrade_payload(
        {
            "target_tier": "S1",
            "target_module": "src/dreamland/cellular_sheaf_cohomology.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "sparse_sheaf_coboundary_matvec",
            "max_coboundary_err": 1e-15,
            "max_dirichlet_err": 1e-14,
            "speedup_ratio": 2.1,
        }
    )
    assert ok_shf["ok"] is True
    bad_shf = verify_inbound_autopoietic_upgrade_payload(
        {
            "target_tier": "S1",
            "target_module": "src/dreamland/cellular_sheaf_cohomology.py",
            "mode": "MODE_BISIMULATION",
            "leaf_id": "sparse_sheaf_coboundary_matvec",
            "inject_overflow_bug": True,
            "max_coboundary_err": 0.0,
            "max_dirichlet_err": 0.0,
            "speedup_ratio": 2.1,
        }
    )
    assert bad_shf["ok"] is False


def test_v231_forager_ast_lock_and_pin04_sleep_sweep() -> None:
    aud = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["pin04_forager_ast_clean"] is True
    sweep = aud["pin04_sleep_sweep"]
    assert sweep["ok"] is True
    assert sweep["spurious_noise_laws_admitted"] == 0
    assert sweep["false_pin04_novelty_claims"] == 0
    assert sweep["idle_background_daemons"] == 0
    assert int(sweep["decoys_rejected_count"]) >= 1


def test_v231_morning_postcard_renderer_contains_batch4_checklist() -> None:
    aud = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False)
    md = render_morning_postcard_v231_markdown(audit_doc=aud, w12_receipt={"run_id": "W12-TEST"})
    assert "Batch-4" in md
    assert "141" in md
    assert "RESERVED_UNMINTED" in md
    assert DRIVE_ID_RE.search(md) is None


def test_v231_workstation_status_parity_payload() -> None:
    synced = build_synced_workstation_status_payload(
        {
            "active_wo_id": WO_ID_V231,
            "total_theorems_indexed": 141,
            "cloud_run_revision": "dream-mcp-cortex-00052-abc",
        }
    )
    assert synced["git_tag"] == "v24.3.0"
    assert synced["wo_id"] == WO_ID_V231
    assert synced["total_theorems_indexed"] == 141
    assert synced["version"] == "24.3.0"


def test_v231_audit_cached_and_zero_drive_ids() -> None:
    aud = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False)
    assert aud["ok"] is True
    assert aud["batch4_intrastill_cohort_g5_and_sheaf_h1_ready"] is True
    assert aud["s1_autopoietic_leaves_certified_count"] >= 4
    assert aud["k0_constitutional_mutations_count"] == 0
    assert aud["synthetic_theorem_freeze_honored"] is True
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["nocturnal_v231_z3_traps_caught"] >= 10
    assert aud["nocturnal_v231_mutant_kill_ratio"] == 1.0
    assert DRIVE_ID_RE.search(json.dumps(aud, sort_keys=True)) is None


def test_v231_webgpu_panel18_strict_textcontent() -> None:
    html = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert 'id="panel-nocturnal-v231-batch4-sleep"' in html
    assert 'data-panel-slot="18"' in html
    assert "renderNocturnalV231" in html
    assert "innerHTML" not in html[html.index("renderNocturnalV231"):]


def test_v231_sync_cockpit_drive_feed_targets_and_markdown() -> None:
    mod = _load_script_module("scripts/sync_cockpit_drive_feed.py", "sync_cockpit_v231_t")
    titles = [t for t, _ in mod.NOTEBOOK_SYNC_TARGETS]
    assert "NOTEBOOK_DELTA_V180_TO_V243_ANTIGRAVITY_SDK_LITERT_PLUGIN.md" in titles
    assert "NOTEBOOK_V9_TO_V243_OMNIBUS.md" in titles
    md = mod.build_cockpit_feed_markdown(
        REPO_ROOT,
        version="23.1.0",
        cloud_run_revision_override="dream-mcp-cortex-00052-xyz",
    )
    assert "Cloud Run Revision: `dream-mcp-cortex-00052-xyz`" in md
    assert "W12 L4 Burst" in md
    assert DRIVE_ID_RE.search(md) is None


def test_v231_deploy_sleep_job_w12_dry_run_and_fiduciary_block() -> None:
    script = REPO_ROOT / "scripts/deploy_dream_sleep_job.sh"
    dry = subprocess.run(
        ["bash", str(script), "--profile", "gpu-l4", "--shape", "l4-4c16g", "--w12-nocturnal", "--tasks", "2", "--dry-run"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    assert "run-w12-nocturnal-burst" in dry.stdout
    assert "dream-l4-sleep-job:v24.3.0" in dry.stdout
    env = dict(os.environ)
    env.pop("DREAMLAND_ALLOW_PAID_L4_EXECUTION", None)
    blocked = subprocess.run(
        ["bash", str(script), "--profile", "gpu-l4", "--shape", "l4-4c16g", "--w12-nocturnal", "--apply"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert blocked.returncode != 0


def test_v231_cli_nocturnal_audit_and_smoke(capsys: pytest.CaptureFixture[str]) -> None:
    assert dream_cli_main(["nocturnal-v231", "--action", "audit", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True and data["nocturnal_v231_z3_traps_caught"] >= 10
    assert data["synthetic_theorem_freeze_honored"] is True
    assert data["conj_auto_116_reserved_unminted"] is True


@pytest.mark.deep
def test_v231_deep_z3_saboteur_gate_10_traps() -> None:
    res = Z3NocturnalBatch4SaboteurGate().run_all_traps()
    assert res["ok"] is True
    assert res["all_traps_caught"] is True
    assert res["nocturnal_v231_z3_traps_caught"] >= 10
    assert res["z3_python_parity"] is True


@pytest.mark.deep
def test_v231_deep_mutant_kill_10_of_10() -> None:
    res = run_nocturnal_v231_mutant_kill_audit(repo_root=REPO_ROOT)
    assert res["ok"] is True
    assert res["nocturnal_v231_mutant_kill_ratio"] == 1.0
    assert int(res["mutants_killed"]) == int(res["mutants_total"]) >= 10


@pytest.mark.deep
def test_v231_deep_w12_local_sim_campaign() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    res = execute_live_nocturnal_v231_w12_campaign(
        repo_root=REPO_ROOT,
        store=store,
        bursts=1,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.10,
        persist_gcs=False,
        is_self_check=True,
    )
    assert res["ok"] is True
    assert res["l4_w12_bursts_completed"] == 1
    assert res["total_w12_gpu_worlds"] >= 1024
    assert res["total_w12_dpp_branches"] >= 16
    assert res["total_w12_fuzz_inputs"] >= 2048
    assert res["total_w12_fuzz_crashes"] == 0
    assert res["w12_settled_usd"] <= 0.10
    assert res["active_escrow_reserved_usd"] == 0.0


@pytest.mark.deep
def test_v231_deep_notebook_delta_untruncated_32kb_and_omnibus() -> None:
    from dream_mcp.scrubber import scrub_payload

    jdir = REPO_ROOT / "docs/dreamland/journals"
    d = render_notebook_delta_v180_to_v231_markdown(jdir, REPO_ROOT)
    assert d["ok"] is True
    assert len(d["markdown"].encode("utf-8")) >= 32000
    assert "JRN-0628" in d["markdown"]
    o = render_notebook_v9_to_v231_omnibus_markdown(jdir, REPO_ROOT)
    assert o["ok"] is True
    scrub_payload({"delta": d["markdown"], "omnibus": o["markdown"]})


@pytest.mark.deep
def test_v231_deep_isolated_epoch_freeze_141_and_34_predicates(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    ndir = tmp_path / "nocturnal"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    ndir.mkdir(parents=True, exist_ok=True)
    w12_sim = {
        "ok": True,
        "run_id": "W12-TEST-SIM",
        "l4_w12_bursts_completed": 1,
        "all_bursts_nvidia_l4_attested": True,
        "total_w12_gpu_worlds": 131072,
        "total_w12_dpp_branches": 128,
        "total_w12_fuzz_inputs": 262144,
        "total_w12_fuzz_crashes": 0,
        "w12_settled_usd": 0.035,
        "active_escrow_reserved_usd": 0.0,
    }
    res = FreeRunningAutonomyHarness.run_nocturnal_v231_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "SCORECARD.md",
        morning_postcard_path=sdir / "latest_morning_postcard.json",
        morning_postcard_md_path=ndir / "MORNING_POSTCARD_V231.md",
        delta_v180_v231_path=tmp_path / "DELTA.md",
        omnibus_v231_path=tmp_path / "OMNIBUS.md",
        live_overlay_path=sdir / "live_overlay_state.json",
        latest_nocturnal_v231_l4_receipt=w12_sim,
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=True,
        simd_pytest_telemetry={"passed": 935, "failed": 0, "full_suite_duration_s": 12.5},
        deep_tier_pytest_passed=278,
        deep_tier_duration_s=95.0,
        mcp_cold_start_fast_path_under_5s_verified=True,
        cockpit_drive_post_deploy_header_matches_live_revision=True,
        workstation_status_fields_fully_synced=True,
        cloud_run_deployed_v231=True,
        cloud_run_revision="dream-mcp-cortex-00052-sim",
    )
    assert res["ok"] is True
    tel = res["nocturnal_v231_telemetry"]
    assert tel["total_theorems_indexed"] == 141
    assert tel["synthetic_theorem_freeze_honored"] is True
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["notebook_delta_bytes"] >= 32000
    assert (ndir / "MORNING_POSTCARD_V231.md").is_file()
    assert (sdir / "latest_cathedral_v230_audit.json").is_file()
    assert (sdir / "latest_nocturnal_v231_audit.json").is_file()
    pred = res.get("acceptance_predicates_check") or {}
    if pred:
        assert pred.get("all_passed") is True, pred


@pytest.mark.deep
def test_v231_deep_lorentz_batch_chord_precision() -> None:
    from dreamland.hyperbolic_dense_hippocampus import (
        batch_weierstrass_lorentz_chord_gaps_scalar,
        batch_weierstrass_lorentz_chord_gaps_vectorized,
    )

    rng = np.random.default_rng(23199)
    u = rng.uniform(-0.2, 0.2, size=(256, 12))
    v = rng.uniform(-0.2, 0.2, size=(256, 12))
    assert float(np.max(np.abs(batch_weierstrass_lorentz_chord_gaps_scalar(u, v) - batch_weierstrass_lorentz_chord_gaps_vectorized(u, v)))) < 1e-12


@pytest.mark.deep
def test_v231_deep_sparse_sheaf_matvec_matches_dense() -> None:
    from dreamland.cellular_sheaf_cohomology import CellularSheafComplex

    nodes = [f"V{i}" for i in range(10)]
    edges = [(f"V{i}", f"V{(i + 1) % 10}") for i in range(10)]
    cov = np.array([[0.08, 0.01], [0.01, 0.11]], dtype=np.float64)
    sc = CellularSheafComplex(nodes, edges, [], stalk_dim=2, edge_covariances=[cov for _ in edges])
    x = np.random.default_rng(23177).normal(size=20)
    cb_s, en_s = sc.sparse_coboundary_and_dirichlet(x)
    assert float(np.max(np.abs(cb_s - (sc.delta_0 @ x)))) < 1e-12
    assert abs(en_s - float(x.T @ sc.sheaf_laplacian @ x)) < 1e-11


@pytest.mark.deep
def test_v231_deep_batch4_cohort_rejects_flat_and_accepts_72_stills() -> None:
    stills = _make_poisson_still_tuples(72, seed=23188)
    ok = analyze_full_sbs_intrastill_burst_cohort(stills, is_live_physical_capture=False, min_g5_frames=64)
    assert ok["g5_frame_count_ok"] is True and ok["conj_auto_116_reserved_unminted"] is True
    assert ok["conj_auto_116_graduation_unlocked"] is False
    flat = [(f"SBS_20270101_090000_z0850_tilt25_f{i + 1:03d}_p1.png", np.full((32, 64), 120.0), np.full((32, 64), 120.0), 25.0) for i in range(72)]
    bad = analyze_full_sbs_intrastill_burst_cohort(flat, is_live_physical_capture=False, min_g5_frames=64)
    assert bad["conj_auto_116_reserved_unminted"] is True and bad["conj_auto_116_graduation_unlocked"] is False


@pytest.mark.deep
def test_v231_deep_cold_start_and_server_smoke_subprocess() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "dream_mcp.server", "--smoke"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "SMOKE_OK Dream 2025-11-25 10 version=24.3.0" in proc.stdout


@pytest.mark.deep
def test_v231_deep_cli_z3_and_mutant_and_postcard(capsys: pytest.CaptureFixture[str]) -> None:
    assert dream_cli_main(["nocturnal-v231", "--action", "z3-gate", "--json"]) == 0
    z = json.loads(capsys.readouterr().out)
    assert z["ok"] is True and z["all_traps_caught"] is True
    assert dream_cli_main(["nocturnal-v231", "--action", "mutant-kill", "--json"]) == 0
    m = json.loads(capsys.readouterr().out)
    assert m["ok"] is True and m["nocturnal_v231_mutant_kill_ratio"] == 1.0
    assert dream_cli_main(["nocturnal-v231", "--action", "postcard", "--json"]) == 0
    p = json.loads(capsys.readouterr().out)
    assert p["ok"] is True and p["morning_postcard_v231_bytes"] > 200


def test_v231_fast_se3_compose_and_inverse_identity() -> None:
    from dreamland.cellular_sheaf_cohomology import _se3_from_rvec_t, se3_compose, se3_inv, se3_log_6d

    t = _se3_from_rvec_t([0.08, -0.04, 0.03], [12.5, -7.2, 34.0])
    ident = se3_compose(t, se3_inv(t))
    assert float(np.max(np.abs(ident - np.eye(4)))) < 1e-12
    assert float(np.linalg.norm(se3_log_6d(ident))) < 1e-12


def test_v231_fast_workstation_status_preserves_extra_fields() -> None:
    out = build_synced_workstation_status_payload(
        {
            "active_wo_id": WO_ID_V231,
            "total_theorems_indexed": 141,
            "cloud_run_revision": "dream-mcp-cortex-00052-xyz",
            "custom_marker": "preserved",
        },
        default_version="23.1.0",
    )
    assert out["git_tag"] == "v23.1.0"
    assert out["custom_marker"] == "preserved"
    assert out["version"] == "23.1.0"


def test_v231_fast_s1_registry_excludes_k0_constitutional_modules() -> None:
    k0_set = {Path(p).as_posix() for p in ConstitutionalK0PinVerifier(repo_root=REPO_ROOT).pins}
    for entry in S1_SOLVER_LEAF_REGISTRY:
        assert Path(str(entry["target_module"])).as_posix() not in k0_set
        assert int(entry["tarski_level"]) == 1


@pytest.mark.deep
def test_v231_deep_live_sidecar_nocturnal_audit_schema() -> None:
    aud = run_nocturnal_v231_audit(repo_root=REPO_ROOT, write_docs=False, force_uncached=False)
    assert aud["schema"] == "dreamland.nocturnal_v231_audit.v1"
    assert aud["total_theorems_indexed"] == 141
    assert aud["sorry_axioms_admitted"] == 0
    assert aud["spurious_noise_laws_admitted"] == 0
    assert aud["false_pin04_novelty_claims"] == 0


@pytest.mark.deep
def test_v231_deep_dream_bus_status_summary_exposes_v231_receipt() -> None:
    from dreamland.dream_bus import DreamWorkOrderBus

    bus = DreamWorkOrderBus(store=DreamScopedStore(InMemoryGcsStore()))
    rec = {"ok": True, "run_id": "W12-BUS-TEST", "l4_w12_bursts_completed": 1, "w12_settled_usd": 0.03}
    bus.write_nocturnal_v231_l4_receipt(rec)
    summary = bus.status_summary()
    assert summary["latest_nocturnal_v231_l4_receipt"]["run_id"] == "W12-BUS-TEST"
    assert int(summary["latest_nocturnal_v231_l4_generation"]) > 0


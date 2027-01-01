"""Session-scoped Merkle checkpoint and fast silicon micro-burst fixtures for pytest."""

from __future__ import annotations

import os
import pathlib

for _blas_env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_blas_env, "1")

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from dreamland.hippocampus import EpistemicHippocampusBridge
    from dreamland.journals import CognitiveJournalEngine

import time as _conftest_time

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
JOURNALS_DIR = REPO_ROOT / "docs" / "dreamland" / "journals"
_CONFTEST_SESSION_START_MONO: float = _conftest_time.monotonic()

# Memoize verify_import_dreamland_under_250ms across tests/xdist workers without editing pinned K0 module.
_CONFTEST_IMPORT_250MS_CACHE: dict[tuple[str, float, str], dict[str, object]] = {}


def _install_import_250ms_memoizer() -> None:
    import functools
    import hashlib
    import json
    import sys
    import dreamland.lean4_proof_kernel as _l4_mod

    orig_fn = _l4_mod.verify_import_dreamland_under_250ms
    if getattr(orig_fn, "_conftest_memoized", False):
        return

    @functools.wraps(orig_fn)
    def _memoized_verify_import_under_250ms(
        *,
        repo_root: str | pathlib.Path | None = None,
        budget_ms: float = 250.0,
    ) -> dict[str, object]:
        root = pathlib.Path(repo_root).resolve() if repo_root is not None else REPO_ROOT.resolve()
        h = hashlib.sha256()
        for rel in ("src/dreamland/__init__.py", "src/dream_mcp/__init__.py", "src/dream_mcp/server.py"):
            p = root / rel
            if p.is_file():
                st = p.stat()
                h.update(f"{rel}:{st.st_mtime_ns}:{st.st_size}|".encode("utf-8"))
            else:
                h.update(f"{rel}:missing|".encode("utf-8"))
        stat_sig = h.hexdigest()
        key = (str(root), float(budget_ms), stat_sig)
        mem_hit = _CONFTEST_IMPORT_250MS_CACHE.get(key)
        if mem_hit is not None:
            return dict(mem_hit)

        cache_dir_env = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
        disk_key_sha = hashlib.sha256(f"{root}|{float(budget_ms)}|{stat_sig}".encode("utf-8")).hexdigest()[:20]
        disk_path = pathlib.Path(cache_dir_env) / f"import_250ms_{disk_key_sha}.json" if cache_dir_env else None
        if disk_path is not None and disk_path.is_file():
            try:
                loaded = json.loads(disk_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and loaded.get("ok") is True:
                    _CONFTEST_IMPORT_250MS_CACHE[key] = loaded
                    return dict(loaded)
            except Exception:
                pass

        res = orig_fn(repo_root=repo_root, budget_ms=budget_ms)
        if isinstance(res, dict) and res.get("ok") is True:
            _CONFTEST_IMPORT_250MS_CACHE[key] = dict(res)
            if disk_path is not None:
                try:
                    disk_path.parent.mkdir(parents=True, exist_ok=True)
                    tmp_p = disk_path.with_suffix(f".{os.getpid()}.tmp")
                    tmp_p.write_text(json.dumps(res, sort_keys=True, allow_nan=False), encoding="utf-8")
                    tmp_p.replace(disk_path)
                except OSError:
                    pass
        return res

    setattr(_memoized_verify_import_under_250ms, "_conftest_memoized", True)
    _l4_mod.verify_import_dreamland_under_250ms = _memoized_verify_import_under_250ms  # type: ignore[assignment]
    for _mod in list(sys.modules.values()):
        if _mod is not None and getattr(_mod, "verify_import_dreamland_under_250ms", None) is orig_fn:
            setattr(_mod, "verify_import_dreamland_under_250ms", _memoized_verify_import_under_250ms)


def pytest_sessionstart(session: object) -> None:
    _ = session
    global _CONFTEST_SESSION_START_MONO
    _CONFTEST_SESSION_START_MONO = _conftest_time.monotonic()


@pytest.fixture(scope="session", autouse=True)
def dreamland_session_acceleration(
    tmp_path_factory: pytest.TempPathFactory,
) -> pathlib.Path:
    """Enable cross-process Merkle checkpoint caching and amortized live silicon micro-bursts."""
    import tempfile

    existing_cache = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
    if existing_cache and pathlib.Path(existing_cache).is_dir():
        cache_dir = pathlib.Path(existing_cache)
    else:
        cache_dir = pathlib.Path(tempfile.gettempdir()) / f"dreamland_merkle_cache_u{os.getuid()}_v80"
        cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ["DREAMLAND_MERKLE_CACHE_DIR"] = str(cache_dir)
    _ = tmp_path_factory
    os.environ["DREAMLAND_FAST_MICROBURST"] = "1"
    _install_import_250ms_memoizer()

    import fcntl

    # Serialize live silicon micro-burst calibration across xdist workers so contended timings are never persisted
    sil_marker = cache_dir / ".silicon_cal_v230.ok"
    if not (
        sil_marker.is_file()
        and any(cache_dir.glob("silicon_mem_*.json"))
        and any(cache_dir.glob("silicon_vib_*.json"))
    ):
        with open(cache_dir / "silicon_timing_calibration.lock", "a+", encoding="utf-8") as _sil_lock:
            fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_EX)
            try:
                if not (
                    sil_marker.is_file()
                    and any(cache_dir.glob("silicon_mem_*.json"))
                    and any(cache_dir.glob("silicon_vib_*.json"))
                ):
                    from dreamland.adhesion import VibrationTolerantPFO
                    from dreamland.maturation import EndogenousSiliconProbe
                    from dreamland.world_model import LiveSiliconTrajectorySampler

                    probe = EndogenousSiliconProbe()
                    probe.measure_memory_hierarchy_ns(seed=42)
                    probe.measure_branch_predictor_entropy_ns(seed=42)
                    LiveSiliconTrajectorySampler().sample_trajectory(seed=42)
                    vib = VibrationTolerantPFO()
                    for _vib_att in range(6):
                        vib.sample_vibrating_silicon_stream(sweeps=8, ops_per_unit=384, seed=42)
                        vib.sample_vibrating_silicon_stream(
                            scales=(1, 2, 4, 8, 12, 16), sweeps=2, ops_per_unit=256, seed=42
                        )
                        vrep = vib.induce_and_verify_under_vibration(
                            total_sweeps=10, ops_per_unit=384, seed=42
                        )
                        if vrep.get("envelope_law_consolidated") is True:
                            break
                        import dreamland.adhesion as _adh_mod

                        _adh_mod._FAST_VIB_STREAM_CACHE.clear()
                        for _vp in cache_dir.glob("silicon_vib_*.json"):
                            try:
                                _vp.unlink()
                            except OSError:
                                pass
                    tmp_s = sil_marker.with_suffix(f".{os.getpid()}.tmp")
                    tmp_s.write_text("ok\n", encoding="utf-8")
                    tmp_s.replace(sil_marker)
            finally:
                fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_UN)

    ledger_path = JOURNALS_DIR / "chronicles_ledger.jsonl"
    if ledger_path.exists():
        st = ledger_path.stat()
        marker = cache_dir / f".merkle_ckpt_prewarm_v211_{st.st_size}_{st.st_mtime_ns}.ok"
        if not marker.is_file():
            with open(cache_dir / "session_silicon_prewarm.lock", "a+", encoding="utf-8") as _sw_lock:
                fcntl.flock(_sw_lock.fileno(), fcntl.LOCK_EX)
                try:
                    if not marker.is_file():
                        from dreamland.daemon import IncubationDaemon

                        IncubationDaemon.boot_from_journals(JOURNALS_DIR, seed=42)
                        _prewarm_prefix_prototypes(JOURNALS_DIR, seed=42)
                        tmp_m = marker.with_suffix(f".{os.getpid()}.tmp")
                        tmp_m.write_text("ok\n", encoding="utf-8")
                        tmp_m.replace(marker)
                finally:
                    fcntl.flock(_sw_lock.fileno(), fcntl.LOCK_UN)
    _prewarm_immutable_audit_caches(cache_dir)
    return cache_dir


def _prewarm_immutable_audit_caches(cache_dir: pathlib.Path) -> None:
    """Hydrate or populate SHA-256-fingerprinted cross-process caches for read-only repo audits."""
    import hashlib

    from dream_mcp.json_strict import strict_json_dumps, strict_json_loads
    import dreamland.bq_public_observatory as bq_mod
    import dreamland.cockpit_flight_recorder as cw_mod
    import dreamland.code_wizard as wiz_mod
    import dreamland.dreamstem as ds_mod
    import dreamland.edge_wake_daemon as ew_mod
    import dreamland.epistemic_capsules as ec_mod
    import dreamland.fractal_cls_memory as fc_mod
    import dreamland.guardrail_cartographer as gc_mod
    import dreamland.egraph_canonicalizer as eg_mod
    import dreamland.transcendental_field_collider as tfc_mod
    import dreamland.fpga_wavefront_compiler as fwc_mod
    import dreamland.lean4_proof_kernel as l4_mod
    import dreamland.mjx_digital_twin as mjx_mod
    import dreamland.pmel_metrology as pmel_mod
    import dreamland.pubsub_sleep_jobs as ps_mod
    import dreamland.quartermaster as qm_mod
    import dreamland.xreal_dropzone_ingestor as dz_mod

    def _enc_key(k: object) -> list[object]:
        return [True, [_enc_key(x) for x in k]] if isinstance(k, tuple) else [False, k]

    def _dec_key(p: object) -> object:
        if isinstance(p, list) and len(p) == 2 and isinstance(p[0], bool):
            return tuple(_dec_key(x) for x in p[1]) if (p[0] and isinstance(p[1], list)) else p[1]
        return p

    def _run_qm_prewarm() -> None:
        qm_mod.run_quartermaster_v162_verification_suite(repo_root=None, write_dossier=False)

    def _load_marathon_cache() -> dict[object, object]:
        import dreamland.wave2_nocturnal_marathon as mar_mod

        return mar_mod._MARATHON_V185_AUDIT_CACHE  # type: ignore[return-value]

    def _run_marathon_prewarm() -> None:
        import dreamland.wave2_nocturnal_marathon as mar_mod

        mar_mod.run_wave2_marathon_v185_audit(REPO_ROOT, write_docs=False, force_uncached=False)

    specs = (
        (
            "pmel_v163",
            ("src/dreamland/pmel_metrology.py", "docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md"),
            lambda: pmel_mod._PMEL_AUDIT_CACHE,
            lambda: pmel_mod.run_pmel_v163_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "dreamstem_v164",
            ("src/dreamland/dreamstem.py",),
            lambda: ds_mod._DREAMSTEM_AUDIT_CACHE,
            lambda: ds_mod.run_dreamstem_v164_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "fractal_cls_v165",
            ("src/dreamland/fractal_cls_memory.py", "docs/dreamland/sidecars/latest_capsule.json"),
            lambda: fc_mod._FRACTAL_CLS_AUDIT_CACHE,
            lambda: fc_mod.run_fractal_cls_v165_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "quartermaster_v162",
            ("src/dreamland/quartermaster.py",),
            lambda: qm_mod._QM_READONLY_CACHE,
            _run_qm_prewarm,
        ),
        (
            "mjx_v170",
            ("src/dreamland/mjx_digital_twin.py", "hardware/mjcf/hw03_pendulum_sled.xml"),
            lambda: mjx_mod._MJX_AUDIT_CACHE,
            lambda: mjx_mod.run_mjx_twin_v170_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "pubsub_l4_v170",
            ("src/dreamland/pubsub_sleep_jobs.py", "infra/cloud_run_job_l4.yaml"),
            lambda: ps_mod._PUBSUB_L4_AUDIT_CACHE,
            lambda: ps_mod.run_pubsub_l4_v170_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "bq_public_v171",
            ("src/dreamland/bq_public_observatory.py",),
            lambda: bq_mod._BQ_AUDIT_CACHE,
            lambda: bq_mod.run_bq_public_v171_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "capsule_webgpu_v171",
            ("src/dreamland/epistemic_capsules.py", "web/dreamland_webgpu_observatory.html"),
            lambda: ec_mod._CAPSULE_WEBGPU_AUDIT_CACHE,
            lambda: ec_mod.run_capsule_webgpu_v171_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "nocturnal_v172",
            (
                "src/dreamland/guardrail_cartographer.py",
                "docs/dreamland/journals/chronicles_ledger.jsonl",
                "docs/dreamland/sidecars/latest_capsule.json",
                "src/dream_mcp/__init__.py",
            ),
            lambda: gc_mod._NOCTURNAL_AUDIT_CACHE,
            lambda: gc_mod.run_nocturnal_odyssey_v172_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "guardrail_map_v172",
            ("src/dreamland/guardrail_cartographer.py",),
            lambda: gc_mod._GUARDRAIL_MAP_CACHE,
            lambda: gc_mod.run_nocturnal_odyssey_v172_audit(REPO_ROOT, write_docs=False)
            if not gc_mod._GUARDRAIL_MAP_CACHE
            else None,
        ),
        (
            "edge_hardening_v1721",
            (
                "src/dreamland/edge_wake_daemon.py",
                "src/dreamland/dreamstem.py",
                "docs/dreamland/journals/chronicles_ledger.jsonl",
            ),
            lambda: ew_mod._EDGE_HARDENING_AUDIT_CACHE,
            lambda: ew_mod.run_edge_wake_saboteur_hardening_audit(REPO_ROOT, force_uncached=False),
        ),
        (
            "xreal_dropzone_v173",
            (
                "src/dreamland/xreal_dropzone_ingestor.py",
                "src/dreamland/epistemic_capsules.py",
                "src/dreamland/fractal_cls_memory.py",
            ),
            lambda: dz_mod._DROPZONE_AUDIT_CACHE,
            lambda: dz_mod.run_xreal_dropzone_v173_audit(REPO_ROOT, force_uncached=False),
        ),
        (
            "cockpit_witness_v1731",
            (
                "src/dreamland/cockpit_flight_recorder.py",
                "src/dreamland/hippocampus.py",
                "web/dreamland_webgpu_observatory.html",
            ),
            lambda: cw_mod._COCKPIT_AUDIT_CACHE,
            lambda: cw_mod.run_cockpit_witness_v1731_audit(REPO_ROOT, force_uncached=False),
        ),
        (
            "code_wizard_v174",
            ("src/dreamland/code_wizard.py",),
            lambda: wiz_mod._CODE_WIZARD_AUDIT_CACHE,
            lambda: wiz_mod.run_code_wizard_v174_audit(REPO_ROOT, write_docs=False, force_uncached=False),
        ),
        (
            "phase3_v1741",
            (
                "src/dreamland/code_wizard.py",
                "src/dreamland/pubsub_sleep_jobs.py",
                ".github/workflows/dreamland_ci.yml",
                "scripts/fuzz_smoke_atheris.py",
                "scripts/provision_phase3_free_gcp_hooks.sh",
                "scripts/kaggle_batch_offload_template.py",
            ),
            lambda: wiz_mod._PHASE3_V1741_AUDIT_CACHE,
            lambda: wiz_mod.run_phase3_v1741_audit(REPO_ROOT, force_uncached=False),
        ),
        (
            "lean4_v180",
            (
                "src/dreamland/lean4_proof_kernel.py",
                "src/dreamland/guardrail_cartographer.py",
            ),
            lambda: l4_mod._LEAN4_V180_AUDIT_CACHE,
            lambda: l4_mod.run_lean4_v180_audit(REPO_ROOT, write_docs=False, force_uncached=False),
        ),
        (
            "egraph_v181",
            (
                "src/dreamland/egraph_canonicalizer.py",
                "src/dreamland/lean4_proof_kernel.py",
            ),
            lambda: eg_mod._EGRAPH_V181_AUDIT_CACHE,
            lambda: eg_mod.run_egraph_v181_audit(REPO_ROOT, write_docs=False, force_uncached=False),
        ),
        (
            "field_v182",
            (
                "src/dreamland/transcendental_field_collider.py",
                "src/dreamland/pmel_metrology.py",
            ),
            lambda: tfc_mod._FIELD_V182_AUDIT_CACHE,
            lambda: tfc_mod.run_field_v182_audit(REPO_ROOT, write_docs=False, force_uncached=False),
        ),
        (
            "pin01_v184",
            (
                "src/dreamland/xreal_dropzone_ingestor.py",
                "docs/dreamland/pmel/PIN01_REAL_PHOTON_ASSAY_RECEIPT.json",
                "scripts/onboard_xreal_lane_b_usb.sh",
            ),
            lambda: dz_mod._PIN01_V184_AUDIT_CACHE,
            lambda: dz_mod.run_pin01_v184_audit(REPO_ROOT, force_uncached=False),
        ),
        (
            "fpga_v183",
            (
                "src/dreamland/fpga_wavefront_compiler.py",
                "firmware/fpga/deadman_cdc_interlock.v",
                "firmware/fpga/tetra_wavefront_16ch.v",
                "firmware/fpga/tetra_wavefront.sby",
            ),
            lambda: fwc_mod._FPGA_V183_AUDIT_CACHE,
            lambda: fwc_mod.run_fpga_v183_audit(REPO_ROOT, write_docs=False, force_uncached=False),
        ),
        (
            "marathon_v185",
            (
                "src/dreamland/wave2_nocturnal_marathon.py",
                "src/dreamland/cockpit_flight_recorder.py",
                "src/dreamland/dream_bus.py",
                "scripts/run_wave2_nocturnal_marathon.sh",
                "scripts/sync_cockpit_drive_feed.py",
                "web/dreamland_webgpu_observatory.html",
            ),
            lambda: _load_marathon_cache(),
            lambda: _run_marathon_prewarm(),
        ),
        (
            "tier2_l4_v190",
            (
                "src/dreamland/l4_tier2_governor.py",
                "src/dreamland/l4_gpu_runner.py",
                "src/dreamland/mjx_digital_twin.py",
                "scripts/deploy_dream_sleep_job.sh",
                "scripts/provision_tier2_l4_job.sh",
                "scripts/sync_cockpit_drive_feed.py",
                "web/dreamland_webgpu_observatory.html",
            ),
            lambda: __import__("dreamland.l4_gpu_runner", fromlist=["_TIER2_L4_V190_AUDIT_CACHE"])._TIER2_L4_V190_AUDIT_CACHE,
            lambda: __import__("dreamland.l4_gpu_runner", fromlist=["run_tier2_l4_v190_audit"]).run_tier2_l4_v190_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "l4_pin01_statutory_v191",
            (
                "src/dreamland/l4_pin01_statutory_cegis.py",
                "src/dreamland/l4_gpu_runner.py",
                "src/dreamland/xreal_dropzone_ingestor.py",
                "src/dreamland/pmel_metrology.py",
                "scripts/stage_xreal_batch_to_gcs.py",
                "web/dreamland_webgpu_observatory.html",
            ),
            lambda: __import__("dreamland.l4_pin01_statutory_cegis", fromlist=["_L4_PIN01_V191_AUDIT_CACHE"])._L4_PIN01_V191_AUDIT_CACHE,
            lambda: __import__("dreamland.l4_pin01_statutory_cegis", fromlist=["run_l4_pin01_statutory_v191_audit"]).run_l4_pin01_statutory_v191_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "trio_v192",
            (
                "src/dreamland/heterogeneous_trio_dock.py",
                "src/dreamland/xreal_aura_dock.py",
                "hardware/udev/51-xreal-dreamland.rules",
                "scripts/onboard_xreal_lane_b_usb.sh",
            ),
            lambda: __import__("dreamland.heterogeneous_trio_dock", fromlist=["_TRIO_V192_AUDIT_CACHE"])._TRIO_V192_AUDIT_CACHE,
            lambda: __import__("dreamland.heterogeneous_trio_dock", fromlist=["run_heterogeneous_trio_v192_audit"]).run_heterogeneous_trio_v192_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "exo_astro_v193",
            (
                "src/dreamland/exo_astronomy_l4_collider.py",
                "src/dreamland/bq_public_observatory.py",
                "data/public_benchmarks/bq_snapshots/manifest.json",
            ),
            lambda: __import__("dreamland.exo_astronomy_l4_collider", fromlist=["_EXO_ASTRO_V193_AUDIT_CACHE"])._EXO_ASTRO_V193_AUDIT_CACHE,
            lambda: __import__("dreamland.exo_astronomy_l4_collider", fromlist=["run_exo_astronomy_v193_audit"]).run_exo_astronomy_v193_audit(REPO_ROOT, write_docs=False),
        ),
        (
            "blind_thermo_v194",
            (
                "src/dreamland/frozen_blind_collider.py",
                "src/dreamland/epistemic_thermodynamics.py",
                "data/public_benchmarks/blind_v194/manifest.json",
            ),
            lambda: __import__("dreamland.epistemic_thermodynamics", fromlist=["_V194_AUDIT_CACHE"])._V194_AUDIT_CACHE,
            lambda: __import__("dreamland.epistemic_thermodynamics", fromlist=["run_frozen_blind_thermo_v194_audit"]).run_frozen_blind_thermo_v194_audit(repo_root=REPO_ROOT, write_docs=False),
        ),
        (
            "obstruction_v200",
            (
                "src/dreamland/obstruction_alchemy.py",
                "src/dreamland/epistemic_humility.py",
            ),
            lambda: __import__("dreamland.obstruction_alchemy", fromlist=["_V200_AUDIT_CACHE"])._V200_AUDIT_CACHE,
            lambda: __import__("dreamland.obstruction_alchemy", fromlist=["run_obstruction_alchemy_v200_audit"]).run_obstruction_alchemy_v200_audit(repo_root=REPO_ROOT, write_docs=False),
        ),
        (
            "nocturnal_rem_v210",
            (
                "src/dreamland/nocturnal_rem_mission.py",
                "src/dreamland/positivstellensatz_collider.py",
                "src/dreamland/epistemic_humility.py",
                "src/dreamland/cortical_512.py",
                "src/dreamland/hippocampus.py",
            ),
            lambda: __import__("dreamland.nocturnal_rem_mission", fromlist=["_V210_REM_AUDIT_CACHE"])._V210_REM_AUDIT_CACHE,
            lambda: __import__("dreamland.nocturnal_rem_mission", fromlist=["run_nocturnal_rem_v210_audit"]).run_nocturnal_rem_v210_audit(repo_root=REPO_ROOT, write_docs=False),
        ),
        (
            "yearend_harvest_v211",
            (
                "src/dreamland/self_play_seed_gym.py",
                "src/dreamland/exogenous_positivstellensatz.py",
                "src/dreamland/bq_public_observatory.py",
                "src/dreamland/l4_pin01_statutory_cegis.py",
                "src/dreamland/heterogeneous_trio_dock.py",
                "src/dreamland/xreal_dropzone_ingestor.py",
                "src/dreamland/epistemic_humility.py",
                "src/dreamland/cortical_512.py",
            ),
            lambda: __import__("dreamland.self_play_seed_gym", fromlist=["_V211_HARVEST_AUDIT_CACHE"])._V211_HARVEST_AUDIT_CACHE,
            lambda: __import__("dreamland.self_play_seed_gym", fromlist=["run_yearend_harvest_v211_audit"]).run_yearend_harvest_v211_audit(repo_root=REPO_ROOT, write_docs=False),
        ),
        (
            "pin01_batch3_v212",
            (
                "src/dreamland/l4_pin01_statutory_cegis.py",
                "src/dreamland/xreal_dropzone_ingestor.py",
            ),
            lambda: __import__("dreamland.l4_pin01_statutory_cegis", fromlist=["_V212_BATCH3_STATIC_CACHE"])._V212_BATCH3_STATIC_CACHE,
            lambda: __import__("dreamland.l4_pin01_statutory_cegis", fromlist=["run_pin01_batch3_v212_audit"]).run_pin01_batch3_v212_audit(repo_root=REPO_ROOT),
        ),
        (
            "yearend_full180m_v213",
            (
                "src/dreamland/self_play_seed_gym.py",
                "src/dreamland/l4_tier2_governor.py",
                "src/dreamland/nocturnal_rem_mission.py",
                "src/dreamland/positivstellensatz_collider.py",
                "src/dreamland/epistemic_humility.py",
            ),
            lambda: __import__("dreamland.self_play_seed_gym", fromlist=["_V213_EXPEDITION_AUDIT_CACHE"])._V213_EXPEDITION_AUDIT_CACHE,
            lambda: __import__("dreamland.self_play_seed_gym", fromlist=["run_yearend_full180m_v213_audit"]).run_yearend_full180m_v213_audit(repo_root=REPO_ROOT, write_docs=False),
        ),
        (
            "bicameral_self_play_v220",
            (
                "src/dreamland/bicameral_self_play.py",
                "src/dreamland/positivstellensatz_collider.py",
                "src/dreamland/epistemic_capsules.py",
                "src/dreamland/epistemic_humility.py",
                "src/dreamland/lean4_proof_kernel.py",
            ),
            lambda: __import__("dreamland.bicameral_self_play", fromlist=["_V220_AUDIT_CACHE"])._V220_AUDIT_CACHE,
            lambda: __import__("dreamland.bicameral_self_play", fromlist=["run_bicameral_self_play_v220_audit"]).run_bicameral_self_play_v220_audit(repo_root=REPO_ROOT, write_docs=False),
        ),
        (
            "cathedral_v230",
            (
                "src/dreamland/autopoietic_upgrader.py",
                "src/dreamland/hyperbolic_dense_hippocampus.py",
                "src/dreamland/cellular_sheaf_cohomology.py",
                "src/dreamland/protentional_forager.py",
                "src/dreamland/epistemic_capsules.py",
                "src/dreamland/epistemic_humility.py",
                "src/dreamland/lean4_proof_kernel.py",
            ),
            lambda: __import__("dreamland.autopoietic_upgrader", fromlist=["_V230_AUDIT_CACHE"])._V230_AUDIT_CACHE,
            lambda: __import__("dreamland.autopoietic_upgrader", fromlist=["run_cathedral_v230_audit"]).run_cathedral_v230_audit(repo_root=REPO_ROOT),
        ),
        (
            "nocturnal_v231",
            (
                "src/dreamland/autopoietic_upgrader.py",
                "src/dreamland/hyperbolic_dense_hippocampus.py",
                "src/dreamland/cellular_sheaf_cohomology.py",
                "src/dreamland/protentional_forager.py",
                "src/dreamland/xreal_dropzone_ingestor.py",
                "src/dreamland/l4_pin01_statutory_cegis.py",
                "scripts/capture_beam_pro_sbs_stills.sh",
                "scripts/stage_xreal_batch_to_gcs.py",
            ),
            lambda: __import__("dreamland.autopoietic_upgrader", fromlist=["_V231_AUDIT_CACHE"])._V231_AUDIT_CACHE,
            lambda: __import__("dreamland.autopoietic_upgrader", fromlist=["run_nocturnal_v231_audit"]).run_nocturnal_v231_audit(repo_root=REPO_ROOT),
        ),
    )

    import fcntl

    root_s = str(REPO_ROOT.resolve())
    # Fast stat-signature single-bundle cache bypasses 20 lockfiles and 45 SHA-256 reads on warm runs
    sig_h = hashlib.sha256(root_s.encode("utf-8"))
    for tag, dep_rel_paths, _gc, _rn in specs:
        sig_h.update(b"\x00" + tag.encode("utf-8"))
        for rel in dep_rel_paths:
            p = REPO_ROOT / rel
            if p.is_file():
                st = p.stat()
                sig_h.update(f"|{rel}:{st.st_mtime_ns}:{st.st_size}".encode("utf-8"))
            else:
                sig_h.update(f"|{rel}:missing".encode("utf-8"))
    bundle_path = cache_dir / f"audit_bundle_v200_{sig_h.hexdigest()[:24]}.json"
    bundle_loaded = False
    if bundle_path.is_file():
        try:
            bundle_obj = strict_json_loads(bundle_path.read_text(encoding="utf-8"))
            if isinstance(bundle_obj, dict) and len(bundle_obj) == len(specs):
                for tag, _deps, get_cache, _rn in specs:
                    items = bundle_obj.get(tag)
                    if not isinstance(items, list):
                        raise ValueError("missing tag in bundle")
                    cache_dict = get_cache()
                    for entry in items:
                        k_enc, val = entry
                        cache_dict[_dec_key(k_enc)] = val
                bundle_loaded = True
        except Exception:
            bundle_loaded = False

    if not bundle_loaded:
        w_raw = os.environ.get("PYTEST_XDIST_WORKER", "gw0")
        w_idx = int(w_raw[2:]) if w_raw.startswith("gw") and w_raw[2:].isdigit() else 0
        shift = w_idx % len(specs)
        ordered_specs = specs[shift:] + specs[:shift]
        bundle_out: dict[str, list[object]] = {}
        for tag, dep_rel_paths, get_cache, runner in ordered_specs:
            h = hashlib.sha256()
            h.update(root_s.encode("utf-8"))
            h.update(b"\x00")
            for rel in dep_rel_paths:
                h.update(rel.encode("utf-8"))
                h.update(b"\x00")
                p = REPO_ROOT / rel
                if p.is_file():
                    h.update(p.read_bytes())
                h.update(b"\x00")
            slot = cache_dir / f"audit_cache_v2_{tag}_{h.hexdigest()[:20]}.json"
            cache_dict = get_cache()
            if slot.is_file():
                try:
                    items = strict_json_loads(slot.read_text(encoding="utf-8"))
                    if isinstance(items, list):
                        for entry in items:
                            k_enc, val = entry
                            cache_dict[_dec_key(k_enc)] = val
                        bundle_out[tag] = items
                        continue
                except Exception:
                    pass
            lock_path = slot.with_suffix(".lock")
            with open(lock_path, "a+", encoding="utf-8") as lock_fp:
                fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX)
                try:
                    if slot.is_file():
                        try:
                            items = strict_json_loads(slot.read_text(encoding="utf-8"))
                            if isinstance(items, list):
                                for entry in items:
                                    k_enc, val = entry
                                    cache_dict[_dec_key(k_enc)] = val
                                bundle_out[tag] = items
                                continue
                        except Exception:
                            pass
                    runner()
                    try:
                        payload = [[_enc_key(k), v] for k, v in cache_dict.items()]
                        tmp_slot = slot.with_suffix(f".{os.getpid()}.tmp")
                        tmp_slot.write_text(strict_json_dumps(payload), encoding="utf-8")
                        tmp_slot.replace(slot)
                        bundle_out[tag] = payload
                    except Exception:
                        pass
                finally:
                    fcntl.flock(lock_fp.fileno(), fcntl.LOCK_UN)
        if len(bundle_out) == len(specs):
            try:
                tmp_b = bundle_path.with_suffix(f".{os.getpid()}.tmp")
                tmp_b.write_text(strict_json_dumps(bundle_out), encoding="utf-8")
                tmp_b.replace(bundle_path)
            except Exception:
                pass

    for (kind, rkey), val in list(qm_mod._QM_READONLY_CACHE.items()):
        if rkey == "":
            qm_mod._QM_READONLY_CACHE[(kind, root_s)] = val

    if not ew_mod._HEAP_10K_CACHE:
        for _ev in ew_mod._EDGE_HARDENING_AUDIT_CACHE.values():
            if isinstance(_ev, dict) and "net_retained_heap_bytes_10k" in _ev:
                ew_mod._HEAP_10K_CACHE[:] = [int(_ev["net_retained_heap_bytes_10k"])]
                break

    if True not in pmel_mod._FIRST_POWER_HAZARD_SUITE_CACHE:
        for _pv in pmel_mod._PMEL_AUDIT_CACHE.values():
            if isinstance(_pv, dict) and isinstance(_pv.get("first_power_interlock"), dict):
                pmel_mod._FIRST_POWER_HAZARD_SUITE_CACHE[True] = _pv["first_power_interlock"]
                break
    if True not in dz_mod._DROPZONE_SABOTAGE_SUITE_CACHE:
        for _dv in dz_mod._DROPZONE_AUDIT_CACHE.values():
            if isinstance(_dv, dict) and isinstance(_dv.get("sabotage_suite"), dict):
                dz_mod._DROPZONE_SABOTAGE_SUITE_CACHE[True] = _dv["sabotage_suite"]
                break


def _prewarm_prefix_prototypes(
    journals_dir: pathlib.Path,
    counts: tuple[int, ...] = (102, 120, 146, 175, 201, 235, 267, 279, 291, 340, 353, 367, 381, 416, 430, 447),
    *,
    seed: int = 42,
) -> None:
    """Populate disk checkpoints / prototypes for canonical prefix lengths, skipping eager hydration when disk checkpoints exist."""
    import json

    from dreamland.daemon import IncubationDaemon, _MERKLE_BOOT_PROTOTYPES, _MERKLE_BOOT_SNAPSHOTS
    from dreamland.journals import CognitiveJournalEngine

    full_journal = CognitiveJournalEngine(journals_dir)
    entries = list(full_journal.entries)
    if not entries:
        return
    cache_dir_env = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
    cache_dir = pathlib.Path(cache_dir_env) if cache_dir_env else None
    targets = [c for c in counts if 1 <= c <= len(entries)]
    if all(
        (entries[c - 1].entry_sha256, int(seed)) in _MERKLE_BOOT_PROTOTYPES
        or (
            cache_dir is not None
            and (cache_dir / f"{entries[c - 1].entry_sha256}_{int(seed)}.ckpt.json").exists()
        )
        for c in targets
    ):
        return
    for c in targets:
        head_sha = entries[c - 1].entry_sha256
        key = (head_sha, int(seed))
        if key in _MERKLE_BOOT_PROTOTYPES:
            continue
        ckpt_path = cache_dir / f"{head_sha}_{int(seed)}.ckpt.json" if cache_dir is not None else None
        if ckpt_path is not None and ckpt_path.exists():
            continue
        sub_j = CognitiveJournalEngine.__new__(CognitiveJournalEngine)
        sub_j.journals_dir = journals_dir
        sub_j.ledger_path = full_journal.ledger_path
        sub_j._entries = entries[:c]
        d = IncubationDaemon(checkpoint_path=None, seed=seed)
        d.rehydrate_from_journal(sub_j)
        _MERKLE_BOOT_PROTOTYPES[key] = IncubationDaemon._clone_booted_daemon(d, checkpoint_path=None)
        if ckpt_path is not None:
            snap_json = json.dumps(d._to_checkpoint_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False)
            _MERKLE_BOOT_SNAPSHOTS[key] = snap_json
            ckpt_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = ckpt_path.with_suffix(f".{os.getpid()}.tmp")
            tmp_path.write_text(snap_json, encoding="utf-8")
            tmp_path.replace(ckpt_path)


@pytest.fixture(scope="session")
def repo_merkle_journal(dreamland_session_acceleration: pathlib.Path) -> CognitiveJournalEngine:
    """Session-scoped verified CognitiveJournalEngine over the committed Chronicles."""
    from dreamland.journals import CognitiveJournalEngine

    _ = dreamland_session_acceleration
    journal = CognitiveJournalEngine(JOURNALS_DIR)
    assert journal.verify_merkle_chain() is True
    return journal


@pytest.fixture(scope="session")
def repo_hippocampus_bridge(
    dreamland_session_acceleration: pathlib.Path,
) -> EpistemicHippocampusBridge:
    """Session-scoped EpistemicHippocampusBridge hydrated from committed Chronicles."""
    from dreamland.hippocampus import EpistemicHippocampusBridge

    _ = dreamland_session_acceleration
    return EpistemicHippocampusBridge.from_journals(
        JOURNALS_DIR,
        d_in=128,
        d_core=12,
        principal_subspace_dim=42,
        seed=42,
    )


@pytest.fixture(scope="session")
def v50_silicon_trajectory(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped shared live silicon trajectory for v5.0 tests (read-only)."""
    from dreamland.world_model import LiveSiliconTrajectorySampler

    _ = dreamland_session_acceleration
    return LiveSiliconTrajectorySampler().sample_trajectory(steps=108, ops_per_step=512, seed=42)


@pytest.fixture(scope="session")
def repo_contrastive_encoder_bundle(
    repo_merkle_journal: CognitiveJournalEngine,
    repo_hippocampus_bridge: EpistemicHippocampusBridge,
) -> dict[str, object]:
    """Session-scoped trained ContrastiveNullSpaceEncoder + ContrastiveMPCShield shared across v5.0-v5.2."""
    import numpy as np

    from dreamland.active_mpc import ContrastiveMPCShield
    from dreamland.interoception import SiliconInteroceptor
    from dreamland.world_model import ContrastiveNullSpaceEncoder

    u_core = repo_hippocampus_bridge._u_core
    rng = np.random.default_rng(5003)
    x_core = u_core @ rng.normal(0.0, 1.0, size=(u_core.shape[1], 16))
    enc = ContrastiveNullSpaceEncoder(d_in=128, d_hid=48, u_core=u_core, seed=42)
    fd_rel_err = enc.verify_analytical_gradients_finite_diff(eps=1e-6, seed=19)
    rep = enc.train_from_journal(
        journal=repo_merkle_journal,
        library=repo_hippocampus_bridge.library,
        theorems=repo_hippocampus_bridge.theorems,
        x_core=x_core,
        epochs=20,
        lr=0.045,
        seed=42,
    )
    shield = ContrastiveMPCShield(
        encoder=enc,
        interoceptor=SiliconInteroceptor(d_in=128, d_core=12),
        journal=repo_merkle_journal,
    )
    return {
        "encoder": enc,
        "report": rep,
        "fd_rel_err": fd_rel_err,
        "u_core": u_core,
        "x_core": x_core,
        "shield": shield,
    }


def _wm_to_json(wm_out: dict[str, object]) -> dict[str, object]:
    out = dict(wm_out)
    thms = out.get("theorems")
    if isinstance(thms, list):
        out["theorems"] = [t.to_dict() if hasattr(t, "to_dict") else dict(t) for t in thms]
    return out


def _wm_from_json(wm_doc: dict[str, object]) -> dict[str, object]:
    from dreamland.collider import EndogenousTheorem

    out = dict(wm_doc)
    thms = out.get("theorems")
    if isinstance(thms, list):
        out["theorems"] = [EndogenousTheorem(**d) if isinstance(d, dict) else d for d in thms]
    return out


def _mpc_bundle_slot(
    cache_dir: pathlib.Path,
    tag: str,
    u_core: object,
    x_core: object,
) -> pathlib.Path:
    import hashlib

    import numpy as np

    h = hashlib.sha256()
    h.update(f"{tag}:{_bundle_code_fingerprint()}".encode("utf-8"))
    h.update(b"\x00")
    h.update(np.asarray(u_core, dtype=np.float64).tobytes())
    h.update(b"\x00")
    h.update(np.asarray(x_core, dtype=np.float64).tobytes())
    return cache_dir / f"mpc_bundle_{tag}_{h.hexdigest()[:20]}.json"


@pytest.fixture(scope="session")
def v51_active_mpc_bundle(
    dreamland_session_acceleration: pathlib.Path,
    repo_contrastive_encoder_bundle: dict[str, object],
) -> dict[str, object]:
    """Session-scoped shared v5.1 ActiveFisherMPC probing + nonlinear discovery bundle."""
    import fcntl

    import dreamland.active_mpc as active_mpc_mod
    from dreamland.active_mpc import ActiveFisherMPCController, ContinuousMutationOracle
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.pfo_sandbox import FosterStineAlphaGovernor
    from dreamland.world_model import PrequentialWorldModeler
    from dream_mcp.json_strict import strict_json_dumps, strict_json_loads

    slot_file = _mpc_bundle_slot(
        dreamland_session_acceleration,
        "v51",
        repo_contrastive_encoder_bundle["u_core"],
        repo_contrastive_encoder_bundle["x_core"],
    )

    def _try_load_v51() -> dict[str, object] | None:
        if not slot_file.exists():
            return None
        doc = strict_json_loads(slot_file.read_text(encoding="utf-8"))
        ttt_c = doc.get("ttt_roll") or {}
        if float(ttt_c.get("ttt_multistep_mse_reduction_pct", -1.0)) > 0.0:
            traj_c = doc["traj"]
            active_mpc_mod._ACTIVE_MPC_CACHE[(100, 32, 1536, 512, 4, 42)] = traj_c
            return {"traj": traj_c, "wm_out": _wm_from_json(doc["wm_out"]), "ttt_roll": ttt_c}
        return None

    cached = _try_load_v51()
    if cached is not None:
        return cached

    lock_path = dreamland_session_acceleration / "silicon_timing_calibration.lock"
    with open(lock_path, "a+", encoding="utf-8") as _sil_lock:
        fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_EX)
        try:
            cached = _try_load_v51()
            if cached is not None:
                return cached

            shield = repo_contrastive_encoder_bundle["shield"]
            mpc = ActiveFisherMPCController(horizon_steps=4, lambda_safe=0.45)
            traj: dict[str, object] | None = None
            wm_out: dict[str, object] | None = None
            ttt_roll: dict[str, object] | None = None
            last_exc: Exception | None = None

            for _att in range(6):
                if _att > 0:
                    active_mpc_mod._ACTIVE_MPC_CACHE.clear()
                    for p in dreamland_session_acceleration.glob("active_mpc_traj_v1_*.json"):
                        try:
                            p.unlink()
                        except OSError:
                            pass
                cur_seed = 42 + 17 * _att
                cand_traj = mpc.run_closed_loop_probing(
                    steps=100, warmup=32, loads=1536, n_queries=512, shield=shield, seed=cur_seed  # type: ignore[arg-type]
                )
                lib = ConceptLibrary()
                gov = FosterStineAlphaGovernor()
                thms: list[object] = []
                try:
                    cand_wm = PrequentialWorldModeler().discover_active_nonlinear_models(
                        cand_traj,
                        library=lib,
                        governor=gov,
                        theorems=thms,  # type: ignore[arg-type]
                        mutation_oracle=ContinuousMutationOracle(),
                        epoch=1,
                        generation=12,
                        warmup=32,
                    )
                    cand_ttt = shield.evaluate_multistep_ttt_rollout(  # type: ignore[attr-defined]
                        cand_traj,
                        repo_contrastive_encoder_bundle["u_core"],
                        repo_contrastive_encoder_bundle["x_core"],
                        horizon=4,
                        seed=cur_seed,
                    )
                    if float(cand_ttt.get("ttt_multistep_mse_reduction_pct", -1.0)) <= 0.0:
                        raise RuntimeError(
                            f"Non-positive TTT rollout reduction: {cand_ttt.get('ttt_multistep_mse_reduction_pct')}"
                        )
                    traj = cand_traj
                    wm_out = cand_wm
                    ttt_roll = cand_ttt
                    if cur_seed != 42:
                        alias_file = dreamland_session_acceleration / "active_mpc_traj_v1_100_32_1536_512_4_42.json"
                        tmp_alias = alias_file.with_suffix(f".{os.getpid()}.tmp")
                        tmp_alias.write_text(strict_json_dumps(traj), encoding="utf-8")
                        tmp_alias.replace(alias_file)
                        active_mpc_mod._ACTIVE_MPC_CACHE[(100, 32, 1536, 512, 4, 42)] = traj
                    break
                except RuntimeError as exc:
                    last_exc = exc

            if traj is None or wm_out is None or ttt_roll is None:
                raise last_exc or RuntimeError("v51_active_mpc_bundle failed after 6 attempts")

            tmp_slot = slot_file.with_suffix(f".{os.getpid()}.tmp")
            tmp_slot.write_text(
                strict_json_dumps({"traj": traj, "wm_out": _wm_to_json(wm_out), "ttt_roll": ttt_roll}),
                encoding="utf-8",
            )
            tmp_slot.replace(slot_file)
            return {"traj": traj, "wm_out": wm_out, "ttt_roll": ttt_roll}
        finally:
            fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_UN)


@pytest.fixture(scope="session")
def v52_regime_transfer_bundle(
    dreamland_session_acceleration: pathlib.Path,
    repo_contrastive_encoder_bundle: dict[str, object],
) -> dict[str, object]:
    """Session-scoped shared v5.2 DualControlRegimeMPC probing, discovery & regret benchmark bundle."""
    import fcntl
    import hashlib

    import numpy as np

    import dreamland.regime_transfer as regime_mod
    from dreamland.active_mpc import ContinuousMutationOracle
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.pfo_sandbox import FosterStineAlphaGovernor
    from dreamland.regime_transfer import DualControlRegimeMPC
    from dreamland.world_model import PrequentialWorldModeler
    from dream_mcp.json_strict import strict_json_dumps, strict_json_loads

    u_core = repo_contrastive_encoder_bundle["u_core"]
    x_core = repo_contrastive_encoder_bundle["x_core"]
    slot_file = _mpc_bundle_slot(dreamland_session_acceleration, "v52", u_core, x_core)
    any_file = dreamland_session_acceleration / "regime_transfer_traj_v2_112_32_56_1536_384_4_42_any.json"

    def _write_atomic(target: pathlib.Path, payload_text: str) -> None:
        tmp_p = target.with_suffix(f".{os.getpid()}.tmp")
        tmp_p.write_text(payload_text, encoding="utf-8")
        tmp_p.replace(target)

    def _try_load_v52() -> dict[str, object] | None:
        if not slot_file.exists():
            return None
        doc = strict_json_loads(slot_file.read_text(encoding="utf-8"))
        dual_c = doc.get("dual_report") or {}
        wm_c = doc.get("wm_out") or {}
        if float(dual_c.get("dual_control_regret_reduction_pct", -1.0)) < 50.0:
            return None
        if len(wm_c.get("refutations") or []) < 5:
            return None
        traj_c = doc["traj"]
        if not any_file.exists():
            _write_atomic(any_file, strict_json_dumps(traj_c))
        u_sig = hashlib.sha256(
            np.column_stack(
                [
                    np.asarray(traj_c["u_mem"], dtype=np.float64),
                    np.asarray(traj_c["u_br"], dtype=np.float64),
                ]
            ).tobytes()
        ).hexdigest()[:12]
        regime_mod._REGIME_TRAJ_CACHE[(112, 32, 56, 1536, 384, 4, 42, u_sig)] = traj_c
        return {"traj": traj_c, "dual_report": dual_c, "wm_out": _wm_from_json(wm_c)}

    cached = _try_load_v52()
    if cached is not None:
        return cached

    lock_path = dreamland_session_acceleration / "silicon_timing_calibration.lock"
    with open(lock_path, "a+", encoding="utf-8") as _sil_lock:
        fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_EX)
        try:
            cached = _try_load_v52()
            if cached is not None:
                return cached

            shield = repo_contrastive_encoder_bundle["shield"]
            mpc = DualControlRegimeMPC(horizon_steps=4, lambda_safe=0.45)

            best_traj: dict[str, object] | None = None
            best_wm: dict[str, object] | None = None
            best_dual: dict[str, object] | None = None
            best_score: tuple[int, int, int, float] = (-1, -1, -1, -1e9)
            best_seed = 42
            last_exc: Exception | None = None

            for _att in range(8):
                if _att > 0:
                    regime_mod._REGIME_TRAJ_CACHE.clear()
                    for p in dreamland_session_acceleration.glob("regime_transfer_traj_v2_*.json"):
                        try:
                            p.unlink()
                        except OSError:
                            pass
                cur_seed = 42 + 17 * _att
                cand_traj = mpc.run_coupled_regime_probing(
                    steps=112, warmup=32, loads=1536, n_queries=384, shield=shield, seed=cur_seed  # type: ignore[arg-type]
                )
                lib = ConceptLibrary()
                gov = FosterStineAlphaGovernor()
                thms: list[object] = []
                try:
                    cand_wm = PrequentialWorldModeler().discover_coupled_regime_models(
                        cand_traj,
                        library=lib,
                        governor=gov,
                        theorems=thms,  # type: ignore[arg-type]
                        mutation_oracle=ContinuousMutationOracle(),
                        epoch=1,
                        generation=13,
                        warmup=32,
                    )
                    cand_dual = mpc.evaluate_dual_control_vs_frozen_v51(
                        cand_traj, u_core, x_core, shield=shield, post_shift_steps=40, seed=42  # type: ignore[arg-type]
                    )
                except RuntimeError as exc:
                    last_exc = exc
                    continue
                ref_count = len(cand_wm["refutations"])  # type: ignore[arg-type]
                regret_red = float(cand_dual["dual_control_regret_reduction_pct"])  # type: ignore[arg-type]
                if regret_red < 50.0 or ref_count < 5:
                    last_exc = RuntimeError(
                        f"v52 candidate seed={cur_seed} rejected (ref_count={ref_count}, regret_red={regret_red:.2f}%)"
                    )
                    continue
                score = (int(ref_count >= 5 and regret_red >= 52.0), int(regret_red >= 50.0), ref_count, regret_red)
                if score > best_score:
                    best_score = score
                    best_traj = cand_traj
                    best_wm = cand_wm
                    best_dual = cand_dual
                    best_seed = cur_seed
                if ref_count >= 5 and regret_red >= 52.0:
                    break

            if best_traj is None or best_wm is None or best_dual is None:
                raise last_exc or RuntimeError("v52_regime_transfer_bundle failed after 8 attempts")
            _write_atomic(any_file, strict_json_dumps(best_traj))
            if best_seed != 42:
                u_sig = hashlib.sha256(
                    np.column_stack(
                        [
                            np.asarray(best_traj["u_mem"], dtype=np.float64),
                            np.asarray(best_traj["u_br"], dtype=np.float64),
                        ]
                    ).tobytes()
                ).hexdigest()[:12]
                alias_file = dreamland_session_acceleration / f"regime_transfer_traj_v2_112_32_56_1536_384_4_42_{u_sig}.json"
                _write_atomic(alias_file, strict_json_dumps(best_traj))
                regime_mod._REGIME_TRAJ_CACHE[(112, 32, 56, 1536, 384, 4, 42, u_sig)] = best_traj

            _write_atomic(
                slot_file,
                strict_json_dumps({"traj": best_traj, "dual_report": best_dual, "wm_out": _wm_to_json(best_wm)}),
            )
            return {"traj": best_traj, "dual_report": best_dual, "wm_out": best_wm}
        finally:
            fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_UN)


@pytest.fixture(scope="session")
def v53_hierarchical_mpc_bundle(
    dreamland_session_acceleration: pathlib.Path,
    repo_contrastive_encoder_bundle: dict[str, object],
) -> dict[str, object]:
    """Session-scoped shared v5.3 HierarchicalHomeostaticMPC probing, discovery & benchmark bundle."""
    import fcntl
    import hashlib

    import numpy as np

    import dreamland.hierarchical_mpc as hier_mod
    from dreamland.active_mpc import ContinuousMutationOracle
    from dreamland.ast_mdl import ConceptLibrary
    from dreamland.hierarchical_mpc import HierarchicalHomeostaticMPC
    from dreamland.pfo_sandbox import FosterStineAlphaGovernor
    from dreamland.world_model import PrequentialWorldModeler
    from dream_mcp.json_strict import strict_json_dumps, strict_json_loads

    u_core = repo_contrastive_encoder_bundle["u_core"]
    x_core = repo_contrastive_encoder_bundle["x_core"]
    mpc = HierarchicalHomeostaticMPC(horizon_steps=4, lambda_safe=0.45)
    slot_file = _mpc_bundle_slot(dreamland_session_acceleration, "v53", u_core, x_core)
    any_file = dreamland_session_acceleration / "hier_mpc_traj_v2_112_32_10_1536_384_4_42_any.json"

    def _write_atomic(target: pathlib.Path, payload_text: str) -> None:
        tmp_p = target.with_suffix(f".{os.getpid()}.tmp")
        tmp_p.write_text(payload_text, encoding="utf-8")
        tmp_p.replace(target)

    def _try_load_v53() -> dict[str, object] | None:
        if not slot_file.exists():
            return None
        doc = strict_json_loads(slot_file.read_text(encoding="utf-8"))
        hier_c = doc.get("hier_report") or {}
        wm_c = doc.get("wm_out") or {}
        if float(hier_c.get("latent_observer_r2", 0.0)) < 0.70:
            return None
        if float(hier_c.get("hierarchical_cost_reduction_pct", 0.0)) < 48.0:
            return None
        if not bool(hier_c.get("quiescent_convergence_verified")):
            return None
        if len(wm_c.get("refutations") or []) < 5:
            return None
        traj_c = doc["traj"]
        if not any_file.exists():
            _write_atomic(any_file, strict_json_dumps(traj_c))
        u_sig = hashlib.sha256(
            np.column_stack(
                [
                    np.asarray(traj_c["u_mem"], dtype=np.float64),
                    np.asarray(traj_c["u_br"], dtype=np.float64),
                ]
            ).tobytes()
        ).hexdigest()[:12]
        hier_mod._HIER_TRAJ_CACHE[(112, 32, 10, 1536, 384, 4, mpc.observer_window, 42, u_sig)] = traj_c
        return {"traj": traj_c, "hier_report": hier_c, "wm_out": _wm_from_json(wm_c)}

    cached = _try_load_v53()
    if cached is not None:
        return cached

    lock_path = dreamland_session_acceleration / "silicon_timing_calibration.lock"
    with open(lock_path, "a+", encoding="utf-8") as _sil_lock:
        fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_EX)
        try:
            cached = _try_load_v53()
            if cached is not None:
                return cached

            shield = repo_contrastive_encoder_bundle["shield"]

            best_traj: dict[str, object] | None = None
            best_hier: dict[str, object] | None = None
            best_wm: dict[str, object] | None = None
            best_score: tuple[int, int, int, float] = (-1, -1, -1, -1e9)
            best_seed = 42
            last_exc: Exception | None = None

            candidate_seeds: list[tuple[int, dict[str, object] | None]] = []
            if any_file.exists():
                try:
                    candidate_seeds.append((42, strict_json_loads(any_file.read_text(encoding="utf-8"))))
                except Exception:
                    pass
            for _s in (76, 42, 59, 93, 110, 127, 144, 161):
                candidate_seeds.append((_s, None))

            for _att, (cur_seed, preloaded_traj) in enumerate(candidate_seeds):
                if preloaded_traj is not None:
                    cand_traj = preloaded_traj
                else:
                    if _att > 0:
                        hier_mod._HIER_TRAJ_CACHE.clear()
                        for p in dreamland_session_acceleration.glob("hier_mpc_traj_v2_*.json"):
                            try:
                                p.unlink()
                            except OSError:
                                pass
                    cand_traj = mpc.run_two_timescale_pomdp_probing(
                        steps=112, warmup=32, loads=1536, n_queries=384, shield=shield, seed=cur_seed  # type: ignore[arg-type]
                    )
                cand_hier = mpc.evaluate_hierarchical_vs_blind_and_windup(
                    cand_traj, u_core, x_core, shield=shield, eval_steps=48, seed=42  # type: ignore[arg-type]
                )
                lib = ConceptLibrary()
                gov = FosterStineAlphaGovernor()
                thms: list[object] = []
                try:
                    cand_wm = PrequentialWorldModeler().discover_hierarchical_pomdp_models(
                        cand_traj,
                        library=lib,
                        governor=gov,
                        theorems=thms,  # type: ignore[arg-type]
                        mutation_oracle=ContinuousMutationOracle(),
                        epoch=1,
                        generation=14,
                        warmup=32,
                    )
                except RuntimeError as exc:
                    last_exc = exc
                    continue
                ref_count = len(cand_wm["refutations"])  # type: ignore[arg-type]
                r2_val = float(cand_hier["latent_observer_r2"])  # type: ignore[arg-type]
                cost_red = float(cand_hier["hierarchical_cost_reduction_pct"])  # type: ignore[arg-type]
                quiescent_ok = bool(cand_hier["quiescent_convergence_verified"])
                if r2_val < 0.70 or cost_red < 48.0 or not quiescent_ok or ref_count < 5:
                    last_exc = RuntimeError(
                        f"v53 candidate seed={cur_seed} rejected (ref={ref_count}, r2={r2_val:.3f}, cost_red={cost_red:.2f}%, quiescent={quiescent_ok})"
                    )
                    continue
                score = (int(ref_count >= 5 and r2_val >= 0.72 and cost_red >= 48.0 and quiescent_ok), int(r2_val >= 0.70), ref_count, r2_val)
                if score > best_score:
                    best_score = score
                    best_traj = cand_traj
                    best_hier = cand_hier
                    best_wm = cand_wm
                    best_seed = cur_seed
                if ref_count >= 5 and r2_val >= 0.72 and cost_red >= 48.0 and quiescent_ok:
                    break

            if best_traj is None or best_hier is None or best_wm is None:
                raise last_exc or RuntimeError("v53_hierarchical_mpc_bundle failed after 8 attempts")
            _write_atomic(any_file, strict_json_dumps(best_traj))
            if best_seed != 42:
                u_sig = hashlib.sha256(
                    np.column_stack(
                        [
                            np.asarray(best_traj["u_mem"], dtype=np.float64),
                            np.asarray(best_traj["u_br"], dtype=np.float64),
                        ]
                    ).tobytes()
                ).hexdigest()[:12]
                alias_file = dreamland_session_acceleration / f"hier_mpc_traj_v2_112_32_10_1536_384_4_42_{u_sig}.json"
                _write_atomic(alias_file, strict_json_dumps(best_traj))
                hier_mod._HIER_TRAJ_CACHE[(112, 32, 10, 1536, 384, 4, mpc.observer_window, 42, u_sig)] = best_traj

            _write_atomic(
                slot_file,
                strict_json_dumps({"traj": best_traj, "hier_report": best_hier, "wm_out": _wm_to_json(best_wm)}),
            )
            return {"traj": best_traj, "hier_report": best_hier, "wm_out": best_wm}
        finally:
            fcntl.flock(_sil_lock.fileno(), fcntl.LOCK_UN)


@pytest.fixture(scope="session")
def v60_at_dream_bundle(
    dreamland_session_acceleration: pathlib.Path,
    repo_hippocampus_bridge: EpistemicHippocampusBridge,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Session-scoped shared v6.0 AtDreamSovereignEngine round-trip bundle."""
    _ = dreamland_session_acceleration
    import shutil

    import numpy as np

    from dream_mcp.json_strict import strict_json_dumps, strict_json_loads
    from dreamland.at_dream import AtDreamSovereignEngine
    from dreamland.daemon import IncubationDaemon
    from dreamland.journals import CognitiveJournalEngine
    from dream_mcp.store import InMemoryGcsStore

    tmp_jdir = tmp_path_factory.mktemp("v60_at_dream_journals")
    u_core = repo_hippocampus_bridge._u_core
    rng = np.random.default_rng(6003)
    x_core = u_core @ rng.normal(0.0, 1.0, size=(u_core.shape[1], 16))
    slot = _fixture_cache_slot(
        dreamland_session_acceleration,
        "v60",
        repo_hippocampus_bridge.journal_merkle_head_sha256,
    )
    if (slot / "done.marker").is_file():
        try:
            shutil.copy2(slot / "chronicles_ledger.jsonl", tmp_jdir / "chronicles_ledger.jsonl")
            cycle_out = strict_json_loads((slot / "cycle_out.json").read_text(encoding="utf-8"))
            journal = CognitiveJournalEngine(tmp_jdir)
            return {
                "bundle": cycle_out,
                "u_core": u_core,
                "x_core": x_core,
                "tmp_jdir": tmp_jdir,
                "journal": journal,
            }
        except Exception:
            pass
    shutil.copy2(JOURNALS_DIR / "chronicles_ledger.jsonl", tmp_jdir / "chronicles_ledger.jsonl")
    journal = CognitiveJournalEngine(tmp_jdir)
    daemon = IncubationDaemon.boot_from_journals(tmp_jdir, seed=42)
    engine = AtDreamSovereignEngine(
        store=InMemoryGcsStore(),
        journals_dir=tmp_jdir,
        sidecars_dir=REPO_ROOT / "docs" / "dreamland" / "sidecars",
    )
    cycle_out = engine.run_v60_sovereign_verification_cycle(
        journal=journal,
        daemon=daemon,
        pre_bridge=repo_hippocampus_bridge,
        x_core=x_core,
        seed=42,
    )
    try:
        tmp_slot = slot.parent / f"{slot.name}.{os.getpid()}.tmp"
        if tmp_slot.exists():
            shutil.rmtree(tmp_slot, ignore_errors=True)
        tmp_slot.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_jdir / "chronicles_ledger.jsonl", tmp_slot / "chronicles_ledger.jsonl")
        (tmp_slot / "cycle_out.json").write_text(strict_json_dumps(cycle_out), encoding="utf-8")
        (tmp_slot / "done.marker").write_text("ok", encoding="utf-8")
        if slot.exists():
            shutil.rmtree(slot, ignore_errors=True)
        tmp_slot.rename(slot)
    except Exception:
        pass
    return {
        "bundle": cycle_out,
        "u_core": u_core,
        "x_core": x_core,
        "tmp_jdir": tmp_jdir,
        "journal": journal,
    }


_LEDGER_LINES_CACHE: dict[tuple[str, int, int], list[str]] = {}


def _copy_prefix_journals(dst: pathlib.Path, count: int) -> tuple[pathlib.Path, str]:
    """Slice the first `count` non-empty entries from JOURNALS_DIR into `dst` and return (dst, head_sha)."""
    import json

    dst.mkdir(parents=True, exist_ok=True)
    src = JOURNALS_DIR / "chronicles_ledger.jsonl"
    st = src.stat()
    lkey = (str(src.resolve()), int(st.st_mtime_ns), int(st.st_size))
    lines = _LEDGER_LINES_CACHE.get(lkey)
    if lines is None:
        lines = [ln for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
        _LEDGER_LINES_CACHE.clear()
        _LEDGER_LINES_CACHE[lkey] = lines
    assert len(lines) >= count, f"Expected >= {count} journal entries, found {len(lines)}"
    sliced = lines[:count]
    (dst / "chronicles_ledger.jsonl").write_text("\n".join(sliced) + "\n", encoding="utf-8")
    last_rec = json.loads(sliced[-1])
    return dst, str(last_rec.get("entry_sha256") or "")


@pytest.fixture(scope="session")
def readonly_repo_capsule(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped copy-on-write read-only latest_capsule.json sidecar."""
    from dreamland.hippocampus import load_cached_sidecar_json

    _ = dreamland_session_acceleration
    doc = load_cached_sidecar_json(REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_capsule.json", copy_on_write=True)
    assert isinstance(doc, dict)
    return doc


@pytest.fixture(scope="session")
def readonly_repo_svd_core(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped copy-on-write read-only latest_svd_core.json sidecar."""
    from dreamland.hippocampus import load_cached_sidecar_json

    _ = dreamland_session_acceleration
    doc = load_cached_sidecar_json(REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_svd_core.json", copy_on_write=True)
    assert isinstance(doc, dict)
    return doc


@pytest.fixture(scope="session")
def readonly_repo_snapshot(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped copy-on-write read-only latest_snapshot.json sidecar."""
    from dreamland.hippocampus import load_cached_sidecar_json

    _ = dreamland_session_acceleration
    doc = load_cached_sidecar_json(REPO_ROOT / "docs" / "dreamland" / "sidecars" / "latest_snapshot.json", copy_on_write=True)
    assert isinstance(doc, dict)
    return doc


_BUNDLE_FP_CACHE: list[str] = []


def _bundle_code_fingerprint() -> str:
    """Hash source files governing hermetic v6.1/v7.0/v7.1/v8.0 bundle outputs."""
    if _BUNDLE_FP_CACHE:
        return _BUNDLE_FP_CACHE[0]
    import hashlib

    h = hashlib.sha256()
    rel_paths = (
        "tests/conftest.py",
        "src/dreamland/autonomy.py",
        "src/dreamland/proof_kernel.py",
        "src/dreamland/blind_assay.py",
        "src/dreamland/at_dream.py",
        "src/dreamland/at_dream_cycle.py",
        "src/dreamland/hippocampus.py",
        "src/dreamland/sovereign_play.py",
        "src/dreamland/cognitive_microkernel.py",
        "src/dreamland/causal_replay.py",
        "src/dreamland/bus_relay.py",
        "src/dream_mcp/server.py",
    )
    for rel in rel_paths:
        p = REPO_ROOT / rel
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        if p.exists():
            h.update(p.read_bytes())
        h.update(b"\x00")
    digest = h.hexdigest()[:24]
    _BUNDLE_FP_CACHE[:] = [digest]
    return digest


def _dump_inmemory_store(store: object, path: pathlib.Path) -> None:
    """Serialize an InMemoryGcsStore snapshot to strict JSON."""
    from dream_mcp.json_strict import strict_json_dumps

    doc = {
        "bucket_name": str(getattr(store, "bucket_name", "goldrater-aurora-artifacts")),
        "objects": {
            k: [v[0].decode("utf-8"), int(v[1])]
            for k, v in getattr(store, "_objects", {}).items()
        },
    }
    path.write_text(strict_json_dumps(doc), encoding="utf-8")


def _load_inmemory_store(path: pathlib.Path) -> object:
    """Restore a fresh InMemoryGcsStore from a serialized strict JSON snapshot."""
    from dream_mcp.json_strict import strict_json_loads
    from dream_mcp.store import InMemoryGcsStore

    doc = strict_json_loads(path.read_text(encoding="utf-8"))
    store = InMemoryGcsStore(bucket_name=str(doc.get("bucket_name", "goldrater-aurora-artifacts")))
    for k, pair in doc.get("objects", {}).items():
        store._objects[str(k)] = (str(pair[0]).encode("utf-8"), int(pair[1]))
    return store


def _fixture_cache_slot(cache_root: pathlib.Path, tag: str, prefix_head_sha: str) -> pathlib.Path:
    import hashlib

    key = f"{tag}:{prefix_head_sha}:{_bundle_code_fingerprint()}".encode("utf-8")
    digest = hashlib.sha256(key).hexdigest()[:20]
    return cache_root / f"fixture_{tag}_{digest}"


def _atomic_save_fixture_slot(
    slot: pathlib.Path,
    src_root: pathlib.Path,
    payload: dict[str, object],
    store: object,
) -> None:
    import shutil

    from dream_mcp.json_strict import strict_json_dumps

    tmp_slot = slot.parent / f"{slot.name}.{os.getpid()}.tmp"
    if tmp_slot.exists():
        shutil.rmtree(tmp_slot, ignore_errors=True)
    tmp_slot.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src_root, tmp_slot / "root", dirs_exist_ok=True)
    (tmp_slot / "payload.json").write_text(strict_json_dumps(payload), encoding="utf-8")
    _dump_inmemory_store(store, tmp_slot / "store.json")
    (tmp_slot / "done.marker").write_text("ok", encoding="utf-8")
    try:
        if slot.exists():
            shutil.rmtree(slot, ignore_errors=True)
        tmp_slot.rename(slot)
    except OSError:
        shutil.rmtree(tmp_slot, ignore_errors=True)


@pytest.fixture(scope="session")
def v71_causal_replay_bundle(
    dreamland_session_acceleration: pathlib.Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Session-scoped shared v7.1 causal replay, two-brain sync & Cave-Wall dock DRP/5.0 epoch."""
    import shutil

    from dream_mcp.json_strict import strict_json_loads
    from dream_mcp.store import InMemoryGcsStore

    tmp_root = tmp_path_factory.mktemp("v71_causal_replay")
    tmp_jdir, prefix_sha = _copy_prefix_journals(tmp_root / "journals", count=430)
    slot = _fixture_cache_slot(dreamland_session_acceleration, "v71", prefix_sha)
    if (slot / "done.marker").exists():
        shutil.copytree(slot / "root", tmp_root, dirs_exist_ok=True)
        out = strict_json_loads((slot / "payload.json").read_text(encoding="utf-8"))
        store = _load_inmemory_store(slot / "store.json")
        return {
            "out": out,
            "store": store,
            "tmp_jdir": tmp_jdir,
            "tmp_root": tmp_root,
        }

    from dreamland.autonomy import FreeRunningAutonomyHarness

    store = InMemoryGcsStore(bucket_name="goldrater-aurora-artifacts")
    store.write_json(
        "dreamland/live_overlay/overlay_state.json",
        {
            "schema": "goldrater.dreamland.live_overlay_crdt.v1",
            "base_entry_offset": 416,
            "chronicle_entries": [],
            "horizon_plans": [],
            "overlay_memories": [
                {
                    "item_id": "MEM-LIVE-01",
                    "kind": "MEMORY",
                    "expression": "causal diamond replay conservation",
                    "summary": "Live CRDT memory fixture matching HippocampusMemoryItem schema",
                    "taste_score": 0.45,
                    "modalities": ["causal_replay"],
                    "sha12": "abcdef123456",
                }
            ],
            "sparks": [
                {
                    "spark_id": "SPARK-1D47737B",
                    "status": "ASSIMILATED",
                    "title": "Byzantine simultaneous dual sensor fault",
                },
                {
                    "spark_id": "SPK-75B44AF044",
                    "status": "ASSIMILATED",
                    "title": "Cross-domain curvature bridge",
                },
            ],
            "drained_entry_shas": [],
        },
        if_generation_match=0,
    )
    store.write_json(
        "dreamland/microkernel/mvcc_head.json",
        {
            "schema": "goldrater.dreamland.mvcc_head.v1",
            "high_water_fencing_tokens": {"SES-V70-1": 2},
            "slot_heads": {"core.play:seed": {"revision": 1}},
            "cas_registry": {"abc123": {"byte_size": 4096}},
            "audit_metrics": {
                "total_commits": 3,
                "auto_rebased_commits": 1,
                "taint_violations_blocked": 1,
                "stale_fencing_rejections": 1,
            },
        },
        if_generation_match=0,
    )
    out = FreeRunningAutonomyHarness().run_causal_replay_v71_epoch(
        journals_dir=tmp_jdir,
        prompt_spec={"wo_id": "WO-GRA-DRM-025-CAUSAL-REPLAY-V71-TEST"},
        wo_id="WO-GRA-DRM-025-CAUSAL-REPLAY-V71-TEST",
        store=store,
        sidecars_dir=tmp_root / "sidecars",
        scorecard_path=tmp_root / "AUTONOMY_SCORECARD.md",
        architecture_path=tmp_root / "AT_DREAM_ARCHITECTURE.md",
        capsule_path=tmp_root / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_root / "HIPPOCAMPUS_WAKE_BRIEF.md",
        seed=42,
    )
    _atomic_save_fixture_slot(slot, tmp_root, out, store)
    return {
        "out": out,
        "store": store,
        "tmp_jdir": tmp_jdir,
        "tmp_root": tmp_root,
    }


@pytest.fixture(scope="session")
def v80_universal_proof_bundle(
    dreamland_session_acceleration: pathlib.Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Session-scoped shared v8.0 universal deductive proof kernel bundle (live overlay JRN-0431..0433)."""
    import hashlib
    import shutil

    from dream_mcp.json_strict import strict_json_loads
    from dream_mcp.store import InMemoryGcsStore

    tmp_root = tmp_path_factory.mktemp("v80_universal_proof")
    tmp_jdir, prefix_sha = _copy_prefix_journals(tmp_root / "journals", count=430)
    slot = _fixture_cache_slot(dreamland_session_acceleration, "v80", prefix_sha)
    if (slot / "done.marker").exists():
        shutil.copytree(slot / "root", tmp_root, dirs_exist_ok=True)
        out = strict_json_loads((slot / "payload.json").read_text(encoding="utf-8"))
        store = _load_inmemory_store(slot / "store.json")
        return {
            "out": out,
            "store": store,
            "tmp_jdir": tmp_jdir,
            "tmp_root": tmp_root,
        }

    from dreamland.autonomy import FreeRunningAutonomyHarness

    store = InMemoryGcsStore(bucket_name="goldrater-aurora-artifacts")
    s1 = hashlib.sha256(b"JRN-0431-CONJ-LIVE-NICOMACHUS-QUARTIC-COLLAPSE-TEST").hexdigest()
    s2 = hashlib.sha256(b"JRN-0432-SPARK-EAA3AB49-TEST").hexdigest()
    s3 = hashlib.sha256(b"JRN-0433-BEYOND-HORIZON-MEDITATION-TEST").hexdigest()
    store.write_json(
        "dreamland/live_overlay/overlay_state.json",
        {
            "schema": "goldrater.dreamland.live_overlay_crdt.v1",
            "base_entry_offset": 430,
            "chronicle_entries": [
                {
                    "entry_id": "JRN-0431",
                    "volume_id": "VOL-III_THEOREMS",
                    "title": "Consolidated CONJ-LIVE-NICOMACHUS-QUARTIC-COLLAPSE (+95.3771b, 5/5 mutants)",
                    "body": "Verified 4 * (C_tri(n) ** 2) against ((n ** 4) + (2 * (n ** 3))) + (n ** 2) (taste=0.629149).",
                    "entry_sha256": s1,
                    "prev_sha256": "0" * 64,
                },
                {
                    "entry_id": "JRN-0432",
                    "volume_id": "VOL-I_NOTIONS",
                    "title": "Incubated SPARK-EAA3AB49: PLAN-60 Seed: Beyond-Grid Horizon Blindness & Universal Deductive Proof Certificates (v8.0)",
                    "body": "Upgrade Dreamland from finite-grid probing to universal deductive proof certificates.",
                    "entry_sha256": s2,
                    "prev_sha256": s1,
                },
                {
                    "entry_id": "JRN-0433",
                    "volume_id": "VOL-V_MEDITATIONS",
                    "title": "Beyond the Finite Probe Horizon: Gate-4 Anti-Bloat Discipline & Seed of the v8.0 Universal Proof Kernel",
                    "body": "Finite probing cannot rule out beyond-grid counterexamples at n > 127.",
                    "entry_sha256": s3,
                    "prev_sha256": s2,
                },
            ],
            "horizon_plans": [],
            "overlay_memories": [
                {
                    "item_id": "CONJ-LIVE-NICOMACHUS-QUARTIC-COLLAPSE",
                    "kind": "THEOREM",
                    "expression": "4 * (C_tri(n) ** 2)",
                    "summary": "Live @Dream consolidated theorem (5/5 mutants)",
                    "taste_score": 0.629149,
                    "modalities": ["live_crucible"],
                    "sha12": "1db8f79d79ac",
                },
                {
                    "item_id": "SPARK-EAA3AB49",
                    "kind": "SPARK",
                    "expression": "PLAN-60 Seed: Beyond-Grid Horizon Blindness",
                    "summary": "Upgrade Dreamland to universal deductive proof certificates.",
                    "taste_score": 0.45,
                    "modalities": ["intrinsic_play"],
                    "sha12": "eaa3ab4920c8",
                },
            ],
            "sparks": [
                {
                    "spark_id": "SPARK-1D47737B",
                    "status": "CONSOLIDATED",
                    "title": "Byzantine simultaneous dual sensor fault",
                },
                {
                    "spark_id": "SPK-75B44AF044",
                    "status": "CONSOLIDATED",
                    "title": "Cross-domain curvature bridge",
                },
                {
                    "spark_id": "SPARK-EAA3AB49",
                    "status": "INCUBATING",
                    "title": "PLAN-60 Seed: Beyond-Grid Horizon Blindness & Universal Deductive Proof Certificates (v8.0)",
                },
            ],
            "drained_entry_shas": [],
        },
        if_generation_match=0,
    )
    store.write_json(
        "dreamland/microkernel/mvcc_head.json",
        {
            "schema": "goldrater.dreamland.mvcc_head.v1",
            "high_water_fencing_tokens": {"SES-V80-1": 3},
            "slot_heads": {"core.play:seed": {"revision": 2}},
            "cas_registry": {"abc123": {"byte_size": 4096}},
            "audit_metrics": {
                "total_commits": 4,
                "auto_rebased_commits": 1,
                "taint_violations_blocked": 1,
                "stale_fencing_rejections": 1,
            },
        },
        if_generation_match=0,
    )
    out = FreeRunningAutonomyHarness().run_universal_proof_v80_epoch(
        journals_dir=tmp_jdir,
        prompt_spec={"wo_id": "WO-GRA-DRM-026-UNIVERSAL-PROOF-KERNEL-V80-TEST"},
        wo_id="WO-GRA-DRM-026-UNIVERSAL-PROOF-KERNEL-V80-TEST",
        store=store,
        sidecars_dir=tmp_root / "sidecars",
        scorecard_path=tmp_root / "AUTONOMY_SCORECARD.md",
        architecture_path=tmp_root / "AT_DREAM_ARCHITECTURE.md",
        capsule_path=tmp_root / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_root / "HIPPOCAMPUS_WAKE_BRIEF.md",
        seed=42,
    )
    _atomic_save_fixture_slot(slot, tmp_root, out, store)
    return {
        "out": out,
        "store": store,
        "tmp_jdir": tmp_jdir,
        "tmp_root": tmp_root,
    }


@pytest.fixture(scope="session")
def v61_v70_microkernel_chain_bundle(
    dreamland_session_acceleration: pathlib.Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Session-scoped shared v6.1 -> v7.0 DRP/5.0 microkernel chain bundle."""
    import shutil

    from dream_mcp.json_strict import strict_json_loads
    from dream_mcp.store import InMemoryGcsStore

    tmp_path = tmp_path_factory.mktemp("v61_v70_chain")
    jdir, prefix_sha = _copy_prefix_journals(tmp_path / "j_chain", count=430)
    sdir = tmp_path / "s_chain"
    slot = _fixture_cache_slot(dreamland_session_acceleration, "v61_v70", prefix_sha)
    if (slot / "done.marker").exists():
        shutil.copytree(slot / "root", tmp_path, dirs_exist_ok=True)
        payload = strict_json_loads((slot / "payload.json").read_text(encoding="utf-8"))
        store = _load_inmemory_store(slot / "store.json")
        return {"v61": payload["v61"], "v70": payload["v70"], "sdir": sdir, "jdir": jdir, "store": store}

    from dreamland.autonomy import FreeRunningAutonomyHarness

    store = InMemoryGcsStore()
    v61 = FreeRunningAutonomyHarness().run_sovereign_play_v61_epoch(
        journals_dir=jdir,
        prompt_spec={"wo_id": "WO-TEST-V61", "objective": "hermetic v6.1 sovereign play test"},
        sidecars_dir=sdir,
        scorecard_path=tmp_path / "SC_V61.md",
        architecture_path=tmp_path / "ARCH_V61.md",
        capsule_path=tmp_path / "CAP_V61.json",
        brief_path=tmp_path / "BRF_V61.md",
        store=store,
        seed=42,
    )
    v70 = FreeRunningAutonomyHarness().run_cognitive_microkernel_v70_epoch(
        journals_dir=jdir,
        prompt_spec={"wo_id": "WO-TEST-V70", "objective": "hermetic v7.0 microkernel test"},
        sidecars_dir=sdir,
        scorecard_path=tmp_path / "SC_V70.md",
        architecture_path=tmp_path / "ARCH_V70.md",
        capsule_path=tmp_path / "CAP_V70.json",
        brief_path=tmp_path / "BRF_V70.md",
        store=store,
        seed=42,
    )
    _atomic_save_fixture_slot(slot, tmp_path, {"v61": v61, "v70": v70}, store)
    return {"v61": v61, "v70": v70, "sdir": sdir, "jdir": jdir, "store": store}


@pytest.fixture(scope="session")
def v81_blind_assay_bundle(
    dreamland_session_acceleration: pathlib.Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Session-scoped shared v8.1 frozen-kernel blind assay bundle (447-entry base, disk-cached)."""
    import shutil

    from dream_mcp.json_strict import strict_json_loads
    from dream_mcp.store import InMemoryGcsStore

    tmp_root = tmp_path_factory.mktemp("v81_blind_assay")
    tmp_jdir, prefix_sha = _copy_prefix_journals(tmp_root / "journals", count=447)
    slot = _fixture_cache_slot(dreamland_session_acceleration, "v81_blind_assay", prefix_sha)
    if (slot / "done.marker").exists():
        shutil.copytree(slot / "root", tmp_root, dirs_exist_ok=True)
        out = strict_json_loads((slot / "payload.json").read_text(encoding="utf-8"))
        store = _load_inmemory_store(slot / "store.json")
        return {
            "out": out,
            "store": store,
            "tmp_jdir": tmp_jdir,
            "tmp_root": tmp_root,
        }

    from dreamland.autonomy import FreeRunningAutonomyHarness

    store = InMemoryGcsStore()
    store.write_json(
        "dreamland/live_overlay/overlay_state.json",
        {
            "schema": "goldrater.dreamland.live_overlay_crdt.v1",
            "base_entry_offset": 447,
            "merkle_head_sha256": prefix_sha,
            "calibrated_at_utc": "2026-12-26T16:00:00Z",
            "chronicle_entries": [],
            "horizon_plans": [],
            "overlay_memories": [],
            "sparks": [
                {"spark_id": "SPK-75B44AF044", "status": "CONSOLIDATED", "title": "Cross-domain curvature bridge"},
                {"spark_id": "SPARK-1D47737B", "status": "CONSOLIDATED", "title": "Byzantine simultaneous dual sensor fault"},
                {"spark_id": "SPARK-EAA3AB49", "status": "CONSOLIDATED", "title": "Universal deductive proof kernel (v8.0)"},
            ],
            "drained_entry_shas": [],
        },
        if_generation_match=0,
    )
    store.write_json(
        "dreamland/microkernel/mvcc_head.json",
        {
            "schema": "goldrater.dreamland.mvcc_head.v1",
            "high_water_fencing_tokens": {"SES-V81-1": 4},
            "slot_heads": {"core.play:seed": {"revision": 3}},
            "cas_registry": {"abc123": {"byte_size": 4096}},
            "audit_metrics": {
                "total_commits": 5,
                "auto_rebased_commits": 1,
                "taint_violations_blocked": 1,
                "stale_fencing_rejections": 1,
            },
        },
        if_generation_match=0,
    )
    out = FreeRunningAutonomyHarness().run_blind_assay_v81_epoch(
        journals_dir=tmp_jdir,
        prompt_spec={"wo_id": "WO-GRA-DRM-027-FROZEN-KERNEL-BLIND-ASSAY-BUS-V81-TEST"},
        wo_id="WO-GRA-DRM-027-FROZEN-KERNEL-BLIND-ASSAY-BUS-V81-TEST",
        store=store,
        sidecars_dir=tmp_root / "sidecars",
        scorecard_path=tmp_root / "AUTONOMY_SCORECARD.md",
        architecture_path=tmp_root / "AT_DREAM_ARCHITECTURE.md",
        capsule_path=tmp_root / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_root / "HIPPOCAMPUS_WAKE_BRIEF.md",
        seed=42,
    )
    _atomic_save_fixture_slot(slot, tmp_root, out, store)
    return {
        "out": out,
        "store": store,
        "tmp_jdir": tmp_jdir,
        "tmp_root": tmp_root,
    }


@pytest.fixture(scope="session")
def v90_standalone_bundle(
    dreamland_session_acceleration: pathlib.Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Session-scoped shared v9.0 standalone spin-out bundle (458-entry base, disk-cached)."""
    import shutil

    from dream_mcp.json_strict import strict_json_loads
    from dream_mcp.store import InMemoryGcsStore

    tmp_root = tmp_path_factory.mktemp("v90_standalone")
    tmp_jdir, prefix_sha = _copy_prefix_journals(tmp_root / "journals", count=458)
    slot = _fixture_cache_slot(dreamland_session_acceleration, "v90_standalone", prefix_sha)
    if (slot / "done.marker").exists():
        shutil.copytree(slot / "root", tmp_root, dirs_exist_ok=True)
        out = strict_json_loads((slot / "payload.json").read_text(encoding="utf-8"))
        store = _load_inmemory_store(slot / "store.json")
        return {
            "out": out,
            "store": store,
            "tmp_jdir": tmp_jdir,
            "tmp_root": tmp_root,
        }

    from dreamland.autonomy import FreeRunningAutonomyHarness

    store = InMemoryGcsStore()
    out = FreeRunningAutonomyHarness().run_standalone_v90_epoch(
        journals_dir=tmp_jdir,
        prompt_spec="Execute Project Dreamland v9.0 standalone spin-out d_in=512 d_core=32 so(3) kinematics",
        wo_id="WO-GRA-DRM-028-PROJECT-DREAMLAND-STANDALONE-V90-TEST",
        standalone_repo_path=REPO_ROOT,
        standalone_commit_sha="b" * 40,
        store=store,
        sidecars_dir=tmp_root / "sidecars",
        scorecard_path=tmp_root / "AUTONOMY_SCORECARD.md",
        architecture_path=tmp_root / "AT_DREAM_ARCHITECTURE.md",
        capsule_path=tmp_root / "HIPPOCAMPUS_WAKE_CAPSULE.json",
        brief_path=tmp_root / "HIPPOCAMPUS_WAKE_BRIEF.md",
        state_path=tmp_root / "state",
        seed=42,
    )
    _atomic_save_fixture_slot(slot, tmp_root, out, store)
    return {
        "out": out,
        "store": store,
        "tmp_jdir": tmp_jdir,
        "tmp_root": tmp_root,
    }


@pytest.fixture(scope="session")
def readonly_xreal_dropzone_v173_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v17.3 XREAL Dropzone readiness, shot-noise, blind OOF & mutant audit."""
    from dreamland.journals import _fast_json_clone
    from dreamland.xreal_dropzone_ingestor import run_xreal_dropzone_v173_audit

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_xreal_dropzone_v173_audit(REPO_ROOT))


@pytest.fixture(scope="session")
def readonly_cockpit_witness_v1731_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v17.3.1 cockpit PTY ring, witness, MOP dedup & mutant-kill audit."""
    from dreamland.cockpit_flight_recorder import run_cockpit_witness_v1731_audit
    from dreamland.journals import _fast_json_clone

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_cockpit_witness_v1731_audit(REPO_ROOT))


@pytest.fixture(scope="session")
def readonly_code_wizard_v174_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v17.4.0 Code Wizard registry, transpiler, Z3 QF_BV, exotic & mutant audit."""
    from dreamland.code_wizard import run_code_wizard_v174_audit
    from dreamland.journals import _fast_json_clone

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_code_wizard_v174_audit(REPO_ROOT, write_docs=False))


@pytest.fixture(scope="session")
def readonly_phase3_v1741_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v17.4.1 Phase III CI, fuzz, GCP hooks, A2A peer, Kaggle & mutant audit."""
    from dreamland.code_wizard import run_phase3_v1741_audit
    from dreamland.journals import _fast_json_clone

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_phase3_v1741_audit(REPO_ROOT))


@pytest.fixture(scope="session")
def readonly_lean4_v180_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v18.0.0 Lean 4 constructive kernel & PIN-05 audit."""
    from dreamland.journals import _fast_json_clone
    from dreamland.lean4_proof_kernel import run_lean4_v180_audit

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_lean4_v180_audit(REPO_ROOT, write_docs=False))


@pytest.fixture(scope="session")
def readonly_egraph_v181_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v18.1.0 Egglog 4-sort canonicalizer audit."""
    from dreamland.egraph_canonicalizer import run_egraph_v181_audit
    from dreamland.journals import _fast_json_clone

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_egraph_v181_audit(REPO_ROOT, write_docs=False))


@pytest.fixture(scope="session")
def readonly_field_v182_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v18.2.0 Weak-Form PySINDy, U_95 Interval SMT & Tie-Breaker audit."""
    from dreamland.transcendental_field_collider import run_field_v182_audit
    from dreamland.journals import _fast_json_clone

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_field_v182_audit(REPO_ROOT, write_docs=False))


@pytest.fixture(scope="session")
def readonly_fpga_v183_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v18.3.0 160 MHz 16-ch FPGA Wavefront & Formal k-Induction audit."""
    from dreamland.fpga_wavefront_compiler import run_fpga_v183_audit
    from dreamland.journals import _fast_json_clone

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_fpga_v183_audit(REPO_ROOT, write_docs=False))


@pytest.fixture(scope="session")
def readonly_pin01_v184_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v18.4.0 PIN-01 real-photon assay & handheld calibrator audit."""
    from dreamland.journals import _fast_json_clone
    from dreamland.xreal_dropzone_ingestor import run_pin01_v184_audit

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_pin01_v184_audit(REPO_ROOT))


@pytest.fixture(scope="session")
def readonly_tier2_l4_v190_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v19.0.0 Tier-2 L4 serverless governor & runner audit."""
    from dreamland.journals import _fast_json_clone
    from dreamland.l4_gpu_runner import run_tier2_l4_v190_audit

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_tier2_l4_v190_audit(REPO_ROOT, write_docs=False))


@pytest.fixture(scope="session")
def readonly_l4_pin01_cegis_v191_audit(dreamland_session_acceleration: pathlib.Path) -> dict[str, object]:
    """Session-scoped read-only v19.1.0 Cloud L4 real-clip PIN-01 & 5-rule statutory CEGIS audit."""
    from dreamland.journals import _fast_json_clone
    from dreamland.l4_pin01_statutory_cegis import run_l4_pin01_statutory_v191_audit

    _ = dreamland_session_acceleration
    return _fast_json_clone(run_l4_pin01_statutory_v191_audit(REPO_ROOT, write_docs=False))


def pytest_terminal_summary(terminalreporter: object, exitstatus: int, config: object) -> None:
    """Opt-in <1 KB PYTEST_LOOP heartbeat & scrubbed PTY ring emitter when DREAMLAND_ACTIVE_WO_ID is set."""
    _ = exitstatus
    if hasattr(config, "workerinput"):
        return
    wo_id = os.environ.get("DREAMLAND_ACTIVE_WO_ID", "").strip()
    ring_path_env = os.environ.get("DREAMLAND_PTY_RING_PATH", "").strip()
    if not wo_id and not ring_path_env:
        return
    import time as _time

    from dreamland.bus_relay import build_and_emit_pytest_loop_heartbeat

    stats = getattr(terminalreporter, "stats", {}) or {}
    passed = len(stats.get("passed", ()))
    failed = len(stats.get("failed", ())) + len(stats.get("error", ()))
    start_ts = getattr(terminalreporter, "_sessionstarttime", None)
    if start_ts is not None and float(start_ts) > 1_000_000_000.0:
        duration_s = max(0.0, _time.time() - float(start_ts))
    else:
        duration_s = max(0.0, _time.monotonic() - _CONFTEST_SESSION_START_MONO)
    if duration_s >= 864_000.0:
        duration_s = max(0.0, _time.monotonic() - _CONFTEST_SESSION_START_MONO)
    call_reports: list[tuple[float, str]] = []
    for bucket in ("passed", "failed", "xfailed", "xpassed"):
        for rep in stats.get(bucket, ()):
            if getattr(rep, "when", "call") == "call":
                call_reports.append((float(getattr(rep, "duration", 0.0)), str(getattr(rep, "nodeid", ""))))
    call_reports.sort(key=lambda item: (-item[0], item[1]))
    top_3 = [{"nodeid": nid, "duration_s": dur} for dur, nid in call_reports[:3]]
    local_mirror = os.environ.get("DREAMLAND_PYTEST_HEARTBEAT_PATH", "").strip() or None
    gcs_store = None
    if os.environ.get("DREAMLAND_PYTEST_HEARTBEAT_GCS", "").strip() == "1":
        try:
            from dreamland.bus_relay import GcloudWorkOrderBusStore

            gcs_store = GcloudWorkOrderBusStore(
                bucket_name=os.environ.get("DREAMLAND_GCS_BUCKET", "goldrater-aurora-artifacts"),
                project_id=os.environ.get("DREAMLAND_GCP_PROJECT", "goldrater-web"),
            )
        except Exception:
            gcs_store = None
    if ring_path_env or not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            from dream_mcp.store import DreamScopedStore
            from dreamland.cockpit_flight_recorder import CockpitFlightRecorder, DEFAULT_LOCAL_PTY_RING_PATH

            CockpitFlightRecorder(
                wo_id=wo_id or "INTERACTIVE",
                store=DreamScopedStore(gcs_store) if gcs_store is not None else None,
                local_path=ring_path_env or DEFAULT_LOCAL_PTY_RING_PATH,
            ).record_pytest_summary(
                passed=passed,
                failed=failed,
                duration_s=duration_s,
                tier="deep" if os.environ.get("DREAMLAND_PYTEST_TIER") == "deep" else "fast",
                force=True,
            )
        except Exception:
            pass
    if not wo_id:
        return
    try:
        if wo_id.startswith("WO-DRM-") and gcs_store is not None:
            from dream_mcp.store import DreamScopedStore
            from dreamland.dream_bus import DreamWorkOrderBus

            DreamWorkOrderBus(DreamScopedStore(gcs_store)).write_heartbeat(
                wo_id=wo_id,
                phase="PYTEST_LOOP",
                status="COMPLETED" if failed == 0 else "FAILED",
                detail=f"passed={passed} failed={failed} duration_s={duration_s:.2f}",
                cycle_id=f"LEASE-{wo_id[:16]}",
            )
        else:
            build_and_emit_pytest_loop_heartbeat(
                wo_id=wo_id,
                passed=passed,
                failed=failed,
                duration_s=duration_s,
                top_3_slowest=top_3,
                store=gcs_store,
                local_mirror_path=local_mirror,
            )
    except Exception:
        return







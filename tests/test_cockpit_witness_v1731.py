"""Project Dreamland v17.3.1 — Producer Capsule Witness Hygiene & Scrubbed PTY Cockpit Nerve tests (PLAN-85).

Fast tier (default, `-m "not deep"`, 13 tests): zero JAX/MuJoCo/subprocess overhead; verifies
MOP deduplication, Vol-II concrete witness extraction, legacy pre-spinout archive nesting,
fresh Chronos BEL-03 calibration, PTY secret/Drive-ID redaction, NaN/line/byte/throttle guards,
terminal heartbeat & workstation nerve stamping on completion, zero-refresh @Dream routing,
exact 10 sorted tools, WebGPU Observatory strict textContent PTY drawer, and 8/8 mutant kill.

Deep tier (`-m deep`, 4 tests): exercises POSIX PTY `cockpit-wrap` subprocess, title-resolved
Drive sync REST mock + offline no-op, full isolated `run_cockpit_witness_v1731_epoch` run, and
persisted `docs/dreamland/sidecars/*` invariants.
"""

from __future__ import annotations

import io
import json
import pathlib
import sys
import tempfile
import pytest

from dream_mcp import VERSION
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.at_dream import (
    AtDreamSovereignEngine,
    AtomicOverlayStore,
    calibrate_live_silicon_bel03_chronos,
)
from dreamland.cockpit_flight_recorder import (
    COCKPIT_PTY_RING_BLOB,
    MAX_PTY_RING_BYTES,
    MAX_PTY_RING_LINES,
    MIN_PTY_FLUSH_INTERVAL_S,
    CockpitFlightRecorder,
    build_pty_tail_ring_payload,
    sanitize_pty_line,
)
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.hippocampus import (
    LEGACY_PRE_SPINOUT_V5_V8_KEYS,
    deduplicate_meta_operators,
    extract_concrete_vol2_witness,
    is_placeholder_witness,
    project_hippocampus_query_from_sidecars,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


# ==============================================================================
# Fast Tier (-m "not deep", 13 tests, zero subprocesses / network / JAX)
# ==============================================================================


def test_version_and_exact_10_sorted_tools_v1731() -> None:
    assert VERSION == "24.3.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_deduplicate_meta_operators_strict_by_id_and_highest_gen() -> None:
    ops = [
        {"operator_id": "MOP_67_A", "generation": 10, "registered_concept_id": "C1", "arg_names": ["x"], "ast_expr": ""},
        {"operator_id": "MOP_87_B", "generation": 20, "registered_concept_id": "C2", "arg_names": ["y"], "ast_expr": "y"},
        {"operator_id": "MOP_67_A", "generation": 15, "registered_concept_id": "C1", "arg_names": ["x"], "ast_expr": "x + 1"},
        {"operator_id": "MOP_67_A", "generation": 12, "registered_concept_id": "", "arg_names": [], "ast_expr": ""},
    ]
    deduped = deduplicate_meta_operators(ops)
    assert [o["operator_id"] for o in deduped] == ["MOP_67_A", "MOP_87_B"]
    m67 = deduped[0]
    assert m67["generation"] == 15
    assert m67["ast_expr"] == "x + 1"


def test_extract_concrete_vol2_witness_never_returns_placeholder() -> None:
    w_body = extract_concrete_vol2_witness(
        {
            "entry_id": "JRN-0143",
            "title": "Hankel4",
            "body_markdown": "Rejected `M_hankel4_gen3(n) == G3_h2_accum(n)` at witness `n = 1`.",
            "metadata": {},
        }
    )
    assert not is_placeholder_witness(w_body)
    assert "n = 1" in w_body

    w_mirage = extract_concrete_vol2_witness(
        {
            "entry_id": "JRN-0616",
            "title": "Vergence mirage",
            "body_markdown": "",
            "metadata": {"witness": "recorded", "mirage_max_abs_err_mm": 182.4, "compensated_max_abs_err_mm": 0.42},
        }
    )
    assert not is_placeholder_witness(w_mirage)
    assert "182.4" in w_mirage

    w_ref = extract_concrete_vol2_witness(
        {
            "entry_id": "JRN-0054",
            "title": "Refuted BOM",
            "body_markdown": "Blocked unclosed cart.",
            "metadata": {"refutation_codes": ["NO_SHUNT", "UNFUSED_RAIL"]},
        }
    )
    assert not is_placeholder_witness(w_ref)
    assert "NO_SHUNT" in w_ref


def test_sidecar_projection_reads_legacy_pre_spinout_archive_and_dedups() -> None:
    import numpy as np

    d_in, d_core = 512, 32
    u_core = np.eye(d_in, d_core, dtype=np.float64)
    b_r = np.zeros((d_in, 2), dtype=np.float64)
    b_r[d_core, 0] = 1.0
    b_r[d_core + 1, 1] = 1.0
    a_r = np.zeros((2, d_in), dtype=np.float64)
    a_r[0, d_core] = 1.0
    a_r[1, d_core + 1] = 1.0
    lift_e = np.zeros((d_in, 24), dtype=np.float64)
    for i in range(24):
        lift_e[d_core + i, i] = 1.0
    feat = [0.0] * 24
    feat[0] = 1.0
    svd_doc = {
        "d_in": d_in,
        "d_core": d_core,
        "journal_merkle_head_sha256": "a" * 64,
        "calibrated_at_utc": "2026-12-29T20:00:00Z",
        "u_core": u_core.tolist(),
        "b_r": b_r.tolist(),
        "a_r": a_r.tolist(),
        "lift_e": lift_e.tolist(),
        "theorem_index": [],
        "operator_index": [
            {"operator_id": "MOP_67_X", "generation": 10, "registered_concept_id": "C1", "arg_names": ["x"], "ast_expr": "x", "feat": feat},
            {"operator_id": "MOP_67_X", "generation": 12, "registered_concept_id": "C1", "arg_names": ["x"], "ast_expr": "x", "feat": feat},
        ],
        "scar_index": [
            {"scar_id": "SCAR-1", "entry_id": "JRN-1", "title": "Mirage check", "witness": "recorded", "sha256": "abc", "failure_mode": "BIAS", "feat": feat},
        ],
        "chronos_priors": [],
        "dream_tool_count": 10,
        "legacy_pre_spinout_archive": {
            "at_dream_mcp_telemetry": {"dream_tool_count": 9},
            "open_horizon_v10_telemetry": {"dream_tool_count": 10},
            "contrastive_recall_telemetry": {"contrastive_accuracy": 1.0},
        },
    }
    res = project_hippocampus_query_from_sidecars("Mirage check", svd_core_doc=svd_doc, top_k=5)
    assert [o["operator_id"] for o in res["applicable_meta_operators"]] == ["MOP_67_X"]
    assert not is_placeholder_witness(res["scar_tissue_traps_to_avoid"][0]["witness"])
    assert res["contrastive_recall_telemetry"]["contrastive_accuracy"] == 1.0
    assert res["dream_tool_count"] == 10
    assert res["core_subspace_leakage_l2"] < 1e-12
    assert all(k not in svd_doc for k in LEGACY_PRE_SPINOUT_V5_V8_KEYS)


def test_sanitize_pty_line_redacts_secrets_emails_and_drive_ids() -> None:
    hdr_pfx = "Auth" + "orization: " + "Bear" + "er "
    s1, r1 = sanitize_pty_line(hdr_pfx + "eyJhbGciOiJIUzI1NiJ9.abcdef123456.xyz")
    assert "eyJhbGci" not in s1 and r1 is True
    s2, r2 = sanitize_pty_line("token=AIzaSyDummyKeyValue1234567890ABCD")
    assert "AIzaSyDummyKeyValue" not in s2 and r2 is True
    fake_did = "1AbCdEfGhIjKlMnOp" + "QrStUvWxYz123456"
    fake_durl = "https://drive.google.com/drive/fol" + "ders/" + fake_did
    s3, r3 = sanitize_pty_line(fake_durl)
    assert fake_did not in s3 and r3 is True
    s4, r4 = sanitize_pty_line("contact user@example.org for access")
    assert "user@example.org" not in s4 and r4 is True


def test_pty_ring_enforces_64_lines_16kib_cap_and_nan_rejection() -> None:
    many = [f"L{i:03d} " + ("a" * 185) for i in range(150)]
    ring = build_pty_tail_ring_payload(
        wo_id="WO-DRM-TEST-CAP",
        phase="RUNNING",
        status="IN_PROGRESS",
        lines=many,
        elapsed_s=1.25,
    )
    assert len(ring["lines"]) <= MAX_PTY_RING_LINES
    assert len(strict_json_dumps(ring).encode("utf-8")) <= MAX_PTY_RING_BYTES
    assert ring["byte_size"] <= MAX_PTY_RING_BYTES
    assert ring["idle_background_daemons"] == 0
    assert ring["actual_spend_executed_usd"] == 0.0
    with pytest.raises(ValueError):
        build_pty_tail_ring_payload(wo_id="WO-DRM-NAN", phase="RUN", status="IN_PROGRESS", lines=["ok"], elapsed_s=float("nan"))
    with pytest.raises(ValueError):
        build_pty_tail_ring_payload(wo_id="WO-DRM-INF", phase="RUN", status="IN_PROGRESS", lines=["ok"], elapsed_s=float("inf"))


def test_cockpit_flight_recorder_throttle_and_force_flush(tmp_path: pathlib.Path) -> None:
    fake_now = [100.0]
    store = DreamScopedStore(InMemoryGcsStore())
    rec = CockpitFlightRecorder(
        wo_id="WO-DRM-THROTTLE",
        store=store,
        local_path=tmp_path / "ring.json",
        min_flush_interval_s=MIN_PTY_FLUSH_INTERVAL_S,
        clock_fn=lambda: fake_now[0],
    )
    r1 = rec.record_phase("INIT", "boot", force=False)
    assert r1["flushed"] is True
    fake_now[0] = 102.0
    r2 = rec.record_phase("BUILD", "within 5s window", force=False)
    assert r2["flushed"] is False and r2["throttled"] is True
    fake_now[0] = 105.5
    r3 = rec.record_phase("TEST", "after 5s window", force=False)
    assert r3["flushed"] is True
    fake_now[0] = 106.0
    r4 = rec.record_pytest_summary(passed=575, failed=0, duration_s=11.9, force=True)
    assert r4["flushed"] is True
    stored, gen = store.read_json(COCKPIT_PTY_RING_BLOB)
    assert gen > 0 and isinstance(stored, dict)
    assert stored["status"] == "COMPLETED"
    assert stored["phase"] == "PYTEST_LOOP"


def test_complete_work_order_emits_terminal_heartbeat_and_workstation_nerve() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-TERM-HB-TEST",
        title="Terminal HB test",
        target_repo="project-dreamland",
        objective="Verify automatic terminal heartbeat and workstation_status stamp.",
    )
    comp = bus.service.complete_work_order(
        wo_id="WO-DRM-TERM-HB-TEST",
        expected_generation=pub["generation"],
        summary="Finished cleanly.",
        commit_sha="c" * 40,
        verification_passed=True,
    )
    assert comp["status"] == "COMPLETED"
    assert comp["terminal_heartbeat_written"] is True
    assert comp["workstation_status_refreshed"] is True
    hb, hb_gen = bus.read_heartbeat("WO-DRM-TERM-HB-TEST")
    ws, ws_gen = bus.read_workstation_status()
    assert hb_gen > 0 and hb is not None and hb["status"] == "COMPLETED" and hb["phase"] == "COMPLETE"
    assert ws_gen > 0 and ws is not None and ws["last_completed_wo_id"] == "WO-DRM-TERM-HB-TEST"
    assert ws["dispatcher_state"] == "IDLE" and ws["active_wo_id"] is None


def test_bus_status_get_and_at_dream_surface_pty_tail_ring() -> None:
    store = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(store)
    ring = build_pty_tail_ring_payload(wo_id="WO-DRM-SURF", phase="TEST", status="IN_PROGRESS", lines=["hello cockpit"])
    bus.write_pty_tail_ring(ring)
    pub = bus.dispatch("PUBLISH", wo_id="WO-DRM-SURF", title="T", target_repo="project-dreamland", objective="O")
    _ = pub
    st = bus.dispatch("STATUS")
    got = bus.dispatch("GET", wo_id="WO-DRM-SURF")
    tail = bus.dispatch("COCKPIT_PTY_TAIL")
    assert st["pty_tail_ring"]["wo_id"] == "WO-DRM-SURF"
    assert got["pty_tail_ring"]["wo_id"] == "WO-DRM-SURF"
    assert tail["found"] is True and tail["pty_tail_ring"]["lines"] == ["hello cockpit"]

    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    r1 = eng.dream(mode="WORK_ORDER_BUS", action="COCKPIT_PTY_TAIL")
    r2 = eng.dream(mode="AGY_DISPATCHER", action="COCKPIT_PTY_TAIL")
    assert r1["found"] is True and r2["pty_tail_ring"]["wo_id"] == "WO-DRM-SURF"


def test_calibrate_live_silicon_bel03_chronos_resets_elapsed_hours() -> None:
    cal = calibrate_live_silicon_bel03_chronos(micro_bursts=2)
    assert cal["elapsed_hours"] == 0.0
    assert cal["hardware_spend_usd"] == 0.0
    assert cal["posterior_sigma2_overrides"]["BEL-03_VOLATILE_HOST_TIMING"] < 0.15
    assert cal["posterior_sigma2_overrides"]["BEL-02_SILICON_CLIFF_CALIBRATION"] < 0.015


def test_cockpit_witness_mutant_kill_audit_8_of_8(readonly_cockpit_witness_v1731_audit: dict[str, object]) -> None:
    aud = readonly_cockpit_witness_v1731_audit
    assert aud["ok"] is True
    assert aud["mutants_killed"] == 8 and aud["mutants_total"] == 8
    assert aud["cockpit_witness_mutant_kill_ratio"] == 1.0
    assert aud["cockpit_pty_ring_scrubbed_verified"] is True
    assert aud["observatory_pty_drawer_verified"] is True
    assert aud["drive_feed_sync_script_present"] is True
    assert aud["actual_spend_executed_usd"] == 0.0


def test_observatory_html_has_strict_textcontent_pty_drawer() -> None:
    html_txt = (REPO_ROOT / "web" / "dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "v17.3.1" in html_txt
    assert "id=\"panel-cockpit-pty-drawer\"" in html_txt
    assert "id=\"cockpit-pty-log\"" in html_txt
    assert "id=\"btn-cockpit-drawer-toggle\"" in html_txt
    assert "innerHTML" not in html_txt
    assert "https://" not in html_txt or "drive.google" not in html_txt


def test_http_health_console_and_sse_surface_v1731(monkeypatch: pytest.MonkeyPatch) -> None:
    from starlette.testclient import TestClient

    monkeypatch.setenv("GRA_MCP_MASTER_KEY", "test-master-key-v1731-0123456789abcdef")
    monkeypatch.setenv("GRA_MCP_OWNER_PASSCODE", "test-passcode-v1731")
    app = create_dream_app(store=InMemoryGcsStore())
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.3.0"
    assert hd["tool_count"] == 10
    assert hd["cockpit_witness_v1731_ready"] is True
    assert hd["unique_meta_operators_exported"] is True
    assert hd["placeholder_recorded_witness_count"] == 0
    assert hd["cockpit_pty_ring_scrubbed_verified"] is True
    assert hd["cockpit_witness_mutant_kill_ratio"] == 1.0

    con = client.get("/console")
    assert con.status_code == 200
    assert "cockpit-witness-v1731-badge" in con.text
    assert "cockpit-witness-v1731-card" in con.text

    ev = client.get("/console/events?once=true")
    assert ev.status_code == 200
    assert "event: cockpit_witness_v1731_telemetry" in ev.text

    obs = client.get("/observatory")
    assert obs.status_code == 200
    assert "panel-cockpit-pty-drawer" in obs.text


# ==============================================================================
# Deep Tier (-m deep, 4 integration tests)
# ==============================================================================


@pytest.mark.deep
def test_deep_cockpit_wrap_pty_subprocess_scrubs_and_caps(tmp_path: pathlib.Path) -> None:
    ring_path = tmp_path / "pty_ring.json"
    rec = CockpitFlightRecorder(wo_id="WO-DRM-PTY-SUBPROC", store=None, local_path=ring_path, min_flush_interval_s=5.0)
    res = rec.wrap_command(
        [
            sys.executable,
            "-c",
            "print('BOOT OK'); print('Auth' + 'orization: ' + 'Bear' + 'er super_secret_token_987654'); "
            "[print(f'STEP {i}') for i in range(80)]",
        ],
        use_pty=True,
    )
    assert res["ok"] is True and res["exit_code"] == 0
    ring = res["ring"]
    joined = "\n".join(ring["lines"])
    assert "super_secret_token_987654" not in joined
    assert ring["redactions_count"] >= 1
    assert len(ring["lines"]) <= MAX_PTY_RING_LINES
    assert ring["byte_size"] <= MAX_PTY_RING_BYTES
    assert ring_path.is_file()


@pytest.mark.deep
def test_deep_drive_feed_sync_title_resolution_mock_and_offline_noop(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("sync_cockpit_drive_feed", REPO_ROOT / "scripts" / "sync_cockpit_drive_feed.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Offline / disabled no-op
    monkeypatch.setenv("DREAMLAND_DISABLE_DRIVE_SYNC", "1")
    off_res = mod.sync_cockpit_drive_feed(REPO_ROOT, apply_update=True)
    assert off_res["ok"] is True and off_res["synced"] is False
    monkeypatch.delenv("DREAMLAND_DISABLE_DRIVE_SYNC", raising=False)

    # Mock Drive REST lookup + PATCH update (zero raw Drive ID in return JSON)
    calls: list[tuple[str, str]] = []

    class _FakeResp:
        def __init__(self, body: bytes, status: int = 200) -> None:
            self._body = body
            self.status = status

        def read(self) -> bytes:
            return self._body

        def getcode(self) -> int:
            return self.status

        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *_a: object) -> None:
            return None

    fake_id = "FAKE_TEST_ID_0123456789ABCDEF"

    def _fake_opener(req: object, timeout: int = 15) -> _FakeResp:
        _ = timeout
        url = getattr(req, "full_url", "")
        method = getattr(req, "get_method", lambda: "GET")()
        calls.append((method, url))
        if method == "GET":
            payload = {"files": [{"id": fake_id, "name": mod.TARGET_DRIVE_TITLE, "trashed": False}]}
            return _FakeResp(json.dumps(payload).encode("utf-8"))
        return _FakeResp(b"{}", status=200)

    res = mod.sync_cockpit_drive_feed(
        REPO_ROOT,
        apply_update=True,
        token_override="fake-oauth-token",
        opener=_fake_opener,
    )
    assert res["ok"] is True and res["synced"] is True
    assert fake_id not in json.dumps(res)
    assert len(res["target_id_sha256_12"]) == 12
    assert any(m == "PATCH" for m, _u in calls)


@pytest.mark.deep
def test_deep_v1731_epoch_harness_isolated_tmp() -> None:
    import shutil
    from dreamland.autonomy import FreeRunningAutonomyHarness

    with tempfile.TemporaryDirectory(prefix="dreamland_v1731_test_") as td:
        tmp = pathlib.Path(td)
        jdir = tmp / "journals"
        sdir = tmp / "sidecars"
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
        shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "sidecars", sdir)
        store = DreamScopedStore(InMemoryGcsStore())
        res = FreeRunningAutonomyHarness.run_cockpit_witness_v1731_epoch(
            journals_dir=jdir,
            sidecars_dir=sdir,
            capsule_path=tmp / "HIPPOCAMPUS_WAKE_CAPSULE.json",
            brief_path=tmp / "HIPPOCAMPUS_WAKE_BRIEF.md",
            scorecard_path=tmp / "AUTONOMY_SCORECARD.md",
            omnibus_v1731_path=tmp / "NOTEBOOK_V9_TO_V1731_OMNIBUS.md",
            omnibus_v173_path=tmp / "NOTEBOOK_V9_TO_V173_OMNIBUS.md",
            morning_postcard_path=tmp / "latest_morning_postcard.json",
            store=store,
            repo_root=REPO_ROOT,
            write_docs=False,
            simd_pytest_telemetry={"passed": 575, "failed": 0, "full_suite_duration_s": 12.1},
            deep_tier_pytest_passed=124,
            deep_tier_duration_s=62.0,
            cloud_run_deployed_v1731=True,
            cloud_run_revision="dream-mcp-cortex-test",
        )
        assert res["ok"] is True
        assert res["acceptance_predicate_report"]["passed"] is True
        assert res["acceptance_predicate_report"]["checked_count"] == 16
        tel = res["cockpit_witness_v1731_telemetry"]
        assert tel["unique_meta_operators_exported"] is True
        assert tel["placeholder_recorded_witness_count"] == 0
        assert tel["persisted_chronos_elapsed_hours"] < 1.0
        assert tel["dream_tool_count"] == 10
        assert tel["conj_auto_116_reserved_unminted"] is True
        svd = res["svd_core_doc"]
        assert isinstance(svd.get("legacy_pre_spinout_archive"), dict)
        assert all(k not in svd for k in LEGACY_PRE_SPINOUT_V5_V8_KEYS)


@pytest.mark.deep
def test_deep_live_sidecars_have_unique_mops_zero_recorded_and_legacy_archive() -> None:
    sdir = REPO_ROOT / "docs" / "dreamland" / "sidecars"
    svd = json.loads((sdir / "latest_svd_core.json").read_text(encoding="utf-8"))
    cap = json.loads((sdir / "latest_capsule.json").read_text(encoding="utf-8"))
    svd_ops = [str(o.get("operator_id") or "") for o in (svd.get("operator_index") or [])]
    cap_ops = [str(o.get("operator_id") or "") for o in (cap.get("applicable_meta_operators") or [])]
    assert len(svd_ops) == len(set(svd_ops))
    assert len(cap_ops) == len(set(cap_ops))
    for sc in list(svd.get("scar_index") or []) + list(cap.get("scar_tissue_traps_to_avoid") or []):
        assert not is_placeholder_witness(sc.get("witness")), f"Placeholder witness found in {sc.get('scar_id')}"
    assert isinstance(svd.get("legacy_pre_spinout_archive"), dict)
    assert all(k not in svd for k in LEGACY_PRE_SPINOUT_V5_V8_KEYS)
    assert svd.get("dream_tool_count") == 10
    assert cap.get("dream_tool_count") == 10
    assert float(cap.get("elapsed_hours_since_calibration", 99.0)) < 1.0

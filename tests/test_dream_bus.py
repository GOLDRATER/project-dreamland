"""Sovereign @Dream work-order bus (dream_work_order_bus, tool #9) & v9.0 epoch tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.bus_relay import validate_awakening_packet
from dreamland.dream_bus import (
    DREAM_WORK_ORDERS_PREFIX,
    INAUGURAL_DREAM_WO_ID,
    DreamWorkOrderBus,
    seed_and_complete_inaugural_wo_drm_001,
)
from dream_mcp.auth import AuthSettings, compute_pkce_s256
from dream_mcp.scrubber import ScrubberRejectionError
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, create_dream_app
from dream_mcp.store import DreamScopedStore, GenerationConflictError, InMemoryGcsStore, PayloadTooLargeError

MASTER_KEY = "dream-bus-test-key-0123456789abcdef"
OWNER_PASSCODE = "dream-bus-passcode-90"


def _oauth_tok(client: TestClient) -> str:
    redir = "https://oauth.googleusercontent.com/callback/bus"
    reg = client.post("/oauth/register", json={"redirect_uris": [redir]})
    cid = reg.json()["client_id"]
    ver = "v" * 64
    auth = client.post(
        "/oauth/authorize",
        data={
            "passcode": OWNER_PASSCODE,
            "client_id": cid,
            "redirect_uri": redir,
            "response_type": "code",
            "code_challenge": compute_pkce_s256(ver),
            "code_challenge_method": "S256",
            "scope": "mcp:tools dream:cortex",
            "state": "s",
            "resource": "https://testserver/mcp",
        },
        follow_redirects=False,
    )
    code = auth.headers["location"].split("code=")[1].split("&")[0]
    tok = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": cid,
            "redirect_uri": redir,
            "code_verifier": ver,
        },
    )
    return tok.json()["access_token"]


def _bus() -> tuple[DreamWorkOrderBus, InMemoryGcsStore]:
    backing = InMemoryGcsStore()
    return DreamWorkOrderBus(DreamScopedStore(backing)), backing


def test_dream_bus_confined_to_dreamland_prefix() -> None:
    bus, backing = _bus()
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-101-TEST",
        title="Scoped Bus Test",
        target_repo="project-dreamland",
        objective="Verify strict dreamland/ prefix confinement.",
    )
    assert pub["blob_path"].startswith(f"{DREAM_WORK_ORDERS_PREFIX}/")
    assert backing.list_json_blobs("work_orders/") == []
    assert len(backing.list_json_blobs("dreamland/work_orders/")) == 2


def test_dream_bus_rejects_foreign_target_repo() -> None:
    bus, _ = _bus()
    with pytest.raises(ValueError, match="target_repo"):
        bus.dispatch(
            "PUBLISH",
            wo_id="WO-DRM-BAD-REPO",
            title="Foreign repo",
            target_repo="gra-infra",
            objective="Should be rejected.",
        )


def test_dream_bus_rejects_duplicate_wo_id() -> None:
    bus, _ = _bus()
    bus.dispatch("PUBLISH", wo_id="WO-DRM-DUP-01", title="T", target_repo="project-dreamland", objective="O")
    with pytest.raises(ValueError, match="already exists"):
        bus.dispatch("PUBLISH", wo_id="WO-DRM-DUP-01", title="T2", target_repo="project-dreamland", objective="O2")


def test_dream_bus_get_latest_and_latest_pending() -> None:
    bus, _ = _bus()
    p1 = bus.dispatch("PUBLISH", wo_id="WO-DRM-A1", title="First", target_repo="project-dreamland", objective="O1")
    bus.dispatch("PUBLISH", wo_id="WO-DRM-A2", title="Second", target_repo="dream-mcp-cortex", objective="O2")
    assert bus.dispatch("GET", wo_id="latest_pending")["wo_id"] in {"WO-DRM-A1", "WO-DRM-A2"}
    assert bus.dispatch("GET", wo_id="latest_pending", target_repo="dream-mcp-cortex")["wo_id"] == "WO-DRM-A2"
    bus.dispatch(
        "COMPLETE",
        wo_id="WO-DRM-A1",
        expected_generation=p1["generation"],
        summary="done",
    )
    listed_done = bus.dispatch("LIST", wo_status="COMPLETED")
    assert listed_done["count"] == 1 and listed_done["work_orders"][0]["wo_id"] == "WO-DRM-A1"


def test_dream_bus_complete_enforces_cas_generation_match() -> None:
    bus, _ = _bus()
    pub = bus.dispatch("PUBLISH", wo_id="WO-DRM-CAS-1", title="CAS", target_repo="project-dreamland", objective="O")
    with pytest.raises(GenerationConflictError):
        bus.dispatch(
            "COMPLETE",
            wo_id="WO-DRM-CAS-1",
            expected_generation=pub["generation"] + 99,
            summary="stale",
        )
    ok = bus.dispatch(
        "COMPLETE",
        wo_id="WO-DRM-CAS-1",
        expected_generation=pub["generation"],
        summary="fresh",
        commit_sha="c" * 40,
    )
    assert ok["status"] == "COMPLETED" and ok["generation"] > pub["generation"]


def test_dream_bus_complete_enforces_strict_acceptance_predicates() -> None:
    bus, _ = _bus()
    pub = bus.dispatch(
        "PUBLISH",
        wo_id="WO-DRM-PRED-1",
        title="Pred",
        target_repo="project-dreamland",
        objective="O",
        wo_payload={
            "drp_frame": {
                "acceptance_predicates": [
                    {"op": "==", "path": "/ok_flag", "value": True},
                    {"op": "<=", "path": "/dur_s", "value": 15},
                ]
            }
        },
    )
    # Strict typing: int 1 must NOT satisfy bool True!
    with pytest.raises(ValueError, match="Acceptance predicates failed"):
        bus.dispatch(
            "COMPLETE",
            wo_id="WO-DRM-PRED-1",
            expected_generation=pub["generation"],
            summary="fail bool vs int",
            metrics={"ok_flag": 1, "dur_s": 10.0},
        )
    ok = bus.dispatch(
        "COMPLETE",
        wo_id="WO-DRM-PRED-1",
        expected_generation=pub["generation"],
        summary="pass",
        metrics={"ok_flag": True, "dur_s": 12.5},
    )
    assert ok["acceptance_predicate_report"]["passed"] is True


def test_dream_bus_rejects_secrets_and_nan_and_oversized_payload() -> None:
    bus, _ = _bus()
    with pytest.raises(ScrubberRejectionError):
        bus.dispatch(
            "PUBLISH",
            wo_id="WO-DRM-SEC-1",
            title="Leak",
            target_repo="project-dreamland",
            objective="token sk_live_0123456789abcdef",
        )
    with pytest.raises(ValueError):
        bus.dispatch(
            "PUBLISH",
            wo_id="WO-DRM-NAN-1",
            title="NaN",
            target_repo="project-dreamland",
            objective="bad float",
            wo_payload={"x": float("nan")},
        )
    with pytest.raises(PayloadTooLargeError):
        bus.dispatch(
            "PUBLISH",
            wo_id="WO-DRM-BIG-1",
            title="Big",
            target_repo="project-dreamland",
            objective="oversize",
            wo_payload={"blob": "a" * 300_000},
        )


def test_dream_bus_heartbeat_normalizes_single_lease_prefix() -> None:
    bus, _ = _bus()
    hb = bus.dispatch(
        "HEARTBEAT",
        wo_id="WO-DRM-HB-1",
        phase="PYTEST_LOOP",
        cycle_id="LEASE-LEASE-abc123",
    )
    assert hb["heartbeat"]["cycle_id"] == "LEASE-abc123"


def test_dream_bus_rejects_unknown_action() -> None:
    bus, _ = _bus()
    with pytest.raises(ValueError, match="Unsupported"):
        bus.dispatch("DELETE_EVERYTHING")


def test_inaugural_wo_drm_001_idempotent_completion() -> None:
    bus, _ = _bus()
    r1 = seed_and_complete_inaugural_wo_drm_001(
        bus,
        standalone_commit_sha="d" * 40,
        merkle_head_sha256="e" * 64,
    )
    assert r1["status"] == "COMPLETED" and r1["wo_id"] == INAUGURAL_DREAM_WO_ID
    r2 = seed_and_complete_inaugural_wo_drm_001(
        bus,
        standalone_commit_sha="d" * 40,
        merkle_head_sha256="e" * 64,
    )
    assert r2["already_completed"] is True
    stat = bus.dispatch("STATUS")
    assert stat["inaugural_dream_wo_present"] is True
    assert stat["inaugural_dream_wo_status"] == "COMPLETED"


def test_engine_dream_work_order_bus_mode() -> None:
    backing = InMemoryGcsStore()
    eng = AtDreamSovereignEngine(store=DreamScopedStore(backing))
    res = eng.dream(mode="WORK_ORDER_BUS", bus_action="STATUS")
    assert res["ok"] is True
    assert res["mode"] == "WORK_ORDER_BUS"
    assert res["sovereign_dream_bus_active"] is True


def test_dream_mcp_service_tool9_direct_call() -> None:
    svc = DreamMcpService(DreamScopedStore(InMemoryGcsStore()))
    assert DREAM_TOOL_NAMES[-1] == "dream_work_order_bus"
    pub = svc.call_tool(
        "dream_work_order_bus",
        {
            "action": "PUBLISH",
            "wo_id": "WO-DRM-SVC-1",
            "title": "Service Publish",
            "target_repo": "project-dreamland",
            "objective": "Verify direct tool #9 call.",
        },
    )
    assert pub["ok"] is True
    got = svc.call_tool("dream_work_order_bus", {"action": "GET", "wo_id": "WO-DRM-SVC-1"})
    assert got["found"] is True


def test_http_oauth_dream_work_order_bus_tool9_end_to_end() -> None:
    backing = InMemoryGcsStore()
    app = create_dream_app(
        store=DreamScopedStore(backing),
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(app)
    tok = _oauth_tok(client)
    hdr = {"Authorization": f"Bearer {tok}"}

    pub = client.post(
        "/mcp",
        headers=hdr,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "dream_work_order_bus",
                "arguments": {
                    "action": "PUBLISH",
                    "wo_id": "WO-DRM-HTTP-1",
                    "title": "HTTP Publish",
                    "target_repo": "dream-mcp-cortex",
                    "objective": "End-to-end OAuth tool #9 verification.",
                },
            },
        },
    )
    assert pub.status_code == 200
    sc = pub.json()["result"]["structuredContent"]
    assert sc["ok"] is True and sc["wo_id"] == "WO-DRM-HTTP-1"

    comp = client.post(
        "/mcp",
        headers=hdr,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "dream_work_order_bus",
                "arguments": {
                    "action": "COMPLETE",
                    "wo_id": "WO-DRM-HTTP-1",
                    "expected_generation": sc["generation"],
                    "summary": "Completed via HTTP OAuth.",
                    "commit_sha": "f" * 40,
                },
            },
        },
    )
    assert comp.status_code == 200
    assert comp.json()["result"]["structuredContent"]["status"] == "COMPLETED"


def test_v90_standalone_bundle_passes_all_11_acceptance_predicates(
    v90_standalone_bundle: dict[str, object],
) -> None:
    out = v90_standalone_bundle["out"]
    assert isinstance(out, dict)
    pkt = out["awakening_packet"]
    validate_awakening_packet(pkt)
    assert pkt["bus_compression_telemetry"]["drp5_inline_bytes"] <= 24_576
    assert out["acceptance_predicate_report"]["passed"] is True
    assert out["acceptance_predicate_report"]["total"] == 11
    assert out["acceptance_predicate_report"]["passed_count"] == 11
    sv = pkt["standalone_v90_telemetry"]
    assert sv["d_in"] == 512 and sv["d_core"] == 32
    assert sv["null_space_modes_capacity"] == 480
    assert sv["isometric_embedding_drift_fro"] < 1e-11
    assert sv["post_v90_effective_rank"] >= 60
    assert sv["spurious_noise_laws_admitted"] == 0
    assert sv["sovereign_dream_bus_active"] is True
    assert sv["dream_tool_count"] == 10
    assert sv["inaugural_dream_wo_id"] == INAUGURAL_DREAM_WO_ID
    assert sv["cloud_run_spec"] == "2vCPU-2Gi-300s-min0"
    assert sv["spanner_spend_deferred_0usd"] is True
    assert out["wo_drm_001_receipt"]["status"] == "COMPLETED"


def test_v90_rejects_missing_wo_on_get() -> None:
    bus, _ = _bus()
    got = bus.dispatch("GET", wo_id="WO-DRM-DOES-NOT-EXIST")
    assert got["ok"] is True and got["found"] is False and got["generation"] == 0


def test_v90_list_respects_limit_and_status_filter() -> None:
    bus, _ = _bus()
    for i in range(4):
        bus.dispatch("PUBLISH", wo_id=f"WO-DRM-LIM-{i}", title=f"T{i}", target_repo="project-dreamland", objective="O")
    res = bus.dispatch("LIST", wo_status="PENDING", limit=2)
    assert res["count"] == 2 and res["total_matching"] == 4

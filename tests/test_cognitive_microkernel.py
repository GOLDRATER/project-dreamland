"""Project Dreamland v7.0 — Zero-Bleed Federated MVCC Cognitive Microkernel Tests."""

from __future__ import annotations

import pathlib
import shutil
from typing import Any

import pytest
from fastapi.testclient import TestClient

from dream_mcp import DREAM_RESOURCE_NAME, DREAM_SERVICE_NAME, DREAM_SUPPORTED_SCOPES, VERSION
from dream_mcp.server import DREAM_TOOL_NAMES, DreamScopedStore, create_dream_app
from dreamland.at_dream import AtDreamSovereignEngine, AtomicOverlayStore
from dreamland.autonomy import FreeRunningAutonomyHarness
from dreamland.bus_relay import (
    MAX_DRP50_INLINE_BYTES,
    ProgressHeartbeatWriter,
    validate_awakening_packet,
)
from dreamland.bus_watch import HumanExecutionLease
from dreamland.cognitive_microkernel import (
    CAS_OFFLOAD_THRESHOLD_BYTES,
    MICROKERNEL_CAS_PREFIX,
    MICROKERNEL_MVCC_HEAD_BLOB,
    SPANNER_DDL_PATH,
    FederatedCognitiveMicrokernel,
    MVCCConflictError,
    SpannerPromotionGateEvaluator,
    StaleFencingTokenError,
    TaintLevel,
    TaintViolationError,
    apply_rfc6902_patch,
    compute_effective_taint,
    effective_conflict_scope,
    namespace_taint_ceiling,
    parse_json_pointer,
    patches_are_disjoint,
    run_microkernel_self_verification_assay,
)
from dreamland.sovereign_play import PLAN_57_ID
from dream_mcp.auth import AuthSettings, compute_pkce_s256
from dream_mcp.json_strict import strict_json_dumps
from dream_mcp.scrubber import ScrubberRejectionError
from dream_mcp.store import InMemoryGcsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
JOURNALS_DIR = REPO_ROOT / "docs" / "dreamland" / "journals"
MASTER_KEY = "microkernel-test-master-key-0123456789-abcdef"
OWNER_PASSCODE = "GoldRater-Microkernel-Passcode-2026!"


def _oauth_token(client: TestClient, redirect_uri: str, scope: str) -> str:
    reg = client.post("/oauth/register", json={"client_name": "MK Test App", "redirect_uris": [redirect_uri]})
    assert reg.status_code == 201, reg.text
    client_id = reg.json()["client_id"]
    verifier = "m" * 64 + "A1B2C3D4"
    challenge = compute_pkce_s256(verifier)
    auth_resp = client.post(
        "/oauth/authorize",
        data={
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "scope": scope,
            "state": "mk-state",
            "passcode": OWNER_PASSCODE,
        },
        follow_redirects=False,
    )
    assert auth_resp.status_code == 302, auth_resp.text
    code = auth_resp.headers["location"].split("code=")[1].split("&")[0]
    tok_resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": client_id,
            "code_verifier": verifier,
        },
    )
    assert tok_resp.status_code == 200, tok_resp.text
    return str(tok_resp.json()["access_token"])


def _mcp_call(client: TestClient, token: str, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    resp = client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["result"]


def test_rfc6902_pointer_escapes_ops_nan_and_scrubber() -> None:
    assert parse_json_pointer("/a~1b/c~0d") == ("a/b", "c~d")
    base = {"a/b": {"c~d": 1}, "items": ["x", "y"]}
    patched = apply_rfc6902_patch(
        base,
        [
            {"op": "test", "path": "/a~1b/c~0d", "value": 1},
            {"op": "replace", "path": "/a~1b/c~0d", "value": 2},
            {"op": "add", "path": "/items/-", "value": "z"},
            {"op": "remove", "path": "/items/0"},
        ],
    )
    assert patched == {"a/b": {"c~d": 2}, "items": ["y", "z"]}

    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    tok = mk.acquire_lease(session_id="s1", surface_id="ide")["fencing_token"]
    with pytest.raises(ValueError, match="NaN|finite|float"):
        mk.commit_patch(
            session_id="s1",
            surface_id="ide",
            namespace="core.test",
            slot_key="nan",
            base_revision=0,
            fencing_token=tok,
            patch_ops=[{"op": "add", "path": "/x", "value": float("nan")}],
        )
    with pytest.raises(ScrubberRejectionError):
        mk.commit_patch(
            session_id="s1",
            surface_id="ide",
            namespace="core.test",
            slot_key="sec",
            base_revision=0,
            fencing_token=tok,
            patch_ops=[{"op": "add", "path": "/k", "value": "AIza" + "B" * 35}],
        )


def test_multi_surface_disjoint_auto_rebase_four_surfaces() -> None:
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    sid = "SES-FOUR-SURFACES"
    tok = mk.acquire_lease(session_id=sid, surface_id="ide")["fencing_token"]
    mk.commit_patch(
        session_id=sid,
        surface_id="ide",
        namespace="core.workspace",
        slot_key="plan",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[
            {"op": "add", "path": "/chat", "value": "v0"},
            {"op": "add", "path": "/mobile", "value": "v0"},
            {"op": "add", "path": "/browser", "value": "v0"},
            {"op": "add", "path": "/ide", "value": "v0"},
        ],
        taint_level=TaintLevel.VERIFIED_WORKSPACE,
    )
    for surf, key in (
        ("gemini-chat", "chat"),
        ("mobile-live", "mobile"),
        ("browser", "browser"),
        ("ide", "ide"),
    ):
        res = mk.commit_patch(
            session_id=sid,
            surface_id=surf,
            namespace="core.workspace",
            slot_key="plan",
            base_revision=1,
            fencing_token=tok,
            patch_ops=[{"op": "replace", "path": f"/{key}", "value": f"done-{surf}"}],
            taint_level=TaintLevel.TRUSTED_USER,
        )
        if surf != "gemini-chat":
            assert res["rebased"] is True
    snap = mk.read_snapshot(session_id=sid, namespace="core.workspace", slot_key="plan")
    assert snap["revision"] == 5
    assert snap["value"] == {
        "chat": "done-gemini-chat",
        "mobile": "done-mobile-live",
        "browser": "done-browser",
        "ide": "done-ide",
    }


def test_overlapping_path_conflict_abort() -> None:
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    tok = mk.acquire_lease(session_id="s-ov", surface_id="chat")["fencing_token"]
    mk.commit_patch(
        session_id="s-ov",
        surface_id="chat",
        namespace="core.plan",
        slot_key="slot",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/goal", "value": "a"}],
    )
    mk.commit_patch(
        session_id="s-ov",
        surface_id="chat",
        namespace="core.plan",
        slot_key="slot",
        base_revision=1,
        fencing_token=tok,
        patch_ops=[{"op": "replace", "path": "/goal", "value": "b"}],
    )
    with pytest.raises(MVCCConflictError):
        mk.commit_patch(
            session_id="s-ov",
            surface_id="mobile",
            namespace="core.plan",
            slot_key="slot",
            base_revision=1,
            fencing_token=tok,
            patch_ops=[{"op": "replace", "path": "/goal", "value": "clobber"}],
        )


def test_ancestor_vs_descendant_conflict_abort() -> None:
    assert patches_are_disjoint(
        [{"op": "replace", "path": "/cfg", "value": {"a": 1}}],
        [{"op": "replace", "path": "/cfg/a", "value": 2}],
    ) is False
    assert patches_are_disjoint(
        [{"op": "replace", "path": "/cfg/a", "value": 1}],
        [{"op": "replace", "path": "/cfg/b", "value": 2}],
    ) is True


def test_array_shift_widening_vs_fixed_index_replace() -> None:
    scope_rm, widened_rm = effective_conflict_scope({"op": "remove", "path": "/items/0"})
    assert scope_rm == ("items",) and widened_rm is True
    scope_rep, widened_rep = effective_conflict_scope({"op": "replace", "path": "/items/1", "value": "q"})
    assert scope_rep == ("items", "1") and widened_rep is False

    assert patches_are_disjoint(
        [{"op": "remove", "path": "/items/0"}],
        [{"op": "replace", "path": "/items/1", "value": "q"}],
    ) is False
    assert patches_are_disjoint(
        [{"op": "add", "path": "/items/-", "value": "d"}],
        [{"op": "replace", "path": "/items/1", "value": "q"}],
    ) is False
    assert patches_are_disjoint(
        [{"op": "replace", "path": "/items/0", "value": "x"}],
        [{"op": "replace", "path": "/items/2", "value": "z"}],
    ) is True

    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    tok = mk.acquire_lease(session_id="s-arr", surface_id="ide")["fencing_token"]
    mk.commit_patch(
        session_id="s-arr",
        surface_id="ide",
        namespace="core.arr",
        slot_key="k",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/items", "value": ["a", "b", "c"]}],
    )
    mk.commit_patch(
        session_id="s-arr",
        surface_id="chat",
        namespace="core.arr",
        slot_key="k",
        base_revision=1,
        fencing_token=tok,
        patch_ops=[{"op": "replace", "path": "/items/0", "value": "A"}],
    )
    rb = mk.commit_patch(
        session_id="s-arr",
        surface_id="mobile",
        namespace="core.arr",
        slot_key="k",
        base_revision=1,
        fencing_token=tok,
        patch_ops=[{"op": "replace", "path": "/items/2", "value": "C"}],
    )
    assert rb["rebased"] is True
    assert mk.read_snapshot(session_id="s-arr", namespace="core.arr", slot_key="k")["value"]["items"] == ["A", "b", "C"]


def test_failed_rfc6902_test_op_aborts_commit() -> None:
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    tok = mk.acquire_lease(session_id="s-t", surface_id="ide")["fencing_token"]
    mk.commit_patch(
        session_id="s-t",
        surface_id="ide",
        namespace="core.t",
        slot_key="k",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/v", "value": 42}],
    )
    with pytest.raises((MVCCConflictError, ValueError)):
        mk.commit_patch(
            session_id="s-t",
            surface_id="ide",
            namespace="core.t",
            slot_key="k",
            base_revision=1,
            fencing_token=tok,
            patch_ops=[
                {"op": "test", "path": "/v", "value": 99},
                {"op": "replace", "path": "/v", "value": 100},
            ],
        )


def test_kleppmann_monotonic_zombie_fencing_under_clock_skew() -> None:
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    t1 = mk.acquire_lease(session_id="s-f", surface_id="chat", now_epoch_s=2_000_000_000.0)["fencing_token"]
    t2 = mk.acquire_lease(session_id="s-f", surface_id="mobile", now_epoch_s=1_500_000_000.0)["fencing_token"]
    assert t2 == t1 + 1
    with pytest.raises(StaleFencingTokenError):
        mk.commit_patch(
            session_id="s-f",
            surface_id="chat",
            namespace="core.f",
            slot_key="k",
            base_revision=0,
            fencing_token=t1,
            patch_ops=[{"op": "add", "path": "/z", "value": "stale"}],
        )


def test_human_execution_lease_fencing_token_and_heartbeat(tmp_path: pathlib.Path) -> None:
    man = tmp_path / "active_bus_lease.json"
    sen = tmp_path / "DREAMLAND_LEASE_REVOKE"
    l1 = HumanExecutionLease.grant(lease_minutes=10.0, max_work_orders=2, manifest_path=man, revoke_sentinel_path=sen)
    assert l1.fencing_token == 1
    l2 = HumanExecutionLease.grant(lease_minutes=10.0, max_work_orders=2, manifest_path=man, revoke_sentinel_path=sen)
    assert l2.fencing_token == 2
    store = InMemoryGcsStore()
    hb = ProgressHeartbeatWriter(store, wo_id="WO-GRA-DRM-TEST", cycle_id="CYC-T")
    rec = hb.beat(
        phase="CLAIMED",
        epoch=1,
        total_epochs=1,
        merkle_head_sha256="a" * 64,
        status="RUNNING",
        fencing_token=l2.fencing_token,
    )
    assert rec["fencing_token"] == 2
    persisted, _ = store.read_json(hb.blob_path)
    assert isinstance(persisted, dict) and persisted["fencing_token"] == 2


def test_biba_taint_direct_blocking_and_cave_wall_allowance() -> None:
    assert namespace_taint_ceiling("web.notes") == TaintLevel.UNTRUSTED_WEB
    assert namespace_taint_ceiling("sensory.raw.cam") == TaintLevel.UNTRUSTED_WEB
    assert namespace_taint_ceiling("core.state") == TaintLevel.VERIFIED_WORKSPACE
    assert namespace_taint_ceiling("exec.shell") == TaintLevel.VERIFIED_WORKSPACE
    assert namespace_taint_ceiling("infra.deploy") == TaintLevel.VERIFIED_WORKSPACE

    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    tok = mk.acquire_lease(session_id="s-ta", surface_id="browser")["fencing_token"]
    ok_web = mk.commit_patch(
        session_id="s-ta",
        surface_id="browser",
        namespace="web.scratch",
        slot_key="p",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/txt", "value": "hello"}],
        taint_level=TaintLevel.UNTRUSTED_WEB,
    )
    assert ok_web["effective_taint"] == int(TaintLevel.UNTRUSTED_WEB)
    ok_raw = mk.commit_patch(
        session_id="s-ta",
        surface_id="browser",
        namespace="sensory.raw.lidar",
        slot_key="f",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/z", "value": 1.2}],
        taint_level=TaintLevel.UNTRUSTED_WEB,
    )
    assert ok_raw["effective_taint"] == int(TaintLevel.UNTRUSTED_WEB)
    for blocked_ns in ("core.state", "exec.commands", "infra.terraform"):
        with pytest.raises(TaintViolationError):
            mk.commit_patch(
                session_id="s-ta",
                surface_id="browser",
                namespace=blocked_ns,
                slot_key="bad",
                base_revision=0,
                fencing_token=tok,
                patch_ops=[{"op": "add", "path": "/x", "value": 1}],
                taint_level=TaintLevel.UNTRUSTED_WEB,
            )


def test_biba_taint_transitive_propagation_blocks_laundering() -> None:
    assert compute_effective_taint(TaintLevel.TRUSTED_USER, [TaintLevel.UNTRUSTED_WEB]) == int(TaintLevel.UNTRUSTED_WEB)
    mk = FederatedCognitiveMicrokernel(InMemoryGcsStore())
    tok = mk.acquire_lease(session_id="s-tr", surface_id="browser")["fencing_token"]
    mk.commit_patch(
        session_id="s-tr",
        surface_id="browser",
        namespace="web.feed",
        slot_key="item1",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/body", "value": "untrusted"}],
        taint_level=TaintLevel.UNTRUSTED_WEB,
    )
    with pytest.raises(TaintViolationError):
        mk.commit_patch(
            session_id="s-tr",
            surface_id="ide",
            namespace="exec.plan",
            slot_key="step1",
            base_revision=0,
            fencing_token=tok,
            patch_ops=[{"op": "add", "path": "/cmd", "value": "noop"}],
            taint_level=TaintLevel.TRUSTED_USER,
            depends_on_frames=["web.feed:item1"],
        )


def test_cas_32kib_gzip_offload_dedup_hydration_and_corruption_check() -> None:
    store = InMemoryGcsStore()
    mk = FederatedCognitiveMicrokernel(store)
    tok = mk.acquire_lease(session_id="s-cas", surface_id="ide")["fencing_token"]
    big = "X" * (CAS_OFFLOAD_THRESHOLD_BYTES + 2048)
    c1 = mk.commit_patch(
        session_id="s-cas",
        surface_id="ide",
        namespace="sensory.raw.buf",
        slot_key="b1",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/data", "value": big}],
        taint_level=TaintLevel.UNTRUSTED_WEB,
    )
    c2 = mk.commit_patch(
        session_id="s-cas",
        surface_id="ide",
        namespace="sensory.raw.buf",
        slot_key="b2",
        base_revision=0,
        fencing_token=tok,
        patch_ops=[{"op": "add", "path": "/data", "value": big}],
        taint_level=TaintLevel.UNTRUSTED_WEB,
    )
    assert c1["cas_offloaded"] is True and c1["cas_deduplicated"] is False
    assert c2["cas_offloaded"] is True and c2["cas_deduplicated"] is True
    blob_path = c1["cas_ref"]["blob_path"]
    assert blob_path.startswith(MICROKERNEL_CAS_PREFIX)
    assert blob_path.endswith(".json.gz")

    no_hyd = mk.read_snapshot(session_id="s-cas", namespace="sensory.raw.buf", slot_key="b1", hydrate_cas=False)
    assert no_hyd["value"] is None and no_hyd["frame"]["cas_hydrated"] is False
    hyd = mk.read_snapshot(session_id="s-cas", namespace="sensory.raw.buf", slot_key="b1", hydrate_cas=True)
    assert hyd["value"]["data"] == big and hyd["frame"]["cas_hydrated"] is True

    # Corrupt stored payload digest check (valid gzip containing tampered content)
    import base64
    import gzip

    env_doc, _ = store.read_json(blob_path)
    assert isinstance(env_doc, dict)
    tampered_bytes = strict_json_dumps({"data": "TAMPERED"}).encode("utf-8")
    corrupt = dict(env_doc)
    corrupt["gzip_b64"] = base64.b64encode(gzip.compress(tampered_bytes, compresslevel=6, mtime=0)).decode("ascii")
    store.write_json(blob_path, corrupt, if_generation_match=None)
    with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
        mk.read_snapshot(session_id="s-cas", namespace="sensory.raw.buf", slot_key="b1", hydrate_cas=True)


def test_dormant_spanner_ddl_and_zero_dollar_promotion_gate() -> None:
    ddl_path = REPO_ROOT / SPANNER_DDL_PATH
    assert ddl_path.exists()
    sql = ddl_path.read_text(encoding="utf-8")
    for tbl in (
        "SurfaceLeases",
        "WorkingMemoryFrames",
        "ContentAddressedBlobs",
        "TaintFlowAuditLog",
    ):
        assert f"CREATE TABLE {tbl}" in sql
    assert "CREATE INDEX WorkingMemoryFramesByTaint" in sql
    gate = SpannerPromotionGateEvaluator()
    low = gate.evaluate(p95_cas_retries=0.5)
    assert low["spanner_promotion_triggered"] is False
    assert low["net_mature_utility_bits"] < 0.0
    assert low["spanner_spend_deferred_0usd"] is True
    assert low["human_fiduciary_signoff_required"] is True
    mid = gate.evaluate(p95_cas_retries=3.0)
    assert mid["spanner_promotion_triggered"] is False
    assert mid["net_mature_utility_bits"] < 0.0
    assert mid["spanner_spend_deferred_0usd"] is True
    high = gate.evaluate(p95_cas_retries=6.0)
    assert high["spanner_promotion_triggered"] is True
    assert high["net_mature_utility_bits"] > 0.0
    assert high["spanner_spend_deferred_0usd"] is True
    assert high["autonomous_purchase_execution_permitted"] is False


def test_http_oauth_dream_cognitive_microkernel_and_scoped_store() -> None:
    backing = InMemoryGcsStore()
    scoped = DreamScopedStore(backing)
    dream_app = create_dream_app(
        store=scoped,
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(dream_app)
    assert VERSION == "15.2.0"
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert DREAM_TOOL_NAMES[3] == "dream_cognitive_microkernel"

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["tool_count"] == 10

    tok = _oauth_token(client, "https://oauth.googleusercontent.com/callback/mk", " ".join(DREAM_SUPPORTED_SCOPES))
    assert DREAM_RESOURCE_NAME == "Dream" and DREAM_SERVICE_NAME == "dream-mcp-cortex"

    l1 = _mcp_call(client, tok, "dream_cognitive_microkernel", {"action": "ACQUIRE_LEASE", "session_id": "http-s", "surface_id": "chat"})
    assert l1["isError"] is False
    f1 = l1["structuredContent"]["fencing_token"]
    l2 = _mcp_call(client, tok, "dream_cognitive_microkernel", {"action": "ACQUIRE_LEASE", "session_id": "http-s", "surface_id": "ide"})
    f2 = l2["structuredContent"]["fencing_token"]

    stale = _mcp_call(
        client,
        tok,
        "dream_cognitive_microkernel",
        {
            "action": "COMMIT_PATCH",
            "session_id": "http-s",
            "surface_id": "chat",
            "namespace": "core.ws",
            "slot_key": "s",
            "base_revision": 0,
            "fencing_token": f1,
            "patch_ops": [{"op": "add", "path": "/a", "value": 1}],
        },
    )
    assert stale["isError"] is True and stale["structuredContent"]["error_code"] == "STALE_FENCING_TOKEN"

    taint = _mcp_call(
        client,
        tok,
        "dream_cognitive_microkernel",
        {
            "action": "COMMIT_PATCH",
            "session_id": "http-s",
            "surface_id": "browser",
            "namespace": "exec.cmd",
            "slot_key": "s",
            "base_revision": 0,
            "fencing_token": f2,
            "patch_ops": [{"op": "add", "path": "/a", "value": 1}],
            "taint_level": "UNTRUSTED_WEB",
        },
    )
    assert taint["isError"] is True and taint["structuredContent"]["error_code"] == "TAINT_VIOLATION"

    ok = _mcp_call(
        client,
        tok,
        "dream_cognitive_microkernel",
        {
            "action": "COMMIT_PATCH",
            "session_id": "http-s",
            "surface_id": "ide",
            "namespace": "core.ws",
            "slot_key": "s",
            "base_revision": 0,
            "fencing_token": f2,
            "patch_ops": [{"op": "add", "path": "/a", "value": 1}],
            "taint_level": "VERIFIED_WORKSPACE",
        },
    )
    assert ok["isError"] is False

    conflict = _mcp_call(
        client,
        tok,
        "dream_cognitive_microkernel",
        {
            "action": "COMMIT_PATCH",
            "session_id": "http-s",
            "surface_id": "chat",
            "namespace": "core.ws",
            "slot_key": "s",
            "base_revision": 0,
            "fencing_token": f2,
            "patch_ops": [{"op": "replace", "path": "/a", "value": 2}],
        },
    )
    assert conflict["isError"] is True and conflict["structuredContent"]["error_code"] == "MVCC_CONFLICT"

    audit = _mcp_call(client, tok, "dream_cognitive_microkernel", {"action": "AUDIT_MICROKERNEL", "session_id": "http-s"})
    assert audit["isError"] is False and audit["structuredContent"]["spanner_spend_deferred_0usd"] is True
    assert backing.read_json(MICROKERNEL_MVCC_HEAD_BLOB)[0] is not None


def test_gra_at_dream_microkernel_and_byzantine_bridge() -> None:
    store = InMemoryGcsStore()
    dream_app = create_dream_app(
        store=DreamScopedStore(store),
        auth_settings=AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE),
    )
    client = TestClient(dream_app)
    assert len(DREAM_TOOL_NAMES) == 10
    assert client.get("/health").json()["tool_count"] == 10

    tok = _oauth_token(client, "https://oauth.googleusercontent.com/callback/dream", "mcp:tools dream:cortex")
    mk_res = _mcp_call(client, tok, "dream", {"mode": "MICROKERNEL", "action": "AUDIT_MICROKERNEL"})
    assert mk_res["isError"] is False
    assert mk_res["structuredContent"]["spanner_spend_deferred_0usd"] is True

    byz_res = _mcp_call(client, tok, "dream", {"mode": "BYZANTINE", "episodes": 64, "seed": 42})
    assert byz_res["isError"] is False
    assert byz_res["structuredContent"]["cross_domain_bridge_verified"] is True
    assert byz_res["structuredContent"]["byzantine_simultaneous_fault_recall"] >= 0.95


def test_microkernel_self_verification_assay_and_v61_v70_drp50_chain(
    v61_v70_microkernel_chain_bundle: dict[str, Any],
) -> None:
    v61 = v61_v70_microkernel_chain_bundle["v61"]
    v70 = v61_v70_microkernel_chain_bundle["v70"]
    sdir = v61_v70_microkernel_chain_bundle["sdir"]
    pkt61 = v61["awakening_packet"]
    validate_awakening_packet(pkt61)
    assert len(strict_json_dumps(pkt61).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert pkt61["sovereign_play_telemetry"]["post_v61_effective_rank"] == 54
    assert pkt61["sovereign_play_telemetry"]["plan57_preserved_proposed"] is True

    assay = v70["microkernel_assay"]
    for flag in (
        "mvcc_disjoint_rebase_verified",
        "overlapping_conflict_abort_verified",
        "array_shift_conflict_verified",
        "zombie_fencing_token_rejected",
        "taint_lattice_isolation_verified",
        "cas_32kib_offload_verified",
        "spanner_spend_deferred_0usd",
    ):
        assert assay[flag] is True
    pkt70 = v70["awakening_packet"]
    validate_awakening_packet(pkt70)
    assert len(strict_json_dumps(pkt70).encode("utf-8")) <= MAX_DRP50_INLINE_BYTES
    assert pkt70["microkernel_telemetry"]["post_v70_effective_rank"] == 55
    assert pkt70["microkernel_telemetry"]["dream_tool_count"] == 8
    assert pkt70["microkernel_telemetry"]["gra_tool_count"] == 12
    assert PLAN_57_ID in {p["plan_id"] for p in v70["full_snapshot"]["horizon_queue"]["fulfilled"]}
    assert (sdir / "mvcc_head.json").exists()

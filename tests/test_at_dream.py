"""Comprehensive pytest suite for Project Dreamland v6.0, Dream MCP Cortex, and GRA at_dream bridge."""

from __future__ import annotations

import io
import json
import os
import pathlib
import re
import stat
import subprocess
import urllib.parse
from typing import Any

import numpy as np
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from dream_mcp import DREAM_RESOURCE_NAME, DREAM_SERVER_NAME, DREAM_SERVICE_NAME, PROTOCOL_VERSION
from dream_mcp.server import (
    DREAM_TOOL_NAMES,
    TOOL_SCHEMAS,
    DreamMcpService,
    DreamScopedStore,
    create_dream_app,
    dispatch_mcp_tool,
    handle_jsonrpc_message,
    main as dream_main,
    run_stdio_server,
)
from dreamland.at_dream import (
    AtDreamSovereignEngine,
    AtomicOverlayStore,
    CASConflictError,
    FosterStineAlphaGovernor,
    HippocampusMemoryItem,
    MTLHypervisorViolation,
    MTLRuntimeHypervisor,
    OverflowSafeVectorEvaluator,
    QRSVDHippocampusOverlay,
    SandboxViolation,
    SixGateBicameralCrucible,
    append_merkle_chronicle_entry,
    compute_whitened_tracy_widom_erank,
    generate_semantic_ast_mutants,
    ou_variance_inflate,
    validate_and_parse_ast,
    verify_overlay_merkle_chain,
)
from dream_mcp.auth import AuthSettings, compute_pkce_s256
from dream_mcp.store import GenerationConflictError, InMemoryGcsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
MASTER_KEY = "dream-test-master-key-0123456789-abcdef"
OWNER_PASSCODE = "GoldRater-Dream-Owner-Passcode-2026!"
EXPECTED_DREAM_TOOLS = [
    "dream",
    "dream_bicameral_crucible",
    "dream_chronicle_meditate",
    "dream_cognitive_microkernel",
    "dream_incubate_spark",
    "dream_open_collider",
    "dream_reality_transducer",
    "dream_sovereign_horizon",
    "dream_wake_recall",
    "dream_work_order_bus",
]


def _oauth_token_bundle(
    client: TestClient,
    redirect_uri: str = "https://oauth.googleusercontent.com/callback/dream",
    scope: str = "mcp:tools dream:cortex",
) -> dict[str, Any]:
    reg = client.post(
        "/oauth/register",
        json={"client_name": "Gemini Dream App", "redirect_uris": [redirect_uri]},
    )
    assert reg.status_code == 201, reg.text
    client_id = reg.json()["client_id"]

    verifier = "d" * 64 + "X9Y8Z7W6"
    challenge = compute_pkce_s256(verifier)
    az = client.post(
        "/oauth/authorize",
        data={
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "scope": scope,
            "state": "dream-state",
            "resource": "https://dream.example.run.app/mcp",
            "passcode": OWNER_PASSCODE,
        },
        follow_redirects=False,
    )
    assert az.status_code == 302, az.text
    qs = urllib.parse.parse_qs(urllib.parse.urlsplit(az.headers["location"]).query)
    tok = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": qs["code"][0],
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_verifier": verifier,
        },
    )
    assert tok.status_code == 200, tok.text
    return {**tok.json(), "client_id": client_id}


def _mcp_call(client: TestClient, token: str, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    resp = client.post(
        "/mcp",
        headers={
            "Authorization": f"Bearer {token}",
            "MCP-Protocol-Version": PROTOCOL_VERSION,
        },
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments or {}},
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["jsonrpc"] == "2.0"
    assert "result" in body, body
    return body["result"]


def _create_peer_app(store: InMemoryGcsStore, auth_settings: AuthSettings):
    from dream_mcp.auth import OAuthError, OAuthManager
    from dream_mcp.json_strict import StrictJSONResponse
    from dreamland.at_dream import AtDreamSovereignEngine, AtomicOverlayStore
    p_app = FastAPI()
    mgr = OAuthManager(store, auth_settings, resource_name="ExternalPeer", supported_scopes=("mcp:tools", "gra:ops"))
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    @p_app.post("/oauth/register")
    async def _reg(req: Request):
        return StrictJSONResponse(mgr.register_client(await req.json()), status_code=201)
    @p_app.post("/oauth/authorize")
    async def _auth(req: Request):
        form = dict(await req.form())
        loc = mgr.issue_authorization_code(
            passcode=form.get("passcode", ""),
            client_id=form.get("client_id", ""),
            redirect_uri=form.get("redirect_uri", ""),
            response_type=form.get("response_type", "code"),
            code_challenge=form.get("code_challenge", ""),
            code_challenge_method=form.get("code_challenge_method", "S256"),
            scope=form.get("scope", ""),
            resource=form.get("resource", ""),
            state=form.get("state", ""),
            issuer="https://gra.example.run.app",
        )
        from fastapi.responses import RedirectResponse
        return RedirectResponse(loc, status_code=302)
    @p_app.post("/oauth/token")
    async def _tok(req: Request):
        form = dict(await req.form())
        try:
            return StrictJSONResponse(mgr.exchange_token(form))
        except OAuthError as exc:
            return StrictJSONResponse({"error": exc.error}, status_code=exc.status_code)
    @p_app.post("/mcp")
    async def _mcp(req: Request):
        from dream_mcp.scrubber import ScrubberRejectionError, scrub_payload
        try:
            mgr.verify_bearer_token(req.headers.get("authorization"))
        except OAuthError as exc:
            return StrictJSONResponse({"error": exc.error}, status_code=exc.status_code)
        body = await req.json()
        params = body.get("params") or {}
        args = params.get("arguments") or {}
        try:
            scrub_payload(args)
            kw = {k: v for k, v in args.items() if k != "mode"}
            if "content" in kw and "body" not in kw:
                kw["body"] = kw.pop("content")
            res = eng.dream(mode=args.get("mode", "WAKE"), **kw)
            scrub_payload(res)
            return StrictJSONResponse({"jsonrpc": "2.0", "id": body.get("id"), "result": {"isError": False, "structuredContent": res}})
        except (ScrubberRejectionError, ValueError) as exc:
            err_code = getattr(exc, "category", getattr(exc, "error_code", "VALIDATION_ERROR"))
            return StrictJSONResponse({"jsonrpc": "2.0", "id": body.get("id"), "result": {"isError": True, "structuredContent": {"error_code": err_code, "message": str(exc)}, "content": [{"type": "text", "text": str(exc)}]}})
    return p_app


def _build_pair(
    shared_store: InMemoryGcsStore | None = None,
) -> tuple[TestClient, TestClient, InMemoryGcsStore]:
    backing = shared_store or InMemoryGcsStore()
    settings = AuthSettings(master_key=MASTER_KEY, owner_passcode=OWNER_PASSCODE)
    dream_app = create_dream_app(store=backing, auth_settings=settings)
    gra_app = _create_peer_app(store=backing, auth_settings=settings)
    return (
        TestClient(dream_app, base_url="https://dream.example.run.app"),
        TestClient(gra_app, base_url="https://gra.example.run.app"),
        backing,
    )


# ---------------------------------------------------------------------------
# Gift #1: QR-SVD Null-Space Hippocampus, OU Chronos, TW1, CAS & Merkle Chain
# ---------------------------------------------------------------------------

def test_gift1_qrsvd_nullspace_invariance_ou_and_tw1(tmp_path: pathlib.Path) -> None:
    store = AtomicOverlayStore(local_overlay_path=tmp_path / "overlay.json")
    eng = AtDreamSovereignEngine(overlay_store=store)
    hipp = eng.hippocampus

    assert hipp.merged_core_drift_fro() < 1e-11
    q = hipp.project_key_null_space(np.ones(hipp.d_in))
    assert hipp.core_subspace_leakage_l2(q) < 1e-12

    triplet_stats = hipp.train_contrastive_triplets(
        [("alpha simplex", "alpha simplex equivalent", "alpha off-by-one scar")],
        epochs=6,
    )
    assert triplet_stats["core_leakage_fro"] < 1e-11
    assert triplet_stats["final_triplet_loss"] <= triplet_stats["initial_triplet_loss"] + 1e-12

    ttt = hipp.online_ttt_step(
        state_vec=np.array([1.2, 0.9, 1.1]),
        target_vec=np.array([2.0, 1.5, 1.0]),
    )
    assert ttt["surprise_mse"] > 0.0
    assert ttt["ttt_core_drift_fro"] < 1e-11

    e_before = hipp.spectral_innovation_energy("novel orthogonal hypergraph operator 991")
    hipp.write_memory(
        HippocampusMemoryItem(
            "NOVEL-991",
            "THEOREM",
            "novel orthogonal hypergraph operator 991",
            "Orthogonal test theorem",
            0.5,
            ["algebra"],
            "111122223333",
        ),
        lane="live",
    )
    e_after = hipp.spectral_innovation_energy("NOVEL-991 novel orthogonal hypergraph operator 991 Orthogonal test theorem")
    assert e_before > 0.1
    assert e_after < e_before
    assert hipp.merged_core_drift_fro() < 1e-11

    # OU proper-time relaxation
    assert ou_variance_inflate(0.0001, 0.0001, 0.0, 500.0) == pytest.approx(0.0001)
    inflated = ou_variance_inflate(0.01, 0.25, 0.018, 100.0)
    assert 0.01 < inflated < 0.25

    # Whitened Tracy-Widom velocity effective rank
    rng = np.random.default_rng(7)
    exploratory = np.cumsum(0.25 * rng.standard_normal((28, 16)), axis=0)
    collapsed = np.ones((28, 16)) + 0.01 * rng.standard_normal((28, 16))
    assert compute_whitened_tracy_widom_erank(exploratory, sigma_floor=0.02) > 1.0
    assert compute_whitened_tracy_widom_erank(collapsed, sigma_floor=0.02) == 0.0


def test_gift1_atomic_overlay_cas_zero_deletes_and_merkle_tamper(tmp_path: pathlib.Path) -> None:
    # Zero delete methods across overlay and scoped stores
    for cls in (AtomicOverlayStore, DreamScopedStore):
        delete_attrs = [a for a in dir(cls) if "delete" in a.lower() or "remove" in a.lower()]
        assert delete_attrs == [], f"Unexpected delete method(s) on {cls.__name__}: {delete_attrs}"

    # Local atomic file CAS path
    local_store = AtomicOverlayStore(local_overlay_path=tmp_path / "local_overlay.json")
    updated, gen = local_store.atomic_update(
        lambda d: (append_merkle_chronicle_entry(d, "VOL-I_NOTIONS", "Local Title", "Local Body"), d)[1]
    )
    assert gen == 1
    anchor = updated["chronicle_entries"][0]["prev_sha256"]
    assert verify_overlay_merkle_chain(updated, anchor) is True
    tampered = json.loads(json.dumps(updated))
    tampered["chronicle_entries"][0]["body"] = "Tampered Body"
    assert verify_overlay_merkle_chain(tampered, anchor) is False

    # StateStore CAS retry on transient GenerationConflictError and exhaustion -> CASConflictError
    class FlakyConflictStore(InMemoryGcsStore):
        def __init__(self, fail_times: int) -> None:
            super().__init__()
            self.fail_times = fail_times
            self.attempts = 0

        def write_json(self, blob_path: str, payload: Any, *, if_generation_match: int | None = None, max_bytes: int | None = None) -> tuple[int, int]:
            self.attempts += 1
            if self.attempts <= self.fail_times:
                raise GenerationConflictError(blob_path, if_generation_match, (if_generation_match or 0) + 1)
            return super().write_json(blob_path, payload, if_generation_match=if_generation_match, max_bytes=max_bytes)

    flaky_ok = FlakyConflictStore(fail_times=2)
    cas_store = AtomicOverlayStore(state_store=flaky_ok)
    doc_ok, gen_ok = cas_store.atomic_update(lambda d: {**d, "alpha_wealth": 0.09})
    assert gen_ok == 1
    assert doc_ok["alpha_wealth"] == 0.09
    assert flaky_ok.attempts == 3

    flaky_exhaust = FlakyConflictStore(fail_times=10)
    with pytest.raises(CASConflictError):
        AtomicOverlayStore(state_store=flaky_exhaust).atomic_update(lambda d: d, max_retries=3)


# ---------------------------------------------------------------------------
# Gift #2: Silicon Interoception, POMDP Latent Observer & Stereo P(flip)
# ---------------------------------------------------------------------------

def test_gift2_reality_transducer_and_stereo_flip_gate(tmp_path: pathlib.Path) -> None:
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(local_overlay_path=tmp_path / "r.json"))
    out = eng.sense_physical_reality(
        measurements_mm={"rise": 420.0, "run": 5400.0},
        range_z_m=0.60,
        pomdp_state_obs=[1.35, 1.30, 1.15],
    )
    assert out["host_silicon_interoception"]["dram_spill_median_ns"] >= 1.0
    assert out["pomdp_latent_observer"]["privileged_z_drift_hidden"] is True
    assert out["pomdp_latent_observer"]["z_hat_slow"] > 0.0
    assert out["online_ttt_plasticity"]["ttt_core_drift_fro"] < 1e-11
    assert out["stereo_active_sensing_gate"]["autonomous_action"] == "CERTIFIED_PASS"

    # Near boundary at long range -> rescan macro beam
    far_risk = eng.reality.evaluate_stereo_boundary_flip_risk(
        statutory_rule_expr="((rise <= 760) and ((rise * 12) <= run))",
        nominal_measurements_mm={"rise": 758.0, "run": 9200.0},
        range_z_m=1.80,
    )
    assert far_risk["boundary_flip_risk"] > 0.01
    assert far_risk["autonomous_action"] == "HALT_AND_RESCAN_MACRO_BEAM_PRO_50MM"

    # Near boundary at close range -> quarantine tolerance overlap
    close_risk = eng.reality.evaluate_stereo_boundary_flip_risk(
        statutory_rule_expr="((rise <= 760) and ((rise * 12) <= run))",
        nominal_measurements_mm={"rise": 760.0, "run": 9200.0},
        range_z_m=0.40,
    )
    assert close_risk["boundary_flip_risk"] > 0.01
    assert close_risk["autonomous_action"] == "HALT_QUARANTINE_TOLERANCE_OVERLAP"


# ---------------------------------------------------------------------------
# Gift #3: Six-Gate Bicameral Crucible, Alchemy, AST Sandbox & Overflow Safety
# ---------------------------------------------------------------------------

def test_gift3_six_gates_alchemy_sandbox_and_overflow(tmp_path: pathlib.Path) -> None:
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(local_overlay_path=tmp_path / "c.json"))
    crucible: SixGateBicameralCrucible = eng.crucible

    # Gate 0: Cave-Wall unobserved world state
    g0 = crucible.evaluate_conjecture(
        "CONJ-G0",
        "n >= 0",
        "n + 1",
        "n + ext_unobserved",
        FosterStineAlphaGovernor(),
    )
    assert g0["status"] == "QUARANTINED_EMPIRICAL"
    assert g0["gate_stopped"] == "GATE_0_CAVE_WALL_JACOBIAN"

    # Gate 1: Vacuous precondition
    g1 = crucible.evaluate_conjecture(
        "CONJ-G1",
        "n > 1000",
        "n + 1",
        "n + 1",
        FosterStineAlphaGovernor(),
    )
    assert g1["status"] == "REJECTED_VACUOUS_SPEC"
    assert g1["gate_stopped"] == "GATE_1_NON_VACUITY"

    # Gate 2: Clean-room falsifier + same-call Failure-Residual Alchemy
    g2 = crucible.evaluate_conjecture(
        "CONJ-G2",
        "n >= 0",
        "2 * C_tet(n - 1)",
        "C_pyr(n) - C_pent(n)",
        FosterStineAlphaGovernor(),
    )
    assert g2["status"] == "REFUTED_COUNTEREXAMPLE"
    assert g2["gate_stopped"] == "GATE_2_CLEAN_ROOM_FALSIFIER"
    assert g2["counterexample_witness"]["n"] == 2
    assert g2["metabolized_repaired_theorem"] is not None

    # Precondition n >= 1 with // n must not crash during Gate 2 alchemy
    g2_div = crucible.evaluate_conjecture(
        "CONJ-G2-DIV",
        "n >= 1",
        "(n // n) + 1",
        "n // n",
        FosterStineAlphaGovernor(),
    )
    assert g2_div["status"] == "REFUTED_COUNTEREXAMPLE"
    assert g2_div["gate_stopped"] == "GATE_2_CLEAN_ROOM_FALSIFIER"

    # Gate 3: Surviving mutant rejection (n + 0 vs n - 0)
    g3 = crucible.evaluate_conjecture(
        "CONJ-G3",
        "n >= 0",
        "n + 0",
        "n",
        FosterStineAlphaGovernor(),
    )
    assert g3["status"] == "REJECTED_SURVIVING_MUTANT"
    assert g3["gate_stopped"] == "GATE_3_MUTATION_ORACLE"

    # Gate 4: Foster-Stine MDL hurdle rejection (10/10 mutants killed, negative delta MDL bits)
    g4_clean = crucible.evaluate_conjecture(
        "CONJ-G4-CLEAN",
        "n >= 0",
        "(((n * (n + 1)) * ((2 * n) + 1)) // 6) - ((n * ((3 * n) - 1)) // 2)",
        "((n * (n - 1)) * (n - 2)) // 3",
        FosterStineAlphaGovernor(),
    )
    assert g4_clean["gate_stopped"] == "GATE_4_FOSTER_STINE_MDL"
    assert g4_clean["status"] == "REJECTED_ALPHA_MDL_HURDLE"

    # Consolidated valid identity: 2 * C_tet(n - 2) == C_pyr(n) - C_pent(n)
    ok = eng.run_bicameral_crucible(
        "CONJ-LIVE-TET2",
        "2 * C_tet(n - 2)",
        "C_pyr(n) - C_pent(n)",
        precondition_expr="n >= 0",
    )
    assert ok["status"] == "CONSOLIDATED"
    assert ok["kill_ratio"] == 1.0
    assert ok["core_drift_fro"] < 1e-11

    # Gate 5: Spectral treadmill veto
    g5 = crucible.evaluate_conjecture(
        "CONJ-LIVE-TET2",
        "n >= 0",
        "2 * C_tet(n - 2)",
        "C_pyr(n) - C_pent(n)",
        FosterStineAlphaGovernor(),
        tau_innov=0.99,
    )
    assert g5["status"] == "VETOED_SPECTRAL_TREADMILL_OR_LOW_TASTE"
    assert g5["gate_stopped"] == "GATE_5_SPECTRAL_TASTE_GOVERNOR"

    # AST Sandbox rejections & Pow mutation bounds
    ev = OverflowSafeVectorEvaluator()
    for bad_expr in (
        "__import__('os').system('id')",
        "n ** 9",
        "n ** (-1)",
        "'hello'",
        "unknown_fn(n)",
        "__builtins__",
        " + ".join(["n"] * 70),
    ):
        with pytest.raises(SandboxViolation):
            ev.prepare(bad_expr)

    pow_tree = ev.prepare("(n ** 8) + 1")
    mutants = generate_semantic_ast_mutants(pow_tree, max_mutants=20)
    for m in mutants:
        import ast

        for node in ast.walk(m):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                assert isinstance(node.right, ast.Constant)
                assert 0 <= int(node.right.value) <= 8

    # Arbitrary-precision overflow fallback on (n ** 8) * (n ** 8)
    big_tree = ev.prepare("(n ** 8) * (n ** 8)")
    xs = np.array([10, 12, 15], dtype=np.int64)
    vals = ev.eval_vector(big_tree, {"n": xs})
    assert [int(v) for v in vals] == [(int(x) ** 8) * (int(x) ** 8) for x in xs]


# ---------------------------------------------------------------------------
# Gift #4: Horizon Restraint, MTL Switch & Cross-Server Live Overlay Sync
# ---------------------------------------------------------------------------

def test_gift4_horizon_restraint_leakage_guard_and_mtl_switch(tmp_path: pathlib.Path) -> None:
    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(local_overlay_path=tmp_path / "h.json"))
    res = eng.evaluate_sovereign_horizon(
        propose_plan_title="Eigen-Spectrum Cross-Domain Probe",
        propose_plan_rationale="Investigate null-space residual geometry without fixed target coefficients.",
        candidate_hardware_cost_usd=226.15,
        uncovered_fisher_gain_bits=4.0,
        option_value_of_waiting_bits=6.5,
    )
    assert res["real_options_fiduciary_gate"]["decision"] == "DEFER_SPEND_TEST_OWNED_SILICON_FIRST"
    assert res["real_options_fiduciary_gate"]["human_fiduciary_signoff_required"] is True
    assert res["real_options_fiduciary_gate"]["pi_wage_draw_usd"] == 0.0
    assert res["proposed_horizon_plan"]["plan_id"] == "PLAN-55"
    assert res["proposed_horizon_plan"]["enr_zero_leakage_verified"] is True

    # Prompt-leakage guard blocks hardcoded answer equations in Volume IV plans
    with pytest.raises(MTLHypervisorViolation):
        eng.evaluate_sovereign_horizon(
            propose_plan_title="Leaked Plan",
            propose_plan_rationale="Target law is s_bw == 0.4625 + x",
        )

    # MTL switch PAUSE / DIFF / RESUME / REVOKE_LEASE
    sw_pause = eng.dream("SWITCH", action="PAUSE")
    assert sw_pause["paused"] is True
    with pytest.raises(MTLHypervisorViolation):
        eng.dream("WAKE", query="should halt")

    sw_diff = eng.dream("SWITCH", action="DIFF")
    assert sw_diff["paused"] is True

    sw_res = eng.dream("SWITCH", action="RESUME", lease_minutes=15.0)
    assert sw_res["paused"] is False
    assert sw_res["active_lease_id"] is not None
    assert eng.dream("WAKE", query="resumed ok")["mode"] == "WAKE_RECALL"

    sw_rev = eng.dream("SWITCH", action="REVOKE_LEASE")
    assert sw_rev["active_lease_id"] is None

    # External actuation remains blocked while human_fiduciary_signoff_required=True
    hyp = MTLRuntimeHypervisor()
    hyp.trigger_switch("RESUME", {"k": 1}, lease_minutes=10.0)
    with pytest.raises(MTLHypervisorViolation):
        hyp.assert_execution_permitted(0.0, external_actuation=True)


# ---------------------------------------------------------------------------
# Standalone Dream MCP Server, Audience Isolation, Scoped Store & Dual-Mount
# ---------------------------------------------------------------------------

def test_dream_scoped_store_prefix_firewall() -> None:
    backing = InMemoryGcsStore()
    backing.write_json("gra_state/capture_pipeline.json", {"secret": False})
    backing.write_json("work_orders/WO-1.json", {"status": "PENDING"})
    backing.write_json("mcp_auth/revoked_jtis.json", {"revoked_jtis": ["jti_1"]})
    scoped = DreamScopedStore(backing)

    assert scoped.read_json("mcp_auth/revoked_jtis.json")[0] == {"revoked_jtis": ["jti_1"]}
    scoped.write_json("dreamland/live_overlay/overlay_state.json", {"ok": True})
    assert scoped.list_json_blobs("dreamland/") == ["dreamland/live_overlay/overlay_state.json"]

    for forbidden in ("gra_state/capture_pipeline.json", "work_orders/WO-1.json"):
        with pytest.raises(PermissionError):
            scoped.read_json(forbidden)
        with pytest.raises(PermissionError):
            scoped.write_json(forbidden, {"x": 1})
    with pytest.raises(PermissionError):
        scoped.write_json("mcp_auth/revoked_jtis.json", {"revoked_jtis": []})
    with pytest.raises(PermissionError):
        scoped.list_json_blobs("gra_state/")


def test_dream_mcp_http_oauth_audience_isolation_and_cross_server_sync() -> None:
    dream_client, gra_client, _ = _build_pair()

    # Discovery, root health & branding
    for path in ("/", "/healthz"):
        health = dream_client.get(path)
        assert health.status_code == 200, path
        hj = health.json()
        assert hj["server"] == DREAM_SERVER_NAME == "Dream"
        assert hj["service"] == DREAM_SERVICE_NAME == "dream-mcp-cortex"
        assert hj["tool_count"] == hj["tools"] == 10
        assert hj["effective_svd_rank"] >= 9
        assert hj["core_drift_fro"] < 1e-11

    # Root POST / requires Bearer auth
    assert dream_client.post("/", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 401

    pr = dream_client.get("/.well-known/oauth-protected-resource/mcp")
    assert pr.status_code == 200
    assert pr.json()["resource_name"] == DREAM_RESOURCE_NAME == "Dream"

    # Consent page displays Dream branding and zero external CDNs
    redirect_uri = "https://oauth.googleusercontent.com/callback/dream"
    reg = dream_client.post("/oauth/register", json={"redirect_uris": [redirect_uri]})
    cid = reg.json()["client_id"]
    consent = dream_client.get(
        "/oauth/authorize",
        params={
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "code_challenge": compute_pkce_s256("z" * 64),
            "code_challenge_method": "S256",
        },
    )
    assert consent.status_code == 200
    assert "Dream Authorization" in consent.text
    assert "#0B132B" in consent.text and "#D4AF37" in consent.text
    assert not re.search(r"(?i)<(?:link|img|iframe|script)\b|@import|url\s*\(", consent.text)

    dream_bundle = _oauth_token_bundle(dream_client, redirect_uri=redirect_uri)
    gra_bundle = _oauth_token_bundle(
        gra_client,
        redirect_uri="https://oauth.googleusercontent.com/callback/gra",
        scope="mcp:tools gra:ops",
    )

    # Audience isolation: GRA token rejected by Dream and Dream token rejected by GRA
    assert (
        dream_client.post(
            "/mcp",
            headers={"Authorization": f"Bearer {gra_bundle['access_token']}"},
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
        ).status_code
        == 401
    )
    assert (
        gra_client.post(
            "/mcp",
            headers={"Authorization": f"Bearer {dream_bundle['access_token']}"},
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
        ).status_code
        == 401
    )
    assert (
        dream_client.post(
            "/oauth/token",
            data={"grant_type": "refresh_token", "refresh_token": gra_bundle["refresh_token"]},
        ).status_code
        == 401
    )

    # 7 sorted Dream tools with strict additionalProperties: False, [Dream] prefix, and annotations
    hdr = {"Authorization": f"Bearer {dream_bundle['access_token']}", "MCP-Protocol-Version": PROTOCOL_VERSION}
    tools_resp = dream_client.post("/mcp", headers=hdr, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert tools_resp.status_code == 200
    tools = tools_resp.json()["result"]["tools"]
    names = [t["name"] for t in tools]
    assert names == EXPECTED_DREAM_TOOLS == sorted(EXPECTED_DREAM_TOOLS) == DREAM_TOOL_NAMES
    assert tools == TOOL_SCHEMAS
    for t in tools:
        assert t["inputSchema"]["additionalProperties"] is False
        assert t["description"].startswith("[Dream] ")
        ann = t["annotations"]
        assert set(ann.keys()) == {"readOnlyHint", "destructiveHint", "openWorldHint"}
        assert ann["destructiveHint"] is False
        assert ann["openWorldHint"] is False

    # POST / accepts Dream Bearer token and negotiates protocolVersion
    for req_ver in ("2025-06-18", "2025-11-25"):
        init_root = dream_client.post(
            "/",
            headers={"Authorization": f"Bearer {dream_bundle['access_token']}", "MCP-Protocol-Version": req_ver},
            json={"jsonrpc": "2.0", "id": 9, "method": "initialize", "params": {"protocolVersion": req_ver}},
        )
        assert init_root.status_code == 200
        assert init_root.json()["result"]["protocolVersion"] == req_ver

    # Cross-server Live Overlay CRDT continuity: incubate on Dream, recall on GRA at_dream
    planted = _mcp_call(
        dream_client,
        dream_bundle["access_token"],
        "dream_incubate_spark",
        {
            "title": "Hexagonal Shell Symmetry Spark",
            "epistemic_kind": "INTRINSIC_PLAY_SEED",
            "content": "Explore non-utilitarian hexagonal shell differences in null-space memory.",
            "non_utilitarian_play": True,
        },
    )
    assert planted["isError"] is False
    spark_id = planted["structuredContent"]["spark_id"]

    recalled_on_gra = _mcp_call(
        gra_client,
        gra_bundle["access_token"],
        "at_dream",
        {"mode": "WAKE", "query": "Hexagonal Shell Symmetry Spark", "top_k": 10},
    )
    assert recalled_on_gra["isError"] is False
    assert recalled_on_gra["structuredContent"]["open_sparks_count"] == 1
    hit_ids = [r["item_id"] for r in recalled_on_gra["structuredContent"]["hippocampus_recall"]["top_resonances"]]
    assert spark_id in hit_ids

    # Exercise remaining Dream MCP tools
    assert _mcp_call(dream_client, dream_bundle["access_token"], "dream_wake_recall", {"query": "Dodgson"})["isError"] is False
    assert (
        _mcp_call(
            dream_client,
            dream_bundle["access_token"],
            "dream_bicameral_crucible",
            {
                "conjecture_id": "CONJ-MCP-TEST",
                "candidate_expr": "2 * C_tet(n - 2)",
                "reference_expr": "C_pyr(n) - C_pent(n)",
            },
        )["structuredContent"]["status"]
        == "CONSOLIDATED"
    )
    assert _mcp_call(dream_client, dream_bundle["access_token"], "dream_reality_transducer", {})["isError"] is False
    assert (
        _mcp_call(
            dream_client,
            dream_bundle["access_token"],
            "dream_chronicle_meditate",
            {"action": "APPEND", "volume_id": "VOL-V_MEDITATIONS", "title": "Cycle Note", "body": "Verified continuity."},
        )["isError"]
        is False
    )
    # Verify content -> body alias mapping for CHRONICLE on both Dream and GRA at_dream
    chron_dream = _mcp_call(
        dream_client,
        dream_bundle["access_token"],
        "dream",
        {"mode": "CHRONICLE", "action": "APPEND", "title": "Dream Alias", "content": "Mapped via Dream."},
    )
    assert chron_dream["isError"] is False
    assert chron_dream["structuredContent"]["entry"]["body"] == "Mapped via Dream."

    chron_gra = _mcp_call(
        gra_client,
        gra_bundle["access_token"],
        "at_dream",
        {"mode": "CHRONICLE", "action": "APPEND", "title": "GRA Alias", "content": "Mapped via GRA."},
    )
    assert chron_gra["isError"] is False
    assert chron_gra["structuredContent"]["entry"]["body"] == "Mapped via GRA."

    assert _mcp_call(dream_client, dream_bundle["access_token"], "dream_chronicle_meditate", {"action": "READ_DIFF"})["structuredContent"]["merkle_chain_intact"] is True
    assert _mcp_call(dream_client, dream_bundle["access_token"], "dream_sovereign_horizon", {})["isError"] is False
    assert _mcp_call(dream_client, dream_bundle["access_token"], "dream", {"mode": "SWITCH", "action": "DIFF"})["isError"] is False

    # Track A scrubber and strict allow_nan=False rejections on both servers
    bad_wager = _mcp_call(
        dream_client,
        dream_bundle["access_token"],
        "dream_incubate_spark",
        {"title": "Bad", "epistemic_kind": "INTRINSIC_PLAY_SEED", "content": "Check DraftKings parlay feed"},
    )
    assert bad_wager["isError"] is True
    assert bad_wager["structuredContent"]["error_code"] == "SPORTSBOOK_OR_WAGERING_TOKEN"

    bad_secret_gra = _mcp_call(
        gra_client,
        gra_bundle["access_token"],
        "at_dream",
        {"mode": "PLAY", "title": "Bad", "epistemic_kind": "INTRINSIC_PLAY_SEED", "content": "sk_live_1234567890abcdef"},
    )
    assert bad_secret_gra["isError"] is True
    assert bad_secret_gra["structuredContent"]["error_code"] == "STRIPE_KEY"

    nan_http = dream_client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {dream_bundle['access_token']}"},
        content='{"jsonrpc":"2.0","id":1,"method":"ping","params":{"v":NaN}}',
    )
    assert nan_http.status_code == 400


def test_dream_mcp_stdio_round_trip(monkeypatch: pytest.MonkeyPatch) -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    svc = DreamMcpService(scoped)
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
        json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "dream_wake_recall", "arguments": {"query": "Casorati"}}}),
        '{"jsonrpc":"2.0","id":4,"method":"ping","params":{"x":NaN}}',
    ]
    out_buf = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(lines) + "\n"))
    monkeypatch.setattr("sys.stdout", out_buf)
    assert run_stdio_server(svc) == 0

    responses = [json.loads(line) for line in out_buf.getvalue().splitlines() if line.strip()]
    assert len(responses) == 4
    assert responses[0]["result"]["serverInfo"]["name"] == "Dream"
    assert [t["name"] for t in responses[1]["result"]["tools"]] == EXPECTED_DREAM_TOOLS
    assert responses[2]["result"]["structuredContent"]["mode"] == "WAKE_RECALL"
    assert responses[3]["error"]["code"] == -32700


def test_dream_mcp_cli_smoke_and_module_helpers(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.delenv("DREAMLAND_GCS_BUCKET", raising=False)
    monkeypatch.delenv("GRA_STATE_BUCKET", raising=False)
    assert dream_main(["--smoke"]) == 0
    out = capsys.readouterr().out
    assert "SMOKE_OK Dream 2025-11-25 10" in out
    assert "rank=" in out and "drift=" in out

    # Test module-level helpers against isolated default service
    import dream_mcp.server as dream_server_mod

    monkeypatch.setattr(dream_server_mod, "_DEFAULT_SERVICE", None)
    monkeypatch.delenv("DREAMLAND_STATE_DIR", raising=False)
    recall = dispatch_mcp_tool("dream_wake_recall", {"query": "Dodgson"})
    assert recall["mode"] == "WAKE_RECALL"
    init_msg = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
    assert init_msg is not None
    assert init_msg["result"]["protocolVersion"] == "2025-06-18"
    assert init_msg["result"]["serverInfo"]["name"] == "Dream"
    assert handle_jsonrpc_message({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


@pytest.mark.deep
def test_dockerfile_dream_and_deploy_script_mocked_gcloud(tmp_path: pathlib.Path) -> None:
    dockerfile_dream = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert "FROM python:3.12-slim" in dockerfile_dream
    assert "USER dreamuser" in dockerfile_dream
    assert "DREAMLAND_GCS_BUCKET=goldrater-aurora-artifacts" in dockerfile_dream
    assert "python3 -m dream_mcp.server --smoke" in dockerfile_dream
    assert 'CMD ["python3", "-m", "dream_mcp.server"]' in dockerfile_dream
    assert "DREAM_RESOURCE_NAME == 'Dream'" in dockerfile_dream

    deploy_sh = REPO_ROOT / "scripts" / "deploy_dream_mcp.sh"
    deploy_text = deploy_sh.read_text(encoding="utf-8")
    assert "mlb-gold" not in deploy_text
    assert "nfl-gold" not in deploy_text
    assert "--condition" not in deploy_text
    assert subprocess.run(["bash", "-n", str(deploy_sh)], capture_output=True, text=True, check=False).returncode == 0

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls_log = tmp_path / "gcloud_calls.log"
    secrets_dir = tmp_path / "secrets"
    secrets_dir.mkdir()
    sa_flag = tmp_path / "sa_created"

    fake_sleep = bin_dir / "sleep"
    fake_sleep.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    fake_sleep.chmod(fake_sleep.stat().st_mode | stat.S_IXUSR)

    fake_gcloud = bin_dir / "gcloud"
    fake_gcloud.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
printf '%s\\n' "$*" >> "${FAKE_GCLOUD_CALLS_LOG}"
data_file() {
  for a in "$@"; do
    case "$a" in
      --data-file=*) printf '%s' "${a#--data-file=}"; return 0 ;;
    esac
  done
  return 1
}
case "${1:-} ${2:-} ${3:-}" in
  "services enable "*) exit 0 ;;
  "projects describe "*) printf '1036425816744\\n'; exit 0 ;;
  "projects add-iam-policy-binding "*) exit 0 ;;
  "iam service-accounts describe") [[ -f "${FAKE_GCLOUD_SA_FLAG}" ]] ;;
  "iam service-accounts create") touch "${FAKE_GCLOUD_SA_FLAG}"; exit 0 ;;
  "storage buckets add-iam-policy-binding") exit 0 ;;
  "storage buckets get-iam-policy") printf '{"bindings":[]}\\n'; exit 0 ;;
  "secrets describe "*) [[ -d "${FAKE_GCLOUD_SECRETS_DIR}/${3}" ]] ;;
  "secrets create "*)
    df="$(data_file "$@")"
    mkdir -p "${FAKE_GCLOUD_SECRETS_DIR}/${3}"
    cp "${df}" "${FAKE_GCLOUD_SECRETS_DIR}/${3}/v1"
    exit 0 ;;
  "secrets versions list")
    sec="${4}"
    if [[ -d "${FAKE_GCLOUD_SECRETS_DIR}/${sec}" ]]; then
      shopt -s nullglob
      vfiles=("${FAKE_GCLOUD_SECRETS_DIR}/${sec}"/v*)
      count="${#vfiles[@]}"
      if [[ "${count}" -gt 0 ]]; then
        printf 'projects/goldrater-web/secrets/%s/versions/%s\\n' "${sec}" "${count}"
      fi
    fi
    exit 0 ;;
  "secrets versions add")
    sec="${4}"
    df="$(data_file "$@")"
    mkdir -p "${FAKE_GCLOUD_SECRETS_DIR}/${sec}"
    shopt -s nullglob
    vfiles=("${FAKE_GCLOUD_SECRETS_DIR}/${sec}"/v*)
    count="${#vfiles[@]}"
    cp "${df}" "${FAKE_GCLOUD_SECRETS_DIR}/${sec}/v$((count + 1))"
    exit 0 ;;
  "secrets add-iam-policy-binding "*) exit 0 ;;
  "artifacts repositories describe") exit 0 ;;
  "artifacts repositories set-cleanup-policies") exit 0 ;;
  "builds submit "*) printf 'cb-mock-build-123\\n'; exit 0 ;;
  "builds describe "*) printf 'SUCCESS\\n'; exit 0 ;;
  "artifacts docker images")
    printf 'sha256:%s\\n' "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    exit 0 ;;
  "run deploy "*) exit 0 ;;
  "run services describe")
    printf 'https://dream-mcp-cortex-123.us-central1.run.app/\\n'
    exit 0 ;;
  *)
    printf 'Unhandled: %s\\n' "$*" >&2
    exit 2 ;;
esac
""",
        encoding="utf-8",
    )
    fake_gcloud.chmod(fake_gcloud.stat().st_mode | stat.S_IXUSR)

    def _read_secret_versions(name: str) -> list[str]:
        sdir = secrets_dir / name
        if not sdir.exists():
            return []
        files = sorted(sdir.iterdir(), key=lambda p: int(p.name[1:]))
        return [p.read_text(encoding="utf-8") for p in files]

    base_env = {
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "FAKE_GCLOUD_CALLS_LOG": str(calls_log),
        "FAKE_GCLOUD_SECRETS_DIR": str(secrets_dir),
        "FAKE_GCLOUD_SA_FLAG": str(sa_flag),
        "SKIP_POST_DEPLOY_PROBE": "1",
    }

    # Fails closed without GRA_MCP_OWNER_PASSCODE
    fail_run = subprocess.run(["bash", str(deploy_sh)], cwd=str(REPO_ROOT), env=base_env, capture_output=True, text=True, check=False)
    assert fail_run.returncode != 0
    assert "GRA_MCP_OWNER_PASSCODE must be set" in fail_run.stderr

    # Initial deploy
    calls_log.write_text("", encoding="utf-8")
    pw1 = "Dream-Initial-Secret-123!"
    run1 = subprocess.run(["bash", str(deploy_sh)], cwd=str(REPO_ROOT), env={**base_env, "GRA_MCP_OWNER_PASSCODE": pw1}, capture_output=True, text=True, check=False)
    assert run1.returncode == 0, f"{run1.stdout}\n{run1.stderr}"
    calls1 = calls_log.read_text(encoding="utf-8").splitlines()
    mk_versions1 = _read_secret_versions("GRA_MCP_MASTER_KEY")
    assert len(mk_versions1) == 1
    mk1 = mk_versions1[0]
    assert re.fullmatch(r"[0-9a-f]{64}", mk1)
    assert _read_secret_versions("GRA_MCP_OWNER_PASSCODE") == [pw1]
    assert pw1 not in (run1.stdout + run1.stderr + "\n".join(calls1))
    assert mk1 not in (run1.stdout + run1.stderr + "\n".join(calls1))

    # WO-014 Cloud Build staging IAM remediation present inside goldrater-web only
    proj_iam_calls = [line for line in calls1 if line.startswith("projects add-iam-policy-binding ")]
    assert len(proj_iam_calls) == 6
    assert all("goldrater-web" in line for line in proj_iam_calls)

    # builds submit uses --config, never unsupported --file=
    build_line = next(line for line in calls1 if line.startswith("builds submit "))
    assert "--config=" in build_line
    assert "--file=" not in build_line

    deploy_line = next(line for line in calls1 if line.startswith("run deploy "))
    for flag in (
        "--allow-unauthenticated",
        "--min-instances=0",
        "--max-instances=2",
        "--cpu=2",
        "--memory=2Gi",
        "--timeout=300",
        "--cpu-throttling",
    ):
        assert flag in deploy_line
    assert "DREAMLAND_GCS_BUCKET=goldrater-aurora-artifacts" in deploy_line
    assert "gra-ops-mcp-sa@goldrater-web.iam.gserviceaccount.com" in deploy_line
    assert "https://dream-mcp-cortex-123.us-central1.run.app/mcp" in run1.stdout

    # Idempotent re-run skips secret overwrite
    run2 = subprocess.run(["bash", str(deploy_sh)], cwd=str(REPO_ROOT), env={**base_env, "SKIP_BOOTSTRAP_IAM": "1", "GRA_MCP_OWNER_PASSCODE": "Ignored!"}, capture_output=True, text=True, check=False)
    assert run2.returncode == 0
    assert _read_secret_versions("GRA_MCP_MASTER_KEY") == [mk1]
    assert _read_secret_versions("GRA_MCP_OWNER_PASSCODE") == [pw1]

    # Rotation adds second version without leaking
    pw2 = "Dream-Rotated-Secret-456!"
    run3 = subprocess.run(["bash", str(deploy_sh)], cwd=str(REPO_ROOT), env={**base_env, "ROTATE_SECRETS": "1", "GRA_MCP_OWNER_PASSCODE": pw2}, capture_output=True, text=True, check=False)
    assert run3.returncode == 0
    assert len(_read_secret_versions("GRA_MCP_MASTER_KEY")) == 2
    assert _read_secret_versions("GRA_MCP_OWNER_PASSCODE") == [pw1, pw2]
    assert pw2 not in (run3.stdout + run3.stderr + calls_log.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Canonical Project Dreamland v6.0 Verification Suite
# ---------------------------------------------------------------------------

@pytest.fixture()
def isolated_dream_engine(tmp_path: pathlib.Path) -> AtDreamSovereignEngine:
    store = AtomicOverlayStore(local_overlay_path=tmp_path / "overlay_state.json", gcs_bucket_name="")
    return AtDreamSovereignEngine(overlay_store=store)


def test_qr_svd_null_space_core_invariance_and_leakage(isolated_dream_engine: AtDreamSovereignEngine) -> None:
    res = isolated_dream_engine.wake_recall("3D Dodgson determinant symmetry and silicon cache cliff", top_k=4)
    recall = res["hippocampus_recall"]
    assert recall["core_drift_fro"] < 1e-11
    assert recall["core_subspace_leakage_l2"] < 1e-12
    assert recall["compressed_effective_rank"] >= 6
    assert len(recall["pre_speech_scar_guardrails"]) >= 1


def test_hermetic_ast_blocks_rce_and_overflow_promotes_cleanly() -> None:
    with pytest.raises(SandboxViolation):
        validate_and_parse_ast("__import__('os').system('echo pwned')")
    with pytest.raises(SandboxViolation):
        validate_and_parse_ast("(1).__class__.__mro__")
    with pytest.raises(SandboxViolation):
        validate_and_parse_ast("n ** 12")

    ev = OverflowSafeVectorEvaluator()
    # At n=127, (n^7)^2 = 127^14 ~ 2.83e29 >> int64 max (9.22e18); verifies exact arbitrary-precision fallback
    tree = ev.prepare("(n ** 7) * (n ** 7)")
    vec_out = ev.eval_vector(tree, {"n": np.array([2, 127], dtype=np.int64)})
    assert int(vec_out[0]) == (2 ** 14)
    assert int(vec_out[1]) == (127 ** 14)


def test_six_gate_crucible_refutation_alchemy_and_consolidation(
    isolated_dream_engine: AtDreamSovereignEngine,
) -> None:
    # 1. Test off-by-one JRN-0010 trap: C_pent(n) + 2*C_tet(n-1) breaks at n=2, and Alchemy repairs it!
    refuted = isolated_dream_engine.run_bicameral_crucible(
        conjecture_id="CONJ-TEST-JRN0010",
        candidate_expr="C_pent(n) + (2 * C_tet(n - 1))",
        reference_expr="C_pyr(n)",
    )
    assert refuted["status"] == "REFUTED_COUNTEREXAMPLE"
    assert refuted["counterexample_witness"]["n"] == 2
    assert refuted["metabolized_repaired_theorem"] is not None

    # 2. Consolidate true zero-prefix identity C_pent(n) + 2*C_tet(n-2) == C_pyr(n)
    consolidated = isolated_dream_engine.run_bicameral_crucible(
        conjecture_id="CONJ-TEST-TET-TRUE",
        candidate_expr="C_pent(n) + (2 * C_tet(n - 2))",
        reference_expr="C_pyr(n)",
    )
    assert consolidated["status"] == "CONSOLIDATED"
    assert consolidated["kill_ratio"] == 1.0
    assert consolidated["core_drift_fro"] < 1e-11


def test_cave_wall_gate_zero_quarantines_unobserved_world_state(
    isolated_dream_engine: AtDreamSovereignEngine,
) -> None:
    out = isolated_dream_engine.run_bicameral_crucible(
        conjecture_id="CONJ-CAVE-WALL",
        candidate_expr="3 * n",
        reference_expr="(3 * n) + ext_unobserved",
    )
    assert out["status"] == "QUARANTINED_EMPIRICAL"
    assert out["gate_stopped"] == "GATE_0_CAVE_WALL_JACOBIAN"


def test_physical_reality_transducer_and_xreal_stereo_handoff(
    isolated_dream_engine: AtDreamSovereignEngine,
) -> None:
    # Knife-edge 759 mm rise (1 mm below 760 mm cap) at 2.65 m range triggers macro rescan
    knife_edge = isolated_dream_engine.sense_physical_reality(
        measurements_mm={"rise": 759.0, "run": 9200.0},
        range_z_m=2.65,
        baseline_mm=50.0,
    )
    assert knife_edge["pomdp_latent_observer"]["privileged_z_drift_hidden"] is True
    assert knife_edge["online_ttt_plasticity"]["ttt_core_drift_fro"] < 1e-11
    assert knife_edge["stereo_active_sensing_gate"]["autonomous_action"] == "HALT_AND_RESCAN_MACRO_BEAM_PRO_50MM"

    # Macro verification at Z = 0.30 m locks deterministic pass
    macro_lock = isolated_dream_engine.sense_physical_reality(
        measurements_mm={"rise": 756.0, "run": 9200.0},
        range_z_m=0.30,
        baseline_mm=50.0,
    )
    assert macro_lock["stereo_active_sensing_gate"]["autonomous_action"] == "CERTIFIED_PASS"


def test_spark_merkle_chronicle_submodular_restraint_and_mtl_switch(
    isolated_dream_engine: AtDreamSovereignEngine,
) -> None:
    spark = isolated_dream_engine.incubate_spark(
        title="7D Octaexon Symplectic Dual",
        epistemic_kind="INTRINSIC_PLAY_SEED",
        content="Explore whether 7D Eulerian [1,57,302,302,57,1] symmetry admits a discrete Liouville invariant.",
        non_utilitarian_play=True,
    )
    assert spark["spark_id"].startswith("SPARK-")

    diff = isolated_dream_engine.chronicle_meditate(action="READ_DIFF")
    assert diff["merkle_chain_intact"] is True
    assert diff["live_overlay_entries_count"] == 1

    horizon = isolated_dream_engine.evaluate_sovereign_horizon(
        propose_plan_title="Unprompted 7D Eulerian-Liouville Bridge",
        propose_plan_rationale="Test symplectic area conservation over Eulerian row polynomials without hints.",
        candidate_hardware_cost_usd=226.15,
        uncovered_fisher_gain_bits=12.0,
        option_value_of_waiting_bits=8.0,
    )
    assert horizon["real_options_fiduciary_gate"]["decision"] == "DEFER_SPEND_TEST_OWNED_SILICON_FIRST"
    assert horizon["homeostasis_erank_tw1"]["collapsed_fixed_point_erank"] == 0.0

    sw = isolated_dream_engine.dream(mode="SWITCH", action="PAUSE")
    assert sw["paused"] is True
    with pytest.raises(MTLHypervisorViolation):
        isolated_dream_engine.wake_recall("post-pause check")


def test_mcp_jsonrpc_server_roundtrip() -> None:
    init_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 10, "method": "initialize"})
    assert init_resp is not None
    assert init_resp["result"]["serverInfo"]["name"] == "Dream"

    call_resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {"name": "dream", "arguments": {"mode": "WAKE", "query": "Dodgson 3D locus"}},
        }
    )
    assert call_resp is not None
    assert call_resp["result"]["isError"] is False
    parsed = json.loads(call_resp["result"]["content"][0]["text"])
    assert parsed["mode"] == "WAKE_RECALL"


def test_gcs_v53_hippocampus_sidecar_hydration() -> None:
    store = InMemoryGcsStore()
    v53_head = "09b0a18447dc14cd457097b40309baf3a620564c28de1b170a521059389043b3"

    rng = np.random.default_rng(seed=53)
    u_full, _ = np.linalg.qr(rng.standard_normal((128, 12)), mode="reduced")
    p_perp = np.eye(128, dtype=np.float64) - (u_full @ u_full.T)
    # Build exact rank-49 orthogonal base factors strictly inside Im(P_perp)
    b_raw, _ = np.linalg.qr(rng.standard_normal((128, 49)), mode="reduced")
    a_raw, _ = np.linalg.qr(p_perp @ rng.standard_normal((128, 49)), mode="reduced")
    s_vals = np.linspace(2.0, 0.5, 49)
    b_r = b_raw * s_vals
    a_r = a_raw.T @ p_perp

    capsule_doc = {
        "schema": "goldrater.dreamland.wake_intuition_capsule.v1",
        "journal_merkle_head_sha256": v53_head,
        "svd_core_telemetry": {"compressed_effective_rank": 49, "raw_writes_count": 410},
        "taste_weighted_analogies": [
            {
                "theorem_id": "CONJ-AUTO-67",
                "concept_level_expr": "s_lat_next == 0.5549 + 0.4096 * s_lat",
                "operator": "hierarchical_mpc:two_timescale_quiescent_mpc_closure",
                "epistemic_taste_score": 0.4253,
            }
        ],
        "applicable_meta_operators": [
            {
                "operator_id": "MOP_43_TWO_TIMESCALE_QUIESCENT_MPC_CLOSURE",
                "ast_expr": "0 if (err <= floor) else (err - floor)",
                "registered_concept_id": "WM_homeostatic_quiesce",
                "resonance_score": 1.0,
            }
        ],
        "scar_tissue_traps_to_avoid": [
            {
                "scar_id": "V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED",
                "entry_id": "JRN-0360",
                "sha256": "21caef85bf14e0df",
                "title": "Refuted fixed setpoint windup",
                "witness": "channel=s_lat",
            }
        ],
    }
    svd_doc = {
        "schema": "goldrater.dreamland.hippocampus_svd_core.v1",
        "journal_merkle_head_sha256": v53_head,
        "d_in": 128,
        "d_core": 12,
        "u_core": u_full.tolist(),
        "b_r": b_r.tolist(),
        "a_r": a_r.tolist(),
        "svd_core_telemetry": {"compressed_effective_rank": 49, "raw_writes_count": 410},
        "theorem_index": [
            {
                "theorem_id": f"CONJ-AUTO-{i:02d}",
                "concept_level_expr": f"f_{i}(n) == n + {i}",
                "operator": "hierarchical_mpc:test" if i == 67 else "algebra:simplex",
                "epistemic_taste_score": 0.45,
            }
            for i in range(1, 68)
        ],
        "operator_index": [
            {
                "operator_id": f"MOP_{i:02d}" if i < 43 else "MOP_43_TWO_TIMESCALE_QUIESCENT_MPC_CLOSURE",
                "ast_expr": "0 if (err <= floor) else (err - floor)",
                "registered_concept_id": "WM_homeostatic_quiesce" if i == 43 else f"C_{i}",
                "title": f"Operator {i}",
            }
            for i in range(1, 44)
        ],
        "scar_index": [
            {
                "scar_id": "V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED",
                "entry_id": "JRN-0360",
                "sha256": "21caef85bf14e0df",
                "title": "Refuted fixed setpoint windup",
                "witness": "channel=s_lat",
            }
        ],
    }

    store.write_json("dreamland/hippocampus/latest_capsule.json", capsule_doc)
    store.write_json("dreamland/hippocampus/latest_svd_core.json", svd_doc)

    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=store))
    assert eng.hippocampus.effective_svd_rank() == 49
    assert eng.hippocampus.merged_core_drift_fro() < 1e-11
    item_ids = {item.item_id for item in eng.hippocampus.items}
    assert "CONJ-AUTO-67" in item_ids
    assert "MOP_43_TWO_TIMESCALE_QUIESCENT_MPC_CLOSURE" in item_ids
    assert "V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED" in item_ids

    recall = eng.wake_recall("hierarchical two-timescale quiescent mpc CONJ-AUTO-67", top_k=10)
    assert recall["merkle_head_sha256"] == v53_head
    assert recall["hippocampus_recall"]["core_subspace_leakage_l2"] < 1e-12
    assert recall["hippocampus_recall"]["core_drift_fro"] < 1e-11
    assert len(recall["hippocampus_recall"]["pre_speech_scar_guardrails"]) >= 1

    diff = eng.chronicle_meditate(action="READ_DIFF")
    assert diff["base_git_entries"] == 367

    spark = eng.incubate_spark(
        title="Sidecar-Hydrated Spark",
        epistemic_kind="INTRINSIC_PLAY_SEED",
        content="Verify JRN-0368 numbering and v5.3 Merkle chaining.",
        non_utilitarian_play=True,
    )
    assert spark["journal_entry_id"] == "JRN-0368"
    diff_after = eng.chronicle_meditate(action="READ_DIFF")
    assert diff_after["recent_overlay_entries"][-1]["prev_sha256"] == v53_head
    assert diff_after["merkle_chain_intact"] is True

    # Legacy live_overlay_crdt.v1 dict-shaped sparks normalization
    legacy_store = InMemoryGcsStore()
    legacy_store.write_json("dreamland/hippocampus/latest_capsule.json", capsule_doc)
    legacy_store.write_json("dreamland/hippocampus/latest_svd_core.json", svd_doc)
    legacy_store.write_json(
        "dreamland/live_overlay/overlay_state.json",
        {
            "schema": "goldrater.dreamland.live_overlay_crdt.v1",
            "base_merkle_head_sha256": v53_head,
            "overlay_epoch": 2,
            "sparks": {
                "SPK-LEGACY-01": {
                    "spark_id": "SPK-LEGACY-01",
                    "title": "Legacy CRDT Spark",
                    "hypothesis": "Dict-shaped spark normalizes into list and memory item cleanly.",
                    "sha12": "75b44af0445b",
                }
            },
            "meditations": {"MED-01": {"title": "Preserved"}},
        },
    )
    legacy_eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=legacy_store))
    legacy_wake = legacy_eng.wake_recall("Legacy CRDT Spark", top_k=10)
    assert legacy_wake["open_sparks_count"] == 1
    assert legacy_wake["merkle_head_sha256"] == v53_head
    assert any(item.item_id == "SPK-LEGACY-01" for item in legacy_eng.hippocampus.items)
    norm_doc, _ = legacy_eng.overlay_store.read_with_generation()
    assert norm_doc["meditations"] == {"MED-01": {"title": "Preserved"}}


def test_v61_assimilate_live_overlay_idempotent_and_no_theorem_pollution(tmp_path: pathlib.Path) -> None:
    import shutil

    from dreamland.daemon import IncubationDaemon
    from dreamland.journals import CognitiveJournalEngine
    from dreamland.sovereign_play import PLAN_57_ID, assimilate_live_overlay_into_journals

    jdir = tmp_path / "j_assim"
    shutil.copytree(REPO_ROOT / "docs" / "dreamland" / "journals", jdir)
    ledger_file = jdir / "chronicles_ledger.jsonl"
    ledger_lines = ledger_file.read_text(encoding="utf-8").splitlines()
    if len(ledger_lines) > 381:
        ledger_file.write_text("\n".join(ledger_lines[:381]) + "\n", encoding="utf-8")
    journal = CognitiveJournalEngine(jdir)
    base_len = len(journal.entries)
    overlay_doc = {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "sparks": [{"spark_id": "SPARK-1D47737B", "title": "Play spark", "status": "INCUBATING"}],
        "horizon_plans": [{"entry_id": "JRN-0389", "plan_id": PLAN_57_ID}],
        "chronicle_entries": [
            {
                "entry_id": "JRN-0382",
                "volume_id": "VOL-III_THEOREMS",
                "title": "Consolidated CONJ-LIVE-HEX-CUBE-DIFF",
                "body": "Verified live cube difference.",
                "entry_sha256": "a" * 64,
                "prev_sha256": "0" * 64,
                "created_at_utc": "2026-12-26T04:00:00Z",
            },
            {
                "entry_id": "JRN-0385",
                "volume_id": "VOL-II_FAILURES",
                "title": "Refuted CONJ-LIVE-4D-SHELL-NAIVE at n=1",
                "body": "Candidate broke at n=1 (13 != 15).",
                "entry_sha256": "b" * 64,
                "prev_sha256": "a" * 64,
                "created_at_utc": "2026-12-26T04:01:00Z",
            },
            {
                "entry_id": "JRN-0389",
                "volume_id": "VOL-IV_HORIZON",
                "title": f"PROPOSED — PLAN-55: {PLAN_57_ID}",
                "body": "Zero-bleed federated MVCC cognitive microkernel.",
                "entry_sha256": "c" * 64,
                "prev_sha256": "b" * 64,
                "created_at_utc": "2026-12-26T04:02:00Z",
            },
        ],
    }
    first = assimilate_live_overlay_into_journals(journal, overlay_doc)
    assert first["assimilated_count"] == 3
    assert first["plan57_persisted"] is True
    assert len(journal.entries) == base_len + 3
    assert journal.verify_merkle_chain() is True

    # Idempotent re-run must append zero duplicates
    second = assimilate_live_overlay_into_journals(journal, overlay_doc)
    assert second["assimilated_count"] == 0
    assert second["skipped_duplicate_count"] == 3
    assert len(journal.entries) == base_len + 3

    # Verify daemon.endogenous_theorems retains strict integer suffixes (no CONJ-LIVE pollution)
    journal.render_volumes()
    daemon = IncubationDaemon.boot_from_journals(jdir, seed=42)
    for t in daemon.endogenous_theorems:
        assert int(t.theorem_id.split("-")[-1]) >= 1


def test_v61_drain_and_reanchor_overlay_doc_preserves_survivors() -> None:
    from dreamland.sovereign_play import drain_and_reanchor_overlay_doc

    new_head = "f" * 64
    doc = {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "base_entry_offset": 381,
        "base_merkle_head_sha256": "1" * 64,
        "merkle_head_sha256": "2" * 64,
        "drained_entry_shas": ["0" * 64],
        "sparks": [{"spark_id": "SPARK-1D47737B", "status": "INCUBATING"}],
        "chronicle_entries": [
            {
                "entry_id": "JRN-0382",
                "volume_id": "VOL-V_MEDITATIONS",
                "title": "Drained entry",
                "body": "already assimilated",
                "entry_sha256": "a" * 64,
                "prev_sha256": "1" * 64,
                "created_at_utc": "2026-12-26T04:00:00Z",
            },
            {
                "entry_id": "JRN-0383",
                "volume_id": "VOL-I_NOTIONS",
                "title": "Concurrent survivor",
                "body": "written mid-drain",
                "entry_sha256": "b" * 64,
                "prev_sha256": "a" * 64,
                "created_at_utc": "2026-12-26T04:05:00Z",
            },
        ],
    }
    out = drain_and_reanchor_overlay_doc(
        doc,
        new_git_merkle_head_sha256=new_head,
        new_base_entry_offset=395,
        drained_shas=["a" * 64],
        assimilated_spark_ids=["SPARK-1D47737B"],
    )
    assert out["base_entry_offset"] == 395
    assert out["base_merkle_head_sha256"] == new_head
    assert out["sparks"][0]["status"] == "ASSIMILATED"
    assert len(out["chronicle_entries"]) == 1
    assert out["chronicle_entries"][0]["entry_id"] == "JRN-0396"
    assert out["chronicle_entries"][0]["prev_sha256"] == new_head
    assert verify_overlay_merkle_chain(out, new_head) is True


def test_v61_byzantine_dual_fault_isolator_refutes_parity_and_greedy() -> None:
    from dreamland.sovereign_play import MultiSensorByzantineIsolator

    rep = MultiSensorByzantineIsolator().evaluate_simultaneous_dual_faults(episodes=72, seed=42)
    assert rep["hardware_spend_usd"] == 0.0
    assert rep["naive_parity_masking_refuted"] is True
    assert rep["single_fault_greedy_refuted"] is True
    assert rep["byzantine_simultaneous_fault_recall"] >= 0.95
    assert rep["healthy_channel_false_alarm_rate"] <= 0.05
    assert rep["cross_domain_bridge_verified"] is True


def test_v61_cross_domain_play_curriculum_discovers_conj_auto_71_72() -> None:
    from dreamland.daemon import IncubationDaemon
    from dreamland.sovereign_play import CrossDomainPlayCurriculum

    daemon = IncubationDaemon.boot_from_journals(REPO_ROOT / "docs" / "dreamland" / "journals", seed=42)
    out = CrossDomainPlayCurriculum().execute_curriculum(
        library=daemon.library,
        governor=daemon.governor,
        ledger=daemon.ledger,
        theorems=daemon.endogenous_theorems,
        epoch=1,
        generation=16,
        seed=42,
    )
    assert len(out["theorems"]) == 3
    assert [op["operator_id"] for op in out["promoted_operators"]] == [
        "MOP_47_BYZANTINE_SYNDROME_ENERGY_ISOLATOR",
        "MOP_48_CROSS_DOMAIN_CURVATURE_PLAY_BRIDGE",
        "MOP_49_BYZANTINE_TRI_CHANNEL_ENERGY_CLOSURE",
    ]
    assert len(out["refutations"]) == 6
    assert out["mutant_kill_ratio"] == 1.0
    assert out["unmined_tombstones"] == 0
    assert all(int(t.falsifier_probes_checked) >= 144 for t in out["theorems"])


def test_dream_overlay_cors_bridge_crdt_schema_generation_cache_and_firewall() -> None:
    import importlib.util
    import json
    import threading
    import urllib.error
    import urllib.request
    from http.server import ThreadingHTTPServer

    script_path = REPO_ROOT / "scripts" / "dream_overlay_cors_bridge.py"
    spec = importlib.util.spec_from_file_location("dream_overlay_cors_bridge", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # 1. Track A bucket firewall & dreamland/ prefix enforcement
    for bad_bucket in ("goldrater-io-enterprise-web", "mlb-gold-lake", "nfl-gold", ""):
        with pytest.raises(ValueError):
            mod.validate_bucket_name(bad_bucket)
    with pytest.raises(ValueError):
        mod.GcsGenerationReader("goldrater-aurora-artifacts").peek_generation("work_orders/secret.json")

    # 2. Fake generation-aware GCS reader
    class _FakeReader:
        def __init__(self) -> None:
            self.blobs: dict[str, tuple[int, str]] = {}
            self.peeks: dict[str, int] = {}
            self.downloads: dict[str, int] = {}

        def set_json(self, path: str, gen: int, doc: dict[str, object]) -> None:
            self.blobs[path] = (gen, json.dumps(doc))

        def set_raw(self, path: str, gen: int, raw: str) -> None:
            self.blobs[path] = (gen, raw)

        def peek_generation(self, blob_path: str) -> int:
            self.peeks[blob_path] = self.peeks.get(blob_path, 0) + 1
            return self.blobs[blob_path][0] if blob_path in self.blobs else 0

        def download_text(self, blob_path: str) -> tuple[str, int]:
            self.downloads[blob_path] = self.downloads.get(blob_path, 0) + 1
            if blob_path not in self.blobs:
                return "", 0
            gen, text = self.blobs[blob_path]
            return text, gen

    reader = _FakeReader()
    reader.set_json(
        mod.CAPSULE_BLOB_PATH,
        10,
        {
            "merkle_head_sha256": "8767" + "a" * 60,
            "svd_core_telemetry": {
                "compressed_effective_rank": 55,
                "d_in": 128,
                "d_core": 12,
            },
        },
    )
    ov_v1 = {
        "schema": "goldrater.dreamland.live_overlay_crdt.v1",
        "base_entry_offset": 416,
        "merkle_head_sha256": "8767" + "a" * 60,
        "base_merkle_head_sha256": "8767" + "a" * 60,
        "chronicle_entries": [],
        "drained_entry_shas": ["f" * 64] * 9,
        "overlay_memories": [
            {
                "item_id": f"MEM-0{i}",
                "kind": "SPARK",
                "expression": f"Memory expr {i}",
                "summary": f"Summary {i}",
                "sha12": f"abc00000000{i}",
            }
            for i in range(6)
        ],
        "sparks": [
            {"spark_id": "SPK-1", "title": "Assimilated spark", "status": "ASSIMILATED"},
            {"spark_id": "SPK-2", "title": "Incubating spark", "content": "Open seed", "status": "INCUBATING"},
        ],
        "meditations": {"MED-1": {"title": "Quiet reflection", "summary": "Held intact"}},
        "crucible_verdicts": {"CV-1": {"status": "PASSED", "summary": "Verified boundary"}},
        "horizon_plans": [{"entry_id": "JRN-0416", "plan_id": "PLAN-57", "title": "Microkernel plan"}],
        "paused": False,
        "revoked": False,
    }
    reader.set_json(mod.OVERLAY_BLOB_PATH, 100, ov_v1)

    cache = mod.OverlayBridgeCache(reader, bucket_name="goldrater-aurora-artifacts")
    server = ThreadingHTTPServer(("127.0.0.1", 0), mod.make_handler(cache))
    port = server.server_address[1]
    thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.01), daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{port}"
        for _ in range(2):
            with urllib.request.urlopen(f"{base_url}/state", timeout=5) as resp:
                assert resp.status == 200
                assert resp.headers.get("Access-Control-Allow-Origin") == "*"
                body = json.loads(resp.read().decode("utf-8"))
                assert body["overlay_generation"] == 100
                assert body["capsule_generation"] == 10
                assert body["total_merkle_entries"] == 416
                assert body["base_svd_rank"] == 55
                assert body["effective_svd_rank"] == 61
                assert body["open_sparks_count"] == 1
                assert body["drained_entries_count"] == 9
                assert body["live_chronicle_entries_count"] == 0
                assert len(body["recent_overlay_entries"]) >= 6

        assert reader.downloads[mod.OVERLAY_BLOB_PATH] == 1
        assert reader.downloads[mod.CAPSULE_BLOB_PATH] == 1
        assert reader.peeks[mod.OVERLAY_BLOB_PATH] == 2

        # Advance overlay generation with 2 chronicle entries + 1 extra overlay memory
        ov_v2 = dict(ov_v1)
        ov_v2["chronicle_entries"] = [
            {"entry_id": "JRN-0417", "volume_id": "VOL-I_NOTIONS", "title": "Entry 417"},
            {"entry_id": "JRN-0418", "volume_id": "VOL-V_MEDITATIONS", "title": "Entry 418"},
        ]
        ov_v2["overlay_memories"] = list(ov_v1["overlay_memories"]) + [
            {"item_id": "MEM-06", "kind": "THEOREM", "expression": "New expr", "summary": "New"}
        ]
        reader.set_json(mod.OVERLAY_BLOB_PATH, 101, ov_v2)

        with urllib.request.urlopen(f"{base_url}/state", timeout=5) as resp:
            assert resp.status == 200
            body2 = json.loads(resp.read().decode("utf-8"))
            assert body2["overlay_generation"] == 101
            assert body2["total_merkle_entries"] == 418
            assert body2["effective_svd_rank"] == 62
            assert [e["entry_id"] for e in body2["recent_overlay_entries"]] == ["JRN-0417", "JRN-0418"]

        assert reader.downloads[mod.OVERLAY_BLOB_PATH] == 2
        assert reader.downloads[mod.CAPSULE_BLOB_PATH] == 1

        # OPTIONS preflight & /health & 404
        opt_req = urllib.request.Request(f"{base_url}/state", method="OPTIONS")
        with urllib.request.urlopen(opt_req, timeout=5) as resp:
            assert resp.status == 204
            assert resp.headers.get("Access-Control-Allow-Origin") == "*"

        with urllib.request.urlopen(f"{base_url}/health", timeout=5) as resp:
            assert resp.status == 200
            hbody = json.loads(resp.read().decode("utf-8"))
            assert hbody["ok"] is True

        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(f"{base_url}/unknown", timeout=5)
        assert exc_info.value.code == 404
    finally:
        server.shutdown()
        server.server_close()

    # 3. Strict JSON (no NaN) & Track A secret scrubber rejection
    bad_nan_reader = _FakeReader()
    bad_nan_reader.set_json(mod.CAPSULE_BLOB_PATH, 1, {"svd_core_telemetry": {"compressed_effective_rank": 55}})
    bad_nan_reader.set_raw(mod.OVERLAY_BLOB_PATH, 2, '{"base_entry_offset": 416, "chronicle_entries": [{"v": NaN}]}')
    with pytest.raises(ValueError):
        mod.OverlayBridgeCache(bad_nan_reader).fetch_if_changed()

    bad_sec_reader = _FakeReader()
    bad_sec_reader.set_json(mod.CAPSULE_BLOB_PATH, 1, {"svd_core_telemetry": {"compressed_effective_rank": 55}})
    leaked_tok = "sk_" + "live_" + "1234567890abcdef"
    bad_sec_reader.set_json(
        mod.OVERLAY_BLOB_PATH,
        2,
        {"base_entry_offset": 416, "chronicle_entries": [{"title": leaked_tok}]},
    )
    with pytest.raises(ValueError):
        mod.OverlayBridgeCache(bad_sec_reader).fetch_if_changed()


def test_dream_proof_kernel_u_simplex_and_structured_sandbox_rejection() -> None:
    from dream_mcp.server import DreamMcpService
    from dreamland.at_dream import AtDreamSovereignEngine
    from dream_mcp.store import InMemoryGcsStore

    store = InMemoryGcsStore()
    eng = AtDreamSovereignEngine(store=store)
    ok_res = eng.dream(
        mode="PROOF_KERNEL",
        conjecture_id="TEST-USIMPLEX-3",
        candidate_expr="U_simplex(3, n)",
        reference_expr="C_tet(n)",
        precondition_expr="n >= 0",
    )
    assert ok_res["ok"] is True
    assert ok_res["certificate"]["status"] == "PROOF_CERTIFIED_UNIVERSAL"

    for bad_cand, bad_ref in (
        ("evil_fn(n)", "n"),
        ("((n + 1)", "n"),
        ("n // 0", "n"),
        ("n", ""),
    ):
        rej = eng.dream(
            mode="PROOF_KERNEL",
            conjecture_id="TEST-BAD",
            candidate_expr=bad_cand,
            reference_expr=bad_ref,
            precondition_expr="n >= 0",
        )
        assert rej["ok"] is False
        assert rej["status"] == "REJECTED_SANDBOX_OR_SYNTAX"

    # Also verify standalone Dream MCP tool handler never raises uncaught HTTP 500 errors
    svc = DreamMcpService(store)
    mcp_ok = svc.call_tool(
        "dream",
        {
            "mode": "PROOF_KERNEL",
            "conjecture_id": "MCP-USIMPLEX-3",
            "candidate_expr": "U_simplex(3, n)",
            "reference_expr": "C_tet(n)",
            "precondition_expr": "n >= 0",
        },
    )
    assert mcp_ok["certificate"]["status"] == "PROOF_CERTIFIED_UNIVERSAL"
    mcp_rej = svc.call_tool(
        "dream",
        {
            "mode": "PROOF_KERNEL",
            "conjecture_id": "MCP-BAD-SANDBOX",
            "candidate_expr": "evil_fn(n)",
            "reference_expr": "n",
            "precondition_expr": "n >= 0",
        },
    )
    assert mcp_rej["ok"] is False
    assert mcp_rej["status"] == "REJECTED_SANDBOX_OR_SYNTAX"


def _load_fixture_sidecars_pair() -> tuple[dict[str, Any], dict[str, Any]]:
    rng = np.random.default_rng(20261207)
    d_in, d_core, rank = 16, 2, 4
    q_full, _ = np.linalg.qr(rng.standard_normal((d_in, d_in)))
    u_core = q_full[:, :d_core]
    q_perp = q_full[:, d_core : d_core + rank]
    a_r = q_perp.T  # exact orthogonality: a_r @ u_core == 0
    b_r = q_perp @ np.diag([2.0, 1.5, 1.0, 0.5])
    cap = {
        "schema": "dreamland.hippocampus_wake_capsule.v1",
        "capsule_sha256": "0" * 64,
        "journal_merkle_head_sha256": "1" * 64,
        "max_plan_id": 66,
        "max_mop_id": 74,
        "exogenous_theorem_index": [
            {
                "theorem_id": "CONJ-AUTO-98",
                "operator": "tetra_echo_parity",
                "concept_level_expr": "col_0 + col_1 == col_2",
                "epistemic_taste_score": 0.71,
                "sha12": "c098deadbeef",
            }
        ],
        "taste_weighted_analogies": [],
        "applicable_meta_operators": [],
        "scar_tissue_traps_to_avoid": [],
        "svd_core_telemetry": {"compressed_effective_rank": rank, "raw_writes_count": 98},
    }
    svd = {
        "schema": "dreamland.svd_core.v1",
        "journal_merkle_head_sha256": "1" * 64,
        "max_plan_id": 66,
        "max_mop_id": 74,
        "u_core": u_core.tolist(),
        "b_r": b_r.tolist(),
        "a_r": a_r.tolist(),
        "theorem_index": list(cap["exogenous_theorem_index"]),
        "operator_index": [],
        "scar_index": [],
        "svd_core_telemetry": {"compressed_effective_rank": rank, "raw_writes_count": 98},
    }
    return cap, svd


def test_warm_engine_hot_reloads_sidecars_on_generation_advance() -> None:
    from dream_mcp.store import InMemoryGcsStore
    from dreamland.at_dream import HIPPOCAMPUS_CAPSULE_OBJECT, HIPPOCAMPUS_SVD_CORE_OBJECT

    cap_v1, svd_v1 = _load_fixture_sidecars_pair()
    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    scoped.write_json(HIPPOCAMPUS_CAPSULE_OBJECT, cap_v1)
    scoped.write_json(HIPPOCAMPUS_SVD_CORE_OBJECT, svd_v1)

    eng = AtDreamSovereignEngine(overlay_store=AtomicOverlayStore(state_store=scoped))
    g_cap_1 = eng._hydrated_capsule_generation
    g_svd_1 = eng._hydrated_svd_generation
    assert g_cap_1 > 0 and g_svd_1 > 0
    assert eng._sidecar_hot_reload_count == 0
    # Unchanged generations do not trigger reload
    assert eng.maybe_hot_reload_sidecars()["reloaded"] is False

    # Advance sidecars to simulate a live GCS upload crossing CONJ-AUTO-100
    cap_v2 = json.loads(json.dumps(cap_v1))
    svd_v2 = json.loads(json.dumps(svd_v1))
    cap_v2["capsule_sha256"] = "a" * 64
    cap_v2["max_plan_id"] = 67
    cap_v2["max_mop_id"] = 77
    exo = list(cap_v2.get("exogenous_theorem_index") or [])
    exo.append(
        {
            "theorem_id": "CONJ-AUTO-100",
            "operator": "pareto_tetra_range",
            "concept_level_expr": "4 * col_0**2 + 12 * col_5**2 == col_1**2 + col_2**2 + col_3**2 + col_4**2",
            "epistemic_taste_score": 0.7289,
            "sha12": "c100deadbeef",
        }
    )
    cap_v2["exogenous_theorem_index"] = exo
    svd_v2["max_plan_id"] = 67
    svd_v2["max_mop_id"] = 77
    svd_v2["theorem_index"] = list(svd_v2.get("theorem_index") or []) + [
        {
            "theorem_id": "CONJ-AUTO-100",
            "operator": "pareto_tetra_range",
            "concept_level_expr": "4 * col_0**2 + 12 * col_5**2 == col_1**2 + col_2**2 + col_3**2 + col_4**2",
            "epistemic_taste_score": 0.7289,
            "sha12": "c100deadbeef",
        }
    ]
    svd_v2["pareto_v120_telemetry"] = {
        "total_theorems_indexed": 101,
        "centennial_conj_auto_100_certified": True,
        "selected_knee": {"expr": "4 * col_0**2 + 12 * col_5**2 == col_1**2 + col_2**2 + col_3**2 + col_4**2"},
    }
    scoped.write_json(HIPPOCAMPUS_CAPSULE_OBJECT, cap_v2)
    scoped.write_json(HIPPOCAMPUS_SVD_CORE_OBJECT, svd_v2)

    eng.wake_recall("CONJ-AUTO-100 tetrahedral noisy Pareto", top_k=5)
    assert eng._sidecar_hot_reload_count == 1
    assert eng._hydrated_capsule_generation > g_cap_1
    assert eng._hydrated_svd_generation > g_svd_1
    assert eng._hydrated_max_plan_id >= 67
    assert eng._hydrated_max_mop_id >= 77
    assert eng._hydrated_theorem_count >= 101
    assert any(it.item_id == "CONJ-AUTO-100" for it in eng.hippocampus.items)


def test_healthz_hot_reloads_warm_container_sidecars() -> None:
    from dream_mcp.auth import AuthSettings
    from dream_mcp.store import InMemoryGcsStore
    from dreamland.at_dream import HIPPOCAMPUS_CAPSULE_OBJECT, HIPPOCAMPUS_SVD_CORE_OBJECT

    cap_v1, svd_v1 = _load_fixture_sidecars_pair()
    mem = InMemoryGcsStore()
    scoped = DreamScopedStore(mem)
    scoped.write_json(HIPPOCAMPUS_CAPSULE_OBJECT, cap_v1)
    scoped.write_json(HIPPOCAMPUS_SVD_CORE_OBJECT, svd_v1)

    app = create_dream_app(
        store=scoped,
        auth_settings=AuthSettings(master_key="m" * 32, owner_passcode="p" * 16),
    )
    client = TestClient(app)
    r1 = client.get("/healthz").json()
    assert r1["hot_reload_count"] == 0
    g1 = r1["capsule_generation"]

    cap_v2 = json.loads(json.dumps(cap_v1))
    svd_v2 = json.loads(json.dumps(svd_v1))
    cap_v2["capsule_sha256"] = "b" * 64
    cap_v2["max_plan_id"] = 67
    cap_v2["max_mop_id"] = 77
    svd_v2["max_plan_id"] = 67
    svd_v2["max_mop_id"] = 77
    svd_v2["pareto_v120_telemetry"] = {"total_theorems_indexed": 101}
    scoped.write_json(HIPPOCAMPUS_CAPSULE_OBJECT, cap_v2)
    scoped.write_json(HIPPOCAMPUS_SVD_CORE_OBJECT, svd_v2)

    r2 = client.get("/healthz").json()
    assert r2["hot_reload_count"] == 1
    assert r2["capsule_generation"] > g1
    assert r2["max_plan_id"] >= 67
    assert r2["max_mop_id"] >= 77
    assert r2["total_theorems_indexed"] >= 101



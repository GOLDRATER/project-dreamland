"""Project Dreamland v25.0.0 — MCP Apps (ui://), Antigravity 2.0 4-Subagent Dispatch & Hooks, and Signed A2A v1.0.1 Tests (PLAN-111)."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from fastapi.testclient import TestClient
import pytest

from dream_mcp import VERSION
from dream_mcp.auth import _sign_token, compute_pkce_s256
from dream_mcp.server import DREAM_TOOL_NAMES, DreamMcpService, build_dream_tool_definitions, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.a2a_v101_protocol import (
    A2ABreakFirewall,
    A2AV101TaskService,
    build_a2a_jwks,
    build_signed_a2a_v101_agent_card,
    rfc8785_jcs_canonicalize,
    run_a2a_v101_protocol_audit,
    verify_a2a_agent_card_jws,
)
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v242_markdown,
    render_notebook_v9_to_v242_omnibus_markdown,
)
from dreamland.autopoietic_upgrader import AutopoieticKernelUpgrader, S1_SOLVER_LEAF_REGISTRY
from dreamland.cli import main as dream_cli_main
from dreamland.code_wizard import CodebaseStandardsRegistry, Google2027SunsetFirewall
from dreamland.epistemic_capsules import bundle_and_verify_connectivity_v242_capsules
from dreamland.epistemic_humility import EpistemicHumilityClassifier
from dreamland.l4_gpu_runner import L4ServerlessSleepRunner, execute_live_connectivity_v242_w15_campaign
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.mcp_apps_bridge import (
    MCP_APP_DENY_BY_DEFAULT_CSP,
    MCP_APP_MIME_TYPE,
    TOOL_UI_RESOURCE_MAP,
    ThreeFlagSemanticCallosum,
    URI_OBSERVATORY_APP,
    URI_CAPSULE_VIEWER_APP,
    URI_SUBAGENT_DAG_APP,
    audit_mcp_app_html_security,
    list_mcp_app_resources,
    read_mcp_app_resource,
    validate_and_extract_sep414_traceparent,
    validate_sep2243_headers,
    verify_mcp_apps_ui_resources,
)
from dreamland.subagent_orchestrator import (
    CANONICAL_4_SUBAGENTS,
    EXPECTED_SUBAGENT_WRITE_SCOPES,
    S4CommutativeSubagentMVCCMerger,
    SubagentHeartbeatSlotManager,
    Z3ConnectivityV242SaboteurGate,
    Z3SubagentScopePartitionVerifier,
    promote_connectivity_v242_theorems,
    run_connectivity_v242_audit,
    run_connectivity_v242_mutant_kill_audit,
    verify_workspace_subagents_and_hooks,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
WO_ID_V242 = "WO-DRM-049-MCP-APPS-SUBAGENTS-A2A101-V242"
MASTER_KEY_TEST = "test-master-key-v242-0123456789abcdef"
OWNER_PASSCODE_TEST = "test-passcode-v242"


@pytest.fixture
def v242_client_bundle(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GRA_MCP_MASTER_KEY", MASTER_KEY_TEST)
    monkeypatch.setenv("GRA_MCP_OWNER_PASSCODE", OWNER_PASSCODE_TEST)
    mem_store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=mem_store)
    return TestClient(app), mem_store, app


def _mint_dream_bearer(app, *, sub: str = "owner-principal-a", aud: str = "Dream", jti: str | None = None) -> str:
    now = int(time.time())
    if aud == "Dream" and jti is None:
        oauth = app.state.oauth
        client = oauth.register_client(
            {
                "client_name": "v242-pytest",
                "redirect_uris": ["http://127.0.0.1:9999/callback"],
            }
        )
        verifier = "v242-pkce-code-verifier-0123456789abcdefghijklmnopqrstuvwxyz"
        challenge = compute_pkce_s256(verifier)
        redirect_url = oauth.issue_authorization_code(
            passcode=OWNER_PASSCODE_TEST,
            client_id=client["client_id"],
            redirect_uri="http://127.0.0.1:9999/callback",
            response_type="code",
            code_challenge=challenge,
            code_challenge_method="S256",
            scope="mcp:tools",
            resource="http://testserver/mcp",
            state="st-v242",
            issuer="http://testserver",
        )
        import urllib.parse

        code = urllib.parse.parse_qs(urllib.parse.urlparse(redirect_url).query)["code"][0]
        tok = oauth.exchange_token(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": "http://127.0.0.1:9999/callback",
                "client_id": client["client_id"],
                "code_verifier": verifier,
            }
        )
        return str(tok["access_token"])
    return _sign_token(
        {
            "typ": "access",
            "iss": "dream-mcp-test",
            "sub": sub,
            "aud": aud,
            "jti": jti or hashlib.sha256(f"{sub}:{aud}:{now}".encode("utf-8")).hexdigest()[:24],
            "iat": now,
            "exp": now + 3600,
            "scope": "mcp:tools",
        },
        MASTER_KEY_TEST,
    )


def test_v242_version_metadata_docs_and_deploy_configs() -> None:
    assert VERSION == "25.0.0"
    assert importlib.metadata.version("project-dreamland") == "25.0.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "25.0.0"' in pp and "PLAN-111" in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert len(gemini) <= 300
    assert "v25.0.0" in gemini[0]
    for plan in ("PLAN-111", "PLAN-110", "PLAN-109", "PLAN-108", "PLAN-107"):
        assert plan in gemini[2], f"Missing {plan} in GEMINI.md line 3"
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v25.0.0" in readme and "PLAN-111" in readme and "v24.1.0" in readme
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v25.0.0" in yaml_t and "version: v25-0-0" in yaml_t
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert df == dfd
    assert "COPY .agents/ /app/.agents/" in df
    assert "VERSION == '25.0.0'" in df and "Z3ConnectivityV242SaboteurGate" in df and "CONNECTIVITY_V242_AUDIT" in df
    df_l4 = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "COPY .agents/ /app/.agents/" in df_l4
    assert "Z3ConnectivityV242SaboteurGate" in df_l4 and "VERSION == '25.0.0'" in df_l4
    dm = (REPO_ROOT / "scripts/deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v25-0-0" in dm and "ALLOW_UNAUTH_ARGS" in dm
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "--w15-connectivity" in ds and "run-w15-connectivity-burst" in ds and "v25.0.0" in ds and "version=v25-0-0" in ds
    pr = (REPO_ROOT / "scripts/provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v25.0.0" in pr and "PLAN-95..113" in pr
    edges = (REPO_ROOT / "docs/dreamland/ARCHITECTURAL_EDGES_AND_BOUNDS_V232.md").read_text(encoding="utf-8")
    assert "v25.0.0" in edges and "PLAN-111" in edges and "CONJ-AUTO-116" in edges
    manifest = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    assert len(json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8")) <= 8192
    assert len(DREAM_TOOL_NAMES) == 10 and list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_v242_tools_list_attaches_mcp_app_ui_and_sep2549_cache_hints() -> None:
    tools = build_dream_tool_definitions()
    assert [t["name"] for t in tools] == list(DREAM_TOOL_NAMES)
    assert len(tools) == 10
    for tool in tools:
        meta = tool.get("_meta") or {}
        ui = meta.get("ui") or {}
        assert ui.get("resourceUri") in {URI_OBSERVATORY_APP, URI_SUBAGENT_DAG_APP, URI_CAPSULE_VIEWER_APP}
        assert ui.get("resourceUri") == TOOL_UI_RESOURCE_MAP[tool["name"]]
        cc = meta.get("cacheControl") or {}
        assert isinstance(cc.get("ttlMs"), int) and cc["ttlMs"] >= 0
        assert cc.get("cacheScope") in {"public", "private", "none"}


def test_v242_mcp_apps_ui_resources_csp_and_security(v242_client_bundle) -> None:
    client, _mem_store, app = v242_client_bundle
    rep = verify_mcp_apps_ui_resources(repo_root=REPO_ROOT)
    assert rep["ok"] is True and rep["mcp_apps_ui_resources_verified"] is True
    assert rep["resource_count"] == 3 and rep["tool_ui_binding_count"] == 10

    listed = list_mcp_app_resources()
    uris = {r["uri"] for r in listed}
    assert uris == {URI_OBSERVATORY_APP, URI_SUBAGENT_DAG_APP, URI_CAPSULE_VIEWER_APP}
    for res in listed:
        assert res["mimeType"] == MCP_APP_MIME_TYPE
        csp = res["_meta"]["ui"]["csp"]
        assert csp == MCP_APP_DENY_BY_DEFAULT_CSP
        assert csp["defaultSrc"] == "'none'"

    obs = read_mcp_app_resource(URI_OBSERVATORY_APP, repo_root=REPO_ROOT)
    obs_html = obs["contents"][0]["text"]
    assert "DreamMcpAppHostBridge" in obs_html
    assert 'data-panel-slot="21"' in obs_html
    assert audit_mcp_app_html_security(obs_html)["ok"] is True

    dag = read_mcp_app_resource(URI_SUBAGENT_DAG_APP, repo_root=REPO_ROOT)
    dag_html = dag["contents"][0]["text"]
    assert "ui/notifications/tool-result" in dag_html
    assert audit_mcp_app_html_security(dag_html)["ok"] is True
    assert audit_mcp_app_html_security("<script>x.innerHTML='bad'</script>")["ok"] is False

    token = _mint_dream_bearer(app)
    hdrs = {"Authorization": f"Bearer {token}", "MCP-Protocol-Version": "2026-07-28"}
    r_list = client.post("/mcp", headers=hdrs, json={"jsonrpc": "2.0", "id": 1, "method": "resources/list"})
    assert r_list.status_code == 200 and len(r_list.json()["result"]["resources"]) == 3
    r_bad = client.post(
        "/mcp",
        headers=hdrs,
        json={"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": "ui://dreamland/missing"}},
    )
    assert r_bad.status_code == 200 and r_bad.json()["error"]["code"] == -32602


def test_v242_dual_mcp_protocols_discover_sep2243_and_sep414(v242_client_bundle) -> None:
    client, _mem_store, app = v242_client_bundle
    token = _mint_dream_bearer(app)
    base_hdrs = {"Authorization": f"Bearer {token}"}

    # MCP 2025-11-25 initialize
    init_25 = client.post(
        "/mcp",
        headers=base_hdrs,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
    )
    assert init_25.status_code == 200
    assert init_25.json()["result"]["protocolVersion"] == "2025-11-25"
    assert init_25.headers.get("mcp-protocol-version") == "2025-11-25"

    # Stateless MCP 2026-07-28 initialize + server/discover
    init_26 = client.post(
        "/mcp",
        headers={**base_hdrs, "MCP-Protocol-Version": "2026-07-28"},
        json={"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
    )
    assert init_26.status_code == 200
    assert init_26.json()["result"]["protocolVersion"] == "2026-07-28"
    assert init_26.headers.get("mcp-protocol-version") == "2026-07-28"

    disc = client.post(
        "/mcp",
        headers={**base_hdrs, "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "server/discover"},
        json={"jsonrpc": "2.0", "id": 3, "method": "server/discover"},
    )
    assert disc.status_code == 200
    d_res = disc.json()["result"]
    assert "2026-07-28" in d_res["supportedProtocolVersions"] and "2025-11-25" in d_res["supportedProtocolVersions"]

    # SEP-2243 mismatch returns HTTP 400
    bad_hdr = client.post(
        "/mcp",
        headers={**base_hdrs, "Mcp-Method": "tools/list"},
        json={"jsonrpc": "2.0", "id": 4, "method": "resources/list"},
    )
    assert bad_hdr.status_code == 400
    assert (
        validate_sep2243_headers(
            {"Mcp-Method": "tools/call", "Mcp-Name": "dream"},
            {"method": "tools/call", "params": {"name": "other"}},
        )[0]
        is False
    )

    # SEP-414 traceparent valid & invalid (-32602)
    tp_ok = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    assert validate_and_extract_sep414_traceparent(None, {"_meta": {"traceparent": tp_ok}})[0] is True
    r_tp_ok = client.post(
        "/mcp",
        headers=base_hdrs,
        json={"jsonrpc": "2.0", "id": 5, "method": "tools/list", "params": {"_meta": {"traceparent": tp_ok}}},
    )
    assert r_tp_ok.status_code == 200 and "result" in r_tp_ok.json()
    r_tp_bad = client.post(
        "/mcp",
        headers=base_hdrs,
        json={
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/list",
            "params": {"_meta": {"traceparent": "00-00000000000000000000000000000000-00f067aa0ba902b7-01"}},
        },
    )
    assert r_tp_bad.status_code == 200 and r_tp_bad.json()["error"]["code"] == -32602


def test_v242_three_flag_semantic_callosum_orthogonality_and_bessel() -> None:
    rep = ThreeFlagSemanticCallosum().verify_callosum_suite()
    assert rep["ok"] is True
    assert rep["semantic_callosum_three_flag_bessel_verified"] is True
    assert float(rep["core_bleed_fro"]) < 1e-14
    assert float(rep["scar_bleed_fro"]) < 1e-14
    assert float(rep["max_fused_norm"]) <= 1.0


def test_v242_nine_s1_leaves_certified_and_zero_k0_mutations() -> None:
    assert len(S1_SOLVER_LEAF_REGISTRY) == 11
    assert any(
        entry.get("leaf_id") == "vectorized_three_flag_semantic_callosum_project"
        for entry in S1_SOLVER_LEAF_REGISTRY
    )
    upg = AutopoieticKernelUpgrader(repo_root=REPO_ROOT)
    s1 = upg.certify_all_nine_s1_leaves()
    assert s1["ok"] is True
    assert s1["s1_autopoietic_leaves_certified_count"] == 9
    assert s1["s1_all_capsules_blake3_nonempty_verified"] is True
    assert s1["k0_constitutional_mutations_count"] == 0
    bug = upg.verify_bisimulation_three_flag_semantic_callosum_leaf(inject_bug=True)
    assert bug["ok"] is False


def test_v242_workspace_four_subagents_hooks_and_gate_cli() -> None:
    ws = verify_workspace_subagents_and_hooks(REPO_ROOT)
    assert ws["ok"] is True
    assert ws["antigravity_4_subagents_and_hooks_verified"] is True
    assert ws["subagents_verified_count"] == 4

    gate_script = REPO_ROOT / ".agents/scripts/dreamland_hook_gate.py"
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}

    pre_k0 = subprocess.run(
        [sys.executable, str(gate_script), "--event", "PreToolUse"],
        input=json.dumps({"toolCall": {"name": "replace_file_content", "args": {"TargetFile": "src/dreamland/lean4_proof_kernel.py"}}}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert pre_k0.returncode == 0, pre_k0.stderr
    assert json.loads(pre_k0.stdout)["decision"] == "deny"

    pre_l4 = subprocess.run(
        [sys.executable, str(gate_script), "--event", "PreToolUse"],
        input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "./scripts/deploy_dream_sleep_job.sh --profile gpu-l4 --apply"}}}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert pre_l4.returncode == 0, pre_l4.stderr
    assert json.loads(pre_l4.stdout)["decision"] == "deny"

    post_scrub = subprocess.run(
        [sys.executable, str(gate_script), "--event", "PostToolUse"],
        input=json.dumps({"rawResult": "key=" + "sk-" + "1234567890" + "abcdefghij123456"}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert post_scrub.returncode == 0, post_scrub.stderr
    post_doc = json.loads(post_scrub.stdout)
    assert ("sk-" + "1234567890") not in json.dumps(post_doc)
    assert "[REDACTED_API_KEY]" in post_doc["overwriteResult"]

    stop_escrow = subprocess.run(
        [sys.executable, str(gate_script), "--event", "Stop"],
        input=json.dumps({"activeEscrowReservedUsd": 0.05}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert stop_escrow.returncode == 0, stop_escrow.stderr
    assert json.loads(stop_escrow.stdout)["decision"] == "continue"


def test_v242_z3_scope_partition_and_subagent_heartbeat_slots() -> None:
    part = Z3SubagentScopePartitionVerifier().verify_partition(EXPECTED_SUBAGENT_WRITE_SCOPES)
    assert part["ok"] is True
    assert set(EXPECTED_SUBAGENT_WRITE_SCOPES.keys()) == set(CANONICAL_4_SUBAGENTS)

    bad_scopes = dict(EXPECTED_SUBAGENT_WRITE_SCOPES)
    bad_scopes["oracle-k0"] = ["src/dreamland/lean4_proof_kernel.py"]
    assert Z3SubagentScopePartitionVerifier().verify_partition(bad_scopes)["ok"] is False

    overlap_scopes = dict(EXPECTED_SUBAGENT_WRITE_SCOPES)
    overlap_scopes["chronicler-sync"] = list(EXPECTED_SUBAGENT_WRITE_SCOPES["explorer-s1"])
    assert Z3SubagentScopePartitionVerifier().verify_partition(overlap_scopes)["ok"] is False

    scoped = DreamScopedStore(InMemoryGcsStore())
    mgr = SubagentHeartbeatSlotManager(store=scoped)
    hb1 = mgr.emit_heartbeat(wo_id=WO_ID_V242, subagent_id="explorer-s1", status="RUNNING", progress_pct=50.0, fencing_token=1)
    hb2 = mgr.emit_heartbeat(wo_id=WO_ID_V242, subagent_id="saboteur-fuzz", status="RUNNING", progress_pct=75.0, fencing_token=1)
    assert hb1["ok"] is True and hb2["ok"] is True
    assert hb1["blob"] != hb2["blob"]


def test_v242_s4_24_permutation_mvcc_closure() -> None:
    rep = S4CommutativeSubagentMVCCMerger().verify_all_24_permutations()
    assert rep["ok"] is True
    assert rep["subagent_s4_24_permutation_mvcc_closure_verified"] is True
    assert rep["permutations_checked"] == 24
    assert rep["unique_sha256_digests"] == 1
    assert rep["unique_blake3_digests"] == 1
    assert rep["overlap_collision_blocked"] is True


def test_v242_rfc8785_jcs_es256_agent_card_jwks_and_compat_shim(v242_client_bundle) -> None:
    client, _mem_store, _app = v242_client_bundle
    jcs_a = rfc8785_jcs_canonicalize({"b": 1.0, "a": {"z": True, "y": None}})
    jcs_b = rfc8785_jcs_canonicalize({"a": {"y": None, "z": True}, "b": 1})
    assert jcs_a == jcs_b == b'{"a":{"y":null,"z":true},"b":1}'

    card_r = client.get("/.well-known/agent-card.json")
    assert card_r.status_code == 200
    card = card_r.json()
    assert card["version"] == "25.0.0"
    assert len(card["supportedInterfaces"]) >= 2
    assert card["capabilities"]["extendedAgentCard"] is True
    assert card["signatures"]
    assert "kind" not in json.dumps(card)

    jwks_r = client.get("/.well-known/jwks.json")
    assert jwks_r.status_code == 200
    jwks = jwks_r.json()
    assert jwks["keys"][0]["alg"] == "ES256"
    ver = verify_a2a_agent_card_jws(card, jwks)
    assert ver["ok"] is True and ver["a2a_v101_jcs_jws_signature_verified"] is True

    tampered = dict(card, version="99.9.9")
    assert verify_a2a_agent_card_jws(tampered, jwks)["ok"] is False

    compat_r = client.get("/.well-known/agent-card.json?compat=0.3")
    assert compat_r.status_code == 200
    assert compat_r.json()["protocolVersion"] == "0.3.0"


def test_v242_a2a_v1_oauth_locked_lifecycle_and_principal_isolation(v242_client_bundle) -> None:
    client, _mem_store, app = v242_client_bundle
    unauth = client.post("/a2a/v1", json={"jsonrpc": "2.0", "id": 1, "method": "tasks/list"})
    assert unauth.status_code == 401

    tok_a = _mint_dream_bearer(app, sub="principal-a", jti="jti-v242-a")
    tok_b = _mint_dream_bearer(app, sub="principal-b", jti="jti-v242-b")
    h_a = {"Authorization": f"Bearer {tok_a}"}
    h_b = {"Authorization": f"Bearer {tok_b}"}

    send_r = client.post(
        "/a2a/v1",
        headers=h_a,
        json={
            "action": "SendMessage",
            "message": {"role": "ROLE_USER", "parts": [{"text": "verify semantic callosum"}]},
        },
    )
    assert send_r.status_code == 200, send_r.text
    task = send_r.json()["task"]
    task_id = task["id"]
    assert str(task["status"]["state"]).startswith("TASK_STATE_")

    get_a = client.post("/a2a/v1", headers=h_a, json={"action": "GetTask", "taskId": task_id})
    assert get_a.status_code == 200 and get_a.json()["id"] == task_id

    # Cross-tenant isolation: principal B must NOT read principal A's task
    get_b = client.post("/a2a/v1", headers=h_b, json={"action": "GetTask", "taskId": task_id})
    assert get_b.status_code in {403, 404}

    list_a = client.post("/a2a/v1", headers=h_a, json={"action": "ListTasks"})
    assert list_a.status_code == 200 and list_a.json()["totalSize"] >= 1

    ext = client.post("/a2a/v1", headers=h_a, json={"action": "GetExtendedAgentCard"})
    assert ext.status_code == 200
    ext_card = ext.json()
    assert any(s["id"] == "subagent-dag-mvcc" for s in ext_card["skills"])

    cancel_r = client.post("/a2a/v1", headers=h_a, json={"action": "CancelTask", "taskId": task_id})
    assert cancel_r.status_code == 400 and cancel_r.json()["error"] == "A2ABREAK_BLOCKED"


def test_v242_a2abreak_8_attack_vectors_blocked() -> None:
    rep = A2ABreakFirewall().run_all_8_attack_vectors()
    assert rep["ok"] is True
    assert rep["a2abreak_8_attack_vectors_blocked"] is True
    assert rep["vectors_blocked_count"] == 8
    assert rep["vectors_total"] == 8
    assert rep["valid_request_allowed"] is True


def test_v242_code_wizard_13_codebases_and_2027_sunset_firewall() -> None:
    reg = CodebaseStandardsRegistry().audit_registry()
    assert reg["ok"] is True and reg["codebases_cataloged_count"] == 13
    assert "GOOGLE_AGENTIC_2027_INTEROP" in reg["codebase_ids"]

    fw = Google2027SunsetFirewall()
    repo_rep = fw.audit_repo_2027_sunset_firewall(REPO_ROOT)
    assert repo_rep["ok"] is True
    assert repo_rep["google_2027_sunset_firewall_verified"] is True
    assert repo_rep["repo_violations_count"] == 0
    assert repo_rep["synthetic_probes_caught"] == 5
    assert repo_rep["synthetic_probes_total"] == 5
    for tok in Google2027SunsetFirewall.FORBIDDEN_TOKENS:
        assert fw.scan_text_for_2027_sunset_violations(f"legacy ref {tok}")


def test_v242_conj148_149_zero_sorry_humility_and_oci_blake3_capsules() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p148 = lk.prove_conj148_four_subagent_quadratic_attention_lagrange_sos()
    p149 = lk.prove_conj149_semantic_lexical_convex_fusion_bessel_sos()
    assert p148["ok"] is True and p148["sorry_axioms_admitted"] == 0
    assert p149["ok"] is True and p149["sorry_axioms_admitted"] == 0

    prom = promote_connectivity_v242_theorems()
    assert prom["ok"] is True
    assert prom["proof_148"]["ok"] is True and prom["proof_149"]["ok"] is True
    assert "CONJ-AUTO-148" in prom["promoted_theorem_ids"] and "CONJ-AUTO-149" in prom["promoted_theorem_ids"]
    assert prom["conj_auto_116_reserved_unminted"] is True
    assert prom["false_pin04_novelty_claims"] == 0
    assert prom["sorry_axioms_admitted"] == 0
    assert prom["novelty_claims_properly_blocked"] is True

    caps = bundle_and_verify_connectivity_v242_capsules()
    assert caps["ok"] is True
    assert caps["capsules_verified_count"] == 4
    assert caps["adversarial_blocked_count"] == 2
    assert EpistemicHumilityClassifier is not None


def test_v242_z3_14_traps_and_10_mutants_killed() -> None:
    z3_rep = Z3ConnectivityV242SaboteurGate().run_all_traps()
    assert z3_rep["ok"] is True
    assert z3_rep["connectivity_v242_z3_traps_caught"] == 14
    assert z3_rep["traps_total"] == 14
    assert z3_rep["z3_python_parity_100pct"] is True

    mut = run_connectivity_v242_mutant_kill_audit(repo_root=REPO_ROOT)
    assert mut["ok"] is True
    assert mut["mutants_killed"] == 10
    assert mut["mutants_total"] == 10
    assert mut["connectivity_v242_mutant_kill_ratio"] == 1.0


def test_v242_routing_health_console_sse_cli_and_deploy_dry_run(
    v242_client_bundle,
    capsys: pytest.CaptureFixture[str],
) -> None:
    client, mem_store, _app = v242_client_bundle
    eng = AtDreamSovereignEngine(store=mem_store, repo_root=str(REPO_ROOT))
    r_aud = eng.dream("NOCTURNAL_ODYSSEY", action="CONNECTIVITY_V242_AUDIT")
    assert r_aud["ok"] is True and r_aud["overlay_mutated"] is False
    r_read = eng.dream("NOCTURNAL_ODYSSEY", action="READ_LATEST_CONNECTIVITY_V242_L4")
    assert r_read["ok"] is True and r_read["overlay_mutated"] is False

    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "25.0.0"
    assert hd["tool_count"] == 10
    assert hd["connectivity_v242_ready"] is True

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="connectivity-v242-badge"' in con.text
    assert "13 CODEBASES" in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: connectivity_v242_telemetry" in sse.text

    rc = dream_cli_main(["sleep-job", "--action", "read-latest-connectivity-v242-l4", "--json"])
    assert rc == 0
    cli_doc = json.loads(capsys.readouterr().out)
    assert cli_doc["ok"] is True and cli_doc["action"] == "read-latest-connectivity-v242-l4"

    dry = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts/deploy_dream_sleep_job.sh"),
            "--profile",
            "gpu-l4",
            "--shape",
            "l4-4c16g",
            "--w15-connectivity",
            "--dry-run",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    assert "dream-l4-sleep-job:v25.0.0" in dry.stdout
    assert "version=v25-0-0" in dry.stdout
    assert "run-w15-connectivity-burst" in dry.stdout


# ==============================================================================
# Deep Tier (-m deep, 6 tests)
# ==============================================================================


@pytest.mark.deep
def test_v242_w15_local_sim_sharded_burst_and_tf32_guard() -> None:
    runner = L4ServerlessSleepRunner(repo_root=REPO_ROOT)
    w15 = runner.run_connectivity_v242_sharded_l4_burst(
        shape="cpu-free",
        scale="smoke",
        task_count=2,
        simulate_all_shards_locally=True,
        use_jax_mjx=False,
        persist_gcs=False,
        is_self_check=True,
    )
    assert w15["ok"] is True
    assert w15["total_fuzz_crashes"] == 0
    assert w15["connectivity_v242_z3_traps_caught"] == 14
    assert w15["connectivity_v242_mutant_kill_ratio"] == 1.0
    assert float(w15["active_escrow_reserved_usd"]) == 0.0
    assert w15.get("tf32_banned", True) is True


@pytest.mark.deep
def test_v242_w15_campaign_budget_cap_and_escrow_zero() -> None:
    scoped = DreamScopedStore(InMemoryGcsStore())
    camp = execute_live_connectivity_v242_w15_campaign(
        repo_root=REPO_ROOT,
        store=scoped,
        bursts=1,
        l4_burst_mode="local-sim",
        budget_cap_usd=0.10,
        persist_gcs=False,
        is_self_check=True,
    )
    assert camp["ok"] is True
    assert camp["l4_w15_bursts_completed"] == 1
    assert camp["total_w15_fuzz_crashes"] == 0
    assert float(camp["w15_settled_usd"]) <= 0.10
    assert float(camp["active_escrow_reserved_usd"]) == 0.0


@pytest.mark.deep
def test_v242_isolated_epoch_40_predicates_and_notebook_delta(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    w15_sim = {
        "ok": True,
        "run_id": "W15-TEST-SIM",
        "l4_w15_bursts_completed": 1,
        "all_bursts_nvidia_l4_attested": True,
        "total_w15_gpu_worlds": 131072,
        "total_w15_dpp_branches": 128,
        "total_w15_fuzz_inputs": 262144,
        "total_w15_fuzz_crashes": 0,
        "w15_settled_usd": 0.042,
        "active_escrow_reserved_usd": 0.0,
    }
    delta_p = tmp_path / "NOTEBOOK_DELTA_V180_TO_V242_MCP_APPS_SUBAGENTS_A2A101.md"
    omnibus_p = tmp_path / "NOTEBOOK_V9_TO_V242_OMNIBUS.md"
    rep = FreeRunningAutonomyHarness.run_connectivity_v242_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        delta_v180_v242_path=delta_p,
        omnibus_v242_path=omnibus_p,
        live_overlay_path=sdir / "live_overlay_state.json",
        latest_connectivity_v242_l4_receipt=w15_sim,
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        wo_id=WO_ID_V242,
        simd_pytest_telemetry={"passed": 1003, "failed": 0, "full_suite_duration_s": 13.0},
        deep_tier_pytest_passed=314,
        deep_tier_duration_s=95.0,
        workstation_git_sha_and_null_active_wo_verified=True,
        cockpit_drive_post_seal_commit_and_revision_verified=True,
        cloud_run_deployed_v242=True,
        cloud_run_revision="dream-mcp-cortex-00057-sim",
    )
    assert rep["ok"] is True
    tel = rep["connectivity_v242_telemetry"]
    assert tel["total_theorems_indexed"] == 148
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["s1_autopoietic_leaves_certified_count"] == 9
    assert tel["k0_constitutional_mutations_count"] == 0
    assert tel["dream_tool_count"] == 10
    pred = rep["acceptance_predicate_report"]
    assert pred["passed"] is True, pred
    assert pred["checked_count"] == 40
    assert pred["failures"] == []
    assert delta_p.stat().st_size >= 32_768
    assert omnibus_p.stat().st_size >= delta_p.stat().st_size
    assert "CONJ-AUTO-148" in delta_p.read_text(encoding="utf-8")
    assert "A2A v1.0.1" in omnibus_p.read_text(encoding="utf-8")
    assert render_notebook_delta_v180_to_v242_markdown(jdir, sdir)["ok"] is True
    assert render_notebook_v9_to_v242_omnibus_markdown(jdir, sdir)["ok"] is True


@pytest.mark.deep
def test_v242_server_smoke_subprocess() -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-m", "dream_mcp.server", "--smoke"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "SMOKE_OK Dream 2025-11-25 10 version=25.0.0" in proc.stdout
    assert "c242_traps=14" in proc.stdout


@pytest.mark.deep
def test_v242_cli_callosum_subagents_a2a_and_read_latest(capsys: pytest.CaptureFixture[str]) -> None:
    for argv in (
        ["sleep-job", "--action", "read-latest-connectivity-v242-l4", "--json"],
        ["code-wizard", "--action", "audit", "--json"],
        ["code-wizard", "--action", "agent-card", "--json"],
    ):
        rc = dream_cli_main(argv)
        assert rc == 0, f"argv={argv} failed"
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True


@pytest.mark.deep
def test_v242_audit_uncached_and_hook_gate_roundtrip() -> None:
    aud = run_connectivity_v242_audit(REPO_ROOT, force_uncached=True)
    assert aud["ok"] is True
    assert aud["s1_autopoietic_leaves_certified_count"] == 9
    assert aud["total_theorems_indexed"] == 148
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["connectivity_v242_z3_traps_caught"] == 14
    assert aud["connectivity_v242_mutant_kill_ratio"] == 1.0
    assert run_a2a_v101_protocol_audit()["ok"] is True

    gate_script = REPO_ROOT / ".agents/scripts/dreamland_hook_gate.py"
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    pre_ok = subprocess.run(
        [sys.executable, str(gate_script), "--event", "PreToolUse"],
        input=json.dumps({"toolCall": {"name": "replace_file_content", "args": {"TargetFile": "src/dreamland/mcp_apps_bridge.py"}}}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert pre_ok.returncode == 0, pre_ok.stderr
    assert json.loads(pre_ok.stdout)["decision"] == "allow"

    pre_sunset = subprocess.run(
        [sys.executable, str(gate_script), "--event", "PreToolUse"],
        input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "pip install google-generativeai"}}}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert pre_sunset.returncode == 0, pre_sunset.stderr
    assert json.loads(pre_sunset.stdout)["decision"] == "deny"

    stop_ok = subprocess.run(
        [sys.executable, str(gate_script), "--event", "Stop"],
        input=json.dumps({"activeEscrowReservedUsd": 0.0}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert stop_ok.returncode == 0, stop_ok.stderr
    assert json.loads(stop_ok.stdout)["decision"] == "allow"

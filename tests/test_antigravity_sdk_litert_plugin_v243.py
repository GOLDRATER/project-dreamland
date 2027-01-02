"""Comprehensive test suite for Project Dreamland v24.3.0 (PLAN-112 / WO-DRM-050).

Covers all 4 Pillars at $0.00 L4 GPU spend:
  1. Native google-antigravity (v0.1.24) 3-layer harness & offline LiteRT Gemma 4 brainstem
  2. Multi-surface .agents/ plugin, rules, skills (incl. hidden disable-slash-command: true),
     executable dynamic workflow, SEP-1865 ui://dreamland/capsule-viewer, 600dp+ foldable CSS,
     /generative_ui widget, and <15 ms zero-network CLI /statusline + scrubbed deep links
  3. 150th theorem milestone (CONJ-AUTO-150..151, 0 sorry, CONJ-AUTO-116 RESERVED_UNMINTED)
     and 10th BLAKE3-sealed S1 autopoietic leaf (vectorized_kv_prefix_scar_compact_select)
  4. 12/12 Z3 traps, 10/10 mutants, server/CLI/SSE/health wiring, and 35/35 epoch predicates
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from dream_mcp import VERSION
from dream_mcp.auth import _sign_token, compute_pkce_s256
from dream_mcp.server import DREAM_TOOL_NAMES, build_dream_tool_definitions, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore
from dreamland.antigravity_sdk_bridge import (
    ANTIGRAVITY_V243_AUDIT_SCHEMA,
    DreamlandAntigravityHarness,
    VilleSurpriseTriggerBridge,
    Z3AntigravitySdkV243SaboteurGate,
    _BudgetConfig,
    _CompactionConfig,
    _LiteRTAgentConfig,
    _LocalAgentConfig,
    _LocalConnectionStrategy,
    _LocalOpenAIAgentConfig,
    _POLICY,
    _StopDecision,
    _StopHookResult,
    _SubagentConfig,
    _ToolRunner,
    _UsageMetadata,
    load_antigravity_sdk_symbols,
    promote_antigravity_v243_theorems,
    run_antigravity_v243_audit,
    run_antigravity_v243_mutant_kill_audit,
    scalar_kv_prefix_scar_compact_select,
    vectorized_kv_prefix_scar_compact_select,
)
from dreamland.at_dream import AtDreamSovereignEngine
from dreamland.autonomy import (
    FreeRunningAutonomyHarness,
    render_notebook_delta_v180_to_v243_markdown,
    render_notebook_v9_to_v243_omnibus_markdown,
)
from dreamland.autopoietic_upgrader import (
    AutopoieticKernelUpgrader,
    S1_SOLVER_LEAF_REGISTRY,
)
from dreamland.bus_relay import build_repo_api_manifest
from dreamland.cli import main as dream_cli_main
from dreamland.code_wizard import CodebaseStandardsRegistry, build_a2a_agent_card
from dreamland.dream_bus import DreamWorkOrderBus
from dreamland.dreamstem import Order2TelescopingVilleGate
from dreamland.epistemic_capsules import bundle_and_verify_antigravity_v243_capsules
from dreamland.epistemic_humility import audit_antigravity_v243_theorems
from dreamland.lean4_proof_kernel import Lean4ConstructiveKernel
from dreamland.mcp_apps_bridge import (
    MCP_APP_DENY_BY_DEFAULT_CSP,
    MCP_APP_MIME_TYPE,
    TOOL_UI_RESOURCE_MAP,
    URI_CAPSULE_VIEWER_APP,
    URI_OBSERVATORY_APP,
    URI_SUBAGENT_DAG_APP,
    audit_mcp_app_html_security,
    list_mcp_app_resources,
    read_mcp_app_resource,
    render_capsule_viewer_mcp_app_html,
    render_generative_ui_capsule_widget_html,
    verify_generative_ui_widget_contract,
    verify_mcp_apps_ui_resources,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
WO_ID_V243 = "WO-DRM-050-ANTIGRAVITY-SDK-V0124-LITERT-PLUGIN-V243"
MASTER_KEY_TEST = "test-master-key-v243-0123456789abcdef"
OWNER_PASSCODE_TEST = "test-passcode-v243"


@pytest.fixture
def v243_client_bundle(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GRA_MCP_MASTER_KEY", MASTER_KEY_TEST)
    monkeypatch.setenv("GRA_MCP_OWNER_PASSCODE", OWNER_PASSCODE_TEST)
    mem_store = DreamScopedStore(InMemoryGcsStore())
    app = create_dream_app(store=mem_store)
    return TestClient(app), mem_store, app


def _mint_dream_bearer(app, *, sub: str = "owner-v243", aud: str = "Dream") -> str:
    now = int(time.time())
    if aud == "Dream":
        oauth = app.state.oauth
        client = oauth.register_client(
            {
                "client_name": "v243-pytest",
                "redirect_uris": ["http://127.0.0.1:9999/callback"],
            }
        )
        verifier = "v243-pkce-code-verifier-0123456789abcdefghijklmnopqrstuvwxyz"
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
            state="st-v243",
            issuer="http://testserver",
        )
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
            "jti": hashlib.sha256(f"{sub}:{aud}:{now}".encode("utf-8")).hexdigest()[:24],
            "iat": now,
            "exp": now + 3600,
            "scope": "mcp:tools",
        },
        MASTER_KEY_TEST,
    )


def _load_statusline_mod():
    sl_path = REPO_ROOT / "scripts" / "agy_dreamland_statusline.py"
    spec = importlib.util.spec_from_file_location("_agy_dreamland_statusline_test", sl_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ==============================================================================
# Fast Tier (22 tests)
# ==============================================================================


def test_v243_version_metadata_docs_configs_and_manifest_budget() -> None:
    assert VERSION == "24.3.0"
    assert importlib.metadata.version("project-dreamland") == "24.3.0"
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "24.3.0"' in pp and "PLAN-112" in pp and "PLAN-111" in pp
    gemini = (REPO_ROOT / "GEMINI.md").read_text(encoding="utf-8").splitlines()
    assert 180 <= len(gemini) <= 300
    assert "v24.3.0" in gemini[0]
    for plan in ("PLAN-112", "PLAN-111", "PLAN-110", "PLAN-109", "PLAN-108", "PLAN-107"):
        assert plan in gemini[2], f"Missing {plan} in GEMINI.md line 3"
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v24.3.0" in readme and "PLAN-112" in readme and "v24.2.0" in readme
    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    dfd = (REPO_ROOT / "Dockerfile.dream").read_text(encoding="utf-8")
    assert df == dfd
    assert "COPY scripts/agy_dreamland_statusline.py /app/scripts/agy_dreamland_statusline.py" in df
    assert "Z3AntigravitySdkV243SaboteurGate" in df and "ANTIGRAVITY_V243_AUDIT" in df and "VERSION == '24.3.0'" in df
    df_l4 = (REPO_ROOT / "Dockerfile.dream_job_l4").read_text(encoding="utf-8")
    assert "COPY scripts/agy_dreamland_statusline.py /app/scripts/agy_dreamland_statusline.py" in df_l4
    assert "Z3AntigravitySdkV243SaboteurGate" in df_l4 and "VERSION == '24.3.0'" in df_l4
    yaml_t = (REPO_ROOT / "infra/cloud_run_job_l4.yaml").read_text(encoding="utf-8")
    assert "dream-l4-sleep-job:v24.3.0" in yaml_t and "version: v24-3-0" in yaml_t and "PLAN-95..112" in yaml_t
    dm = (REPO_ROOT / "scripts/deploy_dream_mcp.sh").read_text(encoding="utf-8")
    assert "version=v24-3-0" in dm
    ds = (REPO_ROOT / "scripts/deploy_dream_sleep_job.sh").read_text(encoding="utf-8")
    assert "v24.3.0" in ds and "version=v24-3-0" in ds
    pr = (REPO_ROOT / "scripts/provision_tier2_l4_job.sh").read_text(encoding="utf-8")
    assert "v24.3.0" in pr and "PLAN-95..112" in pr
    edges = (REPO_ROOT / "docs/dreamland/ARCHITECTURAL_EDGES_AND_BOUNDS_V232.md").read_text(encoding="utf-8")
    assert "v24.3.0" in edges and "PLAN-112" in edges and "CONJ-AUTO-150" in edges
    manifest = build_repo_api_manifest(REPO_ROOT / "src/dreamland")
    assert len(json.dumps(manifest, sort_keys=True, allow_nan=False).encode("utf-8")) <= 8192
    assert len(DREAM_TOOL_NAMES) == 10 and list(DREAM_TOOL_NAMES) == sorted(DREAM_TOOL_NAMES)


def test_v243_lazy_sdk_probe_and_3layer_harness_verification() -> None:
    syms = load_antigravity_sdk_symbols()
    assert isinstance(syms, dict)
    assert "backend" in syms
    h = DreamlandAntigravityHarness(repo_root=REPO_ROOT)
    rep = h.verify_3layer_and_presets()
    assert rep["ok"] is True
    assert rep["antigravity_sdk_3layer_harness_verified"] is True
    assert rep["litert_gemma4_kv_prefix_and_vision_config_verified"] is True
    assert rep["orchestrator_helium_hydrogen_and_eval_preset_verified"] is True
    assert rep["beta_workflows_fanout_verified"] is True
    assert rep["fail_closed_predicate_denied"] is True
    assert int(rep["sep414_span_count"]) >= 1
    assert float(rep["estimated_spend_usd"]) == 0.0


def test_v243_local_agent_config_tilde_guard_and_orchestrator_presets() -> None:
    with pytest.raises(ValueError):
        _LocalAgentConfig(app_data_dir="~/unexpanded")
    cfg_v = _LocalAgentConfig(vertex=True, project="goldrater-web", model="gemini-neon")
    assert cfg_v.vertex is True and cfg_v.model == "gemini-neon"
    lw = cfg_v.lightweight()
    ev = cfg_v.eval()
    assert lw.lightweight_preset is True and ev.eval_preset is True
    sub = _SubagentConfig(name="explorer-s1", description="Read-only scout", read_only=True)
    assert sub.name == "explorer-s1" and sub.read_only is True


def test_v243_litert_gemma4_config_and_openai_serve_rejection() -> None:
    lt = _LiteRTAgentConfig(model_path="/models/gemma-4-it.litertlm", compaction=_CompactionConfig(token_threshold=40960))
    assert lt.model_path.endswith(".litertlm")
    assert lt.compaction.token_threshold == 40960
    with pytest.raises(ValueError):
        _LiteRTAgentConfig(model_path="relative/gemma4.litertlm")
    with pytest.raises(ValueError):
        _LiteRTAgentConfig(model_path="/models/gemma4.gguf")
    with pytest.raises(ValueError):
        _LocalOpenAIAgentConfig(model="gemma4", base_url="http://127.0.0.1:8000/litert-lm/v1")
    ok_oa = _LocalOpenAIAgentConfig(model="local-qwen", base_url="http://127.0.0.1:11434/v1")
    assert ok_oa.base_url.endswith("/v1")


def test_v243_local_connection_strategy_ws_json_protobuf_codec() -> None:
    cfg = _LocalAgentConfig(vertex=True, project="goldrater-web", model="gemini-neon")
    cs = _LocalConnectionStrategy(cfg)
    dec = cs.roundtrip_envelope(method="conversation/step", payload={"step_index": 1, "model": "gemini-helium"})
    assert dec["method"] == "conversation/step"
    assert dec["payload"]["step_index"] == 1


def test_v243_stop_decision_budget_cached_subtraction_and_response_schema() -> None:
    with pytest.raises(ValueError):
        _StopHookResult(_StopDecision.CONTINUE, "")
    ok_stop = _StopHookResult(_StopDecision.CONTINUE, "Escrow active; finish settlement")
    assert ok_stop.decision == _StopDecision.CONTINUE
    um = _UsageMetadata(prompt_token_count=1000, cached_content_token_count=700, candidates_token_count=150)
    assert um.net_uncached_input_tokens == 300
    bc = _BudgetConfig(max_input_tokens=500)
    assert bc.max_input_tokens == 500
    with pytest.raises(ValueError):
        _ToolRunner.validate_response_schema(
            {"score": float("nan")},
            {"type": "object", "required": ["score"], "properties": {"score": {"type": "number"}}},
        )
    _ToolRunner.validate_response_schema(
        {"score": 0.95},
        {"type": "object", "required": ["score"], "properties": {"score": {"type": "number"}}},
    )


def test_v243_nine_level_policy_fail_closed_on_predicate_exception() -> None:
    h = DreamlandAntigravityHarness(repo_root=REPO_ROOT)
    bad_pol = _POLICY.allow("dream", when=lambda _t, _a: (_ for _ in ()).throw(RuntimeError("boom")))
    res = h.evaluate_policies([bad_pol], "dream", {})
    assert res["decision"] == "deny"
    good_pol = _POLICY.allow("dream", when=lambda _t, a: a.get("read_only") is True)
    res_ok = h.evaluate_policies([good_pol], "dream", {"read_only": True})
    assert res_ok["decision"] == "allow"


def test_v243_ville_surprise_trigger_bridge_and_dreamstem_callback() -> None:
    bridge = VilleSurpriseTriggerBridge()
    rep = bridge.run_verification_trace()
    assert rep["ok"] is True
    assert rep["trigger_runner_ville_proactive_wake_verified"] is True
    assert rep["quiet_wakes"] == 0
    assert rep["post_shock_wakes"] >= 1
    assert rep["emitted_prompts_count"] >= 1

    gate = Order2TelescopingVilleGate()
    fired: list[float] = []
    for idx in range(10):
        gate.step_with_wake_callback(
            residual=0.05,
            u_c=0.5,
            timestamp_ns=(idx + 1) * 100_000_000,
            on_wake=lambda d: fired.append(float(d.get("log_wealth_bits", 0.0))),
        )
    assert len(fired) == 0


def test_v243_multisurface_plugin_rules_and_hidden_skill() -> None:
    for rel in (".agents/plugin.json", ".agents/plugins/dreamland/plugin.json"):
        doc = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
        assert doc["name"] == "dreamland" and doc["version"] == "24.3.0"
        assert "goldrater" not in json.dumps(doc).lower()
    rule_p = REPO_ROOT / ".agents/rules/dreamland-constitution.md"
    assert rule_p.is_file() and rule_p.stat().st_size <= 24_000
    rtxt = rule_p.read_text(encoding="utf-8")
    assert "CONJ-AUTO-116" in rtxt and "K0" in rtxt
    sk_wo = (REPO_ROOT / ".agents/skills/dreamland-work-order/SKILL.md").read_text(encoding="utf-8")
    sk_cb = (REPO_ROOT / ".agents/skills/dreamland-crucible-boost/SKILL.md").read_text(encoding="utf-8")
    sk_hid = (REPO_ROOT / ".agents/skills/dreamland-k0-internal-helper/SKILL.md").read_text(encoding="utf-8")
    assert "disable-slash-command: true" in sk_hid
    assert "disable-slash-command: true" not in sk_wo
    assert "disable-slash-command: true" not in sk_cb


def test_v243_dynamic_workflow_executable_and_contract() -> None:
    wf_p = REPO_ROOT / ".agents/workflows/dreamland_work_order_swarm.py"
    assert wf_p.is_file() and os.access(wf_p, os.X_OK)
    wtxt = wf_p.read_text(encoding="utf-8")
    assert ("beta.workflows" in wtxt or "parallel_fan_out" in wtxt) and "capsule-viewer" in wtxt


def test_v243_sep1865_capsule_viewer_600dp_foldable_and_generative_ui() -> None:
    rep = verify_mcp_apps_ui_resources(REPO_ROOT)
    assert rep["ok"] is True and rep["resource_count"] == 3 and rep["tool_ui_binding_count"] == 10
    listed = list_mcp_app_resources()
    assert {r["uri"] for r in listed} == {URI_OBSERVATORY_APP, URI_SUBAGENT_DAG_APP, URI_CAPSULE_VIEWER_APP}
    assert TOOL_UI_RESOURCE_MAP["dream_bicameral_crucible"] == URI_CAPSULE_VIEWER_APP
    for res in listed:
        assert res["mimeType"] == MCP_APP_MIME_TYPE
        assert res["_meta"]["ui"]["csp"] == MCP_APP_DENY_BY_DEFAULT_CSP
    cv = read_mcp_app_resource(URI_CAPSULE_VIEWER_APP, repo_root=REPO_ROOT)
    cv_html = cv["contents"][0]["text"]
    assert "@media (min-width: 600px)" in cv_html
    assert "DreamMcpAppHostBridge" in cv_html
    assert audit_mcp_app_html_security(cv_html)["ok"] is True
    assert audit_mcp_app_html_security(render_capsule_viewer_mcp_app_html())["ok"] is True

    gui = verify_generative_ui_widget_contract()
    assert gui["ok"] is True
    gui_html = render_generative_ui_capsule_widget_html()
    assert "CONJ-116: RESERVED" in gui_html
    assert audit_mcp_app_html_security(gui_html)["unsafe_dom_sink_hits"] == 0
    assert "themechange" in gui_html

    obs_txt = (REPO_ROOT / "web/dreamland_webgpu_observatory.html").read_text(encoding="utf-8")
    assert "@media (min-width: 600px)" in obs_txt
    assert 'data-panel-slot="22"' in obs_txt
    assert 'id="panel-antigravity-v243"' in obs_txt


def test_v243_tools_list_preserves_exact_10_tools_with_3_ui_bindings() -> None:
    tools = build_dream_tool_definitions()
    assert len(tools) == 10
    assert [t["name"] for t in tools] == list(DREAM_TOOL_NAMES)
    bound_uris = {t["_meta"]["ui"]["resourceUri"] for t in tools}
    assert bound_uris == {URI_OBSERVATORY_APP, URI_SUBAGENT_DAG_APP, URI_CAPSULE_VIEWER_APP}


def test_v243_cli_statusline_under_15ms_and_scrubbed_deeplink() -> None:
    sl_mod = _load_statusline_mod()
    t0 = time.perf_counter_ns()
    doc = sl_mod.emit_statusline_payload(repo_root=REPO_ROOT)
    dt_ms = (time.perf_counter_ns() - t0) / 1e6
    assert doc["ok"] is True
    assert doc["network_calls"] == 0
    assert float(doc["l4_spend_usd"]) == 0.0
    assert doc["conj_auto_116_status"] == "RESERVED_UNMINTED"
    assert dt_ms < 15.0, f"Statusline took {dt_ms:.3f}ms (>= 15.0ms)"
    fake_secret = "sk-" + "A9z8Y7x6W5v4U3t2S1r0Q9p8"
    dl = sl_mod.build_scrubbed_antigravity_deeplink(f"Audit {fake_secret} now")
    assert dl.startswith("antigravity://open?prompt=")
    assert fake_secret not in dl
    assert "REDACTED" in urllib.parse.unquote(dl)


def test_v243_tenth_s1_leaf_bisimulation_and_zero_k0_mutations() -> None:
    assert len(S1_SOLVER_LEAF_REGISTRY) == 10
    assert any(
        entry.get("leaf_id") == "vectorized_kv_prefix_scar_compact_select"
        for entry in S1_SOLVER_LEAF_REGISTRY
    )
    rng = np.random.default_rng(243)
    d, n_blk = 32, 16
    q_all, _ = np.linalg.qr(rng.standard_normal((d, 8)))
    u_c, q_s = q_all[:, :4], q_all[:, 4:]
    embs = rng.standard_normal((n_blk, d))
    costs = rng.integers(10, 80, size=n_blk).astype(np.float64)
    priors = rng.uniform(0.1, 2.0, size=n_blk)
    s_proj, s_scores, s_sel = scalar_kv_prefix_scar_compact_select(embs, costs, priors, u_c, q_s, token_budget=256)
    v_proj, v_scores, v_sel = vectorized_kv_prefix_scar_compact_select(embs, costs, priors, u_c, q_s, token_budget=256)
    assert np.allclose(s_proj, v_proj, atol=1e-12, rtol=1e-12)
    assert np.allclose(s_scores, v_scores, atol=1e-12, rtol=1e-12)
    assert np.array_equal(s_sel, v_sel)

    upg = AutopoieticKernelUpgrader(repo_root=REPO_ROOT)
    s1 = upg.certify_all_ten_s1_leaves()
    assert s1["ok"] is True
    assert s1["s1_autopoietic_leaves_certified_count"] == 10
    assert s1["s1_all_capsules_blake3_nonempty_verified"] is True
    assert s1["k0_constitutional_mutations_count"] == 0
    bug = upg.verify_bisimulation_kv_prefix_scar_compact_leaf(inject_bug=True)
    assert bug["ok"] is False and bug["bug_caught"] is True


def test_v243_conj150_151_zero_sorry_humility_and_150th_milestone() -> None:
    lk = Lean4ConstructiveKernel(use_external_lean=False)
    p150 = lk.prove_conj150_litert_shared_kv_prefix_multiturn_attention_savings_sos()
    p151 = lk.prove_conj151_orchestrator_planner_helium_compaction_quadratic_budget_sos()
    assert p150["ok"] is True and p150["sorry_axioms_admitted"] == 0
    assert p151["ok"] is True and p151["sorry_axioms_admitted"] == 0

    prom = promote_antigravity_v243_theorems()
    assert prom["ok"] is True
    assert "CONJ-AUTO-150" in prom["promoted_theorem_ids"]
    assert "CONJ-AUTO-151" in prom["promoted_theorem_ids"]
    assert prom["conj_auto_116_reserved_unminted"] is True
    assert prom["false_pin04_novelty_claims"] == 0
    assert prom["sorry_axioms_admitted"] == 0

    hum = audit_antigravity_v243_theorems()
    assert hum["ok"] is True and hum["false_pin04_novelty_claims"] == 0 and hum["novelty_claims_properly_blocked"] is True


def test_v243_oci_iroh_blake3_capsules_and_spoof_blocking() -> None:
    caps = bundle_and_verify_antigravity_v243_capsules()
    assert caps["ok"] is True
    assert caps["oci_iroh_blake3_v243_capsules_verified"] is True
    assert caps["capsules_verified_count"] == 4
    assert caps["adversarial_blocked_count"] == 2
    assert caps["flag_bleed_spoof_blocked"] is True
    assert caps["score_err_spoof_blocked"] is True


def test_v243_z3_12_traps_and_10_mutants_killed() -> None:
    z3_rep = Z3AntigravitySdkV243SaboteurGate().run_all_traps()
    assert z3_rep["ok"] is True
    assert z3_rep["antigravity_v243_z3_traps_caught"] == 12
    assert z3_rep["traps_total"] == 12
    assert z3_rep["z3_python_parity_100pct"] is True

    mut = run_antigravity_v243_mutant_kill_audit(repo_root=REPO_ROOT)
    assert mut["ok"] is True
    assert mut["mutants_killed"] == 10
    assert mut["mutants_total"] == 10
    assert mut["antigravity_v243_mutant_kill_ratio"] == 1.0


def test_v243_code_wizard_interop_hint_and_agent_card_version() -> None:
    reg = CodebaseStandardsRegistry().audit_registry()
    assert reg["ok"] is True and reg["codebases_cataloged_count"] == 13
    card = build_a2a_agent_card("https://dream-mcp-cortex.local")
    assert card["version"] == "24.3.0"


def test_v243_dream_bus_and_at_dream_routing_zero_overlay_mutation() -> None:
    mem = DreamScopedStore(InMemoryGcsStore())
    bus = DreamWorkOrderBus(mem)
    b_res = bus.dispatch("ANTIGRAVITY_V243_AUDIT", repo_root=str(REPO_ROOT))
    assert b_res["ok"] is True and b_res["action"] == "ANTIGRAVITY_V243_AUDIT"
    assert b_res["overlay_mutated"] is False and b_res["l4_spend_usd"] == 0.0

    eng = AtDreamSovereignEngine(store=mem, repo_root=str(REPO_ROOT))
    e_res = eng.dream("NOCTURNAL_ODYSSEY", action="ANTIGRAVITY_V243_AUDIT")
    assert e_res["ok"] is True and e_res["overlay_mutated"] is False
    assert e_res["total_theorems_indexed"] == 150
    assert e_res["s1_autopoietic_leaves_certified_count"] == 10
    assert mem.get_generation("dreamland/live_overlay/overlay_state.json") == 0


def test_v243_health_console_sse_and_mcp_resources_list(v243_client_bundle) -> None:
    client, _mem, app = v243_client_bundle
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["version"] == "24.3.0"
    assert hd["tool_count"] == 10
    assert hd["antigravity_v243_ready"] is True
    assert float(hd["antigravity_v243_telemetry"]["l4_spend_usd"]) == 0.0

    con = client.get("/console")
    assert con.status_code == 200
    assert 'id="antigravity-v243-badge"' in con.text
    assert "10/10 S1" in con.text and "150 THEOREMS" in con.text

    sse = client.get("/console/events?once=true")
    assert sse.status_code == 200
    assert "event: antigravity_v243_telemetry" in sse.text

    tok = _mint_dream_bearer(app)
    hdrs = {"Authorization": f"Bearer {tok}", "MCP-Protocol-Version": "2026-07-28"}
    rl = client.post("/mcp", headers=hdrs, json={"jsonrpc": "2.0", "id": 1, "method": "resources/list"})
    assert rl.status_code == 200
    uris = {r["uri"] for r in rl.json()["result"]["resources"]}
    assert uris == {URI_OBSERVATORY_APP, URI_SUBAGENT_DAG_APP, URI_CAPSULE_VIEWER_APP}
    rr = client.post(
        "/mcp",
        headers=hdrs,
        json={"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": URI_CAPSULE_VIEWER_APP}},
    )
    assert rr.status_code == 200
    assert rr.json()["result"]["contents"][0]["mimeType"] == MCP_APP_MIME_TYPE


def test_v243_cli_antigravity_v243_actions(capsys: pytest.CaptureFixture[str]) -> None:
    for act in ("audit", "z3-gate", "mutant-kill", "ville-trigger"):
        rc = dream_cli_main(["antigravity-v243", "--action", act, "--json"])
        assert rc == 0, f"action={act} failed"
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True and out["action"] == act


def test_v243_sync_cockpit_drive_feed_targets_and_zero_corporate_tokens() -> None:
    sp = REPO_ROOT / "scripts/sync_cockpit_drive_feed.py"
    stxt = sp.read_text(encoding="utf-8")
    assert "goldrater" not in stxt.lower()
    spec = importlib.util.spec_from_file_location("_sync_feed_v243", sp)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    titles = [t for t, _ in mod.NOTEBOOK_SYNC_TARGETS]
    assert "NOTEBOOK_DELTA_V180_TO_V243_ANTIGRAVITY_SDK_LITERT_PLUGIN.md" in titles
    assert "NOTEBOOK_V9_TO_V243_OMNIBUS.md" in titles


# ==============================================================================
# Deep Tier (-m deep, 8 tests)
# ==============================================================================


@pytest.mark.deep
def test_v243_audit_uncached_full_stack() -> None:
    aud = run_antigravity_v243_audit(REPO_ROOT, force_uncached=True)
    assert aud["ok"] is True
    assert aud["schema"] == ANTIGRAVITY_V243_AUDIT_SCHEMA
    assert aud["total_theorems_indexed"] == 150
    assert aud["conj_auto_150_certified"] is True
    assert aud["conj_auto_151_certified"] is True
    assert aud["conj_auto_116_reserved_unminted"] is True
    assert aud["sorry_axioms_admitted"] == 0
    assert aud["false_pin04_novelty_claims"] == 0
    assert aud["s1_autopoietic_leaves_certified_count"] == 10
    assert aud["s1_all_capsules_blake3_nonempty_verified"] is True
    assert aud["k0_constitutional_mutations_count"] == 0
    assert aud["antigravity_v243_z3_traps_caught"] == 12
    assert aud["antigravity_v243_mutant_kill_ratio"] == 1.0
    assert float(aud["l4_spend_usd"]) == 0.0
    assert float(aud["active_escrow_reserved_usd"]) == 0.0


@pytest.mark.deep
def test_v243_isolated_epoch_35_predicates_and_notebook_delta(tmp_path: Path) -> None:
    jdir = tmp_path / "journals"
    sdir = tmp_path / "sidecars"
    shutil.copytree(REPO_ROOT / "docs/dreamland/journals", jdir)
    shutil.copytree(REPO_ROOT / "docs/dreamland/sidecars", sdir)
    delta_p = tmp_path / "NOTEBOOK_DELTA_V180_TO_V243_ANTIGRAVITY_SDK_LITERT_PLUGIN.md"
    omnibus_p = tmp_path / "NOTEBOOK_V9_TO_V243_OMNIBUS.md"
    rep = FreeRunningAutonomyHarness.run_antigravity_v243_epoch(
        journals_dir=jdir,
        sidecars_dir=sdir,
        capsule_path=sdir / "latest_capsule.json",
        brief_path=tmp_path / "BRIEF.md",
        scorecard_path=tmp_path / "AUTONOMY_SCORECARD.md",
        delta_v180_v243_path=delta_p,
        omnibus_v243_path=omnibus_p,
        live_overlay_path=sdir / "live_overlay_state.json",
        repo_root=REPO_ROOT,
        store=DreamScopedStore(InMemoryGcsStore()),
        defer_store_writes=True,
        write_docs=False,
        wo_id=WO_ID_V243,
        simd_pytest_telemetry={"passed": 1025, "failed": 0, "full_suite_duration_s": 13.5},
        deep_tier_pytest_passed=322,
        deep_tier_duration_s=88.0,
        workstation_git_sha_and_null_active_wo_verified=True,
        cockpit_drive_post_seal_commit_and_revision_verified=True,
        cloud_run_deployed_v243=True,
        cloud_run_revision="dream-mcp-cortex-00058-sim",
    )
    assert rep["ok"] is True
    tel = rep["antigravity_v243_telemetry"]
    assert tel["total_theorems_indexed"] == 150
    assert tel["conj_auto_116_reserved_unminted"] is True
    assert tel["s1_autopoietic_leaves_certified_count"] == 10
    assert tel["k0_constitutional_mutations_count"] == 0
    assert tel["l4_spend_usd"] == 0.0
    assert tel["active_escrow_reserved_usd"] == 0.0
    pred = rep["acceptance_predicate_report"]
    assert pred["passed"] is True, pred
    assert pred["checked_count"] == 35
    assert pred["failures"] == []
    assert delta_p.stat().st_size >= 32_768
    assert omnibus_p.stat().st_size >= delta_p.stat().st_size
    assert "CONJ-AUTO-150" in delta_p.read_text(encoding="utf-8")
    assert "LiteRT" in omnibus_p.read_text(encoding="utf-8")
    assert render_notebook_delta_v180_to_v243_markdown(jdir, REPO_ROOT)["ok"] is True
    assert render_notebook_v9_to_v243_omnibus_markdown(jdir, REPO_ROOT)["ok"] is True


@pytest.mark.deep
def test_v243_server_smoke_subprocess() -> None:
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
    assert "SMOKE_OK Dream 2025-11-25 10 version=24.3.0" in proc.stdout
    assert "a243_traps=12" in proc.stdout


@pytest.mark.deep
def test_v243_statusline_subprocess_latency_and_json() -> None:
    t0 = time.perf_counter_ns()
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/agy_dreamland_statusline.py"), "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    wall_ms = (time.perf_counter_ns() - t0) / 1e6
    assert proc.returncode == 0, proc.stderr
    doc = json.loads(proc.stdout)
    assert doc["ok"] is True and doc["network_calls"] == 0 and float(doc["elapsed_ms"]) < 15.0
    assert wall_ms < 1000.0


@pytest.mark.deep
def test_v243_dynamic_workflow_dry_run_browser_check_subprocess() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / ".agents/workflows/dreamland_work_order_swarm.py"),
            "--wo-id",
            WO_ID_V243,
            "--dry-run",
            "--browser-check",
            "--json",
        ],
        cwd=str(REPO_ROOT),
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    doc = json.loads(proc.stdout)
    assert doc["ok"] is True


@pytest.mark.deep
def test_v243_kv_prefix_scar_compact_multiseed_bisimulation() -> None:
    for seed in (101, 202, 303, 404, 505):
        rng = np.random.default_rng(seed)
        d, n_blk = 64, 24
        q_all, _ = np.linalg.qr(rng.standard_normal((d, 10)))
        u_c, q_s = q_all[:, :6], q_all[:, 6:]
        embs = rng.standard_normal((n_blk, d))
        costs = rng.integers(16, 128, size=n_blk).astype(np.float64)
        priors = rng.uniform(0.1, 2.0, size=n_blk)
        sp, ss, sk = scalar_kv_prefix_scar_compact_select(embs, costs, priors, u_c, q_s, token_budget=512)
        vp, vs, vk = vectorized_kv_prefix_scar_compact_select(embs, costs, priors, u_c, q_s, token_budget=512)
        assert np.allclose(sp, vp, atol=1e-12, rtol=1e-12)
        assert np.allclose(ss, vs, atol=1e-12, rtol=1e-12)
        assert np.array_equal(sk, vk)


@pytest.mark.deep
def test_v243_z3_gate_rejects_every_single_trap_individually() -> None:
    rep = Z3AntigravitySdkV243SaboteurGate().run_all_traps()
    assert rep["ok"] is True and len(rep["traps"]) == 12
    for row in rep["traps"]:
        assert row["caught"] is True and row["z3_python_parity_ok"] is True


@pytest.mark.deep
def test_v243_capsules_and_zero_l4_spend_invariants() -> None:
    caps = bundle_and_verify_antigravity_v243_capsules()
    assert caps["ok"] is True and len(caps["capsules"]) == 4
    for c in caps["capsules"]:
        assert len(str(c.get("manifest_iroh_blake3_256", ""))) == 64 and c.get("ok") is True
    assert float(DreamlandAntigravityHarness(repo_root=REPO_ROOT).verify_3layer_and_presets()["estimated_spend_usd"]) == 0.0

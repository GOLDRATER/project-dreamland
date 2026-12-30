"""Standalone spin-out, zero-coupling AST firewall, vendored dream_mcp & constitution tests (v9.0)."""

from __future__ import annotations

import ast
import importlib
import json
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from dream_mcp import (
    DEFAULT_STATE_BUCKET,
    DREAM_RESOURCE_NAME,
    DREAM_SERVER_NAME,
    DREAM_SERVICE_NAME,
    DREAM_SUPPORTED_SCOPES,
    MAX_WORK_ORDER_BYTES,
    VERSION,
)
from dream_mcp.auth import AuthSettings, OAuthError, OAuthManager, compute_pkce_s256, validate_redirect_uri
from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps, strict_json_loads
from dream_mcp.scrubber import ScrubberRejectionError, scrub_payload, scrub_text
from dream_mcp.server import DREAM_TOOL_NAMES, create_dream_app
from dream_mcp.store import DreamScopedStore, InMemoryGcsStore, PayloadTooLargeError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_FORBIDDEN_CORP_RE = re.compile(
    r"(?i)\b(?:gold\s+rater|tdiu|174a|form\s*8832|form\s*2553|s-?corp|38\s*cfr|sbir|sttr|nidilrr|nsf\s*26)\b"
)


_CORP_HINTS = ("gold ", "gold\t", "gold\n", "tdiu", "174a", "8832", "2553", "s-corp", "scorp", "cfr", "sbir", "sttr", "nidilrr", "nsf")


def test_zero_gra_coupling() -> None:
    """Enforce ZERO gra_ops_mcp imports across all src/ and tests/ and zero corporate tokens in src/."""
    offenders: list[str] = []
    corp_hits: list[str] = []
    for sub in ("src/dreamland", "src/dream_mcp", "tests"):
        for path in sorted((REPO_ROOT / sub).rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if "gra_ops_mcp" in text:
                tree = ast.parse(text, filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            if alias.name == "gra_ops_mcp" or alias.name.startswith("gra_ops_mcp."):
                                offenders.append(f"{path}:{node.lineno}: import {alias.name}")
                    elif isinstance(node, ast.ImportFrom):
                        mod = node.module or ""
                        if mod == "gra_ops_mcp" or mod.startswith("gra_ops_mcp."):
                            offenders.append(f"{path}:{node.lineno}: from {mod} import ...")
            if sub in ("src/dreamland", "src/dream_mcp"):
                low = text.lower()
                if any(h in low for h in _CORP_HINTS):
                    for m in _FORBIDDEN_CORP_RE.finditer(text):
                        corp_hits.append(f"{path.name}: {m.group(0)!r}")
    assert not offenders, f"Forbidden gra_ops_mcp imports found: {offenders}"
    assert not corp_hits, f"Forbidden corporate/grant/tax tokens found in src/: {corp_hits}"

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("gra_ops_mcp")


def test_standalone_gemini_md_constitution_line_bounds() -> None:
    gpath = REPO_ROOT / "GEMINI.md"
    assert gpath.is_file()
    lines = gpath.read_text(encoding="utf-8").splitlines()
    assert 180 <= len(lines) <= 300, f"GEMINI.md has {len(lines)} lines (expected 180..300)"
    text = "\n".join(lines)
    assert "d_in=512" in text and "d_core=32" in text and "dream_work_order_bus" in text


def test_standalone_pyproject_and_dockerfile_spec() -> None:
    pp = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "project-dreamland"' in pp
    assert 'version = "19.3.0"' in pp
    assert "deep:" in pp
    assert VERSION == "19.3.0"

    df = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "USER dreamuser" in df
    assert "python3 -m dream_mcp.server --smoke" in df
    assert "len(DREAM_TOOL_NAMES) == 10" in df


def test_egg_info_artifacts_ignored_by_public_release_audit_v1841(tmp_path: pathlib.Path) -> None:
    from dreamland.embodied_io import audit_public_github_release_readiness

    (tmp_path / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Project Dreamland\n", encoding="utf-8")
    (tmp_path / "src" / "dreamland").mkdir(parents=True)
    (tmp_path / "src" / "dreamland" / "ok.py").write_text("VALUE = 1\n", encoding="utf-8")
    egg_dir = tmp_path / "src" / "project_dreamland.egg-info"
    egg_dir.mkdir(parents=True)
    fake_email = "someone" + "@" + "private-example.org"
    (egg_dir / "PKG-INFO").write_text(f"Name: project-dreamland\nAuthor-Email: {fake_email}\n", encoding="utf-8")
    cache_dir = tmp_path / ".pytest_cache"
    cache_dir.mkdir(parents=True)
    (cache_dir / "README.md").write_text("cache\n", encoding="utf-8")

    rep = audit_public_github_release_readiness(tmp_path)
    assert rep["ok"] is True, rep
    assert rep["violations"] == []
    assert rep["tracked_files_scanned"] == 3

    (tmp_path / "src" / "dreamland" / "leak.py").write_text(f"LEAK = {fake_email!r}\n", encoding="utf-8")
    rep_neg = audit_public_github_release_readiness(tmp_path)
    assert rep_neg["ok"] is False
    assert any(v["category"] == "PERSONAL_EMAIL" for v in rep_neg["violations"]), rep_neg


def test_provenance_spinout_manifest_integrity() -> None:
    mpath = REPO_ROOT / "docs" / "dreamland" / "PROVENANCE_SPINOUT_MANIFEST.json"
    assert mpath.is_file()
    data = json.loads(mpath.read_text(encoding="utf-8"))
    assert data["parent_gra_v81_commit_sha"] == "5cc945ac1160bac5f8e1221f4c50c00c0ea6a980"
    assert data["parent_merkle_head_sha256"] == "40790d840917c53a05077a21ae7385b0a5fd5ae4defa3963221fcc5f0b19e92a"
    assert data["parent_total_entries"] == 458
    assert data["inherited_file_count"] >= 70
    assert len(data["inherited_file_sha256_map"]) == data["inherited_file_count"]


def test_standalone_workflow_file_present_and_clean() -> None:
    wf = (REPO_ROOT / ".agent" / "workflows" / "work-order.md").read_text(encoding="utf-8")
    assert "WO-DRM-" in wf
    assert "dream_work_order_bus" in wf
    assert "pytest -m \"not deep\"" in wf or "pytest -m 'not deep'" in wf


def test_dream_package_constants_and_sorted_9_tools() -> None:
    assert DREAM_SERVER_NAME == DREAM_RESOURCE_NAME == "Dream"
    assert DREAM_SERVICE_NAME == "dream-mcp-cortex"
    assert DEFAULT_STATE_BUCKET == "goldrater-aurora-artifacts"
    assert MAX_WORK_ORDER_BYTES == 262_144
    assert DREAM_SUPPORTED_SCOPES == ("mcp:tools", "dream:cortex")
    assert len(DREAM_TOOL_NAMES) == 10
    assert DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES)
    assert "dream_open_collider" in DREAM_TOOL_NAMES
    assert DREAM_TOOL_NAMES[-1] == "dream_work_order_bus"


def test_vendored_json_strict_rejects_nan_and_inf() -> None:
    assert strict_json_loads(strict_json_dumps({"a": 1, "b": [2.5, True, None]})) == {
        "a": 1,
        "b": [2.5, True, None],
    }
    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            assert_no_nan_or_inf({"x": bad})
        with pytest.raises(ValueError):
            strict_json_dumps({"x": bad})
    with pytest.raises(ValueError):
        strict_json_loads('{"x": NaN}')


@pytest.mark.parametrize(
    "bad_text",
    [
        "sk_live_0123456789abcdef",
        "AIza" + "A" * 35,
        "ghp_" + "a" * 36,
        "Authorization: Bearer abcdefghij1234567890",
        "https://discord.com/api/webhooks/123/abc",
        "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/view",
    ],
)
def test_vendored_scrubber_rejects_secrets_and_webhooks(bad_text: str) -> None:
    with pytest.raises(ScrubberRejectionError):
        scrub_text(bad_text, "test")
    with pytest.raises(ScrubberRejectionError):
        scrub_payload({"nested": [bad_text]})


def test_dream_scoped_store_zero_delete_and_prefix_isolation() -> None:
    backing = InMemoryGcsStore()
    scoped = DreamScopedStore(backing)
    assert not hasattr(scoped, "delete_json")
    assert not hasattr(scoped, "delete_blob")
    assert not hasattr(backing, "delete_json")

    gen, _ = scoped.write_json("dreamland/test/item.json", {"ok": True})
    assert gen == 1
    assert scoped.read_json("dreamland/test/item.json") == ({"ok": True}, 1)
    assert scoped.list_json_blobs("dreamland/test/") == ["dreamland/test/item.json"]
    # Allowed read-only JTI revocation path
    backing.write_json("mcp_auth/revoked_jtis.json", {"revoked_jtis": []})
    assert scoped.read_json("mcp_auth/revoked_jtis.json")[0] == {"revoked_jtis": []}

    with pytest.raises(PermissionError):
        scoped.write_json("work_orders/WO-1.json", {"bad": True})
    with pytest.raises(PermissionError):
        scoped.write_json("mcp_auth/revoked_jtis.json", {"revoked_jtis": ["x"]})
    with pytest.raises(PermissionError):
        scoped.read_json("gra_state/capture_pipeline.json")
    with pytest.raises(PermissionError):
        scoped.list_json_blobs("work_orders/")
    with pytest.raises(PayloadTooLargeError):
        scoped.write_json("dreamland/test/big.json", {"pad": "x" * 100}, max_bytes=32)


def test_vendored_oauth_pkce_s256_and_audience_isolation() -> None:
    store = InMemoryGcsStore()
    settings = AuthSettings(master_key="m" * 32, owner_passcode="pw-secret-90")
    dream_mgr = OAuthManager(store, settings)
    peer_mgr = OAuthManager(store, settings, resource_name="ExternalPeer")

    assert validate_redirect_uri("https://oauth.googleusercontent.com/cb") == "https://oauth.googleusercontent.com/cb"
    with pytest.raises(OAuthError):
        validate_redirect_uri("https://evil.example.com/cb")

    verifier = "v" * 64
    challenge = compute_pkce_s256(verifier)
    reg = dream_mgr.register_client({"redirect_uris": ["http://127.0.0.1:8080/cb"]})
    loc = dream_mgr.issue_authorization_code(
        passcode="pw-secret-90",
        client_id=reg["client_id"],
        redirect_uri="http://127.0.0.1:8080/cb",
        response_type="code",
        code_challenge=challenge,
        code_challenge_method="S256",
        scope="mcp:tools dream:cortex",
        resource="https://dream.local/mcp",
        state="st1",
        issuer="https://dream.local",
    )
    code = loc.split("code=")[1].split("&")[0]
    tok = dream_mgr.exchange_token(
        {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": reg["client_id"],
            "redirect_uri": "http://127.0.0.1:8080/cb",
            "code_verifier": verifier,
        }
    )
    claims = dream_mgr.verify_bearer_token(f"Bearer {tok['access_token']}")
    assert claims["aud"] == "Dream"
    with pytest.raises(OAuthError):
        peer_mgr.verify_bearer_token(f"Bearer {tok['access_token']}")

    # Non-rotated refresh token returns same refresh_token
    ref = dream_mgr.exchange_token(
        {"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": reg["client_id"]}
    )
    assert ref["refresh_token"] == tok["refresh_token"]


def test_dream_http_health_and_rfc9728_report_9_tools() -> None:
    app = create_dream_app(
        store=DreamScopedStore(InMemoryGcsStore()),
        auth_settings=AuthSettings(master_key="k" * 32, owner_passcode="p"),
    )
    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["tool_count"] == 10
    pr = client.get("/.well-known/oauth-protected-resource/mcp")
    assert pr.status_code == 200 and pr.json()["resource_name"] == "Dream"
    assert client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 401

"""Stateless HMAC-SHA256 OAuth 2.1 + PKCE (S256) + RFC 7591 + RFC 9728 + RFC 8414 for Dream MCP."""

from __future__ import annotations

import base64
import hashlib
import hmac
import html
import os
import re
import secrets
import threading
import time
import urllib.parse
from dataclasses import dataclass
from typing import Any, Callable

from dream_mcp import DEFAULT_STATE_BUCKET, DREAM_RESOURCE_NAME, DREAM_SUPPORTED_SCOPES
from dream_mcp.json_strict import strict_json_dumps, strict_json_loads
from dream_mcp.store import REVOKED_JTIS_BLOB, StateStore

ACCESS_TOKEN_TTL_SECONDS = 3600
AUTH_CODE_TTL_SECONDS = 300
REFRESH_TOKEN_TTL_SECONDS = 365 * 86400  # non-rotated 365-day refresh token
MIN_MASTER_KEY_LENGTH = 16

_PKCE_CHALLENGE_RE = re.compile(r"^[A-Za-z0-9_-]{43,128}$")
_PKCE_VERIFIER_RE = re.compile(r"^[A-Za-z0-9._~-]{43,128}$")
_CONTROL_OR_SPACE_RE = re.compile(r"[\s\x00-\x1f\x7f]")


class OAuthError(Exception):
    """Structured OAuth 2.1 / RFC 7591 error."""

    def __init__(self, error: str, description: str, status_code: int = 400) -> None:
        self.error = error
        self.description = description
        self.status_code = status_code
        super().__init__(f"{error}: {description}")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode((segment + padding).encode("ascii"))


def validate_redirect_uri(uri: str) -> str:
    """Strictly allowlist Google Connected Apps and loopback redirect URIs."""
    if not isinstance(uri, str) or not uri:
        raise OAuthError("invalid_redirect_uri", "redirect_uri must be a non-empty string")
    if _CONTROL_OR_SPACE_RE.search(uri):
        raise OAuthError("invalid_redirect_uri", "redirect_uri contains whitespace or control chars")

    parsed = urllib.parse.urlsplit(uri)
    if parsed.fragment:
        raise OAuthError("invalid_redirect_uri", "redirect_uri must not contain a URL fragment")
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        raise OAuthError("invalid_redirect_uri", "redirect_uri must not contain userinfo")

    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise OAuthError("invalid_redirect_uri", "redirect_uri must include a hostname")

    if host in {"localhost", "127.0.0.1"}:
        if scheme not in {"http", "https"}:
            raise OAuthError("invalid_redirect_uri", "loopback redirect_uri must use http or https")
        return uri

    is_google_sub = host.endswith(".google.com") and len(host) > len(".google.com")
    is_googleusercontent_sub = host.endswith(".googleusercontent.com") and len(host) > len(
        ".googleusercontent.com"
    )
    if (is_google_sub or is_googleusercontent_sub) and scheme == "https":
        return uri

    raise OAuthError(
        "invalid_redirect_uri",
        "redirect_uri host must match *.googleusercontent.com, *.google.com (https), localhost, or 127.0.0.1",
    )


def compute_pkce_s256(code_verifier: str) -> str:
    """Compute RFC 7636 S256 code_challenge from a code_verifier."""
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return _b64url_encode(digest)


def _sign_token(claims: dict[str, Any], master_key: str) -> str:
    header_b64 = _b64url_encode(strict_json_dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload_b64 = _b64url_encode(strict_json_dumps(claims).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(master_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def _verify_token(
    token: str,
    master_key: str,
    expected_typ: str,
    *,
    now: int | None = None,
    require_exp: bool = True,
) -> dict[str, Any]:
    if not token or not isinstance(token, str):
        raise OAuthError("invalid_token", "Missing or malformed token", status_code=401)
    parts = token.split(".")
    if len(parts) != 3:
        raise OAuthError("invalid_token", "Token must be a 3-segment compact JWT", status_code=401)
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = _b64url_encode(
        hmac.new(master_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise OAuthError("invalid_token", "Token signature verification failed", status_code=401)

    try:
        header = strict_json_loads(_b64url_decode(header_b64))
        claims = strict_json_loads(_b64url_decode(payload_b64))
    except Exception as exc:
        raise OAuthError("invalid_token", "Token payload decode failed", status_code=401) from exc

    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise OAuthError("invalid_token", "Unsupported token algorithm", status_code=401)
    if not isinstance(claims, dict):
        raise OAuthError("invalid_token", "Token claims must be an object", status_code=401)
    if claims.get("typ") != expected_typ:
        raise OAuthError("invalid_token", f"Expected token typ '{expected_typ}'", status_code=401)

    current = int(time.time()) if now is None else now
    exp = claims.get("exp")
    if require_exp:
        if not isinstance(exp, int) or current > exp:
            raise OAuthError("invalid_token", "Token expired", status_code=401)
    elif exp is not None and (not isinstance(exp, int) or current > exp):
        raise OAuthError("invalid_token", "Token expired", status_code=401)

    return claims


@dataclass
class AuthSettings:
    master_key: str | None
    owner_passcode: str | None
    state_bucket: str = DEFAULT_STATE_BUCKET

    @classmethod
    def from_env(cls) -> AuthSettings:
        return cls(
            master_key=os.environ.get("DREAM_MCP_MASTER_KEY") or os.environ.get("GRA_MCP_MASTER_KEY") or None,
            owner_passcode=(
                os.environ.get("DREAM_MCP_OWNER_PASSCODE")
                or os.environ.get("GRA_MCP_OWNER_PASSCODE")
                or None
            ),
            state_bucket=(
                os.environ.get("DREAMLAND_GCS_BUCKET")
                or os.environ.get("GRA_STATE_BUCKET")
                or DEFAULT_STATE_BUCKET
            ),
        )


def render_consent_page(
    *,
    client_name: str,
    client_id: str,
    redirect_uri: str,
    response_type: str,
    code_challenge: str,
    code_challenge_method: str,
    scope: str,
    state: str,
    resource: str,
    resource_name: str = DREAM_RESOURCE_NAME,
    error_message: str | None = None,
) -> str:
    """Render a self-contained Obsidian Navy (#0B132B) & Metallic Gold (#D4AF37) consent page."""
    esc = lambda v: html.escape(v, quote=True)  # noqa: E731
    err_html = ""
    if error_message:
        err_html = f'<div class="error" role="alert">{esc(error_message)}</div>'

    parsed_host = urllib.parse.urlsplit(redirect_uri).hostname or redirect_uri
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(resource_name)} Authorization — Owner Passcode</title>
  <style>
    :root {{
      --navy: #0B132B;
      --navy-elevated: #111D3A;
      --navy-input: #080F22;
      --gold: #D4AF37;
      --gold-soft: #E6C766;
      --text-primary: #F4F6FA;
      --text-muted: #A9B4CC;
      --error-bg: #3A1620;
      --error-border: #D9536F;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      min-height: 100%;
      background: var(--navy);
      color: var(--text-primary);
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    body {{
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }}
    .card {{
      width: 100%;
      max-width: 440px;
      background: var(--navy-elevated);
      border: 1.5px solid var(--gold);
      border-radius: 14px;
      padding: 32px 28px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
    }}
    .crest {{
      display: inline-block;
      padding: 4px 10px;
      border: 1px solid var(--gold);
      border-radius: 999px;
      color: var(--gold);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      margin-bottom: 14px;
    }}
    h1 {{
      margin: 0 0 8px 0;
      font-size: 22px;
      color: var(--gold);
      letter-spacing: 0.02em;
    }}
    p.subtitle {{
      margin: 0 0 20px 0;
      color: var(--text-muted);
      font-size: 14px;
      line-height: 1.5;
    }}
    .meta {{
      background: var(--navy-input);
      border: 1px solid rgba(212, 175, 55, 0.35);
      border-radius: 8px;
      padding: 12px 14px;
      margin-bottom: 20px;
      font-size: 13px;
    }}
    .meta-row {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 4px 0;
    }}
    .meta-label {{ color: var(--text-muted); }}
    .meta-value {{ color: var(--text-primary); font-weight: 600; word-break: break-all; text-align: right; }}
    .error {{
      background: var(--error-bg);
      border: 1px solid var(--error-border);
      color: #FFD9E0;
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 13px;
      margin-bottom: 16px;
    }}
    label {{
      display: block;
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--gold-soft);
      margin-bottom: 8px;
    }}
    input[type="password"] {{
      width: 100%;
      padding: 12px 14px;
      border-radius: 8px;
      border: 1px solid rgba(212, 175, 55, 0.55);
      background: var(--navy-input);
      color: var(--text-primary);
      font-size: 15px;
      outline: none;
      margin-bottom: 18px;
    }}
    input[type="password"]:focus {{
      border-color: var(--gold);
      box-shadow: 0 0 0 3px rgba(212, 175, 55, 0.22);
    }}
    button {{
      width: 100%;
      padding: 12px 16px;
      border-radius: 8px;
      border: 1px solid var(--gold);
      background: var(--gold);
      color: var(--navy);
      font-size: 14px;
      font-weight: 700;
      letter-spacing: 0.04em;
      cursor: pointer;
    }}
    button:hover {{
      background: var(--gold-soft);
    }}
    .foot {{
      margin-top: 18px;
      text-align: center;
      font-size: 11px;
      color: var(--text-muted);
    }}
  </style>
</head>
<body>
  <main class="card">
    <div class="crest">Project Dreamland</div>
    <h1>Authorize {esc(resource_name)} MCP Access</h1>
    <p class="subtitle">Enter the Owner Passcode to grant cognitive cortex access via OAuth 2.1 + PKCE (S256).</p>
    {err_html}
    <section class="meta" aria-label="Authorization details">
      <div class="meta-row"><span class="meta-label">Resource</span><span class="meta-value">{esc(resource_name)}</span></div>
      <div class="meta-row"><span class="meta-label">Client</span><span class="meta-value">{esc(client_name)}</span></div>
      <div class="meta-row"><span class="meta-label">Callback Host</span><span class="meta-value">{esc(parsed_host)}</span></div>
      <div class="meta-row"><span class="meta-label">Scopes</span><span class="meta-value">{esc(scope)}</span></div>
    </section>
    <form method="post" action="/oauth/authorize" autocomplete="off">
      <input type="hidden" name="client_id" value="{esc(client_id)}" />
      <input type="hidden" name="redirect_uri" value="{esc(redirect_uri)}" />
      <input type="hidden" name="response_type" value="{esc(response_type)}" />
      <input type="hidden" name="code_challenge" value="{esc(code_challenge)}" />
      <input type="hidden" name="code_challenge_method" value="{esc(code_challenge_method)}" />
      <input type="hidden" name="scope" value="{esc(scope)}" />
      <input type="hidden" name="state" value="{esc(state)}" />
      <input type="hidden" name="resource" value="{esc(resource)}" />
      <label for="passcode">Owner Passcode</label>
      <input id="passcode" name="passcode" type="password" required autofocus placeholder="Enter owner passcode" />
      <button type="submit">Approve &amp; Issue Authorization Code</button>
    </form>
    <div class="foot">Obsidian Navy #0B132B &middot; Metallic Gold #D4AF37 &middot; Zero-CDN Consent</div>
  </main>
</body>
</html>
"""


class OAuthManager:
    """Stateless HMAC-SHA256 OAuth 2.1 provider backed by JTI revocation list."""

    def __init__(
        self,
        store: StateStore,
        settings: AuthSettings | None = None,
        *,
        resource_name: str = DREAM_RESOURCE_NAME,
        supported_scopes: tuple[str, ...] = DREAM_SUPPORTED_SCOPES,
        clock: Callable[[], int] | None = None,
    ) -> None:
        self.store = store
        self.settings = settings or AuthSettings.from_env()
        self.resource_name = resource_name
        self.supported_scopes = supported_scopes
        self._clock = clock or (lambda: int(time.time()))
        self._replay_lock = threading.RLock()
        self._redeemed_codes: set[str] = set()

    def _require_master_key(self) -> str:
        key = self.settings.master_key
        if not key or len(key) < MIN_MASTER_KEY_LENGTH:
            raise OAuthError(
                "temporarily_unavailable",
                "DREAM_MCP_MASTER_KEY is not configured or too short",
                status_code=503,
            )
        return key

    def _require_owner_passcode(self) -> str:
        passcode = self.settings.owner_passcode
        if not passcode:
            raise OAuthError(
                "temporarily_unavailable",
                "DREAM_MCP_OWNER_PASSCODE is not configured",
                status_code=503,
            )
        return passcode

    def load_revoked_jtis(self) -> set[str]:
        doc, _ = self.store.read_json(REVOKED_JTIS_BLOB)
        if doc is None:
            return set()
        if isinstance(doc, dict):
            raw_list = doc.get("revoked_jtis", [])
        elif isinstance(doc, list):
            raw_list = doc
        else:
            raw_list = []
        return {str(item) for item in raw_list if isinstance(item, str) and item}

    def protected_resource_metadata(self, base_url: str) -> dict[str, Any]:
        clean = base_url.rstrip("/")
        return {
            "resource": f"{clean}/mcp",
            "resource_name": self.resource_name,
            "authorization_servers": [clean],
            "bearer_methods_supported": ["header"],
            "scopes_supported": list(self.supported_scopes),
        }

    def authorization_server_metadata(self, base_url: str) -> dict[str, Any]:
        clean = base_url.rstrip("/")
        return {
            "issuer": clean,
            "authorization_endpoint": f"{clean}/oauth/authorize",
            "token_endpoint": f"{clean}/oauth/token",
            "registration_endpoint": f"{clean}/oauth/register",
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": [
                "none",
                "client_secret_post",
                "client_secret_basic",
            ],
            "scopes_supported": list(self.supported_scopes),
        }

    def register_client(self, body: dict[str, Any]) -> dict[str, Any]:
        master_key = self._require_master_key()
        if not isinstance(body, dict):
            raise OAuthError("invalid_client_metadata", "Registration payload must be a JSON object")

        raw_uris = body.get("redirect_uris")
        if not isinstance(raw_uris, list) or not raw_uris:
            raise OAuthError("invalid_redirect_uri", "redirect_uris must be a non-empty list")

        validated_uris = [validate_redirect_uri(uri) for uri in raw_uris]

        grant_types = body.get("grant_types", ["authorization_code", "refresh_token"])
        if not isinstance(grant_types, list) or not set(grant_types).issubset(
            {"authorization_code", "refresh_token"}
        ):
            raise OAuthError(
                "invalid_client_metadata",
                "grant_types must be a subset of ['authorization_code', 'refresh_token']",
            )

        response_types = body.get("response_types", ["code"])
        if not isinstance(response_types, list) or not set(response_types).issubset({"code"}):
            raise OAuthError("invalid_client_metadata", "response_types must be ['code']")

        client_name = str(body.get("client_name") or "Connected MCP Client")[:120]
        auth_method = str(body.get("token_endpoint_auth_method") or "none")
        if auth_method not in {"none", "client_secret_post", "client_secret_basic"}:
            raise OAuthError("invalid_client_metadata", "Unsupported token_endpoint_auth_method")

        now = self._clock()
        client_jti = f"cli_{secrets.token_urlsafe(16)}"
        client_claims = {
            "typ": "dcr_client",
            "jti": client_jti,
            "iat": now,
            "client_name": client_name,
            "redirect_uris": validated_uris,
            "grant_types": grant_types,
            "response_types": response_types,
            "token_endpoint_auth_method": auth_method,
        }
        client_id = _sign_token(client_claims, master_key)
        return {
            "client_id": client_id,
            "client_id_issued_at": now,
            "client_name": client_name,
            "redirect_uris": validated_uris,
            "grant_types": grant_types,
            "response_types": response_types,
            "token_endpoint_auth_method": auth_method,
        }

    def validate_authorize_params(
        self,
        *,
        client_id: str,
        redirect_uri: str,
        response_type: str,
        code_challenge: str,
        code_challenge_method: str,
        scope: str,
    ) -> tuple[dict[str, Any], str]:
        master_key = self._require_master_key()
        client_claims = _verify_token(
            client_id, master_key, "dcr_client", now=self._clock(), require_exp=False
        )
        revoked = self.load_revoked_jtis()
        if client_claims.get("jti") in revoked:
            raise OAuthError("invalid_client", "Client registration has been revoked", status_code=401)

        validated_uri = validate_redirect_uri(redirect_uri)
        if validated_uri not in client_claims.get("redirect_uris", []):
            raise OAuthError(
                "invalid_redirect_uri",
                "redirect_uri does not match registered client redirect_uris",
            )
        if response_type != "code":
            raise OAuthError("unsupported_response_type", "response_type must be 'code'")
        if code_challenge_method != "S256":
            raise OAuthError("invalid_request", "code_challenge_method must be 'S256'")
        if not code_challenge or not _PKCE_CHALLENGE_RE.match(code_challenge):
            raise OAuthError("invalid_request", "Invalid PKCE S256 code_challenge")

        requested = [s for s in scope.split() if s] if scope else list(self.supported_scopes)
        filtered = [s for s in requested if s in self.supported_scopes] or list(self.supported_scopes)
        return client_claims, " ".join(filtered)

    def issue_authorization_code(
        self,
        *,
        passcode: str,
        client_id: str,
        redirect_uri: str,
        response_type: str,
        code_challenge: str,
        code_challenge_method: str,
        scope: str,
        resource: str,
        state: str,
        issuer: str,
    ) -> str:
        expected_passcode = self._require_owner_passcode()
        master_key = self._require_master_key()
        _, normalized_scope = self.validate_authorize_params(
            client_id=client_id,
            redirect_uri=redirect_uri,
            response_type=response_type,
            code_challenge=code_challenge,
            code_challenge_method=code_challenge_method,
            scope=scope,
        )
        if not hmac.compare_digest(passcode.encode("utf-8"), expected_passcode.encode("utf-8")):
            raise OAuthError("access_denied", "Invalid Owner Passcode", status_code=401)

        now = self._clock()
        code_claims = {
            "typ": "auth_code",
            "jti": f"code_{secrets.token_urlsafe(18)}",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "scope": normalized_scope,
            "resource": resource,
            "iat": now,
            "exp": now + AUTH_CODE_TTL_SECONDS,
        }
        code = _sign_token(code_claims, master_key)

        params: dict[str, str] = {"code": code, "iss": issuer.rstrip("/")}
        if state:
            params["state"] = state
        sep = "&" if "?" in redirect_uri else "?"
        return f"{redirect_uri}{sep}{urllib.parse.urlencode(params)}"

    def exchange_token(self, form: dict[str, str]) -> dict[str, Any]:
        master_key = self._require_master_key()
        grant_type = form.get("grant_type", "")
        revoked = self.load_revoked_jtis()
        now = self._clock()

        if grant_type == "authorization_code":
            code = form.get("code", "")
            client_id = form.get("client_id", "")
            redirect_uri = form.get("redirect_uri", "")
            code_verifier = form.get("code_verifier", "")

            if not code or not code_verifier:
                raise OAuthError("invalid_request", "code and code_verifier are required")

            code_claims = _verify_token(code, master_key, "auth_code", now=now)
            code_jti = str(code_claims.get("jti") or "")
            if not code_jti or code_jti in revoked:
                raise OAuthError("invalid_grant", "Authorization code is revoked", status_code=400)

            with self._replay_lock:
                if code_jti in self._redeemed_codes:
                    raise OAuthError(
                        "invalid_grant", "Authorization code has already been redeemed", status_code=400
                    )

            bound_client_id = str(code_claims.get("client_id") or "")
            if client_id and not hmac.compare_digest(client_id, bound_client_id):
                raise OAuthError("invalid_grant", "client_id mismatch", status_code=400)
            client_claims = _verify_token(
                bound_client_id, master_key, "dcr_client", now=now, require_exp=False
            )
            if client_claims.get("jti") in revoked:
                raise OAuthError("invalid_client", "Client registration has been revoked", status_code=401)

            if redirect_uri and redirect_uri != code_claims.get("redirect_uri"):
                raise OAuthError("invalid_grant", "redirect_uri mismatch", status_code=400)

            if not _PKCE_VERIFIER_RE.match(code_verifier):
                raise OAuthError("invalid_grant", "Malformed PKCE code_verifier", status_code=400)
            computed_challenge = compute_pkce_s256(code_verifier)
            if not hmac.compare_digest(computed_challenge, str(code_claims.get("code_challenge") or "")):
                raise OAuthError("invalid_grant", "PKCE S256 verification failed", status_code=400)

            with self._replay_lock:
                self._redeemed_codes.add(code_jti)

            scope = str(code_claims.get("scope") or " ".join(self.supported_scopes))
            client_jti = str(client_claims.get("jti") or "")
            access_token = _sign_token(
                {
                    "typ": "access",
                    "jti": f"acc_{secrets.token_urlsafe(18)}",
                    "client_jti": client_jti,
                    "scope": scope,
                    "aud": self.resource_name,
                    "iat": now,
                    "exp": now + ACCESS_TOKEN_TTL_SECONDS,
                },
                master_key,
            )
            refresh_token = _sign_token(
                {
                    "typ": "refresh",
                    "jti": f"ref_{secrets.token_urlsafe(24)}",
                    "client_id": bound_client_id,
                    "client_jti": client_jti,
                    "scope": scope,
                    "aud": self.resource_name,
                    "iat": now,
                    "exp": now + REFRESH_TOKEN_TTL_SECONDS,
                },
                master_key,
            )
            return {
                "access_token": access_token,
                "token_type": "Bearer",
                "expires_in": ACCESS_TOKEN_TTL_SECONDS,
                "refresh_token": refresh_token,
                "refresh_token_expires_in": REFRESH_TOKEN_TTL_SECONDS,
                "scope": scope,
            }

        if grant_type == "refresh_token":
            refresh_token = form.get("refresh_token", "")
            client_id = form.get("client_id", "")
            if not refresh_token:
                raise OAuthError("invalid_request", "refresh_token is required")

            refresh_claims = _verify_token(refresh_token, master_key, "refresh", now=now)
            if refresh_claims.get("aud") != self.resource_name:
                raise OAuthError("invalid_grant", "Refresh token audience mismatch", status_code=401)
            refresh_jti = str(refresh_claims.get("jti") or "")
            client_jti = str(refresh_claims.get("client_jti") or "")
            if refresh_jti in revoked or client_jti in revoked:
                raise OAuthError("invalid_grant", "Refresh token or client has been revoked", status_code=401)

            bound_client_id = str(refresh_claims.get("client_id") or "")
            if client_id and not hmac.compare_digest(client_id, bound_client_id):
                raise OAuthError("invalid_grant", "client_id mismatch", status_code=400)

            scope = str(refresh_claims.get("scope") or " ".join(self.supported_scopes))
            new_access_token = _sign_token(
                {
                    "typ": "access",
                    "jti": f"acc_{secrets.token_urlsafe(18)}",
                    "client_jti": client_jti,
                    "scope": scope,
                    "aud": self.resource_name,
                    "iat": now,
                    "exp": now + ACCESS_TOKEN_TTL_SECONDS,
                },
                master_key,
            )
            remaining_refresh_ttl = max(0, int(refresh_claims["exp"]) - now)
            return {
                "access_token": new_access_token,
                "token_type": "Bearer",
                "expires_in": ACCESS_TOKEN_TTL_SECONDS,
                "refresh_token": refresh_token,
                "refresh_token_expires_in": remaining_refresh_ttl,
                "scope": scope,
            }

        raise OAuthError("unsupported_grant_type", f"Unsupported grant_type: {grant_type}")

    def verify_bearer_token(self, authorization_header: str | None) -> dict[str, Any]:
        master_key = self._require_master_key()
        if not authorization_header:
            raise OAuthError("invalid_token", "Missing Authorization header", status_code=401)
        parts = authorization_header.strip().split(None, 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise OAuthError("invalid_token", "Authorization scheme must be Bearer", status_code=401)
        claims = _verify_token(parts[1].strip(), master_key, "access", now=self._clock())
        if claims.get("aud") != self.resource_name:
            raise OAuthError("invalid_token", "Access token audience mismatch", status_code=401)
        revoked = self.load_revoked_jtis()
        if claims.get("jti") in revoked or claims.get("client_jti") in revoked:
            raise OAuthError("invalid_token", "Access token or client has been revoked", status_code=401)
        return claims


__all__ = [
    "ACCESS_TOKEN_TTL_SECONDS",
    "AUTH_CODE_TTL_SECONDS",
    "AuthSettings",
    "MIN_MASTER_KEY_LENGTH",
    "OAuthError",
    "OAuthManager",
    "REFRESH_TOKEN_TTL_SECONDS",
    "REVOKED_JTIS_BLOB",
    "compute_pkce_s256",
    "render_consent_page",
    "validate_redirect_uri",
]

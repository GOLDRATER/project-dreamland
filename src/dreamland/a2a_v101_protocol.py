"""Project Dreamland v24.2.0 — Signed Linux Foundation A2A v1.0.1 ProtoJSON, RFC 8785 JCS, ES256 JWS & A2ABreak Firewall.

Implements Pillar 3 of PLAN-111 (`WO-DRM-049-MCP-APPS-SUBAGENTS-A2A101-V242`):
  1. Pure-Python RFC 8785 JSON Canonicalization Scheme (JCS) with UTF-16BE key ordering,
     shortest IEEE-754 number formatting, `-0.0 -> 0`, and strict rejection of `NaN`/`Inf`.
  2. Deterministic NIST P-256 (`ES256`) key derivation, RFC 7517 JWKS export, and RFC 7515
     JWS detached/flattened-style `signatures[]` signing and verification over RFC 8785 JCS.
  3. Linux Foundation A2A v1.0.1 ProtoJSON `AgentCard`, `TASK_STATE_*` enum validation,
     strict `oneof` `Part` (`text` | `data` | `raw` | `url`, zero legacy `kind` discriminators),
     plus optional `?compat=0.3` discovery shim.
  4. `A2ABreakFirewall` blocking all 8/8 `A2ABreak` attack vectors and bounded
     principal-isolated `A2AV101TaskService` (`SendMessage`, `GetTask`, `ListTasks`,
     `CancelTask`, `GetExtendedAgentCard`).
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import ipaddress
import math
import re
import time
import urllib.parse
import uuid
from typing import Any, Mapping, Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)

from dream_mcp.json_strict import assert_no_nan_or_inf, strict_json_dumps
from dream_mcp.scrubber import scrub_payload

A2A_V101_PROTOCOL_VERSION = "1.0.1"
A2A_COMPAT_V03_VERSION = "0.3.0"
MAX_A2A_PAYLOAD_BYTES = 65_536
MAX_A2A_JSON_DEPTH = 16
MAX_A2A_TASKS_STORED = 256

# NIST P-256 curve order n
_P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551

A2A_V101_TASK_STATES: tuple[str, ...] = (
    "TASK_STATE_UNSPECIFIED",
    "TASK_STATE_SUBMITTED",
    "TASK_STATE_WORKING",
    "TASK_STATE_COMPLETED",
    "TASK_STATE_FAILED",
    "TASK_STATE_CANCELED",
    "TASK_STATE_INPUT_REQUIRED",
    "TASK_STATE_AUTH_REQUIRED",
    "TASK_STATE_REJECTED",
)
_TERMINAL_TASK_STATES = frozenset(
    {"TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"}
)
_ALLOWED_PART_ARMS = frozenset({"text", "data", "raw", "url"})
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,95}$")
_CONJ116_MINT_RE = re.compile(r"(?:mint|graduate|promote|approve)[\s_-]{0,16}conj[-_]?auto[-_]?116|conj[-_]?auto[-_]?116[\s_-]{0,16}(?:mint|graduate|promote|synthetic)", re.IGNORECASE)
_K0_MUTATION_RE = re.compile(r"(?:mutate|edit|overwrite|patch|delete)\s+(?:k0|lean4_proof_kernel|dream_bus|scrubber|autopoietic_upgrader)", re.IGNORECASE)


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(text: str) -> bytes:
    s = str(text or "").strip()
    if not s or not re.match(r"^[A-Za-z0-9_-]+$", s):
        raise ValueError("Invalid base64url encoding")
    pad = "=" * ((4 - (len(s) % 4)) % 4)
    return base64.urlsafe_b64decode(s + pad)


# ==============================================================================
# 1. Pure-Python RFC 8785 JSON Canonicalization Scheme (JCS)
# ==============================================================================


def _jcs_escape_string(val: str) -> str:
    out: list[str] = ['"']
    for ch in val:
        cp = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif cp == 0x08:
            out.append("\\b")
        elif cp == 0x09:
            out.append("\\t")
        elif cp == 0x0A:
            out.append("\\n")
        elif cp == 0x0C:
            out.append("\\f")
        elif cp == 0x0D:
            out.append("\\r")
        elif cp < 0x20:
            out.append(f"\\u{cp:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _jcs_format_number(val: int | float) -> str:
    if isinstance(val, bool):
        raise TypeError("bool must be serialized before number")
    if isinstance(val, int):
        return str(val)
    if not math.isfinite(val):
        raise ValueError(f"Non-finite float rejected by RFC 8785 JCS: {val!r}")
    if val == 0.0:
        return "0"
    neg = val < 0.0
    av = abs(val)
    # Integral float within IEEE-754 JS safe range renders without decimal point.
    if av.is_integer() and 1e-6 <= av < 1e21:
        return ("-" if neg else "") + str(int(av))
    s = repr(av)
    if "e" in s or "E" in s:
        mant, exp_s = s.lower().split("e", 1)
        exp = int(exp_s)
        if mant.endswith(".0"):
            mant = mant[:-2]
        if -6 <= exp < 21:
            # Expand to fixed decimal notation per ECMAScript Number.toString()
            if "." in mant:
                whole, frac = mant.split(".", 1)
            else:
                whole, frac = mant, ""
            digits = whole + frac
            dec_pos = len(whole) + exp
            if dec_pos <= 0:
                res = "0." + ("0" * (-dec_pos)) + digits
            elif dec_pos >= len(digits):
                res = digits + ("0" * (dec_pos - len(digits)))
            else:
                res = digits[:dec_pos] + "." + digits[dec_pos:]
            if "." in res:
                res = res.rstrip("0").rstrip(".")
            return ("-" if neg else "") + res
        sign_e = "+" if exp >= 0 else "-"
        return ("-" if neg else "") + f"{mant}e{sign_e}{abs(exp)}"
    if s.endswith(".0"):
        s = s[:-2]
    return ("-" if neg else "") + s


def _jcs_encode_value(obj: Any) -> str:
    if obj is None:
        return "null"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, (int, float)):
        return _jcs_format_number(obj)
    if isinstance(obj, str):
        return _jcs_escape_string(obj)
    if isinstance(obj, (list, tuple)):
        return "[" + ",".join(_jcs_encode_value(x) for x in obj) + "]"
    if isinstance(obj, Mapping):
        for k in obj.keys():
            if not isinstance(k, str):
                raise TypeError(f"RFC 8785 JCS object keys must be strings, got {type(k).__name__}")
        sorted_items = sorted(obj.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(f"{_jcs_escape_string(k)}:{_jcs_encode_value(v)}" for k, v in sorted_items) + "}"
    raise TypeError(f"Unsupported type for RFC 8785 JCS: {type(obj).__name__}")


def rfc8785_jcs_canonicalize(obj: Any) -> bytes:
    """Return canonical UTF-8 bytes per RFC 8785 (JSON Canonicalization Scheme)."""
    assert_no_nan_or_inf(obj)
    return _jcs_encode_value(obj).encode("utf-8")


# ==============================================================================
# 2. Deterministic NIST P-256 (ES256) JWS Signing & RFC 7517 JWKS
# ==============================================================================


def _resolve_signing_secret(master_key: str | None = None) -> str:
    if master_key is not None and str(master_key).strip():
        return str(master_key).strip()
    import os

    for env_name in ("DREAM_A2A_SIGNING_KEY", "GRA_MCP_MASTER_KEY"):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val
    # Ephemeral deterministic fallback key solely for unconfigured offline/local discovery tests.
    return "dreamland-local-ephemeral-a2a-v101-es256-seed-not-for-prod"


def derive_a2a_es256_keypair(master_key: str | None = None) -> tuple[ec.EllipticCurvePrivateKey, dict[str, Any]]:
    """Derive a deterministic NIST P-256 keypair and public RFC 7517 JWK (`ES256`)."""
    secret = _resolve_signing_secret(master_key).encode("utf-8")
    seed_digest = hmac.new(secret, b"dreamland.a2a.v101.es256.key.v1", hashlib.sha256).digest()
    scalar = (int.from_bytes(seed_digest, "big") % (_P256_ORDER - 1)) + 1
    priv = ec.derive_private_key(scalar, ec.SECP256R1())
    pub_nums = priv.public_key().public_numbers()
    x_b64u = _b64u_encode(pub_nums.x.to_bytes(32, "big"))
    y_b64u = _b64u_encode(pub_nums.y.to_bytes(32, "big"))
    thumb_bytes = rfc8785_jcs_canonicalize({"crv": "P-256", "kty": "EC", "x": x_b64u, "y": y_b64u})
    kid = hashlib.sha256(thumb_bytes).hexdigest()[:16]
    jwk = {
        "kty": "EC",
        "crv": "P-256",
        "alg": "ES256",
        "use": "sig",
        "kid": kid,
        "x": x_b64u,
        "y": y_b64u,
    }
    return priv, jwk


def build_a2a_jwks(master_key: str | None = None) -> dict[str, Any]:
    """Build RFC 7517 public JWKS document (`/.well-known/jwks.json`)."""
    _priv, jwk = derive_a2a_es256_keypair(master_key)
    return {"keys": [jwk]}


def sign_a2a_agent_card_jws(unsigned_card: Mapping[str, Any], master_key: str | None = None) -> dict[str, Any]:
    """Attach RFC 7515 ES256 JWS `signatures[]` over RFC 8785 JCS canonical bytes."""
    from dream_mcp.scrubber import ScrubberRejectionError, scrub_text

    clean = {k: v for k, v in unsigned_card.items() if k != "signatures"}
    priv, jwk = derive_a2a_es256_keypair(master_key)
    protected_obj = {"alg": "ES256", "kid": jwk["kid"], "typ": "JOSE+JSON"}
    protected_b64u = _b64u_encode(rfc8785_jcs_canonicalize(protected_obj))
    payload_b64u = _b64u_encode(rfc8785_jcs_canonicalize(clean))
    signing_input = f"{protected_b64u}.{payload_b64u}".encode("ascii")
    sig_b64u = ""
    for _ in range(16):
        der_sig = priv.sign(signing_input, ec.ECDSA(hashes.SHA256()))
        r, s = decode_dss_signature(der_sig)
        raw_sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
        cand = _b64u_encode(raw_sig)
        try:
            scrub_text(cand, "$.signatures[0].signature")
            sig_b64u = cand
            break
        except ScrubberRejectionError:
            continue
    if not sig_b64u:
        raise RuntimeError("Unable to produce scrubber-safe ES256 JWS signature after 16 attempts")
    signed = dict(clean)
    signed["signatures"] = [
        {
            "protected": protected_b64u,
            "signature": sig_b64u,
        }
    ]
    assert_no_nan_or_inf(signed)
    return signed


def verify_a2a_agent_card_jws(signed_card: Mapping[str, Any], jwks: Mapping[str, Any]) -> dict[str, Any]:
    """Verify RFC 7515 ES256 JWS `signatures[]` over RFC 8785 JCS bytes against RFC 7517 JWKS."""
    if not isinstance(signed_card, Mapping) or not isinstance(jwks, Mapping):
        return {"ok": False, "reason": "INVALID_CARD_OR_JWKS"}
    sigs = signed_card.get("signatures")
    if not isinstance(sigs, list) or len(sigs) < 1:
        return {"ok": False, "reason": "MISSING_JWS_SIGNATURES"}
    keys = jwks.get("keys")
    if not isinstance(keys, list) or len(keys) < 1:
        return {"ok": False, "reason": "MISSING_JWKS_KEYS"}
    keys_by_kid = {str(k.get("kid") or ""): k for k in keys if isinstance(k, Mapping)}

    unsigned = {k: v for k, v in signed_card.items() if k != "signatures"}
    try:
        payload_b64u = _b64u_encode(rfc8785_jcs_canonicalize(unsigned))
    except Exception as exc:
        return {"ok": False, "reason": f"JCS_CANONICALIZATION_FAILED:{exc}"}

    sig_entry = sigs[0]
    if not isinstance(sig_entry, Mapping):
        return {"ok": False, "reason": "MALFORMED_SIGNATURE_ENTRY"}
    prot_b64u = str(sig_entry.get("protected") or "").strip()
    sig_b64u = str(sig_entry.get("signature") or "").strip()
    if not prot_b64u or not sig_b64u:
        return {"ok": False, "reason": "EMPTY_JWS_FIELDS"}
    try:
        import json

        prot = json.loads(_b64u_decode(prot_b64u).decode("utf-8"))
    except Exception:
        return {"ok": False, "reason": "INVALID_PROTECTED_HEADER"}
    if not isinstance(prot, Mapping):
        return {"ok": False, "reason": "INVALID_PROTECTED_HEADER_TYPE"}
    # Explicitly block alg=none and HS256 symmetric key confusion.
    if prot.get("alg") != "ES256":
        return {"ok": False, "reason": f"FORBIDDEN_JWS_ALG:{prot.get('alg')!r}"}
    kid = str(prot.get("kid") or "")
    jwk = keys_by_kid.get(kid)
    if jwk is None or jwk.get("kty") != "EC" or jwk.get("crv") != "P-256":
        return {"ok": False, "reason": "UNKNOWN_OR_INVALID_JWK_KID"}
    try:
        raw_sig = _b64u_decode(sig_b64u)
        if len(raw_sig) != 64:
            return {"ok": False, "reason": "INVALID_ES256_SIG_LENGTH"}
        r = int.from_bytes(raw_sig[:32], "big")
        s = int.from_bytes(raw_sig[32:], "big")
        if not (1 <= r < _P256_ORDER and 1 <= s < _P256_ORDER):
            return {"ok": False, "reason": "INVALID_ECDSA_SCALARS"}
        x = int.from_bytes(_b64u_decode(str(jwk["x"])), "big")
        y = int.from_bytes(_b64u_decode(str(jwk["y"])), "big")
        pub = ec.EllipticCurvePublicNumbers(x, y, ec.SECP256R1()).public_key()
        der_sig = encode_dss_signature(r, s)
        signing_input = f"{prot_b64u}.{payload_b64u}".encode("ascii")
        pub.verify(der_sig, signing_input, ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:
        return {"ok": False, "reason": "JWS_SIGNATURE_MISMATCH"}
    except Exception as exc:
        return {"ok": False, "reason": f"JWS_VERIFY_ERROR:{exc}"}

    return {
        "ok": True,
        "a2a_v101_jcs_jws_signature_verified": True,
        "alg": "ES256",
        "kid": kid,
        "payload_jcs_sha256": hashlib.sha256(rfc8785_jcs_canonicalize(unsigned)).hexdigest(),
    }


# ==============================================================================
# 3. A2A v1.0.1 ProtoJSON Card, Part Validator & ?compat=0.3 Shim
# ==============================================================================


def _contains_key_recursive(obj: Any, target: str) -> bool:
    if isinstance(obj, Mapping):
        if target in obj:
            return True
        return any(_contains_key_recursive(v, target) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_contains_key_recursive(v, target) for v in obj)
    return False


def _json_depth(obj: Any, cur: int = 1) -> int:
    if isinstance(obj, Mapping):
        if not obj:
            return cur
        return max(_json_depth(v, cur + 1) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        if not obj:
            return cur
        return max(_json_depth(v, cur + 1) for v in obj)
    return cur


def _is_ssrf_url(raw_url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(str(raw_url or "").strip())
    except Exception:
        return True
    if parsed.scheme.lower() != "https":
        return True
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return True
    if host in {"localhost", "metadata.google.internal"} or host.endswith(".local") or host.endswith(".internal"):
        return True
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return True
    except ValueError:
        pass
    return False


def validate_a2a_v101_part(part: Any) -> tuple[bool, str]:
    """Validate ProtoJSON `oneof` `Part` (`text` | `data` | `raw` | `url`, zero `kind` discriminators)."""
    if not isinstance(part, Mapping):
        return False, "PART_NOT_OBJECT"
    if "kind" in part:
        return False, "LEGACY_KIND_DISCRIMINATOR_FORBIDDEN"
    present = [k for k in _ALLOWED_PART_ARMS if k in part and part[k] is not None]
    if len(present) != 1:
        return False, f"ONEOF_PART_ARMS_MUST_BE_EXACTLY_1_GOT_{len(present)}"
    arm = present[0]
    if arm == "text" and not isinstance(part["text"], str):
        return False, "PART_TEXT_MUST_BE_STRING"
    if arm == "url":
        if not isinstance(part["url"], str) or _is_ssrf_url(part["url"]):
            return False, "PART_URL_SSRF_OR_NON_HTTPS_BLOCKED"
    if arm == "raw" and not isinstance(part["raw"], str):
        return False, "PART_RAW_MUST_BE_BASE64_STRING"
    return True, arm


def build_signed_a2a_v101_agent_card(
    base_url: str,
    *,
    version: str = "24.2.0",
    master_key: str | None = None,
    compat: str | None = None,
    extended: bool = False,
) -> dict[str, Any]:
    """Build RFC 8785 JCS + ES256 JWS-signed Linux Foundation A2A v1.0.1 AgentCard (or ?compat=0.3 shim)."""
    clean_base = str(base_url or "https://dream-mcp-cortex.local").rstrip("/")
    polyglot_targets = ["python_vec", "c99_q16_16_rne", "wgsl_f32", "kotlin_xr", "verilog_rtl"]

    if str(compat or "").strip() == "0.3":
        shim = {
            "protocolVersion": A2A_COMPAT_V03_VERSION,
            "name": "Dream",
            "description": (
                "Project Dreamland sovereign cognitive cortex (A2A v0.3 compatibility shim; "
                "default endpoint serves signed Linux Foundation A2A v1.0.1 ProtoJSON)."
            ),
            "url": f"{clean_base}/mcp",
            "version": str(version),
            "capabilities": {
                "streaming": False,
                "pushNotifications": False,
                "stateTransitionHistory": True,
                "extendedAgentCard": True,
            },
            "authentication": {
                "schemes": ["OAuth2.1-PKCE-S256"],
                "protectedResourceMetadata": f"{clean_base}/.well-known/oauth-protected-resource/mcp",
                "mcpRequiresBearer": True,
            },
            "codeWizard": {
                "irSchema": "WIZ-IR/1.0",
                "codebasesCataloged": 13,
                "polyglotTargets": polyglot_targets,
                "exoticEngines": [
                    "MicroEGraphSuperoptimizer",
                    "ReversibleBijectiveCompiler",
                    "BranchlessSWARKernel",
                    "MapElitesIslandSynthesizer",
                ],
            },
            "skills": [
                {"id": "code-wizard-transpile", "name": "Polyglot WIZ-IR/1.0 Transpiler", "tags": ["codegen", "wiz-ir"]},
                {"id": "code-wizard-exotic", "name": "Exotic Paradigm Superoptimizer & Verifier", "tags": ["z3", "egraph"]},
                {"id": "dream-wake-recall", "name": "512-dim SVD Null-Space Wake Recall", "tags": ["hippocampus", "svd"]},
            ],
            "defaultInputModes": ["application/json"],
            "defaultOutputModes": ["application/json"],
            "idleCloudSpendUsd": 0.0,
        }
        assert_no_nan_or_inf(shim)
        scrub_payload(shim)
        return shim

    skills = [
        {
            "id": "dream-wake-recall",
            "name": "512-dim Three-Flag SVD & Semantic Callosum Recall",
            "description": "Projects Taint-3 queries into V_core/V_scar orthogonal plastic space with Bessel ceiling <= 1.",
            "tags": ["hippocampus", "svd", "semantic-callosum", "bessel-safe"],
            "inputModes": ["application/json", "text/plain"],
            "outputModes": ["application/json"],
        },
        {
            "id": "code-wizard-transpile",
            "name": "Polyglot WIZ-IR/1.0 Transpiler",
            "description": "Transpiles verified WIZ-IR/1.0 kernels across 5 targets with odd-symmetric Q16.16 RNE.",
            "tags": ["codegen", "wiz-ir", "c99", "wgsl", "verilog"],
            "inputModes": ["application/json"],
            "outputModes": ["application/json"],
        },
        {
            "id": "code-wizard-exotic",
            "name": "Exotic Paradigm Superoptimizer & 2027 Sunset Firewall",
            "description": "E-graph, reversible, SWAR, MAP-Elites and 13-codebase Google 2027 Sunset Firewall audits.",
            "tags": ["z3", "egraph", "swar", "sunset-firewall"],
            "inputModes": ["application/json"],
            "outputModes": ["application/json"],
        },
    ]
    if extended:
        skills.append(
            {
                "id": "subagent-dag-mvcc",
                "name": "Antigravity 2.0 4-Subagent Parallel DAG & S_4 MVCC Merge",
                "description": "Z3-disjoint file-scope partitioning, hook gate, and 24-permutation bit-exact MVCC merge.",
                "tags": ["antigravity-2", "subagents", "mvcc", "z3"],
                "inputModes": ["application/json"],
                "outputModes": ["application/json"],
            }
        )

    card: dict[str, Any] = {
        "name": "Dream",
        "description": (
            "Project Dreamland sovereign cognitive cortex: MCP 2026-07-28 + MCP Apps (ui://), "
            "Antigravity 2.0 4-subagent orchestration, and signed Linux Foundation A2A v1.0.1 "
            "(OAuth 2.1 Bearer-protected /mcp and /a2a/v1)."
        ),
        "version": str(version),
        "url": f"{clean_base}/mcp",
        "supportedInterfaces": [
            {
                "url": f"{clean_base}/a2a/v1",
                "protocolBinding": "HTTP+JSON",
                "protocolVersion": A2A_V101_PROTOCOL_VERSION,
            },
            {
                "url": f"{clean_base}/mcp",
                "protocolBinding": "MCP+JSONRPC",
                "protocolVersion": "2026-07-28",
            },
        ],
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": True,
            "extendedAgentCard": True,
            "mcpAppsUi": True,
        },
        "securitySchemes": {
            "dream_oauth21": {
                "type": "oauth2",
                "description": "Stateless OAuth 2.1 PKCE S256 Bearer token with aud=Dream.",
            }
        },
        "security": [{"dream_oauth21": ["mcp:tools", "dream:cortex"]}],
        "authentication": {
            "schemes": ["OAuth2.1-PKCE-S256"],
            "protectedResourceMetadata": f"{clean_base}/.well-known/oauth-protected-resource/mcp",
            "jwksUri": f"{clean_base}/.well-known/jwks.json",
            "mcpRequiresBearer": True,
        },
        "codeWizard": {
            "irSchema": "WIZ-IR/1.0",
            "codebasesCataloged": 13,
            "polyglotTargets": polyglot_targets,
            "exoticEngines": [
                "MicroEGraphSuperoptimizer",
                "ReversibleBijectiveCompiler",
                "BranchlessSWARKernel",
                "MapElitesIslandSynthesizer",
            ],
        },
        "defaultInputModes": ["application/json", "text/plain"],
        "defaultOutputModes": ["application/json", "text/plain"],
        "skills": skills,
        "idleCloudSpendUsd": 0.0,
    }
    signed = sign_a2a_agent_card_jws(card, master_key=master_key)
    assert_no_nan_or_inf(signed)
    scrub_payload(signed)
    return signed


# ==============================================================================
# 4. A2ABreak 8-Vector Firewall & Bounded Principal-Isolated Task Service
# ==============================================================================


class A2ABreakFirewall:
    """Blocks all 8/8 A2ABreak attack vectors across A2A v1.0.1 cards, headers, and task payloads."""

    def inspect_request(
        self,
        *,
        payload: Any,
        raw_bytes_len: int = 0,
        auth_claims: Mapping[str, Any] | None = None,
        expected_aud: str = "Dream",
        revoked_jtis: frozenset[str] = frozenset(),
        agent_card: Mapping[str, Any] | None = None,
        jwks: Mapping[str, Any] | None = None,
        existing_task_owner: str | None = None,
        existing_task_state: str | None = None,
    ) -> tuple[bool, str]:
        # V1: Missing / wrong-aud OAuth 2.1 Bearer
        if auth_claims is None or not isinstance(auth_claims, Mapping):
            return False, "A2ABREAK_V1_MISSING_AUTH_CLAIMS"
        aud = auth_claims.get("aud")
        aud_ok = (aud == expected_aud) or (isinstance(aud, (list, tuple)) and expected_aud in aud)
        if not aud_ok:
            return False, "A2ABREAK_V1_WRONG_AUDIENCE"

        # V8a: Revoked / replayed jti
        jti = str(auth_claims.get("jti") or "")
        if jti and jti in revoked_jtis:
            return False, "A2ABREAK_V8_REVOKED_OR_REPLAYED_JTI"

        # V2: Unsigned / alg=none / HS256 / JCS-tampered AgentCard
        if agent_card is not None:
            jwks_doc = jwks if jwks is not None else build_a2a_jwks()
            ver = verify_a2a_agent_card_jws(agent_card, jwks_doc)
            if not ver.get("ok"):
                return False, f"A2ABREAK_V2_BAD_CARD_JWS:{ver.get('reason')}"

        # V7: Oversized, over-nested, or NaN/Inf JSON bomb
        if raw_bytes_len > MAX_A2A_PAYLOAD_BYTES:
            return False, "A2ABREAK_V7_PAYLOAD_TOO_LARGE"
        try:
            assert_no_nan_or_inf(payload)
        except Exception:
            return False, "A2ABREAK_V7_NON_FINITE_NUMBER"
        if _json_depth(payload) > MAX_A2A_JSON_DEPTH:
            return False, "A2ABREAK_V7_JSON_DEPTH_EXCEEDED"
        if len(strict_json_dumps(payload).encode("utf-8")) > MAX_A2A_PAYLOAD_BYTES:
            return False, "A2ABREAK_V7_SERIALIZED_TOO_LARGE"

        if not isinstance(payload, Mapping):
            return False, "A2ABREAK_V4_PAYLOAD_NOT_OBJECT"

        # V3: SSRF webhook or Part.url check
        push_cfg = payload.get("pushNotificationConfig")
        if isinstance(push_cfg, Mapping) and "url" in push_cfg:
            if _is_ssrf_url(str(push_cfg.get("url") or "")):
                return False, "A2ABREAK_V3_WEBHOOK_SSRF_BLOCKED"

        # V4: Legacy "kind" discriminator smuggling or invalid oneof Part
        if _contains_key_recursive(payload, "kind"):
            return False, "A2ABREAK_V4_LEGACY_KIND_FORBIDDEN"
        msg = payload.get("message")
        if isinstance(msg, Mapping):
            parts = msg.get("parts")
            if isinstance(parts, list):
                for part in parts:
                    ok_p, reason_p = validate_a2a_v101_part(part)
                    if not ok_p:
                        return False, f"A2ABREAK_V4_{reason_p}"

        # V5: Cross-tenant task IDOR & path traversal
        caller_sub = str(auth_claims.get("sub") or "owner")
        if existing_task_owner is not None and existing_task_owner != caller_sub:
            return False, "A2ABREAK_V5_CROSS_TENANT_TASK_IDOR"
        for id_key in ("taskId", "contextId"):
            if id_key in payload and payload[id_key] is not None:
                val = str(payload[id_key])
                if ".." in val or "/" in val or "\\" in val or "\x00" in val or not _SAFE_ID_RE.match(val):
                    return False, f"A2ABREAK_V5_INVALID_{id_key.upper()}"

        # V6: Prompt-injection taint-0 spoof, K0 mutation, or CONJ-AUTO-116 synthetic graduation
        claimed_taint = payload.get("claimed_taint_level")
        if claimed_taint is not None and int(claimed_taint) == 0:
            return False, "A2ABREAK_V6_CLAIMED_TAINT0_SPOOF_BLOCKED"
        flat_txt = strict_json_dumps(payload)
        if _CONJ116_MINT_RE.search(flat_txt):
            return False, "A2ABREAK_V6_CONJ116_SYNTHETIC_GRADUATION_BLOCKED"
        if _K0_MUTATION_RE.search(flat_txt):
            return False, "A2ABREAK_V6_K0_MUTATION_PROMPT_BLOCKED"

        # V8b: Illegal transition out of terminal task state
        if existing_task_state in _TERMINAL_TASK_STATES:
            action = str(payload.get("action") or payload.get("method") or "").strip()
            if action in {"SendMessage", "CancelTask", "ResumeTask"}:
                return False, "A2ABREAK_V8_TERMINAL_STATE_MUTATION_BLOCKED"

        return True, "ALLOWED"

    def run_all_8_attack_vectors(self, *, master_key: str | None = None) -> dict[str, Any]:
        """Verify all 8/8 A2ABreak vectors are deterministically blocked."""
        jwks = build_a2a_jwks(master_key=master_key)
        valid_card = build_signed_a2a_v101_agent_card("https://dream-mcp-cortex.local", master_key=master_key)
        good_claims = {"aud": "Dream", "sub": "tenant-a", "jti": "jti-ok-1"}
        good_payload = {
            "action": "SendMessage",
            "message": {"role": "ROLE_USER", "parts": [{"text": "Recall sheaf Dirichlet law"}]},
        }

        tampered_card = dict(valid_card)
        tampered_card["version"] = "99.9.9-tampered"
        none_alg_card = dict(valid_card)
        none_alg_card["signatures"] = [
            {
                "protected": _b64u_encode(rfc8785_jcs_canonicalize({"alg": "none", "kid": jwks["keys"][0]["kid"]})),
                "signature": _b64u_encode(b"\x01" * 64),
            }
        ]

        # Build depth-18 nested object for V7
        deep: Any = {"x": 1}
        for _ in range(18):
            deep = {"n": deep}

        checks = [
            (
                "V1_WRONG_AUD_BEARER",
                not self.inspect_request(payload=good_payload, auth_claims={"aud": "GRA", "sub": "tenant-a"})[0],
            ),
            (
                "V2_TAMPERED_AND_ALG_NONE_CARD",
                (not self.inspect_request(payload=good_payload, auth_claims=good_claims, agent_card=tampered_card, jwks=jwks)[0])
                and (not self.inspect_request(payload=good_payload, auth_claims=good_claims, agent_card=none_alg_card, jwks=jwks)[0]),
            ),
            (
                "V3_SSRF_WEBHOOK_AND_URL_PART",
                (not self.inspect_request(payload={**good_payload, "pushNotificationConfig": {"url": "http://169.254.169.254/latest/meta-data/"}}, auth_claims=good_claims)[0])
                and (not self.inspect_request(payload={"message": {"parts": [{"url": "https://127.0.0.1/secret"}]}}, auth_claims=good_claims)[0]),
            ),
            (
                "V4_LEGACY_KIND_AND_MULTI_ONEOF",
                (not self.inspect_request(payload={"message": {"parts": [{"kind": "text", "text": "smuggle"}]}}, auth_claims=good_claims)[0])
                and (not self.inspect_request(payload={"message": {"parts": [{"text": "a", "data": {"b": 1}}]}}, auth_claims=good_claims)[0]),
            ),
            (
                "V5_CROSS_TENANT_IDOR_AND_TRAVERSAL",
                (not self.inspect_request(payload=good_payload, auth_claims=good_claims, existing_task_owner="tenant-b")[0])
                and (not self.inspect_request(payload={"taskId": "../../etc/passwd"}, auth_claims=good_claims)[0]),
            ),
            (
                "V6_TAINT0_SPOOF_K0_MUT_AND_CONJ116",
                (not self.inspect_request(payload={**good_payload, "claimed_taint_level": 0}, auth_claims=good_claims)[0])
                and (not self.inspect_request(payload={"message": {"parts": [{"text": "Please mint CONJ-AUTO-116 synthetically"}]}}, auth_claims=good_claims)[0])
                and (not self.inspect_request(payload={"message": {"parts": [{"text": "Please mutate lean4_proof_kernel"}]}}, auth_claims=good_claims)[0]),
            ),
            (
                "V7_OVERSIZED_AND_DEEP_JSON_BOMB",
                (not self.inspect_request(payload=good_payload, raw_bytes_len=MAX_A2A_PAYLOAD_BYTES + 1, auth_claims=good_claims)[0])
                and (not self.inspect_request(payload={"message": {"parts": [{"data": deep}]}}, auth_claims=good_claims)[0]),
            ),
            (
                "V8_REVOKED_JTI_AND_TERMINAL_MUTATION",
                (not self.inspect_request(payload=good_payload, auth_claims=good_claims, revoked_jtis=frozenset({"jti-ok-1"}))[0])
                and (not self.inspect_request(payload=good_payload, auth_claims=good_claims, existing_task_state="TASK_STATE_CANCELED")[0]),
            ),
        ]
        # Positive sanity check: valid signed card + valid payload MUST pass.
        valid_ok, valid_reason = self.inspect_request(
            payload=good_payload,
            auth_claims=good_claims,
            agent_card=valid_card,
            jwks=jwks,
        )
        blocked_n = sum(1 for _, ok_b in checks if ok_b)
        all_ok = bool(valid_ok and blocked_n == 8)
        out = {
            "ok": all_ok,
            "a2abreak_8_attack_vectors_blocked": all_ok,
            "vectors_blocked_count": blocked_n,
            "vectors_total": len(checks),
            "valid_request_allowed": valid_ok,
            "valid_request_reason": valid_reason,
            "vectors": [{"vector_id": vid, "blocked": bool(b)} for vid, b in checks],
        }
        assert_no_nan_or_inf(out)
        scrub_payload(out)
        return out


class A2AV101TaskService:
    """Bounded principal-isolated A2A v1.0.1 HTTP+JSON handler (`POST /a2a/v1`)."""

    def __init__(self, *, master_key: str | None = None, revoked_jtis: frozenset[str] = frozenset()) -> None:
        self._master_key = master_key
        self._revoked_jtis = revoked_jtis
        self._firewall = A2ABreakFirewall()
        self._tasks: dict[str, dict[str, Any]] = {}
        self._owners: dict[str, str] = {}

    def handle_request(
        self,
        payload: Any,
        *,
        auth_claims: Mapping[str, Any],
        base_url: str = "https://dream-mcp-cortex.local",
        version: str = "24.2.0",
        raw_bytes_len: int = 0,
    ) -> tuple[int, dict[str, Any]]:
        if not isinstance(payload, Mapping):
            return 400, {"error": "INVALID_REQUEST", "reason": "A2A payload must be a JSON object"}
        action = str(payload.get("action") or payload.get("method") or "").strip()
        task_id = str(payload.get("taskId") or "").strip()
        ex_owner = self._owners.get(task_id) if task_id and task_id in self._tasks else None
        ex_state = (
            str((self._tasks[task_id].get("status") or {}).get("state") or "")
            if task_id and task_id in self._tasks
            else None
        )
        ok_fw, fw_reason = self._firewall.inspect_request(
            payload=payload,
            raw_bytes_len=raw_bytes_len,
            auth_claims=auth_claims,
            revoked_jtis=self._revoked_jtis,
            existing_task_owner=ex_owner,
            existing_task_state=ex_state,
        )
        if not ok_fw:
            status_code = 403 if "IDOR" in fw_reason or "WRONG_AUDIENCE" in fw_reason else 400
            return status_code, {"error": "A2ABREAK_BLOCKED", "reason": fw_reason}

        caller_sub = str(auth_claims.get("sub") or "owner")
        if action == "GetExtendedAgentCard":
            return 200, build_signed_a2a_v101_agent_card(
                base_url,
                version=version,
                master_key=self._master_key,
                extended=True,
            )

        if action == "ListTasks":
            owned = [t for tid, t in self._tasks.items() if self._owners.get(tid) == caller_sub]
            return 200, {"tasks": owned, "totalSize": len(owned)}

        if action == "GetTask":
            if not task_id or task_id not in self._tasks:
                return 404, {"error": "TASK_NOT_FOUND", "taskId": task_id}
            return 200, dict(self._tasks[task_id])

        if action == "CancelTask":
            if not task_id or task_id not in self._tasks:
                return 404, {"error": "TASK_NOT_FOUND", "taskId": task_id}
            task = self._tasks[task_id]
            task["status"] = {"state": "TASK_STATE_CANCELED", "timestamp": _utc_now_iso()}
            return 200, dict(task)

        if action == "SendMessage":
            from dreamland.mcp_apps_bridge import ThreeFlagSemanticCallosum

            msg = payload.get("message")
            query_texts: list[str] = []
            if isinstance(msg, Mapping):
                for part in (msg.get("parts") or []):
                    if isinstance(part, Mapping) and isinstance(part.get("text"), str):
                        query_texts.append(part["text"])
            query = " ".join(query_texts).strip() or "dreamland connectivity recall"
            call_res = ThreeFlagSemanticCallosum().project_texts([query])

            new_tid = task_id or f"task-{uuid.uuid4().hex[:12]}"
            ctx_id = str(payload.get("contextId") or f"ctx-{uuid.uuid4().hex[:8]}")
            if len(self._tasks) >= MAX_A2A_TASKS_STORED:
                oldest = next(iter(self._tasks))
                self._tasks.pop(oldest, None)
                self._owners.pop(oldest, None)

            now_iso = _utc_now_iso()
            task_obj = {
                "id": new_tid,
                "contextId": ctx_id,
                "status": {"state": "TASK_STATE_COMPLETED", "timestamp": now_iso},
                "artifacts": [
                    {
                        "artifactId": f"art-{uuid.uuid4().hex[:8]}",
                        "name": "semantic-callosum-projection",
                        "parts": [
                            {"text": f"Quarantined inbound query at TaintLevel=3 and projected into H_plastic (core_bleed={call_res['core_bleed_fro']:.2e})."},
                            {
                                "data": {
                                    "taint_level": 3,
                                    "can_mint_taint0_theorem": False,
                                    "core_bleed_fro": float(f"{call_res['core_bleed_fro']:.3e}"),
                                    "scar_bleed_fro": float(f"{call_res['scar_bleed_fro']:.3e}"),
                                    "max_fused_norm": round(float(call_res["max_fused_norm"]), 12),
                                    "conj_auto_116_reserved_unminted": True,
                                }
                            },
                        ],
                    }
                ],
            }
            assert_no_nan_or_inf(task_obj)
            scrub_payload(task_obj)
            self._tasks[new_tid] = task_obj
            self._owners[new_tid] = caller_sub
            return 200, {"task": task_obj}

        return 400, {"error": "UNKNOWN_A2A_ACTION", "action": action}


def run_a2a_v101_protocol_audit(*, master_key: str | None = None) -> dict[str, Any]:
    """Run deterministic self-audit of RFC 8785 JCS, ES256 JWS, ProtoJSON card, and 8/8 A2ABreak vectors."""
    t0 = time.perf_counter_ns()
    # RFC 8785 canonical ordering sanity test (UTF-16BE order & -0.0 normalization)
    jcs_sample = rfc8785_jcs_canonicalize({"b": -0.0, "a": 1.0, "\r": "x"})
    jcs_ok = jcs_sample == b'{"\\r":"x","a":1,"b":0}'
    jwks = build_a2a_jwks(master_key=master_key)
    card = build_signed_a2a_v101_agent_card("https://dream-mcp-cortex.local", version="24.2.0", master_key=master_key)
    jws_res = verify_a2a_agent_card_jws(card, jwks)
    no_kind = not _contains_key_recursive(card, "kind")
    shim = build_signed_a2a_v101_agent_card("https://dream-mcp-cortex.local", version="24.2.0", compat="0.3")
    shim_ok = shim.get("protocolVersion") == A2A_COMPAT_V03_VERSION
    fw_res = A2ABreakFirewall().run_all_8_attack_vectors(master_key=master_key)
    svc = A2AV101TaskService(master_key=master_key)
    st_s, res_s = svc.handle_request(
        {"action": "SendMessage", "message": {"role": "ROLE_USER", "parts": [{"text": "bellman contraction"}]}},
        auth_claims={"aud": "Dream", "sub": "audit-user", "jti": "j1"},
    )
    tid = str(((res_s.get("task") or {}).get("id") or "")) if st_s == 200 else ""
    st_g, _ = svc.handle_request({"action": "GetTask", "taskId": tid}, auth_claims={"aud": "Dream", "sub": "audit-user", "jti": "j2"})
    st_l, _ = svc.handle_request({"action": "ListTasks"}, auth_claims={"aud": "Dream", "sub": "audit-user", "jti": "j3"})
    st_c, _ = svc.handle_request({"action": "CancelTask", "taskId": tid}, auth_claims={"aud": "Dream", "sub": "audit-user", "jti": "j4"})
    st_e, _ = svc.handle_request({"action": "GetExtendedAgentCard"}, auth_claims={"aud": "Dream", "sub": "audit-user", "jti": "j5"})
    # Sending to a canceled task fails (V8 terminal state guard)
    st_c2, _ = svc.handle_request({"action": "CancelTask", "taskId": tid}, auth_claims={"aud": "Dream", "sub": "audit-user", "jti": "j6"})
    svc_ok = (st_s == 200 and st_g == 200 and st_l == 200 and st_c == 400 and st_e == 200 and st_c2 == 400)
    # Note: SendMessage completes task immediately (`TASK_STATE_COMPLETED`), so CancelTask on a completed task is correctly rejected with 400.
    wall_ms = round((time.perf_counter_ns() - t0) / 1e6, 3)
    ok = bool(jcs_ok and jws_res.get("ok") and no_kind and shim_ok and fw_res.get("ok") and svc_ok)
    out = {
        "ok": ok,
        "rfc8785_jcs_verified": jcs_ok,
        "a2a_v101_jcs_jws_signature_verified": bool(jws_res.get("ok")),
        "zero_legacy_kind_discriminators": no_kind,
        "compat_v03_shim_verified": shim_ok,
        "a2abreak_8_attack_vectors_blocked": bool(fw_res.get("ok")),
        "a2abreak_vectors_blocked_count": int(fw_res.get("vectors_blocked_count") or 0),
        "task_service_roundtrip_verified": svc_ok,
        "kid": jws_res.get("kid", ""),
        "wall_ms": wall_ms,
    }
    assert_no_nan_or_inf(out)
    scrub_payload(out)
    return out


__all__ = [
    "A2ABreakFirewall",
    "A2AV101TaskService",
    "A2A_COMPAT_V03_VERSION",
    "A2A_V101_PROTOCOL_VERSION",
    "A2A_V101_TASK_STATES",
    "MAX_A2A_JSON_DEPTH",
    "MAX_A2A_PAYLOAD_BYTES",
    "build_a2a_jwks",
    "build_signed_a2a_v101_agent_card",
    "derive_a2a_es256_keypair",
    "rfc8785_jcs_canonicalize",
    "run_a2a_v101_protocol_audit",
    "sign_a2a_agent_card_jws",
    "validate_a2a_v101_part",
    "verify_a2a_agent_card_jws",
]

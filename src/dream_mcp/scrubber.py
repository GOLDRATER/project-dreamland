"""Stateless secret, credential, webhook, Drive-ID, and prohibited-token scrubber."""

from __future__ import annotations

import functools as _functools
import hashlib
import os
import re
from pathlib import Path
from typing import Any


class ScrubberRejectionError(ValueError):
    """Raised when a payload violates secret or content firewall policies."""

    def __init__(self, category: str, field_path: str, detail: str) -> None:
        self.category = category
        self.field_path = field_path
        self.detail = detail
        super().__init__(f"[{category}] rejected at {field_path}: {detail}")


_STRIPE_PATTERNS = (
    (re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{10,}\b"), "Stripe API key detected"),
    (re.compile(r"\bwhsec_[A-Za-z0-9]{12,}\b"), "Stripe webhook secret detected"),
)

_API_KEY_PATTERNS = (
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "Google API key detected"),
    (re.compile(r"\bya29\.[0-9A-Za-z_-]{16,}\b"), "Google OAuth access token detected"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "GitHub token detected"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "GitHub fine-grained PAT detected"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "AWS access key detected"),
    (re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b"), "Model/provider API key detected"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "Slack token detected"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PRIVATE )?KEY-----"), "PEM private key detected"),
    (
        re.compile(
            r"(?i)\b(?:api[_-]?key|x-api-key|client[_-]?secret|secret[_-]?key|private[_-]?key)"
            r"\s*[:=]\s*[\"']?[A-Za-z0-9._~+/=-]{8,}"
        ),
        "Inline API/secret key assignment detected",
    ),
)

_AUTH_HEADER_KEY_RE = re.compile(r"(?i)^(?:x-|proxy-)?authorization$")
_AUTH_HEADER_PATTERNS = (
    (re.compile(r"(?i)\bauthorization\s*:\s*\S+"), "Authorization header detected"),
    (re.compile(r"(?i)\b(?:bearer|basic)\s+[A-Za-z0-9._~+/=-]{10,}"), "Bearer/Basic credential detected"),
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
        "Embedded JWT detected",
    ),
)

_WEBHOOK_PATTERNS = (
    (
        re.compile(r"(?i)https?://(?:[a-z0-9-]+\.)?discord(?:app)?\.com/api/webhooks/\S*"),
        "Discord webhook URL detected",
    ),
    (
        re.compile(r"(?i)https?://script\.google\.com/(?:macros|a/)\S*"),
        "Google Apps Script URL detected",
    ),
    (
        re.compile(r"(?i)https?://script\.googleusercontent\.com/\S*"),
        "Google Apps Script content URL detected",
    ),
)

_DRIVE_KEY_RE = re.compile(r"(?i)(?:^|_)(?:drive|gdoc|gsheet|gslide)_(?:file_|folder_)?id$")
_DRIVE_URL_RE = re.compile(
    r"(?i)https?://(?:drive|docs)\.google\.com/"
    r"(?:file/d/|document/d/|spreadsheets/d/|presentation/d/|drive/(?:u/\d+/)?folders/|open\?id=|uc\?id=)"
    r"[A-Za-z0-9_-]{15,}"
)
_DRIVE_TOKEN_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")
_CANDIDATE_DRIVE_1_RE = re.compile(r"(?<![A-Za-z0-9_-])1[A-Za-z0-9_-]{27,45}(?![A-Za-z0-9_-])")
_CANDIDATE_DRIVE_0B_RE = re.compile(r"(?<![A-Za-z0-9_-])0B[A-Za-z0-9_-]{23,42}(?![A-Za-z0-9_-])")
_PURE_HEX_RE = re.compile(r"^[0-9a-fA-F]+$")
_PURE_LOWER_SNAKE_RE = re.compile(r"^[a-z0-9_]+$")
_PURE_UPPER_SNAKE_RE = re.compile(r"^[A-Z0-9_]+$")

_WAGERING_PATTERNS = (
    (
        re.compile(
            r"(?i)\b(?:"
            r"draftkings|fanduel|betmgm|caesars|espnbet|bet365|betrivers|"
            r"fanatics\s+sportsbook|hard\s*rock\s*bet|circa\s+sports|pinnacle\s+sports|"
            r"kalshi|novig|prophetx|polymarket|the-odds-api|odds[_-]?api"
            r")\b"
        ),
        "Prohibited sportsbook, prediction-market, or odds-API identifier detected",
    ),
    (
        re.compile(
            r"(?i)\b(?:"
            r"sportsbooks?|wagers?|wagering|parlays?|same[-_\s]game[-_\s]parlays?|sgp|"
            r"moneylines?|point[-_\s]spreads?|run[-_\s]lines?|puck[-_\s]lines?|over/under|"
            r"vigorish|kelly[-_\s](?:criterion|fraction|stake|bet|sizing)|bankrolls?|"
            r"bet[-_\s]slips?|bonus[-_\s]bets?|profit[-_\s]boosts?|no[-_\s]sweat[-_\s]bets?|"
            r"free[-_\s]bets?|odds[-_\s]boosts?|infoclv|clv|closing[-_\s]line[-_\s]value|"
            r"bookmakers?|handicapping|gambling|bettors?|promo[-_\s]arbitrage|wager[-_\s]ledger"
            r")\b"
        ),
        "Prohibited wagering token detected",
    ),
)

_WAGERING_0_SINGLE_STEMS = (
    "draftkings", "fanduel", "betmgm", "caesars", "espnbet", "bet365",
    "betrivers", "sportsbook", "kalshi", "novig", "prophetx", "polymarket",
)
_WAGERING_1_SINGLE_STEMS = (
    "sportsbook", "wager", "parlay", "moneyline", "puck",
    "over/under", "vigorish", "bankroll", "bookmaker",
    "handicapping", "gambling", "bettor",
)
_CLV_SGP_LOWER_RE = re.compile(r"\b(?:sgp|infoclv|clv)\b")
_API_KEY_CASE_HINTS = (
    "AIza", "ya29.", "ghp_", "gho_", "ghu_", "ghs_", "ghr_",
    "github_pat_", "AKIA", "ASIA", "xox", "-----BEGIN ",
)
_AUTH_HEADER_0_LOWER_RE = re.compile(r"\bauthorization\s*:\s*\S+")
_AUTH_HEADER_1_LOWER_RE = re.compile(r"\b(?:bearer|basic)\s+[a-z0-9._~+/=-]{10,}")
_BET_PHRASES_LOWER_RE = re.compile(
    r"\b(?:bet[-_\s]slips?|bonus[-_\s]bets?|no[-_\s]sweat[-_\s]bets?|free[-_\s]bets?)\b"
)


def _has_standalone_sk_prefix(text: str) -> bool:
    pos = text.find("sk-")
    while pos != -1:
        if pos == 0 or (not text[pos - 1].isalnum() and text[pos - 1] != "_"):
            return True
        pos = text.find("sk-", pos + 3)
    return False


_API_KEY_ASSIGN_STEMS = (
    "api_key", "api-key", "apikey", "x-api-key",
    "client_secret", "client-secret", "clientsecret",
    "secret_key", "secret-key", "secretkey",
    "private_key", "private-key", "privatekey",
)
_API_KEY_ASSIGN_LOWER_RE = re.compile(
    r"\b(?:api[_-]?key|x-api-key|client[_-]?secret|secret[_-]?key|private[_-]?key)"
    r"\s*[:=]\s*[\"']?[a-z0-9._~+/=-]{8,}"
)
_WAGERING_0_LOWER_RE = re.compile(
    r"\b(?:"
    r"draftkings|fanduel|betmgm|caesars|espnbet|bet365|betrivers|"
    r"fanatics\s+sportsbook|hard\s*rock\s*bet|circa\s+sports|pinnacle\s+sports|"
    r"kalshi|novig|prophetx|polymarket|the-odds-api|odds[_-]?api"
    r")\b"
)
_WAGERING_1_LOWER_RE = re.compile(
    r"\b(?:"
    r"sportsbooks?|wagers?|wagering|parlays?|same[-_\s]game[-_\s]parlays?|sgp|"
    r"moneylines?|point[-_\s]spreads?|run[-_\s]lines?|puck[-_\s]lines?|over/under|"
    r"vigorish|kelly[-_\s](?:criterion|fraction|stake|bet|sizing)|bankrolls?|"
    r"bet[-_\s]slips?|bonus[-_\s]bets?|profit[-_\s]boosts?|no[-_\s]sweat[-_\s]bets?|"
    r"free[-_\s]bets?|odds[-_\s]boosts?|infoclv|clv|closing[-_\s]line[-_\s]value|"
    r"bookmakers?|handicapping|gambling|bettors?|promo[-_\s]arbitrage|wager[-_\s]ledger"
    r")\b"
)
_WAGERING_1_COMPOUND_LOWER_RE = re.compile(
    r"\b(?:"
    r"same[-_\s]game[-_\s]parlays?|point[-_\s]spreads?|run[-_\s]lines?|"
    r"kelly[-_\s](?:criterion|fraction|stake|bet|sizing)|"
    r"profit[-_\s]boosts?|odds[-_\s]boosts?|closing[-_\s]line[-_\s]value|"
    r"promo[-_\s]arbitrage|wager[-_\s]ledger"
    r")\b"
)


def _looks_like_drive_id(token: str) -> bool:
    """Detect raw Google Drive v2/v3 file or folder IDs without tripping on normal identifiers."""
    if token.startswith("WO-"):
        return False
    if _PURE_HEX_RE.match(token) or _PURE_LOWER_SNAKE_RE.match(token) or _PURE_UPPER_SNAKE_RE.match(token):
        return False

    length = len(token)
    if token.startswith("1") and 28 <= length <= 46:
        pass
    elif token.startswith("0B") and 25 <= length <= 44:
        pass
    else:
        return False

    has_upper = any("A" <= ch <= "Z" for ch in token)
    has_lower = any("a" <= ch <= "z" for ch in token)
    has_digit = any("0" <= ch <= "9" for ch in token)
    return has_upper and has_lower and has_digit


def _scan_text_violation(text: str) -> tuple[str, str] | None:
    """Uncached security scan returning (category, detail) or None."""
    if len(text) < 3:
        return None
    if (
        "sk_live_" in text
        or "rk_live_" in text
        or "pk_live_" in text
        or "sk_test_" in text
        or "rk_test_" in text
        or "pk_test_" in text
        or "whsec_" in text
    ):
        for regex, detail in _STRIPE_PATTERNS:
            if regex.search(text):
                return ("STRIPE_KEY", detail)

    tl = text.lower()
    if any(h in text for h in _API_KEY_CASE_HINTS):
        if "AIza" in text and _API_KEY_PATTERNS[0][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[0][1])
        if "ya29." in text and _API_KEY_PATTERNS[1][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[1][1])
        if ("ghp_" in text or "gho_" in text or "ghu_" in text or "ghs_" in text or "ghr_" in text) and _API_KEY_PATTERNS[2][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[2][1])
        if "github_pat_" in text and _API_KEY_PATTERNS[3][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[3][1])
        if ("AKIA" in text or "ASIA" in text) and _API_KEY_PATTERNS[4][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[4][1])
        if "xox" in text and _API_KEY_PATTERNS[6][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[6][1])
        if "-----BEGIN " in text and _API_KEY_PATTERNS[7][0].search(text):
            return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[7][1])
    if _has_standalone_sk_prefix(text) and _API_KEY_PATTERNS[5][0].search(text):
        return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[5][1])
    if any(s in tl for s in _API_KEY_ASSIGN_STEMS) and _API_KEY_ASSIGN_LOWER_RE.search(tl):
        return ("API_KEY_OR_SECRET", _API_KEY_PATTERNS[8][1])

    if "authorization" in tl and _AUTH_HEADER_0_LOWER_RE.search(tl):
        return ("AUTHORIZATION_HEADER", _AUTH_HEADER_PATTERNS[0][1])
    if ("bearer" in tl or "basic" in tl) and _AUTH_HEADER_1_LOWER_RE.search(tl):
        return ("AUTHORIZATION_HEADER", _AUTH_HEADER_PATTERNS[1][1])
    if "eyJ" in text and _AUTH_HEADER_PATTERNS[2][0].search(text):
        return ("AUTHORIZATION_HEADER", _AUTH_HEADER_PATTERNS[2][1])

    if "http" in tl:
        if "discord" in tl and _WEBHOOK_PATTERNS[0][0].search(text):
            return ("WEBHOOK_OR_APPS_SCRIPT_URL", _WEBHOOK_PATTERNS[0][1])
        if "script.google" in tl:
            for regex, detail in _WEBHOOK_PATTERNS[1:]:
                if regex.search(text):
                    return ("WEBHOOK_OR_APPS_SCRIPT_URL", detail)
        if ("drive.google.com/" in tl or "docs.google.com/" in tl) and _DRIVE_URL_RE.search(text):
            return ("RAW_GOOGLE_DRIVE_ID", "Raw Google Drive/Docs URL detected")

    if "1" in text:
        for match in _CANDIDATE_DRIVE_1_RE.finditer(text):
            s_i, e_i = match.start(), match.end()
            if (s_i == 0 or text[s_i - 1] not in _DRIVE_TOKEN_CHARS) and (
                e_i == len(text) or text[e_i] not in _DRIVE_TOKEN_CHARS
            ):
                if _looks_like_drive_id(match.group(0)):
                    return ("RAW_GOOGLE_DRIVE_ID", "Raw Google Drive ID token detected")
    if "0B" in text:
        for match in _CANDIDATE_DRIVE_0B_RE.finditer(text):
            s_i, e_i = match.start(), match.end()
            if (s_i == 0 or text[s_i - 1] not in _DRIVE_TOKEN_CHARS) and (
                e_i == len(text) or text[e_i] not in _DRIVE_TOKEN_CHARS
            ):
                if _looks_like_drive_id(match.group(0)):
                    return ("RAW_GOOGLE_DRIVE_ID", "Raw Google Drive ID token detected")

    if (
        any(s in tl for s in _WAGERING_0_SINGLE_STEMS)
        or ("rock" in tl and "bet" in tl)
        or ("circa" in tl and "sports" in tl)
        or ("pinnacle" in tl and "sports" in tl)
        or ("odds" in tl and "api" in tl)
    ):
        if _WAGERING_0_LOWER_RE.search(tl):
            return ("SPORTSBOOK_OR_WAGERING_TOKEN", _WAGERING_PATTERNS[0][1])
    if ("sgp" in tl or "clv" in tl) and _CLV_SGP_LOWER_RE.search(tl):
        return ("SPORTSBOOK_OR_WAGERING_TOKEN", _WAGERING_PATTERNS[1][1])
    if ("bet-" in tl or "bet_" in tl or "bet " in tl or "bets" in tl) and ("free" in tl or "bonus" in tl or "slip" in tl or "sweat" in tl):
        if _BET_PHRASES_LOWER_RE.search(tl):
            return ("SPORTSBOOK_OR_WAGERING_TOKEN", _WAGERING_PATTERNS[1][1])
    if any(s in tl for s in _WAGERING_1_SINGLE_STEMS) and _WAGERING_1_LOWER_RE.search(tl):
        return ("SPORTSBOOK_OR_WAGERING_TOKEN", _WAGERING_PATTERNS[1][1])
    if (
        ("same" in tl and "parlay" in tl)
        or ("point" in tl and "spread" in tl and ("point-spread" in tl or "point_spread" in tl or "point spread" in tl))
        or ("run-line" in tl or "run_line" in tl or "run line" in tl)
        or ("closing" in tl and "line" in tl and "value" in tl)
        or ("kelly" in tl and ("criterion" in tl or "fraction" in tl or "stake" in tl or "bet" in tl or "sizing" in tl))
        or ("boost" in tl and ("profit" in tl or "odds" in tl))
        or ("arbitrage" in tl and "promo" in tl)
        or ("wager" in tl and "ledger" in tl)
    ):
        if _WAGERING_1_COMPOUND_LOWER_RE.search(tl):
            return ("SPORTSBOOK_OR_WAGERING_TOKEN", _WAGERING_PATTERNS[1][1])
    return None


@_functools.lru_cache(maxsize=32768)
def _find_short_text_violation(text: str) -> tuple[str, str] | None:
    return _scan_text_violation(text)


def _find_text_violation(text: str) -> tuple[str, str] | None:
    if len(text) <= 16384:
        return _find_short_text_violation(text)
    return _scan_text_violation(text)


_CLEAN_DICT_KEYS: set[str] = set()
_CLEAN_SHORT_TEXTS: set[str] = set()
_CLEAN_LARGE_DIGESTS: set[tuple[int, bytes]] = set()
_DISK_DIGESTS_LOADED_FROM: str = ""
_DISK_DIGESTS_FILENAME = "clean_large_scrubber_digests_v1.txt"


def _ensure_disk_clean_digests_loaded() -> str:
    global _DISK_DIGESTS_LOADED_FROM
    cache_dir = os.environ.get("DREAMLAND_MERKLE_CACHE_DIR", "").strip()
    if not cache_dir or not Path(cache_dir).is_dir():
        return ""
    if _DISK_DIGESTS_LOADED_FROM != cache_dir:
        _DISK_DIGESTS_LOADED_FROM = cache_dir
        digest_file = Path(cache_dir) / _DISK_DIGESTS_FILENAME
        if digest_file.exists():
            try:
                for line in digest_file.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line or ":" not in line:
                        continue
                    n_s, hx = line.split(":", 1)
                    if n_s.isdigit() and len(hx) == 64:
                        _CLEAN_LARGE_DIGESTS.add((int(n_s), bytes.fromhex(hx)))
            except (OSError, ValueError):
                pass
    return cache_dir


def _disk_clean_digest_hit(sig: tuple[int, bytes]) -> bool:
    if sig in _CLEAN_LARGE_DIGESTS:
        return True
    if not _ensure_disk_clean_digests_loaded():
        return False
    return sig in _CLEAN_LARGE_DIGESTS


def _disk_clean_digest_record(sig: tuple[int, bytes]) -> None:
    cache_dir = _ensure_disk_clean_digests_loaded()
    if not cache_dir:
        return
    try:
        with (Path(cache_dir) / _DISK_DIGESTS_FILENAME).open("a", encoding="utf-8") as fh:
            fh.write(f"{sig[0]}:{sig[1].hex()}\n")
    except OSError:
        pass


def _is_str_clean(text: str) -> bool:
    n = len(text)
    if n <= 16384:
        if text in _CLEAN_SHORT_TEXTS:
            return True
        if _find_short_text_violation(text) is not None:
            return False
        if len(_CLEAN_SHORT_TEXTS) > 32768:
            _CLEAN_SHORT_TEXTS.clear()
        _CLEAN_SHORT_TEXTS.add(text)
        return True
    sig = (n, hashlib.sha256(text.encode("utf-8")).digest())
    if _disk_clean_digest_hit(sig):
        return True
    if _scan_text_violation(text) is not None:
        return False
    if len(_CLEAN_LARGE_DIGESTS) > 2048:
        _CLEAN_LARGE_DIGESTS.clear()
    _CLEAN_LARGE_DIGESTS.add(sig)
    _disk_clean_digest_record(sig)
    return True


def _is_payload_clean(value: Any) -> bool:
    tv = type(value)
    if tv is int or tv is float or tv is bool or value is None:
        return True
    if tv is str:
        return _is_str_clean(value)
    if tv is dict or isinstance(value, dict):
        clean_keys = _CLEAN_DICT_KEYS
        for key, item in value.items():
            if type(key) is str:
                if key not in clean_keys:
                    if _AUTH_HEADER_KEY_RE.match(key) or _DRIVE_KEY_RE.match(key):
                        return False
                    if _find_text_violation(key) is not None:
                        return False
                    if len(clean_keys) > 8192:
                        clean_keys.clear()
                    clean_keys.add(key)
            elif isinstance(key, str):
                if _AUTH_HEADER_KEY_RE.match(key) or _DRIVE_KEY_RE.match(key):
                    return False
                if _find_text_violation(key) is not None:
                    return False
            ti = type(item)
            if ti is int or ti is float or ti is bool or item is None:
                continue
            if ti is str:
                if not _is_str_clean(item):
                    return False
                continue
            if not _is_payload_clean(item):
                return False
        return True
    if tv is list or tv is tuple or isinstance(value, (list, tuple)):
        for item in value:
            ti = type(item)
            if ti is int or ti is float or ti is bool or item is None:
                continue
            if ti is str:
                if not _is_str_clean(item):
                    return False
                continue
            if not _is_payload_clean(item):
                return False
        return True
    if isinstance(value, str):
        return _find_text_violation(value) is None
    return True


def scrub_text(text: str, field_path: str = "$") -> None:
    """Scan a single string for all prohibited secret/token categories."""
    n = len(text)
    if n <= 16384:
        if text in _CLEAN_SHORT_TEXTS:
            return
        hit = _find_short_text_violation(text)
        if hit is not None:
            raise ScrubberRejectionError(hit[0], field_path, hit[1])
        if len(_CLEAN_SHORT_TEXTS) > 32768:
            _CLEAN_SHORT_TEXTS.clear()
        _CLEAN_SHORT_TEXTS.add(text)
        return
    sig = (n, hashlib.sha256(text.encode("utf-8")).digest())
    if _disk_clean_digest_hit(sig):
        return
    hit = _scan_text_violation(text)
    if hit is not None:
        raise ScrubberRejectionError(hit[0], field_path, hit[1])
    if len(_CLEAN_LARGE_DIGESTS) > 2048:
        _CLEAN_LARGE_DIGESTS.clear()
    _CLEAN_LARGE_DIGESTS.add(sig)
    _disk_clean_digest_record(sig)


def scrub_payload(value: Any, path: str = "$") -> None:
    """Recursively scan dict keys and string values against firewall rules."""
    if _is_payload_clean(value):
        return
    tv = type(value)
    if tv is int or tv is float or tv is bool or value is None:
        return
    if tv is str:
        scrub_text(value, path)
        return
    if tv is dict or isinstance(value, dict):
        clean_keys = _CLEAN_DICT_KEYS
        clean_short = _CLEAN_SHORT_TEXTS
        for key, item in value.items():
            if type(key) is str:
                if key not in clean_keys:
                    key_path = f"{path}.{key}"
                    if _AUTH_HEADER_KEY_RE.match(key):
                        raise ScrubberRejectionError(
                            "AUTHORIZATION_HEADER",
                            key_path,
                            "Authorization header key is prohibited",
                        )
                    if _DRIVE_KEY_RE.match(key):
                        raise ScrubberRejectionError(
                            "RAW_GOOGLE_DRIVE_ID",
                            key_path,
                            "Raw Google Drive identifier key is prohibited",
                        )
                    scrub_text(key, f"{key_path}<key>")
                    if len(clean_keys) > 8192:
                        clean_keys.clear()
                    clean_keys.add(key)
            elif isinstance(key, str):
                key_path = f"{path}.{key}"
                if _AUTH_HEADER_KEY_RE.match(key):
                    raise ScrubberRejectionError(
                        "AUTHORIZATION_HEADER",
                        key_path,
                        "Authorization header key is prohibited",
                    )
                if _DRIVE_KEY_RE.match(key):
                    raise ScrubberRejectionError(
                        "RAW_GOOGLE_DRIVE_ID",
                        key_path,
                        "Raw Google Drive identifier key is prohibited",
                    )
                scrub_text(key, f"{key_path}<key>")
            ti = type(item)
            if ti is int or ti is float or ti is bool or item is None:
                continue
            if ti is str:
                if len(item) <= 256 and item in clean_short:
                    continue
                scrub_text(item, f"{path}.{key}")
                continue
            scrub_payload(item, f"{path}.{key}")
        return
    if tv is list or tv is tuple or isinstance(value, (list, tuple)):
        clean_short = _CLEAN_SHORT_TEXTS
        for idx, item in enumerate(value):
            ti = type(item)
            if ti is int or ti is float or ti is bool or item is None:
                continue
            if ti is str:
                if len(item) <= 256 and item in clean_short:
                    continue
                scrub_text(item, f"{path}[{idx}]")
                continue
            scrub_payload(item, f"{path}[{idx}]")
        return
    if isinstance(value, str):
        scrub_text(value, path)

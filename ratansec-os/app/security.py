"""Security layer — auth, scope (target allowlist), rate limiting.

Yeh module ensure karta hai ki:
  1. Dashboard/API sirf authenticated user use kar sake (APP_PASSWORD).
  2. Sirf allowed targets scan ho sakein (ALLOWED_TARGETS scope).
  3. Cloud metadata IPs (169.254.x.x etc.) kabhi scan na hon.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import os
import secrets
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from . import audit
from .config import ALWAYS_BLOCKED_NETWORKS, BLOCKED_HOSTS, LOCAL_HOSTS, settings

SESSION_COOKIE = "rs_session"
_TOKEN_SALT = "ratansec-os-session-v2"
_SESSION_TTL_SECONDS = int(os.environ.get("SESSION_TTL_SECONDS", str(7 * 86400)) or 7 * 86400)
_MAX_REVOKED_TOKENS = 4096
_MAX_RATE_KEYS = 4096
_REVOKED_TOKENS: OrderedDict[str, float] = OrderedDict()
_REVOKED_LOCK = threading.Lock()


def trust_proxy() -> bool:
    return os.environ.get("TRUST_PROXY", "").strip().lower() in ("1", "true", "yes", "on")


def _safe_eq(a: str, b: str) -> bool:
    return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))

# Characters jo target/args me allowed nahi (argv-only execution hai, phir bhi
# defence-in-depth + accidental mess rokne ke liye).
_FORBIDDEN_CHARS = set(";|&$`\"'<>\n\r\t\x00 ")


# --------------------------------------------------------------------------
# Target parsing
# --------------------------------------------------------------------------
@dataclass
class ParsedTarget:
    raw: str
    host: str
    url: str
    is_url: bool
    is_cidr: bool = False
    port: int | None = None


def parse_target(raw: str) -> ParsedTarget:
    """Target ko host + url me tod do. Raise: ValueError (invalid hua to)."""
    value = (raw or "").strip()
    if not value:
        raise ValueError("Target khali hai.")
    if len(value) > 255:
        raise ValueError("Target bahut lamba hai (max 255 chars).")
    if value.startswith("-"):
        raise ValueError("Target '-' se shuru nahi ho sakta.")
    bad = sorted(set(value) & _FORBIDDEN_CHARS)
    if bad:
        raise ValueError(f"Target me ye characters allowed nahi: {' '.join(bad)}")

    # CIDR? (jaise 10.0.0.0/24)
    if "/" in value and "://" not in value:
        try:
            ipaddress.ip_network(value, strict=False)
            host_only = value.split("/", 1)[0]
            return ParsedTarget(raw=value, host=host_only, url="", is_url=False, is_cidr=True)
        except ValueError:
            pass

    is_url = value.startswith(("http://", "https://"))
    parts = urlsplit(value if is_url else f"//{value}")
    host = parts.hostname
    if not host:
        raise ValueError("Target se host nikal nahi paya. Example: example.com ya https://example.com")
    if host not in LOCAL_HOSTS:
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if "." not in host or host.startswith(".") or host.endswith("."):
                raise ValueError("Invalid hostname lag raha hai. Example: example.com")
    scheme = parts.scheme if is_url else "https"
    netloc = f"[{host}]" if ":" in host else host  # IPv6 brackets
    if parts.port:
        netloc = f"{netloc}:{parts.port}"

    if is_url:
        url = f"{scheme}://{netloc}"
    elif parts.port and parts.port not in (80, 443):
        url = f"http://{netloc}"
    elif parts.port:
        url = f"https://{netloc}"
    else:
        url = f"https://{host}"
    return ParsedTarget(raw=value, host=host, url=url, is_url=is_url, port=parts.port)


# --------------------------------------------------------------------------
# Scope (allowlist) check
# --------------------------------------------------------------------------
@dataclass
class ScopeResult:
    allowed: bool
    host: str
    url: str
    reason: str
    in_scope: bool          # True = explicitly allowlisted
    local: bool = False


def _unwrap_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address):
    mapped = getattr(ip, "ipv4_mapped", None)
    return mapped if mapped is not None else ip


def _unwrap_network(net: ipaddress.IPv4Network | ipaddress.IPv6Network):
    if net.version == 6 and net.network_address.ipv4_mapped is not None and net.prefixlen >= 96:
        return ipaddress.ip_network(f"{net.network_address.ipv4_mapped}/{net.prefixlen - 96}", strict=False)
    return net


def _ip_in_blocked_networks(host_or_cidr: str) -> bool:
    candidate = (host_or_cidr or "").strip().strip("[]")
    if not candidate:
        return False
    if "/" in candidate:
        try:
            net = _unwrap_network(ipaddress.ip_network(candidate, strict=False))
        except ValueError:
            return False
        for blocked_raw in ALWAYS_BLOCKED_NETWORKS:
            try:
                bnet = ipaddress.ip_network(blocked_raw, strict=False)
                if net.version == bnet.version and net.overlaps(bnet):
                    return True
            except ValueError:
                continue
        return False
    try:
        ip = _unwrap_ip(ipaddress.ip_address(candidate))
    except ValueError:
        return False
    for blocked_raw in ALWAYS_BLOCKED_NETWORKS:
        try:
            bnet = ipaddress.ip_network(blocked_raw, strict=False)
            if ip.version == bnet.version and ip in bnet:
                return True
        except ValueError:
            continue
    return False


def _entry_matches(host: str, entry: str) -> bool:
    entry = entry.strip().lower()
    if not entry:
        return False
    if entry == "*":
        return True
    if entry.startswith("*."):
        suffix = entry[2:]
        return host.endswith("." + suffix) or host == suffix
    if "/" in entry:  # CIDR entry
        try:
            net = _unwrap_network(ipaddress.ip_network(entry, strict=False))
            if "/" in host:
                tnet = _unwrap_network(ipaddress.ip_network(host, strict=False))
                return tnet.version == net.version and tnet.subnet_of(net)
            ip = _unwrap_ip(ipaddress.ip_address(host))
            return ip.version == net.version and ip in net
        except ValueError:
            return False
    if host == entry:
        return True
    # Domain entry -> subdomains bhi allow (example.com => a.example.com)
    if "." in entry and host.endswith("." + entry):
        return True
    return False


def check_target(raw: str, *, source: str = "scan") -> ScopeResult:
    """Target ko validate + scope check karo. ValueError ya ValueError-like raise karta hai."""
    parsed = parse_target(raw)
    host = parsed.host.lower()
    block_candidate = parsed.raw.lower() if parsed.is_cidr else host

    # 1) Hard blocks — hamesha (unwraps ipv4-mapped + checks CIDR overlaps)
    if host in BLOCKED_HOSTS or _ip_in_blocked_networks(block_candidate):
        raise ValueError(
            "Yeh target hard-blocked hai (cloud metadata / link-local / reserved IP or CIDR). "
            "Security ke liye ise scan nahi kiya ja sakta."
        )

    # 2) Local targets
    if host in LOCAL_HOSTS:
        if settings.allow_local_targets:
            return ScopeResult(True, host, parsed.url, "Local target — ALLOW_LOCAL_TARGETS=1", True, local=True)
        raise ValueError("Local targets disabled hain (ALLOW_LOCAL_TARGETS=0).")

    # 3) Explicit allowlist
    if settings.allowed_targets:
        match_target = parsed.raw.lower() if parsed.is_cidr else host
        for entry in settings.allowed_targets:
            if _entry_matches(match_target, entry):
                return ScopeResult(True, host, parsed.url, f"Scope me hai ({entry})", True)
        if settings.allow_scope_override and source in ("ui", "cli"):
            return ScopeResult(True, host, parsed.url, "Scope override (authenticated user)", False)
        raise ValueError(
            f"'{host}' scope me nahi hai. ALLOWED_TARGETS env me add karo "
            f"(abhi: {', '.join(settings.allowed_targets)}). Sirf authorized targets scan karo!"
        )

    # 4) Koi allowlist nahi
    if settings.allow_any_target:
        return ScopeResult(True, host, parsed.url, "Scope allowlist set nahi — ALLOW_ANY_TARGET=1", False)
    raise ValueError(
        "Target allowed nahi: ALLOWED_TARGETS set nahi hai aur ALLOW_ANY_TARGET=0 hai. "
        "Pehle scope define karo."
    )


# --------------------------------------------------------------------------
# Auth (expiring nonce-tagged HMAC sessions + bounded revocation)
# --------------------------------------------------------------------------
def _prune_revoked_locked(now: float) -> None:
    expired = [k for k, exp in _REVOKED_TOKENS.items() if exp <= now]
    for k in expired:
        _REVOKED_TOKENS.pop(k, None)
    while len(_REVOKED_TOKENS) > _MAX_REVOKED_TOKENS:
        _REVOKED_TOKENS.popitem(last=False)


def _sign_session(exp: int, nonce: str) -> str:
    msg = f"{_TOKEN_SALT}:{exp}.{nonce}".encode("utf-8")
    return hmac.new(settings.app_password.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _session_token() -> str:
    if not settings.app_password:
        raise ValueError("APP_PASSWORD not configured")
    exp = int(time.time()) + max(60, _SESSION_TTL_SECONDS)
    nonce = secrets.token_hex(16)
    sig = _sign_session(exp, nonce)
    return f"{exp}.{nonce}.{sig}"


def verify_session_token(token: str) -> bool:
    if not settings.app_password or not token:
        return False
    parts = token.split(".")
    if len(parts) != 3:
        return False
    exp_s, nonce, sig = parts
    if not exp_s.isdigit() or not nonce or not sig:
        return False
    exp = int(exp_s)
    now = time.time()
    if exp <= now:
        return False
    expected = _sign_session(exp, nonce)
    if not _safe_eq(sig, expected):
        return False
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _REVOKED_LOCK:
        _prune_revoked_locked(now)
        if digest in _REVOKED_TOKENS:
            return False
    return True


def revoke_session_token(token: str) -> None:
    if not token:
        return
    parts = token.split(".")
    exp = int(parts[0]) if len(parts) == 3 and parts[0].isdigit() else int(time.time()) + _SESSION_TTL_SECONDS
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = time.time()
    with _REVOKED_LOCK:
        _prune_revoked_locked(now)
        _REVOKED_TOKENS[digest] = float(exp)
        _REVOKED_TOKENS.move_to_end(digest)
        while len(_REVOKED_TOKENS) > _MAX_REVOKED_TOKENS:
            _REVOKED_TOKENS.popitem(last=False)


def check_password(candidate: str) -> bool:
    if not settings.app_password:
        return True
    return _safe_eq(candidate or "", settings.app_password)


def session_cookie_value() -> str:
    return _session_token()


def is_https_request(request: Request) -> bool:
    if request.url.scheme == "https":
        return True
    if trust_proxy():
        proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        return proto == "https"
    return False


def _bearer_ok(request: Request) -> bool:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return False
    token = header.split(" ", 1)[1].strip()
    if not settings.app_password:
        return True
    return _safe_eq(token, settings.app_password) or verify_session_token(token)


def is_authenticated(request: Request) -> bool:
    if not settings.app_password:
        return True  # insecure mode — local dev ke liye
    if _bearer_ok(request):
        return True
    cookie = request.cookies.get(SESSION_COOKIE, "")
    return bool(cookie) and verify_session_token(cookie)


def require_auth(request: Request) -> str:
    """FastAPI dependency. Returns actor id (ip)."""
    if not is_authenticated(request):
        raise HTTPException(status_code=401, detail="Login zaroori hai (APP_PASSWORD).")
    return client_ip(request)


def client_ip(request: Request) -> str:
    if trust_proxy():
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# --------------------------------------------------------------------------
# Rate limiting (in-memory, bounded LRU per key)
# --------------------------------------------------------------------------
class RateLimiter:
    def __init__(self, max_keys: int = _MAX_RATE_KEYS) -> None:
        self._max_keys = max(1, max_keys)
        self._hits: OrderedDict[str, list[float]] = OrderedDict()
        self._lock = threading.Lock()

    def allow(self, key: str, max_events: int, window_seconds: int) -> bool:
        now = time.time()
        with self._lock:
            existing = self._hits.get(key)
            hits = [t for t in existing if now - t < window_seconds] if existing else []
            if len(hits) >= max_events:
                self._hits[key] = hits
                self._hits.move_to_end(key)
                return False
            hits.append(now)
            self._hits[key] = hits
            self._hits.move_to_end(key)
            while len(self._hits) > self._max_keys:
                self._hits.popitem(last=False)
            return True


limiter = RateLimiter()

# Global scan concurrency (free tier friendly)
scan_semaphore = threading.Semaphore(max(1, settings.max_concurrent_scans))


def enforce_rate(key: str, max_events: int, window_seconds: int, message: str) -> None:
    if not limiter.allow(key, max_events, window_seconds):
        raise HTTPException(status_code=429, detail=message)


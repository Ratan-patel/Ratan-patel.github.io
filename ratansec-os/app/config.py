"""RatanSec OS — central configuration.

Sab kuch environment variables se control hota hai. Local development ke liye
project root me `.env` file rakh sakte ho (dekho `.env.example`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

APP_NAME = "RatanSec OS"
APP_TAGLINE = "AI pentest environment — Kali tools + AI copilot"
VERSION = "1.0.0"

# Security ke liye: yeh hosts kabhi scan nahi honge (cloud metadata / SSRF abuse).
BLOCKED_HOSTS = {
    "169.254.169.254",          # AWS/GCP/Azure metadata
    "169.254.170.2",            # ECS task metadata
    "100.100.100.200",          # Alibaba metadata
    "metadata.google.internal",
    "metadata",
}
ALWAYS_BLOCKED_NETWORKS = (
    "169.254.0.0/16",  # link-local + cloud metadata
    "100.64.0.0/10",   # CGNAT (incl. Alibaba metadata 100.100.100.200)
    "0.0.0.0/8",       # unspecified / "this host"
    "224.0.0.0/4",     # IPv4 multicast
    "240.0.0.0/4",     # IPv4 reserved
    "fe80::/10",       # IPv6 link-local
    "ff00::/8",        # IPv6 multicast
    "::/128",          # IPv6 unspecified
)
PRIVATE_NETWORKS = (
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "127.0.0.0/8",
    "::1/128",
    "fc00::/7",
)
BLOCKED_NETWORKS = ALWAYS_BLOCKED_NETWORKS

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "host.docker.internal"}


def _load_dotenv() -> None:
    """Chhota .env loader (koi dependency nahi)."""
    here = Path(__file__).resolve().parent.parent
    for candidate in (Path.cwd() / ".env", here / ".env"):
        if not candidate.is_file():
            continue
        try:
            for line in candidate.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key:
                    os.environ.setdefault(key, value)
        except OSError:
            pass
        break


_load_dotenv()


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name)
    if not raw:
        return default
    return raw.lower() in ("1", "true", "yes", "on", "y")


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def _env_list(name: str) -> list[str]:
    raw = _env(name)
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


POLLINATIONS_FREE_BASE_URL = "https://text.pollinations.ai/openai/v1"
POLLINATIONS_FREE_MODEL = "openai"
LLM7_FREE_BASE_URL = "https://api.llm7.io/v1"
LLM7_FREE_MODEL = "gpt-oss:20b"

_PROVIDER_DEFAULTS = (
    ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "openrouter/free"),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    ("CEREBRAS_API_KEY", "https://api.cerebras.ai/v1", "gpt-oss-120b"),
    ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-3.5-flash-lite"),
    ("DEEPSEEK_API_KEY", "https://api.deepseek.com/v1", "deepseek-chat"),
    ("OPENAI_API_KEY", "https://api.openai.com/v1", "gpt-4o-mini"),
    ("HF_TOKEN", "https://router.huggingface.co/v1", "openai/gpt-oss-120b:fastest"),
    ("HUGGINGFACE_TOKEN", "https://router.huggingface.co/v1", "openai/gpt-oss-120b:fastest"),
    ("POLLINATIONS_API_KEY", "https://gen.pollinations.ai/v1", "openai/gpt-5.4-nano"),
)


def detect_ai_provider() -> tuple[str, str, str, str]:
    """Return (api_key, source, default_base_url, default_model)."""
    for env_name, default_base, default_model in _PROVIDER_DEFAULTS:
        val = _env(env_name)
        if val:
            return val, env_name, default_base, default_model
    if _env_bool("FREE_AI_FALLBACK", True):
        return "", "POLLINATIONS_FREE", POLLINATIONS_FREE_BASE_URL, POLLINATIONS_FREE_MODEL
    return "", "", "https://openrouter.ai/api/v1", "openrouter/free"


def provider_chain(
    *,
    primary_base: str = "",
    primary_model: str = "",
    primary_key: str = "",
    primary_source: str = "",
    include_free: bool = True,
) -> list[dict]:
    """Ordered failover list of configured providers + keyless free fallbacks."""
    chain: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(name: str, base_url: str, model: str, api_key: str, is_public: bool) -> None:
        base = base_url.rstrip("/")
        if not base or (base, model) in seen:
            return
        seen.add((base, model))
        chain.append({"name": name, "base_url": base, "model": model, "api_key": api_key, "is_public": is_public})

    if primary_key and primary_base:
        add(primary_source or "PRIMARY", primary_base, primary_model or "openrouter/free", primary_key, False)
    for env_name, default_base, default_model in _PROVIDER_DEFAULTS:
        val = _env(env_name)
        if val:
            add(env_name, default_base, default_model, val, False)
    if include_free and _env_bool("FREE_AI_FALLBACK", True):
        add("POLLINATIONS_FREE", POLLINATIONS_FREE_BASE_URL, POLLINATIONS_FREE_MODEL, "", True)
        add("LLM7_FREE", LLM7_FREE_BASE_URL, LLM7_FREE_MODEL, "", True)
    return chain


@dataclass(frozen=True)
class Settings:
    # --- Auth -------------------------------------------------------------
    app_password: str = field(default_factory=lambda: _env("APP_PASSWORD"))

    # --- AI (auto-detects env key + matching endpoint, or free keyless Pollinations) ---
    free_ai_fallback: bool = field(default_factory=lambda: _env_bool("FREE_AI_FALLBACK", True))
    openrouter_api_key: str = field(default_factory=lambda: detect_ai_provider()[0])
    ai_source: str = field(default_factory=lambda: detect_ai_provider()[1])
    openrouter_base_url: str = field(
        default_factory=lambda: _env("OPENROUTER_BASE_URL") or detect_ai_provider()[2]
    )
    model: str = field(default_factory=lambda: _env("MODEL") or detect_ai_provider()[3])
    model_override_allowed: bool = field(default_factory=lambda: _env_bool("MODEL_OVERRIDE_ALLOWED", True))
    ai_timeout: int = field(default_factory=lambda: _env_int("AI_TIMEOUT", 90))
    ai_max_steps: int = field(default_factory=lambda: _env_int("AI_MAX_STEPS", 4))
    openrouter_referer: str = field(default_factory=lambda: _env("OPENROUTER_REFERER", "https://github.com/Ratan-patel"))

    # --- Scope / safety ---------------------------------------------------
    allowed_targets: list[str] = field(default_factory=lambda: _env_list("ALLOWED_TARGETS"))
    allow_any_target: bool = field(default_factory=lambda: _env_bool("ALLOW_ANY_TARGET", True))
    allow_scope_override: bool = field(default_factory=lambda: _env_bool("ALLOW_SCOPE_OVERRIDE", False))
    allow_local_targets: bool = field(default_factory=lambda: _env_bool("ALLOW_LOCAL_TARGETS", True))
    approval_mode: str = field(default_factory=lambda: _env("APPROVAL_MODE", "").lower())  # "", auto, manual
    allow_install: bool = field(default_factory=lambda: _env_bool("ALLOW_INSTALL", False))

    # --- Limits -----------------------------------------------------------
    max_scan_seconds: int = field(default_factory=lambda: _env_int("MAX_SCAN_SECONDS", 420))
    max_output_chars: int = field(default_factory=lambda: _env_int("MAX_OUTPUT_CHARS", 60000))
    max_concurrent_scans: int = field(default_factory=lambda: _env_int("MAX_CONCURRENT_SCANS", 2))
    agent_step_timeout: int = field(default_factory=lambda: _env_int("AGENT_STEP_TIMEOUT", 45))

    # --- Misc -------------------------------------------------------------
    data_dir: Path = field(default_factory=lambda: Path(_env("DATA_DIR", "./data")).expanduser())
    log_level: str = field(default_factory=lambda: _env("LOG_LEVEL", "info").lower())

    # ------------------------------------------------------------------
    @property
    def effective_approval_mode(self) -> str:
        """Scope set hai -> auto allowed. Warna manual approval (UI se confirm)."""
        if self.approval_mode in ("auto", "manual"):
            return self.approval_mode
        return "auto" if self.allowed_targets else "manual"

    @property
    def secure(self) -> bool:
        """APP_PASSWORD set hai ya nahi (public deploy ke liye MUST)."""
        return bool(self.app_password)

    @property
    def free_mode(self) -> bool:
        return not self.openrouter_api_key and self.ai_source == "POLLINATIONS_FREE"

    @property
    def ai_configured(self) -> bool:
        return bool(self.openrouter_api_key) or self.free_mode

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    def ensure_dirs(self) -> None:
        self.reports_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()

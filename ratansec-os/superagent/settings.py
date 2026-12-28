"""Super Agent — configuration (sab kuch env vars se, `.env` bhi padhta hai).

Default tay-setting **safe** hai:
  * Koi target scope set nahi -> sirf lo aur batao, chalega kuch nahi.
  * Intrusive tools (hydra/metasploit/sqlmap...) hamesha human approval.
  * Raw shell/mode sirf jab `SUPERAGENT_ALLOW_SHELL=1` + per-session switch ON.
"""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass, field
from pathlib import Path

APP_NAME = "RatanSec Super Agent"
APP_TAGLINE = "Authorised AI security agent — terminal + mobile console"
VERSION = "2.7.0"

HOME_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    for candidate in (Path.cwd() / ".env", HOME_DIR / ".env"):
        if not candidate.is_file():
            continue
        try:
            for line in candidate.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                if key:
                    os.environ.setdefault(key, value.strip().strip('"').strip("'"))
        except OSError:
            pass
        break


_load_dotenv()


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name).lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on", "y")


def _env_int(name: str, default: int, low: int | None = None, high: int | None = None) -> int:
    try:
        value = int(_env(name) or default)
    except ValueError:
        value = default
    if low is not None:
        value = max(low, value)
    if high is not None:
        value = min(high, value)
    return value


def _env_list(name: str) -> list[str]:
    return [item.strip().lower() for item in _env(name).split(",") if item.strip()]


# Kabhi khud ko (ya cloud metadata ko) target nahi karna — even agar galti se
# scope me aa jaye. Yeh hard block hai, override nahi hota.
ALWAYS_BLOCKED_NETWORKS = (
    "169.254.0.0/16",      # link-local + cloud metadata
    "100.64.0.0/10",       # CGNAT (incl. Alibaba metadata)
    "0.0.0.0/8",           # unspecified / "this host"
    "224.0.0.0/4",         # multicast
    "240.0.0.0/4",         # reserved
    "fe80::/10",           # IPv6 link-local
    "ff00::/8",            # IPv6 multicast
    "::/128",              # IPv6 unspecified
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
BLOCKED_HOSTS = {
    "169.254.169.254", "169.254.170.2", "100.100.100.200",
    "metadata.google.internal", "metadata",
}

# Shell mode me ye patterns hard-block (destructive commands kabhi nahi)
SHELL_BLOCKLIST = (
    r"\brm\s+-rf\s+/\s*$", r"\bmkfs(\.|\b)", r"\bdd\s+if=.*of=/dev/",
    r":\(\)\s*\{.*\};:", r"\bshutdown\b", r"\breboot\b", r"\bhalt\b",
    r"\bpoweroff\b", r">\s*/dev/sd", r"\bchmod\s+-R\s+777\s+/\s*$",
    r"\buserdel\s+root\b", r"\bpasswd\s+root\b", r"\bip\s+link\s+set\s+.*down\b",
    r"curl[^|]*\|\s*(ba)?sh", r"wget[^|]*\|\s*(ba)?sh",
)


POLLINATIONS_FREE_BASE_URL = "https://text.pollinations.ai/openai/v1"
POLLINATIONS_FREE_MODEL = "openai"
LLM7_FREE_BASE_URL = "https://api.llm7.io/v1"
LLM7_FREE_MODEL = "gpt-oss:20b"

_PROVIDER_DEFAULTS = (
    ("SUPERAGENT_API_KEY", "https://openrouter.ai/api/v1", "openrouter/free"),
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


def _detect_provider() -> tuple[str, str, str, str]:
    """Return (api_key, source, default_base_url, default_model)."""
    for env_name, default_base, default_model in _PROVIDER_DEFAULTS:
        val = _env(env_name)
        if val:
            return val, env_name, default_base, default_model
    if _env_bool("SUPERAGENT_FREE_AI", True):
        return "", "POLLINATIONS_FREE", POLLINATIONS_FREE_BASE_URL, POLLINATIONS_FREE_MODEL
    return "", "", "https://openrouter.ai/api/v1", "openrouter/free"


def provider_chain(
    *,
    primary_base: str = "",
    primary_model: str = "",
    primary_key: str = "",
    primary_source: str = "",
    include_free: bool = True,
) -> list[dict[str, Any]]:
    """Build ordered failover list of configured providers + keyless free fallbacks."""
    chain: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(name: str, base_url: str, model: str, api_key: str, is_public: bool) -> None:
        base = base_url.rstrip("/")
        if not base or (base, model) in seen:
            return
        seen.add((base, model))
        chain.append({
            "name": name,
            "base_url": base,
            "model": model,
            "api_key": api_key,
            "is_public": is_public,
        })

    if primary_key and primary_base:
        add(primary_source or "PRIMARY", primary_base, primary_model or "openrouter/free", primary_key, False)
    for env_name, default_base, default_model in _PROVIDER_DEFAULTS:
        val = _env(env_name)
        if val:
            add(env_name, default_base, default_model, val, False)
    if include_free and _env_bool("SUPERAGENT_FREE_AI", True):
        add("POLLINATIONS_FREE", POLLINATIONS_FREE_BASE_URL, POLLINATIONS_FREE_MODEL, "", True)
        add("LLM7_FREE", LLM7_FREE_BASE_URL, LLM7_FREE_MODEL, "", True)
    return chain


@dataclass(frozen=True)
class Settings:
    # --- auth ---
    app_password: str = field(default_factory=lambda: _env("APP_PASSWORD"))
    api_token: str = field(default_factory=lambda: _env("SUPERAGENT_API_TOKEN"))
    mobile_token: str = field(default_factory=lambda: _env("SUPERAGENT_MOBILE_TOKEN"))

    # --- AI (auto-detects env key + matching endpoint, or free keyless Pollinations) ---
    free_ai_enabled: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_FREE_AI", True))
    api_key: str = field(default_factory=lambda: _detect_provider()[0])
    api_key_source: str = field(default_factory=lambda: _detect_provider()[1])
    base_url: str = field(default_factory=lambda: _env("SUPERAGENT_BASE_URL") or _detect_provider()[2])
    model: str = field(default_factory=lambda: _env("SUPERAGENT_MODEL") or _env("MODEL") or _detect_provider()[3])
    model_override: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_MODEL_OVERRIDE", True))
    temperature: float = field(default_factory=lambda: float(_env("SUPERAGENT_TEMPERATURE", "0.2") or 0.2))
    ai_timeout: int = field(default_factory=lambda: _env_int("SUPERAGENT_AI_TIMEOUT", 120, 10, 600))
    max_steps: int = field(default_factory=lambda: _env_int("SUPERAGENT_MAX_STEPS", 8, 1, 24))
    max_history: int = field(default_factory=lambda: _env_int("SUPERAGENT_MAX_HISTORY", 20, 2, 100))
    extra_headers: str = field(default_factory=lambda: _env("SUPERAGENT_EXTRA_HEADERS"))  # "X-Key: v, Y: z"

    # --- scope / safety ---
    allowed_targets: list[str] = field(default_factory=lambda: _env_list("SUPERAGENT_ALLOWED_TARGETS"))
    allow_any_target: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_ALLOW_ANY_TARGET", False))
    allow_private_ranges: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_ALLOW_PRIVATE_RANGES", True))
    allow_internet: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_ALLOW_INTERNET", True))
    require_roe: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_REQUIRE_ROE", True))
    approval_mode: str = field(default_factory=lambda: _env("SUPERAGENT_APPROVAL_MODE", "manual").lower())

    # --- execution ---
    allow_shell: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_ALLOW_SHELL", False))
    allow_install: bool = field(default_factory=lambda: _env_bool("SUPERAGENT_ALLOW_INSTALL", False))
    max_cmd_seconds: int = field(default_factory=lambda: _env_int("SUPERAGENT_MAX_CMD_SECONDS", 300, 5, 3600))
    max_output_chars: int = field(default_factory=lambda: _env_int("SUPERAGENT_MAX_OUTPUT_CHARS", 24000, 2000, 400000))
    max_concurrent: int = field(default_factory=lambda: _env_int("SUPERAGENT_MAX_CONCURRENT", 2, 1, 8))
    default_timeout: int = field(default_factory=lambda: _env_int("SUPERAGENT_DEFAULT_TIMEOUT", 120, 5, 3600))

    # --- APK hosting (optional) ---
    apk_file: str = field(default_factory=lambda: _env("SUPERAGENT_APK_PATH", ""))

    # --- storage / misc ---
    data_dir: Path = field(default_factory=lambda: Path(_env("SUPERAGENT_DATA_DIR", "./data/superagent")).expanduser())
    host: str = field(default_factory=lambda: _env("HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: _env_int("PORT", 8000, 1, 65535))
    log_level: str = field(default_factory=lambda: _env("LOG_LEVEL", "info").lower())

    # -- helpers -----------------------------------------------------------
    @property
    def free_mode(self) -> bool:
        return not self.api_key and self.api_key_source == "POLLINATIONS_FREE"

    @property
    def ai_configured(self) -> bool:
        return bool(self.api_key) or self.free_mode

    @property
    def auth_required(self) -> bool:
        return bool(self.app_password or self.api_token or self.mobile_token)

    @property
    def roe_dir(self) -> Path:
        return self.data_dir / "roe"

    @property
    def runs_dir(self) -> Path:
        return self.data_dir / "runs"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def evidence_dir(self) -> Path:
        return self.data_dir / "evidence"

    def ensure_dirs(self) -> None:
        for path in (self.data_dir, self.roe_dir, self.runs_dir, self.reports_dir, self.evidence_dir):
            path.mkdir(parents=True, exist_ok=True)

    def header_map(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for chunk in self.extra_headers.split(","):
            if ":" in chunk:
                key, _, value = chunk.partition(":")
                if key.strip():
                    out[key.strip()] = value.strip()
        return out


settings = Settings()
settings.ensure_dirs()


def apk_path() -> Path | None:
    """APK (agar server par rakhi hai) — /app-debug.apk se download ke liye."""
    candidates = [settings.apk_file] if settings.apk_file else []
    candidates += [str(HOME_DIR / "superagent" / "android" / "superagent.apk"), str(settings.data_dir / "superagent.apk")]
    for candidate in candidates:
        path = Path(candidate).expanduser()
        if path.is_file():
            return path
    return None


def effective_approval(session_approval: bool, intrusive: bool) -> bool:
    """Approval chahiye ya nahi?

    * intrusive tool -> HAMESHA approval (kabhi bypass nahi)
    * warna: session ka auto-approve switch, ya extra tools ke liye manual mode
    """
    if intrusive:
        return True
    if session_approval:
        return False
    return settings.approval_mode != "auto"


def quote(argv: list[str]) -> str:
    return " ".join(shlex.quote(str(a)) for a in argv)

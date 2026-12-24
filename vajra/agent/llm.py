# -*- coding: utf-8 -*-
"""
VAJRA v2.0 (Operation Vajra) — LLM Backends (Zero pip dependencies).
Supports: Groq, Gemini, OpenAI, OpenRouter, Hugging Face Router, Ollama, Custom.
"""

import json
import re
import ssl
import time
import urllib.error
import urllib.request

_SECRET_RX = (
    ("AWS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GH_TOKEN", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,})\b")),
    ("SK_KEY", re.compile(r"\bsk-(?:proj-|or-v1-)?[A-Za-z0-9_-]{20,}\b")),
    ("GROQ_KEY", re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("HF_TOKEN", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("GOOGLE_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{32,}\b")),
    ("PEM_KEY", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
)


def redact_secrets(text):
    out = str(text or "")
    count = 0
    for label, rx in _SECRET_RX:
        def _repl(_m, lbl=label):
            nonlocal count
            count += 1
            return "[REDACTED:%s]" % lbl
        out = rx.sub(_repl, out)
    return out, count


def _redact_messages(messages):
    cleaned = []
    for m in messages:
        if m.get("role") == "system" or not isinstance(m.get("content"), str):
            cleaned.append(m)
            continue
        txt, _ = redact_secrets(m["content"])
        cleaned.append(dict(m, content=txt))
    return cleaned

DEFAULTS = {
    "pollinations": {
        "label": "Pollinations Free AI (no API key — auto default, ~1 req/45s)",
        "base": "https://text.pollinations.ai/openai/v1",
        "model": "openai",
        "needs_key": False,
        "hint": "Koi key nahi chahiye! Unlimited/fast replies ke liye Groq/Gemini key lo.",
    },
    "groq": {
        "label": "Groq (sabse TEZ + free) — groq.com se key lo",
        "base": "https://api.groq.com/openai/v1",
        "model": "openai/gpt-oss-120b",
        "needs_key": True,
        "hint": "console.groq.com/keys par free key banao",
    },
    "cerebras": {
        "label": "Cerebras (ultra-fast wafer-scale free tier)",
        "base": "https://api.cerebras.ai/v1",
        "model": "gpt-oss-120b",
        "needs_key": True,
        "hint": "cloud.cerebras.ai par free key banao",
    },
    "gemini": {
        "label": "Google Gemini (free tier — gemini-3.8-flash / 4-hydrogen / 3.5-flash-lite)",
        "base": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-3.5-flash-lite",
        "needs_key": True,
        "hint": "aistudio.google.com/apikey par free key banao",
    },
    "huggingface": {
        "label": "Hugging Face Inference Providers (free tier)",
        "base": "https://router.huggingface.co/v1",
        "model": "openai/gpt-oss-120b:fastest",
        "needs_key": True,
        "hint": "huggingface.co/settings/tokens (Inference Providers permission)",
    },
    "openrouter": {
        "label": "OpenRouter (openrouter/free router + nemotron-3-ultra-550b:free / gemma-4 / glm-5.3)",
        "base": "https://openrouter.ai/api/v1",
        "model": "openrouter/free",
        "needs_key": True,
        "hint": "openrouter.ai/keys",
    },
    "openai": {
        "label": "OpenAI (GPT)",
        "base": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "needs_key": True,
        "hint": "platform.openai.com/api-keys",
    },
    "ollama": {
        "label": "Ollama (fully OFFLINE, free, private — bina key)",
        "base": "http://127.0.0.1:11434/v1",
        "model": "llama3.2",
        "needs_key": False,
        "hint": "Termux mein: pkg install ollama && ollama serve && ollama pull llama3.2",
    },
    "custom": {
        "label": "Custom OpenAI-Compatible Endpoint",
        "base": "http://127.0.0.1:8080/v1",
        "model": "local-model",
        "needs_key": False,
        "hint": "Apna base_url set karo (e.g. local llama.cpp / vLLM / proxy)",
    },
}

FAST_MODELS = {
    "groq": "openai/gpt-oss-120b",
    "cerebras": "gpt-oss-120b",
    "gemini": "gemini-3.5-flash-lite",
    "huggingface": "openai/gpt-oss-120b:fastest",
    "openrouter": "openrouter/free",
}

LLM7_FREE_BASE = "https://api.llm7.io/v1"
LLM7_FREE_MODEL = "gpt-oss:20b"


class VajraError(Exception):
    """User-friendly error."""


class LLM:
    def __init__(self, backend="pollinations", api_key="", model="", base_url="", extra_headers=None):
        self.backend = backend or "pollinations"
        d = DEFAULTS.get(self.backend, DEFAULTS["pollinations"])
        self.base = (base_url or d["base"]).rstrip("/")
        self.model = model or d["model"]
        self.api_key = api_key or ""
        self.extra_headers = dict(extra_headers or {})

    def _headers(self):
        h = {
            "Content-Type": "application/json",
            "User-Agent": "vajra/2.8",
        }
        if self.api_key:
            h["Authorization"] = "Bearer " + self.api_key
        elif self.backend in ("ollama", "custom"):
            h["Authorization"] = "Bearer local"
        h.update(self.extra_headers)
        return h

    def _payload(self, messages, tools=None, stream=True):
        is_public = not self.api_key and ("pollinations.ai" in self.base or "llm7.io" in self.base)
        p = {
            "model": self.model,
            "messages": _redact_messages(messages) if is_public else messages,
            "stream": stream,
            "temperature": 0.25,
        }
        if tools:
            p["tools"] = tools
            p["tool_choice"] = "auto"
        return p

    def _open(self, payload, timeout=300):
        candidates = [(self.base + "/chat/completions", payload)]
        if self.backend == "pollinations" and not self.api_key and "pollinations.ai" in self.base:
            candidates.append((LLM7_FREE_BASE + "/chat/completions", dict(payload, model=LLM7_FREE_MODEL)))
        ctx = ssl.create_default_context()
        last_err = None
        for idx, (url, body_payload) in enumerate(candidates):
            req = urllib.request.Request(
                url,
                data=json.dumps(body_payload).encode("utf-8"),
                headers=self._headers(),
                method="POST",
            )
            try:
                return urllib.request.urlopen(req, timeout=timeout, context=ctx)
            except urllib.error.HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8", "replace")
                except Exception:
                    pass
                if idx + 1 < len(candidates) and e.code in (402, 429, 500, 502, 503, 504):
                    last_err = e
                    continue
                msg = body[:400]
                try:
                    j = json.loads(body)
                    msg = (j.get("error") or {}).get("message") or body[:400]
                except Exception:
                    pass
                friendly = {
                    401: "API key invalid/expired",
                    402: (
                        "Free AI rate limit (~1 req/45s) — wait & retry, or set Groq/Gemini key"
                        if self.backend == "pollinations" and not self.api_key
                        else "Provider credits exhausted"
                    ),
                    404: "Model or endpoint not found",
                    429: "Rate limit hit — wait or switch model (/fast)",
                }.get(e.code, "HTTP %s" % e.code)
                raise VajraError("%s (%s): %s" % (friendly, e.code, msg)) from None
            except urllib.error.URLError as e:
                if idx + 1 < len(candidates):
                    last_err = e
                    continue
                reason = getattr(e, "reason", e)
                if "Connection refused" in str(reason) or "refused" in str(reason).lower():
                    raise VajraError(
                        "Server se connection nahi bana (%s).\n"
                        "Local server use kar rahe ho? Check karo ki service chal rahi hai." % reason
                    ) from None
                raise VajraError("Connection fail: %s" % reason) from None
        raise VajraError("Connection fail: %s" % last_err) from None

    def chat_stream(self, messages, tools=None):
        """
        Generator yielding events:
          {"type": "text", "delta": "..."}
          {"type": "tool_call", "id": ..., "name": ..., "arguments": ...}
          {"type": "done", "latency": float}
        """
        t0 = time.time()
        resp = self._open(self._payload(messages, tools=tools, stream=True))
        calls = {}
        try:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    ev = json.loads(data)
                except ValueError:
                    continue
                choices = ev.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                if delta.get("content"):
                    yield {"type": "text", "delta": delta["content"]}
                for tc in delta.get("tool_calls") or []:
                    idx = tc.get("index", 0)
                    slot = calls.setdefault(idx, {"id": "", "name": "", "arguments": ""})
                    if tc.get("id"):
                        slot["id"] = tc["id"]
                    fn = tc.get("function") or {}
                    if fn.get("name"):
                        slot["name"] = fn["name"]
                    if fn.get("arguments"):
                        slot["arguments"] += fn["arguments"]
        finally:
            try:
                resp.close()
            except Exception:
                pass

        for idx in sorted(calls):
            slot = calls[idx]
            if not slot["id"]:
                slot["id"] = "call_%d" % idx
            yield {
                "type": "tool_call",
                "id": slot["id"],
                "name": slot["name"],
                "arguments": slot["arguments"],
            }
        yield {"type": "done", "latency": round(time.time() - t0, 2)}

    def test(self):
        t0 = time.time()
        resp = self._open(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": "Say VAJRA_OK only."}],
                "max_tokens": 16,
                "stream": False,
            },
            timeout=25,
        )
        try:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        finally:
            try:
                resp.close()
            except Exception:
                pass
        reply = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return round(time.time() - t0, 2), reply.strip()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VAJRA v2.11.0 (Operation Vajra) — Web UI & Mobile PWA Server (Zero pip dependencies).
"""

import hmac
import json
import os
import secrets
import sys
import threading
import time
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from agent import executor, missions, registry      # noqa: E402
from agent.chat import VajraSession                  # noqa: E402
from agent.llm import DEFAULTS, LLM, VajraError      # noqa: E402

VERSION = "2.11.0"
WEB_DIR = os.path.join(HERE, "web")
LOCK = threading.Lock()
RATE_LOCK = threading.Lock()
RATE_BUCKETS = OrderedDict()
MAX_RATE_KEYS = 4096
MAX_BODY_BYTES = 2 * 1024 * 1024
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    ),
}

MIME = {
    ".html": "text/html; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".css": "text/css; charset=utf-8",
}


class _PayloadTooLarge(Exception):
    pass


def _rate_allow(key, max_events=60, window_seconds=60):
    now = time.time()
    with RATE_LOCK:
        existing = RATE_BUCKETS.get(key)
        hits = [t for t in existing if now - t < window_seconds] if existing else []
        if len(hits) >= max_events:
            RATE_BUCKETS[key] = hits
            RATE_BUCKETS.move_to_end(key)
            return False
        hits.append(now)
        RATE_BUCKETS[key] = hits
        RATE_BUCKETS.move_to_end(key)
        while len(RATE_BUCKETS) > MAX_RATE_KEYS:
            RATE_BUCKETS.popitem(last=False)
        return True


def _config_file():
    return os.path.join(executor.vajra_home(), "config.json")


def _load_config():
    try:
        with open(_config_file(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_config(cfg):
    with open(_config_file(), "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)
    try:
        os.chmod(_config_file(), 0o600)
    except Exception:
        pass


def _detect_env_backend():
    for env_name, backend in (
        ("GROQ_API_KEY", "groq"),
        ("CEREBRAS_API_KEY", "cerebras"),
        ("GEMINI_API_KEY", "gemini"),
        ("OPENROUTER_API_KEY", "openrouter"),
        ("HF_TOKEN", "huggingface"),
        ("OPENAI_API_KEY", "openai"),
    ):
        val = (os.environ.get(env_name) or "").strip()
        if val:
            return backend, val
    return "pollinations", ""


def _make_llm(cfg):
    backend = cfg.get("backend")
    api_key = cfg.get("api_key", "")
    if not backend or (DEFAULTS.get(backend, {}).get("needs_key") and not api_key):
        env_backend, env_key = _detect_env_backend()
        backend = env_backend
        api_key = env_key
    return LLM(
        backend=backend,
        api_key=api_key,
        model=cfg.get("model", "") if backend == cfg.get("backend") else "",
        base_url=cfg.get("base_url", "") if backend == cfg.get("backend") else "",
    )


class ServerState:
    def __init__(self, llm=None, auth_token=""):
        self.config = _load_config()
        self.llm = llm or _make_llm(self.config)
        self.session = VajraSession(self.llm, yolo=bool(self.config.get("yolo", False)))
        self.auth_token = auth_token

    def reload_llm(self):
        self.llm = _make_llm(self.config)
        self.session.llm = self.llm


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state = None

    def log_message(self, fmt, *args):
        pass

    def _app_state(self):
        if self.server and getattr(self.server, "app_state", None) is not None:
            return self.server.app_state
        if self.__class__.state is None:
            self.__class__.state = ServerState()
        return self.__class__.state

    def _client_ip(self):
        if self.client_address:
            return str(self.client_address[0])
        return "unknown"

    def _send_security_headers(self):
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)

    def _is_authorized(self, parsed):
        st = self._app_state()
        if not st.auth_token:
            return True
        if parsed.path in ("/", "/index.html", "/manifest.json", "/sw.js", "/icon-512.png", "/healthz"):
            return True
        hdr = (self.headers.get("X-Vajra-Token") or "").strip()
        bearer = self.headers.get("Authorization", "")
        if bearer.lower().startswith("bearer "):
            bearer = bearer[7:].strip()
        else:
            bearer = ""
        expected = st.auth_token.encode("utf-8")
        for cand in (hdr, bearer):
            if cand and hmac.compare_digest(cand.encode("utf-8"), expected):
                return True
        return False

    def _json(self, obj, code=200):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self._send_security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > MAX_BODY_BYTES:
            raise _PayloadTooLarge("Request body exceeds 2 MB limit")
        if n <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8", "replace"))
        except Exception:
            return {}

    def _sse_start(self):
        self.send_response(200)
        self._send_security_headers()
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

    def _sse(self, obj):
        msg = ("data: " + json.dumps(obj) + "\n\n").encode("utf-8")
        self.wfile.write(msg)
        self.wfile.flush()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/healthz":
            return self._json({"ok": True, "version": VERSION})
        if path.startswith("/api/"):
            if not _rate_allow("get:%s" % self._client_ip(), max_events=180, window_seconds=60):
                return self._json({"error": "Rate limit exceeded"}, 429)
        if not self._is_authorized(parsed):
            return self._json({"error": "Token required (X-Vajra-Token)"}, 401)

        st = self._app_state()
        if path == "/api/config":
            b = st.llm.backend
            d = DEFAULTS.get(b, DEFAULTS["pollinations"])
            return self._json({
                "backend": b,
                "model": st.llm.model or d["model"],
                "base_url": st.config.get("base_url") or "",
                "has_key": bool(st.llm.api_key),
                "free_mode": b == "pollinations" and not st.llm.api_key,
                "auth_required": bool(st.auth_token),
                "defaults": {
                    k: {"label": v["label"], "model": v["model"], "needs_key": v["needs_key"], "hint": v["hint"]}
                    for k, v in DEFAULTS.items()
                },
            })
        if path == "/api/tools":
            return self._json({
                "categories": registry.category_summary(),
                "tools": registry.all_with_status(),
            })
        if path == "/api/missions":
            return self._json({"missions": missions.list_missions()})
        if path == "/api/findings":
            return self._json({"findings": executor.finding_list()})
        if path == "/api/audit/verify":
            return self._json(executor.verify_audit())
        if path == "/api/doctor":
            return self._json(executor.doctor_summary())
        if path == "/api/metrics":
            fmt = (parse_qs(parsed.query).get("fmt", ["json"])[0] or "json").lower()
            if fmt in ("md", "markdown"):
                body = executor.metrics_markdown().encode("utf-8")
                self.send_response(200)
                self._send_security_headers()
                self.send_header("Content-Type", "text/markdown; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            return self._json(executor.metrics_summary())
        if path == "/api/export/csv":
            body = executor.findings_csv().encode("utf-8")
            self.send_response(200)
            self._send_security_headers()
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="vajra-findings.csv"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/sessions":
            return self._json({"sessions": executor.session_list()})
        if path == "/api/scope":
            return self._json({"scope": executor.scope_list()})
        if path == "/api/export/bundle":
            info = executor.export_evidence_zip()
            with open(info["path"], "rb") as f:
                data = f.read()
            self.send_response(200)
            self._send_security_headers()
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % info["filename"])
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/api/report":
            fmt = (parse_qs(parsed.query).get("fmt", ["md"])[0] or "md").lower()
            if fmt not in ("md", "html", "sarif", "json"):
                fmt = "md"
            p = executor.generate_report(fmt=fmt)
            with open(p, "r", encoding="utf-8") as f:
                content = f.read()
            return self._json({"path": p, "format": fmt, "content": content})

        rel = "index.html" if path == "/" else path.lstrip("/")
        web_root = os.path.realpath(WEB_DIR)
        fp = os.path.realpath(os.path.join(web_root, rel))
        try:
            contained = os.path.commonpath([web_root, fp]) == web_root
        except ValueError:
            contained = False
        if not contained or not os.path.isfile(fp):
            return self._json({"error": "not found"}, 404)
        _, ext = os.path.splitext(fp)
        with open(fp, "rb") as f:
            body = f.read()
        self.send_response(200)
        self._send_security_headers()
        self.send_header("Content-Type", MIME.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if not _rate_allow("post:%s" % self._client_ip(), max_events=60, window_seconds=60):
            return self._json({"error": "Rate limit exceeded"}, 429)
        if not self._is_authorized(parsed):
            return self._json({"error": "Token required (X-Vajra-Token)"}, 401)
        try:
            body = self._body()
        except _PayloadTooLarge as exc:
            return self._json({"error": str(exc)}, 413)
        st = self._app_state()

        if path == "/api/config":
            with LOCK:
                if body.get("backend") and body["backend"] in DEFAULTS:
                    st.config["backend"] = body["backend"]
                if "api_key" in body and body["api_key"]:
                    st.config["api_key"] = str(body["api_key"]).strip()
                if "model" in body and str(body["model"]).strip():
                    st.config["model"] = str(body["model"]).strip()
                elif body.get("backend") in DEFAULTS and not str(body.get("model", "")).strip():
                    st.config["model"] = DEFAULTS[body["backend"]]["model"]
                if "base_url" in body:
                    st.config["base_url"] = str(body["base_url"]).strip()
                _save_config(st.config)
                st.reload_llm()
                st.session.history = []
            return self._json({"ok": True})

        if path == "/api/test":
            try:
                secs, reply = st.llm.test()
                return self._json({"ok": True, "latency": secs, "reply": reply[:200]})
            except VajraError as e:
                return self._json({"ok": False, "error": str(e)})

        if path == "/api/scope":
            with LOCK:
                val = str(body.get("value") or "").strip()
                if body.get("action") == "add" and val:
                    if executor._is_blocked_target(val):
                        return self._json({"error": "Target is hard-blocked (metadata / reserved / link-local)."}, 400)
                    executor.scope_add(val)
                elif body.get("action") == "remove" and val:
                    executor.scope_remove(val)
                items = executor.scope_list()
            return self._json({"scope": items})

        if path == "/api/findings":
            with LOCK:
                if body.get("action") == "delete" and body.get("id"):
                    executor.finding_remove(str(body["id"]))
                elif body.get("action") == "clear":
                    executor.finding_clear()
                else:
                    executor.finding_add(
                        title=str(body.get("title", "")),
                        severity=str(body.get("severity", "info")),
                        target=str(body.get("target", "")),
                        detail=str(body.get("detail", "")),
                        evidence=str(body.get("evidence", "")),
                        remediation=str(body.get("remediation", "")),
                    )
                items = executor.finding_list()
            return self._json({"findings": items})

        if path == "/api/reset":
            with LOCK:
                st.session.history = []
            return self._json({"ok": True})

        if path == "/api/sessions":
            action = str(body.get("action") or "save").strip()
            name = str(body.get("name") or "default").strip()
            with LOCK:
                if action == "load":
                    try:
                        data = executor.session_load(name)
                        st.session.history = list(data.get("history") or [])
                        return self._json({"ok": True, "name": data.get("name"), "messages": len(st.session.history)})
                    except FileNotFoundError as exc:
                        return self._json({"error": str(exc)}, 404)
                if action == "delete":
                    return self._json({"ok": executor.session_delete(name), "sessions": executor.session_list()})
                saved = executor.session_save(name, st.session.history, meta={"mission": st.session.active_mission})
                return self._json({"ok": True, "saved": saved, "sessions": executor.session_list()})

        if path == "/api/probe":
            target = str(body.get("target") or "").strip()
            try:
                res = executor.passive_http_probe(target, auto_record=bool(body.get("auto_record", True)))
                return self._json({"ok": True, "result": res})
            except PermissionError as exc:
                return self._json({"ok": False, "error": str(exc)}, 403)
            except Exception as exc:
                return self._json({"ok": False, "error": str(exc)}, 400)

        if path == "/api/nmap/import":
            xml_text = str(body.get("xml") or "").strip()
            if not xml_text:
                return self._json({"error": "XML content required"}, 400)
            try:
                res = executor.import_nmap_xml_string(xml_text)
                return self._json({"ok": True, "summary": res})
            except Exception:
                return self._json({"error": "Invalid Nmap XML payload."}, 400)

        if path == "/api/mission/start":
            mid = str(body.get("mission_id", "")).strip()
            target = str(body.get("target", "")).strip()
            if not missions.get_mission(mid):
                return self._json({"error": "Unknown mission_id"}, 400)
            if target:
                blocked, bmsg = executor.is_blocked(target)
                if blocked or executor._is_blocked_target(target):
                    return self._json({"error": bmsg or "Target is hard-blocked."}, 400)
                executor.scope_add(target)
            return self._chat_flow(lambda: st.session.start_mission(mid, target, self._sse))

        if path == "/api/chat":
            return self._chat_flow(lambda: st.session.send(str(body.get("text", "")), self._sse))

        if path == "/api/decision":
            pid = str(body.get("id", ""))
            approved = bool(body.get("approve"))
            return self._chat_flow(lambda: st.session.resume(pid, approved, self._sse))

        return self._json({"error": "not found"}, 404)

    def _chat_flow(self, fn):
        st = self._app_state()
        self._sse_start()
        with LOCK:
            try:
                d = DEFAULTS.get(st.config.get("backend") or "", DEFAULTS["groq"])
                if d["needs_key"] and not st.config.get("api_key") and not st.llm.api_key:
                    self._sse({
                        "t": "note",
                        "text": "⚙️ Pehle Setup tab mein API key daalo (Groq/Gemini/HuggingFace/OpenRouter) ya Ollama/Custom choose karo.",
                    })
                    self._sse({"t": "done"})
                    return
                fn()
                self._sse({"t": "done"})
            except VajraError as e:
                self._sse({"t": "error", "message": str(e)})
                self._sse({"t": "done"})
            except Exception:
                self._sse({"t": "error", "message": "Internal server error."})
                self._sse({"t": "done"})


def create_server(host="127.0.0.1", port=8080, llm=None, token=None):
    if token is None:
        token = os.environ.get("VAJRA_TOKEN", "").strip()
        if not token and host not in LOCAL_HOSTS:
            token = secrets.token_urlsafe(16)
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.app_state = ServerState(llm=llm, auth_token=token)
    return httpd


def serve(host="127.0.0.1", port=8080):
    httpd = create_server(host=host, port=port)
    actual_port = httpd.server_address[1]
    url = "http://%s:%d" % ("127.0.0.1" if host == "0.0.0.0" else host, actual_port)
    print("\n⚡ VAJRA v%s (Operation Vajra) Web UI live: %s" % (VERSION, url))
    if httpd.app_state.auth_token:
        print("🔑 Auth token (LAN mode): %s" % httpd.app_state.auth_token)
        print("   Open with: %s/#token=%s" % (url, httpd.app_state.auth_token))
    print("📱 Phone browser mein kholo -> 'Add to Home Screen' -> app ban jayega!\n")
    try:
        import subprocess
        subprocess.Popen(["termux-open-url", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    try:
        import subprocess
        subprocess.Popen(["termux-wake-lock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer band.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    a = ap.parse_args()
    serve(a.host, a.port)

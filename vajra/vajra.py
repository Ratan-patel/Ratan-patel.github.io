#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VAJRA v2.11.0 (Operation Vajra) — Advanced AI Ethical Hacking Agent for Termux & Linux.
"""

import argparse
import getpass
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from agent import executor, missions, registry                 # noqa: E402
from agent.chat import VajraSession                              # noqa: E402
from agent.llm import DEFAULTS, FAST_MODELS, LLM, VajraError     # noqa: E402

VERSION = "2.11.0"

BANNER = r"""
\033[1;35m██╗   ██╗ █████╗ ████████╗ █████╗ \033[0m
\033[1;35m██║   ██║██╔══██╗╚══██╔══╝██╔══██╗\033[0m
\033[1;35m██║   ██║███████║   ██║   ███████║\033[0m
\033[1;35m╚██╗ ██╔╝██╔══██║   ██║   ██╔══██║\033[0m
\033[1;35m ╚████╔╝ ██║  ██║   ██║   ██║  ██║\033[0m
\033[1;35m  ╚═══╝  ╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝\033[0m
  \033[1;32m⚡ OPERATION VAJRA v2.11.0 — AI Ethical Hacking & Dark Web OSINT Agent ⚡\033[0m
  \033[2mAuthorized testing only. Scope: /scope add <target> | Missions: /mission\033[0m
"""

C = {
    "g": "\033[1;32m",
    "y": "\033[1;33m",
    "r": "\033[1;31m",
    "c": "\033[1;36m",
    "m": "\033[1;35m",
    "d": "\033[2m",
    "0": "\033[0m",
}


def col(name):
    return C.get(name, "") if sys.stdout.isatty() and os.environ.get("VAJRA_NOCOLOR") is None else ""


def _config_file():
    return os.path.join(executor.vajra_home(), "config.json")


def load_config():
    try:
        with open(_config_file(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(cfg):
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


def make_llm(cfg=None):
    cfg = cfg or load_config()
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


def needs_setup(cfg):
    # Free keyless Pollinations backend works out of the box when no config/key is saved.
    if not cfg.get("backend"):
        return False
    b = cfg.get("backend")
    d = DEFAULTS.get(b, DEFAULTS["pollinations"])
    return bool(d["needs_key"] and not cfg.get("api_key") and _detect_env_backend()[0] == "pollinations" and b != "pollinations")


def setup_wizard():
    print(col("m") + "\n⚙️  Operation Vajra Setup — apna AI backend chuno" + col("0"))
    keys = list(DEFAULTS.keys())
    for i, k in enumerate(keys, 1):
        d = DEFAULTS[k]
        print("  %d) %-52s \033[2m%s\033[0m" % (i, d["label"], d["hint"]))
    while True:
        try:
            n = input("\nChoice [1-%d] (default 1 Groq): " % len(keys)).strip() or "1"
            backend = keys[int(n) - 1]
            break
        except (ValueError, IndexError):
            print(col("r") + "1 se %d tak number daalo" % len(keys) + col("0"))
    cfg = load_config()
    cfg["backend"] = backend
    d = DEFAULTS[backend]
    if d["needs_key"]:
        print("\n🔑 API key daalo (%s):" % d["hint"])
        key = getpass.getpass("   key (input hidden): ").strip()
        cfg["api_key"] = key
    else:
        cfg["api_key"] = ""
    if backend == "custom":
        bu = input("\n🌐 Base URL [%s]: " % d["base"]).strip()
        cfg["base_url"] = bu or d["base"]
    m = input("\n🤖 Model [%s]: " % d["model"]).strip()
    cfg["model"] = m or d["model"]
    save_config(cfg)
    print(col("g") + "\n✓ Config save ho gaya: " + _config_file() + col("0"))

    if cfg.get("api_key") or not d["needs_key"]:
        print(col("c") + "\n⏱  Speed test chal raha hai..." + col("0"))
        try:
            secs, reply = make_llm(cfg).test()
            print(col("g") + "✓ Online! Latency: %ss | %s" % (secs, reply[:60]) + col("0"))
        except VajraError as e:
            print(col("r") + "✗ Test fail: %s" % e + col("0"))


def cli_emit(ev):
    t = ev.get("t")
    if t == "delta":
        sys.stdout.write(ev["text"])
        sys.stdout.flush()
    elif t == "tool_run":
        print("\n" + col("y") + "⚡ CHAL RAHA HAI: " + col("0") + ev["command"])
        if ev.get("purpose"):
            print(col("d") + "   -> " + ev["purpose"] + col("0"))
        print(col("d") + "   " + "─" * 46 + col("0"))
    elif t == "output":
        print("  " + ev["line"][:400])
    elif t == "finding":
        fnd = ev.get("finding") or {}
        print("\n" + col("c") + "📌 FINDING SAVED [%s]: %s (%s)" % (
            str(fnd.get("severity", "info")).upper(),
            fnd.get("title", ""),
            fnd.get("target", ""),
        ) + col("0"))
    elif t == "note":
        print("\n" + col("y") + ev["text"] + col("0"))
    elif t == "error":
        print("\n" + col("r") + "✗ " + ev["message"] + col("0"))


def cli_confirm(cmd, purpose, note):
    print("\n" + col("c") + "🖥️  COMMAND: " + col("0") + cmd)
    if purpose:
        print(col("d") + "   maqsad: " + purpose + col("0"))
    if note:
        print(col("y") + "   " + note + col("0"))
    try:
        ans = input(col("y") + "   Chalau? [y/N] " + col("0")).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return ans in ("y", "yes", "ha", "haan", "chala", "chalo")


HELP = """
%s /help          — yeh madad
  /tools         — 40+ tools ki installed status
  /mission [id] [target] — Operation Vajra guided mission playbooks
  /finding       — findings list / add (/finding high "XSS" example.com "detail")
  /scope         — authorized targets (/scope add example.com | *.acme.in | 10.0.0.0/24)
  /verify        — audit SHA-256 chain verify karo
  /doctor        — system, scope, audit & installed tool status dekho
  /probe <url>   — built-in scope-guarded HTTP security headers + TLS check
  /pqc <text>    — NIST FIPS 203/204 PQC crypto snippet audit
  /mcp-audit <text> — MCP 2026-07-28 stateless security check
  /import-nmap <file.xml> — Nmap XML (-oX) se findings import karo
  /save [name]   — engagement session save karo (/load <name>, /sessions)
  /report [md|html|sarif|json] — security assessment report export karo
  /key           — API key update
  /backend       — backend badlo (groq/gemini/huggingface/openrouter/openai/ollama/custom)
  /model         — model badlo
  /fast          — fastest model preset
  /yolo          — confirmations OFF/ON toggle (blocked/out-of-scope phir bhi protected)
  /reset         — chat history reset
  !command       — direct shell command (hard-blocked/scope-checked)
  /exit          — band karo%s""" % (col("c"), col("0"))


def _print_missions():
    print(col("c") + "🎯 Operation Vajra Playbooks:" + col("0"))
    for m in missions.list_missions():
        print("  • %-16s — %s (%s)" % (m["id"], m["name"], m["owasp"]))
    print(col("d") + "  Run: /mission <id> <target>" + col("0"))


def _print_findings():
    items = executor.finding_list()
    if not items:
        print(col("y") + "Koi finding recorded nahi hai." + col("0"))
        return
    print(col("c") + "📌 Recorded Findings (%d):" % len(items) + col("0"))
    for fnd in items:
        print("  [%s] %s — %s (%s)" % (
            fnd["severity"].upper(), fnd["title"], fnd["target"] or "-", fnd["id"]
        ))


def _drive_pending(session, state, pend):
    while state == "pending" and pend is not None:
        try:
            ans = input(col("y") + "\n   Chalau? [y/N] " + col("0")).strip().lower()
        except (EOFError, KeyboardInterrupt):
            ans = "n"
        state, pend = session.resume(
            pend.id, ans in ("y", "yes", "ha", "haan"), cli_emit, confirm_cb=cli_confirm
        )


def repl():
    cfg = load_config()
    if needs_setup(cfg):
        setup_wizard()
        cfg = load_config()
    llm = make_llm(cfg)
    session = VajraSession(llm, yolo=cfg.get("yolo", False))
    print(BANNER)
    print(col("d") + "Backend: %s | Model: %s | /help se commands dekho\n" % (llm.backend, llm.model) + col("0"))

    while True:
        try:
            text = input(col("g") + "⚡ vajra ▸ " + col("0")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n" + col("m") + "Operation Vajra band. Stay authorized 🙏" + col("0"))
            break
        if not text:
            continue

        if text.startswith("/"):
            parts = text.split()
            cmd = parts[0].lower()
            if cmd in ("/exit", "/quit"):
                print(col("m") + "Operation Vajra band. Stay authorized 🙏" + col("0"))
                break
            elif cmd == "/help":
                print(HELP)
            elif cmd == "/tools":
                print(registry.status_table())
            elif cmd == "/mission":
                if len(parts) < 3:
                    _print_missions()
                else:
                    mid, target = parts[1], parts[2]
                    if not missions.get_mission(mid):
                        print(col("r") + "Unknown mission id: " + mid + col("0"))
                        _print_missions()
                    else:
                        executor.scope_add(target)
                        print(col("m") + "🤖 vajra ▸ " + col("0"), end="", flush=True)
                        state, pend = session.start_mission(mid, target, cli_emit, confirm_cb=cli_confirm)
                        _drive_pending(session, state, pend)
                        print()
            elif cmd == "/finding":
                if len(parts) >= 4:
                    sev, title, target = parts[1], parts[2], parts[3]
                    detail = " ".join(parts[4:]) if len(parts) > 4 else title
                    fnd = executor.finding_add(title=title, severity=sev, target=target, detail=detail)
                    print(col("g") + "✓ Finding added: %s (%s)" % (fnd["id"], fnd["severity"]) + col("0"))
                else:
                    _print_findings()
            elif cmd == "/verify":
                res = executor.verify_audit()
                print(col("g" if res["ok"] else "r") + json.dumps(res, indent=2) + col("0"))
            elif cmd == "/doctor":
                print(col("c") + json.dumps(executor.doctor_summary(), indent=2) + col("0"))
            elif cmd == "/probe":
                if len(parts) < 2:
                    print(col("y") + "Usage: /probe <url-or-domain>" + col("0"))
                else:
                    try:
                        print(col("c") + json.dumps(executor.passive_http_probe(parts[1], auto_record=True), indent=2) + col("0"))
                    except Exception as exc:
                        print(col("r") + "Probe failed: %s" % exc + col("0"))
            elif cmd == "/pqc":
                snippet = text[len(parts[0]):].strip()
                if not snippet:
                    print(col("y") + "Usage: /pqc <config-or-crypto-snippet>" + col("0"))
                else:
                    res = audit_pqc_and_mcp_2026(snippet)
                    print(col("g" if not res["pqc_weak"] else "y") + json.dumps({
                        "pqc_weak": res["pqc_weak"],
                        "pqc_hybrid": res["pqc_hybrid"],
                    }, indent=2) + col("0"))
            elif cmd in ("/mcp-audit", "/mcp"):
                snippet = text[len(parts[0]):].strip()
                if not snippet:
                    print(col("y") + "Usage: /mcp-audit <mcp-config-snippet>" + col("0"))
                else:
                    res = audit_pqc_and_mcp_2026(snippet)
                    print(col("g" if not res["mcp_issues"] else "y") + json.dumps({
                        "spec": "MCP 2026-07-28",
                        "compliant": not res["mcp_issues"],
                        "mcp_issues": res["mcp_issues"],
                    }, indent=2) + col("0"))
            elif cmd == "/import-nmap":
                if len(parts) < 2:
                    print(col("y") + "Usage: /import-nmap <scan.xml>" + col("0"))
                else:
                    try:
                        print(col("g") + json.dumps(executor.import_nmap_xml(parts[1]), indent=2) + col("0"))
                    except Exception as exc:
                        print(col("r") + "Nmap import failed: %s" % exc + col("0"))
            elif cmd == "/save":
                sname = parts[1] if len(parts) > 1 else "default"
                saved = executor.session_save(sname, session.history, meta={"mission": session.active_mission})
                print(col("g") + "✓ Session saved: %s (%d msgs)" % (saved["name"], saved["messages"]) + col("0"))
            elif cmd == "/load":
                if len(parts) < 2:
                    print(col("y") + "Usage: /load <name> (see /sessions)" + col("0"))
                else:
                    try:
                        data = executor.session_load(parts[1])
                        session.history = list(data.get("history") or [])
                        print(col("g") + "✓ Loaded session '%s' (%d msgs)" % (data["name"], len(session.history)) + col("0"))
                    except FileNotFoundError as exc:
                        print(col("r") + str(exc) + col("0"))
            elif cmd == "/sessions":
                items = executor.session_list()
                if not items:
                    print(col("y") + "Koi saved session nahi hai." + col("0"))
                else:
                    for item in items:
                        print("  • %-18s %3d msgs  (%s)" % (item["name"], item["messages"], item["updated"]))
            elif cmd == "/scope":
                if len(parts) >= 3 and parts[1] == "add":
                    executor.scope_add(parts[2])
                    print(col("g") + "✓ Scope mein add: %s" % parts[2] + col("0"))
                elif len(parts) >= 3 and parts[1] in ("rm", "remove", "del"):
                    executor.scope_remove(parts[2])
                    print(col("g") + "✓ Scope se hata diya." + col("0"))
                else:
                    items = executor.scope_list()
                    print(col("c") + "🎯 Authorized scope:" + col("0"))
                    for i in items:
                        print("   • " + i)
                    if not items:
                        print(col("y") + "   (khali — /scope add example.com se add karo)" + col("0"))
            elif cmd == "/key":
                cfg["api_key"] = getpass.getpass("Nayi API key: ").strip()
                save_config(cfg)
                session.llm = make_llm(cfg)
                print(col("g") + "✓ Key update." + col("0"))
            elif cmd == "/backend":
                if len(parts) > 1 and parts[1] in DEFAULTS:
                    cfg["backend"] = parts[1]
                    cfg["model"] = DEFAULTS[parts[1]]["model"]
                    save_config(cfg)
                    session.llm = make_llm(cfg)
                    print(col("g") + "✓ Backend: %s (model: %s)" % (parts[1], session.llm.model) + col("0"))
                else:
                    print("Options: " + ", ".join(DEFAULTS))
            elif cmd == "/model":
                if len(parts) > 1:
                    cfg["model"] = parts[1]
                    save_config(cfg)
                    session.llm = make_llm(cfg)
                    print(col("g") + "✓ Model: %s" % parts[1] + col("0"))
                else:
                    print("Abhi: %s — /model <naam> se badlo" % session.llm.model)
            elif cmd == "/fast":
                m = FAST_MODELS.get(session.llm.backend)
                if m:
                    cfg["model"] = m
                    save_config(cfg)
                    session.llm = make_llm(cfg)
                    print(col("g") + "⚡ Fast model set: %s" % m + col("0"))
                else:
                    print(col("y") + "Is backend ke liye alag fast model nahi hai." + col("0"))
            elif cmd == "/yolo":
                session.yolo = not session.yolo
                cfg["yolo"] = session.yolo
                save_config(cfg)
                print(col("y") + "Yolo mode: %s" % ("ON" if session.yolo else "OFF") + col("0"))
            elif cmd == "/report":
                req_fmt = parts[1].lower() if len(parts) > 1 else "md"
                fmt = req_fmt if req_fmt in ("md", "html", "sarif", "json") else "md"
                p = executor.generate_report(fmt=fmt)
                print(col("g") + "✓ Report ban gayi (%s): %s" % (fmt.upper(), p) + col("0"))
            elif cmd == "/reset":
                session.history = []
                print(col("g") + "✓ History reset." + col("0"))
            else:
                print(col("y") + "Unknown command. /help dekho." + col("0"))
            continue

        if text.startswith("!"):
            cmd = text[1:].strip()
            ok, note = executor.scope_check(cmd)
            print(col("y") + "🖥️  " + cmd + col("0"))
            if note:
                print(col("y") + note + col("0"))
            if not ok and "BLOCKED:" in note:
                continue
            res = executor.run(cmd, on_line=lambda l: print("  " + l[:400]))
            print(col("d") + "   [rc=%s, %ss]" % (res["rc"], res["duration"]) + col("0"))
            continue

        print(col("m") + "🤖 vajra ▸ " + col("0"), end="", flush=True)
        state, pend = session.send(text, cli_emit, confirm_cb=cli_confirm)
        _drive_pending(session, state, pend)
        if session.last_latency:
            print(col("d") + "\n   [%.1fs | %s]" % (session.last_latency, llm.model) + col("0"))
        print()


def main():
    p = argparse.ArgumentParser(
        prog="vajra",
        description="VAJRA v2.11.0 (Operation Vajra) — AI Ethical Hacking & Dark Web OSINT Agent",
    )
    p.add_argument("prompt", nargs="*", help="one-shot sawal")
    p.add_argument("--setup", action="store_true", help="setup wizard")
    p.add_argument("--server", action="store_true", help="Web UI server chalao")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--host", default="127.0.0.1", help="bind host (default 127.0.0.1; use 0.0.0.0 for LAN)")
    p.add_argument("--tools", action="store_true", help="tools status print karo")
    p.add_argument("--missions", action="store_true", help="Operation Vajra missions list")
    p.add_argument("--mission", nargs=2, metavar=("ID", "TARGET"), help="run guided mission")
    p.add_argument("--findings", action="store_true", help="recorded findings print karo")
    p.add_argument("--report", action="store_true", help="Markdown report generate karo")
    p.add_argument("--html-report", action="store_true", help="HTML report generate karo")
    p.add_argument("--sarif-report", action="store_true", help="SARIF 2.1.0 report generate karo")
    p.add_argument("--json-report", action="store_true", help="JSON report generate karo")
    p.add_argument("--bundle", action="store_true", help="portable evidence + reports ZIP bundle export karo")
    p.add_argument("--doctor", action="store_true", help="environment, tools & audit chain doctor")
    p.add_argument("--probe", metavar="TARGET", help="run built-in passive HTTP/TLS probe on in-scope target")
    p.add_argument("--import-nmap", metavar="XML_FILE", help="import Nmap -oX XML findings")
    p.add_argument("--verify-audit", action="store_true", help="verify SHA-256 audit log chain")
    p.add_argument("--selftest", action="store_true", help="self test")
    p.add_argument("--version", action="version", version="vajra %s" % VERSION)
    args = p.parse_args()

    if args.selftest:
        sys.exit(selftest())
    if args.tools:
        print(registry.status_table())
        return
    if args.missions:
        _print_missions()
        return
    if args.findings:
        _print_findings()
        return
    if args.verify_audit:
        res = executor.verify_audit()
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["ok"] else 1)
    if args.report:
        print("✓ Report:", executor.generate_report(fmt="md"))
        return
    if args.html_report:
        print("✓ HTML Report:", executor.generate_report(fmt="html"))
        return
    if args.sarif_report:
        print("✓ SARIF Report:", executor.generate_report(fmt="sarif"))
        return
    if args.json_report:
        print("✓ JSON Report:", executor.generate_report(fmt="json"))
        return
    if args.bundle:
        print(json.dumps(executor.export_evidence_zip(), indent=2))
        return
    if args.doctor:
        print(json.dumps(executor.doctor_summary(), indent=2))
        return
    if args.probe:
        print(json.dumps(executor.passive_http_probe(args.probe, auto_record=True), indent=2))
        return
    if args.import_nmap:
        print(json.dumps(executor.import_nmap_xml(args.import_nmap), indent=2))
        return
    if args.server:
        import server
        server.serve(args.host, args.port)
        return
    if args.setup:
        setup_wizard()
        return
    if args.mission:
        mid, target = args.mission
        cfg = load_config()
        if needs_setup(cfg):
            setup_wizard()
            cfg = load_config()
        executor.scope_add(target)
        session = VajraSession(make_llm(cfg))
        state, pend = session.start_mission(mid, target, cli_emit, confirm_cb=cli_confirm)
        _drive_pending(session, state, pend)
        return
    if args.prompt:
        cfg = load_config()
        if needs_setup(cfg):
            setup_wizard()
            cfg = load_config()
        session = VajraSession(make_llm(cfg))
        state, pend = session.send(" ".join(args.prompt), cli_emit, confirm_cb=cli_confirm)
        _drive_pending(session, state, pend)
        return
    repl()


def _strip_comments(text):
    src = str(text or "")
    out = []
    i, n, in_str = 0, len(src), None
    while i < n:
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_str = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            end = src.find("*/", i + 2)
            if end == -1:
                break
            out.append("\n" * src[i:end + 2].count("\n"))
            i = end + 2
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            if (src[i - 1] if i > 0 else "\n") != ":":
                nl = src.find("\n", i + 2)
                if nl == -1:
                    break
                i = nl
                continue
        if ch == "#" and (src[i - 1] if i > 0 else "\n") in ("\n", "\r", " ", "\t", ";"):
            nl = src.find("\n", i + 1)
            if nl == -1:
                break
            i = nl
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def audit_pqc_and_mcp_2026(text):
    """Defensive check for PQC readiness (FIPS 203/204/205) and MCP 2026-07-28."""
    import re
    cleaned = _strip_comments(text)
    neg_rx = re.compile(
        r"(?:^|[\s,(;{])(?:no|not|without|never|disable[ds]?|disallow(?:ed)?|forbid(?:den|s)?|reject(?:ed|s)?|remove[ds]?|block(?:ed)?)\b"
        r"[\s:=-]*(?:[A-Za-z0-9_.-]+\s+){0,2}$",
        re.I,
    )
    dis_rx = re.compile(r"^\s*[:=]\s*['\"]?(?:false|0|no|off|none|null|disabled?)['\"]?(?:\s|$|[,;}])", re.I)

    def _active(rx_pat):
        for m in re.finditer(rx_pat, cleaned, re.I):
            ls = cleaned.rfind("\n", 0, m.start()) + 1
            pref = cleaned[ls:m.start()]
            le = cleaned.find("\n", m.end())
            tail = cleaned[m.end():] if le == -1 else cleaned[m.end():le]
            if m.start() > ls and cleaned[m.start() - 1] in ("!", "-"):
                bs = cleaned[m.start() - 2] if m.start() - 2 >= ls else " "
                if bs in (" ", "\t", ",", ";", ":", "("):
                    continue
            if not neg_rx.search(pref) and not dis_rx.match(tail):
                return True
        return False

    pqc_weak = []
    for name, rx in (
        ("md5", r"\bmd5\b"),
        ("sha1", r"\bsha-?1\b"),
        ("rc4-3des", r"\b(?:rc4|3des|des-cbc|tripledes|desede)\b"),
        ("ssl-legacy", r"\bssl(?:v|\s+|[-_])?[23](?:\.0)?\b"),
        ("tls-legacy", r"\btls(?:v|\s+|[-_])?1(?:\.[01])?(?!\.\d)\b"),
        ("rsa-2048", r"\brsa[-_ ]?(?:1024|2048)\b"),
        ("rsa-3072-4096", r"\brsa[-_ ]?(?:3072|4096)\b"),
        ("ecdsa-ecdh", r"(?<![A-Za-z0-9])(?:ecdsa|ecdh|dhparam|dhe-rsa|x25519(?!\s*ml-?kem)|ed25519|secp256r1|prime256v1|p-256)(?![A-Za-z0-9])"),
    ):
        if _active(rx):
            pqc_weak.append(name)

    mcp_issues = []
    if _active(r"\bMcp-Session-Id\b"):
        mcp_issues.append("legacy-session-header")
    if not (re.search(r"oauth\s*2\.1", cleaned, re.I) and re.search(r"\bpkce\b", cleaned, re.I)):
        mcp_issues.append("missing-oauth2.1-pkce")
    if not re.search(r"\biss\b|rfc\s*9207", cleaned, re.I):
        mcp_issues.append("missing-rfc9207-iss")
    if not (re.search(r"\bMcp-Method\b", cleaned, re.I) and re.search(r"\bMcp-Name\b", cleaned, re.I)):
        mcp_issues.append("missing-mcp-routing-headers")
    if _active(r"\b(?:implicit|password\s+grant)\b"):
        mcp_issues.append("deprecated-oauth-flow")
    no_mime = re.sub(r"\*/\*", "", cleaned)
    if (
        _active(r"\ballow_all\b(?:\s*[:=]\s*['\"]?(?:true|1|yes)['\"]?)?")
        or _active(r"\bshell\s*[:=]\s*['\"]?(?:true|1|yes)['\"]?")
        or re.search(r"\b(?:scopes?|permissions?|allowed_origins?|access-control-allow-origin|tools?|resources?)\s*[:=]\s*['\"\[]?\s*\*(?!\/)", no_mime, re.I)
    ):
        mcp_issues.append("overbroad-scope-or-shell")
    return {
        "pqc_weak": pqc_weak,
        "pqc_hybrid": bool(re.search(r"ml-?kem|x25519mlkem768|ml-?dsa|slh-?dsa|sphincs\+?", cleaned, re.I)),
        "slh_dsa": bool(re.search(r"slh-?dsa|sphincs\+?", cleaned, re.I)),
        "mcp_issues": mcp_issues,
        "standards": ["FIPS 203/204/205", "MCP 2026-07-28", "MITRE ATT&CK v20"],
    }


def triage_cvss_epss_kev(cvss, epss_pct, in_cisa_kev=False):
    c = max(0.0, min(10.0, float(cvss)))
    e = max(0.0, min(100.0, float(epss_pct)))
    if in_cisa_kev or (c >= 9.0 and e >= 20.0):
        priority, sla_hours = "P0-Immediate", 24
    elif c >= 7.0 or e >= 10.0:
        priority, sla_hours = "P1-7d", 168
    elif c >= 4.0 or e >= 1.0:
        priority, sla_hours = "P2-30d", 720
    else:
        priority, sla_hours = "P3-Backlog", 2160
    return {"cvss": c, "epss_percent": e, "in_cisa_kev": bool(in_cisa_kev), "priority": priority, "sla_hours": sla_hours, "eu_cra_24h": bool(in_cisa_kev)}


def generate_openvex(product, cve, status="not_affected"):
    import datetime, re
    safe_cve = re.sub(r"[^A-Z0-9-]", "", str(cve).upper()) or "CVE-2026-0000"
    safe_prod = re.sub(r"[^a-z0-9._-]+", "-", str(product).lower()).strip("-") or "target"
    return {
        "@context": "https://openvex.dev/ns/v0.2.0",
        "@id": "https://ratan-patel.github.io/vex/" + safe_cve.lower(),
        "author": "Operation Vajra v2.11",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "version": 1,
        "statements": [{"vulnerability": {"name": safe_cve}, "products": [{"@id": "pkg:generic/" + safe_prod}], "status": status}],
    }


def generate_sigma_v2(title, indicator, attack_tag="attack.ta0005"):
    import re
    clean_title = re.sub(r"[\r\n:]+", " ", str(title)).strip()[:120] or "Detection Rule"
    clean_ind = re.sub(r'[\r\n"]+', " ", str(indicator)).strip()[:200]
    tag = re.sub(r"[^a-z0-9._-]", "", str(attack_tag).lower()) or "attack.ta0005"
    return "\n".join([
        "title: " + clean_title,
        "status: experimental",
        "tags:",
        "  - " + tag,
        "logsource:",
        "  category: security_telemetry",
        "detection:",
        "  selection:",
        '    message|contains: "' + clean_ind + '"',
        "  condition: selection",
        "level: high",
    ])


def selftest():
    import tempfile
    prev_home = os.environ.get("VAJRA_HOME")
    tmp = tempfile.mkdtemp(prefix="vajra-selftest-")
    os.environ["VAJRA_HOME"] = tmp
    print("Operation Vajra v%s selftest\n" % VERSION + "=" * 50)
    fails = []

    def check(name, fn):
        try:
            ok, extra = fn()
            print("[%s] %s %s" % ("✓" if ok else "✗", name, extra or ""))
            if not ok:
                fails.append(name)
        except Exception as e:
            print("[✗] %s — %s" % (name, e))
            fails.append(name)

    try:
        check("Python version >= 3.8", lambda: (sys.version_info >= (3, 8), sys.version.split()[0]))
        check("Registry >= 38 tools", lambda: (len(registry.TOOLS) >= 38, "%d tools" % len(registry.TOOLS)))
        check("Missions >= 5 playbooks", lambda: (len(missions.list_missions()) >= 5, "%d missions" % len(missions.list_missions())))
        check("Executor echo", lambda: (executor.run("echo VAJRA_TEST_OK")["output"] == "VAJRA_TEST_OK", ""))
        check("Metadata SSRF blocked", lambda: (executor.scope_check("curl http://169.254.169.254/latest")[0] is False, ""))
        check("Destructive rm blocked", lambda: (executor.is_blocked("rm -rf /")[0] is True, ""))
        executor.scope_add("*.lab.local")
        check("Wildcard scope match", lambda: (executor.scope_check("nmap api.lab.local")[0] is True, ""))
        executor.finding_add(title="SelfTest Check", severity="info", target="api.lab.local", detail="ok")
        check("Findings & audit verify", lambda: (executor.verify_audit()["ok"] and len(executor.finding_list()) == 1, ""))
        check("HTML + MD + SARIF + JSON report", lambda: (
            os.path.isfile(executor.generate_report("md"))
            and os.path.isfile(executor.generate_report("html"))
            and os.path.isfile(executor.generate_report("sarif"))
            and os.path.isfile(executor.generate_report("json")), ""
        ))
        executor.session_save("selftest", [{"role": "user", "content": "hi"}])
        loaded = executor.session_load("selftest")
        check("Session save/load", lambda: (len(loaded.get("history") or []) == 1, ""))
        nmap_res = executor.import_nmap_xml_string("<nmaprun><host><address addr='127.0.0.1'/><ports><port protocol='tcp' portid='22'><state state='open'/><service name='ssh'/></port></ports></host></nmaprun>")
        check("Nmap XML parser", lambda: (nmap_res["findings_added"] >= 1, ""))
        pqc_res = audit_pqc_and_mcp_2026("TLSv1.3 X25519MLKEM768 SLH-DSA Mcp-Session-Id: old")
        check("PQC FIPS 203/204/205 + MCP 2026 check", lambda: (pqc_res["pqc_hybrid"] and pqc_res["slh_dsa"] and not pqc_res["pqc_weak"] and "legacy-session-header" in pqc_res["mcp_issues"], ""))
        check("EPSS/KEV + OpenVEX + Sigma v2 helpers", lambda: (
            triage_cvss_epss_kev(9.0, 50.0, True)["priority"] == "P0-Immediate"
            and generate_openvex("api", "CVE-2026-1010")["@context"] == "https://openvex.dev/ns/v0.2.0"
            and "attack.ta0112" in generate_sigma_v2("Defense Impairment", "stop-audit", "attack.ta0112"), ""
        ))
    finally:
        if prev_home is None:
            os.environ.pop("VAJRA_HOME", None)
        else:
            os.environ["VAJRA_HOME"] = prev_home
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 50)
    if fails:
        print("✗ FAIL: %s" % ", ".join(fails))
        return 1
    print("✓ All PASS — Operation Vajra ready!")
    return 0


if __name__ == "__main__":
    main()

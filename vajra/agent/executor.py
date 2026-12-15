# -*- coding: utf-8 -*-
"""
VAJRA v2.0 (Operation Vajra) — Safe Command Executor, Scope Guard,
SHA-256 Hash-Chained Audit Ledger, Findings Store, and Report Generator.
"""

import datetime
import hashlib
import html
import ipaddress
import json
import os
import queue
import re
import shlex
import subprocess
import threading
import time
import uuid

VAJRA_HOME = os.path.abspath(
    os.path.expanduser(os.environ.get("VAJRA_HOME") or os.path.join("~", ".vajra"))
)
SCOPE_FILE = os.path.join(VAJRA_HOME, "scope.json")
AUDIT_FILE = os.path.join(VAJRA_HOME, "audit.log")
AUDIT_CHAIN_FILE = os.path.join(VAJRA_HOME, "audit.jsonl")
FINDINGS_FILE = os.path.join(VAJRA_HOME, "findings.json")


def vajra_home():
    path = os.path.abspath(
        os.path.expanduser(os.environ.get("VAJRA_HOME") or VAJRA_HOME)
    )
    os.makedirs(path, exist_ok=True)
    return path


def _path(name):
    return os.path.join(vajra_home(), name)


os.makedirs(VAJRA_HOME, exist_ok=True)

# Read-only local diagnostics only — never include curl/wget/python/pip/pkg
SAFE_COMMANDS = {
    "ls", "cat", "head", "tail", "echo", "printf", "whoami", "id", "uname",
    "pwd", "df", "du", "free", "ps", "top", "which", "command", "grep", "find",
    "wc", "date", "cal", "ifconfig", "ip", "ss", "arp", "nproc", "uptime",
    "clear", "hostname", "env", "printenv", "sleep", "true", "false", "test",
}

PRIVATE_RE = re.compile(
    r"^(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|::1|localhost$)",
    re.I,
)
TARGET_RE = re.compile(
    r"\b((?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?|(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,24})\b"
)

BLOCKED_HOSTS = {
    "169.254.169.254",
    "169.254.170.2",
    "100.100.100.200",
    "metadata.google.internal",
    "metadata",
}
BLOCKED_NETWORKS = (
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
)

DESTRUCTIVE_PATTERNS = [
    re.compile(p, re.I)
    for p in (
        r"\brm\s+(-[a-z]*[rf][a-z]*\s+)+(-[a-z]*\s+)*/(\s|$|\*)",
        r"\bmkfs(\.|\b)",
        r"\bdd\s+if=.*of=/dev/",
        r":\(\)\s*\{.*\}\s*;:",
        r"\b(shutdown|reboot|halt|poweroff|wipefs)\b",
        r">\s*/dev/sd[a-z]",
        r"\bchmod\s+-R\s+777\s+/(\s|$)",
        r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba)?sh\b",
    )
]

SEVERITIES = ("critical", "high", "medium", "low", "info")
_CHAIN_LOCK = threading.Lock()


# ---------------------------------------------------------------- scope
def scope_list():
    try:
        with open(_path("scope.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def scope_save(items):
    with open(_path("scope.json"), "w", encoding="utf-8") as f:
        json.dump(sorted(set(items)), f, indent=1)


def scope_add(target):
    t = (target or "").strip()
    if not t:
        return scope_list()
    items = scope_list()
    if t not in items:
        items.append(t)
        scope_save(items)
    audit("scope_add", t)
    return items


def scope_remove(target):
    items = [t for t in scope_list() if t != target]
    scope_save(items)
    audit("scope_remove", str(target))
    return items


def _base_command(cmd):
    try:
        parts = shlex.split(cmd)
    except ValueError:
        parts = (cmd or "").split()
    if not parts:
        return ""
    return os.path.basename(parts[0])


def extract_targets(cmd):
    found = set()
    for m in TARGET_RE.findall(cmd or ""):
        found.add(m.lower().strip(".,;:"))
    return sorted(found)


def _is_blocked_target(target):
    host = target.split("/")[0].lower().strip()
    if host in BLOCKED_HOSTS:
        return True
    try:
        ip = ipaddress.ip_address(host)
        return any(ip in net for net in BLOCKED_NETWORKS)
    except ValueError:
        pass
    try:
        net = ipaddress.ip_network(target, strict=False)
        return any(net.overlaps(b) for b in BLOCKED_NETWORKS)
    except ValueError:
        return False


def _match_scope_entry(target, entry):
    entry = entry.lower().strip()
    target = target.lower().strip()
    if not entry:
        return False
    if entry.startswith("*."):
        suffix = entry[2:]
        return target == suffix or target.endswith("." + suffix)
    if "/" in entry:
        try:
            net = ipaddress.ip_network(entry, strict=False)
            if "/" in target:
                tnet = ipaddress.ip_network(target, strict=False)
                return tnet.subnet_of(net) if tnet.version == net.version else False
            return ipaddress.ip_address(target) in net
        except ValueError:
            return False
    return target == entry or target.endswith("." + entry)


def is_blocked(cmd):
    """Hard safety check — destructive commands or cloud metadata targets."""
    text = cmd or ""
    for rx in DESTRUCTIVE_PATTERNS:
        if rx.search(text):
            return True, "BLOCKED: destructive command pattern refused by Operation Vajra guard."
    for t in extract_targets(text):
        if _is_blocked_target(t):
            return True, "BLOCKED: %s is a restricted cloud metadata / link-local / multicast address." % t
    return False, ""


def scope_check(cmd):
    """
    (ok, note) return karta hai.
    ok=True  -> target scope mein hai (ya local/private, ya koi target nahi)
    ok=False -> blocked OR out-of-scope
    """
    blocked, bmsg = is_blocked(cmd)
    if blocked:
        return False, bmsg

    base = _base_command(cmd)
    if base in SAFE_COMMANDS:
        return True, ""

    targets = extract_targets(cmd)
    if not targets:
        return True, ""

    scope = [s.lower() for s in scope_list()]
    notes, bad = [], []
    for t in targets:
        if any(_match_scope_entry(t, s) for s in scope):
            continue
        if PRIVATE_RE.match(t):
            notes.append("%s (local/private network)" % t)
            continue
        bad.append(t)
    if not bad:
        return True, ("; ".join(notes) if notes else "")
    return False, (
        "⚠️  OUT OF SCOPE: %s — authorized target hai toh pehle "
        "'/scope add <target>' karo, warna confirm karo" % ", ".join(bad)
    )


def is_risky(cmd):
    return _base_command(cmd) not in SAFE_COMMANDS


# ---------------------------------------------------------------- audit (SHA-256 hash chain)
def _last_chain_hash(chain_path):
    if not os.path.isfile(chain_path):
        return "GENESIS"
    last = "GENESIS"
    try:
        with open(chain_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                last = rec.get("hash") or last
    except Exception:
        return "CORRUPT"
    return last


def audit(action, detail=""):
    ts = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    clean_detail = str(detail).replace("\n", " ")[:500]
    try:
        with open(_path("audit.log"), "a", encoding="utf-8") as f:
            f.write("%s | %s | %s\n" % (ts, action, clean_detail))
    except Exception:
        pass

    try:
        with _CHAIN_LOCK:
            cpath = _path("audit.jsonl")
            prev = _last_chain_hash(cpath)
            payload = {"ts": ts, "action": action, "detail": clean_detail, "prev": prev}
            raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
            payload["hash"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            with open(cpath, "a", encoding="utf-8") as cf:
                cf.write(json.dumps(payload, separators=(",", ":")) + "\n")
    except Exception:
        pass


def verify_audit():
    cpath = _path("audit.jsonl")
    if not os.path.isfile(cpath):
        return {"ok": True, "entries": 0, "head": "GENESIS", "error": ""}
    prev = "GENESIS"
    count = 0
    try:
        with open(cpath, "r", encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("prev") != prev:
                    return {
                        "ok": False,
                        "entries": count,
                        "head": prev,
                        "error": "Chain mismatch at line %d" % lineno,
                    }
                check_obj = {
                    "ts": rec.get("ts"),
                    "action": rec.get("action"),
                    "detail": rec.get("detail"),
                    "prev": rec.get("prev"),
                }
                expected = hashlib.sha256(
                    json.dumps(check_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                if rec.get("hash") != expected:
                    return {
                        "ok": False,
                        "entries": count,
                        "head": prev,
                        "error": "Hash mismatch at line %d" % lineno,
                    }
                prev = rec["hash"]
                count += 1
        return {"ok": True, "entries": count, "head": prev, "error": ""}
    except Exception as exc:
        return {"ok": False, "entries": count, "head": prev, "error": str(exc)}


# ---------------------------------------------------------------- findings
def finding_list():
    try:
        with open(_path("findings.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def _finding_save(items):
    with open(_path("findings.json"), "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def finding_add(title, severity="info", target="", detail="", evidence="", remediation=""):
    sev = (severity or "info").strip().lower()
    if sev not in SEVERITIES:
        sev = "info"
    entry = {
        "id": uuid.uuid4().hex[:8],
        "ts": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": (title or "Untitled Finding").strip()[:160],
        "severity": sev,
        "target": (target or "").strip()[:200],
        "detail": (detail or "").strip()[:2000],
        "evidence": (evidence or "").strip()[:2000],
        "remediation": (remediation or "").strip()[:1000],
    }
    items = finding_list()
    items.append(entry)
    _finding_save(items)
    audit("finding_add", "[%s] %s (%s)" % (sev.upper(), entry["title"], entry["target"]))
    return entry


def finding_remove(fid):
    items = finding_list()
    kept = [x for x in items if x.get("id") != fid]
    _finding_save(kept)
    return len(kept) < len(items)


def finding_clear():
    _finding_save([])


# ---------------------------------------------------------------- reports
def _read_audit_lines(limit=500):
    try:
        with open(_path("audit.log"), "r", encoding="utf-8") as f:
            return [l.rstrip("\n") for l in f if l.strip()][-limit:]
    except Exception:
        return []


def generate_report(fmt="md"):
    """Audit log + findings se Markdown ya HTML pentest report banao."""
    lines = _read_audit_lines()
    findings = finding_list()
    chain = verify_audit()
    scope = scope_list()
    now = datetime.datetime.now()
    sev_counts = {s: sum(1 for x in findings if x.get("severity") == s) for s in SEVERITIES}

    if fmt == "html":
        path = _path("report_%s.html" % now.strftime("%Y%m%d_%H%M%S"))
        sev_badges = "".join(
            "<span class='pill %s'>%s: %d</span>" % (s, s.upper(), sev_counts[s])
            for s in SEVERITIES
        )
        finding_rows = ""
        for item in findings:
            finding_rows += (
                "<tr>"
                "<td><span class='pill %s'>%s</span></td>"
                "<td><strong>%s</strong><div class='sub'>%s</div></td>"
                "<td><code>%s</code></td>"
                "<td>%s</td>"
                "</tr>"
            ) % (
                html.escape(item.get("severity", "info")),
                html.escape(item.get("severity", "info").upper()),
                html.escape(item.get("title", "")),
                html.escape(item.get("detail", "")),
                html.escape(item.get("target", "")),
                html.escape(item.get("remediation", "")),
            )
        if not finding_rows:
            finding_rows = "<tr><td colspan='4'>No findings recorded yet.</td></tr>"

        audit_rows = ""
        for l in lines[-200:]:
            parts = [p.strip() for p in l.split("|", 2)]
            while len(parts) < 3:
                parts.append("")
            audit_rows += "<tr><td>%s</td><td>%s</td><td><code>%s</code></td></tr>" % (
                html.escape(parts[0]),
                html.escape(parts[1]),
                html.escape(parts[2]),
            )

        doc = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Operation Vajra — Security Assessment Report</title>
<style>
body{background:#0b0f14;color:#dbe7f3;font-family:system-ui,-apple-system,sans-serif;margin:0;padding:28px;line-height:1.5}
.wrap{max-width:980px;margin:0 auto}
h1,h2{color:#00ff9d}
.meta{background:#111823;border:1px solid #1f2c3f;border-radius:12px;padding:16px;margin-bottom:20px}
.pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:700;margin-right:6px;border:1px solid #2b3c55}
.critical{color:#ff5470;border-color:#ff5470}.high{color:#ff8a4c;border-color:#ff8a4c}
.medium{color:#ffb020;border-color:#ffb020}.low{color:#00d4ff;border-color:#00d4ff}
.info{color:#8fa6bd;border-color:#3a4b63}
table{width:100%%;border-collapse:collapse;background:#111823;border-radius:10px;overflow:hidden;margin-bottom:22px}
th,td{padding:10px 12px;border-bottom:1px solid #1f2c3f;text-align:left;vertical-align:top;font-size:13px}
th{color:#00d4ff;background:#0e1520}
.sub{color:#8fa6bd;font-size:12px;margin-top:4px}
code{font-family:ui-monospace,Menlo,monospace;color:#00d4ff;font-size:12px;word-break:break-all}
</style>
</head>
<body><div class="wrap">
<h1>⚡ Operation Vajra — Security Assessment Report</h1>
<div class="meta">
  <div><strong>Generated:</strong> %s</div>
  <div><strong>Operator:</strong> %s</div>
  <div><strong>Authorized Scope:</strong> %s</div>
  <div><strong>Audit Chain Integrity:</strong> %s (%d entries)</div>
  <div style="margin-top:10px">%s</div>
</div>
<h2>Findings (%d)</h2>
<table><thead><tr><th>Severity</th><th>Title &amp; Detail</th><th>Target</th><th>Remediation</th></tr></thead>
<tbody>%s</tbody></table>
<h2>Audit Activity Log</h2>
<table><thead><tr><th>Time (UTC)</th><th>Action</th><th>Detail</th></tr></thead>
<tbody>%s</tbody></table>
</div></body></html>
""" % (
            html.escape(now.strftime("%d %b %Y, %H:%M")),
            html.escape(os.environ.get("USER", "operator")),
            html.escape(", ".join(scope) or "(none)"),
            "VERIFIED OK" if chain["ok"] else ("FAILED: " + html.escape(chain["error"])),
            chain["entries"],
            sev_badges,
            len(findings),
            finding_rows,
            audit_rows or "<tr><td colspan='3'>No audit activity yet.</td></tr>",
        )
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)
        return path

    path = _path("report_%s.md" % now.strftime("%Y%m%d_%H%M%S"))
    with open(path, "w", encoding="utf-8") as f:
        f.write("# ⚡ Operation Vajra — Pentest Report\n\n")
        f.write("- **Date:** %s\n" % now.strftime("%d %b %Y, %H:%M"))
        f.write("- **Operator:** %s\n" % os.environ.get("USER", "operator"))
        f.write("- **Authorized scope:** %s\n" % (", ".join(scope) or "(khali)"))
        f.write(
            "- **Audit chain integrity:** %s (%d entries, head `%s`)\n\n"
            % ("VERIFIED" if chain["ok"] else "FAILED: " + chain["error"], chain["entries"], chain["head"][:12])
        )
        f.write("## Severity Summary\n\n")
        f.write(" | ".join("**%s:** %d" % (s.upper(), sev_counts[s]) for s in SEVERITIES) + "\n\n")
        f.write("## Findings (%d)\n\n" % len(findings))
        if findings:
            f.write("| Severity | Title | Target | Detail | Remediation |\n|---|---|---|---|---|\n")
            for item in findings:
                f.write(
                    "| %s | %s | %s | %s | %s |\n"
                    % (
                        item.get("severity", "info").upper(),
                        item.get("title", "").replace("|", "\\|"),
                        item.get("target", "").replace("|", "\\|"),
                        item.get("detail", "").replace("|", "\\|").replace("\n", " "),
                        item.get("remediation", "").replace("|", "\\|").replace("\n", " "),
                    )
                )
        else:
            f.write("_No findings recorded yet._\n")
        f.write("\n## Activity Log\n\n")
        f.write("| Time | Action | Detail |\n|---|---|---|\n")
        for l in lines:
            parts = [p.strip() for p in l.split("|", 2)]
            while len(parts) < 3:
                parts.append("")
            f.write("| %s | %s | `%s` |\n" % (parts[0], parts[1], parts[2].replace("`", "'")))
    return path


# ---------------------------------------------------------------- run
def run(cmd, timeout=180, on_line=None):
    """
    Shell command execute karo aur live line-by-line callback do.
    Returns dict(rc, output, timed_out, duration, blocked).
    """
    blocked, bmsg = is_blocked(cmd)
    if blocked:
        audit("blocked", "%s => %s" % (cmd, bmsg))
        if on_line:
            on_line(bmsg)
        return {"rc": 126, "output": bmsg, "timed_out": False, "duration": 0.0, "blocked": True}

    t0 = time.time()
    audit("exec", cmd)
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("TERM", "dumb")

    try:
        proc = subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            bufsize=1,
            env=env,
        )
    except Exception as e:
        return {"rc": -1, "output": str(e), "timed_out": False, "duration": 0.0, "blocked": False}

    q = queue.Queue()
    lines = []

    def reader():
        try:
            for line in iter(proc.stdout.readline, ""):
                q.put(line.rstrip("\r\n"))
        finally:
            try:
                proc.stdout.close()
            except Exception:
                pass
            q.put(None)

    threading.Thread(target=reader, daemon=True).start()

    timed_out = False
    while True:
        if time.time() - t0 > timeout:
            timed_out = True
            try:
                proc.kill()
            except Exception:
                pass
            break
        try:
            item = q.get(timeout=0.15)
        except queue.Empty:
            if proc.poll() is not None:
                continue
            continue
        if item is None:
            break
        lines.append(item)
        if on_line:
            on_line(item)

    try:
        rc = proc.wait(timeout=2)
    except Exception:
        rc = -9
    dur = round(time.time() - t0, 2)
    out = "\n".join(lines)
    if len(out) > 20000:
        out = out[:8000] + "\n...[truncated]...\n" + out[-10000:]
    audit("done", "rc=%s dur=%ss cmd=%s" % (rc, dur, cmd[:120]))
    return {"rc": rc, "output": out, "timed_out": timed_out, "duration": dur, "blocked": False}

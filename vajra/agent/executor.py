# -*- coding: utf-8 -*-
"""
VAJRA v2.10.0 (Operation Vajra) — Safe Command Executor, Scope Guard,
SHA-256 Hash-Chained Audit Ledger, Findings Store, Session Store,
Passive HTTP/TLS Probe, Nmap XML Correlator, and Report Generator.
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
import signal
import socket
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
import zipfile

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
    r"(?:(?<=://)|(?<=@))\b(\d{7,10}|0x[0-9a-fA-F]{6,8})\b"
    r"|\b(0x[0-9a-fA-F]{7,8})\b"
    r"|\b((?:(?:0x[0-9a-fA-F]+|\d{1,3})\.){1,3}(?:0x[0-9a-fA-F]+|\d+)(?:/\d{1,2})?)\b"
    r"|((?:::ffff:)?(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,3})?)"
    r"|\b((?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,24})\b"
    r"|(\b(?:fe80|fc[0-9a-f]{2}|fd[0-9a-f]{2}|ff[0-9a-f]{2})::[0-9a-f:]*\b|::1\b)",
    re.I,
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
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("ff00::/8"),
    ipaddress.ip_network("::/128"),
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
_SENSITIVE_ENV_EXACT = {
    "VAJRA_TOKEN",
    "APP_PASSWORD",
    "SUPERAGENT_API_TOKEN",
    "SUPERAGENT_MOBILE_TOKEN",
    "HF_TOKEN",
    "HUGGINGFACE_TOKEN",
}
_SENSITIVE_ENV_SUFFIXES = ("_API_KEY", "_TOKEN", "_SECRET", "_PASSWORD", "_CREDENTIALS")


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
    for match in TARGET_RE.findall(cmd or ""):
        token = next((g for g in match if g), "")
        if token:
            found.add(token.lower().strip(".,;:[]"))
    return sorted(found)


def _parse_obfuscated_ipv4(host):
    """Parse decimal, hex (0x...), octal (0...), and shorthand dotted IPv4 notations."""
    s = (host or "").strip()
    if not s:
        return None
    # Single integer notation (decimal, hex, octal)
    if "." not in s and ":" not in s:
        try:
            if s.lower().startswith("0x"):
                val = int(s, 16)
            elif s.startswith("0") and len(s) > 1 and s.isdigit():
                val = int(s, 8)
            elif s.isdigit():
                val = int(s, 10)
            else:
                return None
            if 0 <= val <= 0xFFFFFFFF:
                return ipaddress.IPv4Address(val)
        except ValueError:
            return None
    # Dotted inet_aton style (supports hex/octal octets and 2/3-part forms)
    if re.fullmatch(r"(?:0x[0-9a-fA-F]+|\d+)(?:\.(?:0x[0-9a-fA-F]+|\d+)){1,3}", s):
        try:
            packed = socket.inet_aton(s)
            return ipaddress.IPv4Address(packed)
        except OSError:
            return None
    return None


def _unwrap_ip(ip):
    mapped = getattr(ip, "ipv4_mapped", None)
    return mapped if mapped is not None else ip


def _unwrap_network(net):
    if net.version == 6 and net.network_address.ipv4_mapped is not None and net.prefixlen >= 96:
        return ipaddress.ip_network("%s/%d" % (net.network_address.ipv4_mapped, net.prefixlen - 96), strict=False)
    return net


def _is_blocked_target(target):
    raw = (target or "").lower().strip().strip("[]").rstrip(".")
    if not raw:
        return False
    host_part = raw.split("/", 1)[0]
    if raw in BLOCKED_HOSTS or host_part in BLOCKED_HOSTS:
        return True
    # Check CIDR networks FIRST so supernets like 169.0.0.0/8 or 0.0.0.0/0 cannot bypass!
    if "/" in raw:
        try:
            net = _unwrap_network(ipaddress.ip_network(raw, strict=False))
            return any(net.version == b.version and net.overlaps(b) for b in BLOCKED_NETWORKS)
        except ValueError:
            pass
    try:
        ip = _unwrap_ip(ipaddress.ip_address(host_part))
        return any(ip.version == net.version and ip in net for net in BLOCKED_NETWORKS)
    except ValueError:
        pass
    obf_ip = _parse_obfuscated_ipv4(host_part)
    if obf_ip is not None:
        return any(obf_ip.version == net.version and obf_ip in net for net in BLOCKED_NETWORKS)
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
            net = _unwrap_network(ipaddress.ip_network(entry, strict=False))
            if "/" in target:
                tnet = _unwrap_network(ipaddress.ip_network(target, strict=False))
                return tnet.version == net.version and tnet.subnet_of(net)
            ip = _unwrap_ip(ipaddress.ip_address(target))
            return ip.version == net.version and ip in net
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
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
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
        "ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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


# ---------------------------------------------------------------- sessions & doctor
def _sessions_dir():
    d = _path("sessions")
    os.makedirs(d, exist_ok=True)
    return d


def _safe_session_name(name):
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or "default").strip()).strip("._")
    return (clean or "default")[:64]


def session_save(name, history, meta=None):
    sname = _safe_session_name(name)
    spath = os.path.join(_sessions_dir(), sname + ".json")
    payload = {
        "name": sname,
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "meta": meta or {},
        "history": list(history or []),
    }
    with open(spath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    audit("session_save", "%s (%d msgs)" % (sname, len(payload["history"])))
    return {"name": sname, "path": spath, "messages": len(payload["history"])}


def session_load(name):
    sname = _safe_session_name(name)
    spath = os.path.join(_sessions_dir(), sname + ".json")
    if not os.path.isfile(spath):
        raise FileNotFoundError("Session not found: %s" % sname)
    with open(spath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {"name": sname, "history": [], "meta": {}}


def session_list():
    sdir = _sessions_dir()
    out = []
    for fname in sorted(os.listdir(sdir)):
        if not fname.endswith(".json"):
            continue
        full = os.path.join(sdir, fname)
        try:
            with open(full, "r", encoding="utf-8") as f:
                data = json.load(f)
            out.append({
                "name": data.get("name", fname[:-5]),
                "updated": data.get("updated", ""),
                "messages": len(data.get("history") or []),
            })
        except Exception:
            continue
    return out


def session_delete(name):
    sname = _safe_session_name(name)
    spath = os.path.join(_sessions_dir(), sname + ".json")
    if os.path.isfile(spath):
        os.remove(spath)
        audit("session_delete", sname)
        return True
    return False


# ---------------------------------------------------------------- nmap xml parser
def import_nmap_xml_string(xml_text):
    """Parse Nmap XML (-oX) output, extract open ports, and record findings."""
    root = ET.fromstring(xml_text)
    hosts_summary = []
    findings_added = []
    risky_ports = {
        21: ("Cleartext FTP Service Exposed", "medium", "Disable anonymous FTP or switch to SFTP/FTPS."),
        23: ("Unencrypted Telnet Service Exposed", "high", "Disable Telnet and enforce SSH with key auth."),
        445: ("SMB Service Exposed", "medium", "Restrict SMB to trusted subnets and enforce SMB signing."),
        3389: ("RDP Service Exposed", "medium", "Place RDP behind VPN and enforce NLA + MFA."),
        6379: ("Redis Port Exposed", "high", "Bind Redis to localhost and require ACL/authentication."),
        27017: ("MongoDB Port Exposed", "high", "Restrict bindIp and enforce SCRAM authentication."),
    }

    for host in root.findall("host"):
        addr_el = host.find("address")
        ip_addr = addr_el.get("addr") if addr_el is not None else "unknown"
        hostname_el = host.find("hostnames/hostname")
        hostname = hostname_el.get("name") if hostname_el is not None else ""
        label = "%s (%s)" % (hostname, ip_addr) if hostname else ip_addr
        open_ports = []
        for port in host.findall("ports/port"):
            state_el = port.find("state")
            if state_el is None or state_el.get("state") != "open":
                continue
            port_id = int(port.get("portid") or 0)
            proto = port.get("protocol") or "tcp"
            svc_el = port.find("service")
            svc_name = svc_el.get("name", "unknown") if svc_el is not None else "unknown"
            product = svc_el.get("product", "") if svc_el is not None else ""
            version = svc_el.get("version", "") if svc_el is not None else ""
            banner = " ".join(x for x in (svc_name, product, version) if x).strip()
            open_ports.append({"port": port_id, "proto": proto, "service": banner})
            if port_id in risky_ports:
                title, sev, rem = risky_ports[port_id]
                findings_added.append(finding_add(
                    title="%s (%d/%s)" % (title, port_id, proto),
                    severity=sev,
                    target=hostname or ip_addr,
                    detail="Nmap XML detected open %d/%s running %s on %s." % (port_id, proto, banner, label),
                    evidence="%d/%s open %s" % (port_id, proto, banner),
                    remediation=rem,
                ))
        if open_ports:
            findings_added.append(finding_add(
                title="Open Attack Surface Discovered (%d port%s)" % (len(open_ports), "" if len(open_ports) == 1 else "s"),
                severity="info",
                target=hostname or ip_addr,
                detail="Open services on %s: %s" % (label, ", ".join("%d/%s (%s)" % (p["port"], p["proto"], p["service"]) for p in open_ports)),
                remediation="Close unnecessary exposed ports via host firewall.",
            ))
        hosts_summary.append({"host": label, "open_ports": open_ports})
    audit("nmap_import", "hosts=%d findings=%d" % (len(hosts_summary), len(findings_added)))
    return {"hosts": hosts_summary, "findings_added": len(findings_added)}


def import_nmap_xml(xml_path):
    with open(os.path.expanduser(xml_path), "r", encoding="utf-8", errors="replace") as f:
        return import_nmap_xml_string(f.read())


# ---------------------------------------------------------------- built-in probe
def _is_private_or_loopback_ip(ip_obj):
    ip = _unwrap_ip(ip_obj)
    return ip.is_private or ip.is_loopback


def _validate_probe_url(url, scope):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Unsupported URL scheme: %s (only http/https allowed)" % parsed.scheme)
    host = (parsed.hostname or "").strip().strip("[]").rstrip(".")
    if not host:
        raise ValueError("Invalid target URL: %s" % url)

    blocked, bmsg = is_blocked(host)
    if blocked or _is_blocked_target(host):
        raise ValueError(bmsg or ("BLOCKED: %s is a restricted address." % host))

    host_low = host.lower()
    in_scope = any(_match_scope_entry(host_low, s) for s in scope)
    is_literal_private = bool(PRIVATE_RE.match(host_low))
    if not in_scope and not is_literal_private:
        raise PermissionError(
            "Target '%s' is out of scope. Add it via '/scope add %s' first." % (host, host)
        )

    # DNS resolution check to block rebinding to metadata or unexpected private IPs
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    is_ip_literal = False
    try:
        ipaddress.ip_address(host_low)
        is_ip_literal = True
    except ValueError:
        is_ip_literal = False

    if not is_ip_literal:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError:
            infos = []
        for info in infos:
            resolved = info[4][0]
            if _is_blocked_target(resolved):
                raise ValueError("BLOCKED: '%s' resolved to restricted address %s." % (host, resolved))
            try:
                res_ip = _unwrap_ip(ipaddress.ip_address(resolved))
                if _is_private_or_loopback_ip(res_ip) and not any(_match_scope_entry(resolved, s) for s in scope):
                    raise ValueError("BLOCKED: '%s' resolved to private/loopback IP %s (DNS rebinding guard)." % (host, resolved))
            except ValueError as ve:
                if "BLOCKED:" in str(ve):
                    raise
    return parsed, host


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, scope, max_redirects=5):
        super().__init__()
        self._scope = scope
        self._max_redirects = max_redirects
        self._count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self._count += 1
        if self._count > self._max_redirects:
            raise ValueError("Too many redirects (max %d)." % self._max_redirects)
        next_url = urllib.parse.urljoin(req.full_url, newurl)
        _validate_probe_url(next_url, self._scope)
        return super().redirect_request(req, fp, code, msg, headers, next_url)


def passive_http_probe(target, timeout=10, auto_record=False):
    """Scope-verified pure-Python HTTP security header & TLS posture probe."""
    raw = (target or "").strip()
    if not raw:
        raise ValueError("Target URL or hostname required.")
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw

    scope = [s.lower() for s in scope_list()]
    try:
        parsed, host = _validate_probe_url(raw, scope)
    except ValueError as exc:
        if "BLOCKED:" in str(exc):
            audit("probe_blocked", "%s => %s" % (raw, exc))
        raise

    audit("passive_probe", raw)
    req = urllib.request.Request(raw, method="GET", headers={"User-Agent": "OperationVajra/2.10.0"})
    opener = urllib.request.build_opener(_SafeRedirectHandler(scope))
    status = 0
    hdrs = {}
    final_url = raw
    try:
        with opener.open(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            final_url = resp.geturl()
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as he:
        status = he.code
        hdrs = {k.lower(): v for k, v in he.headers.items()}

    sec_checks = [
        ("strict-transport-security", "HSTS missing — browsers may allow HTTP downgrade."),
        ("content-security-policy", "CSP missing — weaker defence against XSS/injection."),
        ("x-content-type-options", "X-Content-Type-Options: nosniff missing."),
        ("x-frame-options", "X-Frame-Options missing (clickjacking risk unless frame-ancestors set)."),
        ("referrer-policy", "Referrer-Policy missing."),
        ("permissions-policy", "Permissions-Policy missing."),
        ("cross-origin-opener-policy", "COOP missing (weaker cross-origin isolation)."),
        ("cross-origin-resource-policy", "CORP missing (cross-origin read risk)."),
    ]
    missing = [{"header": h, "detail": msg} for h, msg in sec_checks if h not in hdrs]
    present = [h for h, _ in sec_checks if h in hdrs]
    score = round(len(present) * 100 / len(sec_checks))

    tls_info = {}
    final_parsed = urllib.parse.urlsplit(final_url)
    tls_host = (final_parsed.hostname or host).strip("[]")
    if final_parsed.scheme == "https":
        port = final_parsed.port or 443
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((tls_host, port), timeout=timeout) as sock:
                with ctx.wrap_socket(sock, server_hostname=tls_host) as ssock:
                    cert = ssock.getpeercert() or {}
                    tls_info = {
                        "protocol": ssock.version(),
                        "cipher": (ssock.cipher() or ("",))[0],
                        "notAfter": cert.get("notAfter", ""),
                        "san_count": len(cert.get("subjectAltName") or ()),
                    }
        except Exception as exc:
            tls_info = {"error": str(exc)}

    if auto_record and missing:
        finding_add(
            title="Missing HTTP Security Headers (%d/%d)" % (len(missing), len(sec_checks)),
            severity="medium" if len(missing) >= 3 else "low",
            target=final_url,
            detail="Missing headers: " + ", ".join(m["header"] for m in missing),
            remediation="Add recommended security headers at reverse proxy / application tier.",
        )

    leaked_headers = {k: hdrs[k] for k in ("server", "x-powered-by", "x-aspnet-version") if k in hdrs}
    return {
        "leaked_tech_headers": leaked_headers,
        "target": final_url,
        "status": status,
        "server": hdrs.get("server", ""),
        "header_score": score,
        "present_headers": present,
        "missing_headers": missing,
        "tls": tls_info,
    }


def _build_sarif(findings, scope, chain):
    sev_map = {
        "critical": "error",
        "high": "error",
        "medium": "warning",
        "low": "note",
        "info": "note",
    }
    rules = []
    results = []
    seen_rules = set()
    for item in findings:
        fid = item.get("id") or "VAJRA-INFO"
        rule_id = "VAJRA-" + str(item.get("severity", "info")).upper() + "-" + str(fid).upper()
        if rule_id not in seen_rules:
            seen_rules.add(rule_id)
            rules.append({
                "id": rule_id,
                "name": item.get("title", "Operation Vajra Finding"),
                "shortDescription": {"text": item.get("title", "")},
                "fullDescription": {"text": item.get("detail") or item.get("title", "")},
                "help": {"text": item.get("remediation") or "Review and remediate finding."},
            })
        results.append({
            "ruleId": rule_id,
            "level": sev_map.get(str(item.get("severity", "info")).lower(), "note"),
            "message": {
                "text": "%s | Target: %s | %s"
                % (item.get("title", ""), item.get("target") or "-", item.get("detail") or "")
            },
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": item.get("target") or "target"}
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "Operation Vajra (VAJRA v2.10)",
                    "version": "2.10.0",
                    "informationUri": "https://ratan-patel.github.io/vajra.html",
                    "rules": rules,
                }
            },
            "properties": {
                "scope": scope,
                "auditChainOk": chain.get("ok", False),
                "auditEntries": chain.get("entries", 0),
            },
            "results": results,
        }],
    }


def export_evidence_zip():
    """Bundle findings, scope, audit ledger (incl. hash-chained audit.jsonl) & generated reports into a portable ZIP."""
    home = vajra_home()
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_name = "vajra-evidence-bundle-%s.zip" % ts
    zip_path = os.path.join(home, zip_name)
    files_added = []
    include_names = ("audit.log", "audit.jsonl", "findings.json", "scope.json")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in include_names:
            full = os.path.join(home, fn)
            if os.path.isfile(full):
                zf.write(full, arcname=fn)
                files_added.append(fn)
        for fn in sorted(os.listdir(home)):
            if fn.startswith("report_") and fn.endswith((".md", ".html", ".json")):
                full = os.path.join(home, fn)
                if os.path.isfile(full):
                    zf.write(full, arcname="reports/" + fn)
                    files_added.append("reports/" + fn)
    audit("evidence_bundle", "%s (%d files)" % (zip_name, len(files_added)))
    return {
        "path": zip_path,
        "filename": zip_name,
        "files_count": len(files_added),
        "files": files_added,
        "audit": verify_audit(),
    }


def metrics_summary():
    """Return structured security engagement & finding severity metrics."""
    from . import missions, registry
    findings = finding_list()
    sev = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for f in findings:
        s = str(f.get("severity") or "info").lower()
        sev[s if s in sev else "info"] += 1
    tools = registry.all_with_status()
    return {
        "version": "2.10.0",
        "tools_total": len(tools),
        "tools_installed": sum(1 for t in tools if t["installed"]),
        "missions_total": len(missions.list_missions()),
        "scope_entries": len(scope_list()),
        "findings_total": len(findings),
        "findings_by_severity": sev,
        "audit": verify_audit(),
    }


def metrics_markdown():
    """Render engagement telemetry as a compact GitHub-Flavored Markdown report."""
    m = metrics_summary()
    sev = m["findings_by_severity"]
    audit_ok = "OK" if m["audit"].get("ok") else "TAMPERED"
    return "\n".join([
        f"# Operation Vajra v{m['version']} — Metrics Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Tools Installed / Total | {m['tools_installed']} / {m['tools_total']} |",
        f"| Mission Playbooks | {m['missions_total']} |",
        f"| Authorized Scope Entries | {m['scope_entries']} |",
        f"| Findings Total | {m['findings_total']} |",
        f"| Severity (C/H/M/L/I) | {sev['critical']}/{sev['high']}/{sev['medium']}/{sev['low']}/{sev['info']} |",
        f"| Audit Hash Chain | {audit_ok} ({m['audit'].get('entries', 0)} entries) |",
        "",
    ])


def findings_csv():
    """Export findings as RFC 4180 CSV text."""
    import csv
    import io
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "severity", "title", "target", "detail", "remediation", "timestamp"])
    def _csv_safe(val):
        s = str(val or "")
        return "'" + s if s and s[0] in ("=", "+", "-", "@", "\t", "\r") else s
    for f in finding_list():
        writer.writerow([
            _csv_safe(f.get("id", "")),
            _csv_safe(f.get("severity", "")),
            _csv_safe(f.get("title", "")),
            _csv_safe(f.get("target", "")),
            _csv_safe(f.get("detail", "")),
            _csv_safe(f.get("remediation", "")),
            _csv_safe(f.get("ts", f.get("timestamp", ""))),
        ])
    return buf.getvalue()


def doctor_summary():
    from . import missions, registry
    tools = registry.all_with_status()
    installed = [t["name"] for t in tools if t["installed"]]
    return {
        "version": "2.10.0",
        "home": vajra_home(),
        "audit": verify_audit(),
        "scope_count": len(scope_list()),
        "findings_count": len(finding_list()),
        "sessions_count": len(session_list()),
        "missions_count": len(missions.list_missions()),
        "tools_total": len(tools),
        "tools_installed": len(installed),
        "installed_names": installed,
    }


# ---------------------------------------------------------------- reports
def _read_audit_lines(limit=500):
    try:
        with open(_path("audit.log"), "r", encoding="utf-8") as f:
            return [l.rstrip("\n") for l in f if l.strip()][-limit:]
    except Exception:
        return []


def generate_report(fmt="md"):
    """Audit log + findings se Markdown, HTML, JSON ya SARIF 2.1.0 report banao."""
    lines = _read_audit_lines()
    findings = finding_list()
    chain = verify_audit()
    scope = scope_list()
    now = datetime.datetime.now()
    sev_counts = {s: sum(1 for x in findings if x.get("severity") == s) for s in SEVERITIES}

    if fmt == "sarif":
        path = _path("report_%s.sarif.json" % now.strftime("%Y%m%d_%H%M%S"))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(_build_sarif(findings, scope, chain), f, indent=2)
        return path

    if fmt == "json":
        path = _path("report_%s.json" % now.strftime("%Y%m%d_%H%M%S"))
        payload = {
            "tool": "Operation Vajra v2.10.0",
            "generated": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "scope": scope,
            "audit": chain,
            "severity_summary": sev_counts,
            "findings": findings,
            "recent_audit": lines[-200:],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        return path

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
def _build_scrubbed_env():
    env = {}
    for k, v in os.environ.items():
        ku = k.upper()
        if ku in _SENSITIVE_ENV_EXACT or ku.endswith(_SENSITIVE_ENV_SUFFIXES):
            continue
        env[k] = v
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("TERM", "dumb")
    return env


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
    env = _build_scrubbed_env()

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
            start_new_session=True,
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
                if hasattr(os, "killpg"):
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
            except (ProcessLookupError, OSError):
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

# -*- coding: utf-8 -*-
"""
VAJRA v2.0 (Operation Vajra) — Tool Registry
Phase-wise authorized security tool catalog, installation check, and search helpers.
"""

import os
import shutil

CATEGORIES = [
    {"id": "recon",    "name": "Recon & OSINT",          "emoji": "🔍", "desc": "Target ke baare mein passive & DNS intel jama karna"},
    {"id": "scan",     "name": "Scanning & Enumeration", "emoji": "📡", "desc": "Ports, services, directories, live hosts dhoondhna"},
    {"id": "vuln",     "name": "Vulnerability Analysis", "emoji": "🛡️", "desc": "CVEs, TLS issues aur misconfigurations dhoondhna"},
    {"id": "exploit",  "name": "Gaining Access",         "emoji": "⚡", "desc": "Exploitation & PoC validation — sirf authorized targets par"},
    {"id": "passwd",   "name": "Password Attacks",       "emoji": "🔑", "desc": "Hash auditing, custom wordlists, authorized recovery"},
    {"id": "wireless", "name": "Wireless Testing",       "emoji": "📶", "desc": "WiFi security auditing (root + monitor mode chahiye)"},
    {"id": "post",     "name": "Post-Exploitation",      "emoji": "🧲", "desc": "Privilege escalation checks & situational awareness"},
    {"id": "phone",    "name": "Phone Controls",         "emoji": "📱", "desc": "Termux:API se local device diagnostics"},
    {"id": "report",   "name": "Reporting & Audit",      "emoji": "📝", "desc": "Hash-chained audit ledger, findings & pentest report"},
]

TOOLS = [
    # ---------------- RECON / OSINT ----------------
    dict(name="theHarvester", cat="recon", check="theHarvester", tag="TA0043",
         desc="Emails, subdomains, hosts — public sources (crt.sh, Bing, DuckDuckGo) se",
         examples=["theHarvester -d example.com -b crtsh,bing",
                   "theHarvester -d example.com -b all -l 300"]),
    dict(name="subfinder", cat="recon", check="subfinder", tag="TA0043",
         desc="Fast passive subdomain discovery across public certificate/DNS sources",
         examples=["subfinder -d example.com -silent"]),
    dict(name="sherlock", cat="recon", check="sherlock", tag="TA0043",
         desc="300+ social/media sites par username OSINT",
         examples=["sherlock target_username"]),
    dict(name="holehe", cat="recon", check="holehe", tag="TA0043",
         desc="Email registration footprint check across public services",
         examples=["holehe someone@example.com"]),
    dict(name="phoneinfoga", cat="recon", check="phoneinfoga", tag="TA0043",
         desc="Phone number OSINT — carrier, country, public metadata",
         examples=["phoneinfoga scan -n +911234567890"]),
    dict(name="fierce", cat="recon", check="fierce", tag="TA0043",
         desc="DNS reconnaissance + subdomain mapping",
         examples=["fierce --domain example.com"]),
    dict(name="dnsenum", cat="recon", check="dnsenum", tag="TA0043",
         desc="DNS enumeration — NS, MX, zone transfer, subdomains",
         examples=["dnsenum example.com"]),
    dict(name="RED_HAWK", cat="recon", check="RED_HAWK", tag="TA0043",
         desc="All-in-one web reconnaissance suite (PHP based)",
         examples=["echo | RED_HAWK"]),
    dict(name="crtsh", cat="recon", check="curl", tag="TA0043",
         desc="Certificate Transparency (crt.sh) passive subdomain enumeration",
         examples=["curl -s 'https://crt.sh/?q=%25.example.com&output=json' | head -c 400"]),
    dict(name="torcrawl", cat="recon", check="torcrawl.py", tag="DARKWEB",
         desc="Tor onion crawler & Dark Web OSINT page collector (via authorized Tor SOCKS)",
         examples=["python3 torcrawl.py -u http://<onion-v3>.onion -c"]),
    dict(name="deepdarkcti", cat="recon", check="git", tag="DARKWEB",
         desc="Dark Web CTI curated cyber-threat intelligence & leak-site feed reference",
         examples=["git clone --depth 1 https://github.com/fastfire/deepdarkCTI"]),
    dict(name="breach-osint", cat="recon", check="curl", tag="DARKWEB",
         desc="Passive breach & credential exposure intelligence lookup (HIBP / DeHashed API)",
         examples=["curl -s 'https://haveibeenpwned.com/api/v3/breaches' | head -c 300"]),
    dict(name="garak", cat="vuln", check="garak", tag="AI-REDTEAM",
         desc="NVIDIA LLM vulnerability scanner (prompt injection, jailbreaks, leakage)",
         examples=["garak --model_type rest --probes promptinject"]),
    dict(name="pyrit", cat="vuln", check="python3", tag="AI-REDTEAM",
         desc="Microsoft Python Risk Identification Tool for generative AI red teaming",
         examples=["python3 -c 'import pyrit; print(pyrit.__file__)'"]),
    dict(name="promptfoo", cat="vuln", check="npx", tag="AI-REDTEAM",
         desc="Automated LLM red-team evaluation harness (OWASP LLM Top 10 suites)",
         examples=["npx promptfoo@latest redteam run"]),
    dict(name="trivy", cat="vuln", check="trivy", tag="DEVSECOPS",
         desc="Container, IaC, filesystem & SBOM vulnerability scanner (SARIF output)",
         examples=["trivy fs --severity HIGH,CRITICAL --format sarif ."]),
    dict(name="opengrep", cat="vuln", check="opengrep", tag="SAST-2026",
         desc="Fast syntax-aware SAST code analyzer (community Semgrep fork) with SARIF",
         examples=["opengrep scan --config auto --sarif ."]),
    dict(name="caido", cat="scan", check="caido-cli", tag="WEB-PROXY",
         desc="Modern lightweight Rust web security proxy alternative to Burp Suite",
         examples=["caido-cli --listen 127.0.0.1:8080"]),
    dict(name="syft", cat="vuln", check="syft", tag="SBOM-1.7",
         desc="Anchore SBOM generator (CycloneDX 1.7 / SPDX)",
         examples=["syft dir:. -o cyclonedx-json=sbom.json"]),
    dict(name="grype", cat="vuln", check="grype", tag="CVE-SCA",
         desc="Anchore vulnerability scanner for images, dirs & CycloneDX SBOMs",
         examples=["grype sbom:sbom.json --fail-on high"]),
    dict(name="osv-scanner", cat="vuln", check="osv-scanner", tag="SUPPLY-CHAIN",
         desc="Google OSV lockfile & SBOM vulnerability triage scanner",
         examples=["osv-scanner scan --format sarif ."]),
    dict(name="checkov", cat="vuln", check="checkov", tag="IAC-SEC",
         desc="Static IaC misconfiguration scanner (Terraform, K8s, Dockerfile)",
         examples=["checkov -d . --output sarif"]),
    dict(name="cosign", cat="report", check="cosign", tag="SLSA-1.2",
         desc="Sigstore keyless signature & provenance verification",
         examples=["cosign verify-blob --signature file.sig file"]),
    dict(name="sigma-cli", cat="report", check="sigma", tag="ATTACK-V20",
         desc="Sigma v2 detection rule validator & SIEM compiler (ATT&CK v20 / ATLAS)",
         examples=["sigma convert -t splunk rule.yml"]),
    dict(name="naabu", cat="scan", check="naabu", tag="T1046",
         desc="ProjectDiscovery fast SYN/CONNECT port discovery scanner",
         examples=["naabu -host example.com -top-ports 100 -rate 200"]),
    dict(name="tlsx", cat="vuln", check="tlsx", tag="PQC-TLS",
         desc="ProjectDiscovery fast TLS cert, cipher & hybrid PQC readiness probe",
         examples=["tlsx -u example.com -san -cn -json"]),
    dict(name="interactsh-client", cat="scan", check="interactsh-client", tag="OOB-AUTH",
         desc="Authorized out-of-band callback verifier for SSRF/blind testing",
         examples=["interactsh-client -json"]),
    dict(name="bloodhound-ce", cat="post", check="bloodhound-cli", tag="AD-GRAPH",
         desc="BloodHound CE attack-path graph mapping for authorized AD/Entra audits",
         examples=["bloodhound-cli --help"]),

    # ---------------- SCANNING / ENUM ----------------
    dict(name="nmap", cat="scan", check="nmap", tag="T1046",
         desc="Network mapper — ports, services, versions, OS, NSE scripts",
         examples=["nmap -sV -T4 example.com",
                   "nmap -A -p- 192.168.1.1",
                   "nmap --script vuln -sV example.com"]),
    dict(name="masscan", cat="scan", check="masscan", tag="T1046",
         desc="High-speed asynchronous TCP port scanner (rate-limit zaroori)",
         examples=["masscan -p80,443,8080 --rate=500 10.10.10.0/24"]),
    dict(name="httpx", cat="scan", check="httpx", tag="T1595",
         desc="Fast HTTP/HTTPS probe — status codes, titles, tech stack, TLS",
         examples=["httpx -u https://example.com -status-code -title -tech-detect"]),
    dict(name="whatweb", cat="scan", check="whatweb", tag="T1592",
         desc="Web technology, CMS, server & framework fingerprinting",
         examples=["whatweb -v https://example.com"]),
    dict(name="dirsearch", cat="scan", check="dirsearch", tag="T1083",
         desc="Web directories & hidden endpoints discovery",
         examples=["dirsearch -u https://example.com -e php,html,js,bak"]),
    dict(name="gobuster", cat="scan", check="gobuster", tag="T1083",
         desc="Fast directory/file + DNS subdomain enumeration",
         examples=["gobuster dir -u https://example.com -w ~/vajra-tools/wordlist.txt"]),
    dict(name="ffuf", cat="scan", check="ffuf", tag="T1083",
         desc="Fast web fuzzer — directories, vhosts, API parameters",
         examples=["ffuf -u https://example.com/FUZZ -w ~/vajra-tools/wordlist.txt -mc 200,301,302"]),
    dict(name="enum4linux", cat="scan", check="enum4linux", tag="T1135",
         desc="SMB/Windows enumeration — shares, users, groups",
         examples=["enum4linux -a 192.168.1.10"]),

    # ---------------- VULNERABILITY ANALYSIS ----------------
    dict(name="nikto", cat="vuln", check="nikto", tag="OWASP-A05",
         desc="Classic web server misconfiguration & header scanner",
         examples=["nikto -h https://example.com"]),
    dict(name="nuclei", cat="vuln", check="nuclei", tag="T1595",
         desc="Template-based vulnerability scanner — CVEs, misconfigs, exposed panels",
         examples=["nuclei -u https://example.com",
                   "nuclei -u https://example.com -t cves/ -severity critical,high"]),
    dict(name="wpscan", cat="vuln", check="wpscan", tag="OWASP-A06",
         desc="WordPress plugin, theme & configuration vulnerability scanner",
         examples=["wpscan --url https://example.com --enumerate vp,vt"]),
    dict(name="searchsploit", cat="vuln", check="searchsploit", tag="T1588",
         desc="Exploit-DB offline search — version-wise public advisories",
         examples=["searchsploit apache 2.4.49"]),
    dict(name="testssl.sh", cat="vuln", check="testssl.sh", tag="OWASP-A02",
         desc="SSL/TLS auditing — ciphers, protocols, Heartbleed, POODLE",
         examples=["testssl.sh https://example.com"]),
    dict(name="sslscan", cat="vuln", check="sslscan", tag="OWASP-A02",
         desc="Fast TLS protocol, cipher suite & certificate checker",
         examples=["sslscan example.com:443"]),

    # ---------------- GAINING ACCESS / API VALIDATION ----------------
    dict(name="sqlmap", cat="exploit", check="sqlmap", tag="OWASP-A03",
         desc="Authorized SQL injection detection & verification",
         examples=["sqlmap -u 'http://testphp.vulnweb.com/listproducts.php?cat=1' --batch"]),
    dict(name="jwt_tool", cat="exploit", check="jwt_tool", tag="OWASP-A07",
         desc="JSON Web Token (JWT) security validation & claim inspection",
         examples=["jwt_tool <JWT_TOKEN>"]),
    dict(name="hydra", cat="exploit", check="hydra", tag="T1110",
         desc="Authorized login strength testing across SSH, HTTP, FTP",
         examples=["hydra -l admin -P wordlist.txt ssh://192.168.1.10"]),
    dict(name="commix", cat="exploit", check="commix", tag="OWASP-A03",
         desc="Command injection vulnerability verification",
         examples=["commix --url='http://example.com/page.php?id=1' --batch"]),
    dict(name="metasploit", cat="exploit", check="msfconsole", tag="T1190",
         desc="Metasploit Framework (--full install; PoC verification)",
         examples=["msfconsole -q"]),

    # ---------------- PASSWORD AUDITING ----------------
    dict(name="john", cat="passwd", check="john", tag="T1110",
         desc="John the Ripper — authorized hash strength audit",
         examples=["john --wordlist=~/vajra-tools/wordlist.txt hashes.txt"]),
    dict(name="cupp", cat="passwd", check="cupp", tag="T1589",
         desc="Targeted wordlist generator for password policy awareness",
         examples=["cupp -i"]),
    dict(name="crunch", cat="passwd", check="crunch", tag="T1110",
         desc="Pattern-based custom wordlist generator",
         examples=["crunch 6 8 abc123 -o list.txt"]),

    # ---------------- WIRELESS ----------------
    dict(name="aircrack-ng", cat="wireless", check="aircrack-ng", tag="T1110",
         desc="WiFi security auditing suite (requires root + monitor adapter)",
         examples=["aircrack-ng capture.cap -w wordlist.txt"]),
    dict(name="wifite", cat="wireless", check="wifite", tag="T1110",
         desc="Automated wireless auditor (requires root + monitor adapter)",
         examples=["wifite"]),

    # ---------------- POST-EXPLOITATION ----------------
    dict(name="linpeas", cat="post", check="linpeas", tag="T1082",
         desc="Linux privilege escalation & hardening enumeration",
         examples=["linpeas"]),
    dict(name="les", cat="post", check="les", tag="T1068",
         desc="Linux Exploit Suggester — kernel patch gap checks",
         examples=["les"]),
    dict(name="winPEAS", cat="post", check=os.path.expanduser("~/vajra-tools/winPEASx64.exe"), tag="T1082",
         desc="Windows local privilege escalation audit binary (--full install)",
         examples=["ls -lh ~/vajra-tools/winPEASx64.exe"]),

    # ---------------- PHONE CONTROLS (Termux:API) ----------------
    dict(name="termux-camera-photo", cat="phone", check="termux-camera-photo", tag="TERMUX",
         desc="Local device camera diagnostic via Termux:API",
         examples=["termux-camera-photo -c 0 ~/shot.jpg"]),
    dict(name="termux-location", cat="phone", check="termux-location", tag="TERMUX",
         desc="Local GPS/network location diagnostic",
         examples=["termux-location"]),
    dict(name="termux-sms-list", cat="phone", check="termux-sms-list", tag="TERMUX",
         desc="Read SMS messages locally (requires Termux:API permission)",
         examples=["termux-sms-list -l 10"]),
    dict(name="termux-wifi-connectioninfo", cat="phone", check="termux-wifi-connectioninfo", tag="TERMUX",
         desc="Connected WiFi SSID, BSSID & link metrics",
         examples=["termux-wifi-connectioninfo"]),

    # ---------------- REPORTING & AUDIT ----------------
    dict(name="vajra-report", cat="report", check="vajra", tag="REPORT",
         desc="Generate Markdown & HTML pentest report with verified SHA-256 audit chain",
         examples=["vajra --report", "vajra --html-report", "vajra --verify-audit"]),
]


def is_installed(tool):
    chk = tool["check"]
    if os.path.isabs(chk):
        return os.path.exists(chk)
    return shutil.which(chk) is not None


def all_with_status():
    return [{**t, "installed": is_installed(t)} for t in TOOLS]


def search_tools(query="", cat=""):
    q = (query or "").strip().lower()
    items = all_with_status()
    if cat:
        items = [t for t in items if t["cat"] == cat]
    if q:
        items = [
            t for t in items
            if q in t["name"].lower() or q in t["desc"].lower() or q in t.get("tag", "").lower()
        ]
    return items


def category_summary():
    items = all_with_status()
    out = []
    for cat in CATEGORIES:
        sub = [t for t in items if t["cat"] == cat["id"]]
        out.append({
            **cat,
            "total": len(sub),
            "installed": sum(1 for t in sub if t["installed"]),
        })
    return out


def summary_lines():
    """LLM system prompt ke liye short installed/missing tool map."""
    by_cat = {c["id"]: [] for c in CATEGORIES}
    for t in all_with_status():
        mark = "✓" if t["installed"] else "✗"
        by_cat[t["cat"]].append("%s(%s)" % (t["name"], mark))
    out = []
    for c in CATEGORIES:
        out.append("- %s: %s" % (c["name"], ", ".join(by_cat[c["id"]])))
    return out


def status_table():
    items = all_with_status()
    inst = sum(1 for t in items if t["installed"])
    lines = ["VAJRA Tool Arsenal — %d/%d installed\n" % (inst, len(items))]
    for c in CATEGORIES:
        sub = [t for t in items if t["cat"] == c["id"]]
        lines.append("%s %s" % (c["emoji"], c["name"]))
        for t in sub:
            mark = "\033[1;32m✓\033[0m" if t["installed"] else "\033[2m✗\033[0m"
            tag = (" [%s]" % t["tag"]) if t.get("tag") else ""
            lines.append("   %s %-26s %s%s" % (mark, t["name"], t["desc"], tag))
    return "\n".join(lines)

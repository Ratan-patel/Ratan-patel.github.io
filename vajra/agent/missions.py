# -*- coding: utf-8 -*-
"""
Operation Vajra — Guided Mission Playbooks.
Structured, authorized assessment workflows across recon, web/API, network, TLS, and triage.
"""

MISSIONS = [
    {
        "id": "recon-sweep",
        "name": "Operation Vajra: Passive & DNS Recon",
        "phase": "Recon & OSINT",
        "owasp": "WSTG-INFO",
        "mitre": "TA0043",
        "summary": "Non-intrusive public footprinting, subdomain discovery, DNS records, and HTTP probe.",
        "steps": [
            "Check DNS records (A, AAAA, MX, TXT, NS, DMARC/SPF) via dig/dnsenum",
            "Enumerate passive subdomains via subfinder / theHarvester (crt.sh)",
            "Probe live HTTP endpoints and fingerprint stack with httpx / whatweb",
            "Record discovered assets and exposed subdomains into findings ledger",
        ],
    },
    {
        "id": "web-api-audit",
        "name": "Operation Vajra: Web & API Audit",
        "phase": "Web / API Assessment",
        "owasp": "OWASP Top 10 (2021)",
        "mitre": "T1190",
        "summary": "Authorized web server headers, content discovery, template CVE scan, and JWT/API checks.",
        "steps": [
            "Fingerprint server technologies and security headers (whatweb, curl -I)",
            "Verify TLS ciphers and certificate posture (sslscan / testssl.sh)",
            "Run rate-limited content/API discovery (ffuf / gobuster / dirsearch)",
            "Run targeted template checks (nuclei -severity critical,high,medium)",
            "Log validated findings with severity and remediation steps",
        ],
    },
    {
        "id": "network-surface",
        "name": "Operation Vajra: Network Surface Map",
        "phase": "Scanning & Enumeration",
        "owasp": "CIS Network",
        "mitre": "T1046",
        "summary": "Authorized port, service-version, banner, and known-CVE advisory mapping.",
        "steps": [
            "Discover open TCP ports and service versions with nmap -sV -T4",
            "Run safe default/vuln NSE scripts on exposed services",
            "Cross-reference detected software versions via searchsploit",
            "Document exposed ports, unneeded services, and hardening recommendations",
        ],
    },
    {
        "id": "cloud-ssl-audit",
        "name": "Operation Vajra: TLS & Security Headers",
        "phase": "Vulnerability Analysis",
        "owasp": "OWASP-A02 / A05",
        "mitre": "T1592",
        "summary": "Focused cryptographic posture check: TLS versions, weak ciphers, HSTS, CSP, CORS.",
        "steps": [
            "Audit supported TLS protocols & ciphers via sslscan / testssl.sh",
            "Inspect HTTP response headers (HSTS, CSP, X-Frame-Options, CORS)",
            "Verify certificate expiry, SANs, and OCSP stapling via openssl s_client",
            "Record weak cipher / missing header findings with exact fix headers",
        ],
    },
    {
        "id": "quick-triage",
        "name": "Operation Vajra: Rapid 5-Step Triage",
        "phase": "Full Lifecycle Summary",
        "owasp": "OWASP / PTES",
        "mitre": "TA0043 -> T1595",
        "summary": "Fast authorized baseline check combining DNS, TLS, top ports, headers, and report.",
        "steps": [
            "Verify target is added to authorized scope",
            "Run DNS + HTTP header baseline",
            "Scan top-1000 TCP ports with nmap -sV",
            "Check high-severity nuclei templates",
            "Record findings and generate HTML/Markdown executive report",
        ],
    },
]

_MISSION_INDEX = {m["id"]: m for m in MISSIONS}


def list_missions():
    return list(MISSIONS)


def get_mission(mission_id):
    return _MISSION_INDEX.get((mission_id or "").strip().lower())


def mission_prompt(mission_id, target):
    m = get_mission(mission_id)
    if not m:
        raise ValueError("Unknown mission: %s" % mission_id)
    target = (target or "").strip() or "<authorized-target>"
    numbered = "\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(m["steps"]))
    return (
        "MISSION BRIEF — %s (%s | %s)\n"
        "Authorized target: %s\n\n"
        "Execute this authorized playbook step by step, verifying each output before moving on, "
        "and call record_finding() whenever you confirm a real issue or notable exposure:\n%s"
    ) % (m["name"], m["owasp"], m["mitre"], target, numbered)

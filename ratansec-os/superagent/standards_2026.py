"""Dec 2026 standards helpers: MCP 2026-07-28 stateless audit, PQC (FIPS 203/204), CycloneDX 1.6 CBOM."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any


def audit_mcp_2026(config_text: str) -> dict[str, Any]:
    txt = str(config_text or "")
    findings: list[dict[str, str]] = []
    if re.search(r"Mcp-Session-Id", txt, re.I):
        findings.append({"severity": "high", "rule": "MCP-2026-STATELESS-01", "detail": "Legacy Mcp-Session-Id removed in MCP 2026-07-28."})
    if not re.search(r"oauth\s*2\.1|pkce", txt, re.I):
        findings.append({"severity": "high", "rule": "MCP-2026-AUTH-02", "detail": "Missing OAuth 2.1 + PKCE marker."})
    if not re.search(r"\biss\b|rfc\s*9207", txt, re.I):
        findings.append({"severity": "medium", "rule": "MCP-2026-MIXUP-03", "detail": "Missing RFC 9207 'iss' issuer validation."})
    if not re.search(r"Mcp-Method|Mcp-Name", txt, re.I):
        findings.append({"severity": "medium", "rule": "MCP-2026-GATEWAY-04", "detail": "Missing Mcp-Method / Mcp-Name routing headers."})
    if re.search(r"implicit|password\s+grant", txt, re.I):
        findings.append({"severity": "critical", "rule": "MCP-2026-LEGACY-05", "detail": "Deprecated implicit/password grant."})
    if re.search(r"allow_all|\*|shell\s*[:=]\s*true", txt, re.I):
        findings.append({"severity": "critical", "rule": "MCP-2026-SCOPE-06", "detail": "Over-broad wildcard or shell execution scope."})
    verdict = "critical" if any(f["severity"] == "critical" for f in findings) else ("needs-hardening" if any(f["severity"] == "high" for f in findings) else ("review" if findings else "compliant"))
    return {"spec": "MCP 2026-07-28", "verdict": verdict, "findings": findings}


def audit_pqc_snippet(config_text: str) -> dict[str, Any]:
    txt = str(config_text or "")
    rules = (
        ("MD5", r"\bmd5\b", "critical", "SHA-256 / SHA-384"),
        ("SHA-1", r"\bsha-?1\b", "critical", "SHA-256 / SHA-384"),
        ("RC4/3DES", r"\b(?:rc4|3des|des-cbc)\b", "critical", "AES-256-GCM"),
        ("TLS < 1.2", r"\btlsv?1(?:\.[01])?(?!\.\d)\b", "critical", "TLS 1.3 + hybrid PQC"),
        ("RSA-1024/2048", r"\brsa[-_ ]?(?:1024|2048)\b", "high", "FIPS 204 ML-DSA-65/87"),
        ("Classic ECC/DH", r"\b(?:ecdsa|ecdh|dhparam|dhe-rsa)\b", "high", "Hybrid X25519MLKEM768"),
    )
    vulns = [{"algorithm": name, "risk": risk, "replacement": rep} for name, rx, risk, rep in rules if re.search(rx, txt, re.I)]
    hybrid = bool(re.search(r"ml-?kem|x25519mlkem768|ml-?dsa|slh-?dsa", txt, re.I))
    score = max(0, min(100, 100 - sum(28 if v["risk"] == "critical" else 14 for v in vulns) + (10 if hybrid else 0)))
    status = "critical" if any(v["risk"] == "critical" for v in vulns) else ("pqc-ready" if hybrid and not vulns else ("migration-needed" if vulns else "review"))
    return {"standard": "NIST FIPS 203/204", "hybrid_pqc": hybrid, "score": score, "status": status, "vulnerable": vulns}


def build_cyclonedx_cbom(app_name: str, algorithms: list[str], spec_version: str = "1.7") -> dict[str, Any]:
    pqc_rx = re.compile(r"ml-?kem|ml-?dsa|slh-?dsa|x25519mlkem", re.I)
    safe_rx = re.compile(r"ml-?kem|ml-?dsa|slh-?dsa|x25519mlkem|aes-?256|sha-?(?:256|384|512)|chacha20", re.I)
    ver = spec_version if spec_version in ("1.6", "1.7") else "1.7"
    return {
        "bomFormat": "CycloneDX",
        "specVersion": ver,
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "component": {"type": "application", "name": app_name},
        },
        "components": [
            {
                "type": "cryptographic-asset",
                "bom-ref": f"crypto-{i}",
                "name": alg,
                "cryptoProperties": {
                    "assetType": "algorithm",
                    "algorithmProperties": {"nistQuantumSecurityLevel": 3 if pqc_rx.search(alg) else (1 if safe_rx.search(alg) else 0)},
                },
            }
            for i, alg in enumerate(algorithms, start=1)
        ],
    }


def triage_cvss_epss_kev(cvss: float, epss_pct: float, in_cisa_kev: bool = False, exposed: bool = False) -> dict[str, Any]:
    c = max(0.0, min(10.0, float(cvss)))
    e = max(0.0, min(100.0, float(epss_pct)))
    composite = min(100, round(c * 4.5 + e * 0.4 + (25 if in_cisa_kev else 0) + (10 if exposed else 0)))
    if in_cisa_kev or (c >= 9.0 and e >= 20.0) or composite >= 80:
        priority, sla_hours = "P0-Immediate", 24
    elif c >= 7.0 or e >= 10.0 or composite >= 55:
        priority, sla_hours = "P1-7d", 168
    elif c >= 4.0 or e >= 1.0 or composite >= 30:
        priority, sla_hours = "P2-30d", 720
    else:
        priority, sla_hours = "P3-Backlog", 2160
    return {
        "standard": "CVSS v4.0 + EPSS v4 + CISA KEV",
        "cvss": c,
        "epss_percent": e,
        "in_cisa_kev": bool(in_cisa_kev),
        "composite_score": composite,
        "priority": priority,
        "sla_hours": sla_hours,
        "eu_cra_art14_required": bool(in_cisa_kev and (exposed or c >= 7.0)),
    }


def build_openvex(product: str, cve: str, status: str = "not_affected", justification: str = "vulnerable_code_not_in_execute_path") -> dict[str, Any]:
    safe_cve = re.sub(r"[^A-Z0-9-]", "", str(cve).upper()) or "CVE-2026-0000"
    safe_prod = re.sub(r"[^a-z0-9._-]+", "-", str(product).lower()).strip("-") or "superagent"
    stmt: dict[str, Any] = {
        "vulnerability": {"name": safe_cve},
        "products": [{"@id": f"pkg:generic/{safe_prod}"}],
        "status": status,
    }
    if status == "not_affected":
        stmt["justification"] = justification
    return {
        "@context": "https://openvex.dev/ns/v0.2.0",
        "@id": f"https://ratan-patel.github.io/vex/{safe_cve.lower()}",
        "author": "RatanSec Super Agent",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "version": 1,
        "statements": [stmt],
    }


def build_sigma_v2(title: str, indicator: str, attack_tag: str = "attack.ta0005", level: str = "high") -> str:
    clean_title = re.sub(r"[\r\n:]+", " ", str(title)).strip()[:120] or "Detection Rule"
    clean_ind = re.sub(r'[\r\n"]+', " ", str(indicator)).strip()[:200]
    tag = re.sub(r"[^a-z0-9._-]", "", str(attack_tag).lower()) or "attack.ta0005"
    today = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    return "\n".join([
        f"title: {clean_title}",
        "status: experimental",
        f"date: {today}",
        "tags:",
        f"  - {tag}",
        "logsource:",
        "  category: ai_gateway",
        "detection:",
        "  selection:",
        f'    message|contains: "{clean_ind}"',
        "  condition: selection",
        f"level: {level}",
    ])


def audit_owasp_top10_2025(config_text: str) -> dict[str, Any]:
    txt = str(config_text or "")
    rules = (
        ("A01:2025", "Broken Access Control / SSRF", "critical", r"169\.254\.169\.254|allow_all\s*[:=]\s*true"),
        ("A02:2025", "Security Misconfiguration", "high", r"debug\s*[:=]\s*true|tls\s*1\.[01](?!\.\d)"),
        ("A03:2025", "Software Supply Chain Failures", "high", r"http://registry|curl\s+[^|\n]+\|\s*(?:sh|bash)"),
        ("A04:2025", "Cryptographic Failures", "critical", r"\b(?:md5|sha-?1|rc4|3des)\b"),
        ("A10:2025", "Mishandling of Exceptional Conditions", "medium", r"except\s*:\s*pass|fail[-_ ]?open"),
    )
    findings = [{"id": rid, "category": cat, "severity": sev} for rid, cat, sev, rx in rules if re.search(rx, txt, re.I)]
    return {
        "standard": "OWASP Top 10:2025 / ASVS 5.0",
        "findings": findings,
        "status": "critical" if any(f["severity"] == "critical" for f in findings) else ("review" if findings else "pass"),
    }

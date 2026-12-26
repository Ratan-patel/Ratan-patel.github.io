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


def build_cyclonedx_cbom(app_name: str, algorithms: list[str]) -> dict[str, Any]:
    pqc_rx = re.compile(r"ml-?kem|ml-?dsa|slh-?dsa|x25519mlkem", re.I)
    safe_rx = re.compile(r"ml-?kem|ml-?dsa|slh-?dsa|x25519mlkem|aes-?256|sha-?(?:256|384|512)|chacha20", re.I)
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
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

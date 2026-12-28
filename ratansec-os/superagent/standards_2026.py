"""Dec 2026 standards helpers: MCP 2026-07-28 stateless audit, PQC (FIPS 203/204), CycloneDX 1.6 CBOM."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

_NEGATION_PREFIX_RX = re.compile(
    r"(?:^|[\s,(;{])(?:no|not|without|never|disable[ds]?|disallow(?:ed)?|forbid(?:den|s)?|"
    r"reject(?:ed|s)?|block(?:ed)?|deny|denied|drop(?:ped)?|remove[ds]?|avoid|off)\b"
    r"[\s:=-]*(?:[A-Za-z0-9_.-]+\s+){0,2}$",
    re.I,
)
_DISABLE_KEY_VALUE_RX = re.compile(r"^\s*[:=]\s*['\"]?(?:false|0|no|off|none|null|disabled?)['\"]?(?:\s|$|[,;}])", re.I)

_SAFE_CRYPTO_RX = re.compile(
    r"\b(?:aes[-_ ]?(?:128|192|256)|sha-?(?:256|384|512)|sha3[-_ ]?(?:256|384|512)|"
    r"chacha20|poly1305|tls[\s_v-]*1\.[23]|ml-?kem|x25519mlkem768|ml-?dsa|slh-?dsa|falcon)\b",
    re.I,
)
_HYBRID_PQC_RX = re.compile(r"ml-?kem|x25519mlkem768|ml-?dsa|slh-?dsa", re.I)


def strip_comments(text: str) -> str:
    """Strip /* ... */, //, and # comments while preserving URL schemes like https://."""
    src = str(text or "")
    out: list[str] = []
    i = 0
    n = len(src)
    in_str: str | None = None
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
            prev = src[i - 1] if i > 0 else "\n"
            if prev != ":":
                nl = src.find("\n", i + 2)
                if nl == -1:
                    break
                i = nl
                continue
        if ch == "#":
            prev = src[i - 1] if i > 0 else "\n"
            if prev in ("\n", "\r", " ", "\t", ";"):
                nl = src.find("\n", i + 1)
                if nl == -1:
                    break
                i = nl
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _is_negated(text: str, start: int, end: int) -> bool:
    line_start = text.rfind("\n", 0, start) + 1
    clause_prefix = text[line_start:start]
    for sep in (";", ","):
        idx = clause_prefix.rfind(sep)
        if idx != -1:
            clause_prefix = clause_prefix[idx + 1:]
    # Direct !token or -token prefix (e.g. -TLSv1.0, !SSLv3)
    if start > line_start and text[start - 1] in ("!", "-"):
        before_sig = text[start - 2] if start - 2 >= line_start else " "
        if before_sig in (" ", "\t", ",", ";", ":", "("):
            return True
    if _NEGATION_PREFIX_RX.search(clause_prefix):
        return True
    line_end = text.find("\n", end)
    tail = text[end:] if line_end == -1 else text[end:line_end]
    if _DISABLE_KEY_VALUE_RX.match(tail):
        return True
    return False


def _has_active_match(pattern: str, text: str) -> bool:
    for m in re.finditer(pattern, text, re.I):
        if not _is_negated(text, m.start(), m.end()):
            return True
    return False


def _is_wildcard_scope_value(val: Any) -> bool:
    if isinstance(val, str):
        s = val.strip()
        if s == "*":
            return True
        if "*/*" in s:
            s = s.replace("*/*", "")
        tokens = [t.strip() for t in re.split(r"[\s,;]+", s) if t.strip()]
        return "*" in tokens
    if isinstance(val, list):
        return any(_is_wildcard_scope_value(item) for item in val)
    return False


def _inspect_mcp_json(obj: Any) -> dict[str, bool]:
    flags = {
        "session_id": False,
        "legacy_oauth": False,
        "wildcard_scope": False,
        "shell_enabled": False,
    }
    scope_keys = {"scope", "scopes", "permission", "permissions", "allowed_origins", "cors", "access-control-allow-origin", "tools", "resources"}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                kl = str(k).strip().lower()
                if kl == "mcp-session-id":
                    if v not in (False, None, "", 0) and str(v).strip().lower() not in ("false", "0", "no", "off", "none", "disabled", "disable"):
                        flags["session_id"] = True
                elif kl == "allow_all":
                    if v is True or str(v).strip().lower() in ("true", "1", "yes"):
                        flags["wildcard_scope"] = True
                elif kl == "shell":
                    if v is True or str(v).strip().lower() in ("true", "1", "yes"):
                        flags["shell_enabled"] = True
                elif kl in ("grant_type", "grant_types", "flow", "oauth_flow"):
                    vs = json.dumps(v) if isinstance(v, (list, dict)) else str(v)
                    if re.search(r"\b(?:implicit|password)\b", vs, re.I):
                        flags["legacy_oauth"] = True
                elif kl in scope_keys and _is_wildcard_scope_value(v):
                    flags["wildcard_scope"] = True
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(obj)
    return flags


def audit_mcp_2026(config_text: str) -> dict[str, Any]:
    cleaned = strip_comments(config_text)
    findings: list[dict[str, str]] = []

    parsed_json: Any = None
    is_json = False
    stripped = cleaned.strip()
    if stripped.startswith(("{", "[")):
        try:
            parsed_json = json.loads(stripped)
            is_json = True
        except ValueError:
            is_json = False

    if is_json:
        jflags = _inspect_mcp_json(parsed_json)
        has_session_id = jflags["session_id"]
        has_legacy_oauth = jflags["legacy_oauth"]
        has_wildcard_or_shell = jflags["wildcard_scope"] or jflags["shell_enabled"]
    else:
        has_session_id = _has_active_match(r"\bMcp-Session-Id\b", cleaned)
        has_legacy_oauth = _has_active_match(r"\b(?:implicit|password\s+grant)\b", cleaned)
        # Avoid bare '*' in comments, markdown bullets, or Accept: */* MIME types.
        no_mime = re.sub(r"\*/\*", "", cleaned)
        has_wildcard_or_shell = (
            _has_active_match(r"\ballow_all\b(?:\s*[:=]\s*['\"]?(?:true|1|yes)['\"]?)?", no_mime)
            or _has_active_match(r"\bshell\s*[:=]\s*['\"]?(?:true|1|yes)['\"]?", no_mime)
            or bool(
                re.search(
                    r"\b(?:scopes?|permissions?|allowed_origins?|access-control-allow-origin|tools?|resources?)\s*[:=]\s*['\"\[]?\s*\*(?!\/)",
                    no_mime,
                    re.I,
                )
            )
        )

    if has_session_id:
        findings.append({"severity": "high", "rule": "MCP-2026-STATELESS-01", "detail": "Legacy Mcp-Session-Id removed in MCP 2026-07-28."})

    has_oauth21 = bool(re.search(r"oauth\s*2\.1", cleaned, re.I))
    has_pkce = bool(re.search(r"\bpkce\b", cleaned, re.I))
    if not (has_oauth21 and has_pkce):
        missing = [lbl for ok, lbl in ((has_oauth21, "OAuth 2.1"), (has_pkce, "PKCE")) if not ok]
        findings.append({"severity": "high", "rule": "MCP-2026-AUTH-02", "detail": f"Missing required marker(s): {' + '.join(missing)}."})

    if not re.search(r"\biss\b|rfc\s*9207", cleaned, re.I):
        findings.append({"severity": "medium", "rule": "MCP-2026-MIXUP-03", "detail": "Missing RFC 9207 'iss' issuer validation."})

    has_method = bool(re.search(r"\bMcp-Method\b", cleaned, re.I))
    has_name = bool(re.search(r"\bMcp-Name\b", cleaned, re.I))
    if not (has_method and has_name):
        missing_hdrs = [lbl for ok, lbl in ((has_method, "Mcp-Method"), (has_name, "Mcp-Name")) if not ok]
        findings.append({"severity": "medium", "rule": "MCP-2026-GATEWAY-04", "detail": f"Missing required routing header(s): {', '.join(missing_hdrs)}."})

    if has_legacy_oauth:
        findings.append({"severity": "critical", "rule": "MCP-2026-LEGACY-05", "detail": "Deprecated implicit/password grant."})
    if has_wildcard_or_shell:
        findings.append({"severity": "critical", "rule": "MCP-2026-SCOPE-06", "detail": "Over-broad wildcard or shell execution scope."})

    verdict = (
        "critical" if any(f["severity"] == "critical" for f in findings)
        else ("needs-hardening" if any(f["severity"] == "high" for f in findings)
              else ("review" if findings else "compliant"))
    )
    return {"spec": "MCP 2026-07-28", "verdict": verdict, "findings": findings}


def audit_pqc_snippet(config_text: str) -> dict[str, Any]:
    cleaned = strip_comments(config_text).strip()
    if not cleaned:
        return {"standard": "NIST FIPS 203/204", "hybrid_pqc": False, "score": None, "status": "no-crypto-detected", "vulnerable": []}

    rules = (
        ("MD5", r"\bmd5\b", "critical", "SHA-256 / SHA-384"),
        ("SHA-1", r"\bsha-?1\b", "critical", "SHA-256 / SHA-384"),
        ("RC4/3DES", r"\b(?:rc4|3des|des-cbc|tripledes|desede)\b", "critical", "AES-256-GCM"),
        ("SSLv2/SSLv3", r"\bssl(?:v|\s+|[-_])?[23](?:\.0)?\b", "critical", "TLS 1.3 + hybrid PQC"),
        ("TLS 1.0/1.1", r"\btls(?:v|\s+|[-_])?1(?:\.[01])?(?!\.\d)\b", "critical", "TLS 1.3 + hybrid PQC"),
        ("RSA-1024/2048", r"\brsa[-_ ]?(?:1024|2048)\b", "high", "FIPS 204 ML-DSA-65/87"),
        ("RSA-3072/4096", r"\brsa[-_ ]?(?:3072|4096)\b", "medium", "FIPS 204 ML-DSA-65/87"),
        ("Classic ECC/DH", r"\b(?:ecdsa|ecdh|dhparam|dhe-rsa)\b", "high", "Hybrid X25519MLKEM768 / ML-DSA-65"),
        ("Classic X25519/Ed25519/P-256", r"(?<![A-Za-z0-9])(?:x25519(?!\s*ml-?kem)|ed25519|secp256r1|prime256v1|p-256)(?![A-Za-z0-9])", "high", "Hybrid X25519MLKEM768 / ML-DSA-65"),
    )
    vulns = [
        {"algorithm": name, "risk": risk, "replacement": rep}
        for name, rx, risk, rep in rules
        if _has_active_match(rx, cleaned)
    ]
    hybrid = _has_active_match(_HYBRID_PQC_RX.pattern, cleaned)
    has_safe = bool(_SAFE_CRYPTO_RX.search(cleaned))

    if not vulns and not hybrid and not has_safe:
        return {"standard": "NIST FIPS 203/204", "hybrid_pqc": False, "score": None, "status": "no-crypto-detected", "vulnerable": []}

    penalty = sum(28 if v["risk"] == "critical" else (14 if v["risk"] == "high" else 10) for v in vulns)
    score = max(0, min(100, 100 - penalty + (10 if hybrid else 0)))
    status = (
        "critical" if any(v["risk"] == "critical" for v in vulns)
        else ("pqc-ready" if hybrid and not vulns
              else ("migration-needed" if vulns else "review"))
    )
    return {"standard": "NIST FIPS 203/204", "hybrid_pqc": hybrid, "score": score, "status": status, "vulnerable": vulns}


def _cbom_algorithm_props(alg: str) -> dict[str, Any]:
    name = str(alg or "").strip()
    low = name.lower()

    # Exact NIST quantum security levels (1, 2, 3, 5; 0 for quantum-vulnerable/broken).
    if re.search(r"ml-?kem[-_ ]?1024", low):
        return {"primitive": "kem", "parameterSetIdentifier": "1024", "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"], "nistQuantumSecurityLevel": 5}
    if re.search(r"x25519\s*ml-?kem[-_ ]?768|ml-?kem[-_ ]?768", low):
        return {"primitive": "kem", "parameterSetIdentifier": "768", "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"], "nistQuantumSecurityLevel": 3}
    if re.search(r"ml-?kem[-_ ]?512", low):
        return {"primitive": "kem", "parameterSetIdentifier": "512", "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"], "nistQuantumSecurityLevel": 1}
    if re.search(r"ml-?dsa[-_ ]?87", low):
        return {"primitive": "signature", "parameterSetIdentifier": "87", "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 5}
    if re.search(r"ml-?dsa[-_ ]?65", low):
        return {"primitive": "signature", "parameterSetIdentifier": "65", "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 3}
    if re.search(r"ml-?dsa[-_ ]?44", low):
        return {"primitive": "signature", "parameterSetIdentifier": "44", "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 2}
    if re.search(r"slh-?dsa[-_ ]?(?:sha2-|shake-)?256", low):
        return {"primitive": "signature", "parameterSetIdentifier": "256", "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 5}
    if re.search(r"slh-?dsa[-_ ]?(?:sha2-|shake-)?192", low):
        return {"primitive": "signature", "parameterSetIdentifier": "192", "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 3}
    if re.search(r"slh-?dsa[-_ ]?(?:sha2-|shake-)?128", low):
        return {"primitive": "signature", "parameterSetIdentifier": "128", "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 1}

    m_aes = re.search(r"aes[-_ ]?(128|192|256)(?:[-_ ]?(gcm|ccm|cbc|ctr|ecb))?", low)
    if m_aes:
        bits, mode = m_aes.group(1), (m_aes.group(2) or "")
        level = {"128": 1, "192": 3, "256": 5}[bits]
        is_aead = mode in ("gcm", "ccm")
        funcs = ["keygen", "encrypt", "decrypt", "tag"] if is_aead else ["keygen", "encrypt", "decrypt"]
        return {"primitive": "ae" if is_aead else "block-cipher", "parameterSetIdentifier": bits, "cryptoFunctions": funcs, "nistQuantumSecurityLevel": level}

    if "chacha20" in low:
        is_aead = "poly1305" in low
        return {"primitive": "ae" if is_aead else "stream-cipher", "parameterSetIdentifier": "256", "cryptoFunctions": ["encrypt", "decrypt", "tag"] if is_aead else ["encrypt", "decrypt"], "nistQuantumSecurityLevel": 1}

    m_sha = re.search(r"sha3?[-_ ]?(256|384|512)", low)
    if m_sha:
        bits = m_sha.group(1)
        level = {"256": 2, "384": 3, "512": 5}[bits]
        return {"primitive": "hash", "parameterSetIdentifier": bits, "cryptoFunctions": ["digest"], "nistQuantumSecurityLevel": level}

    if re.search(r"\bsha-?1\b", low):
        return {"primitive": "hash", "parameterSetIdentifier": "1", "cryptoFunctions": ["digest"], "nistQuantumSecurityLevel": 0}
    if re.search(r"\bmd5\b", low):
        return {"primitive": "hash", "parameterSetIdentifier": "128", "cryptoFunctions": ["digest"], "nistQuantumSecurityLevel": 0}

    m_rsa = re.search(r"rsa[-_ ]?(1024|2048|3072|4096)", low)
    if m_rsa:
        return {"primitive": "pke", "parameterSetIdentifier": m_rsa.group(1), "cryptoFunctions": ["keygen", "encrypt", "decrypt", "sign", "verify"], "nistQuantumSecurityLevel": 0}
    if "ecdsa" in low or "ed25519" in low:
        param = "25519" if "25519" in low else ("p-384" if "384" in low else "p-256")
        return {"primitive": "signature", "parameterSetIdentifier": param, "cryptoFunctions": ["keygen", "sign", "verify"], "nistQuantumSecurityLevel": 0}
    if "ecdh" in low or "x25519" in low:
        param = "25519" if "25519" in low else ("p-384" if "384" in low else "p-256")
        return {"primitive": "key-agree", "parameterSetIdentifier": param, "cryptoFunctions": ["keygen", "keyderive"], "nistQuantumSecurityLevel": 0}
    if re.search(r"\b(?:rc4|3des|des-cbc|desede)\b", low):
        return {"primitive": "block-cipher" if "des" in low else "stream-cipher", "parameterSetIdentifier": "168" if "3des" in low or "desede" in low else "56", "cryptoFunctions": ["encrypt", "decrypt"], "nistQuantumSecurityLevel": 0}

    return {"primitive": "unknown", "parameterSetIdentifier": "", "cryptoFunctions": [], "nistQuantumSecurityLevel": 0}


def build_cyclonedx_cbom(app_name: str, algorithms: list[str]) -> dict[str, Any]:
    return {
        "$schema": "http://cyclonedx.org/schema/bom-1.6.schema.json",
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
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
                    "algorithmProperties": _cbom_algorithm_props(alg),
                },
            }
            for i, alg in enumerate(algorithms, start=1)
        ],
    }


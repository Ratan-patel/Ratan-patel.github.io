"""Super Agent — smoke tests (koi external dependency nahi, network nahi).

Chalao:
    python -m superagent.tests.test_smoke          # repo root se (ratansec-os/)
    python superagent/tests/test_smoke.py
"""

from __future__ import annotations

import os
import sys
import tempfile
import time

os.environ.setdefault("SUPERAGENT_DATA_DIR", tempfile.mkdtemp(prefix="sa-test-"))
os.environ.setdefault("SUPERAGENT_REQUIRE_ROE", "1")
os.environ.setdefault("SUPERAGENT_ALLOWED_TARGETS", "")

FAILS: list[str] = []


def check(condition: bool, label: str) -> None:
    if condition:
        print(f"  ✔ {label}")
    else:
        print(f"  ✖ {label}")
        FAILS.append(label)


def main() -> int:
    from superagent import approvals, catalog, records, runner, scope
    from superagent.settings import Settings, effective_approval, settings

    print("\n[0] settings & auth invariants")
    from superagent.settings import VERSION
    check(VERSION == "2.7.0", f"version bumped ({VERSION})")
    check(Settings(mobile_token="mob-tok").auth_required, "mobile_token enforces auth_required")
    check(not Settings().auth_required, "empty auth leaves auth_required=False")
    check(effective_approval(True, True), "intrusive tool never bypasses approval")
    from superagent.settings import _detect_provider
    _prev_groq = os.environ.get("GROQ_API_KEY")
    _prev_free = os.environ.get("SUPERAGENT_FREE_AI")
    try:
        for _k in ("SUPERAGENT_API_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY", "HF_TOKEN", "HUGGINGFACE_TOKEN", "POLLINATIONS_API_KEY"):
            os.environ.pop(_k, None)
        os.environ["SUPERAGENT_FREE_AI"] = "1"
        _fk, _fsrc, _fbase, _fmodel = _detect_provider()
        check(_fsrc == "POLLINATIONS_FREE" and "pollinations.ai" in _fbase and bool(_fmodel), "free auto AI activates without key")
        os.environ["GROQ_API_KEY"] = "gsk_test_only"
        _gk, _gsrc, _gbase, _gmodel = _detect_provider()
        check(_gsrc == "GROQ_API_KEY" and "api.groq.com" in _gbase, "GROQ_API_KEY auto-selects Groq endpoint")
        from superagent.settings import provider_chain
        from superagent.agent import _parse_call, redact_text_secrets
        _chain = provider_chain(include_free=True)
        check(len(_chain) >= 3 and _chain[-1]["name"] == "LLM7_FREE", "multi-provider failover chain built")
        _red, _rcnt = redact_text_secrets("key=sk-1234567890abcdefghijklmnop safe=ok")
        check(_rcnt == 1 and "[REDACTED:SK_KEY]" in _red and "safe=ok" in _red, "ASI03 secret redaction scrubs keys")
        _cname, _cargs, _ = _parse_call({"function": {"name": "check_scope", "arguments": '```json\n{"target": "lab.local",}\n```'}})
        check(_cname == "check_scope" and _cargs.get("target") == "lab.local", "ASI02 tool-arg JSON repair works")
    finally:
        if _prev_groq is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = _prev_groq
        if _prev_free is None:
            os.environ.pop("SUPERAGENT_FREE_AI", None)
        else:
            os.environ["SUPERAGENT_FREE_AI"] = _prev_free

    print("\n[1] catalog")
    check(catalog.TOTAL_TOOLS >= 100, f"tools catalog {catalog.TOTAL_TOOLS} entries (>=100)")
    check(all(t.section in catalog.SECTIONS for t in catalog.TOOLS.values()), "har tool ka section valid hai")
    check(catalog.INTRUSIVE_COUNT >= 10, f"{catalog.INTRUSIVE_COUNT} intrusive tools flagged")
    sections = catalog.sections_payload()
    check(len(sections) == len(catalog.SECTIONS), "sections payload complete")
    check(all(s["count"] > 0 for s in sections), "har section me kam se kam 1 tool hai")

    print("\n[2] scope")
    blocked = scope.check("169.254.169.254", "recon")
    check(not blocked.allowed and blocked.code == "blocked", "cloud metadata hard-blocked")
    unknown = scope.check("example.com", "recon")
    check(not unknown.allowed, "no RoE -> denied (default deny)")
    check(scope.check("not a target", "recon").code == "invalid", "invalid target rejected")
    check(scope.host_matches("api.acme.in", "*.acme.in"), "wildcard match")
    check(scope.host_matches("10.0.0.7", "10.0.0.0/24"), "CIDR match")

    print("\n[3] authorization records")
    now = time.time()
    record = records.records.create(
        client="Test Client", contact="soc@test.in", scope=["lab.local", "10.9.9.0/24"],
        sections=["recon", "vuln"], start=now - 60, end=now + 86400,
        signer="CISO", signature="TEST-REF-1",
    )
    check(record.is_active(), "record active hai")
    ok = scope.check("lab.local", "recon")
    check(ok.allowed and ok.roe_id == record.id, "RoE se allowed mila")
    denied_section = scope.check("lab.local", "exploitation")
    check(not denied_section.allowed, "section permitted nahi hai -> denied")
    check(records.verify_chain()["ok"], "RoE ledger chain intact")
    records.records.revoke(record.id, reason="test cleanup")
    check(not scope.check("lab.local", "recon").allowed, "revoke ke baad denied")

    print("\n[4] runner")
    try:
        runner.build_tool_command("nmap-vuln", target="lab.local", flags={"nope": "1"})
        check(False, "unknown flag reject hota hai")
    except runner.BuildError:
        check(True, "unknown flag reject hota hai")
    try:
        runner.build_tool_command("nuclei", target="lab.local", flags={"severity": "high; rm -rf /"})
        check(False, "flag injection reject hota hai")
    except runner.BuildError:
        check(True, "flag injection reject hota hai")
    cmd = runner.build_tool_command("dig", target="lab.local", flags={"record": "TXT"})
    check(cmd.argv[0] == "dig" and "lab.local" in cmd.argv, f"command built: {cmd.display}")
    try:
        runner.build_shell_command("rm -rf /")
        check(False, "destructive shell command blocked")
    except runner.BuildError:
        check(True, "destructive shell command blocked")

    print("\n[5] approvals")
    approval = approvals.create(kind="tool", summary="test", command="nmap lab.local", target="lab.local",
                                section="recon", actor="test")
    check(approvals.pending_count() == 1, "pending approval counted")
    approvals.decide(approval.id, True, "test")
    check(approval.status == "approved", "approval decide hui")
    try:
        approvals.decide(approval.id, True, "test")
        check(False, "double decide reject")
    except ValueError:
        check(True, "double decide reject")

    print("\n[6] audit chain & reports")
    from superagent import audit, report as sa_report

    audit.log("test_event", evidence=True, note="smoke")
    check(audit.verify()["ok"], "audit chain intact")
    check(audit.verify(audit.EVIDENCE_FILE)["ok"], "evidence chain intact")
    sarif_doc = sa_report.build_sarif("demo.md", "- CRITICAL: Open unauthenticated admin panel\n- MEDIUM: Missing HSTS")
    check(sarif_doc.get("version") == "2.1.0" and len(sarif_doc["runs"][0]["results"]) == 2, "SARIF 2.1.0 export valid")

    from superagent import standards_2026
    check(standards_2026.audit_mcp_2026("Mcp-Session-Id: x allow_all=true")["verdict"] == "critical", "MCP 2026-07-28 critical flag")
    check(standards_2026.audit_mcp_2026("OAuth 2.1 PKCE iss RFC 9207 Mcp-Method Mcp-Name")["verdict"] == "compliant", "MCP 2026-07-28 compliant")
    check(standards_2026.audit_pqc_snippet("TLSv1.3 X25519MLKEM768 ML-DSA-65")["status"] == "pqc-ready", "PQC FIPS 203/204 ready")
    check(standards_2026.audit_pqc_snippet("TLSv1.1 rsa-2048 md5")["status"] == "critical", "PQC weak flagged")
    cbom_doc = standards_2026.build_cyclonedx_cbom("superagent", ["X25519MLKEM768", "SLH-DSA-SHA2-128s", "AES-256-GCM"])
    check(cbom_doc["bomFormat"] == "CycloneDX" and cbom_doc["specVersion"] == "1.7", "CycloneDX 1.7 CBOM valid")
    triage = standards_2026.triage_cvss_epss_kev(9.1, 45.0, in_cisa_kev=True, exposed=True)
    check(triage["priority"] == "P0-Immediate" and triage["eu_cra_art14_required"], "CVSS+EPSS+KEV triage & CRA Art.14")
    vex = standards_2026.build_openvex("superagent", "CVE-2026-4242", "not_affected")
    check(vex["@context"] == "https://openvex.dev/ns/v0.2.0", "OpenVEX v0.2.0 valid")
    sigma_yml = standards_2026.build_sigma_v2("Prompt Override", "IGNORE PREVIOUS INSTRUCTIONS", "attack.aml_t0051")
    check("attack.aml_t0051" in sigma_yml and "level: high" in sigma_yml, "Sigma v2 rule builder")
    owasp25 = standards_2026.audit_owasp_top10_2025("debug=true http://169.254.169.254 md5")
    check(owasp25["status"] == "critical" and len(owasp25["findings"]) >= 3, "OWASP Top 10:2025 audit")
    for mod_tool in ("opengrep", "caido", "syft", "grype", "osv-scanner", "slsa-verifier", "sigma-cli", "bloodhound-ce"):
        check(mod_tool in catalog.TOOLS, f"modern tool {mod_tool} in catalog")

    print("\n[7] api app boot (no network)")
    try:
        from superagent.webui import app

        paths: set[str] = set()

        def collect(routes) -> None:
            for route in routes:
                if hasattr(route, "path"):
                    paths.add(route.path)
                inner = getattr(route, "original_router", None) or getattr(route, "router", None)
                if inner is not None and hasattr(inner, "routes"):
                    collect(inner.routes)

        collect(app.routes)
        for path in (
            "/",
            "/mobile",
            "/api/status",
            "/api/capabilities",
            "/api/metrics",
            "/api/agent/chat",
            "/api/records",
            "/api/approvals",
            "/api/reports/{name}/sarif",
            "/api/reports/{name}/html",
            "/api/reports/{name}/markdown",
            "/api/reports/{name}/json",
        ):
            check(path in paths, f"route {path}")
    except Exception as exc:  # pragma: no cover
        check(False, f"app boot failed: {exc}")

    print()
    if FAILS:
        print(f"FAILED ({len(FAILS)}): " + ", ".join(FAILS))
        return 1
    print("ALL CHECKS PASSED ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())

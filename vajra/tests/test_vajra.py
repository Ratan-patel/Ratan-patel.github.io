#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Offline unit test suite for Operation Vajra (VAJRA v2.5).
Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VAJRA_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if VAJRA_ROOT not in sys.path:
    sys.path.insert(0, VAJRA_ROOT)

from agent import executor, missions, registry  # noqa: E402
from agent.chat import VajraSession  # noqa: E402
from agent.llm import LLM  # noqa: E402
import server as vajra_server  # noqa: E402


class MockLLMHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n).decode("utf-8"))
        msgs = body.get("messages") or []
        tool_msgs = [m for m in msgs if m.get("role") == "tool"]

        if not body.get("stream"):
            raw = json.dumps({
                "choices": [{"message": {"content": "VAJRA_OK"}}]
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        user_last = " ".join(str(m.get("content") or "") for m in msgs if m.get("role") == "user")
        if not tool_msgs and "MOCK_FINDING" in user_last:
            ev = {
                "choices": [{
                    "delta": {
                        "tool_calls": [{
                            "index": 0,
                            "id": "tc_1",
                            "function": {
                                "name": "record_finding",
                                "arguments": json.dumps({
                                    "title": "Missing HSTS",
                                    "severity": "medium",
                                    "target": "lab.local",
                                    "detail": "Strict-Transport-Security absent",
                                    "remediation": "Add HSTS header",
                                }),
                            },
                        }]
                    }
                }]
            }
            self.wfile.write(("data: " + json.dumps(ev) + "\n\n").encode("utf-8"))
        else:
            txt = "FINDING_LOGGED" if tool_msgs else "VAJRA_STREAM_OK"
            ev = {"choices": [{"delta": {"content": txt}}]}
            self.wfile.write(("data: " + json.dumps(ev) + "\n\n").encode("utf-8"))
        self.wfile.write(b"data: [DONE]\n\n")


class TestOperationVajra(unittest.TestCase):
    def setUp(self):
        self._prev = os.environ.get("VAJRA_HOME")
        self.tmp = tempfile.mkdtemp(prefix="vajra-test-")
        os.environ["VAJRA_HOME"] = self.tmp

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("VAJRA_HOME", None)
        else:
            os.environ["VAJRA_HOME"] = self._prev

    def test_registry_and_missions(self):
        self.assertGreaterEqual(len(registry.TOOLS), 38)
        cat_ids = {c["id"] for c in registry.CATEGORIES}
        for t in registry.TOOLS:
            self.assertIn(t["cat"], cat_ids)
            self.assertTrue(t["examples"])
        self.assertGreaterEqual(len(missions.list_missions()), 5)
        prompt = missions.mission_prompt("recon-sweep", "acme.local")
        self.assertIn("acme.local", prompt)

    def test_scope_cidr_wildcard_and_hard_blocks(self):
        executor.scope_add("*.acme.in")
        executor.scope_add("10.50.0.0/24")
        self.assertTrue(executor.scope_check("nmap api.acme.in")[0])
        self.assertTrue(executor.scope_check("nmap 10.50.0.42")[0])
        self.assertFalse(executor.scope_check("nmap evil.org")[0])
        # Hard-blocked cloud metadata even if curl is used
        ok, note = executor.scope_check("curl http://169.254.169.254/latest/meta-data/")
        self.assertFalse(ok)
        self.assertIn("BLOCKED", note)
        # Destructive command always refused by run()
        res = executor.run("rm -rf /")
        self.assertTrue(res["blocked"])
        self.assertEqual(res["rc"], 126)

    def test_audit_hash_chain_and_tamper_detection(self):
        executor.audit("test_a", "step 1")
        executor.audit("test_b", "step 2")
        res = executor.verify_audit()
        self.assertTrue(res["ok"])
        self.assertEqual(res["entries"], 2)

        # Tamper with chain file
        cpath = os.path.join(self.tmp, "audit.jsonl")
        with open(cpath, "r", encoding="utf-8") as f:
            lines = f.readlines()
        tampered = json.loads(lines[0])
        tampered["detail"] = "TAMPERED"
        lines[0] = json.dumps(tampered) + "\n"
        with open(cpath, "w", encoding="utf-8") as f:
            f.writelines(lines)
        bad = executor.verify_audit()
        self.assertFalse(bad["ok"])

    def test_findings_and_reports(self):
        f1 = executor.finding_add(
            title="Weak TLS <script>alert(1)</script>",
            severity="high",
            target="app.local",
            detail="TLS 1.0 enabled",
            remediation="Disable TLS 1.0/1.1",
        )
        self.assertEqual(len(executor.finding_list()), 1)
        md_path = executor.generate_report("md")
        html_path = executor.generate_report("html")
        self.assertTrue(os.path.isfile(md_path))
        self.assertTrue(os.path.isfile(html_path))
        with open(html_path, "r", encoding="utf-8") as fh:
            html_text = fh.read()
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_text)
        self.assertNotIn("<script>alert(1)</script>", html_text)
        self.assertTrue(executor.finding_remove(f1["id"]))

    def test_llm_session_record_finding_and_server_auth(self):
        mock_srv = ThreadingHTTPServer(("127.0.0.1", 0), MockLLMHandler)
        mock_port = mock_srv.server_address[1]
        threading.Thread(target=mock_srv.serve_forever, daemon=True).start()
        try:
            llm = LLM(
                backend="custom",
                api_key="test-key",
                model="mock-model",
                base_url=f"http://127.0.0.1:{mock_port}",
            )
            sess = VajraSession(llm)
            events = []
            state, _ = sess.send("MOCK_FINDING please", events.append)
            self.assertEqual(state, "done")
            self.assertEqual(len(executor.finding_list()), 1)
            self.assertTrue(any(e.get("t") == "delta" and "FINDING_LOGGED" in e.get("text", "") for e in events))

            # Web server auth test
            srv = vajra_server.create_server(host="127.0.0.1", port=0, llm=llm, token="secret-tok")
            sport = srv.server_address[1]
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(f"http://127.0.0.1:{sport}/api/missions")
                self.assertEqual(ctx.exception.code, 401)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{sport}/api/missions",
                    headers={"X-Vajra-Token": "secret-tok"},
                )
                with urllib.request.urlopen(req) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    self.assertGreaterEqual(len(data["missions"]), 5)
            finally:
                srv.shutdown()
                srv.server_close()
        finally:
            mock_srv.shutdown()
            mock_srv.server_close()

    def test_sarif_json_nmap_sessions_and_passive_probe(self):
        # 1. Nmap XML import
        xml_sample = (
            "<nmaprun><host><address addr='10.10.14.5'/>"
            "<hostnames><hostname name='box.htb'/></hostnames>"
            "<ports><port protocol='tcp' portid='23'><state state='open'/><service name='telnet' product='Linux telnetd'/></port>"
            "<port protocol='tcp' portid='80'><state state='open'/><service name='http' product='nginx'/></port></ports>"
            "</host></nmaprun>"
        )
        res = executor.import_nmap_xml_string(xml_sample)
        self.assertGreaterEqual(res["findings_added"], 2)

        # 2. SARIF 2.1.0 + JSON reports
        sarif_path = executor.generate_report("sarif")
        json_path = executor.generate_report("json")
        with open(sarif_path, "r", encoding="utf-8") as sf:
            sarif = json.load(sf)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 2)
        with open(json_path, "r", encoding="utf-8") as jf:
            jrep = json.load(jf)
        self.assertIn("severity_summary", jrep)

        # 3. Sessions
        saved = executor.session_save("op-alpha", [{"role": "user", "content": "probe box.htb"}])
        self.assertEqual(saved["messages"], 1)
        loaded = executor.session_load("op-alpha")
        self.assertEqual(loaded["history"][0]["content"], "probe box.htb")
        self.assertTrue(any(s["name"] == "op-alpha" for s in executor.session_list()))
        self.assertTrue(executor.session_delete("op-alpha"))

        # 4. Passive probe against local HTTP mock + SSRF/scope checks
        with self.assertRaises(ValueError):
            executor.passive_http_probe("http://169.254.169.254/latest/meta-data/")
        with self.assertRaises(PermissionError):
            executor.passive_http_probe("https://example.org")

        class ProbeHandler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                self.send_response(200)
                self.send_header("Server", "TestNginx/1.0")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(b"OK")

        psrv = ThreadingHTTPServer(("127.0.0.1", 0), ProbeHandler)
        pport = psrv.server_address[1]
        threading.Thread(target=psrv.serve_forever, daemon=True).start()
        try:
            pr = executor.passive_http_probe(f"http://127.0.0.1:{pport}", auto_record=True)
            self.assertEqual(pr["status"], 200)
            self.assertIn("x-content-type-options", pr["present_headers"])
            self.assertGreater(len(pr["missing_headers"]), 0)
        finally:
            psrv.shutdown()
            psrv.server_close()

        # 5. Doctor summary, metrics, ZIP evidence bundle & server endpoints
        doc = executor.doctor_summary()
        self.assertEqual(doc["version"], "2.11.0")
        self.assertGreaterEqual(doc["tools_total"], 48)
        srv = vajra_server.create_server(host="127.0.0.1", port=0, token="doc-tok")
        sport = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{sport}/api/doctor",
                headers={"X-Vajra-Token": "doc-tok"},
            )
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["missions_count"], 5)
            mreq = urllib.request.Request(
                f"http://127.0.0.1:{sport}/api/metrics",
                headers={"X-Vajra-Token": "doc-tok"},
            )
            with urllib.request.urlopen(mreq) as resp:
                mdata = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(mdata["version"], "2.11.0")
                self.assertIn("findings_by_severity", mdata)
            mdreq = urllib.request.Request(
                f"http://127.0.0.1:{sport}/api/metrics?fmt=md",
                headers={"X-Vajra-Token": "doc-tok"},
            )
            with urllib.request.urlopen(mdreq) as resp:
                self.assertIn("text/markdown", resp.headers.get("Content-Type", ""))
                self.assertIn("Operation Vajra v2.11.0", resp.read().decode("utf-8"))
            creq = urllib.request.Request(
                f"http://127.0.0.1:{sport}/api/export/csv",
                headers={"X-Vajra-Token": "doc-tok"},
            )
            with urllib.request.urlopen(creq) as resp:
                self.assertIn("text/csv", resp.headers.get("Content-Type", ""))
                self.assertIn("id,severity,title", resp.read().decode("utf-8"))
            sreq = urllib.request.Request(
                f"http://127.0.0.1:{sport}/api/report?fmt=sarif",
                headers={"X-Vajra-Token": "doc-tok"},
            )
            with urllib.request.urlopen(sreq) as resp:
                sdata = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(sdata["format"], "sarif")
                self.assertEqual(json.loads(sdata["content"])["version"], "2.1.0")
            breq = urllib.request.Request(
                f"http://127.0.0.1:{sport}/api/export/bundle",
                headers={"X-Vajra-Token": "doc-tok"},
            )
            with urllib.request.urlopen(breq) as resp:
                import io, zipfile
                self.assertEqual(resp.headers.get("Content-Type"), "application/zip")
                with zipfile.ZipFile(io.BytesIO(resp.read())) as zf:
                    self.assertIn("audit.log", zf.namelist())
        finally:
            srv.shutdown()
            srv.server_close()



    def test_v210_ssrf_ipv6_mapped_and_csv_formula_guard(self):
        from agent import executor
        self.assertTrue(executor._is_blocked_target("::ffff:169.254.169.254"))
        self.assertTrue(executor._is_blocked_target("100.64.0.1"))
        self.assertTrue(executor._is_blocked_target("fe80::1"))
        self.assertTrue(executor._is_blocked_target("metadata.google.internal."))
        self.assertFalse(executor._is_blocked_target("example.com"))
        executor.finding_clear()
        executor.finding_add(title="=cmd|' /C calc'!A0", severity="high", target="https://example.com")
        out = executor.findings_csv()
        self.assertIn("'=cmd|", out)
        self.assertNotIn(",=cmd|", out)

    def test_v211_epss_openvex_sigma_and_modern_registry(self):
        import vajra
        from agent import registry
        self.assertEqual(vajra.VERSION, "2.11.0")
        self.assertEqual(vajra.triage_cvss_epss_kev(8.8, 25.0, True)["priority"], "P0-Immediate")
        self.assertEqual(vajra.generate_openvex("vajra", "CVE-2026-5555")["@context"], "https://openvex.dev/ns/v0.2.0")
        self.assertIn("attack.ta0005", vajra.generate_sigma_v2("Stealth Probe", "curl 169.254"))
        self.assertTrue(vajra.audit_pqc_and_mcp_2026("SLH-DSA TLSv1.3")["slh_dsa"])
        names = {t["name"] for t in registry.TOOLS}
        for req in ("opengrep", "caido", "syft", "grype", "osv-scanner", "tlsx", "naabu", "sigma-cli", "bloodhound-ce"):
            self.assertIn(req, names)


if __name__ == "__main__":
    unittest.main()

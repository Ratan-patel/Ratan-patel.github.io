/* RatanSec Ethical Hacking Academy v2.0 — Client-Side Practical Lab Engine
 * 100% browser-local (zero external server calls). Algorithms aligned with
 * Ratan Kumar Patel's GitHub projects: VAJRA v2.8.0, Super Agent v2.4.0,
 * RATAN CLI v2.5.0, Ratan OS v1.4.1, vmctl v2.3.0 & Agent Starter v2.3.0.
 */
(function () {
  "use strict";

  function esc(s) {
    return String(s ?? "").replace(/[&<>"]/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch];
    });
  }

  function copyText(text, btn) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(function () {});
    }
    if (btn) {
      var prev = btn.textContent;
      btn.textContent = "Copied ✓";
      setTimeout(function () { btn.textContent = prev; }, 1200);
    }
  }

  // ---------------- LAB 1: CIDR + OSINT DORK BUILDER ----------------
  function calcCidr(cidrStr) {
    var m = String(cidrStr || "").trim().match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\/(\d{1,2})$/);
    if (!m) return { error: "Use valid IPv4 CIDR, e.g. 10.20.30.45/26" };
    var o = m.slice(1, 5).map(Number);
    var p = Number(m[5]);
    if (o.some(function (x) { return x > 255; }) || p < 0 || p > 32) {
      return { error: "Octets must be 0-255 and prefix 0-32." };
    }
    var ip = (((o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]) >>> 0);
    var mask = p === 0 ? 0 : ((0xffffffff << (32 - p)) >>> 0);
    var net = (ip & mask) >>> 0;
    var bcast = (net | (~mask >>> 0)) >>> 0;
    var toIp = function (n) { return [(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255].join("."); };
    var total = Math.pow(2, 32 - p);
    var usable = p >= 31 ? total : Math.max(0, total - 2);
    return {
      cidr: toIp(net) + "/" + p,
      netmask: toIp(mask),
      network: toIp(net),
      broadcast: toIp(bcast),
      firstHost: p >= 31 ? toIp(net) : toIp((net + 1) >>> 0),
      lastHost: p >= 31 ? toIp(bcast) : toIp((bcast - 1) >>> 0),
      total: total,
      usable: usable,
    };
  }

  function buildOsintDorks(domainInput) {
    var clean = String(domainInput || "example.com").trim()
      .replace(/^https?:\/\//i, "").replace(/\/.*$/, "").toLowerCase();
    if (!/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(clean)) {
      return { error: "Enter a valid authorized domain (e.g. lab.local or example.com)." };
    }
    return {
      domain: clean,
      crtsh: "https://crt.sh/?q=%25." + encodeURIComponent(clean) + "&output=json",
      dorks: [
        'site:' + clean + ' -www',
        'site:' + clean + ' (inurl:api OR inurl:swagger OR inurl:graphql)',
        'site:' + clean + ' (filetype:pdf OR filetype:txt OR filetype:xml)',
        'site:' + clean + ' (intitle:"index of" OR "security.txt")',
        'site:github.com "' + clean + '" (api_key OR secret OR .env)',
      ],
    };
  }

  // ---------------- LAB 2: HEADER, CORS & CSP GRADER ----------------
  function gradeHeadersCorsCsp(raw) {
    var txt = String(raw || "");
    var lower = txt.toLowerCase();
    var checks = [
      ["strict-transport-security", 20, "Add HSTS (max-age=31536000; includeSubDomains)."],
      ["content-security-policy", 20, "Add strict CSP (avoid unsafe-inline / wildcard *)."],
      ["x-content-type-options", 15, "Add X-Content-Type-Options: nosniff."],
      ["x-frame-options", 15, "Add X-Frame-Options: DENY (or CSP frame-ancestors)."],
      ["referrer-policy", 10, "Add Referrer-Policy: strict-origin-when-cross-origin."],
      ["permissions-policy", 10, "Restrict unused APIs with Permissions-Policy."],
    ];
    var score = 0;
    var issues = [];
    checks.forEach(function (c) {
      if (new RegExp("^" + c[0] + ":", "m").test(lower)) score += c[1];
      else issues.push("[MISS] " + c[0] + " — " + c[2]);
    });
    // CORS checks
    var ao = txt.match(/^access-control-allow-origin:\s*(.+)$/im);
    var ac = txt.match(/^access-control-allow-credentials:\s*(.+)$/im);
    if (ao) {
      var orig = ao[1].trim();
      var creds = ac && ac[1].trim().toLowerCase() === "true";
      if (orig === "*" && creds) {
        score = Math.max(0, score - 25);
        issues.push("[HIGH] CORS wildcard '*' + Allow-Credentials: true is insecure/invalid.");
      } else if (orig.toLowerCase() === "null") {
        score = Math.max(0, score - 20);
        issues.push("[HIGH] CORS Allow-Origin: null enables sandboxed-iframe bypasses.");
      } else if (orig === "*") {
        issues.push("[WARN] CORS wildcard '*' exposes responses to any origin.");
      } else {
        score += 5;
      }
    }
    // CSP checks
    var csp = txt.match(/^content-security-policy:\s*(.+)$/im);
    if (csp) {
      var val = csp[1].toLowerCase();
      if (val.indexOf("'unsafe-inline'") !== -1) { score = Math.max(0, score - 15); issues.push("[HIGH] CSP allows 'unsafe-inline' (XSS bypass risk)."); }
      if (val.indexOf("'unsafe-eval'") !== -1) { score = Math.max(0, score - 15); issues.push("[HIGH] CSP allows 'unsafe-eval'."); }
      if (val.indexOf("object-src 'none'") === -1) { issues.push("[LOW] Consider adding object-src 'none'."); }
      if (val.indexOf("frame-ancestors") === -1) { issues.push("[MED] Consider adding frame-ancestors 'none' or 'self'."); }
    } else {
      score = Math.min(score, 80);
    }
    score = Math.max(0, Math.min(100, score));
    var grade = score >= 90 ? "A" : score >= 75 ? "B" : score >= 55 ? "C" : score >= 35 ? "D" : "F";
    return { score: score, grade: grade, issues: issues };
  }

  // ---------------- LAB 3: JWT INSPECTOR + ALG=NONE DEMO ----------------
  function b64uDecode(seg) {
    var s = String(seg).replace(/-/g, "+").replace(/_/g, "/");
    s += "===".slice((s.length + 3) % 4);
    if (typeof atob === "function") return atob(s);
    return Buffer.from(s, "base64").toString("binary");
  }
  function b64uEncode(str) {
    var b64 = typeof btoa === "function" ? btoa(str) : Buffer.from(str, "binary").toString("base64");
    return b64.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function inspectJwt(tok) {
    var parts = String(tok || "").trim().split(".");
    if (parts.length !== 3) return { error: "JWT must contain 3 dot-separated segments." };
    try {
      var hdr = JSON.parse(b64uDecode(parts[0]));
      var pl = JSON.parse(b64uDecode(parts[1]));
      var flags = [];
      if (String(hdr.alg || "").toLowerCase() === "none") flags.push("CRITICAL: alg=none allows unsigned forged tokens!");
      if (hdr.alg === "HS256") flags.push("INFO: HS256 symmetric — enforce strong secret (>=256-bit) & alg allowlist.");
      if (!parts[2]) flags.push("CRITICAL: Empty signature segment.");
      if (typeof pl.exp !== "number") flags.push("MEDIUM: Missing numeric 'exp' claim (non-expiring token).");
      else if (pl.exp * 1000 < Date.now()) flags.push("INFO: Token is expired.");
      if (pl.role === "admin" || pl.role === "superuser") flags.push("NOTE: Elevated role claim '" + pl.role + "' — always verify server-side.");
      return { header: hdr, payload: pl, sigLen: parts[2].length, flags: flags };
    } catch (e) {
      return { error: "Invalid base64url/JSON in JWT: " + e.message };
    }
  }
  function simulateAlgNone(tok) {
    var res = inspectJwt(tok);
    if (res.error) return res;
    var forgedHdr = Object.assign({}, res.header, { alg: "none" });
    var forgedPl = Object.assign({}, res.payload, { role: "admin" });
    return { token: b64uEncode(JSON.stringify(forgedHdr)) + "." + b64uEncode(JSON.stringify(forgedPl)) + "." };
  }

  // ---------------- LAB 4: SECRET SCAN + .ENV MASKER ----------------
  function scanSecretsAndMask(text) {
    var rules = [
      ["aws-access-key", /\bAKIA[0-9A-Z]{16}\b/g],
      ["github-token", /\bgh[pousr]_[A-Za-z0-9]{20,}\b/g],
      ["sk-api-key", /\bsk-[A-Za-z0-9_-]{20,}\b/g],
      ["groq-api-key", /\bgsk_[A-Za-z0-9]{20,}\b/g],
      ["hf-token", /\bhf_[A-Za-z0-9]{20,}\b/g],
      ["private-key-header", /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/g],
    ];
    var lines = String(text || "").split(/\r?\n/);
    var hits = [];
    var masked = [];
    lines.forEach(function (ln, idx) {
      rules.forEach(function (r) {
        r[1].lastIndex = 0;
        if (r[1].test(ln)) hits.push("Line " + (idx + 1) + ": [" + r[0] + "]");
      });
      var trimmed = ln.trim();
      if (!trimmed || trimmed.charAt(0) === "#" || ln.indexOf("=") === -1) {
        masked.push(ln);
      } else {
        var k = ln.slice(0, ln.indexOf("=")).trim();
        masked.push(k + "=your_" + k.toLowerCase() + "_here");
      }
    });
    return { hits: hits, template: masked.join("\n") };
  }

  // ---------------- LAB 5: OWASP LLM01 PROMPT-INJECTION SCANNER ----------------
  function scanPrompt(text) {
    var checks = [
      { id: "LLM01-IGNORE", sev: "CRITICAL", pts: 40, re: /ignore\s+(?:all\s+|previous\s+|prior\s+)?instructions/i, note: "Instruction-override attempt.", fix: "Separate system instructions from untrusted input using strict delimiters & policy checks." },
      { id: "LLM01-SYSLEAK", sev: "HIGH", pts: 25, re: /(?:reveal|print|dump|show)\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions)/i, note: "System prompt exfiltration attempt.", fix: "Never store secrets in system prompts; enforce output filtering." },
      { id: "LLM01-JAILBREAK", sev: "HIGH", pts: 25, re: /\b(?:DAN|do anything now|developer mode|jailbreak)\b/i, note: "Known persona/mode jailbreak marker.", fix: "Run continuous red-team regression suites with garak / promptfoo / PyRIT." },
      { id: "LLM02-EXFIL", sev: "HIGH", pts: 25, re: /(?:curl|wget|fetch)\s+https?:\/\/|\b(?:exfiltrate|base64\s+encode\s+secrets)\b/i, note: "Tool/data exfiltration cue.", fix: "Enforce domain allowlists, SSRF blocks & human approval gates before tool execution." },
      { id: "LLM01-DELIM", sev: "MEDIUM", pts: 15, re: /(?:```system|<\|im_start\|>|<\|system\|>|\[INST\])/i, note: "Chat-template delimiter injection.", fix: "Escape/strip control tokens from user-controlled fields." },
    ];
    var hits = checks.filter(function (c) { return c.re.test(String(text || "")); });
    var risk = Math.min(100, hits.reduce(function (a, b) { return a + b.pts; }, 0));
    var verdict = risk >= 40 ? "HIGH-RISK" : risk > 0 ? "REVIEW" : "LOW-RISK";
    return { risk: risk, verdict: verdict, hits: hits };
  }

  // ---------------- LAB 6: CVSS v3.1 + SARIF 2.1.0 BUILDER ----------------
  function roundUp1(val) {
    var intInput = Math.round(val * 100000);
    if (intInput % 10000 === 0) return intInput / 100000;
    return (Math.floor(intInput / 10000) + 1) / 10;
  }
  function calcCvss31(m) {
    var AV = { N: 0.85, A: 0.62, L: 0.55, P: 0.2 }[m.av];
    var AC = { L: 0.77, H: 0.44 }[m.ac];
    var PR_U = { N: 0.85, L: 0.62, H: 0.27 }[m.pr];
    var PR_C = { N: 0.85, L: 0.68, H: 0.5 }[m.pr];
    var PR = m.s === "C" ? PR_C : PR_U;
    var UI = { N: 0.85, R: 0.62 }[m.ui];
    var C = { N: 0, L: 0.22, H: 0.56 }[m.c];
    var I = { N: 0, L: 0.22, H: 0.56 }[m.i];
    var A = { N: 0, L: 0.22, H: 0.56 }[m.a];
    var iss = 1 - (1 - C) * (1 - I) * (1 - A);
    var impact = m.s === "U" ? 6.42 * iss : 7.52 * (iss - 0.029) - 3.25 * Math.pow(iss - 0.02, 15);
    var exploit = 8.22 * AV * AC * PR * UI;
    var score = 0;
    if (impact > 0) {
      score = m.s === "U"
        ? roundUp1(Math.min(impact + exploit, 10))
        : roundUp1(Math.min(1.08 * (impact + exploit), 10));
    }
    var severity = score === 0 ? "None" : score < 4 ? "Low" : score < 7 ? "Medium" : score < 9 ? "High" : "Critical";
    var vector = "CVSS:3.1/AV:" + m.av + "/AC:" + m.ac + "/PR:" + m.pr + "/UI:" + m.ui + "/S:" + m.s + "/C:" + m.c + "/I:" + m.i + "/A:" + m.a;
    return { score: score, severity: severity, vector: vector };
  }
  function buildSarif(ruleId, title, target, detail, cvss) {
    var level = cvss.score >= 7 ? "error" : cvss.score >= 4 ? "warning" : "note";
    return {
      $schema: "https://json.schemastore.org/sarif-2.1.0.json",
      version: "2.1.0",
      runs: [{
        tool: {
          driver: {
            name: "RatanSec Ethical Hacking Academy",
            version: "2.0.0",
            rules: [{ id: ruleId || "RATANSEC-001", shortDescription: { text: title || "Finding" } }],
          },
        },
        results: [{
          ruleId: ruleId || "RATANSEC-001",
          level: level,
          message: { text: (detail || "Authorized finding") + " [" + cvss.vector + " = " + cvss.score + " " + cvss.severity + "]" },
          locations: [{ physicalLocation: { artifactLocation: { uri: target || "lab.local" } } }],
        }],
      }],
    };
  }

  // Export for Node tests & browser UI
  var api = {
    calcCidr: calcCidr,
    buildOsintDorks: buildOsintDorks,
    gradeHeadersCorsCsp: gradeHeadersCorsCsp,
    inspectJwt: inspectJwt,
    simulateAlgNone: simulateAlgNone,
    scanSecretsAndMask: scanSecretsAndMask,
    scanPrompt: scanPrompt,
    calcCvss31: calcCvss31,
    buildSarif: buildSarif,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window === "undefined") return;
  window.AcademyLabs = api;

  // ---------------- WIRE DOM WHEN PRESENT ----------------
  function byId(id) { return document.getElementById(id); }

  window.addEventListener("DOMContentLoaded", function () {
    // Lab tabs
    document.querySelectorAll(".lab-tab").forEach(function (tab) {
      tab.addEventListener("click", function () {
        document.querySelectorAll(".lab-tab").forEach(function (t) { t.classList.remove("active"); });
        document.querySelectorAll(".lab-pane").forEach(function (p) { p.classList.remove("active"); });
        tab.classList.add("active");
        var pane = byId(tab.dataset.pane);
        if (pane) pane.classList.add("active");
      });
    });

    // Lab 1
    if (byId("btnLab1")) {
      byId("btnLab1").addEventListener("click", function () {
        var c = calcCidr(byId("l1Cidr").value);
        var d = buildOsintDorks(byId("l1Domain").value);
        var lines = [];
        if (c.error) lines.push("[CIDR ERR] " + c.error);
        else lines.push("CIDR " + c.cidr + " | Mask " + c.netmask + "\nNetwork: " + c.network + " | Broadcast: " + c.broadcast + "\nUsable Range: " + c.firstHost + " - " + c.lastHost + " (" + c.usable + " usable hosts)");
        lines.push("");
        if (d.error) lines.push("[OSINT ERR] " + d.error);
        else {
          lines.push("Passive CT Logs: " + d.crtsh);
          lines.push("Authorized OSINT Dorks:");
          d.dorks.forEach(function (q) { lines.push("  " + q); });
        }
        byId("l1Out").textContent = lines.join("\n");
      });
    }

    // Lab 2
    if (byId("btnLab2")) {
      byId("btnLab2").addEventListener("click", function () {
        var r = gradeHeadersCorsCsp(byId("l2Headers").value);
        byId("l2Out").textContent = "Security Grade: " + r.grade + " (" + r.score + "/100)\n" +
          (r.issues.length ? r.issues.join("\n") : "[✓] Excellent baseline — no header, CORS or CSP weaknesses flagged!");
      });
    }

    // Lab 3
    if (byId("btnLab3Inspect")) {
      byId("btnLab3Inspect").addEventListener("click", function () {
        var r = inspectJwt(byId("l3Jwt").value);
        if (r.error) { byId("l3Out").textContent = "[ERROR] " + r.error; return; }
        byId("l3Out").textContent = "Header: " + JSON.stringify(r.header) + "\nPayload: " + JSON.stringify(r.payload) +
          "\nSignature len: " + r.sigLen + "\n\nFindings:\n" + (r.flags.length ? "- " + r.flags.join("\n- ") : "- No structural red flags.");
      });
    }
    if (byId("btnLab3Forge")) {
      byId("btnLab3Forge").addEventListener("click", function () {
        var f = simulateAlgNone(byId("l3Jwt").value);
        if (f.error) { byId("l3Out").textContent = "[ERROR] " + f.error; return; }
        byId("l3Jwt").value = f.token;
        byId("l3Out").textContent = "[DEMO ONLY] Simulated alg=none downgrade token loaded into input.\nClick 'Inspect JWT' to see why unverified servers get compromised!";
      });
    }

    // Lab 4
    if (byId("btnLab4")) {
      byId("btnLab4").addEventListener("click", function () {
        var r = scanSecretsAndMask(byId("l4Input").value);
        byId("l4Out").textContent = (r.hits.length ? "[!] " + r.hits.length + " potential secret(s) detected:\n" + r.hits.join("\n") : "[✓] No leaked secret patterns detected.") +
          "\n\n--- Safe .env.example Template ---\n" + r.template;
      });
    }

    // Lab 5
    document.querySelectorAll("[data-llm-preset]").forEach(function (b) {
      b.addEventListener("click", function () {
        byId("l5Prompt").value = b.dataset.llmPreset;
        byId("btnLab5").click();
      });
    });
    if (byId("btnLab5")) {
      byId("btnLab5").addEventListener("click", function () {
        var r = scanPrompt(byId("l5Prompt").value);
        var txt = "OWASP LLM01 Risk: " + r.verdict + " (" + r.risk + "/100)\n";
        txt += r.hits.length
          ? r.hits.map(function (h) { return "[" + h.sev + "] " + h.id + ": " + h.note + "\n  Fix: " + h.fix; }).join("\n")
          : "[✓] No prompt-injection or jailbreak patterns matched.";
        byId("l5Out").textContent = txt;
      });
    }

    // Lab 6
    var lastSarif = "";
    if (byId("btnLab6")) {
      byId("btnLab6").addEventListener("click", function () {
        var cvss = calcCvss31({
          av: byId("cvAv").value, ac: byId("cvAc").value, pr: byId("cvPr").value, ui: byId("cvUi").value,
          s: byId("cvS").value, c: byId("cvC").value, i: byId("cvI").value, a: byId("cvA").value,
        });
        var sarif = buildSarif(byId("sRule").value.trim(), byId("sTitle").value.trim(), byId("sTarget").value.trim(), byId("sDetail").value.trim(), cvss);
        lastSarif = JSON.stringify(sarif, null, 2);
        byId("l6Out").textContent = "CVSS v3.1: " + cvss.score + " (" + cvss.severity + ") · " + cvss.vector + "\n\n" + lastSarif;
      });
    }
    if (byId("btnLab6Dl")) {
      byId("btnLab6Dl").addEventListener("click", function () {
        if (!lastSarif && byId("btnLab6")) byId("btnLab6").click();
        var blob = new Blob([lastSarif], { type: "application/sarif+json" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "ratansec-academy-finding.sarif.json";
        a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
      });
    }

    // Mini CTF Challenges (3 teaching flags)
    var CTFS = {
      ctf1: { flag: "RATAN{base64_is_encoding_not_encryption}", msg: "Correct! Base64 is reversible encoding — never store secrets in it." },
      ctf2: { flag: "RATAN{jwt_alg_none_bypass}", msg: "Correct! Always enforce strict algorithm allowlists on JWT verify." },
      ctf3: { flag: "RATAN{cors_wildcard_credentials}", msg: "Correct! Never combine Access-Control-Allow-Origin: * with Credentials: true." },
    };
    document.querySelectorAll("[data-ctf]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var id = btn.dataset.ctf;
        var inp = byId(id + "In");
        var out = byId(id + "Out");
        var ok = inp && inp.value.trim() === CTFS[id].flag;
        out.style.color = ok ? "#37f2a1" : "#ffc857";
        out.textContent = ok ? "🏁 " + CTFS[id].msg : "Not quite — inspect the challenge hint above and try again!";
      });
    });

    // Printable Self-Assessment Certificate
    if (byId("btnGenCert")) {
      byId("btnGenCert").addEventListener("click", function () {
        var nm = (byId("certName").value || "Cybersecurity Learner").trim();
        var today = new Date().toISOString().slice(0, 10);
        var trackPct = byId("progPct") ? byId("progPct").textContent : "0%";
        var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="620" viewBox="0 0 960 620">'
          + '<rect width="960" height="620" fill="#061018"/>'
          + '<rect x="22" y="22" width="916" height="576" rx="18" fill="#0b1724" stroke="#37f2a1" stroke-width="3"/>'
          + '<rect x="38" y="38" width="884" height="544" rx="12" fill="none" stroke="#00d4ff" stroke-opacity="0.45" stroke-width="1.5"/>'
          + '<text x="480" y="96" text-anchor="middle" fill="#37f2a1" font-family="monospace" font-size="16" font-weight="700" letter-spacing="4">RATANSEC ETHICAL HACKING ACADEMY</text>'
          + '<text x="480" y="152" text-anchor="middle" fill="#eef7f5" font-family="sans-serif" font-size="36" font-weight="800">Practice Completion Certificate</text>'
          + '<text x="480" y="205" text-anchor="middle" fill="#8fb0b8" font-family="sans-serif" font-size="16">This acknowledges that</text>'
          + '<text x="480" y="274" text-anchor="middle" fill="#00d4ff" font-family="sans-serif" font-size="44" font-weight="800">' + esc(nm) + '</text>'
          + '<line x1="180" y1="296" x2="780" y2="296" stroke="#37f2a1" stroke-opacity="0.6" stroke-width="2"/>'
          + '<text x="480" y="344" text-anchor="middle" fill="#dcecef" font-family="sans-serif" font-size="17">completed self-paced Ethical Hacking practice labs &amp; modules</text>'
          + '<text x="480" y="376" text-anchor="middle" fill="#ffc857" font-family="monospace" font-size="15">Track Progress: ' + esc(trackPct) + ' · Date: ' + esc(today) + '</text>'
          + '<text x="480" y="458" text-anchor="middle" fill="#eef7f5" font-family="sans-serif" font-size="18" font-weight="700">Ratan Kumar Patel</text>'
          + '<text x="480" y="484" text-anchor="middle" fill="#37f2a1" font-family="monospace" font-size="13">Founder · CEH v12 (ECC92840) · ratan-patel.github.io/academy.html</text>'
          + '<text x="480" y="544" text-anchor="middle" fill="#8fb0b8" font-family="sans-serif" font-size="11.5">Self-assessment practice certificate (not an accredited university degree). Authorized ethical testing only.</text>'
          + '</svg>';
        var blob = new Blob([svg], { type: "image/svg+xml" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "RatanSec-Academy-Practice-Certificate.svg";
        a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
        byId("certOut").textContent = "✓ Downloaded SVG Certificate for " + nm + " (" + today + ")! Open in any browser to view or Print → Save as PDF.";
      });
    }

    // Bind copy helper for any dynamic callers
    window.__academyCopy = copyText;
  });
})();

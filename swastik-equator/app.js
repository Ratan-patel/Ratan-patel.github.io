(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  /* -------- Theme Toggle -------- */
  const THEME_KEY = "swastik_equator_theme";
  const savedTheme = localStorage.getItem(THEME_KEY);
  if (savedTheme === "light" || savedTheme === "dark") {
    document.documentElement.setAttribute("data-theme", savedTheme);
  }
  const themeBtn = $("#themeToggle");
  function syncThemeIcon() {
    if (!themeBtn) return;
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    themeBtn.textContent = isLight ? "☾" : "☀";
    themeBtn.title = isLight ? "Switch to dark executive theme" : "Switch to light boardroom theme";
  }
  syncThemeIcon();
  themeBtn?.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem(THEME_KEY, next);
    syncThemeIcon();
  });

  /* -------- Mobile Menu -------- */
  const burger = $("#burger");
  const navLinks = $("#navLinks");
  burger?.addEventListener("click", () => navLinks?.classList.toggle("open"));
  $$("#navLinks a").forEach((a) => a.addEventListener("click", () => navLinks?.classList.remove("open")));

  /* -------- Orbital Equator Cyber-Globe Canvas -------- */
  const canvas = $("#equatorCanvas");
  if (canvas) {
    const ctx = canvas.getContext("2d");
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let angle = 0;
    let width = 0;
    let height = 0;

    function resize() {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = Math.max(260, rect.width);
      height = Math.max(240, rect.height);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize);

    const nodes = [
      { lat: 0.02, lon: 0.0, label: "EQUATOR_CORE", color: "#10b981" },
      { lat: 0.5, lon: 1.35, label: "DEL · HQ", color: "#22d3ee" },
      { lat: 0.72, lon: 0.25, label: "EU · GDPR", color: "#38bdf8" },
      { lat: 0.65, lon: -1.3, label: "NA · SOC2", color: "#22d3ee" },
      { lat: 0.06, lon: 1.82, label: "APAC · SG", color: "#10b981" },
      { lat: -0.45, lon: 0.5, label: "MEA · HUB", color: "#f59e0b" },
      { lat: -0.52, lon: 2.45, label: "AU · ANZ", color: "#38bdf8" },
      { lat: 0.12, lon: -0.82, label: "LATAM · NODE", color: "#22d3ee" }
    ];

    function project(lat, lon, r, cx, cy, tilt) {
      const x = Math.cos(lat) * Math.sin(lon);
      const y0 = Math.sin(lat);
      const z0 = Math.cos(lat) * Math.cos(lon);
      const y = y0 * Math.cos(tilt) - z0 * Math.sin(tilt);
      const z = y0 * Math.sin(tilt) + z0 * Math.cos(tilt);
      return { x: cx + x * r, y: cy - y * r, z };
    }

    function draw() {
      const isLight = document.documentElement.getAttribute("data-theme") === "light";
      ctx.clearRect(0, 0, width, height);
      const cx = width / 2;
      const cy = height / 2;
      const r = Math.min(width, height) * 0.39;
      const tilt = 0.32;

      const glow = ctx.createRadialGradient(cx, cy, r * 0.1, cx, cy, r * 1.4);
      glow.addColorStop(0, isLight ? "rgba(2,132,199,0.14)" : "rgba(34,211,238,0.16)");
      glow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, width, height);

      // Outer halo ring
      ctx.beginPath();
      ctx.arc(cx, cy, r + 16, 0, Math.PI * 2);
      ctx.strokeStyle = isLight ? "rgba(2,132,199,0.16)" : "rgba(34,211,238,0.14)";
      ctx.setLineDash([4, 6]);
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.setLineDash([]);

      // Latitudes
      for (const deg of [-60, -30, 0, 30, 60]) {
        const lat = (deg * Math.PI) / 180;
        ctx.beginPath();
        for (let i = 0; i <= 72; i++) {
          const lon = (i / 72) * Math.PI * 2 + angle;
          const p = project(lat, lon, r, cx, cy, tilt);
          if (i === 0) ctx.moveTo(p.x, p.y);
          else ctx.lineTo(p.x, p.y);
        }
        ctx.strokeStyle = deg === 0
          ? (isLight ? "rgba(5,150,105,0.85)" : "rgba(16,185,129,0.82)")
          : (isLight ? "rgba(15,23,42,0.12)" : "rgba(148,163,184,0.16)");
        ctx.lineWidth = deg === 0 ? 2 : 1;
        ctx.stroke();
      }

      // Longitudes
      for (let m = 0; m < 8; m++) {
        const lon = (m / 8) * Math.PI * 2 + angle;
        ctx.beginPath();
        for (let i = 0; i <= 48; i++) {
          const lat = -Math.PI / 2 + (i / 48) * Math.PI;
          const p = project(lat, lon, r, cx, cy, tilt);
          if (i === 0) ctx.moveTo(p.x, p.y);
          else ctx.lineTo(p.x, p.y);
        }
        ctx.strokeStyle = isLight ? "rgba(2,132,199,0.15)" : "rgba(56,189,248,0.16)";
        ctx.lineWidth = 1;
        ctx.stroke();
      }

      // Globe rim
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.strokeStyle = isLight ? "rgba(2,132,199,0.45)" : "rgba(34,211,238,0.48)";
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Projected meridian nodes & arcs
      const projected = nodes.map((n) => ({ ...n, ...project(n.lat, n.lon + angle, r, cx, cy, tilt) }));
      const hq = projected[1];
      projected.forEach((p, idx) => {
        if (idx === 1 || p.z < -0.15 || hq.z < -0.3) return;
        ctx.beginPath();
        ctx.moveTo(hq.x, hq.y);
        const mx = (hq.x + p.x) / 2;
        const my = (hq.y + p.y) / 2 - 22;
        ctx.quadraticCurveTo(mx, my, p.x, p.y);
        ctx.strokeStyle = isLight ? "rgba(2,132,199,0.28)" : "rgba(34,211,238,0.3)";
        ctx.lineWidth = 1.2;
        ctx.stroke();
      });

      projected.forEach((p) => {
        if (p.z < -0.25) return;
        const alpha = Math.max(0.28, Math.min(1, (p.z + 0.5) / 1.4));
        ctx.globalAlpha = alpha;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.label === "DEL · HQ" ? 5 : 3.6, 0, Math.PI * 2);
        ctx.fillStyle = p.color;
        ctx.fill();
        ctx.font = "600 10px ui-monospace, Menlo, Consolas, monospace";
        ctx.fillStyle = isLight ? "#0f172a" : "#cbd5e1";
        ctx.fillText(p.label, p.x + 8, p.y + 3);
        ctx.globalAlpha = 1;
      });

      if (!reduced) {
        angle += 0.0038;
        requestAnimationFrame(draw);
      }
    }
    draw();
  }

  /* -------- Service Detail Modal -------- */
  const SERVICES = {
    soc: {
      title: "Managed Detection & Response (SOC / MDR)",
      subtitle: "Continuous telemetry engineering, detection-as-code & threat hunting",
      timeline: "Onboarding: 2–4 Weeks · Ongoing Retainer",
      frameworks: "NIST CSF 2.0 · MITRE ATT&CK · Sigma · CERT-In 2022",
      deliverables: [
        "SIEM/log-pipeline architecture review and alert-noise reduction",
        "MITRE ATT&CK-mapped Sigma detection rules tailored to cloud & identity",
        "Escalation runbooks aligned with India's CERT-In 6-hour incident reporting window",
        "Monthly executive posture scorecard & threat-hunting summary"
      ]
    },
    vapt: {
      title: "Offensive Security, VAPT & Red Teaming",
      subtitle: "Manual-first penetration testing across web, API, network, mobile & cloud",
      timeline: "Typical Sprint: 1–3 Weeks + Retest",
      frameworks: "OWASP Top 10:2025 · API Top 10 · WSTG v4.2 · PTES · CVSS v4.0",
      deliverables: [
        "Business-logic, auth/OAuth, SSRF, injection & privilege-escalation testing",
        "Reproducible PoC evidence, CVSS v4.0 scoring & SARIF 2.1.0 export for CI/CD",
        "Written Rules of Engagement (RoE) enforcement with SHA-256 audit logging",
        "Executive remediation briefing + complimentary fix-verification retest"
      ]
    },
    ai: {
      title: "AI & Agentic Security (LLM Red Teaming)",
      subtitle: "Hardening copilots, RAG pipelines, MCP tool servers & autonomous agents",
      timeline: "Typical Assessment: 1–2 Weeks",
      frameworks: "OWASP Agentic Top 10 (2026) ASI01–ASI10 · OWASP LLM Top 10 · NIST AI RMF",
      deliverables: [
        "Goal-hijack, direct/indirect prompt injection & RAG memory-poisoning tests",
        "MCP tool authorization, SSRF, secret-leak & excessive-agency audits",
        "Human-in-the-loop approval gate design & circuit-breaker telemetry review",
        "Prioritized hardening backlog using garak / pyrit / promptfoo style harnesses"
      ]
    },
    cloud: {
      title: "Cloud, DevSecOps & Zero-Trust Architecture",
      subtitle: "Securing AWS, Azure, GCP, Kubernetes, Terraform & CI/CD supply chains",
      timeline: "Typical Engagement: 2–4 Weeks",
      frameworks: "CIS Benchmarks · SLSA · NIST SP 800-207 (Zero Trust)",
      deliverables: [
        "IAM least-privilege review, cross-account trust & workload identity audit",
        "Kubernetes RBAC, network-policy, container image & SBOM/Trivy pipeline checks",
        "Secret-scanning gates, branch protection, signed commits & artifact provenance",
        "Hardened Terraform/IaC reference baselines & security headers/CSP grading"
      ]
    },
    grc: {
      title: "GRC, ISO 27001, SOC 2 & DPDP Act Readiness",
      subtitle: "Practical governance & privacy engineering without shelfware binders",
      timeline: "Readiness Program: 4–12 Weeks",
      frameworks: "ISO/IEC 27001:2022 · SOC 2 · DPDP Act 2023 · IT Act 2000/2008",
      deliverables: [
        "Control gap assessment mapped to evidence artifacts engineers already generate",
        "Risk register, asset inventory, access-review & vendor-risk templates",
        "DPDP Act consent, data-minimization, breach-notice & retention architecture",
        "Pre-audit walkthroughs & executive board-level compliance reporting"
      ]
    },
    ir: {
      title: "Incident Response, DFIR & Authorized Dark Web CTI",
      subtitle: "Rapid containment, credential-leak monitoring & forensic readiness",
      timeline: "24×7 Advisory Scoping · Tabletop Exercises",
      frameworks: "NIST SP 800-61 Rev. 3 · CERT-In Directions · FIRST TLP",
      deliverables: [
        "Containment, eradication, key-rotation & evidence-preservation playbooks",
        "Authorized brand, executive & credential-exposure monitoring (HIBP/DeHashed/CTI)",
        "Quarterly breach tabletop simulations for leadership & engineering teams",
        "Post-incident root-cause report with durable detection rules"
      ]
    }
  };

  const modal = $("#serviceModal");
  const modalBody = $("#modalBody");
  function openModal(id) {
    const s = SERVICES[id];
    if (!s || !modal || !modalBody) return;
    modalBody.innerHTML = `
      <div class="modal-head">
        <div>
          <span class="sec-kicker" style="margin-bottom:4px">Practice Specification</span>
          <h3>${s.title}</h3>
          <p style="margin:6px 0 0;color:var(--muted);font-size:14px">${s.subtitle}</p>
        </div>
        <button class="icon-btn" id="closeModalBtn" aria-label="Close modal">✕</button>
      </div>
      <div class="stat-box" style="margin:14px 0">
        <small>Timeline &amp; Alignment</small>
        <strong>${s.timeline}</strong>
        <div style="font-size:12px;color:var(--muted);margin-top:4px;font-family:var(--font-mono)">${s.frameworks}</div>
      </div>
      <h4 style="margin:14px 0 8px;font-size:14px">Core Deliverables</h4>
      <ul>${s.deliverables.map((d) => `<li>${d}</li>`).join("")}</ul>
      <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:20px">
        <a href="#contact" class="btn btn-primary btn-sm" id="modalScopeBtn">Request Scoping Brief</a>
        <button class="btn btn-sm" id="modalAskAiBtn">Ask AI Advisor About This</button>
      </div>
    `;
    modal.classList.add("open");
    $("#closeModalBtn")?.addEventListener("click", closeModal);
    $("#modalScopeBtn")?.addEventListener("click", () => {
      closeModal();
      const sel = $("#reqService");
      if (sel) sel.value = s.title;
    });
    $("#modalAskAiBtn")?.addEventListener("click", () => {
      closeModal();
      askAdvisor(`Give me an executive scoping checklist and key risks for: ${s.title} (${s.frameworks}).`);
    });
  }
  function closeModal() { modal?.classList.remove("open"); }
  $$("[data-service]").forEach((btn) => btn.addEventListener("click", () => openModal(btn.dataset.service)));
  modal?.addEventListener("click", (e) => { if (e.target === modal) closeModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

  /* -------- Industry Verticals Tabs -------- */
  const INDUSTRIES = {
    bfsi: {
      title: "BFSI, FinTech & Payments",
      desc: "API-heavy banking, lending, UPI, and wallet ecosystems require zero tolerance for auth bypass, race conditions, and leaked secrets.",
      risks: [
        "BOLA / IDOR, payment-flow tampering & webhook replay attacks",
        "Third-party fintech SDK & vendor supply-chain exposure",
        "Regulatory timelines across CERT-In, RBI & DPDP Act 2023"
      ],
      focus: "API VAPT · Cloud Zero-Trust · SOC/MDR",
      standard: "OWASP API Top 10 · ISO 27001 · DPDP Act"
    },
    saas: {
      title: "SaaS & AI-Native Platforms",
      desc: "Ship fast without leaking tenant data or exposing LLM agents and MCP servers to indirect prompt injection and privilege escalation.",
      risks: [
        "Cross-tenant isolation gaps & JWT / OAuth2 misconfigurations",
        "Agentic tool abuse, secret exfiltration & RAG memory poisoning",
        "Multi-region cloud IAM sprawl & unverified CI/CD artifacts"
      ],
      focus: "AI & Agentic Audit · DevSecOps · SOC 2 Readiness",
      standard: "OWASP ASI01–ASI10 · SOC 2 · SLSA"
    },
    health: {
      title: "Healthcare & Life Sciences",
      desc: "Protect patient records, telemedicine APIs, and connected clinical workflows against ransomware and unauthorized data disclosure.",
      risks: [
        "Ransomware lateral movement across legacy & cloud endpoints",
        "Sensitive health data exposure via misconfigured buckets or APIs",
        "Incident downtime disrupting critical care operations"
      ],
      focus: "IR Readiness · VAPT · Network Segmentation",
      standard: "NIST CSF 2.0 · ISO 27001 · DPDP Act"
    },
    ecom: {
      title: "E-Commerce & Digital Retail",
      desc: "Defend checkout pipelines, mobile apps, customer accounts, and peak-season infrastructure from fraud, scraping, and credential stuffing.",
      risks: [
        "Account takeover, coupon/pricing abuse & checkout tampering",
        "Exposed admin consoles, CDN/CORS misconfigs & Magecart scripts",
        "Leaked customer credentials circulating on dark-web forums"
      ],
      focus: "Web/Mobile VAPT · Dark Web CTI · Header/CSP Hardening",
      standard: "OWASP Top 10:2025 · WSTG v4.2"
    },
    infra: {
      title: "Critical Infrastructure & Cloud Ops",
      desc: "Strengthen perimeter visibility, identity resilience, and immutable backup/recovery validation across hybrid environments.",
      risks: [
        "Exposed remote-access gateways, VPN appliances & stale credentials",
        "Flat internal networks allowing rapid post-compromise pivoting",
        "Delayed detection & unexercised incident containment plans"
      ],
      focus: "Red Team Emulation · SIEM/SOAR · Tabletop Drills",
      standard: "MITRE ATT&CK · NIST SP 800-61 Rev. 3"
    },
    gov: {
      title: "Enterprise, Education & Public Sector",
      desc: "Build defensible cyber governance, trained teams, and repeatable audit trails across large multi-department IT footprints.",
      risks: [
        "Fragmented asset visibility & inconsistent patch hygiene",
        "Phishing susceptibility & missing MFA/conditional-access controls",
        "Skills gaps across SOC, DevSecOps & incident responders"
      ],
      focus: "GRC Readiness · Corporate Training · VAPT Programs",
      standard: "CERT-In 2022 · IT Act 2000/2008 · NIST CSF 2.0"
    }
  };

  function renderIndustry(key) {
    const data = INDUSTRIES[key];
    const panel = $("#industryPanel");
    if (!data || !panel) return;
    panel.innerHTML = `
      <div>
        <span class="sec-kicker" style="margin-bottom:6px">Sector Playbook</span>
        <h3 style="margin:0 0 10px;font-size:24px">${data.title}</h3>
        <p style="margin:0;color:var(--muted);font-size:15px">${data.desc}</p>
        <ul class="industry-list">${data.risks.map((r) => `<li>${r}</li>`).join("")}</ul>
      </div>
      <div>
        <div class="stat-box"><small>Recommended Services</small><strong>${data.focus}</strong></div>
        <div class="stat-box"><small>Key Frameworks</small><strong>${data.standard}</strong></div>
        <a href="#contact" class="btn btn-primary btn-sm" style="margin-top:6px">Schedule Sector Briefing →</a>
      </div>
    `;
  }
  renderIndustry("bfsi");
  $$("[data-ind]").forEach((btn) => {
    btn.addEventListener("click", () => {
      $$("[data-ind]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderIndustry(btn.dataset.ind);
    });
  });

  /* -------- Engagement Methodology Stepper -------- */
  const STEPS = [
    { title: "01 · Scope & Written RoE", desc: "Define assets, forbidden hosts, test windows, escalation contacts, and signed Rules of Engagement before a single packet moves.", out: "Signed RoE + Asset Matrix" },
    { title: "02 · Discover & Threat Model", desc: "Map attack surfaces, identities, APIs, cloud trusts, LLM/MCP data flows, and high-value business logic paths.", out: "Threat Model + Attack Surface Map" },
    { title: "03 · Assess & Adversary Simulation", desc: "Combine automated baseline checks with deep manual exploitation, red-team chains, and OWASP ASI01–ASI10 AI testing.", out: "Verified Findings + SARIF / PoCs" },
    { title: "04 · Remediate & Verify", desc: "Deliver executive risk narratives, developer-ready patches, and a complimentary retest confirming critical/high closure.", out: "Executive PDF + Retest Attestation" },
    { title: "05 · Continuous Resilience", desc: "Operationalize detections, CI/CD security gates, tabletop drills, and periodic Dark Web CTI snapshots.", out: "SOC Runbooks + Maturity Roadmap" }
  ];
  function renderStep(i) {
    const s = STEPS[i];
    const box = $("#stepDetail");
    if (!s || !box) return;
    box.innerHTML = `
      <div style="max-width:680px">
        <span class="sec-kicker" style="margin-bottom:4px">Phase Output: ${s.out}</span>
        <h3 style="margin:0 0 6px;font-size:20px">${s.title}</h3>
        <p style="margin:0;color:var(--text-soft);font-size:14.5px">${s.desc}</p>
      </div>
      <a href="#contact" class="btn btn-emerald btn-sm">Start Phase 01</a>
    `;
  }
  renderStep(0);
  $$("[data-step]").forEach((btn) => {
    btn.addEventListener("click", () => {
      $$("[data-step]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderStep(Number(btn.dataset.step));
    });
  });

  /* -------- Security Posture Self-Assessment -------- */
  const DOMAINS = [
    { id: "iam", name: "Identity, MFA & Least Privilege", nist: "PR.AA", tip: "Enforce phishing-resistant MFA, SSO, short-lived tokens & quarterly access reviews." },
    { id: "cloud", name: "Cloud & Zero-Trust Segmentation", nist: "PR.IR", tip: "Lock IAM roles, isolate Kubernetes namespaces, verify public storage & security headers." },
    { id: "vapt", name: "Web, API & Mobile VAPT Cadence", nist: "ID.RA", tip: "Run manual-first VAPT before major releases and at least annually with verified retests." },
    { id: "ai", name: "AI / LLM & Agentic Guardrails (ASI01–ASI10)", nist: "GV.RM", tip: "Isolate untrusted RAG data, redact secrets outbound & gate risky agent tools behind approvals." },
    { id: "soc", name: "Centralized Logging, SIEM & Alerting", nist: "DE.CM", tip: "Aggregate cloud/auth/endpoint logs with high-signal MITRE ATT&CK detections." },
    { id: "ir", name: "Incident Response & CERT-In 6h Readiness", nist: "RS.MA", tip: "Maintain tested IR playbooks, immutable backups & rehearsed tabletop exercises." },
    { id: "supply", name: "DevSecOps, Secrets & SBOM Hygiene", nist: "GV.SC", tip: "Block secret commits, scan dependencies/containers with Trivy & sign release artifacts." },
    { id: "grc", name: "Governance, ISO 27001 / SOC 2 / DPDP", nist: "GV.OV", tip: "Track data inventory, retention, consent notices & vendor security questionnaires." }
  ];
  const state = Object.fromEntries(DOMAINS.map((d) => [d.id, 1]));

  const domainsEl = $("#assessDomains");
  function renderDomains() {
    if (!domainsEl) return;
    domainsEl.innerHTML = DOMAINS.map((d) => `
      <div class="domain-row">
        <div class="domain-meta">
          <strong>${d.name}</strong>
          <small>NIST CSF 2.0: <code>${d.nist}</code></small>
        </div>
        <div class="score-pills" role="group" aria-label="${d.name}">
          ${[[0, "Ad-hoc"], [1, "Partial"], [2, "Defined"], [3, "Optimized"]].map(([val, lbl]) => `
            <button type="button" class="score-pill ${state[d.id] === val ? "sel" : ""}" data-dom="${d.id}" data-val="${val}">${lbl}</button>
          `).join("")}
        </div>
      </div>
    `).join("");
    $$("[data-dom]", domainsEl).forEach((b) => {
      b.addEventListener("click", () => {
        state[b.dataset.dom] = Number(b.dataset.val);
        renderDomains();
        updateScore();
      });
    });
  }

  function buildAssessmentSummary() {
    const total = Object.values(state).reduce((a, b) => a + b, 0);
    const max = DOMAINS.length * 3;
    const pct = Math.round((total / max) * 100);
    let tier = "Critical Exposure";
    let color = "var(--red)";
    if (pct >= 80) { tier = "Resilient / Audit-Ready"; color = "var(--emerald)"; }
    else if (pct >= 58) { tier = "Developing Maturity"; color = "var(--cyan)"; }
    else if (pct >= 35) { tier = "Elevated Risk"; color = "var(--amber)"; }
    const gaps = DOMAINS.filter((d) => state[d.id] <= 1).sort((a, b) => state[a.id] - state[b.id]);
    const roadmap = gaps.length
      ? gaps.slice(0, 4).map((g, i) => `Day ${i < 2 ? "1–30" : i === 2 ? "31–60" : "61–90"}: ${g.name} — ${g.tip}`)
      : ["Maintain quarterly red-team simulations, continuous SIEM tuning & agentic AI regression tests."];
    return { pct, tier, color, gaps, roadmap };
  }

  function updateScore() {
    const res = buildAssessmentSummary();
    const scoreEl = $("#scoreValue");
    const tierEl = $("#scoreTier");
    const fillEl = $("#scoreFill");
    const roadEl = $("#scoreRoadmap");
    if (scoreEl) { scoreEl.textContent = `${res.pct}/100`; scoreEl.style.color = res.color; }
    if (tierEl) { tierEl.textContent = res.tier; tierEl.style.color = res.color; }
    if (fillEl) fillEl.style.width = `${Math.max(4, res.pct)}%`;
    if (roadEl) roadEl.innerHTML = res.roadmap.map((r) => `<li>${r}</li>`).join("");
  }
  renderDomains();
  updateScore();

  function downloadFile(name, content, type) {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  $("#btnExportMd")?.addEventListener("click", () => {
    const res = buildAssessmentSummary();
    const lines = [
      "# Swastik Equator — Security Posture Self-Assessment",
      `Date: ${new Date().toISOString().slice(0, 10)}`,
      `Maturity Score: ${res.pct}/100 (${res.tier})`,
      "",
      "## Domain Ratings (0=Ad-hoc, 1=Partial, 2=Defined, 3=Optimized)",
      ...DOMAINS.map((d) => `- **${d.name}** (${d.nist}): ${state[d.id]}/3`),
      "",
      "## Priority 30/60/90-Day Roadmap",
      ...res.roadmap.map((r) => `- ${r}`),
      "",
      "---",
      `Generated client-side via ${window.location.origin}${window.location.pathname} (no data transmitted).`
    ];
    downloadFile("swastik-equator-posture-report.md", lines.join("\n"), "text/markdown;charset=utf-8");
  });

  $("#btnExportJson")?.addEventListener("click", () => {
    const res = buildAssessmentSummary();
    const payload = {
      organization: "Swastik Equator",
      generatedAt: new Date().toISOString(),
      scorePercent: res.pct,
      maturityTier: res.tier,
      domains: DOMAINS.map((d) => ({ id: d.id, name: d.name, nist: d.nist, score: state[d.id], max: 3 })),
      roadmap: res.roadmap
    };
    downloadFile("swastik-equator-posture-report.json", JSON.stringify(payload, null, 2), "application/json");
  });

  $("#btnSendAssessToAi")?.addEventListener("click", () => {
    const res = buildAssessmentSummary();
    const scores = DOMAINS.map((d) => `${d.name}: ${state[d.id]}/3`).join("; ");
    askAdvisor(`Our Security Posture Self-Assessment scored ${res.pct}/100 (${res.tier}). Ratings: ${scores}. Build a prioritized executive 30/60/90-day remediation plan.`);
  });

  /* -------- Live Built-In Free Corporate AI Security Advisor -------- */
  const VERCEL_ENDPOINTS = [
    "https://ratan-patel.vercel.app/api/chat",
    "https://free-super-agent-ratan.vercel.app/api/chat"
  ];
  const POLL_URL = "https://text.pollinations.ai/openai/v1/chat/completions";
  const SECRET_RULES = [
    ["AWS_KEY", /\bAKIA[0-9A-Z]{16}\b/g],
    ["GH_TOKEN", /\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,})\b/g],
    ["SK_KEY", /\bsk-(?:proj-|or-v1-)?[A-Za-z0-9_-]{20,}\b/g],
    ["GROQ_KEY", /\bgsk_[A-Za-z0-9]{20,}\b/g],
    ["HF_TOKEN", /\bhf_[A-Za-z0-9]{20,}\b/g],
    ["GOOGLE_KEY", /\bAIza[0-9A-Za-z_-]{32,}\b/g],
    ["PEM_KEY", /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----/g],
    ["BEARER", /(Bearer\s+)[A-Za-z0-9._\-]{24,}/gi]
  ];
  function redact(text) {
    let out = String(text || "");
    let count = 0;
    for (const [label, rx] of SECRET_RULES) {
      rx.lastIndex = 0;
      out = out.replace(rx, () => { count += 1; return `[REDACTED:${label}]`; });
    }
    return { out, count };
  }

  const aiMessages = $("#aiMessages");
  const aiInput = $("#aiInput");
  const aiForm = $("#aiForm");
  const aiSend = $("#aiSend");
  const aiStatus = $("#aiStatus");
  const history = [];

  function addMsg(role, text, meta = "") {
    if (!aiMessages) return;
    const div = document.createElement("div");
    div.className = `msg ${role}`;
    div.textContent = text;
    if (meta) {
      const m = document.createElement("span");
      m.className = "msg-meta";
      m.textContent = meta;
      div.appendChild(m);
    }
    aiMessages.appendChild(div);
    aiMessages.scrollTop = aiMessages.scrollHeight;
    return div;
  }

  async function callCorporateAi(hist) {
    const recent = hist.slice(-10);
    for (const url of VERCEL_ENDPOINTS) {
      try {
        const res = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            mode: "security",
            messages: recent.map((m) => ({ role: m.role, parts: [{ type: "text", text: m.content }] }))
          })
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data && data.text) {
          return { text: String(data.text).trim(), provider: data.provider || "Swastik Auto AI" };
        }
      } catch (_) { /* failover */ }
    }
    const res = await fetch(POLL_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: "openai",
        messages: [
          { role: "system", content: "You are the Swastik Equator Corporate AI Security Advisor. Provide concise, actionable, authorized defensive cybersecurity guidance aligned with OWASP, NIST CSF 2.0, and CERT-In 2022. Match user language (English or Hinglish)." },
          ...recent
        ],
        temperature: 0.2
      })
    });
    const data = await res.json().catch(() => ({}));
    const text = data?.choices?.[0]?.message?.content?.trim();
    if (!res.ok || !text) throw new Error(data?.error?.message || "All AI endpoints temporarily busy.");
    return { text, provider: "pollinations-free" };
  }

  async function askAdvisor(promptText) {
    const raw = String(promptText || "").trim();
    if (!raw || (aiSend && aiSend.disabled)) return;
    $("#ai-advisor")?.scrollIntoView({ behavior: "smooth", block: "center" });
    const { out, count } = redact(raw);
    addMsg("user", out, count ? `ASI03 redacted ${count} secret(s) before send` : "");
    history.push({ role: "user", content: out });
    if (aiInput) aiInput.value = "";
    if (aiSend) aiSend.disabled = true;
    if (aiStatus) aiStatus.textContent = "Analyzing...";
    const thinking = addMsg("bot", "Analyzing security posture and building recommendation…");
    try {
      const reply = await callCorporateAi(history);
      history.push({ role: "assistant", content: reply.text });
      thinking?.remove();
      addMsg("bot", reply.text, `Live · ${reply.provider}`);
      if (aiStatus) aiStatus.textContent = "Live · Built-In AI Ready";
    } catch (err) {
      thinking?.remove();
      addMsg("bot", `Advisor temporarily unavailable: ${err.message}. Please retry in a moment or use the Contact form below.`);
      if (aiStatus) aiStatus.textContent = "Retry ready";
    } finally {
      if (aiSend) aiSend.disabled = false;
    }
  }

  aiForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    askAdvisor(aiInput?.value || "");
  });
  $$("[data-prompt]").forEach((btn) => btn.addEventListener("click", () => askAdvisor(btn.dataset.prompt)));
  $("#fabAi")?.addEventListener("click", () => {
    $("#ai-advisor")?.scrollIntoView({ behavior: "smooth", block: "center" });
    setTimeout(() => aiInput?.focus(), 450);
  });

  /* -------- Contact / Assessment Brief Builder -------- */
  const briefBox = $("#briefBox");
  const reqForm = $("#reqForm");
  let lastBrief = "";

  function makeBrief() {
    const org = ($("#reqOrg")?.value || "").trim();
    const email = ($("#reqEmail")?.value || "").trim();
    const sector = $("#reqSector")?.value || "General Enterprise";
    const service = $("#reqService")?.value || "General Advisory";
    const timeline = $("#reqTimeline")?.value || "Within 30 days";
    const scope = ($("#reqScope")?.value || "").trim();
    return [
      "SWASTIK EQUATOR — SECURITY ASSESSMENT BRIEF",
      "-------------------------------------------",
      `Organization: ${org}`,
      `Work Email:   ${email}`,
      `Sector:       ${sector}`,
      `Service:      ${service}`,
      `Timeline:     ${timeline}`,
      `Scope Notes:  ${scope || "To be discussed during scoping call"}`,
      "",
      "Authorization Notice: Written Rules of Engagement (RoE) required before active testing."
    ].join("\n");
  }

  reqForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    lastBrief = makeBrief();
    if (briefBox) {
      briefBox.style.display = "block";
      briefBox.textContent = lastBrief;
    }
    const subject = encodeURIComponent(`Swastik Equator Assessment Request — ${($("#reqOrg")?.value || "").trim()}`);
    const body = encodeURIComponent(lastBrief);
    const mailBtn = $("#btnSendMail");
    const waBtn = $("#btnSendWa");
    if (mailBtn) mailBtn.href = `mailto:patelratan460@gmail.com?subject=${subject}&body=${body}`;
    if (waBtn) waBtn.href = `https://wa.me/918700914564?text=${body}`;
    $("#briefActions").style.display = "flex";
  });

  $("#btnCopyBrief")?.addEventListener("click", async () => {
    if (!lastBrief) return;
    try {
      await navigator.clipboard.writeText(lastBrief);
      $("#btnCopyBrief").textContent = "Copied ✓";
      setTimeout(() => { $("#btnCopyBrief").textContent = "Copy Brief"; }, 1800);
    } catch (_) {
      /* fallback silent */
    }
  });

  /* -------- Scroll Reveal -------- */
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add("visible"); io.unobserve(en.target); }
    });
  }, { threshold: 0.08 });
  $$(".reveal").forEach((el) => io.observe(el));

  /* -------- Interactive PQC, MCP 2026 & CycloneDX 1.6 CBOM Lab -------- */
  let labTab = "pqc";
  let lastCbom = "";
  const LAB_META = {
    pqc: {
      label: "Paste TLS / SSH / crypto config snippet (local PQC check):",
      sample: "ssl_protocols TLSv1.1 TLSv1.3;\nssl_ciphers RC4-SHA:AES-256-GCM;\n# Try adding: X25519MLKEM768 ML-DSA-65"
    },
    mcp: {
      label: "Paste MCP headers / config JSON (MCP 2026-07-28 stateless audit):",
      sample: 'Mcp-Session-Id: legacy-123\nauth: implicit\nMcp-Method: tools/call\nallow_all: true'
    },
    cbom: {
      label: "Comma-separated cryptographic algorithms for CycloneDX 1.6 CBOM:",
      sample: "X25519MLKEM768, ML-DSA-65, AES-256-GCM, SHA-384, RSA-2048"
    }
  };
  const labInput = $("#labInput");
  const labLabel = $("#labLabel");
  const labOut = $("#labOutput");
  const btnDlCbom = $("#btnDownloadCbom");

  $$("[data-labtab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      $$("[data-labtab]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      labTab = btn.dataset.labtab;
      if (labLabel) labLabel.textContent = LAB_META[labTab].label;
      if (labInput) labInput.placeholder = LAB_META[labTab].sample;
      if (btnDlCbom) btnDlCbom.style.display = "none";
      if (labOut) labOut.textContent = "Click 'Load Sample' or paste your config, then run analysis.";
    });
  });

  $("#btnLabSample")?.addEventListener("click", () => {
    if (labInput) labInput.value = LAB_META[labTab].sample;
  });

  $("#btnRunLab")?.addEventListener("click", () => {
    const raw = (labInput?.value || LAB_META[labTab].sample).trim();
    if (btnDlCbom) btnDlCbom.style.display = "none";
    if (labTab === "pqc") {
      const checks = [
        ["MD5", /\bmd5\b/i, "CRITICAL", "Replace with SHA-256 / SHA-384"],
        ["SHA-1", /\bsha-?1\b/i, "CRITICAL", "Replace with SHA-256 / SHA-384"],
        ["RC4/3DES", /\b(?:rc4|3des|des-cbc)\b/i, "CRITICAL", "Replace with AES-256-GCM / ChaCha20-Poly1305"],
        ["Legacy TLS (<1.2)", /\btlsv?1(?:\.[01])?(?!\.\d)\b/i, "CRITICAL", "Enforce TLS 1.3 with hybrid PQC"],
        ["RSA-1024/2048", /\brsa[-_ ]?(?:1024|2048)\b/i, "HIGH", "Plan migration to FIPS 204 ML-DSA-65/87"],
        ["Classic ECC/DH", /\b(?:ecdsa|ecdh|dhparam|dhe-rsa)\b/i, "HIGH", "Enable hybrid X25519MLKEM768 key exchange"]
      ];
      const hits = checks.filter((c) => c[1].test(raw));
      const hybrid = /ml-?kem|x25519mlkem768|ml-?dsa|slh-?dsa/i.test(raw);
      const score = Math.max(0, Math.min(100, 100 - hits.reduce((a, h) => a + (h[2] === "CRITICAL" ? 28 : 14), 0) + (hybrid ? 10 : 0)));
      const lines = [
        "NIST FIPS 203 (ML-KEM) / FIPS 204 (ML-DSA) READINESS",
        `Score: ${score}/100 | Hybrid PQC Detected: ${hybrid ? "YES" : "NO"}`,
        hits.length ? "\nFindings:\n" + hits.map((h) => ` - [${h[2]}] ${h[0]} -> ${h[3]}`).join("\n") : "\nNo quantum-vulnerable or legacy primitives matched."
      ];
      if (labOut) labOut.textContent = lines.join("\n");
    } else if (labTab === "mcp") {
      const issues = [];
      if (/Mcp-Session-Id/i.test(raw)) issues.push("[HIGH] MCP-2026-STATELESS-01: Remove legacy Mcp-Session-Id; authenticate every stateless request.");
      if (!/oauth\s*2\.1|pkce/i.test(raw)) issues.push("[HIGH] MCP-2026-AUTH-02: Missing OAuth 2.1 + PKCE marker.");
      if (!/\biss\b|rfc\s*9207/i.test(raw)) issues.push("[MEDIUM] MCP-2026-MIXUP-03: Missing RFC 9207 'iss' issuer validation.");
      if (!/Mcp-Method|Mcp-Name/i.test(raw)) issues.push("[MEDIUM] MCP-2026-GATEWAY-04: Add Mcp-Method / Mcp-Name gateway policy headers.");
      if (/implicit|password\s+grant/i.test(raw)) issues.push("[CRITICAL] MCP-2026-LEGACY-05: Deprecated OAuth implicit/password grant detected.");
      if (/allow_all|\*|shell\s*[:=]\s*true/i.test(raw)) issues.push("[CRITICAL] MCP-2026-SCOPE-06: Over-broad wildcard or unapproved shell scope.");
      if (labOut) {
        labOut.textContent = [
          "MCP 2026-07-28 STATELESS SECURITY AUDIT",
          `Status: ${issues.length === 0 ? "COMPLIANT" : `${issues.length} issue(s) found`}`,
          issues.length ? "\n" + issues.map((i) => " - " + i).join("\n") : "\nNo policy violations detected."
        ].join("\n");
      }
    } else {
      const algs = raw.split(/[,\n]+/).map((s) => s.trim()).filter(Boolean).slice(0, 30);
      const pqcRx = /ml-?kem|ml-?dsa|slh-?dsa|x25519mlkem/i;
      const safeRx = /ml-?kem|ml-?dsa|slh-?dsa|x25519mlkem|aes-?256|sha-?(?:256|384|512)|chacha20/i;
      const obj = {
        bomFormat: "CycloneDX",
        specVersion: "1.6",
        version: 1,
        metadata: {
          timestamp: new Date().toISOString(),
          component: { type: "application", name: "swastik-equator-client-asset" }
        },
        components: algs.map((name, i) => ({
          type: "cryptographic-asset",
          "bom-ref": `crypto-${i + 1}`,
          name,
          cryptoProperties: {
            assetType: "algorithm",
            algorithmProperties: { nistQuantumSecurityLevel: pqcRx.test(name) ? 3 : safeRx.test(name) ? 1 : 0 }
          },
          properties: [{ name: "swastik:quantum-safe", value: String(safeRx.test(name)) }]
        }))
      };
      lastCbom = JSON.stringify(obj, null, 2);
      if (labOut) labOut.textContent = lastCbom;
      if (btnDlCbom) btnDlCbom.style.display = "inline-flex";
    }
  });

  btnDlCbom?.addEventListener("click", () => {
    if (lastCbom) downloadFile("swastik-equator-cbom.json", lastCbom, "application/json");
  });
})();

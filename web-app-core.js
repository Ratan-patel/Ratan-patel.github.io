/* RatanSec Shared Web App Core v1.1
 * Zero-setup Built-In Free Backend AI (Gemini 3.5 Flash-Lite via live Vercel backends, CORS *, 659ms primary)
 * + automatic failover (Pollinations/LLM7) + Retry-After cooldowns + optional BYOK API keys
 * + ASI03 secret redaction + safe DOM helpers + CIDR scope & SARIF 2.1.0 builder.
 * Authorized cybersecurity, defensive education & lab use only.
 */
(function (global) {
  "use strict";

  const PROVIDERS = {
    auto: {
      label: "Built-In Free AI (No Key)",
      kind: "vercel",
      url: "https://free-super-agent-ratan.vercel.app/api/chat",
      backupUrl: "https://ratan-patel.vercel.app/api/chat",
      model: "gemini-3.5-flash-lite",
      needsKey: false
    },
    free: {
      label: "Free Auto (Pollinations)",
      kind: "openai",
      url: "https://text.pollinations.ai/openai/v1/chat/completions",
      model: "openai",
      needsKey: false
    },
    llm7: {
      label: "LLM7 Free",
      kind: "openai",
      url: "https://api.llm7.io/v1/chat/completions",
      model: "gpt-oss:20b",
      needsKey: false
    },
    groq: {
      label: "Groq (BYOK)",
      kind: "openai",
      url: "https://api.groq.com/openai/v1/chat/completions",
      model: "openai/gpt-oss-120b",
      needsKey: true
    },
    gemini: {
      label: "Gemini API (BYOK)",
      kind: "openai",
      url: "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
      model: "gemini-3.5-flash-lite",
      needsKey: true
    },
    openrouter: {
      label: "OpenRouter (BYOK)",
      kind: "openai",
      url: "https://openrouter.ai/api/v1/chat/completions",
      model: "openrouter/free",
      needsKey: true
    },
    custom: {
      label: "Custom / Ollama",
      kind: "openai",
      url: "http://127.0.0.1:11434/v1/chat/completions",
      model: "llama3.2",
      needsKey: false
    }
  };

  const SECRET_RULES = [
    ["PRIVATE_KEY", /-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----/g],
    ["GH_TOKEN", /\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b/g],
    ["API_KEY", /\bsk-(?:ant-|or-v1-|proj-)?[A-Za-z0-9_-]{16,}\b/g],
    ["GROQ_KEY", /\bgsk_[A-Za-z0-9]{20,}\b/g],
    ["HF_TOKEN", /\bhf_[A-Za-z0-9]{20,}\b/g],
    ["GOOGLE_KEY", /\bAIza[0-9A-Za-z_-]{20,}\b/g],
    ["AWS_KEY", /\bAKIA[0-9A-Z]{16}\b/g],
    ["JWT", /\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*/g],
    ["BEARER_TOKEN", /(Bearer\s+)[A-Za-z0-9._-]{20,}/gi],
    ["DB_URL", /\b(?:postgres|postgresql|mysql|mongodb|redis)(?:\+\w+)?:\/\/[^\s"'`]+/gi]
  ];

  // Track Retry-After / quota cooldowns per URL so rate-limited fallbacks are skipped cleanly.
  const cooldowns = new Map();

  function redactSecrets(text) {
    let out = String(text || "");
    const hits = [];
    for (const [label, rx] of SECRET_RULES) {
      out = out.replace(rx, (m, p1) => {
        hits.push(label);
        if (label === "BEARER_TOKEN" && p1) return p1 + "[REDACTED_TOKEN]";
        return `[REDACTED_${label}]`;
      });
    }
    return { text: out, count: hits.length, types: [...new Set(hits)] };
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function clear(node) {
    while (node && node.firstChild) node.removeChild(node.firstChild);
  }

  function safeDownload(filename, content, mime = "application/json") {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1200);
  }

  function parseIpv4(host) {
    const h = String(host || "").toLowerCase();
    if (/^(?:0x[0-9a-f]+|\d+)$/.test(h)) {
      const n = Number(h);
      if (!Number.isInteger(n) || n < 0 || n > 0xffffffff) return null;
      return [(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255];
    }
    if (/^(?:0x[0-9a-f]+|\d+)(?:\.(?:0x[0-9a-f]+|\d+)){1,3}$/.test(h)) {
      const parts = h.split(".").map((p) => (p.startsWith("0x") ? parseInt(p, 16) : /^0\d+$/.test(p) ? parseInt(p, 8) : parseInt(p, 10)));
      if (parts.some((x) => Number.isNaN(x) || x < 0)) return null;
      if (parts.length === 4 && parts.every((x) => x <= 255)) return parts;
      const num = parts.length === 2 ? parts[0] * 16777216 + parts[1] : parts.length === 3 ? parts[0] * 16777216 + parts[1] * 65536 + parts[2] : -1;
      if (num < 0 || num > 0xffffffff) return null;
      return [(num >>> 24) & 255, (num >>> 16) & 255, (num >>> 8) & 255, num & 255];
    }
    return null;
  }

  function cidrRange(cidr) {
    const [ip, pStr] = String(cidr || "").trim().split("/");
    const o = parseIpv4(ip);
    if (!o) return null;
    const pref = pStr === undefined ? 32 : Number(pStr);
    if (!Number.isInteger(pref) || pref < 0 || pref > 32) return null;
    const val = ((o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]) >>> 0;
    const mask = pref === 0 ? 0 : (0xffffffff << (32 - pref)) >>> 0;
    const start = (val & mask) >>> 0;
    const end = (start | (~mask >>> 0)) >>> 0;
    return [start, end];
  }

  function checkTargetScope(target, allowListText) {
    const t = String(target || "").trim();
    if (!t) return { ok: false, status: "empty", detail: "Enter an IP or IPv4 CIDR target." };
    const tgt = cidrRange(t);
    if (!tgt) return { ok: false, status: "invalid", detail: "Invalid IPv4 or CIDR syntax (or hostname — resolve DNS server-side)." };
    const hardBlocks = ["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16", "100.64.0.0/10", "0.0.0.0/8", "224.0.0.0/4"];
    const overlaps = hardBlocks.filter((b) => {
      const r = cidrRange(b);
      return r && tgt[0] <= r[1] && r[0] <= tgt[1];
    });
    if (overlaps.length) return { ok: false, status: "blocked", detail: `HARD-BLOCKED overlap with protected range(s): ${overlaps.join(", ")}` };
    const allow = String(allowListText || "")
      .split(/\r?\n|,/)
      .map((x) => x.trim())
      .filter(Boolean);
    const hit = allow.find((c) => {
      const r = cidrRange(c);
      return r && r[0] <= tgt[0] && tgt[1] <= r[1];
    });
    return hit
      ? { ok: true, status: "in-scope", detail: `IN SCOPE — contained in ${hit}` }
      : { ok: false, status: "out-of-scope", detail: "OUT OF SCOPE — add written-authorized CIDR to scope allowlist." };
  }

  function buildSarif(toolName, version, findings, uri = "web-session.txt") {
    return {
      $schema: "https://json.schemastore.org/sarif-2.1.0.json",
      version: "2.1.0",
      runs: [{
        tool: {
          driver: {
            name: toolName,
            version,
            informationUri: "https://ratan-patel.github.io/",
            rules: findings.map((f, i) => ({
              id: f.id || `FINDING-${i + 1}`,
              shortDescription: { text: f.title || "Security finding" },
              defaultConfiguration: { level: /crit|high/i.test(f.severity || "") ? "error" : /med/i.test(f.severity || "") ? "warning" : "note" },
              help: { text: f.detail || f.title || "" }
            }))
          }
        },
        results: findings.map((f, i) => ({
          ruleId: f.id || `FINDING-${i + 1}`,
          ruleIndex: i,
          level: /crit|high/i.test(f.severity || "") ? "error" : /med/i.test(f.severity || "") ? "warning" : "note",
          message: { text: `${f.title || "Finding"}: ${f.detail || ""}` },
          locations: [{ physicalLocation: { artifactLocation: { uri }, region: { startLine: 1 } } }]
        }))
      }]
    };
  }

  function buildTargets(cfg) {
    const c = cfg || { provider: "auto" };
    const p = PROVIDERS[c.provider] || PROVIDERS.auto;
    if (c.provider === "custom") {
      const base = (c.baseUrl || "http://127.0.0.1:11434/v1").replace(/\/+$/, "");
      const url = base.endsWith("/chat/completions") ? base : `${base}/chat/completions`;
      return [{ label: "Custom / Ollama", kind: "openai", url, model: c.model || p.model, apiKey: c.apiKey || "" }];
    }
    if (c.provider === "auto" || (p.needsKey && !c.apiKey)) {
      return [
        { label: "Ratan Free Backend (Fast Primary)", kind: "vercel", url: PROVIDERS.auto.url, model: PROVIDERS.auto.model, apiKey: "" },
        { label: "Ratan Free Backend (Backup)", kind: "vercel", url: PROVIDERS.auto.backupUrl, model: PROVIDERS.auto.model, apiKey: "" },
        { label: PROVIDERS.free.label, kind: "openai", url: PROVIDERS.free.url, model: PROVIDERS.free.model, apiKey: "" },
        { label: PROVIDERS.llm7.label, kind: "openai", url: PROVIDERS.llm7.url, model: PROVIDERS.llm7.model, apiKey: "" }
      ];
    }
    if (c.provider === "free") {
      return [
        { label: PROVIDERS.free.label, kind: "openai", url: PROVIDERS.free.url, model: c.model || PROVIDERS.free.model, apiKey: "" },
        { label: "Ratan Free Backend (Fallback)", kind: "vercel", url: PROVIDERS.auto.url, model: PROVIDERS.auto.model, apiKey: "" },
        { label: PROVIDERS.llm7.label, kind: "openai", url: PROVIDERS.llm7.url, model: PROVIDERS.llm7.model, apiKey: "" }
      ];
    }
    return [
      { label: p.label, kind: p.kind || "openai", url: p.url, model: c.model || p.model, apiKey: c.apiKey || "" }
    ];
  }

  function recordCooldown(url, res, errMsg) {
    if (!res || (res.status !== 402 && res.status !== 429 && res.status !== 503)) return;
    let secs = Number(res.headers && res.headers.get ? res.headers.get("retry-after") : 0);
    if (!Number.isFinite(secs) || secs <= 0) {
      const m = /retry (?:after|in)\s+(\d+)\s*s/i.exec(String(errMsg || ""));
      secs = m ? Number(m[1]) : 30;
    }
    cooldowns.set(url, Date.now() + Math.min(secs, 300) * 1000);
  }

  async function askAI(messages, systemPrompt, cfg = { provider: "auto" }, mode = "security") {
    const targets = buildTargets(cfg);
    const errors = [];
    const now = Date.now();
    // Try non-cooldown targets first; if all are in cooldown, try anyway.
    const ordered = [
      ...targets.filter((t) => (cooldowns.get(t.url) || 0) <= now),
      ...targets.filter((t) => (cooldowns.get(t.url) || 0) > now)
    ];
    for (const target of ordered) {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 22000);
      const t0 = Date.now();
      try {
        if (target.kind === "vercel") {
          const res = await fetch(target.url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              mode,
              messages: [
                { role: "user", parts: [{ type: "text", text: `[System Context]\n${systemPrompt}` }] },
                ...messages.slice(-10).map((m) => ({ role: m.role, parts: [{ type: "text", text: m.content }] }))
              ]
            }),
            signal: ctrl.signal
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok) {
            const msg = (data && data.error) || `HTTP ${res.status}`;
            recordCooldown(target.url, res, msg);
            throw new Error(msg);
          }
          const text = String((data && data.text) || "").trim();
          if (!text) throw new Error("Empty response");
          cooldowns.delete(target.url);
          return {
            text,
            model: (data && data.provider) || target.model,
            via: target.label,
            latencyMs: (data && data.latencyMs) || (Date.now() - t0),
            redactedCount: (data && data.redactedCount) || 0
          };
        }
        const headers = { "Content-Type": "application/json" };
        if (target.apiKey) headers.Authorization = `Bearer ${target.apiKey}`;
        const res = await fetch(target.url, {
          method: "POST",
          headers,
          body: JSON.stringify({
            model: target.model,
            messages: [{ role: "system", content: systemPrompt }, ...messages.slice(-12)],
            temperature: 0.25,
            max_tokens: 1800,
            stream: false
          }),
          signal: ctrl.signal
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          const msg = (data && data.error && (data.error.message || data.error)) || `HTTP ${res.status}`;
          recordCooldown(target.url, res, msg);
          throw new Error(msg);
        }
        const text = String((data && data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content) || "").trim();
        if (!text) throw new Error("Empty response");
        cooldowns.delete(target.url);
        return { text, model: data.model || target.model, via: target.label, latencyMs: Date.now() - t0, redactedCount: 0 };
      } catch (err) {
        errors.push(`${target.label}: ${err && err.name === "AbortError" ? "timeout (22s)" : err.message}`);
      } finally {
        clearTimeout(timer);
      }
    }
    throw new Error("All AI providers failed — " + errors.join(" | "));
  }

  function loadAiCfg(storageKey = "ratan_shared_ai_cfg") {
    const raw = loadStore(storageKey, {});
    return {
      provider: PROVIDERS[raw.provider] ? raw.provider : "auto",
      apiKey: String(raw.apiKey || "").trim(),
      model: String(raw.model || "").trim(),
      baseUrl: String(raw.baseUrl || "").trim()
    };
  }

  // Reusable BYOK + Built-In Free Backend AI settings widget (no innerHTML, zero XSS).
  function mountAiSettings(container, storageKey = "ratan_shared_ai_cfg", onChange) {
    if (!container) return () => loadAiCfg(storageKey);
    clear(container);
    const cfg = loadAiCfg(storageKey);
    const details = el("details");
    details.style.cssText = "border:1px solid #1d3153;border-radius:9px;padding:7px 10px;background:#070e1c;font-size:.78rem;";
    const summary = el("summary", "", "⚙ AI Engine: Built-In Free Backend (No API Key Needed) — Optional BYOK");
    summary.style.cssText = "cursor:pointer;font-weight:700;color:#37f2a1;";
    details.appendChild(summary);

    const grid = el("div");
    grid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:6px;margin-top:8px;";
    const prov = el("select");
    prov.setAttribute("aria-label", "AI provider");
    Object.entries(PROVIDERS).forEach(([k, v]) => {
      const opt = el("option", "", v.label);
      opt.value = k;
      if (k === cfg.provider) opt.selected = true;
      prov.appendChild(opt);
    });
    const key = el("input");
    key.type = "password";
    key.placeholder = "Optional BYOK API Key (kept local)";
    key.value = cfg.apiKey;
    key.setAttribute("aria-label", "Optional API Key");
    const model = el("input");
    model.placeholder = "Optional model override";
    model.value = cfg.model;
    model.setAttribute("aria-label", "Optional model override");
    const base = el("input");
    base.placeholder = "Custom URL (Ollama / proxy)";
    base.value = cfg.baseUrl;
    base.setAttribute("aria-label", "Custom base URL");

    const sync = () => {
      const next = { provider: prov.value, apiKey: key.value.trim(), model: model.value.trim(), baseUrl: base.value.trim() };
      saveStore(storageKey, next);
      base.style.display = next.provider === "custom" ? "block" : "none";
      const label = (PROVIDERS[next.provider] || PROVIDERS.auto).label;
      summary.textContent = next.provider === "auto" || (PROVIDERS[next.provider] && PROVIDERS[next.provider].needsKey && !next.apiKey)
        ? "⚙ AI Engine: Built-In Free Backend (No API Key Needed) — Optional BYOK"
        : `⚙ AI Engine: ${label}${next.apiKey ? " (Key saved locally)" : ""}`;
      if (typeof onChange === "function") onChange(next);
    };
    [prov, key, model, base].forEach((n) => n.addEventListener("change", sync));
    key.addEventListener("input", sync);
    grid.appendChild(prov); grid.appendChild(key); grid.appendChild(model); grid.appendChild(base);
    details.appendChild(grid);
    details.appendChild(el("div", "", "Default mode uses RatanSec's live no-key backend (free-super-agent-ratan.vercel.app → ratan-patel.vercel.app → Pollinations → LLM7). Optional BYOK keys stay in your browser localStorage only."));
    container.appendChild(details);
    sync();
    return () => loadAiCfg(storageKey);
  }

  function renderMarkdown(container, raw) {
    clear(container);
    const text = String(raw || "");
    const parts = text.split(/(```[\s\S]*?```)/g);
    for (const part of parts) {
      if (part.startsWith("```") && part.endsWith("```") && part.length >= 6) {
        const inner = part.slice(3, -3);
        const nl = inner.indexOf("\n");
        const codeText = nl >= 0 ? inner.slice(nl + 1) : inner;
        const pre = el("pre", "md-pre");
        pre.appendChild(el("code", "", codeText));
        container.appendChild(pre);
      } else {
        part.split(/\n{2,}/).forEach((para) => {
          const t = para.trim();
          if (!t) return;
          const p = el("p", "md-p");
          t.split(/(`[^`]+`|\*\*[^*]+\*\*)/g).forEach((tok) => {
            if (!tok) return;
            if (tok.startsWith("`") && tok.endsWith("`") && tok.length >= 2) p.appendChild(el("code", "md-code", tok.slice(1, -1)));
            else if (tok.startsWith("**") && tok.endsWith("**") && tok.length >= 4) p.appendChild(el("strong", "", tok.slice(2, -2)));
            else p.appendChild(document.createTextNode(tok));
          });
          container.appendChild(p);
        });
      }
    }
  }

  function csvSafeCell(v) {
    let s = String(v ?? "");
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return `"${s.replace(/"/g, '""')}"`;
  }

  function stripComments(s) {
    return String(s || "")
      .replace(/\/\*[\s\S]*?\*\//g, " ")
      .replace(/^\s*#.*$/gm, "")
      .replace(/(^|\s)\/\/.*$/gm, "$1");
  }

  function saveStore(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (_) {}
  }
  function loadStore(key, fallback) {
    try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; } catch (_) { return fallback; }
  }

  global.RatanWebCore = {
    PROVIDERS,
    redactSecrets,
    el,
    clear,
    safeDownload,
    checkTargetScope,
    buildSarif,
    askAI,
    loadAiCfg,
    mountAiSettings,
    renderMarkdown,
    csvSafeCell,
    stripComments,
    saveStore,
    loadStore
  };
})(window);

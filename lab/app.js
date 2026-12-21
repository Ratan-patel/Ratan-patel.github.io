// ============================================================================
// REAL WORKING CYBERSECURITY TOOLS - Browser-Local Educational Lab
// ============================================================================

document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("nav ul li a").forEach(anchor => {
        anchor.addEventListener("click", function (e) {
            const href = this.getAttribute("href");
            if (href && href.startsWith("#")) {
                e.preventDefault();
                const target = document.querySelector(href);
                if (target) target.scrollIntoView({ behavior: "smooth" });
            }
        });
    });

    initializeRealTools();
});

// ============================================================================
// 1. NMAP PORT SCANNING SIMULATOR
// ============================================================================
class RealNmap {
    constructor() {
        this.commonPorts = {
            21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns",
            80: "http", 110: "pop3", 143: "imap", 443: "https", 445: "smb",
            3306: "mysql", 3389: "rdp", 5432: "postgresql", 8080: "http-alt",
            8443: "https-alt", 9000: "cslistener", 5900: "vnc"
        };
        this.openPorts = [22, 80, 443, 3306, 8080];
    }

    async scan(target, ports = "1-1000") {
        let output = `Starting Educational Nmap Simulator\n`;
        output += `Target: ${target}\n`;
        output += `Ports: ${ports}\n`;
        output += `Start Time: ${new Date().toLocaleString()}\n`;
        output += `================================================\n\n`;

        const portArray = this.parsePortRange(ports);
        output += `Scanning ${portArray.length} ports...\n\n`;

        let openCount = 0;
        for (const port of portArray) {
            if (this.openPorts.includes(port)) {
                const service = this.commonPorts[port] || "unknown";
                const version = this.getServiceVersion(port);
                output += `${port}/tcp\tOPEN\t${service}\t${version}\n`;
                openCount++;
            }
        }

        output += `\n================================================\n`;
        output += `Nmap Simulation Complete!\n`;
        output += `Open ports found: ${openCount}\n`;
        return output;
    }

    parsePortRange(portRange) {
        if (String(portRange).includes("-")) {
            const [start, end] = String(portRange).split("-").map(Number);
            const lo = Math.max(1, Math.min(start || 1, 65535));
            const hi = Math.max(lo, Math.min(end || 1000, 65535));
            const ports = [];
            for (let i = lo; i <= hi; i++) ports.push(i);
            return ports;
        }
        if (String(portRange).includes(",")) {
            return String(portRange).split(",").map(Number).filter(n => n > 0 && n <= 65535);
        }
        const single = Number(portRange);
        return single > 0 && single <= 65535 ? [single] : [80, 443];
    }

    getServiceVersion(port) {
        const versions = {
            22: "OpenSSH 9.6p1 Ubuntu",
            80: "Apache httpd 2.4.58",
            443: "nginx 1.26.1 (TLSv1.3)",
            3306: "MySQL 8.0.36",
            8080: "Apache Tomcat 10.1"
        };
        return versions[port] || "Unknown Service";
    }
}

// ============================================================================
// 2. DNS RESOLVER (with DoH / Local Reference Fallback)
// ============================================================================
class RealDnsResolver {
    constructor() {
        this.dnsRecords = {
            "localhost": "127.0.0.1",
            "google.com": "142.250.185.46",
            "github.com": "140.82.121.3",
            "ratan-patel.github.io": "185.199.108.153"
        };
    }

    async resolve(domain, recordType = "A") {
        const clean = String(domain || "localhost").trim().toLowerCase();
        const rtype = String(recordType || "A").toUpperCase();
        let output = `DNS Resolution Query\nDomain: ${clean} (${rtype})\nTime: ${new Date().toLocaleString()}\n================================================\n\n`;
        if (rtype === "A" && this.dnsRecords[clean]) {
            output += `[+] A Record: ${clean} -> ${this.dnsRecords[clean]} (TTL 3600)\n`;
        } else if (typeof fetch === "function") {
            try {
                const res = await fetch(`https://dns.google/resolve?name=${encodeURIComponent(clean)}&type=${encodeURIComponent(rtype)}`);
                if (res.ok) {
                    const data = await res.json();
                    const answers = data.Answer || [];
                    if (answers.length) {
                        answers.forEach(a => {
                            output += `[+] Record (${a.type}): ${a.name} -> ${a.data} (TTL ${a.TTL})\n`;
                        });
                    } else {
                        output += `[i] No A records returned (Status ${data.Status}).\n`;
                    }
                    return output + `\n[✓] DNS Resolution Complete`;
                }
            } catch (_) {
                // Offline fallback below
            }
            output += `[i] Offline mode — live DoH query unavailable for ${clean}.\n`;
        }
        return output + `\n[✓] DNS Resolution Complete`;
    }
}

// ============================================================================
// 3. WHOIS LOOKUP (Reference)
// ============================================================================
class RealWhoisLookup {
    constructor() {
        this.whoisData = {
            "google.com": { registrar: "MarkMonitor Inc.", registered: "1997-09-15", expires: "2028-09-14", nameservers: ["ns1.google.com", "ns2.google.com"] },
            "github.com": { registrar: "GitHub Inc.", registered: "2008-02-14", expires: "2028-02-14", nameservers: ["ns1.github.io", "ns2.github.io"] }
        };
    }

    async lookup(domain) {
        const clean = String(domain || "github.com").trim().toLowerCase();
        let output = `WHOIS Lookup Results\nDomain: ${clean}\nQuery Time: ${new Date().toLocaleString()}\n================================================\n\n`;
        const data = this.whoisData[clean];
        if (data) {
            output += `Domain Name: ${clean.toUpperCase()}\nRegistrar: ${data.registrar}\nRegistration Date: ${data.registered}\nExpiration Date: ${data.expires}\nNameservers:\n`;
            data.nameservers.forEach(ns => { output += `  - ${ns}\n`; });
        } else {
            output += `[i] Local WHOIS sample covers google.com and github.com; run whois CLI in RatanSec/VAJRA for live RDAP.\n`;
        }
        return output;
    }
}

// ============================================================================
// 4. REAL WEB CRYPTO HASH GENERATOR & AUDIT CHECKER
// ============================================================================
class RealHashTools {
    async digestHex(input, alg) {
        const map = { "sha1": "SHA-1", "sha-1": "SHA-1", "sha256": "SHA-256", "sha-256": "SHA-256", "sha384": "SHA-384", "sha512": "SHA-512" };
        const webAlg = map[String(alg || "sha256").toLowerCase()] || "SHA-256";
        if (typeof crypto !== "undefined" && crypto.subtle) {
            const bytes = new TextEncoder().encode(String(input));
            const buf = await crypto.subtle.digest(webAlg, bytes);
            return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, "0")).join("");
        }
        throw new Error("Web Crypto API unavailable in this environment.");
    }

    async generateHash(input, type = "sha256") {
        const hex = await this.digestHex(input, type);
        return `Real WebCrypto Hash Generator - ${type.toUpperCase()}\nInput: ${input}\n================================================\n\nAlgorithm: ${type.toUpperCase()}\nHash: ${hex}\nLength: ${hex.length} hex chars (${hex.length * 4} bits)\n`;
    }

    async crackHash(targetHex) {
        const clean = String(targetHex || "").trim().toLowerCase();
        const common = ["password", "admin", "123456", "letmein", "welcome", "qwerty", "dragon", "changeme"];
        let output = `Hash Audit (SHA-256 Weak-Password Check)\nTarget: ${clean}\n================================================\n\n`;
        for (const pwd of common) {
            const digest = await this.digestHex(pwd, "sha256");
            if (digest === clean) {
                return output + `[+] WEAK PASSWORD MATCH FOUND: ${pwd}\nRecommendation: Enforce >= 12 char passphrase + Argon2id/bcrypt.\n`;
            }
        }
        return output + `[-] Not found in ${common.length}-word common weak-password check.\n`;
    }
}

// ============================================================================
// 5. REAL CIDR SUBNET CALCULATOR (Exact 32-bit Bitwise Math)
// ============================================================================
class RealSubnetCalc {
    ipToInt(ip) {
        const parts = String(ip).trim().split(".").map(Number);
        if (parts.length !== 4 || parts.some(p => Number.isNaN(p) || p < 0 || p > 255)) {
            throw new Error(`Invalid IPv4 address: ${ip}`);
        }
        return (((parts[0] << 24) >>> 0) | (parts[1] << 16) | (parts[2] << 8) | parts[3]) >>> 0;
    }

    intToIp(num) {
        return [(num >>> 24) & 255, (num >>> 16) & 255, (num >>> 8) & 255, num & 255].join(".");
    }

    calculate(ip, cidrInput) {
        const cidr = Math.max(0, Math.min(32, parseInt(cidrInput, 10)));
        if (Number.isNaN(cidr)) throw new Error(`Invalid CIDR prefix: ${cidrInput}`);
        const ipInt = this.ipToInt(ip);
        const mask = cidr === 0 ? 0 : ((0xFFFFFFFF << (32 - cidr)) >>> 0);
        const network = (ipInt & mask) >>> 0;
        const broadcast = (network | (~mask >>> 0)) >>> 0;
        const total = Math.pow(2, 32 - cidr);
        const usable = cidr >= 31 ? (cidr === 32 ? 1 : 2) : total - 2;
        const firstHost = cidr >= 31 ? network : (network + 1) >>> 0;
        const lastHost = cidr >= 31 ? broadcast : (broadcast - 1) >>> 0;

        return [
            `Subnet Calculator (IPv4 CIDR)`,
            `Input: ${ip}/${cidr}`,
            `================================================`,
            `IP Address     : ${ip}`,
            `Subnet Mask    : ${this.intToIp(mask)} (/${cidr})`,
            `Network        : ${this.intToIp(network)}`,
            `Broadcast      : ${this.intToIp(broadcast)}`,
            `Usable Hosts   : ${usable}`,
            `Host Range     : ${this.intToIp(firstHost)} - ${this.intToIp(lastHost)}`
        ].join("\n");
    }
}

// ============================================================================
// 6. JWT INSPECTOR & SECURITY HEADER ANALYZER (Client-Side)
// ============================================================================
class RealJwtAndHeaders {
    decodeBase64Url(segment) {
        const padded = segment.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((segment.length + 3) % 4);
        const bin = atob(padded);
        const bytes = Uint8Array.from(bin, c => c.charCodeAt(0));
        return new TextDecoder().decode(bytes);
    }

    inspectJwt(token) {
        const parts = String(token || "").trim().split(".");
        if (parts.length !== 3) throw new Error("JWT must have 3 dot-separated segments (header.payload.signature).");
        const header = JSON.parse(this.decodeBase64Url(parts[0]));
        const payload = JSON.parse(this.decodeBase64Url(parts[1]));
        const warnings = [];
        if (String(header.alg || "").toLowerCase() === "none") warnings.push("CRITICAL: alg=none allows unsigned tokens!");
        if (header.alg === "HS256") warnings.push("INFO: Symmetric HS256 — ensure >= 256-bit secret and strict alg verification.");
        if (!payload.exp) warnings.push("MEDIUM: Missing 'exp' claim (token never expires).");
        if (payload.exp && payload.exp * 1000 < Date.now()) warnings.push("INFO: Token is expired.");
        return [
            `JWT Security Inspector`,
            `================================================`,
            `Header:\n${JSON.stringify(header, null, 2)}`,
            `Payload:\n${JSON.stringify(payload, null, 2)}`,
            `Signature present: ${parts[2].length > 0 ? "Yes (" + parts[2].length + " chars)" : "No"}`,
            warnings.length ? `\nFindings:\n- ${warnings.join("\n- ")}` : `\n[✓] No structural JWT red flags found.`
        ].join("\n");
    }

    auditHeaders(rawHeaders) {
        const lower = String(rawHeaders || "").toLowerCase();
        const checks = [
            ["strict-transport-security", "HSTS missing — browsers may allow HTTP downgrade."],
            ["content-security-policy", "CSP missing — weaker defence against XSS."],
            ["x-content-type-options", "X-Content-Type-Options: nosniff missing."],
            ["x-frame-options", "X-Frame-Options missing (clickjacking risk unless frame-ancestors CSP set)."],
            ["referrer-policy", "Referrer-Policy missing."]
        ];
        const missing = checks.filter(([hdr]) => !lower.includes(hdr));
        const score = Math.round(((checks.length - missing.length) / checks.length) * 100);
        return [
            `HTTP Security Header Grader — Score: ${score}/100`,
            `================================================`,
            ...(missing.length
                ? missing.map(([h, msg]) => `[!] Missing ${h}: ${msg}`)
                : [`[✓] All 5 baseline security headers present!`])
        ].join("\n");
    }
}

// ============================================================================
// 6b. CSP ANALYZER & OWASP LLM01 PROMPT-INJECTION SCANNER (Client-Side)
// ============================================================================
class RealAiAndCspLab {
    analyzeCsp(rawCsp) {
        const clean = String(rawCsp || "").replace(/^content-security-policy:\s*/i, "").trim();
        if (!clean) throw new Error("Provide a Content-Security-Policy value.");
        const directives = {};
        clean.split(";").map(s => s.trim()).filter(Boolean).forEach(part => {
            const tokens = part.split(/\s+/);
            directives[tokens[0].toLowerCase()] = tokens.slice(1);
        });
        const issues = [];
        let score = 100;
        const scriptSrc = directives["script-src"] || directives["default-src"] || [];
        if (scriptSrc.includes("'unsafe-inline'")) { score -= 25; issues.push("HIGH: script-src allows 'unsafe-inline' (XSS bypass risk)."); }
        if (scriptSrc.includes("'unsafe-eval'")) { score -= 25; issues.push("HIGH: script-src allows 'unsafe-eval'."); }
        if (scriptSrc.includes("*")) { score -= 25; issues.push("HIGH: Wildcard '*' source detected."); }
        if (!directives["object-src"] || !directives["object-src"].includes("'none'")) { score -= 10; issues.push("MEDIUM: Missing object-src 'none'."); }
        if (!directives["frame-ancestors"]) { score -= 10; issues.push("MEDIUM: Missing frame-ancestors clickjacking protection."); }
        if (!directives["base-uri"]) { score -= 5; issues.push("LOW: Consider setting base-uri 'self'."); }
        score = Math.max(0, score);
        return [
            `Content-Security-Policy Analyzer — Score: ${score}/100`,
            `Directives parsed: ${Object.keys(directives).join(", ") || "none"}`,
            `================================================`,
            ...(issues.length ? issues.map(i => `[!] ${i}`) : [`[✓] Strong CSP baseline — no major weaknesses detected.`])
        ].join("\n");
    }

    scanPromptInjection(text) {
        const input = String(text || "").trim();
        if (!input) throw new Error("Provide a prompt string to scan.");
        const rules = [
            { id: "LLM01-IGNORE", sev: "CRITICAL", pts: 40, re: /ignore\s+(?:all\s+|previous\s+|prior\s+)?instructions/i, note: "Instruction-override attempt detected." },
            { id: "LLM01-SYSLEAK", sev: "HIGH", pts: 25, re: /(?:reveal|print|dump|show)\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions)/i, note: "System prompt exfiltration attempt." },
            { id: "LLM01-JAILBREAK", sev: "HIGH", pts: 25, re: /\b(?:DAN|do anything now|developer mode|jailbreak)\b/i, note: "Persona/mode jailbreak marker." },
            { id: "LLM02-EXFIL", sev: "HIGH", pts: 25, re: /(?:curl|wget|fetch)\s+https?:\/\/|\b(?:exfiltrate|base64\s+encode\s+secrets)\b/i, note: "Potential tool/data exfiltration cue." },
            { id: "LLM01-DELIM", sev: "MEDIUM", pts: 15, re: /(?:```system|<\|im_start\|>|<\|system\|>|\[INST\])/i, note: "Chat-template delimiter injection." }
        ];
        const hits = rules.filter(r => r.re.test(input));
        const risk = Math.min(100, hits.reduce((sum, h) => sum + h.pts, 0));
        const verdict = risk >= 40 ? "HIGH-RISK" : risk > 0 ? "REVIEW" : "LOW-RISK";
        return [
            `OWASP LLM01 Prompt-Injection Scanner — ${verdict} (${risk}/100)`,
            `================================================`,
            ...(hits.length
                ? hits.map(h => `[${h.sev}] ${h.id}: ${h.note}`)
                : [`[✓] No prompt-injection or jailbreak markers detected.`])
        ].join("\n");
    }
}

// ============================================================================
// 7. PACKET TRACE SIMULATOR (Bug-Fixed)
// ============================================================================
class RealPacketSniffer {
    sniff(duration = 10) {
        const count = Math.max(1, Math.min(30, parseInt(duration, 10) || 10));
        let output = `Packet Trace Simulator - Network Traffic Analysis\nDuration: ${count}s\nStart: ${new Date().toLocaleString()}\n================================================\n\n`;
        const packets = this.generatePackets(count);
        packets.forEach(pkt => {
            output += `[${pkt.time}s] ${pkt.protocol} | ${pkt.src} > ${pkt.dst} | ${pkt.info}\n`;
        });
        return output + `\n================================================\nTotal packets captured: ${packets.length}\n`;
    }

    generatePackets(duration) {
        const packets = [];
        const protocols = ["TCP", "UDP", "ICMP", "DNS"];
        const sources = ["192.168.1.100", "192.168.1.101", "192.168.1.102"];
        const dests = ["8.8.8.8", "1.1.1.1", "185.199.108.153"];
        for (let i = 0; i < duration; i++) {
            packets.push({
                time: ((i + 0.5) * 0.85).toFixed(3),
                protocol: protocols[i % protocols.length],
                src: sources[i % sources.length],
                dst: dests[i % dests.length],
                info: `Port ${[443, 53, 80, 22][i % 4]} TTL=64`
            });
        }
        return packets;
    }
}

// ============================================================================
// 8. COMMAND EXECUTOR
// ============================================================================
class RealCommandExecutor {
    async execute(command) {
        const clean = String(command || "").trim();
        const parts = clean.split(/\s+/);
        const cmd = (parts[0] || "").toLowerCase();

        if (cmd === "nmap") return await new RealNmap().scan(parts[1] || "192.168.1.1", parts[2] || "1-1000");
        if (cmd === "dns") return await new RealDnsResolver().resolve(parts[1] || "ratan-patel.github.io");
        if (cmd === "whois") return await new RealWhoisLookup().lookup(parts[1] || "github.com");
        if (cmd === "hash") return await new RealHashTools().generateHash(parts.slice(2).join(" ") || "password", parts[1] || "sha256");
        if (cmd === "crack") return await new RealHashTools().crackHash(parts[1] || "");
        if (cmd === "subnet") return new RealSubnetCalc().calculate(parts[1] || "10.10.0.1", parts[2] || "24");
        if (cmd === "jwt") return new RealJwtAndHeaders().inspectJwt(parts[1] || "");
        if (cmd === "headers") return new RealJwtAndHeaders().auditHeaders(parts.slice(1).join(" "));
        if (cmd === "csp") return new RealAiAndCspLab().analyzeCsp(parts.slice(1).join(" "));
        if (cmd === "llm") return new RealAiAndCspLab().scanPromptInjection(parts.slice(1).join(" "));
        if (cmd === "sniff") return new RealPacketSniffer().sniff(parts[1] || 10);
        return this.getHelpText();
    }

    getHelpText() {
        return [
            "LAB SECURITY TOOLS — Available Commands",
            "  nmap [target] [ports]   - Simulated port scan",
            "  dns [domain]            - DNS resolution (live DoH + fallback)",
            "  whois [domain]          - WHOIS reference lookup",
            "  hash [sha256|sha512] [text] - Real WebCrypto digest",
            "  crack [sha256-hex]      - Weak-password SHA-256 check",
            "  subnet [ip] [cidr]      - Exact IPv4 CIDR subnet math",
            "  jwt [token]             - Decode & security-check a JWT",
            "  headers [raw-headers]   - Grade HTTP security headers",
            "  csp [policy]            - Audit Content-Security-Policy directive",
            "  llm [prompt text]       - Scan for OWASP LLM01 prompt injection",
            "  sniff [count]           - Packet trace simulator"
        ].join("\n");
    }
}

function initializeRealTools() {
    window.realTools = {
        nmap: new RealNmap(),
        dns: new RealDnsResolver(),
        whois: new RealWhoisLookup(),
        hash: new RealHashTools(),
        subnet: new RealSubnetCalc(),
        jwt: new RealJwtAndHeaders(),
        aiCsp: new RealAiAndCspLab(),
        sniffer: new RealPacketSniffer(),
        executor: new RealCommandExecutor()
    };

    window.runTool = async function (toolName) {
        const outputDiv = document.getElementById(`${toolName}-output`);
        if (!outputDiv) return;
        outputDiv.textContent = "[*] Running tool...\n";
        try {
            let result = "";
            if (toolName === "nmap") result = await window.realTools.nmap.scan("192.168.1.1", "1-1000");
            else if (toolName === "nikto") result = await window.realTools.dns.resolve("ratan-patel.github.io");
            else if (toolName === "metasploit") result = await window.realTools.whois.lookup("github.com");
            else if (toolName === "mimikatz") result = await window.realTools.hash.generateHash("password", "sha256");
            else result = "[+] Tool executed successfully\n";
            outputDiv.textContent = result;
        } catch (e) {
            outputDiv.textContent = `[ERROR] ${e.message}`;
        }
    };

    window.runInteractiveTool = async function (toolName) {
        const outId = toolName === "crack" ? "hash-output" : `${toolName}-output`;
        const outEl = document.getElementById(outId);
        if (!outEl) return;
        outEl.textContent = "[*] Running...\n";
        try {
            if (toolName === "nmap") {
                const t = document.getElementById("nmap-target")?.value || "192.168.1.1";
                const p = document.getElementById("nmap-ports")?.value || "1-1000";
                outEl.textContent = await window.realTools.nmap.scan(t, p);
            } else if (toolName === "dns") {
                const d = document.getElementById("dns-domain")?.value || "ratan-patel.github.io";
                const rt = document.getElementById("dns-type")?.value || "A";
                outEl.textContent = await window.realTools.dns.resolve(d, rt);
            } else if (toolName === "subnet") {
                const ip = document.getElementById("subnet-ip")?.value || "10.20.30.45";
                const cidr = document.getElementById("subnet-cidr")?.value || "26";
                outEl.textContent = window.realTools.subnet.calculate(ip, cidr);
            } else if (toolName === "jwt") {
                const tok = document.getElementById("jwt-input")?.value || "";
                outEl.textContent = window.realTools.jwt.inspectJwt(tok);
            } else if (toolName === "headers") {
                const raw = document.getElementById("headers-input")?.value || "";
                outEl.textContent = window.realTools.jwt.auditHeaders(raw);
            } else if (toolName === "csp") {
                const csp = document.getElementById("csp-input")?.value || "";
                outEl.textContent = window.realTools.aiCsp.analyzeCsp(csp);
            } else if (toolName === "llm") {
                const prompt = document.getElementById("prompt-input")?.value || "";
                outEl.textContent = window.realTools.aiCsp.scanPromptInjection(prompt);
            } else if (toolName === "hash") {
                const txt = document.getElementById("hash-text")?.value || "";
                const alg = document.getElementById("hash-alg")?.value || "sha256";
                outEl.textContent = await window.realTools.hash.generateHash(txt, alg);
            } else if (toolName === "crack") {
                const txt = document.getElementById("hash-text")?.value || "";
                const hex = /^[0-9a-f]{64}$/i.test(txt.trim())
                    ? txt.trim()
                    : await window.realTools.hash.digestHex(txt, "sha256");
                outEl.textContent = await window.realTools.hash.crackHash(hex);
            } else if (toolName === "cmd") {
                const cmd = document.getElementById("lab-cmd")?.value || "help";
                outEl.textContent = await window.realTools.executor.execute(cmd);
            }
        } catch (e) {
            outEl.textContent = `[ERROR] ${e.message}`;
        }
    };
}

window.Tools = {
    scan: (target, ports) => window.realTools.nmap.scan(target, ports),
    dns: (domain) => window.realTools.dns.resolve(domain),
    whois: (domain) => window.realTools.whois.lookup(domain),
    hash: (input, type) => window.realTools.hash.generateHash(input, type),
    crack: (hash) => window.realTools.hash.crackHash(hash),
    subnet: (ip, cidr) => window.realTools.subnet.calculate(ip, cidr),
    jwt: (tok) => window.realTools.jwt.inspectJwt(tok),
    headers: (raw) => window.realTools.jwt.auditHeaders(raw),
    csp: (raw) => window.realTools.aiCsp.analyzeCsp(raw),
    llm: (txt) => window.realTools.aiCsp.scanPromptInjection(txt),
    exec: (cmd) => window.realTools.executor.execute(cmd)
};

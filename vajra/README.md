# ⚡ Operation Vajra — VAJRA v2.11.0 (AI Ethical Hacking Agent)

<p align="center"><img src="web/icon-512.png" width="110" alt="VAJRA"></p>

**Operation Vajra (VAJRA v2.11.0)** ek **AI-powered ethical hacking & security operations agent** hai jo Android ke **Termux** aur Linux shells par bina kisi pip dependency ke chalta hai. Hinglish/English mein instruction do — "is target ka recon karo", "Web & API audit mission chalao" — aur agent authorized scope verify karke tools run karega, confirmed findings record karega, aur SHA-256 hash-chained **SARIF 2.1.0 / JSON / HTML / Markdown** audit report banayega.

> ⚖️ **Authorized testing only:** Sirf labs, CTFs (TryHackMe / HackTheBox), apne assets, ya written authorization wale targets. Destructive patterns aur cloud metadata endpoints (`169.254.169.254`, `metadata.google.internal`) hard-blocked hain.

---

## ✨ What's New in v2.11.0 (Operation Vajra)

- 🎯 **5 Guided Mission Playbooks** (`recon-sweep`, `web-api-audit`, `network-surface`, `cloud-ssl-audit`, `quick-triage`) with OWASP & MITRE ATT&CK mapping
- 🛡️ **SARIF 2.1.0 + JSON + HTML + Markdown Reports** (`--sarif-report`, `--json-report`, `--html-report`, `--report`)
- 🌐 **Built-In Passive HTTP/TLS Security Probe** (`vajra --probe <url>` & AI `passive_probe()` tool — works with zero external binaries)
- 📥 **Nmap `-oX` XML Findings Correlator** (`vajra --import-nmap scan.xml` & Web UI importer)
- 💾 **Engagement Sessions** (`/save`, `/load`, `/sessions`, `/api/sessions`) + **`--doctor`** diagnostics
- 📌 **Structured Findings Ledger** (`~/.vajra/findings.json`) — AI tool `record_finding()` ya manual UI/CLI se severity-wise findings save karo
- 🔗 **SHA-256 Hash-Chained Audit Ledger** (`~/.vajra/audit.jsonl`) + `vajra --verify-audit` tamper detection
- 🧰 **60 Tools Across 9 Categories** (`subfinder`, `httpx`, `ffuf`, `whatweb`, `masscan`, `wpscan`, `sslscan`, `jwt_tool` added)
- 🔐 **Hardened Local-First Server & LAN Token Auth** (`127.0.0.1` default; `--host 0.0.0.0` automatically enables `VAJRA_TOKEN`)
- 🤖 **9 AI Backends + Auto Failover**: Pollinations + LLM7 Free (keyless), Groq (`openai/gpt-oss-120b`), Cerebras (`gpt-oss-120b`), Google Gemini (`gemini-3.8-flash` / `gemini-4-hydrogen` / `gemini-3.5-flash-lite`), Hugging Face Router (`openai/gpt-oss-120b:fastest`), OpenRouter (`openrouter/free`), OpenAI, Ollama (offline), Custom endpoint
- 🧪 **Offline Unit Test Suite** (`vajra/tests/test_vajra.py`)

---

## ☁️ One-Click Cloud Lab (GitHub Codespaces)

Bina Termux ya local Linux ke seedha browser mein **Operation Vajra v2.11.0 Web UI (port `8080`)** + **RatanSec OS v2.7 (port `8000`)** + `vajra` / `ratan-agent` CLI launch karo:

- Launch from `feat/cybersec-upgrade` PR branch: https://codespaces.new/Ratan-patel/Ratan-patel.github.io/tree/feat/cybersec-upgrade
- Launch from `main` (after PR merge): https://codespaces.new/Ratan-patel/Ratan-patel.github.io/tree/main

## 🚀 Quick Start (Termux / Linux)

```bash
curl -fsSL https://ratan-patel.github.io/vajra/bootstrap.sh | bash
```

Ya repo clone karke:
```bash
cd vajra
python3 vajra.py --selftest
python3 vajra.py --missions
python3 vajra.py --server       # http://127.0.0.1:8080 (or --host 0.0.0.0 for LAN with token)
```

---

## 🧰 CLI Commands

```bash
vajra                              # Interactive Hinglish/English REPL
vajra --mission recon-sweep ex.com # Guided Operation Vajra playbook
vajra --tools                      # Check 60 tools across 9 categories
vajra --findings                   # View recorded findings
vajra --probe https://ex.com        # Built-in scope-checked HTTP/TLS header check
vajra --import-nmap scan.xml       # Auto-correlate Nmap -oX findings
vajra --doctor                     # System, installed tools & audit summary
vajra --verify-audit               # Verify SHA-256 audit chain integrity
vajra --sarif-report               # SARIF 2.1.0 report (GitHub Code Scanning ready)
vajra --json-report                # Machine-readable JSON report
vajra --report                     # Markdown report
vajra --html-report                # HTML dark-theme executive report
vajra --selftest                   # Self-diagnostic check
```

## 🧪 Tests

```bash
cd vajra
python3 -m unittest discover -s tests -v
```

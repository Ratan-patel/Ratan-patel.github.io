# ⚡ Operation Vajra — VAJRA v2.0 (AI Ethical Hacking Agent)

<p align="center"><img src="web/icon-512.png" width="110" alt="VAJRA"></p>

**Operation Vajra (VAJRA v2.0)** ek **AI-powered ethical hacking & security operations agent** hai jo Android ke **Termux** aur Linux shells par bina kisi pip dependency ke chalta hai. Hinglish/English mein instruction do — "is target ka recon karo", "Web & API audit mission chalao" — aur agent authorized scope verify karke tools run karega, confirmed findings record karega, aur SHA-256 hash-chained audit report banayega.

> ⚖️ **Authorized testing only:** Sirf labs, CTFs (TryHackMe / HackTheBox), apne assets, ya written authorization wale targets. Destructive patterns aur cloud metadata endpoints (`169.254.169.254`, `metadata.google.internal`) hard-blocked hain.

---

## ✨ What's New in v2.0 (Operation Vajra)

- 🎯 **5 Guided Mission Playbooks** (`recon-sweep`, `web-api-audit`, `network-surface`, `cloud-ssl-audit`, `quick-triage`) with OWASP & MITRE ATT&CK mapping
- 📌 **Structured Findings Ledger** (`~/.vajra/findings.json`) — AI tool `record_finding()` ya manual UI/CLI se severity-wise findings save karo
- 🔗 **SHA-256 Hash-Chained Audit Ledger** (`~/.vajra/audit.jsonl`) + `vajra --verify-audit` tamper detection
- 🧰 **40 Tools Across 9 Phases** (`subfinder`, `httpx`, `ffuf`, `whatweb`, `masscan`, `wpscan`, `sslscan`, `jwt_tool` added)
- 🌐 **Markdown + Styled HTML Executive Reports** (`vajra --report` / `vajra --html-report`)
- 🔐 **Hardened Local-First Server & LAN Token Auth** (`127.0.0.1` default; `--host 0.0.0.0` automatically enables `VAJRA_TOKEN`)
- 🤖 **7 AI Backends**: Groq, Google Gemini (`gemini-2.5-flash`), Hugging Face Router, OpenRouter, OpenAI, Ollama (offline), Custom endpoint
- 🧪 **Offline Unit Test Suite** (`vajra/tests/test_vajra.py`)

---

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
vajra --tools                      # Check 40 tools across 9 phases
vajra --findings                   # View recorded findings
vajra --verify-audit               # Verify SHA-256 audit chain integrity
vajra --report                     # Markdown report
vajra --html-report                # HTML dark-theme executive report
vajra --selftest                   # Self-diagnostic check
```

## 🧪 Tests

```bash
cd vajra
python3 -m unittest discover -s tests -v
```

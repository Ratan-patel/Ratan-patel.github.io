#!/usr/bin/env bash
# Unified workstation controller for RatanSec 16GB Pro Codespaces VM.
# Commands: status | start [full|dashboard|superagent|vajra|ai] | stop | doctor | vm
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Support invocation via /usr/local/bin/ratan-workstation inside Codespaces.
if [ -d "${SCRIPT_DIR}/../superagent" ]; then
  REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
elif [ -d "${PWD}/ratansec-os/superagent" ]; then
  REPO_ROOT="${PWD}"
elif [ -d "/workspaces/Ratan-patel.github.io/ratansec-os" ]; then
  REPO_ROOT="/workspaces/Ratan-patel.github.io"
else
  REPO_ROOT="$(pwd)"
fi

GRN=$'\033[32m'; YLW=$'\033[33m'; RED=$'\033[31m'; BLD=$'\033[1m'; N=$'\033[0m'
CMD="${1:-status}"
ARG="${2:-full}"

probe_http() {
  local name="$1" url="$2"
  if curl -fsS --max-time 1 "$url" >/dev/null 2>&1; then
    printf '  %s[LIVE]%s  %-28s %s\n' "$GRN" "$N" "$name" "$url"
  else
    printf '  %s[OFF]%s   %-28s %s\n' "$YLW" "$N" "$name" "$url"
  fi
}

cmd_status() {
  local hmb hcpu dfree prof
  hmb="$(awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo 2>/dev/null || echo 4096)"
  hcpu="$(nproc 2>/dev/null || echo 2)"
  dfree="$(df -h "${REPO_ROOT}" 2>/dev/null | awk 'NR==2 {print $4}' || echo '?')"
  if [ "$hmb" -le 5632 ]; then prof="4gb-lite"; elif [ "$hmb" -le 12288 ]; then prof="8gb-standard"; else prof="16gb-pro"; fi
  printf '%sRatanSec Cloud Workstation Status%s  (%s MB RAM / %s CPUs / %s free · %s)\n' "$BLD" "$N" "$hmb" "$hcpu" "$dfree" "$prof"
  probe_http "Super Agent / Dashboard" "http://127.0.0.1:8000"
  probe_http "Operation Vajra v2.11"   "http://127.0.0.1:8080"
  probe_http "Ratan AI v2.4 Workbench" "http://127.0.0.1:8090/ratan-ai.html"
  probe_http "Ratan OS noVNC Desktop"  "http://127.0.0.1:6080/vnc.html"
  if command -v vmctl >/dev/null 2>&1; then
    echo "  vmctl   : $(vmctl status | head -n 1)"
  fi
}

cmd_doctor() {
  printf '%sRatanSec 16GB Pro Workstation Doctor%s\n' "$BLD" "$N"
  for bin in python3 curl jq tmux nmap nikto sqlmap ffuf gobuster nuclei shellcheck qemu-system-x86_64 websockify vmctl bwrap opengrep syft grype osv-scanner cosign slsa-verifier garak promptfoo pyrit ollama; do
    if command -v "$bin" >/dev/null 2>&1; then
      printf '  %s[OK]%s   %s\n' "$GRN" "$N" "$bin"
    else
      printf '  %s[MISS]%s %s\n' "$YLW" "$N" "$bin"
    fi
  done
  for rel in "ratansec-os/superagent/settings.py" "vajra/vajra.py" "ratan-agent/ratan.py" "ratan-ai.html"; do
    if [ -f "${REPO_ROOT}/${rel}" ]; then
      printf '  %s[OK]%s   %s\n' "$GRN" "$N" "$rel"
    else
      printf '  %s[MISS]%s %s\n' "$RED" "$N" "$rel"
    fi
  done
  cmd_status
}


cmd_ai_check() {
  printf '%s2026 Built-In & Local AI Endpoint Check%s\n' "$BLD" "$N"
  for ep in "https://free-super-agent-ratan.vercel.app/api/chat" "https://ratan-patel.vercel.app/api/chat"; do
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 4 "$ep" 2>/dev/null || echo "000")"
    if [ "$code" != "000" ] && [ "$code" -lt 500 ] 2>/dev/null; then
      printf '  %s[OK]%s   %-52s HTTP %s\n' "$GRN" "$N" "$ep" "$code"
    else
      printf '  %s[DOWN]%s %-52s HTTP %s\n' "$YLW" "$N" "$ep" "$code"
    fi
  done
  if curl -fsS --max-time 1 "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
    printf '  %s[OK]%s   Local Ollama (127.0.0.1:11434) LIVE\n' "$GRN" "$N"
  else
    printf '  %s[OPT]%s  Local Ollama not running (optional offline inference)\n' "$YLW" "$N"
  fi
}

cmd_mlbom() {
  python3 - "$REPO_ROOT" <<'PY_WS_MLBOM'
import json, shutil, sys, uuid
from datetime import datetime, timezone
from pathlib import Path

root = Path(sys.argv[1])
tools = []
for name, cat in [
    ("garak", "ai-red-team"), ("promptfoo", "ai-red-team"), ("pyrit", "ai-red-team"),
    ("opengrep", "sast"), ("syft", "sbom"), ("grype", "sca"), ("osv-scanner", "sca"),
    ("cosign", "signing"), ("slsa-verifier", "slsa"), ("bwrap", "sandbox"),
    ("ollama", "local-ai"), ("qemu-system-x86_64", "hypervisor"), ("nmap", "recon"),
]:
    p = shutil.which(name)
    if p:
        tools.append({"type": "application", "bom-ref": f"bin-{name}", "name": name, "properties": [{"name": "ratan:category", "value": cat}, {"name": "ratan:path", "value": p}]})

doc = {
    "$schema": "http://cyclonedx.org/schema/bom-1.7.schema.json",
    "bomFormat": "CycloneDX",
    "specVersion": "1.7",
    "serialNumber": f"urn:uuid:{uuid.uuid4()}",
    "version": 1,
    "metadata": {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "component": {"type": "platform", "name": "ratansec-pro-16gb-workstation", "version": "2.7.0"},
        "properties": [
            {"name": "owasp:agentic", "value": "ASI01-ASI10 (2026)"},
            {"name": "owasp:top10", "value": "2025 / ASVS 5.0"},
            {"name": "mcp:spec", "value": "2026-07-28"},
            {"name": "pqc:standards", "value": "NIST FIPS 203/204/205"},
            {"name": "repo:root", "value": str(root)},
        ],
    },
    "components": [
        {"type": "application", "bom-ref": "app-superagent", "name": "RatanSec Super Agent", "version": "2.7.0"},
        {"type": "application", "bom-ref": "app-vajra", "name": "Operation Vajra", "version": "2.11.0"},
        {"type": "application", "bom-ref": "app-ratan-cli", "name": "RATAN Terminal Agent", "version": "2.8.0"},
        {"type": "application", "bom-ref": "app-ratan-ai", "name": "Ratan AI Workbench", "version": "2.4"},
        {"type": "cryptographic-asset", "bom-ref": "pqc-ml-kem-768", "name": "ML-KEM-768", "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {"nistQuantumSecurityLevel": 3}}},
        {"type": "cryptographic-asset", "bom-ref": "pqc-ml-dsa-65", "name": "ML-DSA-65", "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {"nistQuantumSecurityLevel": 3}}},
        {"type": "cryptographic-asset", "bom-ref": "pqc-slh-dsa-128f", "name": "SLH-DSA-SHA2-128f", "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {"nistQuantumSecurityLevel": 1}}},
        *tools,
    ],
}
print(json.dumps(doc, indent=2))
PY_WS_MLBOM
}

cmd_vm() {
  cat <<'EOF'
Ratan OS VM Companion (16 GB Pro recommended: 8 GB guest RAM / 8 GB host headroom):
  git clone --depth 1 https://github.com/Ratan-patel/ratan-os-vm.git "$HOME/ratan-os-vm"
  bash "$HOME/ratan-os-vm/.devcontainer/setup.sh"
  RATAN_VM_RAM=8192M RATAN_VM_CPUS=4 RATAN_QEMU_SANDBOX=on vmctl start ratansec
  vmctl status | vmctl harden-check | vmctl profile
EOF
}

case "$CMD" in
  status) cmd_status ;;
  start)  bash "${REPO_ROOT}/ratansec-os/scripts/codespace-start.sh" --mode "$ARG" ;;
  stop)   bash "${REPO_ROOT}/ratansec-os/scripts/codespace-start.sh" --stop ;;
  doctor) cmd_doctor ;;
  ai-check) cmd_ai_check ;;
  mlbom)  cmd_mlbom ;;
  vm)     cmd_vm ;;
  -h|--help|help)
    echo "Usage: ratan-workstation [status|start [full|dashboard|superagent|vajra|ai]|stop|doctor|ai-check|mlbom|vm]"
    ;;
  *) echo "Unknown command: $CMD" >&2; exit 1 ;;
esac
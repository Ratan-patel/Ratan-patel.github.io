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
  for bin in python3 curl jq tmux nmap nikto sqlmap ffuf gobuster nuclei shellcheck qemu-system-x86_64 websockify vmctl; do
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
  vm)     cmd_vm ;;
  -h|--help|help)
    echo "Usage: ratan-workstation [status|start [full|dashboard|superagent|vajra|ai]|stop|doctor|vm]"
    ;;
  *) echo "Unknown command: $CMD" >&2; exit 1 ;;
esac
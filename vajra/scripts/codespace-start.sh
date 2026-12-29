#!/usr/bin/env bash
# Dedicated GitHub Codespaces launcher for Operation Vajra v2.11
# Usage:
#   bash vajra/scripts/codespace-start.sh                  # start Web Console on 127.0.0.1:8080
#   bash vajra/scripts/codespace-start.sh --install-deps   # install authorized CLI tools (apt)
#   bash vajra/scripts/codespace-start.sh --stop           # stop Vajra Web Console
#   bash vajra/scripts/codespace-start.sh --doctor         # run Vajra doctor + tool inventory
#   bash vajra/scripts/codespace-start.sh --selftest       # run built-in 13-check selftest
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
VAJRA_DIR="${REPO_ROOT}/vajra"
export VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
BIND_HOST="${VAJRA_BIND_HOST:-127.0.0.1}"
PORT="${VAJRA_PORT:-8080}"

mkdir -p "${VAJRA_HOME}"
chmod 700 "${VAJRA_HOME}" 2>/dev/null || true
[ -f "${VAJRA_HOME}/config.json" ] && chmod 600 "${VAJRA_HOME}/config.json" 2>/dev/null || true

if [[ ! "${PORT}" =~ ^[0-9]+$ ]] || (( PORT < 1 || PORT > 65535 )); then
  echo "ERROR: Invalid VAJRA_PORT=${PORT} (expected 1..65535)" >&2
  exit 2
fi

GRN=$'\033[32m'; YLW=$'\033[33m'; CYN=$'\033[36m'; BLD=$'\033[1m'; DIM=$'\033[2m'; N=$'\033[0m'

install_deps() {
  local SUDO=""
  [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1 && SUDO="sudo"
  if command -v apt-get >/dev/null 2>&1; then
    echo "Installing authorized Vajra CLI toolkit..."
    $SUDO apt-get update -qq || true
    $SUDO apt-get install -y --no-install-recommends \
      nmap whatweb nikto sqlmap whois dnsutils curl jq tmux ripgrep shellcheck sslscan openssl ca-certificates \
      || true
    $SUDO apt-get install -y --no-install-recommends ffuf gobuster 2>/dev/null || true
    $SUDO apt-get install -y --no-install-recommends nuclei 2>/dev/null || true
  fi
  echo "Done. Optional tools (opengrep, caido, syft, grype, osv-scanner, tlsx, naabu, garak, bloodhound-ce) are indexed in 'vajra --tools'."
}

case "${1:-start}" in
  --install-deps)
    install_deps
    exit 0
    ;;
  --stop)
    pkill -f "vajra.py --server" >/dev/null 2>&1 || true
    printf '%sStopped Operation Vajra Web Console.%s\n' "$GRN" "$N"
    exit 0
    ;;
  --doctor)
    exec python3 "${VAJRA_DIR}/vajra.py" --doctor
    ;;
  --selftest)
    exec python3 "${VAJRA_DIR}/vajra.py" --selftest
    ;;
  -h|--help)
    sed -n '2,8p' "$0"
    exit 0
    ;;
esac

HOST_MB="$(awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo 2>/dev/null || echo 4096)"
HOST_CPUS="$(nproc 2>/dev/null || echo 2)"
if (( HOST_MB <= 5632 )); then
  PROFILE="4gb-lite"
elif (( HOST_MB <= 12288 )); then
  PROFILE="8gb-standard"
else
  PROFILE="16gb-pro"
fi

pkill -f "vajra.py --server" >/dev/null 2>&1 || true
sleep 0.5
nohup python3 "${VAJRA_DIR}/vajra.py" --server --host "${BIND_HOST}" --port "${PORT}" >/tmp/vajra.log 2>&1 &

LIVE=0
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS --max-time 1 "http://${BIND_HOST}:${PORT}" >/dev/null 2>&1; then
    LIVE=1
    break
  fi
  sleep 0.5
done

AI_STATUS="${GRN}ON${N} (Built-In Free AI — Pollinations / LLM7 auto-failover, no key needed)"
for k in GROQ_API_KEY GEMINI_API_KEY CEREBRAS_API_KEY OPENROUTER_API_KEY HF_TOKEN OPENAI_API_KEY; do
  if [ -n "${!k:-}" ]; then
    AI_STATUS="${GRN}ON${N} (Key active: ${k} + Free failover)"
    break
  fi
done

printf '\n'
printf '  %s╔══════════════════════════════════════════════════════════════════╗%s\n' "$CYN" "$N"
printf '  %s║%s  %sOPERATION VAJRA v2.11 — Codespaces Edition READY%s                %s║%s\n' "$CYN" "$N" "$BLD" "$N" "$CYN" "$N"
printf '  %s╚══════════════════════════════════════════════════════════════════╝%s\n' "$CYN" "$N"
printf '   %sMachine:%s    %s MB RAM / %s CPUs · %s\n' "$GRN" "$N" "$HOST_MB" "$HOST_CPUS" "$PROFILE"
if [ "$LIVE" -eq 1 ]; then
  printf '   %sWeb UI:%s     %sLIVE%s -> http://%s:%s (Codespaces port %s, %sprivate%s)\n' "$GRN" "$N" "$GRN" "$N" "$BIND_HOST" "$PORT" "$PORT" "$YLW" "$N"
else
  printf '   %sWeb UI:%s     %swaiting%s — check /tmp/vajra.log:\n' "$YLW" "$N" "$YLW" "$N"
  tail -n 10 /tmp/vajra.log 2>/dev/null | sed 's/^/     /' || true
fi
printf '   %sVAJRA_HOME:%s %s (chmod 700)\n' "$GRN" "$N" "$VAJRA_HOME"
printf '   %sAI:%s         %s\n' "$GRN" "$N" "$AI_STATUS"
printf '\n   %sCommands:%s   vajra --doctor | --tools | --missions | --selftest | --verify-audit | --bundle\n' "$BLD" "$N"
printf '   %sStop:%s       bash vajra/scripts/codespace-start.sh --stop   %sLog:%s /tmp/vajra.log\n\n' "$DIM" "$N" "$DIM" "$N"
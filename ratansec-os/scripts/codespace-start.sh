#!/usr/bin/env bash
# GitHub Codespaces auto-start launcher for RatanSec OS, Super Agent v2.7,
# Operation Vajra v2.11, RATAN CLI v2.8 & Ratan AI v2.4.
# Usage:
#   bash ratansec-os/scripts/codespace-start.sh                 # default dashboard (port 8000)
#   bash ratansec-os/scripts/codespace-start.sh --mode superagent
#   bash ratansec-os/scripts/codespace-start.sh --mode vajra
#   bash ratansec-os/scripts/codespace-start.sh --mode all
set -uo pipefail
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "${REPO_ROOT}/ratansec-os" || exit 1

MODE="${RATAN_MODE:-dashboard}"
while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE="${2:-dashboard}"; shift 2 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) shift ;;
  esac
done

CY=$'\033[36m'; BOLD=$'\033[1m'; GRN=$'\033[32m'; YLW=$'\033[33m'; DIM=$'\033[2m'; N=$'\033[0m'

# 0) Detect host RAM/CPU profile (works cleanly on 4GB, 8GB & 16GB+ Codespaces).
HOST_MB=4096
if [ -r /proc/meminfo ]; then
  HOST_MB="$(awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo)"
fi
HOST_CPUS="$(nproc 2>/dev/null || echo 2)"
if [ "$HOST_MB" -le 5632 ]; then
  PROFILE="4gb-lite (max 1 concurrent heavy service recommended)"
elif [ "$HOST_MB" -le 12288 ]; then
  PROFILE="8gb-standard"
else
  PROFILE="16gb-pro (SuperAgent + Vajra + scans ready)"
fi

# 1) Create .env safely if missing & enforce strict permissions.
if [ ! -f .env ]; then
  bash setup.sh --no-tools --no-start >/tmp/ratansec-setup.log 2>&1 || true
fi
mkdir -p data/reports
chmod 700 data data/reports 2>/dev/null || true
[ -f .env ] && chmod 600 .env 2>/dev/null || true

# 2) Stop any previous instance cleanly.
if [ "$MODE" = "dashboard" ] || [ "$MODE" = "superagent" ] || [ "$MODE" = "all" ]; then
  pkill -f "app.webui" >/dev/null 2>&1 || true
  pkill -f "superagent.webui" >/dev/null 2>&1 || true
fi
if [ "$MODE" = "vajra" ] || [ "$MODE" = "all" ]; then
  pkill -f "vajra.py --server" >/dev/null 2>&1 || true
fi
sleep 1

# 3) Start requested service(s).
DASH_LABEL="RatanSec OS Dashboard (port 8000)"
if [ "$MODE" = "superagent" ]; then
  DASH_LABEL="RatanSec Super Agent v2.7 (158 tools, port 8000)"
  nohup bash scripts/superagent.sh --port 8000 >/tmp/ratansec.log 2>&1 &
elif [ "$MODE" = "dashboard" ] || [ "$MODE" = "all" ]; then
  nohup bash start.sh >/tmp/ratansec.log 2>&1 &
fi

if [ "$MODE" = "vajra" ] || [ "$MODE" = "all" ]; then
  nohup python3 "${REPO_ROOT}/vajra/vajra.py" --server --host 127.0.0.1 --port 8080 >/tmp/vajra.log 2>&1 &
fi

# 3b) Live HTTP health check (up to 12s) so startup failures are immediately visible.
wait_http() {
  local url="$1" logf="$2" label="$3"
  local i=0
  while [ "$i" -lt 12 ]; do
    if curl -fsS --max-time 1 "$url" >/dev/null 2>&1; then
      printf '   %sHealth:%s     %s LIVE (%s)\n' "$GRN" "$N" "$label" "$url"
      return 0
    fi
    sleep 1
    i=$((i + 1))
  done
  printf '   %sWarning:%s    %s did not answer yet (%s) — last log lines:\n' "$YLW" "$N" "$label" "$logf"
  [ -f "$logf" ] && tail -n 10 "$logf" | sed 's/^/     /'
  return 1
}

# 4) Inspect auth & AI status honestly (Built-In Free AI works without a key!).
PASS="$(grep -E '^APP_PASSWORD=' .env 2>/dev/null | cut -d= -f2- || true)"
AI_STATUS="${GRN}ON${N} (Built-In Free AI / Auto-Failover — no key required)"
for k in GEMINI_API_KEY GROQ_API_KEY CEREBRAS_API_KEY OPENROUTER_API_KEY HF_TOKEN; do
  if grep -qE "^${k}=.+" .env 2>/dev/null || [ -n "${!k:-}" ]; then
    AI_STATUS="${GRN}ON${N} (Key active: ${k} + Free failover)"
    break
  fi
done

printf '\n'
printf '  %s╔══════════════════════════════════════════════════════════════════╗%s\n' "$CY" "$N"
printf '  %s║%s  %sRatanSec Codespaces VM READY%s — Authorized Security Suite        %s║%s\n' "$CY" "$N" "$BOLD" "$N" "$CY" "$N"
printf '  %s╚══════════════════════════════════════════════════════════════════╝%s\n' "$CY" "$N"
printf '   %sMachine:%s    %s MB RAM / %s CPUs · %s\n' "$GRN" "$N" "$HOST_MB" "$HOST_CPUS" "$PROFILE"
printf '   %sMode:%s       %s (%s)\n' "$GRN" "$N" "$MODE" "$DASH_LABEL"
printf '   %sPorts:%s      8000 (Dashboard) · 8080 (Vajra) · 8090 (Ratan AI) — all %sprivate%s\n' "$GRN" "$N" "$YLW" "$N"
printf '   %sPassword:%s   %s\n' "$GRN" "$N" "${PASS:-(not set — check ratansec-os/.env)}"
printf '   %sAI:%s         %s\n' "$GRN" "$N" "$AI_STATUS"
if [ "$MODE" = "dashboard" ] || [ "$MODE" = "superagent" ] || [ "$MODE" = "all" ]; then
  wait_http "http://127.0.0.1:8000" "/tmp/ratansec.log" "Dashboard" || true
fi
if [ "$MODE" = "vajra" ] || [ "$MODE" = "all" ]; then
  wait_http "http://127.0.0.1:8080" "/tmp/vajra.log" "Operation Vajra" || true
fi
printf '\n   %sQuick Launchers:%s\n' "$BOLD" "$N"
printf '     • Super Agent v2.7 (158 tools): bash ratansec-os/scripts/codespace-start.sh --mode superagent\n'
printf '     • Operation Vajra v2.11 (60)  : python3 ../vajra/vajra.py --server --host 127.0.0.1 --port 8080\n'
printf '     • Both (8000 + 8080)          : bash ratansec-os/scripts/codespace-start.sh --mode all\n'
printf '     • RATAN CLI Agent v2.8        : python3 ../ratan-agent/ratan.py chat\n'
printf '     • Ratan AI v2.4 Local UI      : python3 -m http.server 8090 --bind 127.0.0.1 --directory ..\n'
printf '\n   %sLogs:%s /tmp/ratansec.log · /tmp/vajra.log\n\n' "$DIM" "$N"
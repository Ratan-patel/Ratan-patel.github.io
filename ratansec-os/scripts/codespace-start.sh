#!/usr/bin/env bash
# GitHub Codespaces auto-start launcher for RatanSec OS, Super Agent v2.7,
# Operation Vajra v2.11, RATAN CLI v2.8 & Ratan AI v2.4.
# Usage:
#   bash ratansec-os/scripts/codespace-start.sh                  # auto (full on 16GB+, dashboard on 4/8GB)
#   bash ratansec-os/scripts/codespace-start.sh --mode full      # Super Agent 8000 + Vajra 8080 + Ratan AI 8090
#   bash ratansec-os/scripts/codespace-start.sh --mode superagent
#   bash ratansec-os/scripts/codespace-start.sh --mode vajra
#   bash ratansec-os/scripts/codespace-start.sh --mode ai
#   bash ratansec-os/scripts/codespace-start.sh --stop
set -uo pipefail
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "${REPO_ROOT}/ratansec-os" || exit 1

MODE="${RATAN_MODE:-}"
DO_STOP=0
while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE="${2:-dashboard}"; shift 2 ;;
    --stop) DO_STOP=1; shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) shift ;;
  esac
done

CY=$'\033[36m'; BOLD=$'\033[1m'; GRN=$'\033[32m'; YLW=$'\033[33m'; DIM=$'\033[2m'; N=$'\033[0m'

if [ "$DO_STOP" -eq 1 ]; then
  pkill -f "app.webui" >/dev/null 2>&1 || true
  pkill -f "superagent.webui" >/dev/null 2>&1 || true
  pkill -f "vajra.py --server" >/dev/null 2>&1 || true
  pkill -f "http.server 8090" >/dev/null 2>&1 || true
  printf '%sStopped RatanSec Dashboard/SuperAgent (8000), Vajra (8080), and Ratan AI (8090).%s\n' "$GRN" "$N"
  exit 0
fi

# 0) Detect host RAM/CPU profile (auto-enables full suite on 16GB+ Codespaces!).
HOST_MB=4096
if [ -r /proc/meminfo ]; then
  HOST_MB="$(awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo)"
fi
HOST_CPUS="$(nproc 2>/dev/null || echo 2)"
if [ "$HOST_MB" -le 5632 ]; then
  PROFILE="4gb-lite (max 1 concurrent heavy service recommended)"
  [ -z "$MODE" ] && MODE="dashboard"
elif [ "$HOST_MB" -le 12288 ]; then
  PROFILE="8gb-standard"
  [ -z "$MODE" ] && MODE="dashboard"
else
  PROFILE="16gb-pro (SuperAgent + Vajra + Ratan AI + 8GB VM headroom)"
  [ -z "$MODE" ] && MODE="full"
fi

# 1) Create .env safely if missing & enforce strict permissions.
if [ ! -f .env ]; then
  bash setup.sh --no-tools --no-start --no-password >/tmp/ratansec-setup.log 2>&1 || true
fi
if [ -f .env ] && [ "${RATANSEC_KEEP_PASSWORD:-0}" != "1" ]; then
  python3 - "$PWD/.env" <<'CS_ENV_EOF'
import os, sys
from pathlib import Path
ep = Path(sys.argv[1])
updates = {
    "APP_PASSWORD": "",
    "SUPERAGENT_API_TOKEN": "",
    "SUPERAGENT_MOBILE_TOKEN": "",
    "FREE_AI_FALLBACK": "1",
    "SUPERAGENT_FREE_AI": "1",
    "HOST": "127.0.0.1",
    "PORT": "8000",
}
lines = ep.read_text(encoding="utf-8").splitlines()
seen, out = set(), []
for line in lines:
    st = line.strip()
    if st and not st.startswith("#") and "=" in st:
        k = st.split("=", 1)[0].strip()
        if k in updates:
            out.append(f"{k}={updates[k]}")
            seen.add(k)
            continue
    out.append(line)
for k, v in updates.items():
    if k not in seen:
        out.append(f"{k}={v}")
ep.write_text("\n".join(out) + "\n", encoding="utf-8")
os.chmod(ep, 0o600)
CS_ENV_EOF
fi
mkdir -p data/reports
chmod 700 data data/reports 2>/dev/null || true
[ -f .env ] && chmod 600 .env 2>/dev/null || true

# 2) Stop previous instances for requested service(s).
case "$MODE" in
  dashboard|superagent|all|full)
    pkill -f "app.webui" >/dev/null 2>&1 || true
    pkill -f "superagent.webui" >/dev/null 2>&1 || true
    ;;
esac
case "$MODE" in
  vajra|all|full)
    pkill -f "vajra.py --server" >/dev/null 2>&1 || true
    ;;
esac
case "$MODE" in
  ai|full)
    pkill -f "http.server 8090" >/dev/null 2>&1 || true
    ;;
esac
sleep 1

# 3) Start requested service(s) — loopback bindings where unauthenticated.
DASH_LABEL="RatanSec OS Dashboard (port 8000)"
if [ "$MODE" = "superagent" ] || [ "$MODE" = "full" ]; then
  DASH_LABEL="RatanSec Super Agent v2.7 (158 tools, port 8000)"
  nohup bash scripts/superagent.sh --host 127.0.0.1 --port 8000 --no-password >/tmp/ratansec.log 2>&1 &
elif [ "$MODE" = "dashboard" ] || [ "$MODE" = "all" ]; then
  nohup env HOST=127.0.0.1 PORT=8000 APP_PASSWORD="" FREE_AI_FALLBACK=1 bash start.sh >/tmp/ratansec.log 2>&1 &
fi

if [ "$MODE" = "vajra" ] || [ "$MODE" = "all" ] || [ "$MODE" = "full" ]; then
  nohup env VAJRA_TOKEN="" python3 "${REPO_ROOT}/vajra/vajra.py" --server --host 127.0.0.1 --port 8080 >/tmp/vajra.log 2>&1 &
fi

if [ "$MODE" = "ai" ] || [ "$MODE" = "full" ]; then
  nohup python3 -m http.server 8090 --bind 127.0.0.1 --directory "${REPO_ROOT}" >/tmp/ratan-ai.log 2>&1 &
fi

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
printf '  %s║%s  %sRatanSec Codespaces Workstation READY%s                           %s║%s\n' "$CY" "$N" "$BOLD" "$N" "$CY" "$N"
printf '  %s╚══════════════════════════════════════════════════════════════════╝%s\n' "$CY" "$N"
printf '   %sMachine:%s    %s MB RAM / %s CPUs · %s\n' "$GRN" "$N" "$HOST_MB" "$HOST_CPUS" "$PROFILE"
printf '   %sMode:%s       %s (%s)\n' "$GRN" "$N" "$MODE" "$DASH_LABEL"
printf '   %sPorts:%s      8000 (Super Agent) · 8080 (Vajra) · 8090 (Ratan AI) · 6080 (noVNC) — %sprivate%s\n' "$GRN" "$N" "$YLW" "$N"
AUTH_MSG="${PASS:-OFF — Direct Login (Codespace private 127.0.0.1)}"
printf '   %sAuth:%s       %s\n' "$GRN" "$N" "$AUTH_MSG"
printf '   %sAI:%s         %s\n' "$GRN" "$N" "$AI_STATUS"
case "$MODE" in
  dashboard|superagent|all|full) wait_http "http://127.0.0.1:8000" "/tmp/ratansec.log" "Super Agent / Dashboard" || true ;;
esac
case "$MODE" in
  vajra|all|full) wait_http "http://127.0.0.1:8080" "/tmp/vajra.log" "Operation Vajra v2.11" || true ;;
esac
case "$MODE" in
  ai|full) wait_http "http://127.0.0.1:8090/ratan-ai.html" "/tmp/ratan-ai.log" "Ratan AI v2.4" || true ;;
esac
printf '\n   %sCommands:%s  ratan-workstation status | doctor | vm | stop\n' "$BOLD" "$N"
printf '   %sLogs:%s      /tmp/ratansec.log · /tmp/vajra.log · /tmp/ratan-ai.log\n\n' "$DIM" "$N"
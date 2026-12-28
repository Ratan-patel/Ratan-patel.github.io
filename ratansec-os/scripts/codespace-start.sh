#!/usr/bin/env bash
# GitHub Codespaces auto-start for BOTH RatanSec OS v2.7 (8000) & Operation Vajra v2.11.0 (8080).
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
OS_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$OS_DIR/.." && pwd)"
VAJRA_DIR="$REPO_ROOT/vajra"
RATAN_AGENT_DIR="$REPO_ROOT/ratan-agent"

CY=$'\033[36m'; BOLD=$'\033[1m'; GRN=$'\033[32m'; YLW=$'\033[33m'; DIM=$'\033[2m'; N=$'\033[0m'

# 1) Install convenient CLI shims into ~/.local/bin (vajra, ratan-agent, superagent)
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/vajra" <<EOF
#!/usr/bin/env bash
cd "$VAJRA_DIR" || exit 1
exec python3 vajra.py "\$@"
EOF
cat > "$HOME/.local/bin/ratan-agent" <<EOF
#!/usr/bin/env bash
exec python3 "$RATAN_AGENT_DIR/ratan.py" "\$@"
EOF
cat > "$HOME/.local/bin/superagent" <<EOF
#!/usr/bin/env bash
cd "$OS_DIR" || exit 1
exec bash scripts/superagent.sh "\$@"
EOF
chmod +x "$HOME/.local/bin/vajra" "$HOME/.local/bin/ratan-agent" "$HOME/.local/bin/superagent"

if [ -f "$HOME/.bashrc" ] && ! grep -q 'HOME/.local/bin' "$HOME/.bashrc"; then
  printf '\nexport PATH="$HOME/.local/bin:$PATH"\n' >> "$HOME/.bashrc"
fi

# 2) Prepare RatanSec OS .env (random password if missing)
cd "$OS_DIR" || exit 1
if [ ! -f .env ]; then
  bash setup.sh --no-tools --no-start >/tmp/ratansec-setup.log 2>&1 || true
fi
mkdir -p data/reports

# 3) Stop previous instances cleanly if running
pkill -f "app.webui" >/dev/null 2>&1 || true
pkill -f "vajra/server.py" >/dev/null 2>&1 || true
sleep 1

# 4) Start RatanSec OS v2.7 on loopback 127.0.0.1:8000
nohup env HOST=127.0.0.1 PORT=8000 bash "$OS_DIR/start.sh" >/tmp/ratansec.log 2>&1 &

# 5) Start Operation Vajra v2.11.0 Web UI on loopback 127.0.0.1:8080
if [ -f "$VAJRA_DIR/server.py" ]; then
  nohup python3 "$VAJRA_DIR/server.py" --host 127.0.0.1 --port 8080 >/tmp/vajra.log 2>&1 &
fi
sleep 3

PASS="$(grep -E '^APP_PASSWORD=' "$OS_DIR/.env" 2>/dev/null | cut -d= -f2-)"
if grep -qE '^OPENROUTER_API_KEY=.+' "$OS_DIR/.env" 2>/dev/null; then
  AI="${GRN}ON${N}"
else
  AI="Free keyless AI in Vajra; for RatanSec OS add OPENROUTER_API_KEY in ratansec-os/.env"
fi

VAJRA_STATUS="${YLW}starting — check /tmp/vajra.log${N}"
if curl -fsS http://127.0.0.1:8080/healthz >/dev/null 2>&1; then
  VAJRA_STATUS="${GRN}READY (127.0.0.1:8080)${N}"
fi
OS_STATUS="${YLW}starting — check /tmp/ratansec.log${N}"
if curl -fsS http://127.0.0.1:8000/ >/dev/null 2>&1; then
  OS_STATUS="${GRN}READY (127.0.0.1:8000)${N}"
fi

printf '\n'
printf '  %s╔══════════════════════════════════════════════════════════════╗%s\n' "$CY" "$N"
printf '  %s║%s  %sOperation Vajra v2.11.0 + RatanSec OS v2.7 CLOUD LAB%s        %s║%s\n' "$CY" "$N" "$BOLD" "$N" "$CY" "$N"
printf '  %s╚══════════════════════════════════════════════════════════════╝%s\n' "$CY" "$N"
printf '   %sOperation Vajra UI:%s  Port 8080 — %s\n' "$GRN" "$N" "$VAJRA_STATUS"
printf '   %sRatanSec OS UI:%s      Port 8000 — %s\n' "$GRN" "$N" "$OS_STATUS"
printf '   %sRatanSec Password:%s   %s\n' "$GRN" "$N" "${PASS:-(empty — auth off)}"
printf '   %sAI Mode:%s             %s\n' "$GRN" "$N" "$AI"
printf '   %sCLI Shortcuts:%s       vajra --tools | vajra --selftest | ratan-agent --help | superagent\n' "$GRN" "$N"
printf '   %sLogs:%s                /tmp/vajra.log  &  /tmp/ratansec.log\n' "$DIM" "$N"
printf '   %sNote:%s                Authorized testing targets only (/scope add <target>).\n\n' "$DIM" "$N"

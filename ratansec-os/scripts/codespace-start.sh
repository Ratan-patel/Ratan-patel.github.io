#!/usr/bin/env bash
# GitHub Codespaces auto-start for BOTH RatanSec OS v2.7 (8000) & Operation Vajra v2.11.0 (8080).
# Direct login enabled inside private loopback Codespaces (GitHub OAuth already gates forwarded ports).
# Set RATANSEC_KEEP_PASSWORD=1 if you explicitly want APP_PASSWORD / VAJRA_TOKEN kept enabled.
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

# 2) Prepare RatanSec OS .env — direct login (no password) & Free Auto AI on loopback 127.0.0.1
cd "$OS_DIR" || exit 1
if [ ! -f .env ]; then
  bash setup.sh --no-tools --no-start --no-password >/tmp/ratansec-setup.log 2>&1 || true
fi
mkdir -p data/reports

# Ensure existing Codespace .env also switches to passwordless loopback + Free Auto AI
if [ "${RATANSEC_KEEP_PASSWORD:-0}" != "1" ]; then
  python3 - "$OS_DIR/.env" <<'ENV_PATCH_EOF'
import os
import sys
from pathlib import Path

env_path = Path(sys.argv[1])
updates = {
    "APP_PASSWORD": "",
    "SUPERAGENT_API_TOKEN": "",
    "SUPERAGENT_MOBILE_TOKEN": "",
    "FREE_AI_FALLBACK": "1",
    "SUPERAGENT_FREE_AI": "1",
    "HOST": "127.0.0.1",
    "PORT": "8000",
}
lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
seen = set()
out = []
for line in lines:
    stripped = line.strip()
    if stripped and not stripped.startswith("#") and "=" in stripped:
        key = stripped.split("=", 1)[0].strip()
        if key in updates:
            out.append(f"{key}={updates[key]}")
            seen.add(key)
            continue
    out.append(line)
for key, val in updates.items():
    if key not in seen:
        out.append(f"{key}={val}")
env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
os.chmod(env_path, 0o600)
ENV_PATCH_EOF
fi

# 3) Stop previous instances cleanly if running
pkill -f "app.webui" >/dev/null 2>&1 || true
pkill -f "vajra/server.py" >/dev/null 2>&1 || true
sleep 1

# 4) Start RatanSec OS v2.7 on loopback 127.0.0.1:8000 (Direct Login — no password)
if [ "${RATANSEC_KEEP_PASSWORD:-0}" != "1" ]; then
  nohup env HOST=127.0.0.1 PORT=8000 APP_PASSWORD="" FREE_AI_FALLBACK=1 bash "$OS_DIR/start.sh" >/tmp/ratansec.log 2>&1 &
else
  nohup env HOST=127.0.0.1 PORT=8000 bash "$OS_DIR/start.sh" >/tmp/ratansec.log 2>&1 &
fi

# 5) Start Operation Vajra v2.11.0 Web UI on loopback 127.0.0.1:8080 (Direct Login — no token/password)
if [ -f "$VAJRA_DIR/server.py" ]; then
  if [ "${RATANSEC_KEEP_PASSWORD:-0}" != "1" ]; then
    nohup env VAJRA_TOKEN="" python3 "$VAJRA_DIR/server.py" --host 127.0.0.1 --port 8080 >/tmp/vajra.log 2>&1 &
  else
    nohup python3 "$VAJRA_DIR/server.py" --host 127.0.0.1 --port 8080 >/tmp/vajra.log 2>&1 &
  fi
fi
sleep 3

AUTH_LABEL="${GRN}OFF — Direct Login (Codespace private 127.0.0.1)${N}"
if [ "${RATANSEC_KEEP_PASSWORD:-0}" = "1" ]; then
  AUTH_LABEL="${YLW}ON (RATANSEC_KEEP_PASSWORD=1)${N}"
fi

VAJRA_STATUS="${YLW}starting — check /tmp/vajra.log${N}"
if curl -fsS http://127.0.0.1:8080/healthz >/dev/null 2>&1; then
  VAJRA_STATUS="${GRN}READY (127.0.0.1:8080 — no password/token)${N}"
fi
OS_STATUS="${YLW}starting — check /tmp/ratansec.log${N}"
if curl -fsS http://127.0.0.1:8000/ >/dev/null 2>&1; then
  OS_STATUS="${GRN}READY (127.0.0.1:8000 — no password)${N}"
fi

printf '\n'
printf '  %s╔══════════════════════════════════════════════════════════════╗%s\n' "$CY" "$N"
printf '  %s║%s  %sOperation Vajra v2.11.0 + RatanSec OS v2.7 CLOUD LAB%s        %s║%s\n' "$CY" "$N" "$BOLD" "$N" "$CY" "$N"
printf '  %s╚══════════════════════════════════════════════════════════════╝%s\n' "$CY" "$N"
printf '   %sOperation Vajra UI:%s  Port 8080 — %s\n' "$GRN" "$N" "$VAJRA_STATUS"
printf '   %sRatanSec OS UI:%s      Port 8000 — %s\n' "$GRN" "$N" "$OS_STATUS"
printf '   %sAuth Mode:%s           %s\n' "$GRN" "$N" "$AUTH_LABEL"
printf '   %sAI Mode:%s             %sFree Auto AI ON (zero API key needed)%s\n' "$GRN" "$N" "$GRN" "$N"
printf '   %sCLI Shortcuts:%s       vajra --tools | vajra --selftest | ratan-agent --help | superagent\n' "$GRN" "$N"
printf '   %sLogs:%s                /tmp/vajra.log  &  /tmp/ratansec.log\n' "$DIM" "$N"
printf '   %sNote:%s                Authorized testing targets only (/scope add <target>).\n\n' "$DIM" "$N"

#!/usr/bin/env bash
# RatanSec OS entrypoint — optional bootstrap + app start
set -euo pipefail

echo "[ratansec] starting…"

# Nuclei templates (agar missing hain aur user chahta hai)
if [ "${UPDATE_NUCLEI_TEMPLATES:-0}" = "1" ] && command -v nuclei >/dev/null 2>&1; then
  echo "[ratansec] nuclei templates update ho rahe hain…"
  nuclei -update-templates -duc -no-color -silent || echo "[ratansec] nuclei templates update fail — chalne me koi rukavat nahi."
fi

if [ -z "${APP_PASSWORD:-}" ]; then
  echo "[ratansec] ⚠️  APP_PASSWORD set nahi hai — dashboard bina auth ke khulega (public deploy ke liye password zaroor lagao)."
fi
if [ -z "${OPENROUTER_API_KEY:-}" ] && [ -z "${GROQ_API_KEY:-}" ] && [ -z "${GEMINI_API_KEY:-}" ] && [ -z "${DEEPSEEK_API_KEY:-}" ] && [ -z "${OPENAI_API_KEY:-}" ] && [ -z "${HF_TOKEN:-}" ] && [ -z "${POLLINATIONS_API_KEY:-}" ]; then
  if [ "${FREE_AI_FALLBACK:-1}" = "0" ]; then
    echo "[ratansec] ⚠️  Koi AI key set nahi aur FREE_AI_FALLBACK=0 hai — AI chat off rahega."
  else
    echo "[ratansec] ⚡ Free Auto AI active (Pollinations, no key required · ~1 req/45s)."
  fi
fi
if [ -n "${ALLOWED_TARGETS:-}" ]; then
  echo "[ratansec] scope: ${ALLOWED_TARGETS}"
else
  echo "[ratansec] scope: khaali — har action ke liye manual approval lagegi."
fi

exec "$@"

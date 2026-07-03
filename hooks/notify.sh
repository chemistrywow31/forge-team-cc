#!/usr/bin/env bash
# notify.sh — gate/BLOCKED/done 事件通知(夜跑必備);stdin: {event, detail}
set -euo pipefail
IN="$(cat)"; EV="$(echo "$IN" | jq -r '.event // "info"')"; MSG="$(echo "$IN" | jq -r '.detail // ""')"
if [ -n "${FORGE_NTFY_TOPIC:-}" ]; then
  curl -sf -d "[$EV] $MSG" "https://ntfy.sh/$FORGE_NTFY_TOPIC" >/dev/null || true
fi
printf '\a'   # terminal bell fallback

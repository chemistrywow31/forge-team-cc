#!/usr/bin/env bash
# notify.sh — Claude Code Notification hook (optional ntfy.sh push + terminal bell).
# Parses Claude Code Notification JSON ({notification_type, title, message}) with fallback to {event, detail}.
# Fail-safe: never blocks — every exit path returns 0.
set -u
IN="$(cat 2>/dev/null || true)"
EV="info"
MSG=""
if [ -n "$IN" ] && command -v jq >/dev/null 2>&1; then
  EV="$(printf '%s' "$IN" | jq -r '.notification_type // .event // "info"' 2>/dev/null)" || EV="info"
  TITLE="$(printf '%s' "$IN" | jq -r '.title // empty' 2>/dev/null)" || TITLE=""
  BODY="$(printf '%s' "$IN" | jq -r '.message // .detail // empty' 2>/dev/null)" || BODY=""
  if [ -n "$TITLE" ] && [ -n "$BODY" ]; then
    MSG="$TITLE: $BODY"
  else
    MSG="${BODY:-$TITLE}"
  fi
fi
if [ -n "${FORGE_NTFY_TOPIC:-}" ] && command -v curl >/dev/null 2>&1; then
  PAYLOAD="[$EV]"
  [ -n "$MSG" ] && PAYLOAD="[$EV] $MSG"
  BASE_URL="${FORGE_NTFY_URL:-https://ntfy.sh}"
  curl -sf -d "$PAYLOAD" "${BASE_URL%/}/$FORGE_NTFY_TOPIC" >/dev/null 2>&1 || true
fi
printf '\a'   # terminal bell fallback
exit 0

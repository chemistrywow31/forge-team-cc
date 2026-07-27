#!/usr/bin/env bash
# ctx-warn.sh — Claude Code PostToolUse context-budget warner (Mode-A / Claude-only).
#
# TMP-FILE CONTRACT: the statusline writes the REMAINING-context percentage — a bare integer
#   0-100, no "%" sign — to $FORGE_CTX_FILE (default: $TMPDIR/forge-ctx-remaining) on every
#   render. This hook reads that integer on each PostToolUse and injects a warning into the tool
#   output stream when the budget crosses a threshold: WARNING once at ≤35%, CRITICAL once at
#   ≤25%. Each threshold fires at most once per session; the fired-set is tracked in a sibling
#   "<ctx-file>.fired" file (delete it, or the ctx file, to reset).
#
# SHIPS UNBOUND: this script is NOT wired into settings.json. To enable it, add a PostToolUse
#   command binding for "$CLAUDE_PROJECT_DIR"/hooks/ctx-warn.sh AND a statusline that writes
#   $FORGE_CTX_FILE. See README.md. Left unbound it has zero effect.
#
# Deps: bash + coreutils only (reads a plain integer; no jq — hook stdin JSON is deliberately
#   ignored, so it needs no jq guard).
# Fail-safe: a warner must never fail the tool call — every exit path is 0.
set -u
CTX_FILE="${FORGE_CTX_FILE:-${TMPDIR:-/tmp}/forge-ctx-remaining}"
STATE="${CTX_FILE}.fired"
[ -f "$CTX_FILE" ] || exit 0
PCT="$(tr -cd '0-9' < "$CTX_FILE" 2>/dev/null)" || exit 0
[ -z "$PCT" ] && exit 0
fired() { [ -f "$STATE" ] && grep -qx "$1" "$STATE" 2>/dev/null; }
mark() { echo "$1" >> "$STATE" 2>/dev/null || true; }
if [ "$PCT" -le 25 ] && ! fired 25; then
  mark 25
  echo "[FORGE-CTX] CRITICAL: ~${PCT}% context left — checkpoint HANDOFF.json now and /pause; a fresh agent resumes cleanly."
elif [ "$PCT" -le 35 ] && ! fired 35; then
  mark 35
  echo "[FORGE-CTX] WARNING: ~${PCT}% context left — wrap up the current task and flush STATE.md + HANDOFF.json soon."
fi
exit 0

#!/usr/bin/env bash
# test-gate.sh — phase 轉換前跑當前 change 的全部 <verify>;紅 = exit 2
# 無 plan / 無 <verify> = 無事可驗 → exit 0(否則會無條件封鎖每次 Stop)
set -euo pipefail
CHANGE="$(jq -r '.change // empty' .forge/state/HANDOFF.json 2>/dev/null)"; [ -z "$CHANGE" ] && exit 0
VLIST="$(grep -rho '<verify>.*</verify>' ".forge/changes/$CHANGE/plan/" 2>/dev/null \
  | sed -e 's/<verify>//' -e 's|</verify>||' | sort -u || true)"
[ -z "$VLIST" ] && exit 0
while IFS= read -r V; do
  [ -z "$V" ] && continue
  echo "VERIFY: $V" >&2
  bash -c "$V" >/tmp/forge-verify.out 2>&1 || { echo "RED: $V" >&2; tail -15 /tmp/forge-verify.out >&2; exit 2; }
done <<< "$VLIST"

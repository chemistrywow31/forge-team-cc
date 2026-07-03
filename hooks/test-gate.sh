#!/usr/bin/env bash
# test-gate.sh — phase 轉換前跑當前 change 的全部 <verify>;紅 = exit 2
set -euo pipefail
CHANGE="$(jq -r '.change // empty' .forge/state/HANDOFF.json 2>/dev/null)"; [ -z "$CHANGE" ] && exit 0
FAIL=0
grep -rho '<verify>.*</verify>' ".forge/changes/$CHANGE/plan/" 2>/dev/null \
  | sed -e 's/<verify>//' -e 's|</verify>||' | sort -u | while read -r V; do
    echo "VERIFY: $V"
    bash -c "$V" >/tmp/forge-verify.out 2>&1 || { echo "RED: $V"; tail -15 /tmp/forge-verify.out; exit 2; }
  done

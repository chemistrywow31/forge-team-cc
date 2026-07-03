#!/usr/bin/env bash
# stdin: JSON {args:{filePath}} 或 Claude payload;回饋印 stdout
# exit 0 = pass/feedback · exit 2 = block(同檔同錯第 2 次)
set -euo pipefail
IN="$(cat)"
F="$(echo "$IN" | jq -r '.args.filePath // .args.path // .tool_input.file_path // empty')"
[ -z "$F" ] || [ ! -f "$F" ] && exit 0
STRIKES=".forge/state/.quality-strikes"; mkdir -p .forge/state
run() { "$@" 2>&1 | tail -20; return "${PIPESTATUS[0]}"; }
OUT=""; RC=0
case "$F" in
  *.ts|*.tsx|*.js|*.jsx) OUT="$(run npx prettier --write "$F"; run npx eslint --fix "$F")" || RC=$? ;;
  *.go)                  OUT="$(gofmt -w "$F"; run golangci-lint run --fast "$F")" || RC=$? ;;
  *.py)                  OUT="$(run uv run ruff check --fix "$F"; run uv run ruff format "$F")" || RC=$? ;;
  infra/*.yaml|deploy/*.yaml) OUT="$(run kustomize build "$(dirname "$F")" >/dev/null && echo OK)" || RC=$? ;;
  *) exit 0 ;;
esac
[ "$RC" -eq 0 ] && { rm -f "$STRIKES.$(echo "$F" | md5sum | cut -c1-8)" 2>/dev/null || true; exit 0; }
KEY="$STRIKES.$(echo "$F$OUT" | md5sum | cut -c1-8)"
if [ -f "$KEY" ]; then echo "QUALITY BLOCK (2nd identical failure) on $F:"; echo "$OUT"; exit 2
else touch "$KEY"; echo "QUALITY FEEDBACK on $F:"; echo "$OUT"; exit 0; fi

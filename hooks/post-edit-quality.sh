#!/usr/bin/env bash
# stdin: Claude Code hook JSON {tool_input:{file_path}}(舊 {args:{filePath}} 亦容忍)
# exit 0 = pass/JSON additionalContext · exit 2 = 同檔連續同錯第 2 次(stderr 回饋)
# PostToolUse 在編輯後執行,不能撤銷編輯;最終 oracle 決定是否完成。
# Fail-safe:環境問題(缺 jq、壞 JSON、空 stdin、缺 formatter/linter 工具鏈)一律 exit 0;
#           只有真正的品質裁決(工具鏈在、且同檔同錯第 2 次)才 exit 2。
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0
F="$(printf '%s' "$IN" | jq -r '.tool_input.file_path // .tool_input.path // .args.filePath // .args.path // empty' 2>/dev/null)" || exit 0
{ [ -n "$F" ] && [ -f "$F" ]; } || exit 0
ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || echo .)}"
REL="${F#"$ROOT"/}"                      # repo-relative (for prefix patterns like infra/**)
[ "$REL" != "$F" ] || exit 0            # cross-repo file: its own repo's oracles apply
STRIKES="$ROOT/.forge/state/.quality-strikes"
run() { "$@" 2>&1 | tail -20; return "${PIPESTATUS[0]}"; }
hash8() {
  if command -v md5sum >/dev/null 2>&1; then md5sum | cut -c1-8
  elif command -v md5 >/dev/null 2>&1; then md5 | cut -c1-8
  else cksum | tr -s ' \t' '-'
  fi
}
OUT=""; RC=0
# Run every configured command; later success must not hide an earlier failure.
# Fingerprint only failing commands/status/output, not successful formatter noise.
check() {
  local output status
  output="$(run "$@")"; status=$?
  if [ "$status" -ne 0 ]; then
    RC=1
    OUT="${OUT}${OUT:+$'\n'}$* (exit $status):"$'\n'"$output"
  fi
}
case "$REL" in
  *.ts|*.tsx|*.js|*.jsx)
    command -v npx >/dev/null 2>&1 || exit 0
    check npx prettier --write "$F"
    check npx eslint --fix "$F" ;;
  *.go)
    command -v gofmt >/dev/null 2>&1 || exit 0
    if command -v golangci-lint >/dev/null 2>&1; then
      check gofmt -w "$F"
      check golangci-lint run --fast "$F"
    else
      check gofmt -w "$F"
    fi ;;
  *.py)
    command -v uv >/dev/null 2>&1 || exit 0
    check uv run ruff check --fix "$F"
    check uv run ruff format "$F" ;;
  infra/*.yaml|deploy/*.yaml)
    command -v kustomize >/dev/null 2>&1 || exit 0
    check kustomize build "$(dirname "$F")" ;;
  *) exit 0 ;;
esac
KEY="$STRIKES.$(printf '%s' "$F" | hash8)"
[ "$RC" -eq 0 ] && { rm -f "$KEY" 2>/dev/null || true; exit 0; }
FINGERPRINT="$(printf '%s' "$OUT" | hash8)"
if [ -f "$KEY" ] && [ "$(cat "$KEY" 2>/dev/null)" = "$FINGERPRINT" ]; then
  { printf 'QUALITY FEEDBACK (2nd consecutive identical failure) on %s:\n' "$F"; printf '%s\n' "$OUT"; } >&2
  exit 2
else
  mkdir -p "$ROOT/.forge/state" 2>/dev/null || true
  printf '%s\n' "$FINGERPRINT" > "$KEY" 2>/dev/null || true
  jq -n --arg context "QUALITY FEEDBACK on $F:"$'\n'"$OUT" \
    '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $context}}'
  exit 0
fi

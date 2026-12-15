#!/usr/bin/env bash
# block-danger.sh — Claude Code PreToolUse(Bash) safety blocklist.
# stdin: hook JSON {tool_input:{command}} (legacy {args:{command}} / {command} also accepted).
# exit 0 = allow · exit 2 = block (reason on stderr).
# Fail-safe: missing runtime, bad JSON, or empty stdin ALWAYS exits 0; only real policy violations exit 2.
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0

if command -v python3 >/dev/null 2>&1; then
  IFS= read -r -d '' PY_CODE <<'PY' || true
import json, os, re, shlex, sys

try:
    data = json.loads(sys.stdin.read())
except Exception:
    sys.exit(0)

if not isinstance(data, dict):
    sys.exit(0)

cmd = (
    (data.get("tool_input") or {}).get("command")
    if isinstance(data.get("tool_input"), dict) else None
) or (
    (data.get("args") or {}).get("command")
    if isinstance(data.get("args"), dict) else None
) or data.get("command")

if not isinstance(cmd, str) or not cmd.strip():
    sys.exit(0)

norm = re.sub(r"\s+", " ", cmd).strip()

def block(reason: str) -> None:
    sys.stderr.write(f"BLOCKED: {reason} — in: {norm}\n")
    sys.exit(2)

# Strip unquoted heredoc bodies (lines after <<DELIM up to DELIM) so doc text never false-triggers.
def strip_heredocs(src: str) -> str:
    lines = src.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        m = re.search(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?", line)
        # Only skip body when << is not inside quotes on that line (heuristic: even quote count before <<)
        if m:
            prefix = line[: m.start()]
            if prefix.count("'") % 2 == 0 and prefix.count('"') % 2 == 0:
                delim = m.group(1)
                i += 1
                while i < len(lines) and lines[i].strip() != delim:
                    i += 1
        i += 1
    return "\n".join(out)

cleaned = strip_heredocs(cmd)

# Tokenize respecting shell quotes; treat unquoted newlines and shell operators as segment boundaries.
SEPS = {";", "&&", "||", "|", "&", "(", ")", "\n"}
ENV_RE = re.compile(r"(^|/)(\.env)(\.[^/]*)?$")

def tokenize(src: str):
    lex = shlex.shlex(src, posix=True, punctuation_chars=";&|()<>")
    lex.whitespace = " \t\r"
    lex.whitespace_split = False
    lex.commenters = "#"
    return list(lex)

def split_segments(tokens):
    # Returns list of (seg_tokens, followed_by_pipe)
    segs, cur = [], []
    for tok in tokens:
        if tok in SEPS:
            if cur:
                segs.append((cur, tok == "|"))
                cur = []
        else:
            cur.append(tok)
    if cur:
        segs.append((cur, False))
    return segs

def is_env_path(arg: str) -> bool:
    return bool(ENV_RE.search(arg.strip()))

def check_segment(tokens) -> None:
    # Check shell input redirection from .env (e.g. `< .env` or `<dir/.env.local`)
    for idx, tok in enumerate(tokens):
        if tok == "<" and idx + 1 < len(tokens) and is_env_path(tokens[idx + 1]):
            block(".env read")

    # Strip leading env assignments (FOO=bar) and wrappers (sudo, env, command, noglob)
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            i += 1
        elif t in ("sudo", "env", "command", "noglob", "builtin"):
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        else:
            break
    if i >= len(tokens):
        return

    prog = os.path.basename(tokens[i])
    args = tokens[i + 1 :]

    # 1. rm recursive + force (short or long flags, combined or separate)
    if prog == "rm":
        has_r = has_f = False
        for a in args:
            if a == "--":
                break
            if a == "--recursive":
                has_r = True
            elif a == "--force":
                has_f = True
            elif a.startswith("-") and not a.startswith("--"):
                if "r" in a[1:] or "R" in a[1:]:
                    has_r = True
                if "f" in a[1:]:
                    has_f = True
        if has_r and has_f:
            block("recursive force delete")

    # 2. git push / git reset --hard / git rebase
    elif prog == "git":
        j = 0
        # Skip global git flags before subcommand
        GIT_VAL_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix"}
        while j < len(args) and args[j].startswith("-"):
            if args[j] in GIT_VAL_FLAGS:
                j += 2
            else:
                j += 1
        if j < len(args):
            sub = args[j]
            sub_args = args[j + 1 :]
            if sub == "push":
                block("git push is human-only")
            if sub == "rebase":
                block("history rewrite on shared branch")
            if sub == "reset" and "--hard" in sub_args:
                block("history rewrite on shared branch")

    # 3. kubectl / oc delete or prod context
    elif prog in ("kubectl", "oc"):
        j = 0
        while j < len(args):
            a = args[j]
            if a.startswith("--context="):
                ctx = a.split("=", 1)[1]
                if re.search(r"(prod|production)", ctx, re.IGNORECASE):
                    block("prod context")
            elif a == "--context" and j + 1 < len(args):
                if re.search(r"(prod|production)", args[j + 1], re.IGNORECASE):
                    block("prod context")
                j += 1
            j += 1
        # Find subcommand (first non-flag token not consumed by a value flag)
        K_VAL_FLAGS = {"-n", "--namespace", "--context", "--kubeconfig", "-s", "--server", "--cluster", "--user", "-o", "--output"}
        j = 0
        while j < len(args):
            a = args[j]
            if a in K_VAL_FLAGS:
                j += 2
            elif a.startswith("-"):
                j += 1
            else:
                if a == "delete":
                    block("cluster delete")
                break

    # 4. Direct shell file readers targeting .env*
    elif prog in ("cat", "less", "more", "head", "tail", "bat", "nl", "source", ".", "cp", "mv", "base64", "xxd", "strings"):
        j = 0
        VAL_FLAGS = {"-n", "-c", "-t", "-b"}
        while j < len(args):
            a = args[j]
            if a == "--":
                j += 1
                break
            if a in VAL_FLAGS and prog in ("head", "tail"):
                j += 2
                continue
            if a.startswith("-"):
                j += 1
                continue
            if is_env_path(a):
                block(".env read")
            j += 1
        while j < len(args):
            if is_env_path(args[j]):
                block(".env read")
            j += 1

    # 5. Pattern-first tools (grep/egrep/fgrep/rg/sed/awk): check file args only, not pattern arg
    elif prog in ("grep", "egrep", "fgrep", "rg", "sed", "awk"):
        has_explicit_pattern = False
        positionals = []
        j = 0
        PAT_FLAGS = {"-e", "--regexp", "--expression"}
        FILE_FLAGS = {"-f", "--file"}
        OTHER_VAL = {"-m", "--max-count", "-A", "-B", "-C", "--context", "-F", "-v"}
        while j < len(args):
            a = args[j]
            if a == "--":
                positionals.extend(args[j + 1 :])
                break
            if a in PAT_FLAGS:
                has_explicit_pattern = True
                j += 2
            elif a in FILE_FLAGS:
                has_explicit_pattern = True
                if j + 1 < len(args) and is_env_path(args[j + 1]):
                    block(".env read")
                j += 2
            elif a in OTHER_VAL:
                j += 2
            elif a.startswith("-"):
                j += 1
            else:
                positionals.append(a)
                j += 1
        file_args = positionals if has_explicit_pattern else positionals[1:]
        for fa in file_args:
            if is_env_path(fa):
                block(".env read")

def seg_prog(tokens) -> str:
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            i += 1
        elif t in ("sudo", "env", "command", "noglob", "builtin"):
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        else:
            break
    return os.path.basename(tokens[i]) if i < len(tokens) else ""

try:
    toks = tokenize(cleaned)
    segs = split_segments(toks)
    for seg, _ in segs:
        check_segment(seg)
    # 6. curl/wget piped to shell
    for idx in range(len(segs) - 1):
        seg, piped = segs[idx]
        if piped and seg_prog(seg) in ("curl", "wget"):
            # Look forward across pipe chain
            k = idx + 1
            while k < len(segs):
                if seg_prog(segs[k][0]) in ("sh", "bash", "zsh", "dash"):
                    block("curl | sh")
                if not segs[k][1]:
                    break
                k += 1
except ValueError:
    # Unclosed quote fallback: anchored command-boundary checks only
    ANCHOR = r"(?:^|[;&|(\n])\s*(?:sudo\s+)?"
    if re.search(ANCHOR + r"git\s+push(?:\s|$)", cleaned):
        block("git push is human-only")
    if re.search(ANCHOR + r"git\s+(?:reset\s+--hard|rebase)(?:\s|$)", cleaned):
        block("history rewrite on shared branch")
    if re.search(ANCHOR + r"(?:kubectl|oc)\s+delete(?:\s|$)", cleaned):
        block("cluster delete")
    if re.search(ANCHOR + r"rm\s+.*(?:-[a-zA-Z]*r|--recursive).*(?:-[a-zA-Z]*f|--force)|" + ANCHOR + r"rm\s+.*(?:-[a-zA-Z]*f|--force).*(?:-[a-zA-Z]*r|--recursive)", cleaned):
        block("recursive force delete")
    if re.search(ANCHOR + r"(?:curl|wget)\s+[^|]*\|\s*(?:ba|z|da)?sh(?:\s|$)", cleaned):
        block("curl | sh")

sys.exit(0)
PY
  printf '%s' "$IN" | python3 -c "$PY_CODE"
  exit $?
fi

# Minimal fail-safe fallback when python3 is unavailable (requires jq)
command -v jq >/dev/null 2>&1 || exit 0
CMD="$(printf '%s' "$IN" | jq -r '.tool_input.command // .args.command // .command // empty' 2>/dev/null)" || exit 0
[ -n "$CMD" ] || exit 0
NORM="$(printf '%s' "$CMD" | tr -s '[:space:]' ' ')"
block() { echo "BLOCKED: $1 — in: $NORM" >&2; exit 2; }
ANCHOR='(^|[;&|(] *)(sudo +)?'
echo "$NORM" | grep -Eq "${ANCHOR}git +push([[:space:]]|\$)" && block "git push is human-only"
echo "$NORM" | grep -Eq "${ANCHOR}git +(reset +--hard|rebase)([[:space:]]|\$)" && block "history rewrite on shared branch"
echo "$NORM" | grep -Eq "${ANCHOR}(kubectl|oc) +delete([[:space:]]|\$)" && block "cluster delete"
echo "$NORM" | grep -Eq "${ANCHOR}(kubectl|oc) +.*--context[= ][^ ]*(prod|production)" && block "prod context"
echo "$NORM" | grep -Eq "${ANCHOR}rm +(.*(-[a-zA-Z]*r|--recursive).*(-[a-zA-Z]*f|--force)|.*(-[a-zA-Z]*f|--force).*(-[a-zA-Z]*r|--recursive))" && block "recursive force delete"
echo "$NORM" | grep -Eq "${ANCHOR}(cat|less|head|tail) +[^|;]*(\.|/)?\.env(\.|\$|[[:space:]])" && block ".env read"
echo "$NORM" | grep -Eq "${ANCHOR}(curl|wget) +[^|]*\| *(ba|z|da)?sh([[:space:]]|\$)" && block "curl | sh"
exit 0

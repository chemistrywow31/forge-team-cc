---
name: stack-golang
description: Go conventions — errors, interfaces, table-driven tests, golangci-lint. Use for any Go task.
---
# Go

## Conventions (stdlib-idiomatic; repo wins on conflict)
- Errors: wrap with `fmt.Errorf("doing x: %w", err)`; sentinel errors as
  package vars; `errors.Is/As` at boundaries; never discard with `_`
  silently (comment why if ever).
- Interfaces: defined at the CONSUMER, small (1-3 methods); accept
  interfaces, return structs.
- Context: first param, always propagated; no context in structs.
- Concurrency: channels own lifecycle with the goroutine that writes;
  every goroutine has an exit path; `-race` in verify for concurrent code.
- Layout: match repo (cmd/ internal/ pkg/); no new top-level dirs
  without design.md note.

## Testing
- Table-driven: `tests := []struct{name string; ...}{...}` +
  `t.Run(tt.name, ...)`; subtests for cases, not copy-paste funcs.
- `t.Helper()` in helpers; golden files for big outputs (update flag);
  httptest for handlers; no sleeps — synchronize or fake clocks.
- Verify: `go test ./... -run {Test} -race -count=1` ·
  `golangci-lint run {dirs}` · `go vet ./...` · `go build ./...`.

## Local-model guardrails
- Run `goimports` mentally: unused imports/vars are compile ERRORS in Go
  — remove them, the compiler will not forgive.
- Nil maps write-panic; nil slices append fine. Copy loop vars pre-1.22
  repos (check go.mod version FIRST).
references/: error-patterns.md, concurrency-checklist.md

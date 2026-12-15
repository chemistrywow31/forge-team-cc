---
name: stack-golang
description: Go conventions — errors, interfaces, table-driven tests, fast targeted verify. Use for any Go task.
---
# Go

## Conventions (stdlib-idiomatic; repo wins on conflict)
- Errors: wrap with `fmt.Errorf("doing x: %w", err)`; sentinel errors as package vars;
  `errors.Is`/`errors.As` at boundaries; never discard errors with `_` silently.
- Interfaces: define at the consumer, keep small (1–3 methods); accept interfaces, return
  structs.
- Context: first param, always propagated; never store `context.Context` in structs.
- Concurrency: goroutine owners control channel lifecycle; every goroutine has an exit
  path; use `-race` when verifying concurrent code.
- Layout: match repo (`cmd/`, `internal/`, `pkg/`); avoid new top-level dirs unprompted.

## Testing & Verify
- Table-driven tests (`t.Run`) for main flows and primary failure paths; `t.Helper()` in
  helpers; `httptest` for handlers; avoid sleeps (synchronize or inject fake clocks).
- Fast targeted verify: `go test ./{pkg} -run {Test} -count=1` (add `-race` for concurrent
  code) · `go vet ./{pkg}` · `golangci-lint run ./{pkg}` (if configured in repo).

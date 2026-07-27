---
name: forge-test-cases
description: Test-case registry management — requirement↔case↔file mapping, status lifecycle, coverage-by-requirement. Use when creating or updating test-cases.md.
---
# Test-case registry (test-cases.md)

## Ownership
standard lane: the implementer creates/updates rows as part of each task.
large lane: test-engineer owns the registry (its only writer).

## Template
# Test Cases: {change-name}
## GAPS
{R-ids with zero cases — empty section is a verified claim, not a default}
## Registry
| TC | Req | Scenario | Test (file::name) | Status |
|----|-----|----------|--------------------|--------|
| TC-1 | R1 | rate-limit returns 429 | api/rate_test.go::TestLimit429 | GREEN |
| TC-2 | R1 | Retry-After header set | api/rate_test.go::TestRetryAfter | RED |
| TC-3 | R2 | reset after window | api/rate_test.go::TestWindowReset | SKIP: needs fake clock — expires at UAT |

## Status lifecycle
RED (written, fails for the right reason — record failure tail)
-> GREEN (passing in this session — never marked from memory)
-> SKIP requires a one-line reason + expiry (UAT at latest).

## Rules
- Every R-id gets ≥1 case BEFORE its implementation starts
  (standard/large).
- Case asserts the scenario's observable behavior; implementation
  internals (private functions, exact SQL) are not scenarios.
- Coverage report = requirements covered n/m + GAPS list. Line % is not
  coverage and is never reported.
- Registry rows change only with a test run in the same session; the
  registry is evidence, not intention.

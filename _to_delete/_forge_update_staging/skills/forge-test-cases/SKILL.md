---
name: forge-test-cases
description: Test-case registry — requirement↔case↔file mapping, status lifecycle, coverage-by-requirement. Use when creating or updating test-cases.md.
---
# Test-case registry (test-cases.md)

The implementer owns the registry: create/update rows as part of each task.

## Template
# Test Cases: {change-name}
## GAPS
{R-ids with zero cases — an empty section is a verified claim, not a default}
## Registry
| TC | Req | Scenario | Test (file::name) | Status |
|----|-----|----------|--------------------|--------|
| TC-1 | R1 | rate-limit returns 429 | api/rate_test.go::TestLimit429 | GREEN |
| TC-3 | R2 | reset after window | api/rate_test.go::TestWindowReset | SKIP: needs fake clock — expires at report |

## Lifecycle
RED (written, fails for the right reason — record the failure tail)
→ GREEN (passing in THIS session — never marked from memory)
→ SKIP needs a one-line reason + expiry (the post-run report at latest).

## Rules
- Every R-id gets ≥1 case BEFORE its implementation starts.
- Cases assert the scenario's observable behavior; internals (private functions,
  exact SQL) are not scenarios.
- Coverage report = requirements covered n/m + GAPS. Line % is never reported.
- Rows change only with a test run in the same session; the registry is evidence.

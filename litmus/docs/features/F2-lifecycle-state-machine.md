# F2 — StandardVersion Lifecycle State Machine

**Requirements:** R2  
**Related:** R1, R4, R5, R7, R17  
**CLI verbs:** `litmus std new` · `litmus std submit` · `litmus std publish`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md)

---

## Capability Summary

A `StandardVersion` advances through a strict state graph defined in §4.1. No transition may
be skipped. Every guard condition is computed by the system from measured metrics; no actor
may assert a bypass flag (R2).

## State Graph (§4.1)

```
draft ──► in_review ──► approved_direction ──► calibrating ──► baselined ──► published
            │                                       │                           │    │
            ▼                                       ▼                           ▼    ▼
           draft                           approved_direction             superseded retired
```

Return edges:

- `in_review → draft` (Owner rejects; human actor required)
- `calibrating → approved_direction` (κ insufficient; loop back)

### Terminal states

`superseded` and `retired` have no outgoing edges.

## Guards (System-Computed — Not Human-Asserted)

| Transition                          | Guard condition                               |
|-------------------------------------|-----------------------------------------------|
| `draft → in_review`                 | None                                          |
| `in_review → approved_direction`    | Human Owner actor required (R7)               |
| `in_review → draft`                 | Human Owner actor required (R7)               |
| `approved_direction → calibrating`  | None                                          |
| `calibrating → baselined`           | κ ≥ 0.8 (computed from closed batch, R8)      |
| `baselined → published`             | Completed impact replay report exists (R17)   |
| `published → superseded`            | None                                          |
| `published → retired`               | None                                          |

Guards are implemented in `src/litmus/statemachine/standard_version_sm.py`. The `GuardInputs`
dataclass carries measured values (kappa, judge_precision, judge_recall, sample_n,
replay_report_id); the state machine raises `GuardFailed` when a threshold is not met and
`IllegalTransition` when the requested edge is absent from the table.

## Skip-Impossible Enforcement

A request to jump directly from `approved_direction` to `published` raises
`IllegalTransition` — the intervening `calibrating` and `baselined` states are mandatory.
No out-of-band endpoint or admin override exists.

## Actor Constraint (R7)

Transitions `in_review → approved_direction` and `in_review → draft` require an `Actor`
with `kind=human` and `role=owner`. An AI or service-account actor raises `IllegalActor`
even if it holds an Owner role label. The actor value is system-supplied from the API/CLI
auth layer; there is no caller-supplied bypass field.

## Dual-Sign Override for General-Dimension Regressions (R4)

When a ChangeSet enters `degraded` state (general dimensions only — not `non_negotiable`),
the override path requires dual-sign: the second signer must commit an independent reason
before the first signer's reason is revealed (commit-then-reveal). Both reasons plus the
override are appended to the audit chain and added to the sampling-audit list.
`non_negotiable` regressions are terminal with no override path (R3).

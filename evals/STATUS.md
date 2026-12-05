# Status: evals

- Last updated: 2026-12-05
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04, amended 2026-12-04 |
| Spec | Approved 2026-12-04, amended 2026-12-04 |
| Design document | Draft, not approved |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

`docs/design.md` is drafted, with ADR-0001 to ADR-0004, and waits for the
owner's approval. No code and no test exists.

## Next

Once the design is approved: tests, then code, starting with the first
slice of the design, tasks T-01 to T-14, T-18 and T-24. Of these T-02
needs a project description without a deploy target, T-24 needs amendment
S-14, and every task that touches a contract needs the activation rule.

## Blocked on

- The owner: approval of the design.
- `platform`: P-010 (the gate changes and the results branch), P-006 (a) (a
  description without a deploy target), P-011 (a judge on the allowed
  list), and its side of SQ-019.
- The coordinating session: P-013, a rule that lets the five Proposed
  contracts be built against, without which no task that touches a
  contract can start; and P-012.
- The owner: five amendments to approved text the design asks for, S-12
  to S-16 (OQ-048), decided before the design.

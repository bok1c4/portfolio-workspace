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

Once the design is approved: tests, then code, starting with tasks T-01 and
T-03 to T-12 of the design, which need nothing from another project except
Active contracts.

## Blocked on

- The owner: approval of the design; how cases are labelled (OQ-044).
- `platform`: P-010 (the gate changes and the results branch), P-006 (a) (a
  description without a deploy target), P-011 (a judge on the allowed
  list), and its side of SQ-019.
- The register: C-005, C-010, C-002 and C-009 are Proposed, and nothing is
  built against a Proposed contract.
- The coordinating session: proposal P-012.

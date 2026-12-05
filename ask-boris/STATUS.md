# Status: ask-boris

- Last updated: 2026-12-05
- Phase: Spec

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-04; amended the same day, S-1 to S-17 |
| Design document | Not started (the owner starts it as a separate step) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

SPEC.md is approved, with amendments S-1 to S-17: 45 requirements, the eval
plan with its thresholds and the allowance arithmetic, and the traceability
table. Contract C-006 is written at `contracts/c-006-question-answering.md`,
version 0.2.

The owner started the spec on 2026-12-04, relayed by the coordinating
session, and approved it in chat the same day. An independent review
followed; its findings became amendments S-1 to S-16, which the owner
approved in chat on 2026-12-04 (`docs/spec-amendments.md`). Nothing is in
progress.

The eval set is planned in two stages. No eval set exists yet. Production
is not deployed before stage B, when judged checks run (R-039); moving to
stage B is a spec change the owner approves (S-17).

## Next

- The owner approves the `evals` spec, whose draft contracts C-005 and
  C-010 the eval plan is written to (OQ-031).
- `platform` answers proposal P-008: the database, the visitor's address
  header, the memory budget, the path of the operating numbers and the
  index update.
- The design is a separate step, started by the owner.

## Blocked on

Nothing blocks the design being written. For the build:

- The database `platform` is to provide (OQ-019); its contract, C-011, is
  registered and has no schema yet.
- The visitor's address, platform task T-03 (OQ-020).
- C-006 is registered at its file and still Proposed (D-067); it needs
  `site`'s spec to agree (site OQ-016) and the addresses (OQ-032).
  C-005 (the eval run) and C-010 (the published result) need `evals`
  (OQ-031). C-001, C-002 and C-009 are still Proposed as well.
- C-009's rule C009-29 still says "synthetic only"; D-049 is amended to
  allow published material in development and eval runs (OQ-028), and the
  rule is `platform`'s to change.
- The source material the owner supplies: the profile and the list of other
  repositories (OQ-017).
- Going live waits on a verified judge: the owner's labelled answers, and a
  judge model allowed by `platform` and verified by `evals` (OQ-035).
- Nothing is measured; every starting value is to be set again after the
  first runs (OQ-033).

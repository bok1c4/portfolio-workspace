# Status: ask-boris

- Last updated: 2026-12-04
- Phase: Brief

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Not started (the owner starts it as a separate step) |
| Design document | Not started (blocked on approved spec) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

BRIEF.md, rewritten from the shared decisions and the owner's answers of
2026-12-04 (OQ-003, OQ-010 to OQ-016), was approved by the owner in chat on
2026-12-04. Proposals P-001 to P-005 are applied in
../shared/ (pull request 45). Nothing is in progress.

## Next

- The spec is a separate step, started by the owner.

## Blocked on

Nothing blocks the spec being written. For the design and the build:

- The database `platform` is to provide (OQ-019); its contract, C-011, is
  registered and has no schema yet.
- The visitor's address, platform task T-03 (OQ-020).
- C-006, which needs `site` (OQ-018) and is written with this project's
  spec, and C-005 (the eval run) and C-010 (the published result), which
  need `evals` (OQ-021). C-001, C-002 and C-009 are still Proposed as well.
- C-009's rule C009-29 still says "synthetic only"; D-049 is amended to
  allow published material in development and eval runs (OQ-028), and the
  rule is `platform`'s to change.
- The source material the owner supplies: the profile and the list of other
  repositories (OQ-017).

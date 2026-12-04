# Status: ask-boris

- Last updated: 2026-12-04
- Phase: Spec

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-04 |
| Design document | Not started (the owner starts it as a separate step) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

SPEC.md is written: 36 requirements, the eval plan with its thresholds and
the allowance arithmetic, and the traceability table. Contract C-006 is
written at `contracts/c-006-question-answering.md`, version 0.1. The owner
started the spec on 2026-12-04, relayed by the coordinating session, and
approved it in chat the same day.

An independent review of the approved spec followed. Sixteen amendments are
proposed in `docs/spec-amendments.md` and wait for the owner; SPEC.md is
unchanged until then.

## Next

- The owner approves the proposed amendments S-1 to S-16, or asks for
  changes. Pull request 54 stays unmerged until then.
- The owner approves the `evals` spec, whose draft contracts C-005 and
  C-010 the eval plan is written to (OQ-031).
- The coordinating session looks at proposals P-006 to P-008.
- The design is a separate step, started by the owner.

## Blocked on

Nothing blocks the design being written. For the build:

- The database `platform` is to provide (OQ-019); its contract, C-011, is
  registered and has no schema yet.
- The visitor's address, platform task T-03 (OQ-020).
- C-006 needs `site`'s agreement (site OQ-016) and the addresses (OQ-032).
  C-005 (the eval run) and C-010 (the published result) need `evals`
  (OQ-031). C-001, C-002 and C-009 are still Proposed as well.
- C-009's rule C009-29 still says "synthetic only"; D-049 is amended to
  allow published material in development and eval runs (OQ-028), and the
  rule is `platform`'s to change.
- The source material the owner supplies: the profile and the list of other
  repositories (OQ-017).
- Nothing is measured; every starting value is to be set again after the
  first runs (OQ-033).

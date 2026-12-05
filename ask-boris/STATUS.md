# Status: ask-boris

- Last updated: 2026-12-05
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-04; amended the same day, S-1 to S-17 |
| Design document | Draft, not approved |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

`docs/design.md` is written as a draft and waits for the owner's approval,
with four decision records in `docs/adr/`, all Proposed. It was revised
three times on 2026-12-05 after three rounds of independent review. Seven changes
to approved text that the design needs are proposed as S-18 to S-24 in
`docs/spec-amendments.md`. The owner decides on those first; the design
has no fallback for a refused one. The owner started
the design on 2026-12-05, relayed by the coordinating session. No code and
no test exists.

SPEC.md is approved, with amendments S-1 to S-17: 45 requirements. Contract
C-006 is at version 0.2 and registered, still Proposed (D-067).

The eval set is planned in two stages. No eval set exists yet. Production
is not deployed before stage B, when judged checks run (R-039); moving to
stage B is a spec change the owner approves (S-17).

## Next

- The owner decides on amendments S-18 to S-24, then on the design and
  its four decision records, and answers OQ-038 (who moves the pin of this
  repository's documents).
- The coordinating session looks at proposal P-011 (which contracts can be
  made Active).
- `platform` answers proposals P-008 and P-010.
- After approval: tests and eval cases, then code, starting with the tasks
  that use no contract (T-02, T-04, T-09 and the in-memory half of T-05).

## Blocked on

Nothing blocks the design's approval. For the build:

- The database `platform` is to provide (OQ-019); its contract, C-011, is
  registered and has no schema yet.
- The visitor's address is read on Railway since 2026-12-04; not seen for
  IPv6 (OQ-020).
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

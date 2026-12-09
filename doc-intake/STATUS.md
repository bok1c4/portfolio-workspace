# Status: doc-intake

- Last updated: 2026-12-09
- Phase: Spec

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-08 |
| Spec | Draft, not approved |
| Design document | Not started (blocked on approved spec) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

SPEC.md is a draft for the owner: 63 requirements in the form of
../shared/CONVENTIONS.md, written from the approved brief and from
`odoo-copilot`'s contract files for C-007 and C-008 at version 0.3. It
replaces a first draft of twelve requirements written the same day.

The five choices it made that no decision settled were confirmed by the
owner in chat on 2026-12-09 ("Yes, all five"): nothing of a visitor's
corrections is kept on this project's servers and a review item lives 24
hours (OQ-023), 12 eval cases at 5 of 9 and 2 of 3 (OQ-022), one read is
one question (OQ-018), 192 MB of memory (OQ-024) and 120 seconds for a
read. That is not the approval of the spec.

Since the brief was approved, three things it left open were settled, and
the brief is not edited for them: one approval step (OQ-017, the owner's
"One step", 2026-12-09); P-001 to P-003 applied on 2026-12-08 (D-049, SQ-016,
D-075); and C-007 and C-008 now have files, both Proposed.

## Next

The coordinating session's check of its review points, then the owner's
approval of the spec. With that approval C-007 becomes
Active (D-069).

## Blocked on

- For the eval set to run: an addition to C-005 and C-010 for extracted
  fields, to agree with `evals` (OQ-021, P-004).
- For step 1, and for every read: `platform`'s confirmation that a page of
  an invoice passes through its library as an image (C-009, C009-6;
  OQ-011). One small image was seen answered on 2026-12-04. If it cannot,
  scans cannot be read and the brief changes.
- For the seed file: the form of an invented VAT number, with
  `odoo-copilot` (OQ-026).
- For step 2: the link from the site, in the site's slice for demos
  (D-075).
- For step 3: C-008 Active, and the Odoo demo with this project's database
  on the stage 2 cluster.
- For the build: D-022.

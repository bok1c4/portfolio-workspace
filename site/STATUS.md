# Status: site

- Last updated: 2026-12-06
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-06 |
| Design document | Draft, awaiting the owner's approval |
| Code | An existing site is live at bok1c4.com from its own repository (D-037). No code of this project yet (blocked on approved design document) |
| Eval set and published result | None. The site has no AI feature; it publishes its own uptime and page scores instead (D-065) |
| Live deployment | The existing site is live. Nothing of this project is deployed |

## Now

docs/design.md is drafted, with ADR-0001 to ADR-0005, and waits for the
owner's approval. The owner started the design on 2026-12-06, relayed by
the coordinating session. The owner's answers of that day for the design
are OQ-036 to OQ-038 in OPEN_QUESTIONS.md.

SPEC.md (R-001 to R-069) was approved by the owner on 2026-12-06. C-006
and C-010 are Active.

## Next

After the design is approved: the build, in the site's own repository,
when the owner says the site may enter build (D-022; OQ-035). Slice 1
needs nothing from another project.

## Blocked on

- The owner's approval of docs/design.md.
- Proposal P-013 in OPEN_QUESTIONS.md, for the coordinating session.
- The six open points on C-006, with `ask-boris` (SPEC.md, "Interfaces").
- C-014 has no file yet; it waits on what `ask-boris` needs (OQ-033).
- For building slice 2: the results root (OQ-017, SQ-019).
- For building slice 3: `ask-boris` live, and the contract points of P-007.
- For R-027: how the uptime figure reaches the site (OQ-032).
- The owner's word on when the site may enter build, given the limit of
  two projects in build at once (D-022; OQ-035).

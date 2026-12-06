# Status: site

- Last updated: 2026-12-06
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-06 |
| Design document | Approved 2026-12-06 |
| Code | An existing site is live at bok1c4.com from its own repository (D-037). No code of this project yet (waits for the owner's word to enter build, D-022) |
| Eval set and published result | None. The site has no AI feature; it publishes its own uptime and page scores instead (D-065) |
| Live deployment | The existing site is live. Nothing of this project is deployed |

## Now

docs/design.md and ADR-0001 to ADR-0005 were approved by the owner in chat
on 2026-12-06. Brief, spec and design are all approved. C-006 and C-010
are Active.

No code is written. The build happens in the site's own repository and
starts only on the owner's word (D-022; OQ-035).

## Next

The build, slice 1 first (tasks T-01 to T-16 of docs/design.md), which
needs nothing from another project. Before T-04 the owner's one-time steps
for the deploy key and the settings (OQ-018), and the owner's choice on
how previews get a key (OQ-041).

## Blocked on

- For the `preview` job of T-04: OQ-041. No key is stored in a `preview`
  environment before it is answered.
- Proposal P-013 in OPEN_QUESTIONS.md, for the coordinating session.
- The six open points on C-006, with `ask-boris` (SPEC.md, "Interfaces").
- C-014 has no file yet; it waits on what `ask-boris` needs (OQ-033).
- For building slice 2: the results root (OQ-017, SQ-019).
- For building slice 3: `ask-boris` live, and the contract points of P-007.
- For R-027: how the uptime figure reaches the site (OQ-032).
- The owner's word on when the site may enter build, given the limit of
  two projects in build at once (D-022; OQ-035).

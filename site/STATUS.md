# Status: site

- Last updated: 2026-12-06
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-06 |
| Design document | Approved 2026-12-06 |
| Code | An existing site is live at bok1c4.com from its own repository (D-037). Slice 1 in build in `bok1c4/prtf` since 2026-12-06; nothing merged yet |
| Eval set and published result | None. The site has no AI feature; it publishes its own uptime and page scores instead (D-065) |
| Live deployment | The existing site is live. Nothing of this project is deployed |

## Now

The owner started the build of slice 1 in chat on 2026-12-06 ("start the site
build, slice 1"). Work happens in `bok1c4/prtf`, one pull request per task
of docs/design.md, tests first. Brief, spec and design are approved;
ADR-0006 supersedes ADR-0004. C-006 (read at version 0.6) and C-010 are
Active.

With `evals` and `ask-boris` also in build, three projects besides
`platform` are in the build phase, one more than D-022 allows; the owner
chose this (OQ-035, P-014).

## Next

Slice 1, tasks T-01 to T-16. T-04 needs the owner's one-time steps for the
deploy key and the settings first (OQ-018), the required approval on the
`preview` environment before any key is stored (ADR-0006). T-13 needs the
owner's wording for the home page's new block (OQ-028).

## Blocked on

- Proposals P-013 and P-014 in OPEN_QUESTIONS.md, for the coordinating
  session.
- Waiting times on C-006, with `ask-boris` (SPEC.md, "Interfaces").
- C-014 has no file yet; it waits on what `ask-boris` needs (OQ-033).
- For building slice 2: the results root (OQ-017, SQ-019).
- For building slice 3: `ask-boris` live, and the contract points of P-007.
- For R-027: how the uptime figure reaches the site (OQ-032).

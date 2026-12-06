# Status: site

- Last updated: 2026-12-06
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-06 |
| Design document | Approved 2026-12-06 |
| Code | An existing site is live at bok1c4.com from its own repository (D-037). Slice 1 in build in `bok1c4/prtf`: tasks T-01 to T-03, T-05 (in part), T-07 to T-15 written as pull requests 24 to 35 there, stacked in that order, none merged. T-04, T-16 and the timer of T-05 wait on the owner's one-time steps; T-17 is blocked (OQ-032) |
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

- The owner reviews and merges `bok1c4/prtf` pull requests 24 to 35, in
  order; each has its own CI run. Until T-04, Vercel still builds the
  site from Git, so each merge goes live as before.
- T-04: the workflow that tests, measures and deploys, with the timer of
  T-05. Needs the owner first (OQ-018, ADR-0006).
- T-16: page scores, measured by that workflow.

## Blocked on

- Proposals P-013 and P-014 in OPEN_QUESTIONS.md, for the coordinating
  session.
- Waiting times on C-006, with `ask-boris` (SPEC.md, "Interfaces").
- C-014 has no file yet; it waits on what `ask-boris` needs (OQ-033).
- For building slice 2: the results root (OQ-017, SQ-019).
- For building slice 3: `ask-boris` live, and the contract points of P-007.
- For R-027: how the uptime figure reaches the site (OQ-032).

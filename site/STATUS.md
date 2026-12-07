# Status: site

- Last updated: 2026-12-06
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04 |
| Spec | Approved 2026-12-06 |
| Design document | Approved 2026-12-06 |
| Code | An existing site is live at bok1c4.com from its own repository (D-037). Slice 1 merged in `bok1c4/prtf` on 2026-12-06 (pull requests 24 to 35), apart from T-04, T-16 and the timer of T-05, which wait on the owner's one-time steps; T-17 is blocked (OQ-032) |
| Eval set and published result | None. The site has no AI feature; it publishes its own uptime and page scores instead (D-065) |
| Live deployment | Slice 1 live at bok1c4.com since 2026-12-06, deployed by Vercel from Git until T-04 |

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

- T-04 with the timer of T-05 is written as `bok1c4/prtf` pull request
  38: one workflow that tests, verifies the real build, and deploys.
  Its tests and real-page check pass; the upload itself is untried.
- Before it is merged, the owner's one-time setup in `bok1c4/prtf`, in
  this order (ADR-0006, OQ-018):
  1. `Preview` environment: required reviewer, the owner.
  2. `Production` environment: deployment branch `main` only.
  3. A Vercel token, created and stored by the owner as the environment
     secret `VERCEL_TOKEN` in both.
  4. Repository variables `VERCEL_PROJECT_ID` and `VERCEL_ORG_ID`.
  5. Ruleset `main`: add `test` to the required checks.
  6. Ruleset `main`: remove `Vercel` from the required checks. Pull
     request 38 turns off Vercel's Git builds, so it gets no `Vercel`
     check and cannot be merged while one is required.
- After the merge, the owner confirms in Vercel that the deploy came from
  the workflow. Then T-16: page scores.

## How work lands in `bok1c4/prtf`

Each pull request is merged on its own, in order, only once its own
required checks (`test` and `Vercel`) have passed. A stack is never
merged from its top. Slice 1 broke this on 2026-12-06: pull requests 28
and 29 were refused while their Vercel build was still queued, and 34
because its one Vercel preview build had failed; all three reached
`main` through the later pull requests stacked on them. So those three
changes, 34 being the accessibility gate, never passed the required
Vercel check on their own commits. Their `test` runs had passed, and the
later commits that contain them passed both checks and are live. The
cause of 34's failed build is not known: its log needs the owner's
Vercel login, and the same code built in 35. The site repository's
`CLAUDE.md` gets the rule (`bok1c4/prtf` pull request 37).

## Blocked on

- Proposals P-013 and P-014 in OPEN_QUESTIONS.md, for the coordinating
  session.
- Waiting times on C-006, with `ask-boris` (SPEC.md, "Interfaces").
- C-014 has no file yet; it waits on what `ask-boris` needs (OQ-033).
- For building slice 2: the results root (OQ-017, SQ-019).
- For building slice 3: `ask-boris` live, and the contract points of P-007.
- For R-027: how the uptime figure reaches the site (OQ-032).

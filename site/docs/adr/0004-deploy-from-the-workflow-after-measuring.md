# ADR-0004: The workflow builds, measures and uploads; the hosting builds nothing

- Status: Superseded by ADR-0006
- Date: 2026-12-06
- Related: R-024, R-025, R-026, R-066, D-033, D-065, OQ-018, OQ-023, OQ-038

## Context

A failed or missing test run must block the deploy (R-024), an
accessibility fault must block it (R-025), page scores must be published
with each deploy (R-026), and no key may sit where the repository's code
runs (R-066). D-033 already says Vercel is deployed from the workflow with
deploys from Git turned off. Today the hosting builds the site itself
whenever `main` changes.

## Decision

The site's repository has one workflow. Jobs without any key run the
tests, build the site against the real workspace, check accessibility on
real pages and measure page scores on that build. A last job, which runs
none of the repository's code and takes the deploy key from a protected
environment limited to `main`, appends the measurement to a branch
`site-metrics` and uploads the built files. A measurement that fails is
recorded as "not measured"; the site is built once more with the new
measurement in its table before it is handed over. Pull requests from
branches of the repository get a preview the same way, after their tests
pass (owner, OQ-038).

## Alternatives considered

- **Let the hosting build from Git and wait for a check.** D-033 decided
  against it, and the hosting would need to fetch the workspace itself,
  outside the tested path.
- **Measure the live site after the deploy.** The scores of a deploy would
  appear only with the next build, which may be days later; R-026 asks for
  each deploy's scores on the page.
- **Keep the score history in the workspace.** A key of the workspace in
  the site's repository (D-071 rules it out).
- **Keep it on `main` of the site's repository.** Every deploy would add a
  commit to a protected branch and start the workflow again.

## Consequences

- What goes live is exactly what was tested and measured, apart from one
  table.
- The scores are measured on the workflow's machine, not from a visitor's
  network. The page says so.
- Two builds a run, three with the fixture build of the tests. CI minutes
  are free for a public repository.
- The owner creates one deploy key and stores it in two environments; no
  session sees it. The `deploy` job's own token must be allowed to write
  the `site-metrics` branch.
- Whether files uploaded this way keep today's addresses and the
  hosting's page-view counts is unconfirmed (design, "Risks"); task T-04
  tries it on a preview first.

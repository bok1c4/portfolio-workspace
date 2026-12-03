# ADR-0005: CI keys live in two GitHub environments, and main is protected

- Status: Proposed
- Date: 2026-12-03
- Related: R-004, R-005, R-006, R-039, R-040, R-041, D-021, OQ-032

## Context

Every provider has two sets of keys, development and production, and no
key is ever committed. A change that fails its tests, its evals or the key
scan must not reach production (R-004, R-005, R-040).

On GitHub's free plan a private repository gets neither deployment
environments with their own secrets nor GitHub's secret scanning, and
required checks on `main` could not be confirmed either (GitHub's
documentation, read 2026-12-03). A public repository gets all three for
free. The workspace repository is private (D-021). Asked on 2026-12-03, the
owner decided to make it public (OQ-032).

## Decision

CI keys are secrets of two GitHub environments, `development` and
`production`, with only jobs on `main` allowed to use `production`. `main`
is protected: the key scan and each project's checks, tests and evals are
required before a merge.

## Alternatives considered

- **Stay private, with secrets named by prefix.** This was the first draft
  of this ADR. Separation would rest on naming alone, any workflow could
  read a production secret, and nothing could stop a merge that failed its
  checks. The owner chose otherwise.
- **Pay for GitHub Pro.** About 4 USD a month, outside a budget the Railway
  fee already uses up (D-020, OQ-015).
- **An external secret manager.** Another provider and another account for
  a handful of keys, and it would not protect `main`.

## Consequences

- A job that runs tests or evals cannot read a production key at all.
- The gates block the merge as well as the deploy.
- Everything in the repository and its whole history becomes public: every
  brief, decision and open question, and the author details in commits.
  The history must be scanned for keys and personal details before the
  switch (task T-00). The switch itself is made by the owner, not by a
  session.
- D-021 has to be amended by the coordinating session (P-014), and the MIT
  licence of D-040 has to be present before the switch.
- Deployed services still read production keys from the host's own variable
  store; `keys/record.yaml` records every key's name, identifier, provider,
  environment and dates, never its value.
- Workflows from forks must not be given secrets; the workflows are written
  to run on pushes and on pull requests from the repository itself only.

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
`production`, both usable only by workflows running on `main`, so no
pull-request job ever holds a secret. `main` is protected by one required
check, `gate`, which covers the key scan, platform's checks and the
project's tests.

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

- A job that runs tests or evals cannot read a production key at all, and
  a pull request, from a fork or not, cannot read any key or spend the
  model allowance.
- Tests and the key scan block the merge as well as the deploy. Evals
  need a development key, so they run only after the merge and block the
  deploy, not the merge.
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
- Repository settings the owner must make with the switch: no bypass of
  the protection on `main`, approval required for workflows from forks, a
  read-only workflow token. No workflow may use a trigger that runs a
  fork's code with secrets.
- The key record, with key identifiers and account identifiers, is public.
  None of these is a secret, but they are visible.

# ADR-0004: Deploy rules are enforced by platformctl checks inside CI

- Status: Accepted
- Date: 2026-12-03
- Related: R-001 to R-006, R-026 to R-028, R-035, R-050, D-001, D-033

## Context

D-033 fixes how a deploy is blocked: Railway through "Wait for CI", Vercel
by deploying from the workflow. Railway's documentation (read 2026-12-03)
says a deploy waits until every check on the commit has finished and is
skipped if one failed; a skipped check does not block. The spec asks for
many refusals at deploy time: an invalid description, an unsupported
target, an always-on or stateful Railway service, a missing memory budget,
budgets above 0.5 GB in total, a missing or unreplaced key. Railway's own
configuration file is deprecated and cannot express sleeping or memory.

## Decision

Each project keeps one file, `platform.yaml`, and a command-line tool in
Go, `platformctl`, validates it as a job of the one `gate` workflow.
Every refusal the spec asks for is then a failed check, and the hosts'
existing gating does the blocking.

## Alternatives considered

- **Deploying to Railway from the workflow with its command-line tool.**
  Gives one mechanism for both hosts, but D-033 names "Wait for CI".
- **Railway's configuration file per service.** Deprecated, and it has no
  fields for sleeping or memory.
- **Checks written as shell steps in the workflows.** Not testable on their
  own, and every requirement here needs a named test.

## Consequences

- Every refusal is testable without a host: run `platformctl`, read its
  exit status and message.
- Settings that only exist on the host (sleeping, watch paths, alert, hard
  limit) are set by the owner by hand and verified by a separate daily
  job through the host's API, if the API allows it (task T-03, OQ-033).
  The verification cannot be a check on the deploy's own commit: Railway
  would wait for it while it waits for Railway.
- One workflow for the whole repository, with no path filter, runs its
  jobs only for the projects a change touches and ends in a single `gate`
  job. Every commit therefore has a result, which both branch protection
  and Railway's "Wait for CI" need; a path-filtered workflow per project
  would leave some commits with no check at all.
- Evals need a key, so they run only on `main`, after the merge: they gate
  the deploy, not the merge.
- The workflows live in `.github/`, which platform may not write to until
  proposal P-007 is applied.

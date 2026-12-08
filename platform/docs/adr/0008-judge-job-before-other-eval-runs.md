# ADR-0008: The judge is measured before the other projects' eval runs

- Status: Proposed 2026-12-08, for the owner's approval. Written at the
  owner's word in chat ("Approve both", which approved spec amendment S-15
  and asked for this record; ../../OPEN_QUESTIONS.md, OQ-083). Nothing of
  it is built until the owner accepts it.
- Date: 2026-12-08
- Amends: ADR-0007's decision 1 ("one per project of the `evals` matrix"),
  which gains a second publish path for the kind `judge_agreement`; the
  list of jobs in `gate.yml`'s header; and the gate's `tests (evals
  harness)` job, which goes.
- Related: R-005, R-017, S-15 (`target: none`), D-060, D-061, D-063, evals
  P-004 (c), P-010 (5) and (7), evals R-014, R-015, R-037, R-041, R-046,
  evals design "Publishing a result" and "Measuring a judge", ADR-0007,
  OQ-064, OQ-083

## Context

A project's judged check runs only with a verified judge (evals R-014),
and a judge is verified by a measurement: `evals` runs its judge on the
owner's labelled cases and publishes the agreement as a result of the
kind `judge_agreement` under the project `evals` (evals R-037, R-041).
`ask-boris` may not go to production without a judged check for its R-001
(its R-039; the owner, "Keep R-039", 2026-12-08), so the first
measurement is on its path to production.

A project's eval job reads the newest measurement from its read-only
checkout of `eval-results` (OQ-072). So on one commit the measurement and
its publication must come first, and every other project's eval job
after it (evals P-004 (c), P-010 (5)). Ordering the eval jobs alone is not
enough: the publish job is what puts the measurement on the branch.

`evals` runs no service; with S-15 it describes itself with
`target: none` (its task T-02) and later names its `evals` command (its
T-26), which runs `measure` when a label set, the judge or its
instructions changed, and does nothing otherwise (evals R-015).

## Decision

1. **Two jobs.** `judge`, named `judge (evals)`, and `publish-judge`,
   named `publish (judge)`.
2. **When `judge` runs.** On a push to `main`, with
   `PLATFORM_DEPLOY_ENABLED`, when `platformctl changed` lists `evals`, and
   only when `evals`' description names an `evals` command (asked with
   `platformctl run evals evals --has-command`, as the eval job does).
   Otherwise it is skipped and nothing waits on it.
3. **What `judge` does.** The steps of the eval job, with `evals` as the
   project and these differences: `EVALS_KIND=judge_agreement`; no
   database variable; its own concurrency group `evals-dev-evals`, so two
   measurements never run at once. The install has no key; one step holds
   the development keys and runs `platform/scripts/eval-step.sh evals`,
   with the same 28 minutes. Its artifact is
   `evals-result-evals-ATTEMPT`. Units: `measure` stops one check at 2,000
   Workers AI units (evals R-046, D-061), and the development share is
   4,000 a day, so `evals` makes its two first measurements on two days
   (its design, "Publishing a result").
4. **What `publish-judge` does.** ADR-0007's publish job for one project,
   with `--kind judge_agreement` and the project `evals`, reading who the
   run was from GitHub's record of the job `judge (evals)`. It runs after
   `judge` whatever its result, but only when `judge` started (ADR-0007,
   decision 4), so a skipped `judge` publishes nothing. Its token reaches
   the same two steps.
5. **The order.** The `changed` job also gives the projects without
   `evals`, and the `evals` matrix and the `publish` matrix take that list,
   so `evals` is never measured there as a kind `eval`. The `evals` matrix
   needs `judge` and `publish-judge` and runs when each succeeded or was
   skipped; when the measurement failed, was cut off or was not
   published, the other projects' eval jobs on that commit do not run and
   the gate fails.
6. **Gate and deploy.** `gate` and `deploy` need both jobs.
7. **Tests.** `evals`' tests run in the `tests` matrix from its own
   description; the job `tests (evals harness)` is removed. Built only
   after `evals/platform.yaml` exists on `main`.
8. **The check.** `internal/gateworkflow` holds `judge` to the eval job's
   rules (no write, no secret before the keyed step, the development
   environment), `publish-judge` to ADR-0007's (no environment, contents
   write, its token pushing only `eval-results`), and checks that the
   `evals` matrix needs both and never lists `evals`.

## Alternatives considered

- **`evals` in the `evals` matrix, first by order.** A matrix gives no
  order between its members, and its publish would still race the other
  projects' checkouts. Rejected.
- **A separate workflow started after the measurement.** Rule 1 of the
  workflow allows only pushes and pull requests to start it, and a second
  workflow would read `eval-results` with no hold on the commit. Rejected.
- **Starting a measurement by hand** (evals P-010 (7)). Not now: rule 1
  allows no such trigger, and the first measurements show whether it is
  needed. A later amendment if so.

## Consequences

- A merge that touches `evals/`, `platform/lib/`, `platform/internal/`,
  `platform/cmd/`, `platform/contracts/` or `.github/` lists `evals` and
  starts `judge`; it costs units only when something is stale (evals
  R-015), and an unfinished measurement is not tried again by itself
  unless it stopped for a passing reason (evals R-015 as amended by its
  S-15).
- A failed measurement blocks every other project's eval run on that
  commit and fails the gate. That is `evals`' design: a project's judged
  check must not run against a judge whose measurement just failed.
- Until `evals` names its command (its T-26), `judge` is skipped and
  nothing changes for the other projects.
- Cost of the build: one pull request of about 200 lines with the check's
  tests. Its merge touches `.github/`, so it starts `ask-boris`'s eval run
  (about 275 units) and no measurement.
- Unconfirmed until it runs: that `needs` with "succeeded or skipped"
  behaves as intended for a matrix job whose dependency was skipped, and
  that the `changed` job's second list reaches both matrices.

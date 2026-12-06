# ADR-0007: One job of the gate may write the branch `eval-results`

- Status: Accepted 2026-12-06 by the owner in chat ("Approve, create
  both"), as an amendment of the design, with the two repository changes
  of point 9. Amended 2026-12-06 in point 6: the token reaches two steps,
  not one, since reading GitHub's record of the eval job needs a token and
  a job has only one; accepted by the owner in chat ("Yes, merge both").
- Date: 2026-12-06
- Supersedes in part: rule 2 of `gate.yml`'s header ("the workflow token is
  read-only, and no job asks for more"), its check in
  `internal/gateworkflow`, and ADR-0005 where it says no job writes.
- Related: R-005, R-035 (`evals`), R-037 (`evals`), R-049 (`evals`),
  D-060, D-073 (pending), SQ-019, evals ADR-0002, evals P-010, platform
  OQ-064, OQ-072, OQ-075

## Context

Every eval run on `main` leaves a result that is published as measured,
with its history, as files in this repository apart from `main`'s code
(D-060). `evals` designed the harness's side (its ADR-0002): results at
the root of a branch `eval-results`, a second job that runs the harness's
`publish` command and pushes one commit. That job needs permission to
write repository contents. Platform's workflow forbids any job a write
token, on purpose: a pull request runs the same workflow file.

The owner allowed it on 2026-12-06 in the coordinating session ("Yes,
allow it"; D-073 and SQ-019's answer, pending merge there), with four
safeguards: only the publish job writes; it holds no model key and runs
only the harness's `publish`, only on `main`; `eval-results` gets a rule
against forced pushes and deletion; `main` stays protected.

## Decision

A job `publish` in `gate.yml`, one per project of the `evals` matrix,
with this shape:

1. **When.** Only on a push to `main`, with `PLATFORM_DEPLOY_ENABLED`, and
   whatever the `evals` job's result (`always()`), so a failed or cut-off
   run still leaves a result (D-060, evals R-027). It runs only for a
   project whose description names an `evals` command (asked with
   `platformctl run evals PROJECT --has-command` on `main`'s files), so a
   project without one never gets a `no_result` result (OQ-069 (a)).
2. **Permissions.** `contents: write` and `actions: read`, on this job
   only. No environment, so no secret of any kind; the write token is the
   only credential in the job.
3. **What runs.** Only code from the commit on `main` that started the
   run: platform's `platformctl` and the harness's `publish`, installed by
   `evals/bin/install.sh` with no project. Nothing of the project under
   evaluation is installed or run.
4. **Who the run was.** Taken from GitHub, never from the eval job's files
   (evals R-049): the project from the matrix; the kind `eval`; the commit
   `github.sha`; the start time of the eval job's attempt and whether its
   "Run the project's eval set" step succeeded, both read through GitHub's
   API for this run and attempt, by job name `evals (PROJECT)`. The eval
   job reads its own start time the same way, so `EVALS_RAN_AT` is the same
   value in both jobs. That reading needs `actions: read` on the eval job
   as well.
5. **The result file.** The eval job's artifact
   `evals-result-PROJECT-ATTEMPT`, downloaded into a folder of its own; a
   missing artifact is a missing file. `publish` gets `--command-failed`
   unless the eval step succeeded (evals S-12, S-20).
6. **Where the token is.** The checkout of `eval-results` keeps no
   credential (`persist-credentials: false`). `publish` runs in a step
   with no token and ends in one commit. The token reaches two steps: the
   one that reads the eval job's start time and outcome with `gh api`, and
   a last step, also run after `publish` ended non-zero for a refused
   file, which runs git alone, pushes `HEAD` to `refs/heads/eval-results` only,
   and on a rejected push fetches, rebases and tries again, three times at
   most.
7. **Gate and deploy.** `gate` and `deploy` need `publish`: an unpublished
   result fails the gate and blocks the deploy (evals R-035).
8. **Reading results.** The eval job checks `eval-results` out read-only,
   with no credential, and sets `EVALS_RESULTS_ROOT` to it (agreed with
   `evals`, OQ-072).
9. **The branch.** `eval-results` shares no history with `main`. It is
   created once, empty but for a README saying what it holds, and given a
   repository rule against forced pushes and deletion. Both are
   repository changes, made at the owner's word.
10. **The check.** `internal/gateworkflow` changes from "no job sets
    permissions" to: only `publish` may write, and only contents; `evals`
    and `publish` may read actions; `publish` names no environment and no
    secret; its token reaches one step, whose command pushes to
    `eval-results` and nothing else.

## Alternatives considered

- **Publish from the eval job.** Rejected in evals ADR-0002 and here: that
  job runs the project's code with model keys.
- **Who the run was from a file the eval job writes before the project's
  code runs.** Not chosen: the project's code runs as the same user in the
  same job and could change that file before it is uploaded. GitHub's API
  is the workflow's own record.
- **A second repository for results.** Changes D-060 and adds a key; the
  owner chose this repository.

## Consequences

- One job holds a token that can write any branch no rule protects. It
  runs no project code, no command but `platformctl`, the harness's
  `publish` and git, and pushes one fixed ref. `main` is protected by its
  own rule. Other branches are not: a mistake in this workflow could push
  to them, which review of this file and its check guard against.
- A published result is never changed only because `publish` is the only
  writer and refuses to overwrite (evals R-034); the branch rule protects
  history, not one file.
- A push made with the workflow's token starts no workflow, so publishing
  does not start the gate again.
- Not built by this: the `evals` project's own judge measurement job and
  the order "its publish before every other project's checkout" (evals
  P-010 (5)); `evals` has no project description yet (OQ-062 (h)).
- Unconfirmed until it runs: that the API names the matrix job
  `evals (PROJECT)` and gives its start time to the second, and that a
  repository rule on `eval-results` refuses a forced push by the workflow's
  token.

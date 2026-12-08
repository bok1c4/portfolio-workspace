# ADR-0004: The production index is updated by a step of the deploy

- Status: Accepted. Amended 2026-12-08 by S-68, approved by the owner in
  chat ("Approve as drafted"): `platform` chose option 1, a release job of
  its gate (its R-083 and ADR-0010), with production's share (its OQ-085
  (b), option 1). The command runs from this folder on that job's runner,
  not from the image, and is `python -m ask_boris.release` (docs/design.md,
  "The release command"; T-21). The cap is R-019's rule, 600 units on
  2026-12-07 and never more than 750, not "500 units today". OQ-043 is
  resolved.
- Date: 2026-12-05
- Related: R-015, R-018, R-019, R-024, R-041, D-041, D-045, D-048, D-055, D-060, C-011, OQ-024, OQ-043

## Context

Production has its own database and its own keys; CI runs are development
and hold no production key (D-045, D-048). The serving process holds
nothing, sleeps, and may connect to nothing except while handling a
request (D-041, R-024). After a deploy the production index must hold
exactly the passages the passing eval run measured (R-018). Something must
therefore embed missing passages with production's keys and write them to
production's database, and it cannot be the serving process at start: a
start has no request in progress, a visitor's ready check must call no
model (R-015), and after a refusal for a limit nothing may call again in a
loop (C-009, rule C009-18).

A first draft of this record had the service update the index at start.
An independent review showed it broke each of those three points.

## Decision

The index updater is a command of this project's image that runs as a step
of the deploy: after the eval run passed, before the new version serves,
outside the serving process, with production's keys and the database's
writer role. If it fails, the new version does not go live and the old
one keeps serving its own version of the index.

This project builds the command and makes it safe to run in that position:
rows keyed by content, a version as a list of passages, nothing deleted by
an update, batches that are committed, one run at a time, a cap that
follows the size of the corpus (500 units today), and a stop without retry
on a refused call. After a successful update the same step removes old
versions, keeping the newest five and nothing completed in the last day
(docs/design.md, "Updating the index").

The step must not be skippable when this project changed: platform has
seen that Railway's "Wait for CI" lets a deploy through when a job was
skipped, and the new version would then serve with no index.

Which step runs it is `platform`'s to choose (D-055), in this order of
preference:

1. A job of the gate workflow on `main`, after the eval job, entering the
   production environment as platform's own production jobs do. A failed
   job fails the gate, and Railway's "Wait for CI" then skips the deploy.
   The writer key never reaches the serving process.
2. Railway's pre-deploy command. Railway's documentation, read on
   2026-12-05, says it runs between build and deploy in a separate
   container with the service's variables, and that a failed command is
   not retried and the deployment does not proceed. Not stated there:
   whether the previous deployment keeps serving meanwhile, and whether
   the command can reach a database outside Railway's network. The writer
   key would be a variable of the same service, readable by the serving
   process.

## Alternatives considered

- **The service updates the index at start.** Rejected for the reasons in
  "Context".
- **The eval job writes both indexes.** It runs with development keys and
  must not hold production's.
- **A protected request that starts an update.** Needs a secret of its own
  and something to send the request, and the embedding would still run in
  the serving process.
- **Embed with development's share and copy the rows to production.**
  Embeddings are keyed by text and model, so the rows would be identical,
  but something would still have to hold both databases' keys at once,
  which platform's design keeps apart.

## Consequences

- Going live depends on a deploy step this project does not own (OQ-043).
- An ordinary update uses little of production's 6,000 units a day; the
  first one, which embeds everything, about 320 (estimate). Whether
  production's share may be used this way is for `platform` and the owner
  (OQ-043).
- If production's share is spent, the step fails and the new version waits
  for a new deploy. Nothing in the service retries.
- A rollback to one of the five kept versions costs nothing. A rollback
  further back finds no version and answers "not ready" until a deploy
  writes it again.
- The serving process answers "not ready" while its version is not
  complete, which needs an addition to the spec and to C-006 (S-20), and
  the spec's rule on sleeping needs to allow this one step (S-18).

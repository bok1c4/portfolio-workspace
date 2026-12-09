# ADR-0011: A project with two services keeps one description per service

- Status: Accepted 2026-12-09 by the owner in chat ("Accept ADR-0011").
  Written at the owner's word in chat ("Yes, draft it"). Takes effect
  once R-001 is amended and every C-001 consumer has agreed (decision 7).
- Date: 2026-12-09
- Amends: C-001 (where a description lives, and how many a project may
  keep), R-001 (by a spec amendment, numbered when it is approved),
  `platformctl` (discovery, `changed`, `validate`) and the gate's matrices.
- Related: R-001, R-002, R-003, R-004, R-005, R-028, R-035, R-083, R-085,
  C-001, ADR-0004, ADR-0009, ADR-0010, OQ-095, `doc-intake` R-070 and its
  OQ-011 (b)

## Context

`doc-intake` (spec approved 2026-12-09, workspace pull request 347) has two
services: a review app on Vercel and a backend on Railway (its R-070). C-001
gives a project one file, `<project>/platform.yaml`, with one `service` and
one `target`. `platformctl` finds descriptions only directly under the
repository's root folders, and the gate's matrices run one tests, eval and
release job per project. The Vercel deploy step is a placeholder: no project
targets Vercel yet.

`doc-intake` asked for one description per service and agreed to that
shape (its OQ-011 (b), 2026-12-09).

## Decision

1. **Where.** A project keeps either one description, `<project>/platform.yaml`,
   as today, or one per service, `<project>/<part>/platform.yaml`, one
   level below its folder, and then no `<project>/platform.yaml`. Each
   file is a complete C-001 description: its own `service`, `target`,
   `tests`, `memory_budget_mb` (Railway), `keys`, `build_paths`.
2. **Names.** `project` is the project's folder in every file; `service`
   is unique within the project, and `<part>` equals `service`. Railway's
   and Vercel's service names come from `service`, as today.
3. **Tests, evals and release.** Each file names its own test command; the
   gate's `tests` matrix runs one job per service, named `<project>/<service>`.
   At most one file per project names `evals`, and at most one names
   `release`; the eval run and the release stay one per project, so no
   unit is spent twice (R-005, R-083).
4. **What a change touches.** A change anywhere under `<project>/` touches
   every service of the project, since parts of one project may share code;
   a change under a file's `build_paths` touches that service. R-085's
   record of the last verified commit stays per project.
5. **Budgets and keys.** R-035's 512 MB covers every Railway description in
   the repository, as now. Keys are listed per service, so a key reaches
   only the service that reads it (R-006).
6. **Vercel.** The gate's `deploy` job deploys each Vercel service whose
   project is touched, after every other job passed, with Vercel's own
   deploys from Git turned off (R-002, R-003; design task T-17's open
   part). It is built before `doc-intake`'s review app is deployed, and is
   a design addition of its own.
7. **Version.** Every valid description today stays valid with the same
   meaning, so `schema_version` stays 1. Because the tool's rules change
   and C-001 is Active, every consumer whose approved spec refers to it
   agrees: `evals`, `ask-boris`, `site`, `odoo-copilot`, `doc-intake`.

## Consequences

- `doc-intake` can describe both services; a project with one service
  changes nothing.
- `platformctl` looks one level deeper; a stray `platform.yaml` in a
  project's subfolder becomes a description and is checked, so a project
  must not keep one by accident (`validate` names it).
- The `tests` matrix grows by one job for each extra service.
- The Vercel deploy step becomes real work, with a Vercel token in the
  `production` environment: a new key, in the key record, made by the
  owner.

## Alternatives considered

- **A list of services in one file.** Fewer files, but a change of the
  schema's shape, so `schema_version` 2 and a period in which the tool
  reads both; rejected as the larger change for one project. `doc-intake`
  preferred one file per service.
- **Two projects** (`doc-intake` and `doc-intake-review`). No contract
  change, but two folders for one project, against the workspace's layout
  and rule 1's write scope.
- **The review app inside the backend** (one Railway service serving both).
  No change at all, but the review app was meant for Vercel (doc-intake's
  brief), and Railway's 512 MB is nearly spent.

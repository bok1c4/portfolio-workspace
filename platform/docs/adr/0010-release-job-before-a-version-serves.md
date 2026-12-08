# ADR-0010: A release job in the gate runs before a new version serves

- Status: Accepted 2026-12-08 by the owner in chat ("Accept ADR-0010"),
  as an amendment of the design. Written at the owner's word in chat
  ("Approve S-16, option 1", 2026-12-08), which approved R-083.
  Amended 2026-12-08 at the owner's word in chat ("Yes, as a follow-up"):
  decision 9, the newest release of a project wins, raised in the review
  of pull request 287.
- Date: 2026-12-08
- Amends: the list of jobs in `gate.yml`'s header and the design's job
  table ("Deploy"); `platformctl changed`, which also counts a project's
  `build_paths`; C-001, which gains an optional field `release`.
- Related: R-002, R-004, R-005, R-006, R-023, R-024, R-025, R-041, R-059,
  R-083 (S-16), C-001, C-009, C-011 (C011-8, C011-19), ADR-0004, ADR-0005,
  ADR-0007, ADR-0008, ADR-0009, OQ-063, OQ-064 (l), OQ-085, `ask-boris`
  OQ-043 and its ADR-0004

## Context

R-083 asks for a project's release command (`ask-boris`'s production
migration and index update) to run once for each version, after its
tests and eval run passed and before it serves, outside the serving
process, and for the version not to be deployed unless the command
succeeded, a skipped command included.

How a Railway service is deployed today: Railway watches `main` and
deploys a commit that touches the service's watch paths once that
commit's checks pass ("Wait for CI"). The gate's `gate` job is the one
check branch protection requires. Seen on 2026-12-04 (OQ-063): Railway
holds a deploy back when a check fails, and lets it through when a job
was skipped. So a release step that can be skipped is not enough: the
check must fail when the step did not succeed.

C011-19 already says where the production writer key is used: "only by
the job on `main` that runs a consumer's migration and index update",
built at go-live.

A gap found while writing this: `platformctl changed` counts a change to
`platform/config/` as touching no project, while `ask-boris`'s service is
built from it (`build_paths`, ADR-0009) and Railway redeploys on it. Such
a change today runs neither `ask-boris`'s tests nor its eval run before
Railway deploys it (R-004, R-005), and under R-083 it would run no release.

## Decision

1. **The field.** C-001 gains an optional field `release`: a non-blank
   command, run from the project's folder like `tests` and `evals`.
   `platformctl validate` accepts it with target `railway` only, and
   refuses it with `vercel` or `none`, naming the field. `schema_version`
   stays 1; every existing file stays valid. It takes effect once
   `evals`, `ask-boris` and `site` agree, as an Active contract asks.
2. **What `changed` gives.** `platformctl changed` counts a path under a
   project's `build_paths` as touching that project, as it does a path
   under the project's folder. The `changed` job gains an output
   `release_projects`: the touched projects whose description names
   `release`, asked with `platformctl run release <project>
   --has-command`, with no key.
3. **The job.** `release`, named `release (<project>)`, a matrix over
   `release_projects`. It runs on a push to `main`, with
   `PLATFORM_DEPLOY_ENABLED`, when `release_projects` is not empty, and only
   when `keys`, `evals` and `publish` succeeded and `cloudflare-prod`
   succeeded or was skipped, so the version's eval run passed, no
   production key is marked used (R-041), and a count store changed on the
   same commit is deployed before the release calls it. Environment
   `production`. Concurrency group `release-prod-<project>`, never
   cancelled in progress, shared with the hand start below, so two
   releases of one project never run at once.
4. **What it does.** The steps of the eval job, in production: install
   with no key exactly as the eval run does (`evals/bin/install.sh
   <project>`, which gives the command `EVALS_VENV`); then one step holds
   the keys and runs `platform/scripts/release-step.sh <project>`, which
   builds the telemetry header as `eval-step.sh` does and runs
   `platformctl run release <project>`. That step is given, written out by
   name: `PLATFORM_ENVIRONMENT=production`, the `portfolio-prod` gateway's
   address, `https://counts-prod.bok1c4.workers.dev`, the production
   `CLOUDFLARE_GATEWAY_TOKEN` and `COUNT_STORE_SECRET`, the production
   telemetry settings and write token, and, for the project named, its
   writer address `<PROJECT>_DATABASE_WRITER_URL_PROD` as
   `DATABASE_WRITER_URL` (C011-8). Not the serving address, which only the
   service holds (C011-8). Time limit 25 minutes for the command (starting
   value). Its output is kept as an artifact for 14 days; nothing is
   published.
5. **The gate fails without it.** `gate` and `deploy` need `release`. The
   `gate` job fails when `release_projects` is not empty and `release` did
   not succeed, whatever the reason: failed, cancelled, cut off, or
   skipped because a switch was off or an earlier job failed. Railway then
   holds the version back and the previous version keeps serving
   (R-083's second criterion). A project with no `release` is not affected.
6. **The hand start.** A workflow `release.yml`, `workflow_dispatch` only,
   with one input, the project. It runs from `main` only, in
   `production`, with the same concurrency group and the same two steps
   as the job, on `main`'s head commit; it refuses a project whose
   description names no `release`. For a service's first deploy: the owner
   starts it, then the service is created on Railway. Started only at the
   owner's word, like every run that reads a production key.
7. **Model calls.** The release's calls are production calls (R-025),
   counted in production's share and against R-023's daily cap, each
   project capping its own run (OQ-085 (b), option 1).
8. **The check.** `internal/gateworkflow` holds `release` to the eval
   job's rules (push to `main` only, no secret before the keyed step,
   `persist-credentials: false`, actions pinned) with the environment
   `production`; checks its needs and condition; checks that `gate` and
   `deploy` need it and that `gate` fails on a non-success `release` when
   `release_projects` is not empty; and holds `release.yml` to the same
   rules. `internal/changed` tests `build_paths`; `internal/description`
   tests the field.

9. **The newest release wins** (amended 2026-12-08). Just before its keyed
   step, a release, in the gate or by hand, fetches `main` with no
   credential and asks whether a commit after its own on `main` touches
   the same project (`platformctl changed` from its commit to `main`'s
   head). If one does, it refuses and fails: that newer commit's release
   writes what the newer version needs, and Railway should not deploy the
   older one, whose `gate` then fails. If `main` moved on without touching
   the project, or its commit is still the head, it goes on. Its commit
   must be in `main`'s history; otherwise it refuses. With decision 3's
   concurrency group, a release that passed this check and a newer one
   never run at once, and the newer runs after. Why not "only `main`'s
   head": a later push that does not touch the project would then strand
   the change, since Railway redeploys the service for neither commit.
   Raised in review: without it an older commit's release could run after
   a newer one's and remove data the newer version serves. `ask-boris`'s
   own retention (its R-047) already prevents that for it; this makes it
   hold for any project.

## Alternatives considered

- **Railway's pre-deploy command.** It would need the writer key in the
  service's variables, against C011-8 and C011-19. Railway's pages do not
  say whether the previous version keeps serving while it runs, or
  whether it can reach a database outside Railway (`ask-boris` OQ-043).
- **The release inside the eval job.** That job runs with development
  keys (R-025, R-048); the production index must be written with
  production's gateway and database.
- **The service writes its index at start.** Rejected in `ask-boris`'s
  design review: it breaks its R-024, R-015 and C-009's rule against
  calling again after a refusal, and a sleeping service would wake to do
  it.
- **A skipped release allowed when the switch is off.** Then turning the
  switch off would let Railway deploy a version with no data, which R-083
  forbids. With this decision, turning `PLATFORM_DEPLOY_ENABLED` off holds
  back deploys of a project that names `release`.

## Consequences

- `ask-boris` can go live once its description names `release` and the
  go-live keys exist: Neon's production project and writer key, the rotated
  production gateway token and its id in the library, and the production
  count store. Until then a release fails closed and nothing is deployed.
- A change to `platform/lib/` or `.github/` touches every project, so it
  runs `ask-boris`'s release. Its index is keyed by content, so such a run
  writes nothing new and costs little (`ask-boris` R-019).
- A change to `platform/config/` now runs `ask-boris`'s tests and eval run
  (about 275 development units) and its release, where today it runs
  neither.
- Unconfirmed until it runs: that Railway deploys a version only after
  the whole gate, release included, has passed; and, with two pushes close
  together, that Railway does not deploy the older one after the newer.
  The first run is watched by hand at go-live. Decision 9 means an older
  commit whose release was superseded shows a failed `gate` on `main`;
  its message says so.
- Estimate: one pull request of about 250 lines with tests (the field,
  `changed`, the job, `release.yml`, `release-step.sh`, the checks); its
  merge touches `.github/`, so it starts `ask-boris`'s eval run (about 275
  units). The C-001 field takes effect once `evals`, `ask-boris` and
  `site` agree.

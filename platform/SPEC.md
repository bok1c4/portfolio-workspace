# Spec: platform

- Status: Approved 2026-12-03
- Brief: approved 2026-12-03
- Last updated: 2026-12-09
- Amended: 2026-12-03, changes S-1 to S-3 to R-013, R-014, R-015 and R-056
  (OQ-035), S-4 to R-051 (OQ-038), S-5 to R-003 (OQ-037) and S-6 to R-039
  (OQ-039), each approved by the owner in chat; 2026-12-04, change S-7 to
  R-014 (OQ-040), approved by the owner in chat; 2026-12-04, change S-8 to
  R-022, with the glossary, the note to R-023 and R-056's first and fourth
  criteria (OQ-053), approved by the owner in chat; 2026-12-04, change S-9
  to R-019 and R-055, with the glossary ("Model map", "Limit reached") and
  R-023's first criterion and note (OQ-058, OQ-060), approved by the
  owner in chat; 2026-12-06, change S-10: goal G-12 brought into scope
  with the new requirements R-057 to R-062, the glossary ("Serving role",
  "Writer role"), "Interfaces" (C-011) and "Out of scope" (OQ-067,
  OQ-068), approved by the owner in chat ("Approve S-10"); 2026-12-06,
  change S-11 to R-039: a provider whose production keys do not exist yet
  (OQ-071), approved by the owner in chat ("Approve it"); 2026-12-07,
  change S-12 to R-017: a labelled request asks its model not to reason
  (OQ-078), approved by the owner in chat ("Approve, build it"); 2026-12-07,
  change S-13 to R-017: a labelled request is sent at temperature 0
  (OQ-079), approved by the owner in chat ("Approve, build it"); 2026-12-08,
  change S-14: stage 2's goals G-8, G-9 and G-11 brought into scope with
  the new requirements R-063 to R-082, the glossary, "Interfaces" (C-008,
  C-013) and "Out of scope" (OQ-080, OQ-081), approved by the owner in
  chat ("Approve S-14"); 2026-12-08,
  change S-15 to R-003: the target `none`, for a project that deploys
  nothing (OQ-083), approved by the owner in chat ("Approve both");
  2026-12-08, change S-16: the new requirement R-083, a release command
  before a new version serves, with its model calls counted in
  production's share (OQ-085), approved by the owner in chat ("Approve
  S-16, option 1"); 2026-12-09, change S-17: R-069's memory limit lowered
  from 10 GiB to 8 GiB, because the home server's capacity check answered
  "short" for 10 GiB (OQ-091), and R-067's second criterion: the key
  record says only that the sealing key's backup exists and when it was
  made (OQ-089), approved by the owner in chat (the recommended option of
  each question; "Date only"); and S-14's capacity check recording only "fits" or
  "short", narrowed at review before merge, confirmed by the owner in
  chat ("Yes, fine"); 2026-12-09, change S-18: the new requirement R-084,
  a project's data purged daily in production, first `ask-boris`'s
  question log (OQ-092), approved by the owner in chat ("Approve, ask for
  12 days");
  2026-12-09, change S-19: the new requirement R-085, a version is
  verified for all it carries, and a sentence in R-004, R-005 and R-083
  (OQ-093), approved by the owner in chat ("Approve S-19"); 2026-12-09,
  change S-21 to R-001: one project description per service (ADR-0011,
  OQ-095), approved by the owner in chat ("Approve S-21"); in effect once
  every C-001 consumer agrees and `evals` changes C-005

This spec covers the minimal platform, goals G-1 to G-4 of BRIEF.md, and
goal G-12, databases (added 2026-12-06, S-10), and stage 2's goals G-8,
G-9 and G-11, on the home server (added 2026-12-08, S-14). It
says what the platform does, never how. A technology is named only where a
decision in ../shared/DECISIONS.md fixes it, and that decision is cited.

A requirement marked "Depends on OQ-NNN" cannot be built or fully tested until
that question in OPEN_QUESTIONS.md is answered. A number marked "starting
value" comes from no decision in ../shared/DECISIONS.md: the owner accepted
it in chat on 2026-12-03 as a value to start from (recorded in
CHANGELOG.md), and it changes only through a change to this spec. A point
marked "proposed here" was not put to the owner on its own; it was approved
with this spec on 2026-12-03. Answers the owner gave to open questions on
that day are cited as "owner, OQ-NNN"; the full answers are in
OPEN_QUESTIONS.md.

## Scope

In scope, from the brief's first slice of delivery:

- **G-1 Deploy path.** A project describes itself once and is deployed from
  Git. A failed test or eval run blocks the deploy.
- **G-2 Telemetry in.** Any service sends metrics, logs, application traces
  and LLM traces through one pipeline to one store, at request time only.
- **G-3 Model access.** Every model call goes through one gateway that picks
  a free model from the request's label, falls back when a quota is used up,
  and enforces a per-visitor limit and a daily cap.
- **G-4 Budget.** The whole workspace runs within 0 to 5 USD a month, under
  the Railway rules, with the cost measured.
- **G-12 Databases.** A project that needs Postgres with vector search gets
  a database in development and one in production, at a cost of 0, and
  receives its connection details as keys (added 2026-12-06, S-10).
- **G-8 Cluster.** A single-node k3s cluster on the home server, deployed
  by GitOps from this repository, reached only through a tunnel, within a
  stated capacity (added 2026-12-08, S-14).
- **G-9 Odoo demo.** The Odoo demo from the definition `odoo-copilot` owns,
  with a database per project; a sample service proves the path until
  then. The Odoo requirements wait for C-008 (added 2026-12-08, S-14).
- **G-11 Offline signal.** A health address the site checks, and the
  server's reachability measured (added 2026-12-08, S-14).

Constraints passed on to the design unchanged: any service this project
writes is in Go (D-001), and the gateway may have to be the open-source
Portkey gateway instead of Cloudflare AI Gateway if label routing proves
unavailable on the free plan (D-025, OQ-027). "The gateway" below means
whichever of the two is used.

`site` is a special case: its code and its deploy gate live in another
repository (D-037; owner, OQ-018). Where R-001 to R-006 say "a project",
they mean a project in this repository; for `site` only the duty in the
note to R-003 applies.

Left out: goals G-5 to G-7 and G-10, which are later slices and get their
own requirements when their turn comes. See "Out of scope".

## Actors

- **Owner.** Approves gates, creates provider accounts, holds and rotates
  keys, reads cost and telemetry.
- **Consuming project.** One of `evals`, `site`, `ask-boris`, `odoo-copilot`,
  `doc-intake`, `incident-agent`. It supplies a project description, runs
  services that send telemetry, and calls models.
- **CI run.** An automated run started by a change in Git. It runs tests and
  evals and decides whether a deploy goes ahead (D-033).
- **Eval run.** A run of a project's eval set by the `evals` harness. It
  calls models and its result gates a deploy.
- **Visitor.** A member of the public using a demo. Never calls the platform
  directly; a consuming project's service calls models on the visitor's
  behalf. Not identified and has no account (brief, non-goals).
- **Provider.** An outside service the platform is configured on: hosting,
  the telemetry store, the gateway, the model providers.

## Glossary

- **Project description.** The single statement a project keeps about itself
  from which it is deployed. Its form is contract C-001.
- **Deploy.** Putting a version of a project's service on its hosting target
  so it serves requests.
- **Gate.** The check that lets a deploy go ahead only when the required test
  and eval runs passed.
- **Environment.** One of two, each with its own set of keys. Production is
  what is deployed and serves visitors. Development is the owner's machine
  and CI and eval runs; it is never deployed (owner, OQ-016), with one
  exception: the cluster is in development until go-live and holds
  development keys, and moves to production in the go-live rotation
  (owner, 2026-12-08; amended S-14).
- **Key.** Any secret that grants access to a provider: API key, token,
  password, signing secret.
- **Telemetry.** Metrics, logs, application traces and LLM traces.
- **LLM trace.** The record of one model call inside a trace.
- **Store.** The one place telemetry is kept: Grafana Cloud (D-029).
- **Gateway.** The one entry point for model calls in an environment:
  Cloudflare AI Gateway (D-025). Each environment has its own (amended
  2026-12-03, S-1).
- **Client library.** The shared code a service uses to call a model. It
  labels each request (D-026). It exists in Python; a Go version is added
  only when a Go service needs to call a model (owner, OQ-011).
- **Label.** One of simple, medium, hard: the client library's judgement of
  how demanding a request is (D-026).
- **Request.** Unless it says "embedding request", a request for generated
  text. Only these carry a label.
- **Embedding request.** A request to turn text into a vector. It carries no
  label and always goes to the one embedding model (D-028).
- **Month.** A calendar month, UTC (starting value; a provider that bills
  on another cycle is reported on its own cycle and noted as such).
- **Day.** 00:00 to 24:00 UTC, the day Workers AI counts by (SQ-009;
  starting value for every other daily limit).
- **Model map.** The configuration that names the model for each label, the
  fallback model, and which models read images (D-043). The fallback model
  does not read images (amended 2026-12-04, S-9).
- **Share.** The part of a provider's daily allowance one environment may
  use: 60 percent for production, 40 percent for development.
- **Unit.** The measure in which Cloudflare Workers AI counts its free daily
  allowance (SQ-009).
- **Per-visitor limit.** The most questions one visitor may ask in a day,
  10, and the most counted calls one question may cause, 6 (owner, OQ-013
  and OQ-053; amended 2026-12-04, S-8).
- **Question.** One request a visitor makes to one demo, together with
  every counted call the demo's service makes while handling it (R-022,
  note; added 2026-12-04, S-8).
- **Daily cap.** The most model usage production may cause in one day: its
  share at every provider. The owner set 60 percent of the Workers AI
  allowance (OQ-013, OQ-014); applying the same split to OpenRouter is
  proposed here.
- **"Limit reached".** The result of a call refused by one of our own
  limits: the per-visitor limit, or an environment's share spent at every
  provider that could answer the call (for a request with an image,
  Workers AI only: R-055; amended 2026-12-04, S-9).
- **"No capacity".** The result of a call that our limits allowed but that
  no provider would answer, or that could not be counted because the count
  store could not be reached (R-056).
- **Counted call.** For the per-visitor limit, a call that generates text,
  counted for the question it belongs to. An embedding request is not
  counted. The count of questions is one per visitor across every demo
  (owner, OQ-031; amended 2026-12-04, S-8).
- **Count store.** The one small store outside Railway where platform keeps
  daily counts, the hashes and salts of R-053, the limits in force and
  monthly records, at a cost of 0 USD (owner, OQ-030; amended 2026-12-03,
  S-2).
- **Memory budget.** The stated upper limit on the memory one Railway service
  may use (D-041).
- **Writer role.** The database role of a project that creates and changes
  the project's tables and their content (R-058; added 2026-12-06, S-10).
- **Serving role.** The database role a project's deployed service holds:
  it can do with the project's tables only what the writer role has
  allowed it (R-058; added 2026-12-06, S-10).
- **Home server.** The one machine the cluster runs on (D-002). This
  repository states only what the cluster needs from it.
- **Cluster.** The single-node k3s cluster on the home server (D-002).
- **Declared state.** What the repository's `main` branch says should run
  on the cluster.
- **Tunnel.** The Cloudflare Tunnel run inside the cluster, through which
  the cluster's public addresses are reached (D-035).
- **Public address.** A host name under the domain (D-039) that leads
  through the tunnel to one service on the cluster.
- **Sealed secret.** A key stored in the repository in a form that only
  the cluster can turn back into the key (D-030).
- **Sealing key.** The cluster's key that does that.
- **Health address.** The public address the site checks to learn
  whether a demo on the cluster can be reached (D-036, C-013). Added 2026-12-08, S-14.

## Functional requirements

**Deploy path (G-1)**

### R-001: One project description per service

- Requirement: The system shall deploy each of a project's services using
  only that service's description, kept in the project's folder:
  `<project>/platform.yaml` for a project with one service, or
  `<project>/<service>/platform.yaml`, one level down, for each service of
  a project with more than one (amended 2026-12-09, S-21; ADR-0011).
- Why: G-1, "a project describes itself once"; `doc-intake`'s review app
  and backend (its R-070).
- Acceptance:
  - Given a project with a valid description, when its deploy runs, then the
    service is deployed with no setting taken from anywhere outside the
    description and the platform's own configuration.
  - Given a project whose description is missing or invalid, when its deploy
    runs, then nothing is deployed and the run reports what is wrong with the
    description.
  - Given a project that has both `<project>/platform.yaml` and a
    `<project>/<part>/platform.yaml`, or a `<part>` that is not its
    `service`, or two descriptions naming the same `service`, or more than
    one naming `evals` or `release`, when it is checked, then it is refused
    and the check names the files.
  - Given a project with descriptions per service, then its `SPEC.md`, eval
    set, `pyproject.toml` and `requirements.lock` stay at `<project>/`; the
    gate runs each service's tests and the project's one eval run and one
    release from `<project>/`.
  - Given a change anywhere under `<project>/`, when it is merged, then
    every service of the project counts as touched and is redeployed after
    its checks pass, `doc-intake`'s review app on a change to its backend
    included (ADR-0011 decision 4).
- Verified by: test
- Depends on: every C-001 consumer's agreement, and `evals`' change to
  C-005 on where a per-service project's eval set sits (OQ-095).
- Depends on: C-001 (form of the description, not yet defined).

### R-002: Deploy from Git

- Requirement: The system shall start a project's deploy when a change to
  that project is merged into `main`.
- Why: G-1, "deployed ... from Git".
- Acceptance:
  - Given a project with a valid description, when a change to it is merged
    into `main` and the gate passes, then the merged version is what serves
    requests, with no manual step.
  - Given a version that was never merged into `main`, when any deploy runs,
    then that version does not reach production.
- Verified by: test

### R-003: Hosting target

- Requirement: The system shall deploy a project to the hosting target its
  description names, which is Vercel or Railway (D-002, D-033), or none for
  a project that deploys nothing, which is tested and evaluated in the gate
  and never deployed (D-063; S-15).
- Why: G-1. `evals` runs no service but has tests and an eval set of its
  own (D-063; OQ-083).
- Acceptance:
  - Given a description naming Vercel, when the deploy succeeds, then the
    project serves requests from Vercel.
  - Given a description naming Railway, when the deploy succeeds, then the
    project serves requests from Railway.
  - Given a description naming any other target, when the deploy runs, then
    nothing is deployed and the run reports the target as unsupported.
  - Given a description naming Vercel that asks for an always-on service, a
    stored volume or a database, when the deploy runs, then nothing is
    deployed and the run names the setting as not applicable to Vercel
    (amended 2026-12-03, S-5).
  - Given a description naming Vercel that states a memory budget, when the
    deploy runs, then the budget is ignored and is not counted in R-035
    (amended 2026-12-03, S-5).
  - Given a description with the target none, when the gate runs, then its
    tests and its eval set are run as for any project and nothing is
    deployed; and given such a description that asks for an always-on
    service, a stored volume, a database, a memory budget or keys, the
    description is refused and the run names the setting as not applicable
    (added 2026-12-08, S-15).
- Verified by: test

- Note: `site`'s code is in another repository (D-037). Its gate is written
  there by the `site` session and must meet R-004 and R-005; platform
  writes nothing outside this repository (owner, OQ-018).
- Depends on: C-001.

### R-004: Test gate

- Requirement: The system shall block a project's deploy unless that
  project's test run passed for the version being deployed (D-033). The
  version being deployed means everything it carries, including changes
  of earlier commits whose own runs failed or never started (R-085;
  amended 2026-12-09, S-19).
- Why: G-1, "a failed test ... run blocks the deploy".
- Acceptance:
  - Given a version whose test run failed, when its deploy would start, then
    nothing is deployed and the previous version keeps serving.
  - Given a version whose test run did not finish or did not run, when its
    deploy would start, then nothing is deployed.
  - Given a blocked deploy, when the owner looks at the run, then it names
    the failed or missing test run.
- Verified by: test

### R-005: Eval gate

- Requirement: The system shall block a project's deploy unless that
  project's eval run passed for the version being deployed (D-033). The
  version being deployed means everything it carries (R-085; amended
  2026-12-09, S-19).
- Why: G-1, "a failed ... eval run blocks the deploy".
- Acceptance:
  - Given a project with an eval set and a version whose eval run failed its
    threshold, when its deploy would start, then nothing is deployed and the
    previous version keeps serving.
  - Given a project with an eval set and a version whose eval run did not
    finish, when its deploy would start, then nothing is deployed.
  - Given an eval run that could not finish because the development share
    of the daily allowance is used up, when the deploy would start, then
    nothing is deployed; a run that did not finish is never a pass.
  - Given a project that has no AI feature and so no eval set (D-018), when
    its test run passes, then the eval gate does not block it.
  - Given a blocked deploy, when the owner looks at the run, then it names
    the failed or missing eval run.
- Verified by: test

- Note: the gate reads only whether the eval run passed or failed.
  Thresholds and the result format stay with `evals`; platform is not a
  consumer of C-005 (owner, OQ-023).

### R-085: A version is verified for all it carries

- Requirement: The system shall count a project as changed by a push to
  `main` when anything it is built from (its folder, its `build_paths`,
  or platform's shared code) changed since the last commit on which that
  project's test run, eval run and, when it names one, release command all
  passed, not only since the push's previous commit; and it shall run them
  for that project before any version carrying the change can serve
  (added 2026-12-09, S-19).
- Why: G-1, R-004, R-005, R-083. A host that deploys from `main` by its
  own rules (Railway's watch paths) can deploy a later commit that carries
  an earlier, failed change (OQ-093: 849fd38 carried d92de7b).
- Acceptance:
  - Given a change to a project whose eval run failed, when a later push
    to `main` touches only another project, then the gate runs the first
    project's test run, eval run and release again, and passes only if
    they pass.
  - Given a push to `main` that started no run, when the next push runs,
    then every project changed by either is run.
  - Given a project whose last verified commit is the push's previous
    commit, then the gate runs it exactly as before this requirement.
  - Given the record of a project's last verified commit, then only a
    passing gate on `main` moves it, never a pull request, and it holds no
    key.
  - Given no record yet for a project, then its last release (or, with
    none, the push's previous commit) is used once, and the first passing
    gate sets it.
- Verified by: test
- Depends on: OQ-093.

### R-006: Keys reach a service only through its environment

- Requirement: The system shall give a deployed service the keys of the
  environment it is deployed to.
- Why: G-1, and the brief's constraint on keys.
- Acceptance:
  - Given a service deployed to production, when it starts, then every key
    it holds belongs to the production set.
  - Given a service that needs a key its environment does not hold, when its
    deploy runs, then the deploy fails and names the missing key, never its
    value.
- Verified by: test

### R-083: A release command runs before a new version serves

- Requirement: The system shall run a project's release command, when its
  description names one, once for each version to be deployed to
  production: after that version's test run and eval run passed, before it
  serves, and outside the serving process. It shall not deploy the version
  unless the release command succeeded for it (added 2026-12-08, S-16).
  A version counts as needing its release when it carries any change to
  the project since the project's last verified commit (R-085; amended
  2026-12-09, S-19).
- Why: G-1. A project whose production data must match its code
  (`ask-boris`'s index, its ADR-0004) would otherwise serve a version with
  no data for it, with the previous version gone (OQ-085; `ask-boris`
  OQ-043).
- Acceptance:
  - Given a project whose description names a release command, when a
    change that redeploys its service is merged into `main` and its tests
    and eval run passed, then the release command runs once for that
    version with the production keys, and only after it succeeded can the
    version serve.
  - Given the release command failed, did not finish, or did not run for
    any reason, skipped included, when the deploy would start, then nothing
    is deployed, the previous version keeps serving, and the run names the
    release command as failed or missing.
  - Given a change only to paths outside the project's folder that its
    service is built from (its build paths, C-001, or platform's library),
    when it is merged, then the release command runs as for a change to the
    project's folder.
  - Given the release command runs, then it receives the production keys it
    needs (the model library's, telemetry's, and the project's database
    writer address, C011-8, C011-19), and the serving service is never given
    the writer address.
  - Given a project's first production deploy, when the owner starts the
    release command by hand for the version on `main`, then it runs with the
    same keys and rules, and its run is recorded.
  - Given a project whose description names no release command, then its
    deploy is as before.
- Verified by: test
- Note: the release command's model calls are production calls. They count
  in production's share and against the daily cap of R-023, and each
  project caps its own run (owner, OQ-085 (b), option 1).
- Depends on: C-001 (the field `release`, agreed by its consumers).

**Telemetry in (G-2)**

### R-007: Metrics

- Requirement: The system shall accept metrics from any service and keep
  them in the store (D-029).
- Why: G-2.
- Acceptance:
  - Given a running service handling a request, when it records a metric,
    then the metric is readable in the store within 5 minutes (starting
    value).
- Verified by: test

### R-008: Logs

- Requirement: The system shall accept logs from any service and keep them
  in the store (D-011, D-029).
- Why: G-2.
- Acceptance:
  - Given a running service handling a request, when it writes a log line,
    then the line is readable in the store within 5 minutes (starting value).
- Verified by: test

### R-009: Application traces

- Requirement: The system shall accept application traces from any service
  and keep them in the store (D-012, D-029).
- Why: G-2.
- Acceptance:
  - Given a running service handling a request, when the request ends, then
    one trace of that request is readable in the store within 5 minutes
    (starting value).
  - Given a request that passes through two services, when both have sent
    their part, then the store shows one trace containing both parts.
- Verified by: test

### R-010: LLM traces

- Requirement: The system shall record every model call made through the
  client library as an LLM trace in the same pipeline and store as
  application traces (D-012, D-029).
- Why: G-2, and G-4: cost per call is computed by us (D-029).
- Acceptance:
  - Given a request during which a service calls a model, when the request
    ends, then the store shows the model call inside that request's trace.
  - Given a model call that was refused or failed, when the request ends,
    then an LLM trace of it exists all the same.
- Verified by: test

### R-051: What an LLM trace states

- Requirement: Every LLM trace shall state what is needed to compute the
  call's cost and outcome.
- Why: G-4, "the cost measured"; cost per call is computed by us (D-029).
- Acceptance:
  - Given any LLM trace, when it is read, then it states the label (none for
    an embedding request), the provider and model that answered, tokens in,
    tokens out, the usage counted against the provider's allowance, the duration, and whether the call succeeded, fell back, was refused or
    failed with a fault (amended 2026-12-03, S-4).
- Verified by: test
- Depends on: C-002.

### R-011: One pipeline, one store

- Requirement: The system shall offer exactly one way for a service to send
  telemetry, ending in exactly one store (D-029).
- Why: G-2, "through one pipeline to one store".
- Acceptance:
  - Given a service set up as C-002 describes, when it sends metrics, logs
    and traces, then all of them arrive in the same store with no second
    destination configured.
- Verified by: test
- Depends on: C-002 (not yet defined).

### R-012: Telemetry names its source

- Requirement: The system shall mark every piece of telemetry with the
  project, the service and the environment it came from.
- Why: G-2: telemetry from seven projects and two environments shares one
  store.
- Acceptance:
  - Given telemetry from two projects in the store, when it is filtered by
    project, service or environment, then only the matching telemetry is
    returned.
  - Given telemetry that arrives without a project, service or environment,
    when it is received, then it is rejected or marked as unattributed, and
    is never counted as another project's.
- Verified by: test
- Depends on: C-002.

### R-013: Sent at request time only

- Requirement: The system shall send telemetry only as the result of a
  request a service handled, never on a timer (D-029, D-041).
- Why: G-2 "at request time only", and G-4: Railway counts any outbound
  traffic, telemetry included, as activity that keeps a service awake
  (SQ-007).
- Acceptance:
  - Given a service that has finished a request, when 30 seconds have passed
    (starting value), then all telemetry of that request has been sent or,
    under R-014, dropped (amended 2026-12-03, S-3).
  - Given a service that finished its last request more than 30 seconds ago,
    when no further request arrives, then it sends no telemetry.
- Verified by: test

### R-014: A telemetry failure does not fail the request

- Requirement: The system shall let a service complete its request when
  telemetry cannot be delivered.
- Why: G-2. The store is a free plan with no availability promise (brief,
  non-goals: high availability).
- Acceptance:
  - Given the store is unreachable, when a service handles a request, then
    the request gets its normal answer.
  - Given the store is unreachable, when a service handles a request, then
    the request takes at most 1 second longer than with the store reachable
    (starting value).
  - Given telemetry of a request that the store has not accepted within 1
    second of the service starting to send it, when that second has
    passed, then that send is abandoned and never attempted again. The
    request's logs and traces are lost. Metrics are sent as running
    totals, so the totals a later request sends include what the abandoned
    send would have reported (amended 2026-12-03, S-3; amended 2026-12-04,
    S-7: the store refuses metrics sent as increments, OQ-040).
- Verified by: test

**Model access (G-3)**

### R-015: One gateway for every model call

- Requirement: The system shall route every model call made through the
  client library to the one gateway of its environment (D-003, D-025;
  amended 2026-12-03, S-1: one gateway per environment, so that production
  logging can be off at the gateway itself).
- Why: G-3.
- Acceptance:
  - Given a service using the client library, when it calls a model, then
    the call reaches a model provider only through the gateway.
  - Given the client library's configuration, when it is inspected, then it
    holds the address of its own environment's gateway and no model
    provider's address.
- Verified by: test
- Depends on: C-009 (not yet defined), OQ-027 (not yet confirmed that
  embedding requests and requests with images can pass through the gateway).

### R-016: Requests are labelled

- Requirement: The client library shall label each request simple, medium or
  hard using fixed rules, without calling a model (D-026).
- Why: G-3, "picks a free model from the request's label".
- Acceptance:
  - Given any request, when it is sent through the client library, then it
    carries exactly one of the three labels.
  - Given an embedding request, when it is sent, then it carries no label.
  - Given the same request sent twice, when it is labelled, then it gets the
    same label both times.
  - Given a request, when it is labelled, then no model call is made to
    produce the label.
- Verified by: test

### R-017: The label picks the model

- Requirement: The system shall answer a request with the model the model
  map names for its label, unless R-019, R-054 or R-055 applies (D-026,
  D-043). A labelled request asks its model not to reason before answering,
  where the model offers that choice, so that the requested output limit
  holds the answer (S-12; OQ-078). A labelled request is sent at
  temperature 0, so that the same request gets the same answer as far as
  the model allows (S-13; OQ-079).
- Why: G-3. The medium model reasons by default and spent a 400-token
  limit on reasoning, leaving no answer (OQ-078). Answers that vary from
  run to run make an eval result depend on chance (OQ-079).
- Acceptance:
  - Given the starting model map of D-043 and enough allowance, when a
    request labelled simple, medium or hard is sent, then it is answered by
    the model the map names for that label.
  - Given a labelled request for a JSON object of about 100 tokens with an
    output limit of 400 tokens, when the medium model answers it, then the
    answer is complete and parses as JSON (added 2026-12-07, S-12).
  - Given the same labelled request sent three times, when the simple or
    medium model or the fallback answers it, then the three answers are
    the same (added 2026-12-07, S-13; the hard model is not held to this,
    OQ-079).
  - Given a request with no label or an unknown label, when it is sent, then
    it is refused with an error that says so, and no model is called.
- Verified by: test
- Depends on: OQ-027 (label routing is not yet confirmed on a free account).

### R-018: The model map is configuration

- Requirement: The system shall take the model map and every provider limit
  from configuration.
- Why: G-3, and the brief's constraint that free tiers change without notice.
- Acceptance:
  - Given a change of the model for one label in configuration, when the
    change is applied, then requests with that label are answered by the new
    model with no change to any consuming project.
  - Given a change of a provider's limit in configuration, when the change
    is applied, then the new limit is the one enforced.
- Verified by: test

### R-019: Fall back when a quota is used up

- Requirement: The system shall answer a request without an image from the
  next provider in the decided order when the current provider's quota is
  used up: Cloudflare Workers AI, then OpenRouter's free models (D-042,
  D-043). The fallback model for every label is `recursive/flint-v1.1:free`,
  a free model that does not train on prompts, set in configuration (owner,
  OQ-058); SambaNova is not used (owner, OQ-028). The fallback model does
  not read images, so a request with an image has no fallback: R-055 says
  what happens to it (amended 2026-12-04, S-9).
- Why: G-3, "falls back when a quota is used up". No model call may cost
  money and no provider may train on prompts (R-033, R-045; owner,
  OQ-058); no free OpenRouter model that passes both and reads images was
  found on 2026-12-04 (OQ-058).
- Acceptance:
  - Given an environment has spent its share at the first provider, or that
    provider refuses for lack of quota, when a request without an image is
    sent from that environment, then it is answered by the second provider
    and the caller gets a normal answer (amended 2026-12-04, S-9).
  - Given a request with an image, when it is sent, then it is never sent
    to the fallback model, whatever its label and whatever share is left
    (added 2026-12-04, S-9).
  - Given a request answered by fallback, when its LLM trace is read, then
    it shows the fallback and the provider that answered.
- Verified by: test
- Depends on: OQ-027 (as R-017).

### R-020: No capacity is reported, not hidden

- Requirement: The system shall refuse a request with a distinct "no
  capacity" result when our limits allow it but no provider will answer
  it.
- Why: G-3 and G-4: past the allowance nothing may be bought (D-042).
- Acceptance:
  - Given a request within every limit of ours, when every provider refuses
    it, then the caller receives a result it can tell apart from a fault
    and from "limit reached", within
    5 seconds (starting value).
  - Given every provider refuses a request, when it is sent, then no paid
    model is called.
- Verified by: test

### R-021: The answer names its model

- Requirement: The system shall tell the caller which provider and model
  answered each request.
- Why: G-3. The model map is checked against eval results (D-043), and an
  eval's judge must come from a different model family than the model judged
  (SQ-009), so `evals` must know which model answered.
- Acceptance:
  - Given any answered request, when the caller reads the result, then it
    states the provider and model that produced it, including after a
    fallback.
- Verified by: test

### R-022: Per-visitor limit

- Requirement: The client library shall refuse a counted call caused by
  one visitor when it would begin that visitor's eleventh question of the
  day, counted across every demo, or when it would be the seventh counted
  call of one question (owner, OQ-013, OQ-019, OQ-031, OQ-053; amended
  2026-12-04, S-8).
- Why: G-3, "enforces a per-visitor limit". An agent makes about 4 to 5
  model calls for one question, so a limit of 10 calls gave a visitor
  about 2 questions a day (OQ-053).
- Acceptance:
  - Given a visitor with fewer than 10 questions today, when they ask a
    question, then its counted calls are answered, up to and including the
    sixth.
  - Given a question with 6 counted calls, when the service makes a
    seventh counted call for it, then that call is refused with a distinct
    "limit reached" result, no model is called, and the visitor's count of
    questions does not change.
  - Given a visitor who asked 10 questions today, when they ask another
    question, then its first counted call is refused with a distinct
    "limit reached" result and no model is called.
  - Given a visitor who asked 10 questions today, when one of those
    questions makes a further counted call within its 6, then that call is
    answered.
  - Given a visitor who asked 10 questions today, when another visitor
    asks a question, then its calls are answered.
  - Given a visitor who asked 10 questions on one day, when the next day
    begins, then their questions are answered again.
  - Given a visitor who asked 6 questions in one demo and 4 in another
    today, when they ask one more question in either demo, then it is
    refused.
  - Given a visitor's question in one demo with 6 counted calls, when
    another demo makes a counted call for the same visitor while handling
    another request, then that call is answered as a call of another
    question.
  - Given a counted call that is refused by a limit, refused by every
    provider or failed with a fault, when the visitor's counts are read,
    then that call does not count toward its question's 6 calls; and a
    question none of whose counted calls was answered does not count
    toward the visitor's 10.
  - Given a question still being handled at 00:00 UTC, when it makes a
    counted call after midnight, then that call is counted on the new day
    as the first call of a new question.
  - Given a visitor who asked 10 questions today, when they cause an
    embedding request, then it is not refused by this limit.
- Verified by: test
- Note: a question is one request a visitor makes to one demo; every
  counted call the demo's service makes while handling that request
  belongs to it, and to no other question. The client library tells
  questions apart by an identifier it makes itself, fresh and random for
  each question, so no two questions share one, in one demo or across
  demos, and a question's calls are never spread over two demos: a call
  another demo makes for the same visitor belongs to a question of that
  demo. A service that wrongly treats each counted call as a question of
  its own gives the visitor 10 counted calls a day, the limit as first
  approved; one that wrongly keeps one question across many requests
  gives the visitor at most 6 counted calls for all of them. Either
  mistake costs the visitor, never the allowance. One visitor may cause
  up to 60 counted calls a day; the daily cap of R-023 holds all visitors
  together (see its note). If giving back a refused or failed call cannot
  be recorded, the call stays counted: a visitor is over-counted, never
  under-counted. Visitors are told apart by network address, handled as
  R-053 says. Visitors behind one shared address share one limit. The
  gateway cannot enforce this limit: it applies one limit to all requests
  and never sees the visitor (Cloudflare's documentation, read
  2026-12-03).

### R-023: Daily cap

- Requirement: The system shall refuse production model calls once
  production has spent its share at every provider: 6,000 units on
  Cloudflare Workers AI (owner, OQ-013, OQ-014) and 30 requests on
  OpenRouter's free models (proposed here).
- Why: G-3, "enforces ... a daily cap".
- Acceptance:
  - Given production has share left at any provider that can answer the
    call, when a visitor causes a model call, then it is answered. For a
    request with an image only Workers AI can (R-055): with production's
    Workers AI share spent it is refused with "limit reached", though
    OpenRouter's share is left (amended 2026-12-04, S-9).
  - Given production has reached the daily cap, when a visitor causes
    a model call, then it is refused with a distinct "limit reached" result
    and no model is called.
  - Given the cap was reached on one day, when the next day begins, then
    calls are answered again.
- Verified by: test
- Note: what the cap buys, at the costs per question in SQ-009 (assumed,
  not measured): 6,000 units is about 48 hard, 158 medium or 660 simple
  calls a day, plus 30 on the fallback, which answers only requests
  without an image (S-9). A
  visitor may cause up to 60
  counted calls a day (R-022): at these costs one visitor using their full
  limit on hard calls could spend the whole share, about 2 to 3 could on
  medium calls, and about 11 on simple calls (amended 2026-12-04, S-8;
  with the limit of 10 calls
  first approved it was between about 5 and 16 visitors on hard or medium
  calls).

### R-024: Embeddings use one model

- Requirement: The system shall answer every embedding request with the one
  embedding model, `bge-m3` on Cloudflare Workers AI (D-028).
- Why: G-3: "every model call"; changing the model means rebuilding every
  index (D-028).
- Acceptance:
  - Given an embedding request through the client library, when it is
    answered, then the result names `bge-m3` as the model.
  - Given an embedding request when the allowance is used up, when it is
    sent, then it is refused as in R-020 and is never answered by a
    different embedding model.
- Verified by: test
- Depends on: OQ-027 (not yet confirmed that embedding requests can pass
  through the gateway).

### R-025: Development and production calls are told apart

- Requirement: The system shall count model usage separately for the
  development and the production set of keys.
- Why: G-3 and the brief's constraint on keys: free quotas are counted per
  account, not per key, so the split has to be ours (OQ-014).
- Acceptance:
  - Given calls made with development keys and calls made with production
    keys on the same day, when usage is read, then it shows one total for
    each.
- Verified by: test

### R-048: Development cannot use up what visitors need

- Requirement: The system shall refuse development calls beyond the
  development share of the day's allowance: 4,000 units on Cloudflare
  Workers AI and 20 requests on OpenRouter's free models (owner, OQ-014).
- Why: G-3; a test or eval run must not exhaust what visitors need (OQ-014).
- Acceptance:
  - Given development has spent its share at every provider, when another
    development call is sent, then it is refused with a
    distinct "limit reached" result.
  - Given development has spent its share at every provider, when a
    production call within the daily cap is sent, then it is answered.
- Verified by: test
- Note: eval runs, including the ones that gate a production deploy, count
  as development (owner, OQ-014).

### R-054: Only development may name a model

- Requirement: The system shall answer a request that names a specific
  model only when it is made with development keys and the model is on an
  allowed list kept in configuration (owner, OQ-021).
- Why: G-3. `evals` needs a judge from a different model family than the
  model judged (SQ-009) and repeatable runs; production must always go by
  label so the model map stays the one place that decides.
- Acceptance:
  - Given a development call naming a model on the allowed list, when it is
    sent, then that model answers.
  - Given a development call naming a model not on the list, when it is
    sent, then it is refused and no model is called.
  - Given a production call naming a model, when it is sent, then it is
    refused and no model is called.
  - Given a call naming a model, when it is sent, then it carries no label
    and R-016 and R-017 do not apply to it.
  - Given the allowed list, when it is checked, then every model on it is
    served by a provider in use (D-042) that does not train on prompts
    (R-045).
- Verified by: test

### R-055: A request with an image goes to a model that reads images

- Requirement: The system shall answer a request marked as containing an
  image with a model that reads images, whatever its label (D-043; owner,
  OQ-021).
- Why: G-3. An image is a property of a request beside its label; the
  labels stay simple, medium and hard (D-026).
- Acceptance:
  - Given a request with an image and any of the three labels, when it is
    answered, then the answering model is one the model map marks as
    reading images.
  - Given a request with an image, when the image model has no allowance
    left or refuses it, then the request is refused and is never sent to
    a model that cannot read images; there is no fallback for it. The
    refusal is "no capacity" as in R-020 when the image model refuses, and
    "limit reached" as in R-023 when the environment's share at Workers AI
    cannot cover it (amended 2026-12-04, S-9).
- Verified by: test
- Depends on: OQ-027 (not yet confirmed that requests with images can pass
  through the gateway).

### R-056: Counts outlast a sleeping service

- Requirement: The system shall keep the daily counts in the count store,
  outside Railway, so that a limit holds whichever service, CI run or
  machine makes the call (owner, OQ-030).
- Why: G-3 and G-4. Railway services sleep and may hold no state (D-041),
  so a count kept in a service would reset each time it sleeps.
- Acceptance:
  - Given a visitor who asked 4 questions today, when the service that
    answered them has slept and woken, then the visitor's count is still 4
    (amended 2026-12-04, S-8).
  - Given development usage recorded by a CI run, when a call is made from
    the owner's machine on the same day, then it is counted against the same
    development share.
  - Given the count store cannot be reached, when a production call is
    sent, then it is refused with "no capacity", never answered uncounted
    (proposed here).
  - Given the count store, when everything in it is listed, then it holds
    only counts, the hashes and salts of R-053, the random identifiers of
    the day's questions, the limits in force, and the records of R-030
    with the figures collected for them (amended 2026-12-03, S-2; the
    identifiers of questions added 2026-12-04, S-8).
- Verified by: test

**Budget (G-4)**

### R-026: Railway services sleep when idle

- Requirement: The system shall deploy every Railway service so that it
  sleeps when idle (D-041).
- Why: G-4, "under the Railway rules".
- Acceptance:
  - Given any service deployed to Railway, when its settings are read, then
    sleeping when idle is on.
  - Given a Railway service receiving no requests, when the provider's idle
    period has passed (5 to 10 minutes, Railway's documentation read
    2026-12-03), then the service is asleep.
- Verified by: test

### R-050: No always-on service on Railway

- Requirement: The system shall refuse to deploy a Railway service that is
  described as always on (D-041).
- Why: G-4, "under the Railway rules".
- Acceptance:
  - Given a project description that asks for an always-on Railway service,
    when its deploy runs, then nothing is deployed and the run names the
    rule.
- Verified by: test
- Depends on: C-001.

### R-027: Nothing stateful on Railway

- Requirement: The system shall refuse to deploy to Railway anything that
  keeps state there: a database, a stored volume or a telemetry stack
  (D-041).
- Why: G-4, "under the Railway rules".
- Acceptance:
  - Given a project description that asks for a database or stored volume on
    Railway, when its deploy runs, then nothing is deployed and the run
    names the rule.
  - Given the list of everything running on the Railway account, when it is
    read, then it holds no database, no stored volume and no telemetry
    store.
- Verified by: test

### R-028: Every Railway service states a memory budget

- Requirement: The system shall refuse to deploy a Railway service whose
  project description states no memory budget (D-041).
- Why: G-4, "under the Railway rules".
- Acceptance:
  - Given a description for a Railway service with no memory budget, when
    its deploy runs, then nothing is deployed and the run says the budget is
    missing.
- Verified by: test
- Depends on: C-001.

### R-029: Memory use is measured

- Requirement: The system shall measure each Railway service's memory use
  (D-041).
- Why: G-4, "the cost measured, not assumed".
- Acceptance:
  - Given a Railway service that has handled requests, when its telemetry is
    read, then its highest memory use over the period is available.
- Verified by: test

- Note: publishing the figure belongs to G-6, a later slice (owner, OQ-029).

### R-049: A service over its memory budget is reported

- Requirement: The system shall report any Railway service whose measured
  memory use exceeds its memory budget (D-041).
- Why: G-4, "under the Railway rules".
- Acceptance:
  - Given a Railway service whose highest memory use in a month exceeds its
    budget, when the monthly cost record (R-030) is produced, then the
    record names the service, the budget and the measured figure.
- Verified by: test

### R-030: Monthly cost record

- Requirement: The system shall produce, for each calendar month, a record
  of the actual cost of each provider, taken from the provider's own usage
  figures.
- Why: G-4, "the cost measured, not assumed".
- Acceptance:
  - Given a finished calendar month, when the record is produced, then it
    lists every provider in use, what it charged in USD, and the total, and
    it is kept in the count store beyond the telemetry store's 14 days.
  - Given a provider whose usage figure could not be read, when the record
    is produced, then that provider is shown as "not measured", never as
    zero.
- Verified by: test
- Note: publishing the record and keeping its history on the site belong to
  G-6.

### R-031: Spending alert on Railway

- Requirement: The system shall have an alert set on the Railway account
  that warns the owner at 5 USD of usage in a month (D-041; owner, OQ-017).
- Why: G-4.
- Acceptance:
  - Given the Railway account, when its usage settings are read, then an
    alert at 5 USD is present.
  - Given the alert's settings, when they are read, then the owner is the
    one notified when it is reached.
- Verified by: test
- Note: 5 USD of usage is the whole included credit, so this alert tells the
  owner the credit is gone, not that it is about to be. An earlier alert,
  for example at 4 USD, would be a change to the owner's answer.

### R-052: Hard stop on Railway

- Requirement: The system shall have a hard limit of 10 USD of usage a month
  set on the Railway account, at which Railway takes every service offline
  (owner, OQ-017).
- Why: G-4. D-041 asked for a hard cap of 5 USD; Railway's smallest hard
  limit is 10 USD (its documentation, read 2026-12-03), so 10 USD is the
  backstop behind the alert of R-031.
- Acceptance:
  - Given the Railway account, when its usage settings are read, then a hard
    limit of 10 USD is present.
- Verified by: test
- Note: a month that reaches the hard limit has broken R-032 and R-034. The
  limit only stops it from going further.

**Databases (G-12)**

Added 2026-12-06, S-10. The provider is Neon (owner, OQ-067; D-002 and
D-054 as amended). The owner confirmed on 2026-12-06 that Neon stands; the
hours a database may run each month are a risk to be met, not a question
about the provider (OQ-068 (k); corrected 2026-12-06).

### R-057: A database in each environment

- Requirement: The system shall give a project that asks for one a
  Postgres database with vector search in development, and a separate one
  in production (D-054; owner, OQ-067).
- Why: G-12.
- Acceptance:
  - Given a project's keys for an environment, when it connects, then it
    can keep a row with a vector of 1,024 numbers and get back the rows
    nearest to a given vector, in order of distance.
  - Given a project's development keys, when they are used against the
    production database, then the connection is refused; and the same the
    other way round.
  - Given two projects with a database, when one connects with its own
    keys, then it can neither read nor change the other's tables.
- Verified by: test

### R-058: A serving role and a writer role

- Requirement: The system shall give a project two roles in each
  environment: a writer role, which creates and changes the project's
  tables and their content, and a serving role, which can do with the
  project's tables only what the writer role has allowed it, and can never
  create, alter or drop a table. Neither is an administrator of the
  database.
- Why: G-12. A service that faces the internet holds a key that cannot
  remove or reshape the data (requested by `ask-boris`, its P-010 (h)).
- Acceptance:
  - Given the serving role, when it tries to create, alter or drop a
    table, or to read a table it was not allowed, then the database
    refuses.
  - Given the writer role, when it tries to create a role, create a
    database or change another project's tables, then the database
    refuses.
  - Given a deployed service on Railway, when the key names it is given
    are read, then the writer role's key is not among them.
- Verified by: test

### R-059: Connection details are keys

- Requirement: The system shall hand a project its connection details only
  as keys: named in the project's description (R-001), listed in the key
  record (R-041), one set for development and one for production (R-039),
  and present in no file of the repository (R-040).
- Why: G-12, "receives its connection details as keys".
- Acceptance:
  - Given a project description that names a database key, when the key
    record is read, then it lists that key for the environments the
    project runs in.
  - Given a deploy of a project whose description names a database key
    the host does not hold, when the deploy runs, then it is blocked and
    the run names the key (R-006).
- Verified by: test

### R-060: A real database for a project's tests, without a key

- Requirement: The system shall let a project's test run in the gate use a
  Postgres with vector search that exists only for that run, holds no
  key of any environment, and is of the same major version, with the same
  vector extension, as the hosted databases.
- Why: G-12 and G-1: queries and migrations cannot be proven against a
  stand-in, and a pull request must reach no key (R-040; requested by
  `ask-boris`, its OQ-040).
- Acceptance:
  - Given a project that asks for it, when its tests run on a pull
    request, then they can connect, create tables with a vector column
    and search them, and the job reads no secret.
  - Given the run has ended, when a later run starts, then nothing of the
    earlier run's data is there.
- Verified by: test

### R-061: The databases cost nothing, and their use is measured

- Requirement: The system shall keep each database within its provider's
  free plan, and shall record each month how much of the plan's storage
  and running time each database used.
- Why: G-12, "at a cost of 0"; G-4 (D-044).
- Acceptance:
  - Given the monthly cost record (R-030), when it is read, then it holds,
    for each database, the storage used and the running time used, each
    beside the plan's limit, and a cost of 0.
  - Given a database that has used more than half of either limit
    (starting value), when the record is made, then it says so.
  - Given a day on which a database's running time so far this month
    would, at the same pace, pass the plan's limit before the month ends,
    when that day's reading is made, then the owner is warned that day.
    The reading itself does not wake the database.
  - Given a database that has used all of its running time, when a
    project connects, then it is refused until the next month, and nothing
    is bought.
  - Given nothing a project asked for, when a week passes, then platform
    itself has made no connection to a database on a schedule.
- Verified by: test, and by the owner's reading where the provider offers
  no API (D-058)

### R-062: A database does not keep a service awake

- Requirement: The system shall provide the database so that a Railway
  service which opens its connection inside a request and closes it before
  the request ends still sleeps when idle (R-026).
- Why: G-12 and G-4. Railway counts a database connection as activity
  (SQ-007).
- Acceptance:
  - Given a deployed service that has answered a request using the
    database, when no request arrives for the idle period of R-026, then
    the service is asleep.
  - Given a sleeping service and a database that has itself gone idle,
    when a request arrives, then it is answered; the time this takes is
    measured and recorded.
- Verified by: test on the deployed sample service

### R-084: A project's data is purged daily in production

- Requirement: The system shall run, once a day, the purge command a
  project has agreed with platform under C-011 (C011-23), against the
  project's production database with its production writer key, and
  shall report a run that failed, whatever the project's traffic that day
  (added 2026-12-09, S-18).
- Why: G-12. A project that promises to delete what it keeps after a time
  (`ask-boris`'s question log, 14 days, D-049 as amended) cannot rely on
  its own traffic to do it, and must not connect on a schedule of its own
  (C011-12; OQ-092).
- Acceptance:
  - Given a project with an agreed purge command and its switch on, when
    a day passes, then the command runs once, as it is on `main`, with
    `PLATFORM_ENVIRONMENT=production` and the writer address under
    `DATABASE_WRITER_URL`, and with no other key.
  - Given the command exits with anything but 0, or does not finish within
    the job's time, then the run fails and the owner is told as for the
    other daily jobs.
  - Given a run, when its log is read, then it holds no address and no
    key; what the command prints is shown as it printed it.
  - Given the switch is off, or the run is not on `main`, then the command
    does not run and no key is read.
  - Given a pull request, then nothing of this job runs and no key is read
    (R-040).
- Verified by: test (the workflow's checks), and the first run on `main`
- Depends on: C-011 version 1.1; `ask-boris` T-22 on `main` and a release
  that has created its table.

Starting values and points proposed with S-10: "more than half" in R-061
is a starting value; 1,024 numbers in R-057 is the size of the embedding
model of R-024; a project has two roles, not three; backups are out of
scope, so a project must be able to rebuild what it keeps or accept its
loss.

Added 2026-12-08, S-14, for stage 2 (OQ-080, OQ-081). Nothing below
describes the home server itself; what the cluster needs from it is
stated as capacity (brief, non-goals). R-077 to R-079 depend on C-008 and
are built only once it exists (rule 2, D-069).

### R-063: One cluster that recovers on its own

- Requirement: The system shall run a single-node k3s cluster on the home
  server (D-002) that, after the server restarts for any reason, returns
  to its declared state without anyone acting.
- Why: G-8. The server is meant to run all the time, best effort, and no
  one is at hand when it restarts (owner, 2026-12-08).
- Acceptance:
  - Given the cluster at its declared state, when the server is restarted,
    then within 10 minutes of the server being up (starting value) every
    workload is running and the health address reports ready.
  - Given the cluster, when its nodes are listed, then there is one, and
    it is ready.
- Verified by: drill, once during setup and after any change to how the
  cluster starts; recorded in CHANGELOG.md

### R-064: What runs is what `main` says

- Requirement: The system shall apply to the cluster what the repository's
  `main` branch declares, by Argo CD running on the cluster (D-030): a
  merged change is applied, a change made on the cluster by hand is
  undone, and a thing removed from the declaration is removed from the
  cluster. The only steps outside this are the bootstrap steps the design
  lists.
- Why: G-8, "a change reaches the cluster only by being merged, and
  nothing is changed on the cluster by hand".
- Acceptance:
  - Given a change merged to `main` that touches the declared state, when
    10 minutes pass (starting value), then the cluster runs it, with no
    command run by anyone.
  - Given a workload changed by hand on the cluster, when 10 minutes pass,
    then it is back to its declared state.
  - Given a workload removed from the declared state, when 10 minutes
    pass, then it no longer runs.
  - Given a commit on any branch other than `main`, then nothing of it
    reaches the cluster.
- Verified by: test on the cluster

### R-065: The declared state is checked before it is merged

- Requirement: The system shall check every change to the declared state
  in the gate before it can be merged (D-033): that it can be applied,
  that every workload states its memory request and limit, and that every
  image is named by a fixed version, never a moving tag.
- Why: G-8 and R-064: what is merged is applied with no one watching, so
  it is checked first. R-069 needs every limit stated.
- Acceptance:
  - Given a pull request whose declared state cannot be applied, or that
    has a workload with no memory limit, or an image named `latest` or
    with no tag, when the gate runs, then it fails and names the file and
    the reason, and the pull request cannot be merged.
  - Given a pull request that changes nothing under the declared state,
    when the gate runs, then this check is skipped and does not fail.
- Verified by: test

### R-066: Keys are sealed in the repository

- Requirement: The system shall keep every key the cluster uses in the
  repository only as a sealed secret (D-030), so that no key appears in
  any file in readable form (R-040).
- Why: G-8, "its secrets are kept sealed in the repository".
- Acceptance:
  - Given the repository, when the key scans of R-040 run, then they find
    no key, sealed secrets included.
  - Given a sealed secret, when it is applied to a cluster that does not
    hold the sealing key, then it is not turned into a key.
- Verified by: test

### R-067: The sealing key is backed up, and a restore works

- Requirement: The system shall have the sealing key backed up outside the
  cluster and outside the repository, kept by the owner (D-030), and a
  restore from that backup shall have been shown to work.
- Why: G-8. Without the key, every sealed secret must be made again by
  the owner.
- Acceptance:
  - Given the backup, when it is restored to a newly installed cluster,
    then the sealed secrets of the repository become keys again.
  - Given the key record (R-041), when it is read, then it says that a
    backup exists and the date it was made, and nothing about where it is
    kept (amended 2026-12-09, S-17, OQ-089).
- Verified by: drill, once during setup (R-068); recorded in CHANGELOG.md

### R-068: The cluster can be rebuilt from the repository

- Requirement: The system shall let a cluster that is wiped be rebuilt to
  its declared state from the repository, the sealing key's backup and
  the owner steps the design lists, and nothing else.
- Why: G-8, "documented well enough that another engineer can follow the
  decisions"; nothing on the cluster is backed up except the sealing key.
- Acceptance:
  - Given a wiped cluster, when the written steps are followed, then the
    cluster reaches its declared state, its sealed secrets work, and the
    health address reports ready; the time taken is recorded.
  - Given the steps, when they are read, then each step that needs the
    owner's own hands is marked as such.
- Verified by: drill, once during setup; recorded in CHANGELOG.md

### R-069: The cluster stays within its capacity

- Requirement: The system shall keep the sum of the memory limits of every
  workload on the cluster, its own system workloads included, at or below
  8 GiB, and the cluster's data on disk at or below 100 GiB (starting
  values, owner, 2026-12-08; memory lowered from 10 GiB on 2026-12-09,
  S-17, OQ-091). Before the cluster is installed, the home
  server shall have at least that much memory and disk free.
- Why: G-8. The cluster shares the home server with the system that runs
  it, and the brief states capacity as requirements (SQ-014).
- Acceptance:
  - Given the declared state, when the gate runs, then it adds up the
    memory limits and fails if the sum is above 8 GiB.
  - Given the setup, when it begins, then free memory and disk are checked
    against these values, and only whether each fits is recorded ("fits"
    or "short"), never the figures measured.
  - Given the running cluster, when each week passes, then its highest
    memory use and its disk use are recorded beside the limits.
- Verified by: test (the sum), check during setup, monitoring

### R-070: The cluster's telemetry goes to the one store

- Requirement: The system shall send the cluster's metrics, its workloads'
  logs and its services' traces to the same store as stage 1, through
  Grafana Alloy on the cluster (D-029), each labelled with its source as
  R-012 requires, and keep no telemetry store on the cluster.
- Why: G-8, "it sends metrics, logs and traces to the same telemetry store
  as stage 1"; the brief's non-goal of a second store.
- Acceptance:
  - Given the running cluster, when the store is queried, then the node's
    and every workload's memory and CPU use, and every workload's logs,
    are there within 5 minutes (starting value), labelled with the
    cluster and the workload.
  - Given the store cannot be reached, when a workload serves a request,
    then the request is not failed for it (as R-014).
  - Given a month that includes the cluster, when its usage is recorded,
    then it is within R-038's ceilings, which are measured against the
    free plan, not a trial.
  - Given the cluster, when the logs kept on the node are measured, then
    they take at most 2 GiB (starting value).
- Verified by: test, monitoring

### R-071: Reached only through the tunnel

- Requirement: The system shall make the cluster's public addresses
  reachable from the internet only through the tunnel, run inside the
  cluster (D-035), so that no port is opened on the home network for the
  cluster.
- Why: G-8, "reached from the internet through a Cloudflare Tunnel ...
  which opens no port on the home network".
- Acceptance:
  - Given the tunnel running, when a public address is requested over
    HTTPS from outside the home network, then the service behind it
    answers.
  - Given the tunnel stopped, when the same address is requested, then it
    does not reach the service: there is no other way in.
- Verified by: test

### R-072: Only declared public addresses, and nothing for administration

- Requirement: The system shall publish through the tunnel only the public
  addresses the repository declares, each leading to one named service.
  The cluster's API, Argo CD's interface and the home server's own login
  shall never be reachable from the internet (D-035).
- Why: G-8. A demo is public; the means to change the cluster is not.
- Acceptance:
  - Given the tunnel's configuration as running, when it is compared with
    the repository, then they list the same addresses and services.
  - Given the internet, when the cluster's API or Argo CD's interface is
    requested by any public address, then neither answers.
- Verified by: test

### R-073: The DNS move keeps the site and the mail working

- Requirement: The system shall have the domain's DNS on Cloudflare
  (D-035), moved by the owner at the registrar, with every record the
  domain had before the move still in force after it, and the domain's
  mail still delivered (owner, 2026-12-08).
- Why: G-8, "the domain's DNS moves to Cloudflare ... with the site kept up
  during the move".
- Acceptance:
  - Given the records read before the move, when the records are read
    after it, then every one of them is there, with the same values for
    the site, plus the tunnel's addresses.
  - Given the move, when it is complete, then the site's address and its
    `www` address answer as before, and the site's own uptime check
    (D-032) records no outage caused by the move.
  - Given a test message sent to the domain's mail address after the move,
    then it arrives where it arrived before.
- Verified by: check by the owner and platform, once; recorded in
  CHANGELOG.md

### R-074: A health address for the site

- Requirement: The system shall serve a health address through the tunnel
  that says, for each demo on the cluster, whether it can be used, in the
  form C-013 states, so the site can show a demo as offline with a
  recorded demo in its place (D-036).
- Why: G-11.
- Acceptance:
  - Given the server on and a demo ready, when the health address is
    requested, then it answers within 2 seconds (starting value) that the
    demo is ready.
  - Given the server on and a demo not ready, then it answers that the
    demo is not ready.
  - Given the server off or the tunnel down, when the health address is
    requested, then the request fails or times out within 5 seconds
    (starting value); C-013 says the site treats that as offline.
  - Given the answer, when it is read, then it holds only the fields
    C-013 names: nothing about the home server, its load or its address.
  - Given the site's pages, when they request the health address from a
    visitor's browser, then the answer is allowed to be read there
    (proposed here; to be agreed with `site` in C-013).
- Verified by: test

### R-075: Reachability is measured, and the owner is told

- Requirement: The system shall check the health address from outside the
  home network every 15 minutes (starting value), keep each result, and
  tell the owner when two checks in a row find it unreachable.
- Why: G-11 and G-6: the server is best effort, so how often it is
  reachable is measured rather than promised, and the result is published
  as its uptime when G-6 is built.
- Acceptance:
  - Given a month, when its results are read, then the share of checks
    that found the health address reachable is computed.
  - Given two failed checks in a row, then the owner is told the same
    hour, by a means that needs no new account.
  - Given the check, when it runs, then it does not wake or keep awake any
    Railway service (R-026).
- Verified by: test, monitoring

### R-076: A sample service proves the path

- Requirement: Until the Odoo demo runs, the system shall run a sample
  service on the cluster that takes the whole path: declared in the
  repository, its image built by the gate from a commit on `main` whose
  tests passed, applied by R-064, reached at a public address through the
  tunnel, and sending telemetry to the store.
- Why: G-9, "until then a sample service proves the path from a merged
  change to a visitor".
- Acceptance:
  - Given a change to the sample service merged to `main`, when its gate
    has passed, then within 30 minutes (starting value) its public address
    serves the new version, with no command run by anyone.
  - Given a request to it, when the store is queried, then its trace is
    there, labelled with the service and the cluster.
  - Given a change whose tests fail, then no image is built from it and
    the cluster keeps the earlier version.
- Verified by: test

### R-077: The Odoo demo from its definition

- Depends on: C-008, which has no file yet.
- Requirement: The system shall run one Odoo instance on the cluster at
  the version, with the modules and the seed data that C-008 states, and
  shall run its reset job as C-008 states (D-015).
- Why: G-9.
- Acceptance:
  - Given C-008, when the running instance is read, then its version and
    modules are the ones C-008 states.
  - Given the reset job, when it runs, then each database is back to its
    seeded state.
  - Given a change to C-008 merged to `main`, then the cluster follows it
    by R-064.
- Verified by: test

### R-078: One Odoo database per project

- Depends on: C-008.
- Requirement: The system shall give `odoo-copilot` and `doc-intake` each
  their own database in the Odoo instance (D-004), so that what one
  creates is never seen by the other.
- Why: G-9, "so doc-intake drafts stay out of odoo-copilot's evals".
- Acceptance:
  - Given a record created in one project's database, when the other's is
    searched, then the record is not there.
- Verified by: test

### R-079: The Odoo data is rebuilt, not backed up, and its manager is never public

- Depends on: C-008.
- Requirement: The system shall keep the Odoo instance's data on the
  cluster only, with no backup, and rebuild it from its definition when it
  is lost. Odoo's database manager and anything C-008 does not name shall
  not be reachable through the tunnel.
- Why: G-9 and the brief's non-goal "backups of the Odoo demo's data".
- Acceptance:
  - Given the Odoo data deleted, when the reset job runs, then the
    databases are back in their seeded state.
  - Given the internet, when Odoo's database manager is requested at any
    public address, then it does not answer.
- Verified by: test

Starting values and points proposed with S-14, approved with it on
2026-12-08. Starting values: 10 minutes for R-063 and R-064; 10 GiB (8 GiB since S-17) and 100 GiB for
R-069 (the owner's choice); 5 minutes and 2 GiB for R-070; 2 and 5
seconds for R-074; every 15 minutes and two failures for R-075; 30
minutes for R-076.

Proposed here: the cluster checks its own declared state in the gate
(R-065); the gate scans for private network addresses (R-082); the
health address can be read from a visitor's browser (R-074), to be
agreed with `site`; the owner is told of an outage by a means that needs
no new account (R-075).

## Quality requirements

### R-032: Total monthly cost

- Requirement: The total charged by all providers shall be at most 5 USD in
  any calendar month, the Railway plan's fee of 5 USD included, measured by
  the monthly cost record (R-030) (D-020; owner, OQ-015).
- Why: G-4, "within 0 to 5 USD a month".
- Acceptance: the record of R-030 shows a total of 5.00 USD or less for the
  month, and 0.00 USD for every provider other than Railway. A month above
  it is reported to the owner in that record. The domain's yearly fee is
  not counted.
- Verified by: monitoring

### R-033: Model spend

- Requirement: Spend on model calls and embeddings shall be 0 USD in any
  calendar month, measured from each model provider's own billing figures
  (D-042).
- Why: G-4; model spend stays at zero (D-042).
- Acceptance: the record of R-030 shows 0.00 USD for every model provider.
- Verified by: monitoring

### R-034: Railway usage within the included credit

- Requirement: Railway usage shall be at most 5 USD in any calendar month,
  measured from Railway's own usage figure (D-041, SQ-007).
- Why: G-4, "under the Railway rules".
- Acceptance: the record of R-030 shows Railway usage, apart from the plan
  fee, of 5.00 USD or less.
- Verified by: monitoring

### R-035: Total Railway memory budget

- Requirement: The memory budgets of all Railway services together shall be
  at most 0.5 GB, measured by adding the budgets stated in the project
  descriptions (SQ-007: the credit pays for about 0.5 GB of always-on
  memory).
- Why: G-4, "under the Railway rules".
- Acceptance: given a deploy that would take the sum above 0.5 GB, when it
  runs, then nothing is deployed and the run shows the sum.
- Verified by: test
- Depends on: C-001; OQ-002 (whether the workloads fit; not measurable
  before something runs). The ceiling is a starting value and a simple guard,
  not a guarantee: processor time is charged too (20 USD per vCPU-month,
  SQ-007), so staying inside the credit (R-034) also needs the services to
  sleep (R-026).

### R-036: Daily model allowance

- Requirement: Usage shall stay within the free daily allowance of each
  model provider, measured from the LLM traces and checked against the
  provider's own figure: 10,000 units a day on Cloudflare Workers AI and 50
  requests a day on OpenRouter's free models (SQ-009).
- Why: G-3 and G-4: past the allowance requests fail or would have to be paid for.
- Acceptance: given a day's LLM traces, when usage per provider is summed,
  then it is at most the allowance and within 5 percent of the provider's
  own figure for that day (starting value), so that our count can be trusted
  to trigger R-019, R-020 and R-023 before the provider refuses.
- Verified by: monitoring
- Note: both numbers are provider limits and live in configuration (R-018).
- Note: the two shares add up to the whole allowance, so when our count runs
  below the provider's, the provider refuses first and R-019 or R-020
  applies. No headroom is kept; whether to keep some is the owner's call.

### R-037: CI usage

- Requirement: CI shall stay within GitHub's free monthly allowance, about
  2,000 minutes on the standard runner (SQ-007), measured from GitHub's own
  usage figure.
- Why: G-1 and G-4: the gate runs on CI, which must stay free.
- Acceptance: the record of R-030 shows the month's CI minutes, and 0.00 USD
  charged for them.
- Verified by: monitoring

### R-038: Telemetry volume within the free plan

- Requirement: Telemetry sent to the store shall stay within half of the
  store's free plan in any calendar month: 5,000 active metric series, 25 GB
  of logs and 25 GB of traces, measured from the store's own usage figures
  (D-029; owner, OQ-022).
- Why: G-2 and G-4: the store must stay free.
- Acceptance: the record of R-030 shows the month's telemetry usage beside
  these ceilings, and 0.00 USD charged.
- Verified by: monitoring

- Note: the plan's limits are 10,000 series, 50 GB and 50 GB (Grafana's
  pricing page, read 2026-12-03). The provider does not say what happens
  above them, so our ceiling is set at half.

### R-080: Stage 2 costs nothing

- Requirement: Everything stage 2 uses from a provider, Cloudflare's tunnel
  and DNS, the store, the place images are kept, shall cost 0 USD in any
  month (D-020). The home server's electricity is not counted (owner,
  2026-12-08).
- Why: G-4 and the brief's constraint "stage 2 adds no paid service".
- Acceptance: the record of R-030 lists each provider stage 2 uses, at
  0.00 USD. A provider that asks for a card before it gives its free plan
  is put to the owner before it is used, and no card is entered by a
  session.
- Verified by: monitoring

## Safety and data requirements

### R-039: Two sets of keys

- Requirement: The system shall hold, for every provider, one set of keys
  for development and a separate set for production (brief, constraints).
  A provider whose services exist only in production has production keys
  only, and the key record names it as such (amended 2026-12-03, S-6:
  development is never deployed, OQ-016, so the hosts Railway and Vercel
  have no development keys). A provider nothing of which runs in
  production yet has development keys only until its production keys are
  made, and the key record names it as such; until then no project that
  needs a key of that provider is deployed to production (amended
  2026-12-06, S-11: the databases' production keys are made at go-live,
  OQ-070, OQ-071).
- Why: G-1 to G-4; the owner's stated rule of 2026-12-03.
- Acceptance:
  - Given any provider in use that the key record does not name as
    production-only, when the key record (R-041) is read, then it lists at
    least one development key and one production key, and no key listed
    under both.
  - Given a provider the key record names as production-only, when the key
    record is read, then it lists no development key for that provider
    (amended 2026-12-03, S-6).
  - Given a provider the key record names as having no production keys
    yet, when the key record is read, then it lists at least one
    development key and no production key for that provider; and when a
    project that needs a key of that provider would be deployed to
    production, then the deploy is blocked and the run names the key
    (added 2026-12-06, S-11).
  - Given a development key, when it is used from the production
    environment, then the deploy or the call is refused.
- Verified by: test

### R-040: No key in the repository

- Requirement: The system shall block any change that contains a key from
  being merged into `main` (brief, constraints).
- Why: G-1: the deploy path starts from Git; the brief's constraint that no
  key is ever committed.
- Acceptance:
  - Given a change that contains a string in the form of a provider key,
    when it is proposed for `main`, then the merge is blocked and the run
    names the file and line, never the value.
  - Given the whole history of the repository, when it is scanned, then no
    key is found.
- Verified by: test

### R-041: Keys are replaced before production

- Requirement: The system shall block a production deploy while any
  production key is one that was used in building or testing (brief,
  constraints).
- Why: G-1, and the brief's constraint that keys are replaced before
  production.
- Acceptance:
  - Given a record of every key by name, provider, environment, creation
    date and whether it was ever used in building or testing, never its
    value, when a production deploy would start and a production key is
    marked as used in building or testing, then nothing is deployed.
  - Given a production key that is absent from the record, when a production
    deploy would start, then nothing is deployed.
- Verified by: test
- Note: creating, replacing and storing keys is done by the owner. The
  platform only keeps the record and checks it.

### R-042: No key in telemetry

- Requirement: The system shall keep keys out of metrics, logs and traces.
- Why: G-2 with the brief's constraint on keys; `incident-agent` will later
  read the store (G-5).
- Acceptance:
  - Given a service that handles a request using a key, when its telemetry
    for that request is read, then the key's value appears nowhere in it.
- Verified by: test

### R-043: Model provider keys stay in the gateway

- Requirement: The system shall hold the model providers' keys only in the
  gateway, so that no consuming service holds one (D-025, SQ-009).
- Why: G-3: a service that holds a provider key can bypass the gateway, its
  limits and its traces.
- Acceptance:
  - Given any deployed consuming service, when the keys it holds are listed
    by name, then none is a model provider's key.
- Verified by: test
- Depends on: OQ-027 (not yet confirmed that a service can reach the gateway
  without holding a token that also grants direct access to Workers AI).

### R-044: Public demos do not depend on Google Gemini

- Requirement: The system shall not use Google Gemini, or any model served
  through Google AI Studio, to answer any request in the production
  environment (D-027; owner, OQ-024).
- Why: G-3, and the brief's constraint; Gemini's free tier trains on what is sent and
  may not be offered to users in the EEA, the UK or Switzerland.
- Acceptance:
  - Given the production model map and fallback list, when they are checked,
    then no entry is a Gemini model or served through Google AI Studio.
  - Given all production LLM traces of a day, when the answering models are
    listed, then none is a Gemini model or served through Google AI Studio.
- Verified by: test

### R-045: No provider that trains on prompts

- Requirement: The system shall answer requests only from providers that do
  not train on what is sent (D-043).
- Why: G-3; D-043 turns off routing to providers that train on prompts.
- Acceptance:
  - Given the fallback configuration, when it is checked, then routing to
    providers that train on prompts is off.
  - Given all LLM traces of a day, when the answering providers are listed,
    then none is on the list of providers that train on prompts (SQ-009).
- Verified by: test

### R-046: Production prompt and answer text is not stored

- Requirement: The system shall keep the text of prompts and answers from
  production out of telemetry and out of the gateway's own storage (owner,
  OQ-020).
- Why: G-2 and G-3. Visitors are not identified and can type anything,
  including personal data; the gateway stores inputs and outputs when its
  logging is on, which is its default (SQ-009; Cloudflare's documentation,
  read 2026-12-03).
- Acceptance:
  - Given a production model call with a known marker text in the prompt,
    when the telemetry and the gateway's stored records are searched, then
    the marker is not found.
  - Given the gateway's configuration for production, when it is read, then
    its logging of requests and answers is off.
- Verified by: test
- Depends on: OQ-027 (logging is to be off on the production gateway; not
  yet confirmed on a real account).
- Note: development and eval runs use only synthetic data or material the
  owner has already published (D-049 as amended on 2026-12-04; C009-29)
  and may store this text, so that answers can be debugged.

### R-047: No client or employer data

- Requirement: The system shall hold no client or employer code, data or
  schemas; data used for testing the platform is synthetic (root CLAUDE.md,
  rule 6).
- Why: G-1 to G-4, and the brief's constraint.
- Acceptance:
  - Given every data file and fixture in `platform/`, when the check runs,
    then each one is listed in a register that states it is synthetic and
    how it was made, and an unlisted file fails the check.
- Verified by: test. The test proves every file was declared, not that the
  declaration is true; that part rests on review at each gate.

### R-053: A visitor's network address is not kept

- Requirement: The system shall keep, for the per-visitor limit, only a
  salted hash of a visitor's network address, for at most one day, and
  never in telemetry (owner, OQ-019).
- Why: G-3. A network address is personal data, and visitors are not
  identified (brief, non-goals).
- Acceptance:
  - Given a visitor who caused a model call, when everything the platform
    stored about that call is searched, then the visitor's network address
    is not found.
  - Given a visitor's last call was more than one day ago, when the stored
    counts are read, then no entry for that visitor remains.
  - Given the telemetry of a request, when it is read, then it contains
    neither the address nor its hash.
  - Given the same visitor on two different days, when the stored hashes of
    both days are compared, then they differ, and the salt of a past day no
    longer exists (proposed here: without it the hash of an address can be
    reversed by trying every address).
- Verified by: test

### R-081: The cluster's keys

- Requirement: The cluster shall hold development keys until go-live and
  production keys after it, each listed in the key record (R-041) with
  the environment it belongs to; its keys are replaced in the go-live
  rotation with the rest (R-041; owner, 2026-12-08).
- Why: G-8 and R-039.
- Acceptance:
  - Given the key record, when it is read before go-live, then every key
    the cluster holds is listed as development.
  - Given the go-live rotation, when it is done, then every key the
    cluster holds is a new production key, and its development keys no
    longer work there.
- Verified by: test, and the rotation's own checklist

### R-082: Nothing about the home server is published

- Requirement: Nothing the system writes to the repository, to the store's
  published numbers, or to any public address shall give the home
  server's hardware, its network addresses on the home network, or how it
  is administered.
- Why: the brief's non-goal "describing the home server in this
  repository, which is public".
- Acceptance:
  - Given a pull request, when the gate runs, then a scan of the changed
    files for addresses of private networks fails the run if it finds one.
  - Given the health address and every published number, when they are
    read, then none names the machine, its parts or its addresses.
  - Given the capacity check of R-069, when its result is written
    anywhere, then it says only "fits" or "short"; the free memory and
    disk measured on the home server appear in no file, commit or pull
    request.
- Verified by: test, review

## Interfaces

No schema is given here. Each schema will live at the location the register
names, and all three entries are still Proposed: nothing may be built
against them yet.

| Contract | Interface | Role of platform | Requirements that rest on it |
| --- | --- | --- | --- |
| C-001 | Deployment: how a project describes itself so GitOps can deploy it (register wording; stage 1 has no GitOps, see P-002) | Provides | R-001 to R-006, R-026 to R-028, R-035, R-050 |
| C-002 | Telemetry in: how a service sends metrics, logs and traces | Provides | R-007 to R-014, R-042, R-051 |
| C-009 | Model access: how a service calls a model through the gateway, including the label and the limits | Provides | R-015 to R-025, R-043 to R-046, R-048, R-053 to R-056 |
| C-011 | Database access: how a project gets Postgres with vector search in development and in production, who creates its tables, and how it receives its connection details (added 2026-12-06, S-10; Active since 2026-12-07; version 1.1 since 2026-12-09, S-18) | Provides | R-057 to R-062, R-084 |
| C-013 | Reachability signal: the health address the site checks, and what it returns (added 2026-12-08, S-14; no file yet, platform drafts it) | Provides | R-074, R-075 |
| C-008 | Odoo demo definition: version, modules, seed data and reset job, owned by `odoo-copilot` (added 2026-12-08, S-14; no file yet) | Consumes | R-077 to R-079 |

Some requirements fix what a contract must be able to carry before its
schema exists: a memory budget and an always-on setting (C-001); project,
service, environment and the content of an LLM trace (C-002); the label, an
image mark, a named model, the environment, what identifies the visitor,
the answering model and the distinct "no capacity" and "limit reached"
results (C-009). P-006 asks the coordinating session to record these.

Not in this spec: C-003 (telemetry out) and C-004 (fault injection), which
platform also provides, belong to G-5 and G-7. C-008 is consumed for G-9 (R-077 to R-079, S-14).
Platform is not a consumer of C-005: the gate reads only whether an eval
run passed (owner, OQ-023).

## Eval plan

None. `platform` has no AI feature, so the evals rule does not apply to it
(D-018). The labelling rules of R-016 are fixed rules checked by tests, not a
model. What platform publishes instead, load-test results, uptime and cost,
belongs to G-6.

## Out of scope

Later slices of the brief, each to be specified before it is built:

- G-5 Telemetry out: read-only query access for `incident-agent` (C-003).
- G-6 Published numbers: load tests, uptime, and publishing cost with its
  history; memory figures too, once the brief is amended (OQ-029). This spec measures cost (R-029, R-030); it
  does not publish it.
- G-7 Fault switch (C-004).
- G-10 Cluster faults (C-004), specified when `incident-agent` needs it.

Also excluded:

- Everything in the brief's non-goals, among them high availability, visitor
  accounts, model hosting and moving the domain's DNS.
- Of databases (R-057 to R-062; amended 2026-12-06, S-10): backups and
  recovery of a project's data; a project's own tables, queries and
  migrations; any database engine other than Postgres. Odoo's databases
  on the cluster are R-078 (amended 2026-12-08, S-14).
- Of stage 2 (S-14): other projects' backends on the cluster (SQ-016);
  the recorded demo the site shows when a demo is offline (`site`); load
  testing the cluster (G-6); the home server's own setup below the
  cluster, beyond the capacity check of R-069.
- The deploy gate of `site`, written in the site's own repository by the
  `site` session (owner, OQ-018).
- Rolling back a deploy automatically. The brief asks for a gate before a
  deploy, not for recovery after one.
- The rules that decide a label, the model map's quality, and every eval
  set. The rules are a design matter; quality is measured by each project's
  evals (D-038).
- What a visitor sees when a limit is reached. Platform returns a distinct
  result (R-020, R-022, R-023); the wording belongs to the consuming project.
- Creating provider accounts and creating or storing keys. The owner does
  both.

## Traceability

No test exists yet: nothing may be written before the design is approved.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 One project description per service | Tests named `TestR001...` in `internal/description` and `cmd/platformctl` | Partly: description checks tested for one description per project; descriptions per service (S-21) not built; deploying from it not yet built |
| R-002 Deploy from Git | Workflow `gate.yml` runs on pull requests and on pushes to `main` | Partly: the workflow is written and awaits merge; deploying from `main` needs Railway set up (T-18) and the Vercel step |
| R-003 Hosting target | Tests named `TestR003...` in `internal/description`; for S-15, `TestR003S15...` and the examples `valid-none.yaml` and `invalid-none-memory-budget.yaml` | Partly: unsupported target, the Vercel rules and target none (S-15) tested; serving from each host not yet built |
| R-004 Test gate | Tests named `TestR004...` in `internal/changed`, `cmd/platformctl` and `internal/gateworkflow`; the `tests` and `gate` jobs of `gate.yml` | Partly: tests pass and the workflow awaits merge; blocking a merge needs branch protection (after the repository is public), blocking a deploy needs Railway |
| R-005 Eval gate | Tests named `TestR005...` in `cmd/platformctl`; the `evals` job of `gate.yml` | Partly: `platformctl run evals` is tested; the job is switched off until keys and the `evals` harness exist |
| R-006 Keys reach a service only through its environment | `TestR006RequiredKeyMissingOnHostIsNamed` in `internal/keyrecord`; `TestR006CountStoreJobs` in `internal/gateworkflow`; cases `r006_...` in `scripts/deploy-count-store_test.sh` | Partly: missing key names tested against a stand-in for the host; real hosts after T-03. The count store deploy's keys, and its refusal to run without one, tested with stubs; not run on GitHub |
| R-085 A version is verified for all it carries | Not yet written: `TestR085...` in `internal/changed` and `internal/gateworkflow` | Not started; design after S-19 |
| R-083 A release command runs before a new version serves | Tests named `TestR083...` in `internal/description`, `internal/changed`, `cmd/platformctl` and `internal/gateworkflow` (the `release` job, `release.yml`, `release-projects.sh`, `release-step.sh`, the gate's check); the example `invalid-vercel-release.yaml` | Partly: built and tested (ADR-0010); not run on GitHub, and no project names `release` yet. Its first run needs the go-live keys |
| R-007 Metrics | `test_r007_...` (Python), `TestR007...` (Go) | Partly: tested against a fake receiver; the 5 minute criterion needs the real store |
| R-008 Logs | `test_r008_...` (Python), `TestR008...` (Go) | Partly: as R-007 |
| R-009 Application traces | `test_r009_...` (Python), `TestR009...` (Go) | Partly: as R-007 |
| R-010 LLM traces | `test_r010_...` in `lib/python/tests/test_models_spans.py` (the library against the fakes and the fake OTLP receiver) | Partly: a call inside a request is one `CLIENT` span in that request's trace, for each exit path (answered, fell back, each limit, no capacity, fault, every `InvalidCall`), for text calls, a question's calls, a named model and `embed()`; the library works unchanged with telemetry not set up or failing, and a slow store does not slow the call (T-15); "the store shows" it needs the real store (live test, T-20); the points T-15 interpreted are OQ-057 |
| R-011 One pipeline, one store | `test_r011_...` (Python), `TestR011...` (Go) | Tests written and passing, merged |
| R-012 Telemetry names its source | `test_r012_...` (Python), `TestR012...` (Go) | Partly: helper behaviour tested; filtering in the real store not yet |
| R-013 Sent at request time only | `test_r013_...` (Python), `TestR013...` (Go) | Tests written and passing, merged |
| R-014 A telemetry failure does not fail the request | `test_r014_...` (Python), `TestR014...` (Go) | Tests written and passing, merged |
| R-015 One gateway for every model call | `test_r015_...` in `lib/python/tests/test_models_calls.py` and `test_models_unit.py` (the library against the fake gateway and the fake count store Worker); `test_r015_...` in `test_gateway_fake.py` | Partly: the library sends every call to its environment's gateway only, holds no provider address and reads only the five variables of C009-2 (T-12); the real gateway's call form through the label route is unconfirmed until T-01 |
| R-016 Requests are labelled | `test_r016_...` in `lib/python/tests/test_models_unit.py` and `test_models_calls.py`; `test_r016_...` in `lib/python/tests/test_models_config.py` | Partly: the label rules, their thresholds, repeatability and that no model is called are tested (T-12); an embedding request carries no label: its reserve body holds none (T-14, `test_r016_an_embedding_request_carries_no_label_and_no_visitor`); the library's thresholds and image estimate agree with `config/models.yaml` (T-16) |
| R-017 The label picks the model | `test_r017_...` in `lib/python/tests/test_models_calls.py` and `test_gateway_fake.py`; `TestR017...` in `internal/gatewayconfig` and `cmd/platformctl`; `test_r017_...` in `lib/python/tests/test_models_config.py`; cases `r017_...` in `scripts/deploy-count-store_test.sh` | Partly: the library sends the label to the route and refuses an unknown label before any call (T-12), tested against the fake gateway's route; the route is generated from `config/models.yaml` (T-16): each label reaches the map's model and nothing else, an unknown or missing label or tier reaches no model, and the library asks for the route by its name; applying it (create, new version, deploy, read back, `by-label` never written) is tested against a stub of Cloudflare's API; not yet applied on the real gateway, where branching on our metadata and the write calls are unconfirmed (OQ-059 (a) to (c)); D-043's map through the real route is unconfirmed until then; S-12's criterion: `test_r017_s12_...` in `lib/python/tests/test_models_calls.py` for the request sent, and the live `confirm` input `reasoning_check` (runs 47769283061, 47770844088) for the whole answer; S-13's criterion: `test_r017_s13_...` for the request sent, and the live `confirm` input `reasoning_check` (run 47786293268) for the repeated answers |
| R-018 The model map is configuration | Worker tests titled `R-018: ...` in `store/worker/test`, `test_r018_...` (Python fake of the Worker, and the library in `lib/python/tests/test_models_calls.py`); shared examples `limits-refuse-unknown-names`, `limits-take-effect-on-the-next-call` in `store/examples`, run against both; `TestR018...` in `internal/gatewayconfig`, `cmd/platformctl` and `internal/gateworkflow`; `test_r018_...` in `lib/python/tests/test_models_config.py`; cases `r018_...` in `scripts/deploy-count-store_test.sh` | Partly: the count store enforces the limits it holds from the next call, and the library holds no model name, so a changed map or limit reaches a caller unchanged (T-12, against the fakes); the model map and every limit are now generated from `config/models.yaml` (T-16): rendering is deterministic, changing one label's model changes only its node, each environment's `limits` body holds exactly the names the Worker requires, the library's constants agree with the file, a change to the file or the rendering code runs the `cloudflare-*` jobs, and the deploy writes the limits through the Worker and applies the route, a second run changing nothing (against stubs); not yet run on `main` |
| R-019 Fall back when a quota is used up | Worker tests titled `R-019: ...` and `R-055, R-019: ...` in `store/worker/test`; shared examples `reserve-primary-with-fallback`, `fallback-when-primary-share-spent`, `settle-answered-by-fallback`, `image-reserves-no-fallback` in `store/examples`, run against both; `test_r019_...` and `test_r055_r019_...` in `lib/python/tests/test_models_calls.py`, `test_models_embed_images.py`, `test_count_store_fake.py` and `test_gateway_fake.py`; `TestR019...`, `TestR055R019...` in `internal/gatewayconfig` | Partly: the count store's tiers and the library's fallback (share spent, quota refusal by status or code; `fell_back` and the provider on the answer) are tested against the fakes (T-12); the generated route leads a refused primary model to the fallback only when `fallback_allowed` is true and tier `fallback` straight to it (T-16, walked over the rendered route). S-9 (approved by the owner on 2026-12-04, OQ-060): the fallback is `recursive/flint-v1.1:free`; a request with an image never reaches it, in the walked route for every label and tier, in the Worker and its fake (no OpenRouter request reserved, never tier `fallback`) and in the library (a store answer of tier `fallback` for an image is a fault, no gateway call). Unconfirmed: the real route's condition on a fallback output until the first run on `main` (OQ-059 (b), (c)); an answer from the new fallback through the generated route |
| R-020 No capacity is reported, not hidden | `test_r020_...` in `lib/python/tests/test_models_unit.py`, `test_models_calls.py` and `test_gateway_fake.py` | Partly: `NoCapacity` within 5 seconds when every provider refuses, told apart from faults and "limit reached", given back after it is raised (T-12, against the fakes); an error body's code is read from `errors`, `error` and the AI error's `internalCode`, so a quota refusal in that shape is `NoCapacity` and the non-existent-model error (5007) stays a fault (`test_r020_...ai_error...`, `test_r020_the_error_codes_are_read_from_every_shape_seen`); an answer that names no provider is a fault with the reservation standing; how fast a real provider's quota refusal comes back and what it looks like are unconfirmed (T-01), and "no paid model" rests on the model map (T-16) |
| R-021 The answer names its model | `test_r021_...` in `lib/python/tests/test_models_unit.py`, `test_models_calls.py` and `test_gateway_fake.py` | Partly: provider and model on every answer, also after a fallback, tested against the fake gateway (T-12); the provider is read from the header `cf-aig-provider` seen on a routed answer, else from a provider prefix in the model name, and never from `cf-aig-step` (0 on every answer) or the body's `provider` field (`test_r021_the_provider_is_read_from_the_header_then_the_model_name`, `test_r021_cf_aig_step_and_the_bodys_provider_field_are_not_read`, `test_r021_a_routed_answer_is_read_from_cf_aig_provider` and the others named `test_r021_...` for the header); that a routed OpenRouter answer carries `cf-aig-provider` is unseen |
| R-022 Per-visitor limit | Worker tests titled `R-022: ...` in `store/worker/test` (each acceptance criterion as amended by S-8 in `questions.test.ts`; concurrency in `worker.test.ts`; version 1 rows in `migration.test.ts`), `test_r022_...` (Python fake of the Worker, and the library in `lib/python/tests/test_models_visitors.py`); shared examples `visitor-limit`, `question-sixth-call-answered-seventh-refused`, `visitor-at-ten-finishes-open-question`, `question-given-back-when-its-only-call-fails`, `settle-failed-gives-back`, `visitor-without-question`, `question-without-visitor`, `production-needs-a-visitor` in `store/examples`, run against both | Partly: the count store counts questions (S-8, T-25): every acceptance criterion is tested against the Worker in the local runtime and the fake, including 20 calls of one question at once (exactly 6) and 20 new questions at once (exactly 10); the library's question object (T-13) is tested against the fake in production configuration: the sixth counted call answered and the seventh `LimitReached(per_question)` with no model called, the eleventh question `LimitReached(per_visitor)`, a counted question finished at 10, another visitor answered, the next day and a question across 00:00 UTC, calls given back not counting, the give-back sent before the question's next `reserve`, 12 threads on one question (exactly 6), the IPv6 cut, `NOT_A_VISITOR`, and `InvalidCall` for a call outside its block, a visitor's address in `generate()`, no visitor in production and a bad address; the library cannot tell one demo from another, so the two "demo" criteria are proven as address-and-question counts (the demo itself is the consuming project's); the address header per host is unconfirmed (T-03), so `address_from_headers` names none yet; the count store's version 2 is deployed to development only when this change is merged |
| R-023 Daily cap | Worker tests titled `R-023: ...` in `store/worker/test`, `test_r023_...` (Python fake of the Worker, and the library in `lib/python/tests/test_models_calls.py`); shared examples `daily-cap-reached`, `reserve-twice`, `settle-answered-by-primary`, `settle-refused-gives-back`, `settle-twice`, `bad-input-names-the-field` in `store/examples`, run against both | Partly: shares, the daily refusal and 20 calls at once against room for 10 are tested in the local runtime and the fake; the library's `LimitReached(daily)` with no model called, the next day, and its reserving and settling are tested in development configuration (T-12); the same three criteria through a production call, with a question and with `NOT_A_VISITOR`, are tested too (T-13, `test_r023_in_production_...` in `test_models_visitors.py`); not yet confirmed on Cloudflare's D1 (T-02) |
| R-024 Embeddings use one model | `test_r024_...` in `lib/python/tests/test_models_embed_images.py` (the library against the fake gateway and the fake count store Worker) | Partly: `embed()` is answered with `bge-m3` named, one vector per text in order, in both environments; refused with `LimitReached(daily)` when the Workers AI share is spent (an OpenRouter share left is not used), `NoCapacity` when the provider refuses, never answered by another model (an answer from a different model is a fault), not counted for a visitor, no visitor or label sent, given back when refused (T-14); seen on the real gateway (2026-12-04): an embeddings request passes at `/compat/embeddings` and the answer's `usage.prompt_tokens` is 0 (null in the REST form), so an answer reporting no tokens is accepted and settled with the library's own estimate, which `Embeddings.usage.input_tokens` then holds, so the store counts units for it (`test_r024_an_embedding_is_settled_with_the_estimate_when_the_answer_reports_none`, `test_r024_zero_null_and_missing_usage_all_settle_with_the_estimate`, `test_r024_an_embedding_answer_that_reports_no_tokens_is_read`) |
| R-025 Development and production calls are told apart | Worker tests titled `R-025: ...` in `store/worker/test`, `test_r025_...` (Python fake of the Worker); shared examples `secret-refused` in `store/examples`, run against both; cases `r025_...` in `scripts/deploy-count-store_test.sh` (the deploy fails unless the Worker answers for its own environment) | Partly: one store per environment, refusing any other secret, with separate totals, is tested locally; not deployed |
| R-026 Railway services sleep when idle | `TestR026PlanSaysSleepingOn` in `internal/railwayplan`; `TestR026...` in `internal/railwayverify` (`platformctl railway verify`) and `TestR026DailyWorkflow...` in `internal/gateworkflow` | Partly: the plan is tested, and the comparison of the account's settings with it on recorded answers. The daily job is built and off until the owner turns it on (OQ-074). The sleep test (`platformctl railway sleep-test`, `TestR026TheServiceSleeps...` in `internal/railwayverify`) is built, and passed on the account on 2026-12-07: asleep 6 minutes after one request, woken in 1.17 seconds; it runs weekly |
| R-027 Nothing stateful on Railway | Tests named `TestR027...` in `internal/description`; the volume, image and unknown-service cases of `TestR026EachDifference...` in `internal/railwayverify` | Partly: refusal tested; the account listing is built and tested on recorded answers, not yet run on the account (OQ-074) |
| R-028 Every Railway service states a memory budget | `TestR028MissingMemoryBudgetIsRefused` in `internal/description` | Tests written and passing, merged |
| R-029 Memory use is measured | `test_r029_...` (Python), `TestR029...` (Go) | Partly: the metric is tested against a fake receiver |
| R-030 Monthly cost record | Worker tests titled `R-030: ...` in `store/worker/test`, `test_r030_...` (Python fake of the Worker); shared examples `monthly-record`, `production-only-calls` in `store/examples`, run against both | Partly: the production count store keeps the record, shows "not measured" and refuses a second record of a month; producing the record (T-19) is not built; `platformctl record` (`TestR030...` in `internal/monthlyrecord` and `cmd/platformctl`) builds the record from the owner's figures in `costs/manual.yaml` and writes it, behind the monthly switch and the production store's |
| R-031 Spending alert on Railway | The alert cases of `TestR026EachDifference...` in `internal/railwayverify` | Partly: read and compared on recorded answers; the confirm run of 2026-12-05 read 5 USD. Who is notified is not readable through the API |
| R-032 Total monthly cost | `TestR032AndR033...` in `internal/monthlyrecord`; the monthly job | Partly: `platformctl record` reports a total above 5 USD and any charge but Railway's; the monthly job is off until the production store exists and the owner turns it on |
| R-033 Model spend | `TestR032AndR033...` in `internal/monthlyrecord` (a charge by a model provider is reported); `TestR033OnlyFreeOpenRouterModels` in `internal/gatewayconfig` | Partly: the configuration check refuses any OpenRouter model that is not a free variant, so a billed model cannot be configured or deployed. Not proven: the providers' own billing figures, which the monthly record of R-030 will show |
| R-034 Railway usage within the included credit | `TestR032AndR033...` in `internal/monthlyrecord` | Partly: `platformctl record` reports Railway usage above 5 USD, or none typed; the figure is typed by the owner until T-04 finds a program can read it |
| R-035 Total Railway memory budget | Tests named `TestR035...` in `internal/description` | Tests written and passing, merged |
| R-036 Daily model allowance | Monitoring, not yet set up | Not started |
| R-037 CI usage | Monitoring, not yet set up | Not started |
| R-038 Telemetry volume within the free plan | Monitoring, not yet set up | Not started |
| R-039 Two sets of keys | Tests named `TestR039...` in `internal/keyrecord`; `test_r039_...` in `lib/python/tests/test_models_unit.py`, `test_models_calls.py` and `test_gateway_fake.py` | Partly: the record checks are tested; the library checks the gateway token's identifier against the key record before its first call and refuses a count store of the other environment (T-12, against the fakes); a development token in a production call fails every call and reaches no model (T-13); the record's optional `provider_id` (the id Cloudflare's token check returns; 32 lowercase hexadecimal characters for a Cloudflare key) is checked in `TestR039ProviderIDIsKnownAndChecked` and `TestR039CommittedRecordHoldsTheDevelopmentGatewayProviderID`, and the library's `GATEWAY_TOKEN_IDENTIFIERS` is kept equal to it (`test_r039_the_token_identifiers_are_the_key_records`); the production gateway token's id has not been read, so a production call fails closed before anything is sent (`test_r039_a_production_call_with_no_known_token_id_sends_nothing_and_holds_no_key`); whether a live call passes the check is unconfirmed until a `confirm` run uses the library (T-04) |
| R-040 No key in the repository | The `secrets` job of `gate.yml`, `scan.yml`, `.gitleaks.toml`; tests named `TestR040...` in `internal/gateworkflow` (no secret in a job that can run on a pull request) | Partly: the scanner finds nothing and catches a planted key locally; the workflows await merge; blocking a merge needs branch protection |
| R-041 Keys are replaced before production | Tests named `TestR041...` in `internal/keyrecord` | Partly: the record checks are tested; the gate in CI needs T-17 |
| R-042 No key in telemetry | `test_r042_...` (Python), `TestR042...` (Go); `test_r042_...` in `lib/python/tests/test_models_spans.py` | Tests written and passing, merged; no key of the library's two, nor the telemetry token, is in an LLM span (T-15) |
| R-043 Model provider keys stay in the gateway | `TestR043...` in `internal/gatewayconfig`; case `r043_...` in `scripts/deploy-count-store_test.sh` | Partly: the deploy reads both gateways' settings back and fails unless authentication is on, and the configuration cannot drop that requirement (T-16, against a stub); not yet run on the real gateways; the first criterion (no provider key in a deployed service) needs a deployed service (T-17) |
| R-044 Public demos do not depend on Google Gemini | `TestR044...` in `internal/gatewayconfig` and `cmd/platformctl`; case `r044_...` in `scripts/deploy-count-store_test.sh` | Partly: the first criterion: `platformctl validate` fails, and nothing is rendered or deployed, if the map, the fallback or the allowed list holds a Gemini or Google-served entry (T-16; what counts as Google-served is OQ-059 (f)); the second criterion (a day's traces) is T-20's weekly check |
| R-045 No provider that trains on prompts | `TestR044R045...` in `internal/gatewayconfig`, `TestR044ValidateChecksTheModelConfig` in `cmd/platformctl` | Partly: `platformctl validate` fails if the map, the fallback or the allowed list holds a model of a provider that may train on prompts (T-16; the list is OQ-059 (f)); the first criterion's account setting is the owner's checklist (Group 3); the second (a day's traces) is T-20's |
| R-046 Production prompt and answer text is not stored | `test_r046_...` in `lib/python/tests/test_models_spans.py`; `TestR043R046...` in `internal/gatewayconfig`; cases `r046_...` in `scripts/deploy-count-store_test.sh` | Partly: the first criterion's telemetry half: with marker text in the system and user messages, a tool, the answer format, the embedded input, a rejected model name and the answer, none of it is in any exported span on any exit path, in production and in development (T-15, against the fakes); no exception message, stack trace or event is exported; not proven here: the gateway's stored records and the second criterion (the production gateway's logging setting) is read back by the production deploy, which fails if log collection is on (T-16, against a stub; runs when `cloudflare-prod` is switched on at go-live); the gateway's stored records are T-20's check, and a consumer's own telemetry |
| R-047 No client or employer data | `TestR047EveryDataFileIsRegistered` and six unit tests in `internal/dataregister` | Tests written, passing and merged |
| R-048 Development cannot use up what visitors need | Worker tests titled `R-048: ...` in `store/worker/test`; shared examples `development-share-spent` in `store/examples`, run against both; `test_r048_...` in `lib/python/tests/test_models_calls.py` and `test_models_visitors.py` | Partly: the development count store refuses past its share and leaves production's untouched; the library raises `LimitReached(daily)` and reserves before it calls (T-12); a production call is answered beside a spent development share, against two separate fake stores (T-13) |
| R-049 A service over its memory budget is reported | `TestR049...` in `internal/monthlyrecord` | Partly: the record names a service over budget with both figures; the highest memory is not collected yet (`platformctl collect`, T-19), so today every service shows "not measured" |
| R-050 No always-on service on Railway | `TestR050AlwaysOnRailwayIsRefused` in `internal/description` | Tests written and passing, merged |
| R-051 What an LLM trace states | `test_r051_...` in `lib/python/tests/test_models_spans.py` | Partly: every outcome states the label, provider, model asked for and answered, tokens in and out, the units or requests counted and what they are counted in, the outcome (`succeeded`, `fell_back`, `refused` with its refusal, `failed`) and the duration, with no attribute beyond C002-13 (T-15, against the fakes); the amount is the store's, so a settle that failed states 0; how a real provider's figures read is unconfirmed until T-01; points interpreted are OQ-057 |
| R-052 Hard stop on Railway | The hard-limit cases of `TestR026EachDifference...` in `internal/railwayverify` | Partly: read and compared on recorded answers; the confirm run of 2026-12-05 read 10 USD |
| R-053 A visitor's network address is not kept | `test_r053_...` (Python: telemetry, the fake of the count store Worker, and the library in `lib/python/tests/test_models_visitors.py`), `TestR053...` (Go), Worker tests titled `R-053: ...` in `store/worker/test` | Partly: the telemetry side, and the Worker's hash, salt and purge (questions included, T-25), are tested locally; `platformctl purge` and its daily job (`TestR053Purge...`, T-19) are built and wait for the production store; that Cloudflare keeps no request body with observability off is unconfirmed (T-02); the library's side (T-13): the address is in no exception message, log line, output or answer, goes only to `reserve` (cut, for IPv6) and never to the gateway or `settle`, and the fake store's rows hold none; not proven by the library alone: the second and fourth criteria (the Worker's expiry and salts); the third criterion is proven for the library's spans (T-15: `test_r053_...` in `test_models_spans.py`, with questions from IPv4, IPv6 and IPv4-mapped addresses across answered, refused, fault and invalid calls, with and without the address in the request's headers: neither the address, its cut, nor a hash of them, nor the call's identifier, is in what the receiver got); a consumer's own telemetry is the consumer's |
| R-054 Only development may name a model | Shared examples `production-refuses-a-named-model`, `development-accepts-a-named-model` in `store/examples`, run against the Worker and its Python fake; `test_r054_...` in `lib/python/tests/test_models_embed_images.py` and `test_models_unit.py`; `TestR054...` in `internal/gatewayconfig`, `test_r018_allowed_models_agree_with_the_configuration` in `lib/python/tests/test_models_config.py` | Partly: the production count store refuses a named model; the library answers a named model in development only, for a name on its allowed list, with no label and no fallback, reserved at that provider's share, and refuses in production and for a name not on the list with nothing sent (T-14); the fifth criterion is proven by `platformctl validate` (T-16): every entry of the allowed list in `config/models.yaml` must be a provider in use, on no blocked list, and, for Workers AI, have a rate; the list is empty, as is the library's, and a test keeps the two equal; a named model with an image is refused while OQ-052 (a) is open (`test_oq052a_...`); a named OpenRouter model through the real gateway is unconfirmed (T-01) |
| R-055 A request with an image goes to a model that reads images | `test_r055_...` in `lib/python/tests/test_models_embed_images.py`, `test_count_store_fake.py` and `test_gateway_fake.py`; Worker tests titled `R-055, R-019: ...` in `store/worker/test`; shared example `image-refused-when-workers-ai-share-spent` in `store/examples`; `TestR055...` in `internal/gatewayconfig` | Partly: an image part is marked in `reserve` and in the gateway's metadata beside each of the three labels, the fake route answers it with an image-reading model, and a model outside the image readers is never asked in the library's calls (T-14); the generated route sends an image request of any label to the image model and never to a label's text model (T-16, walked over the rendered route). S-9 (approved by the owner on 2026-12-04, OQ-060): the fallback does not read images (`map.fallback_reads_images: false`, and `platformctl validate` refuses true); with an image, tier `primary` asks only the image model and its fallback output ends the route, and any other tier ends with no model (walked for every label, tier and failure); with the Workers AI share spent the store answers `refused: daily` and the library `LimitReached("daily")` with no gateway call; when the image model refuses with 429 or a quota code the call is `NoCapacity` and the fallback is not asked; a route that ends with HTTP 500 and `internalCode` 2028 is a fault. Unconfirmed: that the real gateway matches the boolean `image` flag (OQ-059 (b)), that an image answer comes back from the image model (T-01), and whether the real gateway passes the image model's quota refusal on or answers 2028 (then an image request refused for quota is reported as a fault) |
| R-056 Counts outlast a sleeping service | Worker tests titled `R-056: ...` in `store/worker/test`, `test_r056_...` (Python fake of the Worker, and the library in `lib/python/tests/test_models_calls.py`); shared examples `health` in `store/examples`, run against both; cases `r056_...` in `scripts/deploy-count-store_test.sh` (tables read back before the Worker is deployed, a failed step stops the deploy, a version 1 database migrated only when it lacks the column) | Partly: the count store's tables, its schema version, the move from schema version 1 to 2 (T-25), the day's question identifiers purged, and its refusal when it holds no limits are tested locally; the library fails closed with `NoCapacity` and no gateway call when the store is unreachable, slow or answers 500, and with a fault when it answers anything else unexpected, and its counts outlast a new process (T-12); the same in production configuration, with a visitor's count of 4 questions surviving a new process, and a store that cannot be reached or answers for development refusing a visitor's call with no model called (T-13); the second criterion (a CI run and the owner's machine share the development count) rests on the store, not the library, and is not tested here; not deployed |
| R-057 A database in each environment | Cases `R-057 ...` in `scripts/database-setup_test.sh`, on the throwaway Postgres | Partly: a vector of 1,024 numbers is kept and searched in order, and one project cannot reach another's tables. The same was tried by hand on the Neon development database on 2026-12-06 and held (OQ-070). No production database exists, so development keys refused by production is not tested |
| R-058 A serving role and a writer role | Cases `R-058 ...` in `scripts/database-setup_test.sh` | Partly: every refusal is proven on the throwaway Postgres. Tried by hand on Neon on 2026-12-06 and held (OQ-070); the key names of a deployed service are not read yet |
| R-059 Connection details are keys | Cases `R-059 ...` in `scripts/database-setup_test.sh` | Partly: the setup writes addresses only to the git-ignored secrets file, readable by the owner only, and prints none. The key record and the description's names are task T-29 |
| R-060 A real database for a project's tests, without a key | `scripts/test-database.sh`, used by platform's own test command | Tests written and passing: Postgres 18 with `vector` 0.8.7 from an image named by digest, removed when the command ends. No other project uses it yet |
| R-061 The databases cost nothing, and their use is measured | `TestR061...` in `internal/neonusage` and `cmd/platformctl` (`platformctl database usage`), on recorded answers of Neon's API | Partly: the reading, the pace warning, the half-of-a-limit warning and the size guard are tested offline. Read once against Neon on 2026-12-06 with the development key (`confirm` run 47713194709), within every limit; the daily job is built and off until the owner turns daily checks on; the two figures in the monthly record are not built |
| R-062 A database does not keep a service awake | Not yet written | Not started |
| R-084 A project's data is purged daily in production | `TestR084DailyPurgeRunsTheAgreedCommandWithOneKey` and `TestR026DailyWorkflowKeepsItsKeyToOneStep` in `internal/gateworkflow` (the job `question-log-purge` in `daily.yml`, T-55) | Partly: the job is built and its workflow tested; its switch is off, so it has not run; the first run on `main` checks the rest |
| R-063 One cluster that recovers on its own | Drill T-51 (CHANGELOG 2026-12-10) | Met for the node: back by itself about 40 s after a restart. A restart of the whole home server is still to be drilled |
| R-064 What runs is what `main` says | `TestR064...` in `internal/clustercheck` (every Application follows `main` of this repository, with prune and self-heal); drills T-49, T-51 | Met for declared fields: a merged change applied (T-50), a hand change to a declared field undone in about 1 s (T-51). A setting added by hand that the declaration does not name is not removed (OQ-096, the owner's) |
| R-065 The declared state is checked before it is merged | `TestR065...`, `TestR076...` in `internal/clustercheck`; `platformctl cluster check` in the gate's `checks` job | Tests written and passing; the check passes on `platform/cluster/` as it is (1,504 MiB of limits in workloads) |
| R-066 Keys are sealed in the repository | `sealed-secrets-cert.pem`; the sealed secrets in `apps/cloudflared/` and `apps/alloy/`; the key scan's ciphertext allowance in `.gitleaks.toml` | Met: both keys sealed and opened on the cluster (T-46, T-48) |
| R-067 The sealing key is backed up, and a restore works | Drill T-51; the key record's note | Met: backed up (T-47), restored to a rebuilt cluster, and both sealed secrets opened (T-51) |
| R-068 The cluster can be rebuilt from the repository | Drill T-51; `bootstrap/k3s.md` "Rebuilding" | Met: rebuilt in 2 min 38 s from the written steps (T-51) |
| R-069 The cluster stays within its capacity | `TestR069...` in `internal/clustercheck`; the sum in `platformctl cluster check`; the system allowance from measured use (T-53) | Partly: the sum is tested and checked in the gate, the capacity check of T-43 answered "fits", and the allowance is set from use measured at T-50 (T-53); the weekly figures are not yet recorded |
| R-070 The cluster's telemetry goes to the one store | Check T-50 in the store | Met: logs, traces and use metrics arrive labelled; 124 active series (T-50) |
| R-071 Reached only through the tunnel | Check T-49 | Met: both addresses answer through the tunnel and stop when it stops; no other Service type, no ingress (T-49) |
| R-072 Only declared public addresses, and nothing for administration | `TestR072...` in `internal/clustercheck` (routes against `cluster.yaml`); check T-49 | Met: routes checked in the gate; no other name resolves, the cluster's API and Argo CD have no address (T-49) |
| R-073 The DNS move keeps the site and the mail working | Check T-40 | Met: the site answered throughout, and mail reaches the owner through Email Routing (T-40) |
| R-074 A health address for the site | `TestR074...`, `TestR082AnswerNamesNoAddress` in `cmd/health`; C-013 version 0.1; check T-49 | Met: `health.bok1c4.com` answers C-013's JSON (T-49) |
| R-075 Reachability is measured, and the owner is told | `.github/workflows/reachability.yml`; check T-52 | Partly: the switch is on and a failed check e-mails the owner (T-52), but GitHub does not run the schedule (OQ-097, the owner's) |
| R-076 A sample service proves the path | `TestR076...` in `internal/clustercheck`; the `images` workflow; check T-50 | Met: a change to `probe` served about 4.5 minutes after its merge (T-50) |
| R-077 The Odoo demo from its definition | Not yet written | Not started |
| R-078 One Odoo database per project | Not yet written | Not started |
| R-079 The Odoo data is rebuilt, not backed up, and its manager is never public | Not yet written | Not started |
| R-080 Stage 2 costs nothing | The free plans used; T-41 | Met so far: every service on a free plan; Zero Trust, which asked for a payment method, was skipped (T-41) |
| R-081 The cluster's keys | The key record's development entries; the sealed secrets | Met for development: the cluster holds its own development Grafana token and the tunnel's credentials; replaced at go-live |
| R-082 Nothing about the home server is published | `TestR082...` in `internal/addressscan` and `cmd/health`; `platformctl addresses scan` in the gate's `checks` job | Partly: the scan and the health answer are tested; published numbers come with G-6 |

## Open questions

Full text in OPEN_QUESTIONS.md. The owner answered OQ-011, OQ-013 to
OQ-026 and OQ-028 to OQ-031 in chat on 2026-12-03; they are resolved there
and written into the requirements above. OQ-032 to OQ-035, raised by the
design, are also answered; OQ-035 produced the amendments S-1 to S-3, and OQ-053, answered on 2026-12-04, S-8, and OQ-060, answered on 2026-12-04, S-9. S-10, approved on 2026-12-06, added R-057 to R-062 (OQ-067, OQ-068); S-11, approved the same day, changed R-039 (OQ-071). These remain open and affect requirements:

| Question | About | Requirements that depend on it |
| --- | --- | --- |
| OQ-002 | Do the stage 1 workloads fit the free tiers? Answered by the first measurements during the build. | R-035 |
| OQ-009 | What each consuming project needs from platform | the schemas of C-001, C-002, C-009 |
| OQ-027 | Unconfirmed gateway facts: label routing on a free account, embeddings and images through it, keys, logging per environment. The owner's answer: if the spec is approved, these are checked as the first step of the design. | R-015, R-017, R-019, R-024, R-043, R-046, R-055 |

Starting values, accepted by the owner on 2026-12-03: telemetry readable
within 5 minutes (R-007 to R-009); telemetry sent within 30 seconds of a
request (R-013); at most 1 second added when the store is unreachable
(R-014); "no capacity" returned within 5 seconds (R-020); the 0.5 GB ceiling
on the sum of memory budgets (R-035); our usage count within 5 percent of
the provider's (R-036); the month as a calendar month and the day as a UTC
day (Glossary).

Proposed here and approved with the spec, not put to the owner on their own: the 60 and 40 percent
split applied to OpenRouter's 50 requests (R-023, R-048); a new salt each
day for the hash of a visitor's address (R-053); the meaning of "limit
reached" and "no capacity" (Glossary, R-020); refusing production calls
when the count store cannot be reached (R-056).

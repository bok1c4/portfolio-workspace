# Spec: platform

- Status: Draft, not approved
- Brief: approved 2026-12-03
- Last updated: 2026-12-03

This spec covers the minimal platform only: goals G-1 to G-4 of BRIEF.md. It
says what the platform does, never how. A technology is named only where a
decision in ../shared/DECISIONS.md fixes it, and that decision is cited.

A requirement marked "Depends on OQ-NNN" cannot be built or fully tested until
that question in OPEN_QUESTIONS.md is answered. A number marked "proposed
here" comes from no decision; approving this spec approves it.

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

Constraints passed on to the design unchanged: any service this project
writes is in Go (D-001), and the gateway may have to be the open-source
Portkey gateway instead of Cloudflare AI Gateway if label routing proves
unavailable on the free plan (D-025, OQ-027). "The gateway" below means
whichever of the two is used.

Left out: goals G-5 to G-11, which are later slices and get their own
requirements when their turn comes. See "Out of scope".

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
- **Environment.** One of two: development or production. Each has its own
  set of keys.
- **Key.** Any secret that grants access to a provider: API key, token,
  password, signing secret.
- **Telemetry.** Metrics, logs, application traces and LLM traces.
- **LLM trace.** The record of one model call inside a trace.
- **Store.** The one place telemetry is kept: Grafana Cloud (D-029).
- **Gateway.** The one entry point for model calls: Cloudflare AI Gateway
  (D-025).
- **Client library.** The shared code a service uses to call a model. It
  labels each request (D-026).
- **Label.** One of simple, medium, hard: the client library's judgement of
  how demanding a request is (D-026).
- **Request.** Unless it says "embedding request", a request for generated
  text. Only these carry a label.
- **Embedding request.** A request to turn text into a vector. It carries no
  label and always goes to the one embedding model (D-028).
- **Month.** A calendar month, UTC (proposed here; a provider that bills on
  another cycle is reported on its own cycle and noted as such).
- **Day.** 00:00 to 24:00 UTC, the day Workers AI counts by (SQ-009;
  proposed here for every other daily limit).
- **Model map.** The configuration that names the model for each label
  (D-043).
- **Unit.** The measure in which Cloudflare Workers AI counts its free daily
  allowance (SQ-009).
- **Per-visitor limit.** The most model calls one visitor may cause in a
  stated period.
- **Daily cap.** The most model usage the public demos together may cause in
  one day.
- **Memory budget.** The stated upper limit on the memory one Railway service
  may use (D-041).

## Functional requirements

**Deploy path (G-1)**

### R-001: One project description

- Requirement: The system shall deploy a project using only that project's
  description, kept in the project's own folder.
- Why: G-1, "a project describes itself once".
- Acceptance:
  - Given a project with a valid description, when its deploy runs, then the
    service is deployed with no setting taken from anywhere outside the
    description and the platform's own configuration.
  - Given a project whose description is missing or invalid, when its deploy
    runs, then nothing is deployed and the run reports what is wrong with the
    description.
- Verified by: test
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
  description names, which is Vercel or Railway (D-002, D-033).
- Why: G-1.
- Acceptance:
  - Given a description naming Vercel, when the deploy succeeds, then the
    project serves requests from Vercel.
  - Given a description naming Railway, when the deploy succeeds, then the
    project serves requests from Railway.
  - Given a description naming any other target, when the deploy runs, then
    nothing is deployed and the run reports the target as unsupported.
- Verified by: test
- Depends on: OQ-018 for `site`, whose code lives in another repository
  (D-037).

### R-004: Test gate

- Requirement: The system shall block a project's deploy unless that
  project's test run passed for the version being deployed (D-033).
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
  project's eval run passed for the version being deployed (D-033).
- Why: G-1, "a failed ... eval run blocks the deploy".
- Acceptance:
  - Given a project with an eval set and a version whose eval run failed its
    threshold, when its deploy would start, then nothing is deployed and the
    previous version keeps serving.
  - Given a project with an eval set and a version whose eval run did not
    finish, when its deploy would start, then nothing is deployed.
  - Given a project that has no AI feature and so no eval set (D-018), when
    its test run passes, then the eval gate does not block it.
  - Given a blocked deploy, when the owner looks at the run, then it names
    the failed or missing eval run.
- Verified by: test
- Depends on: OQ-014 (an eval run that fails only because the daily
  allowance is used up would block deploys), OQ-023 (how the gate learns the
  eval result; C-005 does not list `platform` as a consumer).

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
- Depends on: OQ-016 (whether development is a deployed environment).

**Telemetry in (G-2)**

### R-007: Metrics

- Requirement: The system shall accept metrics from any service and keep
  them in the store (D-029).
- Why: G-2.
- Acceptance:
  - Given a running service handling a request, when it records a metric,
    then the metric is readable in the store within 5 minutes (proposed
    here).
- Verified by: test

### R-008: Logs

- Requirement: The system shall accept logs from any service and keep them
  in the store (D-011, D-029).
- Why: G-2.
- Acceptance:
  - Given a running service handling a request, when it writes a log line,
    then the line is readable in the store within 5 minutes (proposed here).
- Verified by: test

### R-009: Application traces

- Requirement: The system shall accept application traces from any service
  and keep them in the store (D-012, D-029).
- Why: G-2.
- Acceptance:
  - Given a running service handling a request, when the request ends, then
    one trace of that request is readable in the store within 5 minutes
    (proposed here).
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
    tokens out, the usage counted against the provider's allowance, the
    duration, and whether the call succeeded, fell back or was refused.
- Verified by: test
- Depends on: OQ-020 (whether the text of prompts and answers is recorded).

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

### R-013: Sent at request time only

- Requirement: The system shall send telemetry only as the result of a
  request a service handled, never on a timer (D-029, D-041).
- Why: G-2 "at request time only", and G-4: Railway counts any outbound
  traffic, telemetry included, as activity that keeps a service awake
  (SQ-007).
- Acceptance:
  - Given a service that has finished a request, when 30 seconds have passed
    (proposed here), then all telemetry of that request has been sent.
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
    (proposed here).
- Verified by: test

**Model access (G-3)**

### R-015: One gateway for every model call

- Requirement: The system shall route every model call made through the
  client library to the one gateway (D-003, D-025).
- Why: G-3.
- Acceptance:
  - Given a service using the client library, when it calls a model, then
    the call reaches a model provider only through the gateway.
  - Given the client library's configuration, when it is inspected, then it
    holds the gateway's address and no model provider's address.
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
- Depends on: OQ-011 (languages the library exists in), OQ-021 (whether a
  caller may set the label or the model itself, and whether "documents with
  images" in D-043 is a fourth label).

### R-017: The label picks the model

- Requirement: The system shall answer a request with the model the model
  map names for its label (D-026, D-043).
- Why: G-3.
- Acceptance:
  - Given the starting model map of D-043 and enough allowance, when a
    request labelled simple, medium or hard is sent, then it is answered by
    the model the map names for that label.
  - Given a request with no label or an unknown label, when it is sent, then
    it is refused with an error that says so, and no model is called.
- Verified by: test
- Depends on: OQ-028 (which fallback model answers each label is not
  decided).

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

- Requirement: The system shall answer a request from the next provider in
  the decided order when the current provider's quota is used up: Cloudflare
  Workers AI, then OpenRouter's free models (D-042, D-043).
- Why: G-3, "falls back when a quota is used up".
- Acceptance:
  - Given the first provider's daily allowance is used up, when a request is
    sent, then it is answered by the second provider and the caller gets a
    normal answer.
  - Given a request answered by fallback, when its LLM trace is read, then
    it shows the fallback and the provider that answered.
- Verified by: test
- Depends on: OQ-028 (the fallback model per label, and whether SambaNova,
  which D-042 allows as a last fallback, is used).

### R-020: No capacity is reported, not hidden

- Requirement: The system shall refuse a request with a distinct "no
  capacity" result when every provider's quota is used up.
- Why: G-3 and G-4: past the allowance nothing may be bought (D-042).
- Acceptance:
  - Given every provider's allowance is used up, when a request is sent,
    then the caller receives a result it can tell apart from a fault, within
    5 seconds (proposed here).
  - Given every provider's allowance is used up, when a request is sent,
    then no paid model is called.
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

- Requirement: The system shall refuse model calls caused by one visitor
  beyond the per-visitor limit.
- Why: G-3, "enforces a per-visitor limit".
- Acceptance:
  - Given a visitor below the limit, when they cause a model call, then it
    is answered.
  - Given a visitor at the limit, when they cause another model call inside
    the period, then it is refused with a distinct "limit reached" result,
    and no model is called.
  - Given a visitor at the limit, when another visitor causes a model call,
    then that call is answered.
- Verified by: test
- Depends on: OQ-013 (the value), OQ-019 (what tells one visitor from
  another, and where the limit is enforced).

### R-023: Daily cap

- Requirement: The system shall refuse model calls from the public demos
  beyond the daily cap.
- Why: G-3, "enforces ... a daily cap".
- Acceptance:
  - Given the public demos are below the daily cap, when a visitor causes a
    model call, then it is answered.
  - Given the public demos have reached the daily cap, when a visitor causes
    a model call, then it is refused with a distinct "limit reached" result
    and no model is called.
  - Given the cap was reached on one day, when the next day begins, then
    calls are answered again.
- Verified by: test
- Depends on: OQ-013 (the value), OQ-014 (the share kept for visitors).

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

- Requirement: The system shall refuse development calls beyond the share
  of the day's allowance set aside for development.
- Why: G-3; a test or eval run must not exhaust what visitors need (OQ-014).
- Acceptance:
  - Given development usage has reached its share of the day's allowance,
    when another development call is sent, then it is refused with a
    distinct "limit reached" result.
  - Given development usage has reached its share, when a production call is
    sent, then it is answered.
- Verified by: test
- Depends on: OQ-014 (the shares, and whether eval runs that gate a
  production deploy count as development).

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
- Depends on: OQ-029 (D-041 says the figure is also published; the brief's
  G-6 does not list it).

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
    lists every provider in use, what it charged in USD, and the total.
  - Given a provider whose usage figure could not be read, when the record
    is produced, then that provider is shown as "not measured", never as
    zero.
- Verified by: test
- Note: publishing the record and keeping its history on the site belong to
  G-6.

### R-031: Spending limit on Railway

- Requirement: The system shall have a spending limit set on the Railway
  account that warns the owner at 5 USD of usage in a month (D-041).
- Why: G-4.
- Acceptance:
  - Given the Railway account, when its usage settings are read, then a
    limit at 5 USD is present.
  - Given the limit's settings, when they are read, then the owner is the
    one notified when it is reached.
- Verified by: test
- Depends on: OQ-017. D-041 asks for a hard cap of 5 USD "if the Hobby plan
  offers one"; Railway's documentation, read on 2026-12-03, gives 10 USD as
  the smallest hard limit, so only an alert is possible at 5 USD.

## Quality requirements

### R-032: Total monthly cost

- Requirement: The total charged by all providers shall be at most 5 USD in
  any calendar month, measured by the monthly cost record (R-030) (D-020).
- Why: G-4, "within 0 to 5 USD a month".
- Acceptance: the record of R-030 shows a total of 5.00 USD or less for the
  month. A month above it is reported to the owner in that record.
- Verified by: monitoring
- Depends on: OQ-015 (the Railway Hobby plan already costs 5 USD a month;
  whether that fee is inside the 5 USD).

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
- Depends on: OQ-002 (whether the workloads fit; not measurable before
  something runs), OQ-016 (a deployed development environment would count
  against the same 0.5 GB). The ceiling is proposed here as a simple guard,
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
  own figure for that day (proposed here), so that our count can be trusted
  to trigger R-019, R-020 and R-023 before the provider refuses.
- Verified by: monitoring
- Note: both numbers are provider limits and live in configuration (R-018).

### R-037: CI usage

- Requirement: CI shall stay within GitHub's free monthly allowance, about
  2,000 minutes on the standard runner (SQ-007), measured from GitHub's own
  usage figure.
- Why: G-1 and G-4: the gate runs on CI, which must stay free.
- Acceptance: the record of R-030 shows the month's CI minutes, and 0.00 USD
  charged for them.
- Verified by: monitoring

### R-038: Telemetry volume within the free plan

- Requirement: Telemetry sent to the store shall stay within the store's
  free plan in any calendar month, measured from the store's own usage
  figures (D-029).
- Why: G-2 and G-4: the store must stay free.
- Acceptance: the record of R-030 shows the month's telemetry usage beside
  the plan's limits, and 0.00 USD charged.
- Verified by: monitoring
- Depends on: OQ-022 (the free plan's limits were read on 2026-12-03 but are
  not yet in ../shared/OPEN_QUESTIONS.md, and what happens above them is not
  stated by the provider).

## Safety and data requirements

### R-039: Two sets of keys

- Requirement: The system shall hold, for every provider, one set of keys
  for development and a separate set for production (brief, constraints).
- Why: G-1 to G-4; the owner's stated rule of 2026-12-03.
- Acceptance:
  - Given any provider in use, when the key record (R-041) is read, then it
    lists at least one development key and one production key, and no key
    listed under both.
  - Given a development key, when it is used from the production
    environment, then the deploy or the call is refused.
- Verified by: test
- Depends on: OQ-014, OQ-016.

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

- Requirement: The system shall not use Google Gemini to answer any request
  in the production environment (D-027).
- Why: G-3, and the brief's constraint; Gemini's free tier trains on what is sent and
  may not be offered to users in the EEA, the UK or Switzerland.
- Acceptance:
  - Given the production model map and fallback list, when they are checked,
    then no entry is a Gemini model.
  - Given all production LLM traces of a day, when the answering models are
    listed, then none is a Gemini model.
- Verified by: test
- Depends on: OQ-024 (whether the rule also covers other models served
  through Google AI Studio, which two of OpenRouter's free models are).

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

### R-046: Prompt and answer text is not stored

- Requirement: The system shall keep the text of prompts and answers out of
  telemetry and out of the gateway's own storage.
- Why: G-2 and G-3. Visitors are not identified and can type anything,
  including personal data; the gateway stores inputs and outputs when its
  logging is on, which is its default (SQ-009; Cloudflare's documentation,
  read 2026-12-03).
- Acceptance:
  - Given a model call with a known marker text in the prompt, when the
    telemetry and the gateway's stored records are searched, then the marker
    is not found.
- Verified by: test
- Depends on: OQ-020. This is the cautious default, proposed here; no
  decision says what an LLM trace may contain, and debugging answers is
  harder without the text.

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

## Interfaces

No schema is given here. Each schema will live at the location the register
names, and all three entries are still Proposed: nothing may be built
against them yet.

| Contract | Interface | Role of platform | Requirements that rest on it |
| --- | --- | --- | --- |
| C-001 | Deployment: how a project describes itself so GitOps can deploy it (register wording; stage 1 has no GitOps, see P-002) | Provides | R-001 to R-006, R-026 to R-028, R-035, R-050 |
| C-002 | Telemetry in: how a service sends metrics, logs and traces | Provides | R-007 to R-014, R-042, R-051 |
| C-009 | Model access: how a service calls a model through the gateway, including the label and the limits | Provides | R-015 to R-025, R-043 to R-046, R-048 |

Some requirements fix what a contract must be able to carry before its
schema exists: a memory budget and an always-on setting (C-001); project,
service, environment and the content of an LLM trace (C-002); the label, the
answering model and the distinct "no capacity" and "limit reached" results
(C-009). P-006 asks the coordinating session to record these.

Not in this spec: C-003 (telemetry out) and C-004 (fault injection), which
platform also provides, belong to G-5 and G-7. C-008 belongs to G-9. Whether
the eval gate makes platform a consumer of C-005 is open (OQ-023).

## Eval plan

None. `platform` has no AI feature, so the evals rule does not apply to it
(D-018). The labelling rules of R-016 are fixed rules checked by tests, not a
model. What platform publishes instead, load-test results, uptime and cost,
belongs to G-6.

## Out of scope

Later slices of the brief, each to be specified before it is built:

- G-5 Telemetry out: read-only query access for `incident-agent` (C-003).
- G-6 Published numbers: load tests, uptime, and publishing cost and memory
  figures with their history. This spec measures cost (R-029, R-030); it
  does not publish it.
- G-7 Fault switch (C-004).
- G-8 Cluster, G-9 Odoo demo, G-10 Cluster faults, G-11 Offline signal:
  stage 2, started when `odoo-copilot` starts (D-024).

Also excluded:

- Everything in the brief's non-goals, among them high availability, visitor
  accounts, model hosting and moving the domain's DNS.
- Databases. The brief's deploy path covers Vercel and Railway only; who
  creates and looks after the Supabase databases of D-002 is open (OQ-025).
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
| R-001 One project description | Not yet written | Not started |
| R-002 Deploy from Git | Not yet written | Not started |
| R-003 Hosting target | Not yet written | Not started |
| R-004 Test gate | Not yet written | Not started |
| R-005 Eval gate | Not yet written | Not started |
| R-006 Keys reach a service only through its environment | Not yet written | Not started |
| R-007 Metrics | Not yet written | Not started |
| R-008 Logs | Not yet written | Not started |
| R-009 Application traces | Not yet written | Not started |
| R-010 LLM traces | Not yet written | Not started |
| R-011 One pipeline, one store | Not yet written | Not started |
| R-012 Telemetry names its source | Not yet written | Not started |
| R-013 Sent at request time only | Not yet written | Not started |
| R-014 A telemetry failure does not fail the request | Not yet written | Not started |
| R-015 One gateway for every model call | Not yet written | Not started |
| R-016 Requests are labelled | Not yet written | Not started |
| R-017 The label picks the model | Not yet written | Not started |
| R-018 The model map is configuration | Not yet written | Not started |
| R-019 Fall back when a quota is used up | Not yet written | Not started |
| R-020 No capacity is reported, not hidden | Not yet written | Not started |
| R-021 The answer names its model | Not yet written | Not started |
| R-022 Per-visitor limit | Not yet written | Not started |
| R-023 Daily cap | Not yet written | Not started |
| R-024 Embeddings use one model | Not yet written | Not started |
| R-025 Development and production calls are told apart | Not yet written | Not started |
| R-026 Railway services sleep when idle | Not yet written | Not started |
| R-027 Nothing stateful on Railway | Not yet written | Not started |
| R-028 Every Railway service states a memory budget | Not yet written | Not started |
| R-029 Memory use is measured | Not yet written | Not started |
| R-030 Monthly cost record | Not yet written | Not started |
| R-031 Spending limit on Railway | Not yet written | Not started |
| R-032 Total monthly cost | Monitoring, not yet set up | Not started |
| R-033 Model spend | Monitoring, not yet set up | Not started |
| R-034 Railway usage within the included credit | Monitoring, not yet set up | Not started |
| R-035 Total Railway memory budget | Not yet written | Not started |
| R-036 Daily model allowance | Monitoring, not yet set up | Not started |
| R-037 CI usage | Monitoring, not yet set up | Not started |
| R-038 Telemetry volume within the free plan | Monitoring, not yet set up | Not started |
| R-039 Two sets of keys | Not yet written | Not started |
| R-040 No key in the repository | Not yet written | Not started |
| R-041 Keys are replaced before production | Not yet written | Not started |
| R-042 No key in telemetry | Not yet written | Not started |
| R-043 Model provider keys stay in the gateway | Not yet written | Not started |
| R-044 Public demos do not depend on Google Gemini | Not yet written | Not started |
| R-045 No provider that trains on prompts | Not yet written | Not started |
| R-046 Prompt and answer text is not stored | Not yet written | Not started |
| R-047 No client or employer data | Not yet written | Not started |
| R-048 Development cannot use up what visitors need | Not yet written | Not started |
| R-049 A service over its memory budget is reported | Not yet written | Not started |
| R-050 No always-on service on Railway | Not yet written | Not started |
| R-051 What an LLM trace states | Not yet written | Not started |

## Open questions

Full text in OPEN_QUESTIONS.md. Each is the owner's to answer or to have
checked; none is assumed here.

| Question | About | Requirements that depend on it |
| --- | --- | --- |
| OQ-002 | Do the stage 1 workloads fit the free tiers? | R-035 |
| OQ-009 | What each consuming project needs from platform | the schemas of C-001, C-002, C-009 |
| OQ-011 | Languages of the client library | R-016 |
| OQ-013 | Values of the per-visitor limit and the daily cap | R-022, R-023 |
| OQ-014 | Sharing the daily allowance between development and production | R-005, R-023, R-039, R-048 |
| OQ-015 | Is the Railway plan's 5 USD fee inside the 5 USD budget? | R-032 |
| OQ-016 | Is development a deployed environment? | R-006, R-035, R-039 |
| OQ-017 | Railway's smallest hard limit is 10 USD, not 5 | R-031 |
| OQ-018 | Deploy path for `site`, whose code is in another repository | R-003 |
| OQ-019 | What tells one visitor from another, and where the limit is enforced | R-022 |
| OQ-020 | May prompt and answer text be stored? | R-046, R-051 |
| OQ-021 | May a caller set the label or the model? Is "documents with images" a label? | R-016 |
| OQ-022 | Free-plan limits of the telemetry store | R-038 |
| OQ-023 | How the gate learns an eval result (C-005) | R-005 |
| OQ-024 | Does the Gemini rule cover models served through Google AI Studio? | R-044 |
| OQ-025 | Who owns the Supabase databases? | none; out of scope until answered |
| OQ-026 | Where CI definitions may live, given a project writes only in its folder | R-002, R-004, R-005, R-040 (design, not wording) |
| OQ-027 | Unconfirmed gateway facts: label routing on a free account, embeddings and images through it, keys | R-015, R-024, R-043 |
| OQ-028 | Fallback model for each label, and SambaNova | R-017, R-019 |
| OQ-029 | Is the measured memory figure published, and under which goal? | R-029 |

Numbers proposed here, which no decision gives: telemetry readable within 5
minutes (R-007 to R-009); telemetry sent within 30 seconds of a request
(R-013); at most 1 second added when the store is unreachable (R-014); "no
capacity" returned within 5 seconds (R-020); the 0.5 GB ceiling on the sum
of memory budgets (R-035); our usage count within 5 percent of the
provider's (R-036); the month as a calendar month and the day as a UTC day
(Glossary).

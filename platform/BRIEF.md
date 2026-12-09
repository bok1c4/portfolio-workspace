# Brief: platform

- Status: Approved 2026-12-03
- Last updated: 2026-12-09
- Amended: 2026-12-03, one constraint shortened with the owner's approval
  in chat (OQ-043); 2026-12-06, goal G-12 added, approved by the owner
  in chat ("Approve G-12"; OQ-067, OQ-025); 2026-12-07, G-6 names the
  memory figures, approved by the owner in chat ("Go with recommended
  options"; OQ-029); 2026-12-08, stage 2 brought forward: goals G-8 to
  G-11, four non-goals, the budget and hosting constraints and the order
  of delivery, approved by the owner in chat ("Approve brief"; OQ-080);
  2026-12-09, goal G-13, a project's service on the cluster, with the
  non-goals on other projects' backends and on backups and the order of
  delivery, approved by the owner in chat ("Approve G-13"; OQ-090)

Drafted by the coordinating session at the owner's request from the decisions
in ../shared/DECISIONS.md, and approved by the owner in chat on 2026-12-03.
The approval covers the non-goals, the ownership stated in G-3 and the order
of delivery, which no earlier decision covered.

## Purpose

`platform` is the shared ground every other project stands on. It defines how
a project is deployed, how it reports what it is doing, how it calls a model,
and what it costs to run, so that no project has to solve these on its own and
all of them can be measured the same way.

It is mostly configuration, pipelines and a small amount of shared code. It
has no AI feature of its own (D-018).

## Goals

Stage 1, on managed hosting (D-002). Goals G-1 to G-4 are the "minimal
platform" that `ask-boris` and `evals` need first (D-022).

- **G-1 Deploy path.** A project describes itself once and is deployed to
  Vercel or Railway from Git. A failed test or eval run blocks the deploy
  (D-033, C-001).
- **G-2 Telemetry in.** Any service sends metrics, logs, application traces
  and LLM traces through one pipeline to one store, at request time only
  (D-029, C-002).
- **G-3 Model access.** Every model call in the workspace goes through one
  gateway that picks a free model from the request's label, falls back when a
  quota is used up, and enforces a per-visitor limit and a daily cap (D-003,
  D-025 to D-028, D-042, D-043). `platform` owns the gateway's configuration
  and the shared client library that labels requests (C-009). The languages
  that library exists in are open (OQ-011).
- **G-4 Budget.** The whole workspace runs within 0 to 5 USD a month (D-020),
  under the Railway rules (D-041), with the cost measured, not assumed.
- **G-5 Telemetry out.** `incident-agent` can query metrics, logs and traces
  with read-only access (D-029, C-003).
- **G-6 Published numbers.** Load-test results, uptime, cost and each
  Railway service's highest memory against its budget are published on the
  site and kept as history (D-018, D-032, D-041).
- **G-7 Fault switch.** A fault can be injected at application level and is
  recorded, without the agent seeing which one (D-013, D-031, C-004).
- **G-12 Databases.** A project that needs Postgres with vector search gets
  a database in development and one in production, at a cost of 0, and
  receives its connection details as keys named in its description (D-054,
  C-011).

Stage 2, on the owner's home server (D-002). It is set up from 2026-12-09,
before `odoo-copilot` is built, so that the cluster is ready when the Odoo
definition exists (D-024 as amended on 2026-12-08, P-022).

- **G-8 Cluster.** A single-node k3s cluster on the home server.
  What runs on it is what this repository says: a change reaches the
  cluster only by being merged, and nothing is changed on the cluster by
  hand (GitOps, D-030). Its secrets are kept sealed in the repository, and
  the key that unseals them is backed up outside the cluster (D-030). It
  sends metrics, logs and traces to the same telemetry store as stage 1
  (D-029). It is reached from the internet through a Cloudflare Tunnel run
  inside the cluster, which opens no port on the home network (D-035). For
  that, the domain's DNS moves to Cloudflare, confirmed by the owner on
  2026-12-08 and carried out by the owner, with the site kept up during
  the move.
- **G-9 Odoo demo.** The cluster runs the one shared Odoo demo instance from
  the definition `odoo-copilot` owns (D-015, C-008), with a separate
  database for each project that uses it, `odoo-copilot` and `doc-intake`
  (D-004). It is built once C-008 exists. Until then a sample service
  proves the path from a merged change to a visitor.
- **G-10 Cluster faults.** Faults from `incident-agent`'s catalogue can be
  injected at cluster level and are recorded, without the agent seeing
  which one (D-013, D-031, C-004). Built when `incident-agent` needs it.
- **G-11 Offline signal.** The home server is meant to run all the time, on
  a best-effort basis (owner, 2026-12-08). The site can tell whether its
  demos can be reached, through a health address behind the tunnel, and
  shows a demo as offline with a recorded demo in its place when they
  cannot (D-036, C-013). The site itself stays on stage 1 hosting and is
  up when the home server is not (D-002).
- **G-13 A project's service on the cluster.** A project's service may run
  on the cluster when the owner decides so for that project (SQ-016). The
  first is `odoo-copilot`'s backend, its agent and MCP server, with its
  audit log and retrieval index in the cluster's Postgres with vector
  search (owner, 2026-12-09, its OQ-019 and OQ-021). Such a service is
  deployed from this repository like everything else on the cluster, but
  only once its tests and its eval run have passed (D-033). It is kept
  apart from the rest of the cluster, reaching only what it needs, with
  its own database and memory limits. It holds production keys once it
  is live. Built after G-8 and G-11 are set up, for `odoo-copilot`'s
  going live.

For every goal: documented well enough that another engineer can follow the
decisions.

## Non-goals

- Application code, data or eval sets of any other project.
- Hosting the public site. Vercel hosts it; `platform` only defines its
  deploy path.
- High availability. One node, one region, and demos that may be asleep or
  offline are accepted.
- Any paid service beyond the Railway plan already paid for.
- A self-hosted telemetry stack in stage 1, and a second telemetry store in
  stage 2.
- Local models, or any model hosting.
- Remediation of faults. Investigation belongs to `incident-agent`, and
  nothing repairs automatically (D-014).
- User accounts or sign-in for demo visitors. Visitors are limited by rate,
  not identified.
- Carrying out the move of the domain's DNS. The owner confirmed it on
  2026-12-08 as part of stage 2 (D-035) and makes it at the registrar;
  `platform` only states the records that must exist before and after,
  the site's and the domain's mail.
- Backups of the Odoo demo's data, or of a project's data on the cluster.
  The Odoo data is synthetic and is rebuilt from its definition (C-008);
  a project's data there, `odoo-copilot`'s audit log and index included,
  is lost when the cluster is rebuilt, and the project accepts that. The
  key that unseals the cluster's secrets is the one thing backed up
  (D-030).
- Hosting a project's service on the cluster without the owner's decision
  for that project (SQ-016; G-13). `odoo-copilot`'s was decided on
  2026-12-09.
- Describing the home server in this repository, which is public. What the
  cluster needs from it is stated as capacity requirements in the spec.

## Constraints

- Budget: 0 to 5 USD a month in total (D-020). Stage 2 adds no paid
  service. The home server's electricity is not counted, as the domain's
  yearly fee is not (owner, 2026-12-08; OQ-015).
- Hosting: Vercel, Railway, Neon and GitHub Actions in stage 1; the home
  server in stage 2 (D-002). How much memory and disk the cluster may use
  is stated in the spec (SQ-014).
- Railway: services sleep when idle, a spending cap is set, nothing stateful
  runs there, and each service has a measured memory budget (D-041).
- Free tiers change without notice. The model for each label and every
  provider limit lives in configuration, not in code.
- Public demos do not depend on Google Gemini (D-027).
- Keys: every provider has two separate sets of keys, one for development
  and one for production, stated by the owner on 2026-12-03. Keys used while
  building and testing are replaced with new ones before production. No key
  is ever committed to the repository.
- Language for any service this project writes: Go (D-001).
- Every interface to another project is recorded in ../shared/CONTRACTS.md
  before anything is built against it. All nine are still Proposed.
- No client or employer code, data, or schemas. Demo data is synthetic.
- Work is gated: this brief, then the spec, then the design, then code.

## Order of delivery

1. G-1 to G-4: the minimal platform, so `ask-boris` and `evals` can deploy,
   call a model and be observed.
2. G-5 to G-7: published numbers, read access and the fault switch.
3. G-8 and G-11, the cluster with its tunnel and offline signal, from
   2026-12-09 with a sample service; it does not wait for G-5 to G-7.
   G-9 once C-008 exists; G-10 when `incident-agent` needs it. G-13 after
   G-8 and G-11 are set up, for `odoo-copilot`'s going live.

## Open questions

See OPEN_QUESTIONS.md. The ones this brief depends on:

- OQ-002: do the stage 1 workloads fit the free tiers?
- OQ-011: in which languages does the shared client library exist?
- OQ-013: what per-visitor limit and daily cap protect the public demos?
- OQ-014: how is the daily quota shared between development and production?

## Cross-project decisions that bind this project

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md
(all currently Proposed).

- Provides log aggregation alongside metrics (D-011).
- Owns one tracing pipeline carrying application and LLM traces (D-012).
- Owns the fault injection mechanism. The fault catalogue and ground-truth
  labels belong to incident-agent (D-013, C-004).
- Runs the Odoo demo instance from the definition odoo-copilot owns
  (D-015, C-008).
- Has no AI feature, so the evals rule does not apply. Publishes load-test
  results, uptime and cost instead (D-018).
- Hosting is staged (D-002) within a budget of 0 to 5 USD a month (D-020),
  and the home server's cluster is set up from 2026-12-09, before
  odoo-copilot is built (D-024, amendment proposed as P-022).
- Models are free ones behind Cloudflare AI Gateway, chosen by a label set
  in a shared client library (D-003, D-025 to D-028). Workers AI comes
  first, then OpenRouter's free models, with a starting model for each label
  (D-042, D-043).
- Tools: Grafana Cloud with OpenTelemetry, Argo CD with Sealed Secrets,
  Chaos Mesh, k6, UptimeRobot, GitHub Actions (D-029 to D-033).
- Home server: reached through a Cloudflare Tunnel (D-035), with no open
  port, and an offline state on the site (D-036).
- Railway is used under four rules (D-041).

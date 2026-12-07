# Brief: platform

- Status: Approved 2026-12-03
- Last updated: 2026-12-07
- Amended: 2026-12-03, one constraint shortened with the owner's approval
  in chat (OQ-043); 2026-12-06, goal G-12 added, approved by the owner
  in chat ("Approve G-12"; OQ-067, OQ-025); 2026-12-07, G-6 names the
  memory figures, approved by the owner in chat ("Go with recommended
  options"; OQ-029)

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

Stage 2, on the laptop, started when `odoo-copilot` starts (D-024).

- **G-8 Cluster.** A single-node k3s cluster on the laptop, deployed by
  GitOps, reachable from the internet without opening the home network
  (D-030, D-034, D-035).
- **G-9 Odoo demo.** The cluster runs the Odoo demo from the definition
  `odoo-copilot` owns (D-015, C-008).
- **G-10 Cluster faults.** Faults can be injected at cluster level (D-031).
- **G-11 Offline signal.** The site can tell whether the laptop is reachable,
  so it can show a demo as offline (D-036).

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
- Moving the domain's DNS. That is a separate step the owner confirms
  (D-035).

## Constraints

- Budget: 0 to 5 USD a month in total (D-020).
- Hosting: Vercel, Railway, Supabase and GitHub Actions in stage 1; the
  laptop in stage 2 (D-002). The laptop has about 14.5 GB of usable memory
  and one disk (SQ-008, SQ-014).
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
3. G-8 to G-11: the laptop cluster, when `odoo-copilot` starts.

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
  and the laptop cluster is set up when odoo-copilot starts (D-024).
- Models are free ones behind Cloudflare AI Gateway, chosen by a label set
  in a shared client library (D-003, D-025 to D-028). Workers AI comes
  first, then OpenRouter's free models, with a starting model for each label
  (D-042, D-043).
- Tools: Grafana Cloud with OpenTelemetry, Argo CD with Sealed Secrets,
  Chaos Mesh, k6, UptimeRobot, GitHub Actions (D-029 to D-033).
- Laptop: Ubuntu Server 26.04 LTS, reached through a Cloudflare Tunnel, with
  an offline state on the site (D-034 to D-036).
- Railway is used under four rules (D-041).

# platform

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

Shared infrastructure every other project stands on: how a project is
deployed, how it reports what it is doing, how it calls a model, and what it
costs to run. The approved brief is in BRIEF.md.

## Boundaries

### This project owns

- The deploy path and its gate on tests and evals.
- Metrics, logs and one tracing pipeline for application and LLM traces.
- The model gateway's configuration and the shared client library that
  labels requests.
- Load testing, uptime and cost reporting.
- The fault injection mechanism.
- The k3s cluster on the laptop and GitOps, in stage 2.

### This project must not touch

- Application code, data, or evals belonging to ask-boris, odoo-copilot,
  doc-intake or incident-agent.
- Anything outside this folder. A project session writes only inside
  platform/.
- Anything in shared/. Propose the change in OPEN_QUESTIONS.md under
  "Proposed changes to shared/"; the coordinating session makes it.
- Client or employer code, data, or schemas. Demo data is synthetic.

Ownership lines above come from the brief approved on 2026-12-03. Where
ownership between projects is unclear it is listed in OPEN_QUESTIONS.md, not
assumed.

## Files in this folder

- BRIEF.md: why. Goals, non-goals, constraints. Must be approved before the spec.
- SPEC.md: what. Numbered, testable requirements. Must be approved before any design.
- STATUS.md: current phase and what has been approved.
- CHANGELOG.md: what changed and when.
- OPEN_QUESTIONS.md: unknowns, and proposed changes to shared/.
- docs/adr/: architecture decision records (template in ../shared/CONVENTIONS.md).

## Gates

No spec before an approved brief. No design before an approved spec. No code
before an approved design document. Tests and eval cases name the requirement
they prove.
Check STATUS.md before starting work.

## Cross-project decisions that bind this project

Accepted by the owner on 2026-12-03. Full text in ../shared/DECISIONS.md; interfaces
in ../shared/CONTRACTS.md (C-001, C-002 and C-009 Active since 2026-12-05,
D-069).

- Provides log aggregation alongside metrics (D-011).
- Owns one tracing pipeline carrying application and LLM traces (D-012).
- Owns the fault injection mechanism. The fault catalogue and ground-truth
  labels belong to incident-agent (D-013, C-004).
- Runs the Odoo demo instance from the definition odoo-copilot owns
  (D-015, C-008).
- Has no AI feature, so the evals rule does not apply. Publishes load-test
  results, uptime and cost instead (D-018).
- Hosting is staged (D-002) within a budget of 0 to 5 USD a month (D-020).
  Stage 1 is managed free tiers: Vercel, Railway, Supabase, GitHub Actions.
  The k3s cluster and GitOps in this project's original description are
  stage 2, added later for the Odoo demo and cluster-level fault injection.

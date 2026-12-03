# Brief: platform

- Status: Draft, not approved
- Last updated: 2026-12-03

This brief contains only what the owner stated when the workspace was
initialized. Everything else is an open question in OPEN_QUESTIONS.md.

## Purpose

Shared infrastructure: k3s cluster, GitOps, load testing, metrics, LLM tracing. Everything else deploys onto it.

## Goals

- Provide the shared infrastructure the other four projects deploy onto.
- Provide a k3s cluster, GitOps, load testing, metrics and LLM tracing.
- Run live on the internet.
- Publish its own eval results and metrics.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- Every other project deploys onto this one, so its interfaces to them must be
  recorded as contracts.
- No client or employer code, data, or schemas. Demo data is synthetic.
- Every AI feature ships with an eval set and a published result.
- Interfaces to other projects exist only once recorded in
  ../shared/CONTRACTS.md.
- Undecided cross-project decisions that affect this project are tracked in
  ../shared/DECISIONS.md and must not be assumed.

## Open questions

See OPEN_QUESTIONS.md.

## Cross-project decisions that bind this project

Accepted by the owner on 2026-12-03. Full text in ../shared/DECISIONS.md; interfaces
in ../shared/CONTRACTS.md (all currently Proposed).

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

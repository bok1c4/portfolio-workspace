# Brief: ask-boris

- Status: Draft, not approved
- Last updated: 2026-12-03

This brief contains only what the owner stated when the workspace was
initialized. Everything else is an open question in OPEN_QUESTIONS.md.

## Purpose

RAG agent on the owner's portfolio site answering questions about the owner's work, with citations and published evals.

## Goals

- Answer questions about the owner's work on the portfolio site.
- Give citations with answers.
- Publish evals.
- Run live on the internet.
- Publish its own eval results and metrics.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- Deploys onto platform.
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

- The portfolio site is a separate project, site/. This project provides
  question answering to it (D-017, C-006) and does not own the site.
- Evals run through the shared harness in evals/ (D-010, C-005).

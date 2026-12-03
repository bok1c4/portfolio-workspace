# Brief: evals

- Status: Draft, not approved
- Last updated: 2026-12-03

This project was created by decision (D-010 in ../shared/DECISIONS.md). This brief
contains only what the owner has decided. Everything else is an open question
in OPEN_QUESTIONS.md.

## Purpose

Shared eval harness: runs each project's eval set in CI, gates deploys on the result, and produces the results that get published.

## Goals

- Run each project's eval set in CI.
- Gate deploys on the result.
- Produce results that the site publishes.
- Run live on the internet.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- Shared by every project with an AI feature, so its interface is a contract
  (C-005).
- Deploys onto platform.
- No client or employer code, data, or schemas. Demo data is synthetic.
- Interfaces to other projects exist only once recorded in
  ../shared/CONTRACTS.md.
- Undecided cross-project decisions that affect this project are tracked in
  ../shared/DECISIONS.md and must not be assumed.

## Open questions

See OPEN_QUESTIONS.md.

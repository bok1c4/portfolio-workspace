# Brief: site

- Status: Draft, not approved
- Last updated: 2026-12-03

This project was created by decision (D-017 in ../shared/DECISIONS.md). This brief
contains only what the owner has decided. Everything else is an open question
in OPEN_QUESTIONS.md.

## Purpose

Public portfolio site: the single entry point, hosting each project's demo, eval page, and architecture and decisions page.

## Goals

- Be the single public entry point to the portfolio.
- Host each project's demo, eval page, and architecture and decisions page.
- Publish every project's eval results.
- Run live on the internet.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- More than one project depends on it, so its interfaces are contracts (C-005,
  C-006).
- Deploys onto platform.
- No client or employer code, data, or schemas. Demo data is synthetic.
- Interfaces to other projects exist only once recorded in
  ../shared/CONTRACTS.md.
- Undecided cross-project decisions that affect this project are tracked in
  ../shared/DECISIONS.md and must not be assumed.

## Open questions

See OPEN_QUESTIONS.md.

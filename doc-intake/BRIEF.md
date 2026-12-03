# Brief: doc-intake

- Status: Draft, not approved
- Last updated: 2026-12-03

This brief contains only what the owner stated when the workspace was
initialized. Everything else is an open question in OPEN_QUESTIONS.md.

## Purpose

Documents (PDF/scans) to structured data to draft Odoo records, with a human review queue and accuracy metrics.

## Goals

- Turn documents (PDF and scans) into structured data.
- Turn that structured data into draft Odoo records.
- Provide a human review queue.
- Report accuracy metrics.
- Run live on the internet.
- Publish its own eval results and metrics.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- Produces draft records, with human review.
- Documents used are synthetic.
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

- One Odoo instance, with a separate database per project (D-004).
- Writes to Odoo only through odoo-copilot's MCP server, never directly
  (D-016, C-007).
- Does not own or configure the Odoo demo instance (D-015).
- Evals run through the shared harness in evals/ (D-010, C-005).

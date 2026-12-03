# Brief: odoo-copilot

- Status: Draft, not approved
- Last updated: 2026-12-03

This brief contains only what the owner stated when the workspace was
initialized. Everything else is an open question in OPEN_QUESTIONS.md.

## Purpose

MCP server and chat UI that lets an agent query and act on a demo Odoo instance: read-only by default, approval before writes, audit log.

## Goals

- Let an agent query a demo Odoo instance through an MCP server and a chat UI.
- Let the agent act on that instance, with approval before any write.
- Keep an audit log.
- Run live on the internet.
- Publish its own eval results and metrics.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- Read-only by default.
- No write without approval.
- Works against a demo Odoo instance only.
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
- Owns the Odoo demo definition: version, modules, seed data, reset job.
  platform runs it (D-015, C-008).
- Is the only write path into Odoo. doc-intake creates draft records through
  this project's MCP server (D-016, C-007).
- Evals run through the shared harness in evals/ (D-010, C-005).

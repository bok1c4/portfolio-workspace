# ADR-0001: One Python service for the agent and the MCP server

- Status: Accepted 2026-12-09, with the design's approval
- Date: 2026-12-09
- Related: D-001, D-053, R-101, R-122, OQ-028

## Context

The agent calls models through platform's library, which is Python only
(D-053). The MCP server, the approval step, the audit log and C-007's tools
all use the same Odoo client, the same proposal store and the same audit
database. D-001 makes Go the language for services outside the AI layer.
Memory on the home server is short, and the long-running containers are
held to 1,792 MiB together (R-101).

## Decision

The agent, the MCP server, approvals, the audit log, retrieval, the import
repair and C-007's tools are one Python service, in one container with one
replica. The reset job and the seed generator are Python too, in their own
image.

## Alternatives considered

- **An MCP server in Go beside a Python agent.**
  - It keeps D-001 to the letter.
  - But it costs a second container's memory, a second Odoo client and a
    network hop between two services that share every table.
  - And the proposal store would cross a process boundary, which makes
    "only the person can approve" harder to prove.
- **Odoo's own Python, as an Odoo module.** It runs inside Odoo, but the
  brief's non-goal rules out custom Odoo modules, and a company's Odoo could
  not take it.

## Consequences

- One image, one deploy, one place to prove R-011.
- **This design's reading of D-001,** for the owner to confirm with the
  design's approval: D-001 does not apply, because this service is in the AI
  layer. The coordinating session then notes it on D-001. This answers
  OQ-028.
- Choosing the three tools for each step is code, not a model call.
- The MCP server cannot be offered as a small separate binary. A company
  runs the same image with only its MCP endpoint configured.

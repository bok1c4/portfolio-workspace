# Open questions: odoo-copilot

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-001** (2026-12-03) What are the non-goals of this project? None were stated at initialization.
- **OQ-003** (2026-12-03) Which project owns and hosts the demo Odoo instance, and which Odoo version and edition?
- **OQ-004** (2026-12-03) Which Odoo modules and models are in scope for queries and for writes?
- **OQ-005** (2026-12-03) Who approves a write (the chat user or a separate role), and where does the approval happen?
- **OQ-006** (2026-12-03) Where is the audit log stored, what does it record, and is any of it public?
- **OQ-007** (2026-12-03) Is the chat UI standalone or embedded in the portfolio site?
- **OQ-008** (2026-12-03) How do public visitors use a live instance safely (access control, resetting demo data)?
- **OQ-010** (2026-12-03) Which model providers, and are local models used? Tracked as D-003.
- **OQ-011** (2026-12-03) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
- **OQ-012** (2026-12-03) What does the eval set measure, and where are results published?

## Resolved

- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Do odoo-copilot and doc-intake share one Odoo demo instance? Tracked as D-004 in ../shared/DECISIONS.md.
  Answer: One instance, separate database per project (D-004). Accepted by the owner.
- **OQ-009** (raised 2026-12-03, resolved 2026-12-03) Does doc-intake create its draft records through this project's MCP server? If so it is an interface for ../shared/CONTRACTS.md.
  Answer: Yes (D-016, C-007). Accepted by the owner.

## Proposed changes to shared/

None yet. Add proposals here; the coordinating session applies them.

# Open questions: doc-intake

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-001** (2026-12-03) What are the non-goals of this project? None were stated at initialization.
- **OQ-003** (2026-12-03) Which document types are in scope?
- **OQ-004** (2026-12-03) Which Odoo records are drafted from them?
- **OQ-006** (2026-12-03) Where do the synthetic documents come from, and how is ground truth for accuracy produced?
- **OQ-007** (2026-12-03) How are the accuracy metrics defined, and where are they published?
- **OQ-008** (2026-12-03) Who acts as the human reviewer in a public demo, and what can a reviewer change?
- **OQ-009** (2026-12-03) Which extraction approach and model providers, and are local models used? Tracked as D-003.
- **OQ-010** (2026-12-03) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
- **OQ-011** (2026-12-03) What does this project need from platform? Each becomes an entry in ../shared/CONTRACTS.md.

## Resolved

- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Do doc-intake and odoo-copilot share one Odoo demo instance? Tracked as D-004 in ../shared/DECISIONS.md.
  Answer: One instance, separate database per project (D-004). Accepted by the owner.
- **OQ-005** (raised 2026-12-03, resolved 2026-12-03) How are draft records written to Odoo: directly, or through odoo-copilot's MCP server? Either way it may be an interface for ../shared/CONTRACTS.md.
  Answer: Through odoo-copilot's MCP server, never directly (D-016, C-007). Accepted by the owner.

## Proposed changes to shared/

None yet. Add proposals here; the coordinating session applies them.

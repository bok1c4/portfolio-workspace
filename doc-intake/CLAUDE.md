# doc-intake

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

Documents (PDF/scans) to structured data to draft Odoo records, with a human review queue and accuracy metrics.

## Boundaries

### This project owns

- The pipeline from documents (PDF/scans) to structured data.
- Drafting Odoo records from that data.
- The human review queue.
- Its accuracy metrics.

### This project must not touch

- Odoo records beyond drafts. Only draft records are in the stated scope.
- Platform infrastructure. It is consumed, not modified.
- Other projects' code, data, or evals.
- Anything outside this folder. A project session writes only inside
  doc-intake/.
- Anything in shared/. Propose the change in OPEN_QUESTIONS.md under
  "Proposed changes to shared/"; the coordinating session makes it.
- Client or employer code, data, or schemas. Demo data is synthetic.

Ownership lines above come only from the project description given at
initialization. Where ownership between projects is unclear it is listed in
OPEN_QUESTIONS.md, not assumed.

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
in ../shared/CONTRACTS.md, which gives each one's status. The fuller list is in
BRIEF.md.

- One Odoo instance, with a separate database per project (D-004).
- Writes to Odoo only through odoo-copilot's MCP server, never directly
  (D-016, C-007).
- Does not own or configure the Odoo demo instance (D-015).
- Evals run through the shared harness in evals/ (D-010, C-005).

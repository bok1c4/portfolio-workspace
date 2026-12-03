# odoo-copilot

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

MCP server and chat UI that lets an agent query and act on a demo Odoo instance: read-only by default, approval before writes, audit log.

## Boundaries

### This project owns

- The MCP server for Odoo.
- The chat UI.
- The approval step before writes.
- The audit log.

### This project must not touch

- Any Odoo instance other than the demo instance.
- Platform infrastructure. It is consumed, not modified.
- Other projects' code, data, or evals.
- Anything outside this folder. A project session writes only inside
  odoo-copilot/.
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
in ../shared/CONTRACTS.md (all currently Proposed).

- One Odoo instance, with a separate database per project (D-004).
- Owns the Odoo demo definition: version, modules, seed data, reset job.
  platform runs it (D-015, C-008).
- Is the only write path into Odoo. doc-intake creates draft records through
  this project's MCP server (D-016, C-007).
- Evals run through the shared harness in evals/ (D-010, C-005).

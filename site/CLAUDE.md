# site

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

Public portfolio site: the single entry point, hosting each project's demo, eval page, and architecture and decisions page.

## Boundaries

### This project owns

- The public site and its pages.
- The published eval pages for every project.
- The place where the ask-boris chat appears.

### This project must not touch

- The agents and services behind the demos. They belong to their own projects.
- Eval results themselves. The site shows them; evals produces them.
- Platform infrastructure. It is consumed, not modified.
- Anything outside this folder. A project session writes only inside
  site/.
- Anything in shared/. Propose the change in OPEN_QUESTIONS.md under
  "Proposed changes to shared/"; the coordinating session makes it.
- Client or employer code, data, or schemas. Demo data is synthetic.

Where ownership between projects is unclear it is listed in OPEN_QUESTIONS.md,
not assumed.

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

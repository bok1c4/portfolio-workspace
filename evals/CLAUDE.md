# evals

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

Shared eval harness: runs each project's eval set in CI, gates deploys on the result, and produces the results that get published.

## Boundaries

### This project owns

- The eval harness: running an eval set and scoring it.
- The eval result format (contract C-005).
- The deploy gate that blocks a release when a result is below threshold.

### This project must not touch

- The AI features being evaluated. They belong to their own projects.
- Platform infrastructure. It is consumed, not modified.
- Anything outside this folder. A project session writes only inside
  evals/.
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

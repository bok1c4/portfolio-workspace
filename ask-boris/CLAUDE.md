# ask-boris

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

RAG agent on the owner's portfolio site answering questions about the owner's work, with citations and published evals.

## Boundaries

### This project owns

- The RAG agent that answers questions about the owner's work.
- Its citations.
- Its eval set and published eval results.

### This project must not touch

- Platform infrastructure (cluster, GitOps, metrics, tracing). It is consumed,
  not modified.
- Other projects' code, data, or evals.
- Anything outside this folder. A project session writes only inside
  ask-boris/.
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

- The portfolio site is a separate project, site/. This project provides
  question answering to it (D-017, C-006) and does not own the site.
- Evals run through the shared harness in evals/ (D-010, C-005).

# incident-agent

Shared rules for every session live in [../CLAUDE.md](../CLAUDE.md). Read that
file first. This file only adds what is specific to this project.

## Purpose

Agent that investigates injected faults on the platform using metrics, logs and traces.

## Boundaries

### This project owns

- The agent that investigates injected faults.
- Its eval set and published eval results.

### This project must not touch

- Platform infrastructure and configuration. The agent reads metrics, logs and
  traces; changing the platform is not in the stated scope.
- Other projects' code, data, or evals.
- Anything outside this folder. A project session writes only inside
  incident-agent/.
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

- Investigates only, with read-only access. Remediation is a non-goal for now
  (D-014).
- Owns the fault catalogue and the ground-truth labels, which the agent itself
  must never see. platform owns the injection mechanism (D-013, C-004).
- Logs come from platform (D-011). Traces are application and LLM traces from
  one platform pipeline; this project mainly reads application traces
  (D-012, C-003).
- Evals run through the shared harness in evals/ (D-010, C-005).
- Until stage 2 of D-002 there is no cluster: faults are injected at
  application level first, cluster level later.

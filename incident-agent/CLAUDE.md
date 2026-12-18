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

Full text in ../shared/DECISIONS.md; interfaces in ../shared/CONTRACTS.md.
The fuller list is in BRIEF.md.

- Investigates only, with read-only access. Remediation is a non-goal for now
  (D-014).
- Owns the fault catalogue and the ground-truth labels, which the agent itself
  must never see. platform owns the injection mechanism: an application-level
  switch in stage 1, Chaos Mesh on the cluster in stage 2 (D-013, D-031,
  C-004, Proposed).
- Metrics, logs and traces are in Grafana Cloud and are read with a read-only
  token (D-011, D-029, C-003, Proposed). Traces are application and LLM
  traces from one platform pipeline; this project mainly reads application
  traces (D-012).
- Models are free hosted ones, called only through platform's Python library
  (D-003, D-053, C-009).
- Evals run through the shared harness in evals/ (D-010, C-005).
- The cluster of stage 2 is set up from 2026-12-09 (D-024).

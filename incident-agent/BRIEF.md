# Brief: incident-agent

- Status: Draft, not approved
- Last updated: 2026-12-03

This brief contains only what the owner stated when the workspace was
initialized. Everything else is an open question in OPEN_QUESTIONS.md.

## Purpose

Agent that investigates injected faults on the platform using metrics, logs and traces.

## Goals

- Investigate injected faults on the platform.
- Use metrics, logs and traces to do so.
- Run live on the internet.
- Publish its own eval results and metrics.
- Be documented well enough that another engineer can follow the decisions.

## Non-goals

None stated yet. Open question: see OPEN_QUESTIONS.md (OQ-001).

## Constraints

- Faults are injected, not real incidents.
- Runs against platform and deploys onto it.
- No client or employer code, data, or schemas. Demo data is synthetic.
- Every AI feature ships with an eval set and a published result.
- Interfaces to other projects exist only once recorded in
  ../shared/CONTRACTS.md.
- Undecided cross-project decisions that affect this project are tracked in
  ../shared/DECISIONS.md and must not be assumed.

## Open questions

See OPEN_QUESTIONS.md.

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

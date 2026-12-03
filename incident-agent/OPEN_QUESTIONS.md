# Open questions: incident-agent

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-001** (2026-12-03) What are the non-goals of this project? None were stated at initialization.
- **OQ-004** (2026-12-03) Which faults are in the catalogue?
- **OQ-005** (2026-12-03) How does the agent get metrics, logs and traces from platform, and is that access read-only? This is an interface for ../shared/CONTRACTS.md.
- **OQ-008** (2026-12-03) What starts an investigation: an alert, a schedule, or a person?
- **OQ-009** (2026-12-03) How is an investigation scored, and where are eval results published?
- **OQ-010** (2026-12-03) Which model providers, and are local models used? Tracked as D-003 in ../shared/DECISIONS.md.
- **OQ-011** (2026-12-03) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.

## Resolved

- **OQ-002** (raised 2026-12-03, resolved 2026-12-03) Does the agent only investigate, or does it also remediate? Only investigation was stated.
  Answer: Investigate only; remediation is a non-goal for now (D-014). Accepted by the owner.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-03) Who injects the faults, and which project owns fault injection: incident-agent or platform?
  Answer: platform injects; incident-agent owns the catalogue and labels (D-013). Accepted by the owner.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-03) Logs are not in platform's stated scope (metrics and LLM tracing are). Who provides logs?
  Answer: platform provides logs (D-011). Accepted by the owner.
- **OQ-007** (raised 2026-12-03, resolved 2026-12-03) Are 'traces' the LLM traces platform provides, or distributed application traces?
  Answer: Both kinds on one platform pipeline; this project mainly reads application traces (D-012). Accepted by the owner.

## Proposed changes to shared/

None yet. Add proposals here; the coordinating session applies them.

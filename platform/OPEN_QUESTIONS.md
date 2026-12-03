# Open questions: platform

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-002** (2026-12-03) Do the stage 1 workloads fit the free tiers chosen in D-002? The limits were checked on 2026-12-03 (SQ-007 in ../shared/OPEN_QUESTIONS.md); Railway is the tight one. To be answered in the spec with measured numbers.
- **OQ-009** (2026-12-03) What does each consuming project need from platform (deploy interface, telemetry access)? Each becomes an entry in ../shared/CONTRACTS.md.
- **OQ-011** (2026-12-03) In which languages must the shared client library that labels requests exist? `platform` owns it (approved brief, C-009). The AI layer may not be written in Go, since D-001 covers only services outside it.
- **OQ-013** (2026-12-03) What per-visitor limit and daily cap protect the public demos? Depends on the providers' real quotas (SQ-009).
- **OQ-014** (2026-12-03) Free quotas are counted per account, not per key, so development and eval runs draw from the same daily quota as the public demos. How is the quota shared between the two sets of keys, so that a test run cannot exhaust what visitors need?

## Resolved

- **OQ-001** (raised 2026-12-03, resolved 2026-12-03) What are the non-goals of this project? None were stated at initialization.
  Answer: The list in BRIEF.md, approved by the owner with the brief.
- **OQ-012** (raised 2026-12-03, resolved 2026-12-03) Is the order of delivery proposed in BRIEF.md right?
  Answer: Yes: the minimal platform (G-1 to G-4), then G-5 to G-7, then the laptop cluster. Approved by the owner with the brief.
- **OQ-003** (raised 2026-12-03, resolved 2026-12-03) Which tools implement GitOps, load testing, metrics and LLM tracing? None were named.
  Answer: Argo CD, k6, Grafana Cloud with OpenTelemetry, and LLM traces in the same pipeline (D-029 to D-033). Approved by the owner.
- **OQ-010** (raised 2026-12-03, resolved 2026-12-03) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.
  Answer: Go (D-001). Decided by the owner.
- **OQ-004** (raised 2026-12-03, resolved 2026-12-03) Does platform provide log aggregation? incident-agent is described as using logs, but logs are not in this project's stated scope.
  Answer: Yes, platform provides logs (D-011). Accepted by the owner.
- **OQ-005** (raised 2026-12-03, resolved 2026-12-03) Who owns fault injection for incident-agent: platform or incident-agent?
  Answer: Split: platform owns the mechanism, incident-agent the catalogue and labels (D-013). Accepted by the owner.
- **OQ-006** (raised 2026-12-03, resolved 2026-12-03) Where does the shared eval harness live: shared/, platform, or somewhere else?
  Answer: In its own project, evals/ (D-010). Accepted by the owner.
- **OQ-007** (raised 2026-12-03, resolved 2026-12-03) Does platform host the demo Odoo instance(s) used by odoo-copilot and doc-intake? Related to D-004.
  Answer: Yes, platform runs it from the definition odoo-copilot owns (D-015). Accepted by the owner.
- **OQ-008** (raised 2026-12-03, resolved 2026-12-03) Platform has no stated AI feature. What does 'publish its own eval results and metrics' mean for it?
  Answer: It publishes load-test results, uptime and cost (D-018). Accepted by the owner.

## Proposed changes to shared/

- **P-001** (2026-12-03) File: CONTRACTS.md
  Change: add a contract for model access: how a service calls a model through the gateway, including the label and the limits. Provider `platform`; consumers `ask-boris`, `odoo-copilot`, `doc-intake`, `incident-agent`, `evals`.
  Reason: D-025 and D-026 create an interface every AI project depends on, and no contract records it.
  Status: Applied 2026-12-03, as C-009

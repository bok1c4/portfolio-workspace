# Open questions: platform

Unknowns are written here, never assumed. Entry format is described in
../shared/CONVENTIONS.md.

## Open

- **OQ-001** (2026-12-03) What are the non-goals of this project? None were stated at initialization.
- **OQ-002** (2026-12-03) Do the stage 1 workloads fit the free tiers chosen in D-002? See SQ-007 and SQ-008 in ../shared/OPEN_QUESTIONS.md.
- **OQ-003** (2026-12-03) Which tools implement GitOps, load testing, metrics and LLM tracing? None were named.
- **OQ-009** (2026-12-03) What does each consuming project need from platform (deploy interface, telemetry access)? Each becomes an entry in ../shared/CONTRACTS.md.
- **OQ-010** (2026-12-03) Language for backend services outside the AI layer (Go or Rust)? Tracked as D-001.

## Resolved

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

None yet. Add proposals here; the coordinating session applies them.

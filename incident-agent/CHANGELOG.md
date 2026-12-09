# Changelog: incident-agent

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-09

- Decided: Owner approved the brief and the recommendations for OQ-001, OQ-008, OQ-009 and OQ-016.

## 2026-12-08

- Decided: by the owner in chat ("go with recommended"), OQ-012 to OQ-014:
  faults go only into a synthetic target application this project
  defines; a visitor reads and starts nothing; the gate's eval run
  investigates recorded episodes. BRIEF.md says so; proposed for
  ../shared/ as P-001 to P-003.
- Changed: BRIEF.md rewritten as a full draft from the decisions in
  ../shared/DECISIONS.md as they stand today: telemetry in Grafana Cloud
  read with a read-only token (D-029), the two levels of fault injection
  (D-031), the stage 2 cluster (D-024), models through platform's library
  (C-009), eval allowances (D-061). Still a draft, not approved.
- Added: OQ-012 to OQ-014 and OQ-016 to OQ-019. OPEN_QUESTIONS.md now
  separates the questions that block the brief from those for the spec,
  with the project session's recommendation for each blocking one.
- Changed: OQ-010 and OQ-011 resolved by D-001, D-003, D-025 to D-027 and
  D-053.
- Changed: CLAUDE.md and STATUS.md brought up to date; phase is Brief.

## 2026-12-03

- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Added: SPEC.md (not started), and the spec gate between brief and design
  (D-019).
- Decided: cross-project decisions D-004 to D-019 recorded in
  ../shared/DECISIONS.md; the ones that bind this project are listed in
  CLAUDE.md and BRIEF.md, and the open questions they answer are resolved.

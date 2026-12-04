# Changelog: ask-boris

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-04

- Changed: proposals P-001 to P-005 marked Applied. The coordinating session
  applied them in pull request 45: D-059 and D-060, the amendment to D-049,
  the note on C-006, the new contract C-011 for database access, and the
  architecture file. From the same pull request, for the spec: the eval
  contract is split into C-005 (the run) and C-010 (the published result),
  and one eval run may use at most 1,000 Workers AI units (D-061).
- Decided: material the owner has already published may be sent in
  development and eval runs; a visitor's question is never an eval case
  (OQ-028, given by the owner in chat). P-004 now asks for D-049 to be
  amended to match.
- Decided: BRIEF.md approved by the owner in chat on 2026-12-04 (D-008).
  The spec may now be started; it has not been.
- Changed: BRIEF.md rewritten as a full draft: purpose, who asks and what a
  good answer is, source material, goals G-1 to G-8, non-goals, constraints
  with their decisions, dependencies and order of delivery.
- Decided: the owner's answers in chat on the audience, the source material,
  the "Ask" page, questions out of scope and the language, follow-up
  questions, the list of other repositories, personal questions, and
  publishing every eval result as measured (OQ-003, OQ-010 to OQ-016).
- Changed: OPEN_QUESTIONS.md: OQ-003, OQ-004 and OQ-009 resolved; OQ-010 to
  OQ-016 raised and resolved; OQ-017 to OQ-028 raised; notes added to
  OQ-001 and OQ-005 to OQ-008.
- Added: proposals P-001 to P-005 for the coordinating session: what C-006
  must carry, a contract for database access, the owner's decisions that
  bind `site` and `evals`, the question of real material in development,
  and two corrections to the architecture file.
- Changed: STATUS.md: phase Brief.

## 2026-12-03

- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Added: SPEC.md (not started), and the spec gate between brief and design
  (D-019).
- Decided: cross-project decisions D-004 to D-019 recorded in
  ../shared/DECISIONS.md; the ones that bind this project are listed in
  CLAUDE.md and BRIEF.md, and the open questions they answer are resolved.

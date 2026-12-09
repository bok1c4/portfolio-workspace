# Status: odoo-copilot

- Last updated: 2026-12-09
- Phase: Spec

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-09 |
| Spec | Not started |
| Design document | Not started (blocked on approved spec) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

BRIEF.md was approved by the owner on 2026-12-09, in the coordinating
session's chat ("Yes, approve it"). The approval also answered OQ-020 and the
first part of OQ-029.

Groundwork done for the spec, recorded in OPEN_QUESTIONS.md:
- **Checked:** Odoo 20.0 and its JSON-2 API (OQ-018); the documentation's
  licence (OQ-023).
- **`platform`'s answer** on running Odoo in the eval job (OQ-030).
- **First answers from other projects:** `evals` on scoring (OQ-027) and
  `doc-intake` on C-007 (OQ-026). Neither is agreed yet.

## Next

- **Draft SPEC.md.** Requirements that touch another project or `shared/` go
  to the coordinating session as they are written.
- **Before the requirements that depend on them,** the owner chooses where
  the backend and the data live (OQ-019, OQ-021).
- **Waiting:** stage 2's answer on sizing the Odoo demo (P-003).

## Blocked on

- **The build:** D-022. At most two projects besides `platform` are in the
  build phase, and three are in it as a stated exception. Brief, spec and
  design may go ahead.
- **The live demo:** the stage 2 cluster, set up from 2026-12-09 (D-024),
  and C-008.

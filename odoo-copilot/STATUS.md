# Status: odoo-copilot

- Last updated: 2026-12-09
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-09 |
| Spec | Approved 2026-12-09 |
| Design document | Approved 2026-12-09 (docs/design.md, ADR-0001 to ADR-0005) |
| Code | None. Allowed by the gates; the build waits for D-022 |
| Eval set and published result | None |
| Live deployment | None |

## Now

BRIEF.md was approved by the owner on 2026-12-09, in the coordinating
session's chat ("Yes, approve it"). The approval also answered OQ-020 and the
first part of OQ-029.

SPEC.md approved by the owner on 2026-12-09, in this project's chat
("Approve the spec"). The owner chose the stage 2 cluster for the backend and
its data (OQ-019, OQ-021), and one approval step for `doc-intake` (OQ-026).

Groundwork done for the spec, recorded in OPEN_QUESTIONS.md:
- **Checked:** Odoo 20.0 and its JSON-2 API (OQ-018); the documentation's
  licence (OQ-023).
- **`platform`'s answer** on running Odoo in the eval job (OQ-030).
- **First answers from other projects:** `evals` on scoring (OQ-027) and
  `doc-intake` on C-007 (OQ-026). Neither is agreed yet.

## Next

- **C-007 (version 0.3) and C-008 (version 0.3)** are merged in
  `contracts/`, Proposed. Each becomes Active when its consumer's approved
  spec refers to it: `doc-intake`'s for C-007, `platform`'s for C-008
  (D-069).
- **Build,** task by task from `docs/design.md`, once D-022 lets this project
  into the build phase or the owner amends it. Step 1 needs `evals`' S-24.
- **Other projects' approvals the spec depends on:**
  - `evals`' S-24 (OQ-027);
  - `platform`'s cluster contract and OQ-088 (R-124). The gate's time
    limits are met (`platform` pull request 329);
  - C-013's origin;
  - the home server's memory (OQ-034);
  - an embedding cache (OQ-035).

## Blocked on

- **The build:** D-022. At most two projects besides `platform` are in the
  build phase, and three are in it as a stated exception. Brief, spec and
  design may go ahead.
- **The live demo:** the stage 2 cluster, set up from 2026-12-09 (D-024),
  and C-008.

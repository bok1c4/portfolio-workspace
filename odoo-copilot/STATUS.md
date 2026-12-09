# Status: odoo-copilot

- Last updated: 2026-12-09
- Phase: Spec

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-09 |
| Spec | Draft, not approved |
| Design document | Not started (blocked on approved spec) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

BRIEF.md was approved by the owner on 2026-12-09, in the coordinating
session's chat ("Yes, approve it"). The approval also answered OQ-020 and the
first part of OQ-029.

SPEC.md drafted on 2026-12-09, not approved. The owner chose the stage 2
cluster for the backend and its data (OQ-019, OQ-021).

Groundwork done for the spec, recorded in OPEN_QUESTIONS.md:
- **Checked:** Odoo 20.0 and its JSON-2 API (OQ-018); the documentation's
  licence (OQ-023).
- **`platform`'s answer** on running Odoo in the eval job (OQ-030).
- **First answers from other projects:** `evals` on scoring (OQ-027) and
  `doc-intake` on C-007 (OQ-026). Neither is agreed yet.

## Next

- **The owner approves SPEC.md,** or asks for changes. The points marked
  "For the owner" are confirmed by that approval.
- **Settled with other projects before the spec's approval:**
  - with `evals`, the additions to C-005 and C-010 (OQ-027);
  - with `doc-intake`, one approval step or two (OQ-026);
  - with `platform`, which contract carries this project's service on the
    cluster, and how a deploy waits for the eval run (R-124).
- **The home server's memory for stage 2** (OQ-034).

## Blocked on

- **The build:** D-022. At most two projects besides `platform` are in the
  build phase, and three are in it as a stated exception. Brief, spec and
  design may go ahead.
- **The live demo:** the stage 2 cluster, set up from 2026-12-09 (D-024),
  and C-008.

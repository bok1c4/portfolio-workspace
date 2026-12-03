# Status: platform

- Last updated: 2026-12-03
- Phase: Spec

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Draft, not approved (G-1 to G-4 only; waiting for the owner) |
| Design document | Not started (blocked on approved spec) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

SPEC.md is drafted for goals G-1 to G-4, the minimal platform: 55
requirements, R-001 to R-055. The owner answered the open questions in chat
on 2026-12-03 and the answers are written into the requirements. A second
independent review was applied; it raised OQ-030 and OQ-031. The spec is not
approved. No design and no code exist.

## Next

The owner answers OQ-030 (where counts and monthly records are kept) and
OQ-031 (what the per-visitor limit counts), then approves or returns the
spec. After approval: docs/design.md, whose first step is confirming the three
gateway facts of OQ-027.

Two answers call for a change to the approved brief, which the owner must
confirm in wording: a new goal for the Supabase databases (OQ-025), and
memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- The owner's answers to OQ-030 and OQ-031, and approval of SPEC.md.
- Contracts C-001, C-002 and C-009 are still Proposed and have no schema.
- Proposals P-002 to P-009 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks building the deploy path.
- Provider accounts and keys do not exist yet. Only the owner creates them.
  OQ-027 cannot be checked without a Cloudflare account.

# Status: platform

- Last updated: 2026-12-03
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only) |
| Design document | Not started (unblocked by the approved spec) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

SPEC.md for goals G-1 to G-4, the minimal platform, is approved: 56
requirements, R-001 to R-056. No design and no code exist.

## Next

Write docs/design.md and bring it to the owner for approval. Its first step
is confirming the gateway facts of OQ-027, which needs a Cloudflare account
and development keys that only the owner creates.

Two of the owner's answers call for a change to the approved brief, whose
wording the owner must confirm: a new goal for the Supabase databases
(OQ-025), and memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- Contracts C-001, C-002 and C-009 are still Proposed and have no schema.
- Proposals P-002 to P-010 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks building the deploy path.
- Provider accounts and keys do not exist yet. Only the owner creates them.
  OQ-027 cannot be checked without a Cloudflare account.
- Code is blocked on an approved design document.

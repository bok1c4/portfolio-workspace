# Status: platform

- Last updated: 2026-12-03
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-3 |
| Design document | Approved 2026-12-03 |
| Code | None (unblocked by the approved design; see Blocked on) |
| Eval set and published result | None |
| Live deployment | None |

## Now

docs/design.md is approved, with ADR-0001 to ADR-0005 accepted. No code
exists and no build task has started.

## Next

The build, in the order of the task breakdown in docs/design.md. Tasks that
need nothing from outside and can start at once: T-24 (the owner's setup
checklist), T-05a and T-05b (schemas of C-001 and C-002), T-21 (data
register). Everything else waits on the items below.

Two of the owner's earlier answers call for a change to the approved brief,
whose wording the owner must confirm: a new goal for the Supabase databases
(OQ-025), and memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- Provider accounts and development keys, which only the owner creates:
  Cloudflare, Grafana Cloud and OpenRouter are new; Railway and Vercel
  exist. Tasks T-01 to T-04 need them, and most later tasks need T-01 to
  T-04.
- The repository is still private. The owner decided to make it public
  (OQ-032); the history scan (T-00) comes first, P-014 and the licence
  before that, and the owner makes the switch.
- Proposals P-002 to P-014 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks tasks T-08 and T-17 to T-20.
- Contracts C-001, C-002 and C-009 are still Proposed; their schemas are
  tasks T-05a to T-05c.

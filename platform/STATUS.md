# Status: platform

- Last updated: 2026-12-03
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-3 |
| Design document | Approved 2026-12-03 |
| Code | Started: one package, `internal/dataregister`, on a branch |
| Eval set and published result | None |
| Live deployment | None |

## Now

The build has started. Four tasks are done on their own branches and wait
for the owner to merge them:

| Task | What | Branch |
| --- | --- | --- |
| T-24 | The owner's setup checklist, `docs/owner-checklist.md` | `docs/platform-owner-checklist` |
| T-21 | Data register and its check (R-047), first Go code | `test/platform-data-register` |
| T-05a | Schema of C-001 with examples | `feat/platform-c001-schema` (stacked on T-21) |
| T-05b | Telemetry contract C-002 | `docs/platform-c002-contract` |

## Next

- The owner works through `docs/owner-checklist.md`, starting with the
  accounts.
- The owner answers OQ-036 (how tasks may use development keys), OQ-037
  (Railway-only fields on Vercel) and OQ-038 (a fourth outcome in R-051).
- Then T-06 and T-07 (`platformctl validate` and `keys check`), T-09 and
  T-10 (telemetry helpers), which need only the merged contracts.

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
- Proposals P-002 to P-015 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks tasks T-08 and T-17 to T-20.
- Contracts C-001, C-002 and C-009 are still Proposed; their schemas are
  tasks T-05a to T-05c.

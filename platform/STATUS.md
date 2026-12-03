# Status: platform

- Last updated: 2026-12-03
- Phase: Design

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-3 |
| Design document | Draft, not approved (waiting for the owner) |
| Code | None (blocked on approved design document) |
| Eval set and published result | None |
| Live deployment | None |

## Now

docs/design.md is drafted for the minimal platform, with five ADRs in
docs/adr/ (all Proposed). It is not approved. No code exists.

## Next

The owner answered OQ-032 to OQ-035 and the design is corrected to match.
The owner approves or returns it. After approval the build starts with the owner's checklist (T-24), the
history scan before the repository goes public (T-00), and the
confirmation tasks T-01 to T-04, which need provider accounts and
development keys.

Two of the owner's earlier answers call for a change to the approved brief,
whose wording the owner must confirm: a new goal for the Supabase databases
(OQ-025), and memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- The owner's approval of docs/design.md.
- The repository is still private. The owner decided to make it public
  (OQ-032); the history scan (T-00) comes first and the owner makes the
  switch.
- Provider accounts and keys do not exist yet. Only the owner creates them:
  Cloudflare, Grafana Cloud and OpenRouter are new; Railway and Vercel
  exist.
- Proposals P-002 to P-014 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks tasks T-08 and T-17 to T-20.
- Contracts C-001, C-002 and C-009 are still Proposed; their schemas are
  tasks T-05a to T-05c.
- Code is blocked on an approved design document.

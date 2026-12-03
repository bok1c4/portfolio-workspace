# Status: platform

- Last updated: 2026-12-03
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-5 |
| Design document | Approved 2026-12-03 |
| Code | In progress: `platformctl` (validate, railway plan, keys check) and telemetry helpers in Python and Go, on branches |
| Eval set and published result | None |
| Live deployment | None |

## Now

The build is under way. Merged into `main`: T-24 (owner's checklist), T-21
(data register), T-05a (schema of C-001), T-05b (contract C-002).

Done on branches and waiting for the owner to merge, in this order:

| Task | What | Branch |
| --- | --- | --- |
| T-06 | `platformctl validate` and `railway plan` | `feat/platform-platformctl-validate` |
| T-07 | Key record and `platformctl keys check` | `feat/platform-platformctl-keys` (stacked on T-06) |
| T-09 | Python telemetry helper and fake OTLP receiver | `feat/platform-telemetry-python` |
| T-10 | Go telemetry helper | `feat/platform-telemetry-go` (stacked on T-07 and T-09) |

All of it runs against fakes on localhost. Nothing has been tried against a
real provider: no key exists yet.

Both telemetry helpers were reviewed independently and corrected before
being proposed for merging. One point cannot be settled without a real
account: whether Grafana Cloud stores metrics sent as increments (OQ-040).

Two parts of these tasks are deferred, with the reason:

- T-06: checking the blocked model lists (R-044, R-045) waits for the model
  configuration file, which T-12 and T-16 introduce.
- T-07: reading key names from Railway and Vercel waits for T-03, which
  finds out what their APIs expose. Until then the check works on the key
  record and on a list of names given to it.

## Next

- The owner works through `docs/owner-checklist.md`. A Cloudflare account
  and the `portfolio-dev` gateway already exist (reported by the
  coordinating session on 2026-12-03).
- The owner answers OQ-039 (wording of R-039 for providers that have
  production keys only).
- The coordinating session's pull request 10 applies P-002 to P-014; once it
  is merged, P-007 unblocks the workflow tasks and the history scan (T-00)
  can run.
- Tasks that can start now: none without P-007 or provider accounts, except
  the sample service's code (part of T-17).

Two of the owner's earlier answers call for a change to the approved brief,
whose wording the owner must confirm: a new goal for the Supabase databases
(OQ-025), and memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- Provider accounts and development keys, which only the owner creates:
  Cloudflare, Grafana Cloud and OpenRouter are new; Railway and Vercel
  exist. Tasks T-01 to T-04 need them, and run as workflows the owner starts,
  so they also wait for the repository to be public (OQ-036). Most later
  tasks need T-01 to T-04.
- The repository is still private. The owner decided to make it public
  (OQ-032); the history scan (T-00) comes first, P-014 and the licence
  before that, and the owner makes the switch.
- Proposals P-002 to P-015 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks tasks T-08 and T-17 to T-20.
- Contracts C-001, C-002 and C-009 are still Proposed; their schemas are
  tasks T-05a to T-05c.

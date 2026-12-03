# Status: platform

- Last updated: 2026-12-03
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-6 |
| Design document | Approved 2026-12-03 |
| Code | In progress: `platformctl` (validate, railway plan, keys check) and telemetry helpers in Python and Go, on branches |
| Eval set and published result | None |
| Live deployment | None |

## Now

The build is under way. Merged into `main`:

| Task | What |
| --- | --- |
| T-24 | The owner's setup checklist, `docs/owner-checklist.md` |
| T-21 | Data register and its check (R-047) |
| T-05a, T-05b | Schema of C-001 and contract C-002 |
| T-06 | `platformctl validate` and `railway plan` |
| T-07 | Key record and `platformctl keys check` |
| T-09, T-10 | Telemetry helpers in Python and Go, with a fake OTLP receiver |

All of it runs against fakes on localhost. Nothing has been tried against a
real provider: no key exists yet. Both telemetry helpers were reviewed
independently and corrected before merging. One point cannot be settled
without a real account: whether Grafana Cloud stores metrics sent as
increments (OQ-040).

Two parts of these tasks are deferred, with the reason:

- T-06: checking the blocked model lists (R-044, R-045) waits for the model
  configuration file, which T-12 and T-16 introduce.
- T-07: reading key names from Railway and Vercel waits for T-03, which
  finds out what their APIs expose.

Done on the providers on 2026-12-03, by the platform session in the
owner's browser at the owner's instruction:

- Railway: compute usage alert at 5 USD and hard limit at 10 USD
  (checklist Group 5).
- Cloudflare: gateway `portfolio-prod` created with logging off, beside
  `portfolio-dev` with logging on; D1 databases `counts-dev` and
  `counts-prod` created, empty; "Unified Billing for third-party
  providers" turned off on both gateways (checklist Group 2). No token or
  key was created.
- Grafana Cloud and OpenRouter: accounts created through the owner's
  GitHub sign-in, the owner having agreed to both providers' terms in
  chat. On OpenRouter, routing to providers that train on prompts and to
  Google AI Studio is turned off; it has 0.00 USD of credits and no
  payment method (checklist Groups 1 and 3). No key was created.
- Grafana Cloud, read only: the plan is Cloud Free with no card on file,
  in a trial with unlimited usage until 2026-12-17; the OTLP endpoint and
  instance ID are in the checklist (Group 4).

## Next

- The owner works through `docs/owner-checklist.md`. A Cloudflare account
  and the `portfolio-dev` gateway already exist (reported by the
  coordinating session on 2026-12-03).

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
  the accounts now all exist (Cloudflare, Grafana Cloud, OpenRouter,
  Railway, Vercel); no key or token does yet. Tasks T-01 to T-04 need them, and run as workflows the owner starts,
  so they also wait for the repository to be public (OQ-036). Most later
  tasks need T-01 to T-04.
- The repository is still private. The owner decided to make it public
  (OQ-032); the history scan (T-00) comes first, P-014 and the licence
  before that, and the owner makes the switch.
- Proposals P-002 to P-015 wait for the coordinating session; P-007 (who may
  write in `.github/`) blocks tasks T-08 and T-17 to T-20.
- Contracts C-001, C-002 and C-009 are still Proposed; their schemas are
  tasks T-05a to T-05c.

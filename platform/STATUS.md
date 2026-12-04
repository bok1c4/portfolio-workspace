# Status: platform

- Last updated: 2026-12-04
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-6, and on 2026-12-04, S-7 and S-8 (the per-visitor limit counts questions) |
| Design document | Approved 2026-12-03; count-store sections rewritten for ADR-0006 (Worker in front of D1) and approved 2026-12-04 |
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
| T-00 | History scan before going public; the repository recreated without the owner's email address and without the home server details |
| T-17 (part), T-08 | The `gate` workflow with its key scan, the weekly scan, the sample service |

All of it runs against fakes on localhost. Nothing has been tried against a
real provider yet; the keys exist since 2026-12-03 but no workflow has used
them. Both telemetry helpers were reviewed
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

- The repository is public since 2026-12-03, with `main` protected by the
  `gate` check, two environments restricted to `main`, and secret scanning
  with push protection (checklist Group 7). Both earlier copies are private
  archives.
- Done on 2026-12-03: both sets of keys exist and are stored in the two
  environments and the two gateways (checklist Group 6;
  `docs/key-rotation.md`). Their values passed through a chat, so the
  production keys are replaced before the first production deploy. Entering
  values on the hosts (Group 8) waits for the first deployed service.
- Then the repository variable `PLATFORM_DEPLOY_ENABLED` is set to `true`,
  which switches on the `keys`, `evals` and `deploy` jobs, and the
  confirmation tasks T-01 to T-04 run as workflows the owner starts.

Not built yet from T-17: the Vercel deploy step (no project targets Vercel)
and the Docker image of the sample service was never built.

Two of the owner's earlier answers call for a change to the approved brief,
whose wording the owner must confirm: a new goal for the Supabase databases
(OQ-025), and memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- The count store: T-11 waits for the owner's approval of the design
  rewrite for ADR-0006 and for T-02's measurement of one Worker call, which
  needs the development edit token to be allowed to deploy Workers (design,
  "Key changes this design needs", item 1). No Worker code exists.
- Contracts C-001, C-002 and C-009 are still Proposed. C-009 is written
  (T-05c, `contracts/c-009-model-access.md`) and proposed for registration
  (P-018), with one point pending the owner (OQ-052 (a)) and its gateway
  facts unconfirmed until T-01. The per-visitor limit counted in questions
  (spec amendment S-8, OQ-053) was approved on 2026-12-04 and is written
  into it.
- T-25, the count store Worker counting questions (S-8, OQ-053), is built
  on the branch `feat/platform-count-questions` and awaits review: schema
  version 2, `reserve`, `settle`, `limits` and the purge changed, the
  Python fake and the shared examples following, and the deploy script
  migrating a version 1 database. Merging it deploys it to `counts-dev`
  at once (`PLATFORM_STORE_DEV_ENABLED` is on), migrating the live
  development database. While that store holds no limits, or limits
  written at version 1 (without `visitor.calls_per_question`), `reserve`
  answers 500 (fails closed) until the limits are written through the
  `limits` call (T-16). T-13 (the library's question object) waits for it
  to be merged.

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
| T-00 | History scan before going public; the repository recreated without the owner's email address |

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

- Waiting to be merged: the gate workflow, key scan and sample service
  (T-17 in part, T-08), and a small fix to the masking tests. The workflow
  runs for the first time on its own pull request.
- The owner turns on GitHub's two email privacy settings, waits for the coordinating session's trim of the home equipment details
  in `shared/` (OQ-043); then the history is cleaned of them and published
  as a fresh repository, as the last step before going public (OQ-044);
  then the owner makes the repository public and
  sets Group 7 of `docs/owner-checklist.md`. After T-17 is merged, `gate`
  is added as the required check on `main`.
- The owner creates the keys (checklist Group 6) and enters them (Group 8).
  Then the repository variable `PLATFORM_DEPLOY_ENABLED` is set to `true`,
  which switches on the `keys`, `evals` and `deploy` jobs.
- Then the confirmation tasks T-01 to T-04, as workflows the owner starts.

Not built yet from T-17: the Vercel deploy step (no project targets Vercel)
and the Docker image of the sample service was never built.

Two of the owner's earlier answers call for a change to the approved brief,
whose wording the owner must confirm: a new goal for the Supabase databases
(OQ-025), and memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- The coordinating session's trim of `shared/` (OQ-043), then the cleaned
  history published as a fresh repository (OQ-044), then the switch to
  public (OQ-032).
- Keys: every provider account exists, but no key or token does. Only the
  owner creates them (checklist Group 6), and the two GitHub environments
  that hold them exist only once the repository is public.
- Proposals P-015 (register the locations of C-001 and C-002) and P-016
  (record the new repository) wait for the
  coordinating session. P-002 to P-014 are applied.
- Contracts C-001, C-002 and C-009 are still Proposed; the schema of C-009
  is task T-05c, after T-01.

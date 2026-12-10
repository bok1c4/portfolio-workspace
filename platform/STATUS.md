# Status: platform

- Last updated: 2026-12-09
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03; goal G-12, databases, added 2026-12-06 (OQ-067); G-6 names the memory figures since 2026-12-07 (OQ-029); stage 2 (G-8 to G-11) brought forward 2026-12-08 (OQ-080); G-13, a project's service on the cluster, 2026-12-09 (OQ-090) |
| Spec | Approved 2026-12-03; amended S-1 to S-9 (2026-12-03 and 04), S-10 (R-057 to R-062, databases, 2026-12-06) and S-11 (R-039, `production_pending_providers`, 2026-12-06); S-14 (R-063 to R-082, stage 2, 2026-12-08; OQ-081); S-17 (R-069 at 8 GiB, R-067, 2026-12-09; OQ-091, OQ-089); S-15 (R-003, target `none`, 2026-12-08; OQ-083); S-16 (R-083, the release step, 2026-12-08; OQ-085); S-18 (R-084, the daily purge, 2026-12-09; OQ-092); S-19 (R-085, a version verified for all it carries, 2026-12-09; OQ-093); S-21 (R-001, a description per service, 2026-12-09; ADR-0011, OQ-095; not in effect yet) |
| Design document | `docs/design.md` approved 2026-12-03, count-store sections 2026-12-04 (ADR-0006); `docs/design-databases.md` approved 2026-12-06 (OQ-070); ADR-0007, the publish job that writes `eval-results`, accepted 2026-12-06 (OQ-075); `docs/design-stage-2.md` approved 2026-12-08 (OQ-082); ADR-0010, the release job of R-083, accepted 2026-12-08 (OQ-085) |
| Code | Most of stage 1 is built and merged; see "Built" below. Not built: `platformctl collect` and its weekly job (T-19), the weekly checks (T-20), the runbook (T-22), the review (T-23), the Vercel deploy step (no project targets Vercel) |
| Eval set and published result | None of its own (D-018). The gate's keyed eval step and the publish job are built; no project names an eval command yet, so neither has run for real |
| Live deployment | The sample service `probe` on Railway since 2026-12-04 (EU West), `https://probe-production-f23fc0bd.up.railway.app`; no key, no model. The development count store `counts-dev` and gateway `portfolio-dev`. The Neon development project `portfolio-dev` (Frankfurt). The Neon production project `portfolio-prod` (Frankfurt, 0.25 CU, no roles or keys yet) since 2026-12-09. The production count store `counts-prod` since 2026-12-09, with the `portfolio-prod` gateway's route and limits applied. Nothing in production serves visitors yet |

## Contracts

C-001, C-002 and C-009 are Active since 2026-12-05, C-011 (database
access) since 2026-12-07 (D-069). C-002 is at version 1.0, C-011 at 1.1 (the daily purge, C011-23, S-18), C-009 at 1.2 (a labelled call asks its model not to reason, S-12, and is sent at temperature 0, S-13; OQ-078, OQ-079).
C-009 lets a consumer read `PLATFORM_ENVIRONMENT` (OQ-073), refuses a
named model with an image (OQ-052 (a)) and allows the owner's published
material in development (OQ-061 (h)). A change to an Active
contract is agreed with every consumer whose approved spec refers to it.

## Built

| Task | What |
| --- | --- |
| T-00, T-24 | History scan before going public; the owner's checklist |
| T-01, T-02 | Gateway and count store confirmed on the development account (OQ-046, OQ-047, OQ-058, OQ-059) |
| T-03 | Railway confirmed in part: API reads, sleeping, "Wait for CI" with a skipped and a failing check, `X-Real-Ip` (OQ-063, OQ-076) |
| T-04 | Which usage figures a program can read (OQ-077): Cloudflare, GitHub, Railway and Neon yes; OpenRouter and Grafana read on their pages each month (both 0 USD so far) |
| T-05a to T-05c | C-001, C-002, C-009 |
| T-06, T-07 | `platformctl validate`, `railway plan`, `keys check`, the key record |
| T-08, T-17 | The `gate` workflow, the key scans, the sample service and its deploy |
| T-09, T-10 | Telemetry helpers in Python and Go |
| T-11, T-25, T-16 | Count store Worker counting questions; model configuration, route and limits applied to development |
| T-12 to T-15 | The model library: core, visitors and questions, embeddings, images, named model, LLM spans |
| T-18 | `railway verify` (daily) and the sleep test (weekly), both on and passing on the account |
| T-19, part | `purge` and `record`; the monthly workflow, off until go-live |
| T-21 | Data register and its check |
| T-26 to T-30, T-32 | Neon development project, its setup script, the throwaway test database, the keys, the daily usage reading, C-011 |
| OQ-064 (a), (c) | The keyed eval step with the development keys and telemetry to Grafana; the publish job and the branch `eval-results` |

## Switches

| Repository variable | State |
| --- | --- |
| `PLATFORM_DEPLOY_ENABLED` | on |
| `PLATFORM_STORE_DEV_ENABLED` | on |
| `PLATFORM_DAILY_ENABLED` | on since 2026-12-07; reads the production Railway key read-only (the owner's decision) |
| `PLATFORM_WEEKLY_ENABLED` | on since 2026-12-07; same key, read-only |
| `PLATFORM_MONTHLY_ENABLED` | on since 2026-12-09 (go-live); first run on 2027-01-07 needs December's figures in `costs/manual.yaml` |
| `PLATFORM_STORE_PROD_ENABLED` | on since 2026-12-09 (go-live); `counts-prod` deployed and verified, gate run 48186357822 |
| `PLATFORM_QUESTION_LOG_PURGE_ENABLED` | off (unset); the daily purge of `ask-boris`'s question log (R-084, T-55), the owner's to turn on |

## Stage 2

Brief, spec (S-14) and design (`docs/design-stage-2.md`) approved on
2026-12-08. Next: Part A of the design's tasks (T-33 to T-39) in the
repository, then the setup on the home server from 2026-12-09 (Part C).
T-33 to T-37 are written (the cluster folder, its checks in the gate, the
health address, C-013 version 0.1, the `images` workflow); T-38 and T-39
follow. Part C on 2026-12-10: capacity "fits" (T-43), k3s installed with
one node Ready (T-44), Argo CD applying `cluster/apps/` with every
Application synced and alloy and cloudflared waiting for their sealed keys
(T-45), the sealing key's public half committed (T-46). The sealing
key is backed up (T-47). The domain is on Cloudflare (T-40); Zero Trust
was skipped, not needed (T-41); the tunnel exists and its credentials are
sealed (T-48). Both public addresses answer through the tunnel, and nothing else is
public (T-49). Telemetry reaches the store and a change to `probe` is
served about 4.5 minutes after its merge (T-50). The drills passed
(T-51): a hand change to a declared field undone in about 1 s, the node
back by itself about 40 s after a restart, and a wipe and rebuild in
2 min 38 s; a restart of the whole home server is still to be drilled.
The reachability switch is on and its alert e-mail works, but GitHub
does not run its schedule (T-52, OQ-097). The system allowance is
set from measured use (T-53). Part C's setup is done. Left: OQ-096, the
owner's; the reachability Worker (OQ-097), built (T-56, T-57) and waiting
for its database and the owner's address (T-58); a restart of the whole home server, at its next
restart; the weekly capacity figures; the Odoo demo with C-008 (T-54).
The Odoo demo waits for C-008.

## Waits on the owner

- Stage 2's owner steps: the DNS move with Email Routing (T-40), Cloudflare
  Zero Trust onboarding (T-41), and the marked steps of Part C.
- Merging the pull requests that are open.
- Whether Grafana's usage is read by a program at go-live, with the rotated
  read token; read by hand on 2026-12-07 instead (OQ-077).
- After 2026-12-17, a look at Grafana's plan (checklist Group 4).
- Go-live, decided on 2026-12-07 to wait until `ask-boris` has a verified
  judge (D-068) and its eval plan reaches stage B: rotate both sets of
  keys (checklist Group 10), deploy the production store, turn on the
  monthly and production-store switches, create the production Neon
  project.

## Not yet seen

- A real eval run sending telemetry to Grafana and publishing to
  `eval-results` (no project names an eval command).
- The fallback path to OpenRouter and a quota refusal, live.
- The Neon database's wake time from Railway (T-31, at go-live).
- T-03's rest: Vercel's address header, the count store's call time from
  Railway, a check that never finishes.

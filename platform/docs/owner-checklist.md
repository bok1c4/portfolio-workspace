# Owner's setup checklist: platform

- Task: T-24 in design.md
- For: the repository owner, one person, once
- Sources: design.md, ADR-0002, ADR-0005, the answers OQ-015 to OQ-035 in
  ../OPEN_QUESTIONS.md, and D-020, D-025, D-029, D-033, D-041 to D-043 in
  ../../shared/DECISIONS.md

This is the list of things the build needs that only you may do. Do the
groups in order. Each item says what to do and how you know it is done. The
source of each item is in parentheses.

How to read the notes:

- **Unconfirmed** means the design rests on a provider's documentation that
  nobody has tried yet. The task named next to it confirms it. If it turns
  out false, the task brings it back to you.
- **(find the setting in the provider's current interface)** means the design
  does not say where in the provider's pages the setting is. It says only
  what must be true afterwards. Check that it is true; do not trust a
  guessed menu path.
- A session never sees a key value. Read "Never" at the end before you
  start (BRIEF.md, constraint on keys; R-040; ADR-0005).

The budget: the 5 USD Railway fee is the whole budget. Every other provider
costs exactly 0 (OQ-015, D-020, D-042).

## Group 1: Accounts

Unblocks: nothing on its own, but everything after it. T-01 to T-04 need
these accounts, the development keys of Group 6 and the public repository
of Groups 7 and 8 (design, "Task breakdown"; OQ-036).

- [x] Create a Cloudflare account on its free plan. Done: the account
  exists and its AI Gateway and D1 pages are in use (D-025, ADR-0001,
  ADR-0002). One account holds both environments.
- [x] Create a Grafana Cloud account. Created on 2026-12-03 through the
  owner's GitHub sign-in, in the owner's browser, at the owner's
  instruction. A first stack exists at `ardentparrot669.grafana.net`, in
  the region the setup page offered, Switzerland. Still to check: that the
  stack is on the free plan once any trial of paid features ends (D-029,
  OQ-022; Group 4).
- [x] Create an OpenRouter account. Created on 2026-12-03 in the same way,
  through the owner's GitHub sign-in (D-042).
- [ ] Check that the Railway and Vercel accounts exist and you can sign in
  to both. Railway is on the Hobby plan that is already paid (D-020,
  OQ-015). You create nothing new there.
- [x] Each provider's terms are accepted. For Grafana Cloud (Terms of
  Service, Master Services Agreement, Privacy Policy) and OpenRouter
  (Terms of Service, Privacy Policy, Model Terms) the owner agreed in chat
  on 2026-12-03, when asked by the platform session before the accounts
  were created. The session did not read the terms on the owner's behalf.
- [ ] Do not add a payment method to any account except the existing
  Railway plan. Done when no billing page of Cloudflare, Grafana Cloud or
  OpenRouter shows a card (OQ-015, D-042: no credits bought). If a
  provider will not let you finish sign-up without a payment method, stop
  and tell the platform session. The design does not cover that case.

## Group 2: Cloudflare, gateways and count stores

Unblocks: T-01 (gateway facts, OQ-027), T-02 (D1 facts), T-11, T-16.

Done on 2026-12-03 by the platform session in the owner's browser, at the
owner's instruction, and read back from Cloudflare's pages afterwards. No
token or key was created or seen.

- [x] The AI Gateway `portfolio-dev` exists with logging on. It was created
  earlier the same day by the coordinating session; its Settings page
  shows "Log requests and responses" on (ADR-0002, OQ-020).
- [x] The AI Gateway `portfolio-prod` exists with logging off. Created with
  "Log requests and responses" off; the gateway list shows a tick under
  Logs for `portfolio-dev` and none for `portfolio-prod` (ADR-0002, R-046,
  OQ-020). T-16 later reads both settings back.
- [x] Both gateways require authentication. The gateway list shows a tick
  under Auth for both, and the Settings page offers no switch to turn it
  off (design, "A model call").
- [x] Two D1 databases exist, `counts-dev` and `counts-prod`, each empty
  with no tables, created with Cloudflare's default data location
  (automatic, the region closest to the creator) (design, "Components";
  ADR-0001). A workflow creates the tables.
- [x] Identifiers, none of them secret (design, "Public repository"):

  | What | Identifier |
  | --- | --- |
  | Cloudflare account | `45269997070c24d696e17209fea4b432` |
  | Gateway, development | `portfolio-dev` |
  | Gateway, production | `portfolio-prod` |
  | D1 `counts-dev` | `124f9074-b723-4e12-b385-bb22c9abfa06` |
  | D1 `counts-prod` | `f403a3d3-ea8a-425e-9cd5-57f9ec19a45e` |

Not done here, and still yours: storing the OpenRouter keys in the two
gateways as provider keys, and creating any token (Group 6).

- [x] "Unified Billing for third-party providers" is off on both gateways.
  It is on by default: with it on, a request to a third-party provider sent
  without that provider's key is paid from Cloudflare credits and, as
  Cloudflare's page says, is "still logged for billing, even when" logging
  is off. Turned off on 2026-12-03 at the owner's instruction (OQ-041) and
  read back after reloading each Settings page. With it off, such a
  request fails, which is what the budget and R-046 need. "Unified Billing
  for Workers AI" was already off on both.

Unconfirmed, and checked by T-01: that a dynamic route answers a live
request on the free plan, embeddings and images through the gateway, and
that a Run token cannot also call Workers AI directly. Cloudflare's "AI
Gateway Run" permission covers every gateway in the account, so a
development token could technically call `portfolio-prod`. Our own check
of key identifiers against the key record is what prevents it, which is why
the record must be accurate (ADR-0002, design "Risks", R-039).

## Group 3: OpenRouter

Unblocks: T-01 (the fallback path), T-12 onwards.

- [ ] No model call can be charged (owner, 2026-12-04; OQ-058 (a)). The
  configuration names only free OpenRouter models (ids ending in `:free`)
  and `platformctl validate` refuses any other. What only you can see, on
  OpenRouter's site: the Credits page shows a balance of 0 or above (a
  balance below zero refuses every call, free ones included; about ten
  calls reached a billed model on 2026-12-04, for well under 0.01 USD in
  all); the Billing page shows no payment method; and, as a second lock,
  each of the two keys has a credit limit of 0 on the Keys page. Done when
  you have looked at all three and told the platform session what the
  balance is.
- [x] Routing to providers that train on prompts is forbidden. On
  OpenRouter's Privacy settings page, under "Data Training", "Allow free
  endpoints that train on request data" was on by default and was turned
  off on 2026-12-03 at the owner's instruction. "Allow paid endpoints that
  train on request data", "Allow free endpoints that publish prompts" and
  "Allow 1% data discount in workspaces" were already off. Read back after
  reloading the page (R-045, D-043). This ticked box is the record the
  design asks for.
- [x] Google AI Studio is not used. On the same page, under "Zero Data
  Retention", the Google switch was turned on with the option "Allow
  Safety Retention", which the page describes as "AI Studio endpoints will
  be disabled. Vertex will still be enabled." Done on 2026-12-03 at the
  owner's instruction and read back (OQ-024, R-044). It applies to the
  whole account, development included.
- [x] No credits bought. The Credits page showed 0.00 USD and no payment
  method on 2026-12-03 (D-042, OQ-015). Keeping it so is ongoing.

## Group 4: Grafana Cloud

Unblocks: T-04, T-09 (live test), T-20.

- [x] The stack is on the free plan with no payment method. Read on
  2026-12-03 from Grafana's "Manage plan" page: the current plan is "Cloud
  Free", described there as "No credit card required" and "Usage capped to
  Free tier limits". No card is on file; the page offers to add one. The
  account is in a trial with unlimited usage that ends on 2026-12-17;
  Grafana's page says "You won't be charged until the end of the trial
  period", and with no card and the Free plan as current plan nothing can
  be charged after it either (D-029, OQ-015).
- [ ] After 2026-12-17, look once more: the plan still reads "Cloud Free"
  and no card was added. Until then usage is not capped, so the limits of
  R-038 are not yet enforced by Grafana.
- [x] The stack's OTLP address, read on 2026-12-03 from its "OpenTelemetry
  connection details" page. None of these is a secret; they go to services
  as plain variables (design, "Telemetry for one request", ADR-0003):

  | What | Value |
  | --- | --- |
  | Stack | `ardentparrot669` at `https://ardentparrot669.grafana.net` |
  | Stack / instance ID | `1950583` |
  | OTLP endpoint | `https://otlp-gateway-prod-eu-central-0.grafana.net/otlp` |

  The setup page offered "Switzerland" as the deployment region; the
  endpoint's name says `eu-central-0`. The free plan allows 10,000 active
  series, 50 GB of logs and 50 GB of traces, 14 days of retention; our own
  ceiling is half of each (OQ-022, R-038). Usage is under "Current usage"
  in the Grafana Cloud portal's Billing menu.
- [ ] No API token exists yet. The connection page offers "Generate now";
  it was not pressed. Tokens are yours to create (Group 6).

Tokens for Grafana are created in Group 6.

## Group 5: Railway account limits

Unblocks: R-031 and R-052 checks in T-18; protects the budget from now on.

- [x] Set a usage alert at 5 USD that sends you email. Done on 2026-12-03 by
  the platform session in the owner's browser, at the owner's instruction;
  read back from Railway's "Usage limits" dialog: Compute, Email alert, 5
  (OQ-017, R-031, D-041).
- [x] Set a hard limit at 10 USD. Done on 2026-12-03 in the same way; the
  Usage page now shows "Compute Usage Limit $0.00 / $10.00 USD" (OQ-017,
  R-052, D-041).

Seen in Railway's dialog on 2026-12-03: an email alert below 5 USD is
refused ("Must be $0 or at least $5"), so an alert at 4.50 USD, which the
owner asked for first, is not possible. A hard limit of 5 USD was typed and
showed no error, but was not saved, so whether Railway accepts it is not
known; its documentation says the smallest is 10 USD. The "Agent" limits
in the same dialog were left as they were (Railway's own default of 5 USD
for agent usage).

Confirmed on 2026-12-05, T-03: Railway's API shows both settings to the
repository's key (alert 5, hard limit 10), so `platformctl railway verify`
can read them back and nothing is ticked by hand (OQ-063 (h)).

## Group 6: Keys, development first

Status on 2026-12-03: every key in the table below exists and is stored,
except the Vercel token (no project deploys to Vercel yet) and the
production values as variables on Railway (no service is deployed yet).
Names and dates are in `platform/keys/record.yaml`. How each was made, click
by click, and how to replace it: `platform/docs/key-rotation.md`.

Departure from "A session never sees a key value": at the owner's word the
platform session pressed the create buttons and read the values so the
owner could paste them; the owner did every paste. Every value therefore
passed through a chat. The development keys count as used in any case. The
seven production keys carry a note in the record and are replaced before
the first production deploy. The record check does not enforce that; the
note and the handbook do.

Still open from this group: the confirmation tasks T-01, T-02 and T-04
decide whether the token permissions are right (in particular whether the
gateway Run token also needs Workers AI Read, which it was given).

Unblocks: T-01, T-02, T-04 (development keys and the Railway token, which
T-03 needs), then everything that calls a provider.

Rules for every key (R-006, R-039, R-041, ADR-0005):

- There are two sets, development and production, never shared.
- Give each key the narrowest permission the design names, and say so in
  the provider's key description.
- You make each key yourself, in the provider's page. You enter its value
  only where the table in Group 8 says, never anywhere else.
- Every key is added as one line to `platform/keys/record.yaml` with these fields: name, identifier, provider, environment, creation
  date (`created`), `used_in_dev_or_test: true|false`, and optionally
  `replaced` (a date) and `note`. The file's own comment block explains
  each. The identifier is what the
  provider shows for the key; it is not secret. Never write the value
  (design, "A development key in production", "Replaced before
  production"; R-041).
- Until the repository is public, a record line goes in by a normal commit.
  After that, `main` is protected, so it goes in by pull request.

Unconfirmed and settled by T-01 and T-04: whether Cloudflare lets a program
look up a token's identifier, and whether OpenRouter and Grafana do. Where
there is no lookup, you are the check (design, "Deploy", table of who checks
which key; OQ-033).

The full list of keys the design implies:

| Key | Dev | Prod | Narrowest permission the design names | Held by |
| --- | --- | --- | --- | --- |
| Gateway Run token, `CLOUDFLARE_GATEWAY_TOKEN` | yes | yes | Cloudflare "AI Gateway Run" | the service, and CI |
| Count-store token | yes | yes | D1 access limited to that environment's one database if Cloudflare allows it (T-02) | the service, and CI |
| Cloudflare edit token | yes | yes | edit rights, enough to apply the gateway route and limits and to create the count store's tables, for that environment only | the GitHub environment |
| OpenRouter key | yes | yes | none named | stored in that environment's gateway, nowhere else |
| Grafana write token | yes | yes | write-only: `metrics:write`, `logs:write`, `traces:write` | the service, and CI |
| Grafana read token | no | one | read-only, for the weekly job | the `production` environment |
| Railway API token | no | one | none named | the `production` environment |
| Vercel API token | no | one | none named | the `production` environment |

Sources: design "Deployment and operations" (table and the paragraph after
it), "Deploy" (Keys in CI, Keys on the hosts), "A model call" (One gateway),
R-043, R-039, D-029.

Development items, in this order:

- [ ] Create the development Cloudflare gateway Run token. Name it
  `CLOUDFLARE_GATEWAY_TOKEN` (the only name the design fixes). Done when
  it exists, permission "AI Gateway Run" only (design, "A model call").
- [ ] Create the development count-store token, limited to `counts-dev` if
  Cloudflare allows it. Done when it exists. Unconfirmed, T-02: if a token
  cannot be limited to one database, the design falls back to a Worker in
  front of D1 and comes back to you (ADR-0001, design "Risks").
- [ ] Create the development Cloudflare edit token. Done when it exists and
  is limited to what the route, the limits and the tables need. The design
  names "edit rights" only (design, "Deployment and operations"; find the
  permission names in the provider's current interface).
- [ ] Create the development OpenRouter key. Done when it exists. Enter
  its value only into the `portfolio-dev` gateway as a provider key
  (OQ-020, R-043, design "One gateway"). Done when the gateway lists an
  OpenRouter provider key and no service or secret holds the value.
- [ ] Create the development Grafana write token with scopes
  `metrics:write`, `logs:write` and `traces:write` and nothing else. Done
  when the token's page lists exactly those three (D-029, design
  "Telemetry for one request").
- [ ] Create the Railway API token and the Vercel API token. These two are
  not development keys: there is one of each, it belongs to production,
  because development is your machine and CI runs and nothing is deployed
  there (OQ-016). They are listed here only because T-03 needs the Railway
  one early. Done when both exist.
- [ ] Add a line to `platform/keys/record.yaml` for every key made so far,
  with the identifier the provider shows and `used_in_dev_or_test: true`
  for any development key. Done when the file has one line per key and
  you have checked, key by key, that no value is in it (R-041).
- [ ] Keep each value in a place only you control until it is entered where
  Group 8 says. The design names no such place. Do not put it in any file
  of the repository.
- [ ] Know how a confirmation task uses a development key (your answer to
  OQ-036): each check is a script that runs as a workflow you start by
  hand, in the `development` environment, and prints only results. You
  never give a value to a session. So T-01 to T-04 start only after Group
  7 and Group 8 are done and the platform session may write workflows
  (P-007).

## Group 7: Making the repository public

Unblocks: environments with their own secrets, secret scanning and
protection of `main`, which exist only for a public repository on the free
plan (OQ-032, ADR-0005); then Group 8 and tasks T-01 to T-04.

Done on 2026-12-03. The owner made the switch; the platform session then
made the settings through GitHub's API at the owner's instruction and read
each one back.

- [x] The history was scanned (T-00) and then cleaned: this repository's
  history holds neither the owner's personal email address nor the home
  server details (`public-readiness-report.md`; OQ-042, OQ-044).
- [x] D-021 is amended for a public repository (D-057) and the MIT licence
  is at the repository root (D-040).
- [x] GitHub's "Keep my email addresses private" and "Block command line
  pushes that expose my email" are on in the owner's account.
- [x] The repository is public. The two earlier copies,
  `portfolio-workspace-archive` and `portfolio-workspace-archive-2`, are
  private and must stay so; an anonymous visitor gets "not found" for both.
- [x] `main` is protected: a pull request is required, the one required
  check is `gate`, the rule applies to the owner too, and force pushes and
  deletion are off. Tested: a direct push to `main` was refused by GitHub
  ("protected branch hook declined") and `main` did not change (design
  "No key in the repository"; ADR-0005; R-004, R-040).
- [x] Two environments exist, `development` and `production`, each usable
  only from `main`. Neither holds a secret yet (design "Keys in CI";
  ADR-0005; R-039).
- [x] Secret scanning and push protection are on (R-040).
- [x] Workflows from pull requests need approval for all outside
  contributors (design "Public repository").
- [x] The workflow token is read-only and cannot approve pull requests
  (design "Public repository").

Not set, because the design does not ask for them: required reviews (the
owner works alone, so the number of approvals is 0), and "branch must be up
to date before merging".

## Group 8: Entering the values

Unblocks: T-17 (the `gate` workflow and its jobs), T-16, T-18 to T-20, and
any deploy.

Where each value goes (design "Deploy", "Deployment and operations";
ADR-0005; R-006):

| Value | Where |
| --- | --- |
| Gateway token, count-store token, Cloudflare edit token, Grafana write token, development set | secrets of the `development` environment, under the names the record uses; the same names in both environments |
| The same four, production set | secrets of the `production` environment |
| Grafana read token, Railway API token, Vercel API token | secrets of the `production` environment only |
| Gateway token, count-store token and Grafana write token, production set | also host variables of the deployed services (Railway variables, Vercel environment variables) |
| OpenRouter key | stored in the gateway, never in a secret or variable |
| Non-secret values (gateway address, Grafana OTLP address, expected key identifiers, `platformctl railway plan` prints some) | host variables, plain |

- [ ] Enter the development set as secrets of the `development` environment.
  Done when the environment lists the secret names and no value is
  visible (ADR-0005).
- [ ] Enter the production set as secrets of the `production` environment,
  including the Grafana read token and the Railway and Vercel API tokens.
  Done when the environment lists the names.
- [ ] Enter the production gateway token, count-store token and Grafana
  write token, and the non-secret variables, as variables on Railway and
  Vercel for each deployed service. Done when `platformctl keys check`
  (T-07) reports no missing name (R-006).
- [ ] Use the same name in both environments. The design fixes only
  `CLOUDFLARE_GATEWAY_TOKEN`. For the others, use the names the first
  `platform.yaml` files and the key record use. Gap: the design does not
  list the other names.
- [ ] For the two keys no program can check, the OpenRouter key and the
  Grafana write token, compare the identifier you stored with the record
  yourself. Done when the identifier in the gateway or Grafana's page
  equals the record's, for each environment (design "Deploy", table;
  OQ-033). T-04 may find a lookup that makes this automatic.
- [ ] Make no change on Vercel itself. `vercel.json` turns off deploys from
  Git, and T-17 writes it (design "Deployment and operations"; D-033).
- [ ] Development count store secret, before the development Worker is
  deployed (design "Key changes this design needs", item 2): make
  `COUNT_STORE_SECRET` in your own terminal, paste it as a secret of the
  `development` environment, add its line to the key record, then set the
  repository variable `PLATFORM_STORE_DEV_ENABLED` to `true`. Steps and the
  exact lines: `platform/docs/key-rotation.md`, "Count store secret". Done
  when a `gate` run on `main` shows `cloudflare-dev` passed.

## Group 9: Railway services

Unblocks: T-17 (sample service), T-18 (daily verify, sleep test), and every
Railway deploy. Needs T-06, which writes `platformctl railway plan`.

Status on 2026-12-04: done for the service `probe` (project
`optimistic-grace`, region EU West) by the platform session in the owner's
browser at the owner's word; every setting below was read back from
Railway's list of changes before the deploy (OQ-063). When typing them:
watch paths start at the repository root (`/platform/**`), and the
Dockerfile path is relative to the root folder.
On 2026-12-05 the limits of `probe` were set to 500 MB of memory and
0.5 vCPU, the lowest steps Railway offers (Settings, "Replica Limits"),
at the owner's word.

Done on 2026-12-09 for `ask-boris`'s service `api`, at the owner's word
("Yes, create it", then "Yes, connect it"), the same way: created empty
first, so it held its keys and settings before anything deployed; then
connected to `main` with every setting below read back from Railway's
list of changes. Its root folder is `/` and its Dockerfile path
`/ask-boris/Dockerfile` (ADR-0009). Public address:
`https://api-production-88869665.up.railway.app`, port 8080. The daily
`railway verify` (run 48219791733) found it matches its plan. Its replica
limits were set the same day to 500 MB of memory and 0.5 vCPU, the
probe's values and Railway's lowest steps, at the owner's word ("lower the
api limits like the probe"); `ask-boris` budgets 256 MB.

Run `platformctl railway plan` and set each Railway service exactly as it
prints. This is the one place a setting is typed by hand rather than taken
from the description (design "Railway rules"; R-026, R-027).

For each service:

- [ ] Root folder as printed (design "Deployment and operations").
- [ ] Watch paths as printed: the project's folder and `platform/lib/`.
  Done when they equal the printed ones; the daily verification compares
  them (design "Which service deploys").
- [ ] The service is connected to the branch `main` only (R-002).
- [ ] Sleeping on, so the service sleeps when idle. Done when the service's
  settings show it (R-026, D-041). Railway's configuration file has no
  field for this and is deprecated, so it cannot be set there (design
  "Railway rules").
- [ ] "Wait for CI" on. Done when the service's settings show it (D-033,
  ADR-0004, design "Deploy").
- [ ] No database and no volume is attached to any service (R-027, D-041).
  Done when the account lists none.
- [ ] The service's settings, which are not keys, for a service that
  calls models through platform's library and sends telemetry:
  `PLATFORM_ENVIRONMENT` (`production`), `PLATFORM_GATEWAY_URL`,
  `PLATFORM_COUNT_STORE_URL`, `OTEL_EXPORTER_OTLP_ENDPOINT` and
  `OTEL_EXPORTER_OTLP_PROTOCOL`, with the production values the gate's
  `release` job uses (`.github/workflows/gate.yml`). Neither `railway plan`
  nor `keys check` names them, so nothing checks them but the service's
  own start: `ask-boris` refuses to start without `PLATFORM_ENVIRONMENT`
  (its first deploy on 2026-12-09 crashed so until they were added). Done
  when the service answers its ready check.

Confirmed, T-03: Railway's API shows sleeping, volumes, watch paths and
"Wait for CI" to the repository's key (2026-12-05), and "Wait for CI" does
not block on a skipped job (2026-12-04), so this list can be read back by
`platformctl railway verify` (OQ-063).

## Group 10: Before the first production deploy

Unblocks: T-17's first production deploy and T-23's review (R-041).

When: not before `ask-boris` has a judged check with a verified judge
(D-068) and its eval plan reaches stage B (owner, in chat on 2026-12-07).
At that point the monthly and production-store switches go on, with the
rotated keys (OQ-074).

- [ ] Replace every production key that was used while building or testing
  with a fresh one: make the new key, enter it in the places Group 8
  names, delete the old key at the provider. Done when no production key
  of the old generation is left at any provider (R-041, design
  "Deployment and operations").
- [ ] Update `platform/keys/record.yaml`: new identifier and creation date
  for each replaced key, and `used_in_dev_or_test: false` on every
  production key. Done when `platformctl keys check` passes on `main`:
  it fails if a production key is marked used, or if a production key
  name on a host is missing from the record (design "Replaced before
  production").
- [ ] Check that a development key is not in any production place, by
  comparing identifiers (R-039).
- [ ] Look once more at the `portfolio-prod` gateway: logging off (R-046).
  After the first deploy, run the marker check by hand; the weekly job
  does it afterwards (design "No production text").

## Group 11: Neon databases (G-12)

Design: design-databases.md. Development now; production at go-live.

- [x] A Neon account. The owner already had one, reached with GitHub; no
      new account was made (2026-12-06).
- [x] Development project `portfolio-dev`: Frankfurt, Postgres 18,
      database `portfolio`, only the Postgres service turned on. Created
      by the platform session in the owner's browser at the owner's word
      (2026-12-06). Project id `still-queen-56991891`.
- [x] Its compute's largest size set to 0.25 CU (it was 0.25 to 2).
- [x] Run `sh platform/scripts/database-setup.sh development ask-boris`.
      Done by the owner on 2026-12-06 (a second run, with `--rotate`).
      and paste the administrator's address when it asks. The address is
      under "Connect" in Neon's console, with connection pooling turned
      off. Keep that address yourself; it goes in no GitHub environment.
- [x] Paste the two values the script wrote to
      `platform/keys/LOCAL-SECRETS.txt` into the GitHub environment
      `development`, as `ASK_BORIS_DATABASE_URL_DEV` and
      `ASK_BORIS_DATABASE_WRITER_URL_DEV`. Done by the owner on 2026-12-06;
      the names were read back from GitHub.
- [x] `shred -u platform/keys/LOCAL-SECRETS.txt`. The file was gone on
      2026-12-06.
- [x] A Neon API key scoped to the project `portfolio-dev`, in the GitHub
      environment `development` as `NEON_API_KEY`. Created 2026-12-06 as
      `portfolio-dev-usage` in the owner's browser; the owner stored it.
- [x] Production project `portfolio-prod`: Frankfurt, Postgres 18,
      database `portfolio`, only the Postgres service turned on, compute
      fixed at 0.25 CU. Created by the platform session in the owner's
      browser at the owner's word (2026-12-09). Project id
      `billowing-night-14234532`.
- [ ] Run `sh platform/scripts/database-setup.sh production ask-boris` when
      the Railway service `api` is created, so each address goes straight
      to its place: the serving address to Railway as `DATABASE_URL` (not to
      GitHub), `ASK_BORIS_DATABASE_WRITER_URL_PROD` to the GitHub
      `production` environment. Then `shred -u platform/keys/LOCAL-SECRETS.txt`.
- [ ] A production `NEON_API_KEY`, scoped to `portfolio-prod`, once the
      daily usage reading also reads production.
- [ ] The daily purge of `ask-boris`'s question log (R-084, T-55): set the
      repository variable `PLATFORM_QUESTION_LOG_PURGE_ENABLED` to `true`,
      at the owner's word only. Its prerequisite is met: `ask-boris`'s
      purge is on `main` and its release created the table (gate run
      48365224517). Then start `daily` by hand once and check that the job
      `question-log-purge` passed and its log holds the one line
      "question_log purge: N removed" and no address or key.

Not to be touched: the older project `shop` in the same Neon account. It
is not part of this workspace.

## Group 12: Each month (R-030)

- [ ] In the first week of each month, type last month's figure for each
      provider in use from its billing page into `platform/costs/manual.yaml`
      (amount in USD, and Railway's usage apart from its fee as
      `usage_usd`), in a pull request. The monthly job on the 7th writes
      the record; a provider left out is recorded as "not measured" and the
      run fails. Only amounts and dates go in that file.

## Group 13: Stage 2, the cluster on the home server (G-8, G-11)

Design: design-stage-2.md ("Task breakdown"). The steps below are the
owner's own; the setup session does the rest and shows each command
first. Nothing is done at Cloudflare, at the registrar or on the home
server without the owner's word at the time. Times are rough. Nothing
about the home server is written here (R-082).

Before the setup on the home server (Part B):

- [ ] **T-40, the DNS move** (about 40 minutes of work, then a wait of
      minutes to a day). The session first saves today's records outside
      the repository.
  - [ ] Add `bok1c4.com` to Cloudflare, on the free plan.
  - [ ] With the session, compare Cloudflare's imported records with the
        saved list and add any missing one. Vercel's records "DNS only".
  - [ ] Email Routing: a rule to the same destination the registrar
        forwards to today, and verify the destination address.
  - [ ] At the registrar: DNSSEC off if it is on, then the nameservers set
        to the two Cloudflare names.
  - [ ] When Cloudflare shows the domain active: send a test message to
        the domain's address and confirm it arrived. The session checks
        the site and the records.
- [ ] **T-41, Cloudflare Zero Trust** (about 10 minutes): a team name and
      the free plan. If a card is asked for, stop: decide first (R-080).
- [ ] **T-42** (2 minutes each), after the `images` workflow's first run:
      make the packages `portfolio-health` and `portfolio-probe` public
      (GitHub, the owner's profile, Packages, each package's settings).

On the home server (Part C), the steps that need the owner's hands:

- [ ] **Before T-44**: room freed on the home server for the cluster, as
      decided on 2026-12-09 (OQ-091); the cluster can download its images;
      and T-43 run again, answering "fits" for 8 GiB.
- [ ] **T-44, install k3s** (about 10 minutes): the steps of
      `cluster/bootstrap/k3s.md`.
- [ ] **T-47, back up the sealing key** (about 5 minutes), after Sealed
      Secrets first starts, with the command the session shows. Keep it
      outside the cluster and the repository. The key record, a public
      file, says only that a backup exists and its date, nothing about
      where it is (OQ-089).
- [ ] **T-48, the tunnel and the keys** (about 20 minutes), after T-40
      and T-41:
  - [ ] `cloudflared tunnel login`, then `cloudflared tunnel create
        portfolio-home`. It writes a credentials file; its ID is not a
        secret and goes to the session.
  - [ ] Seal that file as `cloudflared-credentials` and the Grafana
        development endpoint and authorization as `alloy-grafana`, with
        `kubeseal --cert cluster/sealed-secrets-cert.pem`, typing the
        values yourself. The session gives the commands and commits only
        the sealed output.
  - [ ] Route `health.bok1c4.com` and `probe.bok1c4.com` to the tunnel
        (`cloudflared tunnel route dns portfolio-home <name>`).
- [ ] **T-51, the drills** (about 45 minutes): restart the server; later,
      remove and reinstall k3s and restore the sealing key. The session
      times both.
- [ ] **T-52** (1 minute): set the repository variable
      `PLATFORM_REACHABILITY_ENABLED` to `true`.
- [ ] **T-58, the reachability Worker** (about 10 minutes; design-stage-2.md,
      "Addition: reachability from a Cloudflare Worker"):
  - [ ] Create the D1 database `reachability` in Cloudflare (Storage &
        databases, D1, Create), unless the deploy token can. Its id is not
        a secret: give it to the session, which puts it in
        `platform/reachability/wrangler.toml` through a pull request.
  - [ ] After that pull request is merged and the Worker is deployed: in
        Cloudflare, Workers, `reachability`, Settings, add the secret
        `ALERT_TO` with your verified Email Routing address, typing it
        yourself. It is never written in the repository.
  - [ ] Then the session turns `ALERTS` on through a pull request, and the
        drill T-59 follows: one "down" mail and one "up" mail, no others.

## Never

- Never paste a key into a chat, an issue, a commit, a pull request or any
  file in the repository (R-040, R-042).
- Never give a session a key value, including a development key. A session
  works with names and identifiers only (R-041, design "Keys on the hosts").
- Never add a payment method, buy credits, or upgrade a plan (OQ-015,
  D-042).
- Never use a development key in production or a production key in
  development or testing (R-039, R-041).
- Never switch production gateway logging on (OQ-020, ADR-0002).
- Never use a workflow trigger that runs a fork's code with secrets
  (`pull_request_target`, or `workflow_run` with secrets) (design
  "Public repository").

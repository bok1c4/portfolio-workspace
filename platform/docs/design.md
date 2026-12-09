# Design: platform

- Status: Approved 2026-12-03
- Spec: approved 2026-12-03
- Last updated: 2026-12-04
- Amended: 2026-12-04, the count-store sections rewritten for ADR-0006 (the
  store is reached through a Worker): "Summary", "Components", "Deploy",
  "A model call", the new section "The count store Worker", "Monthly record
  and housekeeping", "Data", "Test strategy", "Deployment and operations",
  "Risks", "Task breakdown" and "Open questions". Approved by the owner in
  chat on 2026-12-04.
- Amended: 2026-12-04: the
  per-visitor limit counted in questions, at most 6 counted calls each
  (spec change S-8, OQ-053), in "A model call", "The count store Worker",
  "Data", "Risks", "Task breakdown" (T-13 and the new T-25) and "Spec
  changes this design needed". Each changed passage cites S-8. Approved by the
  owner in chat on 2026-12-04. The count store Worker counts questions
  since task T-25 (schema version 2).
- Amended: 2026-12-04: the
  fallback is `recursive/flint-v1.1:free`, which does not read images, so
  a request with an image has no fallback (spec change S-9, OQ-058,
  OQ-060), in "A model call" (the sequence, "Shares, fallback and the two
  refusals", "The two refusals and faults", "Images"), "The count store
  Worker" (`reserve`), "How each requirement is met" and "Spec changes
  this design needed". Each changed passage cites S-9. Approved by the
  owner in chat on 2026-12-04 (OQ-060). The configuration, the route, the
  count store Worker and the library are built to it. Not part of S-9: a
  new bullet "Only free OpenRouter models" records the check of R-033
  built on 2026-12-04 (owner, OQ-058 (a)).

This design covers the minimal platform: requirements R-001 to R-056 of
../SPEC.md, goals G-1 to G-4. The owner approved it in chat on 2026-12-03,
together with ADR-0001 to ADR-0005. No code existed then. ADR-0006
(2026-12-04, accepted by the owner) changes how the count store is reached;
no Worker code exists yet.

How to read it:

- **Decided** means a decision in ../../shared/DECISIONS.md or an answer the
  owner gave to an open question fixes it.
- **Chosen here** means this design picks it. The larger choices have an ADR
  in adr/, accepted with this design.
- **Unconfirmed** means it rests on a provider's documentation, read on
  2026-12-03 or, for the count store Worker, on 2026-12-04, and has not
  been tried. Each unconfirmed point is checked in a task in "Task
  breakdown" (T-01 to T-04) that must pass before the tasks depending on it
  start. A point that fails comes back to the owner.
- **Seen in a `confirm` run** means it was tried with the development keys
  by the `confirm` workflow; the run is cited (OQ-045, OQ-046).

## Summary

The minimal platform is five things, none of which is an always-on service:

1. **A project description** (`<project>/platform.yaml`) and a command-line
   tool, `platformctl`, that checks it. The form of the file is contract
   C-001.
2. **CI definitions** that run a project's tests and platform's checks on
   every pull request and again, with the project's evals, when the change
   is merged into `main`, and let the deploy go ahead only if all of them
   pass. Railway deploys by itself and waits for
   CI (D-033); Vercel is deployed from the workflow (D-033).
3. **Shared code a service imports.** A telemetry helper, which sends
   metrics, logs and traces straight to Grafana Cloud at the end of each
   request (D-029), in Python and in Go. And `models`, the client library
   that labels a request, enforces our limits and calls the gateway
   (D-026), in Python only (owner, OQ-011). C-002 is defined at the level
   of the protocol, so a service in any language can meet it with the
   standard OpenTelemetry SDK; a TypeScript helper for Vercel is a later
   task, written when the first Vercel consumer needs it.
4. **Gateway configuration**: two Cloudflare AI Gateways in one account, one
   per environment, each with one route that maps label to model and falls
   back to OpenRouter (D-025, D-042, D-043). The configuration is generated
   from one file, `platform/config/models.yaml`.
5. **The count store**: one small Cloudflare D1 database per environment,
   holding daily counts, the day's salt and visitor hashes, the limits in
   force, and monthly records (owner, OQ-030). Each database is reached
   only through a Cloudflare Worker of its own environment, which offers a
   few fixed calls and runs no SQL it is sent (ADR-0006).

The Worker is the one piece of platform code that serves requests. It runs
on Cloudflare's Workers free plan, not on Railway, and is written in
TypeScript (see "The count store Worker"). Otherwise D-001 (Go) applies to
`platformctl` and to one tiny sample service used to test the deploy path.

Three small changes to the spec that this design needed (S-1 to S-3) were
approved by the owner on 2026-12-03 and made in ../SPEC.md first; they are
listed under "Spec changes this design needed".

What a consuming project does: writes `platform.yaml`, calls
`telemetry.setup()` once, wraps each request, and calls
`models.generate()` or `models.embed()`. Everything else is platform's.

## Components

```mermaid
flowchart TB
    subgraph repo["Repository (GitHub)"]
        desc["platform.yaml<br/>one per project (C-001)"]
        ci["CI definitions<br/>.github/workflows"]
        ctl["platformctl<br/>(Go)"]
        cfg["config/models.yaml<br/>map, limits, shares, rates"]
        keys["keys/record.yaml<br/>names and dates, no values"]
    end

    subgraph svc["A consuming service (Railway or Vercel)"]
        app["Project code"]
        tel["portfolio_platform.telemetry"]
        mod["portfolio_platform.models<br/>client library"]
    end

    subgraph cf["Cloudflare account"]
        gw["AI Gateway<br/>one per environment"]
        wai["Workers AI"]
        wk["Count store Worker<br/>one per environment"]
        d1[("Count store<br/>D1, one per environment")]
    end

    orr["OpenRouter<br/>free models"]
    graf[["Grafana Cloud<br/>metrics, logs, traces"]]
    hosts["Railway / Vercel"]

    desc --> ctl
    keys --> ctl
    cfg --> ctl
    ci --> ctl
    ci -->|"tests, evals, checks pass"| hosts
    ctl -->|"generates route"| gw
    app --> tel
    app --> mod
    mod -->|"reserve, settle"| wk
    wk -->|"binding, own database only"| d1
    mod -->|"C-009"| gw
    gw --> wai
    gw -->|fallback| orr
    tel -->|"C-002, at request end"| graf
    mod -->|"LLM trace"| tel
    ci -->|"deploy, tables, limits, monthly record"| wk
```

| Component | What it is | Where it lives | Language |
| --- | --- | --- | --- |
| Project description | A YAML file per project | `<project>/platform.yaml` | YAML |
| `platformctl` | Command-line tool run only in CI and on the owner's machine | `platform/cmd/platformctl` | Go (D-001) |
| CI definitions | GitHub Actions workflows (D-033) | `.github/workflows/` (needs P-007) | YAML |
| `portfolio_platform` | Package imported by services: `telemetry` and `models` | `platform/lib/python/` | Python (owner, OQ-011) |
| Go telemetry helper | The same telemetry behaviour for Go services | `platform/lib/go/telemetry` | Go (D-001) |
| Model configuration | One file: map, fallback, limits, shares, unit rates, allowed list | `platform/config/models.yaml` | YAML |
| Gateway route | Generated from the model configuration, applied by a workflow | `platform/gateway/` (generated) | JSON |
| Count store | Two D1 databases, `counts-dev` and `counts-prod` | Cloudflare | SQL schema in `platform/store/schema.sql` |
| Count store Worker | One Worker per environment, `counts-dev` and `counts-prod`, each bound to its own database only (ADR-0006) | Cloudflare; source in `platform/store/worker/` | TypeScript |
| Key record | Names, providers, environments, dates; never values | `platform/keys/record.yaml` | YAML |
| Sample service | A tiny service that only exists to prove the deploy path and the sleep rule. Memory budget 32 MB, counted in the 512 MB of R-035 and in Railway's credit | `platform/examples/probe` | Go (D-001) |
| Contract schemas | C-001, C-002, C-009 | `platform/contracts/` | JSON Schema and Markdown |

Chosen here, with ADRs:

- ADR-0001: the count store is Cloudflare D1. Its choice of Cloudflare's
  REST API as the way in is replaced by ADR-0006.
- ADR-0002: one gateway per environment in one Cloudflare account, so that
  production logging is off at the gateway and not by a header we might
  forget (spec change S-1, approved).
- ADR-0003: telemetry goes straight from the service to Grafana Cloud and is
  flushed at the end of each request; no collector, no export timer.
- ADR-0004: the deploy rules are enforced by `platformctl` checks inside CI,
  because Railway's "Wait for CI" turns any failed check into a skipped
  deploy.
- ADR-0005: keys used in CI are kept as secrets of two GitHub environments,
  `development` and `production`, and `main` is protected by required
  checks, both possible because the owner decided to make the repository
  public (OQ-032).
- ADR-0006 (owner, 2026-12-04): each environment's count store is reached
  through one Cloudflare Worker bound to that environment's database only,
  which accepts a call only with that environment's own secret. Decided
  after the first `confirm` run measured 0.25 to 0.49 seconds per D1
  statement over the REST API and found that a D1 token reaches both
  databases (OQ-046).

## Main flows

### Deploy (R-001 to R-006, R-026 to R-028, R-035, R-040, R-041, R-050)

```mermaid
sequenceDiagram
    actor Owner
    participant PR as Pull request
    participant GH as GitHub (main)
    participant CI as CI run
    participant Ctl as platformctl
    participant Ev as evals harness
    participant RW as Railway
    participant VC as Vercel

    Owner->>PR: Open a pull request with a change
    PR->>CI: gate workflow, no secrets
    CI->>CI: Key scan, platformctl validate, the project's tests
    CI-->>PR: gate passed (required before merge)
    Owner->>GH: Merge
    GH->>CI: push to main
    GH->>RW: New commit (deploy waits for CI)
    CI->>CI: Key scan and the project's tests again
    CI->>Ctl: validate descriptions and memory sum
    CI->>Ctl: keys check (names on the host, key record)
    CI->>Ev: Run the project's eval set (development keys)
    Ev-->>CI: passed or failed
    alt every job passed
        CI-->>RW: all checks green
        RW->>RW: Deploy the changed service
        CI->>VC: vercel build and deploy --prod (Vercel projects only)
        Note over CI,RW: Railway settings are verified by a separate daily job
    else any job failed or did not finish
        CI-->>RW: a check failed
        RW->>RW: Skip the deploy, previous version keeps serving
        Note over CI,VC: The Vercel deploy job does not run
    end
```

How it works:

- **One description (R-001).** `platformctl validate <project>` reads
  `<project>/platform.yaml` and fails with a message naming the field when
  it is missing or invalid. The fields are listed under "Interfaces".
- **One workflow, two triggers.** A single workflow, `gate.yml`, runs on
  every pull request and on every push to `main`, with no path filter, so
  every commit has a result. Its first job asks `platformctl changed` which
  projects the change touches; the jobs below then run once per touched
  project. A change touches a project when it is under the project's
  folder or its `build_paths` (ADR-0010); shared code (`platform/lib/`,
  `platform/cmd/`, `platform/internal/`, `platform/contracts/`, the Go
  module files, the harness's lock) touches every project; a change under
  `.github/` touches platform alone, whose tests check the workflows
  (proposed 2026-12-09, OQ-087). Its last job, `gate`, passes only if every job before it passed
  or was skipped for having nothing to do. `gate` is the one check that
  branch protection requires, so there is no ambiguity between projects
  and no check that waits forever.

  | Job | On a pull request | On push to `main` | Secrets |
  | --- | --- | --- | --- |
  | `secrets` (key scan) | yes | yes | none |
  | `checks` (`platformctl validate`) | yes | yes | none |
  | `tests` (the project's tests) | yes | yes | none |
  | `keys` (`platformctl keys check`) | no | yes | `production` environment |
  | `evals` (the project's eval set; installs with no key, then one keyed step, OQ-072) | no | yes | `development` environment |
  | `publish` (one result per eval run to the branch `eval-results`; the one job that may write repository contents, ADR-0007) | no | yes, also after a failed eval job | none; the workflow's token only |
  | `release` (a touched project's release command before its version serves, R-083, ADR-0010; `gate` fails on a push to main when it did not succeed) | no | yes, after `evals`, `publish`, `keys` and the count stores | `production` environment |
  | `deploy` (Vercel projects only) | no | yes, needs all of the above | `production` environment |
  | `cloudflare-dev` (count store tables, Worker, limits, gateway route; platform only) | no | yes, when `platform/store/`, `platform/config/` or `platform/gateway/` changed; needs `secrets`, `checks`, `tests` | `development` environment |
  | `cloudflare-prod` (the same for production) | no | yes, needs `cloudflare-dev` and `keys` | `production` environment |
  | `gate` | yes | yes | none |

- **From Git (R-002).** Railway is connected to `main` only, and the Vercel
  `deploy` job exists only on a push to `main`, so a version that was never
  merged cannot reach production.
- **Target (R-003).** `target: railway` or `target: vercel`; anything else
  fails validation.
- **Test gate (R-004).** A pull request cannot be merged until `gate` has
  passed on it, and the tests run again on the merged commit. For Railway,
  "Wait for CI" holds the deploy until every check on the commit has
  finished and skips it if one failed (Railway's documentation). For
  Vercel, `deploy` needs every other job. A job that does not finish is a
  failure for Vercel and a skip for Railway (it gives up after two hours).
  The failed job's name is what the owner sees (the "names the failed run"
  criteria). Unconfirmed, in T-03: the two-hour give-up, and that a job
  skipped for an untouched project does not block.
- **Eval gate (R-005).** Evals run once per change, on the merged commit on
  `main`, which is the version being deployed. They are not run on pull
  requests: that would spend the development share twice and would need a
  secret in a pull-request job. The cost is that a change can be merged
  and then fail its evals; the deploy is then skipped, the previous version
  keeps serving, and `main` holds an undeployed commit until it is fixed.
  If the description has no `evals` entry the job is skipped.
- **Eval result (owner, OQ-023).** The gate uses only the exit status of the
  command the `evals` harness provides. Platform reads no result file. An
  eval run that is refused for lack of share must therefore end with a
  failing status, which is a duty on `evals` (P-013).
- **Which service deploys.** Each Railway service's watch paths are its
  project's folder and `platform/lib/`, printed from the description by
  `platformctl railway plan` and compared by the daily verification, so a
  change to one project redeploys only that project. A service whose image
  is built from the repository's root names the paths it is built from in
  `build_paths`; its root folder is then `/`, its Dockerfile path
  `<project>/Dockerfile`, and its watch paths its folder and those paths
  (ADR-0009, accepted 2026-12-08).
- **Keys in CI (R-006, R-039).** The repository has two GitHub
  environments, `development` and `production` (ADR-0005), both usable only
  by workflows running on `main`. Each holds its own set of secrets under
  the same names. No job that runs on a pull request is given any secret,
  so a pull request, from a fork or not, cannot reach a key or spend the
  model allowance. The `evals` job runs in `development` and cannot read a
  production secret. The keys a job reads, after ADR-0006:

  | Job | Keys it reads |
  | --- | --- |
  | `evals` | `CLOUDFLARE_GATEWAY_TOKEN`, `COUNT_STORE_SECRET` (development) |
  | `keys` | `CLOUDFLARE_EDIT_TOKEN` (for the token lookup), `RAILWAY_API_TOKEN` |
  | `cloudflare-dev`, `cloudflare-prod` | `CLOUDFLARE_EDIT_TOKEN`, `COUNT_STORE_SECRET` of their environment |
  | `deploy` | the Vercel token, when one exists |

  No job reads `CLOUDFLARE_D1_TOKEN`. It stays stored, unused, until the
  go-live rotation retires it (see "Key changes this design needs").
- **Count store Worker deploy (R-002, R-025, R-056; ADR-0006).** The two
  `cloudflare-*` jobs deploy the count store, development first, production
  only after development has passed. Each job, in its own environment:
  1. creates any missing table with `wrangler d1 execute <database>
     --remote --file platform/store/schema.sql`; every statement is `create
     table if not exists` or `create index if not exists`, so running it
     twice changes nothing;
  2. deploys the Worker with `wrangler deploy --env dev` or `--env prod`,
     the version of `wrangler` pinned in `platform/store/worker/package-lock.json`
     and installed with `npm ci`;
  3. sets the Worker's secret from the environment's `COUNT_STORE_SECRET`
     with `wrangler secret put`, reading the value from standard input, so
     it never appears in a command line or the log;
  4. writes the limits from `config/models.yaml` through the Worker's
     `limits` call, and applies the gateway route (T-16);
  5. verifies: calls `health` with the secret and fails unless the answer
     names the job's environment and the schema version of
     `schema.sql`; calls `health` with no secret and fails unless it is
     refused with 401.

  `wrangler` reads `CLOUDFLARE_EDIT_TOKEN` (given to it as
  `CLOUDFLARE_API_TOKEN`) and the account identifier, which is not a
  secret. The edit token needs a permission to deploy Workers that it does
  not have today; unconfirmed that "Workers Scripts Edit" together with
  its existing "D1 Edit" is enough for steps 1 to 3 on a `workers.dev`
  address (T-02). Like every deploy, it runs only on a push to `main`;
  no pull-request job holds the edit token or the secret, and the actions
  used (`actions/checkout`, `actions/setup-node`) are pinned by SHA.
  Production is gated by three things: the `production` environment is
  usable only from `main`; `cloudflare-prod` needs `cloudflare-dev`, whose
  verification ran the same Worker version on development first; and it
  needs `keys`, so the key record must pass before production changes. A
  failed step leaves the previous Worker version serving, because
  `wrangler deploy` replaces the Worker only when its upload succeeds
  (unconfirmed; T-02). The two Worker names, the `workers.dev` addresses
  and the database identifiers are in `platform/store/worker/wrangler.toml`
  and are not secrets.
- **Keys on the hosts (R-006).** Deployed services get their keys from the
  host's own variable store (Railway variables, Vercel environment
  variables), which the owner fills with production keys. A service that
  calls models holds three: `CLOUDFLARE_GATEWAY_TOKEN`,
  `COUNT_STORE_SECRET` and `GRAFANA_OTLP_TOKEN` (inside
  `OTEL_EXPORTER_OTLP_HEADERS`), and the Worker's address as a plain
  variable. It holds no D1 token. `platformctl keys
  check` compares the names a description requires with the names present
  on the host and fails naming any missing one. It runs in the `keys` job,
  the only one given the host's API token, asks the host for names only
  where the API allows, and otherwise discards values unread and never
  prints them.
- **A development key in production (R-039).** `keys/record.yaml` also
  holds each key's identifier, which providers show and which is not
  secret. Who checks which key:

  | Key | Held by | Checked by | How |
  | --- | --- | --- | --- |
  | Gateway token | the service | the client library, once per process, outside the request path | asks Cloudflare which token it holds (the token-verify call returns its id; seen in a `confirm` run, OQ-027) and compares with the expected identifier, which `platformctl railway plan` prints as a non-secret host variable; on a mismatch every call is refused |
  | Count store secret | the service, and the Worker of the same environment | the Worker, on every call | each Worker holds only its own environment's secret and refuses any other with 401, so a development secret sent to the production Worker is refused by the Worker itself. Every answer of the Worker also names its environment, and the library refuses, as a fault, an answer from another environment than its own (a service configured with the wrong Worker address) |
  | Cloudflare edit token, host API tokens | the `production` environment | the `keys` job | the same lookup, compared with the record |
  | OpenRouter key | the gateway | the owner | checklist when the key is stored in the gateway (owner, OQ-033), unless T-04 finds a lookup |
  | Grafana write token | the service | the owner | checklist (owner, OQ-033), unless T-04 finds a lookup |

  Seen in the first `confirm` run: Cloudflare's token-verify call returns
  each token's id (OQ-027).
- **Replaced before production (R-041).** `platform/keys/record.yaml` lists
  every key: name, identifier, provider, environment, creation date, and
  `used_in_dev_or_test: true|false`. `platformctl keys check` fails if a
  production key is marked used, or if a production key name on a host is
  missing from the record. The owner edits the record when creating or
  replacing a key; platform never sees a value.
- **No key in the repository (R-040).** The `secrets` job runs a secret
  scanner (gitleaks, chosen here, with found values masked in its output)
  over the change on every pull request and push, and over every branch
  and tag weekly. Once the repository is public (owner, OQ-032), `main` is
  protected: a pull request cannot be merged until `gate` has passed,
  direct pushes are refused, and the rule applies to the owner too.
  GitHub's own secret scanning with push protection is turned on as a
  second line. Until the switch to public is made, the scan can fail a
  pull request and stop a deploy but cannot stop a merge.
- **Railway rules (R-026, R-027, R-028, R-035, R-050).** Validation fails if
  a Railway description has `always_on: true`, declares a database or a
  volume, has no `memory_budget_mb`, or if the budgets of all Railway
  descriptions in the repository add up to more than 512 MB. `platformctl
  railway verify` lists everything on the Railway account through its API
  and fails if any service has sleeping off, if any volume or database
  exists, or if a service's watch paths differ from its description
  (unconfirmed that the API exposes these; T-03). It cannot run on the
  deploy's own commit: Railway waits for every check on the commit, so a
  check that waits for the deploy would never finish. It runs in the daily
  scheduled job and by hand, and a failure reaches the owner by email.
  Railway's configuration file is deprecated and has no field for
  sleeping, so the settings themselves are set once per service by the
  owner, from the list `platformctl railway plan` prints. This is the one
  place where a setting is typed in by hand rather than taken from the
  description (R-001); the verification is what ties it back.
- **Sleep check (R-026).** A test sends the sample service one request,
  waits 12 minutes and asserts through Railway's API that it is asleep. It
  runs weekly, not on every change.
- **Public repository.** Stated here because the gate depends on it:
  workflows from forks need the owner's approval before they run; the
  workflow token is read-only by default; no workflow uses a trigger that
  runs with secrets on a fork's code (`pull_request_target`, or
  `workflow_run` with secrets); both environments are restricted to
  `main`. The key record, the Cloudflare account identifier, the
  database identifiers and the Workers' addresses are visible to everyone;
  none of them is a secret. Anyone can send a request to a Worker's
  address; without the secret it is refused before the database is
  touched, but it still counts against the Workers daily request limit
  (see "Risks").

### A model call (R-015 to R-025, R-043 to R-048, R-053 to R-056)

```mermaid
sequenceDiagram
    participant App as Project code
    participant Lib as models (client library)
    participant WK as Count store Worker (this environment)
    participant GW as AI Gateway (this environment)
    participant WAI as Workers AI
    participant ORR as OpenRouter
    participant Tel as telemetry

    App->>Lib: q.generate(messages, tools) in a question opened with the visitor's address
    Lib->>Lib: Label by fixed rules (simple, medium, hard)
    Lib->>WK: reserve(id, label, image, token estimate, visitor address, question)
    Note over WK: One D1 batch: visitor and question limits, both shares, reservation
    alt share spent at every provider
        WK-->>Lib: refused: daily
        Lib-->>App: LimitReached(daily)
    else new question and visitor already at 10 questions (production)
        WK-->>Lib: refused: visitor
        Lib-->>App: LimitReached(per visitor)
    else question already at 6 calls (production)
        WK-->>Lib: refused: question
        Lib-->>App: LimitReached(per question)
    else a tier was reserved (primary or fallback)
        WK-->>Lib: tier, fallback_allowed, quota error codes
        Lib->>GW: Chat request at the compat address, metadata {label, tier, fallback_allowed, image}
        opt tier primary
            GW->>WAI: Model for the label
            WAI-->>GW: Answer, or quota error
        end
        opt no image, and tier fallback or primary refused and fallback allowed (S-9: never with an image)
            GW->>ORR: Fallback model
            ORR-->>GW: Answer or quota error
        end
        GW-->>Lib: Answer with model name, or error
        alt answered
            Lib->>WK: settle(id, answered, provider, model, tokens)
            WK-->>Lib: units used
            Lib->>Tel: LLM span (label, provider, model, tokens, units, outcome)
            Lib-->>App: Answer with provider and model
        else quota refusal or fault
            Lib->>Tel: LLM span (outcome refused or failed)
            Lib-->>App: NoCapacity, or a fault
            Lib->>WK: settle(id, refused or failed): give back, after the return
        end
    end
```

How it works:

- **One gateway (R-015, R-043).** The library is configured with one
  address, its environment's gateway, at the gateway's OpenAI-compatible
  address `https://gateway.ai.cloudflare.com/v1/<account>/<gateway>/compat/chat/completions`,
  and with one gateway token, sent in the `cf-aig-authorization` header.
  The model is written `workers-ai/<model>` or `openrouter/<model>`. Seen
  in the `confirm` runs (OQ-045): Workers AI and OpenRouter both answer
  through `portfolio-dev` this way, with the one token; the provider-path
  form `.../workers-ai/<model>` was refused and is not used. The
  OpenRouter key is stored in the gateway under the alias `default` and
  never reaches a service (seen, OQ-027). The token today also holds
  "Workers AI Read", and with it a direct call to Workers AI, not through
  the gateway, answered (OQ-027c, OQ-045). Narrowing it to "AI Gateway
  Run" and testing that the direct call is then refused are done at the
  go-live rotation (owner, 2026-12-04); until then a service could go
  round the gateway, and no service is deployed.
- **Labels (R-016).** Fixed rules in `config/models.yaml`, evaluated top
  down on what the library can see without a model. Starting rules, chosen
  here and to be tuned against eval results:

  | Label | Rule (first match wins) |
  | --- | --- |
  | hard | estimated input of 6,000 tokens or more, or 4 or more tools offered |
  | medium | any tool offered, or a structured answer requested, or estimated input of 1,500 tokens or more |
  | simple | everything else |

  Tokens are estimated as characters divided by 4, so the same request
  always gets the same label and no model is called. Embedding requests and
  requests that name a model get no label.
- **Label to model (R-017, R-018).** Each gateway has one dynamic route.
  The library sends the route's name where the model name goes
  (`dynamic/<route>`) and the label in the gateway's metadata header; the
  route's conditions read the metadata and pick the model node. The route
  is generated from `config/models.yaml` by `platformctl gateway render`
  and applied through Cloudflare's API by the `cloudflare-*` jobs, so
  changing a model is a one-line configuration change with no change to
  any consumer. A request with a missing or unknown label is refused by
  the library before any call. A route that branches on the label exists
  on `portfolio-dev` (OQ-027a). Unconfirmed: that it answers a live
  request through the compat address, and the `dynamic/<route>` form
  (OQ-027a, T-01). A model name Cloudflare has retired is refused with
  HTTP 410 (seen, OQ-045); the library treats it as a fault, and the model
  list in `config/models.yaml` is kept current by hand.
- **Shares, fallback and the two refusals (R-019, R-023, R-025, R-048).**
  Each environment's count store holds, per day, the units used on
  Workers AI and the requests used on OpenRouter, and the shares in force
  (6,000 units and 30 requests for production, 4,000 and 20 for
  development). Before the gateway call the library makes one call to its
  Worker, `reserve`. In one D1 batch the Worker reserves the units it
  estimates the call will cost (estimated input tokens plus the requested
  maximum output, at the rate of the model the map names for the request)
  against the Workers AI share, and one request against the OpenRouter
  share, and, in production, counts the visitor (below). If the Workers AI
  reservation succeeds the tier is `primary`, and `fallback_allowed` is
  true if the OpenRouter reservation succeeded too. If only the OpenRouter
  reservation succeeds the tier is `fallback`. If neither succeeds,
  nothing is written and the Worker answers `refused: daily`; the library
  returns `LimitReached(daily)` without calling the gateway. Reserving
  before the call is what stops several calls at once, for example
  parallel eval cases, from overshooting a share and eating the other
  environment's. After the call the library calls `settle`, which turns
  the reservations into what was really used and gives back the
  OpenRouter request if the fallback was not needed; if settling fails the
  reservations stand, so usage is over-counted, never lost. The tier and
  `fallback_allowed` travel in the metadata. Inside the route the primary
  model node's fallback output leads to the OpenRouter node only when the
  flag is set (unconfirmed that a route can put a condition there; T-01),
  so a provider that refuses for lack of quota leads to the fallback
  without overspending its share. A side effect: many calls at once each
  hold an OpenRouter request for a moment, so a burst of parallel eval
  cases can find `fallback_allowed` false while the share is not really
  spent. (S-9.) A request with an image has no fallback, since
  the fallback model does not read images: the Worker reserves only
  against the Workers AI share for it, never holds an OpenRouter request,
  never answers tier `fallback` and answers `fallback_allowed` false; when
  the Workers AI share cannot cover it the Worker answers `refused:
  daily` with nothing written, though OpenRouter's share is left. The
  route reads `image` before the tier: with an image, tier `primary` goes
  to the image model, whose fallback output leads to the end, and any
  other tier ends with no model. So no path takes an image to the
  fallback model.
- **The two refusals and faults (R-020).** `LimitReached` (with which
  limit) is raised only when the Worker answers `refused`. `NoCapacity` is
  raised only when the gateway's final error is a provider's quota or
  capacity refusal (HTTP 429 or a provider's quota error code; the codes
  are kept in the `limits` table and come back in each `reserve` answer),
  or when the count store cannot be reached. "Cannot be reached" means:
  no answer from the Worker within its time budget, a network error, or
  an answer of 500 or above from the Worker or from Cloudflare in front of
  it (including the error Cloudflare returns when the Workers daily
  request limit is spent). Every other error, such as a bad request, a
  rejected token, a Worker that refuses the secret (401), a Worker answer
  naming another environment, or a retired model (410), is raised as a
  fault and is never reported as no capacity. The 5 seconds of R-020 are
  kept by one deadline measured from the moment the library is entered:
  the `reserve` call has 2 seconds and counts as an unreachable store if
  it runs out; a provider's quota refusal is expected back within a
  second from each provider (unconfirmed; T-01). A provider that neither
  answers nor refuses is a fault after its timeout, not "no capacity"; the
  gateway request has 60 seconds and `settle` 2 seconds (owner, OQ-050).
  The reservation and the visitor count of a refused or failed call are
  given back by `settle` after the result has been returned to the
  caller, so giving back never delays it; if that fails the counts stay,
  which over-counts. (S-9.) Seen on 2026-12-04: a route that
  ends without an answer returns HTTP 500 with `internalCode` 2028,
  "Route terminated without valid response". A model node's fallback
  output is taken when it refuses, fails or times out, so 2028 does not
  say why; it is a fault, never `NoCapacity`. This matters for a request
  with an image, whose route ends after the image model: if the gateway
  passes the image model's own quota refusal on (429 or a quota code) the
  call is `NoCapacity`; if it answers 2028 instead, an image request
  refused for quota is reported as a fault. Which one it does is not
  known until a real refusal is seen (OQ-058 (g)).
- **Units (R-036, R-051).** The gateway does not report Workers AI units
  per request, so they are computed from the tokens in and out, taken from
  the response's usage figures, at the unit rate per model kept in
  `config/models.yaml` (copied from Cloudflare's price list). The library
  sends the tokens and the answering model to `settle`; the Worker
  computes the units from the rates in its `limits` table and returns
  them, and the library puts them in the LLM span. So the rates exist in
  one place at run time, the store, and the library holds none. The weekly
  job sums the units in the LLM traces, as R-036 says, and compares that
  sum with the count store's total, read by the Worker's `usage` call, and
  with Cloudflare's own figure (unconfirmed how that figure is read;
  T-04).
- **Who answered (R-021).** The answer object carries `provider` and
  `model`, taken from the response body and from the gateway's
  `cf-aig-step` header, which says which step answered. The header came
  back on answers through `portfolio-dev` (seen, OQ-045); unconfirmed for
  an answer through a dynamic route (T-01).
- **Per-visitor limit (R-022, R-053).** (S-8; OQ-053. Built in the
  Worker by task T-25.) The limit counts questions: 10 a day per visitor, across
  every demo, and at most 6 counted calls per question. The calling
  service opens one question for each incoming request of a visitor
  (C-009, `models.question`); the library makes the question's
  identifier, a random UUID, when it is opened, and no consumer can pass
  one. Every text call of the question sends that identifier and the
  visitor's address, cut as below, in the body of `reserve`. The Worker
  computes HMAC-SHA256 of the address with the day's salt. In the same D1
  batch as the reservation, the one statement that inserts the
  reservation row decides: the call is allowed for the visitor if this
  question already holds a call today for this visitor and holds fewer
  than 6, or if the question is new today and the visitor has fewer than
  10 questions; the row is inserted only if that holds and a share was
  reserved. If the row was inserted, the batch then raises the visitor's
  question count by 1 if the question is new, and raises the question's
  call count by 1. So two services cannot both let the eleventh question
  or the seventh call of a question through, a refused call uses up
  nothing, and a call refused for the visitor reserves nothing. If a
  share is left, the Worker answers `refused: question` when the question
  is at 6, and `refused: visitor` when the question is new and the
  visitor is at 10; if both shares are spent, `refused: daily`, whatever
  the visitor's counts.
  - *What a question holds.* Its call count holds every call answered or
    still reserved, so 7 calls at once cannot all pass. `settle` for a
    refused or failed call (or `not_sent`) lowers it by 1 and, in the same
    batch, when that leaves the question holding no call, deletes the
    question and lowers the visitor's question count by 1. An answered
    call is never given back, so a question with an answered call stays
    counted, and a question no model answered costs the visitor nothing,
    unless giving back fails, which over-counts as before.
  - *Keys and days.* A question is kept per day, visitor hash and
    identifier: an identifier sent for two visitors makes two questions,
    and a question still running at 00:00 UTC is a new question on the
    new day, with its own 6 calls. A give-back of the earlier day changes
    nothing, as for any earlier-day `settle`.
  - *Retry.* The library sends a question's pending give-backs before
    that question's next `reserve`, so the one retry C009-19 allows is
    never refused because the call it retries still holds a place.
  - *What is not a question.* Embedding requests and `NOT_A_VISITOR`
    calls are sent with no visitor and no question and skip this step.
    In development the Worker ignores both, as it ignores the visitor
    today.
  - *What is kept.* The question identifier is random and holds nothing
    about the visitor; it is kept only in the production store and
    deleted with the visitor rows of its day (R-056, fourth criterion as
    S-8 states it). The address is never written anywhere: not in the
    store, not in a log of the Worker (whose logging is off in
    `wrangler.toml`, see "The count store Worker"), not in telemetry. The
    hash is kept in the store only.
  - *Why the Worker hashes, not the library.* Chosen here: the salt never
    leaves the store and the Worker, so no service holds it, and the
    library needs no separate call to fetch the day's salt, which a
    service woken from sleep would otherwise make before its first model
    call. The cost is that the address travels, over HTTPS, to
    Cloudflare. The alternative, hashing in the library with a salt read
    from the Worker and kept until midnight, keeps the address inside the
    service and costs one more call per process per day; it is the
    fallback if the owner prefers it.
  - *Which address.* The caller passes it. C-009 names, per host, the one
    header set by the host itself that may be trusted (not a header a
    visitor can send), and the library offers a helper that reads it.
    Unconfirmed which header that is on Railway and on Vercel and that a
    visitor cannot forge it (T-03); if it can be forged, the per-visitor
    limit can be bypassed and only the daily cap protects the allowance. An
    IPv6 address is cut to its first 64 bits by the library before it is
    sent, since one visitor usually controls a whole such block.
  - *No address.* In production a text call must come either from a
    question opened with an address or from `generate()` with the
    explicit value `NOT_A_VISITOR` (for work no visitor caused); a call
    with neither is a fault, so a consumer cannot skip the limit by
    forgetting it. The production Worker refuses a `reserve` for a text
    call that has neither, with 400, as a second line, and (S-8) refuses with 400 a call with an address and no question,
    or a question and no address. Development calls skip the limit: the
    development Worker ignores a visitor.
  - *The salt.* A random value per UTC day in the `salts` table, keyed by
    the day, made by the Worker. When the Worker has no salt for today in
    memory it runs one batch first: insert today's salt "if absent", read
    it back, and delete every salt, visitor row and reservation of earlier
    days. So two first callers end up with the same salt, and earlier days
    are gone after the first call of a day; the daily job, run at 00:05
    UTC, calls `purge` too, in case no call arrives.
- **Store unreachable (R-056, R-048).** When the Worker cannot be reached
  as defined above, the library returns `NoCapacity` and does not call the
  gateway: the store fails closed, so nothing is ever answered uncounted.
  R-056 requires this in production. In development the spec does not
  say; this design does the same, because R-048 requires refusing
  development calls beyond the development share, which cannot be known
  without the store. If `reserve` timed out after the Worker had already
  written the reservation, the library still sends `settle(not_sent)`
  with the call's id after returning, which gives it back; if that fails
  too, the day is over-counted.
- **Limits are configuration (R-018).** The route carries the model map.
  The numbers that are enforced (shares, the per-visitor limits, unit
  rates, the model each label, image request and named model is reserved
  at, quota error codes) are written from `config/models.yaml` into the
  `limits` table of each count store by the `cloudflare-*` jobs, through
  the Worker's `limits` call. The Worker reads them on each `reserve` and
  `settle`, inside the same batch, so a changed limit takes effect on the
  next call without touching or redeploying any consumer, and without the
  five minutes of caching the REST design needed.
- **Naming a model (R-054).** `generate(model=...)` is accepted only when
  the library is configured for development and the model is on the allowed
  list in `config/models.yaml`. The call then goes to the development
  gateway with the model named directly, not through the route, after a
  `reserve` against the development share at that model's provider. The
  production Worker refuses a `reserve` that names a model, with 400, as a
  second line. Unconfirmed that a named model can be called through the
  gateway with its stored keys for OpenRouter; for Workers AI it was seen
  (OQ-045; T-01). The production configuration refuses the argument.
  `platformctl validate` checks that every model on the list belongs to a
  provider in use and not to the blocked lists below.
- **Images (R-055).** The library sets `image: true` in the metadata and in
  `reserve` when a message contains an image. The route sends such
  requests to the model the configuration marks as reading images (D-043's
  medium model, `map.image`), whatever the label. (S-9.) There is
  no fallback for them: the fallback, `recursive/flint-v1.1:free`, does
  not read images (seen on 2026-12-04: HTTP 404, "No endpoints found that
  support image input"; OQ-058), and `config/models.yaml` says so in
  `map.fallback_reads_images: false`, which `platformctl validate`
  requires. With the Workers AI share spent an image request gets
  `LimitReached(daily)` and no gateway call; when the image model refuses
  it gets `NoCapacity` (or a fault, see "The two refusals and faults");
  it is never sent to a model that cannot read it. If the Worker ever
  answers tier `fallback` for an image, the library gives the
  reservation back and raises a fault without calling the gateway, and
  it always sends `fallback_allowed` false for an image. Earlier the
  fallback `particle-ai/particle-1` read images and took image requests
  too; OpenRouter refuses its free variant (OQ-058). Unconfirmed: that
  image input passes through the gateway to the image model (OQ-027b,
  T-01).
- **Embeddings (R-024).** `embed()` always names `bge-m3` on Workers AI and
  goes through the same gateway. There is no fallback model. Its units
  are reserved against the environment's share by `reserve` like any call,
  with no visitor: with the share spent it gets `LimitReached(daily)`, and
  when the provider itself refuses it gets `NoCapacity`, never another
  embedding model. Unconfirmed: that embedding requests pass through the
  gateway (OQ-027b, T-01).
- **Gemini, AI Studio, training (R-044, R-045).** `config/models.yaml`
  holds two blocked lists: providers that train on prompts, and anything
  served by Google (Gemini, AI Studio). `platformctl validate` fails if the
  map, the fallback or the allowed list contains a blocked entry. On
  OpenRouter the account setting that forbids routing to providers that
  train on prompts is turned on by the owner and recorded in the checklist.
  A weekly check reads the week's production LLM traces and fails if any
  answering model is on a blocked list.
- **Only free OpenRouter models (R-033).** (Owner, 2026-12-04, OQ-058:
  no model call may cost money.) On OpenRouter only a free variant, whose
  id ends in `:free`, costs nothing; the same id without the suffix is
  billed. `platformctl validate` refuses any OpenRouter model in the map,
  as fallback or on the allowed list, whose id does not end in `:free`,
  so a billed model cannot be configured, rendered or deployed. The
  owner's checklist adds the locks no program of ours can see: no
  payment method on the OpenRouter account, and optionally a credit
  limit of 0 on each key.
- **No production text (R-046).** The production gateway has log collection
  turned off in its settings (ADR-0002). The library never puts message or
  answer text into a span, an exception message or a log line, and never
  sends it to the Worker. A consumer's own log lines are the consumer's:
  C-002 states that production code must not log prompt or answer text,
  and the marker check searches the consumer's telemetry too. It runs
  weekly and by hand after a production deploy; CI cannot see when Railway
  has finished deploying.

### The count store Worker (R-018 to R-020, R-022, R-023, R-025, R-030, R-048, R-053, R-056; ADR-0006)

One Worker per environment, `counts-dev` and `counts-prod`, each with one
D1 binding to its own database and nothing else. A service sends it only
the fixed calls below, never SQL.

**Calls.** Each is an HTTPS `POST` (or `GET` where marked) to
`/v1/<call>` on the Worker's `workers.dev` address, with a JSON body and
the header `Authorization: Bearer <COUNT_STORE_SECRET>`. Every answer is
JSON and carries `env` (`dev` or `prod`).

| Call | Used by | Input | Output | Errors |
| --- | --- | --- | --- | --- |
| `reserve` | `models`, before the gateway call | `id` (made by the library, a random UUID), `kind` (`generate` or `embed`), `label` or `model`, `image`, `tokens_in_estimate`, `tokens_out_max`, `visitor` (address, or `NOT_A_VISITOR`; absent for embeddings and in development), `question` (S-8: the question's random UUID, with an address only) | `day`, `tier` (`primary`, `fallback` or none), `fallback_allowed`, `units_reserved`, `refused` (none, `daily`, `visitor` or, S-8, `question`), `quota_codes`. S-9: for a `generate` call with `image` true, only the Workers AI share is reserved: `tier` `primary` or none, never `fallback`; `fallback_allowed` false; `refused: daily` when the Workers AI share cannot cover it, nothing written. A named model and an embedding are unchanged | 400 bad input (names the field; in production also a text call with no visitor, or a named model, and, S-8, an address with no question or a question with no address); 401; 500 store error |
| `settle` | `models`, after the gateway call | `id`, `outcome` (`answered`, `refused`, `failed`, `not_sent`), and when answered: `provider`, `model`, `tokens_in`, `tokens_out` | `units_used`; `known: false` if no such reservation is open (already settled, never made, or of an earlier day) | 400, 401, 500 |
| `purge` | daily job (`platformctl purge`) | none | rows deleted per table | 401, 500 |
| `limits` | `cloudflare-*` jobs | the whole set of limits rendered from `config/models.yaml` | number of rows written | 400 (an unknown or missing name), 401, 500 |
| `usage` (`GET`) | weekly job (`platformctl collect`), R-036 comparison | `day` or `month` | per provider and day: `reserved`, `used` | 400, 401, 500 |
| `figures` | weekly job (`platformctl collect`) | `month`, a list of `key`, `value`, `collected_on` | rows written | 400, 401, 500 |
| `month` (`GET`) | monthly job (`platformctl record`) | `month` | the month's figures, usage per provider and day, earlier records | 400, 401, 500 |
| `record` | monthly job (`platformctl record`) | `month`, rows for `monthly` and `service_memory` | rows written; that month's `usage` rows deleted | 400, 401, 409 if the month already has a record |
| `health` (`GET`) | deploy verification, T-02 measurement | none | `schema` version | 401 |

`record`, `figures` and `month` are accepted only by the production Worker,
since monthly records live in production's store (see "Data"); the
development Worker answers 404.

**Calls per model call.** A normal call makes two calls to the Worker:
`reserve` before the gateway call and `settle` after it. A call refused by
a limit makes one. A call that fails or is refused by every provider makes
`reserve` before and `settle` after the result is returned, so the caller
waits on one. On the first call of a UTC day in a fresh Worker instance,
the Worker makes one extra D1 batch for the salt; that is inside the
Worker, not an extra call from the service. Settling after the answer is
returned for answered calls too was considered and not taken: it would put
only one Worker call on the caller's path, but the units in the LLM span
come from `settle`, and the library would need to defer work to the end of
the request on every path.

The sequences:

```mermaid
sequenceDiagram
    participant Lib as models
    participant WK as Worker
    participant D1 as D1 (own database)
    participant GW as Gateway

    Note over Lib,GW: 1. Normal call: two round trips to the Worker
    Lib->>WK: reserve
    WK->>D1: batch: visitor check and count, both reservations
    WK-->>Lib: tier primary, fallback_allowed
    Lib->>GW: chat request
    GW-->>Lib: answer
    Lib->>WK: settle(answered, tokens)
    WK->>D1: batch: reserved to used, OpenRouter request given back
    WK-->>Lib: units used

    Note over Lib,GW: 2. Daily share spent: one round trip, no gateway call
    Lib->>WK: reserve
    WK->>D1: batch: no row has room, nothing written
    WK-->>Lib: refused daily
    Note over Lib: LimitReached(daily)

    Note over Lib,GW: 3. New question with the visitor at 10 questions, or question at 6 calls (S-8): one round trip, no gateway call
    Lib->>WK: reserve(question)
    WK->>D1: batch: visitor at 10 questions or question at 6 calls, nothing written
    WK-->>Lib: refused visitor, or refused question
    Note over Lib: LimitReached(per visitor), or LimitReached(per question)

    Note over Lib,GW: 4. Gateway fault after a reservation
    Lib->>WK: reserve
    WK-->>Lib: tier primary
    Lib->>GW: chat request
    GW-->>Lib: error (not a quota refusal)
    Note over Lib: fault returned to the caller first
    Lib->>WK: settle(failed)
    WK->>D1: batch: reservation and the question's call given back, and the question itself if it holds no call (S-8)

    Note over Lib,GW: 5. Worker unreachable or slow
    Lib-xWK: reserve, no answer within 2 seconds
    Note over Lib: NoCapacity, gateway not called (R-056, R-048)
    Lib-->>WK: settle(not_sent) after the return, gives back a reservation that may have been written
```

**Atomicity.** Each call's effect is one D1 `batch`. Cloudflare's D1
documentation (read 2026-12-04) says a batch runs its statements in order
in one SQLite transaction and commits them together, and that nothing of
it takes effect if one statement fails; and that each D1 database is
single-threaded and processes queries one at a time. `reserve` is one
batch: make sure today's usage rows exist; insert the reservation row with
the units it holds, its conditions evaluated in the same statement on the
current usage, shares and visitor counts (the row is inserted only if some
share has room and the visitor is allowed: S-8, either the question already holds a call today and fewer than
6, or it is new and the visitor has fewer than 10 questions); add the
row's units to `usage.reserved`; raise the visitor counter only if the row
was inserted (S-8: raise the visitor's question count only if
the row was inserted and the question is new, then raise the question's
call count); read the row back. So the decision and the writes it allows
are one statement and one transaction: a second `reserve` that arrives at
the same moment runs after the first and sees its writes, and two calls
cannot both take the last of a share, the tenth question or the sixth
call of a question. A flag on the
reservation row makes a repeated `reserve` with the same `id` change
nothing. `settle` is one batch guarded by "the reservation with this `id`
exists" and ending by deleting it, so settling twice changes nothing.
(S-8) For a call not answered, the same batch first lowers the
visitor's question count if the question holds only this call, then
lowers the question's call count, then deletes a question left holding
none, each guarded by the same "exists".
Unconfirmed by test: the documented transaction and the one-at-a-time
processing; T-02 sends 20 `reserve` calls at once against a share with
room for 10 and checks that exactly 10 are granted.

**Authentication.** One secret per environment, `COUNT_STORE_SECRET`,
listed in `keys/record.yaml` under provider `cloudflare` with the
identifiers `counts-dev-secret` and `counts-prod-secret`. It is a random
value of 32 bytes the owner makes (the runbook gives the command); it is
not a Cloudflare token and grants nothing at Cloudflare. It is stored in
three places: as a Worker secret, set by the `cloudflare-*` job on every
deploy from the GitHub environment secret of the same name; as that
GitHub environment secret, which the `evals` job also reads; and, in
production, as a Railway variable of each service that calls models. The
Worker compares the header with its secret in constant time and refuses
anything else with 401 before touching the database. Rotating it: replace
the GitHub secret, rerun the `cloudflare-*` job, then replace the Railway
variables; calls fail as faults between the last two steps. The steps are
written in `platform/docs/key-rotation.md` by T-11.

**Schema ownership.** `platform/store/schema.sql` is the one definition of
the tables. The `cloudflare-*` jobs apply it with `wrangler d1 execute`,
using `CLOUDFLARE_EDIT_TOKEN`, which already holds "D1 Edit"; every
statement is idempotent (`if not exists`). The Worker does not create
tables. There is no migration tool, so no bookkeeping table is added to the
store (R-056, fourth criterion); a later change of a column is a new,
reviewed SQL file applied the same way. The schema version is a constant
in `schema.sql` and in the Worker, and `health` returns it. After this
design nothing needs `CLOUDFLARE_D1_TOKEN`: services call the Worker,
`platformctl` calls the Worker, and tables are created with the edit
token. It is retired at the go-live rotation.

**Logging.** The Worker logs nothing of a request's body. Its
`wrangler.toml` turns Workers observability off. Unconfirmed that with
it off Cloudflare keeps nothing of a request body (T-02, from Cloudflare's
documentation).

**Testing without Cloudflare.** Two layers, both run by
`scripts/test.sh` locally and in the `tests` job of `gate`, with no key:

- The Python fake of the count store, kept in `portfolio_platform_fakes`,
  now stands in for the Worker's interface: a small HTTP server on
  localhost that answers the calls above from SQLite, using the same
  `schema.sql`, with a switch that makes it unreachable, slow or refuse
  the secret. The library's tests (T-12 to T-14) run against it.
- The Worker's own tests run in Cloudflare's local runtime with a local
  D1: Vitest with Cloudflare's `@cloudflare/vitest-pool-workers`, which
  runs tests inside `workerd` with Miniflare's D1 (unconfirmed that it
  runs on a GitHub runner without an account or token; T-11 checks it
  first, and if not, the Worker's handlers are tested against Node's
  SQLite behind the same binding interface).
- One file of request and answer examples, `platform/store/examples/`,
  is run against both the Worker and the fake, so the fake cannot drift
  from the Worker. Each example names the requirement it proves.

**Language and layout.** TypeScript, because `wrangler` bundles it
without a separate build step and its types keep the JSON shapes of the
calls in one checked place. Layout:

| Path | What |
| --- | --- |
| `platform/store/schema.sql` | Tables and indexes, idempotent |
| `platform/store/examples/` | Request and answer examples for the calls, shared by both test layers |
| `platform/store/worker/src/` | The Worker |
| `platform/store/worker/test/` | Its tests |
| `platform/store/worker/wrangler.toml` | Two environments, `dev` and `prod`, each with its Worker name and its database binding; observability off |
| `platform/store/worker/package.json`, `package-lock.json` | `wrangler`, `vitest`, the pool, `typescript`, pinned |

`scripts/test.sh` gains a step after Python: when Node.js 22.12 or newer
(what `wrangler` 4 requires; seen 2026-12-04) is
on the PATH, `npm ci` and `npm test` (type check, then Vitest) in
`platform/store/worker`; otherwise the step is skipped with a message, as
the Python step is. The `tests` job installs Node with
`actions/setup-node` pinned by SHA, so in CI the step always runs.

**Limits and cost (G-4).** The free plan figures were read from
Cloudflare's documentation on 2026-12-04 and are unconfirmed in use. The
load per day is estimated here from the shares, not measured.

| Limit (free plan) | Figure | What this design uses at most | Status |
| --- | --- | --- | --- |
| Workers requests per account | 100,000 a day, reset at 00:00 UTC; past it, error 1027 | about 2,400: the shares allow about 1,150 text calls a day (6,000 + 4,000 units at about 9 units a simple question, the assumed cost in R-023's note, plus 50 OpenRouter requests), two Worker calls each, plus the jobs. Embeddings cost fewer units, so more of them fit; even at 1 unit each, 10,000 embedding calls would make 20,000 Worker calls | documentation, 2026-12-04; unconfirmed in use (T-02) |
| Workers CPU time per request | 10 ms | one HMAC, JSON and the batch; waiting on D1 is not CPU time | documentation; unconfirmed that `reserve` fits (T-02 reads CPU time from the Worker's metrics) |
| Subrequests per request (D1 queries count) | 50 | at most 2 batches per call | documentation, 2026-12-04 |
| Workers per account | 100 | 2 | documentation, 2026-12-04 |
| D1 rows written | 100,000 a day | about 16 per model call (about 8 per batch, counting index writes, which add one row each), so about 18,000 a day at the most. S-8: a visitor call also writes its question row and its index entry, and a given-back call may delete both, so about 20 per visitor call and about 22,000 a day at the most | documentation, 2026-12-04; per call estimate unconfirmed (T-02 reads `rows_written` from each batch) |
| D1 rows read | 5,000,000 a day | a few dozen per call | documentation, 2026-12-04 |
| D1 storage | 500 MB per database, 5 GB per account | small tables, purged daily, except the monthly records | documentation, 2026-12-04 |
| Counted calls per visitor (S-8) | not a provider limit | at most 60 a day (10 questions of at most 6 calls), against 10 before T-25; the Workers and D1 figures above are set by the shares, not by visitors, so they do not change | spec, R-022 as proposed |

The binding limit is the Workers daily request count, and it is shared by
both Workers and by anyone who sends requests to their public addresses
(see "Risks"). Past any of these limits Cloudflare refuses; nothing is
billed on the free plan, and the account has no payment method, so G-4's 0
USD holds; the library then fails closed with `NoCapacity`.

**What gets simpler or goes away, compared with the REST design.**

- Three or four store calls per model call become two, of which one for a
  call refused by a limit.
- No service holds a D1 token or can run SQL; a faulty service can do no
  more than the calls allow (ADR-0006).
- A development secret cannot reach production's store: the Worker refuses
  it, not our configuration.
- The library no longer reads the `limits` table, caches nothing for five
  minutes, and holds no unit rates, salt or quota codes of its own.
- The salt never leaves the store; purging earlier days is done by the
  Worker.
- `CLOUDFLARE_D1_TOKEN` is not needed by anything and is retired at the
  go-live rotation, so the key-identifier check of the library covers one
  Cloudflare token instead of two.
- What is added: a second language, a deploy step per environment, one
  secret per environment, and a public address per environment.

**Before the client is written (T-02).** The time one call to a Worker
takes is not measured, from a GitHub runner or from Railway, and nothing
has been deployed as a Worker yet. The first step of T-02 is to measure
it: the `confirm` workflow, started by hand in `development`, deploys a
minimal `counts-dev` Worker (`health` and one conditional add on a scratch
table) with a secret made inside the job and never stored, makes 20
`health` and 20 conditional-add calls from the runner, prints the median
and the slowest, and removes the scratch table. The measure is "clearly
faster" if the median of the conditional add is below 0.15 seconds, a
threshold chosen here against the 0.25 to 0.49 seconds per statement
measured over the REST API (OQ-046). If it is not, the result comes back
to the owner before T-11 starts. The time from Railway is measured when
the first service is deployed (T-17); until then it is unconfirmed.

### Telemetry for one request (R-007 to R-014, R-029, R-042, R-051)

```mermaid
sequenceDiagram
    participant Client
    participant App as Project code
    participant Tel as telemetry
    participant Graf as Grafana Cloud

    Note over App,Tel: telemetry.setup() once at start, no network call
    Client->>App: Request
    App->>Tel: Start trace (project, service, environment)
    App->>App: Do the work, log lines, model calls
    App->>Tel: Record metrics, note highest memory use
    App-->>Client: Response
    App->>Tel: End of request: flush traces, logs, metrics
    Tel->>Graf: Three OTLP exports at the same time
    Graf-->>Tel: Accepted, or abandoned after 1 second in total
    Note over Tel,Graf: Nothing more is sent until the next request
```

How it works:

- **Languages.** The behaviour below is the contract (C-002). It is
  implemented twice in this slice: the Python `telemetry` module, and a Go
  package with the same functions, which the sample service uses. A
  service in another language meets C-002 with its own OpenTelemetry SDK
  and these rules.
- **One way in (R-011).** `telemetry.setup(project, service)` configures
  the OpenTelemetry SDK (D-029) with one destination, Grafana Cloud's OTLP
  address, read from the environment together with a write-only token.
  Grafana recommends a collector for production; one cannot run here,
  because nothing always-on may run on Railway (D-041), so services send
  directly (ADR-0003).
- **Metrics, logs, traces (R-007 to R-009).** All three go over OTLP to the
  same address. Trace context is passed between services in the standard
  header, so a request through two services is one trace.
- **At request time only (R-013).** The SDK's periodic metric export and
  its batching timers are not used. A request wrapper calls a flush for all
  three signals when the response has been sent, and nothing is exported
  outside it. The flush has one budget of 1 second for all three exports
  together, far inside the 30 seconds R-013 allows. This is what lets a Railway
  service sleep: Railway counts any outbound packet as activity.
- **A failed export (R-014).** The three exports run at the same time,
  with the exporter's retries turned off, under the single 1 second
  budget; what has not been accepted by then is dropped. So even where the flush has to run before the response, a request is at
  most 1 second slower when the store is down. Vercel freezes a function
  once it has answered, so there the flush must run before; that belongs to
  the later TypeScript task, since no Vercel consumer exists in this slice. An export
  error is swallowed and counted in memory; it never raises into the
  request.
- **Source (R-012).** Every signal carries three resource attributes:
  project, service and environment. `setup()` refuses to start without the
  first two; the environment comes from a variable and defaults to
  `unattributed`, never to another project's name.
- **LLM traces (R-010, R-051).** The client library opens a span for every
  call, answered or refused, inside the current trace, with the attributes
  R-051 lists, using OpenTelemetry's names for generative-AI attributes
  where they exist.
- **Memory (R-029).** At each flush the wrapper records the process's
  highest memory use so far as a gauge.
- **Keys (R-042).** A filter on all three signals drops any attribute or
  log field whose name looks like a credential and masks any value that
  matches a configured key's pattern.
- **Visitor addresses (R-053).** The helper turns off the SDK's recording
  of the client's address and forwarding headers on incoming requests, and
  the same filter drops those attributes if anything else sets them.

### Monthly record and housekeeping (R-029 to R-038, R-049, R-053)

```mermaid
sequenceDiagram
    participant Cron as Scheduled CI job
    participant Ctl as platformctl
    participant Prov as Providers' usage figures
    participant Graf as Grafana Cloud
    participant WK as Count store Worker (production)

    Note over Cron: Daily at 00:05 UTC
    Cron->>Ctl: purge
    Ctl->>WK: purge: delete salts, visitor rows and reservations older than today
    Cron->>Ctl: railway verify (settings of every service on the account)
    Note over Cron: Weekly
    Cron->>Ctl: collect
    Ctl->>Graf: Highest memory per service, telemetry volume
    Ctl->>Prov: Usage so far this month
    Ctl->>WK: usage (count store totals, for R-036)
    Ctl->>WK: figures: store the week's figures
    Note over Cron: First day of each month
    Cron->>Ctl: record
    Ctl->>WK: month: read the month's figures and usage
    Ctl->>WK: record: write the monthly record
    Ctl-->>Cron: Fail the job if a limit of R-032 to R-038 is broken
```

How it works:

- **Through the Worker.** `platformctl purge`, `collect` and `record` call
  the production Worker with the production `COUNT_STORE_SECRET`, in jobs
  that run in the `production` environment. They hold no D1 token and run
  no SQL. The development store holds no visitor rows; its reservations of
  earlier days are deleted by its own Worker on the first call of each
  day, so no scheduled job needs the development secret.

- **Why weekly.** The telemetry store keeps 14 days (D-029), so a month's
  highest memory figure has to be collected before it disappears.
- **The record (R-030).** One row per provider and month: amount charged in
  USD, usage in the provider's own measure, and where the figure came from.
  A provider whose figure could not be read is written as "not measured".
  The record also holds each Railway service's memory budget and highest
  measured use, and names any service over budget (R-049). The figures
  collected each week are part of the same record.
- **Where figures come from.** Seen in T-04 (OQ-077, 2026-12-07): Cloudflare's
  units and request counts through its analytics API with an edit-class
  token; Railway's and Neon's usage through their APIs; GitHub Actions
  billed at 0 while the repository is public; OpenRouter typed by the
  owner, since its key stays in the gateway. Grafana's still to be asked.
  The paragraph as written before T-04: Unconfirmed for every provider (T-04):
  Railway usage and GitHub Actions minutes through their APIs, Grafana
  usage from its own usage metrics, Cloudflare units from its analytics
  API, OpenRouter from its key-usage endpoint, Vercel from its API. For any
  provider where no figure can be read by a program, the owner types the
  month's figure from the provider's billing page into
  `platform/costs/manual.yaml`, and the record marks it as entered by hand.
- **Limits (R-032 to R-038).** `platformctl record` compares the month with
  the limits in configuration and fails the job, which notifies the owner
  by GitHub's own email, when one is broken.
- **Railway alert and stop (R-031, R-052).** Set by the owner in Railway's
  usage settings from the checklist; `platformctl railway verify` reads
  them back (unconfirmed that the API exposes them; T-03).
- **Weekly checks.** The same weekly job runs the live tests, reads the
  week's production LLM traces for a blocked model (R-044, R-045), and
  compares the three usage totals (R-036).
- **CI minutes.** Daily job about 2 minutes, weekly jobs about 20 in all,
  roughly 150 minutes a month before any project's own tests and evals.
  Once the repository is public, GitHub does not charge standard runners
  for it (its pricing page, not re-read on 2026-12-03), which makes R-037
  easy to meet.

## How each requirement is met

| Requirement | Met by |
| --- | --- |
| R-001 | `platform.yaml` and `platformctl validate` |
| R-002 | Workflows on `push` to `main`; Railway connected to `main` only |
| R-003 | `target` field; validation rejects other values, and Railway-only settings on Vercel |
| R-004 | `tests` job on the pull request and on `main`; required `gate` check; Railway "Wait for CI"; Vercel `deploy` needs every job |
| R-005 | `evals` job on `main` using the harness's exit status; same gating of the deploy |
| R-006 | Host variable stores hold production keys; `keys` job gates the deploy |
| R-007 to R-009 | `telemetry` over OTLP to Grafana Cloud |
| R-010, R-051 | LLM span opened by `models` for every call |
| R-011 | One destination configured in `telemetry.setup()` |
| R-012 | Three resource attributes; `setup()` refuses without them |
| R-013 | Flush at request end only; no export timers |
| R-014 | One 1 second budget for all exports, retries off; errors swallowed |
| R-015 | `models` configured with its environment's gateway address only |
| R-016 | Rule table in `config/models.yaml`, evaluated in `models` |
| R-017, R-018 | Dynamic route and `limits` table, both generated from `config/models.yaml`; the Worker reads the limits on every call |
| R-019 | Worker `reserve` against each share; `fallback_allowed`; fallback output in the route. S-9: for a request with an image, `reserve` against the Workers AI share only, and no fallback in the route |
| R-020 | `NoCapacity` only for quota refusals and an unreachable Worker or store; other errors are faults; 2 seconds for `reserve` inside the 5 |
| R-021 | `provider` and `model` on the answer object |
| R-022 | Per-visitor counter raised in the same Worker batch as the reservation, only below 10; address required in production by the library and the production Worker. S-8: the counter counts questions, below 10, and each question's calls, below 6, in the same batch (T-25) |
| R-023, R-048 | Per-environment usage rows and shares, checked in one batch by `reserve`; `LimitReached(daily)`; fail closed when the store cannot be reached |
| R-024 | `embed()` fixed to `bge-m3`; no fallback |
| R-025 | One count store and one Worker per environment, each bound to its own database and accepting only its own environment's secret; `usage` call reads each total |
| R-026 | `platformctl railway plan` and the owner; daily `railway verify`; weekly sleep test |
| R-027, R-028, R-050 | `platformctl validate`; `platformctl railway verify` |
| R-029 | Memory gauge recorded by `telemetry` |
| R-030 | `platformctl collect` and `record`, through the production Worker's `figures`, `month` and `record` calls; rows in the count store |
| R-031, R-052 | Owner's checklist; `platformctl railway verify` |
| R-032 to R-034, R-037, R-038 | Limit checks in `platformctl record` |
| R-035 | Sum of budgets in `platformctl validate` |
| R-036 | Units computed in `models`; weekly comparison with Cloudflare's figure |
| R-039 | Two GitHub environments; separate tokens, gateways, stores, Workers and Worker secrets; each key's identifier checked, and a development secret refused by the production Worker, as the table in "Deploy" says |
| R-040 | `secrets` job as a required check on `main`; GitHub push protection; weekly history scan |
| R-041 | `keys/record.yaml` and `platformctl keys check` |
| R-042 | Credential filter in `telemetry` |
| R-043 | OpenRouter key stored in the gateway; services hold only a Run token |
| R-044, R-045 | Blocked lists checked by `platformctl validate`; weekly trace check |
| R-046 | Production gateway logging off; no text in production spans |
| R-047 | `platform/testdata/REGISTER.md` and a test that every data file is listed |
| R-049 | Over-budget services named in the monthly record |
| R-053 | Daily salt made and kept by the Worker, HMAC of the address computed by the Worker, address never written; purge by the Worker on the first call of a day and by the daily job; client address kept out of telemetry |
| R-054 | `model=` accepted only in development, from the allowed list |
| R-055 | `image` metadata; image-capable model node in the route. S-9: the image branch first in the route, ending after the image model; `map.fallback_reads_images: false` checked by `platformctl validate`; the library refuses to send an image when the store answers tier `fallback` |
| R-033 | Only free OpenRouter models: `platformctl validate` refuses an OpenRouter id not ending in `:free`; limit checks in `platformctl record` |
| R-056 | Counts in D1, outside Railway, reached through the Worker; `NoCapacity` when the Worker cannot be reached; only the tables of "Data", no bookkeeping table |

## Interfaces to other projects

All three contracts are still Proposed. Their schemas will be written at
the locations below as the first build tasks and proposed to the
coordinating session, which registers them. Consumers build against them
only once they are Active. What follows is the content each schema will
carry, not the schema.

**C-001 Deployment: `platform/contracts/c-001-project-description.schema.json`**

| Field | Meaning |
| --- | --- |
| `project`, `service` | Names used for deploys and telemetry |
| `target` | `railway` or `vercel` |
| `tests` | The command that runs the project's tests |
| `evals` | The command that runs its eval set through the harness; absent if it has no AI feature |
| `watch_paths` | Derived, not written: the folders whose change deploys the service |
| `memory_budget_mb` | Required for Railway |
| `keys` | Names of the keys the service needs, never values |
| `always_on`, `volumes`, `database` | Exist only so that validation can refuse them on Railway |

**C-002 Telemetry in: `platform/contracts/c-002-telemetry.md`**

Stated at the level of the protocol, so any language can meet it: OTLP over
HTTP to one address; the three resource attributes; the two environment
variables for address and token; export only at the end of a request,
within 1 second, with no timers; no keys, no client address, and in
production no prompt or answer text; the attribute names of an LLM span.
Then the public functions of the two helpers that implement it (`setup`,
the request wrapper, a logger, a meter), in Python and in Go.

**C-009 Model access: `platform/contracts/c-009-model-access.md`**

`generate(messages, tools=None, response_format=None, visitor_address=None,
model=None)` and `embed(texts)`; the answer object with `text`, `provider`,
`model`, `label`, `usage`; the exceptions `LimitReached` (with which limit)
and `NoCapacity`; the rule that production callers must pass `visitor_address` or
`NOT_A_VISITOR`; and, per host, the one request header from which the
visitor's address may be taken. It also names the variables a service sets
for `models`: the gateway's address and token, and the count store
Worker's address and `COUNT_STORE_SECRET`. Written on 2026-12-04 (T-05c)
and proposed for registration (P-018); the header on Railway is `X-Real-Ip`
(seen on 2026-12-04, OQ-063), and Vercel's waits for T-03.
S-8 (OQ-053): a visitor's calls are
made inside a question, `models.question(visitor_address)`, whose calls are
refused past 6 with `LimitReached(per_question)`.

Fakes of the gateway, the count store Worker and the telemetry receiver are kept
beside the schemas, because ../../shared/CONTRACTS.md has consumers build
against a fake provider.

Consumed: none. The eval gate uses only an exit status (owner, OQ-023);
that an eval run refused for lack of share exits as failed is asked of
`evals` in P-013.

## Data

Synthetic demo data only. What platform stores, and where:

| Data | Where | Kept for |
| --- | --- | --- |
| Visitor counter: HMAC of address, day, count (S-8, of questions; of calls before T-25) | Count store, production | Until the next day's purge |
| Question counter (S-8): day, HMAC of address, the question's random identifier, count of calls held | Count store, production | Until the next day's purge, or until the question holds no call |
| Day's salt | Count store, production | Until the next day's purge |
| Usage per environment, provider and day | Count store | Production: until the month's record is written. Development: deleted by its Worker once older than the previous month |
| Open reservations: id, day, units, OpenRouter request, the visitor's hash, and (S-8) the question's identifier | Count store | Until settled, or until the next day's purge |
| Limits in force | Count store | Replaced on each change |
| Monthly records, with the figures collected for them | Count store, production | Indefinitely |
| Telemetry without prompt or answer text | Grafana Cloud | 14 days (the plan's limit) |
| Prompt and answer text, development only, when switched on | Grafana Cloud, development gateway logs | 14 days |
| Key names and dates | `keys/record.yaml` in the repository | Indefinitely |

Count store tables, each with its key before the semicolon:
`visitor_counts(day, visitor_hmac; n)`, `salts(day; salt)`,
`usage(day, provider; reserved, used)`,
`reservations(id; day, visitor_hmac, wai_units, or_requests, applied)`,
and, S-8, `questions(day, visitor_hmac, question; calls)`, a
column `question` in `reservations`, and `n` in `visitor_counts` counting
questions,
`limits(name; value)`,
`record_figures(month, key; value, collected_on)`,
`monthly(month, provider; usd, usage, source)`,
`service_memory(month, service; budget_mb, peak_mb)`.

Test data: fixtures are written by hand or generated, and each is listed in
`platform/testdata/REGISTER.md` with how it was made (R-047).

## Test strategy

Every test names the requirement it proves, as
`test_r022_eleventh_call_is_refused`.

- **Unit.** Labelling rules, token estimate, tier choice from a `reserve`
  answer, the address cut for IPv6, credential filter, description validation, key-record checks,
  memory sum, blocked lists, limit checks of the monthly record. No
  network.
- **Integration against fakes.** A fake gateway (scripted answers, quota
  errors, fallback), a fake count store Worker (a localhost HTTP server
  answering the Worker's calls from SQLite with the same `schema.sql`, and
  a switch that makes it unreachable, slow or refuse the secret), a fake
  OTLP receiver that records what
  arrives and when. These prove fallback, both refusals, request-time-only
  sending, the 1 second limit and the absence of keys and text.
- **The Worker.** Its own tests in Cloudflare's local runtime with a local
  D1 (see "The count store Worker"): each call, both refusals, the
  conditional SQL at the limit, the salt and the purge, the HMAC, the
  secret refused, a repeated `reserve` or `settle` changing nothing. The
  shared examples in `platform/store/examples/` run against both the
  Worker and the Python fake.
- **Contract.** The schema of C-001 against example descriptions, valid and
  invalid; the public surface of the helpers and of `models` against C-002 and
  C-009; the same telemetry tests run against the Python and the Go
  helper.
- **Live, with development keys.** Run on the weekly schedule and by hand,
  not on every change, to protect the development share: one call per
  label through the real gateway, one forced fallback, one embedding, one
  image request; a telemetry round trip read back from Grafana within 5
  minutes; the sample service deployed to Railway, gated by a deliberately
  failing check and then a passing one; the sleep test; `health`, one
  `reserve` and one `settle` against the development Worker, with their
  time printed.
- **Production checks.** Daily: Railway settings verified. Weekly, and by
  hand after a production deploy: a marker prompt sent and searched for in
  telemetry and gateway logs (R-046). On every push to `main`: the key
  record checked.
- **Eval.** None of platform's own (D-018).

## Deployment and operations

Nothing of platform's runs continuously. What exists per environment:

| Thing | Development | Production |
| --- | --- | --- |
| Cloudflare AI Gateway | `portfolio-dev`, logging on | `portfolio-prod`, logging off |
| Cloudflare token for the gateway | `CLOUDFLARE_GATEWAY_TOKEN` in the `development` environment | the same name in `production` |
| Count store (D1) | `counts-dev` | `counts-prod` |
| Count store Worker, bound to that database only | `counts-dev` | `counts-prod` |
| Worker secret | `COUNT_STORE_SECRET` in the `development` environment | the same name in `production`, and as a Railway variable of each service that calls models |
| Cloudflare edit token (tables, Worker deploy, route) | `CLOUDFLARE_EDIT_TOKEN` in `development` | the same name in `production` |
| OpenRouter key (stored in the gateway) | development key | production key |
| Grafana write token | development | production |
| Grafana read token for the weekly job | none | one |
| Railway, Vercel | not deployed (owner, OQ-016) | services |

Both environments share one Cloudflare account, so they share its daily
allowance; the shares of R-023 and R-048 are what keeps them apart. They
also share the Workers daily request limit of the account (see "The count
store Worker").

What the owner does, once, from a checklist in `platform/docs/runbook.md`
(written during the build): create the Cloudflare, Grafana Cloud and
OpenRouter accounts and accept their terms; create both sets of keys and enter them as secrets of the two GitHub
environments and as host variables; add each key to
`keys/record.yaml` with its identifier; create the two gateways, with
logging off on the production one, and store the OpenRouter keys in them;
on Railway set each service as `platformctl railway plan` prints (root
folder, watch paths, sleeping on, "Wait for CI" on), and set the 5 USD
alert and the 10 USD hard limit; on OpenRouter
forbid routing to providers that train on prompts; on Vercel nothing, since
`vercel.json` turns off deploys from Git. Before the first production
deploy the owner replaces every production key that was used in testing and
updates the record. For the count store Worker the owner makes the key
changes listed under "Key changes this design needs"; the Workers
themselves are created by the `cloudflare-*` jobs, not by hand.

What platform's workflows do: create the count store's tables, deploy
each Worker and set its secret, write the limits through the Worker and
apply the gateway route from configuration (the `cloudflare-*` jobs of
`gate`, see "Deploy"); run the gates; run the daily, weekly and monthly
jobs. The `cloudflare-*` jobs need a Cloudflare token with edit rights:
"D1 Edit" and "AI Gateway Edit", which it has, and a permission to deploy
Workers, which it does not have yet (see "Key changes this design needs").
There is one per environment, each held in its GitHub environment and so
usable only on `main`, and each is listed in the key record like any other
key. Because Cloudflare's permissions cover the whole account, the
development edit token could deploy over the production Worker; this
design never does, and it is listed under "Risks". The Railway and Vercel API
tokens used by the `keys` job, the daily verification and the Vercel
deploy live in the `production` environment.

When something fails: a failed scheduled job emails the owner through
GitHub. The runbook says what each failure means and what to do.

## Key changes this design needs

The owner's instruction of 2026-12-04: the current keys are used as they
are until go-live, and at go-live both sets are rotated once. So every
change of a key that ADR-0006 needs is listed here, split by when it is
needed. Names only; the values are the owner's.

(a) Needed before the Worker can be built or tested at all:

1. The development `CLOUDFLARE_EDIT_TOKEN` gains a permission to deploy
   Workers ("Workers Scripts Edit", unconfirmed that it is the right and
   only one; T-02), because without it the T-02 measurement cannot deploy
   even a test Worker. Unconfirmed that Cloudflare lets an existing token's
   permissions be changed without changing its value; if it does, nothing
   is pasted anywhere and the key record is unchanged.
2. A development `COUNT_STORE_SECRET`: a random value the owner makes once,
   stores as a secret of the `development` environment, and adds to the
   key record. It is needed only when T-11 deploys the development Worker;
   the T-02 measurement makes a throwaway secret inside its own job.

(b) Can wait for the go-live rotation:

3. The production `CLOUDFLARE_EDIT_TOKEN` is replaced by one holding "D1
   Edit", "AI Gateway Edit" and the Workers deploy permission, so
   `cloudflare-prod` can deploy the production Worker. Until then
   `cloudflare-prod` cannot run, and nothing serves visitors anyway.
4. A production `COUNT_STORE_SECRET`, stored in the `production`
   environment and as a Railway variable of each service that calls
   models, and added to the key record.
5. `CLOUDFLARE_D1_TOKEN`, both environments, is retired: deleted at
   Cloudflare, removed from both GitHub environments, and marked
   `replaced` in the key record. Nothing in this design reads it; the
   `confirm` workflow's REST checks that still use it are removed by T-02.
6. Both gateway tokens are narrowed to "AI Gateway Run" and the direct call
   to Workers AI is tested to be refused (OQ-027c; owner, 2026-12-04).
   Listed for completeness; it is not caused by this design.
7. The development edit token and the development `COUNT_STORE_SECRET` are
   rotated with the rest of the development set, as every key is.

## Risks

| Risk | Effect | What this design does |
| --- | --- | --- |
| A gateway fact of OQ-027 still open proves false (the dynamic route with a live request, embeddings, images, the narrowed token) | Parts of the model flow must change; D-025 names Portkey on Cloudflare Workers as the fallback | T-01 checks them before any model code is written; the address and header were settled by the `confirm` runs (OQ-045) |
| D1 over the REST API was too slow (0.25 to 0.49 seconds per statement) and a D1 token reached both databases (OQ-046) | Three or four such calls per model call; a development token could read production's salts and hashes | Replaced by the Worker (ADR-0006): two calls per model call, no D1 token in any service, each Worker bound to its own database |
| One call to the Worker is not clearly faster than a REST statement | Every model call still waits about as long as before | Not measured yet. T-02 measures it first, before T-11 is built; below 0.15 seconds median from a GitHub runner is "clearly faster"; otherwise it comes back to the owner. The time from Railway is measured at T-17 |
| The Workers' addresses are public and the free plan allows 100,000 Worker requests a day for the whole account | Anyone sending requests to a Worker, even refused ones, or a demo flooded with refused calls, can spend the day's requests; then every model call gets `NoCapacity` until 00:00 UTC | Accepted: the store fails closed, so the budget (G-4) holds and only availability is lost. The model calls themselves use about 2 to 3 percent of the limit. Cloudflare's own rate limiting in front of the Worker is not designed here; if it happens, it comes back to the owner |
| The visitor's address is sent to the Worker to be hashed | Cloudflare sees the address in transit; R-053 would break if the Worker or Cloudflare kept it | The Worker writes and logs nothing of it and has observability off; unconfirmed that Cloudflare keeps nothing of a request body then (T-02). The alternative, hashing in the library, is named in "A model call" |
| A Cloudflare edit token covers the whole account | The development edit token, once it may deploy Workers, could replace the production Worker or alter `counts-prod` | Same exposure as the D1 token today. This design deploys production only from the `production` environment; the edit tokens live only in the GitHub environments, never in a service. Stated plainly here |
| The fake drifts from the Worker | Library tests pass against a store that behaves differently | The same examples run against both (`platform/store/examples/`), and both use `schema.sql` |
| The repository becomes public (owner, OQ-032) | Everything in it and its whole history is visible to anyone, including briefs, decisions, commit author details and, later, key identifiers and account identifiers in the key record | Task T-00 scans every branch and tag for keys and personal details and reports to the owner before the switch; the owner makes the switch |
| Until the switch, `main` is not protected | A direct merge can bypass the checks; only the deploy is blocked | No production deploy before the switch; T-08 and T-17 depend on T-00 |
| Railway settings cannot be read through its API | R-026, R-027, R-031, R-052 can be verified only by the owner's eye | T-03; where there is no API the owner ticks a checklist kept in the repository, marked as done by hand (owner, OQ-033) |
| Providers' usage figures cannot be read by a program | The monthly record depends on figures typed in by the owner | T-04; accepted by the owner (OQ-033) and marked "entered by hand" in the record |
| The estimate reserved before a call is lower than what the call really uses | A share is exceeded by the difference | The estimate includes the full requested output; settled after each call |
| Railway settings are typed in by hand | A service could run without sleeping until the next daily verification | Accepted for at most a day; the 10 USD hard limit is the backstop |
| No telemetry helper for TypeScript in this slice | A Vercel consumer must follow C-002 with the plain SDK, and how to flush before a function is frozen is unconfirmed | A later task, started when the first Vercel consumer needs it |
| Units computed by us drift from Cloudflare's count | Fallback starts too early or too late | Weekly comparison (R-036); rates live in configuration |
| The salt sits beside the hashes for a day | Someone who reads the production store that day could recover addresses by trying them all | Accepted for one day; both are deleted daily; no service can read either, since the Worker has no call that returns them; only the production edit token (and, while it exists, any D1 token of the account) can read the database |
| A development token can technically call the production gateway, since Cloudflare's Run permission covers every gateway in the account | R-039's "refused" rests on our configuration, not on the provider | The library checks the key's identifier against the record before its first call and refuses on a mismatch; stated plainly here |
| Railway's "Wait for CI" waits for every check on the commit | An unrelated project's failing check blocks another project's deploy | Jobs run only for the projects a change touches; a change touching two projects gates both, which is intended |
| Eval runs on every merge use the development share (4,000 units) | Late merges on a busy day are not deployed until 00:00 UTC | Evals run once per change, on `main` only; the size of eval sets is for `evals` and each project to set |
| Evals run after the merge, not before | A change can be merged and then fail its evals | The deploy is skipped and the previous version keeps serving; `main` holds an undeployed commit until it is fixed |
| One visitor may cause up to 60 counted calls a day, not 10 (S-8; accepted by the owner, OQ-053) | At the per-call costs of R-023's note, one visitor using a full day's limit on hard calls can spend all of production's Workers AI share, and two or three on medium calls; other visitors then get the fallback, then `LimitReached(daily)` until 00:00 UTC | Accepted: the daily share still caps all visitors together, so the budget (G-4) holds and only availability is lost. The cap of 6 calls per question bounds a consumer's runaway agent loop; nothing else in this design limits one visitor further |
| The header carrying the visitor's address can be forged | The per-visitor limit can be bypassed | T-03 confirms the header per host; the daily cap still holds |
| Free tiers change | Limits or models stop working | Every limit and model is in configuration (R-018) |
| Railway's configuration file is deprecated (works until 2027-01-01) | Any reliance on it would break | Not used; settings are set by hand and verified |

## Task breakdown

Small tasks, each on its own branch, each naming its requirements. Model
tier is the session model proposed for the worker, as the owner asked:
Sonnet for routine implementation and tests, and as the floor for anything
that touches keys, security settings or operations; Opus for design-heavy
pieces and review; Haiku only for small mechanical work (changed on
2026-12-03 with the owner's agreement: T-08, T-22 and T-24 moved from Haiku
to Sonnet). Tests are written before the code
in every task.

The owner's checklist (T-24) comes first, then the confirmation tasks,
which need the owner to have created the accounts and development keys.

How a confirmation task uses a key (owner, OQ-036): a worker writes each
check as a script; the script runs as a workflow the owner starts by hand,
in the `development` environment, and prints only results, never a value.
No session is ever given a key. This is why T-01 to T-04 wait for the
repository to be public, the environments to exist and P-007 to be
applied.

| Task | What | Requirements | Needs | Tier |
| --- | --- | --- | --- | --- |
| T-00 | Before the repository is made public: scan every branch, tag and pull-request ref for keys and for personal details, list what would become visible, and report to the owner. The owner then makes the switch and, from the checklist: protects `main` (pull request required, no direct pushes, no bypass; the required `gate` check is added after T-17 is merged, because the check does not exist before), creates the two environments restricted to `main`, turns on secret scanning with push protection, requires approval for workflows from forks, and sets the workflow token to read-only | R-006, R-039, R-040 | T-24; P-014 applied and the MIT licence (D-040) present | Sonnet |
| T-01 | Confirm on a real Cloudflare account: dynamic route on the free plan; a condition on a model node's fallback output; embeddings and image input through the gateway; a named model called directly with stored keys; whether a Run token can call Workers AI directly; logging off per gateway; the header naming the step that answered; how fast a quota refusal comes back; a lookup of a token's identifier; for each model of the map and the fallback, one call with a tool offered and one with a JSON-schema answer requested (owner, OQ-052 (c), 2026-12-04). Write the result into OPEN_QUESTIONS.md | R-015, R-017, R-021, R-024, R-039, R-043, R-046, R-055 (OQ-027) | Cloudflare account, dev keys; T-00 done, the two environments created, P-007 | Sonnet |
| T-02 | Confirm the count store Worker. Done on 2026-12-03 for the REST API (OQ-046): latency, the conditional add, token reach. First step, before anything else is built: measure one Worker call from a GitHub runner, as "Before the client is written" says (a minimal `counts-dev` Worker deployed by the `confirm` workflow with a secret made inside the job; a median below 0.15 seconds is "clearly faster"; otherwise the result goes to the owner and T-11 waits). Then: 20 `reserve`-style conditional batches at once against room for 10, exactly 10 granted; CPU time and rows written per batch; that "Workers Scripts Edit" with "D1 Edit" is enough to deploy a Worker, set its secret and run `wrangler d1 execute`; that a failed deploy leaves the previous version serving; from Cloudflare's documentation, that with observability off no request body is kept. Write the results into OPEN_QUESTIONS.md | R-020, R-022, R-023, R-048, R-053, R-056 | Cloudflare account; T-00 done, the two environments created, P-007; key change (a)1 | Sonnet |
| T-03 | Confirm Railway: what its API exposes (sleeping, volumes, watch paths, alert, hard limit, usage); "Wait for CI" with a skipped job and its two-hour give-up; and, for Railway and Vercel, which request header carries the visitor's address and whether a visitor can forge it | R-004, R-022, R-026, R-027, R-031, R-052 | Railway token; T-00 done, the two environments created, P-007 | Sonnet |
| T-04 | Confirm how each provider's usage figure and key identifier can be read | R-030, R-036, R-039 | all accounts; T-00 done, the two environments created, P-007 | Sonnet |
| T-05a | Schema of C-001, proposed for registration | R-001, R-003, R-028, R-050 (OQ-009) | none | Opus |
| T-05b | C-002 as a protocol-level contract, proposed for registration | R-007 to R-014, R-051 (OQ-009) | none | Opus |
| T-05c | C-009, proposed for registration. Written 2026-12-04 before T-01 finished: the rules that rest on unconfirmed gateway facts are marked, and five points were pending (OQ-048 to OQ-052); proposed as P-018. The owner answered OQ-048 to OQ-051 and OQ-052 (b) and (c) on 2026-12-04; OQ-052 (a) stays open | R-015 to R-025, R-048, R-053 to R-055 (OQ-009) | T-01 | Opus |
| T-06 | `platformctl validate` and `railway plan`: description, Railway rules, memory sum, blocked lists | R-001, R-003, R-027, R-028, R-035, R-044, R-045, R-050 | T-05a | Sonnet |
| T-07 | `platformctl keys check` and `keys/record.yaml` | R-006, R-039, R-041 | T-05a | Sonnet |
| T-08 | The key-scan job of the `gate` workflow and the weekly scan of every branch and tag | R-040 | T-17, P-007 | Sonnet |
| T-09 | Python `telemetry` with the fake receiver, including the client-address and credential filters | R-007 to R-009, R-011 to R-014, R-029, R-042, R-053 | T-05b | Sonnet |
| T-10 | Go telemetry helper, passing the same tests | R-007 to R-009, R-011 to R-014, R-029, R-042 | T-05b, T-09 | Sonnet |
| T-11 | Count store Worker: `platform/store/schema.sql`; the TypeScript Worker with the calls `reserve`, `settle`, `purge`, `limits`, `usage`, `figures`, `month`, `record`, `health`; its tests in the local runtime; the Python fake Worker and the shared examples; the `cloudflare-dev` and `cloudflare-prod` jobs of `gate` with their store steps (tables, deploy, secret, verification); the Node step of `scripts/test.sh` and Node in the `tests` job; the `COUNT_STORE_SECRET` steps in `docs/key-rotation.md` | R-018, R-019, R-022, R-023, R-025, R-030, R-048, R-053, R-056 | T-02 passed (or the owner decided); T-17 and T-08 merged, since they own `gate.yml` before it; key change (a)2 before the development deploy | Opus |
| T-12 | `models` core: labelling, `reserve` and tiers, `settle`, both refusals and faults, fail closed when the Worker cannot be reached, answer object, gateway key identifier check, Worker environment check, with the fake gateway and the fake Worker | R-015 to R-021, R-023, R-039, R-048, R-056 | T-01, T-05c, T-11 | Opus |
| T-13 | `models`: per-visitor limit (the address, cut for IPv6, sent to `reserve`; `NOT_A_VISITOR`; a call with neither is a fault), the address helper. The salt, the HMAC and the purge are the Worker's (T-11). S-8: the question object of C-009 (`models.question`, its identifier, calls refused outside its block, `LimitReached(per_question)`, pending give-backs sent before the question's next `reserve`) | R-022, R-053 | T-12; for the question object, S-8 approved and T-25 merged | Sonnet |
| T-14 | `models`: embeddings, images, named model | R-024, R-054, R-055 | T-13 | Sonnet |
| T-15 | LLM spans and the no-text rule | R-010, R-046, R-051 | T-09, T-14 | Sonnet |
| T-16 | Gateway route and limits generated from configuration; the route applied and the limits written through the Worker's `limits` call, as step 4 of the `cloudflare-*` jobs; the two gateways' settings read back and checked | R-017 to R-019, R-043, R-046, R-055 | T-01, T-11, T-12 | Sonnet |
| T-17 | Sample service, the `gate` workflow, and the Vercel deploy job, including that `vercel.json` turns off deploys from Git | R-002, R-004, R-005, R-006, R-026 | T-00, T-06, T-07, T-10, P-007 | Sonnet |
| T-18 | `platformctl railway verify`, its daily workflow, and the sleep test | R-026, R-027, R-031, R-052 | T-03, T-17 | Sonnet |
| T-19 | `platformctl collect`, `record` and `purge`, calling the production Worker (`usage`, `figures`, `month`, `record`, `purge`) with the production secret, and the scheduled workflow in the `production` environment | R-029, R-030, R-032 to R-038, R-049, R-053 | T-04, T-11 | Sonnet |
| T-20 | Weekly checks: live tests (including `health`, `reserve` and `settle` against the development Worker), blocked-model trace check, usage comparison with the Worker's `usage` totals, production marker check | R-036, R-044, R-045, R-046 | T-15, T-16, T-19 | Sonnet |
| T-21 | Data register and its test | R-047 | none | Haiku |
| T-22 | Runbook: what each failure means and what to do | all operational steps | T-17 to T-20 | Sonnet |
| T-23 | Review of the whole build against the spec, and the traceability table brought up to date | all | all | Opus |
| T-25 | Change the count store Worker, already built (T-11), to count questions (S-8, OQ-053). `schema.sql` gains the table `questions` and the column `question` in `reservations`, and its schema version rises to 2 with `SCHEMA_VERSION` in the Worker; since SQLite cannot add a column "if not exists", the column is added by a second reviewed SQL file that the deploy job applies only when the column is missing, and the deploy job's table check and `health` then expect version 2. `reserve` takes `question` and answers `refused: question`; `settle` gives back the question; `limits` accepts `visitor.calls_per_question` (starting value 6), and `visitor.limit` now counts questions; the day batch and `purge` delete earlier questions. The Python fake and the shared examples change with it, and new examples cover the sixth and seventh call of a question, a visitor at 10 questions whose open question still makes calls, a question given back when its only call fails, and an address sent with no question; a question across 00:00 UTC and 20 calls of one question at once (exactly 6 granted) are tested in the Worker's and the fake's own tests, since the examples do not move the clock. New work on something built: tested in the local runtime and the fake before the deploy job applies the new schema to `counts-dev` | R-022, R-053, R-056 | S-8 approved; T-11 merged | Opus |
| T-24 | The owner's setup checklist: accounts, both sets of keys, the key record, Railway settings, gateway settings, repository settings. Done first, because T-00 to T-04 need what it describes | R-006, R-026, R-031, R-039, R-041, R-052 | none | Sonnet |

No two tasks write the same files at the same time. T-06, T-07, T-18 and T-19 are separate sub-commands in separate files of `platformctl`.

Changed during the build (2026-12-03): the check of the blocked model
lists, first part of T-06, moves to T-16, which introduces the model
configuration file it reads. The readers of key names on Railway and
Vercel, first part of T-07, move to T-18, after T-03 has found out what
those APIs expose. The telemetry helpers do not use the OpenTelemetry
exporter for sending, because it retries internally and cannot be told not
to; they encode the data and make one attempt per signal themselves. T-12 to
T-15 all touch `models` and are done one after another by one worker at a
time, never in parallel. Each workflow file belongs to one task at a time: `gate.yml` (T-17, then
T-08 adds the key-scan job after T-17 is merged), the daily verification
(T-18), the scheduled jobs (T-19, extended by T-20 only after T-19 is
merged).

For S-8 (2026-12-04, approved by the owner, OQ-053): T-25
changes the Worker built in T-11 to count questions, and T-13 builds the
question object only after T-25 is merged. T-25 may start now that
S-8 is approved.

Changed for ADR-0006 (2026-12-04, approved by the owner): T-02 is redone for the
Worker and starts with the measurement; T-11 builds the Worker and adds
the `cloudflare-*` jobs to `gate.yml` after T-08 is merged, and T-16 adds
its step to those jobs only after T-11 is merged; T-13 loses the salt and
the purge to T-11; T-19 and T-20 call the Worker instead of D1. The
measurement in T-02 uses the `confirm` workflow, which T-02 owns.

## Spec changes this design needed

Root rule 4: when behaviour must change, the spec changes first. The owner
approved these in chat on 2026-12-03 (OQ-035) and they are made in
../SPEC.md.

| ID | Requirement | Change | Why |
| --- | --- | --- | --- |
| S-1 | R-015 | "the one gateway" becomes "the one gateway of its environment" | Production logging must be off at the gateway (ADR-0002); R-046's own note foresaw this |
| S-2 | R-056, fourth criterion | The count store holds "only counts, the hashes and salts of R-053, the limits in force, and the records of R-030 with the figures collected for them" | The salt must be shared between services to give one hash per visitor; limits must reach services without a redeploy (R-018) |
| S-3 | R-014, R-013 | State that telemetry not accepted within 1 second of the end of a request is dropped | Makes the two time limits consistent: one budget, no retries |
| S-4 | R-051 | A fourth outcome of a model call, "failed with a fault" (owner, OQ-038, raised by task T-05b) | R-010 already requires a trace for a failed call; faults must be told apart from refusals |
| S-5 | R-003 | On Vercel, an always-on setting, a volume or a database is refused as not applicable, and a memory budget is ignored (owner, OQ-037, raised by task T-05a) | A description should not carry settings that silently do nothing |
| S-6 | R-039 | A provider whose services exist only in production has production keys only and is named so in the key record (owner, OQ-039, raised by task T-07) | Railway and Vercel have no development keys, because development is never deployed |
| S-7 | R-014, third criterion | A send not accepted within 1 second is abandoned and never attempted again; logs and traces are lost; metrics are running totals, so a later send includes the missed counts (owner, OQ-040, raised by the first `confirm` run) | Grafana Cloud refuses a sum sent as increments (HTTP 400) and accepts a running total, so "not sent later" cannot hold for metrics |
| S-8 | R-022; glossary; R-023, note; R-056, first and fourth criteria | Approved by the owner on 2026-12-04 (OQ-053): the per-visitor limit counts questions, 10 a day across every demo, with at most 6 counted calls per question; a question is one request a visitor makes to one demo; a call not answered gives back its place in the question, and a question no model answered is given back; the store also holds the day's question identifiers (approved by the owner on 2026-12-04, OQ-053) | An agent takes about 4 to 5 model calls per question, so 10 calls gave a visitor about 2 questions a day |
| S-9 | R-019; R-055, second criterion; glossary ("Model map", "Limit reached"); R-023, first criterion and note | Approved by the owner on 2026-12-04 (OQ-060): the fallback is `recursive/flint-v1.1:free`, a free model that does not train on prompts; it answers requests without an image; a request with an image has no fallback, and when the image model has no allowance left or refuses, the request is refused and is never sent to a model that cannot read images. The owner chose the model in chat on 2026-12-04 ("Use flint"), knowing image requests then have no fallback | OpenRouter refuses `particle-ai/particle-1:free`, whose only endpoint trains on prompts (R-045); no model call may cost money (R-033; owner, OQ-058); no free model that passes both and reads images was found (OQ-058) |

ADR-0006 needs no change to the spec. Each requirement the count store
touches was checked against the rewrite of 2026-12-04:

- R-018: limits still come from configuration and take effect without a
  consumer change; now on the next call.
- R-019, R-023, R-048: shares are still reserved before the call and
  enforced in one atomic step; only the place the SQL runs moves.
- R-020: "no capacity" still covers an unreachable store; the Worker is
  the only way to the store, so the Worker being unreachable is the store
  being unreachable. The 5 seconds are kept.
- R-022: the client library still raises the refusal and calls no model;
  the count it acts on is decided in the Worker's batch, as it was decided
  in a conditional statement before. OQ-019 and OQ-034 placed the limit in
  the library rather than in the gateway; the gateway is still not
  involved.
- R-025: one store per environment, now also one Worker and one secret.
- R-030: the records stay in the count store.
- R-039: a development secret is refused by the production Worker.
- R-053: only the salted hash is kept, for at most a day; the address is
  sent to the Worker, which keeps nothing of it. If Cloudflare kept request
  bodies with observability off, this would not hold; that is checked in
  T-02 before anything is built on it.
- R-056: counts stay in D1 outside Railway; the store fails closed; its
  tables are still only those S-2 allows (`reservations` holds counts and
  the hashes of R-053; no migration bookkeeping table is added).

## Open questions

Full text in ../OPEN_QUESTIONS.md.

| Question | About | Blocks |
| --- | --- | --- |
| OQ-027 | The gateway facts. Settled by the `confirm` runs: the address and header, OpenRouter's stored key, token identifiers, logging per gateway. Still open: the dynamic route with a live request, embeddings and images; and the gateway token narrowed to "AI Gateway Run", now done at the go-live rotation (owner, 2026-12-04) | T-01, then T-05c and T-12 to T-16 |
| OQ-045 (resolved) | Workers AI through the gateway: the compat address with `workers-ai/<model>` and the token in `cf-aig-authorization` | none |
| OQ-046 (resolved) | The REST API was too slow and a D1 token reached both databases; the owner chose the Worker (ADR-0006) | none; T-02's Worker measurement blocks T-11 |
| OQ-032 (answered) | The owner decided to make the repository public, which gives branch protection, environments and secret scanning for free | T-00 must run first; the switch itself is the owner's |
| OQ-033 (answered) | Where a provider has no API, a checklist the owner ticks and figures the owner types in are acceptable, marked as done by hand | none |
| OQ-034 (answered) | The per-visitor limit stays in the client library, not in the gateway | none |
| OQ-035 (answered) | The three spec changes S-1 to S-3 are approved and made | none |
| OQ-002 | Whether the workloads fit the free tiers | Answered by measurements in T-17 to T-19 |
| OQ-009 | What each consuming project needs | T-05a to T-05c |
| P-007 | Platform may write in `.github/` | T-08, T-17 to T-20 |
| P-014 | D-021 amended and the licence added, before the repository goes public | T-00 |

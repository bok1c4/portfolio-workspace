# Design: platform

- Status: Approved 2026-12-03
- Spec: approved 2026-12-03
- Last updated: 2026-12-03

This design covers the minimal platform: requirements R-001 to R-056 of
../SPEC.md, goals G-1 to G-4. The owner approved it in chat on 2026-12-03,
together with ADR-0001 to ADR-0005. No code exists yet.

How to read it:

- **Decided** means a decision in ../../shared/DECISIONS.md or an answer the
  owner gave to an open question fixes it.
- **Chosen here** means this design picks it. The larger choices have an ADR
  in adr/, accepted with this design.
- **Unconfirmed** means it rests on a provider's documentation, read on
  2026-12-03, and has not been tried, because no provider account exists
  yet. Each unconfirmed point is checked in a task in "Task breakdown" (T-01 to
  T-04)
  that must pass before the tasks depending on it start. A point that fails
  comes back to the owner.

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
   force, and monthly records (owner, OQ-030).

Nothing in this slice needs a backend service written by platform, so D-001
(Go) applies to `platformctl` and to one tiny sample service used to test
the deploy path, not to anything that serves visitors.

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
    mod -->|"counts, limits"| d1
    mod -->|"C-009"| gw
    gw --> wai
    gw -->|fallback| orr
    tel -->|"C-002, at request end"| graf
    mod -->|"LLM trace"| tel
    ci -->|"monthly record"| d1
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
| Count store | Two D1 databases, `counts-dev` and `counts-prod` | Cloudflare | SQL schema in `platform/store/` |
| Key record | Names, providers, environments, dates; never values | `platform/keys/record.yaml` | YAML |
| Sample service | A tiny service that only exists to prove the deploy path and the sleep rule. Memory budget 32 MB, counted in the 512 MB of R-035 and in Railway's credit | `platform/examples/probe` | Go (D-001) |
| Contract schemas | C-001, C-002, C-009 | `platform/contracts/` | JSON Schema and Markdown |

Chosen here, with ADRs:

- ADR-0001: the count store is Cloudflare D1, reached over Cloudflare's REST
  API from the client library, with no service of our own in front.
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
  project. Its last job, `gate`, passes only if every job before it passed
  or was skipped for having nothing to do. `gate` is the one check that
  branch protection requires, so there is no ambiguity between projects
  and no check that waits forever.

  | Job | On a pull request | On push to `main` | Secrets |
  | --- | --- | --- | --- |
  | `secrets` (key scan) | yes | yes | none |
  | `checks` (`platformctl validate`) | yes | yes | none |
  | `tests` (the project's tests) | yes | yes | none |
  | `keys` (`platformctl keys check`) | no | yes | `production` environment |
  | `evals` (the project's eval set) | no | yes | `development` environment |
  | `deploy` (Vercel projects only) | no | yes, needs all of the above | `production` environment |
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
  change to one project redeploys only that project.
- **Keys in CI (R-006, R-039).** The repository has two GitHub
  environments, `development` and `production` (ADR-0005), both usable only
  by workflows running on `main`. Each holds its own set of secrets under
  the same names. No job that runs on a pull request is given any secret,
  so a pull request, from a fork or not, cannot reach a key or spend the
  model allowance. The `evals` job runs in `development` and cannot read a
  production secret.
- **Keys on the hosts (R-006).** Deployed services get their keys from the
  host's own variable store (Railway variables, Vercel environment
  variables), which the owner fills with production keys. `platformctl keys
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
  | Gateway token, count-store token | the service | the client library, once per process, outside the request path | asks Cloudflare which token it holds and compares with the expected identifier, which `platformctl railway plan` prints as a non-secret host variable; on a mismatch every call is refused |
  | Cloudflare edit token, host API tokens | the `production` environment | the `keys` job | the same lookup, compared with the record |
  | OpenRouter key | the gateway | the owner | checklist when the key is stored in the gateway (owner, OQ-033), unless T-04 finds a lookup |
  | Grafana write token | the service | the owner | checklist (owner, OQ-033), unless T-04 finds a lookup |

  Unconfirmed that Cloudflare offers such a lookup for both token kinds
  (T-01).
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
  `main`. The key record, the Cloudflare account identifier and the
  database identifiers are visible to everyone; none of them is a secret.

### A model call (R-015 to R-025, R-043 to R-048, R-053 to R-056)

```mermaid
sequenceDiagram
    participant App as Project code
    participant Lib as models (client library)
    participant D1 as Count store
    participant GW as AI Gateway (this environment)
    participant WAI as Workers AI
    participant ORR as OpenRouter
    participant Tel as telemetry

    App->>Lib: generate(messages, tools, visitor_address)
    Lib->>Lib: Label by fixed rules (simple, medium, hard)
    Lib->>D1: Reserve from this environment's shares (one statement)
    alt share spent at every provider
        Lib-->>App: LimitReached(daily)
    else a tier was reserved (primary or fallback)
        Lib->>D1: Add 1 to this visitor's count if below 10 (production)
        alt visitor already at 10
            Lib->>D1: Give the reservation back
            Lib-->>App: LimitReached(per visitor)
        else allowed
            Lib->>GW: Chat request, route as model, metadata {label, tier, fallback_allowed, image}
                        opt tier primary
                GW->>WAI: Model for the label
                WAI-->>GW: Answer, or quota error
            end
            opt tier fallback, or primary refused and fallback allowed
                GW->>ORR: Fallback model
                ORR-->>GW: Answer or quota error
            end
            GW-->>Lib: Answer with model name, or error
            Lib->>D1: Settle the reservation to what was really used
            Lib->>Tel: LLM span (label, provider, model, tokens, units, outcome)
            Lib-->>App: Answer with provider and model, NoCapacity, or a fault
        end
    end
```

How it works:

- **One gateway (R-015, R-043).** The library is configured with one
  address, its environment's gateway, and one token with Cloudflare's "AI
  Gateway Run" permission. The OpenRouter key is stored in the gateway
  ("provider keys") and never reaches a service. Unconfirmed: that the Run
  token cannot also call Workers AI directly (OQ-027c, T-01).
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
  The library sends the route's name where the model name goes and the
  label in the gateway's metadata header; the route's conditions read the
  metadata and pick the model node. The route is generated from
  `config/models.yaml` by `platformctl gateway render` and applied through
  Cloudflare's API by a workflow, so changing a model is a one-line
  configuration change with no change to any consumer. A request with a
  missing or unknown label is refused by the library before any call.
  Unconfirmed: that dynamic routes work on the free plan (OQ-027a, T-01).
- **Shares, fallback and the two refusals (R-019, R-020, R-023, R-025,
  R-048).** The count store holds, per environment and day, the units used on Workers AI and the
  requests used on OpenRouter. Before a call the library makes one round trip that reserves, with
  conditional SQL statements, the units it estimates the call will cost
  (estimated input tokens plus the requested maximum output, at the model's
  rate) against the Workers AI share (6,000 units for production, 4,000 for
  development), and one request against the OpenRouter share (30 and 20).
  If the Workers AI reservation succeeds the tier is `primary`, and
  `fallback_allowed` is true if the OpenRouter reservation succeeded too.
  If only the OpenRouter reservation succeeds the tier is `fallback`. If
  neither succeeds it returns `LimitReached(daily)` without calling
  anything. Reserving before the call
  is what stops several calls at once, for example parallel eval cases,
  from overshooting a share and eating the other environment's. After the
  call the reservations are settled to what was really used, and the
  OpenRouter request is given back if the fallback was not needed; if
  settling fails the reservations stand, so usage is over-counted, never
  lost. The tier and `fallback_allowed` travel in the metadata. Inside the
  route the primary model node's fallback output leads to the OpenRouter
  node only when the flag is set (unconfirmed that a route can put a
  condition there; T-01), so a provider that refuses for lack of quota
  leads to the fallback without overspending its share. A side effect:
  many calls at once each hold an OpenRouter request for a moment, so a
  burst of parallel eval cases can find `fallback_allowed` false while
  the share is not really spent.
- **The two refusals and faults (R-020).** `LimitReached` (with which
  limit) is raised only by the library's own checks. `NoCapacity` is raised
  only when the gateway's final error is a provider's quota or capacity
  refusal (HTTP 429 or the provider's quota error code, listed in
  configuration), or when the count store cannot be reached. Every other
  error, such as a bad request or a rejected token, is raised as a fault
  and is never reported as no capacity. The 5 seconds of R-020 are kept by one deadline measured from the moment
  the library is entered: the work before the gateway call (limits and
  salt, which are kept in memory after the first read, the reservation and
  the visitor count) has 2 seconds in all and counts as an unreachable
  store if it runs out; a provider's quota refusal is expected back within
  a second from each provider (unconfirmed; T-01). A provider that neither
  answers nor refuses is a fault after its timeout, not "no capacity". The
  reservation and the visitor count of a refused or failed call are given
  back after the result has been returned to the caller, so giving back
  never delays it; if that fails the counts stay, which over-counts.
- **Units (R-036, R-051).** The gateway does not report Workers AI units
  per request, so the library computes them: tokens in and out, taken from
  the response's usage figures, multiplied by the unit rates per model kept
  in `config/models.yaml` (copied from Cloudflare's price list). The weekly job sums the units in the LLM traces, as R-036 says, and
  compares that sum with the count store's total and with Cloudflare's own
  figure (unconfirmed how that figure is read; T-04).
- **Who answered (R-021).** The answer object carries `provider` and
  `model`, taken from the response body and from the gateway's header that
  says which step answered (unconfirmed for dynamic routes; T-01).
- **Per-visitor limit (R-022, R-053).** The calling service passes the
  visitor's network address to the library. The library computes
  HMAC-SHA256 of the address with the day's salt and uses the result as the
  key of a counter in the count store: one SQL statement adds 1 only if
  the count is below 10 and reports whether it did, so two services cannot
  both let the eleventh call through, and a refused call does not use up
  the limit. Embedding requests skip this step. The address itself is
  never written anywhere.
  - *Which address.* The caller passes it. C-009 names, per host, the one
    header set by the host itself that may be trusted (not a header a
    visitor can send), and the library offers a helper that reads it.
    Unconfirmed which header that is on Railway and on Vercel and that a
    visitor cannot forge it (T-03); if it can be forged, the per-visitor
    limit can be bypassed and only the daily cap protects the allowance. An
    IPv6 address is cut to its first 64 bits before hashing, since one
    visitor usually controls a whole such block.
  - *No address.* In production `generate()` must be given either an
    address or the explicit value `NOT_A_VISITOR` (for work no visitor
    caused); a call with neither is a fault, so a consumer cannot skip the
    limit by forgetting it. Development calls skip the limit.
  - *The salt.* A random value per UTC day in a table whose key is the
    day. The first caller inserts it "if absent" and then reads it back, so
    two first callers end up with the same salt. In the same step the
    library deletes every salt and visitor row of earlier days; the daily
    job, run at 00:05 UTC, does the same, in case no call arrives.
- **Store unreachable (R-056).** The library returns `NoCapacity` in both
  environments; nothing is ever answered uncounted.
- **Limits are configuration (R-018).** The route carries the model map.
  The numbers the library enforces (shares, the per-visitor limit, unit
  rates, quota error codes) are written from `config/models.yaml` into a
  `limits` table of each count store by the same workflow that applies the
  route, and the library reads them from there, keeping them for five
  minutes. A changed limit therefore takes effect without touching or
  redeploying any consumer.
- **Naming a model (R-054).** `generate(model=...)` is accepted only when
  the library is configured for development and the model is on the allowed
  list in `config/models.yaml`. The call then goes to the development gateway with the model named
  directly, not through the route, after the same reservation against the
  development share (unconfirmed that a named model can be called through
  the gateway with its stored keys; T-01). The
  production configuration refuses the argument. `platformctl validate`
  checks that every model on the list belongs to a provider in use and not
  to the blocked lists below.
- **Images (R-055).** The library sets `image: true` in the metadata when a
  message contains an image. The route sends such requests to the model the
  configuration marks as reading images (D-043's medium model first,
  `particle-ai/particle-1` as fallback), whatever the label. Unconfirmed:
  that image input passes through the gateway (OQ-027b, T-01).
- **Embeddings (R-024).** `embed()` always names `bge-m3` on Workers AI and
  goes through the same gateway. There is no fallback model. Its units
  are reserved against the environment's share like any call: with the
  share spent it gets `LimitReached(daily)`, and when the provider itself
  refuses it gets `NoCapacity`, never another embedding model. Unconfirmed: that embedding
  requests pass through the gateway (OQ-027b, T-01).
- **Gemini, AI Studio, training (R-044, R-045).** `config/models.yaml`
  holds two blocked lists: providers that train on prompts, and anything
  served by Google (Gemini, AI Studio). `platformctl validate` fails if the
  map, the fallback or the allowed list contains a blocked entry. On
  OpenRouter the account setting that forbids routing to providers that
  train on prompts is turned on by the owner and recorded in the checklist.
  A weekly check reads the week's production LLM traces and fails if any
  answering model is on a blocked list.
- **No production text (R-046).** The production gateway has log collection
  turned off in its settings (ADR-0002). The library never puts message or answer text into a span, an exception
  message or a log line. A consumer's own log lines are the consumer's:
  C-002 states that production code must not log prompt or answer text,
  and the marker check searches the consumer's telemetry too. It runs
  weekly and by hand after a production deploy; CI cannot see when Railway
  has finished deploying.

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
    participant D1 as Count store (production)

        Note over Cron: Daily at 00:05 UTC
    Cron->>Ctl: purge
    Ctl->>D1: Delete salts and visitor rows older than today
    Cron->>Ctl: railway verify (settings of every service on the account)
    Note over Cron: Weekly
    Cron->>Ctl: collect
    Ctl->>Graf: Highest memory per service, telemetry volume
    Ctl->>Prov: Usage so far this month
    Ctl->>D1: Store the week's figures
    Note over Cron: First day of each month
    Cron->>Ctl: record
    Ctl->>D1: Read the month's figures
    Ctl->>D1: Write the monthly record
    Ctl-->>Cron: Fail the job if a limit of R-032 to R-038 is broken
```

How it works:

- **Why weekly.** The telemetry store keeps 14 days (D-029), so a month's
  highest memory figure has to be collected before it disappears.
- **The record (R-030).** One row per provider and month: amount charged in
  USD, usage in the provider's own measure, and where the figure came from.
  A provider whose figure could not be read is written as "not measured".
  The record also holds each Railway service's memory budget and highest
  measured use, and names any service over budget (R-049). The figures
  collected each week are part of the same record.
- **Where figures come from.** Unconfirmed for every provider (T-04):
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
| R-017, R-018 | Dynamic route and `limits` table, both generated from `config/models.yaml` |
| R-019 | Reservation against each share; `fallback_allowed`; fallback output in the route |
| R-020 | `NoCapacity` only for quota refusals and an unreachable store; other errors are faults |
| R-021 | `provider` and `model` on the answer object |
| R-022 | Conditional per-visitor counter in the count store; address required in production |
| R-023, R-048 | Per-environment usage rows; `LimitReached(daily)` |
| R-024 | `embed()` fixed to `bge-m3`; no fallback |
| R-025 | One count store per environment |
| R-026 | `platformctl railway plan` and the owner; daily `railway verify`; weekly sleep test |
| R-027, R-028, R-050 | `platformctl validate`; `platformctl railway verify` |
| R-029 | Memory gauge recorded by `telemetry` |
| R-030 | `platformctl collect` and `record`; rows in the count store |
| R-031, R-052 | Owner's checklist; `platformctl railway verify` |
| R-032 to R-034, R-037, R-038 | Limit checks in `platformctl record` |
| R-035 | Sum of budgets in `platformctl validate` |
| R-036 | Units computed in `models`; weekly comparison with Cloudflare's figure |
| R-039 | Two GitHub environments; separate tokens, gateways and stores; each key's identifier checked as the table in "Deploy" says |
| R-040 | `secrets` job as a required check on `main`; GitHub push protection; weekly history scan |
| R-041 | `keys/record.yaml` and `platformctl keys check` |
| R-042 | Credential filter in `telemetry` |
| R-043 | OpenRouter key stored in the gateway; services hold only a Run token |
| R-044, R-045 | Blocked lists checked by `platformctl validate`; weekly trace check |
| R-046 | Production gateway logging off; no text in production spans |
| R-047 | `platform/testdata/REGISTER.md` and a test that every data file is listed |
| R-049 | Over-budget services named in the monthly record |
| R-053 | Daily salt, HMAC of the address, purge by the library and the daily job; client address kept out of telemetry |
| R-054 | `model=` accepted only in development, from the allowed list |
| R-055 | `image` metadata; image-capable model node in the route |
| R-056 | Counts in D1, outside Railway; refusal when it cannot be reached |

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
visitor's address may be taken.

Fakes of the gateway, the count store and the telemetry receiver are kept
beside the schemas, because ../../shared/CONTRACTS.md has consumers build
against a fake provider.

Consumed: none. The eval gate uses only an exit status (owner, OQ-023);
that an eval run refused for lack of share exits as failed is asked of
`evals` in P-013.

## Data

Synthetic demo data only. What platform stores, and where:

| Data | Where | Kept for |
| --- | --- | --- |
| Visitor counter: HMAC of address, day, count | Count store, production | Until the next day's purge |
| Day's salt | Count store, production | Until the next day's purge |
| Usage and reservations per environment, provider and day | Count store | Until the month's record is written |
| Limits in force | Count store | Replaced on each change |
| Monthly records, with the figures collected for them | Count store, production | Indefinitely |
| Telemetry without prompt or answer text | Grafana Cloud | 14 days (the plan's limit) |
| Prompt and answer text, development only, when switched on | Grafana Cloud, development gateway logs | 14 days |
| Key names and dates | `keys/record.yaml` in the repository | Indefinitely |

Count store tables, each with its key before the semicolon:
`visitor_counts(day, visitor_hmac; n)`, `salts(day; salt)`,
`usage(day, provider; reserved, used)`, `limits(name; value)`,
`record_figures(month, key; value, collected_on)`,
`monthly(month, provider; usd, usage, source)`,
`service_memory(month, service; budget_mb, peak_mb)`.

Test data: fixtures are written by hand or generated, and each is listed in
`platform/testdata/REGISTER.md` with how it was made (R-047).

## Test strategy

Every test names the requirement it proves, as
`test_r022_eleventh_call_is_refused`.

- **Unit.** Labelling rules, token estimate, tier choice, HMAC and salt
  handling, credential filter, description validation, key-record checks,
  memory sum, blocked lists, limit checks of the monthly record. No
  network.
- **Integration against fakes.** A fake gateway (scripted answers, quota
  errors, fallback), a fake count store (SQLite with the same schema, and a
  switch that makes it unreachable), a fake OTLP receiver that records what
  arrives and when. These prove fallback, both refusals, request-time-only
  sending, the 1 second limit and the absence of keys and text.
- **Contract.** The schema of C-001 against example descriptions, valid and
  invalid; the public surface of the helpers and of `models` against C-002 and
  C-009; the same telemetry tests run against the Python and the Go
  helper.
- **Live, with development keys.** Run on the weekly schedule and by hand,
  not on every change, to protect the development share: one call per
  label through the real gateway, one forced fallback, one embedding, one
  image request; a telemetry round trip read back from Grafana within 5
  minutes; the sample service deployed to Railway, gated by a deliberately
  failing check and then a passing one; the sleep test.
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
| Count store and its token | `counts-dev` | `counts-prod` |
| OpenRouter key (stored in the gateway) | development key | production key |
| Grafana write token | development | production |
| Grafana read token for the weekly job | none | one |
| Railway, Vercel | not deployed (owner, OQ-016) | services |

Both environments share one Cloudflare account, so they share its daily
allowance; the shares of R-023 and R-048 are what keeps them apart.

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
updates the record.

What platform's workflows do: apply the gateway route and the limits from
configuration; create the count store's tables; run the gates; run the
daily, weekly and monthly jobs. Applying the route and creating tables need
a Cloudflare token with edit rights. There is one per environment, each
held in its GitHub environment and so usable only on `main`, and each is
listed in the key record like any other key. The Railway and Vercel API
tokens used by the `keys` job, the daily verification and the Vercel
deploy live in the `production` environment.

When something fails: a failed scheduled job emails the owner through
GitHub. The runbook says what each failure means and what to do.

## Risks

| Risk | Effect | What this design does |
| --- | --- | --- |
| A gateway fact of OQ-027 proves false (routes on the free plan, embeddings, images, token scope) | Parts of the model flow must change; D-025 names Portkey on Cloudflare Workers as the fallback | T-01 checks all four before any model code is written |
| D1 over the REST API is too slow or rate-limited for the request path | Every model call waits on three or four calls to it | T-02 measures it; ADR-0001 names a Worker in front of D1 as the fallback, which would be one more thing to write and run, and would come back to the owner |
| A D1 token cannot be limited to one database | A development token could read production's salts and hashes | T-02 checks it; if so, the Worker fallback of ADR-0001 applies |
| The repository becomes public (owner, OQ-032) | Everything in it and its whole history is visible to anyone, including briefs, decisions, commit author details and, later, key identifiers and account identifiers in the key record | Task T-00 scans every branch and tag for keys and personal details and reports to the owner before the switch; the owner makes the switch |
| Until the switch, `main` is not protected | A direct merge can bypass the checks; only the deploy is blocked | No production deploy before the switch; T-08 and T-17 depend on T-00 |
| Railway settings cannot be read through its API | R-026, R-027, R-031, R-052 can be verified only by the owner's eye | T-03; where there is no API the owner ticks a checklist kept in the repository, marked as done by hand (owner, OQ-033) |
| Providers' usage figures cannot be read by a program | The monthly record depends on figures typed in by the owner | T-04; accepted by the owner (OQ-033) and marked "entered by hand" in the record |
| The estimate reserved before a call is lower than what the call really uses | A share is exceeded by the difference | The estimate includes the full requested output; settled after each call |
| Railway settings are typed in by hand | A service could run without sleeping until the next daily verification | Accepted for at most a day; the 10 USD hard limit is the backstop |
| No telemetry helper for TypeScript in this slice | A Vercel consumer must follow C-002 with the plain SDK, and how to flush before a function is frozen is unconfirmed | A later task, started when the first Vercel consumer needs it |
| Units computed by us drift from Cloudflare's count | Fallback starts too early or too late | Weekly comparison (R-036); rates live in configuration |
| The salt sits beside the hashes for a day | Someone who reads the production store that day could recover addresses by trying them all | Accepted for one day; both are deleted daily; the store's token is production-only |
| A development token can technically call the production gateway, since Cloudflare's Run permission covers every gateway in the account | R-039's "refused" rests on our configuration, not on the provider | The library checks the key's identifier against the record before its first call and refuses on a mismatch; stated plainly here |
| Railway's "Wait for CI" waits for every check on the commit | An unrelated project's failing check blocks another project's deploy | Jobs run only for the projects a change touches; a change touching two projects gates both, which is intended |
| Eval runs on every merge use the development share (4,000 units) | Late merges on a busy day are not deployed until 00:00 UTC | Evals run once per change, on `main` only; the size of eval sets is for `evals` and each project to set |
| Evals run after the merge, not before | A change can be merged and then fail its evals | The deploy is skipped and the previous version keeps serving; `main` holds an undeployed commit until it is fixed |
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
| T-01 | Confirm on a real Cloudflare account: dynamic route on the free plan; a condition on a model node's fallback output; embeddings and image input through the gateway; a named model called directly with stored keys; whether a Run token can call Workers AI directly; logging off per gateway; the header naming the step that answered; how fast a quota refusal comes back; a lookup of a token's identifier. Write the result into OPEN_QUESTIONS.md | R-015, R-017, R-021, R-024, R-039, R-043, R-046, R-055 (OQ-027) | Cloudflare account, dev keys; T-00 done, the two environments created, P-007 | Sonnet |
| T-02 | Confirm D1 over the REST API: conditional add in one statement, latency, rate limits, and whether a token can be limited to one database | R-022, R-056 | Cloudflare account; T-00 done, the two environments created, P-007 | Sonnet |
| T-03 | Confirm Railway: what its API exposes (sleeping, volumes, watch paths, alert, hard limit, usage); "Wait for CI" with a skipped job and its two-hour give-up; and, for Railway and Vercel, which request header carries the visitor's address and whether a visitor can forge it | R-004, R-022, R-026, R-027, R-031, R-052 | Railway token; T-00 done, the two environments created, P-007 | Sonnet |
| T-04 | Confirm how each provider's usage figure and key identifier can be read | R-030, R-036, R-039 | all accounts; T-00 done, the two environments created, P-007 | Sonnet |
| T-05a | Schema of C-001, proposed for registration | R-001, R-003, R-028, R-050 (OQ-009) | none | Opus |
| T-05b | C-002 as a protocol-level contract, proposed for registration | R-007 to R-014, R-051 (OQ-009) | none | Opus |
| T-05c | C-009, proposed for registration | R-015 to R-025, R-048, R-053 to R-055 (OQ-009) | T-01 | Opus |
| T-06 | `platformctl validate` and `railway plan`: description, Railway rules, memory sum, blocked lists | R-001, R-003, R-027, R-028, R-035, R-044, R-045, R-050 | T-05a | Sonnet |
| T-07 | `platformctl keys check` and `keys/record.yaml` | R-006, R-039, R-041 | T-05a | Sonnet |
| T-08 | The key-scan job of the `gate` workflow and the weekly scan of every branch and tag | R-040 | T-17, P-007 | Sonnet |
| T-09 | Python `telemetry` with the fake receiver, including the client-address and credential filters | R-007 to R-009, R-011 to R-014, R-029, R-042, R-053 | T-05b | Sonnet |
| T-10 | Go telemetry helper, passing the same tests | R-007 to R-009, R-011 to R-014, R-029, R-042 | T-05b, T-09 | Sonnet |
| T-11 | Count store schema and its client, with the SQLite fake: reservations, limits table | R-018, R-025, R-056 | T-02 | Sonnet |
| T-12 | `models` core: labelling, reservation and tiers, both refusals and faults, answer object, key identifier check, with the fake gateway | R-015 to R-021, R-023, R-039, R-048 | T-01, T-05c, T-11 | Opus |
| T-13 | `models`: per-visitor limit, salt, purge, address helper | R-022, R-053 | T-12 | Sonnet |
| T-14 | `models`: embeddings, images, named model | R-024, R-054, R-055 | T-13 | Sonnet |
| T-15 | LLM spans and the no-text rule | R-010, R-046, R-051 | T-09, T-14 | Sonnet |
| T-16 | Gateway route and limits generated from configuration and applied; the two gateways' settings read back and checked | R-017 to R-019, R-043, R-046, R-055 | T-01, T-12 | Sonnet |
| T-17 | Sample service, the `gate` workflow, and the Vercel deploy job, including that `vercel.json` turns off deploys from Git | R-002, R-004, R-005, R-006, R-026 | T-00, T-06, T-07, T-10, P-007 | Sonnet |
| T-18 | `platformctl railway verify`, its daily workflow, and the sleep test | R-026, R-027, R-031, R-052 | T-03, T-17 | Sonnet |
| T-19 | `platformctl collect`, `record`, `purge` and the scheduled workflow | R-029, R-030, R-032 to R-038, R-049, R-053 | T-04, T-11 | Sonnet |
| T-20 | Weekly checks: live tests, blocked-model trace check, usage comparison, production marker check | R-036, R-044, R-045, R-046 | T-15, T-16, T-19 | Sonnet |
| T-21 | Data register and its test | R-047 | none | Haiku |
| T-22 | Runbook: what each failure means and what to do | all operational steps | T-17 to T-20 | Sonnet |
| T-23 | Review of the whole build against the spec, and the traceability table brought up to date | all | all | Opus |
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

## Open questions

Full text in ../OPEN_QUESTIONS.md.

| Question | About | Blocks |
| --- | --- | --- |
| OQ-027 | The gateway facts, now four: routes on the free plan, embeddings and images, token scope, logging per gateway | T-01, then T-05c and T-12 to T-16 |
| OQ-032 (answered) | The owner decided to make the repository public, which gives branch protection, environments and secret scanning for free | T-00 must run first; the switch itself is the owner's |
| OQ-033 (answered) | Where a provider has no API, a checklist the owner ticks and figures the owner types in are acceptable, marked as done by hand | none |
| OQ-034 (answered) | The per-visitor limit stays in the client library, not in the gateway | none |
| OQ-035 (answered) | The three spec changes S-1 to S-3 are approved and made | none |
| OQ-002 | Whether the workloads fit the free tiers | Answered by measurements in T-17 to T-19 |
| OQ-009 | What each consuming project needs | T-05a to T-05c |
| P-007 | Platform may write in `.github/` | T-08, T-17 to T-20 |
| P-014 | D-021 amended and the licence added, before the repository goes public | T-00 |

# C-002: Telemetry in

How a service sends metrics, logs and traces to the store.

- Contract: C-002, "Telemetry in: how a service sends metrics, logs and
  traces" (../../shared/CONTRACTS.md)
- Version: 1.0
- Status in the register: **Active** since 2026-12-05 (D-069 in
  ../../shared/DECISIONS.md). A change to it is agreed by platform and
  every consumer whose approved spec refers to it.
  Version 1.0 since 2026-12-07: "Versioning" says `1.0` once Active, and
  the version line had kept `0.2 (draft)` by mistake. Version 1.0 is
  version 0.2 with no rule changed; set at the owner's word in chat
  ("Yes, add and merge").
- Written: 2026-12-03, task T-05b of ../docs/design.md
- Amended: 2026-12-04, version 0.2 (a minor version, see "Versioning"):
  C002-13 gains the value `limit_reached.per_question` of
  `portfolio.llm.refusal`, for a call refused because its question
  already holds 6 counted calls (spec amendment S-8, OQ-053; contract
  C-009, `LimitReached(limit="per_question")`). Task T-25.
- OpenTelemetry names checked against the official documentation on
  2026-12-03; see "Sources".

## Purpose

Every project sends its telemetry through one pipeline to one store
(D-011, D-012, D-029). This contract says, at the level of the protocol,
what a service must send, where, when, and what it must never send. A
service in any language meets it with a standard OpenTelemetry SDK
configured as below. Platform's helpers in Python and Go (see
"Conformance") implement these rules so a consumer does not have to.

Each rule has an id (`C002-N`) so that tests can cite it, and names the
requirements of ../SPEC.md it serves.

## Provider and consumers

| Role | Project |
| --- | --- |
| Provider | platform |
| Consumers (register) | site, ask-boris, odoo-copilot, doc-intake, incident-agent |
| Consumer to be added | evals: the owner decided that eval runs send telemetry (OQ-023). Proposed as P-005 in ../OPEN_QUESTIONS.md; not yet in the register |

Platform's own sample service (`platform/examples/probe`) also follows
this contract.

## Words used here

- **Service.** One deployable unit of a project, sending telemetry.
- **Signal.** One of traces, metrics, logs. An LLM trace is a span inside
  a trace.
- **Store.** Grafana Cloud (D-029). Its OTLP address and write token come
  from the owner's setup; this contract does not fix them.
- **Request.** One unit of work a service handles: an incoming HTTP
  request, or one job or eval case where there is no HTTP request.
- **Flush.** The one export of all three signals at the end of a request
  (C002-9).
- **MUST, MUST NOT, SHOULD, MAY** as in RFC 2119.

## Rules

### Transport

**C002-1. One address, OTLP over HTTP.** (R-007, R-008, R-009, R-011)
A service sends all three signals with OTLP over HTTP, using the
`http/protobuf` encoding, to exactly one base address. It MUST NOT
configure a second destination of any kind (a console exporter in
production, another collector, a per-signal address that differs).

**C002-2. Configuration by standard variables.** (R-011, R-012)
The service reads its telemetry configuration from these environment
variables:

| Variable | Standard | Value |
| --- | --- | --- |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | OpenTelemetry | The store's OTLP base address, from the owner's setup. The SDK appends `v1/traces`, `v1/metrics` and `v1/logs` |
| `OTEL_EXPORTER_OTLP_HEADERS` | OpenTelemetry | `Authorization=<value>`, where the value is the store's write token in the form the owner's setup gives it |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | OpenTelemetry | `http/protobuf` (also the SDK default) |
| `PLATFORM_ENVIRONMENT` | This contract | `development` or `production` (C002-5) |

The per-signal variants (`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`,
`..._METRICS_ENDPOINT`, `..._LOGS_ENDPOINT` and the matching `..._HEADERS`
and `..._PROTOCOL`) MUST NOT be set, so that one address and one token
serve all three signals. `OTEL_TRACES_EXPORTER`, `OTEL_METRICS_EXPORTER`
and `OTEL_LOGS_EXPORTER`, if set, MUST be `otlp` (their default).

Where a host cannot set environment variables, the same values MAY be
passed in code, but they MUST come from the host's secret settings, never
from the repository (R-040).

**C002-3. The token is a write-only secret.** (R-042)
The token in `OTEL_EXPORTER_OTLP_HEADERS` MUST be one that can only write
to the store. It is a key in the sense of the spec: its value MUST NOT
appear in any signal (C002-14), in a log line, or in an error message,
and the variable MUST NOT be printed at start-up.

### Source of every signal

**C002-4. Three resource attributes on every signal.** (R-012)
Every span, metric point and log record carries these resource
attributes, set once at start-up:

| Meaning | Attribute | Type | Example |
| --- | --- | --- | --- |
| Project | `service.namespace` | string | `ask-boris` |
| Service | `service.name` | string | `api` |
| Environment | `deployment.environment.name` | string | `production` |

`service.namespace` is the project's folder name in the workspace
(`platform`, `evals`, `site`, `ask-boris`, `odoo-copilot`, `doc-intake`,
`incident-agent`). `service.name` is the service's name, the same as the
`service` field of its project description once C-001 is Active. A
service set up without platform's helper MAY set the first two through
`OTEL_SERVICE_NAME` and `OTEL_RESOURCE_ATTRIBUTES`; the environment
always comes from `PLATFORM_ENVIRONMENT` (C002-5).

**C002-5. Missing source.** (R-012)
- A service MUST refuse to start when the project or the service is
  missing or empty. The SDK's fallback `service.name`, which begins with
  `unknown_service`, counts as missing.
- `deployment.environment.name` is the value of `PLATFORM_ENVIRONMENT`.
  When that variable is missing, empty, or not one of `development` and
  `production`, the attribute is `unattributed`. It is never left out and
  never set to another value, and in particular never to another
  project's name. A `deployment.environment.name` given in
  `OTEL_RESOURCE_ATTRIBUTES` MUST NOT override it.
- Eval runs, CI and the owner's machine are `development` (spec,
  glossary: Environment).

### Traces

**C002-6. One trace across services.** (R-009)
A service propagates trace context with the W3C Trace Context headers
`traceparent` and `tracestate`: it extracts them from every incoming
request and injects them into every outgoing request to another of our
services. `OTEL_PROPAGATORS`, if set, MUST include `tracecontext` (its
default, `tracecontext,baggage`, conforms). A request through two
services is then one trace.

**C002-7. Every request is traced.** (R-009, R-010)
Each request produces one server span (or one root span for a job or
eval case) and is not sampled away. `OTEL_TRACES_SAMPLER`, if set, MUST
be `always_on` or `parentbased_always_on` (the default).

**C002-8. Logs carry their trace.** (R-008)
Log lines written while a request is handled are sent as OTLP log
records with the trace id and span id of that request.

### Timing

**C002-9. Sent only at the end of a request.** (R-013)
Nothing is exported on a timer. The SDK defaults that export on a timer
MUST be turned off:

| SDK default | Standard setting and default | Replaced by |
| --- | --- | --- |
| Periodic exporting metric reader | `OTEL_METRIC_EXPORT_INTERVAL`, 60000 ms | A reader that collects only when the flush asks |
| Batch span processor | `OTEL_BSP_SCHEDULE_DELAY`, 5000 ms | A processor that holds ended spans until the flush |
| Batch log record processor | `OTEL_BLRP_SCHEDULE_DELAY`, 1000 ms | A processor that holds log records until the flush |

Raising these intervals does not conform; the timers must not run.
At the end of each request the service flushes all three signals once.
The flush starts when the response has been sent, or just before it
where the host freezes the process once it has answered (Vercel). A
flush sends whatever is held at that moment, which may include telemetry
of other requests running at the same time.

Telemetry produced outside any request (for example at start-up) is
held and sent with the next flush, or dropped. It is never sent on its
own. At shutdown nothing is held, so nothing is sent.

**C002-10. One budget of 1 second, no retries.** (R-013, R-014)
- The three exports of a flush run at the same time.
- Retries are off. The OTLP exporter specification requires retries with
  back-off on transient errors and defines no environment variable to
  turn them off, so they MUST be turned off in code (or the exporter
  replaced by one that makes a single attempt).
- All three exports share one budget of 1 second, measured from the
  moment the service starts sending. Each exporter's timeout MUST end no
  later than that budget (`OTEL_EXPORTER_OTLP_TIMEOUT`, default 10 s,
  does not conform).
- What the store has not accepted when the budget ends is abandoned. The
  held logs and spans are cleared when the flush starts, so they are never
  sent by a later flush.
- Metrics are the exception in what a later flush carries (spec change
  S-7, 2026-12-04). Sums and histograms MUST be sent with cumulative
  temporality, as running totals since the process started, because the
  store refuses delta temporality. An abandoned metric export is not
  retried, but the next flush's totals include its counts. Each process
  MUST send a `service.instance.id` resource attribute, so the totals of
  two processes of one service are separate series.

**C002-11. A failed export never fails the request.** (R-014)
An export that fails, times out or is refused is swallowed. It MUST NOT
raise into the request, change its answer or its status, or add more
than the 1 second budget to it. A service MAY count failed exports in
memory and report the count in a later flush.

### LLM spans

**C002-12. One span per model call.** (R-010, R-051)
Every model call made through the client library (C-009) produces one
span, whether the call was answered, fell back, was refused or failed.
The span is a child of the current request's span, so it sits in that
request's trace. It covers the call from the moment the library is
entered until it returns or raises; its duration is the span's end time
minus its start time, and is not repeated as an attribute.

- Span kind: `CLIENT`.
- Span name: `{gen_ai.operation.name} {gen_ai.request.model}`, as the
  generative-AI conventions recommend, for example `chat
  portfolio-route`.

**C002-13. Attributes of an LLM span.** (R-051)
OpenTelemetry's generative-AI names are used where they exist; the rest
carry the prefix `portfolio.`.

| What R-051 asks | Attribute | Type | Example | Notes |
| --- | --- | --- | --- | --- |
| Kind of call | `gen_ai.operation.name` | string | `chat`, `embeddings` | Standard well-known values |
| Label | `portfolio.llm.label` | string | `simple`, `medium`, `hard`, `none` | `none` for an embedding request and for a call that names a model (R-054) |
| Provider that answered | `gen_ai.provider.name` | string | `cloudflare.workers_ai`, `openrouter` | Values are ours: the conventions have no well-known value for either. `none` when no provider answered |
| Model asked for | `gen_ai.request.model` | string | `portfolio-route`, `bge-m3` | The route's name, or the model named |
| Model that answered | `gen_ai.response.model` | string | `granite-4.0-h-micro` | As the provider reports it; absent when no provider answered |
| Tokens in | `gen_ai.usage.input_tokens` | int | `812` | `0` when no provider answered |
| Tokens out | `gen_ai.usage.output_tokens` | int | `164` | `0` for embeddings and when no provider answered |
| Usage against the allowance | `portfolio.llm.allowance.amount` | double | `9.7`, `1` | Units for Workers AI (computed by the library), requests for OpenRouter; `0` when nothing was used |
| What that usage is counted in | `portfolio.llm.allowance.measure` | string | `workers_ai.unit`, `openrouter.request` | |
| Outcome | `portfolio.llm.outcome` | string | `succeeded`, `fell_back`, `refused`, `failed` | `fell_back`: answered by the fallback model. `failed`: a fault (R-020) |
| Which refusal | `portfolio.llm.refusal` | string | `limit_reached.daily`, `limit_reached.per_visitor`, `limit_reached.per_question`, `no_capacity` | Present only when the outcome is `refused`. `limit_reached.per_question`: the call would have been the seventh of its question (R-022, S-8; added in version 0.2) |
| Error | `error.type` | string | `LimitReached`, `NoCapacity`, `429` | Present when the outcome is `refused` or `failed`; the span status is then Error |

The generative-AI conventions are marked **Development** (not stable) and
have moved since 2025: `gen_ai.system` is deprecated in favour of
`gen_ai.provider.name`, and the conventions now live in their own
repository. The names above are the current ones as of 2026-12-03. A
later rename upstream is handled under "Versioning".

### What is never sent

**C002-14. No keys.** (R-042)
No signal carries the value of a key: not the store's token, not a
gateway or count-store token, not any provider key. This covers
attribute values, log bodies and fields, span events, exception messages
and stack traces, and resource attributes. A service MUST NOT record
request headers that carry credentials (such as `Authorization` or
`Cookie`) as `http.request.header.<key>` attributes.

**C002-15. No client network address.** (R-053)
No signal carries a visitor's network address, nor its hash. A service
MUST turn off, or drop before export, these attributes that HTTP server
instrumentation sets on its own:

| Attribute | Status upstream | Why it is dropped |
| --- | --- | --- |
| `client.address` | Stable | Taken from `Forwarded` or `X-Forwarded-For`, else the peer |
| `client.port` | Stable (opt-in) | Part of the client's address |
| `network.peer.address` | Stable | The immediate peer, which may be the visitor |
| `network.peer.port` | Stable | Part of the peer's address |
| `http.request.header.forwarded` | Stable (opt-in) | Carries the client address |
| `http.request.header.x-forwarded-for` | Stable (opt-in) | Carries the client address |
| `http.request.header.x-real-ip` | Stable (opt-in) | Carries the client address |
| `http.client_ip` | Deprecated, replaced by `client.address` | Older instrumentations still set it |
| `net.peer.ip`, `net.sock.peer.addr`, `net.sock.peer.port`, `net.peer.port`, `net.peer.name` | Deprecated | Older names for the same addresses |

The header a host itself sets with the visitor's address (to be named in
C-009, task T-03) is dropped in the same way under its own
`http.request.header.<key>` name. The same applies to log lines: a
service MUST NOT log the visitor's address.

**C002-16. No prompt or answer text in production.** (R-046)
When `deployment.environment.name` is `production`, no signal carries the
text of a prompt, a system instruction, a tool definition, an answer or
an embedded input. In particular:
- `gen_ai.input.messages`, `gen_ai.output.messages`,
  `gen_ai.system_instructions` and `gen_ai.tool.definitions` (opt-in in
  the conventions) MUST NOT be set;
- the consumer's own log lines MUST NOT contain that text;
- `exception.message` and `exception.stacktrace` MUST NOT contain it, so
  an exception whose message quotes the input is recorded with its type
  only.

In `development` this text MAY be sent, since development uses only
synthetic data (R-047). A value of `unattributed` is treated as
`production` for this rule.

### Memory

**C002-17. Highest memory use.** (R-029)
At each flush the service records one metric point:

| Name | Instrument | Unit | Value |
| --- | --- | --- | --- |
| `portfolio.process.memory.peak` | Gauge | `By` | The process's highest physical (resident) memory use since it started, in bytes |

The semantic conventions define `process.memory.usage` (current physical
memory, an UpDownCounter) but no peak metric, hence the custom name. The
figure is read from the operating system or runtime, not estimated.

## Conformance

A consumer proves it meets this contract by running platform's fake OTLP
receiver and pointing `OTEL_EXPORTER_OTLP_ENDPOINT` at it. The receiver
is written with the Python helper (T-09) and kept beside this file. It
accepts OTLP over HTTP on `/v1/traces`, `/v1/metrics` and `/v1/logs`,
records what arrives and when, and can be told to be unreachable, to
answer slowly, or to refuse.

| Check | Rules |
| --- | --- |
| All three signals arrive at the one address, nothing elsewhere | C002-1, C002-2 |
| Every item has project, service and environment; start-up without project or service fails; missing environment arrives as `unattributed` | C002-4, C002-5 |
| A request through two services arrives as one trace; log records carry its ids | C002-6, C002-7, C002-8 |
| Nothing arrives except within 1 second after a request ends; nothing arrives during 30 seconds of idleness | C002-9, C002-10 |
| With the receiver unreachable or slow, the request gets its normal answer at most 1 second later, and nothing dropped arrives later | C002-10, C002-11 |
| A model call produces one span with the attributes of C002-13, for each outcome | C002-12, C002-13 |
| Configured key values, a marker address and its forwarding headers, and (with `production`) a marker prompt are found nowhere in what arrived | C002-3, C002-14, C002-15, C002-16 |
| A memory point with the name and unit of C002-17 arrives with each flush | C002-17 |

Arrival in the real store within 5 minutes (R-007 to R-009) is platform's
live test, not a consumer's.

### Helpers from platform

Platform will provide helpers that implement every rule above, in Python
(task T-09, `portfolio_platform.telemetry`) and in Go (task T-10,
`platform/lib/go/telemetry`); a TypeScript helper follows when the first
Vercel consumer needs it. Their planned surface, as the design names it:

- `setup`: called once at start-up with the project and the service;
  configures the SDK as this contract says, makes no network call, and
  refuses to start without the project or the service.
- A request wrapper: starts the request's span and flushes all three
  signals at its end.
- A logger: writes log records that follow C002-8, C002-14 to C002-16.
- A meter: records metrics, including C002-17.

Their exact signatures are fixed when T-09 and T-10 are done and are
added to this file then. A consumer using a helper meets the contract
except for what its own code sends (its log lines, its exceptions, its
own attributes), which C002-14 to C002-16 still bind.

## Versioning

- The version is `major.minor`, at the top of this file. It stays `0.x`
  while the contract is Proposed and becomes `1.0` when it is registered
  as Active.
- A change that a conforming service would fail after (a renamed or
  removed attribute, a new required attribute, a shorter budget, a new
  forbidden item) raises the major number. It is proposed in
  ../OPEN_QUESTIONS.md, registered by the coordinating session, and each
  consumer's spec is updated before it takes effect.
- A change that every conforming service still meets (a new optional
  attribute, a clarification) raises the minor number.
- If OpenTelemetry renames a generative-AI attribute used here, the new
  name is added alongside the old one in a minor version, and the old
  one is removed in the next major version.

## Sources

Read on 2026-12-03.

- SDK environment variables:
  https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/
- OTLP exporter configuration and retry:
  https://opentelemetry.io/docs/specs/otel/protocol/exporter/
- Propagators (W3C Trace Context headers):
  https://opentelemetry.io/docs/specs/otel/context/api-propagators/
- Service attributes:
  https://opentelemetry.io/docs/specs/semconv/registry/attributes/service/
- Deployment attributes:
  https://opentelemetry.io/docs/specs/semconv/registry/attributes/deployment/
- HTTP spans:
  https://opentelemetry.io/docs/specs/semconv/http/http-spans/
- Client, network, HTTP and exception attributes:
  https://opentelemetry.io/docs/specs/semconv/registry/attributes/client/,
  .../registry/attributes/network/, .../registry/attributes/http/,
  .../registry/attributes/exception/
- Process metrics:
  https://opentelemetry.io/docs/specs/semconv/system/process-metrics/
- Generative-AI attributes (moved, deprecated entries kept):
  https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/
- Generative-AI spans, now in their own repository:
  https://github.com/open-telemetry/semantic-conventions-genai
  (docs/gen-ai/client-inference.md, docs/gen-ai/client-embeddings.md)

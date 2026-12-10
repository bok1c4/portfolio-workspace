# C-009: Model access

How a project's service asks platform's client library for a model call,
and what it gets back.

- Contract: C-009, "Model access: how a service calls a model through the
  gateway, including the request's label and the limits that apply"
  (../../shared/CONTRACTS.md)
- Version: 1.2
- Status in the register: **Active** since 2026-12-05 (D-069 in
  ../../shared/DECISIONS.md: the file exists at the registered location
  and the approved specs of platform, `evals` and `ask-boris` refer to
  it). A change to it is agreed by platform and every consumer whose
  approved spec refers to it, and versioned by "Versioning" below.
  Version 1.0 since 2026-12-07: "Versioning" says `1.0` once Active, and
  the version line had kept `0.x (draft)` by mistake. Version 1.0 is
  version 0.6 with no rule changed, as agreed by `evals` and `ask-boris`
  and decided by the owner on 2026-12-07 (below); asked for by the
  coordinating session at the owner's word ("Yes, do all three").
- Written: 2026-12-04, task T-05c of ../docs/design.md.
- Amended: 2026-12-04, version 0.2. The owner's answers to OQ-048 to
  OQ-051 and to OQ-052 (b) and (c) are applied, and the rules they settle
  are no longer pending. Version 0.2 also includes the per-visitor limit
  counted in questions, 10 a day, with at most 6 counted calls per
  question, approved by the owner on 2026-12-04 (spec amendment S-8,
  OQ-053). The rules this touches are C009-5, C009-9, C009-14, C009-15,
  C009-18 to C009-23, C009-25, and the new rules C009-31 and C009-32.
- Amended: 2026-12-04, version 0.3. Spec amendment S-9, approved by the
  owner on 2026-12-04 (OQ-060; OQ-058): the fallback is
  `recursive/flint-v1.1:free`, which does not read images, so a request
  with an image has no fallback. The rules this touches are C009-6,
  C009-11 (`fell_back`), C009-13 and C009-14, and two checks of
  "Conformance". Under "Versioning" this is a change a consumer could
  fail after (an image request that the fallback used to answer is now
  refused); the contract is still Proposed and stays `0.x`, so it is the
  minor number that rises, as it did for S-8 in version 0.2.
- Amended: 2026-12-04, version 0.4. Task T-03 saw the visitor's address
  header on Railway, `X-Real-Ip` (../OPEN_QUESTIONS.md, OQ-063), and
  C009-22 names it. Nothing a consumer built is broken by it: the helper
  returned `None` for `railway` before.
- Amended: 2026-12-06, version 0.5. C009-2 lets a consumer read
  `PLATFORM_ENVIRONMENT`, a setting and not a key, to refuse work in the
  wrong environment, and still none of the other four variables. Asked
  for by `evals` (its P-011 (b), R-026) and approved by the owner in chat
  on 2026-12-06 ("Yes, allow reading it"; ../OPEN_QUESTIONS.md, OQ-073).
  Every conforming consumer still meets it, so the minor number rises.
  `ask-boris` agreed by message on 2026-12-06.
- Amended: 2026-12-07, version 0.6. Two answers of the owner in chat on
  2026-12-07 ("Go with recommended options"). C009-7 and C009-9: a named
  model with an image is refused with `InvalidCall`, nothing sent
  (OQ-052 (a)); the library has refused it since T-14, so no conforming
  consumer is affected, and no rule is pending any more. C009-29: in
  development a consumer may send synthetic data or material the owner
  has already published, as D-049 says since its amendment of 2026-12-04
  (OQ-061 (h)); this widens what a consumer may do. Both are met by every
  conforming consumer, so the minor number rises. `evals` agreed by
  message on 2026-12-07 ("agreed to C-009 version 0.6"; its harness names
  a model only for text-only judge calls, and its material is already
  "synthetic" or "published"). `ask-boris` agreed by message on
  2026-12-07 ("Agreed to C-009 version 0.6"; it names no model and sends
  no image, and its index and eval set use the owner's published
  material).
- Amended: 2026-12-07, version 1.1. Spec amendment S-12 to R-017,
  approved by the owner in chat on 2026-12-07 ("Approve, build it";
  ../OPEN_QUESTIONS.md, OQ-078): a labelled call asks its model not to
  reason, so `max_output_tokens` holds the answer (C009-5). No argument
  changes and every conforming consumer still meets it, so the minor number
  rises. `ask-boris` agreed by message on 2026-12-07 ("Agreed to C-009
  version 1.1"; it calls labelled models only, and a cut fallback answer
  is a fault of its call, retried once). `evals` agreed by message the
  same day ("agreed to C-009 version 1.1"; its only calls name a model,
  and its tests pass against this library).
- Amended: 2026-12-07, version 1.2. Spec amendment S-13 to R-017,
  approved by the owner in chat on 2026-12-07 ("Approve, build it";
  ../OPEN_QUESTIONS.md, OQ-079), asked for by `ask-boris`: a labelled call
  is sent at temperature 0 (C009-5), and temperature leaves "Out of scope".
  No argument changes and every conforming consumer still meets it, so the
  minor number rises. `evals` agreed by message on 2026-12-07 ("agreed to
  C-009 version 1.2"; its only calls name a model and go out as asked, and
  its tests pass against this library). `ask-boris` agreed by message the
  same day ("Agreed to C-009 version 1.2"; its two text calls are simple
  and medium, both steady at 0, and it never uses the hard label).
- Written before task T-01 has finished. Every rule that rests on a
  gateway fact not yet tried with a live request says so, as
  "Unconfirmed", with the task that settles it. Every rule that rests on a
  point neither ../SPEC.md nor ../docs/design.md decides says
  "pending OQ-NNN" and gives the answer proposed here.

## Purpose

Every model call in the workspace goes through one gateway per
environment, picks a free model from a label, falls back when a quota is
used up, and is held to a per-visitor limit and a daily share (SPEC G-3).
A visitor may ask 10 questions a day across every demo, each causing at
most 6 counted calls (owner, OQ-053; S-8).
All of that is done by platform's client library, `portfolio_platform.models`
(D-026). This contract says what a consumer passes to the library, what it
gets back, the closed set of outcomes it must handle, and what it must
never do. A consumer developer should be able to write a service's
model-calling code and its tests from this file alone.

The library's own dealings with the gateway and with platform's count
store are platform's and are not part of this contract. They are described
in ../docs/design.md, "A model call" and "The count store Worker".

Each rule has an id (`C009-N`) so that tests can cite it, and names the
requirements of ../SPEC.md it carries.

## Provider and consumers

| Role | Project |
| --- | --- |
| Provider | platform |
| Consumers (register) | ask-boris, odoo-copilot, doc-intake, incident-agent, evals |

`site` is not a consumer: it shows `ask-boris` answers through C-006 and
calls no model itself. A project that wants to call a model and is not in
this list asks for it in its own `OPEN_QUESTIONS.md` first.

No consuming project has an approved brief or spec yet (2026-12-04), so
what they need was read from the project table in the root CLAUDE.md:
retrieval with embeddings and answers (`ask-boris`), tool calls
(`odoo-copilot`, `incident-agent`), images of documents and structured
answers (`doc-intake`), a judge model of a chosen family (`evals`).

## Requirements carried

From ../SPEC.md: R-015 to R-025, R-039, R-043 to R-048, R-053 to R-056.
R-010 and R-051 (the LLM trace) are carried by C-002, rules C002-12 and
C002-13; this contract only points to them (C009-27).

Not consumer-facing, so carried by no rule here: the gateway's own logging
setting in R-046 (a setting of the production gateway, checked by platform;
the consumer's part of R-046 is C009-28), and how the shares and rates are
written into the count store (R-018, platform's deploy jobs).

## Out of scope

- The wording shown to a visitor when a call is refused. It belongs to the
  consuming project (SPEC, "Out of scope").
- Streaming answers, an asynchronous form of the calls, and a sampling
  setting chosen by the consumer, such as its own temperature or a seed.
  The library fixes temperature 0 for labelled calls (C009-5, version 1.2);
  the rest are listed as remaining needs under OQ-009.
- Documents in any form other than images (for example PDF). A consumer
  turns pages into images before it calls the library.
- The count store's calls, address and secret as something a consumer
  uses, and the gateway's address and token likewise. They are the
  library's configuration (C009-2), not an interface.
- A Go or TypeScript library (C009-1).

## Words used here

- **Library.** `portfolio_platform.models`, in the Python package
  `portfolio-platform` kept at `platform/lib/python`.
- **Call.** One entry into `generate()`, `Question.generate()` or
  `embed()`, until it returns or raises.
- **Text call.** A call to `generate()` or `Question.generate()`. Only
  text calls are counted for the per-visitor limit (SPEC glossary,
  "Counted call").
- **Question.** One incoming request of a visitor to one demo, with every
  text call the service makes while handling it (SPEC glossary and R-022,
  S-8; owner, OQ-053). In code, a `Question` (C009-31).
- **Environment.** `development` (the owner's machine, CI and eval runs)
  or `production` (deployed services). Development is never deployed
  (owner, OQ-016).
- **Share.** The part of each provider's daily allowance an environment
  may use: production 6,000 Workers AI units and 30 OpenRouter requests,
  development 4,000 units and 20 requests (R-023, R-048).
- **Day.** 00:00 to 24:00 UTC (SPEC glossary).
- **Visitor.** A member of the public using a demo. Told apart only by
  network address (R-022, note).
- **MUST, MUST NOT, SHOULD, MAY** as in RFC 2119.

## The interface at a glance

```python
from portfolio_platform import models

models.NOT_A_VISITOR: str  # "NOT_A_VISITOR"

def generate(
    messages: Sequence[Mapping[str, Any]],
    tools: Sequence[Mapping[str, Any]] | None = None,
    response_format: Mapping[str, Any] | None = None,
    visitor_address: str | None = None,  # NOT_A_VISITOR or None only (C009-21)
    model: str | None = None,
    *,
    max_output_tokens: int | None = None,
) -> Answer: ...

def question(visitor_address: str) -> Question: ...

class Question:
    def __enter__(self) -> Question: ...
    def __exit__(self, *exc_info: object) -> None: ...
    def generate(
        self,
        messages: Sequence[Mapping[str, Any]],
        tools: Sequence[Mapping[str, Any]] | None = None,
        response_format: Mapping[str, Any] | None = None,
        *,
        max_output_tokens: int | None = None,
    ) -> Answer: ...

def embed(texts: Sequence[str]) -> Embeddings: ...

def address_from_headers(
    headers: Mapping[str, str], host: Literal["railway", "vercel"]
) -> str | None: ...

@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    allowance_amount: float | None
    allowance_measure: Literal["workers_ai.unit", "openrouter.request"]

@dataclass(frozen=True)
class Answer:
    text: str | None
    tool_calls: tuple[Mapping[str, Any], ...]
    finish_reason: str | None
    provider: Literal["workers-ai", "openrouter"]
    model: str
    label: Literal["simple", "medium", "hard"] | None
    fell_back: bool
    usage: Usage
    call_id: str
    gateway_log_id: str | None

@dataclass(frozen=True)
class Embeddings:
    vectors: tuple[tuple[float, ...], ...]
    provider: Literal["workers-ai"]
    model: str
    usage: Usage
    call_id: str
    gateway_log_id: str | None

class ModelAccessError(Exception):
    call_id: str | None

class LimitReached(ModelAccessError):
    limit: Literal["daily", "per_visitor", "per_question"]

class NoCapacity(ModelAccessError): ...

class ModelFault(ModelAccessError):
    status: int | None

class InvalidCall(ModelFault): ...
```

Where each name comes from:

| Name | Source |
| --- | --- |
| `generate(messages, tools=None, response_format=None, visitor_address=None, model=None)` | Design, "Interfaces to other projects" |
| `embed(texts)` | Design |
| `NOT_A_VISITOR` | Design ("A model call", per-visitor limit) |
| `LimitReached` (with which limit), `NoCapacity` | Design |
| `Answer` fields `text`, `provider`, `model`, `label`, `usage` | Design (the type's name `Answer` is proposed here) |
| `max_output_tokens` | Decided by the owner (OQ-049). The design reserves units for "the requested maximum output" but named no argument |
| `address_from_headers` | Proposed here. The design says only that the library "offers a helper that reads" the address |
| `Answer.tool_calls`, `finish_reason`, `fell_back`, `call_id`, `gateway_log_id` | Proposed here |
| `Usage` and its fields | Proposed here; the names follow C002-13 |
| `Embeddings` and its fields | Proposed here |
| `ModelAccessError`, `ModelFault`, `InvalidCall` | Proposed here. The design says "raised as a fault" but names no type |
| `LimitReached.limit` values `daily`, `per_visitor` | Proposed here, matching C002-13's `limit_reached.daily` and `limit_reached.per_visitor` |
| `question()`, `Question`, `Question.generate()` | Proposed in this contract |
| `LimitReached.limit` value `per_question` | Proposed in this contract, matching C002-13's `limit_reached.per_question` (C-002 version 0.2; OQ-053) |

## Rules

### Obtaining and configuring the library

**C009-1. A Python library, not a network service.** (R-015)
The interface is the Python module `portfolio_platform.models` (Python
3.11 or newer), imported by the consumer's service and run inside its
process. A consumer installs the package `portfolio-platform` from
`platform/lib/python` in this repository, at the same commit as its own
code. There is no network interface for model calls.

A Go version is added only when a Go service needs to call a model
(owner, OQ-011); no TypeScript version is planned. A service in another
language cannot call a model in this slice: it MUST NOT call the gateway
or a provider itself (C009-3), and asks for a library in its own
`OPEN_QUESTIONS.md`.

How a Railway build installs a package from outside the project's own
folder is a deploy matter (C-001, design task T-17), not settled here.

**C009-2. Configuration.** (R-015, R-039, R-043; owner, OQ-048)
The library reads its configuration from these environment variables
and from nothing else:

| Variable | Value | Kind |
| --- | --- | --- |
| `PLATFORM_ENVIRONMENT` | `development` or `production`; the same variable as C002-2 | Setting |
| `PLATFORM_GATEWAY_URL` | The base address of the environment's gateway, from the owner's setup (owner, OQ-048) | Setting |
| `CLOUDFLARE_GATEWAY_TOKEN` | The environment's gateway token | Key |
| `PLATFORM_COUNT_STORE_URL` | The address of the environment's count store, from the owner's setup (owner, OQ-048) | Setting |
| `COUNT_STORE_SECRET` | The environment's count store secret | Key |

- In production the owner sets them as host variables of each service
  that calls models (design, "Deployment and operations"). In development
  they come from the `development` GitHub environment (CI and eval jobs)
  or from the owner's machine.
- The two keys are listed by name under `keys` in the service's project
  description (C-001) and nowhere hold a value in the repository (R-040).
- A consumer's code MUST NOT read these variables, call either address,
  or use either key for anything. They are the library's. The one
  exception: a consumer MAY read `PLATFORM_ENVIRONMENT`, which is a setting
  and not a key, to refuse work in the wrong environment (for example
  `evals` R-026: an eval run starts only in development). It MUST NOT
  read the other four. A consumer that reads it MUST take only the exact
  value `development` or `production` and treat a missing, empty or other
  value as neither, as the library does (amended 2026-12-06, version 0.5).
- When `PLATFORM_ENVIRONMENT` is missing or holds anything other than the
  two values, every call raises `InvalidCall` and makes no network call
  (owner, OQ-048). It is never taken to be development, which would
  accept a named model and skip the per-visitor limit.

**C009-3. The library is the only way to a model.** (R-015, R-043)
- A consumer MUST make every model call through `generate()` or
  `embed()`.
- A consumer MUST NOT hold a model provider's key, address or account
  identifier, and MUST NOT call a provider or the gateway itself. The
  OpenRouter key is stored in the gateway and never reaches a service
  (seen in the `confirm` runs, OQ-027, OQ-045).
- Until the go-live rotation, the gateway token also allows a call to
  Workers AI that does not pass through the gateway (OQ-027c). Nothing
  but this rule stops a consumer from making one. The token is narrowed
  to "AI Gateway Run" at the go-live rotation (owner, 2026-12-04).

**C009-4. Each environment uses its own keys.** (R-025, R-039)
- The library uses only its own environment's gateway, count store and
  keys. Development and production usage are counted apart (C009-25).
- Before its first call in a process, the library checks the gateway
  token's identifier against the key record for its environment
  (design, "Risks"). A token of the other environment makes every call
  raise `ModelFault`. That Cloudflare returns a token's identifier was
  seen in the first `confirm` run (OQ-027).
- A count store that answers for the other environment makes the call
  raise `ModelFault`.

### Requests

**C009-5. A text request.** (R-015, R-016, R-022; owner, OQ-049 for
`max_output_tokens`)
`generate()` takes, in the shape of the OpenAI chat completions request
(the gateway's OpenAI-compatible address carries it; OQ-045):

| Argument | Type | Meaning |
| --- | --- | --- |
| `messages` | sequence of mappings | Chat messages: `role` (`system`, `user`, `assistant`, `tool`) and `content`, a string or a list of parts of type `text` or `image_url` (C009-6) |
| `tools` | sequence of mappings, or `None` | Tool definitions offered to the model, in the OpenAI `function` form |
| `response_format` | mapping, or `None` | A structured answer requested, in the OpenAI form (`json_object`, or `json_schema` with its schema) |
| `visitor_address` | string, or `None` | `NOT_A_VISITOR` for a call no visitor caused (C009-21). A visitor's address is not passed here: a visitor's calls are made in a question (C009-31) |
| `model` | string, or `None` | A named model, development only (C009-7) |
| `max_output_tokens` | int, or `None` | The most tokens the answer may hold. Default when `None`: 1,024; above a ceiling kept in platform's model configuration (starting value 4,096), `InvalidCall` (owner, OQ-049) |

- Unconfirmed: that tool calls and `response_format` pass through the
  gateway's compatible address to each model of the map and to the
  fallback. T-01 checks it with one call with a tool offered and one with
  a JSON-schema answer requested, for each model of the map and the
  fallback (owner, OQ-052 (c)).
- `Question.generate()` takes the same arguments except `visitor_address`
  and `model` (C009-31).
- The library does not parse or check a structured answer: it returns
  the model's text (C009-11).
- A labelled call asks its model not to reason before answering, so the
  whole of `max_output_tokens` is for the answer (R-017, S-12; OQ-078).
  The library sends `chat_template_kwargs` with `enable_thinking` false,
  which turns reasoning off for the medium model and is ignored by the
  others. A consumer has no argument for it and need not leave room for
  reasoning. A call that names a model (C009-7) is sent as asked.
- A labelled call is sent at temperature 0, with no seed (R-017, S-13;
  OQ-079), so the same request gets the same answer as far as the model
  allows. In the run of 2026-12-07 the simple and medium models and the
  fallback gave the same answer three times in three; the hard model,
  `gpt-oss-120b`, gave three different ones, so its answers may still vary.
  A consumer has no argument for it. A call that names a model (C009-7) is
  sent as asked.
- The fallback, `recursive/flint-v1.1:free`, reasons whatever is sent: it
  refuses any request to turn reasoning off, and spent 33 to 267 of 400
  tokens on it in the runs of 2026-12-07, and all 64 of a 64-token limit.
  An answer given by the fallback (`fell_back` true, C009-11) can
  therefore end with `finish_reason` `length` and be cut off or empty. A
  consumer that needs a whole answer from it asks for room: in those runs
  400 tokens held an answer of about 100.
- An argument outside the types above, or no message at all, raises
  `InvalidCall` and makes no network call (proposed here: the design says
  only that a bad request is a fault).

**C009-6. A request with an image.** (R-055)
- An image is passed inside `messages`, as a content part of type
  `image_url`. The consumer sets no flag: the library marks the request
  as holding an image when any message holds such a part.
- Such a request is answered only by the model the model map marks as
  reading images (D-043's medium model), whatever its label. It has no
  fallback: the fallback model, `recursive/flint-v1.1:free`, does not
  read images (R-019, R-055; S-9). It is never sent to a model that
  cannot read images. When the environment's share at Workers AI cannot
  cover it, it raises `LimitReached(limit="daily")` and no model is
  called, even if the share at OpenRouter is left; when the image model
  refuses it for quota, it raises `NoCapacity`.
- `fell_back` is never `True` for a request with an image.
- Unconfirmed: that the gateway passes the image model's quota refusal on
  to the library. If it answers instead with its own "route terminated"
  error (HTTP 500, `internalCode` 2028, seen on 2026-12-04 for a route
  that ended without an answer), the library cannot tell a quota refusal
  from a fault and raises `ModelFault` (OQ-058 (g)).
- Seen in development on 2026-12-09 (confirm run 48400943053; OQ-094),
  no rule changed: a full A4 page passes through the gateway and is read
  as a `data:` address with the image inside, both `data:image/png` (a
  1240x1754 scan, 88,583 bytes) and `data:image/jpeg` (the same page
  skewed and noisy, 113,863 bytes), answered by
  `@cf/google/gemma-4-26b-a4b-it` in about 11 seconds for 16 and 17
  units. An `https` address to the same PNG was refused: the gateway
  answered HTTP 400 and the library raised `ModelFault`. A consumer passes
  an image as a `data:` address. Seen on 2026-12-10 (confirm run
  48444196362): the same PNG inside a `question()`, with `response_format`
  of type `json_schema` (C009-5), answered by the same model in 13.8
  seconds for 16 units with plain JSON, no fence, every required key
  present and every value of the page right. Unconfirmed still: the quota
  refusal above.

**C009-7. A request that names a model.** (R-054; a named model with an
image: owner, OQ-052 (a))
- `model=` is accepted only when the library runs in `development` and
  the name is on the allowed list in platform's model configuration. The
  name is written `workers-ai/<model>` or `openrouter/<model>`, as on
  that list.
- In `production`, any `model=` raises `InvalidCall` and makes no network
  call. A name not on the list raises `InvalidCall` in development too.
- A named-model call carries no label (`Answer.label` is `None`), is sent
  to that model directly, not through the label route, and has no
  fallback. It is counted against the development share at that model's
  provider.
- Seen for Workers AI (OQ-045). Unconfirmed: that an OpenRouter model can
  be named through the gateway with the stored key (T-01).
- With an image, the call raises `InvalidCall` and nothing is sent, in
  both environments (owner, OQ-052 (a), 2026-12-07). An image goes by
  label to the image model (C009-6), never to a named model.

**C009-8. An embedding request.** (R-016, R-022, R-024)
- `embed(texts)` takes one or more texts and always uses the one
  embedding model, `bge-m3` on Workers AI (D-028). There is no fallback
  model and no argument to choose another.
- It carries no label, takes no visitor and is never counted for the
  per-visitor limit, in either environment. Its units count against the
  environment's Workers AI share.
- Unconfirmed: that embedding requests pass through the gateway (OQ-027b,
  T-01).

**C009-9. Which combinations are refused.** (R-022, R-054, R-055; the
rows on questions: owner, OQ-053; S-8)

| Call | development | production |
| --- | --- | --- |
| `Question.generate()` in a question opened with a visitor's address, inside its `with` block | Answered; the address is not used (C009-23) | Answered, counted for that visitor's question |
| `Question.generate()`, the seventh counted call of one question | Answered; nothing is counted | `LimitReached(limit="per_question")`, nothing sent to the gateway |
| `Question.generate()` outside its `with` block | `InvalidCall`, nothing sent | `InvalidCall`, nothing sent |
| `generate()` with a visitor's address | `InvalidCall`, nothing sent | `InvalidCall`, nothing sent |
| `generate()` with `NOT_A_VISITOR` | Answered | Answered, counted for no visitor |
| `generate()` with neither | Answered | `InvalidCall`, nothing sent |
| `generate(model=...)`, on the allowed list | Answered by that model | `InvalidCall`, nothing sent |
| `generate(model=...)`, not on the list | `InvalidCall`, nothing sent | `InvalidCall`, nothing sent |
| `generate(model=...)` with an image | `InvalidCall`, nothing sent (owner, OQ-052 (a)) | `InvalidCall`, nothing sent |
| `question()` with a `visitor_address` that is `None` or not an IPv4 or IPv6 address | Not checked (the address is not used) | `InvalidCall` raised by `question()`, nothing sent (owner, OQ-052 (b); OQ-053) |
| `embed()` | Answered | Answered, counted for no visitor |

"Nothing sent" means no call to the count store and none to the gateway.
Each of these still produces an LLM span (C009-27).

### The label

**C009-10. The library labels; the consumer does not.** (R-016, R-017,
R-018)
- Every text call that does not name a model gets exactly one label,
  `simple`, `medium` or `hard`, from fixed rules evaluated by the library
  without calling a model. The same request always gets the same label.
- There is no argument that sets or overrides the label. A consumer
  influences it only through what it sends. The starting rules (design,
  "A model call"; first match wins): `hard` for an estimated input of
  6,000 tokens or more, or 4 or more tools; `medium` for any tool, a
  `response_format`, or an estimated input of 1,500 tokens or more;
  `simple` otherwise. Tokens are estimated as characters divided by 4.
- These rules, and the model each label goes to, are platform's
  configuration. They are tuned against eval results and change without
  a change to this contract or to any consumer (R-018). A consumer MUST
  NOT depend on which label or which model a given request gets; it
  reads both from the answer (C009-11).
- A consumer MUST NOT name a model for a call it wants labelled; a named
  model is a separate, development-only kind of call (C009-7).
- Unconfirmed: that the gateway's label route answers a live request
  (OQ-027a, T-01).

### The answer

**C009-11. The answer to a text call.** (R-019, R-021, R-051)
`generate()` returns an `Answer`:

| Field | Type | Meaning |
| --- | --- | --- |
| `text` | `str` or `None` | The model's text. `None` when the model answered only with tool calls. With `response_format`, the structured answer as text, not parsed |
| `tool_calls` | tuple of mappings | Tool calls in the OpenAI form (`id`, `type`, `function` with `name` and `arguments` as text); empty when there are none |
| `finish_reason` | `str` or `None` | Why the model stopped, as the provider reports it (for example `stop`, `length`, `tool_calls`) |
| `provider` | `"workers-ai"` or `"openrouter"` | The provider that answered. The LLM span writes the same provider with C002-13's values |
| `model` | `str` | The model that answered, as the provider reports it, also after a fallback |
| `label` | `"simple"`, `"medium"`, `"hard"` or `None` | The request's label; `None` for a named-model call |
| `fell_back` | `bool` | `True` when the fallback provider answered. Always `False` for a request with an image, which has no fallback (C009-6) |
| `usage.input_tokens`, `usage.output_tokens` | `int` | As the provider reports them |
| `usage.allowance_amount` | `float` or `None` | Usage counted against the provider's allowance: Workers AI units, or `1` for an OpenRouter request. `None` when the library could not learn it, because `settle` ran out of its 2 seconds (owner, OQ-050; C009-26) |
| `usage.allowance_measure` | `"workers_ai.unit"` or `"openrouter.request"` | What `allowance_amount` counts |
| `call_id` | `str` | A random UUID the library makes for the call. Holds nothing about the visitor or the request |
| `gateway_log_id` | `str` or `None` | The gateway's identifier of the request (`cf-aig-log-id`), when the gateway sent one |

- `provider` and `model` come from the answer's body and the gateway's
  `cf-aig-step` header. Seen on answers through `portfolio-dev`
  (OQ-045); unconfirmed for an answer through the label route (T-01).
- A consumer MAY log `call_id`, `gateway_log_id`, `provider`, `model`,
  `label`, `fell_back` and `usage`. None of them is a key, an address or
  text of the request.

**C009-12. The answer to an embedding call.** (R-021, R-024)
`embed()` returns an `Embeddings`: `vectors`, one vector per text in the
order given; `provider`, always `"workers-ai"`; `model`, which names
`bge-m3`; `usage`, with `output_tokens` 0 and `allowance_measure`
`"workers_ai.unit"`; `call_id` and `gateway_log_id` as in C009-11.

**C009-13. What may answer.** (R-017, R-018, R-019, R-024, R-044, R-045)
A consumer can rely on these, and needs to do nothing for them:
- A labelled call is answered by the model the model map names for its
  label, or by an image-reading model (C009-6), or, for a request
  without an image, when the environment's share at Workers AI is spent
  or Workers AI refuses for lack of quota, by the fallback model on
  OpenRouter (`fell_back` is `True`). The starting map is D-043; the
  fallback is `recursive/flint-v1.1:free` (owner, OQ-058; S-9). It
  answers only requests without an image: a request with an image has
  no fallback (C009-6).
- Only free models answer; nothing is bought (D-042).
- No provider that trains on what it is sent answers, and in production
  no Gemini model and nothing served through Google AI Studio answers
  (D-027, D-051).
- An embedding is always answered by `bge-m3`, never by another model.

### Outcomes

**C009-14. The closed set.** (R-019 to R-023, R-048, R-056)
Every call ends in exactly one of these. A consumer MUST handle each.

| Outcome | Python | Raised when | Model called |
| --- | --- | --- | --- |
| Answered | returns `Answer` or `Embeddings` | A provider answered, the fallback included (never for a request with an image, C009-6) | Yes |
| Daily share spent | `LimitReached`, `limit == "daily"` | The environment's share is spent at every provider that could answer this call | No |
| Visitor at the limit | `LimitReached`, `limit == "per_visitor"` | Production only: this call would begin the visitor's eleventh question today (owner, OQ-053) | No |
| Question at its limit | `LimitReached`, `limit == "per_question"` | Production only: this question already holds 6 counted calls (owner, OQ-053) | No |
| No capacity | `NoCapacity` | Our limits allowed the call but every provider refused it for quota or capacity; or the count store could not be reached | Perhaps (a provider refused) |
| Fault | `ModelFault`, or its subclass `InvalidCall` | Anything else | Perhaps |

The four exceptions are subclasses of `ModelAccessError`; no other
exception leaves the library for these reasons. Each exception
carries `call_id` (`None` only when `InvalidCall` was raised before a
call id was made). Its message is for logs: it holds no text of the
request, no address and no key value.

**C009-15. Limit reached.** (R-022, R-023, R-048)
- Raised only when platform's count store refused the call before any
  model was called. Nothing was counted for it.
- `limit == "per_visitor"` or `"per_question"` only when the environment
  still had share left. When the share is spent too, the limit is
  `daily`. `per_visitor` and `per_question` never both apply: a question
  already counted is never refused for the visitor's 10, and a new
  question holds no calls (owner, OQ-053).
- `daily` and `per_visitor` last until 00:00 UTC (C009-25).
  `per_question` lasts for that question only: the visitor's next
  question is answered (owner, OQ-053).

**C009-16. No capacity.** (R-020, R-024, R-055, R-056)
- Raised when the gateway's final answer is a provider's quota or
  capacity refusal (HTTP 429, or a provider's quota error code kept in
  platform's configuration), or when the count store cannot be reached:
  no answer within its 2 second budget, a network error, or an answer of
  500 or above (including Cloudflare's answer when the account's daily
  Workers requests are spent).
- When the count store cannot be reached, the gateway is not called: the
  store fails closed, in both environments, so no call is ever answered
  uncounted (R-056, R-048).
- Raised within 5 seconds of entering the library (R-020). Unconfirmed:
  that a provider's quota refusal comes back within about a second
  (T-01), on which those 5 seconds rely.
- A provider that neither answers nor refuses is a fault after the
  gateway request's 60 seconds, not no capacity (C009-17, C009-26;
  owner, OQ-050).

**C009-17. Faults.** (R-020, R-039)
- `ModelFault` is every other failure: the gateway unreachable or timing
  out, a refused or wrong token (C009-4), a count store that refuses the
  secret or answers for the other environment, a malformed answer, a
  model name the provider has retired (HTTP 410; seen, OQ-045), a
  provider that does not answer in time. It is never reported as
  `NoCapacity` or `LimitReached`.
- `status` holds the HTTP status of the failing step when there was one.
- `InvalidCall` is a fault the consumer caused and that will fail the
  same way every time: a combination C009-9 refuses, an argument of the
  wrong type, a missing or wrong environment (C009-2). It is raised
  before anything is sent.

**C009-18. The library keeps its own accounts.** (R-019, R-022, R-023,
R-048)
- The library reserves the call's usage before calling the gateway and
  settles it after. For a call refused by a provider or failed by a
  fault, it gives back the reservation and the call's place in its
  question, and the question itself when no call of it is left held
  (owner, OQ-053), after it has returned or raised, so giving back never
  delays the consumer. If giving back fails, the counts stand: usage is
  over-counted, never lost.
- So a consumer MUST NOT call anything to "settle", "release" or "check"
  a call, MUST NOT call `generate()` or `embed()` to find out whether a
  limit still applies, and MUST NOT call again in a loop after
  `LimitReached`. There is no call that reports the remaining share, a
  visitor's remaining questions or a question's remaining calls.

**C009-19. Retrying.** (owner, OQ-051)
- The library makes one gateway request per call and never retries it;
  the gateway's fallback is the only second attempt.
- A consumer MUST NOT retry after `LimitReached`, and MUST NOT retry after
  `InvalidCall`.
- After `NoCapacity` or another `ModelFault` a consumer MAY retry at most
  once for the same incoming request, never in a loop. A retry is a new
  call: it is reserved and, if answered, counted on its own.
- A visitor's retry is made in the same question as the call it retries.
  It counts toward the question's 6 only if it is answered, and the
  library gives back the failed call before it reserves the retry, so a
  retry is never refused because of the call it retries (owner,
  OQ-053).
- After `LimitReached(limit="per_question")` a consumer MUST NOT open
  another question for the same incoming request (C009-32).

**C009-20. What a visitor is told.** (R-020, R-022, R-023)
The wording is the consuming project's (SPEC, "Out of scope"); platform
sets none. What a consumer may truthfully say: the daily and per-visitor
limits restart at 00:00 UTC; after `per_question` the visitor may ask
another question (owner, OQ-053); no capacity may clear before then,
but no time is promised.
The exception's message is written for logs, not for a visitor.

### Visitors

**C009-21. Which calls are visitor calls.** (R-022; the question: owner,
OQ-053)
- A text call that a visitor's request caused, directly or as a later
  step of the same request (for example each step of an agent loop), is
  a visitor call. The consumer MUST make it through the question it
  opened for that request, with that visitor's address (C009-31), in
  both environments.
- A text call no visitor caused (a scheduled job, a warm-up, work of the
  service's own) passes `NOT_A_VISITOR`. A consumer MUST NOT pass
  `NOT_A_VISITOR` for a call a visitor caused, including when the
  visitor's address could not be read (C009-22).
- In production, `generate()` with neither raises `InvalidCall` (design:
  "a call with neither is a fault"), so forgetting the address cannot
  skip the limit. Platform's count store refuses such a call too, as a
  second line. `generate()` with a visitor's address raises
  `InvalidCall` in both environments, so a visitor call cannot bypass its
  question.
- Each text call of a question counts toward that question's 6, and the
  question counts once toward the visitor's 10: an agent that makes four
  text calls for one question uses one of the visitor's ten questions and
  four of that question's six calls (owner, OQ-053).

**C009-22. The visitor's address.** (R-022, R-053; owner, OQ-052 (b))
- The consumer passes the address to `question()` (C009-31) exactly as its host gives it: not hashed, cut, rewritten or
  combined with anything. The library cuts an
  IPv6 address to its first 64 bits itself.
- In production, a value that is not an IPv4 or IPv6 address in text form
  (and is not `NOT_A_VISITOR`) raises `InvalidCall` before anything is
  sent, so a consumer's mistake cannot become one count shared by
  unrelated visitors or a fresh count on every call (owner, OQ-052 (b)).
- The address is read from the one request header that the host itself
  sets and a visitor cannot send. `address_from_headers(headers, host)`
  reads it for `railway` or `vercel` and returns `None` when it is
  absent. A consumer SHOULD use it rather than read a header itself, and
  MUST NOT take the address from `X-Forwarded-For` or any header a
  visitor can set.
- On Railway the header is `X-Real-Ip`. Seen on 2026-12-04 (T-03;
  ../OPEN_QUESTIONS.md, OQ-063): Railway sets it to the caller's address
  and replaces one the caller sends, and passes on unchanged every other
  address-like header a caller sends. This holds only for a service
  reached through its own Railway address; a consumer that puts another
  proxy in front of its service MUST NOT use the helper. Not seen: the
  header for a caller on IPv6.
- Unconfirmed: which header that is on Vercel, and that a visitor cannot
  forge it (T-03). Until then the helper finds no address for `vercel`,
  and this contract cannot be built against for visitor calls of a
  service on Vercel. If a header can be forged, the per-visitor limit can
  be bypassed and only the daily share protects the allowance (design,
  "Risks").
- The consumer passes the same header name to
  `telemetry.setup(client_address_headers=...)`, so that telemetry drops
  it (C002-15).

**C009-23. The per-visitor limit.** (R-022, R-053, R-056; questions:
owner, OQ-053; S-8)
- In production, one visitor may ask 10 questions a day, and one
  question may cause 6 counted text calls. The first counted call of an
  eleventh question is refused with `LimitReached(limit="per_visitor")`;
  the seventh counted call of a question is refused with
  `LimitReached(limit="per_question")`. No model is called for either.
  Embeddings are not counted.
- A question is counted toward the visitor's 10 at its first counted
  call, not when it is opened. A visitor at 10 questions can still finish
  a question already counted, up to its 6 calls.
- "Across every demo" (owner, OQ-031): one count of questions per
  address per day, shared by every service of every project in
  production. A visitor who asked 6 questions in one demo and 4 in
  another is refused a new question in both. A question belongs to one
  demo: a call another demo makes for the same visitor is a call of that
  demo's own question.
- Visitors behind one shared address share one count (R-022, note).
- A call refused by a limit uses up nothing; a call that ends in
  `NoCapacity` or a fault is given back after it returns (C009-18), and a
  question none of whose calls was answered is given back with it. What
  counts toward a question's 6 is every call answered or still being
  made, so calls made at the same moment cannot pass 6 together. The
  counts live in platform's count store, so they survive a service
  sleeping, restarting or running more than one process.
- So one visitor can cause up to 60 counted calls a day. The
  environment's daily share holds all visitors together (C009-25).
- In development the address is not used and no visitor or question is
  ever counted, so neither limit can be seen there.

**C009-24. The address is not kept.** (R-053)
- The library never writes the address to a log, a span, an exception
  message or a file. It sends it, over HTTPS, only to platform's
  production count store, which keeps an HMAC of it with a salt of the
  day, for at most the day, and never the address. Unconfirmed: that
  Cloudflare keeps nothing of that request's body with the store's
  logging off (T-02).
- The consumer MUST NOT log the address, store it, or add it or any
  hash of it to telemetry (C002-15).

**C009-31. A question.** (R-022; owner, OQ-053; S-8)
- `question(visitor_address)` returns a `Question` for one incoming
  request of a visitor. The consumer opens it once, when it starts to
  handle that request, and makes every text call the request causes as
  `q.generate(...)` inside `with models.question(address) as q:`.
- The library makes the question's identifier, a random UUID, when the
  question is opened. No argument sets it and no attribute reads it, so
  a consumer cannot reuse, share, send or invent one, and questions of
  different requests or demos never collide.
- Opening a question sends nothing and counts nothing. `q.generate()`
  takes the arguments of `generate()` except `visitor_address` and
  `model`, returns an `Answer`, and ends in the outcomes of C009-14.
- `q.generate()` outside the question's `with` block, before it or after
  it, raises `InvalidCall` and sends nothing.
- In production `question()` raises `InvalidCall` and sends nothing when
  the address is `None` or not an IPv4 or IPv6 address in text form
  (C009-22). `question(NOT_A_VISITOR)` returns a question whose calls
  count for no visitor and have no cap of 6, so the same agent code can
  serve work no visitor caused; C009-21 still forbids it for a visitor's
  request.
- A question may make calls from several threads at once; its cap holds
  for calls made at the same moment.
- `embed()` is not made in a question and is unchanged (C009-8).
- Why a `with` block and not a `question=` argument taking a value from
  a `models.new_question()`: the block binds the address and the
  identifier once and ends with the request, so a consumer cannot pair
  an identifier with the wrong address, keep or invent one, or go on
  using it after the request.

**C009-32. What a misused question costs.** (R-022; owner, OQ-053)
A consumer MUST open exactly one question per incoming request of a
visitor. The library cannot see a request, so these mistakes are not
refused; each costs the visitor, never more of the allowance:
- A new question for every text call: each call is a question, so the
  visitor gets 10 counted calls a day.
- One question kept across several incoming requests (a `with` block
  around more than one request): at most 6 counted calls for all of
  them, then `LimitReached(limit="per_question")`.
- More than one question for one incoming request: each question used
  takes one of the visitor's 10.
- One question for several visitors: they share one question, so at most
  6 counted calls for all of them.

### Budget

**C009-25. Shares, environments and the day.** (R-023, R-025, R-048,
R-056)
- Each environment has its own share at each provider (see "Words used
  here"). A call is refused with `LimitReached(limit="daily")` only when
  its environment's share is spent at every provider that could answer
  it. An embedding or a Workers AI named model can use only the Workers
  AI share; an OpenRouter named model only the OpenRouter share.
- Development's spending never refuses a production call, and the other
  way round: each environment has its own count store.
- Usage is reserved before the call at an estimate (estimated input
  tokens plus `max_output_tokens`), so a larger `max_output_tokens`
  reserves more and can reach the share sooner.
- At 00:00 UTC both shares and every visitor's count start again. A call
  is counted on the day it was reserved. A question still running at
  00:00 UTC is a new question on the new day, with its own 6 calls
  (owner, OQ-053).
- Many calls at once each hold an OpenRouter request for a moment; in a
  burst, a call can find the fallback unavailable while the OpenRouter
  share is not really spent, and then raises `NoCapacity` if Workers AI
  also refuses (design, "A model call").
- The share figures and the limits of 10 questions and 6 calls per
  question (owner, OQ-053) are spec numbers; the model map
  and the rates are configuration. Neither changes this contract.

### Time

**C009-26. What the library adds to a call.** (R-020; owner, OQ-050)

| Step | When | Budget | Measured |
| --- | --- | --- | --- |
| Reserve, one call to the count store | Before the gateway, every call except `InvalidCall` | 2 seconds; past it, `NoCapacity` | One store call with one D1 statement: median 0.188 s (0.164 to 0.204) from a GitHub runner (OQ-047). The reserve itself, from Railway: not measured (T-17) |
| Settle, one call to the count store | After an answer, before returning it | 2 seconds (owner, OQ-050). Past it, the answer is still returned with `usage.allowance_amount` `None`, the LLM span records 0 units, and the reservation stands, so the day is over-counted | As above |
| Give back | After a refusal by a provider or a fault | None on the consumer's path: it runs after the return | |
| Token identifier check | First call of a process | Not set | Not measured |
| Gateway request | Every call that reserved | 60 seconds from the moment it is sent, kept in platform's configuration, not a consumer argument (owner, OQ-050). Past it, `ModelFault` | |

- So an answered call takes the model's time plus about two store calls,
  about 0.4 seconds from a GitHub runner, and at most about 64 seconds in
  all (2 for `reserve`, 60 for the gateway, 2 for `settle`); a call refused by a limit takes
  one store call and no model time; `NoCapacity` comes within 5 seconds
  (C009-16).
- If the time from Railway proves poor, settling may move to after the
  answer is returned (owner, OQ-047). That is not a change to this
  contract.
- Telemetry adds nothing to a call; it is flushed at the end of the
  request under C-002's own budget (C002-10).

### Telemetry and privacy

**C009-27. One LLM span per call.** (R-010, R-051)
Every call, whatever its outcome, produces one span with the attributes
of C002-13, as C002-12 and C002-13 state; this contract does not repeat
them. For the span to land in the request's trace and be sent, the
consumer MUST have called `telemetry.setup()` and MUST make model calls
inside the request wrapper (`telemetry.request`, `telemetry.arequest`
or `telemetry.traced`) of C-002. The library adds no attribute beyond
C002-13; a new one comes through C-002's versioning.

**C009-28. Nothing the consumer adds carries text, an address or a
key.** (R-042, R-046, R-053)
- In production the library never puts the text of a message, a tool
  definition, an answer or an embedded input into a span, an exception
  message or a log line, and the production gateway stores none
  (ADR-0002).
- The consumer's own telemetry is bound by C002-14 to C002-16: in
  production it MUST NOT log or attach prompt or answer text, MUST NOT
  attach the visitor's address or its hash, and MUST NOT attach a key.
  What it MAY attach about a model call is listed in C009-11.

**C009-29. Development stores text, so development data is synthetic or
already published.** (R-046, R-047; D-049)
In development the gateway logs requests and answers and telemetry MAY
carry their text (C002-16). A consumer MUST send in development, eval runs
included, only synthetic data or material the owner has already published
(D-049, amended by the owner on 2026-12-04; OQ-061 (h)). Never client or
employer data (root CLAUDE.md, rule 6), and never a visitor's question.

### Evals

**C009-30. Eval runs.** (R-021, R-048, R-054)
- An eval run is development: `PLATFORM_ENVIRONMENT=development`, with the
  development keys of the `development` GitHub environment, drawing on
  the development share (owner, OQ-014). It passes no visitor address;
  if the code under test passes one, it is not used.
- An eval run MAY name a model from the allowed list, for example a judge
  of another family than the model judged (C009-7), and reads which
  model answered from `Answer.provider` and `Answer.model`.
- A run that meets `LimitReached` or `NoCapacity` did not finish and MUST
  end with a failing status (P-013, SQ-018).
- Parallel cases are safe for the share (C009-18), and see the burst
  effect of C009-25.

## Conformance

A consumer proves it meets this contract with its own tests, run against
platform's fakes with the library configured to point at them. Each test
names the rule it checks.

What exists today (2026-12-05), all in `platform/lib/python/`:

| Piece | State |
| --- | --- |
| Fake count store (`portfolio_platform_fakes.count_store.CountStoreFake`) | Exists. A local HTTP server answering as platform's count store does, from the same `schema.sql`, run against the same examples as the real one. Switches: `unreachable`, `delay`, `refuse_secret`; `env="dev"` or `"prod"` |
| Fake OTLP receiver (`portfolio_platform_fakes.otlp_receiver`) | Exists (C-002) |
| Fake gateway (`portfolio_platform_fakes.gateway.GatewayFake`) | Exists since T-12: scripted answers, quota refusals at either step, faults, slow answers |
| The library (`portfolio_platform.models`) | Exists: T-12 (core), T-13 (visitors, including the question object), T-14 (embeddings, images, named model), T-15 (spans) |
| A test helper that starts both fakes with limits loaded and sets the library's variables (`portfolio_platform_fakes.model_access.ModelAccessFakes`) | Exists. A consumer MUST NOT drive the fake count store's own calls in its tests |

So a consumer can write its code against "The interface at a glance" and
run the checks below. Whether the package can be installed from another
project's folder with hashed pins is not settled (../OPEN_QUESTIONS.md,
OQ-064).

| Check | Rules |
| --- | --- |
| The service's description lists only `CLOUDFLARE_GATEWAY_TOKEN` and `COUNT_STORE_SECRET` for models, no provider key; its code reads none of the variables of C009-2 | C009-2, C009-3 |
| With `PLATFORM_ENVIRONMENT` unset, a call raises `InvalidCall` and neither fake sees a request | C009-2, C009-17 |
| A text call through the fakes returns an `Answer` with every field of C009-11; the consumer reads `provider`, `model` and `label` from it, not from its own expectation | C009-10, C009-11 |
| The fake gateway refuses the first step for quota on a request without an image: the answer has `fell_back` true and the fallback's provider | C009-11, C009-13 |
| A request with an image: answered by the image model with `fell_back` false; with the Workers AI share set to 0, `LimitReached(limit="daily")` and the fake gateway sees nothing; with the fake gateway refusing the image model for quota, `NoCapacity` and the fallback is not asked. Proven on platform's side by `test_r055_an_image_request_of_any_label_is_answered_by_a_model_that_reads_images`, `test_r055_r019_with_the_workers_ai_share_spent_an_image_request_is_limit_reached_and_nothing_is_sent` and `test_r055_r019_when_the_image_model_refuses_for_quota_the_call_is_no_capacity_and_the_fallback_is_not_asked` in `platform/lib/python/tests/test_models_embed_images.py` | C009-6, C009-11, C009-15 |
| The fake gateway refuses both steps for quota: `NoCapacity` within 5 seconds | C009-14, C009-16 |
| The fake count store `unreachable`, or `delay` above 2 seconds: `NoCapacity` within 5 seconds, and the fake gateway sees nothing | C009-16, C009-26 |
| The fake gateway answers 500 or 410, or the fake count store `refuse_secret`: `ModelFault`, not `NoCapacity` | C009-17 |
| Shares set to 0: `LimitReached(limit="daily")`; the consumer shows its own wording and makes no further call for that request | C009-15, C009-18, C009-19, C009-20 |
| With the count store fake in `prod`: in one question the sixth text call is answered and the seventh raises `LimitReached(limit="per_question")`; the first call of a visitor's eleventh question raises `LimitReached(limit="per_visitor")`; a question already counted still answers when the visitor is at 10; another address is answered; `embed()` is answered. The fake counts questions since design task T-25 | C009-21, C009-23, C009-31 |
| `q.generate()` outside its `with` block, and `generate()` with a visitor's address, raise `InvalidCall`, and neither fake sees a request (owner, OQ-053) | C009-9, C009-21, C009-31 |
| In production configuration: a text call with no `visitor_address`, or with `model=`, raises `InvalidCall` and neither fake sees a request | C009-7, C009-9, C009-21 |
| The address passed is exactly what `address_from_headers` returned; a marker address appears nowhere in what the fake OTLP receiver got, nor in the consumer's logs | C009-22, C009-24, C009-28 |
| Every outcome produces one LLM span; in production a marker prompt appears nowhere in what the receiver got | C009-27, C009-28 |
| `embed()` returns one vector per text, `model` naming `bge-m3`, and is not refused by the per-visitor limit | C009-8, C009-12 |

What only platform can test, with real providers, is platform's: the
label route, the fallback, embeddings and images through the real
gateway (T-01, T-16, T-20).

## Versioning

- The version is `major.minor`, at the top of this file. It stays `0.x`
  while the contract is Proposed and becomes `1.0` when it is registered
  as Active.
- A change that a conforming consumer would fail after raises the major
  number: a renamed or removed function, argument, field or exception; a
  new required argument; a new outcome; an outcome moved from one
  exception to another; a new refused combination; a shorter budget. It
  is proposed in ../OPEN_QUESTIONS.md, registered by the coordinating
  session, and each consumer's spec is updated before it takes effect.
- Because the library and its consumers live at the same commit and a
  work branch changes one project folder only, a major change is made in
  three steps: the new form is added beside the old one (a minor
  version), each consumer moves to it on its own branch, then the old one
  is removed (the major version).
- A change that every conforming consumer still meets raises the minor
  number: a new optional argument, a new answer field, a clarification.
- Not a change to this contract: the model map, the labelling rules'
  thresholds, the rates, the allowed list and the provider quota codes,
  which are configuration (R-018); the share figures and the per-visitor
  limits, which change only with ../SPEC.md.
- The library's package version (`portfolio-platform` in
  `platform/lib/python/pyproject.toml`) is separate. ../CHANGELOG.md
  names the contract version each change of the library implements.

## Pending questions

No rule is pending since version 0.6 (now 1.0). Full text of each question in
../OPEN_QUESTIONS.md.

Answered by the owner on 2026-12-04 and no longer pending: OQ-048
(C009-2), OQ-049 (C009-5, C009-25), OQ-050 (C009-11, C009-16, C009-26),
OQ-051 (C009-19), OQ-052 (b) (C009-9, C009-22) and (c) (C009-5), and OQ-053, the per-visitor limit counted in questions (S-8; C009-5, C009-9,
C009-14, C009-15, C009-18 to C009-23, C009-25, C009-31, C009-32), and OQ-060, the fallback that does not read images (S-9; C009-6,
C009-11, C009-13, C009-14). Answered by the owner on 2026-12-07: OQ-052 (a)
(C009-7, C009-9) and OQ-061 (h) (C009-29).

Facts not yet confirmed, and the task that confirms each: the label route
with a live request, embeddings and images through the gateway, a named
OpenRouter model with the stored key, the `cf-aig-step` header on a
routed answer, the time of a provider's quota refusal (T-01); that
Cloudflare keeps no body of a count store request (T-02); the time of a
count store call from Railway (T-17); the visitor address header on
Vercel, and on Railway for a caller on IPv6 (T-03).

## Sources

- ../SPEC.md, R-010, R-015 to R-025, R-039, R-042 to R-048, R-051, R-053
  to R-056, glossary and "Out of scope".
- ../docs/design.md, "A model call", "The count store Worker",
  "Interfaces to other projects", "Telemetry for one request", "Risks",
  "Task breakdown" (T-01 to T-03, T-05c, T-12 to T-17).
- ../docs/adr/0002-one-gateway-per-environment.md,
  ../docs/adr/0006-count-store-behind-a-worker.md.
- ../OPEN_QUESTIONS.md, OQ-011, OQ-013, OQ-014, OQ-016, OQ-019, OQ-021,
  OQ-027, OQ-031, OQ-045, OQ-047, OQ-048 to OQ-053.
- ../../shared/DECISIONS.md, D-003, D-025 to D-028, D-042, D-043, D-050
  to D-052.
- C-002, ./c-002-telemetry.md, rules C002-2, C002-10, C002-12 to C002-16.
- The count store's behaviour as a consumer sees it was read from
  `platform/store/worker/src/` and `platform/store/examples/` on
  2026-12-04.

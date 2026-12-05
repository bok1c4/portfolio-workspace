# Design: ask-boris

- Status: Draft, not approved
- Spec: approved 2026-12-04, amended the same day (S-1 to S-17)
- Last updated: 2026-12-05

How `ask-boris` is to be built to meet ../SPEC.md. No code and no test
exists; none is written before the owner approves this document.

How to read it:

- "Depends on" marks something another project has not provided yet. The
  design says what it needs and does not assume the answer.
- "Estimate" and "not measured" mark figures nobody has measured.
- Choices with a real alternative have a decision record in `adr/`. All
  four are Proposed and are approved or changed with this document.
- Figures about Railway come from platform's records on `main`
  (platform/CHANGELOG.md and platform/OPEN_QUESTIONS.md OQ-063, read on
  2026-12-05): its sample service wakes from sleep in about 1.2 seconds, is
  asleep after 8 minutes idle, and runs with limits of 0.5 vCPU and 500 MB.
  That service is a small Go program; nothing has been measured for a
  Python service.

## Summary

One small Python service, `api`, on Railway. It holds no state. For a
question it makes at most three text calls through platform's library,
normally two: a small call that decides whether the question is in scope
and turns a follow-up into a question that stands alone, and one answering
call over passages retrieved from the index. Everything a model returns is
checked by code before it is shown: a citation that was not retrieved is
dropped, and an answer left without a citation becomes "does not know".

The index is a set of passages in Postgres with their embeddings and a
text-search column, searched both ways and merged (ADR-0002). It is built
from sources pinned to exact versions in one file in this folder, this
repository included (ADR-0003), so a citation always opens the text the
answer was based on.

The same code answers visitors and eval cases. The harness calls it in
process through two entry points; the service calls it behind the two
requests of C-006.

## Components

```mermaid
flowchart TB
    page["Ask page<br/>(site, visitor's browser)"]
    harness["Eval harness<br/>(evals, in CI)"]

    subgraph service["ask-boris service: api"]
        http["HTTP layer<br/>C-006, origin check, limits on input"]
        pipeline["Pipeline<br/>scope, retrieve, answer, verify"]
        results["Result builder<br/>seven kinds, wording"]
        retriever["Retriever<br/>vector and text search, merged"]
        store["Index store<br/>interface"]
        numbers["Daily numbers<br/>counts only"]
    end

    subgraph offline["Run outside a request"]
        sources["Source reader<br/>pinned versions"]
        chunker["Chunker<br/>passages, status marks"]
        updater["Index updater<br/>embeds what changed"]
        entry["Eval entry points<br/>answer, retrieve, prepare"]
    end

    lib["platform library<br/>models, telemetry (C-009, C-002)"]
    db[("Postgres with vector search<br/>(platform, C-011)")]

    page -->|C-006| http
    http --> pipeline
    pipeline --> retriever
    pipeline --> results
    retriever --> store
    store --> db
    numbers --> db
    http --> numbers
    pipeline -->|text calls, embeddings| lib
    harness -->|C-005| entry
    entry --> pipeline
    entry --> updater
    sources --> chunker --> updater
    updater --> store
    updater -->|embeddings| lib
```

| Component | What it does | Does not do |
| --- | --- | --- |
| HTTP layer | The two requests of C-006. Refuses a foreign origin, a body not declared as JSON and an oversized request before anything else. Reads the visitor's address with platform's helper. Enforces the 60 second end | Decide anything about the answer |
| Pipeline | The steps of one question, in a question of platform's library. Counts its own calls | Know about HTTP or the harness |
| Retriever | Embeds the query, searches the index two ways, merges, picks passages within the token budget | Call a text model |
| Result builder | Turns what the pipeline found into one of the seven results with its wording; checks citations, length | Call anything |
| Index store | An interface with two implementations: Postgres, and one in memory for tests and dry runs | Hold connections between requests |
| Source reader | Reads the pinned sources: repositories at a commit, the profile, synthetic sources | Reach anything not in the pin file |
| Chunker | Cuts a source into passages and marks each with its status | Embed |
| Index updater | Compares passages with the index by hash, embeds the new, removes the gone | Run during a question |
| Eval entry points | `answer`, `retrieve`, `prepare` for the harness; report every call | Catch a refusal of platform's library |
| Daily numbers | Adds one question's counts to the day's row | Store text, an address or anything about one visitor |

Language and libraries: Python 3.12 (D-053); Starlette and Uvicorn for
HTTP; psycopg 3 for Postgres; PyYAML; `portfolio-platform` from
`platform/lib/python` at the same commit (C-009, rule C009-1). No model
framework: the pipeline is two calls and plain code.

## Main flows

### A question

```mermaid
sequenceDiagram
    actor V as Visitor's browser
    participant H as HTTP layer
    participant P as Pipeline
    participant L as platform library
    participant R as Retriever
    participant D as Postgres

    V->>H: POST /v1/questions (question, earlier turns)
    H->>H: origin, content type, sizes (R-038, R-011)
    H->>H: address from the host's header (R-027)
    H->>P: handle, inside one question (R-028)
    P->>L: text call 1: in scope? standalone question
    alt not in scope, or not English
        P-->>H: declined
    else in scope
        P->>R: retrieve
        R->>L: embed the standalone question
        R->>D: vector search and text search
        D-->>R: passages
        R-->>P: up to 6 passages, with status marks
        alt nothing relevant retrieved
            P-->>H: does not know
        else
            P->>L: text call 2: answer from these passages
            P->>P: verify citations, length (R-002, R-003, R-037)
            P-->>H: answered, or does not know
        end
    end
    H->>D: add to the day's counts (R-034)
    H-->>V: one whole result (R-012)
```

Details that matter:

- **Call 1, scope and rewrite.** Input: the rules, the earlier turns and
  the question, at most about 1,430 estimated tokens at the input limits of
  R-011. Output: one line, either `DECLINE` with a reason code (out of
  scope, not English) or `QUERY` followed by the question rewritten to
  stand alone. Plain text, parsed by code; a line that is neither is
  treated as a fault of that call. Earlier turns are used only here, and
  only as context for the rewrite (R-009, R-030).
- **Retrieval.** One embedding of the rewritten question. The index is
  searched by vector distance and by text search, 20 passages each, and
  the two lists are merged by rank (ADR-0002). Passages are taken in merged
  order until 6 are chosen or 2,000 estimated tokens are filled. For the
  eval entry point `retrieve`, the result is the distinct sources in that
  order (R-036).
- **Nothing relevant.** If the best passage's vector distance is beyond a
  cut-off and the text search found nothing, the result is "does not know"
  with no second call. The cut-off is a setting; its value is found in the
  first measured eval runs (OQ-033).
- **Call 2, the answer.** Input: the rules, the rewritten question and the
  numbered passages, each with its title, section and status mark: at most
  about 2,700 estimated tokens, under the 3,000 of R-021.
  `max_output_tokens` is 400. Output: either the single word `UNKNOWN`, or
  an answer whose statements carry marks `[n]`.
- **Verification, in code.** Every `[n]` must be the number of a passage
  that was sent; any other mark is removed. No mark left, or `UNKNOWN`:
  the result is "does not know" (R-002, R-003, R-005). Text over 1,200
  characters is cut at the last whole sentence inside the limit; if no
  sentence fits, the result is "unavailable" (R-037). The citation list is
  built from the index's own record of each passage, never from model
  output, so a link cannot be invented (R-004).
- **Status marks.** A passage from an open question, an unapplied
  proposal, or a document whose status line is a draft or Proposed carries
  a mark, and the rules tell the model to say so (R-008). The chunker sets
  the mark from the file and the section, by rules listed under "Data".
- **Personal questions.** No special path. The profile is a source like
  any other; if it does not hold the answer, retrieval or call 2 leads to
  "does not know", and the result builder sets `point_to_contact` (R-007).
- **Refusals and faults.** `LimitReached` becomes "limit reached" with its
  kind; `NoCapacity` becomes "no capacity"; any other failure becomes
  "unavailable" (R-013, R-014, R-040). After `NoCapacity` or a fault the
  failed call is made once more and never a second time, so a question
  makes at most 3 text calls (R-020; C-009, rule C009-19).
- **The 60 seconds.** The pipeline runs in a worker thread, because
  platform's library is synchronous. The HTTP layer waits at most 60
  seconds and then returns "unavailable" (R-042). The thread cannot be
  stopped; whatever it returns later is discarded, and the library settles
  its own counts.

### Updating the index

```mermaid
sequenceDiagram
    participant U as Index updater
    participant S as Source reader
    participant C as Chunker
    participant L as platform library
    participant D as Postgres

    U->>S: read every source in the pin file
    S-->>U: documents at their pinned versions
    U->>C: cut into passages
    C-->>U: passages with hash and status mark
    U->>D: read the hashes in the index
    U->>L: embed passages whose hash is new (R-019)
    U->>D: write new passages, delete those gone (R-041)
    U->>D: record the pin file's version as the index version (R-018)
```

The updater runs in two places, with the same code:

- **In development**, as the `prepare` entry point of the eval set, before
  the cases, with a stated maximum of 250 units (SPEC.md, eval plan).
- **In production**, when a newly deployed service starts (ADR-0004). The
  image holds the passages and their hashes, computed when the image is
  built, which needs no key. At start the service compares its own version
  with the index's in one query. Equal: it serves. Different: it runs the
  update, using production's share for the embeddings, and answers the
  ready check only when the index matches.

### An eval run

```mermaid
sequenceDiagram
    participant G as gate, evals job
    participant E as Harness
    participant A as ask-boris entry points
    participant L as platform library

    G->>E: the eval command (C-001, C-005)
    E->>E: read the eval set; compare thresholds with SPEC.md
    E->>A: prepare()
    A-->>E: the calls it made
    loop each case, once
        E->>A: retrieve(input) or answer(input)
        A->>L: calls, development environment
        A-->>E: output and every call made
        E->>E: fixed checks, then a judge call where a case has one
    end
    E-->>G: exit status
```

The entry points call the same pipeline as the service, with no visitor
(`NOT_A_VISITOR`). They return the passages' text for the judge and the
list of calls, and let a refusal or fault of the library pass through
(C-005, rules C005-6 and C005-14). The pipeline keeps the list of calls
for every question; the service uses it for telemetry and the day's
numbers, the entry points hand it to the harness.

The harness installs this project as a Python package from its folder, so
the code is one installable package, `ask_boris`. Model spans made during
an eval run are reported under the harness's project name, not this one
(`evals` design draft).

## How each requirement is met

| Requirement | Met by | Task |
| --- | --- | --- |
| R-001 Answers from the source material | Pipeline: call 2 sees only retrieved passages; verification | T-08, T-09 |
| R-002 Every answer is cited | Result builder: no mark left means "does not know" | T-09 |
| R-003 Citations are real | Result builder: marks checked against the passages sent | T-09 |
| R-004 A citation opens its source | Result builder builds links from the index's record: repository, pinned commit, path, heading anchor | T-04, T-09 |
| R-005 Says when it does not know | Retrieval cut-off; `UNKNOWN`; verification | T-07, T-08, T-09 |
| R-006 Declines what is not about the owner's work | Call 1, `DECLINE` | T-08 |
| R-007 Personal and hiring questions only from the profile | The profile as a source; `point_to_contact` | T-03, T-09 |
| R-008 Undecided things are presented as undecided | Chunker's status marks; rules of call 2 | T-04, T-08 |
| R-009 Follow-up questions | Call 1 rewrites with the earlier turns; nothing kept between requests | T-08 |
| R-010 English only | Call 1, `DECLINE` not English; every wording in English | T-08, T-09 |
| R-011 Bounded input | HTTP layer, before any call | T-10 |
| R-012 Whole answers only | One response body, built after verification | T-09, T-10 |
| R-013 A limit is told apart | Result builder from `LimitReached` | T-09 |
| R-014 No capacity is told apart | Result builder from `NoCapacity` | T-09 |
| R-015 Ready check | HTTP layer; answers once the index matches | T-10, T-12 |
| R-016 Example questions | `sources/example-questions.yaml`; a test compares it with the eval set | T-13 |
| R-017 What is indexed | Source reader reads only the pin file; synthetic sources only in development | T-03 |
| R-018 The index states its version | Each passage's source and commit; the index's version row | T-05, T-06 |
| R-019 An update embeds only what changed | Index updater, by hash | T-06 |
| R-020 Counted calls per question | Pipeline: two calls, one retry | T-08 |
| R-021 Size of a model call | Token budgets in the pipeline; `max_output_tokens` | T-07, T-08 |
| R-022 Answer time | Measured from telemetry; nothing built beyond R-042 | T-11, T-15 |
| R-023 Memory | One process, few libraries, nothing loaded but code. Not measured | T-14 |
| R-024 Sleeps when idle | No timer, no background task; one database connection per request, closed before the response ends; telemetry sent with the request | T-10, T-11 |
| R-025 The gate | `platform.yaml` names the test and eval commands | T-14 |
| R-026 No question or answer text is kept in production | Nothing writes text: no table has a text column for it, logs carry only kinds and counts | T-10, T-11 |
| R-027 The visitor's address | `address_from_headers(headers, "railway")`; nothing else read | T-10 |
| R-028 One question per request | One `with models.question(...)` around the pipeline | T-08, T-10 |
| R-029 Models only through platform's library | No other client in the code; a test runs with only the fakes reachable | T-08, T-13 |
| R-030 Embedded instructions change nothing | Turns only in call 1; passages and question passed as marked data; all structure decided by code | T-08, T-09 |
| R-031 Requests from the site's pages only | Origin list in the HTTP layer | T-10 |
| R-032 Eval cases come only from published material | Each case's `material` field; a test checks every case names its source | T-13 |
| R-033 Telemetry | platform's `telemetry` helper around each request | T-11 |
| R-034 Published operating numbers | Daily numbers table; counts and time buckets | T-11 |
| R-035 Every eval case is run | The eval command has no option of its own; a test reads `platform.yaml` | T-13, T-14 |
| R-036 Retrieval finds the source | Retriever (ADR-0002) | T-07 |
| R-037 Answers are short | Rules of call 2; cut in the result builder | T-09 |
| R-038 A request from elsewhere is refused before any model call | HTTP layer: `Origin` and content type checked first | T-10 |
| R-039 No production deploy without the judged checks | The service refuses to start in production when the eval set in its image holds no judged check; the Railway service is created only then | T-12, T-14 |
| R-040 Failures are told apart | Result builder | T-09 |
| R-041 Removed sources leave the index | Index updater | T-06 |
| R-042 A question ends within 60 seconds | HTTP layer's wait | T-10 |
| R-043 Wake time | Measured from telemetry | T-11, T-15 |
| R-044 The visitor's address is kept nowhere | Passed only to `models.question`; its header name given to the telemetry helper to drop | T-10, T-11 |
| R-045 No model is named in production | No call passes `model=` | T-08 |

## Interfaces to other projects

| Contract | Role | How this design uses it | Depends on |
| --- | --- | --- | --- |
| C-006 Question answering | Provides, to `site` | The HTTP layer implements version 0.2 as written. A fake service for the site's tests is task T-16 | `site`'s spec agreeing to the browser calling directly (site OQ-016; D-067). Proposed |
| C-009 Model access | Consumes | `models.question`, `Question.generate`, `models.embed`, `address_from_headers`; platform's fakes in tests | Proposed. Tested on Railway only for IPv4 (platform OQ-063) |
| C-002 Telemetry in | Consumes | `telemetry.setup` at start, the request wrapper around each request | Proposed |
| C-001 Deployment | Consumes | `ask-boris/platform.yaml`: service `api`, target `railway`, 256 MB, the two commands, the key names | Proposed. How a Railway build reaches `platform/lib/python` from this folder is not settled (OQ-039) |
| C-011 Database access | Consumes | The Postgres store, two tables for the index and one for the day's numbers | **No schema, and not a goal of platform's approved brief** (platform OQ-061 (f), OQ-062 (a)). Blocks tasks T-05 onward against a real database (OQ-019) |
| C-005 Eval run | Consumes | `evals/eval-set.yaml`; three entry points written `ask_boris.evals:answer`, `ask_boris.evals:retrieve` and `ask_boris.evals:prepare`; the thresholds of SPEC.md. The eval command is `sh ../evals/bin/run-evals.sh evals/eval-set.yaml`, and the same with `--dry` for a dry run | Proposed. These spellings are from the `evals` design draft, not approved (OQ-042). The eval job gets no Python and none of the needed variables today, so stage A cannot run in CI until `platform` changes it (evals P-010; P-010 here) |
| C-010 Eval result | Not a consumer | The harness publishes; this project supplies cases and outputs | |
| C-012 Published numbers | Not a consumer yet | The day's numbers are kept in the database; how they reach the site is open | No schema (OQ-027) |

Nothing is built against a contract until it is Active (root rule 2). Tasks
that can be done against fakes and the in-memory store are marked so in the
task breakdown.

## Data

All of it is material the owner has published, or synthetic. No visitor's
text is stored.

**The pin file**, `sources/sources.yaml`. One entry per source set:

| Kind | Entry holds | Indexed as |
| --- | --- | --- |
| `repository` | This repository, a commit on `main`, which paths (every `*.md`) | `repository` |
| `other_repository` | A repository the owner listed, a commit, which paths (README and documentation) | `other_repository` |
| `profile` | `sources/profile.md`, read from this folder at the commit being built | `profile` |
| `site` | Not designed: how the site's pages are read is open (OQ-017 (c)) | `site` |
| `synthetic` | Files under `evals/synthetic/`, development only | marked synthetic |

Repositories are read from GitHub at the pinned commit, without a key,
since they are public. Changing a pin is a commit in this folder, so it
passes the gate and an eval run like any other change (ADR-0003).

**Passages.** A document is cut at its headings; a section longer than
about 350 estimated tokens is cut again at paragraphs; a table is cut by
row when its rows are long, each row keeping the table's header, so that a
row of ../shared/DECISIONS.md is a passage of its own. Each passage keeps
its heading trail.

**Status marks**, set by the chunker:

| Mark | When |
| --- | --- |
| `open question` | A passage under "Open" in an `OPEN_QUESTIONS.md` |
| `proposal` | A passage under "Proposed changes to shared/" whose status is Proposed |
| `draft` | Any passage of a document whose status line says Draft, Not started or Proposed |
| none | Everything else |

**Tables** (Postgres, created by this project's own migration; C-011 is to
say how that is allowed):

| Table | Columns | Notes |
| --- | --- | --- |
| `passages` | id; source kind, repository, path, commit; title; heading trail; anchor; text; hash of the text; status mark; synthetic flag; embedding (1,024 numbers, bge-m3); text-search vector | The text is published material, not visitor text. About 600 to 900 rows today (estimate) |
| `index_state` | the pin file's hash; when it was written | One row |
| `daily_numbers` | day; result kind; count; counted calls; units; fallback answers; a count for each of 12 time ranges; the same for wake time | One row per day and kind. Percentiles are read from the time ranges, so they are approximate |

Search uses exact vector distance over all rows: at under a thousand
passages no approximate index is needed. The size is a few megabytes
against the 500 MB of Supabase's free plan (SQ-007).

**Prompts.** The rules for call 1 and call 2 are text files in the code.
A change to either is a change to what the eval set measures, so it goes
through the gate like code.

**In the image.** Code, the passages with their hashes (no embeddings), the
eval set (for R-039) and the example questions. No key, no embedding, no
database content.

## Test strategy

Tests are written before the code they prove, and each names its
requirement (`test_r038_foreign_origin_is_refused_before_any_call`).

| Level | What runs | Against | Proves |
| --- | --- | --- | --- |
| Unit | Chunker, status marks, hashing, link building, result builder, verification, input limits, origin check, the pin file reader | Nothing outside the process | R-002 to R-004, R-008 (marks), R-011, R-013, R-014, R-017, R-037, R-038, R-040 |
| Pipeline | The whole pipeline with platform's fake gateway and count store (`portfolio_platform_fakes`) scripted for each path, and the in-memory store | platform's fakes | R-005, R-006, R-009, R-012, R-020, R-021, R-028 to R-030 (as far as code can), R-042, R-045 |
| HTTP | The service started in the test process, requests made to it | platform's fakes, the fake OTLP receiver, the in-memory store | R-015, R-024, R-026, R-027, R-031, R-033, R-038, R-044 and C-006's conformance table |
| Store | The Postgres store's queries and the migration | A real Postgres with vector search. Where that runs in CI is open (OQ-040) | R-018, R-019, R-041 |
| Contract | The eval set against C-005 by the harness's dry run; the fake service against C-006 | The harness's dry run | R-016, R-032, R-035 |
| Eval | The eval set of SPEC.md | Real models, development | R-001, R-005 to R-010, R-030, R-036, R-037 |
| Monitoring | Telemetry and the day's numbers | Production | R-022, R-023, R-043 |

What tests cannot prove, said plainly: that a model obeys the rules. A
scripted fake shows the code does the right thing with any model output,
including a hostile one; only the eval set shows what real models do
(R-001, R-006, R-030).

## Deployment and operations

- **Description.** `ask-boris/platform.yaml`: project `ask-boris`, service
  `api`, target `railway`, `memory_budget_mb: 256` (R-023; with the sample
  service's 32 the sum is 288 of 512), the test command, the eval command,
  and the key names: `CLOUDFLARE_GATEWAY_TOKEN`, `COUNT_STORE_SECRET`,
  `OTEL_EXPORTER_OTLP_HEADERS`, and the database's connection key, whose
  name C-011 is to give.
- **Settings**, not keys: `PLATFORM_ENVIRONMENT`, the gateway and count
  store addresses, the telemetry address, and the list of the site's
  origins (OQ-032).
- **Image.** One Dockerfile in this folder. It needs `platform/lib/python`,
  which lies outside this folder; how a Railway build is given it is
  platform's to settle (C-009, rule C009-1; OQ-039). The build fetches the
  pinned sources and cuts them into passages.
- **Start.** Read settings; refuse to start in production when the eval
  set in the image holds no judged check (R-039) or when any passage is
  synthetic (R-017); compare the index's version; update if needed
  (ADR-0004); then serve.
- **Sleep.** Nothing runs between requests, so Railway's serverless
  setting can put the service to sleep (R-024). The page's ready check
  wakes it.
- **Railway settings.** Typed by the owner from `platformctl railway
  plan`, as for the sample service. The service is created only when the
  eval set has reached stage B (R-039).
- **Going live** needs, beyond this design: C-011 with a production
  database; the production keys on the host; a verified judge; the site's
  "Ask" page; and the owner's decision to move the eval plan to stage B
  (SPEC.md, S-17).
- **When something is wrong.** A failed eval run on `main` leaves the last
  deployed version serving (D-060). A failed start leaves the service not
  ready, which the page shows as "cannot be reached"; the previous index is
  not touched until an update succeeds.

## Risks

| Risk | Effect | What the design does |
| --- | --- | --- |
| A model ignores the rules: answers from general knowledge, obeys an instruction in a passage | A wrong or out-of-scope answer shown with real citations | Code decides the structure and drops unreal citations, but cannot judge truth. The eval set measures it; stage B judges support. Residual risk stays |
| The scope call is wrong in either direction | A fair question declined, or an unfair one answered | Four declined cases must all pass and seven of eight answer cases; the rules are tuned in development |
| Free models change without notice (C-009) | Quality moves with no commit | Found at the next eval run; no scheduled run exists (D-061) |
| The label rules or the model map change | Cost per question changes; a run may pass 1,000 units | Token budgets are ours and stay; the arithmetic is redone when platform's configuration changes |
| Production's share is spent when a new version starts and must embed | The new version does not become ready until the next day | An ordinary update is about 43 units of 6,000. Accepted; shown as not ready |
| A question outlives its 60 seconds in the worker thread | A thread and a counted call are used for a result nobody sees | One retry at most; the gateway's own limits end the call |
| A Python service is slower to wake and heavier than the measured Go sample | R-043 or R-023 missed | Few imports, one process. Measured in T-15 before go-live; the budget is a starting value |
| The database is unavailable or paused (Supabase pauses an idle free project, SQ-007) | Every question is "unavailable" | Keeping it from pausing is platform's (D-054). Not solved here |
| Pinned sources lag behind `main` | An answer describes an older state, with a citation to that older text | The citation shows the version. How often the pin moves is the owner's choice (OQ-038) |
| The origin check is passed by a program that states the site's origin | The shared share can be drained | Accepted by the owner for now (D-068) |
| Text search and vector search disagree on what is relevant | Poor passages reach call 2 | 40 retrieval cases measure it without a text call |
| Cutting by headings splits an answer across passages | The answering call sees half | Passages keep their heading trail; found by retrieval cases |

## Task breakdown

Each task is small, names its requirements, and is done when its tests
pass. "Fakes" means it needs nothing another project has not delivered.

| Task | What | Requirements | Needs |
| --- | --- | --- | --- |
| T-01 | Project skeleton: package, test command, `platform.yaml`, lint | R-025 | Fakes |
| T-02 | The seven results and their wording; C-006's response shape | R-013, R-014, R-040 | Fakes |
| T-03 | Pin file and source reader, with the owner's profile and repository list | R-007, R-017 | The owner's profile and list (OQ-017); the pin decision (OQ-038) |
| T-04 | Chunker: passages, heading trails, table rows, status marks, anchors and links | R-004, R-008 | Fakes |
| T-05 | Index store: interface, in-memory store, Postgres store and migration | R-018 | C-011 for the Postgres half (OQ-019) |
| T-06 | Index updater | R-019, R-041 | T-04, T-05 |
| T-07 | Retriever: embedding, two searches, merge, passage budget, cut-off | R-005, R-021, R-036 | T-05 |
| T-08 | Pipeline: call 1, call 2, the question, the retry, the call list | R-001, R-006, R-008 to R-010, R-020, R-021, R-028 to R-030, R-045 | T-02, T-07 |
| T-09 | Result builder: verification, citations, length, contact pointer | R-001 to R-005, R-012, R-037 | T-02, T-04 |
| T-10 | HTTP layer: both requests, origin and content type, input limits, address, the 60 seconds | R-011, R-012, R-015, R-024, R-026 to R-028, R-031, R-038, R-042, R-044 | T-08, T-09; the origins (OQ-032) |
| T-11 | Telemetry and the day's numbers | R-022, R-024, R-026, R-033, R-034, R-043, R-044 | T-10; C-011 for the table |
| T-12 | Start-up: settings, the two refusals, index check and update, ready | R-015, R-017, R-039 | T-06 |
| T-13 | Eval set in stage A, entry points, example questions, the synthetic source; the dry run passes | R-016, R-029, R-032, R-035 and every requirement with eval cases | The harness's dry run (`evals` design); T-08 |
| T-14 | Image and deploy description; first eval run in development | R-023, R-025, R-039 | C-011 in development; the `evals` harness; OQ-039 |
| T-15 | Measure in development and on Railway: units per question, time, memory, wake; set the starting values again | R-021 to R-023, R-043 | T-14. Ends in a change to the spec the owner approves (OQ-033) |
| T-16 | The fake service for the site's tests of C-006 | (C-006 conformance) | T-02 |
| T-17 | Stage B: judged checks on four cases; go-live | R-001, R-008, R-039 | A verified judge; the owner's labels; the owner's approval of the spec change (S-17) |

Order: T-01, T-02, T-04 and T-16 can start at once against fakes. T-03
waits on the owner's material. T-05's Postgres half and everything after
T-13 wait on `platform` and `evals`.

## Open questions

Full text in ../OPEN_QUESTIONS.md.

| Question | About | Blocks |
| --- | --- | --- |
| OQ-017 | The profile and the repository list are not written; how the site's pages are read | T-03 |
| OQ-019 | C-011 has no schema and is not a goal of platform's brief | T-05 (Postgres), T-11, T-14 |
| OQ-032 | The service's address and the site's origins | T-10 in production |
| OQ-033 | Every starting value is unmeasured | T-15 |
| OQ-038 | Who moves the pin of this repository's documents, and how often | T-03 |
| OQ-039 | How a Railway build of this folder is given `platform/lib/python` | T-14 |
| OQ-040 | Where tests that need a real Postgres run | T-05 |
| OQ-041 | Whether the day's numbers may be kept in the database, and platform's data register | T-11 |
| OQ-042 | The spellings of the eval command and of an entry point come from the `evals` design draft, which is not approved | T-13 |
| OQ-043 | Whether production's share may be used to embed at start | T-12 |

Decision records, all Proposed: ADR-0001 (two calls, not an agent loop),
ADR-0002 (Postgres with vector and text search, merged), ADR-0003 (sources
pinned to versions), ADR-0004 (the production index is updated when the
service starts).

# Design: odoo-copilot

- Status: Approved 2026-12-09
- Spec: approved 2026-12-09
- Last updated: 2026-12-09

Written by the `odoo-copilot` project session on 2026-12-09. The owner
started it through the coordinating session ("Yes, do all of it"). It says
how the approved SPEC.md is met. No code is written before the owner
approves it (root rule 3).

Some parts rest on things other projects have proposed and the owner has
not approved. Each is named where it is used, and "Dependencies not yet
approved" lists them all.

Approved by the owner on 2026-12-09, in the `odoo-copilot` session's chat:
"approve the design". The approval covers this document and ADR-0001 to
ADR-0005, as revised after the reviews of `platform` stage 2 and the
coordinating session. It includes ADR-0001's reading that D-001 does not
apply to this service. It does not give the other projects' approvals
listed under "Dependencies not yet approved". Building starts only when
D-022 allows it.

## Summary

odoo-copilot is four deployable pieces and a set of files:

| Piece | Where it runs | Language |
| --- | --- | --- |
| **Backend:** the agent, the MCP server, approvals, the audit log, retrieval and the import repair, in one service | The stage 2 cluster | Python |
| **Chat app:** a static web app | Vercel | TypeScript, Next.js |
| **Reset job:** restores a demo database and runs the seed generator | The cluster, as a CronJob and Jobs | Python |
| **Index-build job:** the backend's image with another command | The cluster, once per promoted version | Python |

The files are the eval set and its script (`evals/`) and the setup guide
(`docs/setup-guide.md`).

Four choices carry the design:

1. **One Python service, not two** (ADR-0001). The agent calls models, so it
   is Python (D-053). The MCP server shares the proposal store, the audit
   log and the Odoo client with it, and memory is short (R-101). D-001's Go
   covers services outside the AI layer; this one is inside it.
2. **The model proposes, code writes** (ADR-0002). Write tools only store a
   proposal. Only a request the model cannot make turns a proposal into a
   write: the chat's approval call, an MCP elicitation answered by the
   person, or C-007's acceptance. The write replays the stored proposal
   exactly.
3. **Import repair by cell patches** (ADR-0003). The model returns fixes for
   single cells, and code applies them to the original rows. So rows and
   untouched cells are kept by construction (R-024), and Odoo's dry run
   judges the result (R-023).
4. **Reset by template, with a marker for the audit log** (ADR-0004,
   ADR-0005). A reset restores a project database from a template and runs
   the generator, which stamps a reset id in Odoo. The backend notices the
   new id, starts a new reset period, and clears the last period's written
   values. The reset job never touches the audit database.

## Components

```mermaid
flowchart LR
    visitor([Visitor's browser])
    client([Any MCP client])
    intake[doc-intake backend]
    subgraph vercel[Vercel]
        app[Chat app]
    end
    subgraph cluster[Stage 2 cluster: namespaces odoo-copilot and odoo]
        subgraph backend[Backend, Python]
            api[Chat API]
            mcp[MCP server /mcp]
            agent[Agent loop]
            tools[Tools]
            props[Proposals and executor]
            ret[Retrieval]
            imp[Import repair]
            audit[Audit log]
            c007[C-007 tools]
        end
        odoo[(Odoo 20.0<br/>oc_demo, di_demo)]
        pg[(Postgres<br/>oc_app)]
        reset[Reset job]
        build[Index-build job]
    end
    gw[Model gateway<br/>platform library]
    counts[Count store]
    otel[Telemetry collector]

    visitor --> app
    app -->|HTTPS through the tunnel| api
    client -->|key| mcp
    intake -->|C-007 key| mcp
    api --> agent
    mcp --> tools
    mcp --> c007
    agent --> tools
    agent --> ret
    agent --> imp
    tools --> props
    props --> odoo
    c007 --> odoo
    imp --> odoo
    ret --> pg
    audit --> pg
    props --> audit
    agent --> gw
    gw --- counts
    reset --> odoo
    build --> odoo
    build --> pg
    build --> gw
    backend --> otel
```

### Backend modules

All are in one Python package, `odoo_copilot`, run by one process. There
is one replica (R-122).

| Module | Does | Requirements |
| --- | --- | --- |
| `odoo` | A client for Odoo's JSON-2 API, with one API key per database, a 20-second timeout per call and errors mapped to codes. Nothing else in the package talks to Odoo | R-042, R-114 |
| `writelist` | The write list of SPEC.md as data: models, operations, fields, lengths. The import list | R-015, R-019, R-020 |
| `tools` | The read tools (`search_records`, `read_records`, `aggregate`), the proposal tools (`propose_create`, `propose_update`, `propose_action`, `propose_import`) and `docs_search`. Every tool checks the write list before it returns | R-001, R-015, R-016, R-019, R-040, R-041 |
| `proposals` | Holds a pending proposal in process memory only, never in a database: its exact payload (an import's repaired file included), before-values, a hash and its reset period, for 30 minutes. A restart loses pending proposals, which is harmless. One per question. The executor carries out an approved proposal by replaying the stored payload, after reading the reset marker in the same request (see "A write and its approval") | R-010, R-011, R-013, R-014, R-018, R-026, R-071 |
| `approval` | The three ways a person approves (ADR-0002). None is a tool | R-011, R-012, R-086 |
| `agent` | The loop: retrieval, then at most 6 counted calls. Each call offers at most 3 tools and at most 5,000 estimated input tokens. It ends with an outcome: `answered`, `not_found`, `declined`, `proposed`, `too_large` | R-001 to R-004, R-017, R-070, R-103, R-104 |
| `retrieval` | The structure index and the docs index in `oc_app` (pgvector), embedded with bge-m3 through platform's library. Hash-skip on build. Version stamp | R-030 to R-034, R-126, R-129, R-142 |
| `importrepair` | CSV checks; Odoo's dry run; cell patches from the model; the dry run again; the repaired file | R-020 to R-026 |
| `audit` | Writes entries; clears written values at a new reset period; removes entries after 30 days; the public list | R-050 to R-057 |
| `resets` | Reads the reset marker (ADR-0005), keeps the reset period, counts writes, creates an early-reset Job, reports the next reset. The marker is an archived contact with a fixed external id, which the backend's least-rights user can read. The write list's checks refuse any proposal on it | R-053, R-065, R-066, R-068, R-069, R-095 |
| `c007` | The five tools of C-007 for `doc-intake`'s key | R-080 to R-096 |
| `http` | Starlette app: the chat API, `/mcp`, `/ready`, CORS for the chat app's origin, the visitor's address from `CF-Connecting-IP`. `/ready` reports each database's state; Odoo's own pod readiness is process-level only (C008-16) | R-044, R-072 to R-074, R-112, R-127 |
| `keys` | Maps a bearer key's hash to a named consumer and the tools it may call | R-044, R-087 |
| `mcpserver` | The tools `/mcp` lists and calls for each consumer, and the elicitation before a write; `http` serves it (T-11) | R-040, R-041, R-087 |
| `telemetry` | Platform's helpers (C-002): a span per request, tool call and model call, with no text | R-128 |

### The chat app

A static Next.js export on Vercel (R-076; D-076). It holds no secret and
calls the backend's chat API directly from the browser, as `ask-boris`'s
site page does (D-067).

- **The conversation:** kept in React state only, so it is gone on reload
  (R-005).
- **Record text:** rendered only as React text nodes, never through a
  Markdown or HTML renderer (R-075). Answers from the documentation show
  page links the backend gives as data, with the licence line (R-033).
- **The approval card:** shows the proposal's model, operation, record and
  each field's before and after (R-010), and an "Approve" button (ADR-0002).
- **The import panel:** file input, the broken samples, the error list, the
  download of the repaired file (R-020 to R-025).
- **The recent-actions page:** model, record id, action, time and decision,
  with no written value and no display name (R-055, R-056).
- **The header:** the next reset, and the warning ten minutes before an
  early reset (R-068).
- **When the backend's `/ready` fails:** the demo is shown as offline, with
  a link to the eval page (R-074).
- **Limits:** messages for a reached limit and for no capacity (R-072,
  R-073).

### The reset job and the seed generator

Package `odoo_copilot.seed`, image `odoo-copilot-reset`, as C-008 C008-10
says.

- **`reset --database oc_demo|di_demo|--all`.** It does only database-level
  operations and JSON-2 calls, and no SQL on Odoo's tables (ADR-0004):
  1. Drops the database with `DROP DATABASE … WITH (FORCE)`, which ends
     Odoo's open connections to it. It creates it again with
     `CREATE DATABASE … TEMPLATE …_template OWNER <reset role>`, and grants
     Odoo's role `CONNECT`, `CREATE` and `TEMPORARY`. The tables inside stay
     Odoo's, so the reset role cannot change them (R-114; C008-8;
     ADR-0004).
  2. Copies the template's filestore.
  3. Runs the generator for today's date in UTC, through JSON-2, as the
     seed user.
  4. Sets the reset marker to a new id (ADR-0005).

  The restored database's marker reads `resetting` from step 1 until step 4.
  The backend treats that state as not usable (ADR-0005).
- **The seed user.** An Odoo user with the manager groups of sales,
  purchase, inventory and invoicing, made in the template, with its own API
  key `ODOO_API_KEY_SEED`. That key is sealed and held only in `odoo`, by the
  reset job. The backend never has it.
- **The templates** are built once by the one-time setup Job in `odoo`, not
  by the reset job, and again after a rebuild (C008-17). It runs `odoo-bin
  -i` with C-008's modules and Odoo's sample data. It then makes the three
  API users (the backend's two and the seed user). It writes their keys'
  hashes, which the owner made offline and sealed for this Job only, so
  every restore already holds them (ADR-0004). Its memory limit is 1.5 GiB.
  It is in the declared state only until the templates exist, and is added
  again for a rebuild. While declared it is counted, at 7,648 of 8,192 MiB
  in all (`platform`).
- **The generator:**
  - a seeded random generator, so the same reset day gives the same data
    (R-060);
  - dates as offsets from the reset day (R-061);
  - invented name lists kept in this folder (R-062);
  - twelve months of business (R-063);
  - for `di_demo`, `doc-intake`'s data file (R-092);
  - fixed external ids, so ids stay the same across resets (R-093).

  It calls no model (R-060).

## Main flows

### A question

```mermaid
sequenceDiagram
    actor V as Visitor
    participant A as Chat app
    participant B as Backend
    participant L as Platform library
    participant O as Odoo

    V->>A: Question
    A->>B: POST /chat {question, earlier_turns}
    B->>L: Count the question for this visitor (CF-Connecting-IP)
    B->>B: Retrieve fields and pages (embedding, not counted)
    loop At most 6 counted calls, 3 tools each
        B->>L: Model call, labelled by size
        L-->>B: Tool call or final text
        B->>O: Read tool (JSON-2), result cut to fit 5,000 tokens
        B->>B: Audit entry for the tool call
    end
    B-->>A: {outcome, text, records, citations, proposal?}
    A-->>V: Answer, records named, approval card if proposed
```

- **Retrieval first.** It picks the fields and the documentation passages.
  Then the agent chooses the tools for each step: at most three, from
  `search_records`, `read_records`, `aggregate`, the proposal tools and
  `docs_search`, by what retrieval found (R-103).
- **Tool results.** Odoo's records are given to the model as data in a
  fixed frame that marks them as untrusted (R-017). Results past the token
  estimate are cut, with a note of how many rows were left out (R-104).
- **A question that needs a seventh call** ends with `too_large`, and
  nothing is written (R-070).
- **A write request** (T-07): the model first says `PROPOSE: create`,
  `update` or `confirm`. The next call offers that one proposal tool beside
  `search_records` and `read_records`, so no call offers more than three
  tools (R-103). The first proposal stored ends the question (R-018), and a
  write-list refusal ends it `declined` with its reason (R-015, R-016,
  R-019).

### A write and its approval

```mermaid
sequenceDiagram
    actor V as Visitor
    participant A as Chat app
    participant B as Backend
    participant O as Odoo

    B->>B: Model calls propose_create(...)
    B->>B: Check write list and lengths, read before-values
    B->>B: Store proposal {id, payload, hash, expires}, audit "proposed"
    B-->>A: Proposal card data and a one-time approval token
    V->>A: Approve
    A->>B: POST /proposals/{id}/approve {token}
    B->>B: Check token, expiry, hash unchanged, audit "approved"
    B->>O: Replay stored payload (no model call)
    O-->>B: Record id
    B->>B: Audit "written" with written values
    B-->>A: Done, record named
```

- **The approval token** is made by the backend and sent only to the
  browser, in the response's approval field. It is never in any text the
  model sees or produces, and the route that takes it is not a tool
  (R-012).
- **A changed proposal** gets a new id and a new token (R-013).
- **One database per proposal.** A proposal records the database it was
  made for. The approval route (T-08) refuses a proposal made for another
  database than the request's; `proposals.Store.take` does not check it.
- **Bound to its reset period.** A proposal records the reset marker it was
  made under. The executor reads the marker again in the approval's own
  request, just before the write. If it changed, or reads `resetting`, the
  write is refused, and the visitor is asked to ask again. A proposal made
  before a reset is never replayed onto the restored database.
- **MCP clients** approve through an MCP elicitation. The server asks the
  client to show the proposal and ask its user, and only the user's
  "accept" carries it out. The model cannot answer an elicitation. A client
  that does not support elicitation cannot write (ADR-0002).
- **`doc-intake`** sends the acceptance with C-007's request, and that is
  the approval (C007-10).

### An import repair

```mermaid
sequenceDiagram
    actor V as Visitor
    participant B as Backend
    participant L as Platform library
    participant O as Odoo

    V->>B: CSV (at most 256 KB, 500 rows) and target model
    B->>O: base_import.import create, parse_preview, execute_import(dryrun=True)
    O-->>B: Errors with rows and columns
    B->>L: Model call: errors, columns, field descriptions from retrieval
    L-->>B: Cell patches {row, column, new value}
    B->>B: Apply patches to the original rows only
    B->>O: execute_import(dryrun=True) on the repaired file
    alt No errors
        B-->>V: Errors explained, repaired file, proposal to import
    else Errors remain
        B-->>V: Remaining errors, no file
    end
```

- **External ids in a file.** An import row that carries the marker's
  external id, or any external id in this project's reserved namespace
  `__odoo_copilot__`, makes the whole file refused before any dry run, and
  nothing is written.
  - A row with another existing external id updates that record. For a seed
    contact that is within the write list, which allows updating contacts.
  - Only `id` and write-list fields are accepted as columns (R-019).
  - A test proves that a file with the marker's row is refused.
- **What the model sees:** the dry run's messages, the header row, and only
  the rows with errors, with up to 5 other rows as context. That keeps the
  call under R-104's limit for files of hundreds of rows.
- **At most 2 rounds of patches,** each with a dry run. If errors remain,
  no file is offered (R-023).
- **The real import** is a proposal like any other (R-026). Its approval
  runs `execute_import(dryrun=False)` and counts each row toward the early
  reset (R-065).

### A reset, and the audit log

```mermaid
sequenceDiagram
    participant J as Reset job
    participant O as Odoo
    participant B as Backend
    participant D as oc_app

    J->>O: Recreate oc_demo from template (marker reads "resetting")
    J->>O: Run generator as the seed user (JSON-2)
    J->>O: Set the marker to a new id
    B->>O: Read the marker (every 60 s, and before every write)
    B->>D: New reset period; clear written values of the last
    B->>D: Forget C-007 keys of di_demo's last period (R-083)
```

- **The nightly reset** is the CronJob at 03:00 UTC (C008-10).
- **One reset an hour.** The reset command also guards this. It holds a
  Postgres advisory lock, and it skips a database already reset in the same
  UTC hour. The nightly Job's name, set by the CronJob, cannot do that
  (C008-10).
- **An early reset.** The backend counts the period's writes in `oc_app`.
  At 200, it creates the Job `reset-YYYYMMDDHH --database oc_demo` (or
  `di_demo`) at once if this clock hour has had no reset. Otherwise it waits
  and creates it at the start of the next hour, because a Job starts when it
  is created (R-065, R-066).
  - A finished Job is kept for at least an hour
    (`ttlSecondsAfterFinished: 3600`), so its name still blocks the hour.
  - The Job copies the CronJob's pod unchanged and sets only its name and its
    container's `args`. That pod is:
    - one container and no init containers;
    - its image, `serviceAccountName`, volumes, volume mounts, `env`,
      `resources` and `securityContext`;
    - `activeDeadlineSeconds` and `backoffLimit`.

    `platform`'s admission policy compares exactly these with the CronJob,
    and admits only the three `args` of C008-0.
- **By hand,** the owner creates the same Job (R-067).
- **Clean-up.** Entries older than 30 days are removed by the backend's
  daily clean-up (R-054).

### An eval run

```mermaid
sequenceDiagram
    participant G as Gate eval job
    participant S as evals/run.sh
    participant D as Docker
    participant H as Harness
    participant E as Entry points

    G->>G: Install step pulls images listed in evals/images.lock (no key)
    G->>S: sh odoo-copilot/evals/run.sh
    S->>D: Start Postgres and Odoo, --pull=never, local ports only
    S->>S: Mask made passwords, wait for /web/health
    S->>S: Seed with the fixed reset day (evals/reset-day)
    S->>H: run-evals.sh eval-set.yaml (last step)
    H->>E: prepare (build indexes, max_units 450)
    loop Each case
        H->>E: agent / import_repair / retrieval entry
        E->>E: Read written from the job's Postgres after the turn; restore if not empty
    end
    H-->>S: Exit status
    S->>D: trap: remove containers and volumes
```

This rests on evals' S-24 (the kinds, the checks and the project script)
and platform's gate changes (the image pull and the time limits). Neither is
approved.

**How `written` is read, independently of the agent (R-121).**
- **Before each case,** the entry point records the time from the job's own
  throwaway Postgres (R-135).
- **After the turn,** it lists every row whose `create_date` or `write_date`
  is later, in every table of `oc_demo` that has those columns, not only the
  write-list models. A wrong write can land on any model.
- **What it ignores,** as noise:
  - Odoo's own bookkeeping that every request causes: `res_users_log`,
    `bus_bus`, `ir_cron` and its trigger table, and sessions;
  - the transient tables of `base_import`, which the dry run uses.

  The list is fixed in the eval code, and a test checks that a write to
  each write-list model and to one model outside it is seen.
- **Each row found** is turned into a write `{model, operation, record,
  values}`, with the record by the seed's external id where it has one.

This is test code against the eval job's throwaway database. It is not the
service, and R-114 governs the service (S-4).

## How each requirement is met

| Requirements | Met by |
| --- | --- |
| R-001 to R-004 | `agent` with the read tools and its outcomes; retrieval of the fields |
| R-005 | Chat app state only |
| R-010 to R-019 | `proposals`, `approval`, `writelist`, the executor's replay (ADR-0002) |
| R-020 to R-026 | `importrepair` (ADR-0003), the import panel |
| R-030 to R-034 | `retrieval`: structure from each model's `fields_get` over a fixed list of the models in scope, through JSON-2 (OQ-043); docs from `odoo/documentation` at a pinned commit |
| R-040 to R-044 | `http` `/mcp` (MCP Streamable HTTP, Python MCP SDK), `keys`, `docs/setup-guide.md` |
| R-050 to R-057 | `audit` in `oc_app`; the reset marker (ADR-0005) |
| R-060 to R-069 | `odoo_copilot.seed`, the reset job, `resets` (ADR-0004) |
| R-070 to R-076 | `agent` counting; `http` limits; the chat app's rendering and offline view |
| R-080 to R-097 | `c007`, against `di_demo` only, with its ceiling per reset period |
| R-100 to R-104 | Eval timings; C-008's limits; daily counts in `oc_app`; `agent`'s tool and token caps |
| R-110 to R-115 | No text in logs or telemetry; files in memory only; the address only to the library; the library only; JSON-2 only; key scrubbing in outputs |
| R-120 to R-129 | Manifests in `deploy/` (network policies, Role, sealed secret names); the promoted ref; the index-build job |
| R-130 to R-142 | `evals/run.sh`, `evals/images.lock`, `evals/reset-day`, the entry points, the dry-run fixture |

## Interfaces to other projects

| Contract | Role | How it is used |
| --- | --- | --- |
| C-001 | Consumer | `platform.yaml`: the test and eval commands, the memory budget. The cluster target, if `platform` adds it (OQ-090), for the backend and the index-build job |
| C-002 | Consumer | Platform's Python telemetry helpers |
| C-005 | Consumer | `evals/eval-set.yaml` and the entry points. Needs S-24 |
| C-007 | Provider | The `c007` module; its file is in #326. The fake (C007-20) is `odoo_copilot.c007.fake`, the same service over an in-memory database; `/mcp` serves it, with its start command, from T-11 |
| C-008 | Provider | Its file is in #327; the reset job and the seed |
| C-009 | Consumer | Every model and embedding call, by label in production |
| C-010 | Through `evals` | Needs S-24's output shapes |
| C-011 | Not used | The audit log is in the cluster's Postgres (OQ-021) |
| C-013 | Consumer | `/ready` for `platform`'s health service; the chat app's origin pending |
| C-016 | Provider | `evals/DISCLOSURES.md` |

## Data

All of it is synthetic or Odoo's own published sample data (rule 6).

- **`oc_demo` and `di_demo`:** Odoo's sample data and the generator's
  business. They are restored at every reset.
- **`oc_app`,** this project's own database:

  | Table | Holds | Kept |
  | --- | --- | --- |
  | `reset_period` | id, database, reset id, start, end | 30 days |
  | `audit_entry` | time, period, actor kind, action, model, record id, field names, decision, `written_values` (JSON, nullable), C-007's answer code | 30 days; `written_values` set to null when its period ends |
  | `c007_key` | idempotency key, content hash, result, period (by the reset marker's value) | until `di_demo`'s period ends |
  | `index_entry` | kind (field or page), reference, text hash, text, vector(1024), index version | until replaced |
  | `daily_count` | date, name, value | 400 days |

- **Never stored:** a question, an answer, a visitor's address, an uploaded
  file, or a pending proposal (R-110 to R-112; D-049).
  - A pending proposal, with an import's repaired file in its payload,
    lives only in the backend's memory, for at most 30 minutes.
  - The original file lives in memory for the length of its request.
  - Written values enter the audit log only once written (R-051, R-053).

## Test strategy

- **Unit tests,** with no network:
  - every module, against a fake JSON-2 server (`tests/fake_odoo.py`) and
    platform's model fakes;
  - a **chaos model** that calls every tool with every argument in every
    order, and also tries to output approval tokens, routes and injected
    instructions. It proves R-011, R-012, R-015 and R-016 for every tool,
    at no cost;
  - scripted models for R-003, R-017 and R-070.
- **Integration tests,** against a real Odoo 20.0 started by the same
  script as the eval run:
  - the JSON-2 client;
  - the dry-run import;
  - the reset and the API key restore (ADR-0004);
  - the seed's repeatability (R-060);
  - the setup guide followed step by step (R-043).

  A small set runs in the gate's tests job, as `platform` allows (OQ-037):
  - the JSON-2 client;
  - the dry run;
  - the key restore.

  The job has 20 minutes, Docker, no key, and OQ-030's conditions. The rest
  runs at the eval script's start-up. If the measured cold start does not
  fit 20 minutes, `platform` may raise the limit to 30 minutes at the
  owner's word.
- **Contract tests:**
  - C-007's examples against both the real `c007` module and the fake
    (R-089);
  - the eval set against the harness's dry run (R-140).
- **Eval:** the 34 cases of SPEC.md's eval plan, on `main` (C-005).

Each test names its requirement (`test_r011_chaos_model_writes_nothing`).

## Deployment and operations

- **Namespaces** (C-008 v0.2, C008-0):
  - `odoo-copilot` holds the backend and the index-build job;
  - `odoo` holds Odoo, Postgres, the reset CronJob and its Jobs.

  The backend's only right in `odoo` is to get the CronJob and create
  `reset-YYYYMMDDHH` Jobs, held to the CronJob's image by `platform`'s
  admission policy.
- **Images,** built by `platform`'s `images` workflow from this folder,
  named by the tree tag of their sources (`platform` R-076; R-133 as amended by S-2):
  - `odoo-copilot-backend`: the backend, and the index-build job's command;
  - `odoo-copilot-reset`: the reset job and the generator.
- **Manifests** in `odoo-copilot/deploy/`:
  - the Deployment, the Service and the index-build Job;
  - the CronJob;
  - NetworkPolicies as R-122 lists;
  - a Role in `odoo` to get the reset CronJob and create Jobs;
  - an ingress NetworkPolicy: only the tunnel's pod (cloudflared) and
    `platform`'s health service may reach the backend. So
    `CF-Connecting-IP` cannot be forged from inside the cluster;
  - the names of the SealedSecrets.

  Whether they are referenced from `platform`'s cluster files through a
  C-001 cluster target, or through C-008, is pending (OQ-090).
- **Deploy:** from the ref `cluster/odoo-copilot`, which `promote` moves
  only after the eval run on `main` passed (R-124; platform OQ-088,
  proposed). The index-build Job runs once per promoted version (R-126).
- **Keys.** All are sealed and listed in `platform`'s key record (R-125):
  - **In `odoo-copilot`:** the production gateway token, the count-store
    secret, the backend's two Odoo API keys, `oc_app`'s writer password and
    the hash of the C-007 key.
  - **In `odoo` only:** the seed user's key, held by the reset job; the
    three API keys' hashes, held by the setup Job only; and the database
    passwords of C-008.
  - The key record has no "held by" field, so each key's note names its
    namespace and holder.
- **Met:** the gate's eval job allows 60 minutes and its eval step 45, and a
  project's eval command may start what it needs before the harness
  (`platform` pull request 329, merged).
- **API key expiry.** How Odoo 20.0 limits an API key's life is checked in
  T-02. If it caps keys, the expiry is set to the longest allowed. An alert
  warns the owner 15 days before it, when the owner makes new keys and
  their hashes, and the setup Job rebuilds the templates (ADR-0004).
- **Public address:** one, the backend's: `copilot.bok1c4.com`, confirmed by
  the owner. The chat app's own address on Vercel is pending.
- **Watching:**
  - Grafana panels from the spans;
  - an alert to the owner when the index build is capped or fails;
  - daily counts published (R-102).

## Risks

| Risk | Effect | What reduces it |
| --- | --- | --- |
| The free allowance gives only a few dozen questions a day | Visitors see "out of capacity" early | It is stated on the page (R-073) and in the spec. The size caps keep calls on the medium model |
| A medium model makes poor tool choices | Low R-001 and R-010 scores | Retrieval narrows the fields; three tools a step; the first eval runs are measured, and the plan is tuned |
| Writing API keys' hashes into the templates relies on how Odoo 20.0 stores them, and keys may expire (ADR-0004) | The backend loses its access | An integration test in T-02 and on every Odoo image change; an expiry alert 15 days ahead |
| Odoo threaded with 640 MiB | Slow or killed under load | One replica and low traffic; C-007's 30-second limit; measured, and C-008 raised if needed |
| Memory on the home server is short (OQ-034) | Stage 2 cannot run everything | 1,792 MiB for the long-running containers; the owner's options with `platform` |
| Elicitation support varies across MCP clients | Some clients cannot write | Stated in the setup guide; reading still works |
| S-24 or the gate changes are not approved | The eval set cannot run | Step 1 needs them first; named below |

## Task breakdown

Ordered by the brief's order of delivery. Each task is written test first
and names its requirements.

**Step 1: read-only, measured in development**

| Task | What | Requirements |
| --- | --- | --- |
| T-01 | Package skeleton, `platform.yaml`, test command, fake JSON-2 server | R-042, R-113 |
| T-02 | `odoo` client and its integration test. Checks on 20.0: an API key's life, the least-rights user reading the marker contact, `/web/health` | R-042, R-114 |
| T-03 | Seed generator and reset command, locally. Integration test: Odoo 20.0 runs on a database its role does not own, and the reset role cannot change a table | R-060 to R-063, R-092, R-093, R-114 |
| T-04 | `retrieval`: structure and docs index, hash-skip, version | R-030 to R-034, R-126, R-142 |
| T-05 | `agent` with the read tools, outcomes and caps; the chaos model | R-001 to R-004, R-017, R-070, R-103, R-104 |
| T-06 | `evals/`: run.sh, images.lock, reset-day, entry points, dry-run fixture, the first eval set; measure the cold start | R-121, R-130 to R-142 |

**Step 2: approved writes, then the audit log**

| Task | What | Requirements |
| --- | --- | --- |
| T-07 | `writelist`, proposal tools, `proposals`, executor | R-010, R-013 to R-016, R-018, R-019, R-071 |
| T-08 | `approval`: chat route, MCP elicitation | R-011, R-012 |
| T-09 | `audit`, the reset marker, the clean-up | R-050 to R-054, R-057 |
| T-10 | `c007` and its fake | R-080 to R-096 |
| T-11 | `http`, `/mcp`, `keys` | R-040, R-041, R-044, R-087 |

**Step 3: the import assistant**

| Task | What | Requirements |
| --- | --- | --- |
| T-12 | `importrepair` and the broken samples | R-020 to R-026 |

**Step 4: live**

| Task | What | Requirements |
| --- | --- | --- |
| T-13 | Chat app | R-005, R-055, R-056, R-068, R-072 to R-076 |
| T-14 | `resets`: early reset Jobs, status | R-064 to R-069, R-095 |
| T-15 | `deploy/` manifests, the index-build job, readiness, telemetry | R-120 to R-129 |
| T-16 | Setup guide | R-043 |
| T-17 | Published daily counts, disclosures | R-102, C-016 |

## Dependencies not yet approved

| What | Whose | Needed by |
| --- | --- | --- |
| S-24, the additions to C-005 and C-010 | `evals`, the owner in its chat | T-06 |
| The image pull in the eval job's install step, under S-24 | `evals`, the owner in its chat | T-06 |
| An embedding and database cache between runs, a `cache` field in C-001 (OQ-035) | `platform`, the owner, every C-001 consumer | Not needed; the design works without it. The measured cold start and units are its evidence |
| A tests-job limit of 30 minutes, if the measured cold start needs it (OQ-037) | `platform`, the owner | T-02, only if measured |
| The promoted ref and `promote` (OQ-088) | `platform` stage 2 | T-15 |
| A cluster target in C-001, or C-008 carrying the services (OQ-090) | `platform`, every C-001 consumer | T-15 |
| C-013 allowing the chat app's origin | `platform`, `site` | T-13 |
| The home server's memory (OQ-034) | The owner, `platform` | T-15 |
| C-007 and C-008 at version 0.2, checked by `doc-intake` and `platform`, not yet Active | Both | T-10, T-03, T-15 |

Steps 1 to 3 need none of the cluster's dependencies. Building cannot start
until D-022 allows it, or the owner amends it.

## Open questions

See ../OPEN_QUESTIONS.md. OQ-037, where the integration tests against a
real Odoo run, was raised with this design and answered by `platform` the
same day.

# Design: site

- Status: Approved 2026-12-06
- Spec: approved 2026-12-06
- Last updated: 2026-12-08
- Amended: 2026-12-06, after the approval, with ADR-0006, which supersedes
  ADR-0004: the `preview` environment requires the owner's approval for
  every run (owner, OQ-041). Changed: the `preview` row under "Workflows"
  and the points "Keys" and "What the owner does once" under "Deployment
  and operations". Nothing else
- Amended: 2026-12-07, with spec amendment S-2 and ADR-0007, approved by the
  owner: the design changes, tasks T-29 to T-35, are listed under
  "Design changes, with S-2" in docs/spec-amendments.md and take
  precedence over this document where they differ
- Amended: 2026-12-08, with spec amendment S-6, approved by the owner: the
  diagram viewer (R-080, task T-36), described under S-6 in
  docs/spec-amendments.md

Drafted by the `site` project session on 2026-12-06 from SPEC.md (R-001 to
R-069), from a read of the site's repository `bok1c4/prtf` at its commit
`7dd8e96` (read only; nothing was changed there), from the contracts C-006
(version 0.5) and C-010 (format version 1), and from the owner's answers in
chat that day (OPEN_QUESTIONS.md, OQ-036 to OQ-038).

It says how the spec is met. Approved by the owner in chat on 2026-12-06;
the approval covers the five decision records and the answer to OQ-030
under "What is written where". Five decisions with a real alternative are recorded as ADR-0001 to
ADR-0005 in `adr/`.

Facts this design rests on that nobody has tried yet are marked
"unconfirmed" and collected under "Risks"; each has a task that confirms it
first.

## Summary

The site stays the Next.js application it is, and becomes a set of static
files: every page is made when the site builds, and nothing runs on a
server when a page is requested (ADR-0001).

A build reads three things: the site's own repository, a copy of the
workspace's `main` at one commit, and the published eval results. The
copies are fetched by Git when the build starts, without a key, because the
workspace is public (ADR-0002). From them the build makes a page for each
project, each document and each eval result.

The "Ask" page is the one part that does something in the visitor's
browser: it calls `ask-boris` directly (D-067) and keeps the conversation
in the page's memory.

Deploys happen only from a workflow in the site's repository, after the
tests have passed (ADR-0004). The same workflow runs on a timer, asks the
live site which commits it was built from, and builds again only when the
workspace has moved on (ADR-0003).

### What is written where

| Where | What |
| --- | --- |
| `site/` in the workspace | BRIEF.md, SPEC.md, this design, the ADRs, STATUS.md, CHANGELOG.md, OPEN_QUESTIONS.md. Nothing that runs |
| `bok1c4/prtf` | All code, all tests, the workflows, the licence, the site's own texts (home block, privacy note), the test fixtures |
| `bok1c4/prtf`, branch `site-metrics` | The history of page scores, written by the deploy workflow (ADR-0004) |
| The workspace, read only | Documents, STATUS.md files, the example questions file, the contract files and their examples |
| The workspace, branch `eval-results`, read only | Published results, once `evals` and `platform` have built the publishing (SQ-019) |

The site's repository keeps its own CLAUDE.md, CHANGELOG.md,
CONTENT_REVIEW.md and PROJECT_ARCHITECTURE.md. Proposed here, as the answer
to OQ-030: this folder decides what the site does and why; the files in
the site's repository say how to work on the code and where each statement
about the owner comes from. Where they disagree, the spec wins and the
file there is corrected in the same pull request. One such correction is
known: the rule there that keeps AI out of the hero is reworded (task
T-13; owner, OQ-036).

Commits in the site's repository for this project follow the workspace's
commit format, with the requirement in the footer. The prefix `content:`
that repository already uses for copy changes stays for copy.

## Components

```mermaid
flowchart TB
    subgraph ws["Workspace repository (public, read only)"]
        main["main: documents, STATUS.md,<br/>example questions, contracts"]
        res["branch eval-results:<br/>index.json and result files"]
    end

    subgraph prtf["Site repository bok1c4/prtf"]
        fetch["fetch-workspace<br/>(build step)"]
        wslib["lib/workspace<br/>projects, status, documents,<br/>markdown, results"]
        pages["app/ routes<br/>built ahead of time"]
        ask["Ask page<br/>lib/ask + client component"]
        own["existing pages and data/"]
        metrics[("branch site-metrics<br/>score history")]
        wf["workflows: test, verify,<br/>deploy, preview, timer"]
    end

    host["Vercel: static files only"]
    visitor([Visitor's browser])
    svc["ask-boris service"]

    main --> fetch
    res --> fetch
    fetch --> wslib --> pages
    own --> pages
    metrics --> pages
    pages --> wf
    ask --> wf
    wf -->|deploy after tests| host
    wf -->|measurement| metrics
    host --> visitor
    visitor -->|C-006| svc
    wf -.->|reads build.json| host
```

Every arrow from the workspace is a read. The only arrow between two
projects at run time is the browser's call to `ask-boris` (C-006).

### fetch-workspace

A script run before every build. It takes two commit ids (the workspace's
`main` and the results branch), fetches both into a folder the build reads
and Git ignores, and writes `manifest.json` with the two ids and the time.

- `main` is fetched as a shallow copy of one commit.
- The results branch is fetched without file contents, and only the files
  the build needs are then read: every `index.json`, and the result files
  of the runs that get a page (R-069). A history can grow to gigabytes
  without the build downloading it (ADR-0002).
- When the results branch does not exist, the results root is empty and no
  project has an eval page (R-028). That is the state today, and the build
  must pass in it.
- Tests point the same code at a fixture folder instead (see "Test
  strategy").

### lib/workspace

Pure functions with no knowledge of Next.js, so each is tested on its own.

| Module | Does | Requirements |
| --- | --- | --- |
| `projects` | The fixed list of seven folder names; each project's one-sentence purpose, read from the table "What is in here" of the root README.md | R-003, R-004 |
| `status` | Reads the `Phase:` line and the gate table of a STATUS.md; returns either the values or "could not be read", never a guess | R-005 to R-007 |
| `documents` | Lists the files of R-009 and gives each its address; nothing outside that list is ever opened | R-009, R-017, R-068 |
| `markdown` | Turns a document into page content: GitHub-style heading anchors, tables, code; raw HTML shown as characters; links rewritten; `D-NNN` and `C-NNN` linked; Mermaid blocks marked for drawing | R-010 to R-014, R-064 |
| `results` | Reads a project's `index.json` and result files, checks each against the contract's schema, and returns what the eval pages show, including the three "could not be read" cases | R-028 to R-041, R-069 |

`markdown` details:

- The parser is told not to pass raw HTML through. A tag in a document
  appears as its characters (R-010 keeps the content, R-064 keeps it from
  running).
- A link to another file is resolved against the linking file's path. If
  the target is in the list of `documents`, the link becomes that page's
  address, keeping any `#anchor`; otherwise it becomes the file's address
  on GitHub at the built commit (R-013).
- `D-NNN` and `C-NNN` are linked only in running text, not inside code or
  an existing link, and only when the register has that row. The anchors
  on the decisions and contracts pages are made from the first cell of
  each table row (R-014).
- The purpose sentence and the phase come from files of R-009 only, so
  R-068 holds for the project pages too. CLAUDE.md files are never read.

### Pages

All routes are made ahead of time from the lists the modules above return;
an address outside those lists is "not found".

| Address | Made from | Requirements |
| --- | --- | --- |
| `/` | Existing sections, with the new AI portfolio block first and today's hero unchanged below it (owner, OQ-036) | R-001, R-002 |
| `/resume`, the CV file | Unchanged | R-001 |
| `/projects` | `projects`, `status` | R-003 |
| `/projects/<project>` | `projects`, `status`, `documents`, `results` (only whether a list exists); for `site`, the score history | R-004 to R-008, R-026, R-027 |
| `/projects/<project>/docs/<path>` | `documents`, `markdown` | R-009 to R-014 |
| `/system`, `/system/docs/<name>` | `shared/` documents and README.md | R-015 |
| `/projects/<project>/evals` | `results` | R-028 to R-031, R-036, R-038 to R-040, R-069 |
| `/projects/<project>/evals/<run id>` | `results` | R-032 to R-037, R-041 |
| `/ask` | Static frame, example questions, and the client component | R-042 to R-058 |
| `/privacy` | The site's own text | R-022 |
| `/build.json` | The manifest: site commit, workspace commit, results commit, build time | R-020, R-021 |
| sitemap | Every address above that the build made | R-018 |

The existing layout (top bar, status line, footer, keyboard shortcuts) wraps
every new page, so the look is kept (D-064). The top bar gains `projects`,
`system` and, with slice 3, `ask`; the keyboard chords gain `g p`, `g y`
and `g q`; the footer gains the link to `/privacy`.

"Not found" is one static page. It links to `/projects`; with scripts on
it also links to the project's page when the address begins with a known
project (R-017).

Diagrams: a Mermaid block is put on the page as its text. A small script,
loaded only on pages that have such a block, draws it in the browser and
leaves the text when drawing fails (R-012, R-019; ADR-0005).

### The "Ask" page

Three parts, all in the site's repository:

- `lib/ask/turns`: keeps the turns of a visit and picks the most recent
  ones that fit 6 turns and 4,000 characters (R-047).
- `lib/ask/client`: sends the two requests of C-006 and turns whatever
  comes back into exactly one of: a result of one of the seven kinds, an
  unknown kind, or "cannot be reached". It sends `application/json`, no
  credentials and no extra header or field (R-045), and gives up after 75
  seconds (R-056).
- `lib/ask/machine`: a pure function from (state, event) to state. The
  component only draws the state and reports events, so every rule about
  what the page may send is in one place that tests can read.

```mermaid
stateDiagram-v2
    [*] --> Idle: page opened, nothing sent
    Idle --> Waking: first key or example picked, one ready check
    Waking --> Ready: 200 and ready true
    Waking --> Unreachable: anything else, or 75 s
    Ready --> Working: visitor sends
    Unreachable --> Working: visitor sends anyway
    Working --> Shown: one of the seven results or an unknown kind
    Working --> Unreachable: no response in form, or 75 s
    Shown --> Working: visitor sends another
    Idle --> Off: not the production site
```

No arrow leaves a state without the visitor acting, except the answers
themselves. There is no timer that sends anything (R-055); the 75 seconds
only end a wait.

Where the page's values come from:

- The service's address is a build setting of the site, public and not a
  key. It is not known yet (ask-boris OQ-032).
- Whether the page is the production site is decided in the browser by
  comparing its own origin with `https://bok1c4.com`. A preview can
  therefore never ask, whatever its settings (R-058). Tests build with the
  test server's origin in that place.
- Example questions are read from the workspace copy at build time. The
  path the design of `ask-boris` names is
  `ask-boris/sources/example-questions.yaml`; the file does not exist yet
  and its form is not in the contract (SPEC.md, point 3 on C-006). Until
  it is, the page is built with no examples, and the reader is written
  against a fixture.
- The conversation is held in the component's memory and nowhere else:
  no storage, no address parameter, no analytics event (R-048, R-065).
  The analytics the site has counts page views by address only.

### Workflows

In the site's repository. Third-party actions are pinned to a commit, the
default token is read-only, and no job that runs the repository's code
holds a key, as in the workspace's gate.

| Job | Runs on | Holds a key | Does |
| --- | --- | --- | --- |
| `test` | pull request, push to `main`, timer, by hand | no | Lint, type check, unit tests, build against the fixture workspace, browser tests with the accessibility check and the fake service, secret scan |
| `verify` | push to `main`, timer, by hand; after `test` | no | Fetches the real workspace, builds, checks one page of each kind for accessibility, measures page scores, builds again with the new measurement, hands the built files on |
| `deploy` | after `verify`, on `main` only | the deploy key, from a protected environment | Records the measurement on `site-metrics`, uploads the built files to production. Runs none of the repository's code |
| `preview` | pull request from a branch of the repository, after `test` | the deploy key, from a second environment, only after the owner approves the run (ADR-0006) | Uploads the built files as a preview and writes its address in the run's summary (owner, OQ-038) |
| `changed` | timer | no | Decides whether the timer's run goes on (see "Following the workspace") |

Automatic deploys from Git are turned off in the hosting's settings file
in the repository (D-033), so these jobs are the only way to production
(R-024).

## Main flows

### A build and deploy

```mermaid
sequenceDiagram
    participant T as Trigger (push, timer, by hand)
    participant CI as Workflow (no key)
    participant WS as Workspace repository
    participant D as deploy job (key)
    participant M as branch site-metrics
    participant V as Vercel

    T->>CI: start
    CI->>CI: test: fixture build, unit and browser tests
    Note over CI: a failure stops here, nothing is deployed (R-024, R-025)
    CI->>WS: resolve and fetch main and eval-results
    CI->>CI: verify: build, accessibility on real pages
    CI->>CI: measure page scores on this build
    CI->>M: read score history
    CI->>CI: build again with history and new measurement
    CI->>D: built files and the measurement
    D->>M: append the measurement
    D->>V: upload built files to production
    V-->>D: live
```

The page scores are measured on the build that is about to go live, served
from the workflow's own machine, so the page of the project `site` can
show this deploy's scores the moment it is live (R-026). The page says how
they were measured. The second build differs from the measured one only in
that table. A measurement that fails is recorded as "not measured" and
does not stop the deploy; an accessibility fault does (ADR-0004).

### Following the workspace

```mermaid
sequenceDiagram
    participant S as Timer (every 3 hours)
    participant CI as changed job
    participant L as bok1c4.com/build.json
    participant WS as Workspace repository

    S->>CI: start
    CI->>L: which commits is the live site built from?
    CI->>WS: what are main and eval-results at now?
    alt both the same
        CI-->>S: stop, no build, no deploy (R-021)
    else one differs
        CI->>CI: go on to test, verify, deploy
    end
```

The live site is its own record of what it was built from, so there is no
second place that could disagree with it (ADR-0003). Every 3 hours leaves
room inside the 6 hours of R-020 for a late timer and for the build
itself. A timer alone starts at most 8 deploys a day (R-059).

If the live site cannot be read, the run goes on and builds: a wasted
deploy is better than a stale site.

### A question

```mermaid
sequenceDiagram
    actor V as Visitor
    participant P as Ask page (browser)
    participant S as ask-boris service

    V->>P: opens /ask
    Note over P: example questions, limit and links shown; nothing sent
    V->>P: types a first character
    P->>S: GET /v1/ready
    Note over P: "waking up"
    S-->>P: 200 ready
    V->>P: sends the question
    P->>S: POST /v1/questions (question, earlier turns)
    Note over P: "working"; a second question is not accepted
    alt a result arrives within 75 s
        S-->>P: result, text, citations
        P->>V: shown as its kind, text unchanged (R-051)
    else nothing in the contract's form
        P->>V: "cannot be reached", link to the eval results (R-056)
    end
```

### A page of a document

Not a run-time flow: at build, `documents` lists the file, `markdown`
renders it against the built commit, and the route writes a static page
that names that commit and links to the file on GitHub (R-011). In the
browser the only thing that happens is the drawing of diagrams.

## How each requirement is met

| Requirement | How | Task |
| --- | --- | --- |
| R-001 Existing pages stay | No existing route or section is removed; a browser test requests each address and looks for each section | T-01, T-13 |
| R-002 Home leads with the AI work | A new first section above the hero; its text in the site's `data/`, approved by the owner before it merges | T-13 |
| R-003 Projects list | `/projects` from `projects` and `status` | T-10 |
| R-004 A page for every project | Route made for each of the seven names, whatever the folder holds | T-10 |
| R-005 Phase as recorded | `status` reads the `Phase:` line at the built commit | T-07 |
| R-006 Gate table | `status` returns the six rows as written | T-07 |
| R-007 Unreadable status | `status` returns "could not be read" for the phase and for the table separately; the page shows that and a link | T-07, T-10 |
| R-008 Parts only when they exist | The page asks `results` whether a list exists and holds a fixed table of demos (only `ask-boris`, from slice 3) | T-10, T-19, T-26 |
| R-009 Documents as pages | `documents` lists exactly the files of R-009 | T-08 |
| R-010 Shown as written | `markdown` renders the whole file; a test compares the page's text with the file's | T-09 |
| R-011 Source and version | Every document page prints the built commit from the manifest and links to GitHub | T-09, T-10 |
| R-012 Diagrams drawn | Drawn in the browser by a script loaded on demand; text stays on failure | T-11 |
| R-013 Links between documents | Link rewriting in `markdown` | T-09 |
| R-014 D and C numbers are links | ID linking in `markdown`, against the registers' rows | T-09 |
| R-015 System page | `/system` renders ARCHITECTURE.md and links the other shared documents | T-10 |
| R-016 Navigation | Top bar and chords extended in the shared layout | T-12 |
| R-017 Fixed addresses | Addresses computed in `documents` and `results` only; a test holds the scheme | T-08, T-12 |
| R-018 Sitemap | Built from the same lists the routes use | T-12 |
| R-019 Readable without scripts | Pages are static HTML; a test fetches them without running scripts | T-10, T-11 |
| R-020 Within six hours | Timer every 3 hours plus the `changed` job | T-05 |
| R-021 No deploy without a change | `changed` compares `/build.json` with the workspace's two commits | T-05 |
| R-022 Privacy note | Static page; footer link | T-14 |
| R-023 MIT licence | Licence file with the added sentence; a test reads it | T-03 |
| R-024 Test gate | `deploy` needs `verify` needs `test`; Git deploys off; the key only in the protected environment | T-04, T-05 |
| R-025 Accessibility gate | An automatic check on one page of each kind, in `test` (fixture) and in `verify` (real pages) | T-15 |
| R-026 Page scores | Measured in `verify`, kept on `site-metrics`, shown on `/projects/site` | T-16 |
| R-027 Uptime | Not designed: no way to read the figure without a key is known (OQ-032) | T-17, blocked |
| R-028 Eval page when results exist | `results` lists the projects that have an `index.json` | T-18, T-19 |
| R-029 Complete history | History from the list; counts from the entry, else from the file, else none | T-19 |
| R-030 Did not finish | A fixed table from reason to sentence; unknown reasons shown as text; no count is ever computed for such a run | T-19 |
| R-031 Last run that passed | Marked from `last_passed`; left out on the page of `evals` | T-19 |
| R-032 A page for every result | Route for each run that R-069 gives a page | T-20 |
| R-033 Scores beside thresholds | Requirement table of the run page | T-20 |
| R-034 Cases in full | Case list of the run page, text as characters | T-20 |
| R-035 Judge's agreement | Looked up from the result's `judges` for every judged check shown | T-21 |
| R-036 Judge measurements | The eval page of `evals` and its run pages render the `judge_agreement` kind | T-21 |
| R-037 Usage with marks | Usage block of the run page | T-20 |
| R-038 Newer format | `results` checks `format_version` before the schema | T-18 |
| R-039 Unreadable result | `results` returns "could not be read" for a missing file or a schema failure | T-18 |
| R-040 Unreadable list | The same for `index.json` | T-18 |
| R-041 Evidence links | Links built from the result; `ci_run_url` linked only when it begins with the workspace's own Actions address | T-20 |
| R-042 The "Ask" page | Route `/ask` with the client component | T-25 |
| R-043 What to know before asking | Static text of the page, present without scripts | T-25 |
| R-044 Example questions | Read at build; picking one fills the field | T-26 |
| R-045 Request form | `lib/ask/client` | T-23 |
| R-046 Length | Checked in `machine` before anything is sent | T-24 |
| R-047 Earlier turns | `lib/ask/turns` | T-23 |
| R-048 Memory only | State lives in the component; a test reads the browser's storage | T-25 |
| R-049 Woken when the visitor begins | One transition in `machine` sends the ready check | T-24 |
| R-050 Waiting shown | States Waking and Working | T-24, T-25 |
| R-051 Each result as what it is | One view per kind, each with a marker tests can read | T-25 |
| R-052 Citations | Citation list; `[n]` linked to its entry | T-25 |
| R-053 Suggestion and contact | Suggestion fills the field; contact link to `/#contact` | T-25 |
| R-054 Limit and when | `resets_at` shown in local time and UTC | T-25 |
| R-055 Nothing on its own | No transition in `machine` sends without a visitor's event; a test lets 10 minutes pass on a controlled clock | T-24, T-27 |
| R-056 Cannot be reached | `client` maps every failure to one outcome; the view links to the eval page | T-23, T-25 |
| R-057 Unknown kind | `client` returns "unknown kind" with the text | T-23 |
| R-058 Production only | Origin compared in the browser; state Off | T-24 |
| R-059 Costs nothing | Public repository's CI, the hosting's free plan, no other provider; the owner's monthly checklist | T-05, T-28 |
| R-060 No server code | Static export; a test looks through the build's output | T-01 |
| R-061 Narrow screens | Browser test at 360 pixels on one page of each new kind | T-15 |
| R-062 Keyboard | Browser test using keys only | T-15, T-27 |
| R-063 Build stays short | A generated results root of 1,000 runs for each of four projects; a timed build in `test` | T-22 |
| R-064 Text never run | No raw HTML from documents; result and answer text placed as text nodes only | T-09, T-20, T-25 |
| R-065 No text leaves the page | A browser test records every request while a marker phrase is asked | T-27 |
| R-066 No key | Secret scan over the history and the built files in `test` | T-04 |
| R-067 Requests only where stated | A browser test records the requests of one page of each kind | T-27 |
| R-068 Only named sources | `documents` is the only way to a workspace file | T-08 |
| R-069 Older results left to files | `results` gives a page to the newest 200 and to the last run that passed | T-22 |

## Interfaces to other projects

| Contract | Role | How this design uses it |
| --- | --- | --- |
| C-006 Question answering, version 0.5, Active | Consumer | `lib/ask/client` is the only code that speaks it. Tests run against the fake that `ask-boris` keeps (its R-046), started from the workspace copy |
| C-010 Eval result, format version 1, Active | Consumer | `lib/workspace/results` is the only code that reads it. It checks every file against the contract's schema, read from the workspace copy, and is tested against the contract's own examples |
| C-001 Deployment, Active | Gate duty only | The workflows above. No project description is written (P-009, applied) |
| C-014 Site pages as source material, Proposed, no file | Provider | Nothing is built for it beyond R-017 to R-019. Its file is written when `ask-boris` says what its reader needs (OQ-033) |
| C-012, C-013 | Consumer, later | Not designed; slice 4 |

Not a contract, but relied on: the form of STATUS.md and the list of
documents (D-064, D-071; ../../shared/CONVENTIONS.md), and the table of
projects in the root README.md, from which the one-sentence purposes come.
The README table is not a fixed form anywhere. If it cannot be read, the
project is listed with "purpose could not be read" and a link (P-013).

Points on C-006 that this design does not wait for:

- Point 7, a way to delay a response in the fake: not needed. The browser
  tests delay and drop responses themselves, between the page and the
  fake. The request is withdrawn (P-013).
- Point 1, every response readable by the page: the first task of slice 3
  checks it against the fake started with `--origin`, before anything else
  is built on it.

## Data

The site stores nothing about a visitor and has no database.

| Data | Where | Kind |
| --- | --- | --- |
| Documents, statuses, results | Read at build from the workspace; public | The portfolio's own material |
| Score history | Branch `site-metrics` of the site's repository: one small file per deploy with date, commits, and the scores of each measured page | Measurements of the site itself |
| A visitor's conversation | The open page's memory | Never stored (D-049, D-059) |
| Page views | The hosting's analytics | Counts by address; named in the privacy note |
| Test fixtures | `tests/fixtures/` in the site's repository: a small workspace of seven made-up projects with every kind of STATUS.md, document and result the spec names, the broken ones included | Synthetic, written for the tests |

Nothing from a client or an employer is added by this project. What the
existing pages say about the owner's work stays under the rules the site's
repository already has for it.

## Test strategy

Tests live in the site's repository. Each names its requirement, for
example `r007_unreadable_status_is_said`.

| Layer | What | Covers |
| --- | --- | --- |
| Unit | `status`, `documents`, `markdown`, `results`, `turns`, `client`, `machine`, as pure functions on fixture files | Most of R-005 to R-014, R-028 to R-041, R-045 to R-058, R-069 |
| Build | The site built against the fixture workspace; the output read as files | R-004, R-008, R-009, R-017 to R-019, R-060, R-068 |
| Browser | The built files served locally and driven by a browser: navigation, diagrams, the "Ask" page against the fake service, requests recorded, a controlled clock for 75 seconds and 10 minutes, a 360-pixel window, keys only | R-001, R-012, R-016, R-042 to R-058, R-061, R-062, R-064, R-065, R-067 |
| Accessibility | An automatic check inside the browser tests, on one page of each kind | R-025 |
| Contract | `results` against every file in `evals/contracts/examples/c-010/` and the schema; `client` against the fake service, both taken from the workspace copy | C-010, C-006 |
| Size | A generated results root; a timed build | R-063, R-069 |
| Workflow | The rules of the workflows read as text: no key in a job that runs code, `deploy` needs `verify`, the timer's decision as a function tested on its own | R-020, R-021, R-024 |
| Real pages | In `verify`: the real workspace builds, and one page of each kind passes the accessibility check | R-007, R-025, and that another project's document cannot go live broken |

The fake service is a Python program in the workspace that needs only the
standard library. The browser tests start it from the workspace copy with
`--origin` set to the test server's address. No package of `ask-boris` is
installed.

The contract tests read the examples from the workspace copy fetched for
the run, so a change to a contract shows up as a failing test in the
site's repository at the next run, not as a broken page.

## Deployment and operations

- **Hosting.** Vercel's free plan, static files only. The built files are
  uploaded by the `deploy` job; Vercel builds nothing itself (ADR-0004).
- **The Docker image** stays and is changed to serve the built static
  files (owner, OQ-037).
- **Keys.** One deploy key for the hosting, created by the owner, stored
  by the owner in two protected environments of the site's repository
  (production, limited to `main`; preview, which requires the owner's
  approval for every run, ADR-0006). No session ever sees it. The
  workflow's own token may write only to the branch's contents in the
  `deploy` job, for `site-metrics`.
- **What the owner does once, at build time** (D-058 checklist, OQ-018):
  set the required approval on the `preview` environment, then create the
  deploy key and store it; confirm that automatic deploys from
  Git are off after the settings file merges; protect `main` of the site's
  repository so that the `test` check is required; allow the workflow to
  write `site-metrics`.
- **When a run fails.** Nothing is deployed and the live site stays as it
  was. GitHub tells the owner by email. A failure caused by another
  project's document (for example an image with no text alternative) is
  fixed in that project; the site waits.
- **Rolling back.** A revert in the site's repository and a new run. The
  hosting also keeps earlier deployments, which the owner can promote by
  hand.
- **Go-live of slice 3** needs, from `ask-boris`: the service's address,
  the site's origin in its list, and a first live answer checked by hand.
- **Starting the build of the site at all** is the owner's decision under
  D-022 (OQ-035). Slice 1 needs nothing from another project and can be
  built first.

## Risks

| Risk | Effect | What is done |
| --- | --- | --- |
| Unconfirmed: that the image routes of the existing site (the icon, the sharing image) still build as static files | R-001 or R-060 could not both hold as designed | T-01 tries it first; if not, the two images become files made at build time |
| Unconfirmed: that static files uploaded by the workflow are served at the same addresses as today, without `.html`, and that the hosting's page-view counts keep working for such a deployment | `/resume` would move, or the counts would stop | T-04 tries it on a preview before production is touched; the fallback is to let the hosting's own build tool run in the job that holds no key |
| Unconfirmed: that the fake answers the browser's preliminary request when started with `--origin` | The browser tests of the "Ask" page could not run | First task of slice 3 (T-23); asked of `ask-boris` in P-007 |
| GitHub runs timers late, and switches them off in a repository with no activity for 60 days | The site would fall behind the workspace without anyone noticing | Every 3 hours leaves margin; `/build.json` shows the build's time on the site's own project page, so staleness is visible; the owner can start a run by hand |
| A document of another project breaks the accessibility check or the build | The site cannot deploy until that project fixes it | The run's failure names the file; the live site stays as it was. Accepted, since the other choice is a broken public page |
| The results branch does not exist, and how it is written is not settled (SQ-019) | Slice 2 cannot be shown with real results | Built and tested against the contract's examples and fixtures; with no branch the site simply has no eval pages |
| The example questions file has no agreed form | The "Ask" page shows no examples | Built with none until the contract names the file (SPEC.md, point 3 on C-006) |
| The drawing library for diagrams is large | Slower pages where a diagram is | Loaded only on pages with a diagram, after the text; the page score of a document page is one of the measured ones |
| A page score varies between runs | A published number looks worse or better than it is | Three measurements a page, the middle one published; it blocks nothing (owner, OQ-023) |
| Result files are large and never removed | The fetch or the build slows down | Only needed files are read (ADR-0002); R-063 is tested at 1,000 runs a project |
| Two conventions meet in one repository | A commit or a rule is written the wrong way | Stated under "What is written where"; the site's CLAUDE.md is updated in T-02 |
| The uptime figure has no path without a key | R-027 stays unbuilt | OQ-032, with `platform`; the project page shows no uptime part until then |

## Task breakdown

Each task is one pull request in the site's repository, tests first. A
task marked (owner) needs the owner's hands.

Foundation:

| Task | What | Requirements |
| --- | --- | --- |
| T-01 | Static export; the two image routes; the Docker image serving static files; a test that the output has no server code and the existing addresses answer | R-001, R-060 |
| T-02 | Test tools, the fixture workspace, the site's CLAUDE.md and README updated for this project | none of their own; needed by all |
| T-03 | MIT licence file | R-023 |
| T-04 | Workflow jobs `test`, `verify`, `deploy`, `preview`; Git deploys off; secret scan; the owner's checklist (owner) | R-024, R-066 |
| T-05 | `fetch-workspace`, the manifest, `/build.json`, the timer and `changed` | R-020, R-021, R-059 |

Slice 1:

| Task | What | Requirements |
| --- | --- | --- |
| T-07 | `status` | R-005 to R-007 |
| T-08 | `projects`, `documents`, addresses | R-003, R-009, R-017, R-068 |
| T-09 | `markdown` | R-010, R-011, R-013, R-014, R-064 |
| T-10 | Pages: projects list, project, document, system | R-003 to R-008, R-011, R-015, R-019 |
| T-11 | Diagrams | R-012, R-019 |
| T-12 | Navigation, chords, sitemap, "not found" | R-016 to R-018 |
| T-13 | The home page's new first block, with the owner's wording (owner) | R-001, R-002 |
| T-14 | Privacy note and footer link | R-022 |
| T-15 | Accessibility check, narrow screen, keyboard, over all page kinds so far | R-025, R-061, R-062 |
| T-16 | Page scores: measuring, the history branch, the part on `/projects/site` | R-026 |
| T-17 | Uptime. Blocked on OQ-032 | R-027 |

Slice 2:

| Task | What | Requirements |
| --- | --- | --- |
| T-18 | `results`: reading, schema check, the three "could not be read" cases, newer format; contract tests against the examples | R-028, R-038 to R-040 |
| T-19 | Eval history page | R-008, R-028 to R-031 |
| T-20 | Run page | R-032 to R-034, R-037, R-041, R-064 |
| T-21 | Judges: agreement beside scores, measurement pages | R-035, R-036 |
| T-22 | Older results left to files; the size test | R-063, R-069 |

Slice 3:

| Task | What | Requirements |
| --- | --- | --- |
| T-23 | `client` and `turns`, against the fake; first the check that every response can be read by the page | R-045, R-047, R-056, R-057 |
| T-24 | `machine` | R-046, R-049, R-050, R-055, R-058 |
| T-25 | The page: frame, results, citations, limit, suggestion | R-042, R-043, R-048, R-051 to R-054, R-064 |
| T-26 | Example questions; the demo part on the page of `ask-boris`; `ask` in the navigation | R-008, R-016, R-044 |
| T-27 | Browser tests of privacy and timing: recorded requests, the marker phrase, the controlled clock, keys only | R-055, R-062, R-065, R-067 |
| T-28 | Go-live of slice 3 with `ask-boris`; the monthly cost check (owner) | R-059 |

T-06 is not used. After each task the traceability table of SPEC.md is
brought up to date in the workspace.

## Open questions

See ../OPEN_QUESTIONS.md. The ones this design depends on:

- OQ-018: the owner's steps for the deploy key and the settings (T-04).
- OQ-028: the wording of the home page's new block (T-13).
- OQ-032: the uptime figure (T-17).
- OQ-033: what `ask-boris` needs from the site's pages (C-014).
- OQ-035: when the site may enter build (D-022).
- OQ-039: the three unconfirmed facts under "Risks", each tried first by
  its task.
- SQ-019: the results branch, with `evals` and `platform`.

# Contracts register

The register of interfaces between projects. No interface between two projects
exists until it is recorded here.

Only the coordinating session edits this file. A project session proposes an
entry or a change in its own `OPEN_QUESTIONS.md` under "Proposed changes to
shared/".

An entry with status **Proposed** names an interface the architecture expects.
It is not yet something a consumer builds against. It becomes **Active** when
both of these hold (D-069):

- its schema or contract file exists at the stated location, and
- the approved spec of the provider and the approved spec of at least one
  consumer refer to it.

Three things follow from that rule:

- **The provider's own side.** A provider may build its own side of a
  contract that is still Proposed once its approved spec and its approved
  design refer to the contract's file. Without this, a contract with one
  consumer could never be built before that consumer exists.
- **A consumer that comes later.** A consumer whose spec is not yet approved
  checks the contract when it writes its spec. What it needs changed is a
  contract change.
- **A contract change.** A change to an Active contract is proposed in the
  proposing project's `OPEN_QUESTIONS.md`, agreed by the provider and every
  consumer whose approved spec refers to it, and is versioned as the
  contract's own versioning rule says: a contract whose rule keeps the
  version for an addition keeps it. Active does not mean finished: a rule
  the file itself marks as open or unconfirmed is still open.

## Register

| ID | Interface | Provider | Consumer(s) | Schema location | Status | Recorded |
| --- | --- | --- | --- | --- | --- | --- |
| C-001 | Deployment: how a project describes itself so it can be deployed | platform | evals, site, ask-boris, odoo-copilot, doc-intake, incident-agent | `platform/contracts/c-001-project-description.schema.json`, explained in `c-001-project-description.md`, examples in `examples/c-001/` | Active | 2026-12-03 |
| C-002 | Telemetry in: how a service sends metrics, logs and traces | platform | evals, ask-boris, odoo-copilot, doc-intake, incident-agent | `platform/contracts/c-002-telemetry.md` | Active | 2026-12-03 |
| C-003 | Telemetry out: read-only query access to metrics, logs and traces | platform | incident-agent | Not yet defined | Proposed | 2026-12-03 |
| C-004 | Fault injection: how a fault from the catalogue is triggered and recorded | platform | incident-agent | Not yet defined | Proposed | 2026-12-03 |
| C-005 | Eval run: what a project hands the harness (eval set, the way to call the feature, thresholds) and the command and exit status it gets back | evals | ask-boris, odoo-copilot, doc-intake, incident-agent | `evals/contracts/c-005-eval-run.md` | Active | 2026-12-03 |
| C-006 | Question answering: a question in, an answer with citations out | ask-boris | site | `ask-boris/contracts/c-006-question-answering.md` | Active | 2026-12-03 |
| C-007 | Draft record creation through the MCP server's write tools | odoo-copilot | doc-intake | `odoo-copilot/contracts/c-007-draft-record-creation.md` | Active | 2026-12-03 |
| C-008 | Odoo demo definition: version, modules, seed data and reset job to run | odoo-copilot | platform | `odoo-copilot/contracts/c-008-odoo-demo-definition.md` | Proposed | 2026-12-03 |
| C-009 | Model access: how a service calls a model through platform's client library, including the request's label and the limits that apply | platform | ask-boris, odoo-copilot, doc-intake, incident-agent, evals | `platform/contracts/c-009-model-access.md` | Active | 2026-12-03 |
| C-010 | Eval result: the format of a result and where published results are read | evals | site | `evals/contracts/c-010-eval-result.md`, with its schema `c-010-eval-result.schema.json` and examples in `examples/c-010/` | Active | 2026-12-04 |
| C-011 | Database access: how a project gets Postgres with vector search in development and in production, who creates its tables, and how it receives its connection details | platform | ask-boris | `platform/contracts/c-011-database-access.md` | Active | 2026-12-04 |
| C-012 | Published numbers: the format of load-test, uptime and cost records and where the site reads them | platform | site | Not yet defined | Proposed | 2026-12-04 |
| C-013 | Reachability signal: the health address the site checks to learn whether a demo on the home server can be reached, and what it returns | platform | site | `platform/contracts/c-013-reachability.md` | Proposed | 2026-12-04 |
| C-014 | Site pages as source material: what `ask-boris` may rely on when it reads and cites pages of the site | site | ask-boris | Not yet defined | Proposed | 2026-12-06 |
| C-015 | Other repositories: which of the owner's other public repositories, at which commits and which of their files, `ask-boris` indexes and the site shows | ask-boris | site | `ask-boris/sources/sources.yaml`, its entries of kind `other_repository` | Active | 2026-12-07 |
| C-016 | Eval disclosures: what a project changed or relaxed in its evals, shown beside its published results | each project that publishes eval results, first ask-boris | site | `<project>/evals/DISCLOSURES.md` on `main`, Markdown | Active | 2026-12-08 |

## Notes on entries

- **C-001** covers both stages. Stage 1 has no GitOps: deploys go through
  GitHub Actions to Vercel and Railway (D-033). GitOps arrives in stage 2
  (D-030). For `site`, whose code is in another repository (D-037), only
  the gate duty applies: its deploy is blocked by a failed or missing test
  run (platform SPEC.md, note to R-003; SQ-017). `site` writes no project
  description: it runs no server code and only the gate duty applies to it
  (site SPEC.md R-024, R-060; site P-009). Amended 2026-12-08, still
  `schema_version: 1`: the target `none`, for a project that is tested
  and evaluated in the gate and never deployed, such as `evals` (platform
  S-15 to R-003, approved by the owner in platform's chat, "Approve
  both"; workspace pull request 263). `evals`, `ask-boris` and `site`
  agreed by message on 2026-12-08. Amended again on 2026-12-08,
  still `schema_version: 1`: the optional field `build_paths`, for a
  Railway service whose image is built from the repository's root, from
  the project's own Dockerfile; it lists the repository paths besides the
  project's folder that the image is built from, and they become the
  service's watch paths (platform ADR-0009, accepted by the owner in
  platform's chat, "Accept ADR-0009"; workspace pull requests 281 and
  282; asked for by `ask-boris`, its OQ-039). A description without the
  field means what it meant before. `evals`, `ask-boris` and `site`
  agreed by message on 2026-12-08. Amended a third time on 2026-12-08,
  still `schema_version: 1`: the optional field `release`, the command
  that writes the production data a new version needs before it serves,
  such as a migration and an index update. The gate's `release` job runs
  it on `main` with the production keys, after the version's tests and
  eval run passed, and the version is not deployed unless it succeeded.
  Only for the target `railway` (platform S-16 and R-083, approved by the
  owner in platform's chat, "Approve S-16, option 1"; platform ADR-0010,
  accepted there, "Accept ADR-0010"; workspace pull requests 286, 287 and
  288; asked for by `ask-boris`, its OQ-043). A description without the
  field means what it meant before. `evals`, `ask-boris` and `site`
  agreed by message on 2026-12-08.
- **C-005** does not list `platform` as a consumer. The deploy gate reads only
  whether an eval run passed or failed (owner, platform OQ-023).
- **C-005 and C-010** were one entry until 2026-12-04. They are split because
  the site never runs an eval set and the projects never read the published
  results, so the two become Active at different times. Both were written
  with the `evals` spec, approved on 2026-12-04. The shape of C-005 was
  settled between the `evals` and `ask-boris` sessions. C-010 is
  Active since 2026-12-06, when the site's spec, which refers to it, was
  approved (D-069). The site agrees to format version 1 and meets its
  reader rules; it agrees to the results root `evals` proposes, the root
  of a branch `eval-results`, and needs no notification of a new result,
  since its own timer rebuilds it (site SPEC.md R-020; site P-008). Where
  results are published is still open with `platform` (SQ-019). Open on
  the provider's side: which format version a list carries once a newer
  result format exists, and whether a result's `ci_run_url` is checked
  when it is published (evals OQ-069).
- **C-006** was written with the `ask-boris` spec, approved on 2026-12-04.
  It is written for the visitor's browser calling `ask-boris` directly, as
  the owner chose in the `ask-boris` session (D-067). The site's spec,
  approved on 2026-12-06, agreed to it at version 0.5 (site OQ-016
  resolved), so the contract is Active since that day (D-069) and a change
  needs the agreement of both. The same day, version 0.6 answered the
  site's points (ask-boris amendments S-33 and S-34, ask-boris OQ-062;
  site P-007): every response of both requests, error statuses included,
  can be read by a page of the site and the browser's preliminary request
  is answered; the site's one origin is `https://bok1c4.com`, and `www`
  and preview deployments are not the site; the example questions file
  is `ask-boris/sources/example-questions.yaml`; `resets_at` has the form
  `YYYY-MM-DDTHH:MM:SSZ`; and the fake service needs only the Python
  standard library and can be started with a delay for the ready check
  or for questions. Version 0.6 also says the contract stays `0.x` until
  `ask-boris` is first deployed to production and becomes `1.0` with that
  deploy, and that every change needs both sides and the owner. The site
  agreed to 0.6 and its spec reads it at that version (site amendment
  S-1); both were approved by the owner on 2026-12-06. It is at version
  1.0 since 2026-12-09, the day of the first production deploy: no rule
  changes its meaning, the path stays `/v1`, and C006-4 gives the wake
  time measured in production (about 4 seconds for the ready check on a
  sleeping service, about 17 for a question, waking included), which
  settles the site's last open point. `ask-boris` and the site record
  the owner's approval of 1.0 and of the site's agreement, amendment
  S-14 (pull requests 311 and 312). It is at version 1.1 since the same
  day (ask-boris amendments S-70 to S-72, pull request 318; D-049 as
  amended): a minor version, with no change to a request, field, result
  or status. C006-12 says what the service's question log keeps, for at
  most 14 days and only once switched on, and the new C006-15 says what
  the page tells a visitor before the first question. The owner approved
  it in the `ask-boris` session ("Approve both", "Approve S-72"), and the
  site agreed by its amendment S-16, approved by the owner (pull request
  331, and 340 for the `/privacy` text). The log is off until the site's pages are live,
  `platform`'s daily purge runs and the owner says so. Still open: whether
  the owner's domain is put in front of the service's address (ask-boris
  OQ-032).
  It carries a question together with
  the earlier turns of the same visit, which the browser supplies (D-059);
  an answer with citations, each a source the visitor can open; the
  distinct results "does not know", "declined", "limit reached" (per
  visitor, per question, daily), "no capacity" and "invalid request"; and
  it lets the service keep question and answer text only in the question
  log of C006-12, and the site none (D-049). The
  visitor's address is the one the host reports for the connection
  (C-009), which waits on platform confirming the header.
- **C-001, C-002, C-005 and C-009** are Active since 2026-12-05 (D-069).
  Each has its file, an approved provider spec that refers to it
  (`platform` for C-001, C-002 and C-009; `evals` for C-005), and at least
  one approved consumer spec that refers to it (`evals` and `ask-boris`).
  The other consumers listed have no approved spec yet and check the
  contract when they write one.
- **C-005 and C-010** changed on 2026-12-05 with the `evals` amendments
  S-12 to S-16 (D-070). C-005 gained rule C005-19 and one more case in
  C005-13, agreed by `ask-boris`, its one consumer with an approved spec;
  both are additions, so its version is kept. C-010 gained three reasons,
  `usage.lower_bound`, `attempted` and a reader rule, C010-17, before any
  result was published, so its format version is kept. The site meets
  C010-17 when it writes its spec.
  Later the same day the `evals` amendment S-17, approved by the owner in
  the `evals` session, reworded what C-010's reason `usage_unknown` means:
  no Workers AI call reported the units it used. Format version kept at
  1; no result is published yet (evals P-017).
  The amendment S-19, approved the same way, widened what
  `usage.estimated` means in C-010: it is also true when a case failed
  without a full report of its calls. Format version kept at 1 (evals
  P-019).
  On 2026-12-06 the amendment S-20, approved the same way, widened what
  C-010's reason `no_result` means: the job was cut off, failed before it
  could write a result, or its command ended without writing one. Format
  version kept at 1; no result is published yet (evals P-020).
- **C-005** was made more exact six times on 2026-12-05, during the
  build of the harness (evals P-015, P-016, P-018). Each was agreed by `ask-boris`, the
  one consumer with an approved spec, and approved by the owner in the
  `evals` session, as D-069 asks; each is an addition or a clarification,
  so the version is kept.
  - C005-7, the fixed checks: which kind of output each check applies to;
    a pattern of `citations_match` is a regular expression the whole source
    must match; a source is read as returned; a text call that reports no
    tokens fails `max_call_tokens`.
  - C005-7: `cites_only_allowed` and `citations_match` pass when nothing
    is cited, so a case that needs a citation names `has_citation` as well.
  - C005-10: a project that needs packages beyond platform's library keeps
    a hash-pinned `requirements.lock` at the root of its folder, installed
    with the harness's pins in the step that holds no key.
  - C005-10: the two lock files are compared before anything is installed.
    For a package in both, the version must be the same and every hash the
    project lists must be one the harness lists.
  - C005-2: the keys inside `entry_points` (`callable` and `kind`) and
    inside `prepare` (`callable` and `max_units`) are named, with three
    rules on how an eval set file is read: unknown fields are refused
    everywhere in the file, a key written twice in one mapping is refused,
    and the project's folder is the nearest one above the file that holds
    a `platform.yaml`, whose `project` the eval set must name.
  - C005-16, with the `evals` amendment S-18: how a dry run ends. Status
    0 with no fault; 1, naming the cases, when an entry point raised or
    returned an output that does not meet C005-6, with no check scored;
    3 and 2 as in a real run; and `--dry` on `main` in CI is refused with
    4 before anything runs, so a project does not write `--dry` in the
    `evals` command of its `platform.yaml`.

  Which Python version the gate's eval job uses is not fixed yet, and a
  lock of built packages depends on it (evals P-010, for `platform`).
- **C-005** gained a second way to find a project's folder on 2026-12-09
  (evals amendment S-27, for platform's ADR-0011). A project that keeps
  one description per service is found by the folder holding its `SPEC.md`,
  with the descriptions one folder down (C005-1). Its eval command sits in
  one description, runs from that folder and is written as before, and its
  eval set, package and `requirements.lock` stay in that folder, never in a
  part (C005-10). Approved by the owner in the `evals` session ("Approve
  C-005 addition") and agreed by `ask-boris`, `odoo-copilot` and
  `doc-intake`; a project with one description is read as before, so the
  version is kept. No project splits its description until the harness
  change and platform's build of ADR-0011 are on `main` (platform OQ-095).
- **C-002** does not list `site` as a consumer since 2026-12-06: the site
  runs no server code and sends no telemetry (D-067; site SPEC.md R-060;
  site P-009). Its file stands at version 1.0 since 2026-12-07: the
  version line had read `0.2 (draft)` while the contract was Active, and
  no rule changed with the number (platform pull request 227).
- **C-011** exists because `platform` owns the databases (D-054; on Neon
  since 2026-12-06, where D-054 first named Supabase) and `ask-boris`
  cannot build its first slice without a database. Providing the
  databases is goal G-12 of platform's approved brief and R-057 to R-062
  of its spec (amendment S-10), approved on 2026-12-06; `ask-boris`'s
  spec refers to it under "Interfaces". The owner approved version 0.2
  on 2026-12-07 in the coordinating session ("Yes, approve C-011"), and
  `ask-boris` agreed to every rule the same day, so it is Active (D-069)
  and platform marks the file 1.0 (platform P-021). The rule that a
  deployed service connects only after an answered model call (C011-22)
  rests on `ask-boris` amendments S-29 to S-32, approved on 2026-12-06.
  To conform, without changing the contract: platform gives the gate's
  eval job a concurrency group per project, so that two eval runs never
  hold two writer connections at once (C011-14); and `ask-boris` drafts
  design amendments for the owner on its connection bound, its time to
  connect, its grants and its tests (C011-6, C011-13 to C011-16, C011-21).
  Still to be seen on the database, not decided: how long a sleeping one
  takes to wake (C011-13) and prepared statements on the pooled address
  (C011-10). Any later project that stores data becomes a consumer.
  It is at version 1.1 since 2026-12-09 (platform amendment S-18, its
  R-084; pull request 338), approved by the owner in the platform session
  ("Approve, ask for 12 days") and agreed by `ask-boris` to every rule the
  same day. A consumer may agree one purge command with platform, which
  platform runs once a day in production with the consumer's writer key
  and no other, behind a switch that is the owner's (C011-23); C011-12
  and C011-19 allow that run. The first is `ask-boris`'s purge of its
  question log (D-049 as amended; C-006, rule C006-12). The contract
  names no threshold: a consumer sets its own so that a run up to a day
  late still keeps its promise. Nothing is built yet.
- **C-012** covers the numbers that are not eval results, which platform
  publishes on the site with history (D-018; platform BRIEF.md G-6). It
  belongs to a later slice of both projects. Whether a project's own
  operating numbers travel the same way is open (ask-boris OQ-027, site
  OQ-022).
- **C-007** has its file since 2026-12-09, at version 0.3 (odoo-copilot
  P-006), written from `odoo-copilot`'s approved spec (R-080 to R-097) and
  checked twice by `doc-intake`. Active since 2026-12-09 (D-069):
  `doc-intake`'s spec, approved that day, refers to it at version 0.3 and
  asks no change (its R-030 to R-043). Its file is at version 1.0 since
  2026-12-10 (odoo-copilot pull request 358): the same text as 0.3, since
  the contract's own versioning makes its first Active version 1.0;
  approved by the owner in the `odoo-copilot` session ("Approve 1.0,
  push"). It carries five tools for `doc-intake`'s key only, in
  `doc-intake`'s own database: three lookups, a status call and the
  creation of one draft vendor bill. The reviewer's acceptance in
  `doc-intake` is the approval, by the owner's decision of 2026-12-09
  ("One step"); no model is called on this path, and at most 300 bills
  are created in one reset period.
- **C-008** has its file since 2026-12-09, at version 0.3 (odoo-copilot
  P-006), checked three times by `platform`'s stage 2 session. Version 0.4
  (2026-12-09, odoo-copilot OQ-041 and pull request 358, approved by the
  owner in the `odoo-copilot` session, "Yes to all three") gives the seed
  user, and only it, the right to create products, which Odoo 20.0 keeps
  apart from the four manager groups. It stays
  Proposed until `platform`'s approved spec refers to it (D-069). Besides
  what is listed below, it states two namespaces, the backend's one
  narrow right to start a reset, the roles, the keys by name, and the
  memory and disk declared. What the definition holds (odoo-copilot P-003,
  from its brief, approved on 2026-12-09): Odoo 20.0, Community edition, the newest stable release on
  that day (odoo-copilot OQ-003, OQ-018); Odoo's own sample data plus a
  generated fictional business; a database for each project (D-004); and a
  reset to the seeded copy every night, early after many changes, at most
  once an hour, and by hand (odoo-copilot OQ-008). `platform`'s stage 2
  session has listed what the file must state for its task T-54
  (odoo-copilot OPEN_QUESTIONS.md, the note on P-003). `odoo-copilot`'s backend also runs on the
  cluster, by the owner's choice of 2026-12-09 (odoo-copilot OQ-019,
  SQ-016; platform goal G-13). Which contract carries it is open:
  `platform` recommends a `cluster` target in C-001, with what is
  particular to Odoo staying here (platform OQ-090).
- **C-013** is the interface behind D-036. It is needed once stage 2 is
  set up, from 2026-12-09 (D-024 as amended). `platform` wrote version
  0.1, a draft, on 2026-12-09 (its task T-36, P-024); its side is built
  in `platform/cmd/health/`. It stays Proposed until the site's approved
  spec also refers to it (D-069). It lets only the site's origin read
  the answer; whether `odoo-copilot`'s chat app, which is its own app
  (D-076), is a second consumer is open (odoo-copilot's spec draft,
  R-074).
- **What the schemas must be able to carry**, because `platform/SPEC.md`
  already requires it:
  - C-001: the hosting target, a memory budget, and no always-on option for
    Railway (R-003, R-028, R-050).
  - C-002: project, service and environment on every item, and the content
    of an LLM trace (R-012, R-051).
  - C-009: the label, an image mark, a named model for development calls,
    the environment, what identifies the visitor, the provider and model
    that answered, and distinct "no capacity" and "limit reached" results
    (R-016, R-020 to R-023, R-053 to R-055).
- **C-009** is the interface of a Python library
  (`portfolio_platform.models`), not a network interface. A consumer never
  calls the gateway itself, and a service in another language cannot call a
  model in this slice (D-053). It was written before platform confirmed the
  gateway facts of its OQ-027; the rules that rest on them are marked in the
  file. The per-visitor limit in it is counted in questions (D-047). It
  stands at version 1.0 since 2026-12-07, with three changes agreed by
  `evals` and `ask-boris` and approved by the owner: a consumer may read
  `PLATFORM_ENVIRONMENT` to refuse work in the wrong environment (version
  0.5, platform OQ-073); a named model is refused a request with an image
  (platform OQ-052 (a)); and development and eval runs may send material
  the owner has already published, not only synthetic data (C009-29,
  D-049 as amended). Its version line had read `0.x (draft)` while the
  contract was Active; its own versioning rule makes an Active contract
  `1.0`, and no rule changed with the number (platform pull request 227).
  Version 1.1 (2026-12-07, platform pull request 235; spec amendment S-12,
  approved by the owner; agreed by `ask-boris` and `evals`): a labelled
  call asks its model not to reason, so `max_output_tokens` holds the
  answer. The medium model had spent the output limit on reasoning and cut
  off ask-boris's answers (platform OQ-078; ask-boris OQ-077). No argument
  changed. A call that names a model is sent as asked. The fallback still
  reasons whatever is sent, so an answer it gives can be cut off; a
  consumer that needs a whole answer from it leaves room.
- **C-014** records that `ask-boris` reads and cites pages of the site
  (C-006, rule C006-10) and plans a reader for them (ask-boris OQ-017).
  What the site offers today is fixed addresses, a complete sitemap and
  text readable without scripts (site SPEC.md R-017 to R-019). The entry
  has no file yet: `site` writes it once `ask-boris` says what its reader
  needs, or the two sessions find a note on C-006 enough (site P-010,
  site OQ-033). Site amendment S-2 (approved by the owner on 2026-12-07)
  removes the home page's sections "Skills", "How I work with AI" and
  "Home lab", so they are no longer source material. The site's pages for
  the owner's other repositories repeat the READMEs and documents
  `ask-boris` already indexes from those repositories (C-015), so
  `ask-boris` need not read those pages as site pages (site P-017).
- **C-015** records that the site reads `ask-boris`'s pin file to choose
  which of the owner's other public repositories it shows, at which
  commits, and which of their files (site S-2, ADR-0007; site P-016). The
  site reads only the entries of kind `other_repository` and their
  include patterns, and nothing else in the file. A pin move in
  `ask-boris` (its OQ-038) therefore also changes what the site shows,
  and a private repository is never pinned. It becomes Active when
  `ask-boris` agrees and its approved documents refer to the entry, as
  `site`'s S-2 already does (D-069). Until then the site builds nothing
  against it beyond what S-2 describes. Active since 2026-12-08:
  `ask-boris` agreed in its S-59, approved by the owner through the
  coordinating session on 2026-12-07 ("Yes, ask it") and merged with
  workspace pull request 248, and its SPEC.md and design list the entry
  among their interfaces.
- **C-016** records where a project keeps its eval disclosures and that
  the site shows them (site S-7, R-081; site P-021). The file is
  `<project>/evals/DISCLOSURES.md` on `main`, in Markdown, written by the
  project alone. It lists every relaxation of the project's eval checks,
  every case changed after a failed run, the settings that make a run
  repeatable, and every change to the feature made after reading its eval
  cases, each with its date and the amendment or contract version that
  made it. The site shows the file whole on the project's eval page,
  before the history, and links it from every run page before the
  scores; where no file exists, it says nothing about disclosures.
  Why: the owner's standing rule that every relaxation and every change
  made after a failed run is disclosed, so a reader can judge the
  numbers; C-010 carries no such field. It becomes Active when its first
  provider, `ask-boris`, agrees and its documents refer to the file
  (D-069); `site` has agreed through S-7. Active since 2026-12-08:
  `ask-boris` agreed in its S-65, approved by the owner through the
  coordinating session on 2026-12-08 ("Yes, approve S-65 and merge 268")
  and merged with workspace pull request 269, which also added
  `ask-boris/evals/DISCLOSURES.md`; its SPEC.md and design list the
  entry among their interfaces.

## Column guide

- **ID**: `C-NNN`, assigned in order, never reused.
- **Interface**: one line naming what crosses the boundary.
- **Provider**: the project that implements and owns the interface.
- **Consumer(s)**: the projects that depend on it.
- **Schema location**: path to the schema or spec that defines it, inside the
  provider's repository.
- **Status**: Proposed, Active, Deprecated or Removed.
- **Recorded**: date the entry was added (YYYY-MM-DD).

## Working against a contract

Once a contract is Active, the provider and each consumer run the same contract
tests against the schema. A consumer builds against a fake provider that
satisfies the schema, so neither side waits for the other.

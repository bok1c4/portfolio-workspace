# C-011: Database access

How a project gets Postgres with vector search from platform, in
development and in production, and what it may do with it.

- Contract: C-011, "Database access: how a project gets Postgres with
  vector search in development and in production, who creates its tables,
  and how it receives its connection details" (../../shared/CONTRACTS.md)
- Version: 1.1
- Status in the register: **Active** since 2026-12-07 (D-069): approved by
  the owner on 2026-12-07 in the coordinating session ("Yes, approve
  C-011"), agreed by `ask-boris`, its consumer, the same day to every rule
  of version 0.2 with no change to the text, and registered at this
  location by the coordinating session (workspace pull request 205;
  ../OPEN_QUESTIONS.md, P-021). It rests on R-057 to R-062 of ../SPEC.md
  (amendment S-10, approved 2026-12-06) and on ../docs/design-databases.md
  (approved 2026-12-06). A change to it is agreed by platform and every
  consumer whose approved spec refers to it, and versioned by
  "Versioning" below.
- Written: 2026-12-06, at the owner's word in chat ("Yes, draft both").
- Amended: 2026-12-06, version 0.2, with what the Neon development
  database showed the same day (task T-26; OQ-070) and the owner's
  decisions on the design. Settled: pending points (a) to (e) of version
  0.1; C011-7 and C011-14 confirmed; C011-10 loosened for prepared
  statements of the protocol; C011-15 given the plan's figures; C011-21
  given its spelling. No rule was taken away and no name changed.
- Amended: 2026-12-07, version 1.0, on becoming Active. No rule changed:
  only this header, the note on C011-22 and "Pending questions", which
  still called settled points pending.
- Amended: 2026-12-09, version 1.1, with platform's S-18 (R-084; OQ-092),
  approved by the owner in chat ("Approve, ask for 12 days"): C011-12
  and C011-19 allow the daily purge, and C011-23 is new. `ask-boris`
  agreed through its session the same day to the purge rules (the
  command, its settings, exit statuses and output); its agreement to
  C011-23's last sentence, on the threshold, is awaited, and this
  version is not merged before it. No rule a conforming
  consumer follows was taken away and no name changed.
- A figure about the provider that platform has not seen on its own
  database says "Unconfirmed". A rule that rests on a point nobody has
  decided says "pending" with the letter of OQ-068 in
  ../OPEN_QUESTIONS.md.

## Purpose

A project that keeps data in Postgres does not create a database, an
account or a role. Platform provides them; the project brings its own
tables and its own migration, and receives two connection keys.

## Provider and consumers

- Provider: `platform`.
- Consumer today: `ask-boris` (its index and its table of daily numbers).
  Any later project that keeps data in Postgres becomes one by an entry in
  the register.
- Hosted on Neon (owner, 2026-12-06, OQ-067). A consumer needs nothing of
  Neon's own: it speaks plain Postgres.

## Requirements carried

Platform's R-057 to R-062 and R-084. For `ask-boris`: its
SPEC.md "Interfaces" (the five points of C-011), R-018, R-024 and R-047.

## Out of scope

- A project's tables, indexes, queries and migration files: the project's.
- Backups and recovery (C011-16).
- Any use from a browser, and any HTTP interface to the database.
- A stand-in for tests in memory: a project keeps its own, as `ask-boris`
  does behind its `IndexStore`.

## Words used here

- **Database**: one Postgres database of one environment, shared by every
  consuming project.
- **Schema**: a project's own namespace inside a database.
- **Serving role**, **writer role**: the two roles of C011-4.
- **Pooled address**, **direct address**: the two host names of C011-8.

## Rules

### What exists

- **C011-1** There is one database for development and one for production,
  each the database `portfolio` of a Neon project of its own:
  `portfolio-dev` and `portfolio-prod`, both in Frankfurt. They share no
  role, no password, no data and no monthly allowance (owner, 2026-12-06,
  design decision (a)). `portfolio-prod` is created at go-live (decision
  (b)); until then a consumer has development only.
- **C011-2** The engine is Postgres 18 (18.7 on 2026-12-06). The minor
  version moves with the provider; a new major version is a new version of
  this contract.
- **C011-3** The extension `vector` is present in both databases, version
  0.8.7 on 2026-12-06, in the schema `public`. The type `vector` and its
  distance operators can be used by both roles without naming a schema. A
  consumer MUST NOT rely on any other extension; one is added by a change
  to this contract. Seen on Neon: the extension was already present in a
  new database, and platform's setup leaves it as it finds it.

### Schema and roles

- **C011-4** For each consuming project platform creates, in each
  database: a schema named after the project with `-` written as `_`
  (`ask_boris`); a writer role `<schema>_writer` that owns the schema; a
  serving role `<schema>_serving` that may use the schema and has no
  right on any table until the writer role grants one. Done by
  `platform/scripts/database-setup.sh`, which the owner runs. Neon's
  administrator is not a superuser, so the setup gives it the right to
  act as the writer role (`SET ROLE`), which it needs to hand the schema
  over; the writer and serving roles get no right from that.
- **C011-5** A consumer MUST keep everything it creates inside its own
  schema. Both roles have that schema first on their search path, set on
  the role, so it holds on the pooled address too. Confirmed on Neon.
- **C011-6** A consumer's migration, run as the writer role, grants the
  serving role what the serving process needs and nothing more. It MUST
  NOT grant the serving role the right to delete from, truncate, alter or
  drop a table, or to create anything. What it grants is listed in the
  consumer's design, table by table.
- **C011-7** Neither role can create a role or a database, create
  anything in `public`, see another project's schema, or act as the
  database's administrator; neither is a member of Neon's
  `neon_superuser`. Platform keeps the administrator role, outside every
  GitHub environment and host, and uses it only to carry out C011-4.
  Confirmed on the Neon development database on 2026-12-06, and tested on
  every change by `platform/scripts/database-setup_test.sh`.

### Connecting

- **C011-8** A consumer receives two keys per environment, each a complete
  Postgres connection address with the role's password, and reads them
  under these names (agreed with `ask-boris`, 2026-12-06):

  | Variable | Role | Address | Who is given it |
  | --- | --- | --- | --- |
  | `DATABASE_URL` | serving | pooled | The deployed service (production); the eval run and the owner's machine (development) |
  | `DATABASE_WRITER_URL` | writer | direct | The job that runs the migration and the index update; never the deployed service |

  Where they are kept: in development, the GitHub environment
  `development` as `<PROJECT>_DATABASE_URL_DEV` and
  `<PROJECT>_DATABASE_WRITER_URL_DEV`; in production, the serving address
  on the project's Railway service as `DATABASE_URL`, and the writer
  address in the GitHub environment `production` as
  `<PROJECT>_DATABASE_WRITER_URL_PROD` (owner, 2026-12-06, OQ-071). The
  workflow step that runs a consumer's command hands each over under the
  name the consumer reads; a consumer never reads a name with the ending.
  A consumer lists the names it reads under `keys` in its project
  description (C-001). It MUST NOT build an address from parts, and MUST
  NOT write an address, or an error text that may hold one, to a log, a
  span or a response.
- **C011-9** Every connection uses TLS (`sslmode=require` in the address
  platform hands over); the provider refuses one without it.
- **C011-10** The pooled address shares server connections between
  transactions. Through it a consumer MUST NOT depend on anything that
  outlives one transaction: session settings (`SET`), session-level
  advisory locks, `LISTEN`, temporary tables kept across transactions, or
  statements prepared with SQL's `PREPARE`. Statements prepared by the
  client library through the protocol (psycopg 3's default) are allowed:
  Neon's pooler keeps up to 1,000 of them per connection. Unconfirmed:
  platform has not run psycopg's protocol-level statements through the
  pooled address; a consumer that sees "prepared statement does not
  exist" sets `prepare_threshold=None` and reports it.
- **C011-11** The direct address is a session of its own and allows all of
  that. It is for the writer role's work only.
- **C011-12** A serving process MUST open its connection inside the
  handling of a request and close it before that handling ends, and MUST
  NOT keep a pool, a keep-alive or a timer that connects (platform R-062;
  `ask-boris` R-024). A consumer MUST NOT connect on a schedule, except
  through the daily purge of C011-23, which platform runs.
- **C011-22** A deployed service may connect while handling a visitor's
  request only after a model call of that request has been answered
  through C-009. Before that point, and for any request that makes no such
  call (a health check, a ready check, a request refused for its origin,
  its form or a limit), it MUST NOT connect. A process MUST NOT connect
  when it starts or wakes. A job (an index update, a migration, an eval
  run, a test) may connect; it is started by the gate or by the owner,
  never by a visitor. Why: every connection keeps the database awake for
  at least 5 minutes, and its hours are counted (C011-15); C-009's
  per-visitor limit and daily cap then bound how often a stranger can
  cause one. Worded with `ask-boris` on 2026-12-06 (its OQ-061), which
  changes its ready check, the order of a question's steps and where it
  records a day's use to meet it; those changes are its amendments S-29 to
  S-32, approved by the owner on 2026-12-06. A consumer whose requests call no model needs a
  change to this rule before it may connect.
- **C011-13** A database may be asleep: it sleeps after 5 minutes without
  a connection (fixed on the free plan) and wakes on the next one. A
  consumer MUST allow a connection attempt at least 5 seconds (starting
  value) and treat a failure to connect as "the database cannot be
  reached", not as an error of its own code. A connection left open
  across a sleep is closed by the provider; C011-12 means a consumer never
  holds one. Unconfirmed: the wake takes "a few hundred milliseconds" by
  the provider's account; platform has not measured it from GitHub or
  from Railway. With the database awake, one statement took about 0.6
  seconds from the owner's machine, the client's own start included.

### Limits

- **C011-14** A consumer holds at most 5 connections at once with the
  serving role and 1 with the writer role, in each environment (starting
  values). The provider's ceilings at the size of C011-15, as its console
  states them for `portfolio-dev`: 105 direct connections and 10,000 on
  the pooled address.
- **C011-15** Each database runs at a fixed size of 0.25 compute units
  (set by platform, confirmed possible on the free plan on 2026-12-06), so
  an hour awake costs a quarter of a compute-hour. The free plan gives
  each Neon project 100 compute-hours a month, about 400 hours awake, and
  1 GB of storage shared by every project in that database. When the
  storage is full, a write that needs room fails; when the hours are used
  up, the database cannot be reached until the next month and nothing is
  bought. A consumer states in its design how much it expects to keep, and
  MUST handle a failed write without losing what was there. C011-12 and
  C011-22 exist to stay below the hours; they cannot rule it out, because
  questions inside the daily limits, spread over a day by many callers,
  can also keep a database awake. Platform reads the hours used each day
  without connecting and warns when the month's pace would pass the
  limit (R-061; task T-30, not built).
- **C011-16** Platform promises no backup. Neon keeps 6 hours of history
  on the free plan, which platform does not use as a backup (owner,
  2026-12-06, design decision (f)). For each table a consumer's design
  says either how it is rebuilt or that its loss is accepted.

### Changing the schema

- **C011-17** Platform never creates, changes or reads a consumer's
  tables. The consumer's migration does, as the writer role, in the same
  job as its index update or before it.
- **C011-18** A migration MUST be safe to run again on a database it has
  already been applied to, and MUST leave the version of the service that
  is still serving able to work until the new one serves.
- **C011-19** The production writer key exists only in the `production`
  environment of GitHub and is used only by the job on `main` that runs a
  consumer's migration and index update, and by the daily purge job of
  C011-23. The migration job is built at go-live
  (owner, 2026-12-06, design decision (e); `ask-boris` OQ-043; platform
  OQ-064 (l)). In development the writer key is given to the eval run.

### Data

- **C011-20** What a consumer keeps is governed by its own spec and by the
  workspace's rules: no client or employer data; no text of a visitor's
  question or of an answer in production (platform R-046). The development
  database holds only synthetic data and material D-049 allows; it is
  never a copy of production.

### Tests

- **C011-21** A consumer's tests that need a real Postgres start one with
  `platform/scripts/test-database.sh <command>`: it runs the command with
  `TEST_DATABASE_URL`, an administrator's address on the loopback address,
  and removes the database when the command ends. It is the same major
  version and `vector` version as C011-2 and C011-3, from an image named
  by its digest, and holds no key of any environment. It needs Docker,
  which the gate's `tests` job has; in the gate a missing Docker is a
  failure, never a skip. A consumer's tests create the schema and the two
  roles themselves, with `platform/scripts/database-setup.sql` or as
  C011-4 describes them. No field in the project description is needed,
  so C-001 does not change. Unlike Neon, the image's own loopback
  connections are not asked for a password; a test that proves a
  password is checked connects to the container's network address.

### Purge

- **C011-23** A consumer may agree one purge command with platform, for
  data it promises to delete after a time. Platform runs it once a day in
  production (R-084), on `main`, from the consumer's folder, in the
  environment the consumer's eval run uses (`evals/bin/install.sh
  <project>`), with `PLATFORM_ENVIRONMENT=production` and
  `DATABASE_WRITER_URL` (the production writer address) and no other key.
  The command MUST exit 0 when done, 1 when it failed and 2 when it did
  not start; MUST NOT print a question, an answer, an address or a key;
  holds at most the one writer connection of C011-14; and calls no model.
  A run is not guaranteed at a fixed minute, and GitHub may drop one, so
  a consumer sets its threshold so that a run up to a day late still
  keeps its promise. For `ask-boris`: `python -m ask_boris.question_log
  purge`, for its question log (its S-72).

## Conformance

| Check | Proves | Where |
| --- | --- | --- |
| The two roles' rights, read from the catalogue, and every refusal | C011-4 to C011-7 | `platform/scripts/database-setup_test.sh`, on every change, against the image of C011-21; tried by hand on the Neon development database on 2026-12-06 |
| Setup safe to run again; `--rotate`; a run that stopped half way | C011-4 | The same |
| Development keys are refused by production | C011-1 | Not testable until `portfolio-prod` exists |
| A service that connects per request sleeps | C011-12, C011-22 | Platform's sample service on Railway (task T-31); not written |
| The consumer's grants match its design | C011-6 | The consumer's tests under C011-21 |
| The daily purge runs the agreed command with only its two settings | C011-23 | `internal/gateworkflow`, when the job is built; the command's own exit statuses, in the consumer's tests |

## Versioning

As in C-009: `major.minor`, `0.x` while Proposed, `1.0` when Active. A
change a conforming consumer would fail after raises the major number: a
renamed variable or role, a removed right, a lower limit, a new major
version of Postgres. A new extension or a higher limit raises the minor
number. Moving to another provider that keeps every rule is not a change.

## Pending questions

None. Settled: (a) two projects; (b) Postgres 18, `vector` 0.8.7; (c) the
names, agreed with `ask-boris`; (d) the job that holds the production
writer key; (e) how a project gets a test database; (k) the changes
`ask-boris` makes to meet C011-22 (its S-29 to S-32, approved 2026-12-06).
Still to be seen, not decided, under OQ-068 and OQ-070 in
../OPEN_QUESTIONS.md: the wake time (C011-13) and protocol-level prepared
statements on the pooled address (C011-10).

## Sources

- The owner's decision for Neon and the options compared:
  ../OPEN_QUESTIONS.md, OQ-067; the design and its decisions, OQ-070; the
  secret names, OQ-071.
- What Neon showed on 2026-12-06: ../OPEN_QUESTIONS.md, OQ-070.
- `ask-boris/docs/design.md`, "Tables", "Deployment and operations";
  `ask-boris/OPEN_QUESTIONS.md`, P-008, P-010, OQ-040, OQ-043, OQ-061.
- Neon's documentation as read on 2026-12-06: plans, scale to zero,
  connection pooling, roles, the `vector` extension.

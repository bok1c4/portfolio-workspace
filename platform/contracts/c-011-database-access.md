# C-011: Database access

How a project gets Postgres with vector search from platform, in
development and in production, and what it may do with it.

- Contract: C-011, "Database access: how a project gets Postgres with
  vector search in development and in production, who creates its tables,
  and how it receives its connection details" (../../shared/CONTRACTS.md)
- Version: 0.1 (draft)
- Status: **Draft, not approved. Nothing may be built against it.** The
  register lists C-011 as Proposed with no schema location; this file is
  platform's proposal for it (../OPEN_QUESTIONS.md, P-021). It rests on
  R-057 to R-062 of ../SPEC.md (amendment S-10, approved by the owner on
  2026-12-06) and on no design: no database exists yet, and `ask-boris`
  has not agreed to it.
- Written: 2026-12-06, at the owner's word in chat ("Yes, draft both").
- Every figure about the provider was read from its own pages on
  2026-12-06 and has not been seen by platform on a real database. Such a
  rule says "Unconfirmed". A rule that rests on a point nobody has decided
  says "pending" with the letter of OQ-068 in ../OPEN_QUESTIONS.md.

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

Platform's R-057 to R-062. For `ask-boris`: its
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

- **C011-1** There is one database for development and one for production.
  They share no role, no password and no data. Pending (a): two Neon
  projects, as platform recommends, or two branches of one.
- **C011-2** The engine is Postgres. Pending (b): the major version, read
  when the databases are created and then written here; it changes only
  with a new version of this contract.
- **C011-3** Platform turns on the extension `vector` in both databases.
  The type `vector` and its distance operators can be used by both roles
  without naming a schema. A consumer MUST NOT rely on any other
  extension; one is added by a change to this contract. Pending (b): the
  extension's version.

### Schema and roles

- **C011-4** For each consuming project platform creates, in each
  database: a schema named after the project with `-` written as `_`
  (`ask_boris`); a writer role `<schema>_writer` that owns the schema; a
  serving role `<schema>_serving` that may use the schema and has no
  right on any table until the writer role grants one.
- **C011-5** A consumer MUST keep everything it creates inside its own
  schema. Both roles have that schema first on their search path.
- **C011-6** A consumer's migration, run as the writer role, grants the
  serving role what the serving process needs and nothing more. It MUST
  NOT grant the serving role the right to delete from, truncate, alter or
  drop a table, or to create anything. What it grants is listed in the
  consumer's design, table by table.
- **C011-7** Neither role can create a role or a database, see another
  project's schema, or act as the database's administrator. Platform keeps
  the administrator role and uses it only to carry out C011-3 and C011-4.
  Unconfirmed: that a role made with SQL on Neon has none of these rights
  by default.

### Connecting

- **C011-8** A consumer receives two keys per environment, each a complete
  Postgres connection address with the role's password, as an environment
  variable. Pending (c), the names proposed here:

  | Variable | Role | Address | Who is given it |
  | --- | --- | --- | --- |
  | `DATABASE_URL` | serving | pooled | The deployed service (production); the eval job and the owner's machine (development) |
  | `DATABASE_WRITER_URL` | writer | direct | The job that runs the index update and the migration; never the deployed service |

  A consumer lists the names it reads under `keys` in its project
  description (C-001). It MUST NOT build an address from parts, and MUST
  NOT write an address, or an error text that may hold one, to a log, a
  span or a response.
- **C011-9** Every connection uses TLS; an address that would connect
  without it is refused by the provider.
- **C011-10** The pooled address shares server connections between
  transactions. Through it a consumer MUST NOT depend on anything that
  outlives one transaction: session settings, session-level locks,
  `LISTEN`, temporary tables kept across transactions, or statements
  prepared on the server (with psycopg 3, `prepare_threshold=None`).
- **C011-11** The direct address is a session of its own and allows all of
  that. It is for the writer role's work only.
- **C011-12** A serving process MUST open its connection inside the
  handling of a request and close it before that handling ends, and MUST
  NOT keep a pool, a keep-alive or a timer that connects (platform R-062;
  `ask-boris` R-024). A consumer MUST NOT connect on a schedule.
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
  records a day's use to meet it; pending (k) until the owner has approved
  those changes there. A consumer whose requests call no model needs a
  change to this rule before it may connect.
- **C011-13** A database may be asleep: it sleeps after 5 minutes without
  a connection and wakes on the next one. A consumer MUST allow a
  connection attempt at least 5 seconds (starting value) and treat a
  failure to connect as "the database cannot be reached", not as an error
  of its own code. Unconfirmed: the wake takes "a few hundred
  milliseconds" by the provider's account; platform has not measured it
  from Railway.

### Limits

- **C011-14** A consumer holds at most 5 connections at once with the
  serving role and 1 with the writer role, in each environment (starting
  values). Unconfirmed, the provider's own ceilings: about 100 direct
  connections to a database and 10,000 clients on the pooled address.
- **C011-15** A database holds at most 1 GB for all projects together;
  when it is full, a write that needs room fails. A consumer states in its
  design how much it expects to keep, and MUST handle a failed write
  without losing what was there. A database runs at most about 400 hours a
  month; when they are used up it cannot be reached until the next month.
  C011-12 and C011-22 exist to stay below that; they cannot rule it out,
  because questions inside the daily limits, spread over a day by many
  callers, can also keep a database awake. Platform sets each database's
  size so that the month's allowance is not spent faster than one hour
  for an hour awake, reads the hours used each day without connecting,
  and warns when the month's pace would pass the limit (R-061). When the
  hours are used up, the consumer answers "the database cannot be
  reached" until the next month: nothing is bought. Both figures
  unconfirmed.
- **C011-16** Platform promises no backup. For each table a consumer's
  design says either how it is rebuilt or that its loss is accepted.

### Changing the schema

- **C011-17** Platform never creates, changes or reads a consumer's
  tables. The consumer's migration does, as the writer role, in the same
  job as its index update or before it.
- **C011-18** A migration MUST be safe to run again on a database it has
  already been applied to, and MUST leave the version of the service that
  is still serving able to work until the new one serves.
- **C011-19** The production writer key exists only in the `production`
  environment of GitHub and is used only by a job on `main`. Pending (d):
  which job that is (`ask-boris` OQ-043; platform OQ-064 (l)).

### Data

- **C011-20** What a consumer keeps is governed by its own spec and by the
  workspace's rules: no client or employer data; no text of a visitor's
  question or of an answer in production (platform R-046). The development
  database holds only synthetic data and material D-049 allows; it is
  never a copy of production.

### Tests

- **C011-21** A consumer's tests that need a real Postgres get one that
  lives for the length of the `tests` job: the same major version and
  `vector` extension as C011-2 and C011-3, an administrator's address in
  `TEST_DATABASE_URL`, no key of any environment. The tests create the
  schema and the two roles themselves, as C011-4 describes them. Pending
  (e): how a project asks for it, since a new field in the project
  description is a change to C-001, an Active contract.

## Conformance

| Check | Proves | Where |
| --- | --- | --- |
| The two roles' rights, read from the database's catalogue | C011-4 to C011-7 | Platform's test, on each database after it is set up; not written |
| A serving role cannot alter or drop | C011-6, C011-7 | The same |
| Development keys are refused by production | C011-1 | The same |
| A service that connects per request sleeps | C011-12 | Platform's sample service on Railway; not written |
| The consumer's grants match its design | C011-6 | The consumer's test against C011-21 |

## Versioning

As in C-009: `major.minor`, `0.x` while Proposed, `1.0` when Active. A
change a conforming consumer would fail after raises the major number: a
renamed variable or role, a removed right, a lower limit, a new major
version of Postgres. A new extension or a higher limit raises the minor
number. Moving to another provider that keeps every rule is not a change.

## Pending questions

All under OQ-068 in ../OPEN_QUESTIONS.md, by letter: (a) two projects or
two branches; (b) Postgres and extension versions; (c) the variable names;
(d) the job that holds the production writer key; (e) how a project asks
for a test database; (k) a ready check that does not read the database.

## Sources

- The owner's decision for Neon and the options compared:
  ../OPEN_QUESTIONS.md, OQ-067.
- `ask-boris/docs/design.md`, "Tables", "Deployment and operations";
  `ask-boris/OPEN_QUESTIONS.md`, P-008, P-010, OQ-040, OQ-043.
- Neon's documentation as read on 2026-12-06: plans, scale to zero,
  connection pooling, roles, the `vector` extension.

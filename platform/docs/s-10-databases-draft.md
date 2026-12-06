# Draft: spec amendment S-10, databases

- Status: **Draft, not approved.** Nothing in SPEC.md has changed. Only the
  owner approves a change to the spec; when the owner does, the text below
  is written into SPEC.md and this file is removed.
- Written: 2026-12-06, at the owner's word in chat ("Yes, draft both").
- Goal it serves: G-12 of BRIEF.md, added 2026-12-06.
- Open points it rests on: ../OPEN_QUESTIONS.md, OQ-067 and OQ-068.

The provider is Neon (owner, OQ-067). The requirements name it only where
the choice matters, and cite OQ-067 until D-002 and D-054 are amended
(P-020).

## What S-10 changes in SPEC.md

1. The header's "Amended" line gains S-10.
2. "This spec covers the minimal platform only: goals G-1 to G-4" becomes
   "goals G-1 to G-4 and G-12", and "Scope" gains:

   > - **G-12 Databases.** A project that needs Postgres with vector search
   >   gets a database in development and one in production, at a cost of
   >   0, and receives its connection details as keys.

3. Under "Out of scope", the bullet that begins "Databases. Platform will
   own the two Supabase projects" is replaced by:

   > - Of databases (R-057 to R-062): backups and recovery of a project's
   >   data; a project's own tables, queries and migrations; a database for
   >   anything on the laptop (stage 2); any database engine other than
   >   Postgres.

4. "Interfaces" gains a row:

   > | C-011 | Database access: how a project gets Postgres with vector search in development and in production, who creates its tables, and how it receives its connection details | Provides | R-057 to R-062 |

5. "Functional requirements" gains a group "Databases" at its end, after
   R-052, holding R-057 to R-062 below.
6. "Traceability" gains a row for each, "Not yet written".
7. The glossary gains "Serving role" and "Writer role" as defined in R-058.

No existing requirement changes. R-027 still refuses a database on
Railway; R-039 to R-041 already cover the new provider's keys.

## The new requirements

### R-057: A database in each environment

- Requirement: The system shall give a project that asks for one a
  Postgres database with vector search in development, and a separate one
  in production (D-054; owner, OQ-067).
- Why: G-12.
- Acceptance:
  - Given a project's keys for an environment, when it connects, then it
    can keep a row with a vector of 1,024 numbers and get back the rows
    nearest to a given vector, in order of distance.
  - Given a project's development keys, when they are used against the
    production database, then the connection is refused; and the same the
    other way round.
  - Given two projects with a database, when one connects with its own
    keys, then it can neither read nor change the other's tables.
- Verified by: test

### R-058: A serving role and a writer role

- Requirement: The system shall give a project two roles in each
  environment: a writer role, which creates and changes the project's
  tables and their content, and a serving role, which can do with the
  project's tables only what the writer role has allowed it, and can never
  create, alter or drop a table. Neither is an administrator of the
  database.
- Why: G-12. A service that faces the internet holds a key that cannot
  remove or reshape the data (requested by `ask-boris`, its P-010 (h)).
- Acceptance:
  - Given the serving role, when it tries to create, alter or drop a
    table, or to read a table it was not allowed, then the database
    refuses.
  - Given the writer role, when it tries to create a role, create a
    database or change another project's tables, then the database
    refuses.
  - Given a deployed service on Railway, when the key names it is given
    are read, then the writer role's key is not among them.
- Verified by: test

### R-059: Connection details are keys

- Requirement: The system shall hand a project its connection details only
  as keys: named in the project's description (R-001), listed in the key
  record (R-041), one set for development and one for production (R-039),
  and present in no file of the repository (R-040).
- Why: G-12, "receives its connection details as keys".
- Acceptance:
  - Given a project description that names a database key, when the key
    record is read, then it lists that key for the environments the
    project runs in.
  - Given a deploy of a project whose description names a database key
    the host does not hold, when the deploy runs, then it is blocked and
    the run names the key (R-006).
- Verified by: test

### R-060: A real database for a project's tests, without a key

- Requirement: The system shall let a project's test run in the gate use a
  Postgres with vector search that exists only for that run, holds no
  key of any environment, and is of the same major version, with the same
  vector extension, as the hosted databases.
- Why: G-12 and G-1: queries and migrations cannot be proven against a
  stand-in, and a pull request must reach no key (R-040; requested by
  `ask-boris`, its OQ-040).
- Acceptance:
  - Given a project that asks for it, when its tests run on a pull
    request, then they can connect, create tables with a vector column
    and search them, and the job reads no secret.
  - Given the run has ended, when a later run starts, then nothing of the
    earlier run's data is there.
- Verified by: test

### R-061: The databases cost nothing, and their use is measured

- Requirement: The system shall keep each database within its provider's
  free plan, and shall record each month how much of the plan's storage
  and running time each database used.
- Why: G-12, "at a cost of 0"; G-4 (D-044).
- Acceptance:
  - Given the monthly cost record (R-030), when it is read, then it holds,
    for each database, the storage used and the running time used, each
    beside the plan's limit, and a cost of 0.
  - Given a database that has used more than half of either limit
    (starting value), when the record is made, then it says so.
  - Given a day on which a database's running time so far this month
    would, at the same pace, pass the plan's limit before the month ends,
    when that day's reading is made, then the owner is warned that day.
    The reading itself does not wake the database.
  - Given a database that has used all of its running time, when a
    project connects, then it is refused until the next month, and nothing
    is bought.
  - Given nothing a project asked for, when a week passes, then platform
    itself has made no connection to a database on a schedule.
- Verified by: test, and by the owner's reading where the provider offers
  no API (D-058)

### R-062: A database does not keep a service awake

- Requirement: The system shall provide the database so that a Railway
  service which opens its connection inside a request and closes it before
  the request ends still sleeps when idle (R-026).
- Why: G-12 and G-4. Railway counts a database connection as activity
  (SQ-007).
- Acceptance:
  - Given a deployed service that has answered a request using the
    database, when no request arrives for the idle period of R-026, then
    the service is asleep.
  - Given a sleeping service and a database that has itself gone idle,
    when a request arrives, then it is answered; the time this takes is
    measured and recorded.
- Verified by: test on the deployed sample service

## Starting values and points proposed here

- "More than half" in R-061 is a starting value.
- 1,024 numbers in R-057 is the size of the embedding model of R-024.
- Added 2026-12-06 after the coordinating session's review: the last two
  criteria of R-061. A database that anyone can keep awake can use up its
  month; see OQ-068 (k).
- Proposed here, not decided anywhere: that a project's roles are two and
  not three; that backups are out of scope, so a project must be able to
  rebuild what it keeps or accept its loss (`ask-boris` can rebuild its
  index, not its table of daily numbers).

# Design: databases (platform, goal G-12)

- Status: Approved 2026-12-06 by the owner in chat ("Approve as
  proposed"), with the six proposals of "What the owner decides" as
  written. It is an addition to design.md, kept in this file.
- Spec: R-057 to R-062 of ../SPEC.md (amendment S-10, approved 2026-12-06)
- Contract: ../contracts/c-011-database-access.md, version 0.1, a draft
- Written: 2026-12-06, at the owner's word in chat ("Yes, start design")
- Open points: ../OPEN_QUESTIONS.md, OQ-068 and OQ-070

Every statement about Neon below was read from Neon's own pages on
2026-12-06. None has been seen on a real database, because none exists.
Task T-26 tries them first, and what it finds can change this design.

## Summary

Two Neon projects, one for development and one for production, each with
one Postgres 18 database and the `vector` extension. Inside each database
every consuming project has its own schema and two roles. A script the
owner runs creates them and writes the two connection addresses to a
git-ignored file, from which the owner pastes them where they are used.
Tests get a throwaway Postgres from a pinned container image. A daily job
reads each database's hours and storage through Neon's API, without
connecting, and warns before the month's hours run out.

Nothing runs on Railway for this, and platform keeps no service of its own.

## What the owner decides

Decided by the owner on 2026-12-06 as proposed, all six (OQ-070).

| | Decision | Decided, as proposed |
| --- | --- | --- |
| (a) | One Neon project per environment, or two branches of one project | Two projects. Each has its own 100 compute-hours, its own 1 GB and its own passwords, so development can never use up production's month |
| (b) | When the production database is created | At go-live, with the key rotation. Development now. Until then nothing of production exists, as with every other production key |
| (c) | Region | Frankfurt (`aws-eu-central-1`). The other choice in Europe is London; Railway's services are in EU West |
| (d) | A Neon API key in GitHub for the daily reading | One key per Neon project, scoped to that project, kept in the matching GitHub environment. Such a key can change the project's settings but not delete it. Without it the owner reads the two figures by hand (D-058) and the daily warning of R-061 cannot be met |
| (e) | Which job holds the production writer key | The job that runs a project's migration and index update on `main`, in the `production` environment, built at go-live (`ask-boris` OQ-043; OQ-064 (l)) |
| (f) | Backups | None. Neon keeps 6 hours of history on the free plan; a project rebuilds what it keeps or accepts its loss (C011-16) |

## Components

| Component | What it is | Where | Used by |
| --- | --- | --- | --- |
| Two Neon projects | `portfolio-dev`, `portfolio-prod`; one database `portfolio` each; compute fixed at the smallest size | Neon, created by the owner | every consumer |
| `scripts/database-setup.sh` | Creates the extension, and for one project its schema and two roles; safe to run again | `platform/scripts/` | the owner, by hand |
| `scripts/database_setup.py` | What the script starts: it reads the administrator's address, makes the passwords, runs the statements and writes the addresses. Python, standard library only (built 2026-12-06; the address has to be taken apart, which a shell script does badly) | `platform/scripts/` | the script |
| `scripts/database-setup.sql` | The statements the script runs, with the project's name as a parameter | `platform/scripts/` | the script, and the tests |
| `scripts/test-database.sh` | Starts the pinned Postgres image and prints its address | `platform/scripts/` | a project's test command |
| `platformctl database usage` | Reads hours and storage of one Neon project from Neon's API | `platform/cmd/platformctl` | the daily workflow |
| `database` job of the daily workflow | Runs the command for each environment and fails with a warning | `.github/workflows/` | the owner |
| A guarded check in the sample service | One request path that connects, reads one row and closes | `platform/examples/probe` | the sleep test of R-062 |

## Main flows

### Setting up a database (R-057, R-058)

1. The owner creates the Neon account and a project (checklist). Neon
   makes an administrator role and shows its connection address once.
2. The owner sets the compute's largest size to the smallest (0.25) in the
   project's settings. Neon's default lets a free database grow to eight
   times that under load, which would spend the month's 100 compute-hours
   eight times faster.
3. The owner runs `database-setup.sh <environment> <project>` with the
   administrator address in an environment variable of that one shell. The
   script never prints it.
4. The script runs `database-setup.sql`: `create extension if not exists
   vector`; the schema; the writer role, owner of the schema; the serving
   role, with the right to use the schema and nothing else; both with the
   schema first on their search path; no right for anyone else on the
   schema. Each role gets a random password of 32 characters made by the
   script.
5. The script writes the two addresses, pooled for the serving role and
   direct for the writer role, to `platform/keys/LOCAL-SECRETS.txt`, which
   Git ignores, and prints only their names. The owner pastes them
   (below), adds the entries to the key record, and the file is destroyed
   with `shred`.
6. Run again for a project that exists, the script changes nothing unless
   called with `--rotate`, which sets new passwords (key rotation).

The administrator address is kept by the owner only. It is in no GitHub
environment and on no host: nothing that runs by itself can create a role
or drop a schema.

### Where each key lives (R-059)

| Key | Development | Production |
| --- | --- | --- |
| Serving address | GitHub `development`, as `<PROJECT>_DATABASE_URL_DEV`; the owner's machine | Railway, as `DATABASE_URL` of the project's service only |
| Writer address | GitHub `development`, as `<PROJECT>_DATABASE_WRITER_URL_DEV`; the owner's machine | GitHub `production`, as `<PROJECT>_DATABASE_WRITER_URL_PROD` |
| Neon API key | GitHub `development`, as `NEON_API_KEY` | GitHub `production`, as `NEON_API_KEY` |

A GitHub environment is shared by every project, so the secret's name
there carries the project, and it ends in the environment, `_DEV` or
`_PROD` (`ASK_BORIS_DATABASE_URL_DEV`). The ending was decided by the
owner on 2026-12-06 ("Keep the _DEV names"), after the first two secrets
were stored that way: a name then says by itself which database it opens.
The workflow step that runs a project's command picks the name for its
environment and hands the value over under the name the project reads
(`DATABASE_URL`, C011-8), which is the same in both environments.
A project lists the names it reads in its
description; `platformctl keys check` compares them with the hosts as it
does for every key (R-006). The key record gains the provider `neon`,
with one entry per key and environment.

### A request that uses the database (R-062)

Nothing of platform's is in this path: the consumer connects to Neon's
pooled address directly, under the rules of C-011 (after an answered
model call, one connection, closed before the request ends). What
platform adds is the proof. The sample service gains one request path
that does what a consumer does, and that answers only a caller who sends
a secret the `confirm` workflow holds; any other caller gets "not found"
and causes no connection. The sleep test calls it, waits, and reads from
Railway that the service slept; then calls it again after the database
has gone idle too, and records the time the answer took.

### A project's tests (R-060)

`test-database.sh` starts `pgvector/pgvector:0.8.7-pg18`, named by its
digest, with Docker, on a port of the loopback address, with a password
made for that run, and prints `TEST_DATABASE_URL`. A project's test
command calls it when it has tests that need a real Postgres; those tests
then run `database-setup.sql` themselves and work as the two roles. In
the gate the `tests` job already has Docker and reads no secret. On a
machine without Docker the script fails with a message; the project
decides whether its command then fails or leaves those tests out, and in
the gate it must fail. The container is removed when the command ends.
This needs no new field in the project description, so C-001 does not
change (OQ-068 (e)).

Platform's own tests use the same script to prove the setup: the rights
of both roles read from the catalogue, and each refusal of R-058.

### The daily reading (R-061)

Once a day, in the workflow of task T-18, `platformctl database usage`
asks Neon's API for one project and reads the compute time used since the
period began, the period's start, and the storage size. It connects to no
database. It fails the job, which mails the owner, when either holds:

- the hours used so far, carried forward at the same pace to the period's
  end, pass the plan's 100 compute-hours;
- more than half of the hours or of the 1 GB is used (R-061).

At the month's end `platformctl record` (T-19) writes both figures into
the monthly cost record beside their limits, with a cost of 0.

When the hours are used up the database cannot be reached until the next
period. Nothing is bought; consumers answer "unavailable" (C011-15).

## How each requirement is met

| Requirement | Met by | Task |
| --- | --- | --- |
| R-057 A database in each environment | Two Neon projects with `vector`; separate roles and passwords per environment; one schema per project | T-26, T-27 |
| R-058 A serving role and a writer role | `database-setup.sql`; its tests against the throwaway Postgres; the writer address is never a Railway variable | T-27, T-29 |
| R-059 Connection details are keys | Names in the description, entries in the key record, values only in GitHub environments, Railway and the owner's machine | T-29 |
| R-060 A real database for tests, without a key | `test-database.sh` and the pinned image | T-28 |
| R-061 Cost 0, use measured | `platformctl database usage`, the daily job, the monthly record | T-30 |
| R-062 A database does not keep a service awake | C-011's connection rules; the guarded check in the sample service and the sleep test | T-31 |

## Test strategy

| What | How | Needs |
| --- | --- | --- |
| The setup statements and both roles' rights | Platform's test command runs them on the throwaway Postgres, twice, and reads the catalogue | Docker; no key |
| `platformctl database usage` | Unit tests on recorded answers of Neon's API: under pace, over pace, over half, a refused key, a missing field | no network |
| The same against Neon | The `confirm` workflow, by hand from `main`, development first | the development API key |
| The sleep test and the wake time | The `confirm` workflow against the deployed sample service | production keys, so at go-live |

## Key changes this design needs

All made by the owner; no value is typed by a session or written to the
repository.

1. A Neon account; its terms accepted.
2. Now: the development project, its administrator address (kept by the
   owner), a project-scoped API key, and for `ask-boris` the two role
   addresses, all in the `development` environment.
3. At go-live: the same for production; the serving address goes to
   Railway and not to GitHub.

## Risks

| Risk | Effect | What is done |
| --- | --- | --- |
| A stranger keeps a database awake | The month's hours run out; "unavailable" until the next month | C011-22; the daily warning; the smallest compute size. What is left is recorded in OQ-068 (k) |
| The compute cannot be fixed at the smallest size on the free plan | The hours are spent up to eight times faster under load | T-26 tries it first. If it cannot be set, the owner is asked before anything else is built |
| A role made with SQL cannot use the pooled address | The serving role would need the direct address, with its lower connection ceiling | T-26 tries it |
| Reading the project through the API wakes the database | The daily reading itself costs 5 minutes a day, about 2.5 hours a month | T-26 tries it; acceptable if so, and recorded |
| The usage figures of the API are "not for metering" | The warning is approximate | The monthly record also holds what the owner reads in Neon's console |
| Waking takes longer than a consumer's connection limit | The first question after a quiet time fails | T-26 and T-31 measure it from GitHub and from Railway; C011-13's 5 seconds is changed if needed |
| The API key can change the project's settings | A leaked key could raise the compute size or reset a password | It is in a GitHub environment restricted to `main`; it cannot delete the project; decision (d) |
| The image on Docker Hub is unreachable | Tests that need a database fail that run | Named by digest; a rerun; no fallback |

## Task breakdown

| Task | What | Requirements | Depends on |
| --- | --- | --- | --- |
| T-26 | On the development project: fix the compute at 0.25; make a role with SQL and connect through the pooled address; which role may create the extension; whether the API reads usage on the free plan and whether that wakes the database; the wake time from GitHub. Results into OPEN_QUESTIONS.md and C-011 | all | the owner's account and decisions (a), (c), (d) |
| T-27 | `database-setup.sql`, `database-setup.sh` and their tests | R-057, R-058 | T-28 |
| T-28 | `test-database.sh`, the pinned image, its use in platform's test command | R-060 | none |
| T-29 | The provider `neon` in the key record, the secret names, the mapping in the workflow's steps, the checklist and the rotation handbook | R-059 | T-27 |
| T-30 | `platformctl database usage`, the daily job, the two figures in the monthly record | R-061 | T-26; T-18 and T-19 for the workflow and the record |
| T-31 | The guarded check in the sample service, the sleep test, the wake time from Railway | R-062 | T-27, go-live |
| T-32 | C-011 brought to what T-26 found, agreed with `ask-boris`, put to the owner; the data register's answer for tables; the traceability table | all | T-26 to T-30 |

T-28 and the offline part of T-27 need no Neon account and can be built
as soon as this design is approved.

## Open questions

OQ-068 (the contract's pending points) and OQ-070 (the owner's decisions
(a) to (f) above, and what T-26 must find out).

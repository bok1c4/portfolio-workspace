# The count store

What the platform uses to count model calls against the daily shares and
the per-visitor limit, which counts a visitor's questions, 10 a day, and
the counted calls of each question, 6 (SPEC R-018 to R-025, R-048, R-053,
R-056; S-8, built in T-25). It is a
Cloudflare D1 database per environment, reached only through a Worker
(docs/adr/0006-count-store-behind-a-worker.md). The design is in
docs/design.md, "The count store Worker".

| Path | What |
| --- | --- |
| `schema.sql` | The tables and indexes, idempotent. The one definition of them, for an empty database. Schema version 2. |
| `migrations/` | Reviewed SQL that brings a database made at an earlier version up to `schema.sql`, one file per column `schema.sql` cannot add (see "Schema versions"). |
| `worker/` | The Worker, in TypeScript: `src/`, its tests in `test/` (with `test/fixtures/schema-v1.sql`, `schema.sql` as it was at version 1, for the migration tests), `wrangler.toml` with the `dev` and `prod` environments. |
| `examples/` | Request and answer examples, each naming the requirement it proves. They run against both the Worker and the Python fake, so the two cannot drift apart. |
| `measure/` | A throwaway Worker used once by the `confirm` workflow to time a call (OQ-047). Not part of the store. |

The Python fake of the Worker is in
`../lib/python/portfolio_platform_fakes/count_store.py`.

## Running the tests

`sh ../scripts/test.sh` runs everything. The Worker's tests need Node.js
22.12 or newer and are skipped with a message when it is missing; in CI they
always run. They use Cloudflare's local runtime with a local database and
need no account and no key.

## Deploying

Never by hand. The `cloudflare-dev` and `cloudflare-prod` jobs of
`.github/workflows/gate.yml` run `../scripts/deploy-count-store.sh` on a push
to `main` that touches this folder, when their switch is on
(docs/key-rotation.md, "Count store secret"). Every `wrangler` command needs
`--env dev` or `--env prod`: the top level of `wrangler.toml` is a
placeholder with no database.

Addresses: `https://counts-dev.bok1c4.workers.dev` and
`https://counts-prod.bok1c4.workers.dev`. Every call is refused without the
environment's `COUNT_STORE_SECRET`.

Production's switch, `PLATFORM_STORE_PROD_ENABLED`, was turned on at
go-live on 2026-12-09 at the owner's word, after the production
`COUNT_STORE_SECRET` was made and the production edit token was given
Workers Scripts Edit. From then on `cloudflare-prod` deploys `counts-prod`
on every push to `main` that touches the count store, after `cloudflare-dev`
passed on the same commit.
The first such push (2026-12-09) skipped it: its condition used
`success()`, which GitHub makes false when any job further up the chain was
skipped, and `evals` hangs below the skipped `judge`. The condition now names
each job it needs.
The production `COUNT_STORE_SECRET` got a new value on 2026-12-09, so the
Railway service `api` could hold the same one; the pull request that
recorded it touched this file so `cloudflare-prod` would set it on the
Worker.

## Schema versions

`schema.sql` declares its version (`-- schema_version: N`), the Worker's
`SCHEMA_VERSION` equals it, and `health` returns it; the deploy fails
unless the Worker it deployed answers this commit's version. There is no
migration tool and no table recording what ran (R-056: the store holds
only what the spec lists). The deploy script instead:

1. applies `schema.sql`, which creates any missing table and index;
2. for each `migrations/NNNN-*.sql`, in order, reads the columns of the
   table named on its `-- applies_when_missing: <table>.<column>` line,
   applies the file only if that column is missing, and reads the columns
   again, failing before the Worker is touched unless the column is there;
3. deploys the Worker and checks `health`.

So an empty database gets everything from `schema.sql`, a version 1
database gets the table `questions` from `schema.sql` and the column
`reservations.question` from `migrations/0002-questions.sql`, and a run on
a database already at version 2 applies nothing. The tests build a
database from `worker/test/fixtures/schema-v1.sql` and check that both
paths end in the same shape. Rules for a migration: it adds only what the
previous Worker never reads (a nullable column with no default), so the
previous Worker keeps serving until the new one is deployed; and
`schema.sql` never names a column a migration adds, since on an earlier
database `schema.sql` runs first.

Version 2 (T-25, S-8): `visitor_counts.n` counts questions, not calls. Rows
written at version 1 are kept as they are: a visitor's count of calls is
read as a count of questions (never fewer than the questions really
asked), and a reservation with no question gives back usage only. All of
them are gone after the next daily purge.

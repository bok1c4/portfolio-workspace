# The count store

What the platform uses to count model calls against the daily shares and
the per-visitor limit (SPEC R-018 to R-025, R-048, R-053, R-056). It is a
Cloudflare D1 database per environment, reached only through a Worker
(docs/adr/0006-count-store-behind-a-worker.md). The design is in
docs/design.md, "The count store Worker".

| Path | What |
| --- | --- |
| `schema.sql` | The tables and indexes, idempotent. The one definition of them. |
| `worker/` | The Worker, in TypeScript: `src/`, its tests in `test/`, `wrangler.toml` with the `dev` and `prod` environments. |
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

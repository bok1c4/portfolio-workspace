# ADR-0001: The count store is Cloudflare D1, reached over its REST API

- Status: Accepted
- Date: 2026-12-03
- Related: R-018, R-022, R-023, R-025, R-030, R-048, R-053, R-056, OQ-030, D-041

## Context

Daily counts and monthly records need a place that survives a sleeping
service and is shared by services, CI runs and the owner's machine (R-056).
Nothing stateful may run on Railway (D-041). The owner allowed one small
free store outside Railway, costing 0, chosen in this design (OQ-030). The
per-visitor counter must add and return in one step, or two services could
both let the eleventh call through.

Limits read from Cloudflare's documentation on 2026-12-03: D1 on the free
plan allows 5 million rows read and 100,000 rows written a day and 5 GB in
total; past a daily limit queries fail and nothing is billed. Workers KV
allows only 1,000 writes a day and has no atomic add.

## Decision

Use Cloudflare D1, one database per environment, called from the client
library and from `platformctl` through Cloudflare's REST API with a token
limited to that database, if Cloudflare allows such a limit (unconfirmed).
No service of ours sits in front of it.

## Alternatives considered

- **Workers KV.** 1,000 writes a day is below what the limits need (each
  model call writes at least twice), and it cannot add atomically.
- **A Cloudflare Worker in front of D1 or a Durable Object.** Faster and
  with a narrower interface than raw SQL, and its token could not read the
  tables directly. But it is one more thing to write, test, deploy and keep
  inside the Workers free limits, in a slice that otherwise runs no service
  of its own. Kept as the fallback if the REST API proves too slow or
  rate-limited, or if a token cannot be limited to one database (task
  T-02); that would come back to the owner.
- **A hosted Redis with a free plan.** A new provider, two more sets of
  keys, and limits that were not checked. Cloudflare is already required
  for the gateway.
- **Supabase.** The owner placed the databases in a later slice (OQ-025).

## Consequences

- No new provider and no new account.
- Each model call makes three or four HTTPS calls to Cloudflare's API before
  and after the gateway call. Their latency is not known until T-02.
- A service holds a token that can run any SQL on its environment's
  database, so a faulty service could damage the counts. Accepted: the
  services are ours, and the database holds nothing else.
- The store also holds the day's salt and the limits in force, which
  spec change S-2 allows (approved by the owner on 2026-12-03).
- If T-02 fails, the fallback comes back to the owner.
- 2026-12-04: T-02 found both failure conditions (OQ-046), and the owner
  took the fallback. The database stays D1; how it is reached changes. See
  ADR-0006.

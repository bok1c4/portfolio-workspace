# ADR-0006: The count store is reached through a Worker

- Status: Accepted
- Date: 2026-12-04
- Related: R-018, R-022, R-025, R-053, R-056, ADR-0001, OQ-046

## Context

ADR-0001 put the count store on Cloudflare D1, reached over Cloudflare's
REST API, and named a Worker in front of D1 as the fallback if that proved
too slow or if a token could not be limited to one database.

The first `confirm` run (2026-12-03, development keys, from a GitHub
runner) found both:

- Each statement took 0.25 to 0.49 seconds in all, of which the SQL was
  under a millisecond. The design makes three or four store calls for one
  model call.
- The development D1 token read `counts-prod`. Cloudflare's D1 permission
  covers every database of the account.

The conditional add in one statement works as the design needs.

## Decision

Each environment gets one Cloudflare Worker, bound to that environment's
database and to nothing else. The client library calls the Worker, not
the REST API. One call to the Worker does everything one step of a model
call needs from the store.

The Worker accepts a call only with its environment's own secret. A
service holds that secret and no D1 token.

Decided by the owner on 2026-12-04.

## Alternatives considered

- **Stay on the REST API and send the statements together.** Less to
  build. Not tested that one call can carry several statements, and the
  token still reaches both databases.
- **Stay as designed.** About a second or more added to every model call,
  and a development token that can read production's salts and hashes.

## Consequences

- A second language in the platform: the Worker is JavaScript or
  TypeScript, with its own tests.
- One more thing to deploy, per environment, from CI. The edit token needs
  a permission to deploy Workers, which it does not have today; that is a
  key change for the owner.
- A new pair of secrets, one per environment, in the key record.
- The Workers free plan's daily request limit now bounds model calls. It
  is far above the daily budget of model calls, and is to be stated in the
  design with its figure.
- A service can no longer run SQL on the store, so a faulty service cannot
  damage the counts beyond what the Worker's calls allow. This removes a
  risk ADR-0001 accepted.
- The `CLOUDFLARE_D1_TOKEN` keys are no longer held by services. Whether
  they are still needed at all (for creating tables from CI) is settled in
  the design. Settled in the design's rewrite of 2026-12-04 (awaiting the
  owner's approval): no. Tables are created by the deploy jobs with
  `CLOUDFLARE_EDIT_TOKEN`, which already holds "D1 Edit", and `platformctl`
  calls the Worker; both D1 tokens are retired at the go-live rotation.
- Not measured yet: the time one call to the Worker takes. It is measured
  before the client is written.
- The design's sections "A model call" and "Deploy", and tasks T-11 and
  T-16, are rewritten for this before any of it is built.

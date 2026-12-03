# ADR-0002: One gateway per environment, in one Cloudflare account

- Status: Proposed
- Date: 2026-12-03
- Related: R-015, R-039, R-046, OQ-020, OQ-027, D-025

## Context

Production must store no prompt or answer text, and development may
(owner, OQ-020). Cloudflare's gateway logs requests by default. Logging can
be turned off for a whole gateway in its settings, or per request with a
header the caller sends (Cloudflare's documentation, read 2026-12-03). The
spec speaks of "one gateway" (R-015) and notes that two may be needed
(R-046). Free model allowances are counted per account.

## Decision

Create two gateways in the same Cloudflare account, `portfolio-dev` with
logging on and `portfolio-prod` with logging off. Each environment's client
library knows only its own gateway. R-015 says "the one gateway"; this needs the spec changed to "the one
gateway of its environment" (S-1 in the design), which the owner approves
or refuses with the design.

## Alternatives considered

- **One gateway, production sends the "do not log" header.** One forgotten
  header in one code path stores a visitor's text. A setting on the gateway
  cannot be forgotten by a caller.
- **Two Cloudflare accounts.** Would separate keys completely, but would
  also double the free allowance, which is not what the free plan is
  offered for, and the owner has not asked for it.

## Consequences

- Production text is kept out by configuration, checked after each deploy
  with a marker prompt (R-046).
- Both gateways draw on one daily allowance; the shares of R-023 and R-048
  keep them apart, not Cloudflare.
- Cloudflare's "AI Gateway Run" permission covers every gateway in an
  account, so a development token could technically call the production
  gateway. R-039's refusal therefore rests on our own check of the key's
  identifier against the key record.
  This is stated as a risk in the design.

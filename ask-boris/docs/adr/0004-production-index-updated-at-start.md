# ADR-0004: The production index is updated when the service starts

- Status: Proposed
- Date: 2026-12-05
- Related: R-015, R-018, R-019, R-024, D-041, D-045, D-048, D-060, OQ-024, OQ-043

## Context

Production has its own database and its own keys; CI runs are development
and hold no production key (D-045, D-048). The service holds nothing and
sleeps (D-041). After a deploy the production index must match the version
that passed the evals (R-018). Something must therefore embed changed
passages with production's keys and write them to production's database.

## Decision

The newly deployed service does it at start. The image carries the
passages and their hashes, computed at build time without a key. At start
the service compares its version with the index's in one query; when they
differ it embeds what changed, using production's share, writes it, and
only then answers the ready check.

## Alternatives considered

- **A deploy job writes the production index.** It would need production's
  gateway and database keys in a workflow job. The workflow is platform's
  (D-055), and today only its own jobs enter the production environment.
- **The eval job writes both indexes.** It runs with development keys and
  must not hold production's.
- **A protected request that starts an update.** Needs a secret of its own
  and something to send the request; the same result as doing it at start,
  with more parts.
- **Embed with development's share and copy the rows.** Mixes the two
  environments' data, which platform's design keeps apart.

## Consequences

- An ordinary update uses about 43 of production's 6,000 units a day, a
  full one about 195 (estimates). Whether production's share may be used
  this way is put to `platform` and the owner (OQ-043).
- A new version is not ready until its update is done. If production's
  share is spent, that is the next day; the page shows the service as not
  reachable meanwhile.
- A wake from sleep that is also a fresh start costs one extra query to
  compare versions.
- Rolling back a deploy updates the index back the same way.

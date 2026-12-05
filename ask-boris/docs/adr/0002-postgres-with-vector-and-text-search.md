# ADR-0002: The index in Postgres, searched by vector and by text

- Status: Accepted
- Date: 2026-12-05
- Related: R-018, R-019, R-024, R-036, R-041, D-002, D-028, D-041, D-054, C-011, OQ-019

## Context

The brief and D-002 put the index in Postgres with vector search on
Supabase, owned by `platform` (D-054). That database is not provided: C-011
has no schema and databases are not yet a goal of platform's approved brief
(platform OQ-061 (f), OQ-062 (a)). The service must hold nothing and sleep
(D-041). The corpus is small, under a thousand passages today. Many
questions name an exact identifier such as "D-047" or "R-022", which
embeddings match poorly.

## Decision

The index is one table in Postgres with an embedding and a text-search
column per passage. A question is searched both ways, 20 passages each,
and the two lists are merged by rank. Vector search is exact, with no
approximate index. All access goes through one store interface, with an
in-memory implementation for tests and dry runs.

Rows are keyed by content: an embedding per text and model, a passage per
passage hash, and a version as a list of passage hashes. A search reads
only the passages of one complete version. The serving process uses a
role that can only read the index; writing uses a separate role
(ADR-0004).

## Alternatives considered

- **Vector search only.** Simpler, but identifiers and names are found
  less reliably. Text search costs no model call.
- **A model that re-ranks the passages.** Better ordering at the cost of a
  third text call on every question; not affordable (ADR-0001).
- **The index as a file shipped inside the image, searched in memory.** At
  this size it would work, needs no database, and makes the index version
  equal the image's by construction. But the embeddings must be computed
  with a key and stored somewhere before the image is built; a pull
  request and the build have no key, and nothing in CI may write to the
  repository today (the same unsolved point as SQ-019). It also sets aside
  D-002 and D-054. Kept as the fallback if C-011 does not come: the store
  interface makes the change local.
- **A hosted vector service.** A new provider for a few megabytes of data,
  against D-002.

## Consequences

- Tasks that need the real store wait for C-011; everything else can be
  built against the in-memory store.
- Each question opens a connection for its retrieval step and closes it
  (R-024). The time that adds from Railway is not measured, and whether a
  pooled address exists is part of C-011.
- Two versions live side by side, so a new version can be written while
  the old one serves, and two eval runs cannot disturb each other.
- When the corpus grows past a few thousand passages, exact search should
  be measured again.

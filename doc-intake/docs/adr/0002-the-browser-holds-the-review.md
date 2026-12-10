# ADR-0002: The browser holds the review, and the id proves itself

- Status: Accepted 2026-12-10, with the design's approval
- Date: 2026-12-10
- Related: OQ-023, R-029, R-043, R-060, R-061, D-041, D-049

## Context

The owner chose that nothing of a visitor's corrections is kept on this
project's servers (OQ-023, "Yes, all five"), and a Railway service keeps
nothing stateful (D-041). Yet the backend must refuse a review item it did
not issue, one presented with another document, and one older than 24
hours, also after a restart (R-029, R-043). C-007's idempotency key must be
the item's id, at most 64 characters (C007-9).

## Decision

The extraction and the corrections live in the visitor's browser, in local
storage. A review item's id is issued by the backend and signed with a key
only the backend holds:

`r1.<document>.<issued, seconds, base 36>.<8 random bytes>.<HMAC-SHA256, first 16 bytes>`

with the random bytes and the MAC in URL-safe base 64, about 53 characters.
The MAC covers the version, the document, the time and the random part. An
id is issued only with an extraction, never for a read that ended in
another outcome. The backend verifies the MAC, compared in constant time,
the document and the time, by its own clock, on every request that names
an item, and stores nothing.

## Alternatives considered

- **A table of issued ids.** Needs a database, which the owner's choice and
  D-041 leave out.
- **An unsigned random id.** Cannot prove it was issued, so any caller
  could make drafts without a read, and R-043's bound is lost.
- **A signed token holding the extraction too.** Would let the backend
  check the values sent, but the visitor may change any value anyway
  (R-022), and the token would pass the 64 characters C-007 allows.

## Consequences

- A restart, a sleep or a second replica changes nothing.
- A closed and reopened browser keeps its items; another browser or a
  cleared one does not, which the notice says (R-067).
- The key is one more secret, `DOC_INTAKE_ITEM_KEY`. Rotating it makes
  every open item fail, which is acceptable for a demo.
- The values sent with an acceptance are not checked against the read.
  They are the visitor's to correct, and C-007 bounds what they can do.

# ADR-0003: The fixed set is generated, then committed

- Status: Accepted 2026-12-10, with the design's approval
- Date: 2026-12-10
- Related: OQ-006, OQ-012, R-002 to R-006, R-066

## Context

The documents are rendered from invented records, which are their ground
truth (OQ-006). The backend reads them, the review app shows them, and the
eval set names them. They must be the same in all three, and a rendering
must not drift between runs (R-002).

## Decision

A generator in `generator/` renders `documents/` from `data/`, with fixed
seeds and no dates or random ids in the files, so a second run gives the
same bytes. The rendered documents are committed. The backend package
reads them as package data; the review app copies the page images when it
is built.

## Alternatives considered

- **Render at build or at start-up.** Every build and every cold start
  would depend on fonts and libraries matching exactly, and a difference
  would change what the eval set measures without any file changing.
- **Render on request.** Slower reads, more memory on Railway, and the same
  drift.

## Consequences

- Under 3 MB of files in the repository.
- A change to a layout is a visible change to committed files, reviewed
  like code, and noted in the eval disclosures when it follows a run
  (R-075).
- A test regenerates the set and fails on any byte that differs, so the
  generator and the files cannot part.

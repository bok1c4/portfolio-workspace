# Bot brief for owner review

Give Boris a local, current and searchable copy of specifically approved public documentation. No write access to GitHub, AI key, hosted database or public web service is needed.

## Candidate command behavior

- discover lists public repositories for bok1c4 with pagination, recording candidates separately from approved sources. Never fetch unapproved document bodies. Reject forks and archives by default. Verify ownership and public visibility on every sync.
- sync --pinned bootstraps from the current C-015 selections. sync --head refreshes approved repositories. Both accept a pilot subset with a separate data root so a partial pilot cannot replace the full catalog.
- status shows last success, latest attempt, changed files, stale sources and snapshot ID. search runs offline and returns excerpts, paths and exact citation URLs. verify checks manifest, index and blob integrity offline.

## Sync sequence

1. Take a single writer lock. Read policy from a trusted local checkout. Preserve all explicit exclusions including employer/client material and development-only synthetic sources. Begin with the three external pilot entries only. Later review workspace paths individually before enabling the wide glob. Never take policy changes from downloaded content.
2. Resolve the current default branch and immutable SHA once. For pinned mode verify ancestry. Detect rewritten history, transfers and missing branches and flag them for review. Use timeouts and bounded retries with rate-limit backoff.
3. If SHA and policy match and cached objects verify, skip file retrieval. Otherwise inspect a filtered Git tree at that SHA, compare blob IDs and fetch only changed selected files where supported. Record transfer fallback if filtering is unavailable. Require external README.md. Limit file and total size, reject links, submodules, invalid UTF-8, traversal, control characters and case collisions. Never execute repository code.
4. Build a complete candidate in staging. Remove deleted paths, represent moves as remove plus add, reuse identical blobs and refresh citation metadata. Verify all rows, build the offline index, then rename staging and atomically replace CURRENT on the same filesystem.
5. On a transient fetch or validation error keep the last complete generation, report stale status and exit nonzero. On confirmed removal of approval or visibility, block access to that source immediately through a local deny list even if a refresh fails. Never expose historical snapshots directly. Clear a block only after review.
6. After repeatable manual runs, offer a user-level timer with a missed-run catch-up and lock. Keep logs local. A stopped timer must leave offline search functional.

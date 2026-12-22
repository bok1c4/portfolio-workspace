# Verification and rollback

Start with temporary local Git repositories and a fake listing. Use deterministic branch tips and a unique phrase in a README. Repeat the pilot read-only against the hashes in audit.json. Never edit a public repository to simulate updates.

| ID | Exercise | Pass condition |
|---|---|---|
| V1 | Bootstrap pinned pilot, then refresh to recorded heads | Three repositories, seven selected files. cross-shop README changes, scout provenance changes, website-scraper remains unchanged. |
| V2 | Repeat with identical refs, metadata and policy | Same manifest bytes and digest. Zero body downloads, text reprocessing and model calls. |
| V3 | Change only a rule, rename a selected file, delete another, change default branch | Removed content vanishes from current search. New path cites the right SHA. A missing required README fails safely. |
| V4 | Interrupt before pointer swap, inject rate limit, corrupt a blob, start concurrent writers | No partial generation becomes readable. Second writer exits cleanly. Integrity failure blocks bad reads. Recovery succeeds. |
| V5 | Simulate private transfer, revoked approval, malicious paths, symlinks, duplicate keys and synthetic content | No blocked text in search, draft or preview. No path escape. Denial survives fallback to an older snapshot. |
| V6 | Disconnect networking after sync and search a known phrase and a missing phrase | Expected passage and commit link for the first, explicit empty result for the second. No outbound connection attempts. |
| V7 | Rebuild local portfolio and query local Ask for a changed fact | Search, page source link and Ask citation reference the same full commit and document. Verify section text at that revision. Production C-006 fixture suite still passes. |
| V8 | Compare two snapshots twice, edit a draft, then change source again | Single draft, exact citations, author edits intact, review flag and no publication. |
| V9 | Update only the fixture README while a reader is open | Existing reader finishes on the old snapshot. New requests and rebuilt preview show the new phrase. Blog comparison shows the same revision. |
| V10 | Disable timer, restore a verified earlier pointer and rebuild preview | All readers agree on the earlier generation. Current revocations remain in effect. Normal production configuration and pins are unchanged. |

Record Git revisions, snapshot IDs, policy hash, file counts, bytes fetched, search hits, cited URLs, wall time, outbound requests and pass/fail per test. Save logs locally without credentials or question text. Run existing suites via ask-boris/scripts/test.sh and prtf npm test plus the fixture build and browser checks from .github/workflows/site.yml. Repeat with local mode unset. Report skipped checks explicitly.

Only the read-only audit described in 01 has been run. V1–V10 require the implementation.

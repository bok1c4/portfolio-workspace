# Candidate snapshot v1

Proposed interface only. Coordinate registration in shared/CONTRACTS.md before consumers depend on it. C-015 still controls published external sources.

| Location | Required content |
|---|---|
| CURRENT | One lowercase 64-character snapshot digest and newline |
| snapshots/<digest>/manifest.json | schema_version 1, policy_sha256, repositories array and documents array |
| blobs/<sha256> | Exact approved file bytes. Validate UTF-8 before accepting. |
| snapshots/<digest>/search.sqlite | Derived index tagged with snapshot digest and tokenizer version |
| runs/<run-id>.json | UTC start/end, previous and candidate digests, per-repo status, observed HEAD, counters and sanitized errors |

Repository fields are repository (owner/name), default_branch, commit (40 lowercase hex), description and language (nullable strings). Refresh descriptive metadata independently of Git HEAD. Document fields are repository, path (case-sensitive POSIX), kind (repository, other_repository or profile), sha256 (64 lowercase hex), byte_count and source_url. Join on repository for the exact commit. Key by repository and path. Use the run record for observation time. For example, see [the scout hashes](audit.json) where the two commit URLs differ and both README hashes agree.

Generate source_url from the allowlisted repository, full commit and percent-encoded path components. Add section anchors only at passage creation. Reject duplicate keys, missing parents, unsafe paths, malformed hashes, unknown major versions, inconsistent URLs and missing blobs. Never interpolate repository text into shell commands or render raw HTML.

Sort repositories by name and documents by repository then path. Hash the UTF-8 manifest serialized with sorted keys, no whitespace, ensure_ascii=False and no trailing newline. Include selection rules and extractor version in the policy digest. Exclude volatile check times, run IDs and derived indexes. Treat the producer's bytes as authoritative across languages. Readers resolve CURRENT once per operation and verify the manifest digest before reading.

A new commit with identical text changes provenance and the snapshot digest. It reuses blobs and text-derived work. Keep citation metadata separate from cached text. A repeated identical run writes only its run record. A removed document disappears from current search and remains in retained historical snapshots until purged. A policy revocation overrides history for all readers.

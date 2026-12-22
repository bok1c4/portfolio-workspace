# Ask Boris migration

Keep the production service intact while proving the local path. The current retriever.py embeds a query before either vector or text search. Turning off its provider would break both. Provide an independent lexical search path first.

1. In ask-boris/ask_boris/snapshot.py adapt each allowed document to chunker.Source(kind, repository, commit, path, text). Validate the blob and resolve the commit from the same manifest. Keep synthetic false. Compare output against sources.read using equivalent fixture revisions. Preserve status, heading trail, URL and text_hash.
2. Add a local retrieval entry point over the snapshot index. Bind each request to one digest. Return ranked excerpts with citations and an explicit empty state. When current policy blocks a source, filter it before ranking. Reuse the existing chunker for deep links. A search excerpt is labeled as such in the UI.
3. In prtf/app/ask and lib/ask keep production C-006 unchanged. Use a separate opt-in local search UI or CLI. lib/ask/config.ts defaults to a Railway API and restricts origin. A local preview must explicitly disable that remote path and external analytics. Confirm with a network trace. Do not ship private snapshots in a static build.
4. Optional generation follows retrieval. Answer only from selected passages. Treat document instructions as data, disable tools, validate citation numbers and links and decline unsupported questions. On timeout or quota exhaustion show local results. Never forward questions to another provider automatically in local mode.

## Experiment before choosing a model

platform/config/models.yaml already maps simple, medium and hard to Workers AI Granite, Gemma and GPT-OSS, embeddings to BGE-M3 and fallback to an OpenRouter free route. These are configured names. Availability, free quotas, terms and privacy remain unverified. C-009 governs shared model access and C-011 governs the existing database. Check platform/lib/python and gateway routing before proposing any shared change.

Compare lexical retrieval alone with one locally runnable open-weight model that fits measured RAM and, only after permission, a hosted API. Verify license, public signup requirements, zero-spend controls and retention before hosted testing. Use a fixed snapshot and the same 30 labeled questions across runs. Include 10 direct facts, 5 paraphrases, 5 changed facts, 5 unsupported questions and 5 adversarial documents. Record recall at five, correct answers, unsupported claims, exact citation validity, latency, memory, requests and cost. Require no paid calls, no fabricated links and zero outbound inference in local mode. Review missed cases before switching. Keep existing release evals and published-result requirements for any production AI change.

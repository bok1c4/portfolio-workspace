# Implementation sequence

Paths are proposed additions unless listed in the audit. Work one project at a time under the workspace scope rules. Write each failing fixture test before implementing its behavior. Map the IDs below to approved project requirements.

| Task | Depends on | Owner and files | Completion evidence |
|---|---|---|---|
| G0 | Owner review | Coordination reviews the bot brief, project boundary, candidate interface and shared/CONTRACTS.md. Create github-knowledge project documents through brief, spec and design gates. Record exclusions and cross-project agreements. | Approved scope and registered interface before consumers depend on it. Keep C-015 active. |
| G1 | G0 | github-knowledge/pyproject.toml, github_knowledge/{cli,policy,github}.py and tests/test_policy.py | Discovery and dry run show exactly the three pilot repos. Test master, pagination, exclusions and malformed pins. Compare glob fixtures with both existing readers. |
| G2 | G1 | github_knowledge/{sync,storage}.py and tests/test_sync.py | Pinned and HEAD snapshots pass V1–V5. A second identical run fetches no new bodies. |
| G3 | G2 | github_knowledge/search.py and tests/test_search.py | Offline search, verify and status pass V6. Report pilot results before expanding the allowlist. |
| S1 | G3 and site agreement | prtf/scripts/fetch-workspace.mjs, lib/build/manifest.ts, lib/workspace/repositories.ts, tests/build/repository-pages.test.ts | Explicit local preview consumes one digest and projects its selected files and commits together. Existing remote and fixture modes remain unchanged. |
| A1 | G3 and Ask agreement | ask-boris/ask_boris/snapshot.py, local search entry point and tests/test_snapshot.py | Compare passages, metadata and links with tests/test_sources.py and test_chunker.py fixtures. Pass V7 without model or database calls. |
| B1 | G3 | Local preview adapter and draft fixture described in 06 | V8 produces a reviewable draft and preserves edits. |
| G4 | S1, A1, B1 | Integration fixtures and optional user timer | V9–V10 succeed and rollback is demonstrated. |
| A2 | A1 and model decision | Ask, platform and evals in separate changes | Report the benchmark in 05. Any public release follows existing approval and deployment gates. |

## Site detail

For the three-repository pilot use a dedicated fixture workspace with just the pilot entries and a local results fixture. Materialize selected files under REPOS_DIR/<name> and a disposable copy of sources.yaml with matching snapshot commits. Never edit the real pin file. In full preview retain workspace and results metadata separately from the knowledge digest. Validate pin equivalence before rendering. Read the digest once during prebuild and pass the resolved directory through the build manifest. Check repository links and /build.json. A static site needs a rebuild to show a refresh. Keep the public build on the existing Git workflow.

## Scope estimate

The collector and offline search are the first deliverable. The larger uncertainty is preserving site version metadata and Ask release guarantees. Defer provider replacement, scheduling, full workspace ingestion and live blog integration until the pilot measures change volume, index size and refresh time. Re-estimate after G3.

# What is connected today

Baseline at portfolio-workspace f26b974 and prtf e48dc6f. Paths below are relative to those repositories. Audit date 2026-12-21.

| Observation | Consequence |
|---|---|
| The public GitHub user listing returned 38 repositories. All 13 repositories named in ask-boris/sources/sources.yaml were present. Eight of the 13 used master. | Resolve symbolic HEAD. Discovery does not grant permission to ingest the other 25. |
| The workspace pin 92286e8e differs from f26b974. The repository entry selected 104 Markdown files at HEAD and 60 paths differed across both trees. | The site may show newer workspace documentation than Ask Boris. Review the changes before promotion. Profile is a separate source. |
| cross-shop, fp-arena, MindLockr and PGPKeyTypeDetector each had one selected change, README.md. scout moved from 097f88ed to c031cc9e with identical selected bytes. Seven external refs matched. | Track ref movement separately from document changes. An intentional pin is valid even when behind. |
| The 12 external repositories selected 19 files at HEAD. Their 12 READMEs produced 246 passages with the current Python chunker. | Reuse the chunker and commit-specific citation rules. The other seven files were compared by tree object ID only. |

## Evidence and limits

[audit.json](audit.json) records full commit pairs, counts, differing paths, README digests and example links. Reproduce with the public user listing at https://api.github.com/users/bok1c4/repos?per_page=100 and git ls-remote for HEAD on each listed pin. Compare regular blob IDs from git ls-tree -r on both revisions using ask_boris.sources._selected for each repository entry. Use git show at each revision for the external READMEs and feed decoded UTF-8 to chunker.Source and chunker.chunk. Each passage URL included its source commit. The probe used temporary repositories and the local workspace Git tree. It did not run the release, model, database, default-branch ancestry validation or production API. Reproduce against the recorded hashes when HEAD changes.

## Code map

- prtf/package.json runs scripts/fetch-workspace.mjs before npm run build. It fetches workspace main, eval-results and external files at C-015 pins. scripts/timer-decision.mjs checks workspace and results every three hours via .github/workflows/site.yml. External HEAD changes alone do not trigger it. Local WORKSPACE_DIR, RESULTS_DIR and REPOS_DIR are fixture paths with placeholder version metadata. lib/workspace/repositories.ts rereads the pins and enforces route uniqueness. A new directory of files alone would leave stale commit labels.
- ask-boris/ask_boris/sources.py loads reviewed pins, checks ancestry, filters Markdown and separates profile and synthetic content. PublicGitHub.archive downloads whole archives. chunker.py builds passage links and text hashes. updater.py embeds missing text and completes a version. version_file.py ties pin changes to expected eval sources. None of these steps polls for new revisions.
- The Astro app at the studio-website repository generates language-specific JSON in src/pages/[lang]/knowledge.json.ts. src/scripts/site.ts searches locally. Both live /en/knowledge.json/ and /sr/knowledge.json/ returned 111 entries each. The services fragment is a UI example. Its data comes from studio files. Reuse the search pattern without importing studio content.
- shared/CLAUDE_HANDOFF.md records a December 9 production deployment and a 48/55 run after a provider capacity failure. It supersedes the older ask-boris/STATUS.md for that event. Current production health was not checked.

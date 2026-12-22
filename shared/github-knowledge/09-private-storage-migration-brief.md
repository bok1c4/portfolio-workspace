# Private storage migration brief

Status: proposed for owner review. This extends the local knowledge proposal to cover the workspace's shared data and inference dependencies.

## Goal

Run internal automation and assistant workflows against a private, locally hosted knowledge store. Keep editorially approved portfolio pages and published evaluation data on the existing static release path. The studio site is the visitor-facing entry point for the assistant. The retired portfolio assistant can supply historical test cases during migration.

The owner clarified that the intelligence we own is the collector, versioned source store, retrieval, and workflow logic. The first milestone can run without inference. Later, a model API or locally hosted inference can be chosen per approved workflow and data policy.

## First milestone

- Start with the three repositories already identified in the pilot: cross-shop, scout and website-scraper. Read approved documentation only.
- Store the first snapshots under a private directory on the machine running the pilot. The existing proposal defaults to `$XDG_DATA_HOME/portfolio-knowledge` or `~/.local/share/portfolio-knowledge`.
- Prove offline retrieval with SQLite excerpts and links to exact Git revisions. Compare a changed document, unchanged content at a new commit and an identical resync.
- Check that the private directory stays outside Git, public exports and CI artifacts. Keep an allowlist for material eligible for public responses, separate from internal-only sources. Client and employer material is outside the pilot.

## What migrates after the pilot

| Area | Next result |
| --- | --- |
| Portfolio and blog | Local preview reads one validated snapshot. Publishing uses a reviewed export containing only public material. |
| Studio assistant | Public service and project questions use approved sources. Internal content is available only to authenticated users with appropriate permissions. |
| Odoo and document workflows | Keep their existing approval and audit behavior. Review each workflow's data sources and dependencies separately before switching. |
| Evaluation and infrastructure | Compare results against a fixed test set, including unsupported questions and unapproved sources. Switch an approved workload after it meets the quality and privacy checks, with a rollback path. |

## Pending decisions

- Decide which later workflows benefit from local inference and which may send specifically approved excerpts to a model API. Keep network calls outside the first retrieval milestone.
- Confirm which host will run the initial private store and which approved sources should be added after the pilot. The pilot uses public fixtures and requires no private document import.
- Review the approved brief, requirements and design before implementing the shared interface. The working contract is still C-015 for published sources, and provider settings remain under the platform's existing decisions until the owner approves replacements.

## Pilot acceptance

An offline query returns the correct approved excerpt and an exact revision link. A refresh that fails leaves the last verified snapshot usable. The public build contains none of the private store. The pilot makes no hosted model calls and leaves the existing release pipeline available.

### Local proof

A one-off read-only probe used the cached approved README texts and the audited revisions of cross-shop, scout and website-scraper. It wrote six revision records and four distinct texts to the private pilot SQLite database. It fetched one changed README and verified its digest against the audit. Cross-shop had a text change, scout kept its text at a new revision, and website-scraper stayed unchanged. An offline query for `search` found exact-revision citations, with zero model calls.

The evidence lives at `$XDG_DATA_HOME/portfolio-knowledge/pilot/report.json` (default `~/.local/share/portfolio-knowledge/pilot/report.json`). The probe did not install a recurring job, integrate consumers, or exercise refresh recovery. Those still require the approved collector and snapshot contract.

### Studio assistant connected (2026-12-22)

At the owner's request the studio website now refreshes and searches the three approved READMEs itself (`src/lib/sources.mjs` and `src/lib/approved-sources.mjs` in the studio-website repository). It keeps its own SQLite file with approved public documents only, reads GitHub without a token every 6 hours, and links the exact lines at the exact commit. It does not read the pilot database. The snapshot contract, the portfolio preview and internal sources for signed-in users are still open.

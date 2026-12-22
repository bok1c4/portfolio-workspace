# Plan after the studio assistant

22 December 2026 · proposal for coordination and owner review. Read this first: where it differs from documents 01 to 09, this one is newer.

## What changed since the handoff

| The handoff of 21 December assumed | Now |
|---|---|
| Ask Boris is the assistant to migrate. | The owner retired it from the portfolio. Visitors are sent to the studio site's assistant, which the portfolio does not name. |
| The collector comes first, consumers later. | The studio site already collects, refreshes and searches the three pilot READMEs on its own (document 09, last section). |
| A model is chosen by an experiment in A2. | The assistant answers with quotes from the sources and no model. A model stays optional and needs the owner's decision per workflow. |
| There is no blog. | The portfolio has one, in Serbian and English, with articles kept as files in its repository. |

The portfolio work is open for review as [bok1c4/prtf#74](https://github.com/bok1c4/prtf/pull/74). The assistant is on the branch `feat/founder-portfolio` of `studio-website`, not pushed yet. Neither is merged or live, and the studio site is not hosted, so the portfolio shows its link as "Coming soon".

## The gap to close first

The workspace decides what the portfolio does, and its spec describes another site. Until that is settled, the portfolio branch should not be merged.

| The spec says | The branch does | Where to settle it |
|---|---|---|
| The "Ask" page answers through C-006 (R-042 to R-058). | `/ask` only forwards to the studio site. | Site amendment withdrawing or replacing those requirements |
| Languages other than English are out of scope. | Every main page also exists in Serbian under `/sr`. | Site amendment |
| No requirement mentions a blog. | `/blog` and `/sr/blog`, with interactive panels. | Site amendment, with who may publish and which sources count |
| R-079 describes five CVs. | Five CVs in each language, ten PDFs, with new headlines and wording. | Site amendment to R-079 |
| D-059 and D-067 put the assistant on the site and connect it to `ask-boris`. | The assistant belongs to the studio site. | Shared decision, then the state of C-006 |

## Order of work

| Step | Work | Done when |
|---|---|---|
| P1 | Owner decides the questions below. | Answers are recorded in `shared/DECISIONS.md`. |
| P2 | Site session writes the amendment for the table above. | The owner approves it and tests name the changed requirements. |
| P3 | Portfolio branch is reviewed, checked by its required checks and merged. | The live site matches the amended spec. |
| P4 | G0 to G3 of document 07, only if P1 keeps a shared collector. | V1 to V6 of document 08 pass on the three pilot repositories. |
| P5 | Portfolio preview and blog read the shared snapshot (S1, B1). | One commit is cited in the page, the search result and the draft. |

A1 and A2 of document 07 wait for the decision on `ask-boris`. C-015 and its pins stay in force for the portfolio throughout.

## Decisions for the owner

1. **One collector or two?** The studio site now does for three files what G1 to G3 describe. Recommendation: keep that one for the public assistant, and build the shared collector only when a second consumer needs it, such as blog drafts or internal documents.
2. **What happens to `ask-boris`?** The service, its database and its evals still exist, and the handoff of 9 December recorded it live. Recommendation: keep the code and published results as a finished project, and shut down the service once the portfolio no longer calls it.
3. **Which sources next?** Thirteen repositories are pinned for the portfolio and three are approved for the assistant. Recommendation: add the others README by README, after reading each.
4. **Where do internal documents live?** They need sign-in and permissions, which nothing here has. Recommendation: a separate project with its own brief.

## Before this folder is merged

- The next pin update of `ask-boris/sources/sources.yaml` would index these notes through `**/*.md`. Add an exclusion for `shared/github-knowledge/**` in that change.
- The portfolio site publishes Markdown under `shared/`. Merging makes these notes public pages, so the owner should agree to that or have them moved.

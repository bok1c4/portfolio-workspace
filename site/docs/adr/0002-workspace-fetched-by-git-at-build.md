# ADR-0002: The build fetches the workspace by Git, at fixed commits

- Status: Accepted
- Date: 2026-12-06
- Related: R-009, R-020, R-063, R-068, R-069, D-060, D-064, D-071, C-010, SQ-019

## Context

The site's pages are made from files in another repository: the workspace's
documents on `main` and the published results, which `evals` proposes to
keep on a branch `eval-results` (SQ-019). Both are public. The owner
decided that no key crosses between the two repositories (D-071). Results
are never removed, so their branch grows without end (C-010, rule C010-4).

## Decision

A build step fetches the workspace with Git, at two commit ids it is given:
`main` as a shallow copy, and the results branch without file contents, of
which only the files the build needs are then read. The two ids are written
into the built site (`/build.json`). When the results branch does not
exist, the results root is empty.

## Alternatives considered

- **A Git submodule in the site's repository.** Every change in the
  workspace would need a commit in the site's repository to move the
  pointer, by a job that can push there: a key, and a commit history full
  of pointer moves.
- **GitHub's API, file by file.** Without a key it allows 60 requests an
  hour from one address, far fewer than the files of one build.
- **A job in the workspace that copies files into the site's repository.**
  It needs a key of the site in the workspace, which the owner ruled out.
- **Fetching the whole results branch.** Simple, and fine for a year; then
  every build downloads everything ever published.

## Consequences

- No key and no rate limit: Git reads of a public repository.
- A build is repeatable: the same two ids give the same pages.
- The build depends on GitHub being reachable. A failed fetch fails the
  run and the live site stays as it was.
- The reader of results must know which files it needs before it reads
  them: every `index.json`, then the newest 200 runs of each project and
  the last run that passed (R-069).
- If `evals` and `platform` settle on another place than the branch
  `eval-results`, only this step changes.

# ADR-0006: A preview reads the deploy key only after the owner approves the run

- Status: Accepted
- Date: 2026-12-06
- Related: R-024, R-066, D-033, OQ-038, OQ-041; supersedes ADR-0004

## Context

ADR-0004 has the workflow build, measure and upload the site, with the
deploy key in two protected environments of the site's repository:
`production`, limited to `main`, and `preview`, used by a job that runs on
pull requests from branches of the repository.

The coordinating session's review found a gap after ADR-0004 was accepted.
A branch can change the workflow file itself. A changed workflow that names
the `preview` environment can read the key stored there, and it is the same
key that deploys production. The limit of `production` to `main` therefore
protects nothing while the same value sits where any branch can reach it.
R-066 and ADR-0004 read as if the key were out of reach of the
repository's code; for the preview path it was not (OQ-041).

## Decision

Everything ADR-0004 decided stands, with one change. The `preview`
environment requires the owner's approval for every run: no job reads the
key stored there until the owner has approved that run by hand. Given by
the owner in chat on 2026-12-06 ("Your approval per run").

For the record, the whole decision as it now stands: one workflow in the
site's repository; jobs without any key run the tests, build against the
real workspace, check accessibility on real pages and measure page scores;
the `deploy` job, which runs none of the repository's code, takes the key
from the `production` environment, limited to `main`, appends the
measurement to the branch `site-metrics` and uploads the built files; the
`preview` job does the same upload as a preview for a pull request from a
branch of the repository, after its tests pass and after the owner has
approved the run.

## Alternatives considered

- **A separate credential for previews that cannot deploy to production.**
  The cleanest, if the hosting offers one. Whether it does was not checked;
  if it does, it can be added on top of this decision.
- **No preview job that holds a key**: previews only after a merge, or
  none. It would undo the owner's choice to read new wording on a real
  address before merging (OQ-038).
- **Leave it as ADR-0004 had it**, because only the owner can push a
  branch there today. That rests on who has access staying as it is, and
  the repository is public.

## Consequences

- A change to the workflow on a branch cannot read the key by itself. It
  still can if the owner approves that run, so the approval is only worth
  something when the owner looks at whether the pull request touches the
  workflow before approving. The preview job's summary says so, and the
  site's CLAUDE.md gets the rule (task T-04).
- One click of the owner for each preview. A pull request nobody needs to
  see on a real address needs no approval and gets no preview.
- The owner's one-time steps grow by one: set the required approval on the
  `preview` environment before any key is stored there (OQ-018).
- The accepted text of ADR-0004 is left as it was and is marked
  superseded.

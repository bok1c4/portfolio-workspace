# ADR-0002: Published results live on their own branch, written by a second job

- Status: Proposed
- Date: 2026-12-05
- Related: R-027, R-033, R-034, R-035, R-037, C-010, D-060, SQ-019, OQ-025

## Context

D-060 says published results are files in this repository, apart from
`main`'s code, read by the site when it builds. SQ-019 asks where exactly,
and how a run writes there. The `gate` workflow's token is read-only, and
its own rules say no job that runs project code asks for more. The job
that runs an eval set holds development keys and runs the project's code.
The workflow belongs to `platform` (D-055), so this record is a proposal
to `platform` and the owner, not a decision `evals` can make alone.

## Decision

Results are kept at the root of a branch named `eval-results`, which holds
nothing else and shares no history with `main`. The `evals` job leaves its
result file as a workflow artifact. A second job, with no model key and
permission to write repository contents, fetches the artifact, runs the
harness's `publish` command from `main`, and pushes one commit to
`eval-results`. The job is told the project, the kind and the commit by
the workflow and `publish` refuses a file that says otherwise, because the
file comes from the process that ran the project's code. A rule on the
branch forbids forced pushes and deletion. `gate` and the deploy need this
job. The list of results is rebuilt from the result files on every
publish.

## Alternatives considered

- **A folder on `main`.** Not chosen: every result would be a commit to
  the protected branch, would start the gate again unless specially
  excluded, and would mix measured results into the history of the code.
- **The eval job itself pushes.** Not chosen: the job that runs project
  code and holds model keys would also hold write access to the
  repository, which the workflow's rules forbid for good reason.
- **Workflow artifacts or releases only.** Not chosen: artifacts expire,
  neither is "files in this repository" (D-060), and the site would need
  the GitHub API and possibly a token to list them.
- **The shared database or platform's count store.** Not chosen by the
  owner (evals OQ-012): it adds a key to the eval job and a running
  service between a result and its reader.

## Consequences

- Easier: the site reads plain files from a public branch with no key;
  history is the branch's own history; a push with the workflow's token
  starts no workflow, so the gate is not started again; the job that can
  write never runs a project's code.
- Harder: one job in the workflow gets permission to write repository
  contents. That permission cannot be given for one branch: the job could
  push to any branch no rule protects. It also goes against the workflow's
  rule that its token is read-only and no job asks for more, and against
  the check and the platform decision record behind that rule, so platform
  would have to supersede its own rule on purpose. What limits it: the job
  holds no model key and runs only the harness's `publish` from `main`;
  the token is on the push step only; `main` stays protected; the results
  branch has its own rule. What GitHub's branch rules can hold a
  workflow's token to has not been checked here.
- Two publishes at once must be retried one after the other.
- Still open: what starts the site's build after a new result (OQ-047,
  site OQ-017). It needs a key only the owner can create, and belongs to
  `site`.
- If `platform` or the owner refuses the write permission, SQ-019 is open
  again and R-033 to R-035 cannot be built. The other way known is a
  second public repository that holds only results, written with a key
  limited to it; that changes D-060 ("in this repository") and adds a key,
  so it is the owner's decision.
- Approving the design this record belongs to does not settle SQ-019. It
  settles what the harness writes and where it expects to read.

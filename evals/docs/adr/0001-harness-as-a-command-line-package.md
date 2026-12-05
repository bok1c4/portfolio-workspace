# ADR-0001: The harness is a command-line package run in the project's eval job

- Status: Accepted
- Date: 2026-12-05
- Related: R-001, R-005, R-024, C-005, D-053, D-063

## Context

A project's eval set must be run by one command whose exit status is the
verdict (R-001, R-024). The feature is called in process, with nothing
deployed (R-005; D-045), and models are reached only through platform's
Python library (D-053). `evals` deploys no service (D-063). Platform's gate
runs a project's `evals` command with `sh -c` in the project's folder and
reads the exit status.

## Decision

The harness is one Python package, `portfolio_evals`, in `evals/harness/`.
A project's `evals` command calls `evals/bin/run-evals.sh`, which builds a
throwaway virtual environment with platform's library, the harness and the
project's package, and starts `python -m portfolio_evals run`.

## Alternatives considered

- **A plug-in for a test runner**, with cases as tests. Not chosen: a
  test runner's exit status means "a test failed", and the harness needs
  three verdicts, thresholds per requirement, an allowance and a result
  file in a fixed format. Every one of those would be built against the
  runner's grain.
- **A service the gate calls.** Not chosen: D-063 says nothing is
  deployed, it would need hosting and a key path of its own, and it could
  not call a project's feature in process.
- **Each project copies the harness into its folder.** Not chosen: the
  point of D-010 is one harness, scored the same way for every project.

## Consequences

- Easier: one code path for CI, the dry run and the harness's own tests;
  no hosting; the gate needs no knowledge of the harness.
- Harder: every eval job installs Python packages, so the pinned
  requirements must be kept current, and installing platform's library
  from another project's folder has to work (design task T-03).
- The feature runs inside the harness's process: a feature that crashes
  the process takes the harness with it. The publish job then writes the
  result (ADR-0002).

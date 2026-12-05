# Status: evals

- Last updated: 2026-12-05
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04, amended 2026-12-04 |
| Spec | Approved 2026-12-04, amended 2026-12-04 and 2026-12-05 |
| Design document | Approved 2026-12-05 |
| Code | In progress: T-08 built; T-01 and T-06 each in part |
| Eval set and published result | None |
| Live deployment | None |

## Now

The build was started on 2026-12-05 at the owner's word. Built, with tests
written first:

- T-01, in part: the package `portfolio_evals`, the command
  `python -m portfolio_evals run <eval set file>` with `--dry`, the exit
  statuses of C005-11, `bin/run-evals.sh`, and the test command
  `bin/test.sh`. The command cannot run an eval set yet and ends with
  status 4 until it can.
- T-06, in part: ten of the eleven fixed checks of C005-7, as pure
  functions of a case's expected values and the feature's output.
  `citations_match` is not built: the contract does not say what kind of
  pattern it takes (OQ-049).
- T-08: the verdict. A case passes only if all its checks pass; a
  requirement is met by its threshold and its "must pass" cases; a
  finished run passed only if every requirement was met; the exit status
  follows the verdict.

Tests run on the standard library only, with no install and no network.
They are not run by the gate yet (see T-02 below); they are run by hand
with `sh evals/bin/test.sh`.

## Next

T-05 (reading a project's spec and its thresholds table) needs no install
and comes next. T-04 (the
eval set file) reads YAML, which is a third-party package, so it waits for
the go-ahead below.

## Not started, and why

- **The rest of T-01: `bin/install.sh` and `harness/requirements.lock`.**
  The harness has no third-party package yet, so there is nothing to pin.
  The first ones arrive with T-03 and T-04. Pinning needs each package's
  hash, read from the public package index, which is a download the owner
  has not been asked about yet.
- **T-02, the project description of `evals`.** Waits on `platform`: a
  description must name a deploy target and `evals` has none (P-006 (a);
  platform OQ-064). Until then the gate does not run the harness's tests.
- **T-03, installing platform's library from `evals/`.** Needs the
  packages platform's library depends on to be installed, which is the
  same download as above; and it is not known whether the library can be
  used from another project's folder (platform OQ-062 (k)).
- **T-07 and what follows it (T-09 to T-13).** Wait for T-03.
- **T-14.** Waits for T-03, and for the maker of the fallback model to be
  read from its provider's page (OQ-040).
- **T-18 and T-24, publishing.** Wait for T-11. The publish job and the
  results branch are platform's (P-010; SQ-019).

## Blocked on

- The owner: the go-ahead to read package hashes from the public index and
  to install the pinned packages on this machine for the tests.
- `ask-boris` and the owner: what a pattern of `citations_match` is
  (OQ-049).
- `platform`: P-006 (a), P-010, P-011, its OQ-062 (k), and its side of
  SQ-019 (all in its OQ-064, none built).

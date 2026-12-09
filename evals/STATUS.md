# Status: evals

- Last updated: 2026-12-09
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-04, amended 2026-12-04 |
| Spec | Approved 2026-12-04, amended 2026-12-04, 2026-12-05, 2026-12-06 and 2026-12-09 (S-23, S-26) |
| Design document | Approved 2026-12-05, amended 2026-12-09 (S-25) |
| Code | In progress: T-01, T-03 to T-14, T-18, T-24 and T-25 built; the run itself built up to the command |
| Eval set and published result | None |
| Live deployment | None |

## Now

The build was started on 2026-12-05 at the owner's word. Built, with tests
written first:

- T-01: the package `portfolio_evals`, the command
  `python -m portfolio_evals run <eval set file>` with `--dry`, the exit
  statuses of C005-11, `bin/run-evals.sh`, `bin/install.sh` with the
  pinned, hash-checked `harness/requirements.lock`, and the test command
  `bin/test.sh`. The command cannot run an eval set yet and ends with
  status 4 until it can.
- T-04: the eval set file. It is read as plain data, with no key twice,
  and every rule of C-005 that the file alone can show is checked before
  anything runs, each fault named with its case.
- T-03: platform's library and its fakes install from `evals/` and answer
  a text call and an embedding call on the fakes.
- T-05: a project's spec is read for its status line, its requirement
  headings and the one table under "Thresholds in force"; an eval set is
  refused unless every requirement it names is in the spec and its
  thresholds are exactly the spec's.
- T-06: the eleven fixed checks of C005-7, as pure functions of a case's
  expected values and the feature's output, each with the kind of output
  it applies to. Refusing an eval set for a check is T-04's.
- T-07: the runner. Entry points are found before any case; each case is
  run once, in order, with a copy of its input and nothing else; an
  ordinary error or a malformed output fails that case; the library's
  refusals pass through. The command refuses a faulty eval set with
  status 3.
- T-08: the verdict. A case passes only if all its checks pass; a
  requirement is met by its threshold and its "must pass" cases; a
  finished run passed only if every requirement was met; the exit status
  follows the verdict.
- T-09: the allowance. A meter adds up the units and fallback requests of
  the calls a feature reports; no case starts once 1,000 units or 5
  requests are used; an unreported call is counted as the largest
  reported. Preparation runs once and is measured apart against its
  `max_units`. What is left of the day answers "unknown" until platform
  offers the figure, so R-021 is not met yet. The usage file is T-25's;
  ending the run with a result is T-11's.
- T-10: what ends a run early. Each refusal or fault of the client library
  has its own reason and is never scored as a failed case; a deadline of
  25 minutes is looked at before every case and after the last; a
  watchdog thread ends the process at the deadline when the run is stuck
  inside a call. Writing the result these lead to is T-11's, and the
  command does not use them yet.
- T-11: the result. A finished run and a run that did not finish are each
  built in the format of C-010 and checked against its schema before the
  one file is written; a result is never written over. A judged check
  shows its score, its judge and the judge's sentence (T-15), and the
  result lists the agreement of each judge used (T-16). A model's family is shown only when the map
  knows it (T-14).
- T-12: the dry run, the guide and its example. `run --dry` checks the
  eval set, then gives every case to its entry point on platform's fakes,
  with no key and no result. It ends with 0 when nothing is wrong, 1 when
  an entry point raised or returned a wrong output, and is refused on
  `main` in CI (owner, OQ-059). `docs/guide.md` shows a project how to add
  an eval set; `examples/evalset/example/` is its complete example. A real
  run is still not built.
- The run itself (design, "A run"; 2026-12-06): `realrun.run` takes a
  loaded eval set through the checks that spend nothing (the environment,
  R-026; a judged check with no verified judge, R-014), the preparation
  and the cases to the verdict and the exit status, with the watchdog
  running, and on `main` writes the one result file, whatever the end. A
  run that is not on `main` gets its verdict and writes no file. It is
  proven on the fake project and, through platform's library, on the
  guide's example on the fakes. Since 2026-12-06 the command starts it: on
  `main` in CI it reads who the run is and where its result goes from the
  gate's eval job, and a refused eval set leaves a result too. It reads
  `PLATFORM_ENVIRONMENT`, as C-009 allows since its version 0.5, and starts
  a real run only in `development`. An
  eval set with a judged check ends as "judge not verified" until the
  command is handed the results and a judge is measured (T-16, T-17).
- T-15: the judged checks. Each has its instructions in
  `judge/instructions/`, a file whose first line is its version, carried
  in the package as a copy a test holds identical. The judge is sent the
  instructions and what C005-8 shows it, the case's input, the answer's
  text and the passages or the reference points, nothing else (R-044),
  and is asked by name for a JSON answer of a verdict and one sentence. An
  answer that is not exactly that ends the run as
  `judge_answer_unreadable`, after its call is counted (R-011). The runner
  makes one call for each judged check of a case whose fixed checks all
  passed, looking at the clock and the totals before each (R-012, R-020,
  R-023); refusals end the run as the feature's do (R-022). Proven on
  platform's fakes. The
  instructions' wording is a first version (2026-12-06), measured like
  any change once T-17 exists.
- T-16: the judges. `config/judges.yaml` lists the candidates, today the
  hard label's model alone (ADR-0004), carried in the package as a copy a
  test holds identical; a test fails when a candidate is not on platform's
  allowed list (the hard label's model is on it since platform's pull
  request 196). A judge is verified for a
  check by its newest finished measurement under `evals/runs/` of the
  results root, made with the instructions now in use, at 18 of 20 or
  better (R-014, R-032); a file there that is no result of `evals`
  verifies nothing. A judged check with no verified judge ends the run
  before any call. For each case the first verified judge of another
  family than every model that answered is chosen (R-013), and the result
  lists the agreements used. Proven on platform's fakes. On `main` in CI
  the command reads the results root from `EVALS_RESULTS_ROOT`, the name
  platform accepted (P-010 (2), its OQ-072), at the owner's word in chat.
  Nothing sets it until platform builds the checkout of `eval-results`,
  which waits on the owner's decision on write permission (SQ-019), so a
  real run with a judged check still ends as "judge not verified". A dry
  run makes no judge call (OQ-070).
- T-17, first part: measuring a judge. `labels` holds a label set to its
  rules: at least 20 cases, a quarter of passes and a quarter of fails at
  least, every label recorded as the owner's with how and when it was
  given (R-016, R-017); `labels_file` reads one from YAML with the digest
  of its bytes and never writes. `measure.run` shows each labelled case
  to one named judge as a project's case would be shown, compares its
  score with the owner's, and writes a result of kind `judge_agreement`:
  the agreement, both kinds of disagreement and every labelled case, or,
  past 2,000 units or on any other early end, no agreement and what was
  attempted (R-015, R-046). Proven on platform's fakes.
- T-17, second part: the command. `python -m portfolio_evals measure
  <label set file> --judge <provider/model>` takes one label set and one
  judge on `config/judges.yaml`; a second judge or file is refused (R-046).
  On `main` in CI the workflow must say this is a measurement of `evals`
  (`EVALS_PROJECT=evals`, `EVALS_KIND=judge_agreement`), and every end
  leaves one result, a refused label set too (status 3). Not yet:
  choosing a stale pair by itself (T-26) and the owner's labels (T-21).
  The gate job that sets `EVALS_KIND=judge_agreement` is on `main`
  (P-010 (5), platform ADR-0008).

- Amendment S-22, the dry run's variable (OQ-071; C005-16): a dry run
  sets `EVALS_DRY_RUN` to `1` before it imports or calls the project's
  code and puts back what was there however it ends; a real run removes
  it first. Two functions of the command beside the reader of the
  workflow's values touch the environment, for that variable alone.
  Asked by `ask-boris`, which reads it to use a fixture in place of its
  database in a dry run.

- T-18 and T-24: publishing. `python -m portfolio_evals publish` adds a
  job's result file to a checkout of the results place as
  `<project>/runs/<id>.json`, rebuilds `<project>/index.json` from the
  files there, and makes one commit; it holds no token and pushes nothing.
  It never writes over or removes a result. The file is held to what the
  workflow says the run is: project, kind, commit and start time are
  options of the command, the file's name comes from them, and a file
  that says otherwise, or is no result of C-010, is replaced by a
  did-not-finish result, `result_refused` (owner, OQ-067). It does nothing
  outside a run on `main` in CI. The publish job, the branch and its rule
  are platform's and do not exist yet (P-010), so nothing is published.
- T-25: the usage file and the result for a job that left none. A run on
  `main` writes `usage.json` into its output folder when it starts, after
  the preparation and each time it learns what a call used. `publish`,
  told with `--command-failed` that the job's command failed or was cut
  off, publishes for a job that left no result a did-not-finish result
  with the reason `no_result` and that usage as a lower bound; zero when
  nothing usable was recorded. A project's eval job that left no result
  gets that result whatever its command's status, and its publish then
  fails (amendment S-20); a measurement that ended with zero and left
  none publishes nothing.
- T-14: model families. `config/families.yaml` gives the maker of every
  model platform's configuration names for a label, for images, as the
  fallback or on its allowed list; a test fails when one is missing. A
  result names the family of each model that answered. Three makers were
  read from Cloudflare's pages; the fallback model's is not stated on its
  provider's page and is listed as `recursive`, accepted by the owner
  (OQ-040).
- T-13: telemetry. A run reports each case, and its preparation, as one
  unit of work through platform's helper, as development, under the
  project `evals` and the service `harness` with the evaluated project
  as an attribute. Nothing of an error's text is sent. A helper that is
  missing, or a store that is not configured, unreachable or refusing,
  leaves the verdict as it was. Once ending units has cost a run more
  than 15 seconds it reports nothing more (owner, OQ-068), so a store
  that hangs cannot use up the run's time. The names are the design's proposal and
  wait for platform's confirmation (OQ-032). A dry run sends none.

`sh evals/bin/test.sh` runs two stages: tests on the standard library
only, with no install and no network; and tests through platform's library
on its fakes, in an environment `bin/install.sh` builds, which downloads
the pinned packages. No test uses a key or reaches a model. The gate
runs them on every pull request and push, in its job "tests (evals)",
since platform's pull request 119.

- T-02, the project description of `evals`: `evals/platform.yaml` with
  `target: none` (C-001 as amended by platform's S-15, its pull request
  263) and the test command `sh bin/test.sh`, run from `evals/`. Checked
  with `platformctl validate evals`. The gate's tests matrix runs the
  harness's tests from it, and its stand-in job `tests (evals harness)`
  steps aside. No `evals` line until T-26.

## Next

The first real run of `ask-boris`'s eval set (T-23), when the owner
says so; it also needs the publish job (P-010). Then the owner's labels
for the two judged checks (T-21), which the owner gives in their own
words: under D-072 a pull request that adds a label quotes, for each
label, where and in what words the owner gave it, and an answer given
only by picking an offered option does not count. 40 synthetic candidates
are drafted and none is labelled. Parked again on 2026-12-08: the owner
chose to drop `ask-boris`'s need for judged checks before production
("drop the requirement"; its R-039, to be amended by `ask-boris`), so
the labels waited with no date (OQ-072). On 2026-12-09 the owner chose
labels by construction instead ("approve S-23 as drafted"): amendment S-23
changes R-014, R-015, R-016, R-017 and R-032. D-062 and D-072 were
amended to match on 2026-12-09 (SQ-020), and D-072 again that day so a
method is approved by the owner's answer to a question showing its exact
text alone. Design amendment S-25 was approved and merged on 2026-12-09,
and the method `by-construction/1` was approved the same day and written
in `labels/methods.md`. Next: its build (T-17, T-16, T-27), `site`'s
agreement to the C-010 additions (with OQ-074), `ask-boris`'s real cases
and about 11 verdicts of the owner per judged check in their own words
(T-21). What is
built for R-016, R-017 and R-032 today is the text before S-23. The first
slice of the design (T-01 to T-14, T-18, T-24) is built, T-02 included
since 2026-12-08.

## Not started, and why

Nothing of the first slice. T-26 (the harness's own `evals` command)
waits on the label sets (T-21), which since S-25 wait on T-17, T-16 and
T-27 and on `ask-boris`'s real cases; platform's judge job is on
`main`.

## Blocked on

- `ask-boris` and the owner: whether an entry point's callable is held to
  the project's own package (OQ-054). Hardening; it blocks nothing.
- `platform`: P-011, how a consumer learns the allowed list and the
  masking call; its side of SQ-019. P-006 (a) is answered (`target:
  none`), and P-010 (5) is built: the job `judge (evals)` and its
  `publish (judge)` run before every other project's eval job (platform
  ADR-0008, accepted). That job does nothing until `evals/platform.yaml`
  names an `evals` command, which is T-26 and waits on the label sets
  (T-21, S-23), not on platform.

# Spec: evals

- Status: Approved 2026-12-04
- Brief: approved 2026-12-04
- Last updated: 2026-12-04

This spec covers all nine goals of BRIEF.md for the first user, `ask-boris`.
It says what the harness does, never how. A technology is named only where a
decision in ../shared/DECISIONS.md fixes it, and that decision is cited.

A requirement marked "Depends on" cannot be built or fully tested until the
named question or the named work of another project is settled. A point
marked "proposed here" was not put to the owner on its own; it was approved
with this spec by the owner in chat on 2026-12-04. Answers the owner gave to open questions are
cited as "owner, OQ-NNN"; the full answers are in OPEN_QUESTIONS.md.

## Scope

In scope:

- Running a project's eval set from one command and scoring every case
  (G-1, G-7).
- The verdict the deploy gate reads (G-2).
- Scoring by fixed checks and by a judge model, and the measurement of the
  judge against the owner's labels (G-5).
- Staying inside the allowance of one run (G-6).
- The result of a run and the files the site publishes from (G-3, G-4).
- What `ask-boris` needs as the first user (G-8), and the guide for the
  next project (G-9).

Two contracts are written with this spec: C-005, what a project hands the
harness and gets back, and C-010, the published result. Their detail is in
`contracts/`; the requirements here say what they must achieve.

C-005 was settled with `ask-boris` by messages between the two project
sessions on 2026-12-04 (OQ-035).

Left out: the needs of `odoo-copilot`, `doc-intake` and `incident-agent`
beyond what R-010 already gives them. They get requirements when each
reaches its spec. See "Out of scope".

## Actors

- **Owner.** Approves gates, sets each project's thresholds by approving its
  spec, labels cases by hand so the judge can be checked, reads failed runs.
- **Project.** One of `ask-boris`, `odoo-copilot`, `doc-intake`,
  `incident-agent`. It supplies an eval set and an entry point to its
  feature.
- **CI run.** The `evals` job of platform's `gate` workflow. It starts the
  project's eval command on the merged commit on `main` and reads only the
  exit status (D-033).
- **Site build.** Reads published result files and renders each project's
  eval page. It never runs the harness.
- **Reader.** A visitor to the site who wants to know how a number was
  measured.
- **Platform's client library.** The only way the harness or a feature
  reaches a model (C-009).

## Glossary

- **Eval set.** A project's cases, its thresholds and the entry point to its
  feature, kept in the project's folder (D-038).
- **Case.** One input to the feature, what is expected of the output, the
  checks to apply and the requirement of the project's spec it proves.
- **Entry point.** What the project supplies so the harness can give its
  feature one case's input and receive one output. A project may have
  several; each case names one.
- **Output.** What the feature returned for a case, including which models
  it called.
- **Check.** One named test of an output. A **fixed check** needs no model
  and always gives the same score for the same output. A **judged check**
  is decided by a judge model.
- **Judge.** A model that decides a judged check. Its **family** is the
  maker of the model's weights; two models of one maker are one family.
- **Label set.** Cases for one judged check whose right score the owner has
  set by hand (D-062).
- **Agreement.** The share of a label set's cases on which a judge gave the
  owner's score.
- **Verified judge.** A judge with a current agreement for a judged check
  that meets R-032.
- **Threshold.** For one requirement of a project's spec, the smallest
  number of its cases that must pass. Set in that project's spec.
- **Preparation.** Work a project does once before its cases run, for
  example bringing an index up to the commit under test.
- **Run.** One execution of one project's eval set. It ends **passed**,
  **failed** (it finished and a threshold was not met) or **did not finish**
  (anything else).
- **Verdict.** Those three words. The **exit status** is its form for the
  gate: zero only for passed.
- **Result.** The record of one run, in the format of C-010.
- **Results place.** Where published results are kept: files in this
  repository, apart from `main`'s code (D-060). Its exact location is open
  (SQ-019).
- **Run allowance.** What one run may use: 1,000 Workers AI units (D-061)
  and 5 OpenRouter requests (owner, OQ-026). Preparation is measured apart
  (R-045).
- **Dry run.** A run against platform's fakes, with no keys and no real
  model call.

## Functional requirements

### Running an eval set

### R-001: One command runs an eval set

- Requirement: The system shall run every case of a project's eval set when
  the one command the project names in its description is started.
- Why: G-1.
- Acceptance:
  - Given a project with a valid eval set, when its eval command is started,
    then every case is run once and the command ends with a verdict.
  - Given two projects with eval sets, when each one's command is started,
    then each runs only its own cases.
- Verified by: test

### R-002: The eval set is read from the project's folder

- Requirement: The system shall take cases, thresholds and the entry point
  only from the project's own folder.
- Why: G-1; each project keeps its own eval set (D-038).
- Acceptance:
  - Given an eval set in a project's folder, when the run starts, then no
    case or threshold comes from anywhere else.
  - Given the harness's own folder, when it is searched, then it holds no
    case or threshold of another project.
- Verified by: test

### R-003: A faulty eval set is refused before any model is called

- Requirement: The system shall end a run as did not finish, with the fault
  named, before any model call, when the eval set does not meet C-005.
- Why: G-2, G-6. A fault found half way has already spent allowance.
- Acceptance:
  - Given an eval set with two cases of the same id, a case with an unknown
    check, a case with no source kind, or a requirement with cases and no
    threshold, when the run starts, then it ends did not finish, names the
    fault and the case, and no model was called.
  - Given an eval set with no cases, when the run starts, then it ends did
    not finish and never passed.
- Verified by: test

### R-004: Every case names the requirement it proves

- Requirement: The system shall refuse an eval set in which a case names no
  requirement, or names one that the project's spec does not contain.
- Why: G-7; root rule 4.
- Acceptance:
  - Given a case with no requirement ID, when the run starts, then the set
    is refused as in R-003.
  - Given a case naming `R-099` and a project spec with no `R-099`, when the
    run starts, then the set is refused as in R-003.
- Verified by: test

### R-005: The feature is called through the project's entry point

- Requirement: The system shall obtain each case's output by giving that
  case's input to the project's entry point.
- Why: G-1. The run happens on the merged commit before anything is
  deployed, and development is never deployed (D-045), so the feature must
  be reachable without a running service.
- Acceptance:
  - Given a valid eval set and nothing deployed, when the run starts, then
    each case's input reaches the entry point once and its output is scored.
- Verified by: test

### R-006: The feature never sees what is expected

- Requirement: The system shall pass to the entry point only a case's input,
  never its expected values, its checks or its labels.
- Why: G-5; ground truth the feature must not see stays hidden (D-013).
- Acceptance:
  - Given a case whose expected values contain a marker text, when the run
    is made with an entry point that records everything it receives, then
    the marker is not among it.
- Verified by: test

### R-007: A feature that breaks on a case fails that case

- Requirement: The system shall score a case as failed, and go on with the
  next case, when the entry point raises an error that is not one of the
  client library's refusals or faults, or returns an output that does not
  meet C-005.
- Why: G-2. A feature that crashes on an input is a quality failure, not an
  unfinished run.
- Acceptance:
  - Given an entry point that raises an ordinary error on one case of ten,
    when the run is made, then that case is failed with the error's kind
    recorded, the other nine are scored, and the run finishes.
- Verified by: test

### R-008: Each case is run once

- Requirement: The system shall run each case exactly once in a run and
  score the output it got.
- Why: G-5. Running a case again until it passes would make any threshold
  reachable.
- Acceptance:
  - Given a case whose output fails a check, when the run is made, then the
    entry point was called once for it and the case is failed.
  - Given any option of the command, when it is used, then none makes a case
    run more than once in a run.
- Verified by: test
- Note: retries inside the client library after a fault are platform's
  (C-009) and are not a second run of the case.

### R-009: A dry run needs no key and spends nothing

- Requirement: The system shall offer a dry run that checks an eval set and
  its entry point against platform's fakes without any key and without a
  real model call.
- Why: G-1, G-9. A pull request gets no keys, and a project session never
  handles one (OQ-021).
- Acceptance:
  - Given no key in the environment, when a dry run is started, then the
    eval set is checked as in R-003 and R-004, the entry point is called for
    every case, and no request leaves for a real provider.
  - Given a dry run that found no fault, when it ends, then it says that it
    measured no quality, and it writes no result to the results place.
- Verified by: test

### Scoring

### R-010: Fixed checks

- Requirement: The system shall score a fixed check from the case and its
  output alone, with no model call, giving the same score for the same
  output every time.
- Why: G-5, "a fixed check wherever one can decide it".
- Acceptance:
  - Given the same case and output scored twice, when the scores are
    compared, then they are equal.
  - Given each fixed check listed in C-005, when it is given an output that
    meets it and one that does not, then it passes the first and fails the
    second.
- Verified by: test
- Note: the first fixed checks are the ones `ask-boris` needs: the kind of
  outcome (answered, not known, declined), whether sources are cited, which
  sources are cited, whether an expected source is among the first few
  retrieved, the form of a cited source, texts that must or must not appear,
  length, and the number and size of the model calls a case made. The list is in C-005 and grows only by a change
  to that contract; a project cannot supply a check of its own, so that
  every project is scored by the same published checks.

### R-011: Judged checks

- Requirement: The system shall score a judged check by asking a judge model
  for a pass or a fail and a one-sentence reason.
- Why: G-5, "a judge model only where none can".
- Acceptance:
  - Given a case with a judged check, when the run is made, then the judge
    received the case's input, the output and the reference material the
    check names, and the case's score for that check is the judge's pass or
    fail.
  - Given a judge answer that is neither a pass nor a fail, when it is
    read, then the run ends did not finish and the check is never scored as
    passed.
- Verified by: test
- Note: the first judged checks are whether the cited sources support what
  the answer states, and whether the answer states the reference points
  written in the case (C-005).

### R-012: No judge call for a case that already failed a fixed check

- Requirement: The system shall not call a judge for a case of which a fixed
  check failed, and shall record each judged check of that case as failed
  and not judged.
- Why: G-6. Proposed here: a case passes only if all its checks pass, so the
  judge could not change the case's score, and its call would spend
  allowance.
- Acceptance:
  - Given a case with one fixed and one judged check whose fixed check
    fails, when the run is made, then no judge call was made for it and the
    result shows the judged check as "not judged".
- Verified by: test

### R-013: The judge is of another family than the model judged

- Requirement: The system shall judge a case only with a judge whose family
  differs from the family of every model that answered for the feature in
  that case, the fallback model included.
- Why: G-5; SQ-009.
- Acceptance:
  - Given a case answered by a model of family A and judges of families A
    and B available, when the case is judged, then the judge of family B is
    used.
  - Given a case answered by models of every family that has a judge, when
    the case is reached, then the run ends did not finish with the reason
    that no judge of another family exists.
  - Given a case answered by a model whose family the harness does not know,
    when the case is reached, then the run ends did not finish.
- Verified by: test
- Depends on: platform putting at least one judge on its allowed list
  (D-050; platform OQ-061 (a)). Which models judge is OQ-016.

### R-014: An unverified judge stops the run

- Requirement: The system shall end a run as did not finish, before any
  model call, when the eval set holds a judged check for which no available
  judge is verified.
- Why: G-5. A requirement that needs a judged check cannot be shown as met
  by a judge nobody has checked (owner, OQ-028).
- Acceptance:
  - Given an eval set with a judged check and no agreement measured for it,
    when the run starts, then it ends did not finish with the reason "judge
    not verified", and no model was called.
  - Given an agreement that is below R-032, or was measured with another
    judge model, other judging instructions or another label set than the
    ones in use, when the run starts, then the result is the same.
  - Given an eval set with fixed checks only, when the run starts, then no
    agreement is needed.
- Verified by: test

### R-015: Agreement with the owner's labels is measured

- Requirement: The system shall measure, for one judged check and one judge,
  the share of that check's label set on which the judge gave the owner's
  score.
- Why: G-5; D-062.
- Acceptance:
  - Given a label set of 20 cases and a judge that gives the owner's score
    on 19, when agreement is measured, then it is reported as 19 of 20.
  - Given the same measurement, when its record is read, then it names the
    judge model, the judging instructions and the label set it was made
    with, the date, and separately how many of the owner's fails the judge
    passed and how many of the owner's passes it failed.
- Verified by: eval
- Note: this measurement is the eval set of `evals` itself (see "Eval
  plan"). It draws on the same run allowance as any run (R-020), so it can
  be made for one check and one judge at a time.

### R-016: Labels come only from the owner

- Requirement: The system shall accept as a label only a score recorded as
  set by the owner, and shall never write or change one.
- Why: G-5; D-062. A model cannot be the source of truth for another model.
- Acceptance:
  - Given a label set with a case whose label has no record of who set it
    and when, when agreement is measured, then the set is refused.
  - Given any run, when it ends, then no file of a label set was changed.
- Verified by: test

### R-017: A label set can show a careless judge

- Requirement: The system shall refuse a label set with fewer than 20 cases,
  or in which fewer than a quarter of the labels are passes or fewer than a
  quarter are fails.
- Why: G-5. Proposed here: on a set that is nearly all passes, a judge that
  passes everything would reach the bar of R-032.
- Acceptance:
  - Given a label set of 19 cases, when agreement is measured, then the set
    is refused.
  - Given a label set of 20 cases with 18 passes, when agreement is
    measured, then the set is refused.
- Verified by: test

### The verdict

### R-018: A case passes only if all its checks pass

- Requirement: The system shall score a case as passed only when every check
  it names passed.
- Why: G-2. Proposed here.
- Acceptance:
  - Given a case with three checks of which one failed, when it is scored,
    then the case is failed and the result shows which check failed.
- Verified by: test

### R-019: A requirement is met by its threshold

- Requirement: The system shall count a requirement as met only when the
  number of its cases that passed is at least the threshold the project set
  for it, and no case of it marked "must pass" failed.
- Why: G-2, G-7. Thresholds belong to the project's spec (OQ-004).
- Acceptance:
  - Given a requirement with 10 cases, a threshold of 8 of 10 and 8 passed,
    when the run is scored, then the requirement is met.
  - Given the same with 7 passed, then it is not met.
  - Given 9 of 10 passed and the failed case marked "must pass", then it is
    not met.
  - Given a threshold written as "8 of 10" for a requirement that 9 cases
    name, when the run starts, then the set is refused as in R-003.
- Verified by: test

### R-020: The run stays inside its allowance

- Requirement: The system shall end a run as did not finish when the feature
  and the judge together have used 1,000 Workers AI units or 5 OpenRouter
  requests and cases remain (D-061; owner, OQ-026).
- Why: G-6.
- Acceptance:
  - Given a run whose calls have used 1,000 units with cases left, when the
    next case would start, then the run ends did not finish with the reason
    "run allowance used up" and no further model call is made.
  - Given a run that used the fallback model five times with cases left,
    when a sixth such call would be needed, then the result is the same.
  - Given a call whose usage the client library could not report, when the
    total is kept, then that call is counted as the largest usage any call
    of the run has reported, and the result marks the total as estimated.
  - Given embedding calls made by the feature during a case, when the total
    is kept, then their units are counted.
- Verified by: test
- Depends on: the harness learning every model call the feature made (C-005;
  OQ-031).

### R-021: A run that cannot finish is told so before it starts

- Requirement: The system shall end a run as did not finish, before any
  model call, when less of the development share is left than the run
  allowance.
- Why: G-6. A run that stops half way has spent allowance for nothing.
- Acceptance:
  - Given 400 units left of the development share, when a run starts, then
    it ends did not finish with the reason "daily allowance too low", and no
    model was called.
- Verified by: test
- Depends on: platform offering what is left of the share to a consumer
  (platform OQ-061 (b); OQ-015). Until then this requirement is not met and
  R-022 alone applies.

### R-022: A refused or faulty model call ends the run

- Requirement: The system shall end a run as did not finish when the client
  library answers any call of the feature or of the judge with "limit
  reached", "no capacity" or a fault.
- Why: G-2; SQ-018; platform SPEC.md R-005.
- Acceptance:
  - Given the library refusing the fourth case's call with "limit reached",
    when the run is made, then it ends did not finish, names that reason,
    and the exit status is not zero.
  - Given "no capacity" or a fault instead, then the result is the same with
    its own reason.
  - Given an entry point that receives such a refusal, when the contract of
    C-005 is followed, then the refusal reaches the harness and is never
    turned into an answer.
- Verified by: test

### R-023: The run ends itself before the job is cut off

- Requirement: The system shall end a run as did not finish when it has run
  for 25 minutes.
- Why: G-2, G-4. The job is stopped at 30 minutes (platform's `gate`
  workflow); a run that is cut off writes no result. Starting value,
  proposed here.
- Acceptance:
  - Given cases that take longer than the limit in total, when the limit is
    reached, then the run ends did not finish with the reason "time limit"
    and still writes its result.
- Verified by: test

### R-024: The exit status is the verdict

- Requirement: The system shall end the command with exit status zero only
  when the run finished and every requirement with cases was met.
- Why: G-2; the gate reads nothing else (platform OQ-023).
- Acceptance:
  - Given a run that finished with every requirement met, when the command
    ends, then its exit status is zero.
  - Given a run that finished with one requirement not met, then the status
    is not zero and the output names the requirement.
  - Given a run that did not finish for any reason in this spec, then the
    status is not zero and the output names the reason.
  - Given a harness that itself fails with an unexpected error, then the
    status is not zero.
- Verified by: test
- Note: failed, did not finish and a refused eval set each have their own
  non-zero status, for a person reading the run. The gate treats them alike.

### R-025: Nothing lets a run pass below its thresholds

- Requirement: The system shall offer no option, variable or file that makes
  a run pass with a requirement not met, or that changes a threshold for one
  run.
- Why: G-2; a threshold changes only through the project's spec (D-019).
- Acceptance:
  - Given every option of the command and every variable it reads, when
    each is used on a run with a requirement not met, then the exit status
    is not zero.
- Verified by: test

### R-026: Only development, only through the library

- Requirement: The system shall make model calls only through platform's
  client library in the development environment, and shall refuse to start
  when the environment is production.
- Why: brief, constraints "Models"; D-048, D-053; C009-30.
- Acceptance:
  - Given the environment set to production, when a run is started, then it
    ends did not finish before any call.
  - Given a run in development, when its network use is observed against
    platform's fakes, then every model request went through the library.
- Verified by: test

### The result

### R-027: Every run on main leaves a result

- Requirement: The system shall produce one result for every run on `main`,
  whatever its verdict.
- Why: G-3, G-4; D-060.
- Acceptance:
  - Given a run that passed, one that failed and one that did not finish,
    when each ends, then each has produced one result in the format of
    C-010.
- Verified by: test

### R-028: What a result of a finished run says

- Requirement: The system shall record in the result of a finished run: the
  project, the commit, when it ran, the versions of the harness and of the
  eval set, the verdict, each requirement's cases, passes and threshold,
  each check's totals, each case with its checks' scores, the models that
  answered and judged, the allowance used by the run and by each case, the
  agreement of each judge used, and what the run did not measure.
- Why: G-3, G-5, G-7.
- Acceptance:
  - Given a finished run, when its result is read without any other file,
    then each item above can be found in it.
  - Given a case a judge scored, when it is read in the result, then it
    names the judge model and shows the judge's reason.
  - Given a requirement of the project's spec that no case names, when the
    result is read, then it lists that requirement as having no case.
- Verified by: test

### R-029: A result shows each case's text

- Requirement: The system shall include in a result each case's input and
  the output the feature gave, with its citations.
- Why: G-3, G-5; a reader can open a case and judge the score (owner,
  OQ-029). Eval data is synthetic or already published by the owner (D-049).
- Acceptance:
  - Given a finished run, when a case is read in the result, then its
    question, the answer given and the cited sources are there.
  - Given a case, when the result is read, then it states whether the
    case's material is synthetic or published by the owner.
- Verified by: test

### R-030: A run that did not finish shows a reason and no score

- Requirement: The system shall record for a run that did not finish its
  reason and what it had used, and no pass share, total or case score.
- Why: G-4; D-060. A partial number must never be read as a result.
- Acceptance:
  - Given a run stopped after 6 of 20 cases, when its result is read, then
    it holds the reason, the commit and the allowance used, and no case
    score or total.
- Verified by: test

### R-031: A result says how far it can be repeated

- Requirement: The system shall state in every result of a finished run
  which sampling settings the judge calls used, or that none could be set,
  and that a second run on the same commit may score differently.
- Why: brief, constraints "Repeatability is not given"; OQ-017.
- Acceptance:
  - Given a finished run made while the client library offers no sampling
    setting, when its result is read, then it says so in words a reader
    can understand.
- Verified by: test
- Depends on: platform OQ-061 (c) for anything stronger than the statement.

### R-032: A judge gates only above the bar

- Requirement: The system shall treat a judge as verified for a judged check
  only when its current agreement is at least 90 percent on at least 20
  labelled cases (owner, OQ-027).
- Why: G-5; D-062.
- Acceptance:
  - Given an agreement of 18 of 20, when a judge is looked up, then it is
    verified.
  - Given 17 of 20, then it is not.
- Verified by: test

### R-033: Results are published as files, with their history

- Requirement: The system shall add the result of each run on `main` to the
  results place, and keep for each project a list of all its results from
  which the newest, the last that passed and the whole history can be read.
- Why: G-4; D-060; the site renders from files with no service running
  (C-010).
- Acceptance:
  - Given three runs on `main` for one project, when the results place is
    read, then the project's list names all three, newest first, each with
    its verdict, commit and time, and names the last that passed.
  - Given a reader with only the files of the results place, when a
    project's page is built, then nothing else has to be asked of any
    running service.
- Verified by: test
- Depends on: SQ-019 (OQ-025): where the results place is, and how a run on
  `main` is allowed to write to it (platform OQ-061 (e)).

### R-034: A published result is never changed

- Requirement: The system shall never alter or remove a result once it is in
  the results place.
- Why: G-4, "published as measured". Proposed here.
- Acceptance:
  - Given a results place with earlier results, when a new result is added,
    then every earlier result file is byte for byte the same.
- Verified by: test

### R-035: A result that cannot be published fails the run

- Requirement: The system shall end the command with a non-zero status when
  the result of a run on `main` could not be added to the results place.
- Why: G-4. Proposed here: otherwise a version could go live with no
  published result behind it (root rule 5; D-060).
- Acceptance:
  - Given a run that met every threshold and a results place that refuses
    the write, when the command ends, then its exit status is not zero and
    the output says the result was not published.
- Verified by: test
- Depends on: SQ-019.

### R-036: Results carry their format's version

- Requirement: The system shall mark every result and every list of results
  with the version of C-010 it follows.
- Why: G-3; the site must know what it is reading (site OQ-017).
- Acceptance:
  - Given any file in the results place, when it is read, then it names its
    format version.
  - Given a result, when it is checked against the schema of C-010 for its
    version, then it is valid.
- Verified by: test

### R-037: Only runs on main are published

- Requirement: The system shall write to the results place only from a run
  on `main` in CI.
- Why: G-4; a result on the site stands for a version that was merged.
- Acceptance:
  - Given a dry run or a run started on the owner's machine, when it ends,
    then the results place is unchanged.
- Verified by: test

### Telemetry and the guide

### R-038: A run reports itself as development telemetry

- Requirement: The system shall send telemetry for a run as C-002 requires
  of a development job: one unit of work for each case.
- Why: brief, constraints "Telemetry"; platform OQ-023.
- Acceptance:
  - Given a run against platform's fake receiver, when it ends, then the
    receiver holds one trace for each case, marked as development.
  - Given a telemetry store that cannot be reached, when a run is made, then
    its verdict is the same as with a store that can.
- Verified by: test
- Depends on: OQ-032, which names a run's project and service in telemetry.

### R-045: Preparation is measured apart from the run

- Requirement: The system shall run a project's preparation once before the
  first case, and report what it used apart from the run allowance.
- Why: G-6. A feature may need its index brought up to the commit under
  test; that cost is not part of the 1,000 units, but it is measured and
  shown, and it draws on the same daily share (owner, OQ-036).
- Acceptance:
  - Given an eval set that names a preparation using 190 units and cases
    using 900, when the run is made, then it finishes, and the result shows
    190 units of preparation and 900 of the run.
  - Given a preparation that the client library refuses or that raises any
    error, when the run is made, then it ends did not finish and no case
    was run.
  - Given an eval set that names no preparation, when the run is made, then
    the cases start at once.
- Verified by: test

### R-039: A guide with a working example

- Requirement: The system shall include a guide that shows a project how to
  add an eval set, with a complete example eval set.
- Why: G-9.
- Acceptance:
  - Given the example eval set of the guide, when a dry run is made on it,
    then it finds no fault.
- Verified by: test

## Quality requirements

### R-040: The harness spends allowance only on judging

- Requirement: Model calls made by the harness itself shall be judge calls
  only, measured by counting calls in a run against platform's fakes.
- Acceptance: a test counts the harness's own calls in a run with judged
  and fixed checks; each one belongs to a judged check of one case, at most
  one per judged check.
- Verified by: test

### R-041: Judge agreement

- Requirement: Agreement of every judge in use with the owner's labels
  shall be at least 90 percent on at least 20 cases for each judged check,
  measured by R-015 (owner, OQ-027).
- Acceptance: the measurement's result is published in the results place
  under the project `evals` and shown on the site next to every result the
  judge scored (D-062).
- Verified by: eval

## Safety and data requirements

### R-042: No key, token or address in anything the harness writes

- Requirement: The system shall never write a key, a token or a network
  address of a person into a result, a log line or telemetry.
- Why: brief, constraints "Keys"; results are public.
- Acceptance:
  - Given marker values set as every key the run can read, when a run is
    made, then no marker appears in the result, the output or telemetry.
- Verified by: test

### R-043: Every case declares where its material comes from

- Requirement: The system shall refuse a case that does not declare its
  material as synthetic or as published by the owner.
- Why: D-049; root rule 6. The harness cannot check the declaration; it
  makes the project state it, and the result repeats it (R-029).
- Acceptance:
  - Given a case with no declaration or another value, when the run starts,
    then the set is refused as in R-003.
- Verified by: test

### R-044: The judge is sent only the case and its output

- Requirement: The system shall send to a judge only the case's input, the
  output, the reference material the check names and the judging
  instructions.
- Why: G-5; nothing from the environment may reach a provider.
- Acceptance:
  - Given a run against platform's fakes with marker values in the
    environment, when the judge requests are read, then they hold no marker.
- Verified by: test

## Interfaces

| Contract | Interface | This project | Location |
| --- | --- | --- | --- |
| C-005 | Eval run: what a project hands the harness and gets back | provides | `contracts/c-005-eval-run.md` |
| C-010 | Eval result: the format of a result and where published results are read | provides | `contracts/c-010-eval-result.md`, `contracts/c-010-eval-result.schema.json` |
| C-001 | Project description: the `evals` command of a project, and this project's own description | consumes | `../platform/contracts/c-001-project-description.md` |
| C-002 | Telemetry in | consumes | `../platform/contracts/c-002-telemetry.md` |
| C-009 | Model access | consumes | `../platform/contracts/c-009-model-access.md` |

All five are Proposed. `platform` is not a consumer of C-005 or C-010: its
gate reads only the exit status (platform OQ-023).

## Eval plan

The AI feature of `evals` is the judge.

- **Eval set.** One label set for each judged check, kept in this folder:
  at least 20 cases, each an input, an output and reference material with a
  pass or fail set by the owner by hand, at least a quarter of each (R-016,
  R-017). The material is synthetic or published by the owner.
- **How a case is scored.** The judge's pass or fail is compared with the
  owner's label; equal is a pass.
- **Threshold.** 90 percent agreement for each judged check and each judge
  in use (R-032, R-041).
- **What it gates.** Not a deploy of `evals`, which deploys nothing (D-063).
  It gates every other project's run: a judged check without a verified
  judge stops that run (R-014).
- **When it runs.** When the judge model, the judging instructions or a
  label set changes. How it is started in CI is open (OQ-030).
- **Where it is published.** In the results place under the project
  `evals`, and on the site next to every judged result (D-062).

## Out of scope

- Any project's cases, expected outputs and thresholds (D-038).
- The `gate` workflow: when an eval job runs, for which projects, with which
  keys, and running every project's eval set again when `evals/` or the
  model map changes (D-061). These are platform's (D-055; platform OQ-061
  (d)). The harness only has to give the same verdict whenever it is run.
- The site's pages and their wording (C-010 gives them their data).
- Choosing the model for a label (D-043).
- Scheduled runs (owner, OQ-019), runs on pull requests, and scoring
  anything a visitor typed (D-049).
- People scoring cases as part of a run. The owner's labels are made
  beforehand, not during a run.
- Running a case several times to measure how much scores vary. It would
  cost allowance the run does not have (OQ-017).
- Checks for tool calls, extracted documents and investigations with hidden
  ground truth beyond R-006. They come with the specs of `odoo-copilot`,
  `doc-intake` and `incident-agent`.
- A way for the owner to start a real run by hand outside CI (OQ-021).

## Traceability

No test exists yet; tests are written after the design is approved, before
the code. Each will carry its requirement in its name, for example
`test_r024_unfinished_run_exits_nonzero`.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 One command runs an eval set | None yet | Not started |
| R-002 The eval set is read from the project's folder | None yet | Not started |
| R-003 A faulty eval set is refused before any model is called | None yet | Not started |
| R-004 Every case names the requirement it proves | None yet | Not started |
| R-005 The feature is called through the project's entry point | None yet | Not started |
| R-006 The feature never sees what is expected | None yet | Not started |
| R-007 A feature that breaks on a case fails that case | None yet | Not started |
| R-008 Each case is run once | None yet | Not started |
| R-009 A dry run needs no key and spends nothing | None yet | Not started |
| R-010 Fixed checks | None yet | Not started |
| R-011 Judged checks | None yet | Not started |
| R-012 No judge call for a case that already failed a fixed check | None yet | Not started |
| R-013 The judge is of another family than the model judged | None yet | Not started; depends on platform OQ-061 (a) |
| R-014 An unverified judge stops the run | None yet | Not started |
| R-015 Agreement with the owner's labels is measured | None yet | Not started |
| R-016 Labels come only from the owner | None yet | Not started |
| R-017 A label set can show a careless judge | None yet | Not started |
| R-018 A case passes only if all its checks pass | None yet | Not started |
| R-019 A requirement is met by its threshold | None yet | Not started |
| R-020 The run stays inside its allowance | None yet | Not started; depends on OQ-031 |
| R-021 A run that cannot finish is told so before it starts | None yet | Not started; depends on platform OQ-061 (b) |
| R-022 A refused or faulty model call ends the run | None yet | Not started |
| R-023 The run ends itself before the job is cut off | None yet | Not started |
| R-024 The exit status is the verdict | None yet | Not started |
| R-025 Nothing lets a run pass below its thresholds | None yet | Not started |
| R-026 Only development, only through the library | None yet | Not started |
| R-027 Every run on main leaves a result | None yet | Not started |
| R-028 What a result of a finished run says | None yet | Not started |
| R-029 A result shows each case's text | None yet | Not started |
| R-030 A run that did not finish shows a reason and no score | None yet | Not started |
| R-031 A result says how far it can be repeated | None yet | Not started |
| R-032 A judge gates only above the bar | None yet | Not started |
| R-033 Results are published as files, with their history | None yet | Not started; depends on SQ-019 |
| R-034 A published result is never changed | None yet | Not started |
| R-035 A result that cannot be published fails the run | None yet | Not started; depends on SQ-019 |
| R-036 Results carry their format's version | None yet | Not started |
| R-037 Only runs on main are published | None yet | Not started |
| R-038 A run reports itself as development telemetry | None yet | Not started; depends on OQ-032 |
| R-039 A guide with a working example | None yet | Not started |
| R-040 The harness spends allowance only on judging | None yet | Not started |
| R-041 Judge agreement | None yet | Not started |
| R-042 No key, token or address in anything the harness writes | None yet | Not started |
| R-043 Every case declares where its material comes from | None yet | Not started |
| R-044 The judge is sent only the case and its output | None yet | Not started |
| R-045 Preparation is measured apart from the run | None yet | Not started |

## Open questions

See OPEN_QUESTIONS.md. The ones this spec depends on:

- OQ-016: which models judge. Nothing can be measured before the harness
  exists, so the spec fixes how a judge is accepted (R-013, R-032), not
  which one it is.
- OQ-025 (SQ-019): where the results place is and how a run writes to it.
- OQ-015, OQ-017: what is left of the share before a run, and sampling
  settings, both waiting on `platform` (its OQ-061 (b), (c)).
- OQ-030: `evals` has no deploy target, and a project description requires
  one.
- OQ-031: how the harness learns the model calls a feature made.
- OQ-032: how a run is named in telemetry.

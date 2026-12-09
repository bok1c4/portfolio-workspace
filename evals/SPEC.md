# Spec: evals

- Status: Approved 2026-12-04
- Brief: approved 2026-12-04
- Last updated: 2026-12-09
- Amended: 2026-12-04, changes S-1 to S-11, listed in CHANGELOG.md, made
  after an independent review and approved by the owner in chat; they add
  R-046, R-047 and R-048; 2026-12-04, the note on R-048's dependency, once
  the thresholds table form was settled (OQ-042), approved by the owner in
  chat; 2026-12-05, changes S-12 to S-16, listed in CHANGELOG.md, drafted
  with the design after three independent reviews and approved by the
  owner in chat; they add R-049; 2026-12-05, change S-17, listed in
  CHANGELOG.md, on usage that is not reported (OQ-055), approved by the
  owner in chat; 2026-12-05, change S-18, listed in CHANGELOG.md, on how a
  dry run ends (OQ-059), approved by the owner in chat; 2026-12-05, change
  S-19, listed in CHANGELOG.md, on the usage of a case that failed
  (OQ-061), approved by the owner in chat; 2026-12-06, change S-20, listed
  in CHANGELOG.md, on a project's eval job that ended with status zero and
  left no result (OQ-063), approved by the owner in chat; 2026-12-06,
  change S-22, listed in CHANGELOG.md, on the variable that tells an entry
  point it is in a dry run (OQ-071), agreed by `ask-boris` and approved by
  the owner in chat; 2026-12-09, change S-23, listed in CHANGELOG.md, on
  labels by construction and two measurements of a judge (OQ-072 (a),
  OQ-073), approved by the owner in chat ("approve S-23 as drafted", and
  its three review fixes: "Approve the fixes"); it changes R-014, R-015,
  R-016, R-017 and R-032; 2026-12-09, change S-26, listed in CHANGELOG.md,
  on where the harness failed, approved by the owner in chat ("Approve
  S-26"); it changes R-024 and R-042

This spec covers all nine goals of BRIEF.md for the first user, `ask-boris`.
It says what the harness does, never how. A technology is named only where a
decision in ../shared/DECISIONS.md fixes it, and that decision is cited.

A requirement marked "Depends on" cannot be built or fully tested until the
named question or the named work of another project is settled. A point
marked "proposed here" was not put to the owner on its own; it was approved
with this spec by the owner in chat on 2026-12-04. Answers the owner gave to
open questions are cited as "owner, OQ-NNN"; the full answers are in
OPEN_QUESTIONS.md.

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
- **Verified judge.** A judge that is on the harness's list of judges and on
  platform's allowed list, whose newest agreement for a judged check was
  measured with the judge model and the judging instructions now in use and
  meets R-032.
- **Pair.** A judged check and a candidate judge. A pair is **measurable**
  when a label set exists for its check. It is **stale** when its newest
  finished measurement is missing, or was made with another judge model,
  other judging instructions or another label set than the ones now in
  use.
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
  (R-045), and a measurement of a judge has its own allowance of 2,000
  units (R-046).
- **Dry run.** A run against platform's fakes, with no keys and no real
  model call.

## Functional requirements

**Running an eval set**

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
    case or threshold of another project. Its own label sets (R-016) and the
    example eval set of its guide (R-039) are not another project's.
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
  - Given each option the command accepts, as the command itself lists
    them, when a run is made with it, then the entry point was called once
    for each case.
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
  - Given a dry run that found no fault, then its exit status is 0.
  - Given an entry point that raises an error or returns an output that
    does not meet C-005, then the dry run names the cases and ends with
    status 1; no check is scored against the fakes' answers.
  - Given a dry run, when `prepare` and the entry points are called, then
    the environment variable `EVALS_DRY_RUN` is `1`, and when the dry run
    has ended it is as it was before (S-22).
- Verified by: test
- Depends on: platform's fake gateway, which C-009 says does not exist yet
  (its "Conformance", platform task T-12).

**Scoring**

### R-010: Fixed checks

- Requirement: The system shall score a fixed check from the case and its
  output alone, with no model call, giving the same score for the same
  output every time.
- Why: G-5, "a fixed check wherever one can decide it"; G-8, the first
  checks are the ones `ask-boris` needs.
- Acceptance:
  - Given the same case and output scored twice, when the scores are
    compared, then they are equal.
  - Given each fixed check listed in C-005, when it is given an output that
    meets it and one that does not, then it passes the first and fails the
    second.
  - Given an eval set that names a check which is not in C-005's list, or
    one supplied by the project itself, when the run starts, then the set
    is refused as in R-003.
- Verified by: test
- Note: the first fixed checks are the ones `ask-boris` needs: the kind of
  outcome (answered, not known, declined), whether sources are cited, which
  sources are cited, whether an expected source is among the first few
  retrieved, the form of a cited source, texts that must or must not appear,
  length, and the number and size of the model calls a case made. The list
  is in C-005 and grows only by a change to that contract; a project cannot
  supply a check of its own, so that
  every project is scored by the same published checks.

### R-011: Judged checks

- Requirement: The system shall score a judged check by asking a judge model
  for a pass or a fail and a one-sentence reason.
- Why: G-5, "a judge model only where none can"; G-8.
- Acceptance:
  - Given a case with a judged check, when the run is made, then the judge
    received the case's input, the output and the reference material the
    check names, and the case's score for that check is the judge's pass or
    fail.
  - Given a judge answer that is neither a pass nor a fail, when it is
    read, then the run ends did not finish with the reason "judge answer
    unreadable", and the check is never scored as passed.
  - Given a case with two judged checks, when it is judged, then one judge
    call is made for each (owner, OQ-039).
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

- Requirement: The system shall judge a case only with a verified judge
  whose family differs from the family of every model that answered for the
  feature in that case, the fallback model included.
- Why: G-5; SQ-009.
- Acceptance:
  - Given a case answered by a model of family A, and verified judges of
    families A and B, when the case is judged, then the judge of family B
    is used.
  - Given a case answered by models of every family that has a verified
    judge for the check, when the case is reached, then the run ends did
    not finish with the reason that no judge of another family exists.
  - Given a case answered by a model that is not in the list of R-047, when
    the case is reached, then the run ends did not finish with the reason
    "model family unknown".
- Verified by: test
- Depends on: platform putting at least one judge on its allowed list
  (D-050; platform OQ-061 (a)). Which models judge is OQ-016.
- Note: which judge a case needs is known only once the feature has
  answered it, because the fallback model may have answered. So this is
  decided case by case, during the run; R-014 is the check made before it.

### R-014: An unverified judge stops the run

- Requirement: The system shall end a run as did not finish, before any
  model call, when the eval set holds a judged check for which no judge is
  verified.
- Why: G-5. A requirement that needs a judged check cannot be shown as met
  by a judge nobody has checked (owner, OQ-028).
- Acceptance:
  - Given an eval set with a judged check and no agreement measured for it,
    when the run starts, then it ends did not finish with the reason "judge
    not verified", and no model was called.
  - Given newest agreements that do not meet R-032, or that were measured
    with another judge model or other judging instructions than the ones
    now in use, when the run starts, then the result is the same (S-23).
  - Given a label set that changed after the newest agreement was measured,
    with the judge model and the judging instructions unchanged, when the
    run starts, then that agreement still counts, until two finished
    measurements on the changed label set are published and take its
    place (R-032).
  - Given an eval set with fixed checks only, when the run starts, then no
    agreement is needed.
- Verified by: test
- Depends on: SQ-019, because agreements are read from the measurements
  published in the results place under the project `evals`; OQ-030, how a
  measurement is started in CI; and, after a change of judge model or
  judging instructions, the measurement being made before any project's
  run on that commit (asked of `platform` in P-004 (c)). Until a
  measurement exists such runs do not finish, and are started again by
  hand (OQ-014).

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
  - Given a label set that holds constructed labels (R-016), when its
    measurement is read, then it also gives how many cases are constructed
    and how many the owner labelled in their own words, the construction
    method and its version, the seed of the set, the agreement on the
    constructed cases and on the owner-labelled cases apart, and for each
    case who labelled it: for a constructed case how it was built; for an
    owner-labelled case, and for each audited constructed case, the
    owner's quoted words with date and place (S-23).
  - Given a second finished measurement of a pair (R-032), when it is read,
    then it lists the cases the judge scored differently from the first
    (S-23; OQ-073).
  - Given the measurement command started without naming a pair, when no
    measurable pair is stale, then it makes no model call, produces no
    result and ends with exit status zero. Such a start is not a run:
    R-027 asks no result of it.
  - Given at least one stale, measurable pair that the next criterion does
    not exclude, then it measures the first of them: candidates in the
    order of the harness's list of judges, and for one judge the checks in
    the order of their names. When every stale, measurable pair is
    excluded, then it does as in the criterion before this one.
  - Given a pair whose newest published result is an unfinished attempt at
    that pair, made with the judge model, judging instructions and label
    set now in use, and stopped for another reason than the day's
    allowance, no capacity or a model fault, when the command is started
    without naming a pair, then that pair is excluded. Naming the pair
    measures it whatever its earlier attempts.
- Verified by: both. The three criteria about a command started without
  naming a pair make no model call and are proven by tests; the
  measurement itself is an eval.
- Note: this measurement is the eval set of `evals` itself (see "Eval
  plan"). It is a run of its own kind, for one check and one judge, with
  its own allowance (R-046).
- Depends on: OQ-030, how a measurement is started in CI.

### R-016: Labels come from the owner or from an approved construction

- Requirement: The system shall accept as a label only a score recorded as
  given by the owner, with where, when and in what words, or a score
  recorded as made by a construction method the owner approved, naming the
  method and its version, on a case whose construction the system can
  check; and shall never write or change a label.
- Why: G-5; D-062 as amended. A model cannot be the source of truth for
  another model. A constructed label is true by how its case was made, and
  the system checks that it was made so (S-23; OQ-072 (a)).
- Acceptance:
  - Given a case whose label names neither the owner nor a method, when
    agreement is measured, then the set is refused.
  - Given a constructed label naming a method or version that
    `evals/labels/methods.md` does not list as approved by the owner, then
    the set is refused.
  - Given a constructed case whose construction does not hold (a changed
    span still in a shown passage or the original span in none; an
    extractive answer with a sentence in no passage; a removed reference
    point still stated), then the set is refused, naming the case.
  - Given any run, when it ends, then no file of a label set was changed.
- Verified by: test
- Depends on: D-062 and D-072 as amended on 2026-12-09 (SQ-020). A
  method is approved only when `evals/labels/methods.md` holds its exact
  text and the owner's quoted words approving that text, with where and
  when (D-072). None is written yet, so no constructed label is accepted.
  A real case drawn from `ask-boris`'s question log is the owner's own
  rewrite, never the visitor's words (D-049).

### R-017: A label set can show a careless judge

- Requirement: The system shall refuse a label set with fewer than 20 cases;
  in which fewer than a quarter of the labels are passes or fewer than a
  quarter are fails; in which fewer than 6 cases, or fewer than 3 fails,
  carry a label the owner gave in their own words; or which holds
  constructed labels and does not hold the owner's own verdict on exactly
  the 5 constructed cases the system draws itself, or in which one of
  those verdicts differs from the construction. The system draws the 5
  from the digest of the set's constructed cases, so nobody chooses them.
  A change to any constructed case changes the draw, and verdicts on the
  earlier draw no longer count. Each audit verdict is recorded as the
  owner's, with where, when and in what words, as a label is (R-016). A
  verdict given only by picking an offered option does not count.
- Why: G-5. Proposed here: on a set that is nearly all passes, a judge that
  passes everything would reach the bar of R-032. A set of planted errors
  alone would verify a judge that catches only planted errors; an owner
  verdict that disagrees with the construction shows the method is wrong,
  so its labels are not used (S-23).
- Acceptance:
  - Given a label set of 19 cases, when agreement is measured, then the set
    is refused.
  - Given a label set of 20 cases with 18 passes, when agreement is
    measured, then the set is refused.
  - Given a set of 24 with 5 owner-labelled cases, when agreement is
    measured, then it is refused.
  - Given a set whose audit sample has an owner verdict differing from the
    constructed label, then it is refused.
  - Given a set with constructed labels and no audit verdicts, then it is
    refused.
  - Given fewer than 5 audit verdicts, then it is refused.
  - Given audit verdicts on cases other than the system's draw, then it is
    refused.
  - Given a set with fewer than 3 owner-labelled fails, then it is
    refused.
- Verified by: test

### R-046: A judge measurement stays inside its own allowance

- Requirement: The system shall end a measurement of a judge as did not
  finish when it has used more than 2,000 Workers AI units, and shall
  report no agreement for it.
- Why: G-5, G-6. A measurement needs at least 20 judge calls, which by the
  estimates in OQ-037 is about 800 to 2,000 units depending on the judge,
  more than the 1,000 of an ordinary run. It is made only when the judge
  model, the judging instructions or a label set changes (owner, OQ-037).
- Acceptance:
  - Given a measurement of one check with one judge that uses 1,600 units
    for 20 cases, when it is made, then it finishes and reports its
    agreement.
  - Given a measurement that has used 2,000 units with labelled cases left,
    when the next judge call would be made, then it ends did not finish
    with the reason "run allowance used up" and reports no agreement.
  - Given a request to measure two checks or two judges in one run, when it
    is started, then it is refused.
- Verified by: test

### R-047: The family of every model is listed

- Requirement: The system shall keep a list giving the family of every
  model that can answer for a feature or judge: each model platform's
  configuration names for a label, for images, as the fallback and on its
  allowed list.
- Why: G-5. The client library's answer names the provider and the model,
  not the family (C009-11), so R-013 needs the family from somewhere.
- Acceptance:
  - Given platform's model configuration and the harness's list, when the
    harness's tests run, then a model named in the first and missing from
    the second fails a test.
  - Given an answer from a model that is not in the list, when its case is
    reached, then R-013's third criterion applies.
- Verified by: test
- Note: the content of the list, the fallback model's family included, is
  established from the providers' own pages in the design (OQ-040).

### R-040: The harness spends allowance only on judging

- Requirement: The system shall itself make no model call other than one
  judge call for each judged check of a case.
- Why: G-6.
- Acceptance:
  - Given a run with fixed and judged checks against platform's fakes, when
    the harness's own calls are counted, then each belongs to one judged
    check of one case, and no judged check has more than one.
- Verified by: test
- Depends on: platform's fake gateway, which C-009 says does not exist yet
  (its "Conformance", platform task T-12).

**The verdict and the allowance**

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

- Requirement: The system shall give no verdict of passed or failed to a
  run in which the feature and the judge together used more than 1,000
  Workers AI units or more than 5 OpenRouter requests, and shall start no
  case and make no judge call once that much is used (D-061; owner,
  OQ-026).
- Why: G-6.
- Acceptance:
  - Given a run whose calls have used 1,000 units with cases left, when the
    next case would start, then the run ends did not finish with the reason
    "run allowance used up" and no further model call is made.
  - Given a run whose last case takes the total to 1,040 units, when the
    run is scored, then it ends did not finish, whatever its cases scored.
  - Given a run that used the fallback model five times with cases left,
    when a sixth such call would be needed, then the result is the same.
  - Given a call whose usage the client library could not report, when the
    total is kept, then a Workers AI call is counted as the largest number
    of units any call of the run has reported, a fallback call is counted
    as one request, and the result marks the total as estimated.
  - Given embedding calls made by the feature during a case, when the total
    is kept, then their units are counted.
  - Given a case whose feature raised an error or returned an output that
    does not meet C-005, when the total is kept, then the calls of that
    output are counted if its list of calls is itself well formed, and the
    result marks the total as estimated, since calls the case made may be
    missing from it.
  - Given a preparation (R-045), when the total is kept, then its usage is
    not in it.
  - Given a run on `main`, when it starts and each time the harness learns
    what a call used, then the run's usage so far is written to a file in
    the run's output folder.
  - Given a run in which at least one Workers AI call was made and no
    Workers AI call reported its units, when the run is scored, then it
    ends did not finish with the reason `usage_unknown`.
  - Given such a run in which a fallback call did report its request, when
    the run is scored, then the result is the same: a request says nothing
    about units.
- Verified by: test
- Depends on: the harness learning every model call the feature made (C-005;
  OQ-031).
- Note: the harness cannot stop a call the feature makes inside a case. So
  what a run spends can pass the limit by at most what one case and its
  judge calls use; its verdict cannot. A limit that stops the spending
  itself would have to be platform's (P-006 (c)).

### R-021: A run that cannot finish is told so before it starts

- Requirement: The system shall end a run as did not finish, before any
  model call and before preparation, when less of the development share is
  left than the run allowance and the preparation's stated maximum
  together.
- Why: G-6. A run that stops half way has spent allowance for nothing.
- Acceptance:
  - Given 400 units left of the development share, when a run starts, then
    it ends did not finish with the reason "daily allowance too low", and no
    model was called.
  - Given 1,100 units left and an eval set whose preparation may use 200,
    when a run starts, then the result is the same.
- Verified by: test
- Depends on: platform offering what is left of the share to a consumer
  (platform OQ-061 (b); OQ-015). Until then this requirement is not met and
  R-022 alone applies.
- Note: when a change to `evals/` or to the model map runs every project's
  eval set again (D-061), the runs together can need more than the day's
  4,000 units. The ones that cannot start end here without spending
  anything, and are started again by hand on a later day (OQ-014). Today
  only `ask-boris` has an eval set.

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
  - Given an eval set that names a preparation and no maximum for it, when
    the run starts, then the set is refused as in R-003.
  - Given a preparation that uses more than the maximum the eval set states
    for it, that the client library refuses, or that raises any error, when
    the run is made, then it ends did not finish with the reason
    "preparation failed" and no case was run.
  - Given a preparation whose calls reported no units at all, when the run
    is made, then it ends did not finish with the reason "preparation
    failed", because it cannot be shown to have stayed under its maximum.
  - Given an eval set that names no preparation, when the run is made, then
    the cases start at once.
- Verified by: test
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
- Depends on: platform's fake gateway, which C-009 says does not exist yet
  (its "Conformance", platform task T-12).

### R-023: The run ends itself before the job is cut off

- Requirement: The system shall end a run as did not finish when 25 minutes
  have passed since the command started, preparation included.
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
  - Given a harness that itself fails with an unexpected error, then the
    command's output names, innermost first, the module, function and line
    of each frame the error passed through, and the same for each error it
    was raised during or from, at most 30 frames in all, and its last line
    names the error's kind. It names nothing else of the error (R-042)
    (S-26).
  - Given a failed run, a run that did not finish and a refused eval set,
    when their statuses are compared, then they are three different
    non-zero values.
- Verified by: test
- Note: the three values are for a person reading the run. The gate treats
  them alike.

### R-025: Nothing lets a run pass below its thresholds

- Requirement: The system shall offer no option, variable or file that makes
  a run pass with a requirement not met, or that changes a threshold for one
  run.
- Why: G-2; a threshold changes only through the project's spec (D-019).
- Acceptance:
  - Given each option the command accepts and each variable it reads, as
    the command itself lists them, when a run with a requirement not met is
    made with it, then the exit status is not zero.
  - Given `--dry` on a run on `main` in CI, as the variables the workflow
    sets say, then the command ends with status 4 before anything is run.
  - Given `EVALS_DRY_RUN` set when a real run starts, when `prepare` and
    the entry points are called, then it is not set (S-22).
- Verified by: test

### R-048: Thresholds equal the project's approved spec

- Requirement: The system shall refuse an eval set whose thresholds are not
  exactly those in the thresholds table of the eval plan of the project's
  `SPEC.md`, or whose project's spec is not marked approved.
- Why: G-2; D-019. Otherwise a commit could lower a threshold without the
  spec change the owner approves (owner, OQ-038).
- Acceptance:
  - Given a spec whose eval plan says 7 of 8 for a requirement and an eval
    set that says 6 of 8, when the run starts, then the set is refused as
    in R-003 and the requirement is named.
  - Given a requirement with a threshold in the eval set and none in the
    spec's table, when the run starts, then the set is refused.
  - Given a row in the spec's table for a requirement that no case of the
    eval set names, when the run starts, then the set is refused. So cases
    cannot be dropped to escape a threshold.
  - Given a project whose spec's status line does not say approved, when
    the run starts, then the set is refused.
- Verified by: test
- Depends on: every project's eval plan listing its thresholds in the fixed
  table form of C005-9 and `shared/CONVENTIONS.md` (OQ-042, resolved).
- Note: the table holds only the thresholds in force. A threshold that is
  to apply from a later stage of a project is kept outside it, and comes
  into force by a change to that project's spec, which the owner approves.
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
- Depends on: platform's fake gateway, which C-009 says does not exist yet
  (its "Conformance", platform task T-12).

**The result**

### R-027: Every run on main leaves a result

- Requirement: The system shall produce one result, as a file, for every
  run on `main`, whatever its verdict.
- Why: G-3, G-4; D-060.
- Acceptance:
  - Given a run that passed, one that failed and one that did not finish,
    when each ends, then each has produced one result file in the format of
    C-010.
  - Given a job on `main` whose command ended with a non-zero status or
    was cut off, and left no result, when its results are published, then
    a did-not-finish result with the reason `no_result` is published for
    it.
  - Given a project's eval job on `main` whose command ended with status
    zero and left no result, when its results are published, then a
    did-not-finish result with the reason `no_result` is published for it
    and the publish ends with a non-zero status. A run of an eval set
    always leaves a result, so a missing one is a failure whatever the
    status.
  - Given the job of the project `evals` whose command ended with status
    zero and left no result, when its results are published, then nothing
    is published and the publish ends with status zero: a measurement can
    have nothing to measure (R-015).
- Verified by: test
- Note: producing the file is the harness's. Placing it in the results
  place is done by the harness or by a step of platform's workflow; which
  is not settled (SQ-019). R-033 to R-035 and R-037 are written for both.

### R-028: What a result of a finished run says

- Requirement: The system shall record in the result of a finished run: the
  project, the commit, when it ran, the versions of the harness and of the
  eval set, the verdict, each requirement's cases, passes and threshold,
  each check's totals, each case with what was expected of it and its
  checks' scores, the models that answered and judged, the allowance used
  by the run, by each case and by each case's judge calls, the agreement of
  each judge used, and what the run did not measure.
- Why: G-3, G-5, G-7.
- Acceptance:
  - Given a finished run, when its result is checked against the schema of
    C-010, then it is valid; the schema requires each item above.
  - Given a case a judge scored, when it is read in the result, then it
    names the judge model and shows the judge's reason.
  - Given a requirement of the project's spec that no case names, when the
    result is read, then it lists that requirement as having no case.
- Verified by: test

### R-029: A result shows each case's text

- Requirement: The system shall include in a result each case's input, what
  was expected of the output, and the output the feature gave, with its
  citations and the passages cited.
- Why: G-3, G-5; a reader can open a case and judge the score (owner,
  OQ-029). Eval data is synthetic or already published by the owner (D-049).
- Acceptance:
  - Given a finished run, when a case is read in the result, then its
    question, the expected values its checks used, the answer given, the
    cited sources and their passages are there.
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
  - Given a result published for a job that left none (R-027), when it is
    read, then its usage is what the harness last recorded, marked as a
    lower bound; with no recorded usage its numbers are zero, marked as a
    lower bound.
- Verified by: test

### R-031: A result says how far it can be repeated

- Requirement: The system shall state in every result of a finished run
  which sampling settings the judge calls used, or that none could be set,
  and that a second run on the same commit may score differently.
- Why: brief, constraints "Repeatability is not given"; OQ-017.
- Acceptance:
  - Given a finished run made while the client library offers no sampling
    setting, when its result is read, then its sampling settings are
    recorded as none, with the sentence C-010 gives for that case.
- Verified by: test
- Depends on: platform OQ-061 (c) for anything stronger than the statement.

### R-032: A judge gates only above the bar

- Requirement: The system shall treat a judge as verified for a judged check
  only when its two newest finished measurements of that pair, made on
  different UTC dates with the judge model and the judging instructions
  now in use and on one label set, are each at least 90 percent on at
  least 20 labelled cases (owner, OQ-027), and in each the judge missed at
  most one of the cases the owner labelled in their own words. The
  agreement shown is the lower of the two (S-23; OQ-073). When the label
  set has changed, the two newest measurements on the earlier set still
  count until two finished measurements on the changed set exist (R-014).
- Why: G-5; D-062. One measurement is a sample of a judge whose verdicts
  vary between runs (OQ-073).
- Acceptance:
  - Given 19 of 20 and 18 of 20, when a judge is looked up, then it is
    verified at 18 of 20.
  - Given 19 of 20 and 17 of 20, then it is not.
  - Given 18 of 20 with two owner-labelled cases missed, then it is not.
  - Given one measurement only, then it is not.
  - Given two measurements on an earlier label set that verify the judge
    and one finished measurement on the changed set, then the judge is
    verified by the earlier two.
  - Given measurements at 23:59 and 00:01 UTC on consecutive dates, then
    they are on different days.
- Verified by: test

### R-033: Results are published as files, with their history

- Requirement: The system shall produce, with the result of each run on
  `main`, the project's updated list of all its results, from which the
  newest, the last that passed and the whole history can be read.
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
- Depends on: SQ-019 (OQ-025): where the results place is, how a run on
  `main` reads it, and who places the new files there (platform OQ-061
  (e)).

### R-034: A published result is never changed

- Requirement: The system shall add to a project's results one new result
  file and the updated list, and shall never alter or remove an earlier
  result.
- Why: G-4, "published as measured". Proposed here.
- Acceptance:
  - Given a results place with earlier results, when the files of a new run
    are added, then every earlier result file is byte for byte the same.
- Verified by: test
- Depends on: SQ-019.

### R-035: A result that cannot be published fails the run

- Requirement: The system shall end the command with a non-zero status when
  it could not produce the result of a run on `main`, or, where the harness
  itself places it, could not place it in the results place.
- Why: G-4. Proposed here: otherwise a version could go live with no
  published result behind it (root rule 5; D-060).
- Acceptance:
  - Given a run that met every threshold and a result file that cannot be
    written, when the command ends, then its exit status is not zero and
    the output says the result was not produced.
  - Given the harness placing results itself and a results place that
    refuses the write, when the command ends, then its exit status is not
    zero and the output says the result was not published.
- Verified by: test
- Depends on: SQ-019. If a step of platform's workflow places the result,
  that step failing must fail the gate; asked of `platform` in P-004 (b).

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

- Requirement: The system shall produce files for the results place only in
  a run on `main` in CI.
- Why: G-4; a result on the site stands for a version that was merged.
- Acceptance:
  - Given a dry run or a run started on the owner's machine, when it ends,
    then it has produced no file for the results place and the results
    place is unchanged.
- Verified by: test
- Depends on: SQ-019.

### R-049: A result is published only as what the workflow says it is

- Requirement: The system shall publish a result only when its project,
  kind, commit and start time are those the workflow gives for the job
  attempt that produced it.
- Why: G-4, G-5. A result file is written by the process that runs the
  project's code; otherwise one project's job could publish another's
  result, or a measurement that verifies a judge.
- Acceptance:
  - Given a file naming another project, another commit, another kind or
    another start time than the workflow gave, when it is published, then
    it is refused, a did-not-finish result with the reason
    `result_refused` is published under the workflow's project and commit,
    and the publish ends with a non-zero status.
  - Given the job of the project `evals`, when it publishes, then only the
    kind `judge_agreement` is accepted from it; given any other project's
    job, only the kind `eval`.
  - Given an accepted file, when it is published, then its name and its
    place in the project's list come from the workflow's start time and
    commit, not from the file.
  - Given a job started again by hand, when it publishes, then its result
    has a new id and stands beside the earlier one.
- Verified by: test
- Depends on: SQ-019; platform passing the four values to the run and to
  the publish (P-010 (3)).
- Note: the start time is that of the job attempt, set once by a step that
  holds no key and given to the run, the measurement and the publish
  alike. They write the four values into the result; they do not choose
  them. A `result_refused` result carries zero usage marked as a lower
  bound: the refused file's numbers are not trusted either.

**Telemetry and the guide**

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

### R-039: A guide with a working example

- Requirement: The system shall include a guide that shows a project how to
  add an eval set, with a complete example eval set.
- Why: G-9.
- Acceptance:
  - Given the example eval set of the guide, when a dry run is made on it,
    then it finds no fault.
- Verified by: test

## Quality requirements

### R-041: Judge agreement

- Requirement: Agreement of every judge in use with the owner's labels
  shall be at least 90 percent on at least 20 cases for each judged check,
  measured by R-015 (owner, OQ-027).
- Acceptance: the measurement's result is published in the results place
  under the project `evals`, and every result the judge scored carries the
  agreement in the form C-010 gives (C010-12), so that a reader can be
  shown it next to the score (D-062). Showing it is the site's (site
  BRIEF.md G-5).
- Depends on: OQ-030; SQ-019.
- Verified by: eval

## Safety and data requirements

### R-042: No key, token or address in what the harness writes itself

- Requirement: The system shall never write a key, a token or a network
  address of a person into what it writes itself: every part of a result,
  a log line or telemetry other than text it copies unchanged from the
  eval set, a label set, the feature's output or a judge's answer.
- Why: brief, constraints "Keys"; results are public.
- Acceptance:
  - Given marker values set as every key the run can read, and a feature
    and a judge whose texts hold no marker, when a run is made, then no
    marker appears in the result, the harness's output or telemetry.
  - Given a feature that raises an error whose message holds a marker,
    when the run is made, then the marker is in neither the result nor the
    harness's log lines; the error is recorded by its kind.
- Verified by: test
- Note: what is copied unchanged is published or logged as it came: a
  case's input and expected values and a labelled case's shown text, from
  files in the repository; the feature's answer, citations and printed
  output (R-029); a judge's one-sentence reason. Keeping keys and
  addresses out of the first two is the duty of whoever writes those files
  and of the project (C005-19). A judge is sent only the case and its
  output (R-044), so its reason can repeat a key only if one of those held
  it. A run has no visitor, so no person's address reaches it (C009-30).
  When platform offers a public call that strikes key values from a text,
  the harness passes copied text through it; that is a later amendment.
  A harness failure names code locations (R-024; S-26): module names as
  Python imports them, function names and line numbers. These come from
  the code, never from the error's text or a file path on the machine, so
  they can hold no key and no address.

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
- Depends on: platform's fake gateway, which C-009 says does not exist yet
  (its "Conformance", platform task T-12).

## Interfaces

| Contract | Interface | This project | Location |
| --- | --- | --- | --- |
| C-005 | Eval run: what a project hands the harness and gets back | provides | `contracts/c-005-eval-run.md` |
| C-010 | Eval result: the format of a result and where published results are read | provides | `contracts/c-010-eval-result.md`, `contracts/c-010-eval-result.schema.json` |
| C-001 | Project description: the `evals` command of a project, and this project's own description | consumes | `../platform/contracts/c-001-project-description.md` |
| C-002 | Telemetry in | consumes | `../platform/contracts/c-002-telemetry.md` |
| C-009 | Model access | consumes | `../platform/contracts/c-009-model-access.md` |

All five are Proposed. `platform` is not a consumer of C-005 or C-010: its
gate reads only the exit status (platform OQ-023). C-005 was settled with
`ask-boris`. C-010 has not been agreed with `site`, whose spec is not
started; it is checked against the site's needs when that spec is written
(OQ-041).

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
  label set changes, one check and one judge to a run, each within 2,000
  units (R-046). How it is started in CI is open (OQ-030).
- **Where it is published.** In the results place under the project
  `evals`, and carried in every judged result so the site can show it next
  to the score (D-062).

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
- Judges served through OpenRouter. A measurement alone would need the
  day's whole share of 20 requests. Proposed here.
- One judge call scoring several checks (owner, OQ-039).
- Running a case several times to measure how much scores vary. It would
  cost allowance the run does not have (OQ-017).
- Checks for tool calls, extracted documents and investigations with hidden
  ground truth beyond R-006. They come with the specs of `odoo-copilot`,
  `doc-intake` and `incident-agent`.
- A way for the owner to start a real run by hand outside CI (OQ-021).

## Traceability

Tests are written before the code they prove and carry their requirement in
their name, for example `test_r024_only_passed_is_zero`. They are in
`harness/tests/` (standard library only) and `harness/tests_on_fakes/`
(through platform's library, on its fakes). "Partly" means some of a requirement's criteria have a
test and the rest wait for a later task of the design.

| Requirement | Test or eval case | Status |
| --- | --- | --- |
| R-001 One command runs an eval set | `test_r001_*` in `test_cli.py`, `test_run_evals_sh.py` and `test_install_sh.py` | Partly (T-01): the command, its one eval set file, the script a project calls and the script that builds its environment. Running the cases waits for T-04 to T-07 |
| R-002 The eval set is read from the project's folder | `test_r002_*` in `tests_on_fakes/test_evalset_file.py` | Partly (T-04): the eval set is read from one file, and its project must be the folder it is in and the one its description names. Since C-005 amendment S-27 a project may keep one description per part, one folder down beside its `SPEC.md`: every such description must name the project, and an eval set inside a part is refused with the reason. That the harness's own folder holds no other project's case is not tested yet |
| R-003 A faulty eval set is refused before any model is called | `test_r003_*` in `test_evalset.py`, `test_runner.py`, `tests_on_fakes/test_evalset_file.py` and `tests_on_fakes/test_cli_run.py` | Partly (T-04, T-07): every rule the files can show, entry points found before any case, and the command ending with status 3 and the fault named. A result for the refusal waits for T-11 |
| R-004 Every case names the requirement it proves | `test_r004_*` in `test_evalset.py`, `test_specreader.py` and `tests_on_fakes/test_evalset_file.py` | Built (T-04, T-05): a case naming no requirement, one not written as an ID, or one the project's spec does not have is refused |
| R-005 The feature is called through the project's entry point | `test_r005_each_cases_input_reaches_its_entry_point` in `test_runner.py` | Built (T-07) |
| R-006 The feature never sees what is expected | `test_r006_*` in `test_runner.py` | Built (T-07) |
| R-007 A feature that breaks on a case fails that case | `test_r007_*` in `test_runner.py` | Built (T-07) |
| R-008 Each case is run once | `test_r008_*` in `test_runner.py` and `test_cli.py` | Built (T-01, T-07) |
| R-009 A dry run needs no key and spends nothing | `test_r009_*` in `tests_on_fakes/test_dry_run.py`, `tests_on_fakes/test_dry_run_variable.py`, `test_cli.py`, `test_run_evals_sh.py` and `tests_on_fakes/test_platform_library.py` | Built (T-01, T-03, T-12) for fixed checks. Its exit statuses are those of S-18 (OQ-059). A dry run makes no judge call: the design's scripted judge calls are open as OQ-070, since a dry run can name no candidate on the fakes and has no verified judge. `EVALS_DRY_RUN` is `1` while a dry run calls the project's code and as it was afterwards, however it ends (S-22) |
| R-010 Fixed checks | `test_r010_*` in `test_checks_fixed.py` | Partly (T-06): all eleven checks of C005-7, each on an output that meets it and one that does not, scored twice; the list is closed, and each check says which kind of output it applies to. An eval set that names an unknown or unfitting check, a wrong expected value or an invalid pattern is refused (T-04) |
| R-011 Judged checks | `test_r011_*` in `test_checks_judged.py`, `test_runner.py`, `test_ending.py` and `tests_on_fakes/test_judged_real.py` | Partly (T-15): the instructions with their version, one named-model call for each judged check asking for a verdict and a sentence, and an unreadable answer ending the run as `judge_answer_unreadable` after its call is counted. A real run judges with a verified judge (`test_r011_*` in `test_realrun.py`, T-16). On `main` the command hands the run the checkout named in `EVALS_RESULTS_ROOT` (P-010 (2)); nothing sets it until platform builds that checkout, so a real run with a judged check still ends before any call |
| R-012 No judge call for a case that already failed a fixed check | `test_r012_*` in `test_runner.py` and `tests_on_fakes/test_judged_real.py` | Built (T-07, T-15): such a case is failed, its judged checks are marked not judged, and no judge call is made for it, also through platform's fakes |
| R-013 The judge is of another family than the model judged | `test_r013_*` in `test_judges.py`, `test_realrun.py`, `test_ending.py` and `tests_on_fakes/test_judged_real.py` | Built (T-16): for each case the first verified judge whose family differs from every model that answered, the fallback included; none ends the run as `no_judge_of_other_family`, and an answering model with no family as `unknown_model_family`. In use once a judge is on platform's allowed list (P-011) |
| R-014 An unverified judge stops the run | `test_r014_*` in `test_judges.py`, `test_realrun.py` and `tests_on_fakes/test_judges_platform.py` | Built in the harness (T-16): a judge is verified by its newest finished measurement under `evals/runs/` of the results root, made with the instructions now in use; a later label set takes an agreement's place only when measured; a file there that is not a result of `evals` verifies nothing; a judged check without a verified judge ends the run before any call. `judges.yaml` is compared with platform's allowed list. On `main` in CI the command reads the results root from `EVALS_RESULTS_ROOT`, the name agreed with platform (P-010 (2); `test_r014_*` in `tests_on_fakes/test_command_run.py`); nothing sets it until platform builds the checkout; depends on SQ-019, OQ-030. Amended by S-23 (two measurements, R-032): not built |
| R-015 Agreement with the owner's labels is measured | `test_r015_*` in `test_measure.py`, `test_labels.py` and `tests_on_fakes/test_measure_real.py` | Partly (T-17): one named judge on one check is measured against a label set, through platform's fakes too, and the result names the judge, the instructions version, the label set digest, the date and both kinds of disagreement; what `judges` reads back from it verifies the judge. `python -m portfolio_evals measure <label set file> --judge <provider/model>` starts one (`test_r015_*` in `tests_on_fakes/test_measure_command.py`). The three criteria of a start that names no pair are T-26; depends on OQ-030. Amended by S-23 (constructed and owner-labelled agreement apart, unstable cases): not built |
| R-016 Labels come from the owner or from an approved construction | `test_r016_*` in `test_labels.py` and `tests_on_fakes/test_measure_real.py` | Built (T-17): a label not recorded as set by the owner, with how and on which date, refuses the set; a measurement leaves the label file as it was. No label exists yet (T-21). Amended by S-23 (constructed labels, checked): not built; D-062 and D-072 amended 2026-12-09. The method `by-construction/1` is approved and written in `labels/methods.md` (2026-12-09); nothing checks it yet (T-17) |
| R-017 A label set can show a careless judge | `test_r017_*` in `test_labels.py` and `tests_on_fakes/test_measure_real.py` | Built (T-17): fewer than 20 cases, or fewer than a quarter of passes or of fails, refuses the set. Amended by S-23 (6 owner-labelled cases, 3 fails among them, and the audit sample): not built |
| R-018 A case passes only if all its checks pass | `test_r018_*` in `test_verdict.py` | Partly (T-08): the rule and the names of the failed checks. Showing them in a result waits for T-11 |
| R-019 A requirement is met by its threshold | `test_r019_*` in `test_verdict.py` | Partly (T-08): the first three criteria, and a threshold that does not fit its cases is never scored. Such an eval set is refused (T-04) |
| R-020 The run stays inside its allowance | `test_r020_*` in `test_allowance.py` and `test_runner.py` | Partly (T-09): counting, the two limits, unreported usage and no case after a limit are built. A run that reached or crossed a limit, or whose usage is unknown, ends as did not finish with its result (`test_r020_*` in `test_realrun.py`). A run on `main` keeps its usage so far in a file (`test_r020_*` in `test_usagefile.py`, T-25). Each judge call is counted, an unreadable one too, and none is made once a limit is reached (`test_r020_*` in `test_runner.py` and `test_result.py`, T-15); depends on OQ-031 |
| R-021 A run that cannot finish is told so before it starts | `test_r021_*` in `test_allowance.py` | Not met: the comparison is built (T-09), but what is left of the day is unknown until platform offers it (its OQ-061 (b); T-20) |
| R-022 A refused or faulty model call ends the run | `test_r022_*` in `test_ending.py`, `test_runner.py` and `tests_on_fakes/test_ending_real.py` | Partly (T-10): each refusal ends the run with its own reason, for the feature's calls. A refusal ends the run with status 2 and a result with no score (`test_r022_r030_*` in `test_realrun.py`). A refused judge call ends the run with the refusal's reason, and a judge not on the allowed list is refused before any request (`test_r022_*` in `tests_on_fakes/test_judged_real.py`, T-15), where the fake gateway itself refuses |
| R-023 The run ends itself before the job is cut off | `test_r023_*` in `test_ending.py` and `test_realrun.py` | Built for the run: the deadline between cases, and the watchdog, which writes the one result when the run is stuck inside a call. The command starts it |
| R-024 The exit status is the verdict | `test_r024_*` in `test_cli.py` and `test_run_evals_sh.py` | Partly (T-01): the five values, zero only for passed, an unexpected error and a misused command end non-zero. The verdict of a finished run and its status are in `test_verdict.py` (T-08). A run ends with the status of its verdict and names the requirements not met (`test_r024_*` in `test_realrun.py`); from the command too (`test_r024_*` in `tests_on_fakes/test_command_run.py` and `test_cli_run.py`). Amended by S-26 (where the harness failed: `test_r024_a_harness_failure_names_where_it_was_raised` and `test_r042_a_harness_failure_names_no_text_and_no_path` in `test_cli.py`): not built |
| R-025 Nothing lets a run pass below its thresholds | `test_r025_*` in `test_cli.py`, `tests_on_fakes/test_dry_run.py` and `tests_on_fakes/test_dry_run_variable.py` | Partly (T-01, T-12): the declared options are exactly the known ones; the two declared variables are read in one function and can only refuse; `--dry` is refused on `main` in CI. The criterion on a run with a requirement not met waits for the real run. A real run removes `EVALS_DRY_RUN` before any of the project's code is imported or called, and only two functions beside the reader touch the environment, for that variable alone (S-22) |
| R-026 Only development, only through the library | `test_r026_*` in `tests_on_fakes/test_platform_library.py` | Partly (T-03): a text call and an embedding call go through platform's library to its fake gateway, as development. A run handed any environment but development ends before any call, and a whole run of the guide's example is observed on the fakes (`test_r026_*` in `test_realrun.py` and `tests_on_fakes/test_real_run.py`). The command reads `PLATFORM_ENVIRONMENT` as C009-2 allows since C-009 version 0.5, in its exact form only, and a real run outside development ends `wrong_environment` before any call (`test_r026_*` in `test_cli.py` and `tests_on_fakes/test_command_run.py`) |
| R-027 Every run on main leaves a result | `test_r027_*` in `test_result.py` | Partly (T-11): a passed, a failed and an unfinished run each write one valid file. A run leaves exactly one file on every end (`test_realrun.py`). From the command, on `main` in CI, every end leaves one result, a refused eval set included (`test_r027_*` and `test_r003_r027_*` in `tests_on_fakes/test_command_run.py`). A job that left none gets a `no_result` result from `publish`: when its command failed, and for a project's eval job also when it ended with zero, where the publish then fails (S-20); a measurement that ended with zero publishes nothing (`test_r027_*` in `test_publish.py`, T-25) |
| R-028 What a result of a finished run says | `test_r028_*` in `test_result.py`, `test_schema.py`, `test_evalset.py`, `test_specreader.py` and `tests_on_fakes/test_evalset_file.py` | Partly (T-04, T-05, T-11): built and valid against the schema. A judged check shows its score, the judge with its family and the judge's sentence, and a case what judging it used (T-15); the result lists the agreement of each judge used with its measurement's run id (T-16); a model's family is shown from the list of R-047 (`test_r028_r047_*` in `test_families.py`) |
| R-029 A result shows each case's text | `test_r028_r029_a_case_shows_its_text_and_its_scores`, `test_r029_a_retrieval_case_shows_its_sources` | Built (T-11) |
| R-030 A run that did not finish shows a reason and no score | `test_r030_*` in `test_result.py` and `test_schema.py` | Partly (T-11): the harness's own did-not-finish result. The result for a job that left none carries the usage last recorded as a lower bound, or zero (`test_r027_r030_*` and `test_r030_*` in `test_publish.py` and `test_usagefile.py`, T-25) |
| R-031 A result says how far it can be repeated | `test_r031_how_far_it_can_be_repeated` | Built (T-11) |
| R-032 A judge gates only above the bar | `test_r032_*` in `test_judges.py` | Built (T-16): 18 of 20 is verified, 17 of 20 is not, and fewer than 20 cases never is. Amended by S-23 (two measurements on different days, at most one owner-labelled case missed, the lower shown): not built |
| R-033 Results are published as files, with their history | `test_r033_*` in `test_publish.py` | Built on the harness's side (T-18): the list is rebuilt from the files, newest first, with the last that passed. A finished run's entry carries its counts of cases (C010-6, changed 2026-12-06). The publish job and the results place are platform's (SQ-019, P-010) |
| R-034 A published result is never changed | `test_r034_*` in `test_publish.py` | Built on the harness's side (T-18): no result is written over or removed, and the published file is the job's, byte for byte. It rests on `publish` being the only writer of the branch (SQ-019, P-010) |
| R-035 A result that cannot be published fails the run | `test_r035_*` in `test_publish.py` | Partly (T-18): `publish` ends non-zero and says the result was not published. `run` ends non-zero when it cannot write its file, through the command's last line of defence (R-024); the gate needing the publish job is platform's (P-010) |
| R-036 Results carry their format's version | `test_r036_*` in `test_schema.py` and `test_result.py` | Partly (T-11): every result names its version, is checked against the schema before it is written, and every example of C-010 is accepted. The list of results names its version and is checked against the schema, and a file in the results place that is no result stops a publish (`test_r036_*` in `test_publish.py`) |
| R-037 Only runs on main are published | `test_r037_*` in `test_result.py` | Partly (T-11): the rule that says whether a run writes a file. A run that is not on `main` gets its verdict and writes no file (`test_r037_*` in `test_realrun.py`). The command makes a real run that is not on `main` write nothing (`test_r024_r037_*` in `tests_on_fakes/test_command_run.py`). `publish` does nothing outside a run on `main` in CI (`test_r037_*` in `test_publish.py`); depends on SQ-019 |
| R-038 A run reports itself as development telemetry | `test_r038_*` in `tests_on_fakes/test_telemetry_run.py` and `test_telemetry_off.py` | Built (T-13) for a run: one trace for each case on platform's fake receiver, marked development, and the same verdict with no store, an unreachable one or a refusing one. What a store that does not answer costs a run in time is measured and capped at 15 seconds (`test_r023_r038_*`; design amendment S-21). The names it reports under wait for platform's confirmation (OQ-032); a real run from the command reports too |
| R-039 A guide with a working example | `test_r039_the_guides_example_dry_runs_with_no_fault` | Built (T-12): `docs/guide.md` and `examples/evalset/example/` |
| R-040 The harness spends allowance only on judging | `test_r040_*` in `test_checks_judged.py` and `tests_on_fakes/test_judged_real.py` | Built for runs (T-15): through platform's fakes the harness's own calls are one for each judged check of a case whose fixed checks passed, and only `checks/judged.py` calls a model. `measure` will be the second caller (T-17) |
| R-041 Judge agreement | None yet | Not started; depends on OQ-030, SQ-019 |
| R-042 No key, token or address in what the harness writes itself | `test_r042_*` in `test_cli.py`, `test_result.py`, `test_schema.py` and `test_checks_judged.py` | Partly (T-01, T-11, T-15): the command's error line; a result holds errors by kind and fixed sentences only; a schema fault never repeats a value; an unreadable judge answer is told by a fixed sentence, never with the model's text. Telemetry waits for T-13 |
| R-043 Every case declares where its material comes from | `test_r043_a_case_with_no_source_kind_or_another_value` | Built (T-04) |
| R-044 The judge is sent only the case and its output | `test_r044_*` in `test_checks_judged.py` and `tests_on_fakes/test_judged_real.py` | Built (T-15): the request holds the instructions and what C005-8 shows, nothing else, and with markers planted in the environment no judge request through platform's fakes holds one |
| R-045 Preparation is measured apart from the run | `test_r045_a_preparation_without_a_maximum` | Partly (T-04, T-09): a preparation without a maximum is refused; it runs once, is measured apart, and fails as R-045 says (`test_r045_*` in `test_runner.py`). Showing it in a result waits for T-11 |
| R-046 A judge measurement stays inside its own allowance | `test_r046_*` in `test_measure.py` and `tests_on_fakes/test_measure_real.py` | Partly (T-17): 1,600 units for 20 cases finishes; no call starts at 2,000 units and a call that crosses them leaves no agreement, as did not finish with what was attempted. The `measure` command takes one label set, so one check, and refuses a second judge (`test_r046_*` in `test_cli.py`) |
| R-047 The family of every model is listed | `test_r047_*` in `test_families.py` and `tests_on_fakes/test_families_platform.py` | Partly (T-14): the list, and the test that fails when platform's configuration names a model it lacks. The fallback model's family is as the owner accepted it (OQ-040). An answer from a model that is not in the list ends a judged run as `unknown_model_family` (`test_r013_*` in `test_realrun.py`, T-16) |
| R-048 Thresholds equal the project's approved spec | `test_r048_*` in `test_specreader.py` and `tests_on_fakes/test_evalset_file.py` | Built (T-05): the table under "Thresholds in force" is read, compared in both directions, and the spec must be marked approved |
| R-049 A result is published only as what the workflow says it is | `test_r049_*` in `test_publish.py`, `test_result.py` and `test_realrun.py` | Built for `publish` (T-24): the file is held to the workflow's four values and named from them, a refused file is replaced by a `result_refused` result, and a project's job publishes only its kind. The command reads the four values from the gate's eval job and writes them into the result, and refuses with status 4 on `main` when one is missing or malformed (`test_r027_r049_*` and `test_r049_*` in `tests_on_fakes/test_command_run.py`). `measure` is T-17; depends on SQ-019, P-010 |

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
- OQ-040: the family of each model, the fallback's included.
- OQ-041: C-010 is not yet agreed with `site`.
- Platform's fake gateway, which the tests of R-009, R-022, R-026, R-040
  and R-044 need and which does not exist yet (C-009, "Conformance").

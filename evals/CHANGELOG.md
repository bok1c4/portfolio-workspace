# Changelog: evals

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-09

- Built: C-005 amendment S-27 in the harness. A project's folder is also
  found by its `SPEC.md` with descriptions one folder down; every such
  description must name the project; an eval set inside a part is refused
  and told it belongs beside `SPEC.md`; a description two folders down
  makes no project. Tested in `tests_on_fakes/test_evalset_file.py`
  (R-002). Once merged, evals' condition for platform OQ-095 is met;
  platform's build of ADR-0011 is still to come, so no project splits its
  description yet. The design names no rule for the project's folder (it
  follows C-005), so it is unchanged.
- Changed: C-005, amendment S-27, for platform's ADR-0011 (one
  `platform.yaml` per part of a project). C005-1: a project's folder may
  also be the one holding `SPEC.md` with the descriptions one folder
  down; C005-10: the `evals` command sits in one part's description, is
  run from the project's folder (platform R-001, confirmed by platform)
  and written as before; the eval set, package and `requirements.lock`
  stay beside `SPEC.md`. Version kept at 1. Not built: the harness finds a
  project only by `<project>/platform.yaml` until `project_folder` and
  its tests change, and no project splits its description before that
  (platform OQ-095). Agreed by `ask-boris`, `odoo-copilot` and
  `doc-intake` on 2026-12-09, through the coordinating session.
  Decided: the owner, in chat on 2026-12-09 ("Approve C-005 addition").
- Added: `labels/methods.md`, the construction method `by-construction/1`,
  version 1: how a constructed case is made from a source case, its five
  kinds and what the harness checks of each, the seeded choice of what to
  change, the mix, and the owner's audit of 5 drawn cases. In force; not
  yet checked by the harness (T-17), and no label set uses it yet (T-21).
  Decided: the owner, in chat on 2026-12-09, answering "Approve
  by-construction" to a question that showed the method's exact text and
  version alone, with no other question open (D-072 as amended). An
  earlier "Approve it" was not counted, since another question with that
  answer was still open.
- Changed: docs/design.md, amendment S-25, design only: how S-23 is built.
  The label set file holds constructed cases with their kind, source and
  changed words, a construction block with method and seed, and the
  owner's audit. New: `labels.construction`, which refuses a method with
  no approval line in `labels/methods.md`, and the tool
  `bin/construct-labels`, whose output is checked like any set. `judges`
  verifies a pair on two measurements; a pair is stale until it has two on
  different UTC dates, measured at most once a date. The measurement's
  added fields in C-010 need `site`'s agreement. T-16, T-17, T-21 and T-26
  changed, T-27 added. Not built. `labels/methods.md` is not written yet:
  the method waits for its approval.
  Decided: the owner, in chat on 2026-12-09 ("Approve S-25").
- Added: OQ-075, nothing starts the second measurement on a changed label
  set when no merge touches `evals/`.
- Changed: SPEC.md, amendment S-26: where the harness failed. When the
  harness itself fails with an unexpected error, the command names,
  innermost first, the module, function and line of each frame it passed
  through, and of each error it was raised during or from, at most 30
  frames, never the error's text or a file path; its last line still names
  the error's kind (R-024, with a note on R-042). The wording of where the
  kind goes was fixed after the coordinating session's review; the owner
  approved the fix in chat ("yes"). Raised by gate run 48365224517, where
  `ask-boris`'s run ended "the harness failed (JSONDecodeError)" after a
  capacity refusal and the kind alone could not say where. Not built.
  Decided: the owner, in chat on 2026-12-09 ("Approve S-26").
- Changed: SPEC.md, amendment S-23 (OQ-072 (a), OQ-073): labels by
  construction. R-016 accepts a label made by a construction method the
  owner approved, on a case whose construction the harness checks, as well
  as one the owner gave in their own words. R-017 also refuses a set with
  fewer than 6 owner-labelled cases or 3 owner-labelled fails, or without
  the owner's own verdict on 5 constructed cases drawn by a recorded seed,
  all agreeing. R-032 verifies a judge on its two newest measurements on
  different days, each at 90 percent with at most one owner-labelled case
  missed, and shows the lower. R-014 and R-015 follow: R-015's record gives
  the constructed and owner-labelled agreement apart and the cases scored
  differently between the two measurements. Takes effect once D-062 and
  D-072 are amended (P-023). Not built.
  Decided: the owner, in chat on 2026-12-09 ("approve S-23 as drafted").
- Changed: S-23 after the coordinating session's review, three fixes:
  the harness draws the 5 audited cases itself from the digest of the
  constructed cases, with criteria for a missing, short or wrong audit
  sample and for fewer than 3 owner-labelled fails (R-017); audit verdicts
  are recorded as the owner's words, as labels are (R-017, R-015); a
  changed label set keeps the earlier pair until two measurements on it
  exist, and "different days" means different UTC dates (R-032, R-014).
  Decided: the owner, in chat on 2026-12-09 ("Approve the fixes").
- Added: P-023, the wording of D-062 and D-072 for labels by construction,
  for the coordinating session to put to the owner.
- Changed: OQ-072 resolved by (a); OQ-073 partly answered by S-23.
- Changed: D-062 and D-072 amended on `main` (SQ-020, workspace pull
  request 336); P-023 applied. R-016's dependency, STATUS and OQ-072 say
  so. Added OQ-074: whether a project's result itself says its judge was
  verified partly on constructed cases (D-062's added sentence), and the
  `material` of real cases (D-049).

## 2026-12-08

- Added: T-02, `evals/platform.yaml`: `target: none`, the test command
  only. The gate runs the harness's tests from it like any project's.
  `platformctl validate evals` accepts it.
- Changed: STATUS and P-010 say platform's judge job (P-010 (5), its
  ADR-0008) is on `main`; T-26 now waits only on the owner's labels.
- Changed: OQ-072 is open again. The owner did not label the cases
  ("i approve all of them" was not recorded: R-017) and chose to drop
  `ask-boris`'s R-039 ("drop the requirement"), so T-21 is off its path
  and waits with no date.
- Changed: the owner's labels (T-21) are taken up again (OQ-072): the
  owner keeps `ask-boris`'s R-039, so its production deploy waits on a
  verified judge for both judged checks.

## 2026-12-07

- Added: OQ-073. The candidate judge's answers vary even at temperature 0
  (platform, C-009 version 1.2), so one measurement under R-032 is a
  sample. Not decided whether R-032 should ask for more.
- Added: OQ-072. The owner's labels (T-21) are parked: shown the 40
  candidates in chat, the owner declined to label them now. No label is
  recorded. Three ways on are listed, none decided.

## 2026-12-06

- Changed: the test of R-014 no longer lets the hard label's model be
  missing from platform's allowed list, now that platform has put it
  there (P-011, platform pull request 196). P-010 notes that platform
  built its parts (2) to (4), the publish job; (5) is not built.
- Changed: T-21 follows D-072 (decided by the owner on 2026-12-06): a
  label is recorded only as the owner gave it in their own words, quoted
  per label in the pull request that adds it. The eight answers given by
  picking dialog options are not recorded; the 40 drafted candidates wait
  for labels given that way.
- Decided: amendment S-22 and an addition to C005-16, the variable
  `EVALS_DRY_RUN` (OQ-071), agreed by `ask-boris` and approved by the
  owner in chat on 2026-12-06. R-009 and R-025 each gain a criterion; the
  design's "A dry run" says the same. C-005 keeps version 1.
- Added: S-22 built. A dry run sets `EVALS_DRY_RUN` to `1` before the
  project's code is imported or called and puts back what was there
  however it ends; a real run removes it first. The guide tells a project
  how it may read it. 7 tests, written first, and the environment test of
  R-025 widened to the two new functions.
- Added: OQ-071, `ask-boris`'s request that an entry point can tell a dry
  run from a real run, with drafts: an addition to C005-16 (the variable
  `EVALS_DRY_RUN`, `1` during a dry run, removed by a real run) and
  amendment S-22 to R-009 and R-025. Waiting for `ask-boris`'s agreement
  to the change and the owner's approval of the wording; nothing built.
- Added: the `measure` command, second part of T-17 (R-015, R-046):
  `python -m portfolio_evals measure <label set file> --judge
  <provider/model>`. One judge from `config/judges.yaml`, one label set;
  a second judge or file is refused with status 4, a refused label set
  ends with status 3. On `main` in CI only a measurement of `evals` of
  the kind `judge_agreement` is made, and every end leaves one result.
  9 tests, written first.
- Added: measuring a judge, first part of T-17 (R-015, R-016, R-017,
  R-046). Label sets, `labels/<check>/labels.yaml`, are held to their
  rules and read with the digest of their bytes; a measurement of one
  named judge on one check writes a `judge_agreement` result with its
  agreement, or with none and what it attempted when it did not finish,
  within 2,000 Workers AI units. The judge is shown a labelled case as it
  would be shown a project's. 35 tests, written first: 30 on the standard
  library and 5 on platform's fakes. No label exists yet, and no command
  starts a measurement.
- Added: on `main` in CI the command reads `EVALS_RESULTS_ROOT`, the
  checkout of the published results, and hands it to the run, where the
  judges' measurements are read (R-014), at the owner's word in chat
  ("Yes, wire it"). Unset or empty, or off `main`, the run gets none. The
  declared variables grow to twelve; none is a key. Nothing sets it until
  platform builds the checkout (SQ-019). 4 tests added and one changed,
  written first.
- Added: the judges (T-16; R-013, R-014, R-032). `config/judges.yaml`
  names the hard label's model as the one candidate (ADR-0004). A judge is
  verified from the measurements published under `evals/runs/`; a judged
  check without one ends the run before any call; each case gets the
  first verified judge of another family, or ends as
  `no_judge_of_other_family` or `unknown_model_family`; the result lists
  the agreements used. A test holds `judges.yaml` to platform's allowed
  list, the hard label's model excepted until P-011 is done. 38 tests,
  written first: 35 on the standard library and 3 on platform's fakes.
- Added: P-010 (2) gets a proposed spelling, `EVALS_RESULTS_ROOT`, for the
  checkout of the results the eval job gives the command. Sent to platform
  at the owner's word in chat ("Yes, ask platform"). Platform accepted the
  name the same day (its OQ-072, pull request 174); nothing sets it yet.
- Added: OQ-070, whether a dry run makes judge calls on the fakes.
- Added: the judged checks (T-15; R-011, R-012, R-040, R-044). The
  instructions of `supported_by_sources` and `states_reference_points`,
  version 1 each, in `judge/instructions/` and in the package. The judge's
  request holds the instructions and what C005-8 shows it, nothing else;
  it names the judge and asks for a verdict and one sentence as JSON. An
  answer that is not exactly that ends the run as
  `judge_answer_unreadable`. The runner judges each judged check of a case
  whose fixed checks passed with one call, counted against the run, and
  none once a limit or the deadline is reached. A judged check shows its
  judge and sentence in the result. A real run still ends as "judge not
  verified" before any call until T-16. 37 tests, written first: 30 on
  the standard library and 7 on platform's fakes.
- Changed: the command reads `PLATFORM_ENVIRONMENT`, as C-009 allows
  since its version 0.5 (platform pull request 161), and starts a real run
  only on exactly `development` (R-026). OQ-066 resolved. A real run is
  no longer blocked by the harness; the guide now says that naming an
  `evals` command starts real runs on `main`. 3 tests added and the
  command's tests changed first.
- Changed: P-011 (b) sent to platform at the owner's word: a change to
  C009-2 letting a consumer read `PLATFORM_ENVIRONMENT`, or a public call
  in the library that gives the environment.
- Added: the command starts a real run (OQ-066, at the owner's word in
  chat). On `main` in CI it reads who the run is and where its result goes
  from the gate's eval job (`GITHUB_SHA`, the run's address, and the four
  `EVALS_` values platform's pull request 155 sets), refuses with status 4
  when one is missing or malformed, and every end leaves one result, a
  refused eval set included. The harness's declared variables grow from
  two to ten; none is a key. It does not read `PLATFORM_ENVIRONMENT`
  (C009-2), so every real run ends as `wrong_environment` before any call
  until OQ-066 (a) is settled. 11 tests, written first, and three older
  ones changed. The guide says not to name an `evals` command yet.
- Changed: OQ-066 notes platform's answer: the gate's eval job sets the
  four variables proposed in P-010 and uploads the result folder. Whether
  the harness may read `PLATFORM_ENVIRONMENT` is still open.
- Decided: three changes to C-010, rule C010-6, drafted in OQ-069 and
  approved as worded by the owner in chat on 2026-12-06, before the
  contract is Active. (1) `last_passed` says which version last passed
  its eval set, not that it is deployed; the words "the live version" are
  gone. (2) A project with no published result has no folder; the absence
  of `index.json` means "no result yet". (3) An entry of the list may
  carry `cases` and `passed` for a finished run of kind `eval`, never for
  a run that did not finish. Format version kept at 1. (3) is built in
  the schema, the example list and `publish`; 4 tests, written first.
- Added: P-022, the register's note on C-010 to name the three changes.
- Added: OQ-069, the points on C-010 from the site's draft spec (its pull
  request 140) read as the provider, with drafts of three changes to
  C-010 for the owner: `last_passed` no longer called the live version, a
  project without results has no `index.json`, and optional counts of
  cases in the list. Notes on OQ-034, OQ-041 and OQ-047. P-021 on the
  word "live" in D-060. Nothing in C-010 is changed yet.
- Decided: OQ-068, amendment S-21 to docs/design.md ("Telemetry"). A run
  stops reporting telemetry once ending units of work has cost it more
  than 15 seconds, so a store that does not answer costs a run of any
  size about 16 seconds at most; the cases after that have no trace.
  Decided by the owner in chat on 2026-12-06, and the design's sentence
  approved as worded by the owner in chat the same day. The spec is
  unchanged. Built in `telemetry.py`; 6 tests, written first.
- Added: three tests that measure what telemetry costs a run in time, and
  the finding in `telemetry.py`: at most 1 second for each unit of work
  when the store accepts a connection and never answers, so 72 seconds
  of the 25 minutes for the first eval set; almost nothing when the store
  answers or refuses. OQ-068 proposes an allowance of 15 seconds after
  which a run stops reporting.
- Changed: P-010 now says that the publish job runs only for a project
  whose description names an `evals` command, since with S-20 a publish
  after "no eval set; nothing to run" would place a false `no_result`
  result (noted by the coordinating session's review).
- Added: `telemetry.py` (design task T-13; R-038; C-002). A run reports
  each case and its preparation as one unit of work through platform's
  helper, marked as development; the runner gives each case to its entry
  point inside that unit. Telemetry never changes a run, and no error's
  text is sent. Built on the design's proposed names (project `evals`,
  service `harness`), which platform has not confirmed (OQ-032). 9 tests,
  written first, against platform's fake receiver. No approved text is
  changed.
- Decided: amendment S-20 to SPEC.md (R-027), docs/design.md ("What a
  failed job leaves") and C-010 (the meaning of `no_result`; format
  version kept). A project's eval job on `main` whose command ended with
  status zero and left no result gets a `no_result` result, and its
  publish ends non-zero; the job of the project `evals` keeps the
  exemption of R-015. It closes the case recorded in OQ-063. Drafted at
  the owner's request; wording approved by the owner in chat on
  2026-12-06. Built in `publish.py` and the command, which ends with
  status 2 in that case; 4 tests changed or added first.
- Added: P-020, the register's note on C-010 to name S-20; to P-010 the
  corrected statuses and the condition that the publish job runs only
  when the eval command ran. P-019 marked Applied.
- Decided: OQ-040. The fallback model is listed as the family
  `recursive`, after its listing on its provider's page, which states
  neither its maker nor what it is built on. Accepted by the owner in chat
  on 2026-12-06. No approved text is changed.
- Added: `config/families.yaml`, `families.py` and the test of the list
  against platform's model configuration (design task T-14; R-047). A
  result now names the family of each model that answered, looked up by
  provider and model. The makers of the three Workers AI models were read
  from Cloudflare's own pages on 2026-12-06. The fallback model's maker
  is not stated on OpenRouter's page; it is listed as `recursive`, after
  its listing, marked not verified, and put to the owner (OQ-040). 12
  tests, written first. No approved text is changed.
- Added: `usagefile.py` and the `no_result` result (design task T-25;
  R-020, R-027, R-030). A run on `main` keeps `usage.json` in its output
  folder from its start; `publish --command-failed` publishes a
  did-not-finish result with that usage as a lower bound for a job that
  left no result, and nothing for a command that ended with zero and left
  none. The usage file is not trusted: anything that is not exactly one
  counts as nothing recorded. 15 tests, written first. No approved text
  is changed. P-010 says what the publish job has to pass.
- Decided: OQ-067. A job's file that is no result of C-010 at all is
  refused like one that does not match its job, with a `result_refused`
  result published in its place, as built. Confirmed by the owner in chat
  on 2026-12-06. No approved text is changed.
- Added: `publish.py` and the sub-command `publish` (design tasks T-18
  and T-24; R-033 to R-037, R-049; C010-2 to C010-7). It places a job's
  result under its project by the id the workflow's values give, rebuilds
  the project's list from the files there, never writes over or removes a
  result, and ends in one commit with no push. A file that does not match
  the workflow's project, kind, commit and start time is replaced by a
  `result_refused` result and the command ends with status 2. 23 tests,
  written first. No approved text is changed.
- Added: OQ-067, a file that is no result of C-010 at all is refused in
  the same way, to be confirmed; and to P-010 the command the publish job
  runs, with its statuses.
- Fixed: the first stage of `bin/test.sh` failed in the gate after pull
  request 118: `realrun.py` imported `Loaded` from the module that reads
  YAML, so `tests/test_realrun.py` could not be imported where PyYAML is
  not installed. `Loaded` is now in `evalset.py`, which uses the standard
  library only. So that this cannot come back unseen, the first stage now
  runs Python with `-S`, which hides every installed package on every
  machine.
- Added: `realrun.py`, a real run from a loaded eval set to its verdict,
  its exit status and, on `main`, its one result file (design, "A run";
  R-014, R-020, R-022 to R-024, R-026, R-027, R-030, R-037, R-045). The
  checks that spend nothing come first, the watchdog runs from the start,
  and every end leaves exactly one result. 20 tests on the standard
  library and 2 through platform's library on its fakes, written first.
  No approved text is changed.
- Added: OQ-066, how the command learns the environment, who the run is
  and where its result goes; a spelling is proposed to `platform` in
  P-010. Until it is answered `run` without `--dry` still ends with
  status 4.

## 2026-12-05

- Decided: amendment S-19 to SPEC.md (R-020), docs/design.md and C-010
  (the meaning of `estimated`; format version kept). A case whose feature
  raised or returned an output that does not meet C-005 has the calls of
  that output counted when its list of calls is itself well formed, and
  the run's total is marked as estimated. Wording approved by the owner in
  chat on 2026-12-05. Built in `allowance.py` and `runner.py`; 7 tests,
  written first. A run with any case that raises now shows an estimated
  total, even when that case made no call.
- Decided: OQ-062 (a largest reported amount of 0 stays as built), OQ-063
  (`os._exit` in a project's code stays a recorded limit; R-027 unchanged)
  and OQ-065 (`ask-boris` drops the `label` field; C005-6 unchanged).
  Confirmed by the owner in chat on 2026-12-05.
- Decided: amendment S-18 to SPEC.md (R-009, R-025), C005-16 and
  docs/design.md: how a dry run ends, as ruled in OQ-059 and already
  built. `ask-boris` agreed to the addition to C005-16 by message; wording
  approved by the owner in chat on 2026-12-05. Version of C-005 kept.
- Added: P-018, the register's note on C-005 to name the addition. OQ-064,
  a dry run does not reach a feature's whole path when the feature reads a
  model's answer in an exact form (reported by `ask-boris`).
- Fixed: two defects found by the coordinating session's review of pull
  requests 99 and 101. (1) A project's code that called `sys.exit(0)`
  could end the command with status 0, which reads as passed: the runner
  caught ordinary errors only. An exit in a feature now fails its case, an
  exit on import refuses the eval set, an exit in a preparation is
  "preparation failed", and the command turns any exit raised while an
  eval set is run into status 4. (2) An infinite amount reported by a call
  made the meter's total not a number, which compares false with both
  limits and so switched them off. Such an amount no longer meets C005-6,
  and the meter refuses any amount that is not a finite number of at least
  0, counting all of a list of calls or none. 10 tests, written first.
- Added: OQ-061 (usage of a case that raised or returned a wrong output),
  OQ-062 (a largest reported amount of 0), OQ-063 (what cannot be caught
  in process, `os._exit`), and P-017 (the register's note on C-010 to name
  S-17).
- Added: design task T-12. `harness/portfolio_evals/dryrun.py`: `run --dry`
  checks the eval set as a real run does, runs the preparation and gives
  every case to its entry point once on platform's fakes, with the run's
  allowance and deadline. It scores no check, writes no result and says
  that no quality was measured. `docs/guide.md`, a guide for a project
  session, and `examples/evalset/example/`, a complete synthetic example
  (description, spec with thresholds, eval set, entry points calling
  platform's library) that a test dry-runs. `bin/run-evals.sh` tells a dry
  run where platform's store files are, which the fakes read and the
  installed library does not carry. 12 tests of the dry run on the fakes,
  3 of the script and 3 of the variables, written first.
- Decided: OQ-059, how a dry run ends. With no fault, status 0; an entry
  point that raises or returns an output that does not meet C-005, status
  1 with the cases named, and no check is scored against the fakes'
  answers; `--dry` on `main` in CI is refused with status 4 before
  anything runs. Given by the owner in chat on 2026-12-05. The harness now
  reads two variables GitHub sets, `GITHUB_ACTIONS` and `GITHUB_REF`, in
  one function, and declares them; they can only refuse. The wording for
  SPEC.md and C005-16 is proposed and not yet in those files.
- Added: OQ-060, platform's fakes need files the installed library does
  not carry. Traceability of R-009 and R-039.
- Fixed: two notes from the coordinating session's review of pull request
  103. A result is now written under another name and given its name only
  when whole, so a process ended in the middle leaves no partial
  `result.json` that a later write could not replace. A number that is not
  finite is refused instead of being written as invalid JSON. 3 tests,
  written first.
- Added: design task T-11. `harness/portfolio_evals/result.py` builds the
  result of a finished run and of a run that did not finish in the format
  of C-010, and writes it as one file only after it passes the schema; a
  file already there is never written over. It refuses to give a finished
  result to a run over its allowance, of unknown usage, or with a case
  still waiting for a judge. Every word the harness authors in a result is
  a fixed word or sentence; an error is shown by its kind.
  `harness/portfolio_evals/schema.py` checks a document against the
  contract's schema, carried in the package as a copy a test holds
  identical. The checker is the harness's own, about 130 lines, instead of
  a new pinned dependency: it knows exactly the keywords the schema uses
  and raises on any other. Every example of C-010 is now checked by a
  test, which nothing did before. 32 tests of the result and 20 of the
  schema, written first. Traceability of R-027 to R-031, R-036, R-037 and
  R-042.
- Added: OQ-058, a provider name outside the two C-010 allows.
- Fixed: the watchdog did not end the process. It handed `os._exit` a
  member of the status enumeration instead of its number, so at the
  deadline the result was written, the watchdog's thread died on a type
  error and the process carried on, ending with status 0. Found by the
  coordinating session's review of pull request 102; the tests had used a
  stand-in for the exit and could not see it. It now hands over the
  number. A run that ends while the watchdog is writing waits for it
  (`wait_for_the_end`), so the write is not cut short and the status is
  the watchdog's. 3 tests, two of which start a real child process and
  check its exit status, written first.
- Added: design task T-10. `harness/portfolio_evals/ending.py` gives the
  did-not-finish reason for whatever ends a run early: "limit reached",
  "no capacity" or a fault from the client library, each with its own
  reason, and the run's own endings (allowance, time limit, preparation).
  A deadline of 25 minutes is looked at before every case and after the
  last, so no case starts after it and a run that ends after it gets no
  verdict. A watchdog thread writes the result and ends the process at
  the deadline when the main thread is still inside a call; exactly one
  of the run and the watchdog writes a result. 17 tests on the standard
  library and 2 with platform's own error classes, written first. The
  errors in those 2 are made by the test: no test yet makes the fake
  gateway itself refuse. Traceability of R-022 and R-023.
- Decided: amendment S-17 to SPEC.md (R-020, R-045), docs/design.md and
  C-010 (the meaning of `usage_unknown`; the contract is Proposed and the
  format version stays 1, since no result is published). It writes down
  the three readings of OQ-055 as built: an unreported fallback call is
  one request; usage is unknown when no Workers AI call reported its
  units, whatever a fallback call reported; a preparation that reported no
  units is "preparation failed". C-005 is unchanged. Wording approved by
  the owner in chat on 2026-12-05.
- Decided: OQ-055. The three readings of unreported usage stand as built.
  Given by the owner in chat on 2026-12-05. The spec and design wording
  follows as a separate amendment.
- Added: design task T-09, the allowance. `harness/portfolio_evals/allowance.py`
  holds the run's two limits and a meter that adds up Workers AI units and
  OpenRouter requests from the calls a feature reports, counts an
  unreported call as the largest reported, and says when nothing more may
  start and when the run is over its limit. The runner counts each case's
  calls, starts no case once a limit is reached, and runs a preparation
  once, measured apart against its `max_units`; any error, a wrong return
  or more use than stated is "preparation failed". A preparation that
  cannot be found refuses the eval set before any case. A call naming a
  measure other than the two of C-009 does not meet C005-6. What is left
  of the day answers "unknown" (platform OQ-061 (b)). 16 tests of the
  allowance and 16 of the runner, written first.
- Added: OQ-055 (three readings T-09 made where the design is silent on
  unreported usage), OQ-056 and OQ-057 (two notes from the coordinating
  session's review of the spec reader). Traceability of R-020, R-021 and
  R-045.
- Added: design task T-07, the runner. `harness/portfolio_evals/runner.py`
  finds every entry point before any case runs, runs each case exactly
  once in the order of the file with a copy of its input and nothing else
  of the case, scores its fixed checks, fails a case whose feature raises
  an ordinary error or returns an output that does not meet C005-6, and
  lets the client library's refusals pass through. The command now reads
  the eval set and ends with status 3, the faults named, when it is
  refused. 20 tests on the standard library with a small fake project, and
  5 on the built environment, written first.
- Changed: P-016 marked Applied (coordinating session's pull request 97).
  Traceability of R-003, R-005 to R-008 and R-012.
- Fixed: three crashes in the eval set checker, found by the coordinating
  session's review of pull request 92. A list or a mapping where a word
  belongs (a case's `material`, an entry point's `kind`, an earlier turn's
  `role`) raised an error instead of a refusal. A key of the file is now
  printed in a refusal only when it is a plain name. 4 tests, written
  first, one of which states why a threshold of "at least 0" is accepted
  by the checker: it can only stand if the approved spec says so (R-048).
- Added: OQ-054, whether an entry point's callable is held to the
  project's own package. Not built.
- Added: design task T-05. `harness/portfolio_evals/specreader.py` reads
  three things from a project's `SPEC.md`: whether its status line says
  approved, its requirement headings, and the one table directly under
  "Thresholds in force" in the eval plan. An eval set is refused when a
  case names a requirement the spec does not have (R-004), when a
  threshold differs from the spec's in either direction, or when the spec
  is not approved (R-048). The spec's requirements that no case names are
  kept for the result (R-028). Loading an eval set now does all of this.
  20 tests on the standard library and 6 more on the built environment,
  written first.
- Decided: the keys inside `entry_points` (`callable`, `kind`) and
  `prepare` (`callable`, `max_units`), with three rules on how an eval set
  file is read, approved by the owner in chat and agreed by `ask-boris`;
  written into C005-2, version kept. OQ-053 resolved; proposal P-016
  added. The code of T-04 already does this.
- Added: design task T-04, the eval set file. `harness/portfolio_evals/
  evalset.py` checks an eval set against every rule of C-005 that the file
  alone can show and names every fault with its case, never repeating a
  case's text: fields, unique ids, requirement IDs, entry points and their
  kind, material, input, checks that exist and apply to the entry point's
  kind, expected values present and of the right type, patterns, must-pass,
  thresholds that fit their cases, a maximum for preparation. `evalset_file.py`
  reads the file as plain data, refuses a key written twice, and holds the
  eval set's project to the folder it is in. 33 tests on the standard
  library and 10 on the built environment, written first.
- Added: PyYAML 6.0.4 to `harness/requirements.lock`, under the age rule
  (15 days on the index), with hashes read from the public index.
- Added: OQ-053, the names of the keys inside `entry_points` and `prepare`,
  which C005-2 does not give. Built as proposed; not agreed yet.
- Changed: P-015 marked Applied (coordinating session's pull request 91).
  Traceability of R-002, R-003, R-004, R-010, R-019, R-043 and R-045.
- Fixed: a lock file with a line holding only a backslash made the
  comparison crash with a traceback instead of refusing. A continued line
  with nothing on it, and a file that ends in a continued line, are now
  refused; any other unexpected error ends the comparison with status 4
  and is reported by its kind only (R-042). A line that is not a pin is
  no longer repeated in the refusal, since it may be an address with a
  token in it; the refusal gives its position. 5 tests, written first.
  The crash was found by the coordinating session's review of pull
  request 88.
- Fixed: the real-install test of a package pinned at two versions gave
  the project's pin a hash that matches nothing, so it could not tell a
  refusal for the versions from one for the hash. It now uses a hash the
  harness's file lists and checks that the refusal names both versions.
  Found by the coordinating session's review of pull request 87.
- Decided: an addition to C005-10, approved by the owner in chat and
  agreed by `ask-boris`; version kept. A project's `requirements.lock` is
  compared with the harness's before anything is installed: for a package
  in both, the same version and no hash the harness's file does not list,
  or the install is refused and the package named (OQ-052).
- Added: `harness/portfolio_evals/locks.py`, which reads the two files and
  compares them, and `bin/install.sh` calling it before it builds
  anything. 15 tests on the standard library, 3 on a stub and 2 real
  installs, written first.
- Added: two tests that run `bin/install.sh` for real with a project's own
  `requirements.lock`, in the second stage of `bin/test.sh`: a package
  pinned at two versions fails the install (C005-10), and a project
  repeating a pin exactly installs. Asked for by the coordinating
  session's review of pull request 85.
- Added: OQ-052. For a package pinned in both files at the same version,
  the installer checks only the first file's hashes and ignores the
  second entry. Safe today because the harness's file is named first, but
  it rests on argument order. A comparison of the two files before the
  install is proposed; not built.
- Decided: two additions to C-005, approved by the owner in chat and
  agreed by `ask-boris`; version kept. C005-7: `cites_only_allowed` and
  `citations_match` pass when no citation is given, and a case that needs
  a citation names `has_citation` as well (OQ-050). C005-10: a project's
  own packages come from a hash-pinned `requirements.lock` at the root of
  its folder, installed together with the harness's pins in the step that
  holds no key (OQ-051).
- Added: `bin/install.sh` installs a project's `requirements.lock` in the
  same hash-checked install as the harness's. 3 tests on a stub, written
  first.
- Changed: `harness/requirements.lock` now states a rule for a pin: only a
  release that has been on the public index for at least 7 days, and where
  a required range allows none that old, the oldest it allows. Pins
  changed to follow it: `idna` 3.21 to 3.20, and OpenTelemetry 1.46.1 to
  1.45.3 with its companions 0.67b1 to 0.66b3. 1.45.3 is four days old and
  is the one stated exception, because platform's library asks for 1.45.3
  or newer. Raised by the coordinating session's review of pull request
  81. Installed again and all tests run.
- Added: OQ-051, how a project's own packages are installed in the eval
  environment. Proposed as an addition to C005-10; nothing built.
- Fixed: three gaps in the fixed checks, found by the coordinating
  session's review of pull request 78. A call that does not say whether it
  is a text or an embedding call (C005-6) no longer slips past
  `max_text_calls` and `max_call_tokens`: such an output fails both. A
  boolean or a negative number is not a token count. An expected value of
  the wrong type (a string for a number, a boolean, a string for a list)
  is a fault of the eval set and gets no score. 5 more tests, written
  first.
- Added: OQ-050, a sentence proposed for C005-7 saying that
  `cites_only_allowed` and `citations_match` pass when nothing is cited.
  Now stated in a test; the contract is unchanged until `ask-boris` and
  the owner agree.
- Decided: by the owner in chat ("Yes, go ahead"): package hashes may be
  read from the public package index and the pinned packages installed on
  this machine for the tests.
- Added: the rest of design task T-01. `bin/install.sh` builds the
  environment in two installs: the pinned packages, hash-checked and built
  packages only, then platform's library, the harness and the project's
  package from copies, with no network. `harness/requirements.lock` pins
  17 packages with hashes read from the public package index. 9 tests on a
  stub, written first.
- Added: design task T-03. Platform's library and its fakes install from
  `evals/` and answer a text call and an embedding call on the fakes. 5
  tests in `harness/tests_on_fakes/`, written first. `bin/test.sh` now has
  two stages; the second builds its own environment unless `EVALS_VENV`
  names one.
- Changed: Traceability of R-001, R-009, R-022 and R-026 in SPEC.md; an
  answer to platform's OQ-062 (k) added to P-011.
- Decided: C005-7 made exact, approved by the owner in chat and agreed by
  `ask-boris`: a pattern of `citations_match` is a regular expression the
  whole source must match; a source is read as returned; a text call that
  reports no tokens fails `max_call_tokens`; an eval set whose case names
  a check that does not apply to the kind of its entry point is refused.
  OQ-049 resolved; proposal P-015 added. The version of C-005 is kept.
- Added: `citations_match`, the eleventh fixed check, and the table of
  which kind of output each check applies to. 7 more tests, written first.
  T-06 is complete; refusing an eval set for a check is T-04's.
- Added: design task T-08. `harness/portfolio_evals/verdict.py`: a case
  passes only if all its checks pass (R-018); a requirement is met when at
  least its threshold of cases passed and no "must pass" case failed, a
  case naming two requirements counting for both (R-019); a finished run
  passed only if every requirement was met, and the exit status follows
  the verdict (R-024). A fault of the eval set raises an error instead of
  being scored. 19 tests, written first.
- Changed: P-014 marked Applied (coordinating session's pull request 79,
  decision D-070). Traceability of R-018, R-019 and R-024 in SPEC.md.
- Added: design task T-06, in part. `harness/portfolio_evals/checks/fixed.py`
  with ten of the eleven fixed checks of C005-7 as pure functions, in a
  list a project cannot add to. 19 tests, written first, named for R-010.
  `citations_match` is not built: C005-7 does not say what kind of pattern
  it takes (OQ-049, asked of `ask-boris`).
- Changed: the test that the harness reads no environment variable now
  reads the package's source instead of trusting a table the code declares
  about itself (R-025), as the coordinating session's review asked.
- Changed: P-012 marked Applied (coordinating session's pull request 72).
  Traceability of R-010 and R-025 in SPEC.md.
- Decided: the build started, at the owner's word, passed on by the
  coordinating session. STATUS.md, phase Build.
- Added: design task T-01, in part. The package `portfolio_evals` in
  `harness/`: the command `run <eval set file>` with `--dry`, every option
  declared in one table, the exit statuses 0 to 4 of C005-11, and an
  unexpected error or a misused command ending with status 4 and reported
  by its kind only. `bin/run-evals.sh`, which starts the command in an
  environment built beforehand and installs nothing. `bin/test.sh`. 23
  tests, written first, each named for its requirement (R-001, R-008,
  R-009, R-024, R-025, R-042). Running an eval set is not built: the
  command ends with status 4 until it is.
- Changed: the Traceability table of SPEC.md for those six requirements.
- Decided: `docs/design.md` approved by the owner in chat (D-008), and
  ADR-0001 to ADR-0004 accepted. The approval covers the harness's side.
  The results branch and the publish job stay a proposal to `platform`
  and the owner (SQ-019), as the design says.
- Changed: the spellings the design fixed are written into
  `contracts/c-005-eval-run.md`: the `evals` line, an entry point, the
  call of `prepare`, and the exit statuses 0 to 4. OQ-016 and OQ-046
  resolved. STATUS.md stays in phase Design until the owner starts the
  build (D-022).
- Decided: amendments S-12 to S-16 to SPEC.md, C-005 and C-010, approved by
  the owner in chat (D-008). They were drafted with the design after three
  independent reviews.
  S-12, a job on `main` that failed or was cut off without a result gets a
  published did-not-finish result, `no_result`, with the usage the harness
  last recorded, marked as a lower bound (R-020, R-027, R-030; C010-8,
  C010-10, new C010-17; schema and one example).
  S-13, a run in which calls were made and none reported its usage does
  not finish, `usage_unknown` (R-020; C005-13; C010-10).
  S-14, a result is published only as the project, kind, commit and job
  attempt's start time the workflow gives; a refused file is replaced by a
  did-not-finish result, `result_refused` (new R-049; C010-3, C010-6,
  C010-7, C010-10).
  S-15, a measurement started without naming a pair measures the first
  stale, measurable pair that is not excluded, or nothing; an unfinished
  attempt records its pair (R-015, now verified by test and eval; two
  glossary terms; C010-10; schema and one example).
  S-16, R-042 covers what the harness writes itself; what an entry point
  returns or prints is the project's duty (R-042; new C005-19).
  `ask-boris` agreed to the changes of C-005, which keeps version 1. C-010
  keeps format version 1: no result has been published.
- Changed: `contracts/c-005-eval-run.md` says Active (D-069); the design
  draft says the amendments are made. OQ-048 resolved; proposal P-014
  added.
- Changed: P-013 marked Applied; the register's activation rule is decision
  D-069. C-001, C-002, C-005 and C-009 are Active, C-010 stays Proposed and
  its provider's side may be built. The design draft no longer names the
  rule as a blocker.
- Changed: final edits to the drafted amendments. S-12, S-13 and S-14 go
  together; S-14 keeps the result format at version 1 and does not change
  C-005; S-15's criteria no longer collide, its terms go to the glossary,
  and an unfinished attempt is recorded only when a pair had been chosen;
  S-16 covers every text the harness copies unchanged, a judge's reason
  included, and rewords R-042's title and first criterion. Three needs of
  the publish job added to P-010. Still a draft.
- Changed: the design draft after a third review. S-12 applies only to a
  job that failed or was cut off, and S-15 says a start with nothing to
  measure is not a run; a result's id comes from the job attempt's start
  time, so a job started again publishes a new result; the first slice now
  holds T-24, so nothing is published before a result is held to its job;
  the `evals` command of this project is its own task, T-26; R-042's gap
  is put to the owner as amendment S-16 instead of left as a limit; an
  unfinished measurement is not repeated blindly (S-15); the allowed list
  is not read at run time. Five amendments for the owner, S-12 to S-16,
  with their final wording in the design. Still a draft.
- Changed: the design draft and ADR-0002 and ADR-0003 after a second
  review. The harness reads no key variable and guards only what it
  writes itself (R-042); the check of a result file against the workflow
  is stated as depending on amendment S-14, without which the design
  should not be approved; a crashed job's result waits for S-12; the write
  token is on a step that runs git alone; R-034 rests on `publish` being
  the branch's only writer; the second clock, the marker file and the
  cross-check of reported calls are removed; installs never happen beside
  keys; a second measurement comes with the next merge, not a re-run.
  ADR-0003 is now "the feature reports its model calls". Still a draft.
- Changed: OQ-048 now holds four amendments for the owner, S-12 to S-15,
  with their wording in the design; additions to P-010, P-011 and P-012.
- Changed: the design draft and ADR-0002 to ADR-0004 after an independent
  review passed on by the coordinating session. `publish` no longer trusts
  the result file for project, kind and commit; the circular activation of
  the contracts is named as a fifth dependency (P-013); the order measure,
  publish, then the other projects, and the two-day sequence for two
  judged checks, are stated; installing is kept in a step without keys;
  the command always leaves a result or a marker; the write permission and
  its conflict with the workflow's own rule are stated plainly; SQ-019 is
  offered, not settled; candidates are separated from verified judges;
  eleven fixed checks, not nine; the `validate` sub-command is dropped.
  Still a draft.
- Added: OQ-048, three amendments to approved text the design asks the
  owner for (S-12 to S-14); proposal P-013; additions to P-010.
- Decided: by the owner in chat, taken into the design draft: the owner
  labels the judge's cases in chat, and a session records each label
  exactly as given (OQ-044).
- Added: `docs/design.md` as a full draft: components, four main flows, how
  each of the 48 requirements is met, interfaces, data, test strategy,
  what the gate must do, risks and 23 tasks. Not approved.
- Added: ADR-0001 (a command-line package), ADR-0002 (results on their own
  branch, written by a second job), ADR-0003 (the feature reports its model
  calls), ADR-0004 (the first judge is the hard label's model). All
  Proposed.
- Added: OQ-044 to OQ-047; proposals P-010 and P-011 for `platform` and
  P-012 for `shared/`.
- Changed: STATUS.md, phase Design.

## 2026-12-04

- Decided: the wording of C005-9 for the thresholds table, approved by the
  owner in chat: found by the heading "Thresholds in force", one table,
  columns Requirement, Cases, Must pass at least. OQ-042 resolved; R-048's
  dependency note in SPEC.md updated to match.
- Changed: proposals P-007, P-008 and P-009 marked Applied (coordinating
  session's pull request 57).
- Added: OQ-043, what makes a judge be measured again after a label set
  changes; a point for the design from the coordinating session's review.
- Decided: an amendment to the approved SPEC.md, C-005, C-010 and BRIEF.md,
  approved by the owner in chat (D-008). It was drafted after an
  independent review passed on by the coordinating session. Changes:
  S-1, a judge measurement has its own allowance of 2,000 units, one check
  and one judge to a run (new R-046; R-015; owner, OQ-037).
  S-2, no run above its allowance gets a verdict, also when the last case
  crosses it (R-020).
  S-3, preparation states a maximum, and a run does not start unless the
  day's share covers the run and that maximum (R-021, R-045); BRIEF.md G-6.
  S-4, the judge is chosen case by case among verified judges, and the
  family of every model is listed (R-013, R-014, new R-047).
  S-5, a changed label set does not end an agreement until a new
  measurement replaces it; dependencies on how a measurement is started
  and ordered are stated (R-014, R-015, R-041).
  S-6, the harness produces result files; who places them is left to
  SQ-019 (R-027, R-033 to R-035, R-037).
  S-7, thresholds must equal the project's approved spec, compared in both
  directions (new R-048; owner, OQ-038).
  S-8, the tests that need platform's fake gateway say so (R-009, R-022,
  R-026, R-040, R-044).
  S-9, a result holds each case's expected values and judge usage, and the
  cited passages are stated to be public (R-028, R-029; C005-6).
  S-10, C-010 and its schema: reasons are an open list with four new ones;
  a judge measurement has its own shape and an example; the schema refuses
  a passed result with an unmet requirement and five similar cases.
  S-11, smaller points: tighter acceptance in R-002, R-008, R-010, R-024,
  R-025, R-028 and R-031; R-023 counts preparation time; R-040 and R-045
  moved to where they belong; group headings no longer look like
  requirements; one judge call for each judged check (owner, OQ-039).
- Added: OQ-037 to OQ-042, proposal P-009, and additions to P-004, P-006
  and P-008.
- Decided: SPEC.md approved by the owner in chat (D-008), R-001 to R-045.
  The approval covers the points marked "proposed here": a case passes only
  if all its checks pass, no judge call after a failed fixed check, the
  make-up of a label set, the 25-minute limit, published results never
  changed, and a run failing when its result cannot be published.
- Added: SPEC.md as a full draft, R-001 to R-044, with its eval plan (the
  judge measured against the owner's labels) and traceability table.
- Added: `contracts/c-005-eval-run.md`, and `contracts/c-010-eval-result.md`
  with its schema and three examples. Both Proposed.
- Decided: by the owner in chat, taken into SPEC.md: a judge counts toward a
  gate only at 90 percent agreement on at least 20 labelled cases (OQ-027);
  a run with an unverified judge fails (OQ-028); at most 5 OpenRouter
  requests per run (OQ-026); a published result holds each case's full text
  (OQ-029).
- Changed: OPEN_QUESTIONS.md. OQ-005, OQ-011, OQ-022, OQ-023 and OQ-026
  resolved; OQ-030 to OQ-035 added; proposals P-006 to P-008 added.
- Changed: STATUS.md, phase Spec.
- Changed: C-005, C-010 and SPEC.md after `ask-boris` stated its needs:
  several entry points and a retrieval output, thresholds as "N of M", four
  more fixed checks, calls and units for each case, and R-045 for
  preparation, which the owner decided is outside the 1,000 units but
  measured and published (OQ-036). OQ-035 resolved.
- Decided: an amendment to the approved BRIEF.md, approved by the owner in
  chat: eval cases are synthetic or drawn from material the owner has
  already published, and a visitor's question is never an eval case, as
  D-049 now says (ask-boris OQ-028). Three sentences changed; nothing else.
- Changed: proposals P-001, P-002 and P-005 marked Applied (coordinating
  session's pull request 45): C-005 is the eval run, C-010 the eval result,
  SQ-019 the question of how a result reaches the site, and the owner's
  answers are D-060 to D-063.
- Decided: BRIEF.md approved by the owner in chat (D-008). The approval
  covers the non-goals, fixed checks before a judge, and the order of
  delivery, which no earlier decision covered.
- Changed: BRIEF.md rewritten as a full draft: purpose, users, what a project
  hands over and gets back, goals G-1 to G-9, non-goals, constraints with
  their decisions, dependencies and an order of delivery.
- Changed: OPEN_QUESTIONS.md. OQ-002, OQ-003, OQ-004, OQ-006, OQ-007 and
  OQ-009 resolved from decisions already made; OQ-010 to OQ-024 added.
- Added: proposals P-001 to P-004 for `shared/` and `platform`.
- Changed: STATUS.md, phase Brief.
- Decided: by the owner in chat, taken into BRIEF.md: no deployed service
  (OQ-010); at most 1,000 Workers AI units per eval run (OQ-013); the owner
  labels cases by hand to check the judge (OQ-018); eval sets run again when
  the harness or the model map changes, with no scheduled run (OQ-019);
  results are files in this repository, failed runs are published, and an
  unfinished run is listed with no score (OQ-012).
- Added: OQ-025, OQ-026 and proposal P-005.

## 2026-12-03

- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), SPEC.md (not
  started), STATUS.md, CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Decided: this project exists as its own repository (D-010).

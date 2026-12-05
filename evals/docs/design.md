# Design: evals

- Status: Draft, not approved
- Spec: approved 2026-12-04, amended 2026-12-04
- Last updated: 2026-12-05

How the harness of SPEC.md is built. Nothing here is built yet; no code and
no test exists. A point marked "proposed here" is a choice this design makes
and the owner approves, or changes, with it. A point marked "needs platform"
cannot be built by `evals` alone: it is asked of `platform` in
OPEN_QUESTIONS.md and named again under "Deployment and operations". A point
marked "needs an amendment" has no requirement behind it yet: it is not
built until the owner has approved the change to the spec or contract
listed under "Amendments this design asks for".

## Summary

The harness is one Python package, `portfolio_evals`, kept in `evals/harness/`
and run as a command inside the `evals` job of platform's `gate` workflow
(ADR-0001). It deploys nothing (D-063).

A project's `evals` command starts it with the project's eval set. The
harness checks the eval set against C-005 and against the project's approved
spec, runs the project's preparation, gives each case's input to the
project's entry point, scores the output with fixed checks and, where a case
asks for it, one judge call for each judged check, keeps count of what the
run used, and ends with the verdict as its exit status. It always writes one
result file in the format of C-010.

A second, short job publishes that file: it adds it to a branch of this
repository that holds nothing but results, and rebuilds the project's list
of results from the files there (ADR-0002). The site reads that branch when
it builds. This is what `evals` proposes for SQ-019. The workflow is
platform's and the permission is the owner's to allow, so approving this
design settles only the harness's side: the `publish` command and the
layout it writes. SQ-019 stays open until platform has designed its side.

The judge is checked the same way a project is: the harness has an eval set
of its own, the owner's hand-labelled cases, and a `measure` command that
scores one judge on one judged check and publishes the agreement. A project
run looks that agreement up in the published results before it spends
anything.

Five things the build depends on are not there yet: a rule in the register
that lets these contracts be built against, since all of them are Proposed
(P-013); a project description without a deploy target; the changes to the
`gate` workflow; a judge on platform's allowed list; and the owner's
labels. The first blocks every task that touches a contract, which is
nearly all of them. The order of the tasks below is chosen so that
everything that needs none of the other four is built first.

## Components

```mermaid
flowchart TB
    subgraph project["project folder (for example ask-boris/)"]
        evalset["eval set (YAML)"]
        entry["entry points<br/>and prepare"]
        pspec["SPEC.md<br/>requirements, thresholds in force"]
    end

    subgraph harness["evals/harness: portfolio_evals"]
        cli["cli<br/>run, measure, publish"]
        loader["evalset<br/>load and check (C-005)"]
        specreader["specreader<br/>R-IDs, status, thresholds table"]
        runner["runner<br/>prepare, cases, deadline"]
        fixed["checks.fixed"]
        judged["checks.judged<br/>one call per check"]
        judges["judges<br/>families, choice, agreement lookup"]
        meter["allowance<br/>units and requests used"]
        verdict["verdict<br/>requirements, exit status"]
        result["result<br/>C-010 writer and validator"]
        publish["publish<br/>place file, rebuild list"]
        measure["measure<br/>label sets, agreement"]
        tele["telemetry<br/>one unit of work per case"]
    end

    subgraph own["evals/ data"]
        labels["labels/<br/>owner's labelled cases"]
        instr["judge/instructions/"]
        conf["config/<br/>judges, families"]
    end

    lib["platform library<br/>portfolio_platform (C-009, C-002)"]
    place[("results place<br/>branch eval-results")]

    cli --> loader --> specreader
    specreader --> pspec
    loader --> evalset
    cli --> runner --> entry
    entry --> lib
    runner --> fixed
    runner --> judged --> judges
    judged --> lib
    judges --> conf
    judges --> place
    runner --> meter
    runner --> tele --> lib
    runner --> verdict --> result
    cli --> measure --> labels
    measure --> instr
    measure --> judged
    measure --> result
    cli --> publish --> place
```

| Component | What it does | Requirements |
| --- | --- | --- |
| `cli` | The one command and its sub-commands `run`, `measure` and `publish`. Every option is declared in one place, so tests can walk them | R-001, R-008, R-024, R-025 |
| `evalset` | Reads the eval set, checks every rule of C-005 before any model call, computes its digest | R-002, R-003, R-004, R-043, R-045 |
| `specreader` | Reads the project's `SPEC.md`: the status line, the `R-NNN` headings, and the one table under "Thresholds in force" | R-004, R-048, R-028 |
| `runner` | Preparation, then each case once, in order; passes only the input; holds the deadline | R-005 to R-008, R-012, R-022, R-023, R-045 |
| `checks.fixed` | The eleven fixed checks of C005-7, pure functions of case and output | R-010 |
| `checks.judged` | Builds the judge's request from instructions, case and output; one call per judged check; reads pass or fail | R-011, R-040, R-044 |
| `judges` | The family of every model; the candidate judges; which of them are verified, read from published measurements; the choice for a case among the verified ones | R-013, R-014, R-032, R-047 |
| `allowance` | Adds up units and fallback requests from the feature's reported calls and the judge's answers; the two limits; what is left of the day | R-020, R-021, R-046 |
| `verdict` | Case, requirement and run verdicts; the exit status | R-018, R-019, R-024 |
| `result` | Writes a C-010 result for every end of a run and validates it against the schema before it leaves | R-027 to R-031, R-036, R-042 |
| `publish` | Checks a result file against what the workflow says it must be, adds it to the results place, rebuilds the project's list from the files there | R-027, R-033, R-034, R-035, R-037 |
| `measure` | Loads a label set, refuses a bad one, scores one judge on one check, reports agreement | R-015, R-016, R-017, R-041, R-046 |
| `telemetry` | One unit of work per case through platform's helper; never changes a verdict | R-038 |
| `docs/guide.md` and `examples/` | How to add an eval set, with a complete example that a test dry-runs | R-009, R-039 |

Layout of the folder once built:

```
evals/
├── platform.yaml             tests and the judge measurement (needs platform, T-02)
├── bin/install.sh            builds the environment; holds no key
├── bin/run-evals.sh          what a project's `evals` command calls
├── harness/
│   ├── pyproject.toml
│   ├── requirements.lock     pinned, with hashes
│   ├── portfolio_evals/      the package
│   └── tests/
├── config/
│   ├── judges.yaml           candidate judges, in order of preference
│   └── families.yaml         model to family, for every model platform names
├── judge/instructions/       one file per judged check, each with a version
├── labels/<check>/           the owner's labelled cases, one set per check
├── examples/evalset/         the guide's complete example
├── contracts/                C-005, C-010
└── docs/
```

## Main flows

### A project's eval run in CI

```mermaid
sequenceDiagram
    participant Gate as gate workflow (platform)
    participant H as harness
    participant P as project entry points
    participant L as platform library
    participant R as results place

    Gate->>H: project's evals command, on main
    H->>H: load eval set, check C-005
    H->>H: read project SPEC.md: R-IDs, approved, thresholds equal
    H->>R: read newest judge measurements
    Note over H: stop here, nothing spent, if the set is faulty,<br/>a judged check has no verified judge,<br/>or too little of the day's share is left
    H->>P: prepare()
    P->>L: embeddings
    P-->>H: calls made
    loop each case, once
        H->>P: entry point(input only)
        P->>L: generate, embed
        P-->>H: output with its calls
        H->>H: fixed checks
        opt all fixed checks passed and the case has judged checks
            H->>H: choose a verified judge of another family
            H->>L: one generate per judged check, model named
            L-->>H: pass or fail, reason, usage
        end
        H->>H: add usage, check limits and deadline
    end
    H->>H: verdict, result file, validate against C-010
    H-->>Gate: exit status (0 passed)
    Gate->>R: publish job adds the file, rebuilds the list
```

Order inside a run, and why:

1. **Checks that spend nothing.** The eval set against C-005 (R-003, R-004,
   R-043), then against the project's spec (R-048), then the environment
   (R-026), then verified judges (R-014), then what is left of the day's
   share (R-021). A failure in any of these ends the run as did not finish
   with no model call.
2. **Preparation** (R-045), with its own count against its stated maximum.
3. **Cases**, in the order of the file, each once (R-008). After every case
   and before every judge call the totals are compared with the limits
   (R-020) and the clock with the deadline (R-023).
4. **The end.** Totals are compared once more, so a last case that crosses
   the limit ends the run as did not finish (R-020). Then requirements, the
   verdict, the result file and the exit status.

A separate watchdog thread writes a did-not-finish result with the reason
`time_limit` and ends the process at 25 minutes if the main thread is stuck
inside a call at that moment (R-023).

### Measuring a judge

```mermaid
sequenceDiagram
    participant Gate as gate workflow (platform)
    participant H as harness (measure)
    participant L as platform library
    participant R as results place

    Gate->>H: evals' own evals command, on main
    H->>R: read newest measurements
    H->>H: which (check, judge) pairs have none, or one made with other<br/>instructions, another model or another label set?
    alt nothing to measure
        H-->>Gate: exit 0, no model call, no result
    else at least one
        H->>H: take the first pair; load its label set, refuse a bad one
        loop each labelled case
            H->>L: generate, model named
            L-->>H: pass or fail, reason, usage
            H->>H: compare with the owner's label; stop at 2,000 units
        end
        H->>H: agreement, result of kind judge_agreement
        H-->>Gate: exit 0 when agreement is at least 90 percent
        Gate->>R: publish job adds the file under project evals
    end
```

One pair is measured in a run (R-046). When several pairs are stale the
rest wait for the next run of the `evals` project's job, which the owner
starts by hand. This is also the answer to OQ-043, proposed here: a label
set lives in `evals/`, so changing it starts this job, and the job measures
exactly the pairs whose published measurement no longer matches the label
set, the instructions or the judge model. A change to the harness's code
alone makes nothing stale and measures nothing.

A measurement helps a project's run only once it is published: a project's
job reads agreements from its checkout of the results branch. So on one
commit the order must be: the `evals` project's job, its publish job, and
only then the other projects' checkouts (needs platform, P-010 (5)).

There are two judged checks today, so bringing a judge into use takes two
measurements, in two runs. By the estimates of OQ-037 each is about 1,480
units with the first judge, 2,960 together, and up to 4,000 at the limit,
which is the whole development share of a day. So the two are made on two
days, and no project run with judged checks is expected to finish before
the second is published. The same holds after any change of judge model or
judging instructions. A change to one label set makes one pair stale.

### Publishing a result

```mermaid
sequenceDiagram
    participant E as evals job (reads development keys)
    participant A as workflow artifact
    participant Pub as publish job (may write to one branch)
    participant B as branch eval-results
    participant S as site build

    E->>A: result.json
    Pub->>A: fetch result.json
    Pub->>B: check out
    Pub->>Pub: harness publish: validate against C-010,<br/>check project, kind and commit against the workflow's,<br/>refuse to overwrite, add <project>/runs/<id>.json,<br/>rebuild <project>/index.json from all files
    Pub->>B: commit and push, retried on a race
    S->>B: read index.json and results when it builds
```

The list of results is rebuilt from the result files every time, never
edited, so two runs publishing at once cannot lose an entry: the second
push is retried on top of the first and rebuilds the list again.

**The result file is not trusted.** It is written by the process that also
runs the project's code, and being valid against the schema proves nothing
about where it came from. So `publish` is told the project, the kind and
the commit by the workflow, never by the file, and refuses a file that says
anything else. A result of kind `judge_agreement` is accepted only from the
`evals` project's own job. Without this, any project's job could publish a
measurement that verifies a judge, or a passed result for another project
(needs an amendment, S-14; needs platform, P-010 (3)). What remains is
that a project can misstate its own result, as it can write its own eval
set; that code is on `main` and reviewed like any other.

**A run always says what it left.** The command leaves either a result
file or a small marker saying why there is none ("nothing to measure" is
the one case today). After every case it also rewrites a small usage file.
The publish job publishes a result; does nothing for a marker; and only
when a job that ran the harness failed and left neither does it write a
did-not-finish result with the reason `harness_error` from what the
workflow knows (project, commit, time), with the usage from the usage file
when there is one, so that every run on `main` still leaves a result
(R-027). When there is no usage file either, what the run spent is not
known, and C-010 has no way to say that today (needs an amendment, S-12).
A project with no eval set runs no harness, and nothing is published for
it.

### A dry run

`run --dry` starts platform's fakes (`ModelAccessFakes` and the fake
telemetry receiver), points the library at them, and runs the same code
path as a real run. Judge calls get scripted answers from the fake gateway.
It needs no key, writes no result file, and ends by saying that it measured
no quality (R-009).

```mermaid
sequenceDiagram
    participant U as session or pull request
    participant H as harness (run --dry)
    participant F as platform's fakes
    participant P as project entry points

    U->>H: evals command with --dry, no key
    H->>F: start fake gateway, count store, telemetry receiver
    H->>H: same checks as a real run, spending nothing
    loop each case, once
        H->>P: entry point(input only)
        P->>F: generate, embed through the library
        P-->>H: output with its calls
        H->>F: judge calls, scripted answers
    end
    H-->>U: well formed or not; "no quality was measured"; no result file
```
 It is what a project session and a pull request can
run, and what most of the harness's own tests are built on.

## Choices this design makes

Each has an ADR where a real alternative existed.

- **A command-line package, not a service and not a test plug-in**
  (ADR-0001).
- **Results on their own branch, written by a second job** (ADR-0002).
  Proposed answer to SQ-019; needs platform.
- **The feature reports its calls, and the harness cross-checks the count**
  (ADR-0003). C005-6 stays as written. The harness also counts the model
  spans the library emits during a case. Whether a consumer can watch those
  spans in process is not confirmed (OQ-045). What a difference between the
  two counts does has no requirement behind it yet: until the owner
  approves one, the harness only writes the difference to the job's log
  (needs an amendment, S-13, to end the run instead).
- **The first candidate judge is the model of the hard label** (ADR-0004),
  proposed here as the answer to OQ-016: it is already in platform's
  configuration with a rate, its maker differs from the makers of the
  simple and medium models, and both `ask-boris`'s plan and the arithmetic
  of OQ-037 were made with its cost. That its maker also differs from the
  fallback model's is expected from the fallback's name but not verified
  (OQ-040). `config/judges.yaml` lists candidates. Any candidate can be
  measured; only a candidate that is verified (R-032) is ever chosen for a
  case.
- **Spelling left to the design by C-005.**
  - The command: `python -m portfolio_evals run <eval set file>`, with
    `--dry`. Also `measure` and `publish`. A project writes in its
    `platform.yaml`: `evals: sh ../evals/bin/run-evals.sh <eval set file>`.
  - Installing is kept apart from running, as platform's workflow does
    everywhere: nothing is installed in a step that holds a key.
    `bin/install.sh <project>` builds a virtual environment with platform's
    library, the harness and the project's own package, from requirements
    pinned with hashes and as built packages only. `bin/run-evals.sh` uses
    the environment it is told about and installs nothing. In CI the gate
    runs the first in a step with no key and the second in the step that
    has them (needs platform, P-010 (1)). Without an environment given, as
    in a dry run on someone's machine where there is no key, the script
    builds one itself.
  - An entry point: `"package.module:function"`. It is called as
    `function(input)` with the case's `input` mapping and returns the
    output mapping of C005-6. `prepare` is called with no argument and
    returns `{"calls": [...]}`.
  - Exit statuses: 0 passed; 1 failed; 2 did not finish; 3 eval set or
    label set refused; 4 the harness itself failed.
- **What "run on main in CI" means** (R-037): the variables GitHub sets for
  a workflow run say so (`GITHUB_ACTIONS`, `GITHUB_REF` is
  `refs/heads/main`), and `--dry` is not given. Anything else writes no
  result file. This only decides whether a file is written; whether it is
  published is decided by the publish job, which exists only on `main`.
- **Families** (R-047): `config/families.yaml` maps each model id to its
  maker. A test reads platform's `config/models.yaml` and fails when a
  model named there for a label, for images, as the fallback or on the
  allowed list is missing from the map. Embedding calls do not answer a
  question and take no part in the choice of judge.
- **A judge's request.** The instructions for a check are a file with a
  version number. The request holds the instructions, the question, the
  answer text and the passages or reference points, nothing else (R-044),
  and asks for a structured answer with two fields, the verdict and one
  sentence. An answer that is not exactly that ends the run with
  `judge_answer_unreadable` (R-011). The judge is called by name
  (C009-7), so it has no fallback.
- **Usage that is not reported** is counted as the largest usage any call of
  the run has reported, whatever its kind, worked out again at the end of
  the run so that an early unreported call is counted by the run's largest,
  and the result says the total is estimated (R-020). R-020 does not say
  what happens when no call of the whole run reported its usage; this
  design proposes that such a run did not finish (needs an amendment,
  S-13).
- **The deadline** (R-023) counts from when the command started. In CI the
  install step has already used some of the job's 30 minutes, so the gate
  passes the time the job started, and the harness ends at 25 minutes from
  the command's start or 28 from the job's, whichever comes first.
- **What is left of the day** (R-021) is asked through one small adapter.
  Platform's library has no such call today, so the adapter answers
  "unknown", the check is skipped, and the result lists it under what was
  not measured. Needs platform (its OQ-061 (b)).
- **Telemetry** (R-038, OQ-032), proposed here: a run reports under the
  project `evals`, service `harness`, with the evaluated project as an
  attribute of each case's span. The feature's own model spans are made in
  the same process and so carry the same project name; that is a limit of
  running in process and is said in the guide.

## How each requirement is met

| Requirement | Met by |
| --- | --- |
| R-001 | `cli run` with the eval set file; one process, one eval set |
| R-002 | `evalset` reads only the file given and paths under the project folder; the harness folder holds label sets and the example only |
| R-003 | `evalset` checks everything before `runner` starts; a schema for the file plus rule checks (unique ids, known checks, thresholds for every requirement named, `of` equal to the count) |
| R-004 | `specreader` lists the `### R-NNN` headings of the project's `SPEC.md`; `evalset` refuses a case naming none or an unknown one |
| R-005 | `runner` imports the entry point named for the case and calls it in process |
| R-006 | `runner` passes a copy of `input` only; expected values never leave `checks` |
| R-007 | `runner` catches any error that is not platform's `ModelAccessError`, records its kind, fails the case, goes on |
| R-008 | One loop over the cases; no option repeats; a test walks every declared option |
| R-009 | `run --dry` on platform's fakes; no result file |
| R-010 | `checks.fixed`, eleven pure functions; unknown or project-supplied names refused by `evalset` |
| R-011 | `checks.judged`: one named-model call per judged check, structured answer, unreadable answer ends the run |
| R-012 | `runner` skips judging when a fixed check failed; the result marks the judged checks "not judged" |
| R-013 | `judges.choose(answered_by)`: the first candidate in `judges.yaml` that is verified and whose family is not among the families that answered; none, or an unknown family, ends the run |
| R-014 | `judges.verified()` reads the newest `judge_agreement` results under `evals/` in the results place and compares judge model and instructions version; done in step 1 |
| R-015 | `measure` |
| R-016 | `measure` refuses a labelled case without `labelled_by: owner`, how the label was given and a date; label files are opened read-only |
| R-017 | `measure` counts cases, passes and fails before any call |
| R-018, R-019 | `verdict` |
| R-020 | `allowance`, checked after each case, before each judge call and at the end |
| R-021 | `allowance.remaining()` adapter, built in T-09 answering "unknown"; the check is skipped and reported until platform offers the figure (T-20) |
| R-022 | `runner` lets `LimitReached`, `NoCapacity` and `ModelFault` end the run with their own reason; C005-14 makes the project pass them through |
| R-023 | Deadline checks in `runner`, and the watchdog |
| R-024 | `verdict.exit_status()`; a top-level handler turns any unexpected error into status 4 after writing a `harness_error` result |
| R-025 | No such option exists; a test walks every declared option and every variable the harness reads |
| R-026 | `cli` refuses to start unless `PLATFORM_ENVIRONMENT` is `development`; the harness imports no HTTP client of its own |
| R-027 | `result` writes a file on every end of a run on `main`; `publish` writes one when a failed job left neither a result nor a marker |
| R-028 to R-031 | `result`, validated against the schema of C-010 before it is written |
| R-032 | `judges.verified()` |
| R-033, R-034 | `publish`: refuses a file whose name exists; rebuilds `index.json` from the files. That nothing else on the branch is altered or removed also needs a rule on the branch (needs platform, P-010 (3)) |
| R-035 | `run` exits non-zero when it cannot write its file; the publish job failing fails `gate` (needs platform) |
| R-036 | `result` and `publish` write `format_version`; both validate against the schema |
| R-037 | `result` writes a file only for a run on `main` in CI; `publish` runs only in the publish job |
| R-038 | `telemetry`: platform's helper, one unit of work and one flush per case; errors swallowed |
| R-039 | `docs/guide.md` and `examples/evalset/`; a test dry-runs the example |
| R-040 | The harness's only calls to the library are in `checks.judged` and `measure` |
| R-041 | `measure`, published under project `evals`; every judged result copies the agreement into `judges` |
| R-042 | The harness reads the values of the key variables (those of C009-2 and those the project's description lists) for one purpose only, to remove them from every string it writes to a result or a log line; it also registers them with platform's telemetry through `add_secret`, the helper's public call. A test plants markers |
| R-043 | `evalset` |
| R-044 | `checks.judged` builds the request from four named parts only |
| R-045 | `runner.prepare()`, counted by a second `allowance` meter against `max_units` |
| R-046 | `measure` takes exactly one check and one judge; its meter has the limit 2,000 |
| R-047 | `config/families.yaml` and the test against platform's configuration |
| R-048 | `specreader` and `evalset`: exact comparison in both directions; status line must say approved |

## Interfaces to other projects

| Contract | Side | In this design |
| --- | --- | --- |
| C-005 Eval run | provides | `evalset`, `runner`, `checks`, `verdict`. The spellings C-005 left to the design are fixed above; they are written into C-005 when this design is approved (OQ-046) |
| C-010 Eval result | provides | `result`, `publish`. The results root of C010-1 is proposed as the root of the branch `eval-results` (ADR-0002) |
| C-001 Project description | consumes | A project's `evals` line calls `bin/run-evals.sh`. The harness's own `platform.yaml` needs a description without a deploy target (needs platform, P-006 (a)) |
| C-002 Telemetry in | consumes | `telemetry`, through `portfolio_platform.telemetry` |
| C-009 Model access | consumes | `checks.judged` and `measure` call `generate` with a named model; everything is tested on `portfolio_platform_fakes`. The contract's own text still says the library and the fake gateway do not exist; the code does (platform OQ-062 (k)) |

All five are Proposed in the register, and nothing is built against a
Proposed contract (root rule 2). As the register is written today that
cannot be untied from inside this project: it says C-005 stays Proposed
until the harness exists and an eval set has run against it, which needs
the harness built against C-005 first; and C-010 until SQ-019 is settled
and the site's spec refers to it, and that spec is not started. C-001,
C-002 and C-009 are built on platform's side and referred to by this
project's approved spec, but are Proposed too. So no task that touches a
contract can start. The rule that decides when a contract becomes Active
belongs to the coordinating session; what this design needs from it is
asked in P-013: a provider may build its own side of a contract once its
approved spec and design refer to the contract's file, and a contract is
Active for a consumer once the file exists and the approved specs of both
sides refer to it. Each task below names the contract it needs.

## Data

- **Eval sets** belong to the projects. The harness holds one example,
  written for the guide, synthetic.
- **Label sets**, `labels/<check>/labels.yaml`: for each case an id, whether
  its material is synthetic or published, what the judge is shown, and the
  label with `labelled_by: owner`, how it was given and the date. Synthetic
  or already published by the owner (D-049). How the owner labels (owner,
  OQ-044): a session drafts candidate cases with an empty label and shows
  them to the owner in chat, a few at a time; the owner answers pass or
  fail for each; the session writes exactly that answer into the file,
  marked as given by the owner in chat on that date. A session never
  decides a label, and never changes one without the owner saying so. The
  owner sees every recorded label again in the pull request before it is
  merged.
- **Judging instructions**, one text file per check, with a version.
- **Results**, on the branch `eval-results`, public, never changed
  (C010-4). They hold case text, which is synthetic or published.
- **No key** is ever in a file or a result. The harness uses no key; the
  library does. The harness reads key values only to strike them from what
  it writes (R-042).

## Test strategy

Tests are written before the code they test, each named for its
requirement, for example `test_r020_last_case_over_the_limit_does_not_finish`.

- **Unit.** `checks.fixed`, `verdict`, `allowance`, `evalset`, `specreader`,
  `judges.choose`, `measure`'s arithmetic, `publish`'s rebuilding. No
  network, no fakes.
- **Integration, on platform's fakes.** Whole runs through `run --dry` and
  through the real code path pointed at `ModelAccessFakes`: scripted
  answers, quota refusals, faults and slow answers from the fake gateway
  for R-011, R-013, R-020, R-022, R-023, R-026, R-040 and R-044; the fake
  telemetry receiver for R-038. A small fake project with entry points
  lives in the tests.
- **Contract.** Every example under `contracts/examples/` validates against
  the C-010 schema, and the bad examples are refused; the guide's eval set
  passes C-005. `ask-boris` runs the same checks on its own eval set.
- **Eval.** The judge measurement itself (R-015, R-041), on real models,
  once the labels and a judge exist.
- **Not testable before platform acts:** R-021 for real; R-033 to R-035 end
  to end; the job order of R-014. Their logic is tested on a local folder
  that stands for the results place.

## Deployment and operations

Nothing is deployed. What runs, runs in the `gate` workflow, which is
platform's (D-055). What this design needs from it, all asked in P-010:

1. **The `evals` job gives the command what it needs:** Python 3.11 or
   newer; a step with no key that runs `bin/install.sh` for the project,
   then the step that runs the command, which alone holds keys; the time
   the job started; the five variables of C009-2 and the telemetry
   variables from the
   `development` environment on the step that runs the command (today the
   step sets none); the development values of the keys the project's own
   description lists, since a feature may need more than the model library
   does (`ask-boris` needs its development database, C-011); a read-only
   checkout of the branch `eval-results` in a folder whose path the harness
   is told. The harness reads none of these keys itself.
2. **The result leaves the job** as a workflow artifact.
3. **A publish job** runs after it, only for a project that has an eval
   set: no model key; its installs in a step without the write token; the
   token only on the step that pushes. It runs the harness's `publish`
   command from `main` and nothing from the project under evaluation, and
   tells it the project, the kind and the commit, which `publish` holds
   the file to. It needs permission to write repository contents, which a
   job cannot be given for one branch only, so the branch itself needs a
   rule: no forced push and no deletion on `eval-results`, with `main`
   protected as it is today. This contradicts the workflow's own rule 2
   ("the workflow token is read-only, and no job asks for more") and the
   check behind it, so platform would have to change that rule on purpose.
   Not verified here: what GitHub's branch rules can and cannot hold a
   workflow's token to; platform reads the documentation before designing
   it. A push made with the workflow's own token starts no new workflow
   run, so the gate is not started again.
4. **`gate` and `deploy` need the publish job,** so a result that was not
   published blocks the deploy (R-035).
5. **`evals` is a project the gate can run** without a deploy target
   (P-006 (a)). On one commit its eval job and its publish job finish
   before any other project's eval job checks out the results branch
   (P-004 (c)); the order is measure, publish, then the others.
6. **Every project's eval set runs again** when `evals/` or the model map
   changes (P-004 (a), D-061).

Operating it:

- **A failed or unfinished run** is read in the job's log, which names the
  requirement or the reason, and on the site. It is started again by hand
  from the workflow run's page (OQ-014).
- **A new judge or new instructions:** merge the change; the `evals`
  project's job measures the first stale pair and it is published. Start
  the job again for the second judged check on the next day, not the same
  one: two measurements can use the whole day's development share, and a
  project run on what is left can end on "limit reached", since R-021
  cannot yet stop it beforehand. Until both checks are measured, project
  runs with judged checks do not finish; runs with fixed checks only are
  not affected by the missing measurement, but they are by the spent
  share.
- **New labels for one check:** one pair is stale; one run measures it. The
  earlier measurement counts until the new one is published (R-014).
- **Bringing the first judge into use** is the same two-day sequence.
- **A new model in platform's map:** the family test fails until
  `families.yaml` names its maker.
- **Cost:** 0. The harness adds no provider. Python packages are installed
  from the public index, pinned with hashes.

## Risks

| Risk | Effect | What limits it |
| --- | --- | --- |
| A run spends more than its limit by one case and its judge calls (recorded at spec review) | Up to roughly 200 units over on a day | The verdict cannot pass (R-020); a hard limit would be platform's (P-006 (c)) |
| A judge measurement uses up to half the day's development share (recorded at spec review), and there are two judged checks | Both measured on one day use about 2,960 units by estimate and up to 4,000, the whole share; a project run on the rest can end on "limit reached", because R-021 cannot stop it beforehand until platform offers the remaining share | One pair to a run; the second on the next day, written into "Operating it"; measured only when judge, instructions or labels change |
| A result file is written by the process that runs the project's code | Without a check, a project's job could publish a judge measurement or another project's result | `publish` takes project, kind and commit from the workflow and refuses a file that differs; measurements only from the `evals` job (S-14, P-010 (3)). A project can still misstate its own result; that code is reviewed on `main` |
| An agreement measured on an old label set keeps counting (recorded at spec review) | A judge could gate on a stale measurement | The `evals` job measures stale pairs whenever `evals/` changes; every judged result shows the label set digest it was measured with |
| The publish job needs write access to the repository's contents, which cannot be given for one branch | It could push to any branch that is not protected, and the workflow's rule 2 forbids a writing token today | A separate job with no model key, running only the harness's `publish` from `main`, the token on the push step only; `main` stays protected; a rule on `eval-results` against forced pushes and deletion. Platform's to design and the owner's to allow. If refused: SQ-019 is open again and R-033 to R-035 cannot be built; the other way known is a second public repository for results written with a key limited to it, which would change D-060 and is the owner's decision |
| All five contracts are Proposed and the register's rule for C-005 is circular | No task that touches a contract can start | P-013 asks the coordinating session for a rule that lets a provider build its own side |
| The feature reports its own model calls | A project that under-reports stays under the limit on paper | The span cross-check (ADR-0003), if it proves possible (OQ-045); else P-006 (b) |
| The only judge is the hard label's model | A case the hard model answered cannot be judged; the run does not finish | `ask-boris` plans no hard call. A second judge of another maker is added when a project needs one |
| A failed measurement fails the `evals` project's job | Every project's deploy on that commit is blocked, also those with fixed checks only | Rare; the next run after labels or instructions are corrected clears it. Named for the owner in the report |
| Platform's library is installed from another project's folder for the first time | The eval job may fail on packaging | Task T-03 tries it first, before anything is built on it (platform OQ-062 (k)) |
| The thresholds table and requirement headings are read from Markdown | A spec that drifts from the conventions is refused | Refusal is the safe side; the error names the heading it looked for |
| Free models change without notice | Scores move with no commit | Each result names the models; no scheduled run exists to notice sooner (owner, OQ-019) |
| History grows without limit | The site's build slows down | A result is a few hundred kilobytes at most for `ask-boris`'s 55 cases (estimate); the list is one small file. Measured after the first runs (OQ-034) |

## Task breakdown

Tests first in every task. A task marked with a contract or a question
does not start until that is settled.

| Task | What | Requirements | Needs first |
| --- | --- | --- | --- |
| T-01 | Package skeleton, requirements pinned with hashes, `bin/install.sh` and `bin/run-evals.sh`, `cli` with declared options, exit statuses, the test command | R-001, R-024, R-025 | Design approved |
| T-02 | `platform.yaml` for `evals`: its test command, and its `evals` command, which starts the measurement of R-015 | R-015, R-041 | Platform: a description without a target (P-006 (a)) |
| T-03 | Install platform's library and fakes from `evals/`; a first test that calls the fake gateway through the library | R-009, R-026 | C-009 usable by a consumer (P-013); platform OQ-062 (k) |
| T-04 | `evalset`: the file's schema and every rule of C-005; digest | R-002, R-003, R-043 | C-005 buildable by its provider (P-013) |
| T-05 | `specreader`, and the comparisons with the project's spec | R-004, R-048 | T-04 |
| T-06 | `checks.fixed`, all eleven | R-010 | T-04 |
| T-07 | `runner`: entry points, one call per case, errors, input only | R-005, R-006, R-007, R-008 | T-03, T-04 |
| T-08 | `verdict` | R-018, R-019, R-024 | T-06 |
| T-09 | `allowance`, the limits, unreported usage, the usage file; preparation; the `remaining()` adapter answering "unknown" | R-020, R-021, R-045 | T-07 |
| T-10 | Refusals and faults end the run; deadline and watchdog | R-022, R-023 | T-07 |
| T-11 | `result`: every end of a run, validated against C-010; the marker when there is none; nothing secret in it | R-027 to R-031, R-036, R-037, R-042 | T-08, T-14; C-010 buildable by its provider (P-013) |
| T-12 | `run --dry`; the example eval set and `docs/guide.md` | R-009, R-039 | T-11 |
| T-13 | `telemetry` | R-038 | T-07; C-002 usable by a consumer (P-013); OQ-032 |
| T-14 | `config/families.yaml` and its test against platform's configuration | R-047 | T-03; OQ-040 |
| T-15 | `checks.judged`: instructions, the request, the structured answer | R-011, R-012, R-040, R-044 | T-07 |
| T-16 | `judges`: verified judges from the results place, choice by family | R-013, R-014, R-032 | T-14, T-15 |
| T-17 | `measure` and label set rules | R-015, R-016, R-017, R-046 | T-15 |
| T-18 | `publish`: place a file, rebuild the list, never overwrite; write the missing result of a failed job; do nothing outside a publish job | R-027, R-033, R-034, R-035, R-037 | T-11. Holding the file to the workflow's project, kind and commit waits for S-14 |
| T-19 | Count the library's model spans during a case and log a difference from the reported calls | R-020 | OQ-045. Ending the run on a difference waits for S-13 |
| T-20 | `allowance.remaining()` for real | R-021 | Platform OQ-061 (b) |
| T-21 | Draft label candidates for the two judged checks; the owner labels them in chat and the labels are recorded as given | R-016, R-017 | The owner |
| T-22 | First real measurement of the judge | R-015, R-041 | T-17, T-21; a judge on the allowed list (P-011); the gate changes (P-010) |
| T-23 | First real run of `ask-boris`'s eval set and first published result | R-027, R-033 | P-010; `ask-boris`'s eval set and entry points |

The first slice of the brief, run and gate with fixed checks, is T-01 to
T-12, T-14 and T-18; T-14 is in it because a result names the family of
each model that answered (C010-11). `ask-boris`'s stage A needs exactly
that, plus P-010 and P-013.

## Amendments this design asks for

Each changes approved text, so none is made here. The wording is put to
the owner; what depends on it is marked "needs an amendment" above and is
not built before the owner's yes.

- **S-12, C-010 and R-030: usage that is not known.** When a job failed
  and left neither a result nor a usage file, the published did-not-finish
  result cannot say what was used. Proposed: `usage` may carry
  `unknown: true`, in which case its numbers are the least the run used;
  R-030 reads "its reason and what it had used, as far as that is known".
- **S-13, R-020, C005-13 and C-010: calls that do not add up.** Proposed:
  two new criteria for R-020. A run in which the number of model calls the
  feature reported for a case differs from the number the library made
  ends did not finish, with a new reason `calls_misreported`. A run in
  which no call at all reported its usage ends did not finish, since its
  total cannot even be estimated.
- **S-14, a new requirement: a result is published only as what the
  workflow says it is.** Proposed R-049: the system shall publish a result
  only when its project, kind and commit are those the workflow gives for
  the job that produced it, and a judge measurement only from the `evals`
  project's own job. Acceptance: a file naming another project, another
  commit or the wrong kind is refused and the publish fails; a
  `judge_agreement` file from another project's job is refused.

## Open questions

See OPEN_QUESTIONS.md. Answers this design gives, which take effect when it
is approved because they are inside this project: OQ-016 (the first
candidate judge), OQ-030 and OQ-043 (how a measurement starts), OQ-032
(naming in telemetry, to be confirmed with platform).

Offered, not settled by approving this design: the results branch and the
publish job (OQ-025, SQ-019). Approval covers the harness's side, the
`publish` command and the layout it writes. The branch, the job and its
permission are platform's to design and the owner's to allow.

Open, and blocking a task:

- P-013: a rule in the register that lets these contracts be built
  against. The coordinating session's.
- P-010, P-006 (a), P-011: the gate changes, a description without a
  target, and a judge on the allowed list, all platform's.
- S-12, S-13, S-14: three amendments the owner has to approve.
- OQ-045: whether the harness can count the library's model spans.
- OQ-040: the maker of the fallback model, read from its provider's page.
- OQ-046: writing the command, entry point and exit status spellings into
  C-005.
- OQ-047: what starts the site's build after a new result. The site's and
  the owner's, since it needs a key only the owner can create.

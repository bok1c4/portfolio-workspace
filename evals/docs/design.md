# Design: evals

- Status: Approved 2026-12-05
- Spec: approved 2026-12-04, amended 2026-12-04, 2026-12-05, 2026-12-06 and 2026-12-09
- Last updated: 2026-12-09 (S-25)

How the harness of SPEC.md is built. Approved by the owner in chat on
2026-12-05. Nothing here is built yet; no code and no test exists. A point
marked "proposed here" is a choice this design made; it was approved with
the design. A point marked "needs platform"
cannot be built by `evals` alone: it is asked of `platform` in
OPEN_QUESTIONS.md and named again under "Deployment and operations". Five
amendments to the spec and contracts, S-12 to S-16, were drafted with this
design and approved by the owner on 2026-12-05; they are listed under
"Amendments made with this design".

## Summary

The harness is one Python package, `portfolio_evals`, kept in `evals/harness/`
and run as a command inside the `evals` job of platform's `gate` workflow
(ADR-0001). It deploys nothing (D-063).

A project's `evals` command starts it with the project's eval set. The
harness checks the eval set against C-005 and against the project's approved
spec, runs the project's preparation, gives each case's input to the
project's entry point, scores the output with fixed checks and, where a case
asks for it, one judge call for each judged check, keeps count of what the
run used, and ends with the verdict as its exit status. At every end it
lives to see, it writes one result file in the format of C-010.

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

Four things the build depends on are not there yet: a project description
without a deploy target; the changes to the `gate` workflow; a judge on
platform's allowed list; and the owner's labels. The order of the tasks
below is chosen so that everything that needs none of them is built first.
A fifth, a rule that lets the contracts be built against, was settled on
2026-12-05 (D-069).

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
| `cli` | The one command and its sub-commands `run`, `measure` and `publish`. Every option is declared in one place, so tests can walk them. Refuses to start outside development | R-001, R-008, R-024, R-025, R-026 |
| `evalset` | Reads the eval set, checks every rule of C-005 before any model call, computes its digest | R-002, R-003, R-004, R-043, R-045 |
| `specreader` | Reads the project's `SPEC.md`: the status line, the `R-NNN` headings, and the one table under "Thresholds in force" | R-004, R-048, R-028 |
| `runner` | Preparation, then each case once, in order; passes only the input; holds the deadline | R-005 to R-008, R-012, R-022, R-023, R-045 |
| `checks.fixed` | The eleven fixed checks of C005-7, pure functions of case and output | R-010 |
| `checks.judged` | Builds the judge's request from instructions, case and output; one call per judged check; reads pass or fail | R-011, R-040, R-044 |
| `judges` | The family of every model; the candidate judges; which of them are verified, read from published measurements; the choice for a case among the verified ones. Since S-25 a pair is verified by its two newest finished measurements, on different UTC dates, with the same model, instructions and label set digest, each at 90 percent or better with at most one owner-labelled miss; the lower agreement is shown. On a changed label set the earlier pair holds until two exist on the new set | R-013, R-014, R-032, R-047 |
| `allowance` | Adds up units and fallback requests from the feature's reported calls and the judge's answers; the two limits; what is left of the day | R-020, R-021, R-046 |
| `verdict` | Case, requirement and run verdicts; the exit status | R-018, R-019, R-024 |
| `result` | Writes a C-010 result for every end of a run and validates it against the schema before it leaves | R-027 to R-031, R-036, R-042 |
| `publish` | Adds a result file to the results place, never overwriting or removing one, and rebuilds the project's list from the files there. First it holds the file to what the workflow says it must be, and it writes the result of a job that left none | R-027, R-030, R-033, R-034, R-035, R-037, R-049 |
| `measure` | Loads a label set, refuses a bad one, scores one judge on one check, reports agreement. Since S-25 it gives the constructed and owner-labelled agreement apart, names each case's origin, and on a pair's second measurement lists the cases scored differently from the first, read from the first's published result | R-015, R-016, R-017, R-041, R-046 |
| `labels` | Since S-25 also R-017's counts of owner-labelled cases and fails, and the owner's audit, checked against the draw | R-016, R-017 |
| `labels.construction` | New with S-25, pure: the five checks of `by-construction/1`, the seeded choice of what to change, and the draw of the 5 audited cases. It reads `labels/methods.md` and refuses a method or version with no approval line under it | R-016, R-017 |
| `bin/construct-labels` | New with S-25: a tool a session runs to write a draft label set from source cases and a seed. It writes constructed cases only, never an owner label or an audit verdict. Its output goes through the same checks as any set, so the tool itself is not trusted | R-016 |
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
├── labels/<check>/           labelled cases, one set per check
├── labels/methods.md         approved construction methods (S-25)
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
        H-->>Gate: exit 0, no model call, no result (R-015)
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
rest wait for the next merge that changes `evals/`. This is also the
answer to OQ-043, proposed here: a label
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

Three consequences of measuring this way, stated so that nobody is
surprised by them:

- **A measurement that did not finish reports no agreement** (R-046), so
  its pair stays stale. Left alone, every later merge that touches
  `evals/` would measure it again, spend up to 2,000 units again, fail the
  `evals` project's job again and block every project on that commit. What
  stops the loop is in R-015 since amendment S-15: an unfinished
  measurement records what it attempted, and the same attempt is not made again by
  itself unless it stopped for a passing reason (the day's allowance, no
  capacity, a model fault). A label set too large for 2,000 units, or one
  that breaks its rules, is tried once and then waits for a change.
- **A label set has a largest useful size.** The estimate of about 74
  units a call assumes 2,000 tokens in and 150 out, and is not measured;
  at 74 units 27 cases reach the 2,000 units of R-046, at 100 units 20 do.
  So the first label sets have exactly 20 cases with short passages, and
  the first measurement shows whether there is room for more. The owner's
  "about 20 to 30" (OQ-018) holds at its lower end for this judge.
- **Doing nothing when nothing is stale** is R-015's since amendment S-15.
  The `evals` command of this project is wired last (T-26), when its judge
  is allowed and its labels exist.

#### Two measurements and constructed labels (S-25)

Since S-23 a judge is verified by two finished measurements (R-032), and a
label set may hold constructed cases (R-016). So what is stale changes
(T-26):

- A pair is stale when, for the current judge model, instructions and
  label set, it lacks two finished measurements on different UTC dates.
- The `evals` job measures a stale pair at most once per UTC date. So the
  second measurement is made by the first `evals` job on a later date.
- What R-015 already says stays: an unfinished attempt is not repeated by
  itself unless it stopped for a passing reason.

If no merge touches `evals/` after the first measurement on a changed set,
nothing starts the second, and the earlier pair stands without end. That
is OQ-075.

Two measurements double the cost: about 6,000 to 8,000 units for both
checks, spread over four days at one pair a run and once a date.

R-015's added record goes into the `judge_agreement` result: `labels`
(origin counts, method, seed), `agreement_constructed` and
`agreement_owner_labelled`, each case's `labelled_by` with its kind or the
owner's quote, and `unstable_cases`. These are additions to C-010, so its
version is kept, but `site` must agree before they are built (needs site).
OQ-074 (a), whether a project's own result says its judge was verified
partly on constructed cases, is decided with them.

### Publishing a result

```mermaid
sequenceDiagram
    participant E as evals job (reads development keys)
    participant A as workflow artifact
    participant Pub as publish job (may write repository contents)
    participant B as branch eval-results
    participant S as site build

    E->>A: result.json
    Pub->>A: fetch result.json
    Pub->>B: check out
    Pub->>Pub: harness publish, no token: validate against C-010,<br/>refuse to overwrite, add <project>/runs/<id>.json,<br/>rebuild <project>/index.json from all files, commit
    Note over Pub: hold the file to the workflow's project, kind,<br/>commit and job attempt's start time (R-049)
    Pub->>B: push step, token here only: git push, retried after a rebase
    S->>B: read index.json and results when it builds
```

The list of results is rebuilt from the result files every time, never
edited by hand.

**Where the write token is.** `publish` runs in a step that has no token
and ends by making one commit in the checkout. A separate step holds the
token and runs only git: push, and on a race fetch, rebase and push again.
No harness code runs with the token. Two projects publishing at once touch
different folders, so the rebase is clean. Two runs of the same project
publishing at once both rewrite that project's `index.json`; the rebase
then fails, the publish job fails, `gate` fails for that commit, and the
job is run again, which rebuilds the list. That is rare and loud, which is
the safe side.

**What keeps a published result unchanged** (R-034) is `publish` alone: it
refuses to write a file whose name exists and never removes one. A rule on
the branch against forced pushes and deletion protects the branch's
history; it does not stop an ordinary commit from changing an earlier
file. So R-034 holds as long as only the publish job writes to the branch,
which is what the rules of the workflow have to ensure.

**The result file is not trusted** (R-049). It is written by the process
that also runs the project's code, and being valid against the schema
proves nothing about where it came from. So `publish` is told the project,
the kind, the commit and the start time of the job attempt by the
workflow, never by the file, names the file from those, and refuses one
that says anything else; in its place it publishes a did-not-finish result
with the reason `result_refused`, and the publish fails. The `evals`
project's job may publish only a judge measurement, every other project's
job only an eval result. Even so a project can misstate its own result,
as it can write its own eval set; that code is on `main` and reviewed
like any other.

**What a failed job leaves** (R-027, R-030). The harness writes the run's
usage so far to a file when it starts and each time it learns what a call
used. When a job's command failed or was cut off and left no result, the
publish job writes a did-not-finish result with the reason `no_result`,
with the usage from that file marked as a lower bound. A measurement that ended with status zero and no result had nothing to
measure, and publishes nothing. A project's eval job that ended with
status zero and no result gets the same `no_result` result, and its
publish fails (R-027, as amended by S-20).

### A dry run

`run --dry` starts platform's fakes (`ModelAccessFakes` and the fake
telemetry receiver), points the library at them, and runs the same code
path as a real run. Judge calls get scripted answers from the fake gateway.
It needs no key, writes no result file, and ends by saying that it measured
no quality (R-009). From the start of the command until it ends, the
variable `EVALS_DRY_RUN` is `1`, so that a project can put a fixture in
place of its own data; a real run removes the variable when it starts
(S-22; C005-16). The command sets and removes it in two functions of its
own, beside the one that reads the workflow's values, and never acts on
its value.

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

It is what a project session and a pull request can run, and what most of
the harness's own tests are built on.

## Choices this design makes

Each has an ADR where a real alternative existed.

- **A command-line package, not a service and not a test plug-in**
  (ADR-0001).
- **Results on their own branch, written by a second job** (ADR-0002).
  Proposed answer to SQ-019; needs platform.
- **The feature reports its calls** (ADR-0003). C005-6 stays as written,
  and nothing checks the report. A cross-check against the model spans the
  library emits was considered and is not built: no requirement asks for
  it, whether a consumer can watch those spans is not known (OQ-045), and
  what it should count is not defined. It stays a recorded option.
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
    has them (needs platform, P-010 (1)). The script builds an environment
    itself only for `--dry` outside CI. In CI, or for a real run, a missing
    environment is an error and nothing is installed, so a forgotten
    install step cannot turn into an install beside the keys.
  - Hashes cover what comes from the public index. Platform's library, the
    harness and the project's package are folders of this repository, and
    a hash-checked install does not take folders. So `install.sh` installs
    the pinned, hashed packages first, the build tools among them, and then
    the three folders with no dependency lookup and no network. Not tried
    yet; T-01 and T-03 try it before anything rests on it.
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
- **Usage that is not reported** (R-020, as amended by S-17). A Workers AI
  call that did not report its units is counted as the largest number of
  units any call of the run has reported, text or embedding, worked out
  again each time the total is asked so that an early unreported call is
  counted by the run's largest. A fallback call that did not report is
  counted as one request. Either marks the total as estimated. When
  Workers AI calls were made and none reported its units, the largest
  reported is nothing, and the run does not finish, with the reason
  `usage_unknown`; a fallback call that reported its request does not
  change that. A preparation whose calls reported no units at all ends as
  "preparation failed" (R-045).
- **Usage of a case that failed** (R-020, as amended by S-19). A case
  whose feature raised reports no calls, and one whose output does not
  meet C005-6 may report some. The calls of a wrong output are counted
  when its list of calls is itself well formed. Either way the total is
  marked as estimated, because calls the case made may be missing from it.
  The harness cannot tell a case that raised before any call from one that
  raised after ten.
- **The deadline** (R-023) is 25 minutes from when the command started, as
  the spec says. The install step runs before it and uses some of the
  job's 30 minutes, so an install that takes more than about four minutes
  would let the job be cut off before the harness ends itself. The design
  asks platform for a longer job limit (P-010 (1)) instead of adding a
  second clock the spec does not have.
- **What is left of the day** (R-021) is asked through one small adapter.
  Platform's library has no such call today, so the adapter answers
  "unknown", the check is skipped, and the result lists it under what was
  not measured. Needs platform (its OQ-061 (b)).
- **Telemetry** (R-038, OQ-032), proposed here: a run reports under the
  project `evals`, service `harness`, with the evaluated project as an
  attribute of each case's span. The feature's own model spans are made in
  the same process and so carry the same project name; that is a limit of
  running in process and is said in the guide. Telemetry has an allowance
  of time (owner, OQ-068): once ending units of work has cost a run more
  than 15 seconds, the run reports nothing more, so a store that does not
  answer cannot cost a run of any size more than about 16 seconds of the
  25 minutes of R-023; the cases after that have no trace.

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
| R-014 | `judges.verified()` reads the newest `judge_agreement` results under `evals/` in the results place and compares judge model and instructions version; done in step 1. Whether a candidate is on platform's allowed list is not read at run time: the list is platform's configuration, not part of C-009, and how a consumer may learn it is asked of platform (P-011). Until that is answered a test compares `judges.yaml` with platform's configuration, as R-047's test does for families, and at run time a judge that is not allowed shows at the first judge call, which the library refuses before sending anything (C009-7) |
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
| R-026 | `cli` refuses to start unless `PLATFORM_ENVIRONMENT` is `development`; the harness imports no HTTP client of its own. That variable is a setting, not a key, and it is C-002's too, but C009-2's table lists it among the variables a consumer does not read; platform is asked to confirm that a consumer may read this one (P-011). The harness reads neither key |
| R-027 | `result` writes a file on every end of a run on `main` that the harness lives to see. For a job that failed or was cut off and left none, `publish` writes the `no_result` result from the workflow's values and the usage file |
| R-028 to R-031 | `result`, validated against the schema of C-010 before it is written |
| R-032 | `judges.verified()` |
| R-033, R-034 | `publish`: refuses a file whose name exists, removes none, rebuilds `index.json` from the files. R-034 rests on `publish` being the only writer of the branch; a branch rule against forced pushes and deletion protects history, not single files (needs platform, P-010 (3)) |
| R-035 | `run` exits non-zero when it cannot write its file; the publish job failing fails `gate` (needs platform) |
| R-036 | `result` and `publish` write `format_version`; both validate against the schema |
| R-037 | `result` writes a file only for a run on `main` in CI; `publish` runs only in the publish job |
| R-038 | `telemetry`: platform's helper, one unit of work and one flush per case; errors swallowed |
| R-039 | `docs/guide.md` and `examples/evalset/`; a test dry-runs the example |
| R-040 | The harness's only calls to the library are in `checks.judged` and `measure` |
| R-041 | `measure`, published under project `evals`; every judged result copies the agreement into `judges` |
| R-042 | As amended by S-16, R-042 covers what the harness writes itself. The harness reads no key (C009-2 forbids a consumer to). In what it writes itself it never copies the environment, a request header or the text of an error: an error is recorded by its kind only, and the sentence that explains why a run did not finish is its own fixed text. A judge's one-sentence reason is the model's text, copied as it came. Telemetry goes through platform's helper, which masks. But it also publishes the feature's answer and citations (R-029) and passes the feature's printed output to the job log, and it cannot strike a key from those without knowing the key. That text is the project's duty (C005-19). A run has no visitor, so no person's address exists in it (C009-30). A test plants markers in every key variable and runs a fake project |
| R-043 | `evalset` |
| R-044 | `checks.judged` builds the request from four named parts only |
| R-045 | `runner.prepare()`, counted by a second `allowance` meter against `max_units` |
| R-046 | `measure` takes exactly one check and one judge; its meter has the limit 2,000 |
| R-047 | `config/families.yaml` and the test against platform's configuration |
| R-048 | `specreader` and `evalset`: exact comparison in both directions; status line must say approved |
| R-049 | `publish` compares the file's project, kind, commit and start time with the workflow's, names the file from the workflow's values, and writes the `result_refused` result when they differ; `run` and `measure` write the workflow's values into the result |

## Interfaces to other projects

| Contract | Side | In this design |
| --- | --- | --- |
| C-005 Eval run | provides | `evalset`, `runner`, `checks`, `verdict`. The spellings C-005 left to the design are fixed above; they are written into C-005 when this design is approved (OQ-046) |
| C-010 Eval result | provides | `result`, `publish`. The results root of C010-1 is proposed as the root of the branch `eval-results` (ADR-0002) |
| C-001 Project description | consumes | A project's `evals` line calls `bin/run-evals.sh`. The harness's own `platform.yaml` needs a description without a deploy target (needs platform, P-006 (a)) |
| C-002 Telemetry in | consumes | `telemetry`, through `portfolio_platform.telemetry` |
| C-009 Model access | consumes | `checks.judged` and `measure` call `generate` with a named model; everything is tested on `portfolio_platform_fakes`. The contract's own text still says the library and the fake gateway do not exist; the code does (platform OQ-062 (k)) |

C-001, C-002, C-005 and C-009 are Active in the register since 2026-12-05;
C-010 stays Proposed until the site's spec is approved (D-069). A provider
may build its own side of a Proposed contract once its approved spec and
approved design refer to the file, so the harness's side of C-010 can be
built when this design is approved. The site checks C-010 when it writes
its spec, and what it needs changed then is a contract change (OQ-041).
Each task below that touches a contract names it.

A change to an Active contract is agreed by the provider and every
consumer whose approved spec refers to it. Amendments S-13 and S-16 below
change C-005, which is Active; `ask-boris` has agreed to both.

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
  Since S-25 a set can also hold constructed cases. The file gains a
  set-level `construction` block (`method`, such as `by-construction/1`,
  and `seed`, a whole number) and a set-level `audit` list of
  `{case, score, given, on}`, where `given` is where and in what words the
  owner gave the verdict, as for an owner label. A constructed case has
  `labelled_by: construction`, its `score`, its `kind`, `from` (the source
  case's id, except for `extractive`) and the words changed: `span` and
  `new_span`, or `sentence` and `sentence_source`, or `name` and
  `new_name`, or `removed` and `reference_point`. An owner label stays as
  it was. A session drafts constructed cases with `bin/construct-labels`
  and never decides an owner label or an audit verdict.
- **Construction methods**, `labels/methods.md`: each method's exact text,
  with the owner's approval of that text under it (D-072). A changed text
  is a new version.
- **Judging instructions**, one text file per check, with a version.
- **Results**, on the branch `eval-results`, public, never changed
  (C010-4). They hold case text, which is synthetic or published.
- **No key** is ever in a file or a result. The harness reads no key
  variable and uses no key; the library does (C009-2).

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
   then the step that runs the command, which alone holds keys; a job time
   limit that leaves the command its 25 minutes after installing; the five
   variables of C009-2 and the telemetry
   variables from the
   `development` environment on the step that runs the command (today the
   step sets none); the development values of the keys the project's own
   description lists, since a feature may need more than the model library
   does (`ask-boris` needs its development database, C-011); a read-only
   checkout of the branch `eval-results` in a folder whose path the harness
   is told. The harness reads none of these keys itself.
2. **What the command left leaves the job** as a workflow artifact: the
   whole output folder, not only the result file.
3. **A publish job** runs after it, only for a project that has an eval
   set: no model key; its installs and the harness's `publish` command in
   steps without the write token; the token only on a last step that runs
   git alone. `publish` is the harness's code from `main`, nothing from
   the project under evaluation. The job also tells it the
   project, the kind, the commit and the job attempt's start time. It
   needs permission
   to write repository contents, which a
   job cannot be given for one branch only, so the branch itself needs a
   rule: no forced push and no deletion on `eval-results`, with `main`
   protected as it is today. This contradicts the workflow's own rule 2
   ("the workflow token is read-only, and no job asks for more") and the
   check behind it, so platform would have to change that rule on purpose.
   The branch rule protects the branch's history; that an earlier result
   file is never changed rests on `publish` being the only writer.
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
  from the workflow run's page (OQ-014). A job started again is a new
  attempt with its own start time, so it publishes a new result beside the
  first one; neither replaces the other (the result's id comes from the
  attempt's start time and the commit, R-049).
- **Starting a job again by hand has a side effect.** GitHub runs a job's
  dependents again with it, on the original commit. Once the other
  projects' eval jobs depend on the `evals` project's job, starting that
  one again also runs every other project's eval set again on the old
  commit. Each spends a run's allowance again and publishes one more
  result for that commit. So a second measurement is better not started
  that way.
- **A new judge or new instructions:** one merge makes one measurement.
  The second judged check is measured by the next merge that changes
  `evals/`, on the next day, not the same one: two measurements can use
  the whole day's development share, and a project run on what is left can
  end on "limit reached", since R-021 cannot yet stop it beforehand. In
  practice each check's labels and instructions arrive in a merge of their
  own. A way to start one measurement by hand without the rest of the gate
  would be cleaner; the workflow's rules allow no such trigger today, and
  it is asked of platform as a question (P-010 (7)). Until both checks are
  measured, project runs with judged checks do not finish; runs with fixed
  checks only are not affected by the missing measurement, but they are by
  the spent share.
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
| A result file is written by the process that runs the project's code | A project's job could try to publish a judge measurement or another project's result | R-049: `publish` holds the file to the workflow's project, kind, commit and job attempt's start time, and takes measurements only from the `evals` job. A project can still misstate its own result; that code is reviewed on `main` |
| An agreement measured on an old label set keeps counting (recorded at spec review) | A judge could gate on a stale measurement | The `evals` job measures stale pairs whenever `evals/` changes; every judged result shows the label set digest it was measured with |
| The publish job needs write access to the repository's contents, which cannot be given for one branch | It could push to any branch that is not protected, and the workflow's rule 2 forbids a writing token today | A separate job with no model key, running only the harness's `publish` from `main`, the token on the push step only; `main` stays protected; a rule on `eval-results` against forced pushes and deletion. Platform's to design and the owner's to allow. If refused: SQ-019 is open again and R-033 to R-035 cannot be built; the other way known is a second public repository for results written with a key limited to it, which would change D-060 and is the owner's decision |
| The feature reports its own model calls | A project that under-reports stays under the limit on paper and may get a judge of the wrong family | Nothing in the harness. Review of the project's entry points; platform offering a record of calls (P-006 (b)) |
| A measurement that did not finish leaves its pair stale | Without a stop, every later merge that touches `evals/` would spend up to 2,000 units trying again and block every project on that commit | R-015: the unfinished attempt is recorded and not repeated by itself unless it stopped for a passing reason; label sets start at 20 short cases. Nothing tells the owner except the failed job and the published result |
| The feature's answer, citations and printed output are published or logged as produced | A feature that echoes a key would publish it | It is the project's duty (C005-19); a public masking call from platform would let the harness strike keys too (P-011) |
| The only judge is the hard label's model | A case the hard model answered cannot be judged; the run does not finish | `ask-boris` plans no hard call. A second judge of another maker is added when a project needs one |
| A failed measurement fails the `evals` project's job | Every project's deploy on that commit is blocked, also those with fixed checks only | Rare; the next run after labels or instructions are corrected clears it. Named for the owner in the report |
| Platform's library is installed from another project's folder for the first time | The eval job may fail on packaging | Task T-03 tries it first, before anything is built on it (platform OQ-062 (k)) |
| The thresholds table and requirement headings are read from Markdown | A spec that drifts from the conventions is refused | Refusal is the safe side; the error names the heading it looked for |
| Free models change without notice | Scores move with no commit | Each result names the models; no scheduled run exists to notice sooner (owner, OQ-019) |
| Someone tries seeds until the changes or the audit draw are easy (S-25) | Easy constructed cases, an easy audit | Any change to a constructed case changes the draw and needs new verdicts. Every set change goes through a pull request. The owner-labelled agreement is shown apart |
| `removed_point`: the answer still states the point in other words (S-25) | A constructed fail that is really a pass | The source is owner-labelled. The audit can catch it. The construction is checked only for the words removed |
| Planted errors are easier than real ones (S-25) | A judge looks better than it is | The owner-labelled agreement is shown apart. At most one owner-labelled miss is allowed (R-032) |
| Two measurements double the cost (S-25) | About 6,000 to 8,000 units for both checks | Spread over four days: one pair a run, once a date |
| History grows without limit | The site's build slows down | A result is a few hundred kilobytes at most for `ask-boris`'s 55 cases (estimate); the list is one small file. Measured after the first runs (OQ-034) |

## Task breakdown

Tests first in every task. A task marked with a contract or a question
does not start until that is settled.

| Task | What | Requirements | Needs first |
| --- | --- | --- | --- |
| T-01 | Package skeleton, requirements pinned with hashes, `bin/install.sh` and `bin/run-evals.sh`, `cli` with declared options, exit statuses, the test command | R-001, R-024, R-025 | Design approved |
| T-02 | `platform.yaml` for `evals` with its test command only, so the gate runs the harness's tests | (root rule 4: every requirement's tests run in the gate) | C-001 with a description without a target (P-006 (a)) |
| T-03 | Install platform's library and fakes from `evals/`; a first test that calls the fake gateway through the library | R-009, R-026 | C-009, Active (D-069); platform OQ-062 (k) |
| T-04 | `evalset`: the file's schema and every rule of C-005; digest | R-002, R-003, R-043 | C-005, Active (D-069) |
| T-05 | `specreader`, and the comparisons with the project's spec | R-004, R-048 | T-04 |
| T-06 | `checks.fixed`, all eleven | R-010 | T-04 |
| T-07 | `runner`: entry points, one call per case, errors, input only | R-005, R-006, R-007, R-008 | T-03, T-04 |
| T-08 | `verdict` | R-018, R-019, R-024 | T-06 |
| T-09 | `allowance`, the limits, unreported usage; preparation; the `remaining()` adapter answering "unknown" | R-020, R-021, R-045 | T-07 |
| T-10 | Refusals and faults end the run; deadline and watchdog | R-022, R-023 | T-07 |
| T-11 | `result`: every end of a run, validated against C-010; nothing secret in what the harness authors | R-027 to R-031, R-036, R-037, R-042 | T-08, T-09, T-10, T-14; C-010, Proposed, the provider's side (D-069) |
| T-12 | `run --dry`; the example eval set and `docs/guide.md` | R-009, R-039 | T-11 |
| T-13 | `telemetry` | R-038 | T-07; C-002, Active (D-069); OQ-032 |
| T-14 | `config/families.yaml` and its test against platform's configuration | R-047 | T-03; OQ-040, the fallback model's maker |
| T-15 | `checks.judged`: instructions, the request, the structured answer | R-011, R-012, R-040, R-044 | T-07 |
| T-16 | `judges`: verified judges from the results place, choice by family; the test of `judges.yaml` against platform's allowed list. Extended by S-25: two measurements, UTC dates, the lower shown, the earlier pair on a label set change | R-013, R-014, R-032 | T-14, T-15; C-010 (it reads published measurements); C-009 (named models) |
| T-17 | `measure` for a named check and judge, and label set rules. Extended by S-25: the label set rules of S-23, `labels.construction`, the audit, the split record | R-015, R-016, R-017, R-046 | T-15; C-009 (named models); C-010 (the measurement's result; the S-25 additions need `site`) |
| T-18 | `publish`: place a file, rebuild the list, never overwrite or remove, make one commit; do nothing outside a publish job | R-033, R-034, R-035, R-037 | T-11 |
| T-24 | `run` and `measure` take project, kind, commit and the attempt's start time from the workflow and write them into the result; `publish` holds a file to them, names it from them, and writes a result for a refused file | R-049 | T-11, T-18 |
| T-25 | The usage file, and the result `publish` writes for a job that left none | R-020, R-027, R-030 | T-09, T-24 |
| T-26 | The `evals` command of this project: measure the first stale, measurable pair, or nothing; the record of an unfinished attempt. Changed by S-25: stale until two measurements on different UTC dates; at most one measurement per pair per UTC date | R-015 | T-02, T-16, T-17, T-21; a judge on the allowed list (P-011); `site`'s agreement to the C-010 additions |
| T-27 | `bin/construct-labels` (S-25) | R-016 | T-17; an approved method in `labels/methods.md` |
| T-20 | `allowance.remaining()` for real | R-021 | Platform OQ-061 (b) |
| T-21 | Label sets for the two judged checks. Changed by S-25: `ask-boris` supplies real cases (published material, or the owner's own rewrite of a logged question, D-049); the session builds the sets with T-27; the owner gives about 11 verdicts per check in chat, 6 real cases and the 5 drawn | R-016, R-017 | The owner; T-27; `ask-boris`'s real cases |
| T-22 | First real measurement of the judge | R-015, R-041 | T-17, T-18, T-21, T-24, T-26; a judge on the allowed list (P-011); the gate changes (P-010) |
| T-23 | First real run of `ask-boris`'s eval set and first published result | R-027, R-033 | T-01 to T-14, T-18, T-24; P-010; `ask-boris`'s eval set and entry points |

The first slice of the brief, run and gate with fixed checks, is T-01 to
T-14, T-18 and T-24. T-14 is in it because a result names the family of
each model that answered (C010-11), T-13 because R-038 holds for every
run, and T-24 because nothing may be published before `publish` holds a
result to the job that produced it (R-049). `ask-boris`'s stage A needs exactly that slice, plus
P-010.

Order of the judge's work after S-25: the method's approval and S-25; T-17
and T-16; T-27; `site`'s agreement to the C-010 additions; T-26; T-21;
then T-22, the first measurement, at the owner's word.

## Amendments made with this design

Five changes to approved text were drafted with this design, after three
independent reviews, and approved by the owner in chat on 2026-12-05. They
are made in SPEC.md, C-005, C-010 and its schema; CHANGELOG.md lists them.
`ask-boris` agreed to the two that change C-005, which keeps its version.

| Change | What it adds | Where |
| --- | --- | --- |
| S-12 | A job that failed or was cut off without a result gets a published did-not-finish result, `no_result`, with the usage the harness last recorded, marked as a lower bound | R-020, R-027, R-030; C010-8, C010-10, C010-17; schema |
| S-13 | A run in which calls were made and none reported its usage does not finish, `usage_unknown` | R-020; C005-13; C010-10 |
| S-14 | A result is published only as the project, kind, commit and job attempt's start time the workflow gives; a refused file is replaced by a did-not-finish result, `result_refused` | R-049; C010-3, C010-6, C010-7, C010-10 |
| S-15 | A measurement started without naming a pair measures the first stale, measurable pair that is not excluded, or nothing; an unfinished attempt records its pair | R-015; Glossary; C010-10; schema |
| S-16 | R-042 covers what the harness writes itself; what an entry point returns or prints is the project's duty | R-042; C005-19 |
| S-17 | Approved after the design, 2026-12-05 (OQ-055). Usage that is not reported: a fallback call is one request; "none reported" is read for units only; a preparation that reported no units fails | R-020, R-045; C010-10 |
| S-18 | Approved after the design, 2026-12-05 (OQ-059). How a dry run ends: 0 with no fault; 1 when an entry point raised or returned a wrong output, no check scored; refused with 4 on `main` in CI | R-009, R-025; C005-16 |
| S-19 | Approved after the design, 2026-12-05 (OQ-061). A case that raised or returned a wrong output: its well-formed calls are counted and the total is marked estimated | R-020; C010-8 |
| S-20 | Approved after the design, 2026-12-06 (OQ-063). A project's eval job that ended with status zero and left no result gets a `no_result` result and its publish fails; a measurement keeps the exemption of R-015 | R-027; C010-10; design, "What a failed job leaves" |
| S-22 | Approved after the design, 2026-12-06 (OQ-071), agreed by `ask-boris` and approved by the owner in chat. A dry run sets `EVALS_DRY_RUN` to `1` while it calls the project's code and puts back what was there; a real run removes it before calling anything | R-009, R-025; C005-16 |
| S-21 | Approved after the design, 2026-12-06 (OQ-068), wording approved by the owner in chat. Design only, no change to the spec: a run stops reporting telemetry once ending units of work has cost it more than 15 seconds | R-038, R-023; design, "Telemetry" |
| S-25 | Approved after the design, 2026-12-09, by the owner in chat ("Approve S-25"). Design only, building S-23: the label set file's constructed cases and audit; `labels.construction`, `bin/construct-labels`; two measurements in `judges` and what is stale; the C-010 additions, which need `site`; T-16, T-17, T-21 and T-26 changed, T-27 added; OQ-075 | R-014 to R-017, R-032; design, "Measuring a judge", "Data", "Risks", "Task breakdown" |

Withdrawn before approval: ending a run when the calls a feature reported
differ from the calls the library made (ADR-0003, OQ-045).

## Open questions

See OPEN_QUESTIONS.md. Two answers this design gives take effect when it
is approved, because they are inside this project: OQ-016, the first
candidate judge, and OQ-046, the spellings of the command, an entry point
and the exit statuses, which `ask-boris` has agreed to and which are then
written into C-005.

Proposed here and not settled by approval, because each needs another
project: OQ-030 and OQ-043, how a measurement starts (a description
without a target and the job order); OQ-032, naming in
telemetry, which waits for platform's confirmation.

Offered, not settled by approving this design: the results branch and the
publish job (OQ-025, SQ-019). Approval covers the harness's side, the
`publish` command and the layout it writes. The branch, the job and its
permission are platform's to design and the owner's to allow.

Open, and blocking a task:

- P-010, P-006 (a), P-011: the gate changes, a description without a
  target, and a judge on the allowed list, all platform's.
- Platform OQ-062 (k): whether platform's library can be installed and
  used from another project's folder (T-03).
- OQ-040: the maker of the fallback model, read from its provider's page
  (T-14).
- OQ-047: what starts the site's build after a new result. The site's and
  the owner's, since it needs a key only the owner can create.

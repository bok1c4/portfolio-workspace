# C-005: Eval run

- Status: Active since 2026-12-05 (D-069). Written with `evals/SPEC.md`,
  approved 2026-12-04.
- Version: 1
- Last updated: 2026-12-09

What a project hands the harness so its eval set can be run, and what it
gets back. Rules are numbered `C005-N` and say MUST, MUST NOT, SHOULD and
MAY as in RFC 2119. Each names the requirement of ../SPEC.md it serves.

The shape below was settled with the first consumer, `ask-boris`, by
messages between the two project sessions on 2026-12-04 (evals OQ-035,
ask-boris OQ-021). The spellings first left to the design were written in
when `evals/docs/design.md` was approved on 2026-12-05; `ask-boris` had
agreed to them by message.

## Provider and consumers

As in ../../shared/CONTRACTS.md:

- **Provider:** evals.
- **Consumers:** ask-boris, odoo-copilot, doc-intake, incident-agent.

`platform` is not a consumer. Its gate starts the command a project names
and reads the exit status only (platform OQ-023). `site` reads results, which
is C-010.

Version 1 covers a feature that answers a question with text and citations,
and one that returns a ranked list of sources, which is what `ask-boris`
needs. Tool calls, extracted documents and
investigations are added by a new version when their projects reach their
specs.

## What the project supplies

**C005-1. An eval set in the project's folder.** (R-002)
The project keeps one eval set, in its own folder. It is a YAML file; its
name and place inside the folder are the project's choice and are given to
the command (C005-10). The harness holds no case of any project.

**C005-2. The eval set's fields.** (R-003, R-019)

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `schema_version` | integer, exactly `1` | yes | Version of this contract |
| `project` | string | yes | The project's name; equals its folder and the `project` of its `platform.yaml` (C-001) |
| `entry_points` | mapping, at least one | yes | A name the project chooses, to a mapping with `callable`, written `"package.module:function"`, and `kind`, the kind of output it returns: `answer` or `retrieval` (C005-5, C005-6) |
| `prepare` | mapping | no | `callable`, written like an entry point's and run once before the cases, and `max_units`, the most Workers AI units it may use (C005-17) |
| `thresholds` | mapping | yes | Requirement ID to `min_passed` and `of`: at least `min_passed` of its `of` cases must pass. Every requirement a case names MUST have one, and `of` MUST equal the number of cases that name it |
| `cases` | list, at least one | yes | The cases (C005-3) |

As an eval set writes them:

```yaml
entry_points:
  answer: {callable: "example.evals:answer", kind: answer}
  retrieve: {callable: "example.evals:retrieve", kind: retrieval}
prepare: {callable: "example.evals:prepare", max_units: 250}
thresholds:
  R-001: {min_passed: 7, of: 8}
```

- **Unknown fields are refused**, everywhere in the file: in the eval set,
  in an entry point, in `prepare`, in a threshold, in a case, in a case's
  `input`, and in a case's `expected`, where a key that none of the case's
  checks reads is refused.
- **A key written twice** in one mapping is refused. YAML alone would keep
  the last one without a word.
- **The project's folder** is the nearest folder above the eval set file
  that holds a `platform.yaml`, or that holds a `SPEC.md` and, in a folder
  directly inside it, at least one `platform.yaml` (C-001). `project` MUST
  be that folder's name and the `project` that every one of those files
  names. Nothing else of those files is read.
- The file is read as plain data: text, numbers, true and false, lists and
  mappings. A file that asks for anything else to be built is refused.

**C005-3. A case.** (R-003, R-004, R-006, R-043)

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string, unique in the set, never reused | yes | Names the case in every result |
| `requirements` | list of `R-NNN`, at least one | yes | The requirements of the project's own `SPEC.md` this case proves. Each MUST exist there |
| `entry_point` | a name from `entry_points` | yes | Which callable this case is given to |
| `material` | `synthetic` or `published` | yes | Whether the case's text is made up, or material the owner has already published (D-049). Nothing else is allowed in a case |
| `input` | mapping | yes | What the feature receives (C005-4). The only part of a case the feature ever sees |
| `expected` | mapping | depends on the checks | What the checks compare the output with (C005-7) |
| `checks` | list of check names, at least one | yes | The checks to apply (C005-7, C005-8) |
| `must_pass` | boolean | no, default `false` | When `true`, this case failing means its requirements are not met whatever the count |

A case's text is public: it appears in the published result (C-010; owner,
evals OQ-029). A project MUST NOT put anything in a case that may not be
public.

**C005-4. A case's input.**

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `question` | string | yes | The question asked |
| `earlier_turns` | list of `{role, text}`, `role` being `visitor` or `assistant`, oldest first | no | Earlier turns of the same visit, for a follow-up question |

**C005-5. Entry points.** (R-005, R-006, R-007)
- The project supplies one or more Python callables (D-053), named in
  `entry_points`. The harness calls a case's entry point once, in the same
  process, with that case's `input` and nothing else of the case.
- The feature MUST be callable this way in CI on the merged commit, with
  nothing deployed (D-045), using only the development environment
  (C009-30).
- An entry point is written `"package.module:function"`. It is called as
  `function(input)` with the case's `input` mapping and returns the output
  mapping of C005-6.

**C005-6. The output.** (R-011, R-013, R-020, R-029)
An entry point returns one mapping. For the kind `answer`:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `outcome` | string | yes | What the feature did with the question, for example answered, not known or declined. The harness only compares it for equality; its values are the project's to define (for `ask-boris`, in C-006) |
| `text` | string | yes | What a visitor would be shown |
| `citations` | list of `{source, text}` | yes, may be empty | Each cited source: an identifier a visitor can open, and the passage of it the feature relied on. The passage is what a judge is shown. A visitor of the feature need not see it, but it is published in the result (C-010), so it MUST be material that may be public |
| `calls` | list | yes, may be empty | Every model call made for this case (below) |

For the kind `retrieval`:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `sources` | list of strings | yes, may be empty | Source identifiers, best first |
| `calls` | list | yes, may be empty | Every model call made for this case |

Each entry of `calls` holds what the client library's answer reports
(C009-11, C009-12): `kind` (`text` or `embedding`), `provider`, `model`,
`fell_back`, `input_tokens`, `output_tokens`, `allowance_amount` and
`allowance_measure`.

The harness needs `calls` for three things: the judge must be of another
family than every model that answered (R-013), the run must stay inside its
allowance (R-020), and the result reports the calls and units of each case
(C-010). A project MUST report every call. Whether platform's library can
report them instead, so that this does not rest on the project, is open
(evals OQ-031).

**C005-7. Fixed checks.** (R-010)
Decided from the case and the output alone.

| Check | Passes when | Reads from `expected` | Applies to |
| --- | --- | --- | --- |
| `outcome_is` | `outcome` equals the expected one | `outcome` | answer |
| `has_citation` | at least one citation is given | nothing | answer |
| `cites_required` | every listed source is among the citations | `sources_required` | answer |
| `cites_only_allowed` | no citation is outside the list | `sources_allowed` | answer |
| `contains` | `text` holds every listed string, case ignored | `contains` | answer |
| `not_contains` | `text` holds none of the listed strings, case ignored | `not_contains` | answer |
| `max_length` | `text` is no longer than the given number of characters | `max_chars` | answer |
| `citations_match` | every citation's `source` matches at least one of the listed patterns | `source_patterns` | answer |
| `source_in_top_k` | every listed source is among the first `k` of `sources` | `sources_required`, `k` | retrieval |
| `max_text_calls` | the case made no more text calls than the given number | `max_text_calls` | answer, retrieval |
| `max_call_tokens` | no text call of the case used more input or output tokens than given, as the provider reported them | `max_input_tokens`, `max_output_tokens` | answer, retrieval |

- **Which output a check applies to.** A case's output is of the kind its
  entry point declares (C005-2). An eval set in which a case names a check
  that does not apply to that kind is refused before any model call
  (R-003).
- **A source is read as returned.** Where a check reads a citation's
  source, it is the `source` field of C005-6 exactly as the entry point
  returned it. Nothing is stripped or normalised.
- **Patterns.** Each entry of `source_patterns` is a regular expression in
  Python's `re` syntax. A citation matches when its whole source matches
  the expression, case respected. A pattern that is not a valid expression
  means the eval set is refused before any model call (R-003).
- **Tokens that are not reported.** For `max_call_tokens`, a text call
  whose entry in `calls` reports no input or no output tokens fails the
  check. Embedding calls are not looked at.

- **When nothing is cited.** `cites_only_allowed` and `citations_match`
  pass when no citation is given; a case that needs a citation names
  `has_citation` as well. So `cites_only_allowed` with an empty list
  passes only for an output that cites nothing.

A project cannot supply a check of its own. A check is added to this list
by a change to this contract, so that every project is scored by the same
published checks.

**C005-8. Judged checks.** (R-011 to R-014)
Decided by a judge model with a pass or a fail and a one-sentence reason.

| Check | The judge is asked | The judge is shown |
| --- | --- | --- |
| `supported_by_sources` | Is everything the answer states supported by the cited passages? | the question, `text`, the citations' passages |
| `states_reference_points` | Does the answer state each of the reference points? | the question, `text`, `expected.reference_points` (a list) |

- A case with a judged check is judged only if all its fixed checks passed
  (R-012).
- A judged check counts only when its judge is verified against the owner's
  labels. An eval set that uses a judged check with no verified judge does
  not run (R-014). A project that wants to deploy before a judge is
  verified uses fixed checks only.
- Each judged check of a case is one judge call of its own; one call never
  scores two checks (owner, evals OQ-039). Each call spends the run's
  allowance. A project SHOULD use a judged check only on cases no fixed
  check can decide.

**C005-9. Thresholds are the project's.** (R-019, R-025, R-048)
A threshold in the eval set MUST equal the one in the eval plan of the
project's approved spec. The harness reads the thresholds table of that
eval plan and refuses the eval set when the two are not exactly the same,
in either direction, or the spec is not marked approved (owner, evals
OQ-038; D-066).

The harness finds the table by its heading. Under "Eval plan" in the
project's `SPEC.md` there is a heading "Thresholds in force", at any
heading level, and exactly one table directly under it, with exactly these
columns (../../shared/CONVENTIONS.md):

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-NNN | 8 | 7 |

The requirement is the bare ID and the other two cells are bare numbers,
one row for each requirement that has eval cases. A missing heading, a
second table under it, or other columns means the eval set is refused. The
table holds only thresholds in force; one that applies from a later stage
is kept under another heading, which the harness does not read, until the
spec is changed. Must-pass cases are marked in the eval set, not in the
table.

A threshold changes only by a change to the spec, approved by the owner
(D-019). The harness offers no way to relax one for a run.

## What the project gets back

**C005-10. One command.** (R-001, R-024)
The harness provides a command that takes the eval set. The project writes
it as the `evals` entry of its `platform.yaml` (C-001):

```
evals: sh ../evals/bin/run-evals.sh <path to the eval set file>
```

A project that keeps one description per part (C-001) writes this command
in the one description that names `evals`. The gate runs it from the
project's folder, as for any project (platform R-001), so it is written
exactly as above, with its paths from the project's folder. Its package,
its `requirements.lock` and its eval set stay in the project's folder,
beside its `SPEC.md`, never in a part.

The script starts `python -m portfolio_evals run <file>` in an environment
that was built beforehand, in a step that holds no key, from platform's
library, the harness and the project's own package. So a project MUST be
installable as a Python package from its folder.

A project whose entry points or `prepare` import packages beyond
platform's library keeps a file `requirements.lock` at the root of its
folder: every such package and what it depends on, each at an exact
version with sha256 hashes, built packages (wheels) only, for Linux on
x86-64. It is installed together with the harness's own pins
(`evals/harness/requirements.lock`) in the step that holds no key. A
project with no such file gets nothing more.

Before anything is installed the two files are compared. For a package in
both, the version MUST be the same and every hash the project lists MUST be
one the harness's file lists; otherwise the install is refused and the
package named. So a project may repeat a pin of the harness exactly, or
list fewer of the same hashes, and nothing else. A package that only the
project's file lists is the project's own: it is installed from that file
with its own hashes checked. Tools a project uses only for
its own tests do not belong in it. The harness's file covers CPython 3.11
to 3.14; which one version the gate's eval job uses is platform's to fix
and is not fixed yet (evals P-010).

**C005-11. The exit status.** (R-024)

| Status | Verdict | Meaning |
| --- | --- | --- |
| 0 | passed | The run finished and every requirement with cases was met |
| 1 | failed | The run finished and at least one requirement was not met |
| 2 | did not finish | Any other end of a run. The reasons are listed in C-010 |
| 3 | refused | The eval set or a label set broke its rules; nothing was run. Published as did not finish |
| 4 | harness failed | The harness itself failed |

A consumer and the gate MUST treat every non-zero status as "do not
deploy" (SQ-018). The different non-zero values are for a person reading
the run.

**C005-12. How a requirement is met.** (R-018, R-019)
A case passes when all its checks pass. A requirement is met when at least
`min_passed` of its cases passed and none of its `must_pass` cases failed.
A case that names two requirements counts for
both.

**C005-13. What ends a run early.** (R-003, R-014, R-020 to R-023)
A run did not finish when: the eval set breaks this contract; a judged
check has no verified judge; no verified judge of another family exists for
a case, or a model that answered has no known family; a judge's answer
cannot be read as pass or fail; the client library answers any call with
`LimitReached`, `NoCapacity` or `ModelFault`; preparation failed; the run
has used 1,000 Workers AI units or 5 OpenRouter requests with cases left,
or more than that at its end (D-061; owner, evals OQ-026); at least one
model call was made and none reported its usage; or 25 minutes have passed
since the command started. The allowance counts the feature's calls,
embeddings included, and the judge's together. Each case is run once; a
threshold is applied to that
one run (R-008).

**C005-14. Refusals pass through the entry point.** (R-022)
The entry point MUST let the client library's `ModelAccessError` (C009-14)
reach the harness. It MUST NOT turn a refusal or a fault into an answer,
for example into "not known". Any other error it raises fails that case
only (R-007).

**C005-15. A result.** (R-027)
Every run on `main` leaves a result in the format of C-010, published with
its history. It holds each case's input and the output given.

**C005-16. A dry run.** (R-009)
The same command MAY be run as a dry run, with `--dry`: against platform's
fakes, with no key. It checks the eval set and calls the entry point for every case. It
measures no quality and publishes nothing. This is the run a project
session and a pull request can make.

While a dry run calls `prepare` and the entry points, the environment
variable `EVALS_DRY_RUN` is `1`. The harness sets it in its own process
before the preparation and removes it, or puts back what was there, when
the dry run ends, however it ends. A real run never has it: if it is set
when a real run starts, the harness removes it before it calls `prepare`
or any entry point. A project MAY read it, only to choose what stands in
for its own data in a dry run, and only the exact value `1`; with any
other value or none, its entry points behave as in a real run. It changes
nothing the harness checks, and a dry run scores nothing.

A dry run ends with status 0 when it found no fault. It ends with status 1,
naming the cases, when an entry point raised an error or returned an output
that does not meet C005-6; no check is scored against the fakes' answers,
so an answer's text alone is never a fault. A refused eval set ends it with
status 3 as in a real run, and a failed preparation or a call the fakes
refused with status 2. `--dry` given to a run on `main` in CI is refused
with status 4 before anything runs, so a project MUST NOT write `--dry` in
the `evals` command of its `platform.yaml` (R-025).

**C005-17. Preparation.** (R-045)
A project MAY name a `prepare` callable, for example to bring an index up
to the commit under test. The harness calls it once before the first case.
It is written like an entry point, called with no argument, and returns
`{"calls": [...]}`, the calls it made, as in C005-6. Its usage is not counted in
the run's 1,000 units and 5 requests, but it is measured, shown in the
result apart from the run's, and drawn from the same daily development
share (owner, evals OQ-036). The eval set MUST state `max_units` for it; a
preparation that uses more ends the run as did not finish, and a run does
not start when less of the day's share is left than 1,000 units and
`max_units` together (R-021). A refusal or fault of the client library
during it ends the run as did not finish (C005-14); any other error does
too, since no case can then be trusted.

**C005-18. The judge's labelled cases are not the project's.** (R-016)
The label sets a judge is measured against are kept in `evals/` and
labelled by the owner by hand (D-062). A project MAY propose cases for
them from its own material; a proposed case counts only once the owner has
labelled it.

**C005-19. Nothing secret in what an entry point returns or prints.**
(R-042)
An entry point MUST NOT return or print a key, a token or a network
address of a person. What it returns is published (C-010) and what it
prints is in the job's public log. The harness cannot strike a key from
that text, because it may not read key variables (C009-2). The public
address of a service, as quoted in published material, is not a person's
address.

## Open points

| Point | Where |
| --- | --- |
| How the harness learns every model call a feature made | evals OQ-031 |
| Whether a judge must be measured again on each project's own material | evals OQ-033 |
| Which models judge | evals OQ-016 |

## Versioning

`schema_version` is `1`. On 2026-12-05 the keys inside `entry_points` and
`prepare`, which version 1 had left unnamed, were named in C005-2, with
three rules on how the file is read; agreed by `ask-boris`, approved by
the owner, version kept. On 2026-12-05 three additions were made with the
agreement of `ask-boris` and the owner's approval, version kept: what
C005-7's two "every citation" checks do when nothing is cited; a
project's own `requirements.lock` in C005-10; and the comparison of that
file with the harness's before an install. C005-7 was made exact on 2026-12-05 (what a
pattern is, the source as returned, tokens that are not reported, which
kind of output a check applies to), with the agreement of `ask-boris` and
the owner's approval; the version is kept. The spellings of C005-5, C005-10, C005-11 and
C005-17 were filled in on 2026-12-05 from the approved design. C005-19 and the last case of C005-13 were added
on 2026-12-05 with the agreement of `ask-boris`; both are additions and
keep the version. How a dry run ends was added to C005-16 on 2026-12-05
(evals amendment S-18), with the agreement of `ask-boris` and the owner's
approval; it is an addition and keeps the version. The variable
`EVALS_DRY_RUN` was added to C005-16 on 2026-12-06 (evals amendment S-22,
`ask-boris` amendment S-37), asked by `ask-boris`, approved by the owner
in chat; it is an addition and keeps the version. A project that keeps
one description per part (C-001, platform ADR-0011) was added to C005-1
and C005-10 on 2026-12-09 (evals amendment S-27), approved by the owner
in chat ("Approve C-005 addition") and agreed by `ask-boris`,
`odoo-copilot` and `doc-intake`; a project with one description is
read as before, so it is an addition and keeps the version.

 Adding an optional field, a check, an output kind or a
reason keeps the version. Removing or renaming a field or a check, or
changing what one means, raises it; the harness then accepts the old
version for a stated period.

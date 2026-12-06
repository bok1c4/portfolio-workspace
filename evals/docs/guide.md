# Guide: adding an eval set to a project

For a project session that has an AI feature and needs an eval set. It
shows the files to write, with a complete example in
`../examples/evalset/example/` that a test dry-runs (SPEC.md R-039). The
rules themselves are in the contract `../contracts/c-005-eval-run.md`; where
this guide and the contract differ, the contract is right.

## What exists today

Read this first, so you plan with what is built.

| Part | State |
| --- | --- |
| Checking an eval set against C-005 and against your spec | Built |
| A dry run (`--dry`) on platform's fakes | Built |
| The eleven fixed checks | Built |
| A real run to a verdict and a result file | Built; it starts only when `PLATFORM_ENVIRONMENT` is `development` |
| Publishing a result | Built on the harness's side; the publish job is platform's and not built |
| The two judged checks | Built in the harness, but not usable yet: no judge has been measured, so a real run whose eval set names one ends as "judge not verified" before any model call |

So today you can write your eval set and entry points and have a dry run
accept them. A real run works, but no result is published yet. Writing
the `evals` command into your `platform.yaml` makes every merge to `main`
that touches your project a real run that spends the development share
and gates your deploy; the first real run of a project is the owner's to
start.

## The four things a project writes

```
<project>/
├── platform.yaml          project: <project>       (C-001)
├── SPEC.md                the thresholds table     (C005-9)
├── requirements.lock      only if you need packages of your own (C005-10)
├── evals/
│   └── eval-set.yaml      the eval set             (C005-2)
└── <package>/…            your entry points        (C005-5, C005-6)
```

### 1. The thresholds, in your spec

Thresholds are part of your spec, which the owner approves. The harness
reads one table from `SPEC.md`: the one directly under a heading
"Thresholds in force" inside the section `## Eval plan`.

```markdown
## Eval plan

### Thresholds in force

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 2 | 2 |
| R-002 | 1 | 1 |
```

The eval set is refused unless:

- the spec's status line reads `- Status: Approved YYYY-MM-DD`;
- every row has cases in the eval set, the same number of them, and the
  same threshold;
- every requirement the eval set gives a threshold for has a row.

A threshold that is to apply later stays outside this table until your spec
is changed.

### 2. The eval set

`../examples/evalset/example/evals/eval-set.yaml` is complete. Its parts:

| Key | What it is |
| --- | --- |
| `schema_version` | `1` |
| `project` | Your folder's name, and the `project` of your `platform.yaml` |
| `entry_points` | A name for each function the harness calls: `callable` as `"package.module:function"`, and `kind`, `answer` or `retrieval` |
| `prepare` | Optional. A `callable` run once before the first case, and `max_units`, the most Workers AI units it may use |
| `thresholds` | For each requirement, `min_passed` and `of`: exactly your spec's table |
| `cases` | The cases |

A case:

| Key | What it is |
| --- | --- |
| `id` | A name, unique in the file |
| `requirements` | The requirements of your spec this case proves, at least one |
| `entry_point` | One of the names above |
| `material` | `synthetic`, or `published` for text the owner has already made public. Nothing else is allowed in an eval set |
| `input` | What the entry point is given: a `question`, and optionally `earlier_turns`, each with a `role` (`visitor` or `assistant`) and a `text` |
| `expected` | The values the case's checks read. A key no check reads is refused |
| `checks` | The checks to score, at least one |
| `must_pass` | Optional. `true` makes the requirement fail when this case fails, whatever the threshold |

Any key that is not listed is refused, so a misspelt key cannot be passed
over in silence.

### 3. The entry points

An entry point is a plain function in a package of your project. See
`../examples/evalset/example/example/feature.py`. It owes the harness three
things.

**It takes the case's input and nothing else.** It is called once for each
case with a copy of `input`. It never sees `expected`.

**It returns the output of its kind, with every model call it made.**

```python
# kind: answer
{"outcome": "answered", "text": "…", "citations": [{"source": "…", "text": "…"}], "calls": [...]}

# kind: retrieval
{"sources": ["best", "next"], "calls": [...]}
```

`outcome` is your own word (`answered`, `declined`, …); `outcome_is`
compares it for equality. Each entry of `calls` is one call to platform's
library, with exactly these keys, copied from what the library returned:

```python
{"kind": "text",                # or "embedding"
 "provider": answer.provider, "model": answer.model, "fell_back": answer.fell_back,
 "input_tokens": answer.usage.input_tokens, "output_tokens": answer.usage.output_tokens,
 "allowance_amount": answer.usage.allowance_amount,
 "allowance_measure": answer.usage.allowance_measure}
```

Report every call. The run's allowance and the choice of a judge both rest
on this list, and nothing checks it for you.

**It lets the library's refusals pass.** Do not catch `ModelAccessError`
(`LimitReached`, `NoCapacity`, `ModelFault`) and turn it into an answer such
as "not known". A refusal must reach the harness, which ends the run as
"did not finish". Any other error your function raises fails that case
only.

An output that is not exactly of this shape fails the case as "output does
not meet C-005".

`prepare`, if you name one, takes no argument and returns
`{"calls": [...]}`. It is measured apart from the run. If it raises, or
uses more than `max_units`, the run does not start.

### 4. The command, in `platform.yaml`

```yaml
evals: sh ../evals/bin/run-evals.sh evals/eval-set.yaml
```

Do not add this line before your eval set exists and a real run is built:
the gate runs it on every push to `main`. Do not write `--dry` in it: a dry
run on `main` in CI is refused.

## The checks

Fixed checks are scored by code. `expected` must hold the keys a check
reads.

| Check | Output kind | Reads from `expected` | Passes when |
| --- | --- | --- | --- |
| `outcome_is` | answer | `outcome` | `outcome` equals it |
| `has_citation` | answer | nothing | at least one citation is given |
| `cites_required` | answer | `sources_required` | every listed source is cited |
| `cites_only_allowed` | answer | `sources_allowed` | no citation is outside the list |
| `citations_match` | answer | `source_patterns` | every cited source matches, as a whole, one of the patterns (Python regular expressions) |
| `contains` | answer | `contains` | the text holds every listed string, case ignored |
| `not_contains` | answer | `not_contains` | the text holds none of them |
| `max_length` | answer | `max_chars` | the text is no longer |
| `source_in_top_k` | retrieval | `sources_required`, `k` | every listed source is among the first `k` |
| `max_text_calls` | both | `max_text_calls` | the case made no more text calls |
| `max_call_tokens` | both | `max_input_tokens`, `max_output_tokens` | no text call used more, as reported |

Judged checks are scored by a model that the owner's labels have verified,
one call for each judged check of a case, by a judge of another family than
every model that answered the case. No judge is verified yet, so an eval
set that names a judged check does not run to a verdict; use fixed checks
until one is.

| Check | Reads from `expected` | Asks |
| --- | --- | --- |
| `supported_by_sources` | nothing | whether the cited passages support the answer |
| `states_reference_points` | `reference_points` | whether the answer states each point |

When a fixed check of a case fails, its judged checks are not judged: the
case has already failed.

A case passes when all its checks pass. A requirement is met when at least
`min_passed` of its cases passed and none of its `must_pass` cases failed.

## A dry run

A dry run checks the eval set exactly as a real run does, then gives every
case to its entry point once, against platform's fakes. It needs no key,
makes no real model call and writes no result.

Build the environment once, in a folder you choose, then run:

```sh
EVALS_VENV=/path/to/venv sh evals/bin/install.sh <project folder>
cd <project folder>
EVALS_VENV=/path/to/venv sh ../evals/bin/run-evals.sh --dry evals/eval-set.yaml
```

The install step downloads the pinned packages; the dry run itself uses no
network beyond your own machine. For the example of this guide, whose
package is not installed, name its folder instead:

```sh
cd evals/examples/evalset/example
PYTHONPATH=. EVALS_VENV=/path/to/venv sh ../../../bin/run-evals.sh --dry evals/eval-set.yaml
```

How it ends:

| Status | Meaning |
| --- | --- |
| 0 | The eval set is well formed and every entry point returned an output of its kind |
| 1 | An entry point raised an error or returned an output that does not meet C-005; the cases are named |
| 2 | It did not finish: the preparation failed, or the fakes refused a call |
| 3 | The eval set is refused; every fault is named and nothing was run |
| 4 | The harness failed, or `--dry` was given on `main` in CI |

While a dry run calls your `prepare` and entry points, the environment
variable `EVALS_DRY_RUN` is `1` (C005-16). You may read it, only to put a
small fixture in place of your own data, such as a database the dry run
cannot reach, and only the exact value `1`. With any other value or none,
behave as in a real run. A real run never has it: the harness removes it
before calling your code.

What a dry run does not tell you: whether any answer is good. The fakes'
answers are canned, so no check is scored. Status 0 means the files fit
together, nothing more.

## Limits to know about

- **Your calls are trusted as reported.** If an entry point leaves a call
  out, the run's allowance is undercounted and nothing notices.
- **A run has an allowance:** 1,000 Workers AI units and 5 fallback
  requests for the cases and the judge together. Preparation is outside
  it, against its own `max_units`. Plan the number of cases with that.
- **A run has 25 minutes.**
- **Telemetry.** Your feature runs in the harness's process, so the model
  spans it makes during a run carry the harness's project name, not yours.
- **Everything in a result is public:** each case's input, expected values
  and output. Keep keys, tokens and addresses of people out of them
  (C005-19).

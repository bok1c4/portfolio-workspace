# C-010: Eval result

- Status: Proposed until the site's spec is approved; its provider may
  build its own side (D-069). Written with `evals/SPEC.md`, approved
  2026-12-04.
- Format version: 1
- Last updated: 2026-12-06

The format of an eval result and of a project's list of results, and where
published results are read. Written so that a reader can render a project's
eval page and its history from files alone, with no service running.

Rules are numbered `C010-N` and say MUST, MUST NOT, SHOULD and MAY as in
RFC 2119. Each names the requirement of ../SPEC.md it serves. The shape of
every file is in `c-010-eval-result.schema.json`; where the two disagree the
schema decides shape and this file decides meaning. Examples that the schema
accepts are in `examples/c-010/`.

## Provider and consumers

As in ../../shared/CONTRACTS.md:

- **Provider:** evals. It writes every file described here.
- **Consumer:** site. It reads them when it builds (D-060).

A project reads its own results as any reader does; it is not a party to
this contract. `platform` reads none of it: its gate uses the exit status
only (platform OQ-023).

## Where results are read

**C010-1. Files in this repository.** (R-033; D-060)
Published results are files in the public repository
`bok1c4/portfolio-workspace`, apart from `main`'s code. Reading them needs
no key. The exact place, called the **results root** below, is not settled
(SQ-019; evals OQ-025). Everything else in this contract is relative to it
and does not change when it is settled.

**C010-2. Layout.** (R-033)

```
<results root>/
└── <project>/
    ├── index.json            the project's list of results
    └── runs/
        └── <run id>.json     one result
```

`<project>` is the project's folder name. The judge's own measurements are
published the same way under the project `evals`.

**C010-3. Only runs on main.** (R-037)
Every file under the results root comes from a run on `main` in CI. A run
on a pull request, a dry run or a run on someone's machine never appears.
A result is published only when its project, kind, commit and start time
are those the workflow gives for the job that produced it (R-049). Under
the project `evals` every result is of the kind `judge_agreement`; under
any other project, of the kind `eval`.

**C010-4. A result never changes.** (R-034)
Once written, a file under `runs/` is never altered or removed. A reader
MAY cache it for ever by its name. `index.json` is the only file that is
rewritten, once for each new result.

**C010-5. What tells a reader that something is new.**
A new result changes `index.json` of its project. Nothing else signals it:
this contract has no notification. How the site's build is started after a
new result is open (SQ-019; site OQ-017).

## The list of results

**C010-6. `index.json`.** (R-033)

| Field | Type | Meaning |
| --- | --- | --- |
| `format_version` | `1` | Version of this contract |
| `document` | `"index"` | Tells the two kinds of file apart |
| `project` | string | The project |
| `last_passed` | run id or `null` | The newest run of kind `eval` whose verdict is `passed`. It says which version last passed its eval set, not that this version is deployed or can be reached. `null` until a run has passed |
| `runs` | list | Every result of the project, newest first |

Each entry of `runs`:

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | run id | See C010-7 |
| `file` | string | Path of the result, relative to `index.json` |
| `kind` | `eval` or `judge_agreement` | A project's eval run, or a measurement of a judge (C010-13) |
| `ran_at` | date and time, UTC | When the job attempt that made the run started, as the workflow gives it (R-049) |
| `commit` | 40 hexadecimal characters | The commit on `main` that was run |
| `verdict` | `passed`, `failed`, `did_not_finish` | The run's verdict |
| `reason` | one of C010-10 | Only when the verdict is `did_not_finish` |
| `cases`, `passed` | whole numbers, optional | For a finished run of kind `eval`: how many cases it had and how many passed. Never on a run that did not finish (C010-16) |

A history page can be built from this file alone.

A project with no published result has no folder under the results root.
A reader takes the absence of `<project>/index.json` as "no result yet".
Where a project's folder exists it holds an `index.json`.

**C010-7. Run id.** (R-049)
`<UTC date and time>-<start of the commit>`, for example
`20261210T101500Z-0123456`. The time is the start of the job attempt and
the commit is the one the workflow ran, both as the workflow gives them,
never as a result file states them. Ids of one project sort by time. A job
started again is a new attempt and gets a new id; its result stands beside
the earlier one.

## A result

**C010-8. Fields of every result.** (R-027, R-036)

| Field | Type | Meaning |
| --- | --- | --- |
| `format_version` | `1` | Version of this contract |
| `document` | `"result"` | |
| `id`, `project`, `kind`, `commit`, `ran_at`, `verdict` | | As in the list |
| `ci_run_url` | string, optional | The public CI run that produced it |
| `harness_version` | string | Version of the harness that ran |
| `usage` | object | What the run used of its allowance: `workers_ai_units`, `openrouter_requests`, the two limits (1,000 and 5; D-061, evals OQ-026), and `estimated`, which is `true` when the usage of at least one call was not reported and was counted high, or when a case failed without a full report of its calls (R-020). `preparation_workers_ai_units`, when the project prepared before the cases: measured apart and not counted against the limit (owner, evals OQ-036). `lower_bound`, optional: only a result with the reason `no_result`, `result_refused` or `usage_unknown` may carry it. When true, the units and requests given are the least the run used; the two limits are unchanged. `estimated` says the opposite thing, that a call was counted high, and a result can carry both |

**C010-9. A finished run.** (R-028, R-029, R-031)
A result whose verdict is `passed` or `failed` also has:

| Field | Meaning |
| --- | --- |
| `eval_set` | The eval set's schema version, a digest of its content and its number of cases |
| `requirements` | For each requirement with cases: `id`, `cases`, `passed`, `min_passed` (the threshold: at least this many of `cases`), `must_pass_failed`, and `met` |
| `requirements_without_case` | Requirements of the project's spec that no case names |
| `checks` | For each check used: `name`, `kind` (`fixed` or `judged`), `cases`, `passed`, and for a judged check `not_judged` |
| `cases` | Every case (C010-11) |
| `judges` | For each judged check and judge used: the judge and its measured agreement with the owner's labels (C010-12). Always present; empty when no check was judged |
| `sampling` | The sampling settings the judge calls used, or `null`, and a sentence for the reader on how far the run can be repeated |
| `not_measured` | Sentences saying what this result does not show |

The verdict is `passed` exactly when every entry of `requirements` has
`met` true.

**C010-10. A run that did not finish.** (R-030; D-060)
A result whose verdict is `did_not_finish` has `reason`, an optional
`reason_detail` sentence, and `usage`. It has no requirement, check or case
field at all, so no partial score can be shown. The schema refuses such a
field.

| `reason` | Meaning for a reader |
| --- | --- |
| `invalid_eval_set` | The eval set broke its contract; nothing was run |
| `wrong_environment` | The run was not started in development; nothing was run |
| `judge_not_verified` | A judged check had no judge verified against the owner's labels; nothing was run |
| `no_judge_of_other_family` | A case was answered by models of every family that has a judge |
| `daily_allowance_too_low` | Too little of the day's free allowance was left to start |
| `limit_reached` | The day's free allowance ran out during the run |
| `no_capacity` | The model providers refused for lack of capacity |
| `model_fault` | A model call failed |
| `run_allowance_used` | The run reached its own limit of 1,000 units or 5 fallback requests |
| `time_limit` | The run reached its time limit |
| `usage_unknown` | No Workers AI call reported the units it used, so the run's usage could not even be estimated |
| `no_result` | The job ended without leaving a result: it was cut off, failed before it could write one, or its command ended without writing one |
| `result_refused` | The job's result file did not match the job that produced it and was not published |
| `judge_answer_unreadable` | A judge's answer was neither a pass nor a fail |
| `unknown_model_family` | A model answered whose family the harness does not know, so no judge could be chosen |
| `preparation_failed` | The project's preparation before the cases failed or used more than it stated |
| `invalid_label_set` | A label set broke its rules; no agreement was measured |
| `harness_error` | The harness itself failed |

A did-not-finish result of the kind `judge_agreement` carries `attempted`
(the check, the judge, the instructions version and the label set digest)
when a pair had been chosen before it stopped (R-015). A result without it
says nothing about any pair.

New reasons MAY be added without a new format version, so the schema
accepts any lower-case word of this form. A reader MUST show a reason it
does not know as "did not finish" with the reason's text.

**C010-11. A case in a result.** (R-028, R-029)

| Field | Meaning |
| --- | --- |
| `id`, `requirements`, `material`, `must_pass` | As in the eval set (C-005) |
| `input` | The case's input, in full |
| `expected` | The expected values the case's checks used, in full, so a reader can check a score |
| `entry_point` | The entry point of the project the case was given to |
| `output` | What the feature returned: `outcome`, `text` and `citations` for an answer, or `sources` for a retrieval. Absent when the feature raised an error |
| `calls` | What the feature used for the case: `text_calls`, `embedding_calls`, `workers_ai_units`, `openrouter_requests` |
| `judge_calls` | What judging the case used: `calls` and `workers_ai_units` |
| `error` | The kind of error, when the feature raised one |
| `passed` | Whether the case passed |
| `checks` | For each check: `name`, `kind`, `passed`; for a judged check also `judged_by` and the judge's one-sentence `reason`, or `not_judged: true` when a fixed check had already failed |
| `answered_by` | The models that answered for the feature in this case: `provider`, `model`, `family`, `fell_back` |

A case's text is public, the cited passages included. It is synthetic or
already published by the owner (D-049), and `material` says which. A result holds no key, no token and no
address of a person (R-042).

**C010-12. The judge's agreement.** (R-015, R-032; D-062)
Each entry of `judges` gives, for one judged check and one judge: `cases`,
`agreed` and `share`; `owner_fail_judge_pass` and `owner_pass_judge_fail`,
which count the two kinds of disagreement; `measured_at`;
`instructions_version` and `label_set_digest`, which say what it was
measured with; and `run_id`, the measurement's own result under the project
`evals`. A reader shows this
next to every score the judge gave. A finished result never names a judge
whose `share` is under 0.9 or whose `cases` is under 20, because such a run
does not start (R-014).

**C010-13. A measurement of a judge.** (R-015, R-041, R-046)
A result of kind `judge_agreement` under the project `evals` measures one
judged check with one judge. It has the fields of C010-8; its limit is
2,000 units (owner, evals OQ-037). When finished it also has:

| Field | Meaning |
| --- | --- |
| `eval_set` | The label set: schema version, digest and number of cases |
| `agreements` | Exactly one entry of the shape of C010-12, without `run_id`, and with `instructions_version` and `label_set_digest` |
| `labelled_cases` | Each labelled case: `id`, `material`, what the judge was shown (`shown`), `owner_label`, `judge_score`, the judge's `reason`, and `agreed` |
| `sampling`, `not_measured` | As in C010-9 |

It has no `requirements`, `checks` or `cases`: a labelled case names no
requirement of a project and calls no entry point. Its verdict is `passed`
exactly when the agreement meets R-032. A measurement that did not finish
follows C010-10 and reports no agreement.

## What a reader can rely on, and must do

**C010-14. Complete in itself.** (R-028)
A result can be rendered without any other file except, for the judge's
detail, the result `run_id` points to.

**C010-15. Format versions.** (R-036)
Every file names `format_version`. Adding an optional field or a reason
keeps the version. Removing or renaming a field, or changing what one
means, raises it (the meaning of `ran_at` and of the run id was settled on
2026-12-05, before any result was published, so the version stayed 1);
earlier results are not rewritten, so a results root may
hold several versions. A reader MUST check the version, and SHOULD show a
result in a version it does not know as "published in a newer format" with
a link to the file, without failing its build. What the site's build does
with a missing or malformed file is the site's to decide (site OQ-017).

**C010-16. Shown as measured.**
A reader MUST NOT leave out a failed run or a run that did not finish, and
MUST NOT show a total for a run that did not finish (D-060).

**C010-17. A lower bound is shown as one.** (R-030)
A reader MUST show a usage marked `lower_bound` as "at least" that many
units, and never as what the run used.

## Open points

| Point | Where |
| --- | --- |
| The results root: a branch or a folder, and its name | SQ-019; evals OQ-025 |
| How a run on `main` is allowed to write there | SQ-019; platform OQ-061 (e) |
| How the site's build learns of a new result | SQ-019; site OQ-017 |
| How many results a history may hold, and how large one may be, before a build is slow | evals OQ-034; site OQ-017 |
| Whether the site needs anything this format does not carry. This contract is not yet agreed with `site` | evals OQ-041; checked when the site's spec is written |

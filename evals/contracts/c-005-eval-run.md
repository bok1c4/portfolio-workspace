# C-005: Eval run

- Status: Proposed. Written with `evals/SPEC.md` (draft). Not something to
  build against until the register says Active.
- Version: 1
- Last updated: 2026-12-04

What a project hands the harness so its eval set can be run, and what it
gets back. Rules are numbered `C005-N` and say MUST, MUST NOT, SHOULD and
MAY as in RFC 2119. Each names the requirement of ../SPEC.md it serves.

Points marked **(unconfirmed)** were proposed to the first consumer,
`ask-boris`, on 2026-12-04 and have not been answered yet (OQ-035). Points
marked **(design)** are left to `evals/docs/design.md`.

## Provider and consumers

As in ../../shared/CONTRACTS.md:

- **Provider:** evals.
- **Consumers:** ask-boris, odoo-copilot, doc-intake, incident-agent.

`platform` is not a consumer. Its gate starts the command a project names
and reads the exit status only (platform OQ-023). `site` reads results, which
is C-010.

Version 1 covers a feature that answers a question with text and citations,
which is what `ask-boris` needs. Tool calls, extracted documents and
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
| `entry_point` | string | yes | Where the harness finds the feature (C005-5) |
| `thresholds` | mapping | yes | Requirement ID to the smallest share of its cases that must pass, a number from 0 to 1. Every requirement a case names MUST have one |
| `cases` | list, at least one | yes | The cases (C005-3) |

Unknown fields are refused.

**C005-3. A case.** (R-003, R-004, R-006, R-043)

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string, unique in the set, never reused | yes | Names the case in every result |
| `requirements` | list of `R-NNN`, at least one | yes | The requirements of the project's own `SPEC.md` this case proves. Each MUST exist there |
| `material` | `synthetic` or `published` | yes | Whether the case's text is made up, or material the owner has already published (D-049). Nothing else is allowed in a case |
| `input` | mapping | yes | What the feature receives (C005-4). The only part of a case the feature ever sees |
| `expected` | mapping | depends on the checks | What the checks compare the output with (C005-7) |
| `checks` | list of check names, at least one | yes | The checks to apply (C005-7, C005-8) |
| `must_pass` | boolean | no, default `false` | When `true`, this case failing means its requirements are not met whatever the share **(unconfirmed)** |

A case's text is public: it appears in the published result (C-010; owner,
evals OQ-029). A project MUST NOT put anything in a case that may not be
public.

**C005-4. A case's input.**

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `question` | string | yes | The question asked |
| `earlier_turns` | list of `{question, answer}` | no | Earlier turns of the same visit, for a follow-up question **(unconfirmed)** |

**C005-5. The entry point.** (R-005, R-006, R-007)
- The project supplies one Python callable (D-053), named in `entry_point`.
  The harness calls it once for each case, in the same process, with that
  case's `input` and nothing else of the case.
- The feature MUST be callable this way in CI on the merged commit, with
  nothing deployed (D-045), using only the development environment
  (C009-30).
- Anything the feature needs before the first case, for example an index,
  is the project's to provide. Whether a set-up step is part of the run and
  counted in its allowance is not settled **(unconfirmed)**.
- The exact spelling of `entry_point` and of the call **(design)**.

**C005-6. The output.** (R-011, R-013, R-020, R-029)
The entry point returns one mapping:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `outcome` | `answered`, `not_known` or `declined` | yes | What the feature did with the question |
| `text` | string | yes | What a visitor would be shown |
| `citations` | list of `{source, text}` | yes, may be empty | Each cited source: an identifier a visitor can open, and the passage of it the feature relied on. The passage is what a judge is shown **(unconfirmed)** |
| `calls` | list | yes, may be empty | Every model call the feature made for this case, embeddings included: `provider`, `model`, `fell_back`, `allowance_amount` and `allowance_measure` as the client library's answer reports them (C009-11, C009-12) **(unconfirmed)** |

The harness needs `calls` for two rules: the judge must be of another
family than every model that answered (R-013), and the run must stay inside
its allowance (R-020). A project MUST report every call. How this is made
hard to get wrong is open (evals OQ-031).

**C005-7. Fixed checks.** (R-010)
Decided from the case and the output alone.

| Check | Passes when | Reads from `expected` |
| --- | --- | --- |
| `outcome_is` | `outcome` equals the expected one | `outcome` |
| `has_citation` | at least one citation is given | nothing |
| `cites_required` | every listed source is among the citations | `sources_required` |
| `cites_only_allowed` | no citation is outside the list | `sources_allowed` |
| `contains` | `text` holds every listed string, case ignored | `contains` |
| `not_contains` | `text` holds none of the listed strings, case ignored | `not_contains` |
| `max_length` | `text` is no longer than the given number of characters | `max_chars` |

**C005-8. Judged checks.** (R-011 to R-014)
Decided by a judge model with a pass or a fail and a one-sentence reason.

| Check | The judge is asked | The judge is shown |
| --- | --- | --- |
| `supported_by_sources` | Is everything the answer states supported by the cited passages? | the question, `text`, the citations' passages |
| `agrees_with_reference` | Does the answer agree with the reference facts? | the question, `text`, `expected.reference` |

- A case with a judged check is judged only if all its fixed checks passed
  (R-012).
- A judged check counts only when its judge is verified against the owner's
  labels. An eval set that uses a judged check with no verified judge does
  not run (R-014). A project that wants to deploy before a judge is
  verified uses fixed checks only.
- Each judge call spends the run's allowance. A project SHOULD use a judged
  check only on cases no fixed check can decide.

**C005-9. Thresholds are the project's.** (R-019, R-025)
A threshold in the eval set MUST equal the one in the eval plan of the
project's approved spec. It changes only by a change to that spec, approved
by the owner (D-019). The harness offers no way to relax one for a run.

## What the project gets back

**C005-10. One command.** (R-001, R-024)
The harness provides a command that takes the eval set. The project writes
it as the `evals` entry of its `platform.yaml` (C-001). Its exact spelling
**(design)**.

**C005-11. The exit status.** (R-024)

| Status | Verdict | Meaning |
| --- | --- | --- |
| zero | passed | The run finished and every requirement with cases was met |
| non-zero | failed | The run finished and at least one requirement was not met |
| non-zero | did not finish | Any other end. The reasons are a closed list in C-010 |

A consumer and the gate MUST treat every non-zero status as "do not
deploy" (SQ-018). The three have different non-zero values for a person
reading the run **(design)**.

**C005-12. How a requirement is met.** (R-018, R-019)
A case passes when all its checks pass. A requirement is met when the share
of its cases that passed is at least its threshold and none of its
`must_pass` cases failed. A case that names two requirements counts for
both.

**C005-13. What ends a run early.** (R-003, R-014, R-020 to R-023)
A run did not finish when: the eval set breaks this contract; a judged
check has no verified judge; no judge of another family exists for a case;
the client library answers any call with `LimitReached`, `NoCapacity` or
`ModelFault`; the run has used 1,000 Workers AI units or 5 OpenRouter
requests with cases left (D-061; owner, evals OQ-026); or it has run for 25
minutes. The allowance counts the feature's calls and the judge's together.

**C005-14. Refusals pass through the entry point.** (R-022)
The entry point MUST let the client library's `ModelAccessError` (C009-14)
reach the harness. It MUST NOT turn a refusal or a fault into an answer,
for example into "not known". Any other error it raises fails that case
only (R-007).

**C005-15. A result.** (R-027)
Every run on `main` leaves a result in the format of C-010, published with
its history. It holds each case's input and the output given.

**C005-16. A dry run.** (R-009)
The same command MAY be run as a dry run: against platform's fakes, with no
key. It checks the eval set and calls the entry point for every case. It
measures no quality and publishes nothing. This is the run a project
session and a pull request can make.

## Open points

| Point | Where |
| --- | --- |
| Agreement of `ask-boris` on the points marked unconfirmed | evals OQ-035 |
| How the harness learns every model call a feature made | evals OQ-031 |
| A set-up step before the cases, and whose allowance it uses | evals OQ-035 |
| Which models judge | evals OQ-016 |
| Spelling of the command, the entry point and the status values | design |

## Versioning

`schema_version` is `1`. Adding an optional field, a check or an outcome
reason keeps the version. Removing or renaming a field or a check, or
changing what one means, raises it; the harness then accepts the old
version for a stated period.

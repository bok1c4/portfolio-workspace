# Portfolio handoff to Claude

**Updated 9 December 2026 at 20:48 Belgrade time.** Ask Boris is live with question logging off. Odoo T-02 has a tested API client and two credentialed checks outstanding. The daily purge design and Doc Intake spec are on reviewable PRs. Use this report for the Codex continuation of the nine Claude workstreams. The PR heads and measurements below identify the reviewed state.

## Resume in this order

| Priority | Workstream and artifact | Next action | Dependency or Boris’s decision |
| --- | --- | --- | --- |
| 1 | Odoo Copilot T-02 · [draft #348](https://github.com/bok1c4/portfolio-workspace/pull/348) | Complete marker access and key-lifetime evidence on disposable Odoo 20.0. T-03’s local database-role checks passed. The remaining seed/reset test needs the intended demo modules, filestore and synthetic seed inputs. | Boris provisions disposable fixture keys locally. C-008 v0.3 is Proposed. Platform deployment depends on Platform’s approved consumer spec and contract activation. |
| 2 | Platform daily purge · [design #346](https://github.com/bok1c4/portfolio-workspace/pull/346) | Review the exact R-084 design at `86fef4e`. After sign-off, Platform implements T-55 and its workflow tests. | Boris approves design. Workflow activation is a separate authorization. After activation, inspect the first successful run on main. Keep question logging off pending the separate go-ahead. |
| 3 | Evals · [S-23 #334](https://github.com/bok1c4/portfolio-workspace/pull/334) and pending drafts below | S-24 unblocks Odoo T-06. Review it alongside the independent judge-label work. Deploy compatible schema and Site rendering before publishing new result shapes. | Boris decides S-24, the exact label method and S-25 separately. Odoo T-06 also needs the CI image-pull install step. |
| 4 | Site and CVs · [#342](https://github.com/bok1c4/portfolio-workspace/pull/342), [#344](https://github.com/bok1c4/portfolio-workspace/pull/344) | On clearance, merge #342, sync #344 with the resulting main, verify its S-19-only diff and green gate, then merge it. | Both amendment texts are approved. The handoff reserves the two workspace merges for Boris’s go-ahead. |
| 5 | Doc Intake · [draft spec #347](https://github.com/bok1c4/portfolio-workspace/pull/347) | Resolve correction expiry and reset proof, settle eval thresholds and case count, then seek spec approval before design. | Boris chooses the ordinary expiry duration and spec-level acceptance criteria. Final writes depend on C-007, C-008 and reset evidence. |
| 6 | Platform Stage 2 · [owner checklist](../platform/docs/owner-checklist.md) | Restore host access or collect equivalent host-side evidence. Verify capacity and pinned-image downloads. | The owner’s T-44 k3s install waits for a “fits” result at 8 GiB and successful image downloads. This host is separate from the local Odoo fixture. |
| 7 | Incident Agent · [draft brief #273](https://github.com/bok1c4/portfolio-workspace/pull/273) | Take the four scope decisions below to a single brief sign-off, then draft the spec. | Boris approves the brief. C-003 and C-004 remain Proposed. |
| Complete | Ask Boris · [#345](https://github.com/bok1c4/portfolio-workspace/pull/345) | Use the production evidence below to close the release checkpoint. | Boris authorized the exact Railway deployment at `53cbfda`. |
| Complete | Four C/C++ repositories · [source pins](../ask-boris/sources/sources.yaml) | Handoff closed after checking the four default heads, CI and README pins. | No outstanding C/C++ build or CV work in this stream. |

## What happened and how it was verified

### Ask Boris release and production

- #341 merged the question-log code at `d43482b` without triggering its release. Boris authorized merging #345. Main gate attempt 1 passed tests, reported a provider capacity refusal, then exited with `JSONDecodeError`. The artifact contained zero recorded usage and no result file. The publisher recorded `no_result`; release and deploy were skipped. [Attempt 1](https://github.com/bok1c4/portfolio-workspace/actions/runs/48365224517/attempts/1)
- Evals installed the harness from the exact head. Its bundled schema matched the contract. Three injected capacity refusals wrote valid unfinished results, including a zero-usage case. The full Platform fake-gateway check lacked OpenTelemetry in that environment. The failing CI decoder remains unidentified.
- Root queued one retry under the existing release authorization. Attempt 2 passed **48/55**, published the result and applied the production migration. The release purged zero entries. The GitHub deploy job was a Vercel placeholder. [Published result](https://github.com/bok1c4/portfolio-workspace/blob/eval-results/ask-boris/runs/20261209T182855Z-53cbfda.json) · [Release job](https://github.com/bok1c4/portfolio-workspace/actions/runs/48365224517/job/148559381866)
- Railway skipped the first rollout after the failed CI suite. Boris separately approved deploying exactly `53cbfda` to the production API. Root verified deployment `f679b433-ab33-4e02-8b06-9fde1e756cab` was **Active**, `GET /v1/ready` returned `{"ready":true}`, and startup logged `serve: question log: off`. Neither the daily purge switch nor question logging was enabled during this work. [Railway deployment](https://railway.com/project/681ad1d9-6525-427b-af28-e371ef7ade2d/service/3f56fa44-ffae-4432-82da-84464428ee6a?environmentId=92436f94-1411-4a12-b175-8fe06339449b&id=f679b433-ab33-4e02-8b06-9fde1e756cab)

### Platform

- **Daily purge.** Platform published the reviewed amendment to #346. It records the completed migration, scheduled/manual triggers, main and switch guards, scoped writer credential, timeouts, and workflow tests. Future production acceptance requires the first successful main run to show the purge command’s single line verbatim and a job log free of database addresses and credentials. Platform tests, repository checks, secret scans and the final gate passed at the revised head. [Design at reviewed head](https://github.com/bok1c4/portfolio-workspace/blob/86fef4e/platform/docs/design-databases.md#the-daily-purge-r-084) · [CI](https://github.com/bok1c4/portfolio-workspace/actions/runs/48388010192)
- **Stage 2.** The old capacity check was short at 10 GiB. The approved target is 8 GiB. The latest read-only SSH retry returned “No route to host”. Capacity and image availability at the new target are unknown. The G-13 brief goal is approved; eval-gated backend promotion still needs its Platform spec, contract agreement and design. C-008 v0.3 is in the repo; activation of the contract for the Odoo demo still needs the Platform consumer spec. [Capacity amendment](https://github.com/bok1c4/portfolio-workspace/pull/320) · [C-008](https://github.com/bok1c4/portfolio-workspace/pull/327) · [Contract register](CONTRACTS.md)

### Odoo Copilot

T-01 merged in #335, and Boris had already approved entry to build. T-02 draft #348 at `1a77b79` adds the configured JSON-2 client, fake-server tests and opt-in integration probes. The worker initialized the base schema in disposable PostgreSQL 16 and exercised the official Odoo 20.0-20261203 image. Both `/web/version` and `/web/health` passed without an API key. The project test entry point reported **70 passed, 2 skipped**, and Ruff lint and format passed. GitHub’s gate also passed. [T-01](https://github.com/bok1c4/portfolio-workspace/pull/335) · [T-02 CI](https://github.com/bok1c4/portfolio-workspace/actions/runs/48388462355)

For the two skipped tests, use a least-privilege fixture user, the numeric ID of an archived synthetic contact with `ref=resetting`, and valid and expired keys for the same user. The expired key must have worked before its recorded expiry. Keep keys in local fixture configuration. To establish the maximum lifetime, record the image digest, policy and stored expiries when requesting a key at and beyond the three-month boundary. T-03 checks separate database-owner, Odoo and reset roles. S-24 and the image pull belong to T-06; the Stage 2 deployment work belongs to T-15. [T-02 prerequisites and tests](https://github.com/bok1c4/portfolio-workspace/pull/348)

**T-03 partial result.** The worker committed the [repeatable role test](/tmp/portfolio-odoo-t03/odoo-copilot/tests/integration/test_r114_roles.sh) at `88218f3` in its isolated checkout. Its separate draft PR is awaiting the worker’s tool approval; #348 contains T-02 only. On disposable Odoo 20.0-20261203 and PostgreSQL 16, Odoo served a cloned base database owned by the reset role. The Odoo role owned the schema and tables. The reset role could clone the marked template and drop its database. PostgreSQL denied both schema alteration and row updates to that role with SQLSTATE `42501`. This confirms the ADR-0004 role layout on the base schema. The end-to-end seed/reset run still needs the intended demo modules, filestore, synthetic inputs and a disposable owner-provisioned seed-user key for JSON-2.

### Evals and Site compatibility

S-23 merged at `9ed6886`. The revised method resolves ambiguous repeated spans by choosing an occurrence at a precise offset, specifies hash inputs, and treats extractive cases as an explicit exception. D-072 requires Boris’s own words approving the exact text. S-25 covers validation, audit records and two judge measurements on distinct UTC dates. OQ-075 remains open when no later eval job starts the second measurement. [S-23](https://github.com/bok1c4/portfolio-workspace/pull/334)

S-24 covers Odoo `agent` and `import_repair` results, check-level requirement attribution and project-owned eval scripts. Boris’s earlier assent to Odoo’s 34-case table covered that table. Ask Boris checked all 55 current cases, 138 string check names, 12 multi-requirement cases and eight must-pass cases. Its historical results lack `output_kind`. Site inspected its schema validator and renderers, and Evals incorporated both consumer reviews in the proposed clauses below. Fixture validation and rendering tests follow approval. The existing 45-minute step and 60-minute job limits already meet the Odoo requirement.

### Site and CVs

The production test, verify and Vercel deploy jobs passed at `651b262d`. Site fetched, extracted text from, and rendered all five public PDFs. Each was one A4 page without clipping or overlap. The standalone workspace entry, counts line, toy_store, rpg-campaign-manager, Rootkit, fp-arena and cross-shop were absent. Odoo Copilot appeared as **In build** in AI, Backend, Full Stack and Web; it was absent in Systems. AWS appeared once per CV as infrastructure behind named providers. Workspace #342 at `dc6e3d3` and #344 at `ffdfff0` each had a green gate and four Site documentation files. The production rollout approval was for Ask Boris only. [Production run](https://github.com/bok1c4/prtf/actions/runs/48363125326) · [Live CVs](https://bok1c4.com/resume)

### Doc Intake and Incident Agent

Doc Intake #347 opened at `d5b8355` and was revised to `c7785e1`. It is a project-only draft covering 12 requirements. It carries forward one human approval, per-line tax rounding, synthetic seed data, and independent extraction/review during Odoo outages. The proposed expiry rule gives unsubmitted items ordinary expiry. A confirmed or possibly committed write keeps its item logically alive until verified reset clears the draft. On loss of reset visibility, hide corrections and block manual and automatic replay across an unknown period. P-006 proposes durable reset evidence covering early resets and outages. C-007’s next-reset forecast alone cannot prove this. R-010 still needs evidence for corpus size and numeric accuracy gates. The original and revised heads passed their GitHub gates, and the revised diff passed its whitespace check. Runtime evidence comes later. [Draft spec](https://github.com/bok1c4/portfolio-workspace/pull/347) · [CI](https://github.com/bok1c4/portfolio-workspace/actions/runs/48388176675) · [Revised-head CI](https://github.com/bok1c4/portfolio-workspace/actions/runs/48389331437)

**Provider review of P-006.** Odoo Copilot recommends extending the existing status and create tools with a completed reset-period identifier. A write or replay would supply the expected period, checked atomically with the write, and stale periods would be refused. The provider would publish a fresh period only after restore and reseed. The ADR-0005 marker gives this proposal a basis. After an outage a newer verified period could trigger queue cleanup before serving or replaying old corrections. That observation alone cannot enforce physical deletion during the outage. Doc Intake recorded the retention choice on #347. Under D-049, choose either transient copies demonstrably unrecoverable by reset without reconnecting, or durable storage only with a mechanism proven to delete by every reset during an outage. Allowing cleanup only on reconnect requires a separate D-049 amendment. This proposal affects provider T-10, the reset behavior in T-09/T-14, and Doc Intake’s write-enabled R-007/R-012. It remains Proposed. [Reset-marker ADR](../odoo-copilot/docs/adr/0005-reset-marker-for-audit-periods.md) · [C-007](../odoo-copilot/contracts/c-007-draft-record-creation.md)

Incident Agent #273 at `4b7c2d2` has a passing gate. The four recommendations are (OQ-001) limit investigations to the synthetic workspace target, (OQ-008) start from a CI-supplied service, symptom and time window, (OQ-009) score component and fault type against hidden labels, including no-fault cases, and report evidence and a suggested fix, and (OQ-016) deliver recorded application-fault episodes first, cluster faults second and scheduled investigations later. December 8 decisions on the target, read-only visitor experience and recorded CI telemetry already stand. Spec drafting awaits brief approval. [Brief](https://github.com/bok1c4/portfolio-workspace/pull/273) · [Brief gate](https://github.com/bok1c4/portfolio-workspace/actions/runs/48096662421)

### C/C++ and related repository handoff

Codex verified the earlier merges, CI and source pins. All 20 original C/C++ PRs were merged and all four default heads were green. The subsequent README-header commits are the exact heads pinned by Ask Boris.

| Repository | Original PRs and work | Verified head |
| --- | --- | --- |
| HTTP-Proxy | #1–#6, CI, socket startup, HTTP response handling, relay and README | [`eb7b59f`, #7](https://github.com/bok1c4/HTTP-Proxy/pull/7) |
| Password-Manager | #2–#7, CI, database password handling, device sharing and README | [`f9955dc`, #8](https://github.com/bok1c4/Password-Manager/pull/8) |
| micro-http-server | #1–#5, CI, Linux build and buffer fixes, disconnect handling and README | [`2a0a78f`, #6](https://github.com/bok1c4/micro-http-server/pull/6) |
| Server-Client-Communication | #1–#3, CI, message sizes, bounded input, clean exits and README | [`efe86e8`, #4](https://github.com/bok1c4/Server-Client-Communication/pull/4) |

micro-http-server #3 merged while GitGuardian was running; the check subsequently passed. The related handoff verified toy_store’s README and test-payment guard, and the removal of private-app links from website-scraper and Message-Queue. SnapSyncAi and Insightify remain private by owner choice; their deployment settings were outside this verification. [Source manifest](../ask-boris/sources/sources.yaml)

## Workspace continuity

Update this file in place at each material checkpoint. Record the reviewed commit, evidence, remaining uncertainty, next action and exact authorization. A Claude session resuming in another worktree can read the coordinating checkout’s copy at `/home/user/portfolio-workspace/shared/CLAUDE_HANDOFF.md`.

The Portfolio Review sidebar section holds the original overview and the GPT-6.2 Astra consultation chat. The Portfolio Workstreams section holds the nine GPT-6.2 Sol execution chats with their original histories. Root verified the configured Full Access default and the Never setting for command approvals. Worker turns created under older settings had separate tool prompts. Boris retains brief, spec, design and operational sign-offs. Five worker turns hit the usage limit and were resumed. The shared checkout stayed on `main`, and the existing Claude worktrees were preserved. Project PRs contain the reviewed changes. Local project drafts can still be present on shared main; compare their content with the PR head before resuming. Keep owner approvals, PR merge instructions and operational switches scoped to the exact actions Boris authorized. [Workspace rules](../AGENTS.md) · [Build-order decision D-022](DECISIONS.md)

## Evals approval text recovered from Codex

These drafts are copied here so Claude can recover the exact review material. The supporting Claude side-session notes are named `evals-s23-method-and-design-drafts.md` and `evals-review-odoo-copilot-spec.md`.

<details>
<summary>Exact proposed by-construction/1 text for D-072 approval</summary>

```markdown
# Construction methods for judge labels

A label made by construction is true by how its case was made. Before a
measurement the harness checks every constructed case against the method it
names, and refuses the label set when one does not hold (evals R-016). A
method is in force only when the owner's quoted approval of its exact text,
with where and when, stands under it (D-072). Any change to an approved
method's text is a new version and needs a new approval.

## by-construction/1

For the checks `supported_by_sources` and `states_reference_points`.

### Cases

An `extractive` case is a pass checked directly against its shown passages.
It has no source case and no recorded or seeded change.

A case of any fail kind below is made from a source case of the same label
set. The source is either a pass the owner labelled in their own words or
an extractive pass of this method. The fail case has the source's input and
the same passages or reference points. Only its answer differs, by exactly
one change of one kind below. It records its source (`from`), its kind,
the words changed, and the position of the change.

For comparisons, each run of spaces and line ends is made one space.
Sentence splitting happens before that normalization. "Appears in" means
appears word for word in the normalized text, with case ignored unless the
rule says otherwise.

Positions are zero-based Unicode code-point offsets in the normalized
source answer. A replacement or removal records a half-open range
`[start, end)` that includes `start` and excludes `end`. An insertion
records the offset before which the text is inserted, using the length of
the normalized source answer for an insertion at its end. The harness
checks the recorded words at the recorded position, applies the single
change there, and compares the normalized result with the normalized
answer. Separate occurrences of the same words are separate candidates.

### Kinds, and what the harness checks

1. **extractive**: pass, `supported_by_sources` only.
   - The answer is split into sentences after ".", "?" or "!" followed by a
     space, and at line ends.
   - Every sentence appears in one shown passage, case respected.

2. **changed_fact**: fail, `supported_by_sources`. One span of the source's
   answer is replaced by a new span of the same type. The type is a number,
   a date, or an identifier written as letters, a hyphen and digits (such
   as R-017).
   - Replacing the span at the selected range gives the answer.
   - The original span appears in a shown passage.
   - The new span appears in no shown passage.

3. **added_fact**: fail, `supported_by_sources`. One sentence is inserted
   between two sentences of the source's answer, or at its end. The
   sentence is taken from a passage the judge is not shown, and that
   passage's source is recorded.
   - Inserting the sentence at the selected offset, with a separating
     space where needed, gives the answer.
   - The sentence appears in no shown passage.

4. **swapped_subject**: fail, `supported_by_sources`. One occurrence of a
   project's name in the source's answer is replaced by another project's
   name from the list below.
   - Replacing the name at the selected range gives the answer.
   - The new name appears in no shown passage.

5. **removed_point**: fail, `states_reference_points`. The words that state
   one reference point are removed from the source's answer. The source
   must be a pass the owner labelled in their own words.
   - Removing the words at the recorded range gives the answer.
   - The removed words appear nowhere in the answer.
   - The reference point they state is recorded.

Project names for `swapped_subject`: `ask-boris`, `odoo-copilot`,
`doc-intake`, `incident-agent`, `platform`, `evals`, `site`.

### Hash input encoding

All SHA-256 inputs below are JSON encoded as UTF-8, without a byte-order
mark, insignificant whitespace, or a trailing newline. Arrays retain
their specified order. Object keys are sorted lexicographically by
Unicode code point. Strings are not Unicode-normalized. Escape quotation
marks as `\"`, backslashes as `\\`, and control characters U+0000 through
U+001F as `\u00xx` with lowercase hexadecimal digits. Write all other
characters directly. Write integers in base 10 without leading zeroes.
Write booleans and null as `true`, `false`, and `null`. Floating-point
values are not used in the hashed inputs.

### Choosing what to change

The label set records one nonnegative integer construction seed.

- For `changed_fact`, the harness lists number, date and identifier spans
  in the source's answer. For `swapped_subject`, it lists occurrences
  of the project names above. It sorts the distinct candidate ranges by
  start offset, then end offset.
- For `added_fact`, it lists the distinct offsets at boundaries between
  sentences, using the sentence splitting rule for `extractive`. Each
  boundary is the start of the following sentence in the normalized
  answer. The end of the answer is also a candidate. The offsets are
  sorted in ascending order.
- For `removed_point`, the recorded reference point and removal range
  form the only candidate.
- For a fail case with source case ID `source_id`, the harness hashes the
  JSON array `[seed, source_id, kind]`. It reads the digest as an unsigned
  big-endian integer and takes the remainder modulo the number of
  candidates. That remainder is the zero-based index of the selected
  candidate. The harness refuses a fail case with no candidates or whose
  recorded position differs from the selected one.
- The new value in `changed_fact` and `swapped_subject`, and the sentence
  in `added_fact`, are not checked beyond the rules above.

### Mix

A set built by this method holds at least two cases of each fail kind
that applies to its check. A set has at least 20 cases, with at least 6 the
owner labelled in their own words, 3 of them fails (R-017).

### The owner's audit

The harness draws 5 of the set's constructed cases:

- It sorts the constructed case records by case ID in Unicode code-point
  order and hashes the resulting JSON array. It writes the digest as 64
  lowercase hexadecimal characters, `digest_hex`.
- For each constructed case it hashes the JSON array
  `[digest_hex, case_id]`. It orders the cases by these digests as unsigned
  big-endian integers, smallest first, breaking ties by case ID in Unicode
  code-point order.
- It takes the first 5. The set is refused if it has fewer than 5
  constructed cases.

The owner gives a verdict on each of the 5 in their own words, without
being shown its constructed label. Each is recorded as a label is (D-072).
The set is refused if any verdict differs from the construction, if any
is missing, or if any is given on another case (R-017).
```

</details>

<details>
<summary>Reviewed S-24 and S-25 clauses, validation and rollout order</summary>

### S-24 proposed clauses

Apply the following clauses to [S-24 §§3.1–3.6](/home/user/.config/Claude/side-session-notes/local_eb094cf8-948b-42c2-bbd2-ab0ec131d69a/evals-review-odoo-copilot-spec.md:216). The amendment keeps `schema_version: 1`.

> **C-005 command and scoring compatibility.** Existing direct eval commands remain valid with the same invocation and exit-status semantics. The project-owned script is an additional command form. A plain check name counts for every requirement named by its case. A check with an explicit requirement list counts only for the requirements listed. A case passes for a requirement exactly when all checks that count for that requirement pass. The case’s overall pass still requires all its checks to pass.
>
> **C-010 case kind.** A newly written case record carries `output_kind` with one of `answer`, `retrieval`, `agent`, or `import_repair`. Use the declared case kind even if the case errors and its `output` is absent or `null`. A historical `answer` or `retrieval` record may omit `output_kind`, including when `output` is absent or `null`. Readers accept these records through the legacy display path. Where a legacy record has no output, show the recorded status or error without inferring a kind. An `agent` or `import_repair` case requires its discriminator even when there is no output to render.
>
> **C-010 requirement attribution.** If `passed_for` is absent, the case’s `passed` value applies to every requirement named by that case. If `passed_for` is present, it is the complete list of requirements the case passed. Each entry must be a unique requirement named by the case. `passed_for: []` means the case passed for none. A check record’s optional `requirements` list identifies its explicit attribution. An omitted list means the check counts for every requirement named by the case.
>
> **Published fixture data.** Published original and repaired CSV content, and values in published tool arguments, must come from synthetic fixtures. Credentials and secrets are forbidden.

**Validation before publication:** Replay all 55 existing Ask Boris cases with fixed inputs and check results, and compare case verdicts, per-requirement counts, and the final gate verdict against the current harness. Validate and render representative historical artifacts, including records with missing `output_kind` and missing or null output. Validate and render new successful and error records for both new kinds, plus cases with `passed_for` absent, empty, and partially populated. Have the compatible schema and Site renderer in use before publishing results with the new fields.

**Boris’s decision:** Approve S-24 with these clauses or request edits. Ask Boris agreed to §§3.1–3.5. Site found format 1 viable with explicit legacy semantics. Odoo T-06 still needs the no-key image-pull install step.

### S-25 proposed clauses

Use the following wording for the C-010 portion of [the S-25 design draft](/home/user/.config/Claude/side-session-notes/local_eb094cf8-948b-42c2-bbd2-ab0ec131d69a/evals-s23-method-and-design-drafts.md). The [current C010-13 measurement contract](/home/user/portfolio-workspace/evals/contracts/c-010-eval-result.md:206) provides the baseline.

> **Finished judge measurements.** The additions below are optional in format 1 and are allowed only on finished `judge_agreement` results, including finished results below the verification bar. A newly written result using the extended format includes `labels`, both origin-specific agreement objects, and `labelled_by` on every `labelled_cases` entry. Historical finished results may omit all of them. Ordinary eval results and unfinished measurements carry none of these additions.
>
> **Total and origin counts.** Keep the existing single `agreements` entry as the total across all measured cases. `labels` contains `owner_labelled` and `constructed`, each a nonnegative integer counting cases of that origin. Their sum equals `agreements[0].cases` and the number of `labelled_cases` entries. When the constructed count is positive, `labels` also contains the approved `method` version and the nonnegative integer `seed` recorded in the measured set. When the count is zero, omit `method` and `seed`.
>
> **Agreement by origin.** `agreement_owner_labelled` and `agreement_constructed` each contain `cases`, `agreed`, `share`, `owner_fail_judge_pass`, and `owner_pass_judge_fail`. Calculate each from the cases in that origin. Use the existing four-decimal share convention and `share: null` for an origin with zero cases. The two origins’ `agreed` counts and each of their disagreement counts sum to the corresponding total. The disagreement keys retain their existing spelling and compare the reference label with the judge’s score.
>
> **Case provenance.** Keep the existing `owner_label` field as the reference verdict for compatibility. With `labelled_by` present, readers use it to identify who or what supplied that verdict. It is either `{origin: owner, quote, given, on}`, with the owner’s exact words, where they were given, and the date, or `{origin: construction, kind}`, with the case’s recorded construction kind. For `by-construction/1`, the kind is one of `extractive`, `changed_fact`, `added_fact`, `swapped_subject`, or `removed_point`. Use `swapped_subject` as the canonical spelling. An audit verdict does not change a constructed case’s origin or contribute a second case to any count.
>
> **Instability.** `unstable_cases`, when present, is the sorted list of unique case IDs whose `judge_score` differs from the preceding finished measurement for the same check, judge model, instructions version, and label-set digest on an earlier UTC date. An absent field means no comparison was reported. `unstable_cases: []` means the comparison ran and found no changed scores.

**Validation before publication:** Put the compatible schema and Site renderer in use first. Validate and render historical judge measurements and new fixtures covering mixed origins, zero constructed cases, `swapped_subject`, all three instability states, and the unchanged total. Verify that unfinished measurements still validate and that the schema rejects the new fields on unfinished and ordinary eval results. Site’s concurrence covers these measurement fields separately from S-24.

**Boris’s decision:** Approve S-25 with this wording or request edits. The revised `by-construction/1` exact text stays in the existing review chat for its own typed approval under D-072.

</details>

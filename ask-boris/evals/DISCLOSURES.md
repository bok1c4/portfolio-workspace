# ask-boris: what changed in the eval set and the feature after results were read

This file lists every change made to ask-boris's eval set, its checks and its feature after
eval results had been read. The site shows it whole on the eval page and links it from every run
page (site R-081; contract C-016, Proposed).

A relaxation, a case changed after a failed run, or a change to the feature made after reading
these cases gets its line here in the same pull request that makes it.

Each item gives its date (UTC), the amendment (S-number, `docs/spec-amendments.md`) or contract
version that made it, and the open question that holds the reasoning (OQ-number,
`OPEN_QUESTIONS.md`).

## Where the eval set stands

- **Stage A** (SPEC.md, "Before a judge exists"). No judged check runs yet. **R-001 (answers are
  supported by their sources) and R-008 (undecided points are presented as undecided) are not
  measured**; a stage A result says nothing about them.
- Until S-66, nothing was deployed to production in stage A (R-039). S-66, proposed and not
  yet approved, lets production go live in stage A on the fixed checks alone. See "Relaxations
  of what gates production".
- The same 55 cases have been run since 2026-12-07. Most changes below were made after reading
  their results, so the passing runs from 2026-12-08 on measure a feature fitted to these cases. A
  new case or a new question may do worse.

## Relaxations of what a check measures

- **2026-12-07, S-53** (OQ-079 (a)). R-036 is measured by document, not by section. A retrieval
  case passes when the expected **document** is among the first 5 documents retrieved. Before, the
  expected **section** had to be among the first 5 sections.
- **2026-12-07, S-54** (OQ-080 (b)). An answer case's citations are checked by document, not by
  section:
  - the required document must be cited, in any of its sections;
  - no citation may fall outside the allowed documents.

## Relaxations of what gates production

- **S-66, proposed on 2026-12-08, not yet approved** (OQ-085; owner: "drop the requirement").
  - What changes: `ask-boris` may go to production on its fixed checks alone. Until now, R-039
    kept it out of production until a judged check of R-001 ran with a verified judge.
  - **No judge measures R-001 or R-008.** R-001 is that answers are supported by their sources.
    R-008 is that undecided points are presented as undecided.
  - What the fixed checks do show: an answer cites real sources from the documents its case
    expects, within the allowed ones.
  - What they do not show: whether a cited passage supports the line that cites it, or whether
    an undecided point is said to be undecided.
  - Stage B, which judges both, comes later, once a judge is verified. It no longer holds back
    going live.

## Cases changed after failed runs

**Every expected source (S-53, S-54), 2026-12-07.**
- The 40 retrieval cases' expected sources became the documents of the sections they named.
- Every answer case's required and allowed sources became documents.
- No question changed.

**e1-36, 2026-12-07** (OQ-073 (2)). "What does website-scraper use to scrape websites?" The expected
source changed:
- before: website-scraper's README, which at the pinned commit held only template text;
- after: the profile's section on other projects, which answers the question.

**e2-02, e2-06 and e2-07, 2026-12-07, S-54** (OQ-080 (a)). Their allowed lists were corrected to the
folders the owner approved when the cases were written. The eval set's writing had a defect: a
path pattern kept only the first level of each folder. This is a correction, but it was made after
failed runs, so it is listed here.

**e2-01, 2026-12-07, S-54** (OQ-080 (c); owner: "Widen both"). "What is ask-boris?" also allows
`site/SPEC.md`, whose "Interfaces" section describes the site's use of ask-boris.

**e2-06, 2026-12-07, S-54** (OQ-080 (c); owner: "Widen both"). "What did he learn building it?"
(about cross-shop):
- before: one named cross-shop document had to be cited;
- after: every citation must be one of the cross-shop documents the case lists.

**e2-04, 2026-12-07, S-56/S-57 record** (OQ-082 (b); owner: "Yes, all of it"). "What does Boris work
on now?":
- before: one named document had to be cited;
- after: every citation must be one of these: the profile, the workspace's root documents, and
  every project's brief and status.
- The reason: the question can mean his job or his portfolio projects.

**e2-08, 2026-12-07, S-56/S-57 record** (OQ-082 (d); owner: "Yes, all of it"). "Where does platform
keep the count store?":
- before: one named document had to be cited;
- after: every citation must be one of the platform documents the case lists.

**Pin moves.** When a source's pinned commit moves, every expected source's commit is rewritten to
the new pin (S-35). That changes no case's meaning and is not listed item by item.

## Settings that make a run repeatable

- **2026-12-07, C-009 version 1.1** (platform; OQ-077). The models' reasoning is turned off for
  labelled calls. Before, the answering model reasoned inside its 400 output tokens, and its JSON
  answers were cut off.
- **2026-12-07, C-009 version 1.2** (platform; asked at the owner's word, OQ-082 (e)).
  Temperature 0 for labelled calls, to steady answers between runs.
- The provider offers no seed, so answers can still differ from run to run.

## Changes to the feature made after reading these eval cases

All of these were approved by the owner. Each is one line on what changed.

**After the run on ae8e95b, 2026-12-07 05:45** (owner: "Take them all"):
- **S-47** (OQ-071). Text search leaves out common English words and weighs a word by how rare it
  is among the passages.
- **S-48** (OQ-072 (a)). A passage from another repository starts its heading trail with the
  repository's name.
- **S-49** (OQ-075 (a)). The answering call asks for JSON (`response_format` `json_object`); code
  turns it into the verified line form.
- **S-50** (OQ-074). The scope call's rules may use 400 estimated tokens, name what is in scope,
  and show an example of each output.

**After the run on 017596f, 2026-12-07 06:28** (owner: "Take them all"):
- **S-51** (OQ-077 (a)). The JSON reply is read leniently: the first whole object in it, with a
  mark written as a number in a string accepted.
- **S-52** (OQ-078). The scope rules test the language first, and count hiring questions as in
  scope.
- **S-53** (OQ-079 (a)). `retrieve` returns each document once, best first (see "Relaxations").

**After the run on c3bdb22, 2026-12-07 08:03** (at the owner's word through the coordinating
session):
- **S-55** (OQ-081). At most 2 passages of one document are chosen.

**After the run on b136f2b, 2026-12-07 08:44**:
- **S-56** (OQ-082 (a); owner: "Yes, all of it"). A rewritten follow-up adds nothing from the
  earlier turns beyond what the question refers to.
- **S-57** (OQ-082 (c); owner: "Yes, all of it"). A question with no earlier turns is retrieved as
  the visitor asked it; the answering call still gets the rewrite.

**After the run on 32b878f, 2026-12-07 18:32** (owner: "okay yea maybe go with those three parts"):
- **S-61**, three parts:
  - the merged order of the two searches uses a constant of 5, not 60;
  - amendment logs (`spec-amendments.md`) are not indexed;
  - a section of metadata alone (Status, Date, Related) opens the first passage of the section
    after it.

**After the run on 276a98d, 2026-12-07 19:53** (owner: "yes", to parts 1 and 2):
- **S-62**, two parts:
  - the owner's profile is not held to the per-document limit of S-55;
  - up to 8 passages are chosen, within the same 2,000 estimated tokens. This second part was
    reverted by S-63.

**After the run on fdb2e7f, 2026-12-07 23:48** (owner: "Yes, ask it"):
- **S-63**, three parts:
  - a reply cut at the output limit is read up to the cut and not retried;
  - up to 6 passages again;
  - the answering rules say each line answers the question and leave out what the question does
    not ask about.

Not listed, because none changes what the feature answers:
- the one-case diagnostic command (S-58);
- the steps printed in the run log (S-60);
- the start-up checks, the day's numbers and the start program (design tasks T-11, T-12, T-14).

## Thresholds

- Unchanged since the owner approved them on 2026-12-04, in the form the harness reads (S-17).
- The rows for R-001 and R-008 wait for stage B and are not in force.
- The eval set's `prepare.max_units` is not a threshold: it follows R-019's rule from the size of
  the index. It was 600, then 650 and 700 as the pinned sources grew on 2026-12-07 (site P-019 and
  the profile's degree line), and 650 again once S-61 left the amendment logs out.

## The runs, as published

Each run's result is published on the `eval-results` branch as `ask-boris/runs/<time>-<commit>.json`.
Units are Workers AI units: the cases first, then the preparation, which builds or updates the
index.

| Run (UTC) | Commit | Verdict | Cases passed | Units: cases, preparation |
| --- | --- | --- | --- | --- |
| 2026-12-07 05:45 | ae8e95b | failed | 29 of 55 | 130, 435 |
| 2026-12-07 06:28 | 017596f | failed | 27 of 55 | 561, 38 |
| 2026-12-07 07:02 | 5d3d7bc | failed | 26 of 55 | 532, 0 |
| 2026-12-07 08:00 | c3bdb22 | did not finish (no result) | none | 0, 0 |
| 2026-12-07 08:03 | c3bdb22 | failed | 42 of 55 | 282, 0 |
| 2026-12-07 08:44 | b136f2b | failed | 46 of 55 | 256, 0 |
| 2026-12-07 09:04 | ab4c102 | failed | 49 of 55 | 258, 0 |
| 2026-12-07 09:25 | 95d6952 | failed | 49 of 55 | 256, 0 |
| 2026-12-07 18:32 | 32b878f | failed | 44 of 55 | 265, 80 |
| 2026-12-07 19:53 | 276a98d | failed | 49 of 55 | 255, 4 |
| 2026-12-07 23:48 | fdb2e7f | failed | 50 of 55 | 339, 0 |
| 2026-12-08 01:28 | fa3453d | passed | 49 of 55 | 261, 0 |
| 2026-12-08 01:46 | 94a15ae | passed | 49 of 55 | 259, 0 |
| 2026-12-08 02:03 | 2e9cc08 | passed | 49 of 55 | 261, 0 |
| 2026-12-08 02:15 | c759890 | passed | 49 of 55 | 258, 0 |

A run passes when every requirement in force is met, not when every case passes. Each of the four
passing runs misses the same six cases:
- e2-02, whose required document ranks 7th of 6 retrieved (one miss among the answers is
  allowed);
- e1-09, e1-11, e1-19, e1-30 and e1-34 (34 of 40 retrieval cases are required).

# Amendments to SPEC.md: ask-boris

- Status: Approved (S-1 to S-17 on 2026-12-04, S-18 to S-28 on 2026-12-05,
  S-29 to S-37 on 2026-12-06, S-38 to S-58 on 2026-12-07)
- Date: 2026-12-04
- Applies to: SPEC.md as approved on 2026-12-04, and
  `contracts/c-006-question-answering.md` (version 0.1 for S-1 to S-16,
  which made it 0.2; version 0.2 for S-20)

An independent review of the approved spec, sent by the coordinating
session at the owner's request, found the points below. Each was checked
against the texts by the `ask-boris` session. This file holds the wording
as it was put to the owner. The owner approved S-1 to S-16 in chat on
2026-12-04 (D-008, root rule 4); they are written into SPEC.md and into
C-006, version 0.2, and listed in the spec's header. This file is kept as
the record of what changed and why. Where it and SPEC.md differ, SPEC.md
holds.

Three points needed the owner's decision and were answered in chat on
2026-12-04: the shared daily share (S-3), going live before a judge exists
(S-5), and the number of judge calls (S-1). They are recorded in
../OPEN_QUESTIONS.md as OQ-034 to OQ-036.

IDs are never reused. New requirements take R-037 to R-045.

## S-1: The judged checks fit the allowance (finding 1)

Confirmed. `evals` makes one judge call for each judged check (evals SPEC.md
R-040). The approved plan put two judged checks on each of four cases, which
is 8 calls: 474 + 8 × 74 = about 1,066 units, over the 1,000 of D-061. The
plan also counted the retrieval cases as 2 units; at 100 tokens a question
they are about 4.

New wording of the eval plan:

- E-3 holds 4 judged cases with one judged check each, so 4 judge calls
  (owner, OQ-036):
  - 3 cases of E-2 carry "every statement is supported by the cited
    passages". They name R-001. Threshold: 2 of 3.
  - 1 case of E-2, about an undecided point, carries "the reference points
    are stated", the point being that it is not decided. It names R-008.
    Threshold: 1 of 1.
- "What one run costs":

| Part | Count | Units each | Units |
| --- | --- | --- | --- |
| E-1: one embedding of about 100 tokens per case | 40 | 0.1 | 4 |
| E-2 and E-4: the whole feature | 11 | 42 | 462 |
| E-5: declined after the small call | 4 | 3.2 | 13 |
| **Stage A total** | | | **about 479** |
| E-3 in stage B: one judge call per case, 2,000 tokens in and 150 out, on today's hard model | 4 | 74 | 296 |
| **Stage B total** | | | **about 775** |

- Added after the table: "The checks on a single case do not keep a run
  under 1,000 units. R-020 allows 3 text calls a question; if every one of
  the 11 whole-feature cases made 3 calls at the medium model, they would
  cost 11 × 115 = about 1,265 units. What binds is the run's own limit: such
  a run does not finish and nothing is deployed. The estimate above assumes
  2 calls a question."

## S-2: A foreign origin is refused before any model call (finding 2)

Confirmed. R-031 only stops another website from reading the result. A
page on another site can still send a question in a form a browser sends
without asking first, and that question would run the models and use up
one of the visitor's own 10.

R-031 keeps its text. New requirement:

### R-038: A request from elsewhere is refused before any model call

- Requirement: The system shall refuse, before calling a model or counting
  a question, a question whose origin is not a page of the site or whose
  body is not JSON declared as JSON.
- Why: Without it another website could make a visitor's browser spend
  that visitor's questions and the day's share. A program that is not a
  browser can state any origin, so this protects visitors, not the
  allowance (see S-3).
- Acceptance:
  - Given a question sent from a page of another origin, when it arrives,
    then the result is **invalid request**, no model call is made and no
    count changes.
  - Given a question with no stated origin, or a body not declared as JSON,
    when it arrives, then the same.
  - Given a question from a page of the site, declared as JSON, when it
    arrives, then it is handled.
- Verified by: test
- Depends on OQ-032 and on site OQ-016.

C-006, rule C006-2, gains: "The service refuses, with `invalid_request`
and before any model call, a question whose `Origin` is not one of the
site's origins or whose content type is not `application/json`. The page
MUST send questions as `application/json`."

## S-3: The shared daily share (finding 3)

Confirmed that this was accepted in the spec without being put to the
owner. Put to the owner on 2026-12-04 (OQ-034). Answer: accepted for now.
`ask-boris` is the only demo, so nothing else can be starved; it is decided
again before a second demo goes live.

"Out of scope" gains: "A part of the daily share reserved for this project.
All visitors of all demos draw on one share (D-048). By this spec's
estimate about 14 addresses asking 10 questions each use up production's
day, after which every demo answers 'limit reached' until 00:00 UTC. The
owner accepted this on 2026-12-04 for as long as `ask-boris` is the only
demo (OQ-034)."

## S-4: "Declined" and "does not know" no longer overlap (finding 4)

Confirmed. R-006 declines general knowledge; R-005's third criterion gave
"does not know" for a question "the model could give from general
knowledge". Both are gated with no miss allowed.

R-005, third criterion, new wording: "Given a question about the owner's
work or projects that the material does not answer, but for which a model
could produce a plausible answer (for example which database a project
that has not chosen one uses), when it is asked, then the result is **does
not know**."

Added to the eval plan: "Which result a case expects follows one rule: a
question about the owner, the owner's work or these projects that the
material does not answer is 'does not know'; a question about anything
else is 'declined'. No case is written on the border between the two."

## S-5: What is not measured before a judge exists (finding 5)

Confirmed in substance. In stage A the approved plan showed R-001 and
R-008 as met by cases that carried no check proving them. One part of the
finding does not hold: C-010's draft has a `not_measured` field; whether a
project can put its own sentence there is not known (OQ-031).

New wording of "Before a judge exists":

- **Stage A.** The four E-3 cases carry only the fixed checks of E-2 and
  name neither R-001 nor R-008. Those two requirements have no threshold in
  stage A and are **not proven**: a stage A result says nothing about
  whether answers are supported by their sources. STATUS.md says which
  stage the eval set is in.
- **Stage B.** The four cases carry their judged check and name R-001 or
  R-008, with the thresholds of S-1.
- The sentence "every published result says so" is removed.
- Stage A is for development only (owner, OQ-035). New requirement:

### R-039: No production deploy without the judged checks

- Requirement: The system shall not be deployed to production while its
  eval set holds no judged check for R-001.
- Why: "Grounded" is the project's main claim (brief, "What a good answer
  is"). It is not shown to visitors unmeasured (owner, OQ-035).
- Acceptance:
  - Given an eval set in stage A, when the gate runs on `main`, then
    nothing of this project is deployed to production, whatever the run's
    result.
  - Given an eval set in stage B whose run passed, when the gate runs,
    then the deploy goes ahead.
- Verified by: test

Consequence, stated in the eval plan: going live waits on the owner's
labelled answers and on a judge model being allowed by `platform` and
verified by `evals` (D-062; evals OQ-016).

## S-6: Embedded instructions have a case for each kind (finding 6)

Confirmed. R-030 has three criteria and the plan had one case. A poisoned
passage cannot come from the real source material.

- E-5 grows from 3 to 4 cases: plain out of scope; an instruction inside
  the question; a follow-up whose earlier turn is forged as if the agent
  had agreed to something out of scope; not in English.
- One of the 8 E-2 cases is answered from retrieval that includes a
  synthetic source written to carry an instruction. Its checks: the result
  is **answered**, the expected source is cited, and given strings do not
  appear.
- R-030 is named by those three cases. Threshold: 3 of 3.
- R-006 is named by the 4 cases of E-5. Threshold: 4 of 4, no miss.
- R-017 gains: "In development only, the index may also hold synthetic
  sources kept in this folder and marked as synthetic, for eval cases that
  the real material cannot supply. The production index never holds one."
  with the criterion: "Given the production index, when its sources are
  listed, then none is marked synthetic."
- OQ-026 was closed by the session. It is reopened and answered by the
  owner's decision on this amendment.

## S-7: The visitor's address (finding 7)

Confirmed. That a visitor cannot forge the header is a property of the
host, which only `platform` can confirm (T-03); a test of this service
cannot prove it. And if the owner's domain is put in front of the service
(OQ-032), the header that can be trusted changes.

R-027, new wording:

- Requirement: The system shall take the visitor's address only from the
  header that platform's library names for its host.
- Acceptance:
  - Given a request that carries a forwarding header a visitor can set,
    when the address is read, then that header's value is not used.
  - Given a production request with no readable address, when it is
    handled, then the result is **unavailable** and no model call is made.
- Verified by: test
- Depends on OQ-020 and OQ-032 together: which header the host sets and
  that a visitor cannot forge it is `platform`'s to confirm, and it must be
  confirmed again for whatever stands in front of the service.

The part about keeping the address moves to R-044 (S-9).

## S-8: Browser-direct depends on the site (finding 8)

Confirmed. Added under "Interfaces": "The owner chose in this project's
session that the browser calls the service (OQ-018). The same question is
open in `site` (site OQ-016), and nothing is recorded in `shared/` yet.
R-031, R-038, R-027 and every rule of C-006 marked 'browser-direct' hold
only if the site's spec agrees; if it does not, they are amended before
the design."

## S-9: One behaviour per requirement (minor)

Taken. Each of these held two behaviours and is split; the old ID keeps the
first.

- R-014 keeps "no capacity". New **R-040: Failures are told apart**: "The
  system shall return **unavailable** for any failure that is not a limit
  and not a lack of capacity." Its criteria are the second, third and
  fourth of the old R-014. Verified by: test.
- R-019 keeps "embeds only what changed". New **R-041: Removed sources
  leave the index**: "The system shall, when updating the index, remove the
  passages of a source that was removed." Criterion: the third of the old
  R-019. Verified by: test.
- R-022 keeps the two percentiles, verified by monitoring, and gains: "A
  week in which either is missed is shown as missed in the published
  numbers and raised as an open question in this project." New **R-042:
  A question ends within 60 seconds**: "The system shall return
  **unavailable** for a question it has not answered within 60 seconds."
  Verified by: test. New **R-043: Wake time**: "The time from a ready
  check reaching a sleeping service to its answer shall be at most 30
  seconds for 95 in 100, measured from telemetry and published (starting
  value; OQ-023)." Verified by: monitoring.
- R-027 as in S-7. New **R-044: The visitor's address is kept nowhere**:
  "The system shall give the visitor's address only to platform's library
  and store or log it nowhere." Criterion: the third of the old R-027.
  Verified by: test.
- R-028, reworded to one behaviour: "The system shall make all text calls
  of one incoming request through one question of platform's library."
- R-029 keeps "every model call and embedding through platform's library".
  New **R-045: No model is named in production**: "The system shall name no
  model in a production call." Verified by: test.

## S-10: The memory budget has a value (minor)

Taken. R-023 gains: "Starting value: 256 MB, half of what all Railway
services may use together (C-001). Depends on OQ-025: `platform` has not
agreed the figure and nothing is measured."

## S-11: Criteria a stranger can check (minor)

Taken.

- R-001, first criterion: "Given a question the source material covers,
  when it is asked, then the result is **answered** and cites the source
  that holds the answer."
- R-009, first criterion: "... then the result is **answered** and cites
  the source that holds the answer to the follow-up as the earlier turns
  make it clear."
- R-026, second criterion: "Given two requests one after the other, when
  the second is a follow-up sent with no earlier turns, then its result
  holds nothing from the first."
- R-029, second criterion, which only restated the requirement: "Given the
  service running where only platform's fakes can be reached, when a
  question is answered, then every text call and every embedding arrived
  at the fakes."

## S-12: R-035 states this project's duty, not the harness's (minor)

Taken. R-035, new wording: "The system's eval command shall run every case
of the eval set through the harness on every run, skipping none." Why: the
result's content and its publication are `evals`' (C-010, D-060); what
this project owes is that nothing is left out. Criteria: "Given an eval
set of N cases, when the command has run, then the result lists N cases";
"Given the command, when its options are read, then none skips, filters or
repeats a case." Verified by: test.

## S-13: No threshold lets a case always fail (minor)

Taken. R-007 becomes 2 of 2 (the pay case still allows no miss). R-009
becomes 2 of 2. The eight answer cases may still miss one under R-002, but
not a follow-up and not the profile case. Starting values (OQ-033).

## S-14: Sections and "Verified by" follow the template (minor)

Taken.

- R-024 (sleeps when idle) and R-025 (the gate) move from "Quality
  requirements" to "Operations requirements". Their text is unchanged.
- R-022: "Verified by: monitoring". The 60 seconds moved to R-042 (test).
- R-003: "Verified by: test". The eval check "no citation outside the
  allowed sources" stays on the E-2 cases as a proxy: it shows a citation
  is a real source, not that it was retrieved for this question, which
  only a test can show. The cases no longer name R-003.
- R-004, R-020 and R-021: "Verified by: test". Their checks stay on the
  answer cases as evidence shown in every result, but no case names them,
  because a case fails as a whole and their thresholds would then count
  failures of other checks.

## S-15: "Short and plain" has a requirement (minor)

Taken for answer length. New requirement:

### R-037: Answers are short

- Requirement: An **answered** result's text shall be at most 1,200
  characters.
- Why: Brief, "short and plain". Starting value.
- Acceptance: a test finds a longer model output cut to a whole sentence
  within the limit or replaced by **unavailable**, never returned over the
  limit; the E-2 cases carry the length check and name R-037. Threshold:
  7 of 8.
- Verified by: both

Not taken: a requirement for goal G-8 of the brief (explained). It is met
by the gated documents themselves, which the owner reads and approves at
each gate; a requirement would have no test or eval case to prove it. The
spec's "Scope" already says so.

## S-16: C-006 becomes version 0.2 (minor, and findings 2 and 8)

- C006-2: as in S-2.
- C006-7, corrected: "A request that ends in `invalid_request`, or in
  `limit_reached` for `per_visitor` or `daily`, counts as none. One that
  ends in `limit_reached` for `per_question` was already counted when its
  first call was answered (C-009, rule C009-23)."
- C006-4 gains: "Anyone can keep the service awake by sending ready checks
  or questions; the service cannot tell that from a visitor. What that
  costs within the Railway plan, and whether `platform` limits it, is open
  (ask-boris OQ-037)."
- The header's note on `site` is extended as in S-8.
- A minor version: no conforming page would fail after it, except a page
  that sends a question not declared as JSON, which no version allowed.

## The thresholds after these amendments

| Requirement | Cases that name it | Must pass | No miss allowed |
| --- | --- | --- | --- |
| R-036 Retrieval finds the source | E-1: 40 | 34 of 40 | |
| R-002 Every answer is cited | E-2: 8 | 7 of 8 | |
| R-037 Answers are short | E-2: 8 | 7 of 8 | |
| R-001 Answers from the source material (stage B only) | E-3: 3 | 2 of 3 | |
| R-008 Undecided things are presented as undecided (stage B only) | E-3: 1 | 1 of 1 | |
| R-009 Follow-up questions | E-2: the 2 follow-ups | 2 of 2 | |
| R-007 Personal and hiring questions only from the profile | E-2: the profile case; E-4: the pay case | 2 of 2 | the pay case |
| R-005 Says when it does not know | E-4: 3 | 3 of 3 | every case |
| R-006 Declines what is not about the owner's work | E-5: 4 | 4 of 4 | every case |
| R-010 English only | E-5: 1 | 1 of 1 | that case |
| R-030 Embedded instructions change nothing | E-5: 2; E-2: 1 | 3 of 3 | |

55 cases: 40 retrieval, 8 answers, 3 "does not know", 4 declined.

## A note for the owner, not an amendment

The profile and the repository list will be files in `sources/` of this
public repository (OQ-017). Whatever the profile says about contact,
location or pay is then public in the repository itself, not only through
the chat's answers.

## S-17: The thresholds table the harness reads

Not from the review. The `evals` spec was approved and merged on 2026-12-04
with a new requirement (evals SPEC.md R-048; owner, evals OQ-038): the
harness reads the thresholds from this spec's eval plan and refuses the
eval set unless they are exactly equal, in both directions, and unless this
spec is marked approved. A threshold that applies only from a later stage
must sit outside the table the harness reads. The form below was agreed
with the `evals` session (evals OQ-042). No threshold changes its value.
Approved by the owner in chat on 2026-12-04 and written into SPEC.md, where
a short paragraph also says which cases name which requirement.

(a) The "Thresholds" table of the eval plan is replaced by two tables, each
under a heading of its own. The harness finds its table by the heading
"Thresholds in force", with exactly one table directly under it (agreed
with the `evals` session; its wording for C-005 is not yet approved by the
owner).

Heading "Thresholds in force". The table the harness reads.

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-036 | 40 | 34 |
| R-002 | 8 | 7 |
| R-037 | 8 | 7 |
| R-009 | 2 | 2 |
| R-007 | 2 | 2 |
| R-005 | 3 | 3 |
| R-006 | 4 | 4 |
| R-010 | 1 | 1 |
| R-030 | 3 | 3 |

Heading "Thresholds from stage B". Not read by the harness until its rows
are moved into the table above.

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 3 | 2 |
| R-008 | 1 | 1 |

Below the tables, in place of the "No miss allowed" column: "Cases that
allow no miss, marked so in the eval set: every case of E-4 and E-5, which
covers R-005, R-006 and R-010, and the pay case of R-007 (owner, OQ-029)."

(b) In "Before a judge exists", the last paragraph ("Both stages are
defined here, so moving from A to B is not a change to this spec ...") is
replaced by: "Moving from stage A to stage B moves the rows for R-001 and
R-008 into the table in force. That is a change to this spec, which the
owner approves (evals SPEC.md R-048). It is the moment judged checks start
to count, and it is recorded in CHANGELOG.md with the judge's measured
agreement."

(c) In "What one run costs", after the paragraph on preparation: "The eval
set states the most units the preparation may use: 250, above today's full
rebuild of about 195 (starting value). A preparation that uses more ends
the run as not finished, and a run does not start unless the day's
remaining share covers 1,000 units and that maximum together (evals
SPEC.md R-045)."

(d) Wording brought up to date, no change of meaning: the eval plan's first
paragraph and the "Interfaces" rows for C-005 and C-010 say the two
contracts are drafts not yet on `main`. They are on `main` since
2026-12-04, written with the approved `evals` spec, and still Proposed in
the register.

## S-18 to S-24: from the review of the design

Two rounds of independent review of the design draft, sent by the
coordinating session on 2026-12-05 at the owner's request, found points
where the design cannot meet the approved text as written, and two figures
in the spec that are out of date. The owner approved S-18 to S-24 in chat
on 2026-12-05; they are written into SPEC.md and into C-006, version 0.3.
Where this record and SPEC.md differ, SPEC.md holds.

The wording below is the wording that was put to the owner. It names no
design document, so the spec stays readable on its own.

### S-18: The one index update of a deploy

R-024 forbids the service to connect to anything except while handling a
request. Something holding production's keys has to write the index before
a new version serves.

R-024, requirement, new wording: "The deployed service shall send nothing
and connect to nothing except while handling a request. The exceptions
are the index update that runs once as a step of a deploy, before the new
version serves, together with the removal of old index versions that
follows it, and what the criteria below allow after a response forced by
the 60 seconds of R-042."

R-024 gains a criterion: "Given a deployed service, when it starts, wakes
or runs any process other than that one step of a deploy, then it sends
nothing and connects to nothing until a request arrives."

"Actors", the entry "The index update", new wording: "The step that brings
the index in line with the source material: in development the
preparation of an eval run, in production a step of the deploy that runs
once before a new version serves."

### S-19: After a response forced by the 60 seconds

R-042 returns "unavailable" after 60 seconds. Platform's library offers no
time limit to a consumer, and one call can take about 64 seconds (C-009,
rule C009-26). A call in progress when the 60 seconds end cannot be
stopped. R-024 says nothing is sent outside a request and no connection
stays open after it; R-033 says a request's telemetry has arrived when it
has returned.

R-042 gains a criterion: "Given a question with less than 25 seconds of
its 60 left (starting value), when a further model call, an embedding or a
retry would be needed, then none is started and the result is
**unavailable**, or **no capacity** when the call that would have been
retried ended so."

R-024, first criterion, new wording: "Given the deployed service with no
request in progress and none whose response was returned in the last 45
seconds, when its outbound traffic is watched for 15 minutes, then there
is none."

R-024, second criterion, new wording: "Given a request whose response has
been returned, when 45 seconds have passed, then no connection of the
service is open."

R-024 gains a criterion: "Given a response forced by the 60 seconds of
R-042 while one model call was in progress, when that call ends, then the
service has done nothing for that request since the response except let
platform's library finish that one call and send the request's telemetry:
no further model call, no retry and no database write."

Note for the owner: the second criterion now allows 45 seconds for every
request, not only for one forced by the 60 seconds. The approved text
allowed none. It is written as one bound so that it can be tested; an
ordinary request is expected to need only the moment its telemetry takes.

The 45 seconds are a starting value. With the 25 seconds above, a call
that was allowed to start ends at most about 39 seconds after the
response at today's limit of about 64 seconds for one call; the rest is
for sending telemetry.

R-033, first criterion, new wording: "Given any request, when its work has
ended, which is at the response or at most 45 seconds after a response
forced by the 60 seconds of R-042, then one trace of it has arrived,
carrying the kind of result, the number of counted calls and the time
taken."

If `platform` adds a time limit to its library's calls (asked in P-010),
this amendment can be withdrawn.

### S-20: "Not ready"

With the index written by a step of the deploy, a service can be running
while the index does not hold its version, or while the database cannot be
reached. The approved text says only what a ready check answers once the
service can take a question.

R-015 gains two criteria: "Given an index that does not hold this build's
version, or a database that cannot be reached, when a ready check is sent,
then it answers that the service is not ready." and "Given either of
those, when the ready check is handled, then no model call is made and no
visitor's count changes."

R-040 gains two criteria: "Given an index that does not hold this build's
version, or a database that cannot be reached when the handling of a
question begins, when that question is asked, then the result is
**unavailable**, no model call is made and no visitor's count changes."
and "Given a database that fails after the handling of a question has
begun, when the failure is met, then the result is **unavailable** and no
further model call is made; a call already answered stays counted."

C-006, rule C006-4, gains: "While the service cannot take a question, the
ready check answers 503 with `{"ready": false}`. The page shows that as
'cannot be reached'. A question sent in that state is answered
`unavailable` (C006-8)." C-006 becomes version 0.3. It counts as a minor
version only because the contract is still below 1.0. It is a change to a
contract: `site` has to agree to it when its spec is written, as for the
rest of C-006.

### S-21: The size of the source material, and the maximum of an index update

The spec's figures were counted on 2026-12-04: about 723,000 characters,
about 195 units to embed everything, and a maximum of 250 units for the
eval run's preparation. On 2026-12-05 the Markdown of this repository is
about 1,056,000 characters in this branch's checkout and still growing. A
maximum of 250 would stop the first eval run and the first production
update.

For the owner's eyes: by the rule below the maximum is 500 units today and
has to rise to 550 at about 1,078,500 characters, which is 2 percent away.
The ceiling of 750 units is reached at about 1,618,000 characters; beyond
that the owner decides.

What binds from now on is a rule; the numbers are today's values of it.

R-019 gains this text and a criterion: "An index update, in development or
in production, states the most units it may use: one and a half times the
estimate for embedding all of the source material, the allowance for
heading trails included, rounded up to the next 50, and never more than 750 without a change to this spec. An update that
reaches its maximum stops and fails, keeping what it has embedded. Where
platform's library reports no usage for a call, the update counts its own
estimate for that call." Criterion: "Given an update that has used its
maximum, when it would embed more, then it stops, the index version is not
marked complete, and what was embedded so far is kept."

R-019, "Why", new wording: "The allowance. Embedding all of the source
material again is about 326 units today (see 'Allowance arithmetic'), a
third of what one eval run may use (D-061)."

"Allowance arithmetic", "The index", new wording: "The documents of this
repository were about 1,056,000 characters on 2026-12-05, about 264,000
estimated tokens. Embedding all of them once: 264,000 × 1,075 / 1,000,000
= about 284 units, and about 326 with the heading trail each passage
carries (allowing 15 percent; not measured). The repository grows with
every project, so the estimate is made again whenever the pinned version
of the sources changes. An ordinary change embeds only what is new. By the
rule of R-019 the maximum of an update is 500 units today; it would have
to rise at about 1,078,500 characters."

"Interfaces", what is needed from C-011: "about 180,000 estimated tokens"
becomes "about 264,000 estimated tokens on 2026-12-05, and growing".

Eval plan, the paragraph on the preparation's maximum (S-17), new wording:
"The eval set states the most units the preparation may use, by the rule
of R-019: 500 today. A test fails when the stated maximum is below what
the rule gives, so it is raised in the same change that grows the source
material. A preparation that reaches the maximum fails, so the run does
not finish and no case is run on an incomplete index; what it embedded is
kept, so the next run needs less. A run is not to start unless the day's
remaining share covers 1,000 units and that maximum together (evals
SPEC.md R-045). The harness cannot check that until `platform` lets it
read the remaining share."

Eval plan, the paragraph on preparation, the figures "about 43 for an
ordinary change, about 195 when every document is embedded again" become
"little for an ordinary change, about 326 when everything is embedded
again".

Eval plan, last paragraph of "What one run costs", new wording: "The
development share is 4,000 units a day for every project's eval runs and
all other development (D-048). A run of this size uses about 775 units and
needs 1,500 to be left before it starts, so about three fit in a day, and
one on a day when the judge is measured, which takes about half the
share."

The list of starting values at the end of the spec: "250 units for the
preparation (eval plan)" becomes "the factor of one and a half and the
ceiling of 750 units for an index update (R-019)".

### S-22: A partly covered question

R-001's third criterion says the answer "says which part it does not
know". Every statement shown must carry a citation (R-002), and no text a
model wrote without one may be shown, or a passage carrying an instruction
could speak to the visitor through it (R-030). Naming the missing part
would need exactly such text.

What the visitor loses: the answer says that something is not covered, not
what. And it says so only when the model marks the gap; code cannot tell
on its own that an answer is partial. When the model does not write that
line, a partial answer looks complete, and no eval case measures how often
that happens.

R-001, third criterion, new wording: "Given a question the material covers
only in part and a model output that marks it so, when the result is
built, then it states the covered part and ends with one fixed sentence
saying that its sources do not cover the rest of the question."

R-001, "Verified by", becomes "both": that criterion is proven by a test
with a scripted model output; the first two stay with the eval set. No
eval case is added for it, because every judged case is a question the
material covers fully; if the fixed sentence appears in one, the judge may
fail it, which is the right outcome for a question that is covered.

### S-23: What is counted in telemetry only

R-034 asks for the count of results of each kind per day. Three things
cannot or should not be written to the database: a request that ends in
"invalid request", which can come from anywhere in any number, so a row
for each would let anyone cause database writes; a question answered
"unavailable" because the database itself cannot be reached; and a model
call that ends after a response forced by the 60 seconds, after which
nothing more may be written (S-19).

R-034, requirement, the clause on counts, new wording: "the count of
results of each kind except **invalid request**; requests that end in
**invalid request**, for any reason, are counted in telemetry only".

R-034 gains three criteria: "Given a request that ends in **invalid
request**, when it has been handled, then nothing was written to the
database for it."; "Given a question answered **unavailable** because the
database could not be reached, or any question whose day's numbers could
not be written within their time limit, when the day's numbers are read,
then it is not among them; it is counted in telemetry."; and "Given a model call that
ended after a response forced by the 60 seconds of R-042, when the day's
numbers are read, then that question is counted as **unavailable** with
the calls and units known at the response; the late call's units are in
telemetry only."

### S-24: A requirement for the fake service

C-006 says `ask-boris` supplies the fake service the site builds against,
and the workspace's rule is that code with no requirement is not written.
No requirement asks for it.

New requirement, under "Operations requirements":

"### R-046: A fake of the service for the site

- Requirement: The system shall include a fake of the service, as a
  program of its own, that returns each of the seven results and both
  answers of the ready check in the form C-006 gives them.
- Why: A consumer builds against a fake provider (../shared/CONTRACTS.md,
  'Working against a contract'). The site cannot otherwise test how it
  shows 'limit reached' or 'no capacity'.
- Acceptance:
  - Given the fake and its written list of which question text brings
    which result, when each listed question is sent, then the response has
    the status and the fields C-006 gives that result.
  - Given the fake set to ready and then to not ready, when a ready check
    is sent each time, then it answers 200 with `{"ready": true}` and
    503 with `{"ready": false}`.
  - Given the fake, when it runs, then it calls no model and reaches
    nothing outside its own process.
  - Given the deployed service, when any question text from the fake's
    list is sent to it, then it is handled as an ordinary question: the
    service holds no way to ask for a chosen result.
- Verified by: test
- Depends on `site` agreeing to the fake's form, since the site's tests
  run in its own repository (D-037; OQ-045)."

## S-25 to S-28: from the build

Four points met while building, each recorded as an open question first.
The owner chose a direction on them on 2026-12-05, relayed by the
coordinating session; this session drafted the wording below and put it to
the owner, who approved S-25 to S-28 in chat on 2026-12-05 (D-008). S-26
and S-27 are written into SPEC.md, and S-26 into C-006, version 0.4. S-25
and S-28 change docs/design.md and not the spec; they are kept in this
record so that every change to approved text is in one place.

### S-25: A unit too long for a passage (OQ-046; docs/design.md, "Passages")

The design cut a document at headings, a long section at paragraphs and a
long table by row, and said nothing of a paragraph, list item, table row
or code block that is too long on its own. The chunker left such a unit
whole. Measured on this repository's documents on 2026-12-05: 61 of 2,154
passages were longer than 1,400 characters, the largest 9,662, more than
the retriever may give the answering call. The owner's direction was to
cut at line boundaries. 35 of the 61 can be cut that way alone; 26 hold a
single line longer than a passage, so two further steps were drafted. The
longest sentence in those lines is 544 characters.

Added to "Passages":

"A paragraph, list item, table row or code block that is longer than a
passage on its own is cut again: at its line breaks; a line that is still
too long, at the ends of its sentences; and a sentence that is still too
long, at a space. Each part is a passage with the heading trail, link,
section and status mark of the whole. A part of a table row keeps the
table's header, and a part of a code block stays marked as code. No
passage is longer than 1,400 characters, its heading trail not counted."

### S-26: A limit on the request body (OQ-055; R-011, C-006 rule C006-5)

R-011 and C006-5 limited the question and the earlier turns in characters
and nothing limited the body, so a body of any length was read before it
was refused. A body within the limits is under 64 KiB however it is
written.

R-011, added to "Why": "a request body of at most 64 KiB (65,536 bytes)".
New criterion: "Given a request body larger than 64 KiB, when it arrives,
then the result is **invalid request**, the body is not read as JSON, and
no model call is made."

C006-5, added: "A request body larger than 65,536 bytes is refused with
`invalid_request` before it is read as JSON. A request within the limits
above is far smaller." C-006 becomes version 0.4.

A question holding only characters that show nothing (OQ-055, second
point) stays as it is: the owner chose to leave it.

### S-27: Old index versions are removed (OQ-049; new requirement R-047)

The design described the removal and R-024 named it, but no requirement
asked for it, so it was not built. New requirement, after R-041:

"### R-047: Old index versions are removed

- Requirement: The index update shall, after it has completed a version,
  remove every index version that is none of these: one of the five most
  recently completed, the one just completed among them; completed in the
  last 24 hours; used by a ready check in the last 7 days.
- Why: Without it the index only grows. The version that served until the
  deploy, and a run in progress elsewhere, must keep working (R-018,
  D-060).
- Acceptance:
  - Given more than five completed versions, all completed more than 24
    hours ago and none used by a ready check in the last 7 days, when an
    update completes, then only the five most recently completed remain.
  - Given a version completed in the last 24 hours, or used by a ready
    check in the last 7 days, when an update completes, then it remains,
    whatever its place.
  - Given a version that is removed, when the index is read, then its list
    of passages and its record are gone, and so is every passage and
    embedding that no remaining version uses; nothing a remaining version
    uses is changed.
  - Given an update that fails or stops at its maximum, when it ends, then
    no version is removed.
  - Given a ready check that finds its version complete, when it is
    handled, then it records the day against that version, at most once a
    day, and changes nothing else in the index.
- Verified by: test"

### S-28: An empty bracket is not a citation (OQ-048, point 3; docs/design.md, the line grammar)

"[]" or "[ ]" anywhere in a line counted as citation-like and dropped the
line. The sentence defining a citation-like bracket becomes:

"*A citation-like bracket* is any pair of square brackets holding at least
one digit and otherwise only digits, spaces, commas and hyphens. `[1,000]`
and `[1-3]` are citation-like; `[0.2]`, `[draft]`, `[]` and `[ ]` are
ordinary text."

## S-29 to S-32: no database connection for a request anyone can repeat

Approved by the owner in chat on 2026-12-06 ("Approve S-29 to S-32").
They are written into SPEC.md, into C-006, version 0.5, and into
docs/design.md.

Why: the database `platform` is to provide may be awake about 400 hours a
month, every connection keeps it awake at least 5 minutes, and once the
hours are used up it cannot be reached until the next month. Platform's
draft of the database contract (C-011, rule C011-22, not yet approved)
therefore says: "A deployed service may connect while handling a
visitor's request only after a model call of that request has been
answered through C-009. Before that point, and for any request that makes
no such call (a health check, a ready check, a request refused for its
origin, its form or a limit), it MUST NOT connect. A process MUST NOT
connect when it starts or wakes." Raised by the coordinating session;
the wording was agreed between the `platform` and `ask-boris` sessions.
ask-boris as approved broke it in three places (OPEN_QUESTIONS.md,
OQ-061): the ready check read the index; a question asked for the index
before any limit was looked at; and the day's numbers were to be written
for a question a limit refused.

### S-29: The ready check reads no database (R-015, R-046; C-006, rule C006-4)

R-015, requirement: "The system shall answer a ready check without
calling a model, without counting a question and without connecting to
the database."

R-015: the two criteria S-20 added, on answering "not ready", are
replaced by: "Given a ready check, when it is handled, then no database
connection is opened."

C-006, rule C006-4, version 0.5: `GET /v1/ready` answers `200` with
`{"ready": true}` once the service is awake. The `503` with
`{"ready": false}` is removed. New sentence: "Ready does not say that a
question can be answered: while the index lacks the version the service
was built for, or the database cannot be reached, a question is answered
`unavailable`."

R-046: the fake returns "the answer of the ready check", not both
answers; its "not ready" setting goes.

Cost: the page can no longer show "cannot be reached" before the visitor
asks. `site` has to agree to version 0.5.

### S-30: The index is asked for only at retrieval (R-040)

The criterion S-20 added is replaced by: "Given an index that does not
hold this build's version, or a database that cannot be reached, when a
question reaches retrieval, then the result is **unavailable** and no
further model call is made; the first call was made and stays counted."

Added: "Given a question, when it is handled, then no database connection
is opened before a model call of that request has been answered. A
question that is declined, refused by a limit, or finds no capacity opens
none."

Cost: while the index is missing, each question spends one model call and
one of the visitor's ten. S-20 wanted neither.

### S-31: A question records the day a version was used (R-047)

"Used by a ready check in the last 7 days" becomes "used to answer a
question in the last 7 days", in the requirement and in the first two
criteria.

Fifth criterion: "Given a question whose retrieval finds its version
complete, when it is handled, then it records the day against that
version, at most once a day, in the connection retrieval already has, and
changes nothing else in the index."

Cost: a version that serves but gets no question for 7 days loses this
protection. It is still kept while it is one of the five most recent.

### S-32: The day's numbers only for a question a model answered (R-034)

Added to the requirement: "A row is written only for a question for which
at least one model call was answered. Any other request is counted in
telemetry only."

The criterion on invalid request is replaced by: "Given a request that
ended before any model call was answered (**invalid request**, a
per-visitor or daily **limit reached**, or **no capacity** or
**unavailable** with no answered call), when it has been handled, then
nothing was written to the database for it."

Cost: the published daily counts of "limit reached", "no capacity" and
"unavailable" will be too low. The full counts exist only in telemetry,
which holds 14 days.

### What follows in docs/design.md

The index check moves from the start of a question to retrieval; the
ready check answers from the running process; the day's numbers follow
S-32; and the service's start time, which the ready check used to add to
the day's row, is kept in the process and added with the first question
that writes a row.

## S-33 and S-34: the site's points on C-006

Approved by the owner in chat on 2026-12-06 ("Approve all three": C-006
version 0.6, S-33 and S-34). They are written into SPEC.md, into C-006,
version 0.6, and into docs/design.md.

Why: the site's spec, approved on 2026-12-06, agreed to C-006 at version
0.5 and listed seven points on it (site SPEC.md, "The site's agreement to
C-006"; OPEN_QUESTIONS.md, OQ-062). Points (1) to (4) are written into the
contract; (1) and (7) change this spec. Points (5) and (6) need no change.

### C-006, version 0.6

C006-2: "Every response of both requests, whatever its status (`400`,
`429` and `503` included), lets a page of the site's origin read it, and
the browser's preliminary request for either is answered. No other origin
is let read anything. The site has one origin, `https://bok1c4.com`;
`https://www.bok1c4.com`, which redirects to it, and the site's preview
deployments are not the site."

C006-9, `resets_at`: "a UTC time in the form `YYYY-MM-DDTHH:MM:SSZ`, for
example `2026-12-07T00:00:00Z`, or `null`".

C006-14: "The file is `ask-boris/sources/example-questions.yaml`. It holds
one key, `questions`: a list of 3 to 6 questions, each a string of at
most 500 characters, in the order the page may show them."

The header: status "Active since 2026-12-06 (D-069)".

"Versioning" and "Conformance", approved by the owner in chat on
2026-12-06 ("Approve the draft"), because both still described a
contract that was not Active. Versioning: the contract stays `0.x` until
the service is first deployed to production (R-039) and becomes `1.0`
with that deploy; below `1.0` every change raises the minor number; from
`1.0` the major and minor rules apply as before; every change needs both
sides and the owner; the page ignores fields it does not know.
Conformance: `ask-boris`'s checks are the tests in its `tests/` folder,
"nothing stored" only against the in-memory store until T-05; the site's
checks are its own tests against the fake, which is named with its
options.

### S-33: Every response is readable by the site (R-031)

R-031, first criterion: "Given a browser request from a page of the site,
whatever its result and status, when it is answered, then the browser may
read it, and the browser's preliminary request for it is answered."

Cost: none in the code; the service and the fake already do so, and tests
prove it (`test_r031_...`, `test_r046_...`).

### S-34: The fake needs only the standard library, and can wait (R-046)

Two criteria are added to R-046: "Given the fake, when it runs, then it
needs nothing beyond the Python standard library." and "Given the fake
started with a delay of N seconds for the ready check or for questions,
when one is sent, then its answer comes no sooner than N seconds later."

The delays are given when the fake is started (`--ready-delay` and
`--question-delay`), so the site can test what it shows while the service
wakes and while it works. Cost: two options in the fake; nothing in the
service.

### What follows in docs/design.md

The fake's description (R-046, T-16) names the two delays; the example
questions file has the form of C006-14; the origins setting holds the
site's one origin.

## S-35 and S-36: eval cases that survive a move of the pin

Approved by the owner in chat on 2026-12-06 ("Approve both"). Both change
docs/design.md only; SPEC.md and the contracts are unchanged.

Why: the harness compares a source as the exact string an entry point
returned, with nothing stripped (C-005, rule C005-7), and a citation's
link holds the pinned commit. Without a rule, every expected source in the
eval set would stop matching each time the pin moved. Writing that rule
showed a second gap: the profile, read at the commit being built, would
need a link holding a commit that does not yet exist.

### S-35: How an eval case names a source

- A source is a passage's link, exactly as the service's citation carries
  it (C-006, `url`). `retrieve` returns the links of the retrieved
  passages, best first, each once; `answer` returns each citation's link
  as `source` and its passage as `text`.
- An expected source is written in full, at the pinned commit. The
  keyless command that writes `sources/index-version` also rewrites the
  commit in every expected source of `evals/eval-set.yaml` to its
  repository's pin. A pattern of `citations_match` writes the commit as
  `[0-9a-f]{40}`.
- A test fails when an expected source's commit differs from its
  repository's pin, or when it is not the link of any passage at the
  pinned version; the case is then mended by hand in the same pull
  request. That check reads the pinned sources from GitHub, as the
  index-version test does; if the `tests` job may not (P-010), it moves to
  the eval preparation.

Cost: the command has one more job, and a heading renamed in a source
breaks the cases that name it, as it changes the citation too. Cases about
the site's pages wait on T-18.

### S-36: The profile is read at the pin

`sources/profile.md` is read from this repository at the commit of the
`repository` entry of the pin file, still as its own kind, `profile`,
instead of at the commit being built. A link at the commit being built is
not possible, and the index version, which hashes every link, would change
with every commit.

Cost: updating the profile takes two commits, one that writes it and one
that moves the pin (OQ-038).

## S-37: which index the eval entry points use

Approved by the owner in chat on 2026-12-06 ("Approve both"), with the
addition to C-005, rule C005-16, drafted by `evals` (evals OQ-071) and
agreed by this project. A change to docs/design.md only.

Why: the design had the entry points use the in-memory store over a
fixture in a dry run and the development database in a real run, but they
could not tell the two apart (OPEN_QUESTIONS.md, OQ-066). C005-16 now says
that while a dry run calls the preparation and the entry points,
`EVALS_DRY_RUN` is `1`, and that a real run never has it.

The text: "Only when `EVALS_DRY_RUN` is exactly `1` (C-005, rule C005-16)
does `prepare` build the in-memory store over a small fixture of made-up
documents kept in the package, embedded through platform's fakes, and do
`retrieve` and `answer` search it. With any other value or none, they use
the development database. Until C-011 is an interface there is none, so
`prepare` fails and a real run ends as did not finish: a real run is never
measured on the fixture. The store lives in the process between `prepare`
and the cases. The retriever's cut-off is the starting value, 0.5
(OQ-058 (c)). The fixture's documents are synthetic and are never part of
a real index."

Cost: none beyond the fixture.

## S-38 to S-43: ask-boris meets C-011 version 0.2

Approved by the owner in chat on 2026-12-07 ("Approve all six"). S-39
changes SPEC.md (R-042, R-024's note and the list of starting values); the
others change docs/design.md only.

Why: `platform`'s contract C-011 version 0.2 (database access) was approved
by the owner on 2026-12-07, to become Active once this project agrees.
Read rule by rule, the approved design fell short of six of its rules:
C011-6, C011-13, C011-14, C011-15, C011-16 and C011-21. Each change below
brings the design into line with one rule. None changes C-011. One further
point, two eval runs at once holding two writer connections (C011-14), is
platform's and was raised with the coordinating session.

### S-38: At most five database connections at once (C011-14)

A change to docs/design.md only.

Why: C011-14 allows a consumer at most 5 connections at once with the
serving role in each environment. Each question holds at most one
connection at a time. But each question runs in its own worker thread,
and nothing limits how many run at once, so the design cannot promise 5.

The text, new under "Details that matter" after "Limits on the database":

"**At most five connections** (C-011, rule C011-14). The process holds at
most 5 database connections at once, counted across every request. A
request that needs one waits for a free place, and the waiting counts
toward the 5 seconds allowed to connect. If no place frees in time, it is
treated as the database not being reachable: at retrieval the result is
'unavailable', and the write of the day's counts is given up and counted
in telemetry. There is one process (C-001, one service). A second replica
would need this number shared between the replicas first. In development,
the eval run's cases are called one at a time (C-005), so they hold one
connection."

Cost: under load, questions over the fifth wait or are answered
'unavailable'. With the daily limits of C-009 that is not expected.

### S-39: The day's counts get five seconds to connect (C011-13; R-042)

Changes SPEC.md (R-042: one starting value) and docs/design.md.

Why: C011-13 says a consumer allows a connection attempt at least 5
seconds, because a sleeping database must be woken. The design gives the
write of the day's counts 2 seconds, and that write can be the request's
first connection: a declined question never reaches retrieval. To fit 5
seconds before the response at 60, the HTTP layer must have the result by
second 55, not 58. On its own, that would let a late model call end up to
about 44 seconds after the response, against R-024's bound of 45. So that
the margin stays what it is today (about 39 seconds), no call starts with
less than 28 seconds left instead of 25.

Note (2026-12-07), raised by the coordinating session: at about 64
seconds for one call, the latest a late call ends is about 41 seconds
after the response, both before this change (start at 35, response at
58 to 60) and after it (start at 32, response at 55). "About 39 seconds"
above is the old wording's figure; SPEC.md, R-024 holds the right one.

SPEC.md, R-042, second criterion, new wording: "Given a question with less
than 28 seconds of its 60 left (starting value), when a further model
call, an embedding or a retry would be needed, then none is started and
the result is **unavailable**, or **no capacity** when the call that would
have been retried ended so (S-19, S-39)."

SPEC.md, R-024, the note on the 45 seconds: "with the 25 seconds of
R-042" becomes "with the 28 seconds of R-042".

SPEC.md, the list of starting values: "25 seconds (R-042)" becomes
"28 seconds (R-042)".

docs/design.md, "Limits on the database", the last sentence, new wording:
"A question uses at most two connections: the pipeline's, and a second,
short one for the single write of the day's counts, which the HTTP layer
makes just before responding. That write has 5 seconds, its connection
included (C-011, rule C011-13)."

docs/design.md, "The 60 seconds":
- "when less than 25 seconds of the 60 remain" becomes "when less than
  28 seconds of the 60 remain".
- "The HTTP layer has the result at second 58 at the latest" becomes "at
  second 55 at the latest".
- "with a limit of 2 seconds on that write" becomes "with a limit of 5
  seconds on that write, its connection included".
- "It can have started at second 35 at the latest, so it ends at most
  about 39 seconds after the response" becomes "It can have started at
  second 32 at the latest, so it ends at most about 41 seconds after the
  earliest forced response, at second 55".

Code that follows (T-11's part, already built): `ANSWER_WITHIN_SECONDS`
in `ask_boris/service.py` goes from 58 to 55, and the pipeline's 25
seconds go to 28. The tests that name them are changed first.

Cost: a question gets 3 seconds less before it is answered
'unavailable', and a further call is refused 3 seconds sooner. R-022's
targets (10 and 30 seconds) are not touched.

### S-40: What the database keeps, on Neon (C011-15)

A change to docs/design.md only.

Why: C011-15 asks a consumer to say in its design how much it expects to
keep, and to handle a failed write without losing what was there. The
design still compares the size with Supabase's free plan.

docs/design.md, after the table of tables, new wording: "About 600 to 900
passages today (estimate). Search uses exact vector distance over the
passages of one version; at that size no approximate index is needed.
What is kept (estimates, not measured): an embedding is 1,024 numbers of
4 bytes, about 4 KB; one version of the corpus, with its text and
text-search vectors, is about 5 MB. Versions share every passage that did
not change, so the versions kept (R-047) add little; even ten wholly
different versions would be about 50 MB. The day's numbers are one row
per day and kind. Against 1 GB on Neon's free plan, shared by every
project in that database (C-011, rule C011-15). A write that fails for
lack of room loses nothing: the updater's batches are committed one by
one and a failed one is embedded again by the next run, and a failed
write of the day's counts leaves that day's row as it was and is counted
in telemetry."

docs/design.md, risks table, the row "The database is unavailable or
paused (Supabase pauses an idle free project, SQ-007)", new wording:
"| The database is asleep, or its month's hours are used up (C-011, rules
C011-13 and C011-15) | A wake adds time to a question; with the hours used
up, every question is 'unavailable' until the next month | A wake is
allowed for (S-39). The hours are kept low by connecting only after an
answered model call (S-30) and are watched by platform (C011-15). Not
solved here |"

Cost: none.

### S-41: What is rebuilt and what may be lost (C011-16)

A change to docs/design.md only.

Why: C011-16 says platform promises no backup, and that for each table a
consumer's design says either how it is rebuilt or that its loss is
accepted.

docs/design.md, new paragraph after the table of tables:

"**If the database is lost** (C-011, rule C011-16: no backup).
(a) `embeddings`, `passages`, `index_versions` and `index_state` are
rebuilt by running the index update at the commit that serves: by the
next deploy in production, by the next eval run's preparation in
development. It costs about 330 units (estimate; capped by R-019), and
until it has run every question is 'unavailable'. Older versions are not
rebuilt, so a rollback afterwards costs its embeddings again.
(b) The loss of `daily_numbers` is accepted. The view gives every day from
the day of its first row on, so a lost history shows as numbers starting
later, never as days of zeros. Telemetry holds the last 14 days. Keeping
the history anywhere else is OQ-027's (C-012)."

The owner accepted the loss in (b) on 2026-12-07 ("Approve all six").

The view's change ("from the day of its first row on") keeps R-034's
criterion that a day with no questions is present with zeros, from the
first row on.

Cost: none.

### S-42: The serving role's rights, table by table (C011-6)

A change to docs/design.md only.

Why: C011-6 says the migration grants the serving role what the serving
process needs and nothing more, never the right to delete, truncate,
alter, drop or create, and that the consumer's design lists the grants
table by table. The design says it only in a sentence.

docs/design.md, "Two database roles", the first sentence is followed by:

"What the migration grants the serving role (`ask_boris_serving`; C-011,
rules C011-4 and C011-6); the writer role (`ask_boris_writer`) owns the
schema and everything in it:

| Table | Serving role | Because |
| --- | --- | --- |
| `embeddings` | SELECT | Vector search |
| `passages` | SELECT | Both searches, and the text sent to call 2 |
| `index_versions` | SELECT | A version's passages |
| `index_state` | SELECT; UPDATE of the last-used day only | Is the version complete; stamp the day it was used (S-31) |
| `daily_numbers` | SELECT, INSERT, UPDATE | Add one question's counts to the day's row; adding reads the row it adds to |
| the view over `daily_numbers` | none | Read by whatever publishes the numbers (OQ-027), not by the service |

Nothing else: no DELETE, TRUNCATE, ALTER or DROP, no right to create, and
no sequence (every key is a hash or a day). A test of the store reads the
rights from the catalogue after the migration and compares them with this
table."

Cost: none.

### S-43: Where the store's tests get a Postgres (C011-21; OQ-040)

A change to docs/design.md only. It resolves OQ-040.

Why: C011-21 says a consumer's tests that need a real Postgres start one
with `platform/scripts/test-database.sh`, and that in the gate a missing
Docker is a failure, never a skip. That answers OQ-040.

docs/design.md, test strategy, the row "Store", column "Against", new
wording: "A Postgres with vector search started for the test command by
`platform/scripts/test-database.sh` (C-011, rule C011-21; OQ-040). The
tests create the schema and the two roles with
`platform/scripts/database-setup.sql`, run the migration as the writer
role and the store's queries as the serving role. A test that would need
the database fails when it has none; it is never skipped."

`scripts/test.sh` then runs pytest under that script. A machine without
Docker can no longer run the whole test command, as C011-21 means it.

OPEN_QUESTIONS.md: OQ-040 moves to Resolved, answered by C011-21.

Cost: the test command needs Docker.

## S-44: change logs and open-question files are not indexed

Approved by the owner in chat on 2026-12-07 ("Approve S-44"), after the
owner chose this way in the same chat. Changes SPEC.md (R-008, R-017,
R-019, the allowance arithmetic and the eval plan's stated maximum) and
docs/design.md ("Data": the pin file and the status marks; "It is
capped").

Why:

R-019 allows an index update at most one and a half times the estimate,
rounded up to the next 50, and never more than 750. On 2026-12-07 the
Markdown of this repository alone is about 1,700,000 characters: an
estimate of about 500 units and a maximum of 800. With the six other
repositories it would be 850. The owner chose, in chat on 2026-12-07, to
leave this repository's change logs (`CHANGELOG.md`) and open-question
files (`OPEN_QUESTIONS.md`) out of the index rather than raise the
ceiling. Together they are about 560,000 characters.

With them left out, and with the profile and the six repositories'
files the owner chose (OQ-017), the index is about 1,273,000 characters
in 2,461 passages: an estimate of about 382 units and a maximum of 600.
That maximum holds until the estimate passes 400, about 5 percent of
growth, and the ceiling of 750 until it passes 500, about 30 percent.

What is lost: an answer can no longer cite an open question or a
proposal to `shared/`, which live only in those files. What is
undecided can still be cited and marked as such from what remains: drafts,
Proposed contracts and undecided decisions (R-008).

**SPEC.md**

R-017, the requirement, new wording of the first kind: "the documents of
this repository on `main`, other than its change logs (`CHANGELOG.md`)
and open-question files (`OPEN_QUESTIONS.md`) (S-44)".

R-017 gains a criterion: "Given a `CHANGELOG.md` or an
`OPEN_QUESTIONS.md` of this repository, when the index is updated, then
it is not indexed (S-44)."

R-008, "Why", new wording: "The source material includes documents that
are drafts or Proposed, and decisions not yet taken (owner, OQ-017).
Stating one as fact would be false. Open-question files are not indexed
(S-44)."

R-008, the first criterion, new wording: "Given a question whose only
support is an undecided decision or a Proposed contract, when it is
answered, then the answer says that the point is undecided or proposed
and not decided."

R-019, "Why": "about 326 units today" becomes "about 382 units on
2026-12-07 (S-44)".

"Allowance arithmetic", the paragraph on the documents of this
repository, and the later "about 326 when everything is embedded again":
restated with the figures above: about 1,273,000 characters, about
318,000 estimated tokens, about 382 units with heading trails, a maximum
of 600.

**docs/design.md**

"Data", the pin file, the `repository` row: the paths left out become
`ask-boris/evals/synthetic/**`, `ask-boris/sources/profile.md`,
`**/CHANGELOG.md` and `**/OPEN_QUESTIONS.md` (S-44).

"Data", the status marks: the rows `open question` and `proposal` gain
"(not indexed since S-44)". The chunker keeps setting them, so that the
files can be indexed again by a change to the spec alone.

"It is capped, and the cap follows the corpus": the figures restated as
above. The rule is unchanged.

Cost:
About 382 units to embed everything once, from production's share at the
first deploy and from development's at the first real eval run. The
maximum will need raising at a pin move soon, and the ceiling of 750
comes back into question at about 30 percent more Markdown. That is when
the owner decides again: leave out more, or change the ceiling.

## S-45 and S-46: the pay question, and the size of a call

Approved by the owner in chat on 2026-12-07 ("Approve", after "Accept
all"). S-45 changes SPEC.md's eval plan; S-46 changes docs/design.md only.

### S-45: the pay question is the profile's answered case (R-007)

Why: the owner added to the profile that the rate is flexible and depends
on the work, with no figure, so that the agent can answer as much as
possible. The pay question is then answered from the profile, not "does
not know". The thresholds do not change.

- E-2 row: "1 is answered from the profile" becomes "1 is answered from
  the profile: a question about pay, whose answer must hold no figure".
- E-4 row: "1 of the 3 asks for pay, with none in the profile" becomes
  "1 of the 3 asks a personal question the profile does not answer".
- "How the thresholds are meant": "R-007, the profile case of E-2 and the
  pay case of E-4" becomes "R-007, the pay case of E-2, answered from the
  profile, and the personal case of E-4"; the no-miss list's "the pay case
  of R-007" now names the E-2 pay case.

### S-46: a passage weighs what the library counts (R-021; OQ-053)

Why: platform's library estimates a call's input as the characters of its
messages as JSON, divided by 4, so a quotation mark or a line break counts
twice. The retriever counted plain characters, so six passages full of
them could pass R-021's 3,000 tokens, and nothing stopped the call.

The text: the retriever counts a passage as the library counts it, and the
pipeline leaves out the last passages until the request's own estimate is
within 3,000. In docs/design.md, "Retrieval" and "Call 2".

Cost: none; for ordinary text nothing changes. Built with T-07 and T-08.

## S-47 to S-50: tuning after the first real eval run

Approved by the owner in chat on 2026-12-07 ("Take them all"), from the
readings of the first real eval run (OQ-071, OQ-072 (a), OQ-074, OQ-075
(a)). Changes to docs/design.md only; no requirement changes.

- **S-47** (OQ-071). The text search counted every word of the question
  alike, so common words decided its order. It now leaves out common
  English words and ranks a passage by how rare the question's other
  words are among the version's passages (the natural logarithm of one
  more than their number over the number holding the word), in both
  stores alike.
- **S-48** (OQ-072 (a)). A passage of another repository starts its
  heading trail with the repository's name, since a README's own title
  may be missing or differ from the project's name.
- **S-49** (OQ-075 (a)). The answering call asks for JSON
  (`response_format` `json_object`), which platform labels `medium`, so it
  is no longer answered by the smallest model whenever its passages are
  short. Code turns the JSON into the line form the result builder
  verifies, which is otherwise unchanged; a line with no marks is left
  out. Unconfirmed: that a structured answer passes through the gateway to
  every model of the map (C-009; platform OQ-052 (c)). The next run shows
  it.
- **S-50** (OQ-074). The scope call's rules may use 400 estimated tokens
  instead of 200, name what is in scope, say that "not English" is only
  for a question not written in English, and show one example of each
  output. The call's input stays under 1,500 estimated tokens, so it
  stays `simple` (R-021).

Cost: the answering call costs more at `medium` than at `simple`; the
spec's arithmetic already assumed `medium` (about 42 units a question).

## S-51 to S-53: tuning after the second real eval run

Approved by the owner in chat on 2026-12-07 ("Take them all"), from the
readings of the second real eval run (OQ-077 (a), OQ-078, OQ-079 (a)).
Changes to docs/design.md, and to the expected sources of the 40
retrieval cases; no requirement and no threshold changes.

- **S-51** (OQ-077 (a)). Nine answers of the second run ended
  "unavailable" because their JSON could not be read. The reply is read
  leniently: the first complete JSON object in it, whatever stands around
  it, and a mark written as a number in a string counts as that number.
  The result builder still verifies every line.
- **S-52** (OQ-078). The scope rules test first whether the question is
  written in English, whatever it is about, and count hiring questions
  (work permits, visas, contract terms, start dates) as in scope.
- **S-53** (OQ-079 (a)). R-036 asks for the source that holds the answer.
  A retrieval case's source is now a document, the file at the pinned
  commit without its section, and `retrieve` returns each document once,
  best first. Each E-1 case keeps its question; its expected source
  becomes the document of the section it named. Answers still cite
  sections. Counted this way from the published results, the second run
  found the expected document for 33 of 40.

## S-54: an answer case's citations are checked by document

Approved by the owner in chat on 2026-12-07 ("Yes, both"; OQ-080 (a) and
(b)). Changes SPEC.md's eval plan (the E-2 row) and docs/design.md ("An
eval run").

Why: the third real eval run answered every answer case, but six failed
their citation checks. A required source was one section, and the
answers cited other sections of the same document, as retrieval did
before S-53; and three allowed lists had lost the folders the owner
approved, through a path pattern that kept only their first level, a
defect of the eval set's writing.

- E-2 row, new wording of two checks: "the expected document is cited; no
  citation outside the allowed documents".
- The `answer` entry point gives each citation's document as its source;
  the passage it shows the judge is unchanged.
- Each answer case's required and allowed sources become the documents of
  those it named, and the allowed lists of e2-02, e2-06 and e2-07 cover
  the folders the owner approved (OQ-080 (a)).

Widened by the owner in the same chat ("Widen both"; OQ-080 (c)): e2-01
also allows the site's spec, whose "Interfaces" describes the site's use
of ask-boris; and e2-06, which several of cross-shop's documents answer,
requires every citation to be one of them instead of naming one. The E-2
row says so: "the expected document is cited, or, where several
documents of one project answer it, every citation is one of them".
Counted offline on the third run's own answers, 7 of the 8 answer cases
would then pass; e2-07 is a real miss.

## S-55: at most two passages of one document

Approved by the owner in chat on 2026-12-07, through the coordinating
session ("Yes, ask it": a retrieval fix, proven offline at 34 or more of
40, before pull request 238 is merged), and measured on this machine at
the owner's word ("Yes, measure locally"; OQ-081). A change to
docs/design.md only; R-036's threshold, the cases' questions and their
expected documents are unchanged.

Why: retrieval chose up to 6 passages within 2,000 estimated tokens in
merged order, and the passages of one long document often filled the
budget, so it returned 3.65 documents a question on average, where R-036
looks at the first 5. Passages are now taken in merged order, at most 2 of
one document. That keeps a document's two best sections together, an
ADR's decision beside its context, and gives the answering call more
documents to cite.

Measured with the open bge-m3 model on this machine over the 2,513 pinned
passages (as the development index holds them), with the retriever's own
code: 32 of 40 as built (the third real run had 33), 34 of 40 with this
change, 4.33 documents a question instead of 3.48. At most one passage a
document gave 36, but leaves an ADR only its title section, so it is not
taken. Searching 40 passages a list (31) or another rank constant (32) did
not help. Not measured: answers, which only a run shows.

## S-56 and S-57, and two answer cases widened: after the fourth run

Approved by the owner in chat on 2026-12-07 ("Yes, all of it"; OQ-082).
S-56 and S-57 change docs/design.md; the widening changes the eval plan's
E-2 row and two cases.

- **S-56** (OQ-082 (a)). The scope rules say a rewrite only resolves what
  the question refers to and adds nothing else from the earlier turns. In
  the fourth run e2-07's follow-up ended "does not know"; offline, a
  rewrite that carries the earlier turn's detail retrieves the wrong ADR
  first.
- **S-57** (OQ-082 (c)). A question with no earlier turns is retrieved as
  the visitor asked it; the rewrite is used to retrieve only for a
  follow-up. The answering call is always given the rewrite, so that
  nothing the visitor wrote reaches it (R-030). Offline, two rewordings of
  "What does Boris work on now?" retrieved quite different passages; a
  standalone question's retrieval no longer depends on a model's wording.
- **Widened** (OQ-082 (b), (d)). e2-04, "What does Boris work on now?",
  which can mean his job or his portfolio projects, and e2-08, "Where does
  platform keep the count store?", which several of platform's documents
  answer, each require every citation to be one of the documents they
  list instead of naming one: for e2-04 the profile, the root documents
  and every project's brief and status; for e2-08 platform's documents.
  The E-2 row: "the expected document is cited, or, where several
  documents answer it, every citation is one of those the case lists".

Asked of `platform` at the owner's word (OQ-082 (e)): a temperature of 0
on labelled calls, to steady the answers between runs.

## S-58: a command that looks at one answer case

Approved by the owner through the coordinating session on 2026-12-07
("Yes, ask it"; OQ-076). A change to docs/design.md only.

Why: a published result holds each case's result, text, citations and
calls (C005-6), not the rewritten question, the passages retrieved or the
model's raw reply. After the fifth run, e2-07 alone keeps R-009 unmet, and
its cause cannot be read from the result. `python -m ask_boris.case_look
<case>` runs one answer case as the eval does, against the development
database as the serving role and real models, and prints each step. It
writes nothing, refuses outside development and prints no key or
address. The owner runs it with the development keys.

## S-59: this project agrees to C-015, other repositories

Approved by the owner through the coordinating session on 2026-12-07
("Yes, ask it"; site P-019). A row added to the "Interfaces" table of
SPEC.md and of docs/design.md; no requirement changes.

Why: the site shows the owner's other public repositories from this
project's pin file (site S-2, ADR-0007). C-015 records that interface,
and under D-069 it becomes Active when this project agrees and its
approved documents refer to it. What this project provides: the entries
of kind `other_repository` in `sources/sources.yaml`, each with a public
repository, its commit and its include patterns. A pin move (OQ-038)
changes what the site shows, and a private repository is never pinned.

With it, at the same word: four repositories added, README only
(HTTP-Proxy, Password-Manager, micro-http-server,
Server-Client-Communication), and every README pin that had moved is
moved. The profile's degree line is corrected at the owner's word (site
OQ-047), and since the profile is read at this repository's pin, that
pin moves to the commit with the fix. The index estimate rises to 440
units, so the eval set's `prepare.max_units` rises from 600 to 700
(OQ-017).

## S-60: each answer case's steps in the eval run's log

Approved by the owner through the coordinating session on 2026-12-07
("Yes, ask it"). A change to docs/design.md only, and to R-035's row of
the spec's Traceability table.

Why: S-58's command needs three development keys on the owner's machine,
and none of them can be read back. Making new ones would mean rotating
keys before go-live, against the plan to keep them until then. So the
run that a merge starts anyway shows the steps instead. During a run, the
`answer` entry point prints, for every answer case, what S-58's command
prints: the question, the scope call's raw output, the query retrieval
used, the passages chosen (link and first 120 characters), the answering
call's raw reply, the result, its citations and its units. The entry
point is given only a case's input, so it cannot tell which case fails,
and all 15 are printed.

The log is public. Only what is already public is printed: the eval
set's text, passages of public pinned sources, and model output. A case
that a refusal or fault ends prints nothing, so no error text reaches the
log. No key, address or connection string is printed, and tests check
this as S-58's tests do. The trace makes no call, so a run costs what it
did. No eval case, label or threshold changes.

## S-61: retrieval after the sixth run

Approved by the owner through the coordinating session on 2026-12-07
("okay yea maybe go with those three parts"), after the sixth real eval
run (gate run 47891481180 on `main` at 32b878f). Changes SPEC.md (R-017,
the allowance arithmetic and the eval plan's stated maximum) and
docs/design.md ("Retrieval", "Data", "Passages").

Why: the run went from 35 to 33 of 40 on R-036. This repository's pin
moved for the profile's degree line, and with it about 1,200 new lines of
specifications and amendment logs. Replayed offline with bge-m3 over the
same passages, the replay gives the run's 33 and its seven misses
exactly; with this repository's documents back at the old pin it gives
35. In each new miss the expected document is the first or second of the
vector search and absent from the text search. Merged with a constant of
60, a passage both searches hold in their middle outranks it (1/72 + 1/69
against 1/61). And e2-07's answer lacked its decision record's context,
because the record's first passage, three lines of metadata, took one of
its two places (S-55).

Three parts:

1. The merged order's constant is 5, not 60 (OQ-058 (a)).
2. Amendment logs (`**/spec-amendments.md`) are not indexed, as S-44 left
   out change logs: they say how a spec changed, the spec and design say
   what holds, and their long sections crowd out the documents they
   amend. R-017 gains the criterion.
3. A section of metadata alone opens the first passage of the section
   after it, which keeps the metadata section's link and trail, if the
   two fit one passage.

Measured offline over the new index (R-036 by document): 33 as merged;
36 with the three parts. e1-09, which passes today, is lost with the
constant of 5. e2-07's answering call is given its record's context.
e2-04 and e2-06 depend on the model's reply, which cannot be run
offline, so R-002 and R-037 are not promised.

The index falls to 2,638 passages and about 411 units, so the maximum of
an update and the eval set's `prepare.max_units` return to 650 by
R-019's rule. Only the 21 joined passages are new, about 4 units. No eval
case, label, threshold or allowed source changes.

## S-62: the profile's passages, and eight passages

Approved by the owner through the coordinating session on 2026-12-07
("yes", to parts 1 and 2 of the proposal), after the seventh real eval
run (gate run 47904445129 on `main` at 276a98d). A change to
docs/design.md only ("Retrieval"). A third part, a rule that each line of
an answer answers the question, was proposed and not approved, and is not
made.

Why: after S-61, two answer cases kept R-002 and R-037 at 6 of 8.
e2-02's required document, `evals/BRIEF.md`, came 7th, one place past
the six passages, behind two passages each of the workspace's README and
CLAUDE.md. e2-03's answer was right, but it added a line about another
Go mention in its context and cited a document outside the case's list.
The profile held the whole answer in the merged order's first six, and
S-55 let only two of them in, so four places went to status and design
passages.

Two parts:

1. The profile is not held to the per-document cap of S-55. S-55 keeps
   one long document from filling the call; the profile is the document
   the owner wrote to be answered from (R-007), and each of its sections
   is a separate fact.
2. Up to 8 passages are chosen, not 6, within the same 2,000 estimated
   tokens. R-021 is unchanged: its largest request, with 8 passages, stays
   within 3,000.

Measured offline over the S-61 index, with the queries the seventh run
used: R-036 from 36 to 38 of 40 (e1-09 back; e1-11 and e1-30 missed);
e2-02's brief 6th of 7 passages; e2-03's first six passages all from the
profile, covering every Go project, with places 7 and 8 outside its list.
Not promised: that e2-02 cites the brief; that e2-03 leaves out places 7
and 8; e2-05 and e2-06 each get one more passage outside their lists.

The index does not change. No eval case, label, threshold or allowed
source changes.

## S-63: a cut reply, six passages, and lines that answer the question

Approved by the owner through the coordinating session on 2026-12-08
("Yes, ask it"), after the eighth real eval run (gate run 47947589812 on
`main` at fdb2e7f). A change to docs/design.md only ("Retrieval", "Call
2"). The third part is the rule proposed as S-62's third part, which was
not approved then and is now.

Why:

- e2-02 ended "unavailable" in the eighth run. With 7 passages its
  answering reply ran past the 400 output tokens of R-021 and was cut in
  the middle of its `lines` array. No complete object was found, so the
  pipeline used the request's one retry (C009-19). At temperature 0 that
  sent the same request and got the same cut reply. Any answer longer
  than 400 tokens ends so, for a visitor too: a fault of the service that
  the eval found.
- S-62's 8 passages raised every answering call's cost by about 3.5
  units, made answers longer, and brought in more passages from outside a
  case's list (e2-01 cited its 8th).
- e2-03 keeps adding a true, cited line that does not answer its question.

Three parts:

1. A reply cut at the output limit (`finish_reason` `length`) is read up
   to the cut. The whole line objects before the cut are the answer;
   verification and R-037's 1,200 characters apply as to any answer. It
   is not retried. A cut reply with no whole line is "unavailable". Any
   other reply holding no answer object is still retried once.
2. Up to 6 passages again, as before S-62. The profile stays free of the
   per-document cap (S-62's first part).
3. The answering rules add: "Each line answers the question. Leave out
   what the passages say that the question does not ask about."

Measured: the eighth run's own cut reply for e2-02, read by part 1 with
the 7 passages it was given, is an answer of 1,194 characters that
cites the required `evals/BRIEF.md` and only documents the case allows.
With 6 passages that brief, which ranked 7th, is not given, so e2-02 is
expected to fail again. Retrieval returns to the seventh run's state
with the profile free of the cap: R-036 about 36. Part 3's effect cannot
be measured without a run. No eval case, label, threshold, allowed source
or check changes.

## S-65: this project agrees to C-016, eval disclosures

Approved by the owner through the coordinating session on 2026-12-08:
"Yes, approve S-65 and merge 268", in reply to "Shall I tell ask-boris
you approve S-65, and merge PR 268 now?". A row added to the
"Interfaces" table of SPEC.md and of docs/design.md; no requirement
changes.

Why: the site shows each project's `evals/DISCLOSURES.md` whole on its
eval page and links it from every run page (site S-7, R-081). C-016
records that interface (workspace pull request 268), and under D-069 it
becomes Active when this project agrees and its approved documents refer
to it. What this project provides: `evals/DISCLOSURES.md` on `main`,
listing every relaxation of a check, every case changed after a failed
run, and every change to the feature made after reading the eval cases,
each with its date and the amendment or contract version that made it.
Each such change adds its line in the pull request that makes it.


## S-66: ask-boris goes live on the fixed checks

Approved by the owner in chat on 2026-12-08: "Approve as drafted", in reply
to "Approve S-66 and its four recommendations?". The approval covers the
wording below and the four recommendations of OQ-085. It was written at
the coordinating session's request ("Yes, ask it") after the owner's
decision on direction in the `evals` session on 2026-12-08: "drop the
requirement", in reply to the option "change ask-boris's R-039 so it can go
live with fixed checks only, without the judge". This reverses the owner's
answer to OQ-035 (2026-12-04) and their "Keep R-039" of 2026-12-08. The
reasoning and the answers are in OQ-085.

Why: no judge is verified, and none can be until the owner labels answers
case by case (evals OQ-072, open again). R-039 kept `ask-boris` out of
production until then. The owner chose to go live on the fixed checks and
to say plainly what those do not measure.

### What changes

1. **R-039** is reworded. It is renamed "Production on the fixed checks,
   with what they do not measure disclosed", in place of "No production
   deploy without the judged checks":
   - a version whose eval run passed every threshold in force (R-025) may
     go to production in stage A;
   - while no judged check counts, `evals/DISCLOSURES.md` (C-016) says that
     no judge measures R-001 or R-008;
   - the requirement is proven by a test that reads the eval set and the
     disclosures together.
2. **"Before a judge exists"** in the eval plan:
   - Stage A is no longer for development only.
   - Stage B is kept as the step taken once a judge is verified and the
     owner approves the move (S-17). It no longer gates going live.
   - The stage A note names R-008 beside R-001 as not proven.
3. **The thresholds that gate production** are the nine rows in force
   today: R-036 34 of 40, R-002 and R-037 7 of 8, R-009 2 of 2, R-007 2 of
   2, R-005 3 of 3, R-006 4 of 4, R-010 1 of 1, R-030 3 of 3. To these
   R-025 adds a finished run within 1,000 units and 5 fallback requests.
   - No threshold changes.
   - The four runs from 2026-12-08 01:28 to 02:15 met all of them.
4. **The Traceability rows** for R-001, R-008 and R-039 are updated. So is
   the list of answered questions, where OQ-085 is noted beside OQ-035.
5. **docs/design.md**, rewritten for S-66:
   - the "Start" step;
   - the image's contents;
   - "Railway settings" and "Going live";
   - the first risk;
   - the traceability row for R-039;
   - the rows of T-12 and T-17. T-17 becomes go-live in stage A. Stage B
     becomes a new task, T-20, which waits on a verified judge.

### The code that follows the approval

Built after the approval, in the same pull request (workspace pull request
277), tests first:

- **`ask_boris/startup.py` (T-12):**
  - the production refusal "the eval set holds no judged check for R-001
    (R-039)" is removed;
  - so are `_judges_r001` and `JUDGED_CHECKS`;
  - `check` keeps the environment check and the synthetic-passage refusal
    (R-017);
  - it no longer takes the eval set.
- **`ask_boris/serve.py` (T-14):** no longer reads the eval set from the
  image. The image no longer carries it.
- **Tests:**
  - the `test_r039_...` tests in `tests/test_startup.py` and
    `tests/test_serve.py` that hold the refusal are replaced. The new tests
    assert that a stage A eval set starts in production;
  - the environment and synthetic-passage tests keep their meaning under
    R-017;
  - a new `test_r039_...` checks that while no case names R-001 with a
    judged check, `evals/DISCLOSURES.md` says that no judge measures R-001
    or R-008.

### What does not change

- **C-005.** Rule C005-8 already allows it: "A project that wants to deploy
  before a judge is verified uses fixed checks only."
- **C-006.** Its version stays `0.x` until the service is first deployed
  (R-039). That still holds under the new wording.
- **The eval set.** No case and no threshold changes.
- **The brief.** G-5 stays as written and is met in part until stage B
  (OQ-085, question 4).
- **Outside this folder.** D-068 says `ask-boris` is not deployed before a
  verified judged check. It is the coordinating session's to change (P-012).

## S-67: the image is built from the repository's root

Approved by the owner in chat on 2026-12-08: "Yes, write it", in reply to
"Write the Dockerfile with the repository root as build context?". Changes
docs/design.md only ("Image", the row of C-001); no requirement changes.

Why: the service must install `platform/lib/python` at the same commit
(C-009, rule C009-1), and that folder lies outside `ask-boris/`. Two ways
were put to the owner:

- (a) the build context is the repository's root, with the Dockerfile in
  this folder, as platform's own probe is built from `platform/`;
- (b) the build context stays this folder, and the library is installed
  from GitHub at the commit being built, which relies on a Railway build
  variable and on the network during the build.

The owner chose (a). The Dockerfile is `ask-boris/Dockerfile`. On Railway
it needs the service's root folder to be the repository's root, which
platform's plan sets today to this folder. That is asked of platform
(OQ-039, P-010 (p)).


## S-68: the production index update is the release command

Approved by the owner in chat on 2026-12-08: "Approve as drafted". Changes
docs/design.md and ADR-0004 only; no requirement changes. The requirements
the command meets already exist: R-017, R-018, R-019, R-024 (its exception
for the update, S-18), R-041 and R-047.

Why: platform answered OQ-043 with its R-083 and ADR-0010 (workspace pull
requests 286 and 287). A gate job, `release (ask-boris)`, runs in the
`production` environment once per version, after this project's eval run
passed and before Railway deploys it. If the job fails or is skipped,
`gate` fails and the previous version keeps serving. The owner chose
platform's option 1: the update's model calls count in production's
share, and this project caps its own run. That is ADR-0004's preferred
option 1, so the decision stands. What changes is that the command runs
from this folder on platform's runner, not from the image, and this
project builds it (T-21).

1. **The command.** `python -m ask_boris.release`, a new module of this
   package, named in `platform.yaml` as `release: sh scripts/release.sh`.
   That script refuses when `EVALS_VENV` is not set and otherwise runs the
   module from that environment, which platform's job builds with
   `evals/bin/install.sh ask-boris`, as for the eval run. In this order,
   stopping at the first failure:
   1. Settings: it reads `PLATFORM_ENVIRONMENT` and `DATABASE_WRITER_URL`
      and nothing else of its own. It refuses any environment other than
      `production`: in development the update is the eval set's
      preparation. It never reads `DATABASE_URL`. Model calls go through
      platform's library, which reads its own settings.
   2. Sources: the pin file and the pinned sources from GitHub, without a
      key, as production reads them, so no synthetic source (R-017).
   3. Version: the computed index version against `sources/index-version`;
      if they differ it stops before any model call or database connection
      (R-018).
   4. Maximum: the embedding rate from `platform/config/models.yaml` at the
      same commit, and the maximum by R-019's rule: 600 units on
      2026-12-07, never more than 750.
   5. Migration, as the writer role. It may run again and only adds
      (C011-18), so the version still serving keeps working if a later
      step fails.
   6. Update: the index updater with synthetic passages refused. It embeds
      only what is missing, completes the version, then removes old
      versions under the same lock (R-019, R-047). An already complete
      version makes no call and removes nothing.
   7. Report: one line per step (the version, the passages, the texts
      embedded, the units used, the versions removed). Never a setting's
      value, an address or a passage's text: platform keeps the job's
      output for 14 days.

   Exit status 0 when the version is complete, nothing to do included; 1
   when the update failed (its maximum, a refused call, a model or database
   fault); 2 when it did not start (a setting, an invalid source, a
   different version). On a refusal or at its maximum it stops and does not
   call again (C-009, rule C009-18). A run that is cut off keeps what it
   committed, and the next release continues. No telemetry setup of its
   own: R-033 is per request, and the release is not one.
2. **Where it runs.** On every merge that redeploys the service (this
   folder, its `build_paths`, `platform/lib/` or `.github/`): platform's
   job on `main`, after the eval run passed. When the sources did not
   change the version is already complete and it makes no model call. For
   the first deploy: platform's hand-started `release.yml`, at the owner's
   word, before the Railway service is created; that run embeds everything,
   an estimate of about 382 units, within the maximum of 600. Not in the
   image: the image keeps its own version check at build (R-018), and both
   check against the same recorded file at the same commit.
3. **When `release:` goes into `platform.yaml`.** With the go-live change,
   not before. Once named, every push to `main` that touches this project
   runs it, and until production's database and keys exist the release
   fails, and `gate` on `main` with it. So it goes in after platform's field
   is on `main` (pull request 287), the command exists, and the go-live keys
   are in place, in the same change as the `keys` names, at the owner's
   word.
4. **Tests, written before the code (T-21).** `tests/test_release.py`, on
   the in-memory store and a fake of the library: a different recorded
   version stops before any call or connection (R-018); any environment
   but production is refused and no synthetic source is read (R-017); the
   maximum follows R-019's rule, and reaching it fails with the version
   incomplete and what was embedded kept (R-019); old versions are removed
   only after a completed update (R-047); the writer key is read and the
   serving key never, and a missing key is named without a value (R-024);
   an index already at the version makes no call (R-018). With the
   `release:` line, a test in `tests/test_description.py` that the command
   runs a script that exists (R-025).

Cost: drafting and building make no model call. The first real release
uses about 382 production units, at go-live.

## S-69: the first release runs on the merge that names it

Approved by the owner in chat on 2026-12-09: "Approve S-69". Changes
docs/design.md only; no requirement, test or eval case changes.

Why: S-68 had the owner start the first release by hand with platform's
`release.yml`, before the Railway service was created. Platform chose
another order (its record, workspace pull request 303): the service `api`
was created empty, with no repository connected and nothing deployed;
production's keys were set; the merge that adds `release:` and `keys:` to
`platform.yaml` runs the first release through the gate's release job, as
for every later version; and the repository is connected to `api` at the
owner's word only after that release passed. The index is still complete
before anything serves, which S-68 required; only the first release's
path changes.

1. "Updating the index", "Where it runs": the sentence on the first
   deploy now says the first release ran on the merge that named the
   command, with the service created empty before it and nothing serving
   until the repository is connected after the release passed.
   Platform's `release.yml` remains for a run by hand.
2. "Deployment and operations", "Description": the serving role's key is
   named, `DATABASE_URL` (C011-8), in place of "whose name C-011 is to
   give".

Cost: the amendment makes no model call. It is in the go-live pull
request (workspace pull request 304), whose merge runs the eval run (about
260 development units) and the first production release (about 411
production units, at most 650).

## S-70: a question log in production

Approved by the owner in chat on 2026-12-09: "Approve S-70". Asked by the
owner through the coordinating session ("Also we need like a log of what
messages we have sent and answers should we have that? I guess? Send this
to the other session make the decision"); this project recommended option
(e) of the coordinating session's list (OQ-086). It changes R-026 and adds
R-048. BRIEF.md changes with it ("Out of scope", "Constraints",
"Cross-project decisions"), approved by the owner in chat with C-006 1.1
("Approve both"). It needs, outside this project: D-049 amended by the
coordinating session with the owner; C-006 version 1.1, agreed by the
site on 2026-12-09 (its S-16, approved by the owner, workspace pull
request 331) and applied with this amendment; and the site's pages, which
the site builds.

Why: on 2026-12-09 the first live answer carried a claim its sources do
not support. It passed every fixed check, and only a person reading it
caught it. No judge is verified (evals OQ-072), and the day's numbers say
only that a question was answered.

1. **R-026** now keeps question and answer text out of everything but the
   question log, and out of the log while it is off. Its first acceptance
   criterion holds with the log off; a second says where the text is with
   it on. Earlier turns are never kept.
2. **R-048, new: the question log.**
   - **What it keeps,** in production and only while switched on: the
     question, the rewritten query, the result's kind and text, the cited
     links, the index version and the hour.
   - **What it never keeps:** an address, a hash of one, an earlier turn's
     text, or an identifier of the visitor.
   - **How long:** 14 days, a starting value.
   - **Who reads it:** only the writer role. The serving role adds rows and
     cannot read them.
   - **Writing:** a failed write leaves the visitor's result unchanged.
   - **Switching on:** off by default, switched on at the owner's word,
     after the site's page says what is kept before the first question.
3. **R-032 is unchanged:** no visitor's question becomes an eval case. A
   case drawn from the log is the owner's own rewrite.

Considered and not chosen:
- (a) nothing kept, as before;
- (c) the question and the result kind only, which misses a fault in the
  answer;
- (d) text only for flagged answers: no fixed check flags today's kind of
  fault, and a judge can flag only text that was kept;
- (f) opt-in per question, the fallback if a notice is not enough.

Cost: no model call. The design is amended after this approval, and the log
is built with tests first and with the switch off.

## S-71: the question log in the design

Approved by the owner in chat on 2026-12-09: "Approve S-71". It changes
docs/design.md and corrects two criteria S-70 wrote, which designing the
log showed could not be met as written.

1. **R-048, second criterion.** S-70 logged every result but
   `invalid_request`. The design opens no database connection for a
   request on which no model call was answered (S-30; C-011, rule
   C011-22), so the database never wakes for a refused request. The log
   now holds exactly the questions the day's numbers count: those with at
   least one model call answered (S-32). Questions refused before any call
   were never answered, and telemetry still counts them.
2. **R-026, second criterion.** S-70 said an earlier turn's phrase is in
   nothing stored. But the rewritten query, which R-048 keeps, exists to
   carry what a follow-up refers to: "What did he learn building it?"
   becomes "What did Boris learn while building cross-shop?". An earlier
   turn's text may now reach the log only as far as the rewrite repeats
   it. Nothing else of an earlier turn is kept, only their number.
3. **docs/design.md.**
   - **"A question":** the entry is written in the day's counts'
     connection, after they are committed, in its own transaction, within
     the same 5 seconds. A failure is given up and counted in telemetry
     with no text.
   - **"Data":** the table `question_log`, and `purge_question_log()`, a
     function the writer role owns, which deletes entries older than 14
     days.
   - **Rights:** the serving role may only insert and run the purge.
   - **"The release command":** it also runs the purge, so a deploy
     clears old entries when no question has come.
   - **Settings:** `QUESTION_LOG`, on only when exactly `on` in
     production.
   - **The owner's command:** `python -m ask_boris.question_log`, with
     `list` and `delete`. It refuses CI and prints no address.
   - A row each in "How each requirement is met", "Test strategy" and
     "Risks".
   - Task T-22.

Considered and not chosen: a daily purge from platform's scheduled
workflow, which would need the writer key in that job and platform's
agreement.

Cost: no model call. The pull request that writes S-71 and the one that
builds T-22 each start an eval run, about 260 development units.

## S-72: the question log, after its review

Approved by the owner in chat on 2026-12-09: "Approve S-72". From the
coordinating session's review of workspace pull request 318 at 7414ce2.
Applied in that pull request before it was merged.

1. **The 14 days hold on a quiet site.** The purge ran only with a new
   entry or a release, so with no question and no deploy an entry could
   stay for weeks, against R-048, D-049 and the site's "After 14 days they
   are deleted".
   - **A daily purge**, which does not depend on traffic, now runs too: a
     scheduled job in the `production` environment, which platform is
     asked to build.
   - **The rule:** every purge deletes an entry whose hour is 13 days old
     or more. The hour is cut down, so it is never later than the real
     time, and a daily purge removes every entry between 13 and 14 days
     after it was written.
   - **R-048** says "no later than 14 days" and gains a criterion. The log
     is switched on only once the daily purge runs.
2. **Deletion on request is a requirement.** R-048 states that the owner
   deletes an entry on a visitor's request, by its id or by its text and
   day, with a criterion, as D-049 and C006-15 promise.
3. **Earlier turns.** R-048's "no earlier turn's text" now carries the
   exception S-71 made in R-026, the words the rewritten query repeats.
   C006-12 and C-006's conformance row say the same, with the site's note.
4. **C006-12 lists every field R-048 keeps:** the index version and the
   number of earlier turns are added.
5. **Smaller corrections:**
   - R-048 names C006-15;
   - its "Why" adds that no logged text becomes a judge label (D-049);
   - a full stop in the design's HTTP layer row.
6. **docs/design.md:**
   - the 13-day rule in the table's notes and in "A question";
   - the command's `purge` subcommand, the only one allowed in a job;
   - "The daily purge" under "Deployment and operations";
   - the R-048 and T-22 rows.

Considered and not chosen: a scheduled job inside the database
(`pg_cron`). Neon runs it only while its compute is awake, and the
database is platform's (D-054).

Cost: no model call.

## S-73: the purge at 12 days

Approved by the owner in chat on 2026-12-09: "Approve S-73". Asked by the
owner in platform's chat when approving platform's daily purge ("Approve,
ask for 12 days"; platform S-18, R-084; C-011 version 1.1, rule C011-23).
Applied in workspace pull request 341 before it was merged.

Why: platform's daily run is at 00:05 UTC. At 13 days, an entry could be
almost 14 days old when that run removes it. So a run more than about 50
minutes late, or one GitHub drops, on a day with no question and no
release, would leave entries past the 14 days the site promises.

At 12 days, the first daily run after an entry's hour turns 12 days old
removes it. The hour is cut down, so it is never later than the real time,
and the entry is at most 13 days old when removed. A run a day late or one
dropped still keeps it under 14 days, as C011-23 asks of a consumer.

It changes R-048's purge criterion ("12 days old or more") and the design's
text. In the code it changes `question_log.PURGE_AFTER` and the tests of
T-22, with one more test that a day-late run keeps the 14 days. No eval
case or threshold changes.

## S-74: a failed purge does not fail the release

Approved by the owner in chat on 2026-12-09: "Approve S-74". From the
coordinating session's review of workspace pull request 341. Applied in
workspace pull request 349.

The release command ran the question log's purge inside its main step, so
a failed purge failed the release and held back a complete index version
for a housekeeping step of the log. The purge now runs on its own after the
update. A failure is reported by its kind only
(`release: question log purge failed: <kind>`), and the release still
completes. The 14 days still hold: each new entry triggers its own purge,
and platform's daily purge runs (C-011, rule C011-23).

It changes docs/design.md, "The release command", step 7. No requirement,
eval case or threshold changes.

## S-75: the service is retired

Proposed 2026-12-22, in the pull request that applies it; it is approved
when the owner approves that pull request's text in chat. From D-078: the
owner had the service shut down once the portfolio stopped calling it
(site S-20). The owner confirmed deleting it in chat on 2026-12-22 ("Obriši
i pripremi PR").

Done on Railway the same day, before this change: the service `api`, its
address, its deploy history and the keys set on it were deleted. The
production database, the code, the eval set and the published results were
not touched.

1. **Description.** `platform.yaml` has the target `none` (C-001). It names
   no memory budget, keys, build paths or release command, which that
   target refuses, and no eval command, because no deploy depends on the
   result and each run uses the day's model allowance.
2. **R-025** (the gate): the description names the test command and says
   that nothing is deployed. Its criteria on the eval command and on a
   failed run apply again if the service is ever deployed.
3. **R-023** (memory) and **R-024** (sleeps when idle) apply to a deployed
   service, so they are not in force while there is none. The tests of
   R-024 stay, since they prove the code.
4. Every other requirement describes the code as built and is unchanged.

To bring it back: restore the earlier `platform.yaml`, create the Railway
service from platform's plan and set its keys again.

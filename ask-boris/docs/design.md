# Design: ask-boris

- Status: Approved 2026-12-05
- Spec: approved 2026-12-04, amended the same day (S-1 to S-17) and on
  2026-12-05 (S-18 to S-24, and S-26 and S-27)
- Amended: 2026-12-05, changes S-25 and S-28 to this design, approved by
  the owner in chat: a unit too long for a passage is cut again
  ("Passages"), and a bracket is citation-like only when it holds a digit
  (the line grammar). S-26 and S-27 change the spec; the places they touch
  here are marked. The text of each is in spec-amendments.md
- Amended: 2026-12-06, with spec amendments S-29 to S-32, approved by the
  owner in chat: no database connection is opened before a model call of
  the request was answered (platform's draft C-011, rule C011-22). The
  ready check reads no database; the index is asked for at retrieval; a
  question records the day its version was used; the day's numbers get a
  row only for a question a model answered. The places are marked
- Amended: 2026-12-06, with spec amendments S-33 and S-34 and C-006
  version 0.6, approved by the owner in chat, on the site's points
  (OQ-062): every response is readable by the site's one origin; the
  fake needs only Python's standard library and can be started with a
  delay; the example questions file has the form C006-14 gives. The
  places are marked
- Amended: 2026-12-06, changes S-35 and S-36 to this design, approved by
  the owner in chat: how an eval case names a source, so that cases
  survive a move of the pin ("An eval run"); and the profile is read at
  the pin of this repository, not at the commit being built ("Data"). The
  places are marked
- Amended: 2026-12-06, change S-37 to this design, approved by the owner
  in chat with the addition to C-005, rule C005-16, that tells an entry
  point it is called by a dry run: which index the entry points use ("An
  eval run")
- Amended: 2026-12-07, changes S-38 to S-43, approved by the owner in
  chat, so that this design meets platform's C-011 version 0.2: at most
  five connections at once; five seconds for the write of the day's
  counts, with the result at second 55 and no call started with less
  than 28 seconds left; what the database keeps; what is rebuilt and what
  may be lost; the serving role's rights table by table; where the
  store's tests get a Postgres. The places are marked
- Amended: 2026-12-07, with spec amendment S-44, approved by the owner in
  chat: this repository's change logs and open-question files are not
  indexed ("Data"; "It is capped")
- Amended: 2026-12-07, change S-46 to this design, approved by the owner in
  chat (OQ-053): a passage is weighed as platform's library weighs it,
  and no answering call is sent above 3,000 estimated tokens. The
  passage estimate corrected (OQ-047)
- Amended: 2026-12-07, changes S-47 to S-50 to this design, approved by
  the owner in chat after the first real eval run ("Take them all";
  OQ-071, OQ-072 (a), OQ-074, OQ-075 (a)): text search by rare words;
  another repository's name in its passages' trail; the answer as JSON;
  the scope rules' budget and content
- Amended: 2026-12-07, changes S-51 to S-53 to this design, approved by
  the owner in chat after the second real eval run ("Take them all";
  OQ-077 (a), OQ-078, OQ-079 (a)): the JSON answer read leniently; the
  scope rules test the language first and include hiring questions;
  retrieval cases measured by document
- Amended: 2026-12-07, change S-54, approved by the owner in chat after the
  third real eval run ("Yes, both"; OQ-080 (a), (b)): an answer case's
  citations are checked by document ("An eval run")
- Amended: 2026-12-07, change S-55 to this design, approved by the owner
  in chat (OQ-081): at most 2 passages of one document are chosen
  ("Retrieval")
- Amended: 2026-12-07, changes S-56 and S-57 to this design, approved by
  the owner in chat after the fourth real eval run ("Yes, all of it";
  OQ-082 (a), (c)): a rewrite adds nothing from the earlier turns; a
  question with no earlier turns is retrieved as asked
- Amended: 2026-12-07, change S-58 to this design, approved by the owner
  through the coordinating session ("Yes, ask it"; OQ-076): a command that
  looks at one answer case ("An eval run")
- Amended: 2026-12-07, change S-61 to this design and the spec, approved
  by the owner through the coordinating session after the sixth real eval
  run ("okay yea maybe go with those three parts"): the merged order's
  constant is 5; amendment logs are not indexed; a header of metadata
  alone joins the section after it ("Retrieval", "Data", "Passages")
- Amended: 2026-12-07, change S-62 to this design, approved by the owner
  through the coordinating session after the seventh real eval run
  ("yes", to parts 1 and 2): the profile is not held to the per-document
  cap; up to 8 passages within the same budget ("Retrieval")
- Amended: 2026-12-08, change S-63 to this design, approved by the owner
  through the coordinating session after the eighth real eval run ("Yes,
  ask it"): a reply cut at the output limit is read up to the cut and not
  retried; 6 passages again; each line of an answer answers the question
  ("Retrieval", "Call 2")
- Amended: 2026-12-08, change S-65, approved by the owner through the
  coordinating session ("Yes, approve S-65 and merge 268"): this project
  agrees to C-016, eval disclosures ("Interfaces to other projects")
- Amended: 2026-12-08, with spec amendment S-66, approved by the owner in
  chat ("Approve as drafted"): go-live on the fixed checks. It touches "Start", "In the image", "Railway settings", "Going live", the
  first risk, the row of R-039 and the tasks T-17 and T-20
- Amended: 2026-12-08, change S-67, approved by the owner in chat ("Yes,
  write it"): the image is built with the repository's root as build
  context ("Image", the row of C-001)
- Amended: 2026-12-08, change S-68, approved by the owner in chat
  ("Approve as drafted"): the production index update is this project's
  release command, run by platform's release job (platform R-083,
  ADR-0010). It touches "Where it runs", the new "The release command",
  "Description", "Going live", the rows of R-018, R-019, R-024, R-041 and
  R-047, the tasks T-17 and T-21, and OQ-043
- Amended: 2026-12-09, change S-69, approved by the owner in chat
  ("Approve S-69"): the first release runs on the merge that names it in
  the description, after the service `api` was created empty, not by hand
  with `release.yml` before the service exists ("Where it runs"); the
  description's serving key is named, `DATABASE_URL` ("Description").
- Amended: 2026-12-09, change S-71, approved by the owner in chat
  ("Approve S-71"): the question log of SPEC.md R-048 (S-70). It touches
  "Components", "A question", "The release command", "Data", "How each
  requirement is met", "Test strategy", "Deployment and operations",
  "Risks" and the task breakdown (T-22)
- Amended: 2026-12-09, change S-72, approved by the owner in chat
  ("Approve S-72"), from the review of the question log: a daily purge
  that does not depend on traffic, the 13-day rule that keeps every entry
  under 14 days, and deletion on request as part of R-048
- Amended: 2026-12-09, change S-73, approved by the owner in chat
  ("Approve S-73"): the purge removes entries 12 days old, not 13, so a
  daily run up to a day late, or one dropped, still keeps every entry
  under 14 days (C-011, rule C011-23)
- Amended: 2026-12-09, change S-74, approved by the owner in chat
  ("Approve S-74"): a failed question log purge in the release command is
  reported by its kind and does not fail the release ("The release
  command")
- Last updated: 2026-12-09
- Revised: 2026-12-05, four times, after rounds of independent review. What
  changed, finding by finding, is in ../CHANGELOG.md.
- Rests on amendments S-18 to S-24 to the spec and to C-006, which the
  owner approved in chat on 2026-12-05 and which are written into SPEC.md
  and C-006 version 0.3. Where a part of this design exists because of one,
  the place is marked with its number.

How `ask-boris` is to be built to meet ../SPEC.md. Approved by the owner
in chat on 2026-12-05, with the four decision records in `adr/`. No code
and no test exists yet.

How to read it:

- "Depends on" marks something another project has not provided yet. The
  design says what it needs and does not assume the answer.
- "Estimate" and "not measured" mark figures nobody has measured.
- Choices with a real alternative have a decision record in `adr/`. All
  four were accepted with this document.
- Figures about Railway come from platform's records on `main`
  (platform/CHANGELOG.md and platform/OPEN_QUESTIONS.md OQ-063, read on
  2026-12-05): its sample service wakes from sleep in about 1.2 seconds, is
  asleep after 8 minutes idle, and runs with limits of 0.5 vCPU and 500 MB.
  That service is a small Go program; nothing has been measured for a
  Python service.

## Summary

One small Python service, `api`, on Railway. It holds no state. For a
question it makes at most three text calls through platform's library,
normally two: a small call that decides whether the question is in scope
and turns a follow-up into a question that stands alone, and one answering
call over passages retrieved from the index. Everything a model returns is
checked by code, line by line, before it is shown: a statement without a
real citation is dropped, and an answer left with nothing becomes "does
not know".

The index is a set of passages in Postgres with their embeddings and a
text-search column, searched both ways and merged (ADR-0002). It is built
from sources pinned to exact versions in one file in this folder, this
repository included (ADR-0003), so a citation always opens the text the
answer was based on.

Every commit records its index version, computed from its passages, in a
file that tests, the eval run, the image build and the deploy step all
check. The serving process only reads the passages of its own version. Writing
them is a separate step that runs before a new version serves, outside the
serving process (ADR-0004).

The same code answers visitors and eval cases. The harness calls it in
process through entry points; the service calls it behind the two requests
of C-006.

## Components

```mermaid
flowchart TB
    page["Ask page<br/>(site, visitor's browser)"]
    harness["Eval harness<br/>(evals, in CI)"]
    deploy["Deploy step<br/>(platform's, before a version serves)"]

    subgraph service["ask-boris service: api (serving process)"]
        http["HTTP layer<br/>C-006, origin check, limits on input"]
        pipeline["Pipeline<br/>scope, retrieve, answer, verify"]
        results["Result builder<br/>seven kinds, wording"]
        retriever["Retriever<br/>vector and text search, merged"]
        store["Index store<br/>reads its own version only"]
        numbers["Daily numbers<br/>counts only"]
    end

    subgraph offline["Never in the serving process"]
        sources["Source reader<br/>pinned versions"]
        chunker["Chunker<br/>passages, status marks, version"]
        updater["Index updater<br/>embeds what is missing"]
        entry["Eval entry points<br/>answer, retrieve, prepare"]
    end

    lib["platform library<br/>models, telemetry (C-009, C-002)"]
    db[("Postgres with vector search<br/>(platform, C-011)")]

    page -->|C-006| http
    http --> pipeline
    pipeline --> retriever
    pipeline --> results
    retriever --> store
    store -->|read role| db
    numbers --> db
    http --> numbers
    pipeline -->|text calls, embeddings| lib
    harness -->|C-005| entry
    deploy --> updater
    entry --> pipeline
    entry --> updater
    sources --> chunker --> updater
    updater -->|writer role| db
    updater -->|embeddings| lib
```

| Component | What it does | Does not do |
| --- | --- | --- |
| HTTP layer | The two requests of C-006. Refuses a foreign origin, a body not declared as JSON and an oversized request before anything else. Reads the visitor's address with platform's helper. Enforces the 60 second end. Writes the question log when it is on (R-048, S-71) | Decide anything about the answer |
| Pipeline | The steps of one question, in a question of platform's library, against a deadline. Keeps the list of its calls | Know about HTTP or the harness |
| Retriever | Embeds the query, searches the index two ways, merges, picks passages within the token budget | Call a text model |
| Result builder | Turns what the pipeline found into one of the seven results with its wording; checks every line's citations, the length | Call anything |
| Index store | An interface with two implementations: Postgres, and one in memory for tests and dry runs. In the serving process it can only read, and stamp the day its version was last used | Hold a connection after the step that opened it |
| Source reader | Reads the pinned sources: repositories at a commit, the profile, synthetic sources | Reach anything not in the pin file |
| Chunker | Cuts a source into passages, marks each with its status, computes the index version | Embed |
| Index updater | Writes the passages of one version, embedding only texts with no stored embedding. Can be stopped and run again | Run in the serving process; delete another version's rows |
| Eval entry points | `answer`, `retrieve`, `prepare` for the harness; report every call | Catch a refusal of platform's library |
| Daily numbers | Adds one question's counts to the day's row | Store text, an address or anything about one visitor |

Language and libraries: Python 3.12 (D-053); Starlette and Uvicorn for
HTTP; psycopg 3 for Postgres; PyYAML; `portfolio-platform` from
`platform/lib/python` at the same commit (C-009, rule C009-1). The code is
one installable package, `ask_boris`. No model framework: the pipeline is
two calls and plain code.

## Main flows

### A question

```mermaid
sequenceDiagram
    actor V as Visitor's browser
    participant H as HTTP layer
    participant P as Pipeline
    participant L as platform library
    participant R as Retriever
    participant D as Postgres

    V->>H: POST /v1/questions (question, earlier turns)
    H->>H: origin, content type, sizes (R-038, R-011)
    H->>H: address from the host's header (R-027)
    H->>P: handle, inside one question (R-028), deadline set
    P->>L: text call 1: in scope? standalone question
    alt not in scope, or not English
        P-->>H: declined
    else in scope
        P->>R: retrieve
        R->>L: embed the standalone question
        R->>D: is this build's index version complete? (S-30)
        R->>D: vector search and text search, this version only
        D-->>R: passages
        R-->>P: up to 6 passages, with status marks
        alt nothing relevant retrieved
            P-->>H: does not know
        else
            P->>L: text call 2: answer from these passages
            P->>P: verify each line's citations, length
            P-->>H: answered, or does not know
        end
    end
    H->>D: add to the day's counts, if a model call was answered (R-034, S-32)
    H-->>V: one whole result (R-012)
```

Details that matter:

- **Is the index there?** No database connection is opened before a
  model call of the request has been answered (S-30; platform's draft
  C-011, rule C011-22): a connection keeps the database awake, and a
  request that a limit refuses, or that is declined, must not cause one.
  So the pipeline's one database connection is opened at retrieval, after
  call 1 and after the embedding. Retrieval asks, before it searches,
  whether the index holds this build's version, complete. If it does not, or the database cannot be reached
  within 5 seconds, the result is "unavailable" and no further model is
  called; call 1 was made and stays counted. Without this check, an empty
  search would be mistaken for "does not know". The same connection
  records the day the version was used, at most once a day (R-047, S-31),
  and is closed at the end of retrieval.
- **Limits on the database.** Connecting and every query have a limit of 5
  seconds, and the pipeline starts no query with less than 10 seconds of
  the 60 left, so none of its reads can still be running when the response
  is due. A question uses at most two connections: the pipeline's, and a
  second, short one for the single write of the day's counts, which the
  HTTP layer makes just before responding. That write has 5 seconds, its
  connection included (S-39; C-011, rule C011-13).
- **The question log** (R-048; S-70, S-71). Only in production, and only
  while the setting `QUESTION_LOG` is `on`. It is written in the same
  short connection as the day's counts, just before responding, so it
  adds no connection, no wake and no wait: the day's counts are written
  and committed first, then a second transaction on that connection
  inserts one row into `question_log` and calls `purge_question_log()`,
  which deletes every entry whose hour is 12 days old or more (S-72,
  S-73).
  Both share the 5 seconds of that connection. If the log's transaction
  fails or runs out of time it is given up: the day's counts stand, the
  visitor's result is unchanged, and telemetry counts `question_log_failed`
  with no text. So exactly the questions the day's numbers count are
  logged: one on which no model call was answered opens no connection and
  writes no entry (S-32, S-71). The pipeline hands the HTTP layer the
  rewritten query (none for a declined question) and the cited links; the
  HTTP layer holds the question, the result's kind and text, the number
  of earlier turns and the build's index version. Earlier turns' text is
  never written; their words can reach the log only inside the rewrite,
  which exists to carry them (R-026, S-71).
- **At most five connections** (S-38; C-011, rule C011-14). The process
  holds at most 5 database connections at once, counted across every
  request. A request that needs one waits for a free place, and the
  waiting counts toward the 5 seconds allowed to connect. If no place
  frees in time, it is treated as the database not being reachable: at
  retrieval the result is "unavailable", and the write of the day's
  counts is given up and counted in telemetry. There is one process
  (C-001, one service). A second replica would need this number shared
  between the replicas first. In development, the eval run's cases are
  called one at a time (C-005), so they hold one connection.
- **Call 1, scope and rewrite.** Input: the rules (at most 400 estimated
  tokens; S-50), the question, and the most recent earlier turns that fit
  2,800 characters; older turns are left out. That is at most about 1,250
  estimated tokens, under the 1,500 at which platform labels a call
  `medium` (C009-10), so it stays `simple`. The rules name what is in
  scope (Boris, his work, rate, availability, location and contact; the
  portfolio projects and ask-boris by name; his other repositories by
  name; hiring questions such as work permits, visas, contract terms and
  start dates; S-52), test first whether the question is written in
  English, whatever it is about (S-52), say that a rewrite only resolves
  what the question refers to and adds nothing else from the earlier
  turns (S-56), and show one example of each output (S-50). `max_output_tokens` is 100. Output: one line, either
  `DECLINE` with a reason code (out of scope, not English) or `QUERY`
  followed by the question rewritten to stand alone. Plain text, parsed by
  code; a line that is neither is treated as a fault of that call. The
  rewritten question is cut to 300 characters by code before it is used.
  Earlier turns are used only here, and only as context for the rewrite
  (R-009, R-030).
- **Retrieval.** One embedding of the question: as the visitor asked it
  when there are no earlier turns, the rewritten question for a follow-up
  (S-57). The answering call is always given the rewrite (R-030). The index is
  searched by vector distance and by text search, 20 passages each, only
  among the passages of this build's index version, and the two lists are
  merged by rank (ADR-0002): a passage scores 1 / (5 + its rank) in each
  list that holds it, so the first of one list outranks a passage both
  lists hold only in their middle (S-61). The text search leaves out common English
  words (a fixed list) and ranks a passage by the sum, over the other
  words of the question it holds, of how rare each is among the version's
  passages: the natural logarithm of one more than their number over the
  number that hold the word. Ties go by passage hash; both stores rank alike (S-47).
  Passages are taken in merged order, at most 2 of one document (S-55)
  except the profile, whose sections are separate facts the owner wrote
  to be answered from (S-62), until 6
  are chosen (8 under S-62; back to 6 with S-63) or 2,000 estimated tokens are filled, a passage counted as
  platform's library counts it: its characters as JSON, divided by 4
  (S-46). The question's database
  connection is closed at the end of this step. For the eval entry point
  `retrieve`, the result is the distinct documents in that order, each
  once (R-036; S-53).
- **Nothing relevant.** If the best passage's vector distance is beyond a
  cut-off and the text search found nothing, the result is "does not know"
  with no second call. The cut-off is a setting; its value is found in the
  first measured eval runs (OQ-033).
- **Call 2, the answer.** Input: the rules, the rewritten question and the
  numbered passages, each with its title, section and status mark: at most
  about 2,700 estimated tokens, under the 3,000 of R-021. Before the call
  the pipeline estimates the request as the library will; while it is
  over 3,000, the last passage is left out (S-46).
  `max_output_tokens` is 400. The call asks for its answer as JSON
  (`response_format` `json_object`; S-49), which platform labels `medium`
  (C009-10): either `{"unknown": true}`, or `{"lines": [{"text": ...,
  "marks": [1, 2]}], "not_covered": false}`. Code turns it into the line
  form below, one statement to a line with its marks at its end, `NOT
  COVERED` as its own line when `not_covered` is true, `UNKNOWN` for
  `unknown`; a line with no marks is left out. So the verification below
  is unchanged. The reply is read leniently (S-51): the first complete
  JSON object in it, whatever stands around it (a code fence, text before
  or after), and a mark written as a number in a string counts as that
  number. A reply holding no such object is a fault of the call (R-040).
  A reply the output limit cut (`finish_reason` `length`) is read up to
  the cut instead: the whole line objects of its `lines` array before the
  cut are the answer, and verification and R-037's 1,200 characters apply
  to them as to any answer. Such a reply is not retried, since at
  temperature 0 a retry repeats the same cut; one with no whole line is
  "unavailable" (S-63). The rules also say that each line answers the
  question, and that what the passages say that the question does not
  ask about is left out (S-63).
- **Verification, in code, line by line.** The unit is the line, so no
  rule for where a sentence ends is needed. The grammar:
  - *A control line.* A line whose first word or words, after an optional
    list prefix, are `UNKNOWN` or `NOT COVERED` in capitals exactly as
    written here, followed by the end of the line or by a character that
    is not a letter. `Unknown fields are refused [2].` and `Not covered by
    the spec is ... [1].` are ordinary lines; `UNKNOWN.` and
    `NOT COVERED: the rest [1]` are control lines. This rule is applied
    first and wins over every other: whatever else stands on a control
    line, marks included, is discarded. Later lines are read as usual.
  - *A mark group* is a pair of square brackets holding only whole numbers
    separated by commas and spaces: `[1]`, `[1, 2]`. `[1][2]` and
    `[1] [2]` are two groups. A range such as `[1-3]` is not accepted.
  - *A citation-like bracket* is any pair of square brackets holding at
    least one digit and otherwise only digits, spaces, commas and hyphens.
    `[1,000]` and `[1-3]` are citation-like; `[0.2]`, `[draft]`, `[]` and
    `[ ]` are ordinary text (S-28).
  - *A statement line* is: an optional list prefix (`-`, `*`, or a number
    with `.` or `)`), then text, then one or more mark groups, then
    optionally one closing mark of punctuation (`.`, `;`, `,`, `:`, `!`,
    `?`). So `An answer [1].` is a statement line, as in C-006's own
    example, and so is `It does X.[1]`, where the full stop stands before
    the mark. A line whose marks are not at its end, such as `It does X
    [1], and also Y.`, is not a statement line.
  - A statement line is **kept** only if every number in its mark groups
    is the number of a passage that was sent, and it holds no
    citation-like bracket outside those trailing groups. Otherwise the
    whole line is dropped. So a mark in the middle of a line, a mark for a
    passage that was not sent, a range, and a "[1]" copied from a passage
    each drop the line.
  - Any other line is dropped, and what it takes with it depends on how it
    ends:
    - It ends a sentence (`.`, `!` or `?`): it is dropped alone.
    - It ends with `:`: it is a lead-in to a list. It is dropped together
      with every line directly after it that has a list prefix, kept or
      not. Otherwise `It does not:` followed by `- store text [1]` would
      show "store text" with its meaning turned round.
    - It ends any other way, a comma or semicolon included: it is the
      first part of a statement broken over lines. It is dropped together
      with every following line up to and including the first one that is
      a statement line or ends a sentence, however many lines that is. So
      the tail of a broken statement is never shown alone.

  What follows from the lines:
  - Any `UNKNOWN` line: the result is "does not know", whatever else was
    written. No line kept: the same (R-001 to R-003, R-005).
  - Any `NOT COVERED` line, with at least one line kept: the result
    builder appends one fixed sentence of its own, "My sources do not
    cover the rest of this question." It names no part. Naming it would
    mean showing text that ends in no mark (R-002, R-030), so R-001's
    third criterion asks for exactly this fixed sentence (S-22). It
    appears only when the model writes that line, which code cannot make
    it do.
  - Length (R-037): the fixed sentence, when present, is counted first and
    is never left out. Kept lines are then added in order while the text
    stays within 1,200 characters; the rest are left out. If not even the
    first line fits, the result is "unavailable".
  - The text shown is the kept lines, each without its list prefix, joined
    by a space. Marks are renumbered from 1 in the order they first
    appear and written as single groups (`[1][2]`). Each line is written
    as its text, its marks, then a full stop: punctuation that stood
    before or after the marks is replaced by that one full stop, so
    `It does X.[1]` is shown as "It does X [1]." The citation list follows
    the new numbering. The list is
    built from the index's own record of each passage, never from model
    output, so a link cannot be invented (R-004).
  - What this guarantees, and what it does not: every line shown ends
    with a mark for a passage that was really sent. Code cannot tell
    whether that passage supports the line; that is what the judged cases
    measure.
  - It errs toward dropping. R-007 and R-009 allow no miss, so a dropped
    line in the profile case or a follow-up can block a deploy. Writing
    the rules of call 2 so that real models produce this grammar, and
    measuring how often a line is dropped, is task T-19; the fakes script
    each form in tests.
- **Status marks.** A passage that is undecided carries a mark, and the
  rules tell the model to say so (R-008). The chunker sets the mark by the
  rules under "Data".
- **Personal questions.** No special path. The profile is a source like
  any other; if it does not hold the answer, retrieval or call 2 leads to
  "does not know", and the result builder sets `point_to_contact` (R-007).
- **Refusals and faults.** `LimitReached` becomes "limit reached" with its
  kind; `NoCapacity` becomes "no capacity"; any other failure becomes
  "unavailable" (R-013, R-014, R-040). After `NoCapacity` or a fault, one
  failed call may be made once more: one retry for the whole request,
  never one per call. So a question makes at most 3 text calls (R-020;
  C-009, rule C009-19).
- **The 60 seconds.** The pipeline runs in a worker thread, because
  platform's library is synchronous and has no time limit a consumer can
  set: one call can take about 64 seconds (C-009, rule C009-26).
  - The pipeline carries a deadline. It starts no call of the library, the
    embedding included, and no retry, when less than 28 seconds of the 60
    remain (S-39). When a call it needs cannot be started, the result is
    "unavailable".
  - The HTTP layer has the result at second 55 at the latest (S-39):
    either the pipeline's, or "unavailable". It then adds the day's
    counts, with a limit of 5 seconds on that write, its connection
    included, and responds. A failed or slow write
    is given up; the response is not held back for it.
  - A call already in progress at second 55 cannot be stopped. It is left
    to end and its result is discarded. It can have started at second 32
    at the latest, so it ends at most about 41 seconds after the earliest
    forced response, at second 55 (S-39).
    Until it ends, the request's telemetry wrapper stays open, so that the
    call's span is sent with its request (C-009, rule C009-27). Nothing
    else happens for that request after the response: no further call, no
    retry, no database write. The day's numbers therefore hold that
    question as "unavailable" with the calls known at second 55; the late
    call and its units are in telemetry only (S-23).
  - So after such a response the service still has one model call open,
    the library's own settling of it, and one telemetry send, for up to
    about 45 seconds. R-024 and R-033 allow exactly that and no more (S-19).
    A time limit as an argument of the library's calls would remove it,
    and is asked of `platform` (P-010).

### Updating the index

```mermaid
sequenceDiagram
    participant U as Index updater
    participant S as Source reader
    participant C as Chunker
    participant L as platform library
    participant D as Postgres

    U->>S: read every source in the pin file
    S-->>U: documents at their pinned versions
    U->>C: cut into passages
    C-->>U: passages, their hashes, the index version
    U->>D: take the update lock; which texts have no embedding yet?
    loop in batches, each committed
        U->>L: embed missing texts (R-019), until the unit cap
        U->>D: write embeddings and passages, keyed by hash
    end
    U->>D: write this version's list of passages; mark it complete (R-018)
```

How it is made safe:

- **The index version** is a hash over the sorted hashes of every passage
  that is not synthetic (its text, source, link, heading trail and status
  mark) and the embedding model's name. Text is brought to one Unicode
  form (NFC) and to plain line ends before it is hashed. Synthetic passages exist only in
  development and are left out of it, so development and production
  compute the same version from the same commit.
- **The version is recorded in the commit.** A keyless command computes it
  and writes it to `sources/index-version`. The same command writes each
  repository's pinned commit into the expected sources of the eval set
  (S-35; "An eval run"). Four things check that file
  against their own computation and fail when it differs: a test in the
  `tests` job; the eval set's preparation; the image build; the production
  update. Each of the four must read the pinned repositories from GitHub,
  without a key. For the test that means the `tests` job reaches GitHub:
  it downloads each pinned commit as an archive, and checks that a pin is
  on its repository's default branch by fetching that branch's history
  without file contents. Neither uses GitHub's API, whose unauthenticated
  limit shared runners can exhaust. Whether the `tests` job may do this is
  asked of `platform` (P-010); if not, the test moves to the eval
  preparation and a wrong version file is found only after a merge. So the version an eval run measured, the version in the image
  and the version written to production are the same recorded value, and
  the gate deploys only the commit whose eval run passed. That is how
  "this version passed" is tied to "this version is deployed" (R-018). A
  changed profile, chunking rule or status rule changes the computed
  version, and the test fails until the file is regenerated, which is a
  visible change in the pull request.
- **Rows are keyed by content.** An embedding is stored once per text and
  model. A passage is stored once per passage hash. A version is a list of
  passage hashes, with synthetic ones marked. An update adds what is
  missing and deletes nothing, so two versions can exist side by side and
  two eval runs preparing at once cannot remove each other's rows. A
  source that was removed is simply not in the new version's list, so it
  cannot be retrieved (R-041).
- **It can be stopped.** Embeddings are written in batches, each
  committed. A run that is killed or reaches its cap has kept what it
  embedded, so the next run embeds only the rest. One update runs at a
  time, under a database lock.
- **It is capped, and the cap follows the corpus.** The Markdown the pin
  file takes was about 1,273,000 characters on 2026-12-07 (S-44: without
  this repository's change logs and open-question files, which alone
  would have passed the ceiling), in 2,461 passages: about 318,000
  estimated tokens and an estimate of about 382 units, counted over the
  passages with their heading trails. The rule, not the number, is what
  binds: the cap is one and a half times the estimate for embedding
  everything, heading trails included, rounded up to the next 50. That is
  600 on 2026-12-07; it stops being enough when the estimate passes 400,
  and the ceiling of 750 is reached when it passes 500. The keyless command prints the estimate, and a test
  fails when the stated maximum is below one and a half times it, so the
  cap is raised in the same commit that moves the pin. It may not pass 750
  without a change to the spec, so it cannot grow without the owner
  deciding (S-21). The rate used for the estimate, 1,075 units per million
  tokens, is read from platform's configuration file at the same commit.
- **What the updater counts.** The units platform's library reports for
  each embedding call. When it reports none (`allowance_amount` is `None`,
  C-009, rule C009-11), the updater counts its own estimate for that
  batch, so a run can never count less than it may have used.
- **At the cap, or on a refusal, it stops and fails.** The version is not
  marked complete. In an eval run the preparation raises an error, so the
  run does not finish and no case runs on an incomplete version. On
  `LimitReached` it stops at once and does not call again in that run
  (C-009, rule C009-18).
- **Old versions are removed** (R-047, S-27) by the same step, after a
  successful update, under the same lock, in the database that step works on. It
  keeps: the version just completed; the four completed before it, which
  include the one serving until now; any version completed in the last 24
  hours, so a run in progress elsewhere is not disturbed; and any version
  that was used to answer a question in the last 7 days. A question's
  retrieval stamps its version's row with the day for this, at most once
  a day (S-31); that one column is all the serving process's role may
  change in the index. Removing a version deletes its
  list and its state row, then every passage and every embedding that no
  remaining version uses. An embedding is never changed, only removed
  with the last version that uses it.
- **Rolling back.** To a version still kept: nothing to do, it is there.
  Further back there is no step that can write an old commit's version,
  because the step runs on the commit being deployed. The way back is a
  commit that reverts, which passes the gate like any other and has its
  version written; embeddings that were removed are paid for again.

Where it runs:

- **In development**, as the `prepare` entry point of the eval set, before
  the cases (SPEC.md, eval plan).
- **In production**, as a step of the deploy that runs after the eval run
  passed and before the new version serves, with production's keys and the
  database's writer role, outside the serving process (ADR-0004; S-18).
  The step is platform's release job, `release (ask-boris)` (platform
  R-083, ADR-0010; S-68): a job of the gate workflow on `main`, in the
  `production` environment, after this project's eval run passed, which
  runs this project's release command (below). If the job **fails**, or
  is **skipped** for any reason, the gate fails and Railway's "Wait for
  CI" holds the version back, so the previous version keeps serving with
  its own index version. The first release ran the same way, on the
  merge that named the command in the description. Before that merge,
  the service `api` was created empty and production's keys were set;
  nothing serves until the repository is connected to it, at the owner's
  word, after that release passed (S-69). Platform's `release.yml`
  remains for a run by hand. Its model calls count in production's share, and
  the command caps its own run (platform OQ-085 (b), option 1).
- **Never in the serving process.** A start reads settings, makes two
  checks on what is in the image, and serves. It connects to nothing
  (R-024). Whether the index holds this build's version is checked inside
  a question, at retrieval (S-30).

#### The release command

`python -m ask_boris.release` (S-68; T-21). `platform.yaml` names it as
`release: sh scripts/release.sh`; the script refuses when `EVALS_VENV` is
not set and otherwise runs the module from that environment, which
platform's job builds with `evals/bin/install.sh ask-boris`, as for the
eval run. It runs from this folder on platform's runner, not from the
image: the image keeps its own version check at build (R-018), and both
check against the same recorded file at the same commit.

In this order, stopping at the first failure:

1. **Settings.** It reads `PLATFORM_ENVIRONMENT` and `DATABASE_WRITER_URL`
   and nothing else of its own, and refuses any environment other than
   `production`: in development the update is the eval set's preparation.
   It never reads `DATABASE_URL`, the serving role's key. Model calls go
   through platform's library, which reads its own settings.
2. **Sources.** The pin file and the pinned sources from GitHub, without a
   key, as production reads them: no synthetic source (R-017).
3. **Version.** The computed index version against `sources/index-version`.
   If they differ it stops before any model call or database connection
   (R-018).
4. **Maximum.** The embedding rate from `platform/config/models.yaml` at
   the same commit, and the maximum by R-019's rule.
5. **Migration**, as the writer role. It may run again and only adds
   (C011-18), so the version still serving keeps working if a later step
   fails.
6. **Update.** The index updater, with synthetic passages refused: it
   embeds only what is missing, completes the version, then removes old
   versions under the same lock (R-019, R-047). An already complete
   version makes no call and removes nothing.
7. **Question log.** It calls `purge_question_log()` as the writer role,
   so a deploy clears old entries even when no question has come in
   (R-048, S-71, S-72). It reads no entry. A failed purge is reported by
   its kind only and does not fail the release: the version is complete,
   and the daily purge and each entry's own purge keep the 14 days (S-74).
8. **Report.** One line per step: the version, the passages, the texts
   embedded, the units used, the versions removed, the log entries purged. Never a setting's
   value, an address or a passage's text: platform keeps the job's output
   for 14 days.

Exit status: 0 when the version is complete, nothing to do included; 1
when the update failed (its maximum, a refused call, a model or database
fault); 2 when it did not start (a setting, an invalid source, a different
version). On a refusal or at its maximum it stops and does not call again
(C-009, rule C009-18). A run that is cut off keeps what it committed, and
the next release continues. It sets up no telemetry of its own: R-033 is
per request, and the release is not one.

### An eval run

```mermaid
sequenceDiagram
    participant G as gate, evals job
    participant E as Harness
    participant A as ask-boris entry points
    participant L as platform library

    G->>E: sh ../evals/bin/run-evals.sh evals/eval-set.yaml
    E->>E: read the eval set; compare thresholds with SPEC.md
    E->>A: prepare()
    A-->>E: the calls it made
    loop each case, once
        E->>A: retrieve(input) or answer(input)
        A->>L: calls, development environment
        A-->>E: output and every call made
        E->>E: fixed checks, then a judge call where a case has one
    end
    E-->>G: exit status
```

The entry points call the same pipeline as the service, with no visitor
(`NOT_A_VISITOR`). They return the passages' text for the judge and the
list of calls, and let a refusal or fault of the library pass through
(C-005, rules C005-6 and C005-14). The harness installs this project as a
Python package from its folder. Model spans made during an eval run are
reported under the harness's project name, not this one (`evals` design
draft). In a dry run the entry points use the in-memory store over a small
fixture and platform's fakes, and reach nothing else.

**Which index the entry points use** (S-37). Only when `EVALS_DRY_RUN` is
exactly `1` (C-005, rule C005-16) does `prepare` build the in-memory store
over a small fixture of made-up documents kept in the package, embedded
through platform's fakes, and do `retrieve` and `answer` search it. With
any other value or none, they use the development database. Until C-011 is
an interface there is none, so `prepare` fails and a real run ends as did
not finish: a real run is never measured on the fixture. The store lives
in the process between `prepare` and the cases. The retriever's cut-off is
the starting value, 0.5 (OQ-058 (c)). The fixture's documents are
synthetic and are never part of a real index.

**Looking at one case** (S-58; OQ-076). A command, `python -m
ask_boris.case_look <case>`, runs one answer case of the eval set as the
`answer` entry point does, against the development database as the
serving role and real models, and prints the scope call's raw output, the
query retrieval used, the passages chosen, the answering call's raw reply
and the result. It writes nothing to the database (not even the day of
S-31), refuses outside development, and prints no key or address. The
owner runs it with the development keys; it costs one question's calls.

**Each answer case's steps in the run's log** (S-60). The development
keys cannot be read back for the owner to run that command, so the
`answer` entry point prints the same steps for every answer case of a
run, to the eval job's public log: the question and its earlier turns,
the scope call's raw output, the query retrieval used, the passages
chosen (each as its link and its first 120 characters), the answering
call's raw reply, the result, its citations, and the units of its calls.
It prints what the case already did and makes no call of its own. The
entry point is given a case's input, not its name or what it expects, so
it cannot pick out the cases that fail; there are 15 answer cases, and
each is printed. Everything printed is public already: the eval set's
questions, passages of the pinned public sources, and the models'
output. A case that a refusal or fault of platform's library ends prints
nothing, so an error's text never reaches the log. `retrieve` and
`prepare` still print nothing.

**How a case names a source** (S-35). The harness compares a source as
the exact string the entry point returned (C-005, rule C005-7), and a
link holds the pinned commit. So:

- The service's citation carries a passage's link (C-006, `url`): the
  file at the pinned commit and its heading's anchor. In the eval set
  every source is a document, the file at the pinned commit, the link
  without its anchor (S-53, S-54): `answer` returns each citation's
  document as `source` and the cited passage as `text`, so the judge sees
  what the answer relied on. `retrieve`
  returns the documents of the retrieved passages, best first, each once,
  because R-036 asks for the source that holds the answer, and this
  material often says one thing in several sections of one document
  (S-53; OQ-079).
- An expected source (`sources_required`, `sources_allowed`) is written in
  full, at the pinned commit. The keyless command that writes
  `sources/index-version` also rewrites the commit in every expected
  source of `evals/eval-set.yaml` to its repository's pin. A pattern of
  `citations_match` writes the commit as `[0-9a-f]{40}` and is never
  rewritten.
- A test fails when an expected source's commit differs from its
  repository's pin, or when it is not the link, or for a retrieval case
  the document, of any passage at the pinned version (a heading renamed,
  a file moved); that case is then
  mended by hand in the same pull request. The second check reads the
  pinned sources from GitHub, as the index-version test does; if the
  `tests` job may not (P-010), both checks move to the eval preparation.
- Moving a pin is therefore one visible commit: the pin, the version file
  and the eval set together. A case about a page of the site waits on how
  those pages are read (T-18).

What an entry point returns is published and what it prints is in a
public log. The `evals` session has drafted two changes to C-005 on this
(its S-13 and S-16), which this project agreed to and the owner has not
decided. What follows is taken in ahead of that decision; it is stricter
than C-005 asks today, so nothing breaks if they are refused. The entry
points print no key, address or error text (`answer` prints only the
steps of S-60), and an error from the
database is raised again as an error of this project's own with a fixed
message: a database library's own message can carry the connection
address or key. The same wrapping is used in the service, whose logs hold
only the kind of a failure. The package installs from its folder using
only pinned packages, with no other network access; reading the pinned
sources from GitHub happens later, in the preparation.

## What a question costs

The spec's arithmetic (SPEC.md, "Allowance arithmetic") assumes call 1 is
labelled simple. Under today's rules it is, with room: about 1,050
estimated tokens against the 1,500 at which a call becomes medium (C-009,
rule C009-10). Those rules are platform's and can change. Both cases, at
platform's rates of 2026-12-04, all estimates:

| | Call 1 simple | Call 1 medium |
| --- | --- | --- |
| Call 1 (1,050 in, 100 out) | 1.6 + 1.0 = 2.6 | 9.5 + 2.7 = 12.3 |
| One answered question | about 41 | about 51 |
| Eval run, stage A | about 470 | about 610 |
| Eval run, stage B | about 770 | about 905 |

With call 1 medium, stage B would still fit 1,000 units, with about 10
percent to spare. The library reserves estimated input plus the output
limit before each call (C-009, rule C009-25), which is why both calls set
`max_output_tokens`.

## How each requirement is met

| Requirement | Met by | Task |
| --- | --- | --- |
| R-001 Answers from the source material | Pipeline: call 2 sees only retrieved passages; line verification; judged in stage B. Third criterion as amended by S-22 | T-08, T-09, T-17, T-19 |
| R-002 Every answer is cited | Result builder: every kept line ends with valid marks; none kept means "does not know" | T-09 |
| R-003 Citations are real | Result builder: marks checked against the passages sent | T-09 |
| R-004 A citation opens its source | Links built by the chunker from repository, pinned commit, path and anchor. Partly met: no reader for the site's pages yet | T-04, T-09, T-18 |
| R-005 Says when it does not know | Retrieval cut-off; `UNKNOWN`; verification | T-07, T-08, T-09 |
| R-006 Declines what is not about the owner's work | Call 1, `DECLINE` | T-08, T-19 |
| R-007 Personal and hiring questions only from the profile | The profile as its own kind of source, read once; `point_to_contact` | T-03, T-09 |
| R-008 Undecided things are presented as undecided | Chunker's status marks; rules of call 2 | T-04, T-08, T-17 |
| R-009 Follow-up questions | Call 1 rewrites with the earlier turns; nothing kept between requests | T-08, T-19 |
| R-010 English only | Call 1, `DECLINE` not English; every wording in English | T-02, T-08 |
| R-011 Bounded input | HTTP layer, before any call | T-10 |
| R-012 Whole answers only | One response body, built after verification | T-09, T-10 |
| R-013 A limit is told apart | Result wording from `LimitReached` | T-02 |
| R-014 No capacity is told apart | Result wording from `NoCapacity` | T-02 |
| R-015 Ready check | HTTP layer; answered by the running process alone: no model call, no database (S-29) | T-10 |
| R-016 Example questions | `sources/example-questions.yaml`, in the form C006-14 gives: one key, `questions`, a list of 3 to 6 strings of at most 500 characters; a test compares it with the eval set | T-13 |
| R-017 What is indexed | Source reader reads only the pin file, with its three checks; synthetic sources only in development. Partly met: the site kind has no reader yet | T-03, T-12, T-18 |
| R-018 The index states its version | The version computed from the non-synthetic passages and recorded in the commit; four checks against that file, the production one in the release command (S-68); the serving process reads only its own version | T-04, T-05, T-06, T-21 |
| R-019 An update embeds only what changed | Index updater: embeddings keyed by text and model. The update's maximum is S-21's rule, in development and in the release command (S-68) | T-04, T-06, T-21 |
| R-020 Counted calls per question | Pipeline: two calls, one retry for the request | T-08 |
| R-021 Size of a model call | Token budgets in retriever and pipeline; `max_output_tokens` on both calls | T-07, T-08, T-15 |
| R-022 Answer time | Measured from telemetry and the day's numbers | T-11, T-15 |
| R-023 Memory | One process, few libraries. Not measured | T-14, T-15 |
| R-024 Sleeps when idle | No timer, no background task, nothing contacted at start; the database connection lives inside one step; telemetry sent with the request. The deploy step and the late call are the exceptions of S-18 and S-19; the deploy step is the release command, run outside the service by platform's release job (S-68) | T-05, T-10, T-11, T-21 |
| R-025 The gate | `platform.yaml` names the test and eval commands | T-01, T-14 |
| R-026 Question and answer text is kept only in the question log | No table but `question_log` has a column for visitor text, and it is written only while the log is on; logs carry only kinds and counts | T-10, T-11, T-22 |
| R-027 The visitor's address | `address_from_headers(headers, "railway")`; the server trusts no proxy header | T-10 |
| R-028 One question per request | One `with models.question(...)` around the pipeline | T-08, T-10 |
| R-029 Models only through platform's library | No other client in the code; a test runs with only the fakes reachable | T-08, T-13 |
| R-030 Embedded instructions change nothing | Turns only in call 1; passages and question passed as marked data; all structure decided by code; every line shown ends with a mark for a passage that was sent | T-08 |
| R-031 Requests from the site's pages only | Origin list in the HTTP layer | T-10 |
| R-032 Eval cases come only from published material | Each case's `material` field; a test checks every case names its source | T-13 |
| R-033 Telemetry | platform's `telemetry` helper around each request. After a response forced by the 60 seconds it is sent late (S-19) | T-11 |
| R-034 Published operating numbers | Daily numbers table and its view; counts and time ranges. Met up to the database; refused requests are counted in telemetry only (S-23); the path to the site is open (OQ-027) | T-11 |
| R-035 Every eval case is run | The eval command is the harness's, with no option of this project; a test reads `platform.yaml` | T-13, T-14 |
| R-036 Retrieval finds the source | Retriever (ADR-0002); the `retrieve` entry point | T-07, T-13 |
| R-037 Answers are short | Rules of call 2; whole lines left out beyond the limit | T-09 |
| R-038 A request from elsewhere is refused before any model call | HTTP layer: `Origin` and content type checked first; no database write either | T-10 |
| R-039 Production on the fixed checks, with what they do not measure disclosed | The start-up check no longer looks at the eval set (S-66). A test reads the eval set and `evals/DISCLOSURES.md` together and holds the disclosure while no judged check counts | T-12, T-14, T-17 |
| R-040 Failures are told apart | Result wording for every other failure, including an index that lacks the build's version (S-20) | T-02, T-08 |
| R-041 Removed sources leave the index | A removed source is not in the new version's list; the serving process reads only its version | T-06, T-21 |
| R-042 A question ends within 60 seconds | HTTP layer's wait; the pipeline's deadline. What follows a forced response is bounded by S-19 | T-08, T-10 |
| R-043 Wake time | The service times its own start; the full wake is measured from outside (OQ-044) | T-11, T-15 |
| R-044 The visitor's address is kept nowhere | Passed only to `models.question`; access log off; header name given to the telemetry helper to drop | T-10, T-11 |
| R-045 No model is named in production | No call passes `model=` | T-08 |
| R-046 A fake of the service for the site | A program of its own, on Python's standard library only, that returns each of the seven results from a written list of question texts, and the answer of the ready check; the deployed service holds no such way. Started with `--ready-delay N` or `--question-delay N`, it answers that request no sooner than N seconds after it arrived (S-34). Its form is to be agreed with `site` (OQ-045) | T-16 |
| R-047 Old index versions are removed | The updater removes them after a successful update, under its lock, in production by the release command (S-68); a question's retrieval records the day it used its version (S-31) | T-05, T-06, T-07, T-21 |
| R-048 The question log | Written by the HTTP layer with the day's counts, in their connection, when `QUESTION_LOG` is `on` in production; the serving role may only insert and run the purge; the purge runs daily (a scheduled job, S-72), with each entry and with each release, removing every entry whose hour is 12 days old or more; the owner deletes an entry on request with the command; the owner reads it with `python -m ask_boris.question_log` (S-71) | T-22 |

Not fully met by this design, said plainly:

- R-004 and R-017 are met for three of the four kinds of source. The
  site's pages have no reader yet: how they map to files and addresses is
  open (OQ-017 (c)), and task T-18 waits on it.
- R-034 is met up to the database; the path of the numbers to the site is
  open (OQ-027).
- R-043: the service measures only its own start (OQ-044).

## Interfaces to other projects

| Contract | Role | How this design uses it | Depends on |
| --- | --- | --- | --- |
| C-006 Question answering | Provides, to `site` | The HTTP layer implements version 0.6 as written: the ready check says only that the service is awake and reads no database (S-29); a question sent while the index lacks this build's version or the database cannot be reached is "unavailable"; every response of both requests, whatever its status, is readable by the site's one origin, `https://bok1c4.com` (S-33). The fake service for the site's tests is task T-16 | Active since 2026-12-06 (D-069), when the site's spec agreed to version 0.5 and to the browser calling directly (site OQ-016; D-067). Version 0.6 waits on the site's agreement, and the fake's form on `site` (OQ-045) |
| C-009 Model access | Consumes | `models.question`, `Question.generate`, `models.embed`, `address_from_headers`; platform's fakes in tests | Active (D-069), version 0.6 since 2026-12-07, agreed by this project. Seen on Railway only for IPv4 (platform OQ-063). C009-29 lets development and eval runs send synthetic data or material the owner has published (D-049 as amended) |
| C-002 Telemetry in | Consumes | `telemetry.setup` at start, the request wrapper around each request | Active (D-069) |
| C-001 Deployment | Consumes | `ask-boris/platform.yaml`: service `api`, target `railway`, 256 MB, the two commands, the key names | Active (D-069). The image is built with the repository's root as build context (S-67); the description lists `build_paths`, so platform's Railway plan gives the root folder `/`, the Dockerfile `ask-boris/Dockerfile` and those paths as watch paths (C-001; platform ADR-0009) |
| C-011 Database access | Consumes | The Postgres store; four tables for the index and one for the day's numbers; a read role for the serving process and a separate writer role for the updater and the migration | Active since 2026-12-07 (version 1.0, agreed by this project; S-38 to S-43 meet it). The Postgres store (T-05) is built to it; the store's tests use its throwaway database (C011-21) |
| C-005 Eval run | Consumes | `evals/eval-set.yaml`; three entry points written `ask_boris.evals:answer`, `ask_boris.evals:retrieve` and `ask_boris.evals:prepare`; the thresholds of SPEC.md. The eval command is `sh ../evals/bin/run-evals.sh evals/eval-set.yaml`, and the same with `--dry` for a dry run | Active (D-069). These spellings are the approved `evals` design's (OQ-042, resolved). The eval job gets no Python and none of the needed variables today, so stage A cannot run in CI until `platform` changes it (evals P-010; P-010 here) |
| C-010 Eval result | Not a consumer | The harness publishes; this project supplies cases and outputs | |
| C-012 Published numbers | Not a consumer yet | The day's numbers are kept in the database; how they reach the site is open | No schema (OQ-027) |
| C-015 Other repositories | Provides, to `site` | `sources/sources.yaml` as the pin file already is (ADR-0003): each entry of kind `other_repository` names a public repository, its commit and its include patterns. The site reads those entries and nothing else, so the file's other entries and fields may change without the site. `tests/test_pin_file.py` holds the list of repositories and patterns, so a change to them is a reviewed change | Agreed by this project on 2026-12-07 (S-59); Active once the coordinating session records it (D-069) |
| C-016 Eval disclosures | Provides, to `site` | `evals/DISCLOSURES.md`, plain Markdown, which the site shows whole (site R-081). A relaxation, a case changed after a failed run, or a post-reading change to the feature adds its line in the same pull request | Agreed by this project on 2026-12-08 (S-65); Active once the coordinating session records it (D-069) |

A consumer builds against a contract only once it is Active, and a
provider may build its own side of a Proposed one once its approved spec
and approved design refer to the file (root rule 2; D-069). C-001, C-002,
C-005 and C-009 are Active since 2026-12-05. C-006 is this project's own
to provide, so its side may be built once this design is approved. C-011
has no schema. So no task waits for a contract to become Active; what
tasks wait for is what has not been built or provided, named in the
"Needs" column of the task breakdown.

## Data

All of it is material the owner has published, or synthetic, except the
question log of R-048, which holds visitors' questions for 14 days in
production while it is on (S-70, S-71). No other visitor's text is stored.

**The pin file**, `sources/sources.yaml`. One entry per source set:

| Kind | Entry holds | Indexed as |
| --- | --- | --- |
| `repository` | This repository, a commit, the paths to include (`**/*.md`) and the paths to leave out: `ask-boris/evals/synthetic/**`, `ask-boris/sources/profile.md`, `**/CHANGELOG.md`, `**/OPEN_QUESTIONS.md` (S-44) and `**/spec-amendments.md` (S-61) | `repository` |
| `other_repository` | A repository the owner listed, a commit, which paths (README and documentation) | `other_repository` |
| `profile` | `sources/profile.md`, read from this repository at the commit of the `repository` entry (S-36) | `profile` |
| `site` | Not designed: how the site's pages are read is open (OQ-017 (c); T-18) | `site` |
| `synthetic` | Files under `evals/synthetic/`, development only | marked synthetic |

Repositories are read from GitHub at the pinned commit, without a key,
since they are public. Changing a pin is a commit in this folder, so it
passes the gate and an eval run like any other change (ADR-0003). Only
`*.md` files are taken; the rules for the two model calls are kept as
`.txt` files in the code, so they are never indexed or cited. The
source reader checks three things and fails otherwise: that no file is
read under two kinds; that nothing under `evals/synthetic/` is read as any
kind but `synthetic`; and that each pinned commit is on the default branch
of its repository. A unit test builds the passages of this repository and
asserts that no synthetic file and only one copy of the profile are among
them.

The profile is read at the pin, not at the commit being built (S-36). Its
link must hold a commit, and the commit being built does not exist yet
when it is written; the index version, which hashes every link, would
then change with every commit and the recorded version could never match
its own commit. So a changed profile is indexed when the pin next moves:
one commit writes it, a later one moves the pin (who moves it is OQ-038).

**Passages.** A document is cut at its headings; a section longer than
about 350 estimated tokens is cut again at paragraphs; a table is cut by
row when its rows are long, each row keeping the table's header, so that a
row of ../shared/DECISIONS.md is a passage of its own. Each passage keeps
its heading trail. A passage of another repository on the owner's list
starts its trail with that repository's name, so that a question naming
the project finds it, whatever the file's own title (S-48).

A paragraph, list item, table row or code block that is longer than a
passage on its own is cut again: at its line breaks; a line that is still
too long, at the ends of its sentences; and a sentence that is still too
long, at a space. Each part is a passage with the heading trail, link,
section and status mark of the whole. A part of a table row keeps the
table's header, and a part of a code block stays marked as code. No
passage is longer than 1,400 characters, its heading trail not counted
(S-25).

A section whose text is only a list of metadata (`- Status: …`, `- Date:
…`, `- Related: …`, as a decision record opens) is not a passage of its
own: its lines open the first passage of the section after it, and that
passage keeps the metadata section's link, trail and status mark (S-61).
So the record's title and its context arrive together, and three lines of
metadata do not take one of a document's two places (S-55). Where the
joined text would pass 1,400 characters, or no section follows, the
metadata stays a passage of its own.

**Links** (R-004). A passage links to its file on GitHub at the pinned
commit, with the anchor of its nearest heading. Where a heading's text
occurs more than once in a file, the anchor carries the number GitHub
gives the repeat. A table row has no anchor of its own: its link goes to
the heading above the table, and the citation's section text names the
row, for example "Decided, D-047".

**Status marks**, set by the chunker:

| Mark | When |
| --- | --- |
| `open question` | A passage under "Open" in an `OPEN_QUESTIONS.md` (not indexed since S-44) |
| `proposal` | A passage under "Proposed changes to shared/" whose status is Proposed (not indexed since S-44) |
| `draft` | Any passage of a document whose status line says Draft, Not started or Proposed |
| `proposed` | A row of the register in `shared/CONTRACTS.md` whose status is Proposed, and any passage of a contract file whose own status says Proposed |
| `undecided` | A passage under "Undecided" in `shared/DECISIONS.md` |
| none | Everything else |

**Tables** (Postgres; created by this project's migration, which the
updater runs with the writer role and the serving process never runs):

| Table | Columns | Notes |
| --- | --- | --- |
| `embeddings` | hash of the text as embedded; model name; the vector (1,024 numbers for bge-m3) | One row per text and model. Never changed; removed with the last version that uses it |
| `passages` | passage hash; text hash; source kind, repository, path, commit; title; heading trail; link; text; status mark; synthetic flag; text-search vector | The text is published material, not visitor text |
| `index_versions` | index version; passage hash; synthetic flag | The list of passages of each version. Synthetic rows exist only in development and are not part of the version's hash |
| `index_state` | index version; when completed; units used; the last day a question was answered from it | A version is searched only once it is complete |
| `daily_numbers` | day; result kind; count; counted calls; units; fallback answers; a count for each of 12 time ranges; start time ranges | One row per day and kind. Percentiles are read from the time ranges, so they are approximate. A view over it gives every day from the day of its first row on, with zeros for a day that has no row (S-41) |
| `question_log` | `id` (a random UUID made by Postgres); `asked_hour` (the time cut to the hour, UTC); `question`; `rewritten` (null when declined); `result_kind`; `result_text`; `cited_links` (array of URLs); `earlier_turns` (a count); `index_version` | Production only, written only while `QUESTION_LOG` is `on`. No address, no hash of one, no earlier turn's text, no identifier. `purge_question_log()`, a function the writer role owns (`security definer`, a fixed `search_path`), deletes rows whose `asked_hour` is 12 days old or more. `asked_hour` is cut down to the hour, so it is never later than the real time; run at least once a day, by the daily purge and with each entry and each release, the rule removes every entry at most 13 days after it was written, and one run a day late or dropped still keeps it under 14 days (S-71, S-72, S-73) |

About 2,461 passages on 2026-12-07 (OQ-047; S-44). Search uses exact vector
distance over the passages of one version; at that size no approximate
index is needed. What is kept (S-40; estimates, not measured): an
embedding is 1,024 numbers of 4 bytes, about 4 KB; one version of the
corpus, with its text and text-search vectors, is about 5 MB. Versions
share every passage that did not change, so the versions kept (R-047) add
little; even ten wholly different versions would be about 50 MB. The
day's numbers are one row per day and kind. Against 1 GB on Neon's free
plan, shared by every project in that database (C-011, rule C011-15). A
write that fails for lack of room loses nothing: the updater's batches
are committed one by one and a failed one is embedded again by the next
run, and a failed write of the day's counts leaves that day's row as it
was and is counted in telemetry.

**If the database is lost** (S-41; C-011, rule C011-16: no backup).
(a) `embeddings`, `passages`, `index_versions` and `index_state` are
rebuilt by running the index update at the commit that serves: by the
next deploy in production, by the next eval run's preparation in
development. It costs about 330 units (estimate; capped by R-019), and
until it has run every question is "unavailable". Older versions are not
rebuilt, so a rollback afterwards costs its embeddings again.
(b) The loss of `daily_numbers` is accepted (owner, 2026-12-07). The view
gives every day from the day of its first row on, so a lost history shows
as numbers starting later, never as days of zeros. Telemetry holds the
last 14 days. Keeping the history anywhere else is OQ-027's (C-012).

**The day's numbers** (R-034).

- A row is added only for a question for which at least one model call
  was answered (S-32). Any other request causes no database write and is
  counted in telemetry only: one refused by the origin, content-type, size
  or form checks (S-23), one refused by the per-visitor or daily limit,
  and one that found no capacity or was "unavailable" before any call was
  answered. The day's counts of "limit reached", "no capacity" and
  "unavailable" are therefore lower than what happened; the full counts
  are in telemetry, which holds 14 days.
- A question answered "unavailable" because the database cannot be
  reached cannot be written either; it too is counted in telemetry only.
  A model call that ends after a response forced by the 60 seconds is not
  in the day's numbers (S-23).
- A day with no question has no row. The view gives it as zeros, so "a day
  with no questions is present with counts of zero" holds for whatever
  reads the view. How the numbers travel from the view to the site is
  still open (OQ-027), so R-034 is met up to the database and not beyond.
- The service times its own start, from process start to its first
  answered ready check, and keeps it in the process. It is added to the
  day's row with the first question that writes one; if the service
  sleeps before such a question, that start time is in telemetry only
  (S-29: the ready check opens no connection). The time Railway takes
  before the process starts is invisible to the service, so the full wake
  time of R-043 is measured from outside: in task T-15, and afterwards by
  whatever probes Railway services (D-032; OQ-044).

**Prompts.** The rules for call 1 and call 2 are `.txt` files in the code.
A change to either is a change to what the eval set measures, so it goes
through the gate like code.

**In the image.** Code, the passages with their hashes and the index
version (no embeddings) and the example questions. Until S-66 it also held
the eval set, for the start-up check of R-039; that check is gone, so the
eval set is left out. No key, no embedding, no database content.

## Test strategy

Tests are written before the code they prove, and each names its
requirement (`test_r038_foreign_origin_is_refused_before_any_call`).

| Level | What runs | Against | Proves |
| --- | --- | --- | --- |
| Unit | Chunker, status marks, hashing, link building, result builder, every form of the line grammar, input limits, origin check, the pin file's rules on a fixture, the start-up checks, the day's numbers arithmetic | Nothing outside the process | R-002 to R-004, R-008 (marks), R-011, R-013, R-014, R-017, R-034, R-037 to R-040 |
| Sources | The recorded index version against a fresh computation; no synthetic file and one copy of the profile among this repository's passages, the profile read at the pin (S-36); each pin on its default branch; the cap against the estimate; every expected source of the eval set at its repository's pin and the link of a passage there (S-35) | GitHub, without a key (P-010) | R-017, R-018, R-019, R-036 |
| Pipeline | The whole pipeline with platform's fake gateway and count store scripted for each path, including a partly covered question, and the in-memory store | platform's fakes | R-001 (third criterion), R-005, R-006, R-009, R-012, R-020, R-021, R-028 to R-030 (as far as code can), R-040, R-045 |
| HTTP | The service started in the test process, requests made to it | platform's fakes, the fake OTLP receiver, the in-memory store | R-015, R-024 (nothing sent outside a request), R-026, R-027, R-048 (the log off and on, which questions write an entry, a failed write), R-031, R-033, R-038, R-042, R-044, the fake service (S-24) and C-006's conformance table |
| Store | The Postgres store's queries, the migration, the updater's lock, batches, resume and removal of old versions; that the retrieval step leaves no connection open | A Postgres with vector search started for the test command by `platform/scripts/test-database.sh` (S-43; C-011, rule C011-21). The tests create the schema and the two roles with `platform/scripts/database-setup.sql`, run the migration as the writer role and the store's queries as the serving role. A test that would need the database fails when it has none; it is never skipped | R-048 (the log's table, the serving role's rights: insert and the purge only, and the purge), R-018, R-019, R-024 (no connection stays open), R-041 |
| Contract | The eval set against C-005 by the harness's dry run; the fake service against C-006; `platform.yaml` against C-001 | The harness's dry run; `platformctl validate` | R-016, R-025, R-032, R-035 |
| Eval | The eval set of SPEC.md | Real models, development | R-001, R-005 to R-010, R-030, R-036, R-037 |
| Monitoring | Telemetry and the day's numbers | Production | R-022, R-023, R-043 |

For R-044 the HTTP tests start the server as it runs in production, with
its access log off and with no trust in proxy headers, send a marker
address in `X-Real-Ip` and in every forwarding header, and search
everything written.

What tests cannot prove, said plainly: that a model obeys the rules. A
scripted fake shows the code does the right thing with any model output,
including a hostile one; only the eval set shows what real models do
(R-001, R-006, R-030).

## Deployment and operations

Not deployed since 2026-12-22 (S-75, D-078). This section describes the
deployment as it was.

- **Description.** `ask-boris/platform.yaml`: project `ask-boris`, service
  `api`, target `railway`, `memory_budget_mb: 256` (R-023; with the sample
  service's 32 the sum is 288 of 512), the test command, the eval command,
  and the key names: `CLOUDFLARE_GATEWAY_TOKEN`, `COUNT_STORE_SECRET`,
  `OTEL_EXPORTER_OTLP_HEADERS`, and the serving role's database address,
  `DATABASE_URL` (C011-8; S-69). Also `release: sh scripts/release.sh`
  (C-001's field `release`, platform ADR-0010; S-68), added with the
  go-live change and not before: once named, every push to `main` that
  touches this project runs the release, which fails until production's
  database and keys exist, and `gate` on `main` with it. It goes in with
  the key names, after platform's field is on `main` and the command
  exists, at the owner's word.
- **Settings**, not keys: `PLATFORM_ENVIRONMENT`, the gateway and count
  store addresses, the telemetry address, and the site's origin,
  `https://bok1c4.com` (C-006 version 0.6, rule C006-2). The service's own
  address is open (OQ-032). `QUESTION_LOG`: the log is on only when it is
  exactly `on` and `PLATFORM_ENVIRONMENT` is `production`; the start-up
  checks print whether it is on. It is set on Railway at the owner's word,
  only after the site says its pages tell visitors what is kept (C-006,
  rule C006-15; S-71).
- **The owner's command for the log.** `python -m ask_boris.question_log`,
  run on the owner's machine with the writer's address in
  `DATABASE_WRITER_URL`: `list [--days N]` prints the last N days' entries
  (7 by default), newest first; `delete --id ID` removes one, and `delete
  --matching TEXT --day YYYY-MM-DD` removes those it shows, only with
  `--yes` (R-048, deletion on request; S-72). `purge` runs
  `purge_question_log()` and prints only the number removed; it is the one
  subcommand allowed in a job, since it prints no text. The others refuse
  when `CI` or `GITHUB_ACTIONS` is set or
  `PLATFORM_ENVIRONMENT` is not `production`, so visitor text never
  reaches a public job log, and it prints no address or key. A session
  runs it only at the owner's word; what it prints then reaches that
  model's provider, which the page's notice allows (S-71).
- **The daily purge** (S-72, S-73; C-011, rule C011-23). A scheduled job in the `production`
  environment, which already holds the writer key for the release job,
  runs `python -m ask_boris.question_log purge` once a day, so that no
  entry outlives 14 days when no question and no deploy comes. It is
  platform's to build, in its daily workflow or a job like it: a request
  to `platform`. The log is switched on only once it runs. A failed run is
  seen as a failed scheduled job. Considered: a scheduled job inside the
  database, which Neon runs only while its compute is awake; not chosen.
- **Two database roles.** The serving process, which faces the internet,
  holds a role that can read the index, add to the day's numbers, and
  stamp the day its own index version was last used, and nothing else.
  What the migration grants the serving role (`ask_boris_serving`; S-42;
  C-011, rules C011-4 and C011-6); the writer role (`ask_boris_writer`)
  owns the schema and everything in it:

  | Table | Serving role | Because |
  | --- | --- | --- |
  | `embeddings` | SELECT | Vector search |
  | `passages` | SELECT | Both searches, and the text sent to call 2 |
  | `index_versions` | SELECT | A version's passages |
  | `index_state` | SELECT; UPDATE of the last-used day only | Is the version complete; stamp the day it was used (S-31) |
  | `daily_numbers` | SELECT, INSERT, UPDATE | Add one question's counts to the day's row; adding reads the row it adds to |
  | the view over `daily_numbers` | none | Read by whatever publishes the numbers (OQ-027), not by the service |
  | `question_log` | INSERT | Add one entry; it cannot read, change or delete one (S-71) |
  | `purge_question_log()` | EXECUTE | Remove entries older than 14 days, and nothing else |

  Nothing else: no DELETE, TRUNCATE, ALTER or DROP, no right to create,
  and no sequence (every key is a hash or a day). A test of the store
  reads the rights from the catalogue after the migration and compares
  them with this table.
  The updater and the migration use a writer role that the
  serving process does not hold. Asked of `platform` with C-011 (P-008,
  P-010). Only platform's release job is given the writer key, as
  `DATABASE_WRITER_URL` (C011-8, C011-19; S-68); the service never is.
- **Image.** One Dockerfile in this folder, `Dockerfile`, built with the
  repository's root as build context so that it installs
  `platform/lib/python` from the same commit (C-009, rule C009-1; S-67).
  On Railway that means the service's root folder is the repository's root
  and its Dockerfile path is `ask-boris/Dockerfile`. Platform's plan says
  so because `platform.yaml` lists the paths outside this folder the image
  is built from, `build_paths` (C-001; platform ADR-0009). The build installs every package from a lock with
  hashes, checks the recorded index version against its own computation
  (R-018), and writes the pinned passages, as production reads them
  (R-017). Git is used in the build only, to check that each pin is on its
  default branch. The final image holds the installed packages, the
  passages and the recorded version, runs as an unprivileged user and
  starts `python -m ask_boris.serve`.
- **The server** runs with its access log off and without trusting proxy
  headers, so no address is written or taken from a header a visitor can
  set (R-027, R-044).
- **Start.** Read settings. Refuse to start in production when any
  passage in the image is synthetic (R-017), and refuse an environment
  that is neither development nor production. Then serve. Nothing is
  contacted. Until S-66 the service also refused production when the eval
  set held no judged check for R-001; that refusal is removed (R-039).
- **Ready.** `GET /v1/ready` answers 200 with `{"ready": true}` from the
  running process alone. It calls no model and opens no database
  connection (S-29).
- **Sleep.** Nothing runs between requests, so Railway's serverless
  setting can put the service to sleep (R-024). The page's ready check
  wakes it.
- **Railway settings.** Typed by the owner from `platformctl railway
  plan`, as for the sample service. The service is created at the owner's
  word (R-039, S-66).
- **Going live** needs, beyond this design: C-011 with a production
  database; the production keys on the host; the release command (T-21)
  named in the description, and platform's release job that runs it
  (S-68); the site's "Ask" page; and an eval run on `main` that met
  every threshold in force. Under S-66 that run may be in stage A. A
  verified judge and the move to stage B (SPEC.md, S-17) follow when they
  can and no longer hold back going live (T-20).
- **When something is wrong.** A failed eval run on `main`, or a failed
  index update, leaves the last deployed version serving with its own
  version of the index, which an update never touches (D-060). So does a
  skipped update, since platform's gate then fails and Railway holds the
  version back (S-68; see "Updating the index").

## Risks

| Risk | Effect | What the design does |
| --- | --- | --- |
| A model ignores the rules: answers from general knowledge, obeys an instruction in a passage | A wrong or out-of-scope answer shown with real citations | Code decides the structure and keeps only lines that end with a real citation, but cannot judge whether the passage supports the line. The eval set measures the citations. Only stage B judges support, and under S-66 production may run before it, so `evals/DISCLOSURES.md` says that no judge measures R-001 or R-008. Residual risk stays, and it is disclosed |
| The scope call is wrong in either direction | A fair question declined, or an unfair one answered | Four declined cases must all pass and seven of eight answer cases; the rules are tuned in development |
| Free models change without notice (C-009) | Quality moves with no commit | Found at the next eval run; no scheduled run exists (D-061) |
| The label rules or the model map change | Cost per question changes | Token budgets are ours and stay; "What a question costs" gives the totals if call 1 becomes medium |
| The index update fails or is cut short in a deploy | The new version does not go live | Nothing is lost: what was embedded is kept, the old version keeps serving. Started again by a new deploy, not by the service |
| The index update is skipped, not failed | The new version goes live with no index and answers every question "unavailable"; the old version is gone | Platform's gate fails when the release job did not succeed, skipped included, so Railway holds the version back (platform R-083, ADR-0010; S-68). Unconfirmed until it runs at go-live |
| The corpus grows past the cap | An eval run does not finish, or a deploy step fails | The cap is one and a half times the estimate, and a test fails in the pull request that moves the pin. Above 750 the owner decides |
| A day on which the judge is measured (about 2,000 units, `evals`) | Only one eval run of this project fits | Nothing here; the harness cannot check the remaining share before a run until `platform` exposes it (evals R-021) |
| A rollback past the kept versions | The service answers every question "unavailable" | The way back is a commit that reverts; its version is written by the deploy step, at the cost of its embeddings |
| The fixed "not covered" sentence in a judged case | The judge may score the answer as not supported | No exclusion is built: judged cases are questions the material covers fully, so the sentence appearing there is itself a fault worth failing |
| Production's share is used by index updates | Fewer questions answered that day | Nothing for a change that leaves the sources alone, about 382 units of 6,000 the first time (estimate, 2026-12-07), capped by R-019's rule at 600, never more than 750. Allowed by the owner (platform OQ-085 (b), option 1; S-68) |
| A model call is still running when the 60 seconds end | One connection stays open for up to about 45 seconds after the response, and a counted call is spent on a result nobody sees | No call starts with under 28 seconds left (S-39); no retry; nothing else is done after the response, as S-19 bounds it. A time limit in platform's library would remove the case |
| Dropping every line with a doubtful mark | A good answer shown shorter, or as "does not know" | Chosen on purpose over showing an uncited statement. The answer cases of the eval set show how often it happens |
| A Python service is slower to wake and heavier than the measured Go sample | R-043 or R-023 missed | Few imports, one process, nothing contacted at start. Measured in T-15 before go-live; the budget is a starting value |
| The database is asleep, or its month's hours are used up (C-011, rules C011-13 and C011-15) | A wake adds time to a question; with the hours used up, every question is "unavailable" until the next month | A wake is allowed for (S-39). The hours are kept low by connecting only after an answered model call (S-30) and are watched by platform (C011-15). Not solved here (S-40) |
| Opening a database connection for each request is slow from Railway | Answer time grows | Not measured. Whether a pooled address exists is part of C-011. Measured in T-15 |
| Pinned sources lag behind `main` | An answer describes an older state, with a citation to that older text | The citation shows the version. How often the pin moves is the owner's choice (OQ-038) |
| The origin check is passed by a program that states the site's origin | The shared share can be drained, and each such request writes one row of counts | Accepted by the owner for now (D-068) |
| Text search and vector search disagree on what is relevant | Poor passages reach call 2 | 40 retrieval cases measure it without a text call |
| Cutting by headings splits an answer across passages | The answering call sees half | Passages keep their heading trail; found by retrieval cases |
| A visitor types personal data into a question (R-048) | The owner holds it for up to 14 days | The page's notice before the first question (C006-15); no address or identifier kept; 14 days; read only by the owner, by a command that refuses CI; deleted on request; off until the notice is live (S-71) |

## Task breakdown

Each task is small, names its requirements, and is done when its tests
pass. "Needs" names what must exist first. "Nothing" means the task can
start once this design is approved.

| Task | What | Requirements | Needs |
| --- | --- | --- | --- |
| T-01 | Project skeleton: the installable package, test command, `platform.yaml`, lint | R-025 | Nothing |
| T-02 | The seven results and their wording, in English; C-006's response shape | R-010, R-013, R-014, R-040 | Nothing |
| T-03 | Pin file and source reader with its three checks, the owner's profile and repository list | R-007, R-017 | The owner's profile and list (OQ-017); the pin decision (OQ-038) |
| T-04 | Chunker: passages, heading trails, table rows, status marks, links; the index version and the recorded version file; the estimate of units and the cap's test | R-004, R-008, R-018, R-019 | Nothing for the code; GitHub from the `tests` job for the Sources tests (P-010) |
| T-05 | Index store: interface, in-memory store, Postgres store and migration, read and writer roles | R-018, R-024 | Nothing for the in-memory half; C-011 for the Postgres half (OQ-019) |
| T-06 | Index updater: content-keyed rows, lock, batches, resume, the cap, version list; removal of old versions | R-018, R-019, R-041, R-047 | T-04, T-05 |
| T-07 | Retriever: embedding, two searches within one version, merge, passage budget, cut-off | R-005, R-021, R-036 | T-05 |
| T-08 | Pipeline: the index check, call 1, call 2, the question, the deadline, one retry, the call list | R-001, R-005, R-006, R-008, R-009, R-010, R-020, R-021, R-028, R-029, R-030, R-040, R-042, R-045 | T-02, T-07 |
| T-09 | Result builder: the line grammar, renumbered citations, the fixed "not covered" sentence, length, contact pointer | R-001, R-002, R-003, R-004, R-005, R-007, R-012, R-037 | T-02, T-04 |
| T-10 | HTTP layer: both requests, origin and content type, input limits, address, the 60 seconds, server settings | R-011, R-012, R-015, R-024, R-026, R-027, R-028, R-031, R-038, R-042, R-044, R-047 | T-08, T-09; the origins (OQ-032) |
| T-11 | Telemetry and the day's numbers, with the view | R-022, R-024, R-026, R-033, R-034, R-043, R-044 | T-10; C-011 for the table |
| T-12 | Start-up checks | R-017, R-039 | T-05 |
| T-13 | Eval set in stage A, entry points, example questions, the synthetic source; expected sources at the pin (S-35); the dry run passes | R-016, R-029, R-032, R-035, R-036 | The harness's dry run (`evals` design); T-08 |
| T-14 | Image and deploy description; first eval run in development | R-023, R-025, R-035, R-039 | C-011 in development; the `evals` harness; the eval job (P-010); `build_paths` in C-001 (OQ-039, resolved) |
| T-15 | Measure in development and on Railway: units per question and per update, time, memory, wake, connection time; set the starting values again | R-021, R-022, R-023, R-043 | T-14. Ends in a change to the spec the owner approves (OQ-033) |
| T-16 | The fake service for the site's tests of C-006: each of the seven results and the answer of the ready check, on the standard library, with a delay for either (S-34) | R-046 | T-02. Handed to the site once C-006 is Active and its form is agreed (OQ-045) |
| T-17 | Go-live on the fixed checks (S-66): the start-up check no longer refuses stage A; the test of the disclosure; the Railway service; the first production deploy | R-039 | T-21 and platform's release job (S-68); the Dockerfile (OQ-039); the owner's word |
| T-18 | Reader for the site's pages | R-004, R-017 | OQ-017 (c); the site's page addresses (site OQ-019) |
| T-19 | Write the rules of both calls so that real models produce the line grammar; measure in development how often a line is dropped, per form; adjust the rules, never the grammar's guarantee | R-001, R-006, R-009 | T-14 |
| T-20 | Stage B: judged checks on four cases (S-64's second part) | R-001, R-008 | A verified judge; the owner's labels (evals OQ-072); the owner's approval of the spec change (S-17) |
| T-21 | The release command (S-68): `ask_boris.release` and `scripts/release.sh`, which update the production index before a version serves; the `release:` line in `platform.yaml` comes with the go-live change | R-017, R-018, R-019, R-024, R-041, R-047 | T-06; platform's field `release` in C-001 (workspace pull request 287) for the line in the description |
| T-22 | The question log (S-70, S-71, S-72): the table, the serving role's rights and the purge in the migration; the write with the day's counts; the purge in the release command; the setting; `ask_boris.question_log` with `list`, `delete` and `purge`. Platform's daily job that runs `purge` is a request to `platform` | R-026, R-048 | T-11, T-21 |

Order: T-01, T-02, T-04, T-09, T-16 and the in-memory half of T-05 need
nothing from another project and can start once this design is approved
T-03 waits on the owner's material. T-06 to T-08
and T-10 can then be built against platform's fakes. The Postgres half of
T-05, and T-13 onward, wait on what `platform` and `evals` have not built
or provided.

## Open questions

Full text in ../OPEN_QUESTIONS.md.

| Question | About | Blocks |
| --- | --- | --- |
| OQ-017 | The profile and the repository list are not written; how the site's pages are read | T-03, T-18 |
| OQ-019 | C-011 has no schema and is not a goal of platform's brief | T-05 (Postgres), T-11, T-14 |
| OQ-032 | The service's address and the site's origins | T-10 in production |
| OQ-033 | Every starting value is unmeasured | T-15 |
| OQ-038 | Who moves the pin of this repository's documents, and how often | T-03 |
| OQ-039 | How a Railway build of this folder is given `platform/lib/python`: resolved, S-67 and C-001's `build_paths` | T-14 |
| OQ-041 | Whether the day's numbers may be kept in the database, and platform's data register | T-11 |
| OQ-042 | The spellings of the eval command and of an entry point come from the `evals` design draft, which is not approved | T-13 |
| OQ-043 | Which deploy step updates the production index: resolved, platform's release job (R-083, ADR-0010) runs this project's release command, with production's share (S-68) | T-21 |
| OQ-044 | Where the full wake time is measured | T-15 |
| OQ-045 | The form of the fake service, which `site` must agree to | Handing over T-16 |

Changes to approved text that this design needed, approved by the owner
on 2026-12-05 and written into SPEC.md (`spec-amendments.md` keeps the
record):

| Amendment | What | This design needs it for |
| --- | --- | --- |
| S-18 | R-024 allows the index update of a deploy, and what S-19 allows | ADR-0004 |
| S-19 | What may still happen after a response forced by the 60 seconds; no call starts with under 25 seconds left (28 since S-39) | The deadline; R-024, R-033, R-042 |
| S-20 | "Not ready": the ready check and a question while the index lacks the build's version | R-015, R-040, C-006 version 0.3 |
| S-21 | The corpus has grown; the maximum of an index update follows it by a rule, up to 750 units | R-019, the eval plan |
| S-22 | A partly covered question gets a fixed sentence that names no part | R-001, third criterion |
| S-23 | What is counted in telemetry only: invalid requests, an unreachable database, a late call | R-034 |
| S-24 | A requirement for the fake service, R-046 | T-16 |
| S-25 | A unit too long for a passage is cut at line breaks, then sentence ends, then a space (a change to this design) | "Passages"; T-04, T-07 |
| S-26 | A request body larger than 64 KiB is refused before it is read; C-006 version 0.4 | R-011; T-10 |
| S-27 | A requirement for removing old index versions, R-047 | "Old versions are removed"; T-05, T-06, T-10 |
| S-28 | A bracket is citation-like only when it holds a digit (a change to this design) | The line grammar; T-09 |
| S-29 | The ready check reads no database and says only that the service is awake; C-006 version 0.5; the fake has one answer | R-015, R-046; "Ready"; T-10, T-16 |
| S-30 | The index is asked for at retrieval, after call 1; no connection before a model call was answered | R-040; "Is the index there?"; T-07, T-08 |
| S-31 | A question's retrieval records the day its version was used | R-047; T-07 |
| S-32 | The day's numbers get a row only for a question a model answered | R-034; "The day's numbers"; T-11 |
| S-33 | Every response of both requests, whatever its status, is readable by the site's one origin; C-006 version 0.6 | R-031; T-10, T-16 |
| S-34 | The fake needs only the standard library and can be started with a delay for the ready check or for questions | R-046; T-16 |
| S-35 | An eval case names a source by its link at the pinned commit; the keyless command rewrites the commit when a pin moves, and a test keeps them in step (a change to this design) | "An eval run"; R-002, R-036; T-03, T-13 |
| S-36 | The profile is read at the pin of this repository, not at the commit being built (a change to this design) | "Data"; R-007, R-018; T-03 |
| S-37 | The entry points use the in-memory store over a fixture only when a dry run says so (`EVALS_DRY_RUN`, C005-16), and the database otherwise (a change to this design) | "An eval run"; R-029, R-035, R-036; T-13 |
| S-38 | At most five database connections at once (C011-14; a change to this design) | "Details that matter"; T-05, T-10, T-11 |
| S-39 | The write of the day's counts gets 5 seconds; the result at second 55; no call started with under 28 seconds left (C011-13) | "The 60 seconds"; R-024, R-042; T-08, T-10, T-11 |
| S-40 | What the database keeps, on Neon (C011-15; a change to this design) | "Data"; risks; T-05 |
| S-41 | What is rebuilt if the database is lost; the loss of the day's numbers is accepted (C011-16; a change to this design) | "Data"; R-034; T-05, T-11 |
| S-42 | The serving role's rights, table by table (C011-6; a change to this design) | "Two database roles"; T-05 |
| S-43 | The store's tests get a Postgres from platform's test-database script (C011-21; a change to this design) | Test strategy; T-05 |
| S-44 | This repository's change logs and open-question files are not indexed, so that R-019's ceiling holds | "Data"; R-008, R-017, R-019; T-03 |
| S-45 | The pay question is the profile's answered case; a personal question the profile does not answer is the "does not know" case (the spec's eval plan) | R-005, R-007; T-13 |
| S-46 | A passage is weighed as platform's library weighs it, and the answering call is never sent above 3,000 estimated tokens (a change to this design) | "Retrieval", "Call 2"; R-021; T-07, T-08 |
| S-47 | Text search leaves out common words and ranks by how rare the question's words are (a change to this design) | "Retrieval"; R-036; T-05, T-07 |
| S-48 | A passage of another repository starts its trail with the repository's name (a change to this design) | "Passages"; R-036; T-04 |
| S-49 | The answering call returns JSON, which platform labels `medium`; code turns it into the verified line form (a change to this design) | "Call 2"; R-001, R-002, R-021; T-08, T-09 |
| S-50 | The scope call's rules may use 400 estimated tokens, name what is in scope and show examples, and stay `simple` (a change to this design) | "Call 1"; R-006, R-010, R-021; T-08, T-19 |
| S-51 | The JSON answer is read leniently: the first complete object in the reply, and a mark written as a number in a string (a change to this design) | "Call 2"; R-040; T-08 |
| S-52 | The scope rules test the language first and count hiring questions as in scope (a change to this design) | "Call 1"; R-006, R-007, R-010; T-19 |
| S-53 | A retrieval case's source is a document, and `retrieve` returns each document once (a change to this design) | "An eval run"; R-036; T-13 |
| S-54 | An answer case's citations are checked by document; `answer` gives each citation's document as its source (the spec's eval plan) | "An eval run"; R-002, R-003; T-13 |
| S-55 | At most 2 passages of one document are chosen for the answering call and for retrieval's result (a change to this design) | "Retrieval"; R-021, R-036; T-07 |
| S-56 | A rewrite only resolves what the question refers to (a change to this design) | "Call 1"; R-009; T-19 |
| S-57 | A question with no earlier turns is retrieved as the visitor asked it; the answering call still gets the rewrite (a change to this design) | "Retrieval"; R-030, R-036; T-08 |
| S-58 | A command that runs one answer case against the development database and prints each step (a change to this design) | "An eval run"; R-035; T-15, T-19 |
| S-60 | The `answer` entry point prints each answer case's steps to the eval job's log (a change to this design) | "An eval run"; R-035, R-044; T-13 |
| S-61 | The merged order's constant is 5; amendment logs are not indexed; a header of metadata alone joins the section after it (a change to this design and to R-017) | "Retrieval", "Data", "Passages"; R-017, R-019, R-036; T-03, T-04, T-07 |
| S-62 | The profile is not held to the per-document cap; up to 8 passages within the same 2,000 estimated tokens (a change to this design) | "Retrieval"; R-021, R-036; T-07 |
| S-63 | A reply cut at the output limit is read up to the cut and not retried; 6 passages again; each line of an answer answers the question (a change to this design) | "Retrieval", "Call 2"; R-001, R-020, R-021, R-037, R-040; T-07, T-08 |

Decision records, all Accepted 2026-12-05: ADR-0001 (two calls, not an agent loop),
ADR-0002 (Postgres with vector and text search, merged), ADR-0003 (sources
pinned to versions), ADR-0004 (the production index is updated by a step
of the deploy, before a version serves).
